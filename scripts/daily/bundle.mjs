// The facts bundle the writer may use, read mechanically: every number, endpoint and field name in content/facts
// (the site's facts, use-case stories, evidence, prices and the OpenAPI spec), and the SDK's public surface read from
// this repository's own TypeScript source (ts/src/index.ts). The checks compare an article against this, nothing else.
import { readFileSync, readdirSync } from "node:fs";
import { join } from "node:path";

const FILES = {
  features: "features.json", use_cases: "use_cases.json", evidence: "use_cases.evidence.json", pages: "use_case_pages.json",
  prices: "prices.json", cost: "cost_examples.json", derived: "derived.json", openapi: "openapi.v1.json",
};

// A number as written: a date or time, a number with thousands separators, or a plain number. Not one glued to a
// Latin letter, underscore or "letter-" on its left (v1, ES2022, sdk_3, customer-8812), so identifiers are not read
// as numbers.
const NUM = /(?<![A-Za-z_\d.,])(?<![A-Za-z]-)(\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})?)?|\d{1,3}(?:[,.   ]\d{3})+(?:[.,]\d+)?(?![\d])|\d+(?:[.,]\d+)?)/gu;
const DATE = /^\d{4}-\d{2}-\d{2}/;

/** The numbers in a text, as written. */
export const numberTokens = (text) => [...String(text).matchAll(NUM)].map((m) => m[1]);
const canon = (s) => { const n = Number(s); return Number.isFinite(n) ? String(n) : null; };
/** The values a written number can mean: 1,950 / 1.950 / 1 950 are 1950; 0,5 is 0.5 (a comma decimal). */
export function readings(token) {
  if (DATE.test(token)) return [token];
  const t = token.replace(/[   ]/g, "");
  const out = new Set();
  const a = canon(t.replace(/,/g, ""));
  if (a) out.add(a);
  const b = canon(t.replace(/\./g, "").replace(/,/g, "."));
  if (b) out.add(b);
  return [...out];
}

function walk(x, visit, key = "") {
  if (Array.isArray(x)) x.forEach((v) => walk(v, visit, key));
  else if (x && typeof x === "object") for (const [k, v] of Object.entries(x)) { visit(k, "key"); walk(v, visit, k); }
  else visit(x, "value", key);
}

/** The SDK's public surface from its TypeScript source. */
export function sdkSurface(src) {
  const exports = new Set([...src.matchAll(/^export (?:class|const|function|type|interface) (\w+)/gm)].map((m) => m[1]));
  for (const m of src.matchAll(/^export type \{([^}]*)\}/gm)) for (const n of m[1].split(",")) exports.add(n.trim());
  const typeToSchema = Object.fromEntries([...src.matchAll(/^export type (\w+) = S\["(\w+)"\]/gm)].map((m) => [m[1], m[2]]));
  const iface = (name) => {
    const m = new RegExp(`export interface ${name} \\{([\\s\\S]*?)\\n\\}`).exec(src);
    return new Set(m ? [...m[1].matchAll(/^\s+(\w+)\??:/gm)].map((x) => x[1]) : []);
  };
  const start = src.indexOf("export class AinsBrain {");
  const body = src.slice(start, src.indexOf("\n}\n", start));
  const methods = new Map();
  const optionKeys = new Set();
  for (const m of body.matchAll(/^ {2}(?!private\b)(?:async )?\*?([a-zA-Z]\w*)\(([^)]*)\)/gm)) {
    if (m[1] === "constructor") continue;
    const params = m[2];
    for (const k of params.matchAll(/\{([^}]*)\}/g)) for (const x of k[1].matchAll(/(\w+)\??:/g)) optionKeys.add(x[1]);
    const first = /^\s*(\w+)\??:\s*([\w |]+)/.exec(params);
    let kind = "none", schema;
    if (first) {
      const type = first[2].trim();
      if (typeToSchema[type]) { kind = "object"; schema = typeToSchema[type]; }
      else if (type === "string") kind = "string";
      else if (type === "RequestOptions") kind = "options";
      else kind = "any";
    }
    methods.set(m[1], { kind, schema, params });
  }
  const identifiers = new Set(src.match(/[A-Za-z_]\w*/g));
  return {
    exports, methods, optionKeys, identifiers, typeToSchema,
    clientOptions: iface("ClientOptions"), requestOptions: iface("RequestOptions"),
    classes: new Set([...src.matchAll(/^export class (\w+)/gm)].map((m) => m[1])),
  };
}

export function loadBundle(repo, factsDir = join(repo, "content", "facts")) {
  const raw = Object.fromEntries(Object.entries(FILES).map(([k, f]) => [k, JSON.parse(readFileSync(join(factsDir, f), "utf8"))]));
  const sdkSrc = readFileSync(join(repo, "ts", "src", "index.ts"), "utf8");
  const sdk = sdkSurface(sdkSrc);
  sdk.methods = Object.assign(new Set(sdk.methods.keys()), { info: sdk.methods });

  // numbers: every reading of every number in every value of the bundle (and dates without their time)
  const numbers = new Set();
  const addNum = (v) => {
    for (const t of numberTokens(v)) for (const r of readings(t)) { numbers.add(r); if (DATE.test(r)) numbers.add(r.slice(0, 10)); }
    if (typeof v === "number") numbers.add(String(v));
  };
  for (const [k, v] of Object.entries(raw)) walk(v, (x, kind) => { if (kind === "value") addNum(x); });

  // field names: every property, parameter and enum value in the API spec, and every name in the SDK source
  const fields = new Set([...sdk.identifiers, ...sdk.optionKeys]);
  walk(raw.openapi, (x, kind, key) => {
    if (kind === "key") return;
    if (key === "name" || key === "enum") fields.add(String(x));
  });
  const schemas = raw.openapi.components?.schemas ?? {};
  const props = {};
  for (const [name, s] of Object.entries(schemas)) {
    props[name] = new Set(Object.keys(s.properties ?? {}));
    walk(s, (x, kind) => { if (kind === "key") fields.add(x); });
    walk(s, (x, kind, key) => { if (kind === "value" && key === "enum") fields.add(String(x)); });
  }
  const endpoints = [];
  for (const [path, ops] of Object.entries(raw.openapi.paths ?? {})) {
    const re = new RegExp(`^${path.replace(/[.]/g, "\\.").replace(/\{[^}]+\}/g, "[^/?#\\s]+")}$`);
    for (const method of Object.keys(ops)) if (/^(get|post|put|patch|delete)$/.test(method)) endpoints.push({ method: method.toUpperCase(), path, re });
    for (const op of Object.values(ops)) walk(op?.parameters ?? [], (x, kind, key) => { if (kind === "value" && key === "name") fields.add(String(x)); });
  }

  const byId = (list, id) => list.find((x) => x.id === id || x.slug === id);
  const resolve = (ref) => {
    const [file, id] = ref.split("#");
    switch (file) {
      case "features": return byId(raw.features.features, id);
      case "use_cases": return byId(raw.use_cases.cases, id);
      case "evidence": return byId(raw.evidence.runs, id);
      case "pages": return byId(raw.pages.pages, id);
      case "prices": return raw.prices.ops[id];
      case "cost": return byId(raw.cost.uses, id);
      case "derived": return byId(raw.derived.uses, id) ?? raw.derived[id];
      case "launch": return raw.features.launch;
      default: return undefined;
    }
  };
  const numberOk = (token) => readings(token).some((r) => numbers.has(r));
  const endpointOk = (method, path) => endpoints.some((e) => e.re.test(path) && (!method || e.method === method));
  return { raw, sdk, numbers, numberOk, fields, endpoints, endpointOk, schemaProps: props, resolve, files: readdirSync(factsDir) };
}
