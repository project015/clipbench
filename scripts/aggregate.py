#!/usr/bin/env python3
"""รวมสถิติจาก train เท่านั้น: cutsheets.json (เวลาในใบ) + lectures/*/aligned.json (เสียง) + analysis/*.labels.json (ป้าย)
Usage: python aggregate.py   → stats.json + stats.md
"""
import json, math, statistics as st, sys
from collections import Counter
from pathlib import Path
for _s in (sys.stdout,):
    _s.reconfigure(encoding="utf-8")
ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "cutsheets.json").read_text(encoding="utf-8"))
train = json.loads((ROOT / "split.json").read_text(encoding="utf-8"))["train"]
LEC = [l for l in data["lectures"] if l["id"] in train]          # 🔴 test ไม่ถูกอ่าน


def q(xs, ps=(10, 25, 50, 75, 90)):
    xs = sorted(xs)
    if not xs: return {}
    out = {f"p{p}": round(xs[min(len(xs) - 1, int(round(p / 100 * (len(xs) - 1))))], 2) for p in ps}
    out.update(n=len(xs), mean=round(st.mean(xs), 2), min=round(xs[0], 2), max=round(xs[-1], 2))
    return out


def pct(c, n): return round(100 * c / n, 1) if n else None


S = {"lectures": len(LEC), "lecture_ids": [l["id"] for l in LEC]}
clips = [(l, c) for l in LEC for c in l["clips"]]
segs = [s for _, c in clips for s in c["segments"]]
S["n_clips"], S["n_segments"] = len(clips), len(segs)
S["clip_seconds"] = q([sum(s["duration"] for s in c["segments"]) for _, c in clips])
S["segments_per_clip"] = q([len(c["segments"]) for _, c in clips])
S["segment_seconds"] = q([s["duration"] for s in segs])
S["segment_len_buckets"] = {k: pct(v, len(segs)) for k, v in Counter(
    "1-3" if s["duration"] <= 3 else "4-10" if s["duration"] <= 10 else "11-30" if s["duration"] <= 30
    else "31-60" if s["duration"] <= 60 else "61-120" if s["duration"] <= 120 else ">120" for s in segs).items()}
jumps, back, single = [], [], 0
for _, c in clips:
    ss = c["segments"]
    if len(ss) == 1: single += 1
    nb = 0
    for a, b in zip(ss, ss[1:]):
        j = b["start"] - a["end"]; jumps.append(j)
        if j < 0: nb += 1
    back.append(nb)
S["single_segment_clips_pct"] = pct(single, len(clips))
S["backward_jumps_per_clip"] = q(back)
S["clips_with_backward_jump_pct"] = pct(sum(1 for b in back if b), len(clips))
S["jump_seconds"] = q(jumps)
S["jump_abs_buckets"] = {k: pct(v, len(jumps)) for k, v in Counter(
    "≤1" if abs(j) <= 1 else "2-10" if abs(j) <= 10 else "11-60" if abs(j) <= 60 else "61-300" if abs(j) <= 300
    else "301-1800" if abs(j) <= 1800 else ">1800" for j in jumps).items()}
S["backward_jump_pct_of_joints"] = pct(sum(1 for j in jumps if j < 0), len(jumps))
S["source_span_seconds"] = q([max(s["end"] for s in c["segments"]) - min(s["start"] for s in c["segments"]) for _, c in clips])
S["work_minutes_per_output_minute"] = q([l["work_minutes"] / (sum(s["duration"] for c in l["clips"] for s in c["segments"]) / 60)
                                         for l in LEC if l["work_minutes"]])
# ปิดด้วยท่อนที่อยู่ก่อนท่อนเปิดในต้นฉบับ / ท่อนเปิดไม่ใช่ท่อนที่เร็วที่สุด
S["opening_not_earliest_pct"] = pct(sum(1 for _, c in clips if len(c["segments"]) > 1 and c["segments"][0]["start"] != min(s["start"] for s in c["segments"])),
                                    sum(1 for _, c in clips if len(c["segments"]) > 1))
S["closing_not_latest_pct"] = pct(sum(1 for _, c in clips if len(c["segments"]) > 1 and c["segments"][-1]["end"] != max(s["end"] for s in c["segments"])),
                                  sum(1 for _, c in clips if len(c["segments"]) > 1))

# ---- เสียง ----
A = []
for l in LEC:
    p = ROOT / "lectures" / l["id"] / "aligned.json"
    if p.exists():
        A += [(l["id"], c["clip_no"], i, s) for c in json.loads(p.read_text(encoding="utf-8"))["clips"] for i, s in enumerate(c["segments"], 1)]
S["audio_lectures"] = sorted({x[0] for x in A})
S["audio_segments"] = len(A)
fs = [x for x in A if x[3]["found_start"]]; fe = [x for x in A if x[3]["found_end"]]
S["found_start_pct"], S["found_end_pct"] = pct(len(fs), len(A)), pct(len(fe), len(A))
S["found_both_pct"] = pct(sum(1 for x in A if x[3]["found_start"] and x[3]["found_end"]), len(A))
S["found_via_whisper"] = sum(1 for x in A if x[3]["source"] != "youtube")
S["start_in_pause_pct"] = pct(sum(1 for x in fs if x[3]["start_in_pause"]), len(fs))
S["end_in_pause_pct"] = pct(sum(1 for x in fe if x[3]["end_in_pause"]), len(fe))
S["pause_before_start"] = q([x[3]["pause_before"] for x in fs])
S["pause_after_end"] = q([x[3]["pause_after"] for x in fe])
S["start_label_eq_word_start_pct"] = pct(sum(1 for x in fs if abs(x[3]["start"] - math.floor(x[3]["real_start"])) <= 0), len(fs))
S["start_label_within1_pct"] = pct(sum(1 for x in fs if abs(x[3]["start"] - x[3]["real_start"]) <= 1.5), len(fs))
S["end_label_eq_word_end_pct"] = pct(sum(1 for x in fe if x[3]["end"] == math.floor(x[3]["real_end"])), len(fe))
S["end_label_within1_pct"] = pct(sum(1 for x in fe if abs(x[3]["end"] - x[3]["real_end"]) <= 1.5), len(fe))
S["level_head_db"] = q([x[3]["level_head_db"] for x in fs if x[3]["level_head_db"] is not None])
S["level_tail_db"] = q([x[3]["level_tail_db"] for x in fe if x[3]["level_tail_db"] is not None])
S["rate_around_cuts"] = q([x[3]["rate_before_start"] for x in A] + [x[3]["rate_after_end"] for x in A])
S["not_found_examples"] = [f"{x[0]} คลิป {x[1]} ท่อน {x[2]} ({x[3]['start_label']} '{x[3]['first_word']}' / {x[3]['end_label']} '{x[3]['last_word']}')"
                           for x in A if not (x[3]["found_start"] and x[3]["found_end"])][:40]

# ---- ป้าย ----
LB = []
for l in LEC:
    p = ROOT / "analysis" / f"{l['id']}.labels.json"
    if p.exists():
        LB.append(json.loads(p.read_text(encoding="utf-8")))
S["labelled_lectures"] = [x["id"] for x in LB]
cl = [c for x in LB for c in x["clips"]]
jt = [j for c in cl for j in c.get("joints", [])]
sg = [s for c in cl for s in c.get("segments", [])]
cnt = lambda it: {k: pct(v, sum(Counter(it).values())) for k, v in Counter(it).most_common()}
S["opening_type"] = cnt([c["opening"]["type"] for c in cl if c.get("opening")])
S["opening_from"] = cnt([c["opening"].get("from") for c in cl if c.get("opening")])
S["closing_type"] = cnt([c["closing"]["type"] for c in cl if c.get("closing")])
S["closing_from"] = cnt([c["closing"].get("from") for c in cl if c.get("closing")])
S["segment_function"] = cnt([s["function"] for s in sg])
S["drop_reason"] = cnt([r for j in jt for r in (j.get("drop_reason") or [])])
S["joint_relation"] = cnt([j.get("relation") for j in jt])
dx = [j["deixis"] for j in jt if j.get("deixis") and j["deixis"].get("word")]
S["deixis_joints_pct"] = pct(len(dx), len(jt))
S["deixis_same_referent_pct"] = pct(sum(1 for d in dx if d.get("same_referent") is True), len(dx))
S["deixis_changed"] = [f"{x['id']} {d.get('word')}: {d.get('note','')}" for x in LB for c in x["clips"] for j in c.get("joints", [])
                       for d in [j.get("deixis") or {}] if d.get("same_referent") is False][:30]
S["arabic"] = cnt([j.get("arabic") for j in jt])
S["unused_reason"] = cnt([u["reason"] for x in LB for u in x.get("unused", [])])
S["n_labelled_clips"], S["n_labelled_joints"] = len(cl), len(jt)
(ROOT / "stats.json").write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: v for k, v in S.items() if k not in ("not_found_examples", "deixis_changed")}, ensure_ascii=False, indent=0)[:6000])
