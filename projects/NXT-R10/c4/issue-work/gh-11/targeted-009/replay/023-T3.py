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

T3 = D/'T3'
t3py = T3/'t3_verified.py'
vcsv = T3/'verified.csv'
q2 = D/'Q2.md'

print("== 1. 现状检查 ==")
print("T3 exists:", T3.exists(), "t3_verified.py:", t3py.exists(), "verified.csv:", vcsv.exists())
if T3.exists():
    print("T3 files:", sorted(p.name for p in T3.iterdir()))
old_csv = vcsv.read_text() if vcsv.exists() else ""
old_rows = list(csv.DictReader(old_csv.splitlines())) if old_csv else []
print("verified.csv rows:", len(old_rows), "fields:", list(old_rows[0].keys()) if old_rows else [])

print("== 2. 查 C/tools/step23*.py 中 260.6 出处 ==")
ctools = C/'tools'
hits = []
if ctools.exists():
    for p in sorted(ctools.glob('step23*.py')):
        lines = p.read_text(errors='replace').splitlines()
        for i, ln in enumerate(lines, 1):
            if '260.6' in ln or '260.6' in ln.replace(' ', ''):
                hits.append((p, i, ln))
        # also look for the formula that could produce 260.6
        for i, ln in enumerate(lines, 1):
            if re.search(r'(Tj|tj|T_J|junction|Rth|rth|theta)', ln) and ('=' in ln):
                pass
    print("step23 files:", [p.name for p in sorted(ctools.glob('step23*.py'))])
else:
    print("C/tools missing:", ctools)
if hits:
    for p, i, ln in hits:
        print(f"EVIDENCE {p.name}:{i}: {ln.strip()}")
else:
    print("no literal 260.6 in step23*.py")
# broader search in C for 260.6
broad = []
if C.exists():
    for p in sorted(C.rglob('*.py')):
        try:
            for i, ln in enumerate(p.read_text(errors='replace').splitlines(), 1):
                if '260.6' in ln:
                    broad.append((p, i, ln.strip()))
        except Exception:
            pass
print("broad 260.6 hits in C/*.py:", len(broad))
for p, i, ln in broad[:20]:
    print(f"  {p.relative_to(C)}:{i}: {ln}")

print("== 3. 修正 t3_verified.py 矩形公式 ==")
src = t3py.read_text()
orig = src
# Psw: remove duty factor D, use V*I*ns*f (two edges each 1/2 -> total ns)
src = src.replace(
    "p_rect_sw = RECT_I * RECT_D * RECT_V * RECT_NS * 1e-9 * 115e3",
    "p_rect_sw = RECT_V * RECT_I * RECT_NS * 1e-9 * 115e3  # two edges 1/2 each, no duty factor")
# Pcond: multiply by duty 0.86
src = src.replace(
    "p_rect_cond_cold = RECT_I**2 * RDS_COLD",
    "p_rect_cond_cold = RECT_I**2 * RDS_COLD * RECT_D")
src = src.replace(
    "p_rect_cond_hot = RECT_I**2 * RDS_HOT",
    "p_rect_cond_hot = RECT_I**2 * RDS_HOT * RECT_D")
# 480V scaling line: keep but make explicit it is scaled overlap only
src = src.replace(
    "p_480 = p_rect_sw * 480.0 / RECT_V",
    "p_480 = p_rect_sw * 480.0 / RECT_V  # scaled overlap only, not real bus")
if src == orig:
    print("WARNING: no replacement applied; checking patterns")
    for pat in ["p_rect_sw =", "p_rect_cond_cold =", "p_rect_cond_hot ="]:
        for ln in src.splitlines():
            if pat in ln:
                print("  found:", ln.strip())
else:
    t3py.write_text(src)
    assert "RECT_D * RECT_V" not in t3py.read_text()
    assert "RECT_I**2 * RDS_COLD * RECT_D" in t3py.read_text()
    assert "RECT_I**2 * RDS_HOT * RECT_D" in t3py.read_text()
    print("patched t3_verified.py OK")

print("== 4. 重跑修正脚本，保存 stdout ==")
r = py(str(t3py))
print("rc:", r.returncode)
print(r.stdout)
if r.stderr.strip():
    print("STDERR:", r.stderr[:2000])
(T3/'t3_verified.stdout.txt').write_text(r.stdout + ("\nSTDERR:\n"+r.stderr if r.stderr else ""))
assert (T3/'t3_verified.stdout.txt').exists()

print("== 5. 校验 verified.csv 3 个周期点未变 ==")
new_csv = vcsv.read_text()
new_rows = list(csv.DictReader(new_csv.splitlines()))
print("rows:", len(new_rows))
assert len(new_rows) == len(old_rows) == 3, "row count changed"
for o, n in zip(old_rows, new_rows):
    for k in o:
        if k in ('corner',):
            assert o[k] == n[k], f"corner changed {o[k]} {n[k]}"
        else:
            try:
                assert abs(float(o[k]) - float(n[k])) < 1e-9, f"{k} changed {o[k]} -> {n[k]}"
            except ValueError:
                assert o[k] == n[k]
print("verified.csv 3 cycle points unchanged: OK")

print("== 6. 单独用正确公式打印 480V/173.8V x 0.188/0.375 ==")
I, NS, F, DUTY = 1.19, 57.6e-9, 115e3, 0.86
TA, TJT = 60.0, 140.0
for V in (480.0, 173.8):
    psw = V * I * NS * F
    for rds in (0.188, 0.375):
        pcond = I**2 * rds * DUTY
        ptot = psw + pcond
        rth_max = (TJT - TA) / ptot
        rth_05 = (TJT - TA) / (ptot + 0.5)
        print(f"V={V:6.1f} Rds={rds:.3f} Psw={psw:.4f}W Pcond={pcond:.4f}W "
              f"Ptot={ptot:.4f}W Rth_max={rth_max:.2f}K/W "
              f"Rth_max(+0.5W)={rth_05:.2f}K/W")
# worst rect corner: 480V, 0.375 (hot)
psw_w = 480.0 * I * NS * F
pcond_w = I**2 * 0.375 * DUTY
ptot_w = psw_w + pcond_w
print(f"WORST rect corner 480V/0.375: Ptot={ptot_w:.4f}W "
      f"Rth_max={(TJT-TA)/ptot_w:.2f}K/W "
      f"Rth_max(+0.5W)={(TJT-TA)/(ptot_w+0.5):.2f}K/W")

print("== 7. 更新 Q2.md ==")
q2txt = q2.read_text() if q2.exists() else ""
# remove any claim that 260.6 is a real junction temperature
q2txt = re.sub(r'[^\n]*260\.6[^\n]*真实[^\n]*', '', q2txt)
q2txt = re.sub(r'[^\n]*真实工作结温[^\n]*', '', q2txt)
q2txt = re.sub(r'[^\n]*real junction temperature[^\n]*', '', q2txt, flags=re.I)
note = (
    "\n\n## RC009 审计修正 (rect 公式)\n"
    "- 上轮矩形情景错误地把占空比 D 乘到 Psw；已修正为 Psw=V*1.19*57.6e-9*115e3（两条边各 1/2，不乘占空比）。\n"
    "- Pcond=1.19**2*Rds*0.86。\n"
    "- 260.6 不是真实工作结温，仅为旧硬编码/不可完全复现的矩形估算值，不得作为结温结论。\n"
    f"- 修正后 480V/0.375Ω 最严 rect 角点: Psw={psw_w:.4f}W Pcond={pcond_w:.4f}W "
    f"Ptot={ptot_w:.4f}W Rth_max={(TJT-TA)/ptot_w:.2f}K/W, "
    f"再预留 0.5W 附加损耗后 Rth_max={(TJT-TA)/(ptot_w+0.5):.2f}K/W。\n"
    "- verified.csv 的 3 个周期点保持不变。\n"
)
if "RC009 审计修正" not in q2txt:
    q2txt = q2txt.rstrip() + note
q2.write_text(q2txt)
assert "260.6" not in q2.read_text() or "不是真实工作结温" in q2.read_text()
print("Q2.md updated")

print("== 8. 整理 D/T3，移出混杂 q2.csv ==")
moved = []
for p in sorted(T3.iterdir()):
    if p.name == 'q2.csv':
        dest = D/'q2.csv'
        if dest.exists():
            dest = D/'q2.moved.csv'
        p.rename(dest)
        moved.append((p.name, dest.name))
print("moved:", moved)
keep = {'t3_verified.py', 'verified.csv', 't3_verified.stdout.txt'}
for p in sorted(T3.iterdir()):
    if p.name not in keep:
        print("extra file in T3:", p.name)
print("T3 final:", sorted(p.name for p in T3.iterdir()))
assert not (T3/'q2.csv').exists()

print("== 9. 决策摘要 ==")
print("问题: 矩形情景 Psw 误乘占空比 D，260.6 被误称真实结温。")
print("证据: t3_verified.py 原式含 RECT_D*RECT_V；step23*.py 中 260.6 命中见上（硬编码/不可完全复现）。")
print("方案: 修正 Psw/Pcond 公式，重跑并保留 verified.csv 3 点，更新 Q2.md，移出 q2.csv。")
print("风险: 矩形估算仍为保守上界，非实测结温；热阻余量需按最严角点复核。")
print("推荐: 以修正后 Rth_max 与 +0.5W 余量作为设计约束，260.6 仅作历史估算，不作结温结论。")
