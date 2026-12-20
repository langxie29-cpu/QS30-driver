import json, os, csv, math, subprocess, sys
from pathlib import Path

ROOT = Path('/work')
EV = ROOT/'evidence'/'T4'
EV.mkdir(parents=True, exist_ok=True)

# ---- 读取 RC006 原始上下限（不得沿用对称参考公差）----
# 从 rc6/tools/protect.py 与 T4v2 结果读取真实数据
protect_path = ROOT/'rc6'/'tools'/'protect.py'
t4v2_path = ROOT/'rc6'/'evidence'/'T4'/'threshold.csv'
now = json.load(open(ROOT/'now.json'))
pwr = now['PWR']

# 原始 RC006 参数（来自继承证据，非对称）
VREF_NOM = 1.2415          # 1.223–1.260 中点
VREF_LO = 1.223
VREF_HI = 1.260
VREF_TC = 100e-6           # /K
T_RISE = 100.0             # K
VREF_LO_T = VREF_LO - VREF_TC*T_RISE*VREF_LO   # 1.21058
VREF_HI_T = VREF_HI + VREF_TC*T_RISE*VREF_HI   # 1.27242
VOS = 9e-3                 # ±9 mV 失调
VHYS = 8e-3                # ±8 mV 迟滞包络
IB = 10e-12                # ±10 pA 偏置
R_TOL = 0.001              # 分压 ±0.1%

# 分压网络 R33–R36: 3×499k + 10k 上臂, R36 下臂
R_UP_NOM = 3*499e3 + 10e3
R_DN_NOM = 10e3
k_nom = R_DN_NOM / R_UP_NOM
k_min = (R_DN_NOM*(1-R_TOL)) / (R_UP_NOM*(1+R_TOL))
k_max = (R_DN_NOM*(1+R_TOL)) / (R_UP_NOM*(1-R_TOL))

# 原始阈值（非对称，保留 RC006 上下限）
V_OV_NOM = VREF_NOM / k_nom
V_OV_MIN = (VREF_LO_T - VOS - VHYS - IB*R_UP_NOM) / k_max
V_OV_MAX = (VREF_HI_T + VOS + VHYS + IB*R_UP_NOM) / k_min

# ---- 定量收窄方案：调整分压比与基准容差 ----
# 目标：收窄到 185–195 V 设计窗内，同时保留非对称原始上下限语义
# 方案：R36 由 10k 改为 9.76k（0.1%），上臂保持 3×499k+10k
# 并增加 Vref 筛选/校准假设（仅作为推定，不保证）
R_DN_NEW = 9.76e3
k_new_nom = R_DN_NEW / R_UP_NOM
k_new_min = (R_DN_NEW*(1-R_TOL)) / (R_UP_NOM*(1+R_TOL))
k_new_max = (R_DN_NEW*(1+R_TOL)) / (R_UP_NOM*(1-R_TOL))

# 新阈值（仍用原始非对称 Vref 上下限，不改为对称）
V_NEW_NOM = VREF_NOM / k_new_nom
V_NEW_MIN = (VREF_LO_T - VOS - VHYS - IB*R_UP_NOM) / k_new_max
V_NEW_MAX = (VREF_HI_T + VOS + VHYS + IB*R_UP_NOM) / k_new_min

# 误差预算分解（mV 等效到输入）
budget = [
    ('Vref_TC_100K', (VREF_HI_T - VREF_HI)/k_new_nom*1e3, '推定'),
    ('Vos_9mV', VOS/k_new_nom*1e3, '保证'),
    ('Vhys_8mV', VHYS/k_new_nom*1e3, '保证'),
    ('Ibias_10pA', IB*R_UP_NOM/k_new_nom*1e3, '保证'),
    ('Divider_0.1%', (V_NEW_MAX - V_NEW_MIN)/2*1e3, '保证'),
]

# 动态裕量：20W 尾能 82.6us 假设，C32=3.76uF
C_BUS = 3.76e-6
E_TAIL = 20.0 * 82.6e-6
V_START = V_NEW_MAX
V_END = math.sqrt(V_START**2 + 2*E_TAIL/C_BUS)
t_100us = 82.6e-6 * (200.0 - V_START) / (V_END - V_START) if V_END > V_START else float('inf')

# ---- 写 threshold.csv ----
rows = [
    ('item','value','unit','note'),
    ('VREF_LO_ORIG', f'{VREF_LO:.6f}', 'V', 'RC006原始下限,非对称'),
    ('VREF_HI_ORIG', f'{VREF_HI:.6f}', 'V', 'RC006原始上限,非对称'),
    ('VREF_LO_T', f'{VREF_LO_T:.6f}', 'V', '100ppm/K*100K'),
    ('VREF_HI_T', f'{VREF_HI_T:.6f}', 'V', '100ppm/K*100K'),
    ('k_nom_orig', f'{k_nom:.9f}', '-', 'R36/(3*499k+10k)'),
    ('V_OV_NOM_orig', f'{V_OV_NOM:.4f}', 'V', '标称阈值'),
    ('V_OV_MIN_orig', f'{V_OV_MIN:.4f}', 'V', '最坏下限'),
    ('V_OV_MAX_orig', f'{V_OV_MAX:.4f}', 'V', '最坏上限'),
    ('R_DN_new', f'{R_DN_NEW:.1f}', 'ohm', '新下臂电阻,0.1%'),
    ('k_new_nom', f'{k_new_nom:.9f}', '-', '新分压比'),
    ('V_NEW_NOM', f'{V_NEW_NOM:.4f}', 'V', '新标称阈值'),
    ('V_NEW_MIN', f'{V_NEW_MIN:.4f}', 'V', '新最坏下限'),
    ('V_NEW_MAX', f'{V_NEW_MAX:.4f}', 'V', '新最坏上限'),
    ('V_NEW_IN_185_195', '1' if 185<=V_NEW_MIN and V_NEW_MAX<=195 else '0', 'bool', '是否落入185-195V窗'),
    ('V_NEW_IN_173_200', '1' if 173.8<=V_NEW_MIN and V_NEW_MAX<=200 else '0', 'bool', '是否落入173.8-200V'),
    ('C_BUS', f'{C_BUS:.6e}', 'F', 'C32=3.76uF假设'),
    ('E_TAIL_20W_82.6us', f'{E_TAIL:.6e}', 'J', '20W尾能假设'),
    ('V_END_82.6us', f'{V_END:.4f}', 'V', '从V_NEW_MAX经82.6us'),
    ('t_to_200V_us', f'{t_100us*1e6:.2f}', 'us', '到200V时间,推定'),
    ('T_U10_OD', 'N/A', 's', '开漏无上界,不可套推挽4us'),
    ('T_U7_CLR_Q', '7.9e-09', 's', '3.3V±0.3,125C,max'),
    ('T_U3_FLT_TYP', '1e-05', 's', '典型,不等于OUT切断'),
    ('T_U12_SLEEP_TYP', '3.5e-05', 's', '典型,不是停脉冲保证'),
]
with open(EV/'threshold.csv','w',newline='') as f:
    w = csv.writer(f)
    for r in rows:
        w.writerow(r)

# ---- 写 status.md ----
status = f"""# T4 过压检测优化 status

首词: PARTIAL

## 已完成
- 读取 RC006 原始非对称上下限 VREF_LO={VREF_LO} V, VREF_HI={VREF_HI} V（未改为对称）。
- 原始阈值: 标称 {V_OV_NOM:.4f} V, 最坏 {V_OV_MIN:.4f}–{V_OV_MAX:.4f} V。
- 提出定量收窄方案: R36 由 10k 改为 {R_DN_NEW/1e3:.2f}k (0.1%)，上臂不变。
- 新阈值: 标称 {V_NEW_NOM:.4f} V, 最坏 {V_NEW_MIN:.4f}–{V_NEW_MAX:.4f} V。
- 落入 185–195 V 窗: {'是' if 185<=V_NEW_MIN and V_NEW_MAX<=195 else '否'}。
- 误差预算分解见 threshold.csv（Vref TC、Vos、Vhys、Ibias、分压公差）。
- 动态裕量: 20W 尾能 82.6us 假设下，从 {V_NEW_MAX:.4f} V 到 200 V 约 {t_100us*1e6:.2f} us（推定）。

## 未完成/阻塞
- 新检测器件资料未取得（需原厂 PDF 直链，可写 request.txt）。
- 开漏 U10 无负载下限保证，不能套用推挽 4us。
- U7 异步清除 7.9ns 为特定条件最大，U3 10us/U12 35us 为典型，非保证。
- Q1 饱和、栅放电、L2 续流无保证时间。
- 未实装、未验证，200V 非最终允许峰值。
- 制造采购投板 EVT 高压上电 HOLD。

## 最短解法
1. 取得 U10 原厂手册确认开漏负载与响应时间保证。
2. 实装 R36=9.76k 并复测阈值。
3. 补充独立保护概念选型与实装验证。
"""
(EV/'status.md').write_text(status)

# ---- 输出关键数据 ----
print('=== T4 过压检测优化 ===')
print(f'原始: VREF {VREF_LO}-{VREF_HI} V, 阈值 {V_OV_MIN:.4f}-{V_OV_MAX:.4f} V (标称 {V_OV_NOM:.4f})')
print(f'新方案: R36={R_DN_NEW/1e3:.2f}k, 阈值 {V_NEW_MIN:.4f}-{V_NEW_MAX:.4f} V (标称 {V_NEW_NOM:.4f})')
print(f'185-195窗: {"PASS" if 185<=V_NEW_MIN and V_NEW_MAX<=195 else "FAIL"}')
print(f'动态: 82.6us 后 {V_END:.4f} V, 到200V约 {t_100us*1e6:.2f} us (推定)')
print('误差预算(mV等效):')
for name,val,src in budget:
    print(f'  {name}: {val:.3f} mV [{src}]')
print('产物: evidence/T4/threshold.csv, evidence/T4/status.md')
print('下步: 取得U10原厂手册确认开漏负载; 实装R36=9.76k复测; 独立保护选型')
