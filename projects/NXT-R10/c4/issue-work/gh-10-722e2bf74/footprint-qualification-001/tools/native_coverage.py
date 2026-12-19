import pcbnew as k,math,json
from pathlib import Path
totals={}
for n,f in [('CTRL','cad/CTRL/NXT-CTRL.kicad_pcb'),('PANEL','cad/PANEL/NXT-PANEL.kicad_pcb'),('PANEL-before','evidence/baseline/PANEL/NXT-PANEL.kicad_pcb')]:
 b=k.LoadBoard(f)
 zs={z.GetLayer():z for z in b.Zones() if not z.GetIsRuleArea()}
 assert len(zs)==2
 total=no=0;v=[]
 for t in b.GetTracks():
  if t.GetNetname()=='/GND' or isinstance(t,k.PCB_VIA):continue
  other=k.F_Cu if t.GetLayer()==k.B_Cu else k.B_Cu
  z=zs[other];assert z.GetNetname()=='/GND' and z.IsFilled()
  a=t.GetStart();c=t.GetEnd();l=t.GetLength()/1e6
  if not l:continue
  count=math.ceil(l/.1)
  covered=sum(z.HitTestFilledArea(other,k.VECTOR2I(round(a.x+(c.x-a.x)*(j+.5)/count),round(a.y+(c.y-a.y)*(j+.5)/count))) for j in range(count))
  total+=l;no+=l*(1-covered/count)
  v.append((t.GetNetname(),l,count,covered))
 holes=[(f.GetReference(),p.GetPosition().x/1e6,p.GetPosition().y/1e6,p.GetDrillSize().x/1e6) for f in b.GetFootprints() for p in f.Pads() if p.GetAttribute()==k.PAD_ATTRIB_NPTH]
 totals[n]=dict(total_mm=total,uncovered_mm=no,pct=100*no/total,holes=holes)
 print(n,totals[n],flush=True)
 Path('evidence/'+n+'-samples.json').write_text(json.dumps(v))
Path('evidence/native-coverage.json').write_text(json.dumps(totals,indent=2))
