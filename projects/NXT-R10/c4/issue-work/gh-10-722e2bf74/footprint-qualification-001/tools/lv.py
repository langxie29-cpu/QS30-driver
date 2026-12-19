"""Geometric LV screens. Shapely 2.1+, numpy. Run from delivery root."""
import json,math,heapq,csv,collections
import shapely as sh
from shapely import Point,Polygon,LineString,box
from shapely.ops import nearest_points
import numpy as np
def save(file,x):
 with open('evidence/'+file+'.csv','w',newline='') as f:
  w=csv.DictWriter(f,list(x[0]),lineterminator='\n');w.writeheader();w.writerows(x)
def rnd(x):return round(x,5)
def path(net,source,I):
 # project metal contacts onto centerlines. pads equipotential, one edge per via.
 objs=[];costs={};links=collections.defaultdict(list)
 def edge(a,b,lenmm=0,v=0):
  for i,j in ((a,b),(b,a)):links[i].append((j,lenmm,v))
 def add(g,lay,r,id):objs.append((g,lay,r,id))
 for t in d['tracks']:
  if t['net']==net:add(LineString([t['a'],t['b']]),t['layer'],.1,'T'+t['uuid'])
 for p in d['pads']:
  if p['net']!=net:continue
  for l in layers:
   if l in p['layers']:add(box(*p['bbox']),l,0,p['ref']+'.'+p['pad'])
 for p in d['vias']:
  if p['net']!=net:continue
  u='V'+p['uuid']
  for l in layers:add(Point(p['pos']),l,.3,u+l)
  edge(u+'F.Cu',u+'B.Cu',0,1)
 cuts=collections.defaultdict(set)
 def ix(o,pt):
  g,l,r,key=o
  if not key.startswith('T'):return key
  a=round(g.project(pt),6);cuts[key].add(a);return key+str(a)
 for i,a in enumerate(objs):
  for b in objs[:i]:
   if a[1]!=b[1] or a[0].distance(b[0])>a[2]+b[2]+1e-6:continue
   p,q=nearest_points(a[0],b[0]);edge(ix(a,p),ix(b,q),p.distance(q))
 for key,z in cuts.items():
  z=sorted(z)
  for a,b in zip(z,z[1:]):edge(key+str(a),key+str(b),b-a)
 rho=1.724e-5; rt=rho/(.20*.035);rv=rho*1.6/(math.pi*.30*.020)
 q=[(0.,source,0.,0)]
 while q:
  res,p,mm,n=heapq.heappop(q)
  if p in costs:continue
  costs[p]=(res,mm,n)
  for t,dl,dv in links[p]:
   if t not in costs:heapq.heappush(q,(res+dl*rt+dv*rv,t,mm+dl,n+dv))
 for key in sorted(set(o[3] for o in objs if not o[3].startswith(('T','V')))):
  if key==source:continue
  assert key in costs,(net,key)
  res,mm,n=costs[key]
  power.append(dict(board=name,net=net,source=source,target=key,mm=rnd(mm),via=n,R20_mohm=rnd(res*1000),screen_A=I,mV20=rnd(I*res*1e3),mV70=rnd(I*res*1e3*1.1965),mW20=rnd(I**2*res*1e3)))
layers=['F.Cu','B.Cu'];power=[];coverage=[];coupled=[];dec=[];totals={}
for name in ['CTRL','PANEL']:
 d=json.load(open('evidence/'+name+'.dump.json'))
 for args in ([('/+5V','J1.1',.75),('/CTRL_3V3','U1.3',.5),('/CTRL_3V3','U4.2',.5)] if name=='CTRL' else [('/+5V','J1.1',.25),('/LED_5V','U8.6',.19047744),('/PANEL_3V3','U1.5',.1)]):path(*args)
 zones={}
 for z in d['zones']:
  if z['net']=='/GND':
   for l,a in z['fill'].items():zones[l]=sh.union_all([Polygon(p).buffer(0) for p in a['polys']]);sh.prepare(zones[l])
 assert len(zones)==2
 gv=[v['pos'] for v in d['vias'] if v['net']=='/GND']
 stats=collections.defaultdict(lambda:[0.,0.,0,0.,0.])
 lines=[]
 for t in d['tracks']:
  n=t['net']
  if n=='/GND':continue
  l=t['layer'];a,b=t['a'],t['b'];length=math.dist(a,b)
  if not length:continue
  s=stats[n];num=math.ceil(length/.10);x=(np.arange(num)+.5)/num
  hit=sh.contains_xy(zones[layers[1-layers.index(l)]],a[0]+x*(b[0]-a[0]),a[1]+x*(b[1]-a[1]))
  s[0]+=length;s[1]+=length*(1-hit.mean());s[4]=max(s[4],length*(1-hit.mean()))
  lines.append((n,l,LineString([a,b]),np.subtract(b,a)/length))
 for v in d['vias']:
  if v['net']=='/GND':continue
  s=stats[v['net']];s[2]+=1;s[3]=max(s[3],min(math.dist(v['pos'],a) for a in gv))
 for n,(a,b,c,e,f) in sorted(stats.items()):
  coverage.append(dict(board=name,net=n,length_mm=rnd(a),no_opposite_GND_mm=rnd(b),percent_uncovered=rnd(100*b/a) if a else '',vias=c,worst_nearest_gnd_via_mm=rnd(e),worst_segment_uncovered_sum_mm=rnd(f)))
 totals[name]=[rnd(sum(s[j] for s in stats.values())) for j in [0,1]]
 tree=sh.STRtree([x[2] for x in lines])
 for i,(n,l,g,v) in enumerate(lines):
  for j in tree.query(g,predicate='dwithin',distance=.70001):
   m,ll,h,u=lines[j]
   if j>=i or n==m or l!=ll or abs(v@u)<.999999:continue
   x,y=sorted((np.array(z)-np.array(g.coords[0]))@v for z in h.coords)
   span=min(y,g.length)-max(x,0)
   if span>=2:coupled.append(dict(board=name,net=n,other=m,layer=l,parallel_mm=rnd(span),edge_mm=rnd(g.distance(h)-.2),from_xy=str(g.coords[0]),other_xy=str(h.coords[0])))
 for p in d['pads']:
  if not (p['ref'].startswith('U') and p['net'] in ('/PANEL_3V3','/CTRL_3V3','/+5V')):continue
  for t in d['pads']:
   if t['ref'].startswith('C') and t['net']==p['net']:dec.append(dict(board=name,source=p['ref']+'.'+p['pad'],cap=t['ref'],net=t['net'],centers_mm=rnd(math.dist(p['pos'],t['pos']))))
save('paths',power);save('coverage',coverage);save('coupling',sorted(coupled,key=lambda r:-r['parallel_mm']));save('decoupling',sorted(dec,key=lambda r:r['centers_mm']))
print(totals)
