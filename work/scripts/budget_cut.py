"""1D (แบบไม่กินโทเคน): ตัดคลิปท้ายตารางตามอันดับใน meta.json ให้เหลือตามงบเฉลี่ยของ Ponraphat
งบ = (คลิปจริง ÷ ชั่วโมงที่ อ.ชารีฟพูด) มัธยฐานของบรรยายอื่น (leave-one-out) × ชั่วโมงที่ อ.ชารีฟพูด (จาก meta.json ของร่าง)"""
import json, sys, statistics as st
import wlib
from eval_refine import report
runs = sys.argv[1:]
rows = []
for run in runs:
    for lid, j in wlib.run_jobs(run):
        m = json.loads((j / "meta.json").read_text(encoding="utf-8"))
        rows.append((lid, j, m))
rate = {}
for lid, j, m in rows:
    rate.setdefault(lid, []).append(len(wlib.gt(lid)) / (m["sharif_minutes"] / 60))
res = {}
for lid, j, m in rows:
    r = st.median(st.mean(v) for l, v in rate.items() if l != lid)
    k = max(3, round(r * m["sharif_minutes"] / 60))
    p = wlib.pred_of(j)
    key = lambda c: -(c.get("clarity", 0) + c.get("completeness", 0) + c.get("score", 0)) if "rank" not in c else c["rank"]
    order = [c["n"] for c in sorted(m["clips"], key=key)]
    keep = sorted(n - 1 for n in order[:k] if n - 1 < len(p))
    q = [p[i] for i in keep] if len(p) > k else p
    res.setdefault(lid, []).append((wlib.score(lid, p), wlib.score(lid, q)))
report(f"ตัดตามงบ ({' '.join(runs)})", res)
