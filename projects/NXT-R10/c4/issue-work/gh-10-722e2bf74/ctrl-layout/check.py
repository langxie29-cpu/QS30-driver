import json,sys,math,itertools,subprocess,tempfile,hashlib
from pathlib import Path
d=Path(sys.argv[1])
data=json.loads(Path(sys.argv[2]).read_text())
ans=json.loads((d/'layout.json').read_text())
p=data['pos']
pins=data['pins']
def points(net,m):
    out={}
    for key,xy in pins[net].items():
        ref=key.split('.')[0]
        out[key]=[v+p[m[ref]][i]-p[ref][i] for i,v in enumerate(xy)] if ref in p else xy
    return out
def dist(net,m,edges=None):
    a=points(net,m)
    length=0
    visited={min(a)}
    while len(visited)<len(a):
        cost,nxt=min((math.dist(a[i],a[j]),j) for i in visited for j in a.keys()-visited)
        length+=cost
        visited.add(nxt)
    if edges is not None:
        assert len(edges)==len(a)-1
        reach={min(a)}
        for _ in a:
            for u,v in edges:
                if u in reach or v in reach:reach.update([u,v])
        assert reach==set(a)
        assert abs(sum(math.dist(a[u],a[v]) for u,v in edges)-length)<1e-5
    return length
def check():
    assert data['sha256']==ans['sha256']
    assert set(ans['slots'])==set(ans['slots'].values())==set(p)
    assert set(ans['edges'])==set(pins)
    affected=[k for k in pins if any(a.split('.')[0] in p for a in pins[k])]
    total=lambda m:sum(dist(k,m) for k in affected)
    best=min(total(dict(zip(p,t))) for t in itertools.permutations(p))
    assert abs(total(ans['slots'])-best)<1e-5
    for k in pins:dist(k,ans['slots'],ans['edges'][k])
    print(data['board'],len(pins),'trees. Affected nets mm:',total(dict(zip(p,p))),best)
    with tempfile.TemporaryDirectory() as tmp:
        f=Path(tmp)/'result.json'
        subprocess.run(['python3','-B',str(d/'solve.py'),sys.argv[2],str(f)],check=True,timeout=22)
        assert json.loads(f.read_text())==ans
check()
