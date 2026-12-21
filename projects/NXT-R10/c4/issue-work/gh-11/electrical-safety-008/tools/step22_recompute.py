import csv, math, pathlib, shutil, subprocess, sys

B = pathlib.Path('/work/repo/projects/NXT-R10/c4/issue-work/gh-11/local-redesign-closure-007')
D = B.parent / 'electrical-safety-008'
CAD = D / 'cad'
EV = D / 'evidence'
T1 = EV / 'T1'
T2 = EV / 'T2'
SUP = D / 'superseded'
for p in (T1, T2, SUP):
    p.mkdir(parents=True, exist_ok=True)

# ---------- 0. 移走错误旧结果 ----------
moved = []
for name in ('T1.md', 'T1.csv'):
    src = D / name
    if src.exists():
        dst = SUP / ('step22_first_' + name)
        shutil.move(str(src), str(dst))
        moved.append(str(dst))
for name in ('spice.csv', 'spice_orig_model.csv'):
    src = T1 / name
    if src.exists():
        dst = SUP / ('step22_first_' + name)
        shutil.move(str(src), str(dst))
        moved.append(str(dst))
(SUP / 'README.txt').write_text(
    'DISABLED / DO NOT USE. step21 results were computed with a wrong divider model '
    '(Rup treated as 499k instead of 3*499k=1497k) and wrong normal-operation margin. '
    'Superseded by corrected T1.md / T1.csv / evidence/T1. Files here are kept only as a failure record.\n',
    encoding='utf-8')

# ---------- 1. 读取 B 的原始阈值与 tail.csv ----------
thr = {}
with (B / 'evidence' / 'R2' / 'thresholds.csv').open(encoding='utf-8') as f:
    for row in csv.DictReader(f):
        thr[row.get('net', '')] = row

# 原非对称模型数值（来自 B/evidence/R2/R2-PROTECTION.md 与 thresholds.csv）
VOLD_U10 = 195.6715379917879
VOLD_U22 = 193.15956693070268
VOLD_U10_LO = 178.626
VOLD_U22_LO = 186.664
VOLD_U10_NOM = 187.169
VOLD_U22_NOM = 189.894
# 正常输出上界（R29-32 BOOST_FB 高端）
VNORM_HI = 176.764

RUP = 3 * 499e3  # 1497k

def trip_scale(vold, rbot_old, rbot_new):
    # 分压比 (1+Rup/Rbot) 线性缩放，保持原非对称模型形状
    return vold * (1.0 + RUP / rbot_new) / (1.0 + RUP / rbot_old)

# ---------- 2. R36 候选评估 ----------
# 候选 10.1k (0.1%, MPN 待核) vs 恢复原值 10k
cand = {}
for label, rbot in (('10.1k', 10.1e3), ('10k_orig', 10.0e3)):
    hi = trip_scale(VOLD_U10, 10.0e3, rbot)
    lo = trip_scale(VOLD_U10_LO, 10.0e3, rbot)
    nom = trip_scale(VOLD_U10_NOM, 10.0e3, rbot)
    cand[label] = {'rbot': rbot, 'nom': nom, 'lo': lo, 'hi': hi}

# 原 201.83353878 工况: 等能情景 Vnew_pk = sqrt(Vold_pk^2 - Vold_trip^2 + Vnew_trip^2)
VOLD_PK_ORIG = 201.83353877841108
def equiv_peak(vold_pk, vold_trip, vnew_trip):
    return math.sqrt(vold_pk**2 - vold_trip**2 + vnew_trip**2)

r36_101 = cand['10.1k']
r36_10k = cand['10k_orig']
pk_101 = equiv_peak(VOLD_PK_ORIG, VOLD_U10, r36_101['hi'])
pk_10k = equiv_peak(VOLD_PK_ORIG, VOLD_U10, r36_10k['hi'])

# 判定: 低端 > 176.764 且 原工况改后 <= 200
ok_101 = (r36_101['lo'] > VNORM_HI) and (pk_101 <= 200.0)
if ok_101:
    R36_DECISION = '10.1k'
    R36_NEW = 10.1e3
    R36_MPN = 'TBD-PENDING-VERIFY (0.1% 25ppm 0603, MPN 待核)'
    R36_NOTE = '候选 10.1k 满足低端>176.764 且原工况<=200；MPN 待核，禁虚构保证'
else:
    R36_DECISION = '10k_orig'
    R36_NEW = 10.0e3
    R36_MPN = 'RT0603BRD0710KL'
    R36_NOTE = '10.1k 不可兼得，恢复原值 10k，保留失败对照'

# ---------- 3. R59 评估 ----------
# 原通道同工况 (U22 原 20W 30us U3_cut_only 峰值 194.356840 V) <= 200 则恢复 3.16k
VOLD_PK_U22 = 194.35683950613637
r59_316 = {'rbot': 3.16e3, 'nom': VOLD_U22_NOM, 'lo': VOLD_U22_LO, 'hi': VOLD_U22}
pk_u22_316 = equiv_peak(VOLD_PK_U22, VOLD_U22, r59_316['hi'])
if pk_u22_316 <= 200.0:
    R59_DECISION = '3.16k_orig'
    R59_NEW = 3.16e3
    R59_MPN = 'RT0603BRD073K16L'
    R59_NOTE = '原通道同工况<=200，恢复 3.16k 保原设计窗'
else:
    R59_DECISION = '3.24k'
    R59_NEW = 3.24e3
    R59_MPN = 'RT0603BRD073K24L'
    R59_NOTE = '原通道同工况>200，保留 3.24k'

# ---------- 4. 三方 CAD 原子按标号从 B 重建改值 ----------
# 从 B 的 CAD 复制到 D/cad，再按标号改值
src_cad = B / 'cad'
if src_cad.exists():
    if CAD.exists():
        CAD.rename('/work/quarantine-step22-first-cad')
    shutil.copytree(str(src_cad), str(CAD))

import re
def find_file(root, patterns):
    for pat in patterns:
        hits = list(root.rglob(pat))
        if hits:
            return hits[0]
    return None

sch_path = find_file(CAD / 'PWR', ['PWR.kicad_sch', '*.kicad_sch'])
pcb_path = find_file(CAD / 'PWR', ['PWR.kicad_pcb', '*.kicad_pcb'])
bom_path = find_file(CAD / 'PWR', ['BOM.csv', '*BOM*.csv', '*.csv'])

def patch_symbol_block(text, ref, new_val, new_mpn=None):
    out = []
    i = 0
    n = len(text)
    changed = 0
    while i < n:
        m = re.search(r'\(symbol\s+\(lib_id', text[i:])
        if not m:
            out.append(text[i:])
            break
        start = i + m.start()
        out.append(text[i:start])
        depth = 0
        j = start
        while j < n:
            c = text[j]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            j += 1
        block = text[start:j]
        if re.search(r'\(property\s+"Reference"\s+"' + re.escape(ref) + r'"', block):
            nb = re.sub(r'(\(property\s+"Value"\s+")[^"]*(")',
                        lambda mm: mm.group(1) + new_val + mm.group(2), block, count=1)
            if new_mpn:
                nb = re.sub(r'(\(property\s+"MPN"\s+")[^"]*(")',
                            lambda mm: mm.group(1) + new_mpn + mm.group(2), nb, count=1)
            if nb != block:
                changed += 1
            out.append(nb)
        else:
            out.append(block)
        i = j
    return ''.join(out), changed

def patch_footprint_block(text, ref, new_val):
    out = []
    i = 0
    n = len(text)
    changed = 0
    while i < n:
        m = re.search(r'\(footprint\s+"', text[i:])
        if not m:
            out.append(text[i:])
            break
        start = i + m.start()
        out.append(text[i:start])
        depth = 0
        j = start
        while j < n:
            c = text[j]
            if c == '(':
                depth += 1
            elif c == ')':
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            j += 1
        block = text[start:j]
        if re.search(r'\(property\s+"Reference"\s+"' + re.escape(ref) + r'"', block) or \
           re.search(r'\(fp_text\s+reference\s+"' + re.escape(ref) + r'"', block):
            nb = re.sub(r'(\(property\s+"Value"\s+")[^"]*(")',
                        lambda mm: mm.group(1) + new_val + mm.group(2), block, count=1)
            nb = re.sub(r'(\(fp_text\s+value\s+")[^"]*(")',
                        lambda mm: mm.group(1) + new_val + mm.group(2), nb, count=1)
            if nb != block:
                changed += 1
            out.append(nb)
        else:
            out.append(block)
        i = j
    return ''.join(out), changed

def val_str(r):
    if r == 10.0e3:
        return '10k'
    if r == 10.1e3:
        return '10.1k'
    if r == 3.16e3:
        return '3.16k'
    if r == 3.24e3:
        return '3.24k'
    return str(r)

sch_changed = {}
pcb_changed = {}
if sch_path:
    t = sch_path.read_text(encoding='utf-8')
    t, c = patch_symbol_block(t, 'R36', val_str(R36_NEW), R36_MPN if R36_DECISION == '10.1k' else None)
    sch_changed['R36'] = c
    t, c = patch_symbol_block(t, 'R59', val_str(R59_NEW), R59_MPN if R59_DECISION == '3.24k' else None)
    sch_changed['R59'] = c
    sch_path.write_text(t, encoding='utf-8')
if pcb_path:
    t = pcb_path.read_text(encoding='utf-8')
    t, c = patch_footprint_block(t, 'R36', val_str(R36_NEW))
    pcb_changed['R36'] = c
    t, c = patch_footprint_block(t, 'R59', val_str(R59_NEW))
    pcb_changed['R59'] = c
    pcb_path.write_text(t, encoding='utf-8')
bom_changed = {}
if bom_path:
    rows = list(csv.DictReader(bom_path.open(encoding='utf-8')))
    fields = list(rows[0].keys()) if rows else []
    for row in rows:
        ref = row.get('ref') or row.get('Reference') or row.get('Designator')
        if ref == 'R36':
            for k in row:
                if k.lower() in ('value', 'val'):
                    row[k] = val_str(R36_NEW)
                if k.lower() in ('mpn', 'part', 'part_number', 'manufacturer_part_number'):
                    row[k] = R36_MPN
            bom_changed['R36'] = True
        if ref == 'R59':
            for k in row:
                if k.lower() in ('value', 'val'):
                    row[k] = val_str(R59_NEW)
                if k.lower() in ('mpn', 'part', 'part_number', 'manufacturer_part_number'):
                    row[k] = R59_MPN
            bom_changed['R59'] = True
    with bom_path.open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

# ---------- 5. 逐行沿用 B/tail.csv，等能情景 ----------
tail_src = B / 'evidence' / 'R2' / 'tail.csv'
tail_rows = list(csv.DictReader(tail_src.open(encoding='utf-8')))
tail_fields = list(tail_rows[0].keys()) if tail_rows else []

# 新触发值
if R36_DECISION == '10.1k':
    VNEW_U10 = r36_101['hi']
else:
    VNEW_U10 = VOLD_U10
VNEW_U22 = VOLD_U22 if R59_DECISION == '3.16k_orig' else trip_scale(VOLD_U22, 3.16e3, 3.24e3)

out_rows = []
for row in tail_rows:
    trig = row.get('trigger', '')
    vold_trip = float(row.get('Vstart', 0) or 0)
    vold_pk = float(row.get('peak_V', 0) or 0)
    if trig == 'U10':
        vnew_trip = VNEW_U10
    elif trig == 'U22':
        vnew_trip = VNEW_U22
    else:
        vnew_trip = vold_trip
    # 等能情景
    if vold_pk > 0 and vold_trip > 0:
        vnew_pk = math.sqrt(max(0.0, vold_pk**2 - vold_trip**2 + vnew_trip**2))
    else:
        vnew_pk = vold_pk
    nr = dict(row)
    nr['Vnew_trip'] = round(vnew_trip, 6)
    nr['Vnew_pk_equiv'] = round(vnew_pk, 6)
    nr['within_200V_equiv'] = vnew_pk <= 200.0
    # 标记含电压过驱项（原表 assumed_delay_us 或 stop 含过驱）
    nr['overdrive_flag'] = ('overdrive' in str(row.get('stop', '')).lower()) or ('overdrive' in str(row.get('assumed_delay_us', '')).lower())
    out_rows.append(nr)

with (D / 'T1.csv').open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out_rows[0].keys()) if out_rows else tail_fields)
    w.writeheader()
    w.writerows(out_rows)

# ---------- 6. ngspice: 复制原 primary_30_cut.cir 改实际触发值 ----------
spice_dir = T1 / 'spice'
spice_dir.mkdir(parents=True, exist_ok=True)
orig_cir = B / 'evidence' / 'R2' / 'spice' / 'primary_30_cut.cir'
spice_results = []
if orig_cir.exists():
    base = orig_cir.read_text(encoding='utf-8')
    # 原触发值 195.6715379917879
    for label, vtrip in (('old', VOLD_U10), ('new', VNEW_U10)):
        cir_text = base.replace('195.6715379917879', f'{vtrip:.10f}')
        cir = spice_dir / f'primary_30_cut_{label}.cir'
        dat = spice_dir / f'primary_30_cut_{label}.dat'
        cir_text = cir_text.replace('evidence/R2/spice/primary_30_cut.dat', str(dat))
        cir.write_text(cir_text, encoding='utf-8')
        try:
            r = subprocess.run(['ngspice', '-b', str(cir)], capture_output=True, text=True, timeout=180)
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
            spice_results.append({'case': f'primary_30_cut_{label}', 'vtrip': round(vtrip, 6),
                                  'rc': r.returncode, 'vmax': round(vmax, 6) if vmax else None,
                                  'ok': r.returncode == 0})
        except Exception as e:
            spice_results.append({'case': f'primary_30_cut_{label}', 'vtrip': round(vtrip, 6),
                                  'rc': -1, 'vmax': None, 'ok': False, 'err': str(e)})
with (T1 / 'spice.csv').open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['case', 'vtrip', 'rc', 'vmax', 'ok'])
    w.writeheader()
    w.writerows(spice_results)

# ---------- 7. T1.md ----------
md = f"""# T1 过压保护分压网络整改（纠正版 R2）

**状态: 数字候选已改，制造/投板/EVT/高压上电全部 HOLD。**

## 纠正说明
step21 计算错误：Rup 误用 499k，实际 Rup=3*499k=1497k。旧结果已移至 `superseded/` 并标明禁用。
本版沿用 B/evidence/R2 原非对称阈值模型，按分压比 (1+Rup/Rbot) 线性缩放。

## 变更决策
|位号|决策|新值|MPN|说明|
|---|---|---|---|---|
|R36|{R36_DECISION}|{val_str(R36_NEW)}|{R36_MPN}|{R36_NOTE}|
|R59|{R59_DECISION}|{val_str(R59_NEW)}|{R59_MPN}|{R59_NOTE}|

## 阈值（原非对称模型缩放）
|通道|状态|nom V|lo V|hi V|
|---|---|---|---|---|
|U10|原|{VOLD_U10_NOM:.3f}|{VOLD_U10_LO:.3f}|{VOLD_U10:.3f}|
|U10|新|{r36_101['nom'] if R36_DECISION=='10.1k' else VOLD_U10_NOM:.3f}|{r36_101['lo'] if R36_DECISION=='10.1k' else VOLD_U10_LO:.3f}|{VNEW_U10:.3f}|
|U22|原|{VOLD_U22_NOM:.3f}|{VOLD_U22_LO:.3f}|{VOLD_U22:.3f}|
|U22|新|{VOLD_U22_NOM if R59_DECISION=='3.16k_orig' else trip_scale(VOLD_U22_NOM,3.16e3,3.24e3):.3f}|{VOLD_U22_LO if R59_DECISION=='3.16k_orig' else trip_scale(VOLD_U22_LO,3.16e3,3.24e3):.3f}|{VNEW_U22:.3f}|

正常输出上界 {VNORM_HI} V：R36 低端 {r36_101['lo'] if R36_DECISION=='10.1k' else VOLD_U10_LO:.3f} V（需 > {VNORM_HI}）。

## 原 201.83353878 工况等能情景
Vnew_pk = sqrt(Vold_pk^2 - Vold_trip^2 + Vnew_trip^2)
- R36=10.1k: {pk_101:.3f} V（<=200: {pk_101<=200}）
- R36=10k 原值: {pk_10k:.3f} V
- U22 原 194.356840 工况: {pk_u22_316:.3f} V（<=200: {pk_u22_316<=200}）

## 逐行沿用 B/tail.csv
见 T1.csv（保留原表全部列，新增 Vnew_trip / Vnew_pk_equiv / within_200V_equiv / overdrive_flag）。
等能情景非保证，含电压过驱项已单列 overdrive_flag。

## ngspice
见 evidence/T1/spice.csv 与 spice/primary_30_cut_*.cir/.dat。

## 假设与未知
- 阈值模型沿用 R2-PROTECTION 原非对称模型，未用 ±1% 替换。
- 10.1k MPN 待核，禁虚构保证。
- 未含寿命漂移、污染漏电、板上噪声、动态误差。
- 延迟为条件情景，非保证上限；200 V 为工程筛查线。
"""
(D / 'T1.md').write_text(md, encoding='utf-8')

# ---------- 8. T2: 直接用 B/evidence/R2/minimum.csv 52 行筛 47 ----------
min_src = B / 'evidence' / 'R2' / 'minimum.csv'
min_rows = list(csv.DictReader(min_src.open(encoding='utf-8')))
sel = [r for r in min_rows if float(r['sensitivity_mm']) < 2.0]
t2_rows = []
for r in sel:
    t2_rows.append({
        'board': r['board'], 'net': r['net'], 'object': r['object'], 'type': r['type'],
        'other_net': r['other_net'], 'other_object': r['other_object'], 'other_type': r['other_type'],
        'layer': r['layer'], 'nominal_mm': r['nominal_mm'], 'sensitivity_mm': r['sensitivity_mm'],
        'domain': 'air/creepage/device-surface/3D 待分域',
        'risk': '公差敏感，需按标准适用与材料公差证据定验收',
        'disposition': 'BLOCKED: 标准适用/材料公差/3D 证据缺口，禁一刀切2mm或涂覆减免',
        'acceptance_precondition': '需明确空气/爬电/器件表面/3D 分域、适用标准、材料公差证据后定验收',
    })
with (T2 / 'under2_disposition.csv').open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(t2_rows[0].keys()) if t2_rows else ['board'])
    w.writeheader()
    w.writerows(t2_rows)

t2md = f"""# T2 HV 网公差敏感逐条处置

**状态: BLOCKED（标准/材料/3D 证据缺口），制造/投板 HOLD。**

源: B/evidence/R2/minimum.csv 共 {len(min_rows)} 行，按 float(sensitivity_mm)<2 筛出 {len(sel)} 行。
逐条保存双方对象、分域、风险及处置验收前提，见 `evidence/T2/under2_disposition.csv`。
禁一刀切 2mm 或涂覆减免；需明确空气/爬电/器件表面/3D 分域、适用标准、材料公差证据后定验收。
"""
(D / 'T2.md').write_text(t2md, encoding='utf-8')

# ---------- 9. 保存复算脚本 ----------
self_src = pathlib.Path(__file__).read_text(encoding='utf-8') if '__file__' in globals() else ''
if self_src:
    (D / 'tools').mkdir(parents=True, exist_ok=True)
    (D / 'tools' / 'step22_recompute.py').write_text(self_src, encoding='utf-8')

# ---------- 10. 决策包 ----------
print('=== RC008 step22 决策包 ===')
print(f'D={D}')
print(f'moved_to_superseded={moved}')
print(f'R36 decision={R36_DECISION} new={val_str(R36_NEW)} mpn={R36_MPN}')
print(f'  R36 10.1k lo={r36_101["lo"]:.3f} (>176.764: {r36_101["lo"]>VNORM_HI}) pk_equiv={pk_101:.3f} (<=200: {pk_101<=200})')
print(f'  R36 10k   lo={r36_10k["lo"]:.3f} pk_equiv={pk_10k:.3f}')
print(f'R59 decision={R59_DECISION} new={val_str(R59_NEW)} mpn={R59_MPN} pk_u22_316={pk_u22_316:.3f}')
print(f'CAD sch={sch_path} changed={sch_changed}')
print(f'CAD pcb={pcb_path} changed={pcb_changed}')
print(f'CAD bom={bom_path} changed={list(bom_changed.keys())}')
print(f'T1.csv rows={len(out_rows)} (from tail.csv {len(tail_rows)})')
print(f'spice={[(s["case"], s["vmax"], s["ok"]) for s in spice_results]}')
print(f'T2 minimum rows={len(min_rows)} selected(<2mm)={len(sel)} -> {T2/"under2_disposition.csv"}')
print(f'T1.md={D/"T1.md"} T2.md={D/"T2.md"}')
print('下一步: T3/T4 数字应力核查; T5 低线启动超时; T6 四板 KiCad CLI 回归')
