# rusEFI: ignition timing, dwell, coils and knock

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Order in which final timing is built
- 2. Corrections and helpers
- 3. Cranking
- 4. Dwell
- 5. Outputs, polarity and modes
- 6. Multispark and trailing spark
- 7. Knock sensing
- 8. Building and refining a spark table
- 9. Configuration flaws to look for

Scope: how the final spark angle is built, dwell, coil outputs and polarity, ignition modes,
multispark, trailing spark, knock sensing and response, building a spark table, and a review
checklist. Trigger offset and timing-light procedure: [trigger.md](trigger.md). Rev limiter and
spark-cut reasons: [protection.md](protection.md). Idle airflow control: [idle.md](idle.md).

Conventions: angles are degrees BTDC, positive = advance. Tables are stored load rows x RPM
columns in the .msq (`ignitionTable` is 16 x 16 on uaEFI, limits -20 to 90 deg; row = `ignitionLoadBins`, column =
`ignitionRpmBins`) [fw: integration/rusefi_config.txt:2222]. Lookups interpolate in 2D;
outside the axis the edge value is held, never extrapolated [lib: util/include/rusefi/interpolation.h:35].

## 1. Order in which final timing is built

Computed in the fast periodic callback from "RPM" (`RPMValue`) and "Ignition: load"
(`ignitionLoad`) [fw: controllers/algo/engine2.cpp:117]. Steps in exact code order:

| # | Step | Setting (TunerStudio location) | Log label / channel |
|---|------|--------------------------------|---------------------|
| 0 | Fixed mode: if `timingMode` = fixed, result is `fixedTiming` and steps 1-12 are skipped [fw: controllers/algo/ignition/ignition_state.cpp:254] | Ignition > Ignition hardware > Timing Mode / Fixed Timing | |
| 1 | Cranking (RPM below `cranking_rpm` or spinning up): cranking advance instead of steps 2-10, see section 3 [fw: controllers/algo/ignition/ignition_state.cpp:261] | Cranking > Ignition | |
| 2 | Base table `ignitionTable` at (`ignitionLoad`, RPM) [fw: controllers/algo/ignition/ignition_state.cpp:48] | Ignition > Ignition advance | |
| 3 | Second table: if `secondIgnitionTableInput` pin is active it replaces the base value outright; otherwise the result is interpolated toward `secondIgnitionTable` by the bias from `secondIgnitionBlendParameter` (0-100 %) [fw: controllers/algo/ignition/ignition_state.cpp:56] | Ignition > Second Ignition Table | "IGN: Second table active" `isSecondIgnitionTableActive` |
| 4 | Traction control: + `tractionControlTimingDrop` (slip x speed) [fw: controllers/algo/ignition/ignition_state.cpp:84] | Advanced > Traction Control Timing Adjustment | "Traction: timing correction" `tractionAdvanceDrop` |
| 5 | Anti-lag active: + `ALSTimingRetardTable` (negative values) [fw: controllers/algo/ignition/ignition_state.cpp:91] | Advanced > Anti-Lag ALS | "ALS: timingALSCorrection" |
| 6 | Ignition blends 1-4: each adds bias% x its table value (degrees) [fw: controllers/algo/ignition/ignition_state.cpp:103] [fw: controllers/math/engine_math.h:103] | Ignition > Ignition Blends | "ignBlendOutput 1" `ignBlendOutput1` |
| 7 | Idle table: if `useSeparateAdvanceForIdle` and idle phase (or coasting with `useIdleAdvanceWhileCoasting`), `idleAdvance` (by RPM) replaces the result below half of `idlePidDeactivationTpsThreshold`, blending back to the running value at the threshold [fw: controllers/algo/ignition/ignition_state.cpp:116] | Idle > Idle Ignition advance | |
| 8 | Launch / pre-launch with `enableLaunchRetard`: returns `launchTimingRetard` as an ABSOLUTE angle (optionally ramped by `launchSmoothRetard`) and skips steps 9-10 [fw: controllers/algo/ignition/ignition_state.cpp:146] | Advanced > Launch Control | |
| 9 | Flat shift (`torqueReductionEnabled` and conditions met): returns `torqueReductionIgnitionRetardTable` value as an ABSOLUTE angle [fw: controllers/algo/ignition/ignition_state.cpp:164] | Advanced > Torque Control | |
| 10 | Nitrous active: - `nitrousIgnitionRetard`; then VVL timing modifier if built in [fw: controllers/algo/ignition/ignition_state.cpp:169] | Advanced > Nitrous Control | |
| 11 | Corrections (running, or cranking only with `useAdvanceCorrectionsForCranking`): + IAT + CLT + idle timing PID - DFCO retard - burst knock - rolling launch retard [fw: controllers/algo/ignition/ignition_state.cpp:223] | see section 2 | "Ignition: IAT correction", "Ignition: CLT correction", "Idle: Timing adjustment", "DFCO: Timing retard", "Burst Knock: timing pull", "Rolling Launch: timing retard" |
| 12 | Lua: x `luaTimingMult` + `luaTimingAdd` (applies even in fixed mode) [fw: controllers/algo/ignition/ignition_state.cpp:290] | Lua script | "Ignition: Lua timing add" / "Ignition: Lua timing mult" |
| = | Logged as "Ignition: Timing: base ignition" `baseIgnitionAdvance` [fw: controllers/algo/engine2.cpp:128] | | |
| 13 | Dynamic mode only: - knock retard - rev-limit soft retard [fw: controllers/algo/engine2.cpp:120] | Knock Control; Limits and fallbacks | "Knock: Retard" `m_knockRetard` |
| = | Logged as "Ignition: Timing: ignition" `correctedIgnitionAdvance` | | |
| 14 | Per cylinder: + `ignTrims1_table`.. (cylinder N's table) + `sparkHardwareLatencyCorrection` (us converted to degrees at current RPM) [fw: controllers/algo/engine2.cpp:152] | Ignition > Cylinder ign trims; Ignition hardware | "Ign: Timing Cyl N" `ignitionAdvanceCyl1`.. |
| 15 | Scheduling: angle + firing-order position + `timing_offset_cylinder1`.. (per cylinder); dwell starts `dwellDurationAngle` earlier [fw: controllers/engine_cycle/spark_logic.cpp:127] [fw: controllers/math/engine_math.cpp:131] | Advanced > Cylinder offsets | |

Things that surprise tuners from other ECUs:
- "base ignition" in the log is NOT the table value. It already contains IAT/CLT/idle/DFCO/burst
  corrections and Lua. To see the raw table value, look up the table at "RPM" and "Ignition: load".
- `minimumIgnitionTiming` / `maximumIgnitionTiming` do nothing. The clamp is commented out in
  the scheduler and the fields are commented out of the TunerStudio dialog (issue 5894)
  [fw: controllers/engine_cycle/spark_logic.cpp:120]. The help text still claims a clamp. Nothing
  stops a bad table cell, blend or Lua value from reaching the coil.
- Launch (`launchTimingRetard`) and flat shift (`torqueReductionIgnitionRetardTable`) are absolute
  target angles, not amounts to remove. The launch help text says so; the torque-reduction help text
  says "degrees reduced", which is wrong for this code: entering 10 means 10 deg BTDC. If the
  table's X axis source is invalid, the flat-shift value is 0 deg [fw: controllers/algo/shift_torque_reduction_controller.cpp:168].
  Both are still modified afterwards by step 11, knock, rev-limit retard and trims, so "absolute"
  is only approximately absolute.
- Fixed timing mode is not clean: Lua, per-cylinder trims and latency correction still apply
  [fw: controllers/algo/engine2.cpp:152]. Zero them before setting the trigger offset. The code
  reads `fixedTiming`; `fixedModeTiming` is unused (and labelled "RPM").
- If the throttle-intent sensor is invalid, the idle table (step 7) is silently not applied
  [fw: controllers/algo/ignition/ignition_state.cpp:121].
- Knock retard is one number for the whole engine even though detection is per cylinder
  [fw: controllers/engine_cycle/knock_controller.cpp:111].

### Ignition load
`ignitionLoad` = fuel-algorithm load unless `ignOverrideMode` (Ignition hardware > Override
ignition table load axis) selects MAP, TPS, pedal or cylinder filling %
[fw: controllers/algo/fuel_math.cpp:205]. A failed MAP in override = MAP reads 200 kPa; failed
TPS/pedal reads 100 % [fw: controllers/algo/fuel/fuel_computer.cpp:104], which lands in the
high-load, low-advance corner (safe direction only if the table is shaped normally). The same
load drives the IAT/CLT correction, trims, trailing spark and max-knock-retard axes, whatever their
axis label says (the max knock retard load axis is labelled "%").

## 2. Corrections and helpers

| Item | Settings | Behaviour and defaults |
|------|----------|------------------------|
| IAT | `ignitionIatCorrTable` 8x8 (rows load, cols IAT) | Added. Default 0 up to 30 C, -1/-2/-3 deg at 40/50/60 C; top load row -1/-2 at 50/60 C [fw: controllers/algo/defaults/default_ignition.cpp:18]. Invalid IAT = 0 |
| CLT | `ignitionCltCorrTable` 5x5 (rows load, cols CLT) | Added. Default all zero, temp axis -20..60 C [fw: controllers/algo/defaults/default_ignition.cpp:34]. Invalid CLT = 0 |
| Idle timing PID | `useIdleTimingPidControl`, `idleTimingPid_pFactor` etc., `idleTimingPid_minValue`/`idleTimingPid_maxValue`, `idleTimingSoftEntryTime` (Idle > Closed-loop Ignition idle timing) | Only in idle phase; error = target RPM - instant RPM; output added; reset outside idle [fw: controllers/actuators/idle_thread.cpp:285]. Dialog hint: P 0.1 = 10 deg per 100 RPM. With modeled-flow idle the value comes from that model instead |
| DFCO | `dfcoRetardDeg` (0-30), `dfcoRetardRampInTime` | Full retard during cut, linear ramp to 0 after fuel returns [fw: controllers/algo/fuel/dfco.cpp:132] |
| Burst knock | `burstKnockEnabled`, `burstKnockRetardTable` (TPS rate %/s x RPM), `burstKnockDecayTime` (Ignition > Burst Knock) | Not knock detection: a tip-in retard (positive table cell = degrees retarded). Active while the TPS accel-enrichment detector is above threshold; rate = largest TPS step / `tpsAccelLookback`; then decays linearly. Negative cells = 0. Default off [fw: controllers/modules/burst_knock/burst_knock.cpp:13] [changelog: Unreleased] |
| Rolling launch | Advanced > Rolling Launch Control, `rollingLaunchRampOutTime` | Retard ramps out after release [fw: controllers/modules/rolling_launch/rolling_launch.cpp:143] [changelog: Unreleased] |
| Rev-limit soft retard | `rpmSoftLimitTimingRetard` (default 4), `rpmHardLimit`, `rpmHardLimitHyst` | Only if `cutSparkOnHardLimit`. Ramps 0 at (limit - hyst) to full at limit [fw: controllers/limp_manager.cpp:77] [fw: controllers/limp_manager.cpp:423] |
| Cylinder trims | `ignTrims1_table`..(4x4, +-25 deg, `ignTrimRpmBins` x `ignTrimLoadBins`) | Indexed by physical cylinder number. The TunerStudio menu hides trims 2-12 unless injection is enabled (ini quirk) |
| Latency | `sparkHardwareLatencyCorrection` (0-250 us) | Adds us / (us per degree). 100 us = 0.6 deg at 1000 RPM, 3.6 deg at 6000 RPM [fw: controllers/algo/ignition/ignition_state.cpp:413]. Leave 0 unless a timing light shows drift with RPM |

## 3. Cranking

- Cranking = RPM below `cranking_rpm`, or spinning up with non-zero RPM
  [fw: controllers/engine_cycle/rpm_calculator.cpp:36].
- `useSeparateAdvanceForCranking` = "Fixed (auto taper)": interpolates from
  `crankingTimingAngle` (default 6 deg [fw: controllers/algo/defaults/defaults.h:21]) at the lowest
  cranking RPM seen up to the running value at `cranking_rpm` [fw: controllers/algo/ignition/ignition_state.cpp:244].
  The wiki presents it as a fixed angle; it is not fixed above minimum cranking RPM.
- "Table": `crankingAdvance` by `crankingAdvanceBins` (4 points), used directly.
- Dwell while cranking is `ignitionDwellForCrankingMs` (default 6 ms), never the table
  [fw: controllers/algo/ignition/ignition_state.cpp:356].
- Before phase sync, and while spinning up, "Individual Coils" fires as wasted spark, driving both
  coils of each pair [fw: controllers/math/engine_math.cpp:78] [fw: controllers/engine_cycle/spark_logic.cpp:148].
  Without a cam sensor this lasts forever: a crank-only COP setup always runs wasted spark.

## 4. Dwell

| Setting | Meaning |
|---------|---------|
| `sparkDwellValues` by `sparkDwellRpmBins` (8 points, ms) | Base dwell. Default 4 ms flat [fw: controllers/algo/defaults/default_ignition.cpp:112] |
| `dwellVoltageCorrValues` by `dwellVoltageCorrVoltBins` (8 points) | Multiplier on base dwell by battery voltage. Default 1.0 everywhere over 8-15 V. A value below 0.1 is treated as 1.0 [fw: controllers/algo/ignition/ignition_state.cpp:370] |
| `dwellDutyModeEnabled`, `dwellDutyPercent` | Dwell = percent of time between sparks on that coil (Ford TFI wants 50 %). Ignores both curves [fw: controllers/algo/ignition/ignition_state.cpp:357] |
| `ignitionDwellForCrankingMs` | Cranking dwell |

Log: "Ignition: base dwell" `baseDwell`, "Ignition: Dwell voltage correction",
"Ignition: coil charge time" `sparkDwell`, "Ignition: dwell duration" `dwellDurationAngle` (deg),
"Ignition: coil duty cycle" `coilDutyCycle` (dwell x sparks per coil per cycle / cycle time)
[fw: controllers/engine_cycle/spark_logic.cpp:735].

Protection and diagnostics:
- No automatic dwell limit at high RPM. Only a warning when dwell angle exceeds half the cycle
  (single coil: cycle / cylinders / 1.1) [fw: controllers/engine_cycle/spark_logic.cpp:572].
  Reduce dwell at high RPM yourself on wasted spark and distributor setups.
- If the firing event is waiting for a future tooth, a backup fire is scheduled at 1.5 x dwell
  [fw: controllers/engine_cycle/spark_logic.cpp:512]; counted in "Ignition: overcharge canceled".
- Actual/requested dwell ratio outside 0.8-1.2 increments "Ignition: overcharge warnings" /
  "Ignition: undecharge warnings"; ratio in "Ignition: Dwell deviation" [fw: controllers/engine_cycle/spark_logic.cpp:255].
  Rising counters usually mean trigger noise or a too-coarse trigger wheel at that RPM.
- "Ignition: sparkOutOfOrder" counts dwell starts skipped because the fire already happened
  (noisy trigger) [fw: controllers/engine_cycle/spark_logic.cpp:337].

Starting values [assumed: confirm on the coil datasheet or OEM data]: smart COP coils 1.5-3 ms at
14 V, more at low voltage; distributor and wasted-spark coils 2.5-4 ms. The 4 ms default and 6 ms
cranking default are long for many modern COP coils.

## 5. Outputs, polarity and modes

**Coil polarity, the setting that burns coils.** `ignitionPinMode` (Advanced > Advanced hardware >
"Ignition Output Mode"): default, default inverted, open collector, open collector inverted. It
applies to every ignition output (`ignitionPins1`..) and trailing output (`trailingCoilPins1`..) [fw: controllers/system/efi_gpio.cpp:358].
The firmware sets the output active for the whole dwell and releases it to fire
[fw: controllers/engine_cycle/spark_logic.cpp:355]. If the polarity is wrong, the coil
charges all the time except during the intended dwell, and an igniter or smart coil overheats in
seconds. The TunerStudio dialog warns that the mode is dangerous, that 99 % of installs use
"default" and some Hondas use "default inverted" [fw: tunerstudio/generated/rusefi_uaefi.ini:9521].
Verify the polarity before leaving a coil connected: with ignition on and engine stopped, check
the driver output level against the coil's schematic, or power the first test from a current-limited
supply and unplug at once if current stays high or the coil or igniter warms [assumed: standard
bench practice]. Do not test by touching a hot coil. Bench test (Controller > Bench test) fires
pulses on the coil outputs. [wiki: Ignition-Modes]

**Ignition mode** `ignitionMode` (Ignition hardware > Mode) [fw: controllers/engine_cycle/spark_logic.cpp:66]:

| Mode | Output used for a cylinder |
|------|----------------------------|
| Single Coil | `ignitionPins1` always |
| Wasted Spark | output of the cylinder at (firing position mod cylinders/2), e.g. 1-3-4-2: "Ignition Cylinder 1" fires cyl 1+4, "Ignition Cylinder 3" fires cyl 3+2. With `twoWireBatchIgnition` (Individually wired Wasted Spark) both partners' outputs fire |
| Individual Coils | each cylinder its own output; wasted spark until phase sync |
| Two Distributors | alternates between the outputs of the first two cylinders in the firing order (1-3-4-2: "Ignition Cylinder 1" and "Ignition Cylinder 3") |

- "Ignition Cylinder N" is physical cylinder N. rusEFI applies `firingOrder` itself, so wire coil N
  to output "Ignition Cylinder N". Do not wire in firing order. `firingOrder` must match
  `cylindersCount` or the firmware errors.
- Odd cylinder count with wasted spark is supported (since November 2024) and allows running
  without a cam [changelog: November 2024].
- `timing_offset_cylinder1`.. (Advanced > Cylinder offsets) are for odd-fire engines: positive
  retards that cylinder's spark AND fuel. Leave 0 on even-fire engines.
- `isIgnitionEnabled` ("Spark") must be on; with it off no spark is scheduled at all
  [fw: controllers/engine_cycle/spark_logic.cpp:593].

## 6. Multispark and trailing spark

**Multispark** (Ignition > Multispark; `multisparkEnable`): extra sparks after the main one, only
below `multisparkMaxRpm` (default 1500) and never at 0 RPM. Count per event =
floor((60e6 / 360 / RPM x `multisparkMaxSparkingAngle`) / (`multisparkSparkDuration` + `multisparkDwell`)),
capped by `multisparkMaxExtraSparkCount` [fw: controllers/algo/ignition/ignition_state.cpp:306].
Example with defaults (1 ms + 2 ms, 30 deg, max 2) [fw: controllers/algo/defaults/default_ignition.cpp:7]:
1000 RPM -> 5 ms window -> 1 extra spark; 600 RPM -> 8.3 ms -> 2. Not fired when spark is cut.
Log "Ign: Multispark count". Multispark multiplies coil heat; check coil duty at idle. The feature
was fixed in August 2026 [changelog: August 2026]; treat older firmware as suspect.

**Trailing spark** (Controller > Rotary; `enableTrailingSparks`, `trailingCoilPins1`..):
for rotaries and twin-plug heads. Each trailing coil starts charging `trailingSparkAngle` after
the leading coil starts and fires `trailingSparkAngle` after it fires, so it gets the same dwell
[fw: controllers/engine_cycle/spark_logic.cpp:294] [fw: controllers/engine_cycle/spark_logic.cpp:400].
`trailingSparkTable` 4x4 (0-12 deg of delay, `trailingSparkLoadBins` x `trailingSparkRpmBins`;
default 7/9/10/12 deg across RPM) [fw: controllers/algo/defaults/default_ignition.cpp:46].
Log "Ignition: Trailing spark deg" [fw: tunerstudio/generated/rusefi_uaefi.ini:8333].

## 7. Knock sensing

Hardware: uaEFI has one knock input (channel 1), and software knock is enabled by board default
[fw: config/boards/hellen/uaefi/board_configuration.cpp:80]. Other boards may have two
channels (`knockBankCyl1`.. choose the channel per cylinder).

Detection chain (Ignition > Knock Control > Sense):
1. Window: sampling starts `knockDetectionWindowStart` degrees AFTER that cylinder's spark fires,
   not at a fixed crank angle, and lasts `knockSamplingDuration` degrees (defaults 20 and 45)
   [fw: controllers/engine_cycle/knock_controller.cpp:257] [fw: controllers/algo/engine_configuration.cpp:324].
   The wiki describes it as a crank angle. Retarding timing moves the window later with it.
2. Band-pass at `knockFrequency` Hz if above 0; otherwise 900 / (pi x `cylinderBore` / 2) kHz
   (87.5 mm bore -> 6.55 kHz), doubled if `knockDetectionUseDoubleFrequency` = second harmonic (default on,
   so 13.1 kHz for 87.5 mm) [fw: controllers/algo/defaults/default_base_engine.cpp:340]
   [fw: controllers/sensors/impl/software_knock.cpp:133] [fw: controllers/engine_cycle/knock_logic.h:15].
   The harmonic option is ignored when `knockFrequency` is set. Changing `enableSoftwareKnock`
   needs a power cycle.
3. Level = 10 x log10(mean square of filtered signal) in dB, plus the per-cylinder gain from
   `knockGains1_table`.. (Ignition > Knock sensor gain, dB, by `knockGainRpmBins` x `knockGainLoadBins`)
   [fw: controllers/sensors/impl/software_knock.cpp:297] [fw: controllers/engine_cycle/knock_controller.cpp:66].
4. Knock if level > threshold from `knockBaseNoise` (dB) by `knockNoiseRpmBins` (16 points;
   default flat -20 dB) [fw: controllers/engine_cycle/knock_controller.cpp:200].

Response (Knock Control > Response) [fw: controllers/engine_cycle/knock_controller.cpp:77]:
- Each knock event adds (current timing + 20) x `knockRetardAggression`% to the global retard.
  Example: 30 deg, 10 % -> +5 deg per event. Clamped to `maxKnockRetardTable` (6x6, load x RPM).
- Retard returns at `knockRetardReapplyRate` deg/s.
- Fuel: each event adds `knockFuelTrim`% (max 30) x `knockFuelTrimAggression`%, decays at
  `knockFuelTrimReapplyRate` %/s. Applied to every cylinder's fuel.
- Below `knockSuppressMinTps` TPS both are reset to zero immediately [fw: controllers/engine_cycle/knock_controller.cpp:155].
- Defaults: aggression 20 %, reapply 3 deg/s, fuel trim 0, suppress below 10 % TPS, max retard
  2 deg everywhere [fw: controllers/algo/defaults/default_base_engine.cpp:458]. A 2 deg ceiling is
  too small to protect a boosted engine; set the table deliberately.

Log: "Knock: Current level" `m_knockLevel` (peak-held), "Knock: Cyl 1".. `m_knockCyl1`,
"Knock: Threshold", "Knock: Count", "Knock: Retard", "Knock: Max retard", "Knock: Detected recently",
"Knock: Fuel trim when knock". Spectrogram: `enableKnockSpectrogram` with the TS plugin.

Index caution (likely firmware inconsistency, verify before trusting per-cylinder data): the
software knock path passes the firing-order position, not the cylinder number, so "Knock: Cyl N",
"Knock gain cyl N" (`knockGains1_table`..) and `knockBankCyl1`.. refer to the Nth cylinder to fire
[fw: controllers/engine_cycle/spark_logic.cpp:310] [fw: controllers/engine_cycle/knock_controller.cpp:256].
"Ign: Timing Cyl N" is also stored by firing position [fw: controllers/engine_cycle/spark_logic.cpp:125],
while the ignition trims (`ignTrims1_table`..) and `timing_offset_cylinder1`.. use physical cylinder N.

Calibrating the threshold [assumed: standard practice]: log "Knock: Cyl N" and "Knock: Current level"
across RPM at light and moderate load with timing known to be safe; set `knockBaseNoise` a few dB
above the noise floor at each RPM; equalise cylinders with gain tables; confirm with audio
(det-cans) that real knock exceeds the threshold before relying on it. Until then keep
`maxKnockRetardTable` meaningful but do not trust the absence of "Knock: Count" as proof of safety.

## 8. Building and refining a spark table

Default table is a formula, not engine data: base 10 deg below 600 RPM rising to 35 deg at 3000 RPM,
plus 0.1 x (100 - kPa) deg (that term scaled by RPM/3000 below 3000 RPM), MAP capped at 100 kPa
[fw: controllers/algo/defaults/default_ignition.cpp:58]. The firmware builds it only when the fuel algorithm is
speed density; otherwise the table is not filled. So boosted cells at 3000 RPM and up get 35 deg,
which is dangerous. Rebuild the table before any load.

Procedure [assumed: general tuning practice; confirm against OEM or proven maps for the engine]:
1. Set and verify the trigger offset with a timing light in fixed mode ([trigger.md](trigger.md)),
   then return `timingMode` to dynamic and check that the light shows "Ign: Timing Cyl 1" at idle.
2. Set axes: `ignitionLoadBins` from about 20 kPa to the highest expected MAP plus margin (the same
   load meaning as the fuel table unless overridden), `ignitionRpmBins` from cranking to the rev
   limit. Put bins where the engine spends time (idle, cruise, peak torque).
3. Seed from OEM or a similar engine. If none: idle 10-15 deg; light-load cruise 30-40 deg;
   naturally aspirated WOT about 25-32 deg near peak torque; remove about 1-1.5 deg per 10 kPa of
   boost above 100 kPa; low RPM and high load lowest. Keep the table smooth in both directions.
4. Set dwell, IAT and CLT corrections, knock threshold and `maxKnockRetardTable` before load work.
5. Refine on a load-bearing dyno or controlled road runs: add 1-2 deg per step, watch torque and
   knock; stop at MBT (no further gain) or at knock onset minus a margin of 2-3 deg, whichever is
   first. Never advance a cell that logged knock retard.
6. Fill unreached cells by smooth extrapolation, more retarded than neighbours at high load.

What a log tells you:
- Timing at a cell = "Ignition: Timing: ignition" minus corrections that should not be there:
  check "Knock: Retard", "Idle: Timing adjustment", "Burst Knock: timing pull", IAT/CLT corrections.
- Idle hunting with "Idle: Timing adjustment" swinging between its limits = timing PID too
  aggressive or idle table/IAC fighting (see [idle.md](idle.md)).
- "Ign: Timing Cyl N" differing between cylinders with no trims set = a wrong per-cylinder setting.

## 9. Configuration flaws to look for

| Check | Why |
|-------|-----|
| `ignitionPinMode` not "default" without a documented reason | Coil/igniter burn risk |
| `ignitionMode` Individual Coils with no cam input | Always wasted spark; fine, but injection phase also unknown |
| Wasted Spark with COP coils and `twoWireBatchIgnition` off | Only half the coils fire |
| `firingOrder` or coil wiring by firing position instead of cylinder number | Wrong cylinder fires |
| Table still equals the default formula (35 deg in boost cells) | Detonation under boost |
| Any `ignitionTable` cell above about 45 deg or a step above about 5 deg between neighbours | Typo or unsmooth table; no max clamp exists |
| `minimumIgnitionTiming` / `maximumIgnitionTiming` relied on as a safety | They are ignored |
| `torqueReductionIgnitionRetardTable` filled with "amount to remove" | It is absolute timing |
| `launchTimingRetard` positive and large | Absolute; a "retard" of 10 means 10 deg BTDC |
| `sparkDwellValues` flat 4 ms with wasted spark/distributor at high RPM | Coil duty climbs; check "Ignition: coil duty cycle" |
| `dwellVoltageCorrValues` all 1.0 | No compensation at low voltage while cranking |
| `fixedTiming` mode left on, or Lua timing / trims present during offset check | Wrong offset or no timing control |
| `sparkHardwareLatencyCorrection` set without measurement | Silent advance rising with RPM |
| Knock enabled with defaults (`knockBaseNoise` -20 dB flat, max retard 2 deg) | Either constant false knock or too little protection |
| `knockSuppressMinTps` higher than cruise TPS | Knock control disabled at part throttle |
| `useAdvanceCorrectionsForCranking` on | Idle PID and corrections can fight cranking timing |
| Multispark enabled with long `multisparkDwell` | Coil overheating at idle |
| IAT correction positive at high IAT | Adds advance when knock risk is highest |
| `ignOverrideMode` set but correction/trim/knock axes still in kPa | Axes then hold TPS or % values |
