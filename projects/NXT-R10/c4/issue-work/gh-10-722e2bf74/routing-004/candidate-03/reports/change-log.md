# CHANGE LOG · CAMPAIGN-011 / C011-ROUTING-004

日期：2026-12-19（Asia/Shanghai）
基线：`6aa285f6b398858c3dc49c91c3a772c99c8054e1`
分支/worktree：`xl/nxt-c011-routing-004` · `/home/jiadama/Documents/Codex/2026-12-18/nxt-routing-004/candidate`
结果：**PARTIAL**；CTRL 0 未连接；PANEL 3 未连接；DRV/PWR 不变；制造资格 HOLD。

## 0. 接管与并发确认

- 只使用已有 SSH alias `sigma-linux-ts`（`192.168.1.50` 的 LAN 路径在此网络重置连接；Tailscale 路径 100.87.101.63 正常）。未修改 SSH 服务、用户、权限或全局环境。
- 主机：`jiadama`，Debian 13.7；KiCad CLI / `pcbnew` 9.0.2；Freerouting CLI 2.6.0（现有受信文件，SHA256 `b2f9227b…`）。
- 接管时 harness 为 `paused=1`，无 `RUNNING` 任务，无 `IN_FLIGHT` 调用。所有工作在隔离 Git worktree 中进行，不与其他 Worker 共享 `.kicad_pcb` 写入。
- 初始验证：四板 ERC=0、通用 DRC 违规=0、parity=0；未连接 **CTRL 11 / PANEL 22 / DRV 252 / PWR 279 = 564**。手交页 590 是 r003 前的 candidate-02 数字。

## 1. C0 工程恢复

- 在 `2026-12-16-issue-10-07-c011-routing-002/candidate` 上确认 HEAD=`6aa285f`、detached、无未提交改动。
- 重新运行 r003 的 KiCad 报告：11 / 22 / 252 / 279 = 564。
- 从 r003 的 `NON-RELEASE/cad` 建立 `routing-004/candidate-03/cad` 作为本轮初始 CAD；r003 原始 package 保留在 `reports/r003-baseline/`。

## 2. C1 封装与间距审计

- 只复核现有证据，不重选型，不改封装/BOM/规则。
- 生成 `qualification/all-77-pairs.csv` 与 `AUDIT.md`：77/77 HOLD；DRV 60 对（30 只 MMBTA42，每只 pin1↔3、pin2↔3，量测 1.11018 mm，缺口 0.88982 mm）；PWR 17 对（Q2 两对 0.635 mm；C32 1.900 mm；C33 + 13 只电阻 1.800 mm）。
- 几何独立复算 77/77，最大重绘差 1.66e-7 mm；1,285/1,285 个检查通过。无原始原厂数据/无材料工艺证据的条目不虚构结论，保持 HOLD。
- 结论：不存在无证据的“清零”路径；77 对为同参考、同封装内部焊盘，移动元器件不能改变相对间距。未添加 DRC 排除或缩盘。

## 3. C2 DRV/PWR 资格修复

- 未进行任何 DRV/PWR 的封装、布局、规则或走线变更。`NXT-DRV.kicad_pcb`、`NXT-PWR.kicad_pcb` 与 r003 基线字节一致。
- BLOCKER-A 保持 HOLD；C4 未启动。

## 4. C3 CTRL/PANEL 布线

### 4.1 局部尝试及拒绝

- 先用自研 0.1 mm 网格 A* 在保留基线铜的情况下尝试剩余 28 个非 GND 开路。多数单焊盘被既有走线/过孔包围（例如 R2.1、U9.7、U10.5、U10.9、U12.6），可达自由区只有几十到几千个格点；A* 无法在不拆线的情况下找到 0.40 mm 中心距（0.20 线宽 + 0.20 间距）的通道。
- 尝试过单网/多网拆线、GND 感知加权、只移动局部过孔等方案。若干方案可使目标网连通，但会阻塞被拆网络的回补，或引入 GND 岛/间距违规，均未作为交付结果。
- 结论：在 current placement 下，增量修补进入局部极小值；决定在 **保留设计输入和布局** 的前提下，对 CTRL/PANEL 进行干净重布。

### 4.2 干净 seed 与 Freerouting 2.6.0

- seed 构建：保留所有封装、焊盘、板框、安装孔、规则、原理图、BOM 与 GND 铜；移除全部非 GND 走线/过孔。CTRL 移除 824 个对象（45 个 GND 对象保留）；PANEL 移除 1660 个对象（122 个 GND 对象保留）。
- 生成 Specctra DSN。仅将 DSN 的 routing clearance 从 0.20 提到 **0.25 mm** 作为布线安全余量；`kicad_pro` 中的项目规则没有改动。最终 KiCad DRC 仍以原 0.20 mm 规则验收。
- Freerouting 2.6.0 参数：
  `--router.autorouter.max_passes=15 --router.max_threads=1 --router.optimizer.enabled=false --router.fanout.enabled=false --usage_and_diagnostic_data.disable_analytics=true`
- 原始 DSN/SES/route.log 在 `evidence/final/{CTRL,PANEL}/`；CTRL 用时 36.09 s，PANEL 134.50 s。初始“unfixable”提示保留在日志中，不视为通过。

### 4.3 SES 回读与独立验收

- 在锁定 seed GND 铜的副本上 `ImportSpecctraSES`，重填 GND，保存后由 KiCad 9.0.2 独立运行 ERC/DRC（`--all-track-errors --schematic-parity`）。仅 SES 回读+KiCad DRC 的结果才作为候选，不使用 Freerouting 内部计数作为通过。
- CTRL 首轮：仅 1 个 GND unconnected；0 DRC 违规、0 parity、ERC=0。随后执行 GND 修复计划。
- PANEL 首轮：5 个 unconnected（`/GND` + `/KEY_CLK`、`/L1_DOT2`、`/L1_MODE0`、`/L3_KILO`），2 个 `holes_co_located` 警告（重复 GND 过孔）。

### 4.4 CTRL 后续修补（全部经 DRC 验证）

1. `CTRL-fullroute-gndroutes.json`：在唯一残余 GND 岛与主地之间加 7 条 0.20 mm GND 走线 + 3 个 0.60/0.30 GND 过孔。
2. `CTRL-final-cleanup.json`：删除 4 条与 seed 完全重合的 GND 走线；将 Freerouting 生成的 2 条 0.12 mm `/ESP_EN` 颈缩线加宽为 0.20 mm。
3. 结果：0 unconnected，DRC exit 0，ERC 0，parity 0。

### 4.5 PANEL 后续修补（全部经 DRC 验证）

1. 删除 2 个同坐标重复 GND 过孔（`PANEL-stage2.json` 的 removed_uuids）。
2. 加 2 个 0.60/0.30 GND 过孔，分别闭合金层地岛 `(71.9,48.2)`、`(28.7,22.5)`（见 PANEL-dedupe-gndroutes / stage1-gndroutes；合并于 `PANEL-stage2.json`）。
3. 用确定性 A* 补 `/KEY_CLK`：73 条 0.20 mm 走线、9 个 0.60/0.30 过孔。
4. `PANEL-stage2-widen.json`：将 Freerouting 留下的 12 条 0.12/0.15 mm 颈缩段全部加宽为 0.20 mm；加宽后 DRC 仍为 0 违规、3 unconnected。
5. 结果：22 → 3；DRC exit 5（仅剩 `/L1_DOT2`、`/L1_MODE0`、`/L3_KILO`），通用违规 0，ERC 0，parity 0。

### 4.6 未采纳的 PANEL 剩余三网试验

- `/L1_DOT2`：拆 `/L1_DOT3` 后可布通目标网，但 `/L1_DOT3`（U10.6 ↔ J2.18）的回补失败；对 0.15 mm 颈缩联合重布也未成功。
- `/L1_MODE0`：单独拆 `/L1_MODE1`、`/L1_UPDATE` 等可使目标网布通，但被拆的相邻网络回补失败或被进一步阻塞。
- `/L3_KILO`：将 `/L3_MILLI` 的过孔移近 U12.5 后 `/L3_KILO` 可布通，但新过孔与 `/L3_NANO` 的 B.Cu 走线间距仅 0.0168 mm（另有孔间距 0.1668 mm 违规），且 `/L3_KILO` 仍有悬空端；该候选未采纳。反向先布 `/L3_KILO` 后 `/L3_MILLI` 回补失败。
- 这些失败试验均未写入最终 PCB；相关计划 JSON 仅保留在分析工作区，不在最终 CAD 中。

## 5. C5 四板集成验证（最终文件）

| 板 | ERC | DRC 违规 | parity | unconnected | DRC exit | 轨迹/过孔 | 线宽/孔 |
|---|---:|---:|---:|---:|---:|---:|---|
| CTRL | 0 | 0 | 0 | 0 | 0 | 844 / 170 | 0.20 mm；0.60/0.30 mm |
| PANEL | 0 | 0 | 0 | 3 | 5 | 1771 / 355 | 0.20 mm；0.60/0.30 mm |
| DRV | 0 | 0 | 0 | 252 | 5 | 192 / 17 | 0.20 mm；0.60/0.30 mm |
| PWR | 0 | 0 | 0 | 279 | 5 | 103 / 7 | 0.20 mm；0.60/0.30 mm |

- 结构对照：仅 `NXT-CTRL.kicad_pcb` 与 `NXT-PANEL.kicad_pcb` 变更；四板的 `.kicad_pro`、`.kicad_sch`、BOM、封装库文件均与 r003 相同；DRV/PWR PCB 字节相同。
- 最终所有走线均为 0.20 mm，过孔均为 0.60 mm/0.30 mm；无完全重复走线/过孔。
- DRC exclusions 四板均为空；未关闭规则、未添加豁免。

## 6. 未执行/保留 HOLD

- DRV/PWR 自动布线、封装修改、整体电气架构修改、用户批准外的布局/机械改动。
- 高压绝缘/爬电/热/保护/Buck/制造/EVT/采购/上电；任何真实高压硬件上电。
- 未向 GitHub 推送；未创建新付费模型调用；未改动历史计费账本。
