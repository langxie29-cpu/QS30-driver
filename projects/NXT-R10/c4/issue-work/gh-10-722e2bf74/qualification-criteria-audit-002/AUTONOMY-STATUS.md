PARTIAL · 待 Astra 手动复核。BLOCKER_A OPEN，RC1_MANUFACTURING HOLD，EVT_RELEASE HOLD。禁止制造、采购、高压上电或推送。

第二轮重试（调用额度重置后）assembly / spacing / basis / reports / handoff 五路均 PASS；18 项自动交付已补齐（2+4+4+4+4）。它们仍全部是待复核草案，不是放行。

最终账本：123 calls（第一轮 25 + 第二轮 98），charge ¥4.062387 / ceiling ¥8，剩余 ¥3.937613。
spacing 经编排者修复（删除 __pycache__、scan 阈值 hi<1 回退 hi<2）后，用原始 verify 的 tool-only attempt 5 PASS。

仅手动唤醒。原始缓存和隔离日志保留于本机 cache、ledger、outputs；详情见 evidence/harness/retry2-run-notes.md。
