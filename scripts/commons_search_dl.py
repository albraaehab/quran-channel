"""One search request (generator=search + videoinfo) then download the first usable clip.
Usage: commons_search_dl.py OUT_DIR NAME "query" [max_candidates]"""
import json, subprocess, sys, time, urllib.parse
from pathlib import Path
UA = "QuranVideoPipeline/0.1"
out, name, query = Path(sys.argv[1]), sys.argv[2], sys.argv[3]

def get(url, dest=None):
    for i in range(6):
        r = subprocess.run(["curl", "-sS", "-A", UA, "--max-time", "300", "-w", "%{http_code}", "-o", str(dest or "/dev/stdout"), url], capture_output=True)
        if r.stdout[-3:] == b"200":
            return r.stdout[:-3]
        print(f"  {r.stdout[-3:].decode()} -> wait {60*(i+1)}s", flush=True); time.sleep(60 * (i + 1))
    raise SystemExit("gave up")

q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": query + " filetype:video", "gsrnamespace": 6,
                            "gsrlimit": 20, "prop": "videoinfo", "viprop": "url|size|extmetadata|derivatives", "format": "json"})
pages = sorted(json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))["query"]["pages"].values(), key=lambda p: p.get("index", 99))
for p in pages:
    vi = p.get("videoinfo", [{}])[0]; m = vi.get("extmetadata", {})
    lic = m.get("LicenseShortName", {}).get("value", "")
    ders = {x["src"].rsplit(".", 3)[-3]: x["src"] for x in vi.get("derivatives", []) if x["src"].endswith(".vp9.webm")}
    src = ders.get("1080p") or ders.get("720p")
    ok = src and any(k in lic for k in ("CC0", "Public domain", "CC BY")) and "NC" not in lic and "ND" not in lic and (vi.get("duration") or 0) >= 8
    print(("✓ " if ok else "  ") + p["title"], lic, vi.get("width"), vi.get("duration"), flush=True)
    if ok:
        time.sleep(5)
        get(src, out / f"{name}.webm")
        lf = out / "licenses.json"; L = json.loads(lf.read_text()) if lf.exists() else {}
        L[name] = {"title": p["title"], "license": lic, "page": vi.get("descriptionurl"), "artist": m.get("Artist", {}).get("value", ""),
                   "size": [vi.get("width"), vi.get("height")], "duration": vi.get("duration")}
        lf.write_text(json.dumps(L, ensure_ascii=False, indent=1))
        print(f"DONE {name} {p['title']}"); break
else:
    print("NONE found")
