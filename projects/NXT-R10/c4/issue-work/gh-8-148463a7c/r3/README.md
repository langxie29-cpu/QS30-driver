# NXT · CAMPAIGN-010 第三轮集成评审

**结论为 OPEN。已用 3/3 轮，制造与实体操作全部 HOLD。** 设计从试排推进到四套有板框、安装孔和功能分区的候选。两套有局部数字布线。整机仍未满足正式布线、冻结或发布条件。

[原工单](https://github.com/langxie29-cpu/QS30-driver/issues/8) · [工程提交](https://github.com/langxie29-cpu/QS30-driver/commit/3b276ec8b833427f59e3ae4078f42f5be28c5b66) · [装配与工艺](dfm/REVIEW.md) · [下一阶段待批交接](RC1.md)

## 板级接口

从 cad 目录分别打开 NXT-板名.kicad_pro。保留同级 R10_Review.pretty 及 DRV 内的 Issue7.pretty。panel/PANEL 为生成器中间原理图。正式检查对象在 cad。

| KiCad 9 工程和布局图 | 名义 mm | 装机 | 板上位号¹ | 已连接焊盘键 | 局部试布网络 | DRC 未连接项 | 尺寸与板体 |
|---|---|---:|---:|---:|---:|---:|---|
| [CTRL](cad/CTRL) · [布局](mechanical/CTRL-assembly.svg) | 80 × 60 | 1 | 56 | 187 | [16](mechanical/CTRL-routing.svg) | 122 | [尺寸](mechanical/CTRL-dimensions.svg) · [STEP](mechanical/CTRL.step) |
| [DRV](cad/DRV) · [布局](mechanical/DRV-assembly.svg) | 100 × 80 | 3 | 131 | 402 | 0 | 286 | [尺寸](mechanical/DRV-dimensions.svg) · [STEP](mechanical/DRV.step) |
| [PANEL](cad/PANEL) · [布局](mechanical/PANEL-assembly.svg) | 100 × 70 | 1 | 75 | 415 | [5](mechanical/PANEL-routing.svg) | 291 | [尺寸](mechanical/PANEL-dimensions.svg) · [STEP](mechanical/PANEL.step) |
| [PWR](cad/PWR) · [布局](mechanical/PWR-assembly.svg) | 130 × 100 | 1 | 141 | 371 | 0 | 295 | [尺寸](mechanical/PWR-dimensions.svg) · [STEP](mechanical/PWR.step) |

¹ 不含安装孔。焊盘键按位号和脚号去重。全部原理图 ERC 为 0，KiCad 原理图与板级一致性为 0 差异，独立核对原网络、焊盘、BOM 封装和端接通过。四次 DRC 均退出 5。CTRL 另有 12 个 Ø0.2 散热孔低于 Ø0.3 规则及 U4 库差异警告。其余板在当前通用规则下无其他 DRC 项，但高压外框另筛得 DRV 60、PWR 17 对小于 2.00 mm。未放宽规则。CTRL 仅在避开天线和模组钻孔的信号上做可撤销的局部试验，PANEL 同样只试两端数字网络。两板共 138 段 0.2 mm 正面铜线，未完成参考平面、供电、回流和信号完整性评审。

[孔位](cad/holes.csv) · [Fusion 坐标与包络](mechanical/interface.json) · [接插检修空间](mechanical/connectors.csv) · [装配位号](dfm/assembly.csv) · [99 根管线](mechanical/socket_wires.csv)

6 块装机板共 24 个 M3 孔，暂按 Ø3.2 NPTH、距两边 5 mm。按公差计算仍有多柱卡滞风险。STEP 为裸板，最大装配高度、弯折和拆装包络均是待确认的预留。九个管座固定在机壳内壁，PCB 仅保留导线端接。四种名义板框均保持，现有证据不足以要求改尺寸。

## 关键结果

- [PANEL 线束](panel/harness.csv) 采用三组 30 芯候选，72 灯、9 键仍在原理图与 [装配 BOM](panel/assembly.csv)，全部由机壳承载。577 个逻辑连接减去 162 个远端接点后，板上对应 415 个已连接脚。典型全亮灯负载约 190.48 mA。固件通过 5,994 个输入与通道、按键和消隐测试。线端载体、接插件、ESD 与故障时序待验。
- [开关瞬态矩阵](buck/README.md) 中 7.5 nF 组合角点仅余 1.25 mV。过载为 4.404016–5.515036 V，原始初值告警保留。独立保护回归通过，PWR C4 仍为 10 nF。不得认定已完成 Buck 资格。
- [成本及敏感性](cost/README.md) 给出三种装配配置。含壳装机核心低档 ¥481.07，PWR 付两块的首购 ¥987.07–2952.58。未获得正式报价。保留三块 DRV 装机、五块制造、两块备用，十个管座含运费 ¥35，已拥有的九只管不重复计价。

## 执行和资源

[接管记录](evidence/ingest.json) · [所有者增补](evidence/owner-amendments.md) · [任务与逐调用记录](evidence/dashboard/tasks.json) · [依赖](evidence/dashboard/dependencies.json) · [时间线](evidence/dashboard/timeline.json) · [文件和检查点](evidence/dashboard/artifacts.json) · [上下文](evidence/dashboard/context_metrics.json) · [预算](evidence/dashboard/budget.json) · [总览](evidence/dashboard/overview.json)

原接收器只收编号大于 9 的新单。#8 §1–11 与原冻结快照前缀一致。本轮单独绑定增补，§13 解除了 §12 的排程暂停，§14–15 取代假设板框和板载管座。保留 R1/R2 任务与账本，原 R1 排队项仍受前置失败阻塞。仅一次经认证交互规划，CLI 0.177.4，会话 gpt-6.3-astra high，预检五小时/周用量 3%/79%。未把交互运行作为无人值守验收。

运行时 a584f923 的完整 compile_packet、worker_prompt 和默认看板构建器固定绑定 #9。因此 #8 仅复用新版 revision、extract、measure、分页、任务沙箱和只读发布器，为 #8 另编任务范围、依赖和预算清单，未改动在线源码。首批两项 DeepSeek 只读取无交付，GLM 超时。缩小任务后，先对 mount-table 补丁进行独立索引重放，再派发依赖节点。五个 PASS 补丁全部在独立索引重放，七个 HOLD 记录保留。普通执行主要由 DeepSeek 提供分针、孔表、装箱、路径搜索和负载计算。Codex 因缺失写入、占位脚本、GLM 无回执和用量错误接管原生 CAD 集成、角点生成、单位纠错和验收。初版线束模型将排线的芯数当条数并重复计工，面积程序将 PWR 付费数量当装机数量，均经修正和回归。

~~~mermaid
graph LR
  H["harness HOLD"] -.-> W["wire-map HOLD"] -.-> I[pinout]
  M["mount HOLD"] -.-> T[mount-table]
  I --> L[load]
  I --> P[Native PANEL]
  L --> P
  T --> K[pack]
  K --> B[Four boards]
  T --> B
  P --> B
  K --> A[route]
  I --> A
  B --> R[CTRL + PANEL routing]
  A --> R
  T --> C["wire-cost HOLD"]
  T --> E["area HOLD"]
  C -.-> Y[Corrected cost]
  E -.-> Y
  B --> Y
  P --> Y
  D["drv-review HOLD"] -.-> F[DFM]
  B --> F
  S["corners HOLD"] -.-> V[ngspice]
  V --> G[Review OPEN]
  R --> G
  F --> G
  Y --> G
~~~

虚线表示监督纠错，实线表示依赖。任务队列和本地验收分列。检查点 Git 哈希属于隔离工作树，公开文件见工程提交。节点计数不衡量整机完成度。

| 独立池 | 本轮结算 | 本轮新增预留 | 累计结算 | 全部未决 | 可用 |
|---|---:|---:|---:|---:|---:|
| DeepSeek | 0.485296 | 0 | 1.279706 | 0 | 18.720294 |
| GLM | 0 | 0.153543 | 0.266701 | 0.227691 | 19.505608 |

单位为元。GLM #971、#1017、#1036 无回执，分别保留 0.074148、0.076938、0.076605。请求路由 glm-5.3-flash，实际版本未知。DeepSeek 48 次回执只返回 deepseek-flash，未推断权重快照。合计 input_tokens 23,500、cache_read_input_tokens 128,256、output_tokens 22,723。wire-map 七次调用含缓存输入 23,445，分拆后的 pinout 两次 3,166，任务范围不同，不据此宣称达成 30% 目标。未动用 #9 或新增预算。

[复现说明](evidence/commands.md) · [原始检查报告](evidence) · [RC1 待批清单](RC1.md)。不自动触发后续规划、采购、制造、测试或上电。
