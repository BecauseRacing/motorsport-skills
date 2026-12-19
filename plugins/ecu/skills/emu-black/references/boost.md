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

Overboost cut details: [protection.md](protection.md). Launch, rolling start, ALS: [motorsport.md](motorsport.md).
Traction: [traction.md](traction.md). Pressure and EWG position sensors: [sensors.md](sensors.md).
Switch and function lists: [inputs-switches.md](inputs-switches.md). DBW: [dbw.md](dbw.md). Lambda guard: [lambda.md](lambda.md).
Pins: [pinouts.md](pinouts.md).

Menu: top-level item `Boost` [menu: Boost]. Names are exact.

## 1. Pressure reference and raw versus displayed

- The controller works on boost relative to atmosphere, not on absolute MAP. The help says so twice, and warns that the
  Boost target tables hold boost, not MAP [help: Boost#Boost, Boost#Boosttarget1].
- Evidence: target tables, limits, margins, LC and ALS targets and the `Boost` log channel carry the unit `kPa g` [def: boostTarget1,
  boostCLTLimit, boostMarginBelowTarget, lcBoostTarget, alsBostTarget; logdef: Boost, boostTarget]; `boostTarget1` default 20 with
  range 0 to 1000 only makes sense as gauge [def: boostTarget1]; the base map target is a flat 50 [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Boost source (`boostSource`): `MAP` (value 0) or `Pre throttle sensor` (value 1). With MAP, boost is MAP minus barometric
  pressure; with the pre-throttle option the sensor before the throttle body is used [enum: boostSource; help: Boost#Parameters].
  The pre-throttle sensor is set up under `Sensors and inputs/Pressure` (`prethrottleBoostInput`, `preThrottleBoostCal`,
  `prethrottleBoostFailSafe` default 200 kPa, absolute or gauge not documented) [menu: Sensors and inputs/Pressure; def: prethrottleBoostFailSafe].
- `Disable output under MAP` (`boostDisableSolenoidUnderMap`, unit `kPa`, default 100) is written against MAP; the unit has no
  `g`, so it reads as absolute MAP [def: boostDisableSolenoidUnderMap; help: Boost#Parameters] [assumed].
- Raw versus displayed is displayed = raw / `divider` (min and max in the definition are raw). Table data in a project
  file is hexadecimal and already shows displayed values, offsets included: tables with `offset="-100"` such as `warmupTbl` hold
  hex 0x32 for +50 % and `TPSScaleTbl` holds signed `-32`, so `boostCLTCorr` data 0 means 0 % [maps: AUDIA3_R32_BUB_FW_3_057_V1;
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
  (sections 5, 8); switch or rotary selection through `Tables switch mode` (section 4) [menu: Boost].
- Electronic wastegate: the motor is driven by the `HBRIDGE 2` output, or by a Dual H-Bridge module over CAN: `EWG output`
  (`ewgOutput`) `Use H-Bridge 2` = 0, `Use CAN BUS` = 1 [enum: ewgOutput; help: Boost#Boost]. `CAN ID(hex)` (`ewgCANControlID`)
  raw default 1907, range 50 to 2047, radix 16 [def: ewgCANControlID]; module side: [shared-can-modules.md](shared-can-modules.md).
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
  `HBRIDGE2 B (6A, G11)` 16. Low side output per the help [help: Boost#Parameters]. The symbol says `max="1"` for a list to 16 [def: boostOutput].
- `Boost pressure filter` options [enum: boostFilter]: `500Hz (no filter)` 0, `125Hz` 1, `31Hz` 2, `12Hz` 3, `6Hz` 4, `3Hz` 5,
  `1Hz` 6. Help: a low cut-off delays the signal and can produce boost oscillation [help: Boost#Parameters].
- In EWG mode `Overriden DC` sets the EWG target; the EWG block has its own overrides (section 9) [help: Boost#Parameters].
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
| `Minimum RPM` | `boostMinRPM` | RPM, 0 to 15000, 500 | below it: DC = per `DC below margin`, PID reset |
| `Margin below target` | `boostMarginBelowTarget` | `kPa g`, -120 to 0, -30 | boost below target by more than this: DC per `DC below margin`, PID reset |
| `Margin above target` | `boostMarginAboveTarget` | `kPa g`, 0 to 120, 30 | boost above target by more than this: DC = `Min duty cycle`, PID reset |
| `Margin hysteresis` | `boostMarginHysteresis` | `kPa g`, 0 to 50, 3 | avoids DC chatter at the margin edge |
| `DC below margin` | `boostDCBelowMargin` | list, 0 | `Max duty cycle` 0 or `DC feedback table` 1 |

[def: boostMinRPM, boostMarginBelowTarget, boostMarginAboveTarget, boostMarginHysteresis, boostDCBelowMargin;
enum: boostDCBelowMargin]

- So the PID is live only in the window from target + `Margin below target` to target + `Margin above target`, and above
  `Minimum RPM` [help: Boost#BoostPID, Boost#Margins]. Outside the window: below = max DC (or table DC), above = min DC.
- Output off conditions [help: Boost#Boost]: MAP below `Disable output under MAP` (`boostDisableSolenoidUnderMap`), or
  `Disable solenoid func.` (`boostDisiableSolenoidFunc`, list `switches`) true. Log: `Boost output disabled` (YES/NO)
  [logdef: boostOutputDisabled]. The disable function appears for `PWM solenoid` only [menu: Boost/Parameters].
- No TPS or pedal threshold exists in the Boost menu; such a condition needs `Disable solenoid func.` fed by a user function
  ([functions.md](functions.md)) [menu: Boost/Parameters].

## 8. Target limits and target corrections

Several limits: the lowest wins. Several corrections: the target is scaled by all of them [help: Boost#Targetlimits,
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

Chain: Boost target, then `Duty cycle feedback` (gives EWG target in %), then boost PID, then EWG PID with position sensor
feedback, then H-bridge DC from -100 to +100 [help: Boost#Boost, Boost#EWG].
Convention for EWG position and target: 0 % = fully open (exhaust bypasses the turbo, minimum boost), 100 % = fully closed
(maximum boost); the position sensor calibration must produce this [help: Boost#EWG, Sensorsandinputs#Othersensors/EWGpositionsensor].

- Position sensor, menu `Sensors and inputs/Other sensors/EWG position sensor` [menu: Sensors and inputs/Other sensors/EWG position sensor]:
  `Signal input` (`ewgInputMain`, list `analogInputsCAN`), `Voltage for 0% (open)` (`ewgMin`, raw 10, divider 51 = 0.20 V),
  `Voltage for 100% (closed)` (`ewgMax`, raw 240 = 4.71 V), `Valid voltage min` (`ewgMainFailSafeMin`, raw 10 = 0.20 V),
  `Valid voltage max` (`ewgMainFailSafeMax`, raw 245 = 4.80 V) [def: ewgInputMain, ewgMin, ewgMax, ewgMainFailSafeMin,
  ewgMainFailSafeMax]. Channel `EWG pos sensor status`: Unassigned, OK, Short to ground, Short to 5V, CAN-BUS [logdef: ewgPosSensorStatus;
  enum: sensorStatus]. Any status other than OK disables `HBRIDGE 2` [help: Boost#EWG]. Error list code `EWG` = position sensor issue
  [pdf: guide3 p18].
- `EWG type` (`ewgType`, menu `Boost/EWG`) [enum: ewgType]: `Without return spring` 0, `With return spring` 1. Without spring the
  actuator holds position when unpowered; with spring the help uses the `EWG feedforward` table as the base, modified by the PID
  [help: Boost#EWG].
- `EWG feedforward` (`ewgFeedForwardDC`): 5 x 5, range -100 to 100, no unit, default 0. X axis: air flow, `g/s` (`airflowBins5`,
  divider 10, default hex `1F4 3E8 5DC 7D0 9C4` = 50, 100, 150, 200, 250 g/s); Y axis: EWG target % (`ewgTargetBins5`, default
  0, 25, 50, 75, 100). The help text prints the Y axis as `[g/s]`; the definition says `%` [def: ewgFeedForwardDC, airflowBins5,
  ewgTargetBins5; help: Boost#EWGfeedforward]. Sign per help: -100 % = full closing current, +100 % = full opening current.
  Airflow stands in for exhaust mass flow. This table is a motor current, so its sign differs from the "100 % = closed" position
  convention [help: Boost#EWGfeedforward].
- EWG PID (`Boost/EWG`): `ewgKP` (unit `%/%`, 0 to 32000, divider 1000, default raw 4000 = 4.0), `ewgKI` (default 4000), `ewgKD` (0),
  `ewgIntegralLimitMin` (-100 to 0, -20 %), `ewgIntegralLimitMax` (0 to 100, 20 %); menu names `Proportional gain`, `Integral gain`,
  `Derivative gain`, `Integral term limit min`, `Integral term limit max` [def: ewgKP, ewgKI, ewgKD, ewgIntegralLimitMin,
  ewgIntegralLimitMax]. No output min and max exist for it.
- Overrides: `Override target` with `Overriden target` (`ewgOverrideTarget`, `ewgOverridenTarget`, 0 to 100 %); `Override DC` with `Overriden DC`
  (`ewgOverrideDC`, `ewgOverridenDC`, -100 to 100 %) [def: ewgOverrideTarget, ewgOverridenTarget, ewgOverrideDC, ewgOverridenDC].
- `EWG freqeuncy` (`ewgControlFrequency`, vendor spelling) options [enum: ewgFrequency]: `1000 Hz` 0, `1500 Hz` 1, `2000 Hz` 2, `2500 Hz` 3.
- `Max duty cycle` (default 90 %) caps the EWG target, so by default the gate never reaches 100 % closed [help: Boost#Parameters; def: boostValveMaxDC].
- Help: `Invert output` reverses the EWG motor direction, but the editor disables it for type 2 [help: Boost#Parameters;
  menu: Boost/Parameters]. Settle on the bench: small positive `Override DC`, watch `EWG position`.
- `ewgEnableControl`, `ewgFeedbackInput`, `ewgInvertInput` exist in the V3 definition but no menu item uses them
  [def: ewgEnableControl, ewgFeedbackInput, ewgInvertInput].
- Wiring: motor to `HBRIDGE 2`, 8 A limit; the Dual H-Bridge module is configured in its own light client [help: Boost#EWG, Boost#Boost].

## 10. CO2 dome pressure target

`Control type` 3 [enum: boostControlType]. Two solenoids (pressure source and vent) and a wastegate dome pressure sensor. In this
mode the Boost target tables hold the target dome pressure, not boost pressure [help: Boost#CO2].

- Settings (`Boost/CO2`) [def: co2PressureSrcOutput, co2VentSrcOutput, co2Frequency, co2MinDC, co2MaxDC, co2OverrideDC, co2OverridenDC,
  co2KP, co2KI, co2KD, co2IntegralLimitMin, co2IntegralLimitMax, co2Deadband, co2PIDOutputMin, co2PIDOutputMax]:
  `Pressure source output`, `Vent output` (list `auxOutputsBoost`); `Solenoids frequency` 5 to 200 Hz, 30; `Solenoids min DC` 5 to 45 %, 15;
  `Solenoids max DC` 55 to 95 %, 85; gains (divider 1024) 400, 4000, 11; integral limits -20 and 20 %; `Deadband` 1 to 20 kPa, 5;
  `Output min` -90 %, `Output max` 90 %; `Override DC` with `Overriden DC` -100 to 100 %.
- Output sign: `CO2 output DC` positive opens only the pressure source solenoid, negative opens the vent, 0 closes both
  [help: Boost#CO2; logdef: co2OutputDC].
- Dome sensor status not OK sets `CO2 output DC` to -50 % (dome vents to 0 kPa g); engine stopped sets 0 %; overboost protection still
  works, based on boost pressure [help: Boost#CO2].
- Channels: `Wastegate dome pressure` (`kPa g`) and `Wastegate dome press. status` [logdef: wastegateDomePressure, wastegateSensorStatus].

## 11. Links to launch, rolling start, ALS, timers, lambda guard, DBW

- Launch control: `Boost target selector` (`lcBoostTargetSelector`, list `rotarySwitches`, default 0 = `Not assigned`) picks the
  column of the `Boost target` table (`lcBoostTarget`, 10 positions, `kPa g`, 0 to 800). The result overrides the boost target of
  the boost control; unassigned uses the first column [help: Sport#Launchctrl_/Boosttarget; def: lcBoostTargetSelector, lcBoostTarget].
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
(`preThrottleBoostPressure`, kPa g), `Turboshaft speed` (`turboShaftSpeed`, kRPM). Flags are NO/YES.

[logdef: Boost, boostTarget, boostTargetFromTable, boostTargetLimit, boostTargetCorr, boostDC, boostDCFromTable, boostPIDCorrection,
boostSource, boostOutOfMargins, boostOutputDisabled, boostTablesBlend, lgBoostCorrection, ewgTarget, ewgDC, ewgPosition,
ewgPosSensorStatus, co2OutputDC, preThrottleBoostPressure, turboShaftSpeed]

- The help names differ from the log names: `Boost DC From Table` against `Boost DC feedback table`, `EWG DC` against `EWG output DC`
  [help: Boost#logGroup_Boost; logdef: boostDCFromTable, ewgDC].
- Full channel list: [log-channels.md](log-channels.md).

## 14. Base map observations

[maps: AUDIA3_R32_BUB_FW_3_057_V1] (its note: 400 kPa MAP sensor). What ECUMaster shipped, not advice.

- `boostControlType` 0 (Disable), `boostPIDEnable` 0, `boostCutEnable` 0, all other boost settings at definition defaults.
  `boostXAxis` 1 (PPS). `boostTarget1` and `boostTarget2` flat 0x32 = 50 kPa g; `dcBoostRef1` and `ewgFeedForwardDC` all 0;
  limit tables 0x1F4 = 500 kPa g (not the 1000 default); corrections all 0; `lcBoostTarget` first column 0x40 = 64 then 0x28 = 40 kPa g;
  `boostBlendTargetSource` 0; `ewgType` 0; `ewgMin` 10 and `ewgMax` 240 [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- The web-site V3 maps Ford Focus ST225 and Lexus IS200 are encrypted and were not read. This map has boost control disabled.

## 15. V2 and Classic differences

V2 (`version2_175.xml`) and Classic (`version1_227.xml`) have one `Boost` menu with fewer features [menu2: Boost; menu1: Boost].

- Control type: `boostEnabled` checkbox `Enable boost control` plus `Boost control type` with `Open loop` 0 and `Closed loop` 1
  [def2: boostEnabled, boostControlType; enum2: boostControlType; def1: boostEnabled; enum1: boostControlType]. V3 has no
  `Enable` bool; `Disable` is a control type value.
- Target tables are absolute in the sources: `boostTarget1` unit `kPa` (no `g`); V2 1-byte cells with `divider="-2"` and `offset="50"` (decoding not verified), Classic 16 x 20
  `kPa` min 25 default 150 [def2: boostTarget1; def1: boostTarget1]. V2 overboost help defines the limit as "pressure
  difference between MAP and Boost target" [help2: Engineprotection_Overboostprotection.html]. A V2 log shows `Boost Target` in `kPa`
  [logdef2: boostTarget]. The absolute basis is read from these units and the help; do not carry `kPa g` values over.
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
  error in open and closed loop; no V3 equivalent [def2: boostErrDCCorrection; help2: boost_DCerrorcorr_.html].
- `Solenoid min DC`/`max DC`: defaults 15 and 85 %, divider 1 in V2 and Classic (Classic range 2 to 98); V3 uses divider 2
  [def2: boostValveMinDC, boostValveMaxDC; def1: boostValveMinDC, boostValveMaxDC].
- Disable: V2 `Minimum MAP` (`boostDisableOutputUnder`, kPa, default 100), `Minimum RPM` (default 400, V2 only), `Disable solenoid input`
  (analog input), `Use undriven axle speed for VSS`; Classic `Disable output under` and `Disable solenoid input` [def2:
  boostDisableOutputUnder, boostMinRPM, boostDisableSolenoid, boostUseUndrivenSpeedAsVss; def1: boostDisableOutputUnder,
  boostDisableSolenoid]. No margins, no pre-throttle source, no `Boost source`, no CO2.
- EWG in V2: a group `EWG` in the Boost menu with `Enable`, `Freqency`, `Invert direction`, `Position sensor`, `Invert position`, `Sensor min`,
  `Sensor max` (divider 51), `kP`, `kI`, `kD`, `Integral limit`, and table `EWG base DC.` (8 x 5, X = EWG target, Y =
  backpressure, `bar`, -100 to 100 %) [menu2: Boost/EWG; def2: ewgEnableControl, ewgInvertDirection, ewgInvertInput, ewgBaseDC,
  ewgBackPressureBins]. No return spring option, no CAN control, no `EWG feedforward`. Classic has no EWG block [menu1: Boost].
- Overboost: V2 has `boostCutEnable`, limit 20 kPa, duration 200 ms, cut 200 ms, same names as V3 [def2: boostCutEnable,
  boostCutOverboostLimit, boostCutOverboostDuration, boostCutOverboostCutTime]; Classic has no `boostCutEnable` symbol [def1: boostCutEnable not present].
- V2 log channels: `Boost Target`, `Boost DC`, `Boost DC From Table`, `Boost Correction`, `Boost Table set`, `Boost DC PID Correction`,
  `Boost DC error correction`, `Tables blend`, EWG channels; no limit, margin or source channels [logdef2: boostTarget, boostDC,
  boostCorrection, boostTableSet, boostPIDCorrection, boostDCErrCor, boostTablesBlend, ewgTarget].
- Migration: [migration-v2-v3.md](migration-v2-v3.md), [v2-differences.md](v2-differences.md), [classic-differences.md](classic-differences.md).
  V2 base maps for the Focus and Supra both have `boostEnabled` 1, `boostControlType` 0 (Open loop), `boostTarget1` flat hex 32
  [maps: Ford_Focus_ST_RS_Mk2_B5254T, Toyota_Supra_Mk4_2JZ-GTE].

## 16. Flaws to look for

- `boostControlType` 1 or 2 with `Duty cycle feedback` all 0: the DC is only the PID's +/- `Output min`/`Max` band around 0, boost
  cannot be reached in open loop [help: Boost#Boost, Boost#Dutycyclefeedback; def: boostOutputMin, boostOutputMax].
- Boost target cells around 100 kPa or more in low-load cells of a V3 project: values from an absolute V2 or Classic table [def2: boostTarget1].
- PID enabled with `Margin below target` near 0: the PID resets whenever boost is below target (`Boost out of margin` YES) [help: Boost#Margins].
- `Margin above target` larger than `Overboost limit` (both kPa above target): the cut condition is met before the margin drops DC to
  `Min duty cycle` [def: boostMarginAboveTarget, boostCutOverboostLimit; help: Boost#Margins].
- EWG with `Max duty cycle` below 100 % (default 90 %): the target is capped, the gate never fully closes [help: Boost#Parameters].
- `EWG pos sensor status` not OK in a log with a boost target above zero: `HBRIDGE 2` is inactive, the gate does not move [help: Boost#EWG].
- `EWG type` `Without return spring` (0) on a sprung actuator with `EWG feedforward` all 0: the PID alone holds the spring force; the
  map default is 0 and a zero table [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `Tables switch mode` 0 with `Target blend source` `No blend`, or mode 1 with `Tables switch` `None`: the second target table is never used
  [enum: boostBlendTargetSource, switches; menu: Boost/Parameters].
- `Boost source` `Pre throttle sensor` with `Pre throttle boost sensor input` `None`: the failsafe pressure (default 200 kPa) probably feeds the
  controller [def: boostSource, prethrottleBoostInput, prethrottleBoostFailSafe] [assumed].
- `boostCutEnable` 0 on a project with a boost target above 0 kPa g (off by default) [def: boostCutEnable].
