// Remembering Concierge — AINS Brain runnable sample app.
// Demonstrates 5 core capabilities with the official `ains-brain` SDK:
//   1. Store dated facts across sessions (`retain`)
//   2. Point-in-time (`as_of`) vs. current `recall` with verbatim `source_text`
//      (uses pre-seeded Mia demo under `ainsb_test_...` keys; live supersession under `ainsb_live_...` keys)
//   3. Deterministic correction (`never_true`) using `fact.id`
//   4. Plain JSON privacy export (`exportUser`)
//   5. Free hard-delete with receipt (`deleteUser`)
//
// Run (Node 22.6+):
//   npm install
//   AINS_BRAIN_API_KEY=ainsb_test_... npm start

import { AinsBrain, isPending } from "ains-brain";

const apiKey = process.env.AINS_BRAIN_API_KEY;
if (!apiKey) {
  console.error("Set AINS_BRAIN_API_KEY (a free ainsb_test_... key or live key) and re-run.");
  process.exit(1);
}

const isTestKey = apiKey.startsWith("ainsb_test_");
const brain = new AinsBrain({
  apiKey,
  ...(process.env.AINS_BRAIN_BASE_URL ? { baseUrl: process.env.AINS_BRAIN_BASE_URL } : {}),
});

const userId = `concierge-demo-${Date.now()}`;

async function retainAndWait(text: string, occurredAt?: string) {
  const res = await brain.retain({
    user_id: userId,
    text,
    ...(occurredAt ? { occurred_at: occurredAt } : {}),
  });
  if (isPending(res)) {
    return brain.waitForRequest(res);
  }
  return res;
}

async function main() {
  console.log(`\n=== Remembering Concierge (${isTestKey ? "sandbox test key" : "live key"} · user_id: ${userId}) ===\n`);

  // 1. Session 1 (January)
  console.log("1) Session 1 (10 Jan 2026): storing initial profile...");
  const s1 = await retainAndWait(
    "Ship orders to 14 Northbourne Ave, Canberra 2601. Billing stays PO Box 42. I am allergic to peanuts.",
    "2026-01-10T09:00:00Z",
  );
  console.log("   Result:", "facts" in s1 ? `${s1.facts.length} fact(s) stored (${s1.units} units)` : `status=${s1.status}`);

  // 2. Session 2 (September — user moves)
  console.log("\n2) Session 2 (12 Sep 2026): user moves to Sydney...");
  const s2 = await retainAndWait(
    "We moved to 88 George St, Sydney 2000 last week. Keep billing at PO Box 42.",
    "2026-09-12T14:05:00Z",
  );
  console.log("   Result:", "facts" in s2 ? `${s2.facts.length} fact(s) stored (${s2.units} units)` : `status=${s2.status}`);

  // 3. Recall NOW vs. Point-in-time (as_of)
  if (isTestKey) {
    console.log("\n3) Point-in-time recall (`as_of`) on pre-seeded sandbox demo (Mia: Lyon -> Paris):");
    const miaNow = await brain.recall({ user_id: userId, query: "Where does Mia live?" });
    const miaFeb = await brain.recall({
      user_id: userId,
      query: "Where does Mia live?",
      as_of: "2026-02-01T00:00:00Z",
    });
    console.log("   [NOW]       ", miaNow.facts.slice(0, 1).map((f) => `${f.fact} (source: "${f.source_text}")`));
    console.log("   [AS OF FEB] ", miaFeb.facts.slice(0, 1).map((f) => `${f.fact} (status: ${f.status})`));
    console.log("   (Tip: live supersession & occurred_at on newly retained text run on `ainsb_live_...` keys.)");
  } else {
    console.log("\n3) Recalling shipping address NOW vs. as_of 1 Jun 2026:");
    const nowRecall = await brain.recall({ user_id: userId, query: "Where should we ship this order?" });
    const juneRecall = await brain.recall({
      user_id: userId,
      query: "Where should we ship this order?",
      as_of: "2026-06-01T00:00:00Z",
    });
    console.log("   [NOW]      ", nowRecall.facts.slice(0, 2).map((f) => `${f.fact} (source: "${f.source_text}")`));
    console.log("   [AS OF JUN]", juneRecall.facts.slice(0, 2).map((f) => `${f.fact} (status: ${f.status})`));
  }

  // 4. Deterministic correction (never_true) using fact.id
  console.log("\n4) Storing a mistaken fact and hiding it with never_true:");
  const mistaken = await retainAndWait("I own two golden retrievers.", "2026-09-13T10:00:00Z");
  const badFactId = "facts" in mistaken ? mistaken.facts[0]?.id : undefined;
  if (badFactId) {
    const corr = await brain.correct({
      user_id: userId,
      fact_id: badFactId,
      kind: "never_true",
      note: "User clarified those were their sister's dogs.",
    });
    if (isPending(corr)) {
      await brain.waitForRequest(corr);
    }
    const afterCorrect = await brain.recall({ user_id: userId, query: "Do they own dogs?" });
    const stillThere = afterCorrect.facts.some((f) => f.id === badFactId);
    console.log("   Corrected fact.id:", badFactId, "| still returned in recall:", stillThere);
  }

  // 5. Privacy exit: plain JSON export + free hard-delete receipt
  console.log("\n5) Privacy exit (export + hard delete):");
  const exported = await brain.exportUser(userId);
  console.log("   Exported sections:", Object.keys(exported.sections).length);

  const deleted = await brain.deleteUser(userId);
  console.log("   Deleted:", deleted.deleted, "| receipt_id:", deleted.receipt_id);
  console.log("\nDone!\n");
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
