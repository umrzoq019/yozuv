"""PowerPoint conversion keeps formatting and the rest of the file."""
import zipfile

import pytest

pytest.importorskip("lxml")

from yozuv.cli import main  # noqa: E402
from yozuv.pptx import convert_pptx  # noqa: E402

NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'


def part(*runs):
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><x {NS}><a:p>{"".join(runs)}</a:p></x>'.encode()


def run(text):
    return f'<a:r><a:rPr b="1"/><a:t>{text}</a:t></a:r>'


def deck(path):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("ppt/presentation.xml", part())
        z.writestr("ppt/slides/slide1.xml", part(run("Ўзб"), run("екистон"), "<a:br/>", run("ер")))
        z.writestr("ppt/notesSlides/notesSlide1.xml", part(run("shahar")))
        z.writestr("ppt/charts/chart1.xml", part(run("shahar")))


def test_slides_and_notes_convert_and_charts_stay(tmp_path):
    src, dst = tmp_path / "a.pptx", tmp_path / "b.pptx"
    deck(src)
    assert convert_pptx(str(src), str(dst)) == 2
    with zipfile.ZipFile(dst) as z:
        slide = z.read("ppt/slides/slide1.xml").decode()
        assert ">Özb<" in slide and ">ekiston<" in slide and ">yer<" in slide and 'b="1"' in slide
        assert "şahar" in z.read("ppt/notesSlides/notesSlide1.xml").decode()
        assert "shahar" in z.read("ppt/charts/chart1.xml").decode()


def test_cli_converts_pptx_and_reports_a_damaged_one(tmp_path, capsys):
    src = tmp_path / "a.pptx"
    deck(src)
    assert main(["new", str(src)]) == 0 and (tmp_path / "a.new.pptx").is_file()
    src.write_bytes(b"not a zip")
    assert main(["new", str(src)]) == 2
    assert "damaged" in capsys.readouterr().err
