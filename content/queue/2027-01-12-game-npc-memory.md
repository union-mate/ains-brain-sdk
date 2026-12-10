---
title: "Your NPC still greets a ranger who became a mage"
tags: gamedev, ai, memory, typescript
canonical_url: "https://dev-brain.ai-no-te.io/docs/use-cases/game-npc-memory"
publish_on: 2027-01-12
---

In March a player tells the blacksmith in your game: "My character's class is ranger." The blacksmith remembers, and for months offers bowstrings and quivers. In October the player says: "I switched my character's class to mage." The blacksmith nods along. The next time the player walks in, the blacksmith holds up a new longbow: "Made this one with you in mind, ranger."

One line of dialogue, and the world feels like a stage set. Players forgive a lot, but an NPC that claims to know them and then gets them wrong breaks the spell faster than one that never claimed to remember at all.

## Why NPC memory goes stale

Talking NPCs usually remember through a log of what the player said, or a running summary. Both keep every version of the player's story. When the NPC asks its memory "what class is this player?", the March sentence and the October sentence both match, and nothing in the text marks one as over.

Games add their own twists:

- **Players change things on purpose.** Class, faction, name, home town, a rival who became a friend. Change is part of play.
- **The past still matters.** A good NPC line is "You were a ranger when we met. Suits you, the robe." That needs the old fact and the new one, in order.
- **Typos and mix-ups happen.** A player who typed into the wrong game, or who was role-playing a different character, needs a way to say "that was never true" and have it stay gone.

## Dated facts, corrections and as_of

AINS Brain is a memory API that keeps dated facts per end user (here, per player). Each write records what the player said and when. When a newer fact covers the same thing, it replaces the older one for questions about now, and the older one stays in history. Recall returns facts with the sentence each came from. `as_of` answers as things stood on a date, and `history` lists every change to one fact, oldest first. Corrections come in two kinds: `update` (it was true and no longer is) and `never_true` (it was never right; it leaves every answer).

## The code

Install the TypeScript client with `npm install ains-brain`. On your game server:

```ts
import { AinsBrain } from "ains-brain";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });
const player = "player-5530"; // your own id for the player, never an email

await brain.retain({ user_id: player, text: "My character's class is ranger.", occurred_at: "2026-03-02T19:00:00Z" });
await brain.retain({ user_id: player, text: "I switched my character's class to mage.", occurred_at: "2026-10-05T19:00:00Z" });

const query = "What class is my character?";
const now = (await brain.recall({ user_id: player, query })).facts[0];
const before = (await brain.recall({ user_id: player, query, as_of: "2026-06-01T00:00:00Z" })).facts[0];

// What became of the old fact: recorded, then replaced.
const past = await brain.history(player, before.id);
console.log(now.fact, "| was:", past.fact.fact, "|", past.changes.map((c) => c.kind).join(" → "));
```

`now` is what the blacksmith should greet. `before` and its history give you the callback line: the NPC knows the player was a ranger and that it changed, not just that two class names exist. The same pattern works for any NPC and any fact the player can change, and every NPC reads the same memory, so the innkeeper and the blacksmith never disagree about who the player is.

If the player says the ranger line was typed into the wrong game:

```ts
await brain.correct({ user_id: player, fact_id: before.id, kind: "never_true", note: "Typed in the wrong game." });
```

## Putting it in the dialogue loop

- **Before an NPC speaks**, recall the few facts its lines depend on (class, faction, last quest) and pass them, with their dates, to whatever writes the line.
- **After the player states something about themselves**, call `retain` with the real time it was said (a timestamp with a time zone, not a date on the game's calendar).
- **Keep writes short.** One sentence that says one thing is easiest to replace or correct later.
- **Keep the API key on your server.** The game client talks to your server, never to the memory directly.

Export and delete of one player's memory are free, one call each, which covers "delete my data" requests.

## Before you try it

- The snippet needs a live key. In test mode each sentence is stored as given: replacing older facts and applying `occurred_at` need a live key.
- A free test key (no card) reaches a sandbox with a demo person, Mia, who moved from Lyon to Paris. Recall "Where Mia lives" with `as_of` set to 2026-02-01 and her earlier city comes back.
- The service is in public beta: storing, recall, `as_of`, corrections and history are in preview.

## Try it

Get a free test key, try `as_of` on the demo person, then run the snippet with a live key: https://dev-brain.ai-no-te.io/?ref=devto-game-npc-memory
