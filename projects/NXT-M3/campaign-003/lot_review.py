"""Evaluate catalog quantity tiers, holding fitted part identity constant."""
import argparse
from decimal import Decimal as D
import json
from pathlib import Path
import sys

from cost_research import HERE, PRIVATE, dump, read


def main(legacy):
    sys.path.insert(0, str(legacy / "r15/r15_2"))
    from cost_r15_2 import additional_quote_registry, money, quote_registry

    quotes, _ = quote_registry()
    offers = quotes | additional_quote_registry()
    rows = [row for row in read(PRIVATE / "R45_PURCHASE_GROUPS.csv")
            if row["status"] == "catalog-priced"]
    exceptions, savings = [], []
    for row in rows:
        group = row["group"]
        catalog = offers[group]["catalog"]
        step, original = int(row["order_multiple"]), int(row["ordered"])
        tiers = [(int(r["ladder"]), D(r["productPrice"])) for r in catalog["productPriceList"]
                 if r["currencySymbol"] == "$"]
        quantities = sorted({original, *(((n + step - 1) // step) * step for n, _ in tiers
                                         if original < n <= int(row["stock"]))})
        costs = [(money(qty * max(tier for tier in tiers if tier[0] <= qty)[1] * D("7.20")), qty)
                 for qty in quantities if qty <= int(row["stock"])]
        assert (D(row["known_cash"]), original) in costs
        best_cash, best_qty = min(costs)
        if best_cash < D(row["known_cash"]):
            savings.append(dict(group=group, scenario=row["scenario"], modules=row["modules"],
                                original_order=original, cheaper_order=best_qty,
                                original_cash=row["known_cash"], cheaper_cash=best_cash))
        if row["multiple_basis"] == "assumed MOQ" or not row["observed_order_step"]:
            exceptions.append(group)
    (HERE / "R51_LOT_REVIEW.json").write_text(json.dumps({
        "archived_priced_cases_checked": len(rows), "distinct_purchase_groups_with_unverified_order_step": len(set(exceptions)),
        "improving_tiers": savings,
        "scope": "frozen USD tiers and historical modeled step only",
    }, indent=2, default=str) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-nxt", type=Path, required=True)
    main(parser.parse_args().legacy_nxt.resolve())
