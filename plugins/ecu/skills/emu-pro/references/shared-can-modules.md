# ECUMaster shared: CAN sensor and actuator modules

Citations: see [sources.md](sources.md). No marker means [assumed].

Shared file: identical in every ECUMaster skill of this repository. It describes ECUMaster products in general, not one ECU.

Contents (read only the section you need):

- Common facts (Light Client, bitrate, byte order, termination)
- Lambda to CAN
- EGT to CAN
- Dual H-Bridge (CAN H-Bridge 10A)
- Wheel Speed to CAN
- GPS to CAN (GPStoCAN and GPStoCAN V2)
- CAN Thermal Camera (tire and brake temperature)
- Battery Isolator
- Dimension drawings
- Flaws to look for

## Common facts (Light Client, bitrate, byte order, termination)

- Lambda to CAN, Dual H-Bridge, Wheel Speed to CAN, GPStoCAN, CAN Thermal Camera and Battery Isolator are
  configured over CAN with ECUMaster Light Client and a USB to CAN interface (ECUMaster USBtoCAN, PEAK, Kvaser)
  [pdf: lambda-can p3, p6] [pdf: hbridge p8] [pdf: wheelspeed p6] [pdf: gps2 p8] [pdf: tiretemp p6]
  [pdf: battisol p14]. EGT to CAN is the exception: it uses its own PC software over a USB A port [pdf: egt-can p3, p4].
- Light Client lists the devices on the bus, shows channels, edits properties, changes the bitrate of all
  compatible devices at once, traces and transmits frames, upgrades firmware, and exports the device's CAN
  definition as `.CANX` (for import into other ECUMaster products) or `.DBC` [pdf: wheelspeed p7, p8]
  [pdf: gps p6]. For Lambda to CAN the frame format is reached through the `.CANX` export under "More..."
  [pdf: lambda-can p7].
- Bitrates offered: 1 Mbps, 500, 250, 125 kbps; 1 Mbps is the stated default for Lambda to CAN, Dual H-Bridge,
  Wheel Speed to CAN, GPStoCAN V2, CAN Thermal Camera and Battery Isolator [pdf: lambda-can p3]
  [pdf: hbridge p5] [pdf: wheelspeed p4] [pdf: gps2 p3] [pdf: tiretemp p3] [pdf: battisol p5]. The GPStoCAN
  (V1) manual lists the four rates without naming a default [pdf: gps p3].
- Byte order: big-endian (Motorola) in every stream table here [pdf: lambda-can p8] [pdf: hbridge p26]
  [pdf: wheelspeed p9] [pdf: gps2 p12] [pdf: battisol p17]. The thermal camera sends only 8-bit values.
- Scaling convention of the newer manuals: physical = raw x Multiplier / Divider + Offset [pdf: gps p6].
- Built-in termination: none on Lambda to CAN, Dual H-Bridge, Wheel Speed to CAN, CAN Thermal Camera and
  GPStoCAN DT; a resistor enabled by a pin bridge on GPStoCAN AS/AS-SR; software-selectable on Battery
  Isolator from hardware Rev. D [pdf: lambda-can p3] [pdf: hbridge p28] [pdf: wheelspeed p4] [pdf: tiretemp p3]
  [pdf: gps2 p4, p6] [pdf: battisol p5, p15]. EGT to CAN: not documented.

## Lambda to CAN

Bosch LSU 4.9 controller; lambda over CAN and on 0-5 V analog output(s) [pdf: lambda-can p3]. Manual 1.1
covers firmware 4.0 or later and both hardware revisions [pdf: lambda-can p1, p3].

| Item | Value |
| --- | --- |
| Supply | 9-16.5 V; up to 3 A while heating, about 1 A running [pdf: lambda-can p3] |
| Measured range | lambda 0.5-8.0 [pdf: lambda-can p3] |
| Connector | Deutsch DTM06 [pdf: lambda-can p3] |
| Pins rev 2 | 1 ground, 2 CAN L, 3 analog out, 4 analog ground, 5 CAN H, 6 +12 V switched [pdf: lambda-can p4] |
| Pins rev 1 | 1 ground, 2 CAN L, 3 analog out 1, 4 analog out 2, 5 CAN H, 6 +12 V switched [pdf: lambda-can p5] |
| Revision | Light Client `Rev` letter: A-F = first version, G onward = second [pdf: lambda-can p6] |

Properties [pdf: lambda-can p7]: `CAN profile` (frame format for other ECUs), `CAN ID`, `Heater PID` (leave at
default), `Output` / `Output 2` (two-point lambda-to-volt line, interpolated; `Output 2` only on rev 1),
`Enable voltage` (no heating below this supply voltage, so no valid reading), `Save error flags` (latched until
power cycle, no heating while set), `Crank. clears flags` (flags cleared when supply rises from below 10 V to
above 10 V), `Send second frame`. That the CAN ID+1 frame depends on `Send second frame` is [assumed].

Sensor placement per the manual: after the turbo and before the catalyst, mounting point at most 500 C, at least
10 degrees from horizontal with the connector up, no exhaust leaks upstream, heater never on before engine start
[pdf: lambda-can p5, p6].

Profile `Ecumaster` (big-endian) [pdf: lambda-can p8, p9]:

| Frame | Bytes | Channel | Type | Scale | Unit |
| --- | --- | --- | --- | --- | --- |
| ID+0 (0x664) | 0..1 | Supply voltage | u16 | 0.01 | V |
| | 2 | Heater power | u8 | 100/255 | %DC |
| | 3 | Sensor temp. | u8 | 4 | C |
| | 4..5 | Lambda | u16 | 0.001 | - |
| | 6..7 | Flags (below) | u16 bits | | |
| ID+1 (0x665) | 0..1 | Ip current | s16 | 0.001 | mA |
| | 2..3 | Oxygen conc. | s16 | 0.01 | % |
| | 4..5 | Ri | u16 | 0.1 | Ohm |

Flag word in bytes 6..7 [pdf: lambda-can p8]: bit 0 (0x01) vm short vcc, 1 (0x02) vm short gnd, 2 (0x04) un short
vcc, 3 (0x08) un short gnd, 4 (0x10) iaip short vcc, 5 (0x20) iaip short gnd, 6 (0x40) vub low voltage, 7 (0x80)
heater short vcc, 8 (0x100) heater short gnd, 9 (0x200) heater open load, bits 10-12 (0x1C00) calibration state,
bits 13-15 (0xE000) device version. Calibration state: 0 Start, 1 Wait for SPI reset, 2 Finished, 3 Error.
Device version: 0 LSU 4.2, 1 LSU 4.9, 2 LSU ADV [pdf: lambda-can p9].

Other profiles, for third-party ECUs (added in manual 1.1) [pdf: lambda-can p9, p10, p11]:

| Profile | Frame (default) | Content |
| --- | --- | --- |
| Format M | ID+0 (0x460) | bytes 1..2 lambda u16 x0.001; byte 6 flags (below); byte 7 heater duty u8 %DC (scale 1) |
| Format M | ID+1 (0x461) | byte 1 sensor state; bytes 2..3 supply u16 x0.01 V; bytes 6..7 Ri u16 Ohm (scale 1) |
| Format H | ID+0 (0x2B1) | bytes 1..2 lambda u16 x1/1024 (range 0-63.999) |
| Format L | ID+50 (0x3E8) | byte 1 error code u8; 2..3 lambda u16 x0.001; 4..5 sensor temp u16 C; 6 status u8 |
| Format L | ID+51 (0x3E9) | bytes 4..5 battery voltage u16 x0.01 V; 6..7 heater voltage u16 x0.01 V |

Format M byte 6 flags: bit 0 heater short gnd, 1 heater short vbat, 2 heater open load, 4 sensor wire short,
5 internal fault, 6 sensor ctrl. fault [pdf: lambda-can p9]. Format M sensor state: 0 Start, 1 Diagnostics,
2 Pre cal, 3 Calibration, 4 Post cal, 5 Paused, 6 Heating, 7 Running, 8 Cooling [pdf: lambda-can p10].
Format L codes for `Error Code` and `Status`: not documented.
The Format L defaults (0x3E8 = ID+50) imply a base of 0x3B6, which matches no other default; how the base
is set per profile is not documented.

## EGT to CAN

Eight K-type thermocouple inputs; works standalone or as an ECU expansion over CAN [pdf: egt-can p3].

- Connectors: 4-pin power/CAN plug: 1 ground, 2 CAN H, 3 CAN L, 4 switched +12 V. 12-pin DESGON 5EDGK-3.81-12P
  sensor plug: sensors #1-#8 on pins 1, 3, 4, 6, 7, 9, 10, 12; grounds on 2, 5, 8, 11 [pdf: egt-can p3, p4].
  ECUMaster probes: green wire positive, white negative [pdf: egt-can p3].
- Setup window: `CAN Bus speed`, `Byte order`, `Msg1 ID` (thermocouples 1-4) and a second ID (5-8; the manual
  labels both `Msg1 ID`), IDs entered in decimal [pdf: egt-can p5].
- Receiving IDs: EMU Classic 1552/1553 (0x610/0x611); EMU Black 1632/1633 (0x660/0x661); both Motorola byte
  order. EMU Classic and EMU Black show nothing below 200 C [pdf: egt-can p6].
- The setup-window screenshot shows 1 Mbps, `Intel (Little endian)`, IDs 1552 and 1553 (0x610, 0x611); the text
  states no defaults [pdf: egt-can p5].
- Not documented: frame layout (byte position, scaling, signedness of each temperature), built-in
  termination, error or open-thermocouple reporting. Settle these with a CAN trace of 0x610-0x611 or
  0x660-0x661 at a known temperature. EMU Classic and EMU Black need `Byte order` Motorola, so the
  screenshot's Intel setting does not suit them [pdf: egt-can p6].

## Dual H-Bridge (CAN H-Bridge 10A)

Two full H-bridges with overcurrent and short protection; Light Client name `CAN H-Bridge 10A`. Manual 8.1
covers firmware 12.2 or later [pdf: hbridge p1, p4].

| Item | Value |
| --- | --- |
| Supply | 6-24 V; manual history 7.1 states 12 V installations only [pdf: hbridge p4, p45] |
| Current | 10 A continuous, up to 30 A peak (at 4 kHz PWM) per bridge [pdf: hbridge p4] |
| PWM | low side only, 12-bit, 3907-20000 Hz shared by both bridges, default 3907 Hz [pdf: hbridge p4, p10] |
| Inputs | 4, analog 0-5 V (10-bit, sent as mV) or digital duty 35-200 Hz (12-bit) [pdf: hbridge p4, p11] |
| Connector | 211PC249S8053 [pdf: hbridge p4] |

Pinout [pdf: hbridge p6, p7]: A1 signal GND, A2 input 1, A3 input 3, B2 input 2, B3 input 4, A4/B4 bridge 1A,
A5/B5 bridge 1B, A6/B6 bridge 2A, A7/B7 bridge 2B, A8/B8/C8 VBat, B1/C1 power GND, C2 signal GND, C3 sensor
+5 V, C6 CAN L, C7 CAN H. Up to 25 A per supply pin, 15 A per output pin; all ground and VBat pins must be
connected. Connector markings may differ from the manual; the manual's numbering is the valid one [pdf: hbridge p6, p7].

Control model [pdf: hbridge p9, p10, p11]: per bridge `DIR#A`, `DIR#B` (each half-bridge to VBat or GND) and
`PWM#` (low-side duty, capped by `Duty cycle limit`, default 100 %). Protection per bridge, checked every 50 ms:
`Inrush current` 1-30 A (instant off), `Continuous current` 0.5-10 A (current above it but below `Inrush current`
switches the bridge off after `Inrush time` 0.05-12.75 s; the timer restarts whenever current drops below it),
`Retry time` 0.05-12.75 s; `Reset Method`: Power cycle, Retry time, DIR change, DIR change or Retry time. Duty below about 0.56 % at 3.9 kHz (1.4 % at 10 kHz, 2.9 % at 20 kHz) gives no pulse. Both bridges of
one unit can be paralleled (same DIR and PWM sources); bridges of two units cannot [pdf: hbridge p10].

Source mapping [pdf: hbridge p12, p13]:

| Source | DIR to VBat when | PWM duty |
| --- | --- | --- |
| CAN Byte B1-B4 | B > 127 (send 0/1 x 255) | 0-255 = 0-100 % |
| CAN Word W1-W2 | W > 0 | -4095..0..4095 = 100..0..100 %; beyond +-4095 = 100 % |
| Input, analog | 2.5-5 V | `In min volt.`..`In max volt.` = 0-100 % (optional middle offset at 2.5 V) |
| Input, digital | 50-100 % DC | `In min DC`..`In max DC` = 0-100 % (optional middle offset at 50 %) |
| PMU Key TOP/BOTTOM 1-6 | key state > 0 | n/a |
| Position control 1-2 | output > 0 % | closed loop |
| Limit switches ctrl 1-2 | moving to A | MAX% while moving, else 0 % |

A PWM source of `0%` disables the bridge [pdf: hbridge p13]. Input PWM defaults: `In min volt.` 500 mV,
`In max volt.` 4500 mV, hysteresis 250 mV, `PWM# off delay` 25 ms (10-250 ms; output 0 % if the input stays out of
range that long) [pdf: hbridge p14].

CAN parameters [pdf: hbridge p15, p16]:
- `CAN ID` (stream base) default 0x770; `CAN Input ID` default 0x774; `CAN Keyboard In. ID` (PMU keypad frame)
  default 0x662. 11-bit or 29-bit selectable for the first two. A stream frame whose ID equals `CAN Input ID` or
  `CAN Keyboard In. ID` is not sent, so keep CAN ID..CAN ID+3 clear of both [pdf: hbridge p15, p26].
- `CAN Timeout` 0.05-12.75 s, default 1.00 s. `CAN Timeout mode`: `Disable outputs` (default; bridges off if any
  variable uses the input frame or a PMU key; off after power-up until the first frame) or `Inputs set to zero`.
  Zero counts as active for inputs set to Active low [pdf: hbridge p15, p16].

Input frame at `CAN Input ID`: 8 bytes, big-endian, B1-B4 = bytes 0-3 (u8), W1 = bytes 4-5, W2 = bytes 6-7 (s16);
frames shorter than 8 bytes are ignored [pdf: hbridge p12].

Stream, four 8-byte frames every 50 ms, big-endian [pdf: hbridge p26, p27, p28]:

| Frame (default) | Bytes | Channel | Scale | Unit |
| --- | --- | --- | --- | --- |
| ID+0 (0x770) | 0..1 to 6..7 | Analog input 1-4 (u16 mV) or Duty cycle 1-4 (u16), by input mode | 1 / 100/4095 | mV / % |
| ID+1 (0x771) | 0..1, 2..3 | Current 1, Current 2 (u16) | 0.01 | A |
| | 4..5 | VBat (u16) | 0.1 | V |
| | 6..7 | Update freq. (u16) | 1 | Hz |
| ID+2 (0x772) | 0 | bridge 1 bits: 0x01 1A fault, 0x02 1B fault, 0x04 1A dir, 0x08 1B dir, 0x10 overcurr. | | |
| | 1 | bridge 2 bits, same layout | | |
| | 2 | CAN timeout remaining (u8) | 0.05 | s |
| | 3 | Heartbeat (u8, +4 per 50 ms cycle) | 1 | |
| | 4..5, 6..7 | PWM1, PWM2 (u16) | 100/4095 | % |
| ID+3 (0x773) | 0..1 mask 0xFFF0 | Position 1 (12-bit) | 100/4095 | % |
| | 1..2 mask 0x0FFF | Setpoint 1 (12-bit) | 100/4095 | % |
| | 3..4 mask 0xFFF0 | Position 2 | 100/4095 | % |
| | 4..5 mask 0x0FFF | Setpoint 2 | 100/4095 | % |
| | 6 high / low nibble | Pos ctrl 1 / 2 state: 0 OK, 1 Error volt high, 2 Error volt low | | |
| | 7 high / low nibble | Limit sw 1 / 2 state: 0 Stopped, 1 Moving to A, 2 Moving to B, 3 Reached A, 4 Reached B | | |

`Bridge #A/B fault` = 1 means the half-bridge is disabled (driver protection, overcurrent, CAN timeout in
Disable outputs mode, or start-up); `CAN timeout` channel reaching 0 means a timeout [pdf: hbridge p24, p25].

Position control (two PID loops, feedback from an analog input) [pdf: hbridge p16, p17, p18, p19]: output
-100..100 %, normalised to 14 V; I-term reset when error exceeds 10 %. Assign the output to DIR#A, DIR#B (exactly
one inverted) and PWM#. Settings: `Min / Max valid voltage` (outside: output 0 %, state error), `Min / Max
voltage` (0 % and 100 % position; swap for reverse), `Lower / Upper margin` 0-30 %, `kP`, `kI`, `kD` 0.00-257.00,
`kD filter` 0-8. Setpoint scaling: Byte 0-255, Word 0-4095, analog 0-5 V, digital 0-100 % all map to 0-100 %,
then into the margin window. Limit-switch control has no movement timeout; a failed switch runs the motor until
overcurrent trips [pdf: hbridge p22].

Manual examples with EMU PRO [pdf: hbridge p29, p30, p33, p36, p37, p38, p39]: DBW motor on bridge 1, EMU PRO
sends signed duty in W1 (-4095..4095 = -100..100 %), example timeout 0.5 s; two throttles use W1 and W2 of the
same 0x774 frame; an electronic wastegate uses Position control 1 with the setpoint from a user number
(`n_boostControl_4096`, boost control x 40.96) in W1 of a 100 Hz frame, example voltages 500/4500 mV, valid
50/4950 mV, margins 5 %.

On EMU PRO (client 261.5): throttle `Output` option `ECUMASTER Dual H-Bridge CAN` (value 102)
[enum: eDbwOutputIdx] opens `CAN channel` (`CAN 1`/`CAN 2`, default CAN 1) [enum: eCanBus], `CAN Input ID`
(default 1907 = 0x773, range 64-2015), `CAN ID` (default 1904 = 0x770), `DIR/PWM word index` (`Word W1` 0,
`Word W2` 1) [enum: eDualHBridgeWordIdx], `H-Bridge number` (`H-Bridge 1` 0, `H-Bridge 2` 1)
[enum: eDualBridgeNumber] and channel `H-Bridge state` [def: dbw/throttles/dualHBridgeCanInputId,
dbw/throttles/dualHBridgeCanId]. State bits: 0 Out A fault, 1 Out B fault, 2 Overcurrent error,
3 Overtemperature error, 4 Communication error, 5 Configuration error [enum: eDualHBridgeState]. The definition's
`CAN Input ID` default 0x773 differs from the device default 0x774 and equals the device's own ID+3 stream frame.

## Wheel Speed to CAN

Four differential frequency inputs (VR, Hall, MR, digital) to CAN; can sit in parallel with a working ABS;
also OEM speed formats, edge counter, quadrature encoders. Manual 3.0 covers firmware 16.0 or later
[pdf: wheelspeed p1, p4].

| Item | Value |
| --- | --- |
| Supply | 6-22 V, reverse polarity protected to 16 V [pdf: wheelspeed p4] |
| Inputs | differential, 0-7 V, 50 kHz combined max [pdf: wheelspeed p4] |
| Pull options | None; 1k + to 5 V; 140/220/390 R + to GND; 140/220/390 R - to 12 V [pdf: wheelspeed p4] |
| Connector | Molex MX120G 12P 367921201 [pdf: wheelspeed p4] |
| Pins | 1/2 S1 +/-, 3/4 S2, 5/6 S3, 11/12 S4, 7 12 V after ign., 8 GND, 9 CAN L, 10 CAN H [pdf: wheelspeed p5] |

Input setup applies to all four inputs: `Logic threshold`, `Double gain enable`, `Pull up/down`, `Max frq change`
(kHz/s, lower = stronger filtering) [pdf: wheelspeed p9]. Per sensor type [pdf: wheelspeed p21, p22, p24]: VR,
pull None, threshold as low as stays stable at low speed; Hall, threshold midway between comparator min and max
from diagnostics, `Positive, 1k, 5V` if open collector without external pull-up; MR, threshold midway, internal
`Positive, XR, GND` or `Negative, XR, 12V` per wiring variant. On a working ABS circuit, pull must be None
[pdf: wheelspeed p24]. Encoders: encoder 1 on inputs 1+2, encoder 2 on inputs 3+4 [pdf: wheelspeed p27].

Wheel speed calculation [pdf: wheelspeed p9, p10, p11]: `Calculation type` Width, Profile & Diameter / Tire
Diameter / Tire Circumference; per axle `Sensor teeth count`, dimensions, `Effective radi ratio` (calibrate at low
speed), `Dynamic corr` (% per 1000 wheel rpm, calibrate at high speed afterwards); rear `Same as front`;
filter 0-9 with a separate low-speed strength below `Low speed thr` (km/h).

Output frames (each has its own `Output ID` and `Update frequency`; u16 big-endian unless stated) [pdf: wheelspeed p11-p17]:

| Output | Default ID | Bytes 0..1 / 2..3 / 4..5 / 6..7 | Scale |
| --- | --- | --- | --- |
| EMU speed output | 0x663 | FL / FR / RL / RR speed | raw / 16 = km/h (raw 0-4095) |
| OEM speed output, preview | 0x648 | FL / FR / RL / RR speed | raw / 16 = km/h |
| Custom speed output | 0x649 | FL / FR / RL / RR speed raw | user multiplier and divider |
| Frequency output | 0x64A | Sensor1-4 freq raw | user multiplier and divider |
| Edge counter output | 0x64B | Sensor1-4 count raw | user multiplier and divider |
| Encoder output | 0x64C | byte 0 Encoder 1 dir, byte 2 Encoder 2 dir (u8 0-1) | 1 |

OEM output vehicles: Mitsubishi Lancer, Dodge Charger Gen I; frames sent on vehicle-specific IDs
[pdf: wheelspeed p12]. Edge counter `Edge type`: Rising, Falling, Both [pdf: wheelspeed p15].

Diagnostics (`Enable`, default ID 0x700) [pdf: wheelspeed p17, p18, p19]:

| Frame | Content |
| --- | --- |
| 0x700 | bytes 0-3 S1-S4 input voltage u8 x100/3035 V; bytes 4-7 S1-S4 comparator voltage u8 /77 V |
| 0x701 | bytes 0-3 S1-S4 comparator min, bytes 4-7 comparator max, u8 /77 V |
| 0x702 | S1-S4 frequency u16 /10 Hz |
| 0x703 / 0x704 | S1, S2 / S3, S4 period u32 /10 us |
| 0x705 / 0x706 | S1, S2 / S3, S4 low time u32 /10 us |
| 0x707 / 0x708 | S1, S2 / S3, S4 high time u32 /10 us |

## GPS to CAN (GPStoCAN and GPStoCAN V2)

Three manuals: GPStoCAN rev 1.4 for firmware 17.x (V1, with IMU fusion) [pdf: gps p1]; GPStoCAN V2 rev 1.0 for
firmware 1.x [pdf: gpsv2 p1]; GPStoCAN document 3.4 for V2 firmware 2.0 or later [pdf: gps2 p1, p3].

| Item | V1 [pdf: gps p2, p3, p4] | V2 [pdf: gps2 p3, p4] |
| --- | --- | --- |
| Position rate | 20 Hz (10 Hz or less with IMU fusion off) | 25 Hz |
| IMU | calibrated 1 Hz vehicle frame; high rate 100 Hz enclosure frame | 100 Hz |
| Velocity accuracy | 0.5 m/s | 0.05 m/s |
| Heading accuracy | 1 deg | 0.3 deg |
| Variants | DT, AS | DT, AS-SR, AS (discontinued) |

Common: 6-22 V, reverse polarity to 16 V, active antenna only, axes X front, Y right, Z down (positive
acceleration in those directions), mount with the dampers and Z pointing down [pdf: gps2 p3, p4, p7]. DT pins:
1 ground, 2 CAN H, 3 CAN L, 4 +12 V switched. AS/AS-SR pins: 1 +12 V switched, 2 CAN H, 3 and 4 bridged for the
internal terminator, 5 CAN L, 6 ground. AS and AS-SR share the pinout but not the connector [pdf: gps2 p3, p5, p6].
Antenna connector torque 4 Nm [pdf: gps2 p7].

Properties [pdf: gps2 p8, p9] [pdf: gps p10]: per output (`Ecumaster output`, `Format M output`, `High rate IMU
output`) `Enable` and `Output CAN ID` (base); `Navigation systems`; `Static hold config` (position held and speed
0 until `Distance threshold` m or `Speed threshold` km/h is exceeded). V1 only: `IMU fusion enable`.

Ecumaster format, big-endian [pdf: gps2 p12, p13] [pdf: gps p7]:

| Frame (default) | Bytes | Channel | Type | Scale | Unit |
| --- | --- | --- | --- | --- | --- |
| base+0 (0x400) | 0..3 | Latitude | s32 | 1e-7 | deg |
| | 4..7 | Longitude | s32 | 1e-7 | deg |
| base+1 (0x401) | 0..1 | Speed | s16 | 36/1000 | km/h |
| | 2..3 | Height | s16 | 1 | m |
| | 4 | Noise (V1 only) | u8 | 1 | |
| | 5 | Satellites number | u8 | 1 | |
| | 6 mask 0x0F / 0xF0 | GPS frame index / Empty frame index (0-15) | 4-bit | 1 | |
| | 7 mask 0x07 | GPS status | 3-bit | 1 | |
| | 7 bits 3-5 | IMU fusion status (V1 only) | 3-bit | 1 | |
| base+2 (0x402) | 0..1, 2..3 | Heading motion, Heading vehicle | u16 | 1 | deg |
| | 4..5, 6..7 | X, Y angle rate | s16 | 0.01 | deg/s |
| base+3 (0x403) | 0..1 | Z angle rate | s16 | 0.01 | deg/s |
| | 2..3, 4..5, 6..7 | X, Y, Z acceleration | s16 | 0.01 | g |
| base+4 (0x404) | 0..5 | UTC year (offset +2000), month, day, hour, minute, second | u8 each | 1 | |
| | 6..7 | UTC millisecond | u16 | 1000/65536 | |

GPS status: 1 NoFix, 3 GPS-2D, 4 GPS-3D on V2 [pdf: gps2 p10]; V1 adds 2 IMU and 5 GPS+IMU [pdf: gps p8].
IMU fusion status (V1): 0 Initialization, 1 Fusion, 2 Suspended, 3 Disabled (error), 4 Disabled (user)
[pdf: gps p8]. The heading channels carry whole degrees although the specification states 0.01 deg resolution
[pdf: gps2 p4, p12].

Format M (defaults 0x680-0x683) [pdf: gps2 p13, p14]: 0x680 lat, lon s32 1e-7 deg; 0x681 bytes 0..3 Time (M)
s32 HHMMSS.sss as integer, 4..5 Speed (M) u16 0.1 km/h, 6..7 Altitude (M) s16 0.1 m; 0x682 bytes 0..2 Date (M) u24
DDMMYY, 3 Valid (M) s8 (-1 Warning, 0 Unknown, 1 Valid), 4..5 True course (M) s16 0.1 deg, 7 Satellites (M) u8;
0x683 byte 4 FAA mode (M) s8, byte 5 Fix quality (M) s8 (-1 Unknown, 0 Invalid, 1 GPS) [pdf: gps2 p11].

High rate IMU (defaults 0x408, 0x409) [pdf: gps2 p14]: 0x408 bytes 0..1/2..3/4..5 HR X/Y/Z ang rate s16 0.01 deg/s;
0x409 same bytes HR X/Y/Z accel s16 0.01 g. On V1 these are in the enclosure frame, not the vehicle frame
[pdf: gps p10].

V1 IMU calibration runs automatically and restarts after moving the unit, a firmware update or a configuration
change; `GPS status` and `IMU fusion status` show progress. LED: red no fix, blue GNSS or IMU fix, green
GNSS+IMU. Lap timing on ADU at a rate other than 20 Hz needs ADU 85.1 or later [pdf: gps p11, p12].

On EMU PRO (client 261.5): scope `ECUMASTER GPS to CAN` with `Enable`, `CAN bus`, `CAN base ID` (default 1024 =
0x400, 0-2047), `Use high rate IMU output` (default off) and `High rate IMU CAN base ID` (default 1032 = 0x408),
channel `Diagnostics` [def: communication/gpsToCan/baseCanID, communication/gpsToCan/useHRIMU]. Diagnostics: -3
Error: high rate IMU communication timeout, -2 Error: communication timeout, -1 Error: general, 0 Unused, 1 OK - 3D
Fix, 2 OK - 2D Fix, 3 Warning: No Fix [enum: eGPStoCanDiagnostics]. `Source` of `sensors/gps`,
`sensors/accelerometer` and `sensors/gyro`: `None` 0, `Custom channel` 1, `Vehicle specific CAN Stream` 2,
`ECUMASTER GPS to CAN` 3 [enum: eGpsSensorSource] [enum: eGyroAccelerometerSensorSource].

## CAN Thermal Camera (tire and brake temperature)

16-point infrared line sensor; two versions: Tire Temp Camera and Brake Disc Temp Camera. Manual 1.0, firmware
12.3 or later [pdf: tiretemp p1, p3].

| Item | Tire | Brake |
| --- | --- | --- |
| Range | 0-255 C | 0-1020 C |
| Field of view (h x v) | 120 x 25 deg | 60 x 25 deg |
| Raw multiplier | 1 | 4 |

Sources: [pdf: tiretemp p4, p10]. Common: 6-22 V, reverse polarity to 16 V, IP67, Deutsch DTM04-4P, 5 Hz
measurement, pins 1 ground, 2 CAN H, 3 CAN L, 4 +12 V [pdf: tiretemp p3, p5]. A round mark on the housing shows
the side of point 1; on a steered wheel, mount it on an arm that moves with the knuckle [pdf: tiretemp p5, p6]. The
mounting distance formulas are images in the PDF and are not in this file.

Properties [pdf: tiretemp p8]: `Base ID`; `Wheel` adds an offset to it: Front Left +0, Front Right +2, Rear Left +4,
Rear Right +6 (sets of four ship preconfigured and labelled); `Update frequency`; `Emissivity` 0.0-1.0 (tires
typically 0.97; calibrate against a thermometer).

Stream (default base 0x420) [pdf: tiretemp p9, p10]: frame base+offset bytes 0-7 = T1-T8, frame base+1+offset
bytes 0-7 = T9-T16, each u8; C = raw x 1 (tire) or raw x 4 (brake). Defaults: FL 0x420/0x421, FR 0x422/0x423,
RL 0x424/0x425, RR 0x426/0x427.

## Battery Isolator

Solid-state battery isolator and engine kill, controlled by two switches and a CAN message; manual 3.3
[pdf: battisol p1, p3]. Variants by first three serial digits: Club M8 526, AS-SR M8 527, AS-SR Radlok 528,
AS 524 and AS Radlok 525 (discontinued; ASX connector, looms not interchangeable with AS-SR) [pdf: battisol p4].

| Item | Value |
| --- | --- |
| Operating voltage | 6-19 V; UVLO cut below 6 V [pdf: battisol p5, p13] |
| Current | 300 A continuous (at 30 C ambient), 1000 A peak [pdf: battisol p5, p9] |
| Current measurement | -1000 to 1000 A, 4 A resolution, +-10 % [pdf: battisol p5] |
| Consumption | power save < 1 mA, ON about 20 mA [pdf: battisol p5] |
| PMU/ECU output | 1.5 A, High (VBat), Low (GND) or Hi-Z; needs a relay for an ignition feed [pdf: battisol p5, p9] |
| Temperature | warning above 80 C, shutdown at 90 C [pdf: battisol p8] |

Pinout [pdf: battisol p8]: AS-SR (M8 and Radlok): 1 power save switch, 2 CAN H, 3 CAN L, 4 PMU/ECU output,
5 emergency kill switch, 6 ground. Club M8 and AS: 1 power save, 2 emergency kill, 3 PMU/ECU output, 4 CAN L,
5 CAN H, 6 ground.

Inputs [pdf: battisol p9]: power save switch, latching, active when grounded (engine kill then low-power state;
also resets after a fault); emergency switch, normally closed momentary switches in series, active when opened
(engine kill and vehicle power cut).

States [pdf: battisol p12, p18]: 0 Init, 1 ON, 2 Power Save Entry, 3 Emergency Entry, 4 OFF, 5 Load Dump. Entry
procedures last the configured timeouts so the engine stops first; current flowing into the battery holds the
unit in Load Dump; OFF is left only by toggling the power save switch. Battery saver: below `Threshold voltage`
for `Timeout`, it enters Emergency Entry; total delay = battery saver timeout + `Emerg. kill` timeout
[pdf: battisol p13].

Properties [pdf: battisol p14, p15]: `CAN ID` (stream base), `Power save` and `Emerg. kill` timeouts, `Run mode`
and `Kill mode` of the output, `Current limit` (switches OFF when exceeded), `Emerg. kill ID`, battery saver
`Enable` / `Threshold voltage` / `Timeout`, `Dis. emerg. switch`, `Dis. CAN LED warn.`, `Ena. CAN terminator`
(120 Ohm, hardware Rev. D and later). Default `Emerg. kill ID`: not documented (the manual's example is 0x0FC).

CAN kill [pdf: battisol p15]: the unit listens on `Emerg. kill ID` and the next three IDs; any frame there with
first data byte not 0x00 kills, other bytes are ignored. Give each sender its own ID of the four.

Stream, big-endian [pdf: battisol p17, p18]:

| Frame (default) | Bytes | Channel | Type | Scale | Unit |
| --- | --- | --- | --- | --- | --- |
| base+0 (0x6A0) | 0..1 | Voltage in (battery side) | u16 | 0.1 | V |
| | 2..3 | Voltage out (vehicle side) | u16 | 0.1 | V |
| | 4..5 | Current load (+ battery to car, - charging) | s16 | 1 | A |
| | 6..7 | Temperature | u16 | 0.1 | C |
| base+1 (0x6A1) | 0..1 | Flags (below) | bits | | |
| | 2 | Device state | u8 | enum | |
| | 3 | Kill countdown | u8 | 0.1 | s |
| | 4 | Heartbeat | u8 | 1 | |
| | 5..6 | Peak current since power-up | u16 | 1 | A |

Flags in bytes 0..1: 0x001 Overvoltage warn (> 19 V), 0x002 Undervoltage warn (< battery saver threshold), 0x004
Overheat warn, 0x008 Overheat kill, 0x010 Overcurrent kill, 0x020 Emergency kill, 0x040 Powersave kill, 0x080 CAN
kill, 0x100 UVLO kill, 0x200 Load dump occurred, 0x400 Battery saver kill, 0x800 Overvoltage kill. Kill flags
reset only with a device reset; Powersave kill clears when the switch is released [pdf: battisol p16, p17].
LED: green relay on, red off, toggling green/red during power save/emergency entry, yellow overheat, short
green/red/blue flash undervoltage/overvoltage/CAN error [pdf: battisol p13].

## Dimension drawings

These PDFs hold only an outline drawing with dimensions in mm, no electrical data: `CanBridge10A` (Dual
H-Bridge) [pdf: hbridge-dwg p1], `WheelSpeedModule4` (Wheel Speed to CAN) [pdf: wheelspeed-dwg p1],
`WheelTemp` (CAN Thermal Camera) [pdf: thermalcam-dwg p1], `CanGPS` (GPStoCAN and GPStoCAN V2)
[pdf: gps-dwg p1], `USB2CAN` (USB to CAN interface) [pdf: usb2can-dwg p1].

## Flaws to look for

- Two devices transmitting the same ID, or a receiver set to another device's ID: Lambda to CAN 0x664-0x665,
  Wheel Speed EMU output 0x663, H-Bridge PMU keypad input 0x662, GPS 0x400-0x404 and 0x408-0x409, thermal
  camera 0x420-0x427, H-Bridge 0x770-0x774, Battery Isolator 0x6A0-0x6A1 (defaults above).
- Dual H-Bridge input ID inside its own stream range: no frame is sent on that ID, and on EMU PRO the client
  default `CAN Input ID` 0x773 lands on the bridge's ID+3 frame while the bridge default is 0x774.
- On EMU PRO the Shiftec gear frame default (`Frame ID` 1904 = 0x770) equals the bridge's default stream base
  0x770: both at defaults on one bus clash. [def: drivetrain/gearbox/shiftec/gearFrameId]
- Dual H-Bridge commanded with CAN bytes 0/1 instead of 0/255: DIR never switches to VBat (needs > 127).
- Dual H-Bridge input frame sent only on change, or DLC below 8: CAN timeout or ignored frame, outputs off.
- Paralleled bridges with different settings or protection values; limit-switch control with a long
  `Inrush time` (no movement timeout).
- Wheel speed decoded with the wrong divider: EMU output is raw/16 km/h; diagnostics frequency is raw/10 Hz.
- GPS speed read as m/s or with scale 0.01: Ecumaster format is raw x 0.036 km/h; Format M is raw x 0.1 km/h.
- V1-only fields (Noise, IMU fusion status, GPS status 2 and 5) expected from a V2 unit.
- Brake camera values read with multiplier 1 (a quarter of the true temperature), or tire camera with 4.
- Battery Isolator kill flags with Load dump occurred: the engine kept running (output or timeouts wrong).
- Battery Isolator CAN kill from an unexpected sender on any of the four IDs from `Emerg. kill ID`.
- No terminator at a bus end built from devices that have none (most modules above).
- EGT below 200 C read as a fault on EMU Classic or EMU Black: those ECUs show nothing below 200 C.
