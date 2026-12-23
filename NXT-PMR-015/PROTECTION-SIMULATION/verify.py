from pathlib import Path as P
import csv,math,gzip
m=P('.')
o=m
def rd(p):return list(csv.DictReader(p.open(encoding="utf-8-sig")))
def write(p,h,t):
 with p.open("w",newline="",encoding="utf-8-sig") as file:
  c=csv.writer(file);c.writerow(h.split());c.writerows(t)
def wave_reader(p):
 return p.open() if p.exists() else gzip.open(str(p)+'.gz','rt')
def sim():
 tab=[];lim=[]
 for l in rd(m/'cases.csv')+rd(m/'B2.csv'):
  k=l['branch'];name=l['name'];vin,p,cd,da,db,cg=[float(l[j]) for j in 'vin p cdown delay_a delay_b cgate_b'.split()]
  rh,rl,ref,offs=(1497e3,20e3,.002,.008) if k=='A' else (747e3,10e3,.0015,.016)
  def trip(sign,od):
   h=rh*(1+sign*.0015);lo=rl*(1-sign*.0015)
   return (2.5*(1+sign*ref)+sign*offs+od)*(1+h/lo)+sign*50e-9*h
  vlow,vhigh,det=trip(-1,0),trip(1,0),trip(1,.02)
  cb=3.008e-6;tail=cd*vin**2/2+.5*242e-6*1.5**2+.3e-3
  tau=100e-12*1.0015/(1/rh+1/rl)
  # Max slope bound at 173.8V, allowing initial offset from leakage and a settled monotone rising input.
  vt=det+tau*p/(cb*173.8)
  td=(da if k=='A' else db+cg*(680*math.log(25) if name.startswith('B2') else 1000*math.log(10)))+10e-9
  def margin(v):return (.5*cb*(v*v-vt*vt)-tail)/p*1e6
  peak=math.sqrt(vt**2+2*(p*td+tail)/cb)
  rows=[list(map(float,x.split())) for x in wave_reader(m/l['dat'])]
  assert all(b[0]>a[0] for a,b in zip(rows,rows[1:])) and rows[-1][0]>=.001
  def edge(j):
   ts=[b[0] for a,b in zip(rows,rows[1:]) if a[j]<.5<=b[j]]
   assert len(ts)==1 and rows[-1][j]>.5 and rows[0][j]<.5
   return ts[0]
  raw,cut,done=map(edge,[5,7,9]);pk=max(x[1] for x in rows)
  assert abs(cut-raw-td)<80e-9 and abs(done-cut-1e-5)<50e-9
  inj=p*cut+tail;got=.5*cb*(pk**2-173.8**2)
  assert abs(got-inj)<.00006 and abs(peak-pk)<.12,(name,got,inj,peak,pk)
  row=[name,k,vin,p,cd*1e6,cg*1e9 if k=='B' else '-',vlow,vhigh,det,tau*1e6,vt,td*1e6,tail*1e6,margin(198),margin(200),peak,pk,raw*1e6,cut*1e6,(done-cut)*1e6,(inj-got)*1e6,'OVER' if pk>200 else 'WITHIN','UNKNOWN']
  tab.append([round(x,7) if type(x)==float else x for x in row])
  print(tab[-1])

 write(o/'recheck.csv','case survivor Vin_V P_W Cdown_uF Cgate_nF staticLow_V staticHigh_V OD20_V tau_us senseBound_V postSense_us tail_uJ maxDelay198_us maxDelay200_us analytic_V spice_V raw_us cut_us tail_us inputMinusStored_uJ internal200_deviceModelOnly qualification',tab)
sim()
