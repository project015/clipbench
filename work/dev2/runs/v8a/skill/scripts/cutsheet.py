"""อ่าน/เขียนใบตัดในรูปแบบของ Ponraphat — ห้ามเปลี่ยนรูปแบบเอง

รูปแบบ (ทุกตัวอักษร):
คลิป 1
3.27 (บ้านเรา) - 3.42 (ต่างหากหรอก)
+ 3.45 (คนๆหนึ่ง) - 4.08 (มุมหนึ่ง)

อ่านได้ทั้ง '-' '–' ':' และแบบบรรทัดเดียว 13.25(ทีนี้คนที่)-13.32 + 1.07.43(ไปตรวจ)-1.08.15
"""
import re, sys, os
sys.path.insert(0, os.path.dirname(__file__))
from tc import parse_tc, fmt_dot, fmt_len

TC = r"(\d+(?:[.:]\d{1,2}){1,2})"
SEG = re.compile(TC + r"\s*(?:\(([^)]*)\))?\s*[-–—]\s*" + TC + r"\s*(?:\(([^)]*)\))?")

def parse(text):
    """คืน [{'name': 'คลิป 1', 'segs': [{'s':sec,'e':sec,'w1':..,'w2':..,'s_raw':..,'e_raw':..}]}]"""
    clips, cur = [], None
    for line in text.splitlines():
        line = line.strip()
        if not line: continue
        m = re.match(r"^(คลิป\s*\d+)\s*[:：]?\s*(.*)$", line)
        if m:
            cur = {"name": m[1].replace("คลิป", "คลิป ").replace("  ", " ").strip(), "segs": []}
            clips.append(cur); line = m[2]
            if not line: continue
        if cur is None:
            cur = {"name": "คลิป 1", "segs": []}; clips.append(cur)
        for sm in SEG.finditer(line):
            cur["segs"].append({"s": parse_tc(sm[1]), "e": parse_tc(sm[3]), "w1": (sm[2] or "").strip(),
                                "w2": (sm[4] or "").strip(), "s_raw": sm[1], "e_raw": sm[3]})
    return clips

def fmt_seg(s, e, w1, w2):
    return f"{fmt_dot(s)} ({w1}) - {fmt_dot(e)} ({w2})"

def format_clip(name, segs):
    out = [name]
    for i, g in enumerate(segs):
        out.append(("+ " if i else "") + fmt_seg(g["s"], g["e"], g["w1"], g["w2"]))
    return "\n".join(out)

def total_len(segs):
    return sum(max(0, g["e"] - g["s"]) for g in segs)

if __name__ == "__main__":
    # python cutsheet.py SHEET.txt            → พิมพ์ใบตัดในรูปแบบมาตรฐาน + ความยาวตามใบ
    # python cutsheet.py --from aligned.json  → เขียนใบตัดจากผล align (เวลาหัว = วินาทีที่คำแรกเริ่ม · เวลาท้าย = วินาทีที่คำท้ายจบ — ตรงกับใบจริง 7/8 ท่อนของ Why Islam? คลิป 4)
    import json
    if sys.argv[1] == "--from":
        d = json.load(open(sys.argv[2], encoding="utf-8"))
        for c in d["clips"]:
            segs = [{"s": g["word_s"], "e": g["word_e"], "w1": g["w1"], "w2": g["w2"]} for g in c["segs"]]
            print(format_clip(c["name"], segs))
            print(f"  [{len(segs)} ท่อน · ~{fmt_len(c.get('total', total_len(segs)))} จากจุดตัดละเอียด]\n")
        sys.exit()
    clips = parse(open(sys.argv[1], encoding="utf-8").read())
    for c in clips:
        print(format_clip(c["name"], c["segs"]))
        print(f"  [{len(c['segs'])} ท่อน · ~{fmt_len(total_len(c['segs']))} ตามเวลาในใบ]\n")
