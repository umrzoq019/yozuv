"""Build from a sample of a real Uzbek corpus:

- tests/corpus/words.json: real words with the outputs yozuv gives for them (a test set);
- yozuv/_cyrillic_words.py and js/cyrillic-words.js: Cyrillic spellings that Latin text
  cannot show (апрель, цемент, объект, компьютер), used by to_cyrillic.

Words come from a seeded random sample of the Uzbek Language Corpus on Hugging Face
(Digitaluz/uzbek-language-corpus, ODC-By 1.0). Only single words are stored, never
documents. Both test suites (tests/test_corpus.py and js/test.mjs) read the file.

    python tests/corpus/build.py            # fetch the samples (cached) and rebuild
    python tests/corpus/build.py --sample /path/sample.jsonl --lexicon-sample /path/big.jsonl

The test words come from an 8,000-document sample; the word list from that sample plus a
separate 60,000-document one (other documents), so it covers rarer words.

After changing the conversion rules, rebuild and read the diff of words.json: every
changed line is a behaviour change to confirm or fix.
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import yozuv  # noqa: E402
import yozuv.core  # noqa: E402
from yozuv.core import _WORD, _word_script  # noqa: E402

DATASET = "Digitaluz/uzbek-language-corpus"
ROWS_URL = "https://datasets-server.huggingface.co/rows"
TOTAL_ROWS = 5_637_052
SEED, REQUESTS = 2027, 80          # 80 requests x 100 rows = 8,000 documents (test words)
LEX_SEED, LEX_REQUESTS = 2028, 600 # 60,000 more documents, for the Cyrillic word list only
TOP = 1500                         # most frequent words per script
PER_RULE = 60                      # most frequent words for each spelling rule below
MIN_COUNT = 3

# Words that exercise a particular rule, so rare spellings are covered too.
LATIN_RULES = {
    "oʻ/gʻ": r"[oOgG][ʻ‘’'`]", "sh/ch": r"[sScC][hH]", "tutuq": r"[ʼ]|[^oOgG]['’]",
    "caps": r"^[A-ZʻʼÖĞŞÇ'’]{2,}$", "2027 letters": r"[öğşçÖĞŞÇ]", "ye/yo/yu/ya": r"[yY][eouaEOUA]",
}
CYRILLIC_RULES = {
    "е": r"[еЕ]", "ц": r"[цЦ]", "ъ": r"[ъЪ]", "ь": r"[ьЬ]", "ё/ю/я": r"[ёюяЁЮЯ]",
    "ў/қ/ғ/ҳ": r"[ўқғҳЎҚҒҲ]", "сҳ": r"[сС][ҳҲ]", "caps": r"^[А-ЯЁЎҚҒҲ]{2,}$",
}


def fetch(path: Path, seed: int = SEED, requests: int = REQUESTS) -> None:
    rng = random.Random(seed)
    offsets = sorted(rng.randrange(0, TOTAL_ROWS - 100) for _ in range(requests))
    with path.open("w", encoding="utf-8") as f:
        for i, off in enumerate(offsets, 1):
            q = urllib.parse.urlencode({"dataset": DATASET, "config": "default", "split": "train",
                                        "offset": off, "length": 100})
            for attempt in range(5):
                try:
                    with urllib.request.urlopen(f"{ROWS_URL}?{q}", timeout=60) as r:
                        rows = json.load(r)["rows"]
                    break
                except Exception as e:  # network hiccup or rate limit: wait and retry
                    print(f"retry {off}: {e}", file=sys.stderr)
                    time.sleep(5 * (attempt + 1))
            else:
                raise SystemExit(f"could not fetch rows at offset {off}")
            for row in rows:
                r = row["row"]
                f.write(json.dumps({"id": r["id"], "script": r["script"], "text": r["text"]}, ensure_ascii=False) + "\n")
            print(f"{i}/{requests}", file=sys.stderr)
            time.sleep(0.5)


def count_words(path: Path) -> tuple[collections.Counter, collections.Counter]:
    lat, cyr = collections.Counter(), collections.Counter()
    for line in path.open(encoding="utf-8"):
        text = unicodedata.normalize("NFC", json.loads(line)["text"])
        for w in _WORD.findall(text):
            script = _word_script(w)
            (lat if script == "latin" else cyr if script == "cyrillic" else collections.Counter())[w] += 1
    return lat, cyr


def pick(counts: collections.Counter, rules: dict[str, str]) -> list[str]:
    common = [w for w, n in counts.most_common() if n >= MIN_COUNT]
    chosen = dict.fromkeys(common[:TOP])
    for pattern in rules.values():
        rx = re.compile(pattern)
        for w in [w for w in common if rx.search(w) and w not in chosen][:PER_RULE]:
            chosen[w] = None
    return sorted(chosen, key=lambda w: (-counts[w], w))


LEX_MIN = 3        # times the Cyrillic spelling must occur
LEX_MAJORITY = 1.5 # ... and how much more often than the plain letter-by-letter spelling
LEX_FOREIGN = 4    # for words kept as written in Latin (PhD, sath): Cyrillic used at least 1/4 as often
# Chosen on held-out documents (build on half the corpus sample, measure on the other half):
# majority 3 -> 99.683% of Cyrillic words round-trip exactly, 2 -> 99.705%, 1.5 -> 99.715%.


def cyrillic_words(lat: collections.Counter, cyr: collections.Counter) -> dict[str, str]:
    """2027-alphabet word -> Cyrillic spelling, for words the letter rules get wrong.

    Kept only when the spelling clearly dominates other irregular spellings, is used more often
    than the plain letter-by-letter one (июнь over июн), the Latin form is used in Latin texts,
    and the word has no Russian-only letters. A word that otherwise stays as written in Latin
    (sath, PhD) needs its Cyrillic spelling to be common next to the Latin one: сатҳ is, ПҲД is not.
    """
    latin_forms = collections.Counter()
    for w, n in lat.items():
        latin_forms[yozuv.to_new(w).lower()] += n
    cyr_lower = collections.Counter()
    for w, n in cyr.items():
        cyr_lower[w.lower()] += n
    cand: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for w, n in cyr_lower.items():
        if set(w) & set("ыщ") or len(w) < 3:
            continue
        key = yozuv.to_new(w)
        if yozuv.to_cyrillic(key) != w:
            cand[key][w] += n
    lex = {}
    for key, spellings in cand.items():
        (best, n), total = spellings.most_common(1)[0], sum(spellings.values())
        if not (n >= LEX_MIN and n >= 0.9 * total and n > LEX_MAJORITY * cyr_lower[yozuv.to_cyrillic(key)]
                and latin_forms[key]):
            continue
        if yozuv.core._looks_foreign(key) and n * LEX_FOREIGN < latin_forms[key]:
            continue
        lex[key] = best
    return dict(sorted(lex.items()))


def write_cyrillic_words(lex: dict[str, str]) -> None:
    body = json.dumps(lex, ensure_ascii=False, indent=0).replace("\n", "")
    note = ("Cyrillic spellings the letter rules cannot recover (soft sign, ц, ъ), from the Uzbek Language "
            "Corpus (ODC-By 1.0). Generated by tests/corpus/build.py: do not edit.")
    root = HERE.parents[1]
    (root / "yozuv" / "_cyrillic_words.py").write_text(f'"""{note}"""\nWORDS = {body}\n', encoding="utf-8")
    (root / "js" / "cyrillic-words.js").write_text(f"// {note}\nexport default {body};\n", encoding="utf-8")


def row(word: str) -> list[str]:
    return [word, yozuv.to_new(word), yozuv.to_latin(word), yozuv.to_cyrillic(word)]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sample", type=Path, default=HERE / ".sample.jsonl", help="cached corpus sample (not committed)")
    ap.add_argument("--lexicon-sample", type=Path, default=HERE / ".lexicon-sample.jsonl",
                    help="larger cached sample for the Cyrillic word list (not committed)")
    args = ap.parse_args()
    if not args.sample.exists():
        fetch(args.sample)
    if not args.lexicon_sample.exists():
        fetch(args.lexicon_sample, LEX_SEED, LEX_REQUESTS)
    lat, cyr = count_words(args.sample)
    lex_lat, lex_cyr = count_words(args.lexicon_sample)
    lex_lat.update(lat)
    lex_cyr.update(cyr)
    # The word list is chosen with the plain letter rules, then loaded for the test rows,
    # so words.json records what the library really returns.
    yozuv.core.CYRILLIC_WORDS.clear()
    lex = cyrillic_words(lex_lat, lex_cyr)
    write_cyrillic_words(lex)
    yozuv.core.CYRILLIC_WORDS.update(lex)
    print(f"yozuv/_cyrillic_words.py, js/cyrillic-words.js: {len(lex)} words")
    data = {
        "_source": (f"Words from a seeded random sample ({REQUESTS * 100} documents) of the Uzbek Language Corpus, "
                    f"https://huggingface.co/datasets/{DATASET}, licensed under ODC-By 1.0. "
                    "Columns: word, to_new, to_latin, to_cyrillic. Rebuild with tests/corpus/build.py."),
        "latin": [row(w) for w in pick(lat, LATIN_RULES)],
        "cyrillic": [row(w) for w in pick(cyr, CYRILLIC_RULES)],
    }
    out = HERE / "words.json"
    with out.open("w", encoding="utf-8") as f:
        f.write("{\n")
        f.write(f'  "_source": {json.dumps(data["_source"], ensure_ascii=False)},\n')
        for key in ("latin", "cyrillic"):
            body = ",\n".join("    " + json.dumps(r, ensure_ascii=False) for r in data[key])
            f.write(f'  "{key}": [\n{body}\n  ]' + (",\n" if key == "latin" else "\n"))
        f.write("}\n")
    print(f"{out}: {len(data['latin'])} Latin and {len(data['cyrillic'])} Cyrillic words")

if __name__ == "__main__":
    main()
