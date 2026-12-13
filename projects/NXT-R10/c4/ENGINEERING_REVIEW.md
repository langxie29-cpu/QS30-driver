# NXT-R10-C4 工程审查

本轮沿用 `4f145ee` 的九管、集中电源、单 ESP32-S3 和四类板。对照 `9c0edd9`，Γ 位于面板位 71，三行各保留独立 A/V 灯位。状态角件、铝前面板、管中心距、光路坐标、外壳包络、装配孔及最终板框的尺寸由所有者确认。

## PWR

- 原 WP03 的直接母线 47 Ω 开机前短路失败已逐字复现。新增 PWR-3.3 V 驱动的 330 kΩ / 1 µF 启动计时。未武装时开漏缓冲器钳位，BUS_QUALIFIED 建立后 SEEN_BUS 通过三极管保持钳位。超时比较器直接拉低 CLR_N，关断 Boost 输入 eFuse 并抑制 PWM。ARM 的原上升沿逻辑和既有母线失压、过压、联锁与温度链保留。T0 是 ARMED 建立，故障在此前已存在。 [TLV3011B](https://www.ti.com/lit/ds/symlink/tlv3011.pdf) · [TPS2660](https://www.ti.com/lit/ds/symlink/tps2660.pdf) · [TDK 计时电容](https://product.tdk.com/en/search/capacitor/film/rfi_general/info?part_no=B32520C0105J000)
- ngspice 按计时件有效容差、门限包络、0.2 µA 的 PCB 漏电假设计算的最慢比较器动作 225.422 ms。联立原周期模型并使用最慢计时，21/24/26 V 三组均在 225.43 ms 内请求独立断流。32 个健康角点最慢约 63.30 ms 进入 READY。母线建立后的短路在注入后约 0.20 ms 触发原有失压链。 [计时及 Boost 证据](evidence/startup-deadline.json)
- 候选计时电路仍需证明共用 CLR_N 的清零脉宽、供电跌落时序、BUS_OK 短脉冲及残压再次武装的边界，以及 eFuse 实际断流延迟和失效后的保护。计时电容短路、钳位短路或比较器输出开路均可能使新增定时失效。TPS26600 的 402 kΩ 模式依赖热关断进入锁存。原厂明确说明短接 RTN 和 GND 会关闭 eFuse 内建反接防护。UVLO 上臂以 137 kΩ + 1 kΩ 取代未获原厂规格的 138 kΩ 订货编号，保持名义分压。现有前级 SS36 提供反接阻断，整机的单一失效反接后果与保险丝/适配器协调仍须签审。 [TI eFuse，§9.3.5.5](https://www.ti.com/lit/ds/symlink/tps2660.pdf#page=26)
- 100 Ω 分支熔断电阻的浪涌、持续限流输入和人体可接触位置须独立核定。24 V 经升压电感、整流器可形成被动馈通，禁用 PWM 不能代替切断输入。正常负载、空载、冷启动、支路短路、主反馈开路、eFuse 短路及盖联锁属于不同验证工况。双泄放与单链开路按原有门限重新见证，独立核对外壳内外的绝缘、PCB 与连接器几何。 [分支熔断电阻原厂](https://www.vishay.com/en/product/28737/) · [C2 风险和计算](../c2/power/README.md)
- 5 V Buck 的历史网表先因重复器件解析失败。原 33 kΩ / 2.2 nF 的原厂开关宏模型样本在 24 V 及约 0.805 A 阶跃下测得 4.2384–5.2808 V。C4 补偿改为 10 kΩ / 22 nF，100 pF 保留。仅修订补偿的 27 组平均模型初筛通过，范围 4.8540–5.1137 V。加入原厂参考电压与原 1% 分压误差后越界，最低 4.6752 V、最高 5.3017 V。现增加 100 µF / 16 V 径向储能及 0.1% 分压，两者计入原理图及 BOM。59 组平均模型含分压温漂、陶瓷有效电容、电解容量与等效电阻，4.7577–5.2119 V。平均模型从稳态开始，未越过器件模型、过流、低负载跳脉冲、校准误差、上电及热资格的门限。 [TPS54260 原厂模型和设计资料](https://www.ti.com/product/TPS54260) · [59 组扫描](evidence/buck_average.json) · [Panasonic 储能电容](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUFR1C101)

## CTRL、PANEL 与封装

- 原生 ERC 的四板各为 0 错误、0 警告。实际原生 XML 与生成源、组装 BOM、跨板针序一致，90 阴极与 72 灯位的映射通过回查。GPIO12 对应 ESP 模组焊盘 20，GPIO39 对应焊盘 32。两条输入返回各经过 CTRL 侧的 SN74LVC1G17，从分别供电的器件进入 CTRL 的 GPIO。 [ERC、BOM 与网表证据](../evidence/DIGITAL.json) · [Espressif 模组原厂规格](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) · [TI Ioff 缓冲器](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf)
- KEY_DATA 源于 PANEL 3.3 V 供电的缓冲器，HV_READY 源于 PWR 3.3 V 供电的与门。Ioff 在 VCC 为 0 的条件核定，非零失电区间仍需分供电验证。连接器 5 V 电源脚与这些数据线分开。UART/ESP_EN 维修线束、上电/复电触发、启动绑带、PANEL 中帧失电及回插时首次锁存保留为实测项。 [TI SN74LVC125A](https://www.ti.com/lit/ds/symlink/sn74lvc125a.pdf) · [接口](../INTERFACES.md)
- CTRL U2 的 MR_N 接 CTRL_3V3，WDI 经 J2 跳帽接 HEARTBEAT，RESET_N 接 ESP_EN。WDI 悬空会禁用外部看门狗功能，运行测试需要记录跳帽和 WDI 边沿。2.93 V 典型监控阈值与 ESP 3.0 V 推荐下限之间仍须检查掉电时的 RUN_EN、SHOW 和 PANEL_REQ。3.3 V LDO 用 5 V 供电，0.5 A 连续条件下估算耗散 0.85 W，PCB 铜区及封闭环境下结温需按实际负载占空比评定。 [TPS3828](https://www.ti.com/lit/ds/symlink/tps3828.pdf) · [AP7361C](https://www.diodes.com/datasheet/download/AP7361C.pdf) · [Espressif 电源清单](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/schematic-checklist.html)
- 42 种封装的 CAD 焊盘编号及尺寸、焊膏面和围栏已导出。全部实连焊盘都可在库中找到。原厂机械图、厚度、推荐焊盘与实物方向的逐项签核仍开放。优先件为 TPS2660 PowerPAD、TPS54260 DGQ、LM51551 DSS、ESP 天线摆位和地焊盘、JST VH 空脚、GZC13-F 管座与盖联锁。各 footprint 的 courtyard 含工艺留量或天线区域，裸件轮廓需查原厂图。 [KiCad footprint 清单](evidence/footprint_lands.json)
- DRV 当前只在 F.Paste 上装 96 个有编号焊膏位、275 个有编号焊盘，三板同一设计。MJD340-13 的 DPAK 原厂推荐铜间隔为 10.700 − 5.700 − 2.600 = 2.400 mm。扣原 C2 0.40 mm 工艺误差，铜间隔刚到 2.00 mm。外露集电极短脚的标称横向间隔，按 2.286 mm 中心距、0.88 mm 中脚最大宽度和 1.14 mm 外脚最大肩宽计算，约 1.276 mm。故默认 DPAK 图纸无法证明满足当前 2.00 mm 筛查。按相同方法，SOT-23 C1 约 1.11 mm，SOT-223 亦有中央集电极约束。维持本地成形 MPSA42G 作为数字候选，仍须检查成形应力、套管覆盖、焊后位置、鬼影及热漏电。 [Diodes 原厂 DPAK](https://www.diodes.com/datasheet/download/MJD340.pdf#page=6) · [MPSA42G 原厂](https://www.onsemi.com/pdf/datasheet/mpsa42-d.pdf) · [DRV 历史审查](../c3/driver/RESEARCH_CHECKPOINT.md)

BOM 统一用 Yageo R/K 订货规则，修正 164 个原理图位号、九位实装计 298 个电阻的旧订货码。保护电阻保留其专用 MPN。 [Yageo 原厂 10 kΩ 订货编号及封装](https://yageogroup.com/component-documentation/download/specsheet/RC0603FR-0710KL)

正式布线前，需按电位、绝缘功能、材料组、污染等级、海拔与外壳隔离确定整板约束。2.00 mm 是既有局部器件筛查值。板框和连接器服务空间需复核真实机械包络。当前无原理图冻结或制造授权。

## Buck 稳定性与装配补充

- C4 已校对入口保险丝和 Buck 的 DGQ0010D 原厂焊盘，且保留 LM51551 的 DSS0012B 图纸链。自装 PWR 的热过孔、钢网厚度、散热铜和回流检测跟随实际叠层复核。 [焊盘核查](MECHANICAL_AND_DFM.md)
- 独立线性环路筛查中，额外延迟假设为半个开关周期时，最小相位裕度约 52.13°；假设为一个开关周期时为 34.34°，有 6 组低于 45°。8.2 kΩ 补偿候选在同一延迟筛查下最小约 51.21°，但在原有 4.75 V 门槛下最低仅 4.7433 V。保留 10 kΩ 作为待核候选。开关模型、实际环路、COUT 及延迟抽取仍影响放行。 [线性环路筛查](evidence/buck_loop_screen.json)
