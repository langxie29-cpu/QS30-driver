import pcbnew as k,sys
for b in sys.argv[1:]:
 board=k.LoadBoard('cad/'+b+'/NXT-'+b+'.kicad_pcb');seen=set()
 for f in board.GetFootprints():
  n=f.GetFPIDAsString();bb=f.GetBoundingBox(False,False);a=f.GetPosition()
  if n not in seen:print(f.GetReference(),n.split(':')[-1], [round(x/1e6,2) for x in (bb.GetX()-a.x,bb.GetY()-a.y,bb.GetRight()-a.x,bb.GetBottom()-a.y)])
  seen.add(n)
