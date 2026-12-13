# R10-C4 产品需求

工业设计以已确认的所有者记录为准，包括后续批准的 Γ 状态角件和独立 V/A 灯位。 [所有者决策及 VA v0.4](https://github.com/langxie29-cpu/id/blob/9c0edd9/projects/nxt-nine-tube/R10-INDUSTRIAL-DESIGN-2026-12-08.md) · [形态约束](https://github.com/langxie29-cpu/id/blob/9c0edd9/projects/nxt-nine-tube/FORM-XII-REJECTION-2026-12-10.md)

| ID | 当前要求 |
|---|---|
| SYS-01 | 左侧九管 3×3，三个独立通道。每行三位数字带独立词头、单位和状态。 |
| SYS-02 | 无 TFT、LCD、OLED。辉光管承担数值，实体字符表示单位，实体灯和按键分别承担状态与模式选择。 |
| SYS-03 | 单 ESP32-S3、集中 24 V Boost 候选、多板静态 90 阴极。维持 PWR、CTRL、DRV×3 电气基线，增加独立 LV 面板电气候选。 |
| SYS-04 | 每行独立 n、µ、m、k、M 与 °、C、Hz、s、A、V、Ω、%、J。°C 和 A+V 允许，两种功率类型由数据源区分。无词头时全部词头关闭。 |
| SYS-05 | 每行四个小数点灯位，未激活不误读。一行三个或更多实体模式键和独立 VALID、UPDATE。行间柔光与 Γ 状态角件保持独立控制。 |
| SYS-06 | 控制与面板掉电、数据过期和 HV 就绪丢失后消隐有效数字，严重故障锁存停机。Wi-Fi 仅承担本地数据/管理，网络无硬件 ARM。 |
| SYS-07 | 无屏成本分别计入 PCB、电子件、LED、氖灯、按键、面板、绝缘、线束、适配器、物流和装配。保留 ¥250/300/350 研究档。 |
| SYS-08 | 整机长宽厚、管中心距、数字/单位间距、字符位置/版式、圆角/切角、柔光宽度、按键位置、最终板框/固定孔均留给所有者。 |
| SYS-09 | 数字研发许可。FAB、EVT、HV_POWER_ON、PROCUREMENT、MANUFACTURING 均为 HOLD。 |

九管原厂负载 1.5–3 mA/管。继续用 22.95 mA 为历史中心、29.7 mA 为压力角，不延伸为该批实物实测值。 [原厂参数图](../../docs/source_scans/QS30-1_原厂说明书_p2_基本参数表.png)
