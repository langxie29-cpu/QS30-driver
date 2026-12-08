# Σ Laboratory · NXT-R10-C2

CAMPAIGN-005 · SCREENLESS INSTRUMENT DEVELOPMENT

九支 QS30-1 组成左侧三行数字区，每行三支管及独立的词头、单位、数字点位和状态。单 ESP32-S3 管理三路信息，24 V Boost 集中供电，三块 DRV 静态驱动 90 阴极。无 TFT、LCD、OLED。独立低压 PANEL 是 C2 电气候选。 [所有者设计决策](https://github.com/langxie29-cpu/id/blob/dde80ad822b5cdc7ec6a46e2d90b0cffcf842d78/projects/nxt-nine-tube/R10-INDUSTRIAL-DESIGN-2026-12-08.md) · [C1 基线](https://github.com/langxie29-cpu/QS30-driver/tree/6ba456d69c6e1a2e43be11cb3c74ec467c813ab3/projects/NXT-R10)

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · PROCUREMENT — HOLD · MANUFACTURING — HOLD**

| 工作包 | 交付 |
|---|---|
| T01 集中高压 | [审查与结论](c2/power/README.md) · [PWR 原理图](PWR/NXT-PWR.kicad_sch) · [开关模型证据](c2/evidence/switching.json) · [环路](c2/evidence/loop.json) |
| T02 背光字符 | [候选对比](c2/panel/T02.md) · [PANEL 原理图](PANEL/NXT-PANEL.kicad_sch) · [串行灯位](evidence/PANEL_LED_MAP.csv) |
| T03 小数点与氖灯 | [LED / 氖灯](c2/panel/T03.md) · [电路网表](c2/panel/indicators.cir) |
| T04 实体交互 | [按键及状态光](c2/panel/T04.md) · [CTRL 原理图](CTRL/NXT-CTRL.kicad_sch) |
| T05 固件 | [软件规则](c2/firmware/README.md) · [主机程序](c2/firmware/host.cpp) · [测试](c2/firmware/test.cpp) |
| T06 光学工艺 | [约束与试片](c2/optics/README.md) · [OpenSCAD 截面](c2/optics/coupon.scad) |
| T07 DFMA / 成本 | [制造与报价依据](c2/cost/README.md) · [逐项成本](COST_LEDGER.csv) · [复算](evidence/COST_TOTALS.json) |
| T08 历史档案 | [原厂参考与机制](c2/history/README.md) |

[Checkpoint](LATEST_CHECKPOINT.md) · [需求](REQUIREMENTS.md) · [引脚接口](INTERFACES.md) · [验证状态](VALIDATION.md) · [风险登记](RISK_REGISTER.csv) · [PCB BOM](PCB_BOM.csv)

从本目录运行以下数字流程。完整验证使用 Python 3、KiCad 9 CLI、ngspice、OpenSCAD、C++17 编译器和 make。非默认工具位置可用脚本选项指定。

~~~sh
make -C c2/firmware all test
python3 c2/verify.py
~~~

整个产品外观与结构处于所有者设计阶段。板框和固定孔保持未定，候选 PCB 仅有原理图及局部封装。 [数字测试记录](c2/evidence/DIGITAL_TESTS.json)
