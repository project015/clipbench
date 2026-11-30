"""ถอดเสียงไทยพร้อมเวลารายคำ (faster-whisper) เฉพาะช่วงที่ต้องการ หรือทั้งไฟล์
ใช้: python transcribe.py AUDIO OUT.json [--start 38:30] [--end 50:30] [--model large-v3]
ผล: {"words":[{"w":"คำ","s":2311.42,"e":2311.80,"p":0.93}], "segments":[{"s":..,"e":..,"text":..}]}
เวลาทั้งหมดเป็นเวลาจริงในต้นฉบับ (บวก offset ของช่วงให้แล้ว)
"""
import argparse, json, subprocess, tempfile, os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
from tc import parse_tc

ap = argparse.ArgumentParser()
ap.add_argument("audio"); ap.add_argument("out")
ap.add_argument("--start", default="0"); ap.add_argument("--end", default=None)
ap.add_argument("--model", default="large-v3")
ap.add_argument("--threads", type=int, default=os.cpu_count() or 8)
a = ap.parse_args()
s0 = parse_tc(a.start); e0 = parse_tc(a.end) if a.end else None

tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(s0)] + (["-to", str(e0)] if e0 else []) + ["-i", a.audio, "-ac", "1", "-ar", "16000", tmp]
# -ss ก่อน -i แต่ -to ต้องนับจากต้นไฟล์ → ใช้ -t แทน
if e0: cmd = ["ffmpeg", "-v", "error", "-y", "-ss", str(s0), "-t", str(e0 - s0), "-i", a.audio, "-ac", "1", "-ar", "16000", tmp]
subprocess.run(cmd, check=True)

from faster_whisper import WhisperModel
m = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=a.threads)
t = time.time()
segs, info = m.transcribe(tmp, language="th", word_timestamps=True, vad_filter=False,
                          beam_size=5, condition_on_previous_text=False)
words, segments = [], []
for sg in segs:
    segments.append({"s": round(sg.start + s0, 2), "e": round(sg.end + s0, 2), "text": sg.text.strip()})
    for w in sg.words or []:
        words.append({"w": w.word, "s": round(w.start + s0, 2), "e": round(w.end + s0, 2), "p": round(w.probability, 2)})
    print(f"{segments[-1]['s']:.1f} {segments[-1]['text']}", flush=True)
os.unlink(tmp)
json.dump({"audio": a.audio, "start": s0, "end": e0, "model": a.model, "words": words, "segments": segments},
          open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"done {len(words)} words in {time.time()-t:.0f}s", file=sys.stderr)
