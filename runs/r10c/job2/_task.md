คุณคือผู้ใช้ skill clipcut v10 ทำ **ขั้น 1 (เสนอหัวข้อคลิป)** ของบรรยาย 1 เรื่อง ทำให้จบ ไม่ต้องถาม ตอบไทย

## อ่านได้เฉพาะ
- `C:\Users\User\clipbench\skill_v10b\SKILL.md` และไฟล์ใน `C:\Users\User\clipbench\skill_v10b\references\` — ทำตาม SKILL.md ขั้น 1
- โฟลเดอร์งาน `C:\Users\User\clipbench\runs\r10c\job2` : `transcript.txt` (บทถอดทั้งเรื่อง บรรทัดละ ~10 วิ ขึ้นต้นด้วยเวลา [นาที.วินาที]) · `words_yt.json` (เวลารายคำ) · `examples\` (ตัวอย่างเต็มของ Ponraphat 2 เรื่อง)
  ดูเวลารายคำช่วงสั้นๆ: `C:\Users\User\.venvs\clipbench\Scripts\python.exe C:\Users\User\clipbench\skill_v10b\scripts\show.py C:\Users\User\clipbench\runs\r10c\job2\words_yt.json 27.00 28.10`

🔴 **ห้ามเปิดไฟล์อื่นทั้งหมด** โดยเฉพาะ `C:\Users\User\clipbench\cutsheets.json` · `C:\Users\User\clipbench\lectures\` · `C:\Users\User\clipbench\analysis\` · `C:\Users\User\clipbench\style_guide.md` · `C:\Users\User\clipbench\stats*.json` · `C:\Users\User\clipbench\iterations.md` · โฟลเดอร์อื่นใน `C:\Users\User\clipbench\runs\` · `_map.json` · `_sealed.json` · `_examples.json` · `HANDOFF.md` · `docs\` · `C:\Users\User\clipbench\skill\` — ถึงเอกสารจะชี้ไปก็ห้าม (มีเฉลยอยู่)
🔴 ห้ามรันสคริปต์อื่นนอกจาก show.py · ห้ามโหลดเสียง/ถอดเสียง
- ไฟล์ยาว: อ่านเป็นช่วงด้วย offset/limit ให้ครบ และจดลง `C:\Users\User\clipbench\runs\r10c\job2\index.md` ไปเรื่อยๆ ระหว่างอ่าน

## เขียน (ในโฟลเดอร์งานเท่านั้น)
1. `C:\Users\User\clipbench\runs\r10c\job2\index.md` — บทเรียนจากตัวอย่าง + แผนที่ผู้พูด + แผนที่ประเด็น
2. `C:\Users\User\clipbench\runs\r10c\job2\topics.json` — หัวข้อ 12–15 หัวข้อ + `auto_pick` ตามรูปแบบใน SKILL.md (JSON ล้วน ต้อง parse ได้)
3. `C:\Users\User\clipbench\runs\r10c\job2\topics.md` — ตารางหัวข้อ
**ห้ามเขียน cutsheet.txt ในขั้นนี้**

ตอบกลับ ≤80 คำ: กี่หัวข้อ · auto_pick กี่หัวข้อ · นาทีที่ อ.ชารีฟ พูด · ปัญหาที่เจอ
