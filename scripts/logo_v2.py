"""Logo options v2 for «أفلا يتفكرون» (800x800, safe inside the YouTube circle). Painted look made with SVG:
layered mountain silhouettes, sky gradients, sun glow, and paper/paint texture from feTurbulence. OFL fonts only."""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
F = ROOT / "fonts"

PAINT = """<filter id="paint" x="0" y="0" width="100%" height="100%">
 <feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="3" seed="7" result="n"/>
 <feColorMatrix in="n" type="saturate" values="0" result="g"/>
 <feComponentTransfer in="g" result="g2"><feFuncA type="linear" slope="0.10"/></feComponentTransfer>
 <feBlend in="SourceGraphic" in2="g2" mode="multiply"/></filter>
<filter id="brush"><feTurbulence type="fractalNoise" baseFrequency="0.012 0.06" numOctaves="2" seed="3"/>
 <feDisplacementMap in="SourceGraphic" scale="14"/></filter>
<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="28"/></filter>
<filter id="sh" x="-20%" y="-20%" width="140%" height="140%"><feDropShadow dx="0" dy="6" stdDeviation="8" flood-opacity=".55"/></filter>
<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fdf0c2"/>
 <stop offset=".5" stop-color="#e0b25a"/><stop offset="1" stop-color="#a87526"/></linearGradient>"""

MOUNTAINS = """
<path filter="url(#brush)" d="M-40,520 C80,440 150,380 230,410 C300,435 330,350 420,330 C500,312 560,390 640,370 C720,350 780,400 860,380 L860,860 L-40,860 Z" fill="{m1}"/>
<path filter="url(#brush)" d="M-40,600 C60,540 140,500 240,530 C330,556 380,470 470,470 C560,470 600,540 700,520 C780,505 820,540 860,530 L860,860 L-40,860 Z" fill="{m2}"/>
<path filter="url(#brush)" d="M-40,680 C80,640 200,610 320,640 C420,665 520,610 640,625 C740,638 800,660 860,650 L860,860 L-40,860 Z" fill="{m3}"/>"""


def option_a():
    """Painted dawn seal: sky, sun, three mountain layers, name in Kufi; thin gold ring."""
    return f"""<svg width="800" height="800" viewBox="0 0 800 800"><defs>{PAINT}
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0b2436"/><stop offset=".45" stop-color="#1d5a63"/>
<stop offset=".72" stop-color="#e9a95c"/><stop offset="1" stop-color="#f6d590"/></linearGradient>
<clipPath id="c"><circle cx="400" cy="400" r="400"/></clipPath></defs>
<rect width="800" height="800" fill="#0b2436"/>
<g clip-path="url(#c)" filter="url(#paint)">
<rect width="800" height="800" fill="url(#sky)"/>
<circle cx="400" cy="390" r="130" fill="#ffe7a6" filter="url(#glow)" opacity=".95"/>
<circle cx="400" cy="390" r="64" fill="#fff4d2"/>
<g transform="translate(0,90)">{MOUNTAINS.format(m1="#2f5a55", m2="#1b3c3c", m3="#0d2326")}</g>
<rect y="600" width="800" height="200" fill="#081a1c" opacity=".45"/>
</g>
<circle cx="400" cy="400" r="384" fill="none" stroke="url(#gold)" stroke-width="10"/>
<text x="400" y="690" text-anchor="middle" font-family="K" font-size="96" fill="#fff" filter="url(#sh)">أفلا يتفكرون</text>
</svg>"""


def option_b():
    """Emblem: gold eight-point star with a painted landscape inside, name in gold under it, on deep green."""
    import math
    R, r = 250, 250 * math.cos(math.pi / 4) / math.cos(math.pi / 8)
    pts = " ".join(f"{400 + (R if k % 2 == 0 else r) * math.cos(-math.pi / 2 + k * math.pi / 8):.1f},"
                   f"{330 + (R if k % 2 == 0 else r) * math.sin(-math.pi / 2 + k * math.pi / 8):.1f}" for k in range(16))
    return f"""<svg width="800" height="800" viewBox="0 0 800 800"><defs>{PAINT}
<radialGradient id="bg" cx="50%" cy="40%" r="70%"><stop offset="0" stop-color="#0f4a3c"/><stop offset="1" stop-color="#021612"/></radialGradient>
<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#123a52"/><stop offset=".6" stop-color="#e7a85a"/>
<stop offset="1" stop-color="#f7dc9b"/></linearGradient>
<clipPath id="star"><polygon points="{pts}"/></clipPath></defs>
<rect width="800" height="800" fill="url(#bg)"/>
<g clip-path="url(#star)" filter="url(#paint)">
<rect width="800" height="800" fill="url(#sky)"/>
<circle cx="400" cy="290" r="95" fill="#ffe9ad" filter="url(#glow)"/><circle cx="400" cy="290" r="46" fill="#fff6da"/>
<g transform="translate(0,-20)">{MOUNTAINS.format(m1="#2c5650", m2="#173a36", m3="#0a2220")}</g>
</g>
<polygon points="{pts}" fill="none" stroke="url(#gold)" stroke-width="10" filter="url(#sh)"/>
<text x="400" y="690" text-anchor="middle" font-family="K" font-size="104" fill="url(#gold)" filter="url(#sh)">أفلا يتفكرون</text>
</svg>"""


def option_c():
    """Calligraphy on painted night sky: big Ruqaa name, crescent, stars; watercolor texture."""
    stars = "".join(f'<circle cx="{x}" cy="{y}" r="{s}" fill="#fff" opacity="{o}"/>' for x, y, s, o in
                    [(170, 190, 3, .9), (260, 130, 2, .7), (560, 150, 2.5, .8), (640, 230, 2, .6), (120, 300, 2, .6),
                     (680, 330, 3, .8), (330, 90, 1.8, .6), (470, 110, 2, .7), (220, 250, 1.5, .5), (600, 90, 1.6, .5)])
    return f"""<svg width="800" height="800" viewBox="0 0 800 800"><defs>{PAINT}
<radialGradient id="ns" cx="50%" cy="35%" r="75%"><stop offset="0" stop-color="#1f4f6b"/><stop offset=".6" stop-color="#0c2238"/>
<stop offset="1" stop-color="#050d18"/></radialGradient></defs>
<g filter="url(#paint)"><rect width="800" height="800" fill="url(#ns)"/>{stars}
<path d="M520,150 a70,70 0 1,0 40,128 a56,56 0 1,1 -40,-128 Z" fill="url(#gold)" filter="url(#sh)"/>
{MOUNTAINS.format(m1="#16384a", m2="#0d2636", m3="#081824")}</g>
<text x="400" y="470" text-anchor="middle" font-family="R" font-size="150" fill="#fff" filter="url(#sh)">أفلا يتفكرون</text>
<path d="M260,545 H370 M430,545 H540" stroke="#e0b25a" stroke-width="4" stroke-linecap="round"/>
<path d="M400,533 l12,12 l-12,12 l-12,-12 Z" fill="url(#gold)"/>
</svg>"""


def render(svgs, outdir):
    from playwright.sync_api import sync_playwright
    css = (f"@font-face {{ font-family: K; src: url('file://{F}/display/ReemKufi-Bold.woff2'); }}"
           f"@font-face {{ font-family: R; src: url('file://{F}/display/ArefRuqaa-Bold.woff2'); }} html,body{{margin:0}}")
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if __import__("os").path.exists("/opt/pw-browsers/chromium") else {}))
        pg = b.new_page(viewport={"width": 800, "height": 800})
        for name, svg in svgs.items():
            f = outdir / "_p.html"
            f.write_text(f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{svg}</body></html>", encoding="utf-8")
            pg.goto(f.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
            pg.screenshot(path=str(outdir / f"logo_{name}.png"))
        f.unlink(); b.close()


if __name__ == "__main__":
    out = ROOT / "brand"
    render({"a": option_a(), "b": option_b(), "c": option_c()}, out)
    print("ok")
