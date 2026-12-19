# NXT 封装资格 001 ｜ A 历史审查
2026-12-19 · Astra · 数字审查，制造和 EVT 继续 HOLD。路径自仓库根起算。M = projects/NXT-M3，N = projects/NXT-R10，I = N/c4/issue-work，P = I/gh-10-722e2bf74，R = P/routing-004/candidate-03。

## 2 mm 的来历
在保留的旧 Git 对象上核实 28de4da83d4c02a80e16f68dae0151824e51d968 相对 f74f626d798407439c17ac635eb7946727dec628 首次加入 M/r10/PCB_LAYOUT.md 第 35–39 行与 eda/NXT-M3-R10.kicad_dru。当前分支根 8299214 是合入历史文件的快照。旧线 52eaa95f912cbdf966e88ca6b98c370c5b6d554d 的 design_decisions.md 第 222 行与 docs/lceda_implementation_guide.md 第 94 行的 H07 区域隔离带另有用途，不能据此要求任意两脚都满足 2 mm。

R10 以 PD2、材料组 III、≤2000 m、无涂覆抵扣、195 V、候选 2.5 kV 非均匀场作假设。旧 IEC 60664-1 表 F.2 的 1.5 mm 空气筛查及 F.4 的 200 V 行 2.0 mm 表面筛查取大。SW_HV/SNUB 用 320 V 行预留 3.2 mm。此处只还原当年推理，未核定当前环境、冲击类别或产品标准。这曾是旧板强制执行的几何初筛，在四板工程是独立的暂定风险门槛，既无永久豁免也未形成产品合格线。

## 证据沿革
- M/r9/SAFETY_GATE_STATUS.md 对 195 V 残能、半导通和失效继续 HOLD。R11 PCB_ROUTING_REPORT.md、BLOCKER_CLOSURE_REPORT.md 保留草案，SOT-23 约 0.655 mm。R12 R12_HV_REDESIGN_PROGRAM.md 资料级研究，R13 PCB_MANUFACTURING_REVIEW.md 复跑冻结 R11，无放宽。
- M/r14/INSULATION_COORDINATION.md 区分外部碰撞与封装内路径。r14_2/MMBTA42_MANUFACTURER_FOOTPRINT_AUDIT.md 和 INSULATION_COORDINATION_DECISION.md 已核晶导 C4749118 第 3 页，0.90×0.80、排距 2.00、同侧 1.90 mm，公英制有歧义。R14.3 的热代理不覆盖失供 SOA。R14.4 落地名义盘，R14.5–6 分离外部冲突，R14.7 顶面子集并无全品放行。R14.6 的 Q1–30 按通道对应现 Q2–31，旧整板连通不可迁移。
- N 的 C1 6ba456d 集中架构保留约 1.11 mm。C2 aabdca7 c2/power/README.md 第 32 行，MPSA42G 成形后 4.06−1.50−0.40=2.16 mm 只覆盖焊盘，出口须套管夹具。C3 3dc4ace c3/driver/RESEARCH_CHECKPOINT.md、C4 bc32d34 c4/ENGINEERING_REVIEW.md 记 MJD340-13 片到外脚 2.40 mm，沿用旧 0.40 假设仅余 2.00，短脚及裸片路径未决。
- CAMPAIGN-006 bb36367、4f145ee 的 PANEL 试验和 ERC 及 007 8f3a68b 至 eec2ece 的 C4 验证未提供该绝缘签核。008 本机 Harness nxt-issue-intake/snapshots #2 dab075、#3 e855af、#5 fd7433 要求顶面 SMT、独立 PWR 审查和几何回执修复。009 #6 fad27c 延续，不再首选成形直插 DRV。#7 a37090 后 39cecb8 交付 SMT 数字候选。不能倒退为手工批量方案。
- 010 3b276ec I/gh-8-148463a7c/r3/dfm/screen.csv、RC1.md 至 011 7a318e0 P/{drv,pwr}-dfm/audit.py、dfm/REVIEW.md，以网名选中至少一个 HV 焊盘、异网矩形外框严格小于 2 mm 列对。未覆盖所有网络、走线、端子及焊料。60 = 30×B-C/E-C，17 = Q2 两对 + C32/C33 + 9 分压 + 4 泄放。单列板型，无装机倍数。
- 6aa285f、R/reports/r003-baseline/工程决策.md 和复核报告.md 保留 77 HOLD。排除 superseded-q2 中错误缩盘结论。a93d52b7f71ef5853c1da44e4090e4945c901e79 及 cb16ae87955926b78fbef205a4376c3f4378d495 为本次实取基线。R/qualification/all-77-pairs.csv 和原始 JSON 是复算输入。通用 0.20 mm 检查不含这项筛查。R 的说明提到 tools/，本次 Git 树未含该目录，从同机 ROUTING-004/work/ops 恢复验证工具。

## 对历史清单完整性的更正
P/inspect_candidate.py 第 60 行只将网络名以斜杠开头的焊盘纳入 lands。故 JST 的 NC 导体消失在 77 对之外。N/c4/MECHANICAL_AND_DFM.md 已提示该风险。实测扩展单独保留，详见 CONNECTOR-EXTENSION.csv。N/c4/evidence/drv_smt_issue7.csv 对七个候选的处置见 evidence/drv_smt_issue7.csv。原仓库是浅仓，旧线结论限定于可读取对象和快照。旧对象的实际提交差异已收入 evidence/history.log。
