from dataclasses import replace
from pathlib import Path as P
import math,csv,hashlib,gzip
import c2_r2 as sw
assert hashlib.sha256(P('tools/c2_base.py').read_bytes()).hexdigest()=='59cdc8d54678f93dac9dab8447441832c961d2dc48ccaeb489593f176a019d58'
sw.BLEED+=1/(3*499000+3160)
sw.OVP=178.6261
D=P('evidence/R2')
deadline=-326700*.95e-6*math.log(1-1.223/3.3)
with (D/'cycles.csv').open('w') as f:
 w=csv.writer(f);start=True
 for cap in [4.7,10]:
  for corner,design in [('nom',sw.Design(cap=(cap+.1)*1e-6)),('cold',sw.Design(vin=21,l=176e-6,cap=(cap*1.2+.11)*1e-6,freq=85e3,limit=.093,rs=.09191)),('high',sw.Design(vin=26.4,l=242e-6,cap=cap*.8e-6,freq=115e3,dmax=.90))]:
   design=replace(design,r_mos=.375,efuse_r=.32,efuse_slew=1/(2*8000*22e-9),c_in=4.8e-6)
   for typ,z in [('blank',dict(load=0)),('normal',dict(load=.027)),('stress',dict(load=.0297)),('early',dict(load=.0297)),('dump',dict(load=.0297,step=.18)),('line',dict(load=.0297,vin_step=.18,vin_after=21)),('fb',dict(load=.0297,fault='fb_open_high_side',fault_at=.18)),('open',dict(load=.0297,fault='one_bleeder_open',fault_at=.18)),('short_proxy',dict(load=.0297,fault='short_47r',fault_at=.18))]:
    result,rows=sw.model(design,sw.Case('cold_full' if typ=='early' else typ,seconds=.26,**z),startup_deadline=deadline)
    if start:w.writerow(['cap_uF','corner','case','unfiltered_rms_A_last20ms','Q2_on_A2_avg','Poverlap_W_assumed']+list(result));start=False
    w.writerow([cap,corner,typ,*sw.numbers]+list(result.values()))
    if typ in ['normal','early','stress']:print(cap,corner,typ,round(result['peak_v'],2),round(result['final_v'],2),result['trip_reason'],result['hiccup_events'],*[round(i,4) for i in sw.numbers])
    if typ in ['stress','dump','fb','early']:
     with gzip.open(D/f'{cap}_{corner}_{typ}.csv.gz','wt') as g:
      o=csv.writer(g);o.writerow('t rail u v peak comp i duty latch eflatch hiccup tubes'.split());o.writerows(rows)
