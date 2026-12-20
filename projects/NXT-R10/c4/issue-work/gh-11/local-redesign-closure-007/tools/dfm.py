import pcbnew as k,math,csv,json,collections
from pathlib import Path as P
from shapely.geometry import box,Point,LineString
from shapely.strtree import STRtree
root=P('evidence/R2')
def save(n,h,rows):
 with (root/(n+'.csv')).open('w') as f:
  w=csv.writer(f);w.writerow(h.split());w.writerows(rows)
a=json.load(open('now.json'))
records=[];summary=[];edges=[];cans=[];mech=[];height={'C32':18,'C33':2.5,'Q2':20.15}
for b in ['CTRL','PANEL','DRV','PWR']:
 board=k.LoadBoard('cad/'+b+'/NXT-'+b+'.kicad_pcb')
 boxes={}
 for f in board.GetFootprints():
  r=f.GetReference()
  bb=f.GetBoundingBox(False,False)
  x,y,w,h=[v/1e6 for v in [bb.GetX(),bb.GetY(),bb.GetWidth(),bb.GetHeight()]]
  boxes[r]=box(x,y,x+w,y+h)
  records.append([b,r,f.GetFPIDAsString(),f.GetLayerName(),*a[b]['fp'][r]['pos'],f.GetOrientationDegrees(),x,y,w,h,height.get(r,'') if b=='PWR' else ''])
 if b=='PWR':
  for ref,obj in [('C32',Point(88.5,37).buffer(5.25,quad_segs=256)),('Q2',box(97-7.875,58-2.575,97+7.875,58+2.575)),('C33',box(98.2-2.45,36.35-1.8,98.2+2.45,36.35+1.8))]:
   for r,v in boxes.items():
    if ref!=r and obj.distance(v)<10:cans.append([ref,r,round(obj.distance(v),5)])
 t=[tr for tr in board.GetTracks() if tr.GetClass()=='PCB_TRACK'];v=[tr for tr in board.GetTracks() if tr.GetClass()=='PCB_VIA']
 rings=[(i.GetWidth(k.F_Cu)-i.GetDrillValue())/2e6 for i in v]
 summary.append([b,*a[b]['box'],len(t),len(v),min([j.GetWidth()/1e6 for j in t],default=''),min(rings,default=''),min([i.GetDrillValue()/1e6 for i in v],default=''),len(board.Zones())])
 if b not in ['PWR','DRV']:continue
 items=a[b]['copper']
 def geo(i):
  nm,n,l,t,(x,y,a1,b1),r=i
  if t=='line':return LineString([(x,y),(a1,b1)])
  if a1==b1==0:return Point(x,y)
  if a1*b1==0:return LineString([(x-a1,y-b1),(x+a1,y+b1)])
  return box(x-a1,y-b1,x+a1,y+b1)
 g=[geo(i) for i in items]
 for j,i in enumerate(items):
  if i[3]!='via':continue
  dist,r=min((g[j].distance(g[ii])-i[5]-z[5],z[0]) for ii,z in enumerate(items) if z[3]=='pad')
  edges.append([b,i[0],i[1],r,round(dist,6)])
 for r,fp in a[b]['fp'].items():
  if not (b=='DRV' and r.startswith('Q') and r!='Q1' or b=='PWR' and r in ['Q2','C32','C33']):continue
  lead='2' if r.startswith('Q') else '1'
  j=next(j for j,i in enumerate(items) if i[0]==r+'.'+lead)
  for ii,i in enumerate(items):
   if i[0].split('.')[0]==r and i[1]!=items[j][1]:
    gap=g[j].distance(g[ii])-items[j][5]-i[5]
    mech.append([b,items[j][0],i[0],gap,gap-.24])
print('assembly',summary,sorted(cans,key=lambda x:x[2])[:6],min(edges,key=lambda x:x[-1]))
save('assembly','board ref library side x y angle bbox_x bbox_y bbox_w bbox_h body_max_z_without_standoff',sorted(records))
save('fabrication','board outline_bbox_w outline_bbox_h tracks vias minimum_trace via_ring via_drill zone_objects',summary)
save('body_xy','ref neighbour max_body_to_footprint_bbox_mm',sorted(cans,key=lambda x:x[2]))
save('via_to_pad','board via net closest_pad ring_gap_mm',sorted(edges,key=lambda x:x[-1]))
save('local_gaps','board pad other_pad nominal_mm sensitivity_mm',sorted(mech))
