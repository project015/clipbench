"""พลังงานเสียงราย 10 ms ทั้งบรรยาย (ถอดทีละ 10 นาที 8 kHz เพื่อประหยัดหน่วยความจำ) → work/cache/env_<LID>.npy
+ ฟังก์ชันวัดช่องเงียบรอบเวลา t (เกณฑ์เงียบเทียบพื้นเสียง ±15 วิ รอบจุดนั้น)"""
import subprocess, sys
from pathlib import Path
import numpy as np
import wlib

SR = 8000; HOP = 0.01; CH = 600
CACHE = wlib.ROOT / "work" / "cache"


def audio_of(lid):
    for d in (wlib.ROOT / "lectures" / lid, wlib.ROOT / "work" / "pilot" / lid):
        a = sorted(d.glob("audio.*")) if d.exists() else []
        if a:
            return str(a[0])
    raise FileNotFoundError(lid)


def build(lid, audio=None):
    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / f"env_{lid}.npy"
    if out.exists():
        return np.load(out)
    audio = audio or audio_of(lid)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", audio],
                               capture_output=True, text=True).stdout.strip())
    n = int(SR * HOP); parts = []
    t = 0.0
    while t < dur:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-t", f"{CH}", "-i", audio, "-ac", "1", "-ar", str(SR),
                              "-f", "s16le", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
        k = len(x) // n
        fr = x[:k * n].reshape(k, n)
        parts.append((20 * np.log10(np.sqrt((fr ** 2).mean(axis=1) + 1e-12))).astype(np.float32))
        t += CH
    db = np.concatenate(parts)
    np.save(out, db)
    return db


class Pauses:
    def __init__(self, lid, audio=None):
        self.db = build(lid, audio)

    def quiet_run(self, t, back=0.7, fwd=0.4, rel=0.3):
        """ช่องเงียบยาวสุด (วิ) ที่แตะช่วง [t-back, t+fwd]"""
        i = int(t / HOP)
        lo, hi = max(0, i - 1500), min(len(self.db), i + 1500)
        loc = self.db[lo:hi]
        if len(loc) == 0:
            return 0.0
        f, p = np.percentile(loc, 10), np.percentile(loc, 95)
        thr = f + rel * (p - f)
        a, b = max(0, i - int(back / HOP)), min(len(self.db), i + int(fwd / HOP))
        q = self.db[a:b] < thr
        best = cur = 0
        for v in q:
            cur = cur + 1 if v else 0
            best = max(best, cur)
        # ขยายช่องที่แตะขอบหน้าต่างออกไปให้ครบ
        return best * HOP


if __name__ == "__main__":
    for lid in sys.argv[1:]:
        print(lid, len(build(lid)) * HOP / 60, "นาที")
