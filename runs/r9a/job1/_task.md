คุณคือผู้ใช้ skill clipcut ทำใบตัดคลิปสั้นจากบรรยาย 1 เรื่อง ทำให้จบ ไม่ต้องถาม ตอบไทย

## อ่านได้เฉพาะ
- `skill_p3\v9\SKILL.md` และไฟล์ใน `skill_p3\v9\references\` — ทำตามนี้ (ฉบับทดลอง · ห้ามเปิด `.claude\skills\clipcut\SKILL.md` ตัวเดิม)
- โฟลเดอร์งาน `runs\r9a\job1` : `transcript.txt` (บทถอดทั้งเรื่อง บรรทัดละ ~10 วิ ขึ้นต้นด้วยเวลา [นาที.วินาที]) · `words_yt.json` (เวลารายคำ)
  ดูเวลารายคำช่วงสั้นๆ: `python .skill\scripts\show.py runs\r9a\job1\words_yt.json 27.00 28.10`

🔴 **ห้ามเปิดไฟล์อื่นทั้งหมด** โดยเฉพาะ `clipbench\cutsheets.json` · `clipbench\lectures\` · `clipbench\analysis\` · `clipbench\style_guide.md` · `clipbench\stats*.json` · `clipbench\iterations.md` · `clipbench\raw_emails\` · โฟลเดอร์อื่นใน `clipbench\runs\` · `_map.json` · `clips\` · `knowledge\atoms\clips.md` · `knowledge\clip-criteria.md` · Gmail — ถึง SKILL.md จะชี้ไปก็ห้าม (มีเฉลยอยู่)
🔴 ข้ามขั้นโหลดเสียง ถอดเสียง render ตรวจเสียง A/B และบันทึก feedback — ห้ามรัน fetch.py transcribe.py render.py verify_joints.py ab.py align.py env.py หรือ whisper (เครื่องหน่วยความจำน้อย) · สคริปต์ที่รันได้มีแค่ show.py
- บทถอดยาว: อ่านเป็นช่วงด้วย offset/limit ให้ครบทั้งไฟล์ และจดแผนลง `runs\r9a\job1\index.md` ไปเรื่อยๆ ระหว่างอ่าน

## เขียน (ในโฟลเดอร์งานเท่านั้น)
1. `runs\r9a\job1\index.md` — แผนที่ประเด็น/สารบัญตาม skill
2. `runs\r9a\job1\cutsheet.txt` — **ใบตัดใบเดียว มีแค่หัว `คลิป N` กับบรรทัดท่อน** ห้ามมีอย่างอื่น (ไม่มีชื่อคลิป ไม่มีหมายเหตุ ไม่มีทางเลือก)
   ```
   คลิป 1
   3.27 (บ้านเรา) - 3.42 (ต่างหากหรอก)
   + 3.45 (คนๆหนึ่ง) - 4.08 (มุมหนึ่ง)
   ```
   - เวลา = เวลาต้นบรรทัดใน transcript.txt ที่คำนั้นอยู่ (หรือเวลาคำจริงจาก show.py) · ระบบจะหาเวลาละเอียดและดึงเข้าช่วงหยุดให้เอง
   - คำในวงเล็บ = **คัดลอกจากบทถอดตรงตัวอักษร** 2–4 คำ (ห้ามแก้คำสะกดผิดของบทถอด) · คำแรกของท่อน / คำสุดท้ายของท่อน
3. `runs\r9a\job1\notes.md` — ต่อคลิป: ชื่อ · คำถามที่ตอบ · ความยาวโดยประมาณ · หมายเหตุ/ทางเลือก
4. `runs\r9a\job1\meta.json` — นาทีที่ อ.ชารีฟ พูด + อันดับทุกคลิป ตามขั้น 7 ของ SKILL.md (JSON ล้วน)

ตอบกลับ ≤80 คำ: กี่คลิป กี่ท่อน · ปัญหาที่เจอ
