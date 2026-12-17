# rusEFI: log diagnosis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Judge the data first
- 2. Telling causes apart: general rules
- 3. Symptoms
  - 3.1 No start
  - 3.2 Hard start
  - 3.3 Starts then dies
  - 3.4 Sync loss, RPM spikes, trigger errors
  - 3.5 Lean or rich, by regime
  - 3.6 Tip-in stumble or bog
  - 3.7 Idle: hanging, hunting, dip on load
  - 3.8 WOT lean and injector static
  - 3.9 Misfire or breakup under load
  - 3.10 Knock
  - 3.11 Boost: creep, spike, oscillation
  - 3.12 Electronic throttle faults
  - 3.13 Unexplained cut or stumble
  - 3.14 Resets and brownouts
  - 3.15 Sensor noise or dropouts
  - 3.16 VVT hunting or not tracking
  - 3.17 Warm restart problems
  - 3.18 MAP sensor saturated
- 4. Common mistakes

From a symptom to a cause, using log channels, then to a setting change or a check for the human,
then to the next log to record. Channel meanings and code tables are in
[log-channels.md](log-channels.md). Recording logs is in [logging.md](logging.md). Mechanisms are in
[fuel.md](fuel.md), [ignition.md](ignition.md), [trigger.md](trigger.md), [idle.md](idle.md),
[airpath.md](airpath.md) and [protection.md](protection.md).

Tool: `scripts/rusefi_log.py` (run with `--help`). Order of work:

1. `rusefi_log.py match LOG --tune TUNE`: does the log belong to this tune? It compares the logged
   VE, target lambda and timing with the tune tables, limits seen acting (cut codes vs
   `rpmHardLimit`, `boostCutPressure`) and the signatures. Mismatch: stop and ask for the right pair.
2. `info LOG`: rate, gaps, reboots, tune CRC, time in each engine state.
3. `events LOG --tune TUNE`: sync errors, warnings, cuts, voltage dips, lean under load, knock,
   duty, MAP or lambda stuck at a sensor limit.
4. `show` / `stats` with `--where` and `--from/--to` around each event.
5. `rusefi_log.py ve`, `rusefi_log.py track idle|boost|etb|lambda|vvt1`, `rusefi_log.py tipin` for the tuning questions.
6. Propose a change as a diff, and say which log will prove it worked.

## 1. Judge the data first

Do these checks before you believe any channel. Stop and ask for a better log when one fails.

| Check | How | Failing means |
|---|---|---|
| Right tune | `rusefi_log.py match` says match; "Tune CRC16" constant; "needBurn" 0 | Analysis against the wrong `.msq`. Ask for the tune that was running, or extract it from a PC `.mlg` |
| One session | `info`: no time resets, no "Uptime" drop | A reboot splits the log. Analyse the parts separately, then diagnose the reboot (section 3.14) |
| Rate fits the question | Median step: SD default 50 Hz [fw: controllers/algo/engine_configuration.cpp:402]; TS about 100 Hz | 20 ms cannot show a single misfire or tooth error. Use the tooth logger or a trigger log for those ([trigger.md](trigger.md)) |
| Gaps | `info` gap list; "SD: Logging state" | Missing time around the event. SD loses up to about 10 records on power loss [fw: hw_layer/mmc_card.cpp:1435] |
| Sensors valid | "Error: CLT", "Error: MAP", "Error: TPS"... all 0; no jumps to exactly 0 (`events` kind `sensor-dropout`) | An invalid sensor is logged as 0, and the fuel and idle maths run on fallback values |
| Sensors in range | `events` kinds `map-saturated`, `lambda-pinned` | Above the sensor range the true value is unknown (section 3.18) |
| Wideband works | "Lambda" moves with load; not stuck; 0 means not ready | Every fuel conclusion fails. With a CAN wideband also check "WBO1: State code" = 2 (TunerStudio log only) |
| Lambda lag | In `rusefi_log.py tipin`, lambda moves about 0.05 to 0.3 s after TPS | Without a shift, transients look like VE errors. `ve --lambda-delay` handles it |
| Warm engine | "CLT" above about 70 °C and "Fuel: CLT correction" near 1 for VE work | Warm-up enrichment hides VE error; do not tune VE cold |
| Closed loop state | "STFT: stftCorrectionState" | Trims at 0 may only mean STFT was off, not that fuelling was right |

What a log cannot prove:

- The cause of a mechanical fault: a vacuum leak, a weak pump, a cracked plug, a slipped belt, wrong
  cam timing or a bad ground look the same as a tuning error. A log only narrows the list.
- Timing is right: "Ignition: Timing: ignition" is what the ECU commanded. Check it with a timing
  light at a fixed angle (`timingMode` fixed, `fixedTiming`) once per trigger setup.
- Actual fuel mass: the injector data (`injector_flow`, `injector_battLagCorrTable`) is an input,
  not a measurement. A VE that "fixes" lambda may be hiding wrong injector data.
- Knock: "Knock: Count" is a filtered sensor signal crossing a threshold. Without a calibrated
  noise floor it can be all noise, or miss real knock.
- Per-cylinder events at SD rate. Instant-RPM and misfire signs need a fast PC log or the tooth logger.
- Anything after the last record when power was cut. The tail may be zero-filled.

## 2. Telling causes apart: general rules

- Cut first. Any non-zero "Fuel: Cut Code" or "Ign: Cut Code" explains a stumble before the tune
  does. Decode in [log-channels.md](log-channels.md) section 4.1. DFCO shows only as "dfcoActive".
- Sync before fuel. A trigger error during the event makes every fuel and spark channel suspect.
- Lean or rich with STFT pinned at its limit (25 % hard cap) means the base fuel is far off, or
  the lambda sensor is wrong [fw: controllers/math/closed_loop_fuel_cell.cpp:51].
- Same error at all loads and RPM: injector flow, fuel pressure, stoich or sensor calibration.
  Error that grows at small pulse widths: dead time. Error in a few cells: VE.
- Lean that comes with a pressure drop in "Fuel pressure (low)" is a fuel supply problem, not VE.
- An error that scales with battery voltage (alternator on/off, fan start) is dead time.

## 3. Symptoms

Each block: look at, tell apart, act, next log.

### 3.1 No start (cranks, does not fire)

- Look: "RPM" during cranking, "Engine" bit 1, "Sync: We have sync", "Sync: We Know Engine Phase",
  cut codes, "VBatt", "Fuel: Last inj pulse width", "Trigger Error Counter", warnings.
- Tell apart:
  - RPM stays 0 while cranking: no trigger signal. Wrong `trigger_type`, `triggerInputPins1`,
    wiring, VR polarity. Warning 9000/9003 or no edges in "Hardware events since boot 1".
  - RPM shown, cut code 12: phase not known; cam input or `isPhaseSyncRequiredForIgnition`.
  - Cut code 14: no ignition voltage seen; cut code 2: injection or ignition disabled in the tune.
  - Cut code 11: flood clear, the pedal or TPS reads above 90 % while not running [fw: controllers/limp_manager.cpp:330].
  - Pulse width 0 or tiny: cranking fuel (`crankingCycleBaseFuel`, `crankingFuelCoef`) or CLT
    invalid. Huge pulse and wet plugs: too much cranking fuel.
  - "VBatt" under 7 V for more than 1 s while cranking raises warning 562: battery or cable [fw: controllers/algo/engine.cpp:203].
- Act: fix the first failing item only. Timing at cranking: `crankingTimingAngle`.
- Next log: key on 3 s, crank 5 s, PC log at full rate, plus a tooth log if sync is in doubt.

### 3.2 Hard start (long crank, then starts)

- Look: time from first RPM to "RPM" above `cranking_rpm`, lambda during cranking, "Engine" bit 1, CLT.
- Tell apart: late phase sync (cut 12 for many revolutions: wheel needs more revs to sync); too
  lean (lambda high, rises when you crank with throttle cracked); too rich (lambda pinned rich,
  starts after flood clear); fuel pressure building late (no prime: `primeValues`, `primeBins`).
- Act: cranking fuel by CLT and cycle count (`crankingCycleBaseFuel`, axes `crankingCycleBins`,
  `crankingCycleFuelCltBins`), `crankingTpsCoef`, prime pulse.
- Next log: cold start and hot start separately, each from key-on.

### 3.3 Starts then dies

- Look: first 10 s after RPM passes `cranking_rpm`: lambda, "Fuel: Post cranking mult",
  "Idle: Position", cut codes, "Sync: We Know Engine Phase".
- Tell apart: lean dip after the start enrichment ends (`postCrankingFactor`,
  `postCrankingDurationBins`); idle air too low (position small, RPM falls with lambda fine);
  cut code 12 or 6 (oil pressure not seen within 5 s, `minOilPressureAfterStart`
  [fw: controllers/limp_manager.cpp:207]); fuel pump only primed (pump relay wiring).
- Act: after-start enrichment, idle open-loop position at cold CLT (`cltIdleCorrTable`), oil
  pressure settings.
- Next log: several starts at different CLT.

### 3.4 Sync loss, RPM spikes, trigger errors

- Look: `events` kinds `trigger-error`, `sync-loss`, `phase-resync`, `rpm-spike`; "orderingErrorCounter";
  "sync: instant RPM"; RPM and "VBatt" at the moment.
- Tell apart:
  - Counter +100 steps: while synced, a tooth interval more than 3000 times the previous one: a glitch edge
    right before a real one, or a long pause. A missing tooth gives +1, not +100
    [fw: controllers/trigger/trigger_decoder.cpp:606].
  - +1 steps: tooth count mismatch, wrong wheel setting or a damaged tooth.
  - Ordering errors: same edge twice, VR polarity or the wrong edge [fw: controllers/trigger/trigger_decoder.cpp:553].
  - `rpm-spike` marked "single step" (RPM jumps once and stays): usually not the trigger but a
    break in the log itself (records dropped, files joined) or a real sudden change such as a cut
    or a clutch. Check "Time" steps and cut codes first. "Spike that returns" is the noise pattern.
  - Only at high RPM: VR signal too large or threshold; only at cranking: VR too small or the wheel gap.
  - Coincides with ignition events or a voltage dip: EMI or grounds. Human check: shielding, coil grounds.
  - Phase re-sync while running: cam signal noise, or `vvtOffsets1` near a decision edge.
- Act: settings only if the wheel definition is wrong; otherwise wiring. Do not hide errors by
  relaxing gaps (`overrideTriggerGaps`) without a tooth log.
- Next log: tooth logger at idle and at the RPM where it fails; trigger CSV on SD if needed.

### 3.5 Lean or rich, by regime

First run `track lambda` and `ve`. Then:

| Regime | Usual causes in order | Look at |
|---|---|---|
| Idle | idle VE (`useSeparateVeForIdle` uses `idleVeTable`), dead time, exhaust leak before the sensor, injector min pulse | "Fuel: Last inj pulse width" small, error moves with "VBatt" |
| Cruise | VE cells, STFT hiding it, LTFT learned in | "STFT: Bank 1" average per cell |
| WOT | VE at high load, fuel pressure drop, injector duty, target table | "Fuel pressure (low)", "Fuel: injector duty cycle" |
| Decel | wall fuel left over (rich), DFCO entry/exit, sensor reading air | "dfcoActive", "Fuel Wall: correction" |
| Cold only | warm-up curve `cltFuelCorr`, post-crank | "Fuel: CLT correction" |
| Hot soak only | IAT/charge temperature, vapour | "Intake Air IAT", time since start |

- Act: VE changes through `ve --out` (cells with enough data, at most 10 % a pass). Global errors:
  `injector_flow`, `injector_battLagCorrTable`, `injectorCompensationMode`, `fuelReferencePressure`,
  `stoichRatioPrimary`. Never correct a global error cell by cell.
- Next log: steady holds of 3 to 5 s per cell area, warm, closed loop on or off consistently.

### 3.6 Tip-in stumble or bog

- Look: `tipin LOG`: lambda min and max after each throttle step, "Fuel: TPS AE (ms or fraction)",
  "Fuel Wall: correction", MAP rise.
- Tell apart: lean spike then recovery = not enough transient fuel; rich dip = too much; no AE at
  all = threshold too high (`tpsAccelEnrichmentThreshold`) or wrong `accelEnrichmentMode`; MAP slow
  to rise = MAP filtering (`map_samplingAngle`, `map_samplingWindow`); a cut code = not fuel.
- Act: AE table `tpsTpsAccelTable` or wall wetting `wwaeTau` / `wwaeBeta` (CLT and MAP curves
  `wwTauCltValues`, `wwBetaCltValues`), one at a time. Ignition retard at tip-in can also bog.
- Next log: repeated tip-ins from the same RPM, warm, 3 to 5 each.

### 3.7 Idle: hanging, hunting, dip on load

- Look: `track idle`, "Idle: Position", "Idle: Closed loop active", "Idle: Timing adjustment",
  "Idle: idleState", "dfcoActive", lambda.
- Hanging (stays high after a blip): DFCO keeps cutting or idle return too slow
  (`idleReturnTargetRamp`); air leak if position is at its minimum and RPM still high; PID only
  engages within `idlePidRpmUpperLimit` of target.
- Hunting: error flips sign at a steady rate. Lower `idleRpmPid_pFactor` / `idleRpmPid_iFactor`, add
  dead band `idlePidRpmDeadZone`; let timing do the fast part (`useIdleTimingPidControl`,
  `idleTimingPid_pFactor`). Lambda swinging with RPM points to fuel instead.
- Dip on load (A/C, fan, steering): the feed-forward bumps (`acIdleExtraOffset`, `fan1ExtraIdle`)
  are missing; target bump `acIdleRpmTarget`.
- Next log: 60 s warm idle with A/C and fan cycling, no blips, then blips.

### 3.8 WOT lean and injector static

- Look: "Fuel: injector duty cycle", "Fuel pressure (low)", lambda vs target, cut code 10.
- Tell apart: duty above about 85 % = injectors too small or pulse limited [assumed: duty limit
  depends on injector]; pressure falls with RPM = pump or regulator; lean with duty fine and
  pressure fine = VE or target.
- Act: injector size or pressure (human); limits `maxInjectorDutyInstant`, `maxInjectorDutySustained`
  to protect the engine; VE high-load cells.
- Next log: one gear pull, ideally 3rd or 4th, full RPM range.

### 3.9 Misfire or breakup under load

- Look: "sync: instant RPM" ripple, "Ignition: coil charge time", "VBatt", cut codes, lambda
  spikes, warnings 9351-9362 (coil overcharge), 9009, 300.
- Tell apart: cut code 3 or 9 = limiter or launch; breakup above a boost level with lean spikes =
  spark blown out (gap, dwell) or fuel; dwell too short at high RPM (`sparkDwellValues`,
  `sparkDwellRpmBins`, `dwellVoltageCorrValues`); rich lambda with breakup = too much fuel.
- Act: dwell, then plugs and gap (human). Do not raise dwell beyond the coil data.
- Next log: PC log at full rate during the event.

### 3.10 Knock

- Look: `events` kinds `knock`, `knock-retard`; "Knock: Cyl 1".. vs "Knock: Threshold"; RPM, load,
  IAT, CLT, lambda.
- Tell apart: count rising at idle or low load without retard = noise floor not set
  (`knockBaseNoise`, `knockNoiseRpmBins`) or wrong `knockFrequency` (from `cylinderBore`); one
  cylinder only = that cylinder lean or hot, or sensor placement; follows IAT = charge temperature.
- Act: calibrate the noise floor before trusting any retard. Then pull timing in the cells where
  retard happens (`ignitionTable`), and check fuel. Limits: `knockRetardAggression`,
  `knockRetardReapplyRate`, `maxKnockRetardTable`.
- Next log: same pull, with the human listening (det cans) if possible.

### 3.11 Boost: creep, spike, oscillation

- Look: `track boost`, "Boost: Output", "Boost: Open loop", "Boost: Closed loop", events
  `boost-overshoot`, cut code 5.
- Tell apart: MAP above target with duty at 0 = creep, wastegate too small or stuck (human);
  overshoot then settles = open-loop too high or I term windup; steady oscillation = P/I too high;
  never reaches target with large closed-loop part = open-loop table too low or a leak.
- Act: open loop first (`boostTableOpenLoop`), then `boostPid_pFactor` / `boostPid_iFactor`; set
  `boostCutPressure` as protection.
- Next log: pulls in two gears, plus a slow roll-on.

### 3.12 Electronic throttle faults

- Look: "ETB1: etbErrorCode", "ETB1: final target" vs "TPS", "ETB: Duty", warnings 2135-2137, 638,
  cut code 4.
- Tell apart: code 2/4 or redundancy 9 = TPS sensor or calibration (`tpsMin`, `tpsMax`);
  3/10 = pedal (`throttlePedalUpVoltage`, `throttlePedalWOTVoltage`); jam 11 = duty high but position
  not following (`etbJamDetectThreshold`, `etbJamTimeout`), mechanical or motor; slow tracking with
  low duty = PID or bias (`etb_pFactor`, `etbBiasValues`).
- Act: recalibrate TPS and pedal, then autotune; human checks connector and motor.
- Next log: key-on pedal sweeps, then idle and blips.

### 3.13 Unexplained cut or stumble

Read the cut code at the event (`events --kind fuel-cut,spark-cut`). Then "dfcoActive",
"Lambda Monitor: lambdaMonitorCut", Lua flags, launch. If all are 0, look for a sync error, a
voltage dip or a reboot at the same time. A soft limiter shows only as pulled timing and an RPM
plateau.

### 3.14 Resets and brownouts

- Look: `info` resets, "Uptime" drop, "VBatt" just before, warning 606 after.
- Tell apart: VBatt dip first = supply or ground (human); no dip = firmware fault or watchdog
  (save the `*_fail_*` report from the SD card if present); only during cranking = weak battery.
- Next log: SD log. It survives the reboot better than a PC log over USB.

### 3.15 Sensor noise or dropouts

- Look: `channels` flags, `events` kinds `sensor-dropout` and `sensor-error`, warnings 105-123 and
  641-643 (5 V reference).
- Tell apart: several sensors at once = shared 5 V or ground; one sensor = its connector or
  calibration; MAP ripple at idle = sampling setup (`map_samplingAngle`, `map_samplingWindow`).
- Act: wiring (human) before filters. Filters add lag.

### 3.16 VVT hunting or not tracking

- Look: `track vvt1` (B1 intake; `vvt2` B1 exhaust...), "VVT: bank 1 intake" vs "vvtTargets 1".
- Tell apart: oscillation = PID too hot (`auxPid1_pFactor`, `auxPid1_iFactor`); offset that does
  not close = oil pressure low or wrong `vvtOffsets1`; no control at all = below `vvtControlMinRpm`
  or `vvtControlMinClt`.
- Next log: warm, steady 2000 and 3500 rpm, then tip-ins.

### 3.17 Warm restart problems

- Look: start after 5 to 30 minutes off: lambda at start, CLT, IAT, cranking pulse.
- Tell apart: very rich and slow to fire = hot cranking fuel too high (`crankingCycleBaseFuel` at
  high CLT) or leaking injector (human); lean stumble = vapour, more hot-start fuel or the prime.
- Next log: warm restart after a 10-minute soak.

### 3.18 MAP sensor saturated (boost above the sensor range)

- Signature: "MAP" and "Fuel: Load" flat at one value while RPM keeps rising at full throttle, and
  lambda drifts lean. `events --tune` reports `map-saturated` with the sensor's rated top
  (`map_sensor_type` preset, or `map_sensor_highValue` for a custom sensor)
  [fw: init/sensor/init_map.cpp:44]. An MPX4250 tops out at 250 kPa. Without a tune the plateau
  itself is used as the ceiling [assumed].
- Why it matters: speed density computes air mass from the clipped MAP, so fuel stops rising while
  real boost keeps climbing: the engine goes lean. A `boostCutPressure` at or above the ceiling can
  never trigger, and closed-loop boost control sees a false "at target".
- Tell apart: boost control holding its target ("Boost: Target" flat, MAP equals it, lambda steady)
  is not saturation. Lambda leaning on the plateau with no target to hold is.
- Act: stop pulls now. Reduce boost to wastegate spring pressure (human). Fit a sensor with a
  higher range and set `map_sensor_type` (or `map_sensor_lowValue`, `map_sensor_highValue`,
  `mapLowValueVoltage`, `mapHighValueVoltage`). Then recheck that `veLoadBins` reach the new boost,
  and set `boostCutPressure` below the sensor's top.
- Lambda pinned at a sensor limit (`lambda-pinned`): the wideband is at the end of its range or not
  reporting, so the real mixture is unknown. Treat it like a failed sensor.
- Next log: the same pull at spring pressure, with the new sensor.

## 4. Common mistakes

- Tuning VE while STFT and LTFT are on without backing them out. `rusefi_log.py ve` multiplies the
  error by STFT x LTFT x (1 + knock fuel trim), the same chain the firmware uses [fw: controllers/algo/engine2.cpp:141].
- Tuning VE through a transient or a cut. Use steady data only.
- Reading the VE axis as MAP when `veOverrideMode` is TPS, or when `useCompensatedMap` divides MAP
  by baro [fw: controllers/algo/airmass/airmass.cpp:17]. The `ve` command uses the same axis rule.
- Fixing a dead-time error in the VE table: it comes back with every voltage change.
- Changing several things between two logs. Change one group, then log again.
