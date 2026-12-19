# 复现说明（QCA002 第二轮，草案）

所有输入位于只读目录 `/work/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/qualification-criteria-audit-002`，以该候选根为基准。**禁止修改输入、禁止拷贝整份输入、禁止联网、禁止操作 Git。** 临时文件只能放 `/tmp`。

## 1. 环境前提
- **KiCad 9.0.2**（命令行 `kicad-cli` 与 Python 模块）必须可用；版本不符则 ERC/DRC/parity 结果不可比。
- Python 3（标准库即可，脚本不联网）。
- 归档证据以候选根为基准：`evidence/geometry.json`、`evidence/drafts/`、`evidence/cli/`、`evidence/cache/`、`evidence/inputs/`。

## 2. 临时复制后执行 CLI
不要原地跑。先在 `/tmp` 建临时工作区，把候选根复制过去后再运行：

```
QCA_ROOT=projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/qualification-criteria-audit-002
rm -rf /tmp/qca002 && mkdir -p /tmp/qca002 && cp -a "$QCA_ROOT/." /tmp/qca002/run
cd /tmp/qca002/run
tools/cli.sh            # 封装 kicad-cli：ERC、常规 DRC、parity、排除项检查
```
四板预期读数：ERC 0、常规 DRC 0、parity 0、排除项 0；未连接 0/0/252/279；DRV 与 PWR DRC 退出码 5。读数不同即复现失败，须保留失败证据。

## 3. 几何测量
```
python3 tools/measure.py evidence/geometry.json
```
输出写入当前工作目录（`/work`），不要写回输入目录。

## 4. 根目录运行已通过的脚本
`assembly.py` 与 `spacing.py` 是第二轮 PASS 的产物，必须在候选根（即脚本所在目录）运行，输入根用 `Path(os.getenv("QCA_ROOT","."))` 解析：

```
cd /work
export QCA_ROOT=projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/qualification-criteria-audit-002
python3 assembly.py
python3 spacing.py
```
`spacing.py` 第二轮曾因放宽 `net_rank hi<1` 产生 32,920 行 / 11.16 MB 超量扫描与多余 `__pycache__`（归属失败）而被手工回退；现行为 89/89/1790 行，只覆盖高压/开关/浮置对，低压对由原生 DRC 负责。**不得再放宽该条件**，且运行后不得在输入目录留下 `__pycache__`。

## 5. 脚本检查（写盘前自检）
```
python3 -c "import ast,sys;[ast.parse(open(f).read()) for f in ('assembly.py','spacing.py')];print('syntax ok')"
python3 -c "s=open('SUMMARY.md').read();assert len(s)<=1500;print('SUMMARY chars',len(s))"
for f in SUMMARY.md DECISION-REQUEST.md REPRODUCE.md RESOURCE-EFFICIENCY-REPORT.md; do test -s $f || echo MISSING $f; done
```
交付文件仅 4 个 handoff：SUMMARY.md、DECISION-REQUEST.md、REPRODUCE.md、RESOURCE-EFFICIENCY-REPORT.md，写在 `/work` 根目录。

## 6. 增量 bundle 前提
- 第二轮 bundle 相对第一轮（基线 `43d81c209ae22c59a5f2bb8074a276a4b4352d2d`，分支 `xl/nxt-qualification-criteria-audit-002` 继承 `42e5dffe5c3a2ccd9dfdc703a253dd61d430b391`）为**增量**：只新增/更新 14 个核心交付 + 本 4 个 handoff，共 18 项。
- 增量前提：两轮共用同一候选根与同一 `evidence/harness/` 账本；第二轮不重放第一轮结果，费用以 `evidence/harness/retry2-stats.json` 为准（`ledger.json` 是第一轮快照）。
- 若基线变更或候选根路径变化，本复现步骤失效，须整体重跑。证据缺口：无现行完整版标准（IEC 60664-1:2020+AMD1:2025、60664-4:2005、IPC-2221C 仅目录）；2007 镜像仅历史参考。
