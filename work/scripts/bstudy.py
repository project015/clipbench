"""1B: Ponraphat วางจุดตัดอย่างไร — อ่าน lectures/*/aligned.json (train ทั้งหมดที่มี ไม่แตะ test) + words_yt.json
เขียน work/bstudy.json (ข้อมูลรายจุดตัด) ให้ refiner ใช้ทำสถิติแบบ leave-one-out"""
import json, bisect, sys
from collections import Counter
from pathlib import Path
import wlib
LECS = [l for l in wlib.SPLIT["train"] if (wlib.ROOT / "lectures" / l / "aligned.json").exists()]

def widx(W, t):
    """index ของคำที่เริ่มใกล้ t ที่สุด"""
    st = [w["s"] for w in W]
    i = bisect.bisect_left(st, t)
    c = [j for j in (i - 1, i, i + 1) if 0 <= j < len(W)]
    return min(c, key=lambda j: abs(W[j]["s"] - t))

def gaps_around(W, i, k):
    return [round(W[j + 1]["s"] - W[j]["e"], 3) for j in range(max(0, i - k), min(len(W) - 1, i + k))]

rows = []
for lid in LECS:
    W = wlib.words(lid)
    allgaps = sorted(W[j + 1]["s"] - W[j]["e"] for j in range(len(W) - 1))
    def pct(g):
        return bisect.bisect_left(allgaps, g) / len(allgaps)
    for c in wlib.gt_aligned(lid):
        segs = c["segments"]
        for k, s in enumerate(segs):
            if not (s.get("found_start") and s.get("found_end")):
                continue
            i = widx(W, s["real_start"]); 
            # คำสุดท้าย: คำที่จบใกล้ real_end
            ends = [w["e"] for w in W]
            j = min(range(max(0, i), min(len(W), i + 2000)), key=lambda q: abs(W[q]["e"] - s["real_end"]))
            gap_b = W[i]["s"] - W[i - 1]["e"] if i > 0 else 9
            gap_a = W[j + 1]["s"] - W[j]["e"] if j + 1 < len(W) else 9
            # ช่องหยุดที่ใหญ่สุดในหน้าต่าง ±N คำ: จุดตัดอยู่ตรงช่องใหญ่สุดไหม
            def rank_in(win_lo, win_hi, gidx):
                gs = [(W[q + 1]["s"] - W[q]["e"], q) for q in range(max(0, win_lo), min(len(W) - 1, win_hi))]
                gs.sort(reverse=True)
                return next((r for r, (_, q) in enumerate(gs) if q == gidx), None)
            # หน้าต่างเวลา ±5 วิ
            lo = widx(W, W[i]["s"] - 5); hi = widx(W, W[i]["s"] + 5)
            rs = rank_in(lo, hi, i - 1)
            lo2 = widx(W, W[j]["e"] - 5); hi2 = widx(W, W[j]["e"] + 5)
            re_ = rank_in(lo2, hi2, j)
            nxt = segs[k + 1] if k + 1 < len(segs) else None
            rows.append({
                "lid": lid, "clip": c["clip_no"], "k": k, "n": len(segs),
                "s": s["real_start"], "e": s["real_end"], "label_s": s["start"], "label_e": s["end"],
                "dur": s["real_end"] - s["real_start"],
                "w_first": [W[q]["w"] for q in range(i, min(len(W), i + 3))],
                "w_prev": [W[q]["w"] for q in range(max(0, i - 4), i)],
                "w_last": [W[q]["w"] for q in range(max(0, j - 2), j + 1)],
                "w_next": [W[q]["w"] for q in range(j + 1, min(len(W), j + 5))],
                "gap_before": round(gap_b, 3), "gap_after": round(gap_a, 3),
                "gap_before_pct": round(pct(gap_b), 3), "gap_after_pct": round(pct(gap_a), 3),
                "rank_gap_start_5s": rs, "rank_gap_end_5s": re_,
                "next_gap_s": None if not nxt else round(nxt["real_start"] - s["real_end"], 2) if nxt.get("found_start") else None,
            })
out = wlib.ROOT / "work" / "bstudy.json"
out.write_text(json.dumps(rows, ensure_ascii=False, indent=0), encoding="utf-8")
print(len(rows), "จุด จาก", LECS)
