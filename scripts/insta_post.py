"""Instagram post image (1080x1350): a real scene frame + a Quran ayah (pulled from the reference text) or a hadith.

python scripts/insta_post.py OUT.jpg CLIP AT --ayah 9:36 --kicker "الأشهر الحرم"
python scripts/insta_post.py OUT.jpg CLIP AT --text "..." --source "رواه البخاري ومسلم" --kicker "..."
Drawn text is read back from the page and compared to the reference before saving."""
import argparse, html, json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("clip"); ap.add_argument("at", type=float)
ap.add_argument("--ayah"); ap.add_argument("--text"); ap.add_argument("--source", default="")
ap.add_argument("--kicker", default=""); ap.add_argument("--sname", default=""); ap.add_argument("--size", type=int, default=0)
a = ap.parse_args()
W, H = 1080, 1350

if a.ayah:
    s, n = a.ayah.split(":")
    ref = [l.rstrip("\n").split("|") for l in open(ROOT / "raw/tanzil_uthmani.txt", encoding="utf-8") if l.count("|") >= 2]
    body = [x[2] for x in ref if x[0] == s and x[1] == n][0]
    sname = a.sname
    source = f"سورة {sname} · الآية {str(n).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))}"
    cls, font = "q", 64
else:
    body, source, cls, font = a.text, a.source, "h", 54
font = a.size or font

bg = ROOT / "build/_insta_bg.jpg"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.at), "-i", a.clip, "-frames:v", "1", "-vf",
                f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H}", "-q:v", "2", str(bg)], check=True)
F = ROOT / "fonts"
page = f"""<!doctype html><html dir="rtl"><head><meta charset="utf-8"><style>
@font-face {{ font-family: Q; src: url('file://{F}/AmiriQuran.woff2'); }}
@font-face {{ font-family: A; src: url('file://{F}/Amiri.woff2'); }}
@font-face {{ font-family: K; src: url('file://{F}/display/ReemKufi-Bold.woff2'); }}
body {{ margin:0; width:{W}px; height:{H}px; background:url('file://{bg}') center/cover; overflow:hidden; }}
.shade {{ position:absolute; inset:0; background:radial-gradient(ellipse 90% 60% at 50% 50%, rgba(0,0,0,.55), rgba(0,0,0,.30) 70%, rgba(0,0,0,.15)); }}
.box {{ position:absolute; left:90px; right:90px; top:0; bottom:0; display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center; color:#fff; text-shadow:0 2px 16px rgba(0,0,0,.9); }}
.k {{ font-family:K; font-size:40px; color:#f3e3b5; margin-bottom:34px; letter-spacing:1px; }}
.q {{ font-family:Q; font-size:{font}px; line-height:2.0; }}
.h {{ font-family:A; font-size:{font}px; line-height:1.9; }}
.src {{ font-family:A; font-size:34px; color:rgba(243,227,181,.95); margin-top:30px; }}
.line {{ width:120px; height:2px; background:rgba(243,227,181,.7); margin:26px auto 0; }}
</style></head><body><div class="shade"></div><div class="box">
{f'<div class="k">{html.escape(a.kicker)}</div>' if a.kicker else ''}
<div class="{cls}" id="t">{html.escape(body)}</div><div class="line"></div><div class="src">{html.escape(source)}</div>
</div></body></html>"""
pf = ROOT / "build/_insta.html"; pf.write_text(page, encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if os.path.exists("/opt/pw-browsers/chromium") else {}))
    pg = b.new_page(viewport={"width": W, "height": H})
    pg.goto(pf.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(400)
    drawn = pg.eval_on_selector("#t", "e => e.textContent")
    assert drawn == body, "drawn text differs from the reference"
    r = pg.eval_on_selector(".box", "e => { const c=[...e.children].map(x=>x.getBoundingClientRect()); return [Math.min(...c.map(b=>b.top)), Math.max(...c.map(b=>b.bottom))] }")
    assert r[0] > 140 and r[1] < H - 170, f"text does not fit ({r})"
    png = Path(a.out).with_suffix(".png"); pg.screenshot(path=str(png)); b.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "2", a.out], check=True)
png.unlink()
print("ok", a.out)
