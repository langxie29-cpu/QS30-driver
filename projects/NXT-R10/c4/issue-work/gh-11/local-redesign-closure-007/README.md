# RC007 · HOLD

已结束本轮派单，等待人工集中验收

25/25 Flash · ≤ ¥0.724158 按 RC006 未命中费率及未决预留估计

{'CTRL': 0, 'PANEL': 0, 'DRV': 34, 'PWR': 24}

T0 PASS [记录](logs/T0.txt)

## T1

BLOCKED · 12-T1 本步回退，详见 logs/12-T1.log 和 .regression。bash: line 7: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · T1 本步回退（10-T1），详见 logs/10-T1.log 与 .regression。
依据：上一步 11-T1 exit=0 regression=0 保留，但证据复核未通过；本步需先修复首个失败断言或换方法。
阻塞：需读取 logs/10-T1.log 与 .regression 定位首个失败断言。
最短解法：读取日志，修复断言或改换方法，再按 QUEUE 复核。

## T2

BLOCKED · 15-T2 本步回退，详见 logs/15-T2.log 和 .regression。bash: line 1: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PARTIAL T2 提取完成，待重排
依据: evidence/T2/extract.json
阻塞: 待分析
最短解法: 分析后重排

## T3

BLOCKED · 17-T3 本步回退，详见 logs/17-T3.log 和 .regression。bash: line 39: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · 16-T3 本步回退，详见 logs/16-T3.log 和 .regression。sharing.csv, ripple_loss_thermal.csv, tolerance_clearance.csv)
具体阻塞:
- 原厂 datasheet 未提供 100kHz ESR/阻抗实测范围，仅 120Hz tanδ 上界 70.55 Ω，禁止套用高频
- 热阻 Rth 未知，温升仅参数化边界，不能判定
- C33 实件参数需从 BOM/PCB 确认（见上）
最短解法:
- 若需可信高频 ESR，写 /work/request.txt 请求原厂 datasheet PDF（最多2项）
- EVT 实测 100kHz 阻抗与温升
---FILES---
bash: line 18

## T4

BLOCKED · 08-T4 本步回退，详见 logs/08-T4.log 和 .regression。:59 PANEL-erc.json
-rw-rw-r-- 1 jiadama jiadama 158853 Dec 20 13:59 PANEL.xml
-rw-rw-r-- 1 jiadama jiadama  19417 Dec 20 13:59 PWR-drc.json
-rw-rw-r-- 1 jiadama jiadama    357 Dec 20 13:59 PWR-erc.json
-rw-rw-r-- 1 jiadama jiadama 139393 Dec 20 13:59 PWR.xml
=== 7. 请求文件 ===
no request.txt
bash: line 41: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · 07-T4 本步回退，详见 logs/07-T4.log 和 .regression。:57 faults.c

## T5

BLOCKED · 23-T5 本步回退，详见 logs/23-T5.log 和 .regression。0/$b-erc.json
  jq -e '(.violations|length)==0 and (.schematic_parity|length)==0' evidence/T0/$b-drc.json
  jq -e '(.board.design_settings.drc_exclusions|length)==0' cad/$b/NXT-$b.kicad_pro
done
jq -se 'map(.unconnected_items|length)==[0,0,34,24]' evidence/T0/{CTRL,PANEL,DRV,PWR}-drc.json
bash: line 18: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PARTIAL T5 综合回归启动
依据: 上步22-T5 exit=2 regression=0 回退，CAD保持 CTRL0

[执行记录](logs/steps.txt) · [最终矩阵（如已生成）](evidence/README.md) · [原始回归](evidence/final)

制造、采购、投板、EVT、高压上电全部 HOLD。
