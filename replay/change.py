from run import *
import csv,shutil
g=json.load(open('ref/geometry.json'))
changes={}
def move(b,n,points):
 for x,y,u,v in points:
  changes[b,'/'+n,x,y]=(u,v)
for x,u in [(17.3,31.9),(44.3,58.8)]:
 move('DRV','HV',[(x,79,x+.2,79.2),(u,79,u-.2,79.2)])
# 45° corners, keep the diagonal next to R31 farther out by shifting the take-off
move('DRV','HV',[(58.8,79,58.95,79.2),(61.2,76.6,61.55,76.6)])
for n,x,y in [('K1_2',10.9,11.5),('K2_0',50.9,51.5),('K2_1',47.3,46.7),('K2_4',37.3,36.7),('K3_2',77.3,76.7),('K3_4',70.9,71.5)]:
 move('DRV',n,[(x,62.2,x,62.55),(y,62.8,y,63.15)])
move('PWR','HV_BUS',[(72.4,82.5,72.65,82.75),(80.5,82.5,80.25,82.75),(66.4,76.5,66.85,76.5),(67.8,77.9,68.05,77.7),(67.8,78,68.05,78.25),(108.6,80.2,108.85,79.95),(108.6,80.9,108.85,80.65)])
move('PWR','GND',[(116.5,87.7,116.5,87.45),(99,87.7,99.25,87.45)])
move('PWR','OV2_OK',[(34.4,59,34.55,59.15),(41.4,59,41.45,59.15),(41.5,58.9,41.7,58.9),(42.2,58.9,42.31,58.9),(42.3,59,42.56,59.15),(50.8,59,50.65,59.15)])
move('DRV','HV',[(31.9,79,32,79.2),(34.4,76.5,34.7,76.5)])
log=[]
for b in ['DRV','PWR','PANEL']:
 for ext in ['kicad_sch','kicad_pcb','csv']:
  f=P(b)/('BOM.csv' if ext=='csv' else 'NXT-'+b+'.'+ext);dest=C/'cad'/f;s=(B/'native'/f).read_bytes().decode()
  if b=='PANEL' and ext=='kicad_sch':s=s.replace('(paper "A0")','(paper "A0" portrait)')
  if b=='PWR':
   for r,old,code in [('R11','47k','RC0603FR-0747KL'),('R67','22k','RC0603FR-0722KL')]:
    if ext=='csv':
     assert r+','+old+','+code in s;s=s.replace(r+','+old+','+code,r+',10k,RC0603FR-0710KL')
    else:
     i=s.index('(property "Reference" "'+r+'"');j=s.index('(property "Footprint"',i) if ext=='kicad_sch' else s.index('(property "Datasheet"',i)
     if ext=='kicad_sch':j=s.index('(pin "',j)
     assert '"Value" "'+old+'"' in s[i:j];s=s[:i]+s[i:j].replace('"'+old+'"','"10k"').replace(code,'RC0603FR-0710KL')+s[j:]
  if ext=='kicad_pcb':
   xx={x[0]:x for x in g[b]['copper'] if x[3]=='line'}
   def sub(m):
    t=m[0];x=xx[re.search(r'uuid "(.*?)"',t)[1]]
    for name,p in [('start',x[4][:2]),('end',x[4][2:])]:
     new=changes.get((b,x[1],*p))
     if new:
      t=re.sub(r"[(]"+name+r" [^)]+[)]",f"({name} {new[0]:g} {new[1]:g})",t)
      log.append([b,x[1],x[2],x[0],name,*p,*new])
    return t
   s=re.sub(r'\t\(segment\n.*?\n\t\)',sub,s,flags=re.S)
  dest.write_bytes(s.encode())
with open(A/'routing.csv','w')as f:
 w=csv.writer(f);w.writerow('board net layer uuid point x0 y0 x1 y1'.split());w.writerows(log)
print(len(log))
