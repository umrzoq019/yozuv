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
