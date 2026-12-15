#!/usr/bin/env python3
"""One long video made of several parts (surahs or excerpts) in the same style, e.g. a sleep video or a khatma juz.
Each part is built and verified by build.py on its own (text, audio, scenes from the library), then the parts are
joined without re-encoding, so nothing inside a part changes.

Spec: {"id": ..., "base": {common keys: style, reciter_id, reciter_name, intro_seconds, ...},
       "parts": [{"surah": 2, "surah_name": "البقرة", "ayah_from": 255, "ayah_to": 255, "scenes": [...]}, ...]}
Audio/timing files are found by reciter and surah (raw/<name>_<surah>.mp3, raw/rec_<rec>_<surah>.json).
Usage: python3 scripts/build_multi.py episodes/x.json [--final]"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_surah import NAMES

ROOT = Path(__file__).resolve().parent.parent


def main():
    spec = json.load(open(sys.argv[1], encoding="utf-8"))
    final = "--final" in sys.argv
    out_dir = ROOT / "build" / spec["id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    rec = spec["base"]["reciter_id"]
    files = []
    for i, part in enumerate(spec["parts"]):
        ep = dict(spec["base"]) | part
        ep["id"] = f"{spec['id']}__p{i + 1:02d}"
        if spec["base"].get("one_scene") and i > 0:   # one background for the whole video: reuse part 1's scene
            first = json.load(open(ROOT / "build" / f"{spec['id']}__p01" / "report.json"))["scenes"][0]
            ep["scenes"] = [{"from_ayah": part.get("ayah_from", 1), "to_ayah": part.get("ayah_to") or len(json.load(open(
                ROOT / f"raw/text_{part['surah']}.json"))["verses"]), "clip": first["clip"], "clip_start": first["clip_start"],
                "why": "نفس مشهد الجزء الأول: خلفية واحدة طول الفيديو"}]
        ep.setdefault("audio", f"raw/{NAMES.get(rec, rec)}_{part['surah']}.mp3")
        ep.setdefault("timings", f"raw/rec_{rec}_{part['surah']}.json")
        pf = out_dir / f"part{i + 1:02d}.json"
        pf.write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"── الجزء {i + 1}/{len(spec['parts'])}: سورة {part['surah_name']}", flush=True)
        done = ROOT / "build" / ep["id"] / "report.json"
        if final and done.exists():   # resume: a part that finished and passed every check is not built again
            print("   خلص قبل كده واتفحص — هكمل من بعده", flush=True)
            files.append(ROOT / "build" / ep["id"] / f"{ep['id']}.mp4")
            continue
        r = subprocess.run([sys.executable, str(ROOT / "scripts/build.py"), str(pf)] + (["--final"] if final else []))
        if r.returncode:
            sys.exit(f"❌ الجزء {i + 1} فشل — الفيديو الطويل ما اتعملش")
        files.append(ROOT / "build" / ep["id"] / f"{ep['id']}.mp4")
    lst = out_dir / "parts.txt"
    lst.write_text("".join(f"file '{f}'\n" for f in files), encoding="utf-8")
    out = out_dir / f"{spec['id']}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    "-movflags", "+faststart", str(out)], check=True)
    dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)]))
    want = sum(float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                              str(f)])) for f in files)
    if abs(dur - want) > 1.0:
        sys.exit(f"❌ طول الفيديو بعد الدمج ({dur:.1f}ث) مختلف عن مجموع الأجزاء ({want:.1f}ث)")
    print(f"✅ الفيديو الطويل: {out} ({dur / 60:.1f} دقيقة، {len(files)} أجزاء، كل جزء اتفحص لوحده)")


if __name__ == "__main__":
    main()
