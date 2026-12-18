# EMU PRO: variable valve timing (VVT)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Strategies and cam count
- 2. Cam position measurement
- 3. Units, sign and the zero position
- 4. Activation and target tables
- 5. Actuator: solenoid types, outputs, frequency
- 6. PID and hold duty
- 7. VVT Tuner and the calibration procedure
- 8. Switched VVT (VTEC, AVS)
- 9. Errors and diagnostics
- 10. Base map observations
- 11. Channels to watch
- 12. Flaws to look for

Primary and secondary trigger setup: [trigger.md](trigger.md). Launch and anti-lag cam overrides:
[motorsport.md](motorsport.md). Input and output pins: [pinouts.md](pinouts.md), [hardware.md](hardware.md).

Raw versus displayed: displayed = raw / `divider`. Defaults below are displayed values. Array ids: the
definition has `vvt/timing/intakeCam` and `exhaustCam` (2 items each); help ids count from 0 (`intakeCam0`),
channel ids from 1 (`vvt/timing/intakeCam1/position` = camshaft 1); a project stores the cams as `<item>`s of
`<arrayVariable id="intakeCam">` in order [def: vvt/timing/intakeCam] [help: vvt#timing/intakeCam0] [maps: BMW B58TU].

## 1. Strategies and cam count

- Two strategies: `vvt/timing` for continuous phasing and `vvt/switched` for discrete positions such as VTEC
  [help: vvt#timing, vvt#switched] [pdf: howto-vvt p2].
- `Intake camshafts count` and `Exhaust camshafts count` [enum: eVvtTimingCamsCount]: 0 None (VVT off),
  1 Single, 2 Dual (two banks) [def: vvt/timing/intakeCamsCount] [pdf: howto-vvt p4]. So up to 4 cams:
  2 intake + 2 exhaust. The hardware manual gives "Up to 4 channels, auto-calibration" for EMU PRO
  [pdf: manual p5]; the definition sets no lower limit for PRO-8.
- Cam sensor inputs: Digital 2 to 8 on both models, Digital 9 and 10 on PRO-16 only
  [enum: eDigitalInputIndex]. The help says "Digital inputs 2-10 can be selected"
  [help: vvt#timing/intakeCam0/position/sensorInput].
- All intake cams share one target table and all exhaust cams another [help: vvt#timing/intakePosTarget/base].

## 2. Cam position measurement

Per cam, `vvt/timing/<intakeCam|exhaustCam>/position` [def: vvt/timing/intakeCam/position]:

| Setting (id) | Range | Default | Notes |
| --- | --- | --- | --- |
| Sensor input (`sensorInput`) | Digital 2 to 10 | None | |
| Signal edge (`signalEdge`) | 0 Falling, 1 Rising [enum: eEdge] | Falling | |
| Filter (`filter`) | 0 to 90% | 0 | weight of the previous value |
| Primary trigger start tooth (`primaryTriggerStartTooth`) | -119 to 119 | 0 | negative = advance, positive = retard |
| Teeth count (`teethCount`) | 1 to 15 | 15 | |
| Moving average (`useMovingAverage`) | on/off | off | averages over Teeth count teeth |
| Initial teeth angles, Tooth 1 to 15 (`initialToothAngles`) | -720.0 to 720.0 °cycle | 10.0 | angle of each tooth at the zero position |

- Position is computed from the cam wheel relative to the primary trigger, at every cam tooth
  [pdf: howto-vvt p2] [help: vvt#timing/intakeCam0/position/Initialanglesgroup]. A working, synced primary
  trigger is therefore required; see [trigger.md](trigger.md).
- Sensor type (Hall or VR), pull-up/pull-down and filter are set on the digital input. Hall uses a fixed 2.5 V
  threshold; VR takes its threshold from `Trigger / Setup / camshaftsVrThreshold`. Pull-down is recommended for
  VR, pull-up for Hall [help: vvt#timing/intakeCam0/position/sensorInput] [pdf: howto-vvt p4].
- Signal edge: pick the edge that gives evenly spaced edges, even when the secondary trigger uses the other edge
  of the same wheel [pdf: howto-vvt p3].
- Primary trigger start tooth: the crank tooth from which cam teeth are counted for one cycle. If a cam tooth
  crosses the sync tooth (for example the missing tooth of an N-1 wheel), choose the nearest tooth with margin,
  negative to move in advance, positive in retard; missing teeth cannot be chosen
  [help: vvt#timing/intakeCam0/position/primaryTriggerStartTooth] [pdf: howto-vvt p3].
- Filter: weighted average, previous value x Filter + new raw value x (100% - Filter)
  [help: vvt#timing/intakeCam0/position/filter].
- Moving average: leave it off while configuring, since it hides wrong tooth angles or start tooth; turn it on
  afterwards if needed [pdf: howto-vvt p3] [help: vvt#timing/intakeCam0/position/useMovingAverage].

## 3. Units, sign and the zero position

- Position and target are in °ADV for intake and exhaust alike: positive = advance, negative = retard
  [pdf: howto-vvt p2] [def: vvt/timing/intakePosTarget]. Intake cams usually advance and exhaust cams retard
  from their base position; the VVT Tuner assumes exactly that [pdf: howto-vvt p2] [help: vvt#vvt]. So exhaust
  targets are normally negative.
- Position channel gauge range ±720°ADV; target table range -100.0 to 100.0°ADV [def: vvt/timing/intakeCam/position]
  [def: vvt/timing/intakePosTarget/base].
- Crank or cam degrees: the sources do not say. Initial teeth angles are in °cycle (a 720° engine cycle),
  which suggests crank degrees. Test: compare the measured range at full phaser travel with the OEM phaser
  range in crank degrees.
- Zero: position and target are angles "starting with the neutral position value", i.e. relative to the base
  (rest) position [help: vvt#timing/intakePosTarget, vvt#timing/intakeCam0/position]. The zero is defined by
  the Initial teeth angles, which the VVT Tuner calculates; there is no separate offset setting
  [def: vvt/timing/intakeCam/position/initialToothAngles] [pdf: howto-vvt p7]. How the tuner chooses the zero relative
  to the lock pin is not documented; check that the reading is near 0 with the cam at rest after a tuner run.
- Control direction [enum: eVvtTimingControlDir]: 0 Normal (more duty, position angle increases), 1 Inverted
  (more duty, position angle decreases); the tuner can set it [help: vvt#timing/intakeCam0/solenoid/ctrlDirection].

## 4. Activation and target tables

`vvt/timing` activation (shared by all cams) [def: vvt/timing/engRpmMin] [help: vvt#timing/Activationgroup]:

| Setting (id) | Range | Default |
| --- | --- | --- |
| Engine RPM min / hysteresis | 0 to 20000 rpm | 600 / 200 |
| Engine coolant temperature min / hysteresis | -40 to 120 °C / 0 to 50 | 50 / 5 |
| Engine oil temperature min / hysteresis | -40 to 200 °C / 0 to 50 | 20 / 5 |
| Engine runtime min | 0 to 25.5 s | 5.0 |

- The oil temperature range was extended in 261.1 [pdf: changelog p3].
- Target source channels `intakePosTarget/source`, `exhaustPosTarget/source` [enum: eCamPositionTargetSource]:
  -4 Below min RPM, -3 Below min oil temperature, -2 Below min CLT, -1 Runtime lockout, 0 Position target
  base table, 1 Anti-lag, 2 Launch control [help: vvt#timing/intakePosTarget/source]. What the solenoid does
  while locked out (duty 0, or hold) is not documented; log `solenoid/dutyCycle` in a lockout state to see.
- Base tables `vvt/timing/intakePosTarget/base`, `exhaustPosTarget/base`: °ADV, default 4 x 4, X
  `engine/efficiencyLoad`, Y `engine/rpm` [def: vvt/timing/intakePosTarget/base]. Final target channels:
  `vvt/timing/intakePosTarget`, `exhaustPosTarget`.
- Overrides: anti-lag and launch control have `Enable intake override` / `Enable exhaust override` with a fixed
  position target (°ADV, -100.0 to 100.0) [def: sport/als/vvtTimingIntakePosTargetOverride]
  [def: sport/launchControl/vvtTimingEnableIntakeOverride]. See [motorsport.md](motorsport.md).

## 5. Actuator: solenoid types, outputs, frequency

`Actuator / Type` [enum: eVvtTimingActuatorType]; 0 Single solenoid (one solenoid moves the cam both ways,
most systems), 1 Dual solenoid (separate solenoids per direction, for example BMW VANOS) [def: vvt/timing/intakeCam/actuatorType]
[help: vvt#timing/intakeCam0/actuatorType].

| Type | Output settings | Duty range |
| --- | --- | --- |
| Single solenoid | Output [enum: ePwmOutputIdx]: auxiliary, injector or H-bridge B | 0 to 100%, Duty cycle min default 10, max 80 |
| Dual, Active state Low side (GND) | Output and Output 2 (both `ePwmOutputIdx`) | -100 to 100%, min default -80 |
| Dual, Active state High side (12V) | one full H-bridge [enum: eHbridgeOutputIdx] | -100 to 100% |

[def: vvt/timing/intakeCam/solenoid/dutyCycleMin] [def: vvt/timing/intakeCam/solenoid/dutyCycleMinDual]
[enum: eActiveState] [pdf: howto-vvt p5, p9]

- Dual solenoid wiring sense: Output moves the cam away from the base position, Output 2 towards it; on an
  H-bridge, positive duty moves away from base. The tuner can detect reversed wiring, but takes longer
  [pdf: howto-vvt p4].
- Frequency 10 to 2000 Hz, default 200 [def: vvt/timing/intakeCam/solenoid/frequency]. Too low or too high a
  frequency gives a noisy position [pdf: howto-vvt p10].
- Duty range must allow quick movement both ways; some systems (Ford Coyote) need a minimum duty before the
  phaser moves at all [pdf: howto-vvt p3]. Keep min near 0 and max near 100 unless there is a reason
  [pdf: howto-vvt p9].
- Duty cycle deadband (dual only, 0 to 100%, default 0): duty band that does not move the cam
  [help: vvt#timing/intakeCam0/solenoid/dutyCycleDeadband]; added for dual solenoid VANOS in 217.0
  [pdf: changelog p19].
- Control deadband 0 to 10.0°, default 0.5°: position error that causes no duty change
  [help: vvt#timing/intakeCam0/solenoid/ctrlDeadband] [def: vvt/timing/intakeCam/solenoid/ctrlDeadband].

## 6. PID and hold duty

| Item (id) | Unit, range | Default |
| --- | --- | --- |
| Steady state duty cycle (`steadyStateDC`, single only) | %, 0 to 100.0 | 0 |
| Proportional gain | %/°, 0 to 30.000 | 0 |
| Integral gain | %/(°·s), 0 to 60.000 | 0 |
| Derivative gain | %/(°/s), 0 to 30.000 | 0 |
| Integral limit (absolute) | %, 0 to 100.0 | 30.0 |

[def: vvt/timing/intakeCam/solenoid/pidProportionalGain] [def: vvt/timing/intakeCam/solenoid/steadyStateDC]

- Steady state duty is the duty at which the cam holds still [help: vvt#timing/intakeCam0/solenoid/steadyStateDC];
  it acts as the base the PID works around. The exact sum is not documented.
- The PID aims at the target channel; P, I and D terms are logged under Diagnostics
  [help: vvt#timing/intakeCam0/solenoid/Pidgroup].
- Typical values from the how-to: working range up to 70°, P and I between 1 and 6, D below 0.5, P greater
  than I [pdf: howto-vvt p6].
- All gains default to 0: control does nothing until the tuner or the user sets them [pdf: howto-vvt p11].

## 7. VVT Tuner and the calibration procedure

Tools / VVT Tuner. Procedure from the how-to [pdf: howto-vvt p4, p5, p6]:

1. Set activation (section 4) and cam counts.
2. Per cam: sensor input, sensor type, pull-up/down, signal edge.
3. Per cam: actuator type, active state (dual only), outputs, frequency, duty min/max.
4. Run the tuner with the engine warm and held at 2000 rpm or more for oil pressure. It drives the full
   phaser range: do not use it on an engine where some cam positions can hit the valves (the how-to's own
   warning) [pdf: howto-vvt p5].
5. Read the output log: teeth count, start tooth (if not 0), detected minimum duty, position at low and high
   duty, steady state duty, control direction, PID gains.
6. Verify: log position and target at 100 Hz or more; set the whole target map to one value and step it (5 and
   25 for an advancing cam, -5 and -25 for a retarding one); the cam should settle in about 200 to 300 ms
   without significant overshoot [pdf: howto-vvt p6].
7. Fill the target maps.

- The tuner sets: Primary trigger start tooth, Teeth count, Initial teeth angles, Control direction, Steady
  state duty cycle, PID gains, and Duty cycle min only when a minimum duty is detected (set 3% above it)
  [pdf: howto-vvt p7, p8].
- Two PID algorithms: Relay (most cases), AMIGO as an alternative. Moving average may help the tuner on a very
  noisy signal [pdf: howto-vvt p8].
- Tuner errors and their causes: cam count wrong; sensor input or outputs not set; Duty cycle max not above
  min; "Can't get scope from device!" (trigger or cam signal); "Too low position range" (usually more than 20°
  expected: duty range too small, steady duty near a limit, output testing on, wiring, pull-up setting); "Too high
  position range" (wrong tooth angles or start tooth; try the other edge); "PID calibration failed"; "PID
  parameters were clamped" [pdf: howto-vvt p8, p9, p10].
- Fixed in older clients: the tuner overwrote start tooth and tooth angles of other cams (91.1); VANOS start
  tooth calculation (102.0); reversed VANOS direction handling and dual solenoid PID (98.0.1)
  [pdf: changelog p46, p34, p42].

## 8. Switched VVT (VTEC, AVS)

`vvt/switched` [def: vvt/switched/enable], as follows:

- Mode [enum: eVvtSwitchedMode]: 0 VTEC (output on while the condition is 1), 1 AVS (on a 0 to 1 change, the
  "Active position" outputs fire; on 1 to 0, the "Inactive position" outputs fire, each for two cam revolutions;
  two redundant outputs each) [help: vvt#switched/mode] [def: vvt/switched/avsActiveOutput].
- Activation: CLT min (-40 to 120 °C, default 50) and hysteresis, oil temperature min (default 50) and
  hysteresis, runtime min (default 5.0 s), `Use switched VVT oil pressure low switch`, and the `Condition`
  table (0 or 1, default X `engine/rpm`) [def: vvt/switched/activationCond]. CLT min down to -40 °C since
  261.0 [pdf: changelog p5].
- Corrections while active: Activation delay (0 to 1.00 s, default 0.10), Volumetric efficiency adder (%,
  X efficiency load, Y RPM), Lambda target adder (λ), Ignition angle (°ADV) [def: vvt/switched/volumetricEffCorr]
  [def: vvt/switched/lambdaTargetCorr] [def: vvt/switched/ignAngleCorr]. They show in the VE, lambda target
  and ignition correction source channels as "VVT switched" [enum: eVolumetricEffCorrectionSource]
  [enum: eLambdaTargetCorrectionSource] [enum: eIgnitionCorrectionSource].
- State [enum: eVvtSwitchedState]: -5 Blocked: VTEC oil pressure low, -4 Blocked: engine oil temperature low,
  -3 Blocked: engine coolant temperature low, -2 Blocked: engine runtime low, -1 Blocked: actuator output not
  selected, 0 Disabled, 1 Inactive, 2 Active.

## 9. Errors and diagnostics

- The definition has no VVT error flag, no VVT check light source and no position deviation monitor
  [enum: eCheckLightSource]. A cam that cannot reach target is visible only by comparing position and target in
  a log. Not documented: any fail-safe action on a lost cam signal.
- Diagnostic aids: Scope panel for the cam signal, the tuner chart of position versus duty, PID term channels
  [pdf: howto-vvt p8] [help: vvt#timing/intakeCam0/solenoid/Diagnostics].
- How-to troubleshooting: noisy position (gains too high, wrong PWM frequency, wrong tooth angles); cam not following
  (output testing on, gains 0, wrong direction, target outside range, wiring, pull-up); slow (P or I too small);
  overshoot (P or I too large); spikes (tooth angles or start tooth) [pdf: howto-vvt p10, p11, p12].

## 10. Base map observations

| Map | Cams | Type, outputs, frequency | Targets (°ADV) | Gains P / I / D |
| --- | --- | --- | --- | --- |
| B48B20A | 1 in, 1 ex | single, Auxiliary 4 and 5, 150 Hz | in 5 to 50, ex -40 to -5 | 0.65 / 0.17 / 0 (in) |
| B58TU | 1 in, 1 ex | single, Auxiliary 5 and 6, 200 Hz, duty 27 to 45% and 30 to 45% | in 0 to 35, ex -17.6 to 0 | 0.60 / 0.20 / 0.001 (in) |
| S54B32 | 1 in, 1 ex | dual, High side, H-bridge 1 and 2, 50 Hz, Inverted | in 0 to 42.6, ex -35.8 to 0 | 9.0 / 7.0 / 0.05 (in) |
| S65B40 | 2 in, 2 ex | single, Auxiliary 3, 5 (in), 4, 6 (ex), 200 Hz | in 0 to 41.1, ex -28.0 to 0 | 5.0 / 0.7 / 0.1 (in 1) |
| LT1, LT4 | 1 (in) | single, H-bridge 2B, 100 Hz, Inverted | -20 to 0 | 1.5 / 1.5 / 0 |
| Mini R56 N14 | 1 in | single, Auxiliary 10, 200 Hz | 0 to 70 | 2.04 / 1.52 / 0.045 |

[maps: BMW B48B20A, BMW B58TU, BMW S54B32, BMW S65B40, LT1_Base_v1.3, Mini R56 N14]

- Exhaust cams use Control direction Inverted in B48, B58TU and S65; the S54 VANOS cams and the LT1/LT4 cam
  are Inverted too [maps: BMW B48B20A, BMW B58TU, BMW S65B40, BMW S54B32, LT1_Base_v1.3].
- Steady state duty after calibration: 34.0 to 52.1% [maps: BMW B58TU, LT1_Base_v1.3].
- Activation: B48, LT1/LT4 and Mini allow CLT from -40 °C and oil from 0 °C; B58TU, S54, S65 keep 50 °C and 20 °C
  [maps: BMW B48B20A, BMW B58TU].
- These are calibration results for those engines, not starting values for another.

## 11. Channels to watch

`vvt/timing/intakePosTarget` and `exhaustPosTarget` with their `source`, per cam `position`,
`solenoid/dutyCycle`, `solenoid/pidOutput` and the P, I, D terms; `engine/rpm`, `sensors/clt`,
`sensors/oilTemp`; for switched VVT `vvt/switched/state` [def: vvt/timing/intakeCam/solenoid/dutyCycle]
[def: vvt/switched/state]. Log position and target at 100 Hz or more [pdf: howto-vvt p6].

## 12. Flaws to look for

- Cam count set but gains still 0 or tooth angles at the default 10.0°: the tuner was never run (sections 2, 6).
- Exhaust target table positive while the exhaust phaser retards (or the reverse): the cam sits on its stop.
- Targets beyond the measured working range: duty pinned at min or max, integral at its limit.
- Moving average on while position spikes are present: hides a wrong start tooth or tooth angle.
- Position at rest not near 0 after calibration: wrong tooth angles, so every target is shifted.
- Cam sensor on Digital 9 or 10 in a PRO-8 project (not available).
- Dual solenoid high side on an H-bridge also used by DBW, EWG or an idle stepper.
- Single solenoid with Steady state duty outside Duty cycle min to max.
- Narrow duty window (for example 27 to 45%) copied to a different solenoid.
- Activation thresholds removed (CLT -40, oil 0, runtime 0) on an engine whose phaser rattles when cold.
- Primary trigger start tooth left at 0 on a wheel where a cam tooth crosses the sync tooth: position jumps.
- In a log: position oscillating around target at the PWM rate, or a steady offset with I term at the limit.
