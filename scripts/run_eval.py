#!/usr/bin/env python3
"""เฟส 2: วงจรวัดผล clipcut (ทีละบรรยาย · ไม่ถอดเสียง · ไม่ render)

  prep  RUN SET        สร้าง runs/RUN/<job>/ ให้ skill ทำงาน (มีแค่ transcript.txt + words_yt.json · ไม่มีชื่อ Lxx)
                       SET = dev | test | L12 | Lxx,Lyy
  post  RUN [JOB…]     อ่าน <job>/cutsheet.txt → หาคำกำกับจริง → ดึงเข้าช่องหยุด (align_seg) →
                       final.txt (ใบตัดเวลาจริง) + contig.txt (baseline ช่วงต่อเนื่อง 1 ท่อน/คลิป)
  score RUN            ให้คะแนน final + contig ทุก job · dev พิมพ์รายบรรยาย · test พิมพ์แค่ค่าเฉลี่ย (รายละเอียดเขียนลง _sealed.json ห้ามเปิดก่อนสอบจบ)
  diag  RUN            (dev เท่านั้น) แยกชนิดความผิดพลาด

🔴 ผู้ทำใบตัด (subagent) ห้ามเปิด runs/RUN/_map.json · cutsheets.json · lectures/ · analysis/ · style_guide.md
"""
import argparse, json, re, shutil, sys
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent.parent
SK = ROOT / "skill" / "scripts"
sys.path.insert(0, str(SK)); sys.path.insert(0, str(Path(__file__).parent))
import tc  # noqa  (utf-8 stdout)
import align as al
import cutsheet as cs
import score as sc

SPLIT = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))
DEV = ["L07", "L04", "L11", "L18"]           # มหาวิทยาลัย · บาปใหญ่ · วิทยาศาสตร์ · ชุมชน
TEST_MAIN = ["L03", "L17", "L19", "L22"]
KEYS = ["overall", "coverage_f1", "coverage_precision", "coverage_recall", "clip_match",
        "clip_recall_at_0.3", "clip_precision_at_0.3", "boundary_within_2s", "order", "n_pred_clips", "n_gt_clips"]


def ids_for(s):
    return {"dev": DEV, "test": TEST_MAIN, "L12": ["L12"]}.get(s) or s.split(",")


def run_dir(run):
    return ROOT / "runs" / run


def load_map(run):
    p = run_dir(run) / "_map.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


TX_SRC = {"yt": ("transcript.txt", "words_yt.json"),          # ซับ YouTube (เดิม)
          "ty": ("transcript_ty.txt", "words_ty.json")}         # เฟส 4 ข้อ C: Typhoon ASR (scripts/asr_import.py)


def prep(run, which, tx="yt"):
    """tx = yt | ty · ไฟล์ในโฟลเดอร์งานใช้ชื่อเดิมเสมอ (transcript.txt + words_yt.json) ผู้ทำใบตัดไม่ต้องรู้ว่ามาจากไหน"""
    d = run_dir(run); d.mkdir(parents=True, exist_ok=True)
    m = load_map(run)
    for lid in ids_for(which):
        if lid in m.values():
            continue
        job = f"job{len(m) + 1}"
        j = d / job; j.mkdir(exist_ok=True)
        for f, dst in zip(TX_SRC[tx], ("transcript.txt", "words_yt.json")):
            shutil.copy(ROOT / "lectures" / lid / f, j / dst)
        m[job] = lid
        print(job, "←", lid)
    (d / "_map.json").write_text(json.dumps(m, indent=1), encoding="utf-8")


def find_exact(W, cue, t0, t1, after_idx=-1, side="start"):
    c = al.norm(cue)
    if not c:
        return None
    idx = [i for i in W.window(t0, t1) if i > after_idx]
    s, owner = "", []
    for i in idx:
        n = al.norm(W.w[i]["w"]); s += n; owner += [i] * len(n)
    m = re.search(re.escape(c), s)
    if m:
        return owner[m.start()], owner[m.end() - 1]
    return None


def resolve(W, g, prev_end_idx=-1):
    """เวลาในใบของผู้ทำ = เวลาบรรทัดในบทถอดที่คำนั้นอยู่ (หรือเวลาคำจริง) → หาคำกำกับตรงตัวใน [t-1, t+14]"""
    notes = []
    fs = find_exact(W, g["w1"], g["s"] - 1.5, g["s"] + 14)
    if fs:
        g["s"] = W.w[fs[0]]["s"]
    else:
        notes.append("start-cue-miss")
    after = fs[0] - 1 if fs else -1
    fe = find_exact(W, g["w2"], g["e"] - 8, g["e"] + 14, after_idx=after, side="end")
    if fe:
        g["e"] = W.w[fe[1]]["s"]
    else:
        notes.append("end-cue-miss")
    return notes


def contig_from(clips, W):
    """baseline ไม่ประกบ: ต่อคลิป 1 ช่วงต่อเนื่อง ยาวเท่าคลิป วางกลางท่อนที่ยาวที่สุด แล้วชิดขอบคำ"""
    out = []
    end_all = W.w[-1]["e"]
    for c in clips:
        segs = c["segs"]
        T = sum(g["cut_e"] - g["cut_s"] for g in segs)
        L = max(segs, key=lambda g: g["cut_e"] - g["cut_s"])
        mid = (L["cut_s"] + L["cut_e"]) / 2
        s, e = max(0, mid - T / 2), min(end_all, mid + T / 2)
        ws = [x for x in W.w if x["s"] >= s]
        we = [x for x in W.w if x["e"] <= e]
        s2 = ws[0]["s"] if ws else s
        e2 = we[-1]["e"] if we else e
        out.append(f"{c['name']}\n{tc.fmt_dot(s2)} ({ws[0]['w'] if ws else ''}) - {tc.fmt_dot(e2)} ({we[-1]['w'] if we else ''})")
    return "\n\n".join(out) + "\n"


def post(run, jobs):
    d = run_dir(run); m = load_map(run)
    for job in jobs or sorted(m, key=lambda x: int(x[3:])):
        j = d / job; lid = m[job]
        src = j / "cutsheet.txt"
        if not src.exists():
            print(job, "ไม่มี cutsheet.txt — ข้าม"); continue
        W = al.Words(str(j / "words_yt.json"))
        audio = str(next((ROOT / "lectures" / lid).glob("audio.*")))
        clips = cs.parse(src.read_text(encoding="utf-8"))
        miss = 0; nseg = 0
        for c in clips:
            for g in c["segs"]:
                nseg += 1
                notes = resolve(W, g)
                miss += len(notes)
                al.align_seg(audio, W, g)
                g["resolve"] = notes
            c["total"] = round(sum(g["cut_e"] - g["cut_s"] for g in c["segs"]), 2)
        (j / "aligned.json").write_text(json.dumps({"clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")
        lines = []
        for c in clips:
            segs = [{"s": g["word_s"], "e": g["word_e"], "w1": g["w1"], "w2": g["w2"]} for g in c["segs"]]
            lines.append(cs.format_clip(c["name"], segs))
        (j / "final.txt").write_text("\n\n".join(lines) + "\n", encoding="utf-8")
        (j / "contig.txt").write_text(contig_from(clips, W), encoding="utf-8")
        durs = [c["total"] for c in clips]
        print(f"{job}: {len(clips)} คลิป · {nseg} ท่อน · คำกำกับหาไม่เจอ {miss}/{2 * nseg} · ยาวมัธยฐาน {sorted(durs)[len(durs) // 2]:.0f} วิ")


def gt_of(lid):
    data = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
    lec = next(l for l in data["lectures"] if l["id"] == lid)
    return [[(s["start"], s["end"]) for s in c["segments"]] for c in lec["clips"]]


def score_run(run):
    d = run_dir(run); m = load_map(run)
    res = {}
    for job, lid in m.items():
        for kind in ("final", "contig"):
            p = d / job / f"{kind}.txt"
            if p.exists():
                r = sc.score(gt_of(lid), sc.load_pred(str(p)))
                res.setdefault(lid, {})[kind] = r
    sealed = any(l in SPLIT["test"] for l in res)
    (d / ("_sealed.json" if sealed else "scores.json")).write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    summ = {}
    groups = {"test(L03 L17 L19 L22)": TEST_MAIN, "L12": ["L12"]} if sealed else {"dev": DEV}
    for gname, lids in groups.items():
        have = [l for l in lids if l in res]
        if not have:
            continue
        for kind in ("final", "contig"):
            rows = [res[l][kind] for l in have if kind in res[l]]
            if rows:
                summ[f"{gname}·{kind}"] = {k: round(mean(r[k] for r in rows), 1) for k in KEYS}
    if not sealed:
        if True:
            for l in sorted(res):
                for kind in ("final", "contig"):
                    if kind in res[l]:
                        summ[f"{l}·{kind}"] = {k: res[l][kind][k] for k in KEYS}
    (d / "summary.json").write_text(json.dumps(summ, ensure_ascii=False, indent=1), encoding="utf-8")
    hdr = ["overall", "F1", "prec", "rec", "clipM", "clipR", "clipP", "bound", "order", "nPred", "nGT"]
    print(f"{'':28}" + "".join(f"{h:>7}" for h in hdr))
    for k, v in summ.items():
        print(f"{k:28}" + "".join(f"{v[x]:>7}" for x in KEYS))


def diag(run):
    d = run_dir(run); m = load_map(run)
    for job, lid in m.items():
        if lid in SPLIT["test"]:
            sys.exit("🔴 diag ใช้กับ test ไม่ได้")
    for job, lid in sorted(m.items(), key=lambda x: x[1]):
        gt = gt_of(lid); pred = sc.load_pred(str(d / job / "final.txt"))
        mt = {gi: (pi, s) for gi, pi, s in sc.greedy_match(gt, pred)}
        print(f"\n== {lid} ({job}) GT {len(gt)} คลิป · เสนอ {len(pred)}")
        used = set()
        for gi, g in enumerate(gt):
            pi, s = mt.get(gi, (None, 0))
            gl = sc.length(sc.union(g))
            if pi is None or s < 0.3:
                # หาคลิปที่ซ้อนมากที่สุดแม้ต่ำกว่าเกณฑ์
                best = max(range(len(pred)), key=lambda p: sc.intersect_len(sc.union(g), sc.union(pred[p])))
                ov = sc.intersect_len(sc.union(g), sc.union(pred[best]))
                print(f"  GT{gi + 1} ({gl:.0f}s, {len(g)} ท่อน, {tc.fmt_dot(min(x[0] for x in g))}) ❌ ไม่เจอ (tIoU {s:.2f}) · ซ้อนกับเสนอ {best + 1} {ov:.0f}s")
            else:
                used.add(pi)
                p = pred[pi]; pl = sc.length(sc.union(p))
                inter = sc.intersect_len(sc.union(g), sc.union(p))
                gb = [t for x in g for t in x]; pb = [t for x in p for t in x]
                near = [min(abs(t - u) for u in pb) for t in gb]
                b2 = sum(1 for x in near if x <= 2); b10 = sum(1 for x in near if 2 < x <= 10)
                o = sc.order_agreement(g, p)
                print(f"  GT{gi + 1} ({gl:.0f}s,{len(g)}ท่อน) ↔ P{pi + 1} ({pl:.0f}s,{len(p)}ท่อน) tIoU {s:.2f} · "
                      f"GTถูกครอบ {inter / gl:.0%} · เสนอเกิน {(pl - inter) / pl:.0%} · ขอบ≤2s {b2}/{len(gb)} (2–10s {b10}) · ลำดับ {o if o is None else round(o, 2)}")
        extra = [pi for pi in range(len(pred)) if pi not in used]
        for pi in extra:
            p = pred[pi]
            ov = max(sc.intersect_len(sc.union(p), sc.union(g)) for g in gt)
            print(f"  P{pi + 1} ({sc.length(sc.union(p)):.0f}s, {tc.fmt_dot(min(x[0] for x in p))}) ➕ ไม่ตรง GT ใด (ซ้อนสูงสุด {ov:.0f}s)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd"); ap.add_argument("run"); ap.add_argument("rest", nargs="*")
    a = ap.parse_args()
    if a.cmd == "prep": prep(a.run, a.rest[0], *(a.rest[1:2]))   # prep RUN SET [yt|ty]
    elif a.cmd == "post": post(a.run, a.rest)
    elif a.cmd == "score": score_run(a.run)
    elif a.cmd == "diag": diag(a.run)
