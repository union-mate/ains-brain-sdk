---
title: "Your journaling app still nudges them every morning"
tags: ai, javascript, memory, typescript
canonical_url: "https://dev-brain.ai-no-te.io/docs/use-cases/ai-companion"
publish_on: 2026-12-29
---

In January a user tells your journaling companion: "I write in my journal every morning before work." The app learns it and sends a gentle nudge at 7:30. In September the user says: "I now write in my journal in the evening, before bed." The companion replies warmly, "Evenings it is!", and the next morning at 7:30 the nudge arrives anyway.

The conversation part of the app heard the change. The reminder job did not. It still reads a note from January, or a summary that mixes both habits, and does what the old note says. For a companion app this is worse than a missed feature: the whole promise is that it knows you, and it just showed that it does not.

## Two readers, one memory

Companion and journaling apps usually have at least two parts that read what the user said:

- **The conversation**, which replies in the moment.
- **Background jobs**: reminders, weekly reflections, "a year ago today" cards.

If each part keeps its own notes, they drift apart. If they share a store of past messages, each one has to work out on its own which of several similar sentences is still true. Either way the user's latest word does not reliably win.

What both parts need is the same small set of answers:

1. **What is true now?** Evening, not morning.
2. **What was true then?** For a reflection on spring, morning was right, and the app should say so without confusing the two.
3. **What was never true?** Users sometimes talk about a partner or a friend. "I said that about my partner, not me" should remove the fact from every answer, everywhere.

## Dated facts, corrections and as_of

AINS Brain is a memory API that keeps dated facts per end user. Each write records what the user said and when. When a newer fact covers the same thing, it replaces the older one for questions about now, and the older one stays in history. Recall takes a plain question and returns facts with the sentence each came from; add `as_of` to answer as things stood on a past date. A correction is either `update` (it was true and stopped being true) or `never_true` (it was never right, and leaves every answer).

Because the memory lives behind one API, the conversation and the reminder job read the same facts.

## The code

The conversation side uses the AI SDK tools package. Install `ains-brain`, `ains-brain-ai-sdk`, `ai` and `zod`, then:

```ts
import { AinsBrain } from "ains-brain";
import { createAinsBrainTools } from "ains-brain-ai-sdk";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

// One set of tools per signed-in user: remember_fact, recall_facts, correct_fact, fact_history.
export const journalTools = (userId: string) => createAinsBrainTools(brain, userId);
```

Pass `journalTools(user.id)` as the `tools` of your `generateText` or `streamText` call. The tools act for that one user only; a `user_id` sent in a tool call is dropped, so the agent cannot read or change anyone else's memory.

The reminder job does not need an agent at all. It asks the same memory directly before it sends anything:

```ts
const { facts } = await brain.recall({ user_id: userId, query: "When do I write in my journal?" });
const habit = facts[0]?.fact; // the current habit, with facts[0].source_text as the user's own words
```

A spring reflection asks the same question with `as_of`, and gets the morning habit with the sentence it came from:

```ts
const spring = await brain.recall({ user_id: userId, query: "When do I write in my journal?", as_of: "2026-05-01T00:00:00Z" });
```

## Choices that keep users' trust

- **Quote, don't guess.** Every fact comes with its source sentence. "You told me in September you now write before bed" feels like being listened to.
- **Let users correct.** The `correct_fact` tool tells the agent to use `never_true` only when the user says so themselves; for a habit that simply ended, `update` keeps it in history.
- **Give them the exit.** Export and delete of one user's memory are free, one call each.

## Before you try it

- The snippet needs a live key. In test mode each sentence is stored as given: replacing older facts and applying `occurred_at` need a live key.
- A free test key (no card) reaches a sandbox with a demo person, Mia, who moved from Lyon to Paris. Recall "Where Mia lives" with `as_of` set to 2026-02-01 and her earlier city comes back.
- The service is in public beta: storing, recall, `as_of`, corrections and history are in preview.

## Try it

Get a free test key, try `as_of` on the demo person, then run the snippet with a live key: https://dev-brain.ai-no-te.io/?ref=devto-ai-companion
