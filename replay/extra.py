from run import *
import csv,math
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.gp import gp_Ax2,gp_Pnt,gp_Dir
from OCP.IFSelect import IFSelect_RetDone
g=json.load(open('trial/geometry.json'))['PWR']['fp']
x,y=[sum(p['xy'][i]for p in g['C32']['pads'])/2 for i in range(2)]
print('C32 centre',x,y)
shape=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,-y,1.51),gp_Dir(0,0,1)),5,16).Shape()
w=STEPControl_Writer();assert w.Transfer(shape,STEPControl_AsIs)==IFSelect_RetDone
assert w.Write(str(A/'C32-envelope-only.step'))==IFSelect_RetDone
with (A/'C32-proximity.csv').open('w')as f:
 a=csv.writer(f);a.writerow('reference pad centerX centerY pad_bbox_gap_mm'.split())
 for r,z in g.items():
  if r=='C32':continue
  for p in z['pads']:
   u,v=p['xy'];h,k=p['wh']
   if round(p['angle']/90)%2:h,k=k,h
   delta=math.hypot(max(abs(x-u)-h/2,0),max(abs(y-v)-k/2,0))-5
   if delta<4:a.writerow([r,p['num'],u,v,round(delta,4)])
