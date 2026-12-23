"""逆算给定低臂下，上臂标称阻值的可行区间。所有误差盒均为设计输入。"""
import csv
rows=[]
for ch,r0,l,ref,e in [('A',1497000,20000,.002,.008),('B2',747000,10000,.0015,.016)]:
 for tol in [.0015,.0005]:
  for lo,hi in [(185,195),(188.1,191.9)]:
   def solve(v,s):
    a=2.5*(1+s*ref)+s*e
    return (v-a)/((1+s*tol)*(a/(l*(1-s*tol))+s*50e-9))
   left,right=solve(lo,-1),solve(hi,1)
   rows.append([ch,tol,lo,hi,l,left,right,left<=right,left<=r0<=right])
with open('window.csv','w',newline='') as f:
 w=csv.writer(f)
 w.writerow('channel assumedArmTolerance lowV highV lowerOhm topMinOhm topMaxOhm nonempty presentNominal'.split())
 w.writerows(rows)
import math
with open('precision-option.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('option topEachOhm bottomOhm armTol assumedW minV maxV senseV t_us analyticPeakV headroom200_uJ'.split())
 for ch,h,l,tol,ref,e,c,delay in [('A3',1500000,20000,.0015,.002,.008,2.52,30.01),('B3',750000,10000,.0005,.0015,.016,1.32,28.276027)]:
  def v(s,od=0):return (2.5*(1+s*ref)+s*e+od)*(1+h*(1+s*tol)/(l*(1-s*tol)))+s*50e-9*h*(1+s*tol)
  assert 188.1<=v(-1)<v(1)<=191.9
  for p in [39.6,60]:
   vd=v(1,.02)+100e-12*(1+tol)/(1/h+1/l)*p/(3.008e-6*173.8)
   vpk=math.sqrt(vd**2+2*(p*delay+.5*c*26.4**2+.5*242*1.5**2+300)/3.008)
   w.writerow([ch,h/3,l,tol,p,v(-1),v(1),vd,delay,vpk,1.504*(200**2-vpk**2)])
