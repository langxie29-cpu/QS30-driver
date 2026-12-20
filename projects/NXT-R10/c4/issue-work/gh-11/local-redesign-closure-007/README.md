# RC007 · HOLD

执行中 · 见逐项记录

1/25 Flash · ≤ ¥0.060300 按 RC006 未命中费率及未决预留估计

{'CTRL': 0, 'PANEL': 0, 'DRV': 34, 'PWR': 24}

T0 PASS [记录](logs/T0.txt)

## T1

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T2

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T3

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T4

BLOCKED · 01-T4 本步回退，详见 logs/01-T4.log 和 .regression。Traceback (most recent call last):
  File "/work/tools/t4_ov_audit.py", line 7, in <module>
    S = json.load(open("start.json"))
                  ~~~~^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: 'start.json'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。

## T5

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

[执行记录](logs/steps.txt) · [最终矩阵（如已生成）](evidence/README.md) · [原始回归](evidence/final)

制造、采购、投板、EVT、高压上电全部 HOLD。
