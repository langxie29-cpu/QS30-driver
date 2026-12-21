import csv
import json
import pathlib
import re
import subprocess
import sys

REPO = pathlib.Path('/work/repo')
B = REPO / 'projects/NXT-R10/c4/issue-work/gh-11/local-redesign-closure-007'
D = B.parent / 'electrical-safety-008'
CAD = D / 'cad'
EV = D / 'evidence'
FIN = EV / 'final'
TOOLS = D / 'tools'
FIN.mkdir(parents=True, exist_ok=True)
TOOLS.mkdir(parents=True, exist_ok=True)

BOARDS = ['CTRL', 'PANEL', 'DRV', 'PWR']
log_lines = []

def log(s):
    log_lines.append(str(s))
    print(s)

def run_git(args):
    r = subprocess.run(['git', *args], cwd=REPO, capture_output=True, text=True)
    return r

# ---------- 0. 工具版本 ----------
versions = {}
for name, cmd in (('kicad-cli', ['kicad-cli', '--version']),
                  ('ngspice', ['ngspice', '--version']),
                  ('python3', ['python3', '--version'])):
    try:
        r = subprocess.run(['kicad-cli','version'], capture_output=True,text=True,timeout=60) if name=='kicad-cli' else subprocess.run(['ngspice','--version'],capture_output=True,text=True,timeout=60) if name=='ngspice' else subprocess.run(['python3','--version'],capture_output=True,text=True,timeout=60)
        versions[name] = (r.stdout + r.stderr).strip().splitlines()[0] if (r.stdout + r.stderr).strip() else 'unknown'
    except Exception as e:
        versions[name] = f'ERR {e}'
try:
    import pcbnew
    versions['pcbnew'] = getattr(pcbnew, 'GetBuildVersion', lambda: 'unknown')()
except Exception as e:
    versions['pcbnew'] = f'ERR {e}'
try:
    import numpy
    versions['numpy'] = numpy.__version__
except Exception as e:
    versions['numpy'] = f'ERR {e}'
try:
    import shapely
    versions['shapely'] = shapely.__version__
except Exception as e:
    versions['shapely'] = f'ERR {e}'
(FIN / 'tool_versions.json').write_text(json.dumps(versions, indent=2), encoding='utf-8')
log('TOOL VERSIONS: ' + json.dumps(versions))

# ---------- 1. 四板 KiCad CLI 回归 ----------
reg = {}
for b in BOARDS:
    sch = CAD / b / f'NXT-{b}.kicad_sch'
    pcb = CAD / b / f'NXT-{b}.kicad_pcb'
    pro = CAD / b / f'NXT-{b}.kicad_pro'
    dru = CAD / b / f'NXT-{b}.kicad_dru'
    erc_out = FIN / f'{b}-erc.json'
    drc_out = FIN / f'{b}-drc.json'
    xml_out = FIN / f'{b}.xml'
    entry = {'board': b, 'files_exist': {'sch': sch.exists(), 'pcb': pcb.exists(), 'pro': pro.exists()}}
    # ERC
    r = subprocess.run(['kicad-cli', 'sch', 'erc', '--severity-all', '--format', 'json',
                        '-o', str(erc_out), str(sch)], capture_output=True, text=True, timeout=300)
    entry['erc_rc'] = r.returncode
    (FIN / f'{b}-erc.log').write_text(r.stdout + '\n' + r.stderr, encoding='utf-8')
    erc_n = None
    if erc_out.exists():
        try:
            j = json.loads(erc_out.read_text(encoding='utf-8'))
            erc_n = sum(len(s.get('violations', [])) for s in j.get('sheets', []))
        except Exception as e:
            entry['erc_parse_err'] = str(e)
    entry['erc_violations'] = erc_n
    # DRC
    r = subprocess.run(['kicad-cli', 'pcb', 'drc', '--all-track-errors', '--severity-all',
                        '--schematic-parity', '--format', 'json',
                        '-o', str(drc_out), str(pcb)], capture_output=True, text=True, timeout=600)
    entry['drc_rc'] = r.returncode
    (FIN / f'{b}-drc.log').write_text(r.stdout + '\n' + r.stderr, encoding='utf-8')
    drc_v = drc_u = drc_p = None
    if drc_out.exists():
        try:
            j = json.loads(drc_out.read_text(encoding='utf-8'))
            drc_v = len(j.get('violations', []))
            drc_u = len(j.get('unconnected_items', []))
            drc_p = len(j.get('schematic_parity', []))
        except Exception as e:
            entry['drc_parse_err'] = str(e)
    entry['drc_violations'] = drc_v
    entry['drc_unconnected'] = drc_u
    entry['drc_parity'] = drc_p
    # netlist
    r = subprocess.run(['kicad-cli', 'sch', 'export', 'netlist', '--format', 'kicadxml',
                        '-o', str(xml_out), str(sch)], capture_output=True, text=True, timeout=300)
    entry['netlist_rc'] = r.returncode
    entry['netlist_exists'] = xml_out.exists()
    # exclusions in pro
    excl = None
    if pro.exists():
        try:
            pj = json.loads(pro.read_text(encoding='utf-8'))
            excl = len(pj.get('board', {}).get('design_settings', {}).get('drc_exclusions', []))
        except Exception as e:
            entry['pro_parse_err'] = str(e)
    entry['drc_exclusions'] = excl
    # baseline compare
    base_pro = B / 'cad' / b / f'NXT-{b}.kicad_pro'
    base_dru = B / 'cad' / b / f'NXT-{b}.kicad_dru'
    entry['pro_same_as_baseline'] = (pro.exists() and base_pro.exists() and pro.read_bytes() == base_pro.read_bytes())
    if base_dru.exists():
        entry['dru_same_as_baseline'] = (dru.exists() and dru.read_bytes() == base_dru.read_bytes())
    else:
        entry['dru_same_as_baseline'] = 'no_baseline_dru'
    reg[b] = entry
    log(f'{b}: erc={erc_n} drc_v={drc_v} unconn={drc_u} parity={drc_p} excl={excl} pro_same={entry["pro_same_as_baseline"]} dru_same={entry["dru_same_as_baseline"]}')

(FIN / 'regression.json').write_text(json.dumps(reg, indent=2), encoding='utf-8')

# ---------- 2. 板框/孔/接口不变对照 ----------
def pcb_geometry(path):
    import pcbnew
    board = pcbnew.LoadBoard(str(path))
    edges = []
    for d in board.GetDrawings():
        if d.GetLayerName() == 'Edge.Cuts':
            try:
                edges.append((d.GetClass(), round(d.GetStart().x / 1e6, 4), round(d.GetStart().y / 1e6, 4),
                              round(d.GetEnd().x / 1e6, 4), round(d.GetEnd().y / 1e6, 4)))
            except Exception:
                pass
    holes = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH or pad.GetDrillSize().x > 0:
                holes.append((fp.GetReference(), round(pad.GetPosition().x / 1e6, 4), round(pad.GetPosition().y / 1e6, 4),
                              round(pad.GetDrillSize().x / 1e6, 4)))
    return sorted(edges), sorted(holes)

geom = {}
for b in BOARDS:
    cur = CAD / b / f'NXT-{b}.kicad_pcb'
    base = B / 'cad' / b / f'NXT-{b}.kicad_pcb'
    if not (cur.exists() and base.exists()):
        geom[b] = {'status': 'missing_file'}
        continue
    try:
        ce, ch = pcb_geometry(cur)
        be, bh = pcb_geometry(base)
        geom[b] = {'edges_same': ce == be, 'holes_same': ch == bh,
                   'edge_count': len(ce), 'hole_count': len(ch)}
    except Exception as e:
        geom[b] = {'status': f'ERR {e}'}
    log(f'GEOM {b}: {geom[b]}')
(FIN / 'geometry_compare.json').write_text(json.dumps(geom, indent=2), encoding='utf-8')

# ---------- 3. BOM 三方与属性 ----------
def read_bom(path):
    text = path.read_text(encoding='utf-8-sig')
    delim = ';' if text.count(';') > text.count(',') else ','
    rows = list(csv.DictReader(text.splitlines(), delimiter=delim))
    return rows, delim

def norm_key(row):
    for k in row:
        if k.strip().lower() in ('ref', 'reference', 'designator', 'refdes'):
            return k
    return None

def norm_val(row):
    for k in row:
        if k.strip().lower() in ('value', 'val'):
            return k
    return None

def norm_mpn(row):
    for k in row:
        if k.strip().lower() in ('mpn', 'part', 'part_number', 'manufacturer_part_number', 'partnumber'):
            return k
    return None

bom_report = {}
for b in BOARDS:
    cur_bom = None
    for cand in (CAD / b / 'BOM.csv', CAD / b / f'NXT-{b}-BOM.csv'):
        if cand.exists():
            cur_bom = cand
            break
    if cur_bom is None:
        hits = list((CAD / b).glob('*BOM*.csv')) + list((CAD / b).glob('*.csv'))
        cur_bom = hits[0] if hits else None
    base_bom = None
    for cand in (B / 'cad' / b / 'BOM.csv', B / 'cad' / b / f'NXT-{b}-BOM.csv'):
        if cand.exists():
            base_bom = cand
            break
    if base_bom is None:
        hits = list((B / 'cad' / b).glob('*BOM*.csv')) + list((B / 'cad' / b).glob('*.csv'))
        base_bom = hits[0] if hits else None
    if cur_bom is None or base_bom is None:
        bom_report[b] = {'status': 'missing_bom', 'cur': str(cur_bom), 'base': str(base_bom)}
        continue
    crows, cdel = read_bom(cur_bom)
    brows, bdel = read_bom(base_bom)
    ck, cv, cm = norm_key(crows[0]) if crows else None, norm_val(crows[0]) if crows else None, norm_mpn(crows[0]) if crows else None
    bk, bv, bm = norm_key(brows[0]) if brows else None, norm_val(brows[0]) if brows else None, norm_mpn(brows[0]) if brows else None
    cmap = {r[ck]: r for r in crows if ck and r.get(ck)}
    bmap = {r[bk]: r for r in brows if bk and r.get(bk)}
    diffs = []
    for ref in sorted(set(cmap) | set(bmap)):
        cr = cmap.get(ref)
        br = bmap.get(ref)
        if cr is None:
            diffs.append({'ref': ref, 'change': 'removed'})
            continue
        if br is None:
            diffs.append({'ref': ref, 'change': 'added'})
            continue
        cval = cr.get(cv) if cv else None
        bval = br.get(bv) if bv else None
        cmp_ = cr.get(cm) if cm else None
        bmp_ = br.get(bm) if bm else None
        if cval != bval or cmp_ != bmp_:
            diffs.append({'ref': ref, 'old_value': bval, 'new_value': cval,
                          'old_mpn': bmp_, 'new_mpn': cmp_})
    bom_report[b] = {'cur': str(cur_bom), 'base': str(base_bom), 'delim': cdel,
                     'rows_cur': len(crows), 'rows_base': len(brows),
                     'key_col': ck, 'value_col': cv, 'mpn_col': cm,
                     'diff_count': len(diffs), 'diffs': diffs}
    log(f'BOM {b}: rows {len(brows)}->{len(crows)} delim={cdel} key={ck} val={cv} mpn={cm} diffs={len(diffs)} {diffs[:5]}')
(FIN / 'bom_diff.json').write_text(json.dumps(bom_report, indent=2), encoding='utf-8')

# R36 属性检查
r36_issues = []
for b in BOARDS:
    for f in (CAD / b).glob('*.kicad_sch'):
        t = f.read_text(encoding='utf-8')
        for m in re.finditer(r'\(property\s+"Reference"\s+"R36"', t):
            seg = t[m.start():m.start() + 2000]
            if '10k' in seg and '10.1k' not in seg:
                r36_issues.append(f'{f}: R36 still 10k')
    for f in (CAD / b).glob('*.kicad_pcb'):
        t = f.read_text(encoding='utf-8')
        for m in re.finditer(r'\(property\s+"Reference"\s+"R36"', t):
            seg = t[m.start():m.start() + 2000]
            if '10k' in seg and '10.1k' not in seg:
                r36_issues.append(f'{f}: R36 still 10k')
log(f'R36 residual issues: {r36_issues}')
(FIN / 'r36_check.json').write_text(json.dumps({'issues': r36_issues}, indent=2), encoding='utf-8')

# ---------- 4. T1 ngspice 独立复验 ----------
spice_dir = EV / 'T1' / 'spice'
spice_dir.mkdir(parents=True, exist_ok=True)
orig_cir = B / 'evidence' / 'R2' / 'spice' / 'primary_30_cut.cir'
spice_check = {'orig_cir_exists': orig_cir.exists()}
if orig_cir.exists():
    base_text = orig_cir.read_text(encoding='utf-8')
    spice_check['orig_cir_head'] = base_text[:400]
    # 找阈值
    m = re.search(r'v\(bus\)>([0-9.]+)', base_text)
    vtrip_orig = float(m.group(1)) if m else None
    spice_check['vtrip_orig'] = vtrip_orig
    # 两次同条件：原阈值 + 新阈值 10.1k 缩放
    VOLD = 195.6715379917879
    RUP = 3 * 499e3
    VNEW = VOLD * (1.0 + RUP / 10.1e3) / (1.0 + RUP / 10.0e3)
    spice_check['vtrip_new'] = VNEW
    results = []
    for label, vt in (('orig', VOLD), ('new', VNEW)):
        cir_text = base_text
        if vtrip_orig is not None:
            cir_text = cir_text.replace(m.group(1), f'{vt:.10f}')
        dat = spice_dir / f'rc008_primary_30_cut_{label}.dat'
        cir_text = re.sub(r'wrdata\s+\S+', f'wrdata {dat}', cir_text)
        cir = spice_dir / f'rc008_primary_30_cut_{label}.cir'
        cir.write_text(cir_text, encoding='utf-8')
        r = subprocess.run(['ngspice', '-b', str(cir)], capture_output=True, text=True, timeout=300)
        vmax = None
        if dat.exists():
            vals = []
            for line in dat.read_text().splitlines():
                parts = line.split()
                if len(parts) >= 2:
                    try:
                        vals.append(float(parts[1]))
                    except ValueError:
                        pass
            if vals:
                vmax = max(vals)
        results.append({'case': label, 'vtrip': round(vt, 6), 'rc': r.returncode,
                        'vmax': round(vmax, 6) if vmax else None})
        log(f'SPICE {label}: vtrip={vt:.6f} rc={r.returncode} vmax={vmax}')
    spice_check['results'] = results
    # 与 step22 对比
    step22_csv = EV / 'T1' / 'spice.csv'
    if step22_csv.exists():
        spice_check['step22_csv'] = step22_csv.read_text(encoding='utf-8')
(FIN / 't1_spice_check.json').write_text(json.dumps(spice_check, indent=2), encoding='utf-8')

# ---------- 5. T2 47行/52网核实 ----------
t2_check = {}
min_src = B / 'evidence' / 'R2' / 'minimum.csv'
if min_src.exists():
    rows = list(csv.DictReader(min_src.open(encoding='utf-8')))
    sel = [r for r in rows if float(r['sensitivity_mm']) < 2.0]
    nets = sorted(set(r['net'] for r in rows))
    t2_check = {'minimum_rows': len(rows), 'under2_rows': len(sel), 'unique_nets': len(nets)}
    disp = EV / 'T2' / 'under2_disposition.csv'
    if disp.exists():
        drows = list(csv.DictReader(disp.open(encoding='utf-8')))
        t2_check['disposition_rows'] = len(drows)
    log(f'T2: {t2_check}')
(FIN / 't2_check.json').write_text(json.dumps(t2_check, indent=2), encoding='utf-8')

# ---------- 6. 保存脚本 ----------
self_src = pathlib.Path(__file__).read_text(encoding='utf-8') if '__file__' in globals() else ''
if self_src:
    (TOOLS / 'step24_regression.py').write_text(self_src, encoding='utf-8')

# ---------- 7. 汇总 ----------
summary = {
    'versions': versions,
    'regression': reg,
    'geometry': geom,
    'bom': {b: {k: v for k, v in bom_report[b].items() if k != 'diffs'} for b in bom_report},
    'r36_issues': r36_issues,
    't1_spice': spice_check.get('results'),
    't2': t2_check,
}
(FIN / 'summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')

# ---------- 8. git 检查点 ----------
rel_d = str(D.relative_to(REPO))
r = run_git(['add', rel_d])
log(f'git add rc={r.returncode} {r.stderr.strip()[:200]}')
r = run_git(['status', '--short'])
log('git status: ' + r.stdout.strip()[:500])
r = run_git(['commit', '-m', 'RC008 step24: four-board KiCad CLI regression, BOM diff fix, T1 spice recheck, T2 verify'])
log(f'git commit rc={r.returncode} {r.stdout.strip()[:300]} {r.stderr.strip()[:200]}')
r = run_git(['log', '--oneline', '-3'])
log('git log: ' + r.stdout.strip())

# ---------- 9. 决策包 ----------
print('=== RC008 step24 决策包 ===')
print(f'D={D}')
print(f'versions={versions}')
for b in BOARDS:
    e = reg[b]
    print(f'{b}: erc={e.get("erc_violations")} drc_v={e.get("drc_violations")} unconn={e.get("drc_unconnected")} parity={e.get("drc_parity")} excl={e.get("drc_exclusions")} pro_same={e.get("pro_same_as_baseline")} dru_same={e.get("dru_same_as_baseline")}')
print(f'geometry={geom}')
print(f'bom_diff_counts={ {b: bom_report[b].get("diff_count") for b in bom_report} }')
print(f'r36_issues={r36_issues}')
print(f't1_spice={spice_check.get("results")}')
print(f't2={t2_check}')
print(f'evidence={FIN}')
print('下一步: step25 验收与签入, 写 FINAL.md')
