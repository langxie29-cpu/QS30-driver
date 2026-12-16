# Freerouting 2.6.0 · NON-RELEASE

2026-12-16 上海时间 12:48。启动日志为 UTC，截取到两板各自进入自动布线阶段。仅证明开始。最初加载 /input.dsn 时 changeFileExtension 报异常，随后两板均已实际读入并完成扇出。保留异常原文。沙箱断网，遥测不可用。

CTRL 临时工具以后台方式调用，工具退出后子进程未能持续。PANEL 外层 timeout 100 返回 124，内层为 105 秒。使用两份既有 DSN 的独立副本，保留 fix 铜线和禁布区，副本中 smd_smd 间距从导出的 50 µm 收紧到工程默认 200 µm。KiCad 源文件未改。两项本地 systemd 用户服务独立运行，分别限时 45 分钟，无模型重试。

    /freerouting-cli -de /input.dsn -do /result/output.ses -mp 12 -mt 1

输出留在本机各板独立 result 目录。未签核 SES、回读、DRC、回流或供电。原任务 HOLD 记录及 DRV、PWR 资格门禁不变。
