# NXT-HANDOVER-001 - 77-pair clearance qualification audit

**Result: 77 / 77 HOLD.** 0 qualified, 0 waived, 0 ECRs approved, `release = false`.
The 2.000 mm value is a **project screening threshold only**; it is not a KiCad DRC
rule, a manufacturer rating or a certified insulation requirement.

| Item | Value |
|---|---|
| Task | shared team-board `task-1` (NXT-HANDOVER-001) |
| Evidence scope | local workspace only (`D:\PROJECTS\NXT`); no remote host, no Git worktree, no network |
| Write scope | `work/deliverables/qualification/` only; no PCB, footprint, rule, BOM, net or source file was modified |
| Audit date | 2026-12-18 |
| Deliverables | `all-77-pairs.csv`, `AUDIT.md`, `build_audit.py`, `verification.json` |
| Automated checks | 1285 / 1285 passed (`build_audit.py`; details in `verification.json`) |

## 0. Headline counts

| Dimension | DRV | PWR | Total |
|---|---:|---:|---:|
| Pair rows | 60 | 17 | **77** |
| Reference designators | 30 (Q2-Q31) | 16 | **46** |
| Distinct pads | 90 | 33 | **123** |
| Actual bbox gap (mm) | 1.11018 x 60 | 0.635 x 2; 1.900 x 1; 1.800 x 14 | min 0.635, max 1.900 |
| Shortfall to 2.000 mm | 0.88982 x 60 | 1.365 x 2; 0.100 x 1; 0.200 x 14 | min 0.100, max 1.365 |
| Installed-pair weight | 180 (60 x 3) | 17 (17 x 1) | **197** |
| Build-plan pair weight | 300 (60 x 5) | 34 (17 x 2) | **334** |
| Decision/Status | HOLD 60/60 | HOLD 17/17 | **HOLD 77/77** |

The weights come from the `installed_count` / `pcb_count` columns of
`work/r003/pkg/NON-RELEASE/dfm-02/exposure.csv`: DRV is installed on 3 boards and
planned for 5 bare boards; PWR is installed on 1 board and planned for 2. They are
propagation counts for the same 77 pair rows, not additional pair rows. The
`exposure.py` producer asserts the same totals (77, 197, 334).

The 77 rows are **pair incidences**, not 77 separate components: 46 reference
designators and 123 pads are involved. DRV Q2.3 (collector) participates in two
pairs per transistor; PWR Q2.2 (/BOOST_SW) participates in two pairs. That is why
77 > 46.

---

## 1. Method, inputs and reproducibility

### 1.1 Inputs read

Primary qualification inputs (local, authoritative for this task):

* `work/r003/pkg/qualification/DRV-pairs.csv` - 60 HOLD rows, one per pair, with
  `ref,pinA,pinB,netA,netB,mpn,gap_mm,shortfall_mm,gate,prior,screen_V,decision,missing`.
* `work/r003/pkg/qualification/PWR-pairs.csv` - 17 HOLD rows, one per pair, with
  `ref,pinA,pinB,netA,netB,mpn,gap_mm,shortfall_mm,gate,normal_V_195,normal_mW_195,one_short_V_195,one_short_mW_195,open_envelope_V,decision,missing`.
* `work/r003/pkg/qualification/R14-sources.json` - 55-source R14.2-R14.6 inheritance
  index (commit `6aa285f6b398858c3dc49c91c3a772c99c8054e1`).
* `work/r003/pkg/qualification/Buck.csv` - 4 adjacent Buck HOLD rows; **not** part of
  the 77 clearance pairs (see section 5.6).
* `work/r003/pkg/qualification/superseded-q2/NOTICE.md` - marks the historical q2
  files as erroneous and forbidden as audit basis (see section 5.6).

Geometry / rule context:

* `work/r003/pkg/NON-RELEASE/dfm-02/exposure.csv` - 77 rows joining board, pads, nets,
  MPN, footprint, gap, shortfall, counts and `gate=HOLD`.
* `work/r003/pkg/NON-RELEASE/dfm-02/DRV.json` (402 lands) and `PWR.json` (371 lands):
  `lands` rows are `[padID, net, x, y, w, h]` in mm, `(x, y)` = top-left corner of the
  axis-aligned pad bounding box.
* `work/r003/pkg/NON-RELEASE/dfm-02/DRV.review.json` and `PWR.review.json` - the
  screened pair lists (`release:false`).
* `work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/drv-dfm/audit.py`
  (`SCREEN_MM = 2.0`), `pwr-dfm/audit.py` (`THRESHOLD_MM = 2.0`), and
  `drv-dfm/review.json` / `pwr-dfm/review.json`.
* `work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/dfm/REVIEW.md` (2026-12-15
  issue-work DFM review; DRV/PWR paragraph at L17).
* `work/r003/pkg/工程决策.md` and `work/r003/pkg/复核报告.md` - design
  decisions and execution review for this delivery.
* `work/repo/projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3/dfm/screen.csv` - R3
  screen table; the same 77 pairs and gaps as the current inputs.
* `work/repo/projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3/dfm/REVIEW.md` -
  earlier R3 screening narrative.
* `work/r003/pkg/boards.json` and `work/r003/pkg/NON-RELEASE/evidence/{CTRL,PANEL,DRV,PWR}/readback/{drc.json,erc.json}`
  - KiCad 9.0.2 readback used in section 6.

### 1.2 Geometry recomputation

For every pair, `build_audit.py` recomputed the Euclidean minimum gap between the
two axis-aligned land bounding boxes from the `lands` rows of `dfm-02/{DRV,PWR}.json`:

```
dx = max(0, xA - (xB + wB), xB - (xA + wA))
dy = max(0, yA - (yB + hB), yB - (yA + hA))
gap = hypot(dx, dy)
shortfall = 2.000 - gap
```

This is the same formula used by `drv-dfm/audit.py` / `pwr-dfm/audit.py` and the
corrected Q2 review (`NON-RELEASE/tasks/q2/review.md` section 2). For the DRV pairs
the pads are diagonal (`dx = 1.10`, `dy = 0.15`); for the PWR pairs `dy = 0`.
All values are in mm.

Recomputation result: **77 / 77 pairs matched** the input `gap_mm` / `shortfall_mm`
and both review JSONs. Maximum absolute difference between a recomputed gap and a
reported 5-decimal value was **1.66e-7 mm** (DRV coordinate rounding at 1e-6 mm); PWR
matched exactly. No pair was dropped, added, collapsed or reordered away from the
input order.

### 1.3 Cross-source consistency checks

The audit verified all of the following (1285 assertions in `verification.json`):

* `DRV-pairs.csv` has exactly 60 data rows; `PWR-pairs.csv` has exactly 17; total 77.
* `exposure.csv` has exactly 77 rows and its `(board, pad1, pad2)` set equals the
  union of the two input pair files; nets, MPNs, footprints and gaps agree.
* The 77 pairs equal `DRV.review.json` / `PWR.review.json` and
  `drv-dfm/review.json` / `pwr-dfm/review.json` (gaps and shortfalls).
* The 77 pairs equal `gh-8-148463a7c/r3/dfm/screen.csv` exactly (same boards, pad
  pairs and bbox gaps), i.e. the screening cluster is unchanged since R3.
* Every pair links pads of the **same reference designator and same footprint**
  (77/77); both nets are distinct; nets in CSV equal the nets in `lands`; MPN and
  footprint equal the board `BOM.csv`.
* DRV `prior` column maps current Q2-Q31 to R14.6 Q1-Q30 (`Q(n)` -> `Q(n-1)`); all
  30 mappings verified. The three DRV banks each have exactly 20 pairs.
* Weight totals are 197 installed pairs and 334 build-plan pairs.
* Packaged `NON-RELEASE/dfm-02/{exposure.csv, DRV.json, PWR.json, DRV.review.json, PWR.review.json}`
  are byte-identical to `routing-002/candidate-02/dfm/*` (same 77 land pairs, no pad
  change from the routing increment).
* Every `gate` field in the inputs is `HOLD`; every output `Decision/Status` is
  `HOLD`; 0 `PASS`, 0 waivers, 0 approved ECRs.

`build_audit.py` reads only local inputs and writes only `all-77-pairs.csv`,
`verification.json` (and does not touch `AUDIT.md`). Re-run from this directory:

```
python build_audit.py
```

### 1.4 Output CSV columns

`all-77-pairs.csv` contains the 15 required columns in the requested order, followed
by 6 traceability columns:

| # | Column | Meaning |
|---:|---|---|
| 1-6 | `PCB`, `Reference`, `Pad A`, `Pad B`, `Net A`, `Net B` | Board and pair identity from the input rows / `lands` |
| 7 | `Actual clearance` | Axis-aligned land-bbox gap `gap_mm` in mm (see section 1.2); **not** a creepage/clearance measurement |
| 8 | `Required clearance (2.000 mm screening requirement)` | `2.000` mm project screening threshold for every row (section 2) |
| 9 | `Rule source` | Local files carrying the 2.000 mm screen and the no-waiver / no-rule-change record |
| 10 | `Footprint source` | Land boxes (from `dfm-02/*.json`), footprint name (`exposure.csv`), local footprint file where held, BOM |
| 11 | `Datasheet source` | Explicitly says what is NOT held locally; R14 index path when applicable; no ratings invented |
| 12 | `Root cause` | Footprint-internal nominal pad geometry / pitch arithmetic; same ref, not routing or placement |
| 13 | `Proposed correction` | Candidate engineering action, evidence to close, ECR / HV sign-off; no approved change claimed |
| 14 | `Verification result` | Geometry recheck result plus the qualification verdict (`HOLD`) |
| 15 | `Decision/Status` | `HOLD` for all 77 rows |
| 16 | `MPN` | Manufacturer part number from `exposure.csv` / BOM |
| 17 | `Shortfall (mm)` | `2.000 - gap` from the input `shortfall_mm` |
| 18 | `Prior R14.6 ref` | Old R14.6 reference for DRV (Q1-Q30); blank for PWR |
| 19 | `Missing evidence` | Missing-evidence list; retains the input `missing` content in English |
| 20 | `Source row` | Exact input file and 1-based CSV line of the pair (e.g. `DRV-pairs.csv L2`) |
| 21 | `Evidence refs` | Additional exact local evidence paths used for the row |

Row order is `DRV-pairs.csv` order (Q2.1-Q2.3, Q2.2-Q2.3, Q3.1-Q3.3, ... Q31.2-Q31.3)
followed by `PWR-pairs.csv` order (Q2 pairs, C32, C33, R29, R30, R31, R33, R34, R35,
R37, R38, R39, R45, R46, R47, R48).

### 1.5 Fingerprints of the main local evidence files

First 16 hex digits of SHA-256; the complete 64-hex digests for 30 cited source files
are in `verification.json` under `source_sha256`.

| Local evidence file | Role | SHA-256 (first 16) |
|---|---|---|
| `work/r003/pkg/qualification/DRV-pairs.csv` | primary 60-row HOLD input | `bb03f984e3fc506e` |
| `work/r003/pkg/qualification/PWR-pairs.csv` | primary 17-row HOLD input | `6486feea14e7ce05` |
| `work/r003/pkg/qualification/R14-sources.json` | 55-source R14 index | `a476753943f3c8d8` |
| `work/r003/pkg/qualification/Buck.csv` | adjacent Buck HOLD (excluded from 77) | `4fa9cfd3e1f3606d` |
| `work/r003/pkg/NON-RELEASE/dfm-02/exposure.csv` | 77-row joined exposure table | `bfee5892c1792c87` |
| `work/r003/pkg/NON-RELEASE/dfm-02/DRV.json` | DRV land boxes, 402 rows | `8f65b721d038b733` |
| `work/r003/pkg/NON-RELEASE/dfm-02/PWR.json` | PWR land boxes, 371 rows | `62558e019dab176a` |
| `work/r003/pkg/NON-RELEASE/dfm-02/DRV.review.json` | DRV pair screen, `release:false` | `bf92f3f64ffdf302` |
| `work/r003/pkg/NON-RELEASE/dfm-02/PWR.review.json` | PWR pair screen, `release:false` | `646a1a9aa4e93876` |
| `work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/drv-dfm/audit.py` | DRV screen (`SCREEN_MM=2.0`) | `f4c122afa704f3b5` |
| `work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/pwr-dfm/audit.py` | PWR screen (`THRESHOLD_MM=2.0`) | `56ed64bdfcee7347` |
| `work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/dfm/REVIEW.md` | DRV/PWR review, 2 mm screen | `71ae297a56cf1b7d` |
| `work/r003/pkg/工程决策.md` | design decisions | `83896fd5223b1401` |
| `work/r003/pkg/复核报告.md` | execution review / counts | `fa265ac95ea68cbc` |
| `work/r003/pkg/NON-RELEASE/cad/DRV/Issue7.pretty/Jingdao_MMBTA42_nominal.kicad_mod` | DRV footprint source | `d9b03fb2f1a8e258` |
| `work/r003/pkg/NON-RELEASE/tasks/q2/review.md` | corrected Q2 review | `8c6e602e3afc5ffb` |
| `work/r003/pkg/NON-RELEASE/tasks/q2/result.json` | corrected Q2 result, HOLD | `76bd40b238cc8a78` |
| `work/r003/pkg/qualification/superseded-q2/NOTICE.md` | forbids use of old q2 files | `5123a6941906b709` |
| `work/r003/pkg/boards.json` | per-board DRC/ERC/qualification summary | `a742b7073d1b748d` |
| `work/repo/projects/NXT-R10/c4/issue-work/gh-8-148463a7c/r3/dfm/screen.csv` | earlier R3 screen, same 77 pairs | `df71b9bc6f3067b1` |
| `work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/evidence/geometry.json` | earlier track-to-pad lower bounds | `bbd88aa808be4c7d` |
| `work/r003/pkg/NON-RELEASE/evidence/{CTRL,PANEL,DRV,PWR}/readback/drc.json` | KiCad DRC readback | `abcc43b5`, `02e6df10`, `2e401354`, `7bca9454` |

No file under `D:\PROJECTS\NXT` outside `work/deliverables/qualification/` was written
by this task.

---

## 2. What the 2.000 mm "required clearance" is - and is not

The inputs and the audit scripts define the screening rule as follows:

* `drv-dfm/audit.py` sets `SCREEN_MM = 2.0` and lists every pair of distinct-net lands
  (at least one net matched by its HV-net regex) whose rectangle gap is **strictly
  below 2 mm**.
* `pwr-dfm/audit.py` sets `THRESHOLD_MM = 2.0` with the same strict `< 2 mm` rule and
  the same style of net-whitelist regex.
* `dfm/REVIEW.md` L17 states: "DRV 60 pairs, PWR 17 pairs, each record is pad 1, pad 2,
  outline distance, gap to 2 mm"; "the 2 mm screening limit was not reduced and no
  waiver was added".
* `工程决策.md` calls it the "2 mm project screening line" and states the DRV
  60-pair nominal gap is 0.88982 mm below it.
* `dfm/REVIEW.md` L3 records that the project default clearance is 0.20 mm and the
  project rules were not modified. `drv-dfm/audit.py` and `pwr-dfm/audit.py`
  docstrings explicitly say the screen is **not** a design-rule check, **not** a
  clearance sign-off, makes **no** HV qualification claim, and that "2 mm is the
  screening threshold only; it is not a rule value".

Therefore the `Required clearance (2.000 mm screening requirement)` column means
exactly: the project's 2.000 mm geometric screen for the listed nets. It is not:

* a KiCad DRC net-class rule (KiCad's configured clearance is 0.20 mm);
* a manufacturer terminal-to-terminal or package clearance requirement;
* a creepage/clearance table value from any standard;
* a certification, approval or release criterion.

The screen only sees the axis-aligned land **bounding boxes** for nets matched by a
name-prefix regex. It does not model terminal leads, real land shape, solder, paste,
coating, pollution, housing, voltage difference, fault potential, creepage path or
manufacturing tolerance. All `Actual clearance` numbers are nominal bbox gaps and
must not be used to infer an insulation class. The mitigation for each pair is
therefore engineering evidence plus a formal decision - not a numeric comparison
alone.

No waiver, rule reduction, pad edit or BOM change was recorded in the local evidence.
`复核报告.md` and `dfm/REVIEW.md` L17 explicitly confirm the 2 mm limit was not
reduced and no waiver was added.

---

## 3. Clustering and geometry

### 3.1 DRV: 60 pairs = 30 identical MMBTA42 transistors x 2 pairs each

All 60 DRV pairs are the same intra-footprint land geometry repeated across 30
references in three banks of ten:

| Bank | References | Pairs | Collector net group | Base nets | Emitter |
|---|---|---:|---|---|---|
| K1 | Q2-Q11 | 20 | `/K1_0` .. `/K1_9` | `/B1_0` .. `/B1_9` | `/GND` |
| K2 | Q12-Q21 | 20 | `/K2_0` .. `/K2_9` | `/B2_0` .. `/B2_9` | `/GND` |
| K3 | Q22-Q31 | 20 | `/K3_0` .. `/K3_9` | `/B3_0` .. `/B3_9` | `/GND` |

For each transistor `Qn` the two screened pairs are:

* `Qn.1` (base) <-> `Qn.3` (collector): e.g. `/B1_0` <-> `/K1_0`
* `Qn.2` (emitter, `/GND`) <-> `Qn.3` (collector): e.g. `/GND` <-> `/K1_0`

All 30 references use MPN **MMBTA42** and footprint **`Issue7:Jingdao_MMBTA42_nominal`**
(`exposure.csv`, BOMs). Every DRV pair has:

* `Actual clearance` = **1.11018 mm**
* `Shortfall` = **0.88982 mm** (2.000 - 1.11018)
* `Decision/Status` = **HOLD**

Geometry source: `work/r003/pkg/NON-RELEASE/cad/DRV/Issue7.pretty/Jingdao_MMBTA42_nominal.kicad_mod`
defines three SMD rectangular pads of **0.9 x 0.8 mm** at local centres
pin 1 `(-1.0, -0.95)`, pin 2 `(-1.0, +0.95)`, pin 3 `(+1.0, 0.0)`; its description is
"Jingdao 2020.12 p.3 nominal metric copper". The loaded board lands in
`dfm-02/DRV.json` reproduce this. Example (Q2):

| Pad | Land `[x, y, w, h]` in `DRV.json` | Net |
|---|---|---|
| Q2.1 | `[2.375, 39.125001, 0.9, 0.8]` | `/B1_0` |
| Q2.2 | `[2.375, 41.025001, 0.9, 0.8]` | `/GND` |
| Q2.3 | `[4.375, 40.075001, 0.9, 0.8]` | `/K1_0` |

For Q2.1 <-> Q2.3: `dx = 4.375 - (2.375 + 0.9) = 1.10` mm,
`dy = 40.075001 - (39.125001 + 0.8) = 0.15` mm,
`gap = hypot(1.10, 0.15) = 1.110180165...` -> **1.11018 mm**.
For Q2.2 <-> Q2.3 the same `dx = 1.10`, `dy = 0.15` -> 1.11018 mm. The same numbers
were reproduced for all 60 DRV pairs (30 references, both pairs each).

Reference mapping: `DRV-pairs.csv` `prior` maps current Q2-Q31 back to R14.6
**Q1-Q30** (Q2 <- Q1, Q3 <- Q2, ... Q31 <- Q30). `复核报告.md` states the mapping was
rechecked by cathode net name and pin; `工程决策.md` states Q1 is now blanking
logic and is not part of the 60. The `screen_V` column value `170 / 195` is an
inherited R14 review condition only, not a manufacturer rating (see section 5.4).

R14.6 prior reference mapping used in the CSV `Prior R14.6 ref` column is verified
for all 30 DRV references by `build_audit.py`.

### 3.2 PWR: 17 pairs = 16 components in five geometry clusters

| Cluster | References | Pairs | Net pairs | MPN | Footprint | Gap (mm) | Shortfall (mm) |
|---|---|---:|---|---|---|---:|---:|
| Q2 boost switch | Q2 | 2 | `/GATE`-`/BOOST_SW`; `/BOOST_SW`-`/SHUNT_HI` | STP7NM60N | `Package_TO_SOT_THT:TO-220-3_Vertical` | **0.635** | **1.365** |
| C32 HV bus capacitor | C32 | 1 | `/HV_BUS`-`/GND` | 250BXC4R7M8X11.5 | `Capacitor_THT:CP_Radial_D8.0mm_P3.50mm` | **1.900** | **0.100** |
| C33 HV bus capacitor | C33 | 1 | `/HV_BUS`-`/GND` | C3216X7T2J104K160AA | `Capacitor_SMD:C_1206_3216Metric` | **1.800** | **0.200** |
| Feedback divider (576k) | R29, R30, R31 | 3 | `/HV_BUS`-`/BOOST_FB_1`; `/BOOST_FB_1`-`/BOOST_FB_2`; `/BOOST_FB_2`-`/BOOST_FB` | RT1206BRD07576KL | `Resistor_SMD:R_1206_3216Metric` | **1.800** | **0.200** |
| OV-sense divider (499k) | R33, R34, R35 | 3 | `/HV_BUS`-`/OV_SENSE_1`; `/OV_SENSE_1`-`/OV_SENSE_2`; `/OV_SENSE_2`-`/OV_SENSE` | RT1206BRD07499KL | `Resistor_SMD:R_1206_3216Metric` | **1.800** | **0.200** |
| READY-sense divider (442k) | R37, R38, R39 | 3 | `/HV_BUS`-`/READY_SENSE_1`; `/READY_SENSE_1`-`/READY_SENSE_2`; `/READY_SENSE_2`-`/READY_SENSE` | RC1206FR-07442KL | `Resistor_SMD:R_1206_3216Metric` | **1.800** | **0.200** |
| Bleed A / Bleed B (220k) | R45, R46, R47, R48 | 4 | `/HV_BUS`-`/BLEED_A`; `/BLEED_A`-`/GND`; `/HV_BUS`-`/BLEED_B`; `/BLEED_B`-`/GND` | RC1206FR-07220KL | `Resistor_SMD:R_1206_3216Metric` | **1.800** | **0.200** |
| **Total** | **16 refs** | **17** | | | | | |

BOM groups (`NON-RELEASE/cad/PWR/BOM.csv`) agree with this clustering: Q2 and
R29-R31 are in "173.8 V boost and feedback"; R33-R39, C32 and C33 are in "HV sense,
discharge and branch feeds"; R45-R48 are in "HV discharge and branch feeds". BOM
value strings were not used as ratings.

Geometry source: `work/r003/pkg/NON-RELEASE/dfm-02/PWR.json` lands; footprint names
from `exposure.csv` / BOM. All PWR pairs share a row (`dy = 0`), so the gap is simply
`x2 - (x1 + w1)`:

* **Q2**: `Q2.1=[99.027501, 38.425, 1.905, 2.0]`, `Q2.2=[101.567501, 38.425, 1.905, 2.0]`,
  `Q2.3=[104.107501, 38.425, 1.905, 2.0]`; centre pitch 2.540 mm, pad width 1.905 mm
  -> `2.540 - 1.905 = 0.635` mm. `work/r003/pkg/NON-RELEASE/cad/PWR/NXT-PWR.kicad_pcb`
  contains the same package pad definition: pads 1/2/3 at local x = 0 / 2.54 / 5.08 mm,
  size 1.905 x 2.000 mm, through-hole drill **1.100 mm**. This is the minimum-gap
  pair of the whole audit (0.635 mm; shortfall 1.365 mm).
* **C32**: `C32.1=[36.919698, 42.475, 1.6, 1.6]`, `C32.2=[40.419698, 42.475, 1.6, 1.6]`;
  pitch 3.50 mm, pad width 1.6 -> 1.900 mm gap. It is only 0.100 mm short, still below
  the screen and still HOLD because terminal-distance / ripple / surge / discharge
  evidence is absent.
* **C33**: `C33.1=[57.269698, 39.275, 1.15, 1.8]`, `C33.2=[60.219698, 39.275, 1.15, 1.8]`;
  pitch 2.95 mm, pad width 1.15 -> 1.800 mm gap.
* **13 x 1206 resistors**: pads 1.125 x 1.75 mm at 2.925 mm centre pitch -> 1.800 mm
  gap. Example R29: `R29.1=[115.015, 46.855, 1.125, 1.75]`,
  `R29.2=[117.94, 46.855, 1.125, 1.75]`; `dx = 1.800` mm.

All 17 PWR pairs are intra-footprint. `复核报告.md` records "PWR 17 pairs all HOLD";
Q2 is the minimum at 0.635 mm with a 1.365 mm shortfall; the other two capacitors and
the 13 resistors are retained pair by pair. The earlier 1.505 mm pad-width inference
in `superseded-q2` is erroneous and is not used (section 5.6).

### 3.3 Pair-level outcome summary

* 60 DRV pairs: all 1.11018 mm, all 0.88982 mm short, all HOLD.
* 2 PWR Q2 pairs: all 0.635 mm, all 1.365 mm short, all HOLD.
* 1 C32 pair: 1.900 mm, 0.100 mm short, HOLD.
* 14 pairs (C33 + 13 resistors): 1.800 mm, 0.200 mm short, HOLD.
* **77 / 77 HOLD.** No pair is marked PASS, waived, or "engineering-approved".

---

## 4. Why moving the part cannot fix intra-footprint spacing

All 77 pairs are **intra-footprint**: both pads of each pair belong to the same
reference designator and the same footprint. This was asserted explicitly by the
source producer (`exposure.py`: `assert ref1 == ref2`) and independently checked for
all 77 rows by `build_audit.py` (`ref_of(Pad A) == ref_of(Pad B) == Reference`, 77/77).
There is no cross-component pair among the 77.

For any translation (dx, dy) or rotation of the whole component, both pads move by
the same rigid transform. The relative vector between their local pad centres - and
therefore the minimum bounding-box gap - is unchanged. Moving Q2, Q12, C32, R29 or
any other part only changes that part's distance to **other** parts or routes; it
cannot change the distance between its own two pins. Hence no placement or
re-placement action, and no routing change, can close any of the 77 holds.

Concrete consequences:

* **DRV MMBTA42**: the 1.11018 mm gap is fixed by the local footprint geometry
  (0.9 x 0.8 mm pads at pin 1/2 `x = -1`, pin 3 `x = +1`, `dy = 0.15`). A global move
  of `Qn` leaves `dx = 1.10`, `dy = 0.15`. The only ways to change it are a footprint
  / package / land-geometry change (e.g. smaller pads, different pin pitch/package)
  or an isolation process; these are engineering changes, not placement. They are not
  approved; `工程决策.md` explicitly rejects pad shrink, solder-mask credit,
  part-level waiver and re-selection.
* **PWR Q2 (TO-220-3_Vertical)**: pitch 2.540 mm, pad width 1.905 mm -> 0.635 mm edge
  gap. To reach 2.000 mm at the same 2.540 mm pitch, pad width would have to be at
  most `2.540 - 2.000 = 0.540` mm, which is smaller than the 1.100 mm drill in
  `NXT-PWR.kicad_pcb`; the corrected Q2 review therefore rules out pad shrinking.
  Keeping 1.905 mm pad width requires an ideal centre pitch of at least
  `1.905 + 2.000 = 3.905` mm, before any manufacturing tolerance. Both are package /
  land / mechanical changes requiring lead forming or staggered holes and an ECR.
* **PWR C32 / C33 / 1206 resistors**: the gap is fixed by the land pitch and pad
  width of each standard footprint (3.50 / 2.95 / 2.925 mm pitch). Moving the whole
  resistor only translates both pads; the only candidate corrections are series
  connection, a different package/footprint or a spacing-change ECR (none approved).

`dfm/REVIEW.md` L17 records the same conclusion from the layout review: "all are
intra-footprint issues; moving the whole part cannot improve them." `REVIEW.md` also
records that the 2 mm screening limit was not reduced and no waiver was added.

---

## 5. Evidence held, evidence missing, and what the evidence means

Quotations from Chinese source documents are given in English translation.

### 5.1 Evidence that is held locally

* **Pair ledger**: `DRV-pairs.csv` (60 rows) and `PWR-pairs.csv` (17 rows) with gap,
  shortfall, gate=HOLD, screen voltage/stress fields, existing decisions and explicit
  missing lists.
* **Land geometry and screen outputs**: 402 DRV + 371 PWR land boxes
  (`dfm-02/{DRV,PWR}.json`), 77-row `exposure.csv`, 60/17 pair review JSONs, and the
  `drv-dfm` / `pwr-dfm` audit scripts and review JSONs. R3 `screen.csv` matches the
  same 77 pairs.
* **Footprint evidence**: `Jingdao_MMBTA42_nominal.kicad_mod` (three SMD pads, local
  centres and sizes, description "Jingdao 2020.12 p.3 nominal metric copper") and the
  Q2 footprint pad definition inside `NXT-PWR.kicad_pcb` (1.905 x 2.000 mm, drill
  1.100 mm, 2.54 mm pitch).
* **Decision context**: `工程决策.md`, `复核报告.md`, `dfm/REVIEW.md`; the
  corrected Q2 record `NON-RELEASE/tasks/q2/review.md` and `result.json`.
* **KiCad readback**: per-board DRC and ERC JSONs and `boards.json` (section 6).
* **R14 inheritance index**: `R14-sources.json` with 55 file paths and SHA-256 digests
  from commit `6aa285f6b398858c3dc49c91c3a772c99c8054e1` (appendix A).

### 5.2 What is not held locally

The **55 underlying R14.2-R14.6 files are not present in this local package** - only
the manifest with their paths and SHA-256 digests is local. No local PDF, drawing or
manufacturer datasheet exists for MMBTA42, STP7NM60N, 250BXC4R7M8X11.5,
C3216X7T2J104K160AA, RT1206BRD07576KL, RT1206BRD07499KL, RC1206FR-07442KL or
RC1206FR-07220KL (a workspace scan found only layer-render PDFs under `work/images`
and copies of the MMBTA42 footprint; no component datasheets or drawings). No ECR
approval, HV insulation sign-off,
certification or independent qualification report is held.

`复核报告.md` describes the R14 rationale as inherited: the DRV 60 pairs were rechecked
against R14.6 Q1-Q30 -> current Q2-Q31 by cathode net and pin, inheriting the
R14.2-R14.6 index, with no new selection research. `工程决策.md` says
"prohibit re-selection". Accordingly this audit cites the index only and does not
invent or re-read datasheet facts, dimensions, ratings or approvals.

The local footprint description ("Jingdao 2020.12 p.3 nominal metric copper") and the
local pad geometry are recorded facts; they are not a manufacturer terminal
dimension, tolerance or insulation approval.

### 5.3 Missing evidence by cluster

The `Missing evidence` column in the CSV carries this list per row (translated from
the input `missing` fields, with the input file and additional review context cited).

| Rows | Missing evidence recorded / required before HOLD can change |
|---|---|
| DRV 60 rows | Terminal and package-body path; placement and solder envelope; pollution and material; hot-state SOA; loss-of-supply and leakage (`DRV-pairs.csv`). `复核报告.md` adds actual terminal and case paths, placement/solder tolerance, material, pollution, thermal leakage and ghosting, loss of supply, C-B injection, hot-state SOA and cut-off energy. `工程决策.md` requires terminal air distance, along-case and board-surface path, solder envelope, exposed leads and worst-case placement tolerance, plus material/environment/process evidence; no solder-mask credit and no unqualified coating credit. |
| PWR Q2 (2 rows) | Terminal, lead forming, annular ring, tolerance, switching spike and loop evidence (`PWR-pairs.csv`). `NON-RELEASE/tasks/q2/result.json` unresolved: formed/staggered lead scheme not ME-confirmed; TO-220 lead forming dimensions/tolerances missing; HV safety spacing limit and insulation scheme not signed off; ECR number and approval not issued. Also STP7NM60N lead/bend data, ME 3D interference, switching-node dv/dt coupling and tip-discharge evaluation. |
| PWR C32 / C33 (2 rows) | Terminal minimum distance; ripple temperature rise; surge; cut-off and discharge evidence (`PWR-pairs.csv`). Package-spacing change review required; a short is to be treated as a bus fault. ECR/approval absent. |
| PWR divider resistors R29-R31, R33-R35, R37-R39 (9 rows) | Working voltage; fault power derating; open-circuit voltage; pollution and terminal distance (`PWR-pairs.csv`). Divider-chain check and evaluation of series connection or package change; ECR/approval absent. |
| PWR bleed resistors R45-R48 (4 rows) | Working voltage; fault power derating; open-circuit voltage; pollution and terminal distance (`PWR-pairs.csv`). Independent check of both bleed branches and evaluation of series connection or package change; ECR/approval absent. |

In addition to the above, there is no local evidence of an ECR approval, HV safety
sign-off, manufacturer terminal/pitch tolerance, mechanical 3D stack-up, material or
pollution-degree data, thermal SOA / leakage / ghosting data, capacitor ripple /
surge / discharge data, or resistor working/fault-power validation. Every one of
these is a "not held" fact - not a negative test result and not an implicit pass.

### 5.4 DRV fault-stress context (recorded, not qualified)

* `DRV-pairs.csv` has `screen_V = 170 / 195` on every DRV row and `prior` mapping to
  R14.6. These are inherited review conditions only. `工程决策.md` states the
  170/195 V old study is for review conditions only, that a pass must not be based on
  rated withstand voltage alone, and that any missing item among hot SOA, cut-off
  leakage and ghosting, C-B injection, loss of supply, protective cut-off time and
  residual energy leaves a fault-stress HOLD.
* `复核报告.md` states: the external RCE dissipation of 478.4 mW is not attributed to
  the transistor; the zero-transistor-drop, half-conduction risk of about 474 mW is
  only a proxy risk and cannot be replaced by the normal saturation case. `dfm/REVIEW.md`
  L19 records that DRV thermal leakage, low-current conduction, ghosting and insulation
  remain to be proven. No thermal/SOA number is presented here as an approved rating.
* `DRV-pairs.csv` decision is "retain nominal pads, reject waiver"; `工程决策.md`
  requires terminal air distance, along-case and board-surface paths, solder envelope,
  exposed leads and worst-case placement tolerance to be separately qualified; if
  compliance cannot be proven, switch to an isolation process or package engineering
  change and keep HOLD in place.

### 5.5 PWR static stress arithmetic (recorded, not a rating check)

`PWR-pairs.csv` carries a simple static arithmetic screening for the capacitors,
divider chains and bleed chains. The values below are copied from that file:

| Refs | normal_V_195 (V) | normal_mW_195 (mW) | one_short_V_195 (V) | one_short_mW_195 (mW) | open_envelope_V (V) |
|---|---:|---:|---:|---:|---:|
| R29, R30, R31 | 64.62601 | 7.2509 | 96.66093 | 16.22107 | 195 |
| R33, R34, R35 | 64.56868 | 8.35494 | 96.53274 | 18.67449 | 195 |
| R37, R38, R39 | 64.51347 | 9.41626 | 96.4094 | 21.0289 | 195 |
| R45, R46, R47, R48 | 97.5 | 43.21023 | 195.0 | 172.84091 | 195 |

C32 and C33 have `normal_V_195 = 195` only; the power fields are blank. Q2 has all
stress fields blank. `复核报告.md` describes the model as: 195 V constant bus,
nominal resistances, load ignored, static; it excludes feedback runaway, spikes and
temperature drift; full-bus voltage is used for the open-circuit screen; no voltage
rating is used to offset spacing. It is not a validation against manufacturer ratings
and cannot close any row: the working voltage, fault power derating, open-circuit
voltage, pollution and terminal-distance evidence are all missing (section 5.3).
No part-number-specific rating is asserted in this audit.

### 5.6 Evidence integrity: superseded-q2 and Buck

* `work/r003/pkg/qualification/superseded-q2/NOTICE.md` states: historic task
  originals; the pitch derivation and through-hole tolerance description are wrong;
  they are **forbidden as an audit basis**; corrections are in
  `NON-RELEASE/tasks/q2` and `复核报告.md`. `复核报告.md` says the old report's
  1.505 mm width inference is wrong and the corrected record takes precedence over
  the historical files. This audit therefore uses **only**
  `NON-RELEASE/tasks/q2/review.md` and `result.json` for Q2. The corrected record's
  numbers are checked in `build_audit.py` (`0.540`, `3.905`, `1.100` present; `1.505`
  absent from the corrected review). No fact is taken from `superseded-q2/*.md` or
  `*.json`.
* The corrected Q2 calculation: centre pitch 2.540 mm, pad width 1.905 mm -> 0.635 mm
  edge gap. Maximum pad width for a 2.000 mm gap at 2.540 mm pitch is 0.540 mm, below
  the 1.100 mm hole diameter, so shrinking the pad is excluded. With 1.905 mm pad
  width the ideal centre pitch is at least 3.905 mm before tolerances. The 2.540 mm
  pitch comes from the pad x offsets 0 / 2.54 / 5.08 mm in `NXT-PWR.kicad_pcb`
  (footprint `Package_TO_SOT_THT:TO-220-3_Vertical`).
* `Buck.csv` contains 4 rows and is separate from the 77 clearance pairs; all 4 are
  `gate=HOLD` (as-built corner, combined-ic, combined-refined, overload-refined). It
  is recorded so the handover cannot mistake the 77/77 HOLD count for the only open
  qualification item. No Buck result is used to close any clearance row.

---

## 6. Relation to KiCad DRC: 0 general violations vs separate 2 mm holds

The two statements are both true and refer to different checks:

| Board | `violations` | `unconnected_items` | `schematic_parity` | ERC violations | DRC exit | unconnected before -> after | Qualification |
|---|---:|---:|---:|---:|---:|---:|---|
| CTRL | 0 | 11 | 0 | 0 | 5 | 11 -> 11 | HOLD |
| PANEL | 0 | 22 | 0 | 0 | 5 | 22 -> 22 | HOLD |
| DRV | 0 | 252 | 0 | 0 | 5 | 272 -> 252 | HOLD |
| PWR | 0 | 279 | 0 | 0 | 5 | 285 -> 279 | HOLD |
| **Total** | **0** | **564** | **0** | **0** | - | **590 -> 564** | **HOLD** |

Source: `work/r003/pkg/NON-RELEASE/evidence/{CTRL,PANEL,DRV,PWR}/readback/drc.json`
(`violations` list lengths 0; `unconnected_items` 11/22/252/279; `schematic_parity`
0), `erc.json` (0 violations in the single sheet), and `work/r003/pkg/boards.json`
(`drc_generic: 0`, `erc: 0`, `parity: 0`, `drc_exit: 5`, `qualification: "HOLD"`,
`release: false` for all four boards). `work/r003/pkg/state.json` likewise records
`total_unconnected: 564` and `qualification.DRV.HOLD: 60`,
`qualification.PWR.HOLD: 17`.

How to read this:

* **"0 general violations"** means KiCad 9.0.2 found no violation of the configured
  project rules (default clearance 0.20 mm per `dfm/REVIEW.md` L3; rules unchanged).
  It does **not** mean the 2.000 mm screen is satisfied. All 77 pairs have gaps
  between 0.635 and 1.900 mm, i.e. all are **larger than 0.20 mm** and would not be a
  default-clearance DRC violation. The 2.000 mm screen is a separate, custom,
  geometry-only screen over the whitelisted nets, implemented in
  `drv-dfm/audit.py` / `pwr-dfm/audit.py` and copied into
  `drv-dfm/review.json` / `pwr-dfm/review.json` and `exposure.csv`. It is not
  encoded in KiCad's project rules and cannot be inferred from a clean DRC report.
  The screen docs explicitly call it "screening only, not a sign-off".
* **DRC exit 5** is not a contradiction: `unconnected_items` remain non-zero on all
  four boards (564 total after this routing increment; 590 before). The readback JSON
  has `violations: []` while `unconnected_items` is 11/22/252/279, and `boards.json`
  records `drc_exit: 5`; `复核报告.md` records that all four DRC runs exit 5 and that
  unconnected items moved 590 -> 564. So the boards are not fully routed either. The
  77 clearance holds are separate from both the unconnected count and the 0 general
  violations.
* **Scope separation**: KiCad DRC checks configured copper clearance/track rules on
  actual board objects. The 2 mm screen checks only axis-aligned land bounding boxes
  for nets matched by a name-prefix regex; it ignores terminal leads, solder, paste,
  pollution, housing, voltage/insulation class, fault potential and full creepage
  paths. Passing DRC could never qualify those pairs; failing the screen does not
  create a DRC violation because 0.20 mm < 0.635 mm.

Related layout context (not used to close any of the 77 HOLDs): `dfm/REVIEW.md` L17
(2026-12-15 issue-work review) says that, after subtracting copper width and sampling
error, the lower bounds from the then-new local logic traces to the screened pad
outlines were 7.55 mm and 9.20 mm, and explicitly limits that statement to the
listed nets/geometry (not terminals, solder, pollution, housing, potential, fault or
full creepage). `work/repo/projects/NXT-R10/c4/issue-work/gh-10-722e2bf74/evidence/geometry.json`
records the underlying entries: DRV 7.55 mm (`/SER_B` -> Q12.3) and PWR 9.20923 mm
(`/LOST_BUS` -> R49.1) for that earlier snapshot. This audit did not re-derive trace
clearances; `复核报告.md` separately records that DRV/PWR added only low-voltage
logic copper and no high-voltage or conversion-domain routing, and that PWR nets
`ARMED`, `BUS_OK`, `CLR_N`, `DISARMED` were restored to old copper because new copper
conflicted with HV area bounding boxes under the 2 mm screen. None of that changes
the 77 pad-pair holds: pads and footprints were not edited, and packaged
`dfm-02` evidence is byte-identical to candidate-02's DFM evidence.

---

## 7. Verification summary and file inventory

### 7.1 What `build_audit.py` verifies

`verification.json` records **1285/1285** checks, including:

* 60 DRV + 17 PWR = 77 rows; 30/16 references; 90/33 pads; gap distribution
  `1.11018` x60, `0.635` x2, `1.900` x1, `1.800` x14; shortfall distribution
  `0.88982` x60, `1.365` x2, `0.100` x1, `0.200` x14.
* 77/77 gaps re-derived from `lands`; max absolute difference 1.66e-7 mm; all match
  inputs, `DRV.review.json`/`PWR.review.json`, `drv-dfm/review.json`/`pwr-dfm/review.json`.
* R3 `screen.csv` pair/gap set equals the current 77 pairs exactly.
* 77/77 same-reference, distinct-net pairs; nets equal `lands`; MPN/footprint equal
  board BOMs; `gate` HOLD for every input row.
* DRV `prior` mapping for all 30 references and three 20-pair banks; installed/PCB
  weights 197/334.
* Packaged `dfm-02` byte identity with candidate-02 DFM; corrected Q2 pitch numbers
  present and `1.505` absent from the corrected record.
* KiCad readback: 0 violations, 0 ERC, 0 schematic parity on all four boards;
  unconnected totals 590 -> 564; `drc_exit=5`, `drc_generic=0`,
  `qualification=HOLD`, `release=false` for all four.
* All output required columns non-empty; all `Decision/Status == HOLD`; every row's
  `shortfall = 2.0 - actual`; every verification/proposed text carries HOLD.

### 7.2 Files produced (all under `work/deliverables/qualification/`)

| File | Contents |
|---|---|
| `all-77-pairs.csv` | **77 data rows** + header, 21 columns (15 required first). SHA-256 `6acf10b7b47e6349571aef5cb75ebf47441ad503f8b0f8d6d8377d95fe3e69ea` |
| `AUDIT.md` | This audit (clustering, evidence/missing evidence, KiCad DRC relationship, why moving does not help) |
| `build_audit.py` | Deterministic builder + 1285-check validator; read-only on inputs |
| `verification.json` | Machine-readable counts, recomputation metrics, 1285 check results, full SHA-256 for 30 cited local sources, DRC readback summary, R14 manifest index digest, output hash |
| `SHA256SUMS` | SHA-256 of the deliverables in this directory |

### 7.3 Reproduce / re-verify

From `D:\PROJECTS\NXT`:

```
python work/deliverables/qualification/build_audit.py
```

This reads only local evidence and rewrites `all-77-pairs.csv` and
`verification.json`. To verify the existing files without rewriting, inspect
`verification.json` (`checks_passed == 1285`, `checks_total == 1285`, all `checks`
true) and compare the SHA-256 values with `SHA256SUMS`.

### 7.4 Limits of this audit

This is a documentation-and-geometry audit of local evidence. It did not:

* run KiCad, ERC/DRC, SPICE or any physical test;
* access the remote Linux host or a Git worktree;
* edit nets, pads, footprints, rules, BOM, schematic or PCB;
* verify any manufacturer datasheet value, terminal dimension, rating or tolerance;
* grant any waiver, certification, ECR approval or manufacturing/HV release.

It therefore cannot close any of the 77 HOLDs. Closing any row would require the
missing evidence in section 5.3 plus an approved engineering decision (ECR) and an
independent HV/insulation sign-off, rechecked against the actual design.

---

## 8. What would be required to change HOLD

1. **DRV Q2-Q31 (60 rows)**: approve and evidence terminal air distance, along-case
   and board-surface path, solder envelope, exposed leads, worst-case placement
   tolerance, material/pollution/environment/process, hot-state SOA, loss-of-supply
   and leakage/ghosting, C-B injection and cut-off time/energy; then an independent
   insulation/HV sign-off and ECR if a process/package change is needed. Keep nominal
   pads and reject waivers. All 60 rows stay HOLD until then.
2. **PWR Q2 (2 rows)**: ME-confirmed formed/staggered lead or staggered-hole option,
   TO-220 lead forming dimensions/tolerances, drill/annular ring, thermomechanical,
   switching-spike and loop evidence, ECR number and HV safety sign-off. Do not
   shrink pads (0.540 mm maximum width would be below the 1.100 mm drill) or edit
   rules/BOM without approval.
3. **PWR C32 / C33 (2 rows)**: package spacing-change review, terminal minimum
   distance, ripple temperature rise, surge, cut-off/discharge evidence, ECR and HV
   sign-off; treat a short as a bus fault.
4. **PWR divider and bleed resistors (13 rows)**: divider-chain / both-bleed-branch
   checks, working voltage, fault power derating, open-circuit voltage, pollution
   and terminal distance evidence, evaluation of series connection or package change,
   ECR and HV sign-off; no rating-based clearance credit.
5. **Any change**: new evidence must be recorded against the exact local files and
   the pair rows re-run through this audit; no pair may be marked PASS without it.

Until then: **77/77 HOLD, release=false, manufacturing/HV/power-on HOLD remain.**

---

## Appendix A - R14.2-R14.6 inheritance manifest (key entries)

`work/r003/pkg/qualification/R14-sources.json` has SHA-256
`a476753943f3c8d8cde341f4da4f3db6057dd7ce109f0641ff94a1528a0458bd`,
`commit = 6aa285f6b398858c3dc49c91c3a772c99c8054e1`, and **55** entries. Only the
manifest is local; the 55 target files (`projects/NXT-M3/r14_2/...` through
`r14_6/...`) are not present in this package. No value was invented from them. The
entries most relevant to the DRV inheritance are:

| Index path (under `projects/NXT-M3/`) | SHA-256 in manifest |
|---|---|
| `r14_2/INSULATION_COORDINATION_DECISION.md` | `72a451b65a8cd49e1b244be437751feeb2f835d69f533244c5748a7bad55c4dd` |
| `r14_2/INSULATION_VOLTAGE_MATRIX.csv` | `b82def3610eade1231f32d439698be661d4a1182f6018b1ff81c61437529dd47` |
| `r14_2/MMBTA42_MANUFACTURER_FOOTPRINT_AUDIT.md` | `f223cb220f488af46c2a2110258dd3474833658e294582b07273f942dedd8cd5` |
| `r14_2/Q1_PAD_GEOMETRY_BEFORE_AFTER.csv` | `cd31ca3040286c46c8bf0df052578dc01070d38db1069b618c62d35d48e63457` |
| `r14_2/R14_2_FINAL_REPORT.md` | `172b7489cbef038aa1a58c4868c26c23f9d5d4c8042f874f820801c21cae5cc4` |
| `r14_3/TRANSISTOR_THERMAL_SOA.csv` | `8a43eb271c8568185fee7f186f07bb8bc06e8484cf099afea3ee5d317f7d2fd8` |
| `r14_3/MMBTA42_REAL_DISSIPATION.md` | `e29e54dd7e9a453dd7a78fa6d6fce59b4b3727df5d68bf7f8abe4f590f1d73d3` |
| `r14_3/BREAKDOWN_FAULT_MATRIX.csv` | `e08b045d942c0e656e9ecc8d9bdb88d3b54c0ca4735aae4f36e35e9fee32930e` |
| `r14_4/MMBTA42_PAD_INTEGRATION.csv` | `3b0ab08455ae8fccc919ec190e0018b3036febd8800f4f9b08a98c362920b247` |
| `r14_4/P01_CLEARANCE_DECISION.md` | `d922f320d2b72031237a71e34759ab0e29b3019ec96ba9f44014c8289d6d56f6` |
| `r14_4/P01_UNRESOLVED_ITEMS.csv` | `4e5e953491f50a41d12033fd5ce93bbd82c33122821cd3b7a8b58eacaab31574` |
| `r14_5/CATHODE_30_CHANNEL_AUDIT.csv` | `b01eef1e5bb1ae69e21bebc8a3fca56d0724cf93a50cd0061bea914f45a3d118` |
| `r14_5/DRC_BEFORE_AFTER.csv` | `ea7ff424c2d7d53c51b739576948142ea020108c1702b27f85a31ddf2f85d620` |
| `r14_6/MMBTA42_INSULATION.csv` | `ad85b70ec875a18e81185d54a4c121a16d0ea193d5a197b7c7839f5dc68256aa` |
| `r14_6/INSULATION_REVIEW.md` | `11e099361149cb2d7ce48501b3040256932de76d6881f782daaada57dd765bdc` |
| `r14_6/SWITCH_PACKAGE_CLEARANCE.csv` | `3861bb681f375fa03d87df6e3636e8ca03ecdb110d5771d9d77aba679351fbdf` |
| `r14_6/SWITCH_PACKAGE_ECR.md` | `2a0a1f9b3199100ddd3cc49f6a116d9b7524ba2210f0624784a2a7500143182f` |
| `r14_6/HV_EXTERNAL_CLEARANCE.csv` | `986a413b0284114a80f1bd491aa70a387a758bb1b89ee3ebd7f7e02058a8fb98` |
| `r14_6/R14_6_FINAL_REPORT.md` | `942bdb246c94541a8253df816143160a9aee70b72fcca74c010eeecf4303bf32` |

The file names indicate the intended scope of the inherited R14 work (manufacturer
footprint audit, insulation matrix, thermal SOA, pad integration, clearance decision,
unresolved items, insulation review, package clearance/ECR, HV external clearance).
This audit did not read their contents; they are cited only as index entries. All
55 entries and digests remain in the manifest for an authorised reviewer who has the
R14 workspace.

## Appendix B - Per-row evidence map

Every row cites its exact links; the compact map is:

* **DRV row** -> `DRV-pairs.csv` (source line in `Source row`), `exposure.csv`,
  `dfm-02/DRV.json` lands, `dfm-02/DRV.review.json`, `drv-dfm/review.json`,
  `Jingdao_MMBTA42_nominal.kicad_mod`, `R14-sources.json`, `dfm/REVIEW.md`,
  `工程决策.md`, `复核报告.md`, `r3/dfm/screen.csv`.
* **PWR Q2 row** -> `PWR-pairs.csv`, `exposure.csv`, `dfm-02/PWR.json` lands,
  `dfm-02/PWR.review.json`, `pwr-dfm/review.json`, `NON-RELEASE/tasks/q2/review.md`,
  `NON-RELEASE/tasks/q2/result.json`, `superseded-q2/NOTICE.md`, `NXT-PWR.kicad_pcb`,
  `pwr-dfm/audit.py`, `dfm/REVIEW.md`, `工程决策.md`, `复核报告.md`,
  `r3/dfm/screen.csv`.
* **Other PWR rows** -> `PWR-pairs.csv`, `exposure.csv`, `dfm-02/PWR.json` lands,
  `dfm-02/PWR.review.json`, `pwr-dfm/review.json`, `NXT-PWR.kicad_pcb`, `BOM.csv`,
  `pwr-dfm/audit.py`, `dfm/REVIEW.md`, `工程决策.md`, `复核报告.md`,
  `r3/dfm/screen.csv`.

All 77 pair rows have `Decision/Status = HOLD`; the audit does not contain a PASS,
waiver, approval, certification or release assertion.
