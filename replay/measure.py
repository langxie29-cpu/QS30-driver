"""Extract KiCad primitives in mm. Orthogonal pad core rectangle + disk, track segment + disk."""
import pcbnew as k, json,sys,collections,math
from pathlib import Path
out={}
def xy(p):return [p.x/1e6,p.y/1e6]
for b in ('CTRL','PANEL','DRV','PWR'):
 board=k.LoadBoard('cad/'+b+'/NXT-'+b+'.kicad_pcb')
 assert board.GetCopperLayerCount()==2
 zones=[z for z in board.Zones() if not z.GetIsRuleArea()]
 assert all(z.IsFilled() for z in zones) and (not zones if b in ('DRV','PWR') else len(zones)==2)
 assert not [x for x in list(board.GetDrawings())+[i for f in board.GetFootprints() for i in f.GraphicalItems()] if x.GetLayer() in (k.F_Cu,k.B_Cu)]
 data=out[b]=dict(fp={},copper=[],zones=[(z.GetLayer(),z.GetNetname()) for z in zones],tracks=len(board.GetTracks()),pads=len(board.GetPads()),box=list(map(lambda x:round(x/1e6,5),[board.GetBoardEdgesBoundingBox().GetWidth(),board.GetBoardEdgesBoundingBox().GetHeight()])))
 def layers(p):return ''.join(c for c,l in [('F',k.F_Cu),('B',k.B_Cu)] if p.IsOnLayer(l))
 for f in board.GetFootprints():
  ref=f.GetReference()
  ft=dict(id=str(f.GetFPIDAsString()),pos=xy(f.GetPosition()),theta=f.GetOrientationDegrees(),side=f.GetLayerName(),pads=[],paste=0,back=0)
  data['fp'][ref]=ft
  for p in f.Pads():
   q=p.GetNumber();w,h=xy(p.GetSize());x,y=xy(p.GetPosition());s=int(p.GetShape());a=p.GetOrientationDegrees()
   drill=xy(p.GetDrillSize())[0];paste=int(p.IsOnLayer(k.F_Paste))
   ft['paste']+=paste;ft['back']+=int(p.IsOnLayer(k.B_Paste))
   assert s in [0,1,2,4] and abs(a%90)<1e-6
   rad={0:.5,1:0,2:.5,4:p.GetRoundRectRadiusRatio()}[s]*min(w,h)
   ft['pads'].append(dict(num=q,net=p.GetNetname(),xy=[x,y],wh=[w,h],drill=drill,shape=['circle','rect','oval','-','roundrect'][s],r=rad,angle=a,paste=paste,margin=xy(p.GetSolderPasteMargin(k.F_Cu)),layers=layers(p)))
   if not layers(p) or p.GetAttribute()==k.PAD_ATTRIB_NPTH:continue
   if round(a/90)%2:w,h=h,w
   data['copper'].append([ref+'.'+q,p.GetNetname(),layers(p),'pad',[x,y,w/2-rad,h/2-rad],rad])
 for t in board.GetTracks():
  via=t.GetClass()=='PCB_VIA';assert via or t.GetClass()=='PCB_TRACK'
  if via:g=xy(t.GetPosition())+[0,0];r=t.GetWidth(k.F_Cu)/2e6
  else:g=xy(t.GetStart())+xy(t.GetEnd());r=t.GetWidth()/2e6
  data['copper'].append([t.m_Uuid.AsString(),t.GetNetname(),layers(t),'via' if via else 'line',g,r])
 print(b,data['box'],data['pads'],data['tracks'],len(zones))
Path(sys.argv[1]).write_text(json.dumps(out,sort_keys=True))
