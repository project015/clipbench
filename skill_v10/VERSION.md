# skill clipcut — ฉบับ v10 (เฟส 4 ข้อ B · 1/12/2026)

- v10 = v8 แยกเป็น 2 ขั้น + สอนด้วยตัวอย่างเต็มแทนกฎเป็นหลัก
  - ขั้น 1 เสนอหัวข้อ 12–15 (`topics.json`) + `auto_pick` ที่ AI เลือกเอง
  - ขั้น 2 ทำใบตัดเฉพาะหัวข้อที่ถูกเลือก (`selected.json`)
  - ตัวอย่าง = train 2 เรื่องที่เนื้อหาใกล้สุด (TF-IDF ตัวอักษร 3 ตัว · `scripts/p4.py`) · ไม่ใช้ dev/test เป็นตัวอย่าง
- กฎ v8 ย้ายเป็นเอกสารอ้างอิง `references/v8_rules.md` + `references/principles.md`
- วัด: `scripts/p4.py prep` → ขั้น 1 → `p4.py select RUN auto|oracle` → ขั้น 2 → `run_eval.py post/score RUNA|RUNO`
