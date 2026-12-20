"""RC007-R2. All parametric ranges are scenarios unless explicitly backed by data."""
import csv,json,math,itertools,subprocess,gzip
from pathlib import Path
import numpy as np
D=Path('evidence/R2')
def write(n,h,rows):
 with (D/(n+'.csv')).open('w') as f:
  w=csv.writer(f);w.writerow(h.split());w.writerows(rows)
b={r['ref']:r['value'] for r in csv.DictReader(open('cad/PWR/BOM.csv'))}
def R(k):
 s=b['R'+str(k)]
 return float(s[:-1])*1000 if s.endswith('k') else float(s)
B=json.load(open('now.json'))['PWR']['fp']
def pin(r,i):return next(p['net'] for p in B[r]['pads'] if p['num']==str(i))
assert pin('Q2',2)=='/BOOST_SW' and pin('Q2',3)==pin('R26',1)=='/SHUNT_HI'
assert pin('U22',4)==pin('R59',1)=='/OV2_S' and pin('U22',6)==pin('U27',2)=='/OV2_N'
assert pin('U27',4)==pin('U23',6) and pin('U24',7)==pin('R68',2)
assert pin('U24',15)==pin('L2',1) and pin('U24',1)==pin('U3',15)
assert pin('U12',12)==pin('Q1',3)==pin('Q5',3)
assert R(24)==15
assert b["C32"]=='4.7u/400V' and b['C33']=='100n/630V'
windows=[]
for name,top,bot,lo,mid,hi,ib in [('FB',29,32,.99,1,1.01,0),('U10',33,36,1.223-.01242-.017,1.242,1.260+.01242+.017,10e-12),('U22',56,59,.396,.4,.404,15e-9)]:
 rt=sum(R(i) for i in range(top,bot));rb=R(bot)
 for tol in [.001,.0035,.006]:
  low=lo*(1+rt*(1-tol)/rb/(1+tol))-ib*rt*(1-tol)
  high=hi*(1+rt*(1+tol)/rb/(1-tol))+ib*rt*(1+tol)
  windows.append([name,tol,rt,rb,low,mid*(1+rt/rb),high,ib])
write('thresholds','channel R_fraction_per_arm top_ohm bottom_ohm min_V nom_V max_V assumed_abs_I_A',windows)
print('windows',windows[1],windows[4],windows[7])
C=3.76e-6;E=.5*242e-6*1.5**2;Ein=.5*5.76e-6*26.4**2
v1=windows[4][6];v2=windows[7][6];vod=v2+.010*(1+1497000*1.0035/3160/.9965)
# Energy balance. Worst lossless return, no load. Two separately defined shutdown paths.
rows=[]
for (case,v),(mode,energy),power in itertools.product([('U10',v1),('U22',v2),('U22_plus10mV',vod)],[('UVLO_stop',E),('U24_cut_only',E+Ein),('U3_cut_only',E+Ein+.5*5.64e-6*26.4**2)],[5,12.72,20,40]):
 us=(.5*C*(200**2-v*v)-energy)*1e6/power
 for delay in [0,10,18,30,50,80,100,200,500]:
  peak=math.sqrt(v*v+2*(energy+power*delay*1e-6)/C)
  rows.append([case,mode,v,power,energy*1e3,us,delay,peak,peak<=200])
write('tail','trigger stop Vstart P_W E_after_mJ time_available_us assumed_delay_us peak_V within_screen_only',rows)
print('20W',[(r[0],r[1],round(r[5],2),round(r[7],3)) for r in rows if r[3]==20 and r[6]==50])
# Time-domain circuit: comparator via transport delay line, latched trip state,
# ideal constant-power fault and finite triangular-equivalent tail energy packet.
wave=D/'spice';wave.mkdir(exist_ok=True)
sp=[]
for typ,trip in [('primary',v1),('backup',v2),('backup_OD',vod)]:
 for delay,energy,mode in [(30,E,'stop'),(100,E,'stop'),(30,E+Ein,'cut')]:
  tag=typ+'_'+str(delay)+'_'+mode
  prefix=wave/tag;net=prefix.with_suffix('.cir');dat=prefix.with_suffix('.dat')
  net.write_text(f"""* RC007 R2 model only. 20 W injected fault, delayed ideal threshold/latch
Cbus bus 0 3.76u ic=173.8
Rleak bus 0 1e12
Bcmp a 0 V=(v(bus)>{trip})?1:0
Tdelay a 0 b 0 Z0=50 TD={delay}u
Rmatch b 0 50
Blatch 0 hold I=(v(b)>0.5 && v(hold)<1)?0.01:0
Chold hold 0 1n ic=0
Rhold hold 0 1e12
Bfault 0 bus I=(v(hold)<0.5)?20/max(v(bus),1):0
Btrig t 0 V=(v(hold)>0.5)?1:0
Tpacket t 0 done 0 Z0=50 TD=10u
Rpacket done 0 50
Btail 0 bus I=(v(hold)>0.5 && v(done)<0.5)?{energy/1e-5}/max(v(bus),1):0
.tran .2u 1.5m 0 .2u uic
.control
run
wrdata {dat} v(bus) v(a) v(b) v(hold)
quit
.endc
.end
""")
  with prefix.with_suffix('.log').open('w') as f:subprocess.run(['ngspice','-b',str(net)],stdout=f,stderr=f,check=True)
  datav=np.loadtxt(dat);peak=max(datav[:,1]);expected=math.sqrt(trip*trip+2*(energy+20*delay*1e-6)/C)
  assert abs(peak-expected)<.1,(tag,peak,expected)
  sp.append([tag,peak,expected,peak-expected,peak<=200])
  with gzip.GzipFile(filename=str(dat)+'.gz',mode='wb',mtime=0) as f:f.write(dat.read_bytes())
  dat.unlink()
write('spice','stimulus Vmax_ngspice Vmax_formula delta_V screen_only',sp)
print('spice',sp)
# Logical fault injection under an externally imposed HV demand. Not a fault probability.
modes={'normal':[],'R29_open':[],'R32_short':[],'R33_open':['a'],'R34_open':['a'],'R35_open':['a'],'R36_short':['a'],'U10_OUT_open':['a'],'CLR_N_stuck_high':['a'],'U7_frozen':['a'],'U3_weld':['f1'],'Q1_open':['q1'],'R56_open':['b'],'R57_open':['b'],'R58_open':['b'],'R59_short':['b'],'U22_OUTB_open':['b'],'U27_stuck_high':['b'],'U23_frozen':['b'],'U24_weld':['f2'],'Q5_open':['q5'],'U12_UVLO_stuck_high':['uv'],'SAFE5_lost':['b','no5'],'U25_overvoltage':['b','unknown'],'PWR_3V3_bad':['a','unknown'],'OV2_clock_false_edge':['rearm'],'return_open':['a','b','unknown'],'Q2_DS_short':['short'],'Q2_GD_short':['unknown'],'D6_short':['unknown'],'C32_short':['short'],'C33_short':['short'],'D6_open':['unknown'],'U3_U24_common_weld':['f1','f2'],'U12_gate_stuck':['uv'],'common_VIN_surge':['unknown'],'R45_open':['bleed'],'R46_short':['hot'],'R47_open':['bleed'],'R48_short':['hot'],'R59_open':['unknown'],'R36_open':['unknown'],'U22_OUTB_stuck_low':['lockout']}
fault=[]
for key,cond in modes.items():
 a='a' not in cond;b2='b' not in cond
 f1=a and 'f1' not in cond;f2=(b2 or 'no5' in cond) and 'f2' not in cond
 q1=a and 'q1' not in cond and 'uv' not in cond;q5=b2 and 'q5' not in cond and 'uv' not in cond
 flags=set(cond)&{'unknown','short','hot','rearm','bleed','lockout','no5'}
 fault.append([key,'+'.join(cond) or 'HV_demand',int(f1),int(q1),int(f2),int(q5),'dedicated analysis' if flags else 'timing unproven','HOLD'])
write('faults','case disabled_or_special U3_command Q1_command U24_command Q5_command unresolved decision',fault)
# Physical loading. One shared anode chain per tube, 3 DRV assemblies.
drv=[]
for vo,vbe,V in itertools.product([2.4,3,3.3],[.7,1],[173.8,200]):
 ib=(vo-vbe)/(3300*1.01)-vbe/(22000*.99);ic=V/21780
 drv.append([vo,vbe,V,ib*1000,ic*1000,ic/ib,ic**2*10890,V*V/(4*21780),1000*8*(vo-vbe)/3267])
write('drive','VOH_assumed VBE_assumed bus_V IB_mA shared_anode_short_mA forced_beta each_R_W loadline_max_Q_W eight_outputs_mA',drv)
# No C33 credit for the initial 20 W stress or the shutdown energy lower bound.
mos=[];split=[];dc=[]
for f in (85000,100000,115000):
 for I,drive,plateau,rg,gd,Ta in itertools.product([.5,1.19,1.5],[6.85,10,11.3],[5,6],[24,37,42,55],[12,18],[40,60]):
  ton=rg*gd*1e-9/(drive-plateau);toff=rg*gd*1e-9/plateau
  sw=.5*173.8*I*f*(ton+toff);cond=.188*I**2*.86
  mos.append([f,I,drive,plateau,rg,gd,Ta,ton*1e9,toff*1e9,sw,cond,Ta+50*(sw+cond),(150-Ta)/(sw+cond)])
 for power in (5,10,12.72,20):
  io=power/173.8;duty=.14;rms=io*math.sqrt((1-duty)/duty)
  for esr,esl,c33,le in itertools.product([.2,1,3,8],[10,30],[30,70,110],[3,15]):
   # RMS harmonics of rectangular charging current; capacitor DC removed.
   n=np.arange(1,401);omega=2j*math.pi*f*n
   i=math.sqrt(2)*io*np.sinc(n*duty)
   z32=esr+omega*esl*1e-9+1/(omega*4.7e-6);z33=.03+omega*le*1e-9+1/(omega*c33*1e-9)
   ia=np.linalg.norm(i*z33/(z32+z33));ic=np.linalg.norm(i*z32/(z32+z33))
   loss=ia*ia*esr
   split.append([f,power,esr,esl,c33,le,rms,ia,ic,loss,loss*60,10/loss])
 for vin,L,i in itertools.product([21.6,24,26.4],[198,242],[.5,1.19]):
  on=i*L*1e-6/vin;off=i*L*1e-6/(173.8-vin)
  if (on+off)*f>1:continue
  q=.5*i*off*f; rms=math.sqrt(i*i*off*f/3-q*q)
  dc.append([f,vin,L,i,q*173.8,rms])
write('q2','Hz I_A Vdrv Vplat Rtotal Qgd_nC Ta_C rise_ns fall_ns Psw_W Pc_cold_W Tj_scenario_C Rth_to150',mos)
write('split','Hz P_W ESR32 ESL32_nH C33_nF ESL33_nH total_rms_A C32_rms_A C33_rms_A loss32_W rise_at60KperW Rtheta_for10K',split)
write('dcm','Hz Vin L_uH Ipk_A Pout_ideal_W cap_rms_unsplit_A',dc)
print('mos',next(x for x in mos if x[:7]==[100000,1.19,10,5,42,12,40]))
for power in [5,10,12.72,20]:
 a=[x[7] for x in split if x[1]==power];print('C32',power,min(a),max(a))
print('DCM',min(x[-1] for x in dc),max(x[-1] for x in dc),max(x[-2] for x in dc))
write('discharge','C_uF R_ohm Vstart energy_J t60_s t30_s t10_s',[[c,r,v,.5*c*1e-6*v*v,*[c*1e-6*r*math.log(v/x) for x in (60,30,10)]] for c,r,v in itertools.product([3.76,5.75],[220000,444400],[173.8,200])])
