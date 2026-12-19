"""Contact sheets of ALL library clips (or those without a main subject), to set each clip's main subject by eye.
python3 scripts/subject_sheet.py OUT_DIR [--all]"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import library as L
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
lib = L.load()
names = [n for n, c in lib.items() if "--all" in sys.argv or not c.get("main")]
tiles = []
for n in names:
    c, t = lib[n], out / f"{n}.jpg"
    if not t.exists():
        f = L.ROOT / c["file"]
        if c.get("thumb"):
            subprocess.run(["curl", "-sS", "--max-time", "30", "-o", str(out / f"{n}_src.jpg"), c["thumb"]]); __import__("time").sleep(1.5)
            src = ["-i", str(out / f"{n}_src.jpg")]
        elif f.exists():
            src = ["-ss", "2", "-i", str(f)]
        else:
            continue
        subprocess.run(["ffmpeg", "-v", "error", "-y", *src, "-frames:v", "1", "-vf",
                        f"scale=400:225:force_original_aspect_ratio=increase,crop=400:225,drawtext=text='{n}':x=6:y=4:fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.6",
                        str(t)])
    if t.exists():
        tiles.append(t)
for k in range(0, len(tiles), 16):
    grp = tiles[k:k + 16]
    ins = sum([["-i", str(x)] for x in grp], [])
    lay = "|".join(f"{(i % 4) * 400}_{(i // 4) * 225}" for i in range(len(grp)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex",
                    f"xstack=inputs={len(grp)}:layout={lay}:fill=black" if len(grp) > 1 else "null",
                    str(out / f"all{k // 16}.jpg")])
print(len(tiles), "clips")
