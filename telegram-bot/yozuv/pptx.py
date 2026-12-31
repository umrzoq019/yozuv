"""Convert PowerPoint presentations while keeping formatting. Needs `pip install "yozuv[pptx]"`."""
from __future__ import annotations

import re
import zipfile

from .docx import convert_runs

# Slides, speaker notes, layouts, masters and SmartArt (as the website converts). Charts are left
# alone: their text is a copy of an embedded spreadsheet that would no longer match.
_PARTS = re.compile(
    r"ppt/(slides|notesSlides|slideLayouts|slideMasters|notesMasters|handoutMasters)/[^/]+\.xml"
    r"|ppt/diagrams/(data|drawing)\d*\.xml"
)
_A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def _convert_xml(data: bytes, to: str, keep) -> tuple[bytes, int]:
    from lxml import etree

    root = etree.fromstring(data, etree.XMLParser(resolve_entities=False, no_network=True))
    changed = 0
    for p in root.iter(_A + "p"):
        pieces = []                              # (a:t or None, text); a line break separates words
        for el in p.iter(_A + "t", _A + "br"):
            pieces.append((el, el.text or "") if el.tag == _A + "t" else (None, "\n"))
        new = convert_runs([text for _, text in pieces], to, keep)
        dirty = False
        for (el, old), text in zip(pieces, new):
            if el is not None and text != old:
                el.text, dirty = text, True
        changed += dirty
    if not changed:
        return data, 0
    return etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True), changed


def convert_pptx(src: str, dst: str, to: str = "new", keep=None) -> int:
    """Convert all text in `src` and save to `dst`. Returns the number of paragraphs changed."""
    try:
        with zipfile.ZipFile(src) as z:
            entries = [(info, z.read(info)) for info in z.infolist()]
    except zipfile.BadZipFile as exc:
        raise ValueError("not a .pptx file, or it is damaged") from exc
    if not any(info.filename == "ppt/presentation.xml" for info, _ in entries):
        raise ValueError("not a .pptx file, or it is damaged")
    changed, out = 0, []
    for info, data in entries:
        if _PARTS.fullmatch(info.filename):
            data, n = _convert_xml(data, to, keep)
            changed += n
        out.append((info, data))
    with zipfile.ZipFile(dst, "w") as z:         # everything was read first, so dst may be src
        for info, data in out:
            z.writestr(info, data)
    return changed
