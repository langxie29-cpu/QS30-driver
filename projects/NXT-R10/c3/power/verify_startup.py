"""Repeat C3's startup-short acceptance using the inherited C2 switching model."""
import argparse
import csv
import json
from pathlib import Path
import sys

POWER = Path(__file__).resolve().parent
sys.path.insert(0, str(POWER.parents[1] / "c2" / "power"))
from switching import Case, Design, model

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=POWER / "evidence")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    metrics, samples = model(Design(), Case("pre_short", fault="short_47r", fault_at=0, seconds=0.52))
    trip_ms = metrics["independent_trip_ms"]
    passed = trip_ms is not None and trip_ms <= 250
    result = {
        "baseline": "C2 aabdca7",
        "case": "47 ohm direct-bus short before startup",
        "model": "C2 cycle-resolved with approximate control/eFuse",
        "window_ms": 520,
        "startup_cutoff_target_ms": 250,
        "metrics": metrics,
        "verdict": "BEHAVIORAL MODEL PASS" if passed else "FAIL",
        "physical": "HOLD",
    }
    with (args.output / "startup_pre_short.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(("s", "rail_v", "boost_in_v", "hv_v", "peak_a", "comp_v",
                         "end_inductor_a", "duty", "latch", "efuse_latch", "hiccup", "tube_a"))
        writer.writerows(samples)
    record = json.dumps(result, indent=2) + "\n"
    (args.output / "startup_pre_short.json").write_text(record)
    print(record, end="")
    return 0 if passed else 1

if __name__ == "__main__":
    raise SystemExit(main())
