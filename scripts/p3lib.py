#!/usr/bin/env python3
"""เฟส 3: เครื่องมือหลังได้ใบตัด (ไม่ใช้ใบตัดจริงของ test ใดๆ)

- caption_gaps(lid)  ช่องที่ "มีเสียงพูดแต่ไม่มีคำบรรยาย" (YouTube auto-sub ไม่ถอดอาหรับ → คำก่อนช่องยืดยาวผิดปกติ)
                     เก็บแคชที่ lectures/<lid>/caption_gaps.json
"""
import json, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "skill" / "scripts"))
import audio as au  # noqa

MIN_GAP = 3.0       # คำที่ยาวเกิน 3 วิ = ช่องไม่มีคำบรรยาย
SPEECH_FRAC = 0.5   # ≥ ครึ่งของช่องดังระดับเสียงพูด = มีคนพูด (ไม่ใช่เงียบ)


def words(lid):
    W = json.loads((ROOT / "lectures" / lid / "words_yt.json").read_text(encoding="utf-8"))
    return W["words"] if isinstance(W, dict) else W


def audio_of(lid):
    return str(next((ROOT / "lectures" / lid).glob("audio.*")))


def caption_gaps(lid, refresh=False):
    cp = ROOT / "lectures" / lid / "caption_gaps.json"
    if cp.exists() and not refresh:
        return json.loads(cp.read_text(encoding="utf-8"))
    W = words(lid); A = audio_of(lid)
    out = []
    for i, w in enumerate(W):
        d = w["e"] - w["s"]
        if d < MIN_GAP:
            continue
        gs = w["s"] + 0.6                      # คำสุดท้ายที่ถอดได้กินเวลาจริง ~0.6 วิ
        ge = w["e"]
        t0 = max(0, w["s"] - 6)
        x0, x = au.load(A, t0, ge - t0 + 0.5)
        db = au.envelope_db(x)
        ctx = db[: int((gs - t0) / au.HOP)]
        if len(ctx) < 50:
            continue
        lo, hi = np.percentile(ctx, 10), np.percentile(ctx, 95)
        thr = lo + 0.4 * (hi - lo)
        g = db[int((gs - t0) / au.HOP): int((ge - t0) / au.HOP)]
        if not len(g):
            continue
        frac = float((g > thr).mean())
        out.append({"i": i, "gs": round(gs, 2), "ge": round(ge, 2), "len": round(ge - gs, 2),
                    "speech": round(frac, 2), "prev": w["w"], "next": W[i + 1]["w"] if i + 1 < len(W) else ""})
    cp.write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    return out


def speech_gaps(lid):
    return [g for g in caption_gaps(lid) if g["speech"] >= SPEECH_FRAC]


if __name__ == "__main__":
    for lid in sys.argv[1:]:
        g = caption_gaps(lid, refresh=True)
        print(lid, len(g), "ช่อง ·", sum(1 for x in g if x["speech"] >= SPEECH_FRAC), "มีเสียงพูด")
