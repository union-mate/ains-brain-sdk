#!/usr/bin/env node
/**
 * Posts the day's items to the channels in the design's matrix, each within its weekly cap, and records every URL in
 * the item's front matter (`published`). Also writes the weekly paste pack for channels with no API.
 *
 *   node scripts/daily/publish.mjs              # today's items (UTC); DRY_RUN=1: what would be posted, no call, no change
 *   node scripts/daily/publish.mjs pastepack    # content/paste-pack/<ISO week>.md for Juejin, CSDN and Velog
 *
 * An item is posted only when every check passes again now (so a hand-edited `publish: true` changes nothing), its
 * language's gate has passed, the channel is on (its secrets exist), the record does not show it posted, the weekly
 * cap and spacing allow it, and (where the API can list the account's posts) the channel does not already have it.
 */
import { join, resolve } from "node:path";
import { writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
import { MATRIX, PASTE, AI_LABEL, DISCLOSURE, READ_MORE, pageUrl, addDays, isoWeek, today, REPO, CONTENT_DIR } from "./config.mjs";
import { loadBundle } from "./bundle.mjs";
import { checkItem, checkSocial } from "./check.mjs";
import { loadItems, loadState, langState, updateItem, readJSON, loadHashes, writeIfChanged } from "./record.mjs";
import { CHANNELS } from "./channels/index.mjs";
import { redact } from "./channels/http.mjs";

const SECRETISH = /KEY|TOKEN|PASSWORD|SECRET|PAT$/;
const secretValues = (env) => Object.entries(env).filter(([k, v]) => SECRETISH.test(k) && v).map(([, v]) => v);

/** Whether a channel may post in a language on a date: under its weekly cap (posts recorded in the 7 days ending
 *  that date) and spaced at least 7/cap days (rounded down) after the last post. Counted from the repo's record. */
export function capAllows({ items, channel, lang, date }) {
  const cap = MATRIX[channel]?.[lang];
  if (!cap) return { ok: false, reason: `${channel} does not post in ${lang}` };
  const at = items.filter((i) => i.lang === lang).map((i) => i.meta.published?.[channel]?.at).filter(Boolean);
  const week = at.filter((d) => d >= addDays(date, -6) && d <= date).length;
  if (week >= cap) return { ok: false, reason: `weekly cap reached (${week} of ${cap} in the 7 days to ${date})` };
  const last = at.filter((d) => d <= date).sort().at(-1);
  const gap = Math.floor(7 / cap);
  if (last && addDays(last, gap) > date) return { ok: false, reason: `spacing: last post ${last}, next from ${addDays(last, gap)}` };
  return { ok: true };
}

export async function publishDay({ contentDir, date, env = process.env, fetch = globalThis.fetch, dryRun = false, log = () => {}, bundle, channels = CHANNELS }) {
  const items = loadItems(join(contentDir, "daily"));
  const state = loadState(contentDir);
  const social = readJSON(join(contentDir, "daily", date, "social.json"), {});
  const hashes = loadHashes(contentDir);
  const todays = items.filter((i) => i.date === date);
  const en = todays.find((i) => i.lang === "en");
  const hidden = secretValues(env);
  const r = { posted: [], skipped: [], errors: [], wouldPost: [] };
  const skip = (channel, lang, reason) => { r.skipped.push({ channel, lang, reason }); log(`skip ${channel}:${lang}: ${reason}`); };
  if (!todays.length) { log(`${dryRun ? "Dry run: n" : "N"}othing to publish on ${date}.`); return r; }

  for (const ch of channels) {
    for (const lang of Object.keys(MATRIX[ch.id] ?? {})) {
      const it = todays.find((i) => i.lang === lang);
      if (!it) { skip(ch.id, lang, "no item today"); continue; }
      const on = ch.enabled(env, lang);
      if (on !== true) { skip(ch.id, lang, `off: ${on}`); continue; }
      const c = checkItem(it, { bundle, languageState: state, source: en });
      if (!c.pass) { skip(ch.id, lang, `checks failed: ${Object.entries(c.results).filter(([, v]) => v === "fail").map(([k]) => (k === "gate" ? `gate (language ${langState(state, lang)})` : k)).join(", ")}`); continue; }
      if (it.meta.published?.[ch.id]?.url) { skip(ch.id, lang, `already posted: ${it.meta.published[ch.id].url}`); continue; }
      const cap = capAllows({ items, channel: ch.id, lang, date });
      if (!cap.ok) { skip(ch.id, lang, cap.reason); continue; }
      const url = pageUrl(lang, it.meta.slug);
      let text;
      if (ch.kind === "social") {
        const p = social[`${ch.id}:${lang}`];
        if (!p?.ok) { skip(ch.id, lang, p ? `post refused: ${p.reasons.join("; ")}` : "no post written"); continue; }
        const core = p.text.split("\n\n")[0];
        const others = hashes.posts.filter((h) => !(h.key === `${ch.id}:${lang}` && h.date === date));
        const sc = checkSocial({ channel: ch.id, lang, text: p.text, core, url }, { bundle, record: others, languageState: state });
        if (!sc.pass) { skip(ch.id, lang, `post refused: ${sc.reasons.join("; ")}`); continue; }
        text = p.text;
      }
      if (dryRun) { r.wouldPost.push({ channel: ch.id, lang, url }); log(`Dry run: would post ${date} ${lang} to ${ch.id} (${url}), unless the channel already has it.`); continue; }
      const ctx = { item: it, lang, url, text, env, fetch, date };
      try {
        const found = ch.find ? await ch.find(ctx) : null;
        if (found) {
          updateItem(it, { published: { ...(it.meta.published ?? {}), [ch.id]: { url: found, at: date, recovered: true } } });
          r.posted.push({ channel: ch.id, lang, url: found, recovered: true });
          log(`${ch.id}:${lang} was already there: recorded ${found}`);
          continue;
        }
        const made = await ch.post(ctx);
        updateItem(it, { published: { ...(it.meta.published ?? {}), [ch.id]: { url: made.url, at: date } } });
        r.posted.push({ channel: ch.id, lang, url: made.url });
        log(`posted ${ch.id}:${lang}: ${made.url}`);
      } catch (e) {
        const error = redact(String(e?.message ?? e), hidden);
        r.errors.push({ channel: ch.id, lang, error });
        log(`FAILED ${ch.id}:${lang}: ${error}`);
      }
    }
  }
  if (dryRun) log(`Dry run: ${r.wouldPost.length} posts would go out on ${date}. Nothing posted, nothing changed.`);
  return r;
}

/** The weekly paste pack: for each channel with no API, the newest item of this ISO week whose checks and language gate
 *  pass, with its AI label, for a person to post by hand. */
export async function pastePack({ contentDir, date, dryRun = false, log = () => {}, bundle = loadBundle(REPO) }) {
  const week = isoWeek(date);
  const file = join(contentDir, "paste-pack", `${week}.md`);
  const state = loadState(contentDir);
  const items = loadItems(join(contentDir, "daily")).filter((i) => isoWeek(i.date) === week && i.date <= date);
  const parts = [`# Paste pack ${week}`, "", "For a person to post by hand: one item a week per channel. Paste the title and the text as they are; the AI label stays at the top.", ""];
  for (const [channel, lang] of Object.entries(PASTE)) {
    const name = { juejin: "Juejin", csdn: "CSDN", velog: "Velog" }[channel];
    parts.push(`## ${name} (${lang})`, "");
    if (langState(state, lang) !== "passed") { parts.push(`Nothing this week: the language gate for ${lang} is ${langState(state, lang)}.`, ""); continue; }
    const en = (d) => loadItems(join(contentDir, "daily")).find((i) => i.date === d && i.lang === "en");
    const pick = items.filter((i) => i.lang === lang && checkItem(i, { bundle, languageState: state, source: en(i.date) }).pass).at(-1);
    if (!pick) { parts.push("Nothing this week: no item in this language passed every check.", ""); continue; }
    const url = pageUrl(lang, pick.meta.slug);
    parts.push(`Title: ${pick.meta.title}`, "", "~~~~markdown", `> ${AI_LABEL[lang]}`, "", `*${DISCLOSURE[lang]}*`, "", pick.body.trim(), "", `${READ_MORE[lang]}: ${url}?ref=${channel}`, "~~~~", "");
  }
  const text = `${parts.join("\n").trim()}\n`;
  if (dryRun) { log(`Dry run: would write ${file}. Nothing changed.`); return { file, text }; }
  writeIfChanged(file, text);
  log(`Wrote ${file}`);
  return { file, text };
}

async function main() {
  const [cmd] = process.argv.slice(2);
  const contentDir = resolve(process.env.CONTENT_DIR || CONTENT_DIR);
  const date = process.env.TODAY || today();
  const dryRun = process.env.DRY_RUN === "1";
  const hidden = secretValues(process.env);
  const log = (s) => { const t = redact(s, hidden); console.log(t); if (process.env.GITHUB_STEP_SUMMARY) writeFileSync(process.env.GITHUB_STEP_SUMMARY, `${t}\n`, { flag: "a" }); };
  if (cmd === "pastepack") { await pastePack({ contentDir, date, dryRun, log }); return; }
  if (cmd) { console.error("usage: publish.mjs [pastepack]"); process.exit(2); }
  const r = await publishDay({ contentDir, date, dryRun, log, bundle: loadBundle(REPO) });
  if (r.errors.length) { log(`${r.errors.length} channel posts failed (above); the others went out.`); process.exitCode = 1; }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  main().catch((e) => { console.error(redact(e.message, secretValues(process.env))); process.exit(1); });
}
