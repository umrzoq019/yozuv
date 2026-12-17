"""Command line: yozuv {new,latin,cyrillic,check} [FILE ...] [-o OUT] [--keep WORD ...]

Reads stdin when no file is given. .docx files keep their formatting (pip install yozuv[docx]).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .core import check, convert


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="yozuv", description="Uzbek Cyrillic / 1995 Latin / 2027 alphabet converter")
    p.add_argument("target", choices=["new", "latin", "cyrillic", "check"])
    p.add_argument("files", nargs="*")
    p.add_argument("-o", "--out", help="output file (one input) or folder (several inputs)")
    p.add_argument("--keep", nargs="*", default=[], help="words to leave unchanged (brand names, foreign words)")
    a = p.parse_args(argv)

    if not a.files:
        text = sys.stdin.read()
        if a.target == "check":
            for i in check(text):
                print(f"{i.start}-{i.end}\t{i.kind}\t{text[i.start:i.end]}\t-> {i.suggestion or ''}")
            return 0
        sys.stdout.write(convert(text, a.target, a.keep).text)
        return 0

    for f in a.files:
        path = Path(f)
        if a.target == "check":
            text = path.read_text(encoding="utf-8")
            for i in check(text):
                print(f"{path}:{i.start}\t{i.kind}\t{text[i.start:i.end]}\t-> {i.suggestion or ''}")
            continue
        if a.out and len(a.files) > 1:
            Path(a.out).mkdir(parents=True, exist_ok=True)
            dst = Path(a.out) / path.name
        elif a.out:
            dst = Path(a.out)
        else:
            dst = path.with_name(f"{path.stem}.{a.target}{path.suffix}")
        if path.suffix.lower() == ".docx":
            from .docx import convert_docx
            n = convert_docx(str(path), str(dst), a.target, a.keep)
            print(f"{path} -> {dst} ({n} runs changed)")
        else:
            res = convert(path.read_text(encoding="utf-8"), a.target, a.keep)
            dst.write_text(res.text, encoding="utf-8")
            print(f"{path} -> {dst} ({len(res.issues)} issues to review)")
            for i in res.issues:
                print(f"  {i.start}\t{i.kind}\t{i.message}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
