# CAMPAIGN-011 · 四板数字候选 01

[Issue #10](https://github.com/langxie29-cpu/QS30-driver/issues/10) · **REVIEW · NON-RELEASE** · 2026-12-15

R3 基线已重建，11 个数字任务通过各自的验收。四板仍有 **790 个未连接项**，比 R3 的 994 个少 204 个。四次 DRC 均退出 5。未完成全布线或 RC1 资格审查。

| 原生工程 | 名义 mm | 调整位号数 | 正面 / 背面线段 | 过孔 | R3 → 当前未连接 | 核对图和原始 DRC |
|---|---|---:|---:|---:|---:|---|
| [CTRL](cad/CTRL) | 80 × 60 | 4 | 183 / 37 | 15 | 122 → 72 | [图](evidence/CTRL.svg) · [报告](evidence/CTRL.drc.json) |
| [DRV](cad/DRV) | 100 × 80 | 4 | 80 / 0 | 0 | 286 → 272 | [图](evidence/DRV.svg) · [报告](evidence/DRV.drc.json) |
| [PANEL](cad/PANEL) | 100 × 70 | 7 | 313 / 79 | 28 | 291 → 161 | [图](evidence/PANEL.svg) · [报告](evidence/PANEL.drc.json) |
| [PWR](cad/PWR) | 130 × 100 | 0 | 65 / 0 | 0 | 295 → 285 | [图](evidence/PWR.svg) · [报告](evidence/PWR.drc.json) |

打开各目录的 NXT-板名.kicad_pro，保留相对路径、项目封装库与同级 R10_Review.pretty。图中橙色为正面走线，蓝色为背面，红色焊盘标识 2 mm 筛查命中。为便于阅读隐藏铺铜。实际铜层以 KiCad 工程为准。四板 ERC、原理图一致性差异和未连接以外的通用 DRC 项均为 0。[几何复核](evidence/geometry.json) · [加工、回流与绝缘评审](dfm/REVIEW.md) · [验收和重放方法](evidence/commands.md)

## 接管和并行执行

- [原始失败索引](evidence/failure.json) 对应运行时 5fdfcfe、事件 4282–4311。DeepSeek 首次尝试在 21.461 秒内用完 10 轮，调用 1067–1076 均 HTTP 200。15 条工具响应含 10 个 shell 操作和 5 次只读分页。第 5 轮的 git status 报工作区无仓库，管道末端 head 返回 0。最后两轮只写入和检索临时文件清单。没有一条交付写入命令，也未调用 KiCad。引擎在 snapshot 阶段发现 4 个必需文件均未变更，尚未进入固定验收。沙箱仅挂载源快照，Git 对象在外部独立目录。原始失败、工具日志及费用留在本机账本。
- 复用 [R3](../gh-8-148463a7c/r3) 的工程提交 3b276ec 和评审提交 fac5a8c。核对 #8 §§12–15，重放 route、pack、pinout 检查点。通过 [preflight.py](r3-preflight/preflight.py)、[独立测试](r3-preflight/test_preflight.py)、[来源及重建记录](r3-preflight/preflight.json)、[原始 DRC 包](r3-preflight/drc-baseline.json) 核验 143 个文件，R3 改动为零。原固定验收与独立 Git 索引重放通过，检查点 c0d42bb。原计划哈希 fe0b944c173aec4f9e4840abdd0ebe762f57fa8e1a7a921e6beb0ed7bf99a350 未改变。
- 原 panel-map 仍按旧的 10 次执行，未交付。确定性接管后独立导出网表，对照 pinout、BOM、接口与位序，检查点 36739ae。[72 灯](panel-map/panel-leds.csv) · [9 键](panel-map/panel-keys.csv) · [90 个 IDC 位置](panel-map/panel-idc.csv) · [162 个逻辑接点](panel-map/panel-endpoints.csv)。双供电芯合并计数，Gamma 为 bit 71，三个区域的 A、V 输出独立。99 根管线另计，三个 DRV 装机，五块为成本基数。
- 新增工作按 #10 §04 分板执行，未追加规划。四个 layout 节点从固定板文件各自提取输入，不依赖 panel-map。独立验收通过后按板应用等封装阻值器件置换与最小生成树，保留既有走线。PWR 最优候选保留原位。CTRL 和 PANEL 试用双层寻路和双面地铜。DRV、PWR 只试布局部逻辑区。各板 DFM 仅依赖自身布局，CTRL、PANEL 另需双层寻路，PANEL 另需映射。原生写板、回读与总体验收由本地程序完成。
- 11 个模型任务均交给 DeepSeek，9 个节点采用其实现，6 个首次直接通过。CTRL 布局修正最优解更新与循环终止条件。CTRL、PWR 布局均因下一次请求的最坏预留超过单任务剩余额度而停止，使用已有文件独立复核。DRV DFM 隔离两个越界调试文件后只验收规定文件。另两项为上述确定性接管。未付费重试。后续 9 个任务按运行时 fbdb57a 每轮上限 50 次，单任务仍为一次尝试、¥0.62，预算不足提前停止。
- 共 116 次调用，返回标识 deepseek-flash，未推断模型快照。#10 DeepSeek 累计 ¥1.512142，余 ¥13.487858。GLM 未调用，余 ¥3。原转账仅一次，#8 既有预留 ¥0.227691 未动，未动用 #9 或默认池。

[总览](evidence/dashboard/overview.json) · [执行及失败](evidence/dashboard/tasks.json) · [依赖](evidence/dashboard/dependencies.json) · [时间线](evidence/dashboard/timeline.json) · [检查点](evidence/dashboard/artifacts.json) · [逐调用用量](evidence/dashboard/context_metrics.json) · [预算](evidence/dashboard/budget.json)

**SCHEMATIC_FREEZE、PCB_ROUTING、FAB_READY、PROCUREMENT、MANUFACTURING、FAB、EVT、HV_POWER_ON 全部 HOLD。** 未生成制造包，未采购、送板、实体试验或上电。完成工程资格审查及另行授权前不得放行。
