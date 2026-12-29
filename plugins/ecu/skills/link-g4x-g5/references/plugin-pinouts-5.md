# Link G4X and G5: plug-in ECU pinouts 5 (Subaru V1-V9, GT86 and BRZ)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section of your ECU):

- 1. WRXLink (1-2)
- 2. WRXLink (3-4)
- 3. WRXLink (5-6)
- 4. WRXLink (7-9)
- 5. Toyota GT86 and Subaru BRZ

How to read the tables, shared rules, conflicts and channels with special hardware:
[plugin-pinouts.md](plugin-pinouts.md). Jumpers and installation: [plugins-2.md](plugins-2.md), sensors and throttle
conversion: [plugins-setup-2.md](plugins-setup-2.md), faults per vehicle: [plugin-issues.md](plugin-issues.md).

## 1. WRXLink (1-2)

G4X. Source of the pin data: [help: subaru_v1-2_pinout] [img: hmfile_hash_2b68454e.png]. Plugs 1-26, 31-46, 51-62
and 71-92.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 1 | Injection | 2 | Inj 2 | Injection |
| 3 | Inj 3 | Injection | 4 | Ign 1 | Ignition |
| 5 | Ign 3 | Ignition | 6 | Ign 2 | Ignition |
| 7 | Ign 4 | Ignition | 8 | Aux 7 | Purge |
| 10 | Inj 5 (Aux) | Fan Relay 2 | 11 | Aux 4 | Wastegate Solenoid |
| 12 | Aux 2 | ISC Open (ISC Solenoid) | 13 | Aux 1 | ISC Close (ISC Slave) |
| 14 | Inj 4 | Injection | 17 | Aux 5 | Fuel Pump Relay |
| 18 | Aux 6 | A/C Out | 21 | Aux 8 | CE Light |
| 23 | Inj 6 (Aux) | Fan Relay 1 | 34 | Knock 1 | Knock |
| 38 | Trig 2 | Trig 2 | 39 | Aux 3 | Tacho |
| 45 | DI 1 | Start Signal | 46 | DI 2 | A/C In |
| 53 | Trig 1 | Trig 1 | 55 | An Volt 3 | TPS (Main) |
| 57 | DI 3 | Ignition Switch | 58 | DI 4 | Vehicle Speed |
| 73 | An Volt 2 | AFM Signal | 74 | AFM +12V | |
| 75 | An Temp 1 | ECT | 76 | An Volt 4 | Oxygen Sensor Signal |
| 78 | An Volt 1 | Factory MAP Sensor | | | |

- **Supplies**: +5V Out: 54; +5V Out (MAP): 79; +14V - ECU Power: 80, 91.
- **Grounds**: Ground: 15, 16, 25, 26; Ground (Knock): 35; Ground (Trig 2 Shield): 36; Ground (Trig 2): 37;
  Ground (Trig 1 Shield): 51; Ground (Trig 1): 52; Ground (TPS): 56; Ground (Signal): 71, 82; Ground (AFM): 72;
  Ground (MAP): 83; Ground (O2 Shield): 87.
- **nc with a named factory wire**: 89 +12V constant.
- **nc**: 9, 19, 20, 22, 24, 31-33, 40-44, 59-62, 77, 81, 84-86, 88, 90, 92.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 2; 8 = An Temp 3; 9 = Ground (Signal); 10 = +5V Out; 11 = DI 9; 12 = DI 10; 13 = An Volt 8;
  14 = An Volt 9; 15 = Ign 7 (Aux); 16 = Ign 8 (Aux).

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: subaru_v1-2_pinout].
- On the WRX RA the fifth injector is wired to pin 25, a ground on this ECU, so it stays open all the time.
  Remove the wire from the plug or unplug the injector [help: subaru_v1-2_pinout].
- Two outputs run the idle valve: `Aux 2` opens, `Aux 1` closes [help: subaru_v1-2_pinout].

## 2. WRXLink (3-4)

G4X. Source of the pin data: [help: subaru_v3-4_pinout] [img: hmfile_hash_c3ecc2bd.png]. Plugs 1-26, 31-46 and
51-72.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 2 | Injection | 2 | Inj 3 | Injection |
| 3 | Inj 4 | Injection | 4 | Ign 1 | Ignition 1&2 |
| 5 | Ign 2 | Ignition 3&4 | 6 | Inj 5 (Aux) | CE Light |
| 7 | Inj 6 (Aux) | Fuel Pump Relay | 11 | Aux 3 | Wastegate Solenoid |
| 12 | Aux 2 | ISC Open (ISC Solenoid) | 13 | Aux 1 | ISC Close (ISC Slave) |
| 14 | Inj 1 | Injection | 17 | Ign 2 | Ignition 3&4 |
| 18 | Ign 1 | Ignition 1&2 | 19 | Aux 6 | A/C Out |
| 23 | Inj 6 (Aux) | Fuel Pump Relay | 31 | Ign 3 (Aux) | Engine Fan |
| 36 | DI 1 | Vehicle Speed | 37 | DI 3 | Start Signal |
| 38 | An Temp 2 | Factory IAT Sensor | 39 | Ign 4 (Aux) | Engine Fan (High Speed) |
| 40 | Aux 8 | Purge Solenoid | 41 | Aux 4 | Tacho |
| 45 | DI 2 | A/C In | 46 | DI 4 | Neutral Switch |
| 51 | +12V Ignition Switch | Controls Main Relay | 52 | Trig 1 / Trig 2 | Triggers via Dip Switch |
| 54 | Trig 2 / Trig 1 | | 56 | An Volt 2 | AFM Signal |
| 57 | An Volt 4 | Oxygen Sensor Signal | 58 | Knock 1 | Knock |
| 59 | An Temp 1 | ECT | 62 | Main Relay Control | |
| 67 | An Volt 1 | Factory MAP Sensor | 68 | An Volt 3 | TPS (Main) |

- **Supplies**: +14V Main Relay - ECU Power: 60, 61; +5V Out: 70.
- **Grounds**: Ground: 15, 16, 26, 66, 72; Ground (Triggers): 53; Ground (AFM): 55; Ground (Signal): 71.
- **nc with a named factory wire**: 25 +12V constant.
- **nc**: 8-10, 20-22, 24, 32-35, 42-44, 63-65, 69.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 4; 8 = An Temp 3; 9 = Ground (Signal); 10 = +5V Out; 11 = DI 9; 12 = DI 10; 13 = An Volt 8;
  14 = An Volt 9; 15 = Ign 7 (Aux); 16 = Ign 8 (Aux).
- **One channel on several pins**: Ign 1 = 4, 18; Ign 2 = 5, 17; Inj 6 = 7, 23.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: subaru_v3-4_pinout].
- DIP switches decide which of pins 52 and 54 is `Trig 1` and which is `Trig 2` [help: subaru_v3-4_pinout].
  Option 1 = ON OFF OFF ON, option 2 = OFF ON ON OFF for switches 1-4. The wrong one gives rough running,
  unstable RPM and a rising trigger error counter [help: subaru_v3-4_ecu_bss].
- Wasted spark: `Ign 1` = cylinders 1 and 2, `Ign 2` = cylinders 3 and 4, each on two pins
  [help: subaru_v3-4_pinout].

## 3. WRXLink (5-6)

G4X. Source of the pin data: [help: subaru_v5-6_pinout] [img: hmfile_hash_3bc978c2.png]. Plugs B134, B135 and
B136, 32 positions each, numbered from right to left.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| B134-1 | Aux 1 | Fuel Pump Relay | B134-4 | Ign 3 (Aux) | Fan Relay 1 |
| B134-5 | Aux 6 | Idle Stepper Motor | B134-6 | Aux 5 | Idle Stepper Motor |
| B134-7 | Ign 1 | Ignition | B134-13 | Ign 4 (Aux) | Fan Relay 2 |
| B134-14 | Aux 7 | Idle Stepper Motor | B134-15 | Aux 8 | Idle Stepper Motor |
| B134-16 | Ign 2 | Ignition | B134-18 | Inj 4 | Injection |
| B134-19 | Aux 2 | Wastegate Solenoid | B134-21 | Aux 1 | Fuel Pump Relay |
| B134-22 | Aux 3 | A/C Out | B134-25 | Inj 3 | Injection |
| B134-28 | Inj 5 (Aux) | CE Light | B134-31 | Inj 1 | Injection |
| B134-32 | Inj 2 | Injection | B135-1 | DI 2 | Power Steer Signal |
| B135-2 | DI 1 | Start Signal | B135-11 | DI 6 | A/C In |
| B135-14 | Aux 4 | Tacho | B135-26 | DI 3 | Vehicle Speed |
| B136-1 | An Volt 2 | AFM Signal | B136-5 | Trig 1 / Trig 2 | via dip switch |
| B136-6 | Trig 2 / Trig 1 | via dip switch | B136-7 | An Volt 1 | Factory MAP Sensor |
| B136-19 | An Temp 3 | Spare | B136-20 | An Volt 3 | TPS (Main) |
| B136-21 | An Volt 4 | Oxygen Sensor Signal | B136-25 | DI 4 | Ignition Switch |
| B136-26 | Knock 1 | Knock | B136-28 | An Temp 1 | ECT |
| B136-32 | Inj 6 (Aux) | ECU Hold Power | | | |

- **Supplies**: +14V Main Relay - ECU Power: B136 8, 9; +5V Out: B136 12.
- **Grounds**: Ground: B134 8, 9, 17; B136 17, 18; Ground (Triggers): B136 23; Ground (Signal): B136 24, 30;
  Ground (Knock Shield): B136 29; Ground (MAF): B136 31.
- **nc**: B134 2, 3, 10-12, 20, 23, 24, 26, 27, 29, 30; B135 3-10, 12, 13, 15-25, 27-32; B136 2-4, 10, 11, 13-16,
  22, 27.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 7; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 2; 8 = An Temp 3; 9 = Ground (Signal); 10 = +5V Out; 11 = DI 8; 12 = DI 9; 13 = An Volt 8;
  14 = An Volt 9; 15 = Ign 7 (Aux); 16 = Ign 8 (Aux).
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 11; 4 = An Volt 10; 5 = An Volt 7;
  6 = nc; 7 = Aux 10; 8 = Aux 9.
- **One channel on several pins**: Aux 1 = B134-1, B134-21; An Temp 3 = B136-19, Expansion 8.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: subaru_v5-6_pinout].
- The throttle connector exists on bottom boards V1.4 and later only [help: subaru_v5-6_pinout].
- DIP switches swap `Trig 1` and `Trig 2` on B136-5 and B136-6 [help: subaru_v5-6_pinout]
  [help: subaru_v5-6_ecu_bss].
- `An Temp 3` is on B136-19 and on Expansion 8: use one place [assumed].
- No throttle relay output is listed [help: subaru_v5-6_pinout].
- Some version 6 cars need the MAP calibration Subaru V7-8 [help: subaru_v5-6_known_issues].

## 4. WRXLink (7-9)

G4X. Source of the pin data: [help: subaru_v7-9_pinout_2] [img: hmfile_hash_b5f03a78.png]. A = B134 (22), B =
B135 (28), C = B136 (24), D = B137 (31), E = B84 (17), numbered from right to left.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A-1 | DI 5 | Vehicle Speed | A-2 | Main Relay (WRX) / DI 3 (STI) | Main Relay Control (WRX) / A/C Request (STI) |
| A-3 | DI 10 | Rear de-mist switch | A-5 | Ignition Switch (STI) | Controls Main Relay |
| A-6 | DI 3 (WRX) / Main Relay (STI) | A/C Request (WRX) / Main Relay Control (STI) | A-14 | Ignition Switch (WRX) | Controls Main Relay |
| A-16 | DI 6 | Start Signal | B-1 | Trig 2 | Trig 2 |
| B-2 | Trig 1 | Trig 1 | B-4 | Knock 1 | Knock |
| B-7 | An Volt 3 | TPS (Main) | B-8 | An Volt 1 | MAP Sensor |
| B-12 | DI 4 | IC Spray Switch | B-17 | An Volt 4 | Rear O2 Signal |
| B-18 | An Temp 2 | ECT | B-24 | An Volt 5 | Power Steer Switch |
| B-27 | An Temp 1 | IAT (AFM) | C-4 | Inj 4 | Injection |
| C-5 | Inj 3 | Injection | C-6 | Inj 2 | Injection |
| C-9 | Ign 5 (Aux) | Tacho | C-10 | Aux 3 | ISC Solenoid |
| C-13 | Aux 8 | Rear O2 Heater | C-15 | Aux 7 | FP Speed Control |
| C-16 | Aux 7 | FP Speed Control | C-21 | Ign 4 | Ignition |
| C-22 | Ign 3 | Ignition | C-23 | Ign 2 | Ignition |
| C-24 | Ign 1 | Ignition | D-1 | Inj 1 | Injection |
| D-11 | Inj 6 (Aux) | IC Spray Relay (see notes) | D-14 | An Temp 3 | IAT (Spec C) |
| D-15 | Aux 5 | CE Light | D-17 | Inj 5 (Aux) | Engine Fan |
| D-24 | Aux 6 | Boost Solenoid | D-27 | Inj 7 (Aux) | A/C Clutch Relay |
| D-28 | Inj 8 (Aux) | A/C Fan Relay | E-2 | DI 2 | Bank 1 Inl Cam Pos |
| E-9 | DI 1 | Bank 2 Inl Cam Pos | E-12 | Aux 2 | Bank 1 Inl AVCS Sol |
| E-13 | An Volt 2 | AFM Signal | E-16 | Aux 1 | Bank 2 Inl AVCS Sol |

- **Supplies**: +5V Out: B 9; +14V Main Relay - ECU Power: D 2, 3; +14V Out (TGV): E 4, 10; +14V Out (Cam): E 6,
  17.
- **Grounds**: Ground: A 7, 15, 22; C 8, 17, 18; D 8, 9; E 1; Ground (Trig 2): B 10; Ground (Trig 1): B 11;
  Ground (Signal): B 19; Ground (Shield): B 21, 22, 26; Ground (O2 Shield): D 18; Ground (Cam Pos): E 3, 15;
  Ground (TGV): E 5, 11; Ground (AFM): E 7; Ground (AFM Shield): E 8; Ground (Cam Shield): E 14.
- **nc**: A 4, 8-13, 17-21; B 3, 5, 6, 13-16, 20, 23, 25, 28; C 1-3, 7, 11, 12, 14, 19, 20; D 4-7, 10, 12, 13,
  16, 19-23, 25, 26, 29-31.
- **Expansion connector**: 1 = Ign 6 (Aux); 2 = Ign 7 (Aux); 3 = Ign 8 (Aux); 4 = DI 7; 5 = DI 8; 6 = DI 9;
  7 = An Temp 4; 8 = An Volt 11; 9 = Ground (Signal); 10 = +5V Out; 11 = Aux 9; 12 = Aux 10; 13 = An Volt 6;
  14 = An Volt 7; 15 = An Volt 9; 16 = An Volt 10.
- **One channel on several pins**: Aux 7 = C-15, C-16.

Notes:
- Four jumpers set WRX or STi wiring for A-2, A-5, A-6 and A-14. The two sets shown in the manual are the only
  valid ones; the printing on the board may be wrong for some markets, and in the wrong position the ECU does not
  power up [help: subaru_v7-9_ecu_bss].
- On some AUDM cars D-11 is the alternator control instead of IC spray, a separate module runs the spray, and
  B-12 is not connected [help: subaru_v7-9_pinout_2]. The sample map then needs changes
  [help: subaru_v7-9_known_issues].
- `Inj 5`-`Inj 8` are auxiliary outputs here. The page has no remark about their injector hardware.
- `Aux 9` and `Aux 10` are on the expansion connector. There is no throttle relay: the bridge is fed with the ECU.
  A spare Aux must still be assigned as `E-Throttle Relay`; it cannot cut the motor power
  [help: subaru_v7-9_e-throttle].

## 5. Toyota GT86 and Subaru BRZ

G5. Source of the pin data: [help: gt86_pinout] [img: hmfile_hash_786ae91a.png]. Plugs A (34), B (35), C (35) and
D (31).

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A1 | Aux 10 | E-Throttle - | A2 | Aux 9 | E-Throttle + |
| A5 | Aux 4 | Bank 2 Exhaust VVT Solenoid | A6 | Ign 5 (Aux) | Narrowband O2 Heater |
| A7 | Aux 3 | Bank 1 Exhaust VVT Solenoid | A8 | Ign 4 | Ignition |
| A10 | Ign 2 | Ignition | A11 | Aux 13 | Purge Solenoid |
| A12 | Inj 5 | Port Injector 1 | A13 | Inj 8 | Port Injector 4 |
| A14 | Inj 1 | DI Injector 1 (note 1) | A16 | Aux 2 | Bank 2 Inlet VVT Solenoid |
| A17 | Aux 1 | Bank 1 Inlet VVT Solenoid | A18 | An Volt 9 | TPS (Main) |
| A20 | An Temp 3 | Oil Temperature | A21 | Ign 1 | Ignition |
| A22 | Inj 6 | Port Injector 2 | A23 | Inj 4 | DI Injector 4 (note 1) |
| A24 | Inj 3 | DI Injector 3 (note 1) | A25 | Inj 2 | DI Injector 2 (note 1) |
| A28 | An Volt 10 | TPS (Sub) | A30 | An Temp 1 | ECT |
| A31 | Ign 3 | Ignition | A32 | Inj 7 | Port Injector 3 |
| B5 | Aux 14 | DI Box Relay (note 2) | B11 | Aux 7 (PCB 04 or earlier) / Aux 16 (PCB 05 or later) | Fan 2 Relay |
| B12 | Aux 6 (PCB 04 or earlier) / Aux 15 (PCB 05 or later) | Fan 1 Relay | B13 | Main Relay Output | Triggered by Ignition Sw (D27) |
| B15 | Aux 8 | Tacho | B17 | Aux 11 | E-Throttle Relay Output |
| B18 | Ign 8 | Alternator Control | B19 | Aux 5 | Low Pressure Fuel Pump Output |
| B23 | An Volt 7 | APS (Main) | B25 | Immobiliser | |
| B26 | Aux 12 | Starter Relay (note 3) | B31 | An Volt 8 | APS (Sub) |
| B35 | Ign 7 | AC Clutch | C7 | An Volt 4 | Bank 2 DI Rail Pressure (note 5) |
| C9 | An Volt 3 | DI Rail Pressure | C14 | DI 2 | Bank 1 Exhaust Sensor |
| C15 | Trig 2 | Bank 2 Inlet Sensor | C16 | Trig 1 | Crank Sensor |
| C17 | Knock 2 | Bank 2 knock sensor | C20 | An Volt 1 | MAP |
| C21 | An Volt 11 (note 4) | Narrowband O2 | C25 | DI 3 | Bank 2 Exhaust Sensor |
| C26 | DI 1 | Bank 1 Inlet Sensor | C28 | Knock 1 | Bank 1 knock sensor |
| C32 | Ign 6 | DI Fuel Pump | D3 | DI 8 | Brake Sw NO |
| D8 | DI 4 | AC Pressure Sw (note 6) | D11 | An Volt 6 (note 4) | Battery Current Sensor |
| D12 | An Temp 2 | MAF Air Temp/IAT | D15 | DI 5 | Clutch Sw |
| D16 | DI 6 | Park/Neutral Sw | D17 | DI 7 | Starter Request (note 3) |
| D18 | CAN 2 Low | | D19 | CAN 2 High | |
| D22 | An Volt 5 | MAF | D24 | An Temp 4 (note 4) | Battery Temperature Sensor |
| D27 | Controls Main Relay (B13) | Ignition Sw | D30 | An Volt 2 | Cruise Switches |

- **Supplies**: +5V Out (MAP and TPS): A 19; +14V E-Throttle - From the E-Throttle Relay: B 7; +5V Out (APS): B
  21; +5V Out (APS & TPS): B 22; +14V From Main Relay - ECU Power: C 6; D 1.
- **Grounds**: Ground (Power): A 3, 4; C 1-3; Ground (Sensors): A 29; Ground (APS): B 29; Ground (APS & TPS): B
  30; Ground (Crank Sensor): C 27; Ground (Knock Shield): C 29; Ground (O2 Sensor): C 30; Ground (Cam Sensors): C
  34; Ground (Crank Shield): C 35; Ground (Sensor & Shield): D 4; Ground (MAF Shield): D 28; Ground (MAF): D 29.
- **nc with a named factory wire**: D2 +14V constant from battery.
- **nc**: A 9, 15, 26, 27, 33, 34; B 1-4, 6, 8-10, 14, 16, 20, 24, 27, 28, 32-34; C 4, 5, 8, 10-13, 18, 19,
  22-24, 31, 33; D 5-7, 9, 10, 13, 14, 20, 21, 23, 25, 26, 31.
- **Expansion connector**: 1 = +14V Out; 2 = Aux 15 on PCB 04 or earlier, Aux 6 on PCB 05 or later; 3 = Aux 16 on
  PCB 04 or earlier, Aux 7 on PCB 05 or later; 4 = DI 11; 5 = DI 10; 6 = DI 9; 7 = +5V Out; 8 = Ground; 9 = +14V
  Out; 10 = nc; 11 = An Volt 12; 12 = An Volt 11 (by jumper); 13 = An Volt 6 (by jumper); 14 = An Temp 4 (by
  jumper); 15 = +5V Out; 16 = Ground.
- **One channel on several pins**: An Volt 11 = C21, Expansion 12; An Volt 6 = D11, Expansion 13;
  An Temp 4 = D24, Expansion 14.

Notes:
- PCB version: 04 or 05 is the last part of the number on the bottom board (241-0001-04). The two fan relays swap
  between `Aux 6`/`Aux 7` and `Aux 15`/`Aux 16`, and the expansion pins take the other pair [help: gt86_pinout].
  A map for the wrong board leaves the fans off [assumed].
- Note 1: jumpers send `Inj 1`-`Inj 4` as normal injector outputs (engine swaps) or in the format of the factory
  DI driver box. Keep `DI Injector drive mode` = `Standard`, not `Inversed with pull-up`: the board inverts the
  signal and adds the pull-up [help: gt86_pinout, gt86_known_issues].
- Note 2: `Aux 14` must be pulled low to turn on the DI driver box, which runs the DI injectors and the solenoid
  of the DI pump [help: gt86_pinout].
- Note 3, `Aux 12`: with a key, it must be low before the key can crank, and `DI 7` reports cranking. With push
  button start, `Aux 12` runs the starter and `DI 7` is the request [help: gt86_pinout].
- Note 4: `An Temp 4`, `An Volt 11` and `An Volt 6` go to the main header or to the expansion connector by jumper
  [help: gt86_pinout].
- Note 5: the bank 2 rail pressure sensor exists on cars from about 2017. PCB 05 and later have a fixed 8.2 kOhm
  pull-up to 5 V on `An Volt 4`; on PCB 04 it must be added [help: gt86_pinout] [help: gt86_known_issues].
  **Conflict:** the pinout calls C7 the bank 2 sensor, but the known issues page moves the DI fuel pressure source
  of a 2017+ car from `An Volt 3` to `An Volt 4` [help: gt86_known_issues], see
  [plugins-setup.md](plugins-setup.md).
- Note 6: `DI 4` reports A/C pressure too low. The same switch opens the clutch relay, so the ECU need not react
  [help: gt86_pinout].
- The help shows no on-board MAP sensor for this ECU; the factory sensor is on `An Volt 1` [help: gt86_map].
- The throttle relay is `Aux 11` [help: gt86_e-throttle].
