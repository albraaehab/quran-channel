"""Channel logo (800x800) and banner (2560x1440) for «أفلا يتفكرون». Rendered with Chromium; OFL fonts only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from girih import pattern_paths
ROOT = Path(__file__).resolve().parent.parent
F = ROOT / "fonts"
GOLD = """<linearGradient id="gold" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fbeab0"/>
<stop offset=".5" stop-color="#d6a84e"/><stop offset="1" stop-color="#9a6c22"/></linearGradient>"""
CSS = f"""@font-face {{ font-family: K; src: url('file://{F}/display/ReemKufi-Bold.woff2'); }}
@font-face {{ font-family: A; src: url('file://{F}/Amiri.woff2'); }}
html,body {{ margin:0; }} .k {{ font-family:K; }}"""


def logo():
    pat = pattern_paths(800, 800, side=30, kind="12")
    return 800, 800, f"""<div style="position:relative;width:800px;height:800px">
<svg width="800" height="800" viewBox="0 0 800 800" style="position:absolute;inset:0"><defs>{GOLD}
<radialGradient id="g" cx="50%" cy="45%" r="60%"><stop offset="0" stop-color="#0f5a45"/><stop offset="1" stop-color="#03231a"/></radialGradient>
<clipPath id="c"><circle cx="400" cy="400" r="400"/></clipPath></defs>
<rect width="800" height="800" fill="url(#g)"/>
<g clip-path="url(#c)" opacity=".16"><path d="{pat}" fill="none" stroke="#e2bd6a" stroke-width="2"/></g>
<circle cx="400" cy="400" r="352" fill="none" stroke="url(#gold)" stroke-width="7"/>
<circle cx="400" cy="400" r="336" fill="none" stroke="url(#gold)" stroke-width="2"/>
</svg>
<div class="k" style="position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;
 text-shadow:0 4px 14px rgba(0,0,0,.55)">
 <div style="font-size:150px;line-height:1.05;color:#f6dc97">أفلا</div>
 <div style="font-size:150px;line-height:1.05;color:#fff">يتفكرون</div></div></div>"""


def banner():
    bg = (ROOT / "brand/_banner_bg.jpg").as_uri()
    return 2560, 1440, f"""<div style="position:relative;width:2560px;height:1440px;background:url('{bg}') center/cover">
<div style="position:absolute;inset:0;background:radial-gradient(ellipse 45% 32% at 50% 50%, rgba(0,0,0,.62), rgba(0,0,0,.35) 60%, rgba(0,0,0,.12))"></div>
<div style="position:absolute;left:507px;top:508px;width:1546px;height:423px;display:flex;flex-direction:column;
 align-items:center;justify-content:center;text-shadow:0 4px 18px rgba(0,0,0,.9), 0 0 40px rgba(0,0,0,.6)">
 <div class="k" style="font-size:150px;line-height:1.1;color:#fff">أفلا <span style="color:#f6dc97">يتفكرون</span></div>
 <div style="font-family:A;font-size:50px;color:#f3e3b5;margin-top:6px">تلاوات القرآن الكريم مع آيات الله في الكون</div>
</div></div>"""


def render(fn, out):
    from playwright.sync_api import sync_playwright
    w, h, body = fn()
    page = ROOT / "brand/_page.html"
    page.write_text(f"<html><head><meta charset='utf-8'><style>{CSS}</style></head><body dir='rtl'>{body}</body></html>", encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if __import__("os").path.exists("/opt/pw-browsers/chromium") else {}))
        pg = b.new_page(viewport={"width": w, "height": h})
        pg.goto(page.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
        pg.screenshot(path=str(out))
        b.close()
    page.unlink()


if __name__ == "__main__":
    render(logo, ROOT / "brand/logo.png")
    render(banner, ROOT / "brand/banner.png")
    print("ok")
