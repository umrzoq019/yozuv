"""The converter on the home page (telegram-bot/public/) runs a copy of the JS library."""
import filecmp
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_web_page_uses_the_current_library():
    for name in ("index.js", "cyrillic-words.js", "brands.js"):
        assert filecmp.cmp(ROOT / "js" / name, ROOT / "telegram-bot" / "public" / "yozuv" / name, shallow=False), \
            f"run: cp js/{name} telegram-bot/public/yozuv/"


def test_offline_cache_lists_every_library_file():
    sw = (ROOT / "telegram-bot" / "public" / "sw.js").read_text(encoding="utf-8")
    for f in (ROOT / "telegram-bot" / "public" / "yozuv").glob("*.js"):
        assert f"/yozuv/{f.name}" in sw, f"add /yozuv/{f.name} to FILES in sw.js and raise CACHE"


def test_server_runs_the_current_library():
    """The bot, API and MCP server use a copy, so a deploy never waits for a release on PyPI."""
    root = Path(__file__).resolve().parents[1]
    source = {p.name: p.read_bytes() for p in (root / "yozuv").glob("*.py")}
    copy = {p.name: p.read_bytes() for p in (root / "telegram-bot" / "yozuv").glob("*.py")}
    assert copy == source, "run: cp yozuv/*.py telegram-bot/yozuv/"
