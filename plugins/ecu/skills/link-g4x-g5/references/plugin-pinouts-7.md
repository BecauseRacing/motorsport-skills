# Link G4X and G5: plug-in ECU pinouts 7 (Toyota)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section of your ECU):

- 1. AltezzaLink (Toyota Altezza SXE10)
- 2. MR2Link V1 (Toyota MR2 revision 1, Celica ST185)
- 3. MR2Link V2-3 (Toyota MR2 revision 2-3, Celica ST205)
- 4. JZX90 (Toyota)
- 5. JZX100 (Toyota)
- 6. FZJ100Link (Toyota Land Cruiser 1FZ-FE)
- 7. SupraLink (Toyota Supra MK4)

How to read the tables, shared rules, conflicts and channels with special hardware:
[plugin-pinouts.md](plugin-pinouts.md). Jumpers and installation: [plugins-2.md](plugins-2.md), sensors and throttle
conversion: [plugins-setup-2.md](plugins-setup-2.md), faults per vehicle: [plugin-issues.md](plugin-issues.md).

## 1. AltezzaLink (Toyota Altezza SXE10)

G4X. Source of the pin data: [help: toyota_altezza_sxe10_pinout] [img: hmfile_hash_176b39db.png]. Plugs P (31), O
(24), Q (28) and N (22), numbered from right to left.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| P1 | Inj 1 | Injection | P2 | Inj 2 | Injection |
| P3 | Inj 3 | Injection | P4 | Inj 4 | Injection |
| P5 | Aux 5 | Variable Intake Control (ACIS) (Some models) | P7 | Aux 6 | Evaporator purge |
| P10 | Ign 1 | Ignition | P11 | Ign 2 | Ignition |
| P12 | Ign 3 | Ignition | P13 | Ign 4 | Ignition |
| P15 | DI 1 | Power Steering Switch | P16 | An Temp 2 | IAT (in Air Flow Meter) |
| P17 | An Temp 1 | ECT | P19 | Aux 10 | E-throttle motor - |
| P22 | DI 5 | Alternator Input | P27 | Knock 1 | Knock |
| P28 | An Volt 1 | Narrow band O2 sensor | P29 | Aux 9 | E-throttle motor + |
| P30 | Aux 7 | E-throttle clutch | O3 | Inj 5 (Aux) | O2 sensor heater |
| O4 | Aux 1 | VVT solenoid - Inlet | O6 | Aux 2 | VVT solenoid - Exhaust |
| O8 | DI 8 | AC compressor sensor | O14 | DI 2 | VVT position sensor - Exhaust |
| O15 | Trig 2 | Trig 2 (Intake) | O16 | Trig 1 | Trig 1 (Crank) |
| O19 | An Volt 2 | APS (Sub) | O20 | An Volt 3 | APS (Main) |
| O21 | An Volt 4 | Air Flow Meter | O22 | An Volt 5 | TPS (Sub) |
| O23 | An Volt 6 | TPS (Main) | Q1 | Ign 7 (Aux) | AC Clutch |
| Q10 | An Volt 7 | NB O2 sensor #2 (some models) | Q11 | Inj 6 (Aux) | O2 sensor #2 heater (some models) |
| Q14 | An Temp 3 | Ambient Air Temp | Q19 | DI 3 | Vehicle Speed input |
| Q26 | Aux 3 | Tacho Output | Q27 | DI 6 | Brake pedal switch |
| Q28 | DI 4 | Start signal | N3 | Ign 5 (Aux) | Fuel pump relay |
| N4 | Ign 6 (Aux) | Engine fan relay | N5 | BEAN Output | Controlled by CAN2 |
| N6 | DI 7 | AC pressure switch | N7 | Aux 11 | Check Engine light |
| N10 | Ignition Switch | Controls Main EFI Relay (N22) | N11 | An Volt 10 | |
| N12 | BEAN Output | Controlled by CAN2 | N22 | Main EFI Relay | Controlled by Ignition Switch (N10) |

- **Supplies**: +14V Out - EThrottle Clutch +ve: P 20; +5V Out: O 2; +14V Out - VVT solenoid - Inlet: O 5; +14V
  Out - VVT solenoid - Exhaust: O 7; +14V - ECU Power: N 8, 16.
- **Grounds**: Ground: P 8, 21, 31; O 17; N 15; Ground (Shield): P 9; Ground (AFM): O 1; Ground (Signal): O 18;
  Ground (Trig 1): O 24.
- **nc with a named factory wire**: P6 +12V constant; N1 +12v constant.
- **nc**: P 14, 18, 23-26; O 9-13; Q 2-9, 12, 13, 15-18, 20-25; N 2, 9, 13, 14, 17-21.
- **On board**: On Board MAP: An Volt 11 (MAP).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 10; 4 = DI 9; 5 = An Volt 9; 6 = An Volt 8;
  7 = An Temp 4; 8 = Aux 8.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors
  [help: toyota_altezza_sxe10_pinout].
- **Conflict**: the pinout has the on-board MAP sensor on `An Volt 11` and the main APS on `An Volt 3`
  [help: toyota_altezza_sxe10_pinout]; the MAP sensor page says the internal sensor is on `An Volt 3`
  [help: toyota_altezza_sxe10_map]. `An Volt 11` is the likely one [assumed]. Test and calibration:
  [plugins-setup-2.md](plugins-setup-2.md) section 9.
- `Aux 7` is the throttle clutch in the pinout (P30) and "the E-Throttle Relay" on the throttle page
  [help: toyota_altezza_sxe10_pinout] [help: toyota_altezza_sxe10_e-throttle].
- The two BEAN outputs (N5 and N12) are driven through CAN 2, not through an auxiliary output
  [help: toyota_altezza_sxe10_pinout].
- The IAT page puts the AFM temperature on "pin A16" [help: toyota_altezza_sxe10_iat]; in the pinout it is P16.

## 2. MR2Link V1 (Toyota MR2 revision 1, Celica ST185)

G4X. Source of the pin data: [help: toyota_mr2_rev1_celica_pinout] [img: hmfile_hash_ae78068a.png]. Plugs 1-26
(B), 31-46 (C) and 51-72 (A).

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 2 (B12) | Inj 1 | Injection | 3 (B11) | Inj 2 | Injection |
| 5 (B9) | Aux 1 | ISC Open | 6 (B8) | Inj 6 (Aux) | Oxy Heater |
| 8 (B6) | Aux 3 | Wastegate Solenoid | 13 (B1) | Trig 1 | Trig 1 (NE) |
| 15 (B25) | Inj 3 | Injection | 16 (B24) | Inj 4 | Injection |
| 17 (B23) | Inj 5 (Aux) | EGR | 18 (B22) | Aux 2 | ISC Close |
| 20 (B20) | Ign 1 | Ignition | 22 (B18) | Aux 5 | TVIS |
| 23 (B17) | Aux 7 | Fuel Pump Relay | 25 (B15) | Trig 2 | Trig 2 (G1) |
| 33 (C6) | An Volt 1 | Oxy Signal | 34 (C5) | Knock 1 | Knock |
| 35 (C4) | An Temp 1 | ECT | 36 (C3) | An Temp 2 | AFM IAT (ambient temp) |
| 37 (C2) | An Volt 4 | AFM | 42 (C13) | An Volt 3 | MAP (Factory Sensor) |
| 44 (C11) | An Volt 2 | TPS Signal | 45 (C10) | An Temp 3 | Spare |
| 51 (A11) | DI 1 | Start Signal | 52 (A10) | DI 2 | A/C Request |
| 53 (A9) | DI 3 | Vehicle Speed | 56 (A6) | Aux 4 | Fuel Pump Speed |
| 57 (A5) | Aux 8 | CE Light | 63 (A21) | Aux 6 | |

- **Supplies**: +5V Out: 38; +14V - ECU Power: 71, 72.
- **Grounds**: Ground: 1, 14; Ground (Signal): 26, 46; Ground (G-): 39.
- **nc with a named factory wire**: 61 (A1) +12V constant.
- **nc**: 4, 7, 9-12, 19, 21, 24, 31, 32, 40, 41, 43, 54, 55, 58-60, 62, 64-70.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = DI 4; 6 = An Volt 4;
  7 = An Volt 5; 8 = An Volt 6.
- **Ignition expansion plug (4 pins)**: 1 = Ign 1; 2 = Ign 2; 3 = Ign 3; 4 = Ign 4.
- **One channel on several pins**: Ign 1 = 20, Ignition connector 1; An Volt 4 = 37, Expansion 6.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors
  [help: toyota_mr2_rev1_celica_pinout].
- On the MR2 the A/C request signal comes from the A/C clutch, not from the push button
  [help: toyota_mr2_rev1_celica_pinout].
- Some ST185, such as the ST185RC (Carlos Sainz), have the MR2Link V2-3 pinout and need that ECU
  [help: toyotast185compatibility].
- `An Volt 4` is the AFM on pin 37 and also Expansion 6: use the expansion pin only with the AFM disconnected
  [assumed].
- Idle valve: the pinout has `Aux 1` = open and `Aux 2` = close [help: toyota_mr2_rev1_celica_pinout]; the
  throttle page names them the other way round [help: toyota_mr2_rev1_celica_e-throttle].
- `Ign 1` is on pin 20 and on pin 1 of the ignition expansion plug. The plug serves a wasted or direct spark
  upgrade [help: toyota_mr2_rev1_and_celica_st1_ignition] [img: hmfile_hash_b2d6f0b2.png].

## 3. MR2Link V2-3 (Toyota MR2 revision 2-3, Celica ST205)

G4X. Source of the pin data: [help: toyota_mr2_celica_pinout] [img: hmfile_hash_43a7eddd.png]. Plugs 1-26 (B),
31-46 (C) and 51-72 (A).

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 2 (B12) | Inj 1 | Injection | 3 (B11) | Inj 2 | Injection |
| 4 (B10) | Aux 2 | ISC Open | 5 (B9) | Aux 1 | ISC Close |
| 6 (B8) | Inj 6 (Aux) | Oxy Heater | 7 (B7) | Ign 2 (Aux) | Purge 1 |
| 8 (B6) | Ign 3 (Aux) | EGR | 10 (B4) | Trig 1 | Trig 1 (NE) |
| 12 (B2) | Aux 3 | Wastegate Solenoid | 13 (B1) | Aux 8 | Purge 2 or TVIS Solenoid |
| 15 (B25) | Inj 3 | Injection | 16 (B24) | Inj 4 | Injection |
| 17 (B23) | Ign 4 (Aux) | VISC Solenoid | 18 (B22) | Inj 5 (Aux) | Intercooler Spray Pump |
| 20 (B20) | Ign 1 | Ignition | 22 (B18) | Trig 2 | Trig 2 (G1) |
| 33 (C6) | An Volt 1 | Oxy Signal | 34 (C5) | An Volt 4 | MAP - MR2 (Factory Sensor) |
| 35 (C4) | An Temp 1 | ECT | 36 (C3) | An Temp 2 | IAT (Some models, ambient temp) |
| 37 (C2) | An Volt 3 | MAP - Celica (Factory Sensor) | 39 (C16) | Aux 4 | Fuel Pump Speed |
| 42 (C13) | Knock 1 | Knock | 44 (C11) | An Volt 2 | TPS Signal |
| 45 (C10) | An Temp 3 | IAT (Some Models) | 51 (A11) | DI 1 | Start Signal |
| 52 (A10) | DI 2 | A/C Request | 53 (A9) | DI 3 | Vehicle Speed |
| 57 (A5) | Aux 5 | CE Light | 63 (A21) | Aux 6 | AC Output |
| 70 (A14) | Aux 7 | Fuel Pump Relay | | | |

- **Supplies**: +5V Out: 38; +14V - ECU Power: 71, 72.
- **Grounds**: Ground: 1, 14; Ground (G-): 23; Ground (Signal): 26, 46.
- **nc with a named factory wire**: 61 (A1) +12V constant.
- **nc**: 9, 11, 19, 21, 24, 25, 31, 32, 40, 41, 43, 54-56, 58-60, 62, 64-69.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = DI 4; 6 = An Volt 7;
  7 = An Volt 5; 8 = An Volt 6; 9 = Ign 5 (Aux); 10 = Ign 6 (Aux); 11 = Ign 7 (Aux); 12 = Ign 8 (Aux); 13 = DI 9;
  14 = DI 10; 15 = An Volt 8; 16 = An Volt 9.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: toyota_mr2_celica_pinout].
- The factory MAP sensor is on `An Volt 4` in the MR2 and on `An Volt 3` in the Celica
  [help: toyota_mr2_celica_pinout]. A map from the other car reads no pressure [assumed].
- On the MR2 the A/C request signal comes from the A/C clutch, not from the push button
  [help: toyota_mr2_celica_pinout].
- Idle valve: `Aux 2` opens and `Aux 1` closes. On the V1 ECU it is the other way round
  [help: toyota_mr2_celica_pinout] [help: toyota_mr2_rev1_celica_pinout].
- `An Temp 3` is the manifold IAT on some cars; the sensor on `An Temp 2` sits in the air box
  [help: toyota_mr2_rev2-3_celica_st205_iat].

## 4. JZX90 (Toyota)

G4X. Source of the pin data: [help: jzx90_pinout] [img: jzx90_header.png]. Plugs 1-34, 35-56, 57-72 and 73-100.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 1 | Injection | 2 | Inj 2 | Injection |
| 3 | Inj 3 | Injection | 4 | Aux 1 | Purge |
| 6 | Knock 1 | Knock | 7 | Knock 2 | Knock |
| 8 | Inj 7 (Aux) | NB O2 Heater | 11 | Ign 2 | Ignition |
| 12 | Ign 3 | Ignition | 14 | DI 1 | Start Switch |
| 17 | Ign 4 | Ignition | 19 | Ign 1 | Ignition |
| 20 | Aux 5 | ISC Stepper | 21 | Aux 6 | ISC Stepper |
| 22 | Aux 7 | ISC Stepper | 23 | Aux 8 | ISC Stepper |
| 31 | Ign 5 | Ignition | 32 | Ign 6 | Ignition |
| 36 | Trig 1 | Trig 1 | 42 | Trig 2 | Trig 2 |
| 44 | An Volt 1 via jumper | Factory MAP Sensor | 45 | An Volt 2 | TPS |
| 47 | DI 2 | Another CAM Sensor | 49 | An Temp 2 | IAT |
| 50 | An Volt 3 | NB O2 Sensor | 51 | VTA2 | Buffered copy sent out pin 64 |
| 54 | An Temp 1 | ECT | 57 | Aux 2 | FP Speed (PWM) |
| 58 | Aux 3 | CE Light | 59 | Main Relay Output | Pull high to activate |
| 60 | Trig 1 | Trig 1 Output | 61 | Buffered Copy of An Volt 2 | |
| 62 | DI 4 | Timing Retard Request | 64 | Buffered Copy of VTA2 (Pin 51) | |
| 76 | Ign 7 | AC Clutch | 82 | DI 3 | Gearbox Speed |
| 85 | DI 5 | Ignition Switch (Controls Main Relay Output) | 87 | DI 6 | AC Request |

- **Supplies**: +5V Out: 40; +12V Hot feed - Used for Hold Power and Flywheeling: 93; +14V - ECU Power: 99, 100.
- **Grounds**: Ground (Signal): 27, 28; Ground: 33, 52, 68; Ground (Triggers): 35, 41, 46.
- **nc**: 5, 9, 10, 13, 15, 16, 18, 24-26, 29, 30, 34, 37-39, 43, 48, 53, 55, 56, 63, 65-67, 69-75, 77-81, 83,
  84, 86, 88-92, 94-98.
- **On board**: Main Relay Control: Inj 8 (ECU Hold Power); On Board MAP: An Volt 1 via jumper (MAP); E-Throttle
  Relay: Aux 16 (Only needed if converting to E-Throttle).
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 4; 4 = An Volt 5; 5 = An Volt 6;
  6 = An Volt 7; 7 = Aux 10; 8 = Aux 9.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = Inj 4; 4 = Inj 5; 5 = Inj 6; 6 = Aux 4;
  7 = An Temp 4; 8 = An Temp 3; 9 = Ground (Signal); 10 = +5V Out; 11 = DI 7; 12 = DI 8; 13 = DI 9;
  14 = An Volt 8; 15 = An Volt 9; 16 = An Volt 10.
- **One channel on several pins**: Trig 1 = 36, 60; An Volt 1 = 44, On Board MAP.

Notes:
- `Inj 8` has hardware for the main relay that makes it a high side output. It cannot drive an injector
  [help: jzx90_pinout].
- The main header has three injector outputs; `Inj 4`-`Inj 6` are on expansion pins 3-5. Sequential injection
  needs new wires from there [help: jzx90_loom_modifcations].
- A jumper connects `An Volt 1` to the on-board MAP sensor or to the factory sensor on pin 44
  [help: jzx90_jumper]. That page calls the sensor 7 bar; older boards have 4 bar [help: jzx90_map].
- Pins 61 and 64 are buffered copies of `An Volt 2` and VTA2; pin 60 repeats Trigger 1 for other controllers
  [help: jzx90_pinout].
- On bottom boards V1.5 or earlier an offset from the traction ECU on pin 60 can give no or erratic RPM when hot.
  Disconnect the wire on pin 60 [help: jzx90_issues].
- V1.4 and earlier have two idle stepper wires reversed: swap the pins of `Aux 6` and `Aux 7`
  [help: jzx90_issues].
- Soarer: the ECU does not fit its case [help: jzx90_issues].
- Throttle conversion: `Aux 16` is the E-throttle relay [help: jzx90_ethrottle].

## 5. JZX100 (Toyota)

G4X. Source of the pin data: [help: jzx100_pinout] [img: jzx100header.png]. Plugs C88 (1-34), C84 (35-56), C85
(57-72) and C86 (73-100). Pin 3 is printed as "C88" without its number; the pattern gives C88 8 [assumed].

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 (C88 10) | Inj 1 | Injection | 2 (C88 9) | Inj 2 | Injection |
| 3 (C88) | Inj 3 | Injection | 4 (C88 7) | Inj 4 | Injection |
| 5 (C88 6) | Inj 5 | Injection | 6 (C88 5) | Inj 6 | Injection |
| 12 (C88 15) | Aux 1 | VVT solenoid - Inlet | 14 (C88 13) | DI 9 | Starter Signal (Manual) |
| 17 (C88 26) | EVG | +5V or Gnd (Jumper) | 19 (C88 24) | Ign 1 | Ignition |
| 20 (C88 23) | Aux 5 | ISC Stepper | 21 (C88 22) | Aux 7 | ISC Stepper |
| 22 (C88 21) | Aux 6 | ISC Stepper | 23 (C88 20) | Aux 8 | ISC Stepper |
| 29 (C88 32) | Ign 4 (Aux) (also on expansion) | Spare | 31 (C88 30) | Knock 1 | Knock |
| 32 (C88 29) | Knock 2 | Knock | 36 (C84 5) | Trig 1 | Trig 1 (NE+) |
| 39 (C84 2) | Ign 6 (Aux) (also on expansion) | Spare | 41 (C84 11) | Ign 5 (Aux) (also on expansion) | Spare |
| 42 (C84 10) | Trig 2 | Trig 2 (VVT) | 44 (C84 8) | An Volt 6 | MAF Signal |
| 45 (C84 7) | An Volt 3 | TPS (Main) | 46 (C84 17) | Ign 2 | Ignition |
| 47 (C84 16) | Ign 3 | Ignition | 53 (C84 21) | An Temp 3 | MAF IAT |
| 54 (C84 20) | An Temp 1 | ECT | 57 (C85 4) | Aux 14 | Fuel Pump Speed |
| 58 (C85 3) | Ign 8 | CE Light | 59 (C85 2) | Aux 16 (Main Relay) | ECU Hold Power |
| 65 (C85 10) | Aux 11 | Fuel Pump | 70 (C85 14) | Inj 7 (Aux) | Air Bypass Valve (ABV) |
| 71 (C85 13) | Aux 2 | Purge | 76 (C86 5) | Aux 3 | AC Clutch |
| 82 (C86 12) | DI 7 | Vehicle Speed (From Dash) | 85 (C86 9) | DI 5 | Ignition Switch |
| 87 (C86 20) | DI 6 | AC Request | 96 (C86 26) | THWO | Controlled by CAN 2 |

- **Supplies**: +14V Out (VVT) - VVT Solenoid - Inlet: 11; +5V Out: 40; +14V (Main Relay) - ECU Power: 100.
- **Grounds**: Ground: 18, 27, 28, 52; Ground (NE-): 35.
- **nc with a named factory wire**: 13 (C88 14) Starter Signal (Auto); 93 (C86 14) +12V constant; 99 (C86 23)
  +14V Main Relay.
- **nc**: 7-10, 15, 16, 24-26, 30, 33, 34, 37, 38, 43, 48-51, 55, 56, 60-64, 66-69, 72-75, 77-81, 83, 84, 86,
  88-92, 94, 95, 97, 98.
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 10; 4 = An Volt 9; 5 = An Volt 8;
  6 = An Volt 7; 7 = Aux 10; 8 = Aux 9.
- **Expansion connector**: 1 = Ground (Signal); 2 = An Volt 4; 3 = An Temp 2; 4 = +5V Out; 5 = An Volt 5;
  6 = DI 3; 7 = DI 4; 8 = Inj 8 (Aux); 9 = An Temp 4; 10 = DI 1; 11 = DI 2; 12 = Ign 4 (Aux); 13 = Ign 5 (Aux);
  14 = Ign 6 (Aux); 15 = An Volt 1; 16 = An Volt 2.
- **One channel on several pins**: Ign 4 = 29, Expansion 12; Ign 6 = 39, Expansion 14; Ign 5 = 41, Expansion 13.

Notes:
- `Ign 4`-`Ign 6` are on the main header and on the expansion connector: use one place [help: jzx100_pinout].
- The pinout page lists neither the internal MAP sensor nor a throttle relay [help: jzx100_pinout]. The MAP page
  puts the sensor on `An Volt 11` [help: jzx100_map_sensor]; the throttle page makes `Aux 15` the
  `E-Throttle Relay` [help: jzx100_e-throttle].
- Pin 17 (EVG) is ground or +5 V by jumper; ground is the default. With 5 V a MAP sensor can use the MAF plug:
  signal on `An Volt 6`, IAT on `An Temp 3` [help: jzx100_board_switches].
- `Inj 7` (air bypass valve) can drive a boost solenoid when the valve is removed
  [help: jzx100_loom_modifications].
- Pin 96 (THWO) is controlled through CAN 2 [help: jzx100_pinout].
- Toyota 5-wire MAF plugs come in two layouts [help: jzx100_pinout] [img: hmfile_hash_6491ae1d.jpg]. **Early**
  (JZS161 2JZ-GE before 07/2000, JZS161 2JZ-GTE, JZA80 2JZ-GTE VVTi): 1 THA, 2 E2, 3 EVG, 4 +B, 5 VG. **Late**
  (JZS161 2JZ-GE after 07/2000, JZS171 1JZ-GTE): 1 +B, 2 EVG, 3 VG, 4 THA, 5 E2. The air temperature element
  reads about 2.21-2.69 kOhm at 20 C between pins 1 and 2 (early) or 4 and 5 (late).

## 6. FZJ100Link (Toyota Land Cruiser 1FZ-FE)

G4X. Source of the pin data: [help: fzj100_pinout] [img: hmfile_hash_f92853e7.png]. Plugs 1-26 (B), 31-46 (A) and
51-72 (C).

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 2 (B12) | Inj 1 | Injection | 3 (B11) | Inj 2 | Injection |
| 4 (B10) | Aux 1 | ISC Valve | 5 (B9) | DI 5 | Low Range Switch |
| 6 (B8) | Aux 2 | Tacho | 7 (B7) | Ign 1 | Ignition |
| 8 (B6) | Aux 4 (3 Plug) / Ign 2 (4 Plug) | Idle out / Ignition | 9 (B5) | Trig 2 (3 Plug) / Ign 3 (4 Plug) | Trig 2 / Ignition |
| 10 (B4) | Trig 1 (3 Plug) / - (4 Plug) | Trig 1 / - | 12 (B2) | Inj 5 | Injection |
| 13 (B1) | Aux 8 | Spare | 15 (B25) | Inj 3 | Injection |
| 16 (B24) | Inj 4 | Injection | 18 (B22) | Ign 5 (Aux) | Spare |
| 19 (B21) | Ign 6 (Aux) | Spare | 20 (B20) | Ign 1 | Ignition |
| 21 (B19) | Ign 2 (3 Plug) / Trig 2 (4 Plug) | Ignition / Trig 2 | 22 (B18) | Ign 3 (3 Plug) / Trig 1 (4 Plug) | Ignition / Trig 1 |
| 24 (B16) | Ign 4 (Aux) | Spare | 25 (B15) | Inj 6 | Injection |
| 32 (A7) | An Volt 4 | AFM Signal | 33 (A6) | An Volt 5 | NB Oxy |
| 34 (A5) | Knock 1 | Knock | 35 (A4) | An Temp 3 | ECT |
| 36 (A3) | An Temp 4 | IAT | 37 (A2) | An Volt 6 | MAP |
| 39 (A16) | DI 6 | Transfer Neutral Switch | 40 (A15) | Aux 16 | Fuel Pump Speed Relay / - |
| 41 (A14) | An Temp 1 | Spare | 42 (A13) | Knock 2 | Knock |
| 43 (A12) | An Volt 1 | Spare | 44 (A11) | An Volt 2 | TPS (Main) |
| 51 (C11) | DI 2 | | 52 (C10) | DI 8 | |
| 53 (C9) | DI 3 | | 54 (C8) | DI 4 | |
| 55 (C7) | DI 10 | | 57 (C5) | Aux 12 | |
| 58 (C4) | Aux 13 | | 60 (C2) | DI 11 | |
| 62 (C22) | DI 7 | | 63 (C21) | Aux 11 | |
| 64 (C20) | Aux 2 | | 65 (C19) | DI 9 | |
| 66 (C18) | An Volt 3 | | 68 (C16) | Aux 16 | - / Fuel Pump Speed Relay |
| 69 (C15) | Aux 15 | | 70 (C14) | Aux 14 | |
| 71 (C13) | Aux 3 | | | | |

- **Supplies**: +5V Out: 38; +14V - ECU Power Supply: 72.
- **Grounds**: Ground: 1, 14, 26; Ground (NE-): 23; Ground (Signal): 46.
- **nc with a named factory wire**: 61 (C1) +12V Constant.
- **nc**: 11, 17, 31, 45, 56, 59, 67.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = Aux 5; 4 = Aux 6; 5 = DI 1; 6 = An Volt 8;
  7 = An Volt 7; 8 = An Temp 2; 9 = Aux 7; 10 = Ign 7 (Aux); 11 = Ign 8 (Aux); 12 = +14V Output; 13 = An Volt 9;
  14 = An Volt 10; 15 = An Volt 11; 16 = An Volt 12.
- **One channel on several pins**: Aux 2 = 6, 64; Ign 1 = 7, 20; Aux 16 = 40, 68.

Notes:
- Two factory looms exist, with three or four plugs. Jumpers set the ECU to "OEM 3 Plug" or "OEM 4 Plug"; with
  four plugs, the one without a matching connector stays disconnected [help: fzj100_pinout]
  [help: toyotalandcruiser_ecu_bss, fzj100compatibility]. The setting moves the triggers, `Ign 2`, `Ign 3`, the
  idle output `Aux 4` and the fuel pump speed relay `Aux 16`: pins 8-10, 21, 22, 40 and 68
  [help: fzj100_pinout].
- Many pins of plug C have a channel but no function on the page [help: fzj100_pinout]. Find the wire function
  before assigning them.
- The IAT page calls the sensor on `An Temp 4` an ambient air temperature sensor [help: fzj100_iat].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: fzj100_pinout].
- The page lists no on-board MAP sensor; the factory sensor is on `An Volt 6` [help: fzj100_pinout].

## 7. SupraLink (Toyota Supra MK4)

G4X. Source of the pin data: [help: toyota_supra_pinout] [img: hmfile_hash_d1dc69e1.png]. Plugs A = E10 (40) and
B = E9 (80), numbered from right to left.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A1 | DI 2 | Ignition Switch | A2 | DI 1 | Vehicle Speed |
| A4 | DI 6 | Brake Switch | A6 | Ign 7 (Aux) | CE Light |
| A15 | DI 4 | Electrical Load Sensor | A16 | Aux 1 | Tacho |
| A22 | Aux 2 | Fuel Pump speed control | A23 | Aux 3 | A/C Clutch relay |
| A24 | Inj 8 (Aux) | ECU Hold Power | A34 | DI 3 | A/C Request |
| B15 | Inj 6 | Injection | B16 | Inj 5 | Injection |
| B17 | Inj 4 | Injection | B18 | Inj 3 | Injection |
| B19 | Inj 2 | Injection | B20 | Inj 1 | Injection |
| B25 | Trig 2 | Trig 2 (Cam) | B27 | Trig 1 | Trig 1 (Crank) |
| B32 | Aux 8 | ISC Stepper | B33 | Aux 6 | ISC Stepper |
| B34 | Aux 7 | ISC Stepper | B35 | Aux 5 | ISC Stepper |
| B43 | An Volt 5 | Throttle Position Sensor | B44 | An Temp 1 | ECT Signal |
| B45 | An Temp 2 | IAT Signal | B47 | An Volt 4 | NB Oxy |
| B48 | An Volt 3 | NB Oxy | B49 | Knock 2 | Knock |
| B50 | Knock 1 | Knock | B52 | Ign 6 | Ignition |
| B53 | Ign 5 | Ignition | B54 | Ign 4 | Ignition |
| B55 | Ign 3 | Ignition | B56 | Ign 2 | Ignition |
| B57 | Ign 1 | Ignition | B60 | Aux 4 | Wastegate Solenoid |
| B62 | An Volt 1 | MAP (Factory Sensor) | B66 | An Volt 2 | AFM |
| B71 | Inj 7 (Aux) | O2 Heater (1) | B72 | Inj 7 (Aux) | O2 Heater (2) |
| B73 | Ign 8 (Aux) | Fuel Pressure Increase Solenoid | B74 | Aux 10 | Purge Solenoid |
| B76 | DI 5 | Start Signal | | | |

- **Supplies**: +14v (Main Relay) - ECU Power: A 31; +12V Constant - Used to Power Main Relay: A 33; +5V Out: B
  41.
- **Grounds**: Ground: B 4, 69, 79, 80; Ground (Trigger): B 5-7; Ground (AFM): B 28; Ground (Signal): B 65.
- **nc**: A 3, 5, 7-14, 17-21, 25-30, 32, 35-40; B 1-3, 8-14, 21-24, 26, 29-31, 36-40, 42, 46, 51, 58, 59, 61,
  63, 64, 67, 68, 70, 75, 77, 78.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 7; 4 = An Volt 6; 5 = An Temp 4;
  6 = An Temp 3; 7 = DI 8; 8 = DI 7; 9 = Ground (Signal); 10 = +5V Out; 11 = Aux 9; 12 = DI 9; 13 = DI 10;
  14 = An Volt 8; 15 = An Volt 9; 16 = An Volt 10.
- **One channel on several pins**: Inj 7 = B71, B72.

Notes:
- `Inj 8` has hold power hardware and cannot drive an injector without modification [help: toyota_supra_pinout].
- `Inj 7` drives both O2 heaters [help: toyota_supra_pinout].
- `Aux 9` is on the expansion connector and `Aux 10` on the main header (purge, B74). A throttle conversion needs
  both. There is no throttle relay: the bridge is fed with the ECU, and a spare Aux must still be assigned as
  `E-Throttle Relay` although it cannot cut the motor power [help: toyota_supra_e-throttle].
- The two O2 signals are `An Volt 4` (B47) and `An Volt 3` (B48); the page does not say which is which.
