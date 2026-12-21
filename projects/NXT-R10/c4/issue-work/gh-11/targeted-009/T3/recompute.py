# REPLAY
from pathlib import Path as P
import csv, re, math
T3=P(__file__).parent
verified=list(csv.DictReader(open(T3/'verified.csv',encoding='utf-8')))
bxc=(T3/'raw/bxc.txt').read_text(encoding='utf-8',errors='replace')
def find_freq_coeff(text,freq_khz):
    pats=[rf'{freq_khz}\s*k?Hz[^\n]*?([0-9.]+)\s*[x×]',rf'([0-9.]+)\s*[x×][^\n]*?{freq_khz}\s*k?Hz',rf'{freq_khz}\s*k?Hz[^\n]*?([0-9.]+)']
    for p in pats:
        m=re.search(p,text,re.I)
        if m:
            try: return float(m.group(1))
            except: pass
    return None
coeff={f:find_freq_coeff(bxc,f) for f in (85,100,115)}
rth=60.0
for r in verified:
    f=float(r['freq_kHz']); i=float(r['unfiltered_rms_A'])
    c=coeff.get(int(f))
    eff=220.0*c if c else None
    print(r['corner'],f,i,'margin220=',round(i/0.220,3),'coeff=',c,'eff=',eff)
    for esr in (0.2,1.0,2.0,4.0,8.0):
        p=i*i*esr; dt=p*rth
        print('  esr',esr,'P',round(p,4),'dT',round(dt,2))
# END_REPLAY
