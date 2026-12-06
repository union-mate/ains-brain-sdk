// AINS Brain: the TypeScript client. The request and answer types are generated from the gateway's
// OpenAPI document (src/generated/schema.ts, `npm run generate`) and requests are built by openapi-fetch;
// this file is the thin layer on top: retries, idempotency keys, timeouts and typed errors.
// Runs on Node 18+, Deno, Bun and browsers. Keep keys on your server.
import createClient from "openapi-fetch";
import type { components, paths } from "./generated/schema.js"; // type-only: erased at run time

type S = components["schemas"];
export type Time = string; // RFC 3339, e.g. "2026-06-01T09:00:00Z"
export type Fact = S["Fact"];
export type SupersededFact = S["SupersededFact"];
export type RetainRequest = S["RetainRequest"];
export type RetainResult = S["RetainResponse"];
export type RecalledFact = S["RecalledFact"];
export type RecallRequest = S["RecallRequest"];
export type RecallResult = S["RecallResponse"];
export type CorrectionRequest = S["CorrectionRequest"];
export type Correction = S["CorrectionResponse"];
export type FactsPage = S["FactsResponse"];
export type Change = S["Change"];
export type History = S["HistoryResponse"];
export type DeletionReceipt = S["DeleteResponse"];
export type Export = S["ExportResponse"];
export type Health = S["HealthResponse"];
export type Status = S["StatusResponse"];
export type GrantRequest = S["GrantRequest"];
export type Grant = S["GrantInfo"];
export type Grants = S["GrantsResponse"];
export type Access = S["AccessInfo"];
export type AccessRecord = S["AccessResponse"];
export type RequestStatus = S["RequestStatusResponse"];
/** A write whose outcome is not known yet (HTTP 202): it may have been stored. Read its status (getRequest or
 *  waitForRequest) before sending it again. idempotency_key is added by the SDK: the key the write was sent with,
 *  to resend with only if the status says not_stored. */
export type Pending = S["PendingResponse"] & { idempotency_key: string };
export const isPending = (x: unknown): x is Pending => typeof x === "object" && x !== null && (x as any).status === "pending" && typeof (x as any).request_id === "string";
export type { components, paths };

export interface RequestOptions {
  /** Sent as Idempotency-Key; the same key on every retry. Default: a new random key per call. */
  idempotencyKey?: string;
  /** Cancels the call (and its retries). Combined with the client's timeout. */
  signal?: AbortSignal;
  /** Another of your end users acting on user_id's memory under a grant (sent as the AINS-As-User header). */
  asUserId?: string;
}
export interface ClientOptions {
  apiKey: string;
  baseUrl?: string;
  /** Retries after the first try, for network errors, 429 and 5xx. Default 2. */
  maxRetries?: number;
  /** Per try, for reads. Default 30 s. */
  timeoutMs?: number;
  /** Per try, for writes (retain, correct, deleteUser). Default 300 s: the gateway may hold a write up to 240 s
   *  before it answers 202 (pending), and a shorter wait would give up before that answer comes. */
  writeTimeoutMs?: number;
  /** The longest wait between tries, Retry-After included. Default 60 s. */
  maxRetryDelayMs?: number;
  fetch?: typeof fetch;
  /** For tests: replaces the wait between retries. */
  sleep?: (ms: number) => Promise<void>;
}

export class AinsBrainError extends Error {
  /** HTTP status; 0 when no answer came. */
  status: number;
  code: string;
  /** The gateway's request id (X-Request-Id or error.request_id), when the answer had one. */
  requestId?: string;
  /** From Retry-After, when the answer had one. */
  retryAfterMs?: number;
  /** The Idempotency-Key the call was sent with. After a connection error or a timeout the write may have been
   *  stored: resend it only with this same key (a new key could store it twice). */
  idempotencyKey?: string;
  constructor(message: string, status: number, code: string, requestId?: string) {
    super(message); this.name = new.target.name; this.status = status; this.code = code; this.requestId = requestId;
  }
}
export class InvalidRequestError extends AinsBrainError {}
export class AuthenticationError extends AinsBrainError {}
export class BalanceEmptyError extends AinsBrainError {}
export class NotFoundError extends AinsBrainError {}
/** 403: the key can only read (read_only_key). */
export class ReadOnlyKeyError extends AinsBrainError {}
export class ConflictError extends AinsBrainError {}
/** 409 idempotency_conflict: the Idempotency-Key was already used with a different request. */
export class IdempotencyConflictError extends ConflictError {}
/** 409 idempotency_conflict because the first request with this key is still running (not a different request). Retried
 *  with backoff and the same key; thrown when it is still running after the retries. */
export class IdempotencyInProgressError extends IdempotencyConflictError {}
/** 409 under_review (retain only): the first retain with this Idempotency-Key went to review (its outcome could not be told; a person
 *  settles it). Not retried. Read its outcome with `getRequest(firstRequestId)` / `waitForRequest`; send new work with a new key. */
export class UnderReviewError extends ConflictError {
  /** The first request's status URL, as the API sends it (GET it with the same API key). */
  statusUrl?: string;
  /** The first request's id, for getRequest / waitForRequest. */
  firstRequestId?: string;
}
/** The gateway's two 409 idempotency_conflict answers share a code; only the words tell "still running" apart. */
const STILL_RUNNING = /still running|is being created/i;
export class TooLargeError extends AinsBrainError {}
export class RateLimitError extends AinsBrainError {}
export class UnavailableError extends AinsBrainError {}
/** 503 temporarily_unavailable: the balance cannot be checked right now (retried). */
export class TemporarilyUnavailableError extends UnavailableError {}
/** 503 at_capacity: no room for new end users right now (not retried: it does not clear in seconds). */
export class AtCapacityError extends UnavailableError {}
export class ConnectionError extends AinsBrainError {}
/** A success status whose body is not the JSON the API promises. */
export class InvalidResponseError extends AinsBrainError {}
/** 502 not_stored: the memory could not be written; nothing was stored or charged. Retried with the same key. */
export class NotStoredError extends UnavailableError {}

const BY_STATUS: Record<number, typeof AinsBrainError> = {
  400: InvalidRequestError, 401: AuthenticationError, 402: BalanceEmptyError, 403: ReadOnlyKeyError, 404: NotFoundError,
  409: ConflictError, 413: TooLargeError, 429: RateLimitError,
};
const BY_CODE: Record<string, typeof AinsBrainError> = {
  idempotency_conflict: IdempotencyConflictError, temporarily_unavailable: TemporarilyUnavailableError, at_capacity: AtCapacityError,
  not_stored: NotStoredError, under_review: UnderReviewError,
};
const retryable = (e: AinsBrainError) => ((e.status === 429 || e.status >= 500) && e.code !== "at_capacity") || e instanceof IdempotencyInProgressError;

type Init = { headers: Record<string, string>; signal: AbortSignal; parseAs: "text" };
type Sent = { data?: unknown; error?: unknown; response: Response };

/** waitForRequest's default wait: the gateway settles a 202 about pending.settled_after_seconds (300 s) after the call,
 *  on a sweep every pending.sweep_every_seconds (60 s) (its limits.json, copied to site/truth/gateway_limits.json; a test
 *  keeps this at least their sum), plus a minute's margin. */
export const DEFAULT_WAIT_MS = 420_000;

/** RFC 3339 needs a zone: Z or ±hh:mm. A time without one is refused here, before any request (the gateway answers 400). */
function zoned<T extends Record<string, unknown>>(body: T, ...names: string[]): T {
  for (const n of names) {
    const v = body?.[n];
    if (v !== undefined && v !== null && !(typeof v === "string" && /T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/i.test(v)))
      throw new TypeError(`${n} must be an RFC 3339 time with a time zone, for example 2026-06-01T09:00:00Z (got ${JSON.stringify(v)}).`);
  }
  return body;
}

/** The API's public address (config/hosts.json "api"; a test keeps them equal). */
export const DEFAULT_BASE_URL = "https://api-brain.ai-no-te.io";

export class AinsBrain {
  private apiKey: string; private maxRetries: number; private timeoutMs: number; private writeTimeoutMs: number; private maxDelay: number;
  private sleep?: (ms: number) => Promise<void>;
  private api: ReturnType<typeof createClient<paths>>;

  constructor(opts: ClientOptions) {
    if (!opts?.apiKey) throw new Error("apiKey is required: create one in the console.");
    this.apiKey = opts.apiKey;
    this.maxRetries = opts.maxRetries ?? 2;
    this.timeoutMs = opts.timeoutMs ?? 30_000;
    this.writeTimeoutMs = opts.writeTimeoutMs ?? 300_000;
    this.maxDelay = opts.maxRetryDelayMs ?? 60_000;
    this.sleep = opts.sleep;
    const f = opts.fetch ?? globalThis.fetch.bind(globalThis);
    this.api = createClient<paths>({ baseUrl: (opts.baseUrl ?? DEFAULT_BASE_URL).replace(/\/+$/, ""), fetch: (req: Request) => f(req), pathSerializer });
  }

  /** Store what an end user said or did. o.asUserId: another user writing, with a read_write grant from user_id.
   *  A 202 answer (the outcome is not known yet) is returned as a Pending: see isPending and waitForRequest. */
  async retain(body: RetainRequest, o?: RequestOptions): Promise<RetainResult | Pending> {
    zoned(body, "occurred_at");
    return this.send(o, true, (init) => this.api.POST("/v1/memories", { ...init, body }), { write: true });
  }
  /** The facts that answer a query, best first, each with its source text and why. as_of = as things stood then.
   *  o.asUserId: another user asking, with a grant from user_id. */
  async recall(body: RecallRequest, o?: RequestOptions): Promise<RecallResult> {
    zoned(body, "as_of");
    return this.send(o, true, (init) => this.api.POST("/v1/recall", { ...init, body }));
  }
  /** "update": was true, no longer is. "never_true": was never right (only on the end user's own correction, never
   *  as another user). A 202 answer is returned as a Pending. */
  correct(body: CorrectionRequest, o?: RequestOptions): Promise<Correction | Pending> {
    return this.send(o, true, (init) => this.api.POST("/v1/corrections", { ...init, body }), { write: true });
  }
  /** One page of the end user's current facts (as of `as_of`, default now). */
  async listFacts(userId: string, q: { as_of?: Time; limit?: number; cursor?: string } = {}, o?: RequestOptions): Promise<FactsPage> {
    zoned(q, "as_of");
    return this.send(o, true, (init) => this.api.GET("/v1/users/{user_id}/facts", { ...init, params: { path: { user_id: userId }, query: defined(q) } }));
  }
  /** Every fact, following pages. All pages are read as of the first page's as_of, so a set that changes
   *  while you page is never skipped or repeated. */
  async *iterFacts(userId: string, q: { as_of?: Time; limit?: number } = {}, o: { signal?: AbortSignal; asUserId?: string } = {}): AsyncGenerator<Fact> {
    let cursor: string | undefined;
    let asOf = q.as_of;
    do {
      const p = await this.listFacts(userId, { ...q, as_of: asOf, cursor }, { signal: o.signal, asUserId: o.asUserId });
      asOf ??= p.as_of;
      yield* p.facts;
      cursor = p.next_cursor ?? undefined;
    } while (cursor);
  }
  /** The change records of one fact, oldest first. */
  history(userId: string, factId: string, o?: RequestOptions): Promise<History> {
    return this.send(o, true, (init) => this.api.GET("/v1/users/{user_id}/history", { ...init, params: { path: { user_id: userId }, query: { fact_id: factId } } }));
  }
  /** What became of a write answered 202: pending, stored or not_stored (final), or review (a person settles it;
   *  never charged twice); and whether it was charged. Sent with no Idempotency-Key: the gateway keeps the first answer
   *  to a key for 24 h, so a keyed status read would keep answering its first "pending". A 404 just after the 202 can be
   *  temporary (the outcome is still being recorded): read again, as waitForRequest does. Never resend the write with a new
   *  key. */
  getRequest(requestId: string, o: { signal?: AbortSignal } = {}): Promise<RequestStatus> {
    return this.send({ signal: o.signal }, true, (init) => this.api.GET("/v1/requests/{request_id}", { ...init, params: { path: { request_id: requestId } } }), { keyed: false });
  }
  /** Polls getRequest until the write is no longer pending, or until timeoutMs (default DEFAULT_WAIT_MS, 420 s: the
   *  gateway settles a 202 in about 5 to 6 minutes); answers the last status read (still "pending" after the timeout). A 404
   *  is read again until the timeout (just after a 202 the outcome may not be recorded yet), then thrown. If it says
   *  not_stored, send the write again with pending.idempotency_key. */
  async waitForRequest(pending: Pending | string, w: { intervalMs?: number; timeoutMs?: number; signal?: AbortSignal } = {}): Promise<RequestStatus> {
    const id = typeof pending === "string" ? pending : pending.request_id;
    const until = Date.now() + (w.timeoutMs ?? DEFAULT_WAIT_MS);
    for (;;) {
      let st: RequestStatus | undefined;
      try { st = await this.getRequest(id, { signal: w.signal }); } catch (e) {
        if (!(e instanceof NotFoundError) || Date.now() >= until) throw e;
      }
      if ((st && st.status !== "pending") || Date.now() >= until) return st!;
      await this.wait(Math.min(w.intervalMs ?? 1000, Math.max(0, until - Date.now())), w.signal);
    }
  }
  /** Delete everything stored for this end user. Free; never refused for balance. Keep the receipt. */
  deleteUser(userId: string, o?: RequestOptions): Promise<DeletionReceipt> {
    return this.send(o, true, (init) => this.api.DELETE("/v1/users/{user_id}", { ...init, params: { path: { user_id: userId } } }), { write: true });
  }
  /** Everything stored for this end user. Never refused for balance. */
  exportUser(userId: string, o?: RequestOptions): Promise<Export> {
    return this.send(o, true, (init) => this.api.GET("/v1/users/{user_id}/export", { ...init, params: { path: { user_id: userId } } }));
  }
  /** Let another of your users use this user's memory: read, or read_write. Owner only. Free. */
  async createGrant(userId: string, body: GrantRequest, o?: RequestOptions): Promise<Grant> {
    zoned(body, "expires_at");
    return this.send(o, true, (init) => this.api.POST("/v1/users/{user_id}/grants", { ...init, params: { path: { user_id: userId } }, body }));
  }
  /** The grants this user has made, live or not. Free. */
  listGrants(userId: string, o?: RequestOptions): Promise<Grants> {
    return this.send(o, true, (init) => this.api.GET("/v1/users/{user_id}/grants", { ...init, params: { path: { user_id: userId } } }));
  }
  /** Revoke a grant; it stops at once. Free. */
  revokeGrant(userId: string, grantId: string, o?: RequestOptions): Promise<Grant> {
    return this.send(o, true, (init) => this.api.DELETE("/v1/users/{user_id}/grants/{grant_id}", { ...init, params: { path: { user_id: userId, grant_id: grantId } } }));
  }
  /** Every call other users made under this user's grants, newest first. Free. */
  listAccess(userId: string, q: { limit?: number } = {}, o?: RequestOptions): Promise<AccessRecord> {
    return this.send(o, true, (init) => this.api.GET("/v1/users/{user_id}/access", { ...init, params: { path: { user_id: userId }, query: defined(q) } }));
  }
  /** Whether the service can serve memory now: "ok" or "degraded". No key needed. */
  status(o?: RequestOptions): Promise<Status> {
    return this.send(o, false, (init) => this.api.GET("/v1/status", init));
  }
  health(o?: RequestOptions): Promise<Health> {
    return this.send(o, false, (init) => this.api.GET("/health", init));
  }

  /** One call: the same headers (and Idempotency-Key) on every try; retries network errors, 429 and 5xx. Every keyed
   *  call carries an Idempotency-Key (the gateway replays the first answer to the same key and request, reads too), so
   *  a retry after a lost answer never does the work twice; a 202 is returned, never retried. */
  private async send<T>(o: RequestOptions = {}, auth: boolean, call: (init: Init) => Promise<Sent>, how: { write?: boolean; keyed?: boolean } = {}): Promise<T> {
    const headers: Record<string, string> = { accept: "application/json" };
    if (auth) {
      headers.authorization = `Bearer ${this.apiKey}`;
      if (how.keyed !== false) headers["idempotency-key"] = o.idempotencyKey ?? newKey();
      if (o.asUserId) headers["ains-as-user"] = o.asUserId;
    }
    const key = headers["idempotency-key"];
    const perTry = how.write ? this.writeTimeoutMs : this.timeoutMs;
    const withKey = <E extends AinsBrainError>(e: E): E => { if (key) e.idempotencyKey = key; return e; };
    let last: AinsBrainError | undefined;
    for (let attempt = 0; attempt <= this.maxRetries; attempt++) {
      if (attempt > 0) await this.wait(this.delay(attempt, last), o.signal);
      const timeout = AbortSignal.timeout(perTry);
      const signal = o.signal ? anySignal([o.signal, timeout]) : timeout;
      let sent: Sent;
      try {
        sent = await call({ headers, signal, parseAs: "text" });
      } catch (e: any) {
        if (o.signal?.aborted) throw o.signal.reason ?? e;
        last = timeout.aborted
          ? withKey(new ConnectionError(`No answer within ${perTry} ms.`, 0, "timeout"))
          : withKey(new ConnectionError(`Could not reach the API: ${e?.cause?.code ?? e?.name ?? "error"}.`, 0, "connection_error"));
        continue;
      }
      const res = sent.response;
      const rid = res.headers.get("x-request-id") ?? undefined;
      if (res.ok) {
        let out: any;
        try { out = JSON.parse(sent.data as string); } catch {
          throw withKey(new InvalidResponseError(`The API answered ${res.status} with a body that is not JSON.`, res.status, "invalid_response", rid));
        }
        if (res.status === 202 && isPending(out)) out.idempotency_key = headers["idempotency-key"];
        return out as T;
      }
      const err: any = typeof sent.error === "object" && sent.error !== null ? (sent.error as any).error ?? {} : {};
      const inProgress = err.code === "idempotency_conflict" && STILL_RUNNING.test(String(err.message ?? ""));
      const Cls = inProgress ? IdempotencyInProgressError : BY_CODE[err.code] ?? BY_STATUS[res.status] ?? (res.status >= 500 ? UnavailableError : AinsBrainError);
      last = new Cls(typeof err.message === "string" ? err.message : `HTTP ${res.status}`, res.status,
        typeof err.code === "string" ? err.code : `http_${res.status}`, rid ?? (typeof err.request_id === "string" ? err.request_id : undefined));
      withKey(last);
      if (last instanceof UnderReviewError && typeof err.status_url === "string") {
        last.statusUrl = err.status_url;
        last.firstRequestId = /\/v1\/requests\/([^/?#]+)$/.exec(err.status_url)?.[1];
      }
      last.retryAfterMs = retryAfter(res.headers.get("retry-after"));
      if (!retryable(last)) throw last;
    }
    throw last!;
  }

  private delay(attempt: number, last?: AinsBrainError): number {
    if (last?.retryAfterMs !== undefined) return Math.min(last.retryAfterMs, this.maxDelay);
    return Math.min(this.maxDelay, 8000, 500 * 2 ** (attempt - 1)) + Math.floor(Math.random() * 100);
  }

  private async wait(ms: number, signal?: AbortSignal): Promise<void> {
    if (this.sleep) await this.sleep(ms);
    else await new Promise<void>((ok, bad) => {
      const t = setTimeout(() => { signal?.removeEventListener("abort", stop); ok(); }, ms);
      const stop = () => { clearTimeout(t); bad(signal!.reason); };
      signal?.addEventListener("abort", stop, { once: true });
    });
    if (signal?.aborted) throw signal.reason;
  }
}

/** Path ids as they are: a valid id ([A-Za-z0-9._:-]) never needs encoding, and the gateway refuses an encoded one. */
function pathSerializer(pathname: string, params: Record<string, unknown>): string {
  return pathname.replace(/\{([^}]+)\}/g, (_m, name) => {
    const v = String(params[name] ?? "");
    return /^[A-Za-z0-9._:-]+$/.test(v) ? v : encodeURIComponent(v);
  });
}

function newKey(): string {
  const c = (globalThis as any).crypto;
  if (c?.randomUUID) return "sdk_" + c.randomUUID();
  return "sdk_" + Date.now().toString(36) + Math.random().toString(36).slice(2);
}

/** AbortSignal.any (Node 20.3+, all current browsers), with a fallback for Node 18. */
function anySignal(signals: AbortSignal[]): AbortSignal {
  if (typeof (AbortSignal as any).any === "function") return AbortSignal.any(signals);
  const c = new AbortController();
  for (const s of signals) {
    if (s.aborted) { c.abort(s.reason); break; }
    s.addEventListener("abort", () => c.abort(s.reason), { once: true });
  }
  return c.signal;
}

/** Retry-After as seconds or an HTTP date, in ms. */
function retryAfter(h: string | null): number | undefined {
  if (!h) return undefined;
  const s = Number(h);
  if (Number.isFinite(s)) return Math.max(0, s * 1000);
  const at = Date.parse(h);
  return Number.isFinite(at) ? Math.max(0, at - Date.now()) : undefined;
}

function defined<T extends Record<string, unknown>>(q: T): T {
  return Object.fromEntries(Object.entries(q).filter(([, v]) => v !== undefined && v !== null)) as T;
}
