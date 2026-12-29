import io
import zipfile

import pytest

pytest.importorskip("lxml")
from lxml import etree  # noqa: E402

from yozuv.xlsx import convert_xlsx  # noqa: E402

M = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS = f"{{{M}}}"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def s(ref, index, style=""):
    return f'<c r="{ref}" t="s"{style}><v>{index}</v></c>'


def sheet(rows, extra=""):
    body = "".join(f'<row r="{i}">{cells}</row>' for i, cells in enumerate(rows, 1))
    return (f'<worksheet xmlns="{M}"><cols><col min="1" max="1" width="31.5" customWidth="1"/></cols>'
            f"<sheetData>{body}</sheetData>{extra}</worksheet>")


def book(path, strings, sheets, names=(), defined="", parts=None):
    sheet_names = names or [f"Sheet{i}" for i in range(1, len(sheets) + 1)]
    tags = "".join(f'<sheet name="{n}" sheetId="{i}" xmlns:r="{R}" r:id="rId{i}"/>' for i, n in enumerate(sheet_names, 1))
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{M}"><sheets>{tags}</sheets>{defined}</workbook>')
        z.writestr("xl/sharedStrings.xml", f'<sst xmlns="{M}" uniqueCount="{len(strings)}">'
                   + "".join(f"<si>{x}</si>" if x.startswith("<") else f"<si><t>{x}</t></si>" for x in strings) + "</sst>")
        z.writestr("xl/styles.xml", f'<styleSheet xmlns="{M}"><fonts count="1"/></styleSheet>')
        for i, xml in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", xml)
        for name, data in (parts or {}).items():
            z.writestr(name, data)


def values(path, number=1):
    with zipfile.ZipFile(path) as z:
        sst = etree.fromstring(z.read("xl/sharedStrings.xml"))
        root = etree.fromstring(z.read(f"xl/worksheets/sheet{number}.xml"))
    strings = ["".join(t.text or "" for t in si.iter(NS + "t")) for si in sst]
    out = {}
    for c in root.iter(NS + "c"):
        if c.get("t") == "s":
            out[c.get("r")] = strings[int(c.findtext(NS + "v"))]
        elif c.get("t") == "inlineStr":
            out[c.get("r")] = "".join(t.text for t in c.iter(NS + "t"))
        else:
            out[c.get("r")] = c.findtext(NS + "v")
    return out


def names(path):
    with zipfile.ZipFile(path) as z:
        return [x.get("name") for x in etree.fromstring(z.read("xl/workbook.xml")).iter(NS + "sheet")]


def part(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name)


@pytest.mark.parametrize("to, text, expected", [("cyrillic", "Toshkent shahri", "Тошкент шаҳри"),
                                                ("latin", "Тошкент шаҳри", "Toshkent shahri"),
                                                ("new", "Toshkent shahri", "Toşkent şahri")])
def test_mixed_rows_convert_only_text(tmp_path, to, text, expected):
    src, dst = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    row = (s("A1", 0, ' s="3"') + '<c r="B1"><v>2500</v></c><c r="C1" s="7"><v>46383</v></c>'
           + f'<c r="D1" t="str"><f>A1&amp;" shahar"</f><v>{text} shahar</v></c>'
           + f'<c r="E1" t="inlineStr"><is><t>{text}</t></is></c><c r="F1" t="b"><v>1</v></c>')
    book(src, [text], [sheet([row], '<mergeCells count="1"><mergeCell ref="A2:C2"/></mergeCells>')])
    assert convert_xlsx(str(src), str(dst), to) == 2
    got = values(dst)
    assert got["A1"] == got["E1"] == expected
    assert (got["B1"], got["C1"], got["F1"], got["D1"]) == ("2500", "46383", "1", f"{text} shahar")
    xml = part(dst, "xl/worksheets/sheet1.xml").decode()
    assert f'<f>A1&amp;" shahar"</f>' in xml and 's="3"' in xml and 'width="31.5"' in xml and 'mergeCell ref="A2:C2"' in xml
    assert part(dst, "xl/styles.xml") == part(src, "xl/styles.xml")


def test_formulas_referring_to_uzbek_sheet_names_keep_working(tmp_path):
    src, dst = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    formula = "<f>'Shahar roʻyxati'!B1+SUM(Choraklar!A1:A3)</f>"
    book(src, ["Jami"], [sheet([s("A1", 0) + f'<c r="B1">{formula}<v>5</v></c>']), sheet([""]), sheet([""]), sheet([""])],
         names=["Hisobot varagʻi", "Shahar roʻyxati", "Choraklar", "Shogirdlar"],
         defined='<definedNames><definedName name="x">Shogirdlar!$A$1</definedName></definedNames>')
    convert_xlsx(str(src), str(dst), "cyrillic", sheet_names=True)
    # only the sheet nothing refers to is renamed
    assert names(dst) == ["Ҳисобот варағи", "Shahar roʻyxati", "Choraklar", "Shogirdlar"]
    assert part(dst, "xl/worksheets/sheet1.xml") == part(src, "xl/worksheets/sheet1.xml")
    assert values(dst)["A1"] == "Жами"


def test_multi_sheet_and_sheet_names_are_opt_in(tmp_path):
    src, dst = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    book(src, ["Shahar", "Choy"], [sheet([s("A1", 0)]), sheet([s("A1", 1) + s("B1", 0)])], names=["Shaharlar", "Choylar"])
    assert convert_xlsx(str(src), str(dst), "new") == 3
    assert names(dst) == ["Shaharlar", "Choylar"]
    assert values(dst, 1) == {"A1": "Şahar"} and values(dst, 2) == {"A1": "Çoy", "B1": "Şahar"}
    assert convert_xlsx(str(src), str(dst), "new", sheet_names=True) == 5
    assert names(dst) == ["Şaharlar", "Çoylar"]


def test_text_quoted_in_a_formula_or_list_is_kept(tmp_path):
    src, dst = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    validation = '<dataValidations><dataValidation sqref="C1"><formula1>"Ha,Yoʻq"</formula1></dataValidation></dataValidations>'
    row = s("A1", 0) + s("B1", 1) + s("C1", 2) + '<c r="D1"><f>COUNTIF(A:A,"Toshkent")</f><v>1</v></c>'
    book(src, ["Toshkent", "Guliston", "Yoʻq"], [sheet([row], validation)])
    convert_xlsx(str(src), str(dst), "cyrillic")
    assert values(dst) == {"A1": "Toshkent", "B1": "Гулистон", "C1": "Yoʻq", "D1": "1"}


def test_table_headers_follow_their_column_names(tmp_path):
    src, dst = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    table = (f'<table xmlns="{M}" ref="A1:B2"><tableColumns count="2"><tableColumn id="1" name="Shahar"/>'
             '<tableColumn id="2" name="Narxi"/></tableColumns></table>')
    rels = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            f'<Relationship Id="rId1" Type="{R}/table" Target="../tables/table1.xml"/></Relationships>')
    rows = [s("A1", 0) + s("B1", 1), s("A2", 1) + '<c r="B2"><f>SUM(Jadval1[Narxi])</f><v>0</v></c>']
    book(src, ["Shahar", "Narxi"], [sheet(rows)],
         parts={"xl/tables/table1.xml": table, "xl/worksheets/_rels/sheet1.xml.rels": rels})
    convert_xlsx(str(src), str(dst), "cyrillic")
    got = values(dst)
    # "Narxi" is used by the formula: its header stays, the same word elsewhere converts
    assert (got["A1"], got["B1"], got["A2"]) == ("Шаҳар", "Narxi", "Нархи")
    assert [c.get("name") for c in etree.fromstring(part(dst, "xl/tables/table1.xml")).iter(NS + "tableColumn")] == ["Шаҳар", "Narxi"]


def test_rich_text_keeps_its_runs(tmp_path):
    src, dst = tmp_path / "a.xlsx", tmp_path / "b.xlsx"
    book(src, ["<r><t>Ўзб</t></r><r><rPr><b/></rPr><t>екистон</t></r>"], [sheet([s("A1", 0)])])
    convert_xlsx(str(src), str(dst), "latin")
    assert values(dst)["A1"] == "Oʻzbekiston" and b"<b/>" in part(dst, "xl/sharedStrings.xml")


def test_damaged_file(tmp_path):
    bad = tmp_path / "a.xlsx"
    bad.write_bytes(b"not a zip")
    with pytest.raises(ValueError, match="damaged"):
        convert_xlsx(str(bad), str(tmp_path / "b.xlsx"))
