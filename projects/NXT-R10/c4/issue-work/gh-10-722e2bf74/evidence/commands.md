# 验收记录

使用 KiCad CLI 与 pcbnew 9.0.2、匹配的符号和封装库、Python 3、make、g++。设定 KICAD9_FOOTPRINT_DIR 并在独立 HOME 的 .config/kicad/9.0/fp-lib-table 注册其下各 .pretty 库，做法同 R3 的 evidence/rebuild.sh。使用独立工作副本运行。下列命令从本目录执行，重新导出会替换该副本中的报告。重建 R3 预检记录还需要完整 Git 对象、projects/NXT-R10 和 docs/source_scans。

~~~bash
set -eu
python3 -B r3-preflight/test_preflight.py
python3 -B panel-map/test_panel_map.py
python3 -B dual-layer/check.py dual-layer
for b in ctrl drv panel pwr; do
    python3 -B "$b-layout/check.py" "$b-layout" "$b-layout/input.json"
    python3 -B "$b-dfm/check.py" "$b-dfm" "$b-dfm/input.json"
done
bash verify.sh CTRL DRV PANEL PWR
python3 -B review.py
~~~

原始预检生成命令为 `python3 -B r3-preflight/preflight.py`，退出 0。验证脚本可从 Git 提交与树对象证明复核全部 143 个文件和工程版 CAD，在无 .git 的原只读沙箱内也可运行。drc-baseline.json 的 raw_zlib_b64、rebuilt_zlib_b64 用 base64 解码再 zlib 解压，保留 KiCad 的完整原始输出。独立 Git 索引逐项使用 read-tree、apply --cached、write-tree，再比对验收文件字节。固定预检与 PANEL 验收均退出 0。负测分别修改 R3 CTRL 源、预检计数、原始报告、IDC 位置和端点极性，五次均拒绝。R3 的 rebuild.sh 在临时副本退出 0，包括固件 5994 个输入和按键、消隐回归。

四次 sch erc 和 sch export netlist 均退出 0。四次 pcb drc --format json --all-track-errors --schematic-parity --exit-code-violations 均退出 5。verify.sh 检查当前未完成候选的预期退出码，inspect_candidate.py 另查 ERC、原理图一致性、其他违规、BOM、网络、焊盘、原有走线及孔位。核对可读的 [几何摘要](geometry.json)。.native.json 列出线段层别、器件装配坐标与孔，.paths.json 保存新增路径的 0.2 mm 网格顶点，层号 0 为正面、1 为背面。

另在第二份独立副本内运行 `python3 -B build.py CTRL DRV PANEL PWR` 和 `bash verify.sh CTRL DRV PANEL PWR`，均退出 0。在原候选目录用 `python3 -B review.py 第二份副本的gh-10-722e2bf74目录` 对照所有走线、过孔、地铜采样、筛查焊盘和路径记录，退出 0。生成器分配新 UUID，原始 PCB 字节哈希会变化。DFM 回执绑定首次保存的原生板文件，重新生成的板不能沿用旧哈希。重新签收须重跑对应 audit.py 和 check.py。

原始调度失败、两次隔离库环境诊断与成功回执都保存在本机。独立验收在临时 HOME 建全局封装表并复制完整 cad 子树，以便 KiCad 正常读取相对路径的项目库。没有关闭库检查或排除违规。
