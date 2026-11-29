"""Verify the saved PCB and regenerate its KiCad reports and CAM review files."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
EDA = HERE / "eda"
STEM = "NXT-M3-R14.7"
CLI = Path(sys.executable).with_name("kicad-cli.exe")
REPORT = HERE / "evidence"
CAM = HERE / "FAB_HOLD"
sys.path.insert(0, str(HERE.parent / "r14_5"))
from route_board import BoardRouter, STOP, channel_pairs, pcb, xy
from verify_board import PROTECTION


def run(*arguments, report=False):
    result = subprocess.run([str(CLI), *map(str, arguments)], cwd=EDA, check=False)
    if result.returncode != 0 and not (report and result.returncode == 5):
        result.check_returncode()
    return result.returncode


def copper_pairs(router, pairs):
    return [
        {"check": name, "from": a, "to": b,
         "connected": router.connected(router.pads(a), router.pads(b))}
        for name, a, b in pairs
    ]


def inherited_connections(old, new):
    """Compare each previously connected pair by pad ID, including GND groups."""
    groups = {}
    for p in old.by_id.values():
        if isinstance(p, pcb.PAD) and p.GetNumber() and p.GetNetname():
            groups.setdefault(old.component(p), []).append(str(p.m_Uuid.AsString()))
    losses = []
    for pads in groups.values():
        stable = [ident for ident in pads if ident in new.by_id
                  and old.by_id[ident].GetNetname() == new.by_id[ident].GetNetname()]
        if len(stable) >= 2:
            losses.extend(set(stable) - new.component(new.by_id[stable[0]]))
    return sorted(set(losses))


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def match_footprint_violation(issue, router):
    pads = [router.by_id.get(item["uuid"]) for item in issue["items"]]
    if len(pads) != 2 or not all(isinstance(p, pcb.PAD) for p in pads):
        return "other"
    refs = {p.GetParentFootprint().GetReference() for p in pads}
    if len(refs) != 1:
        return "external"
    ref = next(iter(refs))
    if ref[0] == "Q" and ref[1:].isdigit() and 1 <= int(ref[1:]) <= 30:
        return "MMBTA42"
    if ref in {"D3", "Q32", "C48"}:
        return "switch_package"
    if ref in {"U1", "U11"}:
        return "low_voltage_package"
    return "other"


def main():
    REPORT.mkdir(exist_ok=True)
    CAM.mkdir(exist_ok=True)
    board = EDA / f"{STEM}.kicad_pcb"
    sch = EDA / f"{STEM}.kicad_sch"
    erc_code = run("sch", "erc", "--severity-all", "--exit-code-violations",
                   "--format", "report", "-o", REPORT / "ERC.rpt", sch, report=True)
    run("sch", "export", "netlist", "--format", "kicadxml", "-o", REPORT / "netlist.xml", sch)
    drc_code = run("pcb", "drc", "--severity-all", "--all-track-errors", "--schematic-parity",
                   "--exit-code-violations", "--format", "json", "-o", REPORT / "DRC.json", board, report=True)
    run("pcb", "drc", "--severity-all", "--schematic-parity", "--exit-code-violations",
        "--format", "report", "-o", REPORT / "DRC.rpt", board, report=True)

    original = BoardRouter(HERE.parent / "r14_6/eda/NXT-M3-R14.6.kicad_pcb")
    router = BoardRouter(board)
    drc = read_json(REPORT / "DRC.json")
    assert len(drc["schematic_parity"]) == 0 and erc_code == 0
    cathodes = [result for i in range(1, 31)
                for result in copper_pairs(router, channel_pairs(i, router))]
    shift = copper_pairs(router, (
        *((f"SER{i}", f"U{19+i}.9", f"U{20+i}.14") for i in range(1, 4)),
        *((f"595 common pin {pin}", f"U20.{pin}", f"U{i}.{pin}")
          for pin in (8, 10, 11, 12, 13, 16) for i in (21, 22, 23)),
    ))
    assert all(p["connected"] for p in cathodes)
    assert all(p["connected"] for p in shift)
    assert router.board.GetCopperLayerCount() == 4
    edges = [d for d in router.board.GetDrawings() if d.GetLayer() == pcb.Edge_Cuts]
    assert len(edges) == 1 and edges[0].GetShape() == pcb.SHAPE_T_RECT
    x0, y0 = xy(edges[0].GetStart())
    x1, y1 = xy(edges[0].GetEnd())
    assert (abs(x1 - x0), abs(y1 - y0)) == (130.0, 80.0)
    for ref in ("J2", "J3", "J4", "J5", "J6", "V1", "V2", "V3", "MH1", "MH2", "MH3", "MH4"):
        assert xy(router.refs[ref].GetPosition()) == xy(original.refs[ref].GetPosition())
    with (HERE.parent / "r14_6/HARNESS_PIN_MAP.csv").open(encoding="utf-8-sig") as mapping:
        harness = list(csv.DictReader(mapping))
    assert len(harness) == 33
    for item in harness:
        label = item["tube"] + "." + item["tube_pin"]
        [land] = router.pads(label)
        assert land.GetNetname() == item["net"] and land.IsOnLayer(pcb.B_Cu)
        assert xy(land.GetPosition()) == (float(item["x_mm"]), float(item["y_mm"]))
        assert router.connected([land], router.pads(item["other_copper_pads"]))
    root = ET.parse(REPORT / "netlist.xml").getroot()
    dnp = sorted(c.attrib["ref"] for c in root.findall("./components/comp")
                 if c.find("./property[@name='dnp']") is not None)
    assert "R40" in dnp
    settings = read_json(EDA / f"{STEM}.kicad_pro")["board"]["design_settings"]
    assert not settings.get("drc_exclusions")
    defects = Counter(item["type"] for item in drc["violations"])
    clearances = Counter(match_footprint_violation(item, router) for item in drc["violations"]
                         if item["type"] == "clearance")
    result = {
        "kicad": pcb.Version(),
        "pcb_sha256": hashlib.sha256(board.read_bytes()).hexdigest(),
        "erc_exit": erc_code,
        "drc_exit": drc_code,
        "unconnected": len(drc["unconnected_items"]),
        "schematic_parity": len(drc["schematic_parity"]),
        "violations": dict(defects),
        "clearance_categories": dict(clearances),
        "cathode_channels": 30,
        "tube_wiring_pins": len(harness),
        "cathode_pairs": sum(p["connected"] for p in cathodes),
        "shift_register_pairs": shift,
        "protection_pairs": copper_pairs(router, (*PROTECTION, *STOP)),
        "baseline_connected_pad_losses": inherited_connections(original, router),
        "dnp": dnp,
        "fabrication_release": False,
        "high_voltage_enable": False,
    }
    (REPORT / "STATUS.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    run("pcb", "export", "gerbers", "--output", str(CAM) + "/",
        "--layers", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,Edge.Cuts",
        "--subtract-soldermask", board)
    run("pcb", "export", "drill", "--output", str(CAM) + "/", "--format", "excellon",
        "--excellon-units", "mm", "--excellon-zeros-format", "decimal",
        "--excellon-separate-th", board)
    print({name: result[name] for name in (
        "unconnected", "schematic_parity", "violations", "clearance_categories", "cathode_pairs")},
          flush=True)


if __name__ == "__main__":
    main()
