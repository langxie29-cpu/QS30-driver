"""Reconstruct installed and first-buy cost without treating assumptions as quotes."""
from collections import defaultdict
import csv
from decimal import Decimal
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    with (ROOT / name).open(newline="") as f:
        return list(csv.DictReader(f))


def main():
    basis = {row["key"]: row for row in read("PRICE_BASIS.csv")}
    parts = defaultdict(lambda: {"quantity": 0, "positions": []})
    for row in read("PCB_BOM.csv"):
        if row["dnp"] == "True":
            continue
        key = row["mpn"], row["cost_key"]
        parts[key]["quantity"] += int(row["system_qty"])
        parts[key]["positions"].append(f'{row["board"]}:{row["ref"]}')

    scopes = defaultdict(lambda: [Decimal(0)] * 4)
    ledger = []

    def record(scope, group, item, key, qty, ordered, values):
        ledger.append((scope, group, item, key, qty, ordered, *values))
        scopes[scope] = [a+b for a,b in zip(scopes[scope], values, strict=True)]

    for (mpn, key), part in sorted(parts.items()):
        price = basis[key]
        quantity = part["quantity"]
        pack = int(price["planning_pack"])
        ordered = ((quantity + pack - 1) // pack) * pack
        lower, upper = map(Decimal, (price["low_cny"], price["high_cny"]))
        record("core", price["category"], mpn, key, quantity, ordered,
               [lower*quantity, upper*quantity, lower*ordered, upper*ordered])

    for row in read("SYSTEM_BOM.csv"):
        record(row["scope"], row["category"], row["make_model"], row["ref"], row["qty"],
               "see source / lot basis",
               [Decimal(row[k]) for k in ("installed_low_cny", "installed_high_cny",
                                          "first_low_cny", "first_high_cny")])

    with (ROOT / "COST_LEDGER.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(("scope", "category", "item", "price_key_or_ref", "installed_qty",
                         "planned_purchase_qty", "installed_low_cny", "installed_high_cny",
                         "first_cash_low_cny", "first_cash_high_cny"))
        writer.writerows(ledger)

    def total(*keys):
        return [sum(scopes[k][i] for k in keys) for i in range(4)]

    core = scopes["core"]
    category_totals = defaultdict(lambda: [Decimal(0)] * 4)
    item_categories = {"Wire harness": "Wire harness", "Bare PCB": "Bare PCB",
                       "Tube sockets": "Tube sockets", "Aluminium front": "Aluminium front",
                       "Optical and insulation": "Insulation and optics", "Insulation": "Insulation and optics",
                       "Enclosure": "Insulation and optics", "Mode keys": "Mode keys", "LED": "LED"}
    for scope, category, _, key, _, _, *values in ledger:
        if scope != "core":
            continue
        group = "Wire harness" if key in {"X7","X8","X9","X10","X11"} else item_categories.get(category, "Electronics")
        category_totals[group] = [a+b for a,b in zip(category_totals[group], values, strict=True)]
    led_bom = basis["amber"]
    removed_led_dots = [Decimal(led_bom["low_cny"])*12, Decimal(led_bom["high_cny"])*12,
                        Decimal(led_bom["low_cny"])*20, Decimal(led_bom["high_cny"])*20]
    neon_core = [a+b-c for a,b,c in zip(core, scopes["neon"], removed_led_dots, strict=True)]
    pcb2 = next(x[6:] for x in ledger if x[3] == "X16")
    four = [a-b+c for a,b,c in zip(core, pcb2, scopes["four_layer"], strict=True)]
    out = {
        "columns": ["installed_low", "installed_high", "first_cash_low", "first_cash_high"],
        "cny": {
            "core_led_owned_tubes": core,
            "core_led_4layer_owned_tubes": four,
            "core_neon_owned_tubes": neon_core,
            "led_self_complete": total("core", "self", "adapter", "logistics", "self_labor"),
            "led_partial_smt_complete": total("core", "partial", "adapter", "logistics", "partial_labor"),
            "led_vendor_complete": total("core", "vendor", "adapter", "logistics"),
            "neon_self_complete": [
                a+b+c-d for a,b,c,d in zip(
                    total("core", "self", "adapter", "logistics", "self_labor"),
                    scopes["neon"], scopes["neon_labor"], removed_led_dots, strict=True)],
        },
        "core_led_breakdown_cny": category_totals,
        "route_scopes_cny": {k: scopes[k] for k in ("adapter", "logistics", "self", "self_labor",
                                                  "partial", "partial_labor", "vendor", "neon", "neon_labor")},
        "engineering_material_targets_cny": {
            str(target): {"led_headroom": Decimal(target)-core[0],
                          "neon_headroom": Decimal(target)-neon_core[0]} for target in (250, 300, 350)},
        "c1_core_installed_low_cny": Decimal("303.970"),
        "delta_vs_c1_core_low_cny": core[0]-Decimal("303.970"),
        "scope": "Planning ranges only, nine owned tubes. Installed complete includes attributed labor; first cash excludes unpaid owner labor.",
    }
    data = json.dumps(out, indent=2, default=str)
    (ROOT / "evidence/COST_TOTALS.json").write_text(data+"\n")
    print(data)


if __name__ == "__main__":
    main()
