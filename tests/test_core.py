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
