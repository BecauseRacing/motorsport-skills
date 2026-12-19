# EMU Black: limiters, protections, cut reasons and overrun

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Reading why power was cut
- 2. Cut, limiter and protection lists in the log
- 3. Hard RPM limit and fuel cut above pressure
- 4. Rev limiters (Rev Limiter 1 and 2, target tables)
- 5. Overboost protection
- 6. Lambda guard
- 7. Oil pressure cut and start interlock
- 8. Fuel pressure protection
- 9. Stuck throttle
- 10. EGT alarm
- 11. Check engine light, protection codes, alarms, logbook
- 12. Sensor failsafe values
- 13. Device password
- 14. Overrun (deceleration fuel cut, pops and bangs)
- 15. Defaults that act
- 16. Contradictions in the vendor files
- V2 and Classic differences
- Flaws to look for

Shown value = raw / `divider` (+ `offset` if given); definition defaults, min and max are raw. Base map facts come
from the one readable V3 base map, `AUDIA3_R32_BUB_FW_3_057_V1` (client and web copy identical); the other three
(`AUDIA3_R32_BUB_FW_3_047_V1`, `Ford_Focus_ST225_MK2_FL_FW_3_066_V1`, `Lexus_is200_1GFE_3_069_V1`) are encrypted.
Launch, rolling start, pit limiter, flat shift, ALS: [motorsport.md](motorsport.md). Gear cut:
[gearbox.md](gearbox.md). Traction: [traction.md](traction.md). Knock: [knock.md](knock.md). Idle cuts:
[idle.md](idle.md). Boost target and limit tables: [boost.md](boost.md). Functions: [functions.md](functions.md).

## 1. Reading why power was cut

Channels (log name, symbol) [logdef: fuelCut, fcProbability, sparkCutPercent, injCutSrc, injCutSrc2, sparkCutSrc,
activeRevLimiter, revLimiterTargetSource, revLimiterTarget, canBusRevLimiterTarget, engineProtection, cel]:

- Fuel Cut `fuelCut` (NO/YES); Fuel cut percent `fcProbability` and Spark cut percent `sparkCutPercent` (%, all
  strategies together).
- Fuel cut source 1 `injCutSrc` and Fuel cut source 2 `injCutSrc2` (log group "FC reason"); Spark cut source
  `sparkCutSrc`.
- Active rev. limiter `activeRevLimiter`; Rev. limiter target source `revLimiterTargetSource`; Rev. limiter target
  `revLimiterTarget` and Rev limiter target CAN BUS `canBusRevLimiterTarget` (RPM).
- Engine protection code `engineProtection`; Check engine code `cel`.
- Overrun status `overrunStatus`, Overrun fuel corr. `overrunFuelCorrection`, Overrun tables index `overrunIdx`
  [logdef: overrunStatus, overrunFuelCorrection, overrunIdx].
- Lambda guard status `lambdaGuardStatus`; flags F. Lambda guard `lgFuelCorrection`, I. Lambda guard
  `lgIgnCorrection`, Boost lambda guard corr. `lgBoostCorrection` [logdef: lambdaGuardStatus, lgFuelCorrection,
  lgIgnCorrection, lgBoostCorrection]. Sensor status channels: [sensors.md](sensors.md); all channels:
  [log-channels.md](log-channels.md).

## 2. Cut, limiter and protection lists in the log

List values as given in `XML/Log/version3_061.xml`. "Bitfield" means `bitfield="1"`; whether `value` is a bit number
or a mask is not stated (section 16).

- `injCutSrc` (Fuel cut source 1, word, bitfield): 0=None; 1=TC; 2=Idle; 3=LC; 4=Rev limiter; 5=Flat shift; 6=Pit
  limiter; 7=ALS; 8=Rolling start; 9=Gear shift; 10=Overboost; 11=Oil press. cut; 12=Stuck throttle; 13=Start / stop;
  14=Overrun; 15=Overpressure [enum: injCutSrc].
- `injCutSrc2` (Fuel cut source 2, word, bitfield): 0=None; 1=Per inj. cut; 2=Cycling idle; 4=Cut over RPM
  [enum: injCutSrc2]. Help maps them: Overpressure = Fuel cut above pressure, Per inj. cut = per cylinder fuel cut of
  the rev limiter, Cut over RPM = the RPM Limit of section 3 [help: MiscElements#log_Fuelcutsource].
- `sparkCutSrc` (Spark cut source, word, bitfield): 0=None; 1=TC; 2=Idle; 3=LC; 4=Rev limiter; 5=Flat shift; 6=Pit
  limiter; 7=ALS; 8=Rolling start; 9=Gear shift; 10=Overrun; 11=Cycling idle; 12=DSG [enum: sparkCutSrc].
- `activeRevLimiter` (3 bits): 0=None; 1=Limiter 1; 2=Limiter 2; 3=RPM fuel cut; 4=Launch control; 5=Rolling start
  [enum: activeRevLimiter].
- `revLimiterTargetSource` (4 bits): 0=None; 1=CLT; 2=IAT; 3=Oil temp; 4=Custom; 5=Ethanol content; 6=User function;
  7=CAN BUS; 8=Fuel pressure prot.; 9=Launch control; 10=Rolling start [enum: revLimiterSource].
- `engineProtection` (ubyte, bitfield): 0=NONE; 1=CLT; 2=EGT; 3=FPRD; 4=OILTL; 5=OILTH; 6=OVEB; 7=STT; 8=OILP
  [enum: engineProtection]. Meanings: CLT coolant temperature, EGT exhaust gas temperature, FPRD fuel pressure
  protection active, OILTL oil temperature low, OILTH oil temperature high, OVEB overboost, STT stuck throttle
  protection active, OILP oil pressure low [pdf: guide3 p18]. Which V3 setting raises CLT, EGT, OILTL or OILTH is not
  documented (V3 has no CLT or oil temperature protection block; see section 4 and V2 differences).
- `cel` (word, bitfield): 0=NONE; 1=CLT; 2=IAT; 3=MAP; 4=WBO; 5=EGT1; 6=EGT2; 7=EGT ALARM; 8=KNOCK; 9=FF SENSOR;
  10=DBW; 11=FPR; 12=DIFF CTRL; 14=EWG; 15=OILP [enum: checkEngine]. DIFF CTRL is a differential control (oil pump)
  error, EWG an electronic wastegate position sensor error, OILP oil pressure below 0.25 bar [pdf: guide3 p18].
- `overrunStatus` (4 bits): 0=Disabled; 1=Inactive - conditions not met; 2=Enter ignition ramp; 3=Active; 4=Exit
  ignition ramp; 5=Blocked by idle; 6=Blocked by ALS; 7=Blocked by blip; 8=Blocked by CC; 9=Blocked by rev match;
  10=Blocked by DBW CAN control; 11=Disabled by switch [enum: overrunStatus].
- `lambdaGuardStatus` (4 bits): 0=Disabled; 1=Active; 2=Lean cond. waiting; 3=Not active; 4=RPM not in range; 5=MAP
  not in range; 6=TPS not in range; 7=WBO sensor not valid; 8=CLT too low; 9=Transient fuel [enum: lambdaGuardStatus].

## 3. Hard RPM limit and fuel cut above pressure

Menu Fueling / Fuel cut, no enable switch: always armed [menu: Fueling/Fuel cut]. RPM Limit `rpmLimit` (rpm, 1500 to
20000, default 6000, base map 6600); Fuel cut above pressure `fuelCutAbovePressure` (kPa, 1 to 700, default 400, base
map 120); Fuel cut above pressure delay `fuelCutAbovePressureDelay` (ms, 0 to 5000, default 0) [def: rpmLimit,
fuelCutAbovePressure, fuelCutAbovePressureDelay; maps: AUDIA3_R32_BUB_FW_3_057_V1].

- RPM Limit: above it all injectors are off; the last-resort limit, rev limiters of section 4 sit below it
  [help: Fueling#Fuelcut; help: Ignition#Revlimiters]. Log: Active rev. limiter = RPM fuel cut, Fuel cut source 2 =
  Cut over RPM [enum: activeRevLimiter, injCutSrc2]. Hysteresis or resume RPM: not documented.
- Fuel cut above pressure: all injectors off while MAP stays above it for the delay [help: Fueling#Fuelcut]. MAP is
  absolute kPa: the naturally aspirated Audi R32 map holds 120 [maps: AUDIA3_R32_BUB_FW_3_057_V1]. Log: Fuel cut
  source 1 = Overpressure [enum: injCutSrc]. Resume: not documented. 400 kPa never acts with a 250 kPa sensor.

## 4. Rev limiters (Rev Limiter 1 and 2, target tables)

Menu Ignition / Rev limiters [menu: Ignition/Rev limiters]. V3 rebuilt the limiter at trigger decoder level for
faster RPM control, shared with launch control [pdf: migration p13].

Target RPM. There is no single "rev limit" parameter. The target is the lowest of: CLT limit, Ethanol limit, IAT
limit, Oil temp. limit, Custom rev limit (only when its input is set), a function with action "Set rev limiter", the
CAN BUS target, and the fuel pressure protection limit [help: Ignition#Revlimiters; pdf: guide3 p34]. Launch control
and Rolling start drive the same mechanism with their own parameters while active [help: Ignition#Revlimiters].

| Table | Variable | X axis (bins, default) | Default RPM | Base map |
| --- | --- | --- | --- | --- |
| CLT limit | `revLimiterCLTTarget` (5) | Coolant temp. °C: -40, 0, 60, 95, 115 | 15000 | 5000 in every cell |
| Ethanol limit | `revLimiterEthTarget` (4) | Ethanol content %, divider 2 | 15000 | 15000 |
| IAT limit | `revLimiterIATTarget` (4) | Intake air temp. °C: -40, 32, 90, 100 | 15000 | 15000 |
| Oil temp. limit | `revLimiterOILTarget` (5) | Oil temp. °C: 0, 60, 90, 120, 150 | 15000 | 15000 |
| Custom rev limit | `revLimiterCustomTarget` (10) | Pos 0 to 9 (`tcAdjustBins`) | 15000 | 4000 (input Disable) |

Cell range 2000 to 16000 RPM [def: revLimiterCLTTarget, revLimiterCLTTargetBins, revLimiterEthTarget,
revLimiterIATTarget, revLimiterIATTargetBins, revLimiterOILTarget, revLimiterOILTargetBins, revLimiterCustomTarget;
maps: AUDIA3_R32_BUB_FW_3_057_V1]. Bin values are the definition defaults, decoded from hex.

General [menu: Ignition/Rev limiters/General]:

- Custom rev limit input `customRevLimitInput`: 0=Disable; 1..5=Rotary switch 1..5; 10..13=Rotary switch CAN 1..4;
  20..23=Rotary switch BT 1..4 [enum: revLimitersCustomTargetSource]. Picks the rotary switch for the Custom table.
- Rev limiter switching input `revLimitersSwitchInputs` (switch list, `switches`): selects Limiter 1 or Limiter 2
  [def: revLimitersSwitchInputs; help: Ignition#Revlimiters/General]. Which limiter acts with None: not documented.
- CAN BUS target control `revLimitCanBusControlCondition` (switch list, default 0 = None): enables the target received
  by user-defined CAN into the channel Rev limiter target CAN BUS. If no new frame arrives within 500 ms the value goes
  to 20000 RPM [help: Ignition#Revlimiters/General; def: revLimitCanBusControlCondition]. CAN setup: [can.md](can.md).

Rev Limiter 1 and Rev Limiter 2 (same parameters, `revLimit1*` and `revLimit2*`) [menu: Ignition/Rev limiters/Rev
Limiter 1]:

| Display name | Variable | Unit, range (shown) | Default | Base map L1 / L2 |
| --- | --- | --- | --- | --- |
| Control range | `revLimit1ControlRange` | rpm, 1 to 1000 | 300 | 100 / 300 |
| Cut type | `revLimit1CutType` | 0=Spark; 1=Fuel; 2=Per cylinder fuel cut | 0 = Spark | Fuel / Fuel |
| Ignition retard | `revLimit1IgnRetard` | °, 0 to 50 (divider 2) | 0 | 20 / 10 |
| Override DBW position | `revLimit1OverrideThrottle` | bool | 0 | off / on |
| Max throttle position | `revLimit1MinThrottlePos` | %, 0 to 100 (divider 2) | 0 | 20 / 30 |

[def: revLimit1ControlRange, revLimit1CutType, revLimit1IgnRetard, revLimit1OverrideThrottle, revLimit1MinThrottlePos;
enum: revLimiterCutType; maps: AUDIA3_R32_BUB_FW_3_057_V1]

- Control range: RPM band below the target where ignition retard and the DBW position are interpolated (DBW between
  the current position and Max throttle position). With Per cylinder fuel cut the cylinders drop out one by one over
  the band, all off at the target [help: Ignition#Revlimiters/RevLimiter1].
- Cut type Spark: percentage spark cut; Fuel: percentage injector cut [help: Ignition#Revlimiters/RevLimiter1].
- Max throttle position is greyed out unless Override DBW position is on [menu: Ignition/Rev limiters/Rev Limiter 1].
  Its variable name says Min but the display name and help say maximum opening [def: revLimit1MinThrottlePos].
- Hidden: `revLimit1CutPercent` and `revLimit2CutPercent` (%, default 90) exist in the definition but in no menu; the
  base map holds 100 [def: revLimit1CutPercent; maps: AUDIA3_R32_BUB_FW_3_057_V1]. Effect not documented.
- Log: Active rev. limiter, Rev. limiter target source, cut source Rev limiter (fuel or spark), Per inj. cut in Fuel
  cut source 2 for per cylinder cut [enum: activeRevLimiter, revLimiterSource, injCutSrc, injCutSrc2, sparkCutSrc].
  The ignition retard sets I.Rev limiter correction, `ignSRLCorr` [logdef: ignSRLCorr].

## 5. Overboost protection

Menu Boost / Overboost protection, new in V3 [menu: Boost/Overboost protection; pdf: migration p11]. Enable
`boostCutEnable` (default 0), Overboost limit `boostCutOverboostLimit` (kPa, 0 to 255, default 20), Overboost duration
`boostCutOverboostDuration` (ms, 0 to 5000, default 200), Fuel cut duration `boostCutOverboostCutTime` (ms, 0 to 2000,
default 200); base map: off, defaults [def: boostCutEnable, boostCutOverboostLimit, boostCutOverboostDuration,
boostCutOverboostCutTime; maps: AUDIA3_R32_BUB_FW_3_057_V1]. When boost exceeds the boost target by the limit for
the duration, fuel is cut for at least the cut duration [help: Boost#Overboostprotection]. The limit is a difference
to the target, so absolute versus gauge does not matter. Log: Fuel cut source 1 = Overboost, Engine protection code
OVEB [enum: injCutSrc, engineProtection]. Needs boost control with a target: [boost.md](boost.md).

## 6. Lambda guard

Menu Fueling / Lambda guard [menu: Fueling/Lambda guard]. When lambda stays leaner than Lambda target by more than
Lean limit for Max lean time inside the window, it applies the fuel, ignition and boost corrections; it is suspended
while spark or fuel is cut [help: Fueling#Lambdaguard]. Lambda target and WBO: [lambda.md](lambda.md). Parameters
(shown units; defaults) [def: lgEnable, lgMinClt, lgMinRPM, lgMaxRPM, lgMinMAP, lgMaxMAP, lgMinTPS, lgMaxTPS,
lgGearCutDelay, lgTransientDelay, lgFuelCutDelay, lgMaxLambdaLean, lgLeantime, lgFuelCorrection0Based,
lgIgnitionRetard, lgBoostCorr]:

- Enable `lgEnable` (0). Window: Min CLT `lgMinClt` (°C, 0 to 100; 80), Min RPM / Max RPM `lgMinRPM` / `lgMaxRPM`
  (rpm; 3000 / 9000), Min MAP / Max MAP `lgMinMAP` / `lgMaxMAP` (kPa, 20 to 600; 80 / 200), Min TPS / Max TPS
  `lgMinTPS` / `lgMaxTPS` (%; 50 / 100). Limits are inclusive [help: Fueling#Lambdaguard].
- Hold-offs (ms, 100 to 1000; 400 each): Gear shift delay `lgGearCutDelay` after a gear shift, Transient delay
  `lgTransientDelay` after a percentage spark or fuel cut, Fuel cut delay `lgFuelCutDelay` after a full fuel cut
  [help: Fueling#Lambdaguard].
- Trigger: Lean limit `lgMaxLambdaLean` (λ, divider 100, 0.05 to 1.00; 0.06) for Max lean time `lgLeantime` (ms, 100
  to 5000; 1000).
- Actions: Fuel correction `lgFuelCorrection0Based` (%, 0 to 100 added fuel; 0), Ignition retard `lgIgnitionRetard`
  (°, divider 2, 0 to 10; 0), Boost target correciton `lgBoostCorr` (%, -100 to 0; 0).
- With all three actions at 0 the guard only detects and logs. How it leaves Active: not documented. Base map: off,
  defaults [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## 7. Oil pressure cut and start interlock

Menu Engine protection / Oil press. cut [menu: Engine protection/Oil press. cut/Parameters]: Oil pressure cut enable
`oilPressureCutEnable` (default 0), Disable when the sensor fails `oilPressCutDisableWhenOilpSensorFails` (0), Oil
pressure start delay `oilPressureStartDelay` (s, 1 to 30; 5), Oil pressure cut delay `oilPressureCutDelay` (ms, 50 to
3000; 300), Oil pressure restart time `oilPressureCutRestartTime` (s, 1 to 30; 5); table Oil press. cut tbl
`oilPressureCutTbl` (bar, divider 16, 0 to 10; 0.5 bar in all 12 cells), X axis `rpmBins8` (default 750 to 7000 RPM)
[def: oilPressureCutEnable, oilPressCutDisableWhenOilpSensorFails, oilPressureStartDelay, oilPressureCutDelay,
oilPressureCutRestartTime, oilPressureCutTbl, rpmBins8].

- Action: inactive for the start delay; then oil pressure under the table value for the cut delay shuts the engine
  off; a restart is possible after the restart time [help: Engineprotection#Oilpress_cut/Parameters].
- Disable when the sensor fails: an open or short circuit turns the strategy off [help:
  Engineprotection#Oilpress_cut/Parameters]. Oil pressure failsafe value defaults to 0 bar [def: oilPressureFailSafe];
  what the cut does on a sensor fault with the box off is not documented.
- Gauge or absolute bar: not documented. Engine oil pressure is logged in bar; client alarm below 0.4
  [logdef: oilPressure]. Log: Fuel cut source 1 = Oil press. cut; code OILP [enum: injCutSrc, engineProtection].
- Base map: off, 0.5 bar everywhere [maps: AUDIA3_R32_BUB_FW_3_057_V1].

Start interlock: Engine start / Cranking / Parameters, Minimum oil pressure to start `minOilPressureToDeliverFuel`
(bar, divider 16, 0 to 5.6, default 0 = off): no fuel below it; ignored on an oil pressure sensor error
[def: minOilPressureToDeliverFuel; help: Enginestart#Cranking/Parameters]. Start delay: [fuel-start.md](fuel-start.md).

## 8. Fuel pressure protection

Menu Engine protection / Fuel pressure prot., needs a calibrated fuel pressure sensor [menu: Engine protection/Fuel
pressure prot.; help: Engineprotection#Fuelpressureprot_]. Enable `fprFailSafeEnable` (display name "Enable " with a
trailing space; default 0), Minimum pressure error `fprMinError` and Maximum pressure error `fprMaxError` (kPa, 1 to
250; 50 each), Delay `fprDelay` (ms, 50 to 5000; 100), Enable rev. limit `fprLimitRPM` (0), Rev. limit `fprRPM` (no
unit in the definition, 1000 to 20000; 3000) [def: fprFailSafeEnable, fprMinError, fprMaxError, fprDelay,
fprLimitRPM, fprRPM].

- Trigger: effective fuel pressure more than Minimum pressure error below its target or more than Maximum pressure
  error above it, for Delay [help: Engineprotection#Fuelpressureprot_]. Effective fuel pressure is logged in kPa g
  [logdef: effectiveFuelPressure]; target model: [fuel.md](fuel.md).
- Action: code FPRD; with Enable rev. limit the rev limiter target becomes Rev. limit (source Fuel pressure prot.);
  CEL FPR only with Report fuel pressure failure [help: Engineprotection#Fuelpressureprot_; enum: engineProtection,
  revLimiterSource, checkEngine]. Recovery: not documented. Base map: off [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## 9. Stuck throttle

Menu Engine protection / Stuck throttle [menu: Engine protection/Stuck throttle]. Enable `stEnable` (default 0),
Minimum RPM `stMinRPM` (rpm, 500 to 20000, default 1000), TPS level `stTPSLevel` (%, 5 to 100, default 30), Brake
timeout `stBrakeTimeout` (ms, 400 to 3000, default 600) [def: stEnable, stMinRPM, stTPSLevel, stBrakeTimeout].
Action: with throttle above TPS level and RPM above Minimum RPM, pressing the brake cuts fuel after Brake timeout
[help: Engineprotection#Stuckthrottle]. The block has no brake input setting; the brake pedal is the input
"Brake pedal" (switch list value 251) set elsewhere: [inputs-switches.md](inputs-switches.md) [enum: switches]. Log:
Fuel cut source 1 = Stuck throttle; Engine protection code STT [enum: injCutSrc, engineProtection]. Base map: off.

## 10. EGT alarm

Menu Engine protection / EGT Alarm [menu: Engine protection/EGT Alarm]. Signal only, no cut.

- Alarm type `egtAlarmType`: 0=No alarm; 1=EGT Channel 1; 2=EGT Channel 2; 3=EGT Channel 1 or 2; 4=Any CAN EGT channel
  [enum: egtAlarmType]. Default 0.
- Alarm output `egtAlarmOutput` (aux output list), Invert output `egtAlarmInvOutput` [def: egtAlarmOutput,
  egtAlarmInvOutput]. The output may stay unassigned if the CEL reports the alarm [help: Engineprotection#EGTAlarm].
- EGT temperature `egtAlarmTemperature` (°C, 100 to 1200, default 950); EGT temperature ALS LC
  `egtAlarmTemperatureALSLC` (°C, 100 to 1500, default 950), used while ALS or launch control is active
  [def: egtAlarmTemperature, egtAlarmTemperatureALSLC; help: Engineprotection#EGTAlarm].
- Log: CEL EGT ALARM when Report EGT alarm is ticked [enum: checkEngine]. EGT fuel correction and boost EGT limit:
  [fuel.md](fuel.md), [boost.md](boost.md). Base map: No alarm, 950 / 950 °C.

## 11. Check engine light, protection codes, alarms, logbook

Menu Engine protection / Check engine light [menu: Engine protection/Check engine light]:

- Check engine light output `checkEngineLightOutput` (list `auxOutputsIgnitionCanDash`): 0=None; Aux 1..6; Injector
  1..6; HBRIDGE1 A/B; HBRIDGE2 A/B; Ignition output 1..6; 99=CAN-Bus; default None, and the report boxes stay greyed
  until an output is chosen [enum: auxOutputsIgnitionCanDash; menu: Engine protection/Check engine light].
- Invert output; report boxes, all default 0: `failReportWBO`, `failReportIAT`, `failReportCLT`, `failReportMAP`,
  `failReportEGT1`, `failReportEGT2`, `failReportEGTAlarm`, `failReportKnocking`, `failReportFFSensor`,
  `failReportDBW`, `failReportFPR` [def: failReportWBO, failReportFPR].
- Vehicle CAN stream: choose CAN-Bus and tick the codes; the stream shows the lamp on whenever the engine is stopped
  [help: Engineprotection#Checkenginelight]. A function with action "Set check engine" also lights it (User fn check
  engine flag) [pdf: guide3 p34; logdef: userFnCheckEngineFlag]. Codes: section 2 [pdf: guide3 p18].

Client alarms are display only (Channel Properties, Alarm tab, Greater or Lower than a value; shown in the toolbar and
Tune Display) [pdf: guide3 p50, p72]; the log definition ships some, for example EGT 1 and 2 above 950 °C
[logdef: Egt1, Egt2]. Logbook (Tools, in ECU flash): max RPM, MAP, CLT, IAT, EGT, VSS, full throttle time, error
codes since reset, watchdog resets, WBO cal, last make permanent [pdf: guide3 p70]. Read it first after a failure.

## 12. Sensor failsafe values

A failed sensor is replaced by its failsafe value: CLT failsafe value `failSafeCLTValue` (default 80 °C), IAT failsafe
value `failSafeIATValue` (25 °C) in Sensors and inputs / IAT, CLT / Failsafe; MAP failsafe value `failSafeMAPValue`
(100 kPa; base map 70) in Sensors and inputs / MAP, BARO / Parameters [def: failSafeCLTValue, failSafeIATValue,
failSafeMAPValue; menu: Sensors and inputs/IAT, CLT/Failsafe; maps: AUDIA3_R32_BUB_FW_3_057_V1]. Pressure and other
temperature failsafes, TPS/PPS valid voltage windows and the status channels: [sensors.md](sensors.md).

## 13. Device password

V3 has no password parameter in the project: Tools / Device password locks the ECU, shown by a padlock in the status
bar. After an ECU restart the password is needed to connect; the client keeps it for the session. While locked, Quick
save during Make permanent is off. On connect to a locked ECU: Quit, Enter password, Load package (encrypted
calibration package; not yet available), Restore to default (erases all data and the password) [pdf: guide3 p42].
A lost password cannot be recovered; only a factory reset helps [pdf: migration p6].

## 14. Overrun (deceleration fuel cut, pops and bangs)

Menu Overrun [menu: Overrun]. Two table sets (index 1 and 2), switched by Tables switching / Switch Overrun tables
`tblsOverrun` [help: Overrun#Overrun; def: tblsOverrun]. The V3 strategy is new: torque ramp before the cut, or an
aggressive setup [pdf: migration p11].

Parameters [menu: Overrun/Parameters]:

| Display name | Variable | Unit, range (shown) | Default | Base map |
| --- | --- | --- | --- | --- |
| Enable | `overrunEnable` | bool | 0 | 1 |
| Active when PPS below | `overrunPPSOn` | %, 0 to 100 (divider 10) | 2.0 | 2.0 |
| Inactive when PPS above | `overrunPPSOff` | %, 0 to 100 (divider 10) | 3.0 | 3.0 |
| Active when RPM above | `overrunRPMActive` | RPM, 600 to 10000 | 2200 | 2500 |
| Inactive when RPM below | `overrunRPMInactive` | RPM, 600 to 10000 | 2000 | 1800 |
| Ignition enter rate | `overrunIgnEnterRate` | °/cycle, 0.5 to 50 (divider 2) | 4 | 50 |
| Ignition exit rate | `overrunIgnExitRate` | °/cycle, 0.5 to 50 (divider 2) | 4 | 2 |
| Exit fuel enrichment (trailing space) | `overrunExitEnrich` | %, 0 to 250 | 30 | 30 |
| Exit fuel enrich. decay rate | `overrunExitDecayRate` | %/cycle, 1 to 100 | 20 | 10 |
| Override DBW | `overrunDBWOverride` | bool | 0 | 0 |
| Disable switch | `overrunDisableSwitch` | switch list | 0 = None | None |

[def: overrunEnable, overrunPPSOn, overrunPPSOff, overrunRPMActive, overrunRPMInactive, overrunIgnEnterRate,
overrunIgnExitRate, overrunExitEnrich, overrunExitDecayRate, overrunDBWOverride, overrunDisableSwitch;
maps: AUDIA3_R32_BUB_FW_3_057_V1]

Tables, 8 cells each, X axis `overrunRPMBins` (Engine RPM, default 1000 to 8000 in 1000 steps; base map 1000 to 6000):

| Table (set 1 / set 2) | Variable | Unit, range | Default | Base map set 1 |
| --- | --- | --- | --- | --- |
| Ignition angle 1 / 2 | `overrunIgnition` / `overrunIgnition2` | °BTDC, -30 to 30 (divider 2) | 0 | 7 in every cell |
| Fuel corr. 1 / 2 | `overrunFuel` / `overrunFuel2` | %, -100 to 150 (offset -100) | -100 | 0, -60, -80, then -100 |
| Spark cut 1 / 2 | `overrunSparkCut` / `overrunSparkCut2` | %, 0 to 100 | 0 | 0 |
| DBW override 1 / 2 | `overrunDBW` / `overrunDBW2` | %, 0 to 25 (divider 10) | 5.0 | 10, 17, 22.1, then 25 |

[def: overrunRPMBins, overrunIgnition, overrunFuel, overrunSparkCut, overrunDBW; maps: AUDIA3_R32_BUB_FW_3_057_V1].
Base map set 2: fuel -100 everywhere, ignition 0, DBW 5.0 % [maps: AUDIA3_R32_BUB_FW_3_057_V1].

States and sequence [help: Overrun#Overrun]:

- Entry: PPS below Active when PPS below and RPM above Active when RPM above. On a cable throttle PPS equals TPS
  [help: Overrun#Parameters]. The block has no entry delay parameter [menu: Overrun/Parameters].
- Enter ignition ramp: timing moves to the Ignition angle table at Ignition enter rate; fuel still from VE, no fuel
  correction; DBW from the override table if Override DBW is on.
- Active: timing from Ignition angle; fuel times (1 + Fuel corr.): -100 % is a full cut, 0 % no change, 100 % double;
  spark cut from Spark cut (percentage of ignition events) [help: Overrun#Fuelcorr_1, Overrun#Sparkcut1].
- Exit (PPS above Inactive when PPS above, or RPM below Inactive when RPM below): Exit ignition ramp, timing returns at
  Ignition exit rate, fuel correction replaced by Exit fuel enrichment that decays by Exit fuel enrich. decay rate per
  engine cycle [help: Overrun#Parameters].
- Blocked: idle, ALS, blip, cruise control, rev matching or DBW CAN control take precedence (statuses 5 to 10);
  Disable switch gives status 11 [enum: overrunStatus]. 3.060 fixed a spark cut fault when overrun was blocked by
  blip [pdf: changelog3 p1].
- Log: Fuel cut source 1 = Overrun, Spark cut source = Overrun, DBW target source = Overrun [enum: injCutSrc,
  sparkCutSrc, dbwTargetSource]. Blip and rev matching: [gearbox.md](gearbox.md).

## 15. Defaults that act

New V3 project (definition defaults):

- Acting: RPM Limit 6000 rpm (full fuel cut); Fuel cut above pressure 400 kPa, 0 ms delay [def: rpmLimit,
  fuelCutAbovePressure, fuelCutAbovePressureDelay].
- Rev limiter tables 15000 RPM, above RPM Limit: no rev limiter acts until a table, function or CAN target is lowered;
  both limiters default to Cut type Spark [def: revLimiterCLTTarget, revLimit1CutType, revLimit2CutType].
- Off: overrun (no deceleration fuel cut at all), lambda guard, overboost, oil pressure cut, oil pressure start
  interlock (0 bar), fuel pressure protection and its rev limit, stuck throttle, EGT alarm, CEL output and all report
  boxes, CAN rev limit [def: overrunEnable, lgEnable, boostCutEnable, oilPressureCutEnable,
  minOilPressureToDeliverFuel, fprFailSafeEnable, fprLimitRPM, stEnable, egtAlarmType, checkEngineLightOutput,
  revLimitCanBusControlCondition].
- Armed values once enabled: oil cut 0.5 bar at all RPM; overrun Fuel corr. -100 % (full cut above 2200 RPM);
  overboost 20 kPa over target for 200 ms [def: oilPressureCutTbl, overrunFuel, boostCutOverboostLimit].

Readable V3 base map: RPM Limit 6600, Fuel cut above pressure 120 kPa, CLT limit 5000 RPM at every temperature (so
the limiter target is 5000), both limiters Fuel, overrun on, sections 5 to 11 off [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## 16. Contradictions in the vendor files

- Help item "FC reason" lists V2 per-reason channels [help: MiscElements#log_FCreason]; the V3 log has only Fuel cut
  source 1 and 2 in group FC reason [logdef: injCutSrc, injCutSrc2]. Use section 2.
- Help swaps the texts of Spark cut percent and Fuel cut percent [help: Ignition#Revlimiters/logGroup_Revlimiters];
  the log definition puts `sparkCutPercent` under Ignition, `fcProbability` under Fueling [logdef: sparkCutPercent].
- Help lists target sources up to Fuel pressure prot. and limiters up to RPM Fuel cut; the log definition adds Launch
  control and Rolling start to both [enum: revLimiterSource, activeRevLimiter]. Overrun help blames rev matching for
  "Blocked by DBW CAN control" and misses 11 "Disabled by switch"; Lambda guard help misses 3 "Not active"
  [help: Overrun#Overrun; enum: overrunStatus, lambdaGuardStatus].
- Bitfield values: `injCutSrc` 1 to 15 in a word (bit numbers?), `injCutSrc2` 1, 2, 4 (masks?), `engineProtection`
  1 to 8 in a ubyte (bit 8 does not fit) [enum: injCutSrc, injCutSrc2, engineProtection]. Verify on a known cut.
- `revLimit1CutType` max 11 for three options; `customRevLimitInput` unit % and min 20 [def: revLimit1CutType,
  customRevLimitInput]. No known effect.
- Fuel cut help puts RPM Limit below the rev limiter [help: Fueling#Fuelcut]; rev limiter help puts the limiters below
  RPM Limit [help: Ignition#Revlimiters]. The second fits the design (RPM Limit = full cut).

## V2 and Classic differences

- Rev limiting: V2 and Classic have one Ignition / Soft Rev Limiter: Enable soft rev limiter `enableSoftRevLimiter`
  (0), Rev limit `revLimit` (5000), Control range `controlRange`, Cut type `softRevLimiterCutType` (0=Spark; 1=Fuel),
  Spark cut percent `softLimiterCurSparkPercent` (90), Ignition retard `softLimiterIgnRetard` [def2:
  enableSoftRevLimiter, revLimit, softRevLimiterCutType; enum2: cutType; def1: enableSoftRevLimiter; enum1: cutType;
  help2: ignition_softrevlimiter.html]. No target tables, no Per cylinder fuel cut. Classic RPM maxima are 18000
  [def1: rpmLimit, revLimit]. Migration: [migration-v2-v3.md](migration-v2-v3.md).
- Per inj. fuel cut (Fueling): Injector 1..8 cut off RPM (default 20000), Hysteresis 50 rpm, V2 and Classic only
  [def2: enablePerInjectorFuelCut, injCutHysteresis; def1: enablePerInjectorFuelCut].
- Fuel cut above pressure delay: V2 and Classic divider 2, raw max 2000 (0 to 1000 ms); V3 divider 1, 0 to 5000 ms
  [def2: fuelCutAbovePressureDelay; def1: fuelCutAbovePressureDelay].
- Overrun: no Overrun item. Decel cut is in Fueling / Fuel cut without an enable: Fuel cut under pressure
  `fuelCutUnderPressure` (kPa, 15), Fuel cut TPS limit `fuelCutTPSLimit` (3 %), Fuel cut above RPM `fuelCutAboveRPM`
  (2300), Fuel resume below RPM `fuelResumeBelow` (2000), Inc. cut RPM when afterstart, Overrun fuel cut decay rate
  (100 % = full cut in one revolution), Overrun resume enrichment, Resume enrichment decay rate, Disable spark when
  overrun fuel cut, Use PPS instead of TPS [def2: fuelCutUnderPressure, fuelCutTPSLimit, fuelCutAboveRPM,
  fuelResumeBelow, overrunCutRate, disableSparkDuringDecceleration; def1: fuelCutUnderPressure; help2:
  Fuelling_Fuelcut.html]. A fresh V2 or Classic project cuts fuel on decel; a fresh V3 project does not.
- Temperature protection: V2 Engine protection / CLT protection and Oil temp. protection, each a high and a low
  temperature switch replacing the fuel cut limit and the soft limiter RPM (105 / 30 °C, 6000 / 5700 RPM, all off)
  [def2: enableHighCLTProtection, highCLTSRevLimiter, enableHighOilTempProtection; help2:
  Engineprotection_CLTprotection.html]. Classic: CLT only, Other / Engine protection [def1: enableHighCLTProtection;
  help1: other_engineProtection.html]. V3 uses the CLT and Oil temp. limit tables instead.
- Lambda guard: V2 delays 50 to 255 ms (200); Fuel correction `lgFuelCorrection` 100 to 150 % (100 = none); WG DC
  scale `lgWGDCScale` and DBW pos scale `lgDBWPosScale` instead of a boost target correction [def2: lgGearCutDelay,
  lgFuelCorrection, lgWGDCScale, lgDBWPosScale; help2: Fuelling_LambdaGuard.html]. Classic: no lambda guard.
- FPRD Failsafe (V2 Engine protection, Classic Sensors setup): Minimum FPR delta `fprMinDelta` (250 kPa) and Maximum
  FPR delta `fprMaxDelta` (350 kPa), a valid window for fuel pressure minus MAP [def2: fprMinDelta, fprMaxDelta;
  def1: fprMinDelta; help2: Engineprotection_FPRDFailsafe.html].
- Overboost: V2 under Engine protection, same variables and defaults [def2: boostCutEnable]. Classic: none.
- Oil pressure cut: Classic (Other / Oil press. cut) lacks Disable when the sensor fails [def2:
  oilPressCutDisableWhenOilpSensorFails; help1: Other_Oilpress_cut.html]. Neither has Minimum oil pressure to start.
- Stuck throttle: V2 and Classic add Brake switch src `stBrakeSwitch` and Throttle position `stThrottleSrc` (0=Use
  pedal postion; 1=Use throttle plate position) [def2: stBrakeSwitch, stThrottleSrc; enum2: stuckthrottleTPS].
- EGT alarm: texts "EGT Channel #1" etc.; Classic has no option 4 and no ALS LC temperature [enum2: egtAlarmType;
  enum1: egtAlarmType]. Failsafe values: V2 Engine protection / Failsafe, Classic Sensors setup / Failsafe
  [def2: failSafeCLTValue; def1: failSafeCLTValue].
- Password is a project parameter (V2 Other / Password protection, Classic Other / Protection): `passwdEnabled`,
  Copyrights, Contact info, `password`, Enable log when protected, Logging level when protected (0=Log all; 1=Log
  limited, hides ignition, injection, lambda target, cam and VE channels) [def2: passwdEnabled, password,
  loggingLevel; help1: other_protection.html].
- Log: V2 has one YES/NO channel per fuel cut reason in group FC reason (`fcrRevLimiter`, `fcrOverrun`, `fcrCLTProt`,
  `fcrOilProt`, `fcrOilTemp`, `fcrOverboost`, `fcrOverPressure`, `fcrPerInj` and others) and the same
  `engineProtection` list; its `checkEngine` adds 13=DSG [logdef2: fcrRevLimiter, engineProtection; enum2:
  checkEngine]. Classic: no FC reason channels, no protection code, CEL list ends at 11=FPR [enum1: checkEngine].
- Base maps (6 V2, 25 Classic): RPM Limit 4000 to 9200; Fuel cut above pressure 110 to 120 kPa on naturally aspirated
  maps, up to 400 elsewhere; soft limiter on in 2 V2 and 9 Classic maps; lambda guard on in `Opel_Astra_OPC_Z20LEH`
  and `Subaru_Impreza_STI_EJ20_(4_triggers)`; oil pressure cut on only in `Nissan S13 CA18DET` [maps: GM_LS3_idle_only,
  Honda_Civic_K20A2, Opel_Astra_OPC_Z20LEH, Nissan S13 CA18DET].

## Flaws to look for

- RPM Limit at or below the lowest rev limiter target: every hit is a full fuel cut (Active rev. limiter = RPM fuel
  cut). All tables at 15000 with no function or CAN target: no rev limiter at all (sections 3, 4, 15).
- CLT limit flat (base map: 5000 RPM at every temperature): the engine never revs past it hot (section 4).
- Cut type left at default Spark after migrating a V2 map that used Fuel (section 4, V2 differences).
- Override DBW position on with Max throttle position 0: throttle shuts in the control range (section 4).
- Fuel cut above pressure at 400 kPa with a 400 kPa sensor, or below peak boost (absolute): no overpressure
  protection, or a cut at peak boost; delay 0 on a noisy MAP cuts on spikes. Log: Overpressure (section 3).
- Oil pressure cut on with Disable when the sensor fails off and failsafe 0 bar: fault behaviour not documented, test
  it. Table at 0.5 bar at all RPM: protects only at idle pressure (section 7).
- Lambda guard on with all actions 0: logs Active, does nothing. Window left at Max MAP 200 kPa on an engine boosting
  above it: off at peak load, status MAP not in range (section 6).
- Overboost on without boost control: the target-relative limit means nothing (section 5).
- Stuck throttle on with no brake pedal input: never triggers (section 9).
- CEL output None: report boxes greyed, nothing shown (section 11).
- Overrun off after V2 to V3 migration: V2 cut fuel on decel without an enable, V3 does not (section 14).
- Overrun RPM on at or below RPM off, or PPS on above PPS off: no hysteresis, status flips (section 14).
- Overrun Fuel corr. above -100 % with a strongly retarded Ignition angle in the set in use: the pops-and-bangs setup
  [help: Overrun#Ignitionangle1] on every lift. Check `overrunIdx` (section 14).
- Exit fuel enrichment 0: lean tip-in after decel; check lambda after Overrun status 4 (section 14).
- CEL or protection bits decoded with the wrong bit convention (section 16).
