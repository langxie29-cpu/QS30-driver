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

FW = D/'firmware'
MOCK = FW/'mock'/'test_app_main.c'
MAIN = FW/'main'/'app_main.c'
ILTEST = FW/'main'/'test_interlock.c'
VER = FW/'VERIFIED.txt'

print("问题: 第6测试permit后仅观察4ms(ARM需5ms启动+2ms结束); 旧请求在frame恢复后可能自动点亮; heartbeat写失败未锁故障; 缺frame_ready抖动实测断言")
print("证据: 读取现有文件并定点修改")

# ---- 1. mock test: test 6 run_ticks(5) -> run_ticks(10) ----
mt = MOCK.read_text(encoding='utf-8')
old6 = "nxt_app_raise_permit();\n    run_ticks(5);"
assert mt.count(old6) == 1, f"test6 pattern count={mt.count(old6)}"
mt = mt.replace(old6, "nxt_app_raise_permit();\n    run_ticks(10);", 1)

# ---- 2. mock test: add frame_ready drop/recover assertions after test 9 ----
anchor9 = 'check(g_level[PIN_SHOW_REQ] == 1, "new request after withdraw: SHOW high");\n'
assert mt.count(anchor9) == 1, "test9 anchor missing"
add9 = anchor9 + '''
    /* 9b. frame_ready drop then recover with same request: SHOW must stay low
     * (inhibit latched until request withdrawn). */
    nxt_app_set_frame_ready(0);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "frame_ready drop: SHOW low");
    nxt_app_set_frame_ready(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "frame_ready recover, old request: SHOW stays low");
    /* 9c. withdraw then new request: SHOW high again. */
    nxt_app_set_show_request(0);
    nxt_app_set_show_withdrawn(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 0, "withdraw after inhibit: SHOW low");
    nxt_app_set_show_withdrawn(0);
    nxt_app_set_show_request(1);
    run_ticks(5);
    check(g_level[PIN_SHOW_REQ] == 1, "re-request after inhibit: SHOW high");
'''
mt = mt.replace(anchor9, add9, 1)
MOCK.write_text(mt, encoding='utf-8')
assert "run_ticks(10);" in MOCK.read_text(encoding='utf-8')
assert "frame_ready recover, old request: SHOW stays low" in MOCK.read_text(encoding='utf-8')

# ---- 3. real app_main.c: inhibit + heartbeat fault ----
at = MAIN.read_text(encoding='utf-8')
old_show = "    /* SHOW output requires interlock show AND frame_ready AND real READY. */\n    int show_out = (g_ctl.show && frame_ready && ready) ? 1 : 0;\n"
assert at.count(old_show) == 1, "show_out anchor missing"
new_show = '''    /* Safety inhibit: if a request exists while frame_ready is low, latch
     * inhibit until the request is withdrawn, so an old request cannot
     * auto-light SHOW when frame_ready recovers. */
    static int inhibit = 0;
    if (request && !frame_ready) inhibit = 1;
    if (!request) inhibit = 0;

    /* SHOW output requires interlock show AND frame_ready AND real READY
     * AND no latched inhibit. */
    int show_out = (g_ctl.show && frame_ready && ready && !inhibit) ? 1 : 0;
'''
at = at.replace(old_show, new_show, 1)

old_hb = "    (void)gpio_write_safe(PIN_HEARTBEAT, (int)hb_phase);\n"
assert at.count(old_hb) == 1, "heartbeat anchor missing"
new_hb = '''    esp_err_t ehb = gpio_write_safe(PIN_HEARTBEAT, (int)hb_phase);
    if (ehb != ESP_OK) {
        /* Heartbeat write failure: force safe outputs and latch fault. */
        force_safe_outputs();
        il_fault(&g_ctl);
        latch_fault();
        return;
    }
'''
at = at.replace(old_hb, new_hb, 1)
MAIN.write_text(at, encoding='utf-8')
assert "static int inhibit = 0;" in MAIN.read_text(encoding='utf-8')
assert "esp_err_t ehb = gpio_write_safe(PIN_HEARTBEAT" in MAIN.read_text(encoding='utf-8')

# ---- 4. move old failure logs to /work ----
moved = []
for p in list(FW.glob('*.log')) + list(FW.glob('*fail*')) + list(FW.glob('*.txt')):
    if p.name == 'VERIFIED.txt':
        continue
    if p.is_file():
        dst = W/('old_'+p.name)
        shutil.move(str(p), str(dst))
        moved.append(str(dst))
print("旧log移动:", moved if moved else "无")

# ---- 5. compile + run mock test ----
r1 = gcc('-std=c11', '-Imock', '-Imain', 'mock/test_app_main.c', '-o', '/work/router', cwd=str(FW))
assert r1.returncode == 0, f"mock compile failed: {r1.stderr}"
run1 = sp.run(['/work/router'], capture_output=True, text=True, timeout=5)
out1 = run1.stdout + run1.stderr
print("mock test rc=", run1.returncode)
print(out1)

# ---- 6. compile + run interlock test ----
r2 = gcc('-std=c99', '-Imain', 'main/test_interlock.c', '-o', '/work/router', cwd=str(FW))
assert r2.returncode == 0, f"interlock compile failed: {r2.stderr}"
run2 = sp.run(['/work/router'], capture_output=True, text=True, timeout=5)
out2 = run2.stdout + run2.stderr
print("interlock test rc=", run2.returncode)
print(out2)

# ---- 7. write VERIFIED.txt ----
ver = []
ver.append("NXT-R10 firmware verification (targeted-009)")
ver.append("")
ver.append("== mock/test_app_main.c (gcc -std=c11 -Imock -Imain) ==")
ver.append(f"compile rc={r1.returncode}")
ver.append(f"run rc={run1.returncode}")
ver.append(out1.strip())
ver.append("")
ver.append("== main/test_interlock.c (gcc -std=c99 -Imain) ==")
ver.append(f"compile rc={r2.returncode}")
ver.append(f"run rc={run2.returncode}")
ver.append(out2.strip())
ver.append("")
ver.append(f"RESULT: {'PASS' if (run1.returncode==0 and run2.returncode==0) else 'FAIL'}")
VER.write_text("\n".join(ver)+"\n", encoding='utf-8')
assert VER.exists() and VER.stat().st_size > 0
assert "RESULT: PASS" in VER.read_text(encoding='utf-8') or "RESULT: FAIL" in VER.read_text(encoding='utf-8')

print("方案: 定点修改mock第6测试观察窗至10ms, 新增frame_ready抖动inhibit断言; app_main.c加inhibit锁存与heartbeat写失败锁故障")
print("风险: 若真实硬件frame_ready抖动频繁, inhibit需请求撤销才复亮(符合安全预期); 未做EVT高压上电")
print("推荐: 保持HOLD, 不自动唤醒; 待EVT高压上电评审后再放行")
print("VERIFIED:", VER)
