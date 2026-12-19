# ECUMaster shared: CAN I/O devices, interfaces, loggers and .canx

Citations: see [sources.md](sources.md). No marker means [assumed].

Shared file: identical in every ECUMaster skill of this repository. It describes ECUMaster products in general, not one ECU.

Contents (read only the section you need):

- 1. Common rules: Light Client, bit rates, termination, reserved IDs, bus status
- 2. CAN Switch Board V3 (and V1 compatibility formats)
- 3. CAN keypads (CANopen)
- 4. Digital Gear Indicator
- 5. Gateway Lite
- 6. BT CAN and BT Module
- 7. Wireless Racing Panel and Wireless Racing Kit
- 8. USBtoCAN interface
- 9. EDL-1 data logger
- 10. Light Client files
- 11. .canx and .dbc files
- 12. Flaws to look for

Byte numbers below are 0-based. "BE" = big endian. ECU-side settings: the ECU skill's own CAN reference (`can.md` in EMU PRO).

## 1. Common rules: Light Client, bit rates, termination, reserved IDs, bus status

- Light Client configures most accessories over CAN through a USB-to-CAN adapter: Ecumaster USBtoCAN, Peak PCAN-USB /
  PCAN-LAN, or Kvaser [pdf: lightclient p4]. At start: Auto detection, a fixed rate (1 Mbps, 500, 250, 125 kbps) or
  Offline; Auto listens on every rate, then sends test frames to see if a device acknowledges [pdf: lightclient p4-5].
- The device describes its own properties and channels; Light Client does not need an update for new device firmware.
  Firmware files and manuals are fetched from the internet when needed [pdf: lightclient p3].
- Every property change is written to the device's permanent memory at once; there is no Make Permanent step as in the
  ADU, PMU or EMU clients [pdf: lightclient p7].
- "Set bit rate" changes the rate of all Light Client compatible devices on the bus at once; unticking "Also
  permanently change..." changes only the adapter rate. Disconnect third-party devices first (not changed). Fixed-rate
  devices (ADU, Switch Board V3 with SPEED jumper closed) lose the connection; the program prompts [pdf: lightclient p12].
- CAN rules (switch board, PMU and ADU manuals agree): 120 ohm at both bus ends, twisted pair, one rate per bus. Per rate,
  stub (node to bus), bus length, nodes: 1 Mbps 30 cm, 40 m, 30; 500 kbps 30 cm, 100 m, 30; 250 and 125 kbps not documented
  (250 kbps is only named as typical) [pdf: switchboard p6] [pdf: pmu p39-40] [pdf: adu p25-26]. On EMU PRO: no length in guide or manual.
- Reserved IDs on CAN1: 0x012-0x017 for the PC client of PMU, fixed and not movable [pdf: pmu p97]. On EMU PRO,
  0x012-0x017 are reserved for the EMU PRO client and 0x032-0x035 for Light Client communication [pdf: guide p51].
  The Gateway Lite will not transmit frames remapped to 0x34 or 0x35 on its CAN1 (would block Light Client) [pdf: gateway p9].
- On EMU PRO, CAN1 runs at a fixed 1 Mbps; devices at 500 kbps must go on CAN2 [pdf: bt-can p5-6] [pdf: guide p52].
  CAN2 `Bus speed` options: `1 Mbps`=0, `500 kbps`=1, `250 kbps`=2, `125 kbps`=3, default 1 (500 kbps); `Termination
  resistor` default 1 [def: communication/can2/busSpeed] [def: communication/can2/terminationRes] [enum:
  eCanBusSpeed].

Bus status codes in Light Client and the EMU PRO client, Ecumaster USBtoCAN [pdf: lightclient p8] [pdf: guide p16]:

| Status | Typical cause |
| --- | --- |
| OK | no error |
| stuff, form | another device sends at a different bit rate |
| bitrec | no terminator on the bus |
| bitdom | CANL and CANH shorted |
| bit | two devices send the same ID with different DLC or data |
| ack | adapter is alone on the bus, or CANL/CANH disconnected, or CANL and CANH swapped |
| Offline | program in Offline mode |

Defaults at a glance (each row cited in its section):

| Device | Default rate | Default IDs | Termination on board |
| --- | --- | --- | --- |
| CAN Switch Board V3 | 500 kbps | 0x640-0x642 out, 0x643 in | jumper |
| CAN keypad | 500 kbps | node 0x15: 0x195, 0x615, 0x715 | not documented |
| Digital Gear Indicator | 1 Mbps | export 0x6A4 | none |
| Gateway Lite | 1 Mbps (CAN1) | diagnostic and MPX base IDs set by user | none |
| BT CAN | 500 kbps (the manual's required speed) | set by the ECU (section 6) | not documented |
| Wireless Receiver | 500 kbps | 0x640-0x642, diag 0x6A5 | none |
| USBtoCAN | per client | none | switch on case |

## 2. CAN Switch Board V3 (and V1 compatibility formats)

8 ground-switched inputs, 8 analog inputs and 4 low-side outputs on CAN; can also act as an output expander for the
ECU [pdf: switchboard p3].

| Item | Value |
| --- | --- |
| Supply | 6-22 V, switched +12 V (ignition on only); +5V and SGND pins feed sensors [pdf: switchboard p3-4] |
| Analog inputs A1-A8 | 0-5 V, 10 bit, 12 V tolerant, software-enabled pull-up [pdf: switchboard p3, p5] |
| Switch inputs S1-S8 | active to ground, internal pull-up 35 kOhm +/- 15 kOhm [pdf: switchboard p5] |
| Outputs L1-L4 | low side, 0.5 A, resistive and inductive [pdf: switchboard p3] |
| CAN | 2.0 A/B, 125, 250, 500 (default), 1000 kbps [pdf: switchboard p3] |
| Termination | 120 ohm, enabled by closing a jumper [pdf: switchboard p3, p6] |
| Size | 33 x 33 x 5 mm, 5 g [pdf: switchboard p3] |

Light Client properties [pdf: switchboard p8]: `CAN In/Out ID` (base ID, default 0x640; base+0 to +2 are sent, base+3
is received), `CAN send rate` (default 20 Hz [pdf: switchboard p12]), `R#: resistors count` (resistors in the rotary
switch ladder on that analog input), `R#: offset` (added to the computed position), `A#: pullup` (20-50 kOhm software
pull-up for a ground switch on an analog input). Channels: L1-L4, S1-S8, A1-A8 in mV, R1-R8 rotary position, AS1-AS8
analog-as-switch state.

V3 stream, all BE, factor 1, offset 0 [pdf: switchboard p10-12]:

| ID | Bytes | Content |
| --- | --- | --- |
| base+0 (0x640) | 0-1, 2-3, 4-5, 6-7 | Analog 1, 2, 3, 4, u16, mV |
| base+1 (0x641) | 0-1, 2-3, 4-5, 6-7 | Analog 5, 6, 7, 8, u16, mV |
| base+2 (0x642) | 0 | Rotary 1 = bits 4-7 (0xF0), Rotary 2 = bits 0-3 (0x0F), 0-15 each |
| | 1 / 2 / 3 | Rotary 3+4 / 5+6 / 7+8, same nibble layout |
| | 4 | SW_MASK: bit 0 = switch 1 ... bit 7 = switch 8 |
| | 5 | AS_MASK: bit 0 = analog state 1 ... bit 7 = analog state 8 |
| | 6 | LS_MASK: bit 0 = low side 1 ... bit 3 = low side 4 |
| | 7 | Heartbeat, u8, +1 per message |

Output control, base+3 (0x643), DLC >= 4: bytes 0-3 = L1-L4 ctrl, bytes 4-7 = 0 [pdf: switchboard p13]. For the ctrl
byte semantics, the V3 manual refers to the V1 description (ctrl flag plus state) [pdf: switchboard p13].

Analog state threshold: p8 says 1 above 3.0 V and 0 below 1.0 V; p11 says 0 below 2 V and 1 above 3 V [pdf:
switchboard p8, p11]. The two pages disagree on the low threshold.

Jumpers. ID3 open (default) = configured by Light Client, V3 format. ID3 closed = V1 compatibility, format chosen by
ID1/ID2 [pdf: switchboard p15]:

| ID1 | ID2 | ID3 | Result |
| --- | --- | --- | --- |
| any | any | open | Light Client configuration, V3 format |
| open | open | closed | Data Format 0 |
| closed | open | closed | Data Format 1 |
| open | closed | closed | Data Format 2 |
| closed | closed | closed | Data Format 3 |

| ID3 | SPEED | Rate |
| --- | --- | --- |
| open | open | set by Light Client, default 500 kbps |
| open | closed | 1 Mbps fixed, firmware upgrade not possible |
| closed | open | 500 kbps fixed |
| closed | closed | 1 Mbps fixed |

V1 formats, 20 Hz [pdf: switchboard p15-17] [pdf: switchboard-old p4-7]. Main frame layout, same in all four formats:
bytes 0-1 Analog 1 mV BE, 2-3 Analog 2 mV BE, 4 CALPOT 1, 5 CALPOT 2, 6 switch mask (1 = pressed), 7 heartbeat. CALPOT
is a step value of the analog input, one step per 384 mV.

| Format | Main frame ID | Extra frames | LED/output control ID |
| --- | --- | --- | --- |
| 0 | 0x334 | 0x335: byte 0 CALPOT 1, bytes 1-7 SW#1-SW#7; 0x336: byte 0 CALPOT 2, byte 1 SW#8 | 0x434 |
| 1 | 0x334 | none | 0x434 |
| 2 | 0x666 | none | 0x766 |
| 3 | 0xA1BA2f1 (29-bit) | none | 0xa1ba2f2 |

V1 output control frame, DLC >= 4: byte 0 L1 ctrl, 1 L2 ctrl, 2 L1 state, 3 L2 state, 4-7 = 0. A ctrl byte of 1 makes
the matching state byte take effect. Examples: L1 on = 1,0,1,0; L2 off = 0,1,0,0; both on = 1,1,1,1 [pdf: switchboard
p17-18]. The older V1 manual's examples ("Led#1 on: 1,1,1,1", "Led#2 off: 0,1,0,1") also set LED 2 on, and set
the LED 2 state to 1 under "off"; use the V3 manual's. Outputs switch to ground [pdf: switchboard-old p8]. The old V1
board only had 500 kbps and 1 Mbps [pdf: switchboard-old p3].

EMU Black reads the V3 board at base 0x640, with V1/V3 choice, debouncing, per-switch type (latching, non latching,
multistate) and LED assignment [pdf: switchboard p13-14]. The manual's menu `CAN, Serial / ECM switch board` is the EMU
Black V2 name; EMU Black V3 has `CAN, Serial / CAN switch board` (V2 and V3 client definitions)
[black: XML/Project/version2_175.xml, XML/Project/version3_061.xml]. On EMU PRO the
device is chosen in `communication/canSwBoard/mode`: `None`=0, `CAN Switch Board V3`=2, `CAN I/O Module`=3, `Wireless
Racing Panel / Kit`=4, `CAN Switch Board V1 0x666`=1; `CAN base ID` default 1600 (0x640), hidden for the V1 0x666
option [enum: eCSBMode] [def: communication/canSwBoard/baseCanID]. On EMU PRO, the help lists V3 or V1 Data Format 2 as
compatible [help: communication#canSwBoard]. On EMU PRO the `Diagnostics` channel reads `Error: communication
timeout`=-1, `Unused`=0, `OK`=1 [enum: eCSBDiagnostics].

## 3. CAN keypads (CANopen)

Backlit keys in green, orange and red, IP67, inserts replaceable (icon codes in the manual appendix) [pdf: keypad p2,
p11-13]. Supply 8-24 V (connector table: 12-24 V), standby under 50 mA, -40 to 85 C, 125/250/500 kbps [pdf: keypad p2,
p6]. Connector Amphenol AT06-4S: 1 blue CAN L, 2 white CAN H, 3 black ground, 4 red power [pdf: keypad p2].

Defaults: 500 kbps; base 0x195, RCV 0x615, STATUS 0x715; one status frame at power-up, which shows the base ID [pdf:
keypad p3]. Light Client names this CANopen node ID 0x15 and lists the IDs it uses as 0x000, 0x195, 0x215, 0x315,
0x415, 0x595, 0x695, 0x715 [pdf: lightclient p14]. That list omits 0x615, which the keypad manual names as the receive
ID; not resolved by the sources.

Changing rate or base ID without Light Client (frames sent to the RCV ID, DLC 8) [pdf: keypad p4-5]:

| Change | Bytes 0-7 |
| --- | --- |
| Bit rate | 0x23 0x00 0x65 0x01 0x11 SPD 0x00 0x00; SPD 0 = 125, 1 = 250, 2 = 500 kbps |
| Base ID | 0x23 0x00 0x65 0x01 0x70 NEW 0x00 0x00; base = 0x180 + NEW, RCV = 0x600 + NEW |

For PMU the base may be 0x180-0x195 (RCV 0x600, STATUS 0x700 at base 0x180); the keypad sheet says EMU Black supports
only the default IDs [pdf: keypad p3]. The client definitions offer more: EMU Black V3 keypad `Enable` (paramlist
`keypadID`) lists CANopen nodes 0x15 to 0x1F, EMU Black V2 (`spEnable`) nodes 0x15 and 0x17 [black:
XML/Project/version3_061.xml, XML/Project/version2_175.xml]. With Light Client: connect only the keypad to be changed,
use Auto rate, set the CANopen node ID (for example 0x16) in Properties; it applies at once [pdf: lightclient p12-13].
Key and LED frame layouts: not in these manuals.

On EMU PRO (from software 98.0): up to two keypads, Ecumaster and Grayhill (CANopen), plus a 5x3MT with two encoders;
set up as a CANbus Keyboard element in the Project Tree [pdf: guide p51]. `Size` types: `Ecumaster RGB with
encoders`=12, `Ecumaster RGB`=11, `Ecumaster RG (old-style)`=10, `Grayhill`=20 [enum: eCanbusKeyboardType]. On EMU
PRO, CAN2 is advised for keypads (500 kbps default), CAN1 only for a keypad running at 1 Mbps [pdf: guide p52]. On
EMU PRO, "Export keyboard state and buttons to CAN" re-sends the keypad state for ADU or PMU; save it as .canx and
import it there [pdf: guide p54].

## 4. Digital Gear Indicator

Shows gear and a 3-LED shift light; reads gear and RPM from CAN or its own inputs, and sends gear and RPM on an export
ID [pdf: geardisplay p3].

| Item | Value |
| --- | --- |
| Supply | 6-24 V, 12 V installations only [pdf: geardisplay p3, p11] |
| Inputs | analog 0-5 V; frequency TTL 0-5 V, VR tolerant to 100 V, 0.1 Hz-50 kHz [pdf: geardisplay p3] |
| CAN | 1 Mbps default, 500/250/125 kbps; no termination [pdf: geardisplay p3] |
| Connector | Deutsch DTM06: 1 +12 V, 2 GND, 3 analog in, 4 frequency in, 5 CAN L, 6 CAN H [pdf: geardisplay p3, p5] |
| Size | 88 x 58 x 45 mm, 160 g [pdf: geardisplay p3] |

Configuration in Light Client [pdf: geardisplay p6-9]:
- RPM source: CAN (ID, byte position 0-7, 1 or 2 bytes, endian, divider, multiplier), CAN-OBD (OBD-II defaults), or
  FREQ (edge, teeth per 720 deg excluding missing teeth: 60-2 = 116).
- Gear source: CAN (ID, byte position, 1/2 bytes, endian, signed/unsigned, bitfield count 1-16 and position 0-15,
  offset, Park/Reverse/Neutral raw values in decimal), AIN (voltage table for R, N, 1-7, nearest voltage wins), or VAG
  DSG (ECU CAN) defaults.
- Shift light: colour and RPM per LED 1-3, ALL RED rpm, BLINK rpm. Brightness 0-100 for LEDs and digit.
- Brightness is cut linearly from 100 % at 40 C to 0 % at 80 C board temperature [pdf: geardisplay p10].

Export stream, BE [pdf: geardisplay p10]:

| ID | Bytes | Channel | Type | Scale | Unit |
| --- | --- | --- | --- | --- | --- |
| export+0 (0x6A4) | 0-1 | Ain | u16 | 1 | mV |
| | 2-3 | Engine speed | u16 | 1 | rpm |
| | 4-5 | Temperature | s16 | 0.1 | C |
| | 6 | Gear number | s8 | 1 | |
| | 7 | Heartbeat | u8 | 1 | |

## 5. Gateway Lite

Joins two CAN buses (rates may differ) and routes frames each way by rule; also bridges Toyota/Lexus MPX (BEAN) [pdf:
gateway p3]. Needs Light Client 2.5 or later [pdf: gateway p6].

| Item | Value |
| --- | --- |
| Supply | 12 V; -40 to +85 C [pdf: gateway p3] |
| CAN | 2 x CAN 2.0 A/B; 1 Mbps default, 500/250/125 kbps; no termination [pdf: gateway p3-4] |
| Connector | DTM04-8P: 1 MPX, 2 CAN2 H, 3 CAN1 H, 4 GND, 5 +12 V, 6 CAN1 L, 7 CAN2 L, 8 unused [pdf: gateway p4] |
| PC link | through CAN1 only [pdf: gateway p5] |
| LEDs | Power, CAN1, CAN2: green blink normal, green/red error passive, red blink bus off [pdf: gateway p3] |

Properties [pdf: gateway p7-8]: CAN1 `Enable Diagnostic`, `Diagnostic frame ID`, `Enable MPX/BEAN`, `MPX data base
ID`; CAN2 `Baud rate` (CAN1 rate is set with Light Client "Set bit rate"). Per direction: `Default action` Pass or
Block, up to 50 rules. CAN1 to CAN2 has an extra `EMU/PMU/ADU frames` action for IDs 0x12-0x17. A rule is Pass, Block
(First ID to Last ID inclusive) or Remap (adds `Remapped Base ID`, incremented per ID in the range), with a comment of
up to 20 characters. Lowest rule number wins; no match uses the default action [pdf: gateway p9]. A full buffer
overwrites the oldest frame [pdf: gateway p8].

Channels [pdf: gateway p10-11]: Input voltage; per bus Status (Active, Passive, Bus Off; Bus Off needs a power cycle),
Queue fill %, Lost frames; MPX State, Failed TX, Watchdog counter (reset of MPX logic at 10), RX bit counter, Fault
code, Bus state, TX request, RTR request.

MPX/BEAN: join the car's MPX1 and MPX2 wires to pin 1 [pdf: gateway p11]. Supported MPX messages 0x1F SNOW button,
0x26 engine RPM, 0xCC ambient temperature, 0xD2 SNOW light, 0xD4 oil pressure and charge warning lamps, 0xD7 AC clutch
request, 0xF8 AC clutch and AC pressure switch state [pdf: gateway p12]. The manual says to tick "Enable MPX data"
under CAN setup in the EMU client with matching base IDs. On EMU PRO 261.5 no such option exists in the definition
(searched for "MPX" and "BEAN"). Manual stream, BE [pdf: gateway p12-13]:

| ID | Byte, bits | Channel | Type | Conversion as printed |
| --- | --- | --- | --- | --- |
| MPX base+0 TX | 0-1 | RPM | u16 | rpm = raw |
| | 2 | Oil pressure | u8 | factor column "16"; range 0-15.9375 bar, so bar = raw / 16 |
| | 3 | Ambient temp | s8 | offset 40, range -40 to 160 C |
| | 5 bit 3 (0x08) | Cranking | bit | |
| | 5 bit 2 (0x04) | Switch # / Fn # (footnote: SNOW light) | bit | |
| | 5 bit 1 (0x02) | AC clutch state | bit | |
| | 5 bit 0 (0x01) | Switch # (footnote: AC pressure switch) | bit | |
| | 6-7 | Fuel usage | u16 | range 0-655.35 l/h, so raw / 100 |
| MPX base+1 TX | 0-1 | CLT | s16 | C = raw |
| | 2-3 | Battery voltage | u16 | factor column "27"; range 0-1771.216 V fits raw / 37 |
| MPX base+2 RX | 0 bit 1 (0x02) | CAN SW # (SNOW button state) | bit | |
| | 0 bit 0 (0x01) | CAN SW # (AC request) | bit | |

Footnote pairing with rows is read from position in the PDF. The battery voltage divider (27 printed, 37 implied by
the range) and the sign of the ambient offset are not settled; confirm with a Light Client trace and a known voltage.

## 6. BT CAN and BT Module

BT CAN [pdf: bt-can p3-6]: receives ECU data on CAN and sends it by Bluetooth, one way only. For EMU Black and EMU PRO
on CAN directly; EMU Classic needs the CAN BUS Module on its extension port. Supply 5-12 V, 10 mA, -40 to +85 C,
Superseal 4-pin, 47 x 33 x 10 mm, 28 g, CAN 2.0B. Wires: red supply, black ground, green CAN H, yellow CAN L. CAN
speed for BT CAN is 500 kbps; termination must be on the bus. LED: blinking = waiting, solid = connected, off = no
power. Units built in 2026 support Bluetooth SPP and BLE (BLE works with iOS); older units may; test with the eDash
app on Android 11+ [pdf: bt-can p4].

ECU setup [pdf: bt-can p6-7]. On EMU PRO: use CAN2 (CAN1 is fixed at 1 Mbps), set `Communication / CAN 2 / Bus speed`,
enable `Communication / EMU BT CAN Stream`. EMU Black: `CAN, Serial / CAN setup` (V2: `CAN, Serial / CAN`), 500 kbps,
"Send data to BTCAN module". EMU Classic with CAN BUS Module: `Ext. port / General` (the manual adds "Configuration /"),
Device CAN-Bus, 500 kbps, "Send data to BTCAN module" [black: XML/Project/version1_227.xml]. On EMU PRO: `Enable` default 0, `CAN bus` fixed to 1 (`CAN 2`), `Base ID` fixed at 2011
(0x7DB) [def: communication/emuBtCanStreamCanBus] [def: communication/emuBtCanStreamBaseID]
[help: communication#emuBtCanStreamBaseID]. The frame layout is not documented.

BT Module (EMU Classic only, UART) [pdf: bt-module p3-6]: 3.3 V supply only; pin 5 (+5 V) must stay unconnected. Pins:
1 RXD, 2 TXD, 3 +3.3 V, 4 ground, 5 +5 V not used. Client: `Ext. port / General`, Device "ECUMASTER serial
protocol" [black: XML/Project/version1_227.xml]. Same LED meaning and SPP/BLE note as BT CAN.

## 7. Wireless Racing Panel and Wireless Racing Kit

Panel: carbon steering-wheel panel, 8 buttons, 4 eight-position rotaries, 2 paddle inputs, CR2450, 6 x 70 mm bolt
pattern, 270 g [pdf: wireless-panel p3-5]. Kit: bare board with the same inputs for the user's own switches
(digital-output rotaries only), CR1620 or external 1.8-4.2 V (3.0-3.3 V advised), external antenna, 10 g [pdf:
wireless-kit p3-9]. Kit pins S1, S4, S5, S8 are needed for pairing and upgrade; R1, S2, S3, S6, S7 for power-level
change [pdf: wireless-kit p8]. Both: 2360-2500 MHz, latency under 20 ms, 7 power levels -20 to +4 dBm, 100 m line of
sight at full power [pdf: wireless-panel p4-5] [pdf: wireless-kit p4-5].

Wireless Receiver [pdf: wireless-panel p4, p6, p8]: 6-22 V, CAN 2.0 A/B 125/250/500 (default)/1000 kbps, no
termination, DTM04-4P: 1 ground, 2 CAN H, 3 CAN L, 4 +12 V; up to 8 panels. LEDs: green powered, red blink = panel
battery about 20 %, blue blink per received packet. Bluetooth name for firmware upgrade "rf-receiver BT" (panel "rf-swpanel BT") [pdf: wireless-panel p19, p22].

Properties [pdf: wireless-panel p13]: `CAN out ID` (default 0x640), `CAN send rate`, `R#: offset` (added to the rotary
position before sending; default changed from -1 to 0 in receiver firmware 3.3 [pdf: wireless-changelog p1]), `Allow
pairing` Yes/No, diagnostic `Enable` (frame 0x6A5), `CAN diag out ID`, `Update Frequency`.

Behaviour [pdf: wireless-panel p8-10, p17-24]: pair within 10 cm by holding the two right-side buttons 3 s, again after
every battery change. The panel sends only on a change of state: a missed packet leaves the old state on CAN until the
next change, and with several panels CAN carries the panel changed last (another is not seen until touched). Power level: set the rotary to 1-7 (8 = 7) and hold the 4 marked buttons 3 s.
Bootloader (panel: outer 4 buttons 5 s; receiver: Light Client Tools) lasts 2 minutes and suspends CAN output.
Receiver CAN and RF firmware must share the major version [pdf: wireless-panel p15].

Stream, declared compatible with Switch Board V3; layout identical in both manuals [pdf: wireless-panel p27-29] [pdf:
wireless-kit p30-32]. Byte order is not stated; the masks across bytes 2-3 and 4-5 only fit BE, as on the V3 board:

| ID | Byte, bits | Channel | Scale, unit |
| --- | --- | --- | --- |
| out+0 (0x640) | 0-1, 2-3, 4-5, 6-7 | Analog 1-4 (from rotary position) | u16, mV |
| out+1 (0x641) | 0-1 | Battery voltage | u16 x 0.001 V |
| | 2, mask 0xE0 | Receiver state: 0 Active, 1 Bootloader, 2 Error | |
| | 2, mask 0x1C | Tx power lvl: 0 Not available, 1..7 = -20, -16, -12, -8, -4, 0, 4 dBm | |
| | 2-3, mask 0x03FF | Serial number part A, 0-1023 | |
| | 4, mask 0xC0 | Panel state: 0 Idle, 1 Active, 2 Bootloader | |
| | 4-5, mask 0x3FFF | Serial part B, 0-16383 | |
| | 6-7 | Serial part C, 0-65535 | |
| out+2 (0x642) | 0 | Rotary 1 = 0xF0, Rotary 2 = 0x0F | 0-15 |
| | 1 | Rotary 3 = 0xF0, Rotary 4 = 0x0F | 0-15 |
| | 2 | Battery level | u8, % |
| | 3 | Rx signal lvl | s8, dBm |
| | 4 | Switch 1 = bit 0 ... Switch 8 = bit 7 | |
| | 5 | Paddle 1 (right) = bit 4 (0x10), Paddle 2 (left) = bit 5 (0x20) | |
| diag+0 (0x6A5) | 0-1 | Panel radio FW | u16 x 0.1 |
| | 2-3 | Receiver radio FW | u16 x 0.1 |

Serial 632-2350-00058 appears as A = 632, B = 2350, C = 58 [pdf: wireless-panel p14]. Changelog: panel/kit RF 3.2
sleeps a few seconds after losing the receiver; RF 3.1 added buzzer support on panel HW rev. F and later [pdf:
wireless-changelog p1].

## 8. USBtoCAN interface

PC-to-CAN adapter for EMU PRO, PMU, ADU and Light Client devices; EMU Black and EMU Classic do not use it (USB cable
instead) [pdf: usb-can p3]. Also a sniffer, through Light Client only [pdf: usb-can p3].

| Item | Value |
| --- | --- |
| Connectors | DB9 to CAN; USB type B to PC [pdf: usb-can p4] |
| DB9 pins | 2 = CAN L, 7 = CAN H; +5 V pin carries USB power for other devices [pdf: usb-can p5] |
| Supply | 5 V from USB [pdf: usb-can p4] |
| Termination | 120 ohm, switch on the case; the bus fails without termination [pdf: usb-can p3] |
| Size | 54 x 55 x 24 mm, 80 g; -40 to +85 C [pdf: usb-can p4] [pdf: usb2can p1] |

LEDs [pdf: usb-can p3-4]: green steady on; green flashing connected to PC; green and orange flashing data; orange
steady bootloader; orange flashing firmware update; red steady temporary CAN error; red flashing permanent CAN error.
A ground wire to other devices is allowed only if grounds are at the same potential [pdf: usb-can p6]. From EMU PRO
Client 63.0 Alpha, PMU Client 44.0, ADU Client 52.4 and Light Client 1.7 the adapter can be handed between running
programs; the program that loses it goes inactive and offers to reconnect [pdf: usb-can p6-7]. Light Client 1.7
bundled USBtoCAN firmware 15.1 [pdf: lightclient-changelog p1].

## 9. EDL-1 data logger

Serial logger for EMU Classic and EMU Black, writes to SD card; not compatible with EMU PRO, which logs to a USB drive
[pdf: edl1 p3].

| Item | Value |
| --- | --- |
| Supply | 5-20 V: +12 V and chassis ground, or ECU +5 V and sensor ground [pdf: edl1 p3-4] |
| Connector | Molex 34793-0040: 1 ground, 2 RXD, 3 TXD, 4 supply; shielded cable for RXD/TXD [pdf: edl1 p4] |
| EMU Black wiring | 1-B39 sensor ground, 2-B11 RS232 TXD, 3-B24 RS232 RXD, 4-B26 +5 V [pdf: edl1 p5] |
| EMU Classic wiring | 1-4 ground, 2-2 TXD, 3-1 RXD, 4-5 +5 V [pdf: edl1 p5] |
| Card | SDHC FAT32, max 32 GB, 4 GB advised; larger cards must be reformatted to FAT32 [pdf: edl1 p3, p10] |
| Clock | battery RTC; set from the EMU client Tools / Set datalogger time [pdf: edl1 p3, p8], in EMU Black V3 Tools / Set EDL-1 datalogger time [pdf: guide3 p70] |

Logging [pdf: edl1 p5-6]: a new file at every power cycle of the logger or ECU, in one folder per date. The SD card is
the only way to get logs to a PC. ECU `Device` (manual: "Ecumaster logger", "Ecumaster serial logger"), as the client
definitions spell it: EMU Black V3 `CAN, Serial / Serial` 4 "ECUMASTER logger EDL-1 (firmware 1.19 or higer)"; EMU Black
V2, same menu, 4 "ECUMASTER logger EDL-1" or 5 "ECUMASTER logger V2 EDL-1 (EDL-1 firmware 1.08 or higher)"; EMU Classic
`Ext. port / General` 5 "Ecumaster logger EDL (EDL-1 firmware 1.25 or higher)" [black: XML/Project/version3_061.xml,
XML/Project/version2_175.xml, XML/Project/version1_227.xml]. Logs open in the EMU client log window, or via Files /
Import log / Ecumaster log on EMU Classic and EMU Black V2. The EDL-1 manual names no file extension; the Data Master
change log names `.bgc` for EMU Classic logs [pdf: datamaster-changelog p13]. Hours per GB:
EMU Classic 40, EMU Black V2 35, EMU Black V3 20 [pdf: edl1 p6]; p3 says about 11 hours per GB [pdf: edl1 p3].

LEDs [pdf: edl1 p7]: red fast = bootloader; red double = card error; orange = no card; green = ready; green fast =
writing; blue = BT link or date set; blue flashing = waiting for pairing or BT error. Firmware: put `firmware.bin` in
the card root, insert, wait for solid green, then delete `EDL-INFO.TXT` [pdf: edl1 p7]. Card tests (firmware 1.21):
Lexar cards and the ADATA Speed plus 64 GB failed [pdf: edl1-sd p3]. Bluetooth live data with the eDash app; two-way
with EMU Black V3 or EMU Classic V3 firmware [pdf: edl1 p8]. The migration guide calls a Classic V3 firmware planned
[pdf: migration p3]; Classic client 1.227 adds "Detection of Classic V3 firmware for downgrade" [pdf: changelog1 p1].

## 10. Light Client files

| File | Written by | Content |
| --- | --- | --- |
| `.ltc-<device>` | Save project | device properties, reusable on another unit of the same type [pdf: lightclient p3, p7] |
| `.trace` | Save trace | text trace of received frames [pdf: lightclient p15] |
| CSV trace | v2.5, More / Settings | trace in CSV [pdf: lightclient-changelog p1] |
| `.canx`, `.dbc` | More / Export CAN definition | channel definition of the active device [pdf: lightclient p6, p8] |
| HTML | More / Export CAN definition HTML (v2.0) | channel definition [pdf: lightclient-changelog p1] |

Project extensions: `.ltc-batteryIsol`, `.ltc-switchboard`, `.ltc-tireTempCam`, `.ltc-brkTempCam`, `.ltc-gearDisplay`,
`.ltc-h-bridge`, `.ltc-GDIDriver`, `.ltc-gps`, `.ltc-gps2`, `.ltc-lambda`, `.ltc-wheelSpeed`, `.ltc-rf-receiver`,
`.ltc-ADU`; keypads have none [pdf: lightclient p3]. ADU support in Light Client is limited to firmware and layout
upgrades for series-run units [pdf: lightclient p4].

Traces were capped at 1,000,000 frames; v2.5 adds direct save beyond the cap [pdf: lightclient-changelog p1-2].
Earlier versions saved `.TRC`; the extension changed to `.trace` in v1.5-rc6 [pdf: lightclient-changelog p2]. In the
trace view a 3-character ID is 11-bit, an 8-character ID is 29-bit, "h" marks hex, grey rows are no longer on the bus
[pdf: lightclient p14]. Offline mode can mount a virtual device from a local file or from ECUMASTER.com to read its
properties and channels and export .canx/.dbc without hardware [pdf: lightclient p15-16]. v2.5 added the EMU PRO 261.x
versioning and Gateway Lite [pdf: lightclient-changelog p1]. No `.ltc-*` or `.trace` sample was available.

## 11. .canx and .dbc files

`.canx` is the Ecumaster CAN stream definition format between Ecumaster clients; `.dbc` the standard one. The local EMU
PRO, Data Master, EMU Black and Classic client folders hold none (only `saveCanx` icons): `.canx` structure not documented.

Import (EMU PRO, PMU, ADU) [pdf: guide p41-42] [pdf: pmu p83-84] [pdf: adu p120-121]: Project Tree > Add > Import
.CANX / .DBC file; choose the receiving bus (CAN1 or CAN2), pick channels (filter or Select all). Import creates the
channels plus one or more receive elements (EMU PRO: CANbus Receive Frame; PMU and ADU: CANbus Message Object). .dbc
import may warn about units the target does not know and about channel names already in use. PMU and ADU accept up to
150 CAN channels over both buses [pdf: pmu p83] [pdf: adu p121].

Export: EMU PRO saves a CANbus Transmit Frame with "Save .CANX File" or "Save .DBC File" [pdf: guide p51]; PMU saves a
CANbus Export the same way, and its .canx recreates message object, ID, name and inputs on the receiving PMU [pdf: pmu
p95-97]. Light Client exports any device definition (section 10). Typical uses: an EMU PRO keypad state or encoder
page channel exported as .canx and imported into ADU or PMU [pdf: guide p54, p149]; PMU stream files
`PMU-16_#1_ID668.canx`, `PMU-16_#2_ID670.canx`, `PMU-16_#3_ID678.canx`, `PMU-24_#1_ID668.canx`,
`PMU-24_#2_ID678.canx`, `PMU-24_#3_ID688.canx` shipped with PMU and ADU clients [pdf: pmu p45] [pdf: adu p225]. PMU
control from EMU Classic or EMU Black uses `EMU_BLACK.canx` [pdf: pmu-can p3].

Version notes: EMU PRO 261.5 changelog lists compound/multiplexed stream support and units in .canx/.dbc imports, and
a Save DBC button for transmit frames [pdf: changelog p3, p19]. Light Client 2.0 fixed signed/unsigned of 16-bit types
in .canx export, 2.4 added decimal places, 2.5 multiplexed frames; its .dbc export replaces "." in signal names with
"_" [pdf: lightclient-changelog p1]. PMU and ADU DBC importers were fixed for big-endian signals whose bit position or
count is not a multiple of 8 [pdf: pmu-changelog p15] [pdf: adu-changelog p19].

## 12. Flaws to look for

- Two devices on one bus at base 0x640 (Switch Board V3 and Wireless Receiver default there) or a
  second keypad still at node 0x15: duplicate IDs, Light Client "bit" status.
- On EMU PRO: a 500 kbps accessory (keypad, Switch Board, Wireless Receiver, BT CAN) on CAN1, which is fixed at
  1 Mbps. On any ECU: a 1 Mbps default device (Gear Indicator, Gateway Lite CAN1) on a 500 kbps bus.
- Gateway rule or user transmit frame using 0x012-0x017 or 0x032-0x035 on CAN1.
- On EMU PRO: `canSwBoard/mode` set to `CAN Switch Board V1 0x666` while the board's ID3 jumper is open (board then
  sends V3 format at 0x640), or V3 selected with a board jumpered to a V1 format.
- Switch Board analog-state (AS) logic relying on a 1-2 V input: the manual gives two different low thresholds.
- Wireless panel state on CAN that does not match the panel after a weak-signal period, or after a driver change with
  several panels: the panel transmits only on change.
- No terminator, or three: Gear Indicator, Gateway Lite and Wireless Receiver have none on board; Switch Board and
  USBtoCAN have switchable ones. Light Client "bitrec" points to a missing terminator.
- On EMU PRO: a plan to log with an EDL-1; it is not supported.
