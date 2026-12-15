# C011-ROUTING-002 · §07 调度交接

2026-12-16 · NON-RELEASE。输入 7a318e00f704857c106c06b7e3a82a0fdbf230ab，未修改前一候选和 R3。沿用计划 fe0b944c，历史 11 项维持原记录。授权账本继续绑定 §06，§07 正文独立验签并记录策略哈希 bf20c78a690b153f08b477f26a3a3bc1fd956f0e7cf06f94f110fb1fcfffac86。

接收服务曾仅允许一次 §06 修订，之后正文追加或仅 updated_at 改变都会触发拒绝。运行时 34c060247c3049fbcb327d92e4a8e5686fa7f92c 固定所有者、工单身份、计划及 §07 内容，忽略单独的时间戳变化。后续未经核准的内容变更仍会阻断接收。

新任务使用 DeepSeek，单任务 ¥5 上限，一次执行，最多 25 次请求。每次请求在事务中按保守上界预留，失败请求计次，费用不明则保留预留并暂停。启动前 DeepSeek 已结算 ¥1.512142，可用 ¥13.487858，GLM 可用 ¥3。无新增转账、付费回退或新规划。tests.log 为隔离账本测试，测试任务未进入生产队列。

[任务依赖与交付路径](graph.json) · [执行策略](policy.json)。Freerouting CLI v2.6.0 使用[上游发行包](https://github.com/freerouting/freerouting/releases/tag/v2.6.0)，Linux x64 tar.gz SHA256 dafccebde17577c6752e755eaba40504a6b37df03842b57be8b1bc9d17132445，程序 SHA256 b2f9227b9fca5f63b0f48b678fc269b86fb8fd36ccc35e538e16ba069f6d3e65，仅在隔离无网络环境中挂载。

调度器按图执行，资格不足保留原始板与阻塞证据。候选及工具原始记录保存在任务工作区，独立校验后保存检查点。工单自动回写节点状态。第一版基线未连接数 CTRL 72、DRV 272、PANEL 161、PWR 285。DRV 与 PWR 特殊筛查仍有 60 对与 17 对。节点通过不构成板级签核。原理图冻结、正式布线发布、FAB_READY、采购、制造、投板、EVT、高压上电全部 HOLD。
