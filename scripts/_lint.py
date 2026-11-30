import re,sys,glob,os;sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0,'scripts'); import build_cutsheets as b
for f in sorted(glob.glob('raw_emails/*.txt')):
    mid=os.path.basename(f)[:-4]
    if mid in b.DUP or mid in b.SKIP: continue
    for i,l in enumerate(open(f,encoding='utf-8').read().split('\n---\n',1)[1].splitlines(),1):
        t=re.findall(b.TIME,l); n=len(b.find_segs(l))
        if t and len(t)!=2*n and 'รวมเวลา' not in l and 'youtu' not in l:
            print(mid,i,len(t),n,repr(l[:70]))
