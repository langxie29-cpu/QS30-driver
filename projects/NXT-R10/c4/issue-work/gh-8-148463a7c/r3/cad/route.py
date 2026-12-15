"""Conservative LV signal experiments only. Regenerate placement first."""
from pathlib import Path
from pathfinder import find
import pcbnew as p,collections,math,json,sys,re
here=Path(__file__).resolve().parent
mm=p.ToMM
def route(n,w,h):
 path=here/n/f'NXT-{n}.kicad_pcb'
 b=p.LoadBoard(str(path));assert not len(b.GetTracks())
 step=.2
 def cells(x,y,w,h,m):
  return {(i,j) for i in range(math.ceil((x-m)/step),math.floor((x+w+m)/step)+1) for j in range(math.ceil((y-m)/step),math.floor((y+h+m)/step)+1)}
 obs=collections.defaultdict(set);groups=collections.defaultdict(list)
 for f in b.GetFootprints():
  for a in f.Pads():
   k=a.GetNetname();q=a.GetBoundingBox();xy=a.GetPosition()
   obs[k]|=cells(*[mm(v) for v in [q.GetX(),q.GetY(),q.GetWidth(),q.GetHeight()]],.36)
   groups[k].append((round(mm(xy.x)/step),round(mm(xy.y)/step)))
 block=set()
 for x in (0,w-10):
  for y in (0,h-10):block|=cells(x,y,10,10,.1)
 if n=='CTRL':block|=cells(10.9,0,48.3,7.25,.3)
 for x in [0,w]:block|=cells(x,0,0,h,.8)
 for y in [0,h]:block|=cells(0,y,w,0,.8)
 candidates=[]
 for k,pts in groups.items():
  if len(pts)!=2 or not k.startswith('/'):continue
  if n=='PANEL' and not re.fullmatch('/(LED_SER[1-4]|SIN|KDATA|KEY_SER|KEY_DATA|REQ|FRESH|Q_KEYS)',k):continue
  if n=='CTRL' and not re.fullmatch('/(TX_.*|DATA[123]|KEY_.*|PANEL_.*|UART_TX|WDI)',k):continue
  candidates.append((math.dist(*pts),k,*sorted(pts)))
 done={}
 for dist,k,a,c in sorted(candidates):
  if dist>190:continue
  obstacles=block.union(*(v for t,v in obs.items() if t!=k))
  # Limit detours and search extent to avoid consuming outer corridors
  x0=max(0,min(a[0],c[0])-30);y0=max(0,min(a[1],c[1])-30)
  x1=min(round(w/step),max(a[0],c[0])+31);y1=min(round(h/step),max(a[1],c[1])+31)
  pts=find((a[0]-x0,a[1]-y0),(c[0]-x0,c[1]-y0),{(x-x0,y-y0) for x,y in obstacles if x0<=x<x1 and y0<=y<y1},x1-x0,y1-y0)
  if len(pts)<2:continue
  pts=[(x+x0,y+y0) for x,y in pts]
  length=sum(math.dist(u,v) for u,v in zip(pts,pts[1:]))
  if length>1.6*dist:continue
  corners=[a]
  for (i,j),(x,y),(l,m) in zip(pts,pts[1:],pts[2:]):
   if (x-i,y-j)!=(l-x,m-y):corners.append((x,y))
  corners.append(c)
  for (i,j),(x,y) in zip(corners,corners[1:]):
   s=p.PCB_TRACK(b);s.SetNet(b.FindNet(k));s.SetWidth(p.FromMM(.2));s.SetLayer(p.F_Cu)
   s.SetStart(p.VECTOR2I(p.FromMM(i*step),p.FromMM(j*step)));s.SetEnd(p.VECTOR2I(p.FromMM(x*step),p.FromMM(y*step)));b.Add(s)
  for x,y in pts:block|={(x+i,y+j) for i in range(-2,3) for j in range(-2,3)}
  done[k]=dict(length_mm=round(length*step,4),segments=len(corners)-1)
 assert done and p.SaveBoard(str(path),b)
 print(n,done,flush=True)
 (here/n/'traces.json').write_text(json.dumps(done,indent=2)+'\n')
route('PANEL',100,70)
route('CTRL',80,60)
