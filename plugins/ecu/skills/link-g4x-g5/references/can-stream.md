# Link G4X and G5: CAN stream layouts

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How a value becomes bytes
- 2. Bit positions and byte order
- 3. Worked examples
- 4. Status numbers on the bus
- 5. Transmit Generic Dash
- 6. Generic Dash bit fields
- 7. Generic Dash 2 (mode DASH2PRO)
- 8. Link CAN Gauge Extra
- 9. CAN Aerospace
- 10. What a decoder can and cannot rely on
- Flaws to look for
- Not documented

Frame layouts for decoding a bus capture. How to set each stream up is in [can.md](can.md) and
[can-devices.md](can-devices.md). Bytes are counted from 0 ("Data 0"). Streams the help names without a byte layout
are listed in section 10. The Haltech IC7 broadcast, Link CAN-Lambda, Link Razor PDM, Link DI Driver and DYNOLYZE
frames are in [can-stream-2.md](can-stream-2.md).

## 1. How a value becomes bytes

`Test Calculator` tab of the CAN Setup window shows both formulas [img: hmfile_hash_bff6ac2f.png,
hmfile_hash_d4c87bf2.png]:

- Transmit: `CAN = (PCLink value x Multiplier / Divider) + Offset`.
- Receive: `PCLink value = (CAN x Multiplier / Divider) + Offset`.
- To decode a value the ECU transmitted, invert the transmit line: `value = (raw - Offset) x Divider / Multiplier`.
  The offset is in raw counts on transmit and in PCLink units on receive.

What goes in as "PCLink value":

- The value as PCLink displays it with **metric** units: kPa, m, Lambda, deg C, km/h. MAP goes out in kPa and
  Lambda in Lambda, never AFR, whatever units the user selected [help: usercansetup, dataforcan].
- Decimals are clipped, not rounded. 12.75 V with multiplier 1 goes out as 12; with multiplier 100 as 1275
  [help: usercansetup, dataforcan]. Resolution finer than 1 unit exists only if the multiplier makes it.
- Exception: `GPS Latitude` and `GPS Longitude` carry a built-in factor of 10^7 on top of the user multiplier and
  divider: multiplied on transmit, divided on receive. 90.0000001 deg is 900000001 on the bus with multiplier 1 and
  divider 1 [help: usercansetup, gps_runtimes]. The release note writes "10-7" for the same factor
  [help: ecu_firmware_version_information]. The number needs a 32 bit signed field [assumed].
- `Width` is in bits [help: usercansetup]. The maximum is 32 bits from G4X 6.29.5 / G5 7.6.5, 16 bits before
  [help: ecu_firmware_version_information].
- `Type` is signed or unsigned [help: usercansetup]. Two's complement for signed is [assumed]. Receiving signed
  values was faulty and was fixed twice: G4X 6.18.11, then G4X 6.30.2 / G5 7.7.2
  [help: ecu_firmware_version_information]. What exactly went wrong is not said. On older firmware, have the sender
  use unsigned plus an offset [assumed].
- Not stated: whether clipping happens before or after the offset, and what is sent when the result does not fit
  the width (wrap or saturate).

## 2. Bit positions and byte order

- `Start Pos` runs 0-63. The frame display draws bits 0-7 in byte 0, 8-15 in byte 1, up to 56-63 in byte 7
  [img: hmfile_hash_c9b81aed.png]. So a byte-aligned value starts in byte `Start Pos / 8`.
- `Byte Order` is `MS First` (big endian) or `LS First` (little endian) [help: usercansetup].
- `MS First`, `Start Pos` 16, `Width` 16 fills bytes 2 and 3 [img: hmfile_hash_2f0394ed.png], high byte in byte 2.
- `LS First` at the same position: low byte in byte 2, high byte in byte 3 [assumed: byte order as named].
- **Values narrower than a byte are ambiguous.** The help does not say whether `Start Pos` 16 with `Width` 1 is bit
  7 (0x80) or bit 0 (0x01) of byte 2. The example draws it at the left end of the byte
  [img: hmfile_hash_34eb7411.jpg]. Settle it by transmitting one known status with `Width` 1 and reading the byte.
- One stream can hold several frames on one CAN ID. `ID Position` picks the byte that carries a frame number and
  `ID` its value; with `None` the frame has no number [help: usercansetup]. A decoder must split such an ID by that
  byte before it reads anything else.

## 3. Worked examples

| Case | ID, bit rate | Field | Mult / Div / Offset | Wire example |
| --- | --- | --- | --- | --- |
| Transmit MAP at 0.1 kPa [help: dataforcan] | user | user | 10 / 1 / 0 | 75.3 kPa -> 753 (0x02F1) |
| Receive `APS (Main)` at 0.1% [help: dataforcan] | user | user | 1 / 10 / 0 | 503 -> 50.3% |
| Transmit engine speed to a dash, 0.25 rpm per bit [help: can_setup_examples] | 640, 1 Mbit/s, 100 Hz | start 16, width 16, MS First, unsigned | 4 / 1 / 0 | 4200 rpm -> 16800 (0x41A0): byte 2 = 0x41, byte 3 = 0xA0 |
| Receive four wheel speeds, 0.01 km/h per bit [help: can_setup_examples] | 1184, 500 kbit/s | `CAN DI 1-4 Frequency` at start 0, 16, 32, 48, width 16, MS First, unsigned | 1 / 100 / 0 | 2600 -> 26.0 km/h |
| Receive an AC button [help: can_setup_examples] | 1329, 500 kbit/s | `CAN DI 1` at start 16, width 1 | 1 / 1 / 0 | 1 -> Active |
| Receive a lambda device, 0 = 0.500, 65535 = 16.000 [img: hmfile_hash_d4c87bf2.png] | user | 16 bit | 31 / 131070 / 0.5 | 65535 -> 16.000 |

In the engine speed example the help's text says the bus number rises by 1 for each 4 rpm, which would be 1 / 4; its
table, its result (4200 -> 16800) and its screenshot all use 4 / 1 [help: can_setup_examples; img:
hmfile_hash_2f0394ed.png]. The row above follows the table.

The screenshot of the AC example shows `Width` 0 where the text says 1 [img: hmfile_hash_050ddbd4.png]; the text is
the usable value.

## 4. Status numbers on the bus

- Most statuses of digital inputs, auxiliary outputs, analog inputs and limits: 0 = Inactive, 1 = Active, 2 = Off
  [help: dataforcan]. `CAN DI` adds 3 = Fault [help: can_inputs_outputs].
- Statuses always use multiplier 1 and divider 1 [help: can_setup_examples].
- Other status values have their own list. The parameter box at the top of the `Test Calculator` tab prints it,
  with the number that goes on the bus [help: usercansetup]. Example `Anti-Lag Status`: 0 OFF, 1 Armed: AL Active,
  2 OFF:RPM < 500, 3 Sys Armed: Cyclic OFF, 4 Armed: Cyclic Active, 5 Cyclic Cooldown Active, 6 Dis-armed: Cyclic
  Active [img: hmfile_hash_8e8f6e5b.png].
- A 1 bit field cannot carry Off (2) or Fault (3). With 1 bit, 2 becomes 0 and 3 becomes 1 [assumed: low bit kept].
  Use at least 2 bits.

## 5. Transmit Generic Dash

One CAN ID, 8 bytes, 14 frames told apart by Data 0 (0-13; the help's "Frame 1" has Data 0 = 0); Data 1 is always
0. The help states that all parameters are 16 bit unsigned, **low byte first** [help:
device_specific_can_informatio]. ID, bit rate and transmit rate are chosen in the CAN Setup window; common IDs are
1000, 56 and 1500 (see [can-devices.md](can-devices.md)). Decode with `value = raw x Scale + Offset`. All rows
[help: device_specific_can_informatio].

| Data 0 | Bytes | Parameter | Scale | Offset | Unit | Documented range |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 2-3 | Engine Speed | 1 | 0 | rpm | 0 to 15000 |
| 0 | 4-5 | MAP | 1 | 0 | kPa abs | 0 to 650 |
| 0 | 6-7 | MGP | 1 | -100 | kPa gauge | -100 to 550 |
| 1 | 2-3 | Barometric Pressure | 0.1 | 0 | kPa | 0 to 200 |
| 1 | 4-5 | TPS | 0.1 | 0 | % | 0 to 100 |
| 1 | 6-7 | Injector DC | 0.1 | 0 | % | 0 to 100 |
| 2 | 2-3 | Injector DC (Sec) | 0.1 | 0 | % | 0 to 100 |
| 2 | 4-5 | Injector Pulse Width (Actual) | 0.001 | 0 | ms | 0 to 65 |
| 2 | 6-7 | ECT | 1 | -50 | deg C | -50 to 205 |
| 3 | 2-3 | IAT | 1 | -50 | deg C | -20 to 205 |
| 3 | 4-5 | ECU Volts | 0.01 | 0 | V | 0 to 65 |
| 3 | 6-7 | MAF | 0.1 | 0 | g/s | 0 to 6500 |
| 4 | 2-3 | Gear Position | 1 | 0 | gear | 0 to 8, then P, R, N, D, H, L, - |
| 4 | 4-5 | Injector Timing | 1 | 0 | deg | 0 to 719 |
| 4 | 6-7 | Ignition Timing | 0.1 | -100 | deg | -100 to 100 |
| 5 | 2-3 | Cam Inlet Bank 1 | 0.1 | 0 | deg | 0 to 60 |
| 5 | 4-5 | Cam Inlet Bank 2 | 0.1 | 0 | deg | 0 to 60 |
| 5 | 6-7 | Cam Exhaust Bank 1 | -0.1 | 0 | deg | -60 to 0 |
| 6 | 2-3 | Cam Exhaust Bank 2 | -0.1 | 0 | deg | -60 to 0 |
| 6 | 4-5 | Lambda 1 | 0.001 | 0 | Lambda | 0 to 3.000 |
| 6 | 6-7 | Lambda 2 | 0.001 | 0 | Lambda | 0 to 3.000 |
| 7 | 2-3 | Trig 1 Error Counter | 1 | 0 | counts | 0 to 255 |
| 7 | 4-5 | Fault Codes | 1 | 0 | code | 0 to 255 |
| 7 | 6-7 | Fuel Pressure | 1 | 0 | kPa | 0 to 6550 |
| 8 | 2-3 | Oil Temp | 1 | -50 | deg C | -50 to 205 |
| 8 | 4-5 | Oil Pressure | 1 | 0 | kPa | 0 to 6550 |
| 8 | 6-7 | LF Wheel Speed | 0.1 | 0 | km/h | 0 to 1000 |
| 9 | 2-3 | LR Wheel Speed | 0.1 | 0 | km/h | 0 to 1000 |
| 9 | 4-5 | RF Wheel Speed | 0.1 | 0 | km/h | 0 to 1000 |
| 9 | 6-7 | RR Wheel Speed | 0.1 | 0 | km/h | 0 to 1000 |
| 10 | 2-3 | Knock Level 1 | 5 | 0 | units | 0 to 1000 |
| 10 | 4-5 | Knock Level 2 | 5 | 0 | units | 0 to 1000 |
| 10 | 6-7 | Knock Level 3 | 5 | 0 | units | 0 to 1000 |
| 11 | 2-3 | Knock Level 4 | 5 | 0 | units | 0 to 1000 |
| 11 | 4-5 | Knock Level 5 | 5 | 0 | units | 0 to 1000 |
| 11 | 6-7 | Knock Level 6 | 5 | 0 | units | 0 to 1000 |
| 12 | 2-3 | Knock Level 7 | 5 | 0 | units | 0 to 1000 |
| 12 | 4-5 | Knock Level 8 | 5 | 0 | units | 0 to 1000 |
| 12 | 6-7 | Limits Flags (section 6) | bits | - | - | - |
| 13 | 2-3 | APS (Main) | 0.1 | 0 | % | 0 to 100 |
| 13 | 4-5 | % Ethanol | 1 | 0 | % | 0 to 100 |
| 13 | 6-7 | Status bit field (section 6) | bits | - | - | - |

- Wheel speeds are not in a tidy order: LF is in frame 8, then LR, RF, RR in frame 9
  [help: device_specific_can_informatio].
- "abs" and "gauge" in the unit column follow from MAP and MGP; the help does not say whether fuel and oil pressure
  are gauge. `Fuel Pressure` in PCLink is what the sensor calibration makes it.
- `Fault Codes` is one number per frame; how several codes share it is not documented.
- The raw numbers for the letter gears are not given. Read them from the `Test Calculator` for `Gear`.
- PCLink also ships `Configurable_Generic_Dash_Stream.lcs` [pclink: CAN]: by its name an editable copy, so a car that
  uses it may send changed fields [assumed].
- History: another frame was added in G4X 6.19.37 (which one is not said; the last one is likely [assumed]), and a
  wrong Knock Level value was fixed in G4X 6.17.8 [help: ecu_firmware_version_information].

Example, `08 00 78 00 5E 01 E8 03`: frame 8. Oil temp 0x0078 = 120 - 50 = 70 deg C, oil pressure 0x015E = 350 kPa,
LF wheel speed 0x03E8 = 1000 x 0.1 = 100.0 km/h.

## 6. Generic Dash bit fields

**Limits Flags**, Data 0 = 12, bytes 6-7, 16 bit [help: device_specific_can_informatio]. Low byte first puts bits
0-7 in byte 6 and bits 8-15 in byte 7.

| Bit | Flag | Bit | Flag |
| --- | --- | --- | --- |
| 0 | RPM Limit | 8 | Low Supply Voltage Flag |
| 1 | MAP Limit | 9 | Launch RPM Limit |
| 2 | Speed Limit | 10 | Empty |
| 3 | Maximum Ignition Flag | 11 | GP RPM Limit 1 |
| 4 | Anti-lag Ignition Cut | 12 | Rotary Oil Pump Limit |
| 5 | High Supply Voltage Limit | 13 | GP RPM Limit 2 |
| 6 | Overrun Flag | 14 | EThrottle Limit |
| 7 | Traction Limit | 15 | Cyclic Idle Active |

**Status bit field**, Data 0 = 13, bytes 6-7. The help gives the order on the wire as bits 7,6,5,4,3,2,1,0 then
15,14,13,12,11,10,9,8 [help: device_specific_can_informatio], so byte 6 = bits 7-0 and byte 7 = bits 15-8.

| Field | Bits | Extract | Values [help: device_specific_can_informatio] |
| --- | --- | --- | --- |
| Traction Status | 2-0 | `byte6 & 0x07` | 0 OFF, 1 OFF: RPM Lockout, 2 OFF: TPS Lockout, 3 OFF: Speed Lockout, 4 Ready, 5 Active, 6 Disabled, 7 OFF: Torque Module |
| Launch Control Status | 4-3 | `(byte6 >> 3) & 0x03` | 0 OFF, 1 Active, 2 Inactive |
| Anti-Lag Status | 7-5 | `(byte6 >> 5) & 0x07` | 0 OFF, 1 Armed: AL Active, 2 OFF:RPM < 500, 3 Sys Armed: Cyclic OFF, 4 Armed: Cyclic Active, 5 Cyclic Cooldown Active, 6 Dis-armed: Cyclic Active |
| Cruise Control Status | 15-12 | `(byte7 >> 4) & 0x0F` | 0 OFF, 1 Enabled, 2 Active, 3 Startup Lockout, 4 Min RPM, 5 Max RPM, 6 CAN Error |
| not described | 11-8 | `byte7 & 0x0F` | - |

Launch control here is 1 Active, 2 Inactive, unlike the usual 0/1/2 order of section 4. The runtime page lists only
`OFF`, `Enabled` and `Active` for cruise [help: chassis_and_body_runtimes].

## 7. Generic Dash 2 (mode DASH2PRO)

Channel mode `DASH2PRO`. Four consecutive IDs from the ID entered (default of Link branded displays 1000, so
1000-1003), fixed 20 Hz, no frame number. All values unsigned, **high byte first**
[help: device_specific_can_informatio]. `value = raw x Scale + Offset`. All rows
[help: device_specific_can_informatio].

| ID | Bytes | Parameter | Scale | Offset | Unit | Documented range |
| --- | --- | --- | --- | --- | --- | --- |
| X | 0-1 | Engine Speed | 1 | 0 | rpm | 0 to 15000 |
| X | 2-3 | MGP | 1 | -100 | kPa gauge | -100 to 550 |
| X | 4 | ECT | 1 | -50 | deg C | -50 to 205 |
| X | 5 | IAT | 1 | -50 | deg C | -20 to 205 |
| X | 6 | ECU Volts | 0.1 | 0 | V | 0 to 30.0 |
| X | 7 | Oil Temp | 1 | -50 | deg C | -20 to 205 |
| X+1 | 0-1 | TPS | 0.1 | 0 | % | 0 to 100 |
| X+1 | 2-3 | Ignition Angle | 0.1 | -100 | deg | -100 to 100 |
| X+1 | 4 | Driven Wheel Speed | 1 | 0 | km/h | 0 to 1000 |
| X+1 | 5 | Oil Pressure | 10 | 0 | kPa | 0 to 2550 |
| X+1 | 6 | Fuel Pressure | 10 | 0 | kPa | 0 to 2550 |
| X+1 | 7 | ECU Temp | 1 | -50 | deg C | -20 to 205 |
| X+2 | 0-1 | Lambda 1 | 0.001 | 0 | Lambda | 0 to 3.000 |
| X+2 | 2-3 | Lambda 2 | 0.001 | 0 | Lambda | 0 to 3.000 |
| X+2 | 4-5 | Steering Position | 0.1 | -3000 | deg | -3000.0 to 3000.0 |
| X+2 | 6-7 | Barometric Pressure | 0.1 | 0 | kPa | 0 to 200 |
| X+3 | 0 | Gear Position | 1 | 0 | gear | 0 to 6 |
| X+3 | 1 | Fuel Cut % | 1 | 0 | % | 0 to 100 |
| X+3 | 2 | Ignition Cut % | 1 | 0 | % | 0 to 100 |
| X+3 | 3-4 | Injector Pulse Width (Actual) | 0.001 | 0 | ms | 0 to 65 |
| X+3 | 5 | Fault Code Count | 1 | 0 | codes | 0 to 255 |
| X+3 | 6-7 | Knock Level Global | 5 | 0 | units | 0 to 1000 |

- One byte cannot hold the documented ranges of two rows: speed stops at 255 km/h and volts at 25.5 V.
- The layout calls the speed `Driven Wheel Speed`; the channel mapping table on the same page calls it
  `Non Driven Wheel Speed` [help: device_specific_can_informatio]. In the PCLink runtimes `Driven Wheel Speed` is the
  speed of the **unpowered** wheels [help: chassis_and_body_runtimes], so both names can mean the free-rolling wheels.
  But the parameter list has `Driven Wheel Speed` and `Non Driven Wheel Speed` as two separate entries and no
  "Driving" [pclink: DefaultParameterConfig.rtcr], and there `Driven Wheel Speed` is the powered wheels
  ([log-channels.md](log-channels.md) section 4), so powered is not excluded. Compare with a log during wheelspin.
- `Configurable_Generic_Dash2_Stream_1.lcs` to `_4.lcs` hold the same layout as editable user streams
  [help: device_specific_can_informatio]; a car that uses them may carry changed fields.

## 8. Link CAN Gauge Extra

Channel mode `Link CAN Gauge Extra`, base ID 49, uses 49 to 55, normal format, 20 Hz, 1 Mbit/s, since G4X 6.23.6
[help: device_specific_can_informatio, ecu_firmware_version_information]. All values **high byte first**. The
help says some values are signed but not which, and that its formulas are what the **ECU applies when
transmitting** [help: device_specific_can_informatio]. The decode column below is therefore the inverse. All rows
[help: device_specific_can_informatio].

| ID | Bytes | Parameter | ECU sends | Decode |
| --- | --- | --- | --- | --- |
| 49 | 0-1 | Knock Level Detected | value x 100 | raw / 100 |
| 49 | 2-3 | Instantaneous Fuel/Distance (l/100km) | value x 100 | raw / 100 |
| 49 | 4-5, 6-7 | Math Block 1, Math Block 2 | value x 10 | raw / 10 |
| 50 | 0 | % Ethanol | value | raw |
| 50 | 1 | Fuel Temperature (deg C) | value + 50 | raw - 50 |
| 50 | 2-3 | Boost Target (kPa) | value | raw |
| 50 | 4-5 | Knock Level Global | value | raw |
| 50 | 6-7 | Knock Count Global | value | raw |
| 51 | 0-1 | Lambda Target | value x 1000 | raw / 1000 |
| 51 | 2-3, 4-5 | Lambda Correction 1, Lambda Correction 2 (%) | value x 10 + 1000 | (raw - 1000) / 10 |
| 51 | 6-7 | Traction Slip (%) | value x 10 + 1000 | (raw - 1000) / 10 |
| 52 | 0-1, 2-3, 4-5 | GP Temp 1, 2, 3 (deg C) | value + 50 | raw - 50 |
| 52 | 6-7 | GP Pressure 1 (kPa) | value | raw |
| 53 | 0-1 | GP Pressure 2 (kPa) | value | raw |
| 53 | 2-3 | unused | - | - |
| 53 | 4 | GP Input Status | bit 0 GP Input 1, bit 1 GP Input 2 | bits |
| 53 | 5 | Driven Wheel Speed, the unpowered wheels (km/h) | value | raw |
| 53 | 6 | Driving Wheel Speed, the powered wheels (km/h) | value | raw |
| 53 | 7 | unused | - | - |
| 54 | 0-1, 2-3, 4-5, 6-7 | CAN TC 1, 2, 3, 4 (deg C) | value | raw |
| 55 | 0-1, 2-3, 4-5, 6-7 | CAN TC 5, 6, 7, 8 (deg C) | value | raw |

Both speeds are one byte, so they cannot show more than 255 km/h. `Knock Level Global` is unscaled here but divided
by 5 in DASH2PRO, like the per-cylinder knock levels in Generic Dash. The fuel consumption value was wrong
before G4X 6.23.10 [help: ecu_firmware_version_information].

## 9. CAN Aerospace

Channel mode `CAN Aerospace` for Dynon Skyview, 125 kbit/s, 10 Hz. IDs are fixed; the ID typed in the window is
ignored but must not be 0 [help: device_specific_can_informatio].

| ID | Content | ID | Content |
| --- | --- | --- | --- |
| 500 | Engine Speed (RPM) | 548 | Coolant temp (kelvin) |
| 524 | Fuel flow (Litres/hour) | 628 | EGT 1 (kelvin) |
| 528 | Map (hPa) | 630 | EGT 2 (kelvin) |
| 532 | Oil Pressure (hPa) | 632 | EGT 3 (kelvin) |
| 536 | Oil Temp (kelvin) | 634 | EGT 4 (kelvin) |
| 684 | Fuel Pressure (hPa) | | |

The help labels all four EGT rows "CAN TC 1" [help: device_specific_can_informatio]; TC 1 to 4 is the likely
meaning [assumed]. It gives no byte layout or number type. The pressures are hPa and the temperatures kelvin,
unlike every other stream.

## 10. What a decoder can and cannot rely on

Can rely on, as documented in the help (nothing here was checked against a real bus capture):

- Generic Dash: Data 0 as frame number 0-13, Data 1 = 0, three 16 bit unsigned little-endian values per frame,
  scales, offsets and both bit fields.
- DASH2PRO: four consecutive IDs, big endian, unsigned, scales and offsets, 20 Hz.
- Link CAN Gauge Extra: IDs, byte positions, big endian, transmit scaling.
- Link CAN-Lambda, Razor PDM and DI Driver frames in [can-stream-2.md](can-stream-2.md).
- User streams: only after the tuner has read out the `Mode` tab (channel, ID, format, rate) and the `Streams` tab
  (frame, ID Position, Start Pos, Width, Byte Order, Type, Multiplier, Divider, Offset). Nothing on the bus
  identifies them, and a tune or `.lcs` file cannot be read by a script (entropy near 8 bits per byte).

Cannot rely on:

| Item | Why |
| --- | --- |
| CAN ID, bit rate and rate of any stream | The tuner chooses them. Only the modes marked fixed have fixed IDs or rates |
| Fields narrower than 8 bits in user streams | Bit numbering inside the byte is not documented (section 2) |
| Which Gauge Extra values are signed | The help says "some". Read as signed: `Boost Target`, `GP Pressure` 1 and 2, math blocks [assumed] |
| Letter gears in Generic Dash | No raw numbers given |
| Values beyond the documented range | Wrap or saturate is not documented |
| `CAN Aerospace` payload | Only IDs, quantities and units are given |
| `Transmit Link AIM MXS Strada Dash`, `Transmit KMS CAN Display`, `Transmit Microtech LTC Dash` | Only names, IDs or parameter lists |
| Haltech IC7 payload | IDs, rates and contents only; the layout is Haltech's own protocol |
| Every shipped `.lcs` stream | File not readable; open it in PCLink and read the `Streams` tab |
| Vehicle modes | Only the resulting `CAN Freq`, `CAN DI` and `CAN An` use is documented, see [can-vehicle.md](can-vehicle.md) |
| Whether a multi-frame stream is sent as a burst or one frame per tick | Not documented; measure the gap between two equal Data 0 values |

## Flaws to look for

- A value on a dash shows whole units only (lambda reads 0 or 1, volts read 12 or 13): the multiplier is 1 and the
  decimals were clipped (section 1).
- MGP reads 100 kPa high, or temperatures 50 deg high: the display does not apply the -100 or -50 offset (sections
  5 and 7).
- Engine speed jumps between plausible and absurd values: byte order wrong. Generic Dash is low byte first,
  DASH2PRO and Gauge Extra high byte first.
- Every channel of a dash jumps in step: the receiver does not split the ID by Data 0, or a second device sends on
  the same ID.
- Decoding Gauge Extra with the help's formulas literally: a "Raw * 100" field reads 10,000 times too large and a
  "Raw + 50" temperature 100 deg too high, because that table states the transmit side (section 8).
- A 1 bit field used for a `CAN DI` or `CAN Aux` status: Off and Fault cannot be told from Inactive and Active
  (section 4).
- GPS position off by a power of ten: the built-in factor 10^7 was forgotten or applied twice (section 1).
- Position or a counter wraps at 65535: the field is 16 bit, or the firmware is older than G4X 6.29.5 / G5 7.6.5.

## Not documented

- Bit numbering inside a byte, clip order, overflow behaviour, sign format. One transmit stream with a known
  `CAN Aux` status and a known temperature, captured with any CAN logger, settles all four.
- The full numbered list of statuses. The `Test Calculator` tab shows each; ask for a screenshot of the ones you
  need.
- The Generic Dash frame spacing at a given `Transmit Rate`.
