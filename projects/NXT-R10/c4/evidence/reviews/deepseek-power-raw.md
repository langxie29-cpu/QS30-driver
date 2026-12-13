# C4 Power Timer — Independent On-Paper Engineering FMEA

**Scope.** Independent, paper-only review of task NXT-C007-C4 against the condensed
connectivity in `/policy/exact-circuit` (baseline b5ae0a6c). No hardware was powered,
no bench data, no original design.py / KiCad files were opened in this review —
the topology below is read **only** from the operator-supplied condensed netlist.
That is an explicit independence limitation, recorded at the end.

## Netlist as reviewed
- 330k (3.3V → START_TIMER); 1uF film (START_TIMER → GND); 330R (START_TIMER → TIMER_CLAMP).
- U1 open-drain SN74LVC1G07: A=ARMED, Y=TIMER_CLAMP, VCC=3.3V.
- Q1 MMBT3904: C=TIMER_CLAMP, E=GND, B←SEEN_BUS via 4.7k, 22k pull-down.
- U2 open-drain TLV3011B: OUT=CLR_N, V-=GND, IN+=REF, IN-=START_TIMER, V+=3.3V.
- CLR_N clears the main FF; ARMED is set by a **new local ARM edge**; ARMED → eFuse SHDN (active high).
- BUS_QUALIFIED pulse → SEEN_BUS; async clear driven from ARMED. Other CLR sinks remain wired.
- 47Ω short cutoff model: 225.43 ms. **Real cutoff threshold remains 250 ms.**

## Observations and dispositions

### O1 — Comparator trip polarity is active-low (FMEA: loss of CLR assertion)
TLV3011B IN+ = REF (~1.205/1.280 V), IN- = START_TIMER, OUT = CLR_N, which must be
pulled **low to clear**. Therefore CLR_N de-asserts (goes high / Hi-Z) exactly when
START_TIMER **falls below** REF. A discharged-timing cap, a missing 330k, or a
START_TIMER node that never charges holds CLR_N high = **no reset = the main FF can
retain ARMED**. The safety-relevant failure is *failure to clear*, not spurious clear.
**Disposition:** polarity is functionally intended for a start-timer (timer expires →
allow), but it is **fail-dangerous in the clear direction**. Any single fault that
collapses START_TIMER (open 330k, cap short to GND) removes the async clear. Requires
a documented "loss of CLR" analysis and a bench sweep of START_TIMER vs. VDD corner
to confirm fixed threshold (1.205–1.280 V) against the (2.85–3.4 V) VDD model.

### O2 — Asynchronous pulse / fresh-arm race (FMEA: stale SEEN_BUS re-trigger)
SEEN_BUS is set by BUS_QUALIFIED and is **asynchronously cleared from ARMED**, while
ARMED is set from a *new local ARM edge*. Between the async clear of SEEN_BUS and the
re-arm of ARMED there is a window in which the RC (4.7k/22k base network + 330R/1uF)
and the 330R↔TIMER_CLAMP clamp are settling. If a BUS_QUALIFIED pulse arrives inside
that window, the 22k pull-down and 4.7k base resistor define whether Q1 turns on at
all; if SEEN_BUS is not fully discharged, Q1 may partially conduct, pulling
TIMER_CLAMP and stealing charge from START_TIMER through the 330R.
**Disposition:** treat as a **real race hazard**. Needs worst-case timing analysis of
(ARM edge → SEEN_BUS valid → BUS_QUALIFIED window) at both VDD corners, plus a scope
capture of Q1 base/collector and START_TIMER at 2.85 V and 3.4 V. Paper cannot settle
this; metal must.

### O3 — Capacitor or clamp short fault (FMEA: single-point, one-sided clamp)
The 1uF film is the only timing element; its short (or C–E short of Q1, or a short of
the 330R into TIMER_CLAMP) directly defeats or mis-programs the timer. The clamp path
is **single-sided**: only U1 (1G07) and Q1 pull TIMER_CLAMP *down*; nothing actively
pulls it up except the 330k. A Q1 C–E short therefore permanently grounds
START_TIMER through 330R — the timer never runs, and (per O1) CLR_N stays high.
**Disposition:** capacitor short is a **failure mode with no detection** in the
described circuit; the 330R limits current into the short but not the logic
consequence. Q1 C–E short is the more dangerous of the two because it also removes
the clear. Recommend a documented fault-injection table (cap short, cap open, Q1
C–E, Q1 B–E, 330R open) each with expected ARMED / SHDN / CLR_N outcome, and verify
each on bench. Nothing here is closed by on-paper reasoning alone.

### O4 — Load on shared CLR and the "other CLR sinks"
CLR_N is shared with **other CLR sinks still wired**, and CLR_N also gates the main
FF that drives ARMED → eFuse SHDN (active high, i.e. SHDN high = shut down). Any
additional load on CLR_N (another open-drain pulling low, or a leaky input) changes
both the logic level and the timing of the clear. Because the pull-up value for
CLR_N is not stated in the condensed netlist, the rise time into the shared sink
cannot be bounded on paper.
**Disposition:** **open item — missing topology**. The exact CLR_N pull-up and the
identity/loading of "other CLR sinks" must be confirmed from the native design before
this FMEA is complete. Do not sign off O4 from the condensed text.

### O5 — Adversarial boundary for residual HV (safety interlock integrity)
The declared real cutoff threshold is **250 ms**, but the model uses **225.43 ms**
(47Ω shunt). That 24.57 ms (~9.8%) modeled-vs-real margin is the adversarial
boundary: at the fastest credible fault current and highest VDD (3.4 V), the real
trip may occur *later* than 250 ms while the model still reads "pass." The residual
high-voltage exposure therefore has **no proven guard band**.
**Disposition:** **residual risk, open.** Do not accept the 225.43 ms model as
evidence of the 250 ms requirement. A hardware trip-time measurement at nominal and
worst-case (VDD, temperature, 47Ω tolerance) is required before any claim of
250 ms cutoff.

## Evidence classification
- **Independent on-paper only:** O1–O5 above. Every statement is derived from the
  condensed netlist text; no source schematic, no native netlist, no simulation, no
  measurement. Polarity and topology conclusions are as reliable as that condensation.
- **Not independent / not verified here:** the numbers 1.205, 1.280, 2.85, 3.4,
  225.43 ms, 250 ms, and the load list are operator-supplied constants, accepted but
  not re-derived.

## Physical acceptance gaps (what this review cannot certify)
1. **Comparator trip polarity under real VDD/temp** — no bench sweep of START_TIMER.
2. **Async pulse / fresh-arm race** — no scope data on SEEN_BUS vs. ARMED vs. START_TIMER.
3. **Fault injection** (cap short/open, Q1 C–E, Q1 B–E, 330R open) — none performed.
4. **CLR_N loading and pull-up** — topology incomplete in the condensed netlist.
5. **Residual HV at 250 ms** — the 225.43 ms model is not evidence of the real threshold.
6. **Original-artifact inspection** — design.py and the KiCad native netlist were not
   opened by this reviewer; a review of originals is still required to confirm the
   condensation is faithful.

**Disposition summary:** on-paper FMEA complete for the five named areas; **no
hardware acceptance is claimed**, and items O4 and O5 remain open with physical
verification required.
