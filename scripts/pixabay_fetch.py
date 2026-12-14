"""Add Pixabay clips to the scene CATALOG (no video download): id, tags, duration, thumbnail.

Usage: python3 scripts/pixabay_fetch.py "<query>" tag1,tag2 [count]
Key: ~/.config/quran/pixabay_key (never in the repository).
Filters: 1080p+ landscape, 10s or longer, no people/animals/buildings in Pixabay's tags, not rejected before.
New entries are "reviewed": false; scripts/review_sheet.py shows their thumbnails, and only approved clips are used.
The video file itself is downloaded only when a video needs it (library.ensure_file).
Pixabay Content License: free for commercial use, no attribution required."""
import json, subprocess, sys, urllib.parse
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import library as L

PEOPLE = {"person", "people", "man", "woman", "men", "women", "girl", "boy", "child", "children", "kid", "human", "crowd",
          "tourist", "couple", "family", "face", "hand", "hands", "portrait", "silhouette", "hiker", "surfer", "swimmer",
          "fisherman", "farmer", "worker", "car", "city", "traffic", "train", "railway", "road", "house", "cabin", "tent",
          "village", "building", "festival", "party", "dance", "music", "church", "temple", "christmas", "cross", "statue",
          "animal", "dog", "cat", "pig", "bird", "birds", "horse", "cow", "fish", "planet", "planets", "galaxy", "space",
          "animation", "3d", "render", "cgi", "abstract", "green-screen", "ai-generated", "generated"}


def main():
    query, tags = sys.argv[1], sys.argv[2].split(",")
    want = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    q = urllib.parse.urlencode({"key": L._pixabay_key(), "q": query, "per_page": 80, "safesearch": "true", "order": "popular"})
    hits = json.loads(subprocess.check_output(["curl", "-sS", "--max-time", "40", "https://pixabay.com/api/videos/?" + q]))["hits"]
    lib = L.load()
    rj = L.ROOT / "raw/clips/rejected.json"
    have = {c.get("pixabay_id") for c in lib.values()} | {int(k) for k in (json.loads(rj.read_text()) if rj.exists() else {})
                                                         if k.isdigit()}
    added = 0
    for h in hits:
        if added >= want:
            break
        words = {w.strip().lower() for t in h["tags"].split(",") for w in t.split()}
        v = next((h["videos"][k] for k in ("large", "medium") if h["videos"].get(k, {}).get("url")
                  and 1920 <= h["videos"][k]["width"] <= 2560 and h["videos"][k]["width"] > h["videos"][k]["height"]), None)
        if h["id"] in have or words & PEOPLE or h["duration"] < 10 or not v:
            continue
        name = f"px{h['id']}"
        lib[name] = {"file": f"raw/clips/{name}.mp4", "duration": float(h["duration"]), "source": "Pixabay",
                     "pixabay_id": h["id"], "title": h["tags"], "page": h["pageURL"], "license": "Pixabay Content License",
                     "artist": h.get("user", ""), "thumb": v.get("thumbnail", ""), "tags": tags, "reviewed": False, "used": []}
        added += 1
    L.save(lib)
    print(f"اتضاف {added} مشهد للقايمة لـ «{query}» (مستني المراجعة)")


if __name__ == "__main__":
    main()
