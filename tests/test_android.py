"""The Android keyboard's Java converter gives the same results as the Python library (needs javac)."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import yozuv
from yozuv._brands import BRANDS

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "android" / "app" / "src"
CYR = re.compile("[\u0400-\u04ff]")


def test_brands_match_the_library():
    java = (SRC / "main/java/uz/yozuv/keyboard/Converter.java").read_text(encoding="utf-8")
    listed = set(re.findall(r'"([a-z0-9]+)"', java.split("new String[]{", 1)[1].split("}", 1)[0]))
    assert listed == set(BRANDS)


@pytest.fixture(scope="module")
def java(tmp_path_factory):
    if not shutil.which("javac"):
        pytest.skip("needs a JDK")
    out = tmp_path_factory.mktemp("classes")
    subprocess.run(["javac", "-encoding", "UTF-8", "-d", str(out),
                    str(SRC / "main/java/uz/yozuv/keyboard/Converter.java"),
                    str(SRC / "test/java/uz/yozuv/keyboard/ConverterCli.java")], check=True)
    def run(lines):
        r = subprocess.run(["java", "-cp", str(out), "uz.yozuv.keyboard.ConverterCli"], input="\n".join(lines) + "\n",
                           capture_output=True, text=True, encoding="utf-8", check=True)
        return r.stdout.split("\n")[: len(lines)]
    return run


def test_keyboard_backspace_and_retyping_rules(tmp_path):
    if not shutil.which("javac"):
        pytest.skip("needs a JDK")
    files = [SRC / "main/java/uz/yozuv/keyboard" / f for f in ("Converter.java", "AutoCorrect.java")]
    files.append(SRC / "test/java/uz/yozuv/keyboard/AutoCorrectCheck.java")
    subprocess.run(["javac", "-encoding", "UTF-8", "-d", str(tmp_path), *map(str, files)], check=True)
    subprocess.run(["java", "-cp", str(tmp_path), "uz.yozuv.keyboard.AutoCorrectCheck"], check=True)


def test_every_keyboard_has_the_same_certain_words():
    def stems(path):
        return re.search(r'SURE[^=]*= "([^"]+)"', (ROOT / path).read_text(encoding="utf-8")).group(1)
    ext = stems("extension/autotype.js")
    assert ext == stems("app/src-tauri/js/autofix.js") == stems("android/app/src/main/java/uz/yozuv/keyboard/AutoCorrect.java")


def latin_cases():
    v = json.loads((ROOT / "tests" / "vectors.json").read_text(encoding="utf-8"))
    cases = [src for src, _ in v["to_new"] if not CYR.search(src) and "\n" not in src]
    words = json.loads((ROOT / "tests" / "corpus" / "words.json").read_text(encoding="utf-8"))
    cases += [row[0] for row in words["latin"] if not CYR.search(row[0])]
    return cases


def test_java_matches_python_on_every_latin_case(java):
    cases = latin_cases()
    got = java(cases)
    wrong = [(c, g, yozuv.to_new(c)) for c, g in zip(cases, got) if g != yozuv.to_new(c)]
    assert len(cases) > 1000 and not wrong, wrong[:20]
