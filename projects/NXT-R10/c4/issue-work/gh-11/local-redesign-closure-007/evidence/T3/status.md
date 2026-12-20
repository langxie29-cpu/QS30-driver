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
bash: line 186: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
PARTIAL
依据:
- C32 实件核对: BOM=[]; PCB封装=[]
- C33 实件核对: BOM=[]; PCB封装=[]
- refs 中 BXC 文本命中: ['refs/bxc.txt', 'refs/bxc.txt']
- 高频 ESR 未知，已做 k_hf 参数化范围计算 (hf_esr_range.csv)
- 频谱分流/纹波/损耗温升/公差净空已带条件计算 (spectrum_sharing.csv, ripple_loss_thermal.csv, tolerance_clearance.csv)
具体阻塞:
- 原厂 datasheet 未提供 100kHz ESR/阻抗实测范围，仅 120Hz tanδ 上界 70.55 Ω，禁止套用高频
- 热阻 Rth 未知，温升仅参数化边界，不能判定
- C33 实件参数需从 BOM/PCB 确认（见上）
最短解法:
- 若需可信高频 ESR，写 /work/request.txt 请求原厂 datasheet PDF（最多2项）
- EVT 实测 100kHz 阻抗与温升
