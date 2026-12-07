import { randomUUID } from "node:crypto";

export const DEFAULT_BASE_URL = "https://api-brain.ai-no-te.io";
const USER_ID_RE = /^[A-Za-z0-9._:-]{1,128}$/;
const ISO_TZ_RE = /(Z|[+-]\d{2}:\d{2})$/;

export interface ClientConfig {
  apiKey?: string;
  baseUrl?: string;
  maxRetries?: number;
  timeoutMs?: number;
}

export class BrainApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;

  constructor(status: number, code: string, message: string, requestId: string | null) {
    super(message);
    this.name = "BrainApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

export function assertUserId(userId: string): string {
  if (!USER_ID_RE.test(userId)) {
    throw new Error(
      `Invalid user_id "${userId}": must be 1-128 characters of A-Z, a-z, 0-9, ., _, :, or - (use opaque IDs, never emails).`
    );
  }
  return userId;
}

export function assertIsoWithTimezone(value: string, field: string): string {
  if (!ISO_TZ_RE.test(value) || Number.isNaN(Date.parse(value))) {
    throw new Error(
      `Invalid ${field} "${value}": must be an ISO-8601 timestamp with timezone offset or Z (e.g. 2026-03-01T00:00:00Z).`
    );
  }
  return value;
}

export class BrainHttpClient {
  readonly baseUrl: string;
  readonly apiKey: string;
  readonly maxRetries: number;
  readonly timeoutMs: number;

  constructor(cfg: ClientConfig = {}) {
    this.baseUrl = (cfg.baseUrl || DEFAULT_BASE_URL).replace(/\/+$/, "");
    this.apiKey = cfg.apiKey || "";
    this.maxRetries = cfg.maxRetries ?? 2;
    this.timeoutMs = cfg.timeoutMs ?? 60_000;
  }

  async request<T = Record<string, unknown>>(
    method: "GET" | "POST" | "DELETE",
    path: string,
    opts: {
      auth?: boolean;
      body?: unknown;
      query?: Record<string, string | number | undefined>;
      asUserId?: string;
      idempotencyKey?: string;
    } = {}
  ): Promise<{ status: number; environment: string | null; requestId: string | null; data: T }> {
    const auth = opts.auth ?? true;
    if (auth && !this.apiKey) {
      throw new Error(
        "AINS_BRAIN_API_KEY is not set. Create a free test key (ainsb_test_...) or live key at https://dev-brain.ai-no-te.io"
      );
    }

    const url = new URL(`${this.baseUrl}${path}`);
    if (opts.query) {
      for (const [k, v] of Object.entries(opts.query)) {
        if (v !== undefined && v !== "") url.searchParams.set(k, String(v));
      }
    }

    const headers: Record<string, string> = {
      Accept: "application/json",
      "User-Agent": "ains-brain-mcp/0.1.0",
    };
    if (auth) {
      headers.Authorization = `Bearer ${this.apiKey}`;
      headers["Idempotency-Key"] = opts.idempotencyKey || randomUUID();
    }
    if (opts.asUserId) {
      headers["AINS-As-User"] = assertUserId(opts.asUserId);
    }
    let bodyText: string | undefined;
    if (opts.body !== undefined) {
      headers["Content-Type"] = "application/json";
      bodyText = JSON.stringify(opts.body);
    }

    let lastErr: unknown;
    for (let attempt = 0; attempt <= this.maxRetries; attempt++) {
      try {
        const res = await fetch(url, {
          method,
          headers,
          body: bodyText,
          signal: AbortSignal.timeout(this.timeoutMs),
        });
        const requestId = res.headers.get("x-request-id");
        const environment = res.headers.get("ains-environment");
        const text = await res.text();
        let parsed: any = null;
        if (text) {
          try {
            parsed = JSON.parse(text);
          } catch {
            parsed = { raw: text };
          }
        }

        if (res.ok) {
          return { status: res.status, environment, requestId, data: parsed as T };
        }

        const retryable = res.status === 429 || (res.status >= 500 && res.status <= 599);
        if (retryable && attempt < this.maxRetries) {
          const retryAfter = Number(res.headers.get("retry-after") || "0");
          const delayMs = retryAfter > 0 ? Math.min(retryAfter * 1000, 10_000) : 250 * (attempt + 1);
          await new Promise((r) => setTimeout(r, delayMs));
          continue;
        }

        const errObj = parsed?.error ?? parsed ?? {};
        throw new BrainApiError(
          res.status,
          typeof errObj.code === "string" ? errObj.code : `http_${res.status}`,
          typeof errObj.message === "string" ? errObj.message : `AINS Brain API returned HTTP ${res.status}`,
          requestId
        );
      } catch (err) {
        if (err instanceof BrainApiError) throw err;
        lastErr = err;
        if (attempt < this.maxRetries) {
          await new Promise((r) => setTimeout(r, 250 * (attempt + 1)));
          continue;
        }
      }
    }
    throw lastErr instanceof Error ? lastErr : new Error(String(lastErr));
  }
}
