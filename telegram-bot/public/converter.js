// The yozuv converter, shared by the home page and the app (/app/). Everything runs in the browser.
import { convert, detectScript } from "/yozuv/index.js";
import { t, onLang, applyI18n } from "/i18n.js";
import { setupFiles, save } from "/files.js";
import { zipSync, strToU8 } from "/vendor/fflate.js";

const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch {} },
};

const TARGETS = [
  { to: "new", big: "Özbek", sub: "sub_new" },
  { to: "latin", big: "Oʻzbek", sub: "sub_latin" },
  { to: "cyrillic", big: "Ўзбек", sub: "sub_cyrillic" },
];
const KEYS = {
  new: ["Ö", "ö", "Ğ", "ğ", "Ş", "ş", "Ç", "ç", "ʼ"],
  latin: ["Oʻ", "oʻ", "Gʻ", "gʻ", "ʼ"],
  cyrillic: ["Ў", "ў", "Қ", "қ", "Ғ", "ғ", "Ҳ", "ҳ", "ъ"],
};
const SUFFIX = { new: "yangi", latin: "lotin", cyrillic: "kirill" };
const REPO = "https://github.com/umrzoq019/yozuv";
const MAX_LINK = 6000;   // characters of text a share link may carry

const HTML = `
<div class="yz-bar">
  <fieldset class="yz-targets"><legend class="sr" data-i="to_label"></legend></fieldset>
  <span class="yz-detect" aria-live="polite"></span>
</div>
<div class="yz-io">
  <div class="yz-pane">
    <label class="sr" for="yz-src" data-i="placeholder"></label>
    <textarea id="yz-src" class="yz-src" spellcheck="false" data-i-ph="placeholder"></textarea>
    <div class="yz-keys" role="toolbar"></div>
    <div class="yz-tools">
      <button type="button" class="yz-btn" data-act="file"><span data-i="file"></span></button>
      <button type="button" class="yz-btn yz-quiet" data-act="clear" data-i="clear"></button>
      <span class="yz-count yz-count-src"></span>
    </div>
    <p class="yz-hint" data-i="file_hint"></p>
  </div>
  <div class="yz-pane">
    <div class="yz-view" role="tablist">
      <button type="button" role="tab" aria-selected="true" data-view="text" data-i="view_text"></button>
      <button type="button" role="tab" aria-selected="false" data-view="sentences" data-i="view_sentences"></button>
    </div>
    <div class="yz-out" tabindex="0" aria-live="polite"></div>
    <div class="yz-tools">
      <button type="button" class="yz-btn yz-primary" data-act="copy" data-i="copy"></button>
      <span class="yz-split">
        <select class="yz-format" aria-label="format"><option value="txt">.txt</option><option value="docx">Word .docx</option><option value="pdf">PDF</option></select>
        <button type="button" class="yz-btn" data-act="download" data-i="download"></button>
      </span>
      <button type="button" class="yz-btn yz-quiet" data-act="share" data-i="share"></button>
      <button type="button" class="yz-btn yz-quiet" data-act="history" aria-expanded="false" data-i="history"></button>
    </div>
    <div class="yz-tools yz-meta">
      <label class="yz-ap"><span data-i="apostrophe"></span>
        <select class="yz-apsel"><option value="unicode" data-i="ap_unicode"></option><option value="word" data-i="ap_word"></option><option value="plain" data-i="ap_plain"></option></select>
      </label>
      <span class="yz-count yz-count-out"></span>
    </div>
    <p class="yz-hint yz-keyhint" data-i="copy_hint"></p>
  </div>
</div>
<section class="yz-review" hidden>
  <h3><span data-i="review"></span> <span class="yz-badge"></span></h3>
  <p class="yz-hint" data-i="review_note"></p>
  <ul></ul>
  <a class="yz-report" target="_blank" rel="noopener" data-i="report"></a>
</section>
<section class="yz-history" hidden>
  <ul></ul>
  <button type="button" class="yz-btn yz-quiet" data-act="history-clear" data-i="history_clear"></button>
</section>
<div class="yz-status" role="status"></div>`;

function b64urlEncode(s) {
  const bytes = new TextEncoder().encode(s);
  let bin = ""; bytes.forEach((b) => (bin += String.fromCharCode(b)));
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}
function b64urlDecode(s) {
  const bin = atob(s.replace(/-/g, "+").replace(/_/g, "/"));
  return new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0)));
}
const xmlEscape = (s) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");

/** A minimal Word document, one paragraph per line. */
function docxFromText(text) {
  const paras = text.split("\n").map((l) => `<w:p><w:r><w:t xml:space="preserve">${xmlEscape(l)}</w:t></w:r></w:p>`).join("");
  return zipSync({
    "[Content_Types].xml": strToU8('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'),
    "_rels/.rels": strToU8('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'),
    "word/document.xml": strToU8(`<?xml version="1.0" encoding="UTF-8" standalone="yes"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>${paras}</w:body></w:document>`),
  });
}

/** Apply the chosen apostrophe style to output text. */
function apostrophes(text, style) {
  if (style === "plain") return text.replace(/[ʻʼ‘’]/g, "'");
  if (style === "word") return text.replace(/ʻ/g, "‘").replace(/ʼ/g, "’");
  return text;
}

// Words worth a look: the library's issues, plus Latin words left as written because they are
// foreign words, names or links (iPhone, Chrome, https://…).
function reviewTokens(src, out, issues, to) {
  const a = src.split(/(\s+)/), b = out.split(/(\s+)/);
  if (a.length !== b.length) return { tokens: b, marks: new Map() };
  const marks = new Map();
  const starts = []; let pos = 0;
  for (const tok of a) { starts.push(pos); pos += tok.length; }
  const tokenAt = (off) => { let lo = 0, hi = starts.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (starts[m] <= off) lo = m; else hi = m - 1; } return lo; };
  for (const is of issues) {
    const k = tokenAt(is.start);
    if (k % 2 === 0) marks.set(k, { kind: is.kind, suggestion: is.suggestion, src: src.slice(is.start, is.end), word: a[k] });
  }
  const oldLatin = /sh|ch|[oOgG][ʻ'‘’`]/i;
  for (let k = 0; k < a.length; k += 2) {
    if (marks.has(k) || a[k] !== b[k] || !/[A-Za-z]/.test(a[k])) continue;
    const kept = (to === "new" && oldLatin.test(a[k])) || (to === "cyrillic" && /[A-Za-z]{2}/.test(a[k]));
    if (kept) marks.set(k, { kind: "kept", src: a[k] });
  }
  return { tokens: b, marks };
}

export function mountConverter(root, { compact = false, onReady } = {}) {
  root.classList.add("yz");
  if (compact) root.classList.add("yz-compact");
  root.innerHTML = HTML;
  const $ = (s) => root.querySelector(s);
  const src = $(".yz-src"), out = $(".yz-out"), detectEl = $(".yz-detect"), keysEl = $(".yz-keys");
  const review = $(".yz-review"), historyEl = $(".yz-history"), statusEl = $(".yz-status");
  const apsel = $(".yz-apsel"), fmt = $(".yz-format");

  let to = store.get("to") || "new";
  let view = "text";
  let result = { text: "", issues: [] };
  let overrides = new Map();          // token index -> fixed word, for the current input
  let lastMs = 0;

  const targets = $(".yz-targets");
  for (const x of TARGETS) {
    const lab = document.createElement("label");
    lab.innerHTML = `<input type="radio" name="yz-to-${Math.random().toString(36).slice(2)}" value="${x.to}"><b>${x.big}</b><small data-i="${x.sub}"></small>`;
    targets.append(lab);
  }
  const radios = [...targets.querySelectorAll("input")];
  radios.forEach((r) => { r.checked = r.value === to; r.name = "yz-to"; });

  apsel.value = store.get("apostrophe") || "unicode";

  function status(msg, ms = 4000) {
    statusEl.textContent = msg; statusEl.classList.add("on");
    clearTimeout(status.t); status.t = setTimeout(() => statusEl.classList.remove("on"), ms);
  }

  const finalText = () => {
    const { tokens } = current;
    const joined = overrides.size ? tokens.map((tok, k) => overrides.get(k) ?? tok).join("") : result.text;
    return apostrophes(joined, apsel.value);
  };

  let current = { tokens: [], marks: new Map() };

  function renderOut() {
    out.replaceChildren();
    if (!src.value) { out.dataset.empty = t("out_empty"); return; }
    delete out.dataset.empty;
    if (view === "sentences") {
      const parts = src.value.match(/[^.!?…\n]+[.!?…]*[\s]*|\n+/g) || [];
      const ol = document.createElement("ol"); ol.className = "yz-sent";
      for (const p of parts) {
        if (!p.trim()) continue;
        const li = document.createElement("li");
        const s1 = document.createElement("span"); s1.className = "yz-s-src"; s1.textContent = p.trim();
        const s2 = document.createElement("span"); s2.className = "yz-s-out"; s2.textContent = apostrophes(convert(p.trim(), to).text, apsel.value);
        li.append(s1, s2); ol.append(li);
      }
      out.append(ol);
      return;
    }
    const { tokens, marks } = current;
    let buf = "";
    const flush = () => { if (buf) { out.append(document.createTextNode(buf)); buf = ""; } };
    tokens.forEach((tok, k) => {
      const word = apostrophes(overrides.get(k) ?? tok, apsel.value);
      const m = marks.get(k);
      if (!m || overrides.has(k)) { buf += word; return; }
      flush();
      const mark = document.createElement("mark");
      mark.className = `yz-m yz-m-${m.kind === "kept" ? "kept" : "check"}`;
      mark.textContent = word;
      mark.title = t(m.kind);
      mark.dataset.k = k;
      out.append(mark);
    });
    flush();
  }

  function renderReview() {
    const { marks } = current;
    const ul = review.querySelector("ul");
    ul.replaceChildren();
    const items = [...marks.entries()].filter(([k]) => !overrides.has(k)).slice(0, 50);
    review.hidden = !items.length;
    review.querySelector(".yz-badge").textContent = items.length;
    for (const [k, m] of items) {
      const li = document.createElement("li");
      const trim = (x) => x.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}ʻʼ'’]+$/gu, "");
      const w = document.createElement("code"); w.textContent = trim(m.word || m.src || current.tokens[k]);
      const arrow = document.createTextNode(" → ");
      const o = document.createElement("code"); o.textContent = trim(apostrophes(current.tokens[k], apsel.value));
      const why = document.createElement("span"); why.className = "yz-why"; why.textContent = t(m.kind);
      li.append(w, arrow, o, why);
      if (m.suggestion) {
        const fixed = current.tokens[k].replace(m.src || "", m.suggestion);
        const b = document.createElement("button"); b.type = "button"; b.className = "yz-btn yz-small";
        b.textContent = `${t("fix")}: ${fixed}`;
        b.addEventListener("click", () => { overrides.set(k, fixed); renderOut(); renderReview(); });
        li.append(b);
      }
      li.addEventListener("mouseenter", () => out.querySelector(`mark[data-k="${k}"]`)?.classList.add("hot"));
      li.addEventListener("mouseleave", () => out.querySelector(`mark[data-k="${k}"]`)?.classList.remove("hot"));
      ul.append(li);
    }
    const words = items.map(([k, m]) => m.word || m.src || current.tokens[k]).slice(0, 10).join(", ");
    const body = `Matn / text:\n${src.value.slice(0, 1500)}\n\nyozuv (${to}):\n${finalText().slice(0, 1500)}\n\nShubhali / suspicious: ${words}\n\nKutilgan / expected:\n`;
    review.querySelector(".yz-report").href = `${REPO}/issues/new?title=${encodeURIComponent("Xato: " + (words || "…"))}&body=${encodeURIComponent(body)}`;
  }

  function renderDetect() {
    let s = src.value.trim() ? detectScript(src.value) : "unknown";
    if (s === "mixed") {
      // Latin words that conversion leaves as they are (iPhone, ChatGPT, links) say nothing about the script
      const outTok = current.tokens;
      const rest = src.value.split(/(\s+)/).filter((tok, k) => k % 2 === 0 && /\p{L}/u.test(tok)
        && !(/^[\x00-\x7F]+$/.test(tok) && outTok[k] === tok)).join(" ");
      s = rest ? detectScript(rest) : s;
      if (s === "unknown") s = "mixed";
    }
    detectEl.textContent = { cyrillic: t("detect_cyrillic"), latin: t("detect_latin"), new: t("detect_new"), mixed: t("detect_mixed") }[s] ?? "";
    detectEl.dataset.script = s;
    // keys for the script being typed; the target script's keys when nothing is typed yet
    const set = KEYS[s === "unknown" || s === "mixed" ? (to === "cyrillic" ? "cyrillic" : to) : s];
    keysEl.replaceChildren(...set.map((ch) => {
      const b = document.createElement("button"); b.type = "button"; b.textContent = ch; b.tabIndex = -1;
      b.addEventListener("mousedown", (e) => e.preventDefault());       // keep the caret in the text box
      b.addEventListener("click", () => { src.focus(); src.setRangeText(ch, src.selectionStart, src.selectionEnd, "end"); src.dispatchEvent(new Event("input")); });
      return b;
    }));
    keysEl.setAttribute("aria-label", t("keys"));
  }

  function renderCounts() {
    const words = (s) => (s.match(/[\p{L}\p{N}ʻʼ'’-]+/gu) || []).length;
    const sv = src.value, ov = finalText();
    $(".yz-count-src").textContent = sv ? t("counts", [...sv].length.toLocaleString(), words(sv).toLocaleString()) : "";
    $(".yz-count-out").textContent = sv ? `${t("counts", [...ov].length.toLocaleString(), words(ov).toLocaleString())} · ${t("took", lastMs < 1 ? lastMs.toFixed(1) : Math.round(lastMs))}` : "";
  }

  function run(keepOverrides = false) {
    const t0 = performance.now();
    result = convert(src.value, to);
    lastMs = performance.now() - t0;
    if (!keepOverrides) overrides = new Map();
    current = reviewTokens(src.value, result.text, result.issues, to);
    renderOut(); renderReview(); renderDetect(); renderCounts();
    store.set("to", to);
    scheduleHistory();
  }

  // History: the last 15 conversions, on this device only
  const HKEY = "yozuv-history";
  const readHistory = () => { try { return JSON.parse(store.get(HKEY) || "[]"); } catch { return []; } };
  function scheduleHistory() {
    clearTimeout(scheduleHistory.t);
    const text = src.value.trim();
    if (!text) return;
    scheduleHistory.t = setTimeout(() => {
      const h = readHistory().filter((x) => x.s !== src.value);
      h.unshift({ s: src.value.slice(0, 20000), to, at: Date.now() });
      store.set(HKEY, JSON.stringify(h.slice(0, 15)));
      if (!historyEl.hidden) renderHistory();
    }, 2500);
  }
  function renderHistory() {
    const ul = historyEl.querySelector("ul");
    const h = readHistory();
    ul.replaceChildren();
    if (!h.length) { const li = document.createElement("li"); li.className = "yz-hint"; li.textContent = t("history_empty"); ul.append(li); return; }
    for (const x of h) {
      const li = document.createElement("li");
      const b = document.createElement("button"); b.type = "button"; b.className = "yz-hitem";
      const when = new Date(x.at).toLocaleString(document.documentElement.lang, { dateStyle: "short", timeStyle: "short" });
      b.innerHTML = `<small></small><span></span>`;
      b.querySelector("small").textContent = `${when} · ${TARGETS.find((y) => y.to === x.to)?.big ?? ""}`;
      b.querySelector("span").textContent = x.s.slice(0, 140);
      b.addEventListener("click", () => { src.value = x.s; setTarget(x.to); run(); src.focus(); });
      li.append(b); ul.append(li);
    }
  }

  function setTarget(v) { to = v; radios.forEach((r) => (r.checked = r.value === v)); }

  async function copyText(text) {
    try { await navigator.clipboard.writeText(text); return true; }
    catch {
      const ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.append(ta); ta.select();
      const ok = document.execCommand("copy"); ta.remove(); return ok;
    }
  }

  function download() {
    const text = finalText();
    if (!text) return;
    const base = `yozuv-${SUFFIX[to]}`;
    if (fmt.value === "txt") save(new Blob(["\ufeff" + text], { type: "text/plain;charset=utf-8" }), `${base}.txt`);
    else if (fmt.value === "docx") save(new Blob([docxFromText(text)], { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" }), `${base}.docx`);
    else {
      // The browser's own print dialog saves PDF ("Save as PDF"), with real, selectable text
      const w = window.open("", "_blank");
      if (!w) return;
      w.document.write(`<!doctype html><meta charset="utf-8"><title>${xmlEscape(t("print_title"))}</title>
        <style>body{font:12pt/1.6 Georgia,"Times New Roman",serif;margin:2cm;white-space:pre-wrap;color:#000}</style>${xmlEscape(text)}`);
      w.document.close(); w.focus(); setTimeout(() => w.print(), 200);
    }
  }

  function shareLink() {
    if (!src.value) return;
    if (src.value.length > MAX_LINK) return status(t("share_long"));
    const url = `${location.origin}/app/#to=${to}&t=${b64urlEncode(src.value)}`;
    copyText(url).then(() => status(t("share_copied"), 5000));
  }

  // Events
  src.addEventListener("input", () => run());
  radios.forEach((r) => r.addEventListener("change", () => { to = r.value; run(); }));
  apsel.addEventListener("change", () => { store.set("apostrophe", apsel.value); renderOut(); renderReview(); renderCounts(); });
  root.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", () => {
    view = b.dataset.view;
    root.querySelectorAll("[data-view]").forEach((x) => x.setAttribute("aria-selected", String(x === b)));
    renderOut();
  }));
  root.addEventListener("click", async (e) => {
    const act = e.target.closest("[data-act]")?.dataset.act;
    if (act === "clear") { src.value = ""; run(); src.focus(); }
    else if (act === "copy") { if (finalText()) status((await copyText(finalText())) ? t("copied") : t("copy")); }
    else if (act === "download") download();
    else if (act === "share") shareLink();
    else if (act === "history") {
      historyEl.hidden = !historyEl.hidden;
      e.target.closest("button").setAttribute("aria-expanded", String(!historyEl.hidden));
      if (!historyEl.hidden) renderHistory();
    } else if (act === "history-clear") { store.set(HKEY, "[]"); renderHistory(); }
  });
  out.addEventListener("click", (e) => {
    const m = e.target.closest("mark[data-k]");
    if (!m) return;
    review.hidden = false;
    const li = review.querySelectorAll("li")[[...current.marks.keys()].filter((k) => !overrides.has(k)).indexOf(+m.dataset.k)];
    li?.scrollIntoView({ block: "nearest", behavior: "smooth" });
    li?.classList.add("hot"); setTimeout(() => li?.classList.remove("hot"), 1200);
  });
  root.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") { e.preventDefault(); root.querySelector('[data-act="copy"]').click(); }
  });
  setupFiles({ button: root.querySelector('[data-act="file"]'), drop: src, target: () => to, notify: (m) => status(m, 6000),
               onText: (text) => { src.value = text; run(); } });

  onLang(() => { applyI18n(root); run(true); if (!historyEl.hidden) renderHistory(); });
  applyI18n(root);

  // Start: text from a share link (#to=…&t=…) or the system share sheet (?text=)
  const hash = new URLSearchParams(location.hash.slice(1));
  const q = new URLSearchParams(location.search);
  if (hash.get("t")) {
    try { src.value = b64urlDecode(hash.get("t")); } catch {}
    if (["new", "latin", "cyrillic"].includes(hash.get("to"))) setTarget(hash.get("to"));
    history.replaceState(null, "", location.pathname + location.search);
  } else {
    const shared = [q.get("text"), q.get("title"), q.get("url")].filter(Boolean).join("\n");
    if (shared) src.value = shared;
  }
  run();
  onReady?.({ src, setText: (s) => { src.value = s; run(); } });
  return { src, run };
}
