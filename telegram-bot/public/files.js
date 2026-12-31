// Convert files in the browser: Word (.docx), PowerPoint (.pptx), Excel (.xlsx) and OpenDocument (.odt, .odp) keeping
// formatting, PDF (its text, lines joined back into paragraphs), and text
// files (.txt, .srt, .vtt, .md, .csv, .tsv). No size or count limit, nothing is uploaded.
import { convertRuns, convert } from "/yozuv/index.js";
import { unzipSync, zipSync, strFromU8, strToU8 } from "/vendor/fflate.js";
import { t } from "/i18n.js";

const W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const XML = "http://www.w3.org/XML/1998/namespace";
const TEXT = /\.(txt|srt|vtt|md|csv|tsv)$/i;
// Body, headers, footers, footnotes, endnotes and comments
const WORD_PARTS = /^word\/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$/;
// Slides, speaker notes, layouts, masters and SmartArt (not charts: they copy an embedded sheet)
const SLIDE_PARTS = /^ppt\/((slides|notesSlides|slideLayouts|slideMasters|notesMasters|handoutMasters)\/[^/]+|diagrams\/(data|drawing)\d*)\.xml$/;
const A = "http://schemas.openxmlformats.org/drawingml/2006/main";
const SUFFIX = { new: "yangi", latin: "lotin", cyrillic: "kirill" };
export const ACCEPT = ".docx,.pptx,.xlsx,.odt,.odp,.pdf,.txt,.srt,.vtt,.md,.csv,.tsv,image/*";
const IMAGE = /\.(png|jpe?g|webp|bmp|gif|tiff?)$/i;
export const isImage = (file) => file.type.startsWith("image/") || IMAGE.test(file.name);

/** Text in a photo or screenshot (Uzbek Latin and Cyrillic), read by /api/ocr; not stored. */
export async function imageText(file) {
  const url = !window.__TAURI__ && location.protocol.startsWith("http") ? "/api/ocr" : "https://yozuv-bot.vercel.app/api/ocr";   // the desktop app
  const r = await fetch(url, { method: "POST", body: file, headers: { "content-type": "application/octet-stream" } });
  if (!r.ok) throw new Error("ocr");
  return (await r.json()).text || "";
}

function ownParagraph(node) {
  let n = node.parentNode;
  while (n && !(n.namespaceURI === W && n.localName === "p")) n = n.parentNode;
  return n;
}

/** Convert the text of one Word XML part; each paragraph's runs convert as one text. */
export function convertWordXml(xml, to) {
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  if (doc.getElementsByTagName("parsererror").length) throw new Error("bad_docx");
  let changed = 0;
  for (const p of doc.getElementsByTagNameNS(W, "p")) {
    // text boxes hold paragraphs inside paragraphs: each w:t belongs to its nearest one
    const els = [...p.getElementsByTagNameNS(W, "*")]
      .filter((el) => ["t", "tab", "br", "cr"].includes(el.localName) && ownParagraph(el) === p);
    const ts = els.filter((el) => el.localName === "t");
    if (!ts.length) continue;
    // a tab or line break separates words, so it goes in as a space and is left as it was
    const all = convertRuns(els.map((el) => (el.localName === "t" ? el.textContent : " ")), to, keepWords());
    const before = ts.map((el) => el.textContent);
    const after = all.filter((_, i) => els[i].localName === "t");
    let any = false;
    after.forEach((s, i) => {
      if (s === before[i]) return;
      any = true;
      ts[i].textContent = s;
      if (/^\s|\s$/u.test(s)) ts[i].setAttributeNS(XML, "xml:space", "preserve");
    });
    if (any) changed++;
  }
  const decl = xml.match(/^<\?xml[^>]*\?>/)?.[0];
  let out = new XMLSerializer().serializeToString(doc);
  if (decl && !out.startsWith("<?xml")) out = decl + "\r\n" + out;
  return { xml: out, changed };
}

function decodeText(bytes) {
  if ((bytes[0] === 0xff && bytes[1] === 0xfe) || (bytes[0] === 0xfe && bytes[1] === 0xff)) {   // UTF-16, e.g. Notepad "Unicode"
    return { text: new TextDecoder(bytes[0] === 0xff ? "utf-16le" : "utf-16be").decode(bytes), bom: true };
  }
  if (bytes[0] === 0xef && bytes[1] === 0xbb && bytes[2] === 0xbf) return { text: new TextDecoder().decode(bytes.subarray(3)), bom: true };
  try { return { text: new TextDecoder("utf-8", { fatal: true }).decode(bytes), bom: false }; }
  catch { return { text: new TextDecoder("windows-1251").decode(bytes), bom: true }; }   // old Cyrillic files; saved as UTF-8
}

let pdfjs;
const LIST_ITEM = /^\s*(?:[•●▪‣*–—-]|\d{1,3}[.)])\s/u;
const PARTICLE = /^(?:da|ku|chi|chu|yu|u|a|ya)(?![\p{L}ʻʼ'’])/u;   // written with a hyphen: keldi-ku

/** A PDF stores printed lines: join the ones that belong to one paragraph. */
export function joinLines(lines) {
  const right = Math.max(0, ...lines.map((l) => l.right));
  let text = "";
  lines.forEach((line, i) => {
    if (!i) { text = line.text; return; }
    const prev = lines[i - 1], gap = prev.y - line.y;
    // the line above ran to the margin, this one follows closely in the same size and starts nothing new
    const same = gap > 0 && gap <= 1.7 * line.size && Math.abs(line.size - prev.size) <= 1 &&
      prev.right >= 0.82 * right && !LIST_ITEM.test(line.text);
    if (!same) text += "\n" + line.text;
    else if (/\p{L}-$/u.test(text) && /^\p{Ll}/u.test(line.text)) text = (PARTICLE.test(line.text) ? text : text.slice(0, -1)) + line.text;
    else text += " " + line.text;
  });
  return text;
}

/** The text of a PDF, page by page (scanned pages have none). */
export async function pdfText(bytes) {
  if (!pdfjs) {
    pdfjs = await import("/vendor/pdfjs/pdf.min.mjs");
    pdfjs.GlobalWorkerOptions.workerSrc = "/vendor/pdfjs/pdf.worker.min.mjs";
  }
  const doc = await pdfjs.getDocument({ data: bytes }).promise;
  const pages = [];
  for (let i = 1; i <= doc.numPages; i++) {
    const content = await (await doc.getPage(i)).getTextContent();
    const lines = [];
    let line = null;
    for (const item of content.items) {
      if (item.str.trim()) {
        line ??= { text: "", y: item.transform[5], right: 0, size: 0 };
        line.right = Math.max(line.right, item.transform[4] + item.width);
        line.size = Math.max(line.size, item.height);
      }
      if (line) line.text += item.str;
      if (item.hasEOL && line) { lines.push({ ...line, text: line.text.trim() }); line = null; }
    }
    if (line) lines.push({ ...line, text: line.text.trim() });
    pages.push(joinLines(lines));
  }
  return { text: pages.join("\n\n").trim(), pages: doc.numPages };
}

const outName = (name, to, ext) => {
  const dot = name.lastIndexOf(".");
  const base = dot > 0 ? name.slice(0, dot) : name;
  return `${base}-${SUFFIX[to]}${ext ?? (dot > 0 ? name.slice(dot) : "")}`;
};

/** Convert the text of one PowerPoint XML part, paragraph by paragraph. */
export function convertSlideXml(xml, to) {
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  if (doc.getElementsByTagName("parsererror").length) throw new Error("bad_pptx");
  let changed = 0;
  for (const p of doc.getElementsByTagNameNS(A, "p")) {
    const els = [...p.getElementsByTagNameNS(A, "*")].filter((el) => el.localName === "t" || el.localName === "br");
    const before = els.map((el) => (el.localName === "t" ? el.textContent : "\n"));
    const after = convertRuns(before, to, keepWords());
    let any = false;
    after.forEach((s, i) => {
      if (els[i].localName !== "t" || s === before[i]) return;
      els[i].textContent = s;
      any = true;
    });
    if (any) changed++;
  }
  const decl = xml.match(/^<\?xml[^>]*\?>/)?.[0];
  let out = new XMLSerializer().serializeToString(doc);
  if (decl && !out.startsWith("<?xml")) out = decl + "\r\n" + out;
  return { xml: out, changed };
}

const ODF_TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0";
const isOdfBlock = (el) => el.namespaceURI === ODF_TEXT && (el.localName === "p" || el.localName === "h");

/** A paragraph's own text nodes in order; a space, tab or line break element stands as null. */
function odfPieces(el, out = []) {
  for (const node of el.childNodes) {
    if (node.nodeType === 3) out.push(node);
    else if (node.nodeType !== 1 || isOdfBlock(node)) continue;      // a nested paragraph converts on its own
    else if (node.namespaceURI === ODF_TEXT && ["s", "tab", "line-break"].includes(node.localName)) out.push(null);
    else odfPieces(node, out);
  }
  return out;
}

const odfBlocks = (doc) => [...doc.getElementsByTagNameNS(ODF_TEXT, "*")].filter(isOdfBlock);

/** Convert the text of an OpenDocument XML part (content.xml, styles.xml), paragraph by paragraph. */
export function convertOdfXml(xml, to) {
  const doc = parseXml(xml, "bad_odf");
  let changed = 0;
  for (const block of odfBlocks(doc)) {
    const pieces = odfPieces(block);
    const before = pieces.map((n) => n?.nodeValue ?? " ");
    const after = convertRuns(before, to, keepWords());
    let any = false;
    after.forEach((s, i) => { if (pieces[i] && s !== before[i]) { pieces[i].nodeValue = s; any = true; } });
    if (any) changed++;
  }
  return { xml: writeXml(xml, doc), changed };
}

const S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main";
const FORMULA_TAGS = new Set(["f", "formula", "formula1", "formula2", "definedName", "calculatedColumnFormula", "totalsRowFormula"]);

const parseXml = (xml, error) => {
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  if (doc.getElementsByTagName("parsererror").length) throw new Error(error);
  return doc;
};
const writeXml = (xml, doc) => {
  const decl = xml.match(/^<\?xml[^>]*\?>/)?.[0];
  const out = new XMLSerializer().serializeToString(doc);
  return decl && !out.startsWith("<?xml") ? decl + "\r\n" + out : out;
};
const child = (el, name) => [...el.children].find((c) => c.localName === name);
const stringNodes = (si) => [...si.getElementsByTagNameNS(S, "t")].filter((x) => x.parentNode.localName !== "rPh");
const column = (letters) => [...letters].reduce((n, ch) => n * 26 + ch.charCodeAt(0) - 64, 0);

function convertString(si, to) {
  const nodes = stringNodes(si), before = nodes.map((n) => n.textContent);
  const after = convertRuns(before, to, keepWords());
  let any = false;
  after.forEach((s, i) => {
    if (s === before[i]) return;
    nodes[i].textContent = s; any = true;
    if (/^\s|\s$/u.test(s)) nodes[i].setAttributeNS(XML, "xml:space", "preserve");
  });
  return any;
}

/**
 * Convert the text cells of an unzipped workbook in place (the same rules as yozuv/xlsx.py): formulas,
 * numbers, dates and styles stay; so does text a formula or drop-down list quotes, and a table header
 * that a formula names. Sheet names are kept. Returns the number of cells changed.
 */
export function convertWorkbook(files, to) {
  if (!files["xl/workbook.xml"]) throw new Error("bad_xlsx");
  const docs = new Map();
  for (const path of Object.keys(files)) {
    if (!/^xl\/.*\.(xml|rels)$/.test(path)) continue;
    const xml = strFromU8(files[path]);
    if (xml.trim()) docs.set(path, { xml, doc: parseXml(xml, "bad_xlsx") });
  }
  const formulas = [];
  for (const { doc } of docs.values()) {
    for (const el of doc.getElementsByTagName("*")) if (FORMULA_TAGS.has(el.localName) && el.textContent) formulas.push(el.textContent);
  }
  const literals = new Set();
  for (const formula of formulas) {
    for (const [, match] of formula.matchAll(/"((?:[^"]|"")*)"/g)) {
      const value = match.replaceAll('""', '"');
      for (const part of [value, value.replace(/^[=<>]+/, ""), ...value.split(",")]) literals.add(part.trim().toLowerCase());
    }
  }
  literals.delete("");
  const refs = formulas.join("\n").toLowerCase().replaceAll("'", "");

  // {"column,row": [table part, column element, new name or null to keep]} for one sheet's table headers
  function headers(sheet) {
    const found = new Map();
    const rels = docs.get(sheet.replace(/([^/]+)$/, "_rels/$1.rels"));
    for (const rel of rels?.doc.documentElement.children ?? []) {
      if (!rel.getAttribute("Type")?.endsWith("/table")) continue;
      const target = rel.getAttribute("Target");
      const path = new URL(target, `https://x/${sheet}`).pathname.slice(1);
      const table = docs.get(path)?.doc.documentElement;
      const first = table?.getAttribute("ref")?.match(/^([A-Z]+)(\d+)/);
      if (!first || table.getAttribute("headerRowCount") === "0") continue;
      const columns = [...table.getElementsByTagNameNS(S, "tableColumn")];
      const taken = new Set(columns.map((c) => c.getAttribute("name").toLowerCase()));
      columns.forEach((c, i) => {
        const old = c.getAttribute("name"), plain = old.toLowerCase().replaceAll("'", "");
        let next = convert(old, to, keepWords()).text;
        if (next === old || refs.includes(`[${plain}]`) || refs.includes(`@${plain}`) ||
            (next.toLowerCase() !== old.toLowerCase() && taken.has(next.toLowerCase()))) next = null;
        else taken.add(next.toLowerCase());
        found.set(`${column(first[1]) + i},${+first[2]}`, [path, c, next]);
      });
    }
    return found;
  }

  const shared = docs.get("xl/sharedStrings.xml")?.doc.documentElement;
  const items = shared ? [...shared.children].filter((c) => c.localName === "si") : [];
  const dirty = new Set(), wanted = new Map(), kept = new Set();
  let changed = 0;
  for (const [path, { doc }] of docs) {
    if (!/^xl\/worksheets\/[^/]+\.xml$/.test(path)) continue;
    const head = headers(path);
    for (const cell of doc.getElementsByTagNameNS(S, "c")) {
      const kind = cell.getAttribute("t");
      if (child(cell, "f") || (kind !== "s" && kind !== "inlineStr")) continue;
      const index = kind === "s" ? Number(child(cell, "v")?.textContent) : null;
      const string = kind === "s" ? items[index] : child(cell, "is");
      if (!string) { if (kind === "s") throw new Error("bad_xlsx"); continue; }
      const ref = cell.getAttribute("r")?.match(/^([A-Z]+)(\d+)/);
      const header = ref && head.get(`${column(ref[1])},${+ref[2]}`);
      const text = stringNodes(string).map((n) => n.textContent).join("");
      if (header ? header[2] === null || text !== header[1].getAttribute("name") : literals.has(text.trim().toLowerCase())) {
        kept.add(index); continue;
      }
      if (header) { header[1].setAttribute("name", header[2]); dirty.add(header[0]); }
      if (kind === "s") wanted.set(index, [...(wanted.get(index) ?? []), [path, cell]]);
      else if (convertString(string, to)) { dirty.add(path); changed++; }
    }
  }
  for (const [index, cells] of wanted) {
    const string = items[index].cloneNode(true);
    if (!convertString(string, to)) continue;
    if (kept.has(index)) {                       // also used by a cell that must not change
      shared.appendChild(string);
      for (const [path, cell] of cells) { child(cell, "v").textContent = String(items.length); dirty.add(path); }
      items.push(string);
      if (shared.hasAttribute("uniqueCount")) shared.setAttribute("uniqueCount", String(items.length));
    } else { shared.replaceChild(string, items[index]); items[index] = string; }
    dirty.add("xl/sharedStrings.xml");
    changed += cells.length;
  }
  for (const path of dirty) files[path] = strToU8(writeXml(docs.get(path).xml, docs.get(path).doc));
  return changed;
}

/** The first lines of text in a converted Office file, to look over before downloading. */
function previewLines(files, parts, ns, block) {
  const lines = [];
  const order = Object.keys(files).filter((p) => parts.test(p)).sort((a, b) => a.localeCompare(b, "en", { numeric: true }));
  for (const path of order) {
    for (const el of parseXml(strFromU8(files[path]), "unsupported").getElementsByTagNameNS(ns, block)) {
      const line = [...el.getElementsByTagNameNS(ns, "t")].filter((x) => x.parentNode.localName !== "rPh")
        .map((x) => x.textContent).join("").trim();
      if (line) lines.push(line);
    }
  }
  return lines;
}

/** Convert a File. Returns { bytes, name, changed, type }; changed counts paragraphs or lines. */
export async function convertFile(file, to) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  if (/\.docx$/i.test(file.name)) {
    let files;
    try { files = unzipSync(bytes); } catch { throw new Error("bad_docx"); }
    if (!files["word/document.xml"]) throw new Error("bad_docx");
    let changed = 0;
    for (const path of Object.keys(files)) {
      if (!WORD_PARTS.test(path)) continue;
      const r = convertWordXml(strFromU8(files[path]), to);
      if (r.changed) { files[path] = strToU8(r.xml); changed += r.changed; }
    }
    return { bytes: zipSync(files, { level: 6 }), name: outName(file.name, to), changed,
             preview: previewLines(files, /^word\/document\.xml$/, W, "p"),
             type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" };
  }
  if (/\.pptx$/i.test(file.name)) {
    let files;
    try { files = unzipSync(bytes); } catch { throw new Error("bad_pptx"); }
    if (!files["ppt/presentation.xml"]) throw new Error("bad_pptx");
    let changed = 0;
    for (const path of Object.keys(files)) {
      if (!SLIDE_PARTS.test(path)) continue;
      const r = convertSlideXml(strFromU8(files[path]), to);
      if (r.changed) { files[path] = strToU8(r.xml); changed += r.changed; }
    }
    return { bytes: zipSync(files, { level: 6 }), name: outName(file.name, to), changed,
             preview: previewLines(files, /^ppt\/slides\/[^/]+\.xml$/, A, "p"),
             type: "application/vnd.openxmlformats-officedocument.presentationml.presentation" };
  }
  if (/\.xlsx$/i.test(file.name)) {
    let files;
    try { files = unzipSync(bytes); } catch { throw new Error("bad_xlsx"); }
    const changed = convertWorkbook(files, to);
    const strings = files["xl/sharedStrings.xml"] ? previewLines(files, /^xl\/sharedStrings\.xml$/, S, "si") : [];
    return { bytes: zipSync(files, { level: 6 }), name: outName(file.name, to), changed,
             preview: [...strings, ...previewLines(files, /^xl\/worksheets\/[^/]+\.xml$/, S, "is")],
             type: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet" };
  }
  if (/\.od[tp]$/i.test(file.name)) {
    let files;
    try { files = unzipSync(bytes); } catch { throw new Error("bad_odf"); }
    if (!files["content.xml"]) throw new Error("bad_odf");
    let changed = 0;
    for (const path of ["content.xml", "styles.xml"]) {          // styles.xml holds headers and footers
      if (!files[path]) continue;
      const r = convertOdfXml(strFromU8(files[path]), to);
      if (r.changed) { files[path] = strToU8(r.xml); changed += r.changed; }
    }
    const preview = odfBlocks(parseXml(strFromU8(files["content.xml"]), "bad_odf"))
      .map((b) => odfPieces(b).map((n) => n?.nodeValue ?? " ").join("").trim()).filter(Boolean);
    if (files.mimetype) files.mimetype = [files.mimetype, { level: 0 }];        // first and unpacked, as the format asks
    return { bytes: zipSync(files, { level: 6 }), name: outName(file.name, to), changed, preview,
             type: `application/vnd.oasis.opendocument.${/t$/i.test(file.name) ? "text" : "presentation"}` };
  }
  if (/\.pdf$/i.test(file.name) || file.type === "application/pdf") {
    const { text } = await pdfText(bytes);
    const out = convert(text, to, keepWords()).text;
    return { bytes: strToU8("\ufeff" + out), name: outName(file.name, to, ".txt"), changed: lineChanges(text, out), type: "text/plain;charset=utf-8" };
  }
  if (isImage(file)) {
    const text = await imageText(file);
    const out = convert(text, to, keepWords()).text;
    return { bytes: strToU8("\ufeff" + out), name: outName(file.name, to, ".txt"), changed: lineChanges(text, out), type: "text/plain;charset=utf-8" };
  }
  if (TEXT.test(file.name) || file.type.startsWith("text/")) {
    const { text, bom } = decodeText(bytes);
    const out = convert(text, to, keepWords()).text;
    return { bytes: strToU8((bom ? "\ufeff" : "") + out), name: outName(file.name, to), changed: lineChanges(text, out), type: "text/plain;charset=utf-8" };
  }
  throw new Error("unsupported");
}

function lineChanges(a, b) {
  const x = a.split("\n"), y = b.split("\n");
  return x.filter((line, i) => line !== y[i]).length;
}

/** The words the person asked never to change (converter settings). */
export function keepWords() {
  try { return (localStorage.getItem("yz-keep") || "").split(/[\s,;]+/).filter(Boolean); } catch { return []; }
}

/** Download a file. In the desktop app (its web view saves no downloads) Rust writes it to the
 *  Downloads folder and the saved path is returned. */
export async function save(blob, name) {
  const tauri = window.__TAURI__;
  if (tauri) {
    return tauri.core.invoke("save_file", new Uint8Array(await blob.arrayBuffer()), { headers: { name: encodeURIComponent(name) } });
  }
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}

const errorText = (e, name) => (e.message === "bad_docx" ? t("file_bad_docx") : e.message === "bad_pptx" ? t("file_bad_pptx") : e.message === "bad_xlsx" ? t("file_bad_xlsx") : e.message === "bad_odf" ? t("file_bad_odf") : e.message === "unsupported" ? t("file_unsupported") : t("file_failed", name));

/**
 * Wire a button (opens the file picker) and a drop area to file conversion.
 * One PDF goes into the text box (onText); other files are converted to the script that target()
 * resolves to (it may ask), one file as itself, several as one .zip.
 */
export function setupFiles({ button, drop, target, notify, onText, preview }) {
  const input = Object.assign(document.createElement("input"), { type: "file", accept: ACCEPT, multiple: true, hidden: true });
  document.body.append(input);
  async function handle(list) {
    if (!list.length) return;
    if (list.length === 1 && isImage(list[0]) && onText) {
      notify(t("img_reading"));
      try {
        const text = (await imageText(list[0])).trim();
        if (!text) return notify(t("img_empty"));
        onText(text);
        notify(t("img_done"));
      } catch (e) { console.error(e); notify(t("file_failed", list[0].name)); }
      return;
    }
    if (list.length === 1 && /\.pdf$/i.test(list[0].name) && onText) {
      notify(t("pdf_reading"));
      try {
        const r = await pdfText(new Uint8Array(await list[0].arrayBuffer()));
        if (!r.text) return notify(t("pdf_empty"));
        onText(r.text);
        notify(t("pdf_done", r.pages));
      } catch (e) { console.error(e); notify(t("file_failed", list[0].name)); }
      return;
    }
    const to = await target(list);          // may ask which script; null cancels
    if (!to) return;
    if (list.length === 1) {
      try {
        const r = await convertFile(list[0], to);
        if (r.preview && preview && !(await preview(r))) return;      // Office files are looked over first
        await save(new Blob([r.bytes], { type: r.type }), r.name);
        notify(r.changed ? t("file_done", r.name, r.changed) : t("file_same", r.name));
      } catch (e) { console.error(e); notify(errorText(e, list[0].name)); }
      return;
    }
    const zipped = {}, failed = [];
    let changed = 0;
    for (const [i, file] of list.entries()) {
      notify(`${i + 1}/${list.length} · ${file.name}`);
      await new Promise((r) => setTimeout(r));                // let the message show
      try {
        const r = await convertFile(file, to);
        let name = r.name, k = 2;
        while (zipped[name]) name = r.name.replace(/(\.[^.]+)?$/, `-${k++}$1`);
        zipped[name] = r.bytes; changed += r.changed;
      } catch (e) { console.error(e); failed.push(file.name); }
    }
    const names = Object.keys(zipped);
    if (names.length) {
      const zipName = `yozuv-${SUFFIX[to]}.zip`;
      try {
      await save(new Blob([zipSync(zipped, { level: 6 })], { type: "application/zip" }), zipName);
      notify(t("file_done", `${zipName} (${names.length})`, changed) + (failed.length ? ` · ${t("file_failed", failed.join(", "))}` : ""));
      } catch (e) { console.error(e); notify(t("file_failed", zipName)); }
    } else notify(t("file_failed", failed.join(", ")));
  }
  button.addEventListener("click", () => input.click());
  input.addEventListener("change", () => { handle([...input.files]); input.value = ""; });
  // A pasted screenshot (Ctrl+V / Cmd+V) is read like a dropped image.
  document.addEventListener("paste", (e) => {
    const img = [...(e.clipboardData?.files || [])].filter(isImage);
    if (img.length) { e.preventDefault(); handle(img); }
  });
  // A file dropped anywhere on the page is converted (and never opened by the browser instead).
  const hasFiles = (e) => e.dataTransfer?.types.includes("Files");
  document.addEventListener("dragover", (e) => { if (hasFiles(e)) { e.preventDefault(); drop.classList.add("drag"); } });
  document.addEventListener("dragleave", (e) => { if (!e.relatedTarget) drop.classList.remove("drag"); });
  document.addEventListener("drop", (e) => {
    drop.classList.remove("drag");
    if (!e.dataTransfer?.files.length) return;
    e.preventDefault();
    handle([...e.dataTransfer.files]);
  });
}
