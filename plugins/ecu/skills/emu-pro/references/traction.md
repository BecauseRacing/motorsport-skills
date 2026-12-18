# EMU PRO: traction control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Structure and activation
- 2. Wheel speed inputs
- 3. Slip: differential and relative modes, blend
- 4. Torque reduction PIDs
- 5. Torque reduction means (ignition, cut, DBW)
- 6. Driver adjustment: custom corrections, rotary, off switch
- 7. States and log channels
- 8. Base map observation
- 9. Contradictions in the vendor files
- Flaws to look for

Help file `tractionCtrl.xml`, definition scope `tractionCtrl` (`project0_261_05.xml`). Wheel speed sensor wiring
and calibration: [drivetrain.md](drivetrain.md). Cut priority against other strategies:
[protection.md](protection.md).
Values below are shown values (raw / `divider`), already converted.

## 1. Structure and activation

Two parts: a slip target that compares driven and undriven wheel speeds, and a torque reduction (percent) turned
into ignition retard, cylinder cut and DBW target reduction [help: tractionCtrl#tractionCtrl].

`mode` (`eTractionCtrlMode`): 0=Disabled, 1=Wheel speed based; default 0. Wheel speed based is the only method
[enum: eTractionCtrlMode] [help: tractionCtrl#mode].

Activation group [def: tractionCtrl]:

| Setting (id) | Default | Meaning |
| --- | --- | --- |
| Use traction control off switch (`useTractionCtrlSwitch`) | 1 | `switches/tractionControlOff` active = no traction control [help: tractionCtrl#useTractionCtrlSwitch] |
| Custom activation condition (`useCustomChannel`, `activationCustomChannel`) | 0 | channel 0 = blocked [help: tractionCtrl#useCustomChannel] |
| Gear shift recovery delay (`gearShiftDelay`) | 100 ms (raw 50, divider 0.5) | wait after `drivetrain/gearbox/state` returns to Idle [help: tractionCtrl#gearShiftDelay] |
| RPM min (`rpmMin`) | 1500 rpm (600-22000) | |
| Undriven axle speed min (`undrivenAxleSpeedMin`) | 2.0 km/h (0-320.0) | below this, inactive [help: tractionCtrl#undrivenAxleSpeedMin] |

The gear shift delay exists because the gearbox itself can make the wheels slip briefly during a shift
[help: tractionCtrl#gearShiftDelay]. Since firmware 91.0 Lotus vehicle CAN streams use the separate `espOff`
switch instead of the traction control off switch [pdf: changelog p47].

## 2. Wheel speed inputs

Traction control needs per-wheel speeds set up in `sensors/wheelSpeed` for the drive type
[help: tractionCtrl#tractionCtrl].
Relevant definition items [def: sensors/wheelSpeed]:

- `driveType` (`eDriveType`): 0=Front, 1=Rear, 2=All wheels drive; default 0 [enum: eDriveType].
- `sensor1`..`sensor4` (own sensors on digital inputs or custom channels), `wheelFL`, `wheelFR`, `wheelRL`,
  `wheelRR` (which source feeds each wheel), `speedMax` (Diagnostic speed max, 500 km/h).
- Channels `sensors/wheelSpeed/drivenAxle` and `.../undrivenAxle` (km/h, divider 100): for front or rear drive the
  average of the two wheels of that axle [help: sensors#wheelSpeed/drivenAxle]
  [help: sensors#wheelSpeed/undrivenAxle].
  Each has `bias` (default 50 % driven, 20 % undriven) and `speedCorr` (%, divider 2); the help does not explain
  `bias` [help: sensors#wheelSpeed/drivenAxle/bias].
- How driven and undriven axle are formed for drive type All wheels drive is not documented.
- Axle diagnostics `eAxleSpeedDiagnostics`: -2=Error: all axle wheels errors; -1=Error: general; 0=Unused; 1=OK;
  2=Warning: one wheel error [enum: eAxleSpeedDiagnostics]. A wheel speed error blocks traction control
  (state -6) [enum: eTractionCtrlState].

Table X axes on the undriven axle speed hold raw channel values: 1000 = 10.00 km/h
[def: tractionCtrl/differential/slip/targetBase].

## 3. Slip: differential and relative modes, blend

Group "Wheel speed based" holds two sub-strategies, each with its own slip, target and PID
[help: tractionCtrl#Groupwheelspeed].

| | Differential (`differential`) | Relative (`relative`) |
| --- | --- | --- |
| Used | low speed (help: up to about 20-30 km/h) | high speed (help: from about 30-40 km/h) |
| Slip channel `.../slip` | driven - undriven, km/h (divider 100) | ratio of driven to undriven, % (divider 100) |
| Target table `.../slip/targetBase` | km/h, default 2.0, range 0-150.0 | %, default 12.0, range 0-75.0 |
| Default X axis | undriven axle 0, 0.5, 1.0, 2.0, 5.0 km/h | undriven axle 20, 50, 100, 200, 300 km/h |
| Target channel `.../slip/target` | km/h | % |
| Error channel `.../slip/targetError` | km/h | % |

[help: tractionCtrl#differential] [help: tractionCtrl#relative] [def: tractionCtrl]

- The aim is slip at or below target; the target is the PID setpoint [help: tractionCtrl#differential/slip/target].
- Relative slip formula: the help says "ratio" in %; whether 0 % or 100 % means equal speeds is not stated. The
  default target 12.0 % and the S65 values (8-30 %) fit only 0 % = equal speeds. Test: log `relative/slip` while
  cruising straight; it should sit near 0.
- The sign of `targetError` is not given as a formula. The help phrase "error less than 0" for holding slip at
  target suggests error = slip - target (negative = below target)
  [help: tractionCtrl#differential/TorquereductionPID].
- `relative/slip/targetDifferentialCalculated` (km/h) is the relative target converted to km/h, for matching the
  two targets across the blend range [help: tractionCtrl#relative/slip/targetDifferentialCalculated].

Blend [def: tractionCtrl]:

- `diffModeSpeedLimit` (Differential mode speed limit), default 20.0 km/h: below this undriven axle speed only
  differential is used [help: tractionCtrl#diffModeSpeedLimit].
- `blendRange` (Differential/relative mode blend range), default 5.0 km/h: between limit and limit + range the
  torque reduction is a weighted average of both PIDs; above, relative only [help: tractionCtrl#blendRange].
- Channel `blend` (%, divider 2) = weight of relative; differential weight = 100 % - blend [help: tractionCtrl#blend].

## 4. Torque reduction PIDs

One PID per sub-strategy, output = torque reduction request in % [help: tractionCtrl#torqueReduction]. Gains are
channels computed from tables [def: tractionCtrl/differential] [def: tractionCtrl/relative]:

| Item | Differential default | Relative default | Table axes (definition) |
| --- | --- | --- | --- |
| P gain `pidPGainBase` | 1.00 %/(km/h) | 0.80 %/(km/h) | X RPM, Y `sensors/tps1` (3x3) |
| P correction `pidPGainCorrection` | 0 % (-100 to +150) | same | X `sensors/gear` (1-6) |
| I gain `pidIGainBase` | 1.50 %/(km/h*s) | 1.50 | X RPM |
| D gain `pidDGainBase` | 0.020 %/(km/h/s) | 0.020 | X RPM |
| Integral term limit `pidIntegralTLimit` | 50.00 % (0 to 100.00, divider 100) | 50.0 % (0 to 1000.0, divider 10) | |
| Slip error below to integral reset `pidIntegralResetThreshold` | -1.50 km/h (to -25.00) | -1.50 % (to -50.00) | |

- The relative gains carry the unit %/(km/h) in the definition although relative slip is in %
  [def: tractionCtrl/relative/pidPGainBase]. The two integral limits differ in divider and range: the relative one
  allows up to 1000.0 % [def: tractionCtrl/differential/pidIntegralTLimit] [def: tractionCtrl/relative/pidIntegralTLimit].
- Integral reset: once the slip error falls below the (negative) threshold the integral is reset; the help gives
  no text beyond the name. Fixed in firmware 99.0 ("Integrator reset threshold work correctly") [pdf: changelog p40].
- Diagnostic P/I/D term channels have `freq="0"` (not logged unless enabled) [def: tractionCtrl/differential].
- `torqueRestoreRate` ("Torque restore rate" in the client; help spells it "Toqrue"), default 3.00 %/rev, max
  500.00: how fast removed torque may come back once grip returns [help: tractionCtrl#torqueRestoreRate].

## 5. Torque reduction means (ignition, cut, DBW)

`torqueReduction` uses structure `eTorqueReduction`, the same one the gear shift strategy uses
[def: tractionCtrl/torqueReduction] [def: drivetrain/gearbox/torqueReduction]. The help says the reduction
drives ignition, cylinder cut and DBW correction at the same time [help: tractionCtrl#torqueReduction]; there is
no fixed order; the order comes from the shape of the three tables.

| Item (id) | Unit, range, default | X axis |
| --- | --- | --- |
| `torqueReduction` (channel) | %, divider 10 | |
| `requestedValue` (channel) | % | equals `torqueReduction` with "Don't wait for DBW" [help: tractionCtrl#torqueReduction/requestedValue] |
| `ignCorrection` (11 points) | °ADV, -120 to 0, default 0 | `torqueReduction` |
| `cylinderCut` (11 points) | %, 0-100, default 0 | `torqueReduction` |
| `cylinderCutType` | default 0 = Ignition and fuel | `eCylindersCutType`: 0 Ignition and fuel, 1 Only fuel, 2 Only ignition |
| `dbwCorrection` (11 points) | %, -100 to 0, default 0 | `requestedValue` |
| `executionMethod` "Ignition retard/cut timing" | `eTorqueReductRetardCutTiming` 0=Wait for DBW, 1=Don't wait for DBW; default 1 | |
| `dbwThreshold` "DBW difference threshold" | 5.0 % (1.0-25.0); shown only with 0 | |
| `debugEnable`, `debugReductionVal` | forced reduction for tuning | |

[def: tractionCtrl/torqueReduction] [enum: eTorqueReductRetardCutTiming] [enum: eCylindersCutType]

- Ignition: 0 % request should give 0°; positive request gives a negative value (retard)
  [help: tractionCtrl#torqueReduction/ignCorrection].
- Cut: 0 % at 0 % request; at 100 % request the help names 70-100 % cut as typical
  [help: tractionCtrl#torqueReduction/cylinderCut].
- DBW correction is a percentage of the DBW target from accelerator translation: -25 % on a 60 % target gives 45 %
  [help: tractionCtrl#torqueReduction/dbwCorrection].
- "Wait for DBW": what the threshold compares and when ignition/cut start are not documented (help text "This is a
  variable"). Test: force `debugReductionVal` with each method and log `requestedValue`, `torqueReduction`,
  DBW target and throttle position.
- Diagnostic override applies a constant request for tuning without real slip
  [help: tractionCtrl#torqueReduction/Diag].
- Ignition correction source bit 5 = Traction control; cylinder cut source 3 = Traction control
  [enum: eIgnitionCorrectionSource] [enum: eCylindersCutSource].

## 6. Driver adjustment: custom corrections, rotary, off switch

- `trqRedCustomCorrection` (%, -100 to +150, no default axis): final reduction = PID result multiplied by this
  correction; meant for a dash knob on the X axis (wet: more reduction) [help: tractionCtrl#trqRedCustomCorrection].
- `slipTargetCustomCorrection` (%, -100 to +150): adjusts both slip targets (wet: lower target)
  [help: tractionCtrl#slipTargetCustomCorrection].
- Knob sources: `switches/customRotarySwitch1..4` (source `eRotarySwitchSource` 0=None, 1=Input, 2=Custom voltage
  channel, 5=CAN I/O) or a CAN channel [def: switches] [enum: eRotarySwitchSource].
- Whether the multiplier is (1 + correction) or the correction itself is not shown by a formula; the range
  -100 to +150 % and the S65 map (-100 % to +150 %) suggest 1 + correction, so -100 % removes all reduction.

## 7. States and log channels

`tractionCtrl/state` (`eTractionCtrlState`): -6=Blocked - wheels speed error; -5=Inactive - below min speed;
-4=Inactive - below min RPM; -3=Inactive - gear shift activation delay; -2=Inactive - custom channel false;
-1=Inactive - traction control off switch active; 0=Disabled; 1=Armed - differential mode; 2=Armed -
differential/relative blend; 3=Armed - relative mode; 4=Active - differential mode; 5=Active -
differential/relative blend; 6=Active - relative mode; 7=Restore [enum: eTractionCtrlState]. Since firmware 99.0
the inactive states have values below zero (a fix; the earlier numbering is not documented) [pdf: changelog p40].

Minimum log set: `tractionCtrl/state`, `blend`, `torqueReduction`, `torqueReduction/requestedValue`,
`.../ignCorrection`, `.../cylinderCut`, `.../dbwCorrection`, both `slip`, `slip/target`, `slip/targetError`,
`pidOutputValue`, axle speeds, `engine/cylinderCutSource`. The `default.emuprologpreset` logs all of these, at
10 Hz except `blend` and the axle diagnostics (5 Hz); the P/I/D term channels and gain base tables have no rate
[client: Resources/LogPresets/default.emuprologpreset].

CAN (EMU stream): 0x605 byte 6 "TC Torque reduction" %, FLAGS1 bit 5 "TC INTERVENTION" [pdf: guide p78]
[pdf: guide p79].

## 8. Base map observation

One of the 9 base map projects enables traction control: BMW S65B40 (saved by client 0.216) [maps: BMW S65B40]. Values
read with 261.5 scaling:

- Drive type Rear; all four wheels from source 1 = CAN stream (`eWheelSpeedSource`: 0=None, 1=CAN stream,
  2-5=Speed sensor 1-4) [enum: eWheelSpeedSource]; off switch not used.
- Differential limit 40.0 km/h, blend range 5.0 km/h.
- Slip targets are 2D: X `dbw/target` 0-100 %, Y undriven axle 0-40 km/h (differential, 2.0-14.0 km/h) and
  20-250 km/h (relative, 8.0-30.0 %); targets rise with DBW target. P gain Y axis is `dbw/target`, not throttle
  position.
- Torque reduction: cut type Only fuel, cut linear 0-100 % over 0-100 % request, ignition 0 to -55.0° reached at 80 %
  request and held, DBW correction all 0, "Don't wait for DBW".
- Custom corrections on user channels `swBrd_A3` (torque) and `swBrd_A2` (slip), switch board analog inputs by
  their names, -100 % to +150 %.
- PIDs: integral reset -5.00 km/h (differential) and -2.00 % (relative) against the default -1.50; I gain
  1.50-3.00 (differential) and 1.30-1.80 (relative) over RPM; P gain 1.00-1.50 and 0.60-0.80. Other activation
  values, integral limits and restore rate are at default.

## 9. Contradictions in the vendor files

- The help names `eCylinderCutType` for the cut type; the definition uses `eCylindersCutType`
  [help: tractionCtrl#torqueReduction/cylinderCutType].
- P gain table Y axis: the help group shows `dbw/target`; the help item and the definition show throttle 1 (`tps0` in
  help ids, which count from 0; `sensors/tps1` in projects and channels)
  [help: tractionCtrl#differential/pidPGainBase] [help: tractionCtrl#differential/pidPGain].
- Axle diagnostics: the help names `eSensorDiagnostics`, the definition `eAxleSpeedDiagnostics`
  [help: sensors#wheelSpeed/drivenAxle/diagnostics].
- The text of help id `torqueReduction/executionMethod` is a placeholder ("This is a variable").

## Flaws to look for

- `mode` = 1 with `driveType` wrong for the car: driven and undriven axles swapped, slip goes negative under
  power and the strategy never acts.
- `useTractionCtrlSwitch` = 1 with the off switch input floating or inverted: state -1 permanently.
- `undrivenAxleSpeedMin` above launch speed: no traction control in the first metres.
- `diffModeSpeedLimit` + `blendRange` far from where `targetDifferentialCalculated` meets the differential target:
  target jumps in the blend zone (section 3).
- All three reduction tables left at default 0: the PID requests reduction but nothing is cut or retarded. The log
  shows `torqueReduction` > 0 with `ignCorrection`, `cylinderCut`, `dbwCorrection` all 0.
- `dbwCorrection` used with "Wait for DBW" on a cable throttle car: the behaviour of the wait is not documented (section 5).
- `torqueRestoreRate` high: in the log, state 7 (Restore) is short and slip rises again right after each
  intervention (help: restore too fast lets the wheels lose grip again) [help: tractionCtrl#torqueRestoreRate].
- `trqRedCustomCorrection` axis on a knob channel whose value range does not cover the axis; or the correction at
  -100 % for the selected position, which (if the factor is 1 + correction, section 6) removes all torque
  reduction while state shows active.
- `pidIntegralResetThreshold` at 0: the integral resets as soon as slip is below target.
- One wheel sensor in error: axle diagnostics 2 is only a warning, and whether traction control then runs on the
  remaining wheel is not documented. Check `.../drivenAxle/diagnostics` and the per-wheel diagnostics
  (`eWheelSpeedDiagnostics`: -3 speed high, -2 error channel true, -1 general, 0 Unused, 1 OK)
  [enum: eWheelSpeedDiagnostics].
- Traction control and launch control both cutting after launch: `engine/cylinderCutSource` shows which one won.
