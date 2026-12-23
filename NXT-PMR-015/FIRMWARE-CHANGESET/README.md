# CTRL N8 数字构建修正

将本目录的 sdkconfig.defaults 放到冻结提交 NXT-ENGINEERING-CLOSURE-013/firmware 的全新副本根部，与 platformio.ini 同级。使用空白构建目录和未生成 sdkconfig.esp32s3 的源码。不可复用旧 2MB 生成配置。离线 SDK 版本见 REGRESSION-REPORT。采用 SOURCE_DATE_EPOCH=1797868800、IDF_COMPONENT_MANAGER=0 和 pio run -j 5。核生成的 config/sdkconfig.h 中 CONFIG_ESPTOOLPY_FLASHSIZE 为 8MB。本目录仅提供配置增量。
