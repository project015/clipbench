#!/usr/bin/env python3
"""ขั้น 2: จับเวลาจริงทุกท่อน (ทีละบรรยาย · ทำต่อจากที่ค้างได้)
Usage: python align_all.py [--only L01,L02] [--redo]
ต่อท่อน: start/end จริง · ช่องเงียบก่อน/หลัง · ตัดตรงช่วงหยุดหรือกลางคำพูด · ความเร็วพูด · ระดับเสียงที่จุดตัด
หาคำกำกับไม่เจอในคำบรรยาย YouTube (±5 วิ) → ลอง whisper small เฉพาะหน้าต่าง ±10 วิ → ยังไม่เจอ = ติดธง ไม่เดา
"""
import argparse, json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skill" / "scripts"))
import tc  # noqa: F401  (stdout utf-8)
import align as al
import audio as au

SPAN = 5.0
_asr = None


def asr_words(audio, t):
    """whisper small เฉพาะ ±10 วิ — โหลดโมเดลครั้งเดียว ใช้เฉพาะตอนหาไม่เจอ"""
    global _asr
    if _asr is None:
        from faster_whisper import WhisperModel
        _asr = WhisperModel("small", device="cpu", compute_type="int8", cpu_threads=8)
    t0, x = au.load(audio, max(0, t - 10), 20)
    segs, _ = _asr.transcribe(x, language="th", word_timestamps=True, condition_on_previous_text=False)
    return [{"w": w.word.strip(), "s": round(w.start + t0, 2), "e": round(w.end + t0, 2)} for s in segs for w in (s.words or [])]


class Merged(al.Words):
    def __init__(self, words):
        self.w = sorted(words, key=lambda x: x["s"])
        for x in self.w:
            x["e"] = min(x["e"], x["s"] + 0.6)


def rate(W, t0, t1):
    n = sum(1 for x in W.w if t0 <= x["s"] < t1)
    return round(n / max(0.1, t1 - t0), 2)


def level(audio, t, after=True):
    """ระดับเสียงเฉลี่ย 0.3 วิแรกหลังจุดตัดหัว / 0.3 วิสุดท้ายก่อนจุดตัดท้าย เทียบยอดของหน้าต่าง 8 วิรอบนั้น (dB)"""
    E = au.Env(audio, t - 4, 8)
    i = E.i(t)
    seg = E.db[i:i + 30] if after else E.db[max(0, i - 30):i]
    return round(float(np.mean(seg) - E.peak), 1) if len(seg) else None


def do_lecture(lec, d, redo=False):
    out = d / "aligned.json"
    if out.exists() and not redo:
        return json.loads(out.read_text(encoding="utf-8"))
    audio = str(next(p for p in d.glob("audio.*") if p.suffix not in (".vtt", ".json", ".txt", ".part")))
    W = al.Words(str(d / "words_yt.json"))
    res = {"id": lec["id"], "audio": audio, "clips": []}
    for c in lec["clips"]:
        cc = {"clip_no": c["clip_no"], "segments": []}
        for s in c["segments"]:
            g = {"s": s["start"], "e": s["end"], "w1": s["first_word"], "w2": s["last_word"]}
            src = "youtube"
            if W.find(g["w1"], g["s"], "start", SPAN) is None or W.find(g["w2"], g["e"], "end", SPAN) is None:
                extra = []
                if W.find(g["w1"], g["s"], "start", SPAN) is None: extra += asr_words(audio, g["s"])
                if W.find(g["w2"], g["e"], "end", SPAN) is None: extra += asr_words(audio, g["e"])
                Wm = Merged([dict(x) for x in W.w if abs(x["s"] - g["s"]) < 15 or abs(x["s"] - g["e"]) < 15] + extra)
                ok_s, ok_e = Wm.find(g["w1"], g["s"], "start", SPAN), Wm.find(g["w2"], g["e"], "end", SPAN)
                if ok_s or ok_e:
                    src = "youtube+whisper"
                    al.align_seg(audio, Wm, g, span=SPAN)
                else:
                    al.align_seg(audio, W, g, span=SPAN)
            else:
                al.align_seg(audio, W, g, span=SPAN)
            found_s, found_e = g.get("match_s") is not None, g.get("match_e") is not None
            r = {**s, "real_start": g["word_s"] if found_s else None, "real_end": g["word_e"] if found_e else None,
                 "cut_start": g["cut_s"], "cut_end": g["cut_e"], "found_start": found_s, "found_end": found_e,
                 "match_start": g.get("match_s"), "match_end": g.get("match_e"), "source": src,
                 "pause_before": g["pause_before"], "pause_after": g["pause_after"],
                 "start_in_pause": g["onset"] is not None, "end_in_pause": g["offset"] is not None,
                 "rate_before_start": rate(W, s["start"] - 5, s["start"]), "rate_after_end": rate(W, s["end"], s["end"] + 5),
                 "level_head_db": level(audio, g["cut_s"], True), "level_tail_db": level(audio, g["cut_e"], False),
                 "said": g["said"], "before": g["before"], "after": g["after"], "flags": g["flags"]}
            cc["segments"].append(r)
        res["clips"].append(cc)
    out.write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    return res


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only"); ap.add_argument("--redo", action="store_true")
    a = ap.parse_args()
    data = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
    train = set(json.loads((ROOT / "split.json").read_text(encoding="utf-8"))["train"])
    status = json.loads((ROOT / "prepare_status.json").read_text(encoding="utf-8"))
    ids = a.only.split(",") if a.only else sorted(train)
    tot = fs = fe = 0
    for lec in data["lectures"]:
        if lec["id"] not in ids or lec["id"] not in train:   # 🔴 test ไม่ผ่านที่นี่
            continue
        if not status.get(lec["id"], {}).get("ok"):
            print(lec["id"], "ข้าม:", status.get(lec["id"], {}).get("why", "ยังไม่ได้เตรียม")); continue
        r = do_lecture(lec, ROOT / "lectures" / lec["id"], a.redo)
        segs = [s for c in r["clips"] for s in c["segments"]]
        n1, n2 = sum(s["found_start"] for s in segs), sum(s["found_end"] for s in segs)
        tot += len(segs); fs += n1; fe += n2
        print(f"{lec['id']} ท่อน {len(segs)} · เจอคำหัว {n1} ({100*n1/len(segs):.0f}%) · เจอคำท้าย {n2} ({100*n2/len(segs):.0f}%)", flush=True)
    if tot:
        print(f"รวม {tot} ท่อน · คำหัว {100*fs/tot:.1f}% · คำท้าย {100*fe/tot:.1f}% · ทั้งคู่ ≥ {100*min(fs,fe)/tot:.1f}%")


if __name__ == "__main__":
    main()
