# Remembering Concierge — AINS Brain Sample App

A self-contained, runnable TypeScript sample app built on the official [`ains-brain`](https://www.npmjs.com/package/ains-brain) SDK.

It walks through 5 real moments for a returning user:
1. **Session 1 (Jan)** — stores shipping address, billing address, and preferences (`retain`).
2. **Session 2 (Sep)** — user moves cities; old address is superseded while billing stays untouched (`retain`).
3. **Current vs. historical recall** — compares `recall` now vs. `as_of: "2026-06-01T00:00:00Z"` with verbatim `source_text`.
4. **Deterministic correction** — purges a wrong fact across all future queries with `kind: "never_true"`.
5. **Privacy exit** — runs a 1-call plain JSON `exportUser` and hard `deleteUser` with a receipt (always US$0).

## Run it in 30 seconds

Requires Node 22.6+ (runs TypeScript natively — no build step). Works with a free `ainsb_test_...` test key or a live key:

```bash
git clone https://github.com/union-mate/ains-brain-sdk.git
cd ains-brain-sdk/examples/concierge
npm install
AINS_BRAIN_API_KEY=ainsb_test_... npm start
```
