# RC007_PY
import sys, ast

START = "# RC" + "007_PY"
END = "# END_RC" + "007"
MAX = 200000

def fail(msg):
    sys.stderr.write(msg + "\n")
    sys.exit(42)

def main():
    if len(sys.argv) != 4:
        fail("bad args")
    path, finish, mode = sys.argv[1], sys.argv[2], sys.argv[3]
    if finish != "stop" or mode != "stdout":
        fail("finish_reason not stop")
    try:
        with open(path, "rb") as f:
            raw = f.read(MAX * 4 + 1)
    except OSError:
        fail("cannot read input")
    if len(raw) > MAX * 4:
        fail("too long")
    if b"\x00" in raw:
        fail("NUL byte")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        fail("not utf-8")
    if len(text) > MAX:
        fail("too long")
    for ch in text:
        o = ord(ch)
        if o < 32 and ch not in "\n\r\t":
            fail("control char")
        if o == 127:
            fail("control char")
    low = text.lower()
    bad = ["<tool", "</tool", "tool_call", "toolcall", "dsml", "｜", "|tool", "function_call", "invoke name", "antml"]
    for b in bad:
        if b in low:
            fail("tool marker")
    if text.count(START) != 1 or text.count(END) != 1:
        fail("marker count")
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    if not lines:
        fail("empty")
    if lines[0].strip() != START:
        fail("missing start marker")
    if lines[-1].strip() != END:
        fail("missing end marker")
    body = lines[1:-1]
    if not body:
        fail("empty program")
    if any(l.strip() == START or l.strip() == END for l in body):
        fail("duplicate marker")
    src = "\n".join(body)
    if not src.strip():
        fail("empty program")
    if "```" in src:
        s = src.strip()
        if s.startswith("```") and s.endswith("```") and s.count("```") == 2:
            inner = s[3:-3]
            nl = inner.find("\n")
            if nl == -1:
                fail("bad fence")
            lang = inner[:nl].strip()
            if lang not in ("", "python", "py"):
                fail("bad fence lang")
            src = inner[nl + 1:]
            if "```" in src:
                fail("nested fence")
        else:
            fail("fence text")
    if not src.strip():
        fail("empty program")
    try:
        tree = ast.parse(src)
        compile(tree, "<input>", "exec")
    except SyntaxError:
        fail("syntax error")
    except (ValueError, MemoryError, RecursionError):
        fail("compile error")
    sys.stdout.write(src)
    if not src.endswith("\n"):
        sys.stdout.write("\n")

main()
# END_RC007