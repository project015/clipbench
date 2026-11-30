"""ทดสอบ score.py กับ L03 — พิมพ์แค่คะแนน ไม่พิมพ์ใบตัด (L03 เป็นข้อสอบ)"""
import json, random, subprocess, sys, tempfile, os
sys.stdout.reconfigure(encoding="utf-8")
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = json.load(open(os.path.join(R, "cutsheets.json"), encoding="utf-8"))
lec = next(l for l in d["lectures"] if l["id"] == "L03")
def run(clips, name):
    p = os.path.join(tempfile.gettempdir(), f"pred_{abs(hash(name))}.json")
    json.dump({"clips": [{"segments": [{"start": s, "end": e} for s, e in c]} for c in clips]}, open(p, "w", encoding="utf-8"))
    out = subprocess.run([sys.executable, os.path.join(R, "scripts", "score.py"), "--gt", os.path.join(R, "cutsheets.json"),
                          "--lecture", "L03", "--pred", p, "--json", p + ".r"], capture_output=True, text=True,
                         encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    r = json.load(open(p + ".r", encoding="utf-8")); os.remove(p); os.remove(p + ".r")
    print(f"{name:28s} overall {r['overall']:5.1f} · F1 {r['coverage_f1']} · clip {r['clip_match']} · boundary {r['boundary_within_2s']} · order {r['order']}")
    return r["overall"]
gt = [[(s["start"], s["end"]) for s in c["segments"]] for c in lec["clips"]]
run(gt, "ใบตัดของ Ponraphat")
random.seed(1); jit = [run([[(s + random.uniform(-4, 4), e + random.uniform(-4, 4)) for s, e in c] for c in gt], f"สุ่ม ±4 วิ seed{k}") for k in range(5)]
print(f"  เฉลี่ยสุ่ม ±4 วิ = {sum(jit)/len(jit):.1f}")
run([[(min(s for s, _ in c), max(e for _, e in c))] for c in gt], "ช่วงต่อเนื่อง 1 ช่วง/คลิป")
