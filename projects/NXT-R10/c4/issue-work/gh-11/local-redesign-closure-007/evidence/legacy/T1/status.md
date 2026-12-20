BLOCKED · 12-T1 本步回退，详见 logs/12-T1.log 和 .regression。bash: line 7: syntax error near unexpected token `newline'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
BLOCKED · T1 本步回退（10-T1），详见 logs/10-T1.log 与 .regression。
依据：上一步 11-T1 exit=0 regression=0 保留，但证据复核未通过；本步需先修复首个失败断言或换方法。
阻塞：需读取 logs/10-T1.log 与 .regression 定位首个失败断言。
最短解法：读取日志，修复断言或改换方法，再按 QUEUE 复核。
