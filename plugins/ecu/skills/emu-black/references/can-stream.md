# EMU Black: the standard EMU CAN stream, frame by frame

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Bus, IDs, byte order, rates
- 2. Frame layouts (V3 and V2, base+0 to base+7)
- 3. Bitfields and enumerations
- 4. Writing a DBC from the tables
- 5. What the ADU, PMU and Data Master expect
- 6. Serial stream and BTCAN stream
- 7. Disagreements between the sources
- V2 and Classic differences
- Flaws to look for

Settings that turn the stream on, other CAN traffic, user frames and ID clashes: [can.md](can.md). PMU and
ADU side: [shared-pmu-adu.md](shared-pmu-adu.md). Pins: [pinouts.md](pinouts.md). Log channels:
[log-channels.md](log-channels.md).

## 1. Bus, IDs, byte order, rates

- Enable: `CAN, Serial / CAN setup / Send EMU stream over CAN-Bus` (`canBusSendEMUDataOverCAN`, bool, default 0 = off).
  [menu: CAN, Serial/CAN setup] [def: canBusSendEMUDataOverCAN]
- Base ID: `EMU stream base ID(HEX)` (`canFrame600`, word, shown in hex, 0 to 2047, default 1536 = 0x600). The stream
  uses base+0 to base+7 (0x600 to 0x607 by default); move it only to clear a clash. [def: canFrame600]
  [help: CANSerial#CANsetup]
- 11-bit standard IDs (stated in the V2 help; the V3 base ID field stops at 2047) [help2: emuCANStream.html]
  [def: canFrame600]; every multi-byte value little endian (Intel) [help: CANSerial#CANSerial] [pdf: manual-black p10].
- DLC: every frame lists bytes 0 to 7, so DLC 8 is implied; no source states the DLC. [pdf: manual-black p10-11]
- Bit rate: whatever `CAN-Bus speed` is set to (section 7 for the default). The stream has no bus of its own.
- Rates: the V3 help, guide and manual give none. The V2 help gives 20 Hz for every frame. [help2: emuCANStream.html]
  For V3, measure with a CAN trace before relying on 20 Hz.
- What happens with a base above 0x7F8 (base+7 beyond 0x7FF) is not documented; the field accepts up to 2047.
  [def: canFrame600]

## 2. Frame layouts (V3 and V2, base+0 to base+7)

Columns: byte offset (0-based), length in bytes, S = signed, factor (physical = raw x factor + offset; every offset is
0), unit, range as printed. Channel names as in the V3 help, which matches the manual. Sources for all rows are
the V3 help and manual [help: CANSerial#CANSerial] [pdf: manual-black p10-11]; V2 [help2: emuCANStream.html].

**base+0 (0x600)**

| Byte | Len | S | Channel | Factor | Unit | Range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 2 | U | RPM | 1 | RPM | 0-16000 |
| 2 | 1 | U | TPS | 0.5 | % | 0-100 |
| 3 | 1 | S | IAT | 1 | C | -40-127 |
| 4 | 2 | U | MAP | 1 | kPa | 0-600 |
| 6 | 2 | U | Injector PW | 1/62 (0.016129) | ms | 0-50 |

**base+1 (0x601)**: bytes 0, 2, 4, 6, each 2 bytes U: AIN #1, AIN #2, AIN #3, AIN #4; factor 5/1024
(0.0048828125), unit V, range 0-5.

**base+2 (0x602)**

| Byte | Len | S | Channel | Factor | Unit | Range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 2 | U | VSPD | 1 | km/h | 0-400 |
| 2 | 1 | U | BARO | 1 | kPa | 50-130 |
| 3 | 1 | U | Oil Temperature | 1 | C | 0-160 |
| 4 | 1 | U | Oil Pressure | 1/16 (0.0625) | bar | 0-12 |
| 5 | 1 | U | Fuel Pressure | 1/16 (0.0625) | bar | 0-12 |
| 6 | 2 | S | CLT | 1 | C | -40-250 |

Oil temperature is unsigned: no value below 0 C can be sent.

**base+3 (0x603)**

| Byte | Len | S | Channel | Factor | Unit | Range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 1 | S | Ignition Angle | 0.5 | deg | -60-60 |
| 1 | 1 | U | Dwell Time | 0.05 | ms | 0-10 |
| 2 | 1 | U | Lambda | 1/128 (0.0078125) | lambda | 0-2 |
| 3 | 1 | U | Lambda Correction | 0.5 | % | 75-125 |
| 4 | 2 | U | EGT1 | 1 | C | 0-1100 |
| 6 | 2 | U | EGT2 | 1 | C | 0-1100 |

Lambda Correction is a factor around 100 %: raw 200 = 100 % = no trim. Ignition angle sign: the help gives
no sign convention for this frame; the ADU note calls the receiving channel `ecu.ignAngle` "Ignition advance"
[pdf: adu-black p7], so positive = advance, not confirmed by a trace.

**base+4 (0x604)**

| Byte | Len | S | Channel | Factor | Unit | Range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 1 | U | Gear | 1 | | 0-7 |
| 1 | 1 | S | ECU Temperature | 1 | C | -40-120 |
| 2 | 2 | U | Battery Voltage | 0.027 (27/1000) | V | 0-20 |
| 4 | 2 | | Error Flag (bitfield, section 3) | 1 | | |
| 6 | 1 | | FLAGS 1 (bitfield) | 1 | | |
| 7 | 1 | U | Ethanol Content | 1 | % | 0-100 |

**base+5 (0x605)**

| Byte | Len | S | Channel | Factor | Unit | Range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 1 | U | DBW Position | 0.5 | % | 0-100 |
| 1 | 1 | U | DBW Target | 0.5 | % | 0-100 |
| 2 | 2 | S | TC DRPM RAW | 1 | (none) | 0-1000 |
| 4 | 2 | U | TC DRPM | 1 | (none) | 0-400 |
| 6 | 1 | U | TC Torque Reduction | 1 | % | 0-100 |
| 7 | 1 | U | PIT Limiter Torque Reduction | 1 | % | 0-100 |

**base+6 (0x606)**

| Byte | Len | S | Channel | Factor | Unit | Range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 2 | U | AIN #5 | 5/1024 | V | 0-5 |
| 2 | 2 | U | AIN #6 | 5/1024 | V | 0-5 |
| 4 | 1 | | OUTFLAGS1 (bitfield) | 1 | | |
| 5 | 1 | | OUTFLAGS2 (bitfield) | 1 | | |
| 6 | 1 | | OUTFLAGS3 (bitfield) | 1 | | |
| 7 | 1 | | OUTFLAGS4 (bitfield) | 1 | | |

**base+7 (0x607)**

| Byte | Len | S | Channel | Factor | Unit | Range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 2 | U | Boost Target | 1 | kPa | 0-600 |
| 2 | 1 | U | PWM#1 DC | 1 | % | 0-100 |
| 3 | 4 bits | U | DSG Mode (enumeration) | 1 | | |
| 4 | 1 | U | Lambda Target | 0.01 | lambda | 0-1 |
| 5 | 1 | U | PWM#2 DC | 1 | % | 0-100 |
| 6 | 2 | U | Fuel Used | 0.01 | liter | 0-255 |

- DSG Mode is 4 bits inside byte 3; which nibble is not documented. Values go to 15, so the low nibble is the likely
  one [assumed]; check a trace with the selector in R (expect 3).
- Boost Target is in kPa as sent; whether absolute or relative is not stated. The ADU note maps no channel to it.
- AIN scaling: 1024 counts per 5 V (10-bit ADC); raw 1024 would be 5.0 V, so 5 V reads as 1023 at most [assumed].

## 3. Bitfields and enumerations

Bit index 0 = least significant bit of the byte [assumed: the sources number bits without saying]. For the 16-bit Error
Flag (little endian), bits 0-7 are byte 4 and bits 8-15 byte 5 [assumed]. Sources for the tables:
the V3 help and manual [help: CANSerial#CANSerial] [pdf: manual-black p12-14].

| Bit | Error Flag (base+4 bytes 4-5) | FLAGS1 (base+4 byte 6) |
| --- | --- | --- |
| 0 | ERR_CLT coolant sensor failed | GEARCUT gear cut active |
| 1 | ERR_IAT IAT sensor failed | ALS active |
| 2 | ERR_MAP MAP sensor failed | LC launch control active |
| 3 | ERR_WBO wideband sensor failed | IDLE in idle state |
| 4 | ERR_EGT1 EGT 1 failed | TABLE SET 0 = set 1, 1 = set 2 |
| 5 | ERR_EGT2 EGT 2 failed | TC INTERVENTION 1 = traction control intervening |
| 6 | ERR_ALARM EGT too high | PIT LIMITER active |
| 7 | KNOCKING knock detected | BRAKE SWITCH 1 = active (manual and V2 help only, section 7) |
| 8 | FFSENSOR flex fuel sensor failed | |
| 9 | ERR_DBW drive by wire failure | |
| 10 | ERR_FPR fuel pressure relative error | |

| Bit | OUTFLAGS1 (base+6 b4) | OUTFLAGS2 (b5) | OUTFLAGS3 (b6) | OUTFLAGS4 (b7) |
| --- | --- | --- | --- | --- |
| 0 | PO1 parametric output 1 | CANSW1 | SW1 switch 1 | FPS fuel pump |
| 1 | PO2 | CANSW2 | SW2 | CF coolant fan |
| 2 | PO3 | CANSW3 | SW3 | ACCLUTCH AC clutch |
| 3 | PO4 | CANSW4 | MUXSW1 MUX switch 1 | ACFAN AC fan |
| 4 | PO5 | CANSW5 | MUXSW2 | NITROUS nitrous active |
| 5 | VPO1 virtual output 1 | CANSW6 | MUXSW3 | STARTER_REQ start/stop request |
| 6 | VPO2 | CANSW7 | LC MAP SET launch set | BOOST MAP SET boost set |
| 7 | VPO3 | CANSW8 | ALS MAP SET ALS set | (unused) |

- V3 has no parametric or virtual outputs: they were replaced by 12 functions [pdf: migration p12]. What V3 puts in
  OUTFLAGS1 is not documented; the help still names PO1-PO5 and VPO1-VPO3. Read the bits in a trace while toggling
  Fn 1 before using them. CAN switches 9 to 20 (V3 has 20) are not in the stream. [logdef: canSwitch20]
- DSG Mode values: 2 P, 3 R, 4 N, 5 D, 6 S, 7 M, 15 fault; 0, 1 and 8 to 14 are not defined.
  [help: CANSerial#CANSerial] [pdf: manual-black p14]

## 4. Writing a DBC from the tables

Intel signals: start bit = byte x 8, `@1`; `+` unsigned, `-` signed. Examples for base 0x600 (1536 decimal):

```
BO_ 1536 EMU_600: 8 EMU
 SG_ RPM : 0|16@1+ (1,0) [0|16000] "RPM" Vector__XXX
 SG_ TPS : 16|8@1+ (0.5,0) [0|100] "%" Vector__XXX
 SG_ IAT : 24|8@1- (1,0) [-40|127] "C" Vector__XXX
 SG_ MAP : 32|16@1+ (1,0) [0|600] "kPa" Vector__XXX
 SG_ InjPW : 48|16@1+ (0.016129,0) [0|50] "ms" Vector__XXX
BO_ 1539 EMU_603: 8 EMU
 SG_ IgnAngle : 0|8@1- (0.5,0) [-60|60] "deg" Vector__XXX
 SG_ Lambda : 16|8@1+ (0.0078125,0) [0|2] "lambda" Vector__XXX
```

Lines derived from section 2; no DBC or .canx file ships in the local clients (see
[shared-can-io.md](shared-can-io.md) section 11). For a moved base, add the offset to every ID.
`emublack_can.py dbc` writes the whole stream this way (V3, V2 or Classic frame set) and `emublack_can.py decode`
decodes trace lines; both follow the tables above and print the section 7 caveats as notes.

## 5. What the ADU, PMU and Data Master expect

- ADU: import `emu_black.canx` (the file name in the note), pick CAN1 (1 Mbps only) or CAN2 (1 Mbps or 500 kbps);
  this creates the MOB `m_emublack`. [pdf: adu-black p2-4] Mapping given in the note [pdf: adu-black p5-7]:

| Stream channel | ADU channel | Stream channel | ADU channel |
| --- | --- | --- | --- |
| RPM, TPS, IAT, MAP | ecu.rpm, ecu.tps, ecu.iat, ecu.map | Gear, ECU Temperature | ecu.gear, ecu.ecuTemp |
| Injector PW | ecu.injPW | Battery Voltage | ecu.battery |
| AIN #1..#6 | ecu.analog1..6 | Error Flag | ecu.errorFlags |
| VSPD, BARO | ecu.speed, ecu.baro | FLAGS1 | ecu.flags1 |
| Oil Temp., Oil Press. | ecu.oilTemp, ecu.oilPress | OUTFLAGS1..4 | ecu.flags2..ecu.flags5 |
| Fuel Pressure, CLT | ecu.fuelPress, ecu.clt | Ethanol Content | ecu.ethanolContent |
| Ignition Angle, Dwell | ecu.ignAngle, ecu.ignDwell | DBW Position, Target | c_ecu_dbwPos, c_ecu_dbwTrgt |
| Lambda, Lambda Corr. | ecu.lambda1, ecu.lambda1Trim | TC DRPM RAW, TC DRPM | c_ecu_tcDrpmRaw, c_ecu_tcDrpm |
| EGT1, EGT2 | ecu.egt1, ecu.egt2 | TC / PIT torque red. | c_ecu_tcTrqRdc, c_ecu_pitLTrqRdc |

  Pairs are matched by description; the note lists ADU channels only, not frame positions. ADU `ecu.flags2` is the stream's
  OUTFLAGS1 (names shifted by one). The note also lists `ecu.boost` and `ecu.injDC`, which no frame carries as such,
  and no channel for base+7 (Boost Target, PWM DC, DSG Mode, Lambda Target, Fuel Used). [pdf: adu-black p5-7]
- ADU and PMU manuals: lambda in the stream is 0 to 255 with 128 = 1.0; on the ADU scale it with multiplier 1000,
  divider 128 (section 7 of [shared-pmu-adu.md](shared-pmu-adu.md)). This matches factor 1/128 above.
- PMU: import `EMU_BLACK.canx` with the same base ID; channel names `c_ecu_*`; output states (`c_ecu_fuelPumpSt`,
  `c_ecu_coolantFanSt`, matching the OUTFLAGS4 bits [assumed]) drive PMU outputs. Steps and timeouts:
  [shared-pmu-adu.md](shared-pmu-adu.md) section 3.
- Data Master reads EMU Black log files, not CAN traces; its channel names are in
  [shared-data-master.md](shared-data-master.md).

## 6. Serial stream and BTCAN stream

- RS232 `Device` "ECUMASTER serial protocol" is a separate serial stream (Bluetooth module, Android dash).
  [help: CANSerial#Serial] Its byte format is not documented in any local source; the ADU note for Classic lists
  only the ADU channels it fills (analog 1-4, AFR, baro, battery, CLT, ECU temp, EGT 1-2, ethanol, fuel temp,
  effective fuel pressure, fuel level, fuel pressure, gear, IAT, inj PW and DC, ign angle and dwell, knock level,
  lambda and target, MAP, oil temp and pressure, RPM, speed, secondary inj PW, table set, TPS). [pdf: adu-classic-serial p6]
- The EDL-1 (logger) serial protocol carries more channels, including error flags and flags 1, 2 and 5.
  [pdf: adu-classic-serial p3, p7] Byte format not documented.
- `EMU classic serial protocol compatibility` (`emuClassicSerialCompatibility`, default 0): oil temperature and
  pressure are sent differently by Classic and Black; when on, the ECU sends them the Classic way. [help: CANSerial#Serial]
  [def: emuClassicSerialCompatibility] How they differ is not documented.
- `Send data to BTCAN module` sends to the BT CAN module on ID 0x7DB. [help: CANSerial#CANsetup] Layout not
  documented ([shared-can-io.md](shared-can-io.md) section 6).

## 7. Disagreements between the sources

- Default bit rate: the manual says 1 Mbps [pdf: manual-black p4, p10], but it is written for firmware 2.169. The
  V3 definition defaults `canBusSpeed` to 1 = "500 Kbps" [def: canBusSpeed]; V2 defaults to 0 = "1 Mbps"
  [def2: canBusSpeed].
- FLAGS1 bit 7 BRAKE SWITCH: in the manual [pdf: manual-black p12] and the V2 help [help2: emuCANStream.html]; not in
  the V3 help [help: CANSerial#CANSerial] or in the ADU `ecu.flags1` list [pdf: adu-black p5].
- Error Flag bit 10 ERR_FPR: in the V3 help, manual and V2 help; the ADU `ecu.errorFlags` list has 10 errors and no
  FPR [pdf: adu-black p5]; the Classic help stops at bit 9 [help1: emuCANStream.html].
- ADU `ecu.flags4` lists 9 flags, the ninth "MIL" [pdf: adu-black p6]; OUTFLAGS3 has 8 bits and no frame has a MIL bit.
- TC DRPM RAW is typed "16-bit S" with a printed range of 0-1000 (no negative values).
- Lambda Target: range printed 0-1 at factor 0.01, yet the byte holds up to 2.55; the V2 help prints the factor as
  "0.01%/bit" [help2: emuCANStream.html].
- OUTFLAGS3 bit 0: SW1 switch 1 in the V3 help and manual; the V2 help names it SW1 but describes it as "MUX switch #1
  state".
- TPS byte: from V2 2.163 the stream sends PPS when DBW is used, DBW position unchanged [pdf: changelog2 p2]. The V3
  help says TPS only; V3 behaviour is not documented.
- Rates: V2 help 20 Hz for all frames; Classic help 10 Hz and 20 Hz; V3 sources give none.

## V2 and Classic differences

**V2 (2.175).** Same eight frames, same base-ID setting (`canFrame600`, hex, default 1536) and same scaling per
the V2 help; all frames 20 Hz; FLAGS1 bit 7 BRAKE SWITCH listed. [help2: emuCANStream.html] [def2: canFrame600]
History from the V2 changelog: Lambda target added to the stream in 2.096 [pdf: changelog2 p14]; PIT limiter flag
in FLAGS1 in 2.072 [pdf: changelog2 p18]; stream expanded in 2.068 [pdf: changelog2 p19]; nitrous state added in
2.030 [pdf: changelog2 p24]. A V2 unit on older firmware may lack these fields.

**Classic (1.227).** Differences [help1: emuCANStream.html] [menu1: Ext. port/EMU CAN Data]:

- Seven frames, not eight: no base+7. Each ID is set alone, in decimal: `ID 0x600` to `ID 0x606` (`canFrame600` to
  `canFrame606`, defaults 1536 to 1542). [def1: canFrame600, canFrame601, canFrame606]
- CAN needs the external CAN-Bus module on the extension port, selected as `Device` = "CAN-Bus" (value 4).
  [enum1: extensionPortDevice] [pdf: adu-classic-can p2]
- Rates: 0x600 to 0x604 at 10 Hz; 0x605 and base+6 at 20 Hz.
- 0x600 MAP range 0-400 kPa. 0x602 FUELP: factor 0.03125 bar (1/32), range 0-7 bar (V2/V3: 1/16, 0-12).
  0x604 ECUTEMP typed "Unsigned" with range -40-120 (V2/V3: signed).
- 0x604 byte 6 is typed "GEARCUT, 8 bits, Bool" in the frame table, while the FLAGS1 table lists bits 0-3 only
  (GEARCUT, ALS, LC, IDLE). "Table set added to EMU CAN stream" in 1.226 [pdf: changelog1 p1]; its bit is not
  documented.
- base+6: bytes 0-3 empty (no AIN #5/#6). OUTFLAGS1 has PO1-PO3 (bits 0-2) and VPO1-VPO2 (bits 5-6); OUTFLAGS3 only
  MUXSW1-3 (bits 3-5); OUTFLAGS4 bits 0-4 (no STARTER_REQ, BOOST MAP SET). Error flag bits 0-9 (no ERR_FPR).
- 0x605 arrived in 1.112 [pdf: changelog1 p13]; ethanol content in 1.166 [pdf: changelog1 p6].
- The ADU note for Classic uses the same `emu_black.canx` and lists fewer flags. [pdf: adu-classic-can p3, p5-6]
  If that file decodes fuel pressure at 1/16, a Classic's FUELP reads double; the .canx content is not available
  here. Check ADU fuel pressure against the EMU client before trusting it.

## Flaws to look for

- Receiver shows nothing: stream off (`canBusSendEMUDataOverCAN` = 0, the default) or base ID on the receiver not
  equal to `canFrame600`.
- Bit-rate mismatch: a V3 project built from definition defaults runs at 500 kbps, a V2 one at 1 Mbps; an ADU on CAN1
  needs 1 Mbps. Compare `canBusSpeed` with every other node.
- Decoding a 16-bit field (RPM, MAP, VSPD, CLT, EGT, battery, AIN, TC DRPM, boost target, fuel used) with Motorola
  byte order: values jump in steps of 256 raw counts. The 8-bit fields are unaffected.
- Lambda decoded with factor 0.01 (the Lambda Target factor) instead of 1/128: 1.0 shows as 1.28.
- Fuel pressure from a Classic decoded at 1/16 (double reading), or from a V2/V3 at 1/32 (half).
- PMU or ADU logic on PO/VPO bits from a V3 unit: V3 has functions instead; the bits may not move.
- Logic on CAN switches 9 to 20 read from the stream: only CAN switches 1 to 8 are sent.
- Base ID set above 0x7F8, or inside a range another device uses (keypad RCV 0x615 and up, switch board 0x640-0x643,
  EGT 0x660-0x661): see the ID map in [can.md](can.md).
