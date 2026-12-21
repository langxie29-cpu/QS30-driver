"""Cycle-resolved current-mode boost model from the C1 PWR netlist.

Tracks physical inductor/capacitor states during MOSFET on, diode conduction
and DCM idle. Controller IC, eFuse and wiring are transparent approximations.
"""
from dataclasses import dataclass, replace
from math import exp
from pathlib import Path
import csv
import json

OUT = Path(__file__).resolve().parents[1] / "evidence"
TARGET = 173.8
OVP = 1.242 * 150.7
READY = 1.242 * 133.6
BUS_OK = READY
ARM_MS = 10.0
BLEED = sum(1 / r for r in (440e3, 440e3, 1738e3, 1507e3, 1336e3))
STRESS = 0.0297
NEON = 0.012 * 0.7  # 12 × 0.7 mA worst candidate
WIRE = 0.12


@dataclass(frozen=True)
class Design:
    vin: float = 24
    l: float = 220e-6
    cap: float = 4.8e-6
    freq: float = 100e3
    rs: float = 0.091
    rc: float = 33e3
    cc: float = 47e-9
    chf: float = 100e-12
    ss: float = 470e-9
    ss_i: float = 10e-6
    gm: float = 0.002
    slope: float = 0.003
    limit: float = 0.100
    dmax: float = 0.93
    vfd: float = 0.85
    r_l: float = 0.58
    r_mos: float = 1.45
    efuse_r: float = 0.16
    efuse_slew: float = 1 / (8e3 * 22e-9)
    efuse_trip_a: float = 12 / 24.9
    efuse_delay: float = 0.035  # illustrative thermal latch time, swept in faults
    aux_5v_a: float = 0.0
    c_in: float = 4.7e-6
    loss_latch: bool = True


@dataclass(frozen=True)
class Case:
    name: str
    load: float = 0
    step: float | None = None
    end_load: float = 0
    vin_step: float | None = None
    vin_after: float = 24
    fault: str = ""
    fault_at: float = 0.125
    early_enable: bool = False
    seconds: float = 0.160
    short_resistance_ohm: float = 47


def flow(i, v, u, time, d, output_load, switch_on):
    """Advance one conduction interval in midpoint form with frozen input."""
    if time <= 0:
        return i, v, 0.0
    loss = d.r_l + (d.r_mos + d.rs if switch_on else 0.12)
    iv_drop = 0 if switch_on else v + d.vfd
    current_rate = (u - iv_drop - loss * i) / d.l
    v_mid = max(0, v + time * ((0 if switch_on else i) - output_load) / (2*d.cap))
    i_mid = i + time * current_rate / 2
    i_end = i + time * (u - (0 if switch_on else v_mid+d.vfd) - loss * i_mid) / d.l
    stopped_at = time
    if i_end < 0:
        stopped_at = time * i / (i - i_end)
        i_end = 0.0
        i_mid = i / 2
    q = i_mid * stopped_at
    return i_end, max(0, v+((0 if switch_on else q)-time*output_load)/d.cap), q


def cycle(i, v, u, comp, load, d, switching, jam=False):
    period = 1/d.freq
    loss = d.r_l + d.r_mos + d.rs
    m = (u-loss*i)/d.l
    # First-order comparator crossing using starting current/slope, physical
    # RLC states evolve separately. Typical 65 ns propagation + 10 ns CS RC.
    pwm = (0.142 * comp - 0.17 - d.rs*i)/(max(0, m)*d.rs + (d.slope+0.040)*d.freq)
    limit = (d.limit - d.rs*i)/(max(0, m)*d.rs + d.slope*d.freq)
    hit = switching and 0 < limit <= min(pwm, d.dmax*period)
    if jam:
        on = period
    elif switching and pwm > 0:
        on = min(d.dmax*period, max(75e-9, min(pwm, limit)+75e-9))
    else:
        on = 0.0
    i, v, q_on = flow(i, v, u, on, d, load, True)
    peak = i
    if i > 0 or u > v + d.vfd:
        i, v, q_off = flow(i, v, u, period-on, d, load, False)
    else:
        v, q_off = max(0, v-(period-on)*load/d.cap), 0.0
    return i, v, peak, (q_on+q_off)*d.freq, hit, i > 1e-5 and on > 0, on*d.freq


def model(d, c, *, startup_deadline=None):
    period = 1/d.freq
    i = v = u = ss = 0.0
    integ = comp = 1.10
    spike = 0.0
    latch = False
    ef_latch = False
    input_current = 0.0
    limited = consecutive_ok = hiccup = 0
    hiccup_start_count = 0
    ef_limit_elapsed = 0.0
    above_since = 0.0
    below_since = 0.0
    seen_bus = False
    trip_reason = None
    trip_time = ready_at = first_reg = last_outside = None
    t_load = None
    clip_cycles = ccm_cycles = 0
    peak_i = peak_bus = 0.0
    post_min, post_max = float("inf"), 0.0
    steady = []
    rows = []
    fault = ""
    ramp = 0.0
    was_active = False
    bias_delay = 0.0
    ready_run = 0.0
    armed = False
    early_req_cleared = False
    load_enabled = False
    load_latched = False
    global numbers
    cap_sq=on_sq=switch_p=cnt=0
    for n in range(round(c.seconds*d.freq)):
        t = n*period
        vin = (c.vin_after if c.vin_step is not None and t >= c.vin_step else d.vin)
        # Input values are before series diode, wire and eFuse. Buck reflected
        # auxiliary load is added to source droop, not HV output current.
        aux = 5*d.aux_5v_a/(0.85*vin)
        rail = max(0, vin-0.50-WIRE*(input_current+aux))
        if c.fault and t >= c.fault_at:
            fault = c.fault
        welded = fault == "forced_ovp_with_weld"
        source_on = (not latch and not ef_latch and 17.9 < rail < 27.6) or welded
        source_target = max(0, rail-d.efuse_r*input_current)
        if source_on:
            ramp += d.efuse_slew*period
            setpoint = min(source_target, ramp)
            if input_current <= d.efuse_trip_a or welded:
                u = setpoint
            else:
                u = max(0, min(setpoint, u+(d.efuse_trip_a-input_current)*period/d.c_in))
        else:
            u = max(0, u-input_current*period/d.c_in) * exp(-period/0.030)
            ramp = 0
        active = (u > (18.2 if was_active else 19.5) and not latch and not hiccup
                  and fault != "external_inhibit")
        was_active = active
        if active:
            bias_delay += period
            if bias_delay >= 50e-6:
                ss = min(1.06, ss+d.ss_i*period/d.ss)
        else:
            ss, integ, comp, spike, bias_delay = 0.0, 1.10, 1.10, 0.0, 0.0
        fb = v/TARGET if fault != "fb_open_high_side" else 0.0
        demand = min(ss, 1.0)
        error = demand-fb
        if active:
            gmi = min(180e-6, max(-180e-6, d.gm*error))
            integ = min(2.8, max(1.10, integ+gmi*period/d.cc))
            # HF pole rolls off proportional path, not the integrator.
            alpha = 1-exp(-period/(d.rc*d.chf))
            spike += alpha*(gmi*d.rc-spike)
            comp = min(2.8, max(1.10, integ+spike))
        load = c.end_load if c.step is not None and t >= c.step else c.load
        if v >= READY and not latch:
            above_since += period
        else:
            above_since = 0
        # T2: hardware READY = actual per-cycle bus v >= U13 BUS_OK threshold.
        hw_ready = (v >= BUS_OK) and not latch and not (c.name=="ready_loss" and t>=0.180)
        if hw_ready:
            ready_run += period
        else:
            ready_run = 0.0
        if c.early_enable:
            early_req = True
        else:
            early_req = False
        if hw_ready and ready_run >= ARM_MS*1e-3 and not armed:
            armed = True
        # early request must be withdrawn before a new request can load
        if armed and not early_req:
            early_req_cleared = True
        if armed and early_req_cleared and not early_req and not load_latched and ready_run >= 0.011:
            load_enabled = True
        if not hw_ready and armed:
            load_enabled = False
            load_latched = True
            if trip_reason is None:
                trip_reason = "ready_lost_load_off"
        tubes = load if (load_enabled and not latch and not load_latched) else 0.0
        out_load = v*BLEED + tubes
        if fault == "short_47r":
            out_load += v/c.short_resistance_ohm
        if fault == "one_bleeder_open":
            out_load -= v/440e3
        switching = active and fb < 1.10
        jam = fault == "mosfet_stuck_on" and u > 0
        i0=i
        i, v, peak, input_current, hit, ccm, duty = cycle(i,v,u,comp,out_load,d,switching,jam)
        if t>=c.seconds-.020:
            frac=min(1-duty,peak*d.l*d.freq/max(.1,v+d.vfd-u)) if i<=1e-8 else 1-duty
            cap_sq+=frac*(peak**2+peak*i+i*i)/3-frac*(peak+i)*out_load+out_load**2
            on_sq+=duty*(i0*i0+i0*peak+peak**2)/3
            if duty>0:switch_p+=.5*v*(i0+peak)*57.6e-9*d.freq
            cnt+=1
        if hit:
            limited += 1
            clip_cycles += 1
            consecutive_ok = 0
        else:
            consecutive_ok += 1
            if consecutive_ok >= 8:
                limited = 0
        if hiccup:
            hiccup -= 1
        if limited >= 64:
            limited = 0
            hiccup = 32768
            hiccup_start_count += 1
        if source_on:
            overload = input_current >= d.efuse_trip_a
            # Accumulate an overload exposure proxy with a cooling time, not a
            # manufactured fixed latch timer. The real TPS26600 uses thermal trip.
            if overload:
                ef_limit_elapsed += period
            else:
                ef_limit_elapsed *= exp(-period/0.050)
            if ef_limit_elapsed >= d.efuse_delay:
                ef_latch = True
        if not latch:
            seen_bus |= above_since >= 0.00015
            below_since = below_since+period if seen_bus and v < READY else 0.0
            if v >= OVP:
                trip_reason = "ovp"
            elif fault in {"lid_open", "thermal_open", "forced_ovp_with_weld"}:
                trip_reason = fault
            elif d.loss_latch and below_since >= 0.0002:
                trip_reason = "established_bus_lost"
            elif startup_deadline is not None and not hw_ready and not seen_bus and t >= startup_deadline:
                trip_reason = "startup_deadline"
            if trip_reason:
                latch, trip_time = True, t
        if ready_at is None and v >= READY and not latch:
            ready_at = t
        if first_reg is None and v >= TARGET-1.0 and not latch:
            first_reg = t
        change = max([e for e in (c.step, c.vin_step, c.fault_at if c.fault else None) if e is not None] or [0.115])
        if t >= change:
            post_min, post_max = min(post_min, v), max(post_max, v)
            if not 171 <= v <= 177:
                last_outside = t
        if t >= c.seconds - 0.002:
            steady.append(v)
        peak_i, peak_bus = max(peak_i, peak), max(peak_bus, v)
        ccm_cycles += ccm
        if tubes > 0 and t_load is None:
            t_load = t
        if n % 20 == 0:
            rows.append((t, rail, u, v, peak, comp, i, duty, int(latch), int(ef_latch), hiccup, tubes))
    numbers=(max(0,cap_sq/cnt)**.5,on_sq/cnt,switch_p/cnt)
    return {
        "ready_ms": None if ready_at is None else 1000*ready_at,
        "reg_ms": None if first_reg is None else 1000*first_reg,
        "post_window_min_v": post_min, "post_window_max_v": post_max,
        "last_outside_171_177_ms": None if last_outside is None else 1000*last_outside,
        "steady_min_v": min(steady), "steady_max_v": max(steady),
        "steady_pp": max(steady)-min(steady),
        "peak_v": peak_bus, "peak_i": peak_i, "limiting_cycles": clip_cycles,
        "ccm_cycles": ccm_cycles, "hiccup_events": hiccup_start_count, "efuse_latch": ef_latch,
        "independent_trip_ms": None if trip_time is None else 1000*trip_time, "trip_reason": trip_reason,
        "final_v": rows[-1][3],
        "t_load_ms": None if t_load is None else 1000*t_load,
    }, rows


