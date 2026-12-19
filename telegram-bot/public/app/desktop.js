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
  tauri.event.listen("autotype-word", ({ payload: { seq, word, boundary } }) => {
    const out = correction(word);
    if (out) tauri.core.invoke("autotype_apply", { seq, word, out, boundary });
  });
}
