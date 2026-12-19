# NXT-FOOTPRINT-QUALIFICATION-001 ｜ Astra 工程验收

**PARTIAL · 2026-12-19 · 仅数字审查。** PANEL 三项信号开路已关闭，四板还剩 531 项。高压资格放行 0/77，2 对必须返工，75 对缺证保留。BLOCKER-A 未解除。禁止用试验副本或通用 DRC 数字申请生产。

|PCB|未连接 前→后|ERC|通用 DRC|原理图差异|DRC 退出码|77 对处置|
|---|---:|---:|---:|---:|---:|---|
|CTRL|0→0|0|0|0|0|供电及去耦改版复审|
|PANEL|3→0|0|0|0|0|连通通过，回流风险上升|
|DRV|252→252|0|0|0|5|60 HOLD|
|PWR|279→279|0|0|0|5|2 REWORK_REQUIRED、15 HOLD|
|合计|534→531|0|0|0|—|PASS 0、REWORK_REQUIRED 2、HOLD 75|

DRC 退出 5 仅由未连接引起。四板排除项均空。主候选仅 PANEL PCB 改变，八条信号网联动、地铜重填并补三个地孔，CTRL/DRV/PWR 字节不变。所有主候选 BOM、元件坐标、封装、原理图、规则和四角 M3 孔均未变。板框 CTRL 80×60、PANEL 100×70、DRV 100×80、PWR 130×100 mm。PWR 仍采用顶面 SMT 与已有手装件。远置 LED/键和 QS30-1 飞线架构不变。无高压布线，Phase E 未启动。

## 总工判断与下一步
1. **2 mm** 源于 R10 的暂定工程筛查。保留其阻断作用。实算母线静态高角 175.887 V，控制器自身过压上端折合 198.753 V，独立比较器另有保护，195 V 不能当作已证峰值。工作峰值、环境、材料和装配路径未定，不签绝缘合格。
2. **PWR Q2** 的 0.635 mm 直列焊盘与孔径条件冲突，必须返工。另有 3 项开关节点外部预警。13 个电阻只在隔离试验副本换回流盘，1.8→2.2 mm，外部最小 2.06 mm。仍缺端头与焊料公差，故未并入主板。
3. **DRV 与连接器** 的 60 对同封装名义间隙 1.11018 mm，尚缺壳面、热 SOA 与失供证据。原扫描未纳入 4 个 JST 插座浮置导体，新增旁表 12 段均为 1.26 mm，不计入原分母。
4. **低压板** 从供电布局返工开始。CTRL 的 ESP32 供电脚至最近外部分立电容正向铜路约 60 mm。PANEL 无对层 GND 的非地走线比例由 57.77% 增至 59.21%。先改去耦、主干和回流再审 EMC、ESD 与温升，避免继续追求单一连通数字。

## 证据索引
- [历史决策](QUALIFICATION-HISTORY.md) · [资格分级、来源和算式](CLEARANCE-RULE-BASIS.md) · [逐对矩阵](CLEARANCE-MATRIX.csv) · [应力矩阵](VOLTAGE-DOMAIN-MATRIX.csv) · [连接器补充](CONNECTOR-EXTENSION.csv)
- [封装签核](FOOTPRINT-QUALIFICATION-REPORT.md) · [试验版](trial-only/README.md) · [低压审查](LOW-VOLTAGE-ROUTING-REVIEW.md) · [需要确认的工程输入](DECISION-REQUEST.md)
- [基线](evidence/baseline/verification.json) · [最终验证](evidence/final/verification.json) · [结构差异](evidence/structural.json) · [计费与失败工单](evidence/harness/ledger.json) · [失败分类](evidence/failures.csv) · [回放](REPRODUCE.md) · [独立回放日志](evidence/replay.log)

## 执行与费用
SSH alias sigma-linux-ts 在当前终端无法解析。实际终端已位于目标 jiadama，Debian 13.7，Tailscale 本机 jiadama。原 Git 分支 xl/nxt-c011-routing-004 干净，工程 a93d52b、报告 cb16ae8。直接使用本机已有 KiCad 9.0.2、XL-HARNESS-002 运行代码与 SQLite 账本隔离副本。原调度服务保持 paused，未唤醒旧队列。仅在副本冻结所有继承的待执行项并派发 FQ001，主账本未回写本轮费用，后续累计预算须一并扣除。

19 张工单，4 张 DeepSeek 文本工单、15 张工具工单。共 18/25 次 deepseek-flash 调用，账本保守计量 ¥0.145852，未决 0。每个文本工单上限 ¥0.90，工具工单 ¥0，均低于 ¥5。未使用付费回退。供应商最终发票和当前 Codex 主会话计费不在 Harness 可见范围。模型请求累计 35.763 秒，工单从登记至终态累计 150.556 秒，含并发重叠。首末工单跨度 391.328 秒。主机墙钟见下。首轮 B 无交付、C 公式错误均拒收。补齐明确输入和数值断言后只重派修正版。工程与工具失败分开保留。局部求解、复核脚本和原厂取证由 Astra 补充，DeepSeek 完成分压及等效盘脚本，Harness Worker 写板和验证，未把执行器结论直接用作资格批准。

分支 xl/nxt-footprint-qualification-001。判据 cbf3c81，PANEL 及四板回归 6249793，资格矩阵、试验与低压记录 a48fa36。随附本地增量 Git bundle，依赖 cb16ae8。未推送、采购、投板或上电。

```text
BLOCKER_A = OPEN
RC1_MANUFACTURING = HOLD
EVT_RELEASE = HOLD
FABRICATION_ORDER = NOT_AUTHORIZED
HIGH_VOLTAGE_ENERGIZE = NOT_AUTHORIZED
```

执行窗口按本地工作区创建时间至验收汇总为 2026-12-19T12:26:30+08:00 至 2026-12-19T12:49:16+08:00，约 22.8 分钟，含复核和文档，不含打包。
