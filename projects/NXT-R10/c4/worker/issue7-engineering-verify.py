"""Independent acceptance checks for the Issue #7 digital work packages."""
from collections import Counter
import csv
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path("projects/NXT-R10")
C4 = ROOT / "c4"
LANDS = C4 / "evidence/footprint_lands.json"

def read(path):
    return json.loads(path.read_text())

def rows(path):
    with path.open(newline="") as src:
        return list(csv.DictReader(src))

def command(*args):
    subprocess.run(args, check=True)

def cost():
    source = C4 / "cost/compare_evt_issue7.py"
    output = C4 / "evidence"
    cases = read(output / "evt_cost_issue7.json")["scenarios"]
    assert set(cases) == {"historical_3_3", "drv_3_5_smt", "pwr_top_smt", "pwr_max_smt"}
    old = read(output / "evt_cost.json")["scenarios"]
    observed = D(old["3"]["cases"]["low"]["core_with_shell"]) - D(old["1"]["cases"]["low"]["core_with_shell"])
    assert observed == D("99.93")
    assert D(cases["historical_3_3"]["low"]["installed_core_with_shell"]) == D("423.2623")
    lands = read(LANDS)["boards"]
    for name in set(cases) - {"historical_3_3"}:
        for band in ("low", "high"):
            row = cases[name][band]
            assert (row["drv_active"], row["drv_paid"], row["tubes_active"], row["harness_conductors"]) == (3, 5, 9, 99)
            assert (row["drv_cathode_smt_placements_paid"], row["pwr_active"]) == (150, 1)
            assert row["drv_placements_per_board"] == sum(lands["DRV"]["front_smt_counts"].values()) + 30
            assert row["drv_paste_pads_per_board"] == lands["DRV"]["numbered_front_paste_pads"] + 90
            assert row["drv_smts_unique_mpns"] == len(lands["DRV"]["front_smt_counts"]) + 1
            assert D(row["sockets_first_cash"]) == 35 and D(row["sockets_installed_parts"]) == 27
            assert D(row["sockets_spare_part"]) == 3 and D(row["sockets_freight"]) == 5
            assert D(row["spare_parts_cash"]) > 0 and row["quote_gaps"]
            assert D(row["project_budget_gap"]) == D(row["first_cash_with_shell"]) - 1000
            assert D(row["core_target_gap"]) == D(row["installed_core_with_shell"]) - 350
            if name in ("pwr_top_smt", "pwr_max_smt"):
                assert row["pwr_paid"] >= 1 and row["pwr_placements_per_board"] == sum(lands["PWR"]["front_smt_counts"].values())
                assert row["pwr_paste_pads_per_board"] == lands["PWR"]["numbered_front_paste_pads"]
    table = rows(output / "evt_cost_issue7.csv")
    assert len(table) == 8
    for row in table:
        assert D(row["first_cash_with_shell"]) == D(cases[row["scenario"]][row["band"]]["first_cash_with_shell"])
    command("python3", "-B", str(C4 / "cost/test_compare_evt_issue7.py"))
    with tempfile.TemporaryDirectory() as folder:
        command("python3", "-B", str(source), "--output-dir", folder)
        for ext in ("json", "csv"):
            name = f"evt_cost_issue7.{ext}"
            assert (Path(folder)/name).read_bytes() == (output/name).read_bytes()

def pwr():
    out = C4 / "evidence/pwr_assembly_issue7.csv"
    actual = rows(out)
    bom = {r["ref"]:r for r in rows(ROOT / "PCB_BOM.csv") if r["board"] == "PWR"}
    assert len(actual) == len(bom) and {r["ref"] for r in actual} == set(bom)
    lands = read(LANDS)
    counts = Counter()
    for r in actual:
        b = bom[r["ref"]]
        assert (r["mpn"], r["footprint"]) == (b["mpn"], b["footprint"])
        pads = lands["land_patterns"][b["footprint"]]["pads"]
        front = sum(bool(p["number"]) and p["front_paste"] for p in pads)
        back = sum(bool(p["number"]) and p["back_paste"] for p in pads)
        if b["dnp"] == "True":
            expected, front, back = "DNP", 0, 0
        else:
            expected = "TOP_SMT" if front else "MANUAL"
            if front:
                counts[r["mpn"]] += 1
        assert r["class"] == expected and r["process"].strip()
        assert (int(r["front_numbered_paste_pads"]), int(r["back_numbered_paste_pads"])) == (front, back)
        if r["mpn"] in {"TPS54260DGQR","LM51551DSST","TPS26600PWPR"}:
            assert "inspect" in r["process"].lower()
    assert counts == lands["boards"]["PWR"]["front_smt_counts"]
    report = read(C4 / "evidence/pwr_assembly_issue7.json")
    assert report["engineering_state"] in {"OPEN","HOLD"} and report["release"] == "HOLD"
    assert report["top_smt_placements"] == sum(counts.values())
    assert report["unique_top_smt_mpns"] == len(counts)
    assert report["numbered_front_paste_pads"] == lands["boards"]["PWR"]["numbered_front_paste_pads"]
    assert len(report["quote_gaps"]) >= 2

def geometry():
    out = C4 / "evidence/geometry_issue7.json"
    boards = {name:C4 / f"eda/prelayout_issue7/{name}.kicad_pcb" for name in ("PWR","DRV","CTRL","PANEL")}
    data = read(out)
    assert data["release"] == "HOLD" and data["engineering_state"] == "OPEN"
    assert data["source_sha256"] == hashlib.sha256((ROOT/"PCB_BOM.csv").read_bytes()).hexdigest()
    assert set(data["boards"]) == set(boards) and data["missing_owner_dimensions"]
    import pcbnew
    bom = rows(ROOT / "PCB_BOM.csv")
    for name, path in boards.items():
        board = pcbnew.LoadBoard(str(path))
        # An editable footprint staging file is useful independently of an unmeasured enclosure.
        assert not list(board.GetTracks())
        assert not [item for item in board.GetDrawings() if item.GetLayer() == pcbnew.Edge_Cuts]
        assert {x.GetReference() for x in board.GetFootprints()} == {x["ref"] for x in bom if x["board"] == name}
    generator = C4 / "eda/generate_issue7_geometry.py"
    command("python3", "-B", str(generator), "--validate", str(out))
    for bad in ("/tmp/nonexistent-issue7-geometry.json", "/tmp/issue7-malformed.json", "/tmp/issue7-interim.json"):
        if bad.endswith("malformed.json"):
            Path(bad).write_text("{")
        elif bad.endswith("interim.json"):
            Path(bad).write_text('{"status":"OPEN"}')
        assert subprocess.run(["python3","-B",str(generator),"--validate",bad]).returncode != 0, bad

def drv():
    table = rows(C4 / "evidence/drv_smt_issue7.csv")
    assert len(table) >= 7 and len({r["mpn"]+r["manufacturer"] for r in table}) == len(table)
    for part in ("MMBTA42", "PXTA42-Q", "SXTA42", "PZTA42-Q", "MJD340"):
        assert any(part in r["mpn"] for r in table)
    for r in table:
        assert r["source"].startswith("https://") and r["device_evidence"] and r["pcb_system_evidence"] and r["quote_status"]
    note = read(C4 / "evidence/drv_smt_issue7.json")
    assert note["engineering_state"] in {"OPEN","HOLD"} and note["release"] == "HOLD"
    assert (note["cathode_placements_board"],note["populated_paid"],note["active_drvs"]) == (30,150,3)
    assert note["remaining_qualification"]

if __name__ == "__main__":
    {"cost":cost,"pwr":pwr,"geometry":geometry,"drv":drv}[sys.argv[1]]()
    print(sys.argv[1], "independent digital verifier exit 0")
