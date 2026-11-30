#!/usr/bin/env python3
"""ให้คะแนนใบตัดที่ AI เสนอ เทียบกับใบตัดที่ผู้ใช้ตัดเอง
Usage: python score.py --gt cutsheets.json --lecture L03 --pred pred_L03.txt [--json out.json]
pred: .txt รูปแบบใบตัดของผู้ใช้ หรือ .json {"clips":[{"segments":[{"start":s,"end":e}]}]}
"""
import argparse, json, re, sys
from itertools import combinations
from pathlib import Path

CLIP = re.compile(r"^(?:\+\s*)?คลิป(?:ที่)?\s*(\d+)")
TIME = r"\d{1,2}(?:[.:]\d{2}){1,2}"
SEG = re.compile(rf"^(?:\+\s*)?(?:เริ่มที่\s*)?(?P<s>{TIME})\s*(?:\((?P<sw>[^)]*)\))?\s*[-–]\s*(?P<e>{TIME})")
BOUNDARY_TOL = 2.0
MATCH_THRESHOLD = 0.3
WEIGHTS = {"coverage_f1": 0.30, "clip_match": 0.40, "boundary": 0.15, "order": 0.15}

def to_sec(t):
    p = [int(x) for x in re.split(r"[.:]", t)]
    return p[0]*60 + p[1] if len(p) == 2 else p[0]*3600 + p[1]*60 + p[2]

def load_pred(path):
    p = Path(path)
    if p.suffix == ".json":
        d = json.loads(p.read_text(encoding="utf-8"))
        clips = d["clips"] if isinstance(d, dict) else d
        return [[(float(s["start"]), float(s["end"])) for s in c["segments"]] for c in clips]
    clips, cur = [], None
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if CLIP.match(line):
            cur = []; clips.append(cur); continue
        m = SEG.match(line)
        if m:
            if cur is None:
                cur = []; clips.append(cur)
            cur.append((to_sec(m["s"]), to_sec(m["e"])))
    return [c for c in clips if c]

def union(iv):
    out = []
    for s, e in sorted((min(a, b), max(a, b)) for a, b in iv):
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return out

def length(iv):
    return sum(e - s for s, e in iv)

def intersect_len(a, b):
    i = j = 0; tot = 0.0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if hi > lo: tot += hi - lo
        if a[i][1] < b[j][1]: i += 1
        else: j += 1
    return tot

def tiou(a, b):
    ua, ub = union(a), union(b)
    inter = intersect_len(ua, ub)
    uni = length(ua) + length(ub) - inter
    return inter / uni if uni > 0 else 0.0

def greedy_match(gt, pred):
    pairs = sorted(((tiou(g, p), gi, pi) for gi, g in enumerate(gt) for pi, p in enumerate(pred)), reverse=True)
    ug, up, out = set(), set(), []
    for s, gi, pi in pairs:
        if s <= 0 or gi in ug or pi in up: continue
        ug.add(gi); up.add(pi); out.append((gi, pi, s))
    return out

def order_agreement(g, p):
    mapped = []
    for gi, gs in enumerate(g):
        best, bj = 0.0, None
        for pj, ps in enumerate(p):
            ov = intersect_len([list(gs)], [list(ps)])
            if ov > best: best, bj = ov, pj
        if bj is not None: mapped.append((gi, bj))
    if len(mapped) < 2: return None
    agree = total = 0
    for (g1, p1), (g2, p2) in combinations(mapped, 2):
        if p1 == p2: continue
        total += 1; agree += (g1 < g2) == (p1 < p2)
    return agree / total if total else None

def score(gt, pred):
    ga = union([s for c in gt for s in c]); pa = union([s for c in pred for s in c])
    inter = intersect_len(ga, pa)
    prec = inter / length(pa) if pa else 0.0
    rec = inter / length(ga) if ga else 0.0
    f1 = 2*prec*rec/(prec+rec) if prec+rec else 0.0
    matches = greedy_match(gt, pred)
    good = [m for m in matches if m[2] >= MATCH_THRESHOLD]
    best = {gi: s for gi, _, s in matches}
    clip_match = sum(best.get(i, 0.0) for i in range(len(gt))) / max(len(gt), 1)
    gb = [t for c in gt for s in c for t in s]; pb = [t for c in pred for s in c for t in s]
    boundary = sum(1 for t in gb if pb and min(abs(t-u) for u in pb) <= BOUNDARY_TOL) / max(len(gb), 1)
    od = [o for o in (order_agreement(gt[gi], pred[pi]) for gi, pi, _ in good) if o is not None]
    order = sum(od)/len(od) if od else 0.0
    parts = {"coverage_f1": f1, "clip_match": clip_match, "boundary": boundary, "order": order}
    pmap = {gi: (pi, s) for gi, pi, s in matches}
    per_clip = []
    for gi, g in enumerate(gt):
        pi, s = pmap.get(gi, (None, 0.0))
        per_clip.append({"gt_clip": gi+1, "best_pred_clip": None if pi is None else pi+1, "tiou": round(s, 3),
                         "gt_seconds": round(length(union(g)), 1),
                         "pred_seconds": None if pi is None else round(length(union(pred[pi])), 1)})
    return {"overall": round(100*sum(WEIGHTS[k]*v for k, v in parts.items()), 1),
            "coverage_f1": round(100*f1, 1), "coverage_precision": round(100*prec, 1),
            "coverage_recall": round(100*rec, 1), "clip_match": round(100*clip_match, 1),
            "clip_recall_at_0.3": round(100*len(good)/max(len(gt), 1), 1),
            "clip_precision_at_0.3": round(100*len(good)/max(len(pred), 1), 1),
            "boundary_within_2s": round(100*boundary, 1), "order": round(100*order, 1),
            "n_gt_clips": len(gt), "n_pred_clips": len(pred), "per_clip": per_clip}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gt", required=True); ap.add_argument("--lecture", required=True)
    ap.add_argument("--pred", required=True); ap.add_argument("--json")
    a = ap.parse_args()
    data = json.loads(Path(a.gt).read_text(encoding="utf-8"))
    lec = next((l for l in data["lectures"] if l["id"] == a.lecture), None)
    if lec is None: sys.exit(f"ไม่พบ {a.lecture}")
    gt = [[(s["start"], s["end"]) for s in c["segments"]] for c in lec["clips"]]
    pred = load_pred(a.pred)
    if not pred: sys.exit("อ่านใบตัดที่เสนอไม่ได้")
    r = score(gt, pred); r["lecture"] = a.lecture
    print(f"[{a.lecture}] {lec['title']}")
    print(f"  คะแนนรวม {r['overall']} / 100")
    print(f"  เลือกเนื้อหาตรง (F1) {r['coverage_f1']} (precision {r['coverage_precision']}, recall {r['coverage_recall']})")
    print(f"  คลิปตรงประเด็น {r['clip_match']} (หาเจอ {r['clip_recall_at_0.3']}%, เสนอแล้วตรง {r['clip_precision_at_0.3']}%)")
    print(f"  จุดตัดห่าง ≤2 วิ {r['boundary_within_2s']}   ลำดับท่อนตรง {r['order']}")
    for c in r["per_clip"]:
        print(f"    คลิป {c['gt_clip']} ↔ คลิปที่เสนอ {c['best_pred_clip']} tIoU={c['tiou']}")
    if a.json: Path(a.json).write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    main()
