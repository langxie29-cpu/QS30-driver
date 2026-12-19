# Astra 资格判据 ｜ 2026-12-19
冻结原有规则、排除项和 2.00 mm 阻断筛查。按实际应力增加分类。以下为本轮签核边界，只有 Astra 可复审，无自动豁免。

|级别|适用条件与设计处理|
|---|---|
|A|同网仍查载流与热，低差异网必须能证明全状态低差且无需保护隔离才可按既有 LV DRC 设计。77 对中无此证明。|
|B|同一 HV 电路须逐段计算分压、开路全压、短路再分配和过载。保留 2.00 mm 初筛，不用标称差压消项。|
|C|HV 到基极、控制、采样或共地返回的应力边界。保留 2.00 mm，追到外部端口和故障注入。共地不提供安全隔离。|
|D|叠加封装检查。铜边、端子空气、壳面和板面、焊料、安装金属、孔壁分别取最坏。厂商额定和外壳均不能替代。|
|E|BOOST_SW 等重复尖峰路径另用历史 3.20 mm 作规划预警，实测峰值、波形、重复率和 SOA 未定时冻结。不能用该数替代高频校核。|

PASS 需已定应用标准及版本、正常与异常边界、最坏制造与装配路径、器件额定和热故障证据全满足。现有明确的机械或额定冲突、或无条件保留现状已被工程拒绝且必须改版的对象列 REWORK_REQUIRED，其余证据不足 HOLD。两者均阻断相关布线。筛查不足本身不证明标准不合规。

必须明确产品用途、可触及性、外接电源隔离与浪涌、绝缘功能/基本/加强、PCB 和模塑料 CTI、PD、最高海拔、湿热凝露、涂覆资质、实际层叠和工艺偏差。未定均作未知，无阻焊、开槽或涂覆抵扣。旧表 F.2/F.4 仅追溯。核对 [IEC 60664-1:2020 范围及修订入口](https://webstore.iec.ch/en/publication/59671)，其频率范围至 30 kHz。高频电压应另查 [IEC 60664-4](https://webstore.iec.ch/en/publication/2804) 及产品标准。没有取得适用版本全文与使用条件，未从 IEC 或 IPC 表格签发毫米值。工程冻结令适用于所有 77 对及其关联区域。

## 实际电压证据和计算边界
每行见 CLEARANCE-MATRIX.csv。VOLTAGE-DOMAIN-MATRIX.csv 使用相同主键，两个引脚及网络直接联结 KiCad XML、PCB、BOM。nominal_model_V 和 normal_static_screen_V 是直流条件模型，normal_max_V 保留未知。没有把母线值写成实际瞬态上限。启动假设从放空状态开始，带残压重启须另测。掉电时逻辑域可能先失供，不能假设控制端保持零伏。所有场景均缺动态实测、温度包络及最终绝缘构造。

- PWR U12.8 接 R29–31 和 R32，U12.10 接 220 kΩ R19。按 [TI LM51551 Rev E 第 7 页](https://www.ti.com/lit/ds/symlink/lm51551.pdf#page=7) 的参考 0.99–1.01 V 和 85–115 kHz，标称 1×(1+1728/10)=173.8 V。仅参考和独立 ±0.1% 电阻极值组合为 1.01×(1+1728×1.001/(10×0.999))=175.8874 V。该值未含偏置、纹波和环路。反馈上升过压门槛上端 113% 折合 198.7528 V。它是控制器独立条件推算，不能保证限幅，也未证明系统将达到该值。反馈断线时该推算失效。
- 独立比较器 U10.3/5 为 OV_REF、U10.4 为 OV_SENSE、U10.1 接 CLR_N。按 [TLV3011B §6.9](https://www.ti.com/lit/ds/symlink/tlv3011b.pdf#page=8) 的 25°C 表中 1.223–1.260 V 与 3×499 kΩ/10 kΩ 阻差，静态门槛 183.94–190.26 V，典型 187.17 V。只有在该链正常工作时才有意义。未覆盖输入失调、温漂、迟滞、过驱、关断延时、储能、供电失效及 CLR_N 后级反应。195 V 为继承试算点，不能据其封顶。R45–48 另一只短路时在 198.753 V 代理下仅距 200 V 连续值约 1.25 V，最坏 181.37 mW。C32+C33 按标称 4.8 µF 在该点约 94.8 mJ，实际储能、泄放轨迹与切断前输入仍须计算。
- 分压每颗取 Vbus×Ri/ΣR。B.py 对 195 V 固定母线逐串枚举全部阻差端点和单短，逐列分别取最大值。B.csv 的 normal_V 仅指该假设下完好支路。开路点保留全压情景。分压链下臂开路或上臂短路还可能损坏输入或改变反馈工作点，固定母线模型不含钳位与再调节。启动与关断不能直接沿用稳态均分，需寄生电容及泄漏。
- DRV 阴极经飞线及 QS30-1 放电路径取电，参考 K 对 B/E 在关断时按母线量级，导通按实际饱和及管压，浮置阴极和供电先后均不定。Q2–31 的 1=B、2=E、3=C 逐脚对照 XML。PWR Q2 为另一器件，SW 关断近似母线加整流压降及振铃，瞬时应取 |VSW−VGATE|、|VSW−VSHUNT|。3.20 mm 是高频预警，无足够峰值、频率适用条款和结构证据供批准。

## 证据登记
以下为复用项目证据和本轮可核对的公开来源。厂商尺寸、经销资料和实际采购批次分层使用。缺精确受控图的字段明确保留。检索日期为 2026-12-19 主机日期。
- S0 见上文 IEC 范围、QUALIFICATION-HISTORY.md 及 evidence/history.log。矩阵几何为设计文件中的名义铜，未实测板件。工具对矩形、圆、椭圆及圆角矩形按其内缩矩形间距减半径和解析求解，限制正交方向。最坏装配空气距、爬电距和固体绝缘均无测量值。总侵入 0.10 mm 仅作敏感度（每侧 0.05 mm），没有供应商承诺。
- S1 [晶导署名 C4749118 第 1、3 页](https://datasheet.lcsc.com/lcsc/2208091800_Shandong-Jingdao-Microelectronics-MMBTA42_C4749118.pdf)，结合 R14.2 审计及第 3 页原图历史哈希。额定 300 V 与端子间距分别审查。现 BOM 仅写 MMBTA42，须锁定厂家和受控图。
- S2 [ST STP7NM60N](https://www.st.com/resource/en/datasheet/stp7nm60n.pdf)，第 1 页型号、额定与漏极散热片。孔径和焊盘取 KiCad 实板，厂商背书的成形及孔盘工艺缺失。
- S3 [Rubycon 250BXC4R7M8X11.5 分销页](https://www.digikey.com/en/products/detail/rubycon/250BXC4R7M8X11-5/6182463)，径向 3.50 mm 脚距。S4 [TDK 旧目录镜像第 32 页](https://www.ic-components.ru/files/82/C3225X7S2A475K200AB.pdf#page=32) 3216、100 nF、630 V。两者均需精确采购号有效性、端子和最新推荐图，未移用 TDK 2V 或 2W 电压代码的焊盘。
- S5 [RT1206BRD07576KL 分销资料](https://www.lcsc.com/product-detail/C870802.html)，S6 [RT1206BRD07499KL 原厂规格](https://yageogroup.com/component-documentation/download/specsheet/RT1206BRD07499KL)，S7 [RC1206FR-07442KL 分销资料](https://www.tme.com/us/en-us/details/rc1206fr-07442kl/smd-resistors-1206/yageo/)，S8 [RC1206FR-07220KL 原厂规格](https://yageogroup.com/component-documentation/download/specsheet/RC1206FR-07220KL)。工作电压受功率与温度限制，0.25 W 不能外推热态，短时过载和耐压试验值未当作工作值。
- S9 [Yageo Chip Resistor Surface Mount — Mounting V.10，图 4 表 1，第 4 页镜像](https://sigma.octopart.com/138820526/technical_drawing/Yageo-RC1206JR-070RL.pdf#page=4) 给出 1206 回流外跨 4.2、内距 2.2、盘长 1.0、盘宽 1.5 mm，贴装精度栏 ±0.25 mm。属通用安装指南，具体 RT/RC 采购号及钢网尚须复核。贴装偏差不会移动 PCB 铜盘，却会影响端头对邻盘的路径。
