// Convert files in the browser: Word (.docx) keeping its formatting, and text files
// (.txt, .srt, .vtt, .md, .csv, .tsv). Nothing is uploaded.
import { convertRuns, convert } from "/yozuv/index.js";
import { unzipSync, zipSync, strFromU8, strToU8 } from "/vendor/fflate.js";

const W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const XML = "http://www.w3.org/XML/1998/namespace";
const TEXT = /\.(txt|srt|vtt|md|csv|tsv)$/i;
// Body, headers, footers, footnotes, endnotes and comments
const WORD_PARTS = /^word\/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml$/;
const SUFFIX = { new: "yangi", latin: "lotin", cyrillic: "kirill" };
export const ACCEPT = ".docx,.txt,.srt,.vtt,.md,.csv,.tsv";

function ownParagraph(node) {
  let n = node.parentNode;
  while (n && !(n.namespaceURI === W && n.localName === "p")) n = n.parentNode;
  return n;
}

/** Convert the text of one Word XML part; each paragraph's runs convert as one text. */
export function convertWordXml(xml, to) {
  const doc = new DOMParser().parseFromString(xml, "application/xml");
  if (doc.getElementsByTagName("parsererror").length) throw new Error("not a Word document");
  let changed = 0;
  for (const p of doc.getElementsByTagNameNS(W, "p")) {
    // text boxes hold paragraphs inside paragraphs: each w:t belongs to its nearest one
    const ts = [...p.getElementsByTagNameNS(W, "t")].filter((t) => ownParagraph(t) === p);
    if (!ts.length) continue;
    const before = ts.map((t) => t.textContent);
    const after = convertRuns(before, to);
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

/** Convert a File. Returns { blob, name, changed } where changed counts paragraphs or lines. */
export async function convertFile(file, to) {
  const bytes = new Uint8Array(await file.arrayBuffer());
  const dot = file.name.lastIndexOf(".");
  const base = dot > 0 ? file.name.slice(0, dot) : file.name, ext = dot > 0 ? file.name.slice(dot) : "";
  const name = `${base}-${SUFFIX[to]}${ext}`;
  if (/\.docx$/i.test(file.name)) {
    let files;
    try { files = unzipSync(bytes); } catch { throw new Error("not a Word document"); }
    if (!files["word/document.xml"]) throw new Error("not a Word document");
    let changed = 0;
    for (const path of Object.keys(files)) {
      if (!WORD_PARTS.test(path)) continue;
      const r = convertWordXml(strFromU8(files[path]), to);
      if (r.changed) { files[path] = strToU8(r.xml); changed += r.changed; }
    }
    const blob = new Blob([zipSync(files, { level: 6 })], { type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document" });
    return { blob, name, changed };
  }
  if (TEXT.test(file.name) || file.type.startsWith("text/")) {
    const { text, bom } = decodeText(bytes);
    const out = convert(text, to).text;
    const a = text.split("\n"), b = out.split("\n");
    const changed = a.filter((line, i) => line !== b[i]).length;
    return { blob: new Blob([bom ? "\ufeff" : "", out], { type: "text/plain;charset=utf-8" }), name, changed };
  }
  throw new Error("unsupported");
}

function save(blob, name) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob); a.download = name;
  document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 30000);
}

const MESSAGES = {
  done: (name, n) => (n ? `${name}: ${n} ta qator yoki paragraf özgardi, yuklab olindi` : `${name}: özgaradigan matn yöq, yuklab olindi`),
  "not a Word document": "Bu Word (.docx) fayl emas yoki buzilgan. Eski .doc faylni Wordda .docx qilib saqlang.",
  unsupported: "Bu fayl turi ögirilmaydi. Word (.docx), .txt, .srt, .md yoki .csv tanlang.",
};

/** Wire a button (opens the file picker) and a drop area to file conversion. */
export function setupFiles({ button, drop, target, notify }) {
  const input = Object.assign(document.createElement("input"), { type: "file", accept: ACCEPT, multiple: true, hidden: true });
  document.body.append(input);
  async function handle(list) {
    for (const file of list) {
      try {
        const r = await convertFile(file, target());
        save(r.blob, r.name);
        notify(MESSAGES.done(r.name, r.changed));
      } catch (e) {
        notify(MESSAGES[e.message] ?? `${file.name}: ögirib bölmadi`);
        console.error(e);
      }
    }
  }
  button.addEventListener("click", () => input.click());
  input.addEventListener("change", () => { handle([...input.files]); input.value = ""; });
  drop.addEventListener("dragover", (e) => { if (e.dataTransfer?.types.includes("Files")) { e.preventDefault(); drop.classList.add("drag"); } });
  drop.addEventListener("dragleave", () => drop.classList.remove("drag"));
  drop.addEventListener("drop", (e) => {
    drop.classList.remove("drag");
    if (!e.dataTransfer?.files.length) return;
    e.preventDefault();
    handle([...e.dataTransfer.files]);
  });
}
