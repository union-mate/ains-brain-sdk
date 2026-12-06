// Quickstart. Part 1 runs with a free test key (no card, never charged): store and recall, the canned demo person's history,
// a correction, export, delete. Part 2 needs a live key: changes over time (occurred_at, supersession, as_of).
// Run: AINS_BRAIN_API_KEY=<test key> [AINS_BRAIN_LIVE_KEY=<live key>] node quickstart.ts   (Node 22+: add --experimental-strip-types)
// --- setup
import { AinsBrain } from "../src/index.ts";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY!, baseUrl: process.env.AINS_BRAIN_BASE_URL });
const user_id = "example-user-1"; // your own id for the end user, never an email

// --- retain
// In test mode a write is stored as given: one fact per sentence, no supersession, and occurred_at is not
// applied. Changes over time need a live key (part 2).
await brain.retain({ user_id, text: "My city is Paris." });

// --- recall
const found = await brain.recall({ user_id, query: "Which city?" });
console.log("Recalled:", found.facts[0].fact, "— from:", found.facts[0].source_text);

// --- demo
// Every end user of a test key also starts with a canned demo person, Mia, who moved from Lyon to Paris.
const mia = await brain.recall({ user_id, query: "Where Mia lives" });
console.log("Demo:", mia.facts[0].fact, "—", mia.facts[0].why);
const lyon = await brain.history(user_id, "demo_02"); // her earlier city, kept as history
console.log("Demo history:", lyon.fact.fact, "—", lyon.changes.map((c) => c.kind + (c.by ? ` by "${c.by.fact}"` : "")).join(" → "));

const before = await brain.recall({ user_id, query: "Where Mia lives", as_of: "2026-02-01T00:00:00Z" }); // as_of works on the demo person: then, Lyon
console.log("Demo as of February:", before.facts[0].fact);

// --- correct
// The user says it was never true: it leaves every answer, in test mode too.
const cat = (await brain.recall({ user_id, query: "cat" })).facts[0];
await brain.correct({ user_id, fact_id: cat.id, kind: "never_true", note: "I never had a cat." });
console.log(`Corrected: "${cat.fact}" — recalled now:`, (await brain.recall({ user_id, query: "cat" })).facts.length);

// --- export
const exported = await brain.exportUser(user_id);
console.log("Exported", Object.keys(exported.sections).join(", "));

// --- delete
const receipt = await brain.deleteUser(user_id);
console.log(`Deleted: ${receipt.deleted}, receipt ${receipt.receipt_id}`);

// --- live
// Part 2, with a live key (real memory, charged): a change keeps the old fact as history, and as_of answers as things stood.
if (!process.env.AINS_BRAIN_LIVE_KEY) { console.log("Part 2 needs a live key: set AINS_BRAIN_LIVE_KEY."); process.exit(0); }
const live = new AinsBrain({ apiKey: process.env.AINS_BRAIN_LIVE_KEY, baseUrl: process.env.AINS_BRAIN_BASE_URL });
await live.retain({ user_id, text: "My city is Paris.", occurred_at: "2026-01-10T09:00:00Z" });
await live.retain({ user_id, text: "My city is Tokyo.", occurred_at: "2026-06-01T09:00:00Z" });
const now = await live.recall({ user_id, query: "Which city?" });
console.log("Now:", now.facts[0].fact);
const then = await live.recall({ user_id, query: "Which city?", as_of: "2026-03-01T00:00:00Z" });
console.log("Then (March):", then.facts[0].fact);
await live.deleteUser(user_id);
