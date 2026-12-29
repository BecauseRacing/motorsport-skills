# Link G4X and G5: plug-in ECU pinouts 3 (Mazda and Nissan Patrol)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section of your ECU):

- 1. MX5Link (Mazda MX5 NA, GTX/GTR)
- 2. MX5 NB1
- 3. MX5 NB2
- 4. RX7Link (S6)
- 5. RX7Link (S7-8)
- 6. Nissan Y61 Gen2 (2017+) TB48

How to read the tables, shared rules, conflicts and channels with special hardware:
[plugin-pinouts.md](plugin-pinouts.md). Jumpers and installation: [plugins.md](plugins.md), sensors and throttle
conversion: [plugins-setup-2.md](plugins-setup-2.md), faults per vehicle: [plugin-issues.md](plugin-issues.md).

## 1. MX5Link (Mazda MX5 NA, GTX/GTR)

G4X. Source of the pin data: [help: mazda_miatamx5gt-x_pinout] [img: hmfile_hash_a4522aa2.png]. Plugs 1-26 (codes
2A-2Z) and 31-52 (codes 1A-1V).

Pins that depend on the vehicle:

| Pin | Link pin | MX5 1600 | MX5 1800 | GTX/GTR |
| --- | --- | --- | --- | --- |
| 1 (2Y) | Inj 3 | nc | Injection | Circuit Opening Relay |
| 4 (2S) | Aux 2 | nc | Condenser Fan Relay | Over Boost Buzzer |
| 7 (2M) | An Volt 1 | nc | TPS Signal | TPS Signal |
| 9 (2I) | Tacho Pullup | Igniter F/B | Tacho in | nc |
| 14 (2Z) | Inj 4 | nc | Injection | nc |
| 17 (2T) | Aux 5 | nc | Fuel Pump Relay | Fuel Pres Reg Solenoid |
| 18 (2R) | Aux 6 | nc | Fuel Pres Reg Solenoid | Turbo Light |
| 24 (2F) | Ground | nc | Ground (MAF) | nc |
| 35 (1M) | DI 3 | nc | Vehicle Speed | Ground |
| 37 (1I) | Aux 3 | nc | nc | FP Speed Relay |
| 38 (1G) | Ign 1 | Ignition 1/4 | Ignition 1/4 | Ignition |
| 39 (1E) | Aux 4 | CE Light | CE Light | nc |
| 44 (1R) | Aux 8 | nc | nc | Engine Fan Relay |
| 47 (1L) | Ign 4 (Aux) | nc | Engine Fan Relay | nc |
| 49 (1H) | Ign 2 | Ignition 2/3 | Ignition 2/3 | Boost Solenoid |

Pins that are the same on all three:

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 2 (2W) | Aux 1 | ISC | 3 (2U) | Inj 1 | Injection |
| 5 (2Q) | An Temp 1 | ECT | 6 (2O) | An Volt 4 | MAF |
| 10 (2G) | Trig 2 | Trig 2 | 11 (2E) | Trig 1 | Trig 1 |
| 15 (2X) | Aux 7 | Purge | 16 (2V) | Inj 2 | Injection |
| 19 (2P) | An Temp 2 | IAT (MAF) | 20 (2N) | An Volt 2 | NB O2 Sensor |
| 33 (1Q) | DI 1 | A/C Request | 40 (1C) | DI 4 | Start Signal |
| 42 (1V) | DI 5 | Neutral/Clutch Switch | 45 (1P) | DI 2 | PS Switch |
| 48 (1J) | Ign 3 (Aux) | A/C Relay | | | |

- **Supplies**: +5V Out: 8; +14V Main Relay - ECU Power: 52.
- **Grounds**: Ground (Signal): 12, 25; Ground: 13, 26.
- **nc with a named factory wire**: 21 (2L) NA6 Manual TPS Switch; 41 (1A) Constant +12V; 46 (1N) NA6 Manual TPS
  Switch.
- **nc**: 22, 23, 31, 32, 34, 36, 43, 50, 51.
- **On board**: Built in MAP: An Volt 3.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 7; 4 = DI 6; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 4; 8 = An Temp 3; 9 = Ground (Signal); 10 = +5V Out; 11 = Ign 7 (Aux); 12 = Ign 8 (Aux); 13 = DI 8;
  14 = DI 9; 15 = An Volt 10; 16 = An Volt 11.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: mazda_miatamx5gt-x_pinout].
- The manual 1.6 has no factory TPS, only idle and full throttle switches on pins 21 and 46, which the ECU does
  not read [help: mazda_miatamx5gt-x_pinout]. A fitted TPS goes to the expansion connector
  [help: maxda_piston_engines].
- On the 1.6 the fuel pump is run by the switch in the air flow meter and by the starter signal. ECU control
  needs rewiring [help: mazda_miatamx5gt-x_pinout].
- The GTX fires its four injectors in groups: `Injection Mode` = Multi-Point Group and `Active Drives` = INJ1-2
  [help: maxda_piston_engines].
- Bottom boards V1.4 and earlier are labelled wrongly at the expansion plug: `An Volt 10` and `An Volt 11` are
  printed as 9 and 10 [help: mazda_miatamx5gt-x_known_issues].
- The jumper marked for the MX5 1800 on the board is fitted for the 1800 coil packs with built-in ignitors, and
  removed (or parked on one pin) for the 1600 [help: mx5_board_switch_settings] [img: hmfile_hash_7a61bac5.png].

## 2. MX5 NB1

G4X. Source of the pin data: [help: mx5nb1_pinout] [img: hmfile_hash_217050b3.png]. Plugs 1-26 (3x), 27-42 (2x)
and 43-64 (1x).

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 (3Y) | Inj 3 | Injection | 2 (3W) | Inj 1 | Injection |
| 3 (3U) | Aux 11 | CDCV (some models) | 4 (3S) | An Volt 3 | EGR Boost Sensor (some models) |
| 5 (3Q) | Aux 4 | VICS Solenoid | 6 (3O) | Aux 1 | ISC Solenoid |
| 8 (3K) | An Volt 5 | Fuel Level (some models) | 9 (3I) | DI 1 | Clutch Switch (some models) |
| 10 (3G) | Ign 1 | Ignition | 11 (3E) | An Volt 2 | TPS |
| 14 (3Z) | Inj 4 | Injection | 15 (3X) | Inj 2 | Injection |
| 16 (3V) | Inj 5 (Aux) | Rear NB O2 Heater (some models) | 17 (3T) | Ign 6 (Aux) | EGR Boost Solenoid (some models) |
| 19 (3P) | Ign 5 (Aux) (pump jumper) | Fuel Pump Relay (Euro, Aus) | 20 (3N) | Ign 5 (Aux) (pump jumper) | Fuel Pump Relay (JDM/USA) |
| 21 (3L) | Aux 12 | Purge Solenoid | 22 (3J) | An Volt 6 | Rear NB O2 Signal (some models) |
| 23 (3H) | Ign 2 | Ignition | 27 (2O) | Aux 7 | EGR (some models) |
| 28 (2M) | Aux 5 | EGR (some models) | 29 (2K) | Aux 2 | Tacho |
| 32 (2E) | An Temp 1 | ECT | 33 (2C) | An Volt 7 | Front NB O2 Signal |
| 34 (2A) | An Volt 8 | Fuel Tank Pressure (some models) | 35 (2P) | Aux 8 | EGR (some models) |
| 36 (2N) | Aux 6 | EGR (some models) | 37 (2L) | An Volt 4 | MAF (MAF jumper) |
| 38 (2J) | Trig 1 | Crank Sensor | 39 (2H) | Trig 2 | Cam Sensor |
| 40 (2F) | Knock 1 | Knock Sensor | 41 (2D) | DI 2 | Gearbox Speed |
| 42 (2B) | An Temp 2 | IAT | 43 (1U) | Inj 6 (Aux) | Front O2 Heater (some models) |
| 44 (1S) | Aux 13 | AC Clutch | 45 (1Q) | Aux 14 | Charge Light |
| 46 (1O) | Aux 3 | Alternator Control | 47 (1M) | Inj 6 (Aux) | Front O2 Heater |
| 49 (1I) | Aux 15 | Condenser Fan | 50 (1G) | DI 3 | PS Pressure Switch |
| 51 (1E) | Inj 7 (Aux) | CE Light | 53 (1A) | Constant +12V | |
| 54 (1V) | DI 4 | Neutral Switch | 56 (1R) | Inj 8 (Aux) | Cooling Fan |
| 57 (1P) | DI 5 | AC Request | 62 (1F) | DI 6 | Brake Switch |

- **Supplies**: +14V - ISC Solenoid: 7; +5V Out: 30; +14V - ECU Power: 64.
- **Grounds**: Ground: 12, 13, 26; Ground (Signal): 24.
- **nc with a named factory wire**: 55 (1T) Alt Voltage.
- **nc**: 18, 25, 31, 48, 52, 58-61, 63.
- **On board**: MAP Sensor: An Volt 1 (MAP); E-Throttle Relay: Aux 16.
- **Expansion connector**: 1 = +14V; 2 = An Temp 4; 3 = An Temp 3; 4 = DI 9; 5 = DI 8; 6 = DI 7; 7 = Ign 4;
  8 = Ign 3.
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 12; 4 = An Volt 11; 5 = An Volt 10;
  6 = An Volt 9; 7 = Aux 10; 8 = Aux 9.
- **One channel on several pins**: Ign 5 = 19, 20; Inj 6 = 43, 47.

Notes:
- `(some models)` marks functions that only some cars have [help: mx5nb1_pinout].
- The factory MAF needs the MAF jumper, which connects a pull-down on `An Volt 4`. Remove it when the input is
  used for anything else [help: mx5nb1_pinout] [help: mx5nb1_bss].
- `Ign 5` drives the fuel pump relay on pin 19 (3P) with the pump jumper in the Euro position or on pin 20 (3N)
  in the JDM/USA position, never on both [help: mx5nb1_pinout].
- The page marks no injector drive as unusable. `Inj 5`-`Inj 8` are all in use as auxiliary outputs.
- Throttle conversion: `Aux 16` is the E-throttle relay [help: mx5nb1_mx5nb2_ethrottle].

## 3. MX5 NB2

G4X. Source of the pin data: [help: mx5nb2_pinout] [img: hmfile_hash_6bb3d851.png]. Plugs 17P (1-17), 24P (18-41)
and 31P (42-72). The numbers run from right to left.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 (2A) | Inj 1 | Injection | 2 (2D) | Inj 2 | Injection |
| 3 (2G) | Inj 3 | Injection | 4 (2J) | Inj 4 | Injection |
| 5 (2M) | Ign 5 (Aux) | Fuel Pump Relay | 7 (2B) | Aux 11 | Cooling Fan Relay |
| 8 (2E) | Aux 5 | EGR (some models) | 9 (2H) | Aux 6 | EGR (some models) |
| 10 (2K) | Aux 13 | AC Relay | 11 (2N) | Aux 4 | VTCS Solenoid (some models) |
| 12 (2Q) | Inj 7 (Aux) | ISC Solenoid | 13 (2C) | Aux 12 | Condenser Fan Relay |
| 14 (2F) | Aux 7 | EGR (some models) | 15 (2I) | Aux 8 | EGR (some models) |
| 16 (2O) | Ign 5 | Fuel Pump Relay | 17 (2R) | Ign 8 (Aux) | CE Light |
| 19 (3D) | Ign 6 (Aux) | EGR Boost Solenoid (some models) | 20 (3J) | Inj 5 (Aux) | Front NB O2 Heater |
| 21 (3M) | Aux 3 | Alternator Control | 22 (3P) | Inj 6 (Aux) | Rear NB O2 Heater (some models) |
| 23 (3U) | Aux 14 | Charge Light | 26 (3E) | Aux 15 | Charcoal Cannister (some models) |
| 27 (3H) | Main Relay (some models) | MS Only | 31 (3S) | DI 7 | Immobiliser (some models) |
| 32 (3V) | Trig 2 | Cam Sensor | 33 (3Y) | Trig 1 | Crank Sensor |
| 34 (3C) | Ign 7 (Aux) | Purge | 35 (3F) | Ign 1 | Ignition |
| 36 (3I) | Ign 2 | Ignition | 38 (3O) | Aux 2 | Tacho |
| 39 (3T) | DI 1 | Gearbox Speed | 43 (4D) | Aux 1 | VVT/WGate Sol (MS) |
| 46 (4R) | Ground/An Temp 3 (MS) | 2nd IAT (MS Only) | 51 (4B) | DI 8 | Brake Sw |
| 53 (4H) | DI 2 | Neutral Sw | 54 (4J) | DI 3 | VTCS Vacuum Sw (some models) |
| 55 (4M) | Knock 1 | Knock Sensor | 56 (4P) | An Temp 1 | ECT |
| 57 (4S) | Ignition Sw (some models) | MS Only | 58 (4V) | An Volt 2 | TPS |
| 59 (4X) | An Volt 3 | MAF (MAF jumper) | 60 (4AA) | An Volt 4 | Rear NB O2 Signal (some models) |
| 61 (4AD) | An Volt 5 | Fuel Level (some models) | 62 (4AG) | Constant +12V | |
| 63 (4C) | DI 4 | Power Steer Sw | 64 (4F) | DI 5 | AC Request |
| 65 (4I) | DI 6 | Clutch (some models) | 67 (4N) | An Temp 2 | IAT |
| 69 (4W) | An Volt 6 | Front NB O2 Signal | 70 (4AB) | An Volt 7 | Fuel Tank Pressure (some models) |
| 71 (4AE) | An Volt 8 | EGR Boost Signal (some models) | | | |

- **Supplies**: +14V - ISC Solenoid: 6; +5V Out: 44; +14V - ECU Power: 50.
- **Grounds**: Ground: 18, 25, 42; Ground (Signal): 45.
- **nc with a named factory wire**: 68 (4T) Alt Voltage.
- **nc**: 24, 28-30, 37, 40, 41, 47-49, 52, 66, 72.
- **On board**: MAP Sensor: An Volt 1 (MAP); E-Throttle Relay: Aux 16.
- **Expansion connector**: 1 = Ground (Signal); 2 = +14V Out; 3 = An Temp 4; 4 = An Temp 3; 5 = DI 10; 6 = DI 9;
  7 = Ign 3; 8 = Ign 4.
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 12; 4 = An Volt 11; 5 = An Volt 10;
  6 = An Volt 9; 7 = Aux 10; 8 = Aux 9.
- **One channel on several pins**: Ign 5 = 5, 16.

Notes:
- `(some models)` marks functions that only some cars have; MS is the turbo Mazdaspeed [help: mx5nb2_pinout]
  [help: mx5nb2_bss].
- `Aux 1` has hardware that makes it drive high side instead of low side [help: mx5nb2_pinout]. It runs the VVT
  solenoid, or the wastegate solenoid on the MS.
- Bottom boards version 04 and older do not run VVT correctly and need a repair by Link [help: mx5nb2_issues].
- The factory MAF needs the 2-pin jumper (pull-down on `An Volt 3`). The 3-pin jumper changes the pinout for the
  MS [help: mx5nb2_bss]. Pin 46 is ground, or `An Temp 3` on the MS [help: mx5nb2_pinout].
- `Ign 5` is listed on pin 5 and pin 16, both as fuel pump relay [help: mx5nb2_pinout].
- With the MS wiring `An Temp 3` is on pin 46 and on Expansion 4 [help: mx5nb2_pinout]; use one place [assumed].

## 4. RX7Link (S6)

G4X. Source of the pin data: [help: mazda_rx-7_s6-7_pinout] [img: hmfile_hash_0bcf0d70.png]. Plugs 1-26, 31-46,
51-62 and 71-92. Pin 77 is in the drawing but not in the table.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Inj 2 | Rear Primary Injector | 2 | Inj 1 | Front Primary Injector |
| 3 | Aux 1 | Boost Solenoid | 5 | Aux 2 | ISC Solenoid |
| 7 | Aux 3 | Fuel Pressure Regulator (PRC) Solenoid | 8 | Aux 5 | Metering Oil Pump (Rotary Oil Pump) |
| 9 | Aux 6 | Metering Oil Pump (Rotary Oil Pump) | 10 | Trig 2 | Trig 2 |
| 11 | Trig 1 | Trig 1 | 14 | Inj 4 | Rear Secondary Injector |
| 15 | Inj 3 | Front Secondary Injector | 21 | Aux 7 | Metering Oil Pump (Rotary Oil Pump) |
| 22 | Aux 8 | Metering Oil Pump (Rotary Oil Pump) | 32 | Knock 1 | Knock |
| 35 | An Volt 1 | TPS Signal | 36 | An Temp 2 | ECT |
| 37 | An Volt 4 | Oxygen Sensor Signal | 38 | An Volt 2 | Metering Oil Pump Position Signal |
| 41 | An Temp 1 | IAT | 45 | Inj 5 (Aux) | Engine Fan Relays |
| 52 | Inj 7 (Aux) | CAT Light (CE Light) | 62 | Aux 4 | Tacho |
| 71 | An Temp 3 | Fuel Temp | 73 | DI 2 | Clutch Switch (Some models) |
| 74 | An Volt 3 | MAP Signal | 75 | DI 1 | Vehicle Speed |
| 76 | Inj 8 (Aux) | Fuel Pump Speed Relay | 78 | Ign 3 | Ignition Front Trailing |
| 79 | DI 3 | A/C Request | 80 | DI 4 | Start Signal |
| 83 | Inj 6 (Aux) | Fuel Pump Relay | 86 | DI 5 | PS Switch |
| 87 | Ign 4 (Aux) | A/C Relay | 88 | Ign 2 | Ignition Rear Trailing |
| 89 | Ign 1 | Ignition Leading | | | |

- **Supplies**: +5V Out: 34; +14V Main Relay - ECU Power: 92.
- **Grounds**: Ground: 12, 13, 26; Ground (CAS): 23; Ground (Sensor): 25.
- **nc with a named factory wire**: 81 Constant +12V.
- **nc**: 4, 6, 16-20, 24, 31, 33, 39, 40, 42-44, 46, 51, 53-61, 72, 82, 84, 85, 90, 91.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 6; 4 = -; 5 = An Volt 5; 6 = An Volt 6;
  7 = -; 8 = -.

Notes:
- Ignition: `Ign 1` leading, `Ign 2` rear trailing, `Ign 3` front trailing. Injectors: `Inj 1` front primary,
  `Inj 2` rear primary, `Inj 3` front secondary, `Inj 4` rear secondary [help: mazda_rx-7_s6-7_pinout].
- The metering oil pump uses `Aux 5`-`Aux 8`, with its position on `An Volt 2` [help: mazda_rx-7_s6-7_pinout].
- Expansion pins 4, 7 and 8 are marked "-" [help: mazda_rx-7_s6-7_pinout].

## 5. RX7Link (S7-8)

G4X. Source of the pin data: [help: mazda_rx-7_s7-8_pinout] [img: hmfile_hash_a60d007d.png]. Letter codes: A-AJ,
3A-3AB and 4A-4AN. The drawing also has an empty plug without codes.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| C | Aux 2 | ISC Solenoid | H | Inj 7 (Aux) | Air Con Fan |
| O | Aux 1 | Boost Solenoid | Q | Inj 1 | Front Primary Injector |
| S | Aux 7 | Metering Oil Pump (Rotary Oil Pump) | U | Inj 2 | Rear Primary Injector |
| W | Aux 6 | Metering Oil Pump (Rotary Oil Pump) | Y | Inj 3 | Front Secondary Injector |
| AA | Aux 8 | Metering Oil Pump (Rotary Oil Pump) | AC | Inj 4 | Rear Secondary Injector |
| AE | Aux 5 | Metering Oil Pump (Rotary Oil Pump) | 3D | An Volt 1 | Oxygen Sensor Signal |
| 3H | An Volt 3 | Metering Oil Pump Position Signal | 3I | An Volt 2 | TPS Signal |
| 3O | Knock 1 | Knock | 3R | Trig 1 | Trig 1 |
| 3T | An Temp 3 | IAT | 3U | Trig 2 | Trig 2 |
| 3V | An Temp 1 | Fuel Temp | 3W | An Temp 2 | ECT |
| 4C | DI 6 | Start Signal | 4F | Inj 5 (Aux) | Fuel Pump Speed Relay |
| 4G | Inj 6 (Aux) | Fuel Pump Relay | 4I | Ign 4 (Aux) | Air Con Clutch |
| 4K | Aux 3 | Engine Fan | 4L | Inj 8 (Aux) | Engine Fan (High Speed) |
| 4M | Aux 4 | Tacho | 4Q | DI 3 | Vehicle Speed |
| 4S | DI 4 | Clutch Switch (Some models) | 4V | DI 1 | A/C Request |
| 4W | DI 2 | PS Switch | 4AF | Ign 3 | Ignition (Trailing Front) |
| 4AG | DI 5 | A/C Switch | 4AH | An Volt 4 | MAP Signal |
| 4AJ | Ign 2 | Ignition (Trailing Rear) | 4AN | Ign 1 | Ignition (leading) |

- **Supplies**: +5V Out: 3A; +14V (Main Relay) - ECU Power: 4A, 4E.
- **Grounds**: Ground: L, X, AB, AF, AJ; Ground (CAS): 3S; Ground (Signal): 3AB.
- **nc with a named factory wire**: 4B constant +12V.
- **nc**: A, B, D, E, F, G, I, K, M, R, AD, AH, 3B, 3C, 3E, 3F, 3G, 3K, 3M, 3Q, 3X, 3Z, 4D, 4H, 4O, 4P, 4R, 4U,
  4Y, 4AA, 4AB, 4AC, 4AE, 4AI, 4AK, 4AL, 4AM.

**Expansion, bottom board PCB V1.3 and earlier**

- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 8; 4 = DI 7; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Volt 7; 8 = An Temp 4; 9 = Ign 8; 10 = Ign 7; 11 = Ign 6; 12 = Ign 5; 13 = An Volt 9; 14 = An Volt 8;
  15 = DI 10; 16 = DI 9.

**Expansion, bottom board PCB V1.4**

- **On board**: E-Throttle Relay: Aux 16.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 8; 4 = An Volt 7; 5 = An Volt 6;
  6 = An Volt 5; 7 = Aux 10; 8 = Aux 9; 9 = Ground (Signal); 10 = +5V Out; 11 = Ign 8; 12 = Ign 7; 13 = Ign 6;
  14 = Ign 5; 15 = An Volt 10; 16 = An Volt 9; 17 = Ground (Signal); 18 = +5V Out; 19 = An Volt 12;
  20 = An Volt 11; 21 = An Temp 4; 22 = DI 11; 23 = DI 8; 24 = DI 7.

Notes:
- Ignition: `Ign 1` leading, `Ign 2` rear trailing, `Ign 3` front trailing. Injector order is the same as on the
  S6 [help: mazda_rx-7_s7-8_pinout].
- The metering oil pump uses `Aux 5`-`Aux 8`, with its position on `An Volt 3` (S6: `An Volt 2`)
  [help: mazda_rx-7_s7-8_pinout].
- **Conflict**: the throttle page says that `Aux 9` and `Aux 10` are not exposed
  [help: mazda_rx-7_s7-8_e-throttle]; the pinout has them on expansion pins 7 and 8 of bottom board V1.4, with a
  relay on `Aux 16` [help: mazda_rx-7_s7-8_pinout]. The throttle page probably describes V1.3 and earlier
  [assumed].

## 6. Nissan Y61 Gen2 (2017+) TB48

G5. Source of the pin data: [help: tb48_pnp_pinout] [img: hmfile_hash_cca536fd.png]. Plugs 1-32, 33-80 and
81-112, numbered in columns. The 26-pin expansion plug is drawn looking into the header, pins 1-13 on top
[img: hmfile_hash_3c1089ee.png].

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | E-Throttle +14V | From E-Throttle Relay | 5 | Aux 9 | E-Throttle+ |
| 6 | Aux 10 | E-Throttle- | 7 | Aux 14 | NB O2 Heater Bank 2 |
| 8 | Aux 13 | NB O2 Heater Bank 1 | 9 | Aux 15 | VCT Cam Solenoid |
| 10 | Aux 16 | VIAS Solenoid | 11 | Internal Hold Power | |
| 13 | Aux 2 | Evap Purge | 17 | Aux 1 | Fuel Pump Relay |
| 18 | Ign 8 (Aux) | E-Throttle Relay | 23 | Ign 7 (Aux) | Rear AC Relay |
| 25 | Inj 4 | Injection | 26 | Inj 3 | Injection |
| 29 | Inj 2 | Injection | 30 | Inj 1 | Injection |
| 31 | Inj 5 | Injection | 32 | Inj 6 | Injection |
| 37 | An Volt 8 | TPS (Main) | 38 | An Volt 9 | TPS (Sub) |
| 45 | An Temp 1 | ECT | 49 | An Volt 2 | PS Pressure |
| 50 | An Volt 3 | NB O2 Signal Bank 1 | 51 | An Volt 4 | NB O2 Signal Bank 2 |
| 53 | An Volt 5 | MAF | 54 | Knock 1 | |
| 57 | An Temp 2 | IAT | 58 | Knock 2 | |
| 62 | An Volt 1 | AC Pressure | 63 | Ign 2 | Ignition |
| 64 | Ign 5 | Ignition | 65 | Ign 6 | Ignition |
| 66 | Ign 1 | Ignition | 67 | Trig 1 | Cam Sensor 360 Tooth |
| 69 | Trig 2 | Cam Sensor 6 Tooth | 71 | Ign 4 | Ignition |
| 72 | Ign 3 | Ignition | 81 | An Volt 7 | APS (Main) |
| 82 | An Volt 6 | APS (Sub) | 85 | An Volt 10 | Cruise Control Switches |
| 86 | DI 2 | Neutral/Park Switch | 88 | K-Line 1 | Data Link |
| 89 | DI 3 | Brake Switch | 93 | Ignition Switch | |
| 97 | CAN 2 Low | OE CAN bus | 98 | CAN 2 High | OE CAN bus |
| 101 | DI 5 | Start Signal | 102 | DI 6 | Brake/Clutch Switch |

- **Supplies**: +5V Out - A/C Pressure Supply: 43; +5V Out - PS Pressure Supply: 46; +5V Out - TPS Supply: 47;
  +12V Hot: 61; +5V Out: 83, 87; +14V ECU Power - From Main Relay: 105.
- **Grounds**: Ground: 16, 20, 107, 108, 111, 112; Ground (Sensor) - Crank Position Ground: 24; Ground (Sensor) -
  TPS Ground: 36; Ground (Sensor) - A/C Pressure Ground: 40; Ground (Sensor) - PS Pressure Ground: 48; Ground
  (Sensor) - NB O2 Signal B1 Ground: 52, 55; Ground (Sensor) - MAF Ground: 56; Ground (Sensor) - Cam Sensor
  Ground: 59; Ground (Sensor) - ECT Ground: 60; Ground (Sensor) - Knock Ground Bank 1: 76; Ground (Sensor) -
  Knock Ground Bank 2: 80; Ground (Sensor) - APS (Main) Ground: 84; Ground (Sensor) - Cruise Switch Ground: 92;
  Ground (Sensor) - APS (Sub) Ground: 100.
- **nc with a named factory wire**: 28 Crank Position Sensor.
- **nc**: 2-4, 12, 14, 15, 19, 21, 22, 27, 33-35, 39, 41, 42, 44, 68, 70, 73-75, 77-79, 90, 91, 94-96, 99, 103,
  104, 106, 109, 110.
- **Expansion connector**: 1 = WB1 APE; 2 = WB1 MES; 3 = WB1 Heat; 4 = Ground (Signal); 5 = CAN 1 High;
  6 = Aux 11; 7 = An Volt 12; 8 = An Volt 14; 9 = An Volt 16; 10 = An Temp 3; 11 = Aux 3; 12 = Aux 4; 13 = Aux 5;
  14 = WB1 IPE; 15 = WB1 RE; 16 = +12V (WB1); 17 = +5V Out; 18 = CAN 1 Low; 19 = Aux 12; 20 = An Volt 13;
  21 = An Volt 15; 22 = An Temp 4; 23 = DI 1; 24 = DI 4; 25 = Inj 7 (Aux); 26 = Inj 8 (Aux).

Notes:
- The internal MAP sensor is on `An Volt 11` (4 bar) [help: tb48_pnp_pinout] [help: tb48_map].
- `An Volt 10` (pin 85) has a 1 kOhm pull-up to 5 V [help: tb48_pnp_pinout].
- CAN 1 is in the expansion plug and in the 4-pin WEiPU connector [help: tb48_pnp_pinout]. CAN 2 is the vehicle
  bus.
- A/C request, fans and A/C clutch run over the vehicle CAN (request = `CAN DI 1`) [help: tb48_pnp_can].
- The internal wideband controller (WB1 pins) is for an LSU 4.9; set `Lambda Sensor Controller` to Internal
  [help: tb48_pnp_wideband].
- The throttle relay is `Ign 8`. A second throttle can use `Aux 11` and `Aux 12` [help: tb48_pnp_e-throttle].
- Pins 52 and 55 are both called "NB O2 Signal B1 Ground" [help: tb48_pnp_pinout]; one is probably bank 2
  [assumed].
