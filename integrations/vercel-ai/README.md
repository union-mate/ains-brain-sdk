# ains-brain-ai-sdk

Memory tools for the [Vercel AI SDK](https://ai-sdk.dev) (`ai` 5, 6 and 7), backed by
[AINS Brain](https://brain.ai-no-te.io/?ref=vercel-ai-sdk): long-term memory per end user.

- A newer fact replaces an older one; the older one stays on record.
- Recall can answer as things stood on a past date (`as_of`).
- Export and delete of one end user are free.

Status: public beta; storing, recall, `as_of`, corrections and history are in preview.

## Setup

```bash
npm install ains-brain ains-brain-ai-sdk ai zod
```

Get a test key (`ainsb_test_…`, free, no card) in the
[developer console](https://dev-brain.ai-no-te.io/?ref=vercel-ai-sdk) and set `AINS_BRAIN_API_KEY`.
Test keys reach a sandbox with a demo person.

## Use

```ts
import { AinsBrain } from "ains-brain";
import { createAinsBrainTools } from "ains-brain-ai-sdk";
import { generateText, stepCountIs } from "ai";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

const { text } = await generateText({
  model: yourModel,
  tools: createAinsBrainTools(brain, "user-123"),
  stopWhen: stepCountIs(4),
  prompt: "I moved to Tokyo. Where do I live?",
});
```

`"user-123"` is your own opaque id for the end user (never an email). The tools act for that one end user
only; the model cannot pick another (a `user_id` it sends is dropped). Keep the API key on your server.
ES module; `require()` works on Node versions that can require ES modules (20.19+, 22.12+).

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

A failed call throws the `ains-brain` client's typed errors (for example `BalanceEmptyError`, `NotFoundError`).

## Links

- [Docs](https://dev-brain.ai-no-te.io/docs/integrations?ref=vercel-ai-sdk)
- [Fact sheet: limits, prices, what it does not do](https://brain.ai-no-te.io/facts.md?ref=vercel-ai-sdk)
- [Source](https://github.com/union-mate/ains-brain-sdk/tree/main/integrations/vercel-ai)

MIT licence.
