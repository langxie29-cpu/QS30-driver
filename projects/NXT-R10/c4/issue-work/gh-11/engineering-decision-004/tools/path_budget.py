import csv, sys
rows = list(csv.DictReader(open(sys.argv[1], encoding='utf-8-sig')))
assert len(rows) == 89, len(rows)
f = lambda v: f"{v:.5f}"
out = []
for r in rows:
    rule = r['rule']
    c = float(r['copper_mm'])
    row = {'id': r['id'], 'rule': rule, 'copper_mm': f(c)}
    row['etch_mm'] = f(c - 0.040)
    for n in (0, 50, 100, 200):
        row[f'solder{n}_mm'] = f(c - 0.040 - 2.0 * n / 1000.0)
    row['bare_target_delta_mm'] = f(c - 1.50)
    row['coated_target_delta_mm'] = 'NA' if rule == 'VH' else f(c - 0.60)
    row['decision'] = 'HOLD'
    out.append(row)
cols = ['id','rule','copper_mm','etch_mm','solder0_mm','solder50_mm','solder100_mm','solder200_mm',
        'bare_target_delta_mm','coated_target_delta_mm','decision']
with open('PATH-BUDGET.csv', 'w', encoding='utf-8-sig', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=cols,lineterminator="\n")
    w.writeheader()
    w.writerows(out)
assert len(out) == 89
print('rows', len(out))
