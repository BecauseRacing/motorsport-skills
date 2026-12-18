# EMU PRO: sensors

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Sensor structure, sources and storage
- 2. Analog pulls, the sensor wizard and the predefined sensors
- 3. Temperature sensors
- 4. Pressure sensors, MAP and baro
- 5. EGT, flex fuel, mass air flow
- 6. SENT sensors
- 7. Speed inputs
- 8. Failure detection and fallback values
- 9. Switches
- Flaws to look for

Pins and input hardware: [hardware.md](hardware.md), [pinouts.md](pinouts.md). Lambda: [lambda.md](lambda.md), throttle and
pedals: [dbw.md](dbw.md), crank and cam: [trigger.md](trigger.md), knock: [knock.md](knock.md), ECUMASTER's own sensors and
CAN modules: [shared-sensors.md](shared-sensors.md).

## 1. Sensor structure, sources and storage

- Sensors live in scope `sensors`. Each is one of a few shared layouts (temperature, gauge pressure, absolute
  pressure, bar pressure, position, level), so the same ids repeat: `source`, `input`, `voltageReference`,
  `validVoltageMin`, `validVoltageMax`, `filter`, `voltage`, `calibration`, `failSafe`, `diagnostics`.
  [def: sensors/clt]
- `source` options (`eSensorSource`): "None" 0, "Analog input" 1, "Custom voltage channel" 2, "Custom value channel"
  3, "Vehicle specific CAN Stream" 4, "Voltage over SENT" 5, "CAN I/O" 8. Temperature sensors add "Flex fuel sensor" 6
  and "Thermocouple K" 7; the oil temperature sensor adds "PULS oil sensor" 6 and "TOLS oil sensor" 9 (experimental).
  Each sensor allows only a subset: CLT, ambient and most temperatures 0 to 5 and 7 to 8; IAT 0 to 5 and 7; fuel
  temperature 0 to 8; plain gauge pressures 0 to 7; MAP is analog only. [enum: eSensorSource],
  [enum: eTemperatureSource], [enum: eOilTemperatureSource], [def: sensors/iat/source]
- Source texts: "Custom voltage channel": any channel (for example from the project tree) holds a voltage that the
  calibration table converts to the physical value; "Custom value channel": the channel is the physical value and the
  table is not used; the error channel, when non-zero, forces the fail-safe value. "Vehicle specific CAN Stream" is
  used only if the stream selected in Vehicle carries that sensor, otherwise the diagnostics stay "Unused". "Voltage
  over SENT" needs a GDI Driver. "CAN I/O" reads an ECUMASTER CAN I/O device configured in Communication.
  [help: sensors#eSensorSource], [help: sensors#clt/errorChannel]
- `voltageReference` (`eSensorReference`): "5V absolute" 0 (no compensation), "5V output A" 1 (compensation using
  output A), "5V output B" 2 (compensation using output B); the voltage channel is the raw input voltage corrected by
  the accuracy of the chosen 5 V output. A sensor fed from source A or B can use the matching option; the Camaro base
  map uses "5V output A" for MAP and "5V absolute" for the other 44 entries (LT4 project file).
  [help: sensors#eSensorReference], [help: sensors#clt/voltage], [maps: Camaro Gen6 LT1 LT4]
- `filter` (`eHighFreqFilter`): "No filter" 0, "1Hz" 1, "5Hz" 2, "10Hz" 3, "25Hz" 4, "50Hz" 5, "100Hz" 6, "250Hz" 7
  (cut-off of the input noise filter). MAP uses a different filter: an averaging time, u8 raw 0 to 15, divider 0.5,
  so displayed ms = raw x 2 (0 to 30 ms; Camaro LT4 raw 4 = 8 ms). [enum: eHighFreqFilter],
  [help: sensors#map/sensor/filter]
- Voltage channels: u16 with divider 819, so volts = raw / 819 (0 to 5 V, 4095 = 5.000 V). Valid range defaults
  `validVoltageMin` 82 (0.100 V) and `validVoltageMax` 4013 (4.900 V). [def: sensors/clt/validVoltageMin]
- Calibration tables are 2D with the voltage channel on the X axis and the X values stored as raw volt counts (divider
  819), for example 410 = 0.5 V and 3686 = 4.5 V. Temperature tables hold temperature x 10, pressure tables kPa x 10
  (MAP, baro, precise types) or kPa x 1 (plain gauge types) or bar x 10 (high pressure). A project stores them as
  `<table id="calibration"><x size= channel="sensors/<id>/voltage" data=...><v data=...>`. [maps: Camaro Gen6 LT1 LT4]
- Table unit `!kPa` is a hidden-pressure unit (imperial `!psi`) used for calibration and fail-safe numbers of pressure
  sensors. That the number is absolute or gauge according to `sensorType` is not documented [assumed]; to test, change
  Sensor type and watch the Absolute and Gauge channels. [client: Xml/PRO/Units/units0_261_05.xml]
- Display and files differ by `divider`: raw = displayed x divider (CLT fail-safe raw 200 is 20.0 C).
  [def: sensors/clt/failSafe], [maps: Camaro Gen6 LT1 LT4]
- Sensor groups with array ids: `egt` (8), `exhaustPressure` (2), `tps` (2), `turboshaftSpeed` (2), `lambda` (4) and
  wheel `sensor1` to `sensor4`. [def: sensors/egt]

## 2. Analog pulls, the sensor wizard and the predefined sensors

- Pull resistor per analog input (PDF): Analog 1 to 8 10k; 9 to 12 2k2 ("recommended for thermistors"); 13 and 14 1k
  ("recommended for thermistors"); 15 330R ("low resistance thermistors"), pull-up only; 16 100R ("fuel level
  sensors"), pull-up only; 17 and 18 10k; 19 and 20 1k (PRO-16). Option texts per input are in
  [hardware.md](hardware.md) section 5. [pdf: pinout16 p2]
- With a pull-up input a cold NTC thermistor reads a high voltage. The Camaro CLT table runs 150 C at 0.105 V to -40 C
  at 4.89 V on Analog 11 (2k2 input). [maps: Camaro Gen6 LT1 LT4]
- Wizard: right-click the top row of a 2D table and choose "Run temperature sensor wizard" (also for pressure). Temperature (NTC
  types): predefined sensor, `Rx value (pullup)` in ohms, "Use table best fit for a sensor", number of X cells, three
  points of temperature and resistance. Pressure (linear types): predefined sensor and two voltage and pressure
  points. The generated table replaces the calibration; the wizard needs the real pull-up of the chosen input.
  [pdf: guide p23], [pdf: guide p26-27]
- The pressure wizard asks "Pressure # [bar]" while the file `sensors.xml` lists pressure in kPa (a 7 bar sensor is
  700.0). Not resolved; test by running the wizard on a predefined sensor and reading the table. [pdf: guide p27],
  [client: Xml/PRO/sensors.xml]
- Predefined temperature sensors in `Xml/PRO/sensors.xml` (temperature C / resistance ohm at three points):
  [client: Xml/PRO/sensors.xml]

| Sensor | Point 1 | Point 2 | Point 3 |
| --- | --- | --- | --- |
| Bosch NTC M12-L 0280130039, M12-H 0281002170, M12 0280130026 | -40 / 45313 | 0 / 5896 | 130 / 89 |
| GM 25036292 | -30 / 52700 | 4 / 7500 | 99 / 185 |
| GM DAEWOO | -30 / 52700 | 0 / 9420 | 100 / 177 |
| Toyota 1JZ-GTE | 4 / 3350 | 35 / 1400 | 100 / 195 |
| VW Beetle CLT Sensor | -20 / 50440 | 50 / 1792 | 120 / 200 |
| Magneti Marelli ATS04/WTS04 | -30 / 53100 | 40 / 1596 | 125 / 102 |
| Honda OBD1 IAT,ECT | -20 / 18000 | 45 / 1000 | 100 / 156 |
| GM 25036751 | -40 / 99326 | 0 / 9256 | 127 / 83 |
| CLT Mini Cooper R53 | 0 / 32660 | 60 / 2490 | 120 / 390 |
| Ecumaster oil temp | 0 / 3985 | 51 / 501 | 106 / 100 |
| Bosch 0 261 230 340 oil temp./pres. | -40 / 44864 | 0 / 5784 | 127 / 96 |

- Predefined pressure sensors (`type`, 0.5 V point and 4.5 V point, values in kPa): ECUMASTER/WHP 7 BAR fuel (gauge)
  0.5 V 0.0 and 4.5 V 700.0; ECUMASTER/WHP 10 BAR oil (gauge) 0.0 and 1000.0; MINI COOPER R53 AC (gauge) 107.8 and
  3289.8; Bosch 0 261 230 340 oil temperature/pressure (gauge) 0.0 and 1000.0; ECUMASTER/WHP 5 bar MAP 1/8 NPT
  (absolute) 0.0 and 600.0; ECUMASTER MAP-400 (absolute) 0.2 V 20.0 and 4.8 V 400.0. [client: Xml/PRO/sensors.xml]
- Predefined MAF: BOSCH 0 281 002 421, 20 hexadecimal values (C12 9C4 7A8 5DC ...). Units and axis are not documented.
  The same file also holds the injector (127) and coil (14) presets, covered by the fuel and ignition references.
  [client: Xml/PRO/sensors.xml]
- Change log entries fixed the MAP-400 calibration (client 230.5.1) and extended the usable temperature of the Bosch
  NTC M12 in the wizard.
  [pdf: changelog p9], [pdf: changelog p4]

## 3. Temperature sensors

| Id | Name | Fail-safe default | Notes |
| --- | --- | --- | --- |
| clt | Coolant temperature | 20.0 C (range -40.0 to 250.0) | main engine coolant |
| cltRadiator | Radiator coolant temperature | 20.0 C (range -40.0 to 250.0) | |
| iat | Intake air temperature | 20.0 C | no Flex fuel or CAN I/O source; table type s16, -40.0 to 300.0 |
| oilTemp | Oil temperature | 20.0 C | adds PULS and TOLS oil sensors |
| fuelTemp | Fuel temperature | 20.0 C | may take the Flex fuel sensor |
| cylHeadTemp | Cylinder head temperature | 100.0 C | |
| ambientTemp, acEvaporatorTemp, gearboxTemp, centerDiffOilTemp, wastegateTemp | | 20.0 C | |
| preIntercoolerAirTemp, postIntercoolerAirTemp | | 20.0 C | table s16, -40.0 to 300.0 |

[def: sensors/clt/failSafe], [def: sensors/cylHeadTemp/failSafe], [def: sensors/iat/calibration]

- All use: temperature channel s16 divider 10 (C), table type s12 with range -40.0 to 200.0 C (default entry 10.0 C),
  width 2 by default (the client wizard widens it; the Camaro base map CLT table has 27 points). The Thermocouple K
  source needs a precision analog input (`precAnalogInput`) and no table. [def: sensors/clt/calibration],
  [maps: Camaro Gen6 LT1 LT4]
- The flex fuel sensor's fuel temperature is not copied automatically to the fuel temperature sensor; choose the "Flex
  fuel sensor" source there. [help: sensors#flexFuel/fuelTemperature]
- IAT fed from a thermocouple, vehicle CAN stream or SENT is allowed (source 7, 4 and 5) [def: sensors/iat/source]; the oil temperature sensor on a digital PULS
  or TOLS signal uses a digital input. [def: sensors/oilTemp/digitalInput]

## 4. Pressure sensors, MAP and baro

- Sensor type (`ePressureSensorType`): "Absolute" 0 (0 kPa is vacuum), "Gauge" 1 (0 kPa g is current ambient), "Gauge
  sealed" 2 (0 kPa g is the reference chamber, usually 100 kPa). [enum: ePressureSensorType],
  [help: sensors#fuelPress/sensorType]
- Plain gauge pressures (fuel, brake, coolant, oil, AC, nitrous bottle, gearbox line and the other gear-shift
  pressures) default to "Gauge", range 0 to 1200 kPa g (AC pressure 0 to 5000, brake 0 to 25000, nitrous bottle 0 to
  30000, gearbox line 0 to 30000, gear shift tank 0 to 50000, pre-actuator 0 to 2000, center differential 0 to 3000).
  Their value channel is kPa g, u16 divider 1, with an `absolute` channel as well. [def: sensors/oilPress],
  [def: sensors/acPress]
- How the two channels relate (help): oil pressure value is gauge pressure; for sensor type Gauge or Gauge sealed it
  is the table value directly, for Absolute it is the table value minus the baro sensor. The `absolute` channel for
  Absolute is the table value; for Gauge and Gauge sealed the help says the table value is "subtracted" by the baro
  sensor or by 100 kPa, which is presumably an addition (gauge plus reference gives absolute). Test with the engine
  off: a gauge sensor at atmosphere must show about 0 kPa g and an absolute value near baro. [help: sensors#oilPress],
  [help: sensors#oilPress/absolute]
- Fail-safe defaults: gauge types 0 kPa g (fuel pressure 300 kPa g, crankcase 100 kPa); baro, exhaust manifold,
  pre-throttle, wastegate dome 100.0 kPa; high pressure fuel 50.0 bar g; MAP 100.0 kPa.
  [def: sensors/fuelPress/failSafe]
- Precise types (baro, exhaust array `exhaustPressure`, pre-throttle, wastegate dome) use kPa x 10 (divider 10) with
  range 0 to 1200 kPa; `ePressureSensorBar` (fuel high pressure 1 and 2) is bar g x 10, range 0 to 650 bar g
  (calibration table 0 to 650, fail-safe up to 400.0), with a `valUnfiltered` channel. [def: sensors/baroPress],
  [def: sensors/fuelHighPress1]
- Manifold pressure `sensors/map`: `source` "Sensor" 0 or "Estimate" 1; `sensor/input` None or Analog 1 only; sensor
  type fixed to Absolute (min 0 max 0); `voltageReference`; `filter`; `failSafe` default 1000 (100.0 kPa);
  `calibration` kPa x 10, 0 to 1200.0 kPa, width 2 by default. Camaro example: Analog 1, "5V output A", filter 4,
  calibration 0.5 V = 10.0 kPa and 4.5 V = 350.0 kPa. [def: sensors/map/sensor/failSafe],
  [help: sensors#map/sensor/input], [maps: Camaro Gen6 LT1 LT4]
- MAP estimate: `estimateRatio` (11x11, % of baro, rows rpm 0 to 8000, columns throttle 0 to 100) times the baro
  value; `correction` (`ratio` 0 to 100 %, `decay` default raw 50, divider 0.1, unit %/s) compensates intake delay
  from throttle change; `samplingMode` "Regular interval" 0 or "Synchronous to engine cycle" 1 with table
  `samplingAngle` (default 300 deg BTDC over rpm). [def: sensors/map/estimateRatio], [def: sensors/map/samplingMode],
  [enum: eMapSamplingMode], [help: sensors#map/estimate]
- Baro `sensors/baroPress`: absolute only; the value channel's gauge display range is overridden to 0 to 110 kPa
  (`gaugeMin`/`gaugeMax`), while calibration and fail-safe keep the 0 to 1200.0 kPa range (kPa x 10); fail-safe
  100.0 kPa. Camaro LT4
  example: Analog 7, 0 V = 0 and 5 V = 128.0 kPa. Baro feeds boost and the estimate. [def: sensors/baroPress],
  [maps: Camaro Gen6 LT1 LT4], [help: sensors#baroPress]
- Fuel pump mode "PWM closed loop" has a pressure target in kPa g and a PID; the feedback sensor is presumably Fuel
  pressure (not stated). The stream has an error flag ERR_FPR, "Fuel pressure relative error". High pressure rails are
  in [gdi.md](gdi.md). [def: outputs/fuelPump/pressureTarget], [enum: eFuelPumpMode], [pdf: manual p12]

## 5. EGT, flex fuel, mass air flow

- EGT: array `sensors/egt`, 8 items, source "None" 0, "Precision analog input" 1, "Custom temperature channel" 2;
  input chosen from Precision analog 1 to 8 (PRO-8: 1 to 4), channel C s16, range -100 to 2000; `egtMax` is the
  highest of all sensors. K thermocouple goes to a precision input; the help advises differential mode (ECU / Hardware
  / Precision Analog / Chip #) for accuracy. [def: sensors/egt], [enum: eEgtSource], [help: sensors#eTemperatureSource]
- Precision analog hardware: `ecu/precisionAnalogChipA` (inputs 1 to 4) and `ecu/precisionAnalogChipB` (5 to 8, PRO-16)
  each have `mode` "Single ended" 0 or "Differential" 1, `voltageRange` with only " 512" (mV) left and `sampleRate`
  with only "250" (sps) left in 261 (other options are removed items), and channels `state` and `temperature`.
  `sampleRate` is one setting per chip (4 inputs), not per input.
  [def: ecu/precisionAnalogChipA], [enum: ePrecisionAnalogRange], [enum: ePrecisionAnalogRate]
- The pinouts list 16 bit, 40 Hz, 0-512 mV or 0-5 V range, 10k pull-up or pull-down option, differential between
  adjacent pairs (1+2, 3+4, 5+6, 7+8) and cold-junction compensation for type K. The 0-5 V range is not selectable
  in the 261 definition. [pdf: pinout8 p3], [pdf: pinout16 p3] The pinouts call 40 Hz the "Measurement
  frequency"; how it relates to the chip's 250 sps (converter rate shared by 4 inputs, filtering, or update rate
  of each input) is not documented. [def: ecu/precisionAnalogChipA/sampleRate]
- Flex fuel `sensors/flexFuel`: source "None" 0, "Digital input" 1 (any digital input 2 to 8, plus 9, 10 on a PRO-16;
  Continental digital protocol) or "Custom value channels" 2 (ethanol, fuel temperature and error channels, for
  example from CAN). `maxDBWTargetSensorRead` "Max TPS sensor read", default 200 (divider 2, 100 %, range 10 to 100):
  above this throttle value the last reading is kept (high fuel flow). Fail-safe ethanol 85.0 % (raw
  850) and fuel temperature 20.0 C (raw 200). Diagnostics values: OK 1, Unused 0, general -1, free water in fuel -2,
  ionic water in fuel -3, temperature fail -4, error channel true -5, custom ethanol high -6 / low -7, custom fuel
  temperature high -8 / low -9. [def: sensors/flexFuel], [enum: eFlexFuelSource], [enum: eFlexFuelDiagnostics],
  [help: sensors#flexFuel/input], [help: sensors#flexFuel/maxDBWTargetSensorRead]
- Mass air flow `sensors/maf`: source "None" 0, "Analog input" 1 or "Digital input frequency" 2 (Digital 5 or 6 only).
  Analog: voltage reference and valid voltage range as for other analog sensors. Frequency: `validFreqMin` default 10
  and `validFreqMax` default 500 (divider 10, so 1.0 and 50.0 kHz), `freqFilter` default 20 impulses (raw 4 to 100;
  the definition also carries multiplier 5, the displayed figure is not documented), time measured to 2 ms. `filter`
  "Value filter" raw 0 to 15, divider 0.5 (0 to 30 ms). Calibration g/s x 100, range -50.00 to 300.00, X axis
  defined as `voltage` (what the X axis holds for the frequency source is not documented). Fail-safe 0.0 g/s.
  Diagnostics: OK 1, general -1, voltage high -2 / low -3, frequency low -4 / high -5. [def: sensors/maf],
  [enum: eMAFSensorDiagnostics], [help: sensors#maf/freqFilter]
- Fuel level `fuelLevel1`, `fuelLevel2` (percent, divider 2), tank capacity (default 200, divider 2 = 100 L),
  calibration 8 points, fail-safe 20 %; the PDF recommends the 100R input (Analog 16) for fuel level sensors.
  [def: sensors/fuelLevel1], [pdf: pinout16 p2]

## 6. SENT sensors

- The PRO has no SENT pins. A GDI Driver receives SENT and forwards it over CAN (hardware.md section 6). Enable it in
  `communication/sentOverCAN` (`sent12Enable`, `sent34Enable`, CAN IDs, `canDriverOutBaseId`). [pdf: gdi-driver p20]
- Input choices (`eSENTInputIdx`): SENT 1 to 4 Channel A = 81 to 84, Channel B = 85 to 88. Source "Voltage over SENT"
  (5) is available on temperature, pressure, accelerator, throttle and (since 226.0) position sensors. The sensor
  then asks for the channel, and calibration X is the SENT value shown as a voltage on the 0 to 5 V scale
  [assumed 12 bit].
  [enum: eSENTInputIdx], [pdf: gdi-driver p21], [pdf: changelog p13]
- Format (`eSentMsgFormat`, array `resources/sent`, item `format`): "Single sensor" 0, "Dual sensor 12/12 bit" 1,
  "Single secure" 2, one format for the whole interface. To identify the format: data on channel 2 means Dual; a
  saw-tooth counter on channel 2 means Single secure; if `diagnostics` says "Error: SENT 6th nibble wrong", use Single
  sensor.
  [pdf: gdi-driver p21-22], [enum: eSentMsgFormat]
- Diagnostics (`eSentInterfaceDiag`): OK 1, Disabled 0, No data -1, "Error: CAN communication timeout" -2, "Error:
  SENT frames timeout" -3, "Error: SENT secure counter wrong" -4, "Error: SENT 6th nibble wrong" -5. Counters
  `transErrorsCounter`, `syncErrorsCounter`, `crcErrorsCounter` (u8). Sensor diagnostics adds "Error: SENT error" -7.
  [enum: eSentInterfaceDiag], [enum: eSensorDiagnostics]
- Example: Camaro base map rail pressure sensor `fuelHighPress1`: source "Voltage over SENT", SENT 2 Channel A (82),
  calibration 0.25 V (205) = 1.3 bar g to 4.76 V (3898) = 400.0 bar g, fail-safe 50.0 bar g.
  [maps: Camaro Gen6 LT1 LT4]

## 7. Speed inputs

- Vehicle speed `sensors/vehicleSpeed`: `source` "Driven axle" 0, "Undriven axle" 1, "Average wheel speed" 2, "Fastest
  wheel" 3, "Slowest wheel" 4, "GPS" 5; `correction` s8 divider 2 in %; `filter` default 200 (divider 2, 100 %,
  range 5 to 100 %; the help calls it the weight of the previous value, which at 100 % would freeze the reading, so
  the direction is unsettled: [drivetrain.md](drivetrain.md) section 2). Channel u16 divider 100 km/h.
  Diagnostics: OK 1, "OK: GPStoCAN 2D Fix" 2, "Warning: GPStoCAN No Fix" 3, one to three wheel warnings 4 to 6,
  errors -1 to -5.
  [def: sensors/vehicleSpeed/source], [enum: eVssSource], [enum: eVssDiagnostics]
- Wheel speed: four speed sensors `wheelSpeed/sensor1..4` (`source` a digital input 2 to 8 (9, 10 on a PRO-16) or
  custom channel 52; `ratio` default 1.000 km/h/Hz, range 0.001 to 65.535; channel km/h divider 100; frequency Hz
  divider 10), four wheels (`wheelFL`, `wheelFR`, `wheelRL`, `wheelRR`) each with source "None" 0, "CAN stream" 1,
  "Speed sensor 1" to "Speed sensor 4" 2 to 5, `driveType` "Front" 0, "Rear" 1, "All wheels drive" 2, `speedMax`
  default 500 km/h (diagnostic). Diagnostics: OK 1, general -1, error channel true -2, speed high -3.
  [def: sensors/wheelSpeed/driveType], [enum: eWheelSpeedSource], [enum: eDriveType], [enum: eWheelSpeedDiagnostics]
- Gearbox input and output shafts: source a digital input, custom channel (52) or vehicle CAN stream (53);
  `teethCount` default 60 (1 to 255); output shaft also reports wheel speed. [def: sensors/gearboxInputSpeed],
  [enum: eRpmSensorSource]
- Turboshaft speed array `sensors/turboshaftSpeed` (2 items): "None" 0, "Digital input" 1 (Digital 5 or 6 only),
  "Analog input" 2, "Custom voltage channel" 3, "Custom value channel" 4; `divider` (blades count) default 1 (1 to
  250), `multiplier` default 1 (1 to 1024), channel krpm divider 10. [def: sensors/turboshaftSpeed],
  [enum: eTurboshaftSpeedSensorSource]
- Engine rpm comes from the trigger inputs, not from here: [trigger.md](trigger.md). Digital 1 cannot be a speed
  input. [enum: eDigitalInputIndex]

## 8. Failure detection and fallback values

- Diagnostics channel on every sensor (`eSensorDiagnostics`): OK 1, Unused 0, "Error: general" -1, "Error: voltage too
  high" -2, "Error: voltage too low" -3, "Error: error channel true" -4, "Error: custom value too high" -5, "Error:
  custom value too low" -6, "Error: SENT error" -7, "Error: CAN IO error" -8. Voltage too low or high means the
  voltage is below `validVoltageMin` or above `validVoltageMax` (defaults 0.100 V and 4.900 V).
  [enum: eSensorDiagnostics], [help: sensors#clt/diagnostics]
- The fail-safe value is what the sensor reports on Error or Unused. A sensor left at source "None" therefore reports
  a constant, such as 20.0 C or 100.0 kPa. [help: sensors#clt/failSafe], [help: sensors#clt/diagnostics]
- Fail-safe constants: CLT, IAT, oil, fuel, ambient, gearbox and similar temperatures 20.0 C; cylinder head 100.0 C;
  MAP, baro, exhaust, pre-throttle and dome pressures 100.0 kPa; crankcase 100 kPa; fuel pressure 300 kPa g; other
  gauge pressures 0 kPa g; high pressure fuel 50.0 bar g; fuel and oil level 20 %; ethanol 85.0 %; positions 0 %; MAF
  0.0 g/s. [def: sensors]
- Error flags in the CAN stream (16 bit field): ERR_CLT bit 0, ERR_IAT 1, ERR_MAP 2, ERR_WBO 3, ERR_EGT1 4, ERR_EGT2
  5, ERR_ALARM 6, KNOCKING 7, FFSENSOR 8, ERR_DBW 9, ERR_FPR 10 (the manual text for ERR_MAP repeats the IAT wording).
  [pdf: manual p12], [enum: eEmuBlackStreamErrorFlags]
- DTC-style flags for OBD (CLT, IAT, MAP, O2 sensors, fuel level, fuel pressure and temperature, baro circuit
  low/high/malfunction) exist as hidden channels under `communication/can2/obd...`. [enum: eSensorErrorFlagsDetails1],
  [enum: eSensorErrorFlagsDetails2]

## 9. Switches

- Scope `switches` (groups Vehicle, Driver, Custom): each switch has a source (`eNoAnalogSensorSwitchSource`: "None"
  0, "Input" 1, "Custom channel" 2, "Vehicle specific CAN Stream" 3, "CAN I/O" 5; switches with a sensor add item 4
  named after it, for example "Oil pressure sensor"), `activeHighLow` "Active low" 0 or "Active high" 1 (latching:
  "Toggle on rising" 2, "Toggle on falling" 3; keypad-style: also "Voltage range" 2), `debounceTime` raw default 5,
  divider 0.5 (10 ms; raw 0 to 250 = 0 to 500 ms), and for analog inputs
  `voltageThreshold` default 2048 (2.50 V) and `voltageHysteresis` default 410 (0.50 V). Voltage range defaults 3276
  to 3685 (4.00 to 4.50 V). [def: switches/brakeActive], [enum: eNoAnalogSensorSwitchSource],
  [enum: eActiveHighLowLatching], [enum: eActiveHighLowRange]
- Input list `eHighLowStateInputIdx`: Digital 2 to 10 and Analog 1 to 20 (no Digital 1). The definition shows the
  switch's voltage threshold only for analog inputs; a digital input then presumably uses its own threshold and pull
  settings [assumed]. [enum: eHighLowStateInputIdx], [def: switches/oilPressureLow/input]
- Examples with sensor thresholds: oil pressure low default 500 kPa g (hysteresis 50, range 10 to 1000); brake active
  1000 kPa g (hysteresis 100); oil level low 10 % (20 raw, divider 2); accelerator kickdown 90 % with 2.0 %
  hysteresis. [def: switches/oilPressureLow]
- Custom switches 8, custom latching 4, custom rotary 4 (`minValue` default 0, `maxValue` default 1, up to 255, valid
  voltage range 0 to 5 V, sources "Input", "Custom voltage channel", "CAN I/O"). [def: switches/customRotarySwitch]

## Flaws to look for

- A sensor at source "None" or in error whose channel sits on its constant (20.0 C, 100.0 kPa, 0 kPa g): the value is
  a fail-safe, not a measurement. [help: sensors#clt/failSafe]
- Gauge sensor configured as Absolute (or the reverse): fuel or oil pressure off by about baro (roughly 100 kPa);
  check the value channel (kPa g) and its `absolute` channel at rest. [help: sensors#oilPress],
  [help: sensors#oilPress/absolute]
- Thermistor on a 10k pull input (Analog 1 to 8, 17, 18) when the table was built for a 2k2 pull: the wizard's `Rx
  value (pullup)` must equal the input's pull. [pdf: guide p26], [pdf: pinout16 p2]
- Calibration X values outside `validVoltageMin` to `validVoltageMax`, or a table whose voltages are not rising.
  [def: sensors/clt/validVoltageMax]
- MAP `source` "Sensor" with `sensor/input` None (only Analog 1 is offered): MAP sits on the 100.0 kPa fail-safe; or
  "5V absolute" chosen while the sensor is fed from 5 V source A or B (no ratiometric correction).
  [def: sensors/map/sensor/input], [enum: eSensorReference]
- Pressure sensor calibrated in bar values typed into a kPa table (a 7 bar sensor must end at 700, a MAP-400 at 400.0
  kPa x 10 = 4000). [client: Xml/PRO/sensors.xml]
- EGT on Precision analog 5 to 8 in a PRO-8 project; K thermocouple on an ordinary analog input (only precision inputs
  take one); Chip mode "Single ended" where the help advises "Differential" for K. [pdf: pinout8 p3],
  [help: sensors#eTemperatureSource]
- SENT format wrong for the sensor: diagnostics -5 or rising CRC or sync counters. [enum: eSentInterfaceDiag]
- Flex fuel input on a digital input that is also a crank, cam or speed input; flex fuel temperature not selected as
  the fuel temperature source though strategies use fuel temperature. [help: sensors#flexFuel/fuelTemperature]
- Vehicle speed source GPS or wheel while the wheel or GPS sensors are unused: diagnostics -2 to -5 (source axle, all
  wheels, GPS error, GPS disabled). [enum: eVssDiagnostics]
