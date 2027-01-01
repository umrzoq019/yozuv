"""Drive the browser extension in a real Chrome. Skipped when Playwright or Chrome is missing.

The test loads a copy of the extension with host access added: in normal use the
same access comes from activeTab when the person right-clicks or presses the shortcut.
"""
import json
import os
import shutil
import subprocess
import threading
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import pytest

pw = pytest.importorskip("playwright.sync_api")
ROOT = Path(__file__).resolve().parents[1]

PAGE = """<!doctype html><meta charset="utf-8">
<textarea id="ta">Oʻzbekiston Respublikasi, Toshkent shahri</textarea>
<input id="inp" value="salom shahar choy">
<div id="ed" contenteditable="true">Ўзбекистон шаҳри</div>
<p id="ro">bogʻda choy ichdik</p>"""


@pytest.fixture(scope="module")
def browser(tmp_path_factory):
    ext = tmp_path_factory.mktemp("ext") / "yozuv"
    shutil.copytree(ROOT / "extension", ext)
    manifest = json.loads((ext / "manifest.json").read_text(encoding="utf-8"))
    manifest["host_permissions"] = ["http://127.0.0.1/*"]
    (ext / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    site = tmp_path_factory.mktemp("site")
    (site / "index.html").write_text(PAGE, encoding="utf-8")
    srv = HTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=str(site)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    with pw.sync_playwright() as p:
        # Branded Google Chrome ignores --load-extension, so use Playwright's Chromium
        # (`playwright install chromium`) or else Chrome for Testing.
        chrome = p.chromium.executable_path
        if not Path(chrome).exists():
            chrome = os.environ.get("YOZUV_TEST_CHROME") or shutil.which("google-chrome")
            if not chrome or "for Testing" not in subprocess.run([chrome, "--version"], capture_output=True, text=True).stdout:
                pytest.skip("needs Chromium: python -m playwright install chromium")
        ctx = p.chromium.launch_persistent_context(
            str(tmp_path_factory.mktemp("profile")), executable_path=chrome, headless=True,
            args=["--headless=new", f"--disable-extensions-except={ext}", f"--load-extension={ext}"])
        worker = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker")
        page = ctx.new_page()
        page.goto(f"http://127.0.0.1:{srv.server_port}/index.html")
        yield ctx, worker, page
        ctx.close()
    srv.shutdown()


def run_in_page(worker, page, to="new"):
    worker.evaluate("""async (to) => {
        const [tab] = await chrome.tabs.query({ url: "http://127.0.0.1/*" });
        await self.convertInPage(tab, 0, to);
    }""", to)


def test_textarea_whole_field(browser):
    _, worker, page = browser
    page.focus("#ta"); page.evaluate("document.querySelector('#ta').setSelectionRange(0, 0)")
    run_in_page(worker, page)
    assert page.input_value("#ta") == "Özbekiston Respublikasi, Toşkent şahri"


def test_input_partial_selection(browser):
    _, worker, page = browser
    page.focus("#inp"); page.evaluate("document.querySelector('#inp').setSelectionRange(6, 12)")  # "shahar"
    run_in_page(worker, page, "cyrillic")
    assert page.input_value("#inp") == "salom шаҳар choy"


def test_rich_text_editor(browser):
    _, worker, page = browser
    page.focus("#ed")
    page.evaluate("""() => { const r = document.createRange(); r.selectNodeContents(document.querySelector('#ed'));
                     const s = getSelection(); s.removeAllRanges(); s.addRange(r); }""")
    run_in_page(worker, page)
    assert page.inner_text("#ed").strip() == "Özbekiston şahri"


def test_read_only_text_shows_the_result_and_is_left_alone(browser):
    _, worker, page = browser
    page.evaluate("""() => { document.activeElement.blur(); const r = document.createRange();
                     r.selectNodeContents(document.querySelector('#ro'));
                     const s = getSelection(); s.removeAllRanges(); s.addRange(r); }""")
    before = page.evaluate("document.documentElement.children.length")
    run_in_page(worker, page)
    assert page.inner_text("#ro") == "bogʻda choy ichdik"
    assert page.evaluate("document.documentElement.children.length") == before + 1  # the notice


def test_popup_converts_and_is_translated(browser):
    ctx, worker, _ = browser
    ext_id = worker.url.split("/")[2]
    popup = ctx.new_page()
    popup.goto(f"chrome-extension://{ext_id}/popup.html")
    popup.fill("#in", "Oʻzbekiston shahar")
    assert popup.inner_text("#out") == "Özbekiston şahar"
    popup.check("input[value=latin]")
    assert popup.inner_text("#out") == "Oʻzbekiston shahar"
    assert popup.inner_text("button#copy") in ("Nusxalaş", "Copy", "Копировать")
    popup.close()


TYPING = """<!doctype html><meta charset="utf-8"><textarea id="ta"></textarea><div id="ed" contenteditable="true"></div>
<input id="pw" type="password">"""


@pytest.fixture
def typing_page(browser, tmp_path):
    ctx, worker, page = browser
    worker.evaluate('self.setAutotype(true, ["http://127.0.0.1/*"])')
    base = page.url.rsplit("/", 1)[0]
    p = ctx.new_page()
    errors = []
    p.on("console", lambda m: m.type == "error" and errors.append(m.text))
    p.route(base + "/typing.html", lambda r: r.fulfill(body=TYPING, content_type="text/html; charset=utf-8"))
    p.goto(base + "/typing.html")
    p.wait_for_timeout(1200)         # the script is injected and loads the library (it leaves no mark on the page)
    assert not errors, errors
    yield p
    p.close()
    worker.evaluate("self.chrome.storage.local.set({ autotype: false })")
    worker.evaluate("chrome.scripting.unregisterContentScripts()")


def test_typing_corrects_old_spelling_word_by_word(typing_page):
    p = typing_page
    p.click("#ta")
    p.keyboard.type("Toshkent shahri, o'qituvchi choy ichdi. she ChatGPT Тошкент шаҳар ")
    assert p.input_value("#ta") == "Toşkent şahri, öqituvçi çoy içdi. she ChatGPT Тошкент шаҳар "


def test_backspace_brings_the_typed_word_back_and_it_stays(typing_page):
    p = typing_page
    p.click("#ta")
    p.keyboard.type("shahar ")
    p.wait_for_function("document.querySelector('#ta').value === 'şahar '")
    p.keyboard.press("Backspace")
    assert p.input_value("#ta") == "shahar "
    p.keyboard.press("Backspace")                     # typing on keeps it
    p.keyboard.type("lik shahar ")                    # written elsewhere it is corrected
    p.wait_for_function("document.querySelector('#ta').value === 'shaharlik şahar '")


def test_certain_words_do_not_wait_and_retyped_letters_stay(typing_page):
    p = typing_page
    p.click("#ta")
    p.keyboard.type("shahar")
    p.wait_for_function("document.querySelector('#ta').value === 'şahar'")
    p.keyboard.type(" a")
    for _ in range(7):
        p.keyboard.press("Backspace")
    assert p.input_value("#ta") == ""
    p.keyboard.type("shahar ")                        # the old spelling typed again: meant
    p.wait_for_timeout(500)
    assert p.input_value("#ta") == "shahar "


def test_addresses_keep_their_spelling(typing_page):
    p = typing_page
    for text in ["shahar.uz ", "ishonch@mail.uz ", "fayl shahar_1 "]:
        p.fill("#ta", "")
        p.click("#ta")
        p.keyboard.type(text, delay=50)
        p.wait_for_timeout(300)
        assert p.input_value("#ta") == text
    p.click("#ed")
    p.keyboard.type("shahar.uz ", delay=50)
    p.wait_for_timeout(300)
    assert p.inner_text("#ed").replace("\xa0", " ").strip().endswith("shahar.uz")


def test_typing_in_rich_text_and_not_in_passwords(typing_page):
    p = typing_page
    p.click("#ed")
    p.keyboard.type("Oʻzbekiston shahar ")
    assert p.inner_text("#ed").replace("\xa0", " ").strip() == "Özbekiston şahar"
    p.click("#pw")
    p.keyboard.type("shahar ")
    assert p.input_value("#pw") == "shahar "


def test_backspace_takes_a_correction_back_in_rich_text(typing_page):
    p = typing_page
    p.click("#ed")
    p.keyboard.type("choy ")
    p.wait_for_function("document.querySelector('#ed').innerText.startsWith('çoy')")
    p.keyboard.press("Backspace")
    assert p.inner_text("#ed").replace("\xa0", " ").startswith("choy")


def test_whole_page_converts_but_leaves_fields_alone(browser):
    _, worker, page = browser
    page.reload()
    page.evaluate("document.body.insertAdjacentHTML('beforeend', '<p id=whole>shahar choy</p><code id=code>shahar</code>')")
    before = page.input_value("#ta")
    worker.evaluate("""async () => {
        const [tab] = await chrome.tabs.query({ url: "http://127.0.0.1/*" });
        await self.convertPage(tab);
    }""")
    page.wait_for_function("document.querySelector('#whole').textContent === 'şahar çoy'")
    assert page.inner_text("#code") == "shahar"
    assert page.input_value("#ta") == before
