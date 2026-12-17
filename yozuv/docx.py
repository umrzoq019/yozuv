"""Convert Word documents while keeping formatting. Needs `pip install yozuv[docx]`."""
from __future__ import annotations

from .core import APOSTROPHES, convert


def _fix_split_digraphs(runs) -> None:
    """Move a trailing s/c/o/g into the next run when the pair (sh, ch, oʻ, gʻ) is split across runs."""
    for a, b in zip(runs, runs[1:]):
        if a.text and b.text and a.text[-1].lower() in "scog":
            pair_ok = (a.text[-1].lower() in "sc" and b.text[0].lower() == "h") or \
                      (a.text[-1].lower() in "og" and b.text[0] in APOSTROPHES)
            if pair_ok:
                b.text = a.text[-1] + b.text
                a.text = a.text[:-1]


def _paragraphs(doc):
    yield from doc.paragraphs
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs
    for section in doc.sections:
        for part in (section.header, section.footer):
            yield from part.paragraphs


def convert_docx(src: str, dst: str, to: str = "new", keep=None) -> int:
    """Convert every run of text in `src` and save to `dst`. Returns the number of runs changed."""
    from docx import Document  # python-docx

    doc = Document(src)
    changed = 0
    for p in _paragraphs(doc):
        runs = list(p.runs)
        _fix_split_digraphs(runs)
        for r in runs:
            if r.text:
                new = convert(r.text, to, keep).text
                if new != r.text:
                    r.text = new
                    changed += 1
    doc.save(dst)
    return changed
