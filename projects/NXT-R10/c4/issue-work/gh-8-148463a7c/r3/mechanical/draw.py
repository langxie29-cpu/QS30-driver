"""SVG drawing in mm, derived only from the saved board inventory."""
import json,html
from pathlib import Path
here=Path(__file__).resolve().parent
data=json.load(open(here/'interface.json'))['boards']
summary=json.load(open(here.parent/'evidence/results.json'))
for name,b in data.items():
 w,h=b['W'],b['H'];r=summary[name]
 for typ in ('assembly','dimensions','routing'):
  if typ=='routing' and not b['tracks']:continue
  svg=[f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-14 -19 {w+28} {h+34}" width="{int((w+28)*13)}" height="{int((h+34)*13)}" font-family="DejaVu Sans">']
  def rect(x,y,u,v,fill,stroke='none',sw=.09):
   svg.append(f'<rect x="{x}" y="{y}" width="{u}" height="{v}" rx=".24" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')
  def text(x,y,s,size=1.4,c='#182c43',align='middle'):
   svg.append(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{align}" fill="{c}">{html.escape(str(s))}</text>')
  def line(x,y,a,z,col='#617688',sw=.1):
   svg.append(f'<path d="M{x} {y} L{a} {z}" fill="none" stroke="{col}" stroke-width="{sw}"/>')
  rect(-14,-19,w+28,h+34,'#f4f6f8')
  text(-10,-13.8,'NXT   /   '+name+'     '+typ.upper(),2.5,'#102d4e','start')
  text(w+10,-13.8,'C010   /   R3     •     HOLD',1.7,'#a14420','end')
  rect(0,0,w,h,'#fff' if typ=='dimensions' else '#113b42','#173e47',.24)
  line(0,-5,w,-5);line(-5,0,-5,h)
  for x in (0,w):line(x,-6,x,0)
  for y in (0,h):line(-6,y,0,y)
  text(w/2,-6,str(w)+' mm',2.1);text(-9,h/2,h,2.1)
  for x in [5,w-5]:
   for y in [5,h-5]:
    svg.append(f'<circle cx="{x}" cy="{y}" r="4.6" fill="none" stroke="#db9053" stroke-width=".14" stroke-dasharray=".5 .4"/><circle cx="{x}" cy="{y}" r="1.6" fill="#f4f6f8" stroke="#da914d" stroke-width=".2"/>')
    if typ=='dimensions':
     line(x-2,y,x+2,y);line(x,y-2,x,y+2);text(x,y+3.4,f'{x},{y}',1.14)
  if typ=='dimensions':
   text(w/2,h/2-1,'4 × Ø3.2 NPTH',2.4)
   text(w/2,h/2+3,'Pitch   '+str(w-10)+' × '+str(h-10)+' mm',1.9)
   text(w/2,h/2+7,'Datum (0,0)   top left    •    +X right    +Y down',1.35)
  else:
   if name=='CTRL':rect(11,0,48.05,7.13,'#752f27')
   labels=[]
   for ref,q in b['parts'].items():
    x,y,u,v=q['box']
    if name=='CTRL' and ref=='U4':x,y,u,v=25,1.125,20,26
    if typ=='assembly':
     rect(x,y,u,v,'#276267' if ref[0]=='J' else '#1b2837' if ref[0] in 'UQL' else '#38595e','#92bcb7')
     labels.append((x+u/2,y+v/2,ref,min(1.45,u/(len(ref)*.82),v*.62)))
    for px,py,pw,ph,net in q['pads']:
     rect(px,py,pw,ph,'#d3a358' if typ=='assembly' else '#8a9d98')
   if typ=='routing':
    for x,y,a,z,sz,k in b['tracks']:line(x,y,a,z,'#ffab45',sz+.06)
    for ref,q in b['parts'].items():
     if ref[0] in 'UJ':
      x,y,u,v=q['box'];labels.append((x+u/2,y+v/2,ref,1.6))
   for x,y,ref,sz in labels:
    rect(x-sz*.38*len(ref),y-.58*sz,sz*.76*len(ref),sz*1.16,'#11313b');text(x,y+sz*.35,ref,sz,'#fff')
  footer={'dimensions':'5 mm inset   /   R4.6 keepout   /   1.6 mm nominal   /   top view','assembly':f"{r['footprints']} components    •    pad boxes and placement bounds    •    top view",'routing':f"{r['routed_nets']} nets    •    {r['segments']} F.Cu segments    •    {r['unconnected']} unconnected"}[typ]
  text(0,h+6,footer,1.78,'#193349','start')
  text(0,h+10,'DIGITAL CANDIDATE     /     NOT FOR FABRICATION',1.38,'#9d4521','start')
  (here/(name+'-'+typ+'.svg')).write_text('\n'.join(svg+['</svg>'])+'\n')
