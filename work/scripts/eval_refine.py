"""วัดตัวเกลา: oracle (ใบจริงขยับสุ่ม ±5 วิ) และใช้จริง (ใบจาก runs) · พิมพ์ markdown
  python eval_refine.py oracle [LIDS] [--tau --margin --win]
  python eval_refine.py real RUN... [--tune] [--tag py]
     --tune = เลือก tau/margin แบบ leave-one-lecture-out (เลือกจากบรรยายอื่น แล้ววัดบรรยายที่เหลือ)
"""
import argparse, json, random, statistics as st, itertools
import wlib, refine_py as rp


def bdist(gt, pred):
    gb = [t for c in gt for s in c for t in s]; pb = [t for c in pred for s in c for t in s]
    d = [min(abs(t - u) for u in pb) for t in gb]
    return 100 * sum(x <= 2 for x in d) / len(d), st.mean(min(x, 20) for x in d)


def jitter(gt, rnd, amp=5.0):
    return [[(int(s + rnd.uniform(-amp, amp)), int(e + rnd.uniform(-amp, amp))) for s, e in c] for c in gt]


def oracle(lids, tau, margin, win, seeds=3):
    rows = []
    for lid in lids:
        M = rp.Model(exclude=[lid]).bind(rp.pauses(lid)); W = rp.W_(lid); g = wlib.gt(lid)
        for sd in range(seeds):
            j = jitter(g, random.Random(sd))
            r = rp.refine(j, W, M, win=win, tau=tau, margin=margin)
            b0, m0 = bdist(g, j); b1, m1 = bdist(g, r)
            rows.append((lid, b0, b1, m0, m1, wlib.sc.score(g, j)["overall"], wlib.sc.score(g, r)["overall"]))
    return rows


def real(runs, tau, margin, win, save=False):
    out = {}
    for run in runs:
        for lid, j in wlib.run_jobs(run):
            M = rp.Model(exclude=[lid]).bind(rp.pauses(lid)); W = rp.W_(lid); g = wlib.gt(lid)
            p = wlib.pred_of(j); r = rp.refine(p, W, M, win=win, tau=tau, margin=margin)
            if save:
                (j / "refined_py.json").write_text(json.dumps(rp.to_json(r)), encoding="utf-8")
            out.setdefault(lid, []).append((wlib.sc.score(g, p), wlib.sc.score(g, r)))
    return out


GRID = list(itertools.product([1.5, 3.0, 6.0], [0.0, 1.0, 2.0, 3.0]))
K = ["overall", "coverage_f1", "clip_match", "boundary_within_2s", "order"]


def report(title, res):
    per = {l: (st.mean(b["overall"] - x["overall"] for x, b in v), v) for l, v in res.items()}
    m, lo, hi = wlib.boot_ci([d for d, _ in per.values()])
    print(f"### {title} · ผลต่างเฉลี่ย {m:+.2f} (CI95 ผลต่างจับคู่ {lo:+.2f} ถึง {hi:+.2f})")
    print("| บรรยาย | " + " | ".join(f"{k} ก่อน→หลัง" for k in K) + " |\n|" + "---|" * (len(K) + 1))
    for l, (d, v) in sorted(per.items()):
        print(f"| {l} (×{len(v)}) | " + " | ".join(f"{st.mean(x[k] for x, _ in v):.1f}→{st.mean(b[k] for _, b in v):.1f}" for k in K) + " |")
    print("| **เฉลี่ย** | " + " | ".join(
        f"{st.mean(st.mean(x[k] for x, _ in v) for _, v in per.values()):.1f}→{st.mean(st.mean(b[k] for _, b in v) for _, v in per.values()):.1f}"
        for k in K) + " |")
    return m, lo, hi


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("mode"); ap.add_argument("args", nargs="*")
    ap.add_argument("--tau", type=float, default=3.0); ap.add_argument("--margin", type=float, default=1.0)
    ap.add_argument("--win", type=float, default=6.0); ap.add_argument("--tune", action="store_true")
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    if a.mode == "oracle":
        lids = a.args or wlib.ALL
        rows = oracle(lids, a.tau, a.margin, a.win)
        print(f"oracle ±5 วิ · tau {a.tau} margin {a.margin} win {a.win} · {len(lids)} บรรยาย × 3 seed: "
              f"bound≤2s {st.mean(r[1] for r in rows):.1f} → {st.mean(r[2] for r in rows):.1f} · "
              f"คลาดเฉลี่ย {st.mean(r[3] for r in rows):.2f} → {st.mean(r[4] for r in rows):.2f} วิ · "
              f"overall {st.mean(r[5] for r in rows):.1f} → {st.mean(r[6] for r in rows):.1f}")
    elif a.mode == "real":
        if a.tune:
            allr = {gm: real(a.args, gm[0], gm[1], a.win) for gm in GRID}
            lids = sorted(allr[GRID[0]]); res = {}; picked = {}
            for lid in lids:
                gm = max(GRID, key=lambda gm: st.mean(b["overall"] - x["overall"] for l in lids if l != lid for x, b in allr[gm][l]))
                picked[lid] = gm; res[lid] = allr[gm][lid]
            print("พารามิเตอร์ (tau, margin) ที่เลือกต่อบรรยาย:", picked)
            for gm in GRID:
                print(f"  grid {gm}: ผลต่างเฉลี่ยทุกบรรยาย {st.mean(st.mean(b['overall'] - x['overall'] for x, b in v) for v in allr[gm].values()):+.2f}")
        else:
            res = real(a.args, a.tau, a.margin, a.win, a.save)
        report(f"ใช้จริง {' '.join(a.args)}" + (" (tune LOO)" if a.tune else f" tau {a.tau} margin {a.margin}"), res)
