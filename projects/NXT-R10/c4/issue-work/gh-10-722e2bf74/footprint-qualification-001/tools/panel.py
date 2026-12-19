import json,sys,collections,subprocess
d=json.load(open(sys.argv[1]))
nets=collections.defaultdict(list)
for p in d['pads']:nets[p['net']].append(p)
ids={n:i+1 for i,n in enumerate(nets)}
s=[]
targets=['/L1_DOT2','/L1_MODE0','/L3_KILO']
for n,a in nets.items():
 i=ids[n];soft=len(a)==2 and n.startswith(('/L1_','/L2_','/L3_'))
 s.append(['N',i,n or '_',int(soft),int(n in targets)])
 for p in a:
  x,y,X,Y=p['bbox'];r=(min(X-x,Y-y)/2 if p['shape'] in [0,2] else min(X-x,Y-y)*p['roundrect'] if p['shape']==4 else 0)
  if not n:r=4.65;x,y,X,Y=[p['pos'][0]-r,p['pos'][1]-r,p['pos'][0]+r,p['pos'][1]+r]
  s.append(['P',i,2 if 'B.Cu' in p['layers'] and 'F.Cu' in p['layers'] else int('B.Cu' in p['layers']),x+r,y+r,X-r,Y-r,r])
for t in d['tracks']:s.append(['T',ids[t['net']],int(t['layer']=='B.Cu'),*t['a'],*t['b'],t['width']/2])
for t in d['vias']:s.append(['T',ids[t['net']],2,*t['pos'],*t['pos'],t['width']/2])
q=subprocess.run(sys.argv[3:],input=''.join(' '.join(map(str,x))+'\n' for x in s),text=True,stdout=subprocess.PIPE,check=True)
plan=dict(removed_nets=[],added_tracks=[],added_vias=[])
for l in q.stdout.splitlines():
 n,*pts=l.split();plan['removed_nets'].append(n)
 p=[list(map(float,x.split(','))) for x in pts]
 for a,b in zip(p,p[1:]):
  if a[2]!=b[2]:plan['added_vias'].append(dict(net=n,pos=a[:2]))
  else:plan['added_tracks'].append(dict(net=n,a=a[:2],b=b[:2],layer=['F.Cu','B.Cu'][int(a[2])]))
assert set(targets)<=set(plan['removed_nets'])
json.dump(plan,open(sys.argv[2],'w'),indent=1)
