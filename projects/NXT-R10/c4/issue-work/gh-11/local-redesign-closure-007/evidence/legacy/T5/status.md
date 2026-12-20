BLOCKED · 23-T5 本步回退，详见 logs/23-T5.log 和 .regression。0/$b-erc.json
  jq -e '(.violations|length)==0 and (.schematic_parity|length)==0' evidence/T0/$b-drc.json
  jq -e '(.board.design_settings.drc_exclusions|length)==0' cad/$b/NXT-$b.kicad_pro
done
jq -se 'map(.unconnected_items|length)==[0,0,34,24]' evidence/T0/{CTRL,PANEL,DRV,PWR}-drc.json
bash: line 18: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PARTIAL T5 综合回归启动
依据: 上步22-T5 exit=2 regression=0 回退，CAD保持 CTRL0 PANEL0 DRV34 PWR24
阻塞: 需完成全板绝缘路径测量与综合回归
最短解法: 复用check.py几何部分测量，核对四板/BOM/库/16孔/30路映射
