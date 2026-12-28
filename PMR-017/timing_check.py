import sys, csv

def parse(path):
    rows = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append({k: int(v) for k, v in (p.split("=") for p in line.split())})
    return rows

before = parse(sys.argv[1])
after = parse(sys.argv[2])
assert len(before) == len(after) == 5

gaps = [1, 9, 19, 20, 21]
w = csv.writer(sys.stdout)
w.writerow(["gap_ms", "width_ms", "fault_before", "RUN_before", "fault_after", "RUN_after"])

for g, b, a in zip(gaps, before, after):
    width = 1 + g
    fb = int(g > 20)
    fa = int(width > 2)
    exp_b = {"gap_ms": g, "rise_ms": 35, "sample_ms": 36 + g, "ARM": 0,
             "width_ms": width, "fault": fb, "RUN": 1 - fb}
    exp_a = {"gap_ms": g, "rise_ms": 35, "sample_ms": 36 + g, "ARM": 0,
             "width_ms": width, "fault": fa, "RUN": 1 - fa}
    assert b == exp_b, (b, exp_b)
    assert a == exp_a, (a, exp_a)
    w.writerow([g, width, fb, 1 - fb, fa, 1 - fa])
