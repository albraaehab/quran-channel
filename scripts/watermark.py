"""Put the channel mark, small and half transparent, in a corner of a finished video or thumbnail.
The audio is copied untouched (no re-encode), so the recitation checks done on the video still hold.

Usage: python3 scripts/watermark.py IN.mp4|IN.jpg [OUT]   (OUT defaults to replacing IN)
Placement: landscape video -> bottom-left; vertical short -> top-left (YouTube's buttons cover bottom/right);
thumbnail -> top-left. Mark file: brand/mark_current.png (the logo the user chose)."""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARK = ROOT / "brand/watermark_video.png"   # the chosen mark with the channel name under it (420x470)


def probe(path):
    s = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                            "stream=width,height", "-of", "json", str(path)]))["streams"][0]
    return s["width"], s["height"]


def main():
    src = Path(sys.argv[1])
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else src
    w, h = probe(src)
    image = src.suffix.lower() in (".jpg", ".jpeg", ".png")
    if image:                       # thumbnail: a bit bigger and clearer, top-left
        mw, alpha, x, y = int(h * 0.13), 0.9, int(w * 0.02), int(h * 0.03)
    elif h > w:                     # short: top-left, clear of the header and of YouTube's buttons
        mw, alpha, x, y = int(w * 0.10), 0.65, int(w * 0.035), int(h * 0.03)
    else:                           # long video: bottom-left, small and soft
        mw, alpha, x = int(h * 0.10), 0.6, int(w * 0.016)
        y = h - int(mw * 470 / 420) - int(h * 0.03)
    f = f"[1:v]scale={mw}:-1,format=rgba,colorchannelmixer=aa={alpha}[m];[0:v][m]overlay={x}:{y}"
    tmp = dst.with_name(dst.stem + ".wm" + dst.suffix)
    if image:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(MARK), "-filter_complex", f, "-q:v", "2", str(tmp)]
    else:
        cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-i", str(MARK), "-filter_complex", f + "[v]", "-map", "[v]",
               "-map", "0:a", "-c:a", "copy", "-c:v", "libx264", "-preset", "fast", "-crf", "20", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(tmp)]
    subprocess.run(cmd, check=True)
    os.replace(tmp, dst)
    print(f"✅ العلامة اتحطت: {dst}")


if __name__ == "__main__":
    main()
