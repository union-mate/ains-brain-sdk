// Words no daily article or post may contain, in any of the eight languages. Every list applies to every language:
// a Japanese page with an English banned word fails too. Built on the weekly queue's list (scripts/content-queue.mjs).
import { BANNED } from "../content-queue.mjs";

/** A whole word in any script: not glued to another letter or digit on either side. */
const w = (src) => new RegExp(`(?<![\\p{L}\\p{N}])(?:${src})(?![\\p{L}\\p{N}])`, "iu");
/** A substring (for scripts without spaces, and for stems). */
const s = (src) => new RegExp(src, "iu");

/** The word rule ("model", "prompt") and names of suppliers, engines and tests, in each language. */
export const WORD_RULE = [
  ...BANNED.filter((re) => !/multilingual|non-english|any language|every language|japanese/.test(re.source)),
  s("モデル"), s("プロンプト"), s("模型"), s("提示词"), s("提示"), s("모델"), s("프롬프트"),
  s("modelo"), s("modell"), s("mod[eè]le"), w("invites?"), w("indicaç(?:ão|ões)"),
  s("ベンチマーク"), s("基准测试"), s("评测"), s("벤치마크"), s("エンジン"), s("引擎"), s("엔진"), w("motor(?:es)?"), w("moteurs?"),
  s("グーグル"), s("ジェミニ"), s("谷歌"), s("구글"), s("제미나이"), s("チャットGPT"), s("オープンAI"), s("クロード"), s("클로드"),
  s("大規模言語"), s("大语言"), s("大型语言"), s("대규모 언어"),
];

/** Superlatives, in each language. */
export const SUPERLATIVES = [
  w("best"), w("fastest"), w("cheapest"), w("greatest"), w("ultimate"), w("world[- ]class"), w("unmatched"), w("unparalleled"),
  w("unrivall?ed"), w("industry[- ]leading"), w("market[- ]leading"), w("leading"), w("state[- ]of[- ]the[- ]art"), w("revolutionary"),
  w("perfect(?:ly)?"), w("number one"), s("#1\\b"), w("most (?:powerful|advanced|accurate|reliable|complete)"), w("blazing(?:ly)?"),
  s("最高"), s("最強"), s("最先端"), s("最速"), s("最良"), s("最安"), s("業界初"), s("世界初"), s("業界最"), s("世界最"), s("完璧"), s("圧倒的"), s("ナンバーワン"),
  s("最好"), s("最强"), s("最佳"), s("最快"), s("最先进"), s("最便宜"), s("领先"), s("一流"), s("顶级"), s("完美"), s("无与伦比"), s("首屈一指"), s("第一名"),
  s("최고"), s("최강"), s("최첨단"), s("최상"), s("가장 빠른"), s("가장 좋은"), s("업계 최초"), s("세계 최초"), s("완벽"), s("독보적"), s("넘버원"),
  w("(?:el|la|los|las) mejor(?:es)?"), w("(?:el|la) más rápid[oa]"), w("líder(?:es)? (?:del|en el) (?:sector|mercado)"), w("de clase mundial"),
  w("perfect[oa]s?"), w("revolucionari[oa]s?"), w("inigualables?"), w("sin igual"), w("insuperables?"), w("número uno"),
  w("(?:o|a|os|as) melhor(?:es)?"), w("mais rápid[oa] do"), w("líder(?:es)? do (?:setor|mercado)"), w("de classe mundial"), w("perfeit[oa]s?"),
  w("revolucionári[oa]s?"), w("incomparáve(?:l|is)"), w("sem igual"), w("número um"),
  w("(?:der|die|das|den|dem) beste[nrs]?"), w("am besten"), w("beste[nrs]?"), w("schnellste[nrs]?"), w("marktführend\\w*"), w("branchenführend\\w*"),
  w("weltklasse"), w("perfekt\\w*"), w("revolutionär\\w*"), w("unübertroffen\\w*"), w("nummer eins"),
  w("(?:le|la|les) meilleur(?:e|s|es)?"), w("le plus rapide"), w("leader du (?:marché|secteur)"), w("de classe mondiale"), w("parfait(?:e|s|es)?"),
  w("révolutionnaires?"), w("inégalée?s?"), w("sans égal"), w("numéro un"), w("ultimes?"),
];

/** Any claim that languages other than English work (no language is claimed until its production check passes). */
export const LANGUAGE_CLAIMS = [
  w("multilingual"), w("multi-language"), w("non-english"), w("any language"), w("every language"), w("other languages"), w("all languages"),
  w("(?<!programming )languages?"), w("locales?"), w("locali[sz]\\w*"), w("i18n"), w("l10n"), w("translat\\w*"), w("japanese"), w("chinese"), w("korean"), w("spanish"), w("portuguese"), w("german"), w("french"),
  s("多言語"), s("日本語"), s("中国語"), s("韓国語"), s("スペイン語"), s("ポルトガル語"), s("ドイツ語"), s("フランス語"), s("(?<!プログラミング)言語"), s("翻訳"),
  s("多语言"), s("多語言"), s("中文"), s("日语"), s("日文"), s("韩语"), s("韩文"), s("西班牙语"), s("葡萄牙语"), s("德语"), s("法语"), s("(?<!编程)语言"), s("翻译"),
  s("다국어"), s("한국어"), s("일본어"), s("중국어"), s("스페인어"), s("포르투갈어"), s("독일어"), s("프랑스어"), s("(?<!프로그래밍 ?)언어"), s("번역"),
  w("multiling\\w*"), w("idiomas?"), w("japonés"), w("chino"), w("coreano"), w("español"), w("portugués"), w("alemán"), w("francés"), w("traduc\\w*"),
  w("japonês"), w("chinês"), w("espanhol"), w("português"), w("alemão"), w("francês"), w("línguas?"),
  w("mehrsprachig\\w*"), w("sprachen?"), w("japanisch\\w*"), w("chinesisch\\w*"), w("koreanisch\\w*"), w("spanisch\\w*"), w("portugiesisch\\w*"),
  w("deutsch"), w("französisch\\w*"), w("übersetz\\w*"),
  w("langues?"), w("japonais(?:e|es)?"), w("chinois(?:e|es)?"), w("coréen(?:ne|s|nes)?"), w("espagnol(?:e|s|es)?"), w("portugais(?:e|es)?"),
  w("allemand(?:e|s|es)?"), w("français(?:e|es)?"),
];

/** Numbers spelled out (eleven and up, per language): the facts check reads digits, so a number must be written in
 *  digits to be checked. Applied to items in that language only ("once" is English, "once" is eleven in Spanish). */
export const SPELLED = {
  en: [w("(?:eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundreds?|thousands?|billions?|percent|per cent|dozens?)")],
  es: [w("(?:once|doce|trece|catorce|quince|dieci\\p{L}+|veinte|veinti\\p{L}+|treinta|cuarenta|cincuenta|sesenta|setenta|ochenta|noventa|cien|ciento|cientos|mil|por ciento)")],
  "pt-BR": [w("(?:onze|doze|treze|catorze|quatorze|quinze|dezesseis|dezessete|dezoito|dezenove|vinte|trinta|quarenta|cinquenta|sessenta|setenta|oitenta|noventa|cem|cento|centenas?|mil|por cento)")],
  de: [w("(?:elf|zwölf|dreizehn|vierzehn|fünfzehn|sechzehn|siebzehn|achtzehn|neunzehn|prozent)"), w("(?:\\p{L}*und)?(?:zwanzig|dreißig|vierzig|fünfzig|sechzig|siebzig|achtzig|neunzig)"), w("\\p{L}*(?:hundert|tausend)")],
  fr: [w("(?:onze|douze|treize|quatorze|quinze|seize|vingts?|trente|quarante|cinquante|soixante|cents?|mille|pour cent)")],
  ja: [s("百分之"), s("[一二三四五六七八九]*[十百千万億][一二三四五六七八九十百千万億]*(?:倍|パーセント|%|ドル|円|ミリ秒|秒|件|人|名|回|個|日間|週間|か月|ヶ月|年)")],
  "zh-Hans": [s("百分之"), s("[一二三四五六七八九两]*[十百千万亿][一二三四五六七八九十百千万亿两]*(?:倍|%|美元|元|毫秒|秒|个|件|人|名|次|天|周|个月|年)")],
  ko: [s("[일이삼사오육칠팔구]?[십백천만]\\s?(?:배|퍼센트|달러|원|밀리초|초|명|건|번|개월|년)(?![\\p{L}])")],
};

/** Text as the checks read it: NFKC (full-width letters and digits become plain ones) and no invisible format characters
 *  (zero-width spaces, soft hyphens), so neither can hide a word or a number. */
export const forCheck = (text) => String(text).normalize("NFKC").replace(/\p{Cf}/gu, "");

const hits = (list, text) => list.filter((re) => re.test(text)).map((re) => text.match(re)[0]);
export const bannedIn = (text) => { const t = forCheck(text); return [...new Set([...hits(WORD_RULE, t), ...hits(SUPERLATIVES, t)])]; };
export const languageClaimsIn = (text) => [...new Set(hits(LANGUAGE_CLAIMS, forCheck(text)))];
export const spelledNumbersIn = (text, lang) => [...new Set(hits(SPELLED[lang] ?? [], forCheck(text)))];
/** The banned words, for the writer's instructions (it is told to avoid them; the checks decide). */
export const BANNED_EXAMPLES = "model, prompt, モデル, プロンプト, 模型, 提示词, 提示, 모델, 프롬프트, modelo, Modell, Prompt, modèle, invite, benchmark, engine, LLM, any company or product name other than AINS Brain, and superlatives (best, fastest, leading, perfect, 最高, 最好, 최고, el mejor, der beste, le meilleur...)";
