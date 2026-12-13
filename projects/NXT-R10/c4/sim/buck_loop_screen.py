"""Independent linearized C4 buck loop screen using the TI power-stage transconductance."""
import cmath
from itertools import product
import json
import math

GMEA = 310e-6
GMPS = 10.5
BETA = 10 / 62.3
SWITCHING_HZ = 1000 * (206033 / 402)**(1 / 1.0888)
RCOMP, CCOMP, C_HF = 10e3, 22e-9, 105.71e-12


def loop_gain(frequency, load, ceramic, bulk, bulk_esr, delay_periods):
    s = 2j * math.pi * frequency
    zceramic = .008 + 1 / (s * ceramic)
    zbulk = bulk_esr + 1 / (s * bulk)
    zout = 1 / (1 / load + 1 / zceramic + 1 / zbulk)
    zcomp = 1 / (1 / (RCOMP + 1 / (s * CCOMP)) + s * C_HF + 1 / 103e6)
    # Exposes an assumed power-stage pole and added delay as independent sensitivity.
    inner = cmath.exp(-s*delay_periods/SWITCHING_HZ) / (1 + s/SWITCHING_HZ)
    return GMEA * zcomp * GMPS * inner * zout * BETA


def crossing(case):
    frequencies = [100 * 10**(i / 400) for i in range(1340)]
    prior_f = frequencies[0]
    prior = abs(loop_gain(prior_f, *case))
    for f in frequencies[1:]:
        gain = abs(loop_gain(f, *case))
        if gain <= 1 < prior:
            fraction = math.log(prior) / math.log(prior / gain)
            crossover = prior_f * (f / prior_f)**fraction
            phase_deg = math.degrees(cmath.phase(loop_gain(crossover, *case)))
            if phase_deg > 0:
                phase_deg -= 360
            return {"load_ohm": case[0], "ceramic_uf": case[1]*1e6, "bulk_uf": case[2]*1e6,
                    "bulk_esr_ohm": case[3], "extra_delay_periods": case[4],
                    "crossover_hz": crossover, "phase_margin_deg": 180 + phase_deg}
        prior_f, prior = f, gain
    raise ValueError(f"No crossing for {case}")


if __name__ == "__main__":
    cases = [crossing(corner) for corner in product(
        (6.0, 26.3, 50.0), (20e-6, 44e-6), (80e-6, 120e-6), (.085, .3, .6), (0, .5, 1))]
    print(json.dumps({"scope": "Linearized CCM loop screen; gm values from TI, averaged inner pole and sampling delay assumed",
                      "switching_hz_from_rt": SWITCHING_HZ,
                      "min_phase_margin_deg": min(c["phase_margin_deg"] for c in cases),
                      "max_crossover_hz": max(c["crossover_hz"] for c in cases),
                      "below_45_deg": sum(c["phase_margin_deg"] < 45 for c in cases),
                      "cases": cases}, indent=2))
