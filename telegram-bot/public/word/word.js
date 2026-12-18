// Convert a Word document (or the selection) in place through the Word JavaScript API.
// Each word is replaced on its own, so the formatting around it stays as it was.
import { convert } from "/yozuv/index.js";

const CHUNK = 150;   // paragraphs per round trip to Word

async function convertParagraphs(ctx, paragraphs, to) {
  paragraphs.load("items");
  await ctx.sync();
  let words = 0;
  const items = paragraphs.items;
  for (let i = 0; i < items.length; i += CHUNK) {
    const ranges = items.slice(i, i + CHUNK).map((p) => {
      const r = p.getTextRanges([" "], false);      // words with their trailing space
      r.load("items/text");
      return r;
    });
    await ctx.sync();
    for (const col of ranges) {
      for (const r of col.items) {
        const out = convert(r.text, to).text;
        if (out !== r.text) { r.insertText(out, "Replace"); words++; }
      }
    }
    await ctx.sync();
  }
  return words;
}

/**
 * Convert the selection, or the whole document with its headers and footers.
 * Returns the number of words changed.
 */
export async function convertDocument(Word, to, { selectionOnly = false } = {}) {
  return Word.run(async (ctx) => {
    if (selectionOnly) return convertParagraphs(ctx, ctx.document.getSelection().paragraphs, to);
    let words = await convertParagraphs(ctx, ctx.document.body.paragraphs, to);
    const sections = ctx.document.sections;
    sections.load("items");
    await ctx.sync();
    for (const s of sections.items) {
      for (const kind of ["Primary", "FirstPage", "EvenPages"]) {
        words += await convertParagraphs(ctx, s.getHeader(kind).paragraphs, to);
        words += await convertParagraphs(ctx, s.getFooter(kind).paragraphs, to);
      }
    }
    return words;
  });
}
