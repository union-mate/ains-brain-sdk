// The Mastra tools against a fake fetch and a scripted model: no network, no key. Checks what each tool sends, what
// it returns, that bad input is refused by its schema before any call, and one full Agent.generate round.
import { test } from "node:test";
import assert from "node:assert/strict";
import { AinsBrain } from "ains-brain";
import { Agent } from "@mastra/core/agent";
import { MASTRA_RESOURCE_ID_KEY, RequestContext } from "@mastra/core/request-context";
import { createAinsBrainTools } from "../dist/index.js";

const ANSWERS = {
  "POST /v1/memories": { user_id: "u-1", already_stored: false, facts: [{ id: "fact_1", fact: "Lives in Tokyo" }], superseded: [], units: 5 },
  "POST /v1/recall": { user_id: "u-1", facts: [{ id: "fact_1", fact: "Lives in Tokyo", source_text: "I moved to Tokyo." }], units: 3 },
  "POST /v1/corrections": { user_id: "u-1", fact_id: "fact_1", fact: "Lives in Tokyo", kind: "never_true", at: "2026-12-10T00:00:00Z" },
  "GET /v1/users/u-1/history": { user_id: "u-1", fact_id: "fact_1", changes: [{ kind: "recorded" }] },
};

function fakeBrain() {
  const seen = [];
  const fetch = async (req) => {
    const url = new URL(req.url);
    const raw = await req.text();
    seen.push({
      method: req.method,
      path: url.pathname,
      query: Object.fromEntries(url.searchParams),
      auth: req.headers.get("authorization"),
      idem: req.headers.get("idempotency-key"),
      asUser: req.headers.get("ains-as-user"),
      body: raw ? JSON.parse(raw) : null,
    });
    const answer = ANSWERS[`${req.method} ${url.pathname}`];
    return new Response(JSON.stringify(answer ?? { error: { code: "not_found", message: "no route" } }), {
      status: answer ? 200 : 404,
      headers: { "content-type": "application/json", "x-request-id": "req_test" },
    });
  };
  const brain = new AinsBrain({ apiKey: "ainsb_test_fake", baseUrl: "https://api.example.test", fetch, maxRetries: 0 });
  return { brain, seen };
}

// tool.execute validates the input against inputSchema first, as an agent's call does; a refusal comes back as
// an object with error: true instead of a call.
const run = (t, input) => t.execute(input);
const refused = (out) => out && out.error === true;

test("four Mastra tools with ids, descriptions and input schemas", () => {
  const { brain } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  assert.deepEqual(Object.keys(tools).sort(), ["correct_fact", "fact_history", "recall_facts", "remember_fact"]);
  for (const [key, t] of Object.entries(tools)) {
    assert.equal(t.id, key);
    assert.ok(t.description.length > 20);
    assert.ok(t.inputSchema);
    assert.equal(typeof t.execute, "function");
  }
});

test("remember_fact posts the text for the bound end user, with an idempotency key", async () => {
  const { brain, seen } = fakeBrain();
  const out = await run(createAinsBrainTools(brain, "u-1").remember_fact, { text: "I moved to Tokyo.", occurred_at: "2026-04-01T09:00:00Z" });
  assert.equal(out.facts[0].id, "fact_1");
  assert.equal(seen.length, 1);
  assert.deepEqual(seen[0].body, { user_id: "u-1", text: "I moved to Tokyo.", occurred_at: "2026-04-01T09:00:00Z" });
  assert.equal(seen[0].path, "/v1/memories");
  assert.equal(seen[0].auth, "Bearer ainsb_test_fake");
  assert.match(seen[0].idem ?? "", /^sdk_/);
  assert.equal(seen[0].asUser, null);
});

test("recall_facts sends query, limit and as_of; leaves out what was not given", async () => {
  const { brain, seen } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  const out = await run(tools.recall_facts, { query: "Where do I live?", limit: 3, as_of: "2026-01-01T00:00:00Z" });
  assert.equal(out.facts[0].source_text, "I moved to Tokyo.");
  assert.deepEqual(seen[0].body, { user_id: "u-1", query: "Where do I live?", limit: 3, as_of: "2026-01-01T00:00:00Z" });
  await run(tools.recall_facts, { query: "Where do I live?" });
  assert.deepEqual(seen[1].body, { user_id: "u-1", query: "Where do I live?" });
});

test("correct_fact sends update or never_true with the note", async () => {
  const { brain, seen } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  await run(tools.correct_fact, { fact_id: "fact_1", kind: "never_true", note: "User says they never lived there." });
  assert.equal(seen[0].path, "/v1/corrections");
  assert.deepEqual(seen[0].body, { user_id: "u-1", fact_id: "fact_1", kind: "never_true", note: "User says they never lived there." });
  await run(tools.correct_fact, { fact_id: "fact_1", kind: "update" });
  assert.deepEqual(seen[1].body, { user_id: "u-1", fact_id: "fact_1", kind: "update" });
});

test("fact_history reads one fact's changes", async () => {
  const { brain, seen } = fakeBrain();
  const out = await run(createAinsBrainTools(brain, "u-1").fact_history, { fact_id: "fact_1" });
  assert.equal(out.changes[0].kind, "recorded");
  assert.equal(seen[0].method, "GET");
  assert.equal(seen[0].path, "/v1/users/u-1/history");
  assert.deepEqual(seen[0].query, { fact_id: "fact_1" });
});

test("asUserId is sent as AINS-As-User on every tool", async () => {
  const { brain, seen } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1", { asUserId: "u-2" });
  await run(tools.remember_fact, { text: "x" });
  await run(tools.recall_facts, { query: "x" });
  await run(tools.correct_fact, { fact_id: "fact_1", kind: "update" });
  await run(tools.fact_history, { fact_id: "fact_1" });
  assert.deepEqual(seen.map((s) => s.asUser), ["u-2", "u-2", "u-2", "u-2"]);
});

test("schemas refuse bad input before any call", async () => {
  const { brain, seen } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  assert.ok(refused(await run(tools.remember_fact, { text: "" })));
  assert.ok(refused(await run(tools.recall_facts, { query: "q", limit: 0 })));
  assert.ok(refused(await run(tools.correct_fact, { fact_id: "f", kind: "delete" })));
  assert.ok(refused(await run(tools.fact_history, {})));
  assert.equal(seen.length, 0);
});

test("text and note limits count UTF-8 bytes, as the API does", async () => {
  const { brain, seen } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  assert.ok(refused(await run(tools.remember_fact, { text: "日".repeat(10_700) }))); // 10,700 chars, 32,100 bytes
  assert.ok(refused(await run(tools.correct_fact, { fact_id: "f", kind: "update", note: "é".repeat(1_001) }))); // 2,002 bytes
  assert.equal(seen.length, 0);
  assert.ok(!refused(await run(tools.remember_fact, { text: "日".repeat(10_666) }))); // 31,998 bytes
  assert.equal(seen.length, 1);
});

test("an empty userId is refused when the tools are made", () => {
  const { brain } = fakeBrain();
  assert.throws(() => createAinsBrainTools(brain, ""), /userId is required/);
});

test("a user_id the model sends is dropped: the tools always act for the bound end user", async () => {
  const { brain, seen } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  await run(tools.recall_facts, { query: "Where do I live?", user_id: "u-evil" });
  await run(tools.remember_fact, { text: "x", user_id: "u-evil" });
  await run(tools.correct_fact, { fact_id: "fact_1", kind: "update", user_id: "u-evil" });
  await run(tools.fact_history, { fact_id: "fact_1", user_id: "u-evil" });
  assert.deepEqual(seen.map((s) => s.body?.user_id ?? s.path), ["u-1", "u-1", "u-1", "/v1/users/u-1/history"]);
});

test("under a grant (asUserId) correct_fact offers only update: the API refuses never_true there", async () => {
  const { brain, seen } = fakeBrain();
  const granted = createAinsBrainTools(brain, "u-1", { asUserId: "u-2" }).correct_fact;
  assert.ok(refused(await run(granted, { fact_id: "fact_1", kind: "never_true" })));
  assert.equal(seen.length, 0);
  assert.doesNotMatch(granted.description, /never_true/);
  const own = createAinsBrainTools(brain, "u-1").correct_fact;
  assert.match(own.description, /never_true/);
});

test("API errors reach the caller as typed errors", async () => {
  const { brain } = fakeBrain();
  const tools = createAinsBrainTools(brain, "missing-user");
  await assert.rejects(Promise.resolve().then(() => run(tools.fact_history, { fact_id: "fact_1" })),
    (e) => e.name === "NotFoundError" && e.status === 404);
});

// A scripted model (the AI SDK v2 model interface Mastra drives): first turn calls tools, second turn answers.
function scriptedModel(turns) {
  const usage = { inputTokens: 1, outputTokens: 1, totalTokens: 2 };
  let i = 0;
  return {
    specificationVersion: "v2",
    provider: "scripted",
    modelId: "scripted",
    supportedUrls: {},
    doGenerate: async () => {
      const turn = turns[Math.min(i++, turns.length - 1)];
      const content = turn.calls
        ? turn.calls.map((c, n) => ({ type: "tool-call", toolCallId: `c${n}`, toolName: c.name, input: JSON.stringify(c.input) }))
        : [{ type: "text", text: turn.text }];
      return { content, finishReason: turn.calls ? "tool-calls" : "stop", usage, warnings: [] };
    },
    doStream: async () => {
      throw new Error("not used");
    },
  };
}

test("Agent.generate runs the tools for the end user in the request context, never one the model names", async () => {
  const { brain, seen } = fakeBrain();
  const agent = new Agent({
    id: "concierge",
    name: "Concierge",
    instructions: "Check memory before answering.",
    model: scriptedModel([
      { calls: [{ name: "recall_facts", input: { query: "Where do I live?", user_id: "u-evil" } }] },
      { text: "You live in Tokyo." },
    ]),
    tools: ({ requestContext }) => createAinsBrainTools(brain, requestContext.get(MASTRA_RESOURCE_ID_KEY)),
  });
  const requestContext = new RequestContext();
  requestContext.set(MASTRA_RESOURCE_ID_KEY, "u-1");
  const result = await agent.generate("Where do I live?", { requestContext });
  assert.equal(result.text, "You live in Tokyo.");
  assert.deepEqual(seen.map((s) => [s.path, s.body?.user_id]), [["/v1/recall", "u-1"]]);
});

test("inside Agent.generate a failed call goes back to the model as the tool's error; the run goes on", async () => {
  const { brain, seen } = fakeBrain();
  let toolResult;
  const model = scriptedModel([{ calls: [{ name: "fact_history", input: { fact_id: "fact_1" } }] }, { text: "Sorry." }]);
  const generate = model.doGenerate;
  model.doGenerate = async (opts) => {
    const last = opts.prompt[opts.prompt.length - 1];
    if (last?.role === "tool") toolResult = JSON.stringify(last.content);
    return generate(opts);
  };
  const agent = new Agent({ id: "a", name: "A", instructions: "Use memory.", model, tools: createAinsBrainTools(brain, "missing-user") });
  const result = await agent.generate("History?");
  assert.equal(result.text, "Sorry.");
  assert.deepEqual(seen.map((s) => s.path), ["/v1/users/missing-user/history"]);
  assert.match(toolResult ?? "", /no route|not_found|error/i);
});

test("require() loads the package where Node can require ES modules", { skip: !process.features?.require_module && "this Node cannot require ES modules" }, async () => {
  const { createRequire } = await import("node:module");
  const mod = createRequire(import.meta.url)("../dist/index.js");
  assert.equal(typeof mod.createAinsBrainTools, "function");
});
