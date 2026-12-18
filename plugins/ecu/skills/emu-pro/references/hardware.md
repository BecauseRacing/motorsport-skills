# EMU PRO: hardware

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. PRO-8 versus PRO-16
- 2. Power, ground and 5 V supplies
- 3. Injector, ignition and auxiliary outputs
- 4. H-bridge outputs
- 5. Inputs: digital, analog, precision analog, knock
- 6. CAN, LIN, USB logging and the PC link
- 7. External hardware: GDI Driver, Diesel Driver, others
- 8. Wiring examples
- 9. LT1/LT4 plug-in kit
- 10. Conflicts between the sources
- Flaws to look for

Pin tables are in [pinouts.md](pinouts.md), sensor setup in [sensors.md](sensors.md). Lambda: [lambda.md](lambda.md),
throttle and pedals: [dbw.md](dbw.md), crank and cam: [trigger.md](trigger.md), knock: [knock.md](knock.md), ECUMASTER
sensors and CAN modules: [shared-sensors.md](shared-sensors.md), GDI strategy: [gdi.md](gdi.md).

## 1. PRO-8 versus PRO-16

| | PRO-8 | PRO-16 |
| --- | --- | --- |
| Connectors | 3x AMP Superseal 1.0 (A, B, C), "96 pins" in the sheet, 94 pin rows in the pinout | 4x (A to D), 120 pins |
| Size, weight | 165 x 95 x 38 mm, 464 g | 197 x 95 x 38 mm, 561 g |
| Injector outputs (peak and hold, 8 A) | 8 | 16 |
| Ignition outputs (15 A) | 8, active or passive | 12 active, or 10 passive |
| Auxiliary low side outputs (5 A) | 12 | 16 |
| H-bridges (8 A in the sheet, 7 A in the pinout) | 3 | 4 |
| Digital inputs (VR or Hall) | 8 | 10 |
| Analog inputs (12 bit) | 16 | 20 |
| Precision analog inputs (16 bit) | 4 | 8 |
| EGT inputs (precision analog) | 4 | 8 |
| Inputs / outputs as counted by the maker | 24 / 31 | 30 / 46 |

- Both: IP65 CNC aluminium case, AEC-Q100 grade 1 (-40 to +125 C), supply 6 to 22 V, 2x CAN 2.0 A/B, 1x LIN, 2 knock
  inputs, 2 internal LSU 4.9 lambda controllers (up to 4 sensors supported), 2 DBW channels, up to 4 VVT channels, USB
  flash logging, logging up to 500 Hz, rpm limit tested up to 20,000, two independent 5 V sources, PC link over a USB
  to CAN interface. [pdf: manual p4-5], [pdf: comparison p1]
- The catalogue says up to 12 cylinders and table sizes up to 32x32x15; the manual describes the PRO-8 as intended for
  engines up to 8 cylinders. [pdf: catalogue p9], [pdf: manual p3]
- The maker's I/O counts reproduce as: inputs = digital + analog (precision, knock and WBO not counted), each
  function counted, so the PRO-16's 2 shared input pins (Digital 9/10 = Analog 19/20) count twice (8+16 = 24;
  10+20 = 30, from 28 pins); outputs = injectors + ignition + auxiliary + H-bridges, with the PRO-16's 2 shared
  output pins (Ignition 11/12 = H-bridge 4A/4B) counted once (8+8+12+3 = 31; 16+12+16+4-2 = 46). So the two totals
  count shared pins differently. The arithmetic is mine; the sheets do not say how they count. [pdf: manual p4],
  [pdf: pinout16 p7]
- The client enforces PRO-8 limits in a PRO-8 project (client 91.1) and fixed a leftover in 91.2. "File / Change
  target device" switches between them offline. [pdf: changelog p46], [pdf: guide p8]
- The PRO-8 needs EMU PRO firmware 261.2 or later for all 8 channels of an EGT to CAN module. [pdf: changelog p3]
- The PRO-16 pinout document is for boards Rev.F or newer (serial 101-2242-xxxxx and up). [pdf: pinout16 p1]
- Firmware families: 261 is current; 216, 225 and 226 still receive legacy fixes. [pdf: changelog p2]

## 2. Power, ground and 5 V supplies

- Operating voltage 6 to 22 V with ISO 7637 transient immunity. [pdf: manual p4]
- Supply pins: +12V supply on B8 and B14 (constant or switched; powers the ECU and the H-bridges); +12V switched on
  B15 turns the ECU on and off. Delayed turn-off works only if the supply is a constant battery feed.
  [pdf: pinout16 p1], [pdf: manual p8]
- Bench minimum: one supply pin (B8 or B14), one ground (A11, A17, A19, B19 or C30), +12V switched B15, CAN 1 high A31
  and low A32. A full installation connects all supply and ground pins. [pdf: manual p8]
- Grounds: the PRO-8 has five power grounds (A11, A17, A19, B19, C30), the PRO-16 six (plus D18). All go to one main
  ground point; the current of every output switched to ground flows through them. Digital GND (A20, B9) and analog GND
  (C29, and D17 on the PRO-16) are for sensors only and must not be tied to chassis or other grounds. [pdf: pinout16 p1]
- Example installation: supply fused 30 A, +12V switched on any fuse (signal input below 1 mA), power grounds to a
  single point on the engine with 16 gauge wire minimum; coils and injectors are fed from switched +12 V through a
  fuse. [pdf: wiring-4cyl p1]
- Delayed turn-off (`ecu/delayedTurnOff`): `minTime` default 0, `maxTime` default 30 raw (divider 10, so 3.0 s),
  `channel` default one, `stopEngine` default 1. Needs separate battery and ignition wiring; the ECU restarts 0.5 s
  after the ignition returns during the delay. [def: ecu/delayedTurnOff/maxTime], [help: ecu#delayedTurnOff]
- Supply channels: `ecu/batteryVoltage` (u16, divider 100, V), `ecu/batteryVoltageUnfiltered` (raw x 23 / 2455 V),
  `ecu/batteryVoltageFilter` (u8, raw default 15, divider 0.5, shown as 30 ms, raw range 0 to 15),
  `ecu/boardTemperature` (s16, raw x 125 / 1024 - 50 C), `ecu/fiveVoltSourceA` and `fiveVoltSourceB` (u16, raw x 10 /
  4095 V). The scaling order (multiplier, divider, offset) is read from the attribute names, not documented; check
  against a log. [def: ecu/batteryVoltage], [def: ecu/boardTemperature], [def: ecu/fiveVoltSourceA]
- 5 V sources: A on A12 and B12, B on C27 and C28. Sensors can reference "5V absolute", "5V output A" or "5V output
  B"; "5V absolute" means no compensation; the A and B options compensate using the selected output. [pdf: pinout16 p1],
  [enum: eSensorReference], [help: sensors#clt/voltageReference]
- Current per 5 V source: 2 A in both pinout PDFs, 2x 500 mA in the comparison sheet (section 10). [pdf: pinout16 p1],
  [pdf: comparison p1]
- Hardware self-checks in logs: `ecu/injChip1State` to 4 and `ecu/auxChip1State` to 4 (MC33816 driver chips: OK 0, SPI
  error -1, self-test error -2, checksum error -3, driver error -4), `ecu/lambdaChip1State`, `ecu/knockChipState`,
  `ecu/boardGpioState` (bits Chip 1 to 4 error), `ecu/resetCause` (POR, BOD, EXT, WDT, JTAG, BOD33, CLIENT, CPUERR).
  [def: ecu/injChip$State], [enum: eMC33816ChipState], [enum: eBoardGpioState], [enum: eKnockChipState],
  [enum: eLambdaChipState], [enum: eResetCause]

## 3. Injector, ignition and auxiliary outputs

- Injector outputs are low side, drive low or high impedance injectors (peak and hold on low impedance), and double as
  auxiliary outputs (on/off, PWM, current control). Peak current 8 A, constant 5 A, turn-off clamp 36 V, flyback diode
  built in, short circuit, overcurrent and open load diagnostics, current measurement. [pdf: pinout16 p3]
- Auxiliary outputs: low side, constant 5 A, PWM up to 2000 Hz, 10 kOhm pull-up to +12 V built in, same diagnostics.
  An unconnected aux pin therefore sits near +12 V [assumed]. [pdf: pinout16 p3]
- Auxiliary 1 to 4 can be the LSU 4.9 heater outputs of the lambda controllers (list
  `eLambdaControllerHeaterOutputIdx` holds Auxiliary 1 to 4 only). [enum: eLambdaControllerHeaterOutputIdx]
- Output current is a log channel on every injector and auxiliary resource: u8, raw x 3050 / 32767 = A (gauge 0 to
  25), 5 Hz. [def: resources/injectors/current], [def: resources/auxes/current]
- Per-output test: Tools / Test outputs (on/off, PWM frequency, per-cylinder sequences for injectors and ignition);
  Tools / Assigned outputs lists what each output does. Injector test types: On/Off, PWM, Saturated, Peak and Hold;
  auxiliary test types: On/Off, PWM only. [pdf: guide p10], [def: resources/injectors/testingEnabled/type],
  [def: resources/auxes/testingEnabled/type]
- Injector type (`fuel/rail1/injSetup/type`, same on rails 2 and 3): "Saturated" 0, "Peak and hold" 1, "Boost, peak,
  hold - GDI Driver" 2. Setup defaults: `pwmFreq` 10000 Hz (range 16 to 20000), `peakCurr` 60 (divider 10, 6.0 A),
  `peakTime` 2000 (divider 1000, 2.0 ms), `holdCurr` 30 (3.0 A). [enum: eInjectorType],
  [def: fuel/rail1/injSetup/pwmFreq]
- Ignition: coil type `ignition/coils/type` is "Active" 0 (coil with a built-in or external ignition module) or
  "Passive" 1 (coil without any module); control method "Sequential" 0 or "Wasted spark" 1; up to 12 cylinder
  assignments (`ignition/coils/cylinderOutputs`). An active coil's input is driven at 8 V logic level (12 V on outputs
  11 and 12), max 80 mA; a passive coil is driven directly by the output (15 A peak). That a passive coil needs no
  separate igniter is my reading of the "without a module" text [assumed]. [enum: eCoilType], [help:
  ignition#eCoilType], [enum: eIgnitionCtrlMethod], [def: ignition/coils/type], [pdf: pinout16 p3]
- Ignition 11 and 12 (PRO-16) drive active coils only and share pins D14 and D20 with H-bridge 4A and 4B.
  [pdf: pinout16 p3]

## 4. H-bridge outputs

- Each H-bridge has an A and a B output. Use it as a full bridge (motor or throttle, on A and B) or as two single
  push-pull outputs. In single mode only the B outputs accept PWM; the PWM output lists contain B outputs only. Max
  8000 Hz, 7 A constant. [pdf: pinout16 p3], [enum: ePwmOutputIdx]
- Single output active state (`resources/hbridgesA/activeState`, `hbridgesB/activeState`): "Low side (GND)" 1
  (default) or "High side (12V)" 2. [enum: eActiveState]
- Current limit per full bridge `resources/hbridges/currentLimit`: "1.5A" 0, "4.0A" 1, "6.6A" 2 (default), "8.6A" 3.
  The limit works only in full H-bridge use; single outputs keep only overtemperature and short detection. Current is
  sensed on the high side; when the limit is exceeded for 11 us the low-side output is switched to high (both outputs
  high), and the output returns to ground when the current is below the limit and 100 us have passed. Before firmware
  115 the limit was always 6.6 A. [enum: eHbridgeMaxCurrent], [help: resources#hbridges0/currentLimit],
  [pdf: changelog p26]
- Two H-bridges can be synced to raise the output current (electronic wastegate, custom DC motor); the sync list holds
  H-bridge 2, 3 and 4. [pdf: changelog p26], [enum: eHbridgeSyncedOutputIdx]
- State channel `resources/hbridges/state` is a bitfield: Write error 0, Wrong chip ID 1, Current limit 2, Current
  reduction 3, Overtemperature 4, Outputs disabled 5, Short to battery OUTA 6, Short to ground OUTA 7, Short to
  battery OUTB 8, Short to ground OUTB 9, Short across load 10, Undervoltage 11, Open load (hbridge) 12, Open load
  OUTA 13, Open load OUTB 14. `resetCommand` clears it. [enum: eHbridgeErrors], [def: resources/hbridges/resetCommand]
- Custom output PWM minimum for H-bridges is 10 Hz (16 Hz before) per the changelog, while the 261 definition still
  has `pwmFreq` minimum 16 ([outputs-custom.md](outputs-custom.md) section 6). [pdf: changelog p4]

## 5. Inputs: digital, analog, precision analog, knock

- Digital inputs: `sensorType` "VR" 0 or "Hall" 1 (default Hall), `pullupdn` "None" 0, "Pullup 1K" 1, "Pulldown 1K" 2,
  `filter` "No filter" 0, "Filter low" 1, "Filter medium" 2, "Filter high" 3, `threshold` u8 with divider 51 (0 to 5
  V), shown by the definition only for sensor type VR. Digital 1 is the crank input only and is not in the lists for
  other functions; max 120 V on Digital 1, 50 V on the others. [def: resources/digitalInputs/sensorType],
  [enum: eDigitalInputPuPd], [enum: eDigitalInputFilter], [pdf: pinout16 p2]
- Maximum signal frequency of the digital inputs is not documented in the PDFs, the manual or the help; only the
  tested rpm limit (20,000) and the analog measurement rate (500 Hz) are given. [pdf: manual p5], [pdf: pinout16 p2]
- The rpm source can be Digital 2 to 8 (and 9, 10 on the PRO-16), "Custom channel" or "Vehicle specific CAN Stream"; the
  speed source Digital 2 to 8 (9, 10) or "Custom channel" (GPS is commented out); turboshaft speed only Digital 5 or
  6. [enum: eRpmSensorSource], [enum: eSpeedSensorSource], [enum: eTurboshaftDigitalInputIndex]
- Analog inputs 0 to 5 V, voltage channel raw / 819 = V (u16). Pull-up/pull-down `pullupdn` is per input with these
  options only: Analog 1 to 8 and 17, 18: "1M Pulldown" 0, "10k Pulldown" 1, "10k Pullup" 2; Analog 9 to 12: "1M
  Pulldown", "2k2 Pulldown" 1, "2k2 Pullup" 2; Analog 13, 14, 19, 20: "1M Pulldown", "1k Pulldown", "1k Pullup";
  Analog 15: "1M Pulldown", "330R Pullup" 2; Analog 16: "1M Pulldown", "100R Pullup" 2. Default value 0 on all.
  [def: resources/analogInputs/pullupdn], [enum: eAnalogInputPuPd_10k], [enum: eAnalogInputPuPd_2k2],
  [enum: eAnalogInputPuPd_1k], [enum: eAnalogInputPuPd_330R], [enum: eAnalogInputPuPd_100R]
- Which sensor needs which pull and the three-point temperature calibration: [sensors.md](sensors.md).
- Precision analog: two converters, chip A for inputs 1 to 4 and chip B for 5 to 8 (PRO-16). Settings
  `ecu/precisionAnalogChipA/mode` "Single ended" 0 or "Differential" 1 (pairs 1+2, 3+4, 5+6, 7+8), `voltageRange` only
  " 512" (mV, value 5, older ranges removed), `sampleRate` only "250" (sps, value 5). The pinout PDFs promise 0-512 mV
  or 0-5 V; the 0-5 V range is not selectable in the 261 definition (section 10). Input `pullupdn` has the same options
  as the 10k analog list. Channel `voltage` is s16, raw / 128 = mV. Thermocouple K is a source of the temperature
  sensors and EGT. [def: ecu/precisionAnalogChipA/mode], [enum: ePrecisionAnalogMode], [enum: ePrecisionAnalogRange],
  [enum: ePrecisionAnalogRate], [def: resources/precisionAnalogInputs/voltage]
- Knock: two inputs (B16, B17), max 14 V, gain and input-filter frequency selectable; setup in [knock.md](knock.md).
  [pdf: pinout16 p2]
- Lambda: two LSU 4.9 controllers only (OEM GM oxygen sensors are not supported); an external controller can feed an
  analog or custom channel. [pdf: lt1-adapter p12], [enum: eLambdaSource]; details in [lambda.md](lambda.md).

## 6. CAN, LIN, USB logging and the PC link

- CAN 1: fixed 1 Mbps, no termination resistor inside; the PC software connects here only. CAN 2: software termination
  resistor; 1 Mbps, 500 kbps (default), 250 kbps or 125 kbps. [pdf: manual p4], [pdf: pinout16 p2]
- Project settings: `communication/can2/busSpeed` default 1 ("500 kbps"; options "1 Mbps" 0, "500 kbps" 1, "250 kbps"
  2, "125 kbps" 3), `communication/can2/terminationRes` default 1 (termination on). CAN 1 has no speed or termination
  setting. Error channels `communication/can1/errors`, `can2/errors`: Bus off, Acknowledge, Form, CRC, Stuffing, Bit,
  Passive mode, Bus off mode. [def: communication/can2/busSpeed], [def: communication/can2/terminationRes],
  [enum: eCanBusSpeed], [enum: eCanBusErrors]
- Termination: 120 Ohm at both ends of the twisted-pair bus, a linear bus, no branches. CAN 1 always needs external
  120 Ohm; the USBtoCAN has a switchable 120 Ohm terminator and, if no external terminator is fitted, its terminator
  must be on or communication will not work. [pdf: manual p9], [pdf: usb-can p3]
- PC link: a USB to CAN interface on CAN 1, either Ecumaster USBtoCAN, Peak PCAN-USB or Kvaser (the client shows which
  one in the status field). USBtoCAN: DB9 pin 2 CAN low, pin 7 CAN high, powered from USB, LED states in its manual; EMU
  Black and Classic cannot use it. [pdf: manual p4], [pdf: guide p15], [pdf: usb-can p3-5]
- Client CAN status for the USBtoCAN: OK; stuff or form = devices on the bus at different speeds; bitrec = no
  terminator; bitdom = CANL and CANH shorted; bit = two devices send the same ID with different DLC or data; ack = the
  interface is alone on the bus, or CANL or CANH is disconnected, or they are swapped; Offline = offline mode.
  [pdf: guide p16]
- CAN stream for dashboards: same structure as EMU Black, little endian, base ID default 1536 (0x600);
  `emuBlackStreamEnable` default 0 (off). See [can.md](can.md). [pdf: manual p10],
  [def: communication/emuBlackStreamBaseID]
- LIN: one bus on C26. `communication/linBusSpeed` default 1: "2400 bps" 0, "9600 bps" 1, "10400 bps" 2, "19200 bps"
  3, "Custom" 4 (`linBusSpeedCustom` 1000 to 20000 bps, default 9600); version "LIN 1.3" 0 or "LIN 2.0" 1, global
  (recommended) or per device (experimental). Devices in the definition: alternator "Denso 104211-2300" (LIN 1.3,
  19200 bps) and "Generic version B1" (FoMoCo H1BT-10300-EC LIN 2.0 10400 bps; Denso 104211-1052 LIN 1.3 19200 bps);
  wipers "Ford Fiesta MK7" (LIN 2.0, 10400), "Toyota Supra MK5" (LIN 2.0, 19200), "Bosch WDA" (LIN 2.0, 19200); water
  pump "Pierburg CWA400" (LIN 2.0, 19200). [def: communication/linBusSpeed], [enum: eLinBusSpeed],
  [enum: eLinBusVersion], [enum: eAlternatorLinModel], [help: outputs#eAlternatorLinModel], [enum: eLinWipersModel],
  [enum: eLinWaterPumpModel], [pdf: changelog p7]
- SENT: the PRO has no SENT pins. SENT sensors connect to the GDI Driver, which sends the frames to the PRO over CAN
  (`communication/sentOverCAN`: `sent12Enable`, `sent34Enable`, `canChannel` default CAN 1, `canFrameIdSent12` default
  4, `canFrameIdSent34` default 5, `canDriverOutBaseId` default 1776 = 0x6F0). Frame formats "Single sensor" 0, "Dual
  sensor 12/12 bit" 1, "Single secure" 2, set for the whole SENT interface. [pdf: gdi-driver p20-22],
  [def: communication/sentOverCAN/canDriverOutBaseId], [enum: eSentMsgFormat]
- USB logging port: B10 D-, B11 D+, B9 digital GND, B12 +5 V (source A) feed a USB receptacle (drawn as a type A
  receptacle in the wiring example). Shield the cable and ground the shield at one end only (best: to a power ground on
  the ECU side, with no connection between USB ground and shield in the socket or drive); with D+ and D- swapped, the
  status shows Disconnected, Accessing USB, Disconnected. Drive: FAT32 only, 8 to 32 GB recommended, empty, about 11 h
  per GB; files in the root folder, split every 60 min by default (`logger/singleFileLenMax`). Status in
  `logger/flashDrive/state`: Disconnected 0, Accessing USB 1, Testing memory 2, Memory not ready 3, Mounting file system
  4, Waiting 5, Saving 6, Unrecognized file system -1, Memory is full -2, Memory too slow -3. Log contents are untested
  here; see [logging.md](logging.md). [pdf: howto-usblog p2-3], [pdf: howto-usblog p7-9], [pdf: wiring-4cyl p1], [def:
  logger/flashDrive/state], [enum: eFlashDriveState]

## 7. External hardware: GDI Driver, Diesel Driver, others

- Direct injection needs the GDI Driver (up to 8 injectors, "requires external module"); it is not an ECU and needs
  the PRO. The PRO can split fuel between port injectors on its own outputs and the direct rail. [pdf: comparison p1],
  [pdf: gdi-driver p3], [pdf: catalogue p7]
- GDI Driver data: supply 9 to 22 V; boost up to 70 V, 16 A, 800 us; peak up to 12 A, 1800 us; hold up to 6 A; 8
  injector and 2 pump valve drivers, 4 injector high sides each shared by a pair; 4 SENT inputs; one CAN bus (1 Mbps
  default, 500, 250, 125 kbps; no termination inside); 9000 rpm limit at full capacity; electromagnetic low-impedance
  injectors only, no piezo; mount below 70 C; injector cables 1.5 m maximum; 8 analog 0 to 5 V outputs listed as "not
  available yet". Configured with Light Client 2.4 or later over the same CAN. [pdf: gdi-driver p3-4],
  [pdf: gdi-driver p9], [pdf: gdi-driver p12]
- Pairing rule: paired injectors share a high side and the module refuses overlapping pulses, so pair cylinders half a
  cycle apart: split the firing order in two halves and pair first with first, second with second (4 cyl 1-3-4-2: 1&4,
  3&2; 6 cyl 1-5-3-6-2-4: 1&6, 5&2, 3&4; 8 cyl 1-5-4-8-6-3-7-2: 1&6, 5&3, 4&7, 8&2). [pdf: gdi-driver p9-11]
- The GDI Driver's control inputs are active low with 2k2 pull-ups, so they take the PRO's low-side injector outputs (or
  an H-bridge output for the pump control). Low-side pump mode needs an external flyback diode. [pdf: gdi-driver p6],
  [pdf: gdi-driver p33], [pdf: wiring-gdi8 p1]
- Diesel Driver: only in the 2026 catalogue (release Q4 2026): 8 solenoid injectors, boost 40 to 70 V, up to 26 A, 4
  current-controlled pump or relief-valve outputs up to 2.5 A, 2 SENT inputs, "completely new firmware for EMU PRO".
  The client 261.5 definition, help, software guide and changelog contain no diesel entry, so no diesel project can be
  made with this client. No manual exists. [pdf: catalogue p6]
- Other external parts that the sources name: ECUMASTER Dual H-Bridge over CAN (a DBW output choice, "ECUMASTER Dual
  H-Bridge CAN"), CAN I/O module and CAN keyboards, EGT to CAN, lambda to CAN, GPS to CAN; see [dbw.md](dbw.md) and
  [shared-sensors.md](shared-sensors.md). [enum: eDbwOutputIdx], [def: communication/canSwBoard/mode]
- Dual H-Bridge IDs: EMU PRO defaults are CAN ID 0x770 and CAN Input ID 0x773; the module's own default input ID is
  0x774, and its default stream base 0x770 is also the Shiftec gear frame default. See [can.md](can.md) section 9.
  [def: dbw/throttles/dualHBridgeCanInputId], [pdf: hbridge p15], [def: drivetrain/gearbox/shiftec/gearFrameId]

## 8. Wiring examples

All three drawings state that other pins can be used. Pin numbers below are read from the drawings (checked on the page
images).

4-cylinder engine with DBW and two VVT [pdf: wiring-4cyl p1]:
- Crank on Digital 1 (A21) with Digital GND A20, "always connect crank to Digital 1"; cam intake Digital 2 (A13), cam
  exhaust Digital 3 (A22), fed from 5 V source A (A12).
- MAP on Analog 1 (C10) with Analog GND C29, "always connect MAP to Analog 1"; knock Knock 1 (B16), shielded.
- Fuel pressure Analog 6 (C20), oil pressure Analog 7 (C4), DBW throttle position Analog 2 and 3 (C18, C11),
  accelerator pedal Analog 4 and 5 (C19, C12), coolant Analog 9 (C21) and intake air Analog 10 (C5) (both on the 2k2
  pull inputs). 5 V source B (C27, C28) feeds the pressure sensors, throttle, pedal and MAP.
- DBW motor on H-bridge 1A and 1B (C6, C25). LSU 4.9 on WBO 1 (IP B20, VS B21, RCAL B22, VGND B23), heater on
  Auxiliary 1 (B1).
- Injectors 1 to 4 on A2 to A5; ignition 1 to 4 on A30 to A27; VVT intake solenoid Auxiliary 7 (B7),
  VVT exhaust Auxiliary 6 (B6); radiator fan relay Auxiliary 5 (B5); fuel pump relay Auxiliary 8 (B13); tacho output
  Auxiliary 10 (C1). The drawing notes that all auxiliary outputs have an internal flyback diode to +12 V.
- Supply B8, B14 (30 A fuse), switched B15, USB flash B9, B11, B10, B12, CAN 1 A31, A32 to the USBtoCAN with 120 R at
  each end.

8-cylinder engine with GDI Driver, firing order 1-5-4-8-6-3-7-2 [pdf: wiring-gdi8 p1]:
- PRO injector outputs to GDI control inputs: Injector 1 (A2) to A control (GDI A12), Injector 6 (A7) to B (A11),
  Injector 5 (A6) to C (A10), Injector 3 (A4) to D (A9), Injector 4 (A5) to E (B9), Injector 7 (A8) to F (B10),
  Injector 8 (A9) to G (B11), Injector 2 (A3) to H (B12).
- Pump controls from H-bridge 3A (C8) to pump 1 control (A8) and H-bridge 3B (C17) to pump 2 control (B13); the
  drawing notes any injector or H-bridge output can be used.
- GDI injector pairs: A,B high side to cylinders 1 and 6; C,D to 5 and 3; E,F to 4 and 7; G,H to 8 and 2. Pump 1 and 2
  valves on the pump high and low side pins.
- GDI supply on A19, A26, B14, B20 through a fuse, power grounds A20, A14, B19, B26 to the ground point. CAN: PRO A31
  and A32, GDI B24 (high) and B23 (low), 120 R at both ends, USBtoCAN on the same bus. Gauges in the drawing: +12V and
  ground 16 AWG, injector and pump wires 20 AWG.

4-cylinder engine with GDI Driver and SENT, firing order 1-3-4-2 [pdf: wiring-gdi-sent4 p1]:
- PRO Injector 1 (A2) to A control, Injector 4 (A5) to B, Injector 2 (A3) to E (B9), Injector 3 (A4) to F (B10),
  Injector 8 (A9) to pump 1 control (A8). Pairs: A,B on cylinders 1 and 4, E,F on cylinders 2 and 3.
- A SENT sensor on the GDI Driver: +5 V source A21, SENT 1 A24, Digital GND A23. The PRO reads it over CAN (section
  6).
- Supply, grounds and CAN as in the 8-cylinder example.

## 9. LT1/LT4 plug-in kit

- Kit for Chevrolet Camaro 2016 to 2019 and Corvette C7 2014 to 2019 with LT1 or LT4 engines (no ZR1/LT5), 7-speed
  manual or 8L90 automatic. It contains an EMU PRO-16, a GDI Driver, a USBtoCAN with cable, the adapter, three
  harnesses, a USBtoCAN DB9 to DTM2 harness, a flying-lead connector D and two LSU 4.9 sensors that replace the
  sensors ahead of the catalytic converters. The adapter specification is 9 to 16 V, AEC-Q100 grade 3 (-40 to +85 C),
  1537 g, 180 x 250 x 42 mm. [pdf: lt1-adapter p4-5], [pdf: lt1-adapter p14], [pdf: catalogue p10-11]
- Installation needs no change to factory wiring; the ECU wakes on vehicle wake-up signals (door, brake) and switches
  off when they end. Base maps: Camaro Gen6 LT1/LT4 v1.3 and Corvette C7 LT1/LT4 v1.3 (client 261.2.2 or later); the
  load step asks for engine, transmission, rail pressure sensor (SENT for 2017 and later, analog for up to 2016), fuel
  pump (Camaro only; duty cycle based with eLSD, target based with a mechanical LSD) and oil sump (dry or wet, both
  cars). Not supported: cylinder deactivation, skip shift. [pdf: lt1-adapter p12], [pdf: lt1-adapter p30-33], [pdf:
  lt1-camaro p19], [pdf: lt1-corvette p22-23], [pdf: changelog p1]
- Pin use (PRO connectors A, B, C): Ignition 1 to 8 and Injector 1 to 8 on coils and injectors; Digital 1 crank, 2
  cam, 5 MAF signal, 7 brake switch, 8 run/crank signal, 3 and 4 gear lever Y and X (manual), 6 transmission output
  shaft (manual); Analog 1 MAP, 3 and 4 pedal 1 and 2, 5 brake (auto) or clutch (manual) pedal, 6 oil pressure, 8 low
  fuel pressure, 9 oil temperature, 10 IAT from the MAF, 11 coolant, 13 park/neutral (auto), 14 rail pressure (analog
  variant), 15 baro from the MAF (LT4), 2 baro (LT1) or supercharger inlet pressure (LT4), 7 baro (LT4), 12 IAT (LT4).
  Auxiliary 1 and 2 LSU heaters, 3 coolant fan, 7 oil pressure regulator, 8 EVAP vent, 9 EVAP purge, 10 alternator
  control, 11 supercharger bypass (LT4), 12 intercooler pump (LT4). H-bridge 1A/1B throttle body, 2B camshaft
  solenoid, 3A starter, 2A high pressure pump control, 3B low pressure pump relay. Knock 1 and 2 per bank, WBO 1 and 2
  per bank. CAN 1 to the GDI Driver and PC (and GMLAN 3), CAN 2 GMLAN 1. [pdf: lt1-adapter p6-9]
- GDI Driver in the kit: pairs A,B injectors 1 and 6; C,D 5 and 8; E,F 4 and 7; G,H 2 and 3; pump 1 is the high
  pressure pump; SENT 1 throttle body position sensor, SENT 2 rail pressure (SENT variant). [pdf: lt1-adapter p9-10]
- Data received from the vehicle bus: wheel speeds, GPS, accelerometer, yaw rate, steering angle, and for automatic
  transmissions transmission temperature and shaft speeds. An automatic transmission can go into limp mode if CAN is
  interrupted by a firmware update, project upload or ECU replacement; selector in M with the cluster still showing D
  means limp mode is active. [pdf: lt1-adapter p33]

## 10. Conflicts between the sources

- Connector pin count of the PRO-8: comparison sheet "3x AMP Superseal (96 pins)"; the PRO-8 pinout lists 34 + 26 + 34 =
  94 rows. [pdf: comparison p1], [pdf: pinout8 p4-6]
- 5 V current per source: pinouts 2 A, comparison sheet 500 mA. Test: load a source with a known resistor and watch
  `ecu/fiveVoltSourceA`. [pdf: pinout16 p1], [pdf: comparison p1]
- H-bridge current: comparison sheet "8A", pinout "maximum constant current 7 A", client limit options up to "8.6A".
  [pdf: comparison p1], [pdf: pinout16 p3], [enum: eHbridgeMaxCurrent]
- Precision analog range: PDFs "0-512 mV or 0-5 V"; client offers " 512" only (other ranges removed); help text "-250
  to 250 mV"; channel gauge range +-6144 mV. [pdf: pinout16 p3], [enum: ePrecisionAnalogRange],
  [help: resources#precisionAnalogInputs0/voltage]
- Analog input pull "disabled" in the PDFs versus option "1M Pulldown" (value 0) in the definition. Whether value 0 is
  "disabled" in practice (a 1 MOhm pull-down) is not documented. [pdf: pinout16 p2], [enum: eAnalogInputPuPd_10k]
- PWM frequency: PDF maximum 2000 Hz for injector and auxiliary outputs; the injector output test allows 10000 Hz and
  the injector setup `pwmFreq` 16 to 20000 Hz (default 10000). What each frequency drives is not documented.
  [pdf: pinout16 p3], [def: resources/injectors/testingEnabled/pwmFreq]
- GDI wire gauge: GDI manual and pinout recommend 18 AWG for supply and ground; the wiring drawings show 16 AWG.
  [pdf: gdi-pinout p5], [pdf: wiring-gdi8 p1]
- Log file name: the software guide and the USB how-to both print the pattern as `YYYYMMDD_HHmm_ss.adulog` and the
  example as `20250617_1458_32.emuprolog`. [pdf: guide p142], [pdf: howto-usblog p8]
- The software guide describes "CAN 2 status" as read from the CAN controller "of the ADU display", a carry-over from
  the ADU guide. [pdf: guide p15]

## Flaws to look for

- CAN 2 left at the default termination (on) while the bus already has two terminators, or CAN 1 shared by a peripheral
  and the PC link without a terminator at each end of the bus. [def: communication/can2/terminationRes]
- A device on CAN 2 at a speed other than `communication/can2/busSpeed`; CAN 1 devices not at 1 Mbps.
  [pdf: pinout16 p2]
- H-bridge current limit left at 6.6 A for a load that needs more, or a full-bridge limit expected on single outputs.
  [help: resources#hbridges0/currentLimit]
- PWM assigned to an H-bridge A output; frequency above 8000 Hz on an H-bridge or above 2000 Hz on an auxiliary
  output. [pdf: pinout16 p3]
- Peak and hold injector setup (type 1) on high-impedance injectors, or type 2 without a GDI Driver on CAN.
  [enum: eInjectorType]
- GDI injector pairs that fire close together (paired injectors cannot overlap). [pdf: gdi-driver p9]
- An inductive load on an auxiliary output that is supplied from anything other than +12 V: the built-in flyback diode
  returns to +12 V. [pdf: pinout16 p3], [pdf: wiring-4cyl p1]
- Digital sensor on an analog GND or analog sensor on digital GND; grounds from sensors tied to chassis.
  [pdf: pinout16 p1]
- Project for a PRO-8 that references Injector 9 to 16, Ignition 9 to 12, Auxiliary 13 to 16 or H-bridge 4.
  [enum: eInjectorOutputIdx]
- Battery voltage channel below 6 V in a log: outside the stated operating range. [pdf: manual p4]
