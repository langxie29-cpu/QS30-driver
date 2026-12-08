# NXT 管理接口 v1 草案

采用 **HTTPS 上的 HTTP REST + JSON**。先做明确主机地址的低频轮询，mDNS/DNS-SD 为可选发现层 `_nxt-mgmt._tcp.local.`。发现结果只包含地址、端口和主版本提示，连接后以已配对身份确认模块。管理客户端离线期间，本地数据与保护各自继续推进。外部屏幕接口位于 FUTURE EXTENSION；当前只审查接口与 Linux 主机协议模型。

| 路线 | 适用性与取舍 |
| --- | --- |
| HTTP REST | 无 broker，操作依请求和资源组织，支持条件更新，便于三模块轮询与重连恢复。HTTPS 握手和堆使用要在 S3 验证。采用。 |
| WebSocket | 有持续推送价值，增加长连接、心跳、背压和客户端重连复杂度。达到有证据的刷新需求时再议。 |
| MQTT | 发布订阅、QoS 与遗嘱适于较多分发端；引入 broker、主题 ACL 与保留状态生命周期。三块首版暂缓。 |
| mDNS/DNS-SD | 发现，无命令语义。保留手工地址路径以覆盖隔离 VLAN 或组播过滤。 |
| R6/R9 组协议 | 复用成员顺序、事务 epoch、TTL 和消隐语义。组合面与管理 HTTP 独立。OLED 能力旧端在未协商时排除混组，旧面板事务依赖留在历史兼容档。 |

[ESP-IDF HTTP 与 WebSocket](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/protocols/esp_http_server.html) · [ESP-IDF HTTPS](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/protocols/esp_https_server.html) · [RFC 9110](https://datatracker.ietf.org/doc/html/rfc9110) · [RFC 6763](https://datatracker.ietf.org/doc/html/rfc6763) · [MQTT 5.0](https://docs.oasis-open.org/mqtt/mqtt/v5.0/mqtt-v5.0.html) · [旧组协议](../WIRELESS_DISPLAY_PROTOCOL.md)

## 表示与权限

| 方法与路径 | 表示和行为 |
| --- | --- |
| GET `/v1/status` | `api`、稳定 `module_id`、每次启动新 `boot_id`、`firmware`、`mode`、`local_state`、`display`、`wifi_associated`、`protection` 和 `telemetry`。显示数字为已许可的目标画面，`feedback:"commanded"` 标明它是命令状态。前三位允许前导零，空白用 `null`，小数位为 0。 |
| GET `/v1/faults` | 返回本地有界事件列表 `records`，`latest_seq` 和 `persisted`。序号按本次 boot_id 排序。初版主机窗口 16 条，`persisted:false`。跨复位日志后续使用本地耐久存储，固件在完成资格验证前保留其不可用状态。未能分类的硬件汇总告警用 `local_fault_latched`。 |
| GET `/v1/config` | 公开给已配对读取者的 `module_id`、`boot_id`、`alias`、`revision` 与强 ETag。实际 Wi-Fi 凭据留在本地。 |
| PUT `/v1/config` | UTF-8 JSON，仅 `alias`，1–24 ASCII 字符，首字符为字母数字，后续允许空格、下划线和连字符。要求写角色和当前强 `If-Match`，上限 256 B，拒绝重复键与未知字段。在 LV 正常、STOP 合、无锁存、未 ARM、残压许可真实有效时才写入。原子持久化成功后发布新修订。 |

读取和写入都需配对。生产候选以 TLS 设备身份固定或信任工厂证书，使用配对发放的限域读写凭据，受控轮换，限制同板连接、请求率与队列。配对只从本地实体动作开始。主机回归注入已认证角色，Linux 回环验证 JSON/超时；ESP-IDF TLS、配对、发现、传输时延和资源使用均待实体资格验证。读操作错误可重试，写请求超时后先读状态和 ETag 再决定是否重发。相同 ETag 和已保存的相同内容为无写入成功。相同请求在旧 ETag 下返回 412 并保持现有数据。400 为非法 JSON/字段，401/403 为鉴权，404 为未定义入口，409 为本地状态阻止写入，413 为超尺寸，428 为缺失条件，503 为写入不可用。

保护字段由已审查的本地逻辑输入给出，`kind:"logic"`，值为布尔或在不可用时以 `kind:"unavailable", value:null` 表示。遥测通用字段为 `kind,value,unit`。未来 `measured` 须声明传感路径、校准记录和采样龄期，`estimated` 须注明估算方法、假设和龄期。R14.7 当前接口中的母线电压、输入电流及温度为不可用。比较器和 PGOOD 属逻辑信息。以客户端最后一次成功的状态请求计算在线年龄，初始可采用每 1–2 s 轮询、连续 3 次失败标记离线的可调策略。恢复后刷新状态、配置、故障尾部，boot_id 变化就废弃旧缓存与请求条件。

v1 的写权限只限显示别名。ARM、STOP 复位、保护阈值、强制输出、残压处理、故障解锁均在实体保护域。组协议只处理已授权数字事务，节点各自判断硬件许可和数据生命周期。主版本用路径，次要兼容扩展采用可忽略的返回字段，写入仍须明确白名单。组传输新增零屏能力与整数语义协商，未确认即拒收。Wi-Fi 帧同步与掉线熄屏沿用原待验证误差边界。

[主机协议模型](../headless.py) · [回环回归](../test_headless.py)
