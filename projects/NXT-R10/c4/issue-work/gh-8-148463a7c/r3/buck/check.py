"""Replay native measurements with raw log and sampled transient checks, no TI library required."""
from pathlib import Path
import json,re,math,gzip,hashlib,csv
here=Path(__file__).resolve().parent
base=here.parents[1]/'r2/buck'
summary={}
for n in ['reference','css75','fast','slow','lowline','highline','combined','initial','overload']:
 if n in ('reference','css75'):
  log=(base/(n+'-run.log')).read_text()
  wave=list(csv.reader(open(base/(n+'-wave.csv'))))[1:]
 else:
  assert json.load(open(here/(n+'.json')))['exit']==0
  log=gzip.decompress((here/(n+'.log.gz')).read_bytes()).decode().replace('\r','\n')
  wave=[x.split() for x in gzip.decompress((here/(n+'.dat.gz')).read_bytes()).decode().splitlines()[1:]]
  code=(here/(n+'.cir')).read_text()
  assert '.tran 0.5u 8m 0 0.25u' in code and 'v_min MIN v(out) from=3.8m to=8m' in code
 assert 'ngspice-44.2 done' in log
 vals={}
 for label in ['v_min','v_max','v_final','startup_peak','i_max','load_peak']:
  x=set(re.findall('^'+label+r'\s*=\s*([-\d+.e]+)',log,re.M));assert len(x)==1
  vals[label]=float(x.pop())
 rows=[list(map(float,row)) for row in wave]
 assert len(rows)==16001 and all(len(row)==5 and abs(row[0]-i*5e-7)<1e-12 and all(map(math.isfinite,row)) for i,row in enumerate(rows))
 lo=min(row[1] for row in rows[7600:]);hi=max(row[1] for row in rows[7600:])
 assert lo>=vals['v_min']-.001 and hi<=vals['v_max']+.001
 def pp(i,j):
  y=[r[1] for r in rows[i:j+1]];return round(1000*(max(y)-min(y)),3)
 vals.update(sampled_min=lo,sampled_max=hi,loaded_5_5p5ms_mVpp=pp(10000,11000),tail_7p8_8ms_mVpp=pp(15600,16000),start_ss_V=rows[0][2],margin_mV=round(1000*(vals['v_min']-4.75),3),ignored_IC='non-existent node' in log,window=4.75<=vals['v_min']<=vals['v_max']<=5.25)
 summary[n]=vals
 print(n,vals['v_min'],vals['v_max'],vals['i_max'],vals['tail_7p8_8ms_mVpp'],vals['window'])
(here/'matrix.json').write_text(json.dumps(summary,indent=2)+'\n')
