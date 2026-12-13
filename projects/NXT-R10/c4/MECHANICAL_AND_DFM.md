# EVT 布局输入和制造边界

原厂 QS30-1 扫描作为管外形与电极针序的证据。它未提供本批管座接触件尺寸和生成阶段所需的机械检验数据。GZC13-F 对应的管座、面板、光仓、接插件方向及线束弯曲包络需逐项确认。现在使用四种电气板型；三块 DRV 复用同一 PCB。 [QS30-1 原厂扫描](../../../docs/source_scans/QS30-1_外形图_放大.png) · [所有者的工业设计](https://github.com/langxie29-cpu/id/blob/9c0edd9/projects/nxt-nine-tube/R10-INDUSTRIAL-DESIGN-2026-12-08.md)

## 数字布局前置输入

- PWR 留出 Boost SW/高压母线与低压控制分区、能量路径测试点、计时网与 eFuse 测点、隔舱边界、联锁与泄放链检查点。DGQ、DSS 和 PowerPAD 需要可控的自行回流工序与焊后检查。分流、反馈和高噪声电流回路单独审核。
- CTRL 的 ESP32-S3 天线靠板边。按 Espressif 建议配置铜、部件、走线禁布区域，并与金属前面板、开关电源及线束留出实际结构空间。UART、BOOT、EN 与跳帽要从低压维护区域可达。模组同样使用小钢网或点膏自行回流。 [Espressif PCB 设计指南](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html)
- DRV 的单面贴装面集中全部有锡膏的 SMD；成形管、隔离套管、重负载电阻、连接器和管座线束在外包回板后自行安装。固定 SMT 有方向标记、同一面坐标定义和首件核验。每条高压支路、阴极行、测试点和维修访问路径应有明确编号。禁止用外包裸板铜与开槽尺寸掩盖器件本体的外露短脚距离。
- PANEL 保留现有 72 位独立灯电路、键组、背光间隙、适合自行焊接的工艺和可达检查点。LED 极性、贴装高度、波长与发光角、遮光以及 Γ 和 V/A 的光仓关系都需实物确认。 [Kingbright 原厂 LED 资料](https://www.kingbright.com/attachments/file/psearch/000/00/00/KP-1608SYCK%28Ver.25B%29.pdf)
- DRC 应由实测包络和安全签核确定净距、爬电、槽宽、层间隔离、板边、铜厚和禁布区域。采用独立连接点回查，从 PCB 焊盘的原生网络逐脚检查到四张原理图。当前原理图验收的数据已可用于 PCB 阶段复算。 [制造工艺能力](https://www.jlc-smt.com/vtechnology)

报价筛查先考虑 100 × 100 mm 以内的板厂档位和其外的真实面积档。这个边界仅用于比较制造成本。管中心距、最终板框和定位孔都等待所有者确认。没有约束到实装的板框或完成布线的 PCB 出现在本检查点。

## 本轮实测到的封装差异

| PWR 或跨板器件 | 校核结果 | 待核 |
|---|---|---|
| TPS54260DGQR | 本轮改用 TI DGQ0010D 自定义焊盘，外引脚 0.50 mm 节距、1.45 × 0.30 mm 焊盘和 4.40 mm 行距。EP 铜 2.20 × 3.10 mm，阻焊与 0.125 mm 钢网开口 1.83 × 1.89 mm。 | 热过孔与锡膏工艺依叠层独立批准。 [TI 原厂 DGQ0010D 图纸](https://www.ti.com/lit/ds/symlink/tps54260.pdf#page=54) |
| Littelfuse 0451001.MRL | 自定义库改为 1.96 × 3.15 mm、间隙 2.95 mm 的原厂推荐焊盘。 | 适配器限流、故障电压和保险丝分断能力按整机核验。 [Littelfuse 原厂](https://www.littelfuse.com/assetdocs/fuse-451-and-453-datasheet?assetguid=533cd5cc-956c-4243-867f-6ab5a62f6ba1#page=4) |
| LM51551DSST | DSS0012B 原厂铜盘尺寸与当前库面相符，1.90 mm 行距，0.50 mm 节距，中心铜盘 1.00 × 2.65 mm。 | 过孔、PGND 与 CS 回路、焊后检查。 [TI 原厂封装图](https://www.ti.com/lit/ds/symlink/lm51551.pdf) |
| EEU-FR1C101 | KiCad 引脚间距 2.00 mm，机身原厂直径 5 mm、高 11 mm，阳极为焊盘 1。 | 手焊极性、邻件余高与负载纹波热。 [Panasonic 原厂](https://industrial.panasonic.com/ww/products/pt/aluminum-cap-lead/models/EEUFR1C101) |
| JST B4P-VH | 原厂 3.96 mm 节距和 250 V AC/DC 额定值已查。库中相邻焊盘边到边为 1.26 mm，位置 2、3 为浮置导体。 | 针距额定值和未接线位置不足以证明装配后绝缘，需签核空位管脚、板端爬电以及线束污染边界。 [JST 原厂](https://www.jst-mfg.com/product/index.php?lang=2&series=262) |
| STP7NM60N | 原厂 600 V TO-220 的中脚及金属背板为漏极，库上相邻通孔焊盘的铜边距约 0.635 mm。 | 漏极至门极、源极、散热器及隔舱的间隙和回路寄生需单独审查。 [ST 原厂](https://www.st.com/resource/en/datasheet/stp7nm60n.pdf) |
