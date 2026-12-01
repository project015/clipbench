"""ของกลางสำหรับงานใน work/ — โหลดเฉลย (กัน test) · ใบตัดจาก runs · คำรายคำ · ให้คะแนน"""
import json, sys, random
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import score as sc  # noqa

SPLIT = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))
TEST = set(SPLIT["test"])
DEV = ["L07", "L04", "L11", "L18"]
DEV2 = ["L06", "L08", "L13", "L14", "L15", "L16", "L20", "L21"]   # train ที่ไม่ได้เป็นตัวอย่างใน v8 (examples.md ใช้ L01 L02 L23)
ALL = DEV + DEV2
_CS = None

def guard(lid):
    if lid in TEST:
        sys.exit(f"🔴 {lid} เป็น test — ห้ามเปิดเฉลย")

def gt(lid):
    """[[(s,e),...] ต่อคลิป] จาก cutsheets.json (กัน test)"""
    global _CS
    guard(lid)
    if _CS is None:
        _CS = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
    lec = next(l for l in _CS["lectures"] if l["id"] == lid)
    return [[(s["start"], s["end"]) for s in c["segments"]] for c in lec["clips"]]

def gt_aligned(lid):
    guard(lid)
    return json.loads((ROOT / "lectures" / lid / "aligned.json").read_text(encoding="utf-8"))["clips"]

def words(lid, src="yt"):
    guard(lid)
    p = ROOT / "lectures" / lid / ("words_yt.json" if src == "yt" else "words_ty.json")
    return json.loads(p.read_text(encoding="utf-8"))["words"]

def run_jobs(run):
    """[(lid, job_dir)] ของ run ใน runs/ หรือ work/dev2/runs/ (ข้าม test)"""
    for base in (ROOT / "work" / "dev2" / "runs", ROOT / "runs"):
        d = base / run
        if (d / "_map.json").exists():
            m = json.loads((d / "_map.json").read_text(encoding="utf-8"))
            return [(lid, d / job) for job, lid in sorted(m.items(), key=lambda x: int(x[0][3:])) if lid not in TEST]
    return []

def pred_of(job_dir, name="final.txt"):
    return sc.load_pred(str(Path(job_dir) / name))

def score(lid, pred):
    return sc.score(gt(lid), pred)

KEYS = ["overall", "coverage_f1", "coverage_precision", "coverage_recall", "clip_match",
        "clip_recall_at_0.3", "clip_precision_at_0.3", "boundary_within_2s", "order", "n_pred_clips"]
HDR = ["overall", "F1", "prec", "rec", "clipM", "clipR", "clipP", "bound", "order", "nPred"]

def mean(xs):
    xs = list(xs); return sum(xs) / len(xs) if xs else float("nan")

def boot_ci(vals, n=5000, seed=0):
    """bootstrap ตามบรรยาย: vals = ค่าต่อบรรยาย → (mean, lo95, hi95)"""
    r = random.Random(seed); k = len(vals)
    ms = sorted(mean(r.choice(vals) for _ in range(k)) for _ in range(n))
    return mean(vals), ms[int(.025 * n)], ms[int(.975 * n) - 1]

def fmt_row(name, d):
    return f"| {name} | " + " | ".join(f"{d[k]:.1f}" for k in KEYS) + " |"
