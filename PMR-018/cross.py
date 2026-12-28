import csv

def read(name):
    return list(csv.DictReader(open(name + '.csv', encoding='utf-8-sig')))

def check(lat, paths, pairs):
    assert len(lat) == 100
    for i, r in enumerate(lat, 1):
        g = int(r['gap_ms']); f = int(g > 1)
        assert g == i and int(r['width_ms']) == g + 1
        assert int(r['ARM']) == 0 and int(r['fault']) == f
        assert int(r['RUN']) == 1 - f and int(r['assert_ok']) == 1
    assert len(paths) == 47 and len(pairs) == 39
    P = {(r['板'], frozenset((r['网A'], r['网B']))) for r in paths}
    Q = {(r['板'], frozenset((r['网A'], r['网B']))) for r in pairs}
    assert P == Q and len(P) == 39 and len(Q) == 39
    for r in paths+pairs:
        assert float(r['min_pert'])==min(float(r[k]) for k in ('F_pert','B_pert') if r[k])
        assert r['HOLD']=='HOLD'
    assert all(r['HOLD'] == 'HOLD' for r in pairs)

lat, paths, pairs = read('latency'), read('paths'), read('pairs')
check(lat, paths, pairs)
neg1 = [dict(r) for r in lat]; neg1[19]['RUN'] = '1'
neg2 = [dict(r) for r in pairs]; neg2[0]['min_pert'] = '0'
neg3 = [dict(r) for r in pairs]; neg3[0]['HOLD'] = 'PASS'
for a, b, c in [(neg1, paths, pairs), (lat, paths, neg2), (lat, paths, neg3)]:
    try:
        check(a, b, c); raise SystemExit('负例未触发断言')
    except AssertionError:
        pass
print('PASS')
