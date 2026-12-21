# EMU Black: lambda, correcting VE from a log

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [lambda.md](lambda.md); the sections below were moved here unchanged.

## Correcting VE from a log

Documented steps (vendor Autotune):
1. The trim may stay active while logging; coolant warm; steady state; Lambda target table already built [help:
   Fueling#Autotune].
2. Load the same project that made the log and select the same VE table, then run Autotune with RPM, TPS, MAP ranges
   and Transients delay [help: Fueling#Autotune].
3. Apply 100% or 50% to selected cells, equalize unvisited cells by hand, clear the log, repeat [help:
   Fueling#Autotune].
4. Proposed VE is computed from the log, the current VE table and the Lambda target table; the formula is not given
   [pdf: guide3 p32]. Lambda error mult. is the vendor's own per-sample VE factor [help: MiscElements#log_Fuel].

Not documented, so [assumed] and to be tested on the car:
- With the trim at zero: new VE = old VE x Lambda 1 / Lambda target (fuel is inversely proportional to lambda; richer
  than target lowers VE). It matches the idea of Lambda error mult. but its sign and scale are unverified.
- With the trim active: the measured lambda already contains the trim t, so the base-map fuel needed is VE x (1 +
  t/100) x Lambda 1 / Lambda target, assuming the trim multiplies the dose; this also brings the trim back to zero. If
  the trim is additive to the pulse instead, the factor is slightly different. Settle by logging the same cell with
  the trim on and off.
- Cell average: use the mean over samples that pass the exclusions, weighted by dwell time; the vendor shows only the
  sample count.

What to exclude from the samples. The vendor's Autotune rejects RPM, MAP, TPS out of range, transient, overrun, fuel cut,
spark cut, acc enrich and WBO [enum: autotuneRejection]; the rest of this list is [assumed]:
- Cold or warmup periods (CLT below normal, warmup and ASE enrichment active, Lambda target corr. in use), cranking.
- Transients: acceleration or deceleration enrichment, throttle or MAP rate of change, gear shift, within Transients
  delay of any cut; fuel cut, overrun, spark cut.
- Lambda 1 invalid (Lambda is valid 0, heater warm-up, WBO error, CAN lambda 0) and sensor lag: use Lambda delay time
  to align lambda against RPM/MAP.
- Closed loop at its limit: Short term trim equal to Rich limit or Lean limit at that air flow (the loop could not
  correct, so the measured lambda is not the base error), or integral at Integral term limit min/max.
- Clipped MAP: samples at the sensor ceiling say nothing about the VE axis; see [sensors.md](sensors.md).
- Cells whose Lambda target was changed by a switch, flex blend, timer or nitrous correction during the sample.

Settle first ([assumed] practice):
- Which fuel strategy and VE table (veTable or veTable2, Tables switching) the log used.
- Whether Short term trim was on, its reading, and whether the injectors, fuel pressure and baro/IAT/charge
  corrections are right (VE absorbs every error of the fuel model, see [fuel.md](fuel.md)).
- After applying VE, re-log with the trim on and check that it hovers near zero (no stored trim exists to clear).
