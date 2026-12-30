# Link G4X and G5: plug-in ECU pinouts 2 (Honda and Mitsubishi)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section of your ECU):

- 1. CivicLink (95) (Honda Civic generation 5)
- 2. CivicLink (98) (Honda Civic generation 6)
- 3. DC5 Honda Integra Type R (K20)
- 4. Honda S2000 AP1
- 5. EVOLink (I-III)
- 6. EVOLink (IV-VIII)
- 7. EVOLink (IX)
- 8. VR4Link (Mitsubishi Galant VR4)

How to read the tables, shared rules, conflicts and channels with special hardware:
[plugin-pinouts.md](plugin-pinouts.md). Jumpers and installation: [plugins.md](plugins.md), sensors and throttle
conversion: [plugins-setup-2.md](plugins-setup-2.md), faults per vehicle: [plugin-issues.md](plugin-issues.md).

## 1. CivicLink (95) (Honda Civic generation 5)

G4X. Source of the pin data: [help: honda_civic_gen_5_pinout] [img: hmfile_hash_f192918c.png]. Plugs A (26), B
(16) and D (22). Odd numbers are in the top row.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A-1 | Inj 1 | Injection | A-2 | Inj 4 | Injection |
| A-3 | Inj 2 | Injection | A-4 | Aux 5 | VTEC Solenoid (High Side) |
| A-5 | Inj 3 | Injection | A-6 | Inj 5 (Aux) | Oxygen Sensor Heater |
| A-7 | Inj 6 (Aux) | Fuel Pump Relay | A-8 | Inj 6 (Aux) | Fuel Pump Relay |
| A-9 | Aux 1 | ISC Solenoid | A-10 | Ign 4 | Spare |
| A-12 | Aux 7 | Engine Fan Relay | A-13 | Aux 2 | CE Light |
| A-14 | Ign 3 | Spare | A-15 | Aux 3 | A/C Clutch Relay |
| A-17 | Aux 6 | Intake Runner Solenoid (Integra Only) | A-18 | Ign 2 | Spare |
| A-20 | Aux 4 | Purge Solenoid | A-21 | Ign 1 | Ignition |
| A-22 | Ign 1 | Ignition | B-5 | DI 5 | A/C Request |
| B-7 | DI 1 | Clutch Switch (Some models) | B-8 | DI 2 | PS Switch |
| B-9 | DI 3 | Start Signal | B-10 | DI 4 | Vehicle Speed |
| B-12 | Trig 2 | Trig 2 | B-16 | Trig 1 | Trig 1 |
| D-11 | An Volt 1 | TPS Signal | D-13 | An Temp 1 | ECT |
| D-14 | An Volt 2 | Oxygen Sensor Signal | D-15 | An Temp 2 | IAT |
| D-17 | An Volt 3 | MAP Signal | | | |

- **Supplies**: +14V - ECU Power: A 25; B 1; +5V Out (MAP): D 19; +5V Out (TPS): D 20.
- **Grounds**: Ground: A 23, 24; B 13; Ground (Shield): A 26; B 2; Ground (Trig 2): B 11; Ground (Trig 1): B 15;
  Ground (Signal): D 21, 22.
- **nc with a named factory wire**: D-2 Constant +12V.
- **nc**: A 11, 16, 19; B 3, 4, 6, 14; D 1, 3-10, 12, 16, 18.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = Aux 8; 4 = DI 6; 5 = An Volt 4; 6 = An Volt 5;
  7 = An Volt 6; 8 = An Temp 3.
- **One channel on several pins**: Inj 6 = A-7, A-8; Ign 1 = A-21, A-22.

Notes:
- `Aux 5` and `Aux 6` are turned into high side drives by FETs on the bottom board. Configure them as low side in
  PCLink: the header pin goes high when the drive goes low [help: honda_civic_gen_5_pinout].
- `Ign 1` is the distributor output. `Ign 2`-`Ign 4` are on header pins that the factory loom does not use, for a
  multi-coil upgrade [help: honda_civic_ignition].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: honda_civic_gen_5_pinout].

## 2. CivicLink (98) (Honda Civic generation 6)

G4X. Source of the pin data: [help: honda_civic_gen_6_pinout] [img: hmfile_hash_87fa11d1.png]. Plugs A (32), B
(25), C (31) and D (16). The table does not list plug B.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A-1 | Inj 4 | Injection | A-2 | Inj 3 | Injection |
| A-3 | Inj 2 | Injection | A-4 | Inj 1 | Injection |
| A-5 | Inj 5 (Aux) | Oxy Heater (Secondary) | A-6 | Inj 5 (Aux) | Oxy Heater (Primary) |
| A-7 | Aux 5 | Intake Runner Solenoid (Integra Only) | A-8 | Aux 6 | VTEC Solenoid (High Side) |
| A-12 | Aux 1 | ISC Solenoid | A-16 | Aux 2 | Fuel Pump Relay |
| A-17 | Aux 3 | A/C Clutch Relay | A-18 | Aux 4 | CE Light |
| A-20 | Ign 1 | Ignition | A-21 | Ign 2 | Spare |
| A-27 | Inj 6 (Aux) | | A-31 | Ign 3 | Spare |
| A-32 | Ign 4 | Spare | C-5 | DI 1 | A/C Request |
| C-6 | DI 2 | Start Signal | C-12 | Trig 1 | Trig 1 |
| C-14 | Trig 2 | Trig 2 | C-15 | DI 5 | VTEC Oil Pressure Switch |
| C-16 | DI 6 | PS Switch | C-18 | DI 3 | Vehicle Speed |
| C-29 | DI 4 | Clutch Switch (Some models) | D-1 | An Volt 4 | TPS Signal |
| D-2 | An Temp 2 | ECT | D-3 | An Volt 1 | MAP Signal |
| D-5 | DI 7 | Brake Switch | D-6 | Knock 1 | Knock |
| D-7 | An Volt 3 | Oxygen Sensor Signal (Primary) | D-8 | An Temp 1 | IAT |
| D-14 | An Volt 2 | Oxygen Sensor Signal (Secondary) | | | |

- **Supplies**: +14V Main Relay - ECU Power: A 11, 24; +5V Out: D 4, 10.
- **Grounds**: Ground: A 9, 10, 22, 23; C 1, 3; Ground (Trig 1): C 2; Ground (Trig 2): C 4; Ground (Signal): D
  11, 13; Ground (MAP): D 12.
- **nc**: A 13-15, 19, 25, 26, 28-30; C 7-11, 13, 17, 19-28, 30, 31; D 9, 15, 16.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 5; 4 = An Volt 6; 5 = Aux 7; 6 = Aux 8;
  7 = An Volt 7; 8 = An Temp 3; 9 = Ign 5 (Aux); 10 = Ign 6 (Aux); 11 = Ign 7 (Aux); 12 = Ign 8 (Aux); 13 = DI 9;
  14 = DI 10; 15 = An Volt 8; 16 = An Volt 9.
- **One channel on several pins**: Inj 5 = A-5, A-6.

Notes:
- `Aux 5` and `Aux 6` are turned into high side drives by FETs on the bottom board. Configure them as low side in
  PCLink: the header pin goes high when the drive goes low [help: honda_civic_gen_6_pinout].
- `Ign 1` is the distributor output. `Ign 2`-`Ign 4` are on unused header pins [help: honda_civic_ignition].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: honda_civic_gen_6_pinout].
- Pin A-27 is `Inj 6 (Aux)` with no function on the page: a spare output [assumed].

## 3. DC5 Honda Integra Type R (K20)

G4X. Source of the pin data: [help: k20dc5_pinout] [img: hmfile_hash_7b9eff3c.jpg]. The drawing shows plugs A
(31P), B (24P), C (22P), D (17P, A/T) and E (31P). The table covers A, B and E only.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A1 | Inj 7 (Aux) | NB O2 Heater Control | A6 | An Volt 11 | NB O2 Signal |
| A7 | Trig 1 | Crank Position Sensor | A8 | An Volt 10 | Intake Runner Position, (2002-2004 RSX K20A3 and 2002-2004 CRV K24A1 only) |
| A9 | Knock 1 | Knock Sensor | A12 | Aux 5 | Idle Solenoid (IACV) |
| A13 | An Volt 12 | EGR Position, (2001-2005 Civic D17A2/D17A6 only) | A14 | Inj 6 (Aux) | Secondary O2 Heater, (2001-2005 Civic D17A2/D17A6 only) |
| A15 | An Volt 2 | TPS | A18 | DI 2 | Vehicle Speed |
| A19 | An Volt 1 | Factory MAP Sensor (Via Jumper) | A25 | DI 1 | VVT Cam Position (K Series) |
| A26 | Trig 2 | Cam Sync Sensor | A27 | Ign 4 | Ignition |
| A28 | Ign 3 | Ignition | A29 | Ign 2 | Ignition |
| A30 | Ign 1 | Ignition | B2 | Inj 4 | Injection |
| B3 | Inj 3 | Injection | B4 | Inj 2 | Injection |
| B5 | Inj 1 | Injection | B6 | Aux 13 | Radiator Fan Relay |
| B7 | Aux 4 | Reverse Lockout Solenoid (K20A2) | B8 | An Temp 1 | ECT |
| B9 | DI 5 | VTEC Oil Pressure Switch | B15 | Aux 14 | VTEC Solenoid (Drives High Side) |
| B17 | An Temp 2 | IAT | B18 | Aux 8 | Alternator Control |
| B21 | Ign 8 (Aux) | Evap Purge | B22 | Ign 7 (Aux) | Intake Runner Control |
| B23 | Aux 2 | VTC Oil Control Sol -ve | E1 | Aux 1 | Fuel Pump Relay |
| E2 | An Volt 7 | Secondary NB O2 Signal | E6 | Inj 8 (Aux) | Secondary NB O2 Heater Control |
| E7 | Main Relay | Controlled by Ignition Switch (E9) | E8 | Inj 5 (Aux) | O2 Heater Control Relay (Controls +12V supply to both NB O2 heaters) |
| E9 | DI 10 | Ignition Switch Input | E14 | An Volt 9 | Fuel Tank Pressure |
| E15 | An Volt 8 | Electrical Load | E16 | DI 3 | PS Pressure Switch |
| E18 | Ign 6 (Aux) | AC Clutch | E20 | Aux 12 | EVAP emissions bypass solenoid valve |
| E21 | Aux 11 | EVAP emmisions canister vent shut valve | E22 | DI 4 | Brake Pedal Switch |
| E24 | KLine | Communicates with vehicle (temp gauge, ac switch, batt light) | E26 | Aux 3 | Tacho |
| E27 | KLine | Communicates with the Immobiliser | E31 | Ign 5 (Aux) | CE Light |

- **Supplies**: +14V ECU Power: A 2, 3; +5V Out: A 20, 21; E 5; +14V Out - VTC Oil Control Sol +ve: B 1.
- **Grounds**: Ground (Power): A 4, 5; Ground (Signal): A 10, 11; E 4; Ground (Signal) - Primary O2 Signal
  Ground: A 16; Ground: A 23, 24; E 3.
- **nc**: A 17, 22, 31; B 10-14, 16, 19, 20, 24; E 10-13, 17, 19, 23, 25, 28-30.
- **On board**: On-Board MAP: An Volt 1 (Jumper connects An Volt 1 to this or A19); E-Throttle Relay: Aux 16
  (Only used when adding E-Throttle); On-Board power Relay: Aux 15 (Used to prevent back feeding).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 4; 4 = An Volt 5; 5 = An Volt 6;
  6 = An Volt 3; 7 = Aux 10; 8 = Aux 9; 9 = An Temp 4; 10 = An Temp 3; 11 = DI 9; 12 = DI 8; 13 = DI 7;
  14 = DI 6; 15 = Aux 7; 16 = Aux 6.
- **One channel on several pins**: An Volt 1 = A19, On-Board MAP.

Notes:
- `Aux 15` (on-board power relay) must be on for the ECU to work. It is active low [help: k20dc5_pinout]. The
  table says it prevents back feeding.
- The A/C request does not come in on a pin: it arrives over the K-Line as `CAN DI 1` [help: k20dc5_pinout].
- `Aux 8` selects between two charging voltages: about 13 V with the output on (active low), about 14.5 V with it
  off. Use a `GP Output`. Some newer alternators (example 104210-4732) need PWM instead [help: k20dc5_pinout].
- A jumper connects `An Volt 1` to the on-board MAP sensor or to pin A19. The sample map is calibrated for the
  factory sensor [help: k20dc5_jumper].
- Bottom boards V1.7 or earlier have the pump output on E1 only. Some cars without a factory immobiliser use E10,
  and the wire must move from E10 to E1; V1.8 and later have a jumper for it [help: k20dc5_known_issues]. The
  pinout still shows E10 as nc.
- `Inj 5`-`Inj 8` are on the main header and can drive injectors for sequential staged injection after rewiring
  [help: k20dc5_staged].
- Throttle conversion: `Aux 16` must be the E-throttle relay [help: k20dc5_e-throttle]. That page speaks of a
  dedicated throttle connector with `Aux 9`, `Aux 10` and four analog inputs; in the pinout these are expansion
  pins 3-8.

## 4. Honda S2000 AP1

G4X. Source of the pin data: [help: s2000ap1_pinout] [img: hmfile_hash_0e8d2ff8.png]. Plugs A (32P), B (25P) and
C (31P), seen on the wire side of the female terminals.

Main header (same on both versions except as listed under "Bottom board up to and including V1.5"):

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| A1 | Aux 7 | Temperature Gauge Control | A2 | Aux 12 | Air Control Valve Solenoid |
| A3 | Aux 13 | Evap bypass | A4 | Aux 14 | Evap canister vent shut |
| A6 | Aux 15 | Evap canister purge valve | A9 | DI 3 | Gearbox Speed |
| A15 | Aux 1 / nc | Fuel Pump (USDM) | A16 | nc / Aux 1 | Fuel Pump (JDM) |
| A17 | Aux 2 | AC Clutch | A18 | Aux 3 | CE Light |
| A19 | Ign 6 (Aux) | tacho | A20 | Aux 4 | Engine Fan |
| A24 | DI 4 | Start Position | A26 | DI 5 | PS Switch |
| A27 | DI 6 | AC Request | A28 | Aux 11 | Air Pump Relay |
| A29 | An Volt 3 | Fuel Tank Pressure | A30 | An Volt 4 | Electrical Load Detection |
| A32 | DI 7 | Brake | B3 | Inj 2 | Injection |
| B4 | Inj 3 | Injection | B5 | Inj 4 | Injection |
| B11 | Inj 1 | Injection | B12 | Ign 5 (Aux) | VTEC Solenoid |
| B23 | Aux 5 | ISC Solenoid | C1 | Inj 5 (Aux) | NB O2 Heater |
| C2 | Aux 8 | Alternator Control (pull low to reduce voltage) | C4 | Ign 1 | Ignition |
| C9 | Trig 1 (Crank) | Trig 1 | C10 | DI 2 | |
| C12 | Ign 2 | Ignition | C13 | Ign 3 | Ignition |
| C14 | Ign 4 | Ignition | C16 | An Volt 5 | NB O2 Sensor |
| C17 | An Volt 1 | MAP (factory sensor) | C21 | Trig 2 (Cam A) | Trig 2 |
| C22 | Knock 1 | Knock | C25 | An Temp 1 | IAT |
| C26 | An Temp 2 | ECT | C27 | An Volt 2 | TPS (Main) |
| C29 | DI 1 | | | | |

- **Supplies**: +14V - ECU Power: B 1, 9; +5V Out (MAP): C 19; +5V Out: C 28.
- **Grounds**: Ground: B 2, 10, 20, 22; Ground (Signal): C 7, 18; Ground (Crank): C 8; Ground (Cam A): C 20;
  Ground (Cam B): C 30.
- **nc**: A 5, 7, 8, 10-14, 21-23, 25, 31; B 6-8, 13-19, 21, 24, 25; C 3, 5, 6, 11, 15, 23, 24, 31.

**Bottom board V1.6 (-06) onwards**

- **On board**: E-Throttle Relay: Aux 6.
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 9; 4 = An Volt 8; 5 = An Volt 7;
  6 = An Volt 6; 7 = Aux 10; 8 = Aux 9.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = Inj 8 (Aux); 4 = Inj 7 (Aux); 5 = Inj 6 (Aux);
  6 = DI 10; 7 = DI 9; 8 = DI 8; 9 = Ground (Signal); 10 = +5V Out; 11 = Ign 8 (Aux); 12 = Ign 7 (Aux);
  13 = An Volt 11; 14 = An Volt 10; 15 = An Temp 4; 16 = An Temp 3.

**Bottom board up to and including V1.5**

- Pin A28: nc instead of Aux 11 (Air Pump Relay).
- **On board**: E-Throttle Relay: Aux 6.
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 10; 4 = An Volt 9; 5 = An Volt 8;
  6 = An Volt 7; 7 = Aux 10; 8 = Aux 9.
- **Expansion connector**: 1 = Ground (Signal); 2 = Aux 11; 3 = Aux 6; 4 = DI 11; 5 = DI 10; 6 = DI 9; 7 = DI 2;
  8 = DI 1; 9 = Ground (Signal); 10 = Aux 16; 11 = nc; 12 = nc; 13 = nc; 14 = nc; 15 = An Volt 12;
  16 = An Volt 6.
- **One channel on several pins**: DI 2 = C10, Expansion 7; DI 1 = C29, Expansion 8; Aux 6 = E-Throttle Relay,
  Expansion 3.

Notes:
- `Ign 5` and `Ign 6` carry extra hardware for the VTEC solenoid and the tacho and cannot be used for ignition
  [help: s2000ap1_pinout].
- Before V1.6 `Inj 7` and `Inj 8` are not exposed and lack injector hardware [help: s2000ap1_pinout].
- Before V1.6 `DI 1` is on C29 and Expansion 8: if the expansion pin is used, C29 must be disconnected. `Aux 6`
  is on the throttle relay and Expansion 3: with electronic throttle leave Expansion 3 open
  [help: s2000ap1_pinout]. `DI 2` is shared in the same way (C10 and Expansion 7), which the page does not
  mention.
- The analog inputs of the throttle connector are one number higher before V1.6. A map moved between board
  versions reads the wrong inputs [assumed].
- A jumper routes `Aux 1` (fuel pump) to A15 (USDM) or A16 (JDM) [help: s2000ap1_jumper].

## 5. EVOLink (I-III)

G4X. Source of the pin data: [help: mitsubishi_evolution_i_-_iii_pinout] [img: hmfile_hash_ebd0c34d.png]. Plugs
1-26, 31-46 and 51-72.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 1 | Injection | 2 | Inj 3 | Injection |
| 3 | Inj 5 (Aux) | Fan Speed Relay | 4 | Aux 5 | ISC Stepper |
| 5 | Aux 7 | ISC Stepper | 8 | Aux 1 | Fuel Pump Relay |
| 10 | Ign 1 | Ignition (Cylinders 1&4) | 11 | DI 5 | A/C Switch (EVO III Only) |
| 14 | Inj 2 | Injection | 15 | Inj 4 | Injection |
| 16 | Inj 6 (Aux) | Engine Fan | 17 | Aux 6 | ISC Stepper |
| 18 | Aux 8 | ISC Stepper | 21 | Inj 6 (Aux) | Engine Fan |
| 22 | Aux 2 | A/C Clutch Relay | 23 | Ign 2 | Ignition (Cylinders 2&3) |
| 33 | Ign 3 (Aux) | Fuel Pressure Solenoid | 36 | Inj 7 (Aux) | CE Light |
| 37 | DI 6 | PS Switch | 38 | Ign 4 | ECU Hold Power |
| 39 | Aux 3 | MIVEC Solenoid (MIVEC Mirage CA4A Only) | 40 | Aux 4 | Wastegate Solenoid |
| 45 | DI 1 | A/C Request | 51 | DI 2 | Start Signal |
| 52 | An Temp 2 | MAF IAT | 56 | An Volt 4 | Oxy Signal |
| 58 | Knock 1 | Knock | 62 | DI 3 | Ignition Switch |
| 63 | An Temp 1 | ECT | 64 | An Volt 3 | TPS Signal |
| 66 | DI 4 | Vehicle Speed | 67 | DI 7 | Idle Switch |
| 68 | Trig 2 | Trig 2 | 69 | Trig 1 | Trig 1 |
| 70 | An Volt 2 | MAF Signal | | | |

- **Supplies**: +14V Main Relay - ECU Power: 12, 25; +5V Out: 61.
- **Grounds**: Ground: 13, 26, 71; Ground (Signal): 72.
- **nc with a named factory wire**: 60 constant +12V.
- **nc**: 6, 7, 9, 19, 20, 24, 31, 32, 34, 35, 41-44, 46, 53-55, 57, 59, 65.
- **On board**: On Board Map: An Volt 1.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 8; 4 = DI 9; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 3; 8 = An Temp 4; 9 = Ign 5; 10 = Ign 6; 11 = Ign 7; 12 = Ign 8; 13 = An Volt 8; 14 = An Volt 9;
  15 = An Volt 10; 16 = An Volt 11.
- **One channel on several pins**: Inj 6 = 16, 21.

Notes:
- `Inj 8` is not exposed and lacks the hardware to drive an injector [help: mitsubishi_evolution_i_-_iii_pinout].
- ECU hold power is on `Ign 4`, not on `Inj 8` as on the later EVOLink ECUs
  [help: mitsubishi_evolution_i_-_iii_pinout].
- Wasted spark pairs: `Ign 1` = cylinders 1 and 4, `Ign 2` = cylinders 2 and 3
  [help: mitsubishi_evolution_i_-_iii_pinout].

## 6. EVOLink (IV-VIII)

G4X. Source of the pin data: [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle] [img: evo8_pinout.png].
Plugs 1-26, 31-46, 51-62 and 71-92. The page prints rows 80-92 twice with the same content.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 1 | Injection | 2 | Inj 3 | Injection |
| 4 | Aux 5 | ISC Stepper | 5 | Aux 7 | ISC Stepper |
| 8 | Inj 5 | FP Relay | 10 | Ign 1 | Ignition (Cylinders 1&4) |
| 11 | Ign 6 | Wastegate Solenoid | 14 | Inj 2 | Injection |
| 15 | Inj 4 | Injection | 17 | Aux 6 | ISC Stepper |
| 18 | Aux 8 | ISC Stepper | 20 | Ign 4 (Aux) | Engine Fan (High Speed) (EVO 4-6 Only) |
| 21 | Aux 1 | Engine Fan (Low Speed EVO4-6) (PWM EVO 7-8) | 22 | Ign 3 (Aux) | A/C Clutch |
| 23 | Ign 2 | Ignition (Cylinders 2&3) | 32 | Ign 4 (Aux) | Engine Fan (High Speed) (EVO 4-6 Only) |
| 34 | Ign 4 (Aux) | Engine Fan (High Speed) (EVO 4-6 Only) | 35 | Ign 5 (Aux) | Wastegate Solenoid |
| 36 | Inj 7 (Aux) | CE Light | 37 | An Volt 5 | P/S Switch |
| 38 | Inj 8 (Aux) | ECU Hold Power (Main Relay) | 39 | Inj 6 (Aux) | FP Speed Relay |
| 40 | CAT Light | Jumper to Ground for EVO 8 | 44 | DI 5 | I/C Spray Sw (Auto) (EVO7-8 Only) |
| 45 | DI 6 | A/C Request | 55 | EVO4-7 ICS | Jumper to Aux 2 |
| 57 | EVO8 ICS | Jumper to Aux 2 | 58 | Aux 3 | Tacho |
| 71 | DI 2 | Start Signal | 72 | An Temp 2 | IAT (AFM) |
| 73 | An Volt 8 | MAP (factory sensor) | 76 | An Volt 4 | Oxy Signal |
| 77 | An Temp 3 | Fuel Temperature (EVO 7-8) | 78 | Knock 1 | Knock |
| 82 | DI 1 | Ignition Switch | 83 | An Temp 1 | ECT |
| 84 | An Volt 3 | TPS Signal | 86 | DI 4 | Vehicle Speed |
| 88 | Trig 2 | Trig 2 | 89 | Trig 1 | Trig 1 |
| 90 | An Volt 2 | AFM Signal | 91 | DI 3 | I/C Spray Sw (Manual) (EVO 7-8) |

- **Supplies**: +14V Unreg - ECU Power: 12, 25; +5V Out: 81.
- **Grounds**: Ground: 13, 26; Ground (Front O2): 60; Ground (Signal): 92.
- **nc with a named factory wire**: 80 +12V constant.
- **nc**: 3, 6, 7, 9, 16, 19, 24, 31, 33, 41-43, 46, 51-54, 56, 59, 61, 62, 74, 75, 79, 85, 87.
- **On board**: On Board MAP: An Volt 1 (MAP).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = Aux 9; 4 = Aux 10; 5 = An Volt 6; 6 = An Volt 7;
  7 = An Volt 9; 8 = An Volt 10; 9 = Ground (Signal); 10 = +5V Out; 11 = DI 7; 12 = DI 8; 13 = DI 9; 14 = DI 10;
  15 = Ign 7 (Aux); 16 = Ign 8 (Aux).
- **One channel on several pins**: Ign 4 = 20, 32, 34.

Notes:
- Some cars have the fuel pump and A/C clutch pins swapped (pin 8 and pin 22 in this table), and the base map
  must be changed [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle].
- Two outputs are labelled wastegate solenoid: `Ign 6` on pin 11 and `Ign 5` on pin 35
  [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle]. The page does not say which model uses which.
- Intercooler spray is `Aux 2`; a jumper sends it to pin 55 (EVO 4-7) or pin 57 (EVO 8)
  [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle] [img: hmfile_hash_a267cc9a.png].
- Pin 40 is the cat light or a signal ground, by jumper [help: mitsubishi_evo_4-8_bss].
- `Inj 8` has hold power hardware and cannot drive an injector without modification
  [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle].
- `An Volt 5` (P/S switch) has a 4k7 pull-up to 5 V and is not a normal analog input
  [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle].
- `Aux 9` and `Aux 10` are on the expansion connector. There is no throttle relay: the bridge is fed with the
  ECU. An Aux output must still be assigned as `E-Throttle Relay`, and it has no effect
  [help: mitsubishi_evolution_iv_-_viii_e-throttle].

## 7. EVOLink (IX)

G4X. Source of the pin data: [help: mitsubishi_evolution_ix_pinout] [img: evo9_pinout.png]. Plugs 1-35, 41-68 and
71-100.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 1 | Injection | 2 | Inj 4 | Injection |
| 3 | Ign 5 (Aux) | O2 Sensor Heater | 4 | Ign 6 (Aux) | Secondary Air Solenoid |
| 6 | Ign 7 (Aux) | EGR Valve (some models only) /High Speed Fan Relay (EVO 8 JAP) | 9 | Inj 2 | Injection |
| 11 | Ign 1 | Ignition (Cylinders 1&4) | 12 | Ign 2 | Ignition (Cylinders 2&3) |
| 14 | Aux 8 | ISC Stepper | 15 | Aux 5 | ISC Stepper |
| 18 | Aux 1 | Engine Fan | 20 | Inj 5 (Aux) | AC Relay |
| 21 | Ign 3 (Aux) | Fuel Pump Relay | 22 | Inj 6 (Aux) | CE Lamp |
| 24 | Inj 3 | Injection | 28 | Aux 7 | ISC Stepper |
| 29 | Aux 6 | ISC Stepper | 30 | Ign 4 (Aux) | Condensor Fans |
| 31 | Ign 4 (Aux) | Condensor Fans | 32 | Aux 2 | VVC Solenoid (EVO IX only, not VIII JAP) |
| 41 | Aux 3 | Wastegate Solenoids | 43 | Trig 1 | Trig 1 |
| 44 | An Temp 1 | ECT | 45 | Tacho | from Trig 1 |
| 50 | Trig 2 | Trig 2 | 53 | DI 1 | Inlet Cam Position (EVO IX only, not VIII JAP) |
| 54 | An Volt 5 | Power Steer Switch | 55 | Aux 12 | Fuel Pump Speed Relay |
| 56 | Inj 7 (Aux) | I/C Spray Relay | 57 | Inj 8 (Aux) | ECU Hold Power |
| 61 | An Volt 2 | MAF Signal | 62 | An Temp 3 | MAF IAT |
| 63 | Aux 3 | Wastegate Solenoids | 66 | DI 2 | I/C Auto Switch |
| 67 | DI 7 | I/C Manual Switch | 68 | DI 5 | Start Signal |
| 71 | An Volt 4 | Front Oxy Signal | 78 | An Volt 3 | TPS Signal |
| 80 | DI 3 | Vehicle Speed | 83 | DI 4 | A/C Request |
| 88 | DI 8 | Clutch Switch | 90 | Ign 8 (Aux) | IC Spray Lamp |
| 91 | Knock 1 | Knock | 92 | An Volt 1 via jumper | MAP (factory sensor) |
| 96 | An Temp 2 | IAT (EVO IX JAP/US Only) | 99 | DI 6 | Ignition Switch |

- **Supplies**: +5V Out: 42; +14V Unreg - ECU Power: 47, 59.
- **Grounds**: Ground (Signal): 34; Ground: 46, 58, 75; Ground (TPS, MAP): 49.
- **nc**: 5, 7, 8, 10, 13, 16, 17, 19, 23, 25-27, 33, 35, 48, 51, 52, 60, 64, 65, 72-74, 76, 77, 79, 81, 82,
  84-87, 89, 93-95, 97, 98, 100.
- **On board**: On Board MAP: An Volt 1 via jumper (MAP (On Board Sensor)).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 9; 4 = DI 10; 5 = Aux 11; 6 = An Volt 11;
  7 = An Volt 8; 8 = An Temp 4; 9 = Ground (Signal); 10 = +5V Out; 11 = Aux 9; 12 = Aux 10; 13 = An Volt 6;
  14 = An Volt 7; 15 = An Volt 9; 16 = An Volt 10.
- **One channel on several pins**: Ign 4 = 30, 31; Aux 3 = 41, 63; An Volt 1 = 92, On Board MAP.

Notes:
- A jumper connects `An Volt 1` to the on-board MAP sensor or to the factory sensor on pin 92
  [help: mitsubishi_evolution_ix_pinout] [help: mitsubishi_evo_ix_map].
- `Inj 8` has hold power hardware and cannot drive an injector without modification
  [help: mitsubishi_evolution_ix_pinout].
- VVT exists on the EVO IX only: solenoid `Aux 2`, inlet cam position `DI 1`. The late JDM EVO VIII uses the same
  ECU without them [help: mitsubishi_evolution_ix_pinout].
- On the late JDM EVO VIII the spray relay is often on another pin: connect loom pin 35 to ECU pin 56
  [help: mitsubishi_lancer_evolution_ix_loom].
- The tacho output on pin 45 is derived from Trigger 1, not from an auxiliary output
  [help: mitsubishi_evolution_ix_pinout]. A tacho setting cannot scale it [assumed].
- No throttle relay, as on the EVOLink (IV-VIII): an Aux must still be assigned as `E-Throttle Relay`, without
  effect [help: mitsubishi_evolution_ix_e-throttle].

## 8. VR4Link (Mitsubishi Galant VR4)

G4X. Source of the pin data: [help: mitsubishi_galant_vr4_gen_6_pinout] [img: clip0023.gif]. Plugs 101-110, 51-68
and 1-24.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 105 | Aux 1 | Wastegate Solenoid | 108 | DI 1 | Start Signal |
| 110 | DI 5 | Ignition Switch | 51 | Inj 1 | Injection |
| 52 | Inj 2 | Injection | 53 | Aux 2 | EGR Solenoid |
| 54 | Ign 1 | Ignition 1/4 | 55 | Ign 2 | Ignition 2/3 |
| 56 | Ign 3 (Aux) | Fuel Pump Relay | 57 | Ign 4 (Aux) | Fuel Pressure Control Valve |
| 58 | Aux 8 | ISC Stepper | 59 | Aux 7 | ISC Stepper |
| 60 | Inj 3 | Injection | 61 | Inj 4 | Injection |
| 62 | Inj 5 (Aux) | Purge Solenoid | 63 | Inj 6 (Aux) | ECU Hold Power |
| 64 | Aux 3 | CE Light | 65 | Aux 4 | A/C Relay |
| 66 | Inj 6 (Aux) | ECU Hold Power | 67 | Aux 5 | ISC Stepper |
| 68 | Aux 6 | ISC Stepper | 4 | An Volt 4 | Oxy Signal |
| 5 | DI 2 | PS Switch | 7 | DI 4 | A/C Request |
| 8 | An Temp 1 | IAT | 10 | An Volt 2 | MAF Signal |
| 18 | DI 3 | Vehicle Speed | 19 | An Volt 1 | TPS Signal |
| 20 | An Temp 2 | ECT | 21 | Trig 1 | Trig 1 |
| 22 | Trig 2 | Trig 2 | | | |

- **Supplies**: +14V (Main Relay) - ECU Power: 102, 107; +5V Out: 23.
- **Grounds**: Ground (Signal): 17, 24, 101; Ground: 106.
- **nc**: 1-3, 6, 9, 11-16, 103, 104, 109.
- **On board**: On Board Map: An Volt 3.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = nc; 4 = DI 6; 5 = An Volt 5; 6 = An Volt 6;
  7 = nc; 8 = An Temp 3.
- **One channel on several pins**: Inj 6 = 63, 66.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors
  [help: mitsubishi_galant_vr4_gen_6_pinout].
- `An Volt 1` is the TPS here and `An Volt 3` the on-board MAP sensor, unlike on the EVOLink ECUs
  [help: mitsubishi_galant_vr4_gen_6_pinout].
- On some cars the idle stepper runs in reverse: swap the wires of `Aux 5` and `Aux 6` or set the stepper motor
  direction to Reverse [help: mitsubishi_galant_vr4_gen_6_known_issues].
