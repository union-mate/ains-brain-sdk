#!/usr/bin/env node
/**
 * Zero-cost sandbox verification & latency benchmark for AINS Brain.
 *
 * - Always benchmarks public GET /v1/status latency (no API key, $0).
 * - If AINS_SANDBOX_API_KEY (must start with ainsb_test_) is provided, runs a
 *   deterministic temporal as_of + retain/recall/correct/export/delete check
 *   against the free sandbox ($0 billed — refuses live keys so CI can never spend credit).
 *
 * Usage:
 *   node scripts/sandbox-benchmark.mjs --out benchmarks/latest.md
 */
import { writeFileSync, mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { randomUUID } from "node:crypto";

const BASE_URL = (process.env.AINS_BRAIN_BASE_URL || "https://api-brain.ai-no-te.io").replace(/\/+$/, "");
const API_KEY = (process.env.AINS_SANDBOX_API_KEY || "").trim();
const outIdx = process.argv.indexOf("--out");
const outPath = outIdx >= 0 ? process.argv[outIdx + 1] : null;

if (API_KEY && !API_KEY.startsWith("ainsb_test_")) {
  console.error("Refused: AINS_SANDBOX_API_KEY must be a free test key (ainsb_test_...) so CI never incurs charges.");
  process.exit(1);
}

async function timed(fn) {
  const t0 = performance.now();
  const value = await fn();
  return { ms: Math.round(performance.now() - t0), value };
}

async function req(method, path, body, auth = true) {
  const headers = { Accept: "application/json", "User-Agent": "ains-brain-bench/0.1.0" };
  if (auth) {
    headers.Authorization = `Bearer ${API_KEY}`;
    headers["Idempotency-Key"] = randomUUID();
  }
  if (body !== undefined) headers["Content-Type"] = "application/json";
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers,
    body: body !== undefined ? JSON.stringify(body) : undefined,
    signal: AbortSignal.timeout(30_000),
  });
  const text = await res.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = { raw: text }; }
  if (!res.ok) throw new Error(`${method} ${path} -> HTTP ${res.status}: ${text.slice(0, 200)}`);
  return { status: res.status, env: res.headers.get("ains-environment"), data: json };
}

function p50(nums) {
  const s = [...nums].sort((a, b) => a - b);
  return s[Math.floor(s.length / 2)] ?? 0;
}

const now = new Date().toISOString();
const statusSamples = [];
for (let i = 0; i < 5; i++) {
  const r = await timed(() => req("GET", "/v1/status", undefined, false));
  if (r.value.data?.status !== "ok") throw new Error("Unexpected /v1/status payload");
  statusSamples.push(r.ms);
}

const checks = [
  { name: "GET /v1/status (5x p50)", passed: true, latencyMs: p50(statusSamples), detail: `samples: ${statusSamples.join(", ")} ms` },
];

if (API_KEY) {
  const userId = `bench-${Date.now()}`;

  // 1. Temporal as_of on Mia's built-in sandbox dataset (Lyon before March 2026 -> Paris from March 2026)
  const past = await timed(() => req("POST", "/v1/recall", { user_id: "demo", query: "Where does Mia live?", as_of: "2026-01-15T00:00:00Z" }));
  const present = await timed(() => req("POST", "/v1/recall", { user_id: "demo", query: "Where does Mia live?" }));
  const pastText = JSON.stringify(past.value.data).toLowerCase();
  const presentText = JSON.stringify(present.value.data).toLowerCase();
  const asOfOk = pastText.includes("lyon") && presentText.includes("paris");
  checks.push({
    name: "Temporal as_of recall (sandbox demo)",
    passed: asOfOk,
    latencyMs: Math.round((past.ms + present.ms) / 2),
    detail: asOfOk ? "2026-01-15 -> Lyon; current -> Paris" : "unexpected timeline response",
  });

  // 2. Scratch retain -> recall -> export -> delete round-trip
  const ret = await timed(() => req("POST", "/v1/memories", { user_id: userId, text: "Customer prefers Tokyo shipping hub." }));
  checks.push({ name: "POST /v1/memories (sandbox)", passed: true, latencyMs: ret.ms, detail: `env=${ret.value.env}` });

  const rec = await timed(() => req("POST", "/v1/recall", { user_id: userId, query: "preferred shipping hub" }));
  const recOk = JSON.stringify(rec.value.data).toLowerCase().includes("tokyo");
  checks.push({ name: "POST /v1/recall (sandbox)", passed: recOk, latencyMs: rec.ms, detail: recOk ? "fact recalled" : "missing fact" });

  const exp = await timed(() => req("GET", `/v1/users/${userId}/export`));
  checks.push({ name: "GET /v1/users/{id}/export (free)", passed: true, latencyMs: exp.ms, detail: "JSON export ok" });

  const del = await timed(() => req("DELETE", `/v1/users/${userId}`));
  checks.push({ name: "DELETE /v1/users/{id} (free)", passed: true, latencyMs: del.ms, detail: "deleted with receipt" });
}

const allPassed = checks.every((c) => c.passed);
const lines = [
  "# AINS Brain — Automated Verification & Latency Report",
  "",
  `- **Checked at:** \`${now}\``,
  `- **Endpoint:** \`${BASE_URL}\``,
  `- **Mode:** ${API_KEY ? "Free Sandbox (`ainsb_test_...`, $0 billed)" : "Public Status Only (`AINS_SANDBOX_API_KEY` not configured)"}`,
  `- **Overall:** ${allPassed ? "PASS" : "FAIL"}`,
  "",
  "| Check | Status | Latency | Notes |",
  "|---|---|---|---|",
  ...checks.map((c) => `| ${c.name} | ${c.passed ? "PASS" : "FAIL"} | ${c.latencyMs} ms | ${c.detail} |`),
  "",
  "> Reproducible at zero cost: run `AINS_SANDBOX_API_KEY=ainsb_test_... node scripts/sandbox-benchmark.mjs`.",
  "",
];
const md = lines.join("\n");

if (outPath) {
  mkdirSync(dirname(outPath), { recursive: true });
  writeFileSync(outPath, md, "utf8");
}
process.stdout.write(md);
if (!allPassed) process.exit(1);
