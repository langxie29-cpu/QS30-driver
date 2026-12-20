from pathlib import Path as P
import pcbnew as k, csv, re
d=P('cad/PWR');old=P('preclear');fp=d/'NXT_Local.pretty';bname='NXT-PWR.kicad_pcb';sname='NXT-PWR.kicad_sch'
s=(old/sname).read_text()
board=k.LoadBoard(str(old/bname));refs={p.GetReference():p for p in board.GetFootprints()}
rows=list(csv.reader((old/'BOM.csv').open()))
def pt(x,y):return k.VECTOR2I(round(x*1e6),round(y*1e6))
def lib(n,c,w,h,bx,by,descr):
 (fp/(n+'.kicad_mod')).write_text(f'''(footprint "{n}" (version 20241229) (generator "pcbnew")
 (layer "F.Cu") (attr smd) (descr "{descr}")
 (fp_rect (start -{bx} -{by}) (end {bx} {by}) (stroke (width .05) (type default)) (fill none) (layer "F.CrtYd"))
 (fp_rect (start -{bx-.45} -{by-.35}) (end {bx-.45} {by-.35}) (stroke (width .1) (type default)) (fill none) (layer "F.Fab"))
 (pad "1" smd roundrect (at -{c} 0) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .20))
 (pad "2" smd roundrect (at {c} 0) (size {w} {h}) (layers "F.Cu" "F.Paste" "F.Mask") (roundrect_rratio .20))
)''')
lib('C4532_R2',2.25,1.2,2.8,3.15,2.05,'TDK C4532X7R2J104K230KA 3.30 gap x 1.20 x 2.80; digital candidate')
lib('R1206_R2',1.5225,1.005,1.75,2.30,1.15,'HOLD 2.04 copper gap nominal, stock outside edges, awaiting joint qualification')
ids={}
for row in rows[1:]:
 r=row[1]
 if r not in ['C33']+['R'+str(i) for i in (29,30,31,33,34,35,37,38,39,45,46,47,48,56,57,58)]:continue
 name='C4532_R2' if r=='C33' else 'R1206_R2'
 i=s.index('(property "Reference" "'+r+'"');j=s.index('(instances',i)
 block=s[i:j].replace(row[4],'NXT_Local:'+name)
 if r=='C33':
  block=block.replace(row[3],'C4532X7R2J104K230KA');row[3]='C4532X7R2J104K230KA'
 s=s[:i]+block+s[j:];row[4]='NXT_Local:'+name
 f=refs[r];q=k.FootprintLoad(str(fp),name);q.SetFPID(k.LIB_ID('NXT_Local',name));q.SetReference(r);q.SetValue(f.GetValue());q.SetPath(f.GetPath())
 ids[q.m_Uuid.AsString()]=f.m_Uuid.AsString()
 q.Reference().SetVisible(False);q.Value().SetVisible(False)
 q.SetOrientationDegrees(f.GetOrientationDegrees());q.SetPosition(pt(98.2,36.35) if r=='C33' else f.GetPosition()+pt(0,.25 if r in ('R33','R34','R35') else 0))
 nets={p.GetNumber():p.GetNet() for p in f.Pads()}
 board.Delete(f);board.Add(q)
 for p in q.Pads():p.SetNet(nets[p.GetNumber()])
for t in list(board.GetTracks()):
 if t.GetClass()!='PCB_TRACK' or t.GetLayer()!=k.F_Cu:continue
 n=t.GetNetname()
 if n=='/GND' and t.GetStart()==pt(99.3,36.4) and t.GetEnd()==pt(99.3,35.8):t.SetEnd(pt(100.45,36.4))
 if n=='/HV_BUS' and t.GetEnd()==pt(96.1,34.3):
  t.SetEnd(pt(95.3,34.3));u=k.PCB_TRACK(board);u.SetLayer(k.F_Cu);u.SetWidth(t.GetWidth());u.SetNet(t.GetNet());u.SetStart(t.GetEnd());u.SetEnd(pt(96.1,35.1));board.Add(u)
 if n in ('/OV_SENSE_1','/OV_SENSE_2'):
  t.SetStart(t.GetStart()+pt(0,.25));t.SetEnd(t.GetEnd()+pt(0,.25))
k.SaveBoard(str(d/bname),board)
st=(d/bname).read_text()
for n,o in ids.items():st=st.replace(n,o)
(d/bname).write_text(st);(d/sname).write_text(s)
with open(d/'BOM.csv','w') as f:csv.writer(f,lineterminator='\n').writerows(rows)
