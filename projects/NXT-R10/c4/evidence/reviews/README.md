# 独立模型复核记录

以下为模型原始回执。工程结论使用原理图、KiCad XML 和原厂资料交叉判定，原始回执中的判断只有核实后才入账。

- PWR 纸面 FMEA 正确识别计时电容短路、钳位击穿和失供时序需审查。原始回执对 SHDN 高电平的描述有误。TI 将 SHDN 低电平定义为关断，原理图 ARMED 高时允许 eFuse，CLR_N 异步拉低使 ARMED 低。CLR_N 现有 10 kΩ 上拉，仍需检查总容性负载及异步清零最短脉宽。 [TI TPS2660](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=6)
- CTRL/PANEL 回执对非全失电期间的边界提出正确关注。回执关于 WDI 悬空会导致看门狗复位的描述有误。TI 明示该模式禁用外部看门狗超时。HV_READY 和 KEY_DATA 的源在各自 3.3 V 域。完整的 U11/U12/U13 映射、LED_ON 驱动、CT 电容、级联与按键回程已由原生全网表回查。 [TI TPS3828](https://www.ti.com/lit/ds/symlink/tps3828.pdf#page=4) · [接口图](../../../INTERFACES.md) · [关键焊盘数字验证](../critical_pins.json)

两项回执均限于桌面证据，保留原厂热、绝缘、装配和物理实测门禁。GLM-5.4 未达到运行时单次预留门槛。另有一笔 GLM-5.3-Flash 已发出但未取得有效计费回执，生产运行时保留该预算。
