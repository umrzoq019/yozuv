import subprocess, math

def dots_svg(kind, cx, cy, r, gap, color):
    out = []
    for sx in (-1, 1):
        x = cx + sx * gap / 2
        if kind == "circle":
            out.append(f'<circle cx="{x:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{color}"/>')
        elif kind == "diamond":
            out.append(f'<rect x="{x - r:.2f}" y="{cy - r:.2f}" width="{2*r:.2f}" height="{2*r:.2f}" rx="{r*0.18:.2f}" transform="rotate(45 {x:.2f} {cy:.2f})" fill="{color}"/>')
        elif kind == "square":
            out.append(f'<rect x="{x - r:.2f}" y="{cy - r:.2f}" width="{2*r:.2f}" height="{2*r:.2f}" rx="{r*0.35:.2f}" fill="{color}"/>')
    return "".join(out)

def icon(size=512, bg=("#0d2a6e", "#12a0b0"), ink="#ffffff", gold="#f5b53f", radius=0.225, full=False,
         R=0.205, W=0.105, dot="circle", dot_r=0.055, dot_gap=0.25, dot_space=0.075, group_scale=1.0, solid=None):
    S = size; g = group_scale
    R *= S * g; W *= S * g; dr = dot_r * S * g; dgap = dot_gap * S * g; dsp = dot_space * S * g
    total_h = 2 * dr + dsp + 2 * R + W
    top = (S - total_h) / 2
    dcy = top + dr
    ccy = top + 2 * dr + dsp + W / 2 + R
    cx = S / 2
    fill = solid or "url(#g)"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {S} {S}" width="{S}" height="{S}">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{bg[0]}"/><stop offset="1" stop-color="{bg[1]}"/></linearGradient></defs>'
            f'<rect width="{S}" height="{S}" rx="{0 if full else radius * S:.1f}" fill="{fill}"/>'
            f'<circle cx="{cx:.2f}" cy="{ccy:.2f}" r="{R:.2f}" fill="none" stroke="{ink}" stroke-width="{W:.2f}"/>'
            + dots_svg(dot, cx, dcy, dr, dgap, gold) + '</svg>')

if __name__ == "__main__":
    from PIL import Image
    V = {"Q1": dict(dot="circle"), "Q2": dict(dot="diamond", dot_r=0.05), "Q3": dict(dot="square", dot_r=0.05),
         "Q4": dict(dot="circle", W=0.125, R=0.2, dot_r=0.06, dot_gap=0.27)}
    for k, kw in V.items():
        open(f"{k}.svg", "w").write(icon(**kw))
        for w in (256, 32, 16): subprocess.run(["rsvg-convert", "-w", str(w), f"{k}.svg", "-o", f"{k}_{w}.png"], check=True)
    sheet = Image.new("RGB", (len(V) * 290, 340), "#f4f1ea")
    for i, k in enumerate(V):
        for w, (x, y) in ((256, (17, 17)), (32, (110, 290)), (16, (160, 298))):
            im = Image.open(f"{k}_{w}.png").convert("RGBA"); sheet.paste(im, (i * 290 + x, y), im)
    sheet.save("qsheet.png")
