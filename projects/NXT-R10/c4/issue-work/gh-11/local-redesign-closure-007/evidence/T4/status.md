BLOCKED · 01-T4 本步回退，详见 logs/01-T4.log 和 .regression。Traceback (most recent call last):
  File "/work/tools/t4_ov_audit.py", line 7, in <module>
    S = json.load(open("start.json"))
                  ~~~~^^^^^^^^^^^^^^
FileNotFoundError: [Errno 2] No such file or directory: 'start.json'

修复首个失败断言或改换方法，再按 QUEUE 对应目标复核。
