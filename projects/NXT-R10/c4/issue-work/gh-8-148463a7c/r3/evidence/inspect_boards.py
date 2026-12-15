"""Independent KiCad 9 checks. Any DRC findings remain open even when assertions pass."""
from pathlib import Path
import csv,json,collections,itertools,math,re,sys
import xml.etree.ElementTree as ET
import pcbnew as p
ev=Path(__file__).resolve().parent
r3=ev.parent;root=r3.parents[3];mech=r3/'mechanical'
mm=p.ToMM
def save(file,obj):file.write_text(json.dumps(obj,indent=2,ensure_ascii=False)+'\n')
def csvout(f,rows):
 with f.open('w') as out:
  w=csv.DictWriter(out,list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
def parse(path):
 xml=ET.parse(path)
 return {(q.get('ref'),q.get('pin')):(q.get('pinfunction'),net.get('name')) for net in xml.findall('./nets/net') for q in net if not net.get('name').startswith('unconnected-')}
def rect(o):
 b=o.GetBoundingBox(False,False) if isinstance(o,p.FOOTPRINT) else o.GetBoundingBox()
 return tuple(round(mm(t),6) for t in (b.GetX(),b.GetY(),b.GetWidth(),b.GetHeight()))
def clearance(A,B):
 x,y,w,h=A;a,b,u,v=B
 return math.hypot(max(0,x-a-u,a-x-w),max(0,y-b-v,b-y-h))
holes=list(csv.DictReader(open(r3/'cad/holes.csv')))
boards={};connectors=[];report={};hvrows=[];tube=[];dfm=[]
for n,W,H,qty in [('CTRL',80,60,1),('DRV',100,80,3),('PANEL',100,70,1),('PWR',130,100,1)]:
 d=r3/'cad'/n
 base=parse(root/('c4/eda/drv_smt_issue7/DRV.xml' if n=='DRV' else f'evidence/{n}.xml'))
 cur=parse(ev/f'{n}.xml')
 assert all(cur[k]==v for k,v in base.items())
 if n=='PANEL':
  extra={k:v[1] for k,v in cur.items() if k not in base}
  rows=list(csv.DictReader(open(r3/'panel/harness.csv')))
  assert extra=={(r['connector'],r['pin']):r['net'] for r in rows} and len(extra)==90
  for row in rows:
   for token in row['remote'].split():assert base[tuple(token.split('.'))][1]==row['net']
  for i in range(72):
   assert cur['D'+str(i+1),'2'][1]=='/LED_5V' and cur['D'+str(i+1),'1'][1]==cur['U'+str(9+i//16),str(i%16+5)][1]
  for i in range(9):assert cur['S'+str(i+1),'1'][1]=='/KEY'+str(i) and cur['S'+str(i+1),'2'][1]=='/GND'
  assert {cur['U'+str(i),'21'][1] for i in range(9,14)}=={'/BLANK'}
  assert (d/'NXT-PANEL.kicad_sch').read_text().count('(on_board no)')==81
 else:assert base==cur
 expected={k:v[1] for k,v in cur.items() if not (n=='PANEL' and k[0][0] in 'DS')}
 b=p.LoadBoard(str(d/f'NXT-{n}.kicad_pcb'))
 fs={f.GetReference():f for f in b.GetFootprints()}
 bom={r['ref']:r for r in csv.DictReader(open(d/'BOM.csv')) if r.get('assembly')!='REMOTE'}
 assert set(fs)==set(bom)|{'H1','H2','H3','H4'}
 actual={(r,q.GetNumber()):q.GetNetname() for r,f in fs.items() for q in f.Pads() if q.GetNetname().startswith('/')}
 assert actual==expected,(n,set(actual.items())^set(expected.items()))
 if n=='DRV':
  assert bom['Q1']['mpn']=='2N7002-7-F'
  for i in range(30):
   ref='Q'+str(i+2)
   assert bom[ref]['mpn']=='MMBTA42' and [cur[ref,str(j)][0] for j in [1,2,3]]==['B','E','C']
  for m in range(1,4):
   for (r,a),net in sorted(actual.items()):
    if r in ('J3','J4','J5'):
     assert a not in ['1','8']
     tube.append(dict(drv=m,terminal=r,pad=a,net=net,socket=(m-1)*3+int(r[1])-2,contact=a,mount='wall',termination='wire'))
  assert len(tube)==99
 assert not any(s['violations'] for s in json.load(open(ev/f'{n}.erc.json'))['sheets'])
 drc=json.load(open(ev/f'{n}.drc.json'));assert not drc['schematic_parity']
 edges=[s for s in b.GetDrawings() if s.GetLayer()==p.Edge_Cuts]
 assert len(edges)==4 and {(mm(s.GetStart().x),mm(s.GetStart().y)) for s in edges}=={(0,0),(W,0),(W,H),(0,H)}
 mounting=[row for row in holes if row['board']==n]
 step=(mech/(n+'.step')).read_text();assert len(re.findall(r'CYLINDRICAL_SURFACE.*?,1\.6\);',step))==4
 assert len(mounting)==4 and len(list(b.Zones()))==8
 for row,(x,y) in zip(mounting,[(5,5),(W-5,5),(W-5,H-5),(5,H-5)]):
  assert (float(row['x']),float(row['y']),int(row['installed']))==(x,y,qty)
  a=list(fs[row['ref']].Pads())[0]
  assert a.GetAttribute()==p.PAD_ATTRIB_NPTH and mm(a.GetDrillSize().x)==mm(a.GetDrillSize().y)==3.2 and (mm(a.GetPosition().x),mm(a.GetPosition().y))==(x,y)
  assert f'({x}.,-{y}.,0.)' in step
 lands=[];info={};paste=apertures=back=smt=0
 for r,f in sorted(fs.items()):
  if r.startswith('H'):continue
  lib=str(f.GetFPID().GetLibNickname())+':'+str(f.GetFPID().GetLibItemName())
  assert lib==bom[r]['footprint'],(n,r,lib,bom[r]['footprint'])
  x,y,w,h=rect(f);assert x>=0 and x+w<W and y+h<H and (y>=0 or (n,r)==('CTRL','U4'))
  area=(x,y,w,h)
  for q,other in info.items():assert clearance(area,other['box'])>0,(r,q)
  fpads=list(f.Pads());stencil=[a for a in fpads if a.IsOnLayer(p.F_Paste)]
  smt+=bool(stencil);paste+=sum(bool(a.GetNumber()) for a in stencil);apertures+=len(stencil);back+=sum(a.IsOnLayer(p.B_Paste) for a in fpads)
  dfm.append(dict(board=n,ref=r,mpn=bom[r]['mpn'],process='DNP' if f.GetAttributes()&p.FP_DNP else 'front paste' if stencil else 'manual / wire field',x_mm=mm(f.GetPosition().x),y_mm=mm(f.GetPosition().y),rotation=f.GetOrientationDegrees(),front_apertures=len(stencil)))
  info[r]=dict(box=area,value=f.GetValue(),pads=[])
  if r.startswith('J'):
   kind='wire' if n=='DRV' and r in ('J3','J4','J5') else 'IDC' if 'IDC' in lib else 'VH' if 'VH_' in lib else 'XH' if 'XH_' in lib else 'terminal' if n=='PWR' else 'jumper'
   mated,bend,service={'IDC':(22,20,50),'VH':(22,25,55),'XH':(16,15,40),'terminal':(20,20,60),'jumper':(12,0,30),'wire':(12,20,40)}[kind]
   connectors.append(dict(board=n,ref=r,part=f.GetValue(),kind=kind,x=x,y=y,w=w,h=h,pin1_x=mm(f.GetPosition().x),pin1_y=mm(f.GetPosition().y),approach='top/tool + side wire TBD' if kind=='terminal' else 'top',z_mated_proxy=mated,bend_radius_proxy=bend,service_z_proxy=service,verified=False))
  for a in fpads:
   box=rect(a);net=a.GetNetname()
   info[r]['pads'].append([*box,net])
   lands.append((r,a.GetNumber(),net,box))
 assert not back
 for a,c in itertools.combinations(lands,2):
  if n not in ['PWR','DRV'] or a[2]==c[2] or not all(i[2].startswith('/') for i in [a,c]):continue
  if not any(re.match(r'^/(K\d_|A\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|OV_SENSE_[12]|READY_SENSE_[12]|BOOST_FB_[12])',i[2]) for i in (a,c)):continue
  gap=clearance(a[3],c[3])
  if gap<2:hvrows.append(dict(board=n,ref1=a[0],pad1=a[1],net1=a[2],ref2=c[0],pad2=c[1],net2=c[2],bbox_gap_mm=round(gap,5)))
 tracks=[]
 for s in b.GetTracks():
  tracks.append([*[mm(v) for v in (s.GetStart().x,s.GetStart().y,s.GetEnd().x,s.GetEnd().y,s.GetWidth())],s.GetNetname()])
 routed={s[-1] for s in tracks}
 if routed:
  assert routed==set(json.load(open(d/'traces.json')))
  for k in routed:
   assert sum(net==k for net in actual.values())==2
   assert all('['+k+']' not in j['description'] for i in drc['unconnected_items'] for j in i['items'])
 mins=min((clearance((float(h['x']),float(h['y']),0,0),q[3]),q[0],h['ref']) for h in mounting for q in lands)
 assert mins[0]>4.6,mins
 boards[n]=dict(W=W,H=H,installed=qty,nominal_thickness=mm(b.GetDesignSettings().GetBoardThickness()),step_body=1.51,top_proxy={'PWR':25,'DRV':22,'CTRL':16,'PANEL':22}[n],bottom_proxy=5,verified_height=None,parts=info,tracks=tracks)
 report[n]=dict(footprints=len(info),native_connected=len(cur),pcb_connected=len(expected),front_paste_refs=smt,numbered_paste=paste,apertures=apertures,back_paste=back,mount_pad_min_mm=mins,ERC=0,parity=0,segments=len(tracks),routed_nets=len(routed),unconnected=len(drc['unconnected_items']),violations=dict(collections.Counter(i['type'] for i in drc['violations'])),HV_screen_pairs=sum(r['board']==n for r in hvrows))
 print(n,report[n],flush=True)
save(mech/'interface.json',dict(unit='mm',view='top +X right +Y down, STEP Y reversed',boards=boards))
save(ev/'results.json',report)
for path,items in [(mech/'connectors.csv',connectors),(mech/'socket_wires.csv',tube),(r3/'dfm/screen.csv',hvrows),(r3/'dfm/assembly.csv',dfm)]:csvout(path,items)
