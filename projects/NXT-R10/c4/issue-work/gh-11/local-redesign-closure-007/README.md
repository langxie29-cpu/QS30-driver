# RC007 · HOLD

连续两次代码准入失败，已熔断 代码准入拒绝 stop fence text


34/125 Flash · ≤ ¥0.897108 按 RC006 未命中费率及未决预留估计

{'CTRL': 0, 'PANEL': 0, 'DRV': 34, 'PWR': 24}

T0 PASS [记录](logs/T0.txt)

## T1

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T2

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T3

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T4

# T4 过压检测优化 status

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
- 能量预算: E_L2_max=3.025e-3 J, E_Cbus_200=0.1148 J, tau_bleed=1.2628

## T5

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

[执行记录](logs/steps.txt) · [最终矩阵（如已生成）](evidence/README.md) · [原始回归](evidence/final)

制造、采购、投板、EVT、高压上电全部 HOLD。
