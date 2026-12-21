# EMU Black: electronic wastegate (EWG) and CO2 dome pressure control
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Electronic wastegate (EWG)
- CO2 dome pressure target
- V2 and Classic differences
- Flaws to look for

Companion of [boost.md](boost.md) (control type, targets, `Duty cycle feedback`, boost PID, margins, overboost). H-bridge
hardware and the DBW use of bridge 1: [dbw.md](dbw.md).

## Electronic wastegate (EWG)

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
  actuator holds position when unpowered; with spring, per the help, the `EWG feedforward` table is the base, modified by the PID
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
- EWG over CAN (`EWG output` `Use CAN BUS`, `CAN ID(hex)` `ewgCANControlID`, default raw 1907 = 0x773, range 50 to 2047)
  [def: ewgCANControlID]. The bridge's defaults are `CAN ID` 0x770 (stream 0x770 to 0x773) and `CAN Input ID` 0x774
  [shared-can-modules.md](shared-can-modules.md) section Dual H-Bridge. With both left at default they clash: the ECU sends the EWG
  frame on 0x773, the bridge listens on 0x774 and itself sends its ID+3 frame (Position 1) on 0x773. Two consistent setups:
  - (a) Bridge `CAN Input ID` 0x773 with `CAN ID` 0x770, ECU at default: this is the help's bridge configuration picture
    (DIR and PWM inputs on `CAN Word W1`) [help: Boost#EWG]. With the input ID inside its own stream range the bridge does
    not send the stream frame on that ID, so its ID+3 frame (Position 1) is dropped
    [shared-can-modules.md](shared-can-modules.md) section Dual H-Bridge.
  - (b) Bridge left at `CAN Input ID` 0x774, ECU `ewgCANControlID` set to 0x774 (raw 1908). This collides with DBW:
    `DBW Mode` "Use DUAL H-BRIDGE CAN" (2) sends its control frame on fixed ID 0x774 [help: DBW#Parameters;
    enum: dbwMode], so with a CAN-driven DBW on the same bus (b) puts two control frames on one ID; in that case use (a).
    How the bridge reacts to that is not documented.
- Wiring: motor to `HBRIDGE 2`, 8 A limit; the Dual H-Bridge module is configured in its own light client [help: Boost#EWG, Boost#Boost].

## CO2 dome pressure target

`Control type` 3 [enum: boostControlType]. Two solenoids (pressure source and vent) and a wastegate dome pressure sensor. In this
mode the Boost target tables hold the target dome pressure, not boost pressure [help: Boost#CO1].

- Settings (`Boost/CO2`) [def: co2PressureSrcOutput, co2VentSrcOutput, co2Frequency, co2MinDC, co2MaxDC, co2OverrideDC, co2OverridenDC,
  co2KP, co2KI, co2KD, co2IntegralLimitMin, co2IntegralLimitMax, co2Deadband, co2PIDOutputMin, co2PIDOutputMax]:
  `Pressure source output`, `Vent output` (list `auxOutputsBoost`); `Solenoids frequency` 5 to 200 Hz, 30; `Solenoids min DC` 5 to 45 %, 15;
  `Solenoids max DC` 55 to 95 %, 85; gains (divider 1024) 400, 4000, 11; integral limits -20 and 20 %; `Deadband` 1 to 20 kPa, 5;
  `Output min` -90 %, `Output max` 90 %; `Override DC` with `Overriden DC` -100 to 100 %.
- `Overriden DC` scale per help: -1 % to -100 % drive the vent solenoid from `Solenoids min DC` to `Solenoids max DC`, +1 % to
  +100 % the pressure source solenoid likewise, 0 closes the solenoid [help: Boost#CO1]. `Deadband`: PID off below this error.
- Output sign: `CO2 output DC` positive opens only the pressure source solenoid, negative opens the vent, 0 closes both
  [help: Boost#CO1; logdef: co2OutputDC].
- A dome sensor status other than OK sets `CO2 output DC` to -50 % (dome vents to 0 kPa g); a stopped engine sets 0 %; overboost protection still
  works, based on boost pressure [help: Boost#CO1].
- Channels: `Wastegate dome pressure` (`kPa g`) and `Wastegate dome press. status` [logdef: wastegateDomePressure, wastegateSensorStatus].

## V2 and Classic differences

- EWG in V2: a group `EWG` in the Boost menu with `Enable`, `Freqency`, `Invert direction`, `Position sensor`, `Invert position`, `Sensor min`,
  `Sensor max` (divider 51), `kP`, `kI`, `kD`, `Integral limit`, and table `EWG base DC.` (8 x 5, X = EWG target, Y =
  backpressure, `bar`, -100 to 100 %) [menu2: Boost/EWG; def2: ewgEnableControl, ewgInvertDirection, ewgInvertInput, ewgBaseDC,
  ewgBackPressureBins]. V2 gains are bytes (`ewgkP` divider 64, default 16), same four frequency options [def2: ewgkP; enum2: ewgFrequency].
  No return spring option, no CAN control, no `EWG feedforward`. Classic has no EWG block [menu1: Boost].
- CO2 dome control: no `co2*` or dome pressure symbol in V2 2_175 or Classic 1_227.

## Flaws to look for

- `EWG output` `Use CAN BUS` with `ewgCANControlID` 0x773 and a bridge at `CAN Input ID` 0x774, or `ewgCANControlID` 0x774
  together with `DBW Mode` "Use DUAL H-BRIDGE CAN": an ID clash (section Electronic wastegate (EWG), "EWG over CAN").
- EWG with `Max duty cycle` below 100 % (default 90 %): the target is capped, the gate never fully closes [help: Boost#Parameters].
- `EWG pos sensor status` not OK in a log with a boost target above zero: `HBRIDGE 2` is inactive, the gate does not move [help: Boost#EWG].
- `EWG type` `Without return spring` (0) on a sprung actuator with `EWG feedforward` all 0: the PID alone holds the spring force; the
  definition default is type 0 with a zero table, as in the base map [def: ewgType, ewgFeedForwardDC; maps: AUDIA3_R32_BUB_FW_3_057_V1].
