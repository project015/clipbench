"""ทำคลิปร่าง + ไฟล์ฟังรอยต่อ จากผล align.py
ใช้: python render.py ALIGNED.json OUTDIR [--clip "คลิป 4"] [--ctx 5]

ได้ต่อคลิป:
  <คลิป>_ร่าง.mp3                 ต่อทุกท่อนตามใบ (fade 10 ms ที่ขอบท่อน)
  <คลิป>_รอยต่อ_01.mp3 ...        ท้ายท่อนก่อน ~5 วิ + ต้นท่อนถัดไป ~5 วิ = สิ่งที่คนดูจะได้ยินจริง
  <คลิป>_รอยต่อ_01_ต้นฉบับ.mp3    ต้นฉบับเดิมรอบจุดตัดท้ายท่อนก่อน (ไว้ฟังว่าอาจารย์พูดอะไรต่อ/ทิ้งอะไรไป)
  <คลิป>_timeline.json             เวลาแต่ละรอยต่อในคลิปร่าง
"""
import argparse, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
from tc import fmt_len

FADE = 0.01


def ff(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def concat(audio, spans, out, fade=FADE):
    """spans = [(s,e), ...] เวลาในต้นฉบับ → ไฟล์เดียว"""
    inputs, filt = [], []
    for k, (s, e) in enumerate(spans):
        inputs += ["-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", audio]
        d = e - s
        filt.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d={fade},"
                    f"afade=t=out:st={max(0, d - fade):.3f}:d={fade}[a{k}]")
    filt.append("".join(f"[a{k}]" for k in range(len(spans))) + f"concat=n={len(spans)}:v=0:a=1[o]")
    ff(*inputs, "-filter_complex", ";".join(filt), "-map", "[o]", *codec(out), out)


def codec(out):
    return ["-c:a", "libmp3lame", "-q:a", "2"] if out.endswith(".mp3") else ["-c:a", "pcm_s16le"]


def slice_(src, s, e, out):
    ff("-ss", f"{max(0, s):.3f}", "-t", f"{e - max(0, s):.3f}", "-i", src, *codec(out), out)


def safe(name):
    return name.replace(" ", "")


def render_clip(audio, c, outdir, ctx=5.0):
    os.makedirs(outdir, exist_ok=True)
    spans = [(g["cut_s"], g["cut_e"]) for g in c["segs"]]
    base = os.path.join(outdir, safe(c["name"]))
    wav = base + "_ร่าง.wav"
    concat(audio, spans, wav)
    ff("-i", wav, *codec(base + "_ร่าง.mp3"), base + "_ร่าง.mp3")
    t, joints = 0.0, []
    for k, (s, e) in enumerate(spans):
        t += e - s
        if k < len(spans) - 1:
            joints.append({"n": k + 1, "at": round(t, 2), "from": c["segs"][k], "to": c["segs"][k + 1]})
    for j in joints:
        p = f"{base}_รอยต่อ_{j['n']:02d}"
        slice_(wav, j["at"] - ctx, j["at"] + ctx, p + ".mp3")
        a = j["from"]
        slice_(audio, a["cut_e"] - ctx, a["cut_e"] + ctx * 2, p + "_ต้นฉบับ.mp3")
    os.remove(wav)
    tl = {"clip": c["name"], "length": fmt_len(t), "seconds": round(t, 2),
          "joints": [{"n": j["n"], "at": fmt_len(j["at"]), "at_s": j["at"],
                      "from": f"{j['from']['w2']} ({j['from']['cut_e']:.2f})",
                      "to": f"{j['to']['w1']} ({j['to']['cut_s']:.2f})"} for j in joints]}
    json.dump(tl, open(base + "_timeline.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return tl


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("aligned"); ap.add_argument("outdir")
    ap.add_argument("--clip"); ap.add_argument("--ctx", type=float, default=5.0)
    a = ap.parse_args()
    d = json.load(open(a.aligned, encoding="utf-8"))
    for c in d["clips"]:
        if a.clip and c["name"] != a.clip:
            continue
        tl = render_clip(d["audio"], c, a.outdir, a.ctx)
        print(f"{c['name']}: {tl['length']} · รอยต่อ {len(tl['joints'])} จุด → {a.outdir}")
