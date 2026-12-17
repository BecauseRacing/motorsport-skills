# MaxxECU: pin-outs

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Reading the tables
- 2. GEN1 MINI, 32-pin
- 3. GEN1 connector 1, 48-pin (STREET, SPORT, V1, RACE, PRO)
- 4. GEN1 RACE connector 2, 32-pin
- 5. GEN1 PRO connectors 2, 3 and 4
- 6. GEN2 connector MX1 (SPORT, TRACK, RACE)
- 7. GEN2 connector MX2 (SPORT, TRACK, RACE)
- 8. GEN2 connector MX3 (RACE, TRACK)
- 9. GEN2 connector MX4 (RACE)
- 10. Output pins by class and limit
- 11. Other connectors: lambda, CAN module, plug-in extras
- 12. Checks made and conflicts between sources
- 13. Throttle body and pedal connectors
- Flaws to look for

Use this file for pin numbers. Limits, wiring rules and model comparison are in [hardware.md](hardware.md); the PDM20 and the expansion module are in [pdm.md](pdm.md). Every table below was generated from the vendor help table, then compared by script and by eye (rendered PDF drawings) with the vendor wiring diagrams (see section 12). Check the pin on the PDF of your own hardware revision before you crimp.

## 1. Reading the tables

- GEN1 (MINI, STREET, SPORT, V1, RACE, PRO) uses Molex CMC connectors. A position is a row letter A to M (no I) and a column 1 to 4. The 48-pin connector has rows A to M, the 32-pin has rows A to H. The tables below show one row per line and the four columns left to right. [help: wirings-maxxecu_pinout]
- GEN2 (SPORT, TRACK, RACE) uses 34-pin Superseal 1.0 connectors named MX1 to MX4, pins 1 to 34. The tables list pins 1 to 17 on the left and 18 to 34 on the right. [help: wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p9]
- GEN2 wire sizes: 0.5 mm2 (20 AWG) on most pins; 1.5 mm2 (16 AWG) on engine ground (pin 9 of MX1, MX2, MX3) and on 12V supply 1 (MX1 pin 25) and 12V supply 2 (MX2 pin 25); 0.35 mm2 (22 AWG) on MX1 pins 10 to 13 and 18 to 21 (pulse 1 and 2), MX2 pins 26 to 31 (knock) and MX4 pins 1 to 28. MX3 pins 1 and 2 (H-bridge 2) are listed as 1.0 mm2 with an AWG figure that does not match (20 AWG is about 0.5 mm2). [help: wirings-maxxecu_gen2_pinout]
- GEN1 terminals: big 0.5 to 1 mm2 643231029, big 1 to 2 mm2 643231039, small 0.75 mm2 643221029, small 0.5 mm2 643221039. Connector housings: MINI 0643193211, 48-pin 643203311, PRO connector 3 0643203319, PRO connector 2 0643191218, PRO connector 4 0643193211, RACE connector 2 0643193211. [help: wirings-maxxecu_pinout]
- ST = STREET, SP = SPORT. A cell with no bracket is the same on every model that has that connector. "none" means no function.

## 2. GEN1 MINI, 32-pin

| Row | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A | TRIGGER | TRIGGER GND | none | none |
| B | DIN 1 (Hall only) | DIN 2 (Hall only) | SENSOR GND | SENSOR GND |
| C | CLT | IAT | AIN 3 (0-5V) | AIN 4 (0-5V) |
| D | GPO 8/TACHO [660ohm pullup] | TPS | GND Shield | SENSOR GND |
| E | GPO 3 | +5V sensor supply [(peak 0.5A, max 150mA)] | CAN L | CAN H |
| F | IGN 1 | IGN 2 | IGN 3 | IGN 4 |
| G | GPO 2 | GPO 1 | INJ 1 | ENGINE GND |
| H | INJ 2 | INJ 3 | INJ 4 | +12V (ECU power supply) |

- The first batch (about 100 units, early 2019) was shipped with CAN H and CAN L swapped in the harness. The ECU pin is the truth whatever the wire colour or label: CAN H is E4, CAN L is E3. [help: wirings-maxxecu_pinout]
- No wideband controller, no knock, no EGT. DIN 1 and 2 accept Hall signals only. Sensor ground is B3, B4 and D4; the cable shield ground is D3. [help: wirings-maxxecu_pinout], [pdf: mini p1]
- The +5V sensor supply is E2: peak 0.5 A, max 150 mA continuous. [help: wirings-maxxecu_pinout]
- GPO 8 / tach (D1) has a 660 ohm pull-up. [help: wirings-maxxecu_pinout, wirings-gpo]

## 3. GEN1 connector 1, 48-pin (STREET, SPORT, V1, RACE, PRO)

The base text is the V1, RACE and PRO function. Brackets give STREET and SPORT where they differ. [help: wirings-maxxecu_pinout]

| Row | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A | GPO 5 (ST none; SP GPO 4) | IGN 1 | IGN 2 | GPO 8/TACHO [660ohm pullup] |
| B | GPO 6 (ST none; SP GPO 5) | IGN 3 | IGN 4 | GPO 1 |
| C | GPO 7 (ST none; SP AIN 5 (0-5V)) | IGN 5 | IGN 6 | GPO 2 |
| D | WBO2 Heater- | IGN 7 (ST none; SP AIN 6 (0-5V)) | IGN 8 (ST none; SP AIN 7 (0-5V)) | GPO 3 |
| E | CAN H | CAN L | GND Shield | GPO 4 (ST none; SP AIN 8 (0-5V)) |
| F | CLT | IAT | WBO2 VREF | WBO2 VS |
| G | +5V sensor supply [(peak 0.5A, max 150mA)] | TPS/AIN | WBO2 IP | WBO2 RCAL |
| H | Sensor GND | Trigger GND | TRIGGER | HOME |
| J | AIN 1 (Temperature) (ST AIN 1 (temperature); SP AIN 1 (temperature)) | AIN 2 (Temperature) | AIN 3 (0-5V) | AIN 4 (0-5V) |
| K | INJ 1 | INJ 2 | DIN/VR 1 (ST DIN 1; SP DIN 1) | DIN/VR 2 (ST DIN 2; SP DIN 2) |
| L | INJ 8 (ST none; SP GPO 11/Motor 1-) | INJ 7 (ST none; SP GPO 12/MOTOR 1+) | INJ 6 | Engine GND |
| M | INJ 3 | INJ 4 | INJ 5 | +12V ECU power supply |

- STREET has nothing on A1, B1, C1, D2, D3, E4, L1 and L2 (GPO 4 to 7, IGN 7 and 8, INJ 7 and 8 do not exist). SPORT has GPO 4 on A1, GPO 5 on B1, AIN 5 to AIN 8 (0 to 5 V) on C1, D2, D3 and E4, and the motor 1 H-bridge on L1 (GPO 11, motor 1 minus) and L2 (GPO 12, motor 1 plus). SPORT has no IGN 7 and 8 and no INJ 7 and 8. [help: wirings-maxxecu_pinout]
- Connector 1 matches the RACE, STREET, SPORT and PRO PDF diagrams for every pin the diagram labels with a position (rows A to M of ignition, injector, GPO, CLT, IAT, TPS, trigger, home, AIN, DIN and supply pins). CAN: E1 grey wire is CAN H, E2 pink wire is CAN L. [pdf: race p1, street p1, sport p1, pro p1]
- Wideband 1 pins: D1 heater minus (also GPO 9), F3 VREF, F4 VS, G3 IP, G4 RCAL; the heater plus is not a pin of this connector; the PDF takes it from the harness wire labelled "12V LAMBDA (pin 3)". [help: wirings-maxxecu_pinout], [pdf: race p1]
- Pin G1 (+5V): peak 0.5 A, max 150 mA. [help: wirings-maxxecu_pinout]
- ECU 12V is M4, engine ground is L4. A PRO also uses engine ground 2 and 3 and 12V ECU 2 (section 5). The 12-pin extra connector in the RACE and PRO harness: small pin max 15 A, big pin max 25 A. [pdf: race p1]
- GPO 8 / tacho (A4) has a 660 ohm pull-up to +5V or +12V, set in software. [help: wirings-maxxecu_pinout, wirings-gpo]

## 4. GEN1 RACE connector 2, 32-pin

| Row | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A | EGT 5+ | EGT 6+ | EGT 7+ | EGT 8+ |
| B | EGT 5- | EGT 6- | EGT 7- | EGT 8- |
| C | EGT 1 + | EGT 2+ | EGT 3+ | EGT 4+ |
| D | EGT 1- | EGT 2- | EGT 3- | EGT 4- |
| E | KNOCK GND | KNOCK 1 | KNOCK 2 | AIN 6 (0-5V) |
| F | AIN 7 (0-5V) | AIN 8 (0-5V) | DIN/VR 4 | DIN/VR 5 |
| G | GPO 15 (+12V) | GPO 16 (+12V) | AIN 5 (0-5V) | ENGINE GROUND |
| H | MOTOR 2+ | MOTOR 1- | MOTOR 2- | MOTOR 1+ |

- EGT pins are ordinary pins. The cold junction is measured by a sensor in thermal contact with these pins. [help: wirings-maxxecu_pinout]
- Knock ground is E1; the two knock inputs are E2 and E3. The PDF names Bosch 0261 231 046 sensors, not polarity sensitive. [pdf: race p2]
- G4 engine ground 2 must be connected at the same spot as the engine ground on connector 1. [pdf: race p2]
- H1 to H4 are the two motor H-bridges: H2 motor 1 minus (GPO 11), H4 motor 1 plus (GPO 12), H3 motor 2 minus, H1 motor 2 plus. The RACE PDF drawing gives these positions and they match the help. The numbering of motor 2 conflicts: the RACE PDF writes "E-Throttle 2-/GPO 13" and "2+/GPO 14", while the help table and the PRO PDF (M2 GPO 13 / motor 2 plus, M3 GPO 14 / motor 2 minus) have GPO 13 as motor 2 plus. Only the motor direction is affected; confirm direction with the e-throttle test before running the motor, and wire by the pin label (H3 is minus) if the GPO number is in doubt. [help: wirings-maxxecu_pinout, wirings-gpo], [pdf: race p2, pro p3]
- G1 and G2 are GPO 15 and 16, switched +12V. The RACE PDF says "max 2 A", the help GPO table 4 A (see [hardware.md](hardware.md) section 3); the PRO PDF calls its +12V extra outputs "max 1.5 A". Use the lowest figure. [pdf: race p2, pro p3]

## 5. GEN1 PRO connectors 2, 3 and 4

PRO connector 2 (32-pin, grey): [help: wirings-maxxecu_pinout]

| Row | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A | EGT 1+ | EGT 2+ | EGT 3+ | EGT 4+ |
| B | EGT 1- | EGT 2- | EGT 3- | EGT 4- |
| C | EGT 5+ | EGT 6+ | EGT 7+ | EGT 8+ |
| D | EGT 5- | EGT 6- | EGT 7- | EGT 8- |
| E | EGT 9+ | EGT 10+ | EGT 11+ | EGT 12+ |
| F | EGT 9- | EGT 10- | EGT 11- | EGT 12- |
| G | none | none | none | none |
| H | Engine ground 3 | Engine ground 3 | engine ground 3 | none |

PRO connector 3 (48-pin, brown): [help: wirings-maxxecu_pinout]

| Row | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A | DIN/VR 4 | DIN/VR 5 | DIN 6 (SWITCH) | DIN 7 (SWITCH) |
| B | WBO2 2 RCAL | WBO2 2 IP | WBO2 2 VS | WBO2 2 COM |
| C | WBO2 2 Shield | +5V SENSOR SUPPLY 2 [(peak 0.5A, max 150mA)] | AIN 5 (0-5V) | GPO 19 (12V) |
| D | AIN 6 (0-5V) | AIN 7 (0-5V) | AIN 8 (0-5V) | GPO 20 (12V) |
| E | GPO 10/WBO2 2 HTR PIN 4 | AIN 9 (0-5V) | AIN 10 (0-5V) | GPO 21 (12V) |
| F | INJ 15 | AIN 11 (0-5V) | AIN 12 (0-5V) | GPO 22 (12V) |
| G | INJ 14 | IGN 11 | IGN 9 | GPO 15 (12V) |
| H | INJ 13 | IGN 12 | IGN 10 | GPO 16 (12V) |
| J | INJ 16 | SENSOR GND | SENSOR GND | GPO 17 (12V) |
| K | INJ 10 | INJ 9 | KEY IN 12V | GPO 18 (12V) |
| L | INJ 11 | GPO 12/MOTOR 1 + | GPO 11/MOTOR 1 - | ENGINE GROUND 2 |
| M | INJ 12 | GPO 13/Motor 2 + | GPO 14/Motor 2 - | 12V ECU 2 |

- Engine ground naming differs: the help calls connector 2 H1 to H3 "engine ground 3" and connector 3 L4 "engine ground 2"; the PDFs name them the other way round (connector 2 "ENGINE GROUND 2", connector 3 L4 "ENGINE GROUND 3"). All go to the same cylinder-head point. [help: wirings-maxxecu_pinout], [pdf: pro p2 p3]
- C2 is a second +5V supply: peak 0.5 A, max 150 mA. K3 "KEY IN 12V" has built-in diodes for the power hold circuit. [help: wirings-maxxecu_pinout, wirings-power_hold_relay]
- Wideband 2: B1 RCAL, B2 IP, B3 VS, B4 COM (VREF), C1 shield, E1 heater minus (also GPO 10). [help: wirings-maxxecu_pinout]

PRO connector 4 (32-pin, black): [help: wirings-maxxecu_pinout]

| Row | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A | CAN 2 H | CAN 2 L | 0-5v out 1 | 0-5v out 2 |
| B | AIN 18 (0-5V) | AIN 17 (0-5V) | AIN 16 (0-5V) | AIN 15 (0-5V) |
| C | AIN 14 (0-5V) | AIN 13 (0-5V) | AIN 19 (temp) | AIN 20 (temp) |
| D | AIN 21 (temp) | AIN 22 (temp) | DIN 8 (switch) | DIN 9 (switch) |
| E | DIN 10 (switch) | DIN 11 (switch) | +5v sensor supply 3 [(peak 0.5A, max 150mA)] | 5-10v sensor supply |
| F | GPO 23-30 flyback | KNOCK 1 [Only available on REV10+ units] | KNOCK 2 [REV10+ units = KNOCK 2, earlier rev = Sensor GND 3] | Sensor GND3 / KNOCK ground [REV10+ units = KNOCK GND, earlier rev = Sensor GND 3] |
| G | GPO 23 | GPO 24 | GPO 25 | GPO 26 |
| H | GPO 27 | GPO 28 | GPO 29 | GPO 30 |

- F1 "GPO 23-30 flyback": if left unconnected, GPO 23 to 30 use the standard internal 30 V flyback (faster solenoid response). Wire F1 to the solenoid +12V supply to get a 12V flyback (slower, for some floating VVT solenoids). [pdf: pro p4]
- CAN 2 on the PRO has no built-in termination resistor; fit about 120 ohm externally. [pdf: pro p4]
- E4 is a 5 to 10 V configurable sensor supply, for sensors that need 8 or 10 V. A3 and A4 are configurable 0 to 5 V outputs. [pdf: pro p4]
- Knock is on connector 4 on REV10 and later PRO only: F2 knock 1, F3 knock 2, F4 knock ground. On earlier PRO F3 and F4 are sensor ground 3. Connecting a knock sensor to F3/F4 on an old unit puts it on sensor ground. [help: wirings-maxxecu_pinout, advanced-built_in_knock_control], [pdf: pro p4]

## 6. GEN2 connector MX1 (SPORT, TRACK, RACE)

Kit 2416, TE key 4-1437290-0. Identical on the three models. The PDF names pin 17 "GP OUT 5 / TACHO (GND)". [help: wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p9, track-gen2 p9, sport-gen2 p9]

| Pin | Function | Pin | Function |
| --- | --- | --- | --- |
| 1 | Ignition 1 | 18 | Digital/VR 2 (PULSE) SIGNAL + |
| 2 | Ignition 2 | 19 | Digital/VR 2 (PULSE) SIGNAL - |
| 3 | Ignition 3 | 20 | Digital/VR 2 (PULSE) POWER SUPPLY |
| 4 | Ignition 4 | 21 | Digital/VR 2 (PULSE) SHIELD |
| 5 | GP out 1 (GND) | 22 | 5V power supply |
| 6 | GP out 2 (GND) | 23 | Digital/VR 3 (PULSE) SIGNAL + |
| 7 | GP out 3 (GND) | 24 | Digital/VR 4 (PULSE) SIGNAL + |
| 8 | GP out 4 (GND) | 25 | 12V supply 1 [Main ECU supply.] |
| 9 | Engine gnd [To engine cylinder head.] | 26 | AIN 1 |
| 10 | Digital/VR 1 (PULSE) SIGNAL + | 27 | AIN 2 |
| 11 | Digital/VR 1 (PULSE) SIGNAL - | 28 | AIN 3 |
| 12 | Digital/VR 1 (PULSE) POWER SUPPLY | 29 | AIN 4 |
| 13 | Digital/VR 1 (PULSE) SHIELD | 30 | AIN 5 |
| 14 | SENSOR GND [Must NOT be connected to engine GND] | 31 | INJECTOR 1 |
| 15 | CAN L | 32 | INJECTOR 2 |
| 16 | CAN H | 33 | INJECTOR 3 |
| 17 | GP out 5 (GND) | 34 | INJECTOR 4 |

- Pin 14 sensor ground must not be connected to engine ground. Pin 9 engine ground goes to the cylinder head. CAN 1 has the built-in 120 ohm resistor (see [hardware.md](hardware.md) section 9). [help: wirings-maxxecu_gen2_pinout]
- Pulse 1 and 2 have a supply pin (12 and 20): selectable off, 5 V or 12 V in MTune (Inputs, Pulse inputs, supply voltage). Pulse 3 and 4 list only a signal plus pin (23 and 24). [help: wirings-maxxecu_gen2_pinout, settings-inputs-pulse]

## 7. GEN2 connector MX2 (SPORT, TRACK, RACE)

Kit 2417 for RACE and TRACK, kit 2557 for SPORT (not sold by TE), TE key 4-1437290-1 (RACE and TRACK). SPORT-only differences are in brackets; RACE and TRACK are identical on MX2. [help: wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p11, track-gen2 p11, sport-gen2 p11]

| Pin | Function | Pin | Function |
| --- | --- | --- | --- |
| 1 | Ignition 5 | 18 | WBO2 sensor 1 RCAL |
| 2 | Ignition 6 | 19 | WBO2 sensor 1 IP |
| 3 | GP out 6 (GND) | 20 | 12V WBO2 sensor 1 H+ |
| 4 | AIN 6 | 21 | WBO2 sensor 1 SHIELD [not used in the REV2 harness] |
| 5 | AIN 7 | 22 | AIN 14 [SPORT: not used] |
| 6 | AIN 8 | 23 | AIN 15 [SPORT: not used] |
| 7 | GP out 13 (H-BRIDGE 1) | 24 | 12V supply 3 [Used for ignition key or to power the internal RTC] |
| 8 | GP out 14 (H-BRIDGE 1) | 25 | 12V supply 2 [Must be wired if 12V driving output exceeds 10A] |
| 9 | Engine gnd [To engine cylinder head.] | 26 | KNOCK1 SHIELD |
| 10 | WBO2 Sensor 1 VS | 27 | KNOCK 1- |
| 11 | WBO2 Sensor 1 COM/VREF | 28 | KNOCK 1+ |
| 12 | GP OUT 7 / WBO2 Sensor 1 H- | 29 | KNOCK 2 SHIELD |
| 13 | AIN 9 | 30 | KNOCK 2- |
| 14 | AIN 10 | 31 | KNOCK 2+ |
| 15 | AIN 11 | 32 | AIN 16 [SPORT: not used] |
| 16 | AIN 12 | 33 | INJECTOR 5 |
| 17 | AIN 13 [SPORT: not used] | 34 | INJECTOR 6 |

- 12V supply 2 (pin 25) must be wired if the 12V driving outputs exceed 10 A in total. Supply 3 (pin 24) is for the ignition key signal or for the internal real-time clock, max 0.5 A. [help: wirings-maxxecu_gen2_pinout]
- Pin 12 is both GPO 7 and the heater minus of wideband 1. [help: wirings-maxxecu_gen2_pinout]
- The SPORT PDF shows pins 17, 22, 23 and 32 as NOT USED, which agrees with the help. [pdf: sport-gen2 p11]

## 8. GEN2 connector MX3 (RACE, TRACK)

Kit 2418 (RACE) or 2525 (TRACK), custom keying. Not on SPORT. On TRACK, pins 21 to 28 are pulse 5, CAN 2 and pulse 6; on RACE the same pins are AIN 17 to 24. [help: wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p13, track-gen2 p13]

| Pin | Function | Pin | Function |
| --- | --- | --- | --- |
| 1 | GP out 15 (H-BRIDGE 2) | 18 | WBO2 sensor 2 RCAL |
| 2 | GP out 16 (H-BRIDGE 2) | 19 | WBO2 sensor 2 IP |
| 3 | Ignition 7 | 20 | 12V WBO2 sensor 2 (H+) |
| 4 | Ignition 8 | 21 | RACE AIN 17 / TRACK Digital/VR 5 (PULSE) SIGNAL + |
| 5 | Ignition 9 [TRACK: not available] | 22 | RACE AIN 18 / TRACK Digital/VR 5 (PULSE) SIGNAL - |
| 6 | Ignition 10 [TRACK: not available] | 23 | RACE AIN 19 / TRACK Digital/VR 5 (PULSE) SHIELD |
| 7 | Ignition 11 [TRACK: not available] | 24 | RACE AIN 20 / TRACK CAN 2 L |
| 8 | Ignition 12 [TRACK: not available] | 25 | RACE AIN 21 / TRACK CAN 2 H |
| 9 | Engine gnd | 26 | RACE AIN 22 / TRACK Digital/VR 6 (PULSE) SIGNAL + |
| 10 | WBO2 sensor 2 VS | 27 | RACE AIN 23 / TRACK Digital/VR 6 (PULSE) SIGNAL - |
| 11 | WBO2 sensor 2 COM/VREF | 28 | RACE AIN 24 / TRACK Digital/VR 6 (PULSE) SHIELD |
| 12 | GP Out 8 (GND) / WBO2 Sensor 2 H- | 29 | INJECTOR 7 |
| 13 | WBO2 sensor 2 SHIELD [TRACK: not available] | 30 | INJECTOR 8 |
| 14 | GP OUT 9 (12V) | 31 | INJECTOR 9 [TRACK: not available] |
| 15 | GP OUT 10 (12V) | 32 | INJECTOR 10 [TRACK: not available] |
| 16 | GP OUT 11 (12V) | 33 | INJECTOR 11 [TRACK: not available] |
| 17 | GP OUT 12 (12V) | 34 | INJECTOR 12 [TRACK: not available] |

- TRACK stops at ignition 8 and injector 8 (pins 5 to 8 and 31 to 34 are not used). [pdf: track-gen2 p13]
- The help marks pin 13 (wideband 2 shield) not available on TRACK, but the TRACK PDF pin list names it. The RACE diagram says the shield is plugged and not used. Treat it as unused. [help: wirings-maxxecu_gen2_pinout], [pdf: track-gen2 p13, race-gen2 p12]
- Pin 12 is GPO 8 and the heater minus of wideband 2. Pins 14 to 17 are 12V sourcing outputs (GPO 9 to 12). [help: wirings-maxxecu_gen2_pinout]

## 9. GEN2 connector MX4 (RACE)

Kit 2419, custom keying. EGT 1 to 8 plus is yellow, minus is red. [help: wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p15]

| Pin | Function | Pin | Function |
| --- | --- | --- | --- |
| 1 | Digital/VR 5 (PULSE) SHIELD | 18 | EGT 1 - (red) |
| 2 | Digital/VR 5 (PULSE) SIGNAL - | 19 | EGT 2 - (red) |
| 3 | Digital/VR 5 (PULSE) SIGNAL + | 20 | EGT 3 - (red) |
| 4 | Digital/VR 6 (PULSE) SHIELD | 21 | EGT 4 - (red) |
| 5 | Digital/VR 6 (PULSE) SIGNAL - | 22 | EGT 5 - (red) |
| 6 | Digital/VR 6 (PULSE) SIGNAL + | 23 | EGT 6 - (red) |
| 7 | Digital/VR 7 (PULSE) SHIELD | 24 | EGT 7 - (red) |
| 8 | Digital/VR 7 (PULSE) SIGNAL - | 25 | EGT 8 - (red) |
| 9 | Digital/VR 7 (PULSE) SIGNAL + | 26 | Digital/VR 8 (PULSE) SHIELD |
| 10 | EGT 1 + (yellow) | 27 | Digital/VR 8 (PULSE) SIGNAL - |
| 11 | EGT 2 + (yellow) | 28 | Digital/VR 8 (PULSE) SIGNAL + |
| 12 | EGT 3 + (yellow) | 29 | CAN 2 L |
| 13 | EGT 4 + (yellow) | 30 | CAN 2 H |
| 14 | EGT 5 + (yellow) | 31 | INJECTOR 13 |
| 15 | EGT 6 + (yellow) | 32 | INJECTOR 14 |
| 16 | EGT 7 + (yellow) | 33 | INJECTOR 15 |
| 17 | EGT 8 + (yellow) | 34 | INJECTOR 16 |

- CAN 2 on GEN2 RACE has a selectable built-in 120 ohm termination. [pdf: race-gen2 p15]
- Pulse 5 to 8 on RACE have signal plus, minus and shield only (no supply pin). On TRACK pulse 5 and 6 are on MX3 and there is no MX4. [help: wirings-maxxecu_gen2_pinout]

## 10. Output pins by class and limit

Pin classes by output number. The numbers are the ones MTune uses in Outputs, Output config. Limits are the vendor figures; where the vendor sources differ, both are shown and the lower one is the safe design number. [help: wirings-gpo, wirings-maxxecu_gen2_pinout]

| Class | GEN1 | GEN2 |
| --- | --- | --- |
| GPO low side (GND), general | GPO 1 to 7, 9, 10: 2 A (help), 1.5 A (PDF diagrams) | GP out 1 to 8: 3 A continuous, flyback 30 V |
| GPO low side, GPO 8 | 5 A, 660 ohm pull-up to 5 V or 12 V | none; GP out 5 is marked TACHO, no pull-up stated |
| GPO low side, PRO 23 to 30 | 1.5 A, flyback 30 V (12 V if F1 wired) | none |
| Switched +12V GPO | GPO 15 to 22: 4 A (help), 2 A (RACE PDF, GPO 15 and 16), 1.5 A (PRO PDF); use 1.5 A | GP out 9 to 12: 5 A continuous |
| H-bridge (motor) | GPO 11 to 14: 2 A continuous, 5 A peak | GP out 13 to 16: 7.5 or 15 A peak (selectable), 5 A or 10 A continuous (sources differ) |
| Injector, saturated | MINI, STREET: high impedance only | none |
| Injector, peak and hold | SPORT, V1, RACE, PRO: see [hardware.md](hardware.md) section 4 | 10 A peak, 5 A continuous |
| Ignition | +5V through 100 ohm, about 50 mA; never a ground output | 5 or 12 V push-pull about 100 mA, or switch to ground about 1 A |

[help: wirings-gpo, wirings-ignition_outputs, wirings-injector_outputs, wirings-maxxecu_gen2_pinout], [pdf: race p1 p2, race-gen2 p6]

Total current. GEN2: 30 A in total across the +12V supply pins when all are used; ground pins 45 A in total in the help but 30 A in the SPORT PDF (SPORT has two engine-ground pins, MX1 and MX2 pin 9; TRACK and RACE three), probably 15 A per pin [inferred]; per supply pin 15 A on 12V 1 and 12V 2, 0.5 A on 12V 3; per ground pin 15 A. If the 12V driving outputs exceed 10 A in total, both 12V 1 and 12V 2 must be wired and the total is capped at 30 A. [help: wirings-maxxecu_gen2_pinout]

## 11. Other connectors: lambda, CAN module, plug-in extras

- Bosch LSU connector, seen from the cable side. LSU 4.2 (help, GEN1 PDFs, plug-in and CAN module pages): 1 VS, 2 RCAL, 3 +12V (H plus), 4 H minus, 5 VREF, 6 IP. LSU 4.9 (all sources agree): 1 IP, 2 VREF, 3 H minus, 4 +12V (H plus), 5 RCAL, 6 VS. LSU 5.2 (GEN2 only) uses the 4.9 order. With the help's 4.2 heater pins the 4.2 order is exactly the 4.9 order reversed; with the GEN2 PDF's heater pins it is reversed except for the heater pair. [help: wirings-lambda_sensors], [pdf: race-gen2 p10]
- Conflict on the LSU 4.2 heater pair: the three GEN2 PDFs (drawing and table) list pin 3 as heater minus and pin 4 as heater plus. The help GEN1 page, the four GEN1 PDF drawings (pin 3 "12V LAMBDA", pin 4 "WBO2 HTR", cable colours pin 3 red, pin 4 green), the CAN module page and the plug-in pages list pin 3 as +12V and pin 4 as heater minus. VS, RCAL, VREF and IP agree everywhere. Cable colours cannot settle it: the GEN2 drawing has none, and the CAN module page says its heater colours (yellow and green) may be mixed and the heater is not polarity sensitive. Four source groups against the GEN2 PDFs, and the help order makes 4.2 the exact mirror of 4.9, which favours the help; treat it as open. Practical rule: the heater is a resistor, so swapping plus and minus changes nothing; what matters is that pins 3 and 4 go to the two heater leads and not to a signal lead. If you crimp the connector yourself, check with a meter that pins 3 and 4 of the sensor plug read a low resistance (a few ohm, no polarity) and open to the other four, then wire both to the ECU heater plus and heater minus pins. Use the prewired connector where one is supplied. [pdf: race-gen2 p10, track-gen2 p10, sport-gen2 p10, race p1, pro p1, pro p3, sport p1, street p1], [help: wirings-lambda_sensors, wirings-wbo_can_module, wirings-connector_pinouts-maxxecu_plugin_lambdacable_internal]
- The quick start warns that the sensor type must be selected in MTune before the sensor is connected, or the sensor will be damaged, and that a sensor is never connected or disconnected with power on. [pdf: quickstart p7]
- CAN wideband module, 4-pin Superseal: 1 +12V, 2 CAN H, 3 CAN L, 4 engine ground. Converting the LSU 4.2 pre-wired module to an LSU 4.9: module wire colours white (VS) to LSU 4.9 pin 6, brown (RCAL) to 5, yellow or green (heater) to 4 and 3, grey (VREF) to 2, pink (IP) to 1. Set the sensor type to 4.9 and write it to the module while the sensor is not connected, power the module off, then connect the sensor. [help: wirings-wbo_can_module]
- Plug-in ECU extras (GEN1 GT150 and GEN2 harnesses): 4-pin OBD connector A CAN H (grey), B CAN L (pink), C +12V, D engine ground; 3-pin Superseal analog input 4: 1 sensor ground, 2 AIN 4, 3 +5V; 8-pin DTM external wideband: 1 VREF, 2 VS, 3 shield (not always used), 4 IP, 5 RCAL, 7 +12V, 8 heater minus; 16-pin GT150 internal LSU 4.2 uses the LSU 4.2 order above. The GEN2 BMW M54 plug-in has a 12-pin extra DT connector, an 8-pin lambda connector and 4-pin and 2-pin Superseal connectors. The extra-pin tables differ per plug-in; read the page for the product. [help: wirings-connector_pinouts-maxxecu_plugin_4pin_odbii_connector, wirings-connector_pinouts-maxxecu_plugin_superseal_3_pin_ain4, wirings-connector_pinouts-maxxecu_plugin_dtm8_external_wbo, wirings-plugin_gen2-bmw_m54_ms43]
- Expansion module (34-pin, kit 2416, same key as MX1) and PDM20 connectors: see [pdm.md](pdm.md).

## 12. Checks made and conflicts between sources

- Method: each table was generated from the vendor help table, then compared with the position labels in the RACE, STREET, SPORT, PRO and MINI wiring PDFs and with the pin lists in the GEN2 RACE, TRACK and SPORT PDFs (all four connectors), the PDM20 and expansion module PDFs. A later audit re-checked more than 400 pin positions against rendered PDF drawings (all GEN2 connectors, every labelled GEN1 position including RACE connector 2 and PRO connectors 2 to 4, MINI, STREET, SPORT, PDM20, expansion module). No position disagreed; only names differ (WBO2 versus LAMBDA, engine ground 2 versus 3, motor 2 sign). [help: wirings-maxxecu_pinout, wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p9-15, track-gen2 p9-13, sport-gen2 p9-11, race p1 p2, pro p1-p4, mini p1, street p1, sport p1]
- GEN1 pins that the PDFs label only by colour or text and not by position: CAN H/L on the 48-pin (grey and pink wires; agrees with the help). The E-throttle and EGT pins are given by position in the RACE and PRO PDFs.
- GEN2 PDF REV2 harness for RACE and TRACK dates 2026-06-19; the help page is for MTune 1.162.1. Both agree on pins. [pdf: race-gen2 p1]
- The help GEN1 GPO table gives 2 A on GPO 1 to 7, 9 and 10 while the diagrams say 1.5 A. See [hardware.md](hardware.md) section 14.

## 13. Throttle body and pedal connectors

Pin-outs from the help (M = motor, GND = sensor ground, T1 = position 1 main, T2 = position 2 backup; the motor sign is the help's, confirm direction by test). [help: wirings-e-throttle_bodies, wirings-e_pedals]

| Body | 1 | 2 | 3 | 4 | 5 | 6 |
| --- | --- | --- | --- | --- | --- | --- |
| Bosch 0 280 750 474 | M- | GND | +5V | M+ | T2 | T1 |
| Audi S3/A4 0280 750 009, RS6 077133062 | T1 | GND | M- | T2 | M+ | +5V |
| Chrysler 80 mm 53032801AC | T1 | GND | M+ | T2 | M- | +5V |
| Ford Barra FG/FGX 8R29-9F991-AA | M- | M+ | T2 | GND | +5V | T1 |
| Ford Coyote 5.0 (2011-14) | M+ | M- | T1 | GND | +5V | T2 |
| GM 12678223 (SENT) | M+ | M- | DIN 1 (SENT) | GND | +5V | none |
| Mitsubishi EVO X | M+ | M- | GND | T1 | +5V | T2 |
| Subaru Impreza V1 08-14 | M+ | M- | T2 | +5V | GND | T1 |
| VDO 408-242-002-008Z (BMW) | T1 | +5V | M+ | T2 | M- | GND |
| Volvo V70 08/09 0280 750 156 / 473 | M- | GND | +5V | M+ | T2 | T1 |
| Corvette LS2 90 mm 12570790 (A to F) | M- | M+ | GND | T1 | +5V | T2 |

Pedals: AIC 52522: 1 +5V, 2 GND, 3 +5V, 4 T1, 5 GND, 6 T2. Corvette C6: A GND, B GND, C T2, D +5V, E +5V, F T1. Hella 6PV010946-141: 1 GND(1), 2 +5V(2), 3 T2, 4 GND(2), 5 +5V(1), 6 T1. Volvo V70 pedal: 1 +5V, 2 analog out (AIN), 3 GND, 4 engine ground (chassis), 5 PWM out (DIN), 6 +12 V. [help: wirings-e_pedals]

## Flaws to look for

- A MINI from the first batch (early 2019), or a harness built from its wrong drawing, with CAN H and CAN L swapped. If the bus is dead on a MINI of that age, swap E3 and E4 before blaming the bus.
- Sensor ground tied to engine ground or chassis. Pin 14 on MX1, B3/B4/D4 on MINI, H1 on the 48-pin: these are sensor ground and are not a power return.
- A load wired to a pin that exists on one model only (GPO 4 to 7, IGN 7 and 8, INJ 7 and 8 on STREET). The pin position is a different function on SPORT. A tune or harness copied between the two models drives the wrong thing.
- GEN2 MX3 pins 21 to 28 are pulse and CAN 2 on TRACK but AIN 17 to 24 on RACE. A TRACK harness plugged into a RACE does not give CAN 2 on pins 24 and 25; there it is on MX4 pins 29 and 30.
- PRO connector 4 F3/F4 on a REV9 unit are sensor ground. A knock sensor wired as on a REV10 harness is shorted to sensor ground.
- An LSU 4.9 or 5.2 plugged onto a harness wired for the 4.2 (or the reverse): the pin orders differ and the sensor type setting must match the sensor.
