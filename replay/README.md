# 离线复现
仅在空白副本运行，生成脚本会覆盖结果。解压后将整个交付树复制为 outputs，在同级创建 work，将 replay 内容复制到 work 内，从 work 执行。用 Python 3.13、numpy、Shapely 2.2、KiCad CLI 与 pcbnew 9.0.2、ngspice 44.2、GCC、可选 OCP 8.0.1。KICAD9_FOOTPRINT_DIR 和 KICAD9_3DMODEL_DIR 指向副本 ODR-001 中对应库。需有完整 KiCad 3D 插件。原始调用及退出码见各板 logs、regression 和 protection/logs。输出路径按副本根替换，日志时间和导出时间戳会变化。

在 work 建 ref 和 trial 目录。复制 ../outputs/ODR-001/geometry.json 为 ref/geometry.json，复制 ../outputs/PMR-016/regression/geometry.json 为 trial/geometry.json。重新从 CAD 提取时分别让 ref/cad 和 trial/cad 指向原生基线和候选 cad 目录，在各自目录执行 python3 ../measure.py geometry.json。驱动脚本均从 work 执行。

- python3 change.py 由只读快照生成候选增量。也可在单独的 native 副本 git apply candidate.diff，两种方式择一。
- python3 geom.py 后执行 python3 result.py，要求两份几何已就绪。python3 run.py reg 导出候选。bash host.sh 仅运行主机 mock。python3 verify.py 复核 XML、引脚、贴片和固件接口。
- python3 simulate.py 重建试验网表及波形。单例可在 protection 副本运行 ngspice -b 文件名.cir。dat.gz 解压为带列标题的 ASCII。
- python3 run.py view、python3 run.py 3d、python3 maps.py、python3 guide.py、python3 landing.py 依次生成视图和入口。python3 mechanical.py 复核 STEP，python3 extra.py 重建 C32 包络。
- SHA256SUMS 不包括登记簿，登记簿可由 Σ 单独编辑。在交付根运行 sha256sum -c SHA256SUMS 可查其余文件。
