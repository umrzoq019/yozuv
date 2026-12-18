import sys
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen

FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Black.otf'
f = TTFont(FONT); gs = f.getGlyphSet(); cmap = f.getBestCmap()

def glyph_path(ch, scale, dx, dy):
    """SVG path of ch, font units scaled, y flipped, placed at (dx, dy baseline)."""
    sp = SVGPathPen(gs)
    tp = TransformPen(sp, (scale, 0, 0, -scale, dx, dy))
    gs[cmap[ord(ch)]].draw(tp)
    return sp.getCommands()

def bounds(ch):
    from fontTools.pens.boundsPen import BoundsPen
    bp = BoundsPen(gs); gs[cmap[ord(ch)]].draw(bp); return bp.bounds

def icon(ch="ş", size=512, bg=("#1b3f9e", "#11a3b3"), gold="#f2b23e", ink="#ffffff",
         ghosts=False, letter_h=0.62, radius=0.225, solid=None, cedilla_gold=True):
    xmin, ymin, xmax, ymax = bounds(ch)
    h = ymax - ymin
    scale = size * letter_h / h
    w = (xmax - xmin) * scale
    dx = (size - w) / 2 - xmin * scale
    dy = (size + h * scale) / 2 + ymin * scale    # baseline so the glyph box is centred
    base_y = dy                                    # baseline in px (font y=0)
    cut = base_y + 0.012 * size                    # just under the baseline: cedilla below
    p = glyph_path(ch, scale, dx, dy)
    r = radius * size
    fill_bg = solid or "url(#bg)"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {size} {size}" width="{size}" height="{size}">',
           '<defs>',
           f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg[0]}"/><stop offset="1" stop-color="{bg[1]}"/></linearGradient>',
           f'<clipPath id="top"><rect x="0" y="0" width="{size}" height="{cut:.2f}"/></clipPath>',
           f'<clipPath id="bot"><rect x="0" y="{cut:.2f}" width="{size}" height="{size - cut:.2f}"/></clipPath>',
           '</defs>',
           f'<rect width="{size}" height="{size}" rx="{r:.1f}" fill="{fill_bg}"/>']
    if ghosts:
        for k, op in ((2, .14), (1, .26)):
            off = -k * 0.045 * size
            out.append(f'<path d="{glyph_path(ch, scale, dx + off, dy)}" fill="{ink}" fill-opacity="{op}" clip-path="url(#top)"/>')
    out.append(f'<path d="{p}" fill="{ink}" clip-path="url(#top)"/>')
    out.append(f'<path d="{p}" fill="{gold if cedilla_gold else ink}" clip-path="url(#bot)"/>')
    out.append('</svg>')
    return "\n".join(out)

if __name__ == "__main__":
    variants = {
        "A": dict(ch="ş"),
        "B": dict(ch="Ş", letter_h=0.66),
        "C": dict(ch="ş", ghosts=True),
        "D": dict(ch="ş", solid="#0c5a68"),
    }
    for k, kw in variants.items():
        open(f"{k}.svg", "w").write(icon(**kw))
