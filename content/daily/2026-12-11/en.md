---
title: "Customer Support Memory: Retain and Recall Dated Facts"
description: "Store what end users say with timestamps and recall answering facts using the AINS Brain SDK in TypeScript."
slug: "customer-support-store-and-recall-facts"
lang: "en"
date: "2026-12-11"
topic: "support-agent-store-recall"
index: true
publish: true
checks: {"pass":true,"results":{"front_matter":"pass","banned":"pass","language_claims":"pass","facts":"pass","code":"pass","links":"pass","length":"pass","structure":"pass","back_translation":"pass","gate":"pass"},"reasons":[]}
back_translation: {"checked":false,"required":false,"reason":"source article"}
published: {"devto":{"url":"https://dev.to/union_mate/customer-support-memory-retain-and-recall-dated-facts-4n0c","at":"2026-12-11"}}
---

## A delivery address problem

A customer reaches out to your support chat in February with a simple instruction: "Please ship my orders to 12 Elm Street, Leeds." The support system logs the message. Everything proceeds without incident for several months, and packages arrive where requested. Later in the year, in September, the customer returns to the support chat to provide an update: "I moved. Ship my orders to 4 Harbour Road, Bristol from now on." An order gets placed shortly after that update.

Yet the system ships the package to 12 Elm Street, Leeds.

The customer contacts support again, frustrated that the shipment went to the old address after explicit instructions were given. This scenario represents a common breakdown in automated customer service.

## Why an agent gets it wrong

The customer moved. Your support agent still ships to the old address. When conversation transcripts accumulate over months or years, an automated system encounters multiple, conflicting statements in its records. Both addresses exist inside past chat logs.

Without tracking when each statement occurred and how new statements modify earlier ones, an agent treats both sentences as active facts. It might locate the earlier record first simply because it was logged earlier, or it might treat both statements with equal weight. It cannot distinguish on its own which statement reflects the current state of the customer. It fails to recognize that the statement from September replaces the statement from February.

## The API idea

AINS Brain is a memory API for AI agents. The service is in public beta (Tokyo region, asia-northeast1). It stores dated facts about each end user of an app.

Two core operations address this situation: retain and recall. Both features are in preview.

The retain operation (`POST /v1/memories`) stores text for one end user as facts, each with the sentence it came from and when it was said. A newer fact about the same thing replaces the older one, and the older one stays in history. It does not store files, images or audio. It does not decide on its own that a stored fact was never true.

The recall operation (`POST /v1/recall`) returns the facts that answer a plain-words question, closest match first, each with its source sentence, when it was said, and a sentence on where it came from. It does not write an answer for you; it returns facts. It does not search across end users unless one granted access.

By keeping facts dated and linking them to their original source sentences, the API maintains an accurate picture of what is currently true while preserving earlier facts in history.

## TypeScript code sample

The `ains-brain` npm package connects directly to the service. Here is how you can initialize the client, retain both user statements, and recall the facts that answer where orders should ship:

```ts
import { AinsBrain } from "ains-brain";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

// Store the initial delivery address from February
await brain.retain({
  user_id: "user-123",
  text: "Please ship my orders to 12 Elm Street, Leeds.",
  occurred_at: "2026-02-03T10:00:00Z"
});

// Store the updated delivery address from September
await brain.retain({
  user_id: "user-123",
  text: "I moved. Ship my orders to 4 Harbour Road, Bristol from now on.",
  occurred_at: "2026-09-14T10:00:00Z"
});

// Recall the active facts answering where orders should ship
const response = await brain.recall({
  user_id: "user-123",
  query: "Where should my orders ship?"
});

for (const item of response.facts) {
  // Print the recalled fact text and the sentence it originated from
  console.log(item.fact);
  console.log(item.source_text);
}
```

## How to use it in an agent

Integrating this into an agent workflow involves two steps: storing incoming messages during chat interactions, and recalling facts before performing tasks.

When a support chat interaction takes place, pass the end user text directly to `brain.retain` along with the timestamp `occurred_at`. In our example, the first call stores the fact: "The user wants their orders shipped to 12 Elm Street, Leeds." When the customer sends the change in September, you call `brain.retain` again with `text: "I moved. Ship my orders to 4 Harbour Road, Bristol from now on."` and `occurred_at: "2026-09-14T10:00:00Z"`. The retain method stores the new fact: "The user moved and requested orders be shipped to 4 Harbour Road, Bristol from now on." Under its returned `superseded` array, it lists the older fact, confirming that the February address has been replaced.

When an action requires customer details, such as dispatching an order or answering a customer inquiry, call `brain.recall` with a question like "Where should my orders ship?". The API inspects the stored facts for that user. Instead of returning outdated data, `brain.recall` yields the active fact pointing to 4 Harbour Road, Bristol. Each returned item in `response.facts` provides structured properties including `fact`, `source_text`, `said_at`, `effective_from`, and `why`. The `why` property gives a sentence explaining where the fact came from, allowing the agent to audit why a given address was chosen.

If your application ever needs to know what was valid at a specific point in the past, `brain.recall` also accepts an `as_of` timestamp. For example, calling `brain.recall` with `as_of: "2026-05-01T00:00:00Z"` surfaces the earlier fact: "The user wants their orders shipped to 12 Elm Street, Leeds." This capability ensures your support records remain completely traceable over time without risking shipping errors in current operations.

## Try it

AINS Brain is live in public beta (Tokyo region, asia-northeast1). Free test keys available with no card; live keys use prepaid credit. Learn more and get started at https://dev-brain.ai-no-te.io/?ref=blog-support-agent-store-recall
