from run import *
import numpy as np,csv,math,gzip,shutil
S=A/'protection';S.mkdir(exist_ok=True)
summary=[]
def sim(label,net,tran,nodes):
 p=S/(label+'.cir')
 p.write_text('* PMR016 simulation only '+label+'\n'+net+'\n.tran '+tran+' uic\n.control\nset wr_singlescale\nset wr_vecnames\nrun\nwrdata '+label+'.dat '+' '.join('v('+i+')' for i in nodes.split())+'\nquit\n.endc\n.end\n')
 run(S/'logs',label,['ngspice','-b',p.name],S)
 f=p.with_suffix('.dat');d=np.loadtxt(f,skiprows=1).T
 assert np.all(np.diff(d[0])>0) and np.isfinite(d).all()
 with gzip.open(str(f)+'.gz','wb')as z:z.write(f.read_bytes())
 f.unlink();return d
for rev,ra,rb in [('015',47000,22000),('016',10000,10000)]:
 for leak in [10,20,40]:
  lab=f'drop_{rev}_{leak}u'
  t,a,b=sim(lab,f'''* ARMED, OV2_EN, intact sources released together at 20us. Hypothetical 1nF load
V3 a0 0 3.3
V5 b0 0 5
Vctl ctl 0 PWL(0 1 20u 1 20.01u 0)
Sa a0 armed ctl 0 iso
Sb b0 b1 ctl 0 iso
.model iso sw(ron=25 roff=1e12 vt=.5 vh=.05)
R68 b1 ov2 4747
R11 armed 0 {ra*1.01}
R67 ov2 0 {rb*1.01}
Ia 0 armed {leak}u
Ib 0 ov2 {leak}u
Ca armed 0 1n
Cb ov2 0 1n''','0.1u 500u 0 0.05u','armed ov2')
  assert t[-1]>=.000499
  for name,x,r in [('U3',a,ra),('U24',b,rb)]:
   idx=np.where((t>20e-6)&(x<=.4))[0];summary.append([lab,name,leak,round(x[np.searchsorted(t,19e-6)],5),round(x[-1],5),round((t[idx[0]]-20e-6)*1e6,4) if len(idx) else 'NEVER',round(4e5/r/1.01,3)])
def table(p,head,rr):
 with (S/p).open('w')as f:w=csv.writer(f);w.writerow(head.split());w.writerows(rr)
table('pull.csv','case device total_injection_uA driven_V final_V to0.4_us sink_at0.4_uA',summary)
# Single surviving trip chain. Network in relative gate-source coordinates for B.
cases=[]
for lab,side,power,R,tau,cap,v0,mode in [
 ('A3_15us60W','A',60,0,15,0,173.8,'new'),('B3_180_200Vrestart','B',60,180,2,40,200,'new'),
 ('A_old_slow','A',39.6,0,100,0,173.8,'old'),('A3_slow','A',39.6,0,100,0,173.8,'new'),('A3_60W','A',60,0,30,0,173.8,'new'),
 ('B2_old_40','B',39.6,680,2,40,173.8,'old'),('B3_680','B',39.6,680,2,40,173.8,'new'),('B3_180','B',39.6,180,2,40,173.8,'new'),('B3_180_60W','B',60,180,2,40,173.8,'new'),('B3_hot','B',60,180,2,40,192,'new'),('B3_cold','B',60,180,2,40,0,'new'),('B3_stuck','B',60,180,2,40,173.8,'stuck'),('B3_80n','B',60,180,2,80,173.8,'new'),('B3_reinject','B',60,180,2,40,173.8,'feed')]:
 a=side=='A';old=mode=='old'
 h=(499000 if old else 500000) if a else (249000 if old else 250000)
 tol=.0015 if a or old else .0005
 h*=1+tol;l=(20000 if a else 10000)*(1-tol); ref=2.533 if a else 2.53975
 vinit=0 if mode=='new' and v0 in (192,0,200) else (v0-3*h*50e-9)/(1+3*h/l)
 tail=145.04196 if a else 103.22436
 gate='' if a else f'''Rg sg 0 {R}
Cg sg 0 {cap}n ic=10
Bhold 0 sg I=(v(waitout)<0.5)?{10/R}:0'''
 cond='v(waitout)>0.5' if a else 'v(sg)<0.4'
 if mode=='stuck':cond='0>1'
 net=f'''Cbus bus 0 3.008u ic={v0}
Rleak bus 0 1e12
Bin 0 bus I=(v(cut)<0.5)?{power}/max(v(bus),26.4):{1 if mode=='feed' else 0}/max(v(bus),26.4)
R1 bus h1 {h}
R2 h1 h2 {h}
R3 h2 sense {h}
Rlo sense 0 {l}
Isense sense 0 50n
Cs sense 0 100p ic={vinit}
Braw raw 0 V=(v(sense)>{ref})?1:0
Bl 0 latch I=(v(raw)>0.5 && v(latch)<1)?0.05:0
Cl latch 0 1n ic=0
Rl latch 0 1e12
Bdrv drv 0 V=(v(latch)>0.5)?1:0
Tchain drv 0 waitout 0 Z0=50 TD={tau}u
Rw waitout 0 50
{gate}
Bcut cut 0 V=({cond})?1:0
Tend cut 0 done 0 Z0=50 TD=10u
Re done 0 50
Btail 0 bus I=(v(cut)>0.5 && v(done)<0.5)?{tail}/max(v(bus),1):0'''
 t,v,s,raw,cut,end,*other=sim(lab,net,'0.1u 2m 0 0.05u','bus sense raw cut done'+(''if a else ' sg'))
 assert t[-1]>=.001999
 ix=np.where(cut>.5)[0];ir=np.where(raw>.5)[0];assert len(ir)>0
 delta=(t[ix[0]]-t[ir[0]])*1e6 if len(ix) else None
 pk=v.max(); vp=v[ir[0]]
 est=math.sqrt(vp**2+2*(power*delta*1e-6+tail*1e-5)/3.008e-6) if delta and mode!='feed' else None
 if est:assert abs(est-pk)<.03
 cases.append([lab,power,R,cap,v0,round(vp,4),round(delta,4) if delta else 'NO CUT',round(pk,4),round(est,4) if est else '-',round(.5*3.008e-3*pk**2,4),int(pk>198),int(pk>200)])
table('peaks.csv','case W Rg_ohm nF startV detectV delay_us peakV checkV stored_mJ gt198 gt200',cases)
dis=[]
for tag,res,leak in [('dual',222200,0),('open_branch',444400,0),('recharge',444400,150e-6)]:
 t,v=sim(tag,f'C1 bus 0 6.878u ic=200\nR1 bus 0 {res}\nI1 0 bus {leak}','1m 12 0 1m','bus')
 dis.append([tag,res,leak,v[-1],*[t[v<vl][0] if any(v<vl) else 'NEVER'for vl in [60,19]]])
table('residual.csv','case R I V12s t60s t19s',dis)
