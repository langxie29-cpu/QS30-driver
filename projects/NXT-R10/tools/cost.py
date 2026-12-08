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
    category = defaultdict(lambda: [Decimal(0)] * 4)
    ledger = []

    def record(scope, group, item, key, qty, ordered, values):
        ledger.append((scope, group, item, key, qty, ordered, *values))
        for mapping, map_key in ((scopes, scope), (category, group)):
            mapping[map_key] = [a+b for a,b in zip(mapping[map_key], values, strict=True)]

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
    pcb2 = next(x[6:] for x in ledger if x[3] == "X16")
    four = [a-b+c for a,b,c in zip(core, pcb2, scopes["four_layer"], strict=True)]
    out = {
        "columns": ["installed_low", "installed_high", "first_cash_low", "first_cash_high"],
        "cny": {
            "core_2L_owned_tubes": core,
            "core_4L_owned_tubes": four,
            "adapter_cord": scopes["adapter"],
            "inbound_logistics": scopes["logistics"],
            "self_assembly_consumables": scopes["self"],
            "vendor_assembly": scopes["vendor"],
            "core_and_self_no_adapter": total("core", "self", "logistics"),
            "complete_self_with_adapter_owned_tubes": total("core", "self", "adapter", "logistics"),
            "complete_vendor_with_adapter_owned_tubes": total("core", "vendor", "adapter", "logistics"),
        },
        "engineering_material_target_margin_cny": {str(target): Decimal(target)-core[0]
                                                 for target in (180, 250, 300, 350)},
        "manual_hours": [4, 7], "manual_time_cny_illustration_at_40_per_hour": [160, 280],
        "tube_replacement_eur_before_shipping": ["119.97", "141.66"],
        "scope": "planning scenarios, no checkout quotes; existing nine working tubes required for zero incremental tube cash",
    }
    data = json.dumps(out, indent=2, default=str)
    (ROOT / "evidence/COST_TOTALS.json").write_text(data+"\n")
    print(data)


if __name__ == "__main__":
    main()
