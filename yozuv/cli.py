"""Command line: yozuv {new,latin,cyrillic,check} [FILE ...] [-o OUT] [--keep WORD ...] [--fail] [--json]

Reads stdin when no file is given. .docx, .pptx and .xlsx files keep their formatting (pip install "yozuv[docx]", "yozuv[pptx]" or "yozuv[xlsx]").
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import __version__
from .core import Issue, check, convert
from .core import normalize_chat


def _line_col(text: str, pos: int) -> tuple[int, int]:
    line = text.count("\n", 0, pos) + 1
    last_nl = text.rfind("\n", 0, pos)
    return line, pos - last_nl


def _issue_dict(text: str, issue: Issue, file: str | None = None) -> dict:
    line, col = _line_col(text, issue.start)
    item: dict = {"file": file} if file is not None else {}
    item.update({
        "line": line,
        "col": col,
        "start": issue.start,
        "end": issue.end,
        "kind": issue.kind,
        "word": text[issue.start:issue.end],
        "message": issue.message,
        "suggestion": issue.suggestion,
    })
    return item


def _is_dir_target(out: str) -> bool:
    return out.endswith(("/", "\\")) or Path(out).is_dir()


def _output_path(src: Path, target: str, out: str | None, total: int) -> Path:
    if not out:
        return src.with_name(f"{src.stem}.{target}{src.suffix}")
    if total > 1 or _is_dir_target(out):
        return Path(out) / src.name
    return Path(out)


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="yozuv",
        usage="%(prog)s [-h] [-o OUT] [--keep [WORD ...]] [--chat] [--fail] [--json] [-V] {new,latin,cyrillic,check} [files ...]",
        description="Uzbek Cyrillic / 1995 Latin / 2027 alphabet converter",
        epilog="files: input files (reads stdin when omitted)",
    )
    p.add_argument("target", choices=("new", "latin", "cyrillic", "check"))
    p.add_argument("-o", "--out", help="output file (one input) or folder (several inputs)")
    p.add_argument(
        "--keep",
        action="extend",
        nargs="*",
        default=[],
        metavar="WORD",
        help="words to leave unchanged (put files before --keep, or use --keep=a,b)",
    )
    p.add_argument("--chat", action="store_true", help="normalize informal Uzbek chat spellings before converting")
    p.add_argument("--sheet-names", action="store_true", help=".xlsx: also convert sheet names no formula refers to")
    p.add_argument("--fail", action="store_true", help="exit 1 when check finds any issues")
    p.add_argument("--json", action="store_true", help="emit JSON output")
    p.add_argument("-V", "--version", action="version", version=f"%(prog)s {__version__}")
    raw_argv = list(sys.argv[1:] if argv is None else argv)
    after_dd: list[str] = []
    if "--" in raw_argv:
        idx = raw_argv.index("--")
        raw_argv, after_dd = raw_argv[:idx], raw_argv[idx + 1:]
    a, rest = p.parse_known_args(raw_argv)
    bad = [tok for tok in rest if tok.startswith("-") and tok != "-"]
    if bad:
        p.error(f"unrecognized arguments: {' '.join(bad)}")
    files = rest + after_dd
    keep = [w for item in a.keep for w in item.split(",") if w]
    if a.chat and a.target == "check":
        print("Error: --chat applies to conversion targets (new, latin, cyrillic), not check.", file=sys.stderr)
        return 2

    if not files:
        try:
            text = sys.stdin.read()
        except UnicodeDecodeError as exc:
            print(f"Error: cannot decode stdin as UTF-8: {exc}", file=sys.stderr)
            return 2
        if a.target == "check":
            issues = check(text)
            if a.json:
                print(json.dumps([_issue_dict(text, i) for i in issues], ensure_ascii=False, indent=2))
            else:
                for i in issues:
                    line, col = _line_col(text, i.start)
                    print(f"{line}:{col}\t{i.kind}\t{text[i.start:i.end]}\t-> {i.suggestion or ''}")
            return 1 if a.fail and issues else 0

        src_text = normalize_chat(text, to=None, keep=keep) if a.chat else text
        res = convert(src_text, a.target, keep)
        if a.out:
            if _is_dir_target(a.out):
                print(f"Error: {a.out} is a folder; pass a file path when reading stdin.", file=sys.stderr)
                return 2
            dst = Path(a.out)
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text(res.text, encoding="utf-8")
            except OSError as exc:
                print(f"Error: cannot write {dst}: {exc}", file=sys.stderr)
                return 2
        if a.json:
            print(json.dumps(
                {"text": res.text, "issues": [_issue_dict(src_text, i) for i in res.issues]},
                ensure_ascii=False,
                indent=2,
            ))
        elif not a.out:
            sys.stdout.write(res.text)
        return 0

    if a.target != "check" and a.out and len(files) > 1:
        out_path = Path(a.out)
        if out_path.exists() and not out_path.is_dir():
            print(f"Error: {a.out} is a file; pass a folder for multiple inputs.", file=sys.stderr)
            return 2

    found_issues = False
    json_rows: list[dict] = []

    for raw in files:
        path = Path(raw)
        if not path.is_file():
            print(f"Error: file not found: {path}", file=sys.stderr)
            return 2

        if a.target == "check":
            if path.suffix.lower() in (".docx", ".pptx", ".xlsx"):
                print(
                    f"Error: 'check' supports plain text files; convert {path} first or inspect its text.",
                    file=sys.stderr,
                )
                return 2
            try:
                text = path.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError) as exc:
                print(f"Error: cannot read {path}: {exc}", file=sys.stderr)
                return 2
            issues = check(text)
            if issues:
                found_issues = True
            if a.json:
                json_rows.extend(_issue_dict(text, i, str(path)) for i in issues)
            else:
                for i in issues:
                    line, col = _line_col(text, i.start)
                    print(f"{path}:{line}:{col}\t{i.kind}\t{text[i.start:i.end]}\t-> {i.suggestion or ''}")
            continue

        dst = _output_path(path, a.target, a.out, len(files))
        kind = path.suffix.lower()
        if kind in (".pptx", ".xlsx"):
            if a.chat:
                print(f"Error: --chat supports plain text files and stdin, not {kind} ({path}).", file=sys.stderr)
                return 2
            try:
                if kind == ".pptx":
                    from .pptx import convert_pptx as convert_file
                    extra, unit = {}, "paragraphs"
                else:
                    from .xlsx import convert_xlsx as convert_file
                    extra, unit = {"sheet_names": a.sheet_names}, "cells"
                dst.parent.mkdir(parents=True, exist_ok=True)
                n = convert_file(str(path), str(dst), a.target, keep, **extra)
            except ImportError as exc:
                if exc.name and exc.name.split(".")[0] != "lxml":
                    raise
                print(f'Error: lxml is required for {kind} files. Run:\n  pip install "yozuv[{kind[1:]}]"', file=sys.stderr)
                return 2
            except (ValueError, OSError) as exc:
                print(f"Error: cannot convert {path}: {exc}", file=sys.stderr)
                return 2
            if a.json:
                json_rows.append({"file": str(path), "out": str(dst), f"{unit}_changed": n})
            else:
                print(f"{path} -> {dst} ({n} {unit} changed)")
        elif path.suffix.lower() == ".docx":
            if a.chat:
                print(f"Error: --chat supports plain text files and stdin, not .docx ({path}).", file=sys.stderr)
                return 2
            try:
                from .docx import convert_docx
                dst.parent.mkdir(parents=True, exist_ok=True)
                n = convert_docx(str(path), str(dst), a.target, keep)
            except ImportError as exc:
                if exc.name and exc.name.split(".")[0] not in ("docx", "lxml"):
                    raise
                print(
                    "Error: python-docx is required for .docx files. Run:\n"
                    '  pip install "yozuv[docx]"\n'
                    "or:\n"
                    '  uvx --from "yozuv[docx]" yozuv ...',
                    file=sys.stderr,
                )
                return 2
            if a.json:
                json_rows.append({"file": str(path), "out": str(dst), "runs_changed": n})
            else:
                print(f"{path} -> {dst} ({n} runs changed)")
        else:
            try:
                text = path.read_bytes().decode("utf-8")      # keep CRLF line endings
            except (UnicodeDecodeError, OSError) as exc:
                print(f"Error: cannot read {path}: {exc}", file=sys.stderr)
                return 2
            src_text = normalize_chat(text, to=None, keep=keep) if a.chat else text
            res = convert(src_text, a.target, keep)
            try:
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(res.text.encode("utf-8"))
            except OSError as exc:
                print(f"Error: cannot write {dst}: {exc}", file=sys.stderr)
                return 2
            if a.json:
                json_rows.append({
                    "file": str(path),
                    "out": str(dst),
                    "issues": [_issue_dict(src_text, i) for i in res.issues],
                })
            else:
                print(f"{path} -> {dst} ({len(res.issues)} issues to review)")
                for i in res.issues:
                    line, col = _line_col(src_text, i.start)
                    print(f"  {line}:{col}\t{i.kind}\t{i.message}")

    if a.json:
        print(json.dumps(json_rows, ensure_ascii=False, indent=2))
    return 1 if a.target == "check" and a.fail and found_issues else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except BrokenPipeError:
        raise SystemExit(0)
