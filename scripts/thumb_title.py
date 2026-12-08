#!/usr/bin/env python3
"""Title thumbnail (1280x720): scene + small "سورة" over big surah name + soft shade + optional
transparent geometric-pattern band behind the text + optional duration pill.
Usage: python3 scripts/thumb_title.py OUT.jpg CLIP SECONDS "الواقعة" "الشيخ ..." [--tagline ...]
       [--font aref|reem] [--band] [--duration "ساعة كاملة"]"""
import argparse, html, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from girih import girih_svg  # noqa: E402
FONTS = {"aref": "display/ArefRuqaa-Bold.woff2", "reem": "display/ReemKufi-Bold.woff2"}

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("clip"); ap.add_argument("at", type=float)
ap.add_argument("name"); ap.add_argument("reciter")
ap.add_argument("--tagline", default=""); ap.add_argument("--font", default="aref")
ap.add_argument("--band", action="store_true"); ap.add_argument("--duration", default="")
a = ap.parse_args()
out = Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
bg = out.with_suffix(".bg.jpg")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.at), "-i", str(ROOT / a.clip), "-frames:v", "1", "-vf",
                "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=contrast=1.05:saturation=1.12",
                "-q:v", "2", str(bg)], check=True)
band = ""
if a.band:  # light strapwork on transparent ground, faded at the top edge
    svg = girih_svg(1280, 330, bg="none", strap="#ffffff", inner="#000000", side=40, strap_w=9, inner_w=4)
    band = f'<div class="band">{svg}</div>'
sub = " · ".join(x for x in (html.escape(a.tagline), html.escape(a.reciter)) if x)
dur = f'<div class="dur">{html.escape(a.duration)}</div>' if a.duration else ""
page = f"""<html><head><meta charset="utf-8"><style>
@font-face {{ font-family:T; src:url('file://{ROOT}/fonts/{FONTS[a.font]}'); }}
@font-face {{ font-family:A; src:url('file://{ROOT}/fonts/Amiri.woff2'); }}
@font-face {{ font-family:A; font-weight:700; src:url('file://{ROOT}/fonts/Amiri-Bold.woff2'); }}
html,body{{margin:0;width:1280px;height:720px;overflow:hidden;direction:rtl}}
.bg{{position:absolute;inset:0;background:url('{bg.as_uri()}') center/cover}}
.shade{{position:absolute;inset:0;background:linear-gradient(0deg,rgba(0,0,0,.78) 0%,rgba(0,0,0,.5) 28%,rgba(0,0,0,.12) 55%,rgba(0,0,0,0) 70%)}}
.band{{position:absolute;left:0;right:0;bottom:0;height:330px;opacity:.30;
      -webkit-mask-image:linear-gradient(0deg,#000 55%,transparent 100%)}}
.band svg{{display:block}}
.box{{position:absolute;bottom:38px;width:100%;text-align:center}}
.s{{font-family:T;font-size:60px;color:#f3e3b5;line-height:1;text-shadow:0 2px 12px rgba(0,0,0,.8)}}
.n{{font-family:T;font-size:178px;color:#fff;line-height:1.05;margin-top:-4px;
   text-shadow:0 4px 24px rgba(0,0,0,.8),0 0 2px rgba(0,0,0,.6)}}
.sub{{font-family:A;font-size:44px;color:#f3e3b5;margin-top:6px;text-shadow:0 2px 10px rgba(0,0,0,.9)}}
.dur{{position:absolute;top:28px;right:30px;font-family:A;font-weight:700;font-size:40px;color:#fff;
     background:rgba(0,0,0,.55);padding:2px 24px 10px;border-radius:10px;border-bottom:3px solid #d9ae55}}
</style></head><body><div class="bg"></div><div class="shade"></div>{band}{dur}
<div class="box"><div class="s">سورة</div><div class="n">{html.escape(a.name)}</div><div class="sub">{sub}</div></div>
</body></html>"""
pf = out.with_suffix(".html"); pf.write_text(page, encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto(pf.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
    assert pg.evaluate("document.fonts.check('100px T')"), "font not loaded"
    png = out.with_suffix(".png"); pg.screenshot(path=str(png)); b.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "2", str(out)], check=True)
for f in (png, pf, bg): f.unlink()
print(out, out.stat().st_size // 1024, "KB")
