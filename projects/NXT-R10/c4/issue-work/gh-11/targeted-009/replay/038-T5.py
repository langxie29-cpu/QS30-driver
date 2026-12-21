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

def rd(p):
    return P(p).read_text(encoding='utf-8')

def wr(p,t):
    p=P(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(t,encoding='utf-8')

def rows(p):
    with open(p,newline='',encoding='utf-8') as f:
        return list(csv.DictReader(f))

def find_one(base,names):
    for n in names:
        for q in [base/n, base/'bom'/n, base/'T3'/n]:
            if q.exists(): return q
    hits=[]
    for q in base.rglob(names[0]):
        hits.append(q)
    return hits[0] if hits else None

# locate inputs
delta_p=find_one(D,['delta.csv'])
map_p=find_one(D,['mapping.csv'])
assert delta_p and map_p, ('missing inputs',delta_p,map_p)
delta=rows(delta_p); mapping=rows(map_p)
print('inputs',delta_p,map_p,'delta',len(delta),'mapping',len(mapping))

# index mapping by (board,ref)
midx={}
for m in mapping:
    b=m.get('board','').strip(); rf=m.get('ref','').strip()
    midx[(b,rf)]=m
    # also allow ref with prefix
    if '-' in rf:
        midx[(b,rf.split('-',1)[1])]=m

# schema: exact columns
SCHEMA=['board','ref','d_value','d_mpn','net_value','pcb_value','bom_value','net_mpn','bom_mpn','net_footprint','pcb_footprint','bom_footprint','system_qty','price_old','price_new','price_delta_total','status']
out=[]
for r in delta:
    b,ref=r['ref'].split('-',1)
    m=midx.get((b,ref)) or midx.get((b,r['ref']))
    assert m is not None, ('no mapping',b,ref)
    assert m['net_value']==m['pcb_value']==m['bom_value']==r['d_value'], ('value mismatch',b,ref,m['net_value'],m['pcb_value'],m['bom_value'],r['d_value'])
    assert m['net_mpn']==m['bom_mpn']==r['d_mpn'], ('mpn mismatch',b,ref,m['net_mpn'],m['bom_mpn'],r['d_mpn'])
    nf=m['net_footprint'].split(':')[-1]; pf=m['pcb_footprint'].split(':')[-1]; bf=m['bom_footprint'].split(':')[-1]
    assert nf==pf==bf, ('footprint mismatch',b,ref,nf,pf,bf)
    qty=int(m.get('system_qty') or r.get('system_qty') or 0)
    po=m.get('price_old','').strip(); pn=m.get('price_new','').strip()
    if po=='' or pn=='' or po.lower()=='unknown' or pn.lower()=='unknown':
        status='unknown'; dtotal='unknown'
    else:
        dtotal=round((float(pn)-float(po))*qty,4); status='priced'
    out.append({'board':b,'ref':ref,'d_value':r['d_value'],'d_mpn':r['d_mpn'],
        'net_value':m['net_value'],'pcb_value':m['pcb_value'],'bom_value':m['bom_value'],
        'net_mpn':m['net_mpn'],'bom_mpn':m['bom_mpn'],
        'net_footprint':nf,'pcb_footprint':pf,'bom_footprint':bf,
        'system_qty':qty,'price_old':po or 'unknown','price_new':pn or 'unknown',
        'price_delta_total':dtotal,'status':status})
assert len(out)==len(delta)
# R36 baseline unpriced must stay unknown
for o in out:
    if o['ref']=='R36':
        assert o['status']=='unknown' and o['price_delta_total']=='unknown', ('R36 must be unknown',o)
outp=D/'bom'/'verified7.csv'
outp.parent.mkdir(parents=True,exist_ok=True)
with open(outp,'w',newline='',encoding='utf-8') as f:
    w=csv.DictWriter(f,fieldnames=SCHEMA); w.writeheader(); w.writerows(out)
assert outp.exists() and len(rows(outp))==len(out)
print('wrote',outp,len(out),'rows')
for o in out: print(o['board'],o['ref'],o['d_value'],o['d_mpn'],o['status'],o['price_delta_total'])

# PANEL D1..81 external flag from native kicad_sch
panel_sch=None
for q in D.rglob('*.kicad_sch'):
    if 'PANEL' in q.name.upper(): panel_sch=q; break
assert panel_sch, 'PANEL sch not found'
txt=rd(panel_sch)
# find instances with in_board/on_board no
ext={}
for mm in re.finditer(r'\(symbol\s+\(lib_id[^)]*\)(.*?)\)\s*\)',txt,re.S):
    pass
# simpler: scan property blocks for Reference Dn and in_board/on_board
for mm in re.finditer(r'\(property\s+"Reference"\s+"(D\d+)"(.*?)(?=\(property\s+"Reference"|\Z)',txt,re.S):
    ref=mm.group(1); body=mm.group(2)
    ib=re.search(r'\(in_board\s+(yes|no)\)',body); ob=re.search(r'\(on_board\s+(yes|no)\)',body)
    flag=None
    if ib: flag=ib.group(1)
    if ob: flag=ob.group(1)
    if flag: ext[ref]=flag
print('PANEL sch',panel_sch,'flags found',len(ext))
# BOM special header
panel_bom=None
for q in D.rglob('*.csv'):
    if 'PANEL' in q.name.upper() and 'bom' in q.name.lower(): panel_bom=q; break
if panel_bom:
    with open(panel_bom,newline='',encoding='utf-8') as f:
        hdr=f.readline().strip()
    print('PANEL BOM header',hdr)
    assert 'in_board' in hdr or 'on_board' in hdr or 'external' in hdr.lower(), ('unexpected PANEL BOM header',hdr)
else:
    print('PANEL BOM not found')

# H1..4 footprint from pcbnew per board
try:
    import pcbnew
    for q in D.rglob('*.kicad_pcb'):
        bd=pcbnew.LoadBoard(str(q))
        for fp in bd.GetFootprints():
            r=fp.GetReference()
            if r in ('H1','H2','H3','H4'):
                print('H',q.name,r,fp.GetFPID().GetLibItemName())
except Exception as e:
    print('pcbnew unavailable',e)

# move old 037 t5_summary and empty table to /work/superseded37
sup=W/'superseded37'; sup.mkdir(parents=True,exist_ok=True)
for q in list(D.rglob('*')):
    if q.is_file() and ('t5_summary' in q.name or 'empty' in q.name.lower()):
        dst=sup/q.name
        if dst.exists(): dst=sup/(q.stem+'_'+q.suffix)
        shutil.move(str(q),str(dst)); print('moved',q,'->',dst)

# T3 corrections
src=D/'T3'/'source.txt'
if src.exists(): print('source.txt',rd(src)[:500])
c32=D/'T3'/'C32.md'
if c32.exists():
    t=rd(c32)
    t=t.replace('Vdrv=10','Vdrv=10 (驱动电压，非开关Vds)')
    wr(c32,t); print('C32 corrected')
q2=D/'T3'/'Q2.md'
if q2.exists():
    t=rd(q2)
    t=t.replace('0.86','')
    t=t.replace('Pcond','Pcond*0.86')
    t+='\n\n修正: 115k 173.8V/0.375Ω矩形约1.827W; 附加0.5W情景 Tj140 Ta60 允许总热阻34.38K/W; 480V为旧输入。\n'
    wr(q2,t); print('Q2 corrected')
print('DONE')
