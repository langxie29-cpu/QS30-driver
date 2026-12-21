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

EXPECT_HEAD='916ea3d59fec80255c545f5b00d3e5e66b573e1c'
EXPECT_BR='xl/nxt-rc008'

def sh(*a):
    r=git(*a)
    return r.returncode, (r.stdout or '').strip(), (r.stderr or '').strip()

def read(p, limit=200000):
    try:
        t=P(p).read_text(encoding='utf-8', errors='replace')
        return t[:limit]
    except Exception as e:
        return ''

def find_files(root, names, maxdepth=6):
    out=[]
    root=P(root)
    if not root.exists(): return out
    for p in root.rglob('*'):
        try:
            rel=p.relative_to(root)
        except Exception:
            continue
        if len(rel.parts)>maxdepth: continue
        if p.is_file() and p.name in names:
            out.append(p)
    return sorted(out)

def grep_lines(text, pats, ctx=2, maxhits=40):
    lines=text.splitlines()
    hits=[]
    for i,l in enumerate(lines):
        for pat in pats:
            if re.search(pat, l, re.I):
                a=max(0,i-ctx); b=min(len(lines),i+ctx+1)
                hits.append((i+1, '\n'.join(lines[a:b])))
                break
        if len(hits)>=maxhits: break
    return hits

def main():
    log=[]
    rc,head,_=sh('rev-parse','HEAD')
    rc2,br,_=sh('rev-parse','--abbrev-ref','HEAD')
    log.append(f'HEAD={head} branch={br}')
    if head!=EXPECT_HEAD:
        print('DECISION: STOP. 问题: HEAD不符. 证据: HEAD='+head+' 期望='+EXPECT_HEAD+'. 方案: 不切换分支, 人工核对. 风险: 基线错误. 推荐: 中止.')
        return
    if br!=EXPECT_BR:
        print('DECISION: STOP. 问题: 分支不符. 证据: branch='+br+' 期望='+EXPECT_BR+'. 方案: 保留原分支, 人工核对. 风险: 基线错误. 推荐: 中止.')
        return
    # create new branch, keep original
    rc,out,err=sh('switch','-c','xl/nxt-rc009')
    if rc!=0:
        # maybe exists
        rc2,out2,err2=sh('switch','xl/nxt-rc009')
        if rc2!=0:
            print('DECISION: STOP. 问题: 无法创建/切换 xl/nxt-rc009. 证据: '+err+' / '+err2+'. 方案: 人工处理. 风险: 无法隔离工作. 推荐: 中止.')
            return
    log.append('branch xl/nxt-rc009 ready')
    # copy C/cad to D/cad
    D.mkdir(parents=True, exist_ok=True)
    (D/'tools').mkdir(exist_ok=True)
    (D/'evidence').mkdir(exist_ok=True)
    src=C/'cad'; dst=D/'cad'
    if src.exists():
        if dst.exists():
            raise FileExistsError(dst)
        shutil.copytree(src, dst)
        log.append(f'copied {src} -> {dst}')
    else:
        log.append(f'WARN: {src} missing')
    # gather known local files only
    parts=[]
    parts.append('=== T1 INPUT (RC009) ===')
    parts.append('HEAD='+head+' branch='+br+' newbranch=xl/nxt-rc009')
    # R2-PROTECTION
    r2=find_files(R, {'R2-PROTECTION.md','R2-PROTECTION.txt','R2-PROTECTION'}, 8)
    for p in r2[:5]:
        parts.append(f'--- FILE {p} ---')
        parts.append(read(p, 12000))
    # 201.83 source model
    cands=[]
    for root in [C, B, A, D]:
        if root.exists():
            for p in root.rglob('*'):
                if p.is_file() and p.suffix.lower() in ('.cir','.sp','.spice','.net','.lib','.mod','.txt','.md','.py','.json','.csv'):
                    try:
                        t=p.read_text(encoding='utf-8', errors='replace')
                    except Exception:
                        continue
                    if '201.83' in t or '201.83' in p.name:
                        cands.append((p,t))
    seen=set()
    for p,t in cands[:12]:
        if p in seen: continue
        seen.add(p)
        parts.append(f'--- 201.83 FILE {p} ---')
        parts.append(t[:8000])
    # key calculation source code
    for root in [C, B, A, D]:
        if not root.exists(): continue
        for p in root.rglob('*.py'):
            try:
                t=p.read_text(encoding='utf-8', errors='replace')
            except Exception:
                continue
            if re.search(r'201\.83|R2-PROTECTION|U10|U22|U23|Q5|UVLO|U3|U24', t):
                parts.append(f'--- CALC SRC {p} ---')
                parts.append(t[:6000])
    # real stop-energy chain original connections: search schematics/netlists
    for root in [C/'cad', D/'cad', C, B]:
        if not root.exists(): continue
        for p in root.rglob('*'):
            if p.is_file() and p.suffix.lower() in ('.kicad_sch','.sch','.net','.cir','.sp','.md','.txt','.json'):
                try:
                    t=p.read_text(encoding='utf-8', errors='replace')
                except Exception:
                    continue
                if re.search(r'U10|U22|U23|Q5|UVLO|U3|U24', t):
                    hits=grep_lines(t, [r'U10',r'U22',r'U23',r'Q5',r'UVLO',r'U3\b',r'U24'], ctx=2, maxhits=25)
                    if hits:
                        parts.append(f'--- CHAIN {p} ---')
                        for ln,blk in hits[:25]:
                            parts.append(f'[L{ln}] {blk}')
    # locate U10/U22 trigger, overdrive, U23, Q5 main channel, UVLO, controller IO/cap residual, U3/U24
    # collect from all gathered text
    alltext='\n'.join(parts)
    for key in ['U10','U22','U23','Q5','UVLO','U3','U24','201.83','R2-PROTECTION']:
        hits=grep_lines(alltext, [re.escape(key)], ctx=1, maxhits=8)
        if hits:
            parts.append(f'=== KEY {key} ===')
            for ln,blk in hits[:8]:
                parts.append(f'[L{ln}] {blk}')
    txt='\n'.join(parts)
    if len(txt)>35000:
        txt=txt[:35000]
    (W/'t1input.txt').write_text(txt, encoding='utf-8')
    log.append(f't1input.txt chars={len(txt)}')
    # short decision package
    print('DECISION PACKAGE (RC009 T1):')
    print('问题: 需确认实际停止开关 vs 输入切断器件, 原始问题归属, 最短改造方案.')
    print('证据: HEAD='+head+' branch='+br+' -> xl/nxt-rc009; C/cad copied to D/cad; t1input.txt chars='+str(len(txt))+'.')
    print('方案: 仅提取已知本地文件(R2-PROTECTION, 201.83源模型, 计算源码, 停能链路原件连接), 定位U10/U22触发/过驱/U23/Q5主通道/UVLO/控制器IO与电容残能/U3/U24; 未改CAD.')
    print('风险: 若停能链路原件缺失或201.83模型不完整, 结论不可用于安全通过; 制造/采购/投板/EVT高压上电保持HOLD, 禁自动唤醒.')
    print('推荐: 总工复核t1input.txt后决定最短改造; 未获保证前不得放行.')
    print('LOG: '+' | '.join(log))

main()
