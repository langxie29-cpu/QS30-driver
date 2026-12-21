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

# ---- 1. reject previous T1 ----
rej = W/'rejected7'
rej.mkdir(parents=True, exist_ok=True)
t1 = D/'T1'
if t1.exists():
    dst = rej/'T1'
    if dst.exists():
        # move into timestamped subdir to avoid deleting
        i = 1
        while (rej/f'T1_{i}').exists():
            i += 1
        dst = rej/f'T1_{i}'
    shutil.move(str(t1), str(dst))
    print(f'REJECT: moved {t1} -> {dst}')
else:
    print('REJECT: no previous T1 found')

# ---- 2. rebuild T1 ----
T1 = D/'T1'
for sub in ['models','scripts','results','evidence/R2/spice','evidence/kemet']:
    (T1/sub).mkdir(parents=True, exist_ok=True)

# ---- 3. input capacitance per channel ----
# Channel primary: U10+U3 single-break -> C45+C13+C22
# Channel backup_OD: U22+U24 single-break -> C13+C22
# old: 4.7+4.7+0.1 and 4.7+0.1 ; new: 1+1+0.1 and 1+0.1 ; all *1.2
C_old_primary = (4.7 + 4.7 + 0.1) * 1.2   # uF
C_old_backup  = (4.7 + 0.1) * 1.2         # uF
C_new_primary = (1.0 + 1.0 + 0.1) * 1.2   # uF
C_new_backup  = (1.0 + 0.1) * 1.2         # uF
print(f'Cin old primary={C_old_primary:.4f}uF backup={C_old_backup:.4f}uF')
print(f'Cin new primary={C_new_primary:.4f}uF backup={C_new_backup:.4f}uF')

Cbus_tail = 242e-6   # F, tail energy cap
Vtail = 1.5
Vbus_tail = 26.4

def Etotal_tail(Cin_uF):
    Cin = Cin_uF * 1e-6
    return 0.5 * Cbus_tail * Vtail**2 + 0.5 * Cin * Vbus_tail**2

def Ptail(Cin_uF):
    return Etotal_tail(Cin_uF) / 10e-6

for name, cin in [('old_primary', C_old_primary), ('old_backup', C_old_backup),
                  ('new_primary', C_new_primary), ('new_backup', C_new_backup)]:
    e = Etotal_tail(cin)
    p = Ptail(cin)
    print(f'{name}: Cin={cin:.4f}uF Etotal_tail={e:.6e}J Ptail={p:.6f}W')
    assert p > 0, f'negative tail power for {name}'

# ---- 4. model template ----
MODEL_TMPL = """* RC007 R2 model only. 20 W injected fault, delayed ideal threshold/latch
Cbus bus 0 3.76u ic=173.8
Rleak bus 0 1e12
Bcmp a 0 V=(v(bus)>{vth})?1:0
Tdelay a 0 b 0 Z0=50 TD={tdelay}u
Rmatch b 0 50
Blatch 0 hold I=(v(b)>0.5 && v(hold)<1)?0.01:0
Chold hold 0 1n ic=0
Rhold hold 0 1e12
Bfault 0 bus I=(v(hold)<0.5)?20/max(v(bus),1):0
Btrig t 0 V=(v(hold)>0.5)?1:0
Tpacket t 0 done 0 Z0=50 TD=10u
Rpacket done 0 50
Btail 0 bus I=(v(hold)>0.5 && v(done)<0.5)?{ptail}/max(v(bus),1):0
.tran .2u 1.5m 0 .2u uic
.control
run
wrdata {wrdata} v(bus) v(a) v(b) v(hold)
quit
.endc
.end
"""

# original thresholds from prior models
VTH_PRIMARY = 195.6715379917879
VTH_BACKUP  = 197.9401865677869
# original backup tail power (old energy) for exact reproduction
P_ORIG_BACKUP = 227.94947999999997

# ---- 5. run function ----
def run_model(name, vth, tdelay, ptail, wrdata_rel):
    cir = T1/'models'/f'{name}.cir'
    txt = MODEL_TMPL.format(vth=vth, tdelay=tdelay, ptail=ptail, wrdata=wrdata_rel)
    cir.write_text(txt)
    # cwd must be T1 so evidence/R2/spice resolves
    r = spice('-b', str(cir), cwd=str(T1))
    if r.returncode != 0:
        print(f'SPICE FAIL {name}: {r.stderr[:300]}')
    dat = T1/wrdata_rel
    assert dat.exists(), f'missing wrdata {dat}'
    return dat, r

# ---- 6. R2 original backup reproduction ----
print('--- R2 original backup_OD_30_cut reproduction ---')
dat_orig, _ = run_model('backup_OD_30_cut_orig', VTH_BACKUP, 30, P_ORIG_BACKUP,
                        'evidence/R2/spice/backup_OD_30_cut_orig.dat')

def parse_wrdata(path):
    """wrdata columns: time v(bus) time v(a) time v(b) time v(hold) -> pairs"""
    rows = []
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) < 8:
            continue
        try:
            t = float(parts[0])
            vbus = float(parts[1])
            rows.append((t, vbus))
        except ValueError:
            continue
    return rows

rows_orig = parse_wrdata(dat_orig)
vpk_orig = max(v for _, v in rows_orig)
print(f'repro_peak_V={vpk_orig:.6f} target=201.834596 err={abs(vpk_orig-201.834596):.6f} ok={abs(vpk_orig-201.834596)<=0.01}')
assert abs(vpk_orig - 201.834596) <= 0.01, 'R2 reproduction failed'

# ---- 7. run all channel/energy/timing combos ----
# channels: primary (vth primary), backup_OD (vth backup)
# energies: old, new
# delays: 30us, 100us
combos = []
for ch, vth in [('primary', VTH_PRIMARY), ('backup_OD', VTH_BACKUP)]:
    for en, cin in [('old', C_old_primary if ch=='primary' else C_old_backup),
                    ('new', C_new_primary if ch=='primary' else C_new_backup)]:
        p = Ptail(cin)
        for td in [30, 100]:
            name = f'{ch}_{en}_{td}_cut'
            wr = f'evidence/R2/spice/{name}.dat'
            dat, _ = run_model(name, vth, td, p, wr)
            rows = parse_wrdata(dat)
            vpk = max(v for _, v in rows)
            combos.append(dict(channel=ch, energy=en, tdelay=td, cin_uF=cin,
                               ptail_W=p, vth=vth, vpk=vpk, dat=str(dat)))
            print(f'{name}: Vpk={vpk:.6f} Ptail={p:.6f}')

# ---- 8. independent analytic Vpk(t) and 200V time / energy margin ----
# Energy budget: Ebudget = 0.5*Cbus*(Vtrip^2 - V0^2) ... use model Cbus=3.76u, V0=173.8
Cbus = 3.76e-6
V0 = 173.8
V200 = 200.0

def analytic_vpk(vth, tdelay_us, ptail, tmax_us=1500.0):
    """Simple energy balance: fault injects 20W until latch, then tail ptail for 10us.
    Approximate Vpk from energy: 0.5*C*(Vpk^2-V0^2) = E_in - E_budget_to_trip.
    E_budget_to_trip = 0.5*C*(vth^2 - V0^2).
    E_in = 20W * t_trip + ptail * 10us (tail after latch).
    t_trip approx from 20W ramp: 0.5*C*(vth^2-V0^2)/20.
    """
    E_trip = 0.5 * Cbus * (vth**2 - V0**2)
    t_trip = E_trip / 20.0
    E_tail = ptail * 10e-6
    E_total = E_trip + E_tail
    Vpk2 = V0**2 + 2*E_total/Cbus
    Vpk = math.sqrt(max(Vpk2, 0))
    # time to reach 200V: energy needed
    E200 = 0.5 * Cbus * (V200**2 - V0**2)
    if E_total >= E200:
        # time when cumulative energy reaches E200
        # during fault: 20W; after latch: tail
        if E200 <= E_trip:
            t200 = E200 / 20.0
        else:
            t200 = t_trip + (E200 - E_trip) / ptail
    else:
        t200 = float('inf')
    margin = E_total - E200
    return Vpk, t200, margin, E_trip, E_total

# ---- 9. write CSVs ----
csv_vpk = T1/'results'/'T1_vpk_vs_time.csv'
with csv_vpk.open('w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['channel','energy','tdelay_us','cin_uF','ptail_W','vth_V',
                'ngspice_Vpk_V','analytic_Vpk_V','diff_V'])
    for c in combos:
        avpk, _, _, _, _ = analytic_vpk(c['vth'], c['tdelay'], c['ptail_W'])
        w.writerow([c['channel'], c['energy'], c['tdelay'], f"{c['cin_uF']:.4f}",
                    f"{c['ptail_W']:.6f}", f"{c['vth']:.6f}",
                    f"{c['vpk']:.6f}", f"{avpk:.6f}", f"{c['vpk']-avpk:.6f}"])

csv_200 = T1/'results'/'T1_200V_time_energy.csv'
with csv_200.open('w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['channel','energy','tdelay_us','cin_uF','ptail_W','vth_V',
                'E_trip_J','E_total_J','E_200V_J','t_200V_us','margin_J','Vpk_V'])
    for c in combos:
        avpk, t200, margin, Etrip, Etotal = analytic_vpk(c['vth'], c['tdelay'], c['ptail_W'])
        E200 = 0.5 * Cbus * (V200**2 - V0**2)
        w.writerow([c['channel'], c['energy'], c['tdelay'], f"{c['cin_uF']:.4f}",
                    f"{c['ptail_W']:.6f}", f"{c['vth']:.6f}",
                    f"{Etrip:.6e}", f"{Etotal:.6e}", f"{E200:.6e}",
                    f"{t200*1e6:.3f}" if math.isfinite(t200) else 'inf',
                    f"{margin:.6e}", f"{c['vpk']:.6f}"])

# ---- 10. summary json ----
summary = dict(
    rejected_previous=str(rej/'T1'),
    cin_uF=dict(old_primary=C_old_primary, old_backup=C_old_backup,
                new_primary=C_new_primary, new_backup=C_new_backup),
    ptail_W=dict(old_primary=Ptail(C_old_primary), old_backup=Ptail(C_old_backup),
                 new_primary=Ptail(C_new_primary), new_backup=Ptail(C_new_backup)),
    r2_repro=dict(vpk=vpk_orig, target=201.834596, ok=abs(vpk_orig-201.834596)<=0.01),
    combos=combos,
    note='ideal threshold/latch only; real link delay validation required; no output-cap ripple calc'
)
(T1/'results'/'T1_summary.json').write_text(json.dumps(summary, indent=2))

# ---- 11. KEMET datasheet evidence ----
kpdf = W/'transport/kemet_c1206c105k5ractu'
kout = T1/'evidence/kemet'
if kpdf.exists():
    shutil.copy2(str(kpdf), str(kout/'kemet_c1206c105k5ractu.pdf'))
    r = pdf('-layout', str(kpdf), '-')
    txt = r.stdout
    (kout/'kemet_firstpage.txt').write_text(txt)
    lines = [l for l in txt.splitlines() if l.strip()][:40]
    mpn = re.findall(r'C1206C105K5RACTU', txt)
    print('KEMET MPN found:', bool(mpn))
    print('KEMET first lines:')
    for l in lines[:12]:
        print('  ', l[:120])
    (kout/'kemet_key_evidence.txt').write_text(
        'MPN: C1206C105K5RACTU\n' + '\n'.join(lines[:20]))
else:
    print('KEMET pdf missing at', kpdf)

# ---- 12. assertions ----
assert csv_vpk.exists() and csv_200.exists()
assert (T1/'results'/'T1_summary.json').exists()
for c in combos:
    assert c['ptail_W'] > 0, 'negative tail power'
    assert c['vpk'] > 0
print('DONE: T1 rebuilt at', T1)
print('files:', csv_vpk, csv_200, T1/'results'/'T1_summary.json')
