"""สถิติเสริมสำหรับ style_guide (train เท่านั้น)"""
import json,sys,statistics as st
from collections import Counter
sys.stdout.reconfigure(encoding='utf-8')
d=json.load(open('cutsheets.json',encoding='utf-8')); tr=json.load(open('split.json',encoding='utf-8'))['train']
L=[l for l in d['lectures'] if l['id'] in tr]
def ov(a,b): return max(0,min(a[1],b[1])-max(a[0],b[0]))
out={}
# ใช้วัตถุดิบซ้ำข้ามคลิป
pairs=reuse=0; ex=[]
for l in L:
    cs=l['clips']
    for i in range(len(cs)):
        for j in range(i+1,len(cs)):
            o=sum(ov((a['start'],a['end']),(b['start'],b['end'])) for a in cs[i]['segments'] for b in cs[j]['segments'])
            pairs+=1
            if o>=1: reuse+=1; ex.append(f"{l['id']} คลิป {cs[i]['clip_no']}&{cs[j]['clip_no']} ซ้อน {o:.0f} วิ")
out['clip_pairs_sharing_material_pct']=round(100*reuse/pairs,1); out['reuse_examples']=ex[:12]
out['lectures_with_reuse']=sorted({e.split()[0] for e in ex})
# ท่อนยาวที่สุดอยู่ครึ่งหลังของคลิปไหม
pos=[]; first_short=0; n=0
for l in L:
    for c in l['clips']:
        s=c['segments']
        if len(s)<3: continue
        n+=1; k=max(range(len(s)),key=lambda i:s[i]['duration']); pos.append(k/(len(s)-1))
        if s[0]['duration']<=st.median([x['duration'] for x in s]): first_short+=1
out['longest_seg_in_second_half_pct']=round(100*sum(1 for p in pos if p>0.5)/len(pos),1)
out['first_seg_not_longer_than_median_pct']=round(100*first_short/n,1); out['n_clips_ge3']=n
# micro ≤3 วิ: อยู่ตำแหน่งไหน
mic=Counter(); tot=0
for l in L:
    for c in l['clips']:
        s=c['segments']
        for i,x in enumerate(s):
            if x['duration']<=3:
                tot+=1; mic['first' if i==0 else 'last' if i==len(s)-1 else 'middle']+=1
out['micro_le3s_count']=tot; out['micro_position_pct']={k:round(100*v/tot,1) for k,v in mic.items()}
# คำแรกของท่อน: คำเชื่อม
conn=['เพราะฉะนั้น','แต่','ก็','แล้ว','ทีนี้','เนี่ย','นี่','อย่างที่','คือ','และ']
fw=Counter(); ftot=0; open_conn=Counter(); oc=0
for l in L:
    for c in l['clips']:
        for i,x in enumerate(c['segments']):
            w=x['first_word']; ftot+=1
            for k in conn:
                if w.startswith(k): fw[k]+=1; 
            if i==0:
                oc+=1
                for k in conn:
                    if w.startswith(k): open_conn[k]+=1
out['seg_first_word_connector_pct']={k:round(100*v/ftot,1) for k,v in fw.most_common()}
out['clip_open_connector_pct']={k:round(100*v/oc,1) for k,v in open_conn.most_common()}
lw=Counter(); 
for l in L:
    for c in l['clips']:
        lw[c['segments'][-1]['first_word'][:8]]+=0
out['close_seg_starts_with_เพราะฉะนั้น_pct']=round(100*sum(1 for l in L for c in l['clips'] if c['segments'][-1]['first_word'].startswith('เพราะฉะนั้น'))/sum(len(l['clips']) for l in L),1)
out['any_seg_starts_เพราะฉะนั้น_clips_pct']=round(100*sum(1 for l in L for c in l['clips'] if any(x['first_word'].startswith('เพราะฉะนั้น') for x in c['segments']))/sum(len(l['clips']) for l in L),1)
json.dump(out,open('stats_extra.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
print(json.dumps(out,ensure_ascii=False,indent=0))
