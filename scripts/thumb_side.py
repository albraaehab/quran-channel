"""Thumbnail, second style (1280x720): a real scene with its subject on the right, and on the left, over a soft dark fade,
a large calligraphic surah name with the reciter's name under it in gold.

python scripts/thumb_side.py OUT.jpg CLIP AT "سورة الكهف" "محمد صديق المنشاوي" [--top "فضيلة الشيخ"] [--note "يوم الجمعة"]"""
import argparse, html, os, subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("clip"); ap.add_argument("at", type=float)
ap.add_argument("title"); ap.add_argument("reciter")
ap.add_argument("--top", default="بصوت الشيخ"); ap.add_argument("--note", default="")
ap.add_argument("--flip", action="store_true", help="mirror the scene so its subject sits on the right")
a = ap.parse_args()

out = Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
bg = out.with_suffix(".bg.jpg")
vf = "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=contrast=1.06:saturation=1.1" + (",hflip" if a.flip else "")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.at), "-i", str(ROOT / a.clip), "-frames:v", "1", "-vf", vf,
                "-q:v", "2", str(bg)], check=True)
F = ROOT / "fonts"
note = f'<div class="note">{html.escape(a.note)}</div>' if a.note else ""
page = f"""<html><head><meta charset="utf-8"><style>
@font-face {{ font-family:R; src:url('file://{F}/display/ArefRuqaa-Bold.woff2'); }}
@font-face {{ font-family:A; src:url('file://{F}/Amiri.woff2'); }}
html,body{{margin:0;width:1280px;height:720px;overflow:hidden}}
.bg{{position:absolute;inset:0;background:url('{bg.as_uri()}') center/cover}}
.fade{{position:absolute;inset:0;background:linear-gradient(90deg,rgba(8,10,16,.92) 0%,rgba(8,10,16,.82) 34%,rgba(8,10,16,.35) 58%,rgba(8,10,16,0) 75%)}}
.box{{position:absolute;left:40px;width:640px;top:0;bottom:0;display:flex;flex-direction:column;justify-content:center;
     align-items:center;text-align:center;direction:rtl}}
.t{{font-family:R;font-size:150px;line-height:1.15;color:#fff;text-shadow:0 4px 26px rgba(0,0,0,.8)}}
.line{{width:300px;height:3px;margin:18px 0 22px;background:linear-gradient(90deg,transparent,#d9ae55,transparent)}}
.top{{font-family:A;font-size:34px;color:#e9dcc0;opacity:.9}}
.r{{font-family:R;font-size:70px;line-height:1.25;color:#e2bd6b;text-shadow:0 2px 14px rgba(0,0,0,.8)}}
.note{{font-family:A;font-size:34px;color:#fff;margin-top:14px;padding:2px 22px 8px;border:2px solid rgba(217,174,85,.7);border-radius:30px}}
</style></head><body><div class="bg"></div><div class="fade"></div>
<div class="box"><div class="t" id="t">{html.escape(a.title)}</div><div class="line"></div>
<div class="top">{html.escape(a.top)}</div><div class="r">{html.escape(a.reciter)}</div>{note}</div></body></html>"""
pf = out.with_suffix(".html"); pf.write_text(page, encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}))
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto(pf.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
    # the title must stay on one line inside the left block
    pg.evaluate("""() => { const t = document.getElementById('t'); let fs = 150;
                   while ((t.scrollWidth > 640 || t.getBoundingClientRect().height > 200) && fs > 80) { fs -= 6; t.style.fontSize = fs + 'px'; } }""")
    png = out.with_suffix(".png"); pg.screenshot(path=str(png)); b.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "2", str(out)], check=True)
for f in (png, pf, bg):
    f.unlink(missing_ok=True)
print("ok", out)
