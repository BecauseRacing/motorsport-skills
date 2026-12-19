# EMU Black: sensors (analog side)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Layout of the menu, input codes, pins
- 2. Analog inputs: pull resistors, filter, sampling
- 3. Sensor status and failsafe values
- 4. TPS and PPS
- 5. IAT and CLT
- 6. MAP and BARO
- 7. Pressure sensors
- 8. Temperature sensors
- 9. Other sensors (fuel level, steering offset, EWG position, turboshaft speed, flex fuel input)
- 10. Oxygen sensor hardware setup
- 11. Presets in Sensors.xml
- 12. V2 and Classic differences
- 13. Flaws to look for

Digital side: [inputs-switches.md](inputs-switches.md). Decoding: [trigger.md](trigger.md). Closed-loop lambda:
[lambda.md](lambda.md). Throttle control: [dbw.md](dbw.md). Flex fuel: [fuel.md](fuel.md). ECUMaster's own sensors:
[shared-sensors.md](shared-sensors.md). Pins: [pinouts.md](pinouts.md).

## 1. Layout of the menu, input codes, pins

- Menu `Sensors and inputs`: paramblock `Analog inputs`; groups `Digital inputs`, `Oxygen Sensor`, `TPS, PPS`, `Switches`,
  `IAT, CLT`, `MAP, BARO`, `Pressure`, `Temperature`, `Other sensors`, `VSS and Gearbox`. [menu: Sensors and inputs]
- Analog pins on the black connector: Analog In #1 B31, #2 B4, #3 B17, #4 B30, #5 B35, #6 B37; CLT In B5; TPS In B18; IAT
  In B32; Flex Fuel In B9; sensor ground B29, B38, B39; +5V supply B26, B34. The manual lists "9 inputs, resolution 10Bits"
  (six analog plus CLT, IAT, TPS: derived); logs and tables hold 8 bits. [pdf: pinout-black p1; manual-black p4]
- Input choice drop-downs show the pin: `Analog input 1 (B31)`, `Analog input 2 (B4)`, `Analog input 3 (B17)`, `Analog
  input 4 (B30)`, `Analog input 5 (B35)`, `Analog input 6 (B37)`. Stored codes in `analogInputs`, `analogInputsCAN` and
  most sensor lists: 7, 6, 5, 4, 11, 13 for inputs 1 to 6; `Analog input CAN 1` to `12` are 200 to 211; 0 = `None`. Lists
  that also accept switches (`analogInputsWihtSwitches` for oil pressure, `analogInputsWihtSwitchesRotary` for rotary
  switches) store the analog inputs as 227, 226, 225, 224, 231, 233 (the same inputs plus 220). Decode a raw project value
  with the list of that variable, never with another list. [enum: analogInputs, analogInputsCAN,
  analogInputsWihtSwitches, analogInputsWihtSwitchesRotary]
- List sizes: `analogInputsCAN` 19 entries (None, six pins, CAN 1 to 12), `analogInputs` 7 (None and six pins). Special cases:
  `tpsInputMain` (`TPS` 0), `ppsInputMain` (`Disable` 0, `TPS` 1), `mapAnalogIn` (`Internal MAP analog input` 14),
  `fuelTempInput` (`Flex Fuel sensor` 1), `gearSensorInput` (`CAN` 1). [enum: tpsInputs, ppsInputs, analogInputsMAP,
  analogInputsCANFuelTemp, analogInputsPlusCAN]
- Voltages are stored as one byte with divider 51 (volts = raw / 51, 0 to 5 V, step 19.6 mV); log channels `analogIn1`
  to `analogIn6` use the same scale. Analog CAN channels `CANain1` to `CANain12` are also raw/51; the guide's "1/255 V per
  bit" is wrong by its own example (100 = 1.96 V is 100/51). [def: tpsMin; logdef: analogIn1, CANain1; pdf: guide3 p40]
- Tools / User names (16 characters) names analog inputs, CAN switches and switches in the inputs window and in logs. The
  Inputs assignment window (Tools) shows an input green when used, yellow when unused, red when two functions share it. [pdf:
  guide3 p41, p68]

## 2. Analog inputs: pull resistors, filter, sampling

- Paramblock `Analog inputs` per input N=1..6: `Ain N Pullup / Pulldown` (`anNPullup`) and `Ain N digital filter`
  (`anNDigitalFilter`). [menu: Sensors and inputs/Analog inputs]
- `analogInputPuPd`: 0 `1M Pulldown` (default), 1 `4K7 Pulldown`, 2 `4K7 Pullup`. The definition says max 1 for
  `anNPullup`, but the list has three entries and V2 base maps store 2. The 1M pulldown holds an open input at a stable level;
  4K7 pullup serves NTC/PTC sensors and switches to ground. [enum: analogInputPuPd; def:
  an1Pullup; help: Sensorsandinputs#Analoginputs; maps: Honda_Civic_K20A2]
- `digitalFilter`: 0 `500Hz (no filter)` (default), 1 `50Hz`, 2 `25Hz`, 3 `10Hz`, 4 `5Hz`, 5 `2Hz`, 6 `1Hz`. Any filter adds
  delay that grows as the cutoff falls: use it on slow noisy signals (oil, fuel pressure); never on TPS/PPS or the gear
  position sensor. [enum: digitalFilter; help: Sensorsandinputs#Analoginputs]
- `CLT in. pullup 2K2` (`cltPullup`) and `IAT in. pullup 2K2` (`iatPullup`): bool, default 1 (on). The CLT and IAT inputs
  have a fixed 2.2k pullup that can be switched off to use an external resistor or to share the sensor with the original
  ECU. The other inputs use 4.7k. [def: cltPullup, iatPullup; help: Sensorsandinputs#Analoginputs]
- Inputs measure 0 to 5 V and tolerate up to 20 V. Analog input 4 is logged at 250 Hz (`logFreqMult` 10), the other five
  at 100 Hz (`logFreqMult` 4); V2 logged everything at 25 Hz. The firmware reads all analog
  sensors at 500 Hz. The closed-loop gear cut needs the gear position sensor on analog input 4. [logdef: analogIn4,
  analogIn1; help: Sensorsandinputs#Analoginputs, Sensorsandinputs#VSSandGearbox/Gearpositionsensor; pdf: migration p5]
- Switch use of analog inputs: [inputs-switches.md](inputs-switches.md). Log: `Analog 1` to `6` (V), `CAN Analog 1` to `12`.

## 3. Sensor status and failsafe values

- Every sensor in V3 has a status channel with the shared list `sensorStatus`: 0 `Unassigned`, 1 `OK`, 2 `Short to
  ground`, 3 `Short to 5V`, 4 `CAN-BUS` (value overridden by a user-defined CAN stream). TPS and PPS use `tpsStatus`: the
  same first four plus 4 `Check error`. [logdef: cltSensorStatus, tpsStatusMain; enum: sensorStatus, tpsStatus; pdf:
  migration p11]
- Fault thresholds: for IAT, CLT, pressure and temperature sensors the help gives below 0.1 V or above 4.9 V (one paragraph
  says "0.9V", a typo). Not adjustable; only MAP, TPS, PPS, EWG position, gear sensor and gear lever load cell have `valid
  voltage` parameters. [help: Sensorsandinputs#IATCLT/Failsafe, Sensorsandinputs#Pressure/Parameters;
  menu: Sensors and inputs/Pressure/Parameters]
- Failsafe parameters (display = raw / divider; the Audi A3 map holds the defaults for most):

| Sensor | Variable | Unit | Default |
| --- | --- | --- | --- |
| IAT | `failSafeIATValue` | °C | 25 |
| CLT | `failSafeCLTValue` | °C | 80 |
| MAP | `failSafeMAPValue` | kPa | 100 |
| Oil pressure | `oilPressureFailSafe` | bar, /16 | 0 |
| Fuel pressure | `fuelPressureFailSafe` | bar, /16 | 3 (raw 48) |
| Back pressure | `backPressureFailSafe` | bar, /32 | 1 (raw 32) |
| Diff. pressure | `diffPressureFailSafe` | bar, /8 | 16 (raw 128) |
| Coolant pressure | `coolantPressureFailSafe` | kPa | 100 |
| Crankcase pressure | `crankCasePressureFailSafe` | kPa | 50 |
| AC pressure | `acPressureFailSafe` | kPa | 0 |
| Nitrous pressure | `nitrousPressureFailSafe` | bar | 0 |
| Pre throttle boost | `prethrottleBoostFailSafe` | kPa | 200 |
| Wastegate dome | `wastegateDomePressureFailSafe` | kPa g | 300 |
| Engine oil temp | `oilTempFailSafe` (offset -40) | °C | raw 100 |
| Fuel temp | `fuelTempFailSafe` | °C | 20 |
| Cylinder head temp | `cylHeadTempFailSafe` (both sensors) | °C | 100 |
| AC evap temp | `acEvapTempFailSafe` | °C | 100 |
| Custom temp 1 to 4 | `customTemperatureFailSafe1` to `4` (offset -40) | °C | raw 0 |

  [def: failSafeIATValue, failSafeCLTValue, failSafeMAPValue, oilPressureFailSafe, fuelPressureFailSafe,
  backPressureFailSafe, diffPressureFailSafe, coolantPressureFailSafe, crankCasePressureFailSafe, acPressureFailSafe,
  nitrousPressureFailSafe, prethrottleBoostFailSafe, wastegateDomePressureFailSafe, oilTempFailSafe, fuelTempFailSafe,
  cylHeadTempFailSafe, acEvapTempFailSafe, customTemperatureFailSafe1; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- `oilTempFailSafe` and the custom ones carry `offset="-40"` like the temperature tables, so the shown value is probably raw
  - 40 (oil 60 °C, custom -40 °C by default). Whether the client applies the offset to a variable as to a table is not
  documented: compare one project value with the client display. [def: oilTempFailSafe, oilTempCal]
- IAT and CLT failsafe values are under `Sensors and inputs/IAT, CLT/Failsafe`, MAP's under `MAP, BARO/Parameters`. Sensor
  failure reports to the check engine light are in Engine protection ([protection.md](protection.md)). [menu: Sensors and
  inputs/IAT, CLT/Failsafe]

## 4. TPS and PPS

- Paramblock `TPS` (`Sensors and inputs/TPS, PPS/TPS`): `Main signal input` (`tpsInputMain`), `TPS rate update interval`
  (`dtpsIntervalBase`), `TPS rate input filter` (`dtpsFilter`), `Use DBW target for tps rate calc.` (`dtpsUseDBWTarget`),
  `Voltage for 0%` (`tpsMin`), `Voltage for 100%` (`tpsMax`), `Main valid voltage min`/`max` (`tpsMainFailSafeMin`/`Max`),
  `Check signal input` (`tpsInputCheck`), `Check valid voltage min`/`max` (`tpsCheckFailSafeMin`/`Max`), `Error tolerance`
  (`tpsCheckMaxError`). [menu: Sensors and inputs/TPS, PPS/TPS]
- Voltages are raw / 51. Defaults: `tpsMin` raw 5 (0.10 V), `tpsMax` 250 (4.90 V), main valid 6 / 248, check valid 10 / 245,
  tolerance 25 (0.49 V). Audi A3 map: `tpsMin` 26 (0.51 V), `tpsMax` 232 (4.55 V), input `Analog input 2 (B4)`, no check
  input. `tpsInputMain` offers `TPS` (0, pin B18) and the six pins only; `tpsInputCheck` is `None` plus six pins. [def: tpsMin,
  tpsMax, tpsMainFailSafeMin, tpsCheckMaxError; enum: tpsInputs, analogInputs; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- `dtpsIntervalBase` list: 20 `10 ms`, 30 `15 ms`, 40 `20 ms` (Audi) ... 200 `100 ms`, default 20. A longer interval smooths
  `TPS Rate` (%/s, positive on opening) and slows acceleration enrichment; `dtpsFilter` 0..100 %, default 0; the help suggests
  10 to 20 ms and then the filter. `dtpsUseDBWTarget` takes the rate from the throttle target: faster, wrong when the plate
  does not reach the target. [enum: dtpsIntervalBase; def: dtpsFilter; help: Sensorsandinputs#TPSPPS/TPS; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- Paramblock `PPS`: `PPS function` (`ppsFunction`): 0 `TPS   (mechanical throttle)` (extra spaces are in the list), 1 `Pedal
  (electronic throttle)`; with 0 the other PPS parameters are disabled and PPS equals TPS. Then `ppsInputMain` (list
  `ppsInputs`: `Disable` 0, `TPS` 1, six pins, CAN 1 to 12), `ppsMin`/`ppsMax` (defaults 5 / 250), valid and check parameters as
  TPS (main 5 / 248, check 5 / 248, tolerance 25). `TPS` as pedal input lets the dedicated TPS pin serve as pedal without
  rewiring: the Audi map has `ppsFunction` 1, `ppsInputMain` 1, `ppsMin` 37 (0.73 V), `ppsMax` 219 (4.29 V). [menu: Sensors and
  inputs/TPS, PPS/PPS; enum: ppsFunction; pdf: migration p7; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- Check sensor tables `TPS check voltage vs throtlte pos.` (`tpsPlausibilityTable`) and `PPS check voltage vs pedal pos.`
  (`ppsPlausibilityTable`): 8 points, X = TPS or PPS % (0, 14.3, 28.6, 42.9, 57.1, 71.4, 85.7, 100), value = expected check
  voltage (raw/51; default 0.20, 0.86, 1.51, 2.18, 2.82, 3.49, 4.14, 4.80 V). A difference above `Error tolerance` raises
  `Check error` and the throttle supply is switched off. Fill from a log of a slow sweep. [def: tpsPlausibilityTable,
  tpsPlausibilityBins; help: Sensorsandinputs#TPSPPS]
- Log: `TPS` (/10 %), `PPS`, `TPS voltage`, `PPS Voltage`, `TPS check error`, `PPS check error`, `TPS main status`, `TPS check status`,
  `PPS main status`, `PPS check status`. `Short to ground` = below valid minimum or missing +5 V; `Short to 5V` = above valid
  maximum or missing sensor ground. Any TPS error puts the throttle in fail-safe (power cut, limp-home position). [logdef: TPS,
  tpsVoltage, tpsStatusMain; help: Sensorsandinputs#TPSPPS/TPS]
- For the first DBW calibration leave the check inputs at `None`: a check error stops the DBW tuner ([dbw.md](dbw.md)). [pdf:
  migration p7]

## 5. IAT and CLT

- Group `IAT, CLT`: wizards `IAT sensor wizard` and `CLT sensor wizard`, paramblock `Failsafe`, tables `IAT calibration`
  (`iatTbl`) and `CLT calibration` (`cltTbl`). [menu: Sensors and inputs/IAT, CLT]
- Both tables are 14 points, 1 row, X = sensor voltage in volts (raw/51), value = temperature in °C. `iatTbl` is a signed
  byte (-40..127); `cltTbl` a signed word (-40..250). Defaults: IAT X bins 0.22, 0.29, 0.45, 0.61, 0.76, 1.08, 1.39, 2.02,
  2.65, 3.27, 3.90, 4.22, 4.53, 4.76 V giving 125, 112, 94, 82, 73, 59, 49, 33, 20, 7, -6, -14, -26, -39 °C; CLT X bins
  0.10 to 4.76 V giving 163 down to -39 °C. Low voltage is hot (NTC with pullup to 5 V); the wizard optimises the bins.
  [def: iatTbl, cltTbl, voltage5VIATBin, voltage5VCLTBin]
- Wizard: three known resistance and temperature points (presets fill them); `Rx` is the pullup used in the calculation (2200
  ohm default, change it for an external pullup); a second screen sets the temperature and voltage range. If the range does not
  fit 0 to 5 V, change the pullup. It writes only the table and does not remember the sensor; the definition still carries
  `iatSensorType`, `cltSensorType` and structs `iatSensorCal`, `cltSensorCal` (index, `tempBin1`..`3`, `rValue1`..`3`): whether the
  wizard fills them is not documented. [help: Sensorsandinputs#IATCLT/IATsensorwizard; pdf: guide3 p30; def: struct
  eTmpSensorCal]
- Logs: `CLT`, `IAT`, `CLT Voltage`, `IAT Voltage`, `CLT status`, `IAT status`. `Use EGT 1 as CLT sensor` (`useEGT1asCLT`) lets a
  type K thermocouple act as CLT on air-cooled engines. [logdef: CLT, cltVoltage, cltSensorStatus; help:
  Sensorsandinputs#Temperature/Standardsensors]

## 6. MAP and BARO

- Paramblock `Parameters` (`MAP, BARO Parameters`): `Use built in MAP` (`useBuiltInMap`, default on), `Built in MAP offset`
  (`builtInMAPOffset`, kPa, -16..16, default 0), `MAP analog input` (`mapAnalogIn`, default 14 = `Internal MAP analog
  input`), `Valid voltage min` (`mapValidVoltageMin`, raw 3 = 0.06 V), `Valid voltage max` (`mapValidVoltageMax`, raw 252 =
  4.94 V), `MAP failsafe value`, `Digital filter` (`mapDigitalFilter`), `BARO sensor` (`baroOption`), `BARO analog input`
  (`baroAnalogInput`). Rules: the offset is enabled only with the built-in sensor, the analog input only without it, the BARO
  input only when `baroOption` is 2. [menu: Sensors and inputs/MAP, BARO/Parameters; def: useBuiltInMap,
  mapValidVoltageMin]
- Built-in sensor: 400 kPa range (the hardware manual says "4-bar"), up to +/- 5 kPa offset error: set `Built in MAP offset`
  against the real atmospheric pressure. Plug-in computers without a built-in MAP use `Internal MAP analog input`. [help:
  Sensorsandinputs#MAPBARO, Sensorsandinputs#MAPBARO/Parameters; pdf: manual-black p3]
- `mapDigitalFilter` (list): 0 `0 ms`, 1 `2 ms`, 2 `4 ms`, 3 `8 ms`, 4 `16 ms` (Audi A3 map 4). The sensor is sampled 2000
  times per second and the filter averages over this time; V2 had a strength table by RPM instead (section 12).
  [enum: mapDigitalFilter; help: Sensorsandinputs#MAPBARO/Parameters; maps:
  AUDIA3_R32_BUB_FW_3_057_V1]
- `baroOption` (list): 0 `Do not use`, 1 `Use internal MAP as BARO`, 2 `Use external BARO sensor`; default 0. There is no internal baro sensor:
  option 1 uses the internal MAP as baro (Alpha-N). [enum: baroOption; help:
  Sensorsandinputs#MAPBARO]
- Calibration tables are two points (0 V and 5 V). `MAP calibration` (`mapSensorCal`): word, divider 16, kPa; default raw
  0x36 and 0x1A04 = 3.4 kPa at 0 V and 416.3 kPa at 5 V (hex data in the project, as in the Audi map). `BARO calibration`
  (`baroSensorCal`): byte, kPa; the Audi map holds 0x36 and 0xFF = 54 and 255 kPa (the definition's default text
  `36 1A04` for this byte table does not fit a byte). Both apply to an external sensor only. [def: mapSensorCal, baroSensorCal, map5VBins,
  baro5VBins; maps: AUDIA3_R32_BUB_FW_3_057_V1; help: Sensorsandinputs#MAPBARO/MAPcalibration]
- MAP and BARO are absolute kPa; V3 boost strategies work on boost (relative), V2 ran on MAP. [logdef: MAP, Baro; pdf: migration
  p10]
- Log: `MAP`, `MAP status`, `MAP rate` (kPa/s, used for acceleration enrichment), `BARO`, `BARO status`, `Internal MAP
  voltage`. [logdef: mapSensorRate, internalMapVoltage; help: Sensorsandinputs#MAPBARO]

## 7. Pressure sensors

Voltage sensors only. Each has an input parameter, a failsafe parameter (section 3) and a two-point table (X = voltage,
value = pressure). `Unassigned` when no input, `CAN-BUS` when a user CAN stream supplies it. [help: Sensorsandinputs#Pressure]

| Sensor | Input variable | Table | Value scale | Input list |
| --- | --- | --- | --- | --- |
| Engine oil | `oilPressureInput` | `oilPressureCal` | bar /16 | `analogInputsWihtSwitches` |
| Fuel | `fuelPressureInput` | `fuelPressureCal` | bar /16 | `analogInputsCAN` |
| Back | `backpressureInput` | `backPressureCal` | bar /32 | `analogInputsCAN` |
| Differential | `diffPressureInput` | `diffPressureCal` | bar /8 | `analogInputsCAN` |
| Coolant | `coolantPressureInput` | `coolantPressureCal` | kPa | `analogInputsCAN` |
| Crankcase | `crankCasePressureInput` | `crankCasePressureCal` | kPa | `analogInputsCAN` |
| AC | `acPressure` | `acPressureCal` | kPa, word | `analogInputsCAN` |
| Pre throttle boost | `prethrottleBoostInput` | `preThrottleBoostCal` | kPa, word | `analogInputsCAN` |
| Wastegate dome | `wastegateDomePressureInput` | `wastegateDomePressureCal` | kPa, word | `analogInputsCAN` |
| Nitrous | `nitrousPressureInput` | `nitrousPressureCal` | bar | `analogInputsCAN` |

[menu: Sensors and inputs/Pressure]

- Default points (X volts, raw/51): all X = 0.51 and 4.51 V (hex 1A, E6) except nitrous 0.49 and 4.49 V and wastegate dome 0 and
  5 V. Default values: oil 0 and 10 bar, fuel 0 and 7, back 0 and 4, coolant 0 and 160 kPa, crankcase 26 and 90 kPa, diff 3.25
  and 11.25 bar, nitrous 0 and 138 bar, pre-throttle 0 and 128 kPa, wastegate dome 32 and 800 kPa, AC 105 and 3300 kPa.
  [def: oilPressureCal, nitrousPressureCal, wastegateDomePressureCal, acPressureCal;
  maps: AUDIA3_R32_BUB_FW_3_057_V1]
- Basis: log units are `bar` (oil, fuel, back, diff, nitrous; gauge or absolute not documented, test with the engine stopped),
  `kPa g` (pre-throttle boost, wastegate dome, effective fuel pressure), `kPa` (coolant, crankcase, AC). [logdef: oilPressure,
  preThrottleBoostPressure, acPressure]
- `Sensor wizard`: two voltage and pressure (bar) pairs or a preset, plus the `Sensor cal. table` to fill; it stores only the
  table. [help: Sensorsandinputs#Pressure/Sensorwizard]
- `AC pressure sensor input` must be `None` when the vehicle CAN stream (VW including DSG, EVO, Porsche 977) supplies AC
  pressure. Oil pressure input also accepts switches (a pressure switch to ground). [help: Sensorsandinputs#Pressure/Parameters]
- Consumers: [fuel.md](fuel.md), [protection.md](protection.md), [boost.md](boost.md), [nitrous.md](nitrous.md). Log: a value and a
  status channel per sensor (`Engine oil pressure`, `Fuel pressure`, `Differential oil pressure`, `Nitrous pressure`, ...).
  [logdef: oilPressure, fuelPressure, diffOilPressure, nitrousPressure]

## 8. Temperature sensors

- Standard sensors have their own table: `Engine oil temp. cal.` (`oilTempCal`), `Fuel temp cal.` (`fuelTemperatureCal`), `AC
  evap temp cal.` (`acEvapCal`), `Cylinder head temp. cal.` (`cylinderHeadTempCal`). Four custom tables `Custom temp. cal 1` to
  `4` (`customTemp1Cal` to `4`); each slot takes one type through `Custom temp. N` (`customTemperatureN`): 0 `Disable`, 1
  `Ambient temperature`, 2 `Pre IC temperature`, 3 `Post IC temperature`, 4 `Power steering temperature`, 5 `Differential oil
  temperature`, 6 `Brake fluid temperature`, 7 `Gearbox oil temperature`: at most four active. [menu: Sensors and
  inputs/Temperature; enum: customTemperatureSensor; help: Sensorsandinputs#Temperature]
- Inputs: `Engine oil temperature sensor input` (`oilTempInput`), `Fuel temperature sensor input` (`fuelTempInput`, also
  `Flex Fuel sensor` = 1), `Cylinder head 1 sensor input`/`2` (`cylHeadTempInput1`/`2`), `AC evap temp. sensor input`
  (`acEvapTemp`), `Custom temp. N input`. All use `analogInputsCAN` except fuel temperature. [menu: Sensors and
  inputs/Temperature; enum: analogInputsCANFuelTemp]
- Tables: 10 points, X sensor voltage (default 0.10, 0.63, 1.18, 1.71, 2.24, 2.76, 3.29, 3.84, 4.37, 4.90 V), value °C. `oilTempCal`
  and `customTemp1Cal` to `4Cal` are unsigned bytes with `offset="-40"` (displayed = raw - 40; the Audi oil table starts -40,
  -31, -21, -12, -3, 7, 16, 25, 35, 44 °C); `fuelTemperatureCal` and `acEvapCal` are signed bytes; `cylinderHeadTempCal` is
  unsigned with offset 0 (no values below 0 °C). [def: oilTempCal, customTemp1Cal, fuelTemperatureCal, cylinderHeadTempCal;
  maps: AUDIA3_R32_BUB_FW_3_057_V1]
- `Temperature/Sensor wizard`: as IAT/CLT, with a `Sensor cal. table` field. Resistive sensors need a pullup to +5 V: the 4K7
  analog pullup (section 2) or an external resistor. [help: Sensorsandinputs#Temperature/Sensorwizard]
- EGT inputs (`EGT 1`, `EGT 2`) have no settings here. The ECUMaster oil temperature sensor has a preset (section 11). [logdef:
  Egt1]
- Log: value and `... status` per sensor. All temperature log channels except cylinder head, fuel and AC evap carry
  `offset="-40"` in the log definition. [logdef: oilTemperature,
  ambientTemperature, preICTemperature, cylHeadTemp1]
- The help item `Temperature/Parameters` lists older per-sensor names (differential oil, pre IC, power steering inputs); in 3_061
  they are custom slots. [help: Sensorsandinputs#Temperature/Parameters]

## 9. Other sensors

- `Other sensors/Parameters`: `Fuel level sensor input` (`fuelLevel`), `Fuel level filter update rate`
  (`fuelLevelFilterUpdateRate`, divider 2, s, default raw 64 = 32 s), `Steering wheel ofset` (`steeringWheelSensorOffset`,
  -125..125; vendor spelling). Table `Fuel level cal.` (`fuelLevelCal`): 10 points, X volts, value % (default 0, 7, 13, 20, 27, 33,
  40, 47, 53, 60). While running the shown level moves at most 0.25 % per update toward the reading; stopped, the table value is
  shown unfiltered. Resistive senders need a 100 to 200 ohm pullup, not the 4K7 option. [menu: Sensors and inputs/Other sensors;
  def: fuelLevelFilterUpdateRate, fuelLevelCal; help: Sensorsandinputs#Othersensors/Parameters]
- `EWG position sensor`: `Signal input` (`ewgInputMain`), `Voltage for 0% (open)` (`ewgMin`, default raw 10), `Voltage for 100%
  (closed)` (`ewgMax`, 240), `Valid voltage min`/`max` (`ewgMainFailSafeMin` 10 / `Max` 245). 0 % is fully open (minimum boost). A
  status other than `OK` disables the EWG control signal (HBRIDGE 2). Log `EWG position`, `EWG pos sensor status`. Strategy:
  [boost.md](boost.md). [def: ewgMin; logdef: ewgPosition; help: Sensorsandinputs#Othersensors/EWGpositionsensor]
- `Turboshaft speed`: `Sensor input` (`turboShaftSensorInput`: 0 `Disabled`, 1 `VSS input`, 2 `CAM2 input`), `Num blades` (2..64,
  default 14), `Sensor frequency divier` (2..32, default 8: the sensor conditioner's divider), `Signal edge` (`Falling`/`Rising`).
  Result in `Turboshaft speed` (kRPM, /100); the input is then taken from VSS or CAM 2. [def:
  turboShaftSensorInput; enum: turboshaftSensorInput, signalEdge; logdef: turboShaftSpeed; help:
  Sensorsandinputs#Othersensors/Turboshaftspeed]
- Flex fuel input (pin B9): fixed 10k pullup to +5 V; `FF input state` is 1 open, 0 grounded. It can be a user switch source, an
  axle speed source or the fuel temperature source. Frequency to ethanol (`flexFuelSensorCal`, X 50..150 Hz, 6 points) and the
  strategy: [fuel.md](fuel.md). [help: Sensorsandinputs#Switches/Userswitches; def: flexFuelSensorCal]
- Brake, clutch, gear position, gear lever, paddles: [inputs-switches.md](inputs-switches.md).

## 10. Oxygen sensor hardware setup

Closed-loop trim and lambda target: [lambda.md](lambda.md). Only the sensor and its controller here.

- Paramblock `Oxygen Sensor/Parameters`: `Sensor type` (`oxygenSensorType`), `Fuel type (for AFR)` (`wboFuelType`), `Use WBO
  Heater for NBO sensor`, `Heater mode`, `AFR at 0V`, `AFR at 5V`, `Ext. controller input`, `Lambda 2 enable`, `Lambda 2 AFR at
  0V`, `Lambda 2 AFR at 5V`, `Lambda 2 controller input`. [menu: Sensors and inputs/Oxygen Sensor/Parameters]
- `oxygenSensorType` (value = text): 0 `Narrow band` (default), 1 `Wide band (LSU 4.2)`, 2 `Wide band (LSU 4.9)` (Audi map), 3
  `External controller`, 4 `ECUMASTER LAMBDA to CAN (id 0x664)`, 6 `ECUMASTER LAMBDA to CAN (id 0x644)`, 5 `Haltech Lambda
  controller (id 0x2B1)`, 7 `User defined CAN` (a lambda value of 0 means not valid and the short-term trim stops). [enum:
  oxygenSensorType; help: Sensorsandinputs#OxygenSensor/Parameters; maps: AUDIA3_R32_BUB_FW_3_057_V1]
- Menu rules: `Use WBO Heater for NBO sensor` only for type 0 (heater powered after Cranking); `Heater mode` only
  for types 1 and 2; `AFR at 0V`, `AFR at 5V`, `Ext. controller input` only for type 3. [menu: Sensors and inputs/Oxygen
  Sensor/Parameters]
- `Heater mode` (`wboHeaterModer`): 0 `Conservative heat up`, 1 `Fast heat up` (fastest heating within the maker's temperature
  rise), 2 `Always active (may short sensor life)` (heats from power-on, also with the engine stopped). [enum: wboHeaterModer;
  help: Sensorsandinputs#OxygenSensor/Parameters]
- `Fuel type (for AFR)` (`fuelType`; stored value then text): 3763 `Gasoline`, 1638 `Methanol`, 2304 `Ethanol`, 3968 `LPG`, 4403
  `CNG`, 3738 `Diesel`, blends `Gasoline + 10%` to `+ 40% Methanol` (3550, 3338, 3125, 2913) and `Gasoline + 10%` to `+ 85%
  Ethanol` (3617, 3471, 3325, 3179, 3033, 2889, 2741, 2596, 2523). It sets only the AFR display; the ECU works in lambda. [enum:
  fuelType; help: Sensorsandinputs#OxygenSensor/Parameters]
- External analog controller (type 3): `wboAFRAt0V`/`wboAFRAt5V` (divider 8, AFR; defaults 10.0 and 20.0); extrapolate to 0 and 5 V
  when the controller spans 0.5 to 4.5 V. [def: wboAFRAt0V; help:
  Sensorsandinputs#OxygenSensor/Parameters]
- Lambda 2 (`wbo2Enable`, list `lambda2Source`): 0 `Disable`, 1 `Analog input`, 2 `ECUMASTER LAMBDA to CAN (id 0x664)`, 4
  `ECUMASTER LAMBDA to CAN (id 0x644)`, 3 `Haltech Lambda controller (id 0x2B1)`, 5 `User defined CAN`. The help prints the
  primary type list for it; the definition list is the one the client shows. Log `Lambda 2`, `AFR 2`. [enum: lambda2Source;
  help: Sensorsandinputs#OxygenSensor/Parameters]
- Built-in controller: Bosch LSU 4.9 or 4.2. Pins: WBO Vs B6, Ip B19, Rcal B22, VGND B33, heater G19. The trim resistor in the
  sensor connector carries the factory calibration. LSU 4.9 on a board older than
  revision "O" needs 150 kOhm between WBO Vs and +5 V; revision in Help / About. Sensor limits: 930 °C continuous, 1030 °C short
  term; Launch Control and ALS shorten life. [pdf: pinout-black p1; manual-black p8; help: Sensorsandinputs#OxygenSensor]
- `Calibrate WBO circuit` (Tools): sensor unplugged, runs by itself, improves readings near lambda 1 (advised for boards older
  than "O"); `Sensor type` must be an LSU first. The value (`WBO cal` in Tools / Logbook) is independent of project and
  firmware, so a copied project does not carry it. Log `WBO is calibrating`. [pdf: guide3 p45, p70; migration p12; logdef:
  wboCalibration]
- Log (group WBO): `Lambda 1` (/1024), `Lambda is valid` (No while heating or damaged), `AFR` (/10), `WBO IP ADC`, `WBO RI`, `WBO
  VS` (V), `WBO Heater DC` (%), `WBO IP Meas.` (mA, /1024), `WBO sensor temperature` (°C, /4, from Nernst cell resistance; 0 =
  not heated or faulty, lowest shown about 620). [logdef: wboLambda, wboAFR, riADC, wboRI, wboHeaterDC, wboVS, wboIPMeas,
  wboTemperature, lambdaIsValid; help: Sensorsandinputs#OxygenSensor]
- Hidden in 3_061 (commented out of `<configuration>`, variables and help remain): controller PID `wboHeaterKP/KI/KD`,
  `wboPumpKP/KI/KD` (divider 1024; defaults 2048, 3000, 0 and 200, 25000, 0) and the `WBO Lambda table` (`wboIPNormTable`: 20
  points of IP in mA /1024, X `wboLambdaTable` = raw/128 from 0.477 to 1.891, value 0 at lambda 1.0). The help labels its X axis
  "IP Normalized [mA]", the definition has lambda on X. `Use table` (`wboUseTable`) is in the help only. [def: wboHeaterKP,
  wboIPNormTable, wboLambdaTable; menu: Sensors and inputs/Oxygen Sensor; help: Sensorsandinputs#OxygenSensor/OxygenSensorPID]

## 11. Presets in Sensors.xml

- `XML/Sensors.xml` feeds the wizards (it also holds injector and coil presets: [fuel.md](fuel.md), [ignition.md](ignition.md)).
  Temperature presets are three temperature (°C) and resistance (ohm) points. Names: `Bosch NTC M12-L 0280130039`, `Bosch NTC
  M12-H 0281002170`, `Bosch NTC M12   0280130026`, `GM 25036292`, `GM DAEWOO`, `Toyota 1JZ-GTE`, `VW Beetle CLT Sensor`,
  `Magneti Marelli ATS04/WTS04`, `Honda OBD1 IAT,ECT`, `Bosch NTC 25036751`, `CLT Mini Cooper R53 `, `Ecumaster oil temp`, `Bosch 0
  261 230 340 oil temp./pres.`, Syltech `MSTS-2P-EAT-SS-G25`, `MSCS-4P-A05-N8`, `MSTS-2P-CST-SS-E20`, `MSTS-2P-M14-AL-G15`,
  `MSTS-2P-LAT-SS-G15`, `MSCS-4P-G10-N8`. Examples: `Bosch NTC M12-L 0280130039` 45313 ohm at -40 °C, 5896 at 0, 187 at 100;
  `Ecumaster oil temp` 3985 ohm at 0 °C, 501 at 51, 100 at 106. [client: XML/Sensors.xml]
- Pressure presets (two points; voltage in 1/256 V and pressure in 1/256 bar, derived from 128 = 0.5 V, 1152 = 4.5 V, 1792 = 7,
  2560 = 10): `ECM/WHP 7 BAR Fuel pressure` (0 to 7 bar over 0.5 to 4.5 V), `ECM/WHP 10 BAR Oil pressure` (0 to 10),
  `Bosch 0 261 230 340 oil temp./pres.` (0 to 10), `MINI COOPER R53 AC pressure` (raw 276 and 8422, unit not stated). The
  default oil table matches the 10 bar preset. No MAP-400 or 5 Bar preset exists on the Black: enter their points by hand
  ([shared-sensors.md](shared-sensors.md)). [client: XML/Sensors.xml; def: oilPressureCal]

## 12. V2 and Classic differences

- Menu: V2 `Sensors setup` holds `Analog inputs`, `Momentary switch`, `MUX Switch`, `Oxygen Sensor`, `TPS` and groups `IAT, CLT`,
  `MAP, BARO`, `Pressure`, `Temperature`, `Other sensors`, `VSS and Gearbox`; primary and CAM electrical settings are under
  Ignition/Triggers. Failsafe values are under `Engine protection/Failsafe` (MAP, CLT, IAT). Classic `Sensors setup` is flat
  (`CLT, IAT input`, `MAP Sensor`, `TPS`, `Oxygen Sensor`, `VSS and gearbox`, `Failsafe`, `FPRD Failsafe`, `Extra sensors`,
  `Analog inputs`, `MUX Switch`, `Momentary switch`). [menu2: Sensors setup; menu2: Engine protection/Failsafe; menu1: Sensors
  setup]
- Analog inputs: V2 `Ain#N Pullup 4K7` (`anNPullup`) has the V3 list (`1M Pulldown`, `4K7 Pulldown`, `4K7 Pullup`) and no filter.
  Classic has no pull setting; `AIN#1` to `4` have unit, ratio, offset, min, max (displayed = voltage x ratio + offset), and
  only four analog inputs (B20, B3, B11, B19). [def2: an1Pullup; help1: sensorssetup_analogInputs.html; enum1: analogInputs]
- Failsafe: no status channels; only `failSafeMAPValue`, `failSafeCLTValue`, `failSafeIATValue` (defaults 100, 80, 25;
  CLT range -30..120 °C). None for pressure or temperature sensors. [def2: failSafeCLTValue; def1: failSafeCLTValue; help2:
  sensorssetup_Failsafe.html]
- TPS: `TPS min voltage`/`max voltage` (`tpsMin` 10, `tpsMax` 240 raw), `TPS value under min voltage`/`over max voltage`
  (divider 2, % ; defaults 0 and 100 %), `Update interval` (`dtpsInterval`, divider 2, default raw 50 = 25 ms, raw 10..240 =
  5..120 ms). V2 adds `Enable virtual TPS` and `Idle enable when`. No PPS block or check sensor in Sensors: pedal inputs are in
  DBW ([dbw.md](dbw.md)). [def2: tpsMin,
  tpsValueOverMax, dtpsInterval, enableVirtualTPS; def1: dtpsInterval; pdf: migration p7]
- IAT, CLT: V2 and Classic tables have 20 points (shared bins `voltage5VTempBins`, defaults starting 127, 127, 125) against 14 in
  V3. The V2 help names B21 and B4 as dedicated inputs, which disagrees with the Black pinout (IAT B32, CLT B5). Classic has
  `CLT sensor input`/`IAT sensor input` (`Use default input` or analog 1 to 4); the V2 menu has no such choice. [def2: iatTbl;
  def1: cltAlternativeInput; help2: sensorssetup_CLTIATinput.html; pdf: pinout-black p1]
- MAP: V2 `Use cal. table for built in MAP`, `Enable digital filter` (bool) and table `MAP filter power` (`mapSensorFilterStrength`,
  12 RPM points, 0..30, 0 = none); 4-point MAP and BARO tables; no valid-voltage parameters; baro `Do not use` means 100 kPa.
  Classic: `MAP Range` (kPa), `MAP Offset`, `Use table`, `Built in BARO offset` (the Classic MAP help says a baro sensor is built
  in), `Digital filter power` and `Digital filter mode` (0..3; mode 0 is 1.066 compatibility). V3 replaces all with the
  `mapDigitalFilter` list. [def2: mapSensorCal, mapSensorFilterStrength; def1: mapRange, mapSensorFilterMode; help2:
  sensorssetup_MAPBAROParameters.html; help1: sensorssetup_MAPSensor.html]
- Pressure: V2 has seven inputs (AC, back, coolant, crankcase, diff, fuel, oil), `Fuel pressure filter power` and `Oil pressure
  filter power` (0..31), `Oil pressure switch`; no nitrous, pre-throttle or wastegate dome. Classic: oil, fuel, AC with 16-point
  tables. V2 `crankCasePressureCal` is bar /8 (V3 kPa); V2 `fuelLevelFilterUpdateRate` default raw 2 (V3 64).
  [def2: oilPressureFilter, crankCasePressureCal, fuelLevelFilterUpdateRate; def1: oilPressureCal; def: crankCasePressureCal]
- Temperature: V2 has dedicated inputs for AC evap, differential oil, fuel, gearbox oil, pre IC, power steering, engine oil (16-point
  tables), no cylinder head, ambient, post IC, brake fluid or custom slots. Classic: oil, gearbox oil, AC evap. V2 `fuelTempInput`
  code 0 is `Flex Fuel sensor` (V3: code 1, 0 = `None`): never copy raw input codes between versions. [def2: fuelTempInput,
  diffOilTempCal; def1: gearBoxOilTempInput; enum2: analogInputsCANFuelTemp]
- Oxygen sensor: V2 `oxygenSensorType` equals V3 for 0 to 6 with no 7 `User defined CAN`; V2 Lambda 2 has no user CAN option and
  is for logging only; the V2 menu has no PID or `Rcal`. Classic: 0 `Narrow band`, 1 `Wide band (LSU 4.2)`, 2 `External
  controller` (no LSU 4.9); menu has `Heater Kp`/`Ki`/`Kd`, integral limits, `Pump ...`, `Rcal` (`wboRcal`, default raw 200 = 100
  ohm; the help says 30 to 300 ohm, measured on sensor terminals 2 and 6), `Enable when no RPM`, `Enable Lambda filter`. `Enable
  when no RPM` corresponds to V3 `Always active`. [enum2: oxygenSensorType, lambda2Source; def1: wboRcal, wboHeaterKp; help1:
  sensorssetup_OxygenSensor.html; help2: sensorssetup_OxygenSensor.html]
- V2 logs every channel at 25 Hz. [pdf: migration p5]

## 13. Flaws to look for

- Switch to ground on an analog input with `anNPullup` = `1M Pulldown`: the input never goes low enough; needs `4K7 Pullup`.
  [enum: analogInputPuPd]
- `anNDigitalFilter` above 0 on the TPS, PPS or gear sensor input: delay inside DBW or gear cut. Gear sensor for the closed-loop
  gear cut not on analog input 4 (code 4): logged at 100 Hz, not 250 Hz. [help: Sensorsandinputs#Analoginputs]
- `tpsMin` below `tpsMainFailSafeMin` (same for PPS): closed throttle reports `Short to ground`; compare `TPS voltage` at rest.
  Check input with the default plausibility table on another sensor type: constant `Check error`, throttle cut. [def: tpsMin,
  tpsPlausibilityTable]
- External MAP (`useBuiltInMap` off) with the default table (3.4 to 416 kPa over 0 to 5 V), or `mapAnalogIn` still 14; an offset
  used to hide a wrong table. `baroOption` 2 with `baroAnalogInput` `None`, or `Do not use` with Alpha-N. [def: mapSensorCal;
  enum: baroOption]
- Failsafe values that hide faults: CLT 80 °C default masks an open CLT; oil pressure failsafe 0 bar. A status other than `OK`
  is the first thing to check in a log. [def: failSafeCLTValue, oilPressureFailSafe]
- `Lambda is valid` = No with an LSU: still heating, no sensor, or an LSU 4.9 on a board older than "O" without the 150 kOhm
  resistor (reads wrong near lambda 1). `Narrow band` with closed-loop lambda gives only rich or lean. [help:
  Sensorsandinputs#OxygenSensor]

