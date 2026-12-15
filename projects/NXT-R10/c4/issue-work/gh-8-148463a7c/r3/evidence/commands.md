# 复现

在 R2 的后继工程树中运行 `bash evidence/rebuild.sh`。脚本会覆盖当前候选，仅在工作副本执行。环境为 KiCad 9.0.2、对应 pcbnew 和封装库、Python 3、make 与 g++。原始 STEP 时间戳、UUID 与导出路径会随工作树改变。发布 XML 用项目相对路径代替主机绝对路径。独立隔离副本 26.749 s，退出 0，结果见 [完整日志](rebuild.log)。程序对照 [汇总](results.json) 逐板检查 4 条直边、4 个 NPTH 坐标、双层禁布、STEP 圆柱、器件 BOM、原生逻辑网络、已连接焊盘、已试布网络、装配面和接线表。四次 ERC 各退出 0，四次 DRC 各退出 5，保留报告并继续其他验证。复现脚本退出 0 只说明复核执行成功。

原生开关求解在长时沙箱独立执行，七个电路、日志、波形和实际退出记录在 [buck](../buck)。重建脚本回放这些测量，不重复启动长时求解。另行执行 `SPICE_SCRIPTS=/policy/spice python3 -B projects/NXT-R10/c4/power/verify_startup_deadline.py --report /results/protection.json` 退出 0。
