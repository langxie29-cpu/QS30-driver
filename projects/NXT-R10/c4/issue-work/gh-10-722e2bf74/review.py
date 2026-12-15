"""Independent copper readback, clearance screen and schematic review plots (not fab layers)."""
import math,csv,hashlib,json,html,re,sys,collections
from pathlib import Path
import pcbnew as k
d=Path(__file__).resolve().parent
r=d.parent/'gh-8-148463a7c/r3'
def read(f):return json.loads(f.read_bytes())
def xy(p):return tuple(round(k.ToMM(i),6) for i in p)
def geometry(board):
    a=[]
    for t in board.GetTracks():
        if isinstance(t,k.PCB_VIA):
            a.append(('via',t.GetNetname(),xy(t.GetPosition()),t.GetWidth(k.F_Cu),t.GetDrillValue()))
        else:a.append((t.GetLayerName(),t.GetNetname(),xy(t.GetStart()),xy(t.GetEnd()),t.GetWidth()))
    return sorted(a)
def review(n):
    native=d/'cad'/n/f'NXT-{n}.kicad_pcb'
    facts=read(d/'dfm'/f'{n}.json')
    screen=read(d/(n.lower()+'-dfm')/'review.json')
    assert facts['sha256']==screen['sha256']==hashlib.sha256(native.read_bytes()).hexdigest()
    assert screen['release'] is False
    b=k.LoadBoard(str(native))
    if len(sys.argv)>1:
        fresh=Path(sys.argv[1])
        rb=k.LoadBoard(str(fresh/native.relative_to(d)))
        assert geometry(b)==geometry(rb)
        alt=read(fresh/'dfm'/f'{n}.json')
        for key in ['lands','vias','thermal','samples']:assert sorted(facts[key])==sorted(alt[key])
        assert read(fresh/'evidence'/f'{n}.paths.json')==read(d/'evidence'/f'{n}.paths.json')
    info=read(d/'evidence'/f'{n}.native.json')
    assert info['pcb_sha256']==facts['sha256']
    if n in ['DRV','PWR']:
        previous=sorted((*sorted([a['ref1']+'.'+a['pad1'],a['ref2']+'.'+a['pad2']]),float(a['bbox_gap_mm'])) for a in csv.DictReader(open(r/'dfm/screen.csv')) if a['board']==n)
        assert previous==sorted(tuple(x[:3]) for x in screen['pairs'])
    hv=[(pad,x,y,x+w,y+h) for pad,net,x,y,w,h in facts['lands'] if re.match(r'^/(K\d_|A\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|OV_SENSE_[12]|READY_SENSE_[12]|BOOST_FB_[12])',net)]
    closest=None
    W,H=[max(q[i] for q in info['holes'])+5 for i in [0,1]]
    canvas=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-6 -12 {W+12} {H+23}" width="{int((W+12)*12)}" font-family="DejaVu Sans,sans-serif"><rect x="-6" y="-12" width="{W+12}" height="{H+23}" fill="#eef1f4"/><rect width="{W}" height="{H}" fill="#102d3a"/>']
    def label(x,y,size,text,color='#122b40'):
        canvas.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}">{html.escape(text)}</text>')
    label(0,-6,2.6,f'NXT   /   {n}     +     C011')
    label(0,-2.2,1.7,f'{W:g} × {H:g} mm     /     NON-RELEASE     /     {info["unconnected"]} unconnected')
    if n=='CTRL':canvas.append('<rect x="11.025" width="48" height="7.125" fill="#7c4046"/>')
    for x,y in info['holes']:
        canvas.append(f'<circle cx="{x}" cy="{y}" r="4.6" fill="none" stroke="#dd9b5f" stroke-width=".16" stroke-dasharray=".5 .4"/><circle cx="{x}" cy="{y}" r="1.6" fill="#eef1f4"/>')
    for fp in b.GetFootprints():
        ref=fp.GetReference()
        if ref.startswith('H'):continue
        for pad in fp.Pads():
            q=pad.GetBoundingBox()
            x,y,w,h=[k.ToMM(i) for i in [q.GetX(),q.GetY(),q.GetWidth(),q.GetHeight()]]
            color='#f86b6b' if any(item.startswith(ref+'.') and item==ref+'.'+pad.GetNumber() for pair in screen.get('pairs',[]) for item in pair[:2]) else '#a1b5b8'
            canvas.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx=".12" fill="{color}"><title>{html.escape(ref+"."+pad.GetNumber()+" "+pad.GetNetname())}</title></rect>')
    for t in b.GetTracks():
        if isinstance(t,k.PCB_VIA):
            x,y=xy(t.GetPosition())
            assert t.GetWidth(k.F_Cu)==650000 and t.GetDrillValue()==300000
            canvas.append(f'<circle cx="{x}" cy="{y}" r=".23" stroke="#fdebb8" stroke-width=".16" fill="#102d3a"/>')
            continue
        (x,y),(u,v)=xy(t.GetStart()),xy(t.GetEnd())
        color='#ffb359' if t.GetLayer()==k.F_Cu else '#30d6ee'
        canvas.append(f'<path d="M{x} {y}L{u} {v}" stroke="{color}" stroke-width=".21" stroke-linecap="round"><title>{html.escape(t.GetNetname())}</title></path>')
        if hv:
            length=math.dist((x,y),(u,v))
            count=math.ceil(length/.05)
            for j in range(count):
                a=x+(u-x)*(j+.5)/count
                c=y+(v-y)*(j+.5)/count
                # Midpoint sampling lower bound subtracts half interval plus half trace width.
                gap,pad=min((math.hypot(max(X-a,a-U,0),max(Y-c,c-V,0))-.1-length/(2*count),pad) for pad,X,Y,U,V in hv)
                assert gap>=2
                if closest is None or gap<closest[0]:closest=[gap,t.GetNetname(),pad]
    for ref,x,y,*_ in info['assembly']:
        if ref[0] in 'UJ':
            canvas.append(f'<rect x="{x-1.6}" y="{y-.85}" width="3.2" height="1.7" rx=".2" fill="#071e28"/>')
            label(x-1.23,y+.46,1.2,ref,'#fff')
    label(0,H+4,1.55,'F.Cu orange   /   B.Cu cyan   /   pad boxes   /   pours hidden')
    label(0,H+7.5,1.4,'Top view   •   red pads indicate 2 mm screen hits   •   review only','#984423')
    canvas.append('</svg>')
    (d/'evidence'/f'{n}.svg').write_text('\n'.join(canvas))
    return dict(segments=sum(info['layers'].values()),vias=len(info['vias']),unconnected=info['unconnected'],hv_pairs=len(screen.get('pairs',[])),min_track_hv_lower_bound_mm_net_pad=closest,geometry_sha256=hashlib.sha256(json.dumps(geometry(b)).encode()).hexdigest())
result={n:review(n) for n in ['CTRL','DRV','PANEL','PWR']}
print(result)
(d/'evidence/geometry.json').write_text(json.dumps(result,indent=2)+'\n')
