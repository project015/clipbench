"""ตัวช่วยเสียง: ถอดช่วงเสียงเป็น numpy + พลังงานราย 10 ms + หาช่องหยุด"""
import subprocess, numpy as np

SR = 16000
HOP = 0.01


def load(audio, start, dur):
    start = max(0.0, start)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", audio,
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return start, np.frombuffer(raw, dtype=np.float32)


def envelope_db(x):
    n = int(SR * HOP)
    k = len(x) // n
    if k == 0:
        return np.array([])
    fr = x[:k * n].reshape(k, n)
    return 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1) + 1e-12))


class Env:
    """พลังงานเสียงของหน้าต่าง [t0, t0+dur] · เกณฑ์ "เงียบ" ปรับตามพื้นเสียงในหน้าต่างนั้นเอง
    (ห้ามใช้ความดังแทนอารมณ์ — ตัวนี้ใช้หาแค่ "มีช่องหยุดไหม ยาวเท่าไร" เท่านั้น)"""

    def __init__(self, audio, t0, dur, rel=0.30):
        self.t0, x = load(audio, t0, dur)
        self.db = envelope_db(x)
        lo, hi = np.percentile(self.db, 10), np.percentile(self.db, 95)
        self.floor, self.peak = float(lo), float(hi)
        self.thr = lo + rel * (hi - lo)

    def i(self, t): return int(round((t - self.t0) / HOP))
    def t(self, i): return self.t0 + i * HOP
    def quiet(self, i): return 0 <= i < len(self.db) and self.db[i] < self.thr

    # ช่องเงียบที่มีลมหายใจ/เสียงคลิกแทรกสั้นๆ (≤ TOL เฟรม = 30 ms) ยังนับเป็นช่องเดียว
    TOL = 3

    def run_back(self, k):
        q = 0
        while True:
            if self.quiet(k - q):
                q += 1; continue
            gap = next((g for g in range(1, self.TOL + 1) if self.quiet(k - q - g)), None)
            if q and gap and all(not self.quiet(k - q - x) for x in range(gap)):
                q += gap; continue
            return q

    def run_fwd(self, k, cap=300):
        q = 0
        while q < cap:
            if self.quiet(k + q):
                q += 1; continue
            gap = next((g for g in range(1, self.TOL + 1) if self.quiet(k + q + g)), None)
            if q and gap:
                q += gap; continue
            break
        return q

    def onset_before(self, t, back=0.6, fwd=0.35, min_quiet=0.06):
        """จุดเริ่มเสียงของคำที่เวลาประมาณ t → (onset, ความยาวช่องเงียบก่อนหน้า) · (None,0) = ติดเสียงก่อนหน้า"""
        i = self.i(t)
        j = i
        while self.quiet(j) and j < i + int(fwd / HOP):
            j += 1
        if j != i and not self.quiet(j):
            return self.t(j), self.run_back(j - 1) * HOP
        need = int(min_quiet / HOP)
        k = i
        while k > i - int(back / HOP):
            if self.quiet(k):
                q = self.run_back(k)
                if q >= need:
                    return self.t(k + 1), q * HOP
                k -= q
            k -= 1
        return None, 0.0

    def valley(self, t0, t1):
        """จุดเสียงต่ำสุดระหว่าง t0–t1 (ใช้ตอนคำติดกันไม่มีช่องหยุด) → (เวลา, dB)"""
        a, b = max(0, self.i(t0)), min(len(self.db) - 1, self.i(t1))
        if b <= a:
            return t0, 0.0
        k = a + int(self.db[a:b + 1].argmin())
        return self.t(k), float(self.db[k])

    def offset_after(self, t, fwd=1.0, min_quiet=0.08):
        """จุดที่เสียงจบหลังเวลา t → (offset, ความยาวช่องเงียบที่ตามมา) · (None,0) = พูดต่อเนื่อง"""
        need = int(min_quiet / HOP)
        k = self.i(t)
        while k < self.i(t + fwd):
            if self.quiet(k):
                q = self.run_fwd(k)
                if q >= need:
                    return self.t(k), q * HOP
                k += q
            k += 1
        return None, 0.0
