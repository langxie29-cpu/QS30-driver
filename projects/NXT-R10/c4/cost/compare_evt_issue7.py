"""Compare first-purchase and installed cost for the nine-tube C4 candidate."""
import argparse
from collections import Counter
import csv
from dataclasses import dataclass, replace
from decimal import Decimal as D
import json
from pathlib import Path

from compare_evt import HIGH, LOW, ROOT, compare as historical, read

OUT = ROOT / "c4/evidence"
DRV_ACTIVE, PWR_ACTIVE, ACTIVE_TUBES = 3, 1, 9
CATHODES = {f"Q{i}" for i in range(2, 32)}
SOCKET_QTY, SOCKET_UNIT, SOCKET_FREIGHT = 10, D("3"), D("5")
NEW_CASES = ("drv_3_5_smt", "pwr_top_smt", "pwr_max_smt")


@dataclass(frozen=True)
class Inputs:
    drv_paid: int = 5
    pwr_moq: int = 2
    bare_board_moq: int = 5
    cathode_mpn: str = "Jingdao MMBTA42 (conditional)"
    cathode_footprint: str = "Issue7:Jingdao_MMBTA42_nominal"
    cathode_low: D = D("0.18")
    cathode_high: D = D("0.90")
    cathode_pack: int = 10
    pwr_bom: Path | None = None

    def validate(self):
        if self.drv_paid < DRV_ACTIVE or self.pwr_moq < PWR_ACTIVE or self.bare_board_moq < 1:
            raise ValueError("Paid quantities cannot fall below the active quantities")
        if self.cathode_pack < 1 or not (0 <= self.cathode_low <= self.cathode_high):
            raise ValueError("Cathode prices and pack must be valid")


def quantity(qty, pack):
    return ((qty + pack - 1) // pack) * pack


def candidate_bom(inputs):
    original = read("PCB_BOM.csv")
    replacements = {}
    if inputs.pwr_bom:
        with inputs.pwr_bom.open(newline="") as src:
            rows = list(csv.DictReader(src))
        replacements = {r["ref"]: r for r in rows}
        valid_refs = {r["ref"] for r in original if r["board"] == "PWR"}
        if len(rows) != len(replacements) or not replacements.keys() <= valid_refs or any(
            set(r) != {"ref", "mpn", "footprint", "cost_key"} or not all(r.values()) for r in rows
        ):
            raise ValueError("PWR scenario overrides require unique PWR ref, MPN, footprint and price key")
    result = []
    found = set()
    for row in original:
        if row["board"] == "DRV" and row["ref"] in CATHODES:
            if row["mpn"] != "MPSA42G" or row["dnp"] != "False":
                raise ValueError(f"Unexpected historical cathode assignment {row['ref']}")
            found.add(row["ref"])
            row = dict(row, mpn=inputs.cathode_mpn, footprint=inputs.cathode_footprint,
                       cost_key="issue7_cathode")
        elif row["board"] == "PWR" and row["ref"] in replacements:
            row = row | replacements[row["ref"]]
        result.append(row)
    if found != CATHODES:
        raise ValueError("C4 cathode population changed")
    return result


def top_smt(bom, footprint_lands, board):
    placements = Counter()
    pads = stencil_openings = 0
    for row in bom:
        if row["board"] != board or row["dnp"] == "True":
            continue
        lands = footprint_lands[row["footprint"]]["pads"]
        paste = [p for p in lands if p["front_paste"]]
        if any(p["back_paste"] for p in lands):
            raise ValueError(f"Backside paste requires an explicit assembly case: {board} {row['ref']}")
        if paste:
            placements[row["mpn"]] += 1
            pads += sum(bool(p["number"]) for p in paste)
            stencil_openings += len(paste)
    return {"placements":sum(placements.values()),"numbered_pads":pads,
            "stencil_openings":stencil_openings,"unique_mpns":len(placements)}


def board_parts(bom, basis, paid, band):
    active = {"DRV":DRV_ACTIVE,"PWR":PWR_ACTIVE,"CTRL":1,"PANEL":1}
    installed, needed = Counter(), Counter()
    price_keys = {}
    for row in bom:
        if row["dnp"] == "True" or row["cost_key"] == "socket":
            continue
        mpn, key, board = row["mpn"], row["cost_key"], row["board"]
        if price_keys.setdefault(mpn,key) != key:
            raise ValueError(f"Multiple price keys for {mpn}")
        installed[mpn] += active[board]
        needed[mpn] += paid[board]

    result = {"installed":D(0),"spares":D(0),"pack_remainder":D(0),"first_cash":D(0)}
    order = []
    for mpn, count in sorted(needed.items()):
        price = basis[price_keys[mpn]]
        unit = D(price[f"{band}_cny"])
        billed = quantity(count,int(price["planning_pack"]))
        result["installed"] += installed[mpn] * unit
        result["spares"] += (count-installed[mpn]) * unit
        result["pack_remainder"] += (billed-count) * unit
        result["first_cash"] += billed * unit
        order.append({"mpn":mpn,"installed":installed[mpn],"populated":count,
                      "paid":billed,"unit_estimate_cny":unit})
    return result, order


def service(pads, paid, band, inspection=False):
    rate = D("0.01" if band == LOW else "0.10")
    return {"setup":D(50),"feeder":D(0 if band == LOW else 100),
            "paste_pad_service":paid * max(rate*pads,D("2.90")),"vendor_stencil":D(0),
            "inspection":paid * D(5 if band == LOW else 20) if inspection else D(0)}


def project_case(name, band, inputs, bom, basis, system, drv, pwr):
    def system_cost(ref, usage="first"):
        return D(system[ref][f"{usage}_{band}_cny"])

    outsourced = name != "drv_3_5_smt"
    pwr_paid = inputs.pwr_moq if outsourced else PWR_ACTIVE
    paid = {"DRV":inputs.drv_paid,"PWR":pwr_paid,"CTRL":1,"PANEL":1}
    parts, order = board_parts(bom,basis,paid,band)
    socket_parts = SOCKET_UNIT * ACTIVE_TUBES
    installed_freight = SOCKET_FREIGHT * ACTIVE_TUBES / SOCKET_QTY
    sockets_installed = socket_parts + installed_freight
    sockets_cash = SOCKET_UNIT * SOCKET_QTY + SOCKET_FREIGHT
    core_refs = [ref for ref,row in system.items() if row["scope"]=="core" and ref not in {"X16","X27"}]
    # X16 describes four bare-board lots of five at the old size assumption.
    bare_paid = sum(quantity(n,inputs.bare_board_moq) for n in paid.values())
    bare_each = system_cost("X16") / 20
    bare_cash = bare_each * bare_paid
    bare_installed = bare_each * (DRV_ACTIVE+PWR_ACTIVE+2)
    drv_service = service(drv["numbered_pads"],inputs.drv_paid,band)
    pwr_service = service(pwr["numbered_pads"],pwr_paid,band,inspection=True) if outsourced else {}
    hand_stencil = system_cost("X28") * (2 if outsourced else 3) / 4
    rework = D(10 if band == LOW else 35) + D(2 if band == LOW else 8) * (inputs.drv_paid-3+pwr_paid-1)
    manual_hours = D(("2.75" if outsourced else "3.50") if band == LOW else ("4.50" if outsourced else "6.00"))
    fees = {"board_components":parts["first_cash"],"bare_pcb":bare_cash,"sockets_and_socket_freight":sockets_cash,
            "other_core_system_parts":sum(system_cost(ref) for ref in core_refs),
            "drv_smt":sum(drv_service.values()),"pwr_smt":sum(pwr_service.values()),
            "self_stencil":hand_stencil,"adapter_and_cord":system_cost("X17")+system_cost("X18"),
            "inbound_freight_excluding_socket_parcel":system_cost("X19"),"consumables":system_cost("X20"),
            "rework_reserve":rework}
    first = sum(fees.values())
    core_installed = parts["installed"]+sockets_installed+bare_installed+sum(system_cost(r,"installed") for r in core_refs)
    gaps = ["Cathode price, stock, landed pack and electrical qualification",
            "Socket quote, fit and insulation qualification", "PCB area, slots, stackup and separate shape lots",
            "Feeder rates, SMT MOQ, losses, rework and freight", "Fixture/qualification and specialist test quote excluded"]
    if outsourced:
        gaps.append("Paid PWR MOQ and exposed-pad process/inspection quotation")
    if name == "pwr_max_smt":
        gaps.append("Maximum-compatible case retains existing electrical parts until independently supported replacements are configured")
    return {
        "drv_active":DRV_ACTIVE,"drv_paid":inputs.drv_paid,"drv_spares":inputs.drv_paid-DRV_ACTIVE,
        "tubes_active":ACTIVE_TUBES,"harness_conductors":99,
        "drv_cathode_smt_placements_paid":len(CATHODES)*inputs.drv_paid,
        "drv_placements_per_board":drv["placements"],"drv_paste_pads_per_board":drv["numbered_pads"],
        "drv_stencil_openings_per_board":drv["stencil_openings"],"drv_smts_unique_mpns":drv["unique_mpns"],
        "pwr_active":PWR_ACTIVE,"pwr_paid":pwr_paid,"pwr_placements_per_board":pwr["placements"],
        "pwr_paste_pads_per_board":pwr["numbered_pads"],"pwr_stencil_openings_per_board":pwr["stencil_openings"],
        "pwr_smts_unique_mpns":pwr["unique_mpns"],"pwr_outsourced":outsourced,
        "sockets_first_cash":sockets_cash,"sockets_installed_parts":socket_parts,
        "sockets_spare_part":SOCKET_UNIT,"sockets_freight":SOCKET_FREIGHT,
        "sockets_installed_freight_allocation":installed_freight,
        "sockets_spare_freight_allocation":SOCKET_FREIGHT-installed_freight,
        "harness_installed_cash_equivalent":system_cost("X9","installed"),"harness_first_cash":system_cost("X9"),
        "installed_core_with_shell":core_installed,"first_cash_with_shell":first,
        "installed_core_no_shell":core_installed-sum(system_cost(ref,"installed") for ref in ("X12","X24")),
        "first_cash_no_shell":first-sum(system_cost(ref) for ref in ("X12","X24")),
        "project_budget_gap":first-1000,"core_target_gap":core_installed-350,
        "first_cash_itemization":fees,"drv_assembly_itemization":drv_service,"pwr_assembly_itemization":pwr_service,
        "spare_parts_cash":parts["spares"],"pack_remainder_cash":parts["pack_remainder"],
        "installed_board_components":parts["installed"],"bare_pcb_paid_count":bare_paid,
        "manual_hours_non_cash":manual_hours,"manual_labor_non_cash":40*manual_hours,
        "parts_order":order,"quote_gaps":gaps,
    }


def calculate(inputs=Inputs()):
    inputs.validate()
    old=historical()["scenarios"]
    original={band:{"installed_core_with_shell":old["3"]["cases"][band]["core_with_shell"],
                    "first_cash_with_shell":old["3"]["cases"][band]["estimated_first_cash_with_shell"],
                    "drv_active":3,"drv_paid":3} for band in (LOW,HIGH)}
    basis={r["key"]:r for r in read("PRICE_BASIS.csv")}
    basis["issue7_cathode"]={"low_cny":inputs.cathode_low,"high_cny":inputs.cathode_high,
                            "planning_pack":inputs.cathode_pack}
    system={r["ref"]:r for r in read("SYSTEM_BOM.csv")}
    with (OUT/"footprint_lands.json").open() as src:
        lands=json.load(src)["land_patterns"]
    if inputs.cathode_footprint==Inputs.cathode_footprint:
        with (OUT/"drv_smt_issue7.json").open() as src:
            provisional=json.load(src)["candidate"]
        if provisional["footprint"]!=inputs.cathode_footprint or provisional["back_paste_pads"]!=0:
            raise ValueError("The conditional DRV assembly evidence changed")
        lands[inputs.cathode_footprint]={"pads":[{"number":str(i+1),"front_paste":True,"back_paste":False}
                                              for i in range(provisional["numbered_front_paste_pads"])]}
    retained=candidate_bom(replace(inputs,pwr_bom=None))
    candidates=candidate_bom(inputs) if inputs.pwr_bom is not None else retained
    drv=top_smt(retained,lands,"DRV")
    scenarios={"historical_3_3":original}
    for name in NEW_CASES:
        bom=candidates if name=="pwr_max_smt" else retained
        pwr=top_smt(bom,lands,"PWR")
        scenarios[name]={band:project_case(name,band,inputs,bom,basis,system,drv,pwr) for band in (LOW,HIGH)}
    return {"units":"CNY","basis":"Planning sensitivities; confirmed supplier quotations absent",
            "historical_scenario_delta_low":original[LOW]["installed_core_with_shell"]-
                old["1"]["cases"][LOW]["core_with_shell"],
            "historical_socket_replacement":{"installed_low_removed":ACTIVE_TUBES*D(basis["socket"]["low_cny"]),
                "installed_high_removed":ACTIVE_TUBES*D(basis["socket"]["high_cny"]),
                "explanation":"Socket rows excluded from new board-part packs; one separate socket lot replaces them."},
            "pwr_max_smt_status":"parameterized provisional scenario; retained BOM unless explicit override supplied",
            "drv_candidate":{"mpn":inputs.cathode_mpn,"footprint":inputs.cathode_footprint,
                             "price_band_unquoted_cny":[inputs.cathode_low,inputs.cathode_high]},
            "targets":{"project_first_cash":1000,"installed_core_with_shell":350},
            "scenarios":scenarios}


def write(output, inputs):
    output.mkdir(parents=True,exist_ok=True)
    result=calculate(inputs)
    def encode(value):
        if isinstance(value,D):
            return str(value.quantize(D("0.0001")))
        raise TypeError(f"Unknown cost type {type(value)}")
    (output/"evt_cost_issue7.json").write_text(json.dumps(result,default=encode,indent=2)+"\n")
    names=["drv_active","drv_paid","pwr_active","pwr_paid","installed_core_with_shell","first_cash_with_shell",
           "project_budget_gap","core_target_gap","sockets_first_cash","spare_parts_cash","pack_remainder_cash",
           "drv_placements_per_board","drv_paste_pads_per_board","drv_smts_unique_mpns","pwr_placements_per_board",
           "pwr_paste_pads_per_board","pwr_smts_unique_mpns"]
    with (output/"evt_cost_issue7.csv").open("w",newline="") as src:
        writer=csv.writer(src,lineterminator="\n")
        writer.writerow(["scenario","band",*names])
        for scenario,bands in result["scenarios"].items():
            for band,row in bands.items():
                writer.writerow([scenario,band,*[encode(row[key]) if isinstance(row.get(key),D) else row.get(key,"") for key in names]])


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir",type=Path,default=OUT)
    parser.add_argument("--drv-paid",type=int,default=Inputs.drv_paid)
    parser.add_argument("--pwr-moq",type=int,default=Inputs.pwr_moq)
    parser.add_argument("--bare-board-moq",type=int,default=Inputs.bare_board_moq)
    parser.add_argument("--cathode-mpn",default=Inputs.cathode_mpn)
    parser.add_argument("--cathode-footprint",default=Inputs.cathode_footprint)
    parser.add_argument("--cathode-low",type=D,default=Inputs.cathode_low)
    parser.add_argument("--cathode-high",type=D,default=Inputs.cathode_high)
    parser.add_argument("--cathode-pack",type=int,default=Inputs.cathode_pack)
    parser.add_argument("--pwr-bom",type=Path,help="Optional ref/mpn/footprint/cost_key CSV for the maximum-SMT sensitivity")
    args=parser.parse_args()
    params=vars(args)
    dest=params.pop("output_dir")
    write(dest,Inputs(**params))
