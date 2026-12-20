# Same numbered solder terminations. Staggering allows two B.Cu lanes between successive front pads.
from pathlib import Path as P
import re
prefix='R10_Review:QS30-1_Wire_Terminations'
targets={}
for i in range(30):
 col,slot=divmod(i,3)
 j,idx=divmod(i,10)
 p=[9,10,11,12,13,3,4,5,6,7][idx]
 net=next(pad['net'] for pad in geo['J'+str(3+j)]['pads'] if pad['num']==str(p))
 targets[net]=((4.36 if col==0 else (93.35 if col==9 else (83.72 if col==8 else 4.1+10*col)))+[-2.45,0,2.45][slot],64.9 if slot!=1 else 61.05)
for j in range(3):
 r='J'+str(3+j);name='QS30_R2_'+r;old=refs[r];nets={p.GetNumber():p.GetNet() for p in old.Pads()}
 targets['/A'+str(1+j)]=([22,49,77][j],70.35)
 x0,y0=geo[r]['pos']
 pads=''
 for num,n in nets.items():
  xx,yy=targets[str(n.GetNetname())]
  pads+=f'(pad "{num}" thru_hole {"rect" if num=="2" else "circle"} (at {xx-x0:.6f} {yy-y0:.6f}) (size 2 2) (drill 1.1) (layers "*.Cu" "*.Mask"))\n'
  pads+=f'(fp_circle (center {xx-x0:.6f} {yy-y0:.6f}) (end {xx-x0+1.50:.6f} {yy-y0:.6f}) (stroke (width 0.05) (type default)) (fill none) (layer "F.CrtYd"))\n'
 (lib/(name+'.kicad_mod')).write_text(f'(footprint "{name}" (version 20241229) (generator "pcbnew") (layer "F.Cu") (attr through_hole) (descr "Wire solder lands only, R2. Maintain terminal numbers. No socket body.")\n'+pads+')')
 q=k.FootprintLoad(str(lib),name);q.SetReference(r);q.SetValue(old.GetValue());q.SetFPID(k.LIB_ID('Issue7',name));q.SetPath(old.GetPath());ids[q.m_Uuid.AsString()]=old.m_Uuid.AsString()
 q.Reference().SetVisible(False);q.Value().SetVisible(False)
 board.Delete(old);board.Add(q);refs[r]=q;place(r,x0,y0)
 for p in q.Pads():p.SetNet(nets[p.GetNumber()])
 for fname in ('NXT-DRV.kicad_sch','BOM.csv'):
  path=d/fname;path.write_text(path.read_text().replace(prefix,'Issue7:'+name,1))
for i,x in enumerate([17.5,44.5,72.5]):
 place('R'+str(8+22*i),x,75.2);place('R'+str(9+22*i),x+10,75.2)
with open('evidence/T1/wire.csv','w') as stream:
 w=csv.writer(stream);w.writerow(['ref','pin','net','old_x','old_y','new_x','new_y'])
 for r in ['J3','J4','J5']:
  for p in geo[r]['pads']:w.writerow([r,p['num'],p['net'],*p['xy'],*targets[p['net']]])
