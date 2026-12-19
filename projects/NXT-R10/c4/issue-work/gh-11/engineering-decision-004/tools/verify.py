"""KiCad 9.0.2. Run on temporary clones. Reject a rule that fails its negative control."""
from layout import ROOT, CAD, Q, REFS, sha, build
import pcbnew as k, re, json, subprocess, shutil, tempfile, sys
from pathlib import Path
import xml.etree.ElementTree as ET

def read(p):
    return json.loads(p.read_text())
def nodes(p):
    doc=ET.parse(p)
    remote={c.get('ref') for c in doc.findall('.//comp') if c.find("property[@name='exclude_from_board']") is not None}
    ns={(i.get('ref'),i.get('pin'),n.get('name')) for n in doc.findall('.//net') for i in n}
    return ns,remote
def files(d):
    return {p.relative_to(d):sha(p) for p in d.rglob('*') if p.is_file() and not p.name.endswith('.kicad_prl')}
def run(args,code=0):
    r=subprocess.run(['kicad-cli',*args],capture_output=True,text=True)
    if r.returncode!=code:
        raise RuntimeError((args,r.returncode,r.stdout,r.stderr))
    return r.stdout.strip()
def drc(src,out,code):
    run(['pcb','drc','--format','json','--all-track-errors','--schematic-parity',
         '--exit-code-violations','-o',str(out),str(src.with_suffix('.kicad_pcb'))],code)
    return read(out)
def connections(stem):
    board=k.LoadBoard(str(stem.with_suffix('.kicad_pcb')))
    board.BuildConnectivity()
    c=board.GetConnectivity()
    def uid(x): return x.m_Uuid.AsString()
    return {uid(i):(i.GetNetname(), sorted(uid(j) for j in c.GetConnectedPads(i)),
                    sorted(uid(j) for j in c.GetConnectedTracks(i)))
            for i in list(board.GetPads())+list(board.GetTracks())}
def audit(tmp):
    version=run(['version'])
    assert version=='9.0.2'
    test=tmp/'cad'
    assert build(test)==(ROOT/'PCB.diff').read_text()
    assert files(test)==files(CAD)
    shutil.copytree(Q/'cad',tmp/'old')
    subprocess.run([sys.executable,str(Q/'tools/measure.py'),str(tmp/'geo.json')],cwd=tmp,check=True)
    geo=read(tmp/'geo.json')
    summary={'KiCad':version,'release':False,'boards':{}}
    for b,opens in [('CTRL',0),('PANEL',0),('DRV',252),('PWR',279)]:
        stem=test/b/f'NXT-{b}'
        assert not read(stem.with_suffix('.kicad_pro'))['board']['design_settings']['drc_exclusions']
        run(['sch','erc','--format','json','--exit-code-violations','-o',str(tmp/'erc.json'),str(stem.with_suffix('.kicad_sch'))])
        assert not any(s['violations'] for s in read(tmp/'erc.json')['sheets'])
        run(['sch','export','netlist','--format','kicadxml','-o',str(tmp/'net.xml'),str(stem.with_suffix('.kicad_sch'))])
        ns,remote=nodes(tmp/'net.xml')
        assert (ns,remote)==nodes(Q/'evidence/cli'/f'{b}.xml')
        pads={(ref,p['num'],p['net']) for ref,f in geo[b]['fp'].items() for p in f['pads'] if p['net']}
        assert pads=={p for p in ns if p[0] not in remote}
        assert len(ns-pads)==(162 if b=='PANEL' else 0)
        code=5 if opens else 0
        result=drc(stem,tmp/'drc.json',code)
        assert not result['violations'] and not result['schematic_parity'],result['violations'][:3]
        def airwires(d):
            # Ratsnest tips on equally close segments can alternate. Compare physical connectivity separately.
            return sorted(sorted(re.findall(r'\[([^\]]+)\]',i['description'])[0] for i in v['items']) for v in d['unconnected_items'])
        assert len(airwires(result))==opens and airwires(result)==airwires(read(Q/'evidence/cli'/f'{b}-DRC.json'))
        assert connections(stem)==connections(tmp/'old'/b/stem.name)
        controls=[]
        if b in REFS:
            old=tmp/'old'/b/stem.name
            shutil.copy2(stem.with_suffix('.kicad_dru'),old.with_suffix('.kicad_dru'))
            fail=drc(old,tmp/'control.json',5)
            assert airwires(result)==airwires(fail) and not fail['schematic_parity']
            for ref in REFS[b]:
                rows=[v for v in fail['violations'] if v['type']=='clearance' and f'ED004-{ref}-pad-gap' in v['description']]
                assert len(rows)==3 and len(fail['violations'])==3*len(REFS[b]),fail['violations'][:1]
                controls.extend(dict(ref=ref,pads=sorted(i['uuid'] for i in v['items'])) for v in rows)
            # Prove rule matching by over-tightening only the throwaway test project.
            path=old.with_suffix('.kicad_dru')
            path.write_text(path.read_text().replace('(min 2.00mm)','(min 30.00mm)'))
            outer=drc(old,tmp/'outer.json',5)
            for ref in REFS[b]:
                assert any(f'ED004-{ref}-external' in v['description'] for v in outer['violations'])
        summary['boards'][b]=dict(external_rule_probes=REFS.get(b,[]),erc=0,drc_exit=code,drc_other=0,unconnected=opens,parity=0,exclusions=0,
            endpoints=len(pads),off_board=len(ns-pads),netlist_delta=0,open_net_count_delta=0,connected_pad_track_delta=0,old_geometry_violations=controls,
            sha256={p.name:sha(p) for p in sorted(stem.parent.glob('NXT-*.kicad_*')) if p.suffix!='.kicad_prl'})
        print(b,opens,len(pads),len(controls))
    from pairs import analyze
    analyze(geo)
    (ROOT/'evidence/verification.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    with tempfile.TemporaryDirectory() as d:
        audit(Path(d))
