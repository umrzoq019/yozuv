"""The converter on the home page (telegram-bot/public/) runs a copy of the JS library."""
import filecmp
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_web_page_uses_the_current_library():
    for name in ("index.js", "cyrillic-words.js"):
        assert filecmp.cmp(ROOT / "js" / name, ROOT / "telegram-bot" / "public" / "yozuv" / name, shallow=False), \
            f"run: cp js/{name} telegram-bot/public/yozuv/"
