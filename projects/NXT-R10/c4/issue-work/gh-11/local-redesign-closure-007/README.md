# RC007 · HOLD

执行中 · 见逐项记录

6/25 Flash · ≤ ¥0.300002 按 RC006 未命中费率及未决预留估计

{'CTRL': 0, 'PANEL': 0, 'DRV': 34, 'PWR': 24}

T0 PASS [记录](logs/T0.txt)

## T1

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T2

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T3

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

## T4

BLOCKED · 06-T4 本步回退，详见 logs/06-T4.log 和 .regression。bash: line 1: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · 05-T4 本步回退，详见 logs/05-T4.log 和 .regression。bash: line 1: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PASS
依据：tools/t4_chain_audit.py 断言 33/33 通过；输出 numeric.csv/chain_bounds.csv/faults.csv/independent_branch_candidates.csv/u10_mpn.txt。
阻塞：U10 型号未确认（见 u10_mpn.txt/u10_sch_ctx.txt），无法写精确原厂 datasheet URL 到 /work/requ

## T5

BLOCKED · 尚无该项签核，见下方实际执行记录及 QUEUE 中对应输入和验收目标。

[执行记录](logs/steps.txt) · [最终矩阵（如已生成）](evidence/README.md) · [原始回归](evidence/final)

制造、采购、投板、EVT、高压上电全部 HOLD。
