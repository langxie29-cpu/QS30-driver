import csv,json,math,collections,itertools
from pathlib import Path as P
D=P('evidence/R2')
def save(n,h,rows):
 with (D/(n+'.csv')).open('w') as f:
  w=csv.writer(f);w.writerow(h.split());w.writerows(rows)
a=json.load(open('now.json'))
def net(b,r,i):return next(p['net'] for p in a[b]['fp'][r]['pads'] if p['num']==str(i))
links=[]
for b,r in [('PWR','J1'),('PWR','J3'),('CTRL','J1'),('CTRL','J3'),('DRV','J1'),('DRV','J2'),('PWR','J5'),('PWR','J6'),('PWR','J7')]:
 for p in a[b]['fp'][r]['pads']:links.append([b,r,p['num'],p['net'],*p['xy']])
save('interfaces','board ref pin net x y',links)
assert all(net(b,r,i)=='/GND' for b,r,i in [('PWR','J1',2),('CTRL','J3',1),('DRV','J2',4),('PWR','J5',4)])
rows=[]
for v in (173.8,200):
 for C in (3.76,5.75,12.11):
  for R in (220e3,444.4e3):
   rows.append([v,C,R,v*math.exp(-5/(R*C*1e-6)),.5*C*1e-6*v*v,R*C*1e-6*math.log(v/60)])
save('residual','V0 cap_uF R_ohm V5s energy_J t60_s',rows)
rows=[]
for cs,dly,v in itertools.product([.093,.107],[10,75,250,500],[21,26.4]):
 r=.091*(.99 if cs>.1 else 1.01)
 rows.append([cs,r,dly,v,cs/r,cs/r+v/198e-6*dly*1e-9])
save('cs','CS_V R_ohm delay_ns_assumed Vin static_A ramp_A',rows)
rows=[]
for current,esr,theta,Ta in itertools.product([.1242,.19,.22,.285],[.2,1,3,8],[30,60],[40,85,105]):
 power=current**2*esr;temp=Ta+power*theta
 rows.append([current,esr,theta,Ta,power,temp,10000*2**((105-temp)/10) if temp<=105 and current<=.22 else 'outside_screen'])
save('life','C32_rms_A ESR_HF_assumed theta_assumed Ta_C loss_W Tcore_proxy_C idealized_10K_rule_h',rows)
rows=[]
for Pwr in (5,12.72,20):
 for cap in (3.76,8):
  for v in (193.15957,197.93,200):
   for t in (30,100,200):
    inputcap=5.76e-6
    energy=.5*242e-6*1.5**2+.5*inputcap*26.4**2+Pwr*t*1e-6
    rows.append([Pwr,v,t,cap,math.sqrt(v*v+2*energy/(cap*1e-6)),(2e6*energy/(200**2-v*v)) if v<200 else 'infinite'])
save('cut_bound','P_W Vstart delay_us Cmin_uF Vpeak ideal_min_required_uF',rows)
print('mechanical, thermal and stored-energy scenarios generated')
