import csv
from itertools import product

GROUP_V = 195.0   # fixed total voltage across each divider string
REF_R = 195.0     # ohms per unit for voltage printout

groups = [
    ([29,30,31,32],[576,576,576,10],0.001),
    ([33,34,35,36],[499,499,499,10],0.001),
    ([37,38,39,40],[442,442,442,10],0.01),
    ([45,46],[220,220],0.01),
    ([47,48],[220,220],0.01),
]

rows = []
for refs, nominals, tol in groups:
    n = len(refs)
    vmax = [0.0]*n   # intact string, worst-case voltage across study resistor
    smax = [0.0]*n   # another resistor shorted to 0, worst-case voltage
    pmax = [0.0]*n   # another resistor shorted to 0, worst-case dissipation

    for signs in product((-1.0, 1.0), repeat=n):
        vals = [nom * (1.0 + s * tol) for nom, s in zip(nominals, signs)]
        total = sum(vals)
        for i in range(n):
            v = GROUP_V * vals[i] / total
            if v > vmax[i]:
                vmax[i] = v
        for k in range(n):          # element k short-circuited
            denom = total - vals[k]
            for i in range(n):
                if i == k:
                    continue
                v = GROUP_V * vals[i] / denom
                p = v * v / vals[i]                 # mW  (V^2 / kohm)
                if v > smax[i]:
                    smax[i] = v
                if p > pmax[i]:
                    pmax[i] = p

    limit = n - 1 if n > 2 else n   # last element of the 3+ element strings is not listed
    for i in range(limit):
        rows.append(('R%d' % refs[i], '%.6f' % vmax[i], '%.6f' % smax[i],
                     '%.6f' % pmax[i]))

with open('B.csv', 'w', newline='') as f:
    w = csv.writer(f)
    w.writerow(['ref', 'normal_V', 'short_V', 'short_mW'])
    w.writerows(rows)
print('rows', len(rows))
for r in rows:
    print(r)
