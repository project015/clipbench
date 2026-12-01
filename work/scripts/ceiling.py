"""เพดานของตัวเกลาจุดตัด: จุดตัดของเฉลยแต่ละจุด ห่างจากจุดตัดที่เสนอที่ใกล้สุดเท่าไร (เฉพาะคลิปที่จับคู่ได้ tIoU≥0.3 ด้วย)"""
import sys, wlib
from collections import Counter
B = [(2, "≤2"), (5, "2–5"), (10, "5–10"), (20, "10–20"), (1e9, ">20")]
def bucket(x):
    return next(n for t, n in B if x <= t)
tot, totm = Counter(), Counter()
for run in sys.argv[1:]:
    for lid, j in wlib.run_jobs(run):
        g = wlib.gt(lid); p = wlib.pred_of(j)
        pb = [t for c in p for s in c for t in s]
        for t in (t for c in g for s in c for t in s):
            tot[bucket(min(abs(t - u) for u in pb))] += 1
        for gi, pi, s in wlib.sc.greedy_match(g, p):
            if s < 0.3: continue
            qb = [t for s_ in p[pi] for t in s_]
            for t in (t for s_ in g[gi] for t in s_):
                totm[bucket(min(abs(t - u) for u in qb))] += 1
for name, c in (("ทุกจุดตัดของเฉลย (เทียบทุกจุดที่เสนอ)", tot), ("เฉพาะคลิปที่จับคู่ได้ (เทียบจุดในคลิปคู่)", totm)):
    n = sum(c.values())
    print(name, "n =", n)
    for _, b in B:
        print(f"  {b:>6} วิ: {c[b]:4d}  {100 * c[b] / n:5.1f}%")
