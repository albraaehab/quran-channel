import json,sys,urllib.parse,subprocess
titles=sys.argv[1:]
q="|".join(titles)
url="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode({"action":"query","titles":q,"prop":"videoinfo","viprop":"url|size|mediatype|extmetadata|derivatives","format":"json"})
d=json.loads(subprocess.check_output(["curl","-sS","-A","QuranVideoPipeline/0.1","--max-time","30",url]))
for p in d["query"]["pages"].values():
    vi=p.get("videoinfo",[{}])[0]; m=vi.get("extmetadata",{})
    g=lambda k:m.get(k,{}).get("value","")
    print(json.dumps({"title":p["title"],"url":vi.get("url"),"w":vi.get("width"),"h":vi.get("height"),"dur":vi.get("duration"),"license":g("LicenseShortName"),"artist":g("Artist")[:80],"derivs":[x["src"] for x in vi.get("derivatives",[]) if "1080p" in x.get("src","") or "720p" in x.get("src","")][:2]},ensure_ascii=False))
