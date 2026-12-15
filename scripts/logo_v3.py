"""Logo system v3 for «أفلا يتفكرون»: a real mark (vector, flat, works small and as a watermark) + lockups.

Mark: a crescent holding a mountain range, with an eight-point star above — the night sky and the earth,
«أفلا يتفكرون» in one sign. Pure geometry, so it is an SVG that scales to any size.
Outputs (brand/v3/): mark.svg, mark_gold.png, mark_white.png (watermark), lockup_h.png, lockup_v.png (transparent),
profile.png (800x800, circle-safe), watermark_white.png (small white mark + name for videos)."""
import math
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
F = ROOT / "fonts"
OUT = ROOT / "brand/v3"
GOLD = """<linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbe7a8"/>
<stop offset=".55" stop-color="#e0ad4f"/><stop offset="1" stop-color="#b07a24"/></linearGradient>"""


def star(cx, cy, R):
    r = R * math.cos(math.pi / 4) / math.cos(math.pi / 8)
    return " ".join(f"{cx + (R if k % 2 == 0 else r) * math.cos(-math.pi / 2 + k * math.pi / 8):.2f},"
                    f"{cy + (R if k % 2 == 0 else r) * math.sin(-math.pi / 2 + k * math.pi / 8):.2f}" for k in range(16))


RIDGE = ("M70,410 L150,330 Q160,322 170,330 L196,352 L252,262 Q262,248 272,262 L300,300 L318,284 Q326,276 334,284 "
         "L376,330 L396,318 Q404,312 412,320 L470,410 Z")
BACK = "M60,410 L120,360 L160,378 L214,318 L250,346 L300,300 L350,336 L392,300 L446,356 L480,410 Z"
SNOW = ("M252,262 Q262,248 272,262 L284,280 L272,276 L263,290 L254,278 L242,284 Z "
        "M318,284 Q326,276 334,284 L344,296 L334,294 L326,302 L318,294 L310,298 Z")
METAL = """<linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#fff3c4"/>
<stop offset=".28" stop-color="#f0c66a"/><stop offset=".5" stop-color="#c8913a"/><stop offset=".72" stop-color="#f3d488"/>
<stop offset="1" stop-color="#9c6a1f"/></linearGradient>
<linearGradient id="g2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e9c37a"/><stop offset="1" stop-color="#8d6020"/></linearGradient>
<linearGradient id="gw" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d9ac55" stop-opacity=".85"/>
<stop offset="1" stop-color="#d9ac55" stop-opacity=".15"/></linearGradient>"""


def mark(fill="url(#g)", size=512, defs=True):
    """The crescent holds the mountains and their reflection in still water: reflection is what «يتفكرون» asks.
    defs=False gives the flat one-colour version (watermark, print)."""
    flat = not defs
    f2 = fill if flat else "url(#g2)"
    fw = fill if flat else "url(#gw)"
    snow = "" if flat else f'<path d="{SNOW}" fill="#fff8e0" opacity=".9"/>'
    engrave = "" if flat else ('<circle cx="256" cy="256" r="206" fill="none" stroke="#7a5216" stroke-width="3" opacity=".55" mask="url(#cres)"/>')
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 512 512" style="width:100%;height:100%;display:block">
<defs>{METAL if defs else ""}
<mask id="cres"><circle cx="256" cy="256" r="220" fill="#fff"/><circle cx="334" cy="196" r="196" fill="#000"/></mask>
<clipPath id="disc"><circle cx="256" cy="256" r="220"/></clipPath>
<mask id="gap"><rect width="512" height="512" fill="#fff"/>
 <path d="{RIDGE}" fill="none" stroke="#000" stroke-width="22" stroke-linejoin="round"/>
 <rect x="0" y="404" width="512" height="120" fill="#000"/></mask>
<clipPath id="water"><rect x="0" y="420" width="512" height="100"/></clipPath>
<mask id="ripple"><rect width="512" height="512" fill="#fff"/>
 {"".join(f'<rect x="0" y="{y}" width="512" height="{h}" fill="#000"/>' for y, h in ((432, 5), (452, 6), (470, 7), (486, 8)))}</mask>
<filter id="st" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="0" stdDeviation="{0 if flat else 6}" flood-color="#ffe7a0" flood-opacity="{0 if flat else .8}"/></filter>
</defs>
<g mask="url(#gap)"><rect width="512" height="512" fill="{fill}" mask="url(#cres)"/>{engrave}</g>
<g clip-path="url(#disc)">
 <path d="{BACK}" fill="{f2}" opacity="{1 if flat else .55}"/>
 <path d="{RIDGE}" fill="{fill}"/>{snow}
 <g mask="url(#ripple)"><g transform="translate(0,420) scale(1,-0.52) translate(0,-410)"><path d="{RIDGE}" fill="{fw}" opacity="{.7 if flat else 1}"/></g></g>
</g>
<g clip-path="url(#water)"><circle cx="256" cy="256" r="217" fill="none" stroke="{fill}" stroke-width="6"/></g>
<g filter="url(#st)"><polygon points="{star(332, 150, 34)}" fill="{fill}"/>
 <circle cx="332" cy="150" r="{0 if flat else 9}" fill="#fff6d8"/></g>
</svg>"""


CSS = (f"@font-face {{ font-family: R; src: url('file://{F}/display/ArefRuqaa-Bold.woff2'); }}"
       f"@font-face {{ font-family: A; src: url('file://{F}/Amiri.woff2'); }} html,body{{margin:0;background:transparent}}")


def page(w, h, body, bg="transparent"):
    return w, h, f"<div style='width:{w}px;height:{h}px;background:{bg};position:relative'>{body}</div>"


def lockup_h(color="#fff"):
    return page(1600, 520, f"""<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:40px;direction:rtl">
 <div style="width:420px;height:420px">{mark()}</div>
 <div style="font-family:R;font-size:190px;color:{color};line-height:1;text-shadow:0 4px 18px rgba(0,0,0,.35)">أفلا يتفكرون</div></div>""")


def lockup_v(color="#fff"):
    return page(1000, 1000, f"""<div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center">
 <div style="width:520px;height:520px">{mark()}</div>
 <div style="font-family:R;font-size:150px;color:{color};line-height:1.2;margin-top:6px;text-shadow:0 4px 18px rgba(0,0,0,.35)">أفلا يتفكرون</div></div>""")


def profile():
    return page(800, 800, f"""<svg width="800" height="800" style="position:absolute;inset:0"><defs>
 <radialGradient id="bg" cx="50%" cy="40%" r="70%"><stop offset="0" stop-color="#173a57"/><stop offset="1" stop-color="#060f1c"/></radialGradient></defs>
 <rect width="800" height="800" fill="url(#bg)"/></svg>
 <div style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center">
 <div style="width:420px;height:420px;margin-top:-40px">{mark()}</div>
 <div style="font-family:R;font-size:104px;color:#fff;line-height:1.1;margin-top:6px">أفلا يتفكرون</div></div>""")


def watermark():
    return page(560, 160, f"""<div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;gap:16px;direction:rtl;opacity:.9">
 <div style="width:120px;height:120px">{mark(fill="#ffffff", defs=False)}</div>
 <div style="font-family:R;font-size:62px;color:#fff;line-height:1">أفلا يتفكرون</div></div>""")


def render(items):
    from playwright.sync_api import sync_playwright
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if __import__("os").path.exists("/opt/pw-browsers/chromium") else {}))
        for name, (w, h, body) in items.items():
            pg = b.new_page(viewport={"width": w, "height": h})
            f = OUT / "_p.html"
            f.write_text(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
            pg.goto(f.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
            pg.screenshot(path=str(OUT / f"{name}.png"), omit_background=True)
            pg.close()
        f.unlink(); b.close()


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "mark.svg").write_text(mark(), encoding="utf-8")
    render({"mark_gold": page(1024, 1024, f"<div style='width:1024px;height:1024px'>{mark(size=1024)}</div>"),
            "mark_white": page(1024, 1024, f"<div style='width:1024px;height:1024px'>{mark(fill='#ffffff', size=1024, defs=False)}</div>"),
            "lockup_h": lockup_h(), "lockup_v": lockup_v(), "profile": profile(), "watermark_white": watermark()})
    print("ok")
