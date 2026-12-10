#!/usr/bin/env node
/**
 * Refreshes content/facts/, the only facts the daily writer may use, from the console repository's verified files.
 *
 *   node scripts/daily/refresh-facts.mjs <console-dir>
 *
 * Copies the site's facts file (features.json), the use-case stories, their evidence and pages, the cost examples and
 * the price table; the OpenAPI spec comes from this repository's own openapi/v1.json (the console's copy only when
 * this one is missing). Writes derived.json (monthly costs computed from the price table, never typed) and
 * manifest.json (where each file came from, with its sha256). Files with other products' names or test scores
 * (compare_research.json, accuracy.json) are left out on purpose.
 */
import { readFileSync, writeFileSync, mkdirSync, existsSync } from "node:fs";
import { join } from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { REPO } from "./config.mjs";

export const COPIED = {
  "features.json": "site/truth/features.json",
  "use_cases.json": "site/truth/use_cases.json",
  "use_cases.evidence.json": "site/truth/use_cases.evidence.json",
  "use_case_pages.json": "site/truth/use_case_pages.json",
  "cost_examples.json": "site/truth/cost_examples.json",
  "prices.json": "config/prices.json",
};

/** This repository is public: of the price table only the prices are copied (its note is internal). */
const KEEP_ONLY = { "prices.json": (j) => ({ version: j.version, ops: j.ops }) };

const units = (bytes) => Math.max(1, Math.ceil(bytes / 4));
const usd = (n) => Number(n.toFixed(6));

/** Monthly cost per active end user for each cost example, from the price table (units: one per 4 bytes, rounded up). */
export function derive(prices, costExamples) {
  const r = Number(prices.ops.retain.usd_per_million_units), q = Number(prices.ops.recall.usd_per_million_units);
  const uses = costExamples.uses.map((u) => {
    const retain = u.retains * units(u.retain_bytes) * r / 1e6, recall = u.recalls * units(u.recall_bytes) * q / 1e6;
    return {
      id: u.id, name: u.name,
      retain_units_each: units(u.retain_bytes), recall_units_each: units(u.recall_bytes),
      retain_usd_per_month: usd(retain), recall_usd_per_month: usd(recall),
      usd_per_month: usd(retain + recall), usd_per_month_rounded: (retain + recall).toFixed(2),
      usd_per_1000_users_per_month: (1000 * (retain + recall)).toFixed(2),
    };
  });
  const per = (op, bytes) => ({ op, bytes, units: units(bytes), usd: usd(units(bytes) * (op === "retain" ? r : q) / 1e6) });
  return {
    about: "Computed from prices.json and cost_examples.json by scripts/daily/refresh-facts.mjs; never typed.",
    uses,
    single_calls: [per("retain", 100), per("retain", 400), per("recall", 60), per("recall", 200)],
  };
}

export function refresh(consoleDir, out = join(REPO, "content", "facts")) {
  mkdirSync(out, { recursive: true });
  const manifest = { about: "Where each file in content/facts came from, and its sha256. Refresh: node scripts/daily/refresh-facts.mjs <console-dir>.", files: {} };
  const put = (name, text, from) => {
    writeFileSync(join(out, name), text);
    manifest.files[name] = { from, sha256: createHash("sha256").update(text).digest("hex") };
  };
  for (const [name, rel] of Object.entries(COPIED)) {
    const text = readFileSync(join(consoleDir, rel), "utf8");
    const keep = KEEP_ONLY[name];
    put(name, keep ? `${JSON.stringify(keep(JSON.parse(text)), null, 2)}\n` : (JSON.parse(text), text), `console:${rel}${keep ? " (prices only; internal notes left out)" : ""}`);
  }
  const own = join(REPO, "openapi", "v1.json");
  if (existsSync(own)) put("openapi.v1.json", readFileSync(own, "utf8"), "this repository: openapi/v1.json");
  else put("openapi.v1.json", readFileSync(join(consoleDir, "openapi", "v1.json"), "utf8"), "console:openapi/v1.json");
  const derived = derive(JSON.parse(readFileSync(join(out, "prices.json"), "utf8")), JSON.parse(readFileSync(join(out, "cost_examples.json"), "utf8")));
  put("derived.json", `${JSON.stringify(derived, null, 2)}\n`, "computed");
  writeFileSync(join(out, "manifest.json"), `${JSON.stringify(manifest, null, 2)}\n`);
  return manifest;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const dir = process.argv[2];
  if (!dir) { console.error("usage: refresh-facts.mjs <console-dir>"); process.exit(2); }
  const m = refresh(dir);
  for (const [f, v] of Object.entries(m.files)) console.log(`${f}  ${v.from}  ${v.sha256.slice(0, 12)}`);
}
