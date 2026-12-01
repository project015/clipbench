"""2C: สร้างชุดฟัง review.html (ไฟล์เดียว เปิดในเครื่อง) + ต่อเสียงคลิป pilot เป็น mp3 + ไฟล์ฟังรอยต่อ
  python work/pilot/build_review.py render LEC SUB     ต่อเสียงจาก <LEC>/<SUB>/aligned.json → <LEC>/clips/clipN.mp3 + jointN_K.mp3 + clips.json
  python work/pilot/build_review.py html               เขียน work/pilot/review.html (คลิป pilot ทุกเรื่องที่ render แล้ว + คลิปค้าง #7 #8)
mp3 ไม่ขึ้น git (ไฟล์ใหญ่ · ดู .gitignore) — review.html อ้างไฟล์แบบ relative จึงต้องเปิดจากโฟลเดอร์ work/pilot/ ในเครื่อง
"""
import json, re, subprocess, sys, tempfile
from pathlib import Path

P = Path(__file__).resolve().parent
ROOT = P.parents[1]
sys.path.insert(0, str(ROOT / "skill" / "scripts"))
import tc  # noqa

FADE = 0.01


def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)


def cut(audio, s, e, out):
    d = e - s
    ff("-ss", f"{s:.3f}", "-t", f"{d:.3f}", "-i", audio, "-ac", "1", "-ar", "44100",
       "-af", f"afade=t=in:d={FADE},afade=t=out:st={max(0, d - FADE):.3f}:d={FADE}", str(out))


def render(lec, sub):
    base = P / lec; audio = str(next(base.glob("audio.*")))
    clips = json.loads((base / sub / "aligned.json").read_text(encoding="utf-8"))["clips"]
    od = base / "clips"; od.mkdir(exist_ok=True)
    meta = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        for ci, c in enumerate(clips, 1):
            parts = []; offs = []; t = 0.0
            for k, g in enumerate(c["segs"]):
                f = td / f"c{ci}_{k}.wav"; cut(audio, g["cut_s"], g["cut_e"], f); parts.append(f)
                t += g["cut_e"] - g["cut_s"]; offs.append(round(t, 2))
            lst = td / f"c{ci}.txt"; lst.write_text("".join(f"file '{x.as_posix()}'\n" for x in parts), encoding="utf-8")
            ff("-f", "concat", "-safe", "0", "-i", str(lst), "-b:a", "96k", str(od / f"clip{ci}.mp3"))
            joints = []
            for k in range(len(c["segs"]) - 1):       # ท้ายท่อนก่อน 3 วิ + ต้นท่อนหลัง 3 วิ
                a, b = c["segs"][k], c["segs"][k + 1]
                fa, fb = td / "ja.wav", td / "jb.wav"
                cut(audio, max(a["cut_s"], a["cut_e"] - 3), a["cut_e"], fa)
                cut(audio, b["cut_s"], min(b["cut_e"], b["cut_s"] + 3), fb)
                lj = td / "j.txt"; lj.write_text(f"file '{fa.as_posix()}'\nfile '{fb.as_posix()}'\n", encoding="utf-8")
                jf = od / f"joint{ci}_{k + 1}.mp3"
                ff("-f", "concat", "-safe", "0", "-i", str(lj), "-b:a", "96k", str(jf))
                joints.append({"at": offs[k], "file": f"{lec}/clips/{jf.name}",
                               "label": f"ท่อน {k + 1} → {k + 2}: …{a.get('w2', '')} ‖ {b.get('w1', '')}…"})
            sheet = [c["name"]] + [("+ " if k else "") + f"{tc.fmt_dot(g['word_s'])} ({g['w1']}) - {tc.fmt_dot(g['word_e'])} ({g['w2']})"
                                   for k, g in enumerate(c["segs"])]
            meta.append({"n": ci, "file": f"{lec}/clips/clip{ci}.mp3", "dur": round(t, 1), "sheet": "\n".join(sheet),
                         "joints": joints, "flags": sorted({f for g in c["segs"] for f in g.get("flags", []) if "เฉือน" in f or "คำกำกับ" in f})})
            print(f"clip{ci}: {len(c['segs'])} ท่อน {t:.0f} วิ")
    (od / "clips.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")


# ---------- คลิปค้าง (มาจากบรรยาย test · ใบตัดจากหน้า Release phase4-clips · ห้ามใช้เป็นตัวอย่าง) ----------
def legacy():
    body = subprocess.run(["gh", "release", "view", "phase4-clips", "-R", "project015/clipbench", "--json", "body", "-q", ".body"],
                          capture_output=True, text=True, encoding="utf-8").stdout
    out = []
    for m in re.finditer(r"## `([^`]+)` — ([^\n]+)\n```\n(.*?)```", body, re.S):
        fn, desc, sheet = m.group(1), m.group(2), m.group(3).strip()
        segs = [(tc_to(a), tc_to(b)) for a, b in re.findall(r"([\d.]+) \([^)]*\) - ([\d.]+)", sheet)]
        t = 0.0; joints = []
        for k, (s, e) in enumerate(segs[:-1]):
            t += (e - s); joints.append({"at": round(t, 1), "label": f"ท่อน {k + 1} → {k + 2} (โดยประมาณ · ฟังจากในคลิป)"})
        out.append({"id": fn[:-4], "group": "issue #7 · เฟส 4 (v8 · สอบ test)", "title": desc, "file": f"clips/test/{fn}",
                    "sheet": sheet, "joints": joints, "note": "มาจากบรรยาย test — ฟังให้คะแนนได้ แต่จะไม่ถูกนำไปเป็นตัวอย่าง"})
    for fn, desc in (("ดี1_L17_คลิป13", "L17 คลิป 13 · ตรงคลิปจริง tIoU 0.73"), ("ดี2_L22_คลิป9", "L22 คลิป 9 · ตรงคลิปจริง tIoU 0.65"),
                     ("แย่1_L22_คลิป8", "L22 คลิป 8 · ตรงคลิปจริง tIoU 0.10")):
        out.append({"id": fn, "group": "issue #8 · เฟส 2 (v6 · สอบ test)", "title": desc, "file": f"clips/test/{fn}.mp3", "sheet": "",
                    "joints": [], "note": "ใบตัดอยู่ใน runs/tF (โฟลเดอร์ข้อสอบ ไม่ได้เปิด) · ฟังทั้งคลิปอย่างเดียว · ไม่ถูกนำไปเป็นตัวอย่าง"})
    return out


def tc_to(x):
    p = [int(v) for v in x.split(".")]
    return p[0] * 60 + p[1] if len(p) == 2 else p[0] * 3600 + p[1] * 60 + p[2]


def pilot_items():
    items = []
    for lec in sorted(d.name for d in P.iterdir() if (d / "clips" / "clips.json").exists()):
        title = (P / lec / "title.txt").read_text(encoding="utf-8").strip() if (P / lec / "title.txt").exists() else lec
        risks = json.loads((P / lec / "risks.json").read_text(encoding="utf-8")) if (P / lec / "risks.json").exists() else {}
        topics = json.loads((P / lec / "clip_titles.json").read_text(encoding="utf-8")) if (P / lec / "clip_titles.json").exists() else {}
        for c in json.loads((P / lec / "clips" / "clips.json").read_text(encoding="utf-8")):
            m, s = divmod(int(c["dur"]), 60)
            items.append({"id": f"{lec}_clip{c['n']}", "group": f"pilot · {title}", "title": " · ".join(x for x in (f"คลิป {c['n']}", topics.get(str(c['n']), ""), f"{m}:{s:02d}") if x),
                          "file": c["file"], "sheet": c["sheet"], "joints": c["joints"],
                          "note": " · ".join(risks.get(str(c["n"]), []))})
    return items


HTML = r"""<!doctype html>
<html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ฟังคลิปร่าง clipbench</title>
<style>
:root{--bg:#faf8f4;--fg:#1d1b18;--mut:#6b655c;--line:#e4ded3;--ok:#2f7d4f;--mid:#b7791f;--bad:#b3392f;--card:#fff}
@media (prefers-color-scheme:dark){:root{--bg:#171614;--fg:#ece8e1;--mut:#a39d93;--line:#34312c;--card:#211f1c}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:16px/1.55 "Sarabun","Noto Sans Thai",system-ui,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:12px 16px;display:flex;gap:12px;align-items:center;flex-wrap:wrap}
header h1{font-size:18px;margin:0;flex:1}#prog{color:var(--mut);font-size:14px}
button{font:inherit;cursor:pointer;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:8px;padding:6px 12px}
button:focus-visible{outline:2px solid var(--fg);outline-offset:2px}
main{max-width:860px;margin:0 auto;padding:16px}
h2{font-size:15px;color:var(--mut);margin:28px 0 8px;font-weight:600}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px;margin:10px 0}
.card.done{border-left:4px solid var(--mut)}.card[data-r="post"]{border-left-color:var(--ok)}.card[data-r="minor"]{border-left-color:var(--mid)}.card[data-r="bad"]{border-left-color:var(--bad)}
.t{font-weight:600;margin:0 0 6px}.note{color:var(--mut);font-size:14px;margin:4px 0 8px}
audio{width:100%;margin:6px 0}
pre{white-space:pre-wrap;background:var(--bg);border-radius:8px;padding:8px 10px;font-size:14px;margin:6px 0;font-family:ui-monospace,Consolas,monospace}
details summary{cursor:pointer;color:var(--mut);font-size:14px}
.joints{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}.joints button{font-size:13px;padding:4px 9px}
.rate{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
.rate button[aria-pressed="true"][data-v="post"]{background:var(--ok);color:#fff;border-color:var(--ok)}
.rate button[aria-pressed="true"][data-v="minor"]{background:var(--mid);color:#fff;border-color:var(--mid)}
.rate button[aria-pressed="true"][data-v="bad"]{background:var(--bad);color:#fff;border-color:var(--bad)}
.why{display:none;margin-top:8px}.card[data-r="minor"] .why,.card[data-r="bad"] .why{display:block}
.chips{display:flex;flex-wrap:wrap;gap:6px}.chips button{font-size:13px;padding:3px 10px;border-radius:999px}
.chips button[aria-pressed="true"]{background:var(--fg);color:var(--bg)}
input[type=text]{width:100%;margin-top:6px;font:inherit;padding:6px 8px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--fg)}
</style></head><body>
<header><h1>ฟังคลิปร่าง</h1><span id="prog"></span><button id="exp">ส่งออกผล (JSON)</button></header>
<main>
<p class="note">กดเล่นทั้งคลิป หรือกดปุ่มรอยต่อเพื่อฟังแค่ 3 วิก่อนและหลังจุดต่อ · ให้คะแนน 3 ระดับ · ถ้าไม่ใช่ "โพสต์ได้" เลือกเหตุผล (เลือกได้หลายข้อ) · ผลบันทึกในเบราว์เซอร์อัตโนมัติ ปิดแล้วเปิดใหม่ได้ · เสร็จแล้วกด "ส่งออกผล" แล้วส่งไฟล์ให้ Claude รัน <code>ingest_review.py</code></p>
<div id="list"></div></main>
<script>
const DATA = __DATA__;
const REASONS = ["ประเด็นไม่น่าทำ","เปิดไม่ดี","ปิดไม่ดี","รอยต่อสะดุด","ขาดบริบท","ยาวไป","สั้นไป"];
const KEY = "clipbench_review_v1";
const st = JSON.parse(localStorage.getItem(KEY) || "{}");
const save = () => { localStorage.setItem(KEY, JSON.stringify(st)); prog(); };
const prog = () => { const n = DATA.filter(d => st[d.id] && st[d.id].rating).length; document.getElementById("prog").textContent = `ให้คะแนนแล้ว ${n}/${DATA.length}`; };
const list = document.getElementById("list"); let grp = null;
for (const d of DATA) {
  if (d.group !== grp) { grp = d.group; const h = document.createElement("h2"); h.textContent = grp; list.append(h); }
  const s = st[d.id] || (st[d.id] = {rating: "", reasons: [], text: ""});
  const c = document.createElement("section"); c.className = "card"; c.dataset.r = s.rating || ""; if (s.rating) c.classList.add("done");
  c.innerHTML = `<p class="t"></p><p class="note"></p><audio controls preload="none"></audio><div class="joints"></div>
    <details><summary>ใบตัด</summary><pre></pre></details>
    <div class="rate"><button data-v="post">โพสต์ได้</button><button data-v="minor">แก้นิดหน่อย</button><button data-v="bad">ใช้ไม่ได้</button></div>
    <div class="why"><div class="chips"></div><input type="text" placeholder="พิมพ์สั้นๆ (ไม่บังคับ)"></div>`;
  c.querySelector(".t").textContent = d.title; c.querySelector(".note").textContent = d.note || "";
  if (!d.note) c.querySelector(".note").remove();
  const au = c.querySelector("audio"); au.src = d.file;
  if (d.sheet) c.querySelector("pre").textContent = d.sheet; else c.querySelector("details").remove();
  const J = c.querySelector(".joints");
  d.joints.forEach((j, i) => { const b = document.createElement("button"); b.textContent = `ฟังรอยต่อ ${i + 1}`; b.title = j.label;
    b.onclick = () => { if (j.file) { const a = new Audio(j.file); a.play(); return; }
      au.currentTime = Math.max(0, j.at - 3); au.play(); const stop = () => { if (au.currentTime >= j.at + 3) { au.pause(); au.removeEventListener("timeupdate", stop); } }; au.addEventListener("timeupdate", stop); };
    J.append(b); });
  if (!d.joints.length) J.remove();
  c.querySelectorAll(".rate button").forEach(b => { b.setAttribute("aria-pressed", s.rating === b.dataset.v);
    b.onclick = () => { s.rating = b.dataset.v; c.dataset.r = s.rating; c.classList.add("done");
      c.querySelectorAll(".rate button").forEach(x => x.setAttribute("aria-pressed", x === b)); save(); }; });
  const ch = c.querySelector(".chips");
  for (const r of REASONS) { const b = document.createElement("button"); b.textContent = r; b.setAttribute("aria-pressed", s.reasons.includes(r));
    b.onclick = () => { const i = s.reasons.indexOf(r); i < 0 ? s.reasons.push(r) : s.reasons.splice(i, 1); b.setAttribute("aria-pressed", s.reasons.includes(r)); save(); }; ch.append(b); }
  const inp = c.querySelector("input"); inp.value = s.text; inp.oninput = () => { s.text = inp.value; save(); };
  list.append(c);
}
prog();
document.getElementById("exp").onclick = () => {
  const out = {exported: new Date().toISOString(), items: DATA.map(d => ({id: d.id, group: d.group, title: d.title, file: d.file, ...st[d.id]}))};
  const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([JSON.stringify(out, null, 1)], {type: "application/json"}));
  a.download = `review_${new Date().toISOString().slice(0, 10)}.json`; a.click();
};
</script></body></html>"""


def html():
    data = pilot_items() + legacy()
    (P / "review.html").write_text(HTML.replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")
    print("review.html:", len(data), "คลิป")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "render": render(sys.argv[2], sys.argv[3])
    elif cmd == "html": html()
