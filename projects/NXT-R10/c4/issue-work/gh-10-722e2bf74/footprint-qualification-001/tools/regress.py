import json,hashlib,sys,collections,math
from pathlib import Path
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
old=Path(sys.argv[1]);cur=Path('cad')
def files(root):return {str(p.relative_to(root)):sha(p) for p in root.rglob('*') if p.is_file() and not p.name.endswith('.kicad_prl')}
a,b=files(old),files(cur)
diff=sorted(p for p in set(a)|set(b) if a.get(p)!=b.get(p))
assert diff==['PANEL/NXT-PANEL.kicad_pcb'],diff
v=load('evidence/final/verification.json');pre=load('evidence/baseline/verification.json')
for name,n,m in [('CTRL',0,0),('PANEL',3,0),('DRV',252,252),('PWR',279,279)]:
 for result,num in [(pre,n),(v,m)]:
  t=result['boards'][name]
  assert t['npth']==4 and t['exclusions']==[] and t['erc']==dict(exit=0,violations=0)
  assert t['drc']['unconnected']==num and t['drc']['exit']==(5 if num else 0)
  assert t['drc']['violations']==t['drc']['schematic_parity']==0
  assert t['track_widths_mm']=={'0.2':t['tracks']} and t['via_diameters_mm']=={'0.6':t['vias']} and t['via_drills_mm']=={'0.3':t['vias']}
  assert t['sha256']['pcb']==(a if result is pre else b)[name+'/NXT-'+name+'.kicad_pcb']
x=load('evidence/PANEL.before.json');y=load('evidence/PANEL.dump.json')
for k in ['footprints','pads','drawings','board_bbox']:assert x[k]==y[k],k
def profiles(d):return [{k:v for k,v in z.items() if k!='fill'} for z in d['zones']]
assert profiles(x)==profiles(y)
nets=set(load('evidence/PANEL-plan.json')['removed_nets'])
assert len(nets)==8 and all(n.startswith(('/L1_','/L3_')) for n in nets)
def objects(d):
 return {t['uuid']:t for t in d['tracks']+d['vias']}
o,p=objects(x),objects(y)
assert all(p[i]==t for i,t in o.items() if t['net'] not in nets)
assert len(set(o)-set(p))==67
new=[p[i] for i in set(p)-set(o)]
assert len(new)==157 and sum(t['net']=='/GND' and 'drill' in t for t in new)==3 and all(t['net'] in nets|{'/GND'} for t in new)
for d in (x,y):
 assert len(set((t['net'],t['layer'],*sorted([tuple(t['a']),tuple(t['b'])])) for t in d['tracks']))==len(d['tracks'])
 assert len(set(tuple(t['pos']) for t in d['vias']))==len(d['vias'])
def details(d,n):return [round(sum(math.dist(t['a'],t['b']) for t in d['tracks'] if t['net']==n),4),sum(t['net']==n for t in d['vias'])]
res=dict(changes=diff,hashes=b,preserved=['footprints','pads','drawings','board_bbox','zone definitions','non-target track and via UUIDs'],mm_vias_before_after={n:[details(x,n),details(y,n)] for n in sorted(nets|{'/GND'})})
Path('evidence/structural.json').write_text(json.dumps(res,indent=2))
print(res['mm_vias_before_after'])
