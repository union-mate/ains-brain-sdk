// Remembering Concierge — AINS Brain runnable sample app.
// Shows 4 real moments for a returning user:
//   1. Session 1 (Jan): store initial shipping address & preferences
//   2. Session 2 (Sep): user moves — old address is superseded, not erased
//   3. Recall now vs. point-in-time (as_of June) with verbatim source_text
//   4. Deterministic correction (never_true) + 1-call privacy exit (export + hard delete)
//
// Run:
//   npm install
//   AINS_BRAIN_API_KEY=ainsb_test_... npm start

import { AinsBrain, isPending } from "ains-brain";

const apiKey = process.env.AINS_BRAIN_API_KEY;
if (!apiKey) {
  console.error("Set AINS_BRAIN_API_KEY (a free ainsb_test_... key or live key) and re-run.");
  process.exit(1);
}

const brain = new AinsBrain({
  apiKey,
  ...(process.env.AINS_BRAIN_BASE_URL ? { baseUrl: process.env.AINS_BRAIN_BASE_URL } : {}),
});

const userId = `concierge-demo-${Date.now()}`;

async function retainAndWait(text: string, occurredAt: string) {
  const res = await brain.retain({ user_id: userId, text, occurred_at: occurredAt });
  if (isPending(res)) {
    return brain.waitForRequest(res);
  }
  return res;
}

async function main() {
  console.log(`\n=== Remembering Concierge (user_id: ${userId}) ===\n`);

  // 1. Session 1 (January)
  console.log("1) Session 1 (10 Jan 2026): storing initial profile...");
  const s1 = await retainAndWait(
    "Ship orders to 14 Northbourne Ave, Canberra 2601. Billing stays PO Box 42. I prefer window seats and I am allergic to peanuts.",
    "2026-01-10T09:00:00Z",
  );
  console.log("   Stored facts:", "facts" in s1 ? s1.facts.length : "settled");

  // 2. Session 2 (September — user moves)
  console.log("\n2) Session 2 (12 Sep 2026): user moves to Sydney...");
  const s2 = await retainAndWait(
    "We moved to 88 George St, Sydney 2000 last week. Keep billing at PO Box 42.",
    "2026-09-12T14:05:00Z",
  );
  console.log("   Stored facts:", "facts" in s2 ? s2.facts.length : "settled");

  // 3. Recall NOW vs. Point-in-time (as_of June)
  console.log("\n3) Recalling shipping address NOW vs. as_of 1 Jun 2026:");
  const nowRecall = await brain.recall({ user_id: userId, query: "Where should we ship this order?" });
  console.log("   [NOW]      ", nowRecall.facts.slice(0, 2).map((f) => `${f.fact} (source: "${f.source_text}")`));

  const juneRecall = await brain.recall({
    user_id: userId,
    query: "Where should we ship this order?",
    as_of: "2026-06-01T00:00:00Z",
  });
  console.log("   [AS OF JUN]", juneRecall.facts.slice(0, 2).map((f) => `${f.fact} (status: ${f.status})`));

  // 4. Deterministic correction (never_true) on a mistaken fact
  console.log("\n4) Storing a mistaken fact and purging it with never_true:");
  const mistaken = await retainAndWait("I own two golden retrievers.", "2026-09-13T10:00:00Z");
  const badFactId = "facts" in mistaken ? mistaken.facts[0]?.id : undefined;
  if (badFactId) {
    await brain.correct({
      user_id: userId,
      fact_id: badFactId,
      kind: "never_true",
      note: "User clarified those were their sister's dogs.",
    });
    const afterCorrect = await brain.recall({ user_id: userId, query: "Do they own dogs?" });
    console.log("   Corrected fact_id:", badFactId, "| dog facts remaining:", afterCorrect.facts.length);
  }

  // 5. Privacy exit: plain JSON export + hard delete receipt (always US$0)
  console.log("\n5) Privacy exit (export + hard delete — always US$0):");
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
