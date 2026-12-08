# Σ / NXT PRODUCT REQUIREMENT CHANGE-002

2026-12-08 · 无屏模块化架构研究

R9 冻结为三块自治三位模块，三个 ESP32-S3、三个独立本地高压电源和保护域、零 OLED，保留 Wi-Fi 与 3/6/9 位组合。实体基线 R14.7。继承 CAMPAIGN-002 R29–R44，直升压优先、反激为条件备选。外部管理屏列为 FUTURE EXTENSION。

- **装配**　按 R14.7 原理图、网表、PCB 和成本 BOM 识别每板 14 位新增 OLED 专用 DNP，另有 R21/R22 原 DNP。确认 R17 只服务 OLED，保留共用 MCU_EN、J5 本地控件、J4 ARM、J6 STOP 和数字消隐。专用线束与支架待拆单核价，零屏本地状态指示待低压定案。 [DNP 建议](DNP_REVIEW.md)
- **成本**　A/B/C 的装机规划分别为 ¥1461.98–2485.58、¥1299.00–2322.60、¥1217.52–2241.12。A→C 的目录净减为装机 ¥244.46、首次采购 ¥248.05，其中专用外围装机净减 ¥33.56。C 的目录子项 ¥947.62 已高于 ¥350、¥300 和 ¥250。两种原电源研究路线按各自同功能报价继续比较。 [成本台账](COST_LEDGER.md)
- **低压**　历史 40 mA OLED 峰值分配若成立，每无屏模块 5 V 逻辑预算减少 0.165 W；R33 低线比较点端压增加约 12 mV。未测前保留原射频和调节器裕量。OCP、磁件窗口、闭环与残压资格仍受原证据约束。 [电源预算](POWER_LOAD_BUDGET.md)
- **固件与接口**　采用 HTTPS REST + 可选 mDNS 草案。管理读当前快照，写仅限本地安全状态下的别名。主机验证断网启动、重连、控制终端超时、重复/非法请求、复位与保护优先，以及无屏组合事务。ESP32、实体低压、回灌、热态磁件和正式采购继续开放。 [架构](HEADLESS_ARCHITECTURE.md) · [接口](NETWORK_API.md) · [验证](FIRMWARE_AND_PHYSICAL_VALIDATION.md)

**FAB — HOLD · EVT — HOLD · HV_POWER_ON — HOLD · MANUFACTURING — HOLD**
