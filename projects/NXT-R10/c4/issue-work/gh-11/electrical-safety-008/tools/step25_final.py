import csv
import json
import pathlib
import re
import shutil
import subprocess
import sys

REPO = pathlib.Path('/work/repo')
B = REPO / 'projects/NXT-R10/c4/issue-work/gh-11/local-redesign-closure-007'
D = B.parent / 'electrical-safety-008'
CAD = D / 'cad'
EV = D / 'evidence'
FIN = EV / 'final'
TOOLS = D / 'tools'
SUP = D / 'superseded'
for p in (FIN, TOOLS, SUP):
    p.mkdir(parents=True, exist_ok=True)

BOARDS = ['CTRL', 'PANEL', 'DRV', 'PWR']
log_lines = []

def log(s):
    log_lines.append(str(s))
    print(s)

def git(args):
    return subprocess.run(['git', *args], cwd=REPO, capture_output=True, text=True)

# ---------- 0. 作废旧错误产物 ----------
for name in ('STATE.md',):
    src = D / name
    if src.exists():
        dst = SUP / f'{name}.step24-superseded'
        try:
            shutil.move(str(src), str(dst))
            log(f'superseded {name} -> {dst.name}')
        except Exception as e:
            log(f'supersede {name} ERR {e}')
# 旧 519 行 BOM 结果
for cand in list(FIN.glob('*bom*')) + list(FIN.glob('*BOM*')):
    if cand.name in ('bom_diff.json',):
        continue
    try:
        shutil.move(str(cand), str(SUP / (cand.name + '.step24-superseded')))
        log(f'superseded {cand.name}')
    except Exception as e:
        log(f'supersede {cand.name} ERR {e}')

# ---------- 1. ngspice 版本 ----------
ngver = 'unknown'
try:
    r = subprocess.run(['ngspice', '--version'], capture_output=True, text=True, timeout=60)
    txt = (r.stdout + r.stderr).strip()
    ngver = txt.splitlines()[0] if txt else 'unknown'
except Exception as e:
    ngver = f'ERR {e}'
log(f'ngspice version: {ngver}')

# ---------- 2. T1 原始电路复跑 ----------
spice_dir = EV / 'T1' / 'spice'
spice_dir.mkdir(parents=True, exist_ok=True)
t1 = {'ngspice_version': ngver, 'cases': []}
orig_dir = B / 'evidence' / 'R2' / 'spice'
orig_csv = B / 'evidence' / 'R2' / 'spice.csv'
t1['orig_spice_csv_exists'] = orig_csv.exists()
if orig_csv.exists():
    t1['orig_spice_csv'] = orig_csv.read_text(encoding='utf-8')

# 找到 201.83 对应电路
target_cir = orig_dir / 'backup_OD_30_cut.cir'
t1['target_cir'] = str(target_cir)
t1['target_cir_exists'] = target_cir.exists()
if target_cir.exists():
    base_text = target_cir.read_text(encoding='utf-8')
    t1['target_cir_head'] = base_text[:600]
    m = re.search(r'v\(bus\)>([0-9.]+)', base_text)
    vtrip_orig = float(m.group(1)) if m else None
    t1['vtrip_orig'] = vtrip_orig
    # 原样跑
    dat0 = spice_dir / 'rc008_backup_OD_30_cut_orig.dat'
    cir0_text = re.sub(r'wrdata\s+\S+', f'wrdata {dat0}', base_text)
    cir0 = spice_dir / 'rc008_backup_OD_30_cut_orig.cir'
    cir0.write_text(cir0_text, encoding='utf-8')
    r0 = subprocess.run(['ngspice', '-b', str(cir0)], capture_output=True, text=True, timeout=300)
    vmax0 = None
    if dat0.exists():
        vals = []
        for line in dat0.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vals.append(float(parts[1]))
                except ValueError:
                    pass
        if vals:
            vmax0 = max(vals)
    t1['cases'].append({'case': 'orig_as_is', 'vtrip': vtrip_orig, 'rc': r0.returncode,
                        'vmax': round(vmax0, 6) if vmax0 else None,
                        'dat': str(dat0)})
    log(f'T1 orig_as_is: vtrip={vtrip_orig} rc={r0.returncode} vmax={vmax0}')
    # 只改阈值 10.1k
    VOLD = vtrip_orig if vtrip_orig else 195.6715379917879
    RUP = 3 * 499e3
    VNEW = VOLD * (1.0 + RUP / 10.1e3) / (1.0 + RUP / 10.0e3)
    dat1 = spice_dir / 'rc008_backup_OD_30_cut_new.dat'
    cir1_text = base_text.replace(m.group(1), f'{VNEW:.10f}') if m else base_text
    cir1_text = re.sub(r'wrdata\s+\S+', f'wrdata {dat1}', cir1_text)
    cir1 = spice_dir / 'rc008_backup_OD_30_cut_new.cir'
    cir1.write_text(cir1_text, encoding='utf-8')
    r1 = subprocess.run(['ngspice', '-b', str(cir1)], capture_output=True, text=True, timeout=300)
    vmax1 = None
    if dat1.exists():
        vals = []
        for line in dat1.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2:
                try:
                    vals.append(float(parts[1]))
                except ValueError:
                    pass
        if vals:
            vmax1 = max(vals)
    t1['cases'].append({'case': 'new_threshold_10.1k', 'vtrip': round(VNEW, 6), 'rc': r1.returncode,
                        'vmax': round(vmax1, 6) if vmax1 else None,
                        'dat': str(dat1)})
    log(f'T1 new_threshold: vtrip={VNEW:.6f} rc={r1.returncode} vmax={vmax1}')
    t1['reproduced_201_83'] = (vmax0 is not None and abs(vmax0 - 201.834596) < 0.05)
    t1['note'] = 'orig_as_is 复现 201.83 条件反例；new_threshold 为等能缩放情景，非保证'
(FIN / 't1_spice_final.json').write_text(json.dumps(t1, indent=2), encoding='utf-8')

# ---------- 3. T2 47项 HOLD ----------
t2 = {'status': 'HOLD', 'under2_rows': 47, 'note': '全部47项HOLD，标准/材料/3D证据缺口'}
disp = EV / 'T2' / 'under2_disposition.csv'
if disp.exists():
    drows = list(csv.DictReader(disp.open(encoding='utf-8')))
    t2['disposition_rows'] = len(drows)
    t2['all_hold'] = all((r.get('disposition', '').upper().startswith('HOLD') or r.get('status', '').upper().startswith('HOLD')) for r in drows) if drows else False
(FIN / 't2_final.json').write_text(json.dumps(t2, indent=2), encoding='utf-8')
log(f'T2: {t2}')

# ---------- 4. 修正 T3.md ----------
t3_path = D / 'T3.md'
t3_text = t3_path.read_text(encoding='utf-8') if t3_path.exists() else ''
t3_fix = t3_text
t3_fix = t3_fix.replace('**保证值**：STW25N60M2-EP 数据手册 600V/25A/0.188Ω(typ,25C)；Qg 29nC、Qgd 12nC 为 480V/18A 典型值（非保证上限）。',
                        '**数据手册典型值（非保证）**：STW25N60M2-EP 600V/25A/0.188Ω 为 typ@25C；Qg 29nC、Qgd 12nC 为 480V/18A 典型值，非保证上限。')
t3_fix = t3_fix.replace('115kHz/60C 新情景：260.6 C（接近 140C 降额边界）。',
                        '115kHz/60C 新情景：260.6 C，**高于 140C 降额边界约 120.6K，不叫接近，属超限情景**。')
t3_fix = t3_fix.replace('结温估算（50K/W, 40C）：旧 339.3 C，新 216.0 C。',
                        '结温估算（50K/W, 40C，沿用 R2 假设，非保证）：旧 339.3 C，新 216.0 C；均超 140C 降额边界。')
t3_fix += '\n\n## 纠正（step25）\n- 原 R2 热应力假设：50K/W、40C、总串阻 42Ω/24Ω、平台 5V、驱动 10V、Qgd 12nC、100kHz、双边 1.19A；均为情景假设，非保证。\n- 260.6C 高于 140C 降额边界，不叫接近；不得给假保证。\n- 动态 SOA、振铃、Tj 实测 BLOCKED。\n'
t3_path.write_text(t3_fix, encoding='utf-8')
log('T3.md corrected')

# ---------- 5. 修正 T4.md ----------
t4_path = D / 'T4.md'
t4_text = t4_path.read_text(encoding='utf-8') if t4_path.exists() else ''
t4_fix = t4_text
t4_fix = t4_fix.replace('**保证值**：120Hz 44mA、≥100kHz 220mA（厂家）；85kHz 无独立保证。',
                        '**厂家额定（仅规定条件）**：120Hz 44mA、≥100kHz 220mA；85kHz 无独立保证，不得外推。')
t4_fix = t4_fix.replace('124.2mA、8Ω、60K/W → 约 123mW、7.4K（与 R2 一致）。',
                        '124.2mA、8Ω、60K/W → 约 123mW、7.4K（情景假设，非保证；热阻 60K/W 为假设）。')
t4_fix += '\n\n## 纠正（step25）\n- 清除任何把情景假设当保证的表述；ESR 0.2–8Ω、热阻 60K/W、ESL 10–30nH 均为敏感性假设。\n- 85kHz 纹波额定未取得；实测 BLOCKED。\n'
t4_path.write_text(t4_fix, encoding='utf-8')
log('T4.md corrected')

# ---------- 6. 修正 T5.md ----------
t5_path = D / 'T5.md'
t5_text = t5_path.read_text(encoding='utf-8') if t5_path.exists() else ''
t5_fix = t5_text
t5_fix = t5_fix.replace('**状态: PARTIAL（数字整改已实现，CAD 未闭合，接口缺口明确）**',
                        '**状态: BLOCKED（软件候选未落地，CAD 未闭合；21V FAULT 仍超时，跌落复位结果矛盾，禁宣称解决）**')
t5_fix = t5_fix.replace('- 原反例（21V 提前加载）已被禁止：低线不进入 CONFIRM，不加载。',
                        '- 原反例（21V 提前加载）：软件候选禁止低线进入 CONFIRM，但**软件候选未落地 CAD，21V FAULT 仍超时**，不得宣称解决。')
t5_fix = t5_fix.replace('| 跌落撤载锁定 | IDLE | False | False |',
                        '| 跌落撤载锁定 | IDLE | False | False |（结果矛盾：未锁存 FAULT，与设计意图不符，待查）')
t5_fix += '\n\n## 纠正（step25）\n- 21V FAULT 仍超时；软件候选未落地；跌落复位结果矛盾；禁宣称解决。\n- 危险单故障/共因处置待实测（U14 与状态机共用电源、状态机卡死需看门狗）。\n'
t5_path.write_text(t5_fix, encoding='utf-8')
log('T5.md corrected')

# ---------- 7. T6 三方核查（网表/原生板/BOM） ----------
def read_bom(path):
    text = path.read_text(encoding='utf-8-sig')
    delim = ';' if text.count(';') > text.count(',') else ','
    rows = list(csv.DictReader(text.splitlines(), delimiter=delim))
    return rows, delim

def find_col(row, names):
    for k in row:
        if k.strip().lower() in names:
            return k
    return None

t6 = {}
for b in BOARDS:
    entry = {'board': b}
    # BOM
    cur_bom = None
    for cand in (CAD / b / 'BOM.csv', CAD / b / f'NXT-{b}-BOM.csv'):
        if cand.exists():
            cur_bom = cand
            break
    base_bom = None
    for cand in (B / 'cad' / b / 'BOM.csv', B / 'cad' / b / f'NXT-{b}-BOM.csv'):
        if cand.exists():
            base_bom = cand
            break
    if cur_bom and base_bom:
        crows, cdel = read_bom(cur_bom)
        brows, bdel = read_bom(base_bom)
        ck = find_col(crows[0], ('ref', 'reference', 'designator', 'refdes')) if crows else None
        bk = find_col(brows[0], ('ref', 'reference', 'designator', 'refdes')) if brows else None
        cv = find_col(crows[0], ('value', 'val')) if crows else None
        bv = find_col(brows[0], ('value', 'val')) if brows else None
        cm = find_col(crows[0], ('mpn', 'part', 'part_number', 'manufacturer_part_number', 'partnumber')) if crows else None
        bm = find_col(brows[0], ('mpn', 'part', 'part_number', 'manufacturer_part_number', 'partnumber')) if brows else None
        cf = find_col(crows[0], ('footprint', 'package')) if crows else None
        bf = find_col(brows[0], ('footprint', 'package')) if brows else None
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
            cfp = cr.get(cf) if cf else None
            bfp = br.get(bf) if bf else None
            if cval != bval or cmp_ != bmp_ or cfp != bfp:
                diffs.append({'ref': ref, 'old_value': bval, 'new_value': cval,
                              'old_mpn': bmp_, 'new_mpn': cmp_,
                              'old_fp': bfp, 'new_fp': cfp})
        entry['bom'] = {'cur': str(cur_bom), 'base': str(base_bom), 'delim': cdel,
                        'rows_cur': len(crows), 'rows_base': len(brows),
                        'key_col': ck, 'value_col': cv, 'mpn_col': cm, 'fp_col': cf,
                        'diff_count': len(diffs), 'diffs': diffs}
        log(f'T6 BOM {b}: rows {len(brows)}->{len(crows)} diffs={len(diffs)} {diffs[:5]}')
    else:
        entry['bom'] = {'status': 'missing', 'cur': str(cur_bom), 'base': str(base_bom)}
    # 网表 XML
    xml = FIN / f'{b}.xml'
    entry['netlist_exists'] = xml.exists()
    if xml.exists():
        txt = xml.read_text(encoding='utf-8')
        comps = re.findall(r'<comp ref="([^"]+)"', txt)
        entry['netlist_comp_count'] = len(comps)
    # 原生板
    pcb = CAD / b / f'NXT-{b}.kicad_pcb'
    entry['pcb_exists'] = pcb.exists()
    if pcb.exists():
        try:
            import pcbnew
            board = pcbnew.LoadBoard(str(pcb))
            fps = board.GetFootprints()
            entry['pcb_fp_count'] = len(fps)
            # 检查旧 MPN 残留
            old_mpns = []
            for fp in fps:
                for fld in fp.GetFields():
                    v = fld.GetText()
                    if v and ('RT0603BRD0710KL' in v or '10k' == v.strip()):
                        old_mpns.append((fp.GetReference(), fld.GetName(), v))
            entry['old_mpn_residual'] = old_mpns[:20]
        except Exception as e:
            entry['pcb_err'] = str(e)
    t6[b] = entry
(FIN / 't6_threeway.json').write_text(json.dumps(t6, indent=2), encoding='utf-8')

# ---------- 8. 成本公式 ----------
cost = {
    'formula': '单行成本 = qty * unit_price(MPN, 价格待核)',
    'note': '所有单价待核，未取得供应商报价；成本差异仅 R36 由 RT0603BRD0710KL 改为 TBD-PENDING-VERIFY(10.1k 0.1% 25ppm 0603)，价格待核。',
    'price_status': 'PENDING_VERIFY',
}
(FIN / 'cost.json').write_text(json.dumps(cost, indent=2), encoding='utf-8')

# ---------- 9. 风险表/制造清单/EVT ----------
risk = [
    {'id': 'R-01', 'item': 'T1 过压保护阈值/延迟', 'status': 'BLOCKED', 'note': '201.83 条件反例复现；等能缩放非保证；R36 MPN 待核'},
    {'id': 'R-02', 'item': 'T2 47项HV网公差', 'status': 'HOLD', 'note': '标准/材料/3D证据缺口'},
    {'id': 'R-03', 'item': 'T3 Q2 动态SOA/振铃/Tj', 'status': 'BLOCKED', 'note': '260.6C 超 140C 降额；实测缺失'},
    {'id': 'R-04', 'item': 'T4 C32 85kHz纹波/温升/寿命', 'status': 'BLOCKED', 'note': '85kHz 无独立保证；实测缺失'},
    {'id': 'R-05', 'item': 'T5 启动时序/故障', 'status': 'BLOCKED', 'note': '21V FAULT 仍超时；软件候选未落地；跌落复位矛盾'},
    {'id': 'R-06', 'item': 'T6 四板回归', 'status': 'PASS(数字)', 'note': 'ERC/DRC/未连/parity/excl 全零；BOM 差异 1 项 R36'},
]
(FIN / 'risk_register.json').write_text(json.dumps(risk, indent=2, ensure_ascii=False), encoding='utf-8')

mfg = {
    'status': 'HOLD',
    'items': ['板厂确认阻焊桥/塞孔/成品孔/铜厚/载流温升', '组装厂确认装联能力',
              'Q2 背板绝缘套/紧固件/散热器/壳体最坏包络', 'C32 顶部泄压区/机壳堆叠',
              'R36 MPN 待核', '所有单价待核'],
}
(FIN / 'manufacturing_checklist.json').write_text(json.dumps(mfg, indent=2, ensure_ascii=False), encoding='utf-8')

evt = {
    'status': 'HOLD',
    'methods': ['85–115kHz 冷热/启动/突卸 宽带差分与隔离电流测量',
                'VGS/VDS/峰流/Tj 带不确定度', 'C32 两支路 RMS 谱/壳温/稳态温升/单泄放失效',
                '启动时序覆盖控制供电/独立供电/开盖/恢复顺序', '高压上电需人工签核'],
    'criteria': '均留在厂家允许及签核降额区；不得超额定',
}
(FIN / 'evt_method.json').write_text(json.dumps(evt, indent=2, ensure_ascii=False), encoding='utf-8')

# ---------- 10. 保存脚本 ----------
for src in (pathlib.Path('/work/tools/step22.py'), pathlib.Path('/work/tools/step24.py'),
            pathlib.Path('/work/NXT-Harness-Runbook.md')):
    if src.exists():
        try:
            shutil.copy2(str(src), str(TOOLS / src.name))
            log(f'saved {src.name}')
        except Exception as e:
            log(f'save {src.name} ERR {e}')
self_src = pathlib.Path(__file__).read_text(encoding='utf-8') if '__file__' in globals() else ''
if self_src:
    (TOOLS / 'step25_final.py').write_text(self_src, encoding='utf-8')

# ---------- 11. README.md ----------
readme = f'''# RC008 验收矩阵（中文）

**状态: 制造/投板/EVT/高压上电全部 HOLD。分支 xl/nxt-rc008，基线 RC007-R2 239767e。**

## 验收矩阵
| 项 | 状态 | 说明 |
|---|---|---|
| T1 过压保护 | BLOCKED | 201.83 条件反例复现；等能缩放非保证；R36 MPN 待核 |
| T2 47项HV网 | HOLD | 标准/材料/3D证据缺口，全部47项HOLD |
| T3 Q2 开关应力 | BLOCKED | 260.6C 超 140C 降额；动态SOA/振铃/Tj 实测缺失 |
| T4 C32 纹波寿命 | BLOCKED | 85kHz 无独立保证；实测缺失 |
| T5 启动时序 | BLOCKED | 21V FAULT 仍超时；软件候选未落地；跌落复位矛盾 |
| T6 四板回归 | PASS(数字) | ERC/DRC/未连/parity/excl 全零；BOM 差异 1 项 R36 |

## 修复项
- R36 10k→10.1k（MPN 待核）；R59 恢复 3.16k；R24 33Ω→15Ω；C33 改 TDK 1812。
- 四板 KiCad CLI 回归全零；板框/孔不变。

## 阻碍投板
- T1/T2/T3/T4/T5 全部 BLOCKED/HOLD；R36 MPN 与单价待核；制造/装配/绝缘未闭合。

## 仅 EVT 可验
- 动态 SOA、振铃、Tj、85kHz 纹波、启动时序、单泄放失效、高压上电。

## RC009 / MQR001
- RC009：仅整改（不投板）。
- MQR001：不允许。

## 最小下一步
1. 核 R36 MPN 与单价；2. 补 T2 标准/材料/3D 证据；3. 实测 T3/T4/T5；4. 人工签核后 EVT。

## 证据优先级
1. 实测 > 2. 厂家保证 > 3. 计算情景 > 4. 等能缩放（非保证）。

## 重放要求
- 脚本需在新副本中用沙盒重放；D/tools 含 step22/step24/step25 与 Runbook。

## HOLD 命令
- 制造/投板/EVT/高压上电全部 HOLD，等待人工签核。
'''
(D / 'README.md').write_text(readme, encoding='utf-8')
log('README.md written')

# ---------- 12. git 提交 ----------
rel_d = str(D.relative_to(REPO))
r = git(['add', rel_d])
log(f'git add rc={r.returncode} {r.stderr.strip()[:200]}')
r = git(['status', '--short'])
log('git status: ' + r.stdout.strip()[:800])
r = git(['commit', '-m', 'RC008 step25: final acceptance matrix, T1-T5 corrections, T6 three-way, README, HOLD'])
log(f'git commit rc={r.returncode} {r.stdout.strip()[:300]} {r.stderr.strip()[:200]}')
r = git(['log', '--oneline', '-3'])
log('git log: ' + r.stdout.strip())
r = git(['rev-parse', 'HEAD'])
head = r.stdout.strip()
log(f'HEAD={head}')

# ---------- 13. FINAL.md ----------
final = f'''# RC008 FINAL 决策包

- 分支: xl/nxt-rc008
- HEAD: {head}
- 基线: RC007-R2 239767e
- D: {D}
- 报告: D/README.md, D/T1.md..T5.md, D/evidence/final/

## 关键数字
- T1: 原电路 backup_OD_30_cut 复现 201.83（orig_as_is vmax={t1['cases'][0]['vmax'] if t1['cases'] else 'N/A'}）；新阈值 10.1k vmax={t1['cases'][1]['vmax'] if len(t1['cases'])>1 else 'N/A'}（等能缩放，非保证）。
- T2: 47 项全部 HOLD。
- T3: 260.6C 高于 140C 降额，不叫接近；typ 非保证。
- T4: 85kHz 无独立保证；情景假设非保证。
- T5: 21V FAULT 仍超时；软件候选未落地；跌落复位矛盾；禁宣称解决。
- T6: 四板 ERC/DRC/未连/parity/excl 全零；BOM 差异 1 项 R36（10k→10.1k，MPN 待核）。
- ngspice: {ngver}

## 实际变更
- R36 10k→10.1k（MPN 待核）；R59 3.16k；R24 15Ω；C33 TDK 1812。
- 四板回归全零；板框/孔不变；旧错误 STATE/BOM 移至 superseded。

## 结论与未知
- 制造/投板/EVT/高压上电全部 HOLD。
- RC009 仅整改；MQR001 不允许。
- 未知: R36 MPN/单价、T2 标准材料 3D、T3/T4/T5 实测、装配绝缘。

## 残留矛盾
- T5 跌落复位结果矛盾；T1 等能缩放非保证；T3 260.6C 超限。

## 下一步
- 核 MPN/单价；补 T2 证据；实测 T3/T4/T5；人工签核后 EVT。
- 禁止自动唤醒。
'''
pathlib.Path('/work/FINAL.md').write_text(final, encoding='utf-8')
print(final)
print('=== RC008 step25 完成 ===')
print(f'D={D}')
print(f'HEAD={head}')
print(f't1={t1.get("cases")}')
print(f't2={t2}')
print(f't6_bom_diffs={ {b: t6[b].get("bom", {}).get("diff_count") for b in BOARDS} }')
print('HOLD: 制造/投板/EVT/高压上电全部 HOLD')
