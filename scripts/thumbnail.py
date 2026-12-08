#!/usr/bin/env python3
"""Thumbnails (1280x720) for an episode.

Styles:
  title  - full scene, big surah name (font selectable)
  panel  - scene + side panel with Islamic geometric pattern, ornamental frame and divider (theme selectable)
No Quran text is typed here.

Usage:
  python3 scripts/thumbnail.py episodes/X.json                 # the episode's chosen style
  python3 scripts/thumbnail.py episodes/X.json --sampler       # fonts x themes, for choosing
Spec section:
  "thumbnail": {"scene_clip": "...", "at": 8, "title": "سورة الواقعة", "tagline": "...",
                "style": "panel", "font": "aref", "theme": "green"}
"""
import html, json, math, subprocess, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import ROOT  # noqa: E402

TW, TH = 1280, 720
FONTS = {  # display fonts for the surah name (all OFL-1.1)
    "amiri": ("Amiri-Bold.woff2", "أميري"),
    "aref": ("display/ArefRuqaa-Bold.woff2", "رقعة"),
    "reem": ("display/ReemKufi-Bold.woff2", "كوفي"),
    "messiri": ("display/ElMessiri-Bold.woff2", "المسيري"),
    "rakkas": ("display/Rakkas.woff2", "ركّاس"),
    "mirza": ("display/Mirza-Bold.woff2", "ميرزا"),
}
THEMES = {  # panel colour, ornament colour
    "green": ("#11241c", "#c9a75b"),
    "navy": ("#0e1a2c", "#c9a75b"),
    "maroon": ("#2a1216", "#d4b26a"),
}


def star_points(cx, cy, R, r, n=8, rot=math.pi / 8):
    pts = []
    for i in range(2 * n):
        rad = R if i % 2 == 0 else r
        a = rot + i * math.pi / n
        pts.append(f"{cx + rad * math.cos(a):.2f},{cy + rad * math.sin(a):.2f}")
    return " ".join(pts)


def pattern_svg(color, opacity=0.22, tile=96):
    """Seamless tile: 8-point stars at centre and corners joined by a lattice."""
    c, R, r = tile / 2, tile * 0.30, tile * 0.20
    stars = "".join(f'<polygon points="{star_points(x, y, R, r)}"/>'
                    for x, y in [(c, c), (0, 0), (tile, 0), (0, tile), (tile, tile)])
    octs = "".join(f'<polygon points="{star_points(x, y, R * 0.55, R * 0.55, n=4, rot=0)}"/>'
                   for x, y in [(c, 0), (0, c), (tile, c), (c, tile)])
    lines = f'<path d="M{c - R},{c} L0,{c} M{c + R},{c} L{tile},{c} M{c},{c - R} L{c},0 M{c},{c + R} L{c},{tile}"/>'
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{tile}" height="{tile}">'
           f'<g fill="none" stroke="{color}" stroke-width="1.3" opacity="{opacity}">{stars}{octs}{lines}</g></svg>')
    return "data:image/svg+xml;utf8," + svg.replace("#", "%23").replace('"', "'")


def small_star(color, size=26):
    s = size / 2
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}">'
            f'<polygon points="{star_points(s, s, s, s * 0.62)}" fill="{color}"/>'
            f'<circle cx="{s}" cy="{s}" r="{s * 0.28}" fill="none" stroke="#000" stroke-opacity=".35" stroke-width="1.2"/></svg>')


def css_for(fonts_dir, bg_uri, font_key, theme):
    ffile = FONTS[font_key][0]
    panel, gold = THEMES[theme]
    return f"""
@font-face {{ font-family: T; src: url('file://{fonts_dir}/{ffile}'); }}
@font-face {{ font-family: A; src: url('file://{fonts_dir}/Amiri.woff2'); }}
@font-face {{ font-family: A; font-weight:700; src: url('file://{fonts_dir}/Amiri-Bold.woff2'); }}
html,body {{ margin:0; width:{TW}px; height:{TH}px; overflow:hidden; direction:rtl; }}
.bg {{ position:absolute; inset:0; background:url('{bg_uri}') center/cover; }}

/* title style */
.shade {{ position:absolute; inset:0; background:linear-gradient(0deg, rgba(0,0,0,.6) 0%, rgba(0,0,0,.1) 55%, rgba(0,0,0,0)); }}
.big {{ position:absolute; bottom:150px; width:100%; text-align:center; font-family:T; font-size:160px; color:#fff;
        line-height:1; text-shadow:0 4px 26px rgba(0,0,0,.75), 0 0 2px rgba(0,0,0,.6); }}
.sub {{ position:absolute; bottom:52px; width:100%; display:flex; justify-content:center; align-items:center; gap:18px;
        font-family:A; font-size:52px; color:#f3e3b5; text-shadow:0 2px 10px rgba(0,0,0,.9); }}

/* panel style */
.pbg {{ position:absolute; top:0; bottom:0; left:0; width:64%; background:url('{bg_uri}') center/cover; }}
.panel {{ position:absolute; top:0; bottom:0; right:0; width:40%; background-color:{panel};
          background-image:radial-gradient(ellipse at 50% 45%, rgba(255,255,255,.06), rgba(0,0,0,.25) 80%),
                           url("{pattern_svg(gold)}");
          box-shadow:-18px 0 40px rgba(0,0,0,.45); }}
.panel::before {{ content:''; position:absolute; inset:22px; border:2px solid {gold}; border-radius:6px; opacity:.85; }}
.panel::after  {{ content:''; position:absolute; inset:32px; border:1px solid {gold}; border-radius:4px; opacity:.5; }}
.corner {{ position:absolute; width:26px; height:26px; }}
.c1 {{ top:9px; right:9px; }} .c2 {{ top:9px; left:9px; }} .c3 {{ bottom:9px; right:9px; }} .c4 {{ bottom:9px; left:9px; }}
.medal {{ position:absolute; top:50%; left:50%; transform:translate(-50%,-50%); width:400px; padding:44px 10px 40px;
          text-align:center; background:{panel}; border-radius:200px / 70px;
          box-shadow:0 0 0 2px {gold}, 0 0 0 9px {panel}, 0 0 0 10px {gold}55; }}
.pt {{ font-family:T; font-size:100px; color:#fff; line-height:1.15; }}
.div {{ display:flex; align-items:center; justify-content:center; gap:12px; margin:18px 0 14px; }}
.div span {{ width:90px; height:2px; background:linear-gradient(90deg, transparent, {gold}); }}
.div span:last-child {{ background:linear-gradient(90deg, {gold}, transparent); }}
.ps {{ font-family:A; font-weight:700; font-size:48px; color:{gold}; }}
.pr {{ font-family:A; font-size:38px; color:rgba(255,255,255,.82); margin-top:12px; }}
"""


def body_for(style, ep, th, theme):
    t, tag, rec = (html.escape(x) for x in (th["title"], th.get("tagline", ""), ep["reciter_name"]))
    gold = THEMES[theme][1]
    if style == "title":
        return (f'<div class="bg"></div><div class="shade"></div><div class="big">{t}</div>'
                f'<div class="sub"><span>{tag}</span>{small_star(gold, 22)}<span>{rec}</span></div>')
    corners = "".join(f'<div class="corner c{i}">{small_star(gold)}</div>' for i in range(1, 5))
    return (f'<div class="pbg"></div><div class="panel">{corners}<div class="medal"><div class="pt">{t}</div>'
            f'<div class="div"><span></span>{small_star(gold)}<span></span></div>'
            f'<div class="ps">{tag}</div><div class="pr">{rec}</div></div></div>')


def render_all(ep, jobs, out):
    """jobs: list of (filename, style, font, theme, label)"""
    th = ep["thumbnail"]
    out.mkdir(parents=True, exist_ok=True)
    bg = out / "_bg.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(th["at"]), "-i", str(ROOT / th["scene_clip"]),
                    "-frames:v", "1", "-vf", f"scale={TW}:{TH}:force_original_aspect_ratio=increase,crop={TW}:{TH}",
                    "-q:v", "2", str(bg)], check=True)
    from playwright.sync_api import sync_playwright
    made = []
    with sync_playwright() as p:
        exe = "/opt/pw-browsers/chromium"
        b = p.chromium.launch(executable_path=exe) if Path(exe).exists() else p.chromium.launch()
        pg = b.new_page(viewport={"width": TW, "height": TH})
        for name, style, font, theme, label in jobs:
            page = out / "_page.html"
            page.write_text(f"<html><head><meta charset='utf-8'><style>{css_for(ROOT / 'fonts', bg.as_uri(), font, theme)}"
                            f"</style></head><body>{body_for(style, ep, th, theme)}</body></html>", encoding="utf-8")
            pg.goto(page.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(250)
            if not pg.evaluate("document.fonts.check('100px T')"):
                raise SystemExit(f"font {font} did not load")
            png = out / f"{name}.png"
            pg.screenshot(path=str(png))
            jpg = out / f"{name}.jpg"  # YouTube limit is 2 MB
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(png), "-q:v", "3", str(jpg)], check=True)
            png.unlink()
            made.append((jpg, label))
        b.close()
    return made


def label_sheet(made, cols, dest):
    """Contact sheet with a number under each thumbnail, so choices can be named."""
    args, filt = ["ffmpeg", "-v", "error", "-y"], []
    for i, (jpg, _) in enumerate(made):
        args += ["-i", str(jpg)]
        filt.append(f"[{i}:v]scale=640:360,pad=640:410:0:0:color=#1b1b1b,"
                    f"drawtext=text='{i + 1}':x=(w-tw)/2:y=368:fontsize=34:fontcolor=white[t{i}]")
    n = len(made)
    filt.append("".join(f"[t{i}]" for i in range(n)) + f"xstack=inputs={n}:layout="
                + "|".join(f"{(i % cols) * 640}_{(i // cols) * 410}" for i in range(n)) + "[out]")
    subprocess.run(args + ["-filter_complex", ";".join(filt), "-map", "[out]", "-frames:v", "1", "-q:v", "3", str(dest)],
                   check=True)


def main():
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    th = ep["thumbnail"]
    out = ROOT / "build" / ep["id"] / "thumbs"
    if "--sampler" in sys.argv:
        jobs = [(f"title_{k}", "title", k, "green", f"عنوان · {v[1]}") for k, v in FONTS.items()]
        jobs += [(f"panel_{t}_{f}", "panel", f, t, f"لوحة · {t} · {FONTS[f][1]}")
                 for t, f in [("green", "aref"), ("navy", "aref"), ("maroon", "aref"),
                              ("green", "reem"), ("navy", "messiri"), ("green", "amiri")]]
        made = render_all(ep, jobs, out)
        label_sheet(made[:6], 3, out / "sampler_title.jpg")
        label_sheet(made[6:], 3, out / "sampler_panel.jpg")
        for i, (_, l) in enumerate(made):
            print(i % 6 + 1, l)
    else:
        made = render_all(ep, [("thumb", th.get("style", "panel"), th.get("font", "aref"),
                                th.get("theme", "green"), "")], out)
        print(f"✅ {made[0][0]} ({made[0][0].stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
