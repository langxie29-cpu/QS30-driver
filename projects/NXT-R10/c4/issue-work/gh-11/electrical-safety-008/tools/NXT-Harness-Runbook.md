# NXT 本地 Flash 执行入口与故障恢复

2026-12-21 在 RC008 复验。当前工作区为运行记录根目录。后续任务从本手册定位，先核对工作区和任务自身的限额。

## 定位与选择

- RC007-R2 成功执行根目录为 `~/Documents/Codex/2026-12-20-nxt-rc008-final-engineering-qualification-1/RC007-recovery`。该目录的 `r2batch.py` 调度 `flash.py`，第 037 次返回模型是 `deepseek-flash`。它的 STOP 和旧额度属于原任务，保留不动。
- 使用 `systemctl --user show deepseek-harness.service xl-harness-002.service -p ActiveState -p FragmentPath -p ExecStart` 确认安装及实际启动项。无需重启。网页服务由 `~/.local/opt/deepseek-harness/runtime/node_modules/.bin/node` 启动 `~/.local/opt/deepseek-harness/node_modules/@deepseek-ai/dsh/lib/bin.js web --host 127.0.0.1 --port 3080 --no-open`。即使 PATH 没有 dsh，仍可使用原执行适配器。
- XL-HARNESS-002 有效版本为 `~/Documents/Codex/2026-12-13/laboratory-xl-harness-002-heterogeneous-autonomous/work/optimization-001/release-a95d7e9`。查 `models.json` 的 deepseek-flash 费率。调用前在当前环境复核模型与费率。无需提交后台队列或注册唤醒。
- 实际调用链为本地 `flash.py` → `local.credential('deepseek')` → `~/Documents/Codex/2026-12-06-linux-agent/xl/bin/xl_orc_provider.py` 的 configured_credential → Harness 原凭据。请求仅由宿主适配器发送至 api.deepseek.com 的 /chat/completions。不要打印、复制或把凭据挂载进沙盒。不要在宿主调用前 source eda.sh，它会改变 HOME。

## 启动和隔离

RC008 的运行根目录为 `~/Documents/Codex/2026-12-21-nxt-rc008-1-langxie29-cpu-qs30`。复用该目录中的启动器、沙盒配置和协议。新任务使用独立目录、全新账本与任务书，续跑同一任务必须保留原账本、日志和工作区。保持实际限制或按新授权收紧。

1. 从 RC007-R2 复用 flash.py、local.py、eda.sh、isolate.sh、regression.sh、source/repair 的 protocol.txt 与 gate.py。RC008 版本增加隔离环境内本地 Git 支持。将可信的手头 CAD 快照放到 handoff/baseline，依赖及历史证据放在 handoff/{deps,refs,ed,rc6}。准备 handoff/{tools,home} 和 logs、ledger。源仓库若是 worktree，按 .git 的 gitdir 解析公共 Git 目录。为 handoff/seed.git 复制 HEAD、refs、objects、存在的 packed-refs 和 **shallow**，使用干净的 bare 配置。不要带入原远端、钩子或认证。遗漏 shallow 会触发 Failed to traverse parents。只读挂载 seed.git。执行器在 /work/repo 建独立本地分支。
2. 核对 `r2limits.py` 和 flash.py。RC008 只允许 deepseek-flash，总共 25 次、2,000,000 微元。文件锁内先按请求字节数加 4096 和输出上限预留，失败保留预扣，成功按输入每 token 2 微元、输出 8 微元计，缓存不减免。账本记录 request 摘要、usage、served、finish。拒绝超预算或模型不符。测试也计费。
3. 用下面的命令验证原认证和只读、断网边界，确认限额测试通过后才写入新任务的 P0.PASS。所有调用均从任务根目录运行。

```bash
set -eu
umask 077
python3 -B -c 'import local,r2limits as r; assert local.credential("deepseek") and r.allow(24,1999999,1) and not r.allow(25,0,1) and not r.allow(1,1999999,2)'
bash isolate.sh bash -ec 'test ! -w baseline; test ! -e /work/ledger; test ! -w seed.git; test ! -w rc6; test ! -w regression.sh; test ! -e /home/jiadama/.config/xl; test $(ls /proc/sys/net/ipv4/conf |wc -l) -le 3; command -v kicad-cli git ngspice; python3 -c "import pcbnew,shapely,numpy"'
echo PASS >ledger/P0.PASS
```

4. 仅新任务执行一次下面的最小调用。RC008 已执行，无需重复。核实服务返回模型、正常结束、门禁与沙盒的实际输出。

```bash
echo 'Minimal test. Return the required envelope with only print("RC008_OK") inside.' >001-T0.task
python3 -B flash.py 001-T0 64
python3 -B -c 'import json; d=json.load(open("ledger/001-T0.json")); assert d["served"]=="deepseek-flash" and d["finish"]=="stop"'
python3 -I source/repair/gate.py 001-T0.out stop stdout >handoff/tools/t0.py
bash isolate.sh python3 tools/t0.py
```

本次 HTTP 200，输入 182、输出 17，服务端 deepseek-flash，沙盒输出 RC008_OK，保守计 500 微元。

5. 新任务先按实际基线、分支和验收条件改写 ORDER 及 002-start.task。RC008 首个执行步骤是 `python3 -B flash.py 002-start 2400`。按上一步核实 served 和 finish，使用 gate.py 处理输出。RC008 第 002 步的动态 Git 调用被门禁拒绝，保留原输出并把调用限定为字面量 Git 可执行文件，复验后的输入在 logs/002-admitted.out。将通过检查的 Python 放到 handoff/tools/step02.py，执行 `timeout 240 bash isolate.sh python3 tools/step02.py >logs/002.log 2>&1`。沙盒内外路径对应 /work 和 handoff。不要在宿主执行返回代码。
6. RC008 的实际接力命令为 `python3 -B dispatch.py >>logs/dispatch.log 2>&1`。现行版本每次仅派发一步，适用于本轮第 19 至 25 次。给每步准备相应的 NN.goal 和 NN.context、阶段说明 phase、上一步 logs/NNN.log。新任务应按自身阶段重设步骤范围、目标和已知的证据路径，并保留拒绝即停。不要调用已退役的 dispatch-initial.py。初始批处理遇到动态进程参数被拒仍反复要求模型生成脚本，造成 13 次拒绝。只接受经过 gate.py 的静态命令，先修复执行入口或数据路径再继续。不要为同样的失败重复调用模型。
7. 每步先核验账本的 served 与 finish，受阻时保留原始输出。对确定为封装、路径或进程参数故障的输出，可在 logs/NNN-admitted.out 保存受限的修正副本，并重新走同一 gate.py、timeout、isolate.sh，避免重复 API 请求。遇到删除请求先隔离副本。为板级任务明确指定 cad/PWR 等目标目录，禁依赖全树通配结果排序。使用完整工作目录隔离。不要在宿主执行任何返回的工程脚本。
8. 禁止重置已有任务的 ledger。STOP 或上限即停。失败、被拒、最小测试都计入调用次数。网络中断时核对最后一条账本与同号日志，保留未返回 usage 的预扣，不能重用编号。运行器使用 batch.lock，无定时器或唤醒。所有制造、采购、投板、EVT、高压上电资格继续 HOLD。
