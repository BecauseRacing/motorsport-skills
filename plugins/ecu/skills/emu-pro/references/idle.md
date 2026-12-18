# EMU PRO: idle control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Strategy and states
- 2. Activation and closed loop window
- 3. RPM target and its corrections
- 4. Ignition control
- 5. Air flow control: feed-forward, PID, corrections
- 6. Air flow actuators
- 7. Interaction with cranking, overrun, DBW and other strategies
- 8. Channels to watch
- 9. Flaws to look for

Throttle calibration and the DBW target chain: [dbw.md](dbw.md). Overrun cut details: [fuel.md](fuel.md).
Output pins and H-bridge count: [hardware.md](hardware.md), [pinouts.md](pinouts.md).

Raw versus displayed: project files hold raw integers; displayed = raw / `divider` from the definition. A
divider below 1 multiplies (divider 0.1 means raw x 10). Defaults below are given as displayed values.

## 1. Strategy and states

- Scope `idle`, switch `idle/enable` (default on) [def: idle/enable]. Three parts: an RPM target; ignition
  angle control, the main and fast method; and air flow control, a slower secondary method that brings the
  ignition angle back to its target. The ECU always regulates mainly with ignition [help: idle#idle].
- Air flow control has its own switch `idle/airFlow/enable`, default off [def: idle/airFlow/enable]
  [help: idle#airFlow/enable]. With it off, idle is ignition only.
- State channel `idle/state` [enum: eIdleState], texts and meanings [help: idle#state]:

| Value | Text | Meaning |
| --- | --- | --- |
| -4 | Blocked: cruise control override | cruise control active |
| -3 | Actuator not yet implemented | actuator type not implemented in firmware |
| -2 | No air flow actuator (air flow control enabled) | air flow enabled, type None |
| -1 | Blocked: gear shift blip override | gearbox blip active |
| 0 | Disabled | switched off |
| 1 | Inactive | activation conditions not met |
| 2 | Cranking air flow | air flow from `cranking/idleAirFlow` |
| 3 | Afterstart delay | cranking air flow held, no speed control yet |
| 4 | Accelerator blend after exit | DBW only: blend from idle opening to pedal request |
| 5 | Ignition control (CL) | closed loop, ignition only |
| 6 | Ignition and air flow control (CL) | closed loop, both |
| 7 | Target ramp down | target ramps down after entering idle |
| 8 | Armed | pedal released, RPM too high to activate; air from `armedStateOverride` |
| 9 | Ignition control (OL) | open loop, ignition only |
| 10 | Ignition and air flow control (OL) | open loop, both |

- The OL/CL split was added in 232.0, together with the closed loop margins [pdf: changelog p7, p8].
  Blocking idle during a gear shift blip came in 91.0 [pdf: changelog p47].

## 2. Activation and closed loop window

Scope `idle/activation` [def: idle/activation/acceleratorThreshold]:

| Setting (id) | Unit, range | Default | Function |
| --- | --- | --- | --- |
| Accelerator threshold (`acceleratorThreshold`) | %, 0 to 25.0 (divider 10) | 1.0 | idle may activate below this pedal position |
| Accelerator hysteresis (`acceleratorHysteresis`) | %, 0 to 10.0 | 0.5 | deactivates above threshold + hysteresis |
| Afterstart delay (`afterstartDelay`) | s, 0 to 25.0 | 0.3 | cranking air flow is held, no control |
| Closed loop margin above (`closedLoopMarginAbove`) | rpm, 0 to 2550 (divider 0.1) | 300 | CL window above target |
| Closed loop margin below (`closedLoopMarginBelow`) | rpm, 0 to 2550 | 300 | CL window below target |

- The help example: threshold 0.5% and hysteresis 0.3% give activation below 0.5% and deactivation above
  0.8% [help: idle#activation/acceleratorThreshold]. The threshold applies to the accelerator pedal (APS), not TPS.
- Above target + margin above: open loop, ignition at the target angle and air flow at the `airFlow/base`
  value. Below target - margin below: open loop anti-stall, ignition at Max and air flow 100%
  [help: idle#activation/closedLoopMarginAbove, idle#activation/closedLoopMarginBelow]. The help image
  shows the same states, plus the Armed state before RPM falls into the window [help: idle#idle]. The help
  link for "ignition is set to the ... value" points to `idle/target` (the RPM target); the image says
  "ignition = target" beside "ignition = max", so the ignition Target angle (`idle/ignition/angleTarget`)
  is meant [assumed: an angle cannot take an RPM value] [help: idle#ignition/angleTarget].
- Idle deactivates when RPM exceeds base target + ramp down offset + margin above (232.0)
  [pdf: changelog p7]. Between pedal release and that RPM the state is Armed.
- Afterstart: since 232.0 the cranking air flow value is kept during the delay [pdf: changelog p8]
  [help: idle#activation/afterstartDelay].
- Base maps hold threshold 1.0 to 3.0%, hysteresis 0.5 to 1.0%, delay 0 to 1.0 s; margins above/below:
  300/300 (B48), 200/100 (B58TU), 100/300 (LT1), 300/200 (LT4) rpm [maps: BMW B48B20A, BMW B58TU,
  LT1_Base_v1.3, LT4_Base_v1.3]. S54, S65 and Mini maps predate the margins (project versions 0.216 and
  0.225) [maps: BMW S54B32, BMW S65B40, Mini R56 N14].

## 3. RPM target and its corrections

- `idle/target` is the final target after corrections [help: idle#target]. Base table `idle/target/base`:
  rpm 200 to 5000, default 1000, default X axis `sensors/clt` [def: idle/target/base]. Axes can be changed:
  the LT1/LT4 maps add a vehicle speed Y axis [maps: LT1_Base_v1.3].
- Source channel `idle/target/source` [enum: eIdleTargetSource]: 0 Idle, 1 Gearbox (an automatic gearbox
  requests a higher speed when starting from standstill at idle) [help: idle#target/source]. Related:
  `drivetrain/gearbox/tcu/useGearboxIdleRPMTarget` (default on) and channel `.../tcu/idleRpmTarget`
  [def: drivetrain/gearbox/tcu/useGearboxIdleRPMTarget]; both undocumented in the help.
- Corrections, all additive rpm [help: idle#target/corrections/source] [enum: eIdleTargetCorrSource]:
  - Afterstart offset `idle/target/corrections/afterstart`: 0 to 4000 rpm, X engine runtime (s), Y CLT
    [def: idle/target/corrections/afterstart] [help: idle#target/corrections/afterstart].
  - Custom offset `idle/target/corrections/custom`: -2000 to 2000 rpm, user axis [def: idle/target/corrections/custom].
  - Ramp down `idle/target/rampDown`: Offset (100 to 4000 rpm, default 500) added on entry, then decays
    back to base at Decay rate (10 to 4000 "rev/s", default 500) [def: idle/target/rampDown/offset]
    [help: idle#target/rampDown/decayRate]. It catches falling RPM on deceleration [help: idle#target/rampDown].
- There is no A/C or fan RPM-up table; A/C and fans act on air flow only (section 5).

## 4. Ignition control

Scope `idle/ignition` [def: idle/ignition/angle]. The idle angle overrides the main ignition angle
[help: idle#ignition/angle]. Units are °BTDC (positive = advance).

| Item (id) | Unit, range | Default | Notes |
| --- | --- | --- | --- |
| Max (`angleMax`) | °BTDC, 0 to 80 (integer) | 25 | upper limit; used in anti-stall |
| Target (`angleTarget`) | °BTDC, -20.0 to 80.0 | 10.0 | angle the air flow loop tries to restore |
| Min (`angleMin`) | °BTDC, -20 to 80 (integer) | -5 | lower limit |
| PID Proportional gain | °/(100·rpm), 0 to 100.0 | 8.0 | |
| PID Integral gain | °/(100·rpm·s), 0 to 100.0 | 10.0 | |
| PID Integral limit min / max | °, -100.0 to 100.0 | -15.0 / 15.0 | |
| Advance rate / Retard rate | °/rev, 0 to 100.0 | 2.0 / 8.0 | ramp when entering/leaving idle |

[def: idle/ignition/pid/proportionalGain] [def: idle/ignition/advanceRate] [help: idle#ignition/angleMax,
idle#ignition/angleTarget, idle#ignition/angleMin, idle#ignition/advanceRate]

- The PID drives engine RPM to the RPM target and outputs °ADV. Diagnostics show P and I terms; there is
  no D term [help: idle#ignition/pid, idle#ignition/pid/output] [def: idle/ignition/pid/output]. The error sign
  is not documented [assumed: RPM below target gives positive output, i.e. more advance; a log of an RPM dip
  confirms it]. How the output combines with the Target table (added to it, then clamped to Min/Max) is not
  documented.
- Max, Target and Min are tables with no axis by default (single cells) [def: idle/ignition/angleTarget].
- 232.0 replaced the old "Highest torque angle" and "Correction limit" tables with Max, Target and Min
  [pdf: changelog p8]. The S54, S65 and Mini base maps still hold the old tables
  (`highestTorqueAngle`, `correctionLimit`) [maps: BMW S54B32, BMW S65B40, Mini R56 N14]; a project from
  before 232 is converted on load ("Improved conversion of Idle strategy", 261.1) [pdf: changelog p4].
- Base maps on 232 or later: Max 25, Min -5 or 0, Target 7.0 (B58TU) or 10.0; PID P 8.0 to 10.0,
  I 0 (B48) to 10.0 [maps: BMW B48B20A, BMW B58TU, LT1_Base_v1.3].

## 5. Air flow control: feed-forward, PID, corrections

Scope `idle/airFlow`; channel `idle/airFlow` (%) is the final air flow request [def: idle/airFlow].

- Base `idle/airFlow/base`: % 0 to 100.0, the feed-forward of the air flow PID; default axes X CLT, Y idle
  target [def: idle/airFlow/base] [help: idle#airFlow/base]. All 232+ base maps keep CLT x target axes
  [maps: BMW B58TU, LT1_Base_v1.3].
- Armed state override `idle/airFlow/armedStateOverride`: %, X engine RPM; the air flow used in the Armed
  state [def: idle/airFlow/armedStateOverride] [help: idle#airFlow/armedStateOverride]. Examples: 0/5/20% at
  0/2000/8000 rpm (B58TU), 30 to 40% (LT1) [maps: BMW B58TU, LT1_Base_v1.3].
- PID `idle/airFlow/pid`: the controller targets the ignition angle `idle/ignition/angleTarget`, not RPM
  [help: idle#airFlow/pid]. Units confirm it: P in %/°, I in %/(°·s) [def: idle/airFlow/pid/proportionalGain].

| Item | Unit, range | Default |
| --- | --- | --- |
| Proportional gain | %/°, 0 to 100.00 | 0 |
| Integral gain | %/(°·s), 0 to 100.00 | 1.00 |
| Integral limit min / max | %, -3000.0 to 3000.0 | -50.0 / 50.0 |

- Sign: when idle runs more advance than Target, the engine needs torque, so air flow should rise. The
  help does not state the sign convention; check it in a log (ignition above target with air flow rising).
- Base maps: P 0.10 to 0.80, I 0.10 to 1.00 on 232+ maps; S54 P 1.00, I 5.00; S65 zero gains
  [maps: BMW B48B20A, BMW B58TU, BMW S54B32, BMW S65B40].
- Corrections, additive % [help: idle#airFlow/corrections/source] [enum: eIdleAirFlowCorrSource]:

| Bit | Correction (id) | Table |
| --- | --- | --- |
| 0 | Air conditioning (`airConditioning`) | X `vehicle/ac/state`, -100 to 100% |
| 1 | Custom offset (`custom`) | -100.0 to 100.0%, user axis |
| 2 | Coolant fan 1 (`coolantFan1`) | X `outputs/coolantFan1/state` |
| 3 | Coolant fan 2 (`coolantFan2`) | X `outputs/coolantFan2/state` |

  [def: idle/airFlow/corrections/airConditioning]. Fan and A/C tables were added in 261.1 [pdf: changelog p3].
  The LT1/LT4 maps hold them at 0 [maps: LT1_Base_v1.3]. The A/C strategy has a clutch engage delay
  (`vehicle/ac/clutchEngageDelay`, default 250 ms) meant to let added idle torque settle before the
  compressor loads [help: vehicle#ac/clutchEngageDelay] [def: vehicle/ac/clutchEngageDelay].

## 6. Air flow actuators

`idle/airFlow/actuator/type` [enum: eIdleAirFlowActuatorType] [help: idle#airFlow/actuator/type]:

| Value | Option | Settings shown [def: idle/airFlow/actuator/type] |
| --- | --- | --- |
| 0 | None | none |
| 1 | DBW throttle | DBW target min, max, blend point |
| 2 | On/Off valve | none (no output setting is shown for this type) |
| 3 | PWM valve | Output, PWM frequency, Duty cycle min/max |
| 4 | Double PWM valve | Output type, then H-bridge or two single outputs, PWM type, frequency |
| 5 | Bipolar stepper motor | winding A/B H-bridges, inversion, steps, step rate, hold PWM, testing |
| 7 | BMW S65 idle throttle | S65 throttle max blend |

Value 6 ("Unipolar stepper motor") is commented out in the definition. All 7 base maps use 1 (DBW throttle)
[maps: BMW B48B20A, BMW S65B40, Mini R56 N14].

**DBW throttle** [help: idle#airFlow/actuator/dbwTargetMin, idle#airFlow/actuator/dbwTargetMax]:
- DBW target min (0 to 10.0%, default 2.0): opening at 0% air flow. DBW target max (0 to 100.0%,
  default 10.0): opening at 100% air flow. In between the opening is linear: in the cranking help example, a 6%
  range at 50% air flow gives 3% above min [help: cranking#idleAirFlow].
- DBW blend point (0 to 100.0%, default 12.0): throttle opening where idle hands over to the pedal; the help
  suggests about 5% above DBW target max, i.e. 7 to 12% [help: idle#airFlow/actuator/dbwBlendPoint].
- Base maps: min/max/blend 1.0/6.0/8.0% (B58TU), 2.0/15.0/17.0% (LT1/LT4), 0/10.0/12.0% (B48); the S54 map has
  1.0/6.0/5.5%, blend point below max [maps: BMW B58TU, LT1_Base_v1.3, BMW B48B20A, BMW S54B32].
- Channel `idle/airFlow/actuator/dbwTarget` is the opening idle requests [help: idle#airFlow/actuator/dbwTarget].

**PWM valve**: Output from `ePwmOutputIdx` (auxiliary, injector and H-bridge B outputs); frequency 16 to
2000 Hz, default 200; duty min/max 0 to 100%, default 5 and 95; duty = min + air flow x (max - min)
[def: idle/airFlow/actuator/pwmFrequency] [enum: ePwmOutputIdx] [help: cranking#idleAirFlow].

**Double PWM valve** [help: idle#airFlow/actuator/doublePwmOutType, idle#airFlow/actuator/doublePwmType]:
- Output type [enum: eIdleDoublePwmOutType]: 0 Full H-bridge (one full bridge, e.g. 1A and 1B), 1 Single
  outputs (two low-side style outputs: auxiliary, injector, H-bridge). Single outputs cannot run the inverted
  mode; the PWM type setting is hidden then [def: idle/airFlow/actuator/doublePwmOutType]. Use with outputs
  other than H-bridge was added in 103.0 [pdf: changelog p32].
- PWM type [enum: eIdleDoublePwmType]: 0 "Out 1 and out 2 inverted" (both always active; the help graph
  shows PWM 1 rising from min to max duty over 0 to 100% air flow and PWM 2 falling); 1 "Out 1 or out 2"
  (one at a time, both off at the neutral 50% air flow; PWM 1 from 100% to 0 over 0 to 50% air flow, PWM 2
  from 0 to 100% over 50 to 100%) [help: idle#airFlow/actuator/doublePwmType].

**Bipolar stepper motor** (stepper support was added to idle in 100.0) [pdf: changelog p36]:
- Winding A outputs and Winding B outputs each take a full H-bridge, so a stepper uses two of the ECU's
  H-bridges [def: idle/airFlow/actuator/stepperWindingAOut] [enum: eHbridgeOutputIdx].
- Full movement steps count 1 to 10000 (default 300); Step frequency from a list, 500 Hz (value 0, default)
  down to 10 Hz (value 49) [enum: eStepperFreq]; a frequency too fast for the motor loses steps [help: idle#airFlow/actuator/stepperStepFreq].
- PWM hold frequency 100 to 8000 Hz (default 2000); PWM hold duty cycle 0 to 100% (default 10%): too low lets
  the motor be moved; higher heats it [help: idle#airFlow/actuator/stepperPwmHoldDC].
- Testing with a Position target in steps; channel Current step [help: idle#airFlow/actuator/stepperTesting].
  How the stepper finds its zero (homing) is not documented.

**BMW S65 idle throttle**: CAN idle valve of the S65; S65 throttle max blend 0 to 25.0% (default 5.0) is the
opening at 100% air flow [help: idle#airFlow/actuator/s65ThrottleMaxBlend]. The S65 base map uses type 1
(DBW throttle) instead [maps: BMW S65B40]. Wiring: [dbw.md](dbw.md) section 6.

## 7. Interaction with cranking, overrun, DBW and other strategies

- Cranking: air flow comes from `cranking/idleAirFlow` (% of actuator range, X CLT, default 50%)
  [def: cranking/idleAirFlow] [help: cranking#idleAirFlow]; with DBW the target source reads "Cranking idle
  air flow" [enum: eDbwTargetSource].
- DBW: idle writes the DBW target (source "Idle control"); after exit, source "Accelerator blend after
  idle" blends to the accelerator translation value [enum: eDbwTargetSource] [help: dbw#target/source]. The
  RPM limiter, launch, speed limiters and traction still limit or correct the result: [dbw.md](dbw.md).
- Overrun: has its own pedal threshold (default 2.0%) and RPM threshold, absolute or as an offset to the
  idle target (`overrun/engRpmTholdType`: 0 Absolute, 1 Idle target offset, default 1; turn off offset
  default 200 rpm) [def: overrun/engRpmTholdType] [enum: eOverrunRpmTholdType]. Its optional
  `dbwTargetOverride` table sets the DBW target while overrun is active, except during the ignition enter and
  exit ramps [help: overrun#dbwTargetOverrideEnable/dbwTarget].
- Cruise control and gearbox blip block idle (states -4, -1) [enum: eIdleState].

## 8. Channels to watch

`idle/state`, `idle/target`, `idle/target/source`, `idle/target/corrections/source`, `engine/rpm`,
`idle/ignition/angle`, `idle/ignition/pid/output` with its P and I terms, `idle/airFlow`,
`idle/airFlow/pid/output` with terms, `idle/airFlow/corrections/source`, then by actuator
`idle/airFlow/actuator/dbwTarget`, `.../pwmDutyCycle`, `.../doublePwm1DutyCycle` and `2`,
`.../stepperCurrentStep`; for DBW also `dbw/target/source` and `sensors/aps` [def: idle/state]
[def: idle/airFlow/actuator/pwmDutyCycle].

## 9. Flaws to look for

- `idle/airFlow/enable` off on an engine that needs more air when cold: only ignition can act, so RPM sags
  and the idle ignition angle sits at Max (section 1).
- Air flow enabled but actuator type None: state -2 (section 1).
- DBW blend point at or below DBW target max: the pedal takes over before idle has its full range (section 6).
- Accelerator threshold below the APS noise or idle-position reading: idle never activates or drops out.
- Ignition Target close to Max: little torque reserve; anti-stall has nothing left above it.
- Ignition Target outside Min to Max.
- Air flow base table far from the real need: the air flow PID integral sits at a limit in steady idle.
- Air flow P and I high: the air loop fights the ignition loop (slow air must stay slow) [help: idle#idle].
- Closed loop margins so tight that normal RPM wobble switches CL and OL every second (state toggles 5/9 or 6/10).
- Afterstart target offset above ramp down offset + margin above: RPM held at the raised target may exceed the
  deactivation limit, so idle stays Armed [assumed: the rule in section 2 names only the base target; whether
  target corrections count is not documented].
- Stepper Step frequency faster than the motor: Current step drifts from the real position.
- A project from before 232 still holding `highestTorqueAngle` / `correctionLimit`: check the converted
  Max/Target/Min values after load.
- A/C or fan load with zero air flow corrections: dip at compressor or fan switch-on.
