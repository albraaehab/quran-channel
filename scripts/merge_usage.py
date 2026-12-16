"""Put one video's scene usage from a saved library file into the current library.
Used when the library changed on main while a render ran: python scripts/merge_usage.py SAVED.json VIDEO_ID"""
import json, sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
import library as L

saved = json.load(open(sys.argv[1], encoding="utf-8"))
vid = sys.argv[2]
lib = L.load()
for name, c in lib.items():
    c["used"] = [u for u in c.get("used", []) if L.video_of(u["episode"]) != vid]
for name, c in saved.items():
    mine = [u for u in c.get("used", []) if L.video_of(u["episode"]) == vid]
    if mine:
        if name not in lib:
            lib[name] = c
            lib[name]["used"] = []
        lib[name].setdefault("used", []).extend(mine)
L.save(lib)
print("merged usage of", vid)
