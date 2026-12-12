---
title: "Recalling Past Student Progress with Test Keys in AINS Brain"
description: "Learn how test keys reach a sandbox with a canned demo person and how to recall dated facts as of a past date before using a live key."
slug: "recalling-student-progress-test-keys-as-of"
lang: "en"
date: "2026-12-12"
topic: "ai-tutor-test-key"
index: false
publish: false
checks: {"pass":false,"results":{"front_matter":"pass","banned":"pass","language_claims":"pass","facts":"pass","code":"pass","links":"pass","length":"fail","structure":"pass","back_translation":"pass","gate":"pass"},"reasons":["length: too short: 548 words of text (600 at least)"]}
back_translation: {"checked":false,"required":false,"reason":"source article"}
published: {}
---

## A Lesson in Moving Topics

Consider an automated tutor tracking a student through a maths syllabus. Early in the year, on 2026-02-10T16:00:00Z, the student notes: "My current maths topic is fractions." Months pass, and on 2026-10-20T16:00:00Z, the student notes: "My current maths topic is now decimals." Later, the tutor needs to evaluate a review assignment scheduled back on 2026-04-01T00:00:00Z. 

Without a clear understanding of time, a common failure occurs: the student moved on to decimals, but your tutor still sets fraction exercises, or alternatively, the tutor assumes the student was always on decimals even during the spring semester. When asked "Which maths topic am I on?" in the context of April coursework, answering with the present topic breaks the continuity of the lesson plan.

## Why an Agent Gets It Wrong

A typical agent setup relies on static storage or basic updates that overwrite earlier records. When an agent records a new state, earlier details vanish. When asked about an earlier period, the agent lacks temporal awareness and returns whatever sits at the top of the store.

Even when historical entries are stored as a raw transcript, search over transcripts often retrieves newer statements instead of the state that was valid at the selected time. The agent cannot isolate what was true on 2026-04-01T00:00:00Z from what became true on 2026-10-20T16:00:00Z.

## The API Idea

AINS Brain is a memory API for AI agents: it stores dated facts about each end user of an app. The service is live in public beta (Tokyo region, asia-northeast1).

To allow testing before committing funds, free test keys are available with no card. Live keys use prepaid credit. Test keys never touch real data and are never charged: they read a canned demo person and write to their own small scratch area. Every answer says live or sandbox in the AINS-Environment header. The sandbox is a stand-in: small, per key, and not the real memory's quality.

The service provides the `as_of` feature, which is in preview. Setting `as_of` on `recall` answers with the facts true at that time, as known now. With test keys, `occurred_at` is not applied, so `as_of` answers by the demo person's dates only. This allows developers to verify how their agent handles timeline queries before pointing to live users.

## TypeScript Code Sample

The `ains-brain` package on npm provides the client. The following code demonstrates using `recall` with `as_of`:

```ts
import { AinsBrain } from "ains-brain";

// Initialize the client
const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

async function run() {
  // Recall facts true at a past date
  const recallResponse = await brain.recall({
    user_id: "tutor",
    query: "Which maths topic am I on?",
    as_of: "2026-04-01T00:00:00Z",
  });

  for (const recalledFact of recallResponse.facts) {
    // Print each recalled fact
    console.log(recalledFact.fact);
  }
}

run();
```

## How to Use It in an Agent

Integrating this into an agent workflow requires four straightforward steps:

1. Receive an incoming user question or review task that concerns a specific date, such as evaluating progress from 2026-04-01T00:00:00Z.
2. Call `brain.recall` passing `user_id`, `query`, and the target date in `as_of`.
3. Read the returned `facts` array from `RecallResponse`. Each `RecalledFact` entry contains fields such as `fact`, `valid_from`, and `valid_to` representing what was true at that requested time.
4. Supply the retrieved facts into the agent's logic to select the correct learning materials.

During development, using a test key routes calls to the demo person without incurring costs or altering real student histories. Once the recall behavior is verified, replacing the test key with a live key applies the exact same logic to actual student accounts.

## Try it

Free test keys are available with no card. Start testing memory queries in the sandbox at https://dev-brain.ai-no-te.io/?ref=blog-ai-tutor-test-key
