"""ใช้เสียงพอดแคสต์แทน YouTube: จับคู่เวลาจากคำพูดจริงที่ ต้น/กลาง/ท้าย ของทุกท่อน
🔴 ห้ามเลื่อนทุก timestamp เท่ากัน — พอดแคสต์อาจตัดต่อต่างจาก YouTube (ตัดตัวอย่างหน้า/ช่วงเงียบ) ค่าต่างจึงไม่คงที่

ใช้: python map_podcast.py PODCAST_AUDIO WORDS_YT.json CUTSHEET.txt OUTDIR [--model small]
ต้องมีบทถอด YouTube (words_yt.json) — ถ้า YouTube โหลดเสียงไม่ได้ ให้โหลดแค่คำบรรยาย (yt-dlp --skip-download --write-auto-sub)
ได้ใน OUTDIR:
  anchors.json / anchors.md        ค่าต่างเวลา (พอดแคสต์ − YouTube) ทุกจุด + คะแนนความตรงของคำ
  words_podcast.json               บทถอด YouTube ที่เลื่อนเวลาแบบเป็นช่วงๆ ตามจุดยึด
  cutsheet_podcast.txt             ใบตัดที่แปลงเป็นเวลาพอดแคสต์ (ใช้ทำคลิปร่างเท่านั้น — ใบที่ส่งทีมใช้เวลา YouTube เสมอ)
แล้วรันต่อ: align.py PODCAST_AUDIO OUTDIR/words_podcast.json OUTDIR/cutsheet_podcast.txt aligned.json → render.py
"""
import argparse, bisect, difflib, json, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
from tc import fmt_dot
import cutsheet
import audio as au


def norm(s):
    return re.sub(r"[\s\-–—,.!?\"'“”>&;]+", "", s).replace("ๆ", "")


class ASR:
    def __init__(self, model, threads):
        from faster_whisper import WhisperModel
        self.m = WhisperModel(model, device="cpu", compute_type="int8", cpu_threads=threads)

    def words(self, audio, t0, t1):
        t0, x = au.load(audio, t0, t1 - t0)
        segs, _ = self.m.transcribe(x, language="th", word_timestamps=True, condition_on_previous_text=False)
        return [(w.word, w.start + t0) for s in segs for w in (s.words or [])]


def locate(phrase, words):
    """หา phrase (สตริงจาก YouTube) ใน words ของ whisper → (เวลาเริ่มของคำแรกที่ตรง, คะแนน 0–1)"""
    s, owner = "", []
    for w, t in words:
        n = norm(w); s += n; owner += [t] * len(n)
    c = norm(phrase)
    if not s or not c:
        return None, 0.0
    best, bp = 0.0, 0
    L = len(c)
    for p in range(0, max(1, len(s) - L + 1), 2):
        r = difflib.SequenceMatcher(None, c, s[p:p + L]).ratio()
        if r > best:
            best, bp = r, p
    return owner[bp], best


def phrase_at(W, t, dur=4.0):
    ws = [w for w in W if t <= w["s"] < t + dur]
    return (ws[0]["s"] if ws else t), "".join(w["w"] for w in ws)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("audio"); ap.add_argument("words"); ap.add_argument("sheet"); ap.add_argument("outdir")
    ap.add_argument("--model", default="small"); ap.add_argument("--threads", type=int, default=os.cpu_count() or 8)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    W = json.load(open(a.words, encoding="utf-8"))["words"]
    clips = cutsheet.parse(open(a.sheet, encoding="utf-8").read())
    asr = ASR(a.model, a.threads)
    anchors, off = [], None
    pts = sorted({round(t, 2) for c in clips for g in c["segs"] for t in (g["s"], (g["s"] + g["e"]) / 2, max(g["s"], g["e"] - 3))})
    for t in pts:
        ty, ph = phrase_at(W, t)
        if len(norm(ph)) < 6:
            continue
        for win in ([8, 45, 120] if off is not None else [120]):
            g = (off or 0.0)
            p, sc = locate(ph, asr.words(a.audio, max(0, ty + g - win), ty + g + win + 4))
            if p is not None and sc >= 0.6:
                break
        if p is None or sc < 0.6:
            anchors.append({"yt": ty, "podcast": None, "offset": None, "score": round(sc, 2), "phrase": ph})
            print(f"{fmt_dot(ty)}  ❌ จับไม่ได้ ({sc:.2f})  {ph[:30]}")
            continue
        off = p - ty
        anchors.append({"yt": round(ty, 2), "podcast": round(p, 2), "offset": round(off, 2), "score": round(sc, 2), "phrase": ph})
        print(f"{fmt_dot(ty)}  ต่าง {off:+.2f} วิ  ({sc:.2f})  {ph[:30]}", flush=True)
    good = [x for x in anchors if x["offset"] is not None]
    if not good:
        sys.exit("จับคู่ไม่ได้สักจุด")
    ys = [x["yt"] for x in good]; os_ = [x["offset"] for x in good]

    def off_at(t):
        i = bisect.bisect_left(ys, t)
        if i <= 0: return os_[0]
        if i >= len(ys): return os_[-1]
        y0, y1, o0, o1 = ys[i - 1], ys[i], os_[i - 1], os_[i]
        # ค่าต่างกระโดดระหว่างจุดยึด = พอดแคสต์ตัดอะไรออก/เพิ่มอะไร → ไม่เกลี่ย ใช้ค่าของจุดที่ใกล้กว่า
        return o0 if abs(o1 - o0) > 0.5 and t - y0 < y1 - t else (o1 if abs(o1 - o0) > 0.5 else o0 + (o1 - o0) * (t - y0) / (y1 - y0))

    Wp = [{**w, "s": round(w["s"] + off_at(w["s"]), 3), "e": round(w["e"] + off_at(w["s"]), 3)} for w in W]
    json.dump({"source": a.words, "mapped_to": a.audio, "words": Wp}, open(os.path.join(a.outdir, "words_podcast.json"), "w", encoding="utf-8"), ensure_ascii=False)
    lines, rep = [], ["| YouTube | พอดแคสต์ | ต่าง (วิ) | ความตรงของคำ | คำที่ใช้ยึด |", "|---|---|---|---|---|"]
    for x in anchors:
        rep.append(f"| {fmt_dot(x['yt'])} | {fmt_dot(x['podcast']) if x['podcast'] else '—'} | {x['offset'] if x['offset'] is not None else '❌'} | {x['score']} | {x['phrase'][:40]} |")
    for c in clips:
        lines.append(cutsheet.format_clip(c["name"], [{**g, "s": g["s"] + off_at(g["s"]), "e": g["e"] + off_at(g["e"])} for g in c["segs"]]))
        for g in c["segs"]:
            d = off_at(g["e"]) - off_at(g["s"])
            if abs(d) > 0.3:
                rep.append(f"\n⚠️ ท่อน {fmt_dot(g['s'])}–{fmt_dot(g['e'])}: ค่าต่างหัว/ท้ายไม่เท่ากัน ({d:+.2f} วิ) = พอดแคสต์ถูกตัดต่อในท่อนนี้ ต้องฟัง")
    open(os.path.join(a.outdir, "cutsheet_podcast.txt"), "w", encoding="utf-8").write("\n\n".join(lines) + "\n")
    json.dump(anchors, open(os.path.join(a.outdir, "anchors.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    open(os.path.join(a.outdir, "anchors.md"), "w", encoding="utf-8").write("\n".join(rep) + "\n")
    print("\n".join(rep))
