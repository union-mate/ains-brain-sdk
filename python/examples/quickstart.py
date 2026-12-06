"""Quickstart. Part 1 runs with a free test key (no card, never charged): store and recall, the canned demo person's history,
a correction, export, delete. Part 2 needs a live key: changes over time (occurred_at, supersession, as_of).
Run: AINS_BRAIN_API_KEY=<test key> [AINS_BRAIN_LIVE_KEY=<live key>] python3 quickstart.py"""
# --- setup
import os
import sys

from ains_brain import DEFAULT_BASE_URL, AinsBrain

brain = AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"], base_url=os.environ.get("AINS_BRAIN_BASE_URL", DEFAULT_BASE_URL))
user_id = "example-user-1"  # your own id for the end user, never an email

# --- retain
# In test mode a write is stored as given: one fact per sentence, no supersession, and occurred_at is not
# applied. Changes over time need a live key (part 2).
brain.retain(user_id, "My city is Paris.")

# --- recall
found = brain.recall(user_id, "Which city?")
print("Recalled:", found["facts"][0]["fact"], "— from:", found["facts"][0].get("source_text"))

# --- demo
# Every end user of a test key also starts with a canned demo person, Mia, who moved from Lyon to Paris.
mia = brain.recall(user_id, "Where Mia lives")
print("Demo:", mia["facts"][0]["fact"], "—", mia["facts"][0]["why"])
lyon = brain.history(user_id, "demo_02")  # her earlier city, kept as history
print("Demo history:", lyon["fact"]["fact"], "—",
      " → ".join(c["kind"] + (f' by "{c["by"]["fact"]}"' if c.get("by") else "") for c in lyon["changes"]))

before = brain.recall(user_id, "Where Mia lives", as_of="2026-02-01T00:00:00Z")  # as_of works on the demo person: then, Lyon
print("Demo as of February:", before["facts"][0]["fact"])

# --- correct
# The user says it was never true: it leaves every answer, in test mode too.
cat = brain.recall(user_id, "cat")["facts"][0]
brain.correct(user_id, cat["id"], "never_true", note="I never had a cat.")
print(f'Corrected: "{cat["fact"]}" — recalled now:', len(brain.recall(user_id, "cat")["facts"]))

# --- export
exported = brain.export_user(user_id)
print("Exported", ", ".join(exported["sections"]))

# --- delete
receipt = brain.delete_user(user_id)
print(f"Deleted: {str(receipt['deleted']).lower()}, receipt {receipt['receipt_id']}")

# --- live
# Part 2, with a live key (real memory, charged): a change keeps the old fact as history, and as_of answers as things stood.
if not os.environ.get("AINS_BRAIN_LIVE_KEY"):
    print("Part 2 needs a live key: set AINS_BRAIN_LIVE_KEY.")
    sys.exit(0)
live = AinsBrain(api_key=os.environ["AINS_BRAIN_LIVE_KEY"], base_url=os.environ.get("AINS_BRAIN_BASE_URL", DEFAULT_BASE_URL))
live.retain(user_id, "My city is Paris.", occurred_at="2026-01-10T09:00:00Z")
live.retain(user_id, "My city is Tokyo.", occurred_at="2026-06-01T09:00:00Z")
now = live.recall(user_id, "Which city?")
print("Now:", now["facts"][0]["fact"])
then = live.recall(user_id, "Which city?", as_of="2026-03-01T00:00:00Z")
print("Then (March):", then["facts"][0]["fact"])
live.delete_user(user_id)
