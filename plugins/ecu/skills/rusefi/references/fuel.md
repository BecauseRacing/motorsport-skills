# rusEFI: fuel

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. The pipeline, in code order
- 2. Air-mass models (`fuelAlgorithm`, Fuel > VE, "Fuel strategy")
- 3. VE tables
- 4. Target lambda, stoich, flex
- 5. Injectors (Fuel > Injector Setup)
- 6. Injection mode, timing, staging
- 7. Start-up: priming, cranking, flood clear, after-start, warm-up
- 8. Transient fuel (Fuel > "AE / Transient fueling")
- 9. DFCO (Fuel > "Deceleration fuel cutoff (DFCO)", dialog "Overrun/Decel Fuel Cut")
- 10. Closed loop: STFT and LTFT
- 11. Per-cylinder and other trims
- 12. Injector duty fuel cut
- 13. GDI basics
- 14. Tuning order and the VE correction
- 15. Flaws to look for in a fuel configuration

Scope: every step from air mass to the injector pulse, how to tune each one, and what to check in
someone's fuel setup. Firmware 57e686f (Dec 2026). Table units and .msq layout are in
[tables.md](tables.md). Lambda/duty protections are in [protection.md](protection.md). Idle air is
in [idle.md](idle.md). Boost and MAP sampling are in [airpath.md](airpath.md).

## 1. The pipeline, in code order

The fuel step runs in the fast callback (200 Hz) [fw: controllers/core/main_loop.h:47]. In this order:

| # | Step | Result (log label / channel) |
|---|------|------------------------------|
| 1 | Air-mass model selected by `fuelAlgorithm` gives grams of air per cylinder and a "load" [fw: controllers/algo/fuel_math.cpp:198] | "Fuel: Air: Cylinder airmass" `sdAirMassInOneCylinder`, "Fuel: Load" `fuelingLoad` |
| 2 | VE lookup inside the model: base/idle/second table, then VE blends multiply it [fw: controllers/algo/airmass/airmass.cpp:26] | "Fuel: VE" `currentVe`, "veTableYAxis" `veTableYAxis` |
| 3 | Target lambda = `lambdaTable` + target adders. AFR = stoich x lambda + WOT AFR adder. Base fuel = air / AFR [fw: controllers/algo/fuel/fuel_computer.cpp:22-40] | "Fuel: target lambda" `targetLambda`, "Fuel: base cycle mass" `running_baseFuel` (mg) |
| 4a | Cranking (RPM below `cranking_rpm`): cranking formula, section 7 | "Fuel: Cranking cycle mass" `crankingFuel_fuel` |
| 4b | Running: base x baro x IAT x CLT x after-start x launch/ALS/nitrous/limp multipliers [fw: controllers/algo/fuel_math.cpp:128-144] | "Fuel: Total correction" `totalFuelCorrection`, "Fuel: running" `running_fuel` |
| 5 | DFCO active, so mass = 0 [fw: controllers/algo/fuel_math.cpp:338] | `dfcoActive` |
| 6 | x injection-mode split: sequential 1, batch 0.5 (1 on a single cylinder), simultaneous 1/cyl count [fw: controllers/algo/fuel_math.cpp:276-301] | |
| 7 | + TPS/Lua AE mass per injection (MAP prediction already acted in step 1) [fw: controllers/algo/fuel_math.cpp:363-396] | "Fuel: TPS AE (ms or fraction)" `tpsAccelFuel` |
| 8 | x Lua setFuelMult(), + Lua setFuelAdd() (grams) [fw: controllers/algo/engine2.cpp:88] | |
| 9 | Per cylinder: x STFT(bank) x LTFT(bank) x cylinder trim x (1 + knock fuel trim) [fw: controllers/algo/engine2.cpp:150] | "injectionMass 1".. `injectionMass1` |
| 10 | At each injection event: wall-wetting adjust of the mass, staged split, mass to ms in the injector model [fw: controllers/engine_cycle/main_trigger_callback.cpp:69-90] | "Fuel Wall: correction" `wallFuelCorrection`, "Fuel: Last inj pulse width" `actualLastInjection` |
| 11 | Pulses under 0.05 ms are dropped [fw: controllers/engine_cycle/main_trigger_callback.cpp:133] | |

Things a tuner from another ECU gets wrong:
- Everything is **mass**. There is no "required fuel" or ms base table. The injector model turns
  mass into ms at the end. AE "ms" tables are converted back to mass.
- Injection timing and the duty-cycle figure use the *untrimmed* stage-1 duration, before trims and
  wall wetting [fw: controllers/algo/engine2.cpp:103] [fw: controllers/engine_cycle/fuel_schedule.cpp:122].
- Cranking does **not** apply the CLT warm-up, IAT or baro multipliers (step 4a replaces 4b).
- Trims (step 9) multiply AE fuel too, because AE is added first.

## 2. Air-mass models (`fuelAlgorithm`, Fuel > VE, "Fuel strategy")

Ideal gas: air(g) = VE x displacement(L) x P(kPa) / (0.28705 x T(K)) / cylinders
[fw: controllers/algo/airmass/speed_density_base.cpp:20]. "Standard charge" = the same at
101.325 kPa and 20 C, about 1.204 g per litre of cylinder [fw: controllers/algo/fuel_math.cpp:513].

| Mode | P and T used | VE Y axis and "Fuel: Load" | Fits |
|------|--------------|----------------------------|------|
| Speed Density (0) | MAP (or `effectiveMap` with MAP prediction) and charge temp `sd_tCharge` [fw: controllers/algo/airmass/speed_density_airmass.cpp:23-51] | MAP kPa, or MAP/(baro/101.325) with `useCompensatedMap` (clamped 0.5..1.5) [fw: controllers/algo/airmass/speed_density_airmass.cpp:65] | Default for almost all engines, boosted or not |
| MAF Air Charge (1) | Measured kg/h converted to g per cylinder, then x VE/100 [fw: controllers/algo/airmass/maf_airmass.cpp:41-69] | Air charge load = 100 x cyl air / standard charge (%) | OEM MAF engines; MAF must be calibrated first |
| Alpha-N (2) | P fixed at 101.325 kPa; T = IAT if `alphaNUseIat`, else 20 C [fw: controllers/algo/airmass/alphan_airmass.cpp:19-29] | TPS1 % | ITBs, big cams, unreadable MAP |
| Lua (3) | Script calls setAirmass(grams per cylinder, load %); clamped 0..10 g, 0..1000 %; no VE applied; last value is held [fw: controllers/lua/lua_hooks.cpp:455-462] | Script's load | Custom blends (e.g. Alpha-N at low RPM, MAF above) |

Key consequences:
- **MAF mode: the VE table is a multiplier on measured air.** Fill it with 100 before first start.
  The default VE table (49-120 %) would scale MAF air wrongly [fw: controllers/algo/airmass/maf_airmass.cpp:64] [wiki: MAF].
  A second MAF sensor is summed; if one fails the other is doubled [fw: controllers/algo/airmass/maf_airmass.cpp:18].
- **Alpha-N has no altitude compensation.** The baro correction dialog is greyed out unless
  Fuel strategy is Speed Density, yet `baroCorrTable` still applies whenever a baro sensor exists
  [fw: controllers/algo/fuel_math.cpp:455-475]. Options: a VE blend with "Baro pressure" as blend
  parameter, or temporarily select SD to edit the baro table.
- Speed Density with a failed MAP uses `mapEstimateTable` (RPM x TPS, default 60 kPa everywhere)
  [fw: controllers/algo/airmass/speed_density_airmass.cpp:191]. Fill it from a log ("fallbackMap" shows the estimate).
- The wiki's "MAP/MAF table lookup" modes and ms-based formulas on Fuel-Overview and AlphaN pages
  are outdated; only the four modes above exist.

### Charge temperature (SD only; Fuel > Fuel Corrections > "Charge temperature estimation")
Tcharge = CLT + (IAT - CLT) x coefficient: 0 means CLT, 1 means IAT [fw: controllers/math/speed_density.cpp:98].

| `tChargeMode` | Coefficient from | Defaults |
|---|---|---|
| RPM+TPS (0, default) | Bilinear in RPM and TPS from `tChargeMinRpmMinTps`, `tChargeMinRpmMaxTps`, `tChargeMaxRpmMinTps`, `tChargeMaxRpmMaxTps` | 0.25, 0.25, 0.25, 0.9 [fw: controllers/algo/defaults/default_fuel.cpp:412-415] |
| Air Mass Interpolation (1) | Airflow kg/h from 0 to `tChargeAirFlowMax`, `tChargeAirCoefMin` to `tChargeAirCoefMax` | 0.098 to 0.902 at 153.6 kg/h |
| Table (2) | `tchargeBins` / `tchargeValues` vs airflow kg/h | |

Rate limits `tChargeAirIncrLimit` 1 deg/s and `tChargeAirDecrLimit` 12.5 deg/s [fw: controllers/algo/engine2.cpp:188].
If IAT fails, air temp is taken as 0 C; if CLT fails, IAT is used [fw: controllers/math/speed_density.cpp:74-81].
Low coefficients at idle make VE look low on a hot engine. If a hot restart or heat soak runs
lean or rich, look at this model before the VE table. Log "Air: Charge temperature estimate" `sd_tCharge`.

## 3. VE tables

`veTable` 16x16, % (0.1 step), axes `veRpmBins` x `veLoadBins` (Fuel > VE). Order of the VE lookup
[fw: controllers/algo/airmass/airmass.cpp:26-121], step by step.
1. Load = model load, or `veOverrideMode` None/MAP/TPS (MAP here is raw, not baro-compensated).
2. Second table: if `secondVeTableInput` pin is active, `secondVeTable` replaces VE fully. Else, if
   `secondVeBlendParameter` is set, VE = mix of primary and second by `secondVeBlendBins`/`Values`
   weight (%) [fw: controllers/algo/airmass/airmass.cpp:40-59]. Log "VE: Second table active" `isSecondVeTableActive`.
3. Idle VE (`useSeparateVeForIdle`, Idle > "Idle VE", 4x4 `idleVeTable`, own `idleVeOverrideMode`):
   only while the idle controller is idling or tapering. Full idle VE below
   `idlePidDeactivationTpsThreshold`/2, linear blend to main VE at the threshold, using driver throttle
   intent [fw: controllers/algo/airmass/airmass.cpp:72-87].
4. VE blends 1-4 (Fuel > VE Blends): VE x (1 + bias% x table/100). Table is % adder, own axes, optional
   `veBlends1_yAxisOverride` [fw: controllers/algo/airmass/airmass.cpp:92-110] [fw: controllers/math/engine_math.h:77-104].
   Log `veBlendBias1`, `veBlendOutput1`.

Axis note: LTFT, cylinder trims and injection phase use "Fuel: Load", **not** the VE override
axis [fw: controllers/long_term_fuel_trim.cpp:140]. With `veOverrideMode` set, LTFT cells do not line up with VE cells.

## 4. Target lambda, stoich, flex

- `lambdaTable` 16x16 (Fuel > "Target lambda"/"Target AFR"), axes `lambdaRpmBins` x `lambdaLoadBins`;
  load = `afrOverrideMode` None/MAP/TPS/Acc Pedal/Cyl Filling %. A failed MAP reads 200 kPa and a failed
  TPS 100 % here, so the target goes rich [fw: controllers/algo/fuel/fuel_computer.cpp:100-109].
  Default rows: lambda 1.0 to 60 kPa, 0.90 at 100, 0.77 at 200, 0.73 at 250 kPa [fw: controllers/algo/engine_configuration_defaults.h:108-114].
- Target adders 1-2 (Fuel > Target Lambda/AFR Adders): `targetAfrBlends1_table` is stored in
  **lambda** (0.01 step) whatever the UI shows; the AFR view is gasoline scale 14.7 x lambda
  [fw: controllers/algo/fuel/fuel_computer.cpp:82-90]. Negative = richer.
- WOT enrichment (Fuel > Fuel Corrections > "WOT Enrichment", since the Unreleased build after
  Aug 2026 [changelog: Unreleased]): needs `useEngineStateMachine`, `wotEnrichmentEnabled`, driver
  throttle above `smWotTpsThreshold`. Adds `wotEnrichmentAfrAdder` to the AFR (real AFR units, not gasoline
  scale; negative richens, positive leans) vs seconds at WOT `wotEnrichmentTimeBins` [fw: controllers/modules/wot_enrichment/wot_enrichment.cpp:29-45].
  It changes the published `targetLambda`, so STFT aims at it too.
- Stoich: `stoichRatioPrimary` (default 14.7). With a valid flex sensor, linear to `stoichRatioSecondary`
  (default 9.0) by ethanol % [fw: controllers/algo/fuel/fuel_computer.cpp:43-71]. A stoich ratio below 5 is a critical error.
- Injector flow in cc/min is converted with a fixed density of 0.72 g/cc [fw: controllers/algo/fuel/fuel_computer.h:39];
  E85 is denser, so expect a small fixed offset that VE absorbs.

## 5. Injectors (Fuel > Injector Setup)

Pulse(ms) = mass / (flow x flow ratio) x 1000 + dead time [fw: controllers/algo/fuel/injector_model.cpp:229-271].

| Setting | Meaning |
|---|---|
| `injector_flow`, `injectorFlowAsMassFlow` | cc/min or g/s at the reference pressure |
| `injectorCompensationMode` | None: regulator referenced to MAP, no correction. Fixed rail pressure: returnless; delta-P = ref + baro - MAP. Sensed: uses the fuel pressure sensor by `fuelPressureSensorMode` (Absolute/Gauge/Differential). HPFP fuel mass compensation: GDI manual mode [fw: controllers/algo/fuel/injector_model.cpp:107-155] |
| `fuelReferencePressure` | Gauge pressure where `injector_flow` is rated, default 300 kPa; below 50 is a critical error [fw: controllers/algo/fuel/injector_model.cpp:167] |
| Flow ratio | sqrt(delta-P / reference) [fw: controllers/algo/fuel/injector_model.cpp:190]; 1.0 if the sensor fails or delta-P <= 0 |
| `injector_battLagCorrTable` | Dead time ms, 8 battery-volt bins `injector_battLagCorrBattBins` x 2 pressure bins `injector_battLagCorrPressBins` (default 206.8 and 413.7 kPa). Looked up at the differential pressure, or the reference pressure if compensation is None or the sensor is invalid [fw: controllers/algo/fuel/injector_model.cpp:89-101] [changelog: Unreleased] |
| `useAbsolutePressureForLagTime` | Adds MAP to the lag lookup pressure. "Experimental settings, do not touch" panel; legacy tunes only |
| `injectorNonlinearMode` | Polynomial: below `applyNonlinearBelowPulse`, adds sum of `injectorCorrectionPolynomial1..8` x pw^n. Ford: below `fordInjectorSmallPulseBreakPoint` (mg) uses `fordInjectorSmallPulseSlope` (g/s; set flow units to g/s) plus an offset that keeps the curve continuous [fw: controllers/algo/fuel/injector_model.cpp:280-318] |
| `useInjectorFlowLinearizationTable` | Replaces **the whole model, dead time included**, with `injectorFlowLinearization` (ms vs mg x bar); 2x2 on uaefi [fw: controllers/algo/fuel/injector_model.cpp:237-244] |

Log: "Fuel: injector lag" `m_deadtime`, "Fuel: Injector pressure delta" `pressureDelta`,
"Fuel: Injector pressure ratio" `pressureRatio`, "Fuel: injector duty cycle" `injectorDutyCycle`.
Dead time must come from the injector data sheet or a flow test, at the right pressure. Wrong dead
time shows as VE "needs" that change with battery voltage and are worst at idle and light cruise.

## 6. Injection mode, timing, staging

- `injectionMode` / `crankingInjectionMode`: Simultaneous, Sequential, Batch, Single Point. Default
  running Sequential, cranking Simultaneous [fw: controllers/algo/defaults/default_cranking.cpp:10].
  Sequential falls back to batch until cam phase is known, if a cam input is configured
  [fw: controllers/algo/engine.cpp:609-625] [wiki: Injection-Modes]. Log "Fuel: Injection mode" `currentInjectionMode`.
- `injectionPhase` 16x16 (Fuel > Injector Setup > "Injection Timing"), deg relative to each cylinder's
  compression TDC, negative = before, axes `injPhaseRpmBins` x `injPhaseLoadBins` (Fuel: Load).
  `injectionTimingMode` picks End, Start or Center of the pulse [fw: controllers/engine_cycle/fuel_schedule.cpp:88-110].
  Port default -400 deg with End [fw: controllers/algo/defaults/default_fuel.cpp:409], i.e. pulse ends
  40 deg before the intake-stroke TDC (closed valve). The GDI preset uses -200 with Center.
- At 90 % duty or more the start angle is frozen so pulses are not missed [fw: controllers/algo/engine2.cpp:162].
- Staged injection (Fuel > "Staged injection"): `enableStagedInjection`, `injectorSecondary_flow`,
  own compensation mode, reference pressure and dead time `injectorSecondary_battLagCorrTable`.
  `injectorStagingTable` 6x6 % on secondary, axes RPM x the lambda-table load. Turns on above 10 %,
  off below 3 %, clamped to 90 % [fw: controllers/algo/fuel_math.cpp:538-560]. No small-pulse model on
  the secondary. Staging is disabled in Simultaneous mode [fw: controllers/engine_cycle/main_trigger_callback.cpp:72].

## 7. Start-up: priming, cranking, flood clear, after-start, warm-up

| Phase | Settings (Cranking menu) | Mechanism |
|---|---|---|
| Prime | `primingDelay` (+0.1 s minimum), `primeBins`/`primeValues` mg vs CLT (`primeFlexTable` with `flexCranking`) | One pulse on all injectors at key-on when stopped; mass through the injector model. Skipped if CLT failed, the engine spins, or flood clear is held. A backup-RAM key counter stops repeats when the key is cycled without starting [fw: controllers/engine_cycle/prime_injection.cpp:13-41, 55-85]. Defaults 755 mg at -40 C to 40 mg at 100 C, sized for about 500 cc cylinders [fw: controllers/algo/defaults/default_fuel.cpp:350-353] |
| Cranking | `cranking_rpm` (default 550), `useRunningMathForCranking` ("Fixed"/"Fuel Map") | Fixed: `crankingCycleBaseFuel` mg per cylinder, 8 cycle counts x 4 CLT (default 27 mg flat). Fuel Map: running base fuel. Then x `crankingFuelCoef` vs CLT (or `crankingFuelFlexTable` CLT x ethanol) x `crankingTpsCoef` vs throttle [fw: controllers/algo/fuel_math.cpp:42-114]. Then the cranking injection-mode split |
| Flood clear | `isCylinderCleanupEnabled` | While not running and driver throttle > 90 %, fuel is cut [fw: controllers/limp_manager.cpp:330-335]. The TS help says 95 %; the code uses 90 % |
| After-start | `postCrankingFactor` 6x6 (CLT x `postCrankingDurationBins` engine-cycle count) | Multiplier, floored at 1.0; ends after the last count bin [fw: controllers/algo/fuel_math.cpp:430-453]. Default 1.2 flat for 0-150 [fw: controllers/algo/defaults/default_cranking.cpp:27-29]. Log "Fuel: Post cranking mult" |
| Warm-up | `cltFuelCorr` vs `cltFuelCorrBins` (Fuel > "Warmup enrichment") | Default 1.50 at -40 C to 1.00 from 80 C [fw: controllers/algo/defaults/default_fuel.cpp:31-75]. Failed CLT gives 1.0 |
| IAT | `iatFuelCorr` (Fuel > "IAT multiplier") | Applied in every mode, on top of the SD density math; normally flat 1.0 for SD |

The cycle-count axes count from the start of cranking and reset when the engine stops. The wiki
Cranking page still describes a fixed ms pulse and a "duration multiplier"; both are obsolete.

## 8. Transient fuel (Fuel > "AE / Transient fueling")

`accelEnrichmentMode`: MS Adder, Percent Adder, MAP Prediction, Lua. **Wall wetting is separate and
runs in every mode** [fw: controllers/algo/accel_enrichment.cpp:13].

TPS detector: TPS is sampled at 20 Hz. The largest single-sample rise in the last `tpsAccelLookback` s
is compared with `tpsAccelEnrichmentThreshold` (%/sample, i.e. per 50 ms; default 40)
[fw: controllers/algo/accel_enrichment.cpp:235-262] [fw: controllers/algo/defaults/default_fuel.cpp:436].
The code comment "per engine cycle" next to that default is wrong. `tpsAccelLookback` 0 disables MS/Percent AE.

| Mode | Amount |
|---|---|
| MS Adder | `tpsTpsAccelTable` (rows "to" TPS, columns "from" TPS) in ms, converted to mass with flow (no dead time), x `tpsTspCorrValues` vs RPM, x flex mult. Then x the injection-mode split [fw: controllers/algo/accel_enrichment.cpp:55-100] [fw: controllers/algo/fuel_math.cpp:372-376] |
| Percent Adder | Same table as a **fraction**: 0.20 = +20 % of the injection mass. The injection-mode split is applied to the fraction too, so +20 % is only +20 % in Sequential [fw: controllers/algo/fuel_math.cpp:363-370]. Switching modes reinterprets values without conversion |
| Pump spreading | `tpsAccelFractionPeriod` (cycles), `tpsAccelFractionDivisor`; decel `tpsDecelEnleanmentThreshold`/`Multiplier` |
| MAP Prediction | SD only. On a TPS event, if `mapEstimateTable` predicts more than measured MAP, fuel uses the prediction, blending to the real MAP over `predictiveMapBlendDurationValues` s vs RPM. Ends early when MAP catches up or TPS falls by the threshold [fw: controllers/algo/airmass/speed_density_airmass.cpp:84-174]. Log "Effective MAP", "AE: Map Prediction Active" |
| Lua | Script calls setAccelEnrichment(grams per cycle); expires after 200 ms; zero in DFCO [fw: controllers/algo/accel_enrichment.cpp:114-136] |

Wall wetting (X-tau): `complexWallModel` Basic uses `wwaeTau` (s) and `wwaeBeta` (fraction); Advanced uses
`wwTauCltValues`/`wwBetaCltValues` x `wwTauMapValues`/`wwBetaMapValues`. alpha = exp(-120/(RPM x tau));
commanded = (desired - (1-alpha) x film)/(1-beta) [fw: controllers/algo/wall_fuel.cpp:56, 174].
Off when tau or beta < 0.01, below 100 RPM, or cranking [fw: controllers/algo/wall_fuel.cpp:148-170].
**On by default for port engines: tau 0.3, beta 0.3** [fw: controllers/algo/defaults/default_fuel.cpp:285-289];
the GDI preset sets both to 0. Wall wetting runs per injection event, after trims, and on both batch pulses.
Log "Fuel Wall: amount" `wallFuel`, "Fuel Wall: correction" `wallFuelCorrection`.

Tune transients after VE, warm, with steady-state lambda right. Wall wetting with sane tau/beta covers
most of it on port injection; add TPS AE only for what remains. Do not run two strong methods at once.

## 9. DFCO (Fuel > "Deceleration fuel cutoff (DFCO)", dialog "Overrun/Decel Fuel Cut")

All modes need `coastingFuelCutEnabled`, CLT above `coastingFuelCutClt`, MAP below `coastingFuelCutMap`
(+/-1 kPa hysteresis, only if a MAP sensor exists), no recent VE edit, no Lua inhibit
[fw: controllers/algo/fuel/dfco.cpp:9-37]. `dfcoFuelCutMode` (since Unreleased [changelog: Unreleased]):
- Overrun: driver throttle < `coastingFuelCutTps`, RPM above `coastingFuelCutRpmHigh` (restore below
  `coastingFuelCutRpmLow`), speed >= `coastingFuelCutVssHigh` (restore below `coastingFuelCutVssLow`),
  optional `coastingFuelCutRequiresGear` [fw: controllers/algo/fuel/dfco.cpp:39-70].
  **Without a VSS, speed reads 0, so both VSS settings must be 0 or DFCO never cuts.**
- Decel / Both: needs `useEngineStateMachine`; cuts in state "Decelerating", or on RPM falling faster than
  `smDecelRateThreshold` when no VSS is configured. The overrun TPS/RPM/speed gates do not apply
  [fw: controllers/algo/fuel/dfco.cpp:71-100].

`dfcoDelay` must pass before the cut [fw: controllers/algo/fuel/dfco.cpp:119-126]; `dfcoRetardDeg` and
`dfcoRetardRampInTime` shape timing; `noFuelTrimAfterDfcoTime` (default 5 s) pauses STFT.
Defaults: off, 1300/1500 RPM, 2 % TPS, 30 kPa, 60 C [fw: controllers/algo/defaults/default_fuel.cpp:174-181].

## 10. Closed loop: STFT and LTFT

**STFT** (Fuel > "Short term fuel trim/Closed loop"): `fuelClosedLoopCorrectionEnabled` (default off).
Only **4 regions**, not a table: Idle (RPM < `stft_maxIdleRegionRpm`), Overrun (load < `stft_maxOverrunLoad`),
Power (load > `stft_minPowerLoad`), else Cruise [fw: controllers/math/closed_loop_fuel.cpp:42-67]. Load is
"Fuel: Load" (kPa in SD). Settings per region `stft_cellCfgs1_timeConstant`, `stft_cellCfgs1_maxAdd`, `stft_cellCfgs1_maxRemove` (cells 1..4:
1 Idle, 2 Overrun, 3 Power, 4 Cruise), hard cap +/-25 % [fw: controllers/math/closed_loop_fuel_cell.cpp:51].
Integrator: trim += (lambda measured - target)/timeConstant x 0.005 s, time constant clamped 0.1..100 s;
measured above target (lean) adds fuel. The deadband (`stft_deadband`, 0.5 %) is compared with the absolute lambda
error, so 0.5 means 0.005 lambda. `stftIgnoreErrorMagnitude` uses a fixed 0.1 error
[fw: controllers/math/closed_loop_fuel_cell.cpp:9-34] [fw: controllers/math/closed_loop_fuel_cell.cpp:75-86]. `stateBasedStft` picks regions from
the engine state machine instead.
Correction runs only after `stft_startupDelay` (default 60 s), CLT >= `stft_minClt`, not tuning.
Learning also pauses outside `stft_minAfr`..`stft_maxAfr`, which are **gasoline-scale AFR** (lambda x 14.7)
whatever the fuel [fw: controllers/math/closed_loop_fuel.cpp:110], within `noFuelTrimAfterDfcoTime`,
`noFuelTrimAfterAccelTime`, 2 s after any fuel cut, and during launch. Defaults: 12-17 AFR, 60 C, 0.5 %
deadband, 30 s, +/-5 % [fw: controllers/algo/defaults/default_fuel.cpp:183-222].
Log "STFT: Bank 1" `stftCorrection1`, "STFT: stftCorrectionState" (0 Enabled, 1 Settings, 2 Tuning, 3 RPM,
4 Cranking Delay, 5 Clt: whole correction stopped), "STFT: stftLearningState 1" `stftLearningState1` (same list plus
6 AFR out of range, 7 DFCO, 8 TPS Accel, 9 Fuel Cut, 10 Launch: correction held, not integrating)
[fw: controllers/algo/rusefi_enums.h:935-946], "STFT: used bin".
Banks: `cylinderBankSelect1..12` maps cylinders to Lambda 1 / Lambda 2.

**LTFT** (Fuel > "Long term fuel trims", added Oct 2025 [changelog: October 2025]): 16x16 per bank on
the **VE axes** (`veRpmBins` x `veLoadBins`, looked up with Fuel: Load). Learns only while STFT is
enabled, in the nearest cell, weighted by distance from the cell centre:
trim += dt/`ltft_timeConstant1`..`ltft_timeConstant4` x weight x (STFT deviation - trim) [fw: controllers/long_term_fuel_trim.cpp:116-208].
`ltft_enabled` (learn, default on) and `ltft_correctionEnabled` (apply, default off) are separate
[fw: controllers/algo/defaults/default_fuel.cpp:224-243]. LTFT is saved every 1000 learning hits; the UI says saving needs an SD card.
Button "Apply LTFT to VE and reset" multiplies `veTable` by the bank-average (1 + trim)
[fw: controllers/long_term_fuel_trim.cpp:69-88]; it ignores idle VE, second VE and blends.
Derived from the update rule, not tested: with both applying, LTFT settles where trim equals the STFT
deviation, so each holds about half the error (a +10 % fuel need gives about +4.9 % in each). One apply/reset therefore
fixes about half; repeat, or correct VE from logs instead.

**While tuning VE:** turn on `isTuningDetectorEnabled` ("Detect Tuning and Suspend"). Any VE table write
suspends STFT/LTFT, DFCO, TPS AE and Lua AE for 20 s [fw: console/binary/tunerstudio.cpp:336-343, 1316-1320]
[fw: controllers/algo/accel_enrichment.cpp:44]. Log "isTuningNow". Otherwise turn off LTFT correction and either
turn STFT off or include it in the VE math (section 14).

## 11. Per-cylinder and other trims

- `fuelTrims1_table`..`fuelTrims12_table` (Fuel > "Cylinder fuel trims"), 4x4 % (0.2 step, +/-25),
  axes `fuelTrimRpmBins` x `fuelTrimLoadBins` (Fuel: Load) [fw: controllers/algo/fuel_math.cpp:520-534].
  Use for runner/flow imbalance proven by per-cylinder EGT or lambda, not to fix one sensor.
- Knock fuel trim (`knockFuelTrim` etc.) adds fuel on knock; see [ignition.md](ignition.md).
- Lua setFuelMult()/setFuelAdd() apply before trims; see [lua.md](lua.md).

## 12. Injector duty fuel cut

Duty = untrimmed stage-1 pulse x injections per cycle / cycle time. Cut when above
`maxInjectorDutyInstant` (default 110 %) or above `maxInjectorDutySustained` (96 %) for
`maxInjectorDutySustainedTimeout` (0.5 s); fuel returns only below 20 % duty
[fw: controllers/limp_manager.cpp:287-316] [fw: controllers/algo/defaults/default_fuel.cpp:457-461].
A tune that touches 96 % at the top of the rev range will cut fuel at full load; log "Fuel: Cut Code".

## 13. GDI basics

GDI preset: sequential everywhere, high-pressure sensor (`injectorPressureType` High), Sensed rail
pressure with `fuelReferencePressure` 10000 kPa, flat 0.2 ms lag, wall wetting off
[fw: controllers/algo/defaults/default_base_engine.cpp:73-94]. Manual mode `injectorCompensationMode` =
"HPFP fuel mass compensation" multiplies mass by `hpfpFuelMassCompensation` (rail bar x mg) instead of
the sqrt flow ratio [fw: controllers/algo/fuel/injector_model.cpp:255-271]. Pump: `hpfpCamLobes`,
`hpfpPumpVolume`, `hpfpTarget` (kPa vs RPM x load), PI `hpfpPidP`/`hpfpPidI`; feed-forward is requested fuel
volume per lobe / pump volume plus `hpfpCompensation` [fw: controllers/engine_cycle/high_pressure_fuel_pump.cpp:78-91].
Zero lobes leaves the pump inactive [changelog: Unreleased]. Log "GDI: HPFP requested duty".
Likely firmware bug: the GDI pulse-length cut compares the pulse in ms with `mc33_t_hold_tot` in us, so it
almost never trips [fw: controllers/limp_manager.cpp:322]. Do not rely on it.

## 14. Tuning order and the VE correction

Order:
1. Base data: displacement, cylinders, firing order, `injector_flow`, reference pressure, compensation
   mode, dead-time table, stoich. Verify the pulse with a known mass on the bench if possible.
2. Fuel strategy and axes (VE and lambda bins covering idle vacuum to max boost; RPM to redline).
3. Lambda target table (decide before VE; VE is only meaningful against a target).
4. Prime, cranking, after-start: get reliable starts at each temperature you can reach.
5. Warm engine, steady state VE: idle, cruise, then load. STFT/LTFT off or suspended, AE excluded.
6. Small-pulse correction if idle/decel lambda wanders with pulse width.
7. Transients: wall wetting, then AE or MAP prediction.
8. Warm-up (`cltFuelCorr`) and after-start as the engine is cooled down, then IAT/charge temp.
9. DFCO, then STFT on, then LTFT learning, staged/flex extras last.

VE correction for one sample (all quantities as logged):
  VE_new = VE_old x (lambda measured / "Fuel: target lambda") x STFT x LTFT
Why: fuel mass is linear in VE and in 1/target, and every other factor multiplies. Use the logged
`targetLambda`, which includes adders and WOT enrichment; TunerStudio VE Analyze uses `lambdaTable` itself
and STFT bank 1 (`Gego`, STFT only, no LTFT) as the EGO correction. VE Analyze is therefore wrong whenever adders or WOT enrichment are active.
Keep only samples that are steady: "Fuel: TPS AE: Active" 0, `wallFuelCorrection` near 0, `isMapPredictionActive` 0,
post-cranking mult 1.0, no cut code, `dfcoActive` 0, CLT corr 1.0 (or divide it out), lambda in sensor
range. Shift lambda later in time by the sensor/transport delay (about 0.1-0.3 s; confirm by a step in a log).
Spread the correction to the four surrounding cells by bilinear weight on RPM and `veTableYAxis`; skip
samples far from cell centres. If idle VE was in use (TPS below half the idle threshold), correct
`idleVeTable`, not `veTable`. If the second table was active, correct that one. A VE-correction script
should apply the same rules.

## 15. Flaws to look for in a fuel configuration

- MAF strategy with a VE table not near 100.
- Alpha-N at varying altitude with no baro handling; `alphaNUseIat` off on an engine that sees IAT swings.
- `injector_flow` at a different pressure than `fuelReferencePressure`, or gauge/absolute mixed up
  (reference is gauge). Returnless system left on "None" compensation.
- Sensed rail pressure with no sensor configured: warning and no correction.
- Dead time flat across voltage, or copied from another injector; pressure bins not at real delta-P.
- `useInjectorFlowLinearizationTable` on with an incomplete table (it replaces dead time too).
- Lambda target below 0.75 or above 1.0 at boost; adders treated as AFR offsets (they are lambda).
- VE or lambda load bins not covering the real range (MAP at idle under the first bin, boost above
  the last), or VE override set while LTFT is used.
- `mapEstimateTable` left at 60 kPa on an SD engine (a MAP failure then fuels as 60 kPa everywhere).
- `useSeparateVeForIdle` on with an untuned 4x4 idle VE, or VE Analyze writing the main table at idle.
- Sequential with no cam input (phase is right only half the time).
- Batch mode with "Injection Output" pins not paired as the board expects.
- Cranking: `useRunningMathForCranking` on with VE/lambda rows that do not cover cranking RPM;
  `crankingFuelCoef` near 0 (warning) or huge; prime sized for a different cylinder size.
- `postCrankingFactor` values below 1.0 (ignored) or count bins too short to matter.
- STFT on with `stft_startupDelay` 0, wide limits (+/-25 %) hiding a bad VE, `stft_minAfr`/`stft_maxAfr`
  set in E85 AFR, regions whose load thresholds are not in the active load unit.
- LTFT correction on while tuning VE; LTFT "applied" repeatedly without checking the result.
- DFCO enabled without a VSS while `coastingFuelCutVssHigh` > 0 (never cuts), or `coastingFuelCutMap`
  below real decel MAP.
- Both strong TPS AE and wall wetting at high values (double enrichment); Percent Adder with
  ms-sized numbers (20 means +2000 %).
- `maxInjectorDutySustained` close to the duty at peak power; injectors under-sized for the target.
- Flex: `stoichRatioSecondary` wrong, no flex sensor fallback plan, `flexCranking` off on E85.
- Staged injection in Simultaneous mode (ignored), staging table under 10 % (ignored).
- Wall wetting left at the port defaults on a GDI engine, or on with tau/beta from another engine.
