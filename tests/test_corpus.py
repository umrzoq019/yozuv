"""Real-world words from the Uzbek Language Corpus (see tests/corpus/build.py).

js/test.mjs reads the same file, so both packages must give exactly these outputs.
"""
import json
import re
from pathlib import Path

import pytest

import yozuv
from yozuv.core import APOSTROPHES, CYRILLIC_WORDS, TURNED_COMMA, TUTUQ

ROOT = Path(__file__).resolve().parents[1]
DATA = json.loads((ROOT / "tests" / "corpus" / "words.json").read_text(encoding="utf-8"))
ROWS = DATA["latin"] + DATA["cyrillic"]
AP = re.escape(APOSTROPHES)


def test_corpus_is_large():
    assert len(DATA["latin"]) > 1000 and len(DATA["cyrillic"]) > 1000


@pytest.mark.parametrize("func,col", [(yozuv.to_new, 1), (yozuv.to_latin, 2), (yozuv.to_cyrillic, 3)],
                         ids=["to_new", "to_latin", "to_cyrillic"])
def test_outputs_match_snapshot(func, col):
    wrong = [(r[0], func(r[0]), r[col]) for r in ROWS if func(r[0]) != r[col]]
    assert not wrong, f"{len(wrong)} words changed, first: {wrong[:5]} (rebuild with tests/corpus/build.py if intended)"


def test_to_new_is_idempotent():
    wrong = [r[0] for r in ROWS if yozuv.to_new(r[1]) != r[1]]
    assert not wrong, wrong[:10]


def _canonical_1995(word):
    """How a 1995-alphabet word comes back: oʻ gʻ with ʻ, every other apostrophe as ʼ."""
    word = re.sub(rf"([oOgG])[{AP.replace(TUTUQ, '')}](?=.)", lambda m: m.group(1) + TURNED_COMMA, word)
    return re.sub(rf"[{AP}]", lambda m: m.group(0) if m.group(0) == TURNED_COMMA else TUTUQ, word)


def test_latin_round_trip():
    # Case may differ in abbreviations (AQSh -> AQŞ -> AQSH): both spellings are in use.
    # Words already using ç ş ö ğ (Erdoğan, Fenerbahçe) are read as the 2027 alphabet.
    wrong = [(r[0], r[2]) for r in DATA["latin"] if not re.search("[çşöğÇŞÖĞ]", r[0])
             and yozuv.to_latin(r[1]).lower() != _canonical_1995(r[0]).lower()]
    assert not wrong, wrong[:10]


def test_cyrillic_words_keep_their_search_key():
    # Cyrillic -> Latin -> Cyrillic may lose ь or ц, but must still find the same word.
    wrong = [(r[0], r[3]) for r in DATA["cyrillic"] if yozuv.search_key(r[3]) != yozuv.search_key(r[0])]
    assert not wrong, wrong[:10]


def test_js_ships_the_same_word_list():
    js = (ROOT / "js" / "cyrillic-words.js").read_text(encoding="utf-8")
    body = js[js.index("export default ") + len("export default "):].rstrip().rstrip(";")
    assert json.loads(body) == CYRILLIC_WORDS
