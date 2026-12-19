# EMU Black: CAN bus, serial port, user CAN frames and CAN devices

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Bus hardware, bit rate, termination, status channels
- 2. CAN setup parameters
- 3. Vehicle CAN streams (CAN-Bus stream list)
- 4. OBD2
- 5. Serial port
- 6. User defined CAN stream
- 7. CAN inputs used by other strategies
- 8. CAN switch board, PMU keyboard and analogs, CAN keypad
- 9. Bluetooth, EDL-1, ADU
- 10. Bus plan: devices, CAN IDs, bit rates, clashes
- V2 and Classic differences
- Flaws to look for

Frame layout of the standard EMU stream: [can-stream.md](can-stream.md). Module, keypad, switch board and BT CAN
details: [shared-can-modules.md](shared-can-modules.md), [shared-can-io.md](shared-can-io.md). PMU and ADU:
[shared-pmu-adu.md](shared-pmu-adu.md). Pins: [pinouts.md](pinouts.md). Switch logic:
[inputs-switches.md](inputs-switches.md).

## 1. Bus hardware, bit rate, termination, status channels

- One CAN 2.0B bus; 11-bit and 29-bit IDs, DLC 0 to 8. [pdf: manual-black p4, p8] [help: CANSerial#CANSerial]
- Pins: CAN H B12, CAN L B25. RS232 TXD B11, RXD B24. [pdf: pinout-black p1] [pdf: adu-black p2]
- `CAN-Bus speed` (`canBusSpeed`): "1 Mbps" = 0, "500 Kbps" = 1 (default), "250 Kbps" = 2, "125 Kbps" = 3.
  [def: canBusSpeed] [enum: canBUSSPeed] The manual calls 1 Mbps the default; that is the V2 default
  ([can-stream.md](can-stream.md) section 7).
- `Enable terminator 120Ohm` (`canBusTerminator`, bool, default 1 = on): the internal terminator.
  [def: canBusTerminator] In the help the terminator is described inside the speed row, and the terminator
  row carries the stream-enable text by mistake. [help: CANSerial#CANsetup]
- Bus rules from the help: one rate for all nodes; 120 ohm at both ends; twisted pair; at 1 Mbps stubs under 30 cm,
  bus up to 40 m, 30 nodes; at 500 kbps stubs under 30 cm, 100 m, 30 nodes. Nothing for 250 or 125 kbps.
  [help: CANSerial#CANSerial]
- The PC connects by USB, not CAN. [pdf: manual-black p9] A USBtoCAN or PEAK adapter is needed only to record an OEM
  bus (VW coding, RX8 0x620, Clio immo). [help: CANSerial#CANsetup] [pdf: guide3 p71]

Log channels [logdef: canBUSState, canBusLoad, canBusOverload, CANRxBufferFull]:

| Channel | Name | Values |
| --- | --- | --- |
| CANBUS State | `canBUSState` | 0 BUS OK, 1 MODULE DISCONNECTED, 2 BUS ERROR [enum: canBusState] |
| CANBUS load | `canBusLoad` | % (raw / 2); load of CAN data sent by the ECU |
| CANBUS overload | `canBusOverload` | YES = more to send than the buffer holds; frames may be dropped |
| CANBUS Rx buffer full | `CANRxBufferFull` | YES = received frames may be lost |

BUS ERROR causes per the help: wrong speed, no termination, CAN L/H wiring error, ID clash. The help and guide list
only BUS OK and BUS ERROR; MODULE DISCONNECTED is in the log definition only. [help: CANSerial#CANSerial]
[pdf: guide3 p17]

## 2. CAN setup parameters

Menu `CAN, Serial / CAN setup` [menu: CAN, Serial/CAN setup]. Raw values; each cited `[def: name]`.

| Display name | Variable | Type, options (raw = text) | Default |
| --- | --- | --- | --- |
| Send EMU stream over CAN-Bus | `canBusSendEMUDataOverCAN` | bool | 0 |
| EMU stream base ID(HEX) | `canFrame600` | word, hex, 0-2047 | 1536 (0x600) |
| Send data to BTCAN module | `sendEcumasterDataToBTModule` | bool; sends on ID 0x7DB | 0 |
| OBD2 support | `canOBD2Support` | bool (section 4) | 0 |
| Bosch Motorsport ABS | `canBoschABS` | 0 None, 1 ABS M4, 2 ABS M5, 3 ABS MK60 E1/E5 [enum: boschABSType] | 0 |
| CAN-Bus stream | `canBusDashType` | section 3 [enum: canBUSDash] | 0 None |
| Mazda RX8 ABS type | `canRX8ABSModel` | 0 Model 02, 4 Model 02 B, 1 Model 03, 2 Model 04, 3 Model 05, 5 User def. | 1 |
| Mazda RX8 emulate power steering | `rx8EmulatePowerSteering` | bool | false |
| Vehicle CAN version | `vwCANVersion` | 6-bit, hex, 0-63 | 44 (0x2C) |
| Engine code | `vwEngineCode` | 6-bit, hex, 0-63 | 51 (0x33) |
| Send IMMO code (ID 0x511) | `sendClio3ImmoMessage` | bool | 1 |
| Sport mode on | `canLotusExigeSportRotary` | 0 Button, 1 Rotary switch at CAN analog 8 [enum: exigeSportRotary] | 30 (below) |
| Sport mode | `canLotusEliseSportMode` | switch list [enum: switches] | 0 None |
| Production year | `mavericProductionYear` | 0 2021, 1 2022 | 0 |
| Model | `machZType` | 0-7, e.g. 0 "900 premium dash, with smart shocks", 3 "900R, year 2024, standard dash" | 0 |
| Boost display unit | `machZBoostOnDashUnit` | 0 Metric, 1 Imperial | 0 |
| Type | `fordFocusType` | 0 RS, 1 ST | 0 |
| Version | `fiat500Version` | 0 EU EURO 5, 1 EU EURO 6, 2 US Version [enum: fiat500Model] | 0 |
| Reverse gear switch, Reverse gear switch GP | `fiat500ReverseGear` (both rows) | switch list | 0 |
| 4WD switch, Front diff. lock switch | `rzr4WDSwitch`, `rzrFrontDiffLock` | switch list | 0 |
| Drive mode switch | `rzrModeInput` | rotary or latching switch [enum: rotaryAndMSW]; switch position 0 Sport, 1 Rock, 2 Race (help) | 0 |
| EVO X spray indicator | `evoXICSprayIdnicator` | switch list | 0 |
| PMU analogs import | `pmuAnalogImport` | 0 Disable, 2 "Analog 1-8 (0x66a)", 1 "Analog 9-16 (0x66b)" | 1 |

`CAN-Bus speed` and the terminator are in section 1. Which rows the client enables, by `CAN-Bus stream` value, from
the rules in the menu tree [menu: CAN, Serial/CAN setup]. RX8 rows at 12; VW rows at 4 and 63 (rules also name
27 and 33, which the V3 list does not have); IMMO at 20; Sport mode on at 28; Sport mode at 43 and 44;
Production year at 55; Model and Boost display unit at 56; Type at 10; Version and Reverse gear switch at 16;
Reverse gear switch GP at 58; EVO X spray at 19; RZR switches at 62. Bosch ABS and PMU analogs import are always shown.

Definition quirks: `canLotusExigeSportRotary` is a 1-bit field with divider 2, unit %, default 30 and min 2, left
over from another use; only 0 and 1 exist. `machZType` is a 2-bit field (0-3) but its list goes to 7; how options 4-7
are stored is not documented (check a saved project). [def: canLotusExigeSportRotary, machZType] A definition `max`
below the highest option (`canBoschABS`, `canRX8ABSModel` max 1) is common for drop-downs and is not a bound: the
list decides which values are valid.

- Bosch ABS: reads wheel speeds from the Bosch module; select "Vehicle specific CAN" as wheel speed source. The
  help names M4 and M5 only. [help: CANSerial#CANsetup]
- VW coding: the ECU must send the coding the OEM ECU sent, or ABS and ESP may misbehave. Record the OEM bus, run
  `Tools / Decode VW coding`, which fills the VW parameters (CAN version, engine version, gearbox code, MDI torque,
  cylinders, engine type). With the DSG strategy, set coding in the DSG configuration. [help: CANSerial#CANsetup]
  [pdf: guide3 p71-72] With DSG enabled a VW stream is sent automatically, so another car's stream can be chosen if
  IDs do not clash. [pdf: migration p13] DSG settings: [gearbox-dsg.md](gearbox-dsg.md).

## 3. Vehicle CAN streams (CAN-Bus stream list)

`canBusDashType` options, value = text, exactly as listed [enum: canBUSDash]: 0 None; 17 AEM; 61 Alfa Romeo GT V6
937/947; 4 Audi / Volkswagen PQ35; 63 Volkswagen MQB (experimental); 1 BMW E46; 2 BMW E46 M3; 11 BMW Z4; 47 BMW E90
series; 49 CAN-AM Maverick 900 turbo; 55 Can-Am Maverick X3 Turbo RR 2021; 3 Citroen C2; 39 Colt CZ; 30 Corvette;
16 Fiat 500; 58 Fiat Grande Punto 2008; 51 Fiat Panda; 41 Ford F-150; 46 Ford Fiesta MK6; 5 Ford Fiesta MK7; 10 Ford
Focus RS/ST; 57 Ford Mondeo Mk 4; 8 Haltech V1; 22 Haltech V2; 54 Honda CRZ; 32 Iveco; 19 Lancer EVO X; 6 Lotus 2ZZ
(DBW); 25 Lotus 2ZZ (Cable throttle); 50 Lotus S3 2ZZ; 44 Lotus Elise S3; 43 Lotus Elise S3 CUP; 45 Lotus Evora;
28 Lotus Exige; 60 Mazda MX5 NC; 12 Mazda RX8; 14 Mini Cooper R50/R53; 7 Motec M800 set 1; 26 Nissan 350Z; 35 Opel
Astra VXR; 36 Opel Corsa VXR; 9 Pectel SQ6; 13 Polaris RZR; 62 Polaris RZR 2024; 59 Porsche 997.1; 15 Peugeot 206 RC;
40 Peugeot 207; 18 Renault Clio; 20 Renault Clio 3; 42 Renault Laguna 2006; 34 Saab; 29 Seado  spark; 48 Seadoo RXP
300 ES; 56 Skidoo Mach Z; 53 Subaru GH; 23 Suzuki Swift 3gen; 24 Suzuki Swift 2gen; 38 Toyota GT86/ Subaru BRZ;
52 Volvo C70.

Only one stream at a time. In V3 user CAN frames are received even with a vehicle stream selected.
[help: CANSerial#UserdefinedCAN] Streams the help describes (TX = IDs the ECU sends; "sw N" = CAN switch N set from
the car bus). All from [help: CANSerial#CANsetup]; IDs as printed there:

- AEM (17): TX 0x01F0A000, 0x01F0A003, 0x01F0A004 (29-bit). Sends RPM, CLT, IAT, TPS, check engine, fuel and oil
  pressure, lambda and target, vehicle speed.
- Alfa Romeo GT 937/947 (61): TX 0x361, 0x3a1, 0x561; reads wheel speeds. The immo frame 0x40 must be recorded from
  the OEM ECU and sent as a user CAN frame. Low oil pressure lamp needs an oil pressure sensor on the EMU.
- Audi / VW (4): TX 0x280, 0x284, 0x288, 0x380, 0x480, 0x488, 0x580, 0x588, 0x48A. Reads oil temperature, brake
  switch (set CAN BUS as brake input), AC pressure (set AC pressure input to None), AC clutch, AC fan request, wheel
  speeds, PWM fan; cruise up sw 8, down sw 9, on/off sw 10, set sw 11, resume sw 12, cancel sw 16, tip up sw 13,
  LC sw 14, ESP sw 15. Needs VW coding (section 2).
- BMW E46, E46 M3, Z4 (1, 2, 11): TX 0x316, 0x329, 0x545. Brake switch via CAN BUS input, DSC sw 20, AC request
  sw 19, wheel speeds. Shift light on M versions; oil lamps need the sensors on the EMU.
- BMW E90 (47): TX 0xA8, 0xA9, 0xAA, 0x1D0; wheel speeds.
- Citroen C2 (3): TX 0x208, 0x348, 0x488. Wheel speeds, brake, hand brake sw 18, ESP sw 19 (0.5 s pulse), AC sw 20.
- Colt CZ (39): TX 0x308, 0x608. Wheel speeds, brake, AC sw 2, ignition on sw 3, starter request sw 4.
- Fiat Grande Punto 2008 (58): TX 0xA28A001, 0xC7CA001, 0xA1CA001, 0xA18A001, 0x618A001, 0x628A001, 0x10A001.
  A reverse gear sensor on the EMU (`Reverse gear switch GP`) drives the reverse lamp. Brake from BCM sw 12, drive
  style sw 13, AC sw 14, hand brake sw 15, crank request sw 16, cruise on sw 17, resume sw 18, up sw 19, down sw 20.
- Fiat 500 (16): same IDs without 0xA28A001; reverse sensor needed. EURO 5: AC sw 14, hand brake sw 15, crank sw 16,
  drive style on Rotary switch CAN 4 (Normal, City, Sport, Winter, Eco, TracPlus, Race). EURO 6 / US: adds brake
  from BCM sw 12; Rotary switch CAN 4 gives Sport, City, Normal.
- Ford Fiesta MK6 (46) and Focus RS/ST (10): TX 0x40, 0x200, 0x201, 0x205, 0x231, 0x270, 0x280, 0x420, 0x428,
  0x4F1. Brake, clutch; AC sw 1; sw 2 "????" in the help; TC on/off sw 3; hand brake sw 4; front and rear screen
  heaters sw 5, sw 6; drive mode on Latching switch 4 (Comfort A, Normal B, Sport C).
- Ford Fiesta MK7 (5): TX 0xfd, 0x201, 0x420; inputs "???" in the help.
- Ford Mondeo Mk 4 (57): help prints the same TX IDs as MK7. Wheel speeds, clutch, brake; cruise reset sw 1, off
  sw 2, on sw 3, up sw 4, down sw 5; AC sw 6; ESP sw 7.
- Lancer EVO X (19): TX 0x210, 0x212, 0x308, 0x312, 0x415, 0x608, 0x6fa, 0x763; reverse sensor needed. Reads wheel
  speeds, steering angle (offset set in other sensors), yaw rate, lateral G, AC pressure, AC switch "(CAN switch 0)"
  as printed, diff mode on Rotary switch CAN 1.
- Lotus Elise S3 / S3 CUP (44 / 43): TX 0x400, 0x114, 0x102, plus 0x401 for CUP. Wheel speeds; dash texts PIT LIM,
  LAUNC, TC (CUP); sport mode from `Sport mode`.
- Mazda MX5 NC (60): TX 0x201, 0x420. Clutch, brake, hand brake sw 20.
- Mazda RX8 (12): TX 0x41, 0x201, 0x300, 0x420, 0x50D, 0x620, 0x630; wheel speeds. The ABS needs a matching 0x620
  frame; try the models, else choose "User defined" and send the OEM 0x620 as a user frame. Emulate power steering
  sends 0x300 only when the pump is removed; with the pump present it clashes.
- Mini Cooper R50/R53 (14): TX 0x316, 0x329, 0x336, 0x545, 0x565, 0x61F. Brake, DSC sw 20, AC sw 19, wheel speeds.
- Opel Corsa VXR (36): TX 0xC9, 0x1BC, 0x1F5, 0x4D1, 0x4C1, 0x1C1, 0x3D1, 0x1BD, 0x3E9, 0x3C9, 0x3F9, 0x2C5. Wheel
  speeds, AC sw 1, crank sw 2; needs the clutch input and a reverse gear switch. The help labels `Reverse gear switch
  GP` as the Corsa VXR input, but no rule enables a reverse row for 36 (only 16 and 58). [menu: CAN, Serial/CAN setup]
- Polaris RZR 2024 (62): TX 18FECA00 (no 0x in the help), 0x18FEFC00, 0x0CFF2100, 0x18F00600, 0x1CFDDF00,
  0x0CFF6600, 0x18FEEE00, 0x18F00500, 0x18FF6D00, 0x18FEE500, 0x18FEF100 (29-bit). Gear sent as -1 R, 0 N, 1 P, 2 L,
  3 H; 4WD, diff lock and drive mode need EMU switches.
- Porsche 997.1 (59): TX 0x242, 0x441. Wheel speeds, brake, clutch, AC pressure, CC enable sw 15, AC sw 20; cancel,
  increase, decrease and resume all printed as sw 16. CAN fan control: fan output = CAN BUS, PWM 100 Hz.
- Renault Clio 3 (20): TX 0x511, 0x551, 0x181, 0x161, 0x1f9. AC sw 20, wheel speeds. Default immo frame 0x511,
  length 7: 0x0, 0x5D, 0x42, 0x8A, 0x90, 0x80, 0x06 (the help prints an eighth byte 0x0). If it does not match the
  car, turn `Send IMMO code` off and send the recorded 0x511 as a user frame.
- Subaru GH (53): TX 0x410, 0x411, 0x600, 0x601. Wheel speeds. 0x600 and 0x601 are the default EMU stream IDs.
- Toyota GT86 / Subaru BRZ (38): TX 0x140, 0x141, 0x142, 0x144, 0x360, 0x361, 0x4c1. Brake; sport mode sw 1, TC sw 2,
  reverse sw 3, hand brake sw 4, crank sw 6, AC clutch sw 7, AC request sw 8.

The other list entries have no description in the V3 help. The migration guide says several vehicle streams were
extended in V3 (Clio 3, EVO X and others) without details. [pdf: migration p5]

## 4. OBD2

`OBD2 support` answers a scan tool on request. VIN: `Tools / Set VIN...` (17 characters); stored in separate ECU
memory, not in the project file. [help: CANSerial#CANsetup] [pdf: guide3 p71] PIDs (hex): 0x1 MIL and DTC count
(DTCs from CLT, IAT, MAP, DBW, flex fuel; enable them in the check engine options), 0x3 fuel system status, 0x5 CLT,
0x6 short term trim, 0xa fuel pressure, 0xb MAP, 0xc RPM, 0xd speed, 0xe timing advance, 0xf IAT, 0x11 throttle,
0x13 O2 sensors present, 0x14 O2 sensor 1 voltage and trim, 0x1f runtime, 0x24 O2 sensor 1 lambda, 0x42 battery,
0x44 lambda target, 0x52 ethanol. [help: CANSerial#CANsetup]

## 5. Serial port

`CAN, Serial / Serial`: [menu: CAN, Serial/Serial]

- `Device` (`extPortDeviceID`, default 0): 0 None; 1 AIM Dashboard; 2 Race Technology Dashboard; 3 ECUMASTER serial
  protocol; 4 ECUMASTER logger EDL-1 (firmware 1.19 or higer). [def: extPortDeviceID] [enum: extensionPortDevice]
  The help says the EDL-1 needs firmware 1.21 or newer, and that the EDL-1 protocol can also feed an ADU.
  [help: CANSerial#Serial]
- `EMU classic serial protocol compatibility` (`emuClassicSerialCompatibility`, default 0): sends oil temperature
  and pressure in the Classic format. [help: CANSerial#Serial]
- Wire EMU TX to the device RX, shielded cable. [help: CANSerial#Serial] Serial formats are not documented
  ([can-stream.md](can-stream.md) section 6).

## 6. User defined CAN stream

Opened from the tree (`CAN, Serial / User defined CAN`, a wizard) or `Tools / User defined CAN stream`.
[menu: CAN, Serial/User defined CAN] [pdf: guide3 p9, p38]

- Up to 8 custom frames, Rx or Tx. [help: CANSerial#UserdefinedCAN] [pdf: guide3 p38] Per-frame and per-channel
  limits are not given for V3 (V2 limits in the last section).
- Frame fields: Message ID (HEX), DLC, Extended ID (29-bit), RX msg, Update interval (Tx), Timeout (Rx), Byte[0]
  to Byte[7] (HEX) defaults. Tx: default bytes are sent where no channel is mapped. Rx: defaults apply at start and
  after the timeout. [pdf: guide3 p39] [help: CANSerial#UserdefinedCAN] The window screenshot shows the
  rate in ms.
- Channel fields: Log channel, Data type, Byte pos, Multiplier, Divider, Offset. Tx value = channel x multiplier /
  divider + offset; Rx value = CAN data x multiplier / divider + offset. [pdf: guide3 p40]
- Data types: 8 bits unsigned (0 to 255), 8 bits signed, 16 bits signed big endian, 16 bits signed little endian,
  16 bits unsigned big endian, 16 bits unsigned little endian. Big endian = Motorola, high byte first. A 16-bit
  channel takes Byte pos and Byte pos + 1. [help: CANSerial#UserdefinedCAN] The printed signed ranges ("-127 to 128",
  "-32767 to 32768") are off by one against two's complement (-128 to 127, -32768 to 32767). No bit-level type is
  listed for V3.
- Rx target scaling, units per bit [help: CANSerial#UserdefinedCAN] [pdf: guide3 p40]: wheel speeds, driven,
  undriven and vehicle speed 1/16 km/h; GPS speed 2 km/h; Rev limiter target CAN BUS 1 RPM; rotary switch 1 step;
  Lambda 1 and 2 1/1000 (0 = invalid); lateral G 1/64 g; CLT and IAT 1 C (the status channel then reads CAN-BUS).
  CAN analog inputs: the help says 1/255 V per bit with the example 100 = 1.96 V; the example and the log definition
  (`CANain1`, divider 51) give 1/51 V = 5/255 V per bit. Use 5/255. [logdef: CANain1]
- Extended IDs: 3.061 fixed reception of extended-ID frames [pdf: changelog3 p1]; on 3.059 and 3.060 29-bit Rx is
  suspect.
- Storage: the whole setup is one table, `userCANStream` (315 bytes, ubyte, 1 row) [def: userCANStream]. Its byte
  layout is not documented. Observed: the V3 Audi base map has non-zero bytes at offsets 1-8 (01 43 06 00 E0 00 00
  62) and 122-125 (1D 15 FF 01) [maps: AUDIA3_R32_BUB_FW_3_057_V1]; read little endian, bytes 2-3 give 0x643, which
  looks like an ID [assumed]. The V2 Honda map with one frame has the same pattern (bytes 2-3 = 0x770, 5 = E0,
  122-125 = 9E 1E 01 01) [maps: Honda_Civic_K20A2]. Settle the layout by adding one known frame in the client,
  saving, and diffing.
  `emublack_project.py show userCANStream` prints the bytes.

## 7. CAN inputs used by other strategies

Channels a CAN source fills [logdef: CANain1, CANain12, canSwitch1, canSwitch20, rotarySwitchCAN1, canEGT1,
canBusRevLimiterTarget]:

| Channels | Count | Filled by |
| --- | --- | --- |
| CAN Analog 1-12 (`CANain1`..`CANain12`, V, raw / 51) | 12 | user CAN Rx, switch board (1-8), PMU analogs import (1-8) |
| CAN Switch 1-20 (`canSwitch1`..`canSwitch20`) | 20 | vehicle stream, user CAN, switch board, keypads |
| Rotary switch CAN 1-4 (`rotarySwitchCAN1`..`4`) | 4 | switch board V3, user CAN, vehicle streams |
| CAN EGT 1-8 (`canEGT1`..`canEGT8`) | 8 | EGT to CAN, 0x660 and 0x661 (V2 help) [help2: CANSerial_CAN.html] |
| Rev limiter target CAN BUS (`canBusRevLimiterTarget`, RPM) | 1 | user CAN Rx |

The migration guide counts "Rotary switches CAN 1-5" [pdf: migration p13]; the log definition has 4.

Strategy settings with a CAN source (options quoted from the definition; details in the named files):

- Lambda: `Sensor type` adds 4 "ECUMASTER LAMBDA to CAN (id 0x664)", 6 "... (id 0x644)", 5 "Haltech Lambda
  controller (id 0x2B1)", 7 "User defined CAN"; `Lambda 2 enable` (`wbo2Enable`, list `lambda2Source`) 2, 4, 3, 5
  likewise. [def: wbo2Enable; enum: oxygenSensorType, lambda2Source] See [lambda.md](lambda.md).
- Wheel speeds `Wheels speed source`: 1 Vehicle specific CAN, 2 User CAN, 3 Wheel speed to CAN (0x663). Vehicle
  `Speed source`: 4 Ecumaster GPS (base ID 0x400), 5 Ecumaster GPS (base ID 0x646), 6 User CAN; axle sources 6 User
  CAN. [enum: wheelsSpeedSource, vssSource, axleSpeedSource] See [inputs-switches.md](inputs-switches.md) section 2.
- Gear sensor input 1 "CAN". [enum: analogInputsPlusCAN] Brake and clutch inputs 254 "CAN-BUS".
  [enum: switchesPlusCANBUS]
- `Ignition / Rev limiters / General / CAN BUS target control` (`revLimitCanBusControlCondition`, switch list):
  when active the CAN target applies. [def: revLimitCanBusControlCondition]
- DBW, received: `Enable CAN control`, `CAN ID(hex)` (`dbwCANControlID`, default 1639 = 0x667), `CAN timeout`
  (20-250 ms, default 20): another device sends the throttle target (bytes 0-1, 0-1000, big endian) and the gear
  (byte 2, used when the gear sensor input is CAN), DLC 8, 100 Hz. [def: dbwCANControlID, dbwCANTimeout]
  [help: DBW#Parameters] DBW, sent: `DBW Mode` 2 "Use DUAL H-BRIDGE CAN" drives the Dual H-Bridge on ID 0x774, the
  module's default `CAN Input ID`. [enum: dbwMode] [help: DBW#Parameters] See [dbw.md](dbw.md).
- Boost: `EWG output` 1 "Use CAN BUS" sends on `ewgCANControlID` (default 1907 = 0x773) [def: ewgCANControlID]; a
  Dual H-Bridge at its default input 0x774 then clashes (it sends its own ID+3 frame on 0x773). Fix: bridge input 0x773
  (help picture) [help: Boost#EWG], or ECU 0x774, which collides with `DBW Mode` 2: [boost-ewg.md](boost-ewg.md).
- Paddle shift `Ouptut to` 1 "XAP CAN stream (ID 0x400)". [enum: paddleOutputs] Fuel pump, coolant fan, AC
  clutch, main relay, shift light, starter, check engine light, PWM 1-2, ALS actuator, throttle kicker and
  `tBrakeOutput` offer 99 "CAN-Bus" instead of a pin [enum: auxOutputsIgnitionCanDash, auxOutputsCanDash]
  [def: fuelPumpOutput, checkEngineLightOutput, alsActuatorOuptut, gearBoxShiftThrottleKickerOutput, tBrakeOutput]; the
  PMU method that uses this with the stream's OUTFLAGS4 is
  in [shared-pmu-adu.md](shared-pmu-adu.md) section 3.
  Fuel pump `Control type` 1 "BMW E9x EKP CAN", power steering 1 "Volvo EHPS (CAN)". [enum: fuelPumpControlType,
  psType] See [outputs.md](outputs.md).

## 8. CAN switch board, PMU keyboard and analogs, CAN keypad

**CAN switch board** (`CAN, Serial / CAN switch board / Configuration`, `/Switches`) [menu: CAN, Serial/CAN switch
board/Configuration]. Supports V1 on 0x666 and V3 on 0x640-0x642; the Wireless Racing Panel uses the same format.
[help: CANSerial#CANswitchboard]

- `Enable` (`csbEnable`, 0), `CSB Type` (`csbType`: 0 "CSB V1 0x666", 1 "CSB V3 0x640"; default 0),
  `Enable debouncing` (all switch inputs). [enum: csbType] [help: CANSerial#CANswitchboard/Configuration]
- V3 type enables `Enable Ain 1 (@AIN CAN 1)` to `Ain 8`, `Enable rotary switch CAN 1` to `4`, `LED output 3/4
  control`, `Paddle shift 1/2 (wireless racing panel)` (CAN switch 1-20). V1 type enables `Enable Ain 1 (@AIN CAN 7)`
  and `Enable Ain 2 (@AIN CAN 8)`. [menu: CAN, Serial/CAN switch board/Configuration] The help says those V1 analogs
  appear on CAN Analog 1 and 2, contradicting the labels. [help: CANSerial#CANswitchboard/Configuration]
- `LED output N control`: 0 "Use for switch LED control", 15 "Always active", 1-12 "Fn 1".."Fn 12".
  [enum: csbOutputControlOptions]
- Switch 1-8: target (`scbSW1Id`, [enum: spCANSW]: 0 None, 1-20 CAN switch 1-20, 100-103 Latching switch 1-4,
  199 DSG selector emulation, 200-209 Fn 1-10 "(only for indicators)"), type (0 Non latching, 1 Latching,
  2 Multistate; multistate must target a latching switch), LED (0 None, 1-4 Led 1-4). [enum: csbKeyTpe, csbLedType]
- Board frames: [shared-can-io.md](shared-can-io.md) section 2. That file names the menu `ECM switch board`, the V2
  name; in V3 it is `CAN, Serial / CAN switch board`. "CSB V1 0x666" needs the board jumpered to V1 Data Format 2,
  "CSB V3 0x640" the ID3 jumper open (same section).

**PMU keyboard** (`CAN, Serial / PMU keyboard`): `Enable`, `Key1`-`Key12` ([enum: spCANSWPMU]: CAN switch 1-20,
Latching switch 1-4). In the PMU, tick "Export keyboard state and buttons over CAN" with ID 0x662.
[help: CANSerial#PMUkeyboard]

**PMU analogs import** (`pmuAnalogImport`, default 1 "Analog 9-16 (0x66b)", the V2 behaviour; 2 "Analog 1-8 (0x66a)"):
the eight PMU analog voltages of the chosen frame (PMU analogs 9-16 by default) land on CAN Analog 1-8; inputs already
fed by user CAN or the switch board are not overwritten. [def: pmuAnalogImport] Within one help entry
the text gives "base address 0x680" while the options give 0x66A and 0x66B. [help: CANSerial#CANsetup]

**CAN keypad** (`CAN, Serial / CAN keypad / Keypad`, `/Keys 1-8`, `/Keys 9-15`), CANopen,
help in [help: CANSerial#CANkeypad/Keypad]:

- `Enable` (`spEnable`): 0 Disable, 21-31 = node 0x15-0x1F, text "Keypad CAN ID 0x195, 0x615, 0x0 (CANOpen node
  0x15)" and so on; the 25 entry reads "0x199, 0x618" (vendor slip for 0x619). [enum: keypadID] Keypad rate must
  equal the ECU rate; set rate and node with Light Client.
- `Keypad type`: 1 "RGB 2x2,3x2,4x2", 2 "RGB 6x2", 4 "RGB 5x2", 5 "RGB 5x3", 0 "RG  2x2, 3x2, 4x2", 3 "RG  6x2".
  `Backlight birgh.` and `Key birghtness` (%, defaults 0 and 100), `Enable start ceremony` (1), `Backlight color`
  (1-8, default 8 Orange; rules enable it for types 1 and 2, disable it for 0 and 3, say nothing for 4 and 5),
  `Brightness switch`, `Switched brightness` (%). [enum: keypadType,
  keypadBacklightColor] [def: spBacklight, spKeyBright, spBacklight2]
- KEY 1-15: target [enum: spCANSW], type [enum: spKeyTpe] (non-latching, latching, latching blinking in yellow,
  green, red, blue; multistate yellow-green, green-red, green-blue; radio button group 1 or 2; indicator red, green,
  blue, green-red), default state 0-2. Fn targets work only with indicator types; DSG selector emulation goes with
  radio buttons. [help: CANSerial#CANkeypad/Keys1_1] The base map uses node 0x15. [maps: AUDIA3_R32_BUB_FW_3_057_V1]
- The keypad sheet says EMU Black takes only the default IDs and lists 125-500 kbps
  ([shared-can-io.md](shared-can-io.md) section 3); the V3 list offers nodes 0x15-0x1F, V2 0x15 and 0x17. [enum: keypadID]

## 9. Bluetooth, EDL-1, ADU

- BT CAN module: `Send data to BTCAN module`, ID 0x7DB [help: CANSerial#CANsetup]; it needs 500 kbps
  ([shared-can-io.md](shared-can-io.md) section 6). The two `bt-android` files are Classic notes: file
  `Bluetooth-CAN-BUS` (CAN module, Device CAN-Bus, 500 Kbps, BTCAN ticked) [pdf: bt-android p1]; file
  `bluetooth-manual` (serial module, EMUDash app, ECUMASTER serial protocol, app password 1234)
  [pdf: bt-android p2, p3].
- EDL-1: wire to B39 ground, B11 TXD, B24 RXD, B26 +5 V; `Device` = EDL-1 logger. [pdf: edl1 p5-6] V3 talks both ways
  (Rx and Tx both wired) and reports logger health [pdf: migration p5]: `EDL connected`, `EDL SD card state` (0 No card,
  1 Mounting, 2 Idle, 3 Recording, 4 Card error), `EDL BT state`, `EDL write errors`, `EDL read errors`.
  [logdef: edlIsConnected, edlSDCardState, edlBTState, edlWriteBlockErrors] Clock: `Tools / Set EDL-1 datalogger
  time` copies PC time. [pdf: guide3 p70] Logs open in the Graph Log window. [pdf: guide3 p47] V3 log rate per GB:
  [shared-can-io.md](shared-can-io.md) section 9. BT switches 1-8 and Rotary switch BT 1-4 come from the eDash app
  through the EDL-1. [pdf: migration p13] [logdef: btSwitch1, rotarySwitchBT1]
- ADU: B12 to ADU CAN H, B25 to CAN L (ADU CAN1 pins 3/4, CAN2 pins 5/6); CAN1 only at 1 Mbps, CAN2 at 1 Mbps or 500
  kbps; enable the EMU stream and set the terminator to suit the topology. [pdf: adu-black p2-3] Channel mapping:
  [can-stream.md](can-stream.md) section 5.

## 10. Bus plan: devices, CAN IDs, bit rates, clashes

One bus, one rate. SM = [shared-can-modules.md](shared-can-modules.md), IO = [shared-can-io.md](shared-can-io.md),
PA = [shared-pmu-adu.md](shared-pmu-adu.md), by section.

| Device or function | CAN IDs (default) | Bit rates (default) | Source |
| --- | --- | --- | --- |
| EMU Black V3 | stream 0x600-0x607, base movable | 1 Mbps, 500, 250, 125 kbps (500) | [def: canFrame600, canBusSpeed] |
| EMU Black V2; Classic CAN module | same; Classic per frame | same list (1 Mbps) | [def2: canBusSpeed; def1: canBusSpeed] |
| ADU | not documented here | CAN1 1 Mbps only; CAN2 1 Mbps or 500 kbps | [pdf: adu-black p2-3]; PA 1 |
| PMU | keyboard export 0x662; analogs 0x66A/0x66B (`pmuAnalogImport` default 1 = 0x66B) | CAN1 1 Mbps only; CAN2 (500) | PA 1, 2, 9; [def: pmuAnalogImport] |
| CAN keypad | node 0x15: 0x195, 0x615 | 125, 250, 500 (500); 1 Mbps not on the old sheet | [enum: keypadID]; IO 3; PA 9 |
| CAN Switch Board V3 (V1) | 0x640-0x642 out, 0x643 in (V1 0x666) | 125, 250, 500, 1000 (500) | [help: CANSerial#CANswitchboard]; IO 2 |
| Lambda to CAN | 0x664 or 0x644, second frame ID+1; Haltech 0x2B1 | 4 rates (1 Mbps) | [enum: oxygenSensorType]; SM |
| EGT to CAN | 0x660, 0x661 | default not documented here | SM; [help2: CANSerial_CAN.html] |
| Wheel Speed to CAN | 0x663 | 4 rates (1 Mbps) | [enum: wheelsSpeedSource]; SM |
| GPS to CAN (0x400 also XAP paddle) | 0x400 or 0x646 base | V2 module 1 Mbps; V1 no default | [enum: vssSource, paddleOutputs]; SM |
| Dual H-Bridge | stream 0x770-0x773, input 0x774; ECU sends 0x773 (EWG), 0x774 (DBW Mode 2) | 4 rates (1 Mbps) | [def: ewgCANControlID; help: DBW#Parameters]; SM |
| BT CAN | 0x7DB | 500 kbps | [help: CANSerial#CANsetup]; IO 6 |
| DBW CAN control, received | 0x667 | ECU rate | [def: dbwCANControlID] |

Cannot share one bus at one rate: ADU or PMU on CAN1 (1 Mbps only) with BT CAN (500 kbps) or a keypad of the old sheet
(500 kbps at most); put the ADU or PMU on its CAN2 at 500 kbps. At the V3 default 500 kbps, modules at their 1 Mbps
default (Lambda, Wheel Speed, GPS V2, Dual H-Bridge) need their rate changed with Light Client. Builds without a
project: the planning command of `emublack_can.py`.

`emublack_can.py conflicts` lists the IDs a project implies; vehicle stream TX IDs (section 3) come on top. Overlaps:
Subaru GH sends 0x600-0x601 (default base); Lotus Elise S3 0x400 (CUP also 0x401); Mini R50/R53 0x61F (keypad node 0x1F
receive). Stream base 0x640 covers 0x640-0x647 (board, 0x644 lambda, 0x646 GPS); base 0x660 covers EGT, PMU keyboard,
wheel speed, lambda, CSB V1 and the DBW default (0x660-0x667).

## V2 and Classic differences

**V2 (2.175)**, menu `CAN, Serial / CAN`, `ECM switch board`, `ECM keyboard`, `PMU keyboard` [menu2: CAN, Serial/CAN]:

- `canBusSpeed` default 0 = "1 Mbps" (V3: 500 Kbps). [def2: canBusSpeed]
- `CAN-Bus dashboard` (`canBusDashType`) has 99 "User defined". Values whose text differs from V3 [enum2: canBUSDash]:
  4 Volkswagen (V3: Audi / Volkswagen PQ35), 21 Audi, 27 Golf mk4 R32, 31 Fiat 500 EURO 6, 33 Audi A3 8P, Golf mk5
  (none of these four in V3), 58 Opel Adam (V3 58 = Fiat Grande Punto 2008), 26 Nissan 350ZX, 14 Mini Cooper R53.
  V3 adds 59-63. A V2
  project with 21, 27, 31, 33, 58 or 99 needs the stream re-chosen in V3. See [migration-v2-v3.md](migration-v2-v3.md).
- No `pmuAnalogImport`: V2 reads PMU analogs on 0x66b. [help2: CANSerial_CAN.html] No `Sport mode`, reverse gear, RZR
  or EVO X spray rows; `boschABSType` lacks MK60; `rx8absModel` lacks "Model 02 B" and "User defined". [enum2:
  boschABSType, rx8absModel]
- `Device`: 4 "ECUMASTER logger EDL-1", 5 "ECUMASTER logger V2 EDL-1 (EDL-1 firmware 1.08 or higher)"; V3 has no 5.
  [enum2: extensionPortDevice]
- Switch board and keypads: targets "CAN SW1".."CAN SW16" and "Momentary SW#1".."#4" (V3: 20 CAN switches, Latching
  switch 1-4); LED control 1 "Always active", 2-6 "Parametric out 1".."5", 7-9 "Virt. param out 1".."3" (V3: Fn);
  keypad nodes 0x15 or 0x17 only; keypad types 0 "Red, green (old type)", 1 "RGB 2x2 3x2 4x2(new type)", 2 "RGB 6x2
  (new type)"; key types without radio buttons and indicators; 12 keys. No rotary switch or paddle rows.
  [enum2: spCANSW, csbOutputControlOptions, spEnable, keypadType, spKeyTpe]
- CAN Analog 1-8 only; CAN switches 1-16; no Rotary switch CAN or EDL health channels.
  [logdef2: CANain8, canSwitch16]
- User CAN: up to 8 messages, at most 3 Rx; up to 15 channels per message, 32 in total; an extra bitmask type with
  Bit position and Num bits. [help2: CANuserDefinedStream.html] Same 315-byte `userCANStream` table [def2:
  userCANStream]. Rx needed "User defined" as the dashboard; Tx works with any dashboard from 2.095 [pdf: changelog2
  p14]; .canx export for PMU from 2.047b [pdf: changelog2 p21]. Base map with one frame: [maps: Honda_Civic_K20A2]
  (dashboard 99).

**Classic (1.227)**, menu `Ext. port / General`, `Ext. port / EMU CAN Data` [menu1: Ext. port/General]:

- No CAN on the ECU itself: the external CAN-Bus module (6-pin: 1 CAN L, 5 CAN H, 2-4 and 6 extra analog 1-4) plugs
  into the 5-pin extension port (1 RXD, 2 TXD, 3 +3.3 V, 4 ground, 5 +5 V); serial and CAN share that port.
  [pdf: can-classic p1] [pdf: manual-classic p122]
- `Device`: 0 None, 1 AIM Dashboard, 2 Race Technology Dashboard, 3 ECUMASTER serial protocol, 4 CAN-Bus,
  5 "Ecumaster logger EDL (EDL-1 firmware 1.25 or higher)", 6 "RaceChrono over serial BT module". Value 4 means
  CAN-Bus here and EDL-1 logger in V2/V3. [enum1: extensionPortDevice] Reset the ECU after changing it.
  [pdf: manual-classic p123]
- Menu rows: only `CAN-Bus speed` (default 0 = 1 Mbps), `Send EMU data over CAN-Bus`, `Send data to BTCAN module`,
  `CAN-Bus dashboard`, `Mazda RX8 ABS type`; no terminator, OBD2, keypad, PMU keyboard, Bosch ABS or user CAN.
  [def1: canBusSpeed] [menu1: Ext. port/General]
- Dashboard list values differ (for example 22 Ford Fiesta MK6, 23 Colt CZ, 25 Golf R32, 28 CAN Switch Board 0x666,
  29 DTA Fast, 10 Ford JS); compare texts, not numbers. [enum1: canBUSDash]
- `Sport / Gear Cut` has `CAN ID (dec)` (`gearCutCANID`, default 300) and `CAN ID byte idx` (0-7).
  [def1: gearCutCANID, gearCutCANIDByteIdx]
- `canBUSState` adds 4 BOOTLOADER; CAN Analog 1-4 only [logdef1: canBUSState, CANain4]. Stream IDs set per frame in
  decimal; seven frames ([can-stream.md](can-stream.md)).

## Flaws to look for

- `pmuAnalogImport` left at its default 1 with no PMU: harmless, but with a PMU sending 0x66B the CAN Analog 1-8
  inputs carry PMU voltages wherever no other source claims them.
- Two senders on one ID: `CAN-Bus stream` Subaru GH (53) with the stream base 0x600 (0x600, 0x601); GPS base 0x400
  with the Lotus Elise S3 stream or the XAP paddle output (0x400); an ADU or PMU CAN1 with BT CAN: two rates (section 10).
- Terminator on (default) in a unit mid-bus, or off at a bus end: BUS ERROR or flicker in `canBUSState`.
- `canBusOverload` or `CANRxBufferFull` = YES in a log: too many Tx frames or too short update intervals.
- RX8 with `rx8EmulatePowerSteering` on and the OEM pump fitted: ID 0x300 clash.
- VW stream with default coding (0x2C, 0x33) not matching the car: ABS or ESP faults.
- Keypad `Enable` node not equal to the keypad's node, or keypad at another bit rate: no key response.
- Switch board key set to Multistate but targeting a CAN switch, not a latching switch.
- Keypad or board key targeting Fn N with a non-indicator type: the key does nothing.
- User CAN Rx into CAN Analog scaled at 1/255 V instead of 5/255 V: inputs read 5 times low.
- A V2 project moved to V3 with dashboard 99 "User defined" or one of 21, 27, 31, 33, 58: the stream value is lost
  or changes car (58).
- 29-bit user Rx frames on 3.059 or 3.060 (fixed in 3.061); EDL-1 below firmware 1.21 on V3 (help; option text: 1.19).
