# CHANGE-002 证据复现

在 `projects/NXT-M3/r9` 运行 `python3 -B -m unittest -v`。本轮使用标准库，无需联网、GPIO 或 ESP32。局部 HTTP 超时与重连使用 Linux localhost，TLS 和 Wi-Fi 留给 ESP-IDF 资格验证。旧 OLED 与无屏组合事务共用原回归框架。

在 `projects/NXT-M3/r9/change-002` 运行 `python3 -B dnp.py` 可复核上游网表与本树 PCB，重建 DNP 矩阵。须可读取 CAMPAIGN-002 公共基线 Git 对象。运行 `python3 -B power_delta.py` 输出 R33 增量表。Power 模型只使用已列明的历史参数。

本地证据分支还含 `cost.py` 和 `evidence/COST_PURCHASE_GROUPS.csv`。在该分支用 `python3 -B cost.py` 重算逐组订单和总计。它使用 R15.2 本地快照、MOQ、库存档位与原生 R14.7 BOM。执行在本地归档的历史证据上，无实时询价。GitHub 同步将采购研究发布为聚合结果和复核口径。

[验证日志](evidence/HOST_REGRESSION.log) · [证据 SHA-256](evidence/SHA256SUMS)
