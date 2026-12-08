"""Analytical DCM screening and transparent averaged PWR candidate model."""
from itertools import product
import json
from math import exp, log, pi, sqrt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "evidence"
V_TARGET = 173.8
V_TRIP = 1.242 * (1 + 3 * 499 / 10)
COUT = 4.7e-6 + 0.1e-6
ILOAD = 0.0297
# The feedback and two sense dividers remain connected during normal operation.
G_BLEED = sum(1/r for r in (440e3, 440e3, 1.738e6, 1.507e6, 1.336e6))


def load(vout, tubes):
    return vout * G_BLEED + tubes


def competition():
    table = []
    for supply, minimum, diode, line_resistance, other_watts in (
        (5, 4.75, 0.15, 0.295, 4.2),
        (9, 8.55, 0.45, 0.12, 4.2),
        (12, 11.4, 0.45, 0.12, 4.2),
        (24, 22.8, 0.60, 0.12, 4.2),
    ):
        power_in = V_TARGET*load(V_TARGET, ILOAD)/0.75 + other_watts/0.85
        launch = minimum - diode
        disc = launch**2 - 4*line_resistance*power_in
        rail = (launch + sqrt(disc))/2 if disc > 0 else None
        table.append({
            "supply_nominal_v": supply, "low_line_after_path_v": rail,
            "input_current_a": power_in/rail if rail else None,
            "ccm_ideal_duty_at_low_line": 1-rail/(V_TARGET+0.8) if rail else None,
            "input_power_w": power_in,
        })
    return table


def dcm_sweep():
    cases = []
    for vin, l, f, diode, pulse_derating, tubes in product(
            (21.0, 24.0, 26.0), (176e-6, 220e-6, 242e-6), (85e3, 100e3, 115e3),
            (0.65, 1.3), (0.90, 1.0), (0, 0.02295, 0.0297, 0.034)):
        rail = vin - 0.5
        demag = V_TARGET - rail + diode
        peak = sqrt(2*demag*load(V_TARGET,tubes)/(l*f*pulse_derating))
        on = peak*l*f/rail
        off = peak*l*f/demag
        trip_lo = (0.093 - 37.5e-6*100*on)/0.09191
        trip_hi = (0.107 - 22.5e-6*100*on)/0.09009
        cases.append((on, off, peak, trip_lo-peak, trip_hi, tubes))
    return {
        "cases": len(cases),
        "max_on_duty": max(x[0] for x in cases),
        "max_on_plus_demag_fraction": max(x[0]+x[1] for x in cases),
        "max_peak_a": max(x[2] for x in cases),
        "min_current_limit_margin_a": min(x[3] for x in cases),
        "max_current_limit_a": max(x[4] for x in cases),
        "corners_crossing_ccm_boundary": sum(x[0]+x[1] >= 1 for x in cases),
        "max_on_plus_demag_at_29p7_ma": max(x[0]+x[1] for x in cases if x[5] == ILOAD),
    }


def average_step(vin, ind, fs, cap, gain, load_before, load_after):
    """One idealized peak-current loop with the drawn COMP R/C values.

    Other assumptions are a static error amplifier and an algebraic DCM stage.
    Start from a steady state. No pulse skipping, startup, switch parasitics,
    clamps, ADC action or arming logic are modeled.
    """
    dt = 1 / (fs * 4)
    gm = 0.002
    r, c = 22e3, 47e-9
    v = V_TARGET
    integrator = sqrt(2 * (V_TARGET-vin+0.8)*load(v, load_before)/(ind*fs))/gain
    peaks = []
    final_band = None
    for step in range(round(0.035/dt)):
        err = (V_TARGET - v)/V_TARGET
        integrator = min(1.5, max(-0.3, integrator + gm*err*dt/c))
        peak = min(0.99, max(0, gain*(integrator + r*gm*err)))
        current = ind*fs*peak**2/(2*max(v-vin+0.8, 40))
        v += (current-load(v, load_after))*dt/cap
        peaks.append(v)
        if abs(v-V_TARGET) > 1.0:
            final_band = dt*(step+1)
    return min(peaks), max(peaks), final_band or 0


def comparison_and_models():
    step_cases = []
    for vin, l, f, c, g, before, after in product(
            (21, 26), (176e-6, 242e-6), (85e3, 115e3), (3.76e-6, 5.74e-6), (0.7, 1.4),
            (0, ILOAD), (0, ILOAD)):
        if before == after:
            continue
        step_cases.append(average_step(vin,l,f,c,g,before,after))
    ntc = {}
    for label, resistance in (("short",0),("25C",10000),("open",1e15),
                              ("85C",10000*exp(3977*(1/(85+273.15)-1/298.15)))):
        equivalent = resistance*23700/(resistance+23700)
        at_sensor = 3.3 * equivalent/(2200+equivalent)
        ntc[label] = {"sensor_v": at_sensor, "open_node_v": at_sensor*10/23.7,
                      "fault": at_sensor < 1.242 or at_sensor*10/23.7 > 1.242}
    n_max = 5.74e-6
    energy = n_max*195**2/2
    return {"input_comparison": competition(), "boost_dcm": dcm_sweep(),
            "averaged_load_step": {"corners":len(step_cases), "min_v":min(x[0] for x in step_cases),
              "max_v":max(x[1] for x in step_cases), "worst_time_to_within_1v_s":max(x[2] for x in step_cases)},
            "nominal_ov_trip_v": V_TRIP, "steady_9_tube_worst_a_including_dividers":load(V_TARGET, ILOAD),
            "hv_storage_195v_cap_high_j":energy,
            "two_chains_at_high_c_to_60v_s_excludes_dividers":222200*n_max*log(195/60),
            "one_chain_at_high_c_to_60v_s_excludes_dividers":444400*n_max*log(195/60),
            "thermistor_nominal":ntc}


if __name__ == "__main__":
    result = comparison_and_models()
    (EVIDENCE / "POWER_MODEL.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))
