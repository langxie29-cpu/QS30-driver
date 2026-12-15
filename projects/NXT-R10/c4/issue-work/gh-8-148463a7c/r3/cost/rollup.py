from decimal import Decimal as D
from pathlib import Path
import json,csv,sys
from area import areas
from wire import cost
h=Path(__file__).resolve().parent
r3=h.parent
assert areas(2)=={'installed':48800,'assembled':77800,'paid':164000}
assert areas(5)['assembled']==116800 and areas(5)['installed']==areas(1)['installed']==48800
assert cost('0.4',10,1,2,3,1,8,1,1)==(D(281),D(289))
assert cost('0.5',2,0,0,0,0,0,0,2)==(D(3),D(4))
assert len(list(csv.DictReader(open(r3/'mechanical/socket_wires.csv'))))==99
assert len(list(csv.DictReader(open(r3/'panel/harness.csv'))))==90
assert sum(r['assembly']=='REMOTE' for r in csv.DictReader(open(r3/'panel/assembly.csv')))==81
b=json.load(open(r3/'mechanical/interface.json'))['boards']
assert sum(v['W']*v['H']*v['installed'] for v in b.values())==48800
# Hypotheses, not vendor quotes. Per ribbon metre, per pair of mated halves separately, per contact and carrier.
assumptions=dict(low=['0.4',6,2,3,1,'.08',30,'.25',1],high=['0.6',14,6,9,3,'.35',120,'1.20',1])
args='length_m ribbon_per_m header mate retention end labor_per_set carrier pack_m'.split()
(h/'assumptions.json').write_text(json.dumps({k:dict(zip(args,v)) for k,v in assumptions.items()},indent=2)+'\n')
out=[]
for line in csv.DictReader(open(r3.parent/'r2/cost/scenarios.csv')):
 band=line['band'];a=areas(int(line['pwr_paid']))
 wi,wc=cost(*assumptions[band])
 # X16 R2 already charges 20 bare boards, add sensitivity only on the extra 30 cm2 PWR per paid PCB.
 each=D(80 if band=='low' else 180)/20
 premium=each*D('.3')
 # X9 contains the first 0.1 m per socket lead. Longer fastened runs are a length sensitivity only.
 extra=D(0) if band=='low' else D('0.15')*99*D('2')
 inst=D(line['installed'])+wi+premium+extra;cash=D(line['cash'])+wc+premium*5+extra
 out.append(dict(mode=line['mode'],band=band,pwr_paid=line['pwr_paid'],**{k+'_mm2':v for k,v in a.items()},wire_inst=wi,wire_cash=wc,extra_socket_wire=extra,pcb_inst=6*each+premium,pcb_cash=20*each+5*premium,installed=inst,cash=cash,installed_gap=inst-350,cash_gap=cash-1000,parts_spares=line['spares'],pack_remainder=line['pack_remainder'],cash_plus_2_extra_feeders=cash+40))
with open(h/'scenarios.csv','w') as f:
 w=csv.DictWriter(f,list(out[0]),lineterminator='\n');w.writeheader();w.writerows(out)
print((h/'scenarios.csv').read_text())
