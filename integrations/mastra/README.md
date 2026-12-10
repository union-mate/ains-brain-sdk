# ains-brain-mastra

Memory tools for [Mastra](https://mastra.ai) agents (`@mastra/core` 1.x), backed by
[AINS Brain](https://brain.ai-no-te.io/?ref=mastra): long-term memory per end user.

- A newer fact replaces an older one; the older one stays on record.
- Recall can answer as things stood on a past date (`as_of`).
- Export and delete of one end user are free.

Status: public beta; storing, recall, `as_of`, corrections and history are in preview.

## Setup

```bash
npm install ains-brain ains-brain-mastra @mastra/core zod
```

Get a test key (`ainsb_test_…`, free, no card) in the
[developer console](https://dev-brain.ai-no-te.io/?ref=mastra) and set `AINS_BRAIN_API_KEY`.
Test keys reach a sandbox with a demo person.

## Use

```ts
import { Agent } from "@mastra/core/agent";
import { MASTRA_RESOURCE_ID_KEY, RequestContext } from "@mastra/core/request-context";
import { AinsBrain } from "ains-brain";
import { createAinsBrainTools } from "ains-brain-mastra";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

export const concierge = new Agent({
  id: "concierge",
  name: "Concierge",
  instructions: "Check memory before answering; record what the user tells you has changed.",
  model: yourModel,
  // Whose memory: the signed-in user your server set, never the model's choice.
  tools: ({ requestContext }) => createAinsBrainTools(brain, requestContext.get(MASTRA_RESOURCE_ID_KEY) as string),
});

const requestContext = new RequestContext();
requestContext.set(MASTRA_RESOURCE_ID_KEY, "user-123");
const { text } = await concierge.generate("I moved to Tokyo. Where do I live?", { requestContext });
```

`"user-123"` is your own opaque id for the end user (never an email). The tools act for that one end user only;
a `user_id` the model sends is dropped. Behind Mastra's server, set `MASTRA_RESOURCE_ID_KEY` in your auth middleware
from the signed-in user: Mastra lets it take precedence over what a client sends, which a key of your own (such as
`"userId"`) would not. For one end user, `tools: createAinsBrainTools(brain, "user-123")` works too. Keep the API key
on your server.

## Tools

| Tool | Does |
|---|---|
| `remember_fact` | Stores what the end user said, with when it was said. |
| `recall_facts` | Returns facts that answer a question, each with its source sentence; `as_of` answers as of a date. |
| `correct_fact` | `update`: it was true and no longer is. `never_true`: it was never right. |
| `fact_history` | Lists every change to one fact, oldest first. |

## Options

| Option | Does |
|---|---|
| `asUserId` | Another of your end users acting on this memory under a grant (`createAinsBrainTools(brain, owner, { asUserId })`). `correct_fact` then offers only `update`: `never_true` stays with the memory's owner. |

A failed call throws the `ains-brain` client's typed errors (for example `BalanceEmptyError`, `NotFoundError`) when
you call a tool's `execute` yourself. Inside `agent.generate` or `agent.stream`, Mastra hands the error to the model as
the tool's result and the run goes on, so watch the tool results (or your API usage) for an empty balance. Input the
schema refuses comes back as Mastra's validation error, before any call.

## Tests

```bash
npm ci && npm run typecheck && npm test     # offline: a fake fetch and a scripted model, no key
```

## Links

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=mastra)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=mastra)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/mastra)

MIT licence.
