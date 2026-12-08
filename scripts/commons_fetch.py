"""Polite Wikimedia Commons fetcher: one request at a time, backs off on rate limits.
Usage: python3 commons_fetch.py OUT_DIR name=File:Title.webm ...  -> downloads 1080p/720p transcode + writes licenses.json"""
import json, subprocess, sys, time, urllib.parse
from pathlib import Path
UA = "QuranVideoPipeline/0.1"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)

def get(url, dest=None):
    for i in range(8):
        cmd = ["curl", "-sS", "-A", UA, "--max-time", "300", "-w", "%{http_code}", "-o", str(dest or "/dev/stdout"), url]
        r = subprocess.run(cmd, capture_output=True)
        code = r.stdout[-3:].decode()
        if code == "200":
            return r.stdout[:-3]
        print(f"  {code} -> wait {30*(i+1)}s", flush=True); time.sleep(30 * (i + 1))
    raise SystemExit("gave up: " + url)

lic = json.loads((out / "licenses.json").read_text()) if (out / "licenses.json").exists() else {}
for arg in sys.argv[2:]:
    name, title = arg.split("=", 1)
    if (out / f"{name}.webm").exists() and name in lic:
        continue
    q = urllib.parse.urlencode({"action": "query", "titles": title, "prop": "videoinfo",
                                "viprop": "url|size|extmetadata|derivatives", "format": "json"})
    d = json.loads(get("https://commons.wikimedia.org/w/api.php?" + q))
    vi = next(iter(d["query"]["pages"].values()))["videoinfo"][0]
    m = vi.get("extmetadata", {})
    lname = m.get("LicenseShortName", {}).get("value", "")
    if not any(k in lname for k in ("CC0", "Public domain", "CC BY")) or "NC" in lname or "ND" in lname:
        print(f"skip {name}: license {lname}"); continue
    ders = {x["src"].rsplit(".", 3)[-3]: x["src"] for x in vi.get("derivatives", []) if x["src"].endswith(".vp9.webm")}
    src = ders.get("1080p") or ders.get("720p")
    if not src:
        print(f"skip {name}: no 720p/1080p transcode ({list(ders)})"); continue
    time.sleep(3)
    get(src, out / f"{name}.webm")
    lic[name] = {"title": title, "license": lname, "page": vi.get("descriptionurl"),
                 "artist": m.get("Artist", {}).get("value", ""), "size": [vi.get("width"), vi.get("height")],
                 "duration": vi.get("duration")}
    (out / "licenses.json").write_text(json.dumps(lic, ensure_ascii=False, indent=1))
    print(f"ok {name}: {lname} {vi.get('width')}x{vi.get('height')} {vi.get('duration')}s", flush=True)
    time.sleep(3)
