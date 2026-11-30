# clipbench — สอน AI ตัดคลิปบรรยาย อ.ชารีฟ ให้เหมือนใบตัดของ Ponraphat

## โปรเจกต์นี้คืออะไร
บรรยายของ อ.ชารีฟ ยาว 1–5 ชม. Ponraphat ตัดเป็นคลิปสั้นตามประเด็นเอง โดยไม่ได้ตัดเป็นช่วงต่อเนื่องช่วงเดียว
แต่หยิบหลายท่อนจากหลายจุดในบรรยายมาประกบกันให้ตอบคำถามเดียวจนจบ (คลิปละ 3–10 ท่อน) ผลที่ได้คือ "ใบตัด" แบบนี้

```
คลิป 1
3.27 (บ้านเรา) - 3.42 (ต่างหากหรอก)
+ 3.45 (คนๆหนึ่ง) - 4.08 (มุมหนึ่ง)
+ 5.47 (มีความ) - 6.50 (ชีวิต)
```

เวลาอยู่ในรูป นาที.วินาที หรือ ชม.นาที.วินาที ส่วนคำในวงเล็บคือคำแรกและคำสุดท้ายของท่อนนั้น

รีโพนี้มี 3 ส่วน
- **skill `clipcut`** (`skill/`) คือคำสั่งที่ให้ Claude อ่านบทถอดบรรยายแล้วเขียนใบตัดเอง
- **ข้อสอบ** คือใบตัดจริงของ Ponraphat 23 บรรยาย (`cutsheets.json`) แบ่งเป็น train, dev และ test
- **เครื่องให้คะแนน** (`scripts/score.py`) เทียบใบที่ AI ทำกับใบจริง ได้คะแนน 0–100 (ดู `docs/scoring.md`)

เป้าหมายคือให้ AI ทำร่างใบตัดที่ Ponraphat แก้นิดเดียวแล้วใช้ได้ แทนที่จะต้องตัดเองบรรยายละ 4–12 ชม. (เช่น L01 ใช้ไป 324 นาที)

**เริ่มที่ไหน:** อ่าน `STATUS.md` (ตอนนี้อยู่ตรงไหน) → `WORKFLOW.md` (กติกา โดยเฉพาะกฎเหล็กเรื่องข้อสอบ) → `HANDOFF.md` (ผลที่ผ่านมากับแผนต่อไป)

## โครงสร้างโฟลเดอร์
| ที่อยู่ | คืออะไร |
|---|---|
| `skill/` | skill clipcut **ฉบับฐาน v8** (`skill/VERSION.md`) · `SKILL.md` + `references/` + `scripts/` (show.py, align.py, render.py ฯลฯ) |
| `skill_p3/v9/` | ฉบับทดลอง v9 (ไม่ได้ใช้) · `skill_draft/` = ร่างช่วงเฟส 1 |
| `cutsheets.json` | 🔴 ใบตัดจริงทุกบรรยาย (เฉลย · รวมของ test) |
| `split.json` | แบ่ง train / test · dev = L07 L04 L11 L18 (อยู่ใน train · กำหนดใน `scripts/run_eval.py`) |
| `lectures/Lxx/` | `transcript.txt` (บทถอด YouTube บรรทัดละ ~10 วิ) · `words_yt.json` (เวลารายคำ) · `caption_gaps.json` (ช่องเสียงที่ไม่มีคำบรรยาย เช่น อาหรับ) · 🔴 `aligned.json`, `pack.md` = ใบจริงที่จับเวลาแล้ว (มีเฉพาะ train) · เสียงไม่อยู่ใน git ดู `MEDIA.md` |
| `analysis/` | วิเคราะห์ใบจริงของ train ทีละบรรยาย (ทำไมตัดตรงนั้น) |
| `style_guide.md` · `stats.json` · `stats_extra.json` | สรุปสไตล์และสถิติจาก train |
| `runs/<run>/` | ผลแต่ละรอบ · `jobN/` = 1 บรรยาย (cutsheet.txt ที่ AI เขียน · final.txt หลังจับเวลา · notes.md) · `summary.json` คะแนน · `_map.json` บอกว่า job ไหนคือบรรยายไหน · 🔴 `_sealed.json` = ผลรายคลิปของ test |
| `runs/_prompt_tpl.txt` | คำสั่งที่ส่งให้ผู้ทำใบตัด (subagent) · `{ROOT}` `{JOB}` เติมโดย `scripts/mktask.py` |
| `scripts/` | `score.py` ให้คะแนน · `run_eval.py` วงจร prep→post→score · `p3post.py` โหวต/งบ/อาหรับ (เฟส 3) · `prepare.py` โหลดเสียง+บทถอด · อื่นๆ ใช้ตอนสร้างข้อมูล |
| `iterations.md` | บันทึกทุกรอบที่ทดลอง (เฟส 2–3) |
| `phase2_report.md` | สรุปเฟส 2 · `QUEUE.md` `QUEUE_p3.md` = คิวงานเก่า (ปิดแล้ว) |
| `docs/scoring.md` | วิธีคิดคะแนน |

## ติดตั้ง
- Python 3.11 + `pip install numpy`
- ffmpeg/ffprobe ใน PATH (ใช้ตอน render คลิปและคำนวณช่องเสียง)
- yt-dlp (ใช้เฉพาะตอนสร้างไฟล์เสียงใหม่)
- Windows: ตั้ง `PYTHONIOENCODING=utf-8` ก่อนรัน ไม่งั้นพิมพ์ภาษาไทยไม่ออก

## รันการให้คะแนน
```bash
# ให้คะแนนรอบที่มีอยู่แล้ว (เช่น v8 รอบ a)
python scripts/run_eval.py score r8a

# รอบใหม่: เตรียมโฟลเดอร์ (ไม่บอกชื่อบรรยาย) → ให้ผู้ทำใบตัดเขียน cutsheet.txt → จับเวลา → ให้คะแนน
python scripts/run_eval.py prep r12 dev
python scripts/mktask.py _prompt_tpl.txt r12 job1        # เขียน runs/r12/job1/_task.md
#   ปล่อย subagent ด้วย prompt: "อ่านคำสั่งงานทั้งหมดในไฟล์ <path _task.md> แล้วทำตามนั้นให้จบ ไม่ต้องถาม ตอบไทย"
python scripts/run_eval.py post r12
python scripts/run_eval.py score r12

# ให้คะแนนใบตัดไฟล์เดียว
python scripts/score.py --gt cutsheets.json --lecture L07 --pred my_cutsheet.txt

# โหวตหลายรอบ / งบ / อาหรับ (ประเมินในเครื่อง ไม่ใช้โทเคน)
python scripts/p3post.py eval r8a,r8b,r8c AB
```
`prep`, `post` และ `score` ต้องมี `lectures/Lxx/transcript.txt` + `words_yt.json` ซึ่งอยู่ในรีโพแล้ว ไม่ต้องมีไฟล์เสียง
ไฟล์เสียงต้องใช้แค่ตอน render คลิปร่าง กับตอนสร้าง caption_gaps ใหม่

ผู้ทำใบตัด 1 ตัวใช้ราว 220k–360k โทเคน ให้ปล่อยพร้อมกันไม่เกิน 3 ตัว

## สร้างไฟล์เสียง / บทถอดใหม่
ดู `MEDIA.md` (ลิงก์ YouTube ทุกบรรยาย และคำสั่ง `prepare.py`, `render.py`)
