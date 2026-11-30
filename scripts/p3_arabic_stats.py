"""เฟส 3 ข้อ 5: สถิติ train (ไม่รวม dev) ว่า Ponraphat ทำอย่างไรกับช่องเสียงพูดไม่มีคำบรรยาย (ตัวบทอาหรับ) ที่อยู่ก่อนท่อน"""
import json, collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import p3lib as P
ROOT = P.ROOT
sp = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))
DEV = ["L07", "L04", "L11", "L18"]
cs = {l["id"]: l for l in json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))["lectures"]}
cnt = collections.Counter(); bypos = collections.defaultdict(collections.Counter); bylen = collections.defaultdict(collections.Counter)
ex = []
for lid in sp["train"]:
    if lid in DEV or not (ROOT / "lectures" / lid / "caption_gaps.json").exists():
        continue
    gaps = P.speech_gaps(lid)
    for c in cs[lid]["clips"]:
        sg = c["segments"]; n = len(sg)
        for k, s in enumerate(sg):
            pos = "first" if k == 0 else ("last" if k == n - 1 else "mid")
            for g in gaps:
                kind = None
                if g["gs"] - 1.5 <= s["start"] <= g["ge"] - 0.5 and s["end"] > g["ge"]:
                    kind = "pair"
                elif g["ge"] - 0.5 < s["start"] <= g["ge"] + 3.0:
                    kind = "trans_only"
                elif s["start"] < g["gs"] - 1.5 and s["end"] > g["ge"] + 1:
                    kind = "inside"
                if kind:
                    cnt[kind] += 1; bypos[pos][kind] += 1
                    bylen["<6s" if g["len"] < 6 else "6-12s" if g["len"] < 12 else ">=12s"][kind] += 1
                    if len(ex) < 12 and kind != "inside": ex.append((lid, c["clip_no"], k + 1, kind, g["len"], s["first_word"], g["next"]))
print("รวม", dict(cnt))
for p, v in bypos.items(): print(" ตำแหน่ง", p, dict(v))
for p, v in sorted(bylen.items()): print(" ยาว", p, dict(v))
for e in ex: print(e)

# คำนำก่อนช่อง (10 คำ) แยกตามชนิด
print("--- คำก่อนช่อง")
for lid in sp["train"]:
    if lid in DEV or not (ROOT / "lectures" / lid / "caption_gaps.json").exists(): continue
    W = P.words(lid)
    for c in cs[lid]["clips"]:
        for k, s in enumerate(c["segments"]):
            if k == 0: continue
            for g in P.speech_gaps(lid):
                kind = "pair" if g["gs"] - 1.5 <= s["start"] <= g["ge"] - 0.5 and s["end"] > g["ge"] else ("trans" if g["ge"] - 0.5 < s["start"] <= g["ge"] + 3.0 else None)
                if kind:
                    prev = c["segments"][k - 1]
                    print(kind, lid, c["clip_no"], k + 1, "len", g["len"], "| ก่อนช่อง:", "".join(w["w"] for w in W[max(0, g["i"] - 12):g["i"] + 1]), "| ท่อนก่อนจบ", prev["end"], "ห่างช่อง", round(g["gs"] - prev["end"]))
