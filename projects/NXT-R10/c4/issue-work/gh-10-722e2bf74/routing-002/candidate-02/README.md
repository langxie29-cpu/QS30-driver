# NXT-R10 · C011 候选 02 · NON-RELEASE

2026-12-18 · [工单 #10](https://github.com/langxie29-cpu/QS30-driver/issues/10) · 数字复核专用。四板未连接项从 790 降至 **590**。四次 KiCad DRC 均退出 5，禁止投板或上电。

| 可编辑工程 | 未连接变化 | 线段 / 过孔 | 线长 mm | 铜层视图 | 逐网残项与原始报告 |
|---|---:|---:|---:|---|---|
| [CTRL](cad/CTRL) | 72 → 11 | 727 / 142 | 2378.99 | [正](evidence/CTRL.F.svg) · [背](evidence/CTRL.B.svg) | [10 个残余网](evidence/CTRL.coverage.json) · [DRC](evidence/CTRL.drc.json) |
| [PANEL](cad/PANEL) | 161 → 22 | 1521 / 261 | 4308.71 | [正](evidence/PANEL.F.svg) · [背](evidence/PANEL.B.svg) | [20 个残余网](evidence/PANEL.coverage.json) · [DRC](evidence/PANEL.drc.json) |
| [DRV](cad/DRV) | 272 → 272 | 80 / 0 | 275.42 | [正](evidence/DRV.F.svg) · [背](evidence/DRV.B.svg) | [资格阻塞](evidence/DRV.coverage.json) · [DRC](evidence/DRV.drc.json) |
| [PWR](cad/PWR) | 285 → 285 | 65 / 0 | 124.81 | [正](evidence/PWR.F.svg) · [背](evidence/PWR.B.svg) | [资格阻塞](evidence/PWR.coverage.json) · [DRC](evidence/PWR.drc.json) |

打开各目录的 NXT-板名.kicad_pro，保留完整 cad 子树。与 7a318e0 对照，四板工程规则、BOM、原理图以及 DRV/PWR PCB 字节一致。KiCad 9.0.2 回读显示四板 ERC、原理图一致性差异、未连接以外通用 DRC 项均为零。CTRL 和 PANEL 分别有 21 和 60 个原有开路网在此次 DRC 中消除开路。逐网索引按原理图命名网统计，未连接项每组只计一次，保留两端坐标，未命名引脚见 XML。完整日志见 [KiCad](evidence/kicad.log) 和 [固件回归](evidence/firmware.log)。

## 阻塞原因和处理

两项本地服务在 12 月 16 日分别用时 8 分钟和 44 分 37 秒，均写出了 SES。服务只负责导出会话，没有把完成事件接到原有的 KiCad 回读和验收流程。原任务已达调用边界或上下文边界，后续依赖保持 HOLD。本次直接取回产物，未重置尝试。原始 SES 省略固定铜线，导入前必须锁定源板已有走线和过孔。保留了 CTRL 235 件、PANEL 420 件原有铜线对象，独立二次重建后走线及过孔几何逐项匹配。[CTRL 重放](evidence/CTRL.replay.txt) · [PANEL 重放](evidence/PANEL.replay.txt)

| 检查点 | CTRL | PANEL |
|---|---:|---:|
| 首次锁定导入 | 18，另有一个悬空地过孔 | 23，六段线宽低于 0.20 mm |
| 修正后 | 17 | 32 |
| 再跑四遍 | 13 | 22 |
| 最后五遍 | 11 | 22，SES 无新增铜线，保留上一版 |

[DeepSeek 合并工具](tools/merge.py) 只移除控制板上新增的悬空地过孔。PANEL 的 LED_5V、LED_SER1、LIGHT 出现 0.10 或 0.15 mm 缩颈，直接增宽触发 [6 项间距错误](evidence/PANEL.width-trial.drc.json)。回退这三网的新增布线，保留全部原有网络和铜线，再交由 Freerouting 局部补线。最终全部线段为 0.20 mm。新过孔采用项目默认外径 0.60 mm、钻孔 0.30 mm，原 0.65 mm 过孔保留。首版回顾脚本假定全部外径 0.65 mm，本版使用原生回读、孔径检查和 KiCad 铜层图，旧脚本未作为本版通过凭证。

## 仍需解决

- CTRL 先处理地铜两处断连、CTRL_3V3、ESP_EN 和控制链路。PANEL 先查三处地铜、PANEL_3V3、LED_5V 及 U8、U10 附近逃线。后续需要调整通道或布局后再审，固定当前铜线已限制可用空间。不能凭自动布线器内部计数判断通断。
- 按不大于 0.1 mm 间隔采样对面地铜，排除 GND 自身，CTRL 有 1157.00 / 2363.11 mm、PANEL 有 2244.17 / 4259.89 mm 未覆盖。回流、载流、温升、天线净空、U4 中心焊盘工艺、IDC 配对、ESD、回灌、失电消隐仍未签核。过孔中心未命中 SMD 焊盘的抽查不涵盖环形铜或工艺净距。
- [77 对引脚与实物料号](dfm/exposure.csv) 全在器件内部。DRV Q2–Q31 每只两对，间隙 1.11018 mm。PWR 17 对中 Q2 最小 0.635 mm。移动整件不能消除封装内问题。须核实器件端子、故障电位、绝缘与爬电路径，并确认 DRV 热漏电与鬼影。按装机 3 DRV 和 1 PWR 合计 197 对，计入计划备板共 334 对。未对这些域自动布线或新增豁免。
- [Buck 原始波形复测](evidence/buck.log) 九组结果与 R3 一致。组合试案最低 4.751250 V，余量 1.25 mV；过载 4.404016–5.515036 V。初值警告、容差、环路稳定、限流与过载判据仍待验证，C4 保留 10 nF。未作新器件选型。
- 工单状态保留 WORKER_HOLD。旧失败项、两项依赖阻塞和本轮工具回执见 [任务账](evidence/dashboard/tasks.json)。本轮新增 55 次 DeepSeek 请求，¥0.739946。合并、物料关联工具通过独立重放。net-delta 将两个端点重复计数，验收拒绝，未采用其结果。改按 KiCad JSON 的 unconnected_items 分组汇总。未重试、未转账、未增加总预算。

[交换与复核步骤](REPLAY.md) · [文件校验](SHA256SUMS) · [账本](evidence/dashboard/budget.json)

正式原理图冻结、布线发布、FAB_READY、采购、制造、投板、EVT 和高压上电均为 HOLD。无制造包或实体操作授权。
