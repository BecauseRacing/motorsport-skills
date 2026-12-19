# EMU Black: traction control
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Overview and strategies
- Menu and settings
- Wheel speed sources
- Speed based strategy (slip, targets, PID)
- RPM based strategy
- Torque reduction output (cut, retard, user scaling)
- Status and log channels
- Interaction with other strategies
- V2 and Classic differences
- Flaws to look for

## Overview and strategies

Traction control (TC) reduces engine torque when wheel slip is detected [help: Tractioncontrol#Tractioncontrol].
Menu `Traction control` [menu: Traction control]. Two algorithms are described in the help, a third exists in the
drop-down [help: Tractioncontrol#Tractioncontrol, Tractioncontrol#General/Parameters].

`TC type` (`tcType`) [def: tcType; menu: Traction control/General; enum: tcType]:

| Value | Text | What it does [help: Tractioncontrol#General/Parameters] |
| --- | --- | --- |
| 0 | `RPM based` | slip inferred from engine rpm rise; for cars without driven/undriven axle speeds |
| 1 | `Speed based` | slip from driven versus non-driven axle speed; needs axle sensors or ABS wheel speeds |
| 2 | `ESP` | VW cars with ESP: torque reduction taken from the `Ignition retard` and `Cut` tables on requests the ESP module sends over CAN |

- The vendor calls Speed based the preferred method, better than RPM based [help: Tractioncontrol#Speedbased].
- The symbol `tcType` is declared `min="0" max="1"` although the list holds value 2 [def: tcType]. Whether the editor
  accepts 2 is not settled by the definition; the log has the `Active - ESP` and `Inactive - ESP ` states
  [enum: tcStatus], so the firmware knows the mode. The ESP request CAN message is not documented in the TC help;
  see [can.md](can.md) for vehicle CAN streams.
- There is no "by gear" strategy. Gear enters as scaling tables inside both algorithms: `Gear scale` (RPM based) and
  `Gear correction` / `kP gear correction` (Speed based), all with Gear 1..8 on the X axis [def: gearBins,
  tcGearPercent, tcDiffSlipGearMulitplier, tckPDiffGearScale].
- Both algorithms end in the same output: a `Torque reduction` request in percent, turned into spark or fuel cut by
  table `Cut` and into retard by table `Ignition retard` [help: Tractioncontrol#Speedbased, Tractioncontrol#RPMbased].

## Menu and settings

`Traction control/General` [menu: Traction control/General]. Raw/default/range from the definition.

| Display name | Variable | Unit, divider | Default | Range | Meaning |
| --- | --- | --- | --- | --- | --- |
| `Enable TC` | `tcEnable` | bool | 0 | 0..1 | master enable [help: Tractioncontrol#General/Parameters; def: tcEnable] |
| `Activation switch` | `tcActivationSwitch` | list `switches` | 0 (None) | 0..255 | user on/off; `Always active` = 255 [def: tcActivationSwitch; enum: switches] |
| `Rotary switch disable pos` | `tcDisableAdjPotPos` | position | 11 | 0..11 | rotary position at which TC is inactive [def: tcDisableAdjPotPos] |
| `TC type` | `tcType` | list | 0 | see above | algorithm [def: tcType] |
| `Cut type` | `tcCutType` | list `alsCutType` | 0 | 0..2 | `Spark cut` 0, `Fuel cut` 1 [enum: alsCutType; def: tcCutType] |
| `After upshift disable time` | `tcGearDisableTime` | ms | 100 | 0..1000 | TC off after an upshift made by the Gear Shift strategy [def: tcGearDisableTime; help: Tractioncontrol#General/Parameters] |
| `Minimum RPM to activate` | `tcMinRPM` | no unit in def, /1 | 1000 | 300..10000 | rpm gate [def: tcMinRPM] |
| `Minimum speed to activate` | `tcMinSpeed` | km/h | 0 | 0..300 | speed gate [def: tcMinSpeed] |
| `User slip adjust rotary switch` | `tcUserScaleSource` | list `tcUserScaleSource` | 0 | 0..50 | rotary that selects the user slip/dRPM scaling [def: tcUserScaleSource] |
| `User torque adjust rotary switch` | `tcTorqueScaleSource` | same list | 0 | 0..50 | rotary that scales torque reduction; may equal the slip rotary or be unassigned [def: tcTorqueScaleSource; help: Tractioncontrol#General/Parameters] |
| `TC active indicator output` | `tcActiveOutput` | list `auxOutputsIgnition` | 0 | 0..255 | output driving an indicator lamp while TC reduces torque [def: tcActiveOutput] |
| `Invert TC active indicator output` | `tcInvertTCActiveOutput` | bool | 0 | | inverts the indicator output [def: tcInvertTCActiveOutput] |
| `Activate TC output when TC disabled` | `tcActivateTCOutputWhenTCDisabled` | bool | 0 | | lights the indicator when the user disabled TC [def: tcActivateTCOutputWhenTCDisabled] |

Paramlist `tcUserScaleSource` [enum: tcUserScaleSource]: `No blend` 0, `Rotary switch 1`..`5` = 1..5, `Rotary switch CAN 1`..`4`
= 10..13, `Rotary switch BT 1`..`4` = 20..23. The rotary switches themselves are defined in `Sensors and inputs`
(def: `rotarySwitch1Input`); see [inputs-switches.md](inputs-switches.md).

- Using one rotary switch: set `Activation switch` to `Always active` and give TC the "off" position through
  `Rotary switch disable pos` [help: Tractioncontrol#General/Parameters].
- `tcDisableAdjPotPos` default 11 is outside the 10 positions of the adjust tables (`tcAdjustBins` = 0..9 [def:
  tcAdjustBins]); that it therefore disables nothing is an inference. Rotary position channel `TC user rotary pos` (`tcAdjPos`)
  runs 0..15 in the gauge [logdef: tcAdjPos].
- Rotary positions index the user tables as 0..9 (`tcAdjustBins`) [def: tcAdjustBins]. What happens at a position
  above 9 is not documented.

## Wheel speed sources

The TC compares `Driven axle` and `Non-driven axle` speeds that are configured in `Sensors and inputs/VSS and
Gearbox` [menu: Sensors and inputs/VSS and Gearbox/Driven axle, Sensors and inputs/VSS and Gearbox/Non-driven axle;
help: Sensorsandinputs#VSSandGearbox/Drivenaxle]. Full treatment in [inputs-switches.md](inputs-switches.md); here only
what TC depends on.

- `Speed source` (`drivenAxleSource`, `nonDrivenAxleSource`), list `axleSpeedSource` [enum: axleSpeedSource]:
  `None` 0, `Front wheels` 1, `Rear wheels` 2, `Signal from VSS   input` 3, `Signal from CAM 2 input` 4,
  `Signal from FlexFuel input` 5, `User CAN` 6. Both symbols are declared `max="2"` [def: drivenAxleSource,
  nonDrivenAxleSource] while the list reaches 6; same inconsistency as `tcType`.
- Wheel speeds for the Front/Rear options come from `Wheels setup/Wheels speed source` (`wheelSpeedSource`) [menu:
  Sensors and inputs/VSS and Gearbox/Wheels setup; def: wheelSpeedSource], list `wheelsSpeedSource` [enum:
  wheelsSpeedSource]: `None` 0, `Vehicle specific CAN` 1, `User CAN` 2, `Wheel speed to CAN (0x663)` 3. The Wheel Speed
  to CAN module (EMU output ID 0x663: FL, FR, RL, RR as u16, raw/16 = km/h) is described in
  [shared-can-modules.md](shared-can-modules.md). Logged as `Wheel speed FL/FR/RL/RR`, raw/16 km/h [logdef:
  wheelSpeedFL, wheelSpeedFR, wheelSpeedRL, wheelSpeedRR].
- Digital axle sources (VSS, CAM 2, FlexFuel inputs) use `Freq. divider` as a digital filter and need `Ratio` to match
  true speed; `Filter` 100 % = no smoothing, 50 % = blend half previous, half new [help:
  Sensorsandinputs#VSSandGearbox/Drivenaxle]. Defaults: `Filter` 100 %, `Bias` 100 %, `Ratio` raw 128 with divider
  128 [def: drivenAxleFilter, drivenAxleBias, drivenAxleRatio, nonDrivenAxleFilter, nonDrivenAxleBias,
  nonDrivenAxleRatio].
- `Bias` picks between the slowest (0 %) and fastest (100 %) wheel of the axle. Vendor advice for the driven axle:
  80..100 % without an LSD, 30..50 % with an LSD [help: Sensorsandinputs#VSSandGearbox/Drivenaxle]. The advice for the
  non-driven axle is not documented; its default is 100 % [def: nonDrivenAxleBias]. The Bias is enabled only for the
  Front/Rear wheels sources; `Freq. divider` is disabled for sources 0, 1, 2 and 6 [menu: Sensors and inputs/VSS and
  Gearbox/Non-driven axle rules].
- The non-driven axle need not be configured if TC is not used [help: Sensorsandinputs#VSSandGearbox/Non_drivenaxle].
- The RPM based algorithm needs only gear information (a VSS or gear sensor) and a rotary switch [help:
  Tractioncontrol#RPMbased].

## Speed based strategy

Method switches with vehicle speed [help: Tractioncontrol#Speedbased]:

| Mode | Used | Slip formula in the help | Target table |
| --- | --- | --- | --- |
| Diff | below `Diff. mode speed limit` | Slip [km/h] = Driven axle speed - Non-driven axle speed | `Diff slip target` (`tcMaxDiffSlip`) |
| Perc | at and above that speed | Slip [%] = Driven axle speed / Non-driven axle speed * 100 | `Perc. slip target` (`tcMaxPercSlip`) |

- `Diff. mode speed limit` (`tcDiffModeSpeed`), km/h, default 0, range 0..400 [def: tcDiffModeSpeed; menu: Traction
  control/Speed based/Parameters]. Default 0 gives no Diff range. The help suggests Perc "above 10 km/h" or "10-15 km/h" [help:
  Tractioncontrol#Speedbased, Tractioncontrol#Speedbased/Perc_mode]; a suggestion, not a rule. Which speed (driven,
  non-driven, vehicle) is compared with the limit is not documented.
- Error = `Slip target - Slip`; the PID acts when `Slip > Slip target` [help: Tractioncontrol#Speedbased,
  Tractioncontrol#Speedbased/PIDparameters].
- Contradiction: with the printed Perc formula, no slip reads about 100 %, yet `Perc. slip target` ships at raw 50 =
  5.0 % (range 0..25.0 %) [def: tcMaxPercSlip]. The log channel `TC slip target` is in % while `TC slip` has no unit
  in the log definition [logdef: tcSlipTarget, tcSlip]. So the Perc slip is probably (driven/undriven - 1) * 100, not
  the printed ratio. Settle by logging `Driven axle speed`, `Undriven axle speed`, `TC slip` in a pull.
- Both modes keep one table set each (target, rotary correction, gear correction, kP, kP gear correction, kP TPS
  correction, kI, kD) [menu: Traction control/Speed based/Diff. mode, Traction control/Speed based/Perc. mode].

Tables (display names in menu; X axis, Y axis, scaling) [def: names below; menu: Traction control/Speed based/...]:

| Table (Diff / Perc) | Variable | Size | X, Y | Raw -> shown | Default |
| --- | --- | --- | --- | --- | --- |
| `Diff slip target` | `tcMaxDiffSlip` | 7x7 | X `Throttle position` %, Y `Nondriven speed` km/h | /10 km/h, 0..25.5 | 40 (4.0 km/h) |
| `Perc. slip target` | `tcMaxPercSlip` | 7 wide x 10 high | X TPS %, Y nondriven speed km/h | /10 %, 0..25.0 | 50 (5.0 %) |
| `User slip correction` | `tcUserSlipDiff`, `tcUserSlipPerc` | 10 | X rotary position 0..9 | % change, offset -100 | 0 |
| `Gear correction` | `tcDiffSlipGearMulitplier`, `tcPercSlipGearMulitplier` | 8 | X gear 1..8 | % change, offset -100 | 0 |
| `kP` | `tckPDiff`, `tckPPerc` | 8 | X rpm | /10; unit `%/(km/h)` (Diff), `%/%` (Perc) | 20 (2.0) |
| `kP gear correction` | `tckPDiffGearScale`, `tckPPercGearScale` | 8 | X gear | % change, offset -100 | 0 |
| `kP tps correction` | `tckPDiffTpsScale`, `tckPPercTpsScale` | 7 | X TPS % | % change, offset -100 | 0 |
| `kI` | `tckIDiff`, `tckIPerc` | 8 | X rpm | /10; `%/((km/h)*s)` or `%/(%*s)` | 20 (2.0) |
| `kD` | `tckDDiff`, `tckDPerc` | 8 | X rpm | /100; `%/((km/h)/s)` or `%/(%/s)` | 0 |

- Axes [def: tpsBins7TC, binSpeedTCDiff, binSpeedTCPerc, rpmBins8B, gearBins, tcAdjustBins]: TPS 7 points /2 %, default
  0, 16.5, 33.5, 50, 66.5, 83.5, 100 %; Diff speed 7 points 0, 10, 20, 30, 40, 50, 60 km/h; Perc speed 10 points 0,
  25, 50, 75, 100, 125, 150, 175, 200, 225 km/h; rpm 8 points 500, 1000, 2000, 3000, 4000, 5000, 6000, 7000; gear 1..8; rotary 0..9.
- Offset tables (`offset="-100"`): the project file stores the displayed value in hex, 0 = no change; the shipped
  base map has all zero [maps: AUDIA3_R32_BUB_FW_3_057_V1]. Observation from warmup/TPS tables of the same map.
  Their raw min/max (0..250) with offset -100 read as -100..+150 %; the exact displayed range is not documented.
- The three `... correction` tables and the rotary table scale in one step; whether they multiply or add is not
  documented beyond the RPM based formulas below. For Speed based the help says only that the target is scaled by
  rotary position and gear [help: Tractioncontrol#Speedbased/Diff_mode/Userslipcorrection,
  Tractioncontrol#Speedbased/Diff_mode/Gearcorrection]. The text of the Perc tables says "Diff slip target" by
  copy-and-paste; they scale the Perc target.
- The `User slip correction` windows are edited as rotary tables bound to `tcUserScaleSource` [menu: Traction
  control/Speed based/Diff. mode].

PID [help: Tractioncontrol#Speedbased, Tractioncontrol#Speedbased/PIDparameters; menu: Traction control/Speed
based/PID parameters]:

| Display name | Variable | Unit | Default | Range | Meaning |
| --- | --- | --- | --- | --- | --- |
| `Integral term limit min` | `tcIntegralLimitMin` | % | -5 | -100..0 | lower clamp of the integral term [def: tcIntegralLimitMin] |
| `Integral term limit max` | `tcIntegralLimitMax` | % | 5 | 0..100 | upper clamp [def: tcIntegralLimitMax] |
| `Integral reset threshold` | `tcPidIntegralResetMinus` | % (raw/10) | 0.5 (raw 5) | 0..10.0 | when the error `Slip target - Slip` exceeds it, the integral resets, so torque returns faster once grip is back [def: tcPidIntegralResetMinus] |
| `Decay rate` | `tcDecayRate` | %/rev (raw/10) | 5.0 (raw 50) | 0..20.0 | max amount `Torque reduction` may fall in one revolution; smooths torque return [def: tcDecayRate] |

- Gain tables are 1D in rpm; the proportional gain is further scaled per gear and per throttle position [help:
  Tractioncontrol#Speedbased]. Formula combining them is not documented.
- Output: `Torque reduction = PID result * (User torque reduction[Rotary pos] + 100) / 100` [help:
  Tractioncontrol#Speedbased]. Range of the request is 0..100 %; the log channel `TC torq. reduction` is raw/2 %
  [logdef: tcTorqueReduction].

## RPM based strategy

Slip is the rise of engine rpm [help: Tractioncontrol#RPMbased]. Needs gear information and a rotary switch.

| Display name | Variable | Meaning |
| --- | --- | --- |
| `Sensitivity` | `tcSensitivity` | time base of `TC dRPM Raw`; raw/2 ms, default 100 (50 ms), range 25..500 (12.5..250 ms) [def: tcSensitivity; help: Tractioncontrol#RPMbased/Parameters] |
| `Gear correction` | `tcGearPercent` | 8 points by gear, % change, offset -100, default 0 [def: tcGearPercent] |
| `User correction` | `tcAdjPosPercent` | 10 points by rotary position, % change, offset -100, default 0 [def: tcAdjPosPercent] |
| `Torq. reduction target` | `tcTorqReductionTbl` | 8x8: X `Throttle position` %, Y `TC Delta RPM` revs/s; raw/2 -> % reduction, 0..100; default 0 [def: tcTorqReductionTbl, tpsBinsTC, tcdRPM; help: Tractioncontrol#RPMbased/Torq_reductiontarget] |

Formulas [help: Tractioncontrol#RPMbased, Tractioncontrol#RPMbased/Gearcorrection]:

```
TC delta RPM = TC dRPM Raw * (Gear scale[gear] + 100) / 100 * (User correction[rotary pos] + 100) / 100
Torque reduction = Torq. reduction target[TPS][TC delta RPM] * (User torque reduction[rotary pos] + 100) / 100
```

- Axes [def: tpsBinsTC, tcdRPM]: TPS 8 points, divider 10, default 0, 14.3, 28.6, 42.9, 57.1, 71.4, 85.7, 100 %;
  `TC Delta RPM` 8 points, divider 10, default 50, 100, 150, 200, 250, 300, 350, 400 revs/s (raw 500..4000), range
  raw 1..50000.
- Table is all zero in the shipped Audi map, so the strategy reduces nothing until filled [maps:
  AUDIA3_R32_BUB_FW_3_057_V1].
- The help text calls `Torq. reduction target` a "3D table"; its axis meanings: TPS on X, dRPM on Y [help:
  Tractioncontrol#RPMbased/Torq_reductiontarget]. Which axis runs fastest in file `data` is not documented.
- `User torque reduction` here is the same table as in Speed based (one table, `tcUserTorqRedScle`) [def:
  tcUserTorqRedScle].
- `TC dRPM Raw` is the rpm change over the time defined by `Sensitivity` [help: Tractioncontrol#RPMbased/Parameters];
  log scale divider 10, revs/s [logdef: tcdRPMRaw]. How the change is converted to revs/s is not documented.

## Torque reduction output

All strategies end in two 1D tables over the torque-reduction request [help: Tractioncontrol#Ignitionretard,
Tractioncontrol#Cut; menu: Traction control/Ignition retard, Traction control/Cut]:

| Table | Variable | Unit, raw -> shown | Range | X axis |
| --- | --- | --- | --- | --- |
| `Ignition retard` | `tcTRIgnitionRetard` | `°`, raw/2 | 0..30.0 | `Torq red. req.` % [def: tcTRIgnitionRetard] |
| `Cut` | `tcTRCut` | `%`, raw/2 | 0..100 | `Torq red. req.` % [def: tcTRCut] |
| `User torque reduction` | `tcUserTorqRedScle` | % change, offset -100 | 10 points, rotary position | [def: tcUserTorqRedScle] |

- X axis `binTCTrqRed`, 10 points, 0..100 %, default (hex `0 B 16 21 2C 38 43 4E 59 64`) 0, 11, 22, 33, 44, 56, 67, 78,
  89, 100 % [def: binTCTrqRed].
- Both tables are zero by default and in the shipped map [def: tcTRIgnitionRetard, tcTRCut; maps:
  AUDIA3_R32_BUB_FW_3_057_V1]. With both zero and TC enabled, the strategy reports activity but nothing is reduced.
- `Cut type` (`tcCutType`) decides whether the `Cut` percentage means spark cut or fuel cut [help:
  Tractioncontrol#General/Parameters; enum: alsCutType]. Whether retard and cut act together, which has priority, and
  how a partial percentage is spread over cylinders is not documented.
- No DBW closing, boost reduction or other torque means exist in the TC menu: only retard and cut [menu: Traction
  control]. A boost or DBW reduction would have to come from other strategies, see [boost.md](boost.md) and
  [dbw.md](dbw.md); no link from TC to them is documented.
- The active-ignition-correction log flag `I.TC correction` (`ignRTCCorr`) shows retard from TC [help: Ignition#Corrections;
  logdef: ignRTCCorr]. See [ignition.md](ignition.md) for how corrections combine.

## Status and log channels

Log group `Traction control` (log preset `Traction control`) [logdef: logGroup Traction control, preset Traction control].
Frame values are raw; shown = raw / divider.

| Channel (user name) | Variable | Divider | Unit | Meaning [help: Tractioncontrol#logGroup_Tractioncontrol; MiscElements#log_TC] |
| --- | --- | --- | --- | --- |
| `TC status` | `tcStatus` | list | | state, below |
| `TC intervention` | `tcIntervention` | yes/no | | torque is currently being reduced |
| `TC torq. reduction` | `tcTorqueReduction` | 2 | % | current request [logdef: tcTorqueReduction] |
| `TC slip` | `tcSlip` | 10 | none in def | current slip [logdef: tcSlip] |
| `TC slip target` | `tcSlipTarget` | 10 | % | allowed slip [logdef: tcSlipTarget] |
| `Driven axle speed` | `drivenSpeed` | 16 | km/h | [logdef: drivenSpeed] |
| `Undriven axle speed` | `undrivenSpeed` | 16 | km/h | [logdef: undrivenSpeed] |
| `TC dRPM Raw` | `tcdRPMRaw` | 10 | revs/s | [logdef: tcdRPMRaw] |
| `TC dRPM` | `tcdRPM` | 10 | revs/s | after all corrections [logdef: tcdRPM] |
| `TC user rotary pos` | `tcAdjPos` | 1 | | rotary position [logdef: tcAdjPos] |

`TC status` list [enum: tcStatus]: `Disabled` 0, `Inactive - switch off` 1, `Inactive - below RPM` 2,
`Inactive - below VSS` 3, `Inactive - gear shift` 4, `Inactive - ESP ` 5 (trailing space in the vendor text),
`Active - differential` 6, `Active - percent` 7, `Active - RPM based` 8, `Active - ESP` 9. Meanings [help:
Tractioncontrol#Tractioncontrol]: `Disabled` = not enabled; `switch off` = user switched off; below RPM / VSS = under
`Minimum RPM to activate` / `Minimum speed to activate`; `gear shift` = Gear Shift strategy active (see
[gearshift.md](gearshift.md)); `Inactive - ESP` = no torque limit request from the ESP; the `Active` states say which
method works.

- `TC status` is a 4-bit field in the frame (`storage="ubyte:4"`), enough for values 0..9 [logdef: tcStatus].
- `I.Wasted spark` appears in the help's log_TC list but no such channel is in the log definition for TC [help:
  MiscElements#log_TC]; it is not documented.
- The EMU CAN stream carries `TC DRPM RAW`, `TC DRPM`, `TC Torque Reduction` (%) and flag bit 5 `TC INTERVENTION`
  [help: CANSerial]. See [can-stream.md](can-stream.md).
- Logs of a pull should show `TC slip` against `TC slip target`, `TC torq. reduction` and `TC status`; use
  [log-diagnosis.md](log-diagnosis.md) for the method.

## Interaction with other strategies

- Gear Shift: TC is inactive during Gear Shift activity and for `After upshift disable time` after an upshift
  [help: Tractioncontrol#Tractioncontrol, Tractioncontrol#General/Parameters]. See [gearshift.md](gearshift.md).
- Launch control: no TC/LC gating setting is documented in either help [help: Tractioncontrol; Sport]. With launch
  control the car sits at standstill, so `Minimum speed to activate` (default 0) and `Minimum RPM to activate` are the
  only gates; test on a stand with `TC status`. See [motorsport.md](motorsport.md).
- Rotary switches are shared with other strategies (launch rpm/boost selectors use `rotarySwitches`) [def:
  lcRPMTargetSelector, lcBoostTargetSelector]; one rotary can drive several features.
- ESP mode and user-defined CAN: see [can.md](can.md).

## V2 and Classic differences

V2 (2.175) [def2: tcType; menu2: Traction control]:
- Same algorithm names: `RPM based`, `Speed based`, `ESP` (`tcType`, 0/1/2; max declared 1) [enum2: tcType].
- Wheel speed is set inside TC, not in a shared axle menu: `Driven axle speed source`, `Nondriven axle speed source`
  (`tcDrivenWheels`, `tcUnDrivenWheels`; list `tcWheels`: `Front wheels biased` 0, `Rear wheels biased` 1, `Vehicle
  speed` 2, `Vehicle speed undriven` 3), `Driven axle bias` (default 100 %), `Nondriven axle bias` (default 90 %),
  `Driven axle speed corr.` and `Nondriven axle speed corr.` (raw/2 %, default raw 200) [def2: tcDrivenWheels,
  tcUnDrivenWheels, tcDrivenWheelsBias, tcUnDrivenWheelsBias, tcDrivenWheelSpdCorr, tcUnDrivenWheelSpdCorr].
- Rotary: one input `Adjustment switch input` (`tcAdjustPotInput`, list `analogInputsCAN`) plus table `Adj. cal`
  (`tcAdjPosCal`, raw/51 V, 10 positions 1..10) giving the voltage of each position. No separate torque rotary [def2:
  tcAdjustPotInput, tcAdjPosCal]. V3 uses numbered rotary switches defined elsewhere.
- `Activation swich` (typo) uses list `analogInputsLaunchCtrl`, default 99; `Disable adj pot pos` min 1, default 11
  [def2: tcActivationSwitch, tcDisableAdjPotPos]. A V2 value 99 maps in V3 to `Latching switch 3 B` [enum: switches];
  check after migration, see [migration-v2-v3.md](migration-v2-v3.md).
- Neutral value of scale tables is 100 % (no offset), default 100, not 0: `tcGearPercent`, `tcAdjPosPercent`, all
  `...GearScale`, `...TpsScale`, `tcUserSlipDiff/Perc`, `tcUserTorqRedScle` [def2: tcGearPercent, tcUserSlipDiff].
- `tcMinRPM` divider 2, default 2000, range 600..20000 (raw), V3 divider 1, default 1000, range 300..10000 [def2:
  tcMinRPM]. `tcMinSpeed` is in the Speed based block [menu2: Traction control/Speed based/Parameters].
- PID: a single `Integral limit-` (`tcPidIntegralLimitMinus`, default 5 %) instead of V3's min and max limits [def2:
  tcPidIntegralLimitMinus].
- `RPM based` TC table `Torq. reduction` is 16x16 with `TC Delta RPM` 16 points, unit `drpm`, divider 1 (V3: 8x8, divider
  10, revs/s) [def2: tcTorqReductionTbl, tcdRPM]. Gear table has 7 points (V3: 8) [def2: tcGearPercent].
- kI divider 100 (V3 10), kD divider 25 (V3 100); kP/kI/kD have no units [def2: tckIDiff, tckDDiff]. Do not copy raw
  values between versions.
- `Disable if second tables set` (`tcDisableIfSecondTablesSet`) exists in V2; V3 has no such setting [def2:
  tcDisableIfSecondTablesSet].
- V2 help states that TC torque reduction is done by spark cutting [help2: tractioncontrol_torq_reduction.html]. Tables
  `Ignition retard` and `Cut` exist as in V3 [def2: tcTRIgnitionRetard, tcTRCut].

Classic (1.227) [menu1: Traction control]:
- RPM based only. No `TC type`, no speed-based tables, no `Cut`/`Ignition retard` tables, no PID, no `Cut type` (spark
  cut only per the help) [def1: tcTorqReductionTbl; help1: tractioncontrol_torq_reduction.html].
- Settings: `Enable TC`, `Disable if second tables set`, `After gear cut disable time`, `Sensitivity`, `Adjustment
  switch input`, `TC active output`, `Minimum speed to activate`; tables `Gear scale`, `Adj. scale`, `Adj. cal`,
  `Torq. reduction` (16x16, TPS by `TC Delta RPM`) [menu1: Traction control; def1: tcEnable, tcSensitivity,
  tcAdjustPotInput, tcActiveOutput, tcMinSpeed, tcGearPercent, tcAdjPosPercent, tcAdjPosCal, tcTorqReductionTbl].
- No `Minimum RPM to activate`, no `Activation switch`, no `Rotary switch disable pos`.

## Flaws to look for

- `tcEnable` = 1 with `Cut` and `Ignition retard` both all zero: TC runs but cannot reduce anything [def: tcTRCut,
  tcTRIgnitionRetard].
- `TC type` = `Speed based` with `Speed source` `None` on the driven or non-driven axle: slip cannot be computed;
  `Driven axle speed` or `Undriven axle speed` stays 0 in the log [enum: axleSpeedSource; logdef: drivenSpeed].
- `TC type` = `RPM based` with no gear detection or no rotary switch (`TC user rotary pos` fixed): the gear and user
  scaling are meaningless [help: Tractioncontrol#RPMbased].
- `Activation switch` left at `None` (0, the default) with `Enable TC` on: the help does not say what `None` does; a
  rotary-only setup needs `Always active` (255) [enum: switches; help: Tractioncontrol#General/Parameters]. Check
  `TC status` in a log.
- `Rotary switch disable pos` points at a position the car actually uses for racing; or left at 11 while expecting an
  off position [def: tcDisableAdjPotPos].
- Perc slip target above about 25 % or Diff target of several km/h on a car at the limit: slip target never reached; log
  `TC slip` against `TC slip target` [def: tcMaxPercSlip, tcMaxDiffSlip].
- `Diff. mode speed limit` 0 with launches at low speed: the Perc method at near-zero non-driven speed gives huge
  percentages [help: Tractioncontrol#Speedbased/Diff_mode].
- Non-driven `Bias` 100 % on a car whose non-driven wheels lock under braking, or driven `Bias` far from the vendor
  range for the differential type [help: Sensorsandinputs#VSSandGearbox/Drivenaxle].
- Integral limits tight (-5/5 default) with a large kI: integral saturates quickly; `Decay rate` very high gives abrupt
  torque return [def: tcIntegralLimitMin, tcDecayRate].
- Offset-table values near -100 % in `Gear correction` or `User slip correction`: multiplier (x + 100)/100 near 0 [help:
  Tractioncontrol#RPMbased/Gearcorrection].
- V2 project migrated with raw scale-table values of 100 into V3 offset tables: neutral becomes 0, so 100 would double
  the factor; verify after `migrate` [def2: tcGearPercent; def: tcGearPercent].
- `TC status` `Inactive - gear shift` for long stretches: `After upshift disable time` too large [def:
  tcGearDisableTime].
