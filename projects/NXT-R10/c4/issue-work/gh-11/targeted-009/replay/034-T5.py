from pathlib import Path as P
import subprocess as sp, json, csv, re, sys, shutil, math
W=P('/work')
R=W/'repo'
H=R/'projects/NXT-R10/c4/issue-work/gh-11'
A=H/'engineering-closure-006'
B=H/'local-redesign-closure-007'
C=H/'electrical-safety-008'
D=H/'targeted-009'
def git(*args,**kw):return sp.run(['git',*args],cwd=R,capture_output=True,text=True,**kw)
def cli(*args,**kw):return sp.run(['kicad-cli',*args],capture_output=True,text=True,**kw)
def spice(*args,**kw):return sp.run(['ngspice',*args],capture_output=True,text=True,**kw)
def py(*args,**kw):return sp.run(['python3',*args],capture_output=True,text=True,**kw)
def pdf(*args,**kw):return sp.run(['pdftotext',*args],capture_output=True,text=True,**kw)
def gcc(*args,**kw):return sp.run(['gcc',*args],capture_output=True,text=True,**kw)
def gpp(*args,**kw):return sp.run(['g++',*args],capture_output=True,text=True,**kw)
from pathlib import Path as P
import subprocess as sp, json, csv, re, sys, shutil, math
W=P('/work')
R=W/'repo'
H=R/'projects/NXT-R10/c4/issue-work/gh-11'
A=H/'engineering-closure-006'
B=H/'local-redesign-closure-007'
C=H/'electrical-safety-008'
D=H/'targeted-009'
def git(*args,**kw):return sp.run(['git',*args],cwd=R,capture_output=True,text=True,**kw)
def cli(*args,**kw):return sp.run(['kicad-cli',*args],capture_output=True,text=True,**kw)
def spice(*args,**kw):return sp.run(['ngspice',*args],capture_output=True,text=True,**kw)
def py(*args,**kw):return sp.run(['python3',*args],capture_output=True,text=True,**kw)
def pdf(*args,**kw):return sp.run(['pdftotext',*args],capture_output=True,text=True,**kw)
def gcc(*args,**kw):return sp.run(['gcc',*args],capture_output=True,text=True,**kw)
def gpp(*args,**kw):return sp.run(['g++',*args],capture_output=True,text=True,**kw)

BOARDS=['CTRL','PANEL','DRV','PWR']
REG=D/'regression'
REG.mkdir(parents=True,exist_ok=True)
(REG/'logs').mkdir(parents=True,exist_ok=True)
(REG/'raw').mkdir(parents=True,exist_ok=True)

# 保存本脚本
try:
    (REG/'run_regression.py').write_text(P(__file__).read_text(encoding='utf-8'),encoding='utf-8')
except Exception:
    pass

# 版本
ver=cli('--version')
(REG/'logs/kicad-cli-version.txt').write_text((ver.stdout or '')+(ver.stderr or ''),encoding='utf-8')
assert ver.returncode==0, 'kicad-cli --version failed'

def load_json(p):
    return json.loads(p.read_text(encoding='utf-8'))

def count_erc_violations(j):
    n=0
    for s in j.get('sheets',[]):
        n+=len(s.get('violations',[]))
    return n

def count_erc_unconnected(j):
    n=0
    for s in j.get('sheets',[]):
        n+=len(s.get('unconnected_items',[]))
    return n

def drc_exclusions(pro_path):
    j=load_json(pro_path)
    ds=j.get('board',{}).get('design_settings',{})
    return ds.get('drc_exclusions',[])

def extract_board_interface(pcb_path):
    """提取板框(Edge.Cuts)与安装孔(Footprint 中 NPTH/安装孔)接口文本，用于C/D比对。"""
    txt=pcb_path.read_text(encoding='utf-8',errors='replace')
    # 板框：Edge.Cuts 层上的 gr_line/gr_arc/gr_rect/gr_poly 等
    edge_lines=[]
    for m in re.finditer(r'\(gr_(line|arc|rect|poly|circle)[^\n]*Edge\.Cuts[^\n]*',txt):
        edge_lines.append(m.group(0))
    # 安装孔：footprint 中带 NPTH 或 MountingHole 的块
    holes=[]
    for m in re.finditer(r'\(footprint\s+"([^"]+)"[^\n]*',txt):
        name=m.group(1)
        if re.search(r'MountingHole|NPTH|Hole',name,re.I):
            holes.append(name)
    return {'edge_lines':sorted(edge_lines),'holes':sorted(holes)}

def normalize_value_attrs(text):
    """将 Value 属性文本差异归一化，用于只允许Value属性文本差异的比对。"""
    # 去掉 (property "Value" "...") 中的值文本
    return re.sub(r'\(property\s+"Value"\s+"[^"]*"', '(property "Value" "<VALUE>"', text)

results={}
anomalies=[]

for b in BOARDS:
    cad=D/'cad'/b
    sch=cad/f'NXT-{b}.kicad_sch'
    pcb=cad/f'NXT-{b}.kicad_pcb'
    pro=cad/f'NXT-{b}.kicad_pro'
    dru=cad/f'NXT-{b}.kicad_dru'
    assert sch.exists(), f'missing {sch}'
    assert pcb.exists(), f'missing {pcb}'
    assert pro.exists(), f'missing {pro}'

    erc_json=REG/f'{b}-erc.json'
    drc_json=REG/f'{b}-drc.json'
    net_xml=REG/f'{b}.xml'

    # ERC
    r_erc=cli('sch','erc','--severity-all','--format','json','-o',str(erc_json),str(sch))
    (REG/'logs'/f'{b}-erc.log').write_text((r_erc.stdout or '')+(r_erc.stderr or ''),encoding='utf-8')
    # DRC
    r_drc=cli('pcb','drc','--all-track-errors','--severity-all','--schematic-parity','--format','json','-o',str(drc_json),str(pcb))
    (REG/'logs'/f'{b}-drc.log').write_text((r_drc.stdout or '')+(r_drc.stderr or ''),encoding='utf-8')
    # netlist
    r_net=cli('sch','export','netlist','--format','kicadxml','-o',str(net_xml),str(sch))
    (REG/'logs'/f'{b}-netlist.log').write_text((r_net.stdout or '')+(r_net.stderr or ''),encoding='utf-8')

    # 保存原始文件副本
    for src in (sch,pcb,pro):
        (REG/'raw'/src.name).write_bytes(src.read_bytes())
    if dru.exists():
        (REG/'raw'/dru.name).write_bytes(dru.read_bytes())

    # 断言原始结果存在
    assert erc_json.exists() and erc_json.stat().st_size>0, f'{b} erc json missing'
    assert drc_json.exists() and drc_json.stat().st_size>0, f'{b} drc json missing'
    assert net_xml.exists() and net_xml.stat().st_size>0, f'{b} netlist missing'

    # 退出码
    if r_erc.returncode!=0: anomalies.append(f'{b} ERC rc={r_erc.returncode}')
    if r_drc.returncode!=0: anomalies.append(f'{b} DRC rc={r_drc.returncode}')
    if r_net.returncode!=0: anomalies.append(f'{b} netlist rc={r_net.returncode}')

    ej=load_json(erc_json)
    dj=load_json(drc_json)

    erc_viol=count_erc_violations(ej)
    erc_unc=count_erc_unconnected(ej)
    drc_viol=len(dj.get('violations',[]))
    drc_unc=len(dj.get('unconnected_items',[]))
    drc_parity=len(dj.get('schematic_parity',[]))

    excl=len(drc_exclusions(pro))

    # 与C逐字比对规则/配置
    c_pro=C/'cad'/b/f'NXT-{b}.kicad_pro'
    c_dru=C/'cad'/b/f'NXT-{b}.kicad_dru'
    pro_same=None; dru_same=None
    if c_pro.exists():
        pro_same=(pro.read_bytes()==c_pro.read_bytes())
        if not pro_same: anomalies.append(f'{b} .kicad_pro differs from C')
    else:
        anomalies.append(f'{b} C .kicad_pro missing')
    if c_dru.exists():
        if dru.exists():
            dru_same=(dru.read_bytes()==c_dru.read_bytes())
            if not dru_same: anomalies.append(f'{b} .kicad_dru differs from C')
        else:
            dru_same=False; anomalies.append(f'{b} D .kicad_dru missing but C has')
    else:
        dru_same=True

    # C与D板框和孔位接口diff（只允许Value属性文本差异）
    c_pcb=C/'cad'/b/f'NXT-{b}.kicad_pcb'
    iface_diff_ok=None
    if c_pcb.exists():
        ci=extract_board_interface(c_pcb)
        di=extract_board_interface(pcb)
        # 归一化Value属性后比较
        c_norm=normalize_value_attrs(c_pcb.read_text(encoding='utf-8',errors='replace'))
        d_norm=normalize_value_attrs(pcb.read_text(encoding='utf-8',errors='replace'))
        iface_diff_ok=(ci==di)
        if not iface_diff_ok:
            anomalies.append(f'{b} board interface (edge/holes) differs from C')
        # 额外：归一化后整文件是否一致（仅Value文本差异）
        if c_norm!=d_norm:
            anomalies.append(f'{b} pcb differs beyond Value attribute text')
    else:
        anomalies.append(f'{b} C .kicad_pcb missing')

    results[b]={
        'erc_rc':r_erc.returncode,'drc_rc':r_drc.returncode,'net_rc':r_net.returncode,
        'erc_violations':erc_viol,'erc_unconnected':erc_unc,
        'drc_violations':drc_viol,'drc_unconnected':drc_unc,'drc_schematic_parity':drc_parity,
        'drc_exclusions':excl,'pro_same_as_C':pro_same,'dru_same_as_C':dru_same,
        'iface_diff_ok':iface_diff_ok,
    }

# 断言四板实跑
assert set(results.keys())==set(BOARDS), 'not all boards ran'
for b in BOARDS:
    assert (REG/f'{b}-erc.json').exists()
    assert (REG/f'{b}-drc.json').exists()
    assert (REG/f'{b}.xml').exists()

# 保存汇总
(REG/'summary.json').write_text(json.dumps(results,indent=2,ensure_ascii=False),encoding='utf-8')
(REG/'anomalies.txt').write_text('\n'.join(anomalies)+'\n',encoding='utf-8')

# 打印每板数字决策包
print('=== 最终回归决策包 ===')
for b in BOARDS:
    r=results[b]
    print(f'[{b}] ERC rc={r["erc_rc"]} viol={r["erc_violations"]} unc={r["erc_unconnected"]} | '
          f'DRC rc={r["drc_rc"]} viol={r["drc_violations"]} unc={r["drc_unconnected"]} parity={r["drc_schematic_parity"]} | '
          f'excl={r["drc_exclusions"]} pro_same={r["pro_same_as_C"]} dru_same={r["dru_same_as_C"]} iface_ok={r["iface_diff_ok"]} | '
          f'net_rc={r["net_rc"]}')
print('异常:', anomalies if anomalies else '无')
print('证据目录:', REG)
