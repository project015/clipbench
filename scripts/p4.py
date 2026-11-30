#!/usr/bin/env python3
"""เฟส 4: วงจร skill v10 (2 ขั้น + ตัวอย่างเต็ม)

  prep    RUN SET [--k 2]    = run_eval prep + ใส่ตัวอย่าง train ที่เนื้อหาใกล้สุด k เรื่องลง <job>/examples/
                               + เขียน _task.md ขั้น 1 (ตัวอย่างมาจาก train ที่ไม่ใช่ dev/test เท่านั้น)
  select  RUN MODE           MODE = auto | oracle · สร้างรอบลูก RUN<A|O>/ จากผลขั้น 1 พร้อม selected.json + _task.md ขั้น 2
                               auto   = ใช้ auto_pick ที่ AI เลือกเอง
                               oracle = ผู้คุมงาน (สคริปต์นี้) ดูเฉลย dev แล้วเลือกเฉพาะหัวข้อที่ตรงกับคลิปจริง
                                        (ผู้ทำใบตัดไม่เห็นเฉลย · ใช้กับ test ไม่ได้)
  examples LID               พิมพ์ตัวอย่างที่ถูกเลือกให้บรรยายนั้น (ตรวจเอง)

หลัง select: ปล่อยผู้ทำใบตัดขั้น 2 แล้ว `run_eval.py post RUN<A|O>` → `run_eval.py score RUN<A|O>`
"""
import argparse, json, math, re, shutil, subprocess, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).parent)); sys.path.insert(0, str(ROOT / "skill" / "scripts"))
import tc  # noqa  (utf-8 stdout)
import run_eval as rv
import score as sc

SPLIT = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))
DEV, TEST = set(rv.DEV), set(SPLIT["test"])
TPL1, TPL2 = "_prompt_tpl_v10_s1.txt", "_prompt_tpl_v10_s2.txt"


def pool():
    """train ที่ใช้เป็นตัวอย่างได้: ไม่ใช่ dev/test · มีบทถอด + pack.md"""
    return [l for l in SPLIT["train"] if l not in DEV and l not in TEST
            and (ROOT / "lectures" / l / "transcript.txt").exists() and (ROOT / "lectures" / l / "pack.md").exists()]


def body(lid):
    t = (ROOT / "lectures" / lid / "transcript.txt").read_text(encoding="utf-8")
    return re.sub(r"\[[\d.]+\]\s*", "", t)


def grams(t, n=3):
    t = re.sub(r"\s+", "", t)
    return Counter(t[i:i + n] for i in range(len(t) - n + 1))


def pick_examples(lid, k=2):
    """ความใกล้ของเนื้อหา = cosine ของ TF-IDF ตัวอักษร 3 ตัว (ภาษาไทยไม่เว้นวรรค)
    เก็บแค่ TOP ตัวที่น้ำหนักสูงสุดต่อเรื่อง — ไม่ตัดแล้วบรรยายยาว (L20 5 ชม.) ชนะทุกเรื่องเพราะยาว ไม่ใช่เพราะเนื้อหาใกล้"""
    TOP = 3000
    cand = [l for l in pool() if l != lid]
    # idf จากบทถอดทุกเรื่องที่มี (บทถอดเป็นอินพุต ไม่ใช่เฉลย) ให้คงที่ ไม่แกว่งตามว่าตัดเรื่องไหนออกจาก pool
    allv = sorted(p.parent.name for p in (ROOT / "lectures").glob("L*/transcript.txt"))
    docs = {l: grams(body(l)) for l in set(allv) | set(cand) | {lid}}
    df = Counter(g for d in docs.values() for g in d)
    N = len(docs)
    idf = {g: math.log(N / c) for g, c in df.items()}

    def vec(d):
        v = {g: (1 + math.log(c)) * idf[g] for g, c in d.items() if idf[g] > 0}
        v = dict(sorted(v.items(), key=lambda x: -x[1])[:TOP])
        n = math.sqrt(sum(x * x for x in v.values())) or 1
        return {g: x / n for g, x in v.items()}
    tv = vec(docs[lid])
    sims = []
    for l in cand:
        v = vec(docs[l])
        sims.append((round(sum(x * v.get(g, 0) for g, x in tv.items()), 4), l))
    sims.sort(reverse=True)
    return sims[:k], sims


def cutsheet_text(lid):
    data = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
    lec = next(l for l in data["lectures"] if l["id"] == lid)
    assert lid not in TEST and lid not in DEV, lid
    out = []
    for c in lec["clips"]:
        s = [f"คลิป {c['clip_no']}"]
        for i, g in enumerate(c["segments"]):
            s.append(("+ " if i else "") + f"{g['start_label']} ({g['first_word']}) - {g['end_label']} ({g['last_word']})")
        out.append("\n".join(s))
    return "\n\n".join(out) + "\n"


def digest(lid, cut=200):
    """pack.md ฉบับย่อสำหรับขั้น 1 (เรียน "เลือกอะไร/ไม่เลือกอะไร" โดยไม่กินบริบท):
    เก็บหัวคลิป · หัวท่อน · "ได้ยิน" ตัดเหลือ cut ตัวอักษร · ช่วงที่ไม่ถูกใช้ (ตัดเหลือ cut) · ทิ้งรายละเอียดรอยต่อ"""
    out, skip, unused = [], False, False
    for ln in (ROOT / "lectures" / lid / "pack.md").read_text(encoding="utf-8").splitlines():
        if ln.startswith("## ช่วงต้นฉบับที่ไม่ถูกใช้"):
            unused = True; out.append(ln); continue
        if unused:
            out.append(ln[:cut]); continue
        if ln.startswith("#### "):
            skip = True; continue
        if ln.startswith(("# ", "## ", "### ")):
            skip = False; out.append(ln); continue
        if ln.startswith("https://"):
            out.append(ln); continue
        if not skip and ln.startswith("ได้ยิน:"):
            out.append(ln[:cut] + ("…" if len(ln) > cut else ""))
    return "\n".join(out) + "\n"


def mktask(tpl, run, job):
    subprocess.run([sys.executable, str(ROOT / "scripts" / "mktask.py"), tpl, run, job], check=True,
                   stdout=subprocess.DEVNULL)


def prep(run, which, k, tx="yt", tpl=TPL1):
    rv.prep(run, which, tx)
    d = rv.run_dir(run); m = rv.load_map(run)
    exmap = {}
    for job, lid in m.items():
        top, _ = pick_examples(lid, k)
        ex = d / job / "examples"; ex.mkdir(exist_ok=True)
        for i, (sim, el) in enumerate(top, 1):
            (ex / f"ex{i}_cutsheet.txt").write_text(cutsheet_text(el), encoding="utf-8")
            shutil.copy(ROOT / "lectures" / el / "pack.md", ex / f"ex{i}_pack.md")
            (ex / f"ex{i}_digest.md").write_text(digest(el), encoding="utf-8")
            shutil.copy(ROOT / "lectures" / el / "transcript.txt", ex / f"ex{i}_transcript.txt")
        exmap[job] = [{"lecture": el, "sim": s} for s, el in top]
        mktask(tpl, run, job)
        print(job, "ตัวอย่าง", ", ".join(f"{el} ({s})" for s, el in top))
    (d / "_examples.json").write_text(json.dumps(exmap, indent=1), encoding="utf-8")


def parse_range(r):
    a, b = re.split(r"\s*[-–]\s*", r.strip())[:2]
    return sc.to_sec(a.strip()), sc.to_sec(b.strip())


def oracle_pick(topics, gt):
    """ผู้คุมงานเลือกหัวข้อที่ตรงคลิปจริง: จับคู่ 1–1 แบบโลภตามความยาวที่ซ้อนกัน
    รับคู่เมื่อหัวข้อครอบคลิปจริง ≥ 20% ของความยาวคลิปจริง หรือ ≥ 30 วิ"""
    tu = {t["id"]: sc.union([parse_range(r) for r in t.get("ranges", [])]) for t in topics}
    pairs = []
    for gi, g in enumerate(gt):
        gu = sc.union(g); gl = sc.length(gu)
        for tid, u in tu.items():
            ov = sc.intersect_len(gu, u)
            if ov >= min(30.0, 0.2 * gl) and ov > 0:
                pairs.append((ov, gi, tid))
    pairs.sort(reverse=True)
    used_g, used_t, pick = set(), set(), []
    for ov, gi, tid in pairs:
        if gi in used_g or tid in used_t:
            continue
        used_g.add(gi); used_t.add(tid); pick.append((tid, gi, round(ov)))
    order = [t["id"] for t in topics]
    pick.sort(key=lambda x: order.index(x[0]))
    return pick


def select(run, mode, tpl=TPL2, dst_run=None):
    """mode all = ทำใบตัดทุกหัวข้อครั้งเดียว แล้วใช้ `subset` คัดคลิปตาม auto/oracle ภายหลัง (ประหยัดผู้ทำใบตัดครึ่งหนึ่ง)"""
    src = rv.run_dir(run); m = rv.load_map(run)
    dst_run = dst_run or run + {"auto": "A", "oracle": "O", "all": "X"}[mode]
    dst = rv.run_dir(dst_run); dst.mkdir(parents=True, exist_ok=True)
    (dst / "_map.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    old = dst / "_select.json"
    log = json.loads(old.read_text(encoding="utf-8")) if old.exists() else {}
    for job, lid in m.items():
        if (dst / job / "selected.json").exists():
            continue          # ทำไปแล้ว — ไม่เขียนทับ (ผู้ทำใบตัดขั้น 2 อาจกำลังอ่านอยู่)
        if mode == "oracle" and lid in TEST:
            sys.exit("🔴 oracle ใช้กับ test ไม่ได้ (ต้องดูเฉลย)")
        tj = src / job / "topics.json"
        if not tj.exists():
            print(job, "ยังไม่มี topics.json — ข้าม"); continue
        T = json.loads(tj.read_text(encoding="utf-8"))
        if mode == "auto":
            sel = [t for t in T.get("auto_pick", []) if any(x["id"] == t for x in T["topics"])]
            log[job] = {"picked": sel}
        elif mode == "all":
            sel = [t["id"] for t in T["topics"]]
            log[job] = {"picked": sel}
        else:
            pk = oracle_pick(T["topics"], rv.gt_of(lid))
            sel = [p[0] for p in pk]
            log[job] = {"picked": sel, "match": [{"topic": p[0], "gt_clip": p[1] + 1, "overlap_s": p[2]} for p in pk],
                        "n_gt": len(rv.gt_of(lid)), "n_topics": len(T["topics"])}
        j = dst / job; j.mkdir(exist_ok=True)
        for f in ("transcript.txt", "words_yt.json", "index.md", "topics.json", "topics.md"):
            if (src / job / f).exists():
                shutil.copy(src / job / f, j / f)
        if (j / "examples").exists():
            shutil.rmtree(j / "examples")
        shutil.copytree(src / job / "examples", j / "examples")
        (j / "selected.json").write_text(json.dumps({"topics": sel}, ensure_ascii=False), encoding="utf-8")
        mktask(tpl, dst_run, job)
        print(f"{dst_run}/{job}: เลือก {len(sel)} หัวข้อ จาก {len(T['topics'])}" +
              (f" · คลิปจริง {log[job]['n_gt']}" if mode == "oracle" else ""))
    (dst / "_select.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


def subset(run, mode):
    """จากรอบที่ทำใบตัดทุกหัวข้อ (select … all) คัดเฉพาะคลิปของหัวข้อที่ auto/oracle เลือก → รอบใหม่ RUN-a / RUN-o
    คลิป N ในใบตัด = หัวข้อลำดับที่ N ใน selected.json ของรอบนั้น · แล้ว `run_eval.py post/score RUN-a`"""
    src = rv.run_dir(run); m = rv.load_map(run)
    dst_run = f"{run}-{ {'auto': 'a', 'oracle': 'o', 'all': 'x'}[mode] }"; dst = rv.run_dir(dst_run); dst.mkdir(parents=True, exist_ok=True)
    (dst / "_map.json").write_text(json.dumps(m, indent=1), encoding="utf-8")
    log = {}
    for job, lid in m.items():
        if not (src / job / "cutsheet.txt").exists():
            print(job, "ยังไม่มี cutsheet.txt — ข้าม"); continue
        T = json.loads((src / job / "topics.json").read_text(encoding="utf-8"))
        order = json.loads((src / job / "selected.json").read_text(encoding="utf-8"))["topics"]
        # แยกตามหัว "คลิป N" (ไม่พึ่งบรรทัดว่าง — ผู้ทำบางคนไม่เว้นบรรทัดระหว่างคลิป)
        blocks = [b.strip() for b in re.split(r"(?m)^(?=คลิป\s*\d+)", (src / job / "cutsheet.txt").read_text(encoding="utf-8")) if b.strip()]
        assert len(blocks) == len(order), f"{job}: คลิป {len(blocks)} ≠ หัวข้อ {len(order)}"
        if mode == "auto":
            keep = set(T.get("auto_pick", []))
        elif mode == "oracle":
            if lid in TEST:
                sys.exit("🔴 oracle ใช้กับ test ไม่ได้")
            keep = {p[0] for p in oracle_pick(T["topics"], rv.gt_of(lid))}
        else:
            keep = set(order)
        out = []
        for tid, b in zip(order, blocks):
            if tid in keep:
                out.append(re.sub(r"^คลิป\s*\d+", f"คลิป {len(out) + 1}", b))
        j = dst / job; j.mkdir(exist_ok=True)
        shutil.copy(src / job / "words_yt.json", j / "words_yt.json")
        (j / "cutsheet.txt").write_text("\n\n".join(out) + "\n", encoding="utf-8")
        log[job] = {"kept": [t for t in order if t in keep]}
        print(f"{dst_run}/{job}: {len(out)} คลิป จาก {len(blocks)}")
    (dst / "_select.json").write_text(json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["prep", "select", "subset", "examples"])
    ap.add_argument("a"); ap.add_argument("b", nargs="?")
    ap.add_argument("--k", type=int, default=2); ap.add_argument("--tx", default="yt", choices=["yt", "ty"])
    ap.add_argument("--tpl"); ap.add_argument("--out")
    a = ap.parse_args()
    if a.cmd == "prep":
        prep(a.a, a.b, a.k, a.tx, a.tpl or TPL1)
    elif a.cmd == "select":
        select(a.a, a.b, a.tpl or TPL2, a.out)
    elif a.cmd == "subset":
        subset(a.a, a.b)
    else:
        top, allv = pick_examples(a.a, a.k)
        print("เลือก:", top); print("ทั้งหมด:", allv)
