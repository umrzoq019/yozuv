// As-you-type mode: when a word is finished in a text field, a word in the old Latin spelling
// (shahar, o'qituvchi, choy) becomes the new alphabet (şahar, öqituvçi, çoy). Backspace right after a
// correction brings the typed word back, and that word is then left alone. Cyrillic is never touched.
(async () => {
  if (window.__yozuvAutotype) return;
  window.__yozuvAutotype = true;

  // The library lives in the extension's background; a finished word goes there and comes back converted
  const convertWord = (word) => chrome.runtime.sendMessage({ type: "word", word }).catch(() => word);
  let cfg = await chrome.storage.local.get({ autotype: false, off: [] });
  chrome.storage.onChanged.addListener((changes) => {
    for (const [k, v] of Object.entries(changes)) cfg[k] = v.newValue;
  });
  const enabled = () => cfg.autotype && !(cfg.off || []).includes(location.hostname);

  const BOUNDARY = /^[\s.,!?;:)\]}"»…]$/u;
  const WORD = /[\p{L}\p{M}ʻʼ'’‘`-]/u;
  const OLD = /sh|ch|[oOgG][ʻʼ'’‘`]/i;
  // Common English words that look like old-spelling Uzbek; brand names are handled by the library
  const ENGLISH = new Set(("she shop show share should shall shell shift ship shirt shoe short shot shut sharp shape " +
    "chat change chance chair cheap chief child children choose chose chosen church much such which each rich teach " +
    "reach search english fish wish push cash flash fresh crash push lunch branch match watch catch touch beach coach " +
    "bash hash dash rush brush finish publish wash push dish shadow shower shoot shout chart chain chess chest chin").split(" "));
  const ignored = new Set();     // words the user took back with Backspace
  let last = null;               // the last correction, for Backspace
  let busy = false;              // true while yozuv itself edits, so its own input events are ignored
  const type = (text) => { busy = true; try { document.execCommand("insertText", false, text); } finally { busy = false; } };

  const skipField = (el) => {
    if (el.isContentEditable) return !!el.closest(".monaco-editor, .cm-editor, .CodeMirror, pre, code, [data-yozuv-off]");
    if (el.tagName === "TEXTAREA") return !!el.closest("[data-yozuv-off]");
    return !(el.tagName === "INPUT" && ["text", "search", ""].includes((el.getAttribute("type") || "").toLowerCase()));
  };

  async function correction(word) {
    const bare = word.replace(/^[-‘'`]+|[-’'`]+$/g, "");
    if (!bare || !OLD.test(bare) || /[\u0400-\u04FF\d@/\\_]/.test(word)) return null;
    const lw = bare.toLowerCase().replace(/[ʻʼ'’‘`]/g, "'");
    if (ENGLISH.has(lw) || ignored.has(lw)) return null;
    const out = await convertWord(word);
    return typeof out === "string" && out !== word ? out : null;
  }

  function wordBefore(text, end) {
    let start = end;
    while (start > 0 && WORD.test(text[start - 1])) start--;
    return start;
  }

  // Fields: select the word, type the correction over it (keeps the browser's undo), put the caret back
  async function fixField(el, blen) {
    const caret = el.selectionStart;
    if (caret !== el.selectionEnd) return;
    const end = caret - blen, start = wordBefore(el.value, end);
    const word = el.value.slice(start, end), out = await correction(word);
    if (!out || el.value.slice(start, end) !== word) return;      // the text changed meanwhile
    const now = el.selectionStart, delta = out.length - word.length;
    el.setSelectionRange(start, end);
    type(out);
    const back = now >= end ? now + delta : now;
    el.setSelectionRange(back, back);
    last = back === start + out.length + blen ? { el, start, out, word, after: back, blen } : null;
  }

  async function fixEditable(blen) {
    let sel = getSelection();
    if (!sel.isCollapsed || sel.focusNode?.nodeType !== Node.TEXT_NODE) return;
    const node = sel.focusNode, caret = sel.focusOffset;
    const end = caret - blen, start = wordBefore(node.data, end);
    const word = node.data.slice(start, end), out = await correction(word);
    if (!out || !node.isConnected || node.data.slice(start, end) !== word) return;
    sel = getSelection();
    if (!sel.isCollapsed || sel.focusNode !== node || sel.focusOffset < end) return;   // the caret moved elsewhere
    const ahead = [...node.data.slice(end, sel.focusOffset)].length;
    const r = document.createRange();
    r.setStart(node, start); r.setEnd(node, end);
    sel.removeAllRanges(); sel.addRange(r);
    type(out);
    for (let i = 0; i < ahead; i++) sel.modify("move", "forward", "character");
    last = ahead === blen ? { el: null, node: sel.focusNode, out, word, blen, offset: sel.focusOffset } : null;
  }

  document.addEventListener("input", (e) => {
    const el = e.target;
    if (busy || !enabled() || e.isComposing || skipField(el)) return;
    let blen = 0;
    if (e.inputType === "insertText" && e.data && BOUNDARY.test(e.data)) blen = e.data.length;
    else if (e.inputType === "insertLineBreak" && !el.isContentEditable) blen = 1;
    if (!blen) { last = null; return; }
    if (el.isContentEditable) fixEditable(blen); else fixField(el, blen);
  }, true);

  // Backspace right after a correction: the typed word comes back and is left alone from now on
  document.addEventListener("keydown", (e) => {
    const l = last;
    if (e.key !== "Backspace" || !l || !enabled()) return;
    const el = e.target;
    if (l.el && el === l.el && el.selectionStart === l.after && el.selectionEnd === l.after) {
      e.preventDefault();
      el.setSelectionRange(l.start, l.start + l.out.length);
      type(l.word);
      const back = l.start + l.word.length + l.blen;
      el.setSelectionRange(back, back);
    } else if (!l.el && el.isContentEditable) {
      const sel = getSelection();
      if (!sel.isCollapsed || sel.focusNode !== l.node || sel.focusOffset !== l.offset) { last = null; return; }
      e.preventDefault();
      for (let i = 0; i < l.blen; i++) sel.modify("move", "backward", "character");
      for (let i = 0; i < [...l.out].length; i++) sel.modify("extend", "backward", "character");
      type(l.word);
      for (let i = 0; i < l.blen; i++) sel.modify("move", "forward", "character");
    } else { last = null; return; }
    ignored.add(l.word.toLowerCase().replace(/[ʻʼ'’‘`]/g, "'"));
    last = null;
  }, true);
})();
