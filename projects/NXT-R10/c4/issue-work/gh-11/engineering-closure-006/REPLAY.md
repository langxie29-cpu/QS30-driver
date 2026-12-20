# RC006 离线复核

候选目录相对于仓库根为 `projects/NXT-R10/c4/issue-work/gh-11/engineering-closure-006`。直接在候选的独立副本中复核。环境使用 KiCad CLI 和 pcbnew 9.0.2、KiCad 9 标准封装库、Python 3.13.5、Shapely 2.2.0、NumPy 2.5.5、ngspice 44.2、g++、jq、Git、Bash。无需调用模型。

## 本机运行

以下命令在本次工作目录运行。先指定候选路径和已有的依赖目录。tools/eda.sh 和 tools/spinit 使用本机已安装的便携工具路径。迁移主机时需要替换其中的绝对路径，或在有相同工具链的隔离目录 /work 内直接运行下方命令。保持 KICAD9_FOOTPRINT_DIR 可用。deps 中仅有 Python 二进制依赖。

```bash
set -eu
O="$PWD/repo/projects/NXT-R10/c4/issue-work/gh-11/engineering-closure-006"
D="$PWD/handoff/deps"
V=$(mktemp -d "$PWD/verify.XXXXXX")
mkdir -p "$V"/handoff/{home,evidence/T4v2,baseline,pre}
cp -a "$D" "$O/tools" "$V/handoff/"
cp "$O"/tools/{eda.sh,isolate.sh} "$V/"
tar xzf "$O/evidence/replay/rc005.tar.gz" -C "$V/handoff/baseline"
tar xzf "$O/evidence/replay/placed.tar.gz" -C "$V/handoff/pre"
cp -a "$V/handoff/pre" "$V/handoff/cad"
cd "$V"
bash isolate.sh bash -ec '
  mkdir -p reference
  ln -s ../baseline reference/cad
  (cd reference && python3 ../tools/measure.py ../start.json)
  g++ -std=c++17 -O3 tools/router.cpp -o router
  python3 tools/increment.py DRV /work/router 0.1
  python3 tools/increment.py PWR /work/router 0.1
  python3 tools/measure.py final.json
  python3 tools/bench.py
  python3 tools/mos.py
  python3 tools/protect.py
  python3 tools/array.py
  python3 tools/logic.py
  python3 tools/check.py
  bash tools/regression.sh
'
diff -qr handoff/cad "$O/cad"
(cd handoff && sha256sum -c "$O/evidence/replay/verified.sha256")
for w in "$O"/evidence/bench/*.dat.gz; do
  gzip -cd "$w" | cmp - "handoff/evidence/bench/$(basename "$w" .gz)"
done
```

已分别验证固定输入布线的完整 CAD 和 final.json 字节相同，以及六条波形解压后字节相同。KiCad 报告带运行时间，核对项目和条目，不要求时间戳一致。CSV 归档使用 LF。evidence/final/opens.csv 从最终 DRC 的 unconnected_items 逐条导出。

## 检查点和限制

- T0 在独立副本使用 9f776f3 的 cad 运行 bash tools/T0.sh。旧日志、库差异、模型冒烟输入和输出见 evidence/T0。运行时保留隔离网络，/work 是可写的独立副本，仓库不在其中。
- 换料工具 tools/native.py 从 baseline/PWR 重读，需 start.json、候选的 NXT_Local.pretty 和 fp-lib-table。可在上述布线之前的另一个副本执行并比较位置和焊盘网络。加载库时会重新生成 UUID，可能使路由排序变化。确切重放应选 64cbbce 的固定输入 placed.tar.gz。新建封装的验证重跑也得到 34/24，但不保证字节一致。KiCad SWIG 在脚本退出时打印对象回收提示，已通过重读 CAD、网表、几何及 CLI 回归复核。
- 8515d2d 固定第一轮布线。保留的 PWR2、DRV2 来自此后 0.05 mm 追加试验。PWR3、DRV3 是从换料检查点另行尝试优先级和网格的结果，均未采用。最终只读取 evidence/final。
- tools/array.py 负责试排坐标和候选焊盘，产生的混层初筛 clearance.csv 与 summary.json 不用于验收。使用 tools/check.py 的 coords_trials.csv 与 coords.csv 按相同行号拼接得到 DRV-placement.csv。它只检查新器件内部和相对保留正面铜的重叠。试验封装没有装配资格。logic.py 的 drive_capability.csv 使用假设 hFE，I_B 是串联支路电流，实际净值须减去下拉电流。
- tools/check.py 的 power_loop.csv 仅取 PWR 七行用于功率网长度。DRV 高压网络以 hv_paths.csv 实际网络为准。0 mm 或 0 过孔不表示连通，必须交叉核对 opens.csv。
- 输入证据主要复用 RC005 refs、ED004、历史 Diodes MJD340 PDF。补查限两轮，记录 BXC、onsemi、IEC 高频适用范围，文档哈希见 evidence/inputs。单纯数字检查不解除任何 HOLD。
- tools/history 保存历史生成内容和宿主适配器源码，包含已拒绝、超时及失败草稿。禁止把草稿视为当前可执行流程。只使用上述已验证入口。Flash 的实际请求记录按账本 task 与同名 .task 和 .out 对应，tools/flash.py 是本次调用器留档。账本以 2 元/百万输入、8 元/百万输出累计，输入 77417、输出 91945。没有后台执行或定时触发入口。
