# EMU PRO: CAN buses, user CAN frames, keypads and built-in CAN support

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Buses, speeds, termination, PC link
- 2. Bus state channels and error flags
- 3. User CAN elements: limits and storage
- 4. CANbus Receive Frame (rx)
- 5. CANbus Transmit Frame (tx)
- 6. .CANX and .DBC import and export
- 7. CANbus Keyboard
- 8. EMU Black CAN stream (built-in export) and the BT stream
- 9. Built-in support for devices and OEM protocols
- 10. What the base maps show
- Flaws to look for

Module manuals, default IDs and the .CANX format itself: [shared-can-modules.md](shared-can-modules.md). PMU and ADU:
[shared-pmu-adu.md](shared-pmu-adu.md). Data Master: [shared-data-master.md](shared-data-master.md). Pin numbers and
wiring: [pinouts.md](pinouts.md), [hardware.md](hardware.md). Log channels and rates: [logging.md](logging.md).
File layout: [project-file.md](project-file.md). Sensors fed from CAN: [sensors.md](sensors.md).

## 1. Buses, speeds, termination, PC link

PRO-8 and PRO-16 have the same CAN, LIN and USB pins (A31 to A34, C26 LIN, B10/B11 USB flash drive). [pdf: pinout8 p4 to p6],
[pdf: pinout16 p4 to p6]. Both are CAN 2.0A/B. [pdf: manual p4]

| | CAN 1 | CAN 2 |
| --- | --- | --- |
| Pins | A31 high, A32 low | A33 high, A34 low |
| Speed | fixed 1 Mbps | `communication/can2/busSpeed`: 1 Mbps = 0, 500 kbps = 1 (default), 250 kbps = 2, 125 kbps = 3 |
| Termination | none inside, an external resistor is needed (value not given in the help) | `communication/can2/terminationRes`, bool, default 1 (on) |
| PC client | only this bus, via USB to CAN interface | not used for the PC |

Sources: [help: communication#communication], [def: communication/can2/busSpeed], [enum: eCanBusSpeed],
[def: communication/can2/terminationRes], [pdf: pinout8 p2], [pdf: manual p4].

- The PC interface can be ECUMaster USBtoCAN, Peak PCAN-USB or Kvaser; the client status field shows which. [pdf: guide p15]
- The status field shows CAN 1 as seen from the PC interface. USBtoCAN codes: stuff and form = devices on the bus at
  different speeds; bitrec = no terminator; bitdom = CAN L and CAN H shorted; bit = two devices send one ID with different
  DLC or data; ack = interface alone on the bus, or a wire open or swapped. [pdf: guide p15], [pdf: guide p16]
- Reserved IDs, CAN 1 only and not configurable: 0x012 to 0x017 for the EMU PRO Client, 0x032 to 0x035 for the Light Client.
  Keep user IDs out of them. [pdf: guide p51]
- CAN 1 can carry other traffic but every device on it must run 1 Mbps. [help: communication#communication]
- Bus and stub length per bit rate: not in the EMU PRO manual or guide; the PMU, ADU and switch board manuals give
  1 Mbps 40 m, 500 kbps 100 m, stubs 30 cm, nothing for 250 or 125 kbps ([shared-can-io.md](shared-can-io.md) section 1).
- ECUMaster keypads default to 500 kbps, so CAN 2 at its default speed suits them; use CAN 1 only for keypads running 1 Mbps.
  [pdf: guide p52]
- The vehicle-stream help: on CAN 1 the 1 Mbps speed cannot be changed, so CAN 1 does not work with a vehicle bus at another
  speed; most cars run 500 kbps on CAN 2. [help: vehicle#canStream/canBus]
- OBD-II: `communication/can2/obdEnable` (bool, default 0) turns on the OBD-II interface on CAN 2; the help gives no more.
  Hidden channels: DTC flags 1 and 2 details, DTC system flags 1, DTC lambda diagnostic flags. A VIN must be set for the OBD
  interface (changelog 115.0 names Tools, Set vehicle VIN; the guide lists the command under Devices). Tools, Clear all
  DTC codes sends an OBD frame on CAN 2. [def: communication/can2/obdEnable],
  [help: communication#can2/obdEnable], [pdf: guide p10], [pdf: changelog p11], [pdf: changelog p26]
- LIN: one bus, `communication/linBusSpeed` (2400 bps = 0, 9600 bps = 1, 10400 bps = 2, 19200 bps = 3, Custom = 4; default 1),
  `linBusSpeedCustom` (1000 to 20000 bps, default 9600, shown when Custom), `linBusVersionScope` (Global = 0, Per device = 1,
  experimental), `linBusVersion` (LIN 1.3 = 0, LIN 2.0 = 1). Devices: alternator, water pump and wipers in
  [outputs-custom.md](outputs-custom.md). [def: communication/linBusSpeed], [enum: eLinBusSpeed], [enum: eLinBusVersionScope],
  [enum: eLinBusVersion], [pdf: changelog p7]

## 2. Bus state channels and error flags

- `communication/can1` and `communication/can2` each hold `errors` (eCanBusErrors, hex display, 5 Hz), `transmissionErrors`
  (u8, 1 Hz) and `receptionErrors` (u8, 1 Hz). [def: communication/can1/errors], [def: communication/can1]
- `eCanBusErrors` is a u8 bitfield, bit index = value: 0 Bus off, 1 Acknowledge, 2 Form, 3 CRC, 4 Stuffing, 5 Bit,
  6 Passive mode, 7 Bus off mode. [enum: eCanBusErrors]
- The help only says "This is a channel" for the two counters. Whether they count or saturate at 255 is not documented;
  watch them in a log with the bus idle and then loaded. [help: communication#can1/transmissionErrors]
- Per-device health lives in each device channel: `communication/canSwBoard/diagnostics` (eCSBDiagnostics: -1 "Error:
  communication timeout", 0 Unused, 1 OK), `communication/gpsToCan/diagnostics` (eGPStoCanDiagnostics: -3 high rate IMU
  timeout, -2 communication timeout, -1 general error, 0 Unused, 1 OK 3D fix, 2 OK 2D fix, 3 Warning no fix).
  [enum: eCSBDiagnostics], [enum: eGPStoCanDiagnostics]

## 3. User CAN elements: limits and storage

- Project Tree elements: CANbus Receive Frame, CANbus Keyboard, Table, Number, Logical Function, CANbus Transmit Frame, Group,
  Import .CANX / .DBC; Timers also exist (added in 115.0). [pdf: guide p41], [pdf: changelog p26]
- Limits shown in the status bar: 20 CAN IDs for reception; shared memory for tables, logical functions, Numbers, CAN
  channels and element names; 100 of 8-bit channels (guide) but the definition and the 111.0 changelog say 200 (see
  [outputs-custom.md](outputs-custom.md) section 8); 100 of 16-bit; 20 of 32-bit. Guide example: an unsigned 12-bit rx channel
  uses one 16-bit slot. [pdf: guide p69], [pdf: changelog p28], [def: custom/unified8Channels$]
- Transmit limit: 500 frames per second on CAN 1 and 500 on CAN 2. [pdf: guide p48]
- Elements are processed in project-tree order at 500 Hz (every 2 ms); type does not matter. [pdf: guide p56]
- Storage: all user elements sit in `<scope id="custom">` as `uarrayVariable` lists: `canbusReceiveFrames`
  (eCanbusReceiveFrame), `canbusKeyboards` (eCanbusKeyboard), `Timer` (eTimer), `program` (eBlock: tables, Numbers, logical
  functions), `canbusTransmitFrames` (eCanbusTransmitFrame), `groups` (eGroup). Names and scaling are `uvariable` items,
  the log rates a `uchannel id="^" base= custom=` (Hz, base and custom profile). [maps: BMW S54B32], [maps: BMW S65B40],
  [pdf: guide p73]
- Merge and export: .emupropart holds selected items; CAN frames, keyboards and groups can be merged between projects; a name
  clash renames the incoming item with a trailing 2; an input or output used differently in both projects is a conflict the
  user resolves. [pdf: guide p154], [pdf: guide p156], [pdf: guide p160]
- Each element carries `groupId`; the B48, Camaro and Corvette maps put their GDI Driver frames in group 1 while the one
  `groups` item lists `groupId` 0 (name "GDI Driver"). How the id maps to the list is not
  documented (assumed 1-based; add a second group and diff the XML to confirm).
  [maps: BMW B48B20A Gen 1], [maps: Camaro Gen6 LT1 LT4]

## 4. CANbus Receive Frame (rx)

Frame settings (struct `eCanbusReceiveFrame`): `canbusID` (u32, shown hex), `timeout` (u16, divider 100, default 100, so raw
100 = 1.00 s), `numSubFrames`, `type`, `importStream`, `isExpanded`; the bus is chosen in the frame dialog, but a bus field
is not in the struct, see below. Type (`eCanbusReceiveFrameType`): Normal = 0, Compound = 1. [def: struct eCanbusReceiveFrame],
[enum: eCanbusReceiveFrameType], [pdf: guide p43]

- Normal: every channel is read from every frame. Compound (multiplexed): the first Normal channel is the MUX; its value
  selects which set of Index channels is read. Each stored sub-frame has `muxValue` (u16, hex) and `numChannels`. Guide
  example: MUX 0x0000 gives mode, footBrake, handBrake; 0x0001 gives diffLockPercentage; 0x0004 gives four wheel speeds.
  [pdf: guide p44], [def: struct eCanbusReceiveSubFrame]
- The bus choice (CAN1 or CAN2) is made in the dialog and in the import window. Where it is stored in the file is not
  documented: the frames in the base maps have no bus field. To settle it, save a project with one rx frame on CAN 1 and
  one on CAN 2 and diff the XML. [pdf: guide p42], [maps: BMW S54B32]
- IDs show in hex in the client. Live Capture shows the stream as received but only while logging is active (not paused).
  [pdf: guide p44]

Channel settings (struct `eCanbusReceiveChannel` plus `uvariable` items):

| Setting | Stored as | Notes |
| --- | --- | --- |
| Name | `uvariable name` | unique |
| Number type | `uvariable isSigned` (bool), `isFloat` (0/1) | Signed, Unsigned or Float (IEEE 754, 32-bit) [pdf: guide p45] |
| Data format | `format`, 0 to 2 | 8, 16, 32 bits; observed 0 with at most 8 bits, 1 with at most 16, 2 with 32, so assumed 0/1/2 = 8/16/32 |
| Custom format | `isCustom` 0/1 | width and position in bits, up to 32 bits taken from up to 5 bytes; bit numbering as Kvaser Database Editor 2 [pdf: guide p46] |
| Bit extraction | `bitCountMinus1` 0 to 31, `startBit` 0 to 63 | bit count 1 to 32, i.e. stored minus 1; `startBit` is the lowest bit of the field, see the bit-position note below |
| Endian | `isLittleEndian` 0/1 | default 0 (big). Applies to 16, 32 and custom formats; guide: big = MSB first [pdf: guide p46] |
| Scaling | `uvariable factor` (float), `offset` (float) | factor may have 7 decimals [pdf: changelog p35] |
| Unit | `uvariable unitx` | text like `Voltage|mV`, `Temperature|°C`; empty = none; a User unit exists [pdf: guide p46] |
| Decimals | `uvariable decimalPlaces` | maps store 16 on every rx channel; meaning not documented |
| Default | `defaultValue` (s32a2) | used from power-up until the first frame; guide calls it a physical value [pdf: guide p46] |
| On timeout | `holdPrevious` 0/1, `timeoutValue` (s32a2) | 1 = keep last value (or Default if none yet), 0 = use `timeoutValue` [pdf: guide p47] |

- Bit positions: the 8 data bytes are read as one 64-bit number in the channel's byte order and
  `startBit` (0 to 63) counts from bit 0, the least significant bit of that number; the field starts at bit `startBit` and
  runs (bit count - 1) bits upward, so `startBit` is the field's LSB. Big endian: byte 0 is the high byte, so bit b
  of byte k is 8 x (7 - k) + b, and a 16-bit value in bytes k and k+1 has startBit 8 x (6 - k).
  Little endian: byte 0 is the low byte, bit b of byte k is 8k + b. The guide's diagrams on frame 17 2F 43 65 13 27 4B 2E:
  big, StartBit 44, BitCount 16 gives 0x72F4; little, StartBit 12, BitCount 16 gives 0x5432 [pdf: guide p47]. Its single-bit
  example: mask 0x80 = bit count 1, position 7 [pdf: guide p46]. Bit count is 1 to 32, stored minus 1
  [def: struct eCanbusReceiveChannel]. The base maps agree: S54 ABS 0x1F0 (little) wheel speeds at 0, 16, 32, 48; CAN
  Switch Board V3 (big) analog 1 to 4 in bytes 0-1 .. 6-7 at 48, 32, 16, 0, switch 1 (byte 4, bit 0) at 24, rotary 1
  (byte 0, bits 4-7) at 60 [maps: BMW S54B32] [maps: BMW S65B40] [pdf: switchboard p10-12].
- Test a frame against a project with `emupro_can.py decode FILE ID BYTES` (it applies this convention, the scaling and
  the transmit frames); the client's Test data field shows the result for typed or live data [pdf: guide p47].
- The order of operations is physical = raw x Factor + Offset. The guide shows only Factor 0.001 and Offset 0 for Lambda-to-CAN
  (raw 1000 = lambda 1.0). The Camaro GDI Driver frame supports it: Sensor_voltage 8-bit, factor 0.011764706, offset 3
  reads 3.0 to 6.0 V over raw 0 to 255; Board_temp 8-bit, factor 1, offset -40. [maps: Camaro Gen6 LT1 LT4]
- `defaultValue` and `timeoutValue` are stored as raw-looking integers (S54 ABS frame: default 10 with offset -10, so
  physical 0 if raw). Whether they are raw or physical in the file is not documented; test by setting Default 5 on a
  factor 0.1 channel and reading the XML. The suffix `a2` of s32a2 is not explained. [maps: BMW S54B32]
- Channel logging: a CAN rx channel logs at `uchannel` base and custom Hz like any element; "?" in the Variables Inspector
  means logging is off for it. [pdf: guide p72]

## 5. CANbus Transmit Frame (tx)

Struct `eCanbusTransmitFrame`: `canbusID` (u32), `dlc` (0 to 8, default 8), `frequency` (u8, default 10, guide range 1 to
100 Hz), `canifChannel` (eCanBus: CAN 1 = 0, CAN 2 = 1), `triggerChannel` and `triggerEdge` (eEdge: Rising = 1, Falling = 0),
`endian` (eCanbusDataEndian: LITTLE = 0, BIG = 1, default 1), `formats` x8, `channels` x8, `multipliers` x8 (u16, default 1).
[def: struct eCanbusTransmitFrame], [enum: eCanbusDataEndian], [enum: eEdge], [pdf: guide p48]

- Cyclic: pick a frequency. Triggered: the frame is sent when the chosen edge appears on the trigger channel. Which field
  marks the mode in the file is not documented (an unused `triggerChannel` is stored empty in the maps). [pdf: guide p49],
  [maps: BMW S65B40]
- IDs: the guide recommends 0x500 to 0x50F and 0x520 to 0x57F and says ECUMaster devices will have no default CAN ID in
  future; two devices must not send one ID. [pdf: guide p48]
- Data type per channel (`eCanbusTransmitChannelFormat`): 8bit unsigned 0x07, 8bit signed 0x27, 16bit unsigned 0x0F, 16bit
  signed 0x2F, 32bit unsigned 0x1F, 32bit signed 0x3F. The pattern is low 5 bits = bit count minus 1, bit 5 = signed; this is
  consistent with the guide's Custom type (1 to 32 bits, user-set signedness) but the encoding of Custom is not documented.
  [enum: eCanbusTransmitChannelFormat], [pdf: guide p49]
- The guide lists "7 options" and names the 32-bit ones "big endian" and "little endian"; the definition names them 32bit
  unsigned and signed, and endianness is a frame setting. Trust the definition. [pdf: guide p49]
- Multiplier: 1 to 1000 (fraction dropped) or send the raw value; example from the guide: Analog 2 at 5 V sent as 5 (x1),
  5000 (x1000, mV), 4095 (raw ADC), 255 (scaled) or a constant. Constants may be hex with a 0x prefix. How "raw" is
  stored (multiplier 0 is used for unused slots in the S65 map) is not documented. [pdf: guide p50], [maps: BMW S65B40]
- 32-bit sends use raw values to keep resolution, for example odometer in 0.001 km. Sub-byte signals fill LSB first for little
  endian and MSB first for big endian, in channel order. [pdf: guide p50]
- Old bugs worth knowing when reading projects from old clients: 16-bit signed and unsigned swapped in the tx dialog (fixed
  twice, see the 220.1 and 93.0 entries), multiple bitfields of one channel in the saved .CANX. [pdf: changelog p17],
  [pdf: changelog p34], [pdf: changelog p45]

## 6. .CANX and .DBC import and export

- Import: Project Tree, Add, Import .CANX / .DBC file (toolbar icon too). Choose the bus and the channels (filter or Select
  all). Creates the channels and one or more CANbus Receive Frames. DBC warnings: units not defined in EMU PRO, and names that
  already exist. [pdf: guide p42]
- Multiplexed (compound) streams in .CANX and .DBC import and units in DBC import: client 216.0.2 beta. [pdf: changelog p19]
- Export: a CANbus Transmit Frame saves to .CANX (button Save .CANX File) and, since client 261.2.1 RC2, to .DBC (Save DBC File).
  Symbol names in .CANX are cut to 30 characters so the ADU or PMU client can load them. [pdf: guide p51], [pdf: changelog p3],
  [pdf: changelog p14], [pdf: changelog p45]
- A keyboard's settings also save to .CANX; loading that file builds the receive frames. [pdf: guide p54]
- HTML export of CAN streams: not documented for EMU PRO in the guide or changelog.
- Internals of .CANX and the module files shipped by ECUMaster: [shared-can-modules.md](shared-can-modules.md). Imported frames
  carry `importStream` 1 (S54 ABS frame); other maps have 0. Its use is not documented. [maps: BMW S54B32]

## 7. CANbus Keyboard

- Up to two keypads, ECUMaster and Grayhill (CANopen); since 98.0. Add via Project Tree, Add, CANbus Keyboard.
  6x1 and 5x3MT (two encoders) keypads were added in 111.0. [pdf: guide p51], [pdf: changelog p28]
- Size / type: `eCanbusKeyboardType`: Ecumaster RGB with encoders = 12, Ecumaster RGB = 11, Ecumaster RG (old-style) = 10,
  Grayhill = 20. Sizes (token values): 6x1, 2x2, 3x2, 4x2, 5x2, 6x2, 5x3, 5x3MT (RGB, 7 colours); 2x2, 4x2, 6x2 (RG, 3
  colours); Grayhill 2x4, 3x4, 4x2, 5x3, 5x4. [enum: eCanbusKeyboardType], [enum: eCanbusKeyboardToken]
- Keyboard settings: bus (default CAN 2, `canifChannel` 1), CANopen node ID (factory 0x0015, change on a node clash),
  `showOpenCeremony` (default on), `keyLedBrightness` (%, default 100), `backLightBrightness` (%, default 0),
  `backLightColor` (default 8, amber/orange), `alternativeBrightnessChannel` plus alternative key LED (default 50 %), back
  light brightness (default 1 %) and back light colour, `startOffsetForEncodersLeds` 0 to 15 (type 12 only). Back light
  colours: 1 red, 2 green, 3 blue, 4 yellow, 5 cyan, 6 violet, 7 white/light blue, 8 amber/orange, 9 yellow/green.
  [def: struct eCanbusKeyboard], [enum: eCanbusKeyboardBackLightColor], [pdf: guide p52], [pdf: guide p53], [pdf: guide p54]
- Channels per keyboard: `active` (bool) and `selectedParameter` (u8); how button channels are named or stored is not
  documented. Hidden defaults in the struct: receive ID 0x195 (u16), transmit ID 0x0662, transmit bus CAN 1
  (`transmitCanifChannel` 0, while the receive bus defaults to CAN 2), transmit frequency 20, `transmitEnabled` 0.
  [def: struct eCanbusKeyboard]
- "Export keyboard state and buttons to CAN" sends the keyboard state to the same or another bus without a CANbus Transmit
  Frame, so ADU or PMU can use the keys. [pdf: guide p54]
- Button types (`eCanbusKeyboardButtonType`): none 0, latching switch 1, non-latching switch 2, radiobutton group 3,
  radiobutton 4, indicator 5, indicator3 6, parameter selector 7, encoder 8, changer 9, parameter controller 10. Button
  fields: `firstState` (0 to 100, default 0), `lastState` (1 to 100, default 1), `defaultState`, 4 state colours
  (none, green, orange, red, blue, cyan, "voilet", white), 4 `customChannels` (force-state or source channels). [enum:
  eCanbusKeyboardButtonType], [enum: eCanbusKeyboardButtonColor], [def: struct eCanbusKeyboardButton], [pdf: guide p54],
  [pdf: guide p55]
- Encoder modes: encoder (range First/Last/Default state), changer (page selector for ADU: First state = first page, Last =
  page count, Wrap pages), parameter controller with parameter selector buttons as radio buttons. [pdf: guide p147],
  [pdf: guide p148]
- The Order buttons command prepares the numbers of laser-engraved inserts. [pdf: guide p55]
- `canbusKeyboards` is empty in all seven base maps, so the stored layout of a button is only known from the struct. The S54
  map instead receives a keypad stream through a user rx frame `kb_1` at 0x662 with twelve 4-bit state fields. [maps: BMW S54B32]

## 8. EMU Black CAN stream (built-in export) and the BT stream

- EMU PRO sends the same structure as EMU Black, little endian. Settings under `communication` group "EMU Black CAN stream":
  `emuBlackStreamEnable` (bool, default 0), `emuBlackStreamCanBus` (CAN 1 = 0, CAN 2 = 1, CAN 1+2 = 2, default 0),
  `emuBlackStreamBaseID` (u16, 64 to 2040, default 1536 = 0x600, shown hex), `emuBlackStreamErrorFlags` channel, and eight
  parametric outputs (5 plus 3 virtual) that send 1 when the linked channel is non-zero, else 0. The changelog says the
  stream can go to both buses at the same time. [def: communication/emuBlackStreamEnable],
  [enum: eCanBusOrBoth], [help: communication#emuBlackStreamParamOut1], [pdf: changelog p10]
- Frames (offset from base): +0 RPM u16, throttle 1 u8 x0.5 %, IAT s8, MAP u16 kPa, injector pulse width average u16 x1/62 ms.
  +1 AIN1 to AIN4, u16, x5/1024 V. +2 vehicle speed u16 km/h, baro u8 kPa, oil temp u8, oil pressure u8 x1/16 bar, fuel
  pressure u8 x1/16 bar, CLT s16. +3 ignition angle s8 x0.5, dwell u8 x0.05 ms, lambda 1 u8 x1/128, EGT1 and EGT2 u16 (bytes
  4..7). +4 gear u8, board temperature s8, battery u16 x27/1000 V, error flags u16, FLAGS1 u8, ethanol content u8 %. +5
  throttle 1 u8 x0.5, DBW target u8 x0.5, TC torque reduction u8 % (byte 6), pit limiter cylinders cut u8 % (byte 7). +6 AIN5,
  AIN6, OUTFLAGS1 (byte 4), OUTFLAGS4 (byte 7). +7 boost target u16 kPa, boost control u8 %, DSG mode 4-bit, lambda target u8
  x0.01, total fuel volume u16 x0.01 L (bytes 6..7). [pdf: guide p77], [pdf: guide p78]
- Error flag bits (u16, same as `eEmuBlackStreamErrorFlags`): 0 CLT, 1 IAT, 2 MAP, 3 WBO, 4 EGT 1, 5 EGT 2, 6 EGT alarm,
  7 Knocking, 8 Flex fuel, 9 DBW, 10 FPR. FLAGS1: 0 GEARCUT, 1 ALS, 2 LC, 3 IDLE, 5 TC INTERVENTION, 6 PIT LIMITER, 7 BRAKE
  SWITCH. OUTFLAGS1: PO1 to PO5, VPO1 to VPO3 (bits 0 to 7). OUTFLAGS4: 0 FPS, 1 CF, 2 ACCLUTCH, 3 ACFAN, 4 NITROUS,
  5 STARTER_REQ, 6 BOOST MAP SET. DSG mode: 2 P, 3 R, 4 N, 5 D, 6 S, 7 M, 15 fault. [enum: eEmuBlackStreamErrorFlags],
  [pdf: guide p79], [pdf: guide p80]
- The guide's bit 2 text reads "Intake air temperature sensor failed"; the help links it to the MAP sensor and the enum is
  MAP. [pdf: guide p79], [enum: eEmuBlackStreamErrorFlags]
- BT stream: `emuBtCanStreamEnable` (bool, default 0), CAN bus fixed to CAN 2, base ID fixed 0x7DB (2011); for the ECUMaster
  Bluetooth module. [def: communication/emuBtCanStreamEnable], [help: communication#emuBtCanStreamBaseID]
- Stored base ID is decimal and the client shows hex (`radix` 16): raw 1536 = 0x600. [def: communication/emuBlackStreamBaseID]

## 9. Built-in support for devices and OEM protocols

Everything below is a project setting, not a user frame. Module details (IDs, wiring, firmware) are in
[shared-can-modules.md](shared-can-modules.md).

| Function | Settings (scope/id) | Options and defaults |
| --- | --- | --- |
| ECUMASTER GPS to CAN | `communication/gpsToCan`: `enable`, `canBus`, `baseCanID`, `useHRIMU`, `hrIMUCanID`, `diagnostics` | base 0x400 (1024), high rate IMU 0x408 (1032); feeds Sensors and IMU channels when their source is GPS to CAN [help: communication#gpsToCan] |
| CAN I/O, CAN Switch Board, Wireless Racing Panel | `communication/canSwBoard`: `mode`, `canBus`, `baseCanID`, `switchInState`, `diagnostics` | `eCSBMode`: None 0, CAN Switch Board V1 0x666 = 1, CAN Switch Board V3 = 2, CAN I/O Module = 3, Wireless Racing Panel / Kit = 4; base 0x640 (1600), 0x666 for V1 [enum: eCSBMode], [help: communication#canSwBoard/baseCanID] |
| SENT over CAN (GDI Driver) | `communication/sentOverCAN`: `sent12Enable`, `sent34Enable`, `canChannel`, `canFrameIdSent12`, `canFrameIdSent34`, `canDriverOutBaseId` | IDs 4 and 5, driver out base 0x6F0 (1776); must match the Light Client setting of the GDI Driver [def: communication/sentOverCAN] |
| EMU Black stream, BT stream | section 8 | |
| ECUMASTER Dual H-Bridge CAN (throttle) | throttle `output` = 102; `dualHBridgeCanChannelId`, `dualHBridgeCanInputId`, `dualHBridgeCanId` | input ID 0x773 (1907), ID 0x770 (1904), range 64 to 2015; the module's own defaults are input ID 0x774 and stream base 0x770, and 0x773 is its ID+3 stream frame [def: dbw/throttles], [pdf: hbridge p15] |
| BMW S65 CAN (throttle) | throttle `output` = 101 | no CAN ID settings; scope `dbw/bmwS65` holds clutch outputs and diagnostics [enum: eDbwOutputIdx] |
| Fuel pump over CAN | `outputs/fuelPump/output` = CAN (71), `canType` | None, BMW EKP E90, GM pressure based, GM duty cycle based [enum: eFuelPumpCanType] |
| CAN outputs | main relay, starter relay, fuel pump, start lock, shift light, alternator, both coolant fans, A/C clutch, nitrous jet and bottle heater, gearbox up-shift, down-shift, shift pump and cable blipper outputs, center diff actuator and oil pump accept output "CAN" (71); full id list in [shared-pmu-adu.md](shared-pmu-adu.md) section 4 | the CAN option hides Invert output [def: outputs/mainRelay/output], [enum: eCanOutputIdx] |
| CAN-controlled gearboxes | `drivetrain/gearbox/type` and `canBus` | DSG (`dsgVwCanVersion` default 54, `dsgVwEngineCode` 51, `dsgVwGearboxCode` 11, custom coding models only; separate from the vehicle stream's `vwGearboxCode`), Shiftec (default frame IDs: torque out 0x760, torque driver 0x780, gear 0x770), GM 8L [def: drivetrain/gearbox] |
| External lambda controller | sensors lambda source | "External controller custom value channel" accepts a CAN rx channel [enum: eLambdaSource] |
| Any CAN channel as a sensor source | custom voltage and custom value channel sources | lambda (external controller), EGT, wastegate position, turboshaft speed [pdf: changelog p37]; accelerator [pdf: changelog p16]; flex fuel (Custom value channels) [enum: eFlexFuelSource] |

- No native PMU, ADU, wheel speed module or EGT-to-CAN setting exists in the 261.5 definition (searched for PMU and ADU,
  none); they are used through user rx frames or .CANX import, or as the stream above. [pdf: guide p149], [maps: BMW S65B40]
- Vehicle CAN stream (`vehicle/canStream/type`, `eVehicleCANStreamType`; bus `canBus` default CAN 2; 28 selectable entries besides
  None, ids up to 31): None 0; BMW E46 11, BMW E46 M3 12, BMW E90 23, BMW Z4 10, Mini Cooper R53 13, Mini Cooper R56 31; Can-Am Maverick 900 Turbo 15, Can-Am
  Maverick X3 Turbo RR 16; Chevrolet Corvette C6 26, Chevrolet Corvette C7 / Camaro 6 30; Continental ABS MK60 2; Ford RS/ST220
  MK2 1; Lotus Evora Automatic 5, Evora Manual 4, Exige 6, Exige Cup R 7; Mazda RX8 21; Mitsubishi Lancer Evo X 14; Nissan 350Z
  3; Polaris RZR 20; Renault Clio 24, Clio 3 25; Seat Leon Cupra III (MQB) 27; Subaru Impreza III (GH) 29; Suzuki Jimny IV
  28; Toyota GT86/Subaru BRZ 22; VW Golf MK4 R32 8, VW PQ35 9. Sea-Doo (17, 18) and Ski-Doo (19) entries are disabled in the list.
  [enum: eVehicleCANStreamType], [def: vehicle/canStream]
- Per type settings: VW (ABS, steering position, airbag, gateway emulation; `vwCanVersion` 54, `vwEngineCode` 51,
  `vwGearboxCode` 15 defaults, shown for VW PQ35 only when the gearbox is not DSG or the DSG is on another bus; a
  separate setting from the DSG gearbox's `dsgVwGearboxCode`, default 11 [def: vehicle/canStream/vwGearboxCode]), Can-Am Maverick X3 Turbo RR production year (2021, 2022,
  2023) and, for 2023, a belt temperature channel,
  Mazda RX8 ABS type and power steering, Lotus TPMS emulation (frame 0x402, 2.2 bar), Polaris RZR model (Before 2023, 2023
  Turbo RR with Dynamix DX; the 2023 model adds AWD 0 2WD / 1 4WD, front diff lock 0 / 1 and a drive mode channel, help values
  0 Sport, 1 Rock, 2 Race), Renault Clio 3 IMMO code on 0x511, BMW E90 / Mini R56 ABS, CAS, airbag and comfort module
  emulation (default on), Camaro/Corvette IGN/RUN channel, drive mode channel (0 Tour, 1 Sport, 2 Track, 3 Snow, 4 Eco; the
  same variable id serves both), engine hot (120 C) and overheat (125 C) warning thresholds. Emulated modules must be absent
  from the car. [help: vehicle#canStream], [def: vehicle/canStream]
- Value 23 is "BMW E90/Mini R56" in the 223 to 230 definitions, "BMW E90" before and from 231; Mini R56 got its own value 31 in 231.
  A Mini R56 map made on 225 stores 23. [maps: Mini R56 N14], [enum: eVehicleCANStreamType], [client: Xml/PRO/Project/project0_223.xml]
- The stream also supplies speed, gear and pressure sources: GPS and RPM sensors have a "Vehicle specific CAN stream" source,
  as do switch sources (value 3). [pdf: changelog p10], [enum: eNoAnalogSensorSwitchSource]

## 10. What the base maps show

- BMW S54B32 (family 0.200, PRO-16): throttle by an external H-bridge over CAN (`dbw` output 102, ID 0x770/0x773); CAN stream
  type 0; the EMU Black stream enabled on CAN 2 with base ID raw 600, which the client shows as 0x258, not 0x600; five rx
  frames: ABS_wheel_speed 0x1F0 (four 12 to 16-bit wheel channels), CAN Switch Board V3 at 0x640 to 0x642 as user frames
  (native `canSwBoard` did not exist in that family), keypad kb_1 at 0x662. Fuel pump and fan output set to CAN (71).
  [maps: BMW S54B32]
- BMW S65B40 (0.216): throttle output 101 (BMW S65 CAN), vehicle stream value 13 (Mini Cooper R53 in the 216 list; the map
  text does not mention a stream), eleven rx frames (ADU 0x300, switch board 0x640 to 0x642, 0x400 to 0x404, PMU 0x661 and
  0x662), one tx frame `x_AduExport` at 0x620 (1568) 25 Hz little endian, format 0x0F (16-bit unsigned). [maps: BMW S65B40]
- BMW B48B20A and B58TU (0.232): B48 has GDI Driver data in user frames 0x7F0 to 0x7F3 and SENT 0x4 (driver out base set to
  0x7F0, 2032); B58 enables the EMU Black stream on CAN 1 (value 0) at 0x600, driver out base 0x6F0. [maps: BMW B48B20A
  Gen 1], [maps: BMW B58TU Gen 2]
- Mini R56 N14 (PRO-8, 0.225): stream value 23 (BMW E90 entry), BMW module emulation off, GDI Driver frames 0x6F0 and 0x6F1.
  [maps: Mini R56 N14]
- Camaro and Corvette LT1/LT4 (0.261.5): stream 30 (Corvette C7 / Camaro 6) on CAN 2, `canSwBoard` mode 2 on CAN 1 base
  0x640, SENT 1+2 on, GDI Driver frames 0x6F0 to 0x6F2, CAN 2 termination 0 and speed 500 kbps, drive mode channel set to
  `switches/customLatchingSwitch1`, IGN/RUN to `switches/customSwitch8`. [maps: Camaro Gen6 LT1 LT4], [maps: Corvette C7 LT1 LT4]
- CAN 2 termination is 1 in the S54, S65 and B58 maps and 0 in the B48, Mini and GM maps: the value must match the
  wiring. [maps: BMW S54B32], [maps: Mini R56 N14]

## Flaws to look for

- Two devices or elements on one CAN ID (default clash: Shiftec gear frame 0x770 and Dual H-Bridge `dualHBridgeCanId` 0x770),
  or a user ID inside 0x012 to 0x017 or 0x032 to 0x035. [pdf: guide p48], [pdf: guide p51]
- More than 20 rx frame IDs, or more than 500 tx frames per second on one bus. [pdf: guide p69], [pdf: guide p48]
- CAN 2 termination on with a bus already terminated at both ends, or off on a two-node bus; bus speed not equal to the
  other nodes (stuff or form flags in `can2/errors`). [def: communication/can2/terminationRes], [pdf: guide p16]
- A vehicle stream or keypad on CAN 1 with a device that is not 1 Mbps. [help: vehicle#canStream/canBus]
- EMU Black stream base ID typed in decimal: raw 600 shows as 0x258 (S54 map). [maps: BMW S54B32]
- GDI Driver frames received at an ID different from `sentOverCAN/canDriverOutBaseId` (B48 uses 0x7F0, default is 0x6F0).
  [def: communication/sentOverCAN/canDriverOutBaseId], [maps: BMW B48B20A Gen 1]
- rx timeout 100 = 1 s; a channel meant to fall to a safe value with `holdPrevious` 1 keeps the last value. [pdf: guide p47]
- Emulated OEM modules (ABS, CAS, airbag, TPMS) enabled while the original module is still on the bus. [help:
  vehicle#canStream/vwAbsEmulation]
- Keypad on CAN 2 set to 1 Mbps or on CAN 1 at 500 kbps; two keypads with one CANopen node ID. [pdf: guide p52], [pdf: guide p54]
- Transmit signed and unsigned 16-bit swapped in an old project saved by a client before the fix. [pdf: changelog p17]
