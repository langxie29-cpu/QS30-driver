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
import re, math, csv, gzip, json, hashlib
D.mkdir(parents=True, exist_ok=True)
T2 = D/'T2'; T2.mkdir(exist_ok=True)
src = (B/'tools/c2_r2.py').read_text()
assert 'def model(' in src and 'READY = 1.242 * 133.6' in src
# --- fixed-point patches on original text (no rewrite of simulator) ---
s = src
s = s.replace('READY = 1.242 * 133.6', 'READY = 1.242 * 133.6\nBUS_OK = READY\nARM_MS = 10.0')
old_tubes = """        delay = 0.0005 if c.early_enable else 0.060
        # Keep the output blank until raw READY has persisted. Apply the
        # requested tube load after the delay or as an explicit early corner.
        tubes = load if ((above_since >= delay and not latch) or
                         (c.name == "cold_full" and v >= 150 and not latch)) else 0.0"""
assert old_tubes in s
new_tubes = """        # T2: hardware READY = actual per-cycle bus v >= U13 BUS_OK threshold.
        hw_ready = (v >= BUS_OK) and not latch
        if hw_ready:
            ready_run += period
        else:
            ready_run = 0.0
        if c.early_enable:
            early_req = True
        else:
            early_req = False
        if hw_ready and ready_run >= ARM_MS*1e-3 and not armed:
            armed = True
        # early request must be withdrawn before a new request can load
        if armed and not early_req:
            early_req_cleared = True
        if armed and early_req_cleared and not early_req and not load_latched:
            load_enabled = True
        if not hw_ready and armed:
            load_enabled = False
            load_latched = True
            if trip_reason is None:
                trip_reason = "ready_lost_load_off"
        tubes = load if (load_enabled and not latch and not load_latched) else 0.0"""
s = s.replace(old_tubes, new_tubes)
# U21 deadline must be suppressed by real READY, not fixed delay
old_dl = """            elif startup_deadline is not None and not seen_bus and t >= startup_deadline:
                trip_reason = "startup_deadline\""""
assert old_dl in s
new_dl = """            elif startup_deadline is not None and not hw_ready and not seen_bus and t >= startup_deadline:
                trip_reason = "startup_deadline\""""
s = s.replace(old_dl, new_dl)
# init new state vars
s = s.replace("    bias_delay = 0.0\n", "    bias_delay = 0.0\n    ready_run = 0.0\n    armed = False\n    early_req_cleared = False\n    load_enabled = False\n    load_latched = False\n")
# record t_ready/t_load in rows
s = s.replace("        if n % 20 == 0:\n            rows.append((t, rail, u, v, peak, comp, i, duty, int(latch), int(ef_latch), hiccup, tubes))",
              "        if tubes > 0 and t_load is None:\n            t_load = t\n        if n % 20 == 0:\n            rows.append((t, rail, u, v, peak, comp, i, duty, int(latch), int(ef_latch), hiccup, tubes))")
s = s.replace("    trip_time = ready_at = first_reg = last_outside = None", "    trip_time = ready_at = first_reg = last_outside = None\n    t_load = None")
s = s.replace('        "final_v": rows[-1][3],', '        "final_v": rows[-1][3],\n        "t_load_ms": None if t_load is None else 1000*t_load,')
(T2/'c2_t2.py').write_text(s)
assert 'BUS_OK' in (T2/'c2_t2.py').read_text() and 'ready_lost_load_off' in (T2/'c2_t2.py').read_text()
import sys
sys.path.insert(0, str(T2))
import c2_t2 as sw
from dataclasses import replace
# original U21 deadline (unchanged, not shortened)
deadline = -326700*.95e-6*math.log(1-1.223/3.3)
sw.BLEED += 1/(3*499000+3160)
sw.OVP = 178.6261
cold = replace(sw.Design(vin=21, l=176e-6, cap=(4.7*1.2+.11)*1e-6, freq=85e3, limit=.093, rs=.09191),
               r_mos=.375, efuse_r=.32, efuse_slew=1/(2*8000*22e-9), c_in=4.7e-6)
newd = replace(cold, c_in=1.1e-6)
res = []
def simulate_case(tag, d, case, thr=None):
    if thr is not None:
        sw.BUS_OK = thr
    r, rows = sw.model(d, case, startup_deadline=deadline)
    with gzip.open(T2/f'{tag}.csv.gz', 'wt') as g:
        o = csv.writer(g); o.writerow('t rail u v peak comp i duty latch eflatch hiccup tubes'.split()); o.writerows(rows)
    res.append((tag, r))
    print(tag, 't_ready', None if r['ready_ms'] is None else round(r['ready_ms'],2),
          't_load', None if r['t_load_ms'] is None else round(r['t_load_ms'],2),
          'Vpeak', round(r['peak_v'],2), 'Vfinal', round(r['final_v'],2),
          'trip', r['trip_reason'], 'hic', r['hiccup_events'])
    return r
# 1) old counterexample: original 4.7u cold_full 150V early load 29.7mA
simulate_case('old_4u7_cold_full', cold, sw.Case('cold_full', load=.0297, early_enable=True, seconds=.26))
# 2) new c_in=1.1u, thresholds 158.5/162.2/166.0, stable / early stuck / forced READY loss
for thr in (158.5, 162.2, 166.0):
    sw.BUS_OK = thr
    simulate_case(f'new_{thr}_stable', newd, sw.Case('stable', load=.0297, seconds=.26))
    simulate_case(f'new_{thr}_early_stuck', newd, sw.Case('early_stuck', load=.0297, early_enable=True, seconds=.26))
    simulate_case(f'new_{thr}_ready_loss', newd, sw.Case('ready_loss', load=.0297, fault='one_bleeder_open', fault_at=.18, seconds=.26))
# summary decision package
ok = [t for t, r in res if t.startswith('new_') and r['trip_reason'] is None and r['final_v'] > 150]
print('SUMMARY: old counterexample reproduced hiccup/timeout =',
      any(t == 'old_4u7_cold_full' and (r['hiccup_events'] > 0 or r['trip_reason'] == 'startup_deadline') for t, r in res))
print('SUMMARY: new-model clean starts =', len(ok), 'of', sum(1 for t, _ in res if t.startswith('new_')))
print('NOTE: C logic-equivalent model, not real firmware co-compilation; no 150V bypass; deadline unchanged.')
(T2/'summary.json').write_text(json.dumps({'deadline_s': deadline, 'results': {t: r for t, r in res}}, indent=1, default=str))
assert (T2/'summary.json').exists() and len(res) == 10
