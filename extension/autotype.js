// As-you-type mode: when a word is finished in a text field, a word in the old Latin spelling
// (shahar, o'qituvchi, choy) becomes the new alphabet (şahar, öqituvçi, çoy). Backspace right after a
// correction brings the typed word back, this once; after the second time the word is left alone for
// good. Cyrillic is never touched.
(async () => {
  if (window.__yozuvAutotype) return;
  window.__yozuvAutotype = true;

  // The library lives in the extension's background; a finished word goes there and comes back converted
  const convertWord = (word, before) => chrome.runtime.sendMessage({ type: "word", word, before }).catch(() => word);
  let cfg = await chrome.storage.local.get({ autotype: false, off: [] });
  chrome.storage.onChanged.addListener((changes) => {
    for (const [k, v] of Object.entries(changes)) cfg[k] = v.newValue;
  });
  const enabled = () => cfg.autotype && !(cfg.off || []).includes(location.hostname);

  const BOUNDARY = /^[\s.,!?;:)\]}"»…\u201d\u2014\u2013]$/u;
  const WORD = /[\p{L}\p{M}\p{N}ʻʼ'’‘`\u00b4\u02b9\u2032\u201b-]/u;
  const OLD = /sh|ch|[oOgG][ʻʼ'’‘`\u00b4\u02b9\u2032\u201b]/i;
  const ORDINAL = /^\d+-(?:chi|chisi|chidan|chiga|chida|chinchi|o[ʻʼ'’‘`\u00b4\u02b9\u2032\u201b]rin)$/i;
  const BARE_TRIM = /^[-\u2018'`\u00b4\u02b9\u2032\u201b«“"]+|[-\u2019'`\u00b4\u02b9\u2032\u201b»”"]+$/g;
  const ignoreKey = (w) => w.replace(BARE_TRIM, "").toLowerCase().replace(/[ʻʼ'’‘`\u00b4\u02b9\u2032\u201b]/g, "'");
  const TLD = "(?:com|org|net|uz|ru|io|dev|app|me|ai|edu|gov|info|biz|co|uk|de|kz|kg|tj|tm|az|tr|tv|gg|cc|ly|xyz|tech|site|online)";
  const PROTECT = new RegExp(
    `(?:https?:\\/\\/|www\\.)\\S+|[\\w.+-]+@[\\w-]+\\.[\\w.-]+|(?<!\\w)@\\w+|\`[^\`]*\`` +
    `|(?<![A-Za-z0-9._/-])(?:[A-Za-z0-9-]+\\.)+(?:[a-z]{2,24}\\/[^\\s<>")\\]]*|${TLD}(?![A-Za-z0-9_-]))` +
    `|(?<![A-Za-z0-9_])[A-Za-z0-9_-]+(?:\\.[A-Za-z0-9_-]+)*\\.(?:sh|bash|zsh|fish|csh|patch|chm|cshtml|shtml)(?![A-Za-z0-9_-])`,
    "gu"
  );
  const isProtected = (text, start, end) => {
    for (const m of text.matchAll(PROTECT)) {
      const ps = m.index, pe = ps + m[0].length;
      if ((ps <= start && start < pe) || (ps < end && end <= pe)) return true;
    }
    return false;
  };
  const never = new Set();       // words taken back twice
  const undos = new Map();
  let held = null;               // the word just taken back: keep it this once
  let last = null;               // the last correction, for Backspace
  let busy = false;              // true while yozuv itself edits, so its own input events are ignored
  const type = (text) => { busy = true; try { document.execCommand("insertText", false, text); } finally { busy = false; } };

  const skipField = (el) => {
    if (el.isContentEditable) return !!el.closest(".monaco-editor, .cm-editor, .CodeMirror, pre, code, [data-yozuv-off]");
    if (el.tagName === "TEXTAREA") return !!el.closest("[data-yozuv-off]");
    return !(el.tagName === "INPUT" && ["text", "search", ""].includes((el.getAttribute("type") || "").toLowerCase()));
  };

  async function correction(word, before) {
    const bare = word.replace(BARE_TRIM, "");
    const key = ignoreKey(bare);
    if (key && key === held) return null;
    held = null;                  // any other word ends the grace for the one taken back
    if (!bare || !OLD.test(bare) || /[\u0400-\u04FF@/\\_]/.test(word)) return null;
    if (/\d/.test(bare) && !ORDINAL.test(bare)) return null;
    if (never.has(key)) return null;
    const out = await convertWord(word, before.slice(-60));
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
    const word = el.value.slice(start, end);
    if (isProtected(el.value, start, end)) return;
    const out = await correction(word, el.value.slice(0, start));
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
    const word = node.data.slice(start, end);
    if (isProtected(node.data, start, end)) return;
    const out = await correction(word, node.data.slice(0, start));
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

  // Backspace right after a correction: the typed word comes back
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
    held = ignoreKey(l.word);
    undos.set(held, (undos.get(held) || 0) + 1);
    if (undos.get(held) > 1) never.add(held);
    last = null;
  }, true);
})();
