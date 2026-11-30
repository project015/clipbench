#!/usr/bin/env python3
"""raw_emails/*.txt → cutsheets.json · พิมพ์เฉพาะตัวเลขรวม (ห้ามพิมพ์ใบตัดของ test)
Usage: python build_cutsheets.py
"""
import json, re, sys
from pathlib import Path
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_emails"
DUP = {"190d0dc0b66a2506": "190d0d887f2e858b", "19280d6e3231abda": "1926270ecad59bb8",
       "18f71cb01566f70a": "18f71c1d7fb66568"}          # ซ้ำ → เก็บตัวขวา (ตัวซ้ำถูกข้าม)
SKIP = {"18ed6ab576f8b409": "มีแค่สรุปเวลา ไม่มีใบตัด"}
REF = {"wNury7QVuhQ": "L01", "WTtH6ndsvNw": "L02", "lU5wli0HzhY": "L03", "tXqa3r9vRYg": "L12",
       "3GIugLohlUA": "L17", "q6-_ZITBZDs": "L19", "LSjUvu-n7ws": "L22"}

TIME = r"\d{1,2}(?:[.:]\d{1,2}){1,2}"
W = r"[^()]*\([^()]*\)[^()]*"   # คำกำกับที่มีวงเล็บซ้อน 1 ชั้น เช่น (อินนา(ตัวบท))
# ลองแบบเข้มก่อน → วงเล็บซ้อน → ไม่มีขีดคั่น ("1.24.59 (เพราะฉะนั้น) 1.25.12 (เอาไว้เลย)") ใช้แบบแรกที่จับเวลาได้ครบทุกตัวในบรรทัด
SEGS = [re.compile(rf"(?P<s>{TIME})\s*(?:\((?P<sw>[^)]*)\)?)?\s*[-–—]\s*(?P<e>{TIME})\s*(?:\((?P<ew>[^)]*)\)?)?"),
        re.compile(rf"(?P<s>{TIME})\s*\((?P<sw>{W})\)\s*[-–—]\s*(?P<e>{TIME})\s*(?:\((?P<ew>{W})\)?)?"),
        re.compile(rf"(?P<s>{TIME})\s*\((?P<sw>[^)]*)\)\s*(?P<e>{TIME})\s*(?:\((?P<ew>[^)]*)\)?)?")]
SEG = SEGS[0]


def find_segs(line):
    n = len(re.findall(TIME, line))
    for rx in SEGS:
        m = list(rx.finditer(line))
        if m and 2 * len(m) == n:
            return m
    return list(SEGS[0].finditer(line))
CLIP = re.compile(r"^\+?\s*คลิป(?:ที่)?\s*(\d+)")
YT = re.compile(r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/live/)([A-Za-z0-9_-]{11})")
WORK = re.compile(r"รวมเวลา[^\d]*(\d[\d,]*)\s*นาที")


def to_sec(t):
    p = [int(x) for x in re.split(r"[.:]", t)]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def parse(path):
    txt = path.read_text(encoding="utf-8")
    head, _, body = txt.partition("\n---\n")
    meta = dict(l.split(": ", 1) for l in head.splitlines() if ": " in l)
    yt = YT.search(body)
    wm = None
    m0 = re.search(r"รวมเวลา[^\n]*(?:\n[^\n]*)?", body)
    if m0:   # "262 นาที" · "4 ชั่วโมง 25 นาที = 265 นาที" → เอาตัวเลขหน้า "นาที" ตัวสุดท้าย
        nums = re.findall(r"(\d[\d,]*)\s*นาที", m0[0])
        hm = re.search(r"(\d+)\s*ชั่วโมง\s*(\d+)?", m0[0])
        wm = int(nums[-1].replace(",", "")) if nums else (int(hm[1]) * 60 + int(hm[2] or 0) if hm else None)
    clips, cur, notes_free = [], None, []
    for raw in body.splitlines():
        line = raw.strip()
        if not line or set(line) <= set("—-–+_ "):
            continue
        m = CLIP.match(line)
        if m:
            cur = {"clip_no": int(m[1]), "segments": [], "note": []}
            clips.append(cur)
            line = line[m.end():].strip(" :")
            if not line:
                continue
        segs = find_segs(line)
        if segs and cur is None:
            cur = {"clip_no": 1, "segments": [], "note": []}; clips.append(cur)
        for sm in segs:
            s, e = to_sec(sm["s"]), to_sec(sm["e"])
            cur["segments"].append({"start": s, "end": e, "start_label": sm["s"], "end_label": sm["e"],
                                    "first_word": (sm["sw"] or "").strip(), "last_word": (sm["ew"] or "").strip(),
                                    "duration": e - s})
        rest = SEG.sub("", line).strip(" +")
        if rest and not segs or (segs and rest and len(rest) > 2):
            if "รวมเวลา" in line or line.startswith("นาที") or line in ("เริ่มที่",) or YT.search(line) or line.startswith("ลิงก์"):
                continue
            (cur["note"] if cur else notes_free).append(rest if segs else line)
    for c in clips:
        c["note"] = " / ".join(c["note"]) if c["note"] else ""
    clips = [c for c in clips if c["segments"]]
    return {"gmail_message_id": meta.get("ID"), "email_date": meta.get("DATE"), "title": meta.get("SUBJECT", ""),
            "youtube_url": f"https://www.youtube.com/watch?v={yt[1]}" if yt else None, "video_id": yt[1] if yt else None,
            "work_minutes": wm, "note": " / ".join(notes_free), "clips": clips}


def main():
    files = sorted(RAW.glob("*.txt"))
    lecs, skipped = [], []
    for f in files:
        mid = f.stem
        if mid in SKIP: skipped.append((mid, SKIP[mid])); continue
        if mid in DUP: skipped.append((mid, f"ซ้ำกับ {DUP[mid]}")); continue
        lecs.append(parse(f))
    lecs.sort(key=lambda l: l["email_date"], reverse=True)   # ใหม่ → เก่า
    for i, l in enumerate(lecs, 1):
        l["id"] = f"L{i:02d}"
    # ตรวจรหัสที่ Ponraphat ใช้อ้างอิง
    for l in lecs:
        want = REF.get(l["video_id"])
        if want and want != l["id"]:
            print(f"⚠️ {l['video_id']} ได้ {l['id']} แต่ Ponraphat เรียก {want}")
    out = {"source": "Gmail sent subject:ตัดคลิปสั้น", "skipped": [{"gmail_message_id": a, "why": b} for a, b in skipped],
           "lectures": [{k: l[k] for k in ("id", "title", "youtube_url", "video_id", "gmail_message_id", "email_date",
                                            "work_minutes", "note", "clips")} for l in lecs]}
    (ROOT / "cutsheets.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    nc = sum(len(l["clips"]) for l in lecs); ns = sum(len(c["segments"]) for l in lecs for c in l["clips"])
    print(f"ไฟล์ {len(files)} · ข้าม {len(skipped)} · บรรยาย {len(lecs)} · คลิป {nc} · ท่อน {ns}")
    for l in lecs:
        secs = sum(s["duration"] for c in l["clips"] for s in c["segments"])
        neg = sum(1 for c in l["clips"] for s in c["segments"] if s["duration"] <= 0)
        print(f"{l['id']} {l['video_id'] or '—'} คลิป {len(l['clips'])} ท่อน {sum(len(c['segments']) for c in l['clips'])} "
              f"รวม {secs} วิ งาน {l['work_minutes']} นาที{' ⚠️ท่อนยาว≤0: '+str(neg) if neg else ''}")


if __name__ == "__main__":
    main()
