"""Digital envelope, not analog qualification."""
from load import estimate
from pathlib import Path
import itertools,json,xml.etree.ElementTree as ET
d=Path(__file__).resolve().parent
xml=ET.parse(d.parent/'evidence/PANEL.xml')
pins={(p.get('ref'),p.get('pin')):n.get('name') for n in xml.findall('./nets/net') for p in n}
def check(r,seq):
 for i,v in enumerate(seq,1):
  if v:assert pins[r,str(i)]=='/'+v,(r,i)
check('U5',['LAT','PANEL_3V3',None,'GND','FRESH','PANEL_RESET_N','PANEL_3V3','PANEL_3V3'])
check('U6',['REQ','FRESH','GND','LED_ON','PANEL_3V3'])
check('U7',['LED_ON','LIGHT','GND','SINK_ON','PANEL_3V3'])
check('Q1',['BLANK_BASE','GND','BLANK'])
check('U8',['+5V','GND','LED_ON','LED_CT','LED_5V','LED_5V'])
check('R14',['PANEL_3V3','BLANK'])
for i in range(9):
 check('R'+str(20+i),['PANEL_3V3','KEY'+str(i)])
 check('C'+str(18+i if i<8 else 27),['KEY'+str(i),'GND'])
states=[]
for reset_n,latched,req,light in itertools.product((False,True),repeat=4):
 fresh=reset_n and latched
 power=req and fresh; blank=not (power and light)
 assert (not blank)==all((reset_n,latched,req,light))
 states.append([reset_n,latched,req,light,power,blank])
ma=1.208*43.8/20
data=dict(order='reset_n latched_since_reset req light power blank',logic=states,ma_typ=ma,all_on_W=ma*72*5/1000,keys_mA=9*3.3/10,wire_assumed_ohm_m=.22,contact_ohm=.05,loads={str(l):estimate(ma,l,.22,.05) for l in (.3,.4,.6)})
(d/'checks.json').write_text(json.dumps(data,indent=2)+'\n')
print(data['loads']['0.4'])
