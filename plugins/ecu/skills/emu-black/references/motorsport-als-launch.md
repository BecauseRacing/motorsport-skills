# EMU Black: Sport strategies, launch control and ALS

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Scope and conventions
- Launch control
- ALS (anti-lag)
- Log channels and state lists (launch, ALS)
- V2 and Classic differences
- Flaws to look for

Other Sport strategies (rolling start, pit limiter, shift light, trans brake, cross-strategy priority):
[motorsport.md](motorsport.md). Gear shift, gearbox, differential: [gearbox.md](gearbox.md).
Switch names in every "Activation input": [inputs-switches.md](inputs-switches.md).

## Scope and conventions

- All Sport items sit in the top-level menu item `Sport` [menu: Sport]. Launch is `Sport/Launch ctrl.`, ALS is `Sport/ALS`.
- Values below are file values: displayed = file value / divider; definition `min`, `max` and `default` are file values too
  (`lcPrestageTimeout` 4..80 at divider 4 = 1..20 s) [def: lcPrestageTimeout]. Tables are hex words, negatives written `-A`
  [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `offset="-100"` on a project table (`lcFuelEnrichment`) is not applied to the display: the file already holds the displayed %,
  0 = no correction; `min`/`max` 50..200 bound (file value + 100), so the usable range is -50..100 % [def: lcFuelEnrichment].
  The Audi map holds 3 (+3 %) in every cell [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Switch-type inputs use paramlist `switches` (full list with numbers in [motorsport.md](motorsport.md)) [enum: switches].
- Help text for launch control describes parameters that are not in the 3.061 definition (see Flaws). Where they differ, the 3.061 definition and menu rule.
- Rotary selectors use paramlist `rotarySwitches`: Not assigned 0, Rotary switch 1-5, CAN 1-4 (10-13), BT 1-4 (20-23) [enum: rotarySwitches].

## Launch control

### Enable and activation

No enable checkbox. The strategy runs when `Activation input` (lcActivationInput, `switches`, default 0 = None) is active.
Choose `Always active` (255) to use only the pedal and speed conditions: the help says it can then start whenever the car is stationary
and the pedal is above the activate threshold; with a switch it additionally needs the switch [help: Sport#Launchctrl_; def: lcActivationInput].
The speed limit in the definition is `Max VSS` (default 1 km/h) [def: lcMaxVSS].
The Audi map uses value 24 (Fn 5) [maps: AUDIA3_R32_BUB_FW_3_057_V1; enum: switches].

Conditions (menu `Sport/Launch ctrl./Parameters`) [menu: Sport/Launch ctrl./Parameters; def: lcActivateOverPPS]:

| Display name | Variable | Unit, range | Default | Meaning [help: Sport#Launchctrl_/Parameters] |
| --- | --- | --- | --- | --- |
| Activation input | lcActivationInput | switches | 0 None | method of activation |
| RPM target selector | lcRPMTargetSelector | rotarySwitches | 0 Not assigned | rotary that picks a column of the RPM target table; Not assigned = first column |
| Boost target selector | lcBoostTargetSelector | rotarySwitches | 0 | same for the Boost target table |
| Use clutch switch to deactivate | lcUseClutchSwitchToDeactivate | bool | 0 | clutch pedal press deactivates |
| Cut type | lcCutType | cutType: Spark 0, Fuel 1 | 0 Spark | cut used by the RPM limiter (spark or injection cut) [enum: cutType] |
| Activate above pedal pos. | lcActivateOverPPS | %, 15..100 | 70 | pedal above this allows activation |
| Deactivate under pedal pos. | lcActivateUnderPPS | %, 10..90 | 50 | pedal below this deactivates |
| Target - RPM delta to activate | lcRPMActivationDelta | RPM, 200..3000 | 2000 | activation once RPM is above (RPM target minus delta) |
| Max EGT | lcMaxEGT | C, 100..1200 | 950 | above: cannot activate, running strategy is interrupted |
| Min CLT | lcMinCLT | C, 10..90 | 60 | below: cannot activate |
| Max CLT | lcMaxCLT | C, 10..200 | 100 | above: cannot activate, running strategy is interrupted |
| Max VSS | lcMaxVSS | km/h, 0..50 | 1 | above: cannot activate, running strategy is interrupted |
| Activation delay | lcActivationDelay | divider 250, s, raw 0..250 (0..1 s) | 0 | time spent in Wait for activation |
| Deactivation delay | lcDeactivationDelay | divider 250, s, raw 0..250 (0..1 s) | 0 | time spent in Wait for exit |

All rows [def: lcActivateOverPPS, lcActivateUnderPPS, lcRPMActivationDelta, lcMaxEGT, lcMinCLT, lcMaxCLT, lcMaxVSS, lcActivationDelay,
lcDeactivationDelay, lcCutType]. Two menu rules veto an Activate above value lower than Deactivate under (and the reverse), so
the activate threshold cannot be below the deactivate threshold [menu: Sport/Launch ctrl./Parameters].
Audi map: activate 60 %, deactivate 50 %, RPM delta 500, others default [maps: AUDIA3_R32_BUB_FW_3_057_V1].
The EGT limit of `Engine protection/EGT Alarm/EGT temperature ALS LC` (egtAlarmTemperatureALSLC, C, 100..1500, default 950) is a separate alarm
limit "during ALS and LC" [menu: Engine protection/EGT Alarm; def: egtAlarmTemperatureALSLC; help: Engineprotection]. It only signals
(output or CEL), it cuts nothing: [protection.md](protection.md) section 10.

### State machine (channel LC state)

| Value | State | Meaning [help: Sport#Launchctrl_; enum: lcState] |
| --- | --- | --- |
| 0 | Inactive | not active |
| 1 | Wait for activation | after the activation condition, for the Activation delay |
| 2 | Active prestage | prestage phase (only when Prestage is enabled) |
| 3 | Active | holds the RPM target |
| 4 | Wait for exit | after deactivation, for the Deactivation delay |
| 5 | Exit | ignition angle restored, cut removed, DBW opened to the pedal-derived position |

Order of events: activation condition met -> Wait for activation -> (Prestage) -> Active -> deactivation or lost condition (CLT, EGT, VSS) -> Wait for exit
-> Exit -> Inactive. A condition lost while Active sends the strategy to Wait for exit [help: Sport#Launchctrl_].
The Prestage phase ends when boost reaches `Prestage/Boost target` or when the Timeout elapses, whichever is first [help: Sport#Launchctrl_/Prestage].

### Prestage (menu Sport/Launch ctrl./Prestage)

First stage of launch, with its own targets, to build boost before the main stage; the guide pairs it with nitrous for fast boost build [help: Sport#Launchctrl_/Prestage; pdf: migration p14].

| Display name | Variable | Unit, range | Default |
| --- | --- | --- | --- |
| Enable | lcPrestageEnable | bool | 0 |
| Boost target | lcPrestageBoostTarget | kPa g, 0..1200 | 100 |
| Timeout | lcPrestageTimeout | divider 4, s, raw 4..80 (1..20 s) | 16 (4 s) |
| RPM target | lcPrestageRPM | RPM, 1000..15000 | 5000 |
| Ignition angle | lcPrestageIgnAngle | divider 2, deg, raw -60..20 | 0 |
| Fuel enrichment | lcPrestageFuelEnrich | %, -50..100 | 0 |
| Cylinder cut | lcPrestageCylCut | %, 0..100 | 20 |
| DWB target (sic) | lcPrestageDBWTarget | %, 0..100 | 60 |

[def: lcPrestageEnable, lcPrestageBoostTarget, lcPrestageTimeout, lcPrestageRPM, lcPrestageIgnAngle, lcPrestageFuelEnrich, lcPrestageCylCut,
lcPrestageDBWTarget; menu: Sport/Launch ctrl./Prestage]. Nitrous stage 1 can be set to run only in LC prestage or during all of LC: see [nitrous.md](nitrous.md)
[help: Nitrous#Stage1/Launchcontrol].

### Exit (menu Sport/Launch ctrl./Strategy exit)

| Display name | Variable | Unit | Default |
| --- | --- | --- | --- |
| Ignition restore rate | lcExitIgnRestoreRate | divider 10, deg per rev, raw 0..250 | 50 (5.0) |
| Throttle speed limit | lcThrottleSpeedLimit | paramlist throttleSpeedLimit | 0 No limit |

[def: lcExitIgnRestoreRate, lcThrottleSpeedLimit; menu: Sport/Launch ctrl./Strategy exit]. `throttleSpeedLimit` lists No limit, then 50 %/s steps of 50
to 1000 %/s (values 1..20), then 1100, 1200, 1300 %/s (values 22, 24, 26); the variable's `max` is 20 [enum: throttleSpeedLimit; def: lcThrottleSpeedLimit].
In the Exit state the throttle opens to the pedal-derived position at that speed limit [help: Sport#Launchctrl_/Strategyexit].

### Tables (menu Sport/Launch ctrl.)

| Display name | Variable | Axes | Cells | Default | Unit |
| --- | --- | --- | --- | --- | --- |
| RPM target | lcRPMTarget | X = rotary position (rotarySwitchBins) | 10 | 4000 (0xFA0) each, raw 2000..15000 | RPM |
| Boost target | lcBoostTarget | X = rotary position | 10 | 40 each, 0..800 | kPa g |
| Ignition angle | lcIgnitionAngleTable | X = RPM target (lcDBWTargetRPMBins) | 5 | raw -10 (-5 deg), divider 2, raw -60..20 | deg |
| Fuel enrichment | lcFuelEnrichment | X = RPM target (lcDBWTargetRPMBins) | 5 | 0 = no correction (offset -100; usable -50..100) | % |
| DBW target | lcDBWTargetTable | X = RPM target, Y = Boost target (lcDBWBoostBins) | 5 x 4 | 60 | % |

[def: lcRPMTarget, lcBoostTarget, lcIgnitionAngleTable, lcFuelEnrichment, lcDBWTargetTable; menu: Sport/Launch ctrl.].
Bins: `lcDBWTargetRPMBins` 2000, 3000, 4000, 5000, 6000 RPM; `lcDBWBoostBins` 0, 20, 40, 60 kPa g [def: lcDBWTargetRPMBins, lcDBWBoostBins].
- RPM target and Boost target: the selector rotary picks the column; with the selector Not assigned the first column is used [help: Sport#Launchctrl_/RPMtarget, Sport#Launchctrl_/Boosttarget].
  The Boost target table replaces the boost target of the boost control strategy while LC runs [help: Sport#Launchctrl_/Boosttarget]; see [boost.md](boost.md).
- Ignition angle: base ignition advance for a given RPM target; the help adds that an Ignition PID modifies it, but that PID left the definition after 3.056
  [help: Sport#Launchctrl_/Ignitionangle]. The log channel is in deg BTDC [logdef: lcIgnRetard].
  Whether the value is absolute or relative to the main ignition table is not documented for 3.061 (ALS has an explicit mode; launch has none).
  Test: log `LC ignition angle` against `Ignition angle` while the strategy is Active.
- Fuel enrichment: enrichment or lean-out versus RPM target [help: Sport#Launchctrl_/Fuelenrichment].
- DBW target: throttle with an electronic throttle, versus RPM target and boost target [help: Sport#Launchctrl_/DBWtarget]; see [dbw.md](dbw.md).
- The "Cylinder cut" table of the help (`Launchctrl_/Cylindercut`, `lcCylinderCutTable`) is not in 3.061; last defined in 3.056 [help: Sport#Launchctrl_/Cylindercut].
Audi map: RPM target 4000 in every column; Boost target 64 kPa g in column 0 and 40 kPa g in the others; ignition angle raw 10 (+5 deg) in all five cells;
fuel enrichment 3; DBW target rows 50, 50, 40, 20, 20 %, equal in every boost row [maps: AUDIA3_R32_BUB_FW_3_057_V1].
Data order inside a table: X fastest, row 0 = first Y bin (checked on all readable base maps by the script author).

### How the RPM is held

Launch (and rolling start) use the rev limiter mechanism: while active, the rev limiter takes its parameters from the launch settings and the log shows
`Rev limiter target source` = Launch control (value 9) and `Active rev limiter` = Launch control (value 4) [help: Ignition#Revlimiters; enum: revLimiterSource, activeRevLimiter].
The cut type is `Cut type` (spark or fuel) [help: Sport#Launchctrl_/Parameters]. Fuel-cut and spark-cut source bitfields flag it as LC (mask 4, list value 3) [help: Functions].
Not documented for 3.061: any control range, cut percentage or PID gain for this limiter.
Help-only settings (the V3 help still describes them; absent from `version3_061.xml`, last defined in `version3_056.xml`): Cut PID
(`lcCutKP`, `lcCutKI`, `lcCutKD`, `lcCutIntegralLimitMin`, `lcCutIntegralLimitMax`, `lcCutIntegralLimitMaxRate`, `lcCutOutputMax`), Ignition PID
(`lcIgnKP`, `lcIgnKI`, `lcIgnKD`, `lcIgnIntegralLimitMin`, `lcIgnIntegralLimitMax`, `lcIgnIntegralLimitMaxRate`, `lcIgnOutputMin`, `lcIgnOutputMax`),
`Exit ign. angle` (lcExitIgnAngle), `Exit cut percent` (lcExitCutPercent), `Cut restore rate` (lcExitCutRestoreRate) and the Cylinder cut table
[help: Sport#Launchctrl_/CutPID, Sport#Launchctrl_/IgnitionPID, Sport#Launchctrl_/Strategyexit]. The help's statement that LC holds RPM with a PID
controller dates from those versions [help: Sport#Launchctrl_].
The held target is logged as `LC RPM target` (lcRPMTarget) [logdef: lcRPMTarget].

### What overrides what

- Boost target: launch table replaces boost control target [help: Sport#Launchctrl_/Boosttarget].
- DBW: in the DBW target priority list Launch control ranks below Rev limiters, Gear cut, CAN control, Rev matching, DSG blip and Overrun, and above ALS,
  Cruise control, Rolling launch control, Flat shift, Idle, Idle blend and the Target table [help: DBW]. Source enum: Launch control = 6 [help: Functions].
- Ignition correction flag `I.LC correction` marks an active launch correction [logdef: ignLCCorr].

## ALS (anti-lag)

### Activation and state machine (channel ALS state)

The strategy keeps the turbo spinning with the throttle closed: with DBW it controls the throttle, with a kicker or solenoid it adds air, with a mechanical throttle it
needs a partly open throttle (then idle must use cycling idle or cut idle) [help: Sport#ALS]. Late combustion is made by ignition retard plus cut [help: Sport#ALS].
Boost measured behind a part-open throttle reads far lower than upstream of it, so the help prefers a pre-throttle boost sensor [help: Sport#ALS].

| Value | State | Meaning [help: Sport#ALS; enum: alsStatus] |
| --- | --- | --- |
| 0 | Disable | not switched on by the user input |
| 1 | Not armed | switched on, must arm: RPM above Arming above RPM and PPS above Arming above PPS |
| 2 | Armed | goes Active when PPS falls below Activate below PPS |
| 3 | Active | ends when PPS exceeds (Activate below PPS + Activation PPS hysteresis), at Max duration, or at CLT or EGT limits |
| 4 | Exit | ignition angle and cut restored; then back to Not armed |
| 5 | Inactive above CLT | CLT above Max CLT: no activation, immediate exit |
| 6 | Inactive below CLT | CLT below Min CLT: same |
| 7 | Inactive above EGT | highest connected EGT above Max EGT: same |
| 8 | Inactive below VSS | speed below Min VSS: same |

Exit goes to Not armed as soon as the ignition angle is restored and the cut is 0 % [help: Sport#ALS/Strategyexit].
`Min RPM`: below it the strategy is deactivated, and it must be set lower than Arming above RPM [help: Sport#ALS/Parameters].

### Parameters (menu Sport/ALS/Parameters)

| Display name | Variable | Unit, range | Default |
| --- | --- | --- | --- |
| Activation input | alsActivationInput | switches | 0 None |
| Tables switch | alsTblSwitch | switches (picks table set 1 or 2) | 0 |
| Actuator type | alsActuatorType | paramlist alsActuatorType | 0 None / Mechanic throttle |
| Actuator output | alsActuatorOuptut (sic) | auxOutputsIgnitionCanDash | 0 None |
| Cut type | alsCutType | Spark cut 0, Fuel cut 1 | 0 |
| Arming above PPS | alsArmingPPS | %, 5..90 | 70 |
| Arming above RPM | alsArmingRPM | RPM, 500..6000 | 2000 |
| Activate below PPS | alsActivationPPS | %, 1..50 | 20 |
| Activation PPS hysteresis | alsDeactivationPPSHyst | %, 1..20 | 5 |
| Min RPM | alsMinRPM | RPM, 500..6000 | 1800 |
| Min CLT | alsMinCLT | C, 0..300 | 80 |
| Max CLT | alsMaxCLT | C, 50..300 | 110 |
| Max EGT | alsMaxEGT | C, 500..1200 | 855 |
| Min VSS | alsMinVSS | km/h, 0..255 | 5 |
| Max duration | alsMaxDurationTime | divider 10, s, raw 5..150 (0.5..15 s) | 30 (3.0 s) |
| Override boost target | alsOverrideBostTarget (sic) | bool | 0 |
| Boost target | alsBostTarget (sic) | kPa g, 0..255 | 30 |
| Ignition control mode | alsIgnAngleMode | Relative 0, Absolute 1 | 0 Relative |
| X axis ign corr. and cyl cut | alsUsePPSAsXAxis | TPS 0, PPS 1 | 0 TPS |

[def: alsActivationInput, alsTblSwitch, alsActuatorType, alsActuatorOuptut, alsCutType, alsArmingPPS, alsArmingRPM, alsActivationPPS, alsDeactivationPPSHyst, alsMinRPM,
alsMinCLT, alsMaxCLT, alsMaxEGT, alsMinVSS, alsMaxDurationTime, alsOverrideBostTarget, alsBostTarget, alsIgnAngleMode, alsUsePPSAsXAxis; menu: Sport/ALS/Parameters;
enum: alsActuatorType, alsCutType, alsIgnAngleMode, alsPPSorTPS].
Menu rules grey Boost target unless Override boost target is set, and grey Actuator output unless Actuator type is Throttle kicker (2) [menu: Sport/ALS/Parameters].
`alsActuatorType` and `alsActuatorOuptut` carry unit kPa g in the definition, a vendor leftover [def: alsActuatorType, alsActuatorOuptut].
Audi map: every ALS parameter at its default, Activation input None, so ALS is off [maps: AUDIA3_R32_BUB_FW_3_057_V1].

Actuator options [help: Sport#ALS/Parameters]:
- None / Mechanic throttle: a partly open mechanical throttle; the partly open position must read 0 % TPS; idle then needs cycling idle or cut idle.
- DBW: the strategy takes the electronic throttle; "the preferred method".
- Throttle kicker: `Actuator output` drives a kicker or an additional air solenoid. The output list includes the six ignition outputs [enum: auxOutputsIgnitionCanDash].
`Override boost target` replaces the boost controller's target with `Boost target` while ALS is active [help: Sport#ALS/Parameters]; see [boost.md](boost.md).
`Ignition control mode`: Relative = the table value modifies the angle from the Ignition angle table; Absolute = the table value is the final angle [help: Sport#ALS/Parameters].

### Exit (menu Sport/ALS/Strategy exit)

| Display name | Variable | Unit | Default |
| --- | --- | --- | --- |
| Exit ign. angle | alsExitIgnAngle | divider 2, deg BTDC, raw -80..30 | -10 (-5 deg) |
| Ignition restore rate | alsExitIgnRestoreRate | divider 2, deg per rev, raw 1..100 | 8 (4.0) |
| Exit cut percent | alsExitCutPercent | %, 0..100 | 30 |
| Cut restore rate | alsExitCutRestoreRate | % per rev, 1..100 | 5 |

[def: alsExitIgnAngle, alsExitIgnRestoreRate, alsExitCutPercent, alsExitCutRestoreRate; menu: Sport/ALS/Strategy exit]. The angle and cut percent are the starting
values at exit, so exits are repeatable [help: Sport#ALS/Strategyexit].

### Tables (menu Sport/ALS), two sets

Set 1 tables are named "... 1" and set 2 "... 2" in the menu: Fuel correction (alsFuelCorr, alsFuelCorr2), DBW target (alsDBWTarget, alsDBWTarget2),
Cylidner cut (alsCut, alsCut2; sic), Ignition correction (alsIgnAngle, alsIgnAngle2) [menu: Sport/ALS]. `Tables switch` picks the set; the log shows `ALS tables set`
1 or 2 (values 0, 1) [def: alsTblSwitch; logdef: alsTablesSet; enum: tblSet]. Which switch state gives set 2 is not documented.

| Table | Axes | Cells | Default | Unit, range |
| --- | --- | --- | --- | --- |
| Ignition correction | X = TPS or PPS (alsTPSBins), Y = RPM (alsRPMBins) | 4 x 6 | raw -10 (-5 deg) | divider 2, deg, raw -120..60 |
| Cylinder cut | X = TPS or PPS, Y = RPM | 4 x 6 | 30 | %, 0..100 |
| Fuel correction | X = RPM | 6 | 0 | %, -100..100 |
| DBW target | X = RPM, Y = Boost | 6 x 4 | raw 30 (15 %) | divider 2, %, raw 0..200 |

[def: alsIgnAngle, alsCut, alsFuelCorr, alsDBWTarget; help: Sport#ALS/Ignitioncorrection, Sport#ALS/Cylidnercut, Sport#ALS/Fuelcorrection, Sport#ALS/DBWtarget].
Bins: RPM 3000, 3500, 4000, 4500, 5000, 5500; TPS 0, 5, 10, 15 % (alsTPSBins divider 2, raw 0, 10, 20, 30); Boost 0, 25, 50, 75 kPa g [def: alsRPMBins, alsTPSBins, alsBoostBins].
The X axis of ignition correction and cut is TPS or PPS per `X axis ign corr. and cyl cut` [help: Sport#ALS/Parameters]. DBW target applies while Active [help: Sport#ALS/DBWtarget].
The help names the cut table "Cut" with axes TPS and RPM [help: Sport#ALS/Cut]. The Audi map holds the default values in all four tables of both sets [maps: AUDIA3_R32_BUB_FW_3_057_V1].

### What overrides what

- Overrun is blocked while ALS runs ("Blocked by ALS") [help: Overrun]. Fuel correction flag `F.ALS correction` and ignition flag `I.ALS correction` mark it [logdef: fuelCorrALS, ignALSCorr].
- Cut flags: ALS = 64 in the fuel-cut and spark-cut source bitfields; DBW target source ALS = 13 [help: Functions].
- DBW priority: Launch control above ALS, ALS above Cruise control [help: DBW].
- ALS and LC share the EGT alarm limit `EGT temperature ALS LC` [help: Engineprotection].

## Log channels and state lists (launch, ALS)

| Channel (userName) | Symbol | Unit, storage | Notes |
| --- | --- | --- | --- |
| LC State | lcState | list lcState, 3 bits | states above |
| LC ignition angle | lcIgnRetard | divider 2, deg BTDC, signed | |
| LC fuel enrichment | lcFuelEnrich | %, offset -100 | |
| LC cut | lcSparkCut | log type bool | help channel list calls it "LC Cut [%]" |
| LC RPM target | lcRPMTarget | RPM, word | |
| LC boost target | lcBoostTarget | kPa g, word | |
| ALS state | alsStatus | list alsStatus | states above |
| ALS cut | alsSparkCut | %, ubyte | |
| ALS ignition angle | alsIgnAngle | divider 2, deg, signed | correction or absolute per mode |
| ALS fuel correction | alsFuelCorr | % | |
| ALS tables set | alsTablesSet | 1 or 2 | |

[logdef: lcState, lcIgnRetard, lcFuelEnrich, lcSparkCut, lcRPMTarget, lcBoostTarget, alsStatus, alsSparkCut, alsIgnAngle, alsFuelCorr, alsTablesSet; enum: lcState, alsStatus].
Log groups `Launch control` (adds RPM, Boost, clutch pedal switch, PPS, CLT, Vehicle Speed, EGT 1 and 2) and `ALS` (adds RPM, TPS) [logdef: Launch control, ALS].
The ALS help lists a channel `ALS Active` (alsActive) that does not exist in the V3 log definition [help: Sport#ALS/logGroup_ALS; logdef: alsStatus].
Status line markers: LC "Launch control strategy active", ALS#1 "ALS strategy active" [pdf: guide3 p18]. CAN stream flags: see [can-stream.md](can-stream.md).

## V2 and Classic differences

Both older lines are a different design, not a renamed one; most V3 names do not exist.

Launch control:
- V2 has two full parameter sets, Launch ctrl#1 and #2, chosen by `LC table switch` (lcTableSwitch) with an optional `LC blend input`; plus `Time to activate` (lcTimeToActivate, divider 10 s),
  `Cut type`, `Slow down restore rate by 10` and `X Axis` TPS or MAP (lcLoadAxisType) [menu2: Sport/Launch ctrl./Parameters; def2: lcTimeToActivate, lcLoadAxisType, lcRestore10TimeSlower].
  Per set: Activation RPM (3000), Activation TPS (80), VSS Limit (1), Hardcut RPM (4000), Hardcut RPM type (Fuel 0, Ignition 1, Fuel and ignition 2), Ignition ctrl. type (Absolute 0, Relative 1),
  Ign. restore rate, Cut restore rate, Override WG DC, Override throttle pos [def2: lcActivationRPM1, lcHardCutType1, lcIgnCtrlType1; enum2: lcHardCutType, lcIgnCtrlType].
  The numbering of Absolute and Relative is the reverse of V3's ALS `Ignition control mode` (Relative 0) [enum: alsIgnAngleMode].
  `lcSparkRestoreRate1` has divider 1 but `lcSparkRestoreRate2` divider 2 [def2: lcSparkRestoreRate1, lcSparkRestoreRate2].
- V2 tables are 7 x 7 (TPS by RPM): Fuel mod (default 100 = no change), Ignition mod, Spark cut, WG override, plus Throttle pos 1-D vs RPM [def2: lcFuelEnrichTbl1, lcIgnRetardTbl1, lcSparkCutTbl1, lcWGOverrideTbl1, etcOpeningLC].
  V3 has no WG override table, no second set and no spark cut table.
- Classic has a single set: Activation RPM 3000, Cut off RPM 4000, Fuel enrichment, Ignition retard (both interpolated from the activation RPM to the cut-off RPM), Cut type, Cut percent, VSS to off enabled, Min TPS,
  Cut spark/fuel over cut-off RPM, interpolation switches, Enable throttle control (table LC throttle pos), Override WG DC (table LC WG DC, 5 x 5), Analog RPM control input and RPM increase per volt
  [menu1: Sport/Launch control; def1: lcActivationRPM, lcCutOffRPM, lcCutPercent, lcRPMIncreasePerVolt, lcBoost; help1: sport_Launchcontrol.html].
- V2 and Classic log a yes/no `LC Active` and (V2) `LC spark cut` in % [logdef2: lcActive, lcSparkCut; logdef1: lcActive]. V3 has the 6-state `LC State`.

ALS:
- Parameter set differs: `ALS enable input`, `TPS limit` (20), `TPS arming` (50), `RPM min` (2000), `RPM max` (3500), `RPM arming` (4000), `Max IAT` (95), `Max CLT` (105), `Max EGT` (900), `Max duration` (divider 4 s, default 20, so 5 s),
  `ALS tables switch` with table sets ALS#1 and ALS#2 (as Classic), `Use idle valve` with two duty cycles, `Use DBW` (No, Fixed target, Target table) with two opening values, `Solenoid output` and invert, `Disable nitro if active`, fuel-cut idle control with three parameters
  [menu2: Sport/ALS/Parameters; def2: alsTPSLimit, alsRPMMax, alsMaxIAT, alsMaxDuration, alsUseDBW; enum2: alsDBWUsage].
- V2 only: `Ign. retard rate` (alsRetardIgnRate, 10 deg per rev), `Disable TPSvsRPM fuel corr.`, `ALS cut type` Spark/Fuel [def2: alsRetardIgnRate, alsDisableRPMvsTPS, alsCutType]. Classic has only a spark cut table, no cut type [menu1: Sport/ALS].
- Tables: V2 ignition, fuel and cut are 8 (TPS) x 10 (RPM), DBW target is 8 (MAP) x 10 (RPM), defaults -60 raw (-30 deg), 30 %, 10 %, DBW 20 %; Classic ignition/fuel/cut are 8 x 8 and DBW target is 1-D vs RPM
  [def2: alsIgnition, alsFuelCorr, alsSparkCut, alsDBWTarget1; def1: alsIgnition, alsDBWTarget1]. The V2 help calls the ignition table the ignition advance versus TPS and RPM, which reads as an absolute angle [help2: sport_ALSignition.html].
- No states, no Min CLT, Min VSS, arming hysteresis, boost override or exit-angle/cut parameters; the only restore setting is `Ign. restore rate`. Log: `ALS Active` yes/no and `ALS set #2` (V2)
  [logdef2: alsActive, alsSet2; logdef1: alsActive].

## Flaws to look for

- Launch Activation input left on None: the strategy can never start; the Audi map shows a working choice (Fn 5) [def: lcActivationInput; maps: AUDIA3_R32_BUB_FW_3_057_V1].
- RPM target 4000 in every column with RPM delta 2000 default: activation begins above 2000 RPM, so a launch can start at low revs; check the delta against the target [def: lcRPMTarget, lcRPMActivationDelta].
- Max VSS default 1 km/h: LC cannot start, and is interrupted, above 1 km/h; moving starts are the job of Rolling start [def: lcMaxVSS; help: Sport#Launchctrl_/Parameters].
- Prestage enabled with Boost target lower than what the turbo reaches at the prestage RPM: prestage ends only on the Timeout (default 4 s); compare `LC boost target` and `Boost` in the log [def: lcPrestageBoostTarget].
- Project from firmware 3.056 or older holding launch Cut PID, Ignition PID, exit angle/cut or Cylinder cut values: 3.057 and later define none of them,
  so a tune that relied on them behaves differently after an update (see "How the RPM is held").
- ALS `Min RPM` not lower than `Arming above RPM`: the help requires lower; defaults 1800 and 2000 [def: alsMinRPM, alsArmingRPM].
- ALS Actuator type Throttle kicker with Actuator output None, or DBW with empty DBW target table: air is never added [def: alsActuatorType, alsActuatorOuptut].
- ALS Max duration raw 30 is 3 s, not 30 s [def: alsMaxDurationTime].
- Ignition control mode Absolute with the table still at its default (raw -10, shown -5 deg): that value becomes the final angle, where Relative would only offset the main table [def: alsIgnAngle, alsIgnAngleMode].
- ALS Max EGT (855) below the shared `EGT temperature ALS LC` alarm (950): ALS leaves first [def: alsMaxEGT, egtAlarmTemperatureALSLC].
- `ALS state` stuck in 5..8 while testing: a limit (CLT, EGT, VSS) blocks, not the pedal logic [enum: alsStatus].
