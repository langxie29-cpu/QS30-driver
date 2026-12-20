cat > tools/t3_cap_qual.py <<'PY'
import os, json, math, csv, subprocess, glob, re
import numpy as np

OUT="evidence/T3"
os.makedirs(OUT, exist_ok=True)
os.makedirs("evidence/T3/status", exist_ok=True)

# ---------- 1. 核对 C33 实件（从当前 CAD 与 BOM 读取，不假设） ----------
def find_files():
    res={}
    for pat in ["cad/*.kicad_pcb","cad/*.kicad_sch","cad/BOM.csv","cad/*.kicad_pro","cad/*.kicad_dru"]:
        res[pat]=sorted(glob.glob(pat))
    return res
files=find_files()
print("FILES:", json.dumps(files, ensure_ascii=False))

# 从 BOM 找 C32/C33
bom_rows=[]
for b in files["cad/BOM.csv"]:
    with open(b, newline="", encoding="utf-8", errors="replace") as f:
        r=csv.reader(f)
        for row in r:
            bom_rows.append(row)
print("BOM_HEAD:", bom_rows[:3])
c32=[r for r in bom_rows if any("C32" in c for c in r)]
c33=[r for r in bom_rows if any("C33" in c for c in r)]
print("BOM_C32:", c32)
print("BOM_C33:", c33)

# 从 pcb 文本提取 C32/C33 封装与网络（只读文本解析，不执行）
pcb_txt=""
for p in files["cad/*.kicad_pcb"]:
    pcb_txt+=open(p, encoding="utf-8", errors="replace").read()
def extract_fp(ref):
    # 找 (footprint ... (property "Reference" "C32" ... 或 (fp_text reference "C32"
    out=[]
    for m in re.finditer(r'\(footprint\s+"([^"]+)"', pcb_txt):
        start=m.start()
        seg=pcb_txt[start:start+4000]
        if f'"{ref}"' in seg:
            out.append((m.group(1), seg[:1200]))
    return out
for ref in ["C32","C33"]:
    fps=extract_fp(ref)
    print(f"PCB_{ref}_COUNT:", len(fps))
    for fp,seg in fps[:2]:
        print(f"PCB_{ref}_FP:", fp)
        # 提取网络
        nets=re.findall(r'\(net\s+(\d+)\s+"([^"]+)"\)', seg)
        print(f"PCB_{ref}_NETS:", nets[:8])
        pads=re.findall(r'\(pad\s+"([^"]*)"\s+(\w+)\s+(\w+)', seg)
        print(f"PCB_{ref}_PADS:", pads[:8])

# ---------- 2. 读取 refs 中 BXC 系列资料文本（只读） ----------
ref_txts=sorted(glob.glob("refs/*.txt"))+sorted(glob.glob("refs/**/*.txt", recursive=True))
print("REF_TXTS:", ref_txts[:20])
bxc_hits=[]
for t in ref_txts:
    try:
        s=open(t, encoding="utf-8", errors="replace").read()
    except Exception:
        continue
    if "BXC" in s or "400BXC" in s:
        bxc_hits.append(t)
print("BXC_TXT_HITS:", bxc_hits)
# 提取 ESR / tanδ / ripple / impedance 相关行
kw=re.compile(r'(ESR|tan\s*δ|tanδ|dissipation|impedance|ripple|纹波|损耗|阻抗|100\s*kHz|120\s*Hz|105)', re.I)
for t in bxc_hits[:5]:
    s=open(t, encoding="utf-8", errors="replace").read()
    lines=[ln.strip() for ln in s.splitlines() if kw.search(ln)]
    print(f"BXC_LINES[{t}]:", lines[:40])

# ---------- 3. 带条件计算：高频 ESR/阻抗范围、频谱分流、纹波、损耗温升边界、公差净空 ----------
# 已知/继承参数（来自 RC006 证据，标注来源）
Cnom=4.7e-6; tol=0.20
Cmin=Cnom*(1-tol); Cmax=Cnom*(1+tol)
tand_120=0.20
f120=120.0
ESR_120_ub=tand_120/(2*math.pi*f120*Cmin)   # 仅120Hz上界，禁止套高频
Vbus=173.8
Vrated=400.0
I_rated_120=0.044
I_rated_hf=0.220
T_rated=105.0
life_h=10000.0
D=10.0; L=16.0; Dmax=10.5; Lmax=18.0

# 高频 ESR 未知 -> 做参数化范围（条件计算，非实测）
# 假设高频 ESR 相对 120Hz 上界的折减系数 k_hf ∈ {1.0, 0.5, 0.2, 0.1, 0.05}
# 并给出对应 100kHz 阻抗 |Z| ≈ sqrt(ESR_hf^2 + (1/(2πfC))^2)
f_hf=100e3
Xc_hf=1.0/(2*math.pi*f_hf*Cmin)
k_list=[1.0,0.5,0.2,0.1,0.05]
hf_rows=[]
for k in k_list:
    esr_hf=k*ESR_120_ub
    Z=math.sqrt(esr_hf**2+Xc_hf**2)
    hf_rows.append([k,esr_hf,Xc_hf,Z])
with open(f"{OUT}/hf_esr_range.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["k_hf_vs_120Hz_ub","ESR_hf_ohm","Xc_100kHz_ohm","Z_100kHz_ohm"]); w.writerows(hf_rows)
print("HF_ESR_RANGE:", hf_rows)

# 频谱分流：矩形电流假设（占空比0.14），谐波 RMS 分布
# i(t) 矩形脉冲，幅值 Ipk，占空比 d，周期 T=1/f_line
# 谐波 n 的 RMS 分量 I_n = Ipk * sqrt(2*d) * |sin(n*pi*d)/(n*pi*d)|  (近似)
# 总 RMS = Ipk*sqrt(d*(1-d))  (交流分量)
d=0.14
def rect_harm_rms(Ipk, n, d):
    if n==0: return Ipk*d
    return Ipk*math.sqrt(2*d)*abs(math.sin(n*math.pi*d)/(n*math.pi*d))
# 用 P 反推 Ipk: Iavg=P/Vbus=Ipk*d -> Ipk=Iavg/d
spec_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    # 前 50 次谐波
    harms=[rect_harm_rms(Ipk,n,d) for n in range(1,51)]
    # 高频段(>1kHz, 假设基波 100Hz) 能量占比
    f0=100.0
    hf_energy=sum(h**2 for n,h in enumerate(harms,1) if n*f0>1000)
    tot_energy=sum(h**2 for h in harms)
    frac_hf=hf_energy/tot_energy if tot_energy>0 else 0
    spec_rows.append([P,Iavg,Ipk,Irms_ac,frac_hf])
with open(f"{OUT}/spectrum_sharing.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Iavg_A","Ipk_A","Irms_ac_A","frac_energy_gt1kHz"]); w.writerows(spec_rows)
print("SPECTRUM:", spec_rows)

# 纹波与损耗温升边界（条件计算）
# 纹波电压 Vpp ≈ Irms_ac * ESR_hf (高频主导) + Iavg/(2πfC) (低频)
# 损耗 P_loss = Irms_ac^2 * ESR_hf
# 温升 ΔT 未知热阻 -> 给 Rth 参数化范围 {10,20,40,80} K/W
ripple_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    for k in k_list:
        esr_hf=k*ESR_120_ub
        Vpp_hf=Irms_ac*esr_hf
        Vpp_lf=Iavg/(2*math.pi*120.0*Cmin)
        P_loss=Irms_ac**2*esr_hf
        for Rth in [10,20,40,80]:
            dT=P_loss*Rth
            ripple_rows.append([P,Irms_ac,k,esr_hf,Vpp_hf,Vpp_lf,P_loss,Rth,dT])
with open(f"{OUT}/ripple_loss_thermal.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","k_hf","ESR_hf_ohm","Vpp_hf_V","Vpp_lf_V","P_loss_W","Rth_K_per_W","dT_K"]); w.writerows(ripple_rows)
print("RIPPLE_LOSS_THERMAL_ROWS:", len(ripple_rows))

# 公差净空：C 容差 ±20%，ESR 未知，纹波额定 220mA@100kHz
# 净空 = 额定 - 实际 Irms_ac
clear_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus; Ipk=Iavg/d; Irms_ac=Ipk*math.sqrt(d*(1-d))
    margin_hf=I_rated_hf-Irms_ac
    margin_120=I_rated_120-Irms_ac
    clear_rows.append([P,Irms_ac,margin_hf,margin_120,Irms_ac<=I_rated_hf,Irms_ac<=I_rated_120])
with open(f"{OUT}/tolerance_clearance.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","margin_vs_220mA_A","margin_vs_44mA_A","pass_220mA","pass_44mA"]); w.writerows(clear_rows)
print("CLEARANCE:", clear_rows)

# ---------- 4. 写 status.md ----------
status=f"""PARTIAL
依据:
- C32 实件核对: BOM={c32}; PCB封装={extract_fp('C32')[:1]}
- C33 实件核对: BOM={c33}; PCB封装={extract_fp('C33')[:1]}
- refs 中 BXC 文本命中: {bxc_hits}
- 高频 ESR 未知，已做 k_hf 参数化范围计算 (hf_esr_range.csv)
- 频谱分流/纹波/损耗温升/公差净空已带条件计算 (spectrum_sharing.csv, ripple_loss_thermal.csv, tolerance_clearance.csv)
具体阻塞:
- 原厂 datasheet 未提供 100kHz ESR/阻抗实测范围，仅 120Hz tanδ 上界 {ESR_120_ub:.2f} Ω，禁止套用高频
- 热阻 Rth 未知，温升仅参数化边界，不能判定
- C33 实件参数需从 BOM/PCB 确认（见上）
最短解法:
- 若需可信高频 ESR，写 /work/request.txt 请求原厂 datasheet PDF（最多2项）
- EVT 实测 100kHz 阻抗与温升
"""
open(f"{OUT}/status.md","w").write(status)
print("STATUS_WRITTEN")
PY
python3 tools/t3_cap_qual.py
echo "---STATUS---"
cat evidence/T3/status.md
echo "---FILES---"
ls -la evidence/T3/</｜DSML｜ parameter>
<｜DSML｜ parameter name="command" string="true">cat > tools/t3_cap_qual.py <<'PY'
import os, json, math, csv, glob, re
import numpy as np

OUT="evidence/T3"
os.makedirs(OUT, exist_ok=True)

def find_files():
    res={}
    for pat in ["cad/*.kicad_pcb","cad/*.kicad_sch","cad/BOM.csv","cad/*.kicad_pro","cad/*.kicad_dru"]:
        res[pat]=sorted(glob.glob(pat))
    return res
files=find_files()
print("FILES:", json.dumps(files, ensure_ascii=False))

bom_rows=[]
for b in files["cad/BOM.csv"]:
    with open(b, newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            bom_rows.append(row)
print("BOM_HEAD:", bom_rows[:3])
c32=[r for r in bom_rows if any("C32" in c for c in r)]
c33=[r for r in bom_rows if any("C33" in c for c in r)]
print("BOM_C32:", c32)
print("BOM_C33:", c33)

pcb_txt=""
for p in files["cad/*.kicad_pcb"]:
    pcb_txt+=open(p, encoding="utf-8", errors="replace").read()
def extract_fp(ref):
    out=[]
    for m in re.finditer(r'\(footprint\s+"([^"]+)"', pcb_txt):
        start=m.start()
        seg=pcb_txt[start:start+4000]
        if f'"{ref}"' in seg:
            out.append((m.group(1), seg[:1200]))
    return out
for ref in ["C32","C33"]:
    fps=extract_fp(ref)
    print(f"PCB_{ref}_COUNT:", len(fps))
    for fp,seg in fps[:2]:
        print(f"PCB_{ref}_FP:", fp)
        nets=re.findall(r'\(net\s+(\d+)\s+"([^"]+)"\)', seg)
        print(f"PCB_{ref}_NETS:", nets[:8])
        pads=re.findall(r'\(pad\s+"([^"]*)"\s+(\w+)\s+(\w+)', seg)
        print(f"PCB_{ref}_PADS:", pads[:8])

ref_txts=sorted(glob.glob("refs/*.txt"))+sorted(glob.glob("refs/**/*.txt", recursive=True))
print("REF_TXTS:", ref_txts[:20])
bxc_hits=[]
for t in ref_txts:
    try:
        s=open(t, encoding="utf-8", errors="replace").read()
    except Exception:
        continue
    if "BXC" in s or "400BXC" in s:
        bxc_hits.append(t)
print("BXC_TXT_HITS:", bxc_hits)
kw=re.compile(r'(ESR|tan\s*δ|tanδ|dissipation|impedance|ripple|纹波|损耗|阻抗|100\s*kHz|120\s*Hz|105)', re.I)
for t in bxc_hits[:5]:
    s=open(t, encoding="utf-8", errors="replace").read()
    lines=[ln.strip() for ln in s.splitlines() if kw.search(ln)]
    print(f"BXC_LINES[{t}]:", lines[:40])

Cnom=4.7e-6; tol=0.20
Cmin=Cnom*(1-tol); Cmax=Cnom*(1+tol)
tand_120=0.20
f120=120.0
ESR_120_ub=tand_120/(2*math.pi*f120*Cmin)
Vbus=173.8
Vrated=400.0
I_rated_120=0.044
I_rated_hf=0.220
T_rated=105.0
life_h=10000.0
D=10.0; L=16.0; Dmax=10.5; Lmax=18.0

f_hf=100e3
Xc_hf=1.0/(2*math.pi*f_hf*Cmin)
k_list=[1.0,0.5,0.2,0.1,0.05]
hf_rows=[]
for k in k_list:
    esr_hf=k*ESR_120_ub
    Z=math.sqrt(esr_hf**2+Xc_hf**2)
    hf_rows.append([k,esr_hf,Xc_hf,Z])
with open(f"{OUT}/hf_esr_range.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["k_hf_vs_120Hz_ub","ESR_hf_ohm","Xc_100kHz_ohm","Z_100kHz_ohm"]); w.writerows(hf_rows)
print("HF_ESR_RANGE:", hf_rows)

d=0.14
def rect_harm_rms(Ipk, n, d):
    if n==0: return Ipk*d
    return Ipk*math.sqrt(2*d)*abs(math.sin(n*math.pi*d)/(n*math.pi*d))
spec_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    harms=[rect_harm_rms(Ipk,n,d) for n in range(1,51)]
    f0=100.0
    hf_energy=sum(h**2 for n,h in enumerate(harms,1) if n*f0>1000)
    tot_energy=sum(h**2 for h in harms)
    frac_hf=hf_energy/tot_energy if tot_energy>0 else 0
    spec_rows.append([P,Iavg,Ipk,Irms_ac,frac_hf])
with open(f"{OUT}/spectrum_sharing.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Iavg_A","Ipk_A","Irms_ac_A","frac_energy_gt1kHz"]); w.writerows(spec_rows)
print("SPECTRUM:", spec_rows)

ripple_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    for k in k_list:
        esr_hf=k*ESR_120_ub
        Vpp_hf=Irms_ac*esr_hf
        Vpp_lf=Iavg/(2*math.pi*120.0*Cmin)
        P_loss=Irms_ac**2*esr_hf
        for Rth in [10,20,40,80]:
            dT=P_loss*Rth
            ripple_rows.append([P,Irms_ac,k,esr_hf,Vpp_hf,Vpp_lf,P_loss,Rth,dT])
with open(f"{OUT}/ripple_loss_thermal.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","k_hf","ESR_hf_ohm","Vpp_hf_V","Vpp_lf_V","P_loss_W","Rth_K_per_W","dT_K"]); w.writerows(ripple_rows)
print("RIPPLE_LOSS_THERMAL_ROWS:", len(ripple_rows))

clear_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus; Ipk=Iavg/d; Irms_ac=Ipk*math.sqrt(d*(1-d))
    margin_hf=I_rated_hf-Irms_ac
    margin_120=I_rated_120-Irms_ac
    clear_rows.append([P,Irms_ac,margin_hf,margin_120,Irms_ac<=I_rated_hf,Irms_ac<=I_rated_120])
with open(f"{OUT}/tolerance_clearance.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","margin_vs_220mA_A","margin_vs_44mA_A","pass_220mA","pass_44mA"]); w.writerows(clear_rows)
print("CLEARANCE:", clear_rows)

status=f"""PARTIAL
依据:
- C32 实件核对: BOM={c32}; PCB封装={extract_fp('C32')[:1]}
- C33 实件核对: BOM={c33}; PCB封装={extract_fp('C33')[:1]}
- refs 中 BXC 文本命中: {bxc_hits}
- 高频 ESR 未知，已做 k_hf 参数化范围计算 (hf_esr_range.csv)
- 频谱分流/纹波/损耗温升/公差净空已带条件计算 (spectrum_sharing.csv, ripple_loss_thermal.csv, tolerance_clearance.csv)
具体阻塞:
- 原厂 datasheet 未提供 100kHz ESR/阻抗实测范围，仅 120Hz tanδ 上界 {ESR_120_ub:.2f} Ω，禁止套用高频
- 热阻 Rth 未知，温升仅参数化边界，不能判定
- C33 实件参数需从 BOM/PCB 确认（见上）
最短解法:
- 若需可信高频 ESR，写 /work/request.txt 请求原厂 datasheet PDF（最多2项）
- EVT 实测 100kHz 阻抗与温升
"""
open(f"{OUT}/status.md","w").write(status)
print("STATUS_WRITTEN")
PY
python3 tools/t3_cap_qual.py
echo "---STATUS---"
cat evidence/T3/status.md
echo "---FILES---"
ls -la evidence/T3/</｜DSML｜ parameter>
<｜DSML｜ parameter name="command" string="true">cat > tools/t3_cap_qual.py <<'PY'
import os, json, math, csv, glob, re
import numpy as np

OUT="evidence/T3"
os.makedirs(OUT, exist_ok=True)

def find_files():
    res={}
    for pat in ["cad/*.kicad_pcb","cad/*.kicad_sch","cad/BOM.csv","cad/*.kicad_pro","cad/*.kicad_dru"]:
        res[pat]=sorted(glob.glob(pat))
    return res
files=find_files()
print("FILES:", json.dumps(files, ensure_ascii=False))

bom_rows=[]
for b in files["cad/BOM.csv"]:
    with open(b, newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            bom_rows.append(row)
print("BOM_HEAD:", bom_rows[:3])
c32=[r for r in bom_rows if any("C32" in c for c in r)]
c33=[r for r in bom_rows if any("C33" in c for c in r)]
print("BOM_C32:", c32)
print("BOM_C33:", c33)

pcb_txt=""
for p in files["cad/*.kicad_pcb"]:
    pcb_txt+=open(p, encoding="utf-8", errors="replace").read()
def extract_fp(ref):
    out=[]
    for m in re.finditer(r'\(footprint\s+"([^"]+)"', pcb_txt):
        start=m.start()
        seg=pcb_txt[start:start+4000]
        if f'"{ref}"' in seg:
            out.append((m.group(1), seg[:1200]))
    return out
for ref in ["C32","C33"]:
    fps=extract_fp(ref)
    print(f"PCB_{ref}_COUNT:", len(fps))
    for fp,seg in fps[:2]:
        print(f"PCB_{ref}_FP:", fp)
        nets=re.findall(r'\(net\s+(\d+)\s+"([^"]+)"\)', seg)
        print(f"PCB_{ref}_NETS:", nets[:8])
        pads=re.findall(r'\(pad\s+"([^"]*)"\s+(\w+)\s+(\w+)', seg)
        print(f"PCB_{ref}_PADS:", pads[:8])

ref_txts=sorted(glob.glob("refs/*.txt"))+sorted(glob.glob("refs/**/*.txt", recursive=True))
print("REF_TXTS:", ref_txts[:20])
bxc_hits=[]
for t in ref_txts:
    try:
        s=open(t, encoding="utf-8", errors="replace").read()
    except Exception:
        continue
    if "BXC" in s or "400BXC" in s:
        bxc_hits.append(t)
print("BXC_TXT_HITS:", bxc_hits)
kw=re.compile(r'(ESR|tan\s*δ|tanδ|dissipation|impedance|ripple|纹波|损耗|阻抗|100\s*kHz|120\s*Hz|105)', re.I)
for t in bxc_hits[:5]:
    s=open(t, encoding="utf-8", errors="replace").read()
    lines=[ln.strip() for ln in s.splitlines() if kw.search(ln)]
    print(f"BXC_LINES[{t}]:", lines[:40])

Cnom=4.7e-6; tol=0.20
Cmin=Cnom*(1-tol); Cmax=Cnom*(1+tol)
tand_120=0.20
f120=120.0
ESR_120_ub=tand_120/(2*math.pi*f120*Cmin)
Vbus=173.8
Vrated=400.0
I_rated_120=0.044
I_rated_hf=0.220
T_rated=105.0
life_h=10000.0
D=10.0; L=16.0; Dmax=10.5; Lmax=18.0

f_hf=100e3
Xc_hf=1.0/(2*math.pi*f_hf*Cmin)
k_list=[1.0,0.5,0.2,0.1,0.05]
hf_rows=[]
for k in k_list:
    esr_hf=k*ESR_120_ub
    Z=math.sqrt(esr_hf**2+Xc_hf**2)
    hf_rows.append([k,esr_hf,Xc_hf,Z])
with open(f"{OUT}/hf_esr_range.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["k_hf_vs_120Hz_ub","ESR_hf_ohm","Xc_100kHz_ohm","Z_100kHz_ohm"]); w.writerows(hf_rows)
print("HF_ESR_RANGE:", hf_rows)

d=0.14
def rect_harm_rms(Ipk, n, d):
    if n==0: return Ipk*d
    return Ipk*math.sqrt(2*d)*abs(math.sin(n*math.pi*d)/(n*math.pi*d))
spec_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    harms=[rect_harm_rms(Ipk,n,d) for n in range(1,51)]
    f0=100.0
    hf_energy=sum(h**2 for n,h in enumerate(harms,1) if n*f0>1000)
    tot_energy=sum(h**2 for h in harms)
    frac_hf=hf_energy/tot_energy if tot_energy>0 else 0
    spec_rows.append([P,Iavg,Ipk,Irms_ac,frac_hf])
with open(f"{OUT}/spectrum_sharing.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Iavg_A","Ipk_A","Irms_ac_A","frac_energy_gt1kHz"]); w.writerows(spec_rows)
print("SPECTRUM:", spec_rows)

ripple_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    for k in k_list:
        esr_hf=k*ESR_120_ub
        Vpp_hf=Irms_ac*esr_hf
        Vpp_lf=Iavg/(2*math.pi*120.0*Cmin)
        P_loss=Irms_ac**2*esr_hf
        for Rth in [10,20,40,80]:
            dT=P_loss*Rth
            ripple_rows.append([P,Irms_ac,k,esr_hf,Vpp_hf,Vpp_lf,P_loss,Rth,dT])
with open(f"{OUT}/ripple_loss_thermal.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","k_hf","ESR_hf_ohm","Vpp_hf_V","Vpp_lf_V","P_loss_W","Rth_K_per_W","dT_K"]); w.writerows(ripple_rows)
print("RIPPLE_LOSS_THERMAL_ROWS:", len(ripple_rows))

clear_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus; Ipk=Iavg/d; Irms_ac=Ipk*math.sqrt(d*(1-d))
    margin_hf=I_rated_hf-Irms_ac
    margin_120=I_rated_120-Irms_ac
    clear_rows.append([P,Irms_ac,margin_hf,margin_120,Irms_ac<=I_rated_hf,Irms_ac<=I_rated_120])
with open(f"{OUT}/tolerance_clearance.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","margin_vs_220mA_A","margin_vs_44mA_A","pass_220mA","pass_44mA"]); w.writerows(clear_rows)
print("CLEARANCE:", clear_rows)

status=f"""PARTIAL
依据:
- C32 实件核对: BOM={c32}; PCB封装={extract_fp('C32')[:1]}
- C33 实件核对: BOM={c33}; PCB封装={extract_fp('C33')[:1]}
- refs 中 BXC 文本命中: {bxc_hits}
- 高频 ESR 未知，已做 k_hf 参数化范围计算 (hf_esr_range.csv)
- 频谱分流/纹波/损耗温升/公差净空已带条件计算 (spectrum_sharing.csv, ripple_loss_thermal.csv, tolerance_clearance.csv)
具体阻塞:
- 原厂 datasheet 未提供 100kHz ESR/阻抗实测范围，仅 120Hz tanδ 上界 {ESR_120_ub:.2f} Ω，禁止套用高频
- 热阻 Rth 未知，温升仅参数化边界，不能判定
- C33 实件参数需从 BOM/PCB 确认（见上）
最短解法:
- 若需可信高频 ESR，写 /work/request.txt 请求原厂 datasheet PDF（最多2项）
- EVT 实测 100kHz 阻抗与温升
"""
open(f"{OUT}/status.md","w").write(status)
print("STATUS_WRITTEN")
PY
python3 tools/t3_cap_qual.py
echo "---STATUS---"
cat evidence/T3/status.md
echo "---FILES---"
ls -la evidence/T3/</｜DSML｜ parameter>
<｜DSML｜ parameter name="command" string="true">cat > tools/t3_cap_qual.py <<'PY'
import os, json, math, csv, glob, re
import numpy as np

OUT="evidence/T3"
os.makedirs(OUT, exist_ok=True)

def find_files():
    res={}
    for pat in ["cad/*.kicad_pcb","cad/*.kicad_sch","cad/BOM.csv","cad/*.kicad_pro","cad/*.kicad_dru"]:
        res[pat]=sorted(glob.glob(pat))
    return res
files=find_files()
print("FILES:", json.dumps(files, ensure_ascii=False))

bom_rows=[]
for b in files["cad/BOM.csv"]:
    with open(b, newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f):
            bom_rows.append(row)
print("BOM_HEAD:", bom_rows[:3])
c32=[r for r in bom_rows if any("C32" in c for c in r)]
c33=[r for r in bom_rows if any("C33" in c for c in r)]
print("BOM_C32:", c32)
print("BOM_C33:", c33)

pcb_txt=""
for p in files["cad/*.kicad_pcb"]:
    pcb_txt+=open(p, encoding="utf-8", errors="replace").read()
def extract_fp(ref):
    out=[]
    for m in re.finditer(r'\(footprint\s+"([^"]+)"', pcb_txt):
        start=m.start()
        seg=pcb_txt[start:start+4000]
        if f'"{ref}"' in seg:
            out.append((m.group(1), seg[:1200]))
    return out
for ref in ["C32","C33"]:
    fps=extract_fp(ref)
    print(f"PCB_{ref}_COUNT:", len(fps))
    for fp,seg in fps[:2]:
        print(f"PCB_{ref}_FP:", fp)
        nets=re.findall(r'\(net\s+(\d+)\s+"([^"]+)"\)', seg)
        print(f"PCB_{ref}_NETS:", nets[:8])
        pads=re.findall(r'\(pad\s+"([^"]*)"\s+(\w+)\s+(\w+)', seg)
        print(f"PCB_{ref}_PADS:", pads[:8])

ref_txts=sorted(glob.glob("refs/*.txt"))+sorted(glob.glob("refs/**/*.txt", recursive=True))
print("REF_TXTS:", ref_txts[:20])
bxc_hits=[]
for t in ref_txts:
    try:
        s=open(t, encoding="utf-8", errors="replace").read()
    except Exception:
        continue
    if "BXC" in s or "400BXC" in s:
        bxc_hits.append(t)
print("BXC_TXT_HITS:", bxc_hits)
kw=re.compile(r'(ESR|tan\s*δ|tanδ|dissipation|impedance|ripple|纹波|损耗|阻抗|100\s*kHz|120\s*Hz|105)', re.I)
for t in bxc_hits[:5]:
    s=open(t, encoding="utf-8", errors="replace").read()
    lines=[ln.strip() for ln in s.splitlines() if kw.search(ln)]
    print(f"BXC_LINES[{t}]:", lines[:40])

Cnom=4.7e-6; tol=0.20
Cmin=Cnom*(1-tol); Cmax=Cnom*(1+tol)
tand_120=0.20
f120=120.0
ESR_120_ub=tand_120/(2*math.pi*f120*Cmin)
Vbus=173.8
Vrated=400.0
I_rated_120=0.044
I_rated_hf=0.220
T_rated=105.0
life_h=10000.0
D=10.0; L=16.0; Dmax=10.5; Lmax=18.0

f_hf=100e3
Xc_hf=1.0/(2*math.pi*f_hf*Cmin)
k_list=[1.0,0.5,0.2,0.1,0.05]
hf_rows=[]
for k in k_list:
    esr_hf=k*ESR_120_ub
    Z=math.sqrt(esr_hf**2+Xc_hf**2)
    hf_rows.append([k,esr_hf,Xc_hf,Z])
with open(f"{OUT}/hf_esr_range.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["k_hf_vs_120Hz_ub","ESR_hf_ohm","Xc_100kHz_ohm","Z_100kHz_ohm"]); w.writerows(hf_rows)
print("HF_ESR_RANGE:", hf_rows)

d=0.14
def rect_harm_rms(Ipk, n, d):
    if n==0: return Ipk*d
    return Ipk*math.sqrt(2*d)*abs(math.sin(n*math.pi*d)/(n*math.pi*d))
spec_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    harms=[rect_harm_rms(Ipk,n,d) for n in range(1,51)]
    f0=100.0
    hf_energy=sum(h**2 for n,h in enumerate(harms,1) if n*f0>1000)
    tot_energy=sum(h**2 for h in harms)
    frac_hf=hf_energy/tot_energy if tot_energy>0 else 0
    spec_rows.append([P,Iavg,Ipk,Irms_ac,frac_hf])
with open(f"{OUT}/spectrum_sharing.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Iavg_A","Ipk_A","Irms_ac_A","frac_energy_gt1kHz"]); w.writerows(spec_rows)
print("SPECTRUM:", spec_rows)

ripple_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus
    Ipk=Iavg/d
    Irms_ac=Ipk*math.sqrt(d*(1-d))
    for k in k_list:
        esr_hf=k*ESR_120_ub
        Vpp_hf=Irms_ac*esr_hf
        Vpp_lf=Iavg/(2*math.pi*120.0*Cmin)
        P_loss=Irms_ac**2*esr_hf
        for Rth in [10,20,40,80]:
            dT=P_loss*Rth
            ripple_rows.append([P,Irms_ac,k,esr_hf,Vpp_hf,Vpp_lf,P_loss,Rth,dT])
with open(f"{OUT}/ripple_loss_thermal.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","k_hf","ESR_hf_ohm","Vpp_hf_V","Vpp_lf_V","P_loss_W","Rth_K_per_W","dT_K"]); w.writerows(ripple_rows)
print("RIPPLE_LOSS_THERMAL_ROWS:", len(ripple_rows))

clear_rows=[]
for P in [5,10,20]:
    Iavg=P/Vbus; Ipk=Iavg/d; Irms_ac=Ipk*math.sqrt(d*(1-d))
    margin_hf=I_rated_hf-Irms_ac
    margin_120=I_rated_120-Irms_ac
    clear_rows.append([P,Irms_ac,margin_hf,margin_120,Irms_ac<=I_rated_hf,Irms_ac<=I_rated_120])
with open(f"{OUT}/tolerance_clearance.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["P_W","Irms_ac_A","margin_vs_220mA_A","margin_vs_44mA_A","pass_220mA","pass_44mA"]); w.writerows(clear_rows)
print("CLEARANCE:", clear_rows)

status=f"""PARTIAL
依据:
- C32 实件核对: BOM={c32}; PCB封装={extract_fp('C32')[:1]}
- C33 实件核对: BOM={c33}; PCB封装={extract_fp('C33')[:1]}
- refs 中 BXC 文本命中: {bxc_hits}
- 高频 ESR 未知，已做 k_hf 参数化范围计算 (hf_esr_range.csv)
- 频谱分流/纹波/损耗温升/公差净空已带条件计算 (spectrum_sharing.csv, ripple_loss_thermal.csv, tolerance_clearance.csv)
具体阻塞:
- 原厂 datasheet 未提供 100kHz ESR/阻抗实测范围，仅 120Hz tanδ 上界 {ESR_120_ub:.2f} Ω，禁止套用高频
- 热阻 Rth 未知，温升仅参数化边界，不能判定
- C33 实件参数