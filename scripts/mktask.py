"""เขียนคำสั่งผู้ทำใบตัดลง runs/<run>/<job>/_task.md
python scripts/mktask.py <_prompt_tpl.txt | _prompt_tpl_v9.txt> <run> <job>
แม่แบบใช้ {ROOT} = โฟลเดอร์รีโพนี้ · {JOB} = โฟลเดอร์งาน — สคริปต์แทนเป็นที่อยู่จริงของเครื่องนี้ให้เอง
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # รากรีโพ clipbench
tpl, run, job = sys.argv[1], sys.argv[2], sys.argv[3]
J = ROOT / "runs" / run / job
s = (ROOT / "runs" / tpl).read_text(encoding="utf-8")
s = s.replace("{JOB}", str(J)).replace("{ROOT}", str(ROOT)).replace("{PY}", sys.executable)  # {PY} = python ที่รัน mktask (เครื่องที่ python เปล่าเป็นตัวหลอก เช่น Windows Store)
(J / "_task.md").write_text(s, encoding="utf-8")
print(J / "_task.md")
