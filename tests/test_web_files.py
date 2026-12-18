"""Convert files on the website in a real browser (Chromium via Playwright); skipped without it."""
import threading
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
docx = pytest.importorskip("docx")
ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "telegram-bot" / "public"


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
    srv = HTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(PUBLIC)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with pw.sync_playwright() as p:
        if not Path(p.chromium.executable_path).exists():
            pytest.skip("needs Chromium: python -m playwright install chromium")
        browser = p.chromium.launch()
        yield browser, f"http://127.0.0.1:{srv.server_port}"
        browser.close()
    srv.shutdown()


def convert_on(page, path, button="#file"):
    with page.expect_download() as dl:
        with page.expect_file_chooser() as fc:
            page.click(button)
        fc.value.set_files(str(path))
    return dl.value


@pytest.mark.parametrize("page_path", ["/", "/app/"])
def test_word_file_keeps_formatting(site, tmp_path, page_path):
    browser, url = site
    src = tmp_path / "hujjat.docx"
    word_file(src)
    page = browser.new_page(accept_downloads=True)
    page.goto(url + page_path)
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
    page.close()


def test_old_cyrillic_text_file_and_target(site, tmp_path):
    browser, url = site
    src = tmp_path / "eski.txt"
    src.write_bytes("Тошкент\nўрта\n".encode("cp1251"))   # old Windows Cyrillic, not UTF-8
    page = browser.new_page(accept_downloads=True)
    page.goto(url + "/")
    page.check("input[name=to][value=latin]")
    d = convert_on(page, src)
    assert d.suggested_filename == "eski-lotin.txt"
    out = tmp_path / "out.txt"
    d.save_as(out)
    assert out.read_text(encoding="utf-8-sig") == "Toshkent\noʻrta\n"
    assert "2 ta" in page.inner_text("#file-status")
    page.close()


def test_not_a_word_file(site, tmp_path):
    browser, url = site
    bad = tmp_path / "bad.docx"
    bad.write_bytes(b"not a zip")
    page = browser.new_page()
    page.goto(url + "/")
    with page.expect_file_chooser() as fc:
        page.click("#file")
    fc.value.set_files(str(bad))
    page.wait_for_function("document.querySelector('#file-status').textContent.length > 0")
    assert "Word (.docx) fayl emas" in page.inner_text("#file-status")
    page.close()
