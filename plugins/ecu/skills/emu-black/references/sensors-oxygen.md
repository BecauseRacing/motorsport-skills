# EMU Black: sensors, oxygen sensor hardware setup

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [sensors.md](sensors.md); the sections below were moved here unchanged.

## 1. Oxygen sensor hardware setup

Closed-loop trim and lambda target: [lambda.md](lambda.md). This section covers only the sensor and its controller.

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
- `Heater mode` (`wboHeaterMode`, list `wboHeaterModer`): 0 `Conservative heat up`, 1 `Fast heat up` (fastest heating within the maker's temperature
  rise), 2 `Always active (may short sensor life)` (heats from power-on, also with the engine stopped). [enum: wboHeaterModer;
  help: Sensorsandinputs#OxygenSensor/Parameters]
- `Fuel type (for AFR)` (`wboFuelType`, list `fuelType`, default 3763): 3763 `Gasoline`, 1638 `Methanol`, 2304 `Ethanol`, 3968 `LPG`, 4403
  `CNG`, 3738 `Diesel`, blends `Gasoline + 10%` to `+ 40% Methanol` (3550, 3338, 3125, 2913) and `Gasoline + 10%` to `+ 85%
  Ethanol` (3617, 3471, 3325, 3179, 3033, 2889, 2741, 2596, 2523). It sets only the AFR display; the ECU works in lambda. [enum:
  fuelType; help: Sensorsandinputs#OxygenSensor/Parameters]
- External analog controller (type 3): `wboAFRAt0V`/`wboAFRAt5V` (divider 8, AFR; defaults 10.0 and 20.0); extrapolate to 0 and 5 V
  when the controller spans 0.5 to 4.5 V. [def: wboAFRAt0V; help: Sensorsandinputs#OxygenSensor/Parameters]
- Lambda 2 (`wbo2Enable`, list `lambda2Source`): 0 `Disable`, 1 `Analog input`, 2 `ECUMASTER LAMBDA to CAN (id 0x664)`, 4
  `ECUMASTER LAMBDA to CAN (id 0x644)`, 3 `Haltech Lambda controller (id 0x2B1)`, 5 `User defined CAN`. The help prints the
  primary type list for it; the definition list is the one the client shows. Log `Lambda 2`, `AFR 2`. [enum: lambda2Source;
  help: Sensorsandinputs#OxygenSensor/Parameters]
- Built-in controller: Bosch LSU 4.9 or 4.2. Pins: WBO Vs B6, Ip B19, Rcal B22, VGND B33, heater G19. The trim resistor in the
  sensor connector carries the factory calibration. LSU 4.9 on a board older than revision "O" needs 150 kOhm between WBO Vs and +5 V; the revision shows in Help / About. Sensor limits: 930 °C continuous, 1030 °C short
  term; Launch Control and ALS shorten sensor life. [pdf: pinout-black p1; manual-black p8; help: Sensorsandinputs#OxygenSensor]
- `Calibrate WBO circuit` (Tools): run with the sensor unplugged; it runs by itself and improves readings near lambda 1 (advised for boards older
  than "O"); `Sensor type` must be an LSU first. The value (`WBO cal` in Tools / Logbook) is independent of project and
  firmware, so a copied project does not carry it. Log `WBO is calibrating`. [pdf: guide3 p45, p70; migration p12; logdef:
  wboCalibration]
- Log (group WBO): `Lambda 1` (/1024), `Lambda is valid` (No while heating or damaged), `AFR` (/10), `WBO IP ADC`, `WBO RI`, `WBO
  VS` (V), `WBO Heater DC` (%), `WBO IP Meas.` (mA, /1024), `WBO sensor temperature` (°C, /4, from Nernst cell resistance; 0 =
  not heated or faulty, lowest shown about 620). [logdef: wboLambda, wboAFR, riADC, wboRI, wboHeaterDC, wboVS, wboIPMeas,
  wboTemperature, lambdaIsValid; help: Sensorsandinputs#OxygenSensor]
- Hidden in 3_061 (commented out of `<configuration>`, variables and help remain): controller PID `wboHeaterKP/KI/KD`,
  `wboPumpKP/KI/KD` (divider 1024) and the `WBO Lambda table` (`wboIPNormTable`: 20 points of IP in mA /1024, X `wboLambdaTable` = raw/128 from 0.477 to 1.891, value 0 at lambda 1.0). Help item `WBOLambdatable`
  labels X "IP Normalized [mA]", `OxygenSensor/WBOLambdatable` "Lambda [%]"; the definition has lambda on X. `Use table` (`wboUseTable`) is in the help only. [def: wboHeaterKP,
  wboIPNormTable, wboLambdaTable; menu: Sensors and inputs/Oxygen Sensor; help: Sensorsandinputs#OxygenSensor/OxygenSensorPID]
