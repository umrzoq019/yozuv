"""The website converter in a real browser (Chromium via Playwright); skipped without it.

Covers file conversion (Word keeping formatting, old Windows Cyrillic text, PDF, many files into one
.zip), the review list and highlights, letter keys, share links, history and the interface languages.
"""
import io
import threading
import zipfile
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
docx = pytest.importorskip("docx")
ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "telegram-bot" / "public"


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def word_file(path):
    d = docx.Document()
    p = d.add_paragraph()
    p.add_run("Ўзб").bold = True                 # a word split across formatting runs
    p.add_run("екистон Республикаси")
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).text = "шаҳар"
    t.cell(0, 1).text = "Oʻzbekiston, choy"
    d.sections[0].header.paragraphs[0].text = "Тошкент"
    d.add_paragraph("ChatGPT va https://kun.uz/shahar")
    d.save(path)


@pytest.fixture(scope="module")
def site():
    srv = HTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(PUBLIC)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with pw.sync_playwright() as p:
        if not Path(p.chromium.executable_path).exists():
            pytest.skip("needs Chromium: python -m playwright install chromium")
        browser = p.chromium.launch()
        yield browser, f"http://127.0.0.1:{srv.server_port}"
        browser.close()
    srv.shutdown()


def open_page(site, path="/", lang="uz-Latn"):
    browser, url = site
    page = browser.new_page(accept_downloads=True)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(url + path)
    page.evaluate(f"localStorage.setItem('yozuv-lang', '{lang}'); localStorage.removeItem('yozuv-history'); localStorage.setItem('to', 'new')")
    page.reload()
    page.wait_for_selector(".yz-src")
    page.errors = errors
    return page


def choose_files(page, *paths, to="new"):
    page.click('[data-view="file"]')
    page.click(f'[data-panel="file"] [data-pick="{to}"]')
    with page.expect_file_chooser() as fc:
        page.click('[data-act="file"]')
    fc.value.set_files([str(p) for p in paths])


def convert_on(page, *paths, to="new"):
    with page.expect_download() as dl:
        choose_files(page, *paths, to=to)
        if Path(paths[0]).suffix.lower() in (".docx", ".pptx", ".xlsx") and len(paths) == 1:
            page.click('[data-preview="ok"]')              # Office files are looked over first
    return dl.value


@pytest.mark.parametrize("path", ["/", "/app/"])
def test_word_file_keeps_formatting(site, tmp_path, path):
    src = tmp_path / "hujjat.docx"
    word_file(src)
    page = open_page(site, path)
    d = convert_on(page, src)
    assert d.suggested_filename == "hujjat-yangi.docx"
    out = tmp_path / "out.docx"
    d.save_as(out)
    doc = docx.Document(out)
    runs = doc.paragraphs[0].runs
    assert [r.text for r in runs] == ["Özb", "ekiston Respublikasi"] and runs[0].bold
    assert doc.tables[0].cell(0, 0).text == "şahar"
    assert doc.tables[0].cell(0, 1).text == "Özbekiston, çoy"
    assert doc.sections[0].header.paragraphs[0].text == "Toşkent"
    assert doc.paragraphs[1].text == "ChatGPT va https://kun.uz/shahar"
    assert not page.errors
    page.close()


def test_old_cyrillic_text_file_and_target(site, tmp_path):
    src = tmp_path / "eski.txt"
    src.write_bytes("Тошкент\nўрта\n".encode("cp1251"))   # old Windows Cyrillic, not UTF-8
    page = open_page(site)
    d = convert_on(page, src, to="latin")
    assert d.suggested_filename == "eski-lotin.txt"
    out = tmp_path / "out.txt"
    d.save_as(out)
    assert out.read_text(encoding="utf-8-sig") == "Toshkent\noʻrta\n"
    assert "2 ta" in page.inner_text(".yz-status")
    page.close()


def test_many_files_download_as_one_zip(site, tmp_path):
    a, b, c = tmp_path / "a.txt", tmp_path / "b.md", tmp_path / "hujjat.docx"
    a.write_text("shahar", encoding="utf-8")
    b.write_text("# choy", encoding="utf-8")
    word_file(c)
    page = open_page(site)
    d = convert_on(page, a, b, c)
    assert d.suggested_filename == "yozuv-yangi.zip"
    z = zipfile.ZipFile(io.BytesIO(Path(d.path()).read_bytes()))
    assert sorted(z.namelist()) == ["a-yangi.txt", "b-yangi.md", "hujjat-yangi.docx"]
    assert z.read("a-yangi.txt").decode() == "şahar"
    page.close()


def test_pdf_text_goes_into_the_text_box(site, tmp_path):
    canvas = pytest.importorskip("reportlab.pdfgen.canvas")
    pdf = tmp_path / "hujjat.pdf"
    c = canvas.Canvas(str(pdf))
    c.drawString(72, 720, "Toshkent shahar choy")
    c.showPage(); c.save()
    page = open_page(site)
    choose_files(page, pdf)
    page.wait_for_function("document.querySelector('.yz-src').value.length > 0", timeout=20000)
    assert "Toshkent shahar choy" in page.input_value(".yz-src")
    assert "Toşkent şahar çoy" in page.inner_text('.yz-card[data-to="new"] .yz-out')
    page.close()


def test_not_a_word_file(site, tmp_path):
    bad = tmp_path / "bad.docx"
    bad.write_bytes(b"not a zip")
    page = open_page(site)
    choose_files(page, bad)
    page.wait_for_function("document.querySelector('.yz-status').textContent.length > 0")
    assert "Word (.docx) fayl emas" in page.inner_text(".yz-status")
    page.close()


NEW, LATIN, CYR = ('.yz-card[data-to="%s"] .yz-out' % x for x in ("new", "latin", "cyrillic"))


def more(page, act):
    page.click(".yz-settings summary")
    page.click(f'.yz-settings [data-act="{act}"]')


def test_three_results_at_once_with_gold_new_letters(site):
    page = open_page(site, "/app/")
    page.fill(".yz-src", "Тошкент шаҳар чой")
    assert page.inner_text(NEW) == "Toşkent şahar çoy"
    assert page.inner_text(LATIN) == "Toshkent shahar choy"
    assert page.locator(f"{NEW} .yz-gold").all_inner_texts() == ["ş", "ş", "ç"]
    assert page.inner_text(".yz-detect") == "Kirill yozuvi aniqlandi"
    assert "is-source" in page.get_attribute('.yz-card[data-to="cyrillic"]', "class")   # the script typed folds away
    page.close()


def test_words_worth_a_look_and_fix_in_source(site):
    page = open_page(site, "/app/")
    page.fill(".yz-src", "ChatGPT va radio' shahar")
    assert page.locator(f"{NEW} .yz-u-kept").inner_text() == "ChatGPT"
    assert page.locator(f"{NEW} .yz-u-check").inner_text() == "radio'"
    assert page.locator(".yz-attn li").count() == 2
    page.click(".yz-attn button")                           # the source gets oʻ, every result follows
    assert page.input_value(".yz-src") == "ChatGPT va radioʻ shahar"
    assert page.inner_text(NEW) == "ChatGPT va radiö şahar"
    assert page.inner_text(CYR) == "ChatGPT ва радиў шаҳар"
    assert page.locator(".yz-attn li").count() == 1
    page.close()


def test_brand_names_do_not_make_text_mixed(site):
    page = open_page(site, "/app/")
    page.fill(".yz-src", "Тошкент шаҳар ва iPhone")
    assert page.inner_text(".yz-detect") == "Kirill yozuvi aniqlandi"
    page.close()


def test_apostrophe_style(site):
    page = open_page(site, "/app/")
    page.fill(".yz-src", "Ўзбекистон. Маълумот!")
    page.click(".yz-settings summary")
    page.select_option(".yz-apsel", "plain")
    assert page.inner_text(LATIN) == "O'zbekiston. Ma'lumot!"
    page.close()


def test_share_link_round_trip_and_history(site):
    browser, url = site
    page = open_page(site, "/app/")
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.fill(".yz-src", "Тошкент шаҳар")
    more(page, "share")
    link = page.evaluate("navigator.clipboard.readText()")
    assert "/app/#t=" in link
    other = browser.new_page()
    other.goto(link)
    other.wait_for_function("document.querySelector('.yz-src').value === 'Тошкент шаҳар'")
    assert other.inner_text(NEW) == "Toşkent şahar"
    assert "#" not in other.url                             # the text does not stay in the address bar
    other.close()
    page.wait_for_timeout(2800)                             # history saves after a pause
    more(page, "history")
    assert "Тошкент шаҳар" in page.inner_text(".yz-history")
    page.close()


@pytest.mark.parametrize("lang,clear", [("uz", "Tozalaş"), ("uz-Cyrl", "Тозалаш"), ("ru", "Очистить"), ("en", "Clear")])
def test_interface_languages(site, lang, clear):
    page = open_page(site, "/", lang)
    assert page.inner_text('[data-act="clear"]') == clear
    assert "umrzoqprimqulov48@gmail.com" in page.inner_text("footer")
    assert "Claude" in page.inner_text("footer")
    assert not page.errors
    page.close()


def release_assets(page, *keys, version=None, newer=None):
    """Answer GitHub's releases API with these downloads attached (the test never goes online)."""
    import re
    source = (PUBLIC / "downloads.js").read_text(encoding="utf-8")
    version = version or re.search(r'VERSION = "([^"]+)"', source).group(1)
    templates = dict(re.findall(r"(\w+): `([^`]+)`", source))

    def release(v, wanted):
        return {"tag_name": "v" + v, "assets": [{"name": templates[k].replace("${VERSION}", v),
                                                 "digest": "sha256:" + "ab" * 32} for k in wanted]}
    body = ([release(newer, ["extension"])] if newer else []) + [release(version, keys or templates)]
    page.route("https://api.github.com/**", lambda route: route.fulfill(
        json=body, headers={"Access-Control-Allow-Origin": "*"}))


def test_site_follows_the_newest_finished_release(site):
    browser, url = site
    page = browser.new_page()
    release_assets(page, version="9.0.0", newer="9.0.1")          # 9.0.1 is still being built
    page.goto(url + "/")
    page.wait_for_selector('[data-dl="windows"][href$="/v9.0.0/yozuv_9.0.0_x64-setup.exe"]')
    page.click("#sums summary")
    assert "ab" * 32 in page.inner_text("#sums")
    page.close()


def test_missing_download_says_coming_soon(site):
    browser, url = site
    page = browser.new_page()
    release_assets(page, "windows", "msi", "deb", "rpm", "appimage", "extension")
    page.goto(url + "/")
    page.wait_for_selector('[data-dl="windows"][href]')
    mac = page.locator('[data-dl="mac"]')
    assert mac.get_attribute("href") is None and "Tez orada" in mac.inner_text()
    assert "yigʻilmoqda" in page.inner_text('.card[data-os="mac"]')
    page.close()
    page = browser.new_page()
    release_assets(page)                                     # the file arrives: the page heals by itself
    page.goto(url + "/")
    page.wait_for_selector('[data-dl="mac"][href$=".dmg"]')
    page.close()


def test_uzbek_latin_is_the_default_for_every_browser(site):
    browser, url = site
    page = browser.new_page(locale="ru-RU")
    page.goto(url + "/")
    page.wait_for_selector(".yz-src")
    assert page.inner_text('[data-act="clear"]') == "Tozalash"
    page.close()


def test_excel_file_is_previewed_then_downloaded(site, tmp_path):
    from test_xlsx import book, s as cell, sheet, values

    src = tmp_path / "jadval.xlsx"
    formula = '<c r="C1"><f>COUNTIF(A:A,"Guliston")</f><v>1</v></c>'
    book(src, ["Тошкент шаҳри", "Guliston"], [sheet([cell("A1", 0) + cell("B1", 1) + formula])])
    page = open_page(site)
    choose_files(page, src, to="latin")
    page.wait_for_selector(".yz-preview:not([hidden])")
    assert "Toshkent shahri" in page.inner_text(".yz-preview")
    with page.expect_download() as dl:
        page.click('[data-preview="ok"]')
    out = tmp_path / "out.xlsx"
    dl.value.save_as(out)
    assert values(out) == {"A1": "Toshkent shahri", "B1": "Guliston", "C1": "1"}
    assert not page.errors
    page.close()


def test_download_links_point_to_this_release(site):
    browser, url = site
    page = browser.new_page()
    release_assets(page)
    page.goto(url + "/")
    page.wait_for_selector('[data-dl="mac"][href]')
    hrefs = page.eval_on_selector_all("[data-dl]", "els => els.map((a) => a.href)")
    # the newest release in the changelog that has a date (published), not the version being worked on
    import re
    version = re.search(r"^## yozuv (\S+) \((?!unreleased)", (ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), re.M).group(1)
    assert hrefs and all(f"/releases/download/v{version}/" in h and version in h.rsplit("/", 1)[1] for h in hrefs)
    page.close()


def test_language_link_and_privacy_page(site):
    browser, url = site
    page = browser.new_page()
    page.goto(url + "/?hl=ru")
    page.wait_for_selector(".yz-src")
    assert page.inner_text('[data-act="clear"]') == "Очистить"
    page.goto(url + "/privacy/?hl=uz")
    assert page.inner_text("h1") == "Maxfiylik"
    assert "saqlamaydi" in page.inner_text(".short")
    page.close()


def test_sitemap_lists_pages_that_exist():
    import xml.etree.ElementTree as ET
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in ET.parse(PUBLIC / "sitemap.xml").getroot().findall("s:url/s:loc", ns)]
    for loc in locs:
        path = loc.split("vercel.app/", 1)[1]
        assert (PUBLIC / path / "index.html").is_file() or (PUBLIC / path).is_file(), loc
    assert "sitemap.xml" in (PUBLIC / "robots.txt").read_text()


def test_powerpoint_file_converts_in_the_browser(site, tmp_path):
    from test_pptx import deck

    src = tmp_path / "taqdimot.pptx"
    deck(src)
    page = open_page(site)
    d = convert_on(page, src)
    assert d.suggested_filename == "taqdimot-yangi.pptx"
    out = tmp_path / "out.pptx"
    d.save_as(out)
    with zipfile.ZipFile(out) as z:
        slide = z.read("ppt/slides/slide1.xml").decode()
        assert "Özb" in slide and ">yer<" in slide
        assert "shahar" in z.read("ppt/charts/chart1.xml").decode()
    assert not page.errors


def test_browser_and_library_convert_a_table_workbook_the_same_way(site, tmp_path):
    from test_xlsx import M, R, book, part, s as cell, sheet, values

    table = (f'<table xmlns="{M}" ref="A1:B2"><tableColumns count="2"><tableColumn id="1" name="Shahar"/>'
             '<tableColumn id="2" name="Narxi"/></tableColumns></table>')
    rels = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{R}/table" Target="../tables/table1.xml"/></Relationships>')
    rows = [cell("A1", 0) + cell("B1", 1), cell("A2", 1) + '<c r="B2"><f>SUM(Jadval1[Narxi])</f><v>0</v></c>']
    src = tmp_path / "jadval.xlsx"
    book(src, ["Shahar", "Narxi"], [sheet(rows)],
         parts={"xl/tables/table1.xml": table, "xl/worksheets/_rels/sheet1.xml.rels": rels})
    page = open_page(site)
    d = convert_on(page, src, to="cyrillic")
    out = tmp_path / "out.xlsx"
    d.save_as(out)
    got = values(out)
    assert (got["A1"], got["B1"], got["A2"]) == ("Шаҳар", "Narxi", "Нархи")
    assert 'name="Шаҳар"' in part(out, "xl/tables/table1.xml").decode()
    assert not page.errors
    page.close()


def test_new_letter_keys_and_one_result_at_a_time(site):
    page = open_page(site)
    page.fill(".yz-src", "Ta")
    page.click('[data-key="ş"]')
    assert page.input_value(".yz-src") == "Taş"
    assert page.locator(".yz-card:visible").count() == 1
    page.click('[data-panel="text"] [data-pick="cyrillic"]')
    assert page.locator(".yz-card:visible .yz-out").inner_text() == "Таш"
    assert not page.errors
    page.close()


def test_words_never_to_change(site):
    page = open_page(site)
    page.fill(".yz-src", "shahar choy")
    page.click(".yz-settings summary")
    page.fill(".yz-keepbox", "shahar")
    assert page.locator(".yz-card:visible .yz-out").inner_text() == "shahar çoy"
    page.fill(".yz-keepbox", "")
    assert page.locator(".yz-card:visible .yz-out").inner_text() == "şahar çoy"
    page.close()


def test_opendocument_keeps_formatting_and_listed_words(site, tmp_path):
    odt = tmp_path / "hujjat.odt"
    content = ('<?xml version="1.0" encoding="UTF-8"?><office:document-content '
               'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
               'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text>'
               '<text:p>s<text:span text:style-name="T1">hahar</text:span><text:s/>choy Shirin</text:p>'
               '</office:text></office:body></office:document-content>')
    with zipfile.ZipFile(odt, "w") as z:
        z.writestr("mimetype", "application/vnd.oasis.opendocument.text")
        z.writestr("content.xml", content)
    browser, url = site
    page = browser.new_page()
    page.goto(url + "/app/")
    page.evaluate("localStorage.setItem('yz-keep', 'Shirin')")
    page.reload()
    out = page.evaluate("""async (bytes) => {
        const { convertFile } = await import('/files.js');
        const r = await convertFile(new File([new Uint8Array(bytes)], 'hujjat.odt'), 'new');
        return { bytes: [...r.bytes], preview: r.preview };
    }""", list(odt.read_bytes()))
    with zipfile.ZipFile(io.BytesIO(bytes(out["bytes"]))) as z:
        first = z.infolist()[0]
        assert (first.filename, first.compress_type) == ("mimetype", zipfile.ZIP_STORED)
        xml = z.read("content.xml").decode()
    assert '<text:p>ş<text:span text:style-name="T1">ahar</text:span><text:s/>çoy Shirin</text:p>' in xml
    assert out["preview"] == ["şahar çoy Shirin"]
    page.close()


def test_pdf_lines_join_into_paragraphs(site):
    browser, url = site
    page = browser.new_page()
    page.goto(url + "/app/")
    text = page.evaluate("""async () => {
        const { joinLines } = await import('/files.js');
        const line = (text, y, right = 500) => ({ text, y, right, size: 12 });
        return joinLines([line("Sarlavha", 800, 150), line("Bu uzun qator oʻngacha yetib bor-", 760),
            line("gan va davom etadi, keldi-", 746), line("ku axir", 732, 200), line("Yangi xatboshi", 718),
            line("1) birinchi", 704, 120)]);
    }""")
    assert text == "Sarlavha\nBu uzun qator oʻngacha yetib borgan va davom etadi, keldi-ku axir\nYangi xatboshi\n1) birinchi"
    page.close()
