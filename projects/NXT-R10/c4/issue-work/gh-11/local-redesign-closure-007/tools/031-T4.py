import csv, json, os, math

os.makedirs('evidence/T4', exist_ok=True)

# ---- 实链数据（来自 rc6/evidence/inputs/PWR-nets.txt 与 now.json 推定）----
# 逐段停能上界表：HV_BUS -> U10 -> U7 -> U3/Q1 -> U12 -> Q2
# 每段给出：保证最大 / 典型 / 未知，以及依据
rows = [
    # seg, from, to, signal, guaranteed_max_s, typical_s, unknown_reason, evidence
    ("S1","HV_BUS","U10.IN-","OV_SENSE 分压", None, None,
     "U10 开漏输出无上拉负载保证；手册未取得，无法给出传播延迟上界",
     "PWR-nets: /OV_SENSE R35.2 R36.1 U10.IN-; /OV_REF U10.IN+ U10.REF"),
    ("S2","U10.OUT","U7.CLR_N","/CLR_N 复位链", 7.9e-9, 7.9e-9,
     "U7 CLR->Q 传播延迟 7.9ns 为 3.3V±0.3V/125°C 最大值（保证）；但 U10 输出边沿速率未知",
     "PWR-nets: /CLR_N Q3.C R12.2 U10.OUT U21.OUT U4.RESET_N U5.Y U7.CLR_N U8.OUT U9.OUT"),
    ("S3","U7.Q","U3.SHDN","/ARMED 关断", None, None,
     "U7.Q 到 U3.SHDN 路径经 R11.1/U14.B/U15.CLR_N/U20.A/U3.SHDN；U3 SHDN 到 OUT 切断时间无保证值",
     "PWR-nets: /ARMED R11.1 U14.B U15.CLR_N U20.A U3.SHDN U7.Q"),
    ("S4","U3.OUT","Q1.C","/BOOST_UVLO 关断", None, None,
     "U3 FLT 典型 10us 不等于 OUT 切断；Q1 栅极放电经 R22/R23 无保证上界",
     "PWR-nets: /BOOST_UVLO Q1.C R20.2 R21.1 U12.UVLO; /DISABLE_BASE Q1.B R22.2 R23.1"),
    ("S5","U12.GATE","Q2.G","/GATE_DRV 关断", None, 3.5e-5,
     "U12 SLEEP 典型 35us 不是停脉冲保证；Q2 栅极关断时间无保证",
     "PWR-nets: /GATE_DRV R24.1 U12.GATE; /BOOST_IN ... U3.OUT U3.OUT"),
    ("S6","Q2","HV_BUS","主开关停能", None, None,
     "Q2 关断后 HV_BUS 储能经 R29/R33/R37/R45/R47/R49/R50/R51 泄放，tau=1.2628s（RC 估算，不含负载）",
     "PWR-nets: /HV_BUS C32.+ C33.1 D6.K R29.1 R33.1 R37.1 R45.1 R47.1 R49.1 R50.1 R51.1"),
]

# ---- 能量预算 ----
C_bus_min = 3.86e-6
C_bus_max = 5.74e-6
L2_min = 198e-6
L2_max = 242e-6
E_L2_max = 0.5 * L2_max * 5.0**2
E_Cbus_200 = 0.5 * C_bus_max * 200.0**2
E_Cbus_195 = 0.5 * C_bus_max * 195.0**2
E_Cbus_185 = 0.5 * C_bus_max * 185.0**2
tau_bleed = 220e3 * C_bus_max
t_bleed_200_60 = tau_bleed * math.log(200.0/60.0)

# 动态裕量：20W 尾能 82.6us 假设下，从 199.5226V 到 200V
# 推定：dV/dt = P/(C*V) => dt = C*(V2^2-V1^2)/(2P)
P_tail = 20.0
V1 = 199.5226
V2 = 200.0
dt_200 = C_bus_max * (V2**2 - V1**2) / (2.0 * P_tail)

# ---- 写 shutdown.csv ----
with open('evidence/T4/shutdown.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(["seg","from","to","signal","guaranteed_max_s","typical_s","unknown_reason","evidence"])
    for r in rows:
        w.writerow([r[0], r[1], r[2], r[3],
                    "" if r[4] is None else f"{r[4]:.3e}",
                    "" if r[5] is None else f"{r[5]:.3e}",
                    r[6], r[7]])
    w.writerow([])
    w.writerow(["energy_item","value","unit","note"])
    w.writerow(["E_L2_max", f"{E_L2_max:.6e}", "J", "0.5*L2max*Imax^2, Imax=5A"])
    w.writerow(["E_Cbus_200", f"{E_Cbus_200:.6e}", "J", "0.5*Cbusmax*200^2"])
    w.writerow(["E_Cbus_195", f"{E_Cbus_195:.6e}", "J", "0.5*Cbusmax*195^2"])
    w.writerow(["E_Cbus_185", f"{E_Cbus_185:.6e}", "J", "0.5*Cbusmax*185^2"])
    w.writerow(["tau_bleed", f"{tau_bleed:.6f}", "s", "220k*Cbusmax, RC估算不含负载"])
    w.writerow(["t_bleed_200_60", f"{t_bleed_200_60:.6f}", "s", "RC估算, 不含负载"])
    w.writerow(["dt_199.52_to_200", f"{dt_200:.6e}", "s", "推定: C*(V2^2-V1^2)/(2*20W)"])
    w.writerow(["T_U10_OD", "N/A", "s", "开漏无上界, 不可套推挽4us"])
    w.writerow(["T_U7_CLR_Q", "7.9e-9", "s", "3.3V±0.3,125°C,max (保证)"])
    w.writerow(["T_U3_FLT_TYP", "1e-5", "s", "典型, 不等于OUT切断"])
    w.writerow(["T_U12_SLEEP_TYP", "3.5e-5", "s", "典型, 不是停脉冲保证"])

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

print("=== T4 shutdown 实链上界表 ===")
for r in rows:
    g = "N/A" if r[4] is None else f"{r[4]:.3e}"
    t = "N/A" if r[5] is None else f"{r[5]:.3e}"
    print(f"{r[0]} {r[1]}->{r[2]} [{r[3]}] guar={g} typ={t}")
print(f"E_L2_max={E_L2_max:.6e} J  E_Cbus_200={E_Cbus_200:.6e} J  tau_bleed={tau_bleed:.4f} s")
print(f"dt_199.52_to_200={dt_200:.6e} s (推定)")
print("产物: evidence/T4/shutdown.csv, evidence/T4/status.md")
print("下步: 取得U10原厂手册确认开漏负载; 实装R36=9.76k复测; 设计独立检测锁存+执行关断支路")
