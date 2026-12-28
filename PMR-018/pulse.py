import itertools
faults = doubles = full = 0
for w in itertools.product(range(4), repeat=8):
    L, prev_out, eligibility, prev_r, width, okin, okw2, okd = 'L', 'L', False, False, 0, True, True, True
    pulses = []
    for v in w:
        i, r = v & 1, v >> 1
        if r:
            L = 'F' if i else ('W' if r and not prev_r else L)
        else:
            L = ('R' if i == 0 else 'F') if L == 'W' else {'R': 'A' if i else 'R', 'A': 'B' if i else 'L', 'B': 'F' if i else 'L'}.get(L, L)
        if r and not prev_r and not i:
            eligibility = True
        out = 'A' if L in ('A', 'B') else 'B'
        if out == 'A' and prev_out != 'A' and eligibility:
            eligibility, pulses = False, pulses + [0]
        elif out == 'A' and prev_out != 'A':
            okd = okd and False
        if out == 'A':
            pulses[-1] += 1 if pulses else 0
            width += 1
            okin = okin and bool(i and not r)
        else:
            if width > 2:
                okw2 = okw2 and False
            width = 0
        prev_out, prev_r = out, bool(r)
    if width > 2:
        okw2 = False
    assert okin and okw2 and okd
    if L=="F":
        faults += 1
    if len(pulses) > 1:
        doubles += 1
    if 2 in pulses:
        full += 1
assert min(faults,doubles,full)>0
print("waves=65536 final_fault=%d rearmed=%d full_width=%d"%(faults,doubles,full))
