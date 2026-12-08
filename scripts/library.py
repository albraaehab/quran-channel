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
FREE = ("CC0", "Public domain", "CC BY")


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


def videos_of(clip, exclude_ep=None):
    return {u["episode"] for u in clip.get("used", []) if u["episode"] != exclude_ep}


def check_license(name, clip):
    lic = clip.get("license", "")
    if not any(k in lic for k in FREE) or "NC" in lic or "ND" in lic or not clip.get("page"):
        raise SystemExit(f"❌ المشهد {name} من غير رخصة حرة مسجلة أو من غير مصدر")


def pick(lib, tags, need, taken, ep_id, pingpong_ok=True):
    """Least-used clip that has all `tags`, not already in this video, with a free stretch; returns (name, start).
    A stretch shorter than `need` is fine when ping-pong looping is allowed (the stretch is then reused back and forth)."""
    best = None
    for name, c in lib.items():
        if name in taken or not set(tags) <= set(c["tags"]) or len(videos_of(c, ep_id)) >= MAX_VIDEOS:
            continue
        for s, e in free_stretches(c, ep_id):
            span = e - s
            if span >= need or (pingpong_ok and span >= min(need, 6)):
                score = (len(videos_of(c, ep_id)), -span)
                if best is None or score < best[0]:
                    best = (score, name, s)
                break
    if not best:
        raise SystemExit(f"❌ مفيش مشهد فاضي في المكتبة بالوسوم {tags} لمدة {need:.0f}ث — محتاجين مشاهد جديدة")
    return best[1], best[2]


def check_scene(lib, name, start, length, ep_id):
    c = lib.get(name)
    if c is None:
        raise SystemExit(f"❌ المشهد {name} مش في المكتبة")
    check_license(name, c)
    end = min(c["duration"], start + length)
    for u in c.get("used", []):
        if u["episode"] != ep_id and _overlap(start, end, u["start"], u["end"]):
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
