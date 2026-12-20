from pathlib import Path as P
import csv,json,hashlib
D=P('evidence/R2')
def rows(n):return list(csv.DictReader((D/(n+'.csv')).open()))
def must(flag,why):
 if not flag:raise RuntimeError(why)
def filehash(p):return hashlib.sha256(p.read_bytes()).hexdigest()
checks=rows('checks')
must({r['board'] for r in checks}=={'CTRL','PANEL','DRV','PWR'},'missing board')
for r in checks:
 must(all(int(r[k])==0 for k in ('ERC','DRC','opens','parity','exclusions')),r)
must(not rows('bom_review') and len(rows('mapping'))==30 and len(rows('BOM'))==519,'configuration mismatch')
must(not rows('under2') and len(rows('minimum'))==52,'clearance screen')
for b in ('CTRL','PANEL'):
 for p in P('baseline',b).rglob('*'):
  if p.is_file():must(filehash(p)==filehash(P('cad',p.relative_to('baseline'))),str(p))
for b in ('CTRL','PANEL','DRV','PWR'):
 for ext in ('kicad_pro','kicad_dru'):
  f=P('cad',b,'NXT-'+b+'.'+ext);g=P('baseline',b,f.name)
  must(f.exists()==g.exists() and (not g.exists() or filehash(g)==filehash(f)),f.name)
must(len(rows('cycles'))==54 and len(rows('spice'))==9,'simulation data missing')
must(all(abs(float(r['delta_V']))<.1 for r in rows('spice')),'SPICE regression')
must(all(int(r['vias'])==0 for r in rows('nets') if r['board']=='PWR' and r['net'] in ['/GATE','/GATE_DRV','/BOOST_CS']),'gate loop')
print('CAD checks passed. Electrical and safety qualification BLOCKED. HOLD.')
