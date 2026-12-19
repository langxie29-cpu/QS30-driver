# 资源效率报告（QCA002 第二轮，草案）

> **数字口径：以下为 handoff 前账本快照，最终数字由程序追加的账本为准**（`evidence/harness/retry2-stats.json`）。第一轮 `evidence/harness/ledger.json` 是旧快照，不得用于第二轮结论。

## 1. 调用与费用（handoff 前账本）
| 项 | 值 |
|---|---|
| 总调用 | 116 次（第一轮 25 + 第二轮 91） |
| 累计 charge | 3,917,483 µCNY = ¥3.917483 |
| 预算 ceiling | 8,000,000 µCNY = ¥8 |
| 剩余 | 4,082,517 µCNY |
| 第二轮 | 91 次 ¥3.705881（deepseek-flash 74 次 ¥2.625458；deepseek-v4-pro 17 次 ¥1.080423） |
| 配额阀 | SQLite trigger 上限 160 次（retry2 cap 160）；单响应 max_tokens 8192 |

第二轮按任务：assembly 12 次 ¥0.372998、spacing 47 次 ¥1.961835、basis 18 次 ¥0.945686、reports 14 次 ¥0.425362。spacing 占第二轮费用 52.9%，是唯一返工 4 次的通路。

## 2. 检索与去重
- 按 4 条并行任务（assembly/spacing/basis/reports）分路，各写自家 owned 文件，避免重复检索同一输入。
- 输入目录只读、不拷贝整份输入；只用 Python 摘要（`json.load` 取键、路径列举）替代 `cat` 大文件。
- `scan.csv` 结果集去重后为 1790 行（spacing 曾误产 32,920 行 / 11.16 MB 的超量扫描，去重/收紧谓词后回到 1790 行），这是本轮最大的浪费来源。
- 历史证据（旧矩阵、历史版）只登记不重算，避免重复劳动。

## 3. 缓存
`evidence/cache/` 与 `tools/cache_worker.py` 复用已归档的几何/CLI 结果，第二轮 cache_read 累计 984,832 tokens（flash 899,968 + pro 84,864），远高于 input_tokens 199,912；缓存命中降低了重复读取输入的计费。分任务 cache_read：spacing 540,544、basis 180,736、reports 157,312、assembly 106,240。

## 4. 剩余证据缺口
1. 无现行完整版标准可签表值：IEC 60664-1:2020+AMD1:2025(Ed3.1)、IEC 60664-4:2005、IPC-2221C 2023-12 仅目录；2007 镜像仅历史参考。
2. IEC 62368-1:2023 产品归属未定，无法支取条款路径。
3. ST DS12751 TO220 联合极值最大对角线未算；STP7NM60N 无锁定厂源（分销标 Obsolete 非 PCN）。
4. 4 种 R 与 C33 精确贴装未证；13 颗 R 试验盘未合并；PWR/DRV 126 顶面贴装能力（SPI/AOI、钢网）未确认。
5. Q2 真实装配风险与 J1 24 V 可触及边界需独立评定。

## 5. 后续自动化
- 把“只读勘察”前置成一次性摘要脚本，杜绝“全回合只读、0 交付”的浪费（第一轮即因此被拒）。
- spacing 谓词收紧写进校验（`net_rank` 不得 <2），运行后强制检查 `__pycache__` 与行数上限，防止超量扫描与归属失败。
- 增量 bundle：第二轮只提交增量（18 项），复用第一轮基线，避免重复生成。
- 费用按任务记账并在 handoff 前自动落盘，避免以旧账本作结论。
- 标准缺口自动登记为 BLOCKER_A，不阻塞工程交付物产出。

## 程序终账（最终，第二轮重试）
- 总调用 123 次（第一轮 25 + 第二轮 98），累计 charge 4062387 µCNY = ¥4.062387；ceiling 8000000 µCNY = ¥8，剩余 3937613 µCNY；调用 trigger 上限 160，已用 123。
- 第二轮 98 次 ¥3.850785：deepseek-flash 81 次 ¥2.770362；deepseek-v4-pro 17 次 ¥1.080423。
- 第二轮按工单：assembly 12 次 ¥0.372998；spacing 47 次 ¥1.961835；basis 18 次 ¥0.945686；reports 14 次 ¥0.425362；handoff 7 次 ¥0.144904。
- 以上是程序从 ledger/runtime.sqlite3 重算的最终数；handoff 文件正文的数字是 handoff 前快照。用户重置后的 cap/budget 调整与人工修复见 evidence/harness/retry2-quota.json、retry2-spacing-manual-repair.json、retry2-run-notes.md。
