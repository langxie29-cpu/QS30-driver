import os, subprocess, csv, math
import numpy as np
OUT="evidence/bench"
os.makedirs(OUT, exist_ok=True)
Cs=[3.76e-6,4.80e-6,5.75e-6]; Rs=[220000,440000]
rows=[]
for C in Cs:
  for R in Rs:
    tag=f"C{C:.2e}_R{R}".replace("+","").replace(".","p")
    net=f"{OUT}/{tag}.cir"; dat=f"{OUT}/{tag}.dat"; log=f"{OUT}/{tag}.stdout"
    with open(net,"w") as f:
      f.write(f"""* test
Cbus bus 0 {C} ic=0
Rbleed bus 0 {R}
Bcharge 0 bus I = (time < 0.08) ? min(0.05,max(0,(173.8-v(bus))/10)) : 0
Bload bus 0 I = (time >= 0.04 && time < 0.06) ? v(bus)/6041.288 : 0
.tran 100u 5 0 100u uic
.control
run
wrdata {dat} v(bus)
quit
.endc
.end
""")
    with open(log,"w") as lf:
      subprocess.run(["ngspice","-b",net],stdout=lf,stderr=subprocess.STDOUT,check=True)
    d=np.loadtxt(dat); t=d[:,0]; v=d[:,1]
    def at(ms):
      i=np.argmin(np.abs(t-ms/1000.0)); return float(v[i])
    v39,v59,v70=at(39),at(59),at(70)
    vmax=float(v.max()); vmin=float(v.min())
    idx=np.where((t>=0.08)&(v<=60.0))[0]
    t60=float(t[idx[0]]) if len(idx) else float("nan")
    pred=R*C*math.log(173.8/60.0)
    err=abs(t60-0.08-pred) if not math.isnan(t60) else float("nan")
    rows.append([tag,C,R,vmin,vmax,v39,v59,v70,t60,pred,err,err<2e-3])
with open(f"{OUT}/rc_sweep.csv","w",newline="") as f:
  w=csv.writer(f); w.writerow(["tag","C_F","R_ohm","vmin","vmax","v_39ms","v_59ms","v_70ms","t_60V_s","pred_s","err_s","err_lt_2ms"]); w.writerows(rows)
# energy budget scan (all assumptions unproven)
C=3.76e-6; rows2=[]
for V0 in [194.7021,193.8]:
  for t in [0,50e-6,100e-6,500e-6,1e-3,5e-3]:
    for P in [5,10,20]:
      for I in [1.1,1.5]:
        for k in [0,1]:
          E=0.5*242e-6*I**2 + k*0.5*5.76e-6*26.4**2
          V=math.sqrt(V0**2+2*(P*t+E)/C)
          tb=(C*(200.0**2-V0**2)/2-E)/P if P>0 else float("nan")
          rows2.append([V0,t,P,I,k,E,V,tb])
with open(f"{OUT}/energy_budget.csv","w",newline="") as f:
  w=csv.writer(f); w.writerow(["V0_V","t_s","P_W","I_A","k","E_J","V_V","t_to_200V_s"]); w.writerows(rows2)
# capacitor ripple estimate (missing HF ESR/thermal data -> cannot judge)
Cnom=4.7e-6; tol=0.20; tand=0.20; f=120.0
Cmax=Cnom*(1+tol); Cmin=Cnom*(1-tol)
ESR_ub=tand/(2*math.pi*f*Cmin)
CV=1880.0
leak=(0.02*CV+25)*1e-6  # A, assumption: 0.02*CV + 25uA
# 120Hz ESR upper bound MUST NOT be used at 100kHz
ESR_120_ub = tand/(2*math.pi*120.0*Cmin)
# Irms for rectangular diode current, no current sharing accounted:
# Irms = P/173.8 * sqrt(1/0.14 - 1)
ripple_rows=[]
for P in [5,10,20]:
    duty=0.14
    Iavg=P/173.8
    Irms=Iavg*math.sqrt(1.0/duty-1.0)
    ripple_rows.append([P,Iavg,Irms,ESR_120_ub,leak])
with open(f"{OUT}/cap_ripple_estimate.csv","w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["P_W","Iavg_A","Irms_A","ESR_120Hz_ub_ohm_NOT_FOR_100kHz","leak_A"])
    w.writerows(ripple_rows)
# Compare Irms against >=100kHz rated 220mA and 120Hz rated 44mA.
# Cannot judge temperature rise (no thermal data).
cmp_rows=[]
for P,Iavg,Irms,esr,leak in ripple_rows:
    cmp_rows.append([P,Irms,0.220,Irms>=0.220,0.044,Irms>=0.044,"temp_rise_NOT_JUDGEABLE"])
with open(f"{OUT}/cap_irms_compare.csv","w",newline="") as f:
    w=csv.writer(f)
    w.writerow(["P_W","Irms_A","rated_100kHz_A","ge_100kHz_220mA","rated_120Hz_A","ge_120Hz_44mA","thermal_verdict"])
    w.writerows(cmp_rows)
print("done")
