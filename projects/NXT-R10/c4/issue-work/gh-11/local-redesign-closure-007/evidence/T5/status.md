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
