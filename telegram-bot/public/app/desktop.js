// Desktop app only (Tauri): decides the "correct as I type" fixes for words typed in any program.
// The keyboard listener lives in app/src-tauri/src/autotype.rs; this page stays loaded while the
// window is hidden in the tray, so corrections keep working with the window closed.
import { convert } from "/yozuv/index.js";

const AP_CLASS = "'\u2018\u2019\u02bb\u02bc`\u00b4\u02b9\u2032\u201b";
const OLD = new RegExp(`sh|ch|[oOgG][${AP_CLASS}]`, "i");
const ORDINAL = new RegExp(`^\\d+-(?:chi|chisi|chidan|chiga|chida|chinchi|o[${AP_CLASS}]rin)$`, "i");
const BARE_TRIM = new RegExp(`^[-\u2018'\`\u00b4\u02b9\u2032\u201b«“"]+|[-\u2019'\`\u00b4\u02b9\u2032\u201b»”"]+$`, "g");
const AP_ALL = new RegExp(`[${AP_CLASS}]`, "g");
const TLD = "(?:com|org|net|uz|ru|io|dev|app|me|ai|edu|gov|info|biz|co|uk|de|kz|kg|tj|tm|az|tr|tv|gg|cc|ly|xyz|tech|site|online)";
const PROTECT = new RegExp(
  `(?:https?:\\/\\/|www\\.)\\S+|[\\w.+-]+@[\\w-]+\\.[\\w.-]+|(?<!\\w)@\\w+|\`[^\`]*\`` +
  `|(?<![A-Za-z0-9._/-])(?:[A-Za-z0-9-]+\\.)+(?:[a-z]{2,24}\\/[^\\s<>")\\]]*|${TLD}(?![A-Za-z0-9_-]))` +
  `|(?<![A-Za-z0-9_])[A-Za-z0-9_-]+(?:\\.[A-Za-z0-9_-]+)*\\.(?:sh|bash|zsh|fish|csh|patch|chm|cshtml|shtml)(?![A-Za-z0-9_-])`,
  "gu"
);
const WORD_DONE = new RegExp(`[\\p{L}\\p{M}\\p{N}${AP_CLASS}-]+(?=[\\s.,!?;:)\\]}"»…\u201d\u2014\u2013])`, "gu");
const ISSUE_URL = "https://github.com/umrzoq019/yozuv/issues/new?template=wrong-word.yml";

export function ignoreKey(word) {
  return word.replace(BARE_TRIM, "").toLowerCase().replace(AP_ALL, "'");
}

// `converted` is the word as the library writes it in its sentence (context keeps English words)
export function correction(word, converted) {
  const bare = word.replace(BARE_TRIM, "");
  if (!bare || !OLD.test(bare) || /[\u0400-\u04FF@/\\_]/.test(word)) return null;
  if (/\d/.test(bare) && !ORDINAL.test(bare)) return null;
  const out = converted ?? convert(word, "new").text;
  return out !== word ? out : null;
}

const TOKEN = new RegExp(`[\\p{L}\\p{M}\\p{N}${AP_CLASS}-]+`, "gu");

// `held`: that many characters at the start were just taken back; words inside them stay as typed
export function fixTailText(tail, ignored = new Set(), before = "", held = 0) {
  // convert the whole stretch once, then take each word from it: neighbours decide English or Uzbek
  const full = before + tail;
  const typed = [...full.matchAll(TOKEN)];
  const converted = convert(full, "new").text.match(TOKEN) || [];
  const inContext = new Map(typed.length === converted.length ? typed.map((m, i) => [m.index - before.length, converted[i]]) : []);
  const normIgnored = new Set([...ignored].map(ignoreKey));
  const spans = [...tail.matchAll(PROTECT)].map((m) => [m.index, m.index + m[0].length]);
  const isProt = (s, e) => spans.some(([ps, pe]) => (ps <= s && s < pe) || (ps < e && e <= pe));
  let changed = 0;
  const out = tail.replace(WORD_DONE, (w, offset) => {
    const end = offset + w.length;
    const prev = offset > 0 ? tail[offset - 1] : "";
    const next = end < tail.length ? tail[end] : "";
    if (end <= held || isProt(offset, end) || /[@/\\_]/.test(prev) || /[@/\\_]/.test(next) || normIgnored.has(ignoreKey(w))) return w;
    const fixed = correction(w, inContext.get(offset));
    if (fixed) { changed++; return fixed; }
    return w;
  });
  return { text: out, changed };
}

const tauri = typeof window !== "undefined" ? window.__TAURI__ : null;
if (tauri) {
  let fixed = 0;
  tauri.event.listen("autotype-tail", async ({ payload: { seq, tail, before, held } }) => {
    const ignored = new Set(await tauri.core.invoke("autotype_ignored"));
    const res = fixTailText(tail, ignored, before, held);
    if (res.text !== tail) {
      const applied = await tauri.core.invoke("autotype_apply", { seq, tail, fixed: res.text });
      if (applied !== false) fixed += res.changed;
    }
  });
  // Status line: shows live-typing status plus a quick wrong-word report link.
  const bar = Object.assign(document.createElement("div"), { id: "autotype-status" });
  bar.style.cssText = "position:fixed;left:0;right:0;bottom:0;padding:6px 12px;font:13px system-ui;background:#10233f;color:#e8eef7;z-index:99;display:flex;justify-content:space-between;align-items:center;gap:12px";
  const status = document.createElement("span");
  const report = Object.assign(document.createElement("a"), {
    href: ISSUE_URL,
    target: "_blank",
    rel: "noopener",
    textContent: "Xato soʻz haqida xabar",
  });
  report.style.cssText = "color:#8ec5ff;text-decoration:none;white-space:nowrap";
  bar.append(status, report);
  document.body.append(bar);
  const show = async () => {
    try {
      const s = await tauri.core.invoke("autotype_state");
      status.textContent = !s.listening ? "⚠ Klaviaturani kuzatib boʻlmadi (macOS: Accessibility ruxsatini bering; Linux: X11 kerak)"
        : !s.enabled ? "Yozayotganda tuzatish oʻchirilgan (tray menyusida yoqing)"
        : `✓ Yozayotganda tuzatish yoqilgan: boshqa dasturlarda ham ishlaydi · ${s.words} soʻz koʻrildi · ${fixed} ta tuzatildi`;
    } catch (e) { status.textContent = "⚠ " + e; }
  };
  show(); setInterval(show, 2000);
}
