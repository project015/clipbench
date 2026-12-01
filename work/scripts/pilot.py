"""ส่วน 2: pilot บรรยายใหม่ (ไม่มีเฉลย) · โฟลเดอร์ work/pilot/<lec>/
  prep LEC              ใส่ตัวอย่าง train ที่เนื้อหาใกล้สุด 2 เรื่องลง <lec>/examples/ (pool เดียวกับ p4: ไม่ใช่ dev/test)
  prompt LEC s1         prompt ขั้น 1 (v10b) · ผลอยู่ใน <lec>/
  draft LEC N           สร้าง <lec>/dN/ จากผลขั้น 1 + selected.json = ทุกหัวข้อ · พิมพ์ prompt ขั้น 2
"""
import json, shutil, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts")); sys.path.insert(0, str(ROOT / "skill" / "scripts"))
import p4  # noqa
import re

PILOT = ROOT / "work" / "pilot"


def sims_for(text, k=2):
    cand = p4.pool()
    allv = sorted(p.parent.name for p in (ROOT / "lectures").glob("L*/transcript.txt"))
    docs = {l: p4.grams(p4.body(l)) for l in set(allv) | set(cand)}
    docs["_new"] = p4.grams(re.sub(r"\[[\d.]+\]\s*", "", text))
    import math
    from collections import Counter
    df = Counter(g for d in docs.values() for g in d); N = len(docs)
    idf = {g: math.log(N / c) for g, c in df.items()}

    def vec(d):
        v = {g: (1 + math.log(c)) * idf[g] for g, c in d.items() if idf[g] > 0}
        v = dict(sorted(v.items(), key=lambda x: -x[1])[:3000])
        n = math.sqrt(sum(x * x for x in v.values())) or 1
        return {g: x / n for g, x in v.items()}
    tv = vec(docs["_new"])
    s = []
    for l in cand:
        v = vec(docs[l])
        s.append((round(sum(x * v.get(g, 0) for g, x in tv.items()), 4), l))
    s.sort(reverse=True)
    return s[:k]


def prep(lec):
    j = PILOT / lec
    top = sims_for((j / "transcript.txt").read_text(encoding="utf-8"))
    ex = j / "examples"; ex.mkdir(exist_ok=True)
    for i, (sim, el) in enumerate(top, 1):
        (ex / f"ex{i}_cutsheet.txt").write_text(p4.cutsheet_text(el), encoding="utf-8")
        shutil.copy(ROOT / "lectures" / el / "pack.md", ex / f"ex{i}_pack.md")
        (ex / f"ex{i}_digest.md").write_text(p4.digest(el), encoding="utf-8")
        shutil.copy(ROOT / "lectures" / el / "transcript.txt", ex / f"ex{i}_transcript.txt")
    (j / "_examples.json").write_text(json.dumps([{"lecture": el, "sim": s} for s, el in top]), encoding="utf-8")
    print("ตัวอย่าง", top)


def fill(tpl, job):
    t = (ROOT / "runs" / tpl).read_text(encoding="utf-8")
    return t.replace("{ROOT}", str(ROOT)).replace("{JOB}", str(job)).replace("{PY}", "python")


def draft(lec, n):
    j = PILOT / lec; d = j / f"d{n}"
    d.mkdir(exist_ok=True)
    for f in ("transcript.txt", "words_yt.json", "index.md", "topics.json", "topics.md"):
        shutil.copy(j / f, d / f)
    if not (d / "examples").exists():
        shutil.copytree(j / "examples", d / "examples")
    t = json.loads((j / "topics.json").read_text(encoding="utf-8"))
    topics = t["topics"] if isinstance(t, dict) else t
    (d / "selected.json").write_text(json.dumps({"selected": topics}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(fill("_prompt_tpl_v10b_s2.txt", d))


if __name__ == "__main__":
    cmd, lec, *r = sys.argv[1:]
    if cmd == "prep": prep(lec)
    elif cmd == "prompt": print(fill("_prompt_tpl_v10b_s1.txt", PILOT / lec))
    elif cmd == "draft": draft(lec, r[0])
