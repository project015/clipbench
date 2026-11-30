#!/usr/bin/env python3
"""เฟส 4 ข้อ E2: กรองใบของผู้ตัดสินด้วยเสียงข้างมากของร่าง (ไม่ใช้ผู้ทำ/ผู้ตัดสินเพิ่ม · ไม่ใช้เฉลย)
Usage: python p4_consensus.py JUDGE_RUN OUT_RUN [--k 2]
เก็บคลิปของผู้ตัดสินที่ตรงกับคลิปในร่าง (tIoU ≥ 0.3) อย่างน้อย k ร่าง · ร่าง = runs ใน JUDGE_RUN/_sources.json
แล้ว `run_eval.py post OUT_RUN` → `score OUT_RUN`
"""
import argparse, json, re, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(ROOT / "skill" / "scripts"))
import tc  # noqa
import run_eval as rv
import score as sc
from p4_judge import clips_of

ap = argparse.ArgumentParser(); ap.add_argument("judge"); ap.add_argument("out"); ap.add_argument("--k", type=int, default=2)
a = ap.parse_args()
src = rv.run_dir(a.judge); dst = rv.run_dir(a.out); dst.mkdir(parents=True, exist_ok=True)
m = rv.load_map(a.judge); runs = json.loads((src / "_sources.json").read_text(encoding="utf-8"))["drafts"]
shutil.copy(src / "_map.json", dst / "_map.json")
for job, lid in m.items():
    drafts = [[sc.union(s) for _, s in clips_of(r, lid)] for r in runs]
    blocks = [b.strip() for b in re.split(r"(?m)^(?=คลิป\s*\d+)", (src / job / "cutsheet.txt").read_text(encoding="utf-8")) if b.strip()]
    pred = sc.load_pred(str(src / job / "final.txt"))
    assert len(blocks) == len(pred), job
    keep = []
    for b, p in zip(blocks, pred):
        u = sc.union(p); n = 0
        for d in drafts:
            best = max((sc.intersect_len(u, c) / (sc.length(u) + sc.length(c) - sc.intersect_len(u, c)) for c in d), default=0)
            n += best >= 0.3
        if n >= a.k:
            keep.append(re.sub(r"^คลิป\s*\d+", f"คลิป {len(keep) + 1}", b))
    j = dst / job; j.mkdir(exist_ok=True)
    shutil.copy(src / job / "words_yt.json", j / "words_yt.json")
    (j / "cutsheet.txt").write_text("\n\n".join(keep) + "\n", encoding="utf-8")
    print(f"{a.out}/{job} ({lid}): เก็บ {len(keep)}/{len(blocks)}")
