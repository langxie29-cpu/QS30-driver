# PMR017-HOLD · 非放行候选

以本库 2a7295a 的 PMR-016 为输入。其 CAD 与固件和 70d2c80 完全相同。远端 #12 来自 3288089，#10、#11 仍开放。独立目录取代本轮审阅输入，禁止混用旧光绘、钻孔和新标记。详见 [决策与证据](DECISIONS.md)。

- cad 四板各只改标题栏。KiCad 9.0.2 重新运行 ERC、DRC、未连接、原理图一致性，各项 0。网络三元组、CPL、MPN 一致。36 个光绘层去除创建时间、项目版本行后与原层相同，4 个 job 的版本从 rev? 变为 PMR017-HOLD。checks/summary.json 保存摘要，光绘只作本机证据。未做独立 CAM 提网。
- 装配顶视图为独立坐标索引，+Y 向下，原 SVG 保留。positions.csv 含 700 项。PWR 18、DRV 33 × 3 共 117 个原缺标位置在新图有对应，81 个远置项排除。七个占位无完整定型证据，未替换。索引不证明极性、装配工艺或机械可行。
- layers.csv 使用原始 geometry.json，单位 mm。每侧扣 0.020，每个焊盘再扣 0.100。所有登记面值复现。41 行低于历史 2 mm 跟踪线，最小 1.800。空白表示该面无配对对象。计算只覆盖已登记网络的同层几何。
- firmware 仅改 main/interlock.h，在恢复服务时若 ARM 已超宽就进入故障。20 ms 空档的 21 ms 高电平仍存在。timing.csv 为五次独立主机试验，195 ticks 及两组写失败注入通过。未构建或烧录目标固件。23 份 ngspice 输出与原归档逐字节相同，仍包含反例。
- 本目录内运行 python3 assembly.py、python3 layers.py（Shapely 2）、python3 timing_check.py before.log after.log。主机 C 测试在副本执行 bash host.sh。复现每个时序样本须以各自 firmware 编译 gcc -std=c11 -Ifirmware -Ifirmware/mock -Ifirmware/main timing.c -o timing，再分别执行 ./timing 配参数 1、9、19、20、21。rev.py 仅应用于 PMR-016 原始 cad 副本。
- Harness / deepseek-flash 10 次，峰值估计 146592 微元。候选错误包括独立样本误串、DRV 实例当板型、空间索引漏非相交对象、反灌不等号反写。均经返工或独立纠正。待审技能提案为双层配对检查，要求按网名与层构造笛卡尔积，交叉比对原登记层，非重叠几何、圆焊盘与反向对均须保留。禁用自动批准。
