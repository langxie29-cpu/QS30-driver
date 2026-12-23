# NXT-PMR-015-A · 数字工程审查

**DIGITAL-ENGINEERING BLOCKED · PROTECTION-FEASIBILITY UNPROVEN · MANUFACTURING-QUALIFICATION BLOCKED · EXECUTION-AUTHORIZATION HOLD**

W0 已冻结。商业依赖已移出。历史台账 10 项中 1 项商业移交、9 项技术和实物仍开放。本轮新增 4 项，其中 N04 固件容量配置已关闭，N01–03 开放。仅解除三项决策等待，不计作历史技术关闭。

1. PROTECTION-ARCHITECTURE、PROTECTION-FAULT-TREE、PROTECTION-VERDICT 与 WORST-CASE-MATRIX 给出 A/B2 候选、11 个条件波形及 A3/B3 精度方案。实际停止输能、过流与复位未证。
2. INSULATION-47-MATRIX 中 47 条均 UNKNOWN，0 条关闭。INSULATION-EXTRA 为 10 个附加边界组。不得以铜距代替空气与爬电证据。
3. POWER-STRESS 给出 Q2 动态损耗和 C32 分流分析。实物热态、材料和故障验证未获授权。
4. REGRESSION-REPORT 只验证冻结板及固件配置修正。原板制造文件禁止复用。新保护没有落板。
5. 远端仅为技术快照。原始波形、完整几何、导出网表、私有报价接口和预算回执以本地审查 ZIP 为准。技术快照可从冻结 CAD、RC013 evidence.zip 和本版脚本重建主要结果。

可用脚本在独立空白副本运行。PROTECTION-SIMULATION 下 bash replay.sh 需要 ngspice 44.2，再执行 python3 verify.py 与 python3 window.py。POWER 下 python3 q2.py 和 python3 ripple.py，后者需 RC013 evidence.zip 内 lowline.csv.gz。INSULATION-GEOMETRY-EVIDENCE 下 python3 insulation.py 需 numpy、shapely 2 和四板 geometry.json。生成方式为准备 cad 子目录后执行 REGRESSION-EVIDENCE/measure.py geometry.json，使用 KiCad 9.0.2 的 pcbnew。原始板文件见 BASELINE-LOCK。禁止连接硬件。
