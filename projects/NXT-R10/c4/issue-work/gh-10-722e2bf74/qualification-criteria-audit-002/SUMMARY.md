# QCA002 第二轮交付：资格判定条件审计（Handoff 摘要）

**状态：PARTIAL —— 全部为待 Astra 手动复核的草案，未获放行。**

## 门禁
| 门 | 状态 |
|---|---|
| BLOCKER_A | OPEN |
| RC1_MANUFACTURING | HOLD |
| EVT_RELEASE | HOLD |
| FABRICATION_ORDER | NOT_AUTHORIZED |
| HIGH_VOLTAGE_ENERGIZE | NOT_AUTHORIZED |

Astra 已暂停。未放行、未推送、未外发、未投板、未采购、未上电、未改 CAD、未调用 codex。

## 已交付
第二轮 assembly/spacing/basis/reports 四路均 PASS，14 个核心交付已入候选根（assembly.py、spacing.py、ASSEMBLY-PROCESS-MATRIX.csv、CLEARANCE-MATRIX-V2.csv、VOLTAGE-STRESS-MATRIX.csv、scan.csv、LEGACY-CRITERIA-AUDIT.md、INSULATION-DESIGN-BASIS.md、STANDARD-REFERENCE-REGISTER.csv、PROPOSED-CLEARANCE-RULES.csv、Q2-ROOT-CAUSE-AND-OPTIONS.md、RELEASE-GATE-AUDIT.md、QUALIFICATION-CRITERIA-AUDIT-FINAL.md、ENGINEERING-DECISION-REGISTER.md）。本轮补齐 4 个 handoff 文件，共 18 项草案到位。

## 硬事实（4 板）
ERC/常规 DRC/parity/排除项均 0；未连接 0/0/252/279；DRV 与 PWR 退出 5。归档证据以候选根为基准，旧矩阵与历史版仅作证据。当前 77 对无证据证明已扣手焊公差。

## 未完成项（阻塞验收）
1. BLOCKER_A：无现行完整版绝缘/间距标准（IEC 60664-1:2020+AMD1:2025、60664-4:2005、IPC-2221C 目录未签表值），C2 旧 TO92 0.40 外推 MJD340 失效，Q2 真实装配风险需独立评定。
2. J1 24 V 外供可触及边界未定（共地、联锁、UART、M3、管座飞线、机壳）。
3. TI U12.10 R19=220k 85–115 kHz、U12.3→R24 33Ω→GATE、D5 BIAS_12V→GATE_BIAS 仅为名义模型，不可假定实际驱动；R26=0.091Ω 的 CS 门槛 93–107 mV 仅是理想代理。
4. ST DS12751 TO220 联合极值（b 0.88 / c 0.70 / e 2.40–2.70）需算最大对角线；STP7NM60N 分销标 Obsolete（非 PCN），无锁定厂源。
5. 4 种 R 与 C33 精确贴装未证；13 颗 R 试验盘 1.8→2.2 最小外距 2.06 未合并；当前 CAD 不写新规则。
6. 复核 verdict 由 Astra 决定，本摘要不构成可生产/可采购/可上电/可布线结论。
