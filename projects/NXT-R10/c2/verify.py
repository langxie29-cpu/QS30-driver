"""Run the C2 digital checks and record the measured quantities."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

C2 = Path(__file__).resolve().parent
ROOT = C2.parent
OUT = C2/"evidence"


def run(args, *, cwd=ROOT):
    result = subprocess.run(args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stdout)
    return result.stdout


def get_json(path):
    return json.loads(path.read_text())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False)+"\n")


def spice(cli, inputs):
    pattern = re.compile(r"^([a-z][a-z0-9_]*)\s+=\s+(-?\d+\.\d+(?:e[+-]\d+)?)",
                         re.MULTILINE | re.IGNORECASE)
    with ThreadPoolExecutor(max_workers=3) as executor:
        pending = {key: executor.submit(run, [cli, "-n", "-b", str(path)])
                   for key, path in inputs.items()}
        results = {}
        for key, job in pending.items():
            output = job.result()
            assert "run simulation(s) aborted" not in output, output[-3000:]
            measurements = output.split("Measurements for Transient Analysis", 1)[1].split(
                "Total analysis time", 1)[0]
            assert "failed" not in measurements.lower(), measurements
            results[key] = {name: float(value) for name, value in pattern.findall(measurements)}
    boost, lamps, passive = (results[x] for x in ("boost", "indicators", "passive"))
    boost["full_load_ripple_vpp"] = boost["vripple_hi"]-boost["vripple_lo"]
    assert .035 < boost["reg"] < .070
    assert 171 < boost["vminfull"] < boost["unload_peak"] < 177
    assert boost["full_load_ripple_vpp"] < 1
    assert .002 < -lamps["led_i"] < .004
    assert .0004 < -lamps["neon_i"] < .0008 and abs(lamps["neon_off"]) < 1e-7
    assert 1.4 < passive["two_t60"] < 1.6 and 2.9 < passive["one_t60"] < 3.2
    version = run([cli, "--version"])
    write_json(OUT/"SPICE.json", {"tool": next(s.strip(" *") for s in version.splitlines()
                                               if "ngspice-" in s), **results})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kicad-cli", default=os.environ.get("KICAD_CLI", "kicad-cli"))
    parser.add_argument("--ngspice", default=os.environ.get("NGSPICE", "ngspice"))
    parser.add_argument("--openscad", default=os.environ.get("OPENSCAD", "openscad"))
    args = parser.parse_args()
    python = sys.executable
    with TemporaryDirectory(prefix="nxt-c2-verify-") as temp:
        build = Path(temp)
        with ThreadPoolExecutor(max_workers=6) as executor:
            jobs = {
                "switching": executor.submit(run, [python, "c2/power/switching.py"]),
                "loop": executor.submit(run, [python, "c2/power/loop.py"]),
                "optics": executor.submit(run, [python, "c2/optics/coupon.py"]),
                "host": executor.submit(run, ["make", "--no-print-directory", "-C",
                                              "c2/firmware", f"BUILD={build}", "all", "test"]),
                "spice": executor.submit(spice, args.ngspice, {
                    "boost": C2/"power/closed_loop.cir", "indicators": C2/"panel/indicators.cir",
                    "passive": ROOT/"evidence/PWR_passive.cir"}),
                "coupon_cad": executor.submit(run, [args.openscad, "-o", str(build/"coupon.csg"),
                                                    "c2/optics/coupon.scad"]),
            }
            run([python, "tools/generate.py"])
            run([python, "tools/check_eda.py", "--kicad-cli", args.kicad_cli])
            run([python, "tools/cost.py"])
            logs = {job: result.result() for job, result in jobs.items()}
        assert (build/"coupon.csg").stat().st_size > 100
        host = run([str(build/"nxt-host"), "123400000000", "32", "scalar"]).strip()
    digital = get_json(ROOT/"evidence/DIGITAL.json")
    assert all(not sheet["erc"] for sheet in digital["kicad"].values())
    assert digital["panel_outputs"] == 72 and digital["installed_static_cathodes"] == 90
    sw = get_json(OUT/"switching.json")
    corners = get_json(OUT/"startup_corners.json")
    loop = get_json(OUT/"loop.json")
    assert sw["c1_nominal_start"]["hiccup_events"] > 0
    assert len(corners) == 32 and all(c["reg_ms"] and not c["hiccup_events"] for c in corners)
    assert sw["load_short"]["trip_reason"] == "established_bus_lost"
    assert sw["load_short_without_bus_loss_latch"]["final_v"] > 15
    assert sw["divider_open_high"]["trip_reason"] == "ovp"
    assert all(row["below_45_deg"] == 0 for row in loop["corners_summary"].values())
    assert loop["corners_summary"]["0.0381"]["unsaturated_with_crossover"] < 256
    cost = get_json(ROOT/"evidence/COST_TOTALS.json")
    assert all(float(s["led_headroom"]) < 0 for s in cost["engineering_material_targets_cny"].values())
    write_json(OUT/"DIGITAL_TESTS.json", {
        "kicad_version": run([args.kicad_cli, "version"]).splitlines()[-1],
        "erc": {board: summary["erc"] for board, summary in digital["kicad"].items()},
        "netlist_cross_check": "PASS", "power_corner_and_fault_assertions": "PASS",
        "ngspice_assertions": "PASS", "cost_recalculation": "PASS",
        "host": [line for line in logs["host"].splitlines() if line.endswith("passed")],
        "host_cli": host, "optical_parameter_grid": logs["optics"].strip(),
        "openscad_coupon_csg": "PASS",
        "area": "digital evidence only",
    })
    print((OUT/"DIGITAL_TESTS.json").read_text(), end="")


if __name__ == "__main__":
    main()
