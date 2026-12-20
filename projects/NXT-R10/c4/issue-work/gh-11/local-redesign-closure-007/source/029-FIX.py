from pathlib import Path
p = Path("gate.py")
b = p.read_bytes()
s = b.decode("utf-8")
anchor = "    lines = text.split("
i = s.index(anchor)
assert s.count(anchor) == 1
ins = '    if text.count(START) != 1 or text.count(END) != 1:\n        fail("marker count")\n'
s = s[:i] + ins + s[i:]
Path("gate.fixed.py").write_bytes(s.encode("utf-8"))
print("ok")
