"""Exercise the 5 V averaged buck model across line, capacitor and inductor corners."""
import argparse
from itertools import product
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

DECK = Path(__file__).with_name("buck_average.cir")
MEASUREMENTS = ("v_min", "v_max", "v_final", "i_max", "load_peak")


def run(spice, source, out, vin, capacitance, inductance):
    netlist = re.sub(r"(?m)^\.param VIN=.*$", f".param VIN={vin}", source)
    netlist = re.sub(r"(?m)^\.param COUT=.*$", f".param COUT={capacitance}u", netlist)
    netlist = re.sub(r"(?m)^\.param LBUCK=\S+", f".param LBUCK={inductance}u", netlist)
    stem = f"buck_{vin}V_{capacitance}uF_{inductance}uH"
    deck = out / f"{stem}.cir"
    deck.write_text(netlist)
    proc = subprocess.run([spice, "-b", str(deck)], text=True, check=True, timeout=30,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    assert not re.search(r"(?i)failed|error:|timestep too small|aborted", proc.stdout), proc.stdout
    found = dict(re.findall(r"(?m)^([a-z_]+)\s*=\s*([-+eE.0-9]+)", proc.stdout))
    output = {key: float(found[key]) for key in MEASUREMENTS}
    assert 4.75 <= output["v_min"] <= output["v_final"] <= output["v_max"] <= 5.25, (stem, output)
    assert output["i_max"] >= output["load_peak"] >= .80, (stem, output)
    return {"vin_v": vin, "cout_effective_uf": capacitance, "inductor_uh": inductance, **output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ngspice", default="ngspice")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    source = DECK.read_text()
    with TemporaryDirectory(prefix="nxt-buck-") as temp:
        corners = [run(args.ngspice, source, Path(temp), *case) for case in
                   product((21, 24, 26), (20, 30, 44), (37.6, 47, 56.4))]
    result = {"scope": "Averaged CCM simulation from steady state",
              "v_min": min(row["v_min"] for row in corners),
              "v_max": max(row["v_max"] for row in corners),
              "corners": corners}
    data = json.dumps(result, indent=2, allow_nan=False) + "\n"
    if args.report:
        args.report.write_text(data)
    print(data, end="")


if __name__ == "__main__":
    main()
