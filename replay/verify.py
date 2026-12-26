from geom import *
import xml.etree.ElementTree as ET,shutil,collections,math
sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
F=A/'regression'
g=json.load(open('trial/geometry.json'));old=json.load(open('ref/geometry.json'))
def write(p,head,data):
 with open(p,'w',encoding='utf-8-sig')as f:w=csv.writer(f);w.writerow(head.split());w.writerows(data)
pins={};res=[];gpio={};diff=[];routes=[]
lock=json.load(open(O/'BASELINE-LOCK.json'))
for f,d in lock['CAD_BOM_SHA256'].items():assert sha(B/'native'/P(f).relative_to('NXT-PMR-014/UPDATED-CAD'))==d
for b in boards:
 p=F/b;v=C/'manufacturing'/b;d=g[b];fp=d['fp'];assert fp==old[b]['fp']
 for f in (p/'logs').glob('*.json'):
  a=json.load(open(f));assert not a['exit'];assert all(sha(O/x.split('/outputs/')[-1])==y for x,y in a['sources'].items())
 erc=json.load(open(p/'erc.json'));drc=json.load(open(p/'drc.json'));assert not any(x['violations'] for x in erc['sheets']) and not any(drc[k] for k in ('violations','schematic_parity','unconnected_items'))
 xml=ET.parse(p/'net.xml');parts={q.get('ref'):q for q in xml.iter('comp')};bom={q['ref']:q for q in rows(C/'cad'/b/'BOM.csv')}
 assert set(parts)==set(bom)
 for prev in rows(B/'native'/b/'BOM.csv'):
  r=prev['ref'];q=bom[r];a=parts[r]
  if q!=prev:diff.append([b,r,prev['value'],q['value'],prev['mpn'],q['mpn']])
  assert a.findtext('./fields/field[@name="MPN"]')==q['mpn'],(b,r)
  if r in fp:assert fp[r]['id']==q['footprint']==a.findtext('footprint')
  else:assert q['assembly']=='REMOTE'
  if b=='PWR' and r in ('R11','R67'):assert a.findtext('value')==q['value']=='10k'
 def net(x):return {(q.get('ref'),q.get('pin'),n.get('name'))for n in x.iter('net')for q in n.findall('node')}
 m=net(xml);assert m==net(ET.parse(B/b/'net.xml'))
 actual={(r,t['num'],t['net'])for r,z in fp.items()for t in z['pads']if t['num']}
 assert actual=={x for x in m if x[0] in fp}
 for r,num,name in actual:pins[b,r,num]=name
 write(p/'pins.csv','ref pin net scope',[[*x,'PCB'if x in actual else 'REMOTE'] for x in sorted(m)])
 if b=='CTRL':
  for n in xml.iter('net'):
   for q in n.findall('node'):
    if q.get('ref')=='U4':gpio[q.get('pinfunction')]=(q.get('pin'),n.get('name'))
 cpl=rows(v/'CPL.csv');assert {x['Ref']for x in cpl}=={r for r,q in fp.items() if q['paste']}
 for x in cpl:
  px,py=fp[x['Ref']]['pos'];assert abs(float(x['PosX'])-px)<.00001 and abs(float(x['PosY'])+py)<.00001 and x['Side']=='top'
 for x in cpl:
  if b=='PWR' and x['Ref']in ('R11','R67'):assert x['Val']=='10k'
 shutil.copy(C/'cad'/b/'BOM.csv',v)
 job=json.load(open(next((v/'gerber').glob('*.gbrjob'))));assert all((v/'gerber'/q['Path']).exists()for q in job['FilesAttributes'])
 (v/'stackup.json').write_text(json.dumps({'status':'NON-RELEASE · KiCad export defaults only','layers':job['MaterialStackup']},indent=2))
 assert abs(sum(q.get('Thickness',0)for q in job['MaterialStackup'])-1.6)<1e-6
 assert all(fp['H'+str(i)]['pads'][0]['drill']==3.2 for i in range(1,5))
 res.append([b,0,0,0,0,len(actual),len(m-actual),len(bom),len(cpl),d['tracks'],len(d['zones']),*[sha(C/'cad'/b/('NXT-'+b+'.kicad_'+ext))for ext in ['pcb','sch']]])
 for n in sorted(set(x[1]for x in d['copper'])):
  if n not in ['/GND','/HV_BUS','/HV','/SHUNT_HI','/BOOST_SW','/BOOST_IN','/ARMED','/OV2_EN','/DRV_3V3','/CTRL_3V3','/PANEL_3V3','/+5V','/SAFE5']:continue
  def route(obj):
   x=[t for t in obj[b]['copper']if t[1]==n];return [round(sum(math.dist(t[4][:2],t[4][2:])for t in x if t[3]=='line' and t[2]==l),4)for l in ['F','B']]+[sum(t[3]=='via'for t in x),min((t[-1]*2 for t in x if t[3]=='line'),default=None)]
  routes.append([b,n,*route(old),*route(g),sum(z[1]==n for z in d['zones']),';'.join(sorted(t[0]for t in d['copper']if t[3]=='pad'and t[1]==n))])
assert len(diff)==2
write(F/'boards.csv','board ERC DRC unrouted parity physicalPins remotePins BOM CPL tracksAndVias zones PCB_SHA SCH_SHA',res)
write(F/'returns.csv','board net F0_mm B0_mm vias0 minWidth0 F1_mm B1_mm vias1 minWidth1 zones nodes',routes)
write(F/'BOM-diff.csv','board ref old new oldMPN newMPN',diff)
h=[]
for r in rows(O/'baseline/HARNESS-CHECK.csv'):
 a=r['端点'];b1,j=a.split('.');name=pins[re.sub(r'DRV\d','DRV',b1),j,r['引脚']];assert name==r['RC013网络']
 dst=r['C12候选对端'];other='physical pending'
 if '.' in dst:
  u,z=dst.split('.');other=pins[re.sub(r'DRV\d','DRV',u),z,r['对端脚']];assert other==r['对端网']
 h.append([a,r['引脚'],name,dst,r['对端脚'],other,r['限制'],'HOLD'])
write(F/'harness.csv','from pin net to pin2 checkedNet limitation gate',h)
app=(C/'firmware/main/app_main.c').read_text();gg=[]
for key,num in re.findall(r'#define PIN_(\w+)\s+(\d+)',app):
 pad,net=gpio['GPIO'+num];expect={'CLK':'CLK_COMMON','LATCH':'LATCH_COMMON','HV_READY':'HV_READY_LOCAL','ARM_BUTTON':'ARM_BUTTON_N'}.get(key,key)
 assert net=='/'+expect
 gg.append([key,num,pad,net,'MATCH'])
assert len(gg)==11
for n,(pad,net)in gpio.items():
 if n.startswith('GPIO')and not net.startswith('unconnected')and n[4:] not in [a[1] for a in gg]:gg.append(['-',n[4:],pad,net,'NO PIN MACRO'])
write(F/'gpio.csv','macro GPIO U4pad net check',gg)
print(res,len(h),diff)
