#!/usr/bin/env python3
"""Memorization (tahfiz) video: each ayah is played N times (the reciter's own audio of that ayah, cut in the pauses,
never altered), with a short silence between repeats, then the whole passage once for review.
Big clear ayah, repeat counter, calm blurred real scene behind.

Usage: python3 scripts/build_hifz.py episodes/hifz_....json
Spec keys (besides the usual): repeat (3), gap_seconds (1.2), review (true), clip, clip_start, blur (18)."""
import json, subprocess, sys, html, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B
from build import ROOT, W, H, FPS, AR_DIGITS, BASMALA, die

ar = lambda n: str(n).translate(AR_DIGITS)

CSS = """
@font-face { font-family: Q; src: url('file://{fonts}/AmiriQuran.woff2'); }
@font-face { font-family: A; src: url('file://{fonts}/Amiri.woff2'); }
@font-face { font-family: A; font-weight: 700; src: url('file://{fonts}/Amiri-Bold.woff2'); }
@font-face { font-family: K; src: url('file://{fonts}/display/ReemKufi-Bold.woff2'); }
html,body { margin:0; width:1920px; height:1080px; background:transparent; direction:rtl; }
.top { position:absolute; top:58px; width:100%; text-align:center; text-shadow:0 2px 10px rgba(0,0,0,.8); }
.top .n { font-family:K; font-size:46px; color:#f3e3b5; }
.top .r { font-family:A; font-size:32px; color:rgba(255,255,255,.75); margin-top:2px; }
.wrap { position:absolute; left:120px; right:120px; top:190px; bottom:190px; display:flex; flex-direction:column;
        align-items:center; justify-content:center; }
.ayah { font-family:Q; color:#fff; font-size:104px; line-height:1.95; text-align:center; max-width:1640px;
        text-shadow:0 2px 16px rgba(0,0,0,.8); }
.num { font-family:Q; color:#f3e3b5; font-size:78px; }
.mean { margin-top:18px; font-family:A; font-size:38px; color:#f3e3b5; text-shadow:0 1px 8px rgba(0,0,0,.9); }
.mean b { color:#fff; } .mean .sep { opacity:.6; margin:0 14px; }
.count { position:absolute; bottom:70px; width:100%; text-align:center; font-family:A; font-size:38px; color:#f3e3b5;
         text-shadow:0 1px 8px rgba(0,0,0,.9); }
.dots { margin-bottom:10px; }
.dot { display:inline-block; width:22px; height:22px; border-radius:50%; margin:0 9px; border:3px solid #e2c37a; }
.dot.on { background:#e2c37a; }
.title { font-family:K; font-size:110px; color:#fff; text-shadow:0 2px 20px rgba(0,0,0,.85); }
.sub { font-family:A; font-size:44px; color:#f3e3b5; margin-top:8px; text-shadow:0 1px 10px rgba(0,0,0,.9); }
.basm { font-family:Q; font-size:66px; color:#fff; margin-top:36px; text-shadow:0 2px 14px rgba(0,0,0,.85); }
"""


def pages_for(ep, ref):
    first, last, N = min(ref), max(ref), ep.get("repeat", 3)
    rng = f"الآيات {ar(first)}–{ar(last)}"
    top = (f'<div class="top"><div class="n">سورة {ep["surah_name"]}</div>'
           f'<div class="r">حفظ {rng} · {ep["reciter_name"]}</div></div>')
    basm = f'<div class="basm">{BASMALA}</div>' if first == 1 and ep["surah"] != 9 else ""
    P = {"intro": (f'<div class="wrap"><div class="title">سورة {ep["surah_name"]}</div>'
                   f'<div class="sub">حفظ {rng} · كل آية {ar(N)} مرات</div>'
                   f'<div class="sub">بصوت القارئ {ep["reciter_name"]}</div>{basm}</div>')}

    def ayah_block(a):
        b = (f'<div class="ayah"><span data-quran>{html.escape(ref[a])}</span> '
             f'<span class="num">﴿{ar(a)}﴾</span></div>')
        m = ep.get("meanings", {}).get(str(a))
        if m:
            b += '<div class="mean">' + '<span class="sep">•</span>'.join(
                f"<b>{html.escape(w)}</b>: {html.escape(g)}" for w, g in m) + "</div>"
        return b

    # layers: the header stays on screen the whole time; the counter switches instantly; only the ayah fades,
    # and only when the ayah changes (not between repeats of the same ayah)
    P["hdr"] = top
    for a in ref:
        P[f"a{a:03d}"] = f'<div class="wrap">{ayah_block(a)}</div>'
        for r in range(1, N + 1):
            dots = "".join(f'<span class="dot{" on" if k <= r else ""}"></span>' for k in range(1, N + 1))
            P[f"c{a:03d}_r{r}"] = (f'<div class="count"><div class="dots">{dots}</div>'
                                  f'الآية {ar(a - first + 1)} من {ar(len(ref))} · التكرار {ar(r)} من {ar(N)}</div>')
    P["crev"] = f'<div class="count">مراجعة: {rng} مع بعض</div>'
    return P


def render(ep, ref, outdir):
    from playwright.sync_api import sync_playwright
    outdir.mkdir(parents=True, exist_ok=True)
    css = CSS.replace("{fonts}", str(ROOT / "fonts"))
    with sync_playwright() as p:
        br = p.chromium.launch(**({"executable_path": "/opt/pw-browsers/chromium"} if __import__("os").path.exists("/opt/pw-browsers/chromium") else {}))
        pg = br.new_page(viewport={"width": W, "height": H})
        for name, body in pages_for(ep, ref).items():
            f = outdir / "_page.html"
            f.write_text(f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{body}</body></html>", encoding="utf-8")
            pg.goto(f.as_uri()); pg.evaluate("document.fonts.ready"); pg.wait_for_timeout(120)
            if name[0] == "a":
                a = int(name[1:4])
                # shrink long ayat until they fit between the header and the counter (never cut)
                pg.evaluate("""() => { const w = document.querySelector('.wrap'), a = document.querySelector('.ayah');
                    let fs = 104; while (w.scrollHeight > w.clientHeight + 1 && fs > 40) { fs -= 2; a.style.fontSize = fs + 'px';
                    a.querySelector('.num').style.fontSize = Math.round(fs * .75) + 'px'; } }""")
                if pg.eval_on_selector("[data-quran]", "e => e.textContent") != ref[a]:
                    die(f"النص المرسوم للآية {a} مختلف عن المرجع")
                if pg.evaluate("(() => { const w = document.querySelector('.wrap'); return w.scrollHeight > w.clientHeight + 1 })()"):
                    die(f"الآية {a} مش داخلة في المساحة")
            pg.screenshot(path=str(outdir / f"{name}.png"), omit_background=True)
        br.close()
    print(f"✅ الصفحات اترسمت ({len(ref)} آيات × تكرار + مراجعة) والنص المرسوم طابق المرجع")


def cut_segments(ep, ref, build):
    """One wav per ayah, cut at the real pauses; plus the whole passage for the review. Every inner cut is checked silent."""
    import numpy as np
    raw = B.load_timings(ep)
    audio = ROOT / ep["audio"]
    src_dur = B.probe_duration(audio)
    first, last = min(ref), max(ref)
    bound = {}
    for a in range(first - 1, last + 1):
        if a < 1:
            bound[a] = 0.0
        elif a + 1 not in raw:
            bound[a] = src_dur
        else:
            bound[a] = B.find_pause(ep, raw, a)
    speech = float(np.sqrt(np.mean(np.frombuffer(subprocess.check_output(
        ["ffmpeg", "-v", "error", "-ss", f"{bound[first - 1]:.3f}", "-to", f"{bound[last]:.3f}", "-i", str(audio),
         "-ac", "1", "-ar", "8000", "-f", "f32le", "-"]), dtype=np.float32) ** 2)))
    for a, t in bound.items():
        if 0 < t < src_dur and B.rms_at(audio, t) > speech * 0.25:
            die(f"نقطة القص بعد الآية {a} ({t:.2f}ث) مش في سكتة — ممكن تقطع كلمة")
    segs = {}
    for a in list(ref) + ["all"]:
        s0, s1 = (bound[first - 1], bound[last]) if a == "all" else (bound[a - 1], bound[a])
        f = build / f"seg_{a}.wav"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s0:.3f}", "-to", f"{s1:.3f}", "-i", str(audio),
                        "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(f)], check=True)
        segs[a] = (f, B.probe_duration(f), s0)
    review_ts = {a: max(0.0, raw[a]["timestamp_from"] / 1000 - bound[first - 1]) for a in ref}
    review_ts[first] = 0.0
    print(f"✅ التلاوة: {len(ref)} آيات اتقصت كل واحدة في السكتة اللي قبلها وبعدها")
    return segs, review_ts


def main():
    ep = json.load(open(sys.argv[1], encoding="utf-8"))
    ref = B.verify_text(ep)
    B.verify_font(list(ref.values()) + [BASMALA], ROOT / "fonts/AmiriQuran.woff2")
    build = ROOT / "build" / ep["id"]
    build.mkdir(parents=True, exist_ok=True)
    ov = build / "overlays"
    render(ep, ref, ov)
    segs, review_ts = cut_segments(ep, ref, build)
    N, gap, intro, outro = ep.get("repeat", 3), ep.get("gap_seconds", 1.2), ep["intro_seconds"], ep["outro_seconds"]

    # timeline: (overlay page, start, end) and (audio segment, start)
    # spans: (page, start, end, fade seconds)
    spans, place, t = [("intro", 0.3, intro - 0.2, 0.4)], [], intro
    for a in ref:
        f, d, _ = segs[a]
        a0 = t
        for r in range(1, N + 1):
            place.append((a, t))
            spans.append((f"c{a:03d}_r{r}", t - (0.25 if r == 1 else 0), t + d + gap - (0.25 if r == N else 0), 0))
            t += d + gap
        spans.append((f"a{a:03d}", a0 - 0.25, t - 0.25, 0.3))
    if ep.get("review", True):
        t += 0.8
        f, d, _ = segs["all"]
        place.append(("all", t))
        al = list(ref)
        for i, a in enumerate(al):
            st = t + review_ts[a]
            en = t + (review_ts[al[i + 1]] if i + 1 < len(al) else d + 0.8)
            spans.append((f"a{a:03d}", st - (0.25 if i == 0 else 0), en, 0.3))
        spans.append(("crev", t - 1.05, t + d + 0.8, 0))
        t += d
    total = t + outro
    spans.append(("hdr", intro - 0.2, total, 0.4))

    # audio: silence + segments concatenated exactly (no mixing, no level change)
    args, filt, chain, cur = ["ffmpeg", "-v", "error", "-y"], [], [], 0.0
    for k, (a, st) in enumerate(place):
        args += ["-i", str(segs[a][0])]
        chain.append(f"aevalsrc=0|0:s=44100:d={st - cur:.4f}[z{k}]")
        cur = st + segs[a][1]
    chain.append(f"aevalsrc=0|0:s=44100:d={total - cur:.4f}[zend]")
    order = "".join(f"[z{k}][{k}:a]" for k in range(len(place))) + "[zend]"
    filt = chain + [f"{order}concat=n={2 * len(place) + 1}:v=0:a=1[aud]"]
    wav = build / "hifz_audio.wav"
    subprocess.run(args + ["-filter_complex", ";".join(filt), "-map", "[aud]", "-c:a", "pcm_s16le", str(wav)], check=True)

    # video: one calm scene, heavily blurred and dimmed, so only the ayah holds the eye
    import library as L
    lib = L.load()
    if "clip" not in ep:
        name, st = L.pick(lib, ep["tags"], total, set(), ep["id"], main=ep.get("main"))
        ep["clip"], ep["clip_start"] = lib[name]["file"], st
    clip_name = Path(ep["clip"]).stem
    L.ensure_file(lib, clip_name)
    L.check_scene(lib, clip_name, ep.get("clip_start", 0), total, ep["id"])
    bgclip = B.pingpong(ROOT / ep["clip"], ep.get("clip_start", 0), total)
    vargs = ["ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-t", f"{total:.3f}", "-i", str(bgclip)]
    vf = [f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},fps={FPS},"
          f"gblur=sigma={ep.get('blur', 18)},eq=brightness={ep.get('bg_brightness', -0.22)}:saturation={ep.get('bg_saturation', 0.8)},"
          f"vignette=PI/6,format=yuv420p,fade=t=in:st=0:d=1,fade=t=out:st={total - 1.5:.3f}:d=1.5[bg]"]
    cur = "bg"
    for j, (name, st, en, fd) in enumerate(spans):
        d = en - st
        vargs += ["-loop", "1", "-t", f"{d:.3f}", "-i", str(ov / f"{name}.png")]
        fd = min(fd, d / 4)
        fades = (f"fade=t=in:st=0:d={fd:.2f}:alpha=1,fade=t=out:st={d - fd:.3f}:d={fd:.2f}:alpha=1," if fd > 0 else "")
        vf.append(f"[{j + 1}:v]format=rgba,{fades}setpts=PTS-STARTPTS+{st:.3f}/TB[o{j}]")
        vf.append(f"[{cur}][o{j}]overlay=0:0:eof_action=pass[v{j}]")
        cur = f"v{j}"
    vargs += ["-i", str(wav), "-filter_complex", ";".join(vf), "-map", f"[{cur}]", "-map", f"{len(spans) + 1}:a",
              "-t", f"{total:.3f}", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
              "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(build / f"{ep['id']}.mp4")]
    subprocess.run(vargs, check=True)
    out = build / f"{ep['id']}.mp4"
    print(f"✅ الفيديو اتركّب: {out} ({total:.1f}ث)")
    verify(out, segs, place, total)
    if "--final" in sys.argv:
        L.record(lib, ep["id"], [(clip_name, ep.get("clip_start", 0), lib[clip_name]["duration"])])
        print("✅ المكتبة: اتسجل استخدام المشهد للفيديو ده")
        subprocess.run([sys.executable, str(ROOT / "scripts/watermark.py"), str(out)], check=True)
    (build / "report.json").write_text(json.dumps({"id": ep["id"], "video": str(out),
        "sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "repeat": N, "placements": [(str(a), round(s, 3)) for a, s in place]},
        ensure_ascii=False, indent=2), encoding="utf-8")


def verify(out, segs, place, total):
    """Every placed segment must match its source exactly (windowed correlation), and everything between them silent."""
    import numpy as np
    sr = 44100  # full rate: at 8kHz each placement lands between samples and lowers the score
    pcm = lambda p, *x: np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", *x, "-i", str(p), "-ac", "1", "-ar", str(sr),
                                                                "-f", "f32le", "-"]), dtype=np.float32)
    got = pcm(out)
    worst, covered = 1.0, np.zeros(len(got), bool)
    for a, st in place:
        src = pcm(segs[a][0])
        i0 = int(st * sr)
        lags = range(-sr // 20, sr // 20 + 1)
        ref = src[: min(len(src), sr * 2)]
        sc = [float(np.dot(ref, got[i0 + l: i0 + l + len(ref)])) if i0 + l >= 0 and i0 + l + len(ref) <= len(got) else -1e9 for l in lags]
        lag = lags[int(np.argmax(sc))]
        if abs(lag) > sr * 0.05:
            die(f"تكرار الآية {a} عند {st:.2f}ث مزاح ({lag / sr:.3f}ث)")
        seg = got[i0 + lag: i0 + lag + len(src)]
        if len(seg) < len(src) - sr * 0.03:
            die(f"تكرار الآية {a} عند {st:.2f}ث ناقص")
        win = sr
        for k in range(0, len(src) - win, win):
            x = src[k:k + win]
            if np.std(x) > 1e-3:
                # each placement starts on a 44.1kHz sample while this check runs at 8kHz, so allow ±2 samples (0.25ms)
                best = max(float(np.corrcoef(x, got[i0 + lag + k + d: i0 + lag + k + d + win])[0, 1]) for d in range(-2, 3))
                worst = min(worst, best)
        covered[max(0, i0 + lag - sr // 20): i0 + lag + len(src) + sr // 20] = True
    if worst < 0.95:
        die(f"الصوت مش مطابق للتلاوة الأصلية (أقل تطابق {worst:.3f})")
    rest = got[~covered]
    if len(rest) and np.abs(rest).max() > 0.01:
        die("في صوت زيادة بين التكرارات")
    print(f"✅ الصوت: {len(place)} مقطع (كل آية بتكرارها + المراجعة) كل واحد مطابق للأصل (أقل تطابق {worst:.3f})، "
          f"والسكتات بينهم صامتة تماماً")


if __name__ == "__main__":
    main()
