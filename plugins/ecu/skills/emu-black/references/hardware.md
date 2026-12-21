# EMU Black: hardware

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Specification summary
- 2. Power supply, fusing, grounds
- 3. Outputs: injectors, ignition, AUX, H-bridges, WBO heater
- 4. Inputs: analog, switches, trigger and speed, flex fuel, EGT, knock
- 5. Built-in MAP sensor and BARO
- 6. Wideband controller
- 7. DBW throttle and stepper hardware
- 8. CAN, serial, USB, firmware update, logging
- 9. Installation and wiring rules
- 10. What needs external hardware
- 11. Board revisions
- 12. V2 and Classic differences
- 13. Conflicts between the sources
- Flaws to look for

Pin tables, drop-down texts and wiring examples are in [pinouts.md](pinouts.md). Sensor setup is in [sensors.md](sensors.md), lambda
strategy in [lambda.md](lambda.md), DBW strategy in [dbw.md](dbw.md), knock strategy in [knock.md](knock.md), CAN in [can.md](can.md),
plug-in ECUs in [plug-in-ecus.md](plug-in-ecus.md), ECUMASTER modules in [shared-can-modules.md](shared-can-modules.md) and
[shared-sensors.md](shared-sensors.md).

## 1. Specification summary

One hardware platform runs V3 (3.xxx) and V2 (2.xxx) firmware. V3 installs on any EMU Black, whatever its board revision. The V2
client (2.163 or later) offers the downgrade back to V2. [pdf: migration p3]

| Item | EMU Black | Source |
| --- | --- | --- |
| Cylinders | 1 to 12; "up to 6 passive or 12 smart coils" directly | [pdf: manual-black p3; catalogue p12] |
| RPM | tested up to 15,000 | [pdf: manual-black p5] |
| Supply | 6 to 22 V, ISO 7637 transient immunity; minimum current 0.25 A | [pdf: manual-black p4] |
| Fuses named in the spec | 5 A ignition switch supply, 15 A 12 V battery supply | [pdf: manual-black p4] |
| Reverse battery protection | yes, internal | [pdf: booklet p4] |
| Temperature | AEC-Q100 Grade 2, -40 to +105 C | [pdf: manual-black p4] |
| Enclosure | CNC aluminium, IP60 (manual, comparison), conformal-coated PCB | [pdf: manual-black p3-4; comparison p1] |
| Size, weight | 150 x 72 x 31 mm, 390 g (manual); drawing 154 x 76.1 body, 93.1 with connectors, 34.26 deep, one 6.5 mm mounting hole | [pdf: manual-black p4; spec-black p1] |
| Connectors | grey 24-pin FCI/Sicma 211PC249S8033; black 39-pin custom for Ecumaster; terminals 45 x 211CC2S2160P, 18 x 211CC3S2120 | [pdf: manual-black p4] |
| Injector outputs | 6 protected low side, 5 A; AUX 1 and AUX 2 can be injectors 7 and 8 | [pdf: manual-black p4; comparison p1] |
| Ignition outputs | 6; passive or active coils, software selectable | [pdf: manual-black p4] |
| AUX outputs | 6 protected low side, 5 A | [pdf: manual-black p4] |
| H-bridge | full bridge "up to 7A", separate outputs or 2 H-bridges (pinout footer: 6.5 A) | [pdf: manual-black p4; pinout-black p2] |
| WBO heater | 1 dedicated protected low side, 5 A | [pdf: comparison p1; booklet p4] |
| +5 V source | 1 x 500 mA | [pdf: comparison p1] |
| Analog inputs | 9 (CLT, IAT, TPS and 6 general), 10 bit, 0 to 5 V, protected | [pdf: manual-black p4] |
| Switch inputs | 3, switched to ground | [pdf: manual-black p4] |
| Trigger inputs | primary, CAM 1, CAM 2 and VSS; VR or Hall, software selectable | [pdf: booklet p4; comparison p1] |
| EGT inputs | 2, K-type thermocouple | [pdf: manual-black p4] |
| Knock inputs | 2 | [pdf: manual-black p4] |
| Oxygen sensor | built-in LSU 4.2 or LSU 4.9 controller, narrow band, external WBO controllers | [pdf: manual-black p4] |
| DBW, VVT | 1 throttle with auto-calibration; up to 2 VVT | [pdf: manual-black p4-5] |
| CAN | one CAN 2.0B bus, 1 Mbps, 500, 250, 125 kbps, software-selectable termination | [pdf: manual-black p4] |
| PC link | USB (client software); serial and CAN also carry data | [pdf: manual-black p4; booklet p4] |
| Logging | real time to the PC; SD card only through the external EDL-1 | [pdf: manual-black p5] |

Internal MAP: 4 bar (400 kPa). No internal barometric sensor (section 5). [pdf: manual-black p3; help: Sensorsandinputs#MAPBARO]
Two analog resolutions exist side by side: the hardware is 10-bit; log analog channels are 1 byte with divider 51, so
a logged voltage moves in 19.6 mV steps (V3 log, `analogIn1`; log value = raw / divider is [assumed], see
[log-channels.md](log-channels.md)). [pdf: manual-black p4; logdef: analogIn1]

## 2. Power supply, fusing, grounds

- **Minimal bench connection:** supply B13, ground at one of B27, G17, G24, ECU ground B28, switched +12 V G18, PC over USB-C.
  The 1.4 revision of the manual added the missing ECU ground. Full installation needs every power and ground pin. [pdf: manual-black p7, p14]
- Pinout footer: "BATTERY connection is required for proper device operation". B13 is labelled "Constant +12V" and G18 "Ignition +12V".
  [pdf: pinout-black p2]
- Fusing in the 4-cylinder wiring example: +12 V power supply (B13) 20 A; switched (G18) any fuse because the signal input draws under 1 mA;
  every coil, injector and LSU +12 V "through a fuse"; mux board 2 A. The spec table says 15 A battery, 5 A ignition switch. The two sources disagree
  (section 13). [pdf: wiring-black p1; mux-black p1; manual-black p4]
- Three grounds exist: power ground (B27, G17, G24) for outputs, ECU ground (B28) for the logic supply, sensor ground (B29, B38, B39) for sensors and
  the 5 V reference. The wiring example says: connect all power grounds to a single point on the engine, 16 gauge wire minimum. [pdf: pinout-black p1;
  manual-black p7; wiring-black p1]
- The Black manual says to connect all grounds to a common grounding point to prevent ground loops. The Classic manual adds: device ground and power ground
  to one point on the block or head, led through separate wires, active-coil power grounds in wire 1.5 to 2 mm in diameter. [pdf: manual-black p6; manual-classic p31]
- Sensor supply: +5 V on B26 and B34 (one 500 mA source) with sensor grounds B29, B38, B39. Hall and optical sensors need +5 V or +12 V depending on the
  sensor; the VR sensor needs none. [pdf: comparison p1; help: Sensorsandinputs#Digitalinputs/Primarytrigger]
- Log channel `Battery voltage` (V3: `Batt`, word, divider 37, so volts = raw / 37 under the [assumed] log scaling rule); gauge range 8 to 20 V, alarm below 8 V. [logdef: Batt]
- Logged `ECU Temperature` (`emuTemp`, signed byte, degrees C, -40 to 120). [logdef: emuTemp]

## 3. Outputs: injectors, ignition, AUX, H-bridges, WBO heater

**Injectors.** Six protected low-side outputs, 5 A each; the wiring example says "Use only high-z injectors". AUX 1 and AUX 2 are injector 7 and 8, so the box
drives up to 8 high-impedance injectors; unused injector outputs can be AUX outputs. [pdf: pinout-black p2; wiring-black p1; booklet p4, p7; enum: injectors]
Injector pulse width resolution: log channel `Injectors PW` is a word with divider 62 (16 us steps if log value = raw / divider, [assumed]). [logdef: pulseWidth]

**Ignition outputs.**
- Six outputs for passive coils ("Coils without amplifier", the default) or active coils ("Coils with built in amplifier"). The V3 list also has "CDI pulse, spark at
  falling" and "CDI pulse, spark at rising". Spark distribution: "Coils", "Distributor", "Dual distributor". Mode: "Sequential", "Wasted spark", "Wasted spark only
  during cranking". [enum: coilsType, sparkDistribution, ignOutputsMode; def: coilsType, ignOutputsMode]
- Ratings: pinout footer "maximum current 7A (15A peak)"; booklet "6 outputs 15A"; V3 texts "15A". The 12 smart coils in the specification are probably six outputs
  driving two coils each in wasted spark [assumed; the catalogue says "(wasted spark)", the manual does not]. [pdf: pinout-black p2; booklet p4; manual-black p3; catalogue p12]
- With passive coils the enclosure is the heat sink (Classic wording, same output design family). [pdf: manual-classic p32]
- Ignition outputs not used for coils can drive Fuel pump, Coolant fan, Check engine lamp (V2.121). With the passive-coil setting the output is low side and carries several amps; with the active-coil setting
  it is a high-side +9 V output, 80 mA maximum. [pdf: changelog2 p9]
- Test outputs (Tools): coil on-time limited to 20 ms per cycle; polarity follows the coil type. Strobe-light check of coil type (guide trigger procedure): if no spark
  appears with the plug grounded, check the coil type setting, supply and grounding. [pdf: guide3 p69, p78-79]
- Wiring order: in V3 the ignition output wiring does not have to follow firing order (cylinder to output is assigned in software); in V2 it had to match. [pdf: guide3 p87]

**AUX outputs.** Six protected low-side outputs, 5 A. AUX3, AUX4, AUX5 and AUX6 have built-in flyback diodes (the idle help picks AUX3 to AUX6 for PWM solenoids for that reason; the
wiring example puts the two VVT solenoids on AUX5 and AUX6); AUX4 also has a built-in pull-up to +12 V (tacho). [pdf: pinout-black p2; help: Idle#Airflow/Actuator, Outputs#Tachooutput]

**H-bridges.** Two full bridges: G2/G10 (bridge 1) and G3/G11 (bridge 2). Each of the four pins also appears as a single output in every AUX list ("HBRIDGE1 A (6A, G2)").
Modes in the log: bridge 1 "Outputs" or "DBW"; bridge 2 "Outputs", "EWG" or "MQB signal on output A". Per the help, an electronic wastegate motor goes on bridge 2 and must not draw more than 8 A,
a number above the 6.5 A the pinout gives for the bridge. [pdf: pinout-black p2; enum: auxOutputs; logdef: hbridge1Mode, hbridge2Mode; help: Boost#Boost]

**WBO heater.** G19, protected low side, 5 A, for the LSU heater; the same output can heat a narrow-band sensor ("Use WBO Heater for NBO sensor"). Heater modes in section 6. [pdf: booklet p4;
def: useWBOHeaterForNBOSensor]

**What the sources give for output behaviour.** Open-circuit and short-circuit diagnostics, current sensing and PWM maxima for EMU Black outputs are not documented (the comparison
sheet lists them for EMU PRO only). Outputs are listed as "protected" without the protection type. [pdf: comparison p1]

## 4. Inputs: analog, switches, trigger and speed, flex fuel, EGT, knock

**Analog inputs.** Measure 0 to 5 V and survive up to 20 V, per the help. Six general inputs (B31, B4, B17, B30, B35, B37) plus CLT, TPS, IAT. [pdf: manual-black p4; help: Sensorsandinputs#Analoginputs]
- Pull option per general input (`an1Pullup` to `an6Pullup`, Sensors and inputs / Analog inputs, "Ain n Pullup / Pulldown"): "1M Pulldown" (default, keeps an open input at 0 V), "4K7 Pulldown",
  "4K7 Pullup". Use 1M for voltage sensors, 4K7 pull-up for NTC and switches to ground. Digital filter per input: "500Hz (no filter)", "50Hz", "25Hz", "10Hz", "5Hz", "2Hz", "1Hz"; no filter on TPS, PPS and
  gear sensors. [enum: analogInputPuPd, digitalFilter; def: an1Pullup, an1DigitalFilter; help: Sensorsandinputs#Analoginputs]
- CLT and IAT each have a built-in 2.2 kOhm pull-up (the Classic manual says to +5 V). Each can be disabled (`cltPullup`, `iatPullup`, default on) to share the sensor with another ECU or fit an external resistor.
  [help: Sensorsandinputs#Analoginputs; def: cltPullup, iatPullup; pdf: manual-classic p33]
- Analog 4 (B30) is logged at 250 Hz, the others at 100 Hz. [help: Sensorsandinputs#Analoginputs]

**Switch inputs.** Three built-in inputs (B10, B23, B36), active to ground. Hardware revision P and later: each input is independent and tolerates positive voltage; older units tolerate only sensor ground, other
voltages disturb the neighbouring inputs. Further switch sources: user switches on analog or CAM and VSS inputs, MUX switch (3 switches on one analog input, resistor network in [pinouts.md](pinouts.md) section 8),
CAN, Bluetooth and latching switches, and "Rx switch" on the RS232 receive pin (active high). [help: Sensorsandinputs#Switches, Sensorsandinputs#Switches/Built_inswitches; enum: switches]

**Trigger and speed inputs** (primary B8, CAM 1 B21, CAM 2 B7, VSS B20). Each: sensor type "VR Sensor" or "Hall / Optical sensor" (CAM 1 and CAM 2 add "VR Sensor sensitivity table"), a pull option from `pupdList`
("None", "Pullup 4K7", "Pullup 1K", "Pullup 820 Ohm", "Pulldown 4K7", "Pulldown 1K", "Pulldown 820 Ohm"), and an input filter "None", "Low", "Medium", "High". Defaults: primary and CAM 1 "Pulldown 4K7", CAM 2 and VSS
"None"; filter on primary and CAM 1 "Low". [enum: primTrigSensorType, secTrigSensorType, pupdList, ignInputFilter; def: primTrigPullup, secTrigPullup, cam2Pullup, VSSPullup, primTrigInputFilter]
- Help advice: VR sensors on shielded wire with the shield grounded at one end only, pull-down 1K (4K7 if there is no signal during cranking with 1K), adaptive threshold from 50 mV; Hall and optical sensors pull-up 1K, no
  filter, powered from +5 V or +12 V. VR polarity matters. The primary trigger has an "Adaptive threshold" (Low or High). VSS reference level: VR 0.24 V, Hall 2.5 V. [help: Sensorsandinputs#Digitalinputs;
  enum: primTrigAdaptive]
- Trigger wizard and wheel patterns: [trigger.md](trigger.md); scope: [trigger-tools.md](trigger-tools.md).

**Flex fuel input** (B9). Built-in permanent 10k pull-up to +5 V; the sensor frequency window is 50 to 150 Hz, outside it the ECU reports a sensor error and uses the fail-safe ethanol content; the PWM width 1 to 5 ms
carries fuel temperature. [help: Sensorsandinputs#Switches/Userswitches; Fueling#Flexfuel]

**EGT inputs** (B2, B15). K-type thermocouples, logged as `EGT 1` and `EGT 2` (word, degrees C, gauge to 1100). The Classic manual and the ECUMaster probe manual require K-type cable all the way to the ECU ([shared-sensors.md](shared-sensors.md)
section 6); the Black manual is silent on this. [pdf: manual-black p4; manual-classic p49; logdef: Egt1]

**Knock inputs** (B3, B16). Two inputs; booklet: resonant frequency range 1 to 20 kHz, third-order anti-alias filter, sampling driven by the ignition event. The V3 definition offers a band-pass frequency in 64 steps from 1.22 kHz
to 19.98 kHz (`knockFrequency`, default 0), a gain list in 64 steps from 2.00 down to 0.111 (list `knockSensorGain`, used by `knockSensorGainCyl1` and following, default index 29), and an integrator in 32 steps from 40 to 600 uSec (`knockIntegrator`, default index 16 = "160 uSec"). Shielded cable
with the shield grounded at one end (Classic manual). Cylinder to input assignment and noise tables: [knock.md](knock.md). [pdf: booklet p5; manual-classic p101; enum: knockFrequency, knockIntegrator, knockSensorGain; def: knockSensorGainCyl1]

## 5. Built-in MAP sensor and BARO

- 4 bar (400 kPa) absolute sensor with a hose port on the case; "Use built in MAP" (default on) and "Built in MAP offset" (-16 to 16 kPa, default 0) under Sensors and inputs / MAP, BARO / Parameters. The help says the automotive-grade sensor
  may be off by up to +/- 5 kPa and the offset is set by comparing with the current atmospheric pressure. [help: Sensorsandinputs#MAPBARO/Parameters; def: useBuiltInMap, builtInMAPOffset; menu: Sensors and inputs/MAP, BARO/Parameters]
- Sampled 2000 times per second; "Digital filter": "0 ms", "2 ms", "4 ms", "8 ms", "16 ms". Valid voltage window `mapValidVoltageMin` 3/51 V to `mapValidVoltageMax` 252/51 V by default; failure value "MAP failsafe value" 100 kPa. Hose short, rigid, near the throttle
  (Classic manual: runners joined to one collector for ITBs). [help: Sensorsandinputs#MAPBARO/Parameters; enum: mapDigitalFilter; def: mapValidVoltageMin, mapValidVoltageMax, failSafeMAPValue; pdf: manual-classic p41]
- BARO: the help states the device has no internal BARO sensor; "BARO sensor" offers "Do not use" (default), "Use internal MAP as BARO", "Use external BARO sensor" (analog input and calibration table). When the internal MAP is the BARO source and when the sample is
  taken is not documented; test: log `BARO` and `MAP` across a key-on. [help: Sensorsandinputs#MAPBARO; enum: baroOption]
- External MAP: any analog input, 1M pull-down, calibration table `mapSensorCal`. Sensor presets: [shared-sensors.md](shared-sensors.md).

## 6. Wideband controller

- Built-in controller for Bosch LSU 4.2 and LSU 4.9; `Sensor type` list: "Narrow band" (default), "Wide band (LSU 4.2)", "Wide band (LSU 4.9)", "External controller", "ECUMASTER LAMBDA to CAN (id 0x664)", "ECUMASTER LAMBDA to CAN (id 0x644)", "Haltech Lambda controller (id 0x2B1)",
  "User defined CAN". Pins: B6 Vs, B19 Ip, B22 Rcal, B33 VGND, G19 heater, sensor +12 V through a 3 A fuse (drawings in [pinouts.md](pinouts.md) section 6). [enum: oxygenSensorType; def: oxygenSensorType]
- There is no Rcal setting in V3: no symbol with "Rcal" exists in `version3_061.xml` (pin B22 goes to the sensor's trim resistor; how the controller reads it is not documented). Classic asks for the value by hand (section 12).
  [pdf: pinout-black p2; manual-classic p43]
- LSU 4.9 on a main board older than revision "O": install 150 kOhm between WBO Vs (B6) and +5 V (B26). Revision "O" has it on the PCB. Revision shown in the client under Help / About. V2.150 already asked for the resistor
  ("strongly recommend"). [pdf: manual-black p8; changelog2 p5; help: Sensorsandinputs#OxygenSensor]
- Tools / Calibrate WBO circuit: sensor plug disconnected, runs automatically, improves accuracy near lambda 1, recommended for boards older than "O"; the value is stored in the Logbook ("WBO cal"), independent of project and firmware; channel
  "WBO is calibrating". [help: GeneralHelp#calibrate_wbo_circuit; pdf: guide3 p45, p70; logdef: wboCalibration]
- Heater modes `Heater mode` (LSU only): "Conservative heat up" (default), "Fast heat up", "Always active (may short sensor life)". [enum: wboHeaterModer; def: wboHeaterMode]
- Sensor temperature channel is estimated from the Nernst cell resistance; shown values start near 620 C, 0 means not hot enough or fault. Other channels: `WBO IP ADC`, `WBO RI`, `WBO VS`, `WBO IP Meas.` (mA, divider 1024),
  `WBO Heater DC`. LSU limits quoted by the help: 930 C continuous, 1030 C short term; mount at least 10 degrees off horizontal, preferably vertical, close to the engine, never in a pocket with condensate; LC and ALS shorten sensor life.
  [help: Sensorsandinputs#OxygenSensor; logdef: wboTemperature, wboIPMeas, wboRI]
- Second lambda (external controller, shown as `Lambda 2`): "Lambda 2 enable" with "Disable", "Analog input", the two "ECUMASTER LAMBDA to CAN" ids, "Haltech Lambda controller (id 0x2B1)", "User defined CAN". [enum: lambda2Source; def: wbo2Enable; help: MiscElements] Lambda strategy: [lambda.md](lambda.md).

## 7. DBW throttle and stepper hardware

- One throttle motor on H-bridge 1 (G2, G10) with "DBW Mode" = "Use H-BRIDGE 1". Alternatives: "Use DUAL H-BRIDGE CAN" (ECUMASTER module, required for the BMW S54 ITB because its current is too high for the built-in bridge; module firmware 12.1 or later,
  control frame ID 0x774) and "Use ITB BMW module" (external MOSFET driven from an AUX, INJ or H-bridge output, closing only by the return spring). "Max output current" (50 to 100 percent, default 100) limits the motor drive. [enum: dbwMode; help: DBW#DBW;
  def: dbwMaxCurrent; menu: DBW/Parameters]
- Sensors: V3 puts the throttle position sensor on the TPS input (B18, reassignable) and the pedal on analog inputs; V2 did the opposite. Both sensors of each pair should be connected. The booklet describes two processors that check each other
  and a stuck-throttle strategy; auto calibration lives in Tools / DBW calibration tool. [help: DBW#DBW; pdf: migration p7; booklet p10]
- Stepper idle valve: types "Stepper" (bipolar) and "Unipolar stepper"; for unipolar motors the common wire goes to +12 V (V2.098 fix). Step rate "Frequency" 8 to 500 Hz (default 20), "Stepper steps range" 1 to 500 (default 100), "Keep stepper powered above MAP" for boost.
  Which output pair drives the stepper is not documented for V3 (section 4 of [pinouts.md](pinouts.md)). [enum: idleValveType; help: Idle#Airflow/Actuator; def: idleFrequency, idleStepperNumSteps; pdf: changelog2 p14]

## 8. CAN, serial, USB, firmware update, logging

- **CAN**: one bus, B12 CAN H, B25 CAN L, CAN 2.0B. Speed list: "1 Mbps", "500 Kbps", "250 Kbps", "125 Kbps"; the V3 definition default is index 1, "500 Kbps" (V2 and Classic default 0, "1 Mbps"). Internal 120 Ohm termination is a setting
  ("Enable terminator 120Ohm", default on). Twisted pair, 120 Ohm at both ends of a linear bus, all devices on one speed [help: CANSerial]. Log channels `CANBUS State` ("BUS OK", "MODULE DISCONNECTED", "BUS ERROR"; the manual's causes: wrong speed, no termination, CAN H
  and CAN L swapped, ID collision), `CANBUS load`, `CANBUS overload`, `CANBUS Rx buffer full`. [pdf: manual-black p4, p8-9; enum: canBUSSPeed, canBusState; def: canBusSpeed, canBusTerminator; logdef: canBusLoad, canBusOverload]
  Streams, user CAN and IDs: [can.md](can.md), [can-stream.md](can-stream.md).
- **Serial**: RS232 on B11 (TXD) and B24 (RXD) under CAN, Serial / Serial / Device: "None", "AIM Dashboard", "Race Technology Dashboard", "ECUMASTER serial protocol", "ECUMASTER logger EDL-1 (firmware 1.19 or higer)", plus "EMU classic serial protocol
  compatibility". The logger needs ground, RXD to B11, TXD to B24 and 5 V from B26. Voltage levels on the pins beyond "RS232" are not documented. [enum: extensionPortDevice; def: emuClassicSerialCompatibility; pdf: edl1 p4-5]
- **USB**: port with galvanic isolation, no adapter needed; the client must be installed before first connection. [pdf: booklet p18; manual-black p9]
- **Firmware update** from the client (File / Upgrade firmware): disconnect all injectors and coils first, do not interrupt, save the project beforehand, do not start on an unstable laptop supply; a failed upgrade is repeated after restarting the device. [pdf: guide3 p6]
- **Logging.** No internal data logger. The client logs live over USB. The guide lists channel rates of 25, 50, 100 or 200 Hz (V3), the help 250 Hz for Analog 4 (section 4): a contradiction; the comparison
  sheet says 25 Hz for the Black. The EDL-1 external logger writes an SD card (FAT32, SDHC 4 GB or larger) at about 20 hours per GB on V3, 35 hours on V2.
  The device keeps a Logbook in internal flash (Tools / Logbook): maximum RPM, MAP, CLT, IAT, time at full throttle, maximum EGT, maximum VSS, error codes since last reset, watchdog reset count, WBO calibration, time of the last Make permanent.
  [pdf: guide3 p47, p70; comparison p1; edl1 p6; manual-black p5; help: Sensorsandinputs#Analoginputs]
- Bluetooth: the BT module (BTCAN) sends data to Android dashboards; "Send data to BTCAN module" is a CAN setup option. [pdf: booklet p18; def: sendEcumasterDataToBTModule]

## 9. Installation and wiring rules

Mounting [pdf: manual-black p5-6]:
- Inside the cabin if possible; away from water, mud, the exhaust and the turbo; nothing moving behind it; out of the crew's easy reach.
- Any orientation, heat sink fins up or 0 to 90 degrees from up preferred, never upside down; at least 20 mm free around the case; plugs reachable with room to unplug.
- One M6 mounting point; not directly on chassis or firewall, rubber-metal silent blocks if shock or vibration is heavy.

Wiring [pdf: manual-black p6-7; wiring-black p1; help: Sensorsandinputs#Digitalinputs]:
- Shortest runs possible; shielded cable for crank and cam sensors (VR especially); route power and ground apart from signal wires.
- Grounds to a common point, ground loops avoided; power grounds to one engine point with 16 gauge minimum (example drawing).
- CAN: twisted pair, 120 Ohm at both ends, no branches. Wire gauge by load current.
- Knock and VR shields grounded at one end (Classic manual and help).
- Coils, injectors and the LSU heater supply from fused +12 V (example drawing); the LSU +12 V through a 3 A fuse (help drawings).

## 10. What needs external hardware

| Need | Hardware | Source |
| --- | --- | --- |
| SD card logging | ECUMASTER EDL-1 on the serial port | [pdf: manual-black p5; edl1 p4] |
| High-current electronic throttle (BMW S54 ITB) | DUAL H-BRIDGE CAN module (firmware 12.1 or later), or an external MOSFET module | [help: DBW#DBW] |
| Direct injection | not supported ("No"); GDI drivers belong to EMU PRO | [pdf: comparison p1] |
| More analog, EGT, lambda channels | CAN modules, see [shared-can-modules.md](shared-can-modules.md) | not in the EMU Black sources |
| Second wideband | external controller on an analog input or on CAN | [def: wbo2Enable] |
| Wireless dash | BT module | [pdf: booklet p18] |
| Dashboards, PMU, ADU | CAN or serial; see [shared-pmu-adu.md](shared-pmu-adu.md) | [pdf: adu-black p2] |

## 11. Board revisions

- Main board revision is read in the client under Help / About. Revision "O": LSU 4.9 resistor on the PCB; WBO calibration matters less. Revision "P" or later: independent switch inputs that tolerate positive voltage.
  The help adds that devices "with a USB-C or Micro USB port" and revision "O" need no resistor. [pdf: manual-black p8; help: Sensorsandinputs#OxygenSensor, Sensorsandinputs#Switches/Built_inswitches]
- The manual's document history: 1.1 updated connector specification; 1.3 LSU 4.9 information for boards below "O"; 1.4 ECU ground in the minimal configuration. [pdf: manual-black p14]

## 12. V2 and Classic differences

**EMU Black V2 firmware (same hardware).**
- CAN speed default is "1 Mbps" (V3: "500 Kbps"); the 120 Ohm terminator setting exists and defaults on, as in V3. [def2: canBusSpeed, canBusTerminator]
- No V2 help page mentions "Calibrate WBO circuit" (searched Help/EN); V3 has it. The 150 kOhm LSU 4.9 resistor advice dates from V2.150. [pdf: changelog2 p5]
- V2 ignition wiring must match firing order; V3 does not. V2 offers ignition output pairs and "Switch #1 (B10)" texts in the input lists ([pinouts.md](pinouts.md) section 10). [pdf: guide3 p87; enum2: ignitionOutputs]
- V2 DBW: pedal on the TPS input, throttle sensor on analog 1 to 6 (as the V3 help describes V2; the V2 help was not opened). [help: DBW#DBW]
- The V2 hardware manual 1.4 describes firmware 2.169 or later. [pdf: manual-black p1]

**EMU Classic hardware (older box, firmware 1.xxx, `.emu`).**

| Item | Classic | Source |
| --- | --- | --- |
| Connectors | two 24-pin FCI (48 pins); no battery +12 V pin; one "Power +12V" G18 | [pdf: pinout-classic p1; comparison p1] |
| Supply | 6 to 20 V, 400 mA, fuse 3 A | [pdf: manual-classic p9, p31] |
| Temperature | manual -40 to 100 C; comparison and catalogue AEC-Q100 Grade 2 (-40 to +105 C) | [pdf: manual-classic p9; comparison p1] |
| Size | 155 x 120 x 45 mm (catalogue) | [pdf: catalogue p14] |
| Max RPM | 12000 | [pdf: manual-classic p9] |
| Injectors | 6 protected, 5 A; up to 4 high-impedance injectors on one output | [pdf: manual-classic p9, p32] |
| Ignition | 6 outputs 7 A, passive or active coils; sequential to 6 cylinders, wasted spark to 12 | [pdf: manual-classic p9] |
| AUX | 6 protected 5 A; no flyback diode statement per pin; PWM solenoids need an external flyback diode | [pdf: manual-classic p32] |
| Stepper outputs | 4 outputs, 1 A (comparison: two H-bridges 0.8 A); two-state ground or +12 V, built-in flyback diodes; they can feed the ECU if the load is powered with ignition off | [pdf: manual-classic p9, p32; comparison p1] |
| Analog inputs | 7: TPS, IAT, CLT plus 4; fixed pull-up 2.2 kOhm on CLT and IAT; no selectable pull options; analog switch active above 4 V, inverted below 1 V; no dedicated switch inputs: use an analog input, MUX or CAM #2 | [pdf: manual-classic p9, p33-35] |
| Trigger | primary, CAM 1, CAM 2, VSS: VR or Hall, built-in pull-up on/off (2 kOhm on p32, 2K2 on p37) | [pdf: manual-classic p32, p37; def1: primTrigPullup] |
| MAP, BARO | built-in 400 kPa MAP and a separate built-in BARO sensor with its own offset ("Built in BARO offset") | [pdf: manual-classic p9, p41; menu1: Sensors setup/MAP Sensor] |
| Lambda | LSU 4.2 only; Rcal entered by hand; `wboRcal` raw value is twice the ohms (divider 2), default 200 (100 ohm), raw range 30 to 600 | [pdf: manual-classic p43-44; def1: wboRcal] |
| EGT | 2 K-type, wires B1, B9, ground B18, compensation cable required | [pdf: manual-classic p49] |
| Knock | 2 channels, 1 to 20 kHz | [pdf: manual-classic p9] |
| DBW | external DBW module on an injector, AUX or stepper output; 7.5 A fuse; stationary use only per the manual | [pdf: manual-classic p112; dbw-module p2] |
| CAN | external CAN module on the 6-pin extension; CAN speeds 1 Mbps, 500, 250, 125 kbps | [pdf: can-classic p1; manual-classic p122; comparison p1] |
| Serial | 5-pin extension port RXD, TXD, 3.3 V, GND, +5 V; AIM, Race Technology, ECUMASTER serial, CAN module, EDL-1, RaceChrono over serial BT | [pdf: manual-classic p122; enum1: extensionPortDevice] |
| PC link | USB A to A cable, USB port | [pdf: manual-classic p12; comparison p1] |
| Logging | live to PC at 20 Hz; SD only through the EDL-1 (40 hours per GB) | [pdf: comparison p1; edl1 p6] |
| Grounds | device ground B17, sensor ground B18, power grounds B24, G17, G24; disconnecting grounds in operation can damage the unit | [pdf: manual-classic p31-32] |

CAN module port analog channels EXT ANALOG #1 to #4 sit on the module; the Classic list `analogInputsCAN` has "CAN Analog #1" to "#4", presumably these. [pdf: can-classic p1; enum1: analogInputsCAN]

## 13. Conflicts between the sources

- Enclosure: manual and comparison IP60; booklet "IP 65" in the table and "IP67 enclosure" in the text. [pdf: manual-black p4; booklet p3-4]
- Size: manual 150 x 72 x 31 mm; the 2026 drawing 154 x 76.1 body with 34.26 depth; booklet 150x72x31. [pdf: manual-black p4; spec-black p1]
- Fuses: spec 15 A battery and 5 A ignition switch; wiring example 20 A and "any fuse". [pdf: manual-black p4; wiring-black p1]
- Ignition output current: 7 A (15 A peak) pinout, 15 A booklet, 10 A in stale V3 lists. H-bridge: 6.5, 6, 7 and 8 A in four places. [pdf: pinout-black p2; booklet p4; manual-black p4; help: Boost]
- Default CAN speed: manual "1 Mbps (default)"; V3 definition default "500 Kbps". [pdf: manual-black p4; def: canBusSpeed]
- Analog and trigger pull-up values: V3 help says 4.7k in analog inputs and a 2K Hall pull-up; the V3 lists show 4K7, 1K, 820 Ohm. [help: Sensorsandinputs; enum: pupdList]
- Baro: Black has none per the help, Classic has one per manual and comparison; V3 offers "Use internal MAP as BARO". [help: Sensorsandinputs#MAPBARO; pdf: manual-classic p9]
- Classic H-bridge: manual 1 A "AUX / Stepper" outputs, comparison 2 H-bridges 0.8 A, catalogue "2 x H-Bridges". [pdf: manual-classic p9; comparison p1; catalogue p14]
- Classic Rcal range: manual 30 to 300 ohm; definition min 30 with divider 2 gives 15 ohm lower bound. [pdf: manual-classic p43; def1: wboRcal]
- Black USB connector: USB-C (manual, and the socket in the drawing) versus Micro USB (comparison). [pdf: manual-black p7; spec-black p1; comparison p1]

## Flaws to look for

- LSU 4.9 selected on a board older than revision "O" with no 150 kOhm resistor from B6 to B26: lambda noise or offset near lambda 1; log `WBO VS`.
- `oxygenSensorType` left at 0 ("Narrow band", the V3 default) with a wideband on the wires: `Lambda` is not the LSU value.
- Ignition outputs on "Coils without amplifier" with smart coils (or the reverse): no spark in the Test outputs strobe check.
- The ECU ground B28 not connected, or ground wires to different engine points: noisy analog channels and trigger errors (Classic manual) and a dead unit on the bench (manual 1.4).
- A switch to ground on an analog input left on "1M Pulldown": the input never leaves 0 V.
- Hall sensor with `primTrigPullup` still "Pulldown 4K7" (the default) or a VR sensor with a pull-up chosen.
- CAN speed left at 500 Kbps in a V3 project while the dash or logger expects 1 Mbps; `CANBUS State` shows "BUS ERROR".
- A bridge motor above 6.5 A on H-bridge 1 or 2: the pinout limit is 6.5 A, the EWG help says 8 A; for the S54 ITB the help requires the DUAL H-BRIDGE CAN module.
- A PWM solenoid on AUX 1, AUX 2 or an injector pin expecting flyback protection: the pinout lists the built-in diode for AUX 3 to 6 only.
- Log `Battery voltage` under 8 V (gauge alarm) or `ECU Temperature` near 120: supply or heat problem.
