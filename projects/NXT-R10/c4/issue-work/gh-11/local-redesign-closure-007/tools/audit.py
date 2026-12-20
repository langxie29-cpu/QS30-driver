import re,json,math,xml.etree.ElementTree as ET,csv,collections,hashlib
from pathlib import Path as P
from shapely.geometry import LineString,box,Point
from shapely.strtree import STRtree
d=json.load(open('now.json'));base=json.load(open('evidence/R2/baseline_geometry.json'))
D=P('evidence/R2');D.mkdir(exist_ok=True)
def write(file,head,rows):
 with (D/(file+'.csv')).open('w') as out:
  w=csv.writer(out);w.writerow(head.split());w.writerows(rows)
def pins(fp):return {(r,p['num']):p['net'] for r,f in fp.items() for p in f['pads'] if p['num']}
def HV(b,n):
 return bool(re.fullmatch(r'/(HV|K[123]_\d|A[123](_MID)?)' if b=='DRV' else r'/(HV_BUS|HV[123]|BOOST_SW|BLEED_[AB]|(BOOST_FB|OV_SENSE|READY_SENSE)_[12]|OV2_H[12])',n))
def shape(i):
 nm,n,l,t,(x,y,a,b),r=i
 if t=='line':return LineString([(x,y),(a,b)])
 if a==b==0:return Point(x,y)
 if a*b==0:return LineString([(x-a,y-b),(x+a,y+b)])
 return box(x-a,y-b,x+a,y+b)
changes=[];issues=[];bom=[];nearest=[];fail=[];summary=[];length=[];mapping=[];drills=[];mech=[]
for b in ('CTRL','PANEL','DRV','PWR'):
 f=d[b]['fp'];o=base[b]['fp'];path=P('cad',b);e=P('evidence/final')
 assert d[b]['box']==base[b]['box']
 for i in range(1,5):assert f['H'+str(i)]==o['H'+str(i)]
 vh=['J2'] if b=='DRV' else ['J5','J6','J7'] if b=='PWR' else []
 for r in o:
  if r in vh:
   assert f[r]['id']=='ED004:VH_B2P4' and f[r]['pos']==o[r]['pos'] and f[r]['pads']==[p for p in o[r]['pads'] if p['num'] in ('1','4')]
   continue
  if r.startswith('J') and not(b=='DRV' and r in ['J3','J4','J5']):assert o[r]==f[r],r
 old=pins(o);new=pins(f)
 for (ref,num),orig in old.items():
  if ref in vh and num in ('2','3'):
   assert orig==f'unconnected-({ref}-Pad{num})' and (ref,num) not in new
   continue
  remap=b=='DRV' and ref.startswith('Q') and ref!='Q1'
  k={'2':'3','3':'2'}.get(num,num) if remap else num
  expected='/CUT_IN' if b=='PWR' and ref=='U3' and num in ('15','16') else orig
  assert new[ref,k]==expected,(b,ref,num,orig,new[ref,k])
 for r,fp in f.items():
  if fp!=o.get(r):changes.append([b,r,o.get(r,{}).get('id','NEW'),fp['id'],o.get(r,{}).get('pos',''),fp['pos'],fp['theta']])
  for p in fp['pads']:
   if p['drill']:drills.append([b,r,p['num'],*p['xy'],*p['wh'],p['drill'],round((min(p['wh'])-p['drill'])/2,4)])
 if b=='PWR':
  for r,pads in json.load(open('evidence/T2/pins.json')).items():
   for no,z in pads.items():assert new[r,no].lstrip('/')==z,(r,no,z)
 if b=='DRV':
  for i in range(30):
   q='Q'+str(i+2);a=10+i*2+2*(i//10);r='R'+str(a);rp='R'+str(a+1)
   bn=new[q,'1'];cn=new[q,'2']
   assert f[q]['id']=='Issue7:MJD340-13' and f[q]['paste']==3 and f[q]['back']==0
   assert new[q,'3']==new[rp,'2']=='/GND' and bn==new[r,'2']==new[rp,'1'] and new[r,'1']==f'/BIT{i:02d}'
   j=next(k for k,z in new.items() if k[0].startswith('J') and z==cn)
   u=next(k for k,z in new.items() if k[0].startswith('U') and z==new[r,'1'])
   mapping.append([*u,new[r,'1'],r,rp,q,bn,cn,'/GND',*j])
 x=ET.parse(e/(b+'.xml'));comps={a.get('ref'):a for a in x.findall('components/comp')}
 rows=list(csv.DictReader((path/'BOM.csv').open()));assert len(set(r['ref'] for r in rows))==len(rows)
 for row in rows:
  r=row['ref'];part=row['mpn'];fp=row['footprint'];qty=row.get('system_qty',row.get('qty'))
  bom.append([b,r,part,fp,row.get('assembly','PCB'),qty,row.get('dnp','False'),row['group']])
  if r not in comps:issues.append([b,r,'missing in xml']);continue
  v=comps[r].findtext("fields/field[@name='MPN']")
  if part!=v:issues.append([b,r,'MPN',part,v])
  if fp!=(comps[r].findtext('footprint') or ''):issues.append([b,r,'sch fp',fp,comps[r].findtext('footprint')])
  if row.get('assembly','PCB')=='PCB' and f.get(r,{}).get('id')!=fp:issues.append([b,r,'PCB fp',fp,f.get(r,{}).get('id')])
 for r in set(comps).union(f)-set(r['ref'] for r in rows):
  if not r.startswith('H'):issues.append([b,r,'not in BOM'])
 erc=json.load(open(e/(b+'-erc.json')));drc=json.load(open(e/(b+'-drc.json')))
 summary.append([b,len(rows),len(f),sum(len(s['violations']) for s in erc['sheets']),*[len(drc[k]) for k in ['violations','unconnected_items','schematic_parity']],len(json.load(open(path/('NXT-'+b+'.kicad_pro')))['board']['design_settings']['drc_exclusions'])])
 if b in ['CTRL','PANEL']:continue
 items=d[b]['copper'];core=[shape(i) for i in items];idx=STRtree(core);mins={};nets=collections.defaultdict(list)
 for j,it in enumerate(items):
  name,n,l,t,g,rad=it;nets[n].append(it)
  if not HV(b,n):continue
  for k in idx.query(core[j],predicate='dwithin',distance=12):
   nm,m,ly,ty,gg,r=items[k]
   if m==n or not set(l)&set(ly):continue
   dist=round(core[j].distance(core[k])-rad-r,6)
   pair=[b,n,name,t,m,nm,ty,''.join(sorted(set(l)&set(ly))),dist,round(dist-.04-.1*((t=='pad')+(ty=='pad')),6)]
   if n not in mins or dist<mins[n][8]:mins[n]=pair
   if dist<2 and (not HV(b,m) or j<k):fail.append(pair)
  for h in ['H1','H2','H3','H4']:
   sep=core[j].distance(Point(f[h]['pos']))-rad
   mech.append([b,h,n,name,sep,sep-3.5])
 for n,v in nets.items():
  length.append([b,n,len([1 for i in v if i[3]=='pad']),len([1 for i in v if i[3]=='via']),round(sum(math.dist(i[4][:2],i[4][2:]) for i in v if i[3]=='line'),4),sorted(set(round(i[5]*2,3) for i in v if i[3]=='line'))])
 nearest.extend(mins.values())
for row in summary:print(row)
print('mismatches',len(issues),issues[:4]);print('under 2',len(fail),sorted(fail,key=lambda v:v[8])[:3])
write('changes','board ref old_fp new_fp old_xy xy rotation',changes)
write('nets','board net pads vias length_mm widths_mm',sorted(length))
write('drills','board ref pin x y w h hole annular_nominal',drills)
write('mapping','register pin bit series pulldown ref base_1 collector_2 emitter_3 terminal pin',mapping)
write('BOM','board ref mpn footprint assembly system_qty dnp group',bom)
write('bom_review','board ref issue bom cad',[v+['']*(5-len(v)) for v in issues])
write('checks','board BOM_rows footprints ERC DRC opens parity exclusions',summary)
head='board net object type other_net other_object other_type layer nominal_mm sensitivity_mm'
write('minimum',head,sorted(nearest));write('under2',head,sorted(fail,key=lambda v:v[8]))
write('mount','board hole net object axis_distance_mm assumed_R3.5_margin_mm',[min((x for x in mech if x[0]==b and x[1]==h),key=lambda x:x[4]) for b in ('DRV','PWR') for h in ('H1','H2','H3','H4')])
