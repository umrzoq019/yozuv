"""Chrome Web Store / Edge Add-ons images: 1280x800 screenshots and the 440x280 promo tile.

    pip install playwright pillow && python -m playwright install chromium
    python tools/store/make_assets.py          # writes docs/store/*.png

Screenshots come from the real extension running in Chromium; captions are drawn with Pillow.
"""
import json, shutil, tempfile, threading
from functools import partial
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from yozuv import to_new   # captions are written in 1995 Latin and shown in the new alphabet

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "store"
FONT = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
FONT_REG = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
COBALT, TURQ, GOLD, INK = (13, 42, 110), (18, 160, 176), (245, 181, 63), (16, 35, 63)

PAGE = """<!doctype html><meta charset="utf-8"><title>Xat</title>
<style>body{font:18px/1.6 system-ui,sans-serif;margin:0;background:#f4f6fa;color:#10233f}
.bar{height:56px;background:#fff;border-bottom:1px solid #dde3ec;display:flex;align-items:center;padding:0 24px;font-weight:700;color:#5b6b80}
.card{max-width:720px;margin:36px auto;background:#fff;border-radius:16px;padding:28px 32px;box-shadow:0 6px 24px rgb(16 35 63/.08)}
label{font-weight:600;font-size:15px;color:#5b6b80}textarea{width:100%;height:220px;margin-top:8px;padding:14px;border:1px solid #cfd7e3;border-radius:12px;font:inherit;box-sizing:border-box}
button{margin-top:14px;padding:10px 22px;border:0;border-radius:10px;background:#1a73e8;color:#fff;font:600 16px system-ui}</style>
<div class="bar">Pochta · Yangi xat</div><div class="card"><label>Xat matni</label>
<textarea id="ta">Ҳурматли ҳамкасблар! Ўзбекистон Республикаси Президентининг қарорига кўра, 22-апрелдан бошлаб барча ҳужжатлар янги алифбода тайёрланади. Илтимос, шаҳар бўйича ҳисоботни чоршанба кунигача юборинг.</textarea>
<button>Yuborish</button></div>"""


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def frame(shot: Image.Image, title: str, sub: str) -> Image.Image:
    W, H = 1280, 800
    bg = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(bg)
    for y in range(H):                                  # cobalt to turquoise
        t = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(COBALT[i] + (TURQ[i] - COBALT[i]) * t) for i in range(3)))
    d.text((60, 52), to_new(title, ["Alt", "Shift", "Y"]), font=ImageFont.truetype(FONT, 46), fill="white")
    d.text((62, 118), to_new(sub), font=ImageFont.truetype(FONT_REG, 24), fill=(214, 230, 255))
    shot = shot.convert("RGB")
    shot.thumbnail((W - 120, H - 210))
    x, y = (W - shot.width) // 2, 180
    mask = Image.new("L", shot.size, 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, *shot.size), 18, fill=255)
    bg.paste(shot, (x, y), mask)
    return bg


def promo() -> Image.Image:
    W, H = 440, 280
    im = Image.new("RGB", (W, H)); d = ImageDraw.Draw(im)
    for x in range(W):
        t = x / W
        d.line([(x, 0), (x, H)], fill=tuple(int(COBALT[i] + (TURQ[i] - COBALT[i]) * t) for i in range(3)))
    icon = Image.open(ROOT / "extension" / "icons" / "icon-128.png").convert("RGBA").resize((96, 96))
    im.paste(icon, (32, 40), icon)
    d.text((146, 52), "yozuv", font=ImageFont.truetype(FONT, 58), fill="white")
    d.text((34, 168), "Kirill · Lotin · Yangi alifbo", font=ImageFont.truetype(FONT_REG, 22), fill=(214, 230, 255))
    d.text((34, 206), "Ö Ğ Ş Ç", font=ImageFont.truetype(FONT, 34), fill=GOLD)
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp())
    ext = tmp / "ext"; shutil.copytree(ROOT / "extension", ext)
    for lang in ("en", "ru"):                       # headless Chromium ignores the UI language: show Uzbek
        shutil.rmtree(ext / "_locales" / lang)
    m = json.loads((ext / "manifest.json").read_text()); m["host_permissions"] = ["http://127.0.0.1/*"]
    (ext / "manifest.json").write_text(json.dumps(m))
    site = tmp / "site"; site.mkdir(); (site / "index.html").write_text(PAGE, encoding="utf-8")
    srv = HTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(site)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(str(tmp / "prof"), headless=True, executable_path=p.chromium.executable_path, viewport={"width": 1200, "height": 720},
              device_scale_factor=2, locale="uz-UZ", env={"LANG": "uz_UZ.UTF-8", "LANGUAGE": "uz"},
              args=["--headless=new", f"--disable-extensions-except={ext}", f"--load-extension={ext}", "--lang=uz"])
        worker = ctx.service_workers[0] if ctx.service_workers else ctx.wait_for_event("serviceworker")
        page = ctx.new_page(); page.goto(f"http://127.0.0.1:{srv.server_port}/")
        page.screenshot(path=str(tmp / "before.png"))
        page.focus("#ta"); page.evaluate("document.querySelector('#ta').setSelectionRange(0, 0)")
        worker.evaluate("""async () => { const [tab] = await chrome.tabs.query({ url: "http://127.0.0.1/*" }); await self.convertInPage(tab, 0, "new"); }""")
        page.wait_for_timeout(300)
        page.screenshot(path=str(tmp / "after.png"))
        ext_id = worker.url.split("/")[2]
        pop = ctx.new_page(); pop.set_viewport_size({"width": 368, "height": 420})
        pop.goto(f"chrome-extension://{ext_id}/popup.html")
        pop.fill("#in", "Тошкент шаҳар, қўшиқ ва чой")
        pop.wait_for_timeout(200)
        pop.screenshot(path=str(tmp / "popup.png"))
        ctx.close()
    srv.shutdown()
    frame(Image.open(tmp / "before.png"), "Matnni belgilang yoki Alt+Shift+Y", "Istalgan saytda: pochta, hujjatlar, ijtimoiy tarmoqlar").save(OUT / "screenshot-1.png")
    frame(Image.open(tmp / "after.png"), "Bir zumda yangi alifboda", "Matn shu joyning oʻzida oʻgiriladi. Hech narsa yuborilmaydi.").save(OUT / "screenshot-2.png")
    pop = Image.open(tmp / "popup.png").convert("RGB")
    canvas = Image.new("RGB", (1800, 1120), (243, 246, 251)); canvas.paste(pop, ((1800 - pop.width) // 2, (1120 - pop.height) // 2))
    frame(canvas, "Tez oʻgirgich doim yoningizda", "Kengaytma tugmasini bosing: kirill, lotin yoki yangi alifbo").save(OUT / "screenshot-3.png")
    promo().save(OUT / "promo-440x280.png")
    print("written to", OUT)


if __name__ == "__main__":
    main()
