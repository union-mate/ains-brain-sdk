---
name: ains-brain
description: Gives AI agents dated long-term memory across sessions using the AINS Brain API and official TypeScript, Python, Go, and Rust SDKs (ains-brain). Use when adding user memory, storing facts from conversations, recalling current or point-in-time (as_of) facts with verbatim source_text, correcting wrong facts (update or never_true), sharing memory via grants, or exporting/deleting end-user data.
---

# AINS Brain — Production Agent Memory Skill

Use AINS Brain whenever your agent talks to the same end users across multiple sessions and must keep dated facts accurate over time, track updates without losing history, cite verbatim `source_text`, and support deterministic corrections and one-call privacy exit (`export` / `delete`).

## 1. Install the Official SDK

Choose the SDK matching the project language (or call plain HTTPS with zero dependencies):

- **TypeScript / JavaScript (Node 18+):**
  ```bash
  npm install ains-brain
  ```
- **Python (3.11+):**
  ```bash
  pip install --pre ains-brain
  ```
- **Go (1.22+, zero external dependencies):**
  ```bash
  go get github.com/union-mate/ains-brain-sdk/go@v0.1.0-beta.1
  ```
- **MCP Server (Claude Desktop / Claude Code / Cursor / Windsurf / Antigravity):**
  ```bash
  npx -y ains-brain-mcp
  ```
- **Rust (2021 edition, async `tokio` + `rustls`):**
  ```toml
  ains-brain = { git = "https://github.com/union-mate/ains-brain-sdk", tag = "rust/v0.1.0-beta.1" }
  ```

All official SDKs are maintained in `https://github.com/union-mate/ains-brain-sdk` (TypeScript on npm with SLSA v1 provenance; Python on PyPI via PEP 740 Trusted Publishing; Go module & Rust crate tested on CI).

## 2. Authentication, Environments & Sandbox Behavior

- Read the API key from `AINS_BRAIN_API_KEY` **on the server only** (never expose keys in browser bundles or logs).
- **Test keys (`ainsb_test_...`)** are free, require no credit card, and never hit `402`.
  - Every end user under a test key includes the pre-seeded **Mia** demo history (e.g., `as_of: "2026-02-01T00:00:00Z"` returns Lyon vs. current Paris; `history(user_id, "demo_02")` shows her change log).
  - Scratch data written under a test key resets after 24 hours; in sandbox mode, newly retained text stores one fact per sentence **without supersession** and ignores `occurred_at`. Use a live key to test live supersession.
- **Live keys (`ainsb_live_...`)** use prepaid USD credit (US\$0/month storage; `delete` and grant calls are free, and `export` / `delete` are never blocked by a \$0 balance).
- Default API base URL: `https://api-brain.ai-no-te.io` (override only for staging via `baseUrl` / `base_url`).
- Unauthenticated health checks: `brain.status()` / `brain.health()`.

## 3. Session Memory Lifecycle (When to Retain & Recall)

1. **Before answering a returning user (`recall`):** pass the user's current question or topic as `query` (max `1,000` chars; `limit` 1–50, default 10).
   - Each returned `RecalledFact` has **`id`** (use `fact.id` — **not** `fact.fact_id` — when calling `correct` or `history`), `fact`, `status` (`"current"`, `"scheduled"`, or `"standing"` — treat `"standing"` facts as persistent rules for every reply), `source_text`, `said_at`, `effective_from`, and `why`.
   - Pass `as_of` (ISO-8601 with timezone, e.g. `"2026-06-01T00:00:00Z"`) to query what was true at any past point in time.
2. **After a user turn containing durable facts or changes (`retain`):**
   - Retain user utterances that state preferences, addresses, roles, plans, relationships, or changes.
   - **Skip filler turns** (`"ok"`, `"thanks"`, `"got it"`) and **do not retain assistant replies or full chat transcripts** — billing is 1 unit per 4 UTF-8 bytes rounded up (`text` max `32,000` UTF-8 bytes).
   - Exact duplicate text is idempotent: `RetainResponse.already_stored === true` with `units: 0`.
   - Pass `occurred_at` (ISO-8601 with timezone) when backfilling historical logs; omit it for live turns (defaults to now).

### TypeScript
```typescript
import { AinsBrain, isPending, BalanceEmptyError } from "ains-brain";

const brain = new AinsBrain({ apiKey: process.env.AINS_BRAIN_API_KEY! });

// 1. Store raw user text (auto Idempotency-Key + retries on 429/5xx/network)
const retained = await brain.retain({
  user_id: "user_123",
  text: "We moved to 88 George St, Sydney 2000 last week.",
  // occurred_at: "2026-09-12T14:05:00Z", // optional zoned ISO-8601
});
if (isPending(retained)) {
  // For interactive apps, persist { request_id, idempotency_key } and poll asynchronously;
  // for background workers, waitForRequest polls up to 420s:
  const settled = await brain.waitForRequest(retained);
  // Check settled.status: "stored" | "not_stored" | "review" | "pending"
}

// 2. Recall relevant facts before answering
const { facts, units } = await brain.recall({
  user_id: "user_123",
  query: "Where should we ship this order?",
  // as_of: "2026-06-01T00:00:00Z", // optional zoned ISO-8601
});
// Each fact has: fact.id, fact.fact, fact.status, fact.source_text, fact.said_at, fact.why
```

### Python
```python
import os
from ains_brain import AinsBrain, is_pending, BalanceEmptyError

with AinsBrain(api_key=os.environ["AINS_BRAIN_API_KEY"]) as brain:
    res = brain.retain("user_123", "We moved to 88 George St, Sydney 2000 last week.")
    if is_pending(res):
        settled = brain.wait_for_request(res)
        # Check settled["status"]: "stored" | "not_stored" | "review" | "pending"

    recalled = brain.recall("user_123", "Where should we ship this order?")
    facts = recalled["facts"]  # each item has fact["id"], fact["fact"], fact["source_text"], fact["status"]
```

## 4. Corrections, History, Listing & Multi-User Sharing

- **Updates vs. corrections (`fact.id` → `fact_id`):**
  - When a user's situation *changes*, call `retain` with the new message — AINS Brain automatically supersedes the old fact while keeping dated history.
  - To explicitly close a fact that *was* true in the past without a replacement message, use `kind: "update"`.
  - When a remembered fact was **never true**, call `correct` with `kind: "never_true"` (owner-only). It hides that fact from every future `recall` and `list` query.
  - Note: `correct` can also return `202 Pending` — always check `isPending` / `is_pending`.
  - TS: `await brain.correct({ user_id, fact_id: fact.id, kind: "never_true", note: "Clarified by user" })`
  - Py: `brain.correct(user_id, fact["id"], "never_true", note="Clarified by user")`
- **Fact history & full listing:**
  - Change log (oldest-first): `brain.history(userId, fact.id)` / `brain.history(user_id, fact["id"])`.
  - Paginated listing (pinned to first page's `as_of`): `brain.listFacts(userId, { as_of, limit, cursor })` or `brain.iterFacts(userId)` (Python: `brain.list_facts(...)` / `brain.iter_facts(...)`).
- **Opt-in cross-user sharing (grants):**
  - Scopes: `"read"` (recall/list/history) or `"read_write"` (adds `retain` and `"update"` corrections; **never** `"never_true"`, `export`, `delete`, or grant management). Optional zoned `expires_at`.
  - TS: `await brain.createGrant(ownerId, { to_user_id: "bob", scope: "read", expires_at })`, `brain.listGrants(ownerId)`, `brain.revokeGrant(ownerId, grantId)` (immediate), `brain.listAccess(ownerId)`. Act as grantee via `{ asUserId: "bob" }` (`AINS-As-User` header).
  - Py: `brain.create_grant(owner_id, "bob", "read", expires_at=...)`, `brain.list_grants(owner_id)`, `brain.revoke_grant(owner_id, grant_id)`, `brain.list_access(owner_id, limit=20)`. Act as grantee via `as_user_id="bob"`.
- **Privacy exit (never blocked by balance):**
  - Plain JSON export: `brain.exportUser(userId)` / `brain.export_user(user_id)`
  - Hard delete with receipt (US\$0): `brain.deleteUser(userId)` / `brain.delete_user(user_id)`

## 5. Pending Writes (`202`) & Error Handling

Writes (`retain`, `correct`) can take up to 240s on the gateway (`writeTimeoutMs` defaults to 300s) and may answer `202 Pending` with `{ request_id, idempotency_key }`:
- Do **not** block interactive chat turns synchronously on `waitForRequest` (420s default); persist `{ request_id, idempotency_key }` and poll `getRequest` / `get_request`.
- Handle `RequestStatus.status`:
  - `"stored"` — complete (check `charged`).
  - `"not_stored"` — nothing written; safe to resend **with the same `idempotency_key`**.
  - `"review"` — queued for operator settlement; never double-charged; do **not** resend with the same key.
  - `"pending"` — still running; keep polling, never resend with a new key.

### Error Taxonomy (All subclass `AinsBrainError` with `status`, `code`, `requestId`, `idempotencyKey`)
- **Auto-retried by SDK (default `maxRetries: 2`, same `Idempotency-Key`):**
  `RateLimitError` (429, honors `Retry-After`), `NotStoredError` (502), `TemporarilyUnavailableError` (503), `UnavailableError` (5xx), `IdempotencyInProgressError` (409 in flight), `ConnectionError` (network/timeout — if retries exhaust on a write, resend **only** with `err.idempotencyKey` / `err.idempotency_key`).
- **Not retried — handle explicitly:**
  `InvalidRequestError` (400), `AuthenticationError` (401), `BalanceEmptyError` (402 — alert operator, degrade gracefully), `ReadOnlyKeyError` (403), `NotFoundError` (404), `ConflictError` (409 — fact already closed), `IdempotencyConflictError` (409 — key reused with different body), `UnderReviewError` (409 `under_review` — check `err.firstRequestId` via `getRequest`, send new work with a new key), `TooLargeError` (413 — >64 KiB body / >32,000 B text), `AtCapacityError` (503 `at_capacity`).

## 6. Validation & Security Guardrails

1. **User IDs:** Must match `^[A-Za-z0-9._:-]{1,128}$` (no `@`, no spaces, no `/`). Use opaque IDs, never email addresses.
2. **Timestamps:** Always include a timezone offset (`Z` or `+09:00`) on `occurred_at`, `as_of`, and `expires_at` (naive timestamps throw `TypeError` / `ValueError` client-side).
3. **Privacy:** Never log `AINS_BRAIN_API_KEY` or raw user messages.

## 7. Machine-Readable Reference

- Full agent fact sheet: `https://brain.ai-no-te.io/llms.txt` and `https://brain.ai-no-te.io/facts.md`
- OpenAPI 3.0 specification: `https://brain.ai-no-te.io/openapi.json`
- SDK & Sample App repository: `https://github.com/union-mate/ains-brain-sdk`
