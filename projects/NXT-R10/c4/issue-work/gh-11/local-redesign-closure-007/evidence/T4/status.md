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
依据：tools/t4_ov_audit.py 已按实际网表断言并输出 evidence/T4/numeric.csv、faults.csv、u10_mpn.txt。
阻塞：U10 型号未确认，无法写精确原厂 datasheet URL 到 /work/request.txt；Vref/失调/迟滞/温漂/开漏传播延迟缺保证值；动态裕量仅能量法假设。
最短解法：从 BOM/原理图确认 U10 型号后写 /work/request.txt（最多2项精确原厂公开 datasheet https PDF URL），取得后重算并收窄阈值。
