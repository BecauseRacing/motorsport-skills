# EMU Black: nitrous control
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Overview and system types
- Global parameters
- Stage parameters and activation conditions
- Stage state machine
- Outputs, PWM and the DC table
- Fuel and ignition tables
- Lambda handling
- Pressure sensor and cut-offs
- Log channels
- V2 and Classic differences
- Flaws to look for

## Overview and system types

Menu `Nitrous` with `Parameters`, `Stage 1` and `Stage 2` [menu: Nitrous]. Two independent stages; stage 1 can also fire
during launch control [help: Nitrous#Nitrous]. Stages can be sequenced, for example stage 2 after a set time in a
quarter-mile run [help: Nitrous#Nitrous].

Per-stage `Nitrous type` (`nitrousS1Type`, `nitrousS2Type`), list `nitrousType` [def: nitrousS1Type; enum: nitrousType]:

| Value | Text | Solenoid | Fuel [help: Nitrous#Nitrous] |
| --- | --- | --- | --- |
| 0 | `Dry` | on/off | ECU adds fuel from `NFR (DRY systems)` and `Total hp` |
| 1 | `Dry progressive` | PWM, needs a PWM-rated solenoid | same as Dry |
| 2 | `Wet` | on/off | nozzle supplies fuel; jets set the ratio; extra dose (or reduction) only through the primary injectors |
| 3 | `Wet progressive` | PWM, needs PWM-rated solenoids | same as Wet |

- Calculated fuel dose takes fuel pressure and ethanol content into account in all modes [help: Nitrous#Nitrous].
- Extra fuel is delivered by the primary injectors only [help: Nitrous#Nitrous].
- Rev limiter active: solenoid off and extra fuel 0 [help: Nitrous#Nitrous].
- Wiring in the help: a solid-state relay (SSR) for on/off or PWM; for PWM a mechanical relay cannot replace the SSR [help:
  Nitrous#Nitrous]. Outputs in [outputs.md](outputs.md); a PMU can run the solenoid from the CAN output flag [help:
  Nitrous#Stage1/Parameters].
- Bottle heater, purge and bottle pressure control strategies are not in the menu or the help [menu: Nitrous]. Only the
  bottle pressure input with a minimum-pressure gate exists.

## Global parameters

`Nitrous/Parameters` [menu: Nitrous/Parameters]; the vendor typo `Nistrous` is the display name.

| Display name | Variable | Unit, divider | Default | Range | Meaning |
| --- | --- | --- | --- | --- | --- |
| `Nistrous system activation` | `nitrousActivationFn` | list `switches` | 0 (None) | 0..5 declared | method for the whole system: function, switch or always active; deactivating turns solenoids off at once and sets all stages `Inactive` [def: nitrousActivationFn; help: Nitrous#Parameters] |
| `Min. nitrous pressure` | `nitrousNitrousPressure` | bar | 0 | 0..200 | bottle pressure needed to activate; needs the pressure sensor [def: nitrousNitrousPressure; help: Nitrous#Parameters] |
| `NFR (DRY systems)` | `nitrousToFuelRatio` | raw/16 | raw 88 = 5.5 | raw 64..160 = 4.0..10.0 | nitrous to fuel ratio for Dry and Dry progressive [def: nitrousToFuelRatio] |
| `Short term trim` | `nitrousShortTermTrimCorrModer` | list | 0 | | lambda trim behaviour, see Lambda handling [enum: nitrousShortTermTrimCorrModer] |
| `Lambda target` | `nitrousLambdaTarget` | raw/100 λ | raw 75 = 0.75 | raw 50..120 | used with `Use fixed lambda target` [def: nitrousLambdaTarget] |

- A drop-down's declared `max` (5 here) does not bound it; the paramlist decides (`Always active` = 255) [enum: switches].
- The unit of `NFR` is not given in the definition; the value is the nitrous-to-fuel ratio, 5.5 by default [def:
  nitrousToFuelRatio].
- Dry fuel is computed from `Stage Total hp` and `NFR`; the exact formula is not documented [help: Nitrous#Parameters].
  Test: log `Nitrous fuel adder` against a known `Total hp`.

## Stage parameters and activation conditions

`Nitrous/Stage 1/Parameters` and `Nitrous/Stage 2/Parameters`; Stage 2 variables use prefix `nitrousS2`, Stage 1
`nitrousS1` [menu: Nitrous/Stage 1/Parameters, Nitrous/Stage 2/Parameters]. Units and defaults are identical for both
stages [def: nitrousS1Delay, nitrousS2Delay, nitrousS1MaxActiveTime, nitrousS2MaxActiveTime, nitrousS1MaxMAP, nitrousS2MaxMAP].

| Display name | Variable suffix | Unit, divider | Default | Range | Meaning |
| --- | --- | --- | --- | --- | --- |
| `Stage activation` | `Activation` | list | 0 | | how the stage starts, list below |
| `Activation function` | `ActivationFn` | list `switches` | 0 | | used when `Stage activation` = `Use switch / function` (value 3) [menu: Nitrous; help: Nitrous#Stage1/Parameters] |
| `Activation delay` | `Delay` | s, /10 | 0 | 0..20 | time from stage activation to solenoid on and timer start (state `Active delay`) |
| `Max active time` | `MaxActiveTime` | s, /10 | raw 10 = 1.0 s | 0..25.5 | longest stay in `Active timer` |
| `Nitrous type` | `Type` | list | 0 | | `Dry` .. `Wet progressive` |
| `Solenoid output` | `Output` | list `auxOutputsIgnition` | 0 | | output to the solenoid; optional for on/off if a PMU switches via CAN |
| `Solenoid freq.` | `Frequency` | Hz | 20 | 10..30 | PWM frequency; higher frequency narrows the usable duty cycle range |
| `Total hp` | `TotalHP` | hp | 100 | 10..2000 | power gain from the jet; used for Dry fuel |
| `Solenoid min DC` | `MinDC` | % | 20 | 5..50 | duty cycle that the DC table value 0 % maps to |
| `Solenoid max DC` | `MaxDC` | % | 80 | 50..95 | duty cycle that DC table 100 % maps to |
| `Min TPS` | `MinTPS` | % | 90 | 20..95 | minimum throttle pedal position (PPS) |
| `If TPS released` | `ThrottleReleasedBehaviour` | list | 0 | | behaviour on release |
| `Min RPM` | `MinRPM` | rpm | 3000 | 1000..15000 | |
| `Min MAP` | `MinMAP` | kPa | 80 | 50..500 | |
| `Max MAP` | `MaxMAP` | kPa | 500 | 90..500 | above it the stage deactivates and finishes (safety) |
| `Min VSS` | `MinVSS` | km/h | 0 | 0..300 | |
| `Fuel on  delay` | `FuelOnDelay` | s, /10 | 0 | 0..5.0 | extra fuel ramps over this period after solenoid on |
| `Fuel off delay` | `FuelOffDelay` | s, /10 | 0 | 0..5.0 | extra fuel kept after solenoid off |
| `Ign. corr on delay` | `IgnitionOnDelay` | s, /10 | 0 | 0..5.0 | ignition correction ramps over this period |
| `Ign. corr off delay` | `IgntionDelay` | s, /10 | 0 | 0..5.0 | correction kept after solenoid off |

Sources: names [menu: Nitrous/Stage 1/Parameters]; scaling [def: nitrousS1Delay, nitrousS1MaxActiveTime,
nitrousS1Frequency, nitrousS1TotalHP, nitrousS1MinDC, nitrousS1MaxDC, nitrousS1MinTPS, nitrousS1MinRPM, nitrousS1MinMAP,
nitrousS1MaxMAP, nitrousS1MinVSS, nitrousS1FuelOffDelay, nitrousS1IgntionDelay, nitrousS1FuelOnDelay,
nitrousS1IgnitionOnDelay]; meaning [help: Nitrous#Stage1/Parameters]. The vendor typo `IgntionDelay` is a variable name.

- `Stage activation` list `nitrousStageActivation` [enum: nitrousStageActivation]: `Stage disabled` 0, `Use drag race
  timer` 1, `Use launch control` 2, `Use switch / function` 3. Drag race timer: stage starts when the Drag Race Timer
  starts (timer settings in [outputs-other.md](outputs-other.md)); launch control: stage starts when the Launch Control
  strategy is disengaged [help: Nitrous#Stage1/Parameters]. The system activation function and the stage conditions
  (min RPM, min TPS and so on) must all hold [help: Nitrous#Stage1/Parameters].
- `If TPS released` list `nitrousS1ThrottleReleasedBehaviour` [enum: nitrousS1ThrottleReleasedBehaviour]: `Disable
  stage` 0 (finishes), `Continue when throttle pressed` 1 (timer paused, solenoid and corrections off, resumes),
  `Restart when throttle pressed` 2 (finishes, then reactivates from the start) [help: Nitrous#Stage1/Parameters].
- Conditions that exist in V3: system switch, stage activation, pressure, TPS (PPS), RPM, MAP min and max, VSS, rev
  limiter [def: nitrousS1MinTPS, nitrousS1MinRPM, nitrousS1MinMAP, nitrousS1MaxMAP, nitrousS1MinVSS]. There is no
  CLT condition, no gear condition and no separate "time after launch" setting in the menu [menu: Nitrous]; the
  closest are `Use launch control` activation and `Use drag race timer`.
- Stage 2 has no `Launch control` block; stage 1 only [menu: Nitrous/Stage 1/Launch control].
- Stage 2 menu entries `Fuel on  delay` and `Ign. corr on delay` are bound to the Stage 1 variables
  `nitrousS1FuelOnDelay` and `nitrousS1IgnitionOnDelay`; the definition also declares `nitrousS2FuelOnDelay` and
  `nitrousS2IgnitionOnDelay`, which the menu does not reference [menu: Nitrous/Stage 2/Parameters; def:
  nitrousS2FuelOnDelay, nitrousS2IgnitionOnDelay]. The help for stage parameters lists the same S1 variables
  [help: Nitrous#Stage1/Parameters]. In the client, one on-delay pair is shared by both stages; whether the firmware reads
  the S2 variables is not documented (test: different S1 and S2 values, log `Nitrous fuel adder` on a stage 2 start). Editing the S2 symbols in a project file changes nothing the menu shows.
- Stage 1 launch control block `Nitrous/Stage 1/Launch control` [menu: Nitrous/Stage 1/Launch control]:
  `Enable` (`nitrousS1LCActive`) list `nitrousLCActivationType`: `Do not use during LC` 0, `Use during LC prestage only`
  1, `Use during LC` 2 [enum: nitrousLCActivationType]; `Max duration time` (`nitrousS1LCMaxDuration`) s, /10, default
  60 = 6.0 s, range 10..255 = 1.0..25.5 s [def: nitrousS1LCMaxDuration]. Purpose: spool a turbocharger during launch;
  after the launch Stage 1 works in its normal way [help: Nitrous#Stage1/Launchcontrol]. The paramlist
  `nitrousLCMaxRPM` (`Use LC start RPM`, `Fixed`) exists in the definition with no symbol using it [enum:
  nitrousLCMaxRPM]. See [motorsport-als-launch.md](motorsport-als-launch.md) for LC and prestage.

## Stage state machine

Log list `nitrousStageState` [enum: nitrousStageState] (log definition values; the help lists the same names in a
different order):

| Value | State | Meaning [help: Nitrous#Nitrous, MiscElements#log_Nitrous] |
| --- | --- | --- |
| 0 | `Inactive` | activation conditions not met |
| 1 | `Active delay` | counting down `Activation delay`, solenoid still off |
| 2 | `Active LC` | solenoid on during launch control; timer, ignition correction and fuel adder applied |
| 3 | `Active timer` | solenoid on; timer, ignition correction and fuel adder applied |
| 4 | `Post active` | solenoid off but `Fuel off delay` or `Ign. corr off delay` still holding; then `Finished` |
| 5 | `Finished` | time elapsed or interrupted (for example throttle released); to return to `Inactive` the conditions must be met again |

- The `Launch control` help in `Sport` carries a copy of the heading "Meaning of Nitrous stage state" that lists the
  launch control states instead; it is a documentation slip, not a Nitrous list [help: Sport#Launchctrl_/logGroup_Launchcontrol].
- The stage state channel is a 3-bit frame field [logdef: nitrousStage1State, nitrousStage2State].

## Outputs, PWM and the DC table

- On/off: solenoid output on while the stage is in `Active timer` or `Active LC`. Progressive: PWM at `Solenoid freq.`
  with a duty cycle taken from `Stage x DC` [help: Nitrous#Stage1/Stage1DC].
- `Stage 1 DC` / `Stage 2 DC` (`nitrousS1DC`, `nitrousS2DC`): 6 points, X = stage run time in s (raw/10, default 0, 2,
  4, 6, 8, 10 s), Y values % 0..100 [def: nitrousS1DC, nitrousS1TimeXaxis]. The value is an effective duty cycle: 0 %
  = `Solenoid min DC`, 100 % = `Solenoid max DC` [help: Nitrous#Stage1/Stage1DC]. Duty cycle on the output then lies
  between 20 and 80 % by default [def: nitrousS1MinDC, nitrousS1MaxDC]. The table is all 0 by default and in the
  shipped Audi map [def: nitrousS1DC; maps: AUDIA3_R32_BUB_FW_3_057_V1]; 0 % maps to `Solenoid min DC`, and whether
  the output is held off below that is not documented.
- Output channels: `Nitrous stage 1 output`, `Nitrous stage 2 output` (on/off) for driving PMU outputs [help:
  Nitrous#Nitrous; logdef: nitrousS1Output, nitrousS2Output]; `Nitrous stage x DC` in % [logdef: nitrousStage1DC,
  nitrousStage2DC]. Output pins: [outputs.md](outputs.md), [shared-pmu-adu.md](shared-pmu-adu.md) for PMU use.

## Fuel and ignition tables

`Stage 1 fuel`, `Stage 1 ignition`, `Stage 1 DC` and the Stage 2 counterparts [menu: Nitrous/Stage 1, Nitrous/Stage 2].

| Table | Variable | Size | Raw -> shown | Range | X axis |
| --- | --- | --- | --- | --- | --- |
| `Stage 1 fuel` | `nitrousS1Fuel` | 6 | signed 16-bit, /1, `%` | 0..100 declared | `nitrousS1Xaxis` |
| `Stage 1 ignition` | `nitrousS1Ignition` | 6 | signed 8-bit, /2, `°` | -60..40 raw = -30.0..+20.0° | `nitrousS1Xaxis` |
| `Stage 1 DC` | `nitrousS1DC` | 6 | /1, `%` | 0..100 | `nitrousS1TimeXaxis` (s) |

Symbols [def: nitrousS1Fuel, nitrousS1Ignition, nitrousS1DC, nitrousS1Xaxis, nitrousS1TimeXaxis]. Stage 2 is identical.

- X axis `nitrousS1Xaxis`: 6 points, default 2000, 3000, 4000, 5000, 6000, 7000 (rpm, hex `7D0 BB8 FA0 1388 1770 1B58`),
  range 0..15000, labelled `DC` as unit and `RPM` as description [def: nitrousS1Xaxis]. On/off stages: rpm. PWM
  stages: the current solenoid duty cycle [help: Nitrous#Stage1/Stage1fuel, Nitrous#Stage1/Stage1ignition]. The axis
  values for a PWM stage (percent or tenths) are not documented; check the axis in the editor after changing
  `Nitrous type`. The log `logdep` of the axis is `nitrousStage1DC` [def: nitrousS1Xaxis].
- Fuel table meaning [help: Nitrous#Stage1/Stage1fuel]:
  - Dry and Dry progressive: a correction to the dose the ECU calculated from `Total hp` and `NFR`.
  - Wet and Wet progressive: the additional fuel flow, or reduction, in g/min. Conversion given: 100 lb/h = 755.99 g/min.
  - Contradiction: the definition labels the table `%` with range 0..100 and sign-capable storage [def:
    nitrousS1Fuel]; the help says g/min for Wet. Whether Dry values are percent of the calculated dose, and whether
    Wet values can be negative, is not settled; test with `Nitrous fuel adder` in the log.
- `Nitrous fuel adder` in the log is signed, raw/512, unit ms, "added or subtracted to the primary injectors PW"
  [logdef: nitrousFuelAdder; help: MiscElements#log_Nitrous]. This is the check on the table: a positive value adds
  pulse width.
- Ignition table: negative = retard, positive = advance (advance can help with methanol injection) [help:
  Nitrous#Stage1/Stage1ignition]. The value is a correction added to the ignition map. Log `Nitrous ign. mod.` is the sum
  from all active stages, raw/2 in degrees, signed [logdef: nitrousIgnMod]. The shipped Audi map has stage 1 ignition
  raw -8 on all six points (-4.0°) and stage 2 zero; table data is raw hex-signed, divider 2 [maps:
  AUDIA3_R32_BUB_FW_3_057_V1]; this is a template, not a nitrous tune.
- Ramps: after solenoid on, fuel and ignition corrections interpolate over `Fuel on  delay` and `Ign. corr on delay`
  (avoids a rich start and power loss); after solenoid off they hold for `Fuel off delay` and `Ign. corr off delay`
  (avoids a lean/knock condition from the nitrous remaining in the manifold) [help: Nitrous#Stage1/Parameters].
- Flags: `F.Nitrous correction` (fuel) and `I.Nitrous correction` (ignition) show when the nitrous correction is
  active [logdef: nitrousFuelCorrection, ignNitrousCorr; help: Ignition#Corrections]. See [fuel.md](fuel.md) and
  [ignition.md](ignition.md) for how corrections combine.

## Lambda handling

`Short term trim` (`nitrousShortTermTrimCorrModer`) controls closed-loop lambda trim during nitrous [enum:
nitrousShortTermTrimCorrModer; help: Nitrous#Parameters]:

| Value | Text | Effect |
| --- | --- | --- |
| 0 | `Disable correction` | no short-term fuel trim from lambda feedback during nitrous |
| 1 | `Use fixed lambda target` | short-term trim aims at `Lambda target` (default 0.75 λ) |
| 2 | `Use lambda target` | trim follows the normal `Lambda target` table of fueling during nitrous |

- A menu rule enables the `Lambda target` setting only for option 1 [menu: Nitrous/Parameters/Lambda target]. Table reference:
  [lambda.md](lambda.md).
- The fueling help lists a `Nitrous corr. modify` setting ("fuel dose or Lambda target") among the custom corrections,
  but no symbol `customNitrousCorrectionModify` is in `version3_061.xml` [help: Fueling#Corrections/General]. Treat it
  as help-only.
- Lambda guards and long-term learning during nitrous are not documented here.

## Pressure sensor and cut-offs

- Bottle pressure input and failsafe: `Sensors and inputs/Pressure/Parameters`: `Nitrous pressure sensor input`
  (`nitrousPressureInput`, list `analogInputsCAN`) and `Nitrous pressure failsafe value` (`nitrousPressureFailSafe`, Bar,
  default 0) [menu: Sensors and inputs/Pressure/Parameters; def: nitrousPressureInput,
  nitrousPressureFailSafe]. Calibration table `Nitrous pressure cal.` (`nitrousPressureCal`): two points, voltage bins
  default 0.49 V and 4.49 V (hex `19 E5`, /51), bar 0 and 138 (hex `0 8A`) [def: nitrousPressureCal,
  nitrousPressureCalBins]. Sensor presets and wiring: [sensors.md](sensors.md), [shared-sensors.md](shared-sensors.md).
- Log: `Nitrous pressure` bar, `Nitrous pressure status` [logdef: nitrousPressure, nitrousPressureSensorStatus].
- Cut-offs that exist: `Min. nitrous pressure` (does not activate), `Max MAP` per stage (stage `Finished`), rev limiter
  (solenoid off, fuel adder 0), `Max active time`, `If TPS released`, system switch off (all `Inactive`) [help:
  Nitrous#Parameters, Nitrous#Stage1/Parameters, Nitrous#Nitrous].
- Not in the menu: max RPM cut, coolant temperature or EGT cut, lambda-lean cut, knock cut specific to nitrous. Such
  protection would come from the general strategies, see [protection.md](protection.md) and [knock.md](knock.md);
  `Max MAP` default 500 kPa is the declared maximum, so it cuts nothing until lowered [def: nitrousS1MaxMAP].

## Log channels

Log group `Nitrous` [logdef: Nitrous; help: MiscElements#log_Nitrous].

| Channel (user name) | Variable | Divider | Unit | Meaning |
| --- | --- | --- | --- | --- |
| `Nitrous active` | `nitrousActive` | yes/no | | any stage active [logdef: nitrousActive] |
| `Nitrous stage 1 state`, `... 2 state` | `nitrousStage1State`, `nitrousStage2State` | list | | state list above [logdef: nitrousStage1State] |
| `Nitrous ign. mod.` | `nitrousIgnMod` | 2 | ° | sum of active ignition corrections [logdef: nitrousIgnMod] |
| `Nitrous fuel adder` | `nitrousFuelAdder` | 512 | ms | signed PW added to primary injectors [logdef: nitrousFuelAdder] |
| `Nitrous stage 1 time`, `... 2 time` | `nitrousStage1Time`, `nitrousStage2Time` | 10 | s | stage timer [logdef: nitrousStage1Time] |
| `Nitrous stage 1 DC`, `... 2 DC` | `nitrousStage1DC`, `nitrousStage2DC` | 1 | % | duty cycle, progressive [logdef: nitrousStage1DC] |
| `Nitrous stage 1 output`, `... 2 output` | `nitrousS1Output`, `nitrousS2Output` | on/off | | for CAN/PMU use [logdef: nitrousS1Output] |
| `Nitrous pressure` | `nitrousPressure` | 1 | bar | [logdef: nitrousPressure] |

- Gauge limits in the log definition (+-15° for ign. mod., 0..25 s for stage time) are display hints, not table limits
  [logdef: nitrousIgnMod, nitrousStage1Time].
- Quick check of a run: `Nitrous stage 1 state` 0 to 1 to 3 to 4 to 5 over time, `Nitrous stage 1 time` rising, the
  fuel adder positive while 3, `Nitrous ign. mod.` matching the table at the current rpm or DC. See
  [log-diagnosis.md](log-diagnosis.md).

## V2 and Classic differences

V2 (2.175) and Classic (1.227) have a much simpler nitrous strategy: one system, no stages, no PWM or progressive
control, no pressure sensor, no delays, no lambda option [menu2: Nitrous; menu1: Nitrous].

- Settings [def2: nitrousControlActive, nitrousActInput, nitrousDeactivationInput, nitrousActOutput, nitrousMinLoad,
  nitrousMaxLoad, nitrousReactLoad, nitrousMinRPM, nitrousMaxRPM, nitrousReactRPM, nitrousActivateTPS,
  nitrousDeactivateTPS, nitrousActivateVSS, nitrousMinGear, nitrousMinCLT, nitrousDisableWhenLC, nitrousDisableWhenFS]:
  `Nitrous control active`, `Activation input`, `Dectivation input` (V2 only; typo), `Activation output`, `Activate min.
  load` (kPa, default 90), `Deactivate max. load` (160), `Reactivate load` (140), `Activate min. RPM` (3000),
  `Deactivate max. RPM` (7000), `Reactivate RPM` (6000), `Activate TPS` (85 %), `Deactivate TPS` (75 %), `Activate VSS`,
  `Minimal gear`, `Minimal CLT` (60 °C), `Disable during LC`, `Disable during FS` (flat shift). The deactivation and
  reactivation thresholds give hysteresis; V3 has only `Max MAP` and no max-rpm cut.
- V2 and Classic have gear and CLT conditions; V3 does not [def2: nitrousMinGear, nitrousMinCLT; def: nitrousS1MinRPM].
- Tables V2 [menu2: Nitrous; def2: nitrousFuelRPMCorrection, nitrousIgn, nitrousFuel, nitrousTorqueCorr]:
  `Fuel add.` (20 points by rpm, raw/8 ms, 0..31.9 ms, added to the final injector pulse width [help2:
  Nitrous_Fueladd_.html]); `Ignition mod.` (12x12 by MAP and rpm, raw/2 °, raw -30..30 = -15..+15 °); `Fuel scale` (12x12, % change,
  -125..125, "fuel dose modification in percent" [help2: Nitrous_Fuelscale.html]); `Torque Correction` (8 points,
  unit Nm, divider -10 so displayed = raw x 10, raw 0..70 = 0..700 Nm). Classic: `Fuel add.` 20 points, `Ignition mod.` 16x20 raw/2 °, `Fuel scale` 16x20 [def1:
  nitrousIgn, nitrousFuel, nitrousFuelRPMCorrection]. Classic has no `Torque Correction`.
- V3 help still carries the old table items `Fuel add.`, `Ignition mod.`, `Fuel scale`, `Torque Correction` that are not
  in the V3 menu [help: Nitrous#Fueladd_, Nitrous#TorqueCorrection; menu: Nitrous]. They describe V2.
- Log: V2 and Classic have `Nitrous Active`, `nitrousFuelScale` (%), `nitrousFuelAdder` (raw/8 ms, unsigned) and `nitrousIgnMod`; V3 adds stage
  states, timers, DC and outputs [logdef2: nitrousActive, nitrousFuelAdder, nitrousFuelScale, nitrousIgnMod; logdef1: nitrousFuelAdder].
- A V2 project cannot carry its nitrous tables into the V3 stage tables one to one: different axes (MAP and rpm versus
  rpm or DC) and a different fuel model. See [migration-v2-v3.md](migration-v2-v3.md).

## Flaws to look for

- `Nitrous type` = progressive, but `Solenoid output` None or a non-PWM output; or `Solenoid freq.` outside the
  solenoid rating [def: nitrousS1Output, nitrousS1Frequency].
- A progressive stage whose `Stage x DC` table is all 0: output sits at `Solenoid min DC` (default 20 %) [def:
  nitrousS1DC, nitrousS1MinDC].
- Fuel/ignition tables defined on an rpm X axis for a PWM stage (or the reverse): axis meaning follows `Nitrous type`
  [help: Nitrous#Stage1/Parameters].
- Dry stage with `Total hp` left at 100 or `NFR` at default 5.5 on a different jet: the fuel dose is computed from
  those two [def: nitrousS1TotalHP, nitrousToFuelRatio].
- Wet stage with positive `Stage fuel` values assumed to be percent, or a Dry stage with g/min values: the unit
  depends on the type (see contradiction above) [help: Nitrous#Stage1/Stage1fuel].
- `Fuel off delay` and `Ign. corr off delay` left at 0: no hold after solenoid off, the case the help gives for lean
  conditions and knock [help: Nitrous#Stage1/Parameters].
- `Max MAP` at 500 kPa (the declared maximum) while the engine needs a cut: no MAP cut [def: nitrousS1MaxMAP].
- `Min TPS` below the pedal position actually used, or `If TPS released` = `Continue when throttle pressed` on a
  drag run where a lift should end the stage [def: nitrousS1MinTPS; enum: nitrousS1ThrottleReleasedBehaviour].
- `Stage activation` = `Use launch control` with `Nitrous/Stage 1/Launch control/Enable` set to `Do not use during LC`
  on stage 1: the stage waits for LC release, no prestage spool [enum: nitrousLCActivationType].
- Stage 2 on-delays edited in a project file at `nitrousS2FuelOnDelay` or `nitrousS2IgnitionOnDelay`: the menu uses the
  Stage 1 variables [menu: Nitrous/Stage 2/Parameters].
- `Short term trim` = `Use lambda target` with a leaner normal target: trim pulls the dose toward that target
  during nitrous [enum: nitrousShortTermTrimCorrModer]. `Use fixed lambda target` with the default 0.75 λ on an engine
  tuned for another target.
- Log shows `Nitrous stage 1 state` 5 (`Finished`) early while the pedal is held: max active time or max MAP ended it;
  compare `Nitrous stage 1 time` with `Max active time`, whose default is only 1.0 s (raw 10) [def: nitrousS1MaxActiveTime].
- `Nitrous fuel adder` 0 while state is 3 and the solenoid output is on: tables are zero or `Fuel on  delay` is still
  ramping [def: nitrousS1Fuel, nitrousS1FuelOnDelay].
