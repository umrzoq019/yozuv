// The yozuv converter, shared by the home page and the app (/app/). Everything runs in the browser.
// Type once in any script and read it in all three at the same time.
import { convert, detectScript } from "/yozuv/index.js";
import { t, onLang, applyI18n } from "/i18n.js";
import { setupFiles, save, keepWords } from "/files.js";
import { zipSync, strToU8 } from "/vendor/fflate.js";

const store = {
  get: (k) => { try { return localStorage.getItem(k); } catch { return null; } },
  set: (k, v) => { try { localStorage.setItem(k, v); } catch {} },
};

const SCRIPTS = ["new", "latin", "cyrillic"];
const SUFFIX = { new: "yangi", latin: "lotin", cyrillic: "kirill" };
const REPO = "https://github.com/umrzoq019/yozuv";
const MAX_LINK = 6000;   // characters of text a share link may carry
const IS_NEW_LETTER = /[ÖĞŞÇöğşç]/;

const card = (to) => `
  <article class="yz-card" data-to="${to}">
    <header>
      <h3 data-i="name_${to}"></h3>
      <span class="yz-same" data-i="same_source" hidden></span>
      <span class="yz-card-tools">
        <button type="button" class="yz-icon" data-act="copy" data-i-title="copy">
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6.5A2.5 2.5 0 0 0 13.5 4h-7A2.5 2.5 0 0 0 4 6.5v7A2.5 2.5 0 0 0 6.5 16H8"/></svg>
          <span class="yz-icon-label" data-i="copy"></span>
        </button>
        <details class="yz-menu">
          <summary class="yz-icon" data-i-title="download">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11m0 0-4.5-4.5M12 15l4.5-4.5M5 19.5h14"/></svg>
            <span class="sr" data-i="download"></span>
          </summary>
          <div class="yz-menu-list">
            <button type="button" data-act="dl" data-fmt="txt">.txt</button>
            <button type="button" data-act="dl" data-fmt="docx">Word .docx</button>
            <button type="button" data-act="dl" data-fmt="pdf">PDF</button>
          </div>
        </details>
      </span>
    </header>
    <div class="yz-out" tabindex="0" aria-live="polite"></div>
  </article>`;

const scriptTabs = SCRIPTS.map((to) => `<button type="button" role="tab" data-pick="${to}" data-i="name_${to}"></button>`).join("");
// The four letters that are not on the keyboard, each next to what it replaces
const KEYS = [["ö", "oʻ"], ["ğ", "gʻ"], ["ş", "sh"], ["ç", "ch"]];

const HTML = `
<nav class="yz-views" role="tablist">
  <button type="button" role="tab" data-view="text" data-i="tab_text"></button>
  <button type="button" role="tab" data-view="file" data-i="tab_file"></button>
</nav>
<div class="yz-view" data-panel="text">
  <div class="yz-desk">
    <div class="yz-in">
      <div class="yz-bar">
        <label for="yz-src" class="yz-in-label" data-i="in_label"></label>
        <span class="yz-detect" aria-live="polite"></span>
      </div>
      <textarea id="yz-src" class="yz-src" spellcheck="false" data-i-ph="placeholder"></textarea>
      <div class="yz-foot">
        <button type="button" class="yz-btn" data-act="paste" data-i="paste"></button>
        <button type="button" class="yz-btn yz-quiet" data-act="clear" data-i="clear"></button>
        <details class="yz-menu yz-settings">
          <summary class="yz-btn yz-quiet" data-i="more"></summary>
          <div class="yz-menu-list yz-menu-wide">
            <button type="button" data-act="share" data-i="share"></button>
            <button type="button" data-act="history" data-i="history"></button>
            <label class="yz-keep"><span data-i="keep_label"></span>
              <textarea class="yz-keepbox" rows="3" spellcheck="false" data-i-ph="keep_ph"></textarea>
            </label>
            <label class="yz-ap"><span data-i="apostrophe"></span>
              <select class="yz-apsel"><option value="unicode" data-i="ap_unicode"></option><option value="word" data-i="ap_word"></option><option value="plain" data-i="ap_plain"></option></select>
            </label>
          </div>
        </details>
        <span class="yz-count"></span>
      </div>
    </div>
    <div class="yz-outs">
      <div class="yz-bar"><div class="yz-seg" role="tablist">${scriptTabs}</div></div>
      ${SCRIPTS.map(card).join("")}
    </div>
  </div>
  <div class="yz-keys">${KEYS.map(([k, was]) => `<button type="button" data-key="${k}" title="${k}"><b>${k}</b><span>${was}</span></button>`).join("")}</div>
</div>
<div class="yz-view" data-panel="file" hidden>
  <div class="yz-seg" role="tablist">${scriptTabs}</div>
  <div class="yz-drop">
    <p class="yz-drop-title" data-i="drop_title"></p>
    <button type="button" class="yz-btn yz-primary" data-act="file" data-i="file_choose"></button>
    <p class="yz-hint" data-i="file_hint"></p>
  </div>
</div>
<section class="yz-preview" hidden aria-live="polite">
  <h3></h3>
  <ol></ol>
  <p class="yz-hint"></p>
  <span class="yz-btns">
    <button type="button" class="yz-btn yz-primary" data-preview="ok" data-i="preview_download"></button>
    <button type="button" class="yz-btn yz-quiet" data-preview="" data-i="preview_cancel"></button>
  </span>
</section>
<section class="yz-attn" hidden>
  <h3 data-i="attention"></h3>
  <ul></ul>
  <a class="yz-report" target="_blank" rel="noopener" data-i="report"></a>
</section>
<section class="yz-history" hidden>
  <h3 data-i="history"></h3>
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
  if (style === "plain") return text.replace(/[ʻʼ‘’\u201b]/g, "'");
  if (style === "word") return text.replace(/ʻ/g, "‘").replace(/ʼ/g, "’");
  return text;
}

// Words worth a look: the library's issues, plus Latin words left as written because they are
// foreign words, names or links (ChatGPT, Chrome). k is the word's index among the whitespace-split tokens.
function attention(src, outNew, issues) {
  const a = src.split(/(\s+)/), b = outNew.split(/(\s+)/);
  const starts = []; let pos = 0;
  for (const tok of a) { starts.push(pos); pos += tok.length; }
  const tokenAt = (off) => { let lo = 0, hi = starts.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (starts[m] <= off) lo = m; else hi = m - 1; } return lo; };
  const items = new Map();
  for (const is of issues) {
    const k = tokenAt(is.start);
    if (k % 2 === 0 && !items.has(k)) items.set(k, { k, kind: is.kind, start: is.start, end: is.end, suggestion: is.suggestion, word: a[k] });
  }
  if (a.length === b.length) {
    for (let k = 0; k < a.length; k += 2) {
      if (!items.has(k) && a[k] === b[k] && /[A-Za-z]/.test(a[k]) && /sh|ch|[oOgG][ʻ'‘’`]/i.test(a[k])) items.set(k, { k, kind: "kept", word: a[k] });
    }
  }
  return [...items.values()].sort((x, y) => x.k - y.k);
}

export function mountConverter(root, { compact = false } = {}) {
  root.classList.add("yz");
  if (compact) root.classList.add("yz-compact");
  root.innerHTML = HTML;
  const $ = (s) => root.querySelector(s);
  const src = $(".yz-src"), detectEl = $(".yz-detect"), attnEl = $(".yz-attn"), historyEl = $(".yz-history");
  const statusEl = $(".yz-status"), apsel = $(".yz-apsel"), views = $(".yz-views");
  const cards = Object.fromEntries(SCRIPTS.map((to) => [to, root.querySelector(`.yz-card[data-to="${to}"]`)]));

  const results = {};        // to -> { text, issues }
  let marks = [];            // words worth a look
  let ms = 0;
  let target = SCRIPTS.includes(store.get("yz-to")) ? store.get("yz-to") : "new";   // the script asked for
  apsel.value = store.get("apostrophe") || "unicode";

  function status(msg, time = 4000) {
    statusEl.textContent = msg; statusEl.classList.add("on");
    clearTimeout(status.t); status.t = setTimeout(() => statusEl.classList.remove("on"), time);
  }
  const output = (to) => apostrophes(results[to]?.text ?? "", apsel.value);

  // Words worth a look get a dotted underline; in the new alphabet the new letters are gold
  function renderCard(to) {
    const el = cards[to].querySelector(".yz-out");
    el.replaceChildren();
    if (!src.value) { el.dataset.empty = t("out_empty"); return; }
    delete el.dataset.empty;
    const tokens = output(to).split(/(\s+)/);
    const aligned = tokens.length === src.value.split(/(\s+)/).length;
    const marked = new Map(aligned ? marks.map((m) => [m.k, m]) : []);
    const frag = document.createDocumentFragment();
    let buf = "";
    const flush = () => { if (buf) { frag.append(document.createTextNode(buf)); buf = ""; } };
    const write = (s, into) => {
      if (to !== "new") { into.append(document.createTextNode(s)); return; }
      let plain = "";
      for (const ch of s) {
        if (!IS_NEW_LETTER.test(ch)) { plain += ch; continue; }
        if (plain) { into.append(document.createTextNode(plain)); plain = ""; }
        const g = document.createElement("span"); g.className = "yz-gold"; g.textContent = ch; into.append(g);
      }
      if (plain) into.append(document.createTextNode(plain));
    };
    tokens.forEach((tok, k) => {
      const m = marked.get(k);
      if (!m && (to !== "new" || !IS_NEW_LETTER.test(tok))) { buf += tok; return; }
      flush();
      if (m) {
        const u = document.createElement("span");
        u.className = `yz-u yz-u-${m.kind === "kept" ? "kept" : "check"}`;
        u.title = t(m.kind); u.dataset.k = k;
        write(tok, u); frag.append(u);
      } else write(tok, frag);
    });
    flush();
    el.append(frag);
  }

  function renderAttention() {
    const ul = attnEl.querySelector("ul");
    ul.replaceChildren();
    attnEl.hidden = !marks.length;
    for (const m of marks.slice(0, 40)) {
      const li = document.createElement("li");
      li.dataset.k = m.k;
      const w = document.createElement("b"); w.textContent = m.word.replace(/^[^\p{L}\p{N}]+|[^\p{L}\p{N}ʻʼ'’]+$/gu, "");
      const why = document.createElement("span"); why.textContent = t(m.kind);
      li.append(w, why);
      if (m.suggestion === "ö") {
        // "radio'" written with a plain apostrophe: make it oʻ in the source, so all three results follow
        const b = document.createElement("button"); b.type = "button"; b.className = "yz-btn yz-small";
        b.textContent = `${t("fix_src")}: ${src.value[m.start]}ʻ`;
        b.addEventListener("click", () => { src.setRangeText(src.value[m.start] + "ʻ", m.start, m.end, "preserve"); run(); });
        li.append(b);
      }
      li.addEventListener("mouseenter", () => root.querySelectorAll(`.yz-u[data-k="${m.k}"]`).forEach((x) => x.classList.add("hot")));
      li.addEventListener("mouseleave", () => root.querySelectorAll(`.yz-u[data-k="${m.k}"]`).forEach((x) => x.classList.remove("hot")));
      ul.append(li);
    }
    const words = marks.slice(0, 10).map((m) => m.word).join(", ");
    const body = `Matn / text:\n${src.value.slice(0, 1500)}\n\nyozuv:\n${output("new").slice(0, 1500)}\n\nShubhali / suspicious: ${words}\n\nKutilgan / expected:\n`;
    attnEl.querySelector(".yz-report").href = `${REPO}/issues/new?title=${encodeURIComponent("Xato: " + (words || "…"))}&body=${encodeURIComponent(body)}`;
  }

  function detected() {
    let s = src.value.trim() ? detectScript(src.value) : "unknown";
    if (s === "mixed") {
      // Latin words that conversion leaves as they are (iPhone, ChatGPT, links) say nothing about the script
      const a = src.value.split(/(\s+)/), b = (results.new?.text ?? "").split(/(\s+)/);
      const rest = a.filter((tok, k) => k % 2 === 0 && /\p{L}/u.test(tok) && !(/^[\x00-\x7F]+$/.test(tok) && b[k] === tok)).join(" ");
      const again = rest ? detectScript(rest) : "unknown";
      if (again !== "unknown") s = again;
    }
    return s;
  }

  // Show one result. Text already in the chosen script shows another one instead.
  function renderTarget() {
    const source = src.value ? detected() : "";
    const shown = source === target ? (target === "new" ? "latin" : "new") : target;
    for (const to of SCRIPTS) cards[to].classList.toggle("active", to === shown);
    root.querySelectorAll("[data-pick]").forEach((b) => {
      const view = b.closest("[data-panel]").dataset.panel;
      b.setAttribute("aria-selected", String(b.dataset.pick === (view === "text" ? shown : target)));
    });
  }

  function showView(id) {
    root.querySelectorAll("[data-panel]").forEach((p) => { p.hidden = p.dataset.panel !== id; });
    views.querySelectorAll("[data-view]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.view === id)));
  }

  /** Another tab next to Text and File (the desktop app adds its own). */
  function addView(id, label, panel) {
    const tab = Object.assign(document.createElement("button"), { type: "button" });
    tab.setAttribute("role", "tab"); tab.dataset.view = id; tab.dataset.i = label; tab.textContent = t(label);
    views.append(tab);
    panel.className = "yz-view"; panel.dataset.panel = id; panel.hidden = true;
    $(".yz-preview").before(panel);
  }

  function renderDetect() {
    const s = detected();
    detectEl.textContent = { cyrillic: t("detect_cyrillic"), latin: t("detect_latin"), new: t("detect_new"), mixed: t("detect_mixed") }[s] ?? "";
    detectEl.dataset.script = s;
    for (const to of SCRIPTS) {
      cards[to].classList.toggle("is-source", to === s);
      cards[to].querySelector(".yz-same").hidden = to !== s;
    }
  }

  function renderCount() {
    const sv = src.value;
    const words = (sv.match(/[\p{L}\p{N}ʻʼ'’-]+/gu) || []).length;
    $(".yz-count").textContent = sv ? `${t("counts", [...sv].length.toLocaleString(), words.toLocaleString())} · ${t("took", ms < 1 ? ms.toFixed(1) : Math.round(ms))}` : "";
  }

  function run() {
    const t0 = performance.now();
    for (const to of SCRIPTS) results[to] = convert(src.value, to, keepWords());
    ms = performance.now() - t0;
    marks = attention(src.value, results.new.text, results.new.issues);
    renderDetect();
    SCRIPTS.forEach(renderCard);
    renderTarget();
    renderAttention(); renderCount();
    scheduleHistory();
  }

  // History: the last 15 texts, on this device only
  const HKEY = "yozuv-history";
  const readHistory = () => { try { return JSON.parse(store.get(HKEY) || "[]"); } catch { return []; } };
  function scheduleHistory() {
    clearTimeout(scheduleHistory.t);
    if (!src.value.trim()) return;
    scheduleHistory.t = setTimeout(() => {
      const h = readHistory().filter((x) => x.s !== src.value);
      h.unshift({ s: src.value.slice(0, 20000), at: Date.now() });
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
      b.innerHTML = "<small></small><span></span>";
      b.querySelector("small").textContent = new Date(x.at).toLocaleString(document.documentElement.lang, { dateStyle: "short", timeStyle: "short" });
      b.querySelector("span").textContent = x.s.slice(0, 140);
      b.addEventListener("click", () => { src.value = x.s; run(); src.focus(); });
      li.append(b); ul.append(li);
    }
  }

  async function copyText(text) {
    try { await navigator.clipboard.writeText(text); return true; }
    catch {
      const ta = document.createElement("textarea");
      ta.value = text; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.append(ta); ta.select();
      const ok = document.execCommand("copy"); ta.remove(); return ok;
    }
  }

  async function download(to, fmt) {
    const text = output(to);
    if (!text) return;
    const base = `yozuv-${SUFFIX[to]}`;
    const put = async (blob, name) => {
      try { const path = await save(blob, name); if (path) status(t("saved_to", path), 6000); }
      catch (e) { console.error(e); status(t("file_failed", name), 6000); }
    };
    if (fmt === "txt") await put(new Blob(["\ufeff" + text], { type: "text/plain;charset=utf-8" }), `${base}.txt`);
    else if (fmt === "docx") await put(new Blob([docxFromText(text)], { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" }), `${base}.docx`);
    else {
      // The browser's print dialog saves a PDF ("Save as PDF") with real, selectable text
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
    copyText(`${location.origin}/app/#t=${b64urlEncode(src.value)}`).then(() => status(t("share_copied"), 5000));
  }

  // The new letters are shown in gold
  function gold(into, s) {
    for (const part of s.split(/([ÖöĞğŞşÇç])/u)) {
      if (!part) continue;
      if (!IS_NEW_LETTER.test(part)) { into.append(part); continue; }
      into.append(Object.assign(document.createElement("span"), { className: "yz-gold", textContent: part }));
    }
    return into;
  }

  // A converted Office file is shown here; resolves true to download it
  let closePreview = () => {};
  function showPreview(r) {
    closePreview(false);
    const box = $(".yz-preview");
    box.querySelector("h3").textContent = t("preview_title", r.name);
    box.querySelector("ol").replaceChildren(...r.preview.slice(0, 30).map((line) => gold(document.createElement("li"), line.slice(0, 300))));
    const note = !r.preview.length ? t("preview_empty") : r.preview.length > 30 ? t("preview_more", r.preview.length - 30) : "";
    box.querySelector(".yz-hint").textContent = note;
    box.hidden = false;
    box.scrollIntoView({ block: "nearest", behavior: "smooth" });
    return new Promise((resolve) => {
      closePreview = (ok) => { box.hidden = true; closePreview = () => {}; resolve(ok); };
      box.onclick = (e) => { const b = e.target.closest("[data-preview]"); if (b) closePreview(!!b.dataset.preview); };
    });
  }

  async function paste() {
    try {
      const text = await navigator.clipboard.readText();
      if (text) { src.value = text; run(); }
    } catch { status(t("paste_fail"), 5000); }
    src.focus();
  }

  // Events
  src.addEventListener("input", run);
  apsel.addEventListener("change", () => { store.set("apostrophe", apsel.value); SCRIPTS.forEach(renderCard); });
  root.addEventListener("click", async (e) => {
    const pick = e.target.closest("[data-pick]");
    if (pick) {
      target = pick.dataset.pick; store.set("yz-to", target); renderTarget();
      // picking the script the text is already in still shows it
      if (src.value) for (const to of SCRIPTS) cards[to].classList.toggle("active", to === target);
      root.querySelectorAll("[data-pick]").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.pick === target)));
      return;
    }
    const tab = e.target.closest("[data-view]");
    if (tab) return showView(tab.dataset.view);
    const key = e.target.closest("[data-key]");
    if (key) {
      const caps = /\p{Lu}$/u.test(src.value.slice(0, src.selectionStart).slice(-1));
      src.setRangeText(caps ? key.dataset.key.toUpperCase() : key.dataset.key, src.selectionStart, src.selectionEnd, "end");
      src.focus(); run(); return;
    }
    const btn = e.target.closest("[data-act]");
    const u = e.target.closest(".yz-u[data-k]");
    if (u) {
      const li = attnEl.querySelector(`li[data-k="${u.dataset.k}"]`);
      li?.scrollIntoView({ block: "nearest", behavior: "smooth" });
      li?.classList.add("hot"); setTimeout(() => li?.classList.remove("hot"), 1200);
    }
    if (!btn) return;
    const act = btn.dataset.act;
    const to = btn.closest(".yz-card")?.dataset.to;
    const menu = btn.closest("details");
    if (menu) menu.open = false;
    if (act === "clear") { src.value = ""; run(); src.focus(); }
    else if (act === "paste") paste();
    else if (act === "copy") { if (output(to)) status((await copyText(output(to))) ? `${t("copied")}: ${t("name_" + to)}` : t("copy")); }
    else if (act === "dl") download(to, btn.dataset.fmt);
    else if (act === "share") shareLink();
    else if (act === "history") {
      historyEl.hidden = !historyEl.hidden;
      if (!historyEl.hidden) { renderHistory(); historyEl.scrollIntoView({ block: "nearest", behavior: "smooth" }); }
    } else if (act === "history-clear") { store.set(HKEY, "[]"); renderHistory(); }
  });
  document.addEventListener("click", (e) => {     // close open menus when clicking elsewhere
    root.querySelectorAll("details.yz-menu[open]").forEach((d) => { if (!d.contains(e.target)) d.open = false; });
  });
  root.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {        // copy the first result that is not the source
      e.preventDefault();
      const to = SCRIPTS.find((x) => cards[x].classList.contains("active")) || "new";
      cards[to].querySelector('[data-act="copy"]').click();
    }
  });
  setupFiles({ button: root.querySelector('[data-act="file"]'), drop: root, target: async () => target, preview: showPreview,
               notify: (m) => status(m, 6000), onText: (text) => { src.value = text; showView("text"); run(); } });

  onLang(() => { applyI18n(root); run(); if (!historyEl.hidden) renderHistory(); });
  applyI18n(root);

  // Start: text from a share link (#t=…) or the system share sheet (?text=)
  const hash = new URLSearchParams(location.hash.slice(1));
  const q = new URLSearchParams(location.search);
  if (hash.get("t")) {
    try { src.value = b64urlDecode(hash.get("t")); } catch {}
    history.replaceState(null, "", location.pathname + location.search);
  } else {
    const shared = [q.get("text"), q.get("title"), q.get("url")].filter(Boolean).join("\n");
    if (shared) src.value = shared;
  }
  const keepBox = $(".yz-keepbox");
  keepBox.value = store.get("yz-keep") || "";
  keepBox.addEventListener("input", () => { store.set("yz-keep", keepBox.value); run(); });
  showView("text");
  run();
  return { src, run, addView, status };
}
