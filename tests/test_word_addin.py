"""The Word add-in: its manifest, and its conversion logic run against a simulated Word API."""
import threading
import xml.etree.ElementTree as ET
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "telegram-bot" / "public"
SITE = "https://yozuv-bot.vercel.app/"


def test_manifest_points_at_files_that_exist():
    xml = (PUBLIC / "word" / "manifest.xml").read_text(encoding="utf-8")
    ET.fromstring(xml.encode())                                  # well-formed
    urls = {u for u in __import__("re").findall(r'DefaultValue="(https://[^"]+)"', xml) if u.startswith(SITE)}
    assert urls
    for u in urls:
        path = u[len(SITE):] or "index.html"
        target = PUBLIC / path
        assert target.is_file() or (target / "index.html").is_file(), u


# A tiny stand-in for Word's API: paragraphs of text, split into words with their trailing space.
MOCK = """
window.__doc = { body: ["Ўзбекистон Республикаси", "Oʻzbekiston shahar choy", "ChatGPT va iPhone"],
                 header: ["Тошкент"], selection: [1] };
const para = (list, i) => ({
  getTextRanges() {
    // like Word's ranges, each one keeps pointing at its own word after earlier edits
    const parts = list[i].match(/[^ ]+ *| +/g) || [];
    const col = { items: parts.map((p, j) => ({ text: p, insertText(t) { parts[j] = t; list[i] = parts.join(""); } })) };
    col.load = () => {}; return col;
  },
});
const paras = (list, idx) => ({ items: (idx ?? list.map((_, i) => i)).map((i) => para(list, i)), load() {} });
window.Word = { run: async (fn) => fn({
  sync: async () => {},
  document: {
    body: { paragraphs: paras(__doc.body) },
    getSelection: () => ({ paragraphs: paras(__doc.body, __doc.selection) }),
    sections: { items: [{ getHeader: (k) => ({ paragraphs: k === "Primary" ? paras(__doc.header) : paras([]) }),
                          getFooter: () => ({ paragraphs: paras([]) }) }], load() {} },
  },
}) };
"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def test_taskpane_converts_document_and_selection():
    pw = pytest.importorskip("playwright.sync_api")
    srv = HTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(PUBLIC)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with pw.sync_playwright() as p:
            if not Path(p.chromium.executable_path).exists():
                pytest.skip("needs Chromium")
            b = p.chromium.launch()
            page = b.new_page()
            page.route("https://appsforoffice.microsoft.com/**", lambda r: r.fulfill(body="", content_type="text/javascript"))
            page.add_init_script(MOCK)
            page.goto(f"http://127.0.0.1:{srv.server_port}/word/taskpane.html")
            page.evaluate("localStorage.setItem('yozuv-lang', 'uz-Latn')")
            page.reload()
            page.click("#sel")                                   # selection: paragraph 2 only
            page.wait_for_function("document.getElementById('msg').classList.contains('ok')")
            assert page.evaluate("__doc.body") == ["Ўзбекистон Республикаси", "Özbekiston şahar çoy", "ChatGPT va iPhone"]
            page.click("#doc")
            page.wait_for_function("document.getElementById('msg').textContent.includes('3 ta')")
            assert page.evaluate("__doc.body")[0] == "Özbekiston Respublikasi"
            assert page.evaluate("__doc.header") == ["Toşkent"]
            assert page.evaluate("__doc.body")[2] == "ChatGPT va iPhone"
            page.click("#targets label:nth-child(4)")            # to Cyrillic
            page.click("#doc")
            page.wait_for_function("document.getElementById('msg').textContent.includes('7 ta')")
            assert page.evaluate("__doc.body") == ["Ўзбекистон Республикаси", "Ўзбекистон шаҳар чой", "ChatGPT ва iPhone"]
            b.close()
    finally:
        srv.shutdown()
