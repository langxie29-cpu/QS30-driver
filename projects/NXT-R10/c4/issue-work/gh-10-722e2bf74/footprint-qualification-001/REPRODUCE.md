# 验证和回滚
使用解压后的根目录。cad 为数字候选，trial-only 是独立电阻封装试验。所有电路均不得投板、采购、装配或上电。

## 只读式回放
脚本写入临时副本，需要 KiCad CLI/pcbnew 9.0.2、工程用符号及脚印库、可用的 KiCad 9 全局 fp-lib-table（包括 MountingHole 与局部库），Python 3.13、Shapely 2.2.0 和 NumPy 2.5.5。本次使用同机已提取的 bootstrap-003、CAMPAIGN-006、gui-root，通过原 eda.sh 的 bwrap 环境运行，附加的 Python 包只安装在本轮 work/deps。未改系统库。运行前读取脚本，禁止优化模式跳过 assert。

```bash
bash tools/recheck.sh
```

四板 ERC、DRC --all-track-errors --schematic-parity 和网表由 CLI 重跑，比较预期退出码和对象计数。DRV/PWR 退出 5，分别有 252/279 项未连接。脚本从 evidence/baseline/PANEL 中恢复原 PANEL，在临时副本回放最终计划，比对 UUID 以外的铜对象后再跑 DRC。baseline、final 中为首次实跑结果。试验板独立 ERC 与 DRC 载于 trial-only/results；受控回放工单为 evidence/dispatch-mounting.json，工单里的历史路径仅适用于原机器。

## 复算或单步回放
- 在副本内从 evidence 目录运行 python3 ../tools/B.py 和 C.py，回根目录运行 python3 tools/qualify.py。它复查两套盘形、原始 XML、BOM、77 对集合和外部距离，重建各矩阵。新输入须先重导网表。判定仅适用于指定基线，变更器件、环境或资格依据须人工复审。
- 重新生成路由计划使用 g++ -std=c++17 -O3 tools/panel.cpp -o /tmp/fq-router，随后 python3 tools/panel.py evidence/PANEL.before.json /tmp/signal.json /tmp/fq-router 1201 900 1。用 tools/apply_plan.py PANEL 输入板 临时板 /tmp/signal.json 写入并填区，在同名工程文件副本中运行。用 tools/dump_board.py 临时板 /tmp/dump.json，随后 python3 tools/stitch.py /tmp/dump.json /tmp/signal.json /tmp/plan.json。最后从原始 PANEL 回放合并计划。浮点数与生成 UUID 可有差异，必须以回读及独立验证为准。有限协商最多 110 次出队，候选求解每组 90–100 秒外部超时。
- 电阻试验单独复制 cad 整个目录，在该副本上运行 python3 tools/land_trial.py 副本路径。该脚本只接受原 13 件几何。不得指向主候选原件。试验板需让 KiCad 解析 Trial、R10_Review、MountingHole 和标准库。禁止以排除项消除库警告。
- 如在原机重算，优先使用既有 Harness 和隔离目录。evidence/dispatch-*.json 是执行记录，含历史付费模型工单，验证不需要重新提交。evidence/harness/ledger.json 仅导出本轮计费与任务事件，原模型密钥、历史队列和完整数据库未打包。C 的第一次文件验收缺公式断言，其机器 PASS 被人工否决。保留错误原件日志以供审计，只有 C-equations/B-equations 的脚本和 CSV 作为输入。
- 分支 xl/nxt-footprint-qualification-001 从 cb16ae8 分叉，工程子目录为 projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/footprint-qualification-001。旧 ROUTING-004 和其他检查点未改。可切回原分支读取原候选，或在新分支用 git revert 按提交逆序回滚并复验。仅撤回 PANEL 时从 cb16ae8 的 routing-004/candidate-03/cad/PANEL 复制原 PCB 到新候选并重跑验收，预期重新出现三项开路。交付内增量 Git bundle 需已有 cb16ae8 对象。
