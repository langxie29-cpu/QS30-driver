# NXT-R10-C3 · CAMPAIGN-006

C3 工程检查点从 C2 `aabdca7` 建立于 `xl/nxt-r10-c3`。同步核对 ID `9c0edd9` 内的 VA v0.4 双独立灯位和 Γ 角件要求。PANEL 原理图的 Γ 网络更名仍待实施。 [Campaign 状态及下一阶段任务图](CAMPAIGN_STATE.json) · [结构化决策](c3/orchestration/decisions.json)

| 验收项 | 实际结果 |
|---|---|
| PWR | 更正 LM51551DSST 的 TI DSS0012B 2 × 3 mm 封装并重导原生网表和 BOM。47 Ω 启动前短路在 520 ms 内无独立切断，末端 22.187 V。按 250 ms 判据为 FAIL。 |
| 四板原理图 | KiCad 9.0.2 原生 ERC 全部零违规。网表与源及 90 路物理映射一致，面板 72 灯位和 9 个模式输入。C++ 主机 5,994 个量程输入通过。原厂脚位、失供时序及整机签审仍开放。 |
| 仿真 | 既有 ngspice Boost 与泄放复测保留。新 Buck 网表存在重复器件，PANEL 最大负载候选有未定义参数，两者均未完成仿真。 |
| DRV 制造 | 继续用 C2 的成形 MPSA42G 数字基线。MJD340-13 DPAK 单面 SMT 保留候选，待查集电极裸露短脚、散热片、B/E 净距和装配工艺。三板基线共 288 个顶面有编号锡膏器件和 825 个有编号锡膏焊盘。 |
| 成本 | 以同一 C2 价格基准复算，已拥有九支管的核心材料低值 ¥406.885，较 ¥350 高 ¥56.885。晶体管与套管即使按零成本计仍为 ¥375.385。替换合格后可少 90 次成形、套管及插装各一轮，少 270 个 THT 焊点。当前已实现节省 ¥0，贴装与供应报价待证。 |
| 封装与布线 | 40 种封装已由 KiCad 加载并核对全部已连引脚的焊盘编号。封装尺寸复核、规则、预布局、DRC 和机械边界未完成，正式 PCB 布线 HOLD。 |

[短路波形及测量](c3/power/evidence/) · [失败的仿真候选](c3/sim/candidates/) · [网表和主机回归](c3/evidence/HOST_AND_NATIVE_NETLIST.json) · [封装编号审计](c3/evidence/FOOTPRINT_PIN_AUDIT.json) · [单面 SMT 比较](c3/driver/RESEARCH_CHECKPOINT.md) · [成本账](COST_LEDGER.csv)

复用 XL-001 SQLite、bwrap、systemd 与 tmux，通过现有 DeepSeek 账户运行原生 API 工具调用。六个 Worker 首轮因只读挂载配置失败。修复后 Shell、Git、SQLite、KiCad 及 ngspice 冒烟检查通过。35 次继承请求额度已用完，模型调用暂停。按峰值费率估算本轮 ¥0.512。DeepSeek 请求配额维持关闭。 [任务定义](c3/orchestration/tasks.json) · [工具复核](c3/evidence/TOOL_PREFLIGHT.json) · [用量及执行证据](c3/evidence/DEEPSEEK_USAGE.json)

GLM-5.3-Flash 与 GLM-5.4 已通过复用 Messages 接口的原生工具往返和结构化回执测试。GLM-5.4 首次关闭思考被接口拒绝，保留默认思考后通过。共 5 次请求，按返回用量估算 ¥0.00613，累计保守预留 ¥0.406324。WP03 的启动前短路证据已逐字节复现，正式 GLM 研发等待预算授权。 [接口测试](c3/evidence/GLM_SMOKE.json)

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · PROCUREMENT — HOLD · MANUFACTURING — HOLD**

## XL-OPTIMIZATION-001 恢复数字研发

从 `2d4d45d` 恢复。运行时逐字节复现 WP03 的启动前短路失败，独立切断时间仍为空。原文件中 WP07 的 Buck 重复器件与 PANEL 未定义参数也已复现。

新增独立的 PANEL 5 V 行为试验。ngspice 得到 72 路合计 190.512 mA，两种禁止窗口均为 0 A。模型假设为理想负载和逻辑。原网表、WP03/07 总体验收、制造与实体门禁继续按状态文件管理。 [续研证据](c3/evidence/XL_OPTIMIZATION_RESUME.json)

已在发布后的运行时复测 CTRL、DRV、PANEL、PWR 四板原生 ERC，均为 0 错误和 0 警告。测试加载原 KiCad 库和本项目的 R10_Review 封装库。之前缺少库配置的失败已保留。 [四板 ERC 记录](c3/evidence/XL_OPTIMIZATION_RESUME.json)

## CAMPAIGN-007 续研

C4 已记录真实原理图修订、新旧失败证据、生产运行时回归与 EVT 成本情景。C3 以上记录为历史状态。 [当前 C4 检查点](c4/README.md)
