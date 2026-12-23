# 证据定位

RC013-inputs 是原 evidence.zip 内的只读数字结果，校验依据见 BASELINE.json。RC013 原波形及完整运行证据随指定提交存放。PWR.diff 针对 RC013 目录下 cad 文件。新一轮只执行受影响的 PWR DRC、原理图一致性、位置导出、几何比较及新增的切断情景。PWR.pos.csv 是回归证据，禁止作为发布 CPL。

- 新旧 CAD 树摘要按相对文件名排序，逐文件写入 UTF-8 路径、零字节、十六进制 SHA256 和换行，再算 SHA256。见 layout.json。受影响板 KiCad 9.0.2 的 DRC 包含 --all-track-errors --severity-all --schematic-parity。用原 RC013 复制件在隔离工作区运行 layout.py 一次即可还原变更。measure.py 从该工作区 cad 提取几何，参数为输出 JSON 路径。
- energy.py 生成能量包络。spice/cut.py 在空目录生成六份输入，以 ngspice 44.2 批处理。每份 .dat.gz 解压后列依次为时间秒、母线伏、时间秒、切断状态。cut.csv 使用原波形全时段峰值和切断首次超过 0.5 的时间。35 W 为额外压力情景，全部模型均未验证器件保证。
- 原 RC013 固件未改。证据载体为原归档内 fwtest.txt、target4/build.txt 及 repeat.txt。固件镜像和生产文件未随此审查结果发布。
