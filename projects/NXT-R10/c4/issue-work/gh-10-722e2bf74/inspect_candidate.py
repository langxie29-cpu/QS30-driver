"""Read back native KiCad geometry. No qualification or manufacturing outputs."""
import csv,collections,hashlib,itertools,json,math,re,sys
from pathlib import Path
import xml.etree.ElementTree as ET
import pcbnew as k
d=Path(__file__).resolve().parent
r=d.parent/'gh-8-148463a7c/r3'
mm=k.ToMM
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):
    with f.open() as a:return list(csv.DictReader(a))
def nets(f):
    return {(q.get('ref'),q.get('pin')):n.get('name') for n in ET.parse(f).findall('./nets/net') for q in n if n.get('name').startswith('/')}
def xy(t):return tuple(round(mm(i),6) for i in t)
def wr(f,data):f.write_text(json.dumps(data,sort_keys=True,indent=1)+'\n')
def native(b):
    p=d/'cad'/b/f'NXT-{b}.kicad_pcb'
    base=r/'cad'/b/p.name
    old=k.LoadBoard(str(base));new=k.LoadBoard(str(p))
    ev=d/'evidence'
    drc=json.loads((ev/f'{b}.drc.json').read_bytes())
    assert drc['source']==p.name and not drc['violations'] and not drc['schematic_parity']
    assert not any(s['violations'] for s in json.loads((ev/f'{b}.erc.json').read_bytes())['sheets'])
    pins=nets(ev/f'{b}.xml')
    assert pins==nets(r/'evidence'/f'{b}.xml')
    assert p.with_suffix('.kicad_pro').read_bytes()==base.with_suffix('.kicad_pro').read_bytes()
    bom=read(p.parent/'BOM.csv')
    assert [{**q,'footprint':'RF_Module:ESP32-S3-WROOM-1'} if b=='CTRL' and q['ref']=='U4' else q for q in bom]==read(base.parent/'BOM.csv')
    refs={q['ref']:q for q in bom if q.get('assembly')!='REMOTE'}
    fs={f.GetReference():f for f in new.GetFootprints()}
    prev={f.GetReference():f for f in old.GetFootprints()}
    assert set(fs)==set(prev)==set(refs)|{'H1','H2','H3','H4'}
    expected={key:val for key,val in pins.items() if key[0] in refs}
    actual={(ref,pad.GetNumber()):pad.GetNetname() for ref,f in fs.items() for pad in f.Pads() if pad.GetNetname().startswith('/')}
    assert actual==expected
    def edges(board):return sorted((xy(i.GetStart()),xy(i.GetEnd())) for i in board.GetDrawings() if i.GetLayer()==k.Edge_Cuts)
    assert edges(new)==edges(old) and len(edges(new))==4
    assert len([z for z in new.Zones() if z.GetIsRuleArea()])==8
    def seg(t):return (t.GetNetname(),t.GetLayer(),xy(t.GetStart()),xy(t.GetEnd()),mm(t.GetWidth()))
    assert not (collections.Counter(map(seg,old.GetTracks()))-collections.Counter(seg(t) for t in new.GetTracks() if not isinstance(t,k.PCB_VIA)))
    slots=json.loads((d/(b.lower()+'-layout')/'layout.json').read_bytes())['slots']
    holes=[];lands=[];assembly=[];thermal=[]
    for ref,f in sorted(fs.items()):
        assert xy(f.GetPosition())==xy(prev[slots.get(ref,ref)].GetPosition())
        if ref not in refs:
            pad=list(f.Pads())[0]
            assert pad.GetAttribute()==k.PAD_ATTRIB_NPTH and xy(pad.GetDrillSize())==(3.2,3.2)
            holes.append(xy(pad.GetPosition()))
            continue
        assert f.GetFPIDAsString()==refs[ref]['footprint']
        def signature(fp):return sorted((a.GetNumber(),a.GetNetname(),xy(a.GetPosition()-fp.GetPosition())) for a in fp.Pads())
        assert signature(f)==signature(prev[ref])
        paste=sum(a.IsOnLayer(k.F_Paste) for a in f.Pads())
        assert not any(a.IsOnLayer(k.B_Paste) for a in f.Pads())
        assembly.append([ref,*xy(f.GetPosition()),paste,refs[ref]['mpn']])
        for a in f.Pads():
            t=a.GetBoundingBox()
            box=[round(mm(v),6) for v in (t.GetX(),t.GetY(),t.GetWidth(),t.GetHeight())]
            net=a.GetNetname()
            if net.startswith('/'):lands.append([ref+'.'+a.GetNumber(),net,*box])
            if b=='CTRL' and ref=='U4' and a.GetNumber()=='41' and a.GetDrillSize().x:
                thermal.append([*xy(a.GetPosition()),mm(a.GetDrillSize().x),mm(a.GetSize().x)])
    if b=='CTRL':
        assert len(thermal)==12 and all(t[2:]==[.3,.8] for t in thermal)
        assert len(fs['U4'].Zones())==1
    zones={z.GetLayer():z for z in new.Zones() if not z.GetIsRuleArea()}
    samples=[];vias=[];layers=collections.Counter()
    assert len(zones)==(2 if b in ['CTRL','PANEL'] else 0)
    for t in new.GetTracks():
        if isinstance(t,k.PCB_VIA):
            vias.append([t.GetNetname(),*xy(t.GetPosition()),mm(t.GetDrillValue()),mm(t.GetWidth(k.F_Cu))])
            continue
        assert mm(t.GetWidth())==.2
        net,layer,a,c,_=seg(t)
        layers[t.GetLayerName()]+=1
        length=math.dist(a,c)
        if zones:
            other=k.F_Cu if layer==k.B_Cu else k.B_Cu
            z=zones[other]
            assert z.GetNetname()=='/GND' and z.IsFilled()
            count=math.ceil(length/.1)
            covered=sum(z.HitTestFilledArea(other,k.VECTOR2I(*(k.FromMM(x+(y-x)*(j+.5)/count) for x,y in zip(a,c)))) for j in range(count))
            samples.append([net,t.GetLayerName(),round(length,7),covered,count])
    info=dict(board=b,pcb_sha256=sha(p),sch_sha256=sha(p.with_suffix('.kicad_sch')),rules_project_sha256=sha(p.with_suffix('.kicad_pro')),
              refs=len(refs),assembly=assembly,holes=holes,thermal=thermal,changed_refs=[x for x,y in slots.items() if x!=y],
              pads=len(actual),layers=layers,vias=vias,ground_planes=len(zones),unconnected=len(drc['unconnected_items']),
              ERC=0,parity=0,other_DRC=0,drc_exit=5,release=False)
    facts=dict(board=b,sha256=sha(p),samples=samples,lands=lands if not zones else [],vias=vias,thermal=thermal)
    wr(ev/f'{b}.native.json',info)
    (d/'dfm'/f'{b}.json').write_text(json.dumps(facts,sort_keys=True,separators=(',',':'))+'\n')
    print(b,layers,len(vias),len(samples),len(actual),len(thermal),info['unconnected'])
for b in sys.argv[1:]:native(b)
