# NXT CAMPAIGN-007 — C4 原理图候选检查点

继续自 `4f145ee`，使用生产运行时 `a95d7e9`。工程包含四个可编辑 KiCad 项目及通用的 DRV 原理图，连同原生 XML 网表、BOM、器件封装库、模型、原始失败证据、成本与剩余风险。C4 是工程验证检查点，SCHEMATIC_FREEZE、正式布线和 FAB_READY 保持 HOLD。实体试验、采购、付款和制造订单尚未授权。

- [工程审查及原厂依据](ENGINEERING_REVIEW.md)
- [三位与九位 EVT 的费用和验证范围](EVT_STRATEGY.md)
- [机械输入与 DFM](MECHANICAL_AND_DFM.md)
- [工单与门禁状态](CAMPAIGN_STATE.json)
- [原始失败证据](../c3/power/evidence/) · [电源原厂模型复跑](evidence/vendor-buck/)

在 KiCad 9 环境直接打开 PWR、CTRL、DRV 或 PANEL 下的 `.kicad_pro`。C4 的源可由 `tools/design.py` 和 `tools/generate.py` 再生。以下命令从 `projects/NXT-R10` 运行，所需工具为 KiCad 9、ngspice、OpenSCAD、Python 3 及本机 C++17 编译器。

~~~sh
python3 c2/verify.py
python3 c4/power/verify_startup_deadline.py
python3 c4/sim/verify_buck.py
python3 c4/eda/check_critical_pins.py
python3 c4/cost/compare_evt.py
~~~

KiCad 常用符号与封装通过原生库表加载。项目自定义审查封装在 `R10_Review.pretty`。运行几何清单时，向 `c4/eda/check_footprints.py` 提供 KiCad 官方 footprint 目录及输出 JSON 路径，使用 KiCad 自带的 pcbnew Python 模块。
