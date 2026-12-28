#!/usr/bin/env python3
# 用法: python3 script.py <firmware_host_program>
# 只做抽象模型与固件host输出的一致性/延迟检查，不作任何实物结论。
import sys, subprocess, itertools, csv, re

PAT = re.compile(r"gap_ms=(\d+) rise_ms=(\d+) sample_ms=(\d+) ARM=(\d+) width_ms=(\d+) fault=(\d+) RUN=(\d+)")

def run_fw(prog, gap):
    out = subprocess.run([prog, str(gap)], capture_output=True, text=True, timeout=10,check=True)
    line = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else ""
    m = PAT.search(line)
    if not m:
        raise SystemExit(f"gap={gap} 无法解析输出: {line!r} stderr={out.stderr!r}")
    return dict(gap_ms=int(m[1]), rise_ms=int(m[2]), sample_ms=int(m[3]),
                ARM=int(m[4]), width_ms=int(m[5]), fault=int(m[6]), RUN=int(m[7]))

# ---------- 执行固件host程序并断言 ----------
latency_rows = []
prog = sys.argv[1]
fw_errors = []
for gap in range(1, 101):
    try:
        r = run_fw(prog, gap)
    except SystemExit as e:
        fw_errors.append(str(e))
        continue
    ok_width = (r["gap_ms"] + 1 == r["width_ms"])
    need_fault_off = r["width_ms"] > 2
    fault_ok = (r["fault"] == 1) if need_fault_off else True
    ok = ok_width and fault_ok and gap==r["gap_ms"] and r["sample_ms"]-r["rise_ms"]==gap+1 and r["ARM"]==0 and r["RUN"]==int(gap==1) and r["fault"]==int(gap!=1)
    if not ok:
        fw_errors.append(f"gap={gap} 断言失败: {r} width=gap+1:{ok_width} fault_required:{need_fault_off}")
    latency_rows.append([gap, r["gap_ms"], r["rise_ms"], r["sample_ms"], r["width_ms"],
                         r["ARM"], r["fault"], r["RUN"], int(ok)])

with open("latency.csv", "w", newline="") as f:
    csv.writer(f).writerows([["gap_arg","gap_ms","rise_ms","sample_ms","width_ms","ARM","fault","RUN","assert_ok"]] + latency_rows)

print(f"latency: rows={len(latency_rows)} fw_assert_failures={len(fw_errors)}")
if fw_errors:
    for e in fw_errors[:20]:
        print("ERR:", e)
    sys.exit(1)
print("SUMMARY: 仅抽象模型与固件host输出侧延迟/断言检查，不作任何实物结论。")
