# EMU Black: idle control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Strategy and idle state list
- 2. Activation (menu Idle/Activation)
- 3. Target RPM, ramp down, corrections (Idle/Target)
- 4. Ignition control (Idle/Ignition)
- 5. Airflow: actuator types, PID, tables (Idle/Airflow)
- 6. Spark / Fuel cut idle
- 7. Cycling idle
- 8. Cranking and afterstart airflow
- 9. Corrections by load (AC, fan, voltage, DSG, custom)
- 10. Log channels and neighbouring status lists
- 11. Vendor tuning order
- 12. Base map observations
- 13. V2 and Classic differences
- 14. Flaws to look for

DBW throttle, characteristic and target source chain: [dbw.md](dbw.md). Cut and overrun: [fuel.md](fuel.md),
[ignition.md](ignition.md). AUX output pins: [outputs.md](outputs.md), [pinouts.md](pinouts.md). Engine start tables:
[fuel-start.md](fuel-start.md). Channel list: [log-channels.md](log-channels.md).

Raw versus displayed: project files hold raw integers, displayed = raw / `divider`. Defaults and limits in `<symbol>`
are raw as stored: `idleDBWTargetMin` default 20, divider 10, is shown as 2.0 %, matching the help remark "typically
around 2-3%" [def: idleDBWTargetMin; help: Idle#Airflow/Actuator]. Values below are displayed.

## 1. Strategy and idle state list

- Menu `Idle` with groups Activation, Cycling idle, Target, Ignition, Airflow, Spark / Fuel cut and a log group `Idle`
  [menu: Idle]. Idle RPM is held by ignition timing and by airflow (electronic throttle, stepper, PWM solenoid) [help:
  Idle#Idle].
- Primary controller is ignition timing. The airflow PID does not use the RPM error: its error is the difference
  between `Idle ignition target` and the actual idle ignition angle, so the two PIDs cooperate. For the airflow PID to
  work the ignition PID (or the correction table) must be configured as well [help: Idle#Ignition,
  Idle#Airflow/AirflowPID; pdf: migration p9-p10].
- Idle state channel `idleState` (user name "Idle state"), 3-bit [logdef: idleState]. Paramlist exactly [enum:
  idleState]:

| Value | Text | Meaning (help) |
| --- | --- | --- |
| 0 | Inactive | Activation conditions not met (PPS above threshold) or engine not running |
| 1 | Armed | PPS below activation threshold but RPM above Idle target RPM + Ramp down offset |
| 2 | Active | Closed loop: ignition and airflow control |
| 3 | Cranking | Entered when the ECU goes Inactive to Cranking |
| 4 | DBW blend | Smooth hand-over between idle throttle and pedal commanded throttle |
| 5 | Afterstart delay | After cranking, for the time in `Afterstart delay`; airflow computed as in Cranking |
| 6 | Cycling idle | Cycling idle strategy active |
| 7 | DC overriden | `Override airflow %` selected; airflow set to the override value |

  [help: Idle#Idle; enum: idleState]

- Airflow source per state [help: Idle#Idle]:
  - Inactive, engine not running, non-DBW actuator: Airflow % = 0. Inactive with engine Running: value from `Armed
    state air flow`. Electronic throttle is not controlled by idle in Inactive.
  - Cranking and Afterstart delay: from `Cranking airflow` (section 8). If the pedal exceeds `Idle Off if PPS over`
    while Cranking, state goes Inactive and DBW follows the `DBW Characteristic` table.
  - Active: ignition from the idle ignition strategy, airflow from `Active state air flow`.
  - Armed: ignition equals `Target ign. angle` unless Overrun is active, then ignition comes from Overrun; airflow
    from `Armed state air flow`.
- Open loop: when vehicle speed exceeds `Open loop over VSS` all PIDs are disabled and the strategy runs open loop
  (channel `idleForceOpenLoop`). `Clutch enables closed loop` (clutch pressed) or `Neutral enables closed loop` (gear
  neutral) return it to closed loop [help: Idle#Idle, Idle#Activation].
- The `Inactive state air flow` table (stepper position or PWM DC when idle is inactive, no effect on DBW) exists next
  to the help's statement that Inactive uses `Armed state air flow`. Which one wins for a stepper/PWM when running is
  not documented; test by logging `idleAirflow` in Inactive with different values in the two tables [help:
  Idle#Airflow/Inactivestateairflow; menu: Idle/Airflow].
- Stall saver, dashpot: not in the Idle help; decel is handled by the Ramp down offset and `Armed state air flow`. Stall
  rev limit is `engineStallRevs` in Engine start (default 60) [def: engineStallRevs; help: Enginestart].

## 2. Activation (menu Idle/Activation)

| Display name | Variable | Default | Range | Notes |
| --- | --- | --- | --- | --- |
| Activation mode | `idleEnterMode` | PPS (0) | PPS (0), Switch (1) | [enum: idleEnterMode] |
| Activation switch | `idleEnterModeFunction` | None | paramlist `switches` | used when mode is Switch; help calls it "Function" |
| Idle On if PPS below | `idleOnIfTPSBelow` | 2.0 % | 0.1 to 20.0 | divider 10 |
| Idle Off if PPS over | `idleOffIfTPSOver` | 3.0 % | 0.1 to 20.0 | divider 10; must exceed On value (hysteresis) |
| Idle On if MAP over | `idleMinMapToActivate` | 0 kPa | 0 to 100 | blocks idle during engine braking (low MAP) |
| Afterstart delay | `idleControlAfterstartDelay` | 0.5 s | 0 to 25 | divider 10 |
| Open loop over VSS | `idleOpenLoopOverVss` | 10 km/h | 5 to 400 | note trailing space in the display name |
| Clutch enables closed loop | `idleClutchEnablesClosedLoop` | off | bool | symbol has divider 10 but is a bool |
| Neutral enables closed loop | `idleNeutralEnablesClosedLoop` | off | bool | same |

[menu: Idle/Activation; def: idleEnterMode, idleEnterModeFunction, idleOnIfTPSBelow, idleOffIfTPSOver,
idleMinMapToActivate, idleControlAfterstartDelay, idleOpenLoopOverVss, idleClutchEnablesClosedLoop,
idleNeutralEnablesClosedLoop; help: Idle#Activation]

- The menu rule ties `Activation mode` = 0 to the two PPS parameters and = 1 to `Activation switch` [menu:
  Idle/Activation]. Switch mode is meant for throttle bodies with a switch and no potentiometer [help:
  Idle#Activation]. Entry conditions in help: pedal (PPS) below On threshold, RPM, VSS (open loop) and MAP. No
  RPM-above limit parameter exists in V3 (V2 has `idleControlMaxRPM`).
- `Activation switch` and `cyclingIdleActivationInput` use paramlist `switches`; its texts include Always active
  (255), Switch 1 (B10), Switch 2 (B23), Switch 3 (B36), User switch 1-8, Fn 1-12, MUX/BT/CAN switches, Clutch pedal
  (252), Brake pedal (251), Rx switch (253) [enum: switches, switchesIdle].

## 3. Target RPM, ramp down, corrections (menu Idle/Target)

Tables [menu: Idle/Target]:

- `Idle Target RPM` (`idleRPM`): 16 x 1, X axis Coolant Temp. (`cltBins`, default -40 to 110 in steps of 10 °C), RPM,
  divider 1, limits 500 to 3000 [def: idleRPM, cltBins; help: Idle#Target/IdleTargetRPM]. Colder = higher target.
  Aggressive cams, oversized injectors or a light flywheel need a higher target than stock; a higher target generally
  gives more stable idle [help: Idle#Idle].
- `Afterstart RPM increase` (`idleAfterstartRPMincrease`): 4 x 4, X Engine runtime [s] (`idleRPMIncreaseRuntimeBin`
  default 0, 20, 40, 60 s), Y Coolant Temp. (`idleRPMIncreaseCltBin` default -40, 0, 40, 90 °C), RPM, limits 0 to
  1000. Value decays to 0 with runtime [def: idleAfterstartRPMincrease, idleRPMIncreaseRuntimeBin,
  idleRPMIncreaseCltBin; help: Idle#Target/AfterstartRPMincrease].
- Help names `DSG target increase` and `DSG target correction` tables; no symbol or menu entry exists for them in 3_061
  [help: Idle#Target/DSGtargetincrease; menu: Idle/Target].

Paramblock `Parameters` [menu: Idle/Target/Parameters; help: Idle#Target/Parameters]:

| Display name | Variable | Default | Range | Effect |
| --- | --- | --- | --- | --- |
| AC idle increase value | `idleACRPMIncrease` | 0 rpm | 0 to 500 | added to target when the AC strategy is active |
| Ramp down max. offset | `idleRAMPDownOffset` | 600 RPM | 10 to 3000 | max amount above target from which Active is entered |
| Ramp down decay rate | `idleRAMPDownDecayRate` | 500 RPM/s | 50 to 3000 | how fast the offset shrinks once idle takes over |
| Ramp down delay | `idleTargetRampDelay` | 0 ms | 0 to 2000 | delays the ramp when RPM rises after closing the throttle; offset follows current RPM meanwhile |
| Increase target above VSS | `idleIncreaseTargetAboveVSS` | 255 km/h | 1 to 255 | speed that activates the target increase (255 = effectively off) |
| Above VSS target increase | `idleAboveVSSTargetIncrease` | 0 RPM | 0 to 500 | |
| Clutch pressed target increase | `idleClutchTrgtRPMIncrease` | 0 RPM | 0 to 1000 | |
| DSG(PQ35) creep target increase | `dsgIdleTargetCreepIncrease` | 200 | 0 to 500 | PQ35 only, while creeping (brake released, no throttle) |
| DSG(PQ35) creep max target RPM | `dsgIdleTargetCreepMaxTarget` | 1300 | 800 to 2500 | no creep increase above this target |

[def: idleACRPMIncrease, idleRAMPDownOffset, idleRAMPDownDecayRate, idleTargetRampDelay, idleIncreaseTargetAboveVSS,
idleAboveVSSTargetIncrease, idleClutchTrgtRPMIncrease, dsgIdleTargetCreepIncrease, dsgIdleTargetCreepMaxTarget]

- Ramp down offset mechanism: after the pedal is released the controller sits in Armed while RPM > target + offset.
  When RPM falls below that, the offset decays at the decay rate; Active is entered when the target chase catches up.
  Help: choose decay rate and delay so RPM falls in step with the offset, which avoids PID integral saturation and RPM
  dipping under target. Live value: `idleRampDownOffset` [help: Idle#Idle, Idle#Target/Parameters; logdef:
  idleRampDownOffset].

## 4. Ignition control (menu Idle/Ignition)

Paramblock `Ignition PID` [menu: Idle/Ignition/Ignition PID; help: Idle#Ignition/IgnitionPID]:

| Display name | Variable | Default | Limits | Unit |
| --- | --- | --- | --- | --- |
| Control type | `idleIgnitionControlType` | Use PID (0) | Use PID (0), Use correction table (1) | [enum: idleIgnitionType] |
| Proportional gain | `idleIgnitionKP` | 0 | 0 to 25.0 | °/RPM, divider 1024 |
| Integral gain | `idleIgnitionKI` | 0 | 0 to 25.0 | °/(RPM*s) |
| Derivative gain | `idleIgnitionKD` | 0 | 0 to 25.0 | °/(RPM/s) |
| Integral term limit min | `idleIgnitionIntegralLimitMin` | -20 ° | -100 to 0 | ° |
| Integral term limit max | `idleIgnitionIntegralLimitMax` | 20 ° | 0 to 100 | ° |

[def: idleIgnitionControlType, idleIgnitionKP, idleIgnitionKI, idleIgnitionKD, idleIgnitionIntegralLimitMin,
idleIgnitionIntegralLimitMax]

- Gains are unsigned (min 0); the sign of the correction is built in. The sign convention itself is not documented.
  With the correction table the vendor rule is: RPM error above 0 gives a negative (torque reducing) correction and
  the reverse [help: Idle#Ignition/Ignitioncorrection]. A positive PID error is therefore assumed to retard; confirm
  in a log: `idlePIDIgnCorr` should go negative when RPM is above `idleTarget`.
- All three coefficients 0 disables the PID: ignition then comes only from `Target ign. angle`. Rule: with Control
  type = Use correction table the five PID fields are greyed [help: Idle#Ignition/IgnitionPID; menu:
  Idle/Ignition/Ignition PID]. The help calls the PID the recommended method.
- Limits for the controlled angle: the final idle angle is clamped between `Min torque ign. angle` and `Max torque
  ign. angle` [help: Idle#Ignition, Idle#Ignition/Ignitioncorrection].

Tables [menu: Idle/Ignition]:

| Display name | Variable | Size, axes | Unit, default |
| --- | --- | --- | --- |
| Ignition correction | `idleIgnAngleCorrection` | 8 x 1, X RPM Error: `idleErrBins` -250, -150, -75, -25, 25, 75, 150, 250 | ° (divider 2), 0 |
| Max torque ign. angle | `idleIgnitionMaxTorqueAngleTbl` | 4 x 1, X `idleIgnitionRPMTargetBin` | °BTDC, divider 2, default 15 |
| Min torque ign. angle | `idleIgnitionMinTorqueAngleTbl` | 4 x 1, same X | °BTDC, default -5 |
| Target ign. angle | `idleIgnitionTargetTbl` | 4 x 4, X same, Y `idleIgnitionTargetCLTBins` (-30, 10, 70, 110 °C) | °BTDC, default 6 |

[def: idleIgnAngleCorrection, idleErrBins, idleIgnitionMaxTorqueAngleTbl, idleIgnitionMinTorqueAngleTbl,
idleIgnitionTargetTbl, idleIgnitionRPMTargetBin, idleIgnitionTargetCLTBins]

- The RPM axis of the three angle tables is the idle target (`logdep="idleTarget"`, defaults 1000, 1500, 2000, 2500
  RPM), although the help axis text says "Engine RPM" [def: idleIgnitionRPMTargetBin; help:
  Idle#Ignition/Targetign_angle]. RPM error = RPM minus idle target [help: Idle#Ignition/Ignitioncorrection].
- Ordering rule from the help, per cell: Min torque < Target < Max torque; target should sit about in the middle so
  advance and retard move RPM symmetrically. The target angle is typically a few degrees before TDC [help:
  Idle#Ignition/Targetign_angle, Idle#Ignition/Maxtorqueign_angle, Idle#Idle].
- Correction table applies only in the idle Active state; its output is relative to `Target ign. angle` and is then
  clamped by min/max [help: Idle#Ignition/Ignitioncorrection].

## 5. Airflow (menu Idle/Airflow)

Paramblock `Actuator` [menu: Idle/Airflow/Actuator; help: Idle#Airflow/Actuator]:

- `Actuator type` (`idleValveType`, default Disable) paramlist exactly: Disable 0, DBW 6, PWM 2, 3 Wire PWM 4, Stepper
  3, Unipolar stepper 5, On/Off 1 [enum: idleValveType]. The help text lists "2 wire PWM" and "3 Wire PWM" is the
  paramlist text for value 4; the paramlist has no 2-wire entry.
- Fields and defaults: `Frequency` (`idleFrequency`) 20 Hz, 8 to 500, PWM frequency or stepper steps per second
  (higher is faster, more step loss risk); `Stepper steps range` (`idleStepperNumSteps`) 100, 1 to 500, 0 % = step 0
  closed, 100 % = this step count; `Reverse` (`idleReverse`) stepper direction; `Solenoid output` (`idlePWMOutput`)
  and `Solenoid output 2` (`idlePWMOutput2`) from paramlist `auxOutputs` (None, Aux 1 to 6, Injector 1 to 6, HBRIDGE1
  A/B, HBRIDGE2 A/B); help says Aux 3 to 6 are typical because of built-in flyback diodes; `Invert output`
  (`idleInvertOutput`) inverts DC (20 % becomes 80 %); `Solenoid min. DC` (`idleValveMinDC`, 0) and `Solenoid max. DC`
  (`idleValveMaxDC`, 100): 0 to 100 each; `DBW target min` (`idleDBWTargetMin`, 2.0 %) throttle position at Airflow 0
  %; `DBW target max` (`idleDBWTargetMax`, 100.0 %) throttle at Airflow 100 %, must reach the cold max RPM; `Coolant
  fan DC corr.` (`idleCoolantFanCorr`, 0 to 30 %) additive airflow while the radiator fan is on; `Keep stepper powered
  above MAP` (`idleKeepSteperPowerdOverMAPValue`, 400 kPa, 20 to 700) so boost does not push the stepper shaft and
  force recalibration [def: idleFrequency, idleStepperNumSteps, idleReverse, idlePWMOutput, idlePWMOutput2,
  idleInvertOutput, idleValveMinDC, idleValveMaxDC, idleDBWTargetMin, idleDBWTargetMax, idleCoolantFanCorr,
  idleKeepSteperPowerdOverMAPValue; enum: auxOutputs].
- Airflow % 0 to 100 maps to: DBW target min to max; PWM solenoid min DC to max DC; stepper 0 to step range [help:
  Idle#Airflow/Actuator].
- Fields enabled per type (menu rules) [menu: Idle/Airflow/Actuator]:

| Type | Enabled fields |
| --- | --- |
| Disable | none |
| On/Off | Solenoid output, Invert output |
| PWM | Frequency, Solenoid output, min/max DC, Coolant fan DC corr., Invert output |
| 3 Wire PWM | as PWM plus Solenoid output 2 |
| Stepper, Unipolar stepper | Frequency, Stepper steps range, Reverse, Coolant fan DC corr., Keep stepper powered above MAP |
| DBW | DBW target min/max, Coolant fan DC corr. |

- DBW: the target is idle controlled only in states Idle and Idle blend ([dbw.md](dbw.md)). `DBW blend point`
  (`idleDBWBlendPointTbl`, 4 x 1, X CLT `idleDBWBlendXAxix` -40, 0, 40, 80, % divider 10, default 10.0) is the throttle
  position where idle is left, blended with the pedal [help: Idle#Airflow/DBWblendpoint; def: idleDBWBlendPointTbl].
  `idleDBWBlendPoint` (default 12.0 %) is in the definition and base maps without a menu entry; whether firmware reads
  it is not documented [def: idleDBWBlendPoint; maps: AUDIA3_R32_BUB_FW_3_057_V1].

Paramblock `Override` [menu: Idle/Airflow/Override; help: Idle#Airflow/Override]: `Override airflow %`
(`idleOverrideAirDC`, bool) and `Airflow %` (`idleAirDCOverrided`, 0 to 100). Sets state DC overriden and the chosen
airflow regardless of state; for PWM, 0 % = min DC and 100 % = max DC. With DBW the idle controller takes the throttle
unconditionally. Used to test valves and build the active table [help: Idle#Idle].

Paramblock `Airflow PID` [menu: Idle/Airflow/Airflow PID; help: Idle#Airflow/AirflowPID]:

| Display name | Variable | Default | Limits | Unit |
| --- | --- | --- | --- | --- |
| Proportional gain | `idleAirFlowKP` | 0 | 0 to 25.0 | %/° |
| Integral gain | `idleAirFlowKI` | 0 | 0 to 25.0 | %/(°*s) |
| Derivative gain | `idleAirFlowKD` | 0 | 0 to 25.0 | %/(°/s) |
| Integral term limit min | `idleAirFlowIntegralLimitMin` | -20 % | -100 to 0 | % |
| Integral term limit max | `idleAirFlowIntegralLimitMax` | 20 % | 0 to 100 | % |
| Output min | `idleAirPIDOutMin` | -50 % | -100 to 0 | airflow correction |
| Output max | `idleAirPIDOutMax` | 50 % | 0 to 100 | airflow correction |

[def: idleAirFlowKP, idleAirFlowKI, idleAirFlowKD, idleAirFlowIntegralLimitMin, idleAirFlowIntegralLimitMax,
idleAirPIDOutMin, idleAirPIDOutMax]. Gains are in airflow % per degree of ignition error. Airflow responds slowly;
aggressive gains oscillate RPM. Set up ignition control first [help: Idle#Airflow/AirflowPID].

Airflow tables [menu: Idle/Airflow]:

| Display name | Variable | Size, axes | Notes |
| --- | --- | --- | --- |
| Active state air flow | `idleActiveAirflow` | 8 x 5, X CLT (`cltBins8` -30, -10, 10, 30, 50, 70, 90, 110), Y Idle target (`idleTargetBins` 800, 1000, 1200, 1400, 1600 RPM) | % divider 2; the main idle table |
| Armed state air flow | `idleArmedAirFlow` | 8 x 1, X RPM (`idleRPMBins`, defaults 1000 to 8000 step 1000) | % divider 2; should lower RPM without being abrupt |
| Inactive state air flow | `idleInactiveAirFlow` | 8 x 1, X RPM | stepper position or PWM DC when Inactive; no DBW effect; default 0 |
| Airflow VE correction | `idleDCVECorrection` | 8 x 4, X Idle DC (`idleDCBin` 0 to 84 %), Y RPM (`idleDCVERPM` 500, 1000, 1500, 2000) | % divider 4 |
| PWM Batt. corr. | `idlePWMBattCorr` | 12 x 1, X battery V (`vbattVBins`, divider 37, 6 to about 17 V) | % divider 2, PWM solenoids |
| DSG airflow correction | `idleDSGTorqueCorr` | 6 x 1, X DSG torque losses % (`idleDSGTorqueLosesBin`, divider 2) | has `offset -100` |
| Custom air flow correction | `idleCustomCorrection` | 5 x 5, axes chosen by Correction X/Y axis | % , 0 = none |

[def: idleActiveAirflow, cltBins8, idleTargetBins, idleArmedAirFlow, idleRPMBins, idleInactiveAirFlow,
idleDCVECorrection, idleDCBin, idleDCVERPM, idlePWMBattCorr, vbattVBins, idleDSGTorqueCorr, idleCustomCorrection]

- `Active state air flow`: Y axis is the target RPM, X is CLT. Build it: engine cold, then for each CLT set the target
  (preferably the Y values), adjust Airflow % until RPM matches, with the ignition PID off (all gains 0) or airflow
  chosen so ignition sits at target angle; watch lambda, which must be stable. Then warm up, set several targets and
  adjust both this table and the VE map for lambda; repeat while cooling. The table must be valid across the whole RPM
  and CLT range because it drives the target ramp [help: Idle#Airflow/Activestateairflow].
- `Airflow VE correction` (also in the help as "DC VE correction", id `Airflow/DCVEcorrection`): for Alpha-N engines
  with an extra air solenoid, adds VE as a function of Airflow % because airflow no longer changes load; axes X Idle
  DC [%], Y RPM [help: Idle#Airflow/AirflowVEcorrection]. Sign and effect on fuel are not documented beyond the
  definition range (raw -120 to 120, divider 4).
- Idle fuel: no dedicated idle fuel table. Help says to fix the VE map in the idle range, use a stable lambda (lambda
  below 1 usually idles more stable), a lower lambda target or a higher idle target [help: Idle#Idle, Idle#Airflow].

## 6. Spark / Fuel cut idle (menu Idle/Spark / Fuel cut)

For engines with no extra air actuator: a small throttle opening gives too much RPM and a PID cuts events down to the
target. It disables actuator control: `Idle Air %` is set to 0 %. Spark cut leaves unburnt fuel and can foul plugs
(vendor) [help: Idle#SparkFuelcut].

- `Cut type` (`idleCutCutType`, default Disable): Disable 0, Spark 1, Fuel 2; fuel is the help's preferred method
  [enum: idleCutType; help: Idle#SparkFuelcut/Cutparameters]. The symbol declares max 1 although the paramlist reaches
  2 [def: idleCutCutType].
- `Max cut %` (`idleMaxCutPercent`, 80, 10 to 100) maximum share of events cut.
- Cut PID: `Proportional gain` `idleCutKP` (%/RPM), `Integral gain` `idleCutKI` (%/(RPM*s)), `Derivative gain`
  `idleKD` (%/(RPM/s), note the vendor name lacks "Cut"), all default 0, 0 to 25.0; `Integral term limit min/max`
  `idleCutIntegralLimitMin/Max` default -5 and 10, range -100 to 100 [def: idleCutKP, idleCutKI, idleKD,
  idleCutIntegralLimitMin, idleCutIntegralLimitMax, idleMaxCutPercent; menu: Idle/Spark / Fuel cut].
- Channel `idleIgnCutPercent` ("Idle cut percent") [logdef: idleIgnCutPercent]. Cut sources show as `Idle` (2) in
  `injCutSrc` and `sparkCutSrc` [enum: injCutSrc, sparkCutSrc].

## 7. Cycling idle (menu Idle/Cycling idle)

Raises RPM cyclically to a cut level then cuts until a resume level, to increase water pump flow (and, with spark cut,
flush fuel through the chamber). Activated by an input or function (for example CLT above 103 C); overrides the idle
configuration and sets state Cycling idle [help: Idle#Cyclingidle].

| Display name | Variable | Default | Range |
| --- | --- | --- | --- |
| Activation input | `cyclingIdleActivationInput` | None | paramlist `switches` |
| Mode | `cyclingIdleMode` | Cut fuel (0) | Cut fuel 0, Cut spark 1 [enum: cyclingIdleMode] |
| Cut RPM | `cyclingIdleRPMCut` | 3000 | 1000 to 6000 |
| Resume RPM | `cyclingIdleRPMResume` | 1500 | 500 to 6000 |
| Cut fuel offset | `cyclingIdleFuelCutOfs` | 300 RPM | 0 to 6000 |
| Fuel enrichment | `cyclingIdleFuelEnrichment` | 0 % | -90 to 100 |
| Ignition angle | `cyclingIdleIgnitionAngle` | 10 °BTDC (divider 2) | 0 to 30 |
| Airflow % | `cyclingIdleAirflow` | 60 % | 0 to 100 |
| Apply airflow % directly to DBW | `cyclingIdleAirflowApplyToDBW` | off | bool |

[def: cyclingIdleActivationInput, cyclingIdleMode, cyclingIdleRPMCut, cyclingIdleRPMResume, cyclingIdleFuelCutOfs,
cyclingIdleFuelEnrichment, cyclingIdleIgnitionAngle, cyclingIdleAirflow, cyclingIdleAirflowApplyToDBW; menu:
Idle/Cycling idle]

- RPM can exceed Cut RPM (mixture in the manifold still burns): tune Cut and Resume on the engine. In Cut spark mode
  `Cut fuel offset` cuts fuel that many RPM above Resume RPM to reduce pops; the menu rule relates Cut fuel offset and
  Fuel enrichment to Mode = Cut spark (1) [help: Idle#Cyclingidle; menu: Idle/Cycling idle].
- With DBW, `Apply airflow % directly to DBW` opens the throttle equal to Airflow %; otherwise throttle runs from DBW
  target min (0 %) to DBW target max (100 %) [help: Idle#Cyclingidle].
- Related channels: `fuelCorrCyclingIdle` ("F.Cycling idle correction"); `injCutSrc2` "Cycling idle" (2) and
  `sparkCutSrc` "Cycling idle" (11) [logdef: fuelCorrCyclingIdle; enum: injCutSrc2, sparkCutSrc].

## 8. Cranking and afterstart airflow

- `Cranking airflow` (`idleCrankingDC`) is in menu Engine start/Cranking, not in Idle: 4 x 1, X CLT (`cltBins4` -40,
  0, 70, 110 °C), %, divider 2, default 50 %. Applies in Cranking and Afterstart delay. DBW: 0 % = `DBW target min`,
  100 % = `DBW target max` [menu: Engine start/Cranking; def: idleCrankingDC, cltBins4; help:
  Enginestart#Cranking/Crankingairflow]. See [fuel-start.md](fuel-start.md).
- Afterstart: `Afterstart delay` holds the cranking airflow; the `Afterstart RPM increase` table raises the target.

## 9. Corrections by load

- AC: `AC idle increase value` (target) and Custom correction with Activation input `AC` (`switchesIdle` value 254);
  help example is more airflow with the compressor on [enum: switchesIdle; help: Idle#Airflow/Customcorrection].
- Radiator fan: `Coolant fan DC corr.` (additive airflow). Voltage: `PWM Batt. corr.`. VSS and clutch: target
  increases (section 3). DSG: `DSG airflow correction` and PQ35 creep increase. Power steering: nothing in the Idle
  menu; use Custom correction with a function.

Custom correction (menu Idle/Airflow/Custom correction, only in Idle Active state): `Activation intput` (sic,
`idleDCCorrActivationInput`, paramlist `switchesIdle`, default None), `Correction X axis` and `Correction Y axis`
(`idleDCCorrXAxisType` default CLT 2, `idleDCCorrYAxisType` default Idle target 113, paramlist `pwm2AxisType`, 66
entries: MAP, TPS, CLT, IAT, analog, RPM, VSS, Boost, Idle target and others), `Correction type`
(`idleDCCorrBehaviour`, Scale 0 or Add 1 [enum: correctionType]). Scale multiplies the calculated DC, Add adds the
table value [help: Idle#Airflow/Customcorrection, Idle#Airflow/Customairflowcorrection; def:
idleDCCorrActivationInput, idleDCCorrXAxisType, idleDCCorrYAxisType, idleDCCorrBehaviour; enum: pwm2AxisType]. Table
`Custom air flow correction` axes bins `idleCustomCorrX` (CLT 0 to 48) and `idleCustomCorrY` (800 to 1600): bin values
do not follow the chosen axis type automatically; set them to match [def: idleCustomCorrX, idleCustomCorrY].

## 10. Log channels and neighbouring status lists

Idle log group items in order [logdef: Idle group, presets Idle]: `idleControlActive`, `idleState`, `idleTarget`,
`RPM`, `idleRampDownOffset`, `idleEffectiveDC`, `idleAirflow`, `idleStep`, `curentPIDCorrection`,
`idleCustomAirflowCorr`, `idleIsCustomAirflowCorrActive`, `idleIgnTarget`, `idlePIDIgnCorr`, `idleIgnCutPercent`,
`idleForceOpenLoop`.

Storage and scaling [logdef: idleControlActive, idleState, idleTarget, idleRampDownOffset, idleAirflow, idleEffectiveDC,
idleStep, curentPIDCorrection, idleIgnTarget, idlePIDIgnCorr, idleIgnCutPercent, idleCustomAirflowCorr,
idleIsCustomAirflowCorrActive, idleForceOpenLoop; help: Idle#logGroup_Idle, MiscElements#log_Idle]: `idleState` ubyte:3;
`idleTarget` word rpm; `idleRampDownOffset` word RPM; `idleAirflow` "Idle air %" and `idleEffectiveDC` "Idle effective
DC" ubyte divider 2 %; `idleStep` "Idle motor step" ubyte, capped at 255; `curentPIDCorrection` "Idle PID air %
correction" sword divider 16; `idleIgnTarget` "Idle ignition target" sbyte divider 2 °BTDC; `idlePIDIgnCorr` "Idle
ignition correction" sbyte divider 2 °; `idleIgnCutPercent` "Idle cut percent" ubyte %; `idleCustomAirflowCorr` "Idle
airflow custom corr." sbyte; `idleControlActive`, `idleIsCustomAirflowCorrActive` ("Idle airflow custom corr. active")
and `idleForceOpenLoop` ("Idle force open loop") are yes/no.

- Help wording conflicts: it says `idleControlActive` is Yes when the state is Inactive (reads inverted vs the name);
  `curentPIDCorrection` is described as airflow correction in most places but as ignition correction in the Idle log
  group item; the main help names the channel "Idle PID airflow % correction", the definition "Idle PID air %
  correction"; `idleEffectiveDC` is "Idle effective DC %" in text. Verify from a log: with the airflow PID gains 0
  `curentPIDCorrection` stays 0 [help: Idle#Idle, Idle#logGroup_Idle].
- Other places that name idle: `overrunStatus` 5 "Blocked by idle"; `dbwTargetSource` 2 "Idle", 3 "Idle blend"; cut
  sources `Idle` (2); `pidDebug` options idle ignition 3, idle airflow 4, idle cut 5 [enum: overrunStatus,
  dbwTargetSource, injCutSrc, sparkCutSrc, pidDebug]. Preset "Idle" in the log definition also pulls `wboLambda`,
  `lambdaTarget`, `ignAngle` [logdef: preset Idle].

## 11. Vendor tuning order

[help: Idle#Idle] (ten steps, paraphrased): (1) set Activation, Off threshold above On, defaults acceptable; (2) fill
`Idle Target RPM` (colder = higher) and `Afterstart RPM increase`; (3) fill `Target ign. angle` (a few degrees BTDC,
symmetric response) with all ignition PID gains 0; (4) pick the actuator and check it gives enough air for cold max
RPM and does not stall at minimum (DBW target min/max or solenoid min/max DC); (5) use the Override airflow, log RPM
against CLT and Airflow %; (6) fill `Active state air flow` so changing the target makes RPM follow without PIDs; (7)
if unstable, fix fuel in the idle region, use a lower lambda target or raise the idle target; (8) tune `Armed state
air flow`: if RPM does not fall and state stays Armed, reduce its values; (9) with throttle taps in neutral, tune Ramp
down decay rate and Ramp down delay so RPM falls in step with the offset; (10) set the ignition PID last of all,
defaults a good start, and the airflow PID only after it. The base state should hold idle without PID; PIDs correct
for CLT and load changes. Instability with constant airflow means fuel or injection problems, which PIDs cannot fix.

## 12. Base map observations

`AUDIA3_R32_BUB_FW_3_057_V1` (Audi A3, DBW, DQ250) [maps: AUDIA3_R32_BUB_FW_3_057_V1]; vendor values for one car:

- `idleValveType` DBW (6), activation 2.0 / 3.0 %, Min MAP 10 kPa, DBW target 2.0 to 100.0 %, `idleDBWBlendPoint` 11.0
  % and blend table 11.0 % at all four CLT points.
- Idle target 1200 RPM from -40 to 30 C, 1160 at 40, 1090 at 50, 927 at 60, 800 from 70 C. Active airflow row for the
  800 RPM target 36.5 % at -30 C down to 21.5 % at 110 C. Cranking airflow 30, 30, 20, 20 %. Afterstart increase 100,
  60, 40, 0 RPM at 0, 2, 3, 5 s in every CLT row. Armed and Inactive tables equal: 15 % at 2000, 2570, 3141 RPM, 10 %
  above.
- Ignition PID kP 0.030, kI 0.020, kD 0, limits +/-10 °; Target 10 °, Min 0 °, Max 20 °. Airflow PID gains 0, output
  +/-20 %. Ramp down max. offset 500, decay 650 RPM/s. Cut type Disable.

## 13. V2 and Classic differences

V3 idle was redesigned; V2 and Classic idle has a different structure [pdf: migration p9-p10].

- V2 menu `Idle`: paramblocks Parameters, PID control, Ignition control, 15 tables (Classic 13). No state list and no
  Armed/Active/ramp offset logic [menu2: Idle; menu1: Idle]. Log channels in V2 and Classic: `idleControlActive`,
  `idleTarget`, `idleDC` ("Idle Valve DC"), `idleStep`, `idleAngleCorr`, `curentPIDCorrection` ("Idle PID DC
  Correction", divider 1), `idleIgnCutPercent`; no `idleState` [logdef2: idleTarget, idleDC, idleAngleCorr,
  curentPIDCorrection, idleControlActive; logdef1: idleDC, idleAngleCorr].
- `idleValveType` in both: Disable 0, On/Off 1, PWM 2, Stepper 3, 3 Wire PWM 4, Unipolar stepper 5, DBW 6, Ignition
  cut 7, 3 Wire PWM no spring 8, Fuel cut 9; 10 and 11 are "Not supported from version 2.111" in V2 and "S65B40
  control module" / "S65B40 VDO idle throttle" in Classic [enum2: idleValveType; enum1: idleValveType]. Ignition and
  fuel cut are valve types with tables `Idle ign. cut` (`idleIgnitionCutPercent`) and `Idle fuel cut`
  (`idleFuelCutPercent`), X RPM error [help2: idle_idleign_cut.html, idle_idlefuelcut.html].
- Base table `Idle ref table` (`idleDCREF`), DC by CLT: V2 8 x 5 (`cltBins8` by `idleTargetBins`, divider 1), Classic
  16 x 1 by `cltBins`. Stepper position is DC x steps range, DBW is DC x DBW idle range. `Idle RPM ref` (`idleRPMREF`,
  20 points over `rpmBins`) is the DC when idle is not active, like V3 Armed/Inactive tables [def2: idleDCREF,
  idleRPMREF; def1: idleDCREF; help2: idle_idleRefTable.html, idle_idleRPMRef.html].
- Activation: `Idle On if TPS below` 3 %, `Idle Off if TPS over` 4 % (divider 1, 1 to 100), `Minimum MAP`, `Idle
  control max RPM` 3000 (max 20000 V2, 18000 Classic); V3 has no max RPM parameter [def2: idleOnIfTPSBelow,
  idleOffIfTPSOver, idleMinMAP, idleControlMaxRPM; def1: idleControlMaxRPM].
- PID acts on RPM error and valve DC, not on ignition error: `Enable PID control` (`idlePIDEnable`, default off V2, on
  Classic), `kP` `idleP` (divider 2, 10), `kI` `idleI` (divider 4, 1), `kD` `idleD` (divider 4), `Integral limit+/-`
  (20/10; divider 4 V2, 1 Classic), `Max feedback +/-` 5 %, `Deadband RPM` 30, `Delay to activate`; V2 only `Update
  interval` 200 ms and `Use Virt. out3 to activate PID` (both symbols still exist in V3, no menu entry) [def2: idleP,
  idleI, idleD, idleIntWindup, idleFeedbackPlus, idleDeadband, idlePIDEnable, idlePIDUpdateInterval; def1:
  idlePIDEnable, idleIntWindup; help2: idle_PIDControl.html].
- Ignition control: bools `Enable ignition control`, `Use correction table`; `Max ignition advance/retard` 0 to 15 °
  (5), `Ignition angle change rate` (engine cycles per degree, 20), `Delay to activate`; tables `Idle ign. corr.`
  (`idleIgnAngleCorrection`, same 8 RPM error bins as V3) and `Idle ign. vs CLT` (`ignIdleCLTTrim`, 16 x 1, active
  only in idle control) [def2: idleIgntionCtrl, idleIgnUseTable, idleIgnMaxAdvance, idleAngleChangeRate, idleErrBins,
  ignIdleCLTTrim; help2: idle_ignitioncontrol.html, idle_idleign_vsCLT.html].
- Afterstart by parameters `Afterstart RPM increase` (`idleAfterstartAdd` 200), `Afterstart DC increase`, `Afterstart
  duration`, `Afterstart release rate` and table `Afterstart DC scl.`; cranking by one `DC during cranking`
  (`idleCrankingDC`, 0 to 100 %) [def2: idleAfterstartAdd, idleAfterstartDCScale, idleCrankingDC; def1: same].
- Also in V2/Classic: `Increase idle above VSS`/`VSS idle increase value`, `Activation target increase`/`DC
  increase`/`increase duration`, `AC correction`, `Analog in corr.` with `Idle corr. analog input`, `DC error corr.`
  (simplified DC by RPM error), `DC VE correction` [help2: idle_parameters.html, idle_ACCorrection.html,
  idle_analoginCorr_.html, idle_dcErrorcorr_.html]. V2 only: `Idle DC vs IAT`, `Enable virtual target` (max 300 RPM,
  ramp 50 RPM/s), `Use as secondary throttle`, `Clamp DBW pos when exit idle`, `DSG DC correction` [menu2: Idle].
- Absent in V2/Classic: cycling idle, open-loop-over-VSS, clutch and neutral closed loop, custom correction [menu2:
  Idle]. Migrating: rebuild targets, active table and angle tables; see [migration-v2-v3.md](migration-v2-v3.md).

## 14. Flaws to look for

- `Idle Off if PPS over` not above `Idle On if PPS below`: no hysteresis, state chatter between Inactive and Armed.
- All ignition PID gains 0 with Control type Use PID and airflow PID gains non-zero: the airflow error is the ignition
  error, which then never moves.
- `DBW target max` too low for the cold target, or `DBW target min` far from 2 to 3 %: Active table saturates.
- `Armed state air flow` too high: `idleState` sticks at 1 (Armed) with RPM above target + offset after release.
- Ramp down decay rate far from the real RPM fall: `idleRampDownOffset` hits 0 while RPM is above `idleTarget`.
- `Activation mode` Switch with `Activation switch` None: idle never activates. `Override airflow %` left on: state DC
  overriden (7), idle owns the DBW throttle.
