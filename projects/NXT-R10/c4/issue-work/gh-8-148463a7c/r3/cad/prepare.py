"""Stage R3 editable projects from pinned R2 sources."""
from pathlib import Path
import csv,shutil
here=Path(__file__).resolve().parent
root=here.parents[4]
for name in ['CTRL','DRV','PANEL','PWR']:
 src=root/('c4/eda/drv_smt_issue7' if name=='DRV' else name) if name!='PANEL' else here.parent/'panel/PANEL'
 d=here/name;d.mkdir(exist_ok=True)
 for f in ('NXT-'+name+'.kicad_sch','NXT-'+name+'.kicad_pro','fp-lib-table','sym-lib-table','R10.kicad_sym'):
  s=(src/f).read_text()
  if name=='DRV':
   s=s.replace('../../../R10_Review.pretty','../R10_Review.pretty')
   for k in range(1,4):s=s.replace(f'QS30-1 socket {k}',f'WIRE FIELD {k}').replace('GZC13-F','PCB TERMINATIONS')
  (d/f).write_text(s)
 if name=='DRV':shutil.copytree(src/'Issue7.pretty',d/'Issue7.pretty',dirs_exist_ok=True)
 if name=='PANEL':shutil.copyfile(here.parent/'panel/assembly.csv',d/'BOM.csv');continue
 rows=[r for r in csv.DictReader(open(src/'PCB_BOM.csv' if name=='DRV' else root/'PCB_BOM.csv')) if r['board']==name]
 for r in rows:
  if name=='DRV' and r['ref'] in ('J3','J4','J5'):
   r.update(value='WIRE FIELD '+str(int(r['ref'][1])-2),mpn='PCB TERMINATIONS',cost_key='integral')
 with open(d/'BOM.csv','w') as f:
  w=csv.DictWriter(f,rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
shutil.copytree(root/'R10_Review.pretty',here/'R10_Review.pretty',dirs_exist_ok=True,ignore=shutil.ignore_patterns('MPSA*'))
# Board-side J3..5 have 11 terminals. Keep numbering aligned to the 13-pin remote connector.
for f in [here/'DRV/NXT-DRV.kicad_sch',here/'DRV/R10.kicad_sym']:
 out=[];wire=False
 for line in f.read_text().splitlines():
  if line.startswith('(symbol (lib_id '):wire='R10:J_TUBE' in line
  if line.startswith('(pin no_connect line (at -15.24 ') and '(name "NC"' in line and ('(number "1"' in line or '(number "8"' in line) and any('J_WIRE11_1_1' in l for l in out[-10:]):continue
  if wire and line.startswith(('(pin "1" ','(pin "8" ','(no_connect ')):continue
  out.append(line.replace('J_TUBE','J_WIRE11'))
 f.write_text('\n'.join(out)+'\n')
