"""พิมพ์คำพูดช่วงเวลาหนึ่งแบบละเอียด (บรรทัดละ ~3 วิ) ไว้ย้อนดูว่าคำชี้/คำเชื่อมหมายถึงอะไร
ใช้: python show.py WORDS.json 27.00 28.10 [--step 3]
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from tc import parse_tc

ap = argparse.ArgumentParser()
ap.add_argument("words"); ap.add_argument("start"); ap.add_argument("end")
ap.add_argument("--step", type=float, default=3.0)
a = ap.parse_args()
s0, e0 = parse_tc(a.start), parse_tc(a.end)
W = [w for w in json.load(open(a.words, encoding="utf-8"))["words"] if s0 <= w["s"] <= e0]
line, t0 = [], None
for w in W:
    if t0 is None:
        t0 = w["s"]
    line.append(w["w"])
    if w["s"] - t0 >= a.step:
        m, s = divmod(t0, 60); h, m = divmod(m, 60)
        print(f"{int(h)}:{int(m):02d}:{s:05.2f}  {''.join(line)}")
        line, t0 = [], None
if line:
    m, s = divmod(t0, 60); h, m = divmod(m, 60)
    print(f"{int(h)}:{int(m):02d}:{s:05.2f}  {''.join(line)}")
