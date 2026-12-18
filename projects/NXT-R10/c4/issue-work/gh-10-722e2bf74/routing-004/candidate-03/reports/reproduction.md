# REPRODUCTION · C011-ROUTING-004

日期：2026-12-19
交付是 **NON-RELEASE 数字工程**；不得据此投板、采购或高压上电。

## 1. 环境

- Linux 主机 `jiadama`（Debian 13.7），工作通过用户已配置的 SSH alias `sigma-linux-ts`（Tailscale 路径；LAN 地址连接被重置，未改任何 SSH 配置）。
- KiCad 9.0.2 CLI 与 `pcbnew` 来自现有 `2026-12-06-linux-agent/xl/state/bootstrap-003-tools/root/usr` 运行时；Freerouting CLI 2.6.0 来自现有 harness runtime（SHA256 `b2f9227b9fca5f63b0f48b678fc269b86fb8fd36ccc35e538e16ba069f6d3e65`）。没有安装/升级全局工具或改变主机安全配置。
- 本交付根目录：`.../routing-004/candidate-03/`。以下路径均相对该目录。
- 本轮没有使用任何付费模型 API。`xl-harness-002.service` 保持 paused，历史任务与账本未改动。

## 2. 仅验证最终 CAD（不需要重跑 Freerouting）

需要 KiCad 9.0.2 和可用的全局 fp-lib-table（由原有 `eda_rw`/环境提供）。从 `candidate-03` 根目录：

```bash
for B in CTRL PANEL DRV PWR; do
  f="cad/$B/NXT-$B"
  kicad-cli sch erc --format json --exit-code-violations -o "$B.erc.json" "$f.kicad_sch"
  kicad-cli pcb drc --format json --all-track-errors --schematic-parity \
      --exit-code-violations -o "$B.drc.json" "$f.kicad_pcb"
done
```

预期：ERC 四板 0；DRC 退出 CTRL 0 / 其他 5；`violations` 与 `schematic_parity` 四板均空；unconnected 0 / 3 / 252 / 279。
`tools/verify_final.py` 可一次运行全部并生成 `evidence/final/verification.json`：

```bash
python3 -B tools/verify_final.py "$PWD/cad" "$PWD/evidence/final"
```

（需要 `pcbnew` 在该 Python 的搜索路径；本轮执行时用 `eda_rw python3` 进入现有 KiCad 运行时。）

## 3. 重放路由变更（非必需；用于复核本轮改动）

输入基线：r003 原始 CAD（`reports/r003-baseline/C011-003-NON-RELEASE.zip`；本工作树的 `routing-004` 由 `6aa285f` 后复制 r003 输出得到）。所有文件均保存在 `candidate-03` 或本轮工作区；精确的最终板由最终 SHA-256 固定，重放即使产生等价但不同 UUID 的走线，也必须通过同样的 KiCad 验收。

### 3.1 CTRL

```text
1) 从 r003 baseline/cad/CTRL 准备干净 seed（移除全部非 GND 走线/过孔）并导出 DSN：
   fullroute_prepare.py CTRL <workdir> <baseline>/cad/CTRL/NXT-CTRL.kicad_pcb
   → seed.kicad_pcb, input.dsn
2) Freerouting 2.6.0：
   c011-freerouting-cli -de input.dsn -do output.ses \
     --router.autorouter.max_passes=15 --router.max_threads=1 \
     --router.optimizer.enabled=false --router.fanout.enabled=false \
     --usage_and_diagnostic_data.disable_analytics=true
   route.log 记录 94 初始未布线 → 1 unrouted；36.09 s。
3) 在锁定 seed GND 的副本导入 SES、refill、保存：
   fullroute_import.py seed.kicad_pcb output.ses <cad>/CTRL/NXT-CTRL.kicad_pcb
4) 应用 GND 修复：
   apply_plan.py CTRL <ctrl_pcb> <ctrl_pcb> evidence/final/CTRL-fullroute-gndroutes.json
5) 清理重复 GND 走线并将 2 条 0.12 mm ESP_EN 段加宽到 0.20 mm：
   apply_plan.py CTRL <ctrl_pcb> <ctrl_pcb> evidence/final/CTRL-final-cleanup.json
6) 用 verify_final.py / kicad-cli 复验；预期 0 unconnected、DRC exit 0。
```

最终 CTRL 的 SHA-256：`bccd235cd36b3100240823fbb36987d8b3c729de1aee7871b1c1f523c1790e54`。原始 `input.dsn`、`output.ses`、`route.log` 在 `evidence/final/CTRL/`；seed 在 `evidence/final/CTRL/freerouting-seed.kicad_pcb`。

### 3.2 PANEL

```text
1) fullroute_prepare.py PANEL <workdir> <baseline>/cad/PANEL/NXT-PANEL.kicad_pcb
2) Freerouting 同参数：222 初始 → 6 unrouted；134.50 s
   evidence/final/PANEL/freerouting-route.log
3) fullroute_import.py seed output.ses <cad>/PANEL/NXT-PANEL.kicad_pcb
   → 首轮：5 unconnected（GND + KEY_CLK + L1_DOT2 + L1_MODE0 + L3_KILO），
      2 个同坐标 GND 过孔警告
4) 去重、补 KEY_CLK、加 2 个 GND 过孔：
   apply_plan.py PANEL <panel_pcb> <panel_pcb> evidence/final/PANEL-stage2.json
5) 12 条 neck-down 加宽到 0.20 mm：
   apply_plan.py PANEL <panel_pcb> <panel_pcb> evidence/final/PANEL-stage2-widen.json
6) 复验；预期 unconnected 3、violations 0、parity 0。
```

最终 PANEL SHA-256：`7ee55c417f15a0d632e5ac45726c6b8aed63f3100d06d7e803d954778b226180`。原始 DSN/SES/route.log 在 `evidence/final/PANEL/`；seed 在 `evidence/final/PANEL/freerouting-seed.kicad_pcb`。

说明：`evidence/final/PANEL-stage2.json` 的 `removed_uuids` 是首轮导入后同坐标重复 GND 过孔的 UUID；如重放时 KiCad 产生不同 UUID，应依据 DRC 中 `holes_co_located` 的两条警告按坐标去重，并重新导出最终 SHA 清单。`evidence/final/CTRL-final-cleanup.json` 的 `removed_uuids`/`set_widths` 同理以实际 UUID 为准。

## 4. 资格与结构证据

- `qualification/all-77-pairs.csv`、`qualification/AUDIT.md`：77 对逐行证据与 HOLD 决策；`build_audit.py` 可确定性重建并校验。
- `evidence/final/structural-audit.json`：最终 CAD 对 r003 baseline 的文件/结构对照；只有两个 PCB 文件变化，DRV/PWR PCB 字节相同。
- `evidence/final/verification.json`：最终四板实测计数、SHA-256、线宽/过孔/板框统计。
- `reports/COMMIT.txt`：本轮工程 commit 与报告 commit（若存在）。

## 5. 工具

- `tools/fullroute_prepare.py` — 移除信号铜、保留 GND/设计对象，导出 DSN 并设置 0.25 mm 路由余量。
- `tools/fullroute_import.py` — 锁定 seed GND、导入 Freerouting SES、refill、保存。
- `tools/apply_plan.py` — 按 UUID/网络删除、加走线/过孔、改线宽；每次后 refill。
- `tools/verify_final.py` — 四板 KiCad ERC/DRC/parity 与结构统计。
- `tools/dump_board.py`、`tools/components.py`、`tools/gnd_components.py`、`tools/gnd_route.py`、`tools/router.py` — 本轮网格分析/局部 GND 补线/拆线试验用分析脚本；`router.py` 等本地分析脚本含本机工作区路径，重放前需改路径。
