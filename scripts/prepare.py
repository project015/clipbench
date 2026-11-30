#!/usr/bin/env python3
"""ขั้น 1: โหลดเสียง (คุณภาพต่ำพอสำหรับวัดเสียง) + คำบรรยาย YouTube + เวลารายคำ ทีละบรรยาย ทำต่อจากที่ค้างได้
Usage: python prepare.py [--split train] [--only L01,L02]
ผล: clipbench/lectures/<Lxx>/{audio.*, audio.th.vtt, words_yt.json, transcript.txt}  ·  clipbench/prepare_status.json
"""
import argparse, json, subprocess, sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass

ROOT = Path(__file__).resolve().parent.parent
SK = ROOT / "skill" / "scripts"
ST = ROOT / "prepare_status.json"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--split", default="train"); ap.add_argument("--only")
    a = ap.parse_args()
    data = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
    split = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))
    ids = a.only.split(",") if a.only else split[a.split]
    status = json.loads(ST.read_text(encoding="utf-8")) if ST.exists() else {}
    for lec in data["lectures"]:
        if lec["id"] not in ids:
            continue
        d = ROOT / "lectures" / lec["id"]; d.mkdir(parents=True, exist_ok=True)
        have = [p for p in d.glob("audio.*") if p.suffix not in (".vtt", ".json", ".txt", ".part")]
        if (d / "words_yt.json").exists() and have:
            status.setdefault(lec["id"], {"ok": True, "audio": have[0].name}); continue
        if not lec["video_id"]:
            status[lec["id"]] = {"ok": False, "why": "เมลไม่มีลิงก์ YouTube"}; print(lec["id"], "ข้าม: ไม่มีลิงก์"); continue
        r = subprocess.run(["yt-dlp", "--encoding", "utf-8", "-f", "worstaudio[acodec!=none]/bestaudio", "-o", str(d / "audio.%(ext)s"),
                            "--write-auto-sub", "--sub-lang", "th", "--sub-format", "vtt", "--no-playlist",
                            lec["youtube_url"]], capture_output=True, text=True, encoding="utf-8", errors="replace")
        vtt = d / "audio.th.vtt"
        aud = [p for p in d.glob("audio.*") if p.suffix not in (".vtt", ".json", ".txt")]
        if not aud:
            status[lec["id"]] = {"ok": False, "why": "โหลดเสียงไม่ได้: " + r.stderr.strip()[-200:]}
            print(lec["id"], "❌ เสียง"); continue
        if not vtt.exists():
            status[lec["id"]] = {"ok": False, "audio": aud[0].name, "why": "ไม่มีคำบรรยาย YouTube ภาษาไทย"}
            print(lec["id"], "❌ ไม่มีคำบรรยาย"); continue
        subprocess.run([sys.executable, str(SK / "vtt_words.py"), str(vtt), str(d / "words_yt.json"), "--txt", str(d / "transcript.txt")],
                       check=True, capture_output=True)
        dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(aud[0])],
                             capture_output=True, text=True).stdout.strip()
        status[lec["id"]] = {"ok": True, "audio": aud[0].name, "duration": float(dur or 0)}
        print(lec["id"], "✅", aud[0].name, dur)
        ST.write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")
    ST.write_text(json.dumps(status, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
