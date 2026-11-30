"""แปลงคำบรรยายอัตโนมัติ YouTube (.vtt ที่มี <00:00:01.234><c>คำ</c>) → เวลารายคำทั้งเรื่อง
ใช้: python vtt_words.py audio.th.vtt words_yt.json [--txt transcript.txt]
--txt เขียนบทถอดอ่านง่าย 1 บรรทัดต่อ ~10 วิ ขึ้นต้นด้วยเวลาแบบใบตัด (3.27) ไว้ทำสารบัญประเด็น
"""
import re, json, argparse, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tc import fmt_dot

def ts(x):
    h, m, s = x.split(":"); return int(h) * 3600 + int(m) * 60 + float(s)

ap = argparse.ArgumentParser(); ap.add_argument("vtt"); ap.add_argument("out"); ap.add_argument("--txt")
a = ap.parse_args()
words = []
cue_start = None
for line in open(a.vtt, encoding="utf-8"):
    line = line.rstrip("\n")
    m = re.match(r"(\d\d:\d\d:\d\d\.\d+) --> (\d\d:\d\d:\d\d\.\d+)", line)
    if m: cue_start, cue_end = ts(m[1]), ts(m[2]); continue
    if "<c>" not in line: continue
    # คำแรกไม่มีแท็กเวลา = เวลาต้น cue
    parts = re.split(r"<(\d\d:\d\d:\d\d\.\d+)>", line)
    t = cue_start
    toks = [(t, parts[0])]
    for i in range(1, len(parts), 2):
        toks.append((ts(parts[i]), parts[i + 1]))
    for i, (t0, raw) in enumerate(toks):
        w = re.sub(r"</?c>", "", raw).strip()
        if not w: continue
        t1 = toks[i + 1][0] if i + 1 < len(toks) else cue_end
        words.append({"w": w, "s": round(t0, 3), "e": round(t1, 3)})
words.sort(key=lambda x: x["s"])
json.dump({"source": a.vtt, "words": words}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
if a.txt:
    with open(a.txt, "w", encoding="utf-8") as f:
        buf, t0 = [], None
        for w in words:
            if t0 is None: t0 = w["s"]
            buf.append(w["w"])
            if w["s"] - t0 >= 10:
                f.write(f"[{fmt_dot(t0)}] {''.join(buf)}\n"); buf, t0 = [], None
        if buf: f.write(f"[{fmt_dot(t0)}] {''.join(buf)}\n")
print(f"{len(words)} words", file=sys.stderr)
