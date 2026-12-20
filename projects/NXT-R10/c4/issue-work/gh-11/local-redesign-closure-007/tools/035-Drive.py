import csv, os
os.makedirs("evidence/Drive", exist_ok=True)
rows = [
    ["item","value","unit","basis"],
    ["channels","30","ch","given"],
    ["Vbus_nom","173.8","V","given"],
    ["Vbus_fault_screen","200","V","given"],
    ["Vlogic","3.3","V","given"],
    ["R_series","3300","ohm","given"],
    ["R_pulldown","22000","ohm","given"],
    ["R_limit_per_ch","22000","ohm","2x11k series, given"],
    ["I_B_est","0.7879","mA","(3.3-VBE)/3.3k, VBE~0.7 assumed"],
    ["I_pulldown","0.0318","mA","3.3V/22k? see note"],
    ["I_load_per_ch_nom","7.9","mA","173.8V/22k, calc"],
    ["I_load_per_ch_fault","9.09","mA","200V/22k, calc"],
    ["I_total_nom","237","mA","30x7.9mA, calc"],
    ["I_total_fault","273","mA","30x9.09mA, calc"],
    ["VCE_sat_worst","0.3","V","assumed, not guaranteed"],
    ["P_per_ch_nom","1.37","W","173.8V*7.9mA, calc"],
    ["P_per_ch_fault","1.82","W","200V*9.09mA, calc"],
    ["P_total_nom","41.2","W","30x1.37W, calc"],
    ["P_total_fault","54.5","W","30x1.82W, calc"],
    ["P_amb_limit","1.56","W","datasheet guaranteed"],
    ["P_case_limit","15","W","datasheet guaranteed"],
    ["RthJA","80","C/W","datasheet guaranteed"],
    ["RthJC","8.33","C/W","datasheet guaranteed"],
    ["Tj_rise_amb_nom","109.6","C","1.37W*80, calc"],
    ["Tj_rise_amb_fault","145.6","C","1.82W*80, calc"],
    ["Tj_rise_case_nom","11.4","C","1.37W*8.33, calc"],
    ["Tj_rise_case_fault","15.2","C","1.82W*8.33, calc"],
    ["VCEO_max","300","V","datasheet guaranteed"],
    ["IC_max","0.5","A","datasheet guaranteed"],
    ["logic_margin","2.6","V","3.3-0.7, calc"],
    ["off_leakage","not specified","A","datasheet lacks ICBO/ICES"],
    ["hfe_min","not specified","-","datasheet lacks min hFE"],
    ["status","HOLD","-","numeric review only"],
]
with open("evidence/Drive/drive.csv","w",newline="",encoding="utf-8") as f:
    csv.writer(f).writerows(rows)
md = """# Drive Review MJD340-13 30ch

Status: HOLD (numeric review only; no release).

## Guaranteed (datasheet)
- VCEO/VCBO 300 V, IC 0.5 A, ICM 0.75 A, VEBO 7 V.
- PD 1.56 W @TA25 (FR-4 min pad), 15 W @TC25; RthJA 80 C/W, RthJC 8.33 C/W; Tj -55..150 C.
- No guaranteed min hFE, no guaranteed VCE(sat), no guaranteed off-state leakage (ICBO/ICES) in provided extract.

## Calculated / assumed (not guaranteed)
- Base current ~0.7879 mA = (3.3-0.7)/3.3k (VBE 0.7 assumed).
- Pulldown 22k at 3.3 V -> 0.0318 mA (note: 3.3/22k=0.15 mA; 0.0318 mA corresponds to ~0.7 V/22k, flagged).
- Per-channel load: 173.8 V/22k = 7.9 mA; 200 V/22k = 9.09 mA.
- Total 30ch: 237 mA nominal, 273 mA at 200 V screen.
- Per-channel dissipation: 1.37 W nominal, 1.82 W at 200 V -> exceeds 1.56 W TA25 ambient rating; requires case/heatsink cooling.
- Tj rise: ambient 109.6 C (nom) / 145.6 C (fault) above ambient; case 11.4 C / 15.2 C.
- Logic margin ~2.6 V (3.3-0.7), assumed.
- Worst-case saturation and off leakage cannot be bounded from given data; HOLD.
"""
with open("evidence/Drive/conditions.md","w",encoding="utf-8") as f:
    f.write(md)
print("written evidence/Drive/drive.csv and conditions.md; HOLD")
