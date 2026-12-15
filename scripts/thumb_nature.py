#!/usr/bin/env python3
"""Nature thumbnail (1280x720): strong real scene + calligraphic surah name + small reciter pill.
Based on research/thumbnails.md. Surah *names* are titles (not Quran text); no ayah text is drawn here.
Usage: python3 scripts/thumb_nature.py OUT.jpg CLIP SECONDS "اسم السورة بالتشكيل" "القارئ" [--font ruwudu|amiriq]
       [--pill "تلاوة هادئة قبل النوم"] [--pos top|center] [--gold]"""
import argparse, html, subprocess
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
FONTS = {"ruwudu": "display/Ruwudu-Bold.woff2", "amiriq": "AmiriQuran.woff2"}

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("clip"); ap.add_argument("at", type=float)
ap.add_argument("name"); ap.add_argument("reciter")
ap.add_argument("--font", default="ruwudu"); ap.add_argument("--pill", default="")
ap.add_argument("--pos", default="top"); ap.add_argument("--gold", action="store_true")
a = ap.parse_args()
out = Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
bg = out.with_suffix(".bg.jpg")
# graded frame: a bit more contrast and colour, like the top nature thumbnails
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.at), "-i", str(ROOT / a.clip), "-frames:v", "1", "-vf",
                "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=contrast=1.08:saturation=1.22:gamma=1.02,unsharp=5:5:0.6",
                "-q:v", "2", str(bg)], check=True)
fill = ("background:linear-gradient(180deg,#fff6dc 0%,#f1cf7a 45%,#c9962f 100%);-webkit-background-clip:text;color:transparent;"
        if a.gold else "color:#fff;")
top = "70px" if a.pos == "top" else "190px"
shade = ("linear-gradient(180deg, rgba(0,0,0,.45) 0%, rgba(0,0,0,.12) 45%, rgba(0,0,0,0) 65%)" if a.pos == "top"
         else "radial-gradient(ellipse 60% 45% at 50% 42%, rgba(0,0,0,.42), rgba(0,0,0,0))")
pill = f'<div class="pill">{html.escape(a.pill)}</div>' if a.pill else ""
page = f"""<html><head><meta charset="utf-8"><style>
@font-face {{ font-family:N; src:url('file://{ROOT}/fonts/{FONTS[a.font]}'); }}
@font-face {{ font-family:A; font-weight:700; src:url('file://{ROOT}/fonts/Amiri-Bold.woff2'); }}
html,body{{margin:0;width:1280px;height:720px;overflow:hidden;direction:rtl}}
.bg{{position:absolute;inset:0;background:url('{bg.as_uri()}') center/cover}}
.sh{{position:absolute;inset:0;background:{shade}}}
.vig{{position:absolute;inset:0;box-shadow:inset 0 0 160px rgba(0,0,0,.45)}}
.box{{position:absolute;top:{top};width:100%;text-align:center}}
.name{{display:inline-block;font-family:N;font-size:{200 if a.font == 'ruwudu' else 170}px;line-height:1.25;{fill}
      filter:drop-shadow(0 4px 10px rgba(0,0,0,.65)) drop-shadow(0 0 2px rgba(0,0,0,.5));padding:0 30px}}
.pill{{display:inline-block;margin-top:6px;font-family:A;font-weight:700;font-size:44px;color:#1b1407;
      background:linear-gradient(180deg,#f6dc9a,#d9ae55);padding:4px 34px 12px;border-radius:40px;
      box-shadow:0 4px 14px rgba(0,0,0,.45)}}
.rec{{position:absolute;bottom:34px;right:40px;font-family:A;font-weight:700;font-size:40px;color:#fff;
     background:rgba(0,0,0,.45);padding:2px 26px 10px;border-radius:12px;border-right:5px solid #d9ae55}}
.mark{{position:absolute;top:26px;left:30px;width:54px;height:54px;opacity:.9}}
</style></head><body><div class="bg"></div><div class="sh"></div><div class="vig"></div>
<div class="box"><div class="name">{html.escape(a.name)}</div><br>{pill}</div>
<div class="rec">{html.escape(a.reciter)}</div>
<svg class="mark" viewBox="0 0 54 54"><g fill="none" stroke="#f1d58f" stroke-width="2.4">
<rect x="11" y="11" width="32" height="32"/><rect x="11" y="11" width="32" height="32" transform="rotate(45 27 27)"/>
<circle cx="27" cy="27" r="7"/></g></svg>
</body></html>"""
pf = out.with_suffix(".html"); pf.write_text(page, encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if __import__("os").path.exists("/opt/pw-browsers/chromium") else {}))
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto(pf.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
    assert pg.evaluate("document.fonts.check('100px N')"), "font not loaded"
    png = out.with_suffix(".png"); pg.screenshot(path=str(png)); b.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "2", str(out)], check=True)
for f in (png, pf, bg): f.unlink()
print(out, out.stat().st_size // 1024, "KB")
