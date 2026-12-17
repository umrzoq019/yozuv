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
