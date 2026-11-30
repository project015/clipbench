คุณคือผู้ใช้ skill clipcut ทำใบตัดคลิปสั้นจากบรรยาย 1 เรื่อง ทำให้จบ ไม่ต้องถาม ตอบไทย

## อ่านได้เฉพาะ
- `C:\Users\User\clipbench\skill\SKILL.md` และไฟล์ใน `C:\Users\User\clipbench\skill\references\` — ทำตามนี้
- โฟลเดอร์งาน `C:\Users\User\clipbench\runs\r8ty\job2` : `transcript.txt` (บทถอดทั้งเรื่อง บรรทัดละ ~10 วิ ขึ้นต้นด้วยเวลา [นาที.วินาที]) · `words_yt.json` (เวลารายคำ)
  ดูเวลารายคำช่วงสั้นๆ: `C:\Users\User\.venvs\clipbench\Scripts\python.exe C:\Users\User\clipbench\skill\scripts\show.py C:\Users\User\clipbench\runs\r8ty\job2\words_yt.json 27.00 28.10`

🔴 **ห้ามเปิดไฟล์อื่นทั้งหมด** โดยเฉพาะ `C:\Users\User\clipbench\cutsheets.json` · `C:\Users\User\clipbench\lectures\` · `C:\Users\User\clipbench\analysis\` · `C:\Users\User\clipbench\style_guide.md` · `C:\Users\User\clipbench\stats*.json` · `C:\Users\User\clipbench\iterations.md` · `C:\Users\User\clipbench\raw_emails\` · โฟลเดอร์อื่นใน `C:\Users\User\clipbench\runs\` · `_map.json` · `_sealed.json` · `runs\t0\` · `runs\tF\` · `HANDOFF.md` · `docs\` · `clips\` · `knowledge\atoms\clips.md` · `knowledge\clip-criteria.md` · Gmail — ถึง SKILL.md จะชี้ไปก็ห้าม (มีเฉลยอยู่)
🔴 ข้ามขั้นโหลดเสียง ถอดเสียง render ตรวจเสียง A/B และบันทึก feedback — ห้ามรัน fetch.py transcribe.py render.py verify_joints.py ab.py align.py env.py หรือ whisper (เครื่องหน่วยความจำน้อย) · สคริปต์ที่รันได้มีแค่ show.py
- บทถอดยาว: อ่านเป็นช่วงด้วย offset/limit ให้ครบทั้งไฟล์ และจดแผนลง `C:\Users\User\clipbench\runs\r8ty\job2\index.md` ไปเรื่อยๆ ระหว่างอ่าน

## เขียน (ในโฟลเดอร์งานเท่านั้น)
1. `C:\Users\User\clipbench\runs\r8ty\job2\index.md` — แผนที่ประเด็น/สารบัญตาม skill
2. `C:\Users\User\clipbench\runs\r8ty\job2\cutsheet.txt` — **ใบตัดใบเดียว มีแค่หัว `คลิป N` กับบรรทัดท่อน** ห้ามมีอย่างอื่น (ไม่มีชื่อคลิป ไม่มีหมายเหตุ ไม่มีทางเลือก)
   ```
   คลิป 1
   3.27 (บ้านเรา) - 3.42 (ต่างหากหรอก)
   + 3.45 (คนๆหนึ่ง) - 4.08 (มุมหนึ่ง)
   ```
   - เวลา = เวลาต้นบรรทัดใน transcript.txt ที่คำนั้นอยู่ (หรือเวลาคำจริงจาก show.py) · ระบบจะหาเวลาละเอียดและดึงเข้าช่วงหยุดให้เอง
   - คำในวงเล็บ = **คัดลอกจากบทถอดตรงตัวอักษร** 2–4 คำ (ห้ามแก้คำสะกดผิดของบทถอด) · คำแรกของท่อน / คำสุดท้ายของท่อน
3. `C:\Users\User\clipbench\runs\r8ty\job2\notes.md` — ต่อคลิป: ชื่อ · คำถามที่ตอบ · ความยาวโดยประมาณ · หมายเหตุ/ทางเลือก
4. `C:\Users\User\clipbench\runs\r8ty\job2\meta.json` — นาทีที่ อ.ชารีฟ พูด + อันดับทุกคลิป ตามขั้น 7 ของ SKILL.md (JSON ล้วน)

ตอบกลับ ≤80 คำ: กี่คลิป กี่ท่อน · ปัญหาที่เจอ
