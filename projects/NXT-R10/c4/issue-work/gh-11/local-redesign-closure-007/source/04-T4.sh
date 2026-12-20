cat > tools/t4_chain_audit.py <<'PY'
#!/usr/bin/env python3
# T4: 实链 HV_BUS->U10->U7->U3/Q1->U12->Q2 逐段停能上界表 + 能量预算 + 独立保护支路候选
# 只读 cad/ 与 rc6/evidence/inputs；输出 evidence/T4/
import os, re, csv, json, math, sys, subprocess

OUT = "evidence/T4"
os.makedirs(OUT, exist_ok=True)

def read(p):
    try:
        with open(p, "r", errors="replace") as f:
            return f.read()
    except Exception:
        return ""

# ---------- 1. 从实际网表断言关键引脚 ----------
nets_txt = read("rc6/evidence/inputs/PWR-nets.txt")
nets = {}
for line in nets_txt.splitlines():
    line = line.strip()
    if not line or line.startswith("unconnected"):
        continue
    parts = line.split()
    if parts[0].startswith("/"):
        nets[parts[0]] = parts[1:]

def has(net, pin):
    return pin in nets.get(net, [])

assertions = []
def chk(name, cond, detail):
    assertions.append((name, bool(cond), detail))
    return bool(cond)

chk("HV_BUS_has_R33", has("/HV_BUS", "R33.1"), "/HV_BUS R33.1")
chk("OV_SENSE_1_R33_R34", has("/OV_SENSE_1", "R33.2") and has("/OV_SENSE_1", "R34.1"), "/OV_SENSE_1 R33.2 R34.1")
chk("OV_SENSE_2_R34_R35", has("/OV_SENSE_2", "R34.2") and has("/OV_SENSE_2", "R35.1"), "/OV_SENSE_2 R34.2 R35.1")
chk("OV_SENSE_R35_R36_U10IN-", has("/OV_SENSE", "R35.2") and has("/OV_SENSE", "R36.1") and has("/OV_SENSE", "U10.IN-"), "/OV_SENSE R35.2 R36.1 U10.IN-")
chk("OV_REF_U10IN+_REF", has("/OV_REF", "U10.IN+") and has("/OV_REF", "U10.REF"), "/OV_REF U10.IN+ U10.REF")
chk("CLR_N_U10OUT_U7CLR", has("/CLR_N", "U10.OUT") and has("/CLR_N", "U7.CLR_N"), "/CLR_N U10.OUT U7.CLR_N")
chk("ARMED_U7Q_U3SHDN", has("/ARMED", "U7.Q") and has("/ARMED", "U3.SHDN"), "/ARMED U7.Q U3.SHDN")
chk("DISARMED_U7QN_R22", has("/DISARMED", "U7.Q_N") and has("/DISARMED", "R22.1"), "/DISARMED U7.Q_N R22.1")
chk("DISABLE_BASE_Q1B", has("/DISABLE_BASE", "Q1.B") and has("/DISABLE_BASE", "R22.2"), "/DISABLE_BASE Q1.B R22.2")
chk("BOOST_UVLO_Q1C", has("/BOOST_UVLO", "Q1.C") and has("/BOOST_UVLO", "U12.UVLO"), "/BOOST_UVLO Q1.C U12.UVLO")
chk("GATE_DRV_U12GATE", has("/GATE_DRV", "U12.GATE"), "/GATE_DRV U12.GATE")
chk("BOOST_IN_U3OUT_L2", has("/BOOST_IN", "U3.OUT") and has("/BOOST_IN", "L2.1"), "/BOOST_IN U3.OUT L2.1")
chk("HV_BUS_C32_C33", has("/HV_BUS", "C32.+") and has("/HV_BUS", "C33.1"), "/HV_BUS C32.+ C33.1")
chk("HV_BUS_bleed_R45_R51", all(has("/HV_BUS", f"R{i}.1") for i in (45,47,49,50,51)), "/HV_BUS R45/47/49/50/51.1")
chk("VIN_SW_U3IN", has("/VIN_SW", "U3.IN"), "/VIN_SW U3.IN")
chk("EF_OV_R7_R8_U3OVP", has("/EF_OV", "R7.2") and has("/EF_OV", "R8.1") and has("/EF_OV", "U3.OVP"), "/EF_OV R7.2 R8.1 U3.OVP")
chk("EF_UV_R101_R6_U3UVLO", has("/EF_UV", "R101.2") and has("/EF_UV", "R6.1") and has("/EF_UV", "U3.UVLO"), "/EF_UV R101.2 R6.1 U3.UVLO")
chk("EF_ILIM_R10_U3ILIM", has("/EF_ILIM", "R10.1") and has("/EF_ILIM", "U3.ILIM"), "/EF_ILIM R10.1 U3.ILIM")
chk("EF_DVDT_C12_U3DVDT", has("/EF_DVDT", "C12.1") and has("/EF_DVDT", "U3.DVDT"), "/EF_DVDT C12.1 U3.DVDT")
chk("EF_MODE_R9_U3MODE", has("/EF_MODE", "R9.1") and has("/EF_MODE", "U3.MODE"), "/EF_MODE R9.1 U3.MODE")
chk("BOOST_FB_R31_R32_U12FB", has("/BOOST_FB", "R31.2") and has("/BOOST_FB", "R32.1") and has("/BOOST_FB", "U12.FB"), "/BOOST_FB R31.2 R32.1 U12.FB")
chk("BOOST_CS_C27_R27_U12CS", has("/BOOST_CS", "C27.1") and has("/BOOST_CS", "R27.2") and has("/BOOST_CS", "U12.CS"), "/BOOST_CS C27.1 R27.2 U12.CS")
chk("BOOST_COMP_C29_R28_U12COMP", has("/BOOST_COMP", "C29.1") and has("/BOOST_COMP", "R28.1") and has("/BOOST_COMP", "U12.COMP"), "/BOOST_COMP C29.1 R28.1 U12.COMP")
chk("BOOST_RT_R19_U12RT", has("/BOOST_RT", "R19.1") and has("/BOOST_RT", "U12.RT"), "/BOOST_RT R19.1 U12.RT")
chk("BOOST_SS_C26_U12SS", has("/BOOST_SS", "C26.1") and has("/BOOST_SS", "U12.SS"), "/BOOST_SS C26.1 U12.SS")
chk("BOOST_BIAS_C24_D4_U12BIAS", has("/BOOST_BIAS", "C24.1") and has("/BOOST_BIAS", "D4.K") and has("/BOOST_BIAS", "U12.BIAS"), "/BOOST_BIAS C24.1 D4.K U12.BIAS")
chk("GATE_BIAS_C25_D5_U12VCC", has("/GATE_BIAS", "C25.1") and has("/GATE_BIAS", "D5.K") and has("/GATE_BIAS", "U12.VCC"), "/GATE_BIAS C25.1 D5.K U12.VCC")
chk("BIAS_12V_C23_D5_R18_U11OUT", has("/BIAS_12V", "C23.1") and has("/BIAS_12V", "D5.A") and has("/BIAS_12V", "R18.1") and has("/BIAS_12V", "U11.OUT"), "/BIAS_12V C23.1 D5.A R18.1 U11.OUT")
chk("ARM_EDGE_U6_U7CLK", has("/ARM_EDGE", "U6.Y") and has("/ARM_EDGE", "U7.CLK"), "/ARM_EDGE U6.Y U7.CLK")
chk("BUS_OK_R41_U13_U14", has("/BUS_OK", "R41.1") and has("/BUS_OK", "U13.OUT") and has("/BUS_OK", "U14.A"), "/BUS_OK R41.1 U13.OUT U14.A")
chk("HV_READY_J3_U14Y", has("/HV_READY", "J3.5") and has("/HV_READY", "U14.Y"), "/HV_READY J3.5 U14.Y")
chk("SEEN_BUS_R54_U15Q_U18A", has("/SEEN_BUS", "R54.1") and has("/SEEN_BUS", "U15.Q") and has("/SEEN_BUS", "U18.A"), "/SEEN_BUS R54.1 U15.Q U18.A")
chk("BUS_QUALIFIED_U15CLK_U16Y_U17A", has("/BUS_QUALIFIED", "U15.CLK") and has("/BUS_QUALIFIED", "U16.Y") and has("/BUS_QUALIFIED", "U17.A"), "/BUS_QUALIFIED U15.CLK U16.Y U17.A")

# ---------- 2. 从 BOM 确认 U10 型号 ----------
bom = read("cad/BOM.csv")
u10_rows = [l for l in bom.splitlines() if re.search(r'(^|,|\")U10(,|\")', l)]
u10_mpn = ""
for l in u10_rows:
    u10_mpn += l + "\n"
with open(f"{OUT}/u10_mpn.txt", "w") as f:
    f.write(u10_mpn if u10_mpn else "U10 not found in BOM.csv\n")

# 尝试从原理图/网表/refs 找 U10 型号
sch = read("cad/NXT-PWR.kicad_sch")
u10_sch = ""
for m in re.finditer(r'U10', sch):
    s = max(0, m.start()-200); e = min(len(sch), m.end()+400)
    u10_sch += sch[s:e] + "\n---\n"
with open(f"{OUT}/u10_sch_ctx.txt", "w") as f:
    f.write(u10_sch[:20000])

# ---------- 3. 数值表 ----------
# 基准/比较器假设（来自 rc6/evidence/T4v2/numeric.csv，标注为假设）
VREF_NOM = 1.242
VREF_TOL = 0.015   # 1.223..1.260 => ±0.015
VREF_TC = 100e-6   # /°C
DT = 100.0
VREF_LO = VREF_NOM - VREF_TOL - VREF_TC*DT*VREF_NOM
VREF_HI = VREF_NOM + VREF_TOL + VREF_TC*DT*VREF_NOM
VOS = 0.009
HYST = 0.008
R33 = R34 = R35 = 499e3
R36 = 10e3
RTOL = 0.001
Rup_nom = 3*R33
Rup_min = 3*R33*(1-RTOL)
Rup_max = 3*R33*(1+RTOL)
R36_min = R36*(1-RTOL)
R36_max = R36*(1+RTOL)
k_nom = R36/(Rup_nom+R36)
k_min = R36_min/(Rup_max+R36_min)
k_max = R36_max/(Rup_min+R36_max)
# 阈值: Vbus*k = Vref ± VOS ± HYST
V_OV_NOM = VREF_NOM/k_nom
V_OV_MIN = (VREF_LO - VOS - HYST)/k_max
V_OV_MAX = (VREF_HI + VOS + HYST)/k_min

C32_NOM = 4.7e-6; C32_TOL = 0.20
C33_NOM = 1.0e-6; C33_TOL = 0.20
Cbus_min = C32_NOM*(1-C32_TOL) + C33_NOM*(1-C33_TOL)
Cbus_max = C32_NOM*(1+C32_TOL) + C33_NOM*(1+C33_TOL)
L2_NOM = 220e-6; L2_TOL = 0.10
L2_min = L2_NOM*(1-L2_TOL); L2_max = L2_NOM*(1+L2_TOL)
I_SCAN = [0.5,1,2,3,4,5]
E_L2_max = max(0.5*L2_max*i*i for i in I_SCAN)
E_Cbus_200 = 0.5*Cbus_max*200**2
E_Cbus_195 = 0.5*Cbus_max*195**2
E_Cbus_185 = 0.5*Cbus_max*185**2
Rbleed = 220e3
tau_bleed = Rbleed*Cbus_max
t_bleed_200_60 = -tau_bleed*math.log(60/200)

# 独立增补假设（仅设计假设，非实装）
V_IND_NOM = 190.0
V_IND_TOL = 0.02
V_IND_MIN = V_IND_NOM*(1-V_IND_TOL)
V_IND_MAX = V_IND_NOM*(1+V_IND_TOL)

rows = [
 ("VREF_LO", VREF_LO, "V", "1.242-0.015-100ppm/°C*100°C 假设"),
 ("VREF_HI", VREF_HI, "V", "1.242+0.015+100ppm/°C*100°C 假设"),
 ("k_nom", k_nom, "-", "R36/(3*499k+10k)"),
 ("k_min", k_min, "-", "R36-0.1%, 上臂+0.1%"),
 ("k_max", k_max, "-", "R36+0.1%, 上臂-0.1%"),
 ("V_OV_NOM", V_OV_NOM, "V", "标称阈值"),
 ("V_OV_MIN", V_OV_MIN, "V", "最坏下限"),
 ("V_OV_MAX", V_OV_MAX, "V", "最坏上限"),
 ("V_OV_IN_173_200", int(173.8 <= V_OV_MIN and V_OV_MAX <= 200.0), "bool", "极值是否在173.8~200V"),
 ("C_bus_min", Cbus_min, "F", "C32-20%+C33-20%"),
 ("C_bus_max", Cbus_max, "F", "C32+20%+C33+20%"),
 ("L2_min", L2_min, "H", "220uH-10%"),
 ("L2_max", L2_max, "H", "220uH+10%"),
 ("E_L2_max", E_L2_max, "J", "0.5*L2max*Imax^2, I扫描0.5..5A"),
 ("E_Cbus_200", E_Cbus_200, "J", "0.5*Cbusmax*200^2"),
 ("E_Cbus_195", E_Cbus_195, "J", "0.5*Cbusmax*195^2"),
 ("E_Cbus_185", E_Cbus_185, "J", "0.5*Cbusmax*185^2"),
 ("tau_bleed", tau_bleed, "s", "220k*Cbusmax"),
 ("t_bleed_200_60", t_bleed_200_60, "s", "RC估算, 不含负载"),
 ("T_U10_OD", "N/A", "s", "开漏无上界, 不可套推挽4us"),
 ("T_U7_CLR_Q", 7.9e-9, "s", "3.3V±0.3,125°C,max"),
 ("T_U3_FLT_TYP", 1e-5, "s", "典型, 不等于OUT切断"),
 ("T_U12_SLEEP_TYP", 3.5e-5, "s", "典型, 不是停脉冲保证"),
 ("T_5MS", 5e-3, "s", "仅敏感性, 非停止上界"),
 ("V_IND_MIN", V_IND_MIN, "V", "独立增补假设下限"),
 ("V_IND_MAX", V_IND_MAX, "V", "独立增补假设上限"),
 ("IND_IN_RANGE", int(185.0 <= V_IND_MIN and V_IND_MAX <= 195.0), "bool", "是否在185..195V"),
 ("IND_IN_173_200", int(173.8 <= V_IND_MIN and V_IND_MAX <= 200.0), "bool", "是否在173.8~200V"),
]
with open(f"{OUT}/numeric.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["item","value","unit","note"]); w.writerows(rows)

# ---------- 4. 逐段停能上界表 ----------
# 每段: 段名, 起点, 终点, 保证最大(s), 典型(s), 未知/说明, 依据
chain = [
 ("S1","HV_BUS","U10.IN-","N/A","N/A","分压网络无延迟, 但阈值精度未知(见numeric)","R33-R36 分压; 无源"),
 ("S2","U10.IN-","U10.OUT","N/A","N/A","开漏输出无传播延迟上界; 上拉缺失/慢","U10 开漏; 不可套推挽4us"),
 ("S3","U10.OUT","U7.CLR_N","N/A","N/A","CLR_N 共享网络, 传播取决于U10","/CLR_N 共享"),
 ("S4","U7.CLR_N","U7.Q","7.9e-9","N/A","异步CLR->Q max 7.9ns(3.3V±0.3,125°C)","U7 数据手册假设"),
 ("S5","U7.Q","U3.SHDN","N/A","N/A","/ARMED 网络, 无额外延迟器件","/ARMED U7.Q U3.SHDN"),
 ("S6","U3.SHDN","U3.OUT","N/A","1e-5","FLT典型10us不等于OUT切断; SHDN->OUT无保证","U3 FLT典型"),
 ("S7","U3.OUT","Q1.C","N/A","N/A","/BOOST_UVLO 经Q1; Q1单故障短路/开路","Q1.C /BOOST_UVLO"),
 ("S8","Q1.C","U12.UVLO","N/A","N/A","Q1 开关; 无延迟保证","Q1 单故障"),
 ("S9","U12.UVLO","U12.GATE","N/A","3.5e-5","U12休眠35us典型, 不是停脉冲保证","U12 SLEEP典型"),
 ("S10","U12.GATE","Q2","N/A","N/A","GATE_DRV 经R24; Q2单故障短路/开路","/GATE_DRV R24 U12.GATE"),
]
with open(f"{OUT}/chain_bounds.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["seg","from","to","t_max_guaranteed_s","t_typ_s","unknown_note","basis"]); w.writerows(chain)

# ---------- 5. 故障模式表 ----------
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
]
with open(f"{OUT}/faults.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["id","fault","mechanism","effect","status","note"]); w.writerows(faults)

# ---------- 6. 独立保护支路候选（可计算/可仿真，非实装） ----------
# 候选: 独立基准 + 独立比较器(推挽/开漏带上拉) + 独立锁存 + 独立执行器(串联断能)
# 给出差距: 需要原厂保证值
cand = [
 ("C1","独立基准","TL431/REF3033 等","需原厂Vref精度/温漂保证值","未确认型号"),
 ("C2","独立比较器","推挽输出比较器(如TLV3201)","需传播延迟max保证值","未确认型号"),
 ("C3","独立锁存","SR锁存/触发器","需CLR->Q max保证值","未确认型号"),
 ("C4","独立执行器","串联MOS/继电器断能","需动作时间max与失效模式","未确认型号"),
 ("C5","独立供电","独立LDO/隔离","需共因失效分析","未确认型号"),
]
with open(f"{OUT}/independent_branch_candidates.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["id","function","candidate","gap","status"]); w.writerows(cand)

# ---------- 7. 断言结果 ----------
with open(f"{OUT}/assertions.txt","w") as f:
    for n,c,d in assertions:
        f.write(f"{'PASS' if c else 'FAIL'} {n} :: {d}\n")
failed = [n for n,c,d in assertions if not c]

# ---------- 8. 结论 ----------
with open(f"{OUT}/conclusion_zh.md","w") as f:
    f.write("# T4 实链停能上界与能量预算（全部 HOLD，仅设计假设，未实装）\n\n")
    f.write("## 断言\n")
    f.write(f"- 通过 {sum(1 for _,c,_ in assertions if c)}/{len(assertions)}；失败: {failed}\n\n")
    f.write("## 已证（由实际网表引脚断言与数据手册数值复算）\n")
    f.write(f"- OV 阈值最坏极值: {V_OV_MIN:.2f}..{V_OV_MAX:.2f} V；在173.8~200V: {173.8<=V_OV_MIN and V_OV_MAX<=200}\n")
    f.write(f"- 独立增补假设极值: {V_IND_MIN:.2f}..{V_IND_MAX:.2f} V；在185~195V: {185<=V_IND_MIN and V_IND_MAX<=195}\n")
    f.write(f"- 母线储能(200V, Cmax): {E_Cbus_200:.4f} J；电感尾能(L2max,5A): {E_L2_max:.4f} J\n")
    f.write(f"- 泄放RC: tau={tau_bleed:.3f}s, 200->60V约{t_bleed_200_60:.3f}s（不含负载）\n\n")
    f.write("## 逐段停能上界\n")
    f.write("- 见 chain_bounds.csv；S2(U10开漏)、S6(U3 SHDN->OUT)、S9(U12休眠) 无保证最大上界。\n")
    f.write("- 5ms 仅敏感性，不是停止上界；不得把储能当上界。\n\n")
    f.write("## 假设（非实测，全部 HOLD）\n")
    f.write("- 基准1.242V±0.015V、100ppm/°C、VOS±9mV、迟滞±8mV；R33-35=499k、R36=10k ±0.1%。\n")
    f.write("- U10开漏无传播延迟上界；U7 CLR->Q 7.9ns max；U3 FLT 10us典型；U12休眠35us典型。\n")
    f.write("- 电感L2=220uH±10%电流扫描；C32±20%+C33；残压与泄放单支路。\n\n")
    f.write("## 独立保护支路候选（非实装）\n")
    f.write("- 见 independent_branch_candidates.csv；需独立基准/比较器/锁存/执行器/供电，不共用CLR_N、Q1。\n")
    f.write("- 差距：具体器件原厂保证值不足，需 /work/request.txt 取 datasheet。\n\n")
    f.write("## 结论\n")
    f.write("- 无停止上界，不宣称已实装，全部 HOLD。\n")

# ---------- 9. status.md ----------
status = "PASS" if not failed else "PARTIAL"
with open(f"{OUT}/status.md","w") as f:
    f.write(f"{status}\n")
    f.write(f"依据：tools/t4_chain_audit.py 断言 {sum(1 for _,c,_ in assertions if c)}/{len(assertions)} 通过；输出 numeric.csv/chain_bounds.csv/faults.csv/independent_branch_candidates.csv/u10_mpn.txt。\n")
    if failed:
        f.write(f"阻塞：断言失败 {failed}。\n")
    f.write("阻塞：U10 型号未确认（见 u10_mpn.txt/u10_sch_ctx.txt），无法写精确原厂 datasheet URL 到 /work/request.txt；Vref/失调/迟滞/温漂/开漏传播延迟缺保证值；动态裕量仅能量法假设。\n")
    f.write("最短解法：从 BOM/原理图确认 U10 型号后写 /work/request.txt（最多2项精确原厂公开 datasheet https PDF URL），取回后复核阈值与传播延迟。\n")

print("ASSERTIONS", sum(1 for _,c,_ in assertions if c), "/", len(assertions), "FAILED", failed)
print("V_OV", round(V_OV_MIN,2), round(V_OV_MAX,2), "IN", 173.8<=V_OV_MIN and V_OV_MAX<=200)
print("V_IND", round(V_IND_MIN,2), round(V_IND_MAX,2), "IN185_195", 185<=V_IND_MIN and V_IND_MAX<=195)
print("E_Cbus_200", round(E_Cbus_200,4), "E_L2_max", round(E_L2_max,4), "tau", round(tau_bleed,3))
print("U10_MPN_LINES", len(u10_rows))
print("STATUS", status)
PY
python3 tools/t4_chain_audit.py
echo "--- u10_mpn.txt ---"
cat evidence/T4/u10_mpn.txt
echo "--- assertions ---"
cat evidence/T4/assertions.txt
echo "--- status ---"
cat evidence/T4/status.md
echo "--- chain_bounds ---"
cat evidence/T4/chain_bounds.csv
echo "--- numeric ---"
cat evidence/T4/numeric.csv
echo "--- candidates ---"
cat evidence/T4/independent_branch_candidates.csv
echo "--- u10_sch_ctx head ---"
head -c 3000 evidence/T4/u10_sch_ctx.txt
echo
echo "--- BOM U10 grep ---"
grep -n "U10" cad/BOM.csv | head -20 || true
echo "--- refs U10 grep ---"
grep -rn "U10" refs/ 2>/dev/null | head -20 || true
echo "--- ed U10 grep ---"
grep -rn "U10" ed/ 2>/dev/null | head -20 || true
echo "--- web U10 grep ---"
grep -rn "U10" web/ 2>/dev/null | head -20 || true
echo "--- rc6 T4v2 u10 ---"
cat rc6/evidence/T4v2/u10_mpn.txt 2>/dev/null || true
echo "--- rc6 T4 u10 ---"
cat rc6/evidence/T4/u10_mpn.txt 2>/dev/null || true
echo "--- request.txt ---"
cat /work/request.txt 2>/dev/null || echo "no request.txt"
echo "--- incoming ---"
ls -la incoming/ 2>/dev/null || echo "no incoming"
echo "--- cad status ---"
ls -la cad/*.kicad_pcb cad/*.kicad_sch 2>/dev/null | head
echo "--- git/regression marker ---"
ls -la .regression 2>/dev/null || true
cat .regression 2>/dev/null | head -20 || true
echo "--- logs ---"
ls -la logs/ 2>/dev/null | tail -10 || true
echo "--- DONE T4 ---"