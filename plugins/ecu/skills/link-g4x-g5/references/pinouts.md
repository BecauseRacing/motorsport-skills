# Link G4X and G5: wire-in header pinouts

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Connectors and how to count pins
- 2. Header A, G4X wire-in
- 3. Header A, G5 wire-in
- 4. Header B, G4X wire-in
- 5. Header B, G5 wire-in
- 6. Header E, Voodoo Pro and Voodoo Pro V2
- 7. Communication connectors
- 8. Pins shared by two functions
- 9. Not documented

Find a channel by name, supplies and grounds, moving a loom between models, flaws: [pinouts-2.md](pinouts-2.md).
Limits of each output and the input counts: [hardware.md](hardware.md). Sensor settings: [sensors.md](sensors.md).
Wiring of sensors and loads: [wiring.md](wiring.md), [wiring-outputs.md](wiring-outputs.md).
Plug-in ECUs: [plugin-pinouts.md](plugin-pinouts.md).

The tables were transcribed from the pinout images of the help. Every label was legible. As a check, each model's
channels were counted: no channel number is missing or doubled on any model, and header A agrees with the text of
the loom compatibility page [help: ecu_a_loom_compatibility]. The quick start guides of all nine models print the
same pins [pdf: atomx-quickstart-guide p3; pdf: monsoonx-quickstart-guide p3]
[pdf: stormx-quickstart-guide-2020-02-05 p4, p5; pdf: furyx-quickstart-guide p4, p5]
[pdf: xtremex-quickstart-guide p4, p5; pdf: g5-voodoo-pro-quickstart-guide p6, p7, p8]
[pdf: g5-voodoo-pro-v2-quickstart-guide p6, p7, p8; pdf: neo4-quickstart-guide p6, p7]
[pdf: neo6-quickstart-guide-2025-06 p7, p8].

## 1. Connectors and how to count pins

| Model | Headers | Page |
| --- | --- | --- |
| Atom X, Monsoon X | A (34 pins) | [help: tiny_ecu_header_pinout, monsoon_ecu_header_pinout] |
| Storm X | A, B (34 each) | [help: small_ecu_black_header_pinout] |
| Fury X, Xtreme X | A, B, tuning port (orange ring), communication port | [help: i66_header_pinout, big_ecu_header_pinout] |
| Voodoo Neo 4, Neo 6 | A, B, communications panel | [help: voodoo_neo4_header_pinout, voodoo_neo6_header_pinout] |
| Voodoo Pro | A, B, E (26 pins), CAN plug on the back of the case | [help: voodoo_pro_header_pinout] |
| Voodoo Pro V2 | A, B, E, communications panel | [help: voodoo_pro2_header_pinout] |

- All drawings look **into the ECU header, which is the same as the wire side of the loom connector**
  [help: tiny_ecu_header_pinout, voodoo_pro_header_pinout]. Seen from the mating face of the loom plug, the
  picture is mirrored [assumed: follows from the stated view].
- 34-pin header, latch at the top: row 1 is pins 1-9, row 2 is 10-17, row 3 is 18-25, row 4 is 26-34, always
  left to right [img: hmfile_hash_7054e3ec.png].
- 26-pin header E: rows are 1-7, 8-13, 14-19, 20-26 [img: hmfile_hash_9f8ba574.jpg].
- Keying differs at the bottom edge: A has one centre key, B has two, E has two at the bottom and three at the top
  [img: voodooproconnectors.png].
- Colours are those of the Link loom, main colour first [assumed: usual reading of "Brown/Orange"]. Header E
  drawings give no colours [img: hmfile_hash_9f8ba574.jpg, hmfile_hash_42985d36.png].
- `Gnd Out` is another name for Sensor Ground [help: tiny_ecu_header_pinout].
- Headers of Neo 4, Neo 6 and Pro V2 are TE Superseal 1.0 [web: kb-g5-neo-specification, kb-g5-pro-v2-specification].

## 2. Header A, G4X wire-in

`-` = the drawing shows an empty box. Sources: Atom X [img: hmfile_hash_71394c42.png], Monsoon X
[img: hmfile_hash_1281958b.png], Storm X, Fury X and Xtreme X share one drawing [img: hmfile_hash_5b281d20.png].

| Pin | Atom X | Monsoon X | Storm/Fury/Xtreme X | Wire |
| --- | --- | --- | --- | --- |
| 1 | Inj 4 | Inj 4 | Inj 4 | Brown/Orange |
| 2 | Inj 3 | Inj 3 | Inj 3 | Brown/Red |
| 3 | Inj 2 | Inj 2 | Inj 2 | Brown |
| 4 | Inj 1 | Inj 1 | Inj 1 | Brown/Black |
| 5 | +14V | +14V | +14V | Red |
| 6 | Knock (V3.0+) | DI 4 / Knock (V3.0+) | +8V | Red/White |
| 7 | Shield/Gnd | Shield/Gnd | Shield/Gnd | Green |
| 8 | Trig 1 | Trig 1 | Trig 1 | Black |
| 9 | Trig 2 | Trig 2 | Trig 2 | Red |
| 10 | Ign 4 | Ign 4 | Ign 4 | Blue/Orange |
| 11 | Ign 3 | Ign 3 | Ign 3 | Blue/Red |
| 12 | Ign 2 | Ign 2 | Ign 2 | Blue/Brown |
| 13 | Ign 1 | Ign 1 | Ign 1 | Blue |
| 14 | - | An Volt 4 | An Volt 4 | White/Black |
| 15 | Temp 1 | Temp 1 | Temp 1 | Yellow |
| 16 | Temp 2 | Temp 2 | Temp 2 | Yellow/Brown |
| 17 | An Volt 1 | An Volt 1 | An Volt 1 | Yellow/Blue |
| 18 | Aux 4 | Aux 4 | Aux 4 | Orange |
| 19 | Aux 3 | Aux 3 | Aux 3 | Orange/Red |
| 20 | Aux 2 | Aux 2 | Aux 2 | Orange/Brown |
| 21 | Aux 1 | Aux 1 | Aux 1 | Orange/Black |
| 22 | An Volt 2 | An Volt 2 | An Volt 2 | White/Brown |
| 23 | - | DI 3 | DI 3 | Grey/Red |
| 24 | Gnd Out | Gnd Out | Gnd Out | Green |
| 25 | Ground | Ground | Ground | Black |
| 26 | - | Aux 6 | Aux 8 | Orange/Purple |
| 27 | - | Aux 5 | Aux 7 | Orange/Blue |
| 28 | CAN H | CAN H | Aux 6 | Orange/Green |
| 29 | CAN L | CAN L | Aux 5 | Orange/Yellow |
| 30 | DI 1 | DI 1 | DI 1 | Grey/Black |
| 31 | DI 2 | DI 2 | DI 2 | Grey/Brown |
| 32 | +5V | +5V | +5V | Red/Blue |
| 33 | An Volt 3 | An Volt 3 | An Volt 3 | Yellow/Black |
| 34 | Ground | Ground | Ground | Black |

- Storm X, Fury X and Xtreme X have one column because every header A pin is the same on them. They differ on header B
  only (section 4). Pins by channel for each model alone: [pinouts-2.md](pinouts-2.md) section 1.
- **A6** is the pin that differs most: knock on the Atom, `DI 4` or knock (one or the other) on the Monsoon,
  +8 V out on Storm, Fury and Xtreme [help: ecu_a_loom_compatibility, monsoon_ecu_header_pinout].
- Knock on Atom and Monsoon needs hardware version 3 or newer; older ones have no knock circuit
  [help: tiny_ecu_header_pinout, monsoon_ecu_header_pinout] and need firmware 6.18.8 or later
  [help: ecu_firmware_version_information].
- The Atom drawing of the help prints no wire colour for A6 [img: hmfile_hash_71394c42.png]; the quick start guide
  prints Red/White [pdf: atomx-quickstart-guide p3].

## 3. Header A, G5 wire-in

Sources: Voodoo Pro [img: hmfile_hash_0895531b.jpg], Voodoo Pro V2 [img: hmfile_hash_f9f4e643.png],
Voodoo Neo 4 [img: hmfile_hash_64e28aa1.jpg], Voodoo Neo 6 [img: hmfile_hash_be83a4e1.jpg].
`HB 1` = half of internal H-bridge 1.

| Pin | Voodoo Pro | Voodoo Pro V2 | Voodoo Neo 4 | Voodoo Neo 6 | Wire |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 4 | Inj 4 | Inj 4 | Inj 4 | Brown/Orange |
| 2 | Inj 3 | Inj 3 | Inj 3 | Inj 3 | Brown/Red |
| 3 | Inj 2 | Inj 2 | Inj 2 | Inj 2 | Brown |
| 4 | Inj 1 | Inj 1 | Inj 1 | Inj 1 | Brown/Black |
| 5 | +14V | +14V | +14V | +14V | Red |
| 6 | Ign Sw | Ign Sw | Ign Sw | Ign Sw | Red/White |
| 7 | Sensor Gnd / Shield | Shield Ground | Shield Ground | Shield Ground | Green |
| 8 | Trig 1 | Trig 1 | Trig 1 | Trig 1 | Black |
| 9 | Trig 2 | Trig 2 | Trig 2 | Trig 2 | Red |
| 10 | Ign 4 | Ign 4 | Ign 4 | Ign 4 | Blue/Orange |
| 11 | Ign 3 | Ign 3 | Ign 3 | Ign 3 | Blue/Red |
| 12 | Ign 2 | Ign 2 | Ign 2 | Ign 2 | Blue/Brown |
| 13 | Ign 1 | Ign 1 | Ign 1 | Ign 1 | Blue |
| 14 | An Volt 4 | An Volt 4 | ADIO 1 | ADIO 1 | White/Black |
| 15 | Temp 1 | Temp 1 | Temp 1 | Temp 1 | Yellow |
| 16 | Temp 2 | Temp 2 | Temp 2 | Temp 2 | Yellow/Brown |
| 17 | An Volt 1 | An Volt 1 | An Volt 1 | An Volt 1 | Yellow/Blue |
| 18 | Aux 4 | ADIO 4 | Aux 3 (HB 1) | Aux 3 (HB 1) | Orange |
| 19 | Aux 3 | ADIO 3 | Aux 7 / DI 7 | Inj 9 / DI 7 | Orange/Red |
| 20 | Aux 2 | ADIO 2 | Aux 2 | Aux 2 | Orange/Brown |
| 21 | Aux 1 | ADIO 1 | Aux 1 | Aux 1 | Orange/Black |
| 22 | An Volt 2 | An Volt 2 | An Volt 2 | An Volt 2 | White/Brown |
| 23 | DI 3 | DI 3 | DI 3 | DI 3 | Grey/Red |
| 24 | Sensor Gnd | Sensor Ground | Sensor Ground | Sensor Ground | Green |
| 25 | Ground | Ground | Ground | Ground | Black |
| 26 | Aux 8 | ADIO 8 | Aux 4 (HB 1) | Aux 4 (HB 1) | Orange/Purple |
| 27 | Aux 7 | ADIO 7 | Aux 10 / DI 10 | Inj 12 / DI 10 | Orange/Blue |
| 28 | Aux 6 | ADIO 6 | Aux 9 / DI 9 | Inj 11 / DI 9 | Orange/Green |
| 29 | Aux 5 | ADIO 5 | Aux 8 / DI 8 | Inj 10 / DI 8 | Orange/Yellow |
| 30 | DI 1 | DI 1 | DI 1 | DI 1 | Grey/Black |
| 31 | DI 2 | DI 2 | DI 2 | DI 2 | Grey/Brown |
| 32 | +5V | +5V | +5V | +5V | Red/Blue |
| 33 | An Volt 3 | An Volt 3 | An Volt 3 | An Volt 3 | Yellow/Black |
| 34 | Ground | Ground | Ground | Ground | Black |

- A5 (+14V) may be constant or switched; A6 (`Ign Sw`) must be a switched supply
  [img: hmfile_hash_0895531b.jpg, hmfile_hash_64e28aa1.jpg]. Without power on A6 the ECU does not start; the help
  says so for the Voodoo Pro [help: ecu_a_loom_compatibility]. On a constant supply at A6 a Neo or Pro V2 does not
  power down [pdf: neo4-quickstart-guide p5; pdf: g5-voodoo-pro-v2-quickstart-guide p3].

## 4. Header B, G4X wire-in

Sources: Storm X [img: hmfile_hash_e5795e70.png], Fury X [img: hmfile_hash_9431b66f.png], Xtreme X
[img: hmfile_hash_18be48f1.png]. Atom X and Monsoon X have no header B.

| Pin | Storm X | Fury X | Xtreme X | Wire |
| --- | --- | --- | --- | --- |
| 1 | Inj 8 | Inj 8 | Inj 8 | Brown/Purple |
| 2 | Inj 7 | Inj 7 | Inj 7 | Brown/Blue |
| 3 | Inj 6 | Inj 6 | Inj 6 | Brown/Green |
| 4 | Inj 5 | Inj 5 | Inj 5 | Brown/Yellow |
| 5 | - | +14V Aux 9/10 | +14V Aux 9/10 | Red |
| 6 | Temp 3 | Temp 3 | Temp 3 | Yellow/Red |
| 7 | - | Temp 4 | Temp 4 | Yellow/Orange |
| 8 | Knock 2 | Knock 2 | Knock 2 | White |
| 9 | Knock 1 | Knock 1 | Knock 1 | White |
| 10 | Ign 8 | HEATER | Ign 8 | Blue/Purple |
| 11 | Ign 7 | MES | Ign 7 | Blue/Black |
| 12 | Ign 6 | Ign 6 | Ign 6 | Blue/Green |
| 13 | Ign 5 | Ign 5 | Ign 5 | Blue/Yellow |
| 14 | - | RE | N/C | Blue/White |
| 15 | An Volt 6 | An Volt 6 | An Volt 6 | White/Red |
| 16 | An Volt 7 | An Volt 7 | An Volt 7 | White/Orange |
| 17 | Shield / Gnd | Shield / Gnd | Shield / Gnd | Green |
| 18 | - | Aux 9 | Aux 9 | Purple |
| 19 | DI 6 | DI 6 | DI 6 | Grey/Green |
| 20 | DI 5 | DI 5 | DI 5 | Grey/Yellow |
| 21 | DI 4 | DI 4 | DI 4 | Grey/Orange |
| 22 | Gnd Out | Gnd Out | Gnd Out | Green |
| 23 | An Volt 8 | An Volt 8 | An Volt 8 | White/Yellow |
| 24 | - | An Volt 9 | An Volt 9 | White/Green |
| 25 | Ground | Ground | Ground | Black |
| 26 | - | Aux 10 | Aux 10 | Purple/White |
| 27 | CAN 2 H | DI 10 / CAN 2 H | DI 10 / CAN 2 H | Grey/Purple |
| 28 | CAN 2 L | DI 9 / CAN 2 L | DI 9 / CAN 2 L | Grey/White |
| 29 | DI 8 | DI 8 | DI 8 | Grey |
| 30 | DI 7 | DI 7 | DI 7 | Grey/Blue |
| 31 | - | IPE | An Volt 10 | White/Blue |
| 32 | - | APE | An Volt 11 | White |
| 33 | An Volt 5 | An Volt 5 | An Volt 5 | Yellow/Green |
| 34 | Ground | Ground | Ground | Black |

- B27 and B28 on Fury X and Xtreme X work as `DI 10` and `DI 9` or as CAN 2
  [pdf: furyx-quickstart-guide p5; pdf: xtremex-quickstart-guide p5].
- The guides label B5 `V Ethrottle` where the help prints `+14V Aux 9/10` [pdf: furyx-quickstart-guide p5].
- E-throttle motor: `Aux 9` is motor +, `Aux 10` is motor - [pdf: furyx-quickstart-guide p3].
- Fury B10, B11, B14, B31 and B32 are the internal wideband controller. The same pins are `Ign 8`, `Ign 7`, N/C,
  `An Volt 10` and `An Volt 11` on the Xtreme.
- The Fury therefore has no `Ign 7`, `Ign 8`, `An Volt 10` or `An Volt 11` pin.

## 5. Header B, G5 wire-in

Sources: Voodoo Pro [img: hmfile_hash_9ff0d4c2.jpg], Voodoo Pro V2 [img: hmfile_hash_be620dfd.png],
Voodoo Neo 4 [img: hmfile_hash_c001f6f0.jpg], Voodoo Neo 6 [img: hmfile_hash_a4744dc4.jpg].

| Pin | Voodoo Pro | Voodoo Pro V2 | Voodoo Neo 4 | Voodoo Neo 6 | Wire |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 8 | Inj 8 | Inj 8 | Inj 8 | Brown/Purple |
| 2 | Inj 7 | Inj 7 | Inj 7 | Inj 7 | Brown/Blue |
| 3 | Inj 6 | Inj 6 | Inj 6 | Inj 6 | Brown/Green |
| 4 | Inj 5 | Inj 5 | Inj 5 | Inj 5 | Brown/Yellow |
| 5 | +14V E-Throttle | +14V E-Throttle | +14V E-Throttle | +14V E-Throttle | Red |
| 6 | Temp 3 | Temp 3 | Temp 3 | Temp 3 | Yellow/Red |
| 7 | Temp 4 | Temp 4 | Temp 4 | Temp 4 | Yellow/Orange |
| 8 | Knock 2 | Knock 2 | Knock 2 | Knock 2 | White |
| 9 | Knock 1 | Knock 1 | Knock 1 | Knock 1 | White |
| 10 | Ign 8 | Ign 8 | Heat | Heat | Blue/Purple |
| 11 | Ign 7 | Ign 7 | MES | MES | Blue/Black |
| 12 | Ign 6 | Ign 6 | Ign 6 | Ign 6 | Blue/Green |
| 13 | Ign 5 | Ign 5 | Ign 5 | Ign 5 | Blue/Yellow |
| 14 | An Volt 14 | An Volt 14 | RE | RE | Blue/White |
| 15 | An Volt 6 | An Volt 6 | ADIO 3 | ADIO 3 | White/Red |
| 16 | An Volt 7 | An Volt 7 | ADIO 4 | ADIO 4 | White/Orange |
| 17 | Shield / Gnd | Shield Ground | Shield Ground | Shield Ground | Green |
| 18 | Aux 9 (HB) | Aux 1 (HB 1) | Aux 5 (HB 2) | Aux 5 (HB 2) | Purple |
| 19 | DI 6 | DI 6 / K-Line 2 | DI 6 | DI 6 | Grey/Green |
| 20 | DI 5 | DI 5 / K-Line 1 | DI 5 / K-Line | DI 5 / K-Line | Grey/Yellow |
| 21 | DI 4 | DI 4 | DI 4 | DI 4 | Grey/Orange |
| 22 | Gnd Out | Sensor Ground | Sensor Ground | Sensor Ground | Green |
| 23 | An Volt 8 | An Volt 8 | ADIO 5 | ADIO 5 | White/Yellow |
| 24 | An Volt 9 | An Volt 9 | ADIO 6 | ADIO 6 | White/Green |
| 25 | Ground | Ground | Ground | Ground | Black |
| 26 | Aux 10 (HB) | Aux 2 (HB 1) | Aux 6 (HB 2) | Aux 6 (HB 2) | Purple/White |
| 27 | DI 10 | DI 10 | CAN2 High | CAN2 High | Grey/Purple |
| 28 | DI 9 | DI 9 | CAN2 Low | CAN2 Low | Grey/White |
| 29 | DI 8 | DI 8 | Aux 12 | Ign 8 | Grey |
| 30 | DI 7 | DI 7 | Aux 11 | Ign 7 | Grey/Blue |
| 31 | An Volt 10 | An Volt 10 | IPE | IPE | White/Blue |
| 32 | An Volt 11 | An Volt 11 | APE | APE | White |
| 33 | An Volt 5 | An Volt 5 | ADIO 2 | ADIO 2 | Yellow/Green |
| 34 | Ground | Ground | Ground | Ground | Black |

- On the Voodoo Pro the pair `Aux 9` and `Aux 10` is marked as usable as an H-bridge
  [img: hmfile_hash_9ff0d4c2.jpg]; it is Internal H-Bridge 1 [help: ecu_status_runtimes].
- Neo 4 and Neo 6 header B differ only in B29 and B30.

## 6. Header E, Voodoo Pro and Voodoo Pro V2

Sources: Voodoo Pro [img: hmfile_hash_9f8ba574.jpg], Voodoo Pro V2 [img: hmfile_hash_42985d36.png].

| Pin | Voodoo Pro | Voodoo Pro V2 |
| --- | --- | --- |
| 1 | Inj 12 | Inj 12 |
| 2 | Inj 11 | Inj 11 |
| 3 | Inj 10 | Inj 10 |
| 4 | Inj 9 | Inj 9 |
| 5 | CAN 2 H | CAN 2 High |
| 6 | CAN 2 L | CAN 2 Low |
| 7 | Ground | Ground |
| 8 | Inj 16 / Ign 12 | Inj 16 / Ign 12 |
| 9 | Inj 15 / Ign 11 | Inj 15 / Ign 11 |
| 10 | Inj 14 / Ign 10 | Inj 14 / Ign 10 |
| 11 | Inj 13 / Ign 9 | Inj 13 / Ign 9 |
| 12 | An Volt 12 | An Volt 12 |
| 13 | An Volt 13 | An Volt 13 |
| 14 | Aux 11 (HB) | Aux 3 (HB 2) |
| 15 | Aux 13 / WB1 Heater | Aux 5 / WB1 Heat |
| 16 | WB1 RE | WB1 RE |
| 17 | WB1 IPE | WB1 IPE |
| 18 | WB1 APE | WB1 APE |
| 19 | WB1 MES | WB1 MES |
| 20 | Aux 12 (HB) | Aux 4 (HB 2) |
| 21 | Ground | Ground |
| 22 | Aux 14 / WB2 Heater | Aux 6 / WB2 Heat |
| 23 | WB2 RE | WB2 RE |
| 24 | WB2 IPE | WB2 IPE |
| 25 | WB2 APE | WB2 APE |
| 26 | WB2 MES | WB2 MES |

- The installer tables of both versions give the same shared order, E11 = `Inj 13` / `Ign 9` up to E8 = `Inj 16` /
  `Ign 12` [web: kb-g5-pro-v1-io-table, kb-g5-pro-v2-io-table].
- Voodoo Pro `Aux 11` and `Aux 12` are Internal H-Bridge 2 [help: ecu_status_runtimes].
- Bosch LSU 4.9 to the ECU: sensor pin 1 red to APE, 2 yellow to IPE, 3 white to HEATER / Heat, 4 grey to
  ignition switched +12 V, 5 green to MES, 6 black to RE [help: onboard_wideband].

## 7. Communication connectors

**Fury X and Xtreme X**: 6-pin port on the front plate, directly below the tuning port. **Voodoo Pro**: 6-pin
port on the rear plate next to the Wi-Fi aerial [help: communications_port_pinout].

| Pin | Colour | Fury X, Xtreme X | Voodoo Pro |
| --- | --- | --- | --- |
| 1 | Brown | Ground | Ground |
| 2 | Blue | NC | NC |
| 3 | White | CAN H | CAN 1 H |
| 4 | Green | CAN L | CAN 1 L |
| 5 | Yellow | ECU RS232 TX | K-Line |
| 6 | Grey | ECU RS232 RX | NC |

Source of the table [help: communications_port_pinout]; the Voodoo Pro column is confirmed by [img: can_1.png].

- Pin positions, looking into the ECU connector with the key at the top: 1 upper left, 2 lower left, 3 bottom,
  4 lower right, 5 upper right, 6 centre [img: hmfile_hash_690188bd.png]. The `CAN_F` loom connector uses the same
  numbers, drawn looking into the back of the connector [img: can_fpinout_zoom70.png].
- The Voodoo Pro drawing is turned: its key points left, so 1 is lower left and 5 is upper left
  [img: can_1.png]. The order round the key is the same.
- The help names the first group "Link G4X, Xtreme, and Fury wire-in ECUs" [help: communications_port_pinout].
  The Storm drawing shows no round connectors [img: hmfile_hash_a0a2f377.png], and its guide lists `CAN 2` on
  B27 and B28 as the only bus [pdf: stormx-quickstart-guide-2020-02-05 p5].

**Voodoo Neo 4, Neo 6 and Voodoo Pro V2**: communications panel [img: hmfile_hash_b7f555b7.jpg, io.png].

| Connector | Type | Pins |
| --- | --- | --- |
| CAN 1 | WEiPU SF610B/P4 | 1 Ground black, 2 CAN Low green, 3 CAN High white, 4 Power red |
| Ethernet | WEiPU SF810B/P8 | 1 Orange/White, 2 Orange, 3 Green/White, 4 Green, 5 Blue/White, 6 Blue, 7 Brown/White, 8 Brown |
| USB | Type-C | |
| Wi-Fi | RP-SMA (reverse polarity) | |
| GPS | SMA | |

- Pin 1 of the WEiPU connectors is found from the locator notch, not from the mounted orientation
  [img: hmfile_hash_b7f555b7.jpg]. CAN 1, looking into the ECU with the notch at the top: 1 upper right,
  2 lower right, 3 lower left, 4 upper left [img: io.png].
- CAN order differs between the two families: pin 3 is CAN High on both, but **CAN Low is pin 4 on the 6-pin port
  and pin 2 on the 4-pin port**, where pin 4 is power.
- Pin 4 of the 4-pin CAN 1 port is an **output** of the ECU: +14 V, 3 A continuous, enough for a CAN Lambda
  [pdf: neo4-quickstart-guide p5; pdf: neo6-quickstart-guide-2025-06 p5; pdf: g5-voodoo-pro-v2-quickstart-guide p3].
  The specification pages say 3.6 A [web: kb-g5-neo-specification, kb-g5-pro-v2-specification]; plan for 3 A.
- The Ethernet list gives colours only, no signal names [img: io.png].

**CAN per model** (names as printed):

| Model | CAN 1 | CAN 2 |
| --- | --- | --- |
| Atom X, Monsoon X | A28 H, A29 L | none shown |
| Storm X | none shown | B27 H, B28 L |
| Fury X, Xtreme X | communication port, pins 3 H and 4 L | B27 H, B28 L, shared with `DI 10` and `DI 9` |
| Voodoo Pro | rear CAN plug, pins 3 H and 4 L | E5 H, E6 L |
| Voodoo Pro V2 | panel, pins 3 H and 2 L | E5 H, E6 L |
| Voodoo Neo 4, Neo 6 | panel, pins 3 H and 2 L | B27 H, B28 L |

The Atom and Monsoon drawings print only `CAN H` and `CAN L`; the loom page calls them CAN1
[help: ecu_a_loom_compatibility]. On the Fury and Xtreme port the help prints no bus number
[help: communications_port_pinout]; that it is CAN 1 is [assumed: CAN 2 is on header B].

## 8. Pins shared by two functions

One pin, one function. Stated for Monsoon A6 [help: monsoon_ecu_header_pinout] and for B27 and B28 of the Fury and
Xtreme [pdf: xtremex-quickstart-guide p5]; for the rest it follows from the shared pin [assumed].

| Model | Pin | Choice |
| --- | --- | --- |
| Monsoon X | A6 | `DI 4` or knock |
| Fury X, Xtreme X | B27, B28 | `DI 10` and `DI 9`, or CAN 2 |
| Voodoo Pro | E8-E11 | `Inj 16`-`Inj 13` or `Ign 12`-`Ign 9` |
| Voodoo Pro | E15, E22 | `Aux 13`, `Aux 14` or the heaters of wideband 1 and 2 |
| Voodoo Pro V2 | E8-E11 | `Inj 16`-`Inj 13` or `Ign 12`-`Ign 9` |
| Voodoo Pro V2 | E15, E22 | `Aux 5`, `Aux 6` or the heaters of wideband 1 and 2 |
| Voodoo Pro V2 | B19, B20 | `DI 6`, `DI 5` or K-Line 2, K-Line 1 |
| Voodoo Neo 4 | A19, A29, A28, A27 | `Aux 7`-`Aux 10` or `DI 7`-`DI 10` |
| Voodoo Neo 6 | A19, A29, A28, A27 | `Inj 9`-`Inj 12` or `DI 7`-`DI 10` |
| Voodoo Neo 4, Neo 6 | B20 | `DI 5` or K-Line |

A Neo 4 with a 6-wire stepper on `Aux 7`-`Aux 10` [help: output_limitations] thus has only `DI 1`-`DI 6` left.
A Neo 6 with more than 8 injectors, or a stepper on `Inj 9`-`Inj 12`, loses the same four inputs.

## 9. Not documented

- Ethernet signal names and the RS232 levels.
- Header connector type for G4X and the Voodoo Pro; terminal part numbers and wire size for all models.
- Whether PCLink warns when both functions of a shared pin are in use.
