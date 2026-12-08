"""Replay CHANGE-002 from its complete local inputs and allocate its headless costs."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal as D
import hashlib
from html import escape
import json
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

HERE = Path(__file__).resolve().parent
PUBLIC = HERE.parent
PRIVATE = HERE / ".private"

EXTRA = {
    "Bare display PCB": ("A", "PCB"),
    "Snubber reserve": ("A", "HV conversion"),
    "Local status indicator and attachment": ("A", "Local interface"),
    "Local switch protection reserve incl. unallocated legacy margin": ("A", "Local interface"),
    "Tube wiring and jack/pins mating kit": ("B", "Tube seats and contacts"),
    "Enclosure and mounts": ("B", "Enclosure and insulation"),
    "STOP, ARM switches and terminations": ("B", "Independent protection"),
    "User buttons and pigtail": ("B", "Local interface"),
    "5V source/cables": ("C", "External supply and cables"),
}
RENAME = {
    "HV protection and discharge": "Independent protection",
    "OLED and human interface": "Local interface",
    "Sockets, harness and mechanical": "Tube seats and contacts",
}
SCENARIOS = {"R14.7_control": "R14.7_headless", "S1_local": "A_minimum_ECO"}
CENT = D(".01")


def read(path):
    with path.open(newline="", encoding="utf-8-sig") as source:
        return list(csv.DictReader(source))


def dump(path, rows):
    keys = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", newline="", encoding="utf-8") as sink:
        writer = csv.DictWriter(sink, fieldnames=keys, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def total(rows, key):
    return sum((D(row.get(key) or 0) for row in rows), D(0))


def cash_fields(rows):
    known = total(rows, "installed")
    cash = total(rows, "known_cash")
    low, high = [total(rows, "reserve_" + edge) for edge in ("low", "high")]
    extra_low, extra_high = [total(rows, "extra_cash_" + edge) for edge in ("low", "high")]
    return dict(known_installed=known, planned_installed_low=known + low,
                planned_installed_high=known + high, known_purchase_cash=cash,
                planned_cash_low=cash + low + extra_low, planned_cash_high=cash + high + extra_high,
                known_groups=sum(row["status"] == "catalog-priced" for row in rows),
                unquoted_groups=sum(row["status"] != "catalog-priced" for row in rows))


def split(amount, labels):
    """Allocate group-level rounded cents once without losing any cents."""
    sign = -1 if amount < 0 else 1
    per_item, remainder = divmod(int(abs(amount) * 100), len(labels))
    return [sign * (per_item + (i < remainder)) * CENT for i in range(len(labels))]


def identify(part):
    if part["category"] == "Sockets, harness and mechanical":
        return "B", "Tube seats and contacts"
    return "A", RENAME.get(part["category"], part["category"])


def purchase_groups(local, topology, count, refs, quotes, extra_quotes, historic):
    if count == 3:
        return next(rows for name, rows in historic.items() if name == topology)
    groups = []
    for source in historic[topology]:
        row = dict(source)
        if row["scope"] == "on_board":
            names = [value.split(":")[0] for value in row["refs_with_qty"].split()]
            qty = len(names) * count
            for key in ("installed", "known_cash", "reserve_low", "reserve_high", "ordered", "overbuy",
                        "unit_cny", "unit_usd", "moq", "stock", "order_multiple", "tier_qty"):
                row[key] = ""
            row.update(installed_qty=qty, refs_with_qty=" ".join(f"{ref}:{count}" for ref in names))
            key, mpn = row["group"], row["mpn"]
            quote, reason = local.unit_quote(quotes, key, mpn, qty)
            if not quote and key in extra_quotes:
                quote, reason = local.unit_quote(extra_quotes, key, mpn, qty)
            row["status"] = reason
            if quote:
                row.update(quote, installed=local.money(quote["unit_cny"] * qty),
                           known_cash=local.money(quote["unit_cny"] * quote["ordered"]))
            else:
                for edge in ("low", "high"):
                    row["reserve_" + edge] = sum(
                        max(CENT, local.money(D(refs[name]["allowance_" + edge + "_per_ref"]) * count))
                        for name in names)
        elif row["group"] not in ("Enclosure and mounts", "Local status indicator and attachment"):
            row["installed_qty"] = int(row["installed_qty"]) * count // 3
            for key in ("reserve_low", "reserve_high"):
                row[key] = D(row[key] or 0) * count / 3
            if row["group"] == "Bare display PCB":
                for edge in ("low", "high"):
                    row["extra_cash_" + edge] = row["reserve_" + edge] * (5 - count) / count
        else:
            row["installed_qty"] = count if row["group"] == "Local status indicator and attachment" else 1
        groups.append(row)
    return groups


def run(legacy):
    change = legacy / "r9/change-002"
    r15 = legacy / "r15/r15_2"
    sys.path.insert(0, str(r15))
    import cost_r15_2 as local

    quotes, options = local.quote_registry()
    extra_quotes = local.additional_quote_registry()
    quote_index = quotes | extra_quotes
    compiled, _ = local.material_refs(quotes, options)
    refs = {row["ref"]: row for row in read(r15 / "BOM_FUNCTION_ASSIGNMENTS.csv")}
    assert {r["ref"] for r in compiled} == {key for key, row in refs.items() if row["category"]}
    original = {ref: row for row in local.baseline_rows() for ref in row["A"].split()}
    net = ET.parse(PUBLIC / "r14_7/evidence/netlist.xml")
    components = {r.attrib["ref"]: r for r in net.findall("components/comp")}
    matrix = {row["ref"]: row for row in read(change / "evidence/DNP_MATRIX.csv")}
    assert len(matrix) == 16
    assert set(original) <= components.keys()
    history = read(change / "evidence/COST_PURCHASE_GROUPS.csv")
    results = json.loads((change / "evidence/COST_RESULTS.json").read_text())
    historic = {key: [row for row in history if row["topology"] == key and row["case"] == "C"]
                for key in SCENARIOS}
    pareto, summaries, detail, groups_full = [], [], [], []
    audit = {"unassigned_mpn": [], "blank_historical_mpn_recovered": [], "potential_overlap": [],
             "moq_observations": Counter(), "native_dnp_in_full_intent": [], "unknown_manufacturer": []}
    public_groups = []
    for topology, label in SCENARIOS.items():
        for count in (1, 3):
            groups = purchase_groups(local, topology, count, refs, quotes, extra_quotes, historic)
            used = set()
            sub = defaultdict(list)
            by_scope = defaultdict(list)
            for row in groups:
                name = row["group"]
                observed = quote_index.get(name, {})
                cat = observed.get("catalog", {})
                mpn = row.get("mpn") or cat.get("productModel", "")
                supplier_order_step = cat.get("productBuyNumber")
                factory_pack = cat.get("minPacketNumber")
                if count == 3 and row["status"] == "catalog-priced":
                    if not row["mpn"] and mpn:
                        audit["blank_historical_mpn_recovered"].append([label, name, mpn])
                    audit["moq_observations"]["catalog_groups"] += 1
                    if supplier_order_step is not None:
                        audit["moq_observations"]["order_step_present"] += 1
                        if str(supplier_order_step) != str(row["order_multiple"]):
                            audit["moq_observations"]["order_step_differs_from_model"] += 1
                    if row["unit_usd"]:
                        assert D(row["unit_usd"]) * D("7.2") == D(row["unit_cny"])
                    assert int(row["stock"]) >= int(row["ordered"]) >= int(row["installed_qty"])
                names = [value.split(":")[0] for value in row["refs_with_qty"].split()]
                if names:
                    assert not used.intersection(names) and len(names) == len(set(names))
                    used.update(names)
                    baskets = {identify(refs[ref])[0] for ref in names}
                    assert len(baskets) == 1
                    basket = baskets.pop()
                else:
                    basket = EXTRA[name][0]
                by_scope[basket].append(row)
                groups_full.append(dict(row, scenario=label, modules=count, basket=basket,
                                        restored_mpn=mpn, observed_order_step=supplier_order_step,
                                        factory_pack_qty=factory_pack,
                                        provenance="historical catalogue snapshot or planning reserve"))
                if count == 3 and label == "R14.7_headless" and row["status"] == "catalog-priced":
                    public_groups.append(dict(group=name, mpn=mpn, basket=basket, qty=row["installed_qty"],
                                              ordered=row["ordered"], installed=row["installed"],
                                              known_cash=row["known_cash"], source=row["source"],
                                              date=row["date"], refs=" ".join(names)))
                if not names:
                    sub[EXTRA[name][1]].append(row)
                    if count == 3:
                        detail.append(dict(row, scenario=label, ref=name, modules=count, basket=basket,
                                           quantity_per_board="shared" if name == "Enclosure and mounts"
                                           else int(row["installed_qty"]) // count))
                    continue
                allocations = {}
                for key in ("installed", "known_cash", "reserve_low", "reserve_high"):
                    allocations[key] = split(D(row[key] or 0), names)
                for i, ref in enumerate(names):
                    part = original[ref]
                    _, category = identify(refs[ref])
                    allocated = {key: values[i] for key, values in allocations.items()}
                    sub[category].append(allocated | {"status": row["status"]})
                    if count == 3:
                        if not mpn:
                            audit["unassigned_mpn"].append([label, ref, name])
                        if refs[ref]["dnp"] == "True" and label == "R14.7_headless":
                            audit["native_dnp_in_full_intent"].append(ref)
                        manufacturer = ("Vishay" if name in {"C2124938", "C2077706", "C844248"}
                                        else part.get("F") or "UNKNOWN")
                        if manufacturer == "UNKNOWN" and label == "R14.7_headless":
                            audit["unknown_manufacturer"].append([ref, mpn])
                        detail.append(dict(row, scenario=label, ref=ref, modules=count, basket=basket,
                                           subsystem=category, quantity_per_board=1, quantity_nine=count,
                                           original_mpn=part.get("E", ""), restored_mpn=mpn, manufacturer=manufacturer,
                                           package=components[ref].findtext("footprint"), native_dnp=refs[ref]["dnp"],
                                           research_population="FULL_REQUIRED_INTENT",
                                           observed_order_step=supplier_order_step, factory_pack_qty=factory_pack,
                                           ordered_model_lots=(int(row["ordered"]) // int(row["order_multiple"])
                                                               if row["order_multiple"] else ""),
                                           group_values_repeated="use group ledger for sums", **{
                                               "allocated_" + key: value for key, value in allocated.items()}))
            expected = set(original) - matrix.keys()
            assert used == expected, (used - expected, expected - used)
            if count == 3:
                for ref in sorted(matrix):
                    part = original.get(ref, {})
                    detail.append(dict(scenario=label, ref=ref, modules=count, basket="A",
                                       original_mpn=part.get("E", "") or refs[ref]["schematic_mpn"],
                                       manufacturer=part.get("F", ""), package=components[ref].findtext("footprint"),
                                       subsystem="OLED-specific", quantity_per_board=0, quantity_nine=0,
                                       native_dnp=refs[ref]["dnp"], research_population="CHANGE_002_DNP",
                                       provenance="CHANGE-002/DNP_MATRIX.csv"))
                for ref in ("J5", "D14", "R508", "R86", "C48"):
                    detail.append(dict(scenario=label, ref=ref, modules=count, basket="A",
                                       original_mpn=refs[ref]["schematic_mpn"],
                                       package=components[ref].findtext("footprint"), research_population="RESERVE",
                                       native_dnp=refs[ref]["dnp"], provenance="R15.2/BOM_FUNCTION_ASSIGNMENTS.csv"))
            all_rows = []
            for basket in "ABC":
                all_rows.extend(by_scope[basket])
                data = cash_fields(all_rows)
                if basket == "C":
                    data.update(planned_cash_low=data["planned_cash_low"] + 14,
                                planned_cash_high=data["planned_cash_high"] + 105)
                summaries.append(dict(scenario=label, modules=count, basket=basket, **data,
                                      landed_checkout="", population="historical full intent with CHANGE-002 DNP"))
            assert total(all_rows, "installed") == sum(total(rows, "installed") for rows in sub.values())
            if count == 3:
                expected_totals = results[topology]["C"]
                recomputed = cash_fields(groups)
                for key, value in (
                    ("known_installed", expected_totals["known_material_cny"]),
                    ("known_purchase_cash", expected_totals["known_first_cash_cny"]),
                    ("planned_installed_low", expected_totals["installed_planning_cny"][0]),
                    ("planned_installed_high", expected_totals["installed_planning_cny"][1]),
                    ("planned_cash_low", expected_totals["first_material_cash_planning_cny"][0]),
                    ("planned_cash_high", expected_totals["first_material_cash_planning_cny"][1]),
                ):
                    assert recomputed[key] == D(value), (key, recomputed[key], value)
                cumulative = D(0)
                ranked = sorted(sub.items(), key=lambda v: (-total(v[1], "installed"), v[0]))
                for rank, (category, entries) in enumerate(ranked, 1):
                    figures = cash_fields(entries)
                    cumulative += figures["known_installed"]
                    pareto.append(dict(scenario=label, level="subsystem", rank=rank, name=category,
                                       **{k: v for k, v in figures.items() if not k.endswith("_groups")},
                                       cumulative_pct=(100 * cumulative / recomputed["known_installed"]).quantize(CENT),
                                       note="cents allocated across shared refs; unpriced reserves included in planning"))
    public_groups.sort(key=lambda row: (-D(row["installed"]), row["group"]))
    accumulated = D(0)
    for i, row in enumerate(public_groups, 1):
        accumulated += D(row["installed"])
        pareto.append(dict(scenario="R14.7_headless", level="purchase_group", rank=i, name=row["group"],
                           mpn=row["mpn"], qty=row["qty"], ordered=row["ordered"], refs=row["refs"],
                           known_installed=row["installed"], known_purchase_cash=row["known_cash"],
                           cumulative_pct=(100 * accumulated / D("947.62")).quantize(CENT),
                           source=row["source"], observed_at=row["date"]))
    assert accumulated == D("947.62")
    audit["potential_overlap"] = [
        "R21/R22 are DNP but are bundled with R508/D14 reserve; retained pending partition.",
        "R86/C48 are outside quoted motherboard BOM; their reserve is carried once.",
        "J5 body/buttons and STOP/ARM off-board terminations may overlap connector kits; scope and SKU open.",
        "Historic one shared enclosure could require three independent enclosures; preserve the anchor and model separately.",
        "Native HV DNP marks prototype hold; headless full-intent ledger prices their future fitted function.",
    ]
    PRIVATE.mkdir(mode=0o700, exist_ok=True)
    dump(PRIVATE / "R45_REFERENCE_LEDGER.csv", detail)
    dump(PRIVATE / "R45_PURCHASE_GROUPS.csv", groups_full)
    dump(HERE / "COST_PARETO.csv", pareto)
    for scenario in ("B_compact_direct", "C_local_flyback"):
        for count in (1, 3):
            for basket in "ABC":
                summaries.append(dict(scenario=scenario, modules=count, basket=basket,
                                      population="unpriced full-intent design research"))
    dump(HERE / "COST_COMPARISON.csv", summaries)
    (HERE / "R45_AUDIT.json").write_text(json.dumps(audit, indent=2) + "\n")
    plot_pareto(public_groups)
    manifests = {
        "CHANGE-002 purchase groups": change / "evidence/COST_PURCHASE_GROUPS.csv",
        "CHANGE-002 totals": change / "evidence/COST_RESULTS.json",
        "CHANGE-002 DNP": change / "evidence/DNP_MATRIX.csv",
        "R14.7 netlist": PUBLIC / "r14_7/evidence/netlist.xml",
        "R14.7 costing workbook": local.BASELINE / "BOM_R14_7.xlsx",
        "R15.2 functional assignments": r15 / "BOM_FUNCTION_ASSIGNMENTS.csv",
        "R15.2 frozen offers": r15 / "evidence/quotes/LCSC_R15_2.json",
        "R15.2 independent supplier offers": r15 / "evidence/quotes/OTHER_SUPPLIERS_R15_2.csv",
    }
    (HERE / "SOURCE_MANIFEST.json").write_text(json.dumps(
        {key: {"filename": file.name, "sha256": hashlib.sha256(file.read_bytes()).hexdigest()}
         for key, file in manifests.items()}, indent=2) + "\n")


def plot_pareto(rows):
    total_cost = sum(float(r["installed"]) for r in rows)
    shown = rows[:20] + [{"mpn": f"Other {len(rows) - 20}", "installed": sum(float(r["installed"]) for r in rows[20:])}]
    labels, bars, points = [], [], []
    running = 0
    for i, row in enumerate(shown):
        y = 76 + 23 * i
        cost = float(row["installed"])
        bar = 3.4 * cost
        running += cost
        labels.append(f'<text x="15" y="{y + 13}">{escape(row["mpn"])}</text>')
        bars.append(f'<rect x="224" y="{y}" width="{bar:.1f}" height="15"/>')
        labels.append(f'<text x="{232 + bar:.1f}" y="{y + 13}">{cost:.2f}</text>')
        points.append(f"{224 + 6 * running * 100 / total_cost:.1f},{y + 7}")
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="875" height="594" viewBox="0 0 875 594">'
           '<rect width="875" height="594" fill="white"/>'
           '<g font-family="sans-serif" fill="#14263b" font-size="13">'
           '<text x="15" y="27" font-size="19">R14.7 headless · 3 boards · known historical CNY</text>'
           '<text x="15" y="52">Installed cost per group</text>'
           '<text x="700" y="52" fill="#b04820">Cumulative share (0–100%)</text>'
           + "".join(labels) + '</g><g fill="#8bb9dc">' + "".join(bars)
           + '</g><polyline fill="none" stroke="#b04820" stroke-width="2" points="'
           + " ".join(points) + '"/></svg>\n')
    (HERE / "COST_PARETO.svg").write_text(svg)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-nxt", required=True, type=Path)
    run(parser.parse_args().legacy_nxt.resolve())
