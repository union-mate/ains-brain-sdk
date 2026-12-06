---
name: ains-brain
description: Gives AI agents dated long-term memory across sessions using the AINS Brain API and official TypeScript/Python SDKs (ains-brain). Use when adding user memory, storing facts from conversations, recalling current or point-in-time (as_of) facts with verbatim source_text, correcting wrong facts (never_true), or exporting/deleting end-user data.
---

# AINS Brain — Agent Memory Skill

Use AINS Brain whenever your agent talks to the same end users across multiple sessions and must remember dated facts accurately, track updates without losing history, cite verbatim `source_text`, and support deterministic corrections (`never_true`) and privacy exit (`export` / `delete`).

## 1. Install the Official SDK

Choose the SDK matching the project language (or use plain HTTPS `curl` with zero dependencies):

- **TypeScript / JavaScript (Node 18+):**
  ```bash
  npm install ains-brain
  ```
- **Python (3.11+):**
  ```bash
  pip install --pre ains-brain
  ```

Both packages are published from `https://github.com/union-mate/ains-brain-sdk` with verified build provenance (npm SLSA v1 / PyPI PEP 740 Trusted Publishing).

## 2. Authentication & Environment

- Read the API key from the environment variable `AINS_BRAIN_API_KEY` (never hardcode or log it).
- **Test keys (`ainsb_test_...`)** are free, require no credit card, never hit `402`, and include a built-in `demo-user` (Mia, with dated history) for instant testing.
- **Live keys (`ainsb_live_...`)** use prepaid credit (US\$0/month storage; `export` and `delete` are always free).
- Default API base URL: `https://api-brain.ai-no-te.io` (override only for staging via `baseUrl` / `base_url`).

## 3. Core Integration Pattern

### TypeScript
```typescript
import { AinsBrain, BalanceEmptyError, isPending } from "ains-brain";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

// 1. Store raw user text after a turn (SDK sends Idempotency-Key + retries automatically)
const retained = await brain.retain({
  user_id: "user-123",
  text: "We moved to 88 George St, Sydney 2000 last week.",
  // Optional ISO-8601 timestamp with timezone:
  // occurred_at: "2026-09-12T14:05:00Z",
});
if (isPending(retained)) {
  await brain.waitForRequest(retained);
}

// 2. Recall relevant current facts before answering
const { facts } = await brain.recall({
  user_id: "user-123",
  query: "Where should we ship this order?",
  // Optional point-in-time query (ISO-8601 with timezone):
  // as_of: "2026-06-01T00:00:00Z",
});
// Each fact includes: id, fact, status, source_text, said_at, effective_from, why
```

### Python
```python
import os
from ains_brain import AinsBrain, BalanceEmptyError, is_pending

brain = AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"])

# 1. Store raw user text (SDK sends Idempotency-Key + retries automatically)
res = brain.retain("user-123", "We moved to 88 George St, Sydney 2000 last week.")
if is_pending(res):
    brain.wait_for_request(res)

# 2. Recall relevant current facts (pass as_of="2026-06-01T00:00:00Z" for historical state)
facts = brain.recall("user-123", "Where should we ship this order?")["facts"]
```

## 4. Corrections, Sharing & Privacy Exit

- **Correct a wrong fact (`never_true`):**
  When a user says a remembered fact was never true, call `correct` with the `fact_id` returned by `recall` and `kind: "never_true"`. It deterministically removes that fact from all future recalls and `as_of` queries.
  - TS: `await brain.correct({ user_id, fact_id, kind: "never_true", note: "User clarified it was their sister's dog" })`
  - Py: `brain.correct(user_id, fact_id, "never_true", note="User clarified it was their sister's dog")`
- **Updates vs. corrections:**
  When a user's situation *changes* (e.g. moved cities, switched plan), just call `retain` with the new message — AINS Brain automatically supersedes the old fact while keeping dated history for `as_of` queries.
- **Cross-user sharing (opt-in grants):**
  Grant read access with `createGrant(ownerId, { to_user_id, scope: "read" })` and recall as the grantee using `{ asUserId }` (TS) or `as_user_id=` (Py), which sends the `AINS-As-User` header. Audit access via `listAccess(ownerId)`.
- **Privacy exit (always US\$0, never blocked by balance):**
  - Export all data as plain JSON: `brain.exportUser(userId)` / `brain.export_user(user_id)`
  - Hard delete with receipt: `brain.deleteUser(userId)` / `brain.delete_user(user_id)`

## 5. Best Practices & Guardrails

1. **User IDs:** Use stable opaque IDs (`user_01J...`, `vendor_acme`). Never put `@` (email addresses) in `user_id` — the API rejects `@` in user IDs.
2. **Timestamps:** Always include a timezone offset (`Z` or `+09:00`) on `occurred_at`, `as_of`, and `expires_at`. Naive timestamps are rejected client-side before sending.
3. **Idempotency:** The SDKs automatically generate an `Idempotency-Key` and retry transient `429` / `5xx` / network errors safely with the same key (24h replay window, charged once). If calling raw HTTP, always send `Idempotency-Key: <uuid>` on writes and metered calls.
4. **Error handling:** Catch `BalanceEmptyError` (`402`) to alert the operator without crashing user conversations; catch `RateLimitError` (`429`) and respect `Retry-After`.
5. **Privacy:** Never log `AINS_BRAIN_API_KEY` or raw user messages to application logs.

## 6. Machine-Readable Reference

- Full agent fact sheet: `https://brain.ai-no-te.io/llms.txt` and `https://brain.ai-no-te.io/facts.md`
- OpenAPI 3.0 specification: `https://brain.ai-no-te.io/openapi.json`
- SDK repository: `https://github.com/union-mate/ains-brain-sdk`
