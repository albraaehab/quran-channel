"""Collect top YouTube search results (title, channel, views, thumbnail) for research. Read-only."""
import json, re, subprocess, sys, urllib.parse
from pathlib import Path
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
results = {}
for q in sys.argv[2:]:
    url = "https://www.youtube.com/results?" + urllib.parse.urlencode({"search_query": q, "hl": "ar", "gl": "EG"})
    page = subprocess.run(["curl", "-sS", "-A", UA, "-H", "Accept-Language: ar,en;q=0.8", "--max-time", "40", url],
                          capture_output=True, text=True).stdout
    m = re.search(r"var ytInitialData = (\{.*?\});</script>", page)
    if not m:
        print("no data for", q, len(page)); continue
    data = json.loads(m.group(1))
    vids = []
    def walk(o):
        if isinstance(o, dict):
            if "videoRenderer" in o:
                v = o["videoRenderer"]
                txt = lambda k: "".join(r.get("text", "") for r in v.get(k, {}).get("runs", [])) or v.get(k, {}).get("simpleText", "")
                vids.append({"id": v["videoId"], "title": txt("title"), "channel": txt("ownerText"),
                             "views": v.get("viewCountText", {}).get("simpleText", ""), "length": v.get("lengthText", {}).get("simpleText", ""),
                             "age": v.get("publishedTimeText", {}).get("simpleText", "")})
            for x in o.values(): walk(x)
        elif isinstance(o, list):
            for x in o: walk(x)
    walk(data)
    results[q] = vids[:15]
    print(f"{q}: {len(vids)} videos")
(out / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=1))
