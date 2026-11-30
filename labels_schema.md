# รูปแบบไฟล์ป้ายกำกับ `analysis/Lxx.labels.json` (ผู้วิเคราะห์เขียน · aggregate.py อ่าน)

```json
{
 "id": "L01",
 "lecture_topic": "หนึ่งบรรทัด",
 "clips": [
  {
   "clip_no": 1,
   "title": "ชื่อคลิปที่เหมาะ",
   "question": "คำถามที่คลิปตอบ หนึ่งบรรทัด",
   "opening": {"type": "<OPEN>", "seg": 1, "from": "<WHERE>", "quote": "คำพูดเปิด ≤15 คำ"},
   "closing": {"type": "<CLOSE>", "seg": 5, "from": "<WHERE>", "quote": "คำพูดปิด ≤15 คำ"},
   "segments": [{"n": 1, "function": "<FUNC>"}],
   "joints": [
    {"n": 1,
     "dropped": "ส่วนที่ตัดทิ้งพูดอะไร (ย่อ ≤20 คำ) — ถ้ากระโดดไกล/ถอยหลัง ให้บอกว่าข้ามอะไร",
     "drop_reason": ["<DROP>"],
     "adds": "ท่อนหลังเติมอะไรให้ท่อนก่อน (≤15 คำ)",
     "relation": "<REL>",
     "deixis": {"word": "คำเชื่อม/คำชี้หัวท่อนหลัง หรือ null", "same_referent": true, "note": ""},
     "arabic": "<AR>"}
   ]
  }
 ],
 "unused": [{"range": "12.30-18.05", "summary": "≤20 คำ", "reason": "<UNUSED>"}]
}
```

ค่าที่ใช้ได้ (เลือกจากรายการเท่านั้น · ไม่เข้าข่ายใช้ `other` แล้วอธิบายใน note/summary):
- `<OPEN>`: question (คำถาม) · claim (ข้ออ้าง/วิทยานิพนธ์) · counter_belief (สวนความเชื่อ) · command_warning (คำสั่ง/เตือน) · audience_target (ประกาศกลุ่มเป้าหมาย "สำหรับ…") · story (เริ่มเรื่องเล่า "มี…คนหนึ่ง") · evidence_intro (เกริ่นหลักฐาน/งานวิจัย/ตัวบท) · recap (อย่างที่เคยบอก) · self_check (ให้สำรวจตัวเอง) · definition (นิยาม) · other
- `<CLOSE>`: conclusion (สรุป "เพราะฉะนั้น…") · call_to_action (เรียกร้อง/ชวนทำ) · rhetorical_question (คำถามทิ้งท้าย) · punchline (ประโยคกระแทกสั้น) · dua (ดุอาอ์/อินชาอัลลอฮฺ) · evidence (จบด้วยตัวบท/หลักฐาน) · full_circle (ย้อนกลับประโยคเปิด) · example_end (จบที่ตัวอย่าง) · other
- `<WHERE>` ตำแหน่งในต้นฉบับ: early (20% แรกของบรรยาย) · middle · late (20% ท้าย) · qa (ช่วงถาม–ตอบ) — ใส่ "<WHERE>" ตามเวลาจริงของท่อน
- `<FUNC>`: open · question · definition · example · story · text (ตัวบทอายะฮฺ/หะดีษ/คำอ้าง) · explain · argument (ตอบข้อโต้แย้ง/ให้เหตุผล) · conclusion · close · bridge (ท่อนสั้นเชื่อม) · other
- `<DROP>` (เลือกได้หลายค่า): repeat (พูดซ้ำ) · stutter (ติดอ่าง/พูดผิดแล้วแก้) · off_topic (ออกนอกเรื่อง) · pause (เว้นจังหวะ/เงียบ) · dup_example (ตัวอย่างซ้ำ) · live_audience (พูดกับผู้ฟังเฉพาะหน้า/เวที/เวลา/ทักทาย) · back_reference (อ้างถึงสิ่งที่พูดไปก่อน/บรรยายก่อน) · source_detail (รายละเอียดแหล่ง ชื่อคน ชื่องาน) · arabic_only (ตัวบทอาหรับที่ไม่เก็บ) · other_speaker (เสียงคนอื่น) · unnecessary (ไม่จำเป็น/ยืด) · reorder (ไม่ได้ทิ้ง แค่ย้ายลำดับ — ใช้กับกระโดดถอยหลัง) · none (กระโดด ≤1 วิ)
- `<REL>`: continue (เล่าต่อ) · cause_effect · claim_evidence · question_answer · example_after_claim · claim_after_example · contrast · conclusion · repetition_merge (รวมคำพูดซ้ำ) · new_point · other
- `<AR>`: none (ไม่มีตัวบทอาหรับแถวรอยต่อ) · dropped_both (ตัดทั้งเสียงอาหรับและคำแปลทิ้ง) · kept_with_translation · translation_only (ตัดเสียงอาหรับ เก็บคำแปล) · arabic_only · unclear (บทถอดไม่พอจะรู้)
- `<UNUSED>`: intro_outro (เปิดงาน/ปิดงาน/ขอบคุณ) · logistics · other_speaker (พิธีกร/ผู้พูดอื่น) · repeat_of_used (ซ้ำกับที่ใช้แล้ว) · tangent · too_long_story · arabic_recitation · qa_low_value · audience_interaction · trailer (ตัวอย่างหน้าคลิป) · unknown
- `deixis.same_referent`: true = คำชี้ยังหมายถึงสิ่งเดิม · false = เปลี่ยนความหมาย/ลอย · null = ไม่มีคำชี้
