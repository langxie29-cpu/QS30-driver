# Σ Laboratory · NXT-R10

CAMPAIGN-004 · CENTRALIZED INFORMATION MATRIX · R10-C1 数字工程候选

NXT-R10 将九支 QS30-1 排成 3×3。每行三支管组成一个独立编程的信息通道。一个 ESP32-S3 管理三个通道，一块共享 TFT 对齐显示名称、单位和状态。电源由一块 PWR 集中转换和分配，三块相同 DRV 各静态驱动三支管。

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · PROCUREMENT — HOLD · MANUFACTURING — HOLD**

| 交付项 | 文件 |
|---|---|
| 产品需求、系统架构和变更依据 | [REQUIREMENTS.md](REQUIREMENTS.md) |
| 板间接口、显示协议和上电约束 | [INTERFACES.md](INTERFACES.md) |
| 电源竞选及辅助显示选型 | [TRADE_STUDY.md](TRADE_STUDY.md) |
| 三种原理图候选 | [PWR](PWR/NXT-PWR.kicad_sch) · [CTRL](CTRL/NXT-CTRL.kicad_sch) · [DRV](DRV/NXT-DRV.kicad_sch) |
| 候选 BOM、价源、成本 | [PCB_BOM.csv](PCB_BOM.csv) · [SYSTEM_BOM.csv](SYSTEM_BOM.csv) · [PRICE_BASIS.csv](PRICE_BASIS.csv) · [COST_LEDGER.csv](COST_LEDGER.csv) · [复算](evidence/COST_TOTALS.json) |
| 制造规划和板框比例图 | [MANUFACTURING.md](MANUFACTURING.md) · [LAYOUT_STUDY.svg](evidence/LAYOUT_STUDY.svg) |
| 风险、验证和实体资格缺口 | [VALIDATION.md](VALIDATION.md) · [风险登记](RISK_REGISTER.csv) · [KiCad 数字核对](evidence/DIGITAL.json) · [电源模型](evidence/POWER_MODEL.json) |
| 交接记录 | [LATEST_CHECKPOINT.md](LATEST_CHECKPOINT.md) · [CAMPAIGN_STATE.json](CAMPAIGN_STATE.json) · [R65–R84](RESEARCH_LEDGER.csv) |

在本目录运行以下数字流程。三块板可分别用 KiCad 9 打开同目录的 `.kicad_pro`。器件和连线的共同数据来源为 `tools/design.py`。原理图上同名标号属于同一板内网络，各板以接口表和实际线束相接。

```sh
python3 tools/generate.py
python3 tools/check_eda.py
python3 tools/power.py
python3 tools/layout.py
python3 tools/cost.py
ngspice -b evidence/PWR_passive.cir
```

原理图可进行元件和连通评审。板框图记录区域、外形和装配包络，实物尺寸、PCB 装配焊盘、布线和绝缘资格仍待关闭。现有成本为公开价格锚与规划区间结合的结果。
