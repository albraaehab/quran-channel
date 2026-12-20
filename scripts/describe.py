"""Title + description (+ chapters, hashtags, scene credits) for a built episode, ready to paste or upload.

Usage: python3 scripts/describe.py episodes/x.json  -> build/<id>/title.txt, description.txt (also printed)
Rules: Quran text quoted in descriptions is copied from the reference text (never typed); scenes under CC BY are
credited (title, author, license, link) as their license requires; chapters are added for multi-part videos."""
import json, re, re, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import library as L

ROOT = Path(__file__).resolve().parent.parent
AR = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
SCHEDULE = "كل يوم على القناة: ٧ص الختمة المرتلة · ١ظ تلاوة وتأمّل · ٩م تلاوة قبل النوم"


def ayah(s, a):
    for line in open(ROOT / "raw/tanzil_uthmani.txt", encoding="utf-8"):
        if line.startswith(f"{s}|{a}|"):
            return line.rstrip("\n").split("|", 2)[2]


def total_ayat(s):
    return len(json.load(open(ROOT / f"raw/text_{s}.json", encoding="utf-8"))["verses"])


def dur(p):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def part_len(ep):
    """Length of a part that is not on disk: intro + recitation between the same cut points build.py uses + outro."""
    import build as B
    from fetch_surah import NAMES
    rec = ep["reciter_id"]
    ep.setdefault("audio", f"raw/{NAMES.get(rec, rec)}_{ep['surah']}.mp3")
    ep.setdefault("timings", f"raw/rec_{rec}_{ep['surah']}.json")
    raw = B.load_timings(ep)
    a0, a1 = ep.get("ayah_from", 1), ep.get("ayah_to") or total_ayat(ep["surah"])
    c0 = 0.0 if a0 == 1 else B.find_pause(ep, raw, a0 - 1)
    c1 = B.probe_duration(ROOT / ep["audio"]) if a1 + 1 not in raw else B.find_pause(ep, raw, a1)
    return ep["intro_seconds"] + (c1 - c0) + ep["outro_seconds"]


def scene_chapters(ep, t0):
    """Chapter lines for each scene of a part: the moment its first ayah starts on the video timeline."""
    import build as B
    from fetch_surah import NAMES
    rec = ep["reciter_id"]
    ep.setdefault("audio", f"raw/{NAMES.get(rec, rec)}_{ep['surah']}.mp3")
    ep.setdefault("timings", f"raw/rec_{rec}_{ep['surah']}.json")
    raw = B.load_timings(ep)
    a0 = ep.get("ayah_from", 1)
    c0 = 0.0 if a0 == 1 else B.find_pause(ep, raw, a0 - 1)
    out = []
    for k, sc in enumerate(ep["scenes"]):
        at = 0.0 if k == 0 else ep["intro_seconds"] + raw[sc["from_ayah"]]["timestamp_from"] / 1000 - c0
        rng_ = f"{sc['from_ayah']}–{sc['to_ayah']}".translate(AR) if sc["from_ayah"] != sc["to_ayah"] else str(sc["from_ayah"]).translate(AR)
        out.append(f"{ts(t0 + at)} {ep['surah_name']} {rng_}: {sc['why']}")
    return out


def ts(sec):
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60:02d}:{sec % 60:02d}"


def rng(part):
    s, a0, a1 = part["surah"], part.get("ayah_from", 1), part.get("ayah_to")
    a1 = a1 or total_ayat(s)
    if a0 == 1 and a1 == total_ayat(s):
        return f"سورة {part['surah_name']} كاملة"
    return f"سورة {part['surah_name']} {a0}–{a1}".translate(AR) if a0 != a1 else f"سورة {part['surah_name']} آية {a0}".translate(AR)


def credits(ids):
    lib = L.load()
    out = []
    for n in ids:
        c = lib.get(n)
        if c and "CC BY" in c["license"]:
            artist = re.sub("<[^>]+>", "", c.get("artist", "")).strip() or "—"
            out.append(f"• {c['title'].removeprefix('File:')} — {artist} — {c['license']} — {c['page']}")
    return out


def tag(s):
    return "#" + s.replace(" ", "_")


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    base = spec.get("base", spec)
    rec = base["reciter_name"]
    out_dir = ROOT / "build" / spec["id"]
    style, vertical = base.get("style"), base.get("format") == "vertical"
    used = []
    chapters = []
    if "parts" in spec:
        t = 0.0
        for i, p in enumerate(spec["parts"]):
            pid = f"{spec['id']}__p{i + 1:02d}"
            label = {255: "آية الكرسي"}.get(p.get("ayah_from")) if p["surah"] == 2 and p.get("ayah_from") == p.get("ayah_to") else None
            if p["surah"] == 2 and p.get("ayah_from") == 285:
                label = "خواتيم سورة البقرة"
            if style == "khatma" and len(p.get("scenes", [])) > 1:
                # long khatma parts: one chapter per section (where the scene changes), so the timeline is split by topic
                chapters += scene_chapters(base | p, t)
            else:
                chapters.append(f"{ts(t)} {label or rng(p)}")
            f = ROOT / "build" / pid / f"{pid}.mp4"
            t += dur(f) if f.exists() else part_len(base | p)
            rep = ROOT / "build" / pid / "report.json"
            if rep.exists():
                used += [s.get("clip", "").split("/")[-1].rsplit(".", 1)[0] for s in json.load(open(rep)).get("scenes", [])]
        ss = {p["surah"] for p in spec["parts"]}
        if style == "khatma":   # topic chapters already made; the summary names each part
            parts_txt = "، ".join(rng(p) for p in spec["parts"])
        elif len(ss) == 1:   # one surah split into parts (a new scene every part): name it as the whole range
            p0 = spec["parts"][0]
            whole = {"surah": p0["surah"], "surah_name": p0["surah_name"], "ayah_from": spec["parts"][0].get("ayah_from", 1),
                     "ayah_to": spec["parts"][-1].get("ayah_to")}
            parts_txt = rng(whole)
            # timestamps stay in Western digits: YouTube only reads those as chapters
            chapters = [c.split(" ", 1)[0] + " " + f"الآيات {p.get('ayah_from', 1)}–{p.get('ayah_to')}".translate(AR)
                        for c, p in zip(chapters, spec["parts"])]
        else:
            parts_txt = "، ".join(c.split(" ", 1)[1] for c in chapters)
    else:
        rep = out_dir / "report.json"
        if rep.exists():
            used = [s.get("clip", "").split("/")[-1].rsplit(".", 1)[0] for s in json.load(open(rep)).get("scenes", [])]
        parts_txt = rng(spec)

    parts_txt = base.get("title_mid", parts_txt)   # a hand-written middle part for long compilations
    # title: reciter | surah | kind of video | channel  (the order the user chose)
    CH = "أفلا يتفكرون"
    if style == "sleep" and spec.get("kind") == "before_sleep":
        title = f"{rec} | ما يُقرأ قبل النوم: آية الكرسي، خواتيم البقرة، الملك، يس والمعوذات | {CH}"
        intro = "ما يُستحب قراءته قبل النوم، بتلاوة هادئة ومشاهد ليل ساكنة، بإضاءة خافتة تناسب الغرفة المظلمة."
    elif style == "sleep":
        title = f"{rec} | {parts_txt} | تلاوة هادئة قبل النوم | {CH}"
        intro = "تلاوة هادئة قبل النوم بمشاهد ليل ساكنة وإضاءة خافتة تناسب الغرفة المظلمة."
    elif style == "khatma":
        title = f"{rec} | {base.get('series_label', 'الختمة المرتلة')} | {CH}"
        intro = f"الختمة المرتلة: جزء كل يوم. في هذا الجزء: {parts_txt}. الآيات على الشاشة كصفحات المصحف مع رقم الجزء والصفحة."
    elif "repeat" in spec:
        title = f"{rec} | حفظ {parts_txt} | كل آية {str(spec['repeat']).translate(AR)} مرات | {CH}"
        intro = "حفظ بالتكرار: كل آية تُتلى عدة مرات بصوت القارئ، ثم مراجعة الآيات معًا."
    elif vertical:
        title = f"{rec} | {parts_txt} | {CH} #shorts"
        intro = "مقطع قصير مع مشاهد حقيقية من خلق الله تتغير مع معاني الآيات."
    elif base.get("kahf"):
        title = f"{rec} | {parts_txt} | يوم الجمعة | {CH}"
        intro = "سورة الكهف يوم الجمعة."
    else:
        title = f"{rec} | {parts_txt} | تلاوة وتأمّل | {CH}"
        intro = "تلاوة مع مشاهد حقيقية من الطبيعة تتغير مع معاني الآيات، ومعاني الكلمات الصعبة على الشاشة."
    title = title[:100]

    desc = [title.replace(" #shorts", ""), "", intro, ""]
    if len(chapters) >= 2:   # a one-part video has no chapter list
        desc += ["الفهرس:"] + chapters + [""]
    desc += [f"التلاوة: {rec}",
             "النص: مصحف المدينة برواية حفص، ويُطابَق آليًا حرفًا بحرف مع مصدرين موثوقين قبل النشر.",
             "معاني الكلمات: التفسير الميسر." if (base.get("meanings") or (not style and "repeat" not in spec)) else None,
             "المشاهد: تصوير حقيقي للطبيعة، بلا أي مشاهد مولّدة.", "", SCHEDULE]
    # no credit lines: only scenes whose license needs none are used (library.FREE)
    names = [p["surah_name"] for p in spec.get("parts", [spec])]
    first = "قبل_النوم" if style == "sleep" else "الختمة_المرتلة" if style == "khatma" else f"سورة_{names[0]}"
    tags = ["#القرآن_الكريم", "#" + first.replace(" ", "_"), tag(re.sub(r"\s*\(.*?\)", "", rec).split()[-1])]
    desc += ["", " ".join(tags)]
    cr = credits(dict.fromkeys(used))   # only older videos still hold CC BY scenes; their credit goes at the very bottom
    if cr:
        desc += ["", "", "—", "مصادر بعض المشاهد:"] + cr
    desc = "\n".join(x for x in desc if x is not None)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "title.txt").write_text(title, encoding="utf-8")
    (out_dir / "description.txt").write_text(desc, encoding="utf-8")
    print(title + "\n" + "-" * 40 + "\n" + desc)


if __name__ == "__main__":
    main()
