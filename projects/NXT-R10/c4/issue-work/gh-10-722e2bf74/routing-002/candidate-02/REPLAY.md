# 候选 02 · 离线复核

输入为 7a318e00f704857c106c06b7e3a82a0fdbf230ab 下的 projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/cad。先 `sha256sum -c SHA256SUMS`，在独立工作副本执行。KiCad 9.0.2 需完整同版符号、封装库与项目相对目录。在隔离 HOME 注册全局 fp-lib-table。未配置时 MountingHole 等库报缺失，禁止关闭检查。

## 本地工具执行记录

[Freerouting CLI v2.6.0](https://github.com/freerouting/freerouting/releases/tag/v2.6.0) Linux x64，程序 SHA256 b2f9227b9fca5f63b0f48b678fc269b86fb8fd36ccc35e538e16ba069f6d3e65，发行包 SHA256 dafccebde17577c6752e755eaba40504a6b37df03842b57be8b1bc9d17132445。只在断网沙箱内运行。每次导出前锁定已有铜线，交换副本把 smd_smd 间距从 50 µm 收紧至 200 µm。refine 和 residual 中的 DSN 标题去掉了本机绝对路径，原始哈希另存。下列命令按板分别执行，local-route 的输入挂载在 /input.dsn，后两次挂载在 /job/input.dsn。

~~~sh
/freerouting-cli -de /input.dsn -do /result/output.ses -mp 12 -mt 1
/freerouting-cli -de /job/input.dsn -do /result/output.ses --router.autorouter.max_passes=4 --router.max_threads=1 --router.optimizer.enabled=false --router.fanout.enabled=false --usage_and_diagnostic_data.disable_analytics=true
/freerouting-cli -de /job/input.dsn -do /result/output.ses --router.autorouter.max_passes=5 --router.max_threads=1 --router.optimizer.enabled=false --router.fanout.enabled=false --usage_and_diagnostic_data.disable_analytics=true
~~~

各次 CLI 退出 0，详见 exchange 下各板 route.log。首轮输入文件名处理报异常，随后实际完成，PANEL 后两次各有一条加载警告，未把警告当作资格通过。后两次按 CTRL、PANEL 顺序各耗时 16.82 / 26.16 秒与 15.35 / 27.68 秒。自动优化重算不保证生成相同路径。精确重放使用保存的会话。

## SES 重放

将 BASE 设为上述原始 cad 目录，复制完整目录到独立 out，保留板名及对应的项目文件。下列命令在候选 02 根目录运行。

~~~sh
set -eu
cp -a "$BASE" out
sed -E '/^      \(net "\/(LED_5V|LED_SER1|LIGHT)"$/,/^      \)$/d' exchange/local-route/panel/output.ses | cmp - exchange/panel-filtered.ses
python3 -B tools/merge.py "$BASE/CTRL/NXT-CTRL.kicad_pcb" exchange/local-route/ctrl/output.ses out/CTRL/NXT-CTRL.kicad_pcb
python3 -B tools/merge.py "$BASE/PANEL/NXT-PANEL.kicad_pcb" exchange/panel-filtered.ses out/PANEL/NXT-PANEL.kicad_pcb
for pair in refine/ctrl refine/panel residual/ctrl; do
  board=$(basename "$pair" | tr '[:lower:]' '[:upper:]')
  python3 -B -c 'import pcbnew as k,sys; f,s=sys.argv[1:];b=k.LoadBoard(f);[t.SetLocked(True) for t in b.GetTracks()];assert k.ImportSpecctraSES(b,s);b.BuildConnectivity();k.ZONE_FILLER(b).Fill(b.Zones());assert k.SaveBoard(f,b)' "out/$board/NXT-$board.kicad_pcb" "exchange/$pair/output.ses"
done
~~~

用 tools/merge.py 的 track_counter 对照两次原生回读。独立保存生成新的 UUID，核对走线净名、端点、层、宽度及过孔位置、层对、直径、孔径，不以重建文件字节相等作为依据。PANEL 最后一次会话没有新增走线，未合并。原生检查采用候选 01 的 verify.sh 与 inspect_candidate.py，在保留相对目录的临时副本中替换 CAD。下面可在 out 中独立复核各板。

~~~sh
for board in CTRL PANEL DRV PWR; do
  f="out/$board/NXT-$board"
  kicad-cli sch erc --format json --exit-code-violations -o "$board.erc.json" "$f.kicad_sch"
  kicad-cli sch export netlist --format kicadxml -o "$board.xml" "$f.kicad_sch"
  code=0
  kicad-cli pcb drc --format json --all-track-errors --schematic-parity --exit-code-violations -o "$board.drc.json" "$f.kicad_pcb" || code=$?
  echo "$board DRC $code"
  jq '[.unconnected_items,.violations,.schematic_parity] | map(length)' "$board.drc.json"
done
~~~

ERC 预期退出 0，DRC 预期退出 5。对照 README 数量。通用检查不能取代专门绝缘、回流、工艺和独立资格审查。无自动放行。
