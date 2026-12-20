BLOCKED · 06-T4 本步回退，详见 logs/06-T4.log 和 .regression。bash: line 1: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · 05-T4 本步回退，详见 logs/05-T4.log 和 .regression。bash: line 1: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PASS
依据：tools/t4_chain_audit.py 断言 33/33 通过；输出 numeric.csv/chain_bounds.csv/faults.csv/independent_branch_candidates.csv/u10_mpn.txt。
阻塞：U10 型号未确认（见 u10_mpn.txt/u10_sch_ctx.txt），无法写精确原厂 datasheet URL 到 /work/request.txt；Vref/失调/迟滞/温漂/开漏传播延迟缺保证值；动态裕量仅能量法假设。
最短解法：从 BOM/原理图确认 U10 型号后写 /work/request.txt（最多2项精确原厂公开 datasheet https PDF URL），取回后复核阈值与传播延迟。
