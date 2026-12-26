#!/usr/bin/env python3
"""Reproducible offline benchmark for yozuv using only repo-local fixtures.

Runs against:
  - tests/vectors.json        (hand-curated conversion vectors)
  - tests/corpus/words.json   (frequent words from the Uzbek Language Corpus, ODC-By 1.0)

Measures exact match rate, token-level diff count, round-trip stability %, throughput
(chars/sec), and top recurring failure patterns. No network access or external packages.

Usage:
  python benchmarks/run.py
  python benchmarks/run.py --json
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import yozuv  # noqa: E402


def _diff_pattern(src: str, got: str) -> str:
    """Classify a Cyrillic round-trip mismatch purely from the observed strings."""
    sc = Counter(src)
    gc = Counter(got)
    if sc["ь"] > gc["ь"]:
        return "dropped soft sign (ь)"
    if gc["ь"] > sc["ь"]:
        return "inserted soft sign (ь)"
    if sc["ъ"] != gc["ъ"]:
        return "hard sign (ъ) mismatch"
    if sc["ц"] != gc["ц"]:
        return "ц ↔ с ambiguity"
    if sc["е"] != gc["е"] or sc["э"] != gc["э"]:
        return "е ↔ э mismatch"
    return "other orthographic drift"


def _eval_pairs(pairs: list[list[str]], fn) -> tuple[int, int, int]:
    """Return (exact_matches, total, token_diffs)."""
    exact = 0
    token_diffs = 0
    for src, want in pairs:
        got = fn(src)
        if got == want:
            exact += 1
        else:
            src_toks = want.split()
            got_toks = got.split()
            if len(src_toks) == len(got_toks):
                token_diffs += sum(1 for a, b in zip(src_toks, got_toks) if a != b)
            else:
                token_diffs += max(len(src_toks), len(got_toks), 1)
    return exact, len(pairs), token_diffs


def _measure_throughput(text: str, runs: int = 5) -> float:
    best_rate = 0.0
    for _ in range(runs):
        t0 = time.perf_counter()
        yozuv.to_new(text)
        dt = time.perf_counter() - t0
        if dt > 0:
            best_rate = max(best_rate, len(text) / dt)
    return best_rate


def run_benchmark(repeat: int = 10) -> dict:
    vectors = json.loads((ROOT / "tests" / "vectors.json").read_text(encoding="utf-8"))
    corpus = json.loads((ROOT / "tests" / "corpus" / "words.json").read_text(encoding="utf-8"))

    # 1. Ground-truth vectors
    vec_results = {}
    for key, fn in (
        ("to_new", yozuv.to_new),
        ("to_latin", yozuv.to_latin),
        ("to_cyrillic", yozuv.to_cyrillic),
    ):
        exact, total, tdiff = _eval_pairs(vectors[key], fn)
        vec_results[key] = {
            "exact": exact,
            "total": total,
            "rate_pct": round(100.0 * exact / total, 2) if total else 100.0,
            "token_diffs": tdiff,
        }

    # 2. Multi-step round-trip stability on corpus Cyrillic words (Cyr -> 1995 -> 2027 -> Cyr)
    cyr_words = [r[0] for r in corpus["cyrillic"]]
    lat_words = [r[0] for r in corpus["latin"]]
    cyr_exact = 0
    cyr_diffs: list[dict] = []
    pattern_counts: Counter[str] = Counter()
    for w in cyr_words:
        lat = yozuv.to_latin(w)
        new = yozuv.to_new(lat)
        back = yozuv.to_cyrillic(new)
        if back == w:
            cyr_exact += 1
        else:
            pat = _diff_pattern(w, back)
            pattern_counts[pat] += 1
            cyr_diffs.append({"src": w, "latin": lat, "new": new, "back": back, "pattern": pat})

    # 3. Latin -> 2027 -> 1995 stability and idempotency of to_new across all corpus words
    all_words = cyr_words + lat_words
    idem_exact = sum(1 for w in all_words if yozuv.to_new(yozuv.to_new(w)) == yozuv.to_new(w))

    lat_rt_exact = 0
    lat_rt_diffs = 0
    for w in lat_words:
        new = yozuv.to_new(w)
        back = yozuv.to_latin(new)
        # Only count words that were already in canonical 1995 Latin (same normalized apostrophes)
        if yozuv.to_latin(w) == w:
            if back == w:
                lat_rt_exact += 1
            else:
                lat_rt_diffs += 1
    lat_rt_total = lat_rt_exact + lat_rt_diffs

    # 4. Throughput on real corpus text (mixed Cyrillic and Latin paragraphs)
    cyr_doc = (" ".join(cyr_words) + "\n") * repeat
    lat_doc = (" ".join(lat_words) + "\n") * repeat
    cyr_cps = _measure_throughput(cyr_doc)
    lat_cps = _measure_throughput(lat_doc)

    top_patterns = [
        {"pattern": pat, "count": cnt, "examples": [d for d in cyr_diffs if d["pattern"] == pat][:3]}
        for pat, cnt in pattern_counts.most_common(5)
    ]

    return {
        "yozuv_version": yozuv.__version__,
        "python": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "vectors": vec_results,
        "corpus": {
            "cyrillic_words": len(cyr_words),
            "latin_words": len(lat_words),
            "cyr_roundtrip_exact": cyr_exact,
            "cyr_roundtrip_pct": round(100.0 * cyr_exact / len(cyr_words), 2) if cyr_words else 100.0,
            "cyr_roundtrip_diffs": len(cyr_diffs),
            "lat_roundtrip_exact": lat_rt_exact,
            "lat_roundtrip_total": lat_rt_total,
            "lat_roundtrip_pct": round(100.0 * lat_rt_exact / lat_rt_total, 2) if lat_rt_total else 100.0,
            "to_new_idempotent_exact": idem_exact,
            "to_new_idempotent_total": len(all_words),
            "to_new_idempotent_pct": round(100.0 * idem_exact / len(all_words), 2) if all_words else 100.0,
        },
        "throughput": {
            "cyrillic_chars": len(cyr_doc),
            "cyrillic_chars_per_sec": round(cyr_cps),
            "latin_chars": len(lat_doc),
            "latin_chars_per_sec": round(lat_cps),
        },
        "top_failure_patterns": top_patterns,
    }


def format_markdown(res: dict) -> str:
    v = res["vectors"]
    c = res["corpus"]
    t = res["throughput"]
    lines = [
        f"### yozuv {res['yozuv_version']} benchmark (Python {res['python']})",
        "",
        "| Metric | Result | Token diffs |",
        "|---|---|---|",
        f"| Vectors `to_new` | {v['to_new']['exact']}/{v['to_new']['total']} ({v['to_new']['rate_pct']:.2f}%) | {v['to_new']['token_diffs']} |",
        f"| Vectors `to_latin` | {v['to_latin']['exact']}/{v['to_latin']['total']} ({v['to_latin']['rate_pct']:.2f}%) | {v['to_latin']['token_diffs']} |",
        f"| Vectors `to_cyrillic` | {v['to_cyrillic']['exact']}/{v['to_cyrillic']['total']} ({v['to_cyrillic']['rate_pct']:.2f}%) | {v['to_cyrillic']['token_diffs']} |",
        f"| Corpus round-trip (`Cyr → 1995 → 2027 → Cyr`) | {c['cyr_roundtrip_exact']}/{c['cyrillic_words']} ({c['cyr_roundtrip_pct']:.2f}%) | {c['cyr_roundtrip_diffs']} |",
        f"| Corpus canonical 1995 Latin (`1995 → 2027 → 1995`) | {c['lat_roundtrip_exact']}/{c['lat_roundtrip_total']} ({c['lat_roundtrip_pct']:.2f}%) | {c['lat_roundtrip_total'] - c['lat_roundtrip_exact']} |",
        f"| Corpus `to_new` idempotency | {c['to_new_idempotent_exact']}/{c['to_new_idempotent_total']} ({c['to_new_idempotent_pct']:.2f}%) | {c['to_new_idempotent_total'] - c['to_new_idempotent_exact']} |",
        f"| Throughput `to_new` (Cyrillic, {t['cyrillic_chars']:,} chars) | {t['cyrillic_chars_per_sec']:,} chars/sec | — |",
        f"| Throughput `to_new` (Latin, {t['latin_chars']:,} chars) | {t['latin_chars_per_sec']:,} chars/sec | — |",
    ]
    if res["top_failure_patterns"]:
        lines.extend(["", "Top recurring Cyrillic round-trip drift patterns:"])
        for item in res["top_failure_patterns"]:
            ex = ", ".join(f"`{e['src']}` → `{e['back']}`" for e in item["examples"])
            lines.append(f"- **{item['pattern']}** ({item['count']}): {ex}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Reproducible offline benchmark for yozuv")
    p.add_argument("--repeat", type=int, default=10, help="corpus repetitions for throughput timing (default: 10)")
    p.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = p.parse_args(argv)
    if args.repeat < 1:
        p.error("--repeat must be >= 1")
    res = run_benchmark(repeat=args.repeat)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(format_markdown(res))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
