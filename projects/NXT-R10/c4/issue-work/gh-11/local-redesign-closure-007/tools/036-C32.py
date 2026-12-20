import csv, math, os
import numpy as np

OUT = "evidence/C32"
os.makedirs(OUT, exist_ok=True)

# ---- 输入（资料值，非实测） ----
Vbus = 173.8
f_scan = [85e3, 100e3, 115e3]
harm = [1, 2, 3, 5, 7]
I_press = 0.285  # 285 mA 压力场景，非事实
C32_nom, C32_tol = 4.7e-6, 0.20
C33_nom, C33_tol = 100e-9, 0.10
ESR32_120 = 70.55  # 20C/120Hz tanδ=0.20, 3.76uF 折算上界
ESR33 = 0.05       # 假设值，资料缺口
ESL32, ESL33 = 20e-9, 1e-9  # 假设值，资料缺口
T_amb = 25.0
Rth = 40.0         # 假设值，资料缺口
LIFE_RATED_H = 10000.0
T_RATED = 105.0
V_RATED = 400.0
I_ripple_120 = 0.044
I_ripple_hf = 0.220
share = 0.14
P_scen = [5, 10, 20]
I_scen = [0.071, 0.143, 0.285]

def Z(f, C, ESR, ESL):
    w = 2 * math.pi * f
    return complex(ESR, w * ESL - 1.0 / (w * C))

def branch_currents(I, f, C32, C33, esr32, esr33):
    z32 = Z(f, C32, esr32, ESL32)
    z33 = Z(f, C33, esr33, ESL33)
    zpar = 1.0 / (1.0 / z32 + 1.0 / z33)
    i32 = I * zpar / z32
    i33 = I * zpar / z33
    return i32, i33, zpar

rows = []
for f in f_scan:
    for h in harm:
        fh = f * h
        for c32 in (C32_nom * (1 - C32_tol), C32_nom, C32_nom * (1 + C32_tol)):
            for c33 in (C33_nom * (1 - C33_tol), C33_nom, C33_nom * (1 + C33_tol)):
                for esr32 in (ESR32_120 * 0.5, ESR32_120, ESR32_120 * 2.0):
                    for esr33 in (ESR33 * 0.5, ESR33, ESR33 * 2.0):
                        i32, i33, zpar = branch_currents(I_press, fh, c32, c33, esr32, esr33)
                        p32 = abs(i32) ** 2 * esr32
                        p33 = abs(i33) ** 2 * esr33
                        dT = (p32 + p33) * Rth
                        life = LIFE_RATED_H * 2.0 ** ((T_RATED - (T_amb + dT)) / 10.0)
                        rows.append([f, h, fh, c32 * 1e6, c33 * 1e9, esr32, esr33,
                                     abs(i32) * 1e3, abs(i33) * 1e3, abs(zpar),
                                     p32 * 1e3, p33 * 1e3, dT, life])

# 归一化 RMS（以 285 mA 压力场景为基准）
i32_all = np.array([r[7] for r in rows])
i33_all = np.array([r[8] for r in rows])
rms32 = float(np.sqrt(np.mean(i32_all ** 2)))
rms33 = float(np.sqrt(np.mean(i33_all ** 2)))
norm32 = rms32 / (I_press * 1e3)
norm33 = rms33 / (I_press * 1e3)

with open(os.path.join(OUT, "split.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh)
    w.writerow(["f_base_Hz", "harmonic", "f_Hz", "C32_uF", "C33_nF", "ESR32_ohm",
                "ESR33_ohm", "I32_mA", "I33_mA", "Zpar_ohm", "P32_mW", "P33_mW",
                "dT_K", "life_h"])
    w.writerows(rows)

# 限值反推
def inv_limit(limit_mA, f, C32, C33, esr32, esr33):
    i32, i33, _ = branch_currents(limit_mA * 1e-3, f, C32, C33, esr32, esr33)
    return abs(i32) * 1e3, abs(i33) * 1e3

lim_hf = inv_limit(I_ripple_hf * 1e3, 100e3, C32_nom, C33_nom, ESR32_120, ESR33)
lim_120 = inv_limit(I_ripple_120 * 1e3, 120.0, C32_nom, C33_nom, ESR32_120, ESR33)

with open(os.path.join(OUT, "bounds.md"), "w", encoding="utf-8") as fh:
    fh.write("# C32/C33 复阻抗分流审查（数字审查，HOLD）\n\n")
    fh.write("## 结论\n- 仅数字审查，**HOLD**；不构成放行、实测或保证值。\n")
    fh.write("- 285 mA 为压力场景，非事实；20 W 情景超出高频额定 220 mA。\n\n")
    fh.write("## 输入与假设\n")
    fh.write(f"- 母线 {Vbus} V；C32 4.7 µF ±20% 400 V（400BXC4R7MEFCCR10X16）；C33 100 nF ±10% 630 V（C3216X7T2J104K160AA）。\n")
    fh.write(f"- ESR32 120 Hz 上界 {ESR32_120} Ω（tanδ 0.20，3.76 µF 折算）；高频 ESR 未知，扫描 0.5/1/2 倍。\n")
    fh.write(f"- ESR33={ESR33} Ω、ESL32={ESL32*1e9} nH、ESL33={ESL33*1e9} nH、Rth={Rth} K/W 为假设值（资料缺口）。\n")
    fh.write(f"- 扫描 {f_scan} Hz × 谐波 {harm}；电容/偏压 ±20%/±10% 与 ESR 不确定性组合。\n\n")
    fh.write("## 归一化 RMS（相对 285 mA 压力场景）\n")
    fh.write(f"- C32 支路 RMS = {rms32:.2f} mA，归一化 {norm32:.3f}\n")
    fh.write(f"- C33 支路 RMS = {rms33:.2f} mA，归一化 {norm33:.3f}\n\n")
    fh.write("## 损耗/温升/寿命条件\n")
    fh.write(f"- 损耗 P=I²·ESR；温升 dT=P·Rth（Rth 假设）；寿命按 105 °C/10000 h 每降 10 °C 翻倍估算，仅条件性。\n")
    fh.write(f"- 扫描内 dT 范围 {min(r[12] for r in rows):.2f}–{max(r[12] for r in rows):.2f} K；寿命范围 {min(r[13] for r in rows):.0f}–{max(r[13] for r in rows):.0f} h。\n\n")
    fh.write("## 限值反推\n")
    fh.write(f"- 高频额定 220 mA 下：C32 {lim_hf[0]:.2f} mA，C33 {lim_hf[1]:.2f} mA。\n")
    fh.write(f"- 120 Hz 额定 44 mA 下：C32 {lim_120[0]:.2f} mA，C33 {lim_120[1]:.2f} mA。\n")
    fh.write(f"- 占比 {share} 假设下 5/10/20 W 对应 {I_scen[0]*1e3:.0f}/{I_scen[1]*1e3:.0f}/{I_scen[2]*1e3:.0f} mA RMS；20 W 超高频额定。\n\n")
    fh.write("## 资料缺口\n")
    fh.write("- 高频 ESR/ESL、C33 高频模型、实际谐波谱、温升 Rth、偏压降容曲线、装配最大直径 10.5 mm/长度 18 mm/引线成形/顶部泄压空间复核。\n")
    fh.write("- 未含实际补偿、启动时序、漏电、开关尖峰、反馈失控；不能证明实际瞬态。\n")
    fh.write("- 85 kHz 端及实机谐波、温升仍须验证；60 V 仅为观测点。\n")

print("rows", len(rows), "rms32_mA", round(rms32, 2), "rms33_mA", round(rms33, 2))
print("HOLD")
