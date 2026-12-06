# ains-brain

Official TypeScript / JavaScript client for the **AINS Brain** long-term memory API.

- Full TypeScript types generated from OpenAPI 3.0 (`paths`, `components`)
- Automatic `Idempotency-Key` on writes with safe retries & `Retry-After` support
- Built-in `202` pending write polling (`waitForRequest`), `as_of` point-in-time recall, deterministic corrections, and `asUserId` sharing grants
- Runs on Node 18+, Deno, Bun, and modern browsers

## Install

```bash
npm install ains-brain
```

## Quickstart

```ts
import { AinsBrain } from "ains-brain";

const brain = new AinsBrain({
  apiKey: process.env.AINS_BRAIN_API_KEY!,
});

// 1. Store what a user said
await brain.retain({
  user_id: "user-1",
  text: "We moved to Sydney last week.",
});

// 2. Recall current facts (with verbatim source_text and history)
const { facts } = await brain.recall({
  user_id: "user-1",
  query: "Where does this user live?",
});
```

## Operations

- `retain`, `recall`, `correct`, `listFacts`, `iterFacts`, `history`
- `getRequest`, `waitForRequest`
- `exportUser`, `deleteUser`
- `createGrant`, `listGrants`, `revokeGrant`, `listAccess`
- `status`, `health`

## License

MIT
