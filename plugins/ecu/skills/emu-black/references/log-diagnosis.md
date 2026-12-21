# EMU Black: log diagnosis, running engine

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Order of work for any log
- 2. Reading why power or timing changed
- 3. Symptoms
  (3.1 power cut, 3.2 lean or rich, 3.3 knock, 3.4 boost, 3.5 throttle, 3.6 idle, 3.7 to 3.9 moved: gear shift,
  launch, ALS, traction; 3.10 voltage, 3.11 sensor failsafe, 3.12 CAN, 3.13 ECU reset)
- 4. What a log cannot show
- V2 and Classic differences
- Flaws to look for

V3 (3.061) channel names are the `<symbol name>` of the Log definition; display names in brackets. No start, no sync,
stalls after start, start interlocks, password and version faults: [log-diagnosis-start.md](log-diagnosis-start.md).
Gear shift, launch, ALS, rolling start, traction: [log-diagnosis-drivetrain.md](log-diagnosis-drivetrain.md).
All channels and state lists: [log-channels.md](log-channels.md), [log-channels-2.md](log-channels-2.md); recording
and file formats: [logging.md](logging.md). Mechanisms are in the subject file linked in each block; it wins where
it disagrees with this file. Each block: look at, states, tell apart, next test.

## 1. Order of work for any log

**V2 log (`.emublog`).** First channels, V2 then V3: `fuelCut` and `fcr*` flags (`fcrRevLimiter`, `fcrOverrun`
"Overrun fuel cut") / `fuelCut`, `injCutSrc`, `injCutSrc2`; `torqueCorrFlags` / no V3 channel of that name; `wasReset` ("ECU Reset") /
`ecuResetCause`; `egoCorrection` ("Short term trim corr.", %, /2) / `shorTermTrim` [logdef2: fuelCut, fcrOverrun,
torqueCorrFlags, wasReset, egoCorrection; logdef: injCutSrc, ecuResetCause, shorTermTrim]. More:
[log-channels-2.md](log-channels-2.md) section 3. A V2 log has no firmware version channel and nothing that records
why the ECU restarted. A channel flat while RPM and load vary is a sensor or wiring question the log cannot settle:
Dyno oil pressure reads 6.0 bar from p5 to max over 989 to 6531 rpm (fitted decode) [sample: Dyno.emublog].

**Tested formats.** `emublack_log.py` is tested only on `.emublog` (V2, two samples, layout fitted, decode partial);
`.emublog3`, `.emulog` and CSV are untested, EDL-1 files are refused ([logging.md](logging.md) sections 11, 12). Run
`info` first, then `match` with the project. Check one known value (`Batt` against a voltmeter, `CLT` against the
dash) before trusting the rest.

1. **Which line and firmware.** Extension: `.emublog3` V3, `.emublog` V2 [pdf: guide3 p73], `.emulog` Classic. V3 logs
   carry `fwVersion` (Firmware version), firmware "3.xx" with xx the channel value [logdef: fwVersion; help:
   MiscElements#log_Other]; V2 and Classic files name no version, so give the project. The frame layout belongs to
   that firmware ([logging.md](logging.md) section 9).
2. **Did the ECU restart?** `wasReset` (ECU Reset) jumps to 20 at every power-on or reset and counts down to 0 (10 in
   the V2 samples); `ecuResetCause` names the cause [help: MiscElements#log_Enginebasic; logdef: wasReset,
   ecuResetCause]. `events` lists resets and `frameStamp` jumps. Section 3.13.
3. **Was it synchronised?** `ignSyncStatus` 2 "SYNCHRONISED" throughout, `ignError` 0 "NO ERROR", `triggerErrorCnt`
   flat [enum: emuIgnStatus, ignError; help: MiscElements#log_Ignition]. If not:
   [log-diagnosis-start.md](log-diagnosis-start.md) section 3, before any fuel or timing work.
4. **Are the sensors real?** Every `...SensorStatus`, `tpsStatusMain`, `ppsStatusMain` at 1 "OK", `cel` 0 "NONE",
   `lambdaIsValid` YES [enum: sensorStatus, tpsStatus, checkEngine; logdef: lambdaIsValid]. A status other than OK means
   the paired value is a failsafe constant (3.11). `clipped` finds channels flat at a storage end or sensor rail.
5. **Was anything cut?** `fuelCut`, `injCutSrc`, `injCutSrc2`, `sparkCutSrc`, `fcProbability`, `sparkCutPercent`,
   `activeRevLimiter`, `engineProtection` (section 2). A cut row is not a steady row. `events` lists cut episodes.
6. **Then the symptom** in section 3.

Rates: `logFreqMult` is 2 for `RPM`, `MAP`, `TPS`, `PPS`, `IgnAngle`, `camSyncPrimTooth`, DBW target and TPS/PPS
voltages, 4 for analog inputs 1-3, 5, 6 and the gear shift channels, 10 for `analogIn4` [logdef: RPM, analogIn1,
analogIn4, gearShiftState]; no multiplier reads as 25 Hz [assumed]: a 10 ms event can fall between rows.
The top rate is contradicted: guide3 p47 and help `MiscElements#log_Graph_1` give 25, 50, 100 or 200 Hz; the
migration guide, help `Sensorsandinputs#Analoginputs` and `Sensorsandinputs#VSSandGearbox/Gearpositionsensor` give
250 Hz for Analog 4 [pdf: guide3 p47, migration p5; help: MiscElements#log_Graph_1, Sensorsandinputs#Analoginputs,
Sensorsandinputs#VSSandGearbox/Gearpositionsensor].

## 2. Reading why power or timing changed

Read these together at the event row; several can be set at once.

- **Fuel cut source 1** `injCutSrc`: 0 None, 1 TC, 2 Idle, 3 LC, 4 Rev limiter, 5 Flat shift, 6 Pit limiter, 7 ALS,
  8 Rolling start, 9 Gear shift, 10 Overboost, 11 Oil press. cut, 12 Stuck throttle, 13 Start / stop, 14 Overrun,
  15 Overpressure. **Fuel cut source 2** `injCutSrc2`: 0 None, 1 Per inj. cut, 2 Cycling idle, 4 Cut over RPM.
- **Spark cut source** `sparkCutSrc`: 0 None, 1 TC, 2 Idle, 3 LC, 4 Rev limiter, 5 Flat shift, 6 Pit limiter, 7 ALS,
  8 Rolling start, 9 Gear shift, 10 Overrun, 11 Cycling idle, 12 DSG.
- **Amount**: `fuelCut` YES/NO, `fcProbability` (Fuel cut percent), `sparkCutPercent`, all strategies together.
- **Limiter**: `activeRevLimiter` 0 None, 1 Limiter 1, 2 Limiter 2, 3 RPM fuel cut, 4 Launch control, 5 Rolling
  start; `revLimiterTargetSource` 0 None, 1 CLT, 2 IAT, 3 Oil temp, 4 Custom, 5 Ethanol content, 6 User function,
  7 CAN BUS, 8 Fuel pressure prot., 9 Launch control, 10 Rolling start; `revLimiterTarget`, `canBusRevLimiterTarget`.
- **Protection**: `engineProtection` 0 NONE, 1 CLT, 2 EGT, 3 FPRD, 4 OILTL, 5 OILTH, 6 OVEB, 7 STT, 8 OILP.
- **Ignition and fuel flags**: groups "Ignition active corr." (`ign...Corr`) and "Fuel active corr." (`fuelCorr...`,
  `lgFuelCorrection`): YES = that correction is acting [logdef: ignSRLCorr, fuelCorrEGO]. Throttle: `dbwTargetSource`
  (3.5).

[enum: injCutSrc, injCutSrc2, sparkCutSrc, activeRevLimiter, revLimiterSource, engineProtection; logdef: fuelCut,
fcProbability, sparkCutPercent, revLimiterTarget, canBusRevLimiterTarget]

- Overpressure = Fuel cut above pressure, Per inj. cut = per cylinder fuel cut, Cut over RPM = RPM Limit
  [help: MiscElements#log_Fuelcutsource]. FPRD = fuel pressure protection, OVEB =
  overboost, STT = stuck throttle, OILP = oil pressure, OILTL/OILTH = oil temperature low/high [pdf: guide3 p18].
- **Bit masks**: `injCutSrc`, `injCutSrc2`, `sparkCutSrc`, `engineProtection`, `cel`, `ignError`, `knockCylinders` and
  `dbwOverride` use lists marked bitfield [enum: injCutSrc, engineProtection, checkEngine, dbwOverride]: the logged
  number is a sum of flags, list value N is bit 2^(N-1). The help prints the masks, for example `injCutSrc` Rev limiter 8,
  Overrun 8192, Overpressure 16384, `injCutSrc2` Cut over RPM 8, `sparkCutSrc` DSG 2048, `engineProtection` OILP 128
  [help: Functions#Fn1]. So 8200 = Rev limiter + Overrun: a raw value need not be in the list; split the bits before
  naming a source (`decode` splits a value). The other state lists (`activeRevLimiter`, `revLimiterTargetSource`) are
  plain numbers.
- `IgnAngle` is the final angle **without** per-cylinder ignition trims and knock corrections
  [help: MiscElements#log_Ignition]. Knock retard per cylinder is in `knockIgnCorrCyl1`-`8` [logdef: knockIgnCorrCyl1;
  pdf: migration p10]; the per-cylinder trims have no channel.
- Mechanisms, defaults and which setting drives each source: [protection.md](protection.md) sections 1 to 9.

## 3. Symptoms

### 3.1 Power cut, hesitation or misfire under load

- Look at: section 2 at the event; `RPM`, `revLimiterTarget`; `MAP`; `injDC`; `lambdaGuardStatus`;
  `oilPressure`, `fuelPressure`, `effectiveFuelPressure`, `fuellPressureError`; `Boost`, `boostTarget`; `dwellTime`,
  `dwellError`, `overdwell`; `Batt`; `ignError`, `triggerErrorCnt`; `cel`.
- Tell apart:
  - `activeRevLimiter` 1 or 2 with `injCutSrc` or `sparkCutSrc` "Rev limiter": a rev limiter acted; the target came
    from `revLimiterTargetSource`. The lowest of the CLT, IAT, oil temp, ethanol, custom, function, CAN and fuel
    pressure targets wins [help: Ignition#Revlimiters]. A CLT table cell below redline cuts on a cold or hot engine
    only. Per cylinder fuel cut shows as `injCutSrc2` "Per inj. cut". `ignSRLCorr` YES = the limiter retard is on.
  - `activeRevLimiter` 3 "RPM fuel cut" and `injCutSrc2` "Cut over RPM": `rpmLimit` (RPM Limit, Fueling / Fuel cut,
    default 6000 rpm) [def: rpmLimit; enum: activeRevLimiter]. The help contradicts itself on the order: RPM Limit
    below the rev limiter [help: Fueling#Fuelcut], rev limiters below RPM Limit [help: Ignition#Revlimiters]. Read
    both values in the project: the lower one acts first.
  - `injCutSrc` "Overpressure": `MAP` above `fuelCutAbovePressure` (Fuel cut above pressure, kPa absolute, default
    400) for its delay [def: fuelCutAbovePressure; help: Fueling#Fuelcut].
  - "Overboost" with `engineProtection` OVEB: boost over the boost target by Overboost limit (`boostCutOverboostLimit`,
    default 20 kPa) for Overboost duration (default 200 ms); fuel stays cut at least Fuel cut duration
    [def: boostCutOverboostLimit, boostCutOverboostDuration; help: Boost#Overboostprotection]. Compare `Boost` with
    `boostTarget` (both kPa g), not `MAP`.
  - "Oil press. cut" with OILP: pressure under the cut table for the cut delay (default 300 ms) once the start delay
    (default 5 s) has passed; the engine shuts off [def: oilPressureCutDelay, oilPressureStartDelay; help:
    Engineprotection#Oilpress_cut/Parameters]. Check `oilPressureSensorStatus` first.
  - "Stuck throttle" with STT: brake pressed above the TPS level and Minimum RPM [help: Engineprotection#Stuckthrottle];
    a brake input reading active by mistake shows `brakeSwitch` YES. `revLimiterTargetSource` 8 with FPRD: fuel
    pressure protection ([protection.md](protection.md) sections 7 to 9).
  - `lambdaGuardStatus` 1 "Active" with `lgFuelCorrection`, `lgIgnCorrection` or `lgBoostCorrection` YES: lean
    beyond Lean limit (`lgMaxLambdaLean`, default 0.06 λ) for Max lean time (default 1000 ms) [def: lgMaxLambdaLean,
    lgLeantime; enum: lambdaGuardStatus]. Lambda guard has no cut source [enum: injCutSrc]; it adds fuel (positive
    values only), retards, and lowers the boost target (negative % only), and it is off while spark or fuel is cut
    [help: Fueling#Lambdaguard].
  - `sparkCutSrc` "DSG", `injCutSrc` "Gear shift" or "Flat shift" during a pull: shift strategies
    ([log-diagnosis-drivetrain.md](log-diagnosis-drivetrain.md) section 1).
  - No source anywhere, power still drops: misfire or sync. `ignError` not 0 or `triggerErrorCnt` rising; `overdwell`
    YES (requested dwell did not fit between sparks); `dwellError` jumping [help: MiscElements#log_Ignition]. Coil dwell
    time has battery voltage on its axis, so a voltage sag lengthens dwell ([ignition.md](ignition.md) section 4).
  - `injDC` at 90 % or more: above the vendor's limit [help: MiscElements#log_Fuel]; lean (3.2).
- Next test: move the named limit one step; the cut moves with it, or that source is not the cause.

### 3.2 Lean or rich under load

- Look at: `wboLambda` (Lambda 1), `wboLambda2`, `lambdaIsValid`, `lambdaTarget`, `lambdaTargetFromTable`,
  `shorTermTrim`, `fuelCorrEGO`, `lambdaErrorMult`, `VE`, `pulseWidth`, `InjOpeningTime`,
  `injDC`, `fuelPressure`, `effectiveFuelPressure`, `fuellPressureError`, `fprCorrection`, `MAP`,
  `mapPressureSensorStatus`, `IAT`, `chargeTemp`, `Batt`, `ethanolCorrection`, `flexFuelEthanolContent`,
  `accEnrich`, `fuelCorrAcc`, `lambdaGuardStatus` [logdef: wboLambda, shorTermTrim, effectiveFuelPressure].
- States: `lambdaGuardStatus` 0 Disabled, 1 Active, 2 Lean cond. waiting, 3 Not active, 4 RPM not in range, 5 MAP
  not in range, 6 TPS not in range, 7 WBO sensor not valid, 8 CLT too low, 9 Transient fuel [enum: lambdaGuardStatus].
- Tell apart (use steady rows: no cut, `fuelCorrAcc` NO, `lambdaIsValid` YES):
  - `lambdaIsValid` NO: the lambda reading is not a measurement (sensor heating or failed) [help: MiscElements#log_WBO].
    `wboTemperature` 0 °C = not heated or faulty [help: MiscElements#log_WBO].
  - **Target versus table**: `lambdaTarget` is the target with all corrections, `lambdaTargetFromTable` the table
    value [help: MiscElements#log_Fuel]. A difference comes from warm-up lambda correction, flex blend
    (`ffBlendAFR`), cranking target or other corrections ([lambda.md](lambda.md)).
  - **Trim at its limit**: `shorTermTrim` (%, above 0 = enrichment) flat at the Rich limit or Lean limit table
    value for the logged `airFlow` (default 5 %) [def: shortTermRichLimit, shortTermLeanLimit; help:
    Fueling#Shorttermtrim/Richlimit]. The trim then cannot close the error; the error is larger than the limit. The
    channel's scaling (word, divider 16, offset -1600) is unsettled without a V3 log [logdef: shorTermTrim]: check that
    0 reads 0 % in a row with `fuelCorrEGO` NO before comparing with the limit.
    `fuelCorrEGO` NO: trim not acting, for example above Max MAP (default 70 kPa) [def: shortTermMaxMAP].
  - **Duty**: `injDC` (ubyte /2, so it cannot show above 127.5 %) at 90 % or more: injector capacity [logdef: injDC].
    `pulseWidth` is the opening time; `InjOpeningTime` the dead time added to it [help: MiscElements#log_Fuel].
  - **Fuel pressure and DFPR**: with Fuel pressure regualtor (sic) 1 "MAP referenced + fuel pressure sensor" or 3
    "Baro referenced + fuel pressure sensor", the dose follows measured pressure; `fuellPressureError` is actual minus
    calculated pressure, negative = lower than expected; `fprCorrection` is the resulting fuel correction
    [enum: fuelRailType; help: Fueling#General, MiscElements#log_Fuelcorrections]. Error going negative through a
    pull with `fprCorrection` rising: pump or supply. Options 0 and 2, or a sensor status not OK, give no correction:
    effective pressure is then computed from base pressure and MAP, so a falling rail is invisible to the dose
    [help: Fueling#General]. DFPR corr. is read-only, built from rail type and base pressure
    [help: Fueling#Corrections/DFPRcorr_].
  - **Clipped MAP**: built-in MAP sensor range 400 kPa [help: Sensorsandinputs#MAPBARO]; default MAP calibration 416 kPa
    at 5 V, Valid voltage max 4.94 V [def: mapSensorCal, mapValidVoltageMax]. `MAP` flat at the top with
    `mapPressureSensorStatus` 3 "Short to 5V": clipped or failed, the dose runs on MAP failsafe value (default
    100 kPa) [def: failSafeMAPValue]. VE table X axis `mapBins` defaults to 20 to 290 kPa [def: mapBins, veTable]; what
    the ECU does above the last bin is not documented.
  - **Fuel temperature and ethanol**: `ethanolCorrection` and `fuelTempCorr` change the dose; `flexFuelStatus` 2
    "Sensor error" or 3 "Connection error" means the ethanol value is not measured [enum: FFStatus].
  - `chargeTemp` comes from IAT and CLT through the Charge temp table [help: MiscElements#log_Fuel]: an error that
    appears only after heat soak points there. Lambda 1 and 2 differing: bank or sensor ([lambda.md](lambda.md)).
  - Same percent error everywhere: injector data, base pressure or fuel type, not VE [assumed]
    ([fuel.md](fuel.md) section 3).
  - Error only in some cells, trim able to follow: VE. `lambdaErrorMult` is the theoretical VE multiplier, valid in
    steady state only [help: MiscElements#log_Fuel]; scaling is [assumed]: V2 (/200, offset 1) is supported by the samples, V3 (sbyte, /2, offset 1) has two readings, unsettled
    ([fuel-log-channels.md](fuel-log-channels.md)) [logdef: lambdaErrorMult]. `ve` proposes cell changes (method [assumed]). Cell work: [lambda.md](lambda.md).
- Next test: set one cell's lambda target 5 % richer, trims off. Lambda moves 5 %: supply had margin, VE was wrong.
  It moves less: injector or pump at its limit [assumed].

### 3.3 Knock retard

- Look at: `knockLevel` (Knock Level Peak), `engineNoise`, `knockVoltagePeakCyl1`-`8`, `knockCylinders`,
  `knockActionsStatus`, `knockCount`, `knockIgnCorrCyl1`-`8`, `ignKSCorr`, `IgnAngle`, `RPM`, `MAP`, `IAT`, `CLT`.
- States: `knockActionsStatus` 0 Disabled, 1 Inactive - conditions not met, 2 Inactive - no knock, 3 Active
  [enum: knockActionStauts].
- Tell apart:
  - `knockLevel` is the peak since the previous log sample, 0 = no knock; knock is detected when a cylinder's
    `knockVoltagePeakCyl` exceeds `engineNoise` [help: MiscElements#log_KnockSensing].
  - Retard in one cylinder only (`knockCylinders`, one `knockIgnCorrCyl`): that cylinder, or a sensor-to-cylinder
    assignment error. All cylinders together at one RPM: noise table too low there, or a mechanical noise source
    ([knock.md](knock.md)).
  - `knockActionsStatus` 0 or 1: the action strategy is off or its conditions are not met, so no retard is applied
    whatever the level shows [help: MiscElements#log_KnockSensing]. Whether `knockLevel` is computed while the status is
    0 is not documented: a flat 0 then proves nothing.
  - `knockCount` counts engine cycles with knock, stops at 65535 [help: MiscElements#log_KnockSensing].
- Next test: same load with 2° less advance in the table; real knock falls, mechanical noise does not [assumed].

### 3.4 Boost under or over target

- Look at: `Boost`, `boostTarget`, `boostTargetFromTable`, `boostTargetLimit`, `boostTargetCorr`, `lcBoostTarget`,
  `boostDC`, `boostDCFromTable`, `boostPIDCorrection`, `boostOutOfMargins`, `boostOutputDisabled`, `boostSource`,
  `lgBoostCorrection`, `boostTablesBlend`, `timerBoostCorr`; EWG: `ewgTarget`, `ewgPosition`, `ewgDC`,
  `ewgPosSensorStatus`, `hbridge2Mode`; `preThrottleBoostPressure`, `MAP`, `Baro`.
- There is no boost state list in V3; the flags carry the state [logdef: boostOutOfMargins, boostOutputDisabled].
- Tell apart:
  - `boostOutputDisabled` YES: MAP below Disable output under MAP (`boostDisableSolenoidUnderMap`, default 100 kPa)
    or Disable solenoid func. true [help: MiscElements#log_Boost; def: boostDisableSolenoidUnderMap].
  - `boostOutOfMargins` YES: boost outside target + Margin below target (default -30 kPa g) to target + Margin above
    target (default 30 kPa g); the PID is reset there. Below the window the DC is Max duty cycle or the DC feedback
    table (DC below margin), above it Min duty cycle [help: Boost#Margins; def: boostMarginBelowTarget,
    boostMarginAboveTarget, boostDCBelowMargin]. Under `boostMinRPM` (default 500) the same low-side DC applies.
  - Under target with `boostDC` at Max duty cycle (`boostValveMaxDC`, default raw 180 = 90 %) [def: boostValveMaxDC]:
    the actuator cannot hold the wastegate shut (plumbing, spring, turbo size). Under target with DC well below the
    maximum and in margin: PID gains or a low DC feedback table.
  - Target lower than expected: `boostTargetLimit` is the lowest limit from the limit tables, `boostTargetCorr` the
    target correction, `lgBoostCorrection` YES = lambda guard cut the target [help: MiscElements#log_Boost].
  - Over target with DC at Min duty cycle (default raw 20 = 10 %) [def: boostValveMinDC]: the wastegate cannot open
    enough or the dome or reference line is wrong. Over target by the overboost limit for its duration cuts fuel (3.1).
  - `boostSource` 1 "Pre throttle sensor": boost comes from the pre-throttle sensor, not from MAP
    [enum: boostSource; help: MiscElements#log_Boost]; a part-closed throttle then hides the manifold pressure.
  - EWG: `ewgPosition` and `ewgTarget` run 0 % = fully open to 100 % = fully closed; `ewgDC` -100 to 100, 0 = no
    current [help: MiscElements#log_EWG]. Position not following target at DC limit: mechanism or current limit (the
    help gives 8 A maximum motor current [help: Boost#Boost]). `ewgPosSensorStatus` not OK with `cel` EWG: position
    sensor fault [pdf: guide3 p18]. `hbridge2Mode` must read 1 "EWG" [enum: hbridge2Mode].
- Next test: two fixed-DC runs; boost that does not follow DC is mechanical. Settings: [boost.md](boost.md).

### 3.5 Throttle not following the pedal

- Look at: `PPS`, `TPS`, `dbwTarget`, `dbwTargetSource`, `dbwDeltaError`, `dbwOutputDC`,
  `dbwBlendPercent`, `dbwOverride`, `tpsStatusMain`, `tpsStatusCheck`, `ppsStatusMain`, `ppsStatusCheck`,
  `tpsCheckError`, `ppsCheckError`, `tpsVoltage`, `ppsVoltage`, `dbwHWState`, `hbridge1Mode`, `cel`.
- States: `dbwTargetSource` 0 Target table, 1 Override, 2 Idle, 3 Idle blend, 4 DSG blip, 5 CAN control, 6 Launch
  control, 7 Cruise control, 8 Rev limiter, 9 Overrun, 10 Flat shift, 11 Rev matching, 12 Pit limiter, 13 ALS,
  14 Rolling start, 15 Gear shift [enum: dbwTargetSource]. TPS/PPS status 0 Unassigned, 1 OK, 2 Short to ground,
  3 Short to 5V, 4 Check error [enum: tpsStatus].
- Tell apart:
  - Any TPS or PPS status not OK: the DBW strategy cuts motor power and the plate returns to the limp position
    [help: DBW#DBW]. Status 4 "Check error": main and check tracks disagree by more than the Error tolerance; read
    `tpsCheckError` / `ppsCheckError` (V) at that moment [help: MiscElements#log_Sensorsstatus]. `cel` DBW is the
    matching check-engine code [pdf: guide3 p18].
  - `dbwTargetSource` not 0 while the driver presses: another strategy owns the throttle (rev limiter override, launch,
    pit limiter, gear shift, overrun, CAN control). `dbwOverride` 1 DC or 2 TARGET: an override is on
    [enum: dbwOverride; help: MiscElements#log_DBW]. Priorities: [dbw.md](dbw.md).
  - `dbwTarget` follows the pedal but `TPS` lags with `dbwDeltaError` large and `dbwOutputDC` at its limit: motor,
    gearbox or PID ([dbw.md](dbw.md) PID section). `hbridge1Mode` must read 1 "DBW" [enum: hbridge1Mode].
  - `dbwBlendPercent` 0 % = characteristic table 1, 100 % = table 2 [help: MiscElements#log_DBW].
- Next test: key on, engine off, slow pedal sweep; plot `tpsCheckError` against `TPS`. A step at one position is a
  worn track [assumed].

### 3.6 Idle hunting, stall on return to idle

- Look at: `idleState`, `idleTarget`, `RPM`, `idleRampDownOffset`, `idleAirflow`, `curentPIDCorrection`,
  `idlePIDIgnCorr`, `idleIgnTarget`, `IgnAngle`, `idleEffectiveDC`, `idleStep`, `idleForceOpenLoop`,
  `idleCustomAirflowCorr`, `overrunStatus`, `wboLambda`, `CLT`, `acClutch`, `cfanOutput`, `Batt`; `pidPTerm`,
  `pidITerm`, `pidDTerm` with the right PID chosen.
- States: `idleState` 0 Inactive, 1 Armed, 2 Active, 3 Cranking, 4 DBW blend, 5 Afterstart delay, 6 Cycling idle,
  7 DC overriden [enum: idleState]. `overrunStatus` 5 "Blocked by idle" [enum: overrunStatus].
- Tell apart:
  - Stuck in 1 "Armed" with RPM above `idleTarget` + `idleRampDownOffset`: Armed state air flow table too high;
    the help's tuning order says reduce it [help: Idle#Idle].
  - In 2 "Active" the airflow PID works on the ignition controller's error, not on RPM error directly
    [help: Idle#Idle]. `idlePIDIgnCorr` swinging between its limits with `curentPIDCorrection` slow: ignition gains
    high or air authority low; both swinging in phase: gains too high [assumed]. Unstable RPM at a fixed airflow is
    fueling or too low a target, which no PID corrects [help: Idle#Idle]; lambda instability causes RPM fluctuation
    [help: Idle#Airflow].
  - 7 "DC overriden": the override option is on; with DBW the idle controller then owns the throttle
    [help: Idle#Idle].
  - `idleForceOpenLoop` YES: all PIDs off and integrals reset [help: MiscElements#log_Idle].
  - `idleControlActive`: the help says it is YES when the state is Inactive, which reads inverted; trust `idleState`
    [help: MiscElements#log_Idle].
  - Dip when `cfanOutput` or `acClutch` switches: a load step without matching idle correction ([idle.md](idle.md)).
- `pidPTerm`, `pidITerm`, `pidDTerm` show the PID chosen in Other / PID monitor (`pidDebug` 3 idle ignition, 4 idle
  airflow, 5 idle cut; also boost, DBW, EWG) [enum: pidDebug; help: Other#PIDmonitor].
- Next test: step the idle target by 100 rpm; whichever of `idlePIDIgnCorr` and `curentPIDCorrection` saturates or
  lags is the weak loop [assumed]. Settings: [idle.md](idle.md).

### 3.7 to 3.9 Gear shift, launch, ALS, rolling start, traction

Moved to [log-diagnosis-drivetrain.md](log-diagnosis-drivetrain.md).

### 3.10 Charging and battery voltage effects

- Look at: `Batt` (word /37 V; client alarm below 8 V [logdef: Batt]), `batteryVoltageTarget`, `pwmOutputDC` or
  `pwm2OutputDC`, `InjOpeningTime`, `dwellTime`, `overdwell`, `fpumpOutput`, `cfanOutput`, `wasReset`.
- Injectors cal. (`injOpeningTimeTbl`, Fueling / Injectors) and Coil dwell time (`dwellTime`, Ignition / Coils) both
  have battery voltage on X (`vbattVBins`, default 6.0 to 17.0 V) [def: injOpeningTimeTbl, dwellTime, vbattVBins]. A
  lean dip that tracks a voltage dip at idle or light load is dead time data; a misfire that tracks it is dwell
  [assumed].
- Alternator control: `batteryVoltageTarget` against `Batt` [help: MiscElements#log_Alternator]. A dip to a reset:
  3.13.

### 3.11 Sensor failsafe in action

- Status lists: `sensorStatus` 0 Unassigned, 1 OK, 2 Short to ground, 3 Short to 5V, 4 CAN-BUS; TPS and PPS use
  `tpsStatus` with 4 Check error [enum: sensorStatus, tpsStatus]. Short to ground = below the valid minimum, Short to
  5V = above the maximum, CAN-BUS = value overridden by a user-defined CAN stream
  [help: MiscElements#log_Sensorsstatus].
- While not OK the ECU uses the failsafe value: CLT failsafe value (default 80 °C), IAT failsafe value (25 °C), MAP
  failsafe value (100 kPa), Fuel pressure failsafe value (raw 48 = 3 bar) [def: failSafeCLTValue, failSafeIATValue,
  failSafeMAPValue, fuelPressureFailSafe]. A `CLT` channel that sits exactly on 80 with status not OK is not a
  temperature ([sensors.md](sensors.md) section 3).
- `cel` (masks, section 2): 1 CLT, 2 IAT, 3 MAP, 4 WBO, 5 EGT1, 6 EGT2, 7 EGT ALARM, 8 KNOCK, 9 FF SENSOR, 10 DBW,
  11 FPR, 12 DIFF CTRL, 14 EWG, 15 OILP [enum: checkEngine]; OILP = below 0.25 bar [pdf: guide3 p18]. Masks: CLT 1 to
  OILP 16384; the help also lists DSG 4096 (value 13), which the V3 Log list lacks, so a decoder that uses the list
  alone shows mask 4096 as unknown [help: Functions#Fn1].

### 3.12 CAN module or bus fault

- `canBUSState` 0 BUS OK, 1 MODULE DISCONNECTED, 2 BUS ERROR [enum: canBusState]. MODULE DISCONNECTED applies only
  to EMU Classic (external CAN module); BUS ERROR causes include wrong bit rate, swapped CANH/CANL or a short
  [help: MiscElements#log_ECU].
- `canBusLoad` (%), `canBusOverload` YES = strategies tried to send more frames than the buffers hold,
  `CANRxBufferFull` YES = frames may be lost on receive [help: MiscElements#log_ECU].
- A sensor with status 4 CAN-BUS takes its value from CAN; `canBusRevLimiterTarget` goes to 20000 RPM when no frame
  arrives for 500 ms [help: Ignition#Revlimiters/General]. Setup: [can.md](can.md); EDL-1: [logging.md](logging.md).

### 3.13 ECU reset while running

- `wasReset` (ECU Reset) takes the value 20 at power-on or reset and falls to 0, so a reset is a step to 20 in the
  log [help: MiscElements#log_Enginebasic]; the V2 samples step to 10 [sample: Dyno.emublog]. `ecuResetCause` 0 Power on, 1 Watchdog, 2 Software reset, 3 JTAG,
  4 Other [enum: resetCause]. The Log definition also declares a bitfield set `flags1` with "Was reset" (1) and "Fuel
  cut" (2) [logdef: flags1]; no V3 channel uses it.
- Power on: supply interruption (ignition feed, main relay, ground). Watchdog: uncommon; the vendor asks for the
  log and project [help: MiscElements#log_ECU]. Software reset: for example a firmware upgrade [help:
  MiscElements#log_ECU].
- Look at `Batt` in the rows before the step; a reset at the same moment as a fan, pump or starter event names the
  load.
- Internal channels at the event: `m32CRCErrors` counts communication errors between the two internal
  microcontrollers, `pqueuOverflow` should never be set in normal operation [help: MiscElements#log_ECU];
  `m32Reset`, `tablesCRCError`, `variablesCRCError` (1 Data corrupted) have no help text [logdef: m32Reset; enum: crc].
  Any of them set: send log and project to the vendor [assumed] ([logging.md](logging.md) section 7).

## 4. What a log cannot show

- The prime pulse: not in `pulseWidth`; only the Scope shows it [help: Enginestart#Cranking/Primepulse].
- Per-cylinder ignition trims and knock retard in `IgnAngle` (section 2).
- PWM detail on `injOutputs`/`auxOutputs`: logged at 25 Hz [help: MiscElements#log_Outputs].
- Individual trigger edges, a single missing spark or injection: use the Scope ([trigger-tools.md](trigger-tools.md)).
- Values beyond the storage: `injDC` and `boostDC` stop at 127.5 % (ubyte /2), `oilPressure` and `fuelPressure` at
  15.9 bar (ubyte /16), `knockLevel` at 5 V, `idleStep` at 255, `knockCount` at 65535 [logdef: injDC, oilPressure,
  fuelPressure, knockLevel].
- Mixture while `lambdaIsValid` is NO, or before the sensor sees it (transport delay, [lambda.md](lambda.md)).

## V2 and Classic differences

A `.emublog` (V2) or `.emulog` (Classic) has fewer status channels; diagnosis leans on flags. Always decode with the
line's own definition: scaling and list numbers differ ([log-channels-2.md](log-channels-2.md) section 3).

- **Rate**: V2 logs every channel at 25 Hz [pdf: migration p5]. Classic rate: not documented.
- **Fuel cut reason, V2**: 17 YES/NO flags instead of `injCutSrc`: `fcrRevLimiter`, `fcrOverrun`, `fcrCLTProt`,
  `fcrOilProt`, `fcrStuckThrottleProt`, `fcrFRP`, `fcrOilTemp`, `fcrPitlitmi`, `fcrFlatShift`, `fcrGearCut`, `fcrIdle`,
  `fcrPerInj`, `fcrLC`, `fcrStartStop`, `fcrOverPressure`, `fcrOverboost`, `fcrEthanolContent` [logdef2: fcrRevLimiter,
  fcrEthanolContent]. No spark cut source: only flags `ignSparkCutActive`, `ignGearCutSparkCutActive` and the amount
  `sparkCutPercent` [logdef2: ignSparkCutActive, sparkCutPercent]. CLT and oil temperature protections exist as rev
  limits (`enableHighCLTProtection`, `enableHighOilTempProtection`) [def2: enableHighCLTProtection]
  ([protection.md](protection.md)).
- **Fuel cut reason, Classic**: only `fuelCut` and the word `fuelCorrections` with list entries 1 ASE to 16 FS
  (14 = FC), plus `ignCorrections` 1 IDLE to 15 TIMER and `miscFlags` (1 PER INJ FC) [logdef1: fuelCut; enum1:
  fuelCorrections, ignCorrections, miscFlags]. These lists are marked bitfield, so entry N reads as bit 2^(N-1) as in
  V3; not confirmed on a Classic log.
- **Strategy states**: V2 and Classic have no `lcState`, `alsStatus`, `ralState`, `idleState`, `gearShiftState`,
  `tcStatus`, `dbwTargetSource`, `lambdaGuardStatus`, `knockActionsStatus`, `overrunStatus`; they log YES/NO
  `lcActive`, `alsActive`, `ralActive`, `gcActive`, `idleControlActive`; V2 also `tcActive`, `lgActive`,
  `cruiseControlActive` [logdef2: lcActive, gcActive, tcActive, lgActive; logdef1: lcActive, gcActive]. A flag shows
  that a strategy acted, not why it did not. V2 `torqueCorrFlags` lists torque reductions (1 NITROUS, 2 TRACTION
  CONTROL, 5 SPARK CUT, 7 FUEL CUT, 11 ENGINE START BLOCKED and more) [enum2: torqueCorrectionFlags].
- **Protection and CEL**: V2 has `engineProtection`; Classic none [logdef2: engineProtection].
  `cel` in V2 adds 13 DSG; Classic stops at 11 FPR [enum2: checkEngine; enum1: checkEngine].
- **Lambda and trim**: `egoCorrection` (Short term trim corr., ubyte /2 %) instead of `shorTermTrim`; `wboLambda`
  ubyte /128; `lambdaTarget` ubyte /100 [logdef2: egoCorrection, wboLambda, lambdaTarget]. V2 has `lambdaIsValid`,
  Classic does not; Classic has `afrTarget` [logdef2: lambdaIsValid; logdef1: afrTarget]. No sensor status channels
  in either: a failed sensor shows only through `cel` and a failsafe-looking value.
- **Knock**: one `knockIgnRetard` and `knockFuelEnrich` plus `knockBits` (EVNT1-EVNT12), no per-cylinder retard
  [logdef2: knockIgnRetard, knockBits; enum2: knockEventsBits]. **DBW**: `etcTarget`, `etcPos`, `etcDeltaError`,
  `dbwPotError`, no target source or TPS/PPS status [logdef2: etcTarget, dbwPotError].
- **Boost**: `boostTarget` in kPa, not kPa g; V2 boost control works on MAP, V3 on boost [logdef2: boostTarget;
  pdf: migration p10].
- **Trigger**: `ignError` codes differ: V2 and Classic 0 NO ERROR, 1 TOOTH OUT OF RANGE, 2 UNEXPECTED MISSING TOOTH,
  4 CAM SYNC ERROR, 5 CAM SYNC ERROR, TOOTH OUT OF RANGE, 8 FALSE SEC TRIGGER, FILTERED, 16 FALSE PRIM TRIGGER,
  FILTERED [enum2: ignError; enum1: ignError]. This list is not marked bitfield: the values are the codes, and 5 has
  its own text (4 + 1). V3 masks differ: FALSE SEC 16, FALSE PRIM 32 [help: Functions#Fn1], so V2 code 16 is FALSE
  PRIM. Never use the V3 list on V2. No `triggerErrorCnt` (new in V3) [pdf: migration p8].
- **Resets**: `wasReset` exists in both [logdef2: wasReset; logdef1: wasReset] (V2 samples step to 10, V3 help says 20); `ecuResetCause` does not. V2 and
  Classic declare the same `flags1` set ("Was reset", "Fuel cut") [logdef2: flags1; logdef1: flags1].
- **CAN**: Classic `canBusState` adds 4 BOOTLOADER; MODULE DISCONNECTED means the CAN module is not on the extension
  port [enum1: canBusState; help1: statusBar.html].
- **State texts**: Classic `onOff` is 0 ON, 1 OFF, inverted against V3 [enum1: onOff].

## Flaws to look for

- Rows with `wasReset` above 0 or `ignSyncStatus` not 2 used for tuning: they show a restart or sync loss.
- `CLT`, `IAT` or `MAP` flat on 80 °C, 25 °C or 100 kPa with status not OK: failsafe values read as measurements.
- A lambda error judged with `lambdaIsValid` NO, or `lambdaTarget` taken for the table value.
- `shorTermTrim` pinned at the Rich or Lean limit read as a VE error: the limit, not the cell, sets that value.
- VE cells changed from rows with `fuelCorrAcc`, `fuelCut` or `sparkCutPercent` active.
- `injDC` above 90 % accepted as normal [help: MiscElements#log_Fuel].
- `Boost` compared with `MAP`, or a V2 `boostTarget` (kPa) with a V3 one (kPa g).
- A power cut blamed on the limiter while `injCutSrc` names Overboost, Oil press. cut or Stuck throttle.
- `knockLevel` 0 taken as proof of no knock while `knockActionsStatus` is 0 Disabled (undocumented whether it is
  computed then).
- A V2 or Classic `ignError` 5 decoded as FALSE SEC TRIGGER.
