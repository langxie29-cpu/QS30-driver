"""KiCad 9 layout from R2 and native XML. All coordinates in top-view mm."""
import pcbnew as p,os,csv,json,sys,math,xml.etree.ElementTree as ET
from pathlib import Path
from pack import pack
here=Path(__file__).resolve().parent
ev=here.parent/'evidence'
r2=here.parents[1]/'r2'
mm=p.ToMM
def point(x,y):return p.VECTOR2I(p.FromMM(x),p.FromMM(y))
def box(f):
 b=f.GetBoundingBox(False,False)
 return [round(mm(t),5) for t in (b.GetX(),b.GetY(),b.GetWidth(),b.GetHeight())]
def make(n):
 holes=[r for r in csv.DictReader(open(here/'holes.csv')) if r['board']==n]
 W,H=map(float,[holes[0]['width'],holes[0]['height']])
 zones=json.load(open(r2/'zones/zones.json'))['boards'][n]
 board=p.LoadBoard(str(r2/'layout'/(n+'.kicad_pcb')))
 xml=ET.parse(ev/(n+'.xml'))
 comp={c.get('ref'):c for c in xml.findall('./components/comp')}
 pins={(a.get('ref'),a.get('pin')):net.get('name') for net in xml.findall('./nets/net') if not net.get('name').startswith('unconnected-') for a in net}
 def add(lib,part,ref,val):
  f=p.FootprintLoad(os.environ['KICAD9_FOOTPRINT_DIR']+'/'+lib+'.pretty',part)
  f.SetFPID(p.LIB_ID(lib,part));f.SetReference(ref);f.SetValue(val)
  board.Add(f);f.FixUuids()
  for a in f.Pads():
   if (ref,a.GetNumber()) in pins:a.SetNet(board.FindNet(pins[ref,a.GetNumber()]))
  return f
 if n=='PANEL':
  board=p.BOARD();board.SetCopperLayerCount(2)
  for label in sorted(set(pins.values())):board.Add(p.NETINFO_ITEM(board,label))
  for r,c in comp.items():
   if c.findtext("footprint"):add(*c.findtext("footprint").split(":"),r,c.findtext("value"))
 fs={f.GetReference():f for f in board.GetFootprints()}
 for r,f in fs.items():
  for a in f.Pads():
   if not a.GetNetname():
    nn=next((net.get('name') for net in xml.findall('./nets/net') for nd in net if (nd.get('ref'),nd.get('pin'))==(r,a.GetNumber())),None)
    if nn:
     assert nn.startswith('unconnected-')
     if not board.FindNet(nn):board.Add(p.NETINFO_ITEM(board,nn))
     a.SetNet(board.FindNet(nn))
  f.SetValue(comp[r].findtext('value'));f.SetPath(p.KIID_PATH('/'+comp[r].findtext('tstamps')))
  f.Reference().SetLayer(p.F_Fab);f.Reference().SetVisible(True);f.Reference().SetTextSize(point(.65,.65));f.Reference().SetTextThickness(p.FromMM(.1))
  f.Value().SetVisible(False)
  if n=='PANEL' and r in ('J2','J3','J4'):print(r,box(f))
 for a,b in [((0,0),(W,0)),((W,0),(W,H)),((W,H),(0,H)),((0,H),(0,0))]:
  s=p.PCB_SHAPE(board);s.SetShape(p.SHAPE_T_SEGMENT);s.SetStart(point(*a));s.SetEnd(point(*b));s.SetLayer(p.Edge_Cuts);s.SetWidth(p.FromMM(.05));board.Add(s)
 for row in holes:
  x,y=float(row['x']),float(row['y'])
  f=add('MountingHole','MountingHole_3.2mm_M3',row['ref'],'M3 NPTH')
  f.SetAttributes(f.GetAttributes()|p.FP_BOARD_ONLY|p.FP_EXCLUDE_FROM_BOM|p.FP_EXCLUDE_FROM_POS_FILES)
  f.SetPosition(point(x,y));f.Reference().SetVisible(False);f.Value().SetVisible(False)
  for layer in [p.F_Cu,p.B_Cu]:
   z=p.ZONE(board);z.SetLayer(layer);z.SetIsRuleArea(True);z.SetZoneName('M3 '+row['ref']+' R4.6')
   z.SetDoNotAllowTracks(True);z.SetDoNotAllowPads(False);z.SetDoNotAllowFootprints(False);z.SetDoNotAllowVias(True);z.SetDoNotAllowCopperPour(True)
   outline=z.Outline();outline.NewOutline()
   for k in range(48):
    t=k*math.pi/24;pt=point(x+4.6*math.cos(t),y+4.6*math.sin(t));outline.Append(pt.x,pt.y)
   board.Add(z)
 pos={}
 def place(r,x,y):
  f=fs[r];a,b,w,h=box(f)
  f.SetPosition(f.GetPosition()+point(x-a,y-b));pos[r]=box(f)
 def region(refs,x,y,w,h,gap=1):
  items=[]
  for r in refs:
   if r in fs and r not in pos:
    a,b,u,v=box(fs[r]);items.append((r,u+gap,v+gap))
  for r,(a,b) in pack(w,h,sorted(items,key=lambda q:-q[2]),[]).items():place(r,x+a,y+b)
 if n=='CTRL':
  place('U4',11,-13.9)
  for r,x,y in [('J1',60,11),('J2',72,20),('J4',60,20),('J5',11,52),('J3',51,52),('J6',2,42),('J7',28,42),('J8',54,42)]:place(r,x,y)
  rest=[r for g in zones.values() for r in g if r not in pos]
  region(rest,1.5,28.6,77,12.9,.52)
 elif n=='PANEL':
  for r,x,y in [('J2',1.5,11),('J3',44.7,11),('J4',87.8,11),('J1',11,1.5)]:place(r,x,y)
  for i in range(5):
   x,y=[(15,13),(30,13),(59,13),(74,13),(74,32)][i]
   place('U'+str(i+9),x,y);place('R'+str(i+15),x+1,y+10);place('C'+str(i+12),x+5,y+10)
  region(list(zones.values())[5],14,30,29,29,1.15)
  region(list(zones.values())[6]+list(zones.values())[7],57,46,29,21,1.1)
 elif n=='DRV':
  place('J1',12,2);place('J2',70,1.5)
  region(list(zones.values())[1],4,13,61,12,1.15)
  for i in range(4):
   place('U'+str(i+6),7+23*i,26); place('C'+str(i+8),16+23*i,26)
  for i in range(3):
   x=2+32.8*i;place('J'+str(i+3),x,58.7)
   for k in range(10):
    y=34+(k//5)*10;dx=x+(k%5)*5.6
    place('Q'+str(i*10+2+k),dx,y+4.7)
    for l in (0,1):place('R'+str(10+i*22+k*2+l),dx,y+l*2.2)
   for l in (0,1):place('R'+str(8+22*i+l),(x+10 if i==0 else x+1)+l*10.5,72)
 else:
  for r,x,y in [('J1',12,2),('J2',28,2),('J3',54,2),('J4',78,2),('J5',58,87),('J6',80,87),('J7',102,87)]:place(r,x,y)
  for g,(x,y,w,h) in zip(zones.values(),[(71,36,56,35),(3,15,31,16),(37,12,47,23),(88,13,40,18),(54,78,74,8),(35,39,34,23),(3,33,30,32),(4,67,29,22),(35,63,34,16)]):
   region(g,x,y,w,h,1.65)
 assert set(pos)==set(fs),set(fs)-set(pos)
 for r,(x,y,w,h) in pos.items():
  assert x>=0 and (y>=0 or (n,r)==('CTRL','U4')) and x+w<W and y+h<H,(r,pos[r])
  for q,(a,b,u,v) in pos.items():
   if q<r:assert x>=a+u or a>=x+w or y>=b+v or b>=y+h,(q,r,pos[q],pos[r])
 print(n,len(fs),len(pos))
 path=here/n/('NXT-'+n+'.kicad_pcb')
 assert p.SaveBoard(str(path),board)
for n in sys.argv[1:]:make(n)
