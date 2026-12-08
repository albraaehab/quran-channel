#!/usr/bin/env python3
"""Thumbnails (1280x720) for an episode, in several styles.

Any Quran text on a thumbnail is taken from the verified reference by ayah + word range, never typed.
Usage: python3 scripts/thumbnail.py episodes/X.json
Spec section:
  "thumbnail": {"scene_clip": "raw/clips/wheat.webm", "at": 8,
                "title": "سورة الواقعة", "tagline": "آيات النعم",
                "ayah": 64, "words": [1, 5]}
"""
import html, json, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ROOT, AR_DIGITS, load_tanzil, load_qurancom, die  # noqa: E402

TW, TH = 1280, 720

BASE_CSS = """
@font-face { font-family: Q; src: url('file://{fonts}/AmiriQuran.woff2'); }
@font-face { font-family: A; src: url('file://{fonts}/Amiri.woff2'); }
@font-face { font-family: A; font-weight: 700; src: url('file://{fonts}/Amiri-Bold.woff2'); }
html,body { margin:0; width:1280px; height:720px; overflow:hidden; direction:rtl; }
.bg { position:absolute; inset:0; background:url('{bg}') center/cover; }
"""

STYLES = {
    # 1) big surah name over the scene
    "title": """
.shade { position:absolute; inset:0; background:linear-gradient(0deg, rgba(0,0,0,.55) 0%, rgba(0,0,0,.05) 55%); }
.t { position:absolute; bottom:150px; width:100%; text-align:center; font-family:A; font-weight:700; font-size:150px;
     color:#fff; text-shadow:0 4px 24px rgba(0,0,0,.8); line-height:1; }
.s { position:absolute; bottom:52px; width:100%; text-align:center; font-family:A; font-size:58px; color:#f3e3b5;
     text-shadow:0 2px 10px rgba(0,0,0,.9); }
""",
    # 2) a verse fragment in Quran script as the hook
    "ayah": """
.shade { position:absolute; inset:0; background:radial-gradient(ellipse 70% 60% at 50% 48%, rgba(0,0,0,.55), rgba(0,0,0,.12)); }
.q { position:absolute; top:120px; width:100%; text-align:center; font-family:Q; font-size:108px; color:#fff;
     line-height:1.7; text-shadow:0 3px 18px rgba(0,0,0,.85); padding:0 60px; box-sizing:border-box; }
.tag { position:absolute; bottom:40px; right:50px; font-family:A; font-weight:700; font-size:60px; color:#fff;
       background:rgba(0,0,0,.5); padding:4px 28px 10px; border-radius:12px; }
.rec { position:absolute; bottom:52px; left:50px; font-family:A; font-size:44px; color:#f3e3b5;
       text-shadow:0 2px 8px rgba(0,0,0,.9); }
""",
    # 3) calm split: scene on one side, solid panel with text
    "panel": """
.bg { left:0; right:auto; width:62%; }
.panel { position:absolute; top:0; bottom:0; right:0; width:38%; background:#14221c;
         display:flex; flex-direction:column; justify-content:center; align-items:center; text-align:center; }
.panel::before { content:''; position:absolute; top:0; bottom:0; left:-120px; width:120px;
                 background:linear-gradient(90deg, rgba(20,34,28,0), #14221c); }
.t { font-family:A; font-weight:700; font-size:96px; color:#fff; line-height:1.1; }
.line { width:120px; height:3px; background:#c9a75b; margin:22px 0; }
.s { font-family:A; font-size:50px; color:#e8d6a6; }
.r { font-family:A; font-size:40px; color:rgba(255,255,255,.75); margin-top:30px; }
""",
}


def body_for(style, ep, th, frag):
    t, tag = html.escape(th["title"]), html.escape(th.get("tagline", ""))
    rec = html.escape(ep["reciter_name"])
    if style == "title":
        return f'<div class="bg"></div><div class="shade"></div><div class="t">{t}</div><div class="s">{tag} · {rec}</div>'
    if style == "ayah":
        return (f'<div class="bg"></div><div class="shade"></div><div class="q"><span data-quran>{html.escape(frag)}</span></div>'
                f'<div class="tag">{t}</div><div class="rec">{rec}</div>')
    return (f'<div class="bg"></div><div class="panel"><div class="t">{t}</div><div class="line"></div>'
            f'<div class="s">{tag}</div><div class="r">{rec}</div></div>')


def main():
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    th = ep["thumbnail"]
    ref = load_tanzil(ep["surah"])
    if ref != load_qurancom(ep["surah"]):
        die("النص مش مطابق بين المصدرين")
    words = ref[th["ayah"]].split(" ")
    w0, w1 = th["words"]
    frag = " ".join(words[w0 - 1:w1])  # from the verified reference, never typed

    out = ROOT / "build" / ep["id"] / "thumbs"
    out.mkdir(parents=True, exist_ok=True)
    bg = out / "_bg.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(th["at"]), "-i", str(ROOT / th["scene_clip"]),
                    "-frames:v", "1", "-vf", f"scale={TW}:{TH}:force_original_aspect_ratio=increase,crop={TW}:{TH}",
                    "-q:v", "2", str(bg)], check=True)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        exe = "/opt/pw-browsers/chromium"
        b = p.chromium.launch(executable_path=exe) if Path(exe).exists() else p.chromium.launch()
        pg = b.new_page(viewport={"width": TW, "height": TH})
        for style, css in STYLES.items():
            page = out / "_page.html"
            full_css = (BASE_CSS + css).replace("{fonts}", str(ROOT / "fonts")).replace("{bg}", bg.as_uri())
            page.write_text(f"<html><head><meta charset='utf-8'><style>{full_css}</style></head>"
                            f"<body>{body_for(style, ep, th, frag)}</body></html>", encoding="utf-8")
            pg.goto(page.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(200)
            if style == "ayah" and pg.eval_on_selector("[data-quran]", "e => e.textContent") != frag:
                die("نص الآية في الثامبنيل مختلف عن المرجع")
            png = out / f"thumb_{style}.png"
            pg.screenshot(path=str(png))
            # YouTube limit is 2 MB: ship as high-quality JPEG
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "3", str(out / f"thumb_{style}.jpg")], check=True)
            png.unlink()
        b.close()
    for f in sorted(out.glob("thumb_*.jpg")):
        print(f"✅ {f}  ({f.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
