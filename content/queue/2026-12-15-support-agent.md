---
title: "Your support agent still ships to the old address"
tags: ai, agents, memory, typescript
canonical_url: "https://dev-brain.ai-no-te.io/docs/use-cases/support-agent"
publish_on: 2026-12-15
---

A customer writes in February: "Please ship my orders to 12 Elm Street, Leeds." In September they write again: "I moved. Ship my orders to 4 Harbour Road, Bristol from now on." In October they ask your support agent to resend a lost parcel, and the agent cheerfully confirms it is on its way to Leeds.

Nothing crashed. The agent found a sentence about a delivery address, the sentence was real, and it acted on it. It was simply the wrong sentence: the customer had already changed it. To the customer this looks like the agent was not listening, and they are right.

## Why this keeps happening

Most agent memory is a pile of text. Each message, or a summary of it, goes into a store, and at answer time the agent pulls back whatever looks most similar to the question. "Where should my orders ship?" is about as similar to the Leeds sentence as to the Bristol one. Both come back, and which one wins depends on wording and ranking, not on what is true today.

Three things are missing from a pile of text:

1. **When each thing was said.** Without a date, Leeds and Bristol are just two addresses.
2. **Which fact replaced which.** A move is not a second address. It ends the first one.
3. **A way to say "that was wrong".** If a note was filed on the wrong customer, removing it by hand from a text store is guesswork, and it can come back with the next summary.

Telling the agent to "prefer recent messages" helps until the most recent message is about something else.

## Dated facts, corrections and as_of

AINS Brain is a memory API that stores facts about each of your end users, not text chunks. Each write carries the time it happened (`occurred_at`). When a newer fact covers the same thing, it replaces the older one, and the older one stays on record as history instead of vanishing.

That gives your agent three moves:

- **Recall now.** Ask "Where should my orders ship?" and you get the current fact, with the sentence it came from (`source_text`) and a plain-words note on where and when it was said (`why`). The agent can quote the customer back to themselves.
- **Recall as of a date.** Ask the same question with `as_of` set to 1 May and you get Leeds, because that is what was true then. Support needs both: "where did the March order go?" has a different right answer from "where should the next one go?".
- **Correct.** There are two kinds. `update` means it was true and no longer is; it stays in history. `never_true` means it was never right, for example a note filed on the wrong customer; it leaves every answer from then on. Use `never_true` only when the customer says so.

## The code

Install the TypeScript client with `npm install ains-brain`, then:

```ts
import { AinsBrain, isPending } from "ains-brain";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });
const user_id = "customer-8812"; // your own id, never an email

async function remember(text: string, occurred_at: string) {
  const res = await brain.retain({ user_id, text, occurred_at });
  return isPending(res) ? brain.waitForRequest(res) : res;
}

await remember("Please ship my orders to 12 Elm Street, Leeds.", "2026-02-03T10:00:00Z");
await remember("I moved. Ship my orders to 4 Harbour Road, Bristol from now on.", "2026-09-14T10:00:00Z");

const query = "Where should my orders ship?";
const now = await brain.recall({ user_id, query });
console.log(now.facts[0].fact, "|", now.facts[0].source_text);

const then = await brain.recall({ user_id, query, as_of: "2026-05-01T00:00:00Z" });
console.log(then.facts[0].fact);
```

If the customer later tells you the move was never theirs:

```ts
await brain.correct({ user_id, fact_id: now.facts[0].id, kind: "never_true", note: "Wrong customer: I never moved." });
```

In your agent, call `recall` before any action that depends on a customer detail (shipping, billing, plan) and hand the returned facts, with their dates, to the agent as context. Call `retain` after each customer message that states something about the customer. The agent then works from what is true now, and can say where it learned it.

## Before you try it

- The snippet needs a live key. In test mode each sentence is stored as given: replacing older facts and applying `occurred_at` need a live key.
- A free test key (no card) reaches a sandbox with a demo person, Mia, who moved from Lyon to Paris. Recall "Where Mia lives" with `as_of` set to 2026-02-01 and her earlier city comes back.
- The service is in public beta: storing, recall, `as_of`, corrections and history are in preview.
- Export and delete of one end user are free, one call each.

## Try it

Get a free test key, try `as_of` on the demo person, then run the snippet with a live key: https://dev-brain.ai-no-te.io/?ref=devto-support-agent
