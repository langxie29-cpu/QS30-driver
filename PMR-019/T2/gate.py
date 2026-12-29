import csv

def step(s, x, reset):
    reset = bool(reset)
    x = 1 if x else 0
    if reset and x == 0:
        return (2, 0)
    if reset or x == 0 or s <= 0:
        return (0, 0)
    return (s - 1, 1)

# standalone test: 1 pulse then low then high must not restart
s, o = step(2, 1, 0)
assert o == 1, "single step should output 1"
s, o = step(s, 0, 0)
assert o == 0, "low after pulse should output 0"
s, o = step(s, 1, 0)
assert o == 0, "high after low must not restart before reset"

rows = []
with open("latency.csv", newline="") as f:
    for row in csv.DictReader(f):
        width = int(row["width_ms"])
        s = 2
        h = 0
        outs = []
        for _ in range(width):
            s, o = step(s, 1, 0)
            outs.append(o)
            h += o
        assert h == 2, f"width {width}: h={h}"
        s, o = step(s, 0, 0)
        assert o == 0, "low step after pulse must be 0"
        s, o = step(s, 1, 0)
        assert o == 0, "high after low must be 0"
        s, o = step(s, 1, 0)
        assert o == 0, "second high after low must be 0"
        s, o = step(s, 0, 1)
        assert (s, o) == (2, 0), "reset with low must return (2,0)"
        s, o = step(s, 1, 0)
        assert o == 1, "first high after reset must be 1"
        s, o = step(s, 1, 0)
        assert o == 1, "second high after reset must be 1"
        rows.append((width, h, width))

with open("timing.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["width", "h", "out_len"])
    w.writerows(rows)

print("gate.py ok, rows:", len(rows))
