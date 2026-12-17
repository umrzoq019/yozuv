// yozuv: Uzbek text in Cyrillic, the 1995 Latin alphabet and the 2027 alphabet (Ö Ğ Ş Ç).
// Port of the Python package; both are tested against ../tests/vectors.json.

export const TUTUQ = "\u02bc"; // ʼ official tutuq sign
const TURNED_COMMA = "\u02bb"; // ʻ mark in oʻ and gʻ (1995 alphabet)
const APOSTROPHES = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032";
const AP = APOSTROPHES.replace(/[\\^\]-]/g, "\\$&");

export const ALPHABET = ["a", "b", "d", "e", "f", "g", "ğ", "h", "i", "j", "k", "l", "m", "n", "o", "ö",
  "p", "q", "r", "s", "ş", "ç", "t", "u", "v", "x", "y", "z", TUTUQ];
const ORDER = new Map(ALPHABET.map((c, i) => [c, i]));

const CYR_SIMPLE = {
  а: "a", б: "b", в: "v", г: "g", д: "d", ж: "j", з: "z", и: "i", й: "y", к: "k", л: "l", м: "m", н: "n",
  о: "o", п: "p", р: "r", с: "s", т: "t", у: "u", ф: "f", х: "x", ч: "ç", ш: "ş", щ: "şç", э: "e", ё: "yo",
  ю: "yu", я: "ya", ў: "ö", қ: "q", ғ: "ğ", ҳ: "h", ы: "i",
};
const LAT_TO_CYR = {
  a: "а", b: "б", d: "д", e: "е", f: "ф", g: "г", ğ: "ғ", h: "ҳ", i: "и", j: "ж", k: "к", l: "л", m: "м",
  n: "н", o: "о", ö: "ў", p: "п", q: "қ", r: "р", s: "с", ş: "ш", ç: "ч", t: "т", u: "у", v: "в", x: "х",
  y: "й", z: "з", [TUTUQ]: "ъ",
};
const NEW_TO_OLD = { ö: "o" + TURNED_COMMA, ğ: "g" + TURNED_COMMA, ş: "sh", ç: "ch" };

const PROTECT = /(?:https?:\/\/|www\.)\S+|[\w.+-]+@[\w-]+\.[\w.-]+|(?<!\w)@\w+|`[^`]*`/gu;
const WORD = new RegExp(`\\p{L}(?:\\p{L}|[${AP}](?=\\p{L}))*[${AP}]?`, "gu");
const AP_RE = new RegExp(`[${AP}]`, "gu");

const isCyr = (c) => c >= "\u0400" && c <= "\u04ff";
const isAlpha = (c) => /\p{L}/u.test(c);
const isUpper = (c) => c !== c.toLowerCase() && c === c.toUpperCase();
const isAp = (c) => c !== "" && APOSTROPHES.includes(c);

function wordScript(w) {
  let cyr = 0, lat = 0;
  for (const c of w) { if (isCyr(c)) cyr++; else if (isAlpha(c)) lat++; }
  if (cyr && lat) return "mixed";
  return cyr ? "cyrillic" : "latin";
}
// Spellings Uzbek never produces (w, th, ph, gh, c outside ch), and brand names that
// start with a small letter followed by a capital (iPhone, eBay, iOS).
function looksForeign(w) {
  const [first, ...rest] = [...w];
  if (first !== first.toUpperCase() && rest.some(isUpper)) return true;
  return /w|th|ph|gh|c(?!h)/u.test(w.toLowerCase());
}
function capsWord(w) {
  const letters = [...w].filter(isAlpha);
  return letters.length > 1 && letters.every(isUpper);
}
function applyCase(src, out, caps) {
  if (!isUpper(src)) return out;
  return caps ? out.toUpperCase() : out[0].toUpperCase() + out.slice(1);
}
function protectedSpans(text) {
  return [...text.matchAll(PROTECT)].map((m) => [m.index, m.index + m[0].length]);
}
const inSpans = (spans, s, e) => spans.some(([ps, pe]) => (ps <= s && s < pe) || (ps < e && e <= pe));

function cyrWordToNew(word, issues, offset) {
  const caps = capsWord(word);
  const chars = [...word];
  const out = [];
  chars.forEach((ch, i) => {
    const lo = ch.toLowerCase();
    const prev = i > 0 ? chars[i - 1].toLowerCase() : "";
    const nxt = i + 1 < chars.length ? chars[i + 1].toLowerCase() : "";
    let r;
    if (lo === "е") r = i === 0 || "аеёиоуэюяўъь".includes(prev) ? "ye" : "e";
    else if (lo === "ц") r = prev && "аеёиоуэюяў".includes(prev) ? "ts" : "s";
    else if (lo === "ъ") r = "еёюя".includes(nxt) && nxt || prev === "ў" ? "" : TUTUQ;
    else if (lo === "ь") r = "";
    else if (lo === "с" && nxt === "ҳ") r = "s" + TUTUQ; // Исҳоқ -> Isʼhoq, not Işoq
    else if (lo in CYR_SIMPLE) {
      r = CYR_SIMPLE[lo];
      if (lo === "щ") issues.push({ start: offset + i, end: offset + i + 1, kind: "ambiguous", message: "Щ has no fixed Uzbek Latin form; check the result", suggestion: null });
    } else if (isAp(ch)) r = TUTUQ;
    else { out.push(ch); return; }
    out.push(r ? applyCase(ch, r, caps) : r);
  });
  return out.join("");
}

function latWordToNew(word, issues, offset) {
  const caps = capsWord(word);
  const chars = [...word];
  const out = [];
  let i = 0;
  while (i < chars.length) {
    const ch = chars[i], lo = ch.toLowerCase(), nxt = chars[i + 1] ?? "";
    if ((lo === "o" || lo === "g") && isAp(nxt)) {
      if (lo === "o" && i + 2 >= chars.length) {
        issues.push({ start: offset + i, end: offset + i + 2, kind: "ambiguous", message: "o followed by an apostrophe at the end of a word: kept as written", suggestion: "ö" });
        out.push(ch + nxt);
      } else out.push(applyCase(ch, lo === "o" ? "ö" : "ğ", caps));
      i += 2; continue;
    }
    if ((lo === "s" || lo === "c") && nxt.toLowerCase() === "h") {
      out.push(applyCase(ch, lo === "s" ? "ş" : "ç", caps));
      i += 2; continue;
    }
    out.push(isAp(ch) ? TUTUQ : ch);
    i++;
  }
  return out.join("");
}

function newWordToOld(word) {
  const caps = capsWord(word);
  return [...word].map((ch) => { const lo = ch.toLowerCase(); return lo in NEW_TO_OLD ? applyCase(ch, NEW_TO_OLD[lo], caps) : ch; }).join("");
}

function newWordToCyr(word) {
  const chars = [...word], lw = word.toLowerCase(), lchars = [...lw];
  const out = [];
  let i = 0;
  while (i < chars.length) {
    const ch = chars[i], lo = lchars[i], two = lo + (lchars[i + 1] ?? ""), prev = i > 0 ? lchars[i - 1] : "";
    const Y = { yo: "ё", yu: "ю", ya: "я", ye: "е" };
    if (two in Y) { out.push(isUpper(ch) ? Y[two].toUpperCase() : Y[two]); i += 2; continue; }
    if (two === "ts" && /^ts(iya|ion|ent)/u.test(lchars.slice(i).join(""))) { out.push(isUpper(ch) ? "Ц" : "ц"); i += 2; continue; }
    if (lo === TUTUQ && prev === "s" && lchars[i + 1] === "h") { i++; continue; } // Isʼhoq -> Исҳоқ
    let r;
    if (lo === "e") r = i === 0 || "aeiouö".includes(prev) && prev ? "э" : "е";
    else if (lo in LAT_TO_CYR) r = LAT_TO_CYR[lo];
    else { out.push(ch); i++; continue; }
    out.push(isUpper(ch) ? r.toUpperCase() : r);
    i++;
  }
  return out.join("");
}

function mapWords(text, fn) {
  const spans = protectedSpans(text);
  let out = "", pos = 0;
  for (const m of text.matchAll(WORD)) {
    const s = m.index, e = s + m[0].length;
    out += text.slice(pos, s) + fn(m[0], s, e, inSpans(spans, s, e));
    pos = e;
  }
  return out + text.slice(pos);
}

export function detectScript(text) {
  let cyr = 0, lat = 0;
  for (const c of text) { if (isCyr(c)) cyr++; else if (isAlpha(c)) lat++; }
  if (!cyr && !lat) return "unknown";
  if (cyr && lat && Math.min(cyr, lat) / Math.max(cyr, lat) > 0.2) return "mixed";
  if (cyr > lat) return "cyrillic";
  const hasNew = /[öğşçÖĞŞÇ]/u.test(text);
  const hasOld = new RegExp(`[oOgG][${AP}]|sh|ch|Sh|Ch|SH|CH`, "u").test(text);
  if (hasNew && hasOld) return "mixed";
  return hasNew ? "new" : "latin";
}

export function convert(text, to = "new", keep = null) {
  if (!["new", "latin", "cyrillic"].includes(to)) throw new Error("to must be 'new', 'latin' or 'cyrillic'");
  const keepL = new Set((keep ?? []).map((k) => k.toLowerCase()));
  const issues = [];
  const src = text.normalize("NFC").replace(/\u0219/gu, "ş").replace(/\u0218/gu, "Ş");
  const nw = mapWords(src, (w, s, e, prot) => {
    if (prot || keepL.has(w.toLowerCase().replace(AP_RE, ""))) return w;
    const script = wordScript(w);
    if (script === "mixed") { issues.push({ start: s, end: e, kind: "mixed_script", message: "Word mixes Cyrillic and Latin letters (often a look-alike letter typed by mistake)", suggestion: null }); return w; }
    if (script === "cyrillic") return cyrWordToNew(w, issues, s);
    if (looksForeign(w)) return w;
    return latWordToNew(w, issues, s);
  });
  if (to === "new") return { text: nw, issues };
  const out = mapWords(nw, (w, s, e, prot) => {
    if (prot || keepL.has(w.toLowerCase()) || wordScript(w) !== "latin" || looksForeign(w)) return w;
    return to === "latin" ? newWordToOld(w) : newWordToCyr(w);
  });
  return { text: out, issues };
}

export const toNew = (text, keep) => convert(text, "new", keep).text;
export const toLatin = (text, keep) => convert(text, "latin", keep).text;
export const toCyrillic = (text, keep) => convert(text, "cyrillic", keep).text;

/** Key under which "Shahar", "şahar", "SHAHAR", "шаҳар" and "Ta'lim"/"talim" match. */
export const searchKey = (text) => toNew(text).toLowerCase().replace(AP_RE, "");

const LOOSE = { ö: "o", ğ: "g", ş: "s", ç: "c", x: "h" };
/** Forgiving key: "sahar" ~ "şahar", "xamma" ~ "hamma". */
export const looseKey = (text) => [...searchKey(text)].map((c) => LOOSE[c] ?? c).join("");

/** Array sort key in the official 2027 order (… O Ö P … S Ş Ç T …). */
export const sortKey = (text) => [...toNew(text).toLowerCase()].map((c) => ORDER.get(c) ?? ALPHABET.length + c.codePointAt(0));

/** Comparator for Array.prototype.sort. */
export function compare(a, b) {
  const ka = sortKey(a), kb = sortKey(b);
  for (let i = 0; i < Math.min(ka.length, kb.length); i++) if (ka[i] !== kb[i]) return ka[i] - kb[i];
  return ka.length - kb.length;
}

/** What would need changing for the 2027 alphabet, plus mixed-script words. */
export function check(text) {
  const issues = [];
  mapWords(text, (w, s, e, prot) => {
    if (prot) return w;
    const script = wordScript(w);
    if (script === "mixed") issues.push({ start: s, end: e, kind: "mixed_script", message: "Word mixes Cyrillic and Latin letters", suggestion: null });
    else if (script === "cyrillic") issues.push({ start: s, end: e, kind: "cyrillic", message: "Cyrillic word", suggestion: toNew(w) });
    else if (!looksForeign(w)) { const n = toNew(w); if (n !== w) issues.push({ start: s, end: e, kind: "old_alphabet", message: "Uses the 1995 alphabet or a non-standard apostrophe", suggestion: n }); }
    return w;
  });
  return issues;
}
