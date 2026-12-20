BLOCKED · 20-T5 本步回退，详见 logs/20-T5.log 和 .regression。tcount: 125
=== measure now ===
14:05:58: Debug: Adding duplicate image handler for 'XPM file'
CTRL [80.05, 60.05] 229 1014 2
PANEL [100.05, 70.05] 432 2216 2
DRV [100.05, 80.05] 414 1168 0
PWR [130.05, 100.05] 402 1095 0
=== open summary ===
<class 'dict'> ['CTRL', 'DRV', 'PANEL', 'PWR']
bash: line 42: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · 19-T5 本步回退，详见 logs/19-T5.log 和 .regression。line 79, in <module>
    board.BuildConnectivity()
    ^^^^^^^^^^^^^^^^^^^^^^^
AttributeError: 'NoneType' object has no attribute 'BuildConnectivity'
=== open check ===
Traceback (most recent call last):
  File "<stdin>", line 14, in <module>
TypeError: CONNECTIVITY_DATA.GetUnconnectedCount() missing 1 required positional argument: 'aVisibileOnly'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · 18-T5 本步回退，详见 logs/18-T5.log 和 .regression。bash: line 21: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
