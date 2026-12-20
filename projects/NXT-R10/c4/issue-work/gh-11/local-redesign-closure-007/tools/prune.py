# Trim individual open-ended copper tails identified by KiCad. Re-check opens before accepting.
import json,sys,pcbnew as k
b=sys.argv[1]
p='cad/'+b+'/NXT-'+b+'.kicad_pcb'
a=json.load(open('evidence/final/'+b+'-drc.json'))
assert not a['schematic_parity'] and all(v['type']=='track_dangling' for v in a['violations'])
board=k.LoadBoard(p)
ids={v['items'][0]['uuid'] for v in a['violations']}
for t in list(board.GetTracks()):
 if t.m_Uuid.AsString() in ids:
  assert t.GetClass()=='PCB_TRACK' and t.GetLength()<2000000
  print(t.GetNetname(),t.GetStart(),t.GetEnd())
  board.Delete(t)
k.SaveBoard(p,board)
