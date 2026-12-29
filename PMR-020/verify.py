"""Run inside the PMR-020 proof tree with its sibling PMR directories."""
from pathlib import Path as P
import json,re,csv,ast
from shapely.geometry import Point,LineString,box
root=P('..')
src=(root/'PMR-017/layers.py').read_text()
exec(src[src.index('def geom'):src.index('rows =')])
g=json.load(open(root/'PMR-016/regression/geometry.json'))
for b in ['DRV','PWR']:
 path=P('cad')/b/('NXT-'+b+'.kicad_pcb')
 before=(root/'PMR-017'/path).read_text()
 candidate=path.read_text()
 code=ast.parse(P(b,'route.py').read_text())
 cfg=next(ast.literal_eval(n.value) for n in code.body if isinstance(n,ast.Assign) and n.targets[0].id=='CANDS')
 choice=P(b,'choice.txt').read_text().strip()
 for key in choice:
  for a,c in cfg[key]:
   assert sum(before.count('('+k+' '+a+')') for k in ['start','end'])==2
   for k in ['start','end']:before=before.replace('('+k+' '+a+')','('+k+' '+c+')')
 assert before==candidate
 lines={o[0]:o for o in g[b]['copper'] if o[3]=='line'}
 changes=[]
 for part in candidate.split('(segment\n')[1:]:
  uid=re.search(r'\(uuid "([^"]+)"',part)[1]
  pts=[float(t) for k in ('start','end') for t in re.search(r'\('+k+r' ([^)]*)\)',part)[1].split()]
  if pts!=lines[uid][4]:
   dx,dy=abs(pts[0]-pts[2]),abs(pts[1]-pts[3])
   assert max(dx,dy)>0 and (min(dx,dy)==0 or abs(dx-dy)<1e-6)
   changes.append(uid);lines[uid][4]=pts
 print(b,len(changes),'changed lines')
with open('after.csv','w') as f:
 w=csv.writer(f);w.writerow(['ID','board','group','before','F','B','after','limiting','safety'])
 for r in csv.DictReader(open(root/'PMR-018/pairs.csv',encoding='utf-8-sig')):
  t=[side(g[r['板']]['copper'],r['网A'],r['网B'],L) for L in 'FB']
  v=min((v for v in t if v),key=lambda v:v['pert'])
  lo=v['pert'];b=float(r['min_pert'])
  if lo!=b:print(r['ID'],b,lo)
  assert lo>=b,(r['ID'],lo,b)
  w.writerow([r['ID'],r['板'],r['分组'],b,*[v['pert'] if v else '' for v in t],lo,v['ids'],'HOLD'])
