# R10-C2 接口

下表为数字候选引脚，从 1 开始。高压和 LV 线束独立夹持，针脚观察面与维护顺序仍需实件确认。

| 链路 | 针序与功能 |
|---|---|
| PWR J1 | VIN_RAW、GND。面板外置 24 V 入口为 C1 的中心正极候选。 |
| PWR J2 | VIN_DIODE、VIN_SW。常开盖联锁闭合后供电。 |
| PWR J3 ↔ CTRL J1 | +5V、GND、RUN_EN、ARM_CLK、HV_READY、GND。请求与返回低态。 |
| PWR J4 | TEMP_SENSE、GND。NTC 10 kΩ 传感。 |
| PWR J5/6/7 ↔ DRV J2 | HVx、空、空、专用回流。四位 VH，压接位置 1 与 4，空位焊盘参与隔离审核。 |
| CTRL J6/7/8 ↔ DRV J1 | +5V、GND、DATAx、CLK、GND、LATCH、SHOW、GND。3.3 V 星形接口，每条发送支路独立串阻。 |
| CTRL J5 ↔ PANEL J1 | +5V、GND、PANEL_SIN、PANEL_SCLK、GND、PANEL_LAT、PANEL_REQ、GND、PANEL_LIGHT、KEY_CLK、KEY_LOAD_N、KEY_DATA、GND。 |
| CTRL J3 | GND、UART_TX、UART_RX、BOOT_N、ESP_EN。维修编程与 PWR 隔离。 |
| CTRL J4 | ARM_BUTTON_N、GND。需本地新上升沿请求武装。 |
| DRV J3–J5 | QS30-1 管座。2 阳极，3/13/12/11/10/9/7/6/5/4 顺序 K0…K9，1/8 空。 |

PANEL GPIO 候选 18/SIN、21/SCLK、15/LAT、16/REQ（与 ESP_EN 硬件门控）、1/LIGHT、38/KEY_CLK、17/KEY_LOAD_N、39/KEY_DATA。面板有当地 3.3 V、复位、默认关灯与 Ioff 缓冲。
CTRL 的 HV_READY 与 KEY_DATA 各经本地供电的 SN74LVC1G17 Ioff 缓冲后进入 ESP32-S3。连接器针序与软件 GPIO 保持一致。PANEL 位 71 对应 Γ 角件，三个电压指示 V 和三个电流指示 A 各有独立灌电流通道。

- DRV 每次移位 32 位，高位先发，位 31 和 30 保持零。面板 80 位高位先发，位 79–72 不装配，输出映射见 CSV。KEY_LOAD_N 低捕获数据，先读 QH 再移位，最后七个未用输入在 QH 帧最前，必须全为高。 [DRV 位表](evidence/DRV_DIGIT_MAP.csv) · [面板位表](evidence/PANEL_LED_MAP.csv)
- 复位持低 SHOW、PANEL_REQ、PANEL_LIGHT、RUN_EN、ARM_CLK。测试全零帧和当地复位后才请求输出。同期刷新与面板掉电自动消隐通过已有硬件门控及主机 transport 测试覆盖。硬件仅确认当地锁存发生，帧内容由固件校验。
- 武装后连续 HV_READY 60 ms 为已模拟的正常显示等待。上电就绪超时需目标端拉低 RUN_EN 并要求新本地 ARM，250 ms 是后续集成候选。已建立母线跌落由 PWR 异步清除，并由硬件阻止继续显示。HV_READY 是运行信号，只供数值门控。
- 板级接口长度、物理形状、安装点与最终板数待实体与工业设计协调。
