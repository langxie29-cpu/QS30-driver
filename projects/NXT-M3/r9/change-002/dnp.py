"""Audit the R14.7 OLED omission against the released netlist and local ledger."""
import csv
import json
from pathlib import Path
import re
import subprocess
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
NXT = HERE.parents[1]
BASE = "c79c844b5157cf137e9861b956230fed8867e04d"
NETLIST = "projects/NXT-M3/r14_7/evidence/netlist.xml"
OLED = {
    "power": {"U5", "C13", "C14", "C15", "C16", "R18"},
    "data": {"U6", "C17", "D1", "R19", "R20"},
    "enable": {"U7", "R17"},
    "connector": {"J3"},
}
OMIT = frozenset().union(*OLED.values())
ALREADY_DNP = {"R21", "R22"}
SHARED = {"3V3", "GND", "MCU_EN"}
PROCUREMENT = {
    "C13": "C163508", "C14": "C14663", "C15": "C15849", "C16": "C14663",
    "R18": "C105588", "U5": "C131941", "C17": "C14663", "D1": "C1855726",
    "R19": "C23162", "R20": "C23162", "U6": "C201698", "R17": "C105579",
    "U7": "C7666", "J3": "C492403",
}
GATE = {
    "MCU_SCL": {"U3", "U6", "R20"}, "MCU_SDA": {"U3", "U6", "R19"},
    "OLED_REQ": {"U3", "U7", "R17"},
}


def audit():
    raw = subprocess.check_output(["git", "show", f"{BASE}:{NETLIST}"], cwd=HERE)
    netlist = ET.fromstring(raw)
    components = {part.attrib["ref"]: part for part in netlist.findall("./components/comp")}
    nets = {net.attrib["name"]: {node.attrib["ref"] for node in net}
            for net in netlist.findall("./nets/net")}
    oled_sheet = {ref for ref, part in components.items()
                  if part.find("sheetpath").attrib["names"] == "/OLED/"}
    assert oled_sheet == (OMIT - {"R17"}) | ALREADY_DNP
    assert all(components[ref].find("property[@name='dnp']") is not None for ref in ALREADY_DNP)
    assert all(components[ref].find("property[@name='dnp']") is None for ref in OMIT)
    assert all(nets[name] == refs for name, refs in GATE.items())
    assert {"U4", "U3", "U9", "U7"} <= nets["MCU_EN"]
    assert {"U10", "U3"} <= nets["DIGITS_REQ"]
    omitted_nets = {name: sorted(refs) for name, refs in nets.items()
                    if (OMIT | ALREADY_DNP) & refs and name not in SHARED}
    for name, refs in omitted_nets.items():
        assert set(refs) <= (OMIT | ALREADY_DNP | GATE.get(name, set())), (name, refs)
    eda = NXT / "r14_7/eda"
    pcb = eda / "NXT-M3-R14.7.kicad_pcb"
    footprints = set(re.findall(r'\(property "Reference" "([^"]+)"', pcb.read_text()))
    assert (OMIT | ALREADY_DNP) <= footprints
    ledger_path = NXT / "r15/r15_2/BOM_FUNCTION_ASSIGNMENTS.csv"
    ledger = {}
    if ledger_path.exists():
        with ledger_path.open(newline="") as stream:
            ledger = {row["ref"]: row for row in csv.DictReader(stream)}

    with (HERE / "evidence/DNP_MATRIX.csv").open("w", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["ref", "value", "function", "sheet", "procurement_group", "A_per_system",
                      "B_per_system", "C_per_system", "local_nets"])
        for function, refs in [*OLED.items(), ("optional_pullup_already_dnp", ALREADY_DNP)]:
            for ref in sorted(refs):
                quantity = (0, 0, 0) if ref in ALREADY_DNP else (3, 1, 0)
                part = components[ref]
                sheet = part.find("sheetpath").attrib["names"]
                if ledger:
                    assert ledger[ref]["sheet"] == sheet.strip("/")
                    assert ledger[ref]["baseline_sku"] == PROCUREMENT.get(ref, "")
                out.writerow([ref, part.findtext("value"), function, sheet,
                              PROCUREMENT.get(ref, ""), *quantity,
                              " ".join(sorted(name for name, nodes in nets.items() if ref in nodes))])
    return {"source_commit": BASE, "source_path": NETLIST, "new_dnp_per_board": len(OMIT),
            "already_dnp": sorted(ALREADY_DNP), "pcb_footprints_confirmed": sorted(OMIT | ALREADY_DNP),
            "nonshared_fanout": omitted_nets,
            "independent_control_nets": sorted({"DIGITS_REQ", "FAULT_N", "ARMED", "STOP_LOOP",
                                                "ARM_STROBE", "RESIDUAL_OK", "HV_READY"})}


if __name__ == "__main__":
    print(json.dumps(audit(), indent=2))
