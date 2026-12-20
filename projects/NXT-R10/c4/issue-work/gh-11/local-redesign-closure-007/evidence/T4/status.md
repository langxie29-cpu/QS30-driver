PARTIAL
依据：tools/t4_ov_audit.py 已按实际网表断言并输出 evidence/T4/numeric.csv、faults.csv、u10_mpn.txt。
阻塞：U10 型号未确认，无法写精确原厂 datasheet URL 到 /work/request.txt；Vref/失调/迟滞/温漂/开漏传播延迟缺保证值；动态裕量仅能量法假设。
最短解法：从 BOM/原理图确认 U10 型号后写 /work/request.txt（最多2项精确原厂公开 datasheet https PDF URL），取得后重算并收窄阈值。
