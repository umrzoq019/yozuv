"""Static checks for the browser extension (extension/). The browser test drives it for real."""
import filecmp
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / "extension"
MANIFEST = json.loads((EXT / "manifest.json").read_text(encoding="utf-8"))
LOCALES = {d.name: json.loads((d / "messages.json").read_text(encoding="utf-8")) for d in (EXT / "_locales").iterdir()}


def test_extension_uses_the_current_library():
    for name in ("index.js", "cyrillic-words.js", "brands.js"):
        assert filecmp.cmp(ROOT / "js" / name, EXT / "lib" / name, shallow=False), f"run: cp js/{name} extension/lib/"


def test_version_matches_the_packages():
    assert MANIFEST["version"] == json.loads((ROOT / "js" / "package.json").read_text())["version"]


def test_every_referenced_file_exists():
    paths = list(MANIFEST["icons"].values()) + list(MANIFEST["action"]["default_icon"].values())
    paths += [MANIFEST["action"]["default_popup"], MANIFEST["background"]["service_worker"], "page.js", "popup.js", "autotype.js"]
    for p in paths:
        assert (EXT / p).is_file(), p


def test_locales_have_the_same_messages_and_fit_store_limits():
    keys = set(LOCALES["uz"])
    used = set(re.findall(r"__MSG_(\w+)__", json.dumps(MANIFEST)))
    for f in ("popup.html", "popup.js", "background.js"):
        for groups in re.findall(r'data-i18n(?:-placeholder)?="(\w+)"|t\("(\w+)"\)', (EXT / f).read_text()):
            used |= {k for k in groups if k}
    assert MANIFEST["default_locale"] in LOCALES
    for lang, msgs in LOCALES.items():
        assert set(msgs) == keys, lang
        assert len(msgs["extName"]["message"]) <= 75 and len(msgs["extDesc"]["message"]) <= 132, lang
    assert used <= keys, used - keys


def test_asks_only_for_narrow_permissions():
    assert set(MANIFEST["permissions"]) == {"contextMenus", "scripting", "activeTab", "storage"}
    assert "host_permissions" not in MANIFEST
    # all-sites access only for the as-you-type mode, asked for when the user turns it on
    assert MANIFEST["optional_host_permissions"] == ["<all_urls>"]
