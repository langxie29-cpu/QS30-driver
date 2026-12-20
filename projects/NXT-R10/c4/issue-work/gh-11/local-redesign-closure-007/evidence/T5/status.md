BLOCKED · 22-T5 本步回退，详见 logs/22-T5.log 和 .regression。_chain_audit.py
-rw-------  1 jiadama jiadama 13389 Dec 20 13:55 t4_ov_audit.py
-rw-------  1 jiadama jiadama   869 Dec 20 14:06 t5_diag.py
-rw-------  1 jiadama jiadama   911 Dec 20 14:04 t5_probe.sh
-rw-------  1 jiadama jiadama  7409 Dec 20 14:05 t5_pwr_route.py
=== check.py ===
-rw-rw-r-- 1 jiadama jiadama 19662 Dec 20 12:09 rc6/tools/check.py

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PARTIAL T5 绝缘路径测量启动
依据: 上步21-T5 exit=0 regression=0 保留，开路 CTRL0 PANEL0 DRV34 PWR24
阻塞: 需完成全板绝缘路径测量
最短解法: 复用check.py几何部分测量
