# W4 回归与新旧边界

|板|ERC|DRC|未连接|网表差异|BOM 行|板上封装|
|---|---:|---:|---:|---:|---:|---:|
|CTRL|0|0|0|0|56|60|
|PANEL|0|0|0|0|156|79|
|PWR|0|0|0|0|176|180|
|DRV|0|0|0|0|131|135|

在独立隔离副本执行 KiCad 9.0.2 全严重度 ERC、DRC、schematic parity 和 XML/几何导出。BOM 料号按位号逐行对照 XML，非 REMOTE 的封装 ID 对照 XML、PCB 和 BOM。PANEL 含远置件，机械孔等不等同 BOM 物料。无背面锡膏，无规则排除变更。302 行线束板端核对通过，仅证焊盘网络。PWR 的 ARMED、ARM_EDGE、BOOST_UVLO、BUS_OK、HV_READY、OV2_N 及 VIN_SW、CUT_IN、BOOST_IN、HV_BUS、BOOST_SW 关键节点已核。原 CLR_N 九节点、U3/U24 两同型切刀及原阈值风险未被这些结果消除。

固件 ESP-IDF 5.4.0，PlatformIO espressif32 6.10.0。原工程能构建，但 RC013 和本轮都报 N8 预期 8 MB、配置 2 MB。新增 FIRMWARE-CHANGESET/sdkconfig.defaults，对 RC013 源码的两个全新副本分别构建，通过并确认生成头为 8 MB，告警消失。旧配置重建与 RC013 原件比较、两份新构建互比，以及新旧应用互比均各有 65 字节差异，均位于偏移 176–207 的 ELF SHA256 及末尾校验/摘要区。对应 ELF 和末尾 SHA256 实算匹配，分区和引导镜像哈希相同。未宣称逐字节可复现，未发布固件镜像。源代码和状态机未改。主机互锁 195 ticks、应用 mock 及 GPIO9/10 写失败注入通过，两个注入均 0 次 ARM 高写入。并未覆盖硬件引脚物理短路。

板框 PWR 130×100、CTRL 80×60、PANEL 100×70、DRV 100×80 mm。旧 STEP 厚度 1.51 和目标 1.60 mm 未齐。机械包络、散热片、套管、线束、管座、IDC30、松线和触及仍欠证。候选安全环新增人工触点、先后顺序和 READY 反馈，未并入现有 GPIO 状态机。四板零差异仅覆盖 014。新电路 CAD、机械和系统联合回归尚未通过。

证据见 REGRESSION-EVIDENCE。制造、装配、烧录、EVT、上电均 HOLD。
