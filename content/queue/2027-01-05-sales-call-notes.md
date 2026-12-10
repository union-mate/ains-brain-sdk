---
title: "Your sales assistant still preps the rep for the old contact"
tags: ai, python, agents, sales
canonical_url: "https://dev-brain.ai-no-te.io/docs/use-cases/sales-call-notes"
publish_on: 2027-01-05
---

In February a rep logs a call note: "Our main contact is Dana Lee, head of IT." In September, after a reorganisation on the buyer's side, the note reads: "Our main contact is now Sam Ortiz, head of IT." In November the rep asks the assistant to prepare for a renewal call, and gets a briefing addressed to Dana, with Dana's priorities, and a suggested opener that thanks Dana for last quarter.

The rep catches it this time. Next time they are rushing between calls, and the email goes out.

## Why call notes go stale

Sales notes pile up fast. Every call adds a paragraph: who was there, what they care about, what changed. An assistant that searches all those notes for "main contact" finds both names, from two different points in time, written in nearly the same words. Nothing in the text says that the second note ended the first.

There is also the opposite problem. Sometimes a note was simply wrong: filed on the wrong account, or about a different deal. Deleting it from a notes store is fiddly, and if a summary already absorbed it, the wrong name keeps coming back.

An assistant that prepares people for conversations needs three answers it can trust:

1. **Who is the contact now?** Sam Ortiz.
2. **Who was it then?** For a review of the spring quarter, Dana Lee was the right contact, and the assistant should say so plainly.
3. **What should be forgotten?** A note on the wrong account should leave every briefing.

## Dated facts, corrections and as_of

AINS Brain is a memory API that keeps dated facts. Each write records what was said and when (`occurred_at`). When a newer fact covers the same thing, it replaces the older one for questions about now, and the older one stays in history, so "who was our contact in May?" still has an answer. Recall takes a plain question and returns facts, best match first, each with the sentence it came from. `as_of` answers as things stood on a date. Corrections come in two kinds: `update` (it was true and no longer is) and `never_true` (it was never right; it leaves every answer).

Here the memory is per account rather than per person: use your own account id as the `user_id`.

## The code

With CrewAI, install the tools package with `pip install --pre crewai-ains-brain`. Build the tools per account, so an agent working on one account can never read or change another's notes:

```python
from crewai import Agent
from crewai_ains_brain import ains_brain_tools

def call_prep_for(account_id: str) -> Agent:
    return Agent(
        role="Sales call preparer",
        goal="Brief the rep with the account's latest details",
        backstory="Checks memory before every briefing and records what changed on each call.",
        tools=ains_brain_tools(user_id=account_id),  # recall, retain, correct, history
    )
```

The agent gets four tools: `ains_brain_recall` (with `as_of`), `ains_brain_retain` (with `occurred_at`), `ains_brain_correct` and `ains_brain_history`. CrewAI never caches their results, because memory changes between calls.

Call notes that arrive outside the agent, say from your CRM export, can be written directly with the Python client, each with the time of the call:

```python
import os
from ains_brain import AinsBrain

brain = AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"])
brain.retain("account-4471", "Our main contact is Dana Lee, head of IT.", occurred_at="2026-02-20T15:00:00Z")
brain.retain("account-4471", "Our main contact is now Sam Ortiz, head of IT.", occurred_at="2026-09-01T15:00:00Z")

print(brain.recall("account-4471", "Who is our main contact?")["facts"][0]["fact"])
print(brain.recall("account-4471", "Who is our main contact?", as_of="2026-05-01T00:00:00Z")["facts"][0]["fact"])
```

The first answer is the briefing for the next call. The second is the contact during the spring quarter, which is what a quarterly review needs.

## Habits that keep briefings right

- **Write each note with the call time**, not the time you imported it. The date is what lets a newer fact replace an older one.
- **Keep the source in the briefing.** Each fact carries the sentence it came from, so the rep can see "from the 1 September call note" and judge it.
- **Correct, don't delete.** A contact who left is an `update`: it stays in the account's history. A note filed on the wrong account is `never_true`.

## Before you try it

- The snippet needs a live key. In test mode each sentence is stored as given: replacing older facts and applying `occurred_at` need a live key.
- A free test key (no card) reaches a sandbox with a demo person, Mia, who moved from Lyon to Paris. Recall "Where Mia lives" with `as_of` set to 2026-02-01 and her earlier city comes back.
- The service is in public beta: storing, recall, `as_of`, corrections and history are in preview.
- Export and delete of one end user are free, one call each.

## Try it

Get a free test key, try `as_of` on the demo person, then run the snippet with a live key: https://dev-brain.ai-no-te.io/?ref=devto-sales-call-notes
