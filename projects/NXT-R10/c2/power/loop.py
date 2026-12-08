"""Local DCM loop return ratio with numerical switched-plant linearization."""
from cmath import exp, phase
from dataclasses import replace
from itertools import product
import csv
import json
from math import degrees, log10, pi

from switching import BLEED, Design, NEON, OUT, STRESS, TARGET, cycle


def perturb(volt, comp, load, d):
    u = d.vin - 0.55
    residual, next_v, peak, _, limit, ccm, _ = cycle(
        0, volt, u, comp, volt*BLEED+load, d, True)
    return (next_v-volt)*d.freq, residual, peak, limit or ccm


def plant(load, d):
    lo, hi = 1.1, 2.8
    if perturb(TARGET, hi, load, d)[0] <= 0:
        return {"screen": "no regulation headroom"}
    for _ in range(48):
        mid = (lo+hi)/2
        if perturb(TARGET, mid, load, d)[0] >= 0:
            hi = mid
        else:
            lo = mid
    comp = (lo+hi)/2
    residual = perturb(TARGET, comp, load, d)
    if residual[3] or abs(residual[0]) > 1e-3:
        return {"screen": "outside unsaturated DCM", "comp_v": comp, "peak_a": residual[2]}
    gain = (perturb(TARGET, comp+1e-4, load, d)[0] -
            perturb(TARGET, comp-1e-4, load, d)[0])/2e-4
    pole = (perturb(TARGET-0.01, comp, load, d)[0] -
            perturb(TARGET+0.01, comp, load, d)[0])/0.02
    return {"comp_v": comp, "plant_gain_v_per_s_per_v": gain,
            "pole_rad_s": pole, "peak_a": residual[2]}


def sweep(load, d):
    model = plant(load, d)
    if "screen" in model:
        return model, []
    rows = []
    crossing = None
    phase_crossing = None
    esr = 2.0  # assumption for the electrolytic at the crossover
    for i in range(1441):
        f = 10 ** (-1+5.60*i/1440)
        if f > d.freq/3:
            break
        s = 2j*pi*f
        comp_z = (d.rc + 1/(s*d.cc)) / (1+s*d.chf*(d.rc + 1/(s*d.cc)))
        plant_gain = model["plant_gain_v_per_s_per_v"] / (s+model["pole_rad_s"])
        response = (d.gm/TARGET * comp_z * plant_gain *
                    (1+s*d.cap*esr) * exp(-s/(2*d.freq)))
        gain_db = 20*log10(abs(response))
        angle = degrees(phase(response))
        if rows:
            previous = rows[-1]
            while angle > previous[2]+180:
                angle -= 360
            while angle < previous[2]-180:
                angle += 360
            if previous[1] >= 0 > gain_db and crossing is None:
                fraction = -previous[1]/(gain_db-previous[1])
                crossing = (previous[0]+fraction*(f-previous[0]),
                            180+previous[2]+fraction*(angle-previous[2]))
            if previous[2] >= -180 > angle and phase_crossing is None:
                fraction = (-180-previous[2])/(angle-previous[2])
                phase_crossing = -(previous[1]+fraction*(gain_db-previous[1]))
        rows.append((f, gain_db, angle))
    if crossing:
        model.update(crossover_hz=crossing[0], phase_margin_deg=crossing[1],
                     gain_margin_db_within_fsw_div3=phase_crossing)
    return model, rows


def main():
    d = Design()
    options = {"c1": replace(d, ss=22e-9, rc=22e3), "c2": d}
    named = {}
    for selection, cfg in options.items():
        for name, load in (("empty", 0), ("full", STRESS), ("neon3", STRESS+.0021),
                           ("neon12", STRESS+NEON)):
            result, rows = sweep(load, cfg)
            named[f"{selection}_{name}"] = result
            if rows:
                with (OUT/f"loop_{selection}_{name}.csv").open("w", newline="") as stream:
                    writer = csv.writer(stream, lineterminator="\n")
                    writer.writerow(("frequency_hz", "return_gain_db", "phase_deg"))
                    writer.writerows(tuple(f"{x:.7g}" for x in row) for row in rows)
    cfg = options["c2"]
    corners = []
    for vin,l,cap,freq,gm,load,limit,rc,cc in product(
            (21,26), (176e-6,242e-6), (3.76e-6,5.74e-6),
            (85e3,115e3), (0.0015,0.0025), (0,STRESS,STRESS+NEON),
            (.093,.107), (.99*cfg.rc,1.01*cfg.rc), (.8*cfg.cc,1.2*cfg.cc)):
        corner = replace(cfg, vin=vin, l=l, cap=cap, freq=freq, gm=gm, limit=limit, rc=rc, cc=cc)
        result, _ = sweep(load, corner)
        corners.append({"line_v": vin, "l_h": l, "cap_f": cap, "hz": freq, "gm_s": gm,
                        "load_a": load, "limit_v": limit, "rc_ohm": rc, "cc_f": cc, **result})
    report = {}
    for load in (0, STRESS, STRESS+NEON):
        subset = [item for item in corners if item["load_a"] == load]
        pm = [item for item in subset if "phase_margin_deg" in item]
        gm = [item for item in pm if item["gain_margin_db_within_fsw_div3"] is not None]
        report[f"{load:.4f}"] = {
            "cases": len(subset), "unsaturated_with_crossover": len(pm),
            "below_45_deg": sum(a["phase_margin_deg"] < 45 for a in pm),
            "lowest_margin_case": min(pm, key=lambda a: a["phase_margin_deg"], default=None),
            "lowest_gain_margin_within_fsw_div3_db": min(
                (a["gain_margin_db_within_fsw_div3"] for a in gm), default=None),
        }
    (OUT/"loop.json").write_text(json.dumps({"nominal": named, "corners_summary": report,
        "method": "one-cycle DCM plant derivative then continuous loop with half-cycle delay; sampled CCM and pulse skip need separate analyses"}, indent=2)+"\n")


if __name__ == "__main__":
    main()
