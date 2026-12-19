# EMU Black: EMU / EMU Classic (1.x, `.emu`) against the V3-centred references

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Recognising a Classic project, log and definition
- 2. Classic against V2: counts, menu homes
- 3. Functions V2 has and Classic lacks
- 4. Options numbered differently
- 5. Table sizes, scaling and defaults
- 6. Classic-only items
- 7. The Classic manual, the only full manual of the family
- 8. The Classic log (`.emulog`) against V2
- 9. The hardware side
- 10. Which reference files apply to a Classic project
- 11. Ethanol and E85 on Classic
- Flaws to look for

Classic is older hardware with its own firmware line (1.000 to 1.227). It shares about 85 % of its setting names with V2, so
read [v2-differences.md](v2-differences.md) first for everything that V2 and Classic have in common against V3; this file
holds what differs from V2. Every subject file has a `## V2 and Classic differences` section.

## 1. Recognising a Classic project, log and definition

- Names: `.emu` project, `.emulog` log, scope `.emuscope` (manual) or `.emuscp` (change log), layouts `.emulayout` [pdf:
  manual-classic p14; changelog1 p13]. The V2 client also ships `.emu` files in `XML/DBW`, so the extension alone does not
  name the line; those carry `version="1.0"` and are partial [client2: XML/DBW/BMW M3 E46.emu].
- Root `<project version="...">`: the 25 Classic base maps carry 1.062 to 1.183 (15 maps), `1.0` (3) or `0.000` (7)
  [maps: Honda S2000 F20C, Audi RS4 ASJ idle only]. Body: `<variables>` and `<tables>` only, no `<userNames>` and no
  `<userFunctions>`; strings are `storage="char"` padded with spaces (`copyrightsStr` = `mc` plus spaces) [maps: Honda S2000
  F20C]. `1.0` and `0.000` do not name a definition: [project-file-definition.md](project-file-definition.md) section 3.
- Definitions: `XML/Project/version1_000.xml` to `version1_227.xml` with 39 numbers missing (13, 73 to 99, 191 to 199, 201,
  214), plus `version0_256` and `version0_972` to `version0_999`, 218 files; `XML/Log/` has the same numbers; firmware files
  1_100, 1_200, 1_211, 1_218, 1_227 [client1: XML/Project/version1_227.xml, XML/Log/version1_227.xml, Firmware]. A project
  numbered 1.075 has no definition of its own; the nearest file is a guess (check each scale, [project-file.md](project-file.md)
  section 8). Sizes: `tablesSize` 10185, `variableSize` 1538 [client1:
  XML/Project/version1_227.xml].
- Name test: `fuelStrategy`, `afrTable`, `egoEnableControl`, `canFrame601`, `injTestOutput` exist in Classic and not in V2
  or V3 (`extPortDeviceID` and `canFrame600` exist in all three lines); `lambdaTable`, `shortTermEnable`, `po8Output` exist in V2 and not in Classic [def1: fuelStrategy, afrTable,
  egoEnableControl, canFrame601, injTestOutput; def2: lambdaTable, shortTermEnable, po8Output].
- Client versions: the number before the dot is the main version; a third digit marks client-only changes [pdf:
  manual-classic p12]. 1.227 is dated 14.03.2026 in the change log and adds detection of Classic V3 firmware for downgrade
  [pdf: changelog1 p1]; the V3 migration guide says V3 firmware for Classic is only planned [pdf: migration p3]. The two
  statements are not reconciled in the sources.
- Password: `passwdEnabled` and `password` exist in the definition but never in a project [maps: Honda S2000 F20C]; the
  block is Other/Protection with an extra `Logging level when protected` list (Log all, Log limited) [menu1:
  Other/Protection; def1: passwdEnabled, password; help1: other_protection.html].

## 2. Classic against V2: counts, menu homes

Counts come from a script outside the repository that reads both definitions and compares by `<symbol name>` of
`<variables>` and `<tables>`, by `<paramlist name>` and by the `<configuration>` path [def1; def2]:

| | Classic 1_227 | V2 2_175 | in both |
| --- | --- | --- | --- |
| variables | 902 | 1236 | 747 |
| tables | 182 | 301 | 167 |
| paramlists | 77 | 123 | 67 (33 of them differ in at least one entry) |
| menu blocks that hold a setting or table | 107 | 166 | 52 with the same path |

Of the 1084 Classic names (variables and tables) 914, 84 %, exist in V2; they are 59 % of V2's 1537. Between V2 and V3
788 names are shared as the same kind (607 variables, 181 tables), 51 % of V2 and 44 % of V3's 1771; 792 counting four
names that are a variable in one line and a table in the other (`ralBoostTarget`, `idleCrankingDC`, `shortTermRichLimit`,
`shortTermLeanLimit`) [def; def2]. Classic and V3 share 421 names [def; def1]. Of 835 Classic names that sit in a menu in both lines, 782
keep the same top-level item; 36 moved from Other into Engine protection, 9 from Sensors setup into Engine
protection, 7 from Ext. port into CAN, Serial, 1 from Flex Fuel into Fueling. 35 shared settings have another display
text (typos are the usual reason: `Momentart switch input` in Classic) [menu1; menu2]. Differences in `min`, `max`
and `default` of shared variables are mostly RPM ceilings (`fuelCutAboveRPM` 12000 against 20000), unit spelling and a few
defaults (`idlePIDEnable` 1 against 0, `acMaxCLT` 120 against 110) [def1: fuelCutAboveRPM, idlePIDEnable, acMaxCLT; def2:
fuelCutAboveRPM, idlePIDEnable, acMaxCLT].

Classic has 18 top-level items against V2's 20, and its paramblocks sit directly under the item (no `<group>`). Where a
Classic block lives in V2 [menu1: Sensors setup]:

| Classic item/block | V2 home |
| --- | --- |
| Sensors setup: CLT, IAT input; MAP Sensor; TPS; Oxygen Sensor; VSS and gearbox; Extra sensors | Sensors setup groups IAT, CLT; MAP, BARO; Oxygen Sensor; TPS; VSS and Gearbox; Other sensors |
| Sensors setup: Failsafe, FPRD Failsafe | Engine protection/Failsafe, FPRD Failsafe [menu1: Sensors setup/Failsafe; menu2: Engine protection/Failsafe] |
| Sensors setup/Analog inputs (scale per input) | none (V2 has pull-up switches under that name) [menu1: Sensors setup/Analog inputs] |
| Enrichments: Afterstart, Acc. enrichment, the Warmup table | Enrichments groups Afterstart, Acceleration, Warmup [menu1: Enrichments/Acc. enrichment] |
| Fueling: EGO Feedback | Fueling/Short term trim (since 2_162) [menu1: Fueling/EGO Feedback] |
| Fueling: Injectors phase, Injectors trim, Staged injection | Fueling/Injectors, Staged injection [menu1: Fueling/Injectors phase] |
| Ignition: Primary trigger, Secondary trigger, CAM #2 | Ignition/Triggers [menu1: Ignition/Primary trigger] |
| Ignition: Ignition outputs, Ign. out. cranking | Ignition/Coils [menu1: Ignition/Ignition outputs] |
| Ignition: Ignition event trims, Analog in corr. | Ignition/Corrections [menu1: Ignition/Analog in corr.] |
| Outputs: Param. output 1 to 4, Virt. param out 1 and 2 | Outputs/Parametric (8 blocks, section 4 of v2-differences) [menu1: Outputs/Virt. param out 2] |
| Outputs: PWM #1, PWM#1 CLT scale | Outputs/PWM/PWM 1 Parameters [menu1: Outputs/PWM #1] |
| Sport: Rolling antilag | Sport/Rolling start, same nine symbols (`ralEnable`...) [menu1: Sport/Rolling antilag; menu2: Sport/Rolling start] |
| Sport: Launch control, Gear Cut, ALS, Flat shift | Sport/Launch ctrl., Gear Cut, ALS, Flat shift [menu1: Sport/Launch control] |
| Other: Check engine, Engine protection, Stuck throttle, EGT Alarm, Oil press. cut | Engine protection item [menu1: Other/Engine protection; menu2: Engine protection/CLT protection] |
| Other: Protection | Other/Password protection [menu1: Other/Protection] |
| Ext. port: General, EMU CAN Data | CAN, Serial: Serial, CAN [menu1: Ext. port/General; menu2: CAN, Serial/Serial] |
| VVT: CAM 1 Control, CAM 2 Control, VTEC Control | VVT/CAM #1, CAM #2, VTEC Control [menu1: VVT/CAM 1 Control] |

## 3. Functions V2 has and Classic lacks

Menu blocks of V2 whose symbols are absent from the Classic definition (shared count in brackets), by area:
[def2; def1]

- Fueling: Lambda guard (0 of 17), Second fuel line (0 of 12), Short term trim (0 of 18; Classic has EGO Feedback instead),
  injectors 7 and 8 in phase, EGT probe and per-injector fuel cut [menu2: Fueling/Lambda guard; menu2:
  Fueling/Second fuel line; def2: injector7Phase, inj7EGTProbe, inj7RPMFuelcut].
- Sensors: pull-up switches for analog 1 to 6 (0 of 8), analog 5 and 6, back pressure, coolant pressure, crankcase pressure,
  differential pressure inputs, diff oil, fuel, power steering and pre-intercooler temperatures, per-wheel CAN speed inputs,
  non-driven axle (0 of 3), virtual TPS, WBO 2 [def2: an1Pullup, backpressureInput,
  diffOilTempInput, vssFLSensorCANInput, nonDrivenAxleRatio, enableVirtualTPS, wbo2Enable].
- Boost: EWG (0 of 12) and `Boost/Parameters` extras (`boostMinRPM`, `boostSwitchType`) [menu2: Boost/EWG/Parameters].
- DBW: Overrides (0 of 5), blend characteristics, speed limit, plausibility check [menu2: DBW/Overrides].
- Idle: virtual target, second throttle use, DSG torque correction, `idleDCIATCorrection` [def2: idleEnableVirtualTarget,
  idleDSGTorqueCorr].
- Traction control: Speed based (1 of 30 shared), `TC type`; Classic has only the RPM-based set (`tcEnable`, `tcSensitivity`,
  `tcMinSpeed`, gear and adjust scales, `tcTorqReductionTbl`) [menu2: Traction control/General; menu1: Traction
  control/Parameters; def1: tcSensitivity].
- Sport: Diff control (0 of 26), Paddle shift (0 of 20), Rev matching (0 of 12), two launch parameter sets (3 of 37 shared),
  `Pit limiter` second speed limit [menu2: Sport/Diff control; menu2: Sport/Rev matching].
- Outputs: Alternator (0 of 9), Oil metering pump (0 of 7), PWM 2, parametric outputs 7 and 8 (Classic has `po1` to `po6`),
  `Delay to activate` on every parametric output [menu2: Outputs/Alternator; def2: po7VariableType1, po8Output,
  po1DelayToOn].
- Engine protection: Oil temp. protection (0 of 8), Overboost protection (0 of 4); 1_227 has no `lg*` (lambda guard) or
  `boostCut*` (overboost) symbol. The MAP fuel cut `Fuel cut above pressure` (`fuelCutAbovePressure`, 400 kPa default,
  with a delay) is in Classic under Fueling/Fuel cut [menu2: Engine protection/Overboost protection; menu1: Fueling/Fuel
  cut; def1: fuelCutAbovePressure, fuelCutAbovePressureDelay].
- Other: Cruise control (0 of 11), Delayed turn off, Internal buzzer, Start/Stop switch [menu2: Other/Start/Stop switch].
- Gearbox and CAN: Automatic gearbox (0 of 35), ECM switch board (0 of 41), PMU keyboard (0 of 13), all CAN vehicle settings
  `vwEngineCode`, `fordFocusType`, `mavericProductionYear`... [menu2: Automatic gearbox/Parameters; menu2: CAN, Serial/ECM
  switch board].

What Classic still has: per-injector fuel cut, per-cylinder knock sensor ignition events, staged injection, flex fuel, and in
Sport ALS, Flat shift, Gear Cut, Launch control, Pit limiter, Shift light, Rolling antilag and 2nd engine TR [menu1:
Fueling/Per inj. fuel cut; menu1: Sport/2nd engine TR].

## 4. Options numbered differently

The same variable name takes other option numbers in the two lines. Never copy a number across; read the project's own
`<paramlist>`. 33 of the 67 shared paramlists differ [enum1; enum2]. The ones that bite:

| Variable (list) | Classic | V2 |
| --- | --- | --- |
| `primTrigerType` 23 | Ford Tierra | Suzuki 36-2-2 |
| 24 | VW 30-2-30-2 | Wrangler 36-2-2 |
| 25 | Masserati 6cyl | Viper V10 |
| 26 | Viper V10 | Seadoo 36-2 |
| 27 | Nissan trigger alternative | Mazda BP |
| 28 | Mazda BP | Nissan trigger (alternative) |
| 29, 31, 32 | none, Suzuki 36-2-2 at 31, CAM toothed wheel with 2 missing teeth at 32 | Yamaha FX 24-1 at 29, none at 31, 32 |
| `secTrigerType` 23, 98 | none, User defined | Wrangler, none |
| `oxygenSensorType` 2 | External controller | Wide band (LSU 4.9); External controller is 3 |
| `extensionPortDevice` 4, 5, 6 | `CAN-Bus`, `Ecumaster logger EDL (EDL-1 firmware 1.25 or higher)`, `RaceChrono over serial BT module` | `ECUMASTER logger EDL-1`, `ECUMASTER logger V2 EDL-1 (EDL-1 firmware 1.08 or higher)`, none |
| `vssSource` | 0 Sensor, 1 CAN wheel speed | 0 Sensor at VSS input, 2 FlexFuel input, 3 GPS speed, 4 and 5 and 6 CAN modules |
| `gearDetectionType` 2 | CAN BUS | Calculated (Front wheels); 3 Calculated (Rear wheels) |
| `gearCutSignalSrc` 2, 3, 4 | External controller, CAN BUS, none | Analog in. (ext. controller), Paddle shift staretgy, DSG gearbox |
| `idleValveType` 10, 11 | S65B40 control module, S65B40 VDO idle throttle | "Not supported from version 2.111" |
| `sparkDistribution` 3 | DLI | none |
| `cam2Types` 8 | none | 1JZ, 2JZ second CAM |
| `ainIgnCorrCond` 5, 6, 7 | Virt. param out 1, Virt. param out 2, none | Parametric out 5, Virt. param out 1, Virt. param out 2 |
| `timerTrigger`, `fuelCorrTrigger` 3, 8 | none | Virtual output #3, Param. output #5 (4 to 7 are `Param. output #1` to `#4`; Classic `timerTrigger` spells them `Parame. output #1` to `#4`) |
| `fuelStrategy` (Classic only) | 0 Basic (AFR), 1 Basic (Lambda), 2 Advanced (Lambda) | no such variable |

[enum1: primTrigerType, secTrigerType, oxygenSensorType, extensionPortDevice, vssSource, gearDetectionType,
gearCutSignalSrc, idleValveType, sparkDistribution, cam2Types, ainIgnCorrCond, timerTrigger, fuelCorrTrigger,
fuelStrategy; enum2: primTrigerType, secTrigerType, oxygenSensorType, extensionPortDevice, vssSource, gearDetectionType,
gearCutSignalSrc, idleValveType, sparkDistribution, cam2Types, ainIgnCorrCond, timerTrigger, fuelCorrTrigger]. Other
differences: Classic pull-ups `primTrigPullup`, `secTrigPullup`, `VSSPullup`, `cam2Pullup` are 0 or 1; V2 lists `pupdList`
(0 None, 1 Pullup 4K7, 2 Pullup 1K, 3 Pullup 820 Ohm, 4 to 6 Pulldown) with default 4 for primary and secondary trigger [def1:
primTrigPullup; def2: primTrigPullup; enum2: pupdList]. Classic input lists `analogInputsAll` hold analog 1 to 4 (7, 6, 5, 4) with
inverted entries 15 to 12 (+8), MUX 20 to 22 with inverted 49 to 51, `BT SWITCH 1` to `8` 80 to 87 with inverted 88 to 95,
`CAN SW1` to `8` 33 to 40 with inverted 41 to 48, `CAN Analog #1` to `4` 25 to 28 with inverted 29 to 32; no Switch #1 to #3
(V2 60 to 65) [enum1: analogInputsAll; enum2: analogInputsAll]. Output lists name the Classic pins: `Stepper 1A (1A, G2)` where V2 has
`HBRIDGE1 A (6A, G2)` (value 13 in both), and `Ignition output 4 (10A, B16)`, `5 (10A, B8)` where V2 has `(15A, B14)`,
`(15A, B1)` [enum1: auxOutputs, ignitionOutputs; enum2: auxOutputs, ignitionOutputs]. Declared `max` is again not the list
size: `fuelingType` max 1 with five entries, `etcModuleType` max 2 with four, `ignitionEventN` max 1 [def1: fuelingType, etcModuleType,
ignitionEvent1].

## 5. Table sizes, scaling and defaults

Classic against V2 for tables and variables with the same name [def1; def2]:

| Name | Classic | V2 |
| --- | --- | --- |
| `tpsBins` | `ubyte` divider 1, 0..100 % (map `64` is 100) | divider 2, 0..200 raw (map `C8` is 100 %) [maps: Honda S2000 F20C, Honda_Civic_K20A2] |
| `veTable` | `sword` 16 x 20, divider 10 | `u12` 16 x 20; same displayed scale |
| fuel target table | `afrTable`, `afrTable2` 16 x 20, declared divider 10 (default 147 = AFR 14.7); cells lambda x 100 under `fuelStrategy` 1, 2 in the base maps, so a flat 147 in `afrTable2` is lambda 1.47 | `lambdaTable`, `lambdaTable2` 8 x 10, divider 100 (default 100) |
| `warmupTbl`, `warmupTbl2` | 16 x 1 | 16 x 4 (second axis `mapBinsWarmup`) |
| `crankingTbl` | 16 x 1 plus `crankTimeCorrection` 8 x 1 | 16 x 5 (coolant by crank revolutions) |
| `idleDCREF` | 16 x 1 | 8 x 5; `idleIntWindup` divider 1 against 4 |
| `boostTarget1`, `2` | `word` 16 x 20, kPa, TPS x RPM | `ubyte` 10 x 10, divider -2, offset 50 |
| `dcBoostRef1`, `2`; `nitrousFuel`, `nitrousIgn` | 16 x 20 | 10 x 10; 12 x 12 |
| ALS tables `alsFuelCorr`, `alsIgnition`, `alsSparkCut` | 8 x 8 | 8 x 10 |
| `knockNoiseTable` | 20 x 1 | 20 x 4 |
| `oilPressureCal`, `fuelPressureCal`, `acPressureCal` | 16 cells (`fuelPressureCal` divider 32) | 2 cells (oil and fuel divider 16, AC kPa divider 1) |
| `etcOpening`, `etcOpeningLC` | 16 x 7; 12 cells | 16 x 8; 7 cells |
| `rpmBins` and most RPM limits | max 18000 (15000 before 1_225) | max 20000 |
| `ksSparkCutDelay`, `idleVSSIncrease` | `ubyte` max 255 | `word` max 1000 |

[def1: tpsBins, veTable, afrTable, warmupTbl, crankingTbl, crankTimeCorrection, idleDCREF, boostTarget1, dcBoostRef1,
nitrousFuel, alsIgnition, knockNoiseTable, fuelPressureCal, etcOpening, etcOpeningLC, rpmBins, ksSparkCutDelay; def2:
tpsBins, veTable, lambdaTable, warmupTbl, crankingTbl, idleDCREF, idleIntWindup, boostTarget1, dcBoostRef1, nitrousFuel,
alsIgnition, knockNoiseTable, fuelPressureCal, etcOpening, etcOpeningLC, rpmBins, ksSparkCutDelay].

- **`afrTable` holds AFR or lambda.** One table, `fuelStrategy` chooses: 0 AFR (raw 147 = 14.7, divider 10), 1 and 2 lambda
  [help1: Fuelling_AFRLambda_1.html; menu1: Fueling/AFR/Lambda #1]. In all 10 base maps with strategy 1 or 2 the cells lie
  between 75 and 100, so lambda is raw / 100 there, not the declared divider 10; 6 of 7 maps with strategy 0 lie between 102 and 147. BMW E36 M50B25TU has strategy 0 and cells 78 to 100, and
  BMW E36 M50B25 (1.100, no `fuelStrategy` symbol) also 78 to 100, so the saved strategy does not always agree with the
  cell scale. That the display switches the divider is inferred from these cells, not stated [maps: Honda S2000 F20C,
  GM LS7 idle only, Nissan S14 SR20DET (EU), BMW E36 M50B25TU idle only, BMW E36 M50B25 idle only].
  `emublack_project.py show` reads the table as lambda x 100 under strategies 1 and 2 and prints a note when the cells do
  not fit the scale chosen.
- **Older Classic definitions have other shapes.** 1_017 widened `ignTable`, `veTable`, `afrTable`, `boostTarget1`,
  `nitrousFuel` and the RPM axes from 16 x 16 to 16 x 20 (`rpmBins` 16 to 20 cells); 1_007 widened `cam1AdvTbl`, `tpsMapFuelCorr`
  and `tpsMapIgnCorrection` from 8 x 8 to 12 x 12; 1_133 changed `veTable` from `word` to `sword`; 1_165 `etcOpening` 16 x 5
  to 16 x 7; 1_021 `etcOpening` 16 x 1 to 16 x 5; 1_103 the DBW P table from 15 x 10 to 15 x 16 [client1:
  XML/Project/version1_017.xml, XML/Project/version1_007.xml, XML/Project/version1_133.xml]. Decode a Classic project with its own number.
- **Correction tables are 100-based, as in V2.** No Classic table has an `offset` [def1: warmupTbl, fuelIATCorr]; the map
  cell `64` in `fuelIATCorr` is 100 % [maps: Honda S2000 F20C]. Fuel trims `fuelTrim9` to `12` exist in Classic and not
  in V2 [def1: fuelTrim9].
- **Knock events.** `knockSensorIgnEventN` has unit deg and max 60 in Classic, max 2 in V2 (both use the `knockInput` list,
  so the declared max is not the list size) [def1: knockSensorIgnEvent1; def2: knockSensorIgnEvent1].

## 6. Classic-only items

All checked against `version1_227.xml` and absent from `version2_175.xml` [def1; def2]:

- **EGO Feedback** (20 settings): `Enable EGO feedback` `egoEnableControl`, rich and lean limits, narrowband step, rate and
  reference (`egoNBORefTarget`, divider 51 V), warmup time, TPS, CLT, RPM and MAP windows, fuel cut delay, scalar PID gains
  `egokP`, `egokI`, `egoIntegralLimit`, and the "disturb lambda" strategy meant for running beside an OEM ECU
  [menu1: Fueling/EGO Feedback; help1: Fuelling_EGOFeedback.html]. V2 had EGO tables until 2_161 ([v2-differences.md](v2-differences.md) section 7).
- **Fuel model choice** `Fueling strategy` `fuelStrategy` and `TPSvsRPM table` use (`Do not use`, `Always use`, `Use when no
  ALS`), TPS vs MAP corrections for fuel and ignition [menu1: Fueling/General; enum1: tpsRPMCorrection; def1: tpsMapFuelCorr,
  tpsMapIgnCorrection]. The basic mode has no lambda term in the equation and the manual documents only that one (section 7)
  [help1: Fuelling_General.html; help1: fuelling_advancedFuelling_.html].
- **Input scaling**: per analog input min, max, ratio, offset and unit (V, Bar, kPa, %, C), MAP range 100 to 800 kPa (default
  400), offset and filter modes, built-in BARO offset, alternative CLT and IAT inputs, `Rcal` (raw is twice the ohms) and
  heater and pump PID gains of the lambda controller [menu1: Sensors setup/MAP Sensor; menu1: Sensors setup/Oxygen Sensor;
  def1: ainMin1, mapRange, wboRcal, wboHeaterKp, cltAlternativeInput; enum1: mapFilterMode].
- **Wizard symbols**: Injectors wizard (`injectorsType`), Coils dwell wizard (`coilType`), DBW wizard (`dbwType`) store their
  choice in the project; V2 has wizards of the same names but no such symbols [menu1: Fueling/Injectors wizard; menu1:
  DBW/DBW wizard; menu2: Fueling/Injectors/Injectors wizard; def1: injectorsType, coilType, dbwType].
- **Injector test** output block (`injTestOutput`, `injTestDC`, `injTestFreqency`, `injTestTime`, activation switch) [menu1:
  Outputs/Injector test]. No help page for it exists in `Help/EN` (searched), and the manual TOC lists none [pdf:
  manual-classic p4-7].
- **DLI spark distribution** (`sparkDistribution` 3) with `dliIGt`, `dliIGdA`, `dliIGdB`; the only text is "DLI 7M-GE system
  supported" in change log 1.183 EXP1 [def1: dliIGt; pdf: changelog1 p4].
- **Gear Cut strategy** (`gearCutStrategy`: 0 Disable, 1 Basic cut, 2 Advanced cut, tables "Gear cut level" and "Gear cut
  time" by gear), CAN input `gearCutCANID`; **Launch control** single set with analog RPM control, `lcBoost` table and
  `lcVssLimit`; **2nd engine TR**; **injector trims** `fuelTrim9` to `12` (V2 stops at 8) [menu1: Sport/Gear Cut; menu1:
  Sport/Launch control; def1: gearCutStrategy, lcBoost, lcVssLimit, tr2ndEngineEnable, fuelTrim9].
- **Serial stream** (`extPortDeviceID` exists in V2 and V3 too, with other options, section 4): the extension port (5 pins:
  RXD, TXD, 3.3 V, ground, 5 V) takes None, AIM Dashboard,
  Race Technology Dashboard, ECUMASTER serial protocol, CAN-Bus, Ecumaster logger EDL, RaceChrono over serial BT module
  [enum1: extensionPortDevice; pdf: manual-classic p122-123]. Stream layouts: [can-stream.md](can-stream.md) section 6.
- **External CAN module** on the 6-pin port (CAN L, CAN H, EXT ANALOG #1 to #4); with `CAN-Bus` selected the block shows `CAN-Bus
  speed` (1 Mbps, 500, 250, 125 kbps), `Send EMU data over CAN-Bus`, `Send data to BTCAN module` and `CAN-Bus dashboard`
  (30 list entries; 12 = Mazda RX8 enables `Mazda RX8 ABS type`); the EMU data stream base id is settable per
  frame 0x600 to 0x606 (`canFrame600`..`canFrame606`; V2 keeps only `canFrame600`) [menu1: Ext. port/General; menu1: Ext.
  port/EMU CAN Data; enum1: canBUSDash, canBUSSPeed; pdf: can-classic p1, manual-classic p122-123]. Not Classic-only:
  the ECM switch panel key symbols (`spKey1Id`..`spKey12Type`) exist in V2 and V3 too; Classic has a help page for them
  but no menu block in 1_227 [def1: spKey1Id, spKey1Type; def2: spKey1Id; help1: ext_port_ECMswitchpanel.html].
- **DBW module**: `DBW type` and `etcModuleType` (display `Module type`: 0 DBW external module, 1 BMW ITB direct, 2 BMW ITB direct
  inverted, 3 S65B40 control module) and `etcOutput` (`Module output`) on an injector, AUX or stepper output; the module
  is fed from ignition +12 V through a 7.5 A fuse [def1: etcModuleType, etcOutput; enum1: etcModuleType; pdf: dbw-module
  p1-2; manual-classic p112]. V2 dropped the S65B40 entries in 2.111 [enum2: idleValveType].

## 7. The Classic manual, the only full manual of the family

`Manual/MANUAL_EN.pdf` (131 pages, byte-identical to `manual-classic`) is the only full manual of the family: for V2 there
are the help and the hardware manual, for V3 the software guide [client1: Manual/MANUAL_EN.pdf]. It says it covers firmware 1.1 (p3) and
Windows XP to 8 (p12); parts are stale against 1.227. Printed page numbers equal PDF page indexes.

| Subject | Pages | Subject | Pages |
| --- | --- | --- | --- |
| Device, specification | 8 to 10 | Boost | 109 to 111 |
| Connector pinout | 11 | DBW (tables P, I, D, stiction) | 112 to 113 |
| Software, firmware upgrade, files, user interface | 12 to 18 | Traction control | 114 to 115 |
| Client controls, tables, graph log | 19 to 30 | Other (tables switch, protection, check engine) | 116 to 120 |
| Inputs and outputs, wiring | 31 to 35 | Dyno tool | 121 |
| Sensors and calibration | 36 to 52 | Ext. port (serial, CAN module, dashboards) | 122 to 123 |
| Oxygen sensor | 43 to 46 | Appendix 1, log channels | 124 to 131 |
| Fueling (equation p55) | 53 to 62 | VVT (VANOS, VTEC) | 106 to 108 |
| EGO feedback | 60 | Idle | 94 to 100 |
| Ignition, triggers | 63 to 82 | Knock | 101 to 103 |
| Engine start, enrichments | 83 to 86 | Flex fuel | 104 to 105 |
| Outputs | 87 to 93 | | |

[pdf: manual-classic p4-7, p8-14, p43, p55, p60, p63, p112, p122, p124]. No chapter covers Sport (launch control, ALS,
flat shift, shift light, gear cut, pit limiter), Nitrous or Timers; those exist only in the Classic help (`sport_*`,
`Nitrous_*`, `timers_*`) [pdf: manual-classic p4-7; help1: sport_Launchcontrol.html, Nitrous_Parameters.html,
timers_Parameters.html]. The manual gives the speed-density equation without a lambda term (p55) and no advanced model
(that sits in `fuelling_advancedFuelling_.html`, "TRUE VE", with a Basic against Advanced factor table) [pdf:
manual-classic p55; help1: fuelling_advancedFuelling_.html]. Classic help is HTML named like V2 (227 entries, same
`<Item>_<Block>.html` scheme, [v2-differences.md](v2-differences.md) section 6); pages that only Classic has include
`Fuelling_EGOFeedback.html`, `Fuelling_AFRLambda_1.html`, `Fuelling_AFRtable_1.html`, `ext_port_*.html`, `sport_gearcut.html`,
`sport_rollingantilag.html`. The ignition sum page has the same text in the V2 and Classic help; the fuel equation page differs by the
`/ LambdaTrgt` term [help1: Fuelling_General.html, IgnitionStrategies.html; help2: Fuelling_General.html, IgnitionStrategies.html].

## 8. The Classic log (`.emulog`) against V2

No Classic log file is in the sources, so the format is not tested. The 1_227 definition has 208 channels (V2 384, V3 564)
whose storage is only `ubyte`, `sbyte`, `word`, `sword` and `percent7` (3 channels; no `ubyte:N` bit fields), a plain frame of 256 bytes, 8 presets (Fuel,
Ignition, DBW, Boost, VVT, Idle, Launch control, WBO), no `<logGroups>`; the log rate and header are not documented
[logdef1: frameStamp; logdef2: frameStamp]. The V2 header (`82 60 44 22`, 5, frame count) was seen only in V2 samples
[sample: Drag.emublog]; `emublack_log.py` decodes a `.emulog` only if it fits the layout fitted on those V2 samples
(untested), otherwise it refuses it.

- Channel order diverges at the sixth channel (Classic `debugUnused`, V2 `Batt`), so a V2 definition cannot decode a Classic
  frame; 190 names are shared and 18 are Classic-only: `RPM2nd`, `afrTarget`, `btSwitches`, `canSwitch`, `debugUnused`,
  `edlVersion`, `fuelCorrections`, `gearBoxOilTemperature`, `ignCorrections`, `ignDTH`, `ignDTL`, `mainLoopSpeed`,
  `miscFlags`, `miscOutputs`, `muxSwitch`, `profiler`, `reserved2`, `wboIPNorm` [logdef1: afrTarget, fuelCorrections,
  miscFlags; logdef2: Batt].
- V2 has 194 channels that Classic lacks, mostly per-reason fuel cut flags (17), active corrections (22 ignition, 21 fuel),
  automatic transmission (19), switches (27), debug (10) [logdef2: fcrIdle]. Classic packs flags in whole bytes and words
  (`fuelCorrections` 1 = ASE to 16, `ignCorrections` 1 = IDLE to 15, `miscFlags`, `canSwitch`): [log-channels-2.md](log-channels-2.md)
  section 3.
- Scaling that differs from V2: `lcFuelEnrich` `sbyte` (V2 `ubyte`), `lcIgnRetard` `ubyte` divider 2 (V2 `sbyte`), `fuelPressure`
  divider 32 (V2 16), `fcProbability` and `flexFuelFrequency` divider 2 (V2 1); flags are whole `ubyte` (V2 `ubyte:1`)
  [logdef1: lcFuelEnrich, lcIgnRetard, fuelPressure, fcProbability;
  logdef2: lcFuelEnrich, lcIgnRetard, fuelPressure, fcProbability]. `afrTarget` is only valid while EGO feedback is active
  [pdf: manual-classic p124].
- Channel names and meanings are in Appendix 1 (p124 to 131) of the manual and in `logChannels.html`, the same file in the
  V2 and Classic help [pdf: manual-classic p124-131; help1: logChannels.html]. The Graph Log shows 8 channels at once and
  records all; the Classic toolbar lists "Configuration of conditional logging" (the V2 page has no such entry) [help1: graphLog.html;
  help2: graphLog.html]. CSV export covers visible channels
  [pdf: manual-classic p27].

## 9. The hardware side

The Classic box has two 24-pin connectors with one supply pin `Power +12V` (grey 18) and no separate constant-battery pin, six injector and six ignition outputs, four stepper outputs
instead of H-bridges, seven analog inputs without selectable pull-ups, a 5-pin extension port and an external CAN module,
LSU 4.2 only, two EGT, two knock channels and 12000 rpm [pdf: manual-classic p9, p32, p43, p49; pdf: pinout-classic p1]:
tables in [hardware.md](hardware.md) section 12 and the pin map
Classic to Black in [pinouts.md](pinouts.md) section 9. Plug-in interconnectors are Classic manuals:
[plug-in-interconnectors.md](plug-in-interconnectors.md). Software-visible effects: pin texts in the output and input lists
(section 4), pull-up bool, `wboRcal`, no H-bridge DBW, the extension port block. A definition that allows `rpmBins` to 18000
(from 1_225, change log 1.225) does not lift the 12000 rpm of the box [def1: rpmBins; pdf: changelog1 p1,
manual-classic p9].

## 10. Which reference files apply to a Classic project

As written = body holds for Classic. Care = same subject, other names, scales or options; read the file's V2 and Classic
section and [v2-differences.md](v2-differences.md). Not = a V3-only design.

| File | Classic |
| --- | --- |
| hardware.md section 12, pinouts.md section 9, plug-in-interconnectors.md | as written (Classic parts) |
| hardware.md, pinouts.md body, plug-in-ecus.md | not (EMU Black hardware; start maps are V2 projects) |
| project-file.md, firmware-versions-v2-classic.md, base-map.md, software.md | care |
| firmware-versions.md, migration-v2-v3.md, migration-names.md | not (V3 history; the V3 client imports only `.emub`) [pdf: guide3 p8] |
| sensors.md, inputs-switches.md, trigger.md, fuel.md, fuel-start.md, ignition.md, knock.md, protection.md | care |
| lambda.md, idle.md, dbw.md, boost.md, vvt.md, outputs.md, outputs-other.md, gearbox.md | care (EGO feedback, old DBW and idle, fewer outputs) |
| motorsport.md, motorsport-als-launch.md, nitrous.md, traction.md | care, RPM-based traction only, single launch set |
| functions.md, gearbox-dsg.md, trigger-presets.md | not (no functions, no DSG, no Trigger wizard) |
| can.md, can-stream.md | care (module port, 0x600 to 0x606) |
| logging.md, log-channels.md, log-channels-2.md | care (untested, 208 channels) |
| dbw-presets.md | as written (the Classic client ships `XML/DBW`) [client1: XML/DBW/BMW M3 E46.emu] |
| control-logic.md (section 11 for the Classic formulas), tuning-workflow.md | care |
| log-diagnosis.md, log-diagnosis-start.md | care (fewer channels, whole-byte flags, untested) |
| shared-*.md | as written for the module side; the Classic reaches modules through the 6-pin CAN module port |

## 11. Ethanol and E85 on Classic

How much fuel a given ethanol content needs is engine theory, not in this skill.

- No stoichiometric or fuel type setting for the fuel equation. `Fuel type` (`wboFuelType`, menu `Sensors setup/Oxygen
  Sensor`, default "Gasoline", also "Ethanol", "Gasoline + 85% Ethanol") only turns measured lambda into AFR
  [def1: wboFuelType; enum1: fuelType; help1: sensorssetup_OxygenSensor.html].
- `Flex Fuel/Parameters` [menu1: Flex Fuel/Parameters]: `Enable FlexFuel` (`ffEnableFFSensor`), `Sensor input`
  (`ffFuelInput`: 0 "CAM #2 input (B6)", 1 "VSS input (B14)"), `Maximum TPS to read sensor` (`ffSensorMaxTPS`, 25 to
  100 %, default 100), blend switches `ffBlendVE`, `ffBlendIGN`, `ffBlendAFR`, `ffBlendBoost`, `ffBlendCrankingFuel`,
  `ffBlendASE`, `ffBlendWarmup`, fail-safe values [def1: ffFuelInput, ffSensorMaxTPS; enum1: flexFuelInput]. The help also requires `Tables switch mode` 3 "FlexFuel blend"
  [help1: flexFuel_parameters.html; enum1: tblSwitchMode].
- `Ethanol fuel scale factor` (`ethanolScaleFactor`): 100 to 200 %, divider 100, default 100 %. The help: the fuel dose
  scale at 100 % ethanol (100 % = no change), scaled by the current ethanol content [def1: ethanolScaleFactor;
  help1: flexFuel_parameters.html]. The law between 0 and 100 % is not documented.
- Blend tables (`VE blend` `flexFuelVEBlend`, `AFR Blend` `flexFuelAFRBlend`, five more): 9 cells, divider 2, %;
  X `flexFuelEthanolContentBins` (divider 2, default 0 to 90 % ethanol); default 100 % at 0 % ethanol to 0 % at 90 % [def1: flexFuelVEBlend, flexFuelAFRBlend, flexFuelEthanolContentBins]. Result =
  table 1 x Blending% + table 2 x (100 % - Blending%) [help1: flexFuel_VEBlend.html, flexFuel_AFRBlend.html].
- Log: `FF Ethanol content` [logdef1: flexFuelEthanolContent].
- The advanced model's help lists lambda target as used in the fuel dose in Advanced mode and not in Basic; in the Basic model the table only sets the target
  for the lambda feedback [help1: fuelling_advancedFuelling_.html, Fuelling_AFRLambda_1.html]. So under `fuelStrategy`
  0 or 1 a richer target adds no fuel by itself, only through EGO feedback; ethanol fuel then comes from the VE blend
  and `ethanolScaleFactor`.

## Flaws to look for

- A Classic `.emu` decoded with a V2 definition: trigger types 23 to 29 shift (`Ford Tierra` read as `Suzuki 36-2-2`), oxygen
  sensor type 2 read as LSU 4.9, extension port device 4 read as EDL-1 (section 4).
- `afrTable` read as AFR when `fuelStrategy` is 1 or 2 (8.5 instead of lambda 0.85), or read as lambda when it is 0 (section 5).
- A Classic project from before 1.017 handed 16 x 20 tables, or one from a number with no definition (1.075) decoded
  with a neighbour (sections 1 and 5).
- V2-only functions looked for in a Classic file: Lambda guard, Short term trim, Cruise control, EWG, Diff control, Paddle shift,
  Automatic gearbox (section 3); `egoEnableControl` looked for in a V2 2.162 or newer file.
- `tpsBins` divider 2 assumed for Classic (it is 1) or `warmupTbl` 4 rows assumed (it has 1 row) (section 5).
- The V2 equation with `/ LambdaTrgt` applied to a Classic basic-strategy project (section 7).
- A `.emulog` decoded with a V2 or V3 definition, or assumed to carry the V2 header (section 8).
- Pull-up read as a bool in a V2 file, or `Pulldown 4K7` (4) read as pull-up on in Classic (section 4).
- A rev limit above 12000 rpm entered because the definition allows 18000 (section 9).
- An EMU Black V2 or V3 pin text used on a Classic wiring: `Stepper 1A (1A, G2)` against `HBRIDGE1 A (6A, G2)` (section 4).
