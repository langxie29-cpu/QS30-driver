# NXT-C007-C4-INDEPENDENT-PINMAP — Review

Scope: read-only review of `/policy/native-net` (native KiCad XML pad table, CTRL + PANEL boards) and
the original `/work/projects/NXT-R10/INTERFACES.md`, as needed for component context. Decision authority
remains the owner verifier; nothing outside `/results` was modified.

## 1. Correction to the earlier excerpt review (root cause)
The prior review collapsed the pad table into a single interleaved list and thereby lost **component
context**. `native-net` never gives one pinmap — it gives **three independent pad tables**:

1. `J1 B6B-XH-A 1:1=/+5V 2:2=/GND 3:3=/RUN_EN 4:4=/ARM_CLK 5:5=/HV_READY 6:6=/GND` — **this is the PWR J3 ↔ CTRL J1** link (INTERFACES.md row 3, same signal order, 6 positions).
2. The first PANEL `J1 B13B-XH-A 1:1=/+5V … 13:13=/GND` — contains `PANEL_SIN/PANEL_SCLK/PANEL_LAT/PANEL_REQ/PANEL_LIGHT/KEY_*`; this is the **PANEL-side** connector.
3. The last PANEL `J1 B13B-XH-A 1:1=/+5V … 13:13=/GND` — same geometry, but carries `TX_PANEL_*`/`TX_KEY_CLK`; this is the **CTRL J5** connector (INTERFACES row `CTRL J5 ↔ PANEL J1`).
4. On top of those, per-IC pad tables for U2/U3/U5/U6/U7 (CTRL) and U2/U3/U4/U5/U8/U9/U10 (PANEL).

Reading (1) + (3) as one table produced the bogus result "PWR_LINK is two connectors / GND positions differ".
Correct reading: `PWR_LINK` is a **single** link whose row is PWR J3 ↔ CTRL J1 (6 pads, GND at 2 and 6).
The duplicated GND positions at 2/6 (and 2/5/8/13 on the B13B) are **intentional** return/shield pads,
not an error and not a second connector.

## 2. The two J1 (6-pad) vs J5 (13-pad) relations, stated explicitly
| Link (INTERFACES row) | Connector/pads | Pad→function |
|---|---|---|
| PWR J3 → CTRL J1 | `B6B-XH-A` 6 pads | 1 +5V, 2 GND, 3 RUN_EN, 4 ARM_CLK, 5 HV_READY, 6 GND |
| CTRL J5 → PANEL J1 | `B13B-XH-A` 13 pads (TX_* side) | 1 +5V,2 GND,3 TX_PANEL_SIN,4 TX_PANEL_SCLK,5 GND,6 TX_PANEL_LAT,7 TX_PANEL_REQ,8 GND,9 TX_PANEL_LIGHT,10 TX_KEY_CLK,11 TX_KEY_LOAD_N,12 KEY_DATA,13 GND |
| PANEL J1 (local side) | `B13B-XH-A` 13 pads | identical geometry, nets de-prefixed (`PANEL_SIN`, `KEY_CLK`, …) |

The `TX_*` ↔ de-prefixed pairing is an intentional net-name alias across the cable, not a mismatch.
One naming asymmetry is real and must be carried forward: CTRL pad 12 is `/KEY_DATA` while its neighbours
are `TX_KEY_*`; on CTRL that net is then 5 V-tolerated via U7 (§4), so the TX/legacy prefix is cosmetic.

## 3. Nonzero-VCC partial-brownout and the watchdog (U2 TPS3828-33DBVR, CTRL)
Commit of the earlier analysis, decomposed by pin:
- `5:VCC=/CTRL_3V3` — the supervisor is powered from the **same 3V3 rail it supervises**. There is no separate always-on bias, so it has **no valid operating window at VCC→0**.
- `3:MR_N=/CTRL_3V3` — manual-reset tied high to the same rail. Consequence: in the **nonzero but sub-threshold VCC interval** (partial brownout, e.g. rail decaying 1.0–2.5 V while `VIN_SW`/`+5V` still present) VCC is above 0, so the **Ioff argument does not apply**; the DS minimum-VCC table governs, and reset/WDI behaviour in that band is **undefined/unsecured**. This is the distinct hazard vs. §4.
- `1:RESET_N=/ESP_EN` — reset is *also* exported to the CTRL J3 service header (`BOOT_N, ESP_EN`), so an external programmer can hold the host enabled; the supervisor cannot be assumed sole owner of ESP_EN.
- `4:WDI=/WDI` ← `J2 61300211121 1:1=/HEARTBEAT 2:2=/WDI` — key IO present: heartbeat **and** watchdog are a 2-pad header (J2), so the WDI pin is externally accessible and can be left floating by an unplugged heartbeat cable → **watchdog timeout / reset loop** scenario.
- 6 `VCC=/CTRL_3V3` alignment means `WDI`, `MR_N` and `RESET_N` all sit in the partially-energized interval together; only `Ioff`-rated buffers (U6/U7) are protected there, U2 is not.
**Open/unresolved:** the exact lower VCC bound at which TPS3828 output is guaranteed is **not** in the captured native-net; the URL `https://www.ti.com/lit/ds/symlink/tps3828.pdf` in the policy is a pointer only — no DS text was fetched (no network use), so the sub-threshold band is **asserted as a risk, not measured**.

## 4. Key IO and why the Ioff note is not the same as §3
- CTRL `U6 SN74LVC1G17DBVR 2:A=/HV_READY 4:Y=/HV_READY_LOCAL 5:VCC=/CTRL_3V3` and
  `U7 … 2:A=/KEY_DATA 4:Y=/KEY_DATA_LOCAL 5:VCC=/CTRL_3V3` — exactly the pair INTERFACES.md names
  ("HV_READY 与 KEY_DATA 各经本地供电 … SN74LVC1G17 Ioff 缓冲后进入 ESP32-S3").
- Both are Schmitt buffers whose `A` is an external 5 V-domain line while `VCC` is local 3V3: at
  `VCC=0` the `Ioff` spec guarantees no back-powering and no load on the input, so a **dead** CTRL board
  on a live 5 V harness is safe. That is the property the policy explicitly says to *distinguish from
  the partially energized interval*: `Ioff` is only specified at VCC≈0, so in the 0<VCC<min band of §3
  the same pins are again out of spec. **`Ioff` ≠ brownout immunity.**
- CTRL `U3 SN74LVC1G08DBVR` gates `HV_READY_LOCAL · SHOW_REQ → SHOW_COMMON`; `U5` gates
  `PANEL_SHOW · ESP_EN → PANEL_REQ`. Hence the INTERFACES claim "REQ 与 ESP_EN 硬件门控" is confirmed at
  gate level, and `PANEL_REQ` is **AND-gated with ESP_EN**, so an unpowered/hard-reset ESP32 forces
  `PANEL_REQ` low — intended fail-safe, but it also means the panel cannot be driven from the header
  alone. Key IO is therefore: per-board local 3V3, `Ioff`-clean at full off, not clean mid-brownout.

## 5. Dedicated V / A / Γ (STATUS) indicator mapping — NOT sensors
The policy prints a dedicated bit table; A and V are **lamp outputs driven by TLC59283 constant-current
sinks**, and Γ (gamma) is a status bar item:
| Bit (global) | Frame-local | Net | Sink |
|---|---|---|---|
| 9 | 70 | L1_A | U9 OUT9 (`14:OUT9=/L1_A`) |
| 10 | 69 | L1_V | U9 OUT10 (`15:OUT10=/L1_V`) |
| 32 | 47 | L2_A | U10 (`15:OUT10=/L2_A`… see note) |
| 33 | 46 | L2_V | U10 |
| 55 | 24 | L3_A | second driver group (U10/U11 on L3) |
| 56 | 23 | L3_V | same |
| 69 | 10 | BAR_A | bar segment, A units |
| 71 | 8 | STATUS_GAMMA | Γ / status bar indicator |
Read-out: the pattern is `L{1,2,3}` × `{_,A,V}` → lamp triplets with **A (ampere) and V (volt) unit
lamps**, pairing with the earlier `L1_DEG/L1_C/L1_HZ/L1_S/L1_OHM/L1_PCT/L1_J` unit lamps on U9/U10
(`4:/L1_MEGA 5:/L1_DEG 6:/L1_C 7:/L1_HZ 8:/L1_S 9:/L1_A 10:/L1_V 11:/L1_OHM 12:/L1_PCT 13:/L1_J`).
So "V"/"A" are **units, not analog measurements** — the policy's own warning ("not sensors") matches the
netlist: there are no ADC/shunt nets on PANEL; `TEMP_SENSE` (PWR J4 NTC) is the only sensor net listed.
The `_NANO/_MICRO/_MILLI/_KILO/_MEGA` prefixes are **SI multipliers**, and the same bit numbering
differing between "bit" and frame-local index (e.g. 55/24, 71/8) is consistent with **two 16-bit banks
per frame plus a chained SOUT tree** (`22:SOUT=/LED_SER1`, U10 `22:SOUT=/LED_SER2`, U10 SIN=/LED_SER1),
i.e. one 24-bit+ shift chain, not two independent indicators. Independent here means **independent
indicator bits**, not independent buses.
Frame/chip ownership confirmed from `native-net`: U9 owns OUT0..OUT15 → L1_NANO..L1_DOT1; U10 OUT0..OUT6
→ L1_DOT2/DOT3/VALID/UPDATE/MODE0..2 (bits 0..7 region) and OUT7..OUT15 → L2_NANO..L2_S. L3_* and BAR_A
nets are referenced only by the bit table, **not** by any captured U-number pad — a gap (§6).

## 6. Unresolved LV fixture cases (must stay open)
1. **`L3_A`/`L3_V`/`BAR_A`/`STATUS_GAMMA` have no owning driver pad in `native-net`.** The chain ends at
   `U10 22:SOUT=/LED_SER2` with no consumer, so either ≥1 more TLC59283 exists beyond U10 or the third
   string lives on another board; frame offset 24/23/10/8 implies a **third and fourth bank**. Not resolvable from the captured table.
2. **`LED_ON` / `LED_CT` (U8 TPS22918 ON,CT) are undriven** in the captured tables — no net sources them.
   If `LED_CT` floats the `+5V→LED_5V` path has an unset current limit; the "默认关灯" (default-off)
   claim in INTERFACES.md is therefore **unproven** at net level.
3. **LV fixture clamp polarity / observation face.** INTERFACES.md states "针脚观察面与维护顺序仍需实件确认"
   (pad observation side and maintenance order still require hardware confirmation). All pad numbering in
   this review is the **digital candidate pin order from 1**, per the doc; no mechanical pin-1 marking found.
4. **Q_KEYS (`U4 9:A3=/Q_KEYS`, `8:Y3=/KDATA`)** — `KDATA` feeds `KEY_DATA` on the panel connector, but the
   source `Q_KEYS` appears nowhere else in the captured nets: the key-press return path to the MCU is
   **unresolved**, and `FRESH` (`U5 5:Q=/FRESH`) is likewise only a net name here.
5. **`U5 SN74LVC1G74` `6:CLR_N=/PANEL_RESET_N`** with `2:D=/PANEL_3V3`: the freshness latch is set on `LAT`
   and cleared by panel reset only — there is no data path to clear it, so `FRESH` semantics depend on
   reset timing that the table cannot show.
6. **IREF0/IREF1 (`23:IREF`) resistors** are nets only; no value captured → lamp current/fixture wiring
   for the LV fixture is unverified.
7. `PWR J5/6/7 ↔ DRV J2` "空位焊盘参与隔离审核" (empty positions 2,3 require isolation review) — the native
   table carries `HVx、空、空、专用回流` by description only; no pad-level net list for J5/6/7 was provided.

## 7. Failure evidence preserved
- Policy file is mode `600` and CJK-heavy; a first pass with `cat -A` rendered only octal escapes and
  produced no usable table — the escape-mangled output was discarded and the review re-read from
  `cat`/`sed` plain UTF-8. This mangling is the same class of context loss as the prior excerpt review.
- `tools.ti.com` DS URLs in the policy were **not fetched** (no network use permitted); all datasheet
  behaviour (Ioff at VCC=0, min-VCC band) is attributed to the policy text only.
- INTERFACES.md is truncated mid-sentence ("… 本地供电的 ") in the captured copy; the last paragraph is
  incomplete, so no conclusion beyond §4 is drawn from it.

## 8. Handoff observations
- PWR_LINK = one connector pair (PWR J3 ↔ CTRL J1, 6 pads); duplicated GND at 2/6 and 2/5/8/13 intentional.
- V/A = lamp **unit outputs**, Γ = status bar indicator; no sensor nets exist on PANEL.
- Distinct hazard: TPS3828 `VCC=MR_N=/CTRL_3V3` → nonzero-VCC partial brownout; `Ioff` buffers only cover VCC≈0.
- Watchdog reachable via the 2-pad `J2` HEARTBEAT/WDI header; key IO gated `PANEL_SHOW·ESP_EN`.
- Next action: obtain pad-level nets for J5/6/7 and the owner of L3/BAR/STATUS_GAMMA + LED_ON/LED_CT;
  confirm TPS3828 min-VCC from the original DS; confirm physical pin-1 on the LV fixture.
