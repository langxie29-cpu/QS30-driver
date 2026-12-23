import csv, collections
INP=[(a,b,d,l,p,o) for a in(0,1) for b in(0,1) for d in(0,1) for l in(0,1) for p in(0,1) for o in(0,1)]
SC=[("none",{}),("blindA",{"blind":{0}}),("blindB",{"blind":{1}}),("weldA",{"weld":{0}}),("weldB",{"weld":{1}}),
("latchA",{"latch":{0}}),("latchB",{"latch":{1}}),("crossA",{"cross":{0}}),("crossB",{"cross":{1}}),
("crossAB",{"cross":{0,1}}),("blindAB",{"blind":{0,1}}),("weldAB",{"weld":{0,1}}),("gnd",{"gnd":1})]
def step(st,inp,f):
    ok=(inp[0],inp[1]);door,low,press,ov=inp[2],inp[3],inp[4],inp[5]
    blind=f.get("blind",set());weld=f.get("weld",set());latch=f.get("latch",set());cross=f.get("cross",set())
    h=[ok[i] and door and (not ov or i in blind) for i in(0,1)]
    perm=[h[i] and (h[1-i] or i in cross) for i in(0,1)]
    ns=[]
    for i in(0,1):
        if i in latch: ns.append(2);continue
        if not perm[i]: ns.append(0);continue
        if st[i]==2: ns.append(2)
        elif not low: ns.append(0)
        elif not press: ns.append(1)
        elif st[i]==1: ns.append(2)
        else: ns.append(0)
    ns=tuple(ns)
    cond=[(i in weld) or ns[i]==2 for i in(0,1)]
    if f.get("gnd"): cond=[True,True]
    return ns,cond[0] and cond[1]
def bfs(f):
    s0=((0,0),);dist={(0,0):0};par={};edges=0;q=collections.deque([(0,0)])
    while q:
        s=q.popleft()
        for inp in INP:
            ns,en=step(s,inp,f);edges+=1
            if ns not in dist: dist[ns]=dist[s]+1;par[ns]=(s,inp);q.append(ns)
    return dist,par,edges
def path(par,t):
    seq=[]
    while t in par: s,inp=par[t];seq.append(inp);t=s
    return list(reversed(seq))
def counterexample(dist,par,f,idx,val):
    for st in dist: # breadth first insertion order
        for x in INP:
            if x[idx]==val and step(st,x,f)[1]:
                return path(par,st)+[x]
    return None
def fmt(p): return "NONE" if p is None else ";".join("".join(map(str,x)) for x in p)
rows=[];res={}
for name,f in SC:
    dist,par,edges=bfs(f)
    ovp=counterexample(dist,par,f,5,1)
    drp=counterexample(dist,par,f,2,0)
    res[name]=(ovp,drp)
    rows.append([name,len(dist),edges,fmt(ovp),fmt(drp)])
with open("logic.csv","w",newline="") as fp:
    w=csv.writer(fp);w.writerow(["scenario","states","edges","ov_shortest","door0_shortest"]);w.writerows(rows)
single=["blindA","blindB","weldA","weldB","latchA","latchB","crossA","crossB"]
for n in single: assert res[n][0] is None and res[n][1] is None,n
assert res["blindAB"][0] is not None and res["blindAB"][1] is None
assert res["weldAB"][0] is not None and res["weldAB"][1] is not None
assert res["gnd"][0] is not None and res["gnd"][1] is not None
f={};s=(2,2)
for i in(0,1):
    inp=[1,1,1,1,1,0];inp[i]=0
    s,en=step(s,tuple(inp),f);assert not en
    inp[i]=1;s,en=step(s,tuple(inp),f);assert not en
    inp[4]=0;s,en=step(s,tuple(inp),f)
    inp[4]=1;s,en=step(s,tuple(inp),f);assert en
print("OK")
