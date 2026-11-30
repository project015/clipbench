"""หาเสียงต้นฉบับเอง: YouTube ก่อน → ถ้าโดน 403/โหลดไม่ได้ ไปพอดแคสต์ RSS ของอัซซาบิกูน
ใช้: python fetch.py VIDEO_ID_OR_URL WORKDIR [--rss URL] [--title "คำค้นชื่อตอน"]
ได้: WORKDIR/audio.m4a (หรือ .mp3) · audio.th.vtt (ถ้ามี) · source.json (แหล่ง + ความยาว)

🔴 ถ้าได้เสียงจากพอดแคสต์ เวลาจะไม่ตรงกับ YouTube (เคยต่างกัน ~25 วิ แต่ไม่คงที่)
   ห้ามเลื่อนทุก timestamp เท่ากัน — ใช้ align.py จับคำจริงทีละท่อน
"""
import argparse, json, os, re, subprocess, sys, urllib.request, xml.etree.ElementTree as ET, difflib
sys.path.insert(0, os.path.dirname(__file__))
import tc  # noqa: F401

RSS_DEFAULT = "https://anchor.fm/s/b84f46c/podcast/rss"


def vid(x):
    m = re.search(r"(?:v=|youtu\.be/|shorts/)([A-Za-z0-9_-]{11})", x)
    return m[1] if m else x


def duration(p):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def youtube(v, d):
    r = subprocess.run(["yt-dlp", "--encoding", "utf-8", "-f", "bestaudio", "-x", "--audio-format", "m4a",
                        "-o", os.path.join(d, "audio.%(ext)s"), "--write-auto-sub", "--sub-lang", "th",
                        "--sub-format", "vtt", "--print-to-file", "%(title)s", os.path.join(d, "title.txt"),
                        f"https://www.youtube.com/watch?v={v}"], capture_output=True, text=True, encoding="utf-8")
    p = os.path.join(d, "audio.m4a")
    return p if r.returncode == 0 and os.path.exists(p) else None, r.stderr[-500:]


def podcast(rss, title, d):
    xml = urllib.request.urlopen(urllib.request.Request(rss, headers={"User-Agent": "Mozilla/5.0"}), timeout=60).read()
    items = ET.fromstring(xml).iter("item")
    best, score = None, 0
    for it in items:
        t = it.findtext("title") or ""
        s = difflib.SequenceMatcher(None, title, t).ratio() + (0.5 if title in t else 0)
        if s > score and it.find("enclosure") is not None:
            best, score = it, s
    if best is None:
        return None, "ไม่เจอตอนใน RSS"
    url = best.find("enclosure").get("url")
    ext = ".mp3" if ".mp3" in url else ".m4a"
    p = os.path.join(d, "audio_podcast" + ext)
    urllib.request.urlretrieve(url, p)
    return p, best.findtext("title")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("workdir")
    ap.add_argument("--rss", default=RSS_DEFAULT); ap.add_argument("--title")
    a = ap.parse_args()
    os.makedirs(a.workdir, exist_ok=True)
    v = vid(a.video)
    p, info = youtube(v, a.workdir)
    src = {"video_id": v, "source": "youtube"}
    if not p:
        print(f"YouTube ไม่ได้ ({info.strip()[-120:]}) → ลองพอดแคสต์", file=sys.stderr)
        if not a.title:
            sys.exit("ต้องใส่ --title ชื่อตอนเพื่อค้นใน RSS")
        p, ep = podcast(a.rss, a.title, a.workdir)
        if not p:
            sys.exit(ep)
        src.update({"source": "podcast", "episode": ep, "rss": a.rss})
    src.update({"audio": p, "duration": round(duration(p), 2)})
    t = os.path.join(a.workdir, "title.txt")
    if os.path.exists(t):
        src["title"] = open(t, encoding="utf-8").read().strip()
    json.dump(src, open(os.path.join(a.workdir, "source.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(src, ensure_ascii=False))
