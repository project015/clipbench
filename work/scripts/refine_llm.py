"""1C แบบ 2: ตัวเกลาจุดตัดด้วย LLM
  prep  RUN [JOB…]   → work/llm/<RUN>_<JOB>/input.md (ทุกหัว/ท้ายท่อน: วลีในระยะ ±20 วิ มีรหัส · ไม่มีชื่อบรรยาย ไม่มีเฉลย)
                       + _key.json (รหัสวลี → เวลา · สำหรับ apply เท่านั้น)
  apply RUN [JOB…]   อ่าน work/llm/<RUN>_<JOB>/answer.json → <job>/refined_llm.json
  score RUN…         เทียบก่อน/หลัง (ผลต่างจับคู่ + CI)
  oracle LID…        สร้างงาน oracle: ใบจริงขยับสุ่ม ±5 วิ (seed 0) → work/llm/oracle_<LID>/ (ไม่ใส่คำถามของคลิป เพราะมาจากเฉลย)
วลี = ตัดที่ช่องเงียบ ≥0.2 วิ (เสียงจริง) · ก่อนคำเชื่อม (เพราะ แต่ ถ้า …) · หลังคำลงท้าย (ครับ นะ มั้ย …)
"""
import json, math, random, re, sys
from pathlib import Path
import wlib, refine_py as rp

OUT = wlib.ROOT / "work" / "llm"
CONN = {"เพราะ", "แต่", "และ", "แล้ว", "ถ้า", "คือ", "ทีนี้", "อัน", "เวลา", "ใคร", "ทำไม"}
PART = {"ครับ", "นะ", "มั้ย", "ไง", "แหละ", "อ่ะ", "อ่า", "อ", "เนี่ย", "ล่ะ"}
WIN = 20.0


def fmt(t):
    t = int(t); h, m, s = t // 3600, t % 3600 // 60, t % 60
    return f"{h}.{m:02d}.{s:02d}" if h else f"{m}.{s:02d}"


_G = {}


def gap_pauses(lid, W, audio=None):
    """ช่องเงียบเฉพาะระหว่างคำ i-1 กับ i (ไม่ล้นไปคำข้างเคียง)"""
    if lid not in _G:
        import env_cache as ec, numpy as np
        A = ec.Pauses(lid, audio)
        _G[lid] = np.array([0.0] + [A.quiet_run(W[i]["s"], back=min(0.8, max(0.05, (W[i]["s"] - W[i - 1]["s"]) * 0.6)), fwd=0.08)
                                    for i in range(1, len(W))])
    return _G[lid]


def phrase_starts(W, P, min_len=2.0):
    """index คำที่เป็นต้นวลี · วลีสั้นกว่า min_len วิ รวมกับวลีถัดไป (ยกเว้นมีช่องเงียบ ≥0.5)"""
    st = [0]
    for i in range(1, len(W)):
        if P[i] >= 0.2 or W[i]["w"] in CONN or W[i - 1]["w"] in PART:
            if W[i]["s"] - W[st[-1]]["s"] >= min_len or P[i] >= 0.5:
                st.append(i)
    return st


def questions(job):
    q = {}
    p = Path(job) / "notes.md"
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            m = re.match(r"\|\s*(\d+)\s*\|([^|]*)\|([^|]*)\|", line)
            if m:
                q[int(m.group(1))] = (m.group(2).strip(), m.group(3).strip())
    return q


def block(W, P, starts, t, side, cur_idx, tag, key):
    """รายการวลีในระยะ ±WIN รอบ t · คืนข้อความ และเติม key[รหัส] = เวลา"""
    lo = rp.nearest(W, t - WIN, "s"); hi = rp.nearest(W, t + WIN, "s")
    sts = [i for i in starts if lo <= i <= hi]
    if cur_idx not in sts:              # ให้ "เก็บไว้ตามเดิม" เลือกได้เสมอ
        sts = sorted(sts + [cur_idx])
    lines = []
    for k, i in enumerate(sts):
        j = sts[k + 1] - 1 if k + 1 < len(sts) else min(len(W) - 1, hi)
        rid = f"{tag}{k + 1}"
        text = "".join(w["w"] for w in W[i:j + 1])
        mark = ""
        if side == "s" and i == cur_idx:
            mark = "  ◀ หัวท่อนตอนนี้"
        if side == "e" and i <= cur_idx <= j:
            mark = "  ◀ ท้ายท่อนตอนนี้จบที่คำ \"" + W[cur_idx]["w"] + "\""
        key[rid] = {"s": W[i]["s"], "e": W[j]["e"]}
        lines.append(f"- {rid} [{fmt(W[i]['s'])}] (เงียบก่อน {P[i]:.1f}s) {text}{mark}")
    if side == "e":                      # ท้ายเดิมอาจอยู่กลางวลี → ให้เลือก "=" ได้
        key[f"{tag}="] = {"e": W[cur_idx]["e"]}
    return "\n".join(lines)


def build(clips, W, P, qmap, title):
    starts = phrase_starts(W, P)
    key = {}; parts = [title]
    for ci, c in enumerate(clips, 1):
        name, q = qmap.get(ci, ("", ""))
        parts.append(f"\n## คลิป {ci}" + (f" — {name} · คำถามที่ตอบ: {q}" if name else ""))
        for si, (s, e) in enumerate(c, 1):
            i0 = rp.first_at(W, s); j0 = rp.last_at(W, e)
            body = "".join(w["w"] for w in W[i0:j0 + 1])
            body = body if len(body) < 260 else body[:120] + " … " + body[-120:]
            parts.append(f"\n### c{ci}s{si}  ({fmt(s)}–{fmt(e)} · {e - s:.0f} วิ) เนื้อท่อน: {body}")
            parts.append(f"หัว (เลือกรหัสวลีที่จะเป็นคำแรกของท่อน):\n" + block(W, P, starts, W[i0]["s"], "s", i0, f"c{ci}s{si}h", key))
            parts.append(f"ท้าย (เลือกรหัสวลีที่จะเป็นวลีสุดท้ายของท่อน · หรือ c{ci}s{si}t= = จบตรงเดิม):\n" + block(W, P, starts, W[j0]["e"], "e", j0, f"c{ci}s{si}t", key))
    return "\n".join(parts) + "\n", key


def job_dir(run, job):
    for b in (wlib.ROOT / "work" / "dev2" / "runs", wlib.ROOT / "runs"):
        if (b / run / job).exists():
            return b / run / job


def prep(run, jobs):
    for lid, j in wlib.run_jobs(run):
        if jobs and j.name not in jobs:
            continue
        W = rp.W_(lid); P = gap_pauses(lid, W)
        txt, key = build(wlib.pred_of(j), W, P, questions(j), f"# งานเกลาจุดตัด ({run}/{j.name})")
        d = OUT / f"{run}_{j.name}"; d.mkdir(parents=True, exist_ok=True)
        (d / "input.md").write_text(txt, encoding="utf-8")
        (d / "_key.json").write_text(json.dumps(key), encoding="utf-8")
        print(d.name, lid, f"{len(txt)} ตัวอักษร")


def apply_answer(d, clips):
    key = json.loads((d / "_key.json").read_text(encoding="utf-8"))
    ans = json.loads((d / "answer.json").read_text(encoding="utf-8"))
    out = []
    for ci, c in enumerate(clips, 1):
        nc = []
        for si, (s, e) in enumerate(c, 1):
            a = ans.get(f"c{ci}s{si}", {})
            h, t = a.get("h"), a.get("t")
            ns = math.floor(key[h]["s"]) if h in key and "s" in key[h] else s
            ne = math.floor(key[t]["e"]) if t in key and not t.endswith("=") else e
            if ne <= ns + 1:
                ns, ne = s, e
            nc.append((ns, ne))
        out.append(nc)
    return out


def apply(run, jobs):
    res = {}
    for lid, j in wlib.run_jobs(run):
        if jobs and j.name not in jobs:
            continue
        d = OUT / f"{run}_{j.name}"
        if not (d / "answer.json").exists():
            print("ยังไม่มี answer.json:", d.name); continue
        p = wlib.pred_of(j); r = apply_answer(d, p)
        (j / "refined_llm.json").write_text(json.dumps(rp.to_json(r)), encoding="utf-8")
        a, b = wlib.score(lid, p), wlib.score(lid, r)
        res.setdefault(lid, []).append((a, b))
        print(f"{run}/{j.name} {lid}: overall {a['overall']} → {b['overall']} · bound {a['boundary_within_2s']} → {b['boundary_within_2s']} · clipM {a['clip_match']} → {b['clip_match']}")
    return res


def oracle(lids):
    for lid in lids:
        g = wlib.gt(lid); rnd = random.Random(0)
        j = [[(int(s + rnd.uniform(-5, 5)), int(e + rnd.uniform(-5, 5))) for s, e in c] for c in g]
        W = rp.W_(lid); P = gap_pauses(lid, W)
        txt, key = build(j, W, P, {}, "# งานเกลาจุดตัด (oracle)")
        d = OUT / f"oracle_{lid}"; d.mkdir(parents=True, exist_ok=True)
        (d / "input.md").write_text(txt, encoding="utf-8")
        (d / "_key.json").write_text(json.dumps(key), encoding="utf-8")
        (d / "_jitter.json").write_text(json.dumps(j), encoding="utf-8")
        print(d.name, len(txt))


def oracle_score(lids):
    import eval_refine as er
    for lid in lids:
        d = OUT / f"oracle_{lid}"; g = wlib.gt(lid)
        j = [[tuple(s) for s in c] for c in json.loads((d / "_jitter.json").read_text(encoding="utf-8"))]
        r = apply_answer(d, j)
        b0, m0 = er.bdist(g, j); b1, m1 = er.bdist(g, r)
        print(f"oracle {lid}: bound≤2s {b0:.1f} → {b1:.1f} · คลาดเฉลี่ย {m0:.2f} → {m1:.2f} วิ · overall {wlib.sc.score(g, j)['overall']} → {wlib.sc.score(g, r)['overall']}")


if __name__ == "__main__":
    cmd, *rest = sys.argv[1:]
    if cmd == "prep": prep(rest[0], rest[1:])
    elif cmd == "apply": apply(rest[0], rest[1:])
    elif cmd == "oracle": oracle(rest)
    elif cmd == "oscore": oracle_score(rest)
