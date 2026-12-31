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


# Body, headers, footers, footnotes, endnotes and comments (as the website converts)
_PARTS = re.compile(r"/word/(document|header\d*|footer\d*|footnotes|endnotes|comments)\.xml")


def _convert_element(root, to: str, keep) -> int:
    """Convert every paragraph under `root`, wherever it sits: tables, contents, text boxes,
    content controls, tracked insertions. Only the text of w:t changes, so pictures and
    footnote marks in the same run stay."""
    from docx.oxml.ns import qn

    p_tag, t_tag = qn("w:p"), qn("w:t")
    breaks = {qn("w:tab"): "\t", qn("w:br"): "\n", qn("w:cr"): "\n"}
    paragraphs = {}                              # w:p -> [(w:t or None, text)]
    for el in root.iter(t_tag, *breaks):
        owner = next((a for a in el.iterancestors(p_tag)), None)
        if owner is not None:
            is_text = el.tag == t_tag
            paragraphs.setdefault(owner, []).append(
                (el if is_text else None, (el.text or "") if is_text else breaks[el.tag]))
    changed = 0
    for pieces in paragraphs.values():
        new = convert_runs([text for _, text in pieces], to, keep)
        dirty = False
        for (el, old), text in zip(pieces, new):
            if el is None or text == old:
                continue
            el.text, dirty = text, True
            if text != text.strip():
                el.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
        changed += dirty
    return changed


def convert_docx(src: str, dst: str, to: str = "new", keep=None) -> int:
    """Convert all text in `src` and save to `dst`. Returns the number of paragraphs changed."""
    from docx import Document  # python-docx
    from docx.oxml import parse_xml
    from lxml import etree

    doc = Document(src)
    changed = 0
    for part in doc.part.package.iter_parts():
        if not _PARTS.fullmatch(str(part.partname)):
            continue
        root = getattr(part, "element", None)
        if root is not None:
            changed += _convert_element(root, to, keep)
            continue
        root = parse_xml(part.blob)              # footnotes and endnotes load as raw bytes
        n = _convert_element(root, to, keep)
        if n:
            part._blob = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            changed += n
    doc.save(dst)
    return changed
