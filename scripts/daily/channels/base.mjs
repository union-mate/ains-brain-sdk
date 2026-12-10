// What every publisher shares: which secrets turn it on, and the body an article channel posts.
import { secretFor, DISCLOSURE, READ_MORE, AI_LABEL } from "../config.mjs";

/** enabled(env, lang): true when every secret exists (per language or for all), else why it is off. */
export const needs = (...names) => (env, lang) => {
  const missing = names.filter((n) => !secretFor(env, n, lang));
  return missing.length ? `set ${missing.join(", ")}` : true;
};
export const secrets = (env, lang, ...names) => names.map((n) => secretFor(env, n, lang));
/** An article as a channel posts it: the disclosure first, the text, then the own-site page. */
export const articleBody = ({ item, lang, url }) => `*${DISCLOSURE[lang]}*\n\n${item.body.trim()}\n\n---\n\n${READ_MORE[lang]}: ${url}\n`;
export { AI_LABEL, secretFor };
