"""2C: อ่านผลฟังจาก review.html (ไฟล์ JSON ที่กด "ส่งออกผล") → สรุปสถิติ + เก็บคลิปที่ "โพสต์ได้" เป็นตัวอย่าง
  python work/pilot/ingest_review.py review_2026-12-02.json [--dry]
ตัวอย่างใหม่เขียนลง work/examples/<lec>_clipN.md (ใบตัด + ชื่อบรรยาย + เหตุผล) — ไม่แตะ skill/ ของเพื่อน
🔴 คลิปจากบรรยาย test (L03 L12 L17 L19 L22) และกลุ่ม issue #7 #8 ไม่ถูกเก็บเป็นตัวอย่าง แม้ได้ "โพสต์ได้" (กันปนข้อสอบรอบหน้า)
"""
import json, re, sys
from collections import Counter
from pathlib import Path

P = Path(__file__).resolve().parent
ROOT = P.parents[1]
TEST = set(json.loads((ROOT / "split.json").read_text(encoding="utf-8"))["test"])
LABEL = {"post": "โพสต์ได้", "minor": "แก้นิดหน่อย", "bad": "ใช้ไม่ได้", "": "ยังไม่ให้คะแนน"}


def is_test(it):
    return bool(set(re.findall(r"L\d\d", it["id"] + it.get("title", "") + it.get("file", ""))) & TEST) or "issue #" in it.get("group", "")


def main(path, dry=False):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    items = d["items"]
    print(f"ผลฟัง {path} · {len(items)} คลิป\n")
    for g in dict.fromkeys(i["group"] for i in items):
        grp = [i for i in items if i["group"] == g]
        c = Counter(i.get("rating", "") for i in grp)
        print(f"## {g} ({len(grp)} คลิป)")
        print("  " + " · ".join(f"{LABEL[k]} {c[k]}" for k in ("post", "minor", "bad", "") if c[k]))
        rs = Counter(r for i in grp for r in i.get("reasons", []))
        if rs:
            print("  เหตุผล: " + " · ".join(f"{r} {n}" for r, n in rs.most_common()))
        for i in grp:
            if i.get("text"):
                print(f"  - {i['title']}: {i['text']}")
    ok = [i for i in items if i.get("rating") == "post" and not is_test(i)]
    skipped = [i for i in items if i.get("rating") == "post" and is_test(i)]
    print(f"\nเก็บเป็นตัวอย่าง {len(ok)} คลิป · ข้าม (มาจาก test) {len(skipped)} คลิป")
    if dry:
        return
    ex = ROOT / "work" / "examples"; ex.mkdir(exist_ok=True)
    for i in ok:
        lec, n = re.match(r"(\w+?)_clip(\d+)", i["id"]).groups()
        meta = {c["n"]: c for c in json.loads((P / lec / "clips" / "clips.json").read_text(encoding="utf-8"))}
        title = (P / lec / "title.txt").read_text(encoding="utf-8").strip() if (P / lec / "title.txt").exists() else lec
        md = f"# ตัวอย่างที่ Ponraphat ให้ \"โพสต์ได้\" · {title} · {i['title']}\n\n```\n{meta[int(n)]['sheet']}\n```\n"
        (ex / f"{lec}_clip{n}.md").write_text(md, encoding="utf-8")
        print("  +", ex.name + "/" + f"{lec}_clip{n}.md")


if __name__ == "__main__":
    main(sys.argv[1], "--dry" in sys.argv)
