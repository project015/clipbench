"""ทำไฟล์ A/B ของรอยต่อ — ใช้เสียงจริงทั้งคู่ ปรับความดังให้เท่ากัน (loudnorm -18 LUFS)
ใช้:
  python ab.py AUDIO OUTPREFIX --v "A=2516.5-2521.74,2528.51-2533.5" --v "B=2516.5-2520.72,2525.08-2525.70,gap0.6,2528.51-2533.5"
ช่วงเวลาเป็นวินาทีในต้นฉบับ · gapX = แทรกเงียบ X วิ (ใช้ทำ "ท่อนเดิมแต่เปลี่ยนจังหวะ")
ได้: OUTPREFIX_A.mp3, OUTPREFIX_B.mp3 ...
หลัก: A/B ต้องต่างกันแค่ที่รอยต่อ — บริบทก่อน/หลังยาวเท่ากัน ความดังเท่ากัน ไม่งั้นหูจะเลือกตัวที่ดังกว่า
"""
import argparse, os, subprocess, sys, tempfile
sys.path.insert(0, os.path.dirname(__file__))
import tc  # noqa: F401

FADE = 0.01


def build(audio, spec, out):
    parts = [p.strip() for p in spec.split(",") if p.strip()]
    inputs, filt, labels, k = [], [], [], 0
    for p in parts:
        if p.startswith("gap"):
            d = float(p[3:])
            inputs += ["-f", "lavfi", "-t", f"{d}", "-i", "anullsrc=r=48000:cl=stereo"]
            filt.append(f"[{k}:a]anull[a{k}]")
        else:
            s, e = map(float, p.split("-"))
            inputs += ["-ss", f"{s:.3f}", "-t", f"{e - s:.3f}", "-i", audio]
            filt.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,afade=t=in:d={FADE},"
                        f"afade=t=out:st={max(0, e - s - FADE):.3f}:d={FADE}[a{k}]")
        labels.append(f"[a{k}]"); k += 1
    filt.append("".join(labels) + f"concat=n={k}:v=0:a=1,loudnorm=I=-18:TP=-1.5:LRA=11[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(filt), "-map", "[o]",
                    "-ar", "48000", "-c:a", "libmp3lame", "-q:a", "2", out], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("audio"); ap.add_argument("prefix")
    ap.add_argument("--v", action="append", required=True, help="NAME=spans")
    a = ap.parse_args()
    for v in a.v:
        name, spec = v.split("=", 1)
        out = f"{a.prefix}_{name}.mp3"
        build(a.audio, spec, out)
        print(out)
