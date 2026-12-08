"""R48/R61–R64 checks over explicit planning inputs and the published native netlist."""
from collections import Counter
import csv
from decimal import Decimal as D
import json
from pathlib import Path
import re
from xml.etree import ElementTree as ET

from cost_research import HERE, PUBLIC, dump, read


def main():
    base = [row for row in read(HERE / "COST_PARETO.csv")
            if row["scenario"] == "A_minimum_ECO" and row["level"] == "subsystem"]
    low = {row["name"]: D(row["planned_installed_low"]) for row in base}
    fixed = {"mcu_lv": low["MCU and communications"] + low["LV ingress and regulation"],
             "cathodes": low["Cathode drivers"], "local_conversion": low["HV conversion"],
             "independent_protection": low["Independent protection"], "tube_seats": low["Tube seats and contacts"],
             "pcb": low["PCB"],
             "other": sum(low[name] for name in ("Anode ballast", "Enclosure and insulation",
                                               "External supply and cables", "Local interface"))}
    total = sum(fixed.values())
    assert total == D("1098.56")
    rows = [dict(target_nine_cny=target, target_module_cny=(D(target) / 3).quantize(D(".01")),
                 subsystem=group, historic_module_cost=(cost / 3).quantize(D(".01")),
                 nine_cny_available_if_all_other_subsystems_keep_historic_low=D(target) - total + cost,
                 nine_cny_gap_from_historic_low=total - target,
                 interpretation="signed residual; negative requires cuts across multiple subsystems")
            for target in (600, 450, 350, 300, 250, 180) for group, cost in fixed.items()]
    dump(HERE / "R48_BUDGET_RESIDUALS.csv", rows)
    heat = {"board_qualified": False, "hardware_operations": 0,
            "drive_ideal_plateau_w_9p9ma": str(D("172.5") * D(".0099")),
            "converter_input_a_at_4p3v_65pct_excluding_lv_and_ancillary": str(
                (D("172.5") * D(".0099") / (D("4.30") * D(".65"))).quantize(D(".001")))}
    pcb = (PUBLIC / "r14_7/eda/NXT-M3-R14.7.kicad_pcb").read_text()
    box = re.search(r'\(gr_rect\s+\(start ([\d.]+) ([\d.]+)\)\s+\(end ([\d.]+) ([\d.]+)\)'
                    r'(?:(?!\(gr_rect).){0,500}?\(layer "Edge.Cuts"\)', pcb, re.S)
    assert box, "native rectangular outline missing"
    x1, y1, x2, y2 = map(D, box.groups())
    copper = re.findall(r'\(\d+ "([^"]+\.Cu)" (?:signal|power)\)', pcb)
    assert sorted(copper) == sorted(("F.Cu", "In1.Cu", "In2.Cu", "B.Cu"))
    geometry = {"outline_mm": [str(x2 - x1), str(y2 - y1)], "area_mm2": str((x2 - x1) * (y2 - y1)),
                "copper_layers": copper,
                "segment_layers": dict(Counter(re.findall(
                    r'\(segment\s+\(start [^)]*\)\s+\(end [^)]*\)\s+\(width [^)]*\)\s+\(layer "([^"]+)"', pcb)))}
    net = ET.parse(PUBLIC / "r14_7/evidence/netlist.xml")
    terminal = {row.attrib["name"]: {f"{n.get('ref')}:{n.get('pin')}" for n in row.findall("node")}
                for row in net.findall("nets/net")}
    facts = {"HV_READY": {"U17:11", "R53:2", "U19:2"},
             "FAULT_N": {"U13:1", "U13:7", "Q35:3", "U25:8", "U9:2"},
             "HC_OE_N": {"Q31:3", "U20:13", "U21:13", "U22:13", "U23:13"},
             "RESIDUAL_OK": {"U14:1", "U8:2"},
             "STOP_LOOP": {"J6:1", "R509:1"},
             "ARMED": {"U8:5", "U11:1", "U15:1"}}
    checked = {name: sorted(needed & terminal[name]) for name, needed in facts.items()}
    assert all(set(checked[name]) == needed for name, needed in facts.items())
    defects = {
        "ready": "R53 and U19 remain on READY when the U17 node is absent",
        "common_fault_node": "U13 dual outputs, STOP path and watchdog share FAULT_N before U9",
        "residual": "U14 also participates in fresh-arm truth; a candidate must show loss and false-low behavior",
        "status": "connectivity comparison only; no physical stimulus or acceptance",
    }
    cap_high = D("0.00000363")
    stop_edge = D("60")
    initial = D("195")
    leak = []
    for resistance in (100000, 124000):
        worst_one_chain = cap_high * D(resistance * 4) * D("1.01")
        leak.append({"nominal_per_resistor_ohm": resistance,
                     "worst_one_chain_to_60V_s": str(
                         (worst_one_chain * (initial / stop_edge).ln()).quantize(D(".001"))),
                     "nominal_dual_chain_bleed_current_ma_at_195V": str(
                         (initial / (resistance * 2) * 1000).quantize(D(".001")))})
    comparison = {row["modules"]: row for row in read(HERE / "COST_COMPARISON.csv")
                  if row["scenario"] == "A_minimum_ECO" and row["basket"] == "C"}
    one, three = (D(comparison[k]["planned_cash_low"]) for k in ("1", "3"))
    upstream = sum(low[name] for name in ("Independent protection", "HV conversion",
                                         "LV ingress and regulation", "MCU and communications"))
    known_subsystems = sum(D(row["known_installed"]) for row in base
                           if row["name"] in ("Independent protection", "HV conversion",
                                              "LV ingress and regulation", "MCU and communications"))
    remainder = total - known_subsystems
    breakpoints = {
        "five_board_order_cash_including_four_unused_for_one_module": ["90.00", "240.00"],
        "historic_a_three_module_material_c_low": str(total),
        "four_high_cost_subsystems_historic_c_low": str(upstream),
        "floor_if_only_four_subsystems_catalogue_parts_are_free": str(remainder),
        "same_floor_for_three_independent_enclosures": str(remainder + 40),
        "high_cost_catalogue_allowance_with_three_enclosures": {
            str(target): str(D(target) - remainder - 40) for target in (600, 450, 350, 300, 250, 180)
        },
        "three_separate_enclosure_budget_delta": ["40.00", "220.00"],
        "combined_first_cash_s1_case": str(three),
        "initial_one_module_cash_s1_case": str(one),
        "inherited_one_vs_three_cash_low_difference_not_a_incremental_quote": str(three - one),
        "worst_case_rebuy_existing_PCB_baseline": ["90.00", "240.00"],
        "s1_gap_to_800_before_physical_cost": str(three - 800),
        "three_modules_dont_claim_shared_enclosure_in_standalone_budget": True,
    }
    (HERE / "R61_R64_EVIDENCE.json").write_text(
        json.dumps(dict(geometry=geometry, nets=checked, findings=defects,
                        functional_planning=heat, cash_sensitivity=breakpoints, discharge_sensitivity=leak), indent=2) + "\n")


if __name__ == "__main__":
    main()
