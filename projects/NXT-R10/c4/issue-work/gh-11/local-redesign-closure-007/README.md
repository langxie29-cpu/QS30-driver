# RC007 · HOLD

执行中 · 见逐项记录

3/25 Flash · ≤ ¥0.209184 按 RC006 未命中费率及未决预留估计

{'CTRL': 0, 'PANEL': 0, 'DRV': 34, 'PWR': 24}

T0 PASS [记录](logs/T0.txt)

## T1

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T2

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T3

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T4

BLOCKED · 03-T4 本步回退，详见 logs/03-T4.log 和 .regression。.2 R35.1
/SEEN_BUS R54.1 U15.Q U18.A
/VIN_SW C1.1 C7.1 J2.2 R5.1 R7.1 U1.VIN U3.IN U3.IN
unconnected-(U3-FLT-Pad14) U3.FLT
unconnected-(U3-IMON-Pad10) U3.IMON
unconnected-(U3-NC-Pad4) U3.NC
unconnected-(U3-NC-Pad13) U3.NC
unconnected-(U12-PGOOD-Pad11) U12.PGOOD
unconnected-(U15-Q_N-Pad3) U15.Q_N
bash: line 488: syntax error: unexpected end of file

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PARTIAL
依据：tools/t4_ov_audit.py 已按实际网表断言并输出 evidence/T4/numeric.c

## T5

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

[执行记录](logs/steps.txt) · [最终矩阵（如已生成）](evidence/README.md) · [原始回归](evidence/final)

制造、采购、投板、EVT、高压上电全部 HOLD。
