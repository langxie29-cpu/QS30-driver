# W0 冻结记录

仓库 langxie29-cpu/QS30-driver。GitHub 分支查询、远端 refs 和本地引用核对时仅见 014，按原指令 W0 在 eb8267fe54dd1bde9bfe4ce45435fef8bb521ab3 初始化唯一指定 xl/nxt-pmr015。原 xl/nxt-pmr014、RC013 及主分支未写入。RC013 父基线 95319838f95749318ea58a271221d947c5d4eb2b。

直接核验 PMR-014 本地审查包清单 108 项、Git 技术目录 92 项、RC013 外清单 74 项与证据 203 项，均一致。两份 ZIP 的 CRC 通过。014 交付与 Git 的 UPDATED-CAD 和 REGRESSION 内容一致。六组旧压缩波形逐个取最大值，对照 cut.csv。014 的 HUMAN-REQUESTS、DECISION-REGISTER、首批 40 项及器件缺口沿用，冲突项见 HUMAN-DECISIONS。

板级基准是 NXT-PMR-014/UPDATED-CAD，固件来自 NXT-ENGINEERING-CLOSURE-013/firmware。几何基准为 014 修订后板。读取 013 evidence.zip 的 basis、t4、cycles、soa、lowline、bxc 等原始文件。回归在独立副本执行。技术路径相对本包或上述冻结提交，旧制造数据禁止复用。
