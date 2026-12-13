"""Compare one-DRV and three-DRV EVT lots using the C4 BOM and public tariffs."""
from collections import Counter
import csv
from decimal import Decimal as D
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOW, HIGH = ("low", "high")
SHELL = {"X12", "X24"}
BY_DRV = {"X7", "X8", "X9", "X27"}


def read(name):
    with (ROOT / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def priced_parts(drvs, paid_smt, basis, bom, smt):
    installed = Counter()
    bought = Counter()
    for row in bom:
        if row["dnp"] == "True":
            continue
        is_drv = row["board"] == "DRV"
        item = row["mpn"], row["cost_key"]
        installed[item] += drvs if is_drv else 1
        if is_drv and row["mpn"] in smt:
            bought[item] += paid_smt
        else:
            bought[item] += drvs if is_drv else 1

    estimate = {}
    for band in (LOW, HIGH):
        unit_prices = {item: D(basis[item[1]][f"{band}_cny"]) for item in bought}
        first_cash = D(0)
        for item, qty in bought.items():
            pack = int(basis[item[1]]["planning_pack"])
            rounded_qty = ((qty + pack - 1) // pack) * pack
            first_cash += unit_prices[item] * rounded_qty
        estimate[band] = {
            "installed": sum(unit_prices[item]*qty for item, qty in installed.items()),
            "first_cash": first_cash,
        }
    return estimate


def compare():
    bom = read("PCB_BOM.csv")
    basis = {row["key"]: row for row in read("PRICE_BASIS.csv")}
    system = {row["ref"]: row for row in read("SYSTEM_BOM.csv")}
    audit = json.loads((ROOT / "c4/evidence/footprint_lands.json").read_text())["boards"]["DRV"]
    smt = audit["front_smt_counts"]
    smt_pad_count = audit["numbered_front_paste_pads"]
    def value(row, field, band):
        return D(system[row][f"{field}_{band}_cny"])

    results = {}
    for drvs, paid_smt in ((1, 2), (3, 3)):
        part_cost = priced_parts(drvs, paid_smt, basis, bom, smt)
        labor_hours = ((D("2.75"), D("4.5")) if drvs == 1 else (D("3.5"), D("6")))
        scenarios = {}
        for band, extended, rate, hours in ((LOW, 0, D("0.01"), labor_hours[0]),
                                            (HIGH, 5, D("0.10"), labor_hours[1])):
            scale = D(drvs)/3
            pcb_installed = value("X16", "installed", band) * D(drvs+3)/6
            pcb_cash = value("X16", "first", band)
            shell_installed = sum(value(ref, "installed", band) for ref in SHELL)
            shell_cash = sum(value(ref, "first", band) for ref in SHELL)
            other_core = tuple(ref for ref, row in system.items() if row["scope"] == "core"
                               and ref not in {"X16", *SHELL, *BY_DRV})
            # Mixed LV loom X10 retains its full minimum in both scenarios.
            core_system = sum(value(ref, "installed", band) for ref in other_core) + sum(
                value(ref, "installed", band)*scale for ref in BY_DRV)
            core_system_cash = sum(value(ref, "first", band) for ref in other_core)
            # Preserve documented bulk wire/sleeve pack cash. Count keyed housings/
            # terminals as proportional only for consumption, with same first pack.
            core_system_cash += sum(value(ref, "first", band) for ref in BY_DRV)
            core_without_shell = part_cost[band]["installed"] + core_system + pcb_installed
            core_cash_without_shell = part_cost[band]["first_cash"] + core_system_cash + pcb_cash
            smt_service = D(50) + D(20)*extended + paid_smt*max(rate*smt_pad_count, D("2.9"))
            overhead = sum(value(ref, "first", band) for ref in ("X17","X18","X19","X20"))
            # Self assembly can use three different stencils or hand paste. Use
            # three lots here for comparable EVT cash and one-build costing.
            stencil_cash = value("X28", "first", band) * D(3)/4
            stencil_installed = value("X28", "installed", band) * D(3)/4
            components_attributed = core_without_shell + overhead + smt_service
            scenarios[band] = {
                "core_no_shell": core_without_shell, "core_with_shell": core_without_shell+shell_installed,
                "bare_pcb_attributed": pcb_installed, "bare_pcb_first_cash": pcb_cash,
                "drv_smt": smt_service, "drv_smt_stencil": D(0), "hand_assembly_stencil_first_cash": stencil_cash,
                "estimated_first_cash_no_shell": core_cash_without_shell+overhead+smt_service+stencil_cash,
                "estimated_first_cash_with_shell": core_cash_without_shell+overhead+smt_service+stencil_cash+shell_cash,
                "attributed_labor": 40*hours,
                "full_evt_with_labor_no_shell": components_attributed+stencil_installed+40*hours,
                "full_evt_with_labor_with_shell": components_attributed+stencil_installed+40*hours+shell_installed,
                "outer_shell_and_aluminium_front_delta": shell_installed,
                "outer_shell_and_aluminium_front_cash_delta": shell_cash,
                "fee_extension_count_assumed": extended, "fee_per_pad_assumed": rate,
            }
        results[str(drvs)] = {"active_drvs": drvs, "drv_smt_purchased": paid_smt, "cases": scenarios}
    baseline = D("406.885")
    new_core = results["3"]["cases"][LOW]["core_with_shell"]
    historical_total = D(json.loads((ROOT/"evidence/COST_TOTALS.json").read_text())[
        "cny"]["core_led_owned_tubes"][0])
    assert historical_total == new_core, (historical_total, new_core)
    full_self = json.loads((ROOT/"evidence/COST_TOTALS.json").read_text())["cny"]["led_self_complete"]
    return {
        "units": "CNY; planning sensitivities, not order quotations",
        "scope": "Owned nine QS30-1; all PWR/CTRL/PANEL shared. DRV top SMT only; formed Q and connectors installed by hand.",
        "baseline_nine_digit_core": baseline, "cost_change_nine_digit_core_low": new_core-baseline,
        "nine_digit_gap_to_targets": {str(target): new_core-target for target in (350,300,250)},
        "drv_smt_placements_per_board": sum(smt.values()), "drv_smt_numbered_paste_pads_per_board": smt_pad_count,
        "drv_smt_distinct_mpns": len(smt),
        "nine_digit_full_self_reference": dict(zip(
            ("attributed_low", "attributed_high", "first_cash_low", "first_cash_high"), full_self, strict=True)),
        "smt_public_basis": ["https://m.jlc.com/portal/newV2/smt.jsp",
                             "https://www.jlc.com/portal/server_guide_26.html",
                             "https://m.jlc.com/portal/server_guide_51484.html"],
        "scenarios": results,
    }

if __name__ == "__main__":
    print(json.dumps(compare(), default=lambda n: str(n.quantize(D("0.0001"))), indent=2))
