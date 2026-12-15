import sys
sys.path.insert(0,sys.argv[1])
from search import route
def run(s,t,blocked,via,w,h,limit):
    result=route(s,t,blocked,via,w,h,limit)
    if result:
        assert result[0]==s and result[-1]==t and len(result)==len(set(result))
        for x,y,z in result:assert 0<=x<w and 0<=y<h and z in (0,1) and (x,y) not in blocked[z]
        for (x,y,z),(u,v,q) in zip(result,result[1:]):
            if z!=q:assert (x,y)==(u,v) and (x,y) not in via
            else:
                assert max(abs(x-u),abs(y-v))==1
                assert (x,v) not in blocked[z] and (u,y) not in blocked[z]
    return result
s,t=(2,4,0),(28,4,0)
a=[{(15,y) for y in range(10)},set()]
v={(x,y) for y in range(10) for x in [2,3,27,28]}
p=run(s,t,a,v,31,10,5000)
assert p and len(p)==29 and p==run(s,t,a,v,31,10,5000)
assert not run(s,t,a+a[:0],{(x,y) for y in range(10) for x in range(31)},31,10,5000)
assert not run(s,t,a,v,31,10,1)
assert not run((0,0,0),(1,1,0),[{(0,1),(1,0)},set()],{(0,0)},2,2,50)
assert len(run((0,0,0),(20,20,0),[set(),set()],set(),25,25,2000))==21
print('Two layer detours, diagonal clearance, via exclusion, bounded failure and determinism verified')
