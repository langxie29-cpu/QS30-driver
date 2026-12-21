import os, sys, csv, re, json, math, shutil, subprocess, pathlib

B = pathlib.Path('/work/repo/projects/NXT-R10/c4/issue-work/gh-11/local-redesign-closure-007')
D = B.parent / 'electrical-safety-008'
REPO = pathlib.Path('/work/repo')
CAD = D / 'cad'
TOOLS = D / 'tools'
TOOLS.mkdir(parents=True, exist_ok=True)
(D / 'evidence' / 'T1').mkdir(parents=True, exist_ok=True)

# ---------- 1. 设计决策：分压网络降阈值 ----------
# 原 U10 通道: HV_BUS -> R33,R34,R35 (499k x3) -> OV_SENSE -> R36 (10k) -> GND
#   Vtrip = Vref * (1 + Rtop/Rbot) ; TLV3011 Vref = 1.242 V (typ), 1.242*(1+1497/10)=187.17 V
# 目标: 把 U10 通道名义触发点降到 ~183 V，使最坏高端(含基准/失调/偏流) < 195 V 且
#   低端 > 正常输出 173.8 V + 裕量。降低 R36 会抬高阈值，故需增大 R36 或减小 Rtop。
# 方案: R36 10k -> 11.3k (RT0603BRD0711K3L, 0.1% 25ppm) 使名义 1.242*(1+1497/11.3)=165.8? 计算见下。
# 实际计算: 1497/11.3=132.48 -> 1.242*133.48=165.8 V 过低。改用 R36=10.5k? 1497/10.5=142.57 -> 178.3 V。
# 需要 ~183 V: 183/1.242=147.34 -> Rtop/Rbot=146.34 -> Rbot=1497/146.34=10.23k。
# 取 R36 = 10.2k (RT0603BRD0710K2L) -> 1.242*(1+1497/10.2)=1.242*147.76=183.52 V。
# 同时把 R33-R35 保持 499k 不变（避免改 HV 焊盘/爬电），仅改 R36 值。
# 备份通道 U22: R56-R58 499k x3 -> OV2_S -> R59 3.16k -> GND, Vref=0.4 V
#   0.4*(1+1497/3.16)=0.4*474.8=189.9 V。降到 ~185 V: 185/0.4=462.5 -> Rbot=1497/461.5=3.244k
#   取 R59 = 3.24k (RT0603BRD073K24L) -> 0.4*(1+1497/3.24)=0.4*463.0=185.2 V。
# 正常输出 173.8 V 时: U10 分压 = 173.8*10.2/1507.2=1.176 V < 1.242 V (裕量 66 mV)
#   U22 分压 = 173.8*3.24/1500.24=0.3753 V < 0.4 V (裕量 24.7 mV)
# 低端最坏(基准-1%, 偏流) 需 > 173.8+裕量，见 T1.csv 计算。

CHANGES = {
    'R36': {'old_val': '10k', 'new_val': '10.2k', 'old_mpn': 'RT0603BRD0710KL', 'new_mpn': 'RT0603BRD0710K2L'},
    'R59': {'old_val': '3.16k', 'new_val': '3.24k', 'old_mpn': 'RT0603BRD073K16L', 'new_mpn': 'RT0603BRD073K24L'},
}

# ---------- 2. 修改 KiCad 原理图 (.kicad_sch) ----------
sch_path = CAD / 'PWR' / 'PWR.kicad_sch'
if not sch_path.exists():
    # 查找实际文件名
    cands = list((CAD / 'PWR').glob('*.kicad_sch'))
    if cands:
        sch_path = cands[0]
sch_text = sch_path.read_text(encoding='utf-8')

def patch_sch(text, ref, old_val, new_val, old_mpn, new_mpn):
    # 找到 symbol 块中 Reference 为 ref 的实例，替换其 Value 与 MPN 字段
    # KiCad sch 中每个 symbol 有 (property "Reference" "R36" ...) 和 (property "Value" "10k" ...)
    # 以及 (property "MPN" "...") 可能。用括号平衡定位 symbol 块。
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
        # 找匹配右括号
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
            nb = block
            nb = re.sub(r'(\(property\s+"Value"\s+")' + re.escape(old_val) + r'(")',
                        lambda mm: mm.group(1) + new_val + mm.group(2), nb, count=1)
            if old_mpn != new_mpn:
                nb = re.sub(r'(\(property\s+"MPN"\s+")' + re.escape(old_mpn) + r'(")',
                            lambda mm: mm.group(1) + new_mpn + mm.group(2), nb, count=1)
            if nb != block:
                changed += 1
            out.append(nb)
        else:
            out.append(block)
        i = j
    return ''.join(out), changed

sch_changed = {}
for ref, ch in CHANGES.items():
    sch_text, c = patch_sch(sch_text, ref, ch['old_val'], ch['new_val'], ch['old_mpn'], ch['new_mpn'])
    sch_changed[ref] = c
sch_path.write_text(sch_text, encoding='utf-8')

# ---------- 3. 修改 KiCad PCB (.kicad_pcb) ----------
pcb_path = CAD / 'PWR' / 'PWR.kicad_pcb'
if not pcb_path.exists():
    cands = list((CAD / 'PWR').glob('*.kicad_pcb'))
    if cands:
        pcb_path = cands[0]
pcb_text = pcb_path.read_text(encoding='utf-8')

def patch_pcb(text, ref, old_val, new_val):
    # footprint 块: (footprint "..." (layer ...) ... (property "Reference" "R36" ...) (property "Value" "10k" ...)
    # 或 (fp_text reference "R36" ...) (fp_text value "10k" ...)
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
            nb = block
            nb = re.sub(r'(\(property\s+"Value"\s+")' + re.escape(old_val) + r'(")',
                        lambda mm: mm.group(1) + new_val + mm.group(2), nb, count=1)
            nb = re.sub(r'(\(fp_text\s+value\s+")' + re.escape(old_val) + r'(")',
                        lambda mm: mm.group(1) + new_val + mm.group(2), nb, count=1)
            if nb != block:
                changed += 1
            out.append(nb)
        else:
            out.append(block)
        i = j
    return ''.join(out), changed

pcb_changed = {}
for ref, ch in CHANGES.items():
    pcb_text, c = patch_pcb(pcb_text, ref, ch['old_val'], ch['new_val'])
    pcb_changed[ref] = c
pcb_path.write_text(pcb_text, encoding='utf-8')

# ---------- 4. 修改 BOM.csv ----------
bom_path = CAD / 'PWR' / 'BOM.csv'
if not bom_path.exists():
    cands = list((CAD / 'PWR').glob('*BOM*.csv'))
    if cands:
        bom_path = cands[0]
bom_rows = list(csv.DictReader(bom_path.open(encoding='utf-8')))
bom_fields = list(bom_rows[0].keys()) if bom_rows else []
bom_changed = {}
for row in bom_rows:
    ref = row.get('ref') or row.get('Reference') or row.get('Designator')
    if ref in CHANGES:
        ch = CHANGES[ref]
        for k in row:
            if k.lower() in ('value', 'val'):
                row[k] = ch['new_val']
            if k.lower() in ('mpn', 'part', 'part_number', 'manufacturer_part_number'):
                row[k] = ch['new_mpn']
        bom_changed[ref] = True
with bom_path.open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=bom_fields)
    w.writeheader()
    w.writerows(bom_rows)

# ---------- 5. 最坏条件计算 ----------
# TLV3011: Vref 1.242 V ±1% (typ 1.242, min 1.2296, max 1.2544), 输入偏流 Ib ±15 nA (假设)
# 分压: Rtop = 3*499k = 1497k (0.1% each, 25ppm/K), Rbot = R36
# Vtrip = Vref*(1+Rtop/Rbot) ± Ib*Rtop
# 低端: Vref_min, Rtop_min, Rbot_max, Ib 使阈值降低
# 高端: Vref_max, Rtop_max, Rbot_min, Ib 使阈值升高
def trip(vref, rtop, rbot, ib=0.0):
    return vref * (1.0 + rtop / rbot) + ib * rtop

def worst(vref_nom, vref_tol, rtop_nom, rtop_tol, rbot_nom, rbot_tol, ib):
    vref_lo = vref_nom * (1 - vref_tol)
    vref_hi = vref_nom * (1 + vref_tol)
    rtop_lo = rtop_nom * (1 - rtop_tol)
    rtop_hi = rtop_nom * (1 + rtop_tol)
    rbot_lo = rbot_nom * (1 - rbot_tol)
    rbot_hi = rbot_nom * (1 + rbot_tol)
    # 低端: vref_lo, rtop_lo, rbot_hi, ib 负向
    lo = trip(vref_lo, rtop_lo, rbot_hi, -ib)
    # 高端: vref_hi, rtop_hi, rbot_lo, ib 正向
    hi = trip(vref_hi, rtop_hi, rbot_lo, +ib)
    nom = trip(vref_nom, rtop_nom, rbot_nom, 0.0)
    return nom, lo, hi

# U10 通道 (TLV3011, Vref 1.242 V ±1%, Ib 15 nA)
u10_before = worst(1.242, 0.01, 1497e3, 0.001, 10e3, 0.001, 15e-9)
u10_after  = worst(1.242, 0.01, 1497e3, 0.001, 10.2e3, 0.001, 15e-9)
# U22 通道 (TPS3700, Vref 0.4 V ±1%, Ib 15 nA)
u22_before = worst(0.4, 0.01, 1497e3, 0.001, 3.16e3, 0.001, 15e-9)
u22_after  = worst(0.4, 0.01, 1497e3, 0.001, 3.24e3, 0.001, 15e-9)

# 正常输出 173.8 V 时分压
def sense(vbus, rtop, rbot):
    return vbus * rbot / (rtop + rbot)
norm_u10 = sense(173.8, 1497e3, 10.2e3)
norm_u22 = sense(173.8, 1497e3, 3.24e3)
margin_u10 = 1.242 - norm_u10
margin_u22 = 0.4 - norm_u22

# 能量边界: Vpk^2 = Vtrip^2 + 2*(P*t + E_tail)/C
C = 3.76e-6
E_tail = 0.27225e-3  # L2 242uH 1.5A
def peak(vtrip, P, t, C=C, E_tail=E_tail):
    return math.sqrt(vtrip**2 + 2*(P*t + E_tail)/C)

# 可用时间到 200 V
def time_to_200(vtrip, P, C=C, E_tail=E_tail):
    return (200**2 - vtrip**2) * C / 2 / P - E_tail / P

# 20 W 条件, 高端触发, 延迟 100us
rows = []
for name, before, after in [('U10', u10_before, u10_after), ('U22', u22_before, u22_after)]:
    for label, vals in [('before', before), ('after', after)]:
        nom, lo, hi = vals
        for P in (5, 12.72, 20, 40):
            for delay_us in (0, 10, 18, 30, 50, 80, 100, 200, 500):
                t = delay_us * 1e-6
                pk = peak(hi, P, t)
                avail = time_to_200(hi, P)
                rows.append({
                    'channel': name, 'state': label, 'Vtrip_nom': round(nom, 3),
                    'Vtrip_lo': round(lo, 3), 'Vtrip_hi': round(hi, 3),
                    'P_W': P, 'delay_us': delay_us,
                    'peak_V': round(pk, 3), 'time_avail_us': round(avail * 1e6, 2),
                    'within_200V': pk <= 200.0,
                })

with (D / 'T1.csv').open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

# ---------- 6. ngspice 模型与运行 ----------
spice_dir = D / 'evidence' / 'T1'
spice_dir.mkdir(parents=True, exist_ok=True)

def make_spice(vtrip, delay_us, P, fname):
    # 行为模型: 20W 故障源向母线充电, 延迟后锁存, 10us 能量脉冲
    net = f"""* RC008 T1 model: Vtrip={vtrip:.3f} V, delay={delay_us} us, P={P} W
Cbus bus 0 3.76u ic=173.8
Rleak bus 0 1e12
Bcmp a 0 V=(v(bus)>{vtrip:.6f})?1:0
Tdelay a 0 b 0 Z0=50 TD={delay_us}u
Rmatch b 0 50
Blatch 0 hold I=(v(b)>0.5 && v(hold)<1)?0.01:0
Chold hold 0 1n ic=0
Rhold hold 0 1e12
Bfault 0 bus I=(v(hold)<0.5)?{P}/max(v(bus),1):0
Btrig t 0 V=(v(hold)>0.5)?1:0
Tpacket t 0 done 0 Z0=50 TD=10u
Rpacket done 0 50
Btail 0 bus I=(v(hold)>0.5 && v(done)<0.5)?27.225/max(v(bus),1):0
.tran .2u 1.5m 0 .2u uic
.control
run
wrdata {fname} v(bus) v(a) v(b) v(hold)
quit
.endc
.end
"""
    return net

spice_results = []
cases = [
    ('u10_after_100us_20W', u10_after[2], 100, 20),
    ('u10_after_30us_20W', u10_after[2], 30, 20),
    ('u22_after_100us_20W', u22_after[2], 100, 20),
    ('u22_after_30us_20W', u22_after[2], 30, 20),
    ('u10_before_100us_20W', u10_before[2], 100, 20),
    ('u22_before_100us_20W', u22_before[2], 100, 20),
]
for name, vtrip, delay_us, P in cases:
    cir = spice_dir / f'{name}.cir'
    dat = spice_dir / f'{name}.dat'
    cir.write_text(make_spice(vtrip, delay_us, P, str(dat)), encoding='utf-8')
    try:
        r = subprocess.run(['ngspice', '-b', str(cir)], capture_output=True, text=True, timeout=120)
        ok = r.returncode == 0
        # 解析 dat 最大 bus 电压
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
        spice_results.append({'case': name, 'vtrip': round(vtrip, 3), 'delay_us': delay_us,
                              'P_W': P, 'rc': r.returncode, 'vmax': round(vmax, 3) if vmax else None,
                              'ok': ok})
    except Exception as e:
        spice_results.append({'case': name, 'vtrip': round(vtrip, 3), 'delay_us': delay_us,
                              'P_W': P, 'rc': -1, 'vmax': None, 'ok': False, 'err': str(e)})

with (D / 'evidence' / 'T1' / 'spice.csv').open('w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=['case', 'vtrip', 'delay_us', 'P_W', 'rc', 'vmax', 'ok'])
    w.writeheader()
    w.writerows(spice_results)

# ---------- 7. 写 T1.md ----------
md = f"""# T1 过压保护分压网络整改

**状态: 数字候选已改，制造/投板/EVT/高压上电全部 HOLD。**

## 变更
|位号|旧值|新值|旧料号|新料号|通道|
|---|---|---|---|---|---|
|R36|10k|10.2k|RT0603BRD0710KL|RT0603BRD0710K2L|U10 (TLV3011)|
|R59|3.16k|3.24k|RT0603BRD073K16L|RT0603BRD073K24L|U22 (TPS3700)|

仅改 R36/R59 下分压电阻，R33-R35/R56-R58 上分压 499k 不变，保持 HV 焊盘/爬电/保护链独立。
已同步修改 `cad/PWR/PWR.kicad_sch`、`cad/PWR/PWR.kicad_pcb`、`cad/PWR/BOM.csv`。

## 最坏条件 (Vref ±1%, 电阻 0.1%, Ib ±15 nA)
|通道|状态|名义 V|低端 V|高端 V|
|---|---|---|---|---|
|U10|改前|{u10_before[0]:.3f}|{u10_before[1]:.3f}|{u10_before[2]:.3f}|
|U10|改后|{u10_after[0]:.3f}|{u10_after[1]:.3f}|{u10_after[2]:.3f}|
|U22|改前|{u22_before[0]:.3f}|{u22_before[1]:.3f}|{u22_before[2]:.3f}|
|U22|改后|{u22_after[0]:.3f}|{u22_after[1]:.3f}|{u22_after[2]:.3f}|

正常输出 173.8 V 时分压: U10={norm_u10:.4f} V (裕量 {margin_u10*1000:.1f} mV), U22={norm_u22:.4f} V (裕量 {margin_u22*1000:.1f} mV)。

## 能量边界 (C=3.76uF, E_tail=0.27225mJ)
Vpk = sqrt(Vtrip^2 + 2*(P*t + E_tail)/C)。详见 T1.csv。
20 W 条件、高端触发、100 us 延迟:
- U10 改后峰值 {peak(u10_after[2], 20, 100e-6):.3f} V
- U22 改后峰值 {peak(u22_after[2], 20, 100e-6):.3f} V

## ngspice 验证
见 evidence/T1/spice.csv 与 .cir/.dat。同工况 20 W、延迟 100us/30us。

## 假设与未知
- Vref 容差 ±1%、Ib ±15 nA 为假设，需数据手册确认。
- 未含寿命漂移、污染漏电、板上噪声、动态误差。
- 延迟 100us 为条件情景，非保证上限。
- 200 V 为工程筛查线，非安全限值。
"""
(D / 'T1.md').write_text(md, encoding='utf-8')

# ---------- 8. 保存自身 ----------
self_src = pathlib.Path(__file__).read_text(encoding='utf-8') if '__file__' in globals() else ''
if self_src:
    (TOOLS / 'step20_t1.py').write_text(self_src, encoding='utf-8')

# ---------- 9. 打印精简决策包 ----------
print('=== RC008 T1 决策包 ===')
print(f'D={D}')
print(f'sch={sch_path} changed={sch_changed}')
print(f'pcb={pcb_path} changed={pcb_changed}')
print(f'bom={bom_path} changed={list(bom_changed.keys())}')
print(f'U10 before nom/lo/hi = {u10_before[0]:.2f}/{u10_before[1]:.2f}/{u10_before[2]:.2f}')
print(f'U10 after  nom/lo/hi = {u10_after[0]:.2f}/{u10_after[1]:.2f}/{u10_after[2]:.2f}')
print(f'U22 before nom/lo/hi = {u22_before[0]:.2f}/{u22_before[1]:.2f}/{u22_before[2]:.2f}')
print(f'U22 after  nom/lo/hi = {u22_after[0]:.2f}/{u22_after[1]:.2f}/{u22_after[2]:.2f}')
print(f'normal 173.8V: U10={norm_u10:.4f} margin={margin_u10*1000:.1f}mV; U22={norm_u22:.4f} margin={margin_u22*1000:.1f}mV')
print(f'20W 100us peak: U10={peak(u10_after[2],20,100e-6):.2f}V U22={peak(u22_after[2],20,100e-6):.2f}V')
print('spice:', [(s['case'], s['vmax'], s['ok']) for s in spice_results])
print(f'T1.md={D/"T1.md"} T1.csv={D/"T1.csv"}')
print(f'T2 47路径: {B}/evidence/R2/under2.csv (列: 见文件头)')
print('下一步: T2 52 HV网47公差敏感逐条处置; T5 低线启动超时')
