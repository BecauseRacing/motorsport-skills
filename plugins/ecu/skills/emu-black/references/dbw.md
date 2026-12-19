# EMU Black: drive-by-wire (electronic throttle) and cruise control
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Hardware and wiring
- TPS and PPS setup, plausibility check
- DBW calibration tool (autotune)
- DBW/Parameters
- PID, friction and spring tables
- Overrides
- Target tables, limits, characteristic switching
- Who controls the throttle (target source and priority)
- Failsafe and limp behaviour
- CAN control
- Cruise control
- Stuck throttle
- Log channels
- V2 and Classic differences (incl. shipped throttle presets)
- Flaws to look for

Analog calibration of the sensors (voltages, filters) is in [sensors.md](sensors.md). Idle with DBW is in
[idle.md](idle.md), the protections in [protection.md](protection.md), launch, ALS, pit limiter, flat shift, rev
matching in [motorsport.md](motorsport.md), DSG blip in [gearbox.md](gearbox.md), overrun in [fuel.md](fuel.md),
wastegate and boost limits in [boost.md](boost.md), traction control in [traction.md](traction.md).

## Hardware and wiring

- One throttle motor on **H-Bridge 1** (`DBW Mode` = `Use H-BRIDGE 1`). Black hardware has two bridges. Grey
  connector pins: bridge 1 winding A pin 2, winding B pin 10; bridge 2 pins 3 and 11 [pdf: pinout-black p1]. The
  definition names them `HBRIDGE1 A (6A, G2)`, `HBRIDGE1 B (6A, G10)`, `HBRIDGE2 A (6A, G3)`,
  `HBRIDGE2 B (6A, G11)` [enum: auxOutputs]. Current: pinout says 6.5 A per H-bridge output [pdf: pinout-black p1],
  the spec table says full bridge up to 7 A [pdf: manual-black p4], the drop-down says 6A: three figures; 6 A is the safe design figure. Spec: DBW support 1, auto-calibration [pdf: manual-black p4].
- Bridge 2 is not free by design of the menu: the electronic wastegate offers `Use H-Bridge 2` [enum: ewgOutput],
  see [boost.md](boost.md).
- `DBW Mode` options (exact texts) [enum: dbwMode]: `Disable` 0, `Use H-BRIDGE 1` 1, `Use DUAL H-BRIDGE CAN` 2,
  `Use ITB BMW module` 3. Stored in `dbwMode` [def: dbwMode] [menu: DBW/Parameters].
  - Mode 2: motor driven by the ECUMASTER Dual H-Bridge module over CAN, ECU transmits on ID 0x774 [help: DBW].
    The help calls it the recommended way for the BMW S54 ITB because of its current draw; module needs firmware 12.1
    or later [help: DBW]. Module details: [shared-can-modules.md](shared-can-modules.md).
  - Mode 3: external MOSFET module on any AUX, injector or H-bridge half chosen in `BMW ITB output`
    (`dbwBMWITBOutput`, list `auxOutputs`: 6 Aux, 6 Injector, 4 H-bridge halves). Closing then relies only on the
    throttle return spring, so the help ranks it below mode 2 [help: DBW#Parameters; def: dbwBMWITBOutput].
- Sensor wiring (V3): throttle position sensor on the `TPS` input (Black pin 18 in the 39-pin connector) or any of
  analog inputs 1 to 6; pedal sensor on any free analog input or CAN analog input, or on the `TPS` input to keep a
  harness that was built for V2 [help: DBW; pdf: pinout-black p1; enum: tpsInputs, ppsInputs]. The TPS voltage must
  rise with opening [help: DBW#DBWautotune]. Connect both tracks of throttle and pedal [help: DBW].
- Classic hardware has no H-bridge (grey connector carries stepper outputs) [pdf: pinout-classic p1]. It needs the
  external DBW driver module: input from an AUX, injector or stepper output, +12 V ignition via a 7.5 A fuse, motor
  M+/M- [pdf: dbw-en p1-2; manual-classic p112].
- The vendor restricts throttle use to stationary engines in dbw-en and the Classic manual; V3 help repeats it
  [pdf: dbw-en p1; manual-classic p112; help: DBW].

## TPS and PPS setup, plausibility check

Menu [menu: Sensors and inputs/TPS, PPS] (path `Sensors and inputs/TPS, PPS/TPS` and `/PPS`).

| Display name | Variable | Scale / range / default (raw -> displayed) |
| --- | --- | --- |
| TPS `Main signal input` | `tpsInputMain` | list `tpsInputs`: `TPS` 0, `Analog input 1 (B31)` 7, `2 (B4)` 6, `3 (B17)` 5, `4 (B30)` 4, `5 (B35)` 11, `6 (B37)` 13 |
| PPS `PPS function` | `ppsFunction` | `TPS   (mechanical throttle)` 0, `Pedal (electronic throttle)` 1; 0 disables the other PPS fields |
| PPS `Main signal input` | `ppsInputMain` | list `ppsInputs`: `Disable` 0, `TPS` 1, analog 1 to 6 (same values), `Analog input CAN 1` 200 up to CAN 9 208 |
| `Voltage for 0%`, `Voltage for 100%` | `tpsMin`, `tpsMax`, `ppsMin`, `ppsMax` | /51 V; defaults 5 (0.10 V) and 250 (4.90 V) |
| `Main valid voltage min/max` | `tpsMainFailSafeMin/Max`, `ppsMainFailSafeMin/Max` | /51 V; TPS 6 (0.12 V) / 248 (4.86 V); PPS 5 (0.10 V) / 248 |
| `Check signal input` | `tpsInputCheck` (list `analogInputs`), `ppsInputCheck` (`analogInputsCAN`) | `None` 0 by default |
| `Check valid voltage min/max` | `tpsCheckFailSafeMin/Max`, `ppsCheckFailSafeMin/Max` | /51 V; TPS 10 (0.20 V) / 245 (4.80 V); PPS 5 / 248 |
| `Error tolerance` | `tpsCheckMaxError`, `ppsCheckMaxError` | /51 V, 1..255, default 25 (0.49 V) |
| `PPS check voltage vs pedal pos.` | `ppsPlausibilityTable` | X `ppPlausibilityBins` 8 points, 0..100 % (default 0, 14.3, 28.6 ... 100); values /51 V, default 0.20 0.86 1.51 2.18 2.82 3.49 4.14 4.80 V |
| `TPS check voltage vs throtlte pos.` | `tpsPlausibilityTable` | same layout, X `tpsPlausibilityBins` |
[def: tpsInputMain, ppsInputMain, ppsFunction, tpsMin, tpsMax, ppsMin, ppsMax, tpsMainFailSafeMin, tpsMainFailSafeMax,
ppsMainFailSafeMin, tpsCheckFailSafeMin, ppsCheckFailSafeMin, tpsInputCheck, ppsInputCheck, tpsCheckMaxError,
ppsPlausibilityTable, tpsPlausibilityTable, tpsPlausibilityBins, ppPlausibilityBins; menu: Sensors and inputs/TPS, PPS;
enum: tpsInputs, ppsInputs, ppsFunction]

- Check logic: for the main sensor position (%), the table gives the expected check-sensor voltage; if the actual
  voltage differs by more than `Error tolerance` the ECU flags `Check error` and cuts the throttle motor [help:
  Sensorsandinputs#TPSPPS]. Any table shape (rising, falling, sum-5V, half) can be entered; V3 replaced the V2
  fixed check types with this table [pdf: migration p7].
- Procedure from the help: calibrate TPS by the tool, set `Voltage for 0%`/`100%` of the pedal by reading the
  channel at rest and at full press, set `Main valid voltage min` about half of the 0 % voltage and `max` about
  half of (100 % voltage + 5 V). For the check track: read the check voltage at 0 % and 100 % of main, type both into the table,
  interpolate; start with `Error tolerance` 5 V, read `TPS check error` in the log and tighten to a few tenths
  of a volt [help: DBW].
- Do not enable an input digital filter on TPS or PPS inputs [help: Sensorsandinputs].
- Statuses (`TPS main status` etc.) [enum: tpsStatus]: `Unassigned` 0, `OK` 1, `Short to ground` 2,
  `Short to 5V` 3, `Check error` 4. Short to ground means below `valid voltage min` or missing +5 V; short to 5V
  means above `max` or missing sensor ground [help: Sensorsandinputs#TPSPPS/TPS; logdef: tpsStatusMain].
- With a mechanical throttle PPS equals TPS, only TPS is configured, `PPS function` stays `TPS (mechanical throttle)`
  [help: Sensorsandinputs#TPSPPS/PPS].
- `Use DBW target for tps rate calc.` (`dtpsUseDBWTarget`) computes `TPS Rate` from the target rather than the
  measured position: faster response, wrong if the plate does not reach the target [def: dtpsUseDBWTarget;
  help: Sensorsandinputs#TPSPPS/TPS]. Details in [sensors.md](sensors.md).
- Nomenclature changed from V2: TPS is always the plate, PPS the pedal; in V2 the pedal was on the TPS input
  [help: DBW; pdf: migration p7].

## DBW calibration tool (autotune)

Opens from `Tools` and the tree [menu: DBW/DBW autotune; pdf: guide3 p43]. Redesigned in V3, under 40 s [pdf: migration p7].

Before: engine off; set `Check signal input` of TPS and PPS to `None` (a check error aborts the tool); set `DBW Mode`;
leave frequency 4000 Hz if unknown; test the motor with `DBW/Overrides` `Override DC` and watch `TPS` [pdf: guide3 p43;
help: DBW#DBWautotune]. Throttle type drop-down: `Standard throttle` (H-bridge) or `BMW S54 ITB` [pdf: guide3 p44].

Tool states (log channel `DBW cal. tool state`, list `calibrationToolState`): `Disable` 0, `TPS sensor dir` 1,
`TPS return to limp` 2, `Find 10%` 3, `Pre find 90%` 4, `Find 90%` 5, `Find 85%` 6, `Return to limp` 7, `Find -30%` 8,
`Find -80%` 9, `Find -75%` 10, `Write data to ECU` 11, `PID tuning` 12 [enum: calibrationToolState; logdef: dbwCalibrationToolState].
Reading: sensor direction, spring-return (limp) position, opening-side points, closing-side points below limp,
write, then relay-style PID tuning using the `PID tuning` override and the debug channels `PID Tu` (ms*2) and
`PID Ampl` (%) [def: dbwPIDTuning; logdef: dbwPIDTu, dbwPIDAmp]. The step meanings are inferred from the names.

Written by the tool [pdf: guide3 p44-45]: `DBW/Parameters`: `Enable`, `Disable when no RPM`, `TPS limp postion voltage`,
`Integrator reset threshold`, `Throttle plate speed limit`, `Invert motor direction`; `Voltage for 0%` and `Voltage for
100%` in TPS, PPS; both PID blocks (P, I, D, `Friction factor`); tables `Spring DC reference` and `Friction
characteristic`. The help list (`DBW wizard` item) is the same [help: DBW#DBWautotune]. Guide and help
say "Enable" for the first item; 3_061 has no such parameter, only `DBW Mode` [def: dbwMode].
The pedal cannot be moved by the tool, so the pedal voltages are hand entries [assumed].

`XML/dbw/autotune.definition` is a small project (`version="2.113"`) used as the starting state: `dbwOverrideDC` 1, PID
gains 0, `dbwIntegratorResetThreshold` 14 (7 %), min/max DC -100/100, spring table 0, friction table `0 32 64` hex,
and two names that 3_061 no longer has (`dbwEnable`, `dbwFilter`) [client: XML/dbw/autotune.definition; def: dbwOverLimpkP].

Errors and causes (all in help) [help: DBW#DBWautotune]: engine running; plate does not move (motor wiring, wrong input);
PPS check/main error; TPS check shorted to ground or +5 V (below `Check valid voltage min`, above `max`); main and check
disagree (tolerance table); TPS main `UNASSIGNED`/shorted; no move from limp; no move 10 % to 90 %.
After the run: if the throttle is slow raise `Proportional gain`; if it reaches target quickly raise `Derivative gain`;
too high gives overshoot or oscillation. Help example: kP 2 reached target in 400 ms, kP 3 280 ms, kP 4 110 ms, kP 5 90 ms
with overshoot, then kP 4.5 with kD 0.08 removed it [help: DBW#PIDabovelimpposition].
Base map sample: kP 4.17 both blocks, kI 76.5, kD 0.057, friction 13 % above and 22.5 % below [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## DBW/Parameters

[menu: DBW/Parameters]; scale = displayed = raw / divider.

| Display name | Variable | Unit, range, default | Effect |
| --- | --- | --- | --- |
| `DBW Mode` | `dbwMode` | list above, 0 | selects driver; frequency field is active in mode 1, BMW output in mode 3 |
| `BMW ITB output` | `dbwBMWITBOutput` | `auxOutputs`, 0 | output for mode 3 |
| `Output freqency` | `dbwFreqency` | Hz, 1000-8000, 4000 | motor PWM |
| `Invert motor direction` | `dbwInvertMotor` | bool 0 | use when positive DC closes the plate |
| `TPS limp postion voltage` | `dbwLimpPosVoltage` | /205 V, 0-1023, 0 | TPS voltage at the unpowered rest position; sample 164 = 0.80 V |
| `Integrator reset threshold` | `dbwIntegratorResetThreshold` | /2 %, 0-200, 10 (5 %) | integral term set to 0 when error exceeds it |
| `Deadband` | `dbwDeadband` | /10 %, 0-10, 1 (0.1 %) | no PID action inside the error band |
| `Min output DC` | `dbwMinDC` | %, -100..0, -100 | closing DC limit (the help text of both limits wrongly reads "maximum") |
| `Max output DC` | `dbwMaxDC` | %, 1..100, 100 | opening DC limit |
| `Max output current` | `dbwMaxCurrent` | %, 50-100, 100 | current limit; below 100 for low-current throttles (help names Saab) |
| `Disable when no RPM` | `dbwDisableIfNoRPM` | bool 0 | motor off with engine stopped and PPS 0 %; pedal above 0 re-enables |
| `Throttle plate speed limit` | `dbwThrottleSpeedLimit` | list `throttleSpeedLimit`, `No limit` | max plate speed; scaled by the speed tables below |
| `Characteristic switch type` | `dbwCharacteristicSwitchType` | `Disable` 0, `Switch` 1, `Blend` 2 | how characteristics 1 and 2 are chosen |
| `Switch source` | `dbwSwtichInput` | list `switches` | active when type = `Switch` (rule) |
| `Blend source` | `dbwBlendCharactSrc` | `No blend` 0, `Rotary switch 1..5` 1-5, `Rotary switch CAN 1..4` 10-13, `Rotary switch BT 1..4` 20-23 | active when type = `Blend` |
| `DBW characteristic Y axis` | `dbwUseMAPAsYAxis` | `RPM` 0, `MAP` 1, `Pre throttle boost` 2 | Y axis of the two characteristic tables |
| `Enable CAN control`, `CAN ID(hex)`, `CAN timeout` | `enableDBWCANControl`, `dbwCANControlID`, `dbwCANTimeout` | bool 0; 50-2047, 0x667; ms 20-250, 20 | see CAN control |
| `Disable otuput func.` | `dbwDisableOutputFn` | list `timerTrigger` | when this function is true the throttle output is disabled |
[def: dbwMode, dbwBMWITBOutput, dbwFreqency, dbwInvertMotor, dbwLimpPosVoltage, dbwIntegratorResetThreshold, dbwDeadband,
dbwMinDC, dbwMaxDC, dbwMaxCurrent, dbwDisableIfNoRPM, dbwThrottleSpeedLimit, dbwCharacteristicSwitchType, dbwSwtichInput,
dbwBlendCharactSrc, dbwUseMAPAsYAxis, enableDBWCANControl, dbwCANControlID, dbwCANTimeout, dbwDisableOutputFn;
enum: throttleSpeedLimit, dbwBlendCharactSrc, dbwCharacteristicSwitchType, DBWYAxisChannel; help: DBW#Parameters]

- `throttleSpeedLimit` texts: `No limit` 0, then `50 %/s` (1) to `1000 %/s` (20) in 50 steps, then `1100 %/s` 22, `1200 %/s` 24,
  `1300 %/s` 26 [enum: throttleSpeedLimit]. V2 changelog advises 800-900 %/s [pdf: changelog2 p3].
- For `Pre throttle boost` and the MAP axis the Y bins are not shown in the definition (only `dbwRPMBins` is referenced;
  `dbwMAPBins` 20-200 kPa exists) [def: dbwMAPBins, dbwCharacteristic1].
- Power limit: `Max output DC` and `Max output current`. V3 has no `Position min.`/`max.` or `Idle range`: the position scale is TPS/PPS
  `Voltage for 0%`/`100%`; idle opening is set by `Idle/Airflow/Actuator` `DBW target min`/`max` (defaults 2.0 % and 10.0 %, /10)
  [def: idleDBWTargetMin, idleDBWTargetMax; menu: Idle/Airflow/Actuator].

## PID, friction and spring tables

Model-based: spring (`Spring DC reference`) plus friction compensation plus PID, with separate gains on each side of the
limp (rest) position [help: DBW#PIDabovelimpposition; pdf: migration p7].

| Display | Variable | Scale, range, default | Notes |
| --- | --- | --- | --- |
| `PID above limp position`/`Proportional gain` | `dbwOverLimpkP` | /256 %/%, 0-62.5, 1024 (4.0) | limp to full open |
| `.../Integral gain` | `dbwOverLimpkI` | /262 %/(%*s), 16384 (62.5) | unit text in definition reads `%(%*s)` |
| `.../Derivative gain` | `dbwOverLimpkD` | /1024 %/(%/s), 50 (0.049) | |
| `.../Friction factor` | `dbwOverLimpFrictionFactor` | /2 %, 0-100, 0 | scales the friction table |
| `PID below limp position` (same four) | `dbwUnderLimpkP/kI/kD/FrictionFactor` | kP default 1280 (5.0), rest as above | limp to closed |
| `Friction characteristic` | `frictionCharacteristic` | 3 points, DC 0-250 %, default 0, 100, 250; X `frictionCharacteristicBin` 0, 0.5, 5.0 % | added to DC while the plate is still; X labelled `Target` |
| `Spring DC reference` | `springDCRef` | 5 points, /2 %, X `springDCBin` -100, -1, 0, 1, 100 %, default 0 | DC that cancels the spring |
[def: dbwOverLimpkP, dbwOverLimpkI, dbwOverLimpkD, dbwOverLimpFrictionFactor, dbwUnderLimpkP, dbwUnderLimpkI, dbwUnderLimpkD,
dbwUnderLimpFrictionFactor, frictionCharacteristic, frictionCharacteristicBin, springDCRef, springDCBin; menu: DBW/PID above limp position, DBW/PID below limp position]

- The X axis of the friction table is probably the position error [assumed]; confirm by watching `DBW friction corr.`
  (`etcFrictionCorr`, sbyte /2) against `DBW Delta error`.
- The spring axis is signed, so it is position relative to limp; the sample map has negative DC on the closing side
  (-26 %) and positive on the opening side (27.5 % at +1 %, 29.5 % at +100 %) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `Friction factor` scales the friction table; too high oscillates [help: DBW#PIDabovelimpposition].
- Duty at fully open should sit near the value at 80-90 % and at 0 % near 10-20 %; a much higher value means a wrong
  `Voltage for 100%`/`0%` or a throttle needing adjustment, and overheats the motor [help: DBW (S54 note)].

## Overrides

[menu: DBW/Overrides] [def: dbwOverrideDC, dbwOverridedDC, dbwOverrideTarget, dbwOverridedTarget, dbwMovementTest, dbwPIDTuning]
- `Override DC` + `DC value` (/2, -100..100 %): fixed motor duty; positive opens. Also the connection test.
- `Override target` + `Target` (/10 %, 0-100): fixed target. `Movement test`: sweeps 0 to 100 % and back. `PID tuning`: used by the tool.
- The channel `DBW Override` shows `NONE` 0, `DC` 1, `TARGET` 2 [enum: dbwOverride]. Priority: override is highest [help: DBW].
- The idle `DC overriden` state also takes the throttle unconditionally [help: Idle].

## Target tables, limits, characteristic switching

[menu: DBW] tables; all but the speed tables use the DBW target as input. Table data runs X fastest [def: dbwCharacteristic1].

| Table | Variable | Axes and scale | Default |
| --- | --- | --- | --- |
| `DBW Characteristic 1` / `2` | `dbwCharacteristic1/2` | 10 x 8; X pedal `dbwPPSBins` 0-100 % (/2), Y `dbwRPMBins` 1000-8000 rpm (or MAP, see above); value /2 %, 0-100 | pedal 0, 3, 9, 17, 27.5, 39, 52.5, 67, 83, 100; value 0, 1, 2.5, 6.5, 13, 22.5, 36, 52.5, 74.5, 100 |
| `DBW blend` | `dbwRotaryBlend` | 10 points on rotary position 0-9 (`tcAdjustBins`); value 0-100 % | 100, 89, 78, 67, 56, 44, 33, 22, 11, 0 |
| `Opening speed scale` / `Closing speed scale` | `dbwSpeedOpeningScale/ClosingScale` | X `dbwRPMBins` 8; sbyte -75..50 % | 0 |
| `CLT Limit table` | `dbwCLTLimitTable` | X `dbwCLTLimitBins` 0, 40, 100, 110, 120 degC; value 0-100 % | 100 |
| `Boost target Limit` | `dbwBoostTargetLimit` | X `dbwBoostTargetLimitBin` 20-120 kPa (6 points, plain `kPa`); value 0-100 % | 100 |
[def: dbwCharacteristic1, dbwCharacteristic2, dbwPPSBins, dbwRPMBins, dbwMAPBins, dbwRotaryBlend, tcAdjustBins,
dbwSpeedOpeningScale, dbwSpeedClosingScale, dbwCLTLimitTable, dbwCLTLimitBins, dbwBoostTargetLimit, dbwBoostTargetLimitBin; help: DBW]

- `DBW Characteristic` converts pedal to target and shapes drivability; at low rpm the opening can be limited against
  aggressive pedal [help: DBW#DBWCharacteristic1].
- Blend: `Blend` type mixes both tables by the rotary switch. The help formula is `(Char1 x blend + Char2 x (100 - blend)) / 100`
  while the same page says 100 means characteristic 2, and the table is labelled `% of characteristic 1`: the sources
  disagree. Settle by logging `DBW target blend percent` and `DBW target` with different table contents [help: DBW#DBWblend; def: dbwRotaryBlend].
  `DBW characteristic 2` shows 1 when the blend exceeds 50 % [help: DBW].
- Speed scale: only changes the limit from `Throttle plate speed limit`, only when the target comes from the characteristic
  table, and only if the limit is not `No limit`. Exact sign convention is not documented; test by timing a pedal step [help: DBW#Openingspeedscale].
- `CLT Limit table` caps opening when cold (power limit); `Boost target Limit` caps opening when boost target is
  high, against boost creep [help: DBW#CLTLimittable, DBW#BoosttargetLimit].
- Gear-based maximum opening and scaling do not exist in V3 (no `dbwGear*` symbol in 3_061); in V2 and Classic they do.
  Use `Sport/Gear shifts/Torque reduction` `DBW target corr.` (`gearShiftTqRedDBWCorr`, sbyte, -100..0) for shift torque
  reduction [def: gearShiftTqRedDBWCorr]. See [gearbox.md](gearbox.md).

## Who controls the throttle (target source and priority)

Channel `DBW Target source` [enum: dbwTargetSource]: `Target table` 0, `Override` 1, `Idle` 2, `Idle blend` 3, `DSG blip` 4,
`CAN control` 5, `Launch control` 6, `Cruise control` 7, `Rev limiter` 8, `Overrun` 9, `Flat shift` 10, `Rev matching` 11,
`Pit limiter` 12, `ALS` 13, `Rolling start` 14, `Gear shift` 15. Priority high to low [help: DBW#DBW]: override, rev limiters,
gear cut (cut and blip), CAN control, rev matching, DSG blip, overrun (disabled while cruise control is active), launch
control, ALS, cruise control, rolling launch, flat shift, idle, idle blend, target table. Traction control is in neither list;
its menu has no DBW output [menu: Traction control; see traction.md].

| Strategy | DBW settings (menu path, variable) |
| --- | --- |
| Idle | `Idle/Airflow/Actuator`: `DBW target min` `idleDBWTargetMin`, `DBW target max` `idleDBWTargetMax`; `Idle/Airflow` table `DBW blend point` `idleDBWBlendPointTbl` (CLT axis, /10 %); `Idle/Cycling idle` `Apply airflow % directly to DBW` `cyclingIdleAirflowApplyToDBW` [idle.md](idle.md) |
| Overrun | `Overrun/Parameters` `Override DBW` `overrunDBWOverride`; tables `DBW override 1/2` `overrunDBW`, `overrunDBW2` (/10 %) |
| Launch | `Sport/Launch ctrl.` table `DBW target` `lcDBWTargetTable` (rpm x boost); `Prestage` `DWB target` `lcPrestageDBWTarget` %; `Strategy exit` `Throttle speed limit` `lcThrottleSpeedLimit` |
| ALS | `Sport/ALS` tables `DBW target 1/2` `alsDBWTarget`, `alsDBWTarget2` (/2 %) |
| Pit limiter / Rolling start | `Override DBW` `pitLimiterOverrideDBW`, `ralOverrideDBW`; tables `DBW limit` `pitLimiterDBWLimit`, `DBW target` `ralDBWTarget` |
| Flat shift | `Override throttle` `flatShiftOverrideThrottle`, `Throttle position` `FlatShiftThrottlePos` |
| Rev matching and DSG blip | needs DBW; `Throttle blip ref level` `revMatchThrottleBlipRefLvl`; `DSG Gearbox/Parameters` `Down shift rev match min dbw pos` `dsgRevMatchMinDBWPos` (default 4 %) |
[def: idleDBWTargetMin, idleDBWTargetMax, idleDBWBlendPointTbl, cyclingIdleAirflowApplyToDBW, overrunDBWOverride, overrunDBW,
lcDBWTargetTable, lcPrestageDBWTarget, lcThrottleSpeedLimit, alsDBWTarget, pitLimiterDBWLimit, ralDBWTarget, flatShiftOverrideThrottle,
FlatShiftThrottlePos, revMatchThrottleBlipRefLvl, dsgRevMatchMinDBWPos; help: Idle, Sport, Overrun, DSGGearbox]

- Rev matching requires an electronic throttle; the overrun state list has `Blocked by DBW CAN control`, which the overrun help
  attributes to rev matching [help: Sport, Overrun].

## Failsafe and limp behaviour

- Any TPS or PPS sensor error: motor power is cut and the spring puts the plate at the limp position [help: DBW; Sensorsandinputs#TPSPPS/TPS].
  Causes: out of `Main valid voltage` or `Check valid voltage` window, check error beyond `Error tolerance`.
- The ECU flags `DBW` as a check-engine code (CEL) [pdf: guide3 p18]; reporting to the lamp is `Engine protection/Check engine light`
  `Report failure of DBW` (`failReportDBW`, default off) [def: failReportDBW].
- `DBW HW state` (`dbwHWState`): `No error` 0, `Error no signal` 1, `Error wrong freq` 2, `DBW mode` 3; `DBW control line active`
  (`dbwPortOutState`) is yes/no; meaning of both is not documented, probably the driver link state [enum: dbwHWState; logdef: dbwHWState, dbwPortOutState].
- `dbwLimpPosVoltage` is the boundary between the two PID sets, so a wrong value moves the split [assumed from the block names].

## CAN control

Enable `Enable CAN control`: external throttle target, default ID 0x667 (1639) [def: dbwCANControlID]. Frame at 100 Hz, DLC 8:
bytes 0-1 target 0-1000 (0.1 %) big endian, byte 2 gear (when gear input is CAN), rest 0; ECU takes control back
if no frame within `CAN timeout` (20 ms min) [help: DBW; def: dbwCANTimeout].
`DBW Target source` = `CAN control` then.

## Cruise control

Menu `Other/Cruise control`. Works only with an electronic throttle; needs a brake switch; brake or clutch cancels; the
brake pedal must be pressed during start after enabling or fuel is cut [help: Other#Cruisecontrol; menu: Other/Cruise control].

| Display | Variable | Scale, default |
| --- | --- | --- |
| `Enable` | `cruiseControlEnable` | bool 0 (definition lists divider 4, max 400, treat as bool) |
| `Set / Cancel	input`, `Resume input`, `Speed+ input`, `Speed- input` | `cruiseControlSetInput`, `...ResumeInput`, `...SpeedPlusInput`, `...SpeedMinusInput` | list `switches`, None |
| `Speed change step` | `cruiseControlChangeStep` | km/h 1-20, 5 |
| `Minimum speed to activate` | `cruiseControlMinSpeed` | km/h 30-255, 30 |
| `Margin below target` | `cruiseControlMarginBelowTarget` | km/h 10-100, 50: PID starts only within this margin |
| PID `Proportional/Integral/Derivative gain` | `ccKP`, `ccKI`, `ccKD` | /1024; 400 (0.39 %/(km/h)), 4000 (3.9), 11 (0.011) |
| `Integral term max change rate`, `limit min`, `limit max` | `ccIntegralLimitMaxRate`, `ccIntegralLimitMin`, `ccIntegralLimitMax` | 5000 %/s; -20 %; 20 % |
| `Output min`, `Output max`, `Deadband` | `ccOutputMin`, `ccOutputMax`, `ccDeadband` | -15 %, 15 %, 1 km/h |
| `Throttle target` | `ccThrottleTarget` | 8 x 6: X gear `gearBins`, Y `ccTargetSpeedBin` /16 km/h, 20-250, default 16, 32, 48, 64, 80, 96; value /2 %, default 0 |
[def: cruiseControlEnable, cruiseControlSetInput, cruiseControlResumeInput, cruiseControlSpeedPlusInput, cruiseControlSpeedMinusInput,
cruiseControlChangeStep, cruiseControlMinSpeed, cruiseControlMarginBelowTarget, ccKP, ccKI, ccKD, ccIntegralLimitMaxRate,
ccIntegralLimitMin, ccIntegralLimitMax, ccOutputMin, ccOutputMax, ccDeadband, ccThrottleTarget, ccTargetSpeedBin]

- The throttle is a feed-forward from `Throttle target` (gear, target speed) plus the PID output clamped to `Output min/max`; fill the
  table on level ground with a stationary vehicle per the help wording [help: Other#Cruisecontrol/Throttletarget].
- States (`Cruise control state`, `ccStatus`): `Disabled` 0, `Inactive under vss` 1, `Inactive` 2, `Suspended` 3, `Active` 4,
  `Active with PID` 5 [enum: ccStatus]. Suspended = the driver's request exceeds the cruise throttle; it resumes when the target falls below
  [help: DBW; Other#Cruisecontrol]. Source in `DBW Target source` = `Cruise control`.
- Channels: `Cruise control target` (/16 km/h), `Cruise control PID corr.` (%), `Cruise control is in margin` (the help says
  `is in range`) [logdef: cruiseControlTargetSpeed, cruiseControlPIDCorrection, cruiseControlIsInMargin].
- Sample map: enabled with `switches` list values 60, 61, 57, 58 for the four inputs, margin 20 km/h, step 2 km/h, default PID [maps: AUDIA3_R32_BUB_FW_3_057_V1].
  Its table rows are 8, 12, 15, 16.5, 18.5, 20 % per speed row, equal in every gear [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## Stuck throttle

`Engine protection/Stuck throttle`: `Enable` `stEnable` (0), `Minimum RPM` `stMinRPM` (rpm 500-20000, 1000), `TPS level` `stTPSLevel`
(% 5-100, 30), `Brake timeout` `stBrakeTimeout` (ms 400-3000, 600). Brake pressed with throttle above level and rpm above minimum for the
timeout: fuel is cut. The brake switch is `Sensors and inputs/Switches/Clutch, brake/Brake pedal switch input` (`brakePedalInput`) [help:
Engineprotection#Stuckthrottle; def: stEnable, stMinRPM, stTPSLevel, stBrakeTimeout, brakePedalInput]. Which channel `TPS level` tests (pedal or plate)
is not documented in V3 (V2 had a `Throttle position` choice). Disabled by default in the sample map [maps: AUDIA3_R32_BUB_FW_3_057_V1]. Details:
[protection.md](protection.md).

## Log channels

Group `DBW` plus `Cruise control` [logdef: DBW group; help: DBW]:

| Channel (userName) | Name | Unit, scale |
| --- | --- | --- |
| `DBW target` | `dbwTarget` | % /10 |
| `TPS`, `PPS` | `TPS`, `PPS` | % /10 |
| `DBW Target source`, `DBW Override` | `dbwTargetSource`, `dbwOverride` | lists above |
| `DBW Out. DC` | `dbwOutputDC` | % sbyte, signed (negative closes) |
| `DBW Delta error` | `dbwDeltaError` | % /10 sword, error between target and TPS |
| `DBW friction corr.` | `etcFrictionCorr` | sbyte /2 |
| `DBW target blend percent`, `DBW characteristic 2` | `dbwBlendPercent`, `dbwChar2` | % ; yes/no |
| `TPS main status`, `TPS check status`, `PPS main status`, `PPS check status` | `tpsStatusMain` ... | `tpsStatus` |
| `TPS voltage`, `TPS check error`, `PPS Voltage`, `PPS check error` | `tpsVoltage` ... | V /51 |
| `DBW cal. tool state`, `DBW control line active`, `DBW HW state` | `dbwCalibrationToolState`, `dbwPortOutState`, `dbwHWState` | lists |
| `PID Tu`, `PID Ampl` | `dbwPIDTu`, `dbwPIDAmp` | debug group |
[logdef: dbwTarget, dbwOutputDC, dbwDeltaError, etcFrictionCorr, dbwBlendPercent, dbwChar2, tpsStatusMain, tpsVoltage, tpsCheckError, dbwCalibrationToolState]

CAN stream: `DBW Position` and `DBW Target` at base ID + 5 (default 0x605) bytes 0 and 1, 8 bit, factor 0.5 %; error `ERR_DBW` [pdf: manual-black p11, p12]. Full list in [log-channels.md](log-channels.md).

## V2 and Classic differences

- Architecture: V2 and Classic use the old algorithm: PID gains are tables, not scalars. `P table` (`etckPTbl`, 15 x 16, X error `etcErrBins`, Y
  position `etcPosBins`, /2), `I table` (`etckITbl`), `D table` (`etckDTbl`, X `etcDeltaErrBins`), `DC ref` (`etcStiction`), `Friction`
  (`etcFriction`), `Friction char.` (`etcFrictionChar`) [def2: etckPTbl, etckITbl, etckDTbl, etcStiction, etcFriction, etcFrictionChar; def1: same names].
- Parameters in V2 [menu2: DBW/Parameters]: `Enable` `etcEnable`, `EMU compatibility`, `Output freqency` `etcFreqency` (4000 Hz), `Throttle speed limit`
  `dbwSpeedLimit` (`None` 255, 500-1500 %/s, default 15 = 900 %/s), `Pos. sensor input`, `Pos. inv. sensor input` (analog inputs only, pot and inverted pot),
  `Max pot error` (/51 V, 6), `Pos. plausible check type` (`dbwThrottlePosCheckType`: `Pos sensors inverted` 0, `Honda FN2`, `Ford LT`, `Lotus Evora (2GR-FE)`,
  `Lotus 2ZZ`), `Positive/Negative int. limit` (/2), `Position min./max.` (/51 V, 30 and 200), `Idle range` (/2, 10), `Use Throttle plate as TPS`,
  `DC ref table` (`Uses throttle position` 0, `Uses throttle target` 1), `Enable friction accrue`, `Second PPS pot. input`, `PPS Plausible check type`
  (`tpsPlausibleCheckType`: half, follows, sum 5V, `Lotus Evora`, `Lexus SC430 / Corolla Verso`, `Mazda RX8`), `Enable CAN control` (fixed ID 1639, min = max),
  `Characteristic switch`, `Blend characteristics`, `Disable when no RPM`, `BMW ITB mode`, `BMW ITB output`, `Use MAP for characteristic`
  [def2: etcEnable, etcFreqency, dbwSpeedLimit, etcMaxPotError, dbwThrottlePosCheckType, etcPositionMin, etcIdleRange, dbwDCRefTableType, dbwPlausibleTPSCheck].
  The pedal is on `TPS` and the plate sensor on analog inputs 1 to 6 [help: DBW; help2: dbw_general.html]; the motor must be on H-bridge 1
  [help2: dbw_general.html].
- V2 and Classic: `Gear open scl.` `dbwGearOpenScl` (7 gears, 10-100 %) and `Gear max open` `dbwGearMaxOpen` (0-100 %),
  [def2: dbwGearOpenScl, dbwGearMaxOpen; def1: dbwGearOpenScl, dbwGearMaxOpen; help2: DBW_Gearmaxopen.html]. V3 has none (checked: no `dbwGear*` symbol in 3_061). Max opening limits the target per gear, scale scales it, both to cut torque in low gears [help2: DBW_Gearmaxopen.html, DBW_Gearopenscl_.html].
- V2 characteristic tables are 16 x 8 (X `tpsBins` pedal, Y `etcOpeningRPMBins` 8 rpm rows), value % direct; Classic 16 x 7 (7 rpm rows) [def2: etcOpening; def1: etcOpening].
  `Char. blend` (`dbwCharBlendCal`) blends by an analog input in V2 [def2: dbwCharBlendCal].
- Classic [menu1: DBW/Parameters]: `Module output` (injector or AUX where the driver module is wired), `Module type` (`etcModuleType`: `DBW external module` 0,
  `BMW ITB direct` 1, `BMW ITB direct inverted` 2, `S65B40 control module` 3), `CAN ID (dec)` free, `Use Boost DC as a target`, no speed limit, no MAP axis, no blend
  [def1: etcOutput, etcModuleType, dbwUseBoostDCAsTarget; help1: dbw_parameters.html]. Power max limit symbol `etcPowerMaxLimit` (50-95 %, 95) exists but is not in the DBW menu [def1: etcPowerMaxLimit].
- Cruise control exists in V2 (`Other/Cruise control`: `kP`, `kI`, `kD`, `Max integral term change rate`, `Max TPS change rate`, `Maximum acceleration`, `Minimum speed to resume`,
  no throttle-target table, no Speed+/-); not in Classic [menu2: Other/Cruise control; def2: cruiseControlkP, cruiseControlMaxTPSChangeRate].
- Stuck throttle has `Brake switch src` and `Throttle position` (`Use pedal postion` 0, `Use throttle plate position` 1; use plate for electronic throttle)
  in V2 (`Engine protection/Stuck throttle`) and Classic (`Other/Stuck throttle`) [def2: stBrakeSwitch, stThrottleSrc; def1: stBrakeSwitch; help2: Engineprotection_stuckthrottle.html].
  V2 help: always use it with an electronic throttle [help2: dbw_general.html].
- V2 and Classic log: `DBW Out. DC` unsigned /2, `DBW target`, `DBW pos` (/2 %), `DBW error`, `DBW delta error` (/4), `DBW Pot error`, `DBW friction corr.`,
  `DBW Lambda guard corr.` in V2 [logdef2: etcDC, etcTarget, etcPos, etcError, etcDeltaError, dbwPotError, lgDBWCorrection; logdef1: etcDC, etcPos, dbwPotError].
- V3 resolution 0.1 % versus 0.25 %, strategy rate doubled, calibration reworked [pdf: migration p7]. V2 gained DBW autocalibration with
  the 2.x changelog entry `Autocalibration of DBW added`, Classic `DBW calibration package included` [pdf: changelog2 p10; changelog1 p4].
- Migration: tuned V2 PID tables do not carry over; run the tool, move sensors to the V3 meaning (plate on `TPS`, pedal anywhere), see [migration-v2-v3.md](migration-v2-v3.md).

### Shipped throttle presets

V3 ships none: `XML/dbw` holds only `autotune.definition` [client: XML/dbw/autotune.definition]. V2 (86 files) and Classic (77 files) ship
old-algorithm throttle projects in `XML/DBW` (`version="1.0"`, symbols such as `etcPositivekI`, `etcPowerMaxLimit`, `dbwType` that 2_175 no longer
defines); 56 names are in both with identical values. `.emub` = Black calibration, `.emu` = EMU calibration [help2: dbwConnectors.html].
Common values: PID constants fixed (`etcNegativekP` 16, `etcPositivekI` 4, `etcPositivekD` 1), `etcPowerMaxLimit` 95, frequency 1000 Hz where
stored, motor invert 0. Per file only `etcIdleRange`, integral limits and position min/max voltage change. Full table: [dbw-presets.md](dbw-presets.md).
Wiring pinouts per throttle body: `dbwConnectors.html` in both help sets [help2: dbwConnectors.html; help1: dbwConnectors.html].
They are a starting point for a V2 or Classic project, not a V3 input.

## Flaws to look for

- `DBW Mode` = `Disable` (0) while a PPS or DBW tables are set up: pedal does nothing [def: dbwMode].
- `PPS function` = `TPS (mechanical throttle)` with `DBW Mode` on, or the reverse [def: ppsFunction, dbwMode].
- `Check signal input` set but plausibility tables still default (0.20 to 4.80 V rising) or `Error tolerance` left at 5 V: check never trips or always trips;
  read `TPS check error` [def: tpsPlausibilityTable, tpsCheckMaxError].
- `Voltage for 0%`/`100%` or `Main valid voltage min/max` outside the real sensor range: `Short to ground`/`Short to 5V` status, motor off [enum: tpsStatus].
- `TPS limp postion voltage` 0 (default) after a manual setup: the tool normally sets it [def: dbwLimpPosVoltage].
- `Integrator reset threshold` huge, `Deadband` above 0.5 %: sluggish or hunting plate [def: dbwIntegratorResetThreshold, dbwDeadband].
- Characteristic 2 or blend table filled but `Characteristic switch type` = `Disable`: never used [def: dbwCharacteristicSwitchType].
- `Throttle plate speed limit` not `No limit` and speed scale tables not 0 with a target source other than `Target table` (they act on the table target only).
- `Stuck throttle` `stEnable` 0 on an electronic-throttle engine [def: stEnable].
- `Report failure of DBW` off while the check engine lamp is wired: DBW errors are silent [def: failReportDBW].
- Cruise control enabled with an all-zero `Throttle target` table or no brake switch input [def: ccThrottleTarget, brakePedalInput].
- `Override DC` or `Override target` left on [def: dbwOverrideDC, dbwOverrideTarget].
- Log: `DBW Out. DC` pinned at +/- `Max output DC` with `DBW Delta error` not closing: inverted motor, wrong limp voltage or sticking plate;
  `DBW Out. DC` at 100 % TPS far above its 80-90 % value: wrong `Voltage for 100%` [help: DBW (S54 note)].
