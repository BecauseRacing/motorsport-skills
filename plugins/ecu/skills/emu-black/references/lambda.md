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
- Correcting VE from a log
- V2 and Classic differences
- Flaws to look for

Hardware calibration (Calibrate WBO circuit, PCB revision note) is in [sensors.md](sensors.md). Fuel model, VE table,
injectors, corrections: [fuel.md](fuel.md). Cranking and warmup lambda target: [fuel-start.md](fuel-start.md). Overrun and
fuel cut: [protection.md](protection.md). CAN modules as lambda source: [shared-can-modules.md](shared-can-modules.md).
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
  User defined CAN 7 [enum: oxygenSensorType]. The symbol declares max 1 although the list reaches 7; a base map holds
  value 2 [def: oxygenSensorType; maps: AUDIA3_R32_BUB_FW_3_057_V1]. Do not treat 2..7 as out of range.
- The built-in controller supports Bosch LSU 4.9 and LSU 4.2 [help: Sensorsandinputs#OxygenSensor; pdf: manual-black
  p4]. Narrow band is described as unsuited to most uses (indicates only rich or lean) [help:
  Sensorsandinputs#OxygenSensor/Parameters].
- Use WBO Heater for NBO sensor: only enabled when Sensor type is Narrow band; the NBO heater is then fed from the WBO
  heater output after the ECU leaves Cranking [menu: Sensors and inputs/Oxygen Sensor/Parameters; help:
  Sensorsandinputs#OxygenSensor/Parameters].
- Heater mode (menu enables it only for LSU 4.2 and 4.9): Conservative heat up 0; Fast heat up 1; Always active (may
  short sensor life) 2 [enum: wboHeaterModer]. Symbol max is 1 although the list has 3 entries [def: wboHeaterMode].
  Always active keeps the heater at working temperature with the engine stopped [help:
  Sensorsandinputs#OxygenSensor/Parameters].
- AFR at 0V, AFR at 5V, Ext. controller input: enabled only for External controller. Enter the linear AFR scale
  extrapolated to 0 V and 5 V when the controller spans 0.5 to 4.5 V [menu: Sensors and inputs/Oxygen
  Sensor/Parameters; help: Sensorsandinputs#OxygenSensor/Parameters]. Whether the result is converted to lambda with
  Fuel type: not documented (the controller scale is in AFR, the EMU works in lambda).
- Lambda 2 enable options: Disable 0; Analog input 1; ECUMASTER LAMBDA to CAN (id 0x664) 2; ECUMASTER LAMBDA to CAN
  (id 0x644) 4; Haltech Lambda controller (id 0x2B1) 3; User defined CAN 5 [enum: lambda2Source]. These numbers differ
  from Sensor type (0x664 is 4 there, 2 here; 0x644 is 6 vs 4; Haltech 5 vs 3; user CAN 7 vs 5). The help text for
  Lambda 2 enable lists the Sensor type options instead of this list [help: Sensorsandinputs#OxygenSensor/Parameters];
  trust the enum. Lambda 2 AFR at 0V/5V and input are enabled only when Lambda 2 enable is Analog input (1) [menu:
  Sensors and inputs/Oxygen Sensor/Parameters].
- With User defined CAN, a lambda value of 0 means not valid and the short term trim does not run [help:
  Sensorsandinputs#OxygenSensor/Parameters]. A CAN Rx lambda uses 1/1000 per bit, 1000 = lambda 1, 0 = invalid [pdf:
  guide3 p40].
- Heater and pump PID (wboHeaterKP/KI/KD default 2048/3000/0, wboPumpKP/KI/KD default 200/25000/0, divider 1024) exist
  as symbols but their menu block is commented out in 3.061 [def: wboHeaterKP, wboPumpKP; menu: Sensors and
  inputs/Oxygen Sensor]. A WBO Lambda table (wboLambdaTable, x axis IP normalized mA, 20 points) is also hidden [def:
  wboLambdaTable, wboIPNormTable].
- What the controller reports to the log: Lambda 1 (wboLambda, word, /1024, λ), AFR (wboAFR, ubyte, /10, AFR), Lambda
  2 (wboLambda2, /1024) and AFR 2 (wbo2AFR, /10), Lambda is valid (lambdaIsValid), WBO sensor temperature
  (wboTemperature, /4, °C), WBO IP Meas. (wboIPMeas, sword /1024 mA), WBO RI, WBO VS (ubyte /51 V), WBO IP ADC
  (riADC), WBO Heater DC (wboHeaterDC, %), WBO is calibrating (wboCalibration) [logdef: wboLambda, wboAFR, wboLambda2,
  wbo2AFR, lambdaIsValid, wboTemperature, wboIPMeas, wboRI, wboVS, riADC, wboHeaterDC, wboCalibration].
- A WBO fault can light the check engine output: option Report failure of WBO sensor (failReportWBO, default 0) [def:
  failReportWBO; menu: Engine protection]; the status bar code is WBO [pdf: guide3 p18].

## Lambda or AFR, fuel type and stoich

- The EMU works in lambda everywhere; ECUMaster recommends reading lambda only. Fuel type (for AFR) exists only to
  derive the AFR value from lambda [help: Sensorsandinputs#OxygenSensor/Parameters].
- No stoich number is entered. Fuel type is a number: Gasoline 3763; Methanol 1638; Ethanol 2304; LPG 3968; CNG 4403;
  Diesel 3738; Gasoline + 10% Methanol 3550 (+20% 3338, +30% 3125, +40% 2913); Gasoline + 10% Ethanol 3617 (+20% 3471,
  +30% 3325, +40% 3179, +50% 3033, +60% 2889, +70% 2741, +80% 2596, +85% 2523) [enum: fuelType]. The value divided by
  256 gives the usual stoich ratio (3763/256 = 14.70, 2304/256 = 9.0, 1638/256 = 6.4); this is a check of mine, not
  documented. A blend that is not in the list has no AFR entry: AFR then has to be computed from lambda by hand.
- The AFR channel has divider 10 (one decimal) [logdef: wboAFR]; compute from Lambda 1 for better resolution.
- The V3 Lambda target tables are in λ (unit λ) [def: lambdaTable, lambdaTable2]. A setting that switches table
  display between lambda and AFR was not found in 3.061: the table windows carry a parameter fuelStrategy that has no
  symbol in the V3 definition [menu: Fueling/Fuel tables]. Autotune texts say "Lambda/AFR" [pdf: guide3 p30]. Dyno has
  Show mixture: No, Show lambda, Show AFR [enum: dynoMixture; pdf: guide3 p63].
- Flex fuel: no link between the measured ethanol content and Fuel type (for AFR) is documented, so the AFR channel
  probably keeps the fixed stoich while the fuel changes [assumed; compare AFR with Lambda 1 on E85 and E0 logs].

## Lambda target tables

- Lambda trgt. 1 (lambdaTable) and Lambda trgt. 2 (lambdaTable2): ubyte, /100, λ, raw 50..200 (0.50..2.00), default
  raw 100 (1.00), 8 columns by 10 rows; X = MAP bins mapBinsL8 (default 20 33 46 59 71 84 97 110 kPa), Y = rpmBins10
  [def: lambdaTable, lambdaTable2, mapBinsL8, rpmBins10; menu: Fueling/Fuel tables]. Data runs along X first: 8 values
  per RPM row [maps: AUDIA3_R32_BUB_FW_3_057_V1, whose first row 62 62 61 61 60 5D 5A 57 = 0.98 down to 0.87].
- Help says several X axes are available (throttle position, MAP sensor load, MAP sensor) and Y is RPM [help:
  Fueling#Fueltables/Lambdatrgt_1]; Use MAP for Lambda target forces MAP instead of TPS in Alpha-N strategies (greyed
  in Speed density) [def: alphaNUseMAPForAFR; menu: Fueling/General]. The table is a component of the fuel model:
  editing it changes the fuel dose directly, independent of the short term trim [help:
  Fueling#Fueltables/Lambdatrgt_1].
- Switch Lambda tables (tblsLambda, default 0 None): None 0, VTEC 254, Flex Fuel 253, Switch 1..3, User switch 1..6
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
  Fueling#Shorttermtrim/Parameters]; only the Lock option exists [def: absence].
- The menu vetoes Min RPM >= Max RPM and Min MAP >= Max MAP [menu: Fueling/Short term trim/Parameters].
- Base map values for reference only: Enable 1, TPS Limit 100, Min CLT 50, RPM 500..7000, MAP 20..120, Transients
  delay 200, Max Lambda raw 141 (1.10), kP raw 1280 (40), kI raw 2560 (80) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Help text of Integral gain calls it the derivative gain; it is the integral gain (variable lambdaTrimKI, unit
  %/(λ*s)) [help: Fueling#Shorttermtrim/PID; def: lambdaTrimKI].

### When it is active

All of these must hold (help wording, Min is "at or above"):
- Enable on; Disable switch not asserted (polarity and exact action not documented, help text is empty); Activation
  delay elapsed (what it counts from is not documented) [menu: Fueling/Short term trim/Parameters; help:
  Fueling#Shorttermtrim/Parameters].
- Coolant at or above Min CLT; RPM between Min RPM and Max RPM; MAP between Min MAP and Max MAP; TPS not above TPS
  Limit [help: Fueling#Shorttermtrim/Parameters]. Max MAP default is 70 kPa, so the default window is a part-throttle,
  naturally aspirated window; a boosted engine needs it widened.
- Measured lambda between Min Lambda and Max Lambda (outside, the strategy is inactive) [help:
  Fueling#Shorttermtrim/Parameters]. Lambda must also be valid (WBO state, CAN value not 0) [help:
  Sensorsandinputs#OxygenSensor/Parameters].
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
  [logdef: shorTermTrim]. Offset handling is not documented: only (raw + offset)/16 gives a zero near raw 1600 and
  fits the gauge range, so raw 1600 = 0 % is [assumed]; check on a log with the trim off.
- Rich limit and Lean limit are 2D tables over Air flow (g/s): ubyte, /2, %, raw 0..100 (0..50 %), 4 points, default
  raw 10 = 5 % at all points; air flow bins airflowBins4 (/10 g/s, default 1, 80, 160, 250 g/s) [def:
  shortTermRichLimit, shortTermLeanLimit, airflowBins4; menu: Fueling/Short term trim]. The limits are therefore load
  dependent and are given as positive numbers. The base map uses 10 % at the first point, 7 % elsewhere [maps:
  AUDIA3_R32_BUB_FW_3_057_V1].
- How the trim combines with the other fuel corrections (additive or multiplicative): not documented. The log flag
  F.Short term trim (fuelCorrEGO) shows the trim is currently changing the injected fuel [help:
  Fueling#Shorttermtrim/logGroup_Shortterm; logdef: fuelCorrEGO].

### PID and delay

- Too high kP/kI oscillates, too low is slow. Use smaller gains at low exhaust flow and larger at high flow through
  the scale tables [help: Fueling#Shorttermtrim/PID].
- PID kP scale and PID kI scale: sword, %, raw -100..1000, 4 points over Air flow, default 0. 0 % = no change, 100 % =
  twice the gain, -50 % = half [help: Fueling#Shorttermtrim/PIDkPscale; def: shortTrimKPScale, shortTrimKIScale].
- Lambda delay: 4 points over Air flow, ms, 0..1000, default 500, 300, 150, 100 ms. It models the time between a
  mixture change and the sensor seeing it; longest at low air flow [help: Fueling#Shorttermtrim/Lambdadelay; def:
  lambdaDelay]. Air flow is the log channel Estimated airflow (airFlow, g/s, /10), computed from engine data [logdef:
  airFlow; help: Fueling#Shorttermtrim].
- A pidDebug selector offers egoFeedback among its options for PID debugging [enum: pidDebug].

## Trim storage, second sensor, CAN lambda modules

- Long term or adaptive trim: none is documented and no project variable or table stores a learned trim; the only
  state is the live channel Short term trim. The help calls the strategy "adaptive" only in the sense of real-time
  feedback [help: Fueling#Shorttermtrim; def: absence]. The trim is not part of the saved project, so it restarts from
  zero on every power cycle [assumed; confirm by logging a key-off/key-on]. There is no menu action to clear it.
- Two banks or per-cylinder: the trim is a single value from one lambda source. Per-cylinder fuel trims are separate
  fixed tables (Cylinders trim, Fuel trim 1 to 4) [menu: Fueling/Cylinders trim; help: Fueling#Cylinderstrim], see
  [fuel.md](fuel.md). Whether the loop uses Lambda 1 only or averages Lambda 2: not documented. Lambda 2 is logged
  (Lambda 2, AFR 2) [logdef: wboLambda2, wbo2AFR].
- ECUMASTER LAMBDA to CAN (0x664 or 0x644), Haltech 0x2B1 and User defined CAN feed Lambda 1 through Sensor type and
  Lambda 2 through Lambda 2 enable [enum: oxygenSensorType, lambda2Source]; module setup (CAN addresses, channels) is
  in [shared-can-modules.md](shared-can-modules.md). A CAN lambda of 0 is invalid and stops the trim [help:
  Sensorsandinputs#OxygenSensor/Parameters].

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

- Min is "at or above", Max is "at or below" [help: Fueling#Lambdaguard]. Fuel correction accepts positive values
  only; Boost target correciton (vendor spelling) only negative, as a percentage cut of the boost target [help:
  Fueling#Lambdaguard]. How Fuel correction is applied (percent added to the dose) is [assumed] from the name
  "0Based".
- Defaults are 0 for all three actions, so enabling the strategy with defaults does nothing until an action is set.
- Gear shift delay, Transient delay and Fuel cut delay: time after the gear shift, after a spark or fuel cut, after
  fuel cut before the strategy may act again [help: Fueling#Lambdaguard]. Base map values were 200 ms [maps:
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
  veTable2 [def: veTable, veTable2]. The compensation maths and whether STT is removed from the log values: not
  documented.

## Tune Display and Scatter Plot

- Tune Display: floating grid of live channels, opened from the Tree view, the toolbar, Menu / Tools or F7; shows live
  data (green) or cursor values from the Graph Log (blue); shows Lambda target next to the lambda reading graphically;
  right click sets grid size and the log channel per cell [pdf: guide3 p58-59; help: GeneralHelp#tune_display]. Its
  channel set is user chosen, so put Lambda 1, Lambda target, Short term trim and Lambda error mult. in it.
- Scatter Plot: X and Y any log channels, Z as colour; per axis moving-average filter in samples; point size; plots
  only the Graph Log selection when one exists, otherwise all points (slow on large logs) [pdf: guide3 p59; help:
  MiscElements#log_Scatter_1]. The suggested VE use is RPM against MAP coloured by Lambda; I would colour by Lambda
  error mult. or by (Lambda 1 - Lambda target) to see which cells to move [assumed].

## Log channels

Names are the userName in `XML/Log/version3_061.xml`; storage and divider as defined [logdef: each name below].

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
| Estimated airflow (airFlow) | g/s | word, 10 | axis of the STT tables |
| Lambda error mult. (lambdaErrorMult) | % | sbyte, 2, offset 1 | VE multiplier that would reach the target |
| Lambda guard status, F./I. Lambda guard, Boost lambda guard corr. | enum, flags | see Lambda guard | |
| Autotune rejection reason | enum | ubyte:5 | |
| FF Blend Lambda (ffBlendAFR) | % | ubyte, 2 | 100 = table 1 |
[logdef: wboLambda, wboLambda2, wboAFR, wbo2AFR, lambdaIsValid, lambdaTarget, lambdaTargetFromTable, shorTermTrim,
fuelCorrEGO, airFlow, lambdaErrorMult, lambdaGuardStatus, lgFuelCorrection, lgIgnCorrection, lgBoostCorrection, autoTuneRejectionReason, ffBlendAFR]
- Log preset Short term trim holds RPM, MAP, Lambda 1, Lambda target, Short term trim, F.Short term trim, Estimated
  airflow, Lambda target from table; preset Fuel holds RPM, MAP, Lambda 1, Lambda target, Injectors PW, Lambda error
  mult., VE, Warmup, acc enrich, TPS [logdef: preset Short term trim, preset Fuel].
- Lambda error mult. is the theoretical factor for the VE cell; the vendor says it is only accurate in steady state
  with no spark or fuel cut and no transient [help: MiscElements#log_Fuel, Fueling#Shorttermtrim/logGroup_Shortterm].
  Its offset/divider (sbyte, /2, offset 1) do not give a clean multiplier reading; read its scale on a real log before
  using it (V2 stores it /200 with offset 1, range 0.5..1.5 [logdef2: lambdaErrorMult]).
- CAN stream: base ID+3 carries Lambda (8-bit, 1/128) and Lambda Correction (8-bit, 75..125 %, 1/2); base ID+4 carries
  Lambda Target (8-bit, 1/100) [help: CANSerial; pdf: manual-black p10-11]. The 75..125 range is a multiplier-style
  percent, unlike the signed V3 trim channel; whether V3 sends 100-based or 0-based is not documented, see
  [can.md](can.md).

## Correcting VE from a log

Documented steps (vendor Autotune):
1. Trim is allowed to be active while logging; coolant warm; steady state; Lambda target table already built [help:
   Fueling#Autotune].
2. Load the same project that made the log and select the same VE table, then run Autotune with RPM, TPS, MAP ranges
   and Transients delay [help: Fueling#Autotune].
3. Apply 100% or 50% to selected cells, equalize unvisited cells by hand, clear the log, repeat [help:
   Fueling#Autotune].
4. Lambda error mult. is the vendor's own per-sample VE factor [help: MiscElements#log_Fuel].

Not documented, so [assumed] and to be tested on the car:
- With the trim at zero: new VE = old VE x Lambda 1 / Lambda target (fuel is inversely proportional to lambda; richer
  than target lowers VE). It matches the idea of Lambda error mult. but its sign and scale are unverified.
- With the trim active: the measured lambda already contains the trim t, so the base-map fuel needed is VE x (1 +
  t/100) x Lambda 1 / Lambda target, assuming the trim multiplies the dose; this also brings the trim back to zero. If
  the trim is additive to the pulse instead, the factor is slightly different. Settle by logging the same cell with
  the trim on and off.
- Cell average: use the mean over samples that pass the exclusions, weighted by dwell time; the vendor shows only the
  sample count.

Exclude from the samples (the software rejects the same classes, see Autotune rejection reason):
- Cold or warmup periods (CLT below normal, warmup and ASE enrichment active, Lambda target corr. in use), cranking.
- Transients: acceleration or deceleration enrichment, throttle or MAP rate of change, gear shift, within Transients
  delay of any cut; fuel cut, overrun, spark cut.
- Lambda 1 invalid (Lambda is valid 0, heater warm-up, WBO error, CAN lambda 0) and sensor lag: use Lambda delay time
  to align lambda against RPM/MAP.
- Closed loop at its limit: Short term trim equal to Rich limit or Lean limit at that air flow (the loop could not
  correct, so the measured lambda is not the base error), or integral at Integral term limit min/max.
- Clipped MAP: samples where MAP sits at the sensor ceiling say nothing about the VE axis; check the sensor range in
  [sensors.md](sensors.md).
- Cells whose Lambda target was changed by a switch, flex blend, timer or nitrous correction during the sample.

Settle first:
- Which fuel strategy and VE table (veTable or veTable2, Tables switching) the log used.
- Whether Short term trim was on, its reading, and whether the injectors, fuel pressure and baro/IAT/charge
  corrections are right (VE absorbs every error of the fuel model, see [fuel.md](fuel.md)).
- After applying VE, re-log with the trim on and check that it hovers near zero (no stored trim exists to clear).

## V2 and Classic differences

V2 (2.175) [def2: shortTermEnable]:
- Menu `Fueling/Short term trim` exists with Parameters, PID, tables Lambda delay, PID kP scale, PID kI scale [menu2:
  Fueling/Short term trim]. Rich trim limit and Lean trim limit are plain numbers (ubyte, %, 0..25, default 10), not
  tables [def2: shortTermRichLimit, shortTermLeanLimit]. No Min Lambda, no Disable switch, no Activation delay, no
  Lock during acc. enrichment symbol [def2: absence]. Transients delay default 500 ms (V3: 100) [def2:
  shortTrimTransientDelay].
- PID: lambdaTrimKP /256 default 1024 (4.0), lambdaTrimKI /256 default 2560 (10.0), same limits as V3 -20/+20 % [def2:
  lambdaTrimKP, lambdaTrimKI]. kP/kI scale tables are ubyte 25..255 default 100 (100 = no change), V3 is 0-based sword
  [def2: shortTrimKPScale]. Lambda delay maximum 500 ms [def2: lambdaDelay]. Max Lambda max raw 255 [def2:
  shortTermMaxLambda].
- Sensor type has no User defined CAN (values 0..6) [enum2: oxygenSensorType].
- Lambda guard: Fuel correction (lgFuelCorrection) is 100-based, 100..150 %, default 100; no boost correction but WG
  DC scale (lgWGDCScale, 0..100, default 100) and DBW pos scale (lgDBWPosScale, 80..100, default 100); delays ubyte
  50..255 ms default 200 [def2: lgFuelCorrection, lgWGDCScale, lgDBWPosScale, lgGearCutDelay; menu2: Fueling/Lambda
  guard].
- Trim channel in V2 is Short term trim corr. (egoCorrection, ubyte /2, %, gauge 75..125, so 100 = no correction) and
  V2 logs have no Lambda target from table or Lambda guard status [logdef2: egoCorrection]. Lambda error mult. is /200
  offset 1 [logdef2: lambdaErrorMult].
- Lambda tables are Lambda trgt. #1 and #2 and Tables switching has Switch AFR Table (bool) [menu2: Fueling/Fuel
  tables; def2: tblSwitchAFR]. Autotune help describes the same procedure [help2: autotune.html]. The V2 help files
  Fuelling_EGOFeedbackparameters.html, Fuelling_egokptable.html, Fuelling_egokitable.html and
  fuelling_egoupdateint_.html describe EGO settings (egoEnableControl, NBO change step, EGO update interval) that are
  absent from version2_175.xml: ignore them for a .emub project [help2: Fuelling_EGOFeedbackparameters.html; def2:
  absence].
- The CAN stream in the firmware 2.169 manual carries Lambda Correction 75..125 % [pdf: manual-black p10].

Classic (1.227) [def1: egoEnableControl]:
- EGO feedback is a separate, older loop: menu `Fueling/EGO Feedback` with Enable EGO feedback, Rich Limit, Lean Limit
  (0..25 %, default 10), NBO Change step (/4 %, default 1), NBO Change rate (revs), NBO Ref target (V, /51, default 25
  raw = 0.49), Warmup time (s, default 40), TPS Limit 60, Min CLT 50, RPM 900..5000, MAP 20..70, Transients delay
  (egoFuelCutDelay, ms, default 250), EGO kP (/2, default 16), EGO kI (/4, default 4), EGO Integral limit, Disturb
  lambda, Disturb level (λ, /100), Disturb interval (ms) [menu1: Fueling/EGO Feedback; def1: egoEnableControl,
  egoRichLimit, egoChangeStep, egoNBORefTarget, egoWarmupTime, egokP, egokI, egoIntegralLimit, egoFuelCutDelay,
  egoCorrectionDisturbLambda]. Narrow band reference mode exists; no lambda delay table, no PID scale tables, no
  Lambda guard symbols [help1: Fuelling_EGOFeedback.html; def1: absence].
- Sensor type has three options only: Narrow band 0, Wide band (LSU 4.2) 1, External controller 2; wide band needs
  Rcal (wboRcal) and there is Enable Lambda filter [enum1: oxygenSensorType; menu1: Sensors setup/Oxygen sensor;
  help1: sensorssetup_OxygenSensor.html].
- Target tables are AFR/Lambda #1 and #2 (afrTable, ubyte, /10, default 147) and a Fuel strategy list picks Basic
  (AFR) 0, Basic (Lambda) 1 or Advanced (Lambda) 2, which chooses AFR or lambda target [def1: afrTable, fuelStrategy;
  enum1: fuelStrategy; help1: Fuelling_AFRLambda_1.html].
- Trim channel is EGO Correction (egoCorrection, ubyte /2, %, gauge 75..125, 100 = none) and Lambda uses /128 ubyte;
  AFR Target (afrTarget) exists [logdef1: egoCorrection, wboLambda, afrTarget]. Autotune is the same text as V2
  [help1: autotune.html].

## Flaws to look for

- Short term trim enabled with Max MAP at default 70 kPa on a boosted engine: the loop is off at every boost cell
  [def: shortTermMaxMAP].
- Rich limit or Lean limit at 0 at some air flow point: the trim cannot move there [def: shortTermRichLimit]. A trim
  pinned at the limit in a log means the VE or the target is wrong there, not that the loop works.
- A Lambda target below Min Lambda (default 0.60) or above Max Lambda (default 1.50): the loop drops out by itself
  [def: shortTermMinLambda, shortTermMaxLambda].
- Lambda 2 enable set from the wrong list (a Sensor type number written into wbo2Enable): 2 means 0x664 there but LSU
  4.9 in Sensor type [enum: lambda2Source, oxygenSensorType].
- External controller scale set as the controller datasheet shows (0.5 to 4.5 V) without extrapolation to 0 V and 5 V
  [help: Sensorsandinputs#OxygenSensor/Parameters].
- Wrong Fuel type (for AFR): AFR channel and any AFR-based reading disagree with lambda; lambda is unaffected [def:
  wboFuelType].
- Lambda guard Enable on while Fuel correction, Ignition retard and Boost target correciton are all 0: the guard has
  no effect; Min CLT 80 and Min RPM 3000 default windows can also leave it idle in the zone that matters [def:
  lgFuelCorrection0Based, lgMinRPM].
- Lambda guard status stuck at Lean cond. waiting or Transient fuel in a log of a lean event: delays are set too long
  for the event [enum: lambdaGuardStatus].
- A project whose Lambda trgt. cells differ strongly between neighbours with Short term trim on: the loop makes the
  log look correct while VE stays wrong.
- Autotune applied from a log where Short term trim sat far from zero, then the trim left on: VE and trim both correct
  the same error.
- VE table 2 edited while logs were made on table 1 (Autotune VE table must equal the logged table) [help:
  Fueling#Autotune].
