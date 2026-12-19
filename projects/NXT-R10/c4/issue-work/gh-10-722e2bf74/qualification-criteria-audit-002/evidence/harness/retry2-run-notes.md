# QCA002 第二轮重试记录（程序写，待 Astra 复核）

- 授权：用户 2026-12-19 指示“调用额度重置，重试任务”。第一轮账本：25 calls / 211,602 µCNY。
- 第一轮 5 个 auto 工单全部 FAIL（Required changes missing，共缺 18 个文件）。
- 第二轮新工单在 f2 目录运行（base 62724a3，core 提交 43d81c2，之后 handoff）：
  - QCA002-r2-assembly PASS attempt 1（12 calls）
  - QCA002-r2-reports PASS attempt 1（14 calls）
  - QCA002-r2-basis PASS attempt 2（18 calls）
  - QCA002-r2-spacing PASS attempt 5（47 calls；见人工修复说明）
  - QCA002-r2-handoff PASS attempt 1（7 calls）
- 第一轮同 ID 的 FAIL 记录保留未改；`ledger.json` 与 `retry2-stats.json` 是第二轮后的快照。
- 本地额度操作（可审计，原始账本未删除）：用户重置后，调用 trigger 先调至 130 再至 160；deepseek budget ceiling 由 5,000,000 调至 8,000,000 µCNY（总发生额仍按同一账本累计，未清零历史）；单响应 max_tokens 4096→8192。详见 retry2-quota.json。
- spacing 人工修复：删除多余 __pycache__；把误放宽的 net_rank hi<1 恢复 hi<2（仅高压/开关/浮置对进入 scan，低压对沿用原生全板 DRC）；重新生成 89/89/1790 行，使用原 verify 在工具型 attempt 5 通过（不调用模型）。
- 最终账本：calls 123（第一轮 25 + 第二轮 98），charge 4062387 µCNY = ¥4.062387；ceiling 8000000 µCNY；剩余 3937613 µCNY；call cap 160，已用 123。
- 第二轮 98 calls ¥3.850785：deepseek-flash 81 次 ¥2.770362；deepseek-v4-pro 17 次 ¥1.080423。
- 全量数字以 ledger/runtime.sqlite3 为准。状态仍 PARTIAL / BLOCKER_A OPEN / RC1_MANUFACTURING HOLD / EVT_RELEASE HOLD；无 CAD 改动、无 push、无制造。
