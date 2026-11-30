#!/usr/bin/env python3
"""เตรียม "ห่อข้อมูล" ต่อบรรยายให้ผู้วิเคราะห์อ่าน (ขั้น 3) — เฉพาะ train
Usage: python pack.py [--only L01]
ผล: lectures/Lxx/pack.md = ทุกคลิป ทุกท่อน (คำที่ได้ยินจริง) + ทุกรอยต่อ (สิ่งที่ตัดทิ้ง/บริบทเดิม + เสียงที่จุดตัด)
     + ช่วงต้นฉบับที่ไม่ถูกใช้เลย (≥60 วิ)
"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skill" / "scripts"))
from tc import fmt_dot, fmt_len

CTX = 15.0


def text(W, t0, t1):
    return "".join(w["w"] for w in W if t0 <= w["s"] < t1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--only"); a = ap.parse_args()
    data = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
    train = set(json.loads((ROOT / "split.json").read_text(encoding="utf-8"))["train"])
    for lec in data["lectures"]:
        if lec["id"] not in train or (a.only and lec["id"] not in a.only.split(",")):
            continue
        d = ROOT / "lectures" / lec["id"]
        if not (d / "aligned.json").exists():
            continue
        W = json.loads((d / "words_yt.json").read_text(encoding="utf-8"))["words"]
        al = json.loads((d / "aligned.json").read_text(encoding="utf-8"))
        dur = W[-1]["s"] if W else 0
        L = [f"# {lec['id']} · {lec['title']}", f"{lec['youtube_url']} · ยาว {fmt_len(dur)} · เวลาทำงาน {lec['work_minutes']} นาที", ""]
        used = []
        for c in al["clips"]:
            segs = c["segments"]
            tot = sum(s["duration"] for s in segs)
            L.append(f"## คลิป {c['clip_no']} — {len(segs)} ท่อน · {fmt_len(tot)}")
            note = next((x["note"] for x in lec["clips"] if x["clip_no"] == c["clip_no"]), "")
            if note: L.append(f"หมายเหตุในเมล: {note}")
            s0 = segs[0]
            L.append(f"- ก่อนท่อนแรกในต้นฉบับ ({CTX:.0f} วิ): …{text(W, s0['start'] - CTX, s0['start'])}")
            for i, s in enumerate(segs, 1):
                used.append((s["start"], s["end"]))
                fl = "" if s["found_start"] and s["found_end"] else " ⚠️หาคำกำกับไม่เจอ" + ("(หัว)" if not s["found_start"] else "") + ("(ท้าย)" if not s["found_end"] else "")
                L.append(f"### ท่อน {i}: {s['start_label']} ({s['first_word']}) - {s['end_label']} ({s['last_word']}) · {s['duration']} วิ{fl}")
                L.append(f"ได้ยิน: {text(W, s['start'] - 0.3, s['end'] + 0.8)}")
                if i < len(segs):
                    n = segs[i]
                    jump = n["start"] - s["end"]
                    L.append(f"#### รอยต่อ {i}→{i+1} · กระโดด {jump:+d} วิ · เงียบหลังท้าย {s['pause_after']} วิ · เงียบก่อนหัวถัดไป {n['pause_before']} วิ"
                             f" · ท้ายตัด{'ตรงช่วงหยุด' if s['end_in_pause'] else 'กลางคำพูด'} · หัวถัดไปตัด{'ตรงช่วงหยุด' if n['start_in_pause'] else 'กลางคำพูด'}"
                             f" · ความเร็วพูด ก่อน/หลัง {s['rate_after_end']}/{n['rate_before_start']} คำ/วิ · ระดับเสียง ท้าย {s['level_tail_db']} dB หัว {n['level_head_db']} dB (เทียบยอด)")
                    if 0 < jump <= 90:
                        L.append(f"ส่วนที่ตัดทิ้ง ({jump} วิ): {text(W, s['end'] + 0.8, n['start'] - 0.3)}")
                    else:
                        L.append(f"ต้นฉบับพูดต่อจากท้ายท่อน {i} ({CTX:.0f} วิ): {text(W, s['end'] + 0.8, s['end'] + CTX)}")
                        L.append(f"ต้นฉบับก่อนหัวท่อน {i+1} ({CTX:.0f} วิ): …{text(W, n['start'] - CTX, n['start'] - 0.3)}")
            sl = segs[-1]
            L.append(f"- หลังท่อนสุดท้ายในต้นฉบับ ({CTX:.0f} วิ): {text(W, sl['end'] + 0.8, sl['end'] + CTX)}…")
            L.append("")
        # ช่วงไม่ถูกใช้
        u = []
        for s, e in sorted(used):
            if u and s <= u[-1][1] + 5: u[-1][1] = max(u[-1][1], e)
            else: u.append([s, e])
        gaps, prev = [], 0
        for s, e in u + [[dur, dur]]:
            if s - prev >= 60: gaps.append((prev, s))
            prev = max(prev, e)
        L.append(f"## ช่วงต้นฉบับที่ไม่ถูกใช้เลย (≥60 วิ) — ใช้ไป {fmt_len(sum(e-s for s,e in u))} จาก {fmt_len(dur)}")
        for s, e in gaps:
            L.append(f"- {fmt_dot(s)}–{fmt_dot(e)} ({fmt_len(e-s)}): {text(W, s, s + 25)}… (อ่านเต็มใน transcript.txt)")
        (d / "pack.md").write_text("\n".join(L) + "\n", encoding="utf-8")
        print(lec["id"], "pack.md", len(L), "บรรทัด")


if __name__ == "__main__":
    main()
