// Convert files in the browser: Word (.docx) and PowerPoint (.pptx) keeping its formatting, PDF (its text), and text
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
export const ACCEPT = ".docx,.pptx,.pdf,.txt,.srt,.vtt,.md,.csv,.tsv,image/*";
const IMAGE = /\.(png|jpe?g|webp|bmp|gif|tiff?)$/i;
export const isImage = (file) => file.type.startsWith("image/") || IMAGE.test(file.name);

/** Text in a photo or screenshot (Uzbek Latin and Cyrillic), read by /api/ocr; not stored. */
export async function imageText(file) {
  const url = location.protocol.startsWith("http") ? "/api/ocr" : "https://yozuv-bot.vercel.app/api/ocr";   // the desktop app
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
    const all = convertRuns(els.map((el) => (el.localName === "t" ? el.textContent : " ")), to);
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
  if (bytes[0] === 0xef && bytes[1] === 0xbb && bytes[2] === 0xbf) return { text: new TextDecoder().decode(bytes.subarray(3)), bom: true };
  try { return { text: new TextDecoder("utf-8", { fatal: true }).decode(bytes), bom: false }; }
  catch { return { text: new TextDecoder("windows-1251").decode(bytes), bom: true }; }   // old Cyrillic files; saved as UTF-8
}

let pdfjs;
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
    let page = "";
    for (const item of content.items) page += item.str + (item.hasEOL ? "\n" : "");
    pages.push(page.trim());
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
    const after = convertRuns(before, to);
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
             type: "application/vnd.openxmlformats-officedocument.presentationml.presentation" };
  }
  if (/\.pdf$/i.test(file.name) || file.type === "application/pdf") {
    const { text } = await pdfText(bytes);
    const out = convert(text, to).text;
    return { bytes: strToU8("\ufeff" + out), name: outName(file.name, to, ".txt"), changed: lineChanges(text, out), type: "text/plain;charset=utf-8" };
  }
  if (isImage(file)) {
    const text = await imageText(file);
    const out = convert(text, to).text;
    return { bytes: strToU8("\ufeff" + out), name: outName(file.name, to, ".txt"), changed: lineChanges(text, out), type: "text/plain;charset=utf-8" };
  }
  if (TEXT.test(file.name) || file.type.startsWith("text/")) {
    const { text, bom } = decodeText(bytes);
    const out = convert(text, to).text;
    return { bytes: strToU8((bom ? "\ufeff" : "") + out), name: outName(file.name, to), changed: lineChanges(text, out), type: "text/plain;charset=utf-8" };
  }
  throw new Error("unsupported");
}

function lineChanges(a, b) {
  const x = a.split("\n"), y = b.split("\n");
  return x.filter((line, i) => line !== y[i]).length;
}

export function save(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}

const errorText = (e, name) => (e.message === "bad_docx" ? t("file_bad_docx") : e.message === "bad_pptx" ? t("file_bad_pptx") : e.message === "unsupported" ? t("file_unsupported") : t("file_failed", name));

/**
 * Wire a button (opens the file picker) and a drop area to file conversion.
 * One PDF goes into the text box (onText); other files are converted to the script that target()
 * resolves to (it may ask), one file as itself, several as one .zip.
 */
export function setupFiles({ button, drop, target, notify, onText }) {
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
        save(new Blob([r.bytes], { type: r.type }), r.name);
        notify(r.changed ? t("file_done", r.name, r.changed) : t("file_same", r.name));
      } catch (e) { console.error(e); notify(errorText(e, list[0].name)); }
      return;
    }
    const zipped = {}, failed = [];
    let changed = 0;
    for (const file of list) {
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
      save(new Blob([zipSync(zipped, { level: 6 })], { type: "application/zip" }), zipName);
      notify(t("file_done", `${zipName} (${names.length})`, changed) + (failed.length ? ` · ${t("file_failed", failed.join(", "))}` : ""));
    } else notify(t("file_failed", failed.join(", ")));
  }
  button.addEventListener("click", () => input.click());
  input.addEventListener("change", () => { handle([...input.files]); input.value = ""; });
  // A pasted screenshot (Ctrl+V / Cmd+V) is read like a dropped image.
  document.addEventListener("paste", (e) => {
    const img = [...(e.clipboardData?.files || [])].filter(isImage);
    if (img.length) { e.preventDefault(); handle(img); }
  });
  drop.addEventListener("dragover", (e) => { if (e.dataTransfer?.types.includes("Files")) { e.preventDefault(); drop.classList.add("drag"); } });
  drop.addEventListener("dragleave", () => drop.classList.remove("drag"));
  drop.addEventListener("drop", (e) => {
    drop.classList.remove("drag");
    if (!e.dataTransfer?.files.length) return;
    e.preventDefault();
    handle([...e.dataTransfer.files]);
  });
}
