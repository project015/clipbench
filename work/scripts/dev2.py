"""dev2 = 8 บรรยาย train ที่ไม่เป็นตัวอย่างใน v8 (L06 L08 L13 L14 L15 L16 L20 L21) · รันใน work/dev2/runs/
  prep RUN [SET] [yt|ty]    สร้างโฟลเดอร์งาน (SET = dev2 | dev | all | Lxx,Lyy)
  prompt RUN JOB            พิมพ์ prompt ของผู้ทำใบตัด (v8 · runs/_prompt_tpl.txt)
  post RUN                  final.txt (เหมือน run_eval post)
  score RUN [RUN…] [--pred final.txt|refined.json]   คะแนนรายบรรยาย + เฉลี่ย + CI 95% (bootstrap ตามบรรยาย)
"""
import argparse, json, shutil, sys
from pathlib import Path
import wlib
ROOT = wlib.ROOT
sys.path.insert(0, str(ROOT / "scripts"))
import run_eval as re_  # noqa
BASE = ROOT / "work" / "dev2" / "runs"
re_.run_dir = lambda run: BASE / run          # ไม่แตะ runs/ ของเพื่อน
SETS = {"dev2": wlib.DEV2, "dev": wlib.DEV, "all": wlib.ALL}

def prompt(run, job):
    tpl = (ROOT / "runs" / "_prompt_tpl.txt").read_text(encoding="utf-8")
    return tpl.replace("{ROOT}", str(ROOT)).replace("{JOB}", str(BASE / run / job)).replace("{PY}", "python")

def find_run(run):
    for b in (BASE, ROOT / "runs"):
        if (b / run / "_map.json").exists(): return b / run
    sys.exit(f"ไม่พบ run {run}")

def load_any(p):
    p = Path(p)
    if p.suffix == ".json":
        d = json.loads(p.read_text(encoding="utf-8"))
        return [[(float(s["start"]), float(s["end"])) for s in c["segments"]] for c in d["clips"]]
    return wlib.sc.load_pred(str(p))

def scores(runs, pred="final.txt"):
    """{lid: [result per run]}"""
    out = {}
    for run in runs:
        d = find_run(run)
        m = json.loads((d / "_map.json").read_text(encoding="utf-8"))
        for job, lid in m.items():
            if lid in wlib.TEST: continue
            p = d / job / pred
            if p.exists():
                out.setdefault(lid, []).append(wlib.sc.score(wlib.gt(lid), load_any(p)))
    return out

def table(res, title=""):
    lids = sorted(res)
    per = {l: {k: wlib.mean(r[k] for r in res[l]) for k in wlib.KEYS} for l in lids}
    avg = {k: wlib.mean(per[l][k] for l in lids) for k in wlib.KEYS}
    m, lo, hi = wlib.boot_ci([per[l]["overall"] for l in lids])
    print(f"### {title} ({len(lids)} บรรยาย · overall {m:.1f} · CI95 {lo:.1f}–{hi:.1f})")
    print("| บรรยาย | " + " | ".join(wlib.HDR) + " |\n|" + "---|" * (len(wlib.HDR) + 1))
    for l in lids: print(wlib.fmt_row(f"{l} (×{len(res[l])})", per[l]))
    print(wlib.fmt_row("**เฉลี่ย**", avg))
    return per, avg, (m, lo, hi)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("cmd"); ap.add_argument("args", nargs="*")
    ap.add_argument("--pred", default="final.txt"); ap.add_argument("--title", default="")
    a = ap.parse_args()
    if a.cmd == "prep":
        run = a.args[0]; s = a.args[1] if len(a.args) > 1 else "dev2"
        re_.prep(run, ",".join(SETS.get(s, s.split(","))), *(a.args[2:3]))
        sk = BASE / run / "skill"
        if not sk.exists(): shutil.copytree(ROOT / "skill", sk, ignore=shutil.ignore_patterns("__pycache__"))
    elif a.cmd == "prompt": print(prompt(*a.args))
    elif a.cmd == "post": re_.post(a.args[0], a.args[1:])
    elif a.cmd == "score": table(scores(a.args, a.pred), a.title or " ".join(a.args))
