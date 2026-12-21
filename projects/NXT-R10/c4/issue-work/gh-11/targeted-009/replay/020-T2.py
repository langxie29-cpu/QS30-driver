from pathlib import Path as P
import subprocess as sp, json, csv, re, sys, shutil, math
W=P('/work')
R=W/'repo'
H=R/'projects/NXT-R10/c4/issue-work/gh-11'
A=H/'engineering-closure-006'
B=H/'local-redesign-closure-007'
C=H/'electrical-safety-008'
D=H/'targeted-009'
def git(*args,**kw):return sp.run(['git',*args],cwd=R,capture_output=True,text=True,**kw)
def cli(*args,**kw):return sp.run(['kicad-cli',*args],capture_output=True,text=True,**kw)
def spice(*args,**kw):return sp.run(['ngspice',*args],capture_output=True,text=True,**kw)
def py(*args,**kw):return sp.run(['python3',*args],capture_output=True,text=True,**kw)
def pdf(*args,**kw):return sp.run(['pdftotext',*args],capture_output=True,text=True,**kw)
def gcc(*args,**kw):return sp.run(['gcc',*args],capture_output=True,text=True,**kw)
def gpp(*args,**kw):return sp.run(['g++',*args],capture_output=True,text=True,**kw)
from pathlib import Path as P
import subprocess as sp, json, csv, re, sys, shutil, math
W=P('/work')
R=W/'repo'
H=R/'projects/NXT-R10/c4/issue-work/gh-11'
A=H/'engineering-closure-006'
B=H/'local-redesign-closure-007'
C=H/'electrical-safety-008'
D=H/'targeted-009'
def git(*args,**kw):return sp.run(['git',*args],cwd=R,capture_output=True,text=True,**kw)
def cli(*args,**kw):return sp.run(['kicad-cli',*args],capture_output=True,text=True,**kw)
def spice(*args,**kw):return sp.run(['ngspice',*args],capture_output=True,text=True,**kw)
def py(*args,**kw):return sp.run(['python3',*args],capture_output=True,text=True,**kw)
def pdf(*args,**kw):return sp.run(['pdftotext',*args],capture_output=True,text=True,**kw)
def gcc(*args,**kw):return sp.run(['gcc',*args],capture_output=True,text=True,**kw)
def gpp(*args,**kw):return sp.run(['g++',*args],capture_output=True,text=True,**kw)

import gzip, hashlib
from dataclasses import replace

T2 = D/'T2'
VER = T2/'verified'
VER.mkdir(parents=True, exist_ok=True)
src_path = T2/'c2_t2.py'
assert src_path.exists(), 'missing c2_t2.py'
s = src_path.read_text()

# (1) ready_loss must actually drop the load at t>=0.180
old1 = 'hw_ready = (v >= BUS_OK) and not latch'
new1 = 'hw_ready = (v >= BUS_OK) and not latch and not (c.name=="ready_loss" and t>=0.180)'
assert old1 in s, 'patch1 anchor missing'
s = s.replace(old1, new1)

# (2) load enable must be one control tick after 10ms and require a new request edge
old2 = 'if armed and early_req_cleared and not early_req and not load_latched:'
new2 = 'if armed and early_req_cleared and not early_req and not load_latched and ready_run >= 0.011:'
assert old2 in s, 'patch2 anchor missing'
s = s.replace(old2, new2)

# (3) seen_bus threshold must follow the real READY threshold
assert "seen_bus |= above_since" in s and "if v >= READY and not latch" in s

out_path = T2/'c2_verified.py'
out_path.write_text(s)
assert out_path.exists() and 'ready_run >= 0.011' in out_path.read_text()
assert 'c.name=="ready_loss" and t>=0.180' in out_path.read_text()

# --- old model: unmodified B/tools/c2_r2.py ---
sys.path.insert(0, str(B/'tools'))
import c2_r2 as old
assert hasattr(old, 'model') and hasattr(old, 'Design') and hasattr(old, 'Case')
old.BLEED += 1/(3*499000+3160)
old.OVP = 178.6261
deadline = -326700*.95e-6*math.log(1-1.223/3.3)
old_cold = replace(old.Design(vin=21, l=176e-6, cap=(4.7*1.2+.11)*1e-6, freq=85e3, limit=.093, rs=.09191),
                   r_mos=.375, efuse_r=.32, efuse_slew=1/(2*8000*22e-9), c_in=4.8e-6)
old_case = old.Case('cold_full', load=.0297, seconds=.26)
old_res, old_rows = old.model(old_cold, old_case, startup_deadline=deadline)
with gzip.open(VER/'old_4u7_cold_full.csv.gz', 'wt') as g:
    o = csv.writer(g); o.writerow('t rail u v peak comp i duty latch eflatch hiccup tubes'.split()); o.writerows(old_rows)
print('OLD cold_full: trip', old_res['trip_reason'], 'hiccup', old_res['hiccup_events'],
      'Vpeak', round(old_res['peak_v'],2), 'Vfinal', round(old_res['final_v'],2))
assert old_res['trip_reason'] == 'startup_deadline', 'old case must hit startup_deadline'
assert old_res['hiccup_events'] > 0, 'old case must hiccup'

# --- new model ---
sys.path.insert(0, str(T2))
import c2_verified as sw
sw.BLEED += 1/(3*499000+3160)
sw.OVP = 178.6261
cold = replace(sw.Design(vin=21, l=176e-6, cap=(4.7*1.2+.11)*1e-6, freq=85e3, limit=.093, rs=.09191),
               r_mos=.375, efuse_r=.32, efuse_slew=1/(2*8000*22e-9), c_in=4.8e-6)
newd = replace(cold, c_in=1.1e-6)

results = {}
def simulate_case(tag, d, case, thr):
    sw.READY = thr
    sw.BUS_OK = thr
    r, rows = sw.model(d, case, startup_deadline=deadline)
    with gzip.open(VER/f'{tag}.csv.gz', 'wt') as g:
        o = csv.writer(g); o.writerow('t rail u v peak comp i duty latch eflatch hiccup tubes'.split()); o.writerows(rows)
    results[tag] = r
    print(tag, 't_ready', None if r['ready_ms'] is None else round(r['ready_ms'],2),
          't_load', None if r['t_load_ms'] is None else round(r['t_load_ms'],2),
          'Vpeak', round(r['peak_v'],2), 'Vfinal', round(r['final_v'],2),
          'trip', r['trip_reason'], 'hic', r['hiccup_events'])
    return r, rows

for thr in (158.5, 162.2, 166.0):
    r, rows = simulate_case(f'new_{thr}_stable', newd, sw.Case('stable', load=.0297, seconds=.26), thr)
    assert r['t_load_ms'] is not None, f'stable {thr}: t_load must be real'
    assert r['hiccup_events'] == 0, f'stable {thr}: hiccup must be zero'
    assert r['trip_reason'] is None, f'stable {thr}: must not trip'
    r, rows = simulate_case(f'new_{thr}_early_stuck', newd, sw.Case('early_stuck', load=.0297, early_enable=True, seconds=.26), thr)
    assert r['t_load_ms'] is None, f'early_stuck {thr}: must have no load'
    r, rows = simulate_case(f'new_{thr}_ready_loss', newd, sw.Case('ready_loss', load=.0297, fault='one_bleeder_open', fault_at=.18, seconds=.26), thr)
    assert r['trip_reason'] == 'ready_lost_load_off', f'ready_loss {thr}: must report ready_lost_load_off'
    assert abs(rows[-1][-1]) < 1e-9, f'ready_loss {thr}: final current must be zero'

summary = {'deadline_s': deadline, 'old': old_res, 'new': results}
(VER/'summary.json').write_text(json.dumps(summary, indent=1, default=str))
assert (VER/'summary.json').exists()
assert len(results) == 9
print('SUMMARY: old startup_deadline+hiccup confirmed; 9 new cases replayed; stable t_load real/0 hiccup/no trip; early_stuck no load; ready_loss ready_lost_load_off + final 0 A.')
print('NOTE: C logic-equivalent model, not real firmware co-compilation; no 150V bypass; deadline unchanged; 019 summary deprecated.')
