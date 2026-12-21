# EMU Black: lambda, EGO feedback and VE correction
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Oxygen sensor types and what the controller reports
- Lambda or AFR, fuel type and stoich
- Lambda target tables
- Short term trim (EGO feedback)
- Trim storage, second sensor, CAN lambda modules
- Lambda guard
- Autotune
- Tune Display and Scatter Plot
- Log channels
- V2 and Classic differences
- Flaws to look for

Hardware calibration (Calibrate WBO circuit, PCB revision note) is in [sensors.md](sensors.md), [sensors-oxygen.md](sensors-oxygen.md). Fuel model, VE table,
injectors, corrections: [fuel.md](fuel.md). Cranking and warmup lambda target: [fuel-start.md](fuel-start.md). Overrun:
[protection-overrun.md](protection-overrun.md); fuel cut: [protection.md](protection.md). CAN modules as lambda source: [shared-can-modules.md](shared-can-modules.md).
Shown = raw / divider; min and max in the definition are raw (shortTermMaxLambda default 192 lies inside 128..250)
[def: shortTermMaxLambda].

## Oxygen sensor types and what the controller reports

Menu `Sensors and inputs/Oxygen Sensor/Parameters` [menu: Sensors and inputs/Oxygen Sensor/Parameters].

| Parameter (display name) | Variable | Unit, raw to shown | Range | Default |
| --- | --- | --- | --- | --- |
| Sensor type | oxygenSensorType | enum | list below | 0 Narrow band |
| Fuel type (for AFR) | wboFuelType | enum, raw is a number | list in next section | 3763 Gasoline |
| Use WBO Heater for NBO sensor | useWBOHeaterForNBOSensor | bool | 0..1 | 0 |
| Heater mode | wboHeaterMode | enum | 0..2 | 0 Conservative heat up |
| AFR at 0V | wboAFRAt0V | AFR, /8 | raw 10..255 | raw 80 = 10.0 |
| AFR at 5V | wboAFRAt5V | AFR, /8 | raw 10..255 | raw 160 = 20.0 |
| Ext. controller input | wboExtCtrlInput | enum analogInputsCAN | 0..7 | 0 |
| Lambda 2 enable | wbo2Enable | enum | list below | 0 Disable |
| Lambda 2 AFR at 0V / at 5V | wbo2AFRAt0V, wbo2AFRAt5V | AFR, /8 | raw 0..255 | raw 80 / raw 160 |
| Lambda 2 controller input | wbo2ExtCtrlInput | enum analogInputsCAN | 0..7 | 0 |

[def: oxygenSensorType, wboFuelType, useWBOHeaterForNBOSensor, wboHeaterMode, wboAFRAt0V, wboAFRAt5V, wboExtCtrlInput,
wbo2Enable, wbo2AFRAt0V, wbo2AFRAt5V, wbo2ExtCtrlInput]

- Sensor type options (value): Narrow band 0; Wide band (LSU 4.2) 1; Wide band (LSU 4.9) 2; External controller 3;
  ECUMASTER LAMBDA to CAN (id 0x664) 4; ECUMASTER LAMBDA to CAN (id 0x644) 6; Haltech Lambda controller (id 0x2B1) 5;
  User defined CAN 7 [enum: oxygenSensorType]. As for every drop-down, the symbol max (1) is no bound: a base map holds
  2 [def: oxygenSensorType; maps: AUDIA3_R32_BUB_FW_3_057_V1].
- The built-in controller supports Bosch LSU 4.9 and LSU 4.2 [help: Sensorsandinputs#OxygenSensor; pdf: manual-black
  p4]. Narrow band shows only rich or lean and is "not recommended for certain applications" [help:
  Sensorsandinputs#OxygenSensor/Parameters].
- Use WBO Heater for NBO sensor: only enabled when Sensor type is Narrow band; the NBO heater is then fed from the WBO
  heater output after the ECU leaves Cranking [menu: Sensors and inputs/Oxygen Sensor/Parameters; help:
  Sensorsandinputs#OxygenSensor/Parameters].
- Heater mode (menu enables it only for LSU 4.2 and 4.9): Conservative heat up 0; Fast heat up 1; Always active (may
  short sensor life) 2 [enum: wboHeaterModer]. Always active keeps the heater at working temperature with the engine
  stopped [help: Sensorsandinputs#OxygenSensor/Parameters].
- AFR at 0V, AFR at 5V, Ext. controller input: enabled only for External controller. Enter the linear AFR scale
  extrapolated to 0 V and 5 V when the controller spans 0.5 to 4.5 V [menu: Sensors and inputs/Oxygen
  Sensor/Parameters; help: Sensorsandinputs#OxygenSensor/Parameters]. Whether the result is converted to lambda with
  Fuel type: not documented (the controller scale is in AFR, the EMU works in lambda).
- `Lambda 2 enable` (`wbo2Enable`, list `lambda2Source`) options: Disable 0; Analog input 1; ECUMASTER LAMBDA to CAN (id 0x664) 2; ECUMASTER LAMBDA to CAN
  (id 0x644) 4; Haltech Lambda controller (id 0x2B1) 3; User defined CAN 5 [def: wbo2Enable; enum: lambda2Source]: the numbers differ from
  Sensor type. The help text for Lambda 2 enable lists the Sensor type options instead of this list [help: Sensorsandinputs#OxygenSensor/Parameters];
  trust the enum. Lambda 2 AFR at 0V/5V and input are enabled only when Lambda 2 enable is Analog input (1) [menu:
  Sensors and inputs/Oxygen Sensor/Parameters].
- A CAN Rx lambda uses 1/1000 per bit, 1000 = lambda 1, 0 = invalid [pdf: guide3 p40].
- Heater and pump PID (wboHeaterKP/KI/KD default 2048/3000/0, wboPumpKP/KI/KD default 200/25000/0, divider 1024) exist
  as symbols but their menu block is commented out in 3.061 [def: wboHeaterKP, wboPumpKP; menu: Sensors and
  inputs/Oxygen Sensor]. The table WBO Lambda table (wboIPNormTable, IP normalized in mA, 20 points over the lambda
  bins wboLambdaTable) is commented out too [def: wboIPNormTable, wboLambdaTable].
- WBO diagnostics in the log (lambda channels: see Log channels): WBO sensor temperature (wboTemperature, /4, °C, 0 =
  not heated or faulty), WBO IP Meas. (sword /1024 mA), WBO RI, WBO VS, WBO IP ADC (riADC; all three ubyte /51 V), WBO
  Heater DC (%), WBO is calibrating [logdef: wboTemperature, wboIPMeas, wboRI, wboVS, riADC, wboHeaterDC,
  wboCalibration; help: Sensorsandinputs#OxygenSensor].
- A WBO fault can light the check engine output: Report failure of WBO sensor (failReportWBO, default 0) [def:
  failReportWBO; menu: Engine protection/Check engine light/Report failure of WBO sensor]; status bar code WBO [pdf:
  guide3 p18].

## Lambda or AFR, fuel type and stoich

- The EMU works in lambda everywhere; ECUMaster recommends reading lambda only. Fuel type (for AFR) exists only to
  derive the AFR value from lambda [help: Sensorsandinputs#OxygenSensor/Parameters].
- No stoich number is entered. Fuel type is a number: Gasoline 3763; Methanol 1638; Ethanol 2304; LPG 3968; CNG 4403;
  Diesel 3738; Gasoline + 10% Methanol 3550 (+20% 3338, +30% 3125, +40% 2913); Gasoline + 10% Ethanol 3617 (+20% 3471,
  +30% 3325, +40% 3179, +50% 3033, +60% 2889, +70% 2741, +80% 2596, +85% 2523) [enum: fuelType]. The value divided by
  256 gives the usual stoich ratio (3763/256 = 14.70, 2304/256 = 9.0, 1638/256 = 6.4); the scale is not
  documented, so this is [assumed]. For a blend not in the list, compute AFR from lambda by hand.
- The AFR channel has divider 10 (one decimal) [logdef: wboAFR]; compute from Lambda 1 for better resolution.
- The V3 Lambda target tables are in λ (unit λ) [def: lambdaTable, lambdaTable2]. A setting that switches table
  display between lambda and AFR was not found in 3.061: the table windows carry a parameter fuelStrategy that has no
  symbol in the V3 definition [menu: Fueling/Fuel tables]. Autotune texts say "Lambda/AFR" [pdf: guide3 p30]. Dyno has
  Show mixture: No, Show lambda, Show AFR [enum: dynoMixture; pdf: guide3 p63].
- Flex fuel: no link between the measured ethanol content and Fuel type (for AFR) is documented, so the AFR channel
  probably keeps the fixed stoich while the fuel changes [assumed; compare AFR with Lambda 1 on E85 and E0 logs].

## Lambda target tables

- Lambda trgt. 1 (lambdaTable) and Lambda trgt. 2 (lambdaTable2): ubyte, /100, λ, raw 50..200 (0.50..2.00), default
  raw 100 (1.00), 8 columns by 10 rows; X = MAP bins mapBinsL8 (default 20, 46, 71, 97, 123, 149, 174, 200 kPa, hex list 14 2E 47 ... C8), Y =
  rpmBins10 (default 1886 to 7000 rpm) [def: lambdaTable, lambdaTable2, mapBinsL8, rpmBins10; menu: Fueling/Fuel
  tables]. Data runs along X first: 8 values per RPM row; the base map's first row (MAP 20..110 kPa) is 0.98 down to
  0.87 [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- The help says several X axes are available (throttle position, MAP sensor load, MAP sensor) and Y is RPM [help:
  Fueling#Fueltables/Lambdatrgt_1]; Use MAP for Lambda target forces MAP instead of TPS in Alpha-N strategies (greyed
  in Speed density) [def: alphaNUseMAPForAFR; menu: Fueling/General]. The table is a component of the fuel model:
  editing it changes the fuel dose directly, independent of the short term trim [help:
  Fueling#Fueltables/Lambdatrgt_1].
- Switch Lambda tables (tblsLambda, default 0 None): None 0, VTEC 254, Flex Fuel 253, Switch 1..3, User switch 1..8
  and so on [enum: switchesTblFF; menu: Tables switching/Parameters]. Flex Fuel blends the tables: final = table 1 x
  blend + table 2 x (100% - blend); blend from FF Lambda target blend (tblsFFLambdaBlend, x ethanol %, 9 points, /2,
  default 100 87 75 62 50 37 25 12 0 %) [help: Tablesswitching; def: tblsFFLambdaBlend]. With a switch or function the
  log channel FF Blend Lambda takes only 100% (table 1) or 0% (table 2) [help: Tablesswitching; logdef: ffBlendAFR].
- Lambda target (channel) is the expected lambda with all corrections applied; Lambda target from table is the raw
  table lookup [help: MiscElements#log_Fuel]. Corrections known from the definition: Lambda target corr. 1 and 2
  (warmup, adder, negative = richer, λ, ±0.30) [help: Enginestart#Warmup/Lambdatargetcorr_1; def:
  warmupTblLambdaCorrTbl]; cranking uses its own Lambda target (crankingLambdaTarget, default 1.00) instead of the
  table [help: Enginestart; def: crankingLambdaTarget]; timers can modify Lambda target [help: Timers]; nitrous can
  fix it (nitrousLambdaTarget default 0.75) [def: nitrousLambdaTarget]. The full order of corrections: not documented.

## Short term trim (EGO feedback)

Menu `Fueling/Short term trim` with blocks Parameters, PID and four tables [menu: Fueling/Short term trim]. V3 has no
separate EGO feedback item; Short term trim is the closed loop [help: Fueling#Shorttermtrim]. It is a PID controller on
the error between Lambda target and measured lambda, with a transport delay model [help: Fueling#Shorttermtrim].

### Parameters

| Display name | Variable | Unit | Range (shown) | Default (shown) |
| --- | --- | --- | --- | --- |
| Enable | shortTermEnable | bool | 0..1 | 0 |
| Disable switch | shortTermDisableSwitch | enum switches | 0..255 | none given |
| Activation delay | shortTermDelay | s | 0..120 | none given |
| TPS Limit | shortTermMaxTPS | % | 1..100 | 60 |
| Min CLT | shortTermMinClt | °C | 0..100 | 50 |
| Min RPM | shortTermMinRPM | rpm | 500..20000 | 900 |
| Max RPM | shortTermMaxRPM | rpm | 500..20000 | 5000 |
| Min MAP | shortTermMinMAP | kPa | 10..600 | 20 |
| Max MAP | shortTermMaxMAP | kPa | 10..600 | 70 |
| Transients delay | shortTrimTransientDelay | ms | 50..2000 | 100 |
| Lock during acc. enrichment | shortTermLockDuringAccEnrch | bool | 0..1 | 1 |
| Max Lambda | shortTermMaxLambda | λ, /128 | raw 128..250 = 1.00..1.95 | raw 192 = 1.50 |
| Min Lambda | shortTermMinLambda | λ, /128 | raw 77..128 = 0.60..1.00 | raw 77 = 0.60 |
| Proportional gain | lambdaTrimKP | %/λ, /32 | raw 0..32000 = 0..1000 | raw 128 = 4.0 |
| Integral gain | lambdaTrimKI | %/(λ*s), /32 | raw 0..32000 | raw 512 = 16.0 |
| Integral term limit min | lambdaTrimIntegralLimitMin | % | -100..0 | -20 |
| Integral term limit max | lambdaTrimIntegralLimitMax | % | 0..100 | 20 |

[def: shortTermEnable, shortTermDisableSwitch, shortTermDelay, shortTermMaxTPS, shortTermMinClt, shortTermMinRPM,
shortTermMaxRPM, shortTermMinMAP, shortTermMaxMAP, shortTrimTransientDelay, shortTermLockDuringAccEnrch, shortTermMaxLambda,
shortTermMinLambda, lambdaTrimKP, lambdaTrimKI, lambdaTrimIntegralLimitMin, lambdaTrimIntegralLimitMax;
menu: Fueling/Short term trim/Parameters, Fueling/Short term trim/PID]

- A hidden symbol lambdaTrimKD (/32, max 1) has no menu entry [def: lambdaTrimKD]. The help lists a parameter Disable
  during acc. enrichment (shortTermDisableDuringAccEnrch) that does not exist in the 3.061 definition [help:
  Fueling#Shorttermtrim/Parameters]; only the Lock option exists [def: shortTermLockDuringAccEnrch].
- The menu vetoes Min RPM >= Max RPM and Min MAP >= Max MAP [menu: Fueling/Short term trim/Parameters].
- The base map runs TPS Limit 100, RPM 500..7000, MAP 20..120, Max Lambda 1.10, kP 40, kI 80 [maps:
  AUDIA3_R32_BUB_FW_3_057_V1].
- The help text of Integral gain calls it the derivative gain; it is the integral gain (variable lambdaTrimKI, unit
  %/(λ*s)) [help: Fueling#Shorttermtrim/PID; def: lambdaTrimKI].

### When it is active

All of these must hold (help wording: "above" Min, "below" Max; behaviour at equality not documented):
- Enable on; Disable switch not asserted (polarity and exact action not documented, help text is empty); Activation
  delay elapsed (what it counts from is not documented) [menu: Fueling/Short term trim/Parameters; help:
  Fueling#Shorttermtrim/Parameters].
- Coolant at or above Min CLT; RPM between Min RPM and Max RPM; MAP between Min MAP and Max MAP; TPS not above TPS
  Limit [help: Fueling#Shorttermtrim/Parameters]. Max MAP default is 70 kPa, so the default window is a part-throttle,
  naturally aspirated window; a boosted engine needs it widened.
- Measured lambda between Min Lambda and Max Lambda (outside, the strategy is inactive) [help:
  Fueling#Shorttermtrim/Parameters]. A User defined CAN lambda of 0 is invalid and stops the trim [help:
  Sensorsandinputs#OxygenSensor/Parameters]; Lambda is valid = No (heater warm-up, fault) probably stops it too
  [assumed].
- Which target the PID chases: help item Shorttermtrim names Lambda target from table, its log group item names
  Lambda target (with corrections) [help: Fueling#Shorttermtrim, Fueling#Shorttermtrim/logGroup_Shortterm]. Unresolved.
- Transients delay has elapsed after every ignition or fuel cut event [help: Fueling#Shorttermtrim/Parameters].
- During acceleration enrichment: with Lock during acc. enrichment the trim is held at its current value until the
  enrichment ends; without it the trim is reset [help: Fueling#Shorttermtrim/Parameters].
- During overrun fuel cut the trim is deactivated, provided the Overrun strategy is active [help:
  Fueling#Shorttermtrim].
- During nitrous the trim follows the nitrous Short term trim option: Disable correction, Use fixed lambda target
  (parameter Lambda target) or Use lambda target (the table) [help: Nitrous; enum: nitrousShortTermTrimCorrModer].
- Not documented: behaviour while cranking or in afterstart, and whether Lambda 2 is used (see below).

### Sign, limits and shape

- Positive trim adds fuel: Rich limit is the maximum enrichment (trim > 0 %), Lean limit the maximum leaning (trim < 0
  %) [help: Fueling#Shorttermtrim/Richlimit, Fueling#Shorttermtrim/Leanlimit]. The log channel is signed percent
  around zero (Short term trim, shorTermTrim, word, /16, offset -1600, group Fueling, Short term, gauge -100..100)
  [logdef: shorTermTrim]. Two readings, unsettled without a V3 log: raw/16 + offset (the [assumed] log rule)
  puts 0 % at raw 25600; (raw - 1600)/16 puts it at raw 1600 and fits the gauge. Check on a log with the trim off.
- Rich limit and Lean limit are 2D tables over Air flow (g/s): ubyte, /2, %, raw 0..100 (0..50 %), 4 points, default
  raw 10 = 5 % at all points; air flow bins airflowBins4 (/10 g/s, default 1, 80, 160, 250 g/s) [def:
  shortTermRichLimit, shortTermLeanLimit, airflowBins4; menu: Fueling/Short term trim]. The limits are therefore load
  dependent and are given as positive numbers. The base map uses 10 % at the first point, 7 % elsewhere [maps:
  AUDIA3_R32_BUB_FW_3_057_V1].
- How the trim combines with the other fuel corrections (additive or multiplicative): not documented. The log flag
  F.Short term trim (fuelCorrEGO) shows the trim is currently changing the injected fuel [help:
  Fueling#Shorttermtrim/logGroup_Shortterm; logdef: fuelCorrEGO].

### PID and delay

- kP/kI set too high make the trim oscillate; set too low, it is slow. Use smaller gains at low exhaust flow and larger at high flow through
  the scale tables [help: Fueling#Shorttermtrim/PID].
- PID kP scale and PID kI scale: sword, %, raw -100..1000, 4 points over Air flow, default 0. 0 % = no change, 100 % =
  twice the gain, -50 % = half [help: Fueling#Shorttermtrim/PIDkPscale; def: shortTrimKPScale, shortTrimKIScale].
- Lambda delay: 4 points over Air flow, ms, 0..1000, default 500, 300, 150, 100 ms. It models the time between a
  mixture change and the sensor seeing it; longest at low air flow [help: Fueling#Shorttermtrim/Lambdadelay; def:
  lambdaDelay]. Air flow is the log channel Estimated airflow (airFlow, g/s, /10), computed from engine data [logdef:
  airFlow; help: Fueling#Shorttermtrim].

## Trim storage, second sensor, CAN lambda modules

- Long term or adaptive trim: none is documented and no project variable or table stores a learned trim; the only
  state is the live channel Short term trim. The help calls the strategy "adaptive" only in the sense of real-time
  feedback [help: Fueling#Shorttermtrim]. The trim is not part of the saved project, so it restarts from
  zero on every power cycle [assumed; confirm by logging a key-off/key-on].
- Two banks or per-cylinder: the trim is a single value from one lambda source. Per-cylinder fuel trims are separate
  fixed tables (Cylinders trim, Fuel trim 1 to 4) [menu: Fueling/Cylinders trim; help: Fueling#Cylinderstrim], see
  [fuel.md](fuel.md). Whether the loop uses Lambda 1 only or averages Lambda 2: not documented. Lambda 2 is logged
  (Lambda 2, AFR 2) [logdef: wboLambda2, wbo2AFR].
- ECUMASTER LAMBDA to CAN (0x664 or 0x644), Haltech 0x2B1 and User defined CAN feed Lambda 1 through Sensor type and
  Lambda 2 through `Lambda 2 enable` (`wbo2Enable`) [def: wbo2Enable; enum: oxygenSensorType, lambda2Source]; module setup (CAN addresses, channels) is
  in [shared-can-modules.md](shared-can-modules.md).

## Lambda guard

Menu `Fueling/Lambda guard` (a paramblock directly under Fueling, not under Engine protection) [menu: Fueling/Lambda guard].
It reacts when measured lambda stays leaner than the Lambda target by more than Lean limit for Max lean time
[help: Fueling#Lambdaguard]. Actions: add fuel, retard ignition, cut the boost target [help: Fueling#Lambdaguard].
The strategy is off whenever spark or fuel is cut [help: Fueling#Lambdaguard].

| Display name | Variable | Unit, divider | Range (shown) | Default (shown) |
| --- | --- | --- | --- | --- |
| Enable | lgEnable | bool | 0..1 | 0 |
| Min CLT | lgMinClt | °C | 0..100 | 80 |
| Min RPM / Max RPM | lgMinRPM / lgMaxRPM | rpm | 500..20000 | 3000 / 9000 |
| Min MAP / Max MAP | lgMinMAP / lgMaxMAP | kPa | 20..600 | 80 / 200 |
| Min TPS / Max TPS | lgMinTPS / lgMaxTPS | % | 0..100 | 50 / 100 |
| Gear shift delay | lgGearCutDelay | ms | 100..1000 | 400 |
| Transient delay | lgTransientDelay | ms | 100..1000 | 400 |
| Fuel cut delay | lgFuelCutDelay | ms | 100..1000 | 400 |
| Lean limit | lgMaxLambdaLean | λ, /100 | raw 5..100 = 0.05..1.00 | raw 6 = 0.06 |
| Max lean time | lgLeantime | ms | 100..5000 | 1000 |
| Fuel correction | lgFuelCorrection0Based | % | 0..100 | 0 |
| Ignition retard | lgIgnitionRetard | °, /2 | raw 0..20 = 0..10 | 0 |
| Boost target correciton | lgBoostCorr | % | -100..0 | 0 |

[def: lgEnable, lgMinClt, lgMinRPM, lgMaxRPM, lgMinMAP, lgMaxMAP, lgMinTPS, lgMaxTPS, lgGearCutDelay, lgTransientDelay,
lgFuelCutDelay, lgMaxLambdaLean, lgLeantime, lgFuelCorrection0Based, lgIgnitionRetard, lgBoostCorr; menu: Fueling/Lambda guard]

- RPM, MAP, TPS: Min is "at or above", Max "at or below"; Min CLT is "above". Fuel correction accepts positive values
  only; Boost target correciton (vendor spelling) only negative, a percentage cut of the boost target [help:
  Fueling#Lambdaguard]. How Fuel correction is applied (percent added to the dose) is [assumed] from the name
  "0Based".
- Gear shift delay, Transient delay and Fuel cut delay: the wait after a gear shift, after a spark or fuel cut, and after
  a fuel cut respectively, before the strategy may act again [help: Fueling#Lambdaguard]. Base map values were 200 ms [maps:
  AUDIA3_R32_BUB_FW_3_057_V1].
- Status channel Lambda guard status (lambdaGuardStatus): Disabled 0, Active 1, Lean cond. waiting 2, Not active 3,
  RPM not in range 4, MAP not in range 5, TPS not in range 6, WBO sensor not valid 7, CLT too low 8, Transient fuel 9
  [enum: lambdaGuardStatus]. The help lists the same states without Not active and without numbers [help:
  Fueling#Lambdaguard]. Action flags: F. Lambda guard (lgFuelCorrection), I. Lambda guard (lgIgnCorrection), Boost
  lambda guard corr. (lgBoostCorrection) [logdef: lgFuelCorrection, lgIgnCorrection, lgBoostCorrection].
- The guard compares against Lambda target (with corrections), not against Lambda target from table [help:
  Fueling#Lambdaguard]. Which lambda sensor it reads when Lambda 2 is on: not documented.

## Autotune

Menu `Fueling/Autotune` (wizard), also Menu / Tools / Autotune and the Log tree [menu: Fueling/Autotune;
help: GeneralHelp#autotune, Fueling#Autotune; pdf: guide3 p30]. It reads a log and proposes a VE table; it changes only the
VE table you pick, and only the cells you apply [help: Fueling#Autotune; pdf: guide3 p32].
- Data gathering: steady state at as many load/RPM points as possible; transients are ignored; coolant at normal
  operating temperature; Short term trim may stay on; build the Lambda target table first; use different gears and
  throttle positions [help: Fueling#Autotune; pdf: guide3 p30-31].
- Processing dialog: Min./Max. RPM, Min./Max. TPS, Min./Max. MAP (range of valid samples), Transients delay (data
  ignored after fuel resume or acc/decc enrichment), VE table (the table to modify; it must be the one used while
  logging) [help: Fueling#Autotune; pdf: guide3 p31]. Dialog defaults: not documented.
- Result window: views Proposed VE table (hatched cells have no data), Actual lambda, Number of collected samples,
  Actual lambda difference (target against measured, sign not stated), Actual VE difference [help: Fueling#Autotune;
  pdf: guide3 p31-32]. Selecting cells also selects them in the VE and lambda tables.
- Apply: right click Apply selection 100% (key S, copies proposed values) or Apply selection 50% (key ALT+S, average
  of current and proposed) [help: Fueling#Autotune; pdf: guide3 p32].
- Procedure: start with a VE table that runs and is rich at high load; prepare lambda targets; drive; run Autotune;
  apply; correct cells not visited by hand (Equalize, key E on selected cells); clear the log; repeat [help:
  Fueling#Autotune; pdf: guide3 p33].
- Per-sample verdicts exist as the log channel Autotune rejection reason: Accepted 0, Rejected RPM 1, MAP 2, TPS 3,
  transient 4, overrun 5, fuel cut 6, spark cut 7, acc enrich 8, WBO 9 [logdef: autoTuneRejectionReason; enum:
  autotuneRejection]. Real time autotune active (realTimeAutoTune) and a 40 byte project table autotuneDirtyFlags
  exist without any help text [logdef: realTimeAutoTune; def: autotuneDirtyFlags]; their function is not documented.
- The VE table is veTable (u12, /10, %, raw 0..4000, default 400 = 40.0 %, 16 x 20, X = MAP bins, Y = RPM bins) or
  veTable2 [def: veTable, veTable2]. The compensation maths and whether Short term trim is removed from the log values: not
  documented.

## Tune Display and Scatter Plot

- Tune Display (Tree view, toolbar, Menu / Tools or F7): grid of channels, live data green, Graph Log cursor values
  blue, Lambda target drawn next to the lambda reading; right click sets grid size and the channel per cell [pdf:
  guide3 p58-59; help: GeneralHelp#tune_display].
- Scatter Plot: X, Y any log channels, Z as colour; per axis moving-average filter in samples; plots only the Graph
  Log selection when one exists, otherwise all points [pdf: guide3 p59; help: MiscElements#log_Scatter_1]. The vendor
  example is RPM against MAP coloured by Lambda; colouring by Lambda 1 - Lambda target shows cells to move [assumed].

## Log channels

Names are the userName in `XML/Log/version3_061.xml`; storage and divider as defined there.

| Channel (variable) | Unit | Storage, divider | Notes |
| --- | --- | --- | --- |
| Lambda 1 (wboLambda) | λ | word, 1024 | gauge 0.6..1.2 |
| Lambda 2 (wboLambda2) | λ | word, 1024 | |
| AFR (wboAFR), AFR 2 (wbo2AFR) | AFR | ubyte, 10 | uses Fuel type |
| Lambda is valid (lambdaIsValid) | yes/no | ubyte:1 | |
| Lambda target (lambdaTarget) | λ | word, 1600 | all corrections applied [help: MiscElements#log_Fuel] |
| Lambda target from table (lambdaTargetFromTable) | λ | ubyte, 100 | table value only |
| Short term trim (shorTermTrim) | % | word, 16, offset -1600 | positive = enrich |
| F.Short term trim (fuelCorrEGO) | yes/no | ubyte:1 | trim is modifying fuel |
| Estimated airflow (airFlow) | g/s | word, 10 | axis of the Short term trim tables |
| Lambda error mult. (lambdaErrorMult) | % | sbyte, 2, offset 1 | VE multiplier that would reach the target |
| Lambda guard status, F./I. Lambda guard, Boost lambda guard corr. | enum, flags | see Lambda guard | |
| Autotune rejection reason | enum | ubyte:5 | |
| FF Blend Lambda (ffBlendAFR) | % | ubyte, 2 | 100 = table 1 |

[logdef: wboLambda, wboLambda2, wboAFR, wbo2AFR, lambdaIsValid, lambdaTarget, lambdaTargetFromTable, shorTermTrim,
fuelCorrEGO, airFlow, lambdaErrorMult, lambdaGuardStatus, lgFuelCorrection, lgIgnCorrection, lgBoostCorrection,
autoTuneRejectionReason, ffBlendAFR]
- Log preset Short term trim holds RPM, MAP, Lambda 1, Lambda target, Short term trim, F.Short term trim, Estimated
  airflow, Lambda target from table; preset Fuel holds RPM, MAP, Lambda 1, Lambda target, Injectors PW, Lambda error
  mult., VE, Warmup, acc enrich, TPS (presets in the Log definition) [logdef: Short term trim, Fuel].
- Lambda error mult. is the theoretical factor for the VE cell; the vendor says it is only accurate in steady state
  with no spark or fuel cut and no transient [help: MiscElements#log_Fuel, Fueling#Shorttermtrim/logGroup_Shortterm].
  Lambda error mult. scaling is [assumed]. V2 (sbyte, divider 200, offset 1, gauge 0.5..1.5) reads 0.93 to 1.03 as raw / 200 + 1
  in steady rows of the two samples under the fitted layout, which supports the rule for V2 and is not proof
  [logdef2: lambdaErrorMult; sample: Dyno.emublog] ([logging.md](logging.md) section 11). V3 (sbyte, divider 2, offset 1, %,
  gauge -50..50) has two readings, raw / 2 + 1 or (raw + 1) / 2, unsettled without a V3 log [logdef: lambdaErrorMult].
- CAN stream: base ID+3 carries Lambda (8-bit, 1/128) and Lambda Correction (8-bit, 75..125 %, 1/2); base ID+4 carries
  Lambda Target (8-bit, 1/100) [help: CANSerial; pdf: manual-black p10-11]. The 75..125 range is a multiplier-style
  percent, unlike the signed V3 trim channel; whether V3 sends 100-based or 0-based is not documented, see
  [can.md](can.md).

Moved to [lambda-ve-correction.md](lambda-ve-correction.md): Correcting VE from a log.

## V2 and Classic differences

V2 (2.175) [def2: shortTermEnable]:
- Menu `Fueling/Short term trim` exists with Parameters, PID, tables Lambda delay, PID kP scale, PID kI scale [menu2:
  Fueling/Short term trim]. Rich trim limit and Lean trim limit are plain numbers (ubyte, %, 0..25, default 10), not
  tables [def2: shortTermRichLimit, shortTermLeanLimit]. No Min Lambda, Disable switch, Activation delay or Lock
  during acc. enrichment symbol in version2_175.xml. Transients delay default 500 ms (V3: 100) [def2:
  shortTrimTransientDelay].
- Short term trim exists from definition 2_162; 2_000 to 2_161 have the older EGO feedback (egoEnableControl, as
  Classic below) and no shortTermEnable. A .emub below 2.162 uses the EGO settings.
- PID: lambdaTrimKP /256 default 1024 (4.0), lambdaTrimKI /256 default 2560 (10.0), same limits as V3 -20/+20 % [def2:
  lambdaTrimKP, lambdaTrimKI]. kP/kI scale tables are ubyte 25..255 default 100 (100 = no change), V3 is 0-based sword
  [def2: shortTrimKPScale]. Lambda delay max 500 ms, Max Lambda max raw 255 [def2: lambdaDelay, shortTermMaxLambda].
- Sensor type has no User defined CAN (values 0..6) [enum2: oxygenSensorType]. The manual for firmware 2.169 sends
  Lambda Correction 75..125 % in the CAN stream [pdf: manual-black p10].
- Lambda guard: Fuel correction (lgFuelCorrection) is 100-based, 100..150 %, default 100; no boost correction but WG
  DC scale (lgWGDCScale, 0..100, default 100) and DBW pos scale (lgDBWPosScale, 80..100, default 100); delays ubyte
  50..255 ms default 200; the first is named Gear cut delay [def2: lgFuelCorrection, lgWGDCScale, lgDBWPosScale,
  lgGearCutDelay; menu2: Fueling/Lambda guard/Gear cut delay].
- Trim channel in V2 is Short term trim corr. (egoCorrection, ubyte /2, %, gauge 75..125, so 100 = no correction) and
  V2 logs have no Lambda target from table or Lambda guard status [logdef2: egoCorrection]. Lambda error mult. is sbyte,
  divider 200, offset 1; its reading is [assumed], supported by the samples (Log channels above) [logdef2: lambdaErrorMult].
- Lambda tables are Lambda trgt. #1 and #2 (unit field empty), 8 x 10 from definition 2_067, 16 x 20 on mapBins and
  rpmBins up to 2_066; switching is Switch AFR Table (bool) [menu2: Fueling/Fuel tables, Other/Tables switch; def2:
  lambdaTable, tblSwitchAFR]. Autotune help describes the same procedure [help2: autotune.html]. The V2 help files
  Fuelling_EGOFeedbackparameters.html, Fuelling_egokptable.html, Fuelling_egokitable.html and
  fuelling_egoupdateint_.html describe the EGO feedback of 2_161 and older (NBO change step, EGO update interval);
  V2 help has no Short term trim page [help2: Fuelling_EGOFeedbackparameters.html].

Classic (1.227) [def1: egoEnableControl]:
- EGO feedback is a separate, older loop: menu `Fueling/EGO Feedback` with Enable EGO feedback, Rich Limit, Lean Limit
  (0..25 %, default 10), NBO Change step (/4 %, default 1), NBO Change rate (revs), NBO Ref target (V, /51, default 25
  raw = 0.49), Warmup time (s, default 40), TPS Limit 60, Min CLT 50, RPM 900..5000, MAP 20..70, Transients delay
  (egoFuelCutDelay, ms, default 250), EGO kP (/2, default 16), EGO kI (/4, default 4), EGO Integral limit, Disturb
  lambda, Disturb level (λ, /100), Disturb interval (ms) [menu1: Fueling/EGO Feedback; def1: egoEnableControl,
  egoRichLimit, egoChangeStep, egoNBORefTarget, egoWarmupTime, egokP, egokI, egoIntegralLimit, egoFuelCutDelay,
  egoCorrectionDisturbLambda]. Disturb lambda cycles the mixture so an OEM ECU running in parallel keeps adapting
  [help1: Fuelling_EGOFeedback.html]. No lambda delay table, PID scale tables or Lambda guard symbols in
  version1_227.xml.
- Sensor type has three options only: Narrow band 0, Wide band (LSU 4.2) 1, External controller 2; wide band needs
  Rcal (wboRcal, sensor terminals 2 and 6, 30..300 ohm) and there is Enable Lambda filter [enum1: oxygenSensorType;
  menu1: Sensors setup/Oxygen Sensor/Rcal; help1: sensorssetup_OxygenSensor.html].
- Target tables are AFR/Lambda #1 and #2 (afrTable, ubyte, /10, 16 x 20, default 147); Fueling strategy picks Basic
  (AFR) 0, Basic (Lambda) 1 or Advanced (Lambda) 2. In the Basic strategies the table is only the EGO target; in
  Advanced it enters the fuel dose [def1: afrTable; enum1: fuelStrategy; help1: Fuelling_AFRLambda_1.html]. Cells
  hold AFR x 10 under Basic (AFR) but lambda x 100 under the Lambda strategies (98 = 0.98, shown 9.8 with the /10
  divider) [maps: Nissan S14 SR20DET (EU), Toyota Supra Mk4 2JZ-GTE].
- Trim channel is EGO Correction (egoCorrection, ubyte /2, %, gauge 75..125, 100 = none) and Lambda uses /128 ubyte;
  AFR Target (afrTarget) exists [logdef1: egoCorrection, wboLambda, afrTarget]. Autotune is the same text as V2
  [help1: autotune.html].

## Flaws to look for

- Short term trim enabled with Max MAP at default 70 kPa on a boosted engine: the loop is off at every boost cell
  [def: shortTermMaxMAP].
- Rich limit or Lean limit at 0 at some air flow point: the trim cannot move there [def: shortTermRichLimit]. A trim
  pinned at the limit in a log means the VE or the target is wrong there, not that the loop works.
- Lambda targets near Min Lambda or Max Lambda (default 0.60, 1.50): the window applies to measured lambda, so the
  loop drops out whenever the reading crosses it [def: shortTermMinLambda, shortTermMaxLambda].
- `Lambda 2 enable` (`wbo2Enable`, list `lambda2Source`) set from the wrong list (a Sensor type number): 2 means 0x664
  there but LSU 4.9 in Sensor type [def: wbo2Enable; enum: lambda2Source, oxygenSensorType].
- External controller scale set as the controller datasheet shows (0.5 to 4.5 V) without extrapolation to 0 V and 5 V
  [help: Sensorsandinputs#OxygenSensor/Parameters].
- Wrong Fuel type (for AFR): AFR channels disagree with lambda; lambda is unaffected [def: wboFuelType].
- Lambda guard Enable on while Fuel correction, Ignition retard and Boost target correciton are all 0: the guard only
  detects and logs its status, it changes nothing. The default windows (Min CLT 80, Min RPM 3000) can also leave it
  idle in the zone that matters [def: lgFuelCorrection0Based, lgMinRPM].
- Lambda guard status stuck at Lean cond. waiting (Max lean time) or Transient fuel (delays) through a lean event:
  those times are longer than the event [enum: lambdaGuardStatus; help: Fueling#Lambdaguard].
- A project whose Lambda trgt. cells differ strongly between neighbours with Short term trim on: the loop makes the
  log look correct while VE stays wrong.
- Autotune applied from a log where Short term trim sat far from zero, then the trim left on: VE and trim both correct
  the same error.
- Autotune run on VE table 2 with a log made on table 1: the tables must match [help: Fueling#Autotune].
