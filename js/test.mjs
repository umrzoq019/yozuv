import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as y from "./index.js";

const V = JSON.parse(readFileSync(new URL("../tests/vectors.json", import.meta.url), "utf8"));

test("to_new", () => { for (const [s, w] of V.to_new) assert.equal(y.toNew(s), w, s); });
test("to_latin", () => { for (const [s, w] of V.to_latin) assert.equal(y.toLatin(s), w, s); });
test("to_cyrillic", () => { for (const [s, w] of V.to_cyrillic) assert.equal(y.toCyrillic(s), w, s); });
test("search keys", () => { for (const g of V.search_key_equal) assert.equal(new Set(g.map(y.searchKey)).size, 1, g.join()); });
test("loose keys", () => { for (const g of V.loose_key_equal) assert.equal(new Set(g.map(y.looseKey)).size, 1, g.join()); });
test("sort order", () => { assert.deepEqual([...V.sorted].reverse().sort(y.compare), V.sorted); });
test("detect", () => { for (const [s, w] of V.detect) assert.equal(y.detectScript(s), w, s); });
test("round trip", () => {
  const t = "Oʻzbekiston Respublikasi poytaxti Toshkent shahri. Choyxonada sheʼr oʻqildi, bogʻda gʻalaba.";
  assert.equal(y.toLatin(y.toNew(t)), t);
});
test("keep", () => { assert.equal(y.toNew("Shohruh Chevrolet sotib oldi", ["Chevrolet"]), "Şohruh Chevrolet sotib oldi"); });
test("check", () => { assert.deepEqual(y.check("Bu shahar Тошкент, şahar emas").map((i) => i.kind), ["old_alphabet", "cyrillic"]); });
test("cyrillic paragraph", () => {
  assert.equal(y.toNew("Ўзбекистон Республикаси Президенти фармон имзолади. Янги алифбо 2027 йил 22 апрелдан кучга киради."),
    "Özbekiston Respublikasi Prezidenti farmon imzoladi. Yangi alifbo 2027 yil 22 apreldan kuçga kiradi.");
});

// Real-world words from the Uzbek Language Corpus (tests/corpus/build.py); Python checks the same file.
const C = JSON.parse(readFileSync(new URL("../tests/corpus/words.json", import.meta.url), "utf8"));
test("corpus words match the shared snapshot", () => {
  const rows = [...C.latin, ...C.cyrillic];
  assert.ok(C.latin.length > 1000 && C.cyrillic.length > 1000);
  for (const [fn, col] of [[y.toNew, 1], [y.toLatin, 2], [y.toCyrillic, 3]]) {
    const wrong = rows.filter((r) => fn(r[0]) !== r[col]).map((r) => [r[0], fn(r[0]), r[col]]);
    assert.deepEqual(wrong.slice(0, 5), [], `${fn.name}: ${wrong.length} words differ from Python`);
  }
});
test("corpus words: toNew is idempotent", () => {
  const wrong = [...C.latin, ...C.cyrillic].filter((r) => y.toNew(r[1]) !== r[1]).map((r) => r[0]);
  assert.deepEqual(wrong.slice(0, 10), []);
});

test("formatted pieces convert as one text, same as Python", () => {
  for (const [texts, to, want] of V.runs) assert.deepEqual(y.convertRuns(texts, to), want, texts.join("|"));
});

test("edge cases: apostrophes, case, protected spans, keep, and linear perf", () => {
  for (const ap of ["'", "\u2018", "\u2019", "\u02bb", "`"]) {
    assert.equal(y.toNew(`o${ap}zbek`), "özbek");
    assert.equal(y.toNew(`g${ap}alaba`), "ğalaba");
    assert.equal(y.toNew(`ta${ap}lim`), "ta\u02bclim");
    assert.equal(y.toNew(`O${ap}ZBEKISTON`), "ÖZBEKISTON");
  }
  assert.equal(y.toNew("Mo\u02bciz"), "Mo\u02bciz");
  assert.equal(y.toCyrillic("Mo\u02bciz"), "Моъиз");

  const protectedCases = [
    "https://example.uz/shahar?q=choy#bolim",
    "user+shahar@choy.uz",
    "@shahar_uz",
    "#shahar",
    "#o'zbekiston",
    "#ToshkentShahar",
    "`shahar choy o'zbek`",
    "```js\nconst s = `shahar`;\nconst t = \"choy\";\n```",
    "~~~js\nconst shahar = 1;\n~~~",
    "my_shahar_var",
    "path/to/shahar.txt",
    "docs/shahar.md",
  ];
  for (const s of protectedCases) {
    assert.equal(y.toNew(s), s, `toNew corrupted: ${s}`);
    assert.equal(y.toCyrillic(s), s, `toCyrillic corrupted: ${s}`);
  }
  const units = "10kg 5sm 20m 3soat 100km/soat 50% 100$";
  assert.equal(y.toNew(units), units);
  assert.equal(y.toCyrillic(units), "10кг 5см 20м 3соат 100км/соат 50% 100$");
  assert.equal(y.toNew("# Shahar"), "# Şahar");
  assert.equal(y.toNew("[Toshkent shahri](relative/path/shahar.md)"), "[Toşkent şahri](relative/path/shahar.md)");
  assert.equal(y.toNew("_shahar_"), "_şahar_");
  assert.equal(y.toNew("shahar/qishloq"), "şahar/qişloq");
  assert.equal(y.toCyrillic("'Shohruh' shahar", ["Shohruh"]), "'Shohruh' шаҳар");
  assert.equal(y.toNew("'ta'lim' shahar", ["ta'lim"]), "'ta'lim' şahar");

  for (const s of ["", "   \t\n  ", "😀🎉🇺🇿!!!...???"]) {
    assert.equal(y.toNew(s), s);
    assert.equal(y.toLatin(s), s);
    assert.equal(y.toCyrillic(s), s);
  }
  for (const payload of ["s".repeat(50_000), "a.".repeat(2_000) + "!", "a_b.".repeat(2_000) + "x", "```" + "x".repeat(20_000)]) {
    const t0 = performance.now();
    y.toNew(payload);
    const dt = performance.now() - t0;
    assert.ok(dt < 500, `slow regex on len=${payload.length}: ${dt.toFixed(1)}ms`);
  }
});
