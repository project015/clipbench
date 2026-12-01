"""ดูเวลารายคำ + แถบพลังงานเสียง ช่วงสั้นๆ (ใช้เลือกจุดตัดเอง)
ใช้: python env.py AUDIO WORDS.json 42.00 42.10
  บรรทัดคำ: เวลาเริ่ม คำ · แถบ: ทุก 40 ms  # = มีเสียง  . = เงียบ (เกณฑ์ปรับตามพื้นเสียงช่วงนั้น)
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from tc import parse_tc
import audio as au
a, wf, s0, e0 = sys.argv[1], sys.argv[2], parse_tc(sys.argv[3]), parse_tc(sys.argv[4])
W = [w for w in json.load(open(wf, encoding="utf-8"))["words"] if s0 <= w["s"] <= e0]
print("  ".join(f"{w['s']:.2f} {w['w']}" for w in W))
E = au.Env(a, s0, e0 - s0)
print(f"เกณฑ์เงียบ {E.thr:.0f} dB · พื้น {E.floor:.0f} · ยอด {E.peak:.0f}")
row = ""
for k in range(0, len(E.db), 4):
    if k % 100 == 0:
        if row: print(row)
        row = f"{E.t(k):8.2f} "
    row += "#" if E.db[k] >= E.thr else "."
print(row)
