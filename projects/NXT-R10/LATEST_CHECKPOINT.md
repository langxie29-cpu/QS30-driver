# NXT-R10-C1 · R84 checkpoint

CAMPAIGN-004 已从 GitHub CAMPAIGN-003 Gate E `b3302eb` 进入独立数字设计。候选为 24 V 集中 Boost、单 ESP32-S3、三块相同的静态 DRV 和一块共享 SPI TFT。分支 `xl/nxt-r10-centralized`。 [入口](README.md) · [R65–R84](RESEARCH_LEDGER.csv) · [机器状态](CAMPAIGN_STATE.json)

三种元件级 KiCad 原理图均完成 ERC 与 XML 交叉审查，确定首选和备选拓扑。板内与跨板审计通过，量化阳极负载、弱输入和支路存能。现有装机低端 ¥303.97，含适配器、自装耗材与物流的首购低端 ¥455.42，口径含自备九支管。¥350 是当前有条件的装机研究区间；¥180/250/300 尚无当前材料低端覆盖。 [数字证据](evidence/DIGITAL.json) · [成本](MANUFACTURING.md)

保留开关级闭环和启动验证、两层实际布局与绝缘验证、管座与线束尺寸、合格供应批次，以及低压夹具与实体资格。强制实体门禁继续保持。 [风险与资格](VALIDATION.md)

研究 Worker 沿用原 ¥10 账本，增量两会话及 19 次请求。第一会话成功归档来源片段，价格和可售性由公开页面另行核对。第二会话末次返回 API 400，已按实计入原账本。累计无缓存保守计费上界约 ¥1.826608，余一会话。 [研究费用](CAMPAIGN_STATE.json)

发布边界是本项目的可评审候选、公共来源与派生结果。私有采购缓存、Worker 原始回执和环境本地信息留在原证据区。

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · PROCUREMENT — HOLD · MANUFACTURING — HOLD**
