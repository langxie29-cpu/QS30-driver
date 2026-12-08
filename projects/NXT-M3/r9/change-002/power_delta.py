"""Only repeat the inherited input-path screen with the OLED allocation removed."""
import csv
import itertools
import math
import sys

SOURCE = 4.75
PATH = .295
PIN_MIN = 4.30
SOURCE_A = 3.0
HV_STRESS_W = 172.5 * (.0099 + .0014)
CASES = {
    "normal": (.20, .87, .76, (0, .03, .04)),
    "planning_peak": (.60, .80, 2.475, (0, .04)),
}
# 0 mA preserves the old guard band for unverified load and Wi-Fi overlap.
# 30/40 mA are historical allocations, not acquired OLED current.


def screen(total_w):
    pin = (SOURCE + math.sqrt(SOURCE**2 - 4 * PATH * total_w)) / 2
    current = total_w / pin
    limit = max(PIN_MIN, total_w / SOURCE_A, SOURCE / 2)
    return pin, current, (SOURCE - limit) * limit / total_w


def rows():
    for case, (rail_a, buck_eta, logic_w, oled_currents) in CASES.items():
        for hv_eta, oled_a in itertools.product((.65, .75, .86, .925, 1.0), oled_currents):
            delta_rail_w = 3.3 * oled_a
            delta_input_w = delta_rail_w / buck_eta
            yes = screen(HV_STRESS_W / hv_eta + logic_w)
            no = screen(HV_STRESS_W / hv_eta + logic_w - delta_input_w)
            for config, screens in (("A", 3), ("B", 1), ("C", 0)):
                yield {"case": case, "configuration": config, "screen_count": screens,
                       "hv_efficiency_assumed": hv_eta, "oled_A_assumed": oled_a,
                       "headless_3V3_A_screen": round(rail_a - oled_a, 6),
                       "headless_5V_load_W_screen": round(logic_w - delta_input_w, 6),
                       "removed_3V3_W_per_headless": round(delta_rail_w, 6),
                       "buck_loss_reduction_W_per_headless": round(delta_input_w - delta_rail_w, 6),
                       "headless_pin_V": round(no[0], 6),
                       "screened_pin_V": round(yes[0], 6) if screens else "",
                       "screened_path_drop_V": round(SOURCE - yes[0], 6) if screens else "",
                       "headless_path_drop_V": round(SOURCE - no[0], 6),
                       "headless_current_A": round(no[1], 6),
                       "headless_max_path_ohm": round(no[2], 6),
                       "total_5V_source_A_across_independent_inputs":
                           round(screens * yes[1] + (3 - screens) * no[1], 6),
                       "worst_pin_V": round(yes[0] if screens else no[0], 6),
                       "all_meet_4p30V_and_3A_screen":
                           all(pin >= PIN_MIN and amps <= SOURCE_A
                               for pin, amps, _ in ([yes] if screens else []) + ([no] if screens < 3 else []))}


if __name__ == "__main__":
    result = list(rows())
    writer = csv.DictWriter(sys.stdout, fieldnames=list(result[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(result)
