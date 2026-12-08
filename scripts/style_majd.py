"""'Majd-like' TV style for long recitation videos (original design, inspired by classic Quran TV channels):
deep green/blue/burgundy ground, faint gold geometric pattern, two gold rosettes, a gold-framed arch window
in which the real nature scene plays, a full-width band for the ayah, the reciter's plaque, and a hanging
tab with the surah name. The frame is one static PNG with a transparent window; ayah pages are text only."""
import html, math
from girih import pattern_paths

THEMES = {
    "green":    {"c1": "#0f5a45", "c2": "#04251c", "band": "4,38,29"},
    "blue":     {"c1": "#12406b", "c2": "#041628", "band": "4,22,42"},
    "burgundy": {"c1": "#6a1a2c", "c2": "#22050c", "band": "40,6,14"},
}
W, H = 1920, 1080
WIN = (590, 34, 740, 514)          # bottom edge hidden under the band top          # window box: x, y, w, h  (scene is scaled to exactly this)
BAND = (548, 800)                  # band top / bottom
TEXT_BOX = (568, 782)              # ayah text must fit inside this vertical range


def _arch(x, y, w, h):
    x0, x1, cx, ys, y1 = x, x + w, x + w / 2, y + h * 0.42, y + h
    return (f"M{x0},{y1} L{x0},{ys} C{x0},{ys - h * .26} {cx - w * .2},{y + h * .1} {cx},{y} "
            f"C{cx + w * .2},{y + h * .1} {x1},{ys - h * .26} {x1},{ys} L{x1},{y1} Z")


def _rosette(cx, cy, r, gid):
    d = pattern_paths(2 * r, 2 * r, side=22, kind="12")
    rings = "".join(f'<circle cx="{cx}" cy="{cy}" r="{r - k}" fill="none" stroke="url(#gold)" stroke-width="{w}"/>'
                    for k, w in ((0, 5), (14, 2), (r * .42, 3), (r * .42 + 10, 1.5)))
    petals = ""
    for i in range(24):           # scalloped outer edge
        a = 2 * math.pi * i / 24
        px, py = cx + (r + 16) * math.cos(a), cy + (r + 16) * math.sin(a)
        petals += f'<circle cx="{px:.1f}" cy="{py:.1f}" r="15" fill="none" stroke="url(#gold)" stroke-width="2.5"/>'
    return (f'<clipPath id="{gid}"><circle cx="{cx}" cy="{cy}" r="{r}"/></clipPath>'
            f'<g clip-path="url(#{gid})" opacity=".85"><path transform="translate({cx - r},{cy - r})" d="{d}" '
            f'fill="none" stroke="url(#gold)" stroke-width="2.4"/></g>{rings}{petals}')


def frame_svg(theme, surah_name, reciter_label):
    t = THEMES[theme]
    x, y, w, h = WIN
    arch = _arch(x, y, w, h)
    arch_out = _arch(x - 16, y - 18, w + 32, h + 18)  # same bottom as the window
    bg_pat = pattern_paths(W, H, side=40, kind="8")
    b0, b1 = BAND
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">
<defs>
 <linearGradient id="gold" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fbeab0"/><stop offset=".45" stop-color="#d6a84e"/><stop offset="1" stop-color="#8f6421"/></linearGradient>
 <radialGradient id="ground" cx="50%" cy="42%" r="75%"><stop offset="0" stop-color="{t['c1']}"/><stop offset="1" stop-color="{t['c2']}"/></radialGradient>
 <linearGradient id="bandg" x1="0" x2="1"><stop offset="0" stop-color="rgb({t['band']})" stop-opacity=".55"/>
  <stop offset=".18" stop-color="rgb({t['band']})" stop-opacity=".9"/><stop offset=".82" stop-color="rgb({t['band']})" stop-opacity=".9"/>
  <stop offset="1" stop-color="rgb({t['band']})" stop-opacity=".55"/></linearGradient>
 <linearGradient id="fadeX" x1="0" x2="1"><stop offset="0" stop-color="#fff" stop-opacity="0"/><stop offset=".12" stop-color="#fff"/>
  <stop offset=".88" stop-color="#fff"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
 <mask id="hole"><rect width="{W}" height="{H}" fill="#fff"/><path d="{arch}" fill="#000"/></mask>
 <mask id="fx"><rect width="{W}" height="{H}" fill="url(#fadeX)"/></mask>
 <filter id="sh" x="-10%" y="-10%" width="120%" height="120%"><feDropShadow dx="0" dy="4" stdDeviation="6" flood-color="#000" flood-opacity=".6"/></filter>
</defs>
<g mask="url(#hole)">
 <rect width="{W}" height="{H}" fill="url(#ground)"/>
 <path d="{bg_pat}" fill="none" stroke="#e2bd6a" stroke-width="1.6" opacity=".10"/>
 <g filter="url(#sh)">{_rosette(470, 330, 250, "r1")}{_rosette(1450, 330, 250, "r2")}</g>
 <path d="{arch_out}" fill="rgb({t['band']})" opacity=".9"/>
</g>
<g filter="url(#sh)">
 <path d="{arch_out}" fill="none" stroke="url(#gold)" stroke-width="6"/>
 <path d="{arch}" fill="none" stroke="url(#gold)" stroke-width="4"/>
 <circle cx="{x + w / 2}" cy="{y - 26}" r="7" fill="url(#gold)"/>
</g>
<rect x="0" y="{b0}" width="{W}" height="{b1 - b0}" fill="url(#bandg)"/>
<g mask="url(#fx)" filter="url(#sh)">
 <rect x="0" y="{b0 - 12}" width="{W}" height="5" fill="url(#gold)"/><rect x="0" y="{b0}" width="{W}" height="2" fill="url(#gold)"/>
 <rect x="0" y="{b1 - 2}" width="{W}" height="2" fill="url(#gold)"/><rect x="0" y="{b1 + 7}" width="{W}" height="5" fill="url(#gold)"/>
</g>
<g filter="url(#sh)">
 <path d="M1590,0 L1820,0 L1820,150 L1705,196 L1590,150 Z" fill="rgb({t['band']})" stroke="url(#gold)" stroke-width="4"/>
 <path d="M1602,0 L1808,0 L1808,142 L1705,183 L1602,142 Z" fill="none" stroke="url(#gold)" stroke-width="1.5"/>
 <rect x="760" y="{b1 + 40}" width="400" height="76" rx="38" fill="rgb({t['band']})" stroke="url(#gold)" stroke-width="3"/>
</g>
</svg>""", (f'<div class="tab"><div class="s">سورة</div><div class="n">{html.escape(surah_name)}</div></div>'
            f'<div class="plq">{html.escape(reciter_label)}</div>')


CSS = """
@font-face { font-family: K; src: url('file://{fonts}/display/ReemKufi-Bold.woff2'); }
.frame { position:absolute; inset:0; }
.tab { position:absolute; left:1590px; width:230px; top:22px; text-align:center; color:#f6dc97;
       text-shadow:0 2px 6px rgba(0,0,0,.8); }
.tab .s { font-family:K; font-size:30px; line-height:1; }
.tab .n { font-family:K; font-size:58px; line-height:1.25; }
.plq { position:absolute; top:{plq_top}px; left:760px; width:400px; height:76px; line-height:76px; text-align:center;
       font-family:A; font-weight:700; font-size:34px; color:#f6dc97; text-shadow:0 1px 6px rgba(0,0,0,.8); white-space:nowrap; }
.wrap { position:absolute; left:120px; right:120px; top:{t0}px; height:{th}px; bottom:auto; display:flex;
        flex-direction:column; align-items:center; justify-content:center; }
.ayah { font-size:70px; line-height:1.75; max-width:1680px; text-shadow:0 2px 8px rgba(0,0,0,.9); }
.num { font-size:56px; }
.mean { margin-top:4px; font-size:34px; background:none; padding:0; }
.big { font-family:K; font-size:74px; color:#f6dc97; text-shadow:0 2px 10px rgba(0,0,0,.9); }
.basmv { font-family:Q; font-size:50px; color:#fff; margin-top:0; text-shadow:0 2px 8px rgba(0,0,0,.9); }
"""

# shrink the ayah font until text + meaning fit inside the band (long ayat get smaller, never cut)
FIT_JS = """() => { const w = document.querySelector('.wrap'), a = document.querySelector('.ayah');
  if (!a) return; let fs = 70;
  while (w.scrollHeight > w.clientHeight + 1 && fs > 30) { fs -= 2; a.style.fontSize = fs + 'px';
    const n = a.querySelector('.num'); if (n) n.style.fontSize = Math.round(fs * .8) + 'px'; } }"""


def css(fonts):
    t0, t1 = TEXT_BOX
    return (CSS.replace("{fonts}", fonts).replace("{t0}", str(t0)).replace("{th}", str(t1 - t0))
               .replace("{plq_top}", str(BAND[1] + 40)))


def intro_body(surah_name, basmala):
    b = f'<div class="basmv">{basmala}</div>' if basmala else ""
    return f'<div class="wrap"><div class="big">سورة {html.escape(surah_name)}</div>{b}</div>'
