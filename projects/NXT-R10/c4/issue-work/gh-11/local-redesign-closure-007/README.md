# RC007 · HOLD

执行中 · 见逐项记录

2/25 Flash · ≤ ¥0.124922 按 RC006 未命中费率及未决预留估计

{'CTRL': 0, 'PANEL': 0, 'DRV': 34, 'PWR': 24}

T0 PASS [记录](logs/T0.txt)

## T1

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T2

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T3

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T4

PARTIAL
依据：tools/t4_ov_audit.py 已按实际网表断言并输出 evidence/T4/numeric.csv、faults.csv、u10_mpn.txt。
阻塞：U10 型号未确认，无法写精确原厂 datasheet URL 到 /work/request.txt；Vref/失调/迟滞/温漂/开漏传播延迟缺保证值；动态裕量仅能量法假设。
最短解法：从 BOM/原理图确认 U10 型号后写 /work/request.txt（最多2项精确原厂公开 datasheet https PDF URL），取得后重算并收窄阈值。

## T5

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

[执行记录](logs/steps.txt) · [最终矩阵（如已生成）](evidence/README.md) · [原始回归](evidence/final)

制造、采购、投板、EVT、高压上电全部 HOLD。
