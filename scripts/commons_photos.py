"""Search Wikimedia Commons for photos (free licenses only) and download 1920px-wide previews of the candidates.
Usage: commons_photos.py OUT_DIR "query" [limit]  -> OUT_DIR/cand_N.jpg + OUT_DIR/candidates.json"""
import json, subprocess, sys, time, urllib.parse
from pathlib import Path
UA = "QuranVideoPipeline/0.1"
out, query = Path(sys.argv[1]), sys.argv[2]
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 12
out.mkdir(parents=True, exist_ok=True)

def get(url, dest=None):
    for i in range(5):
        r = subprocess.run(["curl", "-sS", "-A", UA, "--max-time", "120", "-w", "%{http_code}", "-o", str(dest or "/dev/stdout"), url], capture_output=True)
        if r.stdout[-3:] == b"200":
            return r.stdout[:-3]
        print(f"  {r.stdout[-3:].decode()} -> wait {30*(i+1)}s", flush=True); time.sleep(30 * (i + 1))
    raise SystemExit("gave up")

q = urllib.parse.urlencode({"action": "query", "generator": "search", "gsrsearch": query + " filetype:bitmap", "gsrnamespace": 6,
                            "gsrlimit": lim, "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": 1920, "format": "json"})
pages = sorted(json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))["query"]["pages"].values(), key=lambda p: p.get("index", 99))
cf = out / "candidates.json"
C = json.loads(cf.read_text()) if cf.exists() else {}
for p in pages:
    ii = p.get("imageinfo", [{}])[0]; m = ii.get("extmetadata", {})
    lic = m.get("LicenseShortName", {}).get("value", "")
    ok = any(k in lic for k in ("CC0", "Public domain", "CC BY")) and "NC" not in lic and "ND" not in lic \
         and ii.get("width", 0) >= 1920 and ii.get("width", 0) > ii.get("height", 1)
    print(("✓ " if ok else "  ") + p["title"], lic, ii.get("width"), ii.get("height"), flush=True)
    if ok:
        n = f"cand_{len(C)}"
        time.sleep(3)
        get(ii["thumburl"], out / f"{n}.jpg")
        C[n] = {"title": p["title"], "license": lic, "page": ii.get("descriptionurl"),
                "artist": m.get("Artist", {}).get("value", ""), "thumb": ii["thumburl"]}
        cf.write_text(json.dumps(C, ensure_ascii=False, indent=1))
