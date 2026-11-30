#!/usr/bin/env python3
"""เฟส 3: ขั้นหลังได้ใบตัด (ไม่ต้องรันผู้ทำใบตัดใหม่) — โหวต · งบ · ป้ายเวลา · ตัวบทอาหรับ

  python p3post.py relabel RUN...           ให้คะแนน dev ของรอบเก่าแบบป้ายเวลาเดิม vs ใหม่ (ข้อ 4)
"""
import json, math, sys
from pathlib import Path
from statistics import mean

sys.path.insert(0, str(Path(__file__).parent))
import score as sc
ROOT = Path(__file__).resolve().parent.parent
SPLIT = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))
DEV = ["L07", "L04", "L11", "L18"]
KEYS = ["overall", "coverage_f1", "coverage_precision", "coverage_recall", "clip_match",
        "clip_recall_at_0.3", "clip_precision_at_0.3", "boundary_within_2s", "order", "n_pred_clips"]
HDR = ["overall", "F1", "prec", "rec", "clipM", "clipR", "clipP", "bound", "order", "nPred"]

# ข้อ 4 · ป้ายเวลาแบบ Ponraphat (เรียนจาก train 11 บรรยาย 531 ท่อน · ไม่รวม dev)
#   หัว = floor(เวลาเริ่มคำแรก + 0.20)  ตรงตัว 64% (floor เฉยๆ 59%)
#   ท้าย = floor(เวลาเริ่มคำสุดท้าย + 0.45) ตรงตัว 68% (เวลาจบคำของ YouTube ยืดถึงคำถัดไป → ตรงแค่ 45%)
START_C, END_C = 0.20, 0.45
NL, NL2 = chr(10), chr(10) * 2


def label_v6(g):
    return (math.floor(g["word_s"]), math.floor(g["word_e"]))


def label_p3(g):
    return (math.floor(g["word_s"] + START_C), math.floor(g.get("w2_s", g["word_e"]) + END_C))


def gt_of(lid):
    data = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
    lec = next(l for l in data["lectures"] if l["id"] == lid)
    return [[(s["start"], s["end"]) for s in c["segments"]] for c in lec["clips"]]


def load_aligned(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))["clips"]


def clips_to_pred(clips, lab):
    return [[lab(g) for g in c["segs"]] for c in clips]


def guard_dev(lid):
    if lid in SPLIT["test"]:
        sys.exit("🔴 ใช้กับ test ไม่ได้ (ต้องผ่าน run_eval.py score เท่านั้น)")


def fmt_row(name, r):
    return f"{name:22}" + "".join(f"{r[k]:>7}" for k in KEYS)


def relabel(runs):
    print(f"{'':22}" + "".join(f"{h:>7}" for h in HDR))
    agg = {"v6": [], "p3": []}
    for run in runs:
        d = ROOT / "runs" / run
        m = json.loads((d / "_map.json").read_text(encoding="utf-8"))
        rows = {"v6": [], "p3": []}
        for job, lid in m.items():
            guard_dev(lid)
            if lid not in DEV or not (d / job / "aligned.json").exists():
                continue
            cl = load_aligned(d / job / "aligned.json")
            for name, lab in (("v6", label_v6), ("p3", label_p3)):
                rows[name].append(sc.score(gt_of(lid), clips_to_pred(cl, lab)))
        for name in rows:
            if rows[name]:
                r = {k: round(mean(x[k] for x in rows[name]), 1) for k in KEYS}
                agg[name].append(r)
                print(fmt_row(f"{run} {name}", r))
    for name in agg:
        print(fmt_row(f"เฉลี่ยทุกรอบ {name}", {k: round(mean(x[k] for x in agg[name]), 1) for k in KEYS}))




# ───────────────────────── ข้อ 1 · โหวต ─────────────────────────
MATCH = 0.3
MIN_PIECE = 3.0
MERGE_GAP = 1.0


def iv_of(c):
    return [(g["word_s"], g["word_e"]) for g in c["segs"]]


def run_clips(run, job):
    p = ROOT / "runs" / run / job / "aligned.json"
    return load_aligned(p) if p.exists() else None


def run_meta(run, job):
    p = ROOT / "runs" / run / job / "meta.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def cover_count(t0, t1, ivsets):
    """ช่วงย่อยใน [t0,t1] พร้อมจำนวนชุดที่ครอบ"""
    pts = {t0, t1}
    for ivs in ivsets:
        for a, b in ivs:
            if t0 < a < t1: pts.add(a)
            if t0 < b < t1: pts.add(b)
    pts = sorted(pts); out = []
    for a, b in zip(pts, pts[1:]):
        m = (a + b) / 2
        out.append((a, b, sum(1 for ivs in ivsets if any(x <= m < y for x, y in ivs))))
    return out


def tidy(pieces):
    """เชื่อมช่องห่าง <1 วิ · ทิ้งเศษ <3 วิ (ลำดับคงเดิม)"""
    out = []
    for a, b in pieces:
        if out and 0 <= a - out[-1][1] < MERGE_GAP:
            out[-1] = (out[-1][0], b)
        else:
            out.append((a, b))
    return [(a, b) for a, b in out if b - a >= MIN_PIECE]


def vote(runs_clips, metas=None):
    """runs_clips: [ [clip,...] ต่อรอบ ] → คลิปที่โหวตแล้ว [{segs:[(s,e)], votes, rank, src}]"""
    R = len(runs_clips)
    nodes = [(r, k) for r in range(R) for k in range(len(runs_clips[r]))]
    par = {n: n for n in nodes}
    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    T = {}
    for r1 in range(R):
        for r2 in range(r1 + 1, R):
            A = [iv_of(c) for c in runs_clips[r1]]; B = [iv_of(c) for c in runs_clips[r2]]
            for gi, pi, s in sc.greedy_match(A, B):
                if s >= MATCH:
                    T[((r1, gi), (r2, pi))] = T[((r2, pi), (r1, gi))] = s
                    par[f((r1, gi))] = f((r2, pi))
    comps = {}
    for n in nodes:
        comps.setdefault(f(n), []).append(n)
    out = []
    for mem in comps.values():
        runs_in = {r for r, _ in mem}
        if len(runs_in) < 2:
            continue
        med = max(mem, key=lambda n: sum(T.get((n, o), 0) for o in mem if o[0] != n[0]))
        others = {}
        for r, k in mem:
            if r != med[0]:
                others.setdefault(r, []).extend(iv_of(runs_clips[r][k]))
        oth = [sc.union(v) for v in others.values()]
        pieces = []
        # ช่วงของ medoid ที่อีก ≥1 รอบเลือกด้วย (= ≥2 เสียง) · เรียงตาม medoid
        for a, b in iv_of(runs_clips[med[0]][med[1]]):
            for x, y, n in cover_count(a, b, oth):
                if n >= 1:
                    pieces.append((x, y))
        # ช่วงที่ ≥2 รอบอื่นเลือกตรงกันแต่ medoid ไม่เลือก → แทรกหลังท่อน medoid ที่อยู่ก่อนในลำดับของรอบนั้น
        medu = sc.union(iv_of(runs_clips[med[0]][med[1]]))
        if len(oth) >= 2:
            r2 = sorted(others)[0]
            seq = iv_of(runs_clips[r2][[k for r, k in mem if r == r2][0]])
            extra = []
            for a, b in seq:
                for x, y, n in cover_count(a, b, oth):
                    if n >= 2 and not any(u <= (x + y) / 2 < v for u, v in medu):
                        extra.append((x, y))
            for x, y in extra:
                if y - x < MIN_PIECE:
                    continue
                # หาท่อนก่อนหน้าในลำดับของ r2 ที่ซ้อนกับ pieces
                pos = 0
                for a, b in seq:
                    if a >= x:
                        break
                    for i, (u, v) in enumerate(pieces):
                        if min(b, v) - max(a, u) > 0:
                            pos = i + 1
                pieces.insert(pos, (x, y))
        pieces = tidy(pieces)
        if not pieces:
            continue
        rank = None
        if metas:
            sc_ = []
            for r, k in mem:
                m = metas[r] or {}
                ent = next((e for e in m.get("clips", []) if e.get("n") == k + 1), None)
                if ent:
                    sc_.append(ent.get("clarity", 3) + ent.get("completeness", 3))
            rank = mean(sc_) if sc_ else None
        out.append({"segs": pieces, "votes": len(runs_in), "rank": rank})
    out.sort(key=lambda c: c["segs"][0][0])
    return out


# ───────────────────────── ข้อ 2 · งบ ─────────────────────────
# train 11 บรรยายที่ไม่ใช่ dev (เวลาที่ อ.ชารีฟ พูด = ความยาววิดีโอ − ช่วงผู้พูดอื่น/เปิด–ปิดงาน ตาม analysis/*.labels.json)
#   คลิปต่อชั่วโมง: 1.4 3.7 4.0 4.7 5.7 6.1 6.5 7.3 7.8 8.6 9.5 → มัธยฐาน 6.1 · p75 7.6
#   เนื้อหารวม % ของเวลาพูด: 2.8 14.8 16.0 22.5 30.1 30.4 33.3 37.7 43.5 44.2 52.7 → มัธยฐาน 30.4 · p75 40.6
BUDGETS = {"med": (6.1, 30.4), "p75": (7.6, 40.6)}


def apply_budget(clips, sharif_min, which):
    if not sharif_min:
        return clips
    cph, pct = BUDGETS[which]
    h = sharif_min / 60
    maxn = max(1, math.ceil(cph * h)); maxs = pct / 100 * sharif_min * 60
    keep = list(clips)
    def tot(cs):
        return sc.length(sc.union([s for c in cs for s in c["segs"]]))
    def key(c):
        return (c["rank"] if c["rank"] is not None else 6, c.get("votes", 1))
    while keep and (len(keep) > maxn or tot(keep) > maxs) and len(keep) > 1:
        keep.remove(min(keep, key=key))
    return keep


def single_as_clips(clips, meta):
    out = []
    for k, c in enumerate(clips):
        ent = next((e for e in (meta or {}).get("clips", []) if e.get("n") == k + 1), None)
        out.append({"segs": iv_of(c), "votes": 1,
                    "rank": (ent.get("clarity", 3) + ent.get("completeness", 3)) if ent else None})
    return out


# ───────────────────────── ข้อ 5 · ตัวบทอาหรับ ─────────────────────────
def arabic_extend(clips, lid):
    """ท่อน (ไม่ใช่ท่อนแรก) ที่เริ่มทันทีหลังช่องเสียงพูดไม่มีคำบรรยาย → ขยายหัวไปเก็บตัวบทคู่คำแปล"""
    import p3lib
    gaps = p3lib.speech_gaps(lid)
    n = 0
    for c in clips:
        new = []
        for i, (a, b) in enumerate(c["segs"]):
            if i > 0:
                g = next((g for g in gaps if g["ge"] - 0.5 <= a <= g["ge"] + 3.0 and g["len"] < 12), None)
                if g:
                    a = g["gs"]; n += 1
            new.append((a, b))
        c["segs"] = new
    return n


def to_pred(clips):
    return [[(math.floor(a), math.floor(b)) for a, b in c["segs"]] for c in clips]


# ───────────────────────── ตัวประเมิน (dev เท่านั้น) ─────────────────────────
def variants(clips, lid, meta_min):
    import copy
    out = {"base": clips}
    out["งบmed"] = apply_budget(clips, meta_min, "med")
    out["งบp75"] = apply_budget(clips, meta_min, "p75")
    a = copy.deepcopy(clips); arabic_extend(a, lid); out["อาหรับ"] = a
    return out


def sharif_min(metas):
    v = [m.get("sharif_minutes") for m in metas if m and m.get("sharif_minutes")]
    return sorted(v)[len(v) // 2] if v else None


def evaluate(runs, groups):
    """runs: รอบเดี่ยว · groups: [[r1,r2,r3],...] ชุดโหวต → dict[(kind,name,variant)][lid] = score"""
    m0 = json.loads((ROOT / "runs" / runs[0] / "_map.json").read_text(encoding="utf-8"))
    res = {}
    for job, lid in m0.items():
        guard_dev(lid)
        if lid not in DEV:
            continue
        for r in runs:
            cl = run_clips(r, job); me = run_meta(r, job)
            if cl is None:
                continue
            for v, cs in variants(single_as_clips(cl, me), lid, sharif_min([me])).items():
                res.setdefault(("single", r, v), {})[lid] = sc.score(gt_of(lid), to_pred(cs))
        for gr in groups:
            cls = [run_clips(r, job) for r in gr]
            if any(c is None for c in cls):
                continue
            mes = [run_meta(r, job) for r in gr]
            vc = vote(cls, mes)
            for v, cs in variants(vc, lid, sharif_min(mes)).items():
                res.setdefault(("vote", "+".join(gr), v), {})[lid] = sc.score(gt_of(lid), to_pred(cs))
    return res


def report(res):
    from statistics import pstdev
    print(f"{'':30}" + "".join(f"{h:>7}" for h in HDR))
    for key in sorted(res, key=lambda k: (k[2], k[0], k[1])):
        rows = res[key]
        r = {k: round(mean(x[k] for x in rows.values()), 1) for k in KEYS}
        print(fmt_row(f"{key[0][:1]} {key[1]} {key[2]}", r) + "   " + " ".join(f"{l}:{rows[l]['overall']}" for l in DEV if l in rows))
    # แกว่ง: SD ต่อบรรยายของ overall ข้ามรอบ/ชุด แล้วเฉลี่ย
    for kind in ("single", "vote"):
        for v in sorted({k[2] for k in res}):
            ks = [k for k in res if k[0] == kind and k[2] == v]
            if len(ks) < 2:
                continue
            sds = []; means = []
            for l in DEV:
                xs = [res[k][l]["overall"] for k in ks if l in res[k]]
                if len(xs) >= 2:
                    sds.append(pstdev(xs)); means.append(mean(xs))
            print(f"แกว่ง {kind:6} {v:6} n={len(ks):2} · SD ต่อบรรยายเฉลี่ย {mean(sds):.2f} · คะแนนเฉลี่ย {mean(means):.1f}")


# ───────────────────────── เขียนผลโหวตเป็น run ใหม่ (ใช้กับ test ได้ · ให้คะแนนผ่าน run_eval.py score เท่านั้น) ─────────────────────────
def materialize(out_run, runs, budget=None, arabic=False):
    SK = ROOT / "skill" / "scripts"
    sys.path.insert(0, str(SK))
    import align as al, cutsheet as cs
    m0 = json.loads((ROOT / "runs" / runs[0] / "_map.json").read_text(encoding="utf-8"))
    od = ROOT / "runs" / out_run; od.mkdir(parents=True, exist_ok=True)
    (od / "_map.json").write_text(json.dumps(m0, indent=1), encoding="utf-8")
    for job, lid in m0.items():
        cls = [run_clips(r, job) for r in runs]
        if any(c is None for c in cls):
            print(job, "ยังไม่ครบทุกรอบ — ข้าม"); continue
        mes = [run_meta(r, job) for r in runs]
        vc = vote(cls, mes) if len(runs) > 1 else single_as_clips(cls[0], mes[0])
        if budget:
            vc = apply_budget(vc, sharif_min(mes), budget)
        if arabic:
            arabic_extend(vc, lid)
        W = al.Words(str(ROOT / "runs" / runs[0] / job / "words_yt.json"))
        S = [w["s"] for w in W.w]
        import bisect
        audio = str(next((ROOT / "lectures" / lid).glob("audio.*")))
        clips = []
        for n, c in enumerate(vc, 1):
            segs = []
            for a, b in c["segs"]:
                i = max(0, min(len(S) - 1, bisect.bisect_left(S, a - 0.05)))
                j = max(i, bisect.bisect_left(S, b - 0.05) - 1)
                g = {"s": W.w[i]["s"], "e": W.w[j]["s"],
                     "w1": "".join(x["w"] for x in W.w[i:i + 2]), "w2": "".join(x["w"] for x in W.w[max(i, j - 1):j + 1])}
                al.align_seg(audio, W, g)
                segs.append(g)
            clips.append({"name": f"คลิป {n}", "segs": segs, "votes": c.get("votes"), "rank": c.get("rank"),
                          "total": round(sum(g["cut_e"] - g["cut_s"] for g in segs), 2)})
        jd = od / job; jd.mkdir(exist_ok=True)
        (jd / "aligned.json").write_text(json.dumps({"clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")
        lines = [cs.format_clip(c["name"], [{"s": g["word_s"], "e": g["word_e"], "w1": g["w1"], "w2": g["w2"]} for g in c["segs"]]) for c in clips]
        (jd / "final.txt").write_text(NL2.join(lines) + NL, encoding="utf-8")
        print(f"{out_run}/{job}: {len(clips)} คลิป · {sum(len(c['segs']) for c in clips)} ท่อน")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "relabel":
        relabel(sys.argv[2:])
    elif cmd == "eval":
        # eval r8a,r8b,r8c,r8d,r8e,r8f [triples|AB]
        runs = sys.argv[2].split(",")
        mode = sys.argv[3] if len(sys.argv) > 3 else "AB"
        from itertools import combinations
        groups = [list(g) for g in combinations(runs, 3)] if mode == "triples" else \
                 [runs[i:i + 3] for i in range(0, len(runs) - 2, 3)]
        report(evaluate(runs, groups))
    elif cmd == "materialize":
        # materialize OUT r1,r2,r3 [budget=med|p75] [arabic]
        rest = sys.argv[4:]
        b = next((x.split("=")[1] for x in rest if x.startswith("budget=")), None)
        materialize(sys.argv[2], sys.argv[3].split(","), budget=b, arabic="arabic" in rest)
