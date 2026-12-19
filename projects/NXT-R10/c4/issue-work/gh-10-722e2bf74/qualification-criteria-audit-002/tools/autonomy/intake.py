from launch import *
import hashlib
c=W/'cache'; a=json.loads((c/'archive.json').read_text())
# Retain one keyed copy of search and primary document captures. Only curated extracted text is submitted to model work.
local=(c/'local/en_60664_1_2007.pdf.txt').read_text()
a['old']='\n'.join(' '.join(s.split()) for s in local.splitlines() if any(x in s for x in ['5.2.2.8','200  ','2,5 ','320  ','5.2.3 ','6.2 ']))[:25000]
a['hist']=(A/'evidence/history.log').read_text()
a['bom']=(A/'evidence/inputs/r3-assembly.csv').read_text()
a['basis']=(A/'evidence/inputs/CLEARANCE-RULE-BASIS.md').read_text()
q=[
 ('ST-MECH','std2','^b +[|].*|^c +[|].*|^e +[|].*'),('ST-RATE','p1','Rthj-case.*|^IDM .*|^VDS .*'),('ST-EOL','p0','STP7NM60N is Obsolete.{0,35}'),
 ('JST','src2','φ1.65.{0,10}|3.96±0.05|B4P-VH$'),('JLC-DOM','src9','回流焊温度.*|SPI锡膏测试.*|焊接面 .*'),('JLC-PCB','src4','Through-holes: .{0,17}|Hole Position Tolerance .{0,18}|SMD pad to pad clearance .{0,33}'),
 ('JLC-Q','std5','C4749118|Shandong Jingdao Microelectronics|SOT-23'),('JLC-RT576','t1','RT1206BRD07576KL'),('JLC-RT499','t1','RT1206BRD07499KL'),('JLC-RC442','t2','RC1206FR-07442KL'),('JLC-RC220','t2','RC1206FR-07220KL'),('JLC-C33','t3','C3216X7T2J104K160AA'),
 ('C33','p2','C3216X7T2J104K160AA|100 nF|630V'),('C32','p5','250BXC4R7M8X11.5|3.50mm'),('RT499','basis','RT1206BRD07499KL'),('RC220','p4','RC1206FR-07220KL|200 V|0.65'),('RT576','basis','RT1206BRD07576KL'),('RC442','basis','RC1206FR-07442KL'),
 ('IEC4','std0','above 30 kHz.{0,20}|basic, supplementary.{0,35}'),('IEC5','src8','IEC 60664-5 Withdrawn'),('IEC1-2007','old','^200 0,400.*|^2,5 2.*|5.2.2.8 .*'),('IEC1-2020','p6','5.3.3.8 .{0,56}|column 3.{0,65}'),('IPC','src7','6.3 Electrical Clearance.{0,55}|1 SCOPE.*'),('IEC62368','t6','IEC 62368-1:2023'),
 ('TI-U12','src5','RT = 220 kΩ.*|0.99 1 1.01 V|93 100 107 mV'),('TI-U10','src6','1.223 1.242 1.260 V'),('GIT','hist','28de4da[a-z0-9]+|0.40 mm|provisional copper screen'),('ASM','bom','^PWR,Q2,.*|^PWR,R29,.*|^DRV,Q2,.*')]
pol={'index.py':(A/'tools/cache_worker.py').read_text()}
for j,(label,key,rx) in enumerate(q):
 assert len(a[key])<85000
 pol[str(j).zfill(2)+'-'+key+'.cache']=json.dumps([[label,rx,a[key]]],ensure_ascii=False)
t=task('references',[root+'/DECISION-REQUEST.md'],'python3 /policy/index.py /policy','test $(wc -l <lookup.csv) = 29 && grep -q ST-MECH brief.txt',['lookup.csv','brief.txt'],pol)
# policy cache remains outside distributable package
import launch as launch_module
launch_module.D=c
launch([t])
