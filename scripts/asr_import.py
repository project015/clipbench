#!/usr/bin/env python3
"""เฟส 4 ข้อ C: แปลงผลถอดเสียง Typhoon (faster-whisper · <stem>_segments.json) เป็นรูปแบบเดียวกับซับ YouTube
Usage: python asr_import.py Lxx path/to/audio_16k_segments.json
ผล: lectures/Lxx/words_ty.json ({"source","words":[{w,s,e}]}) + lectures/Lxx/transcript_ty.txt (บรรทัดละ ~10 วิ แบบ vtt_words.py)
ถอดเสียงด้วย: typhoon-ai/typhoon-whisper-large-v3 (CTranslate2 float16) · word_timestamps · beam 5 · temperature 0 + ถอดซ้ำช่วงที่วนซ้ำ
"""
import json, sys, unicodedata
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skill" / "scripts"))
from tc import fmt_dot

lid, src = sys.argv[1], Path(sys.argv[2])
d = json.loads(src.read_text(encoding="utf-8"))
words = []
for w in d["words"]:
    t = unicodedata.normalize("NFC", w["word"]).strip()
    if t:
        words.append({"w": t, "s": round(float(w["start"]), 3), "e": round(float(w["end"]), 3)})
words.sort(key=lambda x: x["s"])
out = ROOT / "lectures" / lid
json.dump({"source": f"typhoon-whisper-large-v3 ({src.name})", "words": words},
          open(out / "words_ty.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
with open(out / "transcript_ty.txt", "w", encoding="utf-8") as f:
    buf, t0 = [], None
    for w in words:
        if t0 is None: t0 = w["s"]
        buf.append(w["w"])
        if w["s"] - t0 >= 10:
            f.write(f"[{fmt_dot(t0)}] {''.join(buf)}\n"); buf, t0 = [], None
    if buf: f.write(f"[{fmt_dot(t0)}] {''.join(buf)}\n")
print(f"{lid}: {len(words)} คำ · suspect {len(d.get('suspect_segments', []))} ช่วง · ยาว {d.get('duration', 0):.0f} วิ")
