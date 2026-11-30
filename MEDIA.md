# ไฟล์สื่อ (ไม่อยู่ใน git) — คืออะไร มาจากไหน สร้างใหม่ยังไง

ไฟล์เสียงรวมกันราว 1.3 GB จึงไม่ขึ้น git ทุกไฟล์สร้างใหม่ได้จาก YouTube ด้วยสคริปต์ในรีโพ

## ไฟล์ที่ไม่อยู่ใน git
| ไฟล์ | คืออะไร | สร้างด้วย | จำเป็นเมื่อ |
|---|---|---|---|
| `lectures/Lxx/audio.m4a` (บางเรื่องเป็น .webm) | เสียงบรรยาย คุณภาพต่ำสุดที่ YouTube มี (~25–80 MB) | `prepare.py` | render คลิปร่าง · สร้าง `caption_gaps.json` ใหม่ |
| `lectures/Lxx/audio.th.vtt` | คำบรรยายอัตโนมัติภาษาไทยของ YouTube (ต้นทางของ words_yt.json) | `prepare.py` | สร้าง `words_yt.json` / `transcript.txt` ใหม่เท่านั้น |
| `final_clips/*.mp3` | คลิปร่าง 3 ไฟล์จากการสอบ test เฟส 2 (v6) ให้ Ponraphat ฟัง | `render.py` (ด้านล่าง) | ฟังตรวจ |
| `runs/*/jobN/{transcript.txt,words_yt.json}` | สำเนาของ `lectures/Lxx/` ที่ `run_eval.py prep` ทำให้ (ไม่บอกชื่อบรรยาย) | `run_eval.py prep` | ตอนรันรอบใหม่ |

ไฟล์ที่**อยู่ใน git แล้ว**: `transcript.txt` · `words_yt.json` · `caption_gaps.json` (คำนวณจากเสียงไว้แล้ว) · `aligned.json` · `pack.md`
คือการให้คะแนนกับการรันผู้ทำใบตัดใช้ได้เลยโดยไม่ต้องโหลดเสียง

## ลิงก์ YouTube ของแต่ละบรรยาย
| id | ชุด | YouTube | ยาว | สถานะ |
|---|---|---|---|---|
| L01 | train | https://www.youtube.com/watch?v=wNury7QVuhQ | 1:47 | ✅ |
| L02 | train | https://www.youtube.com/watch?v=WTtH6ndsvNw | 1:36 | ✅ |
| L03 | test | https://www.youtube.com/watch?v=lU5wli0HzhY | 1:48 | ✅ |
| L04 | dev | https://www.youtube.com/watch?v=Co_O8GU7Mhg | 4:38 | ✅ |
| L05 | train | https://www.youtube.com/watch?v=pPEU-pB3vF4 | — | ❌ วิดีโอเป็น private โหลดไม่ได้ |
| L06 | train | https://www.youtube.com/watch?v=vNWE703xRL4 | 2:06 | ✅ |
| L07 | dev | https://www.youtube.com/watch?v=pIoZVEfv44k | 2:31 | ✅ |
| L08 | train | https://www.youtube.com/watch?v=K6YJ-mv5EKE | 2:09 | ✅ |
| L09 | train | — | — | ❌ อีเมลใบตัดไม่มีลิงก์ |
| L10 | train | — | — | ❌ อีเมลใบตัดไม่มีลิงก์ |
| L11 | dev | https://www.youtube.com/watch?v=wTQeySeZQT0 | 2:19 | ✅ |
| L12 | test (แยก) | https://www.youtube.com/watch?v=tXqa3r9vRYg | 2:17 | ✅ |
| L13 | train | https://www.youtube.com/watch?v=f0fXGxPcdf8 | 2:11 | ✅ |
| L14 | train | https://www.youtube.com/watch?v=Q2ZRS7RKQk4 | 2:29 | ✅ |
| L15 | train | https://www.youtube.com/watch?v=m_L791y7bmE | 1:55 | ✅ |
| L16 | train | https://www.youtube.com/watch?v=JTLa3eyaGPk | 2:52 | ✅ |
| L17 | test | https://www.youtube.com/watch?v=3GIugLohlUA | 4:46 | ✅ |
| L18 | dev | https://www.youtube.com/watch?v=W0ScRC-jSNo | 2:09 | ✅ |
| L19 | test | https://www.youtube.com/watch?v=q6-_ZITBZDs | 1:43 | ✅ |
| L20 | train | https://www.youtube.com/watch?v=9Cicir4H3Z0 | 5:12 | ✅ |
| L21 | train | https://www.youtube.com/watch?v=kEZTy5O44a4 | 5:13 | ✅ |
| L22 | test | https://www.youtube.com/watch?v=LSjUvu-n7ws | 3:01 | ✅ |
| L23 | train | https://www.youtube.com/watch?v=VjUWgMXNgeI | 2:53 | ✅ |

ข้อมูลเดียวกันอยู่ใน `cutsheets.json` (`youtube_url`) และ `prepare_status.json` (ความยาวเป็นวินาที)

## คำสั่งสร้างใหม่
ต้องมี `yt-dlp` และ `ffmpeg`/`ffprobe` ใน PATH (`pip install yt-dlp`)

```bash
# เสียง + คำบรรยาย + words_yt.json + transcript.txt (ข้ามเรื่องที่มีไฟล์ครบแล้ว)
python scripts/prepare.py --split train
python scripts/prepare.py --split test
python scripts/prepare.py --only L07,L04        # เฉพาะบางเรื่อง
```
- 🔴 **clone ใหม่แล้วต้องการแค่เสียง ห้ามใช้ `prepare.py`** — มันข้ามเฉพาะเรื่องที่มีทั้งเสียงและ words_yt.json ถ้าขาดเสียงมันจะโหลดคำบรรยายใหม่แล้ว**เขียนทับ** `words_yt.json` / `transcript.txt` ซึ่ง YouTube อาจสร้างใหม่จนเวลาคลาดจากที่ใช้ให้คะแนนมาตลอด
  ให้โหลดเสียงอย่างเดียวแทน
  `yt-dlp -f "worstaudio[acodec!=none]/bestaudio" -o "lectures/L07/audio.%(ext)s" --no-playlist <URL>`
- yt-dlp รุ่นใหม่เตือนว่าต้องมี JS runtime (ดู https://github.com/yt-dlp/yt-dlp/wiki/EJS) ถ้าโหลดไม่ได้ให้ติดตั้ง deno หรือ node ตามลิงก์นั้น
- `aligned.json` ของ train: `python scripts/align_all.py` (ต้องมีเสียง)
- `caption_gaps.json`: คำนวณโดย `scripts/p3lib.py` (`caption_gaps(lid)`) ใช้เสียง ถ้ามีไฟล์อยู่แล้วจะอ่านจากไฟล์

### คลิปร่าง `final_clips/`
มาจากการสอบ test ครั้งสุดท้ายของเฟส 2 (`runs/tF`) · job2 = L17 · job4 = L22 (ดู `runs/tF/_map.json`)
```bash
python skill/scripts/render.py runs/tF/job2/aligned.json out_L17 --clip "คลิป 13"   # → ดี1_L17_คลิป13
python skill/scripts/render.py runs/tF/job4/aligned.json out_L22 --clip "คลิป 9"    # → ดี2_L22_คลิป9
python skill/scripts/render.py runs/tF/job4/aligned.json out_L22 --clip "คลิป 8"    # → แย่1_L22_คลิป8
```
ใช้ไฟล์ `<คลิป>_ร่าง.mp3` ที่ได้ (ต้องมี `lectures/L17/audio.*` และ `lectures/L22/audio.*` ก่อน)
