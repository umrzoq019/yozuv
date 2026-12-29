"""Convert Excel workbooks while keeping them working. Needs `pip install "yozuv[xlsx]"`.

Only plain text cells are converted (shared and inline strings). Formula cells, numbers, dates,
styles, merged cells and column widths are left exactly as they are. To keep formulas working:

- a cell whose text is quoted in a formula or a drop-down list (``=IF(A1="ha",…)``) keeps its text;
- a table column named in a formula (``Jadval1[Narxi]``) keeps its header;
- sheet names change only with ``sheet_names=True``, and never for a sheet that is referred to.

Charts and pivot tables keep their cached text until Excel refreshes them.
"""
from __future__ import annotations

import copy
import posixpath
import re
import zipfile

from .core import convert
from .docx import convert_runs

_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
_SPACE_ATTR = "{http://www.w3.org/XML/1998/namespace}space"
_FORMULA_TAGS = {"f", "formula", "formula1", "formula2", "definedName",
                 "calculatedColumnFormula", "totalsRowFormula"}
_LITERAL = re.compile(r'"((?:[^"]|"")*)"')
_CELL = re.compile(r"([A-Z]+)(\d+)")
_SHEET = re.compile(r"xl/worksheets/[^/]+\.xml")
_BROKEN = "not a .xlsx file, or it is damaged"


def _local(el) -> str:
    return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""


def _column(letters: str) -> int:
    n = 0
    for ch in letters:
        n = n * 26 + ord(ch) - 64
    return n


def _texts(si):
    """The w:t-like pieces of a shared or inline string (phonetic guides excluded)."""
    return [t for t in si.iter(_NS + "t") if t.getparent().tag != _NS + "rPh"]


def _plain(si) -> str:
    return "".join(t.text or "" for t in _texts(si))


def _convert_string(si, to: str, keep) -> bool:
    nodes = _texts(si)
    old = [t.text or "" for t in nodes]
    new = convert_runs(old, to, keep)
    for node, a, b in zip(nodes, old, new):
        if a != b:
            node.text = b
            if b != b.strip():
                node.set(_SPACE_ATTR, "preserve")
    return old != new


def _formulas(roots: dict) -> tuple[str, set, set]:
    """(all formulas as one casefolded text, quoted strings in them, sheet="…" references)."""
    formulas, sheets = [], set()
    for name, root in roots.items():
        for el in root.iter():
            if _local(el) in _FORMULA_TAGS and el.text:
                formulas.append(el.text)
            if not isinstance(el.tag, str):
                continue
            if el.get("location"):                       # hyperlinks: location="'Varaq'!A1"
                formulas.append(el.get("location"))
            if el.get("sheet") and name.startswith("xl/pivotCache/"):
                sheets.add(el.get("sheet").casefold())
    literals = set()
    for formula in formulas:
        for match in _LITERAL.findall(formula):
            value = match.replace('""', '"')
            for part in (value, value.lstrip("=<>"), *value.split(",")):
                literals.add(part.strip().casefold())
    literals.discard("")
    return "\n".join(formulas).casefold(), literals, sheets


def _is_referenced(sheet: str, formulas: str, literals: set, sheets: set) -> bool:
    name = sheet.casefold()
    quoted = re.escape(name.replace("'", "''"))
    return (name in sheets or name in literals            # pivot source, INDIRECT("Varaq"&"!A1")
            or re.search(rf"(?<![\w.]){quoted}'?\s*[!:]", formulas) is not None)


def _rename_sheets(roots: dict, to: str, keep, formulas, literals, sheets) -> set:
    book = roots["xl/workbook.xml"]
    nodes = list(book.iter(_NS + "sheet"))
    taken = {n.get("name", "").casefold() for n in nodes}
    renamed = {}
    for node in nodes:
        old = node.get("name", "")
        new = convert(old, to, keep).text
        if (new == old or len(new) > 31 or new.casefold() in taken - {old.casefold()}
                or _is_referenced(old, formulas, literals, sheets)):
            continue
        node.set("name", new)
        taken.add(new.casefold())
        renamed[old] = new
    changed = {"xl/workbook.xml"} if renamed else set()
    app = roots.get("docProps/app.xml")
    if app is not None and renamed:                       # the list of sheet names in the file's properties
        for el in app.iter():
            if _local(el) == "lpstr" and el.text in renamed:
                el.text = renamed[el.text]
                changed.add("docProps/app.xml")
    return changed, len(renamed)


def _tables(roots: dict, sheet: str):
    """The tables of a worksheet part."""
    folder, base = posixpath.split(sheet)
    rels = roots.get(f"{folder}/_rels/{base}.rels")
    if rels is None:
        return
    for rel in rels:
        if rel.get("Type", "").endswith("/table"):
            target = rel.get("Target", "")
            path = target.lstrip("/") if target.startswith("/") else posixpath.normpath(f"{folder}/{target}")
            if path in roots:
                yield path, roots[path]


def _headers(roots: dict, sheet: str, to: str, keep, formulas: str):
    """{cell reference: (table part, column element, new name or None to keep)} for table headers."""
    found = {}
    refs = formulas.replace("'", "")                      # structured references escape with '
    for path, table in _tables(roots, sheet):
        first = _CELL.match(table.get("ref", ""))
        if not first or table.get("headerRowCount") == "0":
            continue
        columns = list(table.iter(_NS + "tableColumn"))
        taken = {c.get("name", "").casefold() for c in columns}
        for offset, column in enumerate(columns):
            old = column.get("name", "")
            new = convert(old, to, keep).text
            plain = old.casefold().replace("'", "")
            used = f"[{plain}]" in refs or f"@{plain}" in refs
            if used or new == old or new.casefold() in taken - {old.casefold()}:
                new = None
            else:
                taken.add(new.casefold())
            found[(_column(first[1]) + offset, int(first[2]))] = (path, column, new)
    return found


def convert_xlsx(src: str, dst: str, to: str = "new", keep=None, sheet_names: bool = False) -> int:
    """Convert the text cells of `src` and save to `dst`. Returns the number of cells (and sheet
    names, with `sheet_names`) changed."""
    from lxml import etree

    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    try:
        with zipfile.ZipFile(src) as z:
            entries = [(info, z.read(info)) for info in z.infolist()]
        roots = {info.filename: etree.fromstring(data, parser) for info, data in entries
                 if info.filename.endswith((".xml", ".rels")) and data.strip()
                 and info.filename.startswith(("xl/", "docProps/app"))}
    except (zipfile.BadZipFile, etree.XMLSyntaxError) as exc:
        raise ValueError(_BROKEN) from exc
    if "xl/workbook.xml" not in roots:
        raise ValueError(_BROKEN)

    formulas, literals, pivot_sheets = _formulas(roots)
    shared = roots.get("xl/sharedStrings.xml")
    items = shared.findall(_NS + "si") if shared is not None else []
    dirty, changed = set(), 0
    convert_cells, kept_items = {}, set()                 # shared string index -> cells to convert

    for name, root in roots.items():
        if not _SHEET.fullmatch(name):
            continue
        headers = _headers(roots, name, to, keep, formulas)
        for row_number, row in enumerate(root.iter(_NS + "row"), 1):
            row_number = int(row.get("r") or row_number)
            for position, cell in enumerate(row.findall(_NS + "c"), 1):
                kind = cell.get("t")
                if cell.find(_NS + "f") is not None or kind not in ("s", "inlineStr"):
                    continue                              # formulas, numbers, dates, booleans, errors
                ref = _CELL.match(cell.get("r") or "")
                key = (_column(ref[1]), int(ref[2])) if ref else (position, row_number)
                if kind == "s":
                    try:
                        index = int(cell.findtext(_NS + "v"))
                        string = items[index]
                    except (TypeError, ValueError, IndexError) as exc:
                        raise ValueError(_BROKEN) from exc
                else:
                    index, string = None, cell.find(_NS + "is")
                    if string is None:
                        continue
                header = headers.get(key)
                text = _plain(string)
                if header:
                    keeps = header[2] is None or text != header[1].get("name")
                else:
                    keeps = text.strip().casefold() in literals
                if keeps:
                    kept_items.add(index)
                    continue
                if header:
                    header[1].set("name", header[2])
                    dirty.add(header[0])
                if kind == "s":
                    convert_cells.setdefault(index, []).append((name, cell))
                elif _convert_string(string, to, keep):
                    dirty.add(name)
                    changed += 1

    for index, cells in convert_cells.items():
        string = copy.deepcopy(items[index])
        if not _convert_string(string, to, keep):
            continue
        if index in kept_items:                           # also used by a cell that must not change
            shared.append(string)
            for name, cell in cells:
                cell.find(_NS + "v").text = str(len(items))
                dirty.add(name)
            items.append(string)
            if shared.get("uniqueCount"):
                shared.set("uniqueCount", str(len(items)))
        else:
            shared.replace(items[index], string)
            items[index] = string
        dirty.add("xl/sharedStrings.xml")
        changed += len(cells)

    if sheet_names:
        parts, renamed = _rename_sheets(roots, to, keep, formulas, literals, pivot_sheets)
        dirty |= parts
        changed += renamed

    with zipfile.ZipFile(dst, "w") as z:                  # everything was read first, so dst may be src
        for info, data in entries:
            if info.filename in dirty:
                data = etree.tostring(roots[info.filename], xml_declaration=True, encoding="UTF-8", standalone=True)
            z.writestr(info, data)
    return changed
