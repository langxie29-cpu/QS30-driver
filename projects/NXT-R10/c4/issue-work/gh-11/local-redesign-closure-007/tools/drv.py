from pathlib import Path as P
import pcbnew as k,re,json,csv
d=P('cad/DRV');b=P('baseline/DRV')
for name in ('NXT-DRV.kicad_sch','R10.kicad_sym','BOM.csv'):
 s=(b/name).read_text()
 s=s.replace('Issue7:Jingdao_MMBTA42_nominal','Issue7:MJD340-13').replace('MMBTA42','MJD340-13')
 def remap(m):
  return re.sub(r'(\((?:number|pin) ")([23])"',lambda n:n[1]+str(5-int(n[2]))+'"',m[0])
 s=re.sub(r'\(symbol "Q_MJD340-13_1_1".*?\n\)',remap,s,flags=re.S)
 s=re.sub(r'\(symbol \(lib_id "R10:Q_MJD340-13".*?\(instances',remap,s,flags=re.S)
 (d/name).write_text(s)
lib=d/'Issue7.pretty'; mod='MJD340-13.kicad_mod'
s=P('rc6/evidence/array',mod).read_text().replace('T3 trial footprint','R2 HOLD').replace('T3 trial','R2')
s=s.rstrip()[:-1]+'''
(fp_rect (start -3.35 -5.35) (end 3.35 5.35) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))
(fp_rect (start -3.65 -5.65) (end 3.65 5.65) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))
)'''
(lib/mod).write_text(s)
f='NXT-DRV.kicad_pcb'
board=k.LoadBoard(str(b/f))
refs={o.GetReference():o for o in board.GetFootprints()}
for t in list(board.GetTracks()):board.Delete(t)
def place(r,x,y,a=0):
 obj=refs[r];obj.SetOrientationDegrees(a);obj.SetPosition(k.VECTOR2I(round(x*1e6),round(y*1e6)))
# allocate cathodes by socket longitude
geo=json.load(open('t0.json'))['DRV']['fp']
order=sorted((p['xy'][0],p['xy'][1],p['net']) for j in ('J3','J4','J5') for p in geo[j]['pads'] if p['net'].startswith('/K'))
C={p['net']:ref for ref,v in geo.items() if ref.startswith('Q') for p in v['pads'] if p['net'].startswith('/K')}
out=[];ids={}
exec(P('tools/wire.py').read_text())
order=sorted((x,y,n) for n,(x,y) in targets.items() if n.startswith('/K'))
for col in range(10):
 group=sorted(order[col*3:col*3+3],key=lambda p:-p[1])
 for row,(_,_,net) in enumerate(group):
  r=C[net];i=int(r[1:])-2
  old=refs[r];nets={p.GetNumber():p.GetNet() for p in old.Pads()}
  q=k.FootprintLoad(str(lib),'MJD340-13');q.SetReference(r);q.SetValue('MJD340-13')
  q.SetFPID(k.LIB_ID('Issue7','MJD340-13'));q.SetPath(old.GetPath());ids[q.m_Uuid.AsString()]=old.m_Uuid.AsString()
  q.Reference().SetVisible(False);q.Value().SetVisible(False)
  board.Delete(old);board.Add(q);refs[r]=q
  for p in q.Pads():p.SetNet(nets[{'1':'1','2':'3','3':'2'}[p.GetNumber()]])
  x=(4.36 if col==0 else (93.35 if col==9 else (83.72 if col==8 else 4.1+10*col)));y=[23.7,36.8,52.5][row];a=[180,0,180][row]
  place(r,x,y,a)
  rr=10+2*i+2*(i//10);sign=1 if a else -1
  ry=[16.95,43.65,45.65][row]
  place('R'+str(rr),x+1.9*sign,ry,0 if sign>0 else 180)
  place('R'+str(rr+1),x-1.65*sign,ry,180 if sign>0 else 0)
  out.append([r,net,x,y,a,rr,rr+1])
for i,x in enumerate([7,29,57,93]):
 place('U'+str(6+i),x,12.9)
 place('C'+str(8+i),x+5.8 if i<3 else 87.2,12.6)
for r,x,y in [('U2',40,4),('U4',48,2.9),('U5',54,3),('U3',59,3),('Q1',64,3),('D1',48,7.5),('U1',55,7.5),('D2',60,7.5),('C1',65,6.6),('C2',65,9.1),('C3',21,10.6),('C4',40,8.1),('C5',37,10.7),('C6',48,10.6),('C7',51.5,10.5)]:place(r,x,y)
for i,x in enumerate((17,21,40,44,48,66.5,70)):place('R'+str(i+1),x,13)
k.SaveBoard(str(d/f),board)
s=(d/f).read_text()
for n,o in ids.items():s=s.replace(n,o)
(d/f).write_text(s)
with open('evidence/T1/placement.csv','w') as fp:
 w=csv.writer(fp);w.writerow(['ref','collector','x','y','rotation','series_R','pulldown_R']);w.writerows(out)
