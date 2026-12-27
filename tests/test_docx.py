"""Word conversion keeps formatting and converts words split across runs as whole words."""
import pytest

docx = pytest.importorskip("docx")
from docx.oxml import OxmlElement  # noqa: E402
from docx.oxml.ns import qn  # noqa: E402

from yozuv.docx import convert_docx, convert_runs  # noqa: E402


def test_split_words_convert_as_whole_words():
    assert convert_runs(["Ўзб", "екистон"]) == ["Özb", "ekiston"]          # not Özbyekiston
    assert convert_runs(["ТОШ", "КЕНТ ш", "аҳри"]) == ["TOŞ", "KENT ş", "ahri"]
    assert convert_runs(["Tos", "hkent"]) == ["Toş", "kent"]                 # sh split: ş stays with s
    assert convert_runs(["o", "'zbek"]) == ["ö", "zbek"]
    assert convert_runs(["", "shahar", ""]) == ["", "şahar", ""]
    assert convert_runs(["iPh", "one"]) == ["iPh", "one"]                  # brand kept whole


def test_convert_runs_keeps_every_character():
    texts = ["Oʻzbekiston ", "Respublikasi", " poytaxti ", "Toshkent", " shahri."]
    out = convert_runs(texts)
    assert "".join(out) == "Özbekiston Respublikasi poytaxti Toşkent şahri."
    assert out[1] == "Respublikasi" and out[3] == "Toşkent"                # unchanged runs stay put


def test_word_alignment_matches_whole_alignment():
    from difflib import SequenceMatcher

    from yozuv.docx import _opcodes

    def apply(a, b, ops):
        return "".join(b[j1:j2] for _, _, _, j1, j2 in ops)

    for a, b in [("Тошкент  шаҳри\tва\nСамарқанд", "Toşkent  şahri\tva\nSamarqand"),
                 (" сўз ", " söz "), ("a b", "ab")]:              # last: whitespace differs
        ops = list(_opcodes(a, b))
        assert apply(a, b, ops) == b
        assert sum(i2 - i1 for _, i1, i2, _, _ in ops) == len(a)
    a, b = "ТОШКЕНТ шаҳри", "TOŞKENT şahri"
    whole = SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
    assert apply(a, b, _opcodes(a, b)) == apply(a, b, whole)


def test_long_paragraph_is_fast():
    import time
    text = "Ўзбекистон Республикаси ТОШКЕНТ шаҳрида қўшиқ айтишди. " * 1000   # ~55,000 characters
    pieces = [text[i:i + 37] for i in range(0, len(text), 37)]
    t = time.perf_counter()
    out = convert_runs(pieces, "latin")
    assert time.perf_counter() - t < 5                                  # was ~45 s before
    assert len(out) == len(pieces) and "".join(out).startswith("Oʻzbekiston Respublikasi TOSHKENT")


def _hyperlink(paragraph, text):
    link = OxmlElement("w:hyperlink")
    link.set(qn("w:anchor"), "x")
    run = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = text
    run.append(t)
    link.append(run)
    paragraph._p.append(link)


def test_convert_docx_everywhere(tmp_path):
    d = docx.Document()
    p = d.add_paragraph()
    p.add_run("Ўзб")
    p.add_run("екистон").bold = True
    _hyperlink(d.add_paragraph("Havola: "), "Toshkent shahri")
    table = d.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "choy"
    table.cell(0, 1).add_table(rows=1, cols=1).cell(0, 0).text = "bogʻ"         # nested table
    section = d.sections[0]
    section.different_first_page_header_footer = True
    section.first_page_header.paragraphs[0].text = "Sheʼr"
    src, dst = tmp_path / "a.docx", tmp_path / "b.docx"
    d.save(src)

    convert_docx(str(src), str(dst))
    out = docx.Document(dst)
    first = out.paragraphs[0]
    assert first.text == "Özbekiston" and [r.bold for r in first.runs] == [None, True]
    assert [r.text for r in first.runs] == ["Özb", "ekiston"]
    assert "Toşkent şahri" in out.paragraphs[1]._p.xml                    # hyperlink text
    assert out.tables[0].cell(0, 0).text == "çoy"
    assert out.tables[0].cell(0, 1).tables[0].cell(0, 0).text == "boğ"
    s = out.sections[0]
    assert s.first_page_header.paragraphs[0].text == "Şeʼr"
    assert s.header.is_linked_to_previous                                    # no header was added


def test_merged_cells_convert_once(tmp_path):
    d = docx.Document()
    t = d.add_table(rows=1, cols=2)
    t.cell(0, 0).merge(t.cell(0, 1)).text = "Ўзбекистон"
    src, dst = tmp_path / "a.docx", tmp_path / "b.docx"
    d.save(src)
    assert convert_docx(str(src), str(dst)) == 1
    assert docx.Document(dst).tables[0].cell(0, 0).text == "Özbekiston"


def test_runs_vectors_shared_with_javascript():
    import json
    from pathlib import Path
    for texts, to, expected in json.loads((Path(__file__).parent / "vectors.json").read_text(encoding="utf-8"))["runs"]:
        assert convert_runs(texts, to) == expected, texts


def test_convert_docx_contents_tracked_text_footnote_marks_and_tabs(tmp_path):
    from docx.oxml import parse_xml
    from docx.oxml.ns import nsdecls

    d = docx.Document()
    p = d.add_paragraph()
    p._p.append(parse_xml(f'<w:ins {nsdecls("w")} w:id="1" w:author="a"><w:r><w:t>choy</w:t></w:r></w:ins>'))
    r = d.add_paragraph().add_run("shahar")
    r._r.append(parse_xml(f'<w:footnoteReference {nsdecls("w")} w:id="1"/>'))
    t = d.add_paragraph().add_run("Шаҳар")
    t.add_tab()
    t.add_text("ер")
    d.element.body.insert(0, parse_xml(
        f'<w:sdt {nsdecls("w")}><w:sdtContent><w:p><w:r><w:t>bogʻ</w:t></w:r></w:p></w:sdtContent></w:sdt>'))
    src, dst = tmp_path / "a.docx", tmp_path / "b.docx"
    d.save(src)

    assert convert_docx(str(src), str(dst)) == 4
    body = docx.Document(dst).element.body
    assert [e.text for e in body.iter(qn("w:t"))] == ["boğ", "çoy", "şahar", "Şahar", "yer"]
    assert len(list(body.iter(qn("w:footnoteReference")))) == 1


def test_convert_docx_footnote_text(tmp_path):
    from docx.opc.packuri import PackURI
    from docx.opc.part import Part
    from docx.oxml.ns import nsdecls

    d = docx.Document()
    xml = f'<w:footnotes {nsdecls("w")}><w:footnote w:id="1"><w:p><w:r><w:t>shahar</w:t></w:r></w:p></w:footnote></w:footnotes>'
    kind = "application/vnd.openxmlformats-officedocument.wordprocessingml.footnotes+xml"
    note = Part(PackURI("/word/footnotes.xml"), kind, xml.encode(), d.part.package)
    d.part.relate_to(note, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/footnotes")
    src, dst = tmp_path / "a.docx", tmp_path / "b.docx"
    d.save(src)
    assert convert_docx(str(src), str(dst)) == 1
    out = [p for p in docx.Document(dst).part.package.iter_parts() if str(p.partname) == "/word/footnotes.xml"]
    assert "şahar" in out[0].blob.decode("utf-8")
