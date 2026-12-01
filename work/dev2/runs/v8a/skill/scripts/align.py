"""จับคู่ใบตัด (เวลาระดับวินาที + คำกำกับ) กับคำพูดจริง → จุดตัดละเอียดระดับ 10 ms
ใช้: python align.py AUDIO WORDS.json CUTSHEET.txt OUT.json [--report report.md]

วิธี (ห้ามเลื่อนทุก timestamp เท่ากัน):
1. หาคำกำกับหัว/ท้ายท่อนในบทถอด รอบเวลาในใบ ±6 วิ เลือกตัวที่ตรงที่สุดและใกล้เวลาในใบที่สุด
2. ดึงจุดตัดเข้าหาช่องหยุดจริงจากพลังงานเสียง — ไม่มีช่องหยุดให้ติดธง ไม่เดา
3. รายงานคำที่อยู่ติดก่อน/หลังจุดตัด (สิ่งที่ถูกทิ้ง) ไว้ตรวจความหมาย
"""
import argparse, json, re, sys, os, difflib
sys.path.insert(0, os.path.dirname(__file__))
from tc import fmt_dot, fmt_len
import cutsheet
import audio as au


def norm(s):
    return re.sub(r"[\s\-–—,.!?\"'“”>&;]+", "", s).replace("ๆ", "").lower()


class Words:
    def __init__(self, path):
        self.w = json.load(open(path, encoding="utf-8"))["words"]
        # 🔴 บทถอด YouTube ให้เวลาจบคำ = เวลาเริ่มคำถัดไป → คำหน้าช่องเงียบยาว (เช่นก่อนอ่านอายะฮฺ) จะ "ยาว" หลายวิ
        # แล้วท่อนกลืนเสียงที่ไม่ได้ตั้งใจเข้าไป · จำกัดความยาวคำไว้ 0.6 วิ
        for x in self.w:
            x["e"] = min(x["e"], x["s"] + 0.6)

    def window(self, t0, t1):
        return [i for i, x in enumerate(self.w) if t0 <= x["s"] <= t1]

    def text(self, i0, i1):
        return "".join(self.w[k]["w"] for k in range(max(0, i0), min(len(self.w), i1)))

    def find(self, cue, t, side, span=6.0):
        """คืน (i_first, i_last, score) · score 1.0 = ตรงทุกตัวอักษร"""
        idx = self.window(t - span, t + span)
        if not idx or not cue:
            return None
        c = norm(cue)
        s, owner = "", []
        for i in idx:
            n = norm(self.w[i]["w"])
            s += n
            owner += [i] * len(n)
        cands = [(owner[m.start()], owner[m.end() - 1], 1.0) for m in re.finditer(re.escape(c), s)]
        # คำกำกับสะกดต่างจากบทถอด (เช่น "มีงานวิจับ") → ลองตัดท้าย/หัวทีละตัวแบบตรงทุกตัวก่อน (≥3 ตัว) ค่อย fuzzy
        k = len(c) - 1
        while not cands and k >= 3:
            part = c[:k] if side == "start" else c[-k:]
            for m in re.finditer(re.escape(part), s):
                st = m.start() if side == "start" else max(0, m.end() - len(c))
                en = min(len(s), m.start() + len(c)) if side == "start" else m.end()
                cands.append((owner[st], owner[en - 1], 0.95))
            k -= 1
        if not cands:
            L = len(c)
            for p in range(0, max(1, len(s) - L + 1)):
                r = difflib.SequenceMatcher(None, c, s[p:p + L]).ratio()
                if r >= 0.6:
                    cands.append((owner[p], owner[min(p + L, len(s)) - 1], r))
        if not cands:
            return None
        pos = 0 if side == "start" else 1
        return max(cands, key=lambda x: x[2] * 10 - abs(self.w[x[pos]]["s"] - t))


def align_seg(A, W, g, head_pad=0.04, tail_keep=0.15, span=6.0):
    flags = []
    fs = W.find(g["w1"], g["s"], "start", span)
    fe = W.find(g["w2"], g["e"], "end", span)
    ws = W.w[fs[0]]["s"] if fs else g["s"]
    we = W.w[fe[1]]["e"] if fe else g["e"] + 0.8
    if not fs:
        flags.append(f"หาคำหัวท่อน '{g['w1']}' ไม่เจอในบทถอด ใช้เวลาในใบแทน")
    elif fs[2] < 1:
        flags.append(f"คำหัวท่อนจับได้แบบใกล้เคียง ({fs[2]:.2f})")
    if not fe:
        flags.append(f"หาคำท้ายท่อน '{g['w2']}' ไม่เจอในบทถอด ใช้เวลาในใบแทน")
    elif fe[2] < 1:
        flags.append(f"คำท้ายท่อนจับได้แบบใกล้เคียง ({fe[2]:.2f})")
    Es = au.Env(A, ws - 2.0, 4.0)
    Ee = au.Env(A, we - 2.0, 4.0)
    # 🔴 ห้ามหาช่องหยุดข้ามคำข้างเคียง (เคยพลาด: หัวท่อน "มีงานวิจัย" ถอยไปเก็บ "นะครับ ว่า" ที่พูดติดกันมาด้วย)
    prev_s = W.w[fs[0] - 1]["s"] if fs and fs[0] > 0 else ws - 0.6
    nxt_s = W.w[fe[1] + 1]["s"] if fe and fe[1] + 1 < len(W.w) else we + 1.0
    on, q_before = Es.onset_before(ws, back=max(0.05, ws - prev_s - 0.05))
    # auto-sub ให้เวลาจบคำ = เวลาเริ่มคำถัดไป จึงเริ่มหาช่องหยุดจากกลางคำสุดท้าย
    last_mid = (W.w[fe[1]]["s"] + we) / 2 if fe else we
    fwd = max(0.1, nxt_s + 0.1 - last_mid)
    # หาช่องหยุดจริง (≥0.15 วิ) ก่อน · ร่องสั้นกลางคำ (เช่น "เอ-ง") ไม่ใช่จุดจบ
    off, q_after = Ee.offset_after(last_mid, fwd=fwd, min_quiet=0.15)
    if not off:
        off, q_after = Ee.offset_after(last_mid, fwd=fwd, min_quiet=0.08)
    valley_note = []
    if not on:  # คำติดเสียงก่อนหน้า → ตัดที่ร่องต่ำสุดระหว่างกลางคำก่อนหน้ากับต้นคำแรก
        vt, vdb = Es.valley(prev_s + 0.08, ws + 0.03)  # ห้ามเลยต้นคำแรก (เคยเฉือน "เมื่อ" ทิ้ง)
        valley_note.append(f"หัว: ตัดที่ร่องเสียง {vt:.2f} ({vdb:.0f} dB, เกณฑ์เงียบ {Es.thr:.0f})")
    if not off:
        vt2, vdb2 = Ee.valley(last_mid, nxt_s + 0.12)
        valley_note.append(f"ท้าย: ตัดที่ร่องเสียง {vt2:.2f} ({vdb2:.0f} dB, เกณฑ์เงียบ {Ee.thr:.0f})")
    # จังหวะ: ห้ามตัดช่องเงียบเท่ากันทุกจุด — เก็บครึ่งหนึ่งของช่องหยุดเดิม (หยุดสั้นยังสั้น หยุดยาวถูกบีบ)
    head_pad = min(0.25, max(head_pad, 0.5 * q_before)) if on else 0
    tail_keep = min(0.45, max(0.10, 0.5 * q_after))
    g["onset"], g["offset"] = (round(on, 2) if on else None), (round(off, 2) if off else None)
    cut_s = (on - head_pad) if on else vt
    if not on:
        flags.append("หัวท่อนไม่มีช่องหยุดก่อนคำแรก — คำติดเสียงก่อนหน้า ต้องฟังว่าเฉือนพยางค์ไหม")
    elif q_before < 0.12:
        flags.append(f"ช่องหยุดก่อนหัวท่อนสั้นมาก ({q_before:.2f} วิ)")
    cut_e = (off + min(tail_keep, q_after * 0.5)) if off else vt2
    flags += valley_note
    if not off:
        flags.append("ท้ายท่อนพูดต่อเนื่อง ไม่มีช่องหยุด — เสี่ยงเฉือนพยางค์หรือติดหัวคำถัดไป")
    elif q_after < 0.15:
        flags.append(f"ช่องหยุดหลังท้ายท่อนสั้น ({q_after:.2f} วิ) — อาจติดหัวคำถัดไป")
    i0 = fs[0] if fs else None
    i1 = fe[1] if fe else None
    # คำที่ "ได้ยินจริง" นับจากจุดตัดจริง ไม่ใช่จากคำกำกับ (จุดตัดอาจขยายข้ามคำสั้นๆ)
    inside = [k for k, x in enumerate(W.w) if cut_s - 0.03 <= x["s"] < cut_e - 0.05]
    j0, j1 = (inside[0], inside[-1]) if inside else (i0 or 0, i1 or 0)
    if i0 is not None and inside and j0 < i0:
        flags.append(f"จุดตัดหัวเก็บคำก่อนคำกำกับมาด้วย: '{W.text(j0, i0)}' — ตรวจความหมาย/ฟัง")
    if i1 is not None and inside and j1 > i1:
        flags.append(f"จุดตัดท้ายเก็บคำหลังคำกำกับมาด้วย: '{W.text(i1 + 1, j1 + 1)}' — ตรวจความหมาย/ฟัง")
    g.update({"cut_s": round(cut_s, 2), "cut_e": round(cut_e, 2), "word_s": round(ws, 2), "word_e": round(we, 2),
              "w2_s": round(W.w[i1]["s"], 2) if i1 is not None else g["e"],
              "match_s": round(fs[2], 2) if fs else None, "match_e": round(fe[2], 2) if fe else None,
              "pause_before": round(q_before, 2), "pause_after": round(q_after, 2), "flags": flags,
              "said": W.text(j0, j1 + 1), "before": W.text(j0 - 8, j0), "after": W.text(j1 + 1, j1 + 9)})
    g["sheet_match"] = int(ws) in (int(g["s"]), int(g["s"]) - 1, int(g["s"]) + 1) and \
        int(W.w[fe[1]]["s"] if fe else we) in (int(g["e"]) - 1, int(g["e"]), int(g["e"]) + 1)
    return g


def seg_report(n, g):
    out = [f"### ท่อน {n}: {cutsheet.fmt_seg(g['s'], g['e'], g['w1'], g['w2'])}",
           f"- คำจริง: หัว {g['word_s']:.2f} · ท้าย {g['word_e']:.2f} → **จุดตัดละเอียด {g['cut_s']:.2f}–{g['cut_e']:.2f}** ({fmt_len(g['cut_e'] - g['cut_s'])})",
           f"- ช่องหยุด: ก่อนหัว {g['pause_before']:.2f} วิ · หลังท้าย {g['pause_after']:.2f} วิ",
           f"- ก่อนจุดตัดหัว (ทิ้ง): …{g['before']}",
           f"- ได้ยินในท่อน (นับจากจุดตัดจริง): {g['said'][:200]}{'…' if len(g['said']) > 200 else ''}",
           f"- หลังจุดตัดท้าย (ทิ้ง): {g['after']}…"]
    out += [f"- ⚠️ {f}" for f in g["flags"]]
    if not g["sheet_match"]:
        out.append("- ⚠️ วินาทีในใบห่างจากคำจริงเกิน 1 วิ")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("audio"); ap.add_argument("words"); ap.add_argument("sheet"); ap.add_argument("out")
    ap.add_argument("--report")
    a = ap.parse_args()
    W = Words(a.words)
    clips = cutsheet.parse(open(a.sheet, encoding="utf-8").read())
    rep = []
    for c in clips:
        rep.append(f"## {c['name']}\n")
        for n, g in enumerate(c["segs"], 1):
            align_seg(a.audio, W, g)
            rep.append(seg_report(n, g))
        c["total"] = round(sum(g["cut_e"] - g["cut_s"] for g in c["segs"]), 2)
        rep.append(f"**ความยาวจริงหลังตัดละเอียด {fmt_len(c['total'])}**\n")
    json.dump({"audio": a.audio, "clips": clips}, open(a.out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if a.report:
        open(a.report, "w", encoding="utf-8").write("\n".join(rep))
    print("\n".join(rep))


if __name__ == "__main__":
    main()
