"""Download what an episode spec needs (text, timings, audio, tafsir, page/juz) for every surah in it.
Usage: python3 scripts/prepare.py episodes/x.json"""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
spec = json.load(open(sys.argv[1], encoding="utf-8"))
base = spec.get("base", spec)
rec = base["reciter_id"]
surahs = sorted({p["surah"] for p in spec["parts"]}) if "parts" in spec else [spec["surah"]]
for s in surahs:
    subprocess.run([sys.executable, str(ROOT / "scripts/fetch_surah.py"), str(s), str(rec)], check=True)
