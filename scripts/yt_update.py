"""Replace the description of an uploaded video (keeps its title, tags and category).
python scripts/yt_update.py VIDEO_ID DESCRIPTION_FILE"""
import json, os, sys, urllib.request
sys.path.insert(0, __import__("os").path.dirname(__file__))
from yt_upload import token

vid, f = sys.argv[1], sys.argv[2]
if f == "--public":    # back to public
    import urllib.request as U
    auth = {"Authorization": f"Bearer {token()}", "Content-Type": "application/json"}
    U.urlopen(U.Request("https://www.googleapis.com/youtube/v3/videos?part=status", method="PUT", headers=auth,
              data=json.dumps({"id": vid, "status": {"privacyStatus": "public"}}).encode())).read()
    print("made public:", vid); sys.exit()
if f == "--private":   # take a video off the channel's public view (kept, not deleted)
    import urllib.request as U
    auth = {"Authorization": f"Bearer {token()}", "Content-Type": "application/json"}
    U.urlopen(U.Request("https://www.googleapis.com/youtube/v3/videos?part=status", method="PUT", headers=auth,
              data=json.dumps({"id": vid, "status": {"privacyStatus": "private"}}).encode())).read()
    print("made private:", vid); sys.exit()
auth = {"Authorization": f"Bearer {token()}"}
cur = json.load(urllib.request.urlopen(urllib.request.Request(
    f"https://www.googleapis.com/youtube/v3/videos?part=snippet&id={vid}", headers=auth)))["items"][0]["snippet"]
body = {"id": vid, "snippet": {k: cur[k] for k in ("title", "categoryId", "tags", "defaultLanguage", "defaultAudioLanguage") if k in cur}}
body["snippet"]["description"] = open(f, encoding="utf-8").read().strip()[:5000]
tf = os.path.join(os.path.dirname(f), "title.txt")
if os.path.exists(tf):   # the title is kept in step with the corrected text too
    body["snippet"]["title"] = open(tf, encoding="utf-8").read().strip()[:100]
req = urllib.request.Request("https://www.googleapis.com/youtube/v3/videos?part=snippet", data=json.dumps(body).encode(),
                             method="PUT", headers=auth | {"Content-Type": "application/json"})
urllib.request.urlopen(req).read()
print("description updated:", vid, cur["title"][:60])
th = os.path.join(os.path.dirname(f), "thumb.jpg")
if os.path.exists(th):   # the episode's thumbnail too (e.g. a video that went up before its thumbnail was ready)
    req = urllib.request.Request(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid}",
                                 data=open(th, "rb").read(), method="POST", headers=auth | {"Content-Type": "image/jpeg"})
    urllib.request.urlopen(req).read()
    print("thumbnail set:", vid)
