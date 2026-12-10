#!/usr/bin/env node
/**
 * The checks every daily article and social post passes before it can go out. A failure blocks only that item, and
 * the result says why. Mechanical only: the facts bundle (scripts/daily/bundle.mjs), the SDK source and the word lists
 * (scripts/daily/rules.mjs) decide, not the writer.
 *
 *   node scripts/daily/check.mjs [YYYY-MM-DD]   # re-checks that day's items (default today), stores the results
 *                                               # in their front matter (not with DRY_RUN=1) and prints them
 */
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { words } from "../content-queue.mjs";
import { OUR_HOSTS, OUR_PATHS, SITE, CONTENT_DIR, REPO, today } from "./config.mjs";
import { bannedIn, languageClaimsIn, spelledNumbersIn, forCheck } from "./rules.mjs";
import { numberTokens, loadBundle } from "./bundle.mjs";
import { langState, loadItems, loadState, updateItem, signature, nearDuplicate } from "./record.mjs";

const URL_RE = /https?:\/\/[^\s)\]>"'`<]+/gi;
const trimUrl = (u) => u.replace(/[.,;:!?。、）]+$/u, "");
// A domain written without a scheme (example.com, www.example.dev): social sites turn these into links.
const BARE_HOST = /(?<![\w@./:-])((?:[a-z0-9-]+\.)+(?:com|net|org|io|dev|ai|app|co|jp|cn|kr|de|fr|es|br|me|xyz|info|so|sh|gg|ly|to|tv|us|uk|eu|cloud|tech|site|page|blog|link|news|online|store|run|sh))(?![\w-])/gi;

/** Markdown read the way renderers read it: fenced blocks of ``` or ~~~ (three or more; an unclosed fence runs to the
 *  end), and indented code blocks (4 spaces or a tab after a blank line). Returns the blocks and the prose. */
export function parseMarkdown(body) {
  const blocks = [], prose = [], lines = String(body).split("\n");
  let open = null, prevBlank = true;
  for (const line of lines) {
    if (open) {
      if (new RegExp(`^ {0,3}${open.char === "`" ? "`" : "~"}{${open.len},}\\s*$`).test(line)) { blocks.push({ ...open, code: open.code.join("\n"), closed: true }); open = null; }
      else open.code.push(line);
      continue;
    }
    const f = /^ {0,3}(`{3,}|~{3,})\s*([^\s`]*)/.exec(line);
    if (f) { open = { char: f[1][0], len: f[1].length, lang: f[2].toLowerCase(), code: [] }; prevBlank = false; continue; }
    if (prevBlank && /^(?: {4}|\t)\S/.test(line)) blocks.push({ char: "indent", lang: "", code: line, closed: true });
    prose.push(line);
    prevBlank = !line.trim();
  }
  if (open) blocks.push({ ...open, code: open.code.join("\n"), closed: false });
  return { blocks, prose: prose.join("\n") };
}
export const codeBlocks = (body) => parseMarkdown(body).blocks;
const proseOf = (body) => parseMarkdown(body).prose;
const withoutCommentLines = (code) => code.split("\n").filter((l) => !/^\s*\/\//.test(l)).map((l) => l.trimEnd()).filter(Boolean).join("\n");
export const headings = (body) => proseOf(body).split("\n").filter((l) => /^#{1,6}\s/.test(l)).map((l) => /^#+/.exec(l)[0].length);

// ---------------------------------------------------------------- facts: numbers, endpoints, field names

export function factProblems(text, bundle) {
  const out = [];
  const t = text.replace(URL_RE, " ");
  for (const n of numberTokens(t)) if (!bundle.numberOk(n)) out.push(`number not in the facts: ${n}`);
  for (const m of t.matchAll(/(?:\b(GET|POST|PUT|PATCH|DELETE)\s+(\/[\w{}/.:?=&-]*)|(?<![\w.])(\/(?:v\d+\/[\w{}/.:-]*|health\b|openapi\.json)))/gi)) {
    const method = m[1]?.toUpperCase();
    const path = (m[2] ?? m[3]).split("?")[0].replace(/[.:]+$/, "");
    if (!bundle.endpointOk(method, path)) out.push(`endpoint not in the API spec: ${method ? `${method} ` : ""}${path}`);
  }
  for (const m of t.matchAll(/(?<![\w-])([a-z][a-z0-9]*(?:_[a-z0-9]+)+)(?![\w-])/g)) if (!bundle.fields.has(m[1])) out.push(`field name not in the API spec or SDK: ${m[1]}`);
  for (const m of proseOf(t).matchAll(/`([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)(?:\(\))?`/g)) {
    for (const part of m[1].split(".")) {
      if (/^[A-Z0-9_]+$/.test(part)) continue; // environment variable names
      if (!bundle.fields.has(part) && !bundle.sdk.exports.has(part)) out.push(`name not in the API spec or SDK: ${part}`);
    }
  }
  return [...new Set(out)];
}

// ---------------------------------------------------------------- code: only the SDK's own calls

const BUILTIN_CALLS = new Set(("log error warn info table stringify parse map filter find findIndex some every forEach reduce slice join split push " +
  "includes indexOf startsWith endsWith trim toLowerCase toUpperCase replace replaceAll match test toISOString toString toFixed getTime now keys " +
  "values entries from isArray then catch finally all allSettled at flat flatMap sort reverse concat padStart padEnd floor ceil round min max abs " +
  "randomUUID exit assign localeCompare toLocaleString repeat substring next").split(" "));
const BUILTIN_NEW = new Set(["Date", "Error", "Map", "Set", "URL", "AbortController", "Array", "Promise"]);
const SHELL_OK = /^(?:\$ )?(?:npm (?:install|i)|pnpm add|yarn add|bun add) ains-brain$|^(?:\$ )?export AINS_BRAIN_API_KEY=\S+$/;

/** The text of the first argument of a call whose "(" is at index i (balanced brackets; strings skipped). */
function firstArg(code, i) {
  let depth = 0, quote = null;
  for (let j = i + 1; j < code.length; j++) {
    const c = code[j];
    if (quote) { if (c === "\\") j++; else if (c === quote) quote = null; continue; }
    if (c === '"' || c === "'" || c === "`") quote = c;
    else if ("({[".includes(c)) depth++;
    else if (")}]".includes(c)) { if (depth === 0) return code.slice(i + 1, j).trim(); depth--; }
    else if (c === "," && depth === 0) return code.slice(i + 1, j).trim();
  }
  return code.slice(i + 1).trim();
}
/** Top-level keys of an object literal `{ a, b: 1, ...c }`. */
function objectKeys(lit) {
  const inner = lit.trim().replace(/^\{/, "").replace(/\}$/, "");
  const keys = [];
  let depth = 0, quote = null, part = "";
  const flush = () => { const p = part.trim(); if (p) { const m = /^(\.\.\.)?([A-Za-z_$][\w$]*)/.exec(p); keys.push(m ? (m[1] ? "..." : m[2]) : p); } part = ""; };
  for (let j = 0; j < inner.length; j++) {
    const c = inner[j];
    if (quote) { part += c; if (c === "\\") { part += inner[++j] ?? ""; } else if (c === quote) quote = null; continue; }
    if (c === '"' || c === "'" || c === "`") { quote = c; part += c; continue; }
    if ("({[".includes(c)) depth++;
    if (")}]".includes(c)) depth--;
    if (c === "," && depth === 0) flush(); else part += c;
  }
  flush();
  return keys;
}

export function codeProblems(body, bundle, { requireSample = false } = {}) {
  const out = [];
  const { sdk } = bundle;
  const blocks = codeBlocks(body);
  let samples = 0;
  for (const b of blocks) {
    if (b.char === "~") out.push("code fence with ~~~: use ```");
    if (b.char === "indent") { out.push("indented code block: use a ``` fence"); continue; }
    if (!b.closed) out.push("code fence never closed");
    if (["bash", "sh", "shell", "console"].includes(b.lang)) {
      for (const line of b.code.split("\n").map((l) => l.trim()).filter(Boolean)) if (!SHELL_OK.test(line)) out.push(`shell line not allowed: ${line}`);
      continue;
    }
    if (!["ts", "typescript", "js", "javascript"].includes(b.lang)) { out.push(`code block language not checked, so not allowed: "${b.lang || "none"}" (use ts)`); continue; }
    const code = withoutCommentLines(b.code);
    if (/\brequire\s*\(/.test(code)) out.push("require() is not allowed: import from \"ains-brain\"");
    if (/\bimport\s*\(/.test(code)) out.push("import() is not allowed: import from \"ains-brain\" at the top");
    if (/\[\s*["'`][^"'`\]]*["'`]\s*\]\s*(?:\?\.)?\s*\(/.test(code)) out.push("a call through brackets (x[\"name\"]()) cannot be checked: call methods by name");
    for (const m of code.matchAll(/^\s*import\s+(.*?)\s+from\s+["']([^"']+)["']/gm)) {
      if (m[2] !== "ains-brain") { out.push(`import from a package other than ains-brain: ${m[2]}`); continue; }
      const names = /^(?:type\s+)?\{([^}]*)\}$/.exec(m[1].trim());
      if (!names) { out.push(`import shape not used by the SDK: import ${m[1]}`); continue; }
      for (const n of names[1].split(",").map((x) => x.trim().replace(/^type\s+/, "").split(/\s+as\s+/)[0]).filter(Boolean))
        if (!sdk.exports.has(n)) out.push(`not exported by ains-brain: ${n}`);
    }
    if (/^\s*import\s+(?!.*\sfrom\s)/m.test(code)) out.push("bare import is not allowed");
    const receivers = new Set(["brain"]);
    for (const m of code.matchAll(/(?:const|let|var)\s+(\w+)\s*=\s*new\s+AinsBrain\b/g)) receivers.add(m[1]);
    for (const m of code.matchAll(/\bnew\s+([A-Za-z_$][\w$]*)\s*\(/g)) {
      if (!sdk.classes.has(m[1]) && !BUILTIN_NEW.has(m[1])) out.push(`new ${m[1]}(): not a class of the SDK`);
      if (m[1] === "AinsBrain") {
        const arg = firstArg(code, m.index + m[0].length - 1);
        if (arg.startsWith("{")) for (const k of objectKeys(arg)) if (k !== "..." && !sdk.clientOptions.has(k)) out.push(`AinsBrain option not in the SDK: ${k}`);
      }
    }
    for (const m of code.matchAll(/([A-Za-z_$][\w$]*)\s*(?:\?\.|\.)\s*([A-Za-z_$][\w$]*)\s*\(/g)) {
      const [, recv, name] = m;
      const info = sdk.methods.info.get(name);
      if (receivers.has(recv) && !info) { out.push(`not an SDK call: ${recv}.${name}()`); continue; }
      if (!info) { if (!BUILTIN_CALLS.has(name)) out.push(`call not in the SDK or the language's built-ins: .${name}()`); continue; }
      samples++;
      const arg = firstArg(code, m.index + m[0].length - 1);
      const isObj = arg.startsWith("{");
      if (info.kind === "object") {
        if (!isObj) out.push(`${name}() takes an object (${info.schema})`);
        else for (const k of objectKeys(arg)) if (k !== "..." && !bundle.schemaProps[info.schema]?.has(k)) out.push(`${name}(): field not in ${info.schema}: ${k}`);
      } else if (info.kind === "string" && (isObj || !arg)) out.push(`${name}() takes an id string first, as in the SDK: ${name}(${info.params.split(",")[0]})`);
      else if (info.kind === "options" && isObj) for (const k of objectKeys(arg)) if (!sdk.requestOptions.has(k)) out.push(`${name}(): option not in the SDK: ${k}`);
    }
    for (const m of code.matchAll(/(?<![\w$.])([A-Za-z_$][\w$]*)\s*\(/g)) {
      const n = m[1];
      if (["if", "for", "while", "switch", "catch", "function", "return", "await", "async", "typeof", "new"].includes(n)) continue;
      if (sdk.exports.has(n) && !/^[A-Z]/.test(n)) continue; // isPending
      const declared = new RegExp(`(?:function\\s+${n}\\b|(?:const|let)\\s+${n}\\s*=)`).test(code);
      if (!declared && !/^[A-Z]/.test(n) && !["setTimeout", "parseInt", "Number", "String", "Boolean"].includes(n)) out.push(`function not defined in the sample or the SDK: ${n}()`);
    }
  }
  if (requireSample && samples === 0) out.push("no code sample using the SDK");
  return [...new Set(out)];
}

// ---------------------------------------------------------------- links, structure, length

export function linkProblems(text) {
  const out = [];
  const ours = (u) => OUR_HOSTS.some((re) => re.test(u.hostname)) || OUR_PATHS.some((re) => re.test(u.href));
  for (const raw of text.match(URL_RE) ?? []) {
    let u;
    try { u = new URL(trimUrl(raw)); } catch { out.push(`link not understood: ${raw}`); continue; }
    if (u.protocol !== "https:") out.push(`link is not https: ${u.href}`);
    else if (!ours(u)) out.push(`link to a domain that is not ours: ${u.hostname}`);
  }
  const rest = text.replace(URL_RE, " ");
  for (const m of rest.matchAll(/(?:\]\(|href=["']?|src=["']?|<)\s*(\/\/[^\s)"'>]+)/gi)) out.push(`protocol-relative link: ${m[1]}`);
  for (const m of rest.matchAll(/\]\(\s*([a-z][a-z0-9+.-]*:)/gi)) if (!/^https:$/i.test(m[1])) out.push(`link with scheme ${m[1]}`);
  for (const m of rest.matchAll(BARE_HOST)) { const host = m[1].toLowerCase(); if (!OUR_HOSTS.some((re) => re.test(host))) out.push(`domain that is not ours: ${host}`); }
  return [...new Set(out)];
}
export function structureProblems(body, source) {
  const out = [];
  const a = headings(source.body), b = headings(body);
  if (a.join() !== b.join()) out.push(`headings differ from the source (${a.length} in the source, ${b.length} here)`);
  const ca = codeBlocks(source.body), cb = codeBlocks(body);
  if (ca.length !== cb.length) out.push(`code blocks differ from the source (${ca.length} in the source, ${cb.length} here)`);
  else ca.forEach((c, i) => { if (c.lang !== cb[i].lang || withoutCommentLines(c.code) !== withoutCommentLines(cb[i].code)) out.push(`code block ${i + 1} differs from the source`); });
  return out;
}

// ---------------------------------------------------------------- items and posts

/** Every check on one item: { pass, results: { name: "pass" | "fail" }, reasons }. */
export function checkItem(item, { bundle, languageState, source, titles }) {
  const results = {}, reasons = [];
  const put = (name, problems) => { results[name] = problems.length ? "fail" : "pass"; for (const p of problems) reasons.push(`${name}: ${p}`); };
  const m = item.meta ?? {};
  const body = forCheck(item.body);
  item = { ...item, body };
  if (source) source = { ...source, body: forCheck(source.body) };
  const text = forCheck(`${m.title ?? ""}\n${m.description ?? ""}\n${item.body}`);
  const fm = [];
  if (!m.title) fm.push("title is empty");
  if (m.title && titles?.has(m.title)) fm.push("title already used by an earlier item in this language");
  if (!m.description) fm.push("description is empty");
  if (!/^[a-z0-9]+(?:-[a-z0-9]+)*$/.test(m.slug ?? "")) fm.push("slug must be lowercase words joined by hyphens");
  put("front_matter", fm);
  put("banned", bannedIn(text).map((w) => `banned word: ${w}`));
  put("language_claims", languageClaimsIn(text).map((w) => `language claim: ${w}`));
  put("facts", [...factProblems(text, bundle), ...spelledNumbersIn(text, item.lang).map((w) => `number spelled out (write digits, so it can be checked): ${w}`)]);
  put("code", codeProblems(item.body, bundle, { requireSample: item.lang === "en" }));
  put("links", linkProblems(text));
  if (item.lang === "en") {
    const prose = words(proseOf(item.body));
    put("length", prose < 600 ? [`too short: ${prose} words of text (600 at least)`] : prose > 900 ? [`too long: ${prose} words of text (900 at most)`] : []);
    put("structure", []);
    put("back_translation", []);
  } else {
    put("length", []);
    put("structure", source ? structureProblems(item.body, source) : ["no English source to compare with"]);
    const bt = m.back_translation;
    put("back_translation", !bt ? ["not decided yet"] : bt.checked && bt.pass === false ? [`meaning did not match the source (score ${bt.score})`] : bt.required && !bt.checked ? ["required, not done yet"] : []);
  }
  const st = langState(languageState, item.lang);
  put("gate", st === "passed" ? [] : [`language gate: ${item.lang} is ${st} (it needs a passed production check)`]);
  return { pass: Object.values(results).every((r) => r === "pass"), results, reasons };
}

/** X counts a link as 23 and a CJK character as 2; Bluesky counts graphemes; Mastodon counts a link as 23. */
const graphemes = (s) => [...new Intl.Segmenter().segment(s)].length;
const xLength = (s) => [...s.replace(URL_RE, "x".repeat(23))].reduce((n, c) => n + (/[ᄀ-ᇿ⺀-鿿가-힯豈-﫿＀-￯]/.test(c) ? 2 : 1), 0);
export const LIMITS = {
  x: (s) => xLength(s) <= 280, bluesky: (s) => graphemes(s) <= 300, mastodon: (s) => graphemes(s.replace(URL_RE, "x".repeat(23))) <= 500,
  threads: (s) => graphemes(s) <= 500, linkedin: (s) => graphemes(s) <= 3000,
};

/** Every check on one social post; `core` (the writer's words, no link or label) is what the near-duplicate guard compares. */
export function checkSocial({ channel, lang, text, core, url }, { bundle, record = [], languageState }) {
  const reasons = [];
  text = forCheck(text);
  for (const w of spelledNumbersIn(text, lang)) reasons.push(`number spelled out: ${w}`);
  for (const w of bannedIn(text)) reasons.push(`banned word: ${w}`);
  for (const w of languageClaimsIn(text)) reasons.push(`language claim: ${w}`);
  for (const p of factProblems(text, bundle)) reasons.push(p);
  for (const p of linkProblems(text)) reasons.push(p);
  if (!text.includes(url ?? `${SITE}/blog/`)) reasons.push("no link to the own-site page");
  if (LIMITS[channel] && !LIMITS[channel](text)) reasons.push(`too long for ${channel}`);
  const sig = signature(core ?? text);
  if (nearDuplicate(sig, record)) reasons.push("near-duplicate of an earlier post");
  if (langState(languageState, lang) !== "passed") reasons.push(`language gate: ${lang} is ${langState(languageState, lang)}`);
  return { pass: reasons.length === 0, reasons, sig };
}

/** Titles of the other items in the same language (a title used twice makes title-based duplicate checks unsafe). */
export const titlesBefore = (all, it) => new Set(all.filter((x) => x.lang === it.lang && x.date !== it.date).map((x) => x.meta.title));

/** Re-checks one day's items against the current language state and stores the results. */
export function checkDay({ contentDir, date, bundle, dryRun = false, log = () => {} }) {
  const state = loadState(contentDir);
  const items = loadItems(join(contentDir, "daily")).filter((i) => i.date === date);
  const en = items.find((i) => i.lang === "en");
  const out = [];
  const all = loadItems(join(contentDir, "daily"));
  for (const it of items) {
    const c = checkItem(it, { bundle, languageState: state, source: en, titles: titlesBefore(all, it) });
    out.push({ lang: it.lang, ...c });
    log(`${c.pass ? "ok  " : "HELD"} ${date} ${it.lang}${c.pass ? "" : `\n  - ${c.reasons.join("\n  - ")}`}`);
    if (!dryRun) updateItem(it, { checks: c, publish: c.pass });
  }
  if (!items.length) log(`No items on ${date}.`);
  return out;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const date = process.argv[2] || process.env.TODAY || today();
  const contentDir = process.env.CONTENT_DIR || CONTENT_DIR;
  checkDay({ contentDir, date, bundle: loadBundle(REPO), dryRun: process.env.DRY_RUN === "1", log: (s) => console.log(s) });
}
