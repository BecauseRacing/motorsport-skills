# BMW MS41: hardware and connector

Contents (read only the section you need):

- The unit
- Flash and memory
- Connector pins
- Missing from the pinout
- Flaws to look for

## The unit

Siemens MS41, 88-pin connector [train: 2]. CPU is an Infineon (Siemens) C166 at 20 MHz [wiki: Siemens MS41]; recovery tooling names it SAB 80C166 [repo: CAATZ/MS41-BSL-Unbricker/README.md].

| Version | Engine | Cars, per the BMW training document |
|---|---|---|
| MS41.1 | M52 | E36, E39, Z3 |
| MS41.2 | S50B32 as printed | E36 M3 |

Production 1996-1999 [train: 2]. The document covers the OBD-II (US) units only, so it says nothing about MS41.0. It prints S50B32 for the M3; the ID12 software is listed as S52 [repo: Diolum/Siemens-MS41-definitive-definitions/README.md]. Take the engine from the car, not from that line.

MS41.0 rows of the wiki firmware finder list hardware 1429861 with chassis E36, E36C, E36Z3, E38, E39, E39T and the Land Rover Defender, engines M52B20, B24, B25, B28 [wiki: Firmware Finder].

Location: E36 below the windshield on the passenger side of the engine compartment; Z3 and E39 in the electronics box. BMW's adapter for measuring at the connector is 88 88 6 614 410 [train: 9].

## Flash and memory

Holds for all families.

| Part | Facts |
|---|---|
| Flash | 256 KB. Common chip Intel 28F200 (needs 12 V to program or erase). AMD/JEDEC 29F200 and 29F400 are single supply and appear as retrofits [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md] |
| Non-flashable units | some early units cannot be programmed over the K-line [wiki: Siemens MS41] ([flashing.md](flashing.md)) |
| EEPROM | separate 512-byte 24C04: learned values, fault history, counters, identity and coding records; layout differs between families [repo: CAATZ/BimmerStein-ECU-Tool/docs/MS41_EEPROM.md] |

- A 29F400 is twice the size. The board shows the CPU one 256 KB half (the upper one as built) [repo: CAATZ/MS41-BSL-Unbricker/README.md].
- The EEPROM keeps data through a battery disconnect [train: 6]. It is not part of a ROM read, and normal ROM flashing does not write it [repo: CAATZ/BimmerStein-ECU-Tool/docs/MS41_EEPROM.md].
- Memory map and file order: [software.md](software.md).

## Connector pins

Only pins the training document prints. It covers MS41.1 and MS41.2, but some drawings name one model, as noted; confirm those on another car. MS41.0 wiring was not checked. Sensor curves and fault behaviour: [sensors.md](sensors.md), [devices.md](devices.md).

| Pin | Function | Source |
|---|---|---|
| 04, 28, 32, 34, 56 | ECM ground | [train: 6] |
| 07 | air mass meter ground | [train: 6] [train: 11] |
| 08 | air mass meter signal (printed as 1-5 V on one page, 0-5 V on another) | [train: 11] [train: 14] |
| 09 | load signal output (Ti); drawing says "E36 328i Shown" | [train: 98] |
| 10 | coolant temperature signal | [train: 42] |
| 12 | throttle position signal | [train: 10] [train: 16] |
| 14 | intake air temperature signal | [train: 18] |
| 27, 53 | idle speed valve, two-coil rotary, one ground output each | [train: 11] |
| 36 | engine speed output (TD); same E36 328i drawing | [train: 98] |
| 38 | knock sensor shield | [train: 6] |
| 39 | ground for temperature sensors | [train: 6] |
| 40 | ground for crankshaft sensor and fuel tank pressure sensor (that sensor: E36 and Z3 only) | [train: 6] [train: 65] |
| 41 | camshaft sensor shield | [train: 6] |
| 42 | throttle position sensor ground | [train: 16] |
| 43 | camshaft sensor, 120 kHz output to primary winding | [train: 27] |
| 44 | third throttle position sensor wire. Drawn with a pull-up inside the DME, so probably the supply; the function is not printed | [train: 10] [train: 16] |
| 50 | running-losses solenoid; on the E39 only from 9/97 | [train: 22] [train: 3] |
| 64 | camshaft sensor primary winding ground (listed with 41 as cam shielding on another page) | [train: 27] [train: 6] |
| 65 | camshaft sensor signal input | [train: 27] |
| 69 | fuel pump relay, switched to ground | [train: 30] |
| 73 | engine management main relay, switched to ground | [train: 30] |

The ground pins on page 6 stand under a drawing marked MS41.1 E39. The throttle sensor drawing on page 16 is labelled as an M1.7.2 module, but its pins agree with page 10 [train: 6] [train: 10] [train: 16].

Values printed with these:

- Throttle position: about 0.6 V at idle, 4.2 V at full throttle; 1-4 kOhm [train: 16].
- Intake air temperature sensor: 2.2-2.7 kOhm at 20 C [train: 18].
- Coolant sensor, ECM side: 2.250 kOhm at 20 C [train: 42]. The gauge side of the same page reads 6.7 kOhm and is not an ECM pin.

Bench power, from the recovery tool, not from BMW: +12 V on pins 26, 49 and 60, ground on 28. Pin 88 is the K-line [repo: CAATZ/MS41-BSL-Unbricker/README.md].

## Missing from the pinout

Every page of the training document was viewed, drawings included. It shows these circuits without DME pin numbers, or not at all. Do not guess a pin: take it from the wiring diagram of the exact car.

- Injectors (six separate final stages) and ignition coils, including the secondary current monitor.
- Knock sensors and crankshaft sensor signal wires.
- Oxygen sensors and their heaters.
- Secondary air pump relay and valve, purge valve, tank pressure sensor signal, barometric sensor. Page 82 has a wiring diagram of the pump relay with a DME pin, but the number is not legible in the published scan [train: 82].
- Leak detection pump. The connector drawn on pages 76 and 77 belongs to another module (M5.2.1): do not use its pins [train: 76] [train: 77].
- A/C signals and compressor relay, VANOS solenoid, exhaust flap solenoid.
- CAN, traction control lines, vehicle speed input, EWS line.
- Battery supply (KL30), ignition (KL15), diagnostic line, warning lamp.

Pins 17 (TXD II), 15 (RXD) and 20 (TXD) on page 90 are pins of the round 20-pin diagnostic connector of the car, not of the DME. The DME's line is on 17; 20 serves other modules [train: 90]. See [logging.md](logging.md).

ALE (25), NMI (29) and RSTIN (27) in recovery instructions are CPU chip pins on the board, not connector pins [repo: CAATZ/MS41-BSL-Unbricker/README.md] [repo: CAATZ/MS41-BSL-Unbricker/bsl_unbrick.py].

## Flaws to look for

- A pinout of another DME (MS42, MS43) used on an MS41 loom. Use only the table above and the car's diagram.
- Connector pin 27 (idle valve) confused with CPU pin RSTIN 27.
- Pins of the 20-pin diagnostic connector read as DME pins.
- A 12 V programming supply connected for a 29F200 or 29F400 [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md].
- A lost learned state blamed on the ROM: learned values live in the EEPROM and survive a flash.
