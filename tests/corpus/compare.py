"""Compare yozuv with other open-source Uzbek converters on the same text.

    pip install alifbo UzTransliterator
    python tests/corpus/compare.py

1. Round trip: Cyrillic documents from the Uzbek Language Corpus are converted to Latin
   and back by each library, and the Cyrillic words that come back exactly are counted.
   The documents are a fresh random sample (a different seed from the samples yozuv's
   word list was learned from), so yozuv is not tested on text it was built from.
2. Known spellings: 70 words whose correct form follows the 1995 spelling rules.

The sample is cached in tests/corpus/.compare-sample.jsonl (about 30 MB, not committed).
Pass --exclude with the corpus samples used by build.py to drop any document they share.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.path.insert(0, str(HERE))
import yozuv  # noqa: E402
from build import fetch  # noqa: E402

SEED, REQUESTS = 2031, 30          # 3,000 documents, about half of them Cyrillic

try:
    import alifbo
    from UzTransliterator import UzTransliterator
except ImportError:
    raise SystemExit("Install the other libraries first: pip install alifbo UzTransliterator")

_uzt = UzTransliterator()

# name: (Cyrillic -> 1995 Latin, 1995 Latin -> Cyrillic, Cyrillic -> new alphabet or None)
# alifbo converts Cyrillic to and from the new alphabet; yozuv maps its output to 1995 Latin and back.
TOOLS = {
    "yozuv": (yozuv.to_latin, yozuv.to_cyrillic, yozuv.to_new),
    "alifbo": (lambda t: yozuv.to_latin(alifbo.from_cyrillic(t).text),
               lambda t: alifbo.to_cyrillic(yozuv.to_new(t)).text,
               lambda t: alifbo.from_cyrillic(t).text),
    "UzTransliterator": (lambda t: _uzt.transliterate(t, "cyr", "lat"),
                         lambda t: _uzt.transliterate(t, "lat", "cyr"), None),
}
ROUND_TRIP = {  # how each library is meant to be used for a round trip
    "yozuv": (yozuv.to_new, yozuv.to_cyrillic),
    "alifbo": (lambda t: alifbo.from_cyrillic(t).text, lambda t: alifbo.to_cyrillic(t).text),
    "UzTransliterator": TOOLS["UzTransliterator"][:2],
}

CYRILLIC_TO_LATIN = [
    ("Ўзбекистон", "Oʻzbekiston"), ("ЎЗБЕКИСТОН", "OʻZBEKISTON"), ("ғалаба", "gʻalaba"), ("шаҳар", "shahar"),
    ("ШАҲАР", "SHAHAR"), ("Шаҳло", "Shahlo"), ("чой", "choy"), ("тонг", "tong"), ("секин", "sekin"),
    ("машҳур", "mashhur"), ("Исҳоқ", "Isʼhoq"), ("маъно", "maʼno"), ("таълим", "taʼlim"), ("эълон", "eʼlon"),
    ("мўъжиза", "moʻjiza"), ("ер", "yer"), ("ёз", "yoz"), ("юлдуз", "yulduz"), ("Евро", "Yevro"),
    ("поезд", "poyezd"), ("объект", "obyekt"), ("съезд", "syezd"), ("премьер", "premyer"),
    ("компьютер", "kompyuter"), ("июнь", "iyun"), ("район", "rayon"), ("цемент", "sement"),
    ("лицей", "litsey"), ("полиция", "politsiya"), ("концерт", "konsert"),
]
LATIN_TO_CYRILLIC = [
    ("oʻzbek", "ўзбек"), ("koʻp", "кўп"), ("gʻalaba", "ғалаба"), ("shahar", "шаҳар"), ("Shahar", "Шаҳар"),
    ("SHAHAR", "ШАҲАР"), ("Toshkent", "Тошкент"), ("mashhur", "машҳур"), ("Isʼhoq", "Исҳоқ"), ("maʼno", "маъно"),
    ("taʼlim", "таълим"), ("yer", "ер"), ("yoz", "ёз"), ("yulduz", "юлдуз"), ("ekran", "экран"),
    ("eshik", "эшик"), ("telefon", "телефон"), ("mayda", "майда"), ("poyezd", "поезд"), ("obyekt", "объект"),
    ("premyer", "премьер"), ("kompyuter", "компьютер"), ("iyun", "июнь"), ("rayon", "район"),
    ("sement", "цемент"), ("litsey", "лицей"), ("konsert", "концерт"), ("sirk", "цирк"),
    ("iPhone", "iPhone"), ("Microsoft", "Microsoft"),
]
CYRILLIC_TO_NEW = [
    ("Ўзбекистон", "Özbekiston"), ("ғалаба", "ğalaba"), ("шаҳар", "şahar"), ("ШАҲАР", "ŞAHAR"),
    ("Шаҳло", "Şahlo"), ("чой", "çoy"), ("машҳур", "maşhur"), ("маъно", "maʼno"), ("юлдуз", "yulduz"),
    ("цемент", "sement"),
]

_APOSTROPHES = str.maketrans({"'": "ʼ", "’": "ʼ", "‘": "ʻ", "`": "ʻ"})
_CYR_WORD = re.compile(r"[А-Яа-яЁёЎўҚқҒғҲҳ]+")


def same_latin(a: str, b: str) -> bool:
    """Equal up to which apostrophe was typed (Oʻ, O‘ and O' are the same letter)."""
    fold = lambda s: s.translate(_APOSTROPHES).replace("ʻ", "ʼ")
    return fold(a) == fold(b)


def known_spellings() -> None:
    print(f"Known spellings ({len(CYRILLIC_TO_LATIN)} + {len(LATIN_TO_CYRILLIC)} + {len(CYRILLIC_TO_NEW)} words)\n")
    for name, (c2l, l2c, c2n) in TOOLS.items():
        old = [(a, c2l(a), b) for a, b in CYRILLIC_TO_LATIN if not same_latin(c2l(a), b)]
        old += [(a, l2c(a), b) for a, b in LATIN_TO_CYRILLIC if l2c(a) != b]
        total = len(CYRILLIC_TO_LATIN) + len(LATIN_TO_CYRILLIC)
        new, misses = "not supported", list(old)
        if c2n:
            bad = [(a, c2n(a), b) for a, b in CYRILLIC_TO_NEW if c2n(a) != b]
            new = f"{len(CYRILLIC_TO_NEW) - len(bad)}/{len(CYRILLIC_TO_NEW)}"
            misses += bad
        print(f"  {name:17} 1995 alphabet {total - len(old)}/{total}, new alphabet {new}")
        for a, got, want in misses:
            print(f"      {a} → {got}  (should be {want})")
    print()


def round_trip(sample: Path, exclude: list[Path]) -> None:
    skip = {json.loads(line)["id"] for p in exclude for line in p.open(encoding="utf-8")}
    docs = [unicodedata.normalize("NFC", d["text"]) for d in map(json.loads, sample.open(encoding="utf-8"))
            if d["script"] == "Cyrillic" and d["id"] not in skip]
    words = sum(len(_CYR_WORD.findall(d)) for d in docs)
    chars = sum(map(len, docs))
    print(f"Round trip Cyrillic → Latin → Cyrillic: {len(docs):,} documents, {words:,} Cyrillic words\n")
    print(f"  {'':17} {'words back exactly':>19} {'wrong per 1,000':>16} {'crashes':>8} {'M chars/s':>10}")
    for name, (forth, back) in ROUND_TRIP.items():
        ok = crashes = 0
        start = time.perf_counter()
        for d in docs:
            a = _CYR_WORD.findall(d)
            try:
                b = _CYR_WORD.findall(back(forth(d)))
            except Exception:
                crashes += 1
                continue
            if len(a) == len(b):
                ok += sum(x == y for x, y in zip(a, b))
            else:
                ok += sum(m.size for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
        secs = time.perf_counter() - start
        print(f"  {name:17} {100 * ok / words:18.2f}% {1000 * (words - ok) / words:16.1f} {crashes:8} {chars / secs / 1e6:10.2f}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=Path, default=HERE / ".compare-sample.jsonl")
    ap.add_argument("--exclude", type=Path, nargs="*", default=[],
                    help="corpus samples whose documents to leave out (those build.py learned from)")
    args = ap.parse_args()
    known_spellings()
    if not args.sample.exists():
        print(f"Fetching {REQUESTS * 100:,} documents to {args.sample} ...", file=sys.stderr)
        fetch(args.sample, SEED, REQUESTS)
    round_trip(args.sample, args.exclude)


if __name__ == "__main__":
    main()
