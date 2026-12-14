import pcbnew as p,csv,xml.etree.ElementTree as ET
src='../../../../eda/'
b=p.LoadBoard('DRV.kicad_pcb')
a=p.LoadBoard(src+'prelayout_issue7/DRV.kicad_pcb')
bom={r['ref']:r for r in csv.DictReader(open(src+'drv_smt_issue7/PCB_BOM.csv')) if r['board']=='DRV'}
nets={(n.get('ref'),n.get('pin')):net.get('name') for net in ET.parse(src+'drv_smt_issue7/DRV.xml').findall('./nets/net') if not net.get('name').startswith('unconnected-') for n in net.findall('node') if n.get('ref') in bom}
def pads(f):return sorted((z.GetNumber(),z.GetNetname(),z.GetPosition().x,z.GetPosition().y,z.GetSize().x,z.GetSize().y) for z in f.Pads())
assert len(b.GetFootprints())==len(bom)==len(a.GetFootprints()) and not list(b.GetTracks()) and not list(b.GetDrawings())
got={}
for ref,r in bom.items():
 f=b.FindFootprintByReference(ref);g=a.FindFootprintByReference(ref)
 assert f and g and f.GetPosition()==g.GetPosition(),ref
 assert f.GetFPID().GetLibItemName()==r['footprint'].split(':')[1],ref
 if ref in {f'Q{i}' for i in range(2,32)}:
  assert f.GetValue()=='MMBTA42' and len(list(f.Pads()))==3
  for z in f.Pads():
   pos=z.GetPosition()-f.GetPosition()
   assert (pos.x,pos.y)=={'1':(-1000000,-950000),'2':(-1000000,950000),'3':(1000000,0)}[z.GetNumber()]
   assert (z.GetSize().x,z.GetSize().y)==(900000,800000) and z.IsOnLayer(p.F_Paste)
 else:assert pads(f)==pads(g) and f.GetValue()==g.GetValue(),ref
 for pad in f.Pads():
  if pad.GetNetname():got[ref,pad.GetNumber()]=pad.GetNetname()
assert got==nets,list(set(got.items())^set(nets.items()))[:4]
print(len(bom),len(nets),'30 replacements; Q1 unchanged; all mapped nets match')
