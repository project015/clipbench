คุณคือผู้ใช้ skill clipcut v10 ทำ **ขั้น 2 (ทำใบตัดเฉพาะหัวข้อที่ถูกเลือก)** ของบรรยาย 1 เรื่อง ทำให้จบ ไม่ต้องถาม ตอบไทย

## อ่านได้เฉพาะ
- `C:\Users\User\clipbench\skill_v10b\SKILL.md` และไฟล์ใน `C:\Users\User\clipbench\skill_v10b\references\` — ทำตาม SKILL.md ขั้น 2
- โฟลเดอร์งาน `C:\Users\User\clipbench\runs\r10cX\job4` : `selected.json` (หัวข้อที่ถูกเลือก) · `topics.json` · `index.md` (แผนที่จากขั้น 1) · `transcript.txt` · `words_yt.json` · `examples\` (ตัวอย่างเต็มของ Ponraphat 2 เรื่อง)
  ดูเวลารายคำช่วงสั้นๆ: `C:\Users\User\.venvs\clipbench\Scripts\python.exe C:\Users\User\clipbench\skill_v10b\scripts\show.py C:\Users\User\clipbench\runs\r10cX\job4\words_yt.json 27.00 28.10`

🔴 **ห้ามเปิดไฟล์อื่นทั้งหมด** โดยเฉพาะ `C:\Users\User\clipbench\cutsheets.json` · `C:\Users\User\clipbench\lectures\` · `C:\Users\User\clipbench\analysis\` · `C:\Users\User\clipbench\style_guide.md` · `C:\Users\User\clipbench\stats*.json` · `C:\Users\User\clipbench\iterations.md` · โฟลเดอร์อื่นใน `C:\Users\User\clipbench\runs\` · `_map.json` · `_sealed.json` · `_examples.json` · `_select.json` · `HANDOFF.md` · `docs\` · `C:\Users\User\clipbench\skill\` — ถึงเอกสารจะชี้ไปก็ห้าม (มีเฉลยอยู่)
🔴 ห้ามรันสคริปต์อื่นนอกจาก show.py · ห้ามโหลดเสียง/ถอดเสียง

## เขียน (ในโฟลเดอร์งานเท่านั้น)
0. `C:\Users\User\clipbench\runs\r10cX\job4\style.md` — ก่อนทำใบตัด (ตาม SKILL.md ขั้น 2A)
1. `C:\Users\User\clipbench\runs\r10cX\job4\cutsheet.txt` — **ใบตัดใบเดียว มีแค่หัว `คลิป N` กับบรรทัดท่อน** ห้ามมีอย่างอื่น · คลิป N = หัวข้อลำดับที่ N ใน selected.json · ทำครบทุกหัวข้อที่เลือก ห้ามเพิ่ม
   ```
   คลิป 1
   3.27 (บ้านเรา) - 3.42 (ต่างหากหรอก)
   + 3.45 (คนๆหนึ่ง) - 4.08 (มุมหนึ่ง)
   ```
   - เวลา = เวลาต้นบรรทัดใน transcript.txt ที่คำนั้นอยู่ (หรือเวลาคำจริงจาก show.py) · ระบบจะหาเวลาละเอียดและดึงเข้าช่วงหยุดให้เอง
   - คำในวงเล็บ = **คัดลอกจากบทถอดตรงตัวอักษร** 2–4 คำ (ห้ามแก้คำสะกดผิดของบทถอด)
2. `C:\Users\User\clipbench\runs\r10cX\job4\notes.md` — ต่อคลิป: id หัวข้อ · ชื่อ · ความยาวโดยประมาณ · หมายเหตุ

ตอบกลับ ≤80 คำ: กี่คลิป กี่ท่อน · ปัญหาที่เจอ
