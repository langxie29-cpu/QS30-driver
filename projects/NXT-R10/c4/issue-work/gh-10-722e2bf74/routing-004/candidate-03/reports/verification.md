# VERIFICATION · C011-ROUTING-004

日期：2026-12-19（Asia/Shanghai）
数据来源：最终工作树 `routing-004/candidate-03/cad` 上的 KiCad 9.0.2 实跑（不是 Freerouting 内部计数）。

## 1. 原始报告位置

| 板 | ERC 原始 JSON | DRC 原始 JSON（含 unconnected、violations、schematic_parity） | 校验摘要 |
|---|---|---|---|
| CTRL | [ERC.json](../evidence/final/CTRL/ERC.json) | [DRC.json](../evidence/final/CTRL/DRC.json) | [verification.json](../evidence/final/CTRL/verification.json) |
| PANEL | [ERC.json](../evidence/final/PANEL/ERC.json) | [DRC.json](../evidence/final/PANEL/DRC.json) | [verification.json](../evidence/final/PANEL/verification.json) |
| DRV | [ERC.json](../evidence/final/DRV/ERC.json) | [DRC.json](../evidence/final/DRV/DRC.json) | [verification.json](../evidence/final/DRV/verification.json) |
| PWR | [ERC.json](../evidence/final/PWR/ERC.json) | [DRC.json](../evidence/final/PWR/DRC.json) | [verification.json](../evidence/final/PWR/verification.json) |

汇总 JSON：[evidence/final/verification.json](../evidence/final/verification.json)
结构一致性：[evidence/final/structural-audit.json](../evidence/final/structural-audit.json)

## 2. 最终实测指标

| 板 | 上轮 / 本轮 unconnected | ERC | DRC violations | parity | DRC exit | 走线 / 过孔 | 走线总长 mm | 最小线宽 | 最小过孔 / 钻孔 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CTRL | 11 → 0 | 0 | 0 | 0 | 0 | 844 / 170 | 2442.645 | 0.20 | 0.60 / 0.30 |
| PANEL | 22 → 3 | 0 | 0 | 0 | 5 | 1771 / 355 | 4734.451 | 0.20 | 0.60 / 0.30 |
| DRV | 252 → 252 | 0 | 0 | 0 | 5 | 192 / 17 | 771.373 | 0.20 | 0.60 / 0.30 |
| PWR | 279 → 279 | 0 | 0 | 0 | 5 | 103 / 7 | 282.657 | 0.20 | 0.60 / 0.30 |

DRC exit 5 的唯一原因是 unconnected_items；四板的 `violations` 数组与 `schematic_parity` 数组都是空。`drc_exclusions` 四板均为 `[]`。
`--all-track-errors` 和 `--schematic-parity` 已开启。KiCad 通用 DRC 使用项目原有 0.20 mm 间距规则；它不是 77 对的 2 mm 专项资格检查，也不是 HV 绝缘认证。

## 3. 剩余 unconnected 逐项

### PANEL（3 项）

- `/L1_DOT2`：J2.17 ↔ U10.5，均 F.Cu；见 `evidence/final/PANEL/DRC.json` 的 unconnected_items。
- `/L1_MODE0`：J2.21 ↔ U10.9，均 F.Cu。
- `/L3_KILO`：J4.4 ↔ U12.6，均 F.Cu。
- GND unconnected = 0。

### CTRL

- unconnected_items = 0；GND unconnected = 0。

### DRV / PWR

- DRV 252、PWR 279，完全为 r003 baseline 继承（PCB 字节相同）；因 BLOCKER-A / C2 HOLD，未在本轮处理。

## 4. 结构/机械一致性

- 板框：CTRL 80×60、PANEL 100×70、DRV 100×80、PWR 130×100 mm（含 0.025 mm 描边外扩的 bbox 为各自 +0.05）；与 r003 相同。
- 每板 4 个 NPTH 安装孔；封装数 60 / 79 / 135 / 145，焊盘数 229 / 432 / 414 / 402（依 CTRL/PANEL/DRV/PWR；见 verification.json）。四板封装位置、焊盘、几何描述与 r003 完全相同。
- 仅以下两个文件与 r003 不同：`cad/CTRL/NXT-CTRL.kicad_pcb`、`cad/PANEL/NXT-PANEL.kicad_pcb`。`.kicad_pro`、`.kicad_sch`、BOM、库文件/表格均未变；DRV/PWR 的 PCB 字节相同。
- 未改变：原理图、BOM、网络表、规则、板框、安装孔、封装位置、焊盘尺寸；没有添加豁免。无 DRC exclusions。

## 5. 走线完整性附加检查

- 没有 `<0.20 mm` 的走线；无 exact-duplicate 走线或过孔。
- CTRL：844/844 条走线宽 0.20 mm；170/170 个过孔 0.60/0.30 mm。
- PANEL：1771/1771 条走线宽 0.20 mm；355/355 个过孔 0.60/0.30 mm。
- GND 岛闭合并入 KiCad 连通性（unconnected GND = 0），且经 zone refill 后再跑 DRC。此连通性不等于回流阻抗、温升或载流合格。

## 6. 复核命令

在已有 KiCad 9.0.2 环境（例如现有 `eda_rw` 或等效环境）执行：

```bash
for B in CTRL PANEL DRV PWR; do
  f="cad/$B/NXT-$B"
  kicad-cli sch erc --format json --exit-code-violations -o "$B.erc.json" "$f.kicad_sch"
  kicad-cli pcb drc --format json --all-track-errors --schematic-parity \
      --exit-code-violations -o "$B.drc.json" "$f.kicad_pcb"
done
```

预期：ERC 四板退出 0；DRC 退出 CTRL 0、其余 5（未连接）；`violations` 四板空；`schematic_parity` 四板空。
完整校验脚本见 [tools/verify_final.py](../tools/verify_final.py) 与 [reproduction.md](reproduction.md)。
