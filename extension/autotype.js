// As-you-type mode: when a word is finished in a text field, a word in the old Latin spelling
// (shahar, o'qituvchi, choy) becomes the new alphabet (şahar, öqituvçi, çoy); a word that is certainly Uzbek does not wait for the
// space. Backspace right after a correction brings the typed word back, and it stays while typing goes
// on. It is corrected again after a typo fix or elsewhere, but not if a new letter is deleted and the
// old spelling typed again. Cyrillic is never touched.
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
  // Beginnings that only Uzbek words have: these are corrected without waiting for a space
  const SURE = "shahar shaharlik boshqa boshla yaxshi yoshlar ishla ishchi ishonch tushun tushlik mashina achchiq ochiq kichik kecha kechir kechqurun uchun uchrash qancha nechta necha shuning shunday shunaqa shoshil chiroyli choyxona toshkent qishloq yaxshilik boshqacha o'zbek o'qituvchi o'quvchi o'qish o'tgan o'rta o'ylay o'rgan so'ng so'z yo'q yo'l qo'sh do'st to'g'ri to'liq bo'ladi bo'lgan bo'lsa ko'p ko'r ko'cha g'alaba g'isht tog'lar yomg'ir chiqdi chiqar chiqib chiqish chiqad qishki qishda yaxshiroq yashash yashay yoshi yoshda boshqar boshlan boshlad boshlay ishlat ishlab ishlay ishxona ishtirok shifokor shifoxona shirinlik shoshma shoshilinch shunchaki shuningdek shuncha shular shunga shundan qachon qanchalik nechanchi kechagi kechasi kechik kechqurungi uchrashuv uchinchi uchtasi ochildi ochib ochish achinar chiroq chaqir chaqaloq choynak chorshanba chegara cheklov chindan chidam ichida ichidagi ichimlik tushunar tushundim tushunch tushirish yaqinlashish mashhur mashg'ulot shanba shaxsiy shaxsan shijoat shikoyat shubha sharoit sharofat shukur pishiq pishir qoshiq qarshi qarshilik yoshlik bahsh baxsh keyingi teshik tashqari tashlab tashkil tashrif tashakkur boshqaruv boshliq boshlang'ich eshik eshit ishonarli kichkina uzoqlash o'zim o'zing o'zi o'ziga o'zbekcha o'zbekiston o'qidim o'qiyman o'quv o'ynash o'ylab o'yladim o'rin o'rtoq o'rgat o'tkaz o'tirib o'lcha o'sha o'shanda bo'yicha bo'lib bo'ldi bo'lish bo'yi ko'rdim ko'rib ko'rish ko'rsat ko'pchilik ko'nglim ko'chir so'ra so'radi so'roq qo'ng'iroq qo'llab qo'rq qo'shimcha qo'shni to'lov to'plam to'xta to'kil yo'qot yo'llanma do'kon do'stim g'oya g'ayrat g'azab og'ir og'riq sog'lom sog'liq sog'inch tug'ilgan yig'ilish".split(" ");

  // Per field, by where a word starts: what was corrected, and what the person wants left as typed
  const memories = new WeakMap();
  const memory = (at) => memories.get(at) || memories.set(at, { done: new Map(), kept: new Map(), refused: [], length: 0 }).get(at);
  const plain = (w) => w.toLowerCase().replace(/[ʻʼ'’‘`\u00b4\u02b9\u2032\u201b]/g, "'");

  function erasedTo(m, end) {
    for (const [start, word] of m.kept) if (start + word.length > end) m.kept.delete(start);
    for (const [start, c] of m.done) {
      let old = 0;                                        // where the same letter is in the typed word
      [...c.out].forEach((ch, i) => {
        const fresh = /[öğşç]/i.test(ch);
        old += fresh ? 2 : 1;
        if (fresh && start + i >= end) m.refused.push({ start, len: old, typed: c.typed });
      });
      c.out = c.out.slice(0, Math.max(0, end - start));
      if (!c.out) m.done.delete(start);
    }
  }

  function keeps(m, start, word) {
    const w = plain(word), kept = m.kept.get(start);
    if (kept && w.startsWith(kept)) { m.kept.set(start, w); return true; }
    return m.refused.some((r) => r.start === start && w.length >= r.len && (w.startsWith(r.typed) || r.typed.startsWith(w)));
  }
  let last = null;               // the last correction, for Backspace
  let busy = false;              // true while yozuv itself edits, so its own input events are ignored
  const type = (text) => { busy = true; try { document.execCommand("insertText", false, text); } finally { busy = false; } };

  const skipField = (el) => {
    if (el.isContentEditable) return !!el.closest(".monaco-editor, .cm-editor, .CodeMirror, pre, code, [data-yozuv-off]");
    if (el.tagName === "TEXTAREA") return !!el.closest("[data-yozuv-off]");
    return !(el.tagName === "INPUT" && ["text", "search", ""].includes((el.getAttribute("type") || "").toLowerCase()));
  };

  async function correction(word, before, m, start) {
    const bare = word.replace(BARE_TRIM, "");
    if (!bare || !OLD.test(bare) || /[\u0400-\u04FF@/\\_]/.test(word)) return null;
    if (/\d/.test(bare) && !ORDINAL.test(bare)) return null;
    if (keeps(m, start, word)) return null;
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
    const m = memory(el);
    const out = await correction(word, el.value.slice(0, start), m, start);
    if (!out || el.value.slice(start, end) !== word) return;      // the text changed meanwhile
    const now = el.selectionStart, delta = out.length - word.length;
    el.setSelectionRange(start, end);
    type(out);
    m.done.set(start, { out, typed: plain(word) });
    const back = now >= end ? now + delta : now;
    el.setSelectionRange(back, back);
    const tail = el.value.slice(start + out.length, back);        // nothing, or the space typed meanwhile
    last = !tail || BOUNDARY.test(tail) ? { el, start, out, word, after: back, blen: tail.length } : null;
  }

  async function fixEditable(blen) {
    let sel = getSelection();
    if (!sel.isCollapsed || sel.focusNode?.nodeType !== Node.TEXT_NODE) return;
    const node = sel.focusNode, caret = sel.focusOffset;
    const end = caret - blen, start = wordBefore(node.data, end);
    const word = node.data.slice(start, end);
    if (isProtected(node.data, start, end)) return;
    const m = memory(node);
    const out = await correction(word, node.data.slice(0, start), m, start);
    if (!out || !node.isConnected || node.data.slice(start, end) !== word) return;
    sel = getSelection();
    if (!sel.isCollapsed || sel.focusNode !== node || sel.focusOffset < end) return;   // the caret moved elsewhere
    const ahead = [...node.data.slice(end, sel.focusOffset)].length;
    const r = document.createRange();
    r.setStart(node, start); r.setEnd(node, end);
    sel.removeAllRanges(); sel.addRange(r);
    type(out);
    m.done.set(start, { out, typed: plain(word) });
    for (let i = 0; i < ahead; i++) sel.modify("move", "forward", "character");
    const tail = sel.focusNode.data.slice(start + out.length, sel.focusOffset);
    last = !tail || BOUNDARY.test(tail) ? { el: null, start, node: sel.focusNode, out, word, blen: tail.length, offset: sel.focusOffset } : null;
  }

  // "shahar." then "uz", or "shahar" then "@": an address, not a word, so the typed form returns
  function addressTyped(el, data) {
    const l = last;
    if (!l || !data || !(l.el || l.node) || (l.el ? l.el !== el : !el.isContentEditable)) return false;
    const node = l.el ? null : getSelection().focusNode;
    if (node !== (l.el ? null : l.node)) return false;
    const text = l.el ? el.value : node.data, caret = l.el ? el.selectionStart : getSelection().focusOffset;
    const tail = text.slice(l.start + l.out.length, caret);
    if (!/^(?:[@_\\/]|\.[\p{L}\p{N}])$/u.test(tail)) return false;
    last = null;
    queueMicrotask(() => setTimeout(() => {               // the browser refuses edits from inside an input event
      const value = l.el ? el.value : node.data;
      if (value.slice(l.start, l.start + l.out.length) !== l.out) return;
      const sel = getSelection();
      const now = l.el ? el.selectionStart : sel.focusOffset, back = now + l.word.length - l.out.length;
      if (l.el) el.setSelectionRange(l.start, l.start + l.out.length);
      else sel.setBaseAndExtent(node, l.start, node, l.start + l.out.length);
      type(l.word);
      if (l.el) el.setSelectionRange(back, back); else sel.collapse(sel.focusNode, back);
    }));
    return true;
  }

  document.addEventListener("input", (e) => {
    const el = e.target;
    if (busy || !enabled() || e.isComposing || skipField(el)) return;
    let blen = 0;
    if (e.inputType === "insertText" && e.data && BOUNDARY.test(e.data)) blen = e.data.length;
    else if (e.inputType === "insertLineBreak" && !el.isContentEditable) blen = 1;
    const sel = el.isContentEditable ? getSelection() : null;
    const at = sel ? sel.focusNode : el;
    if (!at) return;
    const text = sel ? at.textContent : el.value;
    const caret = sel ? sel.focusOffset : el.selectionStart;
    const m = memory(at);
    if (e.inputType.startsWith("delete")) erasedTo(m, caret);
    // emptied by the page (a message was sent): a new text
    else if (m.length && text.length <= (e.data || "").length) memories.delete(at);
    memory(at).length = text.length;
    if (e.inputType === "insertText" && addressTyped(el, e.data)) return;
    // the space after a word corrected without waiting: Backspace still brings it back
    if (blen && last && !last.blen && (last.el ? last.el === at && caret === last.after + blen : last.node === at && caret === last.offset + blen)) {
      last.blen = blen;
      if (last.el) last.after = caret; else last.offset = caret;
    }
    if (!blen) {
      last = null;
      if (e.inputType !== "insertText") return;
      const word = text.slice(wordBefore(text, caret), caret);
      if (!SURE.some((stem) => ignoreKey(word).startsWith(stem))) return;
    }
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
    const m = memory(l.el || l.node);
    m.done.delete(l.start);
    m.kept.set(l.start, plain(l.word));
    last = null;
  }, true);
})();
