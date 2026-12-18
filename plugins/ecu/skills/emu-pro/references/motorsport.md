# EMU PRO: motorsport functions (launch, anti-lag, pit limiter, rolling launch, nitrous)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Common rules: scaling, switches, how strategies combine
- 2. Launch control
- 3. Anti-lag system (ALS)
- 4. Pit limiter
- 5. Rolling launch control
- 6. Nitrous
- 7. Gear cut, flat shift, blip and RPM matching (pointer)
- 8. Base maps and log presets
- 9. Contradictions in the vendor files
- Flaws to look for

All settings here are in scope `sport` of `project0_261_05.xml`, with help in `sport.xml`. Gear shift strategies live in
[gearshift.md](gearshift.md), traction control in [traction.md](traction.md), the rev limiter and the cut
priority list in [protection.md](protection.md), DBW in [dbw.md](dbw.md), boost in [boost.md](boost.md).

## 1. Common rules: scaling, switches, how strategies combine

- Project values are raw integers; shown value = raw / `divider`. A `divider="0.1"` means shown = raw x 10 (the
  delay settings below), `divider="0.5"` means raw x 2. All numbers here are already converted to shown units
  [def: sport/launchControl/recoveryDelay]. Array ids count from 1 in projects and channels (`sensors/tps1` =
  throttle 1), from 0 in help ids (`tps0`).
- Ignition terms come in two kinds. `°BTDC` tables are absolute angles that replace the ignition table: ALS
  `ignAngle`, launch `ignAngle/base` and the launch and ALS `exitIgnAngleMin` [def: sport/als/ignAngle].
  `°ADV` values are corrections added to the angle, negative = retard: pit limiter, rolling launch, nitrous, all
  PID outputs [def: sport/pitLimiter/ignAngleCorrectionBase]. The log confirms it: `ignition/angle/source`
  names Anti-lag (4) or Launch control (5) as the angle source, while Nitrous (4), Pit limiter (6) and Rolling launch Control (13) appear
  as bits of the correction source [enum: eIgnitionAngleSource] [enum: eIgnitionCorrectionSource].
- Cylinder cut tables are in % (raw / 2, 0-100%). The cut type list is `eCylindersCutType`: 0=Ignition and fuel,
  1=Only fuel, 2=Only ignition [enum: eCylindersCutType]. Where several strategies ask for a cut, the highest value
  wins and its name shows in `engine/cylinderCutSource` [help: engine#cylinderCutCandidates]. Source numbers:
  4=Pit limiter, 5=Launch control, 6=Anti-lag, 11=Rolling launch control [enum: eCylindersCutSource]; full list in
  [protection.md](protection.md).
- "Cylinders cut mode" `eFuelSparkCutMode`: 0=Percent, 1=Automatic [enum: eFuelSparkCutMode]. Automatic was added
  in firmware 230.5 for RPM limiter, launch control, rolling launch control and RPM matching [pdf: changelog p10].
  What Automatic does internally is not documented; it hides the base cut table and the cut rate settings
  [def: engine/rpmLimiter].
- Driver switches (latching type unless noted) in `switches`: `launchControlActivation`, `alsActivation`,
  `pitLimiterActivation`, `nitrousActivation`, `tractionControlOff`; rolling launch uses `rollingLCActivation`,
  `rollingLCTargetPlus`, `rollingLCTargetMinus` (voltage range type) [def: switches]. Each strategy also has a
  "Custom activation condition": a channel that must be non-zero (true) for the strategy to run
  [help: sport#launchControl/useCustomChannel].
- Every strategy has a signed `state` channel: negative = inactive or blocked with the reason, 0 = Disabled,
  positive = armed or active. One exception: nitrous -15 is "Armed - activation delay" [enum: eNitrousState]. Read
  the state first when a strategy did not act.
- The default DBW target limit tables limit the DBW target derived from accelerator translation; they do not
  raise it [help: sport#launchControl/dbwTarget].

## 2. Launch control

Holds engine speed at a target while the car is stationary or nearly so, with ignition override, cylinder cut and
DBW limit, plus its own boost target [help: sport#launchControl].

Activation (all must hold; shown defaults) [def: sport/launchControl]:

| Setting (id) | Default | Note |
| --- | --- | --- |
| Enable (`enable`) | 0 | |
| Use launch control switch (`useLCSwitch`) | 1 | Off = switch ignored, always ready [help: sport#launchControl/useLCSwitch] |
| Deactivate when clutch engaged (`deactivateWhenNoClutch`) | 1 | Checks `switches/clutchDisengaged` [help: sport#launchControl/deactivateWhenNoClutch] |
| Activation accelerator position (`activationAPS`) | 70.0 % | Must be above `deactivationAPS` |
| Deactivation accelerator position (`deactivationAPS`) | 50.0 % | Below this the strategy ends |
| Exhaust temperature max (`maxEgt`) | 800 °C | |
| Coolant temperature min / max (`minClt`, `maxClt`) | 60 / 130 °C | |
| Vehicle speed max (`maxVss`) | 5.0 km/h | Range 1.0-50.0 |
| RPM min (`minRPM`) | 2000 rpm | |
| Recovery delay (`recoveryDelay`) | 200 ms | Blocks re-activation after exit (raw 20, divider 0.1) |

RPM target: `rpmTarget/base` table, 1000-20000 rpm, default 3000, no default axis in the definition (the user
assigns one, e.g. a rotary switch) [def: sport/launchControl/rpmTarget/base]. Channel `rpmTarget` is the live target,
`rpmTarget/error` the difference used by the PIDs [help: sport#launchControl/rpmTarget/error]. The sign of this
error is not stated for launch control; rolling launch defines its error as RPM minus target
[help: sport#rollingLC/rpmTarget/error].

`rpmControlPidMode` (shown as "RPM control"), `eLaunchCtrlRpmControlPID`: 0=None, 1=Cylinders cut PID,
2=Ignition angle PID, 3=DBW target PID, 4=Ignition angle and cylinders cut PIDs, 5=Ignition angle and DBW target
PIDs, 6=Cylinders cut (automatic) [enum: eLaunchCtrlRpmControlPID]. In every mode the base tables act as
feed-forward and PID outputs are added to them [help: sport#launchControl/cylinderCut/pidOutputValue].

| Mode | PID process variable (setpoint 0) | Chain |
| --- | --- | --- |
| 1 | RPM target error -> cut PID | |
| 2 | RPM target error -> ignition PID | |
| 3 | RPM target error -> DBW PID | |
| 4 | RPM error -> ignition PID; ignition PID output -> cut PID | cut trims what ignition cannot |
| 5 | RPM error -> ignition PID; ignition PID output -> DBW PID | see section 9 |

[help: sport#launchControl/cylinderCut/Groupcylinderscutpid] [help: sport#launchControl/ignAngle/Groupignanglepid]
[help: sport#launchControl/dbwTarget/Groupdbwpid]

Torque means [def: sport/launchControl]:

- Cylinders cut: `cylinderCut/base` over the RPM target axis, default 30 %; `cylinderCut/type` default 2 (Only
  ignition). PID: P 0.050, I 0.070, D 0.005 (unit %/rpm in mode 1, %/° in mode 4), `pidOutMax` 70.0 %, integral
  and output rate max 300.0 %/s (0 = no rate limit) [help: sport#launchControl/cylinderCut/pidPGain]. Mode 6 hides
  the cut PID and the base table.
- Ignition angle: `ignAngle/enableControl` default 1; off = angle comes from the main ignition table and the channel
  reads 0.0 [help: sport#launchControl/ignAngle/enableControl]. `ignAngle/base` in °BTDC, -120 to +80, default
  -8.0 (8° after TDC). PID: P 0.700 °ADV/rpm, I 0.400 °ADV/(rpm*s), D 0.005, output -5.0 to +5.0 °ADV, rate max
  3000 °/s [def: sport/launchControl/ignAngle]. Off-switch for ignition control arrived in firmware 110.0
  [pdf: changelog p30]. State -12 "Blocked - wrong ignition control configuration" exists; its trigger is not
  documented [enum: eLaunchControlState].
- DBW target limit: `dbwTarget/base` default 40.0 % over the RPM target axis, a ceiling on the accelerator
  translation target; PID P 1.000, I 2.000, D 15.000, output -5.0 to +5.0 %, rate 3000 %/s
  [def: sport/launchControl/dbwTarget].
- Fuel: `fuelCorrection`, % (-50 to +200), X axis = `rpmTarget/error`, default axis -500 to +500 rpm
  [def: sport/launchControl/fuelCorrection].
- Boost build: `boost/targetType` `eBoostTargetType` 0=Manifold boost pressure, 1=Pre-throttle boost pressure,
  2=Turbospeed [enum: eBoostTargetType]; `pressureTargetBase` (kPa g, default 30.0, X = RPM) or
  `turbospeedTargetBase` (krpm, default 100.0) replaces the normal boost target while active
  [help: sport#launchControl/boost/pressureTargetBase]. Optional `overrideCtrlBase/controlBase`: wastegate
  feed-forward %, X `sensors/tps1`, Y launch RPM target, Z boost target pressure [def: sport/launchControl/boost].
  Boost override for launch and rolling launch arrived in 232.0 [pdf: changelog p7]. With `boost/mode` = 4
  (CO2 dome pressure target) only `pressureTargetBase` stays; target type, turbospeed table and override table are
  hidden [def: sport/launchControl/boost].
- VVT: `vvtTimingEnableIntakeOverride` / `...Exhaust...` with fixed targets in °ADV (-100 to +100), replacing the
  VVT map while active [help: sport#launchControl/vvtTimingEnableIntakeOverride].

Exit transition [def: sport/launchControl]: `exitIgnAngleMin` -5.0 °BTDC (the angle jumps to this first if launch ran
more retarded), `advIgnAngleRate` 3.00 °/rev, `retardIgnAngleRate` 1.00 °/rev (entry), `exitCylinderCutPercMax` 40 %
(cut drops to this at once), `cylinderCutRestoreRate` 1.00 %/rev [help: sport#launchControl/exitIgnAngleMin]
[help: sport#launchControl/exitCylinderCutPercMax].

State `sport/launchControl/state`, `eLaunchControlState`: -12=Blocked - wrong ignition control configuration;
-11=Inactive - blocked by rolling launch control; -10=Inactive - recovery delay; -9=Inactive - RPM below min;
-8=Inactive - vehicle speed above max; -7=Inactive - CLT above max; -6=Inactive - CLT below min; -5=Inactive - EGT
above max; -4=Inactive - APS below activation position; -3=Inactive - clutch released; -2=Inactive - launch control
switch off; -1=Inactive - custom channel false; 0=Disabled; 1=Active - no PID; 2=Active - Cylinders cut PID;
3=Active - Ignition angle PID; 4=Active - DBW target PID; 5=Active - Ignition angle and cylinders cut PIDs;
6=Active - Ignition angle and DBW target PIDs; 7=Active - Cylinders cut (automatic) [enum: eLaunchControlState].

Log: `sport/launchControl/cylinderCut`, `.../ignAngle`, `.../dbwTarget` and their `pidOutputValue` plus
diagnostic P/I/D terms (`freq="0"` in the definition, so not logged unless switched on) [def: sport/launchControl].
CAN: EMU stream FLAGS1 bit 2 "LC" = launch control active [pdf: guide p79].

## 3. Anti-lag system (ALS)

Keeps the turbo spinning on lift-off with heavy retard, cut, extra fuel and air through the throttle or a fresh-air
valve [help: sport#als]. Arming and activation use the accelerator pedal, not the throttle:

1. Arms when APS > `armingAboveAPS` (70.0 %) and RPM > `armingAboveRPM` (2000) [help: sport#als/armingAboveAPS].
2. Becomes active when APS falls below `activationBelowAPS` (20.0 %) while armed; this must be lower than the
   arming value [help: sport#als/activationBelowAPS].
3. Ends when APS > `activationBelowAPS` + `deactivationHysteresisAPS` (3.0 %), or when active time exceeds
   `maxDurationTime` (5.0 s, max 25.0) [help: sport#als/deactivationHysteresisAPS] [help: sport#als/maxDurationTime].

Other conditions [def: sport/als]: `useALSSwitch` 1 (switch off = state -10), custom channel, `maxEgt` 800 °C
(exceeding disables at once), `minClt` 80 / `maxClt` 130 °C, `minVss` 5.0 km/h.

While active [def: sport/als]:

| Element | Unit, default | Axes |
| --- | --- | --- |
| `dbwTarget` (override) | %, 15.0 | X RPM |
| `cylinderCut` | %, 50 | X RPM, Y APS |
| `cylinderCutType` | default 2 = Only ignition | |
| `ignAngle` (override) | °BTDC, -5.0, range -120 to +80 | X RPM, Y APS |
| `fuelCorrection` | %, 0, range -50 to +200 | X RPM |
| VVT intake/exhaust override | °ADV | |

The help states the trade-off: ignition cut sends fuel into the exhaust (stronger ALS, hotter); fuel cut is weaker
and cooler [help: sport#als/cylinderCutType]. The ALS DBW value overrides the DBW target (DBW target source 4 =
Anti-lag) [enum: eDbwTargetSource].

Boost during ALS: `boost/targetType`, `pressureTargetBase` (kPa g, 30.0) or `turbospeedTargetBase` (krpm, 100.0),
optional `overrideCtrlBase/controlBase` (X `sensors/tps1`, Y RPM, Z boost target pressure). The help says to change
the Z axis by hand to the turbospeed target when target type is Turbospeed
[help: sport#als/boost/overrideCtrlBase/controlBase].

Exhaust fresh air actuator `freshAir` (added in 101.0 [pdf: changelog p34]): PWM `output`, `freq` 20 Hz,
`dcBase` table (default 100 %, X `sensors/preThrottlePress` kPa, Y `sensors/turboshaftSpeedMax` krpm), clamped by
`dcMin` 0 % / `dcMax` 100 %; 0 % when inactive; stays on for `deactivationDelay` (250 ms) after exit
[help: sport#als/freshAir/dc] [def: sport/als/freshAir].

Exit transition: `exitIgnAngleMin` -5.0 °BTDC, `advIgnAngleRate` 3.00 °/rev, `retardIgnAngleRate` 3.00 °/rev,
`exitCylinderCutPercMax` 40 %, `cylinderCutRestoreRate` 5.00 %/rev [def: sport/als].

State `sport/als/state`, `eALSState`: -11=Inactive - blocked by rolling launch control; -10=Inactive - ALS switch
off; -9=Inactive - custom channel false; -8=Inactive - below min vehicle speed; -7=Inactive - above max CLT;
-6=Inactive - below min CLT; -5=Inactive - above max EGT; -4=Inactive - exceeded max duration time; -3=Inactive -
above disarming APS; -2=Inactive - below arming RPM; -1=Inactive - below arming APS; 0=Disabled; 1=Armed; 2=Active
[enum: eALSState]. CAN FLAGS1 bit 1 "ALS" [pdf: guide p79].

Overrun interaction: firmware 261.1 fixed Overrun activating on ALS exit by the ALS button even with Overrun off
(bug since 230.5) [pdf: changelog p4]. Projects on 230.5-261.0 firmware can show this.

## 4. Pit limiter

Speed control on `pitLimiter/speedLimitError` = vehicle speed - limit (positive = too fast)
[help: sport#pitLimiter]. Three tools in order of use: DBW target limit (main), ignition correction (fast trim),
cylinder cut (last resort) [help: sport#pitLimiter].

Activation [def: sport/pitLimiter]: `enable` 0, `usePitLimiterSwitch` 1, custom channel,
`minSpeedErrorToActivate` -6 km/h (range -20 to +20): read by the error definition, no activation while
speed < limit + this value; the help's own sentence reads the other way (section 9);
`maxSpeedErrorToActivate` 25 km/h: no activation while speed > limit + this value (added in 115.0)
[help: sport#pitLimiter/minSpeedErrorToActivate] [help: sport#pitLimiter/maxSpeedErrorToActivate]
[pdf: changelog p26].

Target: `speedLimit` 60 km/h (10-250); or `variableSpeedLimit` with `variableSpeedLimitChannel` (km/h, e.g. a
rotary or CAN value) [help: sport#pitLimiter/variableSpeedLimit]. Undefined channel gives state -3.

| Table | Unit, default | Axes (default) |
| --- | --- | --- |
| `dbwTargetLimit` | %, 5.0 | X error (-5.0 -2.0 0 2.0 3.0 5.0 km/h), Y `sensors/gear` (1 2 3) |
| `ignAngleCorrectionBase` | °ADV, 0, range -120 to 0 | X error (-1.0 0 2.0 3.0 5.0 km/h) |
| `cylinderCutBase` | %, 0 | X error, Y gear |

Rates: `ignAngleCorrRateMax` 3.00 °/rev, `cylinderCutRateMax` 3.00 %/rev; `cylinderCutType` default 0 = Ignition
and fuel [def: sport/pitLimiter]. The help asks that, with the default X channel, the first X breakpoint equals
`minSpeedErrorToActivate` [help: sport#pitLimiter/dbwTargetLimit]; the definition defaults (-5.0 and -1.0 km/h
against -6 km/h) do not follow this. Axis breakpoints are stored in the axis channel's raw units (error divider 10)
[def: sport/pitLimiter/speedLimitError].

State `ePitLimiterState`: -3=Inactive - variable speed limit undefined; -2=Inactive - custom channel false;
-1=Inactive - pit limiter switch inactive; 0=Disabled; 1=Armed - speed low; 2=Armed - speed high; 3=Active
[enum: ePitLimiterState]. Output channels `ignAngleCorrection`, `cylinderCut` (base after rate limit). CAN: 0x605
byte 7 "PIT Limiter Cylinders cut", FLAGS1 bit 6 [pdf: guide p78] [pdf: guide p79].

## 5. Rolling launch control

Holds vehicle speed or RPM while the `rollingLCActivation` switch is held, for flying starts; the target moves by
a step on `rollingLCTargetPlus` / `rollingLCTargetMinus` [help: sport#rollingLC]. The help does not say plainly
how the first target is chosen; its wording ("sustain the set vehicle speed or RPM upon pressing") suggests the
value at the moment of pressing. Test: log `rollingLC/rpmTarget` against `rpm` at switch press. New in 110.0
[pdf: changelog p30].

Activation [def: sport/rollingLC]: no "use switch" option (the switch is required); custom channel; `maxEgt`
800 °C; `minClt` 80 / `maxClt` 130 °C; `minVss` 20 km/h (0 disables the check, for RPM mode without a speed
sensor [help: sport#rollingLC/minVss]); `minRPM` 2000 / `maxRPM` 6000; `recoveryDelay` 200 ms.

Settings [def: sport/rollingLC] [enum: eRollingLcControlType] [enum: eRollingLCTargetControlPID]:

- `controlType`: 0=Vehicle speed, 1=RPM. Steps `targetVssChangeStep` 2 km/h, `targetRPMChangeStep` 50 rpm.
- `targetControlPidMode` ("Target control"): 0=Cylinders cut (PID moves the cut; ignition correction fixed at
  its base table), 1=Ignition angle (PID moves the correction; cut fixed at its base)
  [help: sport#rollingLC/targetControlPidMode].
- `cylindersCutMode` 0=Percent, 1=Automatic: only with RPM control and cut PID; Automatic hides the PID and the
  cut transition [def: sport/rollingLC].
- `cylinderCut/base` 30 %, `cylinderCut/type` default 2 (Only ignition). `cylinderCut` = base + PID output in cut
  mode [help: sport#rollingLC/cylinderCut/base].
- `ignAngleCorrection/base` °ADV, -5.0 (range -80 to 0); rate max advance 5.00 / retard 1.00 °/rev.
- `dbwTargetLimit` 40.0 % (a ceiling: full pedal gives at most this) [help: sport#rollingLC/dbwTargetLimit].
- Boost (same layout as launch), `fuelCorrection` %.
- PID gain sets by mode: cut and km/h: P 10.000 %/(km/h), I 4.000; ignition and km/h: P 1.000 °ADV/(km/h), I 0.400;
  cut and RPM: P 10.000 %/rpm, I 4.000; ignition and RPM: P 1.000 °ADV/rpm, I 0.400; all D 0. Output limits
  -30.0 to +70.0 (% or °ADV), rate 300.0 per s [def: sport/rollingLC].
- Error channels: `rpmTarget/error` = RPM - target; `vehicleSpeedTarget/error` = vehicle speed - target
  [help: sport#rollingLC/vehicleSpeedTarget/error].
- Exit: `exitIgnAngleCorrMin` -10.0 °ADV, `exitCylinderCutPercMax` 20 %, `cylinderCutRestoreRate` 10.00 %/rev.

Rolling launch blocks launch control (state -11) and ALS (state -11) [enum: eLaunchControlState] [enum: eALSState].
State `eRollingLCState`: -8=Inactive - out of RPM range; -7=Inactive - recovery delay; -6=Inactive - vehicle speed
below min; -5=Inactive - CLT above max; -4=Inactive - CLT below min; -3=Inactive - EGT above max; -2=Inactive -
rolling launch control switch off; -1=Inactive - custom channel false; 0=Disabled; 1=Active - Cylinders cut PID;
2=Active - Ignition angle PID; 3=Active - Cylinders cut (automatic) [enum: eRollingLCState].

## 6. Nitrous

One jet output with on/off or PWM control, fuel by mass-flow adder and/or volume %, ignition correction, delays and
ramps, bottle heater [help: sport#nitrous].

Activation [def: sport/nitrous]: `useNitroSwitch` 1 (off = switch treated as always on
[help: sport#nitrous/useNitroSwitch]); custom channel; `rpmMin` 3000 / `rpmMax` 8000 with `rpmHysteresis` 200;
`activationAPS` 80.0 % / `deactivationAPS` 70.0 %; `useMapActivationParams` 0 with `activationMAPmin` 90.0 kPa,
`deactivationMAPmax` 160.0 kPa, `activationMAPHysteresis` 20.0 kPa (since 115.0 [pdf: changelog p26]);
`vssMin` 5.0 km/h; `cltMin` 60 / `cltMax` 130 °C; `gearMin` `eMinimalGear` 0=None, 1=First ... 10=Tenth
[enum: eMinimalGear]; `gearShiftDelay` 100 ms after `drivetrain/gearbox/state` shows a shift
[help: sport#nitrous/gearShiftDelay]; `activationDelay` 0 s (state -15 while waiting); `reActivationDelay` 0.5 s.

Jet [def: sport/nitrous]: `jetCtrlType` `eOutputType` 0=On/Off, 1=PWM [enum: eOutputType]; `jetOutput`
(`ePwmCanOutputIdx`, PWM or CAN outputs), `invertJetOutput`; PWM only: `jetDcBase` over
`timerFromActivation` (ms, counts to 65000 and holds [help: sport#nitrous/timerFromActivation]), default 0 % at
0 ms to 100 % at 500 ms; `jetDcFreq` 20 Hz. No output assigned = state -13.

Corrections [def: sport/nitrous]:

- Fuel delays: `correctionsActivationDelay` / `correctionsDeactivationDelay` 250 ms each (transport time to the
  cylinders and purge) [help: sport#nitrous/correctionsActivationDelay].
- `fuelMassFlowAdder/base` g/s over RPM, for dry kits; `compensation` % (X `bottleHeater/pressureError` kPa,
  Y `jetDc` %); ramps 2.00 (g/s)/rev [help: sport#nitrous/fuelMassFlowAdder].
- `fuelVolumeCorrection/base` % (-100 to +200) X efficiency load, Y RPM; `compensation` % (-100 to 0); ramps
  5.0 %/rev. Negative fuel correction allowed since 110.0 [pdf: changelog p30].
- `useLambdaTargetLimit` with `maxLambdaTarget` 0.850: the lambda target for fueling, STFT and LTFT is not
  allowed leaner than this [help: sport#nitrous/useLambdaTargetLimit/maxLambdaTarget].
- `ignitionCorrection/base` °ADV (-120 to +20), X efficiency load, Y RPM; own delays 250 ms; ramps
  3.00 °/rev [def: sport/nitrous/ignitionCorrection].
- The compensation tables take bottle pressure error from the bottle heater; without the heater the X axis must
  be changed by hand [help: sport#nitrous/fuelVolumeCorrection/compensation].

Bottle heater [def: sport/nitrous/bottleHeater]: `output`, `invertOutput`, `targetBottlePressure` 6500 kPa,
`pressureHysteresis` 100 kPa: heater on below target - hysteresis, off at target
[help: sport#nitrous/bottleHeater/targetBottlePressure]. Sensor `sensors/nitrousBottlePress`.

State `eNitrousState`: -15=Armed - activation delay; -14=Inactive - Re-activation delay; -13=Blocked - jet output
not configured; -12=Inactive - above manifold pressure max; -11=Inactive - below manifold pressure min;
-10=Inactive - gear shift; -9=Inactive - below min gear; -8=Inactive - above max coolant temperature;
-7=Inactive - below min coolant temperature; -6=Inactive - below min vehicle speed; -5=Inactive - below
activation accelerator position; -4=Inactive - above max RPM; -3=Inactive - below min RPM; -2=Inactive - custom
condition false; -1=Inactive - activation switch inactive; 0=Disabled; 1=Active [enum: eNitrousState]. Fuel
correction source bits 11 Nitrous, 12 Nitrous adder; lambda target correction bit 1 Nitrous limit
[enum: eFuelCorrectionSource] [enum: eLambdaTargetCorrectionSource]. CAN OUTFLAGS4 bit 4 [pdf: guide p80].

## 7. Gear cut, flat shift, blip and RPM matching (pointer)

There is no gear-cut function in `sport`. Up-shift torque cut, blip, down-shift RPM matching and post-shift cut
belong to `drivetrain/gearbox`: see [gearshift.md](gearshift.md). In logs they appear as cylinder cut sources
2=Gear shift and 1=Down-shift RPM matching and ignition correction bits 8 and 9 [enum: eCylindersCutSource]
[enum: eIgnitionCorrectionSource]. CAN FLAGS1 bit 0 "GEARCUT" [pdf: guide p79].

## 8. Base maps and log presets

Across the 9 project files in the 7 shipped base maps (Camaro and Corvette hold an LT1 and an LT4 project each),
ALS, pit limiter, rolling launch and nitrous are off in all 9; launch control is on only in BMW S54B32
[maps: BMW S54B32]. The S54 launch (observation, saved by client 0.216, read with 261.5 scaling): mode 2
(Ignition angle PID), RPM target 4000-5750 rpm in 250 rpm steps over positions 0-7 of the user channel
`c_csb_rotary3` (a rotary, by its name), cut base 45-37 % Only fuel, ignition base -5.0 to +5.0 °BTDC,
APS on 30 % / off 20 %, max speed 7.0 km/h, min RPM 3500, exit advance 20.00 °/rev [maps: BMW S54B32].

Log preset `default.emuprologpreset` logs every sport state, cut channel and PID output value, mostly at 10 Hz, but
not the PID P/I/D terms (rate empty); `sequential_gearbox.emuprologpreset` logs only the pit limiter and launch
control channels (ALS, rolling launch and nitrous entries have no rate)
[client: Resources/LogPresets/default.emuprologpreset]
[client: Resources/LogPresets/sequential_gearbox.emuprologpreset].

## 9. Contradictions in the vendor files

- The help names enum `eCylinderCutType` for ALS, pit limiter and launch; the definition uses `eCylindersCutType`
  (0 Ignition and fuel, 1 Only fuel, 2 Only ignition); `eCylinderCutType` last exists in `project0_100.xml`. The help
  also names `eLaunchCtrlRpmControlMode`; the definition uses `eLaunchCtrlRpmControlPID`, whose numbers are not in
  display order (6 = Cylinders cut (automatic) is listed second) [help: sport#als/cylinderCutType]
  [def: sport/als/cylinderCutType] [enum: eLaunchCtrlRpmControlPID].
- Pit limiter `minSpeedErrorToActivate`: the help text says no activation below "speed limit minus" this value,
  which with the negative default (-6) would read limit + 6 km/h; the error definition (speed - limit) and the
  help's axis advice (first X breakpoint = this value) give limit - 6 km/h. Unsettled until a log shows it:
  `pitLimiter/state` 1 "Armed - speed low" against `speedLimitError`. The speed limiter has the same conflict
  ([drivetrain.md](drivetrain.md) section 10)
  [help: sport#pitLimiter/minSpeedErrorToActivate] [help: sport#pitLimiter/dbwTargetLimit].
- Launch mode 5 (Ignition angle and DBW target PIDs): the help says the DBW PID output also feeds a cylinder cut
  PID [help: sport#launchControl/dbwTarget/Groupdbwpid]; the definition hides the cut PID group in mode 5
  [def: sport/launchControl/cylinderCut].
- Names differ between help and definition; the client and a project show the definition text: "Deactivate when clutch switch inactive" (help) versus "Deactivate when
  clutch engaged" (definition); ALS "Max exhaust temperature", "Max duration time", "Min exit const angle" (help)
  versus "Exhaust temperature max", "Duration time max", "Exit angle min" (definition).
- Launch `ignAngle/pidOutMaxRate`: the help describes it as the integral rate limit, same text as `pidIntegralMaxRate`
  [help: sport#launchControl/ignAngle/pidOutMaxRate].

## Flaws to look for

- Launch enabled with `useLCSwitch` = 1 but no source on `switches/launchControlActivation`: state stays -2.
- Launch `deactivationAPS` >= `activationAPS`, or ALS `activationBelowAPS` >= `armingAboveAPS`: the help
  requires the opposite order (sections 2, 3).
- `deactivateWhenNoClutch` = 1 without a configured clutch switch: launch is likely held at state -3 "clutch
  released" [assumed]; the log state settles it.
- Launch `ignAngle/base` or ALS `ignAngle` written as a retard correction (e.g. -15 meaning "15° less") although
  the unit is absolute °BTDC (section 1).
- Launch `rpmTarget/base` left at 3000 rpm with no axis, or below `minRPM`.
- `maxVss` left at 5.0 km/h: launch ends as soon as the car rolls, and ignition and cut snap through the exit
  transition.
- ALS on with `maxDurationTime` near its 25.0 s maximum, or `maxEgt` above the range the EGT sensors can read.
  How the EGT condition behaves with no EGT sensor configured is not documented; check `sensors/egtMax` in the log.
- ALS `freshAir/output` assigned but `dcMax` 0, or `deactivationDelay` 0 with a slow valve.
- Pit limiter with `variableSpeedLimit` = 1 and no channel: state -3. First X breakpoint of the pit tables not
  equal to `minSpeedErrorToActivate` (section 4).
- Pit limiter `dbwTargetLimit` left at 5.0 % on a DBW car: the car may not reach pit speed; on a cable throttle
  only ignition and cut act.
- Nitrous `jetCtrlType` PWM with `jetDcBase` all 0: the jet never opens although state = 1.
- Nitrous `ignitionCorrection/activationDelay` or a slow `activationRate`: the jet opens when the state turns
  active, the retard only after its own delay and ramp (section 6). Compare `nitrous/ignitionCorrection` with
  `nitrous/state` in the log.
- Nitrous compensation tables used without the bottle heater and with the default X axis (section 6).
- Rolling launch and launch both enabled: rolling launch blocks launch (state -11) while its switch is held.
- Any sport strategy active in a log while `engine/cylinderCutSource` shows a different source: another
  strategy asked for more cut and won (section 1).
