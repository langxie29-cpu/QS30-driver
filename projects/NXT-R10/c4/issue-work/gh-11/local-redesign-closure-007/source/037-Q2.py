import csv, math
from pathlib import Path

out = Path("evidence/Q2")
out.mkdir(parents=True, exist_ok=True)

# ---- 真实参数（输入资料） ----
VIN, VOUT = 24.0, 173.8
D = 1 - VIN / VOUT
f_lo, f_hi = 85e3, 115e3
L_nom, L_tol = 220e-6, 0.10
R26, R26_tol = 0.091, 0.01
CS_lo, CS_hi = 0.093, 0.107
R24 = 33.0
Rg_int = 7.0
Qg, Qgd = 29e-9, 12e-9
Vgs_drv = 10.0
RthJA = 50.0
Tj_max = 150.0
Tamb = 25.0
P_ovl = 2.08  # 给定估算重叠损耗

# ---- 电流检测边界 ----
R26_lo, R26_hi = R26 * (1 - R26_tol), R26 * (1 + R26_tol)
Ipk_lo, Ipk_hi = CS_lo / R26_hi, CS_hi / R26_lo
Ipk_nom = 0.100 / R26

# ---- 纹波（CCM） ----
L_lo, L_hi = L_nom * (1 - L_tol), L_nom * (1 + L_tol)
dI_lo = VIN * D / (L_hi * f_hi)
dI_hi = VIN * D / (L_lo * f_lo)

# ---- 门极驱动 ----
Rtot = R24 + Rg_int
Pgate_lo = Qg * Vgs_drv * f_lo
Pgate_hi = Qg * Vgs_drv * f_hi
# 双边各 100.8 ns 给定 -> 重叠损耗复算
t_ovl = 100.8e-9
P_ovl_calc = 0.5 * VOUT * Ipk_nom * t_ovl * 2 * 100e3  # 粗略复算，仅数字审查
# 结温压力区间（仅 RthJA 情景，非保证）
dT_lo = P_ovl * RthJA
Tj_lo = Tamb + dT_lo
# 用 2.08W 与 50K/W 复算
dT_208 = 2.08 * RthJA
Tj_208 = Tamb + dT_208

# ---- 机械/封装边界 ----
e_min, e_max = 5.30, 5.60
pitch_board = 5.45
pitch_err = max(abs(e_min - pitch_board), abs(e_max - pitch_board))
# 径向余量：孔负差0.08 + 外脚相对中脚0.15 + 附加位置误差0.10 同向叠加
radial_rem = 0.029  # 给定
# 截面对角
diag = math.hypot(1.40, 0.80)

# ---- 写 thermal.csv ----
with open(out / "thermal.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["item", "value", "unit", "note"])
    w.writerow(["D_CCM", round(D, 6), "", "1-24/173.8"])
    w.writerow(["Ipk_lo", round(Ipk_lo, 4), "A", "CS_lo/R26_hi"])
    w.writerow(["Ipk_hi", round(Ipk_hi, 4), "A", "CS_hi/R26_lo"])
    w.writerow(["Ipk_nom", round(Ipk_nom, 4), "A", "0.100/0.091"])
    w.writerow(["dI_lo", round(dI_lo, 4), "A", "CCM ripple min"])
    w.writerow(["dI_hi", round(dI_hi, 4), "A", "CCM ripple max"])
    w.writerow(["Rtot_gate", Rtot, "ohm", "R24+Rg_int typ"])
    w.writerow(["Pgate_lo", round(Pgate_lo, 6), "W", "Qg*Vgs*f_lo"])
    w.writerow(["Pgate_hi", round(Pgate_hi, 6), "W", "Qg*Vgs*f_hi"])
    w.writerow(["P_ovl_given", P_ovl, "W", "given estimate"])
    w.writerow(["P_ovl_calc", round(P_ovl_calc, 4), "W", "rough recompute, not guarantee"])
    w.writerow(["dT_208", round(dT_208, 2), "K", "2.08W*50K/W"])
    w.writerow(["Tj_208", round(Tj_208, 2), "C", "Tamb25+dT; HOLD"])
    w.writerow(["Tj_max", Tj_max, "C", "datasheet"])
    w.writerow(["pitch_err", round(pitch_err, 3), "mm", "lead pitch vs board"])
    w.writerow(["radial_rem", radial_rem, "mm", "given worst-case stack"])
    w.writerow(["lead_diag", round(diag, 4), "mm", "1.40x0.80 section"])
    w.writerow(["status", "HOLD", "", "numeric review only; no release"])

# ---- 写 bounds.md ----
md = f"""# Q2 边界审查（数字审查，HOLD）

## 结论
- 状态：**HOLD**。仅数字审查，未放行。
- 未证明环路面积、寄生、孔壁、三孔联合公差、肩部离板、背板漏极至机壳、散热件与紧固件。

## 电流检测 / CS
- R26 = 0.091 Ω ±1% → {R26_lo:.5f}..{R26_hi:.5f} Ω
- CS 阈值 93..107 mV → Ipk 等效 {Ipk_lo:.3f}..{Ipk_hi:.3f} A（标称 {Ipk_nom:.3f} A）
- 斜坡、延迟、10 ns 取样滤波会改变实际峰流；传播延迟未提供，不能闭合。
- CCM 纹波（L 220 µH ±10%，85..115 kHz）：{dI_lo:.3f}..{dI_hi:.3f} A。

## 门极驱动
- R24 = 33 Ω，Rg_int typ 7 Ω → Rtot ≈ {Rtot:.0f} Ω。
- Qg 29 nC、Qgd 12 nC 为 480 V/18 A 典型值，非保证。
- 10 V、100 kHz 门极供电约 {Pgate_lo*1e3:.1f}..{Pgate_hi*1e3:.1f} mW（Qg typ）。
- VGS 绝对最大 25 V；驱动电压需实测确认。
- GATE_DRV 仍未接通；环路面积与寄生未证明。

## 导通 / 开关 / 动态 SOA
- 平台 5 V、总 42 Ω、双边各 100.8 ns、1.19 A 估算重叠损耗约 2.08 W（给定）。
- 粗略复算 {P_ovl_calc:.2f} W，仅数字审查，非保证值。
- 原厂 Eoff 测试 400 V、4.7 Ω，不能直接外推至本场景。
- IDM 72 A 为 SOA 限制；Ipk 上限 {Ipk_hi:.2f} A 需与动态 SOA 曲线核对（未提供曲线）。

## 结温压力区间
- 单按 RthJA = 50 K/W：2.08 W → ΔT ≈ {dT_208:.1f} K，Tj ≈ {Tj_208:.1f} °C（Tamb 25 °C 假设）。
- Tj_max = 150 °C；该情景接近上限，需散热与实测确认。**非保证值。**

## 机械 / 封装（TO-247，DS11482 Rev4 表 9）
- 节距 5.30..5.60 mm，板焊盘 5.45 mm → 最大偏差 {pitch_err:.3f} mm。
- 候选外径 3.10、孔 2.25、焊盘间 2.35 mm。
- D 19.85..20.15、E 15.45..15.75、厚 4.85..5.15 mm（轴向按原厂图 20）。
- 1.40×0.80 mm 截面对角 ≈ {diag:.3f} mm。
- 孔负差 0.08 + 外脚相对中脚 0.15 + 附加位置误差 0.10 同向叠加 → 径向仅余约 0.029 mm。
- 仍须核对：孔壁、三孔联合公差、肩部离板、背板漏极至机壳、散热件、紧固件。
- TO-247 背板为漏极，必须与散热件绝缘（未验证）。

## 未闭合项
- 效率未知，无法算输入平均电流。
- 传播延迟、斜坡补偿细节、动态 SOA 曲线、Coss 能量、Eoff 外推均缺证据。
- 结论：HOLD。
"""
(out / "bounds.md").write_text(md, encoding="utf-8")

print("wrote", out / "thermal.csv", out / "bounds.md")
print("HOLD")
