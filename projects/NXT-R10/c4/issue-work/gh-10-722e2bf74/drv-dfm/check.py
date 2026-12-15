from pathlib import Path
import json,sys,math,itertools,subprocess,tempfile,re
d=Path(sys.argv[1])
src=Path(sys.argv[2])
o=json.loads((d/'review.json').read_bytes())
a=json.loads(src.read_bytes())
assert o['sha256']==a['sha256'] and o['release'] is False
if a['lands']:
    pairs=[]
    for (p,u,x,y,w,h),(q,v,X,Y,W,H) in itertools.combinations(a['lands'],2):
        if u==v or not any(re.match(r'^/(K\d_|A\d|HV(?:_BUS|[123]|$)|BLEED|BOOST_SW|OV_SENSE_[12]|READY_SENSE_[12]|BOOST_FB_[12])',i) for i in [u,v]):continue
        gap=math.hypot(max(x-X-W,X-x-w,0),max(y-Y-H,Y-y-h,0))
        if gap<2:pairs.append((min(p,q),max(p,q),round(gap,5),round(2-gap,5)))
    assert len(pairs)=={'DRV':60,'PWR':17}[a['board']]
    assert sorted(pairs)==sorted(tuple(t) for t in o['pairs'])
    print(a['board'],len(pairs),min(i[2] for i in pairs))
else:
    assert set(o['nets'])=={s[0] for s in a['samples']}
    for net,triple in o['nets'].items():
        rows=[s for s in a['samples'] if s[0]==net]
        vals=[math.fsum(r[2] for r in rows),math.fsum(r[2]*(r[4]-r[3])/r[4] for r in rows),sum(v[0]==net for v in a['vias'])]
        assert len(triple)==3 and all(abs(i-j)<1e-5 for i,j in zip(vals,triple)),net
    assert o['rings']==[round((v[-1]-v[-2])/2,5) for v in a['thermal']]
    print(a['board'],len(o['nets']),'nets',sum(r[1] for r in o['nets'].values()),'mm lacking opposite GND sample')
with tempfile.TemporaryDirectory() as td:
    f=Path(td)/'replay.json'
    subprocess.run(['python3','-B',str(d/'audit.py'),str(src),str(f)],check=True,timeout=15)
    assert json.loads(f.read_bytes())==o
