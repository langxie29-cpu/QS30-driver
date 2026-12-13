# TPS54260 原厂开关模型

TI 原厂文件下载入口为 [SLIM272B](https://www.ti.com/lit/zip/SLIM272B)。归档内仅保存项目自身的试验电路、模拟日志及摘要。可从该 ZIP 提取 `TPS54260_PSPICE_TRANS/tps54260_trans.lib`，放置到试验电路同级目录后运行 `ngspice --define=ngbehavior=psa -b <deck>`。ngspice 需启用其 XSPICE 模型库。测试使用 KiCad 工具链自带的 ngspice 44.2。

- 原 ZIP SHA-256 为 `d882ae1d004ffcffc7179818c9be4c32b359d1161ab210c7a32843098bf6cffe`。
- 提取的 LIB SHA-256 为 `337d5c5f5f35468678e31a4d2fe6749e01ad71b1c47bafe42b66e9b489a2fa11`。
- 旧 33 kΩ / 2.2 nF 对照在同样约 0.8 A 峰值负载下测得最低 4.238375 V 与最高 5.280849 V，超出 4.75–5.25 V 筛查。此前 CAMPAIGN-006 网表的解析失败仍原样保留。
- 试验输出范围从 3.8 ms 测至 8 ms。电源入口 24 V 在 200 µs 内缓升，升流从 4.0 ms 起，卸载从 5.52 ms 起。该试验同时施加早期负载压力，后续需核 5 V 入口与下游全部 3.3 V、固件启动时序。
