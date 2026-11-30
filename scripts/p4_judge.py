#!/usr/bin/env python3
"""เฟส 4 ข้อ D: หลายร่าง + ตัวตัดสิน

  prep OUT --from R1 R2 R3 [--set dev]
      รวมใบตัด final.txt ของบรรยายเดียวกันจากหลายรอบ (ร่าง D1 D2 D3) → จัดกลุ่มคลิปที่ตรงกัน (ซ้อนกันตามเวลา)
      → runs/OUT/jobN/candidates.md + บทถอด + ตัวอย่าง train (digest + ใบจริง) + _task.md (แม่แบบ _prompt_tpl_judge.txt)
  ผู้ตัดสิน (subagent) เขียน cutsheet.txt → `run_eval.py post OUT` → `run_eval.py score OUT`

ผู้ตัดสินไม่เห็นเฉลย · เห็นแค่ร่าง บทถอด และตัวอย่าง train
"""
import argparse, json, shutil, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(ROOT / "skill" / "scripts"))
import tc  # noqa
import run_eval as rv
import score as sc
import p4
from tc import fmt_dot

TPL = "_prompt_tpl_judge.txt"


def clips_of(run, lid):
    m = rv.load_map(run)
    job = next(j for j, l in m.items() if l == lid)
    txt = (rv.run_dir(run) / job / "final.txt").read_text(encoding="utf-8")
    out, cur = [], None
    for ln in txt.splitlines():
        s = ln.strip()
        if s.startswith("คลิป"):
            cur = []; out.append(cur); continue
        if s and cur is not None:
            cur.append(s)
    segs = sc.load_pred(str(rv.run_dir(run) / job / "final.txt"))
    return list(zip(out, segs))          # [(บรรทัดใบตัด, [(s,e)…])]


def heard(W, s, e, head=60, tail=40):
    t = "".join(w["w"] for w in W if s - 0.05 <= w["s"] < e)
    return t if len(t) <= head + tail + 5 else t[:head] + " … " + t[-tail:]


def groups(drafts):
    """จัดกลุ่มคลิปข้ามร่าง: เชื่อมคู่คลิปต่างร่างที่ tIoU ≥ 0.3 (union-find)"""
    nodes = [(d, i) for d, cl in enumerate(drafts) for i in range(len(cl))]
    par = {n: n for n in nodes}

    def f(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    U = {n: sc.union(drafts[n[0]][n[1]][1]) for n in nodes}
    for a in nodes:
        for b in nodes:
            if a[0] < b[0]:
                ov = sc.intersect_len(U[a], U[b])
                un = sc.length(U[a]) + sc.length(U[b]) - ov or 1
                if ov / un >= 0.3:            # tIoU ≥ 0.3 = เกณฑ์เดียวกับที่ score.py นับว่าคลิปตรงกัน
                    par[f(a)] = f(b)
    g = {}
    for n in nodes:
        g.setdefault(f(n), []).append(n)
    out = sorted(g.values(), key=lambda ns: min(min(s for s, _ in drafts[d][i][1]) for d, i in ns))
    return out, U


def prep(out, runs, which):
    d = rv.run_dir(out); d.mkdir(parents=True, exist_ok=True)
    m = {}
    for k, lid in enumerate(rv.ids_for(which), 1):
        job = f"job{k}"; m[job] = lid
        j = d / job; j.mkdir(exist_ok=True)
        for f, dst in zip(rv.TX_SRC["yt"], ("transcript.txt", "words_yt.json")):
            shutil.copy(ROOT / "lectures" / lid / f, j / dst)
        W = json.loads((j / "words_yt.json").read_text(encoding="utf-8"))["words"]
        drafts = [clips_of(r, lid) for r in runs]
        G, U = groups(drafts)
        lines = [f"# ร่างใบตัด {len(drafts)} ร่าง (D1–D{len(drafts)}) ของบรรยายเดียวกัน · จัดกลุ่มคลิปที่พูดช่วงเดียวกันไว้ด้วยกัน",
                 "", "ต่อร่าง: " + " · ".join(f"D{i + 1} = {len(c)} คลิป" for i, c in enumerate(drafts)), ""]
        for gi, ns in enumerate(G, 1):
            ds = sorted({dn + 1 for dn, _ in ns})
            lines.append(f"## กลุ่ม G{gi} — มีใน {len(ds)}/{len(drafts)} ร่าง ({', '.join(f'D{x}' for x in ds)})")
            for dn, i in sorted(ns):
                sheet, segs = drafts[dn][i]
                tot = sum(e - s for s, e in segs)
                lines.append(f"### D{dn + 1} คลิป {i + 1} · {len(segs)} ท่อน · {int(tot // 60)}:{int(tot % 60):02d}")
                for ln, (s, e) in zip(sheet, segs):
                    lines.append(f"{ln}")
                    lines.append(f"    ได้ยิน: {heard(W, s, e)}")
            lines.append("")
        (j / "candidates.md").write_text("\n".join(lines), encoding="utf-8")
        top, _ = p4.pick_examples(lid, 2)
        ex = j / "examples"; ex.mkdir(exist_ok=True)
        for i, (sim, el) in enumerate(top, 1):
            (ex / f"ex{i}_cutsheet.txt").write_text(p4.cutsheet_text(el), encoding="utf-8")
            (ex / f"ex{i}_digest.md").write_text(p4.digest(el), encoding="utf-8")
        print(f"{out}/{job} ← {lid}: กลุ่ม {len(G)} · ร่าง " + "/".join(str(len(c)) for c in drafts))
    (d / "_map.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    (d / "_sources.json").write_text(json.dumps({"drafts": runs}, indent=1), encoding="utf-8")
    for job in m:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "mktask.py"), TPL, out, job], check=True,
                       stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep"]); ap.add_argument("out")
    ap.add_argument("--from", dest="runs", nargs="+", required=True); ap.add_argument("--set", default="dev")
    a = ap.parse_args()
    prep(a.out, a.runs, a.set)
