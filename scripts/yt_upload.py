"""Upload one finished video to the channel with the YouTube Data API (standard library only).

python scripts/yt_upload.py VIDEO.mp4 --title-file title.txt --desc-file description.txt
       [--thumb thumb.jpg] [--privacy private|unlisted|public] [--publish-at 2026-12-18T05:00:00Z]

Keys come from the environment (GitHub secrets): YT_CLIENT_ID, YT_CLIENT_SECRET, YT_REFRESH_TOKEN.
--publish-at schedules the video: it stays private until that time, then YouTube makes it public."""
import argparse, json, os, sys, time, urllib.error, urllib.parse, urllib.request


def token():
    data = urllib.parse.urlencode({
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}).encode()
    try:
        with urllib.request.urlopen("https://oauth2.googleapis.com/token", data) as r:
            return json.load(r)["access_token"]
    except urllib.error.HTTPError as e:
        sys.exit(f"could not get an access token ({e.code}): {e.read().decode()[:300]}\n"
                 "If it says invalid_grant, the refresh token expired: make a new one in the OAuth Playground.")


def call(req):
    try:
        with urllib.request.urlopen(req) as r:
            return r
    except urllib.error.HTTPError as e:
        sys.exit(f"YouTube said {e.code}: {e.read().decode()[:600]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--title-file", required=True); ap.add_argument("--desc-file", required=True)
    ap.add_argument("--thumb"); ap.add_argument("--privacy", default="private"); ap.add_argument("--publish-at")
    ap.add_argument("--tags", default="القرآن الكريم,تلاوة,قرآن,أفلا يتفكرون")
    a = ap.parse_args()

    title = open(a.title_file, encoding="utf-8").read().strip()[:100]
    desc = open(a.desc_file, encoding="utf-8").read().strip()[:5000]
    status = {"privacyStatus": a.privacy, "selfDeclaredMadeForKids": False, "embeddable": True}
    if a.publish_at:
        status["privacyStatus"] = "private"
        status["publishAt"] = a.publish_at
    meta = {"snippet": {"title": title, "description": desc, "tags": a.tags.split(","), "categoryId": "27",
                        "defaultLanguage": "ar", "defaultAudioLanguage": "ar"},
            "status": status}
    auth = {"Authorization": f"Bearer {token()}"}
    size = os.path.getsize(a.video)

    # resumable upload: open a session, then send the file
    req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=json.dumps(meta).encode(), method="POST",
        headers=auth | {"Content-Type": "application/json; charset=UTF-8",
                        "X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(size)})
    url = call(req).headers["Location"]
    for attempt in range(5):
        try:
            with open(a.video, "rb") as f:
                req = urllib.request.Request(url, data=f, method="PUT",
                                             headers=auth | {"Content-Type": "video/mp4", "Content-Length": str(size)})
                with urllib.request.urlopen(req, timeout=3600) as r:
                    vid = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code < 500:
                sys.exit(f"upload refused ({e.code}): {e.read().decode()[:600]}")
            print(f"upload error {e.code}, retrying"); time.sleep(10 * (attempt + 1))
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            print(f"upload interrupted ({e}), retrying"); time.sleep(10 * (attempt + 1))
    else:
        sys.exit("upload failed after retries")
    print(f"uploaded: https://youtu.be/{vid['id']}  status={vid['status'].get('privacyStatus')}"
          f"  publishAt={vid['status'].get('publishAt', '-')}")

    if a.thumb and os.path.exists(a.thumb):
        with open(a.thumb, "rb") as f:
            body = f.read()
        req = urllib.request.Request(
            f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={vid['id']}",
            data=body, method="POST", headers=auth | {"Content-Type": "image/jpeg"})
        try:
            urllib.request.urlopen(req).read()
            print("thumbnail set")
        except urllib.error.HTTPError as e:   # e.g. channel not yet allowed custom thumbnails
            print(f"thumbnail not set ({e.code}): {e.read().decode()[:300]}")
    with open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a") as s:
        s.write(f"Uploaded: https://youtu.be/{vid['id']} ({title})\n")


if __name__ == "__main__":
    main()
