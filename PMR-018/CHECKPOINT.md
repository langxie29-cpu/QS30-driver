# NXT-PMR-018 · 续跑点

基线 a73000da8569487438bb2ffff1195be3fca3bec8，分支 xl/nxt-pmr018-hold。只在 PMR-018 目录运行。禁止合并、放行或实物操作。

1. 环境为 Python 3.13、Shapely 2.2、GCC、KiCad 9.0.2。保留本机 #13 的 B/work/checks，每板 gerber 子目录须匹配 PMR-017/checks/summary.json，重导的时间戳不同会拒绝。用各板 PMR-017 PCB 离线导出独立 PTH 至私有临时目录，参数为 kicad-cli pcb export drill --excellon-separate-th -o OUT BOARD。使用 bash audit.sh CHECKS OUT。结果见 audit.txt。光绘与钻孔不随 PR 分发。
2. 目标构建实际用本地已缓存 PlatformIO，指定 PLATFORMIO_CORE_DIR 为缓存真实路径，分别复制 PMR-017/firmware 到四个新目录，后两份 sdkconfig.defaults 追加 CONFIG_APP_REPRODUCIBLE_BUILD=y。逐份执行 platformio run -d DIR -e esp32s3 -j 4，再比较三种 bin。复用脚本 bash repro_build.sh NEWDIR 封装后两次应用比对，脚本已做语法检查，实际净构建先于脚本整理。原日志位于本机 018/{symlink,target,clean,r1,r2}.log。
3. x.l #16 8b8a0eee72d78aa2ff681135fdfd38b328f62a83711663ce4a0df7b040c8b2e0 的隔离副本仅切换 B 项目键。cost-ledger-audit → controlled/live.py → dispatch_local.py → Harness。专用账本 ~/.local/state/NXT-PMR-018/ledger.db。本机 018/B 有任务卡、回执、候选与 meter.json。不得重放已计量任务。原始候选未自动执行。
4. [调用表](calls.csv) 为 23 次 deepseek-flash，输入 7,749、输出 40,287、缓存读字段 128。峰值估算 337,800 微元，含 INS 失败 34,446 微元，余额上限 4,662,200 微元，账单未确认。22 份候选摘要已核，不能按数量推断通过。INS 输出耗尽后拆分，CAM 仅返回工具标记未执行，PAIR、X2、BOM、LOCK、STATE、HOLES、CLASS、VERIFY 未采用。JOIN、SCOPE、ARM、PULSE、FLASH、NET、ISLAND、REF、PTH、NEG、CROSS、BUILD、REVIEW 提供实现、回归与评审草案。
5. 实际分工存在偏差。DSH 无工具权限，测试由本机确定性程序执行。Astra 除架构和验收外还直接组织命令、修订候选、编写回归入口及报告，含注册 ID、板间同名网、圆角平移和限时监视器的纠错。未执行网络搜索。018/audit-window.txt 截取首个任务卡至汇总验收后 53 个 shell 调度批次的首行摘要，SHA256 24a60016a583a96089131a26564082e0325c43c9b5822c5b1d1f307aa6826aa5。未含前置检查和后续交付，不等于逐命令数或模型调用数。无 Astra 供应商计量。

## 待审规则

建议增加双面 CAM 回归规则。先锁定光绘摘要，再分别用标签多集、无标签铜岛及独立镀孔中心比较。强制包含同名网跨板、反向记录、负片拒绝、桥接、断开和非原点圆角矩形样本。未支持的绘图命令或更换版次须中止。仅生成核查证据，禁止修改制造资格。候选待独立审查，未启用。

下一轮从 README 末表和 faults.md 恢复。没有新增授权前仅数字分析。
