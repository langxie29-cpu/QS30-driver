# RC009 T3 verified closure: uses D/T2/c2_verified.py sw.numbers
from dataclasses import replace
from pathlib import Path as P
import math, csv, sys
sys.path.insert(0, str(P(__file__).resolve().parents[1] / "T2"))
import c2_verified as sw

sw.BUS_OK = sw.READY = 162.2
deadline = -326700 * .95e-6 * math.log(1 - 1.223 / 3.3)

CORNERS = [
    ("nom",  sw.Design(cap=(4.7 + .1) * 1e-6)),
    ("cold", sw.Design(vin=21, l=176e-6, cap=(4.7 * 1.2 + .11) * 1e-6, freq=85e3, limit=.093, rs=.09191)),
    ("high", sw.Design(vin=26.4, l=242e-6, cap=4.7 * .8e-6, freq=115e3, dmax=.90)),
]

TA = 60.0
RTH = 50.0
TJ_TARGET = 140.0
RDS_HOT = 0.375
RDS_COLD = 0.188
RECT_I, RECT_D, RECT_V, RECT_NS = 1.19, 0.86, 173.8, 57.6

rows = []
for corner, design in CORNERS:
    d = replace(design, r_mos=RDS_HOT, efuse_r=.32,
                efuse_slew=1 / (2 * 8000 * 22e-9), c_in=1.1e-6)
    result, _ = sw.model(d, sw.Case("stable", seconds=.26, load=0.0297),
                         startup_deadline=deadline)
    rms, a2avg, poverlap = sw.numbers
    p_cond = a2avg * RDS_HOT
    p_total = poverlap + p_cond
    p_budget = (TJ_TARGET - TA) / RTH
    p_remain = p_budget - p_total
    rth_max = (TJ_TARGET - TA) / p_total if p_total > 0 else float("inf")
    rows.append(dict(corner=corner, freq_kHz=d.freq / 1e3, vin=d.vin,
                     unfiltered_rms_A=rms, mos_a2avg=a2avg,
                     poverlap_W=poverlap, pcond_hot_W=p_cond,
                     ptotal_hot_W=p_total, pbudget_W=p_budget,
                     premain_W=p_remain, rth_max_KperW=rth_max,
                     peak_v=result["peak_v"], final_v=result["final_v"],
                     trip_reason=result["trip_reason"],
                     hiccup_events=result["hiccup_events"]))
    print(f"{corner:4s} f={d.freq/1e3:.0f}k rms={rms:.4f}A A2avg={a2avg:.4f} "
          f"Povl={poverlap:.4f}W Pcond={p_cond:.4f}W Ptot={p_total:.4f}W "
          f"budget={p_budget:.3f}W remain={p_remain:.3f}W Rthmax={rth_max:.1f}K/W "
          f"peak={result['peak_v']:.1f}V final={result['final_v']:.1f}V "
          f"trip={result['trip_reason']} hic={result['hiccup_events']}")

# Conservative rectangular estimate at 115k
p_rect_sw = RECT_V * RECT_I * RECT_NS * 1e-9 * 115e3  # two edges 1/2 each, no duty factor
p_rect_cond_cold = RECT_I**2 * RDS_COLD * RECT_D
p_rect_cond_hot = RECT_I**2 * RDS_HOT * RECT_D
print(f"rect115k: Psw={p_rect_sw:.4f}W Pcond_cold={p_rect_cond_cold:.4f}W "
      f"Pcond_hot={p_rect_cond_hot:.4f}W")
# 480V gate-charge test voltage is not the real bus: scaling overlap by 480/173.8
p_480 = p_rect_sw * 480.0 / RECT_V  # scaled overlap only, not real bus
print(f"480V/0.188 input: Psw_scaled={p_480:.4f}W Pcond={p_rect_cond_cold:.4f}W "
      f"Ptot={p_480 + p_rect_cond_cold:.4f}W -> Tj={TA + RTH * (p_480 + p_rect_cond_cold):.1f}C")

out = P(__file__).resolve().parent / "verified.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)
assert out.exists() and out.stat().st_size > 0
print("wrote", out)
