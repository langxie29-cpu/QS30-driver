import csv, math

C = 3.008
V_upper = 192.9
V_common = 173.8

rows = []
for P in [25, 35]:
    for V in [198, 200]:
        for route, E in [("A", 1150.4196), ("B", 732.2436)]:
            e_uJ = 0.5 * C * (V**2 - V_upper**2)
            tail_max_uJ = e_uJ - P * 30
            margin_uJ = tail_max_uJ - E
            delay_max_us = (e_uJ - E) / P
            peak_V = math.sqrt(V_upper**2 + 2 * (P * 30 + E) / C)
            common_us = 0.5 * C * (V**2 - V_common**2) / P
            assert peak_V > 192.9 and peak_V < 198, (P, V, route, peak_V)
            if P == 25 and V == 200:
                assert 580 < common_us < 600, common_us
            rows.append({
                "P_W": P, "Vlim_V": V, "route": route, "Etail_uJ": E,
                "e_uJ": e_uJ, "tail_max_uJ": tail_max_uJ, "margin_uJ": margin_uJ,
                "delay_max_us": delay_max_us, "peak_V": peak_V, "common_us": common_us,
            })

assert len(rows) == 8

cols = ["P_W", "Vlim_V", "route", "Etail_uJ", "e_uJ", "tail_max_uJ", "margin_uJ", "delay_max_us", "peak_V", "common_us"]
with open("energy.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow(r)