# CAMPAIGN-012 固定入口

Astra 直接搜索限额 0。不得浏览网页、搜集报价或批量检索器件文件，包括借助编排脚本调用自身搜索工具。后续默认继承。先读本地证据、既有手册和 GitHub 工程快照。外部资料需求统一登记 research_queue.json，仅交独立 Browser Harness、确定性脚本或授权 Flash 处理。检索执行器不可用则标记 BLOCKED，Astra 不接管。此环境不提供会话工具禁用开关。

先读 MORNING_REPORT.md、progress.json 和 harness_registry.json。原始运行目录内用 python3 -B health.py 验证既有沙盒与历史账本，无付费调用。工作根由 config.py 相对定位。归档副本不含宿主工具、凭据或 SDK。supervisor.py 消费 queue 下的本地作业，已有运行禁止重新投递，结束后 .done 封存。禁止重跑 recover.py 或恢复旧付费队列。证据中 DELIVERED 仅表示进程交付了文件，工程状态以验收记录为准。

只使用 xl/nxt-c12-delivery，分支头须核对。试验 PWR、RC009 原版、采购资料必须分开。任何外发包均须脱敏。jiadama.online 只复用已配置的签名接口，禁止临时部署。
