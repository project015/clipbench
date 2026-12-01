"""1C แบบ 1: ตัวเกลาจุดตัดด้วยสถิติล้วน (ไม่กินโทเคน)
ไม่เปลี่ยนว่าเลือกคลิป/ท่อนไหน — ขยับแค่หัว/ท้ายท่อนไปยังขอบคำใกล้ๆ (±win วิ) ที่ "หน้าตาเหมือนจุดที่ Ponraphat ตัด" มากที่สุด
  คะแนนผู้สมัคร = LLR(คำแรก, คำก่อนหน้า | หัวท่อน) − |ระยะ|/tau   (ท้าย: คำสุดท้าย, คำถัดไป)
  ขยับก็ต่อเมื่อดีกว่าจุดเดิม > margin
สถิติเรียนจาก aligned.json ของ train แบบ leave-one-out (ไม่ใช้บรรยายที่กำลังเกลา)
"""
import bisect, math
from collections import Counter
import wlib
import numpy as np

PB = [0.1, 0.2, 0.35, 0.6, 1.0]          # ช่วงความยาวช่องเงียบ (วิ)
_P = {}


def pauses(lid, W=None, audio=None):
    """ช่องเงียบตรงขอบหน้าคำ i (ระหว่างคำ i-1 กับ i) ทุกคำ → array"""
    if lid not in _P:
        import env_cache as ec
        P = ec.Pauses(lid, audio); W = W or W_(lid)
        _P[lid] = np.array([P.quiet_run(w["s"], back=0.8, fwd=0.3) for w in W])
    return _P[lid]


def pbin(x):
    return "q:" + str(sum(x >= b for b in PB))

TRAIN = [l for l in wlib.SPLIT["train"] if (wlib.ROOT / "lectures" / l / "aligned.json").exists()]
_W = {}


def W_(lid):
    if lid not in _W:
        _W[lid] = wlib.words(lid)
    return _W[lid]


def nearest(W, t, key="s"):
    st = [w[key] for w in W]
    i = bisect.bisect_left(st, t)
    c = [j for j in (i - 1, i) if 0 <= j < len(W)]
    return min(c, key=lambda j: abs(W[j][key] - t))


def first_at(W, s):
    """คำแรกของท่อนที่ใบเขียนเวลา s (วินาทีเต็ม) = คำแรกที่เริ่ม ≥ s−0.05"""
    i = bisect.bisect_left([w["s"] for w in W], s - 0.05)
    return min(i, len(W) - 1)


def last_at(W, e):
    """คำสุดท้ายของท่อนที่ใบเขียนเวลาจบ e = คำสุดท้ายที่จบ ≤ e+1.05"""
    i = bisect.bisect_right([w["e"] for w in W], e + 1.05) - 1
    return max(i, 0)


_STATS = {}


def lec_counts(lid):
    """นับ feature ที่จุดตัดจริง + ทุกตำแหน่ง ของบรรยายเดียว"""
    if lid in _STATS:
        return _STATS[lid]
    W = W_(lid)
    bs, be, all_ = Counter(), Counter(), Counter()
    pq = pauses(lid, W)
    for i in range(1, len(W)):
        all_[pbin(pq[i])] += 1
    for i in range(1, len(W) - 1):
        all_["f:" + W[i]["w"]] += 1; all_["p:" + W[i - 1]["w"]] += 1
        all_["l:" + W[i]["w"]] += 1; all_["n:" + W[i + 1]["w"]] += 1
    ns = ne = 0
    for c in wlib.gt_aligned(lid):
        for s in c["segments"]:
            if s.get("found_start") and s.get("real_start") is not None:
                i = nearest(W, s["real_start"], "s")
                if i > 0:
                    bs["f:" + W[i]["w"]] += 1; bs["p:" + W[i - 1]["w"]] += 1; bs[pbin(pq[i])] += 1; ns += 1
            if s.get("found_end") and s.get("real_end") is not None:
                j = nearest(W, s["real_end"], "e")
                if j + 1 < len(W):
                    be["l:" + W[j]["w"]] += 1; be["n:" + W[j + 1]["w"]] += 1; be[pbin(pq[j + 1])] += 1; ne += 1
    _STATS[lid] = (bs, be, all_, ns, ne, len(W))
    return _STATS[lid]


class Model:
    def __init__(self, exclude=(), alpha=1.0, wl=1.0, wp=1.0):
        self.bs, self.be, self.all = Counter(), Counter(), Counter()
        self.ns = self.ne = self.N = 0
        for l in TRAIN:
            if l in exclude:
                continue
            bs, be, al, ns, ne, n = lec_counts(l)
            self.bs.update(bs); self.be.update(be); self.all.update(al)
            self.ns += ns; self.ne += ne; self.N += n
        self.a = alpha; self.V = 3000; self.wl = wl; self.wp = wp; self.P = None
        nb = len(PB) + 1
        self.qs = {b: math.log(((self.bs["q:%d" % b] + 1) / (self.ns + nb)) / ((self.all["q:%d" % b] + 1) / (self.N + nb))) for b in range(nb)}
        self.qe = {b: math.log(((self.be["q:%d" % b] + 1) / (self.ne + nb)) / ((self.all["q:%d" % b] + 1) / (self.N + nb))) for b in range(nb)}

    def bind(self, pq):
        self.P = pq; return self

    def _llr(self, B, nb, f):
        pb = (B[f] + self.a) / (nb + self.a * self.V)
        pa = (self.all[f] + self.a) / (self.N + self.a * self.V)
        return math.log(pb / pa)

    def start_score(self, W, i):
        if i <= 0:
            return 0.0
        lx = self._llr(self.bs, self.ns, "f:" + W[i]["w"]) + self._llr(self.bs, self.ns, "p:" + W[i - 1]["w"])
        return self.wl * lx + (self.wp * self.qs[int(pbin(self.P[i])[2:])] if self.P is not None else 0)

    def end_score(self, W, j):
        if j + 1 >= len(W):
            return 0.0
        lx = self._llr(self.be, self.ne, "l:" + W[j]["w"]) + self._llr(self.be, self.ne, "n:" + W[j + 1]["w"])
        return self.wl * lx + (self.wp * self.qe[int(pbin(self.P[j + 1])[2:])] if self.P is not None else 0)


def refine(clips, W, M, win=6.0, tau=3.0, margin=1.0, which="both"):
    """clips: [[(s,e),...]] วินาที → คืนรูปแบบเดียวกัน (วินาทีเต็ม แบบเลขในใบ)"""
    out = []
    for c in clips:
        nc = []
        for (s, e) in c:
            ns, ne = s, e
            if which in ("both", "start"):
                i0 = first_at(W, s)
                best, bi = M.start_score(W, i0) + margin, i0
                for i in range(max(1, i0 - 40), min(len(W), i0 + 40)):
                    d = W[i]["s"] - W[i0]["s"]
                    if abs(d) > win or W[i]["s"] >= e - 2:
                        continue
                    sc = M.start_score(W, i) - abs(d) / tau
                    if sc > best:
                        best, bi = sc, i
                ns = math.floor(W[bi]["s"]) if bi != i0 else s
            if which in ("both", "end"):
                j0 = last_at(W, e)
                best, bj = M.end_score(W, j0) + margin, j0
                for j in range(max(0, j0 - 40), min(len(W) - 1, j0 + 40)):
                    d = W[j]["e"] - W[j0]["e"]
                    if abs(d) > win or W[j]["e"] <= ns + 2:
                        continue
                    sc = M.end_score(W, j) - abs(d) / tau
                    if sc > best:
                        best, bj = sc, j
                ne = math.floor(W[bj]["e"]) if bj != j0 else e
            nc.append((ns, ne))
        out.append(nc)
    return out


def to_json(clips):
    return {"clips": [{"segments": [{"start": s, "end": e} for s, e in c]} for c in clips]}
