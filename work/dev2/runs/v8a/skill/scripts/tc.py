import sys
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8")
    except Exception: pass

"""แปลงเวลา: รูปแบบของ Ponraphat ใช้จุด  '3.27' = 3:27 · '1.45.54' = 1:45:54 · รับ ':' ด้วย"""
def parse_tc(x):
    if isinstance(x, (int, float)): return float(x)
    x = str(x).strip().replace(":", ".")
    parts = x.split(".")
    if len(parts) == 1: return float(parts[0])
    if len(parts) == 2: return int(parts[0]) * 60 + float(parts[1])
    if len(parts) == 3: return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    raise ValueError(x)

def fmt_dot(sec):
    """เวลาแบบใบตัดของ Ponraphat: 3.27 / 1.45.54 (ปัดลงเป็นวินาที)"""
    sec = int(sec); h, r = divmod(sec, 3600); m, s = divmod(r, 60)
    return f"{h}.{m:02d}.{s:02d}" if h else f"{m}.{s:02d}"

def fmt_len(sec):
    sec = int(round(sec)); m, s = divmod(sec, 60)
    return f"{m}:{s:02d}"
