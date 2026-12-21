# ECUMaster shared: PMU and ADU integration over CAN

Citations: see [sources.md](sources.md). No marker means [assumed].

Shared file: identical in every ECUMaster skill of this repository. It describes ECUMaster products in general, not one ECU.

Contents (read only the section you need):

- 1. Devices, buses, bitrates, limits
- 2. Default CAN ID map
- 3. ECU stream to PMU: switching outputs
- 4. On EMU PRO: the stream settings that feed a PMU or ADU
- 5. PMU Standard CAN Stream (frame layouts)
- 6. PMU stream on the ADU
- 7. ECU data on the ADU
- 8. PMU CANbus Export, counters, checksums
- 9. Keypads shared between devices
- 10. Other ECUMaster devices with predefined streams
- Flaws to look for

Scope: only what crosses the bus between an ECUMaster ECU, a PMU and an ADU. General PMU and ADU configuration is
out of scope. Frame details of other ECUMaster CAN modules: [shared-can-modules.md](shared-can-modules.md) and
[shared-can-io.md](shared-can-io.md). The ECU's own receive and transmit frames: the CAN reference of the ECU skill (`can.md`).

PDF keys used here beyond the common ones: `pmu` (PMU_Manual 122.3.1), `adu` (adu_manual_en 120.2.4), `pmu-changelog`
(PMU_ChangeLog_122_3), `adu-changelog` (ADU_ChangeLog_120_2_2), `pmu-can` (PMU_control_over_CAN_BUS_rev1),
`adu-pmu` (How_to_Configure_PMU_CAN_Stream_in_ADU), `pmu-checksum` (How-to_Calculate_CAN_Checksums_in_PMU),
`pmu-keyboard` and `adu-keyboard` (How-to Set Up Keyboards with Encoders in PMU / ADU), `keypad`
(canKeyboard-21.09.2021).

## 1. Devices, buses, bitrates, limits

- PMU variants covered by the PMU manual 122.3.1: PMU-16, PMU-16DL, PMU-16AS, PMU-24DL. [pdf: pmu p1]
  PMU-16/16DL: 16 outputs (10 x 25 A, 6 x 15 A); PMU-24DL adds 8 pins usable as inputs or outputs (7 A);
  PMU-16AS: 14 x 25 A and 2 x 40 A outputs, plus low-side outputs. [pdf: pmu p29]
- PMU and ADU each have two CAN buses. CAN1 carries the PC link (through a USBtoCAN, PCAN-USB or Kvaser interface)
  and other devices. [pdf: pmu p38, p68; adu p25]
- CAN1 runs only at 1 Mbps on both PMU and ADU; an ECU on CAN1 must therefore run at 1 Mbps. Any other rate, or an ECU
  isolated from the PC bus, goes on CAN2, whose speed is set in the CANbus Setup panel. [pdf: pmu p40-42, p134;
  adu p27, p205]
- Termination: CAN1 has no internal terminator on PMU or ADU (external 120 ohm needed); CAN2 has a
  software-switched terminator ("CAN 2 terminator" / "CAN2 terminator"). [pdf: pmu p40, p134; adu p26, p205]
- CAN2 defaults to 500 kbps on PMU and ADU (stated where the keyboard chapter recommends CAN2). [pdf: pmu p104;
  adu p135]
- On EMU PRO, CAN1 is fixed at 1 Mbps and CAN2 is configurable, 500 kbps by default. [pdf: guide p77]
- Up to 5 PMUs on one bus; CAN1 is the recommended bus for several PMUs. [pdf: pmu p8, p43]
- For an ADU with a PMU, the ADU manual recommends PMU CAN1 to ADU CAN1, so the PC reaches both. [pdf: adu p35]
- CAN channel budget: up to 150 CAN input channels over both buses, on PMU and on ADU. The ADU's built-in PMU
  decoding does not use any of the 150 (87 channels per PMU, up to 3 PMUs). [pdf: pmu p83; adu p121, p122]
- Transmit budget: CANbus Export cycle rate 1 to 100 Hz per frame; at most 500 frames per second per bus.
  [pdf: pmu p92; adu p131]
- Receive object (CANbus Message Object, MOB): 1, 2, 4 or 8 frames. For Type "Normal" the Base ID must be divisible
  by Size (8 frames from 0x600 is fine, 0x601 is not). Compound (multiplexed) MOBs use one ID and need no
  alignment. [pdf: pmu p84-87; adu p124]
- PMU, ADU and Light Client can hand the CAN adapter to each other without closing (PMU Client 44.0, ADU Client
  52.4, Light Client 1.7 or later). [pdf: pmu p71]

## 2. Default CAN ID map

All 11-bit IDs. Reserved and default IDs collected from the sources; "fixed" means not configurable.

| ID | Bus | Sender | What | Source |
| --- | --- | --- | --- | --- |
| 0x012-0x017 | CAN1, fixed | PMU / ADU / EMU PRO | PC client link of each device | [pdf: pmu p97; adu p134; guide p51] |
| 0x032-0x035 | CAN1, fixed | ADU / EMU PRO | Light Client link | [pdf: adu p134; guide p51] |
| 0x195 / 0x615 / 0x715 | any | CAN keyboard | BASE / RCV / STATUS defaults (old 3-colour keyboard doc) | [pdf: keypad p3] |
| 0x400-0x407 | CAN1 default | ECUMaster GPS | Base ID, multiple of 8 | [pdf: adu p134, p205] |
| 0x420-0x42F | CAN1 default | Tire / Disk Temp Cameras | Base ID, multiple of 16 | [pdf: adu p134] |
| 0x500-0x57F | user | anyone | Range ECUMaster promises never to use for device defaults | [pdf: pmu p91; adu p131] |
| 0x600-0x607 | set per ECU | EMU Black / EMU PRO | ECU stream, base 0x600 | [pdf: pmu-can p3; guide p77-78] |
| 0x662 | any | PMU or ADU | Keyboard state export when the receiver is an EMU Black | [pdf: pmu p106; adu p137] |
| 0x666 | any | CAN Switch Board | Example frame, file canSwBoard_ID666.canx | [pdf: pmu p40; pmu-changelog p28] |
| 0x668 | user set | PMU-16 #1 / PMU-24 #1 | Standard CAN Stream base | [pdf: pmu p44] |
| 0x670 | user set | PMU-16 #2 | Standard CAN Stream base | [pdf: pmu p44] |
| 0x678 | user set | PMU-16 #3 / PMU-24 #2 | Standard CAN Stream base | [pdf: pmu p44] |
| 0x688 | user set | PMU-24 #3 | Standard CAN Stream base | [pdf: pmu p44] |

- For an ADU or another PMU to see a PMU, "Send standard messages to CAN" must be ticked in that PMU, with bus and
  base ID set per unit. [pdf: pmu p44; adu p122]
- PMU-16 steps by 8 IDs, PMU-24 by 16 IDs. PMU-16 and PMU-24 units on one bus at default bases collide (PMU-24 #1 uses
  0x668-0x673 for its documented frames, PMU-16 #2 starts at 0x670); the manuals say to move a base ID. [pdf: pmu
  p44, p46, p102-103; adu-pmu p3-4]
- The keyboard IDs follow CANopen: BASE = 0x180 + node, RCV = 0x600 + node, STATUS = 0x700 + node; factory node
  0x15. In a PMU the keyboard base may be 0x180 to 0x195. [pdf: keypad p3, p5; pmu p105] A node below 0x08
  puts the keyboard RCV ID inside 0x600-0x607, the default ECU stream range. The old keyboard sheet says EMU Black
  supports only the default IDs 0x195 / 0x615 / 0x715. [pdf: keypad p3] The client definitions offer CANopen nodes
  0x15 to 0x1F on EMU Black V3 (paramlist `keypadID`) and 0x15 and 0x17 on EMU Black V2 (`spEnable`)
  [black: XML/Project/version3_061.xml, XML/Project/version2_175.xml].
- The ADU changelog lets GPS sit at 0x646 ("does not need to be a multiple of 0x8"), while the ADU manual still
  says multiple of 8. [pdf: adu-changelog p8; adu p205]

## 3. ECU stream to PMU: switching outputs

The documented method (tech note written for EMU Black and EMU Classic, 2017): the ECU broadcasts its standard stream;
the PMU decodes it and uses the state bits as conditions for its power outputs. [pdf: pmu-can p2-5]

1. ECU side: enable the stream ("Send EMU stream over CAN-Bus" on EMU Black), base ID 0x600 by default, and set the
   output strategy (example: fuel pump) to the CAN bus output instead of a pin. [pdf: pmu-can p3-4]
2. Bus: the example uses PMU CAN2 at 500 kbps with termination on both devices; the PC stays on PMU CAN1.
   [pdf: pmu-can p2] Versions named: EMU Black firmware 2.045 or later, EMU 1.188 or later, PMU firmware 0.0265.0 or
   later. [pdf: pmu-can p2]
3. PMU side: Import .CANX, choose EMU_BLACK.canx (used for EMU Classic and EMU Black), select the bus, enter the
   same base ID as the ECU, tick the channels. Example channels: c_ecu_rpm, c_ecu_fuelPumpSt, c_ecu_coolantFanSt.
   [pdf: pmu-can p3] The import creates CANbus Inputs plus a MOB named m_emublack. [pdf: pmu-changelog p29]
4. Use the channel as the Power Output activation, or in a formula (example shift light `c_ecu_rpm > 9000`).
   [pdf: pmu-can p5-6]

- EMU_BLACK.canx history: c_ecu_fuelPumpSt, c_ecu_coolantFanSt, c_ecu_acClutchSt, c_ecu_acFanSt added; aIn1..aIn6 in
  mV (0..5000); later c_ecu_nitrus, c_ecu_starterRequest, c_ecu_cltError, separate channels for virtual and
  parameter outputs. [pdf: pmu-changelog p12, p23, p27, p29]
- Loss of stream: each MOB has a Timeout; per CANbus Input, "If message time out" either keeps the previous value or
  sets a value. [pdf: pmu p90] The manual's examples: fan input set to 1 on timeout (fan runs), fuel pump input set to
  0 on timeout (pump stops), timeout 1 s. [pdf: pmu p142, p145]
- Starter interlock example: starter output only while the key is pressed and c_ecu_rpm < 500. [pdf: pmu p143]
- Alternative without CAN: an ECU low-side output wired to a PMU analog input set as a switch. [pdf: pmu p29, p41]
- Reporting back: the PMU's Standard CAN Stream (section 5) gives output status, current and voltage per output,
  which the ECU can receive with its own CAN input objects. The EMU PRO guide names PMU-16 among the devices whose
  predefined .CANX streams can be imported. [pdf: guide p41]

## 4. On EMU PRO: the stream settings that feed a PMU or ADU

- "EMU PRO uses the same CAN data structure as EMU Black", all multi-byte values little endian, 8 frames from base
  ID+0 to +7 (default 0x600-0x607). [pdf: guide p77-78] Whether EMU_BLACK.canx decodes every EMU PRO channel
  correctly in PMU or ADU is not documented; check live values against the EMU PRO client.
- Settings, scope Communication, group "EMU Black CAN stream" [client: Xml/PRO/Project/project0_261_05.xml]:

| Setting | id | Options / range | Default |
| --- | --- | --- | --- |
| Enable | communication/emuBlackStreamEnable | bool | 0 (off) |
| CAN bus | communication/emuBlackStreamCanBus | "CAN 1" = 0, "CAN 2" = 1, "CAN 1+2" = 2 | 0 ("CAN 1") |
| Base ID | communication/emuBlackStreamBaseID | 64 to 2040 (0x40-0x7F8), shown in hex | 1536 (0x600) |
| Parametric output 1..5 channel | communication/emuBlackStreamParamOut1..5 | any channel | none |
| Virtual parametric output 1..3 channel | communication/emuBlackStreamVirtualParamOut1..3 | any channel | none |

- A parametric output bit is 1 when its linked channel is non-zero, else 0. [client:
  Resources/Help/Content/261/communication.xml] Parametric outputs are the free on/off flags for switching a PMU output:
  base+6 byte 4 (OUTFLAGS1) bits 0-4 = PO1-PO5, bits 5-7 = VPO1-VPO3. [pdf: guide p78-80]
- Fixed state bits: base+6 byte 7 (OUTFLAGS4) bit 0 FPS fuel pump, bit 1 CF coolant fan, bit 2 ACCLUTCH,
  bit 3 ACFAN, bit 4 NITROUS, bit 5 STARTER_REQ, bit 6 BOOST MAP SET. [pdf: guide p80] EMU PRO has two coolant
  fans [client: Xml/PRO/Project/project0_261_05.xml]; which one drives CF is not documented.
- On EMU PRO 261.5 only these output selectors list a "CAN" option (value 71) besides pins: `outputs/mainRelay/output`,
  `outputs/starterRelay/output`, `outputs/fuelPump/output`, `outputs/startLock/output`, `outputs/shiftLight/output`,
  `outputs/alternator/output`, `outputs/coolantFan1` and `2` (`output`, `outputPWM`, `outputSlow`),
  `vehicle/ac/clutchOutput`, `sport/nitrous/jetOutput`, `sport/nitrous/bottleHeater/output`,
  `drivetrain/gearbox/upShiftValveOutput`, `downShiftValveOutput`, `shiftPumpOutput`, `blipLevel/cableBlipperOutput`,
  `drivetrain/centerDiff/actuatorOutput` and `drivetrain/centerDiff/oilPressurePump/output` (every variable whose list
  includes `eCanOutputIdx`). Custom outputs A to J do not offer it. [def: outputs/fuelPump/output; enum: eCanOutputIdx]
  The 225.1 changelog restored "CAN" in the Fuel Pump Output list. [pdf: changelog p14] What the "CAN" choice transmits
  is not documented; assumed to be the counterpart of EMU Black's CAN bus output (set the bit, drive no pin). Test: set
  the fuel pump Output to "CAN" and watch base+6 byte 7 bit 0.
- .CANX files saved from the EMU PRO CANbus Transmit dialog: symbols are cut to 30 characters since client 93.0 so the
  ADU can load them; 225.1 fixed a case where the ADU/PMU Client still refused such a file (30 character limit).
  [pdf: changelog p14, p45]

## 5. PMU Standard CAN Stream (frame layouts)

Enabled in Tree View, Standard CAN Stream; content is fixed, the user picks bus, base ID and which part to send.
[pdf: pmu p98] Bit masks below are within the byte. Multi-byte byte order is not stated for this stream.

BaseID+0, 20 Hz [pdf: pmu p98-99]

| Byte | Content | Scaling |
| --- | --- | --- |
| 0 | mask 0xF0 reserved; 0x08 User error; 0x07 PMU Status (0-7) | PMU Status = worst status of the 16 outputs |
| 1 | Total Current | 1 A/bit, 0-255 A |
| 2 | Battery Voltage | 0.1088 V/bit, 0-27.75 V |
| 3 | Board Temperature Left | 1 C/bit |
| 4 | Board Temperature Right | 1 C/bit |
| 5 | Flash Temperature | 1 C/bit |
| 6 | 0xC0 reserved; 0x20..0x01 = l6.active..l1.active | low-side outputs (PMU-16AS) |
| 7 | 0xC0 reserved; 0x20..0x01 = l6.error..l1.error | low-side outputs (PMU-16AS) |

Low-side bits were added for the PMU-16AS in byte 6 (active) and byte 7 (error), 0x01 = l1. [pdf: pmu-changelog p11]

BaseID+1, 20 Hz: output status and active flags, two outputs per byte [pdf: pmu p99-100]

| Byte | High nibble | Low nibble |
| --- | --- | --- |
| n = 0..7 | o(2n+1).status mask 0xE0, o(2n+1).active mask 0x10 | o(2n+2).status mask 0x0E, o(2n+2).active mask 0x01 |

Byte 0 holds o1 and o2, byte 7 holds o15 and o16. Status values: 0 OFF, 1 ACTIVE (ON), 2 UNDERCURRENT, 3 OVERCURRENT,
7 THERMAL SHUTDOWN; status 3 or higher behaves as overcurrent (output off). [pdf: pmu p70, p100]

| Frame | Rate | Bytes 0-7 | Scaling | Source |
| --- | --- | --- | --- | --- |
| BaseID+2 | 62.5 Hz | a1..a8 voltage | 0.0196 V/bit, 0-5 V | [pdf: pmu p100] |
| BaseID+3 | 62.5 Hz | a9..a16 voltage | 0.0196 V/bit, 0-5 V | [pdf: pmu p100] |
| BaseID+4 | 20 Hz | o1..o8 current | 0.25 A/bit, 0-63.75 A | [pdf: pmu p101] |
| BaseID+5 | 20 Hz | o9..o16 current | 0.25 A/bit, 0-63.75 A | [pdf: pmu p101] |
| BaseID+6 | 20 Hz | o1..o8 voltage | 0.0621 V/bit, 0-15.84 V | [pdf: pmu p101] |
| BaseID+7 | 20 Hz | o9..o16 voltage | 0.0621 V/bit, 0-15.84 V | [pdf: pmu p102] |

PMU-24 only [pdf: pmu p102-103]

| Frame | Rate | Content | Scaling |
| --- | --- | --- | --- |
| BaseID+8 | 20 Hz | bytes 0-3: o17..o24 status/active, same nibble layout as BaseID+1 | as BaseID+1 |
| BaseID+9 | 20 Hz | bytes 0-7: o17..o24 current | 0.1 A/bit, 0-25.5 A |
| BaseID+10 | 62.5 Hz | bytes 0-1, 2-3, 4-5, 6-7: o17..o20 voltage, 16 bit | 0.0155 V/bit, 0-20 V |
| BaseID+11 | 62.5 Hz | bytes 0-1, 2-3, 4-5, 6-7: o21..o24 voltage, 16 bit | 0.0155 V/bit, 0-20 V |

- Byte order of the 16-bit o17-o24 voltages: not documented. Check with one known pin voltage in a CAN trace.
- PMU-24 inputs A9-A16 measure 0-20 V but the stream's aY.voltage stops at 5 V; the full value of A9..A16 is in
  o17.voltage..o24.voltage. [pdf: adu-pmu p5; pmu p47]

## 6. PMU stream on the ADU

- The ADU decodes up to 3 PMUs natively into pmuX.* channels; importing the PMU .CANX creates only CANbus Message
  Objects, no CANbus Inputs. [pdf: adu p122; adu-pmu p2-3]
- Files (ADU and PMU Client): PMU-16_#1_ID668.canx, PMU-16_#2_ID670.canx, PMU-16_#3_ID678.canx,
  PMU-24_#1_ID668.canx, PMU-24_#2_ID678.canx, PMU-24_#3_ID688.canx. PMU-24 creates two MOBs ("PMU1 [1-16]",
  "PMU1 [17-24]"), PMU-16 one. Older names PMU1/2/3.canx were renamed to the PMU-16 files. [pdf: adu-pmu p2-3;
  adu-changelog p9; pmu p45-46]
- PMU-24 support in the ADU arrived with ADU firmware 100.0. [pdf: adu-pmu p2]
- Channels per PMU: pmuX.totalCurrent, pmuX.battery, pmuX.boardTemperatureL, pmuX.boardTemperatureR,
  pmuX.boardTemperatureMax, pmuX.status, pmuX.userError, pmuX.oY.status, pmuX.oY.active, pmuX.oY.current,
  pmuX.oY.voltage, pmuX.aY.voltage. [pdf: adu-pmu p5; pmu p47]
- The same .CANX files let PMUs read each other; for PMU-to-PMU data the manual recommends CANbus Export plus
  CANbus Input. [pdf: pmu p44]

## 7. ECU data on the ADU

- Paths: CAN (CAN1 only at 1 Mbps, otherwise CAN2), RS232 serial, or OBD2 over CAN2. [pdf: adu p27, p30]
- Serial protocols list "Ecumaster serial protocol" (EMU Classic and EMU Black) and "Ecumaster Classic EDL
  protocol"; EMU PRO is not named. [pdf: adu p205]
- Generic ecu.* channels (ecu.rpm, ecu.clt, ecu.iat, ecu.lambda, ecu.speed, ...) make pages independent of the ECU
  brand. Importing the ECU's .CANX fills them; channels without an ecu.* equivalent get their own names. [pdf: adu
  p70-71] A custom CANbus Input can "Override existing" an ecu.* channel; decimal places and unit must match the
  target. [pdf: adu p127]
- Every ecu.* channel keeps a min and max in non-volatile memory. `Reset min / max mode` (Configuration, Min / Max
  reset) picks one: Every firmware upgrade or Every power off; independently, a `Reset min / max data channel`
  (Buttons) clears them on demand. [pdf: adu p175]
- The default ADU project pg_page1 contains MOBs m_emublack and m_pmu1. [pdf: adu p61]
- ECU streams named in the ADU and PMU manuals: EMU BLACK and MoTeC M1 as import examples; the ECU-specific
  application notes are on the product pages, not in the manuals. [pdf: adu p28, p47; pmu p42, p56] No EMU PRO
  .CANX is named in the ADU or PMU manuals or changelogs; section 4 gives the EMU PRO side.
- Lambda in the EMU stream is 0..255 with 128 = lambda 1.0 (255 about 2.0); scale with Multiplier 1000, Divider 128,
  Decimal places 3. [pdf: adu p128; pmu p90] On EMU PRO the same 1/128 scaling applies to "Sensors Lambda 1", base+3
  byte 2. [pdf: guide p77] AFR from ecu.lambda in an ADU Number: `(ecu.lambda*1000) * 147 / 100` with Decimal places 2
  (14.70 x lambda). [pdf: adu p159]
- Keyboard-driven ADU page change from the ECU: the EMU PRO guide's 5x3MT example sends the page-changer channel
  in a CAN export, saved as .CANX and imported into the ADU, then assigned as Page selector channel. [pdf: guide
  p149; pmu-keyboard p6-7]

## 8. PMU CANbus Export, counters, checksums

Used to send PMU data to other PMUs or other ECUMaster devices [pdf: pmu p91]; the counter and checksum features
are for receivers that require them [assumed].

- Fields: bus, ID, DLC 0-8, mode Cycle (1-100 Hz), Conditional (cycles while a channel is non-zero), Triggered
  (rising or falling edge). [pdf: pmu p91-92]
- Endian: BIG (default), little, mixed. Projects from older software import as mixed; mixed disables checksums.
  [pdf: pmu p93; pmu-checksum p2-3]
- Tx Counter: 8-bit, 4-bit, 2-bit or custom Start/End (counts down when End < Start). [pdf: pmu p93]
- Data types: 8bit unsigned/signed, 16bit unsigned/signed, custom bit width, 8-bit checksum, 16-bit checksum.
  Value = channel x multiplier 1-1000 (fraction dropped) or raw. [pdf: pmu p94] Example at 5.0 V on A1: x1 sends 5,
  x1000 sends 5000, raw sends 1023 (10-bit ADC). [pdf: pmu p94-95]
- Packing: 8-bit channels fill bytes 0-7 in order, 16-bit ones byte pairs (0,1), (2,3), ...; after a custom
  width that is not a multiple of 8, the next channel follows without byte alignment. A checksum must start on bit
  0 or a multiple of 8, so pad before it. [pdf: pmu-checksum p3-4, p7-8]
- Checksum engine (PMU 120.0 or later): an accumulator starting at 0, operations run top to bottom. Actions: apply/set
  (=), add (+), xor (^). Operations for add/xor: constant, sum of data bytes, xor of data bytes, sum of data nibbles
  (123.0 beta), crc8 of data bytes (Poly, Seed, Final XOR, Reflection in/out), CAN ID shift left/right by arg (arg 0 to
  8, i.e. x1..x256 or /1../256), counter shift by arg, acc shift by arg, (counter + arg1) * arg2 (arg2 = 1 only adds,
  arg1 = 0 only multiplies), table value[counter]. Operations for apply/set: crc8 of accumulator, crc8 of table
  val(seed: acc), mask, acc shift. Checksum bytes are excluded from the data sums. [pdf: pmu-checksum p1-2, p9-13]
- Lookup table: up to 16 values 0-255, indexed by (counter - start) modulo 16 counting up, (start - counter)
  modulo 16 counting down; a counter range smaller than 16 limits the table to that range. [pdf: pmu-checksum p13]
- ADU CANbus Export data types differ: 8bit unsigned, 8bit signed, 16bit big/little endian, 32bit big/little endian
  (the manual prints the signed one as "8bit unsigned" too); GPS coordinates are sent raw as degrees x 10^7.
  [pdf: adu p132]
- Worked examples in the how-to: sum XOR 0x55; sum + CAN ID/4 + counter*4 masked to 9 bits with the counter in the
  top 3 bits of byte 6; CRC-8 poly 0x1D seed 0x33 in byte 0; CRC-8/AUTOSAR (0x2F, seed 0xFF, final xor 0xFF) over
  7 bytes plus a table byte, done as two CRC steps with final xor only on the second. [pdf: pmu-checksum p16-23]
- Vendor slip: the interpretation example writes "acc = 125 (0x71)"; 125 is 0x7D. [pdf: pmu-checksum p16]
- Export can be saved as .CANX (a receiving PMU then creates MOB and inputs) or .DBC. [pdf: pmu p95-97]

## 9. Keypads shared between devices

| Device | Keypads | Brands | Source |
| --- | --- | --- | --- |
| PMU | up to 2 | Ecumaster, Grayhill, MoTeC / RaceGrade, Emtron, Life Racing | [pdf: pmu p104] |
| ADU (software 84.0+) | 1 | Ecumaster, Grayhill (CANopen), MoTeC/RaceGrade, Emtron | [pdf: adu p134] |
| EMU PRO (software 98.0+) | up to 2 | Ecumaster, Grayhill (CANopen) | [pdf: guide p51] |

- On EMU PRO the "Size" list (eCanbusKeyboardType) is "Ecumaster RGB with encoders" = 12, "Ecumaster RGB" = 11,
  "Ecumaster RG (old-style)" = 10, "Grayhill" = 20. [client: Xml/PRO/Project/project0_261_05.xml]
- Ecumaster keyboards default to 500 kbps, so the manuals recommend CAN2; CAN1 only for keyboards set to 1 Mbps.
  Factory CANopen node ID 0x0015; change it when two keyboards share a bus. [pdf: pmu p104-105; adu p135-136]
  The EMU PRO guide says the same for EMU PRO. [pdf: guide p52, p54] The old keyboard sheet lists 125, 250 and
  500 kbps only. [pdf: keypad p6]
- Sharing one keyboard: the device that owns it ticks "Export keyboard state and buttons to CAN". For a PMU or
  EMU PRO receiver, save the keyboard as .CANX and import it there; for an EMU Black receiver the export ID must
  be 0x662 and "PMU Keyboard" must be selected on the EMU Black. [pdf: pmu p106; adu p137] On EMU PRO the same export
  option exists in the keyboard settings. [pdf: guide p54]
- Encoder keyboards (5x3MT: 13 buttons, 2 encoders; RacePad: 8 buttons, 4 encoders) from PMU/ADU firmware 120.0.
  Encoder modes: encoder, changer (ADU page change), parameter controller with parameter selector buttons.
  [pdf: pmu-keyboard p2-5; adu-keyboard p2-4] The EMU PRO button types include "parameter selector" = 7,
  "encoder" = 8, "changer" = 9, "parameter controller" = 10. [client: Xml/PRO/Project/project0_261_05.xml]
- The "changer" Last state is not updated when ADU pages are added or removed. [pdf: pmu-keyboard p5]

## 10. Other ECUMaster devices with predefined streams

Named in the PMU/ADU manuals or changelogs (frame details in [shared-can-modules.md](shared-can-modules.md) and
[shared-can-io.md](shared-can-io.md)):

- CAN Switch Board (canSwBoard_ID666.canx, canSwBoard_ID334.canx; V3 added later). [pdf: pmu p40;
  pmu-changelog p19, p28-29] Example frame 0x666: bytes 0-1 Analog#1 mV and 2-3 Analog#2 mV (0-5000, big
  endian), byte 4 CALPOT 1, byte 5 CALPOT 2, byte 6 switch mask (1 = pressed), byte 7 heartbeat. [pdf: pmu p40]
- EGTtoCAN. [pdf: pmu-changelog p22; adu-changelog p35]
- Battery Isolator (BatteryIsolator.canx, updated for its firmware 3.0). [pdf: pmu-changelog p9, p19]
- ECUMaster GPS, Tire Temperature Cameras, Brake (Disk) Temperature Cameras: built into the ADU, no CAN inputs
  needed. [pdf: adu p134; adu-changelog p15]
- CAN keyboards (section 9).
- Lambda to CAN and wheel-speed modules are not named in the PMU or ADU manuals or changelogs.

## Flaws to look for

- ECU stream on CAN1 of PMU or ADU while the ECU bus is not 1 Mbps (CAN1 is fixed at 1 Mbps). (section 1)
- PMU or ADU MOB base ID differs from the ECU stream base ID, or a Normal MOB base not divisible by its Size.
  (sections 1, 3)
- On EMU PRO: stream Enable left at 0, or CAN bus set to a bus the PMU/ADU is not on. (section 4)
- PMU-16 and PMU-24 on one bus at default bases (0x668 and 0x670 overlap). (section 2)
- Keyboard node ID 0x00-0x07: its RCV ID falls into 0x600-0x607. (section 2)
- Fuel pump CAN input with timeout value 1, or fan input with timeout value 0, where the opposite was meant.
  (section 3)
- PMU output driven from a PO/VPO bit whose EMU PRO channel slot is empty. (section 4)
- ADU showing PMU-24 A9-A16 capped at 5 V because aY.voltage was used instead of o17-o24 voltage. (section 5)
- CANbus Export with Endian "mixed" and a checksum channel (checksum disabled), or a checksum not byte-aligned.
  (section 8)
- Two devices both exporting keyboard state on the same ID. (sections 2, 9)
