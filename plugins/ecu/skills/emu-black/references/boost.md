# EMU Black: boost control (V3)
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. Pressure reference and raw versus displayed
- 2. Control types and which settings each one uses
- 3. PWM solenoid output
- 4. Targets: Boost target 1 and 2, X axis, blending and switching
- 5. Duty cycle feedback table and DC corrections
- 6. Boost PID
- 7. Margins, minimum RPM and disabling the output
- 8. Target limits and target corrections
- 9. Electronic wastegate (EWG)
- 10. CO2 dome pressure target
- 11. Links to launch, rolling start, ALS, timers, lambda guard, DBW
- 12. Overboost protection (which pressure it uses)
- 13. Log channels
- 14. Base map observations
- 15. V2 and Classic differences
- 16. Flaws to look for

Overboost cut details: [protection.md](protection.md). Launch and ALS: [motorsport-als-launch.md](motorsport-als-launch.md); rolling start: [motorsport.md](motorsport.md).
Traction: [traction.md](traction.md). Pressure and EWG position sensors: [sensors.md](sensors.md).
Switch and function lists: [inputs-switches.md](inputs-switches.md). DBW: [dbw.md](dbw.md). Lambda guard: [lambda.md](lambda.md).
Pins: [pinouts.md](pinouts.md). EWG and CO2: [boost-ewg.md](boost-ewg.md).

Menu: top-level item `Boost` [menu: Boost]. Names are exact.

## 1. Pressure reference and raw versus displayed

- V3 boost targets are gauge (boost above atmosphere), not absolute MAP. Evidence: the help says the controller works on boost,
  not MAP, and that Boost target cells are boost [help: Boost#Boost, Boost#Boosttarget1]; the migration guide calls this the main
  change from V2, which used absolute MAP [pdf: migration p11]; target tables, limits, margins, LC and ALS targets and the `Boost`
  and `Boost Target` channels carry the unit `kPa g` [def: boostTarget1, boostCLTLimit, boostMarginBelowTarget, lcBoostTarget,
  alsBostTarget; logdef: Boost, boostTarget].
- Boost source (`boostSource`): `MAP` (value 0) or `Pre throttle sensor` (value 1). With MAP, boost is MAP minus barometric
  pressure; with the pre-throttle option the sensor before the throttle body is used [enum: boostSource; help: Boost#Parameters].
  The pre-throttle sensor is set up under `Sensors and inputs/Pressure` (`prethrottleBoostInput`, `preThrottleBoostCal`,
  `prethrottleBoostFailSafe` default 200 kPa, absolute or gauge not documented) [menu: Sensors and inputs/Pressure; def: prethrottleBoostFailSafe].
- `Disable output under MAP` (`boostDisableSolenoidUnderMap`, unit `kPa`, default 100) is written against MAP; the unit has no
  `g`, so it reads as absolute MAP [def: boostDisableSolenoidUnderMap; help: Boost#Parameters] [assumed].
- Scaling: displayed = file value / `divider`; min, max and default in the definition are file values. An `offset` on a
  project table is not applied: the file already holds the displayed value (`warmupTbl`, `offset="-100"`, holds hex 0x32 for
  +50 %; `TPSScaleTbl` holds `-32` for -50 %), so `boostCLTCorr` data 0 means 0 %, no correction [maps: AUDIA3_R32_BUB_FW_3_057_V1;
  def: boostCLTCorr, warmupTbl, TPSScaleTbl].

## 2. Control types and which settings each one uses

`Control type` (`boostControlType`, menu `Boost/Parameters`) [def: boostControlType; menu: Boost/Parameters]:

| Value | Option text [enum: boostControlType] | Settings the editor enables [menu: Boost/Parameters] |
| --- | --- | --- |
| 0 | `Disable` | none of the output settings |
| 1 | `PWM solenoid` | `Output`, `PWM frequency`, `Invert output`, `Min duty cycle`, `Max duty cycle`, `Override DC`, `Overriden DC`, `Disable solenoid func.` |
| 2 | `Electronic wastegate (EWG)` | `EWG freqeuncy`, `Min duty cycle`, `Max duty cycle`, `Override DC`, `Overriden DC`, `EWG output`, `CAN ID(hex)` |
| 3 | `CO2 dome pressure target` | none of the above; the `CO2` block is used instead |

- The symbol declares `max="1"` although the list runs 0 to 3 (2-bit storage); trust the list [def: boostControlType; help: Boost#Parameters].
- There is no separate "open loop" or "closed loop" type in V3. Open loop = `Control type` 1 with `Enable` in `Boost PID`
  off; the help calls this "Open Loop mode" [help: Boost#BoostPID; def: boostPIDEnable].
- No "by gear" or "by switch" type either: gear acts through `Gear limit`, `Gear correction` and `Duty cycle corrections/Gear correction`
  (sections 5, 8); switch or rotary selection acts through `Tables switch mode` (section 4) [menu: Boost].
- Electronic wastegate: the motor is driven by the `HBRIDGE 2` output, or by a Dual H-Bridge module over CAN: `EWG output`
  (`ewgOutput`) `Use H-Bridge 2` = 0, `Use CAN BUS` = 1 [enum: ewgOutput; help: Boost#Boost]. `CAN ID(hex)` (`ewgCANControlID`)
  raw default 1907 = 0x773, range 50 to 2047, radix 16 [def: ewgCANControlID]. With the bridge at its default `CAN Input ID`
  0x774 the two defaults clash (the bridge sends its own ID+3 frame on 0x773). Two consistent setups: bridge `CAN Input ID`
  0x773 with `CAN ID` 0x770 (the help picture), or `ewgCANControlID` 0x774 with the bridge at default, which collides with
  `DBW Mode` "Use DUAL H-BRIDGE CAN" on 0x774. Detail: [boost-ewg.md](boost-ewg.md) section Electronic wastegate (EWG),
  item "EWG over CAN".
- `Boost target X axis` (`boostXAxis`): `TPS` = 0 or `PPS` = 1 for the X axis of both Boost target tables
  [enum: boostXAxis; help: Boost#Parameters]. The definition default is 10, outside the list, and the table bins are named
  `ppsBoostBins`, desc "Pedal position" [def: boostXAxis, ppsBoostBins]. The Audi base map holds 1 (PPS) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
  The DC feedback table does not use this axis (section 5).

## 3. PWM solenoid output

| Menu name (`Boost/Parameters`) | Variable | Unit, range, default | Notes |
| --- | --- | --- | --- |
| `Output` | `boostOutput` | list `auxOutputsBoost`, default 0 | see below |
| `Invert output` | `boostInvertOutput` | bool, 0 | inverts PWM polarity (and, per the help, EWG motor direction) |
| `PWM frequency` | `boostValveFrequency` | Hz, 5 to 400, default 30 | |
| `Min duty cycle` | `boostValveMinDC` | %, raw 0 to 190, divider 2, default raw 20 = 10 % | PWM: lowest DC at which boost still changes. EWG: minimum EWG target |
| `Max duty cycle` | `boostValveMaxDC` | %, raw 20 to 200, divider 2, default raw 180 = 90 % | PWM: highest DC at which boost changes. EWG: maximum EWG target |
| `Override DC` | `boostOverrideDC` | bool, 0 | manual DC |
| `Overriden DC` | `boostOverridenDC` | 0 to 100, default 0 | applied to the output; for an EWG it is the EWG target |
| `Boost pressure filter` | `boostPressureFilter` | list `boostFilter`, default 0 | |

[def: boostOutput, boostInvertOutput, boostValveFrequency, boostValveMinDC, boostValveMaxDC, boostOverrideDC,
boostOverridenDC, boostPressureFilter; help: Boost#Parameters]

- `Output` options [enum: auxOutputsBoost]: `None` 0; `Aux 1 (5A, G21)` 1, `Aux 2 (5A, G13)`, `Aux 3 (5A, G5)`, `Aux 4 (5A, G20)`,
  `Aux 5 (5A, G12)`, `Aux 6 (5A, G4)` 6; `Injector 1 (5A, G7)` 7, `Injector 2 (5A, G15)`, `Injector 3 (5A, G23)`, `Injector 4 (5A, G6)`,
  `Injector 5 (5A, G14)`, `Injector 6 (5A, G22)` 12; `HBRIDGE1 A (6A, G2)` 13, `HBRIDGE1 B (6A, G10)`, `HBRIDGE2 A (6A, G3)`,
  `HBRIDGE2 B (6A, G11)` 16. Per the help the output is low side [help: Boost#Parameters].
- `Boost pressure filter` options [enum: boostFilter]: `500Hz (no filter)` 0, `125Hz` 1, `31Hz` 2, `12Hz` 3, `6Hz` 4, `3Hz` 5,
  `1Hz` 6. Help: a low cut-off delays the signal and can produce boost oscillation [help: Boost#Parameters].
- In EWG mode `Overriden DC` sets the EWG target; the EWG block has its own overrides ([boost-ewg.md](boost-ewg.md)) [help: Boost#Parameters].
- Output capability by pin: [pinouts.md](pinouts.md).

## 4. Targets: Boost target 1 and 2, X axis, blending and switching

- `Boost target 1` and `Boost target 2` (`boostTarget1`, `boostTarget2`): 8 x 8, unit `kPa g`, range 0 to 1000, default 20.
  X axis: throttle or pedal position `%` (bins `ppsBoostBins`, 0 to 100, default hex `0 E 1D 2B 39 47 56 64` = 0 to 100 %). Y axis: RPM
  (`rpmBoostBins`, default hex `04E2 07D0 0BB8 0FA0 1388 1770 1B58 1F40` = 1250 to 8000) [def: boostTarget1, boostTarget2, ppsBoostBins,
  rpmBoostBins; help: Boost#Boosttarget1].
- `Tables switch mode` (`boostSwitchMode`) [enum: boostSwitchMode]: `Blend tables` 0, `Switch tables` 1. It picks which of the
  two following parameters is active: mode 0 controls `Target blend source`, mode 1 controls `Tables switch` [menu: Boost/Parameters].
  - `Tables switch` (`boostSwitch`): list `switches` (None 0, Always active 255, switches, user switches, functions)
    [enum: switches]; the help says switch or function [help: Boost#Parameters]. Which table is live when it is true
    is not documented; test by logging `Boost target from table` with the switch on and off.
  - `Target blend source` (`boostBlendTargetSource`) [enum: boostBlendTargetSource]: `No blend` 0, `Rotary switch 1` to `5` (1 to 5),
    `Rotary switch CAN 1` to `4` (10 to 13), `Rotary switch BT 1` to `4` (20 to 23), `Ethanol content` 30.
- Blend formulas [help: Boost#Targetblending/Rotaryswitchblend, Boost#Targetblending/Ethanolcontentblend]:
  `Blending%` = table value at the rotary position (or ethanol content);
  `Final boost target` = Boost target 1 x Blending% + Boost target 2 x (100% - Blending%). 100 % therefore means pure target 1.
- `Rotary switch blend` (`boostRotaryBlend`): 10 points, X = position 0 to 9, %, default hex `64 59 4E ... B 0` = 100 down to 0 in steps of
  about 11. `Ethanol content blend` (`boostEthanolBlend`): 9 points, X = ethanol 0 to 90 % (bins `flexFuelEthanolContentBins`, divider 2),
  default hex `64 57 4B ... C 0` = 100 down to 0
  [def: boostRotaryBlend, boostEthanolBlend, tcAdjustBins, flexFuelEthanolContentBins]. Rotary calibration and wiring:
  [inputs-switches.md](inputs-switches.md).
- Only the two target tables are blended or switched in V3; there is one DC table [menu: Boost]. Live blend: `Boost tables blend` [logdef: boostTablesBlend].

## 5. Duty cycle feedback table and DC corrections

- `Duty cycle feedback` (`dcBoostRef1`), the "primary map" for solenoid DC (or EWG position) [help: Boost#Dutycyclefeedback]:
  8 x 8, unit `%`, divider 2 (raw 0 to 200 = 0 to 100 %), default 0. X axis: `Boost target` in `kPa g` (bins `targetMapBoostBins`,
  0 to 500, default hex `32 4B 64 7D 96 AF C8 E1` = 50, 75, 100, 125, 150, 175, 200, 225 kPa g); Y axis: RPM (`rpmBoostBins`)
  [def: dcBoostRef1, targetMapBoostBins]. The table desc says "MAP" and the help axis says `Boost [kPa g]` [def: dcBoostRef1;
  help: Boost#Dutycyclefeedback]. The lookup axis is the final boost target (logdep `boostTarget`), not the measured
  pressure [def: targetMapBoostBins].
- For an EWG the same table gives the EWG target in % (0 = fully open, 100 = fully closed) [help: Boost#Boost, Boost#EWG].
- The PID takes the table DC and modifies it inside `Output min` to `Output max`; the corrections adjust the table DC
  [help: Boost#BoostPID, Boost#Dutycyclecorrections]. Whether they add points or scale the DC is not documented; test: set one `Gear
  correction` cell to 10 and compare `Boost DC` with `Boost DC feedback table` in a log.
- `Duty cycle corrections` group [menu: Boost/Duty cycle corrections]:
  - `Custom table axis` (`boostDCCCXAxis`): list `pwm2AxisType` (MAP 0, TPS 1, CLT 2, IAT 3, RPM 10, VSS 11, Boost 111, Boost target 114,
    Ethanol content 13, EGT 1 and 2, many more); default 3 = `IAT` [enum: pwm2AxisType; def: boostDCCCXAxis].
  - `Custom correction` (`boostDCCorrection`): 8 points, % (-100 to 100), default 0, bins `boostDCCCBins` default hex `-1E -F 0 F 1E
    2D 3C 4B` = -30 to 75 degC in 15 degC steps [def: boostDCCorrection, boostDCCCBins].
  - `Gear correction` (`boostDCGearCorrection`): gears 1 to 8, % (-100 to 100), default 0 [def: boostDCGearCorrection, gearBins].
  - The help axis text of these two tables (`RPM [°C]`, `Gear []`) is partly wrong; trust the definition axes above
    [help: Boost#Dutycyclecorrections/Customcorrection].

## 6. Boost PID

Menu `Boost/Boost PID` [menu: Boost/Boost PID]. The PID corrects the DC (or EWG target) from the feedback table; it works only
while boost is inside the margins (section 7); `Enable` off is open loop [help: Boost#BoostPID].

| Menu name | Variable | Unit, range, default (raw, divider 1024 for gains) |
| --- | --- | --- |
| `Enable` | `boostPIDEnable` | bool, 0 |
| `Proportional gain` | `boostKP` | `%/kPa`, 0 to 16000, 400 (0.39) |
| `Integral gain` | `boostKI` | `%/(kPa*s)`, 0 to 16000, 4000 (3.9) |
| `Derivative gain` | `boostKD` | `%/(kPa/s)`, 0 to 16000, 11 (0.011) |
| `Integral term max change rate` | `boostIntegralLimitMaxRate` | `%/s`, 0 to 5000, 5000 |
| `Integral term limit min` | `boostIntegralLimitMin` | `%`, -100 to 0, -20 |
| `Integral term limit max` | `boostIntegralLimitMax` | `%`, 0 to 100, 20 |
| `Output min` | `boostOutputMin` | `%`, -100 to 0, -15 |
| `Output max` | `boostOutputMax` | `%`, 0 to 100, 15 |
| `Response delay` | `boostResponseDelay` | list `boostResponseDelay`, ms |

[def: boostPIDEnable, boostKP, boostKI, boostKD, boostIntegralLimitMaxRate, boostIntegralLimitMin, boostIntegralLimitMax, boostOutputMin,
boostOutputMax, boostResponseDelay]

- Signs: gains are non-negative, min limits negative or zero, max limits positive [def: boostKP, boostOutputMin, boostOutputMax].
  Gain direction against solenoid polarity is not documented.
- `Response delay` options [enum: boostResponseDelay]: texts `0`, `20`, `40` ... `300` (ms) for stored values 0 to 15, so the stored value
  is the list index; the symbol declares unit `ms` with min 10 and max 250, which does not match [def: boostResponseDelay].
  Function: linear extrapolation of future boost, less delay for small turbos and more for heavy ones; limits overshoot and
  wind-up [help: Boost#BoostPID].

## 7. Margins, minimum RPM and disabling the output

Menu `Boost/Margins` [menu: Boost/Margins; help: Boost#Margins]:

| Menu name | Variable | Unit, range, default | Behaviour |
| --- | --- | --- | --- |
| `Minimum RPM` | `boostMinRPM` | RPM, 0 to 15000, 500 | below it: DC per `DC below margin`, PID reset |
| `Margin below target` | `boostMarginBelowTarget` | `kPa g`, -120 to 0, -30 | boost below target by more than this: DC per `DC below margin`, PID reset |
| `Margin above target` | `boostMarginAboveTarget` | `kPa g`, 0 to 120, 30 | boost above target by more than this: DC = `Min duty cycle`, PID reset |
| `Margin hysteresis` | `boostMarginHysteresis` | `kPa g`, 0 to 50, 3 | avoids DC chatter at the margin edge |
| `DC below margin` | `boostDCBelowMargin` | list, 0 | `Max duty cycle` 0 or `DC feedback table` 1 |

[def: boostMinRPM, boostMarginBelowTarget, boostMarginAboveTarget, boostMarginHysteresis, boostDCBelowMargin;
enum: boostDCBelowMargin]

- The PID is live only in the window from target + `Margin below target` to target + `Margin above target`, and above
  `Minimum RPM` [help: Boost#BoostPID, Boost#Margins]. Outside the window: below = max DC (or table DC), above = min DC.
- Output off conditions [help: Boost#Boost]: MAP below `Disable output under MAP` (`boostDisableSolenoidUnderMap`), or
  `Disable solenoid func.` (`boostDisiableSolenoidFunc`, list `switches`) true. Log: `Boost output disabled` (YES/NO)
  [logdef: boostOutputDisabled]. The disable function appears for `PWM solenoid` only [menu: Boost/Parameters].
- No TPS or pedal threshold exists in the Boost menu; such a condition needs `Disable solenoid func.` fed by a user function
  ([functions.md](functions.md)) [menu: Boost/Parameters].

## 8. Target limits and target corrections

When several limits apply, the lowest wins. When several corrections apply, the target is scaled by all of them [help: Boost#Targetlimits,
Boost#Targetcorrection]. Whether limits apply before or after corrections is not documented.

| Table | Variable | X axis | Points | Defaults |
| --- | --- | --- | --- | --- |
| `CLT limit` / `CLT correction` | `boostCLTLimit` / `boostCLTCorr` | Coolant Temp. degC | 5 | bins hex `40 50 5A 64 6E` = 64, 80, 90, 100, 110 |
| `Oil temp limit` | `boostOilTempLimit` | Oil Temp. degC | 5 | `3C 50 64 78 96` = 60, 80, 100, 120, 150 |
| `IAT limit` / `IAT correction` | `boostIATLimit` / `boostIATCorr` | IAT Temp. degC | 5 | `40 50 5A 64 6E` = 64 to 110 |
| `VSS limit` / `VSS correction` | `boostVSSLimit` / `boostVSSCorrection` | VSS km/h | 6 | `19 32 4B 64 7D 96` = 25, 50, 75, 100, 125, 150 |
| `EGT limit` / `EGT correction` | `boostEGTLimit` / `boostEGTCorrection` | EGT degC | 6 | `258 2bc 320 384 3e8 44c` = 600 to 1100 |
| `Gear limit` / `Gear correction` | `boostGearLimit` / `boostGearCorr` | Gear | 8 | 1 to 8 |
| `Ethanol limit` / `Ethanol correction` | `boostEthanoLimit` / `boostEthanoCorr` | Ethanol content % | 9 | 0 to 90 |

[menu: Boost/Target limits, Boost/Target correction; def: boostCLTLimit, boostOilTempLimit, boostIATLimit, boostVSSLimit, boostEGTLimit,
boostGearLimit, boostEthanoLimit, boostCLTCorr, boostIATCorr, boostVSSCorrection, boostEGTCorrection, boostGearCorr, boostEthanoCorr,
cltBoostBins, oilTempBoostBins, iatBoostBins, boostVSSBins, boostEGTBins]

- Limit tables: unit `kPa g`, range 0 to 1000, default 1000 (inactive). Bin defaults in the definition are hex (`258` = 600 degC)
  [def: boostCLTLimit, boostEGTBins].
- Correction tables: unit `%`, range -100 to 100 shown (stored with offset -100), default 0. 0 means no correction, -50 halves the
  target, positive values raise it [help: Boost#Targetcorrection/CLTcorrection; def: boostCLTCorr]. Percent is a scale of the
  target, not of the DC.
- What the `Boost target correction` channel reads when no correction acts (0 or 100; gauge range 0 to 250) is not documented; read it in
  a log with all correction tables at 0 [logdef: boostTargetCorr].

## 9. Electronic wastegate (EWG)

Moved to [boost-ewg.md](boost-ewg.md): control chain, position sensor, `EWG type`, `EWG feedforward`, EWG PID and overrides,
frequency, V2 EWG and EWG flaws.

## 10. CO2 dome pressure target

`Control type` 3: two solenoids and a dome pressure sensor; the target tables hold dome pressure. Settings, output sign,
failsafe and channels: [boost-ewg.md](boost-ewg.md).

## 11. Links to launch, rolling start, ALS, timers, lambda guard, DBW

- Launch control: `Boost target selector` (`lcBoostTargetSelector`, list `rotarySwitches`, default 0 = `Not assigned`) picks the
  column of the `Boost target` table (`lcBoostTarget`, 10 positions, `kPa g`, 0 to 800). The result overrides the boost target of
  the boost control; when unassigned, the first column is used [help: Sport#Launchctrl_/Boosttarget; def: lcBoostTargetSelector, lcBoostTarget].
  Prestage has its own `Boost target` (`lcPrestageBoostTarget`, `kPa g`, 0 to 1200, default 100); reaching it ends prestage
  [help: Sport; def: lcPrestageBoostTarget]. Channel `LC boost target` [logdef: lcBoostTarget]. Details: [motorsport.md](motorsport.md).
- Rolling start: `Override boost target` (`ralOverrideBoost`) with the `Boost target` table over VSS (`ralBoostTarget`, `kPa g`,
  0 to 250, 6 points, bins `20 30 40 50 60 70` hex = 32 to 112 km/h) [help: Sport; def: ralOverrideBoost, ralBoostTarget,
  ralVSSBins]. The table desc says "Boost target correction", the help says "desired boost depending on vehicle speed" [def: ralBoostTarget].
- ALS: `Override boost target` (`alsOverrideBostTarget`, bool) and `Boost target` (`alsBostTarget`, `kPa g`, 0 to 255, default 30) set
  the target in the boost controller while ALS runs [help: Sport; def: alsOverrideBostTarget, alsBostTarget]. The ALS help
  advises a pre-throttle sensor because pressure behind a part-open throttle is much lower [help: Sport#ALS].
- Traction control: the traction help has no boost action; differential control can use Boost as the X axis of its DC table
  (`X axis for DC table`) [help: Sport]. See [traction.md](traction.md).
- Timers: `Boost corr. timer` (`boostCorrTimer`: None, Timer 1, Timer 2, Drag race time) and `Boost correction` (`timerBoostCorrection`,
  10 points over time in s, %) [menu: Timers/Parameters, Timers/Boost correction; enum: timersList; def: boostCorrTimer,
  timerBoostCorrection, timer3Bins]. Channel `Timer boost corr.` [logdef: timerBoostCorr]. Active only while the timer's activating
  function is true [help: Timers].
- Lambda guard: `Boost target correciton` (`lgBoostCorr`, vendor spelling, %, -100 to 0, default 0) cuts the boost target when the guard
  acts [menu: Fueling/Lambda guard/Boost target correciton; help: Fueling#Lambdaguard; def: lgBoostCorr]. See [lambda.md](lambda.md).
- DBW: `DBW/Boost target Limit` (`dbwBoostTargetLimit`): throttle limit % (0 to 100, default 100) over boost `kPa` (6 points, bins
  hex `14 28 3C 50 64 78` = 20 to 120), meant against boost creep [help: DBW#BoosttargetLimit; def: dbwBoostTargetLimit,
  dbwBoostTargetLimitBin]. The axis follows `boostTarget` (gauge) [def: dbwBoostTargetLimitBin].
  See [dbw.md](dbw.md).

## 12. Overboost protection (which pressure it uses)

Menu `Boost/Overboost protection` [menu: Boost/Overboost protection]:

`Enable` (`boostCutEnable`, bool, default 0 = off), `Overboost limit` (`boostCutOverboostLimit`, `kPa`, 0 to 255, 20), `Overboost duration`
(`boostCutOverboostDuration`, ms, 0 to 5000, 200), `Fuel cut duration` (`boostCutOverboostCutTime`, ms, 0 to 2000, 200)
[def: boostCutEnable, boostCutOverboostLimit, boostCutOverboostDuration, boostCutOverboostCutTime].

- The limit is a pressure above the boost target, in kPa [help: Boost#Overboostprotection]. Boost and target are both gauge, so it is a
  difference of gauge values, not an absolute MAP threshold. Which target it follows (after limits, corrections, LC or ALS
  overrides) is not documented.
- The fuel cut lasts at least `Fuel cut duration`. Engine protection code `OVEB` [enum: engineProtection], injector cut source
  `Overboost` [enum: injCutSrc]. Details and other protections: [protection.md](protection.md).

## 13. Log channels

All from `XML/Log/version3_061.xml`; group `Boost` unless noted [logdef: Boost].

`Boost` (`Boost`, kPa g, measured; group also `Launch control, Basic, Pressure`), `Boost Target` (`boostTarget`, kPa g, final target),
`Boost Target From Table` (`boostTargetFromTable`), `Boost target limit` (`boostTargetLimit`, lowest limit), `Boost target correction`
(`boostTargetCorr`, %, aggregated), `Boost DC` (`boostDC`, %, divider 2), `Boost DC feedback table` (`boostDCFromTable`, divider 2),
`Boost PID correction` (`boostPIDCorrection`, %), `Boost source` (`boostSource`), `Boost out of margin` (`boostOutOfMargins`),
`Boost output disabled` (`boostOutputDisabled`), `Boost tables blend` (`boostTablesBlend`, %), `Boost lambda guard corr.`
(`lgBoostCorrection`), `EWG target` (`ewgTarget`, %), `EWG output DC` (`ewgDC`, -100 to 100 %), `EWG position` (`ewgPosition`, divider 2.55),
`EWG pos sensor status` (`ewgPosSensorStatus`), `CO2 output DC` (`co2OutputDC`), `Pre throttle boost pressure`
(`preThrottleBoostPressure`, kPa g, group `Pressure`), `Turboshaft speed` (`turboShaftSpeed`, kRPM). Flags are NO/YES.

[logdef: Boost, boostTarget, boostTargetFromTable, boostTargetLimit, boostTargetCorr, boostDC, boostDCFromTable, boostPIDCorrection,
boostSource, boostOutOfMargins, boostOutputDisabled, boostTablesBlend, lgBoostCorrection, ewgTarget, ewgDC, ewgPosition,
ewgPosSensorStatus, co2OutputDC, preThrottleBoostPressure, turboShaftSpeed]

- The help names differ from the log names: `Boost DC From Table` against `Boost DC feedback table`, `EWG DC` against `EWG output DC`
  [help: Boost#logGroup_Boost; logdef: boostDCFromTable, ewgDC].
- Full channel list: [log-channels.md](log-channels.md).

## 14. Base map observations

[maps: AUDIA3_R32_BUB_FW_3_057_V1] (its note: 400 kPa MAP sensor). What ECUMaster shipped, not advice.

- `boostControlType` 0 (Disable), `boostPIDEnable` 0, `boostCutEnable` 0, `boostXAxis` 1 (PPS). `boostTarget1` and `boostTarget2` flat 0x32 = 50 kPa g; `dcBoostRef1` and `ewgFeedForwardDC` all 0;
  limit tables 0x1F4 = 500 kPa g (not the 1000 default); corrections all 0; `lcBoostTarget` first column 0x40 = 64 then 0x28 = 40 kPa g;
  `boostBlendTargetSource` 0; `ewgType` 0; `ewgMin` 10 and `ewgMax` 240 [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- The web-site V3 maps Ford Focus ST225 and Lexus IS200 are encrypted and were not read. This map has boost control disabled.

## 15. V2 and Classic differences

V2 (`version2_175.xml`) and Classic (`version1_227.xml`) have one `Boost` menu with fewer features [menu2: Boost; menu1: Boost].

- Control type: `boostEnabled` checkbox `Enable boost control` plus `Boost control type` with `Open loop` 0 and `Closed loop` 1
  [def2: boostEnabled, boostControlType; enum2: boostControlType; def1: boostEnabled; enum1: boostControlType]. V3 has no
  `Enable` bool; `Disable` is a control type value.
- V2 and Classic targets are absolute MAP. V2 `boostTarget1`/`2`: 10 x 10 bytes, unit `kPa`, `divider="-2"` so file x 2 = kPa
  (`offset="50"` only shifts the bounds), default 25 = 50 kPa; Classic 16 x 20 words, `kPa`, min 25, default 150 [def2: boostTarget1;
  def1: boostTarget1]. Base maps: cells at part throttle hold 100 kPa (atmosphere) and rise with throttle, V2 Subaru EJ20 to 200,
  Classic Abarth T-Jet to 185 [maps: Subaru_Impreza_STI_EJ20_(4_triggers), Fiat 500 Abarth 1.4 T-Jet]; the migration guide names
  MAP as V2's basis [pdf: migration p11]. V2 overboost limit = "pressure difference between MAP and Boost target"
  [help2: Engineprotection_Overboostprotection.html]. Converting to V3: subtract barometric pressure (about 100 kPa).
- Tables: V2 and Classic have two DC ref tables (`DC ref #1`, `#2`) as well as two target tables; V3 has one DC table, 8 x 8 over boost
  target. V2 grid 10 x 10 (TPS by RPM), Classic 16 x 20 [def2: dcBoostRef1, dcBoostRef2; def1: dcBoostRef1, dcBoostRef2]. V2/Classic `enableMAPControlBoost` changes the X axis: V2 list `boostDcRefXaxis`
  `TPS` 0, `MAP` 1, `Boost target` 2; Classic is a bool "MAP based DC REF table" [enum2: boostDcRefXaxis; def1: enableMAPControlBoost].
- Switch and blend: V2 `Boost switch type` (`Disable` 0, `Switch tables` 1, `Blend tables` 2) with `Boost switch/blend input`; rotary blend by
  `Boost tbl. blend` (10 points, same default as V3) and `Boost blend cal.` (volts per position); Classic only `Boost switch input`. Both
  have `Flex Fuel/Boost blend` (`flexFuelBoostBlend`, 9 points over ethanol, divider 2) blending DC ref and target together
  [enum2: boostSwitchType; def2: boostAdjBlend, boostAdjPosCal, flexFuelBoostBlend; menu2: Flex Fuel/Boost blend; menu1: Flex Fuel/Boost blend].
- Scaling instead of limits: `Gears scale #1` and `#2` (`gear1Scale` to `gear6Scale`, 0 to 150 %, default 100), `VSS scale`, `IAT scale`,
  `EGT scale` (Classic and V2), `CLT scale` (V2 only); the help says open loop scales the DC ref table and closed loop scales both DC ref
  and Boost target [def2: gear1Scale, vssBoostScale, iatBoostScale, cltBoostScale, egtBoostScale; def1: vssBoostScale, egtBoostScale;
  help2: boost_gearsscale_1.html, boost_VSSscale.html]. Values are percent of 100, not V3's "0 = no change".
- PID: V2 and Classic `kP`, `kI`, `kD` bytes with dividers 2, 4, 4 (defaults 2, 64, 0), `Integral limit`, `Feedback+`, `Feedback-`
  (each 15 %: the maximum change the PID applies to the table DC); V3 has gains in `%/kPa` and min/max output and `Response delay`
  [def2: boostKp, boostKi, boostKd, boostIntegralLimit, boostFeedbackPlus, boostFeedbackMinus; help2: boost_PIDparameters.html].
  `DC error corr.` table (`boostErrDCCorrection`, 8 points, -50 to 50 %, bins `boostDCErrBins` in kPa error) corrects DC by pressure
  error (help: actual minus target) in open and closed loop; no V3 equivalent [def2: boostErrDCCorrection; help2: boost_DCerrorcorr_.html].
- `Solenoid min DC`/`max DC`: defaults 15 and 85 %, divider 1 in V2 and Classic (Classic range 2 to 98); V3 uses divider 2
  [def2: boostValveMinDC, boostValveMaxDC; def1: boostValveMinDC, boostValveMaxDC].
- Disable: V2 `Minimum MAP` (`boostDisableOutputUnder`, kPa, default 100), `Minimum RPM` (default 400, V2 only), `Disable solenoid input`
  (analog input), `Use undriven axle speed for VSS`; Classic `Disable output under` and `Disable solenoid input` [def2:
  boostDisableOutputUnder, boostMinRPM, boostDisableSolenoid, boostUseUndrivenSpeedAsVss; def1: boostDisableOutputUnder,
  boostDisableSolenoid]. No margins, no pre-throttle source, no `Boost source`, no CO2.
- EWG in V2: a group `EWG` with an old-style controller, no CAN, no feedforward; Classic has none. Details: [boost-ewg.md](boost-ewg.md).
- Overboost: V2 has it under `Engine protection/Overboost protection` with V3's names and defaults (20 kPa, 200 ms, 200 ms)
  [menu2: Engine protection/Overboost protection; def2: boostCutEnable, boostCutOverboostLimit, boostCutOverboostDuration,
  boostCutOverboostCutTime], although the migration guide presents overboost protection as new in V3 [pdf: migration p11].
  Classic 1_227 defines no `boostCut*` symbol.
- V2 log channels: `Boost Target`, `Boost DC`, `Boost DC From Table`, `Boost Correction`, `Boost Table set`, `Boost DC PID Correction`,
  `Boost DC error correction`, `Tables blend`, EWG channels; no limit, margin or source channels [logdef2: boostTarget, boostDC,
  boostCorrection, boostTableSet, boostPIDCorrection, boostDCErrCor, boostTablesBlend, ewgTarget].
- Migration: [migration-v2-v3.md](migration-v2-v3.md), [v2-differences.md](v2-differences.md), [classic-differences.md](classic-differences.md).
  V2 base maps Focus and Supra: `boostEnabled` 1, `Open loop`, `boostTarget1` flat hex 32 = 100 kPa absolute, no boost
  [maps: Ford_Focus_ST_RS_Mk2_B5254T, Toyota_Supra_Mk4_2JZ-GTE].

## 16. Flaws to look for

- `boostControlType` 1 or 2 with `Duty cycle feedback` all 0: the DC is only the PID's +/- `Output min`/`Max` band around 0; boost
  cannot be reached in open loop [help: Boost#Boost, Boost#Dutycyclefeedback; def: boostOutputMin, boostOutputMax].
- V3 target cells near 100 kPa g at part throttle: probably copied from an absolute V2 or Classic table [def2: boostTarget1].
- PID enabled with `Margin below target` near 0: the PID resets whenever boost is below target (`Boost out of margin` YES) [help: Boost#Margins].
- `Margin above target` larger than `Overboost limit` (both kPa above target; the defaults 30 and 20 already are): the cut condition is
  met before the margin drops DC to `Min duty cycle` [def: boostMarginAboveTarget, boostCutOverboostLimit; help: Boost#Margins].
- `Tables switch mode` 0 with `Target blend source` `No blend`, or mode 1 with `Tables switch` `None`: the second target table is never used
  [enum: boostBlendTargetSource, switches; menu: Boost/Parameters].
- `Boost source` `Pre throttle sensor` with `Pre throttle boost sensor input` `None`: the failsafe pressure (default 200 kPa) probably feeds the
  controller [def: boostSource, prethrottleBoostInput, prethrottleBoostFailSafe] [assumed].
- `boostCutEnable` 0 on a project with a boost target above 0 kPa g (off by default) [def: boostCutEnable].
