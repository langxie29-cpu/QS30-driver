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
import xml.etree.ElementTree as ET
import pcbnew

boards = ('CTRL', 'PANEL', 'DRV', 'PWR')
D_bom = D / 'bom'
D_bom.mkdir(parents=True, exist_ok=True)

def read_bom(path):
    rows = {}
    if not path.exists():
        return rows
    with path.open(newline='', encoding='utf-8') as f:
        rdr = csv.DictReader(f)
        for row in rdr:
            low = { (k or '').strip().lower(): (v or '').strip() for k, v in row.items() }
            ref = low.get('ref', '')
            if not ref:
                continue
            rows[ref] = {
                'ref': ref,
                'mpn': low.get('mpn', ''),
                'value': low.get('value', ''),
                'footprint': low.get('footprint', ''),
                'qty': low.get('system_qty', low.get('quantity', '')),
            }
    return rows

def read_netlist(board):
    comps = {}
    p = D / 'regression' / f'{board}.xml'
    if not p.exists():
        return comps
    root = ET.parse(p).getroot()
    for c in root.findall('.//components/comp'):
        ref = c.attrib.get('ref', '')
        if not ref:
            continue
        val = c.findtext('value', '') or ''
        mpn = c.findtext("./fields/field[@name='MPN']", '') or ''
        fp = c.findtext('footprint', '') or ''
        comps[ref] = {'ref': ref, 'value': val, 'mpn': mpn, 'footprint': fp}
    return comps

def read_pcb(board):
    comps = {}
    p = D / 'cad' / board / f'NXT-{board}.kicad_pcb'
    if not p.exists():
        return comps
    bd = pcbnew.LoadBoard(str(p))
    for fp in bd.GetFootprints():
        ref = fp.GetReference()
        if not ref:
            continue
        try:
            libitem = fp.GetFPID().GetLibItemName()
        except Exception:
            libitem = ''
        comps[ref] = {
            'ref': ref,
            'value': fp.GetValue(),
            'footprint': str(libitem),
        }
    return comps

def norm_fp(s):
    s = (s or '').strip()
    if ':' in s:
        s = s.split(':', 1)[1]
    return s

C_bom = {b+'-'+k:v for b in boards for k,v in read_bom(C/'cad'/b/'BOM.csv').items()}
D_bom_rows = {b+'-'+k:v for b in boards for k,v in read_bom(D/'cad'/b/'BOM.csv').items()}
print(f'BOM rows: C={len(C_bom)} D={len(D_bom_rows)}')
assert len(D_bom_rows) > 400, f'D BOM rows too few: {len(D_bom_rows)}'

mapping_rows = []
board_stats = {}
unmatched_samples = []

for b in boards:
    net = read_netlist(b)
    pcb = read_pcb(b)
    bom = read_bom(D/'cad'/b/'BOM.csv')
    refs = sorted(set(net) | set(pcb) | set(bom))
    stats = {'net': len(net), 'pcb': len(pcb), 'bom': len(bom),
             'matched': 0, 'unmatched': 0, 'panel_uninstalled': 0}
    for ref in refs:
        n = net.get(ref)
        p = pcb.get(ref)
        m = bom.get(ref)
        if b == 'PANEL' and n is None and p is None:
            stats['panel_uninstalled'] += 1
            mapping_rows.append({
                'board': b, 'ref': ref, 'status': 'PANEL_UNINSTALLED',
                'net_value': '', 'net_mpn': '', 'net_footprint': '',
                'pcb_value': '', 'pcb_footprint': '',
                'bom_value': (m or {}).get('value', ''),
                'bom_mpn': (m or {}).get('mpn', ''),
                'bom_footprint': (m or {}).get('footprint', ''),
                'note': 'PANEL not installed / not mapped; not assumed mechanical exempt',
            })
            continue
        if n is None or p is None or m is None:
            stats['unmatched'] += 1
            missing = []
            if n is None: missing.append('netlist')
            if p is None: missing.append('pcb')
            if m is None: missing.append('bom')
            mapping_rows.append({
                'board': b, 'ref': ref, 'status': 'UNMATCHED',
                'net_value': (n or {}).get('value', ''),
                'net_mpn': (n or {}).get('mpn', ''),
                'net_footprint': (n or {}).get('footprint', ''),
                'pcb_value': (p or {}).get('value', ''),
                'pcb_footprint': (p or {}).get('footprint', ''),
                'bom_value': (m or {}).get('value', ''),
                'bom_mpn': (m or {}).get('mpn', ''),
                'bom_footprint': (m or {}).get('footprint', ''),
                'note': 'missing:' + ','.join(missing),
            })
            if len(unmatched_samples) < 12:
                unmatched_samples.append((b, ref, ','.join(missing)))
            continue
        fp_ok = norm_fp(n.get('footprint', '')) == norm_fp(p.get('footprint', ''))
        val_ok = (n.get('value', '') or '') == (p.get('value', '') or '')
        bom_fp_ok = norm_fp(m.get('footprint', '')) == norm_fp(p.get('footprint', ''))
        status = 'MATCH' if (fp_ok and val_ok and bom_fp_ok) else 'MISMATCH'
        if status == 'MATCH':
            stats['matched'] += 1
        else:
            stats['unmatched'] += 1
            if len(unmatched_samples) < 12:
                unmatched_samples.append((b, ref, f'fp_ok={fp_ok},val_ok={val_ok},bom_fp_ok={bom_fp_ok}'))
        mapping_rows.append({
            'board': b, 'ref': ref, 'status': status,
            'net_value': n.get('value', ''), 'net_mpn': n.get('mpn', ''),
            'net_footprint': n.get('footprint', ''),
            'pcb_value': p.get('value', ''), 'pcb_footprint': p.get('footprint', ''),
            'bom_value': m.get('value', ''), 'bom_mpn': m.get('mpn', ''),
            'bom_footprint': m.get('footprint', ''),
            'note': f'fp_ok={fp_ok};val_ok={val_ok};bom_fp_ok={bom_fp_ok}',
        })
    board_stats[b] = stats

map_fields = ['board', 'ref', 'status', 'net_value', 'net_mpn', 'net_footprint',
              'pcb_value', 'pcb_footprint', 'bom_value', 'bom_mpn', 'bom_footprint', 'note']
with (D_bom / 'mapping.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=map_fields)
    w.writeheader()
    for r in mapping_rows:
        w.writerow(r)

# C -> D delta: same board/ref, compare value and mpn only; price unknown; symbol diff by system_qty
delta_rows = []
for ref in sorted(set(C_bom) & set(D_bom_rows)):
    c = C_bom[ref]
    d = D_bom_rows[ref]
    if c.get('value', '') == d.get('value', '') and c.get('mpn', '') == d.get('mpn', ''):
        continue
    qty_raw = d.get('qty', '') or c.get('qty', '')
    try:
        qty = int(float(qty_raw)) if qty_raw else 0
    except Exception:
        qty = 0
    delta_rows.append({
        'ref': ref,
        'c_value': c.get('value', ''), 'd_value': d.get('value', ''),
        'c_mpn': c.get('mpn', ''), 'd_mpn': d.get('mpn', ''),
        'system_qty': qty,
        'price': 'UNKNOWN',
        'symbol_diff': f'qty={qty} (price unknown)',
    })

delta_fields = ['ref', 'c_value', 'd_value', 'c_mpn', 'd_mpn', 'system_qty', 'price', 'symbol_diff']
with (D_bom / 'delta.csv').open('w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=delta_fields)
    w.writeheader()
    for r in delta_rows:
        w.writerow(r)

assert len(delta_rows) == 7, f'delta rows expected 7, got {len(delta_rows)}'

for b in boards:
    s = board_stats[b]
    print(f'{b}: net={s["net"]} pcb={s["pcb"]} bom={s["bom"]} matched={s["matched"]} unmatched={s["unmatched"]} panel_uninstalled={s["panel_uninstalled"]}')
print('unmatched samples:', unmatched_samples[:12])
print('delta 7 rows:')
for r in delta_rows:
    print(r)

# copy script itself
try:
    src = P(__file__)
    dst = D / 'bom' / 'step35_script.py'
    if src.exists() and src.resolve() != dst.resolve():
        shutil.copyfile(src, dst)
        assert dst.exists() and dst.stat().st_size > 0
        print('script copied to', dst)
except Exception as e:
    print('script copy skipped:', e)

print('decision: problem=step35 regex/schema mismatch; evidence=netlist/pcb/bom three-way check; plan=mapping.csv+delta.csv written; risk=price unknown, PANEL uninstalled listed separately; recommend=review unmatched samples before EVT power-up HOLD release')
