# REMAINING RISKS / OPEN ITEMS

日期：2026-12-19
状态：**PARTIAL** · `RC1_MANUFACTURING = HOLD` · `EVT_RELEASE = HOLD` · `FABRICATION_ORDER = NOT_AUTHORIZED`

## 1. PANEL 剩余 3 个开路（唯一未闭合的信号连接）

| 网络 | 端 1 | 端 2 | 现场 | 已知阻塞 |
|---|---|---|---|---|
| `/L1_DOT2` | J2.17 (6.24, 36.945) | U10.5 (31.3875, 16.2) | 0 走线 | L1_DOT3 / IREF1 / L1_V / LAT 等既有铜；单拆 L1_DOT3 后目标可布，但 L1_DOT3 回补失败（0.2 mm 与 0.15 mm 试验均如此） |
| `/L1_MODE0` | J2.21 (6.24, 42.025) | U10.9 (31.3875, 18.8) | 0 走线 | L1_UPDATE / L1_MODE1 / PANEL_LIGHT / KEY_CLK / L1_VALID / L2_NANO 等；拆单网后目标可布，但回补失败 |
| `/L3_KILO` | J4.4 (95.08, 19.165) | U12.6 (75.3875, 16.85) | 0 走线 | L3_MILLI、LAT 过孔及 U12 相邻焊盘；拆 L3_MILLI 后目标可布，但回补 L3_MILLI 失败；把 L3_MILLI 过孔移近 U12.5 会与 L3_NANO B.Cu 产生 0.0168 mm 间距/0.1668 mm 孔距违规，未采纳 |

这三项均为 **0 走线的单点开路**，不是 KiCad 计数重复。它们需要联合多网拆线重布或经用户批准的局部布局/焊盘出口调整；在方案未闭环前不应通过改窄线宽、删网表或添加 DRC 豁免来强行消项。

## 2. BLOCKER-A — 封装/间距资格（P0，HOLD）

- 77 对（60 DRV + 17 PWR）全部 HOLD，0 PASS，0 豁免。完整逐对见 [all-77-pairs.csv](../qualification/all-77-pairs.csv) 与 [AUDIT.md](../qualification/AUDIT.md)。
- DRV：Q2–Q31 每只 MMBTA42 有 2 对内部焊盘间距 1.11018 mm，低于 2.000 mm 筛查要求 0.88982 mm。不得靠移动整件消除；缩盘/豁免/材料旁路均未经批准。
- PWR：Q2 两对 0.635 mm；C32 1.900 mm；C33 + 13 只电阻 1.800 mm。当前只完成几何/静态电压代理计算，不足以替代端子、沿壳/板面爬电、污染等级、热态 SOA、故障注入等资格。
- 因 C2 HOLD，未启动 C4 的 DRV/PWR 自动布线；两板未连接保持 252 / 279。

## 3. 本轮新引入的工程风险（必须复核）

1. **整板信号重布**：CTRL/PANEL 原来的所有信号走线被移除后由 Freerouting 2.6.0 重新生成，而不是局部修补。优势是 CTRL 完全闭合、PANEL 从 22 降到 3；风险是新路径的电气性能、地回流、串扰、电流容量、过孔数量和热效应未经过独立验证。下一步必须对电源入口、去耦回路、时钟/总线及地参考做 review，并与原设计约束逐项复核。
2. **地回流仅证明连通**：CTRL/PANEL 的 GND DRC unconnected=0，但这只证明 KiCad 连通性；不证明地阻抗、压降、温升、地弹或完整回流路径合格。重布+填充后必须重新跑地铜覆盖/回流审查。
3. **放宽容差只用于布线 DSN**：Freerouting 输入采用 0.25 mm clearance 作为余量，项目 `.kicad_pro` 仍为 0.20 mm；最终 DRC 0 违规。不得将此理解为把 HV 2 mm 资格降低。
4. **颈缩已消除**：Freerouting 曾生成 12 条 PANEL 0.12/0.15 mm、2 条 CTRL 0.12 mm 的 neck-down；全部加宽到 0.20 mm 后重新 DRC 0 违规。若后续对焊盘逃线做新局部修改，需重新检查 0.20 mm 最小线宽与 DFM。
5. **重复铜已清理**：CTRL 4 条 GND 完全重复段删除；PANEL 2 个同坐标重复 GND 过孔删除。最终 `exact_duplicate_tracks=0`、`exact_duplicate_vias=0`。若合并 SES/继续迭代，必须重复此检查。
6. **板卡结构虽然不变**：四板板框、4 个 NPTH、封装位置/焊盘/原理图/规则/BOM 与 r003 一致；但没有执行完整机械装配、外壳、热、DFM/DFA、IDC 配对、天线净空、ESD 等最终检查。
7. **规则和工具依赖**：使用既有 KiCad 9.0.2、Freerouting 2.6.0 可执行文件与已有项目库；没有更改系统或安全配置，也没有创建新付费 API 调用。

## 4. 未完成的门禁

- [ ] 四板所有网络闭合（目前仅 PANEL 3 个残留）
- [ ] 最终封装审查与 77 对资格闭合
- [ ] 高压绝缘、电气安全、爬电、热设计
- [ ] 电源、故障保护、Buck 稳定性/限流/单故障验证
- [ ] BOM/采购型号核对；成本与供货复核
- [ ] DFM/DFA、Gerber、钻孔、钢网、SMT 装配文件
- [ ] EVT 测试计划、夹具、测点与测试授权
- [ ] 用户制造授权

以上任一未完成：`RC1_MANUFACTURING = HOLD`，`EVT_RELEASE = HOLD`，`FABRICATION_ORDER = NOT_AUTHORIZED`。

## 5. 下一轮入口

1. 读取 `candidate-03` 和结果 commit；在隔离 worktree 创建 r005。
2. 先处理 PANEL 的三个残余网：推荐从“相邻 pin 对”联合 rip-up（`/L1_DOT2`+`/L1_DOT3`、`/L1_MODE0`+`/L1_MODE1`、`/L3_KILO`+`/L3_MILLI`）或提出受控的局部布局变更，并在每步运行独立 KiCad DRC/parity。
3. 对 CTRL/PANEL 新布线执行电源/地回流、电流、热和 EMI/ESD 复核；任何修改须重新采集四板报告。
4. 并行补齐 77 对的原始原厂封装/材料/污染等级/热态故障证据；未闭环不得启动 DRV/PWR 自动布线。
