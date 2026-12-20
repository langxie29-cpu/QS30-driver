import pcbnew as k, re,os,json,uuid,csv
from pathlib import Path as P
d=P('cad/PWR');b=P('baseline/PWR');pcb='NXT-PWR.kicad_pcb';sch='NXT-PWR.kicad_sch'
board=k.LoadBoard(str(b/pcb));refs={f.GetReference():f for f in board.GetFootprints()}
for t in list(board.GetTracks()):board.Delete(t)
data=list(csv.reader((b/'BOM.csv').open()));bom={r[1]:r for r in data[1:]}
s=(b/sch).read_text().replace('(paper "A1")','(paper "A0")')
root=re.search(r'\(uuid (.*?)\)',s)[1]
lib=(b/'R10.kicad_sym').read_text()
def uid(z):return str(uuid.uuid5(uuid.NAMESPACE_URL,'rc007-r2:'+z))
def net(z):
 name='/'+z if not z.startswith('unconnected-') else z
 p=board.FindNet(name)
 if not p:p=k.NETINFO_ITEM(board,name);board.Add(p)
 return p
def symbol(src,n,changes):
 global lib,s
 tmp=lib.split('(symbol "'+src+'" ')[1].split('\n)\n)')[0]+'\n)\n)'
 tmp=('(symbol "'+src+'" '+tmp).replace(src,n)
 for i,typ,term in changes:
  line=next(l for l in tmp.splitlines() if '(number "'+str(i)+'"' in l)
  tmp=tmp.replace(line,re.sub(r'\(name "[^"]+"','(name "'+term+'"',re.sub(r'^\(pin \w+','(pin '+typ,line)))
 lib=lib.rstrip()[:-1]+tmp+'\n)\n'
 s=s.replace('(lib_symbols\n','(lib_symbols\n'+tmp.replace('(symbol "'+n+'"','(symbol "R10:'+n+'"',1)+'\n')
symbol('U_COMP','U_WINDOW',[(1,'open_collector','OUTA'),(3,'input','INA+'),(4,'input','INB-'),(5,'power_in','VDD'),(6,'open_collector','OUTB')])
symbol('U_RST','U_SAFE_REG',[(1,'power_out','OUT'),(2,'power_in','IN')])
(d/'R10.kicad_sym').write_text(lib)
s=s.rstrip()[:-1]
start=s.index('(property "Reference" "U3"')
stop=s.index('(symbol (lib_id',start)
assert s[start:stop].count('"BOOST_IN"')==2
s=s[:start]+s[start:stop].replace('"BOOST_IN"','"CUT_IN"')+s[stop:]
for p in refs['U3'].Pads():
 if p.GetNumber() in ('15','16'):p.SetNet(net('CUT_IN'))
def place(r,x,y,a=0):
 f=refs[r];f.SetOrientationDegrees(a);f.SetPosition(k.VECTOR2I(round(x*1e6),round(y*1e6)))
new={}
def add(r,src,signals,pos,part=None,sym=None,fp=None):
 global s
 names=signals.split();row=bom[src].copy();row[1]=r;row[5]='R2 independent HV trip';row[7]='r2_review'
 if part:row[2:4]=part
 if fp:row[4]=fp
 data.append(row)
 name=row[4];l,m=name.split(':')
 sym=sym or s[:s.index('(property "Reference" "'+src+'"')].rsplit('(lib_id "R10:',1)[1].split('"')[0]
 pins=lib.split('(symbol "'+sym+'_1_1"')[1].split('\n)')[0]
 f=k.FootprintLoad(os.environ['KICAD9_FOOTPRINT_DIR']+'/'+l+'.pretty',m)
 assert f,r
 f.SetFPID(k.LIB_ID(l,m));f.SetReference(r);f.SetValue(row[2]);f.SetPath(k.KIID_PATH('/'+root+'/'+uid(r)))
 f.Reference().SetVisible(False);f.Value().SetVisible(False);f.Reference().SetLayer(k.F_Fab);f.Value().SetLayer(k.F_Fab)
 board.Add(f);refs[r]=f;place(r,*pos)
 i=len(new);x=60.96+88.9*(i%10);y=596.9+53.34*(i//10)
 attr=f'(symbol (lib_id "R10:{sym}") (at {x:.2f} {y:.2f} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {uid(r)})\n'
 for j,(a,v) in enumerate(zip(['Reference','Value','Footprint','MPN'],[r,row[2],row[4],row[3]])):
  attr+=f'(property "{a}" "{v}" (at {x:.2f} {y-5.08+2.54*j:.2f} 0) (effects (font (size 1.02 1.02)) {"(hide yes)" if j>=2 else ""}))\n'
 wires='';actual={}
 for line in pins.splitlines():
  if not line.startswith('(pin '):continue
  no=re.search(r'\(number "(.*?)"',line)[1];pn=re.search(r'\(name "(.*?)"',line)[1]
  dx,dy=map(float,re.search(r'\(at (\S+) (\S+) ',line).groups());u=x+dx;v=y-dy;w=u+(5.08 if dx>0 else -5.08)
  attr+=f'(pin "{no}" (uuid {uid(r+"."+no)}))\n'
  z=names[int(no)-1]
  if z=='-':
   wires+=f'(no_connect (at {u:.2f} {v:.2f}) (uuid {uid(r+"nc"+no)}))\n';z=f'unconnected-({r}-{pn}-Pad{no})'
  else:
   wires+=f'(wire (pts (xy {u:.2f} {v:.2f}) (xy {w:.2f} {v:.2f})) (stroke (width 0) (type default)) (uuid {uid(r+"wire"+no)}))\n(label "{z}" (at {w:.2f} {v:.2f} 0) (effects (font (size 0.95 0.95)) (justify {"left" if dx>0 else "right"} bottom)) (uuid {uid(r+"lbl"+no)}))\n'
  actual[no]=z
 assert len(actual)==len(names),(r,actual,names)
 for p in f.Pads():
  if p.GetNumber():p.SetNet(net(actual[p.GetNumber()]))
 new[r]=actual
 s+=attr+f'(instances (project "NXT-PWR" (path "/{root}" (reference "{r}") (unit 1)))))\n'+wires
add('U22','U10','SAFE_PG GND SAFE_UV OV2_S SAFE5 OV2_N',(33,50),['TPS3700DDCR']*2,'U_WINDOW','Package_TO_SOT_SMD:TSOT-23-6')
add('U23','U7','SAFE_CLK SAFE5 OV2_TRIP GND OV2_OK SAFE_CLR SAFE5 SAFE5',(23,55))
add('U24','U3','CUT_IN CUT_IN CUT_UV - CUT_OV CUT_MODE OV2_EN GND GND - CUT_ILIM CUT_DVDT - - BOOST_IN BOOST_IN GND',(97,25))
add('U25','U4','SAFE5 VIN_SW GND',(9,54),['TLV76050DBZR']*2,'U_SAFE_REG')
add('U26','U6','- SAFE_PG GND SAFE_CLK SAFE5',(23,50))
add('U27','U6','- OV2_N GND SAFE_CLR SAFE5',(29,55))
add('Q5','Q1','OV2_BASE GND BOOST_UVLO',(119,60))
add('R56','R33','HV_BUS OV2_H1',(48,56))
add('R57','R33','OV2_H1 OV2_H2',(42,56))
add('R58','R33','OV2_H2 OV2_S',(36,56))
for r in ('R56','R57','R58'):refs[r].SetOrientationDegrees(180)
add('R59','R36','OV2_S GND',(37.6,52.5),['3.16k','RT0603BRD073K16L'])
add('R60','R12','SAFE5 SAFE_PG',(27,49))
add('R61','R12','SAFE5 OV2_N',(33,53))
add('R62','R25','SAFE5 SAFE_UV',(33,46))
add('R63','R36','SAFE_UV GND',(37,46))
add('R64','R22','SAFE5 GND',(13,57))
add('R65','R22','OV2_TRIP OV2_BASE',(114,60))
add('R66','R23','OV2_BASE GND',(119,63))
add('R67','R23','OV2_EN GND',(90,28))
add('R68','R22','OV2_OK OV2_EN',(86,28))
for i,(src,z,x,y) in enumerate([('R5','CUT_IN CUT_TOP',105,21),('R101','CUT_TOP CUT_UV',109,21),('R6','CUT_UV GND',113,21),('R7','CUT_IN CUT_OV',105,24),('R8','CUT_OV GND',109,24),('R9','CUT_MODE GND',113,24),('R10','CUT_ILIM GND',105,27)]):add('R'+str(69+i),src,z,(x,y))
for i,(src,z,x,y) in enumerate([('C12','CUT_DVDT',109,27),('C1','CUT_IN',88,23),('C1','VIN_SW',4,54),('C10','SAFE5',14,54),('C14','SAFE5',37.5,49),('C14','SAFE5',23,58),('C14','SAFE5',19,50),('C14','SAFE5',29,58)]):add('C'+str(44+i),src,z+' GND',(x,y))
# Local power stage. Shorten gate/shunt paths and move divider ladders into separate lanes.
place('U1',64.5,14,180);place('L1',44,17,180);place('C101',40,7);place('D3',55.8,16,180);place('C3',64.5,17.5,180);place('C7',71,15.4);place('C6',38,26);place('C5',43.5,26);place('R1',70,12.5);place('C31',58.5,37.5)
for r,x,y,a in [
 ('U12',88,52.05,180),('C27',91.5,51,0),('R27',96,51,180),('R24',91.5,53.5,-90),('R25',97,54,0),
 ('R26',104.8,53,0),('C25',86,55.5,0),('C24',82.5,54.5,0),('C26',84.5,51.8,180),('R19',84.5,49.5,0),
 ('Q1',82,59,0),('R20',77,57,0),('R21',77,60,0),('R22',77,63,0),('R23',82,63,0),
 ('C28',92,48,0),('C29',87.5,48,0),('R28',87,45.5,0),
 ('L2',113,41,180),('D6',100,42,0),('C32',86,37,0),('C33',98,35,0),
 ('U11',102,32,0),('D4',117,51,0),('D5',114,55,0),('C22',124,43,0),('C23',124,48,0),('R18',124,52,0),('C13',122,33,0),
 ('R29',80,35,0),('R30',80,39,180),('R31',80,43,0),('R32',81,48,0),
 ('R33',63,45,180),('R34',57,45,180),('R35',51,45,180),('R36',45,45,0),
 ('R37',63,51,180),('R38',57,51,180),('R39',51,51,180),('R40',45,51,0),
 ('R15',29,45.5,0),('R16',10,48,0),('R17',5,48,0)]:
 place(r,x,y,a)
(d/sch).write_text(s+')\n')
with open(d/'BOM.csv','w') as fh:csv.writer(fh,lineterminator='\n').writerows(data)
k.SaveBoard(str(d/pcb),board)
P('evidence/T2/pins.json').write_text(json.dumps(new,indent=1))
