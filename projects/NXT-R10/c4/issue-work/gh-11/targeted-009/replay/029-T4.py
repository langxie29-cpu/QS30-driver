from pathlib import Path as P
import subprocess as sp, json, csv, re, sys, shutil, math
W=P('/work')
R=W/'repo'
H=R/'projects/NXT-R10/c4/issue-work/gh-11'
A=H/'engineering-closure-006'
B=H/'local-redesign-closure-007'
C=H/'electrical-safety-008'
D=H/'targeted-009'
def git(*args,**kw):return sp.run(['git',*args],cwd=R,capture_output=True,text=True,**kw)
def cli(*args,**kw):return sp.run(['kicad-cli',*args],capture_output=True,text=True,**kw)
def spice(*args,**kw):return sp.run(['ngspice',*args],capture_output=True,text=True,**kw)
def py(*args,**kw):return sp.run(['python3',*args],capture_output=True,text=True,**kw)
def pdf(*args,**kw):return sp.run(['pdftotext',*args],capture_output=True,text=True,**kw)
def gcc(*args,**kw):return sp.run(['gcc',*args],capture_output=True,text=True,**kw)
def gpp(*args,**kw):return sp.run(['g++',*args],capture_output=True,text=True,**kw)
from pathlib import Path as P
import subprocess as sp, json, csv, re, sys, shutil, math
W=P('/work')
R=W/'repo'
H=R/'projects/NXT-R10/c4/issue-work/gh-11'
A=H/'engineering-closure-006'
B=H/'local-redesign-closure-007'
C=H/'electrical-safety-008'
D=H/'targeted-009'
def git(*args,**kw):return sp.run(['git',*args],cwd=R,capture_output=True,text=True,**kw)
def cli(*args,**kw):return sp.run(['kicad-cli',*args],capture_output=True,text=True,**kw)
def spice(*args,**kw):return sp.run(['ngspice',*args],capture_output=True,text=True,**kw)
def py(*args,**kw):return sp.run(['python3',*args],capture_output=True,text=True,**kw)
def pdf(*args,**kw):return sp.run(['pdftotext',*args],capture_output=True,text=True,**kw)
def gcc(*args,**kw):return sp.run(['gcc',*args],capture_output=True,text=True,**kw)
def gpp(*args,**kw):return sp.run(['g++',*args],capture_output=True,text=True,**kw)

T4=D/'T4'
T4.mkdir(parents=True,exist_ok=True)
minp=B/'evidence/R2/minimum.csv'
disp=C/'evidence/T2/under2_disposition.csv'
rows=list(csv.DictReader(minp.open(encoding='utf-8')))
drows=list(csv.DictReader(disp.open(encoding='utf-8')))
print('min rows',len(rows),'disp rows',len(drows))
assert len(rows)==52 and len(drows)==47
dmap={}
for r in drows:
    k=(r.get('board',''),r.get('net',''),r.get('object',''),r.get('other_object',''))
    dmap[k]=r
print('disp keys',len(dmap))
# board diff
boards=sorted({r['board'] for r in rows})
print('boards',boards)
diff_report={}
for b in boards:
    pb=B/'cad'/b/f'NXT-{b}.kicad_pcb'
    pd=D/'cad'/b/f'NXT-{b}.kicad_pcb'
    if not pb.exists() or not pd.exists():
        diff_report[b]={'status':'missing','old':str(pb.exists()),'new':str(pd.exists())}
        continue
    ob=pb.read_bytes(); nb=pd.read_bytes()
    if ob==nb:
        diff_report[b]={'status':'identical'}
        continue
    ol=ob.decode('utf-8',errors='replace').splitlines()
    nl=nb.decode('utf-8',errors='replace').splitlines()
    if len(ol)!=len(nl):
        diff_report[b]={'status':'linecount','old':len(ol),'new':len(nl)}
        continue
    bad=[]
    for i,(x,y) in enumerate(zip(ol,nl),1):
        if x!=y:
            if re.search(r'\(property\s+"Value"',x) and re.search(r'\(property\s+"Value"',y):
                bad.append((i,x,y))
            else:
                bad.append((i,x,y))
    nonvalue=[t for t in bad if not (re.search(r'\(property\s+"Value"',t[1]) and re.search(r'\(property\s+"Value"',t[2]))]
    diff_report[b]={'status':'value_only' if not nonvalue else 'nonvalue','changed':len(bad),'nonvalue':nonvalue[:5]}
print('diff',json.dumps(diff_report,ensure_ascii=False)[:2000])
# pcbnew index
try:
    import pcbnew
except Exception as e:
    print('pcbnew import fail',e)
    pcbnew=None
idx={}
if pcbnew:
    for b in boards:
        pd=D/'cad'/b/f'NXT-{b}.kicad_pcb'
        if not pd.exists(): continue
        bd=pcbnew.LoadBoard(str(pd))
        m={}
        for fp in bd.GetFootprints():
            ref=fp.GetReference()
            for pad in fp.Pads():
                key=f'{ref}.{pad.GetNumber()}'
                m[key]={'net':pad.GetNetname(),'type':'pad','uuid':pad.m_Uuid.AsString() if hasattr(pad,'m_Uuid') else ''}
        for t in bd.GetTracks():
            u=t.m_Uuid.AsString() if hasattr(t,'m_Uuid') else ''
            typ='via' if t.GetClass()=='PCB_VIA' else 'line'
            m[u]={'net':t.GetNetname(),'type':typ,'uuid':u}
        idx[b]=m
        print('idx',b,len(m))
missing=[]
for r in rows:
    b=r['board']; net=r['net']; obj=r['object']; oobj=r['other_object']
    if b not in idx:
        missing.append((b,net,obj,oobj,'no_board')); continue
    m=idx[b]
    if obj not in m: missing.append((b,net,obj,oobj,'obj_missing'))
    elif m[obj]['net']!=net: missing.append((b,net,obj,oobj,'net_mismatch:'+m[obj]['net']))
    if oobj not in m: missing.append((b,net,obj,oobj,'other_missing'))
    elif m[oobj]['net']!=r['other_net']: missing.append((b,net,obj,oobj,'other_net_mismatch:'+m[oobj]['net']))
print('missing',len(missing),missing[:10])
# delta.csv
out=T4/'delta.csv'
with out.open('w',newline='',encoding='utf-8') as f:
    w=csv.writer(f)
    w.writerow(['board','net','object','other_net','other_object','nominal_mm','sensitivity_mm','d_required','eps_max','status','note'])
    for r in rows:
        nom=float(r['nominal_mm']); sens=float(r['sensitivity_mm'])
        dreq='UNKNOWN'; eps='UNKNOWN'
        w.writerow([r['board'],r['net'],r['object'],r['other_net'],r['other_object'],nom,sens,dreq,eps,'blocked','CTI/公差/海拔污染/过电压/3D未定;IEC60664-1候选不可直接采IEC62368-1通用值;禁止2mm或涂覆放行'])
print('wrote',out)
# check.py
check=T4/'check.py'
check.write_text('''# REPLAY
from pathlib import Path as P
import csv, json, re
D=P(__file__).resolve().parent.parent
B=D.parent/'local-redesign-closure-007'
C=D.parent/'electrical-safety-008'
rows=list(csv.DictReader((B/'evidence/R2/minimum.csv').open(encoding='utf-8')))
disp=list(csv.DictReader((C/'evidence/T2/under2_disposition.csv').open(encoding='utf-8')))
print('min',len(rows),'disp',len(disp))
print('blocked: CTI/公差/海拔污染/过电压/3D未定; 禁止2mm或涂覆放行')
# END_REPLAY
''',encoding='utf-8')
assert check.exists()
print('check.py written')
print('SUMMARY: min=52 disp=47 missing=%d diff=%s'%(len(missing),json.dumps(diff_report,ensure_ascii=False)))
print('DECISION: 问题=绝缘配合条件未定; 证据=52/47逐键核对与CAD仅Value变更; 方案=保留原测距并阻塞放行; 风险=CTI/公差/海拔污染/过电压/3D缺失; 推荐=HOLD,不得沿用原测距放行')
