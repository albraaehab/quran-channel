"""Print the state of channel videos: privacy, scheduled time, views, likes, and whether YouTube blocks them anywhere.
python scripts/yt_status.py ID [ID ...]   (keys from YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN)"""
import json, sys, urllib.parse, urllib.request
sys.path.insert(0, __import__("os").path.dirname(__file__))
from yt_upload import token

ids = ",".join(sys.argv[1:])
q = urllib.parse.urlencode({"part": "snippet,status,statistics,contentDetails", "id": ids, "maxResults": 50})
req = urllib.request.Request(f"https://www.googleapis.com/youtube/v3/videos?{q}", headers={"Authorization": f"Bearer {token()}"})
data = json.load(urllib.request.urlopen(req))
found = set()
for v in data.get("items", []):
    found.add(v["id"])
    st, s, cd = v["status"], v.get("statistics", {}), v.get("contentDetails", {})
    rr = cd.get("regionRestriction", {})
    blocked = "BLOCKED in %d countries" % len(rr["blocked"]) if rr.get("blocked") else ("allowed only in %d" % len(rr["allowed"]) if "allowed" in rr else "not blocked")
    print(f"{v['id']} | {st['privacyStatus']:8s} | publishAt={st.get('publishAt', '-')} | upload={st.get('uploadStatus')} | "
          f"views={s.get('viewCount', '0')} likes={s.get('likeCount', '0')} comments={s.get('commentCount', '0')} | {blocked} | {v['snippet']['title'][:70]}")
for i in sys.argv[1:]:
    if i not in found:
        print(f"{i} | not found (deleted, or not on this channel)")
