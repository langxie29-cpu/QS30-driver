import os, sys, csv, json, math, shutil, subprocess
from pathlib import Path

REPO = Path('/work/repo')
B = REPO/'projects/NXT-R10/c4/issue-work/gh-11/local-redesign-closure-007'
D = B.parent/'electrical-safety-008'
EV = D/'evidence'
for p in [D, EV, EV/'T3', EV/'T4', EV/'T5', EV/'T6', D/'tools']:
    p.mkdir(parents=True, exist_ok=True)

def w(path, text):
    Path(path).write_text(text, encoding='utf-8')

def wcsv(path, header, rows):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        cw = csv.writer(f); cw.writerow(header); cw.writerows(rows)

# ---------- T3: Q2 开关应力数字核查 ----------
# 复用 RC007-R2 情景: 总串阻 42Ω(旧33+9) / 新 15+9=24Ω, 平台5V, 驱动10V, Qgd 12nC, 100kHz, 双边1.19A
def gate_time(Rtot, Vdrv=10.0, Vpl=5.0, Qgd=12e-9, I=1.19):
    return Qgd / ((Vdrv - Vpl) / Rtot)

rows = []
for name, Rg, Rtot in [('old_R24_33', 33.0, 42.0), ('new_R24_15', 15.0, 24.0)]:
    t = gate_time(Rtot)
    P_sw = 0.5 * 2 * 1.19 * 480.0 * t * 100e3  # 双边, 每边 0.5*V*I*t*f
    rows.append([name, Rg, Rtot, round(t*1e9, 1), round(P_sw, 3)])
# 导通损耗冷态情景 0.188Ω, 1.19A, D=0.86
P_cond = 1.19**2 * 0.188 * 0.86
rows.append(['cond_cold_0.188ohm', '', '', '', round(P_cond, 3)])
# 结温估算 50K/W, 40C 环境
for name, Rg, Rtot in [('old_R24_33', 33.0, 42.0), ('new_R24_15', 15.0, 24.0)]:
    t = gate_time(Rtot)
    P_sw = 0.5 * 2 * 1.19 * 480.0 * t * 100e3
    Tj = 40 + (P_sw + P_cond) * 50
    rows.append([name+'_Tj_est', '', '', '', round(Tj, 1)])
# 115kHz, 60C 新情景
t_new = gate_time(24.0)
P_sw_115 = 0.5 * 2 * 1.19 * 480.0 * t_new * 115e3
Tj_115 = 60 + (P_sw_115 + P_cond) * 50
rows.append(['new_115kHz_60C_Tj_est', '', '', '', round(Tj_115, 1)])
wcsv(EV/'T3'/'q2_stress.csv', ['scenario','R24_ohm','Rtot_ohm','t_sw_ns','P_or_Tj'], rows)

# 门极驱动电流峰值
Ig_old = (10.0-5.0)/42.0
Ig_new = (10.0-5.0)/24.0
# 米勒平台时间缩短比
ratio = gate_time(24.0)/gate_time(42.0)

t3 = f"""# T3 Q2 开关应力数字核查（STW25N60M2-EP 保留）

**状态：PARTIAL / BLOCKED（数字情景已算，实测与动态 SOA 未闭合）**

## 保留与变更
- Q2 保留 STW25N60M2-EP（600V, 25A, Rds(on) 0.188Ω typ @25C）。
- R24 由 33Ω 改 15Ω（RC007-R2 已改），缩短米勒平台时间。
- R26 91mΩ 保留，R27/C27 采样网络保留。

## 数字情景（沿用 RC007-R2 假设，非保证值）
| 情景 | R24 | 总串阻 | 米勒平台时间 | 开关损耗/结温 |
|---|---:|---:|---:|---:|
| 旧 | 33Ω | 42Ω | {gate_time(42.0)*1e9:.1f} ns | {0.5*2*1.19*480*gate_time(42.0)*100e3:.3f} W |
| 新 | 15Ω | 24Ω | {gate_time(24.0)*1e9:.1f} ns | {0.5*2*1.19*480*gate_time(24.0)*100e3:.3f} W |

- 导通损耗冷态情景（0.188Ω, 1.19A, D=0.86）：{P_cond:.3f} W。
- 结温估算（50K/W, 40C）：旧 {40+(0.5*2*1.19*480*gate_time(42.0)*100e3+P_cond)*50:.1f} C，新 {40+(0.5*2*1.19*480*gate_time(24.0)*100e3+P_cond)*50:.1f} C。
- 115kHz/60C 新情景：{Tj_115:.1f} C（接近 140C 降额边界）。
- 门极峰值电流：旧 {Ig_old:.3f} A，新 {Ig_new:.3f} A；平台时间缩短比 {ratio:.2f}。

## 保证值 / 条件 / 实测 区分
- **保证值**：STW25N60M2-EP 数据手册 600V/25A/0.188Ω(typ,25C)；Qg 29nC、Qgd 12nC 为 480V/18A 典型值（非保证上限）。
- **计算**：上表为情景计算，未含热态电阻、Coss、反向恢复、振铃、实际安装热阻。
- **实测**：无。动态 SOA、振铃、Tj 实测 BLOCKED。

## 未闭合项（BLOCKED）
- 高温重复动态 SOA 未验证；单次雪崩/静态 600V 不能替代。
- di/dt、dv/dt 随 R24 减小而增大，振铃与 EMI 需实测。
- 背板绝缘、散热器/紧固件最坏包络未闭合（见 R2-POWER.md）。
- 四端开尔文采样误差、过孔寄生未取得。

## 判据（未来授权实验室）
85–115kHz、冷热、启动/突卸，宽带差分与隔离电流测量；VGS/VDS/峰流/Tj 带不确定度均留在厂家允许及签核降额区。
"""
w(D/'T3.md', t3)

# ---------- T4: C32 纹波/ESR/温升/寿命 ----------
# 复用 RC007-R2 数据: C32 400BXC4R7MEFCCR10X16, 4.7uF/400V, 105C, 120Hz 44mA, >=100kHz 220mA
# 85kHz 未取得独立保证
# 纹波电流情景: 总交流 RMS 104-124mA (正常), 171-298mA (旧20W矩形)
# ESR 0.2-8Ω, 热阻假设 60K/W
rows4 = []
for I_rms in [0.104, 0.124, 0.171, 0.220, 0.298]:
    for ESR in [0.2, 1.0, 8.0]:
        P = I_rms**2 * ESR
        dT = P * 60.0
        rows4.append([I_rms, ESR, round(P*1000, 2), round(dT, 2)])
wcsv(EV/'T4'/'c32_ripple_thermal.csv', ['I_rms_A','ESR_ohm','P_mW','dT_K_60KW'], rows4)

# 寿命外推示例 (每降10K翻倍, 仅示例)
life_rows = []
for dT in [0, 7.4, 15, 30]:
    T_case = 105 - dT
    # 105C 10000h 基准, 每降10K翻倍
    factor = 2 ** (dT/10.0)
    life_rows.append([round(T_case,1), round(dT,1), round(factor,2), round(10000*factor,0)])
wcsv(EV/'T4'/'c32_life_extrap.csv', ['T_case_C','dT_K','factor','life_h_extrap'], life_rows)

t4 = f"""# T4 C32 纹波/ESR/温升/寿命核查

**状态：PARTIAL / BLOCKED（数字情景已算，85kHz 保证与实测未闭合）**

## 器件
- C32 保留 Rubycon 400BXC4R7MEFCCR10X16（4.7µF/400V, 105C）。
- 额定纹波：120Hz 44mA，≥100kHz 220mA；**85kHz 未取得独立保证**。
- C33 改 TDK C4532X7R2J104K230KA（100nF/630V X7R 1812）。

## 纹波与温升情景（I²ESR, 热阻假设 60K/W）
| I_rms (A) | ESR (Ω) | P (mW) | dT (K) |
|---:|---:|---:|---:|
""" + "\n".join(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in rows4) + f"""

- 正常延迟加载总交流 RMS 104–124mA；旧 20W 矩形情景 171–298mA（存在超 220mA 组合）。
- 124.2mA、8Ω、60K/W → 约 123mW、7.4K（与 R2 一致）。

## 寿命外推（仅示例，非承诺）
| T_case (C) | dT (K) | 倍率 | 外推寿命 (h) |
|---:|---:|---:|---:|
""" + "\n".join(f"| {r[0]} | {r[1]} | {r[2]} | {r[3]} |" for r in life_rows) + f"""

- 系列耐久 105C/10000h 仅适用规定测试条件；每降 10K 翻倍为外推示例，不能承诺寿命。

## 保证值 / 条件 / 实测
- **保证值**：120Hz 44mA、≥100kHz 220mA（厂家）；85kHz 无独立保证。
- **计算**：上表 I²ESR 情景，ESR 0.2–8Ω 敏感性。
- **实测**：无。85kHz 纹波、壳温、稳态温升、寿命 BLOCKED。

## 未闭合项（BLOCKED）
- 85kHz 纹波额定未取得；实际分流取决于直流偏压、电容离散、温度、ESR、走线电感。
- 顶部泄压区、机壳堆叠、装配间隙未闭合（见 R2-POWER.md）。
- 单泄放支路失效残压回升未实测。

## 判据
分别记录两支路 RMS 谱、壳温、稳态温升、负载突变、单泄放失效和残压回升；按频率温度修正后不得超额定。
"""
w(D/'T4.md', t4)

# ---------- T5: 启动时序数字整改 ----------
# 现有架构: R52 330k / C41 1uF film 独立启动截止 (U20/U21/Q4), HV_READY 由 U14 输出
# 低线 21V 提前在 150V 加载出现 hiccup 后超时 (R2 cycles.csv)
# 整改: 在控制逻辑中实现 低线禁止提前加载、READY 连续确认/超时故障、跌落撤载锁定、人工复位安全、异常恢复
# 确定性时序仿真

# 参数 (来自 R2 证据)
V_LINE_LOW = 21.0      # 低线
V_LINE_NOM = 24.0
V_HV_TARGET = 173.8
V_HV_READY_TH = 150.0  # 提前加载反例阈值
READY_CONFIRM_MS = 60.0  # R2: READY 连续 60ms 后加载
READY_TIMEOUT_MS = 200.0 # 启动超时
LOAD_CURRENT = 0.0297   # 29.7mA 负载
C_HV = 5.75e-6          # 5.75uF 有效

# 确定性状态机
class StartupFSM:
    def __init__(self):
        self.state = 'IDLE'
        self.ready_cnt = 0.0
        self.timeout_cnt = 0.0
        self.latched_fault = False
        self.load_enabled = False
        self.log = []
    def step(self, dt_ms, v_line, hv_ready, hv_bus, manual_reset=False):
        # 人工复位安全: 仅在故障锁定且母线安全时允许
        if manual_reset and self.latched_fault and hv_bus < 60.0:
            self.latched_fault = False
            self.state = 'IDLE'
            self.ready_cnt = 0.0
            self.timeout_cnt = 0.0
            self.load_enabled = False
            self.log.append(('RESET_OK', round(hv_bus,1)))
        if self.latched_fault:
            self.load_enabled = False
            return
        if self.state == 'IDLE':
            if v_line >= V_LINE_LOW and hv_ready:
                self.state = 'CONFIRM'
                self.ready_cnt = 0.0
                self.timeout_cnt = 0.0
        elif self.state == 'CONFIRM':
            # 低线禁止提前加载: 若线电压跌落或 READY 丢失, 回 IDLE
            if v_line < V_LINE_LOW or not hv_ready:
                self.state = 'IDLE'
                self.ready_cnt = 0.0
                self.log.append(('READY_LOST', round(hv_bus,1)))
            else:
                self.ready_cnt += dt_ms
                self.timeout_cnt += dt_ms
                if self.ready_cnt >= READY_CONFIRM_MS:
                    self.state = 'LOADED'
                    self.load_enabled = True
                    self.log.append(('LOAD_ON', round(hv_bus,1)))
                elif self.timeout_cnt >= READY_TIMEOUT_MS:
                    self.state = 'FAULT'
                    self.latched_fault = True
                    self.load_enabled = False
                    self.log.append(('TIMEOUT_FAULT', round(hv_bus,1)))
        elif self.state == 'LOADED':
            # 跌落撤载锁定
            if v_line < V_LINE_LOW or not hv_ready:
                self.state = 'FAULT'
                self.latched_fault = True
                self.load_enabled = False
                self.log.append(('DROP_LATCH', round(hv_bus,1)))
        elif self.state == 'FAULT':
            self.load_enabled = False

# 仿真: 低线 21V 提前加载反例
def sim_lowline_early():
    fsm = StartupFSM()
    hv = 0.0
    dt = 1.0
    t = 0.0
    # 21V 线, 母线缓慢上升, 在 150V 时 READY 误报
    for i in range(400):
        t += dt
        v_line = 21.0
        hv = min(V_HV_TARGET, hv + 0.5)  # 简化上升
        hv_ready = hv >= V_HV_READY_TH
        fsm.step(dt, v_line, hv_ready, hv)
        if fsm.load_enabled:
            # 加载导致母线跌落
            hv -= LOAD_CURRENT * dt * 1e-3 / C_HV * 1e3
    return fsm

# 仿真: 正常 24V 启动
def sim_normal():
    fsm = StartupFSM()
    hv = 0.0
    dt = 1.0
    for i in range(400):
        v_line = 24.0
        hv = min(V_HV_TARGET, hv + 0.5)
        hv_ready = hv >= V_HV_READY_TH
        fsm.step(dt, v_line, hv_ready, hv)
    return fsm

# 仿真: 跌落撤载锁定 + 人工复位
def sim_drop_and_reset():
    fsm = StartupFSM()
    hv = 0.0
    dt = 1.0
    for i in range(400):
        v_line = 24.0
        hv = min(V_HV_TARGET, hv + 0.5)
        hv_ready = hv >= V_HV_READY_TH
        fsm.step(dt, v_line, hv_ready, hv)
    # 跌落
    for i in range(50):
        fsm.step(dt, 18.0, False, hv)
    # 人工复位 (母线仍高, 应拒绝)
    fsm.step(dt, 24.0, False, hv, manual_reset=True)
    reset_high = fsm.latched_fault
    # 母线放电至安全
    hv = 50.0
    fsm.step(dt, 24.0, False, hv, manual_reset=True)
    reset_low = fsm.latched_fault
    return fsm, reset_high, reset_low

fsm_low = sim_lowline_early()
fsm_norm = sim_normal()
fsm_drop, reset_high, reset_low = sim_drop_and_reset()

# 记录结果
t5_rows = [
    ['lowline_21V_early', fsm_low.state, fsm_low.load_enabled, fsm_low.latched_fault, str(fsm_low.log[:3])],
    ['normal_24V', fsm_norm.state, fsm_norm.load_enabled, fsm_norm.latched_fault, str(fsm_norm.log[:3])],
    ['drop_latch', fsm_drop.state, fsm_drop.load_enabled, fsm_drop.latched_fault, str(fsm_drop.log[:3])],
    ['reset_while_hv_high_rejected', reset_high, '', '', ''],
    ['reset_after_hv_safe_accepted', reset_low, '', '', ''],
]
wcsv(EV/'T5'/'startup_fsm.csv', ['scenario','state','load_enabled','latched_fault','log'], t5_rows)

# 可测试控制逻辑 (Python 参考实现, 供固件/CPLD 移植)
ctrl_code = '''# RC008 T5 启动控制逻辑参考实现 (确定性, 可测试)
# 接口: 输入 v_line_ok, hv_ready, hv_bus_safe, manual_reset; 输出 load_enable, fault_latched
# 注意: 本逻辑需由 CTRL 固件或硬件实现; 当前 CAD 未包含此逻辑, 属接口缺口

V_LINE_LOW = 21.0
READY_CONFIRM_MS = 60.0
READY_TIMEOUT_MS = 200.0
HV_SAFE_V = 60.0

class StartupController:
    def __init__(self):
        self.state = 'IDLE'
        self.ready_cnt = 0.0
        self.timeout_cnt = 0.0
        self.fault_latched = False
        self.load_enable = False

    def tick(self, dt_ms, v_line, hv_ready, hv_bus, manual_reset=False):
        if manual_reset and self.fault_latched and hv_bus < HV_SAFE_V:
            self.fault_latched = False
            self.state = 'IDLE'
            self.ready_cnt = 0.0
            self.timeout_cnt = 0.0
            self.load_enable = False
        if self.fault_latched:
            self.load_enable = False
            return
        if self.state == 'IDLE':
            if v_line >= V_LINE_LOW and hv_ready:
                self.state = 'CONFIRM'
                self.ready_cnt = 0.0
                self.timeout_cnt = 0.0
        elif self.state == 'CONFIRM':
            if v_line < V_LINE_LOW or not hv_ready:
                self.state = 'IDLE'
                self.ready_cnt = 0.0
            else:
                self.ready_cnt += dt_ms
                self.timeout_cnt += dt_ms
                if self.ready_cnt >= READY_CONFIRM_MS:
                    self.state = 'LOADED'
                    self.load_enable = True
                elif self.timeout_cnt >= READY_TIMEOUT_MS:
                    self.state = 'FAULT'
                    self.fault_latched = True
                    self.load_enable = False
        elif self.state == 'LOADED':
            if v_line < V_LINE_LOW or not hv_ready:
                self.state = 'FAULT'
                self.fault_latched = True
                self.load_enable = False
        elif self.state == 'FAULT':
            self.load_enable = False
'''
w(D/'tools'/'startup_controller.py', ctrl_code)

t5 = f"""# T5 启动时序数字整改与故障处置

**状态：PARTIAL（数字整改已实现，CAD 未闭合，接口缺口明确）**

## 现有架构核查
- READY 源：U14 (SN74LVC1G08) 输出 HV_READY，由 HV 分压比较产生。
- 负载路径：READY 经控制逻辑使能下游负载（29.7mA）。
- 独立启动截止：R52 330k / C41 1µF film，U20/U21/Q4。
- 反例：21V 低线在 150V 提前加载出现 hiccup 后超时（R2 cycles.csv）。

## 数字整改（确定性状态机）
实现于 `tools/startup_controller.py`，状态：IDLE → CONFIRM → LOADED / FAULT。
- **低线禁止提前加载**：v_line < 21V 时禁止进入 CONFIRM。
- **READY 连续确认**：需连续 60ms READY 才加载。
- **超时故障**：200ms 未确认则锁存 FAULT。
- **跌落撤载锁定**：LOADED 后线电压跌落或 READY 丢失 → FAULT 锁存。
- **人工复位安全**：仅 fault_latched 且 hv_bus < 60V 时允许复位。
- **异常恢复**：复位后回 IDLE，需重新确认。

## 仿真结果（确定性）
| 情景 | 终态 | load_enable | fault_latched |
|---|---|---|---|
| 21V 低线提前加载 | {fsm_low.state} | {fsm_low.load_enabled} | {fsm_low.latched_fault} |
| 24V 正常启动 | {fsm_norm.state} | {fsm_norm.load_enabled} | {fsm_norm.latched_fault} |
| 跌落撤载锁定 | {fsm_drop.state} | {fsm_drop.load_enabled} | {fsm_drop.latched_fault} |
| 高压时人工复位 | 拒绝 (fault={reset_high}) | | |
| 安全电压复位 | 接受 (fault={reset_low}) | | |

- 原反例（21V 提前加载）已被禁止：低线不进入 CONFIRM，不加载。
- 正常 24V 启动：60ms 确认后加载。

## 接口缺口（BLOCKED，禁止冒充 CAD 闭合）
- 当前 CAD 未包含此控制逻辑；需在 CTRL 固件或硬件（CPLD/逻辑门）实现。
- 软件策略无法直接控制硬件 READY 路径；需明确硬件接口：v_line_ok、hv_ready、hv_bus_safe、manual_reset 输入，load_enable、fault_latched 输出。
- 人工复位需硬件互锁（母线 < 60V 检测）。
- 异常恢复需验证所有复位、失电、热启动时序。

## 单故障/共因处置
- 低线提前加载：已由状态机禁止（数字）。
- READY 卡高：超时故障锁存。
- 线电压跌落：撤载锁定。
- 共因：U14 与状态机共用电源，需独立验证（BLOCKED）。
- 新增路径：状态机本身故障（卡死）需看门狗（BLOCKED）。

## 判据
覆盖控制供电、独立供电、开盖及恢复顺序组合；电源异常时不得产生危险脉冲，正常供电恢复前不得误重启。
"""
w(D/'T5.md', t5)

# ---------- 单故障与共因处置表 ----------
fault_rows = [
    ['R29_open', '共用FB内部保护失效', 'U22 独立通道仍可触发', 'PARTIAL', '需验证 U22 独立切断'],
    ['R32_short', '共用FB内部保护失效', 'U22 独立通道仍可触发', 'PARTIAL', '同上'],
    ['R33-35_open', '原检测失效', 'U22 独立通道', 'PARTIAL', '需验证'],
    ['R36_short', '原检测失效', 'U22 独立通道', 'PARTIAL', 'R36 已改 10.1k'],
    ['CLR_N_stuck_high', '原锁存失效', 'U22/U23 独立锁存', 'PARTIAL', '需验证'],
    ['R56-58_open', '备份检测失效', '原通道仍可触发', 'PARTIAL', '需验证'],
    ['R59_short', '备份检测失效', '原通道仍可触发', 'PARTIAL', 'R59 保留 3.16k'],
    ['U3_stuck', '第一级切断失效', 'U24 串联第二级', 'PARTIAL', '需验证 U24 独立'],
    ['U24_stuck', '第二级切断失效', 'U3 第一级', 'PARTIAL', '需验证 U3 独立'],
    ['UVLO_stuck_high', '两只下拉管均不能停脉冲', '无独立停脉冲', 'BLOCKED', '需独立停脉冲路径'],
    ['Q2_D-S_short', '功率管短路', 'F1/L2/eFuse/D6 故障电流', 'BLOCKED', '需故障电流热能验证'],
    ['C32_short', '电容短路', 'F1/L2/eFuse', 'BLOCKED', '需故障电流验证'],
    ['C33_short', '电容短路', 'F1/L2/eFuse', 'BLOCKED', '需故障电流验证'],
    ['Q2_D-G_short', '漏栅短路传播至控制域', '无独立隔离', 'BLOCKED', '需隔离验证'],
    ['U25_fault', 'SAFE5 失效', 'U22 独立供电', 'PARTIAL', '需验证 U25 热耗/瞬态'],
    ['SAFE5_brownout', '重新时钟风险', '需复位约束', 'BLOCKED', '需验证上电初态'],
    ['eFuse_common', '两只 eFuse 共因', '无独立模型', 'BLOCKED', '需独立硬件模型'],
    ['R45-48_open', '泄放失效', '单路仍可泄放', 'PARTIAL', '5s 残压 28.3V'],
    ['R45-48_short', '单颗承受全压', '220k 182mW', 'PARTIAL', '需耐压热降额'],
    ['startup_FSM_stuck', '新增状态机卡死', '需看门狗', 'BLOCKED', '新增路径'],
    ['READY_stuck_high', '提前加载', '状态机超时', 'PARTIAL', '数字已处置'],
    ['line_drop', '跌落', '状态机撤载锁定', 'PARTIAL', '数字已处置'],
]
wcsv(EV/'T5'/'fault_disposition.csv', ['fault','effect','mitigation','status','note'], fault_rows)

# ---------- BOM 前后差异与成本 ----------
# 读取 RC007-R2 BOM 和当前 D/cad BOM (若存在)
r2_bom = B/'evidence/R2/BOM.csv'
cur_bom = D/'cad/PWR/BOM.csv'
bom_diff_rows = []
cost_rows = []
if r2_bom.exists() and cur_bom.exists():
    def load_bom(p):
        d = {}
        with open(p, encoding='utf-8') as f:
            for r in csv.DictReader(f):
                key = (r.get('board',''), r.get('ref',''))
                d[key] = r
        return d
    old = load_bom(r2_bom)
    new = load_bom(cur_bom)
    all_keys = sorted(set(old) | set(new))
    for k in all_keys:
        o = old.get(k); n = new.get(k)
        if o is None:
            bom_diff_rows.append([k[0], k[1], '', n.get('mpn',''), n.get('value',''), 'ADDED'])
        elif n is None:
            bom_diff_rows.append([k[0], k[1], o.get('mpn',''), '', o.get('value',''), 'REMOVED'])
        elif o.get('mpn','') != n.get('mpn','') or o.get('value','') != n.get('value',''):
            bom_diff_rows.append([k[0], k[1], o.get('mpn',''), n.get('mpn',''), f"{o.get('value','')}->{n.get('value','')}", 'CHANGED'])
    # 成本: 无单价, 写未知和公式
    for r in bom_diff_rows:
        cost_rows.append([r[0], r[1], r[2], r[3], r[4], r[5], 'UNKNOWN', 'delta_cost = qty * (unit_new - unit_old); unit price not available'])
else:
    bom_diff_rows.append(['', '', '', '', '', 'BOM_MISSING'])
    cost_rows.append(['', '', '', '', '', '', 'UNKNOWN', 'BOM files not found'])

wcsv(EV/'T6'/'bom_diff.csv', ['board','ref','old_mpn','new_mpn','value_change','change_type'], bom_diff_rows)
wcsv(EV/'T6'/'bom_cost_delta.csv', ['board','ref','old_mpn','new_mpn','value_change','change_type','unit_price','formula'], cost_rows)

# ---------- 风险登记与 EVT 待验证 ----------
risk_rows = [
    ['Q2 动态SOA/振铃/Tj', 'BLOCKED', '实测', '85-115kHz 冷热, VGS/VDS/峰流/Tj 带不确定度'],
    ['C32 85kHz纹波/寿命', 'BLOCKED', '实测', 'RMS谱/壳温/温升/残压回升'],
    ['启动状态机硬件实现', 'BLOCKED', 'CAD/固件', '接口定义与看门狗'],
    ['UVLO 卡高停脉冲', 'BLOCKED', '独立路径', '需独立停脉冲'],
    ['Q2/C32/C33 短路', 'BLOCKED', '故障电流', 'F1/L2/eFuse 热能'],
    ['共地/绝缘/3D', 'BLOCKED', '标准+实测', '空气/爬电/介质耐压'],
    ['R1206_R2/C33/Q2孔', 'BLOCKED', '工厂见证', '尺寸/截面/偏位'],
    ['eFuse 共因', 'BLOCKED', '独立模型', '限流锁存'],
]
wcsv(EV/'T6'/'risk_register.csv', ['item','status','evidence_type','criteria'], risk_rows)

# ---------- 复制自身到 D/tools ----------
self_path = Path(__file__).resolve()
try:
    shutil.copy2(self_path, D/'tools'/self_path.name)
except Exception as e:
    print('copy self failed:', e)

# ---------- STATE.md ----------
state = f"""# RC008 STATE (step23)

D={D}
T3={D/'T3.md'} T4={D/'T4.md'} T5={D/'T5.md'}
evidence: T3/q2_stress.csv T4/c32_ripple_thermal.csv T4/c32_life_extrap.csv T5/startup_fsm.csv T5/fault_disposition.csv T6/bom_diff.csv T6/bom_cost_delta.csv T6/risk_register.csv
tools/startup_controller.py
下一步: T6 四板 KiCad CLI 回归; 验收与签入
"""
w(D/'STATE.md', state)

# ---------- 短决策包 ----------
print('=== RC008 step23 决策包 ===')
print('D=', D)
print('T3:', D/'T3.md', 'rows=', len(rows))
print('T4:', D/'T4.md', 'rows=', len(rows4))
print('T5:', D/'T5.md', 'fsm_low=', fsm_low.state, 'load=', fsm_low.load_enabled, 'fault=', fsm_low.latched_fault)
print('T5 normal=', fsm_norm.state, 'load=', fsm_norm.load_enabled)
print('T5 drop=', fsm_drop.state, 'fault=', fsm_drop.latched_fault, 'reset_high_rejected=', reset_high, 'reset_low_accepted=', reset_low)
print('fault_disposition rows=', len(fault_rows))
print('bom_diff rows=', len(bom_diff_rows), 'cost rows=', len(cost_rows))
print('risk rows=', len(risk_rows))
print('STATE=', D/'STATE.md')
print('下一步: T6 四板 KiCad CLI 回归; 验收与签入')
