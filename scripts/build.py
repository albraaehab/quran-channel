#!/usr/bin/env python3
"""Build a nature-scene Quran video from an episode spec.

Steps: verify text -> render ayah overlays (Chromium) -> compose with ffmpeg -> verify output.
Usage: python3 scripts/build.py episodes/093_duha_test.json
"""
import json, shutil, re, subprocess, sys, html, hashlib, unicodedata
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
W, H, FPS = 1920, 1080, 30
AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def _basmala():
    for line in open(Path(__file__).resolve().parent.parent / "raw/tanzil_uthmani.txt", encoding="utf-8"):
        if line.startswith("1|1|"):
            return line.rstrip("\n").split("|", 2)[2].strip()


BASMALA = _basmala()  # taken from the reference text itself (Al-Fatiha 1:1), never typed by hand


def die(msg):
    print("❌ " + msg)
    sys.exit(1)


# ---------------------------------------------------------------- text
def load_tanzil(surah):
    """Reference text (Tanzil Uthmani). Ayah 1 of every surah except 1 and 9 carries the basmala prefix."""
    out = {}
    for line in open(ROOT / "raw/tanzil_uthmani.txt", encoding="utf-8"):
        if line.startswith(f"{surah}|"):
            _, a, t = line.rstrip("\n").split("|", 2)
            out[int(a)] = t.strip()
    # Tanzil sometimes writes the basmala with a shadda on its first letter (idgham with the end of the surah before),
    # e.g. Al-Qadr: the same basmala, so it is stripped the same way
    alt = BASMALA[0] + "\u0651" + BASMALA[1:]
    for b in (BASMALA, alt):
        if surah not in (1, 9) and out[1].startswith(b + " "):
            out[1] = out[1][len(b) + 1:]
            break
    return out


def load_qurancom(surah):
    d = json.load(open(ROOT / f"raw/text_{surah}.json", encoding="utf-8"))
    return {int(v["verse_key"].split(":")[1]): v["text_uthmani"].strip() for v in d["verses"]}


def verify_text(ep):
    ref = load_tanzil(ep["surah"])
    alt = load_qurancom(ep["surah"])
    if sorted(ref) != sorted(alt):
        die("عدد الآيات مختلف بين المصدرين")
    for a in ref:
        if ref[a] != alt[a]:
            die(f"الآية {a} مختلفة بين Tanzil و Quran.com")
    # meanings: the word must be in the ayah, and the gloss must be verbatim from the tafsir source
    tafsir = json.load(open(ROOT / f"raw/muyassar_{ep['surah']}.json", encoding="utf-8"))
    tafsir_text = " ".join(re.sub("<[^>]+>", "", t["text"]) for t in tafsir["tafsirs"])
    resolved = {}
    for a, pairs in ep.get("meanings", {}).items():
        if int(a) not in ref:
            die(f"في معنى لآية {a} وهي مش في المقطع")
        words = ref[int(a)].split(" ")
        for idx, gloss in pairs:
            if any(i < 1 or i > len(words) for i in idx) or idx != list(range(idx[0], idx[-1] + 1)):
                die(f"أرقام الكلمات {idx} غلط في الآية {a}")
            word = " ".join(words[i - 1] for i in idx)  # pulled from the reference text, never typed
            resolved.setdefault(a, []).append((word, gloss))
            if gloss not in tafsir_text:
                die(f"المعنى «{gloss}» مش منقول حرفياً من {ep['meanings_source']}")
    print(f"✅ النص: {len(ref)} آية مطابقة حرف بحرف بين Tanzil و Quran.com")
    a0, a1 = ep.get("ayah_from", 1), ep.get("ayah_to", max(ref))
    if a0 < 1 or a1 > max(ref) or a0 > a1:
        die("مدى الآيات غلط")
    ref = {a: ref[a] for a in range(a0, a1 + 1)}
    ep["meanings"] = resolved
    print(f"✅ المعاني: كل كلمة موجودة في آيتها وكل معنى منقول حرفياً من {ep['meanings_source']}")
    return ref


def verify_font(texts, font):
    from fontTools.ttLib import TTFont
    cmap = TTFont(font).getBestCmap()
    missing = {c for t in texts for c in t if not c.isspace() and ord(c) not in cmap}
    if missing:
        die("الخط ناقصه حروف: " + " ".join(f"U+{ord(c):04X}" for c in missing))
    print(f"✅ الخط {Path(font).name} فيه كل الحروف والعلامات المستخدمة")


# ---------------------------------------------------------------- overlays
CSS = """
@font-face { font-family: Q; src: url('file://{fonts}/AmiriQuran.woff2'); }
@font-face { font-family: A; src: url('file://{fonts}/Amiri.woff2'); }
@font-face { font-family: A; font-weight: 700; src: url('file://{fonts}/Amiri-Bold.woff2'); }
html,body { margin:0; width:{W}px; height:{H}px; background:transparent; direction:rtl; }
.band { position:absolute; left:0; right:0; top:22%; height:56%;
        background:radial-gradient(ellipse 60% 50% at 50% 50%, rgba(0,0,0,.30), rgba(0,0,0,.12) 60%, rgba(0,0,0,0) 100%); }
.wrap { position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center; }
.ayah { font-family:Q; color:#fff; font-size:92px; line-height:1.9; text-align:center; max-width:1600px;
        text-shadow:0 2px 18px rgba(0,0,0,.85), 0 0 4px rgba(0,0,0,.6); }
.num { font-family:Q; color:#f3e3b5; font-size:70px; }
.mean { margin-top:26px; font-family:A; font-size:40px; color:#f3e3b5; text-align:center;
        background:rgba(0,0,0,.38); padding:10px 34px; border-radius:14px; text-shadow:0 1px 6px rgba(0,0,0,.8); }
.mean b { color:#fff; font-weight:700; }
.mean .sep { opacity:.6; margin:0 14px; }
.foot { position:absolute; bottom:46px; width:100%; text-align:center; font-family:A; font-size:34px;
        color:rgba(255,255,255,.88); text-shadow:0 1px 8px rgba(0,0,0,.9); }
.title { font-family:A; font-weight:700; font-size:120px; color:#fff; text-shadow:0 2px 22px rgba(0,0,0,.85); }
.sub { font-family:A; font-size:46px; color:#f3e3b5; margin-top:10px; text-shadow:0 1px 10px rgba(0,0,0,.9); }
.basm { font-family:Q; font-size:64px; color:#fff; margin-top:40px; text-shadow:0 2px 14px rgba(0,0,0,.85); }
"""

# Shorts (1080x1920): text kept inside the area YouTube's buttons and captions never cover
# (top ~150px, bottom ~480px); the buttons on the right sit low, so the centered text stays clear of them.
# Sleep style: one calm dark scene, the ayah small and dim near the bottom, nothing bright on screen
CSS_SLEEP = """
.band { display:none; }
.wrap { justify-content:flex-end; padding-bottom:120px; }
.ayah { font-size:58px; line-height:1.8; color:rgba(255,255,255,.80); max-width:1500px;
        text-shadow:0 2px 14px rgba(0,0,0,.9); }
.num { font-size:46px; color:rgba(243,227,181,.75); }
.foot { bottom:40px; font-size:26px; color:rgba(255,255,255,.45); }
.title { font-size:84px; color:rgba(255,255,255,.85); }
.sub { font-size:36px; color:rgba(243,227,181,.7); }
.basm { font-size:52px; color:rgba(255,255,255,.8); }
"""

# Khatma style: several ayat together on a calm panel, like reading along in the mushaf; scene softly blurred behind
CSS_KHATMA = """
@font-face { font-family: K; src: url('file://{fonts}/display/ReemKufi-Bold.woff2'); }
.band { display:none; }
.panel { position:absolute; left:150px; right:150px; top:178px; bottom:150px; border-radius:28px;
         background:rgba(6,12,14,.50); border:2px solid rgba(226,195,122,.55); box-shadow:0 10px 40px rgba(0,0,0,.35); }
.panel:after { content:""; position:absolute; inset:10px; border-radius:20px; border:1px solid rgba(226,195,122,.30); }
.khead { position:absolute; top:44px; width:100%; text-align:center; text-shadow:0 2px 10px rgba(0,0,0,.85); }
.khead .l { font-family:K; font-size:30px; color:#e2c37a; letter-spacing:1px; }
.khead .n { font-family:K; font-size:62px; color:#fff; line-height:1.15; }
.kfoot { position:absolute; bottom:52px; width:100%; text-align:center; font-family:A; font-size:34px; color:rgba(255,255,255,.88);
         text-shadow:0 1px 8px rgba(0,0,0,.9); }
.kinfo { position:absolute; bottom:52px; left:170px; font-family:A; font-size:30px; color:#e2c37a; text-shadow:0 1px 8px rgba(0,0,0,.9); }
.wrap { left:210px; right:210px; top:215px; bottom:185px; position:absolute; }
.para { font-family:Q; color:#fff; font-size:68px; line-height:2.05; text-align:center; text-shadow:0 2px 10px rgba(0,0,0,.7); }
.para .num { font-size:54px; }
.mean { margin-top:10px; font-size:32px; background:none; padding:0; }
"""

CSS_V = """
@font-face { font-family: K; src: url('file://{fonts}/display/ReemKufi-Bold.woff2'); }
.band { top:22%; height:56%; background:radial-gradient(ellipse 75% 50% at 50% 50%, rgba(0,0,0,.34), rgba(0,0,0,.12) 60%, rgba(0,0,0,0) 100%); }
.wrap { inset:0 90px 380px 90px; }
.ayah { font-size:80px; line-height:1.95; max-width:860px; }
.num { font-size:62px; }
.mean { font-size:42px; max-width:780px; line-height:1.6; padding:12px 28px; }
.mean .sep { display:block; height:0; overflow:hidden; }
.head { position:absolute; top:200px; left:90px; right:90px; text-align:center; text-shadow:0 2px 14px rgba(0,0,0,.85); }
.head .s { font-family:K; font-size:40px; color:#f3e3b5; }
.head .n { font-family:K; font-size:92px; color:#fff; line-height:1.1; }
.head .r { font-family:A; font-size:38px; color:rgba(255,255,255,.9); margin-top:6px; }
"""


def render_overlays(ep, ref, outdir):
    from playwright.sync_api import sync_playwright
    outdir.mkdir(parents=True, exist_ok=True)
    vertical = ep.get("format") == "vertical"
    majd = ep.get("style") == "majd"
    if majd:
        sys.path.insert(0, str(ROOT / "scripts"))
        import style_majd as SM
    sleep = ep.get("style") == "sleep"
    khatma = ep.get("style") == "khatma"
    css = (CSS + (CSS_V if vertical else "") + (CSS_SLEEP if sleep else "") + (CSS_KHATMA if khatma else "") + (SM.css(str(ROOT / "fonts"), ep.get("layout", "arch")) if majd else "")).replace("{fonts}", str(ROOT / "fonts")).replace("{W}", str(W)).replace("{H}", str(H))
    foot = f"سورة {ep['surah_name']} · القارئ {ep['reciter_name']}"
    pages = {}
    first, last = min(ref), max(ref)
    full = first == 1 and last == len(load_tanzil(ep["surah"]))
    rng = "" if full else f'<div class="sub">الآيات {str(first).translate(AR_DIGITS)} – {str(last).translate(AR_DIGITS)}</div>'
    basm = f'<div class="basm">{BASMALA}</div>' if first == 1 and ep["surah"] != 9 else ""
    pages["intro"] = (f'<div class="band"></div><div class="wrap"><div class="title">سورة {ep["surah_name"]}</div>'
                      f'{rng}<div class="sub">بصوت القارئ {ep["reciter_name"]}</div>{basm}</div>')
    if khatma:
        meta = load_meta(ep["surah"])
        ad = lambda n: str(n).translate(AR_DIGITS)
        pages["static"] = (f'<div class="panel"></div><div class="khead"><div class="l">{ep.get("series_label", "الختمة المرتلة")}</div>'
                           f'<div class="n">سورة {ep["surah_name"]}</div></div><div class="kfoot">القارئ {ep["reciter_name"]}</div>')
        for pgno in sorted({meta[a]["page_number"] for a in ref}):
            a0 = min(a for a in ref if meta[a]["page_number"] == pgno)
            pages[f"info{pgno}"] = f'<div class="kinfo">الجزء {ad(meta[a0]["juz_number"])} · صفحة {ad(pgno)}</div>'
        for gi, grp in enumerate(khatma_groups(ep, ref)):
            para = " ".join(f'<span data-quran>{html.escape(ref[a])}</span> <span class="num">﴿{ad(a)}﴾</span>' for a in grp)
            ms = [(w, g) for a in grp for w, g in ep.get("meanings", {}).get(str(a), [])]
            mean = ('<div class="mean">' + '<span class="sep">•</span>'.join(f"<b>{html.escape(w)}</b>: {html.escape(g)}" for w, g in ms)
                    + "</div>") if ms else ""
            pages[f"g{gi:03d}"] = f'<div class="wrap"><div class="para">{para}</div>{mean}</div>'
    if majd:
        svg, labels = SM.frame_svg(ep.get("theme", "green"), ep["surah_name"], f"القارئ / {ep['reciter_name']}", ep.get("layout", "arch"))
        pages["frame"] = f'<div class="frame">{svg}</div>{labels}'
        pages["intro"] = SM.intro_body(ep["surah_name"], BASMALA if first == 1 and ep["surah"] != 9 else "")
    for a, t in ({} if khatma else ref).items():
        num = f'<span class="num">﴿{str(a).translate(AR_DIGITS)}﴾</span>'
        # data-quran holds the exact text that is drawn, read back after render for verification
        body = f'<div class="ayah"><span data-quran>{html.escape(t)}</span> {num}</div>'
        m = ep.get("meanings", {}).get(str(a))
        if m:
            items = '<span class="sep">•</span>'.join(f"<b>{html.escape(w)}</b>: {html.escape(g)}" for w, g in m)
            body += f'<div class="mean">{items}</div>'
        if majd:
            pages[f"a{a:03d}"] = f'<div class="wrap">{body}</div>'
        elif vertical:
            head = (f'<div class="head"><div class="s">سورة</div><div class="n">{ep["surah_name"]}</div>'
                    f'<div class="r">{ep["reciter_name"]}</div></div>')
            # the header lives in its own layer that stays on screen; here only an invisible copy, for the safe-area check
            pages[f"a{a:03d}"] = f'<div style="visibility:hidden">{head}</div><div class="wrap">{body}</div>'
            pages["static"] = f'<div class="band"></div>{head}'
        else:
            pages[f"a{a:03d}"] = f'<div class="wrap">{body}</div>'
            pages["static"] = f'<div class="band"></div><div class="foot">{foot}</div>'
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/opt/pw-browsers/chromium") if Path("/opt/pw-browsers/chromium").exists() else p.chromium.launch()
        pg = b.new_page(viewport={"width": W, "height": H})
        for name, body in pages.items():
            page_file = outdir / "_page.html"  # loaded from file:// so the local fonts are allowed
            page_file.write_text(f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>",
                                 encoding="utf-8")
            pg.goto(page_file.as_uri())
            pg.evaluate("document.fonts.ready")
            pg.wait_for_timeout(150)
            if majd:
                pg.evaluate(SM.FIT_JS)
            if name.startswith("g"):
                grp = khatma_groups(ep, ref)[int(name[1:])]
                # shrink until the group fits in the panel, then read every drawn ayah back
                pg.evaluate("""() => { const w = document.querySelector('.wrap'), p = document.querySelector('.para');
                    let fs = 68; while (w.scrollHeight > w.clientHeight + 1 && fs > 34) { fs -= 2; p.style.fontSize = fs + 'px'; } }""")
                drawn = pg.eval_on_selector_all("[data-quran]", "es => es.map(e => e.textContent)")
                if drawn != [ref[a] for a in grp]:
                    die(f"نص المجموعة {name} مختلف عن المرجع")
                r = pg.evaluate("(() => { const w = document.querySelector('.wrap').getBoundingClientRect(), p = document.querySelector('.para').getBoundingClientRect(); return [w.top, w.bottom, p.top, p.bottom, document.querySelector('.wrap').scrollHeight > document.querySelector('.wrap').clientHeight + 1] })()")
                if r[4] or r[0] < 200 or r[1] > H - 170 or r[2] < r[0] - 1:
                    die(f"المجموعة {name} مش داخلة في اللوحة ({r})")
            if name.startswith("a"):
                drawn = pg.eval_on_selector("[data-quran]", "e => e.textContent")
                if drawn != ref[int(name[1:])]:
                    die(f"النص المرسوم للآية {int(name[1:])} مختلف عن المرجع")
                measure = "e => { const r = [...e.querySelectorAll('.ayah,.mean')].map(x => x.getBoundingClientRect()); return [Math.min(...r.map(b => b.top)), Math.max(...r.map(b => b.bottom))]; }"
                box = pg.eval_on_selector(".wrap", measure)
                hb = pg.eval_on_selector(".head", "e => e.getBoundingClientRect().bottom") if vertical else 0
                lo, hi = (SM.LAYOUTS[ep.get("layout", "arch")]["text"][0] - 1, SM.LAYOUTS[ep.get("layout", "arch")]["text"][1] + 1) if majd else (hb + 10, H - (480 if vertical else 100))
                if not majd:   # a very long ayah (e.g. 2:282): smaller text until it fits the safe area
                    fs = int(float(pg.eval_on_selector(".ayah", "e => getComputedStyle(e).fontSize").replace("px", "")))
                    floor = 46 if vertical else 30
                    while (box[0] < lo - 1 or box[1] > hi) and fs > floor:
                        fs -= 4
                        pg.evaluate(f"document.querySelectorAll('.ayah').forEach(e => e.style.fontSize = '{fs}px')")
                        box = pg.eval_on_selector(".wrap", measure)
                    if box[0] < lo - 1 and box[1] - box[0] <= hi - lo:   # fits in height but sits too high: move it down
                        pg.evaluate(f"document.querySelector('.wrap').style.transform = 'translateY({lo - box[0] + 2:.0f}px)'")
                        box = pg.eval_on_selector(".wrap", measure)
                if box[0] < lo - 1 or box[1] > hi:
                    die(f"نص الآية {int(name[1:])} طالع برّه المساحة الآمنة ({box[0]:.0f}–{box[1]:.0f}، المسموح {lo:.0f}–{hi:.0f})")
                fam = pg.evaluate("document.fonts.check('92px Q')")
                if not fam:
                    die("الخط القرآني ما اتحملش")
            pg.screenshot(path=str(outdir / f"{name}.png"), omit_background=True)
        b.close()
    print(f"✅ الآيات اترسمت ({len(ref)}) والنص المرسوم اتقرأ تاني وطابق المرجع")


# ---------------------------------------------------------------- compose
def load_meta(surah):
    """Mushaf page / juz per ayah (Quran.com, Madani mushaf)."""
    d = json.load(open(ROOT / f"raw/meta_{surah}.json", encoding="utf-8"))
    return {int(v["verse_key"].split(":")[1]): v for v in d["verses"]}


def khatma_groups(ep, ref):
    """Consecutive ayat shown together: never crossing a mushaf page, at most `group_chars` letters per screen."""
    meta, cap = load_meta(ep["surah"]), ep.get("group_chars", 230)
    groups, cur, n = [], [], 0
    for a in sorted(ref):
        L = len(ref[a])
        if cur and (n + L > cap or meta[a]["page_number"] != meta[cur[0]]["page_number"]):
            groups.append(cur); cur, n = [], 0
        cur.append(a); n += L
    return groups + ([cur] if cur else [])


def probe_duration(path):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                          "-of", "csv=p=0", str(path)]).decode().strip())


def load_timings(ep):
    return {int(x["verse_key"].split(":")[1]): x for x in json.load(open(ROOT / ep["timings"]))["audio_file"]["timestamps"]}


def find_pause(ep, raw, a):
    """The real pause between ayah a and a+1. The word timings can drift by a few hundred ms either way, so look
    around the timed boundary and take the center of the LONGEST quiet stretch (the breath between two ayat is
    longer than any gap inside a word). The caller then checks the cut point is silent."""
    import numpy as np
    # word timings when the source has them, else the ayah's own start/end (some recitations come without word segments)
    words = lambda k: [w for w in raw[k].get("segments", []) if len(w) >= 3] or [[1, raw[k]["timestamp_from"], raw[k]["timestamp_to"]]]
    lo, hi = words(a)[-1][2] / 1000 - 0.6, words(a + 1)[0][1] / 1000 + 0.8
    x = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{lo:.3f}", "-t", f"{hi - lo:.3f}",
                      "-i", str(ROOT / ep["audio"]), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"]), dtype=np.float32)
    hop = 160   # 20 ms frames
    e = np.array([float(np.sqrt(np.mean(x[k:k + hop] ** 2))) for k in range(0, len(x) - hop, hop)])
    thr = max(0.012, float(np.percentile(e, 20)) * 1.5)
    best, run = (0, 0), None
    for k, q in enumerate(list(e < thr) + [False]):
        if q and run is None:
            run = k
        elif not q and run is not None:
            if k - run > best[1] - best[0]:
                best = (run, k)
            run = None
    if best[1] - best[0] < 5:   # no quiet stretch of 100 ms: fall back to the quietest point (then checked)
        k = int(np.argmin(e))
        return lo + (k + 0.5) * hop / 8000
    return lo + (best[0] + best[1]) / 2 * hop / 8000


def rms_at(audio, t):
    import numpy as np
    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{max(0, t - 0.12):.3f}", "-t", "0.24", "-i",
                                   str(audio), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"])
    x = np.frombuffer(pcm, dtype=np.float32)
    return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0


def prepare_audio(ep, ref, build):
    """Returns (wav path, timings relative to it). Full surah: whole file. Excerpt: cut in the pause between ayat,
    and the cut points are checked to be silent so no word is ever clipped."""
    import numpy as np
    raw = {int(x["verse_key"].split(":")[1]): x for x in json.load(open(ROOT / ep["timings"]))["audio_file"]["timestamps"]}
    if not all(a in raw for a in ref):
        die("التوقيتات مش مغطية كل الآيات")
    first, last = min(ref), max(ref)
    src_dur = probe_duration(ROOT / ep["audio"])
    words = lambda a: [w for w in raw[a].get("segments", []) if len(w) >= 3] or [[1, raw[a]["timestamp_from"], raw[a]["timestamp_to"]]]
    cut0 = 0.0 if first == 1 else find_pause(ep, raw, first - 1)
    cut1 = src_dur if last + 1 not in raw else find_pause(ep, raw, last)
    wav = build / "recitation.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(ROOT / ep["audio"]), "-ss", f"{cut0:.3f}", "-to", f"{cut1:.3f}",
                    "-c:a", "pcm_s16le", str(wav)], check=True)
    # silence check at each cut point (±120ms)
    def rms_at(t):
        pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", f"{max(0, t - 0.12):.3f}", "-t", "0.24", "-i",
                                       str(ROOT / ep["audio"]), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"])
        x = np.frombuffer(pcm, dtype=np.float32)
        return float(np.sqrt(np.mean(x ** 2))) if len(x) else 0.0
    speech = float(np.sqrt(np.mean(np.frombuffer(subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", str(wav), "-ac", "1", "-ar", "8000", "-f", "f32le", "-"]), dtype=np.float32) ** 2)))
    for t in ([cut0] if first != 1 else []) + ([cut1] if last + 1 in raw else []):
        r = rms_at(t)
        if r > speech * 0.25:
            die(f"نقطة القص عند {t:.2f}ث مش في سكتة (طاقة {r:.4f} مقابل {speech:.4f}) — ممكن تقطع كلمة")
    ts = {a: (raw[a]["timestamp_from"] / 1000 - cut0, raw[a]["timestamp_to"] / 1000 - cut0) for a in ref}
    ts[first] = (0.0, ts[first][1])
    kind = "السورة كاملة" if (first == 1 and last + 1 not in raw) else f"مقطع {first}–{last} مقصوص في السكتة بين الآيات"
    print(f"✅ التلاوة: {kind} ({cut1 - cut0:.1f}ث)")
    return wav, ts


def pingpong(clip, start, need=None):
    """One forward+reverse cycle of a clip (from `start`), cached. The caller loops it seamlessly with -stream_loop,
    so a one-hour scene costs one short encode instead of an hour-long one."""
    out = ROOT / "build/_cache" / f"{clip.stem}_cycle_{start}_{W}x{H}.mp4"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    # the reverse filter holds every frame in memory, so the backward half is made in short pieces
    work = out.parent / f"{out.stem}_work"
    work.mkdir(exist_ok=True)
    enc = ["-c:v", "libx264", "-crf", "16", "-preset", "fast", "-g", str(FPS), "-pix_fmt", "yuv420p"]
    fwd = work / "fwd.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-i", str(clip), "-an", "-vf",
                    f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS}"] + enc + [str(fwd)], check=True)
    d = probe_duration(fwd)
    piece, parts, k = 4.0, [], 0
    while k * piece < d - 0.01:
        rp = work / f"rev{k:03d}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{k * piece:.3f}", "-t", f"{piece:.3f}", "-i", str(fwd),
                        "-an", "-vf", "reverse"] + enc + [str(rp)], check=True)
        parts.append(rp); k += 1
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{x}'\n" for x in [fwd] + parts[::-1]))
    tmp = out.with_suffix(".part.mp4")   # written aside and renamed: a restart mid-way never leaves a broken cache file
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)] + enc + [str(tmp)], check=True)
    shutil.rmtree(work, ignore_errors=True)
    tmp.replace(out)
    return out


def photo_cycle(clip, at, period=120):
    """A still frame of a real clip with a slow breathing zoom (in, then out), `period` seconds, loops seamlessly."""
    out = ROOT / "build/_cache" / f"{clip.stem}_photo_{at}_{W}x{H}.mp4"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    still = out.with_suffix(".png")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", str(clip), "-frames:v", "1", "-vf",
                    f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,crop={W * 2}:{H * 2}", str(still)], check=True)
    n = period * FPS
    z = f"1+0.06*(1-cos(2*PI*on/{n}))/2"      # 1.00 -> 1.06 -> 1.00 over one period: no jump at the loop point
    tmp = out.with_suffix(".part.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-i", str(still), "-vf",
                    f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s={W}x{H}:fps={FPS},format=yuv420p",
                    "-frames:v", str(n), "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-g", str(FPS), str(tmp)], check=True)
    tmp.replace(out)
    return out


def loopfade_cycle(clip, at, fade=2.0):
    """The clip played forward only; its end dissolves into its start, so looping it never shows a jump or reverse motion."""
    out = ROOT / "build/_cache" / f"{clip.stem}_loop_{at}_{W}x{H}.mp4"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    d = probe_duration(clip) - at
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},format=yuv420p,setpts=PTS-STARTPTS"
    f = (f"[0:v]{fit}[a];[1:v]{fit}[b];[a][b]xfade=transition=fade:duration={fade}:offset={d - fade:.3f},"
         f"trim=start={fade}:end={d:.3f},setpts=PTS-STARTPTS[v]")
    tmp = out.with_suffix(".part.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(at), "-i", str(clip), "-ss", str(at), "-i", str(clip), "-an",
                    "-filter_complex", f, "-map", "[v]",
                    "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-g", str(FPS), str(tmp)], check=True)
    tmp.replace(out)
    return out


def compose(ep, ref, ov, out, wav, ts):
    intro, outro, xf = ep["intro_seconds"], ep["outro_seconds"], ep["crossfade"]
    audio_dur = probe_duration(wav)
    total = intro + audio_dur + outro

    # scene boundaries on the video timeline
    bounds = []
    for i, s in enumerate(ep["scenes"]):
        start = 0 if i == 0 else intro + ts[s["from_ayah"]][0]
        end = total if i == len(ep["scenes"]) - 1 else intro + ts[ep["scenes"][i + 1]["from_ayah"]][0]
        bounds.append((start, end))
    covered = sorted(a for s in ep["scenes"] for a in range(s["from_ayah"], s["to_ayah"] + 1))
    if covered != sorted(ref):
        die("المشاهد مش مغطية كل الآيات مرة واحدة بالظبط")

    # scenes come from the library: licensed, never a stretch another final video used, never twice in one video
    import library as L
    lib, taken, uses = L.load(), set(), []
    for i, (s, (a, b)) in enumerate(zip(ep["scenes"], bounds)):
        seg = (b - a) + (xf if i < len(bounds) - 1 else 0)
        if "clip" not in s:
            name, st = L.pick(lib, s["tags"], seg, taken, ep["id"], main=s.get("main"))
            s["clip"], s["clip_start"] = lib[name]["file"], round(st, 2)
            print(f"   مشهد {s['from_ayah']}–{s['to_ayah']}: {name} من {st:.0f}ث (موضوعه {lib[name].get('main')})")
        name = Path(s["clip"]).stem
        L.ensure_file(lib, name)   # downloaded only now, when this video needs it
        if name in taken:
            die(f"المشهد {name} متكرر في نفس الفيديو")
        L.check_scene(lib, name, s["clip_start"], seg, ep["id"])
        taken.add(name)
        uses.append((name, s["clip_start"], min(lib[name]["duration"], s["clip_start"] + seg)))
    ep["_uses"] = uses

    args, filt = ["ffmpeg", "-v", "error", "-y"], []
    for i, (s, (a, b)) in enumerate(zip(ep["scenes"], bounds)):
        seg = (b - a) + (xf if i < len(bounds) - 1 else 0)
        clip = ROOT / s["clip"]
        mode = s.get("bg_mode", ep.get("bg_mode"))
        if mode in ("photo", "loopfade"):
            # sleep backgrounds: a still frame with a very slow zoom, or the clip looped forward with a soft seam
            clip = photo_cycle(clip, s["clip_start"]) if mode == "photo" else loopfade_cycle(clip, s["clip_start"])
            args += ["-threads", "2", "-stream_loop", "-1", "-t", f"{seg:.3f}", "-i", str(clip)]
        elif s["clip_start"] + seg > probe_duration(clip) + 0.01:
            # short clip: play forward then backward (ping-pong) so the motion stays continuous, never a hard jump
            clip = pingpong(clip, s["clip_start"])
            args += ["-threads", "2", "-stream_loop", "-1", "-t", f"{seg:.3f}", "-i", str(clip)]   # few decoder threads per scene: less memory
        else:
            args += ["-threads", "2", "-ss", str(s["clip_start"]), "-t", f"{seg:.3f}", "-i", str(clip)]
        if ep.get("style") == "majd":   # scene plays inside the frame's window
            import style_majd as SM
            wx, wy, ww, wh = SM.LAYOUTS[ep.get("layout", "arch")]["win"]
            fit = f"scale={ww}:{wh}:force_original_aspect_ratio=increase,crop={ww}:{wh},pad={W}:{H}:{wx}:{wy}:black,"
        else:
            fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
        if ep.get("style") == "khatma":
            fit += f"gblur=sigma={ep.get('blur', 7)},"
        filt.append(f"[{i}:v]{fit}fps={FPS},"
                    f"eq=brightness={ep.get('bg_brightness', -0.07 if ep.get('format') == 'vertical' else 0.0)}:saturation={ep.get('bg_saturation', 1.0)},format=yuv420p,setpts=PTS-STARTPTS[s{i}]")
    # crossfade chain
    last, acc = "s0", bounds[0][1] - bounds[0][0]
    for i in range(1, len(bounds)):
        # each non-last segment carries xf extra seconds, so the fade starts exactly at the scene boundary
        filt.append(f"[{last}][s{i}]xfade=transition=fade:duration={xf}:offset={acc:.3f}[x{i}]")
        last, acc = f"x{i}", acc + (bounds[i][1] - bounds[i][0])
    # soft vignette for readability + fade from/to black
    majd = ep.get("style") == "majd"
    fades = f"fade=t=in:st=0:d=1,fade=t=out:st={total-1.5:.3f}:d=1.5"
    filt.append(f"[{last}]vignette=PI/8{'' if majd else ',' + fades}[bg]")

    # overlays: intro card then one per ayah (shown from ayah start to next ayah start)
    n = len(ep["scenes"])
    # (page, start, end, fade): the surah/reciter layer stays on screen from the first ayah to the end;
    # only the ayah text fades, when the ayah changes
    afd = ep.get("overlay_fade", 0.35)
    spans = [("intro", 0.3, intro - 0.15, afd)] if intro >= 1.5 else []
    if (ov / "static.png").exists() and not majd:
        spans.append(("static", max(0.0, intro - 0.15), total, 0.6))
    if ep.get("style") == "khatma":
        meta, groups = load_meta(ep["surah"]), khatma_groups(ep, ref)
        pgs = sorted({meta[a]["page_number"] for a in ref})
        for i, p in enumerate(pgs):   # page/juz line switches instantly when the page changes
            a0 = min(a for a in ref if meta[a]["page_number"] == p)
            st = max(0.0, intro - 0.15) if i == 0 else intro + ts[a0][0]
            nxt = [a for a in ref if meta[a]["page_number"] == pgs[i + 1]] if i + 1 < len(pgs) else None
            spans.append((f"info{p}", st, total if not nxt else intro + ts[min(nxt)][0], 0.6 if i == 0 else 0))
        for gi, g in enumerate(groups):
            st = intro + ts[g[0]][0] - (0.3 if gi == 0 else 0.15)
            en = intro + (ts[groups[gi + 1][0]][0] - 0.15 if gi + 1 < len(groups) else audio_dur + 1.2)
            spans.append((f"g{gi:03d}", st, en, 0.5))
    for a in ([] if ep.get("style") == "khatma" else sorted(ref)):
        st = intro + ts[a][0]
        en = intro + (ts[a + 1][0] if a + 1 in ts else audio_dur + 1.2)
        spans.append((f"a{a:03d}", st, en, afd))
    cur = "bg"
    if majd:   # static frame over the whole video, then the whole picture fades in/out together
        args += ["-loop", "1", "-t", f"{total:.3f}", "-i", str(ov / "frame.png")]
        filt.append(f"[{n}:v]format=rgba[fr];[bg][fr]overlay=0:0[bgf]")
        cur, n = "bgf", n + 1
    # Text layers: pages that never overlap share a track. Each track is made beforehand as ONE transparent video
    # (every page encoded on its own with its fades, then joined without re-encoding), so the main render reads
    # 1-3 plain streams instead of one per ayah: memory stays flat even for an 80-minute khatma. Timing is in whole
    # frames, so hundreds of pages never drift.
    tracks = []   # [last_end_frame, [(name, start_frame, n_frames, fade_frames)]]
    for name, st, en, fd in spans:
        f0, f1 = round(st * FPS), round(en * FPS)
        nf = max(1, f1 - f0)
        fdn = max(0, min(round(fd * FPS), nf // 4))
        for t in tracks:
            if f0 >= t[0]:
                t[1].append((name, f0, nf, fdn)); t[0] = f0 + nf
                break
        else:
            tracks.append([f0 + nf, [(name, f0, nf, fdn)]])
    segdir = ov / "_track"
    segdir.mkdir(exist_ok=True)
    enc = ["-c:v", "qtrle", "-pix_fmt", "argb", "-r", str(FPS), "-f", "mov"]

    def seg(src, nframes, fades, path):
        subprocess.run(["ffmpeg", "-v", "error", "-y"] + src + ["-frames:v", str(nframes), "-vf",
                        f"format=rgba,setsar=1{fades}"] + enc + [str(path)], check=True)
    for k, (_, segs) in enumerate(tracks):
        parts, pos = [], 0
        for q, (name, f0, nf, fdn) in enumerate(segs):
            if f0 > pos:   # transparent gap before this page
                g = segdir / f"t{k}_{q}_gap.mov"
                seg(["-f", "lavfi", "-i", f"color=c=black@0.0:s={W}x{H}:r={FPS},format=rgba"], f0 - pos, "", g)
                parts.append(g)
            fades = f",fade=t=in:s=0:n={fdn}:alpha=1,fade=t=out:s={nf - fdn}:n={fdn}:alpha=1" if fdn else ""
            pg = segdir / f"t{k}_{q}.mov"
            seg(["-framerate", str(FPS), "-loop", "1", "-i", str(ov / f"{name}.png")], nf, fades, pg)
            parts.append(pg)
            pos = f0 + nf
        lst = segdir / f"t{k}.txt"
        lst.write_text("".join(f"file '{x}'\n" for x in parts), encoding="utf-8")
        trk = segdir / f"t{k}.mov"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(trk)],
                       check=True)
        args += ["-i", str(trk)]
        filt.append(f"[{n + k}:v]format=rgba[trk{k}];[{cur}][trk{k}]overlay=0:0:eof_action=pass[t{k}]")
        cur = f"t{k}"

    if majd:
        filt.append(f"[{cur}]null[fin]")   # (was a leftover per-page fade string that broke long majd videos)
        cur = "fin"
    # audio: recitation untouched, only silence padded before and after
    ai = n + len(tracks)
    args += ["-i", str(wav)]
    ms = int(intro * 1000)
    filt.append(f"[{ai}:a]adelay={ms}|{ms},apad=whole_dur={total:.3f}[aud]")
    # channel mark with the name under it: small and soft in a corner, drawn in the same pass (no second encode)
    wm = ROOT / "brand/watermark_video.png"
    if ep.get("watermark", True) and wm.exists():
        if H > W:   # short: top-left, clear of YouTube's buttons
            mw, alpha, x, y = int(W * 0.10), 0.65, int(W * 0.035), int(H * 0.03)
        else:       # landscape: bottom-left
            mw, alpha, x = int(H * 0.10), 0.6, int(W * 0.016)
            y = H - int(mw * 470 / 420) - int(H * 0.03)
        args += ["-loop", "1", "-t", f"{total:.3f}", "-i", str(wm)]
        filt.append(f"[{ai + 1}:v]scale={mw}:-1,format=rgba,colorchannelmixer=aa={alpha},"
                    f"fade=t=in:st=1:d=1:alpha=1,fade=t=out:st={max(1.0, total - 2):.3f}:d=1.5:alpha=1[wm];"
                    f"[{cur}][wm]overlay={x}:{y}[wmo]")
        cur = "wmo"
    args += ["-filter_complex", ";".join(filt), "-map", f"[{cur}]", "-map", "[aud]",
             "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", ep.get("preset", "medium"), "-crf", str(ep.get("crf", 20)),
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out)]
    subprocess.run(args, check=True)
    return total, audio_dur, ms


def verify_audio(wav, out, audio_dur, delay_ms):
    """Decode the recitation region of the output and correlate it with the source: catches cuts, shifts, added sound."""
    import numpy as np

    def pcm(path, ss=None, t=None):
        cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(ss)] if ss is not None else []) + ["-i", str(path)]
        cmd += (["-t", str(t)] if t else []) + ["-ac", "1", "-ar", "8000", "-f", "f32le", "-"]
        return np.frombuffer(subprocess.check_output(cmd), dtype=np.float32)

    sr = 8000
    src = pcm(wav)
    got = pcm(out, max(0, delay_ms / 1000 - 0.5), len(src) / sr + 1.0)
    # find the exact alignment (codec delays shift by a few ms) on the first 10 seconds
    a = src[: sr * 10]
    lags = range(0, int(sr * 1.0))
    scores = [float(np.dot(a, got[l:l + len(a)])) for l in lags]
    start = delay_ms / 1000 - max(0, delay_ms / 1000 - 0.5)   # where the recitation should begin in `got`
    found = lags[int(np.argmax(scores))]
    lag = found - int(sr * start)
    if abs(lag) > sr * 0.05:
        die(f"التلاوة مزاحة عن مكانها ({lag / sr:.3f}ث)")
    got = got[found:][: len(src)]
    if len(got) < len(src) - sr * 0.03:
        die(f"التلاوة في الفيديو أقصر من الأصل ({len(got)/sr:.2f} مقابل {len(src)/sr:.2f})")
    n = len(got)
    # correlation per 2-second window: every window must match the source (catches any cut or added sound)
    win, worst = 2 * sr, 1.0
    for k in range(0, n - win, win):
        x, y = src[k:k + win], got[k:k + win]
        if np.std(x) < 1e-4:
            continue
        worst = min(worst, float(np.corrcoef(x, y)[0, 1]))
    if worst < 0.95:
        die(f"الصوت في الفيديو مش مطابق للتلاوة الأصلية (أقل تطابق {worst:.3f})")
    full = pcm(out)
    pre, post = full[: int(sr * delay_ms / 1000) - 400], full[int(sr * (delay_ms / 1000 + len(src) / sr)) + 400:]
    if (len(pre) and np.abs(pre).max() > 0.01) or (len(post) and np.abs(post).max() > 0.01):
        die("في صوت زيادة قبل أو بعد التلاوة")
    print(f"✅ الصوت: التلاوة كاملة ({len(src)/sr:.2f}ث، إزاحة {lag*1000/sr:.0f}ms) ومطابقة للأصل في كل جزء (أقل تطابق {worst:.3f})، ومفيش أي صوت مضاف")


def main():
    global W, H
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    if ep.get("format") == "vertical":
        W, H = 1080, 1920
    ref = verify_text(ep)
    verify_font(list(ref.values()) + [BASMALA], ROOT / "fonts/AmiriQuran.woff2")
    build = ROOT / "build" / ep["id"]
    render_overlays(ep, ref, build / "overlays")
    out = build / f"{ep['id']}.mp4"
    wav, ts = prepare_audio(ep, ref, build)
    if "--verify-only" in sys.argv and out.exists():
        total, audio_dur, delay = probe_duration(out), probe_duration(wav), int(ep["intro_seconds"] * 1000)
    else:
        total, audio_dur, delay = compose(ep, ref, build / "overlays", out, wav, ts)
    print(f"✅ الفيديو اتركّب: {out} ({total:.1f}ث)")
    verify_audio(wav, out, audio_dur, delay)
    if "--final" in sys.argv and "_uses" in ep:
        import library as L
        L.record(L.load(), ep["id"], ep["_uses"])
        print(f"✅ المكتبة: اتسجل استخدام {len(ep['_uses'])} مشهد للفيديو ده، ومش هيتكرروا في فيديو تاني")

    report = {"id": ep["id"], "video": str(out), "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
              "scenes": ep["scenes"], "text_source": "Tanzil Uthmani (verified vs Quran.com)",
              "meanings_source": ep.get("meanings_source")}
    (build / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
