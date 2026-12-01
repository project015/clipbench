"""ฟังซ้ำด้วยเครื่อง: ถอดเสียงไฟล์รอยต่อที่ทำเสร็จแล้ว เทียบกับคำที่ควรได้ยิน
ใช้: python verify_joints.py OUTDIR "คลิป 4" [--model small]

ตรวจได้: คำท้ายท่อนก่อน / คำแรกท่อนถัดไป ยังได้ยินครบไหม (ถ้าเครื่องถอดไม่ออก = น่าจะโดนเฉือน)
ตรวจไม่ได้: อารมณ์ แรงส่ง จังหวะว่า "ฟังแล้วเนียน" — อันนั้นต้องให้คนฟัง
"""
import argparse, json, os, sys, re, difflib
sys.path.insert(0, os.path.dirname(__file__))
import tc  # noqa: F401  (ตั้ง stdout เป็น utf-8)


def norm(s): return re.sub(r"\s+", "", s)


def hit(cue, text):
    c, t = norm(cue), norm(text)
    if not c: return 1.0
    if c in t: return 1.0
    L = len(c)
    return max((difflib.SequenceMatcher(None, c, t[p:p + L]).ratio() for p in range(max(1, len(t) - L + 1))), default=0)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("outdir"); ap.add_argument("clip"); ap.add_argument("--model", default="small")
    ap.add_argument("--threads", type=int, default=6)
    a = ap.parse_args()
    from faster_whisper import WhisperModel
    m = WhisperModel(a.model, device="cpu", compute_type="int8", cpu_threads=a.threads)
    base = os.path.join(a.outdir, a.clip.replace(" ", ""))
    tl = json.load(open(base + "_timeline.json", encoding="utf-8"))
    res = []
    for j in tl["joints"]:
        f = f"{base}_รอยต่อ_{j['n']:02d}.mp3"
        segs, _ = m.transcribe(f, language="th", word_timestamps=True, condition_on_previous_text=False)
        words = [w for s in segs for w in (s.words or [])]
        mid = min(5.0, j["at_s"])  # ไฟล์รอยต่อเริ่มที่ max(0, at-5)
        left = "".join(w.word for w in words if w.end <= mid + 0.3)
        right = "".join(w.word for w in words if w.start >= mid - 0.3)
        w_from = re.sub(r"\s*\(.*$", "", j["from"]); w_to = re.sub(r"\s*\(.*$", "", j["to"])
        hl, hr = hit(w_from, left[-40:]), hit(w_to, right[:40])
        res.append({"n": j["n"], "heard_left": left[-40:], "heard_right": right[:40], "end_word": w_from,
                    "start_word": w_to, "end_ok": round(hl, 2), "start_ok": round(hr, 2)})
        mark = lambda x: "✅" if x >= 0.8 else ("🟡" if x >= 0.5 else "❌")
        print(f"รอยต่อ {j['n']:02d} [{j['at']}]  ท้าย '{w_from}' {mark(hl)} {hl:.2f}  |  หัว '{w_to}' {mark(hr)} {hr:.2f}")
        print(f"   ได้ยิน: …{left[-40:]} ‖ {right[:40]}…")
    json.dump(res, open(base + "_verify.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
