// The memory tools against a fake fetch: no network. Checks what each tool sends, what it returns,
// that bad input is refused by its schema, and one full generateText round with a mock model.
import { test } from "node:test";
import assert from "node:assert/strict";
import { AinsBrain } from "ains-brain";
import * as ai from "ai";
import * as aiTest from "ai/test";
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

const run = (t, input) => t.execute(input, { toolCallId: "call_1", messages: [] });

async function parse(t, input) {
  const r = await ai.asSchema(t.inputSchema).validate?.(input);
  if (r) return r;
  return { success: true, value: input }; // older schema objects without validate
}

test("exports the four memory tools with descriptions and input schemas", () => {
  const { brain } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  assert.deepEqual(Object.keys(tools).sort(), ["correct_fact", "fact_history", "recall_facts", "remember_fact"]);
  for (const t of Object.values(tools)) {
    assert.equal(typeof t.description, "string");
    assert.ok(t.description.length > 20);
    assert.ok(t.inputSchema, "inputSchema (AI SDK 5+)");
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
  assert.equal((await parse(tools.remember_fact, { text: "" })).success, false);
  assert.equal((await parse(tools.recall_facts, { query: "q", limit: 0 })).success, false);
  assert.equal((await parse(tools.correct_fact, { fact_id: "f", kind: "delete" })).success, false);
  assert.equal((await parse(tools.fact_history, {})).success, false);
  assert.equal((await parse(tools.recall_facts, { query: "q", limit: 5 })).success, true);
  assert.equal(seen.length, 0);
});

test("API errors reach the caller as typed errors", async () => {
  const { brain } = fakeBrain();
  const tools = createAinsBrainTools(brain, "missing-user");
  await assert.rejects(run(tools.fact_history, { fact_id: "fact_1" }), (e) => e.name === "NotFoundError" && e.status === 404);
});

// A full round in generateText: the mock model calls recall_facts, the SDK runs it against the fake fetch.
const Mock = aiTest.MockLanguageModelV3;
test("generateText runs recall_facts from a model's tool call", { skip: !Mock && "MockLanguageModelV3 not in this ai version" }, async () => {
  const { brain, seen } = fakeBrain();
  const usage = { inputTokens: { total: 1, noCache: 1, cacheRead: 0, cacheWrite: 0 }, outputTokens: { total: 1, text: 1, reasoning: 0 } };
  const model = new Mock({
    doGenerate: async () => ({
      content: [{ type: "tool-call", toolCallId: "c1", toolName: "recall_facts", input: JSON.stringify({ query: "Where do I live?" }) }],
      finishReason: { unified: "tool-calls", raw: "tool_calls" },
      usage,
      warnings: [],
    }),
  });
  const result = await ai.generateText({ model, tools: createAinsBrainTools(brain, "u-1"), prompt: "Where do I live?" });
  const toolResult = result.steps[0].content.find((c) => c.type === "tool-result");
  assert.ok(toolResult, "a tool result is in the step");
  assert.equal((toolResult.output ?? toolResult.result).facts[0].fact, "Lives in Tokyo");
  assert.deepEqual(seen[0].body, { user_id: "u-1", query: "Where do I live?" });
});

test("an empty userId is refused when the tools are made", () => {
  const { brain } = fakeBrain();
  assert.throws(() => createAinsBrainTools(brain, ""), /userId is required/);
});

test("a user_id the model sends is dropped: the tools always act for the bound end user", async () => {
  const { brain, seen } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  const parsed = await parse(tools.recall_facts, { query: "Where do I live?", user_id: "u-evil" });
  assert.equal(parsed.success, true);
  assert.equal("user_id" in parsed.value, false);
  await run(tools.recall_facts, { query: "Where do I live?", user_id: "u-evil" });
  await run(tools.remember_fact, { text: "x", user_id: "u-evil" });
  await run(tools.correct_fact, { fact_id: "fact_1", kind: "update", user_id: "u-evil" });
  await run(tools.fact_history, { fact_id: "fact_1", user_id: "u-evil" });
  assert.deepEqual(seen.map((s) => s.body?.user_id ?? s.path), ["u-1", "u-1", "u-1", "/v1/users/u-1/history"]);
});

test("under a grant (asUserId) correct_fact offers only update: the API refuses never_true there", async () => {
  const { brain } = fakeBrain();
  const granted = createAinsBrainTools(brain, "u-1", { asUserId: "u-2" }).correct_fact;
  assert.equal((await parse(granted, { fact_id: "f", kind: "never_true" })).success, false);
  assert.equal((await parse(granted, { fact_id: "f", kind: "update" })).success, true);
  assert.doesNotMatch(granted.description, /never_true/);
  const own = createAinsBrainTools(brain, "u-1").correct_fact;
  assert.equal((await parse(own, { fact_id: "f", kind: "never_true" })).success, true);
});

test("text and note limits count UTF-8 bytes, as the API does", async () => {
  const { brain } = fakeBrain();
  const tools = createAinsBrainTools(brain, "u-1");
  assert.equal((await parse(tools.remember_fact, { text: "日".repeat(10_700) })).success, false); // 10,700 chars, 32,100 bytes
  assert.equal((await parse(tools.remember_fact, { text: "日".repeat(10_666) })).success, true); // 31,998 bytes
  assert.equal((await parse(tools.remember_fact, { text: "a".repeat(32_000) })).success, true);
  assert.equal((await parse(tools.correct_fact, { fact_id: "f", kind: "update", note: "é".repeat(1_001) })).success, false); // 2,002 bytes
});

test("require() loads the package where Node can require ES modules", { skip: !process.features?.require_module && "this Node cannot require ES modules" }, async () => {
  const { createRequire } = await import("node:module");
  const mod = createRequire(import.meta.url)("ains-brain-ai-sdk");
  assert.equal(typeof mod.createAinsBrainTools, "function");
});
