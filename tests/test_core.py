import json
import re
from pathlib import Path

import pytest

import yozuv

V = json.loads((Path(__file__).parent / "vectors.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("src,want", V["to_new"])
def test_to_new(src, want):
    assert yozuv.to_new(src) == want


@pytest.mark.parametrize("src,want", V["to_latin"])
def test_to_latin(src, want):
    assert yozuv.to_latin(src) == want


@pytest.mark.parametrize("src,want", V["to_cyrillic"])
def test_to_cyrillic(src, want):
    assert yozuv.to_cyrillic(src) == want


@pytest.mark.parametrize("group", V["search_key_equal"])
def test_search_key(group):
    assert len({yozuv.search_key(w) for w in group}) == 1


@pytest.mark.parametrize("group", V["loose_key_equal"])
def test_loose_key(group):
    assert len({yozuv.loose_key(w) for w in group}) == 1


def test_sort_order():
    words = V["sorted"]
    assert sorted(reversed(words), key=yozuv.sort_key) == words


@pytest.mark.parametrize("src,want", V["detect"])
def test_detect(src, want):
    assert yozuv.detect_script(src) == want


def test_idempotent_and_round_trip():
    text = "Oʻzbekiston Respublikasi poytaxti Toshkent shahri. Choyxonada sheʼr oʻqildi, bogʻda gʻalaba."
    new = yozuv.to_new(text)
    assert yozuv.to_new(new) == new
    assert yozuv.to_latin(new) == text


def test_keep_words():
    assert yozuv.to_new("Shohruh Chevrolet sotib oldi", keep=["Chevrolet"]) == "Şohruh Chevrolet sotib oldi"


def test_ambiguous_trailing_o_apostrophe_is_flagged():
    r = yozuv.convert("'radio'")
    assert r.text == "'radio'" and any(i.kind == "ambiguous" for i in r.issues)


def test_mixed_script_flagged():
    word = "shaх" + "ar"  # Cyrillic х inside a Latin word
    assert any(i.kind == "mixed_script" for i in yozuv.check(word))


def test_check_reports_old_letters():
    kinds = [i.kind for i in yozuv.check("Bu shahar Тошкент, şahar emas")]
    assert kinds == ["old_alphabet", "cyrillic"]


def test_long_cyrillic_paragraph():
    cyr = "Ўзбекистон Республикаси Президенти фармон имзолади. Янги алифбо 2027 йил 22 апрелдан кучга киради."
    assert yozuv.to_new(cyr) == "Özbekiston Respublikasi Prezidenti farmon imzoladi. Yangi alifbo 2027 yil 22 apreldan kuçga kiradi."


def test_versions_match():
    root = Path(__file__).resolve().parents[1]
    py = re.search(r'^version = "(.+)"', (root / "pyproject.toml").read_text(), re.M).group(1)
    js = json.loads((root / "js" / "package.json").read_text())["version"]
    mcp = json.loads((root / "server.json").read_text())["version"]  # MCP Registry listing
    assert py == js == mcp == yozuv.__version__


def test_brand_lists_match_between_python_and_js():
    import re
    from yozuv._brands import BRANDS
    js = (Path(__file__).parents[1] / "js" / "brands.js").read_text(encoding="utf-8")
    assert set(re.findall(r'"([a-z]+)"', js)) == set(BRANDS)


def test_quoted_og_tutuq_preserved():
    assert yozuv.to_new("'tog''") == "'toğ'"
    assert yozuv.to_new("‘tog’’") == "‘toğ’"
    assert yozuv.to_new("'doʻ'") == "'dö'"
    assert yozuv.to_new("'bog'") == "'bog'"
    assert yozuv.to_new("'shahar'") == "'şahar'"
    assert yozuv.to_new("x''") == "x''"
    assert [(i.kind, i.suggestion) for i in yozuv.check("'tog''")] == [("old_alphabet", "toğ")]


def test_bare_domain_urls_protected():
    for s in [
        "github.com/shahar",
        "t.me/yozuv_official_bot",
        "yozuv-bot.vercel.app/shahar",
        "docs.example.uz/choyxona",
        "shahar.uz",
    ]:
        assert yozuv.to_new(s) == s, s
        assert yozuv.check(s) == [], s
    # Regular sentences with a missing space after a period still convert
    assert yozuv.to_new("Assalomu.shahar") == "Assalomu.şahar"


def test_check_flags_turkish_leak_letters():
    assert [(i.kind, i.suggestion) for i in yozuv.check("Toshkent shahrı")] == [
        ("old_alphabet", "Toşkent"),
        ("foreign_letter", "şahri"),
    ]
    assert [(i.kind, i.suggestion) for i in yozuv.check("İstanbul")] == [
        ("foreign_letter", "Istanbul"),
    ]
    assert [(i.kind, i.suggestion) for i in yozuv.check("mümkün")] == [
        ("foreign_letter", None),
    ]
    # to_new() intentionally leaves Turkish/German letters untouched
    assert yozuv.to_new("İstanbul") == "İstanbul"


def test_normalize_chat_opt_in_and_safe():
    # Default to_new() never rewrites chat slang
    assert yozuv.to_new("kere xozir malumot bomidi") == "kere xozir malumot bomidi"
    # Opt-in normalize_chat handles slang, casing, and keeps formal/protected words safe
    assert yozuv.normalize_chat("kere xozir malumot bomidi") == "kerak hozir maʼlumot bölmaydi"
    assert yozuv.normalize_chat("Xozir bomidi", to="latin") == "Hozir boʻlmaydi"
    assert yozuv.normalize_chat("Malumot", to="cyrillic") == "Маълумот"
    assert yozuv.normalize_chat("kere", to=None) == "kerak"
    assert yozuv.normalize_chat("organik ozgina ortiqcha qosh zor-intizor") == "organik ozgina ortiqça qoş zor-intizor"
    assert yozuv.normalize_chat("github.com/xozir install.sh @kere `bomidi`") == "github.com/xozir install.sh @kere `bomidi`"


def test_edge_mixed_apostrophes_and_tutuq():
    for ap in ("'", "\u2018", "\u2019", "\u02bb", "`"):
        assert yozuv.to_new(f"o{ap}zbek") == "özbek", repr(ap)
        assert yozuv.to_new(f"g{ap}alaba") == "ğalaba", repr(ap)
        assert yozuv.to_new(f"ta{ap}lim") == "ta\u02bclim", repr(ap)
        assert yozuv.to_new(f"O{ap}ZBEKISTON") == "ÖZBEKISTON", repr(ap)
    # Official tutuq U+02BC after o/g is preserved as tutuq (e.g. Moʼiz from Моъиз)
    assert yozuv.to_new("Mo\u02bciz") == "Mo\u02bciz"
    assert yozuv.to_cyrillic("Mo\u02bciz") == "Моъиз"


def test_edge_cyrillic_ambiguous_letters():
    assert yozuv.to_new("цирк цемент акция лицей") == "sirk sement aksiya litsey"
    assert yozuv.to_cyrillic("sirk sement aksiya litsey") == "цирк цемент акция лицей"
    assert yozuv.to_new("объект съезд маъно мўъжиза жомеъ") == "obyekt syezd ma\u02bcno möjiza jome\u02bc"
    assert yozuv.to_cyrillic("obyekt syezd ma\u02bcno möjiza jome\u02bc") == "объект съезд маъно мўъжиза жомеъ"
    assert yozuv.to_new("елим кеча аёл элак аэропорт ёш юлдуз яша") == "yelim keça ayol elak aeroport yoş yulduz yaşa"
    assert yozuv.to_cyrillic("yelim keça ayol elak aeroport yoş yulduz yaşa") == "елим кеча аёл элак аэропорт ёш юлдуз яша"


def test_edge_case_preservation_and_round_trip():
    cases = [
        ("SHAHAR", "ŞAHAR", "ШАҲАР"),
        ("Shahar", "Şahar", "Шаҳар"),
        ("CHOY", "ÇOY", "ЧОЙ"),
        ("Choy", "Çoy", "Чой"),
        ("O\u02bbZBEKISTON", "ÖZBEKISTON", "ЎЗБЕКИСТОН"),
        ("G\u02bbALABA", "ĞALABA", "ҒАЛАБА"),
    ]
    for lat, new, cyr in cases:
        assert yozuv.to_new(lat) == new
        assert yozuv.to_new(cyr) == new
        assert yozuv.to_latin(new) == lat
        assert yozuv.to_cyrillic(new) == cyr
    # Mixed-case digraphs collapse to single-letter Ş/Ç and normalize to Title Case on reverse
    assert yozuv.to_new("SHo\u02bbrva") == "Şörva"
    assert yozuv.to_latin("Şörva") == "Sho\u02bbrva"
    assert yozuv.to_new("CHo\u02bbl") == "Çöl"
    assert yozuv.to_latin("Çöl") == "Cho\u02bbl"
    # Full Cyrillic -> 1995 Latin -> 2027 Latin -> Cyrillic round-trip
    cyr_text = "Ўзбекистон Республикаси Тошкент шаҳри. Чойхонада шеър ўқилди, боғда ғалаба!"
    assert yozuv.to_cyrillic(yozuv.to_new(yozuv.to_latin(cyr_text))) == cyr_text


def test_edge_protected_spans_not_corrupted():
    protected = [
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
    ]
    for s in protected:
        assert yozuv.to_new(s) == s, f"to_new corrupted: {s!r}"
        assert yozuv.to_cyrillic(s) == s, f"to_cyrillic corrupted: {s!r}"
    # Numbers and Uzbek units stay untouched in Latin and transliterate normally to Cyrillic
    units = "10kg 5sm 20m 3soat 100km/soat 50% 100$"
    assert yozuv.to_new(units) == units
    assert yozuv.to_cyrillic(units) == "10кг 5см 20м 3соат 100км/соат 50% 100$"
    # Markdown headings, link text, italic, and slash prose still convert
    assert yozuv.to_new("# Shahar") == "# Şahar"
    assert yozuv.to_new("[Toshkent shahri](relative/path/shahar.md)") == "[Toşkent şahri](relative/path/shahar.md)"
    assert yozuv.to_new("_shahar_") == "_şahar_"
    assert yozuv.to_new("shahar/qishloq") == "şahar/qişloq"
    # Second-pass keep parity with apostrophes
    assert yozuv.to_cyrillic("'Shohruh' shahar", keep=["Shohruh"]) == "'Shohruh' шаҳар"
    assert yozuv.to_new("'ta'lim' shahar", keep=["ta'lim"]) == "'ta'lim' şahar"


def test_edge_degenerate_and_no_backtracking():
    import time

    for s in ("", "   \t\n  ", "😀🎉🇺🇿!!!...???"):
        assert yozuv.to_new(s) == s
        assert yozuv.to_latin(s) == s
        assert yozuv.to_cyrillic(s) == s
    for payload in ("s" * 50_000, "a." * 2_000 + "!", "a_b." * 2_000 + "x", "```" + "x" * 20_000):
        t0 = time.perf_counter()
        yozuv.to_new(payload)
        elapsed = time.perf_counter() - t0
        assert elapsed < 0.5, f"slow/backtracking regex on len={len(payload)}: {elapsed:.3f}s"

