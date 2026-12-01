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
    ids = [x["id"] for x in t["topics"]]          # ทำทุกหัวข้อ (TASK 2B) ตามลำดับเวลาใน topics.json
    (d / "selected.json").write_text(json.dumps({"topics": ids}, ensure_ascii=False), encoding="utf-8")
    print(fill("_prompt_tpl_v10b_s2.txt", d))


def post(lec, sub):
    """เหมือน run_eval.post แต่เสียงอยู่ work/pilot/<lec>/ · sub = โฟลเดอร์ที่มี cutsheet.txt (d1 d2 d3 judge)"""
    import run_eval as rv
    al, cs = rv.al, rv.cs
    j = PILOT / lec / sub; base = PILOT / lec
    W = al.Words(str(base / "words_yt.json"))
    audio = str(next(base.glob("audio.*")))
    clips = cs.parse((j / "cutsheet.txt").read_text(encoding="utf-8"))
    miss = 0
    for c in clips:
        for g in c["segs"]:
            notes = rv.resolve(W, g); miss += len(notes)
            al.align_seg(audio, W, g); g["resolve"] = notes
        c["total"] = round(sum(g["cut_e"] - g["cut_s"] for g in c["segs"]), 2)
    (j / "aligned.json").write_text(json.dumps({"clips": clips}, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [cs.format_clip(c["name"], [{"s": g["word_s"], "e": g["word_e"], "w1": g["w1"], "w2": g["w2"]} for g in c["segs"]])
             for c in clips]
    (j / "final.txt").write_text("\n\n".join(lines) + "\n", encoding="utf-8")
    print(f"{lec}/{sub}: {len(clips)} คลิป · {sum(len(c['segs']) for c in clips)} ท่อน · คำกำกับหาไม่เจอ {miss}")


def judge_prep(lec, subs=("d1", "d2", "d3")):
    """ตัวตัดสิน: รวมร่าง d1–d3 (final.txt หลัง post) เป็น candidates.md ใน <lec>/judge/ (เหมือน p4_judge.prep)"""
    import p4_judge as pj, score as sc
    base = PILOT / lec; j = base / "judge"; j.mkdir(exist_ok=True)
    for f in ("transcript.txt", "words_yt.json"):
        shutil.copy(base / f, j / f)
    W = json.loads((j / "words_yt.json").read_text(encoding="utf-8"))["words"]
    drafts = []
    for sub in subs:
        txt = (base / sub / "final.txt").read_text(encoding="utf-8")
        out, cur = [], None
        for ln in txt.splitlines():
            t = ln.strip()
            if t.startswith("คลิป"):
                cur = []; out.append(cur); continue
            if t and cur is not None:
                cur.append(t)
        drafts.append(list(zip(out, sc.load_pred(str(base / sub / "final.txt")))))
    G, U = pj.groups(drafts)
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
                lines.append(ln); lines.append(f"    ได้ยิน: {pj.heard(W, s, e)}")
        lines.append("")
    (j / "candidates.md").write_text(chr(10).join(lines), encoding="utf-8")
    ex = j / "examples"; ex.mkdir(exist_ok=True)
    for f in (base / "examples").glob("ex*_*"):
        if f.name.endswith(("_cutsheet.txt", "_digest.md")):
            shutil.copy(f, ex / f.name)
    print(f"judge: กลุ่ม {len(G)} · ร่าง " + "/".join(str(len(c)) for c in drafts))
    print(fill("_prompt_tpl_judge.txt", j))


if __name__ == "__main__":
    cmd, lec, *r = sys.argv[1:]
    if cmd == "prep": prep(lec)
    elif cmd == "post": post(lec, r[0])
    elif cmd == "prompt": print(fill("_prompt_tpl_v10b_s1.txt", PILOT / lec))
    elif cmd == "draft": draft(lec, r[0])
    elif cmd == "judge": judge_prep(lec)
