from run import *
from OCP.STEPControl import STEPControl_Reader
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
import csv
def box(x):
 p=Bnd_Box();BRepBndLib.AddOptimal_s(x,p,False,False);u,v,w,a,b,c=[fn() for q in (p.CornerMin(),p.CornerMax()) for fn in (q.X,q.Y,q.Z)];return [round(i,4)for i in (a-u,b-v,c-w,w,c)]
def load(f):
 print(f.name,flush=True)
 r=STEPControl_Reader();assert int(r.ReadFile(str(f)))==1;assert r.TransferRoots()>0;return r.OneShape()
with (A/'regression'/'step.csv').open('w') as f:
 w=csv.writer(f);w.writerow('file type X Y Z zmin zmax'.split())
 for b in boards:
  for src in [B/b/(b+'.step'),C/'manufacturing'/b/(b+'-NON-RELEASE.step')]:
   x=load(src);i=TopExp_Explorer(x,TopAbs_SOLID);boxes=[]
   while i.More():boxes.append(box(i.Current()));i.Next()
   w.writerow([src.name,'assembled_partial',*box(x)]);w.writerow([src.name,'board',*max(boxes,key=lambda z:z[0]*z[1])])
with (B/'heights.csv').open('w')as f:
 w=csv.writer(f);w.writerow('model X Y Z zmin zmax'.split())
 for m in sorted((B/'3dmodels').glob('*/*.step')):w.writerow([m.name,*box(load(m))])
