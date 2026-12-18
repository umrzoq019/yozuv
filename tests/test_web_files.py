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


def choose_files(page, *paths):
    with page.expect_file_chooser() as fc:
        page.click('[data-act="file"]')
    fc.value.set_files([str(p) for p in paths])


def convert_on(page, *paths):
    with page.expect_download() as dl:
        choose_files(page, *paths)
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
    page.click(".yz-targets label:nth-child(3)")          # Oʻzbek, 1995
    d = convert_on(page, src)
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
    assert "Toşkent şahar çoy" in page.inner_text(".yz-out")
    page.close()


def test_not_a_word_file(site, tmp_path):
    bad = tmp_path / "bad.docx"
    bad.write_bytes(b"not a zip")
    page = open_page(site)
    choose_files(page, bad)
    page.wait_for_function("document.querySelector('.yz-status').textContent.length > 0")
    assert "Word (.docx) fayl emas" in page.inner_text(".yz-status")
    page.close()


def test_review_highlights_and_fix(site):
    page = open_page(site, "/app/")
    page.fill(".yz-src", "ChatGPT va radio' shahar")
    assert page.locator(".yz-out mark.yz-m-kept").inner_text() == "ChatGPT"
    assert page.locator(".yz-out mark.yz-m-check").inner_text() == "radio'"
    assert page.locator(".yz-review li").count() == 2
    page.click(".yz-review button")                        # Tuzatish: radiö
    assert page.inner_text(".yz-out") == "ChatGPT va radiö şahar"
    assert page.locator(".yz-review li").count() == 1
    page.close()


def test_detected_script_and_letter_keys(site):
    page = open_page(site, "/app/")
    page.fill(".yz-src", "Тошкент шаҳар ва iPhone")
    assert page.inner_text(".yz-detect") == "Kirill yozuvi aniqlandi"
    assert page.locator(".yz-keys button").first.inner_text() == "Ў"
    page.click(".yz-keys button:nth-child(6)")             # ғ, typed at the caret
    assert page.input_value(".yz-src").endswith("ғ")
    page.close()


def test_apostrophe_style_and_sentences(site):
    page = open_page(site, "/app/")
    page.click(".yz-targets label:nth-child(3)")           # 1995 Latin
    page.fill(".yz-src", "Ўзбекистон. Маълумот!")
    page.select_option(".yz-apsel", "plain")
    assert page.inner_text(".yz-out") == "O'zbekiston. Ma'lumot!"
    page.click('[data-view="sentences"]')
    assert page.locator(".yz-sent li").count() == 2
    page.close()


def test_share_link_round_trip_and_history(site):
    browser, url = site
    page = open_page(site, "/app/")
    page.context.grant_permissions(["clipboard-read", "clipboard-write"])
    page.fill(".yz-src", "Тошкент шаҳар")
    page.click(".yz-targets label:nth-child(4)")           # Cyrillic target
    page.click('[data-act="share"]')
    link = page.evaluate("navigator.clipboard.readText()")
    assert "/app/#to=cyrillic&t=" in link
    other = browser.new_page()
    other.goto(link)
    other.wait_for_function("document.querySelector('.yz-src').value === 'Тошкент шаҳар'")
    assert other.inner_text(".yz-out") == "Тошкент шаҳар"
    assert "#" not in other.url                             # the text does not stay in the address bar
    other.close()
    page.wait_for_timeout(2800)                             # history saves after a pause
    page.click('[data-act="history"]')
    assert "Тошкент шаҳар" in page.inner_text(".yz-history")
    page.close()


@pytest.mark.parametrize("lang,copy", [("uz", "Nusxalaş"), ("uz-Cyrl", "Нусхалаш"), ("ru", "Копировать"), ("en", "Copy")])
def test_interface_languages(site, lang, copy):
    page = open_page(site, "/", lang)
    assert page.inner_text('[data-act="copy"]') == copy
    assert "umrzoqprimqulov48@gmail.com" in page.inner_text("footer")
    assert "Claude" in page.inner_text("footer")
    assert not page.errors
    page.close()


def test_download_links_point_to_this_release(site):
    page = open_page(site, "/")
    hrefs = page.eval_on_selector_all("[data-dl]", "els => els.map((a) => a.href)")
    version = (ROOT / "js" / "package.json").read_text().split('"version": "')[1].split('"')[0]
    assert hrefs and all(f"/releases/download/v{version}/" in h and version in h.rsplit("/", 1)[1] for h in hrefs)
    page.close()
