"""Convert Word documents while keeping formatting. Needs `pip install yozuv[docx]`."""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from .core import convert


def convert_runs(texts: list[str], to: str = "new", keep=None) -> list[str]:
    """Convert text split into formatted pieces (Word runs, PowerPoint runs) as one text.

    Words split across pieces convert as whole words (Ўзб|екистон -> Özb|ekiston, not
    Özb|yekiston). Each output character goes to the piece its source character came from,
    so formatting stays where it was.
    """
    full = "".join(texts)
    if not full:
        return list(texts)
    out = convert(full, to, keep).text
    if out == full:
        return list(texts)
    owner = []                                   # piece index of each source character
    for i, t in enumerate(texts):
        owner += [i] * len(t)
    pieces = [""] * len(texts)
    for op, i1, i2, j1, j2 in _opcodes(full, out):
        if op == "equal":
            for k in range(j2 - j1):
                pieces[owner[i1 + k]] += out[j1 + k]
        elif op in ("replace", "insert"):
            src_len = i2 - i1
            for k in range(j2 - j1):
                # spread the replacement over the replaced characters (sh -> ş keeps the first run)
                src = i1 + (k * src_len) // (j2 - j1) if src_len else max(i1 - 1, 0)
                pieces[owner[min(src, len(owner) - 1)]] += out[j1 + k]
        # "delete": the characters simply disappear
    return pieces


_SPACE = re.compile(r"(\s+)")


def _opcodes(a: str, b: str):
    """Character alignment of `a` onto `b`, word by word.

    Conversion never adds or removes whitespace, so the words line up one to one and each
    pair is aligned on its own. Aligning a whole paragraph at once grows with its length
    squared (a 50,000-character paragraph took most of a minute).
    """
    ta, tb = _SPACE.split(a), _SPACE.split(b)
    if len(ta) != len(tb) or ta[1::2] != tb[1::2]:       # whitespace differs: align as a whole
        yield from SequenceMatcher(None, a, b, autojunk=False).get_opcodes()
        return
    ia = ib = 0
    for wa, wb in zip(ta, tb):
        if wa == wb:
            if wa:
                yield "equal", ia, ia + len(wa), ib, ib + len(wb)
        else:
            for op, i1, i2, j1, j2 in SequenceMatcher(None, wa, wb, autojunk=False).get_opcodes():
                yield op, ia + i1, ia + i2, ib + j1, ib + j2
        ia += len(wa)
        ib += len(wb)


def _runs(paragraph):
    """Every run with text, including runs inside hyperlinks."""
    inner = getattr(paragraph, "iter_inner_content", None)
    if inner is None:                            # python-docx < 1.0
        yield from paragraph.runs
        return
    for item in inner():
        if hasattr(item, "runs"):                # Hyperlink
            yield from item.runs
        else:
            yield item


def _block_paragraphs(container):
    yield from container.paragraphs
    for table in container.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from _block_paragraphs(cell)   # cells can hold nested tables


def _paragraphs(doc):
    yield from _block_paragraphs(doc)
    for section in doc.sections:
        for name in ("header", "footer", "first_page_header", "first_page_footer",
                     "even_page_header", "even_page_footer"):
            part = getattr(section, name, None)
            # A linked part has no text of its own (reading it would create an empty one).
            if part is not None and not part.is_linked_to_previous:
                yield from _block_paragraphs(part)


def convert_docx(src: str, dst: str, to: str = "new", keep=None) -> int:
    """Convert all text in `src` and save to `dst`. Returns the number of paragraphs changed."""
    from docx import Document  # python-docx

    doc = Document(src)
    changed, seen = 0, {}                        # id -> element (kept alive so ids stay unique)
    for p in _paragraphs(doc):
        if id(p._p) in seen:                     # merged table cells repeat the same paragraph
            continue
        seen[id(p._p)] = p._p
        runs = list(_runs(p))
        texts = [r.text for r in runs]
        new = convert_runs(texts, to, keep)
        if new != texts:
            changed += 1
            for r, t, n in zip(runs, texts, new):
                if t != n:
                    r.text = n
    doc.save(dst)
    return changed
