cat > tools/t2_extract.py <<'PY'
import pcbnew as k, json, math, sys
from pathlib import Path
b=k.LoadBoard('cad/PWR/NXT-PWR.kicad_pcb')
out={}
def xy(p): return [round(p.x/1e6,4), round(p.y/1e6,4)]
# board box
bb=b.GetBoardEdgesBoundingBox()
out['box']=[round(bb.GetWidth()/1e6,3), round(bb.GetHeight()/1e6,3)]
# footprints of interest
refs=['U12','Q2','R24','R26','R27','R28','R29','R30','R31','R32','R33','R34','R35','R36','R37','R45','R47','R49','R50','R51','C13','C22','C23','C24','C25','C26','C27','C29','C32','C33','D4','D5','D6','L2','R19','R20','R21','R22','R23','Q1','U11','U3','J2','J3','R5','R6','R7','R8','R9','R10','R101','R11','R12','R18','R41','R54','U13','U14','U15','U16','U17','U18','U10','U20','U21','U4','U5','U7','U8','U9','Q3','C1','C7','C12']
fps={}
for f in b.GetFootprints():
    r=f.GetReference()
    if r not in refs: continue
    d={'pos':xy(f.GetPosition()),'theta':round(f.GetOrientationDegrees(),2),'side':f.GetLayerName(),'pads':[]}
    for p in f.Pads():
        d['pads'].append({'num':p.GetNumber(),'net':p.GetNetname(),'xy':xy(p.GetPosition()),'wh':[round(p.GetSize().x/1e6,3),round(p.GetSize().y/1e6,3)],'drill':round(p.GetDrillSize().x/1e6,3),'shape':p.GetShape(),'layers':('F' if p.IsOnLayer(k.F_Cu) else '')+('B' if p.IsOnLayer(k.B_Cu) else '')})
    fps[r]=d
out['fp']=fps
# tracks/vias by net
nets={}
for t in b.GetTracks():
    n=t.GetNetname()
    if t.GetClass()=='PCB_VIA':
        nets.setdefault(n,[]).append({'type':'via','xy':xy(t.GetPosition()),'w':round(t.GetWidth(k.F_Cu)/1e6,3),'layers':('F' if t.IsOnLayer(k.F_Cu) else '')+('B' if t.IsOnLayer(k.B_Cu) else '')})
    else:
        nets.setdefault(n,[]).append({'type':'line','a':xy(t.GetStart()),'b':xy(t.GetEnd()),'w':round(t.GetWidth()/1e6,3),'layer':'F' if t.GetLayer()==k.F_Cu else 'B'})
out['tracks']=nets
# zones
out['zones']=[{'net':z.GetNetname(),'layer':'F' if z.GetLayer()==k.F_Cu else 'B','filled':z.IsFilled(),'area':round(z.GetFilledArea()/1e12,3)} for z in b.Zones() if not z.GetIsRuleArea()]
# net connectivity: pads per net
netpads={}
for f in b.GetFootprints():
    for p in f.Pads():
        n=p.GetNetname()
        if n: netpads.setdefault(n,[]).append(f.GetReference()+'.'+p.GetNumber())
out['netpads']=netpads
Path('evidence/T2/extract.json').write_text(json.dumps(out,indent=1,sort_keys=True))
print('box',out['box'])
print('zones',out['zones'])
for n in ['/GATE_DRV','/GATE_BIAS','/BOOST_BIAS','/BOOST_CS','/BOOST_COMP','/BOOST_FB','/BOOST_IN','/BOOST_RT','/BOOST_SS','/BOOST_UVLO','/HV_BUS','/BIAS_12V','/VIN_SW','/DISABLE_BASE','/DISARMED','/ARMED','/ARM_EDGE','/CLR_N','/BUS_OK','/BUS_QUALIFIED','/SEEN_BUS','/OV_REF','/OV_SENSE','/OV_SENSE_1','/OV_SENSE_2','/EF_DVDT','/EF_ILIM','/EF_MODE','/EF_OV','/EF_UV','/HV_READY']:
    tr=nets.get(n,[])
    print(n,'pads=',netpads.get(n,[]),'tracks=',len(tr))
PY
mkdir -p evidence/T2
python3 tools/t2_extract.py
echo "--- status ---"
cat > evidence/T2/status.md <<'MD'
PARTIAL T2 提取完成，待重排
依据: evidence/T2/extract.json
阻塞: 待分析
最短解法: 分析后重排
MD
cat evidence/T2/status.md</｜DSML｜ parameter>
</｜DSML｜ invoke>
</｜DSML｜ calls>