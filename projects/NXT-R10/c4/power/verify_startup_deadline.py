"""Exercise the C4 timing network and wire its measured limits into the inherited boost model."""
import argparse
from dataclasses import replace
from itertools import product
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "c2" / "power"))
from switching import Case, Design, STRESS, model

DECK = """C4 PWR startup RC under min/max charging conditions
Vrail rail 0 {rail}
Rtime rail timer {resistance}
Ctime timer 0 {capacitance}
Ileak timer 0 {leakage}
Rclamp timer sink 330
Sdisarmed sink 0 disarmed 0 Switch
Sready sink 0 seenbus 0 Switch
.model Switch SW(Ron=40 Roff=1e12 Vt=1 Vh=0.1)
Vdisarmed disarmed 0 PWL(0 3.3 1m 3.3 1.001m 0)
Vseenbus seenbus 0 {seen}
Vref ref 0 {threshold}
Bclear clear 0 V=(V(timer)>V(ref))?0:3.3
.tran 20u 255m
.meas tran initial FIND v(timer) at=0.9m
.meas tran timer_peak MAX v(timer) from=1m to=255m
.meas tran clear_min MIN v(clear) from=1m to=255m
{measurement}
.end
"""

def timing(spice, case, *, rail, resistance, capacitance, leakage, threshold, seen=None):
    # The threshold envelope includes the reference, comparator offset and hysteresis.
    data = DECK.format(rail=rail, resistance=resistance, capacitance=capacitance,
                       leakage=leakage, threshold=threshold,
                       seen="0" if seen is None else f"PWL(0 0 {seen} 0 {seen + 1e-6} 3.3)",
                       measurement=".meas tran cutoff WHEN v(clear)=1.65 FALL=1" if seen is None else "")
    with TemporaryDirectory(prefix="nxt-startup-") as directory:
        deck = Path(directory) / f"{case}.cir"
        deck.write_text(data)
        proc = subprocess.run([spice, "-b", str(deck)], text=True, check=True, timeout=30,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    found = dict(re.findall(r"(?m)^([a-z_]+)\s*=\s*([-+eE.0-9]+)", proc.stdout))
    results = {key: float(found[key]) for key in ("initial", "timer_peak", "clear_min")}
    assert abs(results["initial"]) < 0.01, results
    if seen is None:
        results["cutoff_ms"] = 1000 * (float(found["cutoff"]) - 0.001)
        assert 0 < results["cutoff_ms"] <= 250, results
    else:
        assert results["clear_min"] == 3.3 and results["timer_peak"] < threshold, results
    return results

def verify(spice):
    timing_limits = {
        "nominal": dict(rail=3.3, resistance=330e3, capacitance=1e-6, leakage=0, threshold=1.242),
        # Allow +/-10% effective capacitance (including drift), and +/-200 nA board leakage.
        "fast": dict(rail=3.40, resistance=326.7e3, capacitance=0.90e-6, leakage=-200e-9, threshold=1.205),
        "slow": dict(rail=2.85, resistance=333.3e3, capacitance=1.10e-6, leakage=200e-9, threshold=1.280),
    }
    timer = {key: timing(spice, key, **values) for key, values in timing_limits.items()}
    timer["seen_before_deadline"] = timing(spice, "seen", seen=0.070, **timing_limits["fast"])
    latest = timer["slow"]["cutoff_ms"] / 1000
    earliest = timer["fast"]["cutoff_ms"] / 1000

    faults = {}
    for vin in (21, 24, 26):
        metrics, samples = model(replace(Design(), vin=vin),
                                 Case("pre_short", fault="short_47r", fault_at=0, seconds=.52),
                                 startup_deadline=latest)
        assert metrics["trip_reason"] == "startup_deadline", metrics
        assert metrics["ready_ms"] is None and metrics["independent_trip_ms"] <= 250, metrics
        assert samples[-1][2] < 0.1 and samples[-1][3] < 0.1 and samples[-1][8] == 1, samples[-1]
        faults[str(vin)] = metrics

    branch_short, _ = model(Design(), Case("pre_short_branch", fault="short_47r", fault_at=0,
                                            seconds=.52, short_resistance_ohm=147),
                            startup_deadline=latest)
    assert branch_short["trip_reason"] == "startup_deadline", branch_short
    assert branch_short["independent_trip_ms"] <= 250, branch_short

    combined, _ = model(Design(vin=21, aux_5v_a=.8),
                        Case("low_input_with_lv_load", STRESS, seconds=.31),
                        startup_deadline=earliest)
    assert combined["reg_ms"] is not None and combined["independent_trip_ms"] is None, combined

    ready_times = []
    for vin, inductance, freq, cap, slow in product(
            (21, 26), (176e-6, 242e-6), (85e3, 115e3), (3.76e-6, 5.74e-6), (False, True)):
        soft_start, ss_current = (564e-9, 9e-6) if slow else (376e-9, 11e-6)
        design = replace(Design(), vin=vin, l=inductance, freq=freq, cap=cap,
                         ss=soft_start, ss_i=ss_current, limit=.093, rs=.09191,
                         dmax=.90, slope=.00375, aux_5v_a=.30)
        metrics, _ = model(design, Case("corner", STRESS, seconds=.31), startup_deadline=earliest)
        assert metrics["ready_ms"] is not None and metrics["reg_ms"] is not None, metrics
        assert not metrics["hiccup_events"] and metrics["independent_trip_ms"] is None, metrics
        ready_times.append(metrics["ready_ms"])

    established, _ = model(Design(), Case("load_short", STRESS, fault="short_47r", seconds=.52),
                           startup_deadline=earliest)
    assert established["trip_reason"] == "established_bus_lost", established
    ovp, _ = model(Design(vin=26), Case("divider_open_high", fault="fb_open_high_side", seconds=.24),
                   startup_deadline=earliest)
    assert ovp["trip_reason"] == "ovp", ovp
    return {"scope": "RC and cycle-model candidate only. Physical and single-fault qualification open.",
            "timer_assumptions": timing_limits, "timer": timer,
            "pre_start_47_ohm_faults": faults,
            "pre_start_47_ohm_behind_100_ohm_branch": branch_short,
            "combined_low_input_800ma_5v_and_29_7ma_hv": combined,
            "healthy_corners": len(ready_times), "latest_healthy_ready_ms": max(ready_times),
            "established_short_ms": established["independent_trip_ms"],
            "independent_ovp_ms": ovp["independent_trip_ms"]}

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = json.dumps(verify(args.ngspice), allow_nan=False, indent=2) + "\n"
    if args.report:
        args.report.write_text(report)
    print(report, end="")
