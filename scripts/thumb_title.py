#!/usr/bin/env python3
"""Title thumbnail (1280x720): scene + small "سورة" over big surah name + soft shade + optional
transparent geometric-pattern band behind the text + optional duration pill.
Usage: python3 scripts/thumb_title.py OUT.jpg CLIP SECONDS "الواقعة" "الشيخ ..." [--tagline ...]
       [--font aref|reem] [--band] [--duration "ساعة كاملة"]"""
import argparse, html, json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from girih import girih_svg  # noqa: E402
FONTS = {"aref": "display/ArefRuqaa-Bold.woff2", "reem": "display/ReemKufi-Bold.woff2"}

ap = argparse.ArgumentParser()
ap.add_argument("out"); ap.add_argument("clip"); ap.add_argument("at", type=float)
ap.add_argument("name"); ap.add_argument("reciter")
ap.add_argument("--tagline", default=""); ap.add_argument("--font", default="reem")
ap.add_argument("--label", default="سورة", help="small word above the name")
ap.add_argument("--sfont", default=None, help="font for the small word سورة (default: same as --font)")
ap.add_argument("--no-band", dest="band", action="store_false"); ap.add_argument("--duration", default="")
ap.add_argument("--video", default="", help="video file: duration label is computed from it")
a = ap.parse_args()


def duration_label(sec):
    """Arabic, rounded, natural: دقيقة / دقيقتان / ٥ دقائق / ١٥ دقيقة / ساعة / ساعة ونصف / ساعتان / ٣ ساعات"""
    d = lambda n: str(n).translate(str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩"))
    m = round(sec / 60)
    if sec >= 50 * 60:
        h = round(sec / 1800) / 2          # nearest half hour
        return {1: "ساعة", 1.5: "ساعة ونصف", 2: "ساعتان", 2.5: "ساعتان ونصف"}.get(h) or (
            (f"{d(int(h))} {'ساعات' if h < 11 else 'ساعة'}" + ("" if h == int(h) else " ونصف")))
    if m <= 1: return "دقيقة"
    if m == 2: return "دقيقتان"
    return f"{d(m)} دقائق" if m <= 10 else f"{d(m)} دقيقة"


if a.video and not a.duration:
    secs = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.video]))
    a.duration = duration_label(secs)
out = Path(a.out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
bg = out.with_suffix(".bg.jpg")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.at), "-i", str(ROOT / a.clip), "-frames:v", "1", "-vf",
                "scale=1280:720:force_original_aspect_ratio=increase,crop=1280:720,eq=contrast=1.05:saturation=1.12",
                "-q:v", "2", str(bg)], check=True)
band = ""
if a.band:  # light strapwork on transparent ground, faded at the top edge
    svg = girih_svg(1280, 330, bg="none", strap="#ffffff", inner="#000000", side=40, strap_w=9, inner_w=4)
    band = f'<div class="band">{svg}</div>'
clock = ('<svg class="clk" viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.5" fill="none" stroke="currentColor" stroke-width="2.2"/>'
         '<path d="M12 6.5V12l3.6 2.2" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/></svg>')
dur_part = f'<span class="nb">{clock}{html.escape(a.duration)}</span>' if a.duration else ""
sub = " · ".join(x for x in (dur_part, html.escape(a.tagline), html.escape(a.reciter)) if x)
dur = ""
page = f"""<html><head><meta charset="utf-8"><style>
@font-face {{ font-family:T; src:url('file://{ROOT}/fonts/{FONTS[a.font]}'); }}
@font-face {{ font-family:S; src:url('file://{ROOT}/fonts/{FONTS[a.sfont or a.font]}'); }}
@font-face {{ font-family:A; src:url('file://{ROOT}/fonts/Amiri.woff2'); }}
@font-face {{ font-family:A; font-weight:700; src:url('file://{ROOT}/fonts/Amiri-Bold.woff2'); }}
html,body{{margin:0;width:1280px;height:720px;overflow:hidden;direction:rtl}}
.bg{{position:absolute;inset:0;background:url('{bg.as_uri()}') center/cover}}
.shade{{position:absolute;inset:0;background:linear-gradient(0deg,rgba(0,0,0,.78) 0%,rgba(0,0,0,.5) 28%,rgba(0,0,0,.12) 55%,rgba(0,0,0,0) 70%)}}
.band{{position:absolute;left:0;right:0;bottom:0;height:380px;opacity:.38;mix-blend-mode:soft-light;
      -webkit-mask-image:linear-gradient(0deg,#000 0%,rgba(0,0,0,.8) 35%,transparent 100%)}}
.band svg{{display:block}}
.box{{position:absolute;bottom:40px;width:100%;text-align:center}}
.s{{font-family:S;font-size:60px;color:#f3e3b5;line-height:1.1;margin-bottom:22px;text-shadow:0 2px 12px rgba(0,0,0,.8)}}
.n{{font-family:T;font-size:178px;color:#fff;line-height:1.05;
   text-shadow:0 4px 24px rgba(0,0,0,.8),0 0 2px rgba(0,0,0,.6)}}
.sub{{font-family:A;font-size:44px;color:#f3e3b5;margin-top:6px;text-shadow:0 2px 10px rgba(0,0,0,.9)}}
.clk{{width:28px;height:28px;vertical-align:-3px;margin-left:8px}}
.nb{{white-space:nowrap}}
.dur{{position:absolute;top:28px;right:30px;font-family:A;font-weight:700;font-size:40px;color:#fff;
     background:rgba(0,0,0,.55);padding:2px 24px 10px;border-radius:10px;border-bottom:3px solid #d9ae55}}
</style></head><body><div class="bg"></div><div class="shade"></div>{band}{dur}
<canvas id="c" width="1280" height="720" style="position:absolute;inset:0"></canvas><div class="box"><div class="sub">{sub}</div></div><script>const NAME={json.dumps(a.name)}, LABEL={json.dumps(a.label)};</script>
</body></html>"""
pf = out.with_suffix(".html"); pf.write_text(page, encoding="utf-8")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if __import__("os").path.exists("/opt/pw-browsers/chromium") else {}))
    pg = b.new_page(viewport={"width": 1280, "height": 720})
    pg.goto(pf.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(300)
    gap = pg.evaluate("""async () => {
      await document.fonts.load('178px T', NAME); await document.fonts.load('60px S', LABEL);
      if (!document.fonts.check('178px T', NAME) || !document.fonts.check('60px S', LABEL)) return -999;
      const c = document.getElementById('c'), x = c.getContext('2d');
      x.direction = 'rtl'; x.textAlign = 'center';
      const base = 572;                       // baseline of the big name (sub line sits below)
      x.font = '178px T'; const mn = x.measureText(NAME);
      x.font = '60px S';  const ms = x.measureText(LABEL);
      const gap = 26;
      const sBase = base - mn.actualBoundingBoxAscent - gap - ms.actualBoundingBoxDescent;
      x.shadowColor = 'rgba(0,0,0,.8)'; x.shadowBlur = 24; x.shadowOffsetY = 4;
      x.font = '178px T'; x.fillStyle = '#fff'; x.fillText(NAME, 640, base);
      x.shadowBlur = 12; x.font = '60px S'; x.fillStyle = '#f3e3b5'; x.fillText(LABEL, 640, sBase);
      // verify: bottom of سورة ink is above top of name ink
      return (base - mn.actualBoundingBoxAscent) - (sBase + ms.actualBoundingBoxDescent);
    }""")
    assert gap >= 20, f"سورة too close to the name ({gap}px)"
    png = out.with_suffix(".png"); pg.screenshot(path=str(png)); b.close()
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "2", str(out)], check=True)
for f in (png, pf, bg): f.unlink()
print(out, out.stat().st_size // 1024, "KB")
