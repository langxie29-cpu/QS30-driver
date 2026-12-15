"""NON-RELEASE. Apply per-board slot permutations and trial LV paths to original KiCad boards."""
import collections, hashlib, json, math, os, re, shutil, sys
from pathlib import Path
import pcbnew as k
here=Path(__file__).resolve().parent
r3=here.parent/'gh-8-148463a7c/r3'
sys.path.insert(0,str(here/'dual-layer'))
sys.path.insert(0,str(r3/'cad'))
from pathfinder import find
mm=k.ToMM
def pt(x,y):return k.VECTOR2I(k.FromMM(x),k.FromMM(y))
def thermal(folder):
    # Project-local PTH candidate. No changes to library installation or design rules.
    source=Path(os.environ['KICAD9_FOOTPRINT_DIR'])/'RF_Module.pretty/ESP32-S3-WROOM-1.kicad_mod'
    text=source.read_text()
    assert hashlib.sha256(source.read_bytes()).hexdigest()=='b7f7c0eb5ecd56a08d127f464d0b0ffb5dc5e2b685bb493de1d731654e57bbd3'
    lib=folder/'Candidate.pretty'
    lib.mkdir(exist_ok=True)
    old='RF_Module:ESP32-S3-WROOM-1'
    variant='ESP32-S3-WROOM-1-TH030'
    new='Candidate:'+variant
    text=text.replace('(footprint "ESP32-S3-WROOM-1"',f'(footprint "{variant}"')
    text=re.sub(r'\(layers "F.Cu" "B.Cu" "In1.Cu".*?"In30.Cu"\s*\)','(layers "F.Cu" "B.Cu")',text,flags=re.S)
    def adjust(data):
        s,n=re.subn(r'(\(pad "41" thru_hole circle\s+\(at [^)]+\)\s+)\(size 0.6 0.6\)(\s+)\(drill 0.2\)',r'\1(size 0.8 0.8)\2(drill 0.3)',data)
        assert n==12
        return s
    (lib/(variant+'.kicad_mod')).write_text(adjust(text))
    table=folder/'fp-lib-table'
    table.write_text(table.read_text().rstrip()[:-1]+'  (lib (name "Candidate") (type "KiCad") (uri "${KIPRJMOD}/Candidate.pretty") (options "") (descr "NON-RELEASE thermal trial"))\n)\n')
    for name in ['NXT-CTRL.kicad_pcb','NXT-CTRL.kicad_sch','BOM.csv']:
        f=folder/name
        s=f.read_text()
        assert s.count(old)==1
        s=s.replace(old,new)
        f.write_text(adjust(s) if name.endswith('_pcb') else s)
def build(n):
    folder=here/'cad'/n
    shutil.copytree(r3/'cad'/n,folder,dirs_exist_ok=True)
    (folder/'traces.json').unlink(missing_ok=True)
    pcb=folder/f'NXT-{n}.kicad_pcb'
    sol=json.loads((here/(n.lower()+'-layout')/'layout.json').read_bytes())
    assert hashlib.sha256(pcb.read_bytes()).hexdigest()==sol['sha256']
    if n=='CTRL':thermal(folder)
    b=k.LoadBoard(str(pcb))
    fs={f.GetReference():f for f in b.GetFootprints()}
    slots=sol['slots']
    positions={ref:fs[ref].GetPosition() for ref in slots}
    assert len({(fs[r].GetValue(),fs[r].GetFPIDAsString(),fs[r].GetOrientationDegrees()) for r in slots})==1
    for ref,dest in slots.items():fs[ref].SetPosition(positions[dest])
    info=json.loads((r3/'mechanical/interface.json').read_bytes())['boards'][n]
    W,H=info['W'],info['H']
    step=.2
    w,h=round(W/step)+1,round(H/step)+1
    def grid(p):return tuple(round(mm(t)/step) for t in p)
    def cells(x,y,u,v,m):
        return {(i,j) for i in range(max(0,math.ceil((x-m)/step)),min(w,1+math.floor((x+u+m)/step))) for j in range(max(0,math.ceil((y-m)/step)),min(h,1+math.floor((y+v+m)/step)))}
    common=set()
    for x in (0,W-10):
        for y in (0,H-10):common.update(cells(x,y,10,10,.3))
    if n=='CTRL':common.update(cells(11,0,48.1,7.15,.6))
    for x in (0,W):common.update(cells(x,0,0,H,.95))
    for y in (0,H):common.update(cells(0,y,W,0,.95))
    # Only the logic banks. Do not route power conversion, HV sense, tube or cathode regions.
    if n=='DRV':common.update(cells(0,33,W,H,0));common.update(cells(62,0,W,12,0))
    if n=='PWR':
        common.update(cells(0,0,W,32,0));common.update(cells(61,0,W,H,0));common.update(cells(0,76,W,H,0))
    pads={}; no_via=common.copy()
    obs=[collections.defaultdict(set),collections.defaultdict(set)]
    for ref,f in fs.items():
        for p in f.Pads():
            key=ref+'.'+p.GetNumber()
            name=p.GetNetname()
            rect=p.GetBoundingBox()
            box=[mm(t) for t in (rect.GetX(),rect.GetY(),rect.GetWidth(),rect.GetHeight())]
            if re.match('^/(K[0-9]_|A[0-9]|HV(?:_BUS|[123]|$)|BLEED|BOOST|OV_SENSE|READY_SENSE|BUCK|VIN_)',name):
                common.update(cells(*box,2.6))
            no_via.update(cells(*box,.69))
            pads[key]=(name,grid(p.GetPosition()),p.IsOnLayer(k.B_Cu))
            for z,layer in enumerate((k.F_Cu,k.B_Cu)):
                if p.IsOnLayer(layer):obs[z][name].update(cells(*box,.36))
    copper=[common.copy(),common.copy()]
    def mark(a,z,r=2):
        x,y=a
        copper[z].update((x+i,y+j) for i in range(-r,r+1) for j in range(-r,r+1))
        no_via.update((x+i,y+j) for i in range(-r-1,r+2) for j in range(-r-1,r+2))
    for s in b.GetTracks():
        a,c=grid(s.GetStart()),grid(s.GetEnd())
        length=max(abs(x-y) for x,y in zip(a,c))
        for j in range(length+1):mark(tuple(round(x+(y-x)*j/length) for x,y in zip(a,c)),0)
    jobs=[]
    for net,pairs in sol['edges'].items():
        for u,v in pairs:
            assert pads[u][0]==net==pads[v][0]
            a,c=pads[u][1],pads[v][1]
            jobs.append((math.dist(a,c),net,u,v,a,c))
    done=[]
    def add(path,net,u,v):
        verts=[path[0]]
        for a,i,c in zip(path,path[1:],path[2:]):
            if any(l+r!=2*m for l,m,r in zip(a,i,c)):verts.append(i)
        verts.append(path[-1])
        for x,y,z in path:mark((x,y),z)
        for (x,y,z),(xx,yy,zz) in zip(verts,verts[1:]):
            if z!=zz:
                assert x==xx and y==yy
                t=k.PCB_VIA(b);t.SetPosition(pt(x*step,y*step));t.SetWidth(k.F_Cu,k.FromMM(.65));t.SetDrill(k.FromMM(.3));t.SetLayerPair(k.F_Cu,k.B_Cu)
                for layer in (0,1):mark((x,y),layer,3)
            else:
                t=k.PCB_TRACK(b);t.SetLayer((k.F_Cu,k.B_Cu)[z]);t.SetWidth(k.FromMM(.2))
                t.SetStart(pt(x*step,y*step));t.SetEnd(pt(xx*step,yy*step))
            t.SetNet(b.FindNet(net));b.Add(t)
        done.append(dict(net=net,ends=[u,v],grid_vertices=verts))
    pending=[]
    for dist,net,u,v,a,c in sorted(jobs):
        if dist>210:continue
        blocked=copper[0].union(*(s for k,s in obs[0].items() if k!=net))
        # Limit work on congested routes.
        x0=max(0,min(a[0],c[0])-19);y0=max(0,min(a[1],c[1])-19)
        x1=min(w,max(a[0],c[0])+20);y1=min(h,max(a[1],c[1])+20)
        path=find((a[0]-x0,a[1]-y0),(c[0]-x0,c[1]-y0),{(x-x0,y-y0) for x,y in blocked if x0<=x<x1 and y0<=y<y1},x1-x0,y1-y0)
        if len(path)>1 and sum(math.dist(i,j) for i,j in zip(path,path[1:]))<=1.52*dist:
            add([(x+x0,y+y0,0) for x,y in path],net,u,v)
        elif n in ('CTRL','PANEL'):pending.append((dist,net,u,v,a,c))
    print(n,'front',len(done),len(pending),flush=True)
    if pending:
        import search
        # Bounded weighted search on dense corridors. No shortest path guarantee.
        search._octile=lambda x,y: 18*max(abs(x),abs(y))+7*min(abs(x),abs(y))
        search.VIA=160
        def route(*args):return search.route(*args)
        for dist,net,u,v,a,c in pending:
            blocked=[copper[z].union(*(s for k,s in obs[z].items() if k!=net)) for z in (0,1)]
            path=route((*a,int(pads[u][2])),(*c,int(pads[v][2])),blocked,no_via,w,h,28000)
            if len(path)<2 or sum(math.dist(i[:2],j[:2]) for i,j in zip(path,path[1:]))>1.65*dist:continue
            add(path,net,u,v)
    if n in ('CTRL','PANEL'):
        for layer in (k.B_Cu,k.F_Cu):
            z=k.ZONE(b)
            z.SetLayer(layer)
            z.SetNet(b.FindNet('/GND'))
            z.SetZoneName('GND candidate')
            z.SetLocalClearance(k.FromMM(.25))
            z.SetMinThickness(k.FromMM(.25))
            z.SetPadConnection(k.ZONE_CONNECTION_FULL)
            poly=z.Outline()
            poly.NewOutline()
            for x,y in [(.75,.75),(W-.75,.75),(W-.75,H-.75),(.75,H-.75)]:
                poly.Append(k.FromMM(x),k.FromMM(y))
            b.Add(z)
        filler=k.ZONE_FILLER(b)
        b.BuildConnectivity()
        filler.Fill(b.Zones())
    assert done and k.SaveBoard(str(pcb),b)
    (here/'evidence'/f'{n}.paths.json').write_text(json.dumps(dict(step_mm=step,slots=slots,paths=done),indent=1)+'\n')
    print(n,'total',len(done),flush=True)
for name in sys.argv[1:]:build(name)
