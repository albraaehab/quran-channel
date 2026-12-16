"""Scene library: every real clip we may use, its license and tags, and where it has been used.

Rules (checked at build time):
- every clip must have a recorded free license (CC0 / public domain / CC BY) and its source page;
- in a final video, a stretch of a clip already used in another final video is never used again;
- one clip appears at most once per video (one-scene styles like sleep excepted), and in at most MAX_VIDEOS videos;
- scenes can name tags instead of a clip: the least-used matching clip, at a stretch nobody used yet, is picked.

Usage log lives in raw/clips/library.json (committed), so the history survives between sessions.
CLI: python3 scripts/library.py            -> table of clips, tags, seconds used / free
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "raw/clips/library.json"
MAX_VIDEOS = 3
# Only licenses that need no credit line: the user wants descriptions without source credits, and CC BY requires one.
FREE = ("CC0", "Public domain", "Pixabay Content License")


def load():
    return json.loads(LIB.read_text(encoding="utf-8"))


def save(lib):
    LIB.write_text(json.dumps(lib, ensure_ascii=False, indent=1), encoding="utf-8")


def _overlap(a0, a1, b0, b1):
    return a0 < b1 - 0.01 and b0 < a1 - 0.01


def free_stretches(clip, exclude_ep=None):
    """Unused [start, end) stretches of a clip (uses from final videos only, except the episode being rebuilt)."""
    used = sorted((u["start"], u["end"]) for u in clip.get("used", []) if u["episode"] != exclude_ep)
    out, t = [], 0.0
    for s, e in used:
        if s > t:
            out.append((t, s))
        t = max(t, e)
    if t < clip["duration"]:
        out.append((t, clip["duration"]))
    return out


def video_of(ep_id):
    """Parts of one long video (<id>__p01, __p02 ...) are the same video."""
    return ep_id.split("__p")[0]


def videos_of(clip, exclude_ep=None):
    ex = video_of(exclude_ep) if exclude_ep else None
    return {video_of(u["episode"]) for u in clip.get("used", []) if video_of(u["episode"]) != ex}


def check_license(name, clip):
    lic = clip.get("license", "")
    if not any(lic.startswith(k) for k in FREE) or "NC" in lic or "ND" in lic or not clip.get("page"):
        raise SystemExit(f"❌ المشهد {name} من غير رخصة حرة مسجلة أو من غير مصدر")


def pick(lib, tags, need, taken, ep_id, pingpong_ok=True, main=None):
    """Least-used clip whose main subject (set by eye at review) is one of `main`, or, without `main`, that has all `tags`, not already in this video, with a free stretch; returns (name, start).
    A stretch shorter than `need` is fine when ping-pong looping is allowed (the stretch is then reused back and forth)."""
    best = None
    for name, c in lib.items():
        if name in taken or not any(c["license"].startswith(k) for k in FREE) or not c.get("reviewed", True) or (c.get("main") not in main if main else not set(tags) <= set(c["tags"])) or len(videos_of(c, ep_id)) >= MAX_VIDEOS:
            continue
        for s, e in free_stretches(c, ep_id):
            span = e - s
            if span >= need or (pingpong_ok and span >= min(need, 6)):
                score = (len(videos_of(c, ep_id)), -span)
                if best is None or score < best[0]:
                    best = (score, name, s)
                break
    if not best:
        raise SystemExit(f"❌ مفيش مشهد فاضي في المكتبة {'موضوعه ' + str(main) if main else 'بالوسوم ' + str(tags)} لمدة {need:.0f}ث — محتاجين مشاهد جديدة")
    return best[1], best[2]


def check_scene(lib, name, start, length, ep_id):
    c = lib.get(name)
    if c is None:
        raise SystemExit(f"❌ المشهد {name} مش في المكتبة")
    check_license(name, c)
    end = min(c["duration"], start + length)
    for u in c.get("used", []):
        if video_of(u["episode"]) != video_of(ep_id) and _overlap(start, end, u["start"], u["end"]):
            raise SystemExit(f"❌ المشهد {name} من {start:.0f} لـ {end:.0f}ث اتستخدم قبل كده في {u['episode']}")
    if len(videos_of(c, ep_id)) >= MAX_VIDEOS:
        raise SystemExit(f"❌ المشهد {name} اتستخدم في {MAX_VIDEOS} فيديوهات خلاص")


def record(lib, ep_id, uses):
    """uses: [(name, start, end)] for a FINAL video. Replaces this episode's earlier record."""
    for c in lib.values():
        c["used"] = [u for u in c.get("used", []) if u["episode"] != ep_id]
    for name, s, e in uses:
        lib[name].setdefault("used", []).append({"episode": ep_id, "start": round(s, 2), "end": round(e, 2)})
    save(lib)


if __name__ == "__main__":
    lib = load()
    for n, c in lib.items():
        used = sum(u["end"] - u["start"] for u in c.get("used", []))
        print(f"{n:12s} {c['duration']:6.1f}ث  مستخدم {used:5.1f}ث في {len(videos_of(c))} فيديو  "
              f"{c['license']:14s} {','.join(c['tags'])}")


# ---------------------------------------------------------------- files on demand
# Only the catalog (this json) is kept; a clip file is downloaded when a video needs it, and can be deleted after.
def _pixabay_key():
    return (Path.home() / ".config/quran/pixabay_key").read_text().strip()


def ensure_file(lib, name):
    """Make sure the clip's file is on disk (download it if not). Returns its path."""
    import hashlib, time
    c = lib[name]
    dest = ROOT / c["file"]
    if dest.exists():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    import os
    tmp = dest.with_suffix(f".{os.getpid()}.dl")   # per-process names + atomic rename: two builds never share a half file
    if c["source"] == "Pixabay":
        q = f"https://pixabay.com/api/videos/?key={_pixabay_key()}&id={c['pixabay_id']}"
        h = json.loads(subprocess.check_output(["curl", "-sS", "--max-time", "40", q]))["hits"][0]
        v = next(h["videos"][k] for k in ("large", "medium") if h["videos"].get(k, {}).get("url")
                 and 1920 <= h["videos"][k]["width"] <= 2560)
        for i in range(6):   # the CDN answers "Rate limit exceeded" when asked too fast: wait and retry
            code = subprocess.run(["curl", "-sS", "--max-time", "300", "-o", str(tmp), "-w", "%{http_code}", v["url"]],
                                  capture_output=True, text=True).stdout
            if code == "200" and tmp.stat().st_size > 100_000:
                break
            print(f"   … Pixabay {code}، مستني {20 * (i + 1)}ث", flush=True)
            time.sleep(20 * (i + 1))
        else:
            raise SystemExit(f"❌ ما قدرتش أنزّل المشهد {name} من Pixabay")
    else:   # Wikimedia Commons: the 1080p (or 720p) transcode, polite retries on rate limits
        t = c["title"].removeprefix("File:").replace(" ", "_")
        m = hashlib.md5(t.encode()).hexdigest()
        for res in ("1080p", "720p"):
            url = f"https://upload.wikimedia.org/wikipedia/commons/transcoded/{m[0]}/{m[:2]}/{t}/{t}.{res}.vp9.webm"
            for i in range(5):
                code = subprocess.run(["curl", "-sS", "-A", "QuranVideoPipeline/0.1", "--max-time", "300", "-o", str(tmp),
                                       "-w", "%{http_code}", url], capture_output=True, text=True).stdout
                if code == "200" or code == "404":
                    break
                time.sleep(30 * (i + 1))
            if code == "200":
                break
        else:
            raise SystemExit(f"❌ ما قدرتش أنزّل المشهد {name} من ويكيميديا")
    # normalize: 1080p h264, keyframe every second, no audio — seeking anywhere starts on a clean frame
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(tmp), "-an", "-vf", "scale=1920:-2,fps=30", "-c:v", "libx264",
                    "-crf", "18", "-preset", "medium", "-g", "30", "-pix_fmt", "yuv420p", "-f", "mp4", str(tmp) + ".mp4"], check=True)
    tmp.unlink()
    os.replace(str(tmp) + ".mp4", dest)
    print(f"   ⬇ نزّلت المشهد {name}")
    return dest


def review(lib, approve=(), reject=None):
    """Record review decisions: approved clips become usable; rejected ones are dropped and never fetched again."""
    rj = ROOT / "raw/clips/rejected.json"
    rejected = json.loads(rj.read_text(encoding="utf-8")) if rj.exists() else {}
    for n in approve:
        lib[n]["reviewed"] = True
    for n, why in (reject or {}).items():
        c = lib.pop(n)
        rejected[str(c.get("pixabay_id", n))] = why
        f = ROOT / c["file"]
        if f.exists():
            f.unlink()
    rj.write_text(json.dumps(rejected, ensure_ascii=False, indent=1), encoding="utf-8")
    save(lib)
