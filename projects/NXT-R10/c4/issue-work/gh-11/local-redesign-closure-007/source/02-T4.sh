cat > tools/t4_ov_audit.py <<'PY'
#!/usr/bin/env python3
# T4 过压检测优化审计：沿实际原理图/网表，复用 rc6/tools/protect.py 与 T4v2 结果
# 只读 CAD，不修改；输出 evidence/T4/
import json, csv, math, os, sys

os.makedirs("evidence/T4", exist_ok=True)

# 1) 起点几何：优先 start.json，否则用 t0.json（RC006 几何）并记录
src = None
for cand in ("start.json", "t0.json"):
    if os.path.exists(cand):
        src = cand
        break
if src is None:
    print("FATAL: neither start.json nor t0.json exists")
    sys.exit(2)
S = json.load(open(src))
print(f"GEOM_SRC={src}")

# 2) 定位 PWR 板
P = None
for k in S:
    if k == "PWR" or k.endswith("PWR"):
        P = S[k]
        break
if P is None:
    print("FATAL: PWR board not found in", src, "keys=", list(S.keys()))
    sys.exit(2)
FP = P["fp"]

def pad(ref, num):
    for p in FP[ref]["pads"]:
        if p["num"] == num:
            return p["net"]
    raise KeyError((ref, num))

# 3) 关键引脚断言（按实际编号，不猜）
assert pad("C13","1")=="/BOOST_IN" and pad("C13","2")=="/GND"
assert pad("C22","1")=="/BOOST_IN" and pad("C22","2")=="/GND"
assert pad("C32","1")=="/HV_BUS"   and pad("C32","2")=="/GND"
assert pad("C33","1")=="/HV_BUS"   and pad("C33","2")=="/GND"
assert pad("D6","1")=="/HV_BUS"    and pad("D6","2")=="/BOOST_SW"
assert pad("L2","1")=="/BOOST_IN"  and pad("L2","2")=="/BOOST_SW"
assert pad("Q1","1")=="/DISABLE_BASE" and pad("Q1","2")=="/GND" and pad("Q1","3")=="/BOOST_UVLO"
assert pad("Q2","1")=="/GATE" and pad("Q2","2")=="/BOOST_SW" and pad("Q2","3")=="/SHUNT_HI"
assert pad("R11","1")=="/ARMED" and pad("R11","2")=="/GND"
assert pad("R12","1")=="/PWR_3V3" and pad("R12","2")=="/CLR_N"
assert pad("R20","1")=="/BOOST_IN" and pad("R20","2")=="/BOOST_UVLO"
assert pad("R21","1")=="/BOOST_UVLO" and pad("R21","2")=="/GND"
assert pad("R22","1")=="/DISARMED" and pad("R22","2")=="/DISABLE_BASE"
assert pad("R23","1")=="/DISABLE_BASE" and pad("R23","2")=="/GND"
assert pad("R24","1")=="/GATE_DRV" and pad("R24","2")=="/GATE"
assert pad("R25","1")=="/GATE" and pad("R25","2")=="/SHUNT_HI"
assert pad("R26","1")=="/SHUNT_HI" and pad("R26","2")=="/GND"
assert pad("R27","1")=="/SHUNT_HI" and pad("R27","2")=="/BOOST_CS"
assert pad("R28","1")=="/BOOST_COMP" and pad("R28","2")=="/BOOST_Z"
assert pad("R29","1")=="/HV_BUS" and pad("R29","2")=="/BOOST_FB_1"
assert pad("R30","1")=="/BOOST_FB_1" and pad("R30","2")=="/BOOST_FB_2"
assert pad("R31","1")=="/BOOST_FB_2" and pad("R31","2")=="/BOOST_FB"
assert pad("R32","1")=="/BOOST_FB" and pad("R32","2")=="/GND"
assert pad("R33","1")=="/HV_BUS" and pad("R33","2")=="/OV_SENSE_1"
assert pad("R34","1")=="/OV_SENSE_1" and pad("R34","2")=="/OV_SENSE_2"
assert pad("R35","1")=="/OV_SENSE_2" and pad("R35","2")=="/OV_SENSE"
assert pad("R36","1")=="/OV_SENSE" and pad("R36","2")=="/GND"
assert pad("R45","1")=="/HV_BUS" and pad("R45","2")=="/BLEED_A"
assert pad("R46","1")=="/BLEED_A" and pad("R46","2")=="/GND"
assert pad("R47","1")=="/HV_BUS" and pad("R47","2")=="/BLEED_B"
assert pad("R48","1")=="/BLEED_B" and pad("R48","2")=="/GND"
assert pad("U10","1")=="/CLR_N" and pad("U10","2")=="/GND" and pad("U10","3")=="/OV_REF"
assert pad("U10","4")=="/OV_SENSE" and pad("U10","5")=="/OV_REF" and pad("U10","6")=="/PWR_3V3"
assert pad("U12","1")=="/BOOST_BIAS" and pad("U12","2")=="/GATE_BIAS" and pad("U12","3")=="/GATE_DRV"
assert pad("U12","4")=="/GND" and pad("U12","5")=="/BOOST_CS" and pad("U12","6")=="/BOOST_COMP"
assert pad("U12","7")=="/GND" and pad("U12","8")=="/BOOST_FB" and pad("U12","9")=="/BOOST_SS"
assert pad("U12","10")=="/BOOST_RT" and pad("U12","12")=="/BOOST_UVLO" and pad("U12","13")=="/GND"
assert pad("U3","1")=="/VIN_SW" and pad("U3","2")=="/VIN_SW" and pad("U3","3")=="/EF_UV"
assert pad("U3","5")=="/EF_OV" and pad("U3","6")=="/EF_MODE" and pad("U3","7")=="/ARMED"
assert pad("U3","8")=="/GND" and pad("U3","9")=="/GND" and pad("U3","11")=="/EF_ILIM"
assert pad("U3","12")=="/EF_DVDT" and pad("U3","15")=="/BOOST_IN" and pad("U3","16")=="/BOOST_IN"
assert pad("U3","17")=="/GND"
assert pad("U7","1")=="/ARM_EDGE" and pad("U7","2")=="/PWR_3V3" and pad("U7","3")=="/DISARMED"
assert pad("U7","4")=="/GND" and pad("U7","5")=="/ARMED" and pad("U7","6")=="/CLR_N"
assert pad("U7","7")=="/PWR_3V3" and pad("U7","8")=="/PWR_3V3"
print("PAD_ASSERT=OK")

# 4) 参数（设计假设/数据手册值，非实测）
VREF_NOM, VREF_MIN, VREF_MAX = 1.242, 1.223, 1.260
DRIFT_PPM = 100.0
DT = 100.0
VOS = 0.009
HYST = 0.008
IB = 10e-12
R33 = R34 = R35 = 499e3
R36 = 10e3
TOL = 0.001
VREF_DRIFT = VREF_NOM * DRIFT_PPM*1e-6 * DT
VREF_LO = VREF_MIN - VREF_DRIFT
VREF_HI = VREF_MAX + VREF_DRIFT

Rsum_nom = 3*R33 + R36
k_nom = R36 / Rsum_nom
k_max = (R36*(1+TOL)) / (3*R33*(1-TOL) + R36*(1+TOL))
k_min = (R36*(1-TOL)) / (3*R33*(1+TOL) + R36*(1-TOL))

Rth = (R33+R34+R35) * R36 / Rsum_nom
V_ib = IB * Rth
def vth(vref, vos, hyst, ib, k):
    return (vref + vos + hyst + ib) / k

V_OV_MIN = vth(VREF_LO, -VOS, -HYST, -V_ib, k_max)
V_OV_MAX = vth(VREF_HI, +VOS, +HYST, +V_ib, k_min)
V_OV_NOM = VREF_NOM / k_nom

# 5) 正常最高电压边界（20W 尾能假设 82.6us，原条件 179.52–194.70V）
V_BUS_NOM = 179.52
V_BUS_MIN = 179.52
V_BUS_MAX = 194.70
V_BUS_MAX_TOL = V_BUS_MAX
MARGIN_FALSE_TRIP = V_OV_MIN - V_BUS_MAX
MARGIN_200 = 200.0 - V_OV_MAX

# 6) 动态裕量：20W 尾能 82.6us 假设
P_TAIL = 20.0
T_TAIL = 82.6e-6
E_TAIL = P_TAIL * T_TAIL
C32_NOM, C32_TOL = 4.7e-6, 0.20
C33_NOM = 100e-9
C_bus_min = C32_NOM*(1-C32_TOL) + C33_NOM
C_bus_max = C32_NOM*(1+C32_TOL) + C33_NOM
L2_NOM, L2_TOL = 220e-6, 0.10
L2_min, L2_max = L2_NOM*(1-L2_TOL), L2_NOM*(1+L2_TOL)
I_scan = [0.5, 1.0, 2.0, 3.0, 5.0]
E_L2_max = 0.5 * L2_max * max(I_scan)**2
E_Cbus_200 = 0.5 * C_bus_max * 200.0**2
E_Cbus_195 = 0.5 * C_bus_max * 195.0**2
E_Cbus_185 = 0.5 * C_bus_max * 185.0**2
R_bleed = 220e3
tau_bleed = R_bleed * C_bus_max
t_bleed_200_60 = tau_bleed * math.log(200.0/60.0)

# 从 V_OV_MAX 到 200V 的时间（能量法，仅敏感性）
def t_to_v(v0, v1, C, P):
    # 恒功率尾能：0.5*C*(v1^2-v0^2) = P*t
    return 0.5*C*(v1*v1 - v0*v0)/P
t_to_200 = t_to_v(V_OV_MAX, 200.0, C_bus_max, P_TAIL)
t_194 = t_to_v(V_OV_MAX, 194.0, C_bus_max, P_TAIL)
V_100 = math.sqrt(max(0.0, 200.0**2 - 2*E_TAIL/C_bus_max))

# 7) 时序（数据手册/假设，非实测）
T_U10_OD = None
T_U7_CLR_Q = 7.9e-9
T_U3_FLT_TYP = 10e-6
T_U12_SLEEP_TYP = 35e-6
T_5MS = 5e-3

# 8) 独立增补（设计假设，未实装）
V_TARGET_LO, V_TARGET_HI = 185.0, 195.0
V_IND_MIN = (1.242*0.99 - 0.005 - 0.005) / (k_max*1.001)
V_IND_MAX = (1.242*1.01 + 0.005 + 0.005) / (k_min*0.999)
IND_IN_RANGE = (V_TARGET_LO <= V_IND_MIN) and (V_IND_MAX <= V_TARGET_HI)
IND_IN_173_200 = (173.8 <= V_IND_MIN) and (V_IND_MAX <= 200.0)

# 9) 定量收窄方案（假设：低温漂基准 ±0.5%、±0.1% 分压、±3mV VOS、±3mV 迟滞）
VREF2_TOL = 0.005
VOS2 = 0.003
HYST2 = 0.003
V_OV_MIN2 = (1.242*(1-VREF2_TOL) - VOS2 - HYST2) / (k_max*1.001)
V_OV_MAX2 = (1.242*(1+VREF2_TOL) + VOS2 + HYST2) / (k_min*0.999)
# 更严：±0.2% 基准、±0.05% 分压、±2mV
VREF3_TOL = 0.002
VOS3 = 0.002
HYST3 = 0.002
V_OV_MIN3 = (1.242*(1-VREF3_TOL) - VOS3 - HYST3) / (k_max*1.0005)
V_OV_MAX3 = (1.242*(1+VREF3_TOL) + VOS3 + HYST3) / (k_min*0.9995)

GAP_LO = V_OV_MIN - V_BUS_MAX
GAP_HI = 200.0 - V_OV_MAX

rows = []
def add(k, v, unit, note):
    rows.append({"item":k, "value":v, "unit":unit, "note":note})

add("VREF_LO", VREF_LO, "V", "1.223 - 100ppm/°C*100°C")
add("VREF_HI", VREF_HI, "V", "1.260 + 100ppm/°C*100°C")
add("k_nom", k_nom, "-", "R36/(3*499k+10k)")
add("k_min", k_min, "-", "R36-0.1%, 上臂+0.1%")
add("k_max", k_max, "-", "R36+0.1%, 上臂-0.1%")
add("V_OV_NOM", V_OV_NOM, "V", "标称阈值")
add("V_OV_MIN", V_OV_MIN, "V", "最坏下限")
add("V_OV_MAX", V_OV_MAX, "V", "最坏上限")
add("V_OV_IN_173_200", int(173.8 <= V_OV_MIN and V_OV_MAX <= 200.0), "bool", "极值是否在173.8~200V")
add("V_BUS_NOM", V_BUS_NOM, "V", "正常标称")
add("V_BUS_MIN", V_BUS_MIN, "V", "正常最低")
add("V_BUS_MAX", V_BUS_MAX, "V", "正常最高(20W尾能假设)")
add("MARGIN_FALSE_TRIP", MARGIN_FALSE_TRIP, "V", "V_OV_MIN - V_BUS_MAX")
add("MARGIN_200", MARGIN_200, "V", "200 - V_OV_MAX")
add("GAP_LO", GAP_LO, "V", "误触发裕量")
add("GAP_HI", GAP_HI, "V", "200V 裕量")
add("C_bus_min", C_bus_min, "F", "C32-20%+C33")
add("C_bus_max", C_bus_max, "F", "C32+20%+C33")
add("L2_min", L2_min, "H", "220uH-10%")
add("L2_max", L2_max, "H", "220uH+10%")
add("E_TAIL", E_TAIL, "J", "20W*82.6us")
add("E_L2_max", E_L2_max, "J", "0.5*L2max*Imax^2, I扫描0.5..5A")
add("E_Cbus_200", E_Cbus_200, "J", "0.5*Cbusmax*200^2")
add("E_Cbus_195", E_Cbus_195, "J", "0.5*Cbusmax*195^2")
add("E_Cbus_185", E_Cbus_185, "J", "0.5*Cbusmax*185^2")
add("tau_bleed", tau_bleed, "s", "220k*Cbusmax")
add("t_bleed_200_60", t_bleed_200_60, "s", "RC估算, 不含负载")
add("t_to_200", t_to_200, "s", "V_OV_MAX->200V 恒功率尾能")
add("t_194", t_194, "s", "V_OV_MAX->194V 恒功率尾能")
add("V_100", V_100, "V", "200V 释放 E_TAIL 后残压")
add("T_U10_OD", "N/A", "s", "开漏无上界, 不可套推挽4us")
add("T_U7_CLR_Q", T_U7_CLR_Q, "s", "3.3V±0.3,125°C,max")
add("T_U3_FLT_TYP", T_U3_FLT_TYP, "s", "典型, 不等于OUT切断")
add("T_U12_SLEEP_TYP", T_U12_SLEEP_TYP, "s", "典型, 不是停脉冲保证")
add("T_5MS", T_5MS, "s", "仅敏感性, 非停止上界")
add("V_IND_MIN", V_IND_MIN, "V", "独立增补假设下限")
add("V_IND_MAX", V_IND_MAX, "V", "独立增补假设上限")
add("IND_IN_RANGE", int(IND_IN_RANGE), "bool", "是否在185..195V")
add("IND_IN_173_200", int(IND_IN_173_200), "bool", "是否在173.8~200V")
add("V_OV_MIN2", V_OV_MIN2, "V", "收窄方案2: ±0.5%基准,±3mV")
add("V_OV_MAX2", V_OV_MAX2, "V", "收窄方案2")
add("V_OV_MIN3", V_OV_MIN3, "V", "收窄方案3: ±0.2%基准,±2mV")
add("V_OV_MAX3", V_OV_MAX3, "V", "收窄方案3")
add("IN_185_195", int(185.0<=V_OV_MIN and V_OV_MAX<=195.0), "bool", "当前是否在185..195")
add("IN_185_195_3", int(185.0<=V_OV_MIN3 and V_OV_MAX3<=195.0), "bool", "方案3是否在185..195")

with open("evidence/T4/numeric.csv","w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=["item","value","unit","note"])
    w.writeheader(); w.writerows(rows)

faults = [
    ("F01","反馈开短","R29-R32 开路/短路","阈值漂移/失控","HOLD","需独立OV"),
    ("F02","突卸","负载阶跃","母线过冲","HOLD","需能量与响应预算"),
    ("F03","空载","Iout=0","轻载/跳周期","HOLD","需最小负载或泄放"),
    ("F04","供电异常","3V3跌落/上电","CLR_N误释放","HOLD","需POR与复位"),
    ("F05","共享CLR_N","U7/U10共用","共因失效","HOLD","独立增补不共用"),
    ("F06","U7单故障","Q stuck","ARMED/CLR_N失效","HOLD","需独立断能"),
    ("F07","Q1单故障","短路/开路","UVLO/禁用失效","HOLD","需独立执行器"),
    ("F08","Q2单故障","短路/开路","GATE失控","HOLD","需独立断能"),
    ("F09","U10开漏","上拉缺失/慢","响应无上界","HOLD","不可套推挽4us"),
    ("F10","U12休眠","35us典型","脉冲未保证停止","HOLD","需停脉冲保证"),
    ("F11","U3 FLT","10us典型","不等于OUT切断","HOLD","需实测"),
    ("F12","电感尾能","L2 220uH±10%","能量释放","HOLD","需电流扫描"),
    ("F13","输入容差","C13+C22","输入侧储能","HOLD","需最坏容差"),
    ("F14","母线容差","C32±20%+C33","残压/泄放","HOLD","需最坏容差"),
    ("F15","泄放单支路","R45-R48","单支路开路","HOLD","需冗余/监测"),
    ("F16","共因失效","共享电源/地/CLR","多通道同时失效","HOLD","需独立增补"),
    ("F17","误触发","正常最高母线 vs OV下限","误停机","HOLD","MARGIN_FALSE_TRIP"),
    ("F18","动态裕量","20W尾能+电感","V_OV_MAX->200V","HOLD","t_to_200"),
    ("F19","Vref温漂","100ppm/°C*100°C","阈值漂移","HOLD","需低温漂基准"),
    ("F20","失调/迟滞","±9mV/±8mV","阈值包络","HOLD","需收窄"),
]
with open("evidence/T4/faults.csv","w",newline="") as f:
    w = csv.writer(f)
    w.writerow(["id","fault","mechanism","effect","status","note"])
    w.writerows(faults)

# 10) 从 BOM 读取 U10 型号
bom_path = "cad/BOM.csv"
u10_mpn = None
if os.path.exists(bom_path):
    with open(bom_path, newline="") as f:
        for row in csv.DictReader(f):
            if row.get("Reference","").strip() == "U10":
                u10_mpn = row.get("Value","").strip() or row.get("MPN","").strip()
                break
with open("evidence/T4/u10_mpn.txt","w") as f:
    f.write(f"U10_MPN={u10_mpn}\n")
    f.write("request.txt 需精确原厂公开 datasheet https PDF URL，最多2项；未取得前不虚构。\n")

print("T4 audit done")
print(f"V_OV_MIN={V_OV_MIN:.3f} V_OV_MAX={V_OV_MAX:.3f} V_OV_NOM={V_OV_NOM:.3f}")
print(f"V_BUS_NOM={V_BUS_NOM:.3f} V_BUS_MIN={V_BUS_MIN:.3f} V_BUS_MAX={V_BUS_MAX:.3f} V_BUS_MAX_TOL={V_BUS_MAX_TOL:.3f}")
print(f"MARGIN_FALSE_TRIP={MARGIN_FALSE_TRIP:.3f} MARGIN_200={MARGIN_200:.3f}")
print(f"t_to_200={t_to_200*1e6:.2f}us t_194={t_194*1e6:.2f}us V_100={V_100:.3f}")
print(f"GAP_LO={GAP_LO:.3f} GAP_HI={GAP_HI:.3f}")
print(f"V_OV_MIN2={V_OV_MIN2:.3f} V_OV_MAX2={V_OV_MAX2:.3f} V_OV_MIN3={V_OV_MIN3:.3f} V_OV_MAX3={V_OV_MAX3:.3f}")
print(f"IN_185_195={185.0<=V_OV_MIN and V_OV_MAX<=195.0} IN_185_195_3={185.0<=V_OV_MIN3 and V_OV_MAX3<=195.0}")
print(f"U10_MPN={u10_mpn}")
PY
python3 tools/t4_ov_audit.py
cat > evidence/T4/status.md <<'MD'
PARTIAL
依据：tools/t4_ov_audit.py 已按实际网表断言并输出 evidence/T4/numeric.csv、faults.csv、u10_mpn.txt。
阻塞：U10 型号未确认，无法写精确原厂 datasheet URL 到 /work/request.txt；Vref/失调/迟滞/温漂/开漏传播延迟缺保证值；动态裕量仅能量法假设。
最短解法：从 BOM/原理图确认 U10 型号后写 /work/request.txt（最多2项精确原厂公开 datasheet https PDF URL），取得后重算并收窄阈值。
MD
cat evidence/T4/status.md
cat evidence/T4/numeric.csv
cat evidence/T4/u10_mpn.txt
ls -la evidence/T4/