#!/usr/bin/env python3
"""เฟส 4 ข้อ C: เทียบบทถอด YouTube (words_yt) กับ Typhoon (words_ty) ต่อบรรยาย (train/dev เท่านั้น)
Usage: python tx_compare.py L07 [L11 …]
วัด 3 อย่าง
  cue   = คำกำกับหัว/ท้ายท่อนในใบจริงของ Ponraphat (first_word/last_word) หาเจอตรงตัวในบทถอดภายใน ±15 วิ ของเวลาป้ายกี่ %
          (ใบตัดเขียนจากการฟัง → บทถอดที่ตรงกับหูมากกว่าจะหาเจอมากกว่า)
  gap   = ช่วงที่ซับ YouTube ไม่มีคำ (caption_gaps.json · มักเป็นอาหรับ · เฉพาะช่วงที่มีเสียงพูด speech ≥ 0.3)
          มีคำที่ "เริ่ม" ในช่วงนั้นกี่ % (ใช้เวลาเริ่มคำ เพราะเวลาจบคำของซับ YouTube ยืดถึงคำถัดไปเสมอ)
  near  = เวลาคำที่หาเจอ ห่างจากเวลาป้ายของ Ponraphat (วินาทีเต็ม) มัธยฐานกี่วิ
"""
import json, re, sys
from pathlib import Path
from statistics import median
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skill" / "scripts")); sys.path.insert(0, str(ROOT / "scripts"))
import tc  # noqa
import align as al

SPLIT = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))


def words(lid, kind):
    return json.loads((ROOT / "lectures" / lid / f"words_{kind}.json").read_text(encoding="utf-8"))["words"]


def find(W, cue, t, side):
    c = al.norm(cue)
    if not c:
        return None
    idx = [i for i, w in enumerate(W) if t - 15 <= w["s"] <= t + 15]
    s, own = "", []
    for i in idx:
        n = al.norm(W[i]["w"]); s += n; own += [i] * len(n)
    best = None
    for m in re.finditer(re.escape(c), s):
        i = own[m.start()] if side == "s" else own[m.end() - 1]
        tt = W[i]["s"] if side == "s" else W[i]["e"]
        if best is None or abs(tt - t) < abs(best - t):
            best = tt
    return best


for lid in sys.argv[1:]:
    assert lid not in SPLIT["test"], "ห้ามใช้กับ test"
    lec = next(l for l in json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))["lectures"] if l["id"] == lid)
    gaps = json.loads((ROOT / "lectures" / lid / "caption_gaps.json").read_text(encoding="utf-8"))
    row = [lid]
    for kind in ("yt", "ty"):
        W = words(lid, kind)
        hit, n, dist = 0, 0, []
        for c in lec["clips"]:
            for g in c["segments"]:
                for cue, t, side in ((g["first_word"], g["start"], "s"), (g["last_word"], g["end"], "e")):
                    n += 1
                    r = find(W, cue, t, side)
                    if r is not None:
                        hit += 1; dist.append(abs(r - t))
        sp = [gp for gp in gaps if gp.get("speech", 0) >= 0.3]
        has = sum(1 for gp in sp if any(gp["gs"] + 0.2 <= w["s"] < gp["ge"] - 0.2 for w in W))
        row.append(f"{kind}: cue {hit}/{n} ({100 * hit / n:.0f}%) · near {median(dist) if dist else 0:.2f}s · gap {has}/{len(sp)} · {len(W)} คำ")
    print(" | ".join(row))
