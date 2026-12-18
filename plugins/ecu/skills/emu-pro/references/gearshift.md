# EMU PRO: gear shift, blip and RPM matching

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Gearbox type and what each type shows
- 2. Inputs the strategy reads
- 3. State machine and log channels
- 4. Activation, rejection, limp, rearm
- 5. Gearbox load direction and torque-based corrections
- 6. Up-shift stages
- 7. Down-shift stages and post-shift cylinder cut
- 8. Torque reduction means
- 9. Blip
- 10. Down-shift RPM matching
- 11. Neutral, first and reverse selection, recentering, shift system pump
- 12. H-pattern manual (flat shift and blip)
- 13. Shiftec
- 14. DSG and GM 8L (CAN-controlled), TCU channels, parking lock
- 15. Base map observations
- 16. Source conflicts and gaps
- 17. Flaws to look for

Gear sensor, speeds, clutch, automatic, selector, torque estimation: [drivetrain.md](drivetrain.md). Sport functions:
[motorsport.md](motorsport.md). Cut sources: [protection.md](protection.md). Also [dbw.md](dbw.md),
[traction.md](traction.md), [can.md](can.md), [log-channels.md](log-channels.md). Values are displayed (raw /
divider; divider 0.5 means raw x 2); ids are under `drivetrain/gearbox/` unless written in full.

## 1. Gearbox type and what each type shows

`type` (Type), eGearboxType: 0=None; 1=Sequential manual lever; 2=Sequential paddle-shift; 3=DSG; 4=Shiftec;
5=H-pattern manual; 6=Automatic planetary; 7=GM 8L. Default 0 [def: drivetrain/gearbox/type] [enum: eGearboxType].

What the definition shows per type (control rules; type 0 hides blip and torque reduction) [def: drivetrain/gearbox]:

| Type | Groups shown |
| --- | --- |
| 1 Sequential manual lever | State, gear change source, strategy activation (incl. reject if clutch), gear target, up/down stages without pre-load and without actuator duty tables, rearm time |
| 2 Sequential paddle-shift | All of type 1 plus actuator outputs, pre-actuator pressure min, limp, pre-load stages, actuator duty tables, gears layout, neutral/first/reverse selection, recenter, shift system pump |
| 3 DSG | CAN bus, DSG configuration, TCU channels, parking lock, control mode (section 14) |
| 4 Shiftec | CAN bus, Shiftec frames, state, activation, shift system pump, blip base table, timeouts, post-shift cylinder cut (section 13) |
| 5 H-pattern manual | State, gear change source, activation, gear target, manual activation methods and tables (section 12) |
| 6 Automatic planetary | Model, automatic scope, torque converter, gear ratios: see [drivetrain.md](drivetrain.md) |
| 7 GM 8L | CAN bus, TCU channels, CAN-controlled state, virtual accelerator pedal, manual recovery/timeout/blip tables |

Gearbox load detection and the torque-based corrections (section 5) are shown only for types 1 and 2
[def: drivetrain/gearbox/gearboxLoadDetectMethod]. `canBus` (CAN bus), eCanBus 0=CAN 1; 1=CAN 2, default 1, shown
for DSG, Shiftec and GM 8L [def: drivetrain/gearbox/canBus] [enum: eCanBus].

## 2. Inputs the strategy reads

- Gear: the strategy works on `sensors/gear/gearPos` (the decoded gear, not the voltage), so in-gear voltages and
  tolerances decide whether a shift is seen [help: drivetrain#gearbox/Groupgearshift]. Setup in
  [drivetrain.md](drivetrain.md) section 1.
- Manual lever: the state leaves Idle only on a change of `sensors/gearLeverLoadCell` [help: drivetrain#gearbox/state].
  On a paddle-shift box a load-cell request runs the shift like a manual lever, without a pre-load stage and without
  firing the actuator [help: drivetrain#gearbox/Groupgearshift] [pdf: changelog p37].
- Load cell `sensors/gearLeverLoadCell`: value eGearChangeRequest -1=Down; 0=None; 1=Up [enum: eGearChangeRequest].
  Source eSensorSourceBasic, allowed 0..7: 0=None; 1=Analog input; 2=Custom voltage channel; 3=Custom value channel;
  4=Vehicle specific CAN Stream. "Shift up activation voltage" table (x `engine/efficiencyLoad`, default 3.50 V),
  "Shift down activation voltage" table (x `sensors/brakePressAvg`, default 1.50 V), Hysteresis 0.20 V, valid
  0.10 to 4.90 V, Invert direction (default off) [def: sensors/gearLeverLoadCell] [enum: eSensorSourceBasic].
- Paddles `switches/paddleShiftUp` (definition name "Up shift " with a trailing space) and `switches/paddleShiftDown`;
  requests `switches/neutralSelectRequest` ("Neutral request") and `switches/reverseSelectRequest` ("Reverse
  request"). Source eNoAnalogSensorSwitchSource: 0=None; 1=Input; 2=Custom channel; 3=Vehicle specific CAN Stream;
  5=CAN I/O [def: switches/paddleShiftUp] [enum: eNoAnalogSensorSwitchSource].
- Pressures: `sensors/gearShiftStorageTankPressure` and `sensors/gearShiftActuatorPressure` (definition name "Gear
  shift pre-actuator pressure"), gauge pressure types [def: sensors/gearShiftActuatorPressure]. Clutch switch:
  [drivetrain.md](drivetrain.md) section 4.
- `feedbackType`, definition name "Shift finished feedback", eGearShiftFeedback: 0=Gear position sensor; 1=Source
  disengage; 2=Only timeout; no default attribute; types 1 and 2 only [def: drivetrain/gearbox/feedbackType]
  [enum: eGearShiftFeedback]. No help text; a "Source disengage" state bug was fixed in 98.2 [pdf: changelog p41].

## 3. State machine and log channels

`state` (State), eGearboxState: negative = Blocked (configuration error) or Rejected (temporary), 0 = Idle, positive
= a shift in progress [help: drivetrain#gearbox/state] [enum: eGearboxState]. Exact names:

- -52=Blocked - Shiftec communication timeout; -51=Blocked - torque estimation strategy disabled; -50..-44 =
  "Blocked - duplicated '<X>' switch input" with X in order: Reverse select button, Neutral select button, Paddle
  shift up, Paddle shift down, Clutch disengaged, Reverse gear engaged, Neutral gear engaged; -43=Blocked - DownShift
  actuator not configured; -42=Blocked - UpShift actuator not configured; -41=Blocked - cable blipper not configured;
  -40=Blocked - DBW not configured
- -39..-34 "First rejected - ", -33..-28 "Reverse rejected - ", -27..-22 "Neutral rejected - ", each in order: low
  actuator pressure, clutch engaged, max RPM exceeded, high vehicle speed, unknown gear, wrong gear
- -21..-12 "UpShift rejected - ": low actuator pressure, negative gearbox load, clutch disengaged, active custom
  channel false, highest possible gear, neutral gear, reverse gear, unknown gear, low RPM, low vehicle speed
- -11..-1 "DownShift rejected - ": low actuator pressure, positive gearbox load, clutch disengaged, active custom
  channel false, max RPM exceeded, lowest possible gear, neutral gear, reverse gear, unknown gear, low RPM, low
  vehicle speed; 0=Idle
- 1..6 "DownShift: limp - " and 18..23 "UpShift: limp - ", each: low actuator pressure, clutch disengaged, active
  custom channel false, unknown gear, low RPM, low vehicle speed
- 7=DownShift - negative torque: pre-load; 8=DownShift - positive torque: pre-load; 9=DownShift - negative torque:
  pre-shift; 10=DownShift - positive torque: pre-shift; 11=DownShift - positive torque: pre-shift, extra time;
  12=DownShift: shift; 13=DownShift: post-shift (cylinders cut); 14=DownShift: post-shift (cylinders cut recovery);
  15=DownShift: post-shift; 16=DownShift: recovery; 17=DownShift: rearm
- 24=UpShift - positive torque: pre-load; 25=UpShift - negative torque: pre-load; 26=UpShift - positive torque:
  pre-shift; 27=UpShift - negative torque: pre-shift; 28=UpShift - negative torque: pre-shift, extra time;
  29=UpShift: shift; 30=UpShift: post-shift; 31=UpShift: recovery; 32=UpShift: rearm
- 33=Neutral selection: request hold; 34=Neutral selection: active; 35=Neutral selection: active pulse on;
  36=Neutral selection: active pulse off; 37=Neutral selection: rearm; 38=Reverse selection: request hold;
  39=Reverse selection: active; 40=Reverse selection: rearm; 41=First selection: request hold; 42=First selection:
  active; 43=First selection: rearm
- 44=Shiftec - blip; 45=Shiftec - blip: post-shift; 46=Shiftec - blip: recovery; 47=Shiftec - blip: rearm;
  48=Shiftec - torque reduction; 49=Shiftec - torque reduction: recovery; 50=Shiftec - torque reduction: rearm
- 51=Manual - DownShift: pre-delay; 52=Manual - DownShift: blip; 53=Manual - DownShfit: blip post-delay;
  54=Manual - DownShfit: rearm; 55=Manual - UpShift: pre-delay; 56=Manual - UpShift: torque reduction; 57=Manual -
  UpShfit: torque reduction post-delay; 58=Manual - UpShfit: recovery; 59=Manual - UpShfit: rearm (vendor spelling)
- 60=DownShift: recenter delay; 61=DownShift: recenter active; 62=UpShift: recenter delay; 63=UpShift: recenter
  active; 64/65, 66/67, 68/69 = the same delay/active pair for Neutral selection, Reverse selection, First selection

Other channels: `stateTimer` (Timer, ms); `gearTarget` (Target, eGear -3=Unknown; -2=Park; -1=Reverse; 0=Neutral;
1=First .. 10=Tenth); `gearChangeSource`, bitfield eGearChangeSource 0=Load cell: up; 1=Load cell: down; 2=Paddle: up;
3=Paddle: down; 4=Gearbox: up; 5=Gearbox: down; 6=Manual: up; 7=Manual: down; `stateCANGearbox` for DSG Standard and
GM 8L (section 14) [def: drivetrain/gearbox/stateTimer] [enum: eGear] [enum: eGearChangeSource].

Logging: help asks for the state at 100 Hz or more, best 250-500 Hz [help: drivetrain#gearbox/state]; definition
default 10 Hz [def: drivetrain/gearbox/state]. Preset `sequential_gearbox`: state, `torqueReduction`, `rpmMatchingState`,
cut source, gear position and voltage 500 Hz; gear, paddles 250 Hz; valve duties, `stateTimer`, load cell voltage
10 Hz; clutch 5 Hz [client: Resources/LogPresets/sequential_gearbox.emuprologpreset].

## 4. Activation, rejection, limp, rearm

Group "Strategy activation" [def: drivetrain/gearbox/stageMinRpm]:

| Id (name) | Default, range | Rejects with |
| --- | --- | --- |
| `stageMinRpm` (RPM min) | 1000 rpm, 0..20000 | -13, -2 |
| `stageMinVss` (Vehicle speed min) | 5 km/h, 0..320 | -12, -1 |
| `stageRejectGearUnknown` (Reject if gear unknown) | on | -14, -3 |
| `stageRejectIfClutch` (Reject if clutch switch active) | off; types 1, 2, 4 | -19, -9 |
| `stagePreActuatorPressureMin` (Pre-actuator pressure min) | 550 kPa, 10..3000; paddle only | -21, -11 |

Custom conditions: `upUseCustomChannel` and `downUseCustomChannel` (default off) enable `upCustomActivationChannel` /
`downCustomActivationChannel` (default channel "one"); on paddle-shift also `upCustomLimpActivationChannel` /
`downCustomLimpActivationChannel` [def: drivetrain/gearbox/upUseCustomChannel]. A false channel gives -18/-8.
A custom limp channel is ignored when the condition is not used [pdf: changelog p15].

Limp (paddle-shift only): `limpRpmMax` 2500 rpm, `limpLoadMax` (Efficiency load max) 30 %, `limpActuatorPressureMin`
400 kPa; `upLimpPulseDurationMs` / `downLimpPulseDurationMs` 500 ms (50..2000) at `upLimpDC` / `downLimpDC` 50 %
(1..100) [def: drivetrain/gearbox/limpRpmMax]. Limp reasons: states 1..6, 18..23. How the RPM and load maxima gate
a limp shift is not documented.

`rearmTimeMs` (Rearm time) 200 ms, 50..2000, types 1, 2, 4, 5, 7, DSG Standard [def: drivetrain/gearbox/rearmTimeMs].

## 5. Gearbox load direction and torque-based corrections

`gearboxLoadDetectMethod`, eGearboxLoadDetectionMethod: 0=None; 1=TPS threshold; 2=Torque estimation; no default
attribute [def: drivetrain/gearbox/gearboxLoadDetectMethod] [enum: eGearboxLoadDetectionMethod]. Positive torque =
engine driving, negative = engine braking. Up-shift positive uses torque reduction, up-shift negative uses a blip to
release the dog; down-shift positive uses torque reduction instead of a blip, down-shift negative uses a blip
[help: drivetrain#gearbox/Groupupshift] [help: drivetrain#gearbox/Groupdownshift].

- TPS threshold: `negPosTrqTPSThreshold`, x `engine/rpm`, default 10.0 % at 2000 and 12.0 % at 8000 rpm; TPS above the
  table = positive [help: drivetrain#gearbox/negPosTrqTPSThreshold] [def: drivetrain/gearbox/negPosTrqTPSThreshold].
- `upDisableNegativeLoadShift` and `downDisablePositiveLoadShift` (default off) refuse those shifts (-20, -10); both are
  hidden with method None. With None the negative-torque up-shift groups and positive-torque down-shift groups are
  hidden too [def: drivetrain/gearbox/upDisableNegativeLoadShift].
- Torque estimation (method 2) enables `useBlipLevelCorrection` / `blipLevelCorrection` and `useTrqRedCorrection` /
  `trqRedCorrection`; paddle-shift also `useActuatorDCCorrection` with `upShiftActuatorDCCorrection` and
  `downShiftActuatorDCCorrection`. All -100..0 %, x `drivetrain/torqueEstimation/engineTorque`, default -50/0/50 Nm
  giving 0/-90.0/0 % [def: drivetrain/gearbox/useBlipLevelCorrection]. How the correction is applied (multiplier or
  adder) is not documented. Torque estimation setup: [drivetrain.md](drivetrain.md) section 8.

## 6. Up-shift stages

All tables are 1D over `sensors/gear` (bins 1..8) unless rebinned; help text for most is a placeholder
[def: drivetrain/gearbox/upPreLoadTime].

| Stage | Id (name) | Unit, range | Default |
| --- | --- | --- | --- |
| Pre-load (paddle only) | `upPreLoadActuatorDC` (Actuator PWM duty cycle); `upPreLoadTime` (Duration time) | %, 0..100; ms, 0..1000 | 0; 100 |
| Pre-load (paddle only) | `upPreLoadTrqRed` (Torque reduction, positive); `upPreLoadBlipLevel` (Blip level, negative) | %; %, -100..100 | 80.0; 0 |
| Pre-shift | `upPreShiftActuatorDC` (paddle only); `upPreShiftTimeOut` (Timeout) | %; ms, 0..1000 | 0; 20 |
| Pre-shift, positive | `upPreShiftTrqRed`; `upPreShiftToShiftTorqueRamp` | %; %/s, 0..50000 | 80.0; 0 |
| Pre-shift, negative | `upPreShiftBlipLevel`; `upPreShiftExtraStageTime` | %; ms | 0; 20 |
| Shift | `upShiftActuatorDC`, paddle only; `upShiftTimeOut` | %; ms, 2..1000 | 0; 20 |
| Shift | `upShiftTrqRed`; `upShiftToPostShiftTorqueRamp` | %; %/s | 80.0; 0 |
| Post-shift | `upPostShiftActuatorDC`; `upPostShiftTime` (Duration time); `upPostShiftTrqRed` | %; ms; % | 0; 20; 80.0 |
| After | `upTorqueRecoveryRamp` (Torque recovery ramp) | %/s | 0 |

The extra stage time is added to the pre-shift timeout for negative torque [help: drivetrain#gearbox/upPreShiftExtraStageTime].
The whole Pre-load group (both directions) is shown for paddle-shift only [def: drivetrain/gearbox/upPreLoadTime]. Help
images give the order Idle, pre-load (paddle only), pre-shift, shift, post-shift, recovery, rearm, Idle for both
directions [help: drivetrain#gearbox/Groupgearshift]. Which event ends pre-shift and shift before their timeouts is
not documented; the gear sensor help defines "leaving" a gear (voltage exits its band) and "engaged" (voltage inside
the target band narrowed by the engage factor) [help: sensors#gear/gearPos/toleranceEngageFactor], and that these
end the stages with feedback 0 is [assumed]. What a ramp of 0 %/s does (instant or never) is not documented.

## 7. Down-shift stages and post-shift cylinder cut

`downMaxRPM` (Max RPM), x gear, default 4000, refuses the down-shift above it (-7)
[help: drivetrain#gearbox/downMaxRPM]; the definition gives its unit as "%" [def: drivetrain/gearbox/downMaxRPM].

| Stage | Id | Unit | Default |
| --- | --- | --- | --- |
| Pre-load (paddle only) | `downPreLoadActuatorDC`; `downPreLoadTime` | %; ms | 0; 100 |
| Pre-load (paddle only) | `downPreLoadBlipLevel` (negative); `downPreLoadTrqRed` (positive) | %, 0..100 | 0; 80.0 |
| Pre-shift | `downPreShiftTimeOut`; `downPreShiftActuatorDC` | ms; % | 100; 0 |
| Pre-shift | `downPreShiftBlipLevel` (negative); `downPreShiftTrqRed`, `downPreShiftExtraStageTime` (positive) | %; %; ms | 0; 80.0; 20 |
| Shift | `downShiftBlipLevel`; `downShiftTimeOut` (2..1000); `downShiftActuatorDC` | %; ms; % | 0; 100; 0 |
| Post-shift | `downPostShiftBlipLevel`; `downPostShiftTime`; `downPostShiftActuatorDC` | %; ms; % | 0; 100; 0 |

Blip tables need `blipMethod` not None [def: drivetrain/gearbox/downShiftBlipLevel]; the extra stage time covers
the longer positive-torque reduction [help: drivetrain#gearbox/downPreShiftExtraStageTime].

Post-shift cylinder cut (since 99.0 [pdf: changelog p40]): channel `downPostShiftCylinderCut` (Cylinders cut, %);
activation `downPostShiftMinRpm` 1000 rpm (0..5000) and `downPostShiftMaxAps` 10.0 % (0..100); `downPostShiftCylinderCutBase`
(Base, no axis in the definition, default 0 %); `downPostShiftCylinderCutType` eCylindersCutType 0=Ignition and fuel;
1=Only fuel; 2=Only ignition, default 0; `downPostShiftCylinderCutRestoreRate` 15.00 %/rev (0..100)
[def: drivetrain/gearbox/downPostShiftCylinderCut] [enum: eCylindersCutType]. States 13 and 14.

The gear shift is cylinder cut source 2=Gear shift and RPM matching is 1=Down-shift RPM matching in
`engine/cylinderCutSource` (eCylindersCutSource); `engine/cylinderCutCandidates` has bits 1=Gear shift and
0=Down-shift RPM matching [enum: eCylindersCutSource] [enum: eCylindersCutCandidates]. Full list:
[protection.md](protection.md).

## 8. Torque reduction means

`torqueReduction` is a struct (eTorqueReduction) also used by traction control [def: drivetrain/gearbox/torqueReduction]:

| Id (name) | Unit, range | Default |
| --- | --- | --- |
| `ignCorrection` (Ignition correction), 11 cells, x = value | °ADV, -120..0 (negative = retard) | all 0 |
| `cylinderCut` (Cylinders cut), x = value | %, 0..100 | all 0 |
| `cylinderCutType` (Cylinders cut type), eCylindersCutType | 0/1/2 as above | 0 |
| `dbwCorrection` (DBW target correction), x = requested value | %, -100..0 | all 0 |
| `executionMethod` (Ignition retard/cut timing), eTorqueReductRetardCutTiming 0=Wait for DBW; 1=Don't wait for DBW | | 1 |
| `dbwThreshold` (DBW difference threshold), shown with method 0 | %, 1.0..25.0 | 5.0 |

[enum: eTorqueReductRetardCutTiming]. Channels: value `^` and `requestedValue` (%); Diagnostic override `debugEnable`
/ `debugReductionVal` (%). The stage tables of sections 6 and 7 are percentages of requested reduction;
that they feed `requestedValue` is [assumed] from names (confirm by logging `torqueReduction/requestedValue` against
the stage table). With the default all-zero tables a request produces no retard, cut or throttle closing. What the
DBW threshold compares is not documented. Traction control's own instance: [traction.md](traction.md).

## 9. Blip

- `blipMethod` (Method), eBlipMethod: 0=None; 1=DBW throttle; 2=Cable blipper; default 1 [def: drivetrain/gearbox/blipMethod]
  [enum: eBlipMethod]. Cable blipper: `cableBlipperOutput` (ePwmCanOutputIdx) and `cableBlipperPwmFreq` 500 Hz
  (20..2000). Missing hardware gives -41 or -40.
- Channel `blipLevel` (definition name "Blip", help "Level", %) sets the DBW target during the blip
  [help: drivetrain#gearbox/blipLevel]. Since 101.0 the DBW target is untouched when the method is not DBW
  [pdf: changelog p35].
- `blipLevelIsDbwTargetMin` (default off) treats the blip level as a minimum DBW target; shown for DBW throttle except
  GM 8L and DSG Standard [def: drivetrain/gearbox/blipLevelIsDbwTargetMin] [pdf: changelog p47].
- "Strategy transition ignition ramping": `ignAngleAdvanceRate`, `ignAngleRetardRate` 12.0 °/rev (0..100)
  [def: drivetrain/gearbox/ignAngleAdvanceRate]. Idle control is blocked during a gear-shift blip [pdf: changelog p47];
  cruise control is suspended ([drivetrain.md](drivetrain.md) section 10).
- Up-shift blip tables accept -100..100 %, down-shift ones 0..100 % [def: drivetrain/gearbox/upPreShiftBlipLevel];
  the meaning of a negative blip is not documented. DBW setup: [dbw.md](dbw.md).

## 10. Down-shift RPM matching

Group "RPM matching" under Down shift (help item `gearbox/Activation` marked EXPERIMENTAL belongs to section 13).

| Id (name) | Unit, range | Default |
| --- | --- | --- |
| `rpmMatchingEnable` (Enable) | bool | off |
| `rpmMatchingMinRpm` (Minimum RPM) | rpm, 0..5000 | 1000 |
| `rpmMatchingMaxAps` (Max accelerator position) | %, 0..100 | 3.0 |
| `rpmMatchingMinRpmError` (Min RPM target error; help "Min rpm error") | rpm, -1500..750 | -500 |
| `rpmMatchingTargetSource` (Source), eRpmMatchingTargetSource 0=Gear ratio; 1=Offset table; 2=DSG CAN Stream; 3=Custom channel | | no default attribute |
| `rpmMatchingTargetOffset` (Offset, source 1; no axis) / `rpmMatchingTargetCustomChannel` (source 3) | rpm | 1000 |
| `rpmMatchingIgnCorrectionBase` (Base), x `rpmMatchingRpmTargetError` -500..500 rpm | °ADV, -120..0 | 0 |
| `rpmMatchingCylinderCutMode` (Mode), eFuelSparkCutMode 0=Percent; 1=Automatic | | 0 |
| `rpmMatchingCylinderCutBase` (Base, mode 0 only), x target error | %, 0..100 | 0 |
| `rpmMatchingCylinderCutType` (Type), eCylindersCutType | | 2=Only ignition |

Restore rates: `rpmMatchingIgnAngleRestoreRate` 3.00 °/rev (0..300), `rpmMatchingCylinderCutRestoreRate` 15.00 %/rev
(mode 0 only) [def: drivetrain/gearbox/rpmMatchingEnable] [enum: eRpmMatchingTargetSource] [enum: eFuelSparkCutMode]. Channels:
`rpmMatchingRpmTarget`, `rpmMatchingRpmTargetError` (rpm), `rpmMatchingIgnCorrection`, `rpmMatchingCylinderCut`,
`rpmMatchingState`, eRpmMatchingState: -7=Rejected - incorrect RPM target from gearbox; -6=Rejected - unknown gear;
-5=Rejected - wrong gear; -4=Rejected - above max APS; -3=Rejected - below min RPM; -2=Rejected - driven axle speed
zero; -1=Rejected - driven axle speed error; 0=Disabled; 1=Idle; 2=Armed; 3=Active; 4=Restore
[enum: eRpmMatchingState]. The driven-axle reject states suggest the Gear ratio target uses
`sensors/wheelSpeed/drivenAxle` [assumed]. No source gives the sign of this error (the rev limiter's help sign is
itself contradicted, [protection.md](protection.md) section 3). The S65 map puts the largest cut and retard at +50 rpm
and none at -500 rpm, which fits error = RPM minus target [maps: BMW S65B40]; confirm by logging
`rpmMatchingRpmTargetError` with `engine/rpm` and `rpmMatchingRpmTarget` through one down-shift.
Custom target channel and Automatic cut mode came in 23x betas [pdf: changelog p7] [pdf: changelog p10].

## 11. Neutral, first and reverse selection, recentering, shift system pump

Paddle-shift only. `gearsLayout` (Gears layout), eGearsLayout: 0=R-N-1; 1=1-N-2; 2=R-1-N-2; no default attribute
[def: drivetrain/gearbox/gearsLayout] [enum: eGearsLayout].

- Neutral `neutralSelRequestMethod`, eNeutralRequestMethod: 0=N switch; 1=N switch with paddle; 2=Hold paddle;
  4=Hold N switch; 5=Hold N switch with paddle.
- First `firstSelRequestMethod`, eFirstGearRequestMethod: 0=Paddle up; 1=N switch with paddle up; 2=Hold paddle up;
  3=Hold N switch with paddle up. Pulse `firstSelPulseTimeMs` 500 ms at `firstSelDC` 50 %.
- Reverse `reverseSelRequestMethod`, eReverseRequestMethod: 0=R switch; 1=R switch with paddle down; 2=Hold paddle
  down; 3=Hold R switch; 4=Hold R switch with paddle down; 5=N switch with paddle down; 6=Hold N switch; 7=Hold N
  switch with paddle down. Pulse `reverseSelPulseTimeMs` 500 ms at `reverseSelDC` 50 %.
- Each: request hold time 1.0 s (0.1..5.0, shown for methods >= 2), max RPM 2500, "Reject if clutch switch inactive"
  on; neutral and first also max vehicle speed 10 km/h (0..125); reverse has no speed setting.

[def: drivetrain/gearbox/neutralSelRequestMethod] [enum: eNeutralRequestMethod] [enum: eFirstGearRequestMethod]
[enum: eReverseRequestMethod]. Neutral valve: layout 0 uses `neutralSelRN1DC` 50 % (5..200 per the definition) for
`neutralSelPulseTimeMs` 500 ms. Layouts 1 and 2 (neutral between gears) pulse repeatedly with
`neutralSel1NRPulseOffTimeMs` 500 ms (20..30000) between pulses, `neutralSelPulseMode` eNeutralSelPulseMode
0=DC ramp; 1=Pulse length ramp. DC ramp: pulse time, start 10 %, step 5 %, stop 90 %. Pulse length ramp: start 50 ms,
step 10 ms, stop 500 ms, at `neutralSel1NRPwmDC` 100 % [def: drivetrain/gearbox/neutralSelPulseMode]
[help: drivetrain#gearbox/Groupneutralselection]. Which valve fires for each selection is not documented beyond
the recenter help's "if the down-shift valve is used". 1-N-2 neutral and its overshoot stop were fixed in 232.0
[pdf: changelog p7].

Recentering (paddle-shift, `recenterActuatorEnable`, default off): after a down-shift (and first, neutral, reverse
selections on the down valve) an opposite pulse fires on the up valve after `recenterAfterDownDelayMs`, for
`recenterAfterDownPulseTimeMs`, at `recenterAfterDownDC`; the up-shift set `recenterAfterUp*` mirrors it. Delays and
durations 0..500 ms default 0, duty 100 % default [def: drivetrain/gearbox/recenterAfterDownDC]
[help: drivetrain#gearbox/Afterdown-shift]. Per the help, too high a duty can engage the next gear.

Shift system pump, paddle-shift and Shiftec: `shiftPumpOutput` (eStandardCanOutputIdx); activation group shown once an output is set:
`shiftPumpMinRpm` 2500 rpm, `shiftPumpDisableWhenCranking` off, `shiftPumpTargetPressure` 800 kPa (10..3000),
`shiftPumpPressureHysteresis` 20 kPa, optional custom channel [def: drivetrain/gearbox/shiftPumpOutput]. State
eShiftSystemPumpState: -4=Blocked - custom channel false; -3=Blocked - pressure sensor error; -2=Blocked - low RPM;
-1=Blocked - cranking; 0=Disabled; 1=Armed; 2=Active [enum: eShiftSystemPumpState]. Which pressure sensor it reads
is not documented (storage tank pressure is the likely one, [assumed]).

## 12. H-pattern manual (flat shift and blip)

Type 5, since 98.0 ("Torque reduction (Flat shift) and blip with RPM matching") [pdf: changelog p41].

- Up: `upManualGearboxActivationMethod` eUpShiftManualGearboxActivationMethod 0=Clutch switch active + APS threshold;
  1=Clutch switch active + APS threshold + custom condition; 2=Custom condition. `upManualApsMin` 20.0 % (methods 0, 1);
  `upManualCustomRequestChannel` (methods 1, 2); `upManualPreDelay`, `upManualPostDelay` 10 ms (0..500, no axis);
  `upManualTrqRed` 80.0 % per gear; `upManualTrqRedRecoveryRamp` 3000 %/s; `upManualTimeOut` 1000 ms (10..5000)
  [def: drivetrain/gearbox/upManualGearboxActivationMethod] [enum: eUpShiftManualGearboxActivationMethod].
- Down: `downManualGearboxActivationMethod` eDownShiftManualGearboxActivationMethod 0=Clutch switch active + Brake
  switch active; 1=Clutch switch active + APS threshold; 2=Clutch switch active + Brake switch active + custom
  condition; 3=Clutch switch active + APS threshold + custom condition; 4=Custom condition. `downManualApsMax` 2.0 %
  (0..25, methods 1, 3); custom channel (methods 2..4); pre/post delays 10 ms; `downManualBlipLevel` 100 % (no axis);
  `downManualTimeOut` 1000 ms (10..2500) [enum: eDownShiftManualGearboxActivationMethod].
- States 51..59. RPM matching (section 10) also applies.

## 13. Shiftec

Type 4, Shiftec GCU support since 92.5 [pdf: changelog p45]. Frames (radix 16 in the client, range 0x40..0x7DF),
word index eShiftecWordIdx 0=W1 (Bytes 1-2); 1=W2 (Bytes 3-4); 2=W3 (Bytes 5-6); 3=W4 (Bytes 7-8)
[def: drivetrain/gearbox/shiftec] [enum: eShiftecWordIdx].

| Channel | Unit | Frame ID default | Word default |
| --- | --- | --- | --- |
| `requestedTorqueAbsolute` (Requested torque (Torque out)) | Nm, 0.1 | 0x760 | W2 |
| `torqueDriver` (Torque driver) | Nm, 0.1 | 0x780 | W3 |
| `gear` (Gear), eGear | | 0x770 | W3 |

The link uses Torque Driver, not Torque Actual, since 101.0 [pdf: changelog p35]. Shiftec-only settings:
`blipLevelBase` (x requested torque Nm, y rpm; default 8 to 20 %), `blipTimeout` 1000 ms (0..5000),
`torqueReductionTimeout` 1000 ms, `torqueReductionRecoveryRamp` %/s per gear (default 0), and the EXPERIMENTAL
post-shift cut `blipPostShiftCylinderCut`: duration 1000 ms, min RPM 1000, max APS 10.0 %, Base per gear (0 %),
Type default 2=Only ignition, restore rate 15.00 %/rev [def: drivetrain/gearbox/blipLevelBase]
[help: drivetrain#gearbox/blipPostShiftCylinderCut] [pdf: changelog p41]. States 44..50 and -52.

## 14. DSG and GM 8L (CAN-controlled), TCU channels, parking lock

- `dsgControlMode` (Control mode), eDsgControlMode 1=Standard; 0=Multi-stage; default 1. Multi-stage shows the
  section 6/7 stage groups with `upPreShiftOverrideTrqRedReqDsg`, `upShiftOverrideTrqRedReqDsg`,
  `upPostShiftOverrideTrqRedReqDsg` ("Override gearbox torque reduction request"); each stage's torque reduction
  table appears only when its override is on. Standard shows `stateCANGearbox` and the manual recovery, timeout and
  blip tables [def: drivetrain/gearbox/dsgControlMode] [enum: eDsgControlMode]. The changelog calls one of them "DSG
  alternative control" without saying which [pdf: changelog p10].
- `stateCANGearbox`, eGearboxCANControlledState: 0=Idle; 1=Torque reduction; 2=Torque reduction: recovery;
  3=Torque reduction: rearm; 4=Blip; 7=Blip: rearm [enum: eGearboxCANControlledState]. With it:
  `torqueReductionRateMax` 2000 %/s (0..20000), `upManualTrqRedRecoveryRamp`, `upManualTimeOut`, `downManualBlipLevel`,
  `downManualTimeOut` [def: drivetrain/gearbox/torqueReductionRateMax].
- `dsgConfig`: `dsgModel` eDsgModel 0=Custom coding PQ35; 14=Custom coding MQB; 1=DQ500; 2=DQ250 VW Golf 5 R32;
  3=DQ250 VW Golf 5 GTI; 4=DQ250 VW Golf 6 GTI; 5=DQ250 VW Golf 6R; 6=DQ250 VW Golf 6R UK; 7=DQ250 Seat Leon;
  8=DQ250 Seat Leon Cupra; 9=DQ250 Skoda Octavia; 10=DQ250 Audi TT; 11=DQ250 Audi S3 8P; 12=DQ250 VW Polo WRC;
  13=DQ250 Seat Leon Cupra III; default 0 [enum: eDsgModel]. Custom codings show CAN version (default 54), engine
  code (51), gearbox code (11). `maxTorqueRPM` 3500 rpm and the Emulation group (ABS, Steering position sensor,
  Airbag, Gateway, Paddles, Gear selector; VW PQ35 only per help) are hidden for Seat Leon Cupra III and MQB
  [def: drivetrain/gearbox/dsgConfig] [help: drivetrain#gearbox/dsgConfig/Dsgemulation]. `useDsgEngineTourque`
  (vendor spelling) default on.
- `tcu` (TCU channels, DSG and GM 8L): `maxTorqueReduction` 100 %, `useGearboxIdleRPMTarget` on; channels
  `diagnosticFlags` (bitfield eDsgDiagnosticFlags: 0=Shift active; 1=Shift up; 2=Shift down; 3=Torque reduction
  request; 4=Clutch engaged; 5=Clutch error; 6=Fault; 7=Launch control; 9=ESP off; 10=Shift denied; 11=Blip request;
  12=Blip not ready - Sta_Getr), requested torque max/min (% and Nm), `nextGear`, `gearRatio` (km/h/1000rpm),
  `gearSelectorPosition`, torque losses, `blipSyncTime` (ms), ESP requested torque, `blipRpmTarget`,
  `idleRpmTarget` [def: drivetrain/gearbox/tcu] [enum: eDsgDiagnosticFlags]. GM 8L: `virtualApsActive` /
  `virtualAps` (x `sensors/aps`, default 1:1, new in 261.5 [pdf: changelog p1]) sends a remapped pedal to the TCU
  [help: drivetrain#gearbox/virtualApsActive].
- Parking lock (DSG only): DC motor on `parkLockHBridgeOutput` (eHbridgeOutputIdx 0=None; 51..54=H-bridge 1..4,
  4 on PRO-16 only), `parkLockInvertDirection`, locked and released feedback channels (analog inputs need a custom
  function), `parkLockOutputActiveTimeout` 1.0 s (0.1..5.0; help: about three times the travel time). State
  eGearboxParkLockState: -9=Blocked - released feedback channel not assigned; -8=Blocked - locked feedback channel
  not assigned; -7=Blocked - output active timeout reached when locking; -6=Blocked - output active timeout reached
  when releasing; -5=Blocked - released and lock feedback channels active; -4=Blocked - brake not pressed;
  -3=Blocked - gear selector error; -2=Blocked - vehicle speed diagnostic error; -1=Blocked - vehicle speed non-zero;
  0=Unused; 1=Released; 2=Releasing; 3=Locking into park; 4=Locked in park [def: drivetrain/gearbox/parkLockHBridgeOutput]
  [help: drivetrain#gearbox/Parkinglockgroup] [enum: eGearboxParkLockState]. Park safety condition: see
  [drivetrain.md](drivetrain.md) section 7. Torque values for the TCU come from torque estimation
  ([drivetrain.md](drivetrain.md) section 8).

## 15. Base map observations

Observations of what ECUMaster shipped, not recommendations. Both BMW maps are project version 0.216.

- BMW S54B32 (type 1 Sequential manual lever) [maps: BMW S54B32]: gear source 1=Gear position sensor on Analog 14 with
  in-gear voltages and tolerances equal to the definition defaults; load cell and clutch switch source None, so as
  shipped the strategy cannot leave Idle (section 2); blip DBW; load detection None; RPM matching off. Reduction
  maps: retard 0 to -40.0° and cut 0 to 100 % over 10..100 % reduction, DBW correction to -20 % from 60 %, Only
  fuel. Up: reduction 100 % in gears 1-3, 80 % above; timeouts 30/100 ms; ramps 1500, recovery 2000 %/s. Down:
  max RPM 7500, blip 30/20 % pre-shift, 100 % shift, 20/15 % post-shift; post-shift cut base 50 %, Only fuel.
- BMW S65B40 (type 2 Sequential paddle-shift) [maps: BMW S65B40]: valves on Auxiliary 11 (up) and Auxiliary 12 (down)
  at 500 Hz; load detection TPS threshold with a gear x RPM table (5.0..12.0 %); negative-load up-shift disabled;
  all actuator duty tables rebinned on user channel `f_airPressureOK` (0 % at 0, 100 % at 1); reduction maps retard
  to -55.0° by 60 % with cut from 50 % to 100 %, no DBW correction; up timeouts 190 to 150 ms at 100 % reduction,
  pre-shift to shift ramp 50000 %/s; down max RPM 6200 (2nd) to 7130 (6th); down blip tables rebinned to gear x
  `rpmMatchingRpmTarget` (pre-shift 32-38 %, shift 5-16 %, post-shift 0-1 %); RPM matching on, max APS 12.0 %,
  target source Gear ratio; neutral 5, first 3, reverse 7 with 0.5 s hold; rearm 220 ms; clutch switch on custom
  channel "zero"; load cell on Analog 8 (up 4.10 V, down 0.75 V).
- Camaro and Corvette maps ship `Transmission_Manual_v1.0.emupropart` (type 5, blip level is DBW target min on,
  manual reduction and blip 0 %, RPM matching off) and `Transmission_Automatic8_v1.2.emupropart` (type 7 GM 8L,
  virtual pedal on) [maps: Camaro Gen6 LT1 LT4] [maps: Corvette C7 LT1 LT4].

## 16. Source conflicts and gaps

- The help names the cut type enum eCylinderCutType; the definition uses eCylindersCutType for every gearbox cut type
  [help: drivetrain#gearbox/torqueReduction/cylinderCutType]. `downMaxRPM` has unit "%" in the definition.
- Help names differ from the definition; the client and a project show the definition text: help "Up-shift valve
  output" = "Up-shift actuator output", "Strategy success feedback" = "Shift finished feedback", "Reject if gear
  uknown" = "Reject if gear unknown", "Requeust method" = "Request method", "Level" = "Blip", load cell "Shift up/down
  reference voltage" = "Shift up/down activation voltage". Help "Stage" under Down shift has time-out text.
- The up-shift blip table rule is misspelled `<cotrnol>` (effect not documented); state -30 "Reverse rejected - high
  vehicle speed" exists without a reverse speed setting.
- Both shipped log presets (project version 0.225) use 13 `drivetrain/gearbox/dsg/...` ids and
  `trigger/primary/unexpectedMissingTeeth`; in 261.5 these are `drivetrain/gearbox/tcu/...` and
  `trigger/syncLostCount` [client: Resources/LogPresets/sequential_gearbox.emuprologpreset].
- The Software Guide has no gearbox chapter; stage order is only in help images (`Resources/Help/Content/Images/drivetrain`).

## 17. Flaws to look for

- Type 1 with `sensors/gearLeverLoadCell/source` = 0: the manual-lever strategy cannot leave Idle (section 2).
- In-gear voltages left at definition defaults (raw 400, 900, 1400 ... 3900): gear decoding, and so every shift
  decision, runs on uncalibrated bands; state stuck at -14/-3 or wrong stage ends.
- `torqueReduction` tables all zero while stage tables request 80 %: no retard, cut or DBW closing.
- Load detection None with up-shift blip tables tuned: negative-torque groups are hidden, likely unused [assumed].
- Torque corrections on with the default -90 % at 0 Nm: blip and reduction cut hard near zero torque [assumed].
- Valve outputs None (paddle): -42/-43. Duplicate switch inputs: -44..-50. DBW blip without DBW: -40.
- `downMaxRPM` left at 4000 on a high-revving engine: down-shifts refused (-7).
- Post-shift cut base left at 0 while `downPostShiftMinRpm` and max APS are set: cut never acts.
- RPM matching on with Gear ratio source and no valid driven-axle speed: `rpmMatchingState` -2/-1.
- Neutral layout 1 or 2 with DC-ramp stop below the duty that moves the drum: state 35/36 loops. Recenter duty
  100 % with a long pulse: can engage the next gear.
- Gear state at 10 Hz: stage timing unreadable; log state, gear voltage, valve duty at 250-500 Hz. Preset `dsg/` ids:
  TCU channels not logged (section 16).
