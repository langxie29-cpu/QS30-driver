"""Search for legal single-via stitches between disconnected GND islands."""
import json,sys
from shapely import *
d=json.load(open(sys.argv[1])); plan=json.load(open(sys.argv[2]))
layers=['F.Cu','B.Cu']
cu=[[],[]];avoid=[];joins=[]
for z in d['zones']:
 if z['net']=='/GND':
  for l,v in z['fill'].items():
   for p in v['polys']:cu[layers.index(l)].append(Polygon(p).buffer(0))
for t in d['tracks']:
 g=LineString([t['a'],t['b']]).buffer(t['width']/2)
 if t['net']=='/GND':cu[layers.index(t['layer'])].append(g)
 else:avoid.append(g.buffer(.51))
for p in d['pads']+d['vias']:
 via='ref' not in p
 g=Point(p['pos']).buffer(p['width']/2) if via else box(*p['bbox'])
 avoid.append(g.buffer(.51 if p['net']!='/GND' else .41))
 if p['net']!='/GND':continue
 ls=[i for i,l in enumerate(layers) if via or l in p['layers']]
 for i in ls:cu[i].append(g)
 if len(ls)==2:joins.append(Point(p['pos']))
parts=[list(get_parts(union_all(c))) for c in cu]
groups=[{(i,j)} for i in [0,1] for j in range(len(parts[i]))]
for p in joins:
 ids=[s for s in groups if any(parts[i][j].covers(p) for i,j in s)]
 for s in ids[1:]:ids[0].update(s);groups.remove(s)
def group(s):return [union_all([parts[i][j] for i,j in s if i==k]) for k in [0,1]]
groups=sorted(map(group,groups),key=lambda a:-sum(x.area for x in a))
print('components',len(groups))
blocked=union_all(avoid)
base=groups.pop(0)
while groups:
 for a in groups:
  common=union_all([a[i].intersection(base[1-i]) for i in [0,1]]).difference(blocked).intersection(box(.95,.95,99.05,69.05))
  if common.is_empty:continue
  c=maximum_inscribed_circle(common,tolerance=.01)
  x,y=list(c.coords)[0]
  print('stitch',x,y,c.length)
  plan['added_vias'].append(dict(net='/GND',pos=[round(x,5),round(y,5)]))
  blocked=blocked.union(Point(x,y).buffer(.82))
  base=[x.union(y) for x,y in zip(base,a)]
  groups.remove(a);break
 else:
  for a in groups:print('unbridged',[(x.area,x.bounds) for x in a])
  break
json.dump(plan,open(sys.argv[3],'w'),indent=2)
