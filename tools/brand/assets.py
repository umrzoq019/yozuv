import subprocess, mk, ologo3
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.boundsPen import BoundsPen
from PIL import Image

import pathlib
R = str(pathlib.Path(__file__).resolve().parents[2])
mk.f = TTFont("/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"); mk.gs = mk.f.getGlyphSet(); mk.cmap = mk.f.getBestCmap()
BRAND = dict(ch="ş", bg=("#16348c", "#0fa6b0"), gold="#f5b53f")

LOGO = dict(dot="diamond", dot_r=0.048, dot_gap=0.22, dot_space=0.062, bg=("#0d2a6e", "#12a0b0"))

def svg(path, letter_h=None, radius=0.225, **kw):
    full = radius == 0
    scale = {0.58: 1.0, 0.44: 0.74, 0.50: 0.84}.get(letter_h, 1.0)
    s = ologo3.icon(**{**LOGO, "full": full, "group_scale": scale}); open(path, "w").write(s); return path

def png(src, out, w):
    subprocess.run(["rsvg-convert", "-w", str(w), src, "-o", out], check=True)

app = svg("app.svg", letter_h=0.58)                         # rounded tile
full = svg("full.svg", letter_h=0.58, radius=0)             # full bleed (iOS masks it)
mask = svg("mask.svg", letter_h=0.44, radius=0)             # maskable: inside the 80% safe zone
circle = svg("circle.svg", letter_h=0.50, radius=0)         # Telegram crops to a circle

pub = f"{R}/telegram-bot/public"
subprocess.run(["cp", app, f"{pub}/icon.svg"])
png(app, f"{pub}/icon.png", 192); png(app, f"{pub}/icon-192.png", 192); png(app, f"{pub}/icon-512.png", 512)
png(mask, f"{pub}/icon-maskable-512.png", 512); png(full, f"{pub}/apple-touch-icon.png", 180)
png(circle, f"{R}/telegram-bot/assets/avatar.png", 1024)
for w in (16, 32, 48, 128):
    png(app, f"{R}/extension/icons/icon-{w}.png", w)
ic = f"{R}/app/src-tauri/icons"
png(app, f"{ic}/32x32.png", 32); png(app, f"{ic}/128x128.png", 128); png(app, f"{ic}/128x128@2x.png", 256)
png(app, f"{ic}/icon.png", 512); png(app, "big.png", 1024)
big = Image.open("big.png").convert("RGBA")
big.save(f"{ic}/icon.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
big.save(f"{ic}/icon.icns")

# Wordmark: tile + "yozuv" as outlines (no font needed to show it)
def text_path(txt, font, size_px, x, baseline):
    fnt = TTFont(font); gs = fnt.getGlyphSet(); cmap = fnt.getBestCmap(); upm = fnt["head"].unitsPerEm
    s = size_px / upm; paths = []; pen_x = x
    hmtx = fnt["hmtx"]
    for ch in txt:
        g = cmap[ord(ch)]; sp = SVGPathPen(gs)
        gs[g].draw(TransformPen(sp, (s, 0, 0, -s, pen_x, baseline))); paths.append(sp.getCommands())
        pen_x += hmtx[g][0] * s
    return " ".join(paths), pen_x

_raw = open(app).read(); tile = _raw[_raw.index(">") + 1:_raw.rindex("</svg>")]
word, end = text_path("yozuv", "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf", 330, 600, 370)
W = int(end + 40)
logo = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 512" width="{W}" height="512">'
        f'<g>{tile}</g><path d="{word}" fill="#10275f"/></svg>')
open(f"{pub}/logo.svg", "w").write(logo)
# README logos: dark text for light pages, white text for GitHub's dark theme
open("logo-dark.svg", "w").write(logo.replace('fill="#10275f"', 'fill="#ffffff"'))
png(f"{pub}/logo.svg", f"{R}/docs/assets/logo.png", 520); png("logo-dark.svg", f"{R}/docs/assets/logo-dark.png", 520)

# Social preview (link cards): 1200x630
XB = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
name, _ = text_path("yozuv", XB, 200, 420, 288)
sub, _ = text_path("Kirill · Lotin · Yangi alifbo", "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf", 50, 120, 470)
gold, _ = text_path("Ö Ğ Ş Ç  ·  22-aprel 2027", "/usr/share/fonts/opentype/inter/Inter-Bold.otf", 44, 120, 545)
og = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630">'
      '<rect width="1200" height="630" fill="#f6f3ec"/>'
      f'<g transform="translate(120 100) scale(0.5)">{tile}</g>'
      f'<path d="{name}" fill="#10275f"/><path d="{sub}" fill="#3d4a5c"/><path d="{gold}" fill="#b97b0c"/></svg>')
open("og.svg", "w").write(og); png("og.svg", f"{pub}/og.png", 1200)
print("ok", W)
