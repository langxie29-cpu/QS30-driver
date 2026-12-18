# NXT-R10 · C011-ROUTING-004 · 候选 03 · NON-RELEASE

2026-12-19 · [工单 #10](https://github.com/langxie29-cpu/QS30-driver/issues/10) · 数字工程候选，**不可投板、不可采购、不可上电**。

**状态：PARTIAL · `RC1_MANUFACTURING = HOLD` · `EVT_RELEASE = HOLD` · `FABRICATION_ORDER = NOT_AUTHORIZED`**

本轮从已核验的 r003 基线（`6aa285f`，真实未连接 564，而不是交接页旧数字 590）继续。CTRL 的 11 项开路全部闭合；PANEL 从 22 项降到 3 项；CTRL/PANEL 的 GND 开路均降至 0。四板 ERC、通用 DRC 违规、原理图一致性差异均为 0。DRV/PWR 受 BLOCKER-A 约束保持字节不变，资格与布线仍 HOLD。

| PCB | 上轮未连接 | 本轮未连接 | Δ | ERC | 通用 DRC 违规 | 原理图一致性 | DRC exit | 资格 |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| [CTRL](cad/CTRL) | 11 | **0** | **−11** | 0 | 0 | 0 | 0 | 布线闭合；资格 HOLD |
| [PANEL](cad/PANEL) | 22 | **3** | **−19** | 0 | 0 | 0 | 5 | 3 项信号开路 |
| [DRV](cad/DRV) | 252 | 252 | 0 | 0 | 0 | 0 | 5 | 封装/间距 HOLD |
| [PWR](cad/PWR) | 279 | 279 | 0 | 0 | 0 | 0 | 5 | 封装/间距 HOLD |
| **TOTAL** | **564** | **534** | **−30** | **0** | **0** | **0** | — | **PARTIAL** |

PANEL 剩余 3 项：`/L1_DOT2`（J2.17 ↔ U10.5）、`/L1_MODE0`（J2.21 ↔ U10.9）、`/L3_KILO`（J4.4 ↔ U12.6）。它们是当前布局/走线走廊下的相邻 pin 逃线冲突，未用降低规则或豁免来消除。

## 关键交付

- [执行报告](reports/NXT-ROUTING-004-REPORT.md) — 必需 NXT EXECUTION REPORT 格式、指标、风险与下一步。
- [四板原始验证](evidence/final/verification.json) — 每板 ERC/DRC/parity、SHA-256、线宽、过孔、板框、封装/焊盘统计。
- [结构差异审计](evidence/final/structural-audit.json) — 只有 `NXT-CTRL.kicad_pcb` 与 `NXT-PANEL.kicad_pcb` 变化；规则、原理图、BOM、库与 DRV/PWR PCB 未变。
- [逐对封装资格审计](qualification/AUDIT.md) 与 [77 行 CSV](qualification/all-77-pairs.csv) — 77/77 HOLD，0 PASS，0 豁免。
- [变更记录](reports/change-log.md) · [剩余风险](reports/remaining-risks.md) · [复现步骤](reports/reproduction.md) · [验证说明](reports/verification.md)。
- 原始 KiCad 报告：`evidence/final/{CTRL,PANEL,DRV,PWR}/ERC.json`、`DRC.json`。
- Freerouting 原始 DSN/SES/route.log 与修补计划：`evidence/final/{CTRL,PANEL}/`、`evidence/final/*.json`。
- 本轮基线与旧报告：`evidence/baseline-c0/`、`reports/r003-baseline/`（含 r003 全量 zip）。

## 本轮改动摘要

1. **CTRL/PANEL 信号路由**：保留封装、焊盘、板框、规则、原理图与 GND 铜，移除旧信号铜后以 Freerouting 2.6.0（0.25 mm DSN 余量）重布；SES 回读、KiCad refill 与 `--all-track-errors --schematic-parity` DRC 验收。CTRL 36.09 s，PANEL 134.50 s。
2. **CTRL 收尾**：1 个 GND 岛（7 条 GND 走线 + 3 个 GND 过孔）；删除 4 条重复 GND 走线；2 条 0.12 mm ESP_EN 段加宽到 0.20 mm。最终 0 未连接、DRC exit 0。
3. **PANEL 收尾**：2 个重复 GND 过孔去重；2 个 GND 岛过孔；确定性补 `/KEY_CLK`（73 段、9 过孔）；12 条 0.12/0.15 mm neck-down 加宽到 0.20 mm。最终 3 未连接、0 违规。
4. **DRV/PWR**：未改；252 / 279 未连接维持；77 对 2 mm 资格问题保持 HOLD。
5. **验证**：四板最终文件重新跑 ERC / DRC / parity；最终所有 2910 条走线均为 0.20 mm，549 个过孔均为 0.60/0.30 mm；无重复走线/过孔、无 DRC 排除。结构审计确认板框、安装孔、封装、焊盘、原理图、BOM 和规则未变。

## 明确的非结论

- `DRC violations = 0` 不等于封装资格通过；77 对 2 mm 筛查仍 HOLD。
- CTRL 0 未连接、PANEL 3 未连接，不等于制造资格或 EVT 放行。
- New routes are not yet qualified for power integrity, return-path impedance, thermal, EMC/ESD or HV isolation. Full rerouting of the signal copper is the main change requiring engineering review.
- 未生成任何制造包，未采购、送板、焊接、上电或推送 GitHub。

## 复验

保留 `cad` 目录中的 `R10_Review.pretty` 与其余相对目录；在 KiCad 9.0.2 环境执行：

```bash
for B in CTRL PANEL DRV PWR; do
  f="cad/$B/NXT-$B"
  kicad-cli sch erc --format json --exit-code-violations -o "$B.erc.json" "$f.kicad_sch"
  kicad-cli pcb drc --format json --all-track-errors --schematic-parity \
      --exit-code-violations -o "$B.drc.json" "$f.kicad_pcb"
done
```

预期：ERC 全 0；`violations` 与 `schematic_parity` 全空；unconnected = 0 / 3 / 252 / 279；DRC exit = 0 / 5 / 5 / 5。详见 [reproduction.md](reports/reproduction.md)。
