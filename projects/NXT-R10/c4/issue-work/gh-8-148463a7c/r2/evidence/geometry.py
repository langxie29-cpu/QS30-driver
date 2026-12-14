import sys,json,pcbnew as p
from pathlib import Path
out=Path(sys.argv[1])
z=json.load(open('../zones/zones.json'))
assert z['gates']==dict(dimensions='ASSUMED',routing=False,fab=False)
for n,groups in z['boards'].items():
 src=p.LoadBoard('../drv-cad/DRV.kicad_pcb' if n=='DRV' else '../../../../eda/prelayout_issue7/'+n+'.kicad_pcb')
 b=p.LoadBoard(str(out/(n+'.kicad_pcb')))
 assert not list(b.GetTracks()) and not list(b.GetDrawings()) and not b.GetAreaCount()
 def pins(b):
  return sorted((f.GetReference(),(str(f.GetFPID().GetLibNickname()),str(f.GetFPID().GetLibItemName())),f.GetValue(),f.GetLayer(),f.GetOrientationDegrees(),sorted((q.GetNumber(),q.GetNetname(),q.GetPosition().x-f.GetPosition().x,q.GetPosition().y-f.GetPosition().y) for q in f.Pads())) for f in b.GetFootprints())
 assert pins(src)==pins(b)
 refs=[r for g in groups.values() for r in g]
 assert sorted(refs)==sorted(f.GetReference() for f in b.GetFootprints())
 boxes={r:b.FindFootprintByReference(r).GetBoundingBox(False,False) for r in refs}
 for i,r in enumerate(refs):
  for s in refs[:i]:assert not boxes[r].Intersects(boxes[s]),(n,r,s)
 if n=='CTRL':assert boxes['U4'].GetBottom()+p.FromMM(20)<=min(v.GetY() for r,v in boxes.items() if r!='U4')
 groups_y=[]
 for g,rs in groups.items():
  a=[boxes[r] for r in rs if (n,r)!=('CTRL','U4')]
  if a:groups_y.append((min(q.GetY() for q in a),max(q.GetBottom() for q in a)))
 groups_y.sort()
 assert all(e<s for (_,e),(s,_) in zip(groups_y,groups_y[1:]))
 print(n,len(refs),len(groups),len({(f.GetReference(),pad.GetNumber()) for f in b.GetFootprints() for pad in f.Pads() if pad.GetNetname()}),round(p.ToMM(max(v.GetRight() for v in boxes.values())-min(v.GetX() for v in boxes.values())),2),round(p.ToMM(max(v.GetBottom() for v in boxes.values())-min(v.GetY() for v in boxes.values())),2))
