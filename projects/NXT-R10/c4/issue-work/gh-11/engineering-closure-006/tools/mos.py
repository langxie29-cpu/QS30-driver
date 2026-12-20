#!/usr/bin/env python3
# T2: STW25N60M2-EP candidate review for NXT RC006 boost (LM51551). No board edits.
import csv, json, math, os
from pathlib import Path
OUT = Path("evidence/mos"); OUT.mkdir(parents=True, exist_ok=True)
rows = []
def add(k, v, unit="", note=""):
    rows.append({"item": k, "value": v, "unit": unit, "note": note})
def rng(lo, hi, unit="", note=""):
    add("range", f"{lo:.6g}..{hi:.6g}", unit, note)

# ---- Given / datasheet (DS11482 Rev4) ----
VIN, VOUT = 24.0, 173.8
D_CCM = 1 - VIN/VOUT
add("D_CCM", round(D_CCM,6), "", "1-24/173.8; CCM only")
add("fsw", "85..115", "kHz", "R19=220k, LM51551 fsw1")
add("R24", "33 +/-1%", "ohm", "gate resistor")
add("R26", "0.091 +/-1%", "ohm", "shunt")
add("R27_C27_tau", 100*100e-12*1e9, "ns", "100R*100pF=10ns")
add("CS_th", "93..107", "mV", "VCLTH")
add("L2", "220 +/-10%", "uH", "SRR1260-221K")
add("VGS_absmax", 25, "V", "Table1")
add("ID_25C", 18, "A", "TC=25C"); add("ID_100C", 11.3, "A", "TC=100C")
add("IDM", 72, "A", "pulsed, SOA-limited")
add("PTOT_25C", 150, "W", "TC=25C")
add("RthJC", 0.83, "C/W", "Table2"); add("RthJA", 50, "C/W", "Table2")
add("RDSon_max", 188, "mOhm", "VGS=10V, ID=9A, 25C")
add("VGSth", "3.25..4.75", "V", "ID=250uA")
add("Qg_typ", 29, "nC", "VDD=480V ID=18A VGS=0..10V, typ only")
add("Qgs_typ", 6, "nC", "typ only"); add("Qgd_typ", 12, "nC", "typ only")
add("Coss_eq_typ", 255, "pF", "time-equivalent 0..480V; NOT for energy")
add("Coss_100V_typ", 56, "pF", "VDS=100V 1MHz")
add("Rg_int_typ", 7, "ohm", "typ")
add("Eoff_typ", "7uJ@2A, 8uJ@4A", "", "VDD=400V RG=4.7 VGS=10V; must NOT extrapolate")
add("dvdt_rugged", 50, "V/ns", "VDD<=480V"); add("dvdt_diode", 15, "V/ns", "ISD<=18A di/dt<=400A/us")
add("Tj_max", 150, "C", "operating")

# ---- Package / mechanical (Table 9 TO-247) ----
add("pkg_e", "5.30..5.60 (typ 5.45)", "mm", "lead pitch; board pads 5.45")
add("pkg_b", "1.0..1.40", "mm", "lead width")
add("pkg_b1", "2.0..2.40", "mm", "lead shoulder width")
add("pkg_b2", "3.0..3.40", "mm", "lead base width")
add("pkg_c", "0.40..0.80", "mm", "lead thickness")
add("pkg_D", "19.85..20.15", "mm", "vertical body height")
add("pkg_E", "15.45..15.75", "mm", "lateral body width")
add("pkg_A", "4.85..5.15", "mm", "body thickness")
add("pkg_L", "14.20..14.80", "mm", "lead length")
add("pkg_L1", "3.70..4.30", "mm", "lead shoulder length")
add("pkg_L2", 18.50, "mm", "lead to mounting plane")
add("pkg_P", "3.55..3.65", "mm", "mounting hole dia")
add("pkg_R", "4.50..5.50", "mm", "hole boss dia")
add("pkg_S", "5.30..5.70", "mm", "lead offset")
add("board_hole", 2.25, "mm", "given"); add("board_pad", 3.1, "mm", "given")
add("board_pitch", 5.45, "mm", "given; q2_pads 91.55/97.0/102.45")
# worst-case pitch vs board pad
e_min, e_max = 5.30, 5.60
add("pitch_err_max", round(max(abs(e_min-5.45), abs(e_max-5.45)),3), "mm", "lead pitch vs 5.45 board")
add("insulation_note", "GDS metal backplate", "", "TO-247 tab is drain; must insulate to heatsink; not verified here")

# ---- Electrical boundary calcs ----
# CS threshold -> peak current via R26
R26_nom, R26_tol = 0.091, 0.01
R26_lo, R26_hi = R26_nom*(1-R26_tol), R26_nom*(1+R26_tol)
CS_lo, CS_hi = 0.093, 0.107
Ipk_lo = CS_lo/R26_hi; Ipk_hi = CS_hi/R26_lo
rng(Ipk_lo, Ipk_hi, "A", "CS/R26 worst-case peak current sense")
add("Ipk_nom", round(0.100/R26_nom,3), "A", "nominal")
# slope comp
ISL_lo, ISL_hi = 22.5e-6, 37.5e-6
add("ISLOPE", "22.5..37.5", "uA", "RT=220k")
# ramp comp sensitivity: m_slope = ISLOPE*R26? (assumption) -> note
# delay sensitivity: tau=10ns, CS filter
add("CS_filter_tau", 10, "ns", "R27*C27")
add("delay_note", "10ns tau; propagation delay not in provided text", "", "missing evidence")
# L2 ripple
L_nom, L_tol = 220e-6, 0.10
L_lo, L_hi = L_nom*(1-L_tol), L_nom*(1+L_tol)
f_lo, f_hi = 85e3, 115e3
# CCM ripple dI = Vin*D/(L*f)
dI_lo = VIN*D_CCM/(L_hi*f_hi); dI_hi = VIN*D_CCM/(L_lo*f_lo)
rng(dI_lo, dI_hi, "A", "CCM ripple Vin*D/(L*f), L+/-10%, f 85..115k")
# 20W assumption only
P_out = 20.0
Iout = P_out/VOUT
add("Pout_assumed", P_out, "W", "ASSUMPTION only, not verified")
add("Iout_at_20W", round(Iout,4), "A", "assumption")
# Iin avg = Pout/(Vin*eff) unknown eff -> note
add("Iin_note", "eff unknown", "", "cannot compute without efficiency evidence")
# Qg / Miller / driver
Qg, Qgd, Qgs = 29e-9, 12e-9, 6e-9
Rdrv = 33.0  # R24 nominal, +/-1%
Rg = 7.0
Rtot = Rdrv + Rg
add("Rtot_gate", Rtot, "ohm", "R24+Rg_int (typ)")
# Pgate = Qg*Vgs*f (Vgs=10V assumed)
for Vgs in (6.5, 10.0, 11.0):
    Pg_lo = Qg*Vgs*f_lo; Pg_hi = Qg*Vgs*f_hi
    rng(Pg_lo, Pg_hi, "W", f"Pgate=Qg*Vgs*f, Vgs={Vgs}V, Qg typ only")
# Miller plateau: Vplateau ~ Vgs(th)+Qgs/Ciss? not enough; note
add("miller_note", "Qgd typ 12nC; plateau V not in text", "", "HOLD; Rdriver assumption R24=33")
# Vgs peak: driver supply unknown; external VCC 6.5/10/11V considered
for Vcc in (6.5, 10.0, 11.0):
    add(f"Vgs_at_Vcc{Vcc}", Vcc, "V", "assumed gate drive = Vcc; <25V absmax OK")
# peak current vs IDM
add("Ipk_vs_IDM", f"{Ipk_hi:.2f} vs 72", "A", "pulsed limit; SOA not verified")
# thermal: Pcond = Ipk^2*RDSon*D (rough, assumption)
for I in (Ipk_lo, Ipk_hi):
    Pc = I*I*0.188*D_CCM
    add(f"Pcond_at_{I:.2f}A", round(Pc,3), "W", "I^2*RDSon_max*D, 25C, assumption")
# switching energy: use V*I*(tr+tf)*f/2 scenario; tr/tf NOT in text -> assumption
add("tr_tf_note", "not in provided datasheet text", "", "scenario only; Eoff must not extrapolate")
for trtf_ns in (20, 50, 100):
    trtf = trtf_ns*1e-9
    Psw_lo = VOUT*Ipk_lo*trtf*f_lo/2
    Psw_hi = VOUT*Ipk_hi*trtf*f_hi/2
    rng(Psw_lo, Psw_hi, "W", f"scenario V*I*(tr+tf)*f/2, tr+tf={trtf_ns}ns ASSUMPTION")
# Eoff manual: 7uJ@2A, 8uJ@4A at 400V RG4.7 -> do NOT extrapolate
add("Eoff_note", "7uJ@2A, 8uJ@4A @400V RG4.7", "", "cannot extrapolate to 173.8V/33R; HOLD")
# Coss eq warning
add("Coss_eq_warning", "time-equivalent only", "", "NOT valid for energy; do not use for Eoss")
# SOA
add("SOA_note", "not provided in text", "", "cannot verify; HOLD")
# dv/dt
add("dvdt_note", "50V/ns rugged, 15V/ns diode", "", "actual dv/dt not measured; HOLD")
# external VCC
add("VCC_reg", "6.5..7.0", "V", "VVCC-REG; external VCC must be > target")
add("VCC_ext_consider", "6.5/10/11", "V", "considered; 6.5 at/below target -> not valid external per text")
# verdict
add("VERDICT", "HOLD", "", "insufficient evidence: tr/tf, SOA, Miller plateau, delay, efficiency, thermal path, insulation; no pass/fail asserted")


# ---- Corrected mechanical analysis ----
# Pin diagonal: sqrt(1.4^2 + 0.8^2) mm (lead width b_max=1.4, thickness c_max=0.8)
pin_diag = math.sqrt(1.4**2 + 0.8**2)
add("pin_diag", round(pin_diag,4), "mm", "sqrt(1.4^2+0.8^2) lead cross-section diagonal")
# Board hole 2.25 with -0.08 fabrication negative tolerance -> min hole 2.17
hole_min = 2.25 - 0.08
add("hole_min_fab", round(hole_min,3), "mm", "2.25 - 0.08 fab negative tolerance")
# Two-side center distance error each 0.15 mm -> worst-case radial offset
# single-side positioning 0.10 mm scenario
for label, pos_err in [("two_side_0.15_each", 0.15), ("single_side_0.10", 0.10)]:
    # worst-case radial misalignment: for two-side each 0.15 -> combined radial 0.15*sqrt(2)?
    # Use conservative radial offset = pos_err (per side) and also combined
    radial_off = pos_err
    radial_clear = (hole_min - pin_diag)/2.0 - radial_off
    add(f"radial_clear_{label}", round(radial_clear,4), "mm",
        f"((hole_min - pin_diag)/2) - {pos_err} radial offset; verify >=0")
# Shoulder cannot enter hole -> needs Z-direction stop/limit
add("shoulder_z_limit", "REQUIRED", "", "lead shoulder b1 2.0..2.4 cannot enter hole; Z-axis seating/limit needed")
# D = vertical height, E = lateral body width (correct orientation)
add("pkg_D_vertical", "19.85..20.15", "mm", "D is vertical height")
add("pkg_E_lateral", "15.45..15.75", "mm", "E is lateral body width")
add("mech_verdict", "HOLD", "", "radial clearance and Z-limit must be verified; no board change")

# ---- Miller plateau / driver / switching overlap ----
# Assumptions (unproven): Miller plateau 5V, Rdriver=2 ohm, Rg_int 7 + R24 33 = 40 ohm total
Rdriver = 2.0
Rg_total = 7.0 + 33.0
Rgate_tot = Rdriver + Rg_total
Qgd = 12e-9
Vplateau = 5.0
add("Rdriver_assumed", Rdriver, "ohm", "ASSUMPTION")
add("Rg_total", Rg_total, "ohm", "Rg_int 7 + R24 33")
add("Rgate_tot", Rgate_tot, "ohm", "Rdriver + Rg_total (assumption)")
add("Vplateau_assumed", Vplateau, "V", "ASSUMPTION Miller plateau 5V")
add("Qgd_typ", Qgd, "nC", "typ only")
# Plateau time t = Qgd * Rgate_tot / Vplateau (approx, current = Vplateau/Rgate_tot)
t_plateau = Qgd * Rgate_tot / Vplateau
add("t_plateau", t_plateau*1e9, "ns", "Qgd*Rgate_tot/Vplateau, ASSUMPTION")
# Overlap loss at 100kHz: P = 0.5*V*I*(t_on+t_off)*f, assume t_on=t_off=t_plateau
for Vcc in (6.5, 10.0, 11.0):
    # gate current during plateau ~ (Vcc - Vplateau)/Rgate_tot
    Ig = (Vcc - Vplateau)/Rgate_tot
    t_pl = Qgd/Ig if Ig>0 else float("nan")
    add(f"t_plateau_Vcc{Vcc}", round(t_pl*1e9,2) if not math.isnan(t_pl) else "N/A", "ns",
        f"Qgd/((Vcc-Vplateau)/Rgate_tot), Vcc={Vcc}V ASSUMPTION")
    if not math.isnan(t_pl):
        for Ipk in (Ipk_lo, Ipk_hi):
            Pov = 0.5*VOUT*Ipk*(2*t_pl)*100e3
            add(f"Poverlap_Vcc{Vcc}_I{Ipk:.2f}", round(Pov,3), "W",
                "0.5*V*I*(t_on+t_off)*100kHz, t_on=t_off=t_plateau ASSUMPTION")
# Thermal sensitivity: dP/dTj via RDSon tempco ~0.5%/C (assumption)
add("thermal_sens_note", "RDSon tempco ~0.5%/C ASSUMPTION", "", "not verified; HOLD")
# Parasitic L: 10/50 nH, current change 1.2A/20ns
di_dt = 1.2/20e-9
for L in (10e-9, 50e-9):
    Vspike = L*di_dt
    add(f"Vspike_L{L*1e9:.0f}nH", round(Vspike,2), "V",
        "L*di/dt, di=1.2A dt=20ns ASSUMPTION")
# Missing evidence flags
add("missing_evidence", "tr/tf, SOA, Miller plateau, delay, efficiency, thermal path, insulation, ESR@100kHz", "",
    "HOLD; CS threshold is NOT true peak current; no pass/fail promise")

with open(OUT/"mos_review.csv","w",newline="") as f:
    w = csv.DictWriter(f, fieldnames=["item","value","unit","note"]); w.writeheader(); w.writerows(rows)
print("wrote", OUT/"mos_review.csv", len(rows), "rows")
