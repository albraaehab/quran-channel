"""Contact sheets of the thumbnails of clips not reviewed yet (to look for people, buildings, CGI).
Usage: python3 scripts/review_sheet.py OUT_DIR   -> OUT_DIR/sheetN.jpg (16 clips each, labelled)"""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import library as L

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
lib = L.load()
todo = [n for n, c in lib.items() if c.get("reviewed") is False]
tiles = []
for n in todo:
    c, t = lib[n], out / f"{n}.jpg"
    src = out / f"{n}_src.jpg"
    if c.get("thumb"):
        subprocess.run(["curl", "-sS", "--max-time", "30", "-o", str(src), c["thumb"]], check=True)
    else:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{c['duration'] / 2:.1f}", "-i", str(L.ROOT / c["file"]),
                        "-frames:v", "1", str(src)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"scale=400:225,drawtext=text='{n}':x=6:y=6:"
                    "fontsize=22:fontcolor=yellow:box=1:boxcolor=black@0.7", "-q:v", "4", str(t)], check=True)
    tiles.append(str(t))
for s in range(0, len(tiles), 16):
    g = tiles[s:s + 16]
    lay = "|".join(f"{(i % 4) * 400}_{(i // 4) * 225}" for i in range(len(g)))
    subprocess.run(["ffmpeg", "-v", "error", "-y", *sum([["-i", x] for x in g], []), "-filter_complex",
                    f"xstack=inputs={len(g)}:layout={lay}:fill=black", "-q:v", "4", str(out / f"sheet{s // 16}.jpg")], check=True)
print(f"{len(todo)} مشهد محتاج مراجعة → {out}")
