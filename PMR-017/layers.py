import csv, json, os
from shapely.geometry import Point, LineString, box


G = json.load(open("../PMR-016/regression/geometry.json", encoding="utf-8"))
CSV_F = "../PMR-016/INSULATION.csv"

def geom(o):
    x = o; t = x[3].lower(); a, b, c, d = x[4]; r = x[5] or 0
    if t == "line": return LineString([(a, b), (c, d)]), r, False
    if t == "pad" and c != 0 and d != 0: return box(a - c, b - d, a + c, b + d), r, True
    if t == "pad" and (c or d): return LineString([(a - c, b - d), (a + c, b + d)]), r, True
    if c or d: return LineString([(a - c, b - d), (a + c, b + d)]), r, False
    return Point(a, b), r, t=="pad"

def norm(s): return s if s == "FB" else s  # 层字符串原样用于匹配
def layers_of(s): return {"F", "B"} if s.upper() == "FB" else {s.upper()}

def side(obs, wa, wb, L):
    A = [(o[0], *geom(o)) for o in obs if o[1]==wa and L in o[2]]
    B = [(o[0], *geom(o)) for o in obs if o[1]==wb and L in o[2]]
    best = None
    for ia, ga, ra, pa in A:
        for ib, gb, rb, pb in B:
            
            dist = round(ga.distance(gb) - ra - rb, 6)
            pert = round(dist - 0.04 - 0.1 * (int(pa) + int(pb)), 6)
            if best is None or pert < best["pert"]:
                best = {"ids": f"{ia};{ib}", "orig": dist, "pert": pert}
    return best

def fmt(b, key): return "" if b is None else b[key]

rows = list(csv.DictReader(open(CSV_F, encoding="utf-8-sig")))
ok = 0; pairs = 0; out = []
for row in rows:
    board = row["板"]; obs = G[board.lower() if board.lower() in G else board]["copper"]
    wa, wb = row["网A"], row["网B"]
    res = {"F": side(obs, wa, wb, "F"), "B": side(obs, wa, wb, "B")}
    cands = [(k, b) for k, b in res.items() if b is not None]
    cands.sort(key=lambda kv: kv[1]["pert"])
    small_l = cands[0][0] if cands else ""
    small_p = cands[0][1]["pert"] if cands else ""
    reg_l = row["层"].upper()
    reg_v = float(row["新敏感mm"])
    hit = bool(cands) and abs(res[reg_l]["pert"] - reg_v) < 1e-9
    ok += hit; pairs = len(set(x["无向首ID"] for x in rows))
    out.append({
        "ID": row["ID"], "首ID": row["无向首ID"], "板": board, "网A": wa, "网B": wb,
        "F_ids": fmt(res["F"], "ids"), "F_orig": fmt(res["F"], "orig"), "F_pert": fmt(res["F"], "pert"),
        "B_ids": fmt(res["B"], "ids"), "B_orig": fmt(res["B"], "orig"), "B_pert": fmt(res["B"], "pert"),
        "reg_layer": row["层"], "small_layer": small_l, "small_pert": small_p,
        "HOLD": "HOLD" ,
    })

print(f"rows={len(out)} match={ok} pairs={pairs}")
assert len(out)==ok==47 and pairs==39
with open("layers.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
