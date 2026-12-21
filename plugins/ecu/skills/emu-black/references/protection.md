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
- 14. Defaults that act
- 15. Contradictions in the vendor files
- V2 and Classic differences
- Flaws to look for

Shown value = file value / `divider`; project `offset` is not applied (the file holds the shown value); definition
defaults, min and max are file values. Base map = `AUDIA3_R32_BUB_FW_3_057_V1`, the one readable V3 base map (the
other three are encrypted). Launch, ALS: [motorsport-als-launch.md](motorsport-als-launch.md); rolling start, pit
limiter: [motorsport.md](motorsport.md). Flat shift, gear cut: [gearbox.md](gearbox.md). Traction: [traction.md](traction.md). Knock: [knock.md](knock.md). Idle cuts:
[idle.md](idle.md). Boost target and limit tables: [boost.md](boost.md). Functions: [functions.md](functions.md).

## 1. Reading why power was cut

Channels (log name, symbol) [logdef: fuelCut, fcProbability, sparkCutPercent, injCutSrc, injCutSrc2, sparkCutSrc,
activeRevLimiter, revLimiterTargetSource, revLimiterTarget, canBusRevLimiterTarget, engineProtection, cel]:

- Fuel Cut `fuelCut` (NO/YES); Fuel cut percent `fcProbability`, Spark cut percent `sparkCutPercent` (%, all
  strategies); Fuel cut source 1 `injCutSrc`, 2 `injCutSrc2` (group "FC reason"); Spark cut source `sparkCutSrc`.
- Active rev. limiter `activeRevLimiter`; Rev. limiter target source `revLimiterTargetSource`; Rev. limiter target
  `revLimiterTarget`, Rev limiter target CAN BUS `canBusRevLimiterTarget` (RPM); Engine protection code
  `engineProtection`; Check engine code `cel`.
- Overrun status `overrunStatus`, Overrun fuel corr. `overrunFuelCorrection`, Overrun tables index `overrunIdx`
  [logdef: overrunStatus, overrunFuelCorrection, overrunIdx].
- Lambda guard status `lambdaGuardStatus`; flags F. Lambda guard `lgFuelCorrection`, I. Lambda guard
  `lgIgnCorrection`, Boost lambda guard corr. `lgBoostCorrection` [logdef: lambdaGuardStatus, lgFuelCorrection,
  lgIgnCorrection, lgBoostCorrection]. Sensor status channels: [sensors.md](sensors.md); all channels:
  [log-channels.md](log-channels.md).

## 2. Cut, limiter and protection lists in the log

Lists with `bitfield="1"` are bit masks: list value N is logged as 2^(N-1), several at once; the V3 help prints each
channel's masks (items Fn1 to Fn12) [help: Functions#Fn1]. Below: list value=text (logged mask), checked per list.

- `injCutSrc` (Fuel cut source 1, word): 1=TC (1); 2=Idle (2); 3=LC (4); 4=Rev limiter (8); 5=Flat shift (16); 6=Pit
  limiter (32); 7=ALS (64); 8=Rolling start (128); 9=Gear shift (256); 10=Overboost (512); 11=Oil press. cut (1024);
  12=Stuck throttle (2048); 13=Start / stop (4096); 14=Overrun (8192); 15=Overpressure (16384) [enum: injCutSrc].
- `injCutSrc2` (Fuel cut source 2, word): 1=Per inj. cut (1); 2=Cycling idle (2); 4=Cut over RPM (8, not 4)
  [enum: injCutSrc2; help: Functions#Fn1]. Help: Overpressure = Fuel cut above pressure, Per inj. cut = per cylinder
  fuel cut of the rev limiter, Cut over RPM = RPM Limit (section 3) [help: MiscElements#log_Fuelcutsource].
- `sparkCutSrc` (Spark cut source, word): 1=TC (1) to 9=Gear shift (256) as above; 10=Overrun (512); 11=Cycling idle
  (1024); 12=DSG (2048) [enum: sparkCutSrc]. Overrun is 8192 in Fuel cut source 1 but 512 here.
- `activeRevLimiter` (3 bits): 0=None; 1=Limiter 1; 2=Limiter 2; 3=RPM fuel cut; 4=Launch control; 5=Rolling start
  [enum: activeRevLimiter].
- `revLimiterTargetSource` (4 bits): 0=None; 1=CLT; 2=IAT; 3=Oil temp; 4=Custom; 5=Ethanol content; 6=User function;
  7=CAN BUS; 8=Fuel pressure prot.; 9=Launch control; 10=Rolling start [enum: revLimiterSource].
- `engineProtection` (Engine protection code, ubyte): 1=CLT (1); 2=EGT (2); 3=FPRD (4); 4=OILTL (8); 5=OILTH (16);
  6=OVEB (32); 7=STT (64); 8=OILP (128) [enum: engineProtection; help: Functions#Fn1]. Meanings: coolant temp., exhaust
  gas temp., fuel pressure protection active, oil temp. low, oil temp. high, overboost, stuck throttle protection
  active, oil pressure low [pdf: guide3 p18]. Which V3 setting raises CLT, EGT, OILTL or OILTH is not documented (V3
  has no CLT or oil temperature protection block; see section 4 and V2 differences).
- `cel` (Check engine code, word): 1=CLT (1); 2=IAT (2); 3=MAP (4); 4=WBO (8); 5=EGT1 (16); 6=EGT2 (32); 7=EGT
  ALARM (64); 8=KNOCK (128); 9=FF SENSOR (256); 10=DBW (512); 11=FPR (1024); 12=DIFF CTRL (2048); 14=EWG (8192);
  15=OILP (16384) [enum: checkEngine]. The V3 log list has no 13; the help lists DSG 4096, as the V2 list does
  [help: Functions#Fn1; enum2: checkEngine]. DIFF CTRL: differential control (oil pump) error; EWG: electronic
  wastegate position sensor error; OILP: oil pressure below 0.25 bar [pdf: guide3 p18].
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

- RPM Limit: above it all injectors are off [help: Fueling#Fuelcut]. The rev limiter help calls it the primary
  over-rev safeguard with the rev limiters below it [help: Ignition#Revlimiters]; the fuel cut help says the opposite
  (section 15). Log: Active rev. limiter = RPM fuel cut, Fuel cut source 2 = Cut over RPM [enum: activeRevLimiter,
  injCutSrc2]. Hysteresis or resume RPM: not documented.
- Fuel cut above pressure: all injectors off while MAP stays above it for the delay [help: Fueling#Fuelcut]. Absolute
  kPa: the naturally aspirated R32 map holds 120 [maps: AUDIA3_R32_BUB_FW_3_057_V1]. Log: Overpressure in Fuel cut
  source 1 [enum: injCutSrc]. Resume: not documented. The built-in MAP sensor is 4 bar [pdf: manual-black p3], so the
  400 kPa default never acts on it or on a smaller sensor [assumed: the reading cannot exceed the sensor's top].

## 4. Rev limiters (Rev Limiter 1 and 2, target tables)

Menu Ignition / Rev limiters [menu: Ignition/Rev limiters]. V3 rebuilt the limiter at trigger decoder level for
faster RPM control, shared with launch control [pdf: migration p13].

Target RPM. There is no single "rev limit" parameter. The target is the lowest of: CLT limit, Ethanol limit, IAT
limit, Oil temp. limit, Custom rev limit, a function with action "Set rev limiter", the CAN BUS target, and the fuel
pressure protection limit [help: Ignition#Revlimiters; pdf: guide3 p34]. Whether Custom rev limit counts while Custom
rev limit input is Disable is not documented (assumed: it does not); the base map has Custom 4000 with input Disable
and CLT 5000, so a log of Rev. limiter target on that map settles it. Launch control
and Rolling start drive the same mechanism with their own parameters while active [help: Ignition#Revlimiters].

Setting a requested limit of N rpm. `rpmLimit` turns all injectors off above it [help: Fueling#Fuelcut]; the limiter
target is the lowest of the sources above. With all five tables at their 15000 default and no function or CAN target,
`rpmLimit` is the only limit [def: rpmLimit, revLimiterCLTTarget, revLimiterCustomTarget]. Setting `rpmLimit` to N and
leaving the tables at 15000 gives a full fuel cut at N, never the limiter. The two help items disagree (section 15):

- `Ignition#Revlimiters` reading: limiter target N (in the tables, by function or CAN), `rpmLimit` above N as the
  backstop. The base map is laid out this way (RPM Limit 6600 over a 5000 CLT target) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `Fueling#Fuelcut` reading: `rpmLimit` N is the limit (full injector cut), the limiter target above N. The definition
  defaults are laid out this way (6000 below 15000) [def: rpmLimit, revLimiterCLTTarget].

The log list names RPM fuel cut as a limiter state of its own [enum: activeRevLimiter]. That the first reading is the
intended set-up is [assumed]; the margin between the two is not documented. A log of `Active rev. limiter` at N shows
which one acts.

| Table | Variable | X axis (bins, default) | Default RPM | Base map |
| --- | --- | --- | --- | --- |
| CLT limit | `revLimiterCLTTarget` (5) | Coolant temp. °C: -40, 0, 60, 95, 115 | 15000 | 5000 in every cell |
| Ethanol limit | `revLimiterEthTarget` (4) | Ethanol content %, divider 2 | 15000 | 15000 |
| IAT limit | `revLimiterIATTarget` (4) | Intake air temp. °C: -40, 32, 90, 100 | 15000 | 15000 |
| Oil temp. limit | `revLimiterOILTarget` (5) | Oil temp. °C: 0, 60, 90, 120, 150 | 15000 | 15000 |
| Custom rev limit | `revLimiterCustomTarget` (10) | Pos 0 to 9 (`tcAdjustBins`) | 15000 | 4000 (input Disable) |

Cells 2000 to 16000 RPM; bins are definition defaults (hex) [def: revLimiterCLTTarget, revLimiterCLTTargetBins,
revLimiterEthTarget, revLimiterIATTargetBins, revLimiterOILTargetBins, revLimiterCustomTarget;
maps: AUDIA3_R32_BUB_FW_3_057_V1].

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
- Hidden: `revLimit1CutPercent` and `revLimit2CutPercent` (%, default 90) are in no 3_061 menu; 3.057 showed Cut
  percent under Rev Limiter 2 only. Base map: 100 (L1) / 80 (L2) [def: revLimit1CutPercent, revLimit2CutPercent;
  maps: AUDIA3_R32_BUB_FW_3_057_V1]. Effect in 3.061 not documented.
- Log: Active rev. limiter, Rev. limiter target source, cut source Rev limiter (fuel or spark), Per inj. cut in Fuel
  cut source 2 for per cylinder cut [enum: activeRevLimiter, revLimiterSource, injCutSrc, injCutSrc2, sparkCutSrc].
  The ignition retard sets I.Rev limiter correction, `ignSRLCorr` [logdef: ignSRLCorr].

## 5. Overboost protection

Menu Boost / Overboost protection [menu: Boost/Overboost protection]; the migration guide presents it as new
[pdf: migration p11], but V2 2.175 already has it (V2 differences). Enable
`boostCutEnable` (default 0), Overboost limit `boostCutOverboostLimit` (kPa, 0 to 255, default 20), Overboost duration
`boostCutOverboostDuration` (ms, 0 to 5000, default 200), Fuel cut duration `boostCutOverboostCutTime` (ms, 0 to 2000,
default 200); base map: off, defaults [def: boostCutEnable, boostCutOverboostLimit, boostCutOverboostDuration,
boostCutOverboostCutTime; maps: AUDIA3_R32_BUB_FW_3_057_V1]. When boost exceeds the boost target by the limit for
the duration, fuel is cut for at least the cut duration [help: Boost#Overboostprotection]. The limit is a difference
from the target, so absolute versus gauge does not matter. Log: Fuel cut source 1 = Overboost, Engine protection code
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
  `lgMinTPS` / `lgMaxTPS` (%; 50 / 100). Help wording: Min CLT is "above" (exclusive); Min RPM, MAP, TPS are "at or
above" and Max RPM, MAP, TPS "at or below" [help: Fueling#Lambdaguard].
- Hold-offs (ms, 100 to 1000; 400 each): Gear shift delay `lgGearCutDelay` after a gear shift, Transient delay
  `lgTransientDelay` after a percentage spark or fuel cut, Fuel cut delay `lgFuelCutDelay` after a full fuel cut
  [help: Fueling#Lambdaguard].
- Trigger: Lean limit `lgMaxLambdaLean` (λ, divider 100, 0.05 to 1.00; 0.06) for Max lean time `lgLeantime` (ms, 100
  to 5000; 1000).
- Actions: Fuel correction `lgFuelCorrection0Based` (%, 0 to 100 added fuel; 0), Ignition retard `lgIgnitionRetard`
  (°, divider 2, 0 to 10; 0), Boost target correciton `lgBoostCorr` (%, -100 to 0; 0).
- With all three actions at 0 the guard only detects and logs [assumed: the help lists the actions, not a detect-only
  mode]; test: log `lambdaGuardStatus` and the three flags. How it leaves Active: not documented. Base map: off,
  defaults except the three hold-offs at 200 ms [maps: AUDIA3_R32_BUB_FW_3_057_V1].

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
- Invert output; 11 report boxes `failReport*` (WBO, IAT, CLT, MAP, EGT1, EGT2, EGTAlarm, Knocking, FFSensor, DBW,
  FPR), all default 0 [def: failReportWBO, failReportFPR].
- Vehicle CAN stream: choose CAN-Bus and tick the codes; the stream shows the lamp on whenever the engine is stopped
  [help: Engineprotection#Checkenginelight]. A function with action "Set check engine" also lights it (User fn check
  engine flag) [pdf: guide3 p34; logdef: userFnCheckEngineFlag]. Codes: section 2 [pdf: guide3 p18].

Client alarms are display only (Channel Properties, Alarm tab) [pdf: guide3 p50, p72]; shipped: EGT 1 and 2 above
950 °C [logdef: Egt1, Egt2]. Logbook (Tools, ECU flash): max RPM, MAP, CLT, IAT, EGT, VSS, full throttle time, error
codes since reset, watchdog resets, WBO cal, last make permanent [pdf: guide3 p70].

## 12. Sensor failsafe values

A failed sensor is replaced by its failsafe value: CLT failsafe value `failSafeCLTValue` (default 80 °C), IAT failsafe
value `failSafeIATValue` (25 °C) in Sensors and inputs / IAT, CLT / Failsafe; MAP failsafe value `failSafeMAPValue`
(100 kPa; base map 70) in Sensors and inputs / MAP, BARO / Parameters [def: failSafeCLTValue, failSafeIATValue,
failSafeMAPValue; menu: Sensors and inputs/IAT, CLT/Failsafe; maps: AUDIA3_R32_BUB_FW_3_057_V1]. Pressure and other
temperature failsafes, TPS/PPS valid voltage windows and the status channels: [sensors.md](sensors.md).

## 13. Device password

No project parameter in V3: Tools / Device password locks the ECU (padlock in the status bar); the password is needed after each ECU
restart and kept by the client for the session; Quick save during Make permanent is off while locked. On connect: Quit,
Enter password, Load package (not yet available), Restore to default (erases all data and the password)
[pdf: guide3 p42]. A lost password cannot be recovered; only a factory reset helps [pdf: migration p6].

Moved to [protection-overrun.md](protection-overrun.md): Overrun (deceleration fuel cut, pops and bangs).

## 14. Defaults that act

Definition defaults of a new V3 project. Acting: RPM Limit 6000 rpm (full fuel cut); Fuel cut above pressure 400 kPa,
0 ms delay. All five limiter tables 15000 RPM, above RPM Limit: no rev limiter acts until a table, function or CAN
target is lowered; both limiters Cut type Spark [def: rpmLimit, fuelCutAbovePressure, fuelCutAbovePressureDelay,
revLimiterCLTTarget, revLimiterEthTarget, revLimiterIATTarget, revLimiterOILTarget, revLimiterCustomTarget,
revLimit1CutType, revLimit2CutType].

- Off: overrun (no deceleration fuel cut at all), lambda guard, overboost, oil pressure cut, oil pressure start
  interlock (0 bar), fuel pressure protection and its rev limit, stuck throttle, EGT alarm, CEL output and all report
  boxes, CAN rev limit [def: overrunEnable, lgEnable, boostCutEnable, oilPressureCutEnable,
  minOilPressureToDeliverFuel, fprFailSafeEnable, fprLimitRPM, stEnable, egtAlarmType, checkEngineLightOutput,
  revLimitCanBusControlCondition].
- Armed once enabled: oil cut 0.5 bar at all RPM; overrun Fuel corr. -100 % (full cut above 2200 RPM); overboost 20
  kPa over target for 200 ms [def: oilPressureCutTbl, overrunFuel, boostCutOverboostLimit].

Base map: RPM Limit 6600, Fuel cut above pressure 120 kPa, CLT limit 5000 RPM at every temperature (target 5000,
or 4000 if Custom counts: section 4), both limiters Fuel, overrun on, sections 5 to 11 off
[maps: AUDIA3_R32_BUB_FW_3_057_V1].

## 15. Contradictions in the vendor files

- Help item "FC reason" lists 15 reasons in the V2 style of one channel per reason [help: MiscElements#log_FCreason];
  the V3 log has only Fuel cut source 1 and 2 in group FC reason [logdef: injCutSrc, injCutSrc2]. Use section 2.
- Help swaps the texts of Spark cut percent and Fuel cut percent [help: Ignition#Revlimiters/logGroup_Revlimiters];
  the log definition puts `sparkCutPercent` under Ignition, `fcProbability` under Fueling [logdef: sparkCutPercent].
- Help item logGroup_Revlimiters lists target sources only up to Fuel pressure prot., and Ignition#Revlimiters lists
  active limiters only up to RPM Fuel cut; the log definition and MiscElements#log_Revlimiters add Launch control and
  Rolling start to both [enum: revLimiterSource, activeRevLimiter; help: MiscElements#log_Revlimiters]. Overrun help
  blames rev matching for "Blocked by DBW CAN control" and misses 11 "Disabled by switch"; Lambda guard help misses 3
  "Not active" [help: Overrun#Overrun, Fueling#Lambdaguard; enum: overrunStatus, lambdaGuardStatus].
- Bit-field list values are bit numbers, not masks, so the raw log value differs from the list value: Cut over RPM
  (list 4) logs 8, OILP logs 128 (protection code) or 16384 (CEL) (section 2) [help: Functions#Fn1]. The V3 log CEL
  list lacks DSG (13), which the help prints as 4096 [enum: checkEngine].
- `revLimit1CutType` max 11 for three options; `customRevLimitInput` unit % and min 20 [def: revLimit1CutType,
  customRevLimitInput]. No known effect.
- Fuel cut help says RPM Limit should be below the rev limiter [help: Fueling#Fuelcut]; rev limiter help says the
  limiters should be below RPM Limit [help: Ignition#Revlimiters]. Not settled by the vendor; the second matches RPM
  Limit being a full injector cut and the base map (RPM Limit 6600 over a 5000 target, or 4000 if Custom counts:
  section 4).

## V2 and Classic differences

- Rev limiting: V2 and Classic have one Ignition / Soft Rev Limiter: `enableSoftRevLimiter` (0), Rev limit `revLimit`
  (5000), Control range, Cut type (0=Spark; 1=Fuel), Spark cut percent (90), Ignition retard [def2:
  enableSoftRevLimiter, revLimit, softRevLimiterCutType; enum2: cutType; def1: enableSoftRevLimiter; enum1: cutType;
  help2: ignition_softrevlimiter.html]. No target tables, no Per cylinder fuel cut. Classic RPM maxima 18000 [def1:
  rpmLimit, revLimit]. Migration: [migration-v2-v3.md](migration-v2-v3.md).
- Per inj. fuel cut (Fueling), V2 and Classic only: Injector 1..8 cut off RPM (default 20000), Hysteresis 50 rpm
  [def2: enablePerInjectorFuelCut, inj1RPMFuelcut, injCutHysteresis; def1: enablePerInjectorFuelCut].
- Fuel cut above pressure delay: V2 and Classic divider 2, raw max 2000 (0 to 1000 ms); V3 divider 1, 0 to 5000 ms
  [def2: fuelCutAbovePressureDelay; def1: fuelCutAbovePressureDelay].
- Overrun: no Overrun item. Decel cut is in Fueling / Fuel cut, no enable: Fuel cut under pressure (kPa, 15), Fuel
  cut TPS limit (3 %), Fuel cut above RPM (2300), Fuel resume below RPM (2000), Overrun fuel cut decay rate (100 % =
  full cut in one revolution), resume enrichment, Disable spark when overrun fuel cut [def2: fuelCutUnderPressure,
  fuelCutTPSLimit, fuelCutAboveRPM, fuelResumeBelow, overrunCutRate; def1: fuelCutUnderPressure; help2:
  Fuelling_Fuelcut.html]. A fresh V2 or Classic project cuts fuel on decel; a fresh V3 project does not.
- Temperature protection: V2 Engine protection / CLT protection and Oil temp. protection, each a high and a low
  temperature switch replacing the fuel cut limit and the soft limiter RPM (105 / 30 °C, 6000 / 5700 RPM, all off)
  [def2: enableHighCLTProtection, highCLTSRevLimiter, enableHighOilTempProtection; help2:
  Engineprotection_CLTprotection.html]. Classic: CLT only, Other / Engine protection [def1: enableHighCLTProtection;
  help1: other_engineProtection.html]. V3 uses the CLT and Oil temp. limit tables instead.
- Lambda guard: V2 delays 50 to 255 ms (200); Fuel correction 100 to 150 % (100 = none); WG DC scale and DBW pos
  scale instead of a boost target correction [def2: lgGearCutDelay, lgFuelCorrection, lgWGDCScale, lgDBWPosScale;
  help2: Fuelling_LambdaGuard.html]. Classic: none.
- FPRD Failsafe (V2 Engine protection, Classic Sensors setup): a valid window for fuel pressure minus MAP, 250 to 350
  kPa by default [def2: fprMinDelta, fprMaxDelta; def1: fprMinDelta; help2: Engineprotection_FPRDFailsafe.html].
- Overboost: V2 under Engine protection, same variables and defaults [def2: boostCutEnable]. Classic: none.
- Oil pressure cut: Classic (Other / Oil press. cut) lacks Disable when the sensor fails; neither has Minimum oil
  pressure to start [def2: oilPressCutDisableWhenOilpSensorFails; help1: Other_Oilpress_cut.html].
- Stuck throttle: V2 and Classic add Brake switch src and Throttle position (0=Use pedal postion; 1=Use throttle
  plate position) [def2: stBrakeSwitch, stThrottleSrc; def1: stBrakeSwitch; enum2: stuckthrottleTPS].
- EGT alarm: texts "EGT Channel #1" etc.; Classic has no option 4 and no ALS LC temperature [enum2: egtAlarmType;
  enum1: egtAlarmType]. Failsafe values: V2 Engine protection / Failsafe, Classic Sensors setup / Failsafe
  [def2: failSafeCLTValue; def1: failSafeCLTValue].
- Password is a project parameter (V2 Other / Password protection, Classic Other / Protection): `passwdEnabled`,
  Copyrights, Contact info, `password`, Enable log when protected, Logging level when protected (0=Log all; 1=Log
  limited: no ignition, injector, AFR or lambda target, cam or VE channels) [def2: passwdEnabled, password,
  loggingLevel; help1: other_protection.html].
- Log: V2 has one YES/NO channel per fuel cut reason in group FC reason (`fcrRevLimiter`, `fcrOverrun`, `fcrCLTProt`,
  `fcrOilProt`, `fcrOilTemp`, `fcrOverboost`, `fcrOverPressure`, `fcrPerInj` and others) and the same
  `engineProtection` list; its `checkEngine` adds 13=DSG [logdef2: fcrRevLimiter, engineProtection; enum2:
  checkEngine]. Classic: no FC reason channels, no protection code, CEL list ends at 11=FPR [enum1: checkEngine].
- Base maps (6 V2, 25 Classic): RPM Limit 4000 to 9200; Fuel cut above pressure 110 to 400 kPa, not tied to aspiration
  (110 to 120 on three naturally aspirated maps, 400 on `Honda S2000 F20C`); soft limiter on in 2 V2 and 9 Classic
  maps; lambda guard on in `Opel_Astra_OPC_Z20LEH` and `Subaru_Impreza_STI_EJ20_(4_triggers)`; oil pressure cut on
  only in `Nissan S13 CA18DET` [maps: GM_LS3_idle_only, Honda S2000 F20C, Opel_Astra_OPC_Z20LEH, Nissan S13 CA18DET].

## Flaws to look for

- RPM Limit at or below the lowest rev limiter target: every hit is a full fuel cut (Active rev. limiter = RPM fuel
  cut). All tables at 15000 with no function or CAN target: no rev limiter at all; `rpmLimit` set to the owner's limit
  then means a full fuel cut at that limit (section 4, "Setting a requested limit").
- CLT limit flat (base map: 5000 RPM at every temperature): a fixed 5000 RPM cap at any temperature, unless the Custom
  table (4000, input Disable) counts and caps lower (section 4).
- Cut type left at default Spark after migrating a V2 map that used Fuel (section 4, V2 differences).
- Override DBW position on with Max throttle position 0: throttle shuts in the control range (section 4).
- Fuel cut above pressure at 400 kPa with a 400 kPa sensor, or below peak boost (absolute): no overpressure
  protection, or a cut at peak boost; delay 0 on a noisy MAP cuts on spikes. Log: Overpressure (section 3).
- Oil pressure cut on with Disable when the sensor fails off and failsafe 0 bar: fault behaviour not documented, test
  it. Table at 0.5 bar at all RPM: protects only at idle pressure (section 7).
- Lambda guard on with all actions 0: it logs Active but does nothing [assumed] (section 6). Window left at Max MAP 200 kPa on an engine boosting
  above it: off at peak load, status MAP not in range (section 6).
- Overboost on without boost control: the target-relative limit means nothing (section 5).
- Stuck throttle on with no brake pedal input: never triggers (section 9).
- CEL output None: report boxes greyed, nothing shown (section 11).
- Overrun off after V2 to V3 migration: V2 cut fuel on decel without an enable, V3 does not ([protection-overrun.md](protection-overrun.md) section 1).
- Overrun RPM on at or below RPM off, or PPS on above PPS off: no hysteresis, status flips ([protection-overrun.md](protection-overrun.md) section 1).
- Overrun Fuel corr. above -100 % with a strongly retarded Ignition angle in the set in use: the pops-and-bangs setup
  [help: Overrun#Ignitionangle1] on every lift. Check `overrunIdx` ([protection-overrun.md](protection-overrun.md) section 1).
- Exit fuel enrichment 0: lean tip-in after decel; check lambda after Overrun status 4 ([protection-overrun.md](protection-overrun.md) section 1).
- A raw cut, CEL or protection value read as a list value instead of a mask: 8 in Fuel cut source 2 is Cut over RPM,
  not a fourth option; 128 in Engine protection code is OILP (section 2).
