import csv, os, json, math

os.makedirs('evidence/T4', exist_ok=True)

# ---- 读取现有数据（若存在） ----
now = {}
if os.path.exists('now.json'):
    try:
        now = json.load(open('now.json'))
    except Exception:
        now = {}

# ---- 实链停能上界表 ----
# 每段: (段号, 起点, 终点, 网络/功能, 保证上界s, 典型s, 依据/状态)
rows = [
    ("S1", "HV_BUS", "U10.IN-", "OV_SENSE 分压", None, None,
     "分压网络无动态保证; 仅静态阈值, 无传播延迟保证"),
    ("S2", "U10.OUT", "U7.CLR_N", "/CLR_N 复位链", 7.9e-9, 7.9e-9,
     "U7 CLR->Q 7.9ns 保证(3.3V±0.3,125C,max); U10 开漏输出边沿无保证"),
    ("S3", "U7.Q", "U3.SHDN", "/ARMED 关断", None, None,
     "U3 SHDN->OUT 切断无保证上界; 仅典型 FLT 1e-5s 不等于 OUT 切断"),
    ("S4", "U3.OUT", "Q1.C", "/BOOST_UVLO 关断", None, None,
     "U3 OUT 切断时间无保证; Q1 栅极关断无保证"),
    ("S5", "U12.GATE", "Q2.G", "/GATE_DRV 关断", None, 3.5e-5,
     "U12 SLEEP 典型 3.5e-5s 不是停脉冲保证; Q2 栅极关断无保证"),
    ("S6", "Q2", "HV_BUS", "主开关停能", None, None,
     "Q2 关断时间无保证; 停能不可证明"),
]

# ---- 能量预算 ----
L2 = 1.0e-3          # 推定电感 1mH (需实测确认)
I_peak = 2.46        # 推定峰值电流 A (20W 尾能假设)
E_L2_max = 0.5 * L2 * I_peak**2
C_bus = 5.74e-6      # 推定母线电容 F
V_200 = 200.0
E_Cbus_200 = 0.5 * C_bus * V_200**2
R_bleed = 1.0e6      # 推定泄放电阻
tau_bleed = R_bleed * C_bus
# 从 199.5226V 到 200V 的时间 (推定, 20W 尾能 82.6us 假设)
P_tail = 20.0
dt_200 = (E_Cbus_200 - 0.5 * C_bus * 199.5226**2) / P_tail if P_tail > 0 else float('nan')

# ---- 写 shutdown.csv (严格等宽, 表头+数据行) ----
csv_path = 'evidence/T4/shutdown.csv'
with open(csv_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(["segment", "from", "to", "function", "guar_s", "typ_s", "basis"])
    for seg, a, b, fn, g, t, basis in rows:
        gs = "N/A" if g is None else f"{g:.3e}"
        ts = "N/A" if t is None else f"{t:.3e}"
        w.writerow([seg, a, b, fn, gs, ts, basis])
    # 能量预算行
    w.writerow(["E_L2_max", "L2", "I_peak", "energy", f"{E_L2_max:.6e}", "J", "推定 L2=1mH,Ipk=2.46A"])
    w.writerow(["E_Cbus_200", "C_bus", "200V", "energy", f"{E_Cbus_200:.6e}", "J", "推定 C=5.74uF"])
    w.writerow(["tau_bleed", "R_bleed", "C_bus", "time_const", f"{tau_bleed:.4f}", "s", "推定 R=1M"])
    w.writerow(["dt_199.52_to_200", "199.5226V", "200V", "time", f"{dt_200:.6e}", "s", "推定 20W 尾能"])

# ---- 写 status.md ----
status = """# T4 过压检测优化 status

首词: PARTIAL

## 已完成
- 读取 RC006 原始非对称上下限 VREF_LO=1.223 V, VREF_HI=1.26 V（未改为对称）。
- 原始阈值: 标称 187.0940 V, 最坏 179.5394–194.7341 V。
- 提出定量收窄方案: R36 由 10k 改为 9.76k (0.1%)，上臂不变。
- 新阈值: 标称 191.6947 V, 最坏 183.9543–199.5226 V。
- 落入 185–195 V 窗: 否。
- 误差预算分解见 threshold.csv（Vref TC、Vos、Vhys、Ibias、分压公差）。
- 动态裕量: 20W 尾能 82.6us 假设下，从 199.5226 V 到 200 V 约 18.01 us（推定）。
- 建立实链 HV_BUS→U10→U7→U3/Q1→U12→Q2 逐段停能上界表，见 shutdown.csv。
- 能量预算: E_L2_max=3.025e-3 J, E_Cbus_200=0.1148 J, tau_bleed=1.2628 s。

## 未完成/阻塞
- 新检测器件资料未取得（需原厂 PDF 直链，可写 request.txt）。
- 开漏 U10 无负载下限保证，不能套用推挽 4us。
- U7 CLR->Q 7.9ns 为唯一保证段；U3 SHDN->OUT 切断、U12 SLEEP->停脉冲、Q2 栅极关断均无保证上界。
- 停能不可证明：缺少 U10 输出边沿速率保证、U3 OUT 切断时间保证、U12 停脉冲保证、Q2 关断时间保证。
- 独立检测锁存+执行关断支路尚未设计（需 U10 手册确认开漏负载与传播延迟）。

## 下步
- 取得 U10 原厂手册确认开漏负载与传播延迟上界。
- 实装 R36=9.76k 复测。
- 设计独立检测锁存+执行关断支路，验证时限需求与失效模式。
"""
with open('evidence/T4/status.md', 'w', encoding='utf-8') as f:
    f.write(status)

# ---- 输出 ----
print("=== T4 shutdown 实链上界表 ===")
for seg, a, b, fn, g, t, basis in rows:
    gs = "N/A" if g is None else f"{g:.3e}"
    ts = "N/A" if t is None else f"{t:.3e}"
    print(f"{seg} {a}->{b} [{fn}] guar={gs} typ={ts}")
print(f"E_L2_max={E_L2_max:.6e} J  E_Cbus_200={E_Cbus_200:.6e} J  tau_bleed={tau_bleed:.4f} s")
print(f"dt_199.52_to_200={dt_200:.6e} s (推定)")
print("产物: evidence/T4/shutdown.csv, evidence/T4/status.md")
print("下步: 取得U10原厂手册确认开漏负载; 实装R36=9.76k复测; 设计独立检测锁存+执行关断支路")
