# Drive Review MJD340-13 30ch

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
