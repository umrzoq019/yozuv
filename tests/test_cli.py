"""CLI parity and edge-case tests for `python -m yozuv.cli`."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from yozuv import __version__


def run_cli(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(
        [sys.executable, "-m", "yozuv.cli", *args],
        input=stdin,
        text=True,
        encoding="utf-8",
        capture_output=True,
        env=env,
    )


def test_version():
    r = run_cli("--version")
    assert r.returncode == 0
    assert r.stdout.strip() == f"yozuv {__version__}"


def test_stdin_convert_and_keep():
    r = run_cli("new", "--keep=Тошкент", stdin="Ўзбекистон, Тошкент шаҳри")
    assert r.returncode == 0
    assert r.stdout == "Özbekiston, Тошкент şahri"


def test_stdin_out_rejects_folder(tmp_path: Path):
    r = run_cli("new", "-o", str(tmp_path / "dir") + "/", stdin="salom")
    assert r.returncode == 2
    assert "folder" in r.stderr


def test_stdin_check_fail_and_json():
    bad = run_cli("check", "--json", "--fail", stdin="Ўзбекистон")
    assert bad.returncode == 1
    data = json.loads(bad.stdout)
    assert len(data) == 1
    assert data[0]["line"] == 1 and data[0]["col"] == 1
    assert data[0]["word"] == "Ўзбекистон"
    assert data[0]["suggestion"] == "Özbekiston"

    clean = run_cli("check", "--json", "--fail", stdin="Özbekiston")
    assert clean.returncode == 0
    assert json.loads(clean.stdout) == []


def test_single_file_nested_and_trailing_slash_out(tmp_path: Path):
    src = tmp_path / "in.txt"
    src.write_text("Тошкент шаҳри", encoding="utf-8")

    nested = tmp_path / "a" / "b" / "out.txt"
    r1 = run_cli("new", str(src), "-o", str(nested))
    assert r1.returncode == 0
    assert nested.read_text(encoding="utf-8") == "Toşkent şahri"

    out_dir = str(tmp_path / "outdir") + "/"
    r2 = run_cli("new", str(src), "-o", out_dir)
    assert r2.returncode == 0
    assert (tmp_path / "outdir" / "in.txt").read_text(encoding="utf-8") == "Toşkent şahri"


def test_multi_file_and_error_exits(tmp_path: Path):
    f1 = tmp_path / "one.txt"
    f2 = tmp_path / "two.txt"
    f1.write_text("Тошкент", encoding="utf-8")
    f2.write_text("Самарқанд", encoding="utf-8")

    out_dir = tmp_path / "multi"
    r = run_cli("new", str(f1), str(f2), "-o", str(out_dir))
    assert r.returncode == 0
    assert (out_dir / "one.txt").read_text(encoding="utf-8") == "Toşkent"
    assert (out_dir / "two.txt").read_text(encoding="utf-8") == "Samarqand"

    bad_out = tmp_path / "file.txt"
    bad_out.write_text("x", encoding="utf-8")
    assert run_cli("new", str(f1), str(f2), "-o", str(bad_out)).returncode == 2
    assert run_cli("new", str(tmp_path / "missing.txt")).returncode == 2

    fake_docx = tmp_path / "doc.docx"
    fake_docx.write_bytes(b"not-a-docx")
    assert run_cli("check", str(fake_docx)).returncode == 2

    bad_utf8 = tmp_path / "bad.txt"
    bad_utf8.write_bytes(b"\xff\xfe")
    assert run_cli("check", str(bad_utf8)).returncode == 2


def test_file_check_flat_json_and_trailing_keep(tmp_path: Path):
    src = tmp_path / "mix.txt"
    src.write_text("Ўзбекистон Ўзbekiston", encoding="utf-8")
    r = run_cli("check", "--json", "--fail", str(src))
    assert r.returncode == 1
    rows = json.loads(r.stdout)
    assert isinstance(rows, list) and len(rows) == 2
    assert all(row["file"] == str(src) for row in rows)

    keep_src = tmp_path / "keep.txt"
    keep_src.write_text("Тошкент Самарқанд шаҳри", encoding="utf-8")
    out = tmp_path / "kept.txt"
    rk = run_cli("new", str(keep_src), "-o", str(out), "--keep", "Тошкент", "Самарқанд")
    assert rk.returncode == 0
    assert out.read_text(encoding="utf-8") == "Тошкент Самарқанд şahri"

    assert run_cli("check", "--bogus").returncode == 2
    dd_out = tmp_path / "dd.txt"
    rdd = run_cli("new", "-o", str(dd_out), "--keep", "Тошкент", "--", str(keep_src))
    assert rdd.returncode == 0
    assert dd_out.read_text(encoding="utf-8") == "Тошкент Samarqand şahri"


def test_chat_flag_and_guards():
    r_plain = run_cli("new", stdin="kere xozir bomidi")
    assert r_plain.returncode == 0
    assert r_plain.stdout == "kere xozir bomidi"
    r_chat = run_cli("new", "--chat", stdin="kere xozir malumot bomidi")
    assert r_chat.returncode == 0
    assert r_chat.stdout == "kerak hozir maʼlumot bölmaydi"
    r_bad = run_cli("check", "--chat", stdin="kere")
    assert r_bad.returncode == 2
    r_json = run_cli("new", "--chat", "--json", stdin="kere radio'")
    assert r_json.returncode == 0
    data = json.loads(r_json.stdout)
    assert data["text"] == "kerak radio'"
    assert data["issues"][0]["kind"] == "ambiguous"
    assert data["issues"][0]["word"] == "o'"
    assert data["issues"][0]["col"] == 11


def test_file_conversion_keeps_windows_line_endings(tmp_path):
    from yozuv.cli import main

    src = tmp_path / "a.txt"
    src.write_bytes(b"shahar\r\nchoy\r\n")
    assert main(["new", str(src)]) == 0
    assert (tmp_path / "a.new.txt").read_bytes() == "şahar\r\nçoy\r\n".encode("utf-8")


def test_empty_and_invalid_utf8_stdin():
    r_empty = run_cli("new", stdin="")
    assert r_empty.returncode == 0
    assert r_empty.stdout == ""

    r_bad = subprocess.run(
        [sys.executable, "-m", "yozuv.cli", "new"],
        input=b"\xff\xfe",
        capture_output=True,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    )
    assert r_bad.returncode == 2
    assert b"UTF-8" in r_bad.stderr
