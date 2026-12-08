# NXT-R10-C2 · CAMPAIGN-005 checkpoint

接续 C1 6ba456d，采用所有者 ID-R10-001 的无屏设计，工程分支 xl/nxt-r10-centralized。完成 T01–T08 数字候选。 [工作包索引](README.md) · [状态](CAMPAIGN_STATE.json) · [所有者设计记录](https://github.com/langxie29-cpu/id/blob/dde80ad822b5cdc7ec6a46e2d90b0cffcf842d78/projects/nxt-nine-tube/R10-INDUSTRIAL-DESIGN-2026-12-08.md)

- 24 V Boost 使用 470 nF 软启动、33 kΩ + 47 nF 补偿，新增已建立母线的失压锁存。32 个模拟启动角点无 hiccup，典型 ngspice 满载阶跃最低 172.82 V。空载 DCM 角点最低相位裕度 52.6°。封装采用 MPSA42G 的成形套管候选，局部焊盘净距可复算。 [T01](c2/power/README.md)
- PANEL 提供静态 72 灯位、九键及默认消隐。十二 LED 点位架构与氖灯对照电路同时有成本和仿真。Linux C++17 三通道显示及 5,994 个量程回归已运行。 [T02](c2/panel/T02.md) · [T03](c2/panel/T03.md) · [T04](c2/panel/T04.md) · [T05](c2/firmware/README.md)
- 无整机外形冻结。完成低压两仓参数试片、国内管座寻源、装配工时与独立照明成本和历史资料索引。LED 与氖灯装机材料低端约 ¥406.89 和 ¥439.61，¥250/300/350 档均留有差额。 [T06](c2/optics/README.md) · [T07](c2/cost/README.md) · [T08](c2/history/README.md)
- DeepSeek 调用一次，现有人民币余额满足 ¥0.10 预留，未充值。模型费用增量保守上界 ¥0.011852。供应及氖灯数据按一次来源重新核对。 [用量](c2/evidence/RESEARCH_USAGE.json) · [数字测试](c2/evidence/DIGITAL_TESTS.json)

保留目标端 GPIO、网络和实际数据源集成，设备实测、实物绝缘、最终 PCB 板框、装配和供应报价资格仍开放。 [验证缺口](VALIDATION.md)

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · PROCUREMENT — HOLD · MANUFACTURING — HOLD**
