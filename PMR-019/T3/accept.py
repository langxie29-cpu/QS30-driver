import copy, csv, hashlib, json, os, sys
ROOT = "/work"
C = json.load(open(os.path.join(ROOT, "comparison.json")))
boards = list(C["boards"].keys())
errs = []

def chk(cond, msg):
    if not cond:
        errs.append(msg)

def read_json(p):
    with open(os.path.join(ROOT, p)) as f:
        return json.load(f)

total_matched = 0
rollup = []
for b in boards:
    bd = C["boards"][b]
    cpl = bd.get("cpl_csv", {}).get("identical")
    nx = bd.get("net_xml", {}).get("identical")
    chk(cpl is True, f"{b}: cpl_csv.identical not True")
    chk(nx is True, f"{b}: net_xml.identical not True")
    gm = bd.get("gerber", {}).get("matched", [])
    gd = bd.get("gerber", {}).get("diffs", [])
    chk(isinstance(gm, list) and len(gm) == 10, f"{b}: gerber.matched len {len(gm) if isinstance(gm,list) else 'n/a'} != 10")
    chk(gd == [], f"{b}: gerber.diffs non-empty")
    mv = bd.get("mpn_vs_bom", {}).get("diffs", None)
    chk(mv == [], f"{b}: mpn_vs_bom.diffs not empty")
    mc = bd.get("mpn_vs_bom", {}).get("matched_count", None)
    chk(isinstance(mc, int), f"{b}: matched_count not int")
    if isinstance(mc, int):
        total_matched += mc

    erc = read_json(f"fresh/{b}/erc.json")
    sheets = erc.get("sheets", [])
    chk(isinstance(sheets, list) and len(sheets) > 0, f"{b}: erc sheets missing")
    for i, s in enumerate(sheets):
        v = s.get("violations", None)
        chk(v == [], f"{b}: erc sheet {i} violations non-empty/absent")

    drc = read_json(f"fresh/{b}/drc.json")
    for k in ("violations", "unconnected_items", "schematic_parity"):
        chk(drc.get(k) == [], f"{b}: drc.{k} non-empty/absent")

    isl = read_json("PMR-018/islands.json")
    chk(isinstance(isl.get(b), dict), f"PMR-018/islands.json missing board {b}")
    chk(isl.get(b, {}).get("diffs") == [], f"PMR-018/islands.json diffs non-empty/absent")

    gold_dir = os.path.join(ROOT, "golden", b, "gerber")
    summary = read_json("PMR-017/checks/summary.json")
    ref = summary.get(b, {}).get("gerber", {})
    files = sorted(os.listdir(gold_dir))
    chk(len(files) > 0, f"{b}: no gerber files in golden")
    gok = True
    for fn in files:
        p = os.path.join(gold_dir, fn)
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        exp = ref.get(fn)
        if exp != h:
            gok = False
            errs.append(f"{b}: gerber sha256 mismatch {fn}")
    rollup.append({
        "board": b,
        "cpl_csv_identical": cpl,
        "net_xml_identical": nx,
        "gerber_matched": len(gm) if isinstance(gm, list) else -1,
        "gerber_diffs_empty": gd == [],
        "mpn_vs_bom_diffs_empty": mv == [],
        "matched_count": mc,
        "erc_violations_empty": all(s.get("violations") == [] for s in sheets),
        "drc_violations_empty": drc.get("violations") == [],
        "drc_unconnected_empty": drc.get("unconnected_items") == [],
        "drc_parity_empty": drc.get("schematic_parity") == [],
        "gerber_sha256_ok": gok,
    })

chk(total_matched == 519, f"matched_count total {total_matched} != 519")

holes = read_json("PMR-018/holes.json")
holes_total = 0
for b in boards:
    hc = holes.get(b, {}).get("count") if isinstance(holes.get(b), dict) else None
    chk(isinstance(hc, int), f"PMR-018/holes.json {b}.count not int")
    if isinstance(hc, int):
        holes_total += hc
chk(holes_total == 1149, f"PMR-018/holes.json count {holes_total} != 1149")

islands = read_json("PMR-018/islands.json")
islands_diffs_empty = all(islands.get(b, {}).get("diffs") == [] for b in boards)
holes_ok = holes_total == 1149

out = os.path.join(ROOT, "rollup.csv")
cols = ["board","cpl_csv_identical","net_xml_identical","gerber_matched","gerber_diffs_empty",
        "mpn_vs_bom_diffs_empty","matched_count","erc_violations_empty","drc_violations_empty",
        "drc_unconnected_empty","drc_parity_empty","gerber_sha256_ok"]
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rollup:
        w.writerow(r)

if errs:
    print("FAIL:")
    for e in errs:
        print(" -", e)
    sys.exit(1)

# Negative test: deep copy and flip one board's cpl_csv.identical -> checker must reject
mut = copy.deepcopy(C)
mut["boards"][boards[0]]["cpl_csv"]["identical"] = False

def run_checks(data):
    e = []
    for b in data["boards"]:
        bd = data["boards"][b]
        if bd.get("cpl_csv", {}).get("identical") is not True:
            e.append(f"{b}: cpl_csv.identical not True")
        if bd.get("net_xml", {}).get("identical") is not True:
            e.append(f"{b}: net_xml.identical not True")
        gm = bd.get("gerber", {}).get("matched", [])
        if not (isinstance(gm, list) and len(gm) == 10):
            e.append(f"{b}: gerber.matched len != 10")
        if bd.get("gerber", {}).get("diffs", []) != []:
            e.append(f"{b}: gerber.diffs non-empty")
        if bd.get("mpn_vs_bom", {}).get("diffs", None) != []:
            e.append(f"{b}: mpn_vs_bom.diffs not empty")
    if sum(x.get("mpn_vs_bom", {}).get("matched_count", 0) for x in data["boards"].values()) != 519:
        e.append("matched_count total != 519")
    return e

assert run_checks(C) == [], "baseline should pass"
assert run_checks(mut) != [], "mutated copy must be rejected"
assert any("cpl_csv.identical" in x for x in run_checks(mut)), "mutation not detected on cpl_csv"

print("PASS")
print("rollup:", out)
print("total matched_count:", total_matched, "| holes count:", holes_total)
print("negative test: mutated deep copy rejected as expected")
