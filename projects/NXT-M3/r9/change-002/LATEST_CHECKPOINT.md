# NXT 最新 checkpoint · CHANGE-002

2026-12-08 · R9 产品冻结与离线增量验证完成，实物资格开放。

续接已发布的 CAMPAIGN-002 `c79c844b5157cf137e9861b956230fed8867e04d` 与对应本地 GATE D checkpoint `5aadfbf`（证据封存 `e824f44`）。R14.7 实体基线。R29–R44 的模型、失败证据、决策和实体待验证边界仍可由原 checkpoint 跟踪。 [CAMPAIGN-002 checkpoint](../../campaign-002/LATEST_CHECKPOINT.md)

已冻结正式 R9；存档 DNP 网表与 PCB 位号、R15.2 三模块采购组重算、R33 低压差量、通信决策与固件 ECO。Python 显示回归 23 项通过，其中无屏用例 8 项。R16 S4 旧夹具回归 8 项通过。证据归档为主机回归、BOM 边界和稳态筛选。

本轮复用既有 DeepSeek 与本地工具体系的历史证据。CAMPAIGN-002 已登记的付费范围为电源参考件、供应与反例，未见覆盖本次产品变更的授权。新增付费调用为 0，历史预算未动用。协议资料由 Codex 核验一手来源，增量建议与回归在本地执行。后续经单独授权的 DeepSeek 工作可沿接口与 ECO 草案复核 TLS/配对和 ESP-IDF 资源占用、提出局部补丁与失败修正。

下一步为低压隔离夹具、独立就绪事实与 READY/U17 失效验证、本地按键和状态指示、R39/R40 回灌及残压数据、热态磁件与完整采购证据。外部管理屏扩展已记录接口边界，实体与采购工作各自待审。

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · MANUFACTURING — HOLD**

[产品变更报告](PRODUCT_CHANGE_REPORT.md) · [恢复与复现](REPRODUCE.md) · [主机结果](evidence/HOST_REGRESSION.log)
