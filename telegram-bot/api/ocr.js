// POST /api/ocr  (body: the image bytes, up to 10 MB)  ->  {"text": "..."}
// Reads Uzbek text (Latin and Cyrillic) from a photo or screenshot. Used by the Telegram bot and
// the website. The image is processed in memory and not stored.
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createWorker } from "tesseract.js";

const here = path.dirname(fileURLToPath(import.meta.url));
const LANG_PATH = path.join(here, "..", "ocrdata");
const MAX = 10 * 1024 * 1024;
let worker;   // kept between requests while the function stays warm

export async function recognize(image) {
  if (!worker) {
    worker = await createWorker(["uzb", "uzb_cyrl"], 1, { langPath: LANG_PATH, cacheMethod: "none", gzip: true });
  }
  const { data } = await worker.recognize(image);
  return data.text.replace(/[ \t]+\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim();
}

async function body(req) {
  const parts = []; let size = 0;
  for await (const c of req) { size += c.length; if (size > MAX) throw Object.assign(new Error("too large"), { code: 413 }); parts.push(c); }
  return Buffer.concat(parts);
}

export default async function handler(req, res) {
  res.setHeader("Access-Control-Allow-Origin", "*");
  res.setHeader("Access-Control-Allow-Headers", "content-type");
  if (req.method === "OPTIONS") return res.status(204).end();
  if (req.method !== "POST") return res.status(405).json({ error: "POST an image" });
  try {
    const img = await body(req);
    if (img.length < 100) return res.status(400).json({ error: "no image" });
    res.status(200).json({ text: await recognize(img) });
  } catch (e) {
    res.status(e.code === 413 ? 413 : 500).json({ error: e.code === 413 ? "image too large (10 MB)" : "could not read the image" });
  }
}


