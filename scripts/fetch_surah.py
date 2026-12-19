"""Download everything a surah needs, for one reciter: Quran.com text (for the cross-check with Tanzil), verse
timings with word segments, the recitation mp3, the Muyassar tafsir (for word meanings), mushaf page/juz.

Usage: python3 scripts/fetch_surah.py SURAH RECITER_ID
Reciters (Quran.com chapter_recitations, murattal): 2 Abdul Basit, 3 Sudais, 4 Shatri, 5 Rifai, 6 Husary,
7 Alafasy, 9 Minshawi, 10 Shuraym, 97 Dussary, 161 Tunaiji. Files already present are kept."""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw"
API = "https://api.quran.com/api/v4"
NAMES = {2: "abdulbasit", 3: "sudais", 4: "shatri", 5: "rifai", 6: "husary", 7: "afasy", 9: "minshawi",
         10: "shuraym", 11: "tablawi", 8: "minshawi_mujawwad", 97: "dussary", 161: "tunaiji"}


def get(url):
    return json.loads(subprocess.check_output(["curl", "-sS", "--max-time", "60", "--retry", "3", url]))


def paged(url, key):
    out, page = [], 1
    while True:
        d = get(f"{url}{'&' if '?' in url else '?'}page={page}&per_page=50")
        out += d[key]
        nxt = (d.get("pagination") or {}).get("next_page")
        if not nxt:
            return out
        page = nxt


def main():
    s, rec = int(sys.argv[1]), int(sys.argv[2])
    f = RAW / f"text_{s}.json"
    if not f.exists():
        f.write_text(json.dumps({"verses": get(f"{API}/quran/verses/uthmani?chapter_number={s}")["verses"]},
                                ensure_ascii=False), encoding="utf-8")
    f = RAW / f"meta_{s}.json"
    if not f.exists():
        f.write_text(json.dumps({"verses": paged(f"{API}/verses/by_chapter/{s}?words=false", "verses")},
                                ensure_ascii=False), encoding="utf-8")
    f = RAW / f"muyassar_{s}.json"
    if not f.exists() or len(json.loads(f.read_text())["tafsirs"]) < len(json.loads((RAW / f"text_{s}.json").read_text())["verses"]):
        f.write_text(json.dumps({"tafsirs": paged(f"{API}/tafsirs/16/by_chapter/{s}", "tafsirs")}, ensure_ascii=False),
                     encoding="utf-8")
    f = RAW / f"rec_{rec}_{s}.json"
    if not f.exists():
        f.write_text(json.dumps(get(f"{API}/chapter_recitations/{rec}/{s}?segments=true"), ensure_ascii=False), encoding="utf-8")
    rj = json.loads(f.read_text())
    mp3 = RAW / f"{NAMES.get(rec, rec)}_{s}.mp3"
    if not mp3.exists():
        subprocess.run(["curl", "-sS", "--max-time", "600", "--retry", "3", "-o", str(mp3), rj["audio_file"]["audio_url"]], check=True)
    n = len(json.loads((RAW / f"text_{s}.json").read_text())["verses"])
    print(f"✅ سورة {s}: {n} آية، توقيتات {len(rj['audio_file']['timestamps'])}، الصوت {mp3.name}")


if __name__ == "__main__":
    main()
