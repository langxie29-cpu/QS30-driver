# C2 数字验证和实体资格

已运行 KiCad 9 ERC 和原生 XML 针脚审计、Linux C++17 主机用例、周期开关模型、独立 ngspice 瞬态和低压指示灯网表、DCM 局部闭环筛查、成本复算和低压试片 CSG 生成。 [数字验证记录](c2/evidence/DIGITAL_TESTS.json) · [仿真测量](c2/evidence/SPICE.json)

| 实体或目标端资格 | 开放事项 |
|---|---|
| 电源 | 5 V Buck 动态、eFuse 实际限流与热锁存、启动前短路、支路熔断失效、LM51551 真实跳脉冲和 CCM、反向恢复、环路注入、输出容差及尖峰。 |
| 高压装配 | MPSA42G 成形套管、管座真品/批次几何、触及屏障、最终板框布线与 DRC、潮湿/热态净距以及实机残荷电压。 |
| 面板 | 低压试片、电流档与光仓串扰、B3F 键帽回弹、按键定位、面板弧面与遮光。氖灯最终路线及隔离仍待所有者。 |
| 固件 | ESP32-S3 平台 SPI/GPIO 调度、Wi-Fi 和实际数据源、器件失供/重接；Linux 已覆盖帧和模式语义。 |
| 供应 | 国内管座、铝面板、SMT 钢网和贴装报价，辨识明确型号、报价批次和运费。 |

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · PROCUREMENT — HOLD · MANUFACTURING — HOLD**
