// Desktop app only (Tauri): decides the "correct as I type" fixes for words typed in any program.
// The keyboard listener lives in app/src-tauri/src/autotype.rs; this page stays loaded while the
// window is hidden in the tray, so corrections keep working with the window closed.
import { convert } from "/yozuv/index.js";

const OLD = /sh|ch|[oOgG][ʻʼ'’‘`]/i;
const ENGLISH = new Set(("she shop show share should shall shell shift ship shirt shoe short shot shut sharp shape " +
  "chat change chance chair cheap chief child children choose chose chosen church much such which each rich teach " +
  "reach search english fish wish push cash flash fresh crash lunch branch match watch catch touch beach coach " +
  "bash hash dash rush brush finish publish wash dish shadow shower shoot shout chart chain chess chest chin").split(" "));

export function correction(word) {
  const bare = word.replace(/^[-‘'`]+|[-’'`]+$/g, "");
  if (!bare || !OLD.test(bare) || /[\u0400-\u04FF\d@/\\_]/.test(word)) return null;
  if (ENGLISH.has(bare.toLowerCase().replace(/[ʻʼ'’‘`]/g, "'"))) return null;
  const out = convert(word, "new").text;
  return out !== word ? out : null;
}

const tauri = window.__TAURI__;
if (tauri) {
  let fixed = 0;
  // Fix the finished words of a tail (text typed since the last pause); the last word is left
  // alone unless a space or punctuation follows it, since it may still be being typed.
  const fixTail = (tail, ignored) => tail.replace(/[\p{L}\p{M}ʻʼ'’‘`-]+(?=[\s.,!?;:)\]}"»…])/gu, (w) => {
    const out = ignored.has(w.toLowerCase()) ? null : correction(w);
    if (out) fixed++;
    return out || w;
  });
  tauri.event.listen("autotype-tail", async ({ payload: { seq, tail } }) => {
    const ignored = new Set(await tauri.core.invoke("autotype_ignored"));
    const out = fixTail(tail, ignored);
    if (out !== tail) tauri.core.invoke("autotype_apply", { seq, tail, fixed: out });
  });
  // Status line: shows that correction in other programs is on and working.
  const bar = Object.assign(document.createElement("div"), { id: "autotype-status" });
  bar.style.cssText = "position:fixed;left:0;right:0;bottom:0;padding:6px 12px;font:13px system-ui;background:#10233f;color:#e8eef7;z-index:99";
  document.body.append(bar);
  const show = async () => {
    try {
      const s = await tauri.core.invoke("autotype_state");
      bar.textContent = !s.listening ? "⚠ Klaviaturani kuzatib boʻlmadi (macOS: Accessibility ruxsatini bering; Linux: X11 kerak)"
        : !s.enabled ? "Yozayotganda tuzatish oʻchirilgan (tray menyusida yoqing)"
        : `✓ Yozayotganda tuzatish yoqilgan: boshqa dasturlarda ham ishlaydi · ${s.words} soʻz koʻrildi · ${fixed} ta tuzatildi`;
    } catch (e) { bar.textContent = "⚠ " + e; }
  };
  show(); setInterval(show, 2000);
}
