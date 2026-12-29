# Link G4X and G5: plug-in ECU pinouts 4 (Nissan Z, GTS, GTR, R34 GTT, S13-S15)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section of your ECU):

- 1. 300ZLink (Nissan 300ZX Z32)
- 2. 350ZLink (Nissan 350Z)
- 3. GTRLink (Nissan GTS and GTR)
- 4. GTTLink (Nissan R34 GTT)
- 5. S13Link (Nissan long header, CA18DET and S14 SR20DET)
- 6. S15Link (Nissan SR20 short header)

How to read the tables, shared rules, conflicts and channels with special hardware:
[plugin-pinouts.md](plugin-pinouts.md). Jumpers and installation: [plugins.md](plugins.md), sensors and throttle
conversion: [plugins-setup-2.md](plugins-setup-2.md), faults per vehicle: [plugin-issues.md](plugin-issues.md).

## 1. 300ZLink (Nissan 300ZX Z32)

G4X. Source of the pin data: [help: nissan_300zx_z32_pinout] [img: hmfile_hash_661fcf1b.png]. Plug halves
101-116, 1-20, 21-40 and 41-60. The table is for PCB V1.1.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 101 | Inj 1 | Injection | 103 | Inj 3 | Injection |
| 104 | Aux 2 | Fuel Pump Control 1 | 105 | Inj 5 | Injection |
| 110 | Inj 2 | Injection | 112 | Inj 4 | Injection |
| 113 | Aux 8 | CAM Solenoids | 114 | Inj 6 | Injection |
| 1 | Ign 1 | Ignition | 2 | Ign 2 | Ignition |
| 3 | Ign 3 | Ignition | 4 | Aux 6 | ISC Solenoid |
| 6 | Inj 8 (Aux) | Engine Fans | 7 | Aux 4 | Tacho |
| 9 | Aux 3 | A/C Out | 11 | Ign 4 | Ignition |
| 12 | Ign 5 | Ignition | 13 | Ign 6 | Ignition |
| 16 | ECCS Relay Control | Pulls to ground when Ign is on | 18 | Inj 7 (Aux) | Fuel Pump Relay |
| 19 | Inj 8 (Aux) | Engine Fans | 23 | Knock 1 | Knock |
| 25 | Aux 1 | Wastegate Solenoid | 27 | An Volt 2 | AFM Signal |
| 28 | An Temp 1 | ECT | 29 | An Volt 6 | Oxygen Sensor Bank 2 |
| 32 | Aux 7 | CE Light | 34 | An Volt 5 | Power Steer Switch |
| 35 | Aux 5 | Fuel Pump Control 2 | 36 | An Temp 2 | Fuel Temp |
| 38 | An Volt 3 | TPS | 41 | Trig 2 | Trig 2 |
| 42 | Trig 1 | Trig 1 | 43 | DI 2 | Start Signal |
| 44 | DI 4 | Neutral Switch | 45 | Ignition Switch | Control ECCS Relay output |
| 46 | DI 1 | A/C Request | 51 | Trig 2 | Trig 2 |
| 52 | Trig 1 | Trig 1 | 53 | DI 3 | Vehicle Speed |
| 55 | An Volt 4 | Oxygen Sensor Bank 1 | 56 | TPS Out | |

- **Supplies**: + 5V: 48, 57; +14V ECCS Relay - ECU Power: 49, 59.
- **Grounds**: Ground: 10, 20, 107, 108, 116; Ground (O2 Heater): 115; Ground (AFM): 26; Ground (Signal): 30, 50,
  60.
- **nc with a named factory wire**: 109 +12V ECCS; 58 +12V constant.
- **nc**: 5, 8, 14, 15, 17, 21, 22, 24, 31, 33, 37, 39, 40, 47, 54, 102, 106, 111.
- **On board**: Internal MAP: An Volt 1 (MAP).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = An Volt 8; 6 = An Volt 7;
  7 = An Temp 3; 8 = An Temp 4; 9 = Ground (Signal); 10 = +5V Out; 11 = Ign 7; 12 = Ign 8; 13 = DI 7; 14 = DI 8;
  15 = An Volt 9; 16 = An Volt 10.
- **One channel on several pins**: Inj 8 = 6, 19; Trig 2 = 41, 51; Trig 1 = 42, 52.

Notes:
- `Inj 7` (fuel pump relay) and `Inj 8` (fans) are auxiliary outputs here. The page has no remark about their
  injector hardware.
- The page gives `Aux 2` "Fuel Pump Control 1" and `Aux 5` "Fuel Pump Control 2" next to the relay on `Inj 7`
  [help: nissan_300zx_z32_pinout].
- With a GTRLink fitted to a JDM 300ZX another pin set and firing order apply; see [plugins.md](plugins.md)
  [help: nissan_300zx].

## 2. 350ZLink (Nissan 350Z)

G4X. Source of the pin data: [help: nissan_350z_pinout] [img: hmfile_hash_4df72f87.png]. Two plugs: 1-81 and
82-121.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 2 | Aux 7 | O2 Heater LF | 3 | +14V (Aux 9/10 supply) | EThrottle Power |
| 4 | Aux 10 | Ethrottle Motor - | 5 | Aux 9 | Ethrottle Motor + |
| 8 | Aux 5 | VVT Solenoid Bank 1 Exhaust | 9 | Aux 3 | VVT Solenoid Bank 2 Exhaust |
| 10 | Aux 2 | VVT Solenoid Bank 1 Inlet | 11 | Aux 1 | VVT Solenoid Bank 2 Inlet |
| 12 | DI 7 | Power Steer Pressure | 13 | Trig 1 | Trig 1 |
| 14 | DI 1 | Cam Position Bank 1 Inlet | 15 | Knock 1 | Knock |
| 16 | An Volt 11 | Narrowband O2 LF | 21 | Inj 5 | Injection |
| 22 | Inj 3 | Injection | 23 | Inj 1 | Injection |
| 24 | Aux 6 | O2 Heater RF | 32 | An Volt 12 | Evap Pressure |
| 33 | Trig 2 | Trig 2 | 34 | An Temp 2 | IAT (MAF) |
| 35 | An Volt 10 | Narrowband O2 RF | 40 | Inj 6 | Injection |
| 41 | Inj 4 | Injection | 42 | Inj 2 | Injection |
| 45 | Aux 13 | Evaporator Canister Vent (2) | 50 | An Volt 2 | TPS (Main) |
| 51 | An Volt 3 | MAF | 53 | DI 2 | Cam Position Bank 2 Exhaust |
| 60 | Ign 5 | Ignition | 61 | Ign 3 | Ignition |
| 62 | Ign 1 | Ignition | 69 | An Volt 4 | TPS (Sub) |
| 70 | An Volt 7 | AC Pressure | 72 | DI 3 | Cam Position Bank 1 Exhaust |
| 73 | An Temp 1 | ECT | 79 | Ign 6 | Ignition |
| 80 | Ign 4 | Ignition | 81 | Ign 2 | Ignition |
| 86 | CAN2 L | OEM CAN | 94 | CAN2 H | OEM CAN |
| 98 | An Volt 5 | APS (Sub) | 99 | An Volt 1 | Cruise Control Switch |
| 101 | DI 4 | Brake Switch NO | 102 | DI 5 | Park/Neutral Switch |
| 104 | Ign 7 (Aux) | EThrottle Relay | 106 | An Volt 6 | APS (Main) |
| 107 | An Temp 3 | Fuel Tank Temperature | 108 | DI 6 | Brake Switch NC |
| 109 | DI 10 | Ignition Switch | 111 | Ign 8 | ECU Relay Control |
| 113 | Aux 11 | Fuel Pump Relay | 117 | Aux 12 | Evaporator Canister Vent |

- **Supplies**: +5V Out (TPS): 47; +5V Out (EVAP Pressure): 48; +5V Out (AC Pressure): 49; +5V Out (PS Pressure):
  68; +5V Out (Accel Position): 90, 91; +14V from ECM Relay - ECU Power: 119, 120.
- **Grounds**: Ground: 1, 115, 116; Ground (TPS): 66; Ground (Signal): 67, 82, 83; Ground (O2 Signal): 78.
- **nc**: 6, 7, 17-20, 25-31, 36-39, 43, 44, 46, 52, 54-59, 63-65, 71, 74-77, 84, 85, 87-89, 92, 93, 95-97, 100,
  103, 105, 110, 112, 114, 118, 121.
- **On board**: On Board MAP: An Volt 9 (MAP).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = Aux 15; 4 = Aux 14; 5 = DI 8; 6 = DI 9; 7 = nc;
  8 = An Volt 8; 9 = Ground (Signal); 10 = +5V Out; 11 = Aux 8; 12 = Aux 16; 13 = nc; 14 = DI 11; 15 = nc;
  16 = An Temp 4.

Notes:
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: nissan_350z_pinout].
- A/C request, engine fans and A/C clutch are not on pins: they run over the vehicle CAN on CAN 2 (request =
  `CAN DI 1`) [help: nissan_350z_can_plugin]. Assign the fans to unused virtual auxiliaries.
- Vehicle list from the compatibility page; the HR engine is not supported [help: nissan_350z_compatibility].
- The throttle is factory, relay on `Ign 7` [help: nissan_350z_e-throttle].
- Heaters of the two rear O2 sensors do not work on cars with four sensors. Factory front sensors of the
  wideband type are not read; an aftermarket wideband with a 0-5 V output is the suggested fix
  [help: nissan_350z_known_issues].

## 3. GTRLink (Nissan GTS and GTR)

G4X. Source of the pin data: [help: nissan_gtsgtr_pinout] [img: hmfile_hash_65f3ef47.png]. Plug halves 101-116,
1-20, 21-40 and 41-60.

Main header (same on both versions except as listed under "Bottom board V1.6 and earlier"):

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 101 | Inj 1 | Injection | 103 | Inj 3 | Injection |
| 104 | Aux 2 | FP Speed 1 | 105 | Inj 2 | Injection |
| 106 | Aux 1 | FP Speed 2 (GTR Only) | 110 | Inj 5 | Injection |
| 112 | Inj 6 | Injection | 113 | Aux 1 | VTC Cam Solenoid (S2 RB25) |
| 114 | Inj 4 | Injection | 1 | Ign 1 | Ignition |
| 2 | Ign 5 | Ignition | 3 | Ign 3 | Ignition |
| 4 | Inj 7 (Aux) | ISC Solenoid | 6 | Inj 8 (Aux) | Fan Relay (GTR Only) |
| 7 | Aux 4 | Tacho | 8 | Ignition Switch Input (R34 Euro) | Controls Pin 16 |
| 9 | Ign 8 (Aux) | A/C Out | 11 | Ign 6 | Ignition |
| 12 | Ign 2 | Ignition | 13 | Ign 4 | Ignition |
| 16 | ECCS Relay Control | Pulls to ground when Ign is on | 17 | Inj 1 | R34 GTR Trip Computer Tacho |
| 18 | Aux 6 | FP Relay | 19 | DI 1 | Power Steer Switch |
| 23 | Knock 1 | Knock | 24 | Knock 2 | Knock |
| 25 | Aux 8 | WG Solenoid (GTR and RB25DET) | 27 | An Volt 4 | AFM Signal (GTR Rear) |
| 28 | An Temp 1 | ECT | 29 | An Volt 6 | Oxy Signal (Front) |
| 32 | Aux 7 | CE Light | 35 | An Volt 5 | AFM Signal (Front) (GTR Only) |
| 36 | An Temp 2 | Factory IAT (GTR Only) | 38 | An Volt 3 | TPS (Main) |
| 41 | Trig 2 | swapped via switch | 42 | Trig 1 | swapped via switch |
| 43 | DI 2 | Start Signal | 44 | DI 8 | Neutral Switch |
| 45 | 12V Ignition Switch Input | Controls Pin 16 | 46 | DI 4 | A/C In |
| 51 | Trig 2 | swapped via switch | 52 | Trig 1 | swapped via switch |
| 53 | DI 3 | Vehicle Speed | 54 | DI 7 | Idle Switch |
| 55 | An Volt 9 | Oxy Signal (Rear) (GTR Only) | 56 | TPS Out | Required by 4wd system |

- **Supplies**: +5V Out: 48; +14V ECCS Relay - ECU Power: 49, 59; +5V Out (TPS Idle Sw): 57; +12V constant - ISC
  Flywheeling: 58.
- **Grounds**: Ground: 10, 20, 107, 108, 116; Ground (O2 Heater): 115; Ground (AFM): 26; Ground (Signal): 30, 50,
  60; Ground (AFM Front) - GTR Only: 34.
- **nc with a named factory wire**: 109 +12V from ECCS Relay.
- **nc**: 5, 14, 15, 21, 22, 31, 33, 37, 39, 40, 47, 102, 111.
- **One channel on several pins**: Inj 1 = 101, 17; Aux 1 = 106, 113; Trig 2 = 41, 51; Trig 1 = 42, 52.

**Bottom board V1.7 onwards**

- **On board**: On Board MAP: An Volt 1 (MAP); E-Throttle Relay: Aux 12.
- **E-throttle connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 7; 4 = An Volt 11; 5 = An Volt 10;
  6 = An Volt 8; 7 = Aux 10; 8 = Aux 9.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = Aux 3; 4 = DI 5; 5 = DI 6; 6 = An Volt 12;
  7 = An Temp 3; 8 = An Temp 4.

**Bottom board V1.6 and earlier**

- Pin 9: Aux 3 (A/C Out) instead of Ign 8 (Aux) (A/C Out).
- **On board**: On Board MAP: An Volt 1 (MAP).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = An Volt 8; 6 = An Volt 2;
  7 = An Temp 3; 8 = An Temp 4; 9 = Ground (Signal); 10 = +5V Out; 11 = Ign 7; 12 = Ign 8; 13 = DI 9; 14 = DI 10;
  15 = An Volt 10; 16 = Aux 11.

Notes:
- RB20DE and RB20DET looms have injectors 4 and 6 swapped. Correct it at the ECU header or the injector sub loom
  plug [help: nissan_gtsgtr_pinout].
- `Aux 1` is on pin 106 (GTR fuel pump speed 2) and pin 113 (S2 RB25 VTC solenoid): one function per car
  [help: nissan_gtsgtr_pinout].
- `Inj 7` has a diode to 12 V and is not suitable for injectors [help: nissan_gtsgtr_pinout].
- Triggers on 41/42 and 51/52 are swapped with DIP switches; the R34 GTR has the opposite polarity
  [help: nissan_gtsgtr_ecu_bss].
- `TPS Out` (pin 56) feeds the 4WD and automatic controllers: jumper 1:1 for manual cars, 2:3 for automatic, on
  bottom PCB V1.2 and later [help: nissan_gtsgtr_ecu_bss].
- R34 GTR on boards before V1.7: the A/C relay is hot fed and back feeds through `Aux 3` on pin 9
  [help: nissan_gtsgtr_known_issues]. V1.7 moves A/C out to `Ign 8`, so a map from the older board needs that
  change [assumed].
- **Conflict**: the pinout has the front AFM on `An Volt 5` and the front O2 signal on `An Volt 6`
  [help: nissan_gtsgtr_pinout]; the MAP sensor page puts the front AFM on `An Volt 6` [help: nissan_gtsgtr__map].
- On V1.7 and V1.8 bottom boards the print next to the expansion port says `An Volt 2` for one pin; it is
  `An Volt 12` [help: nissan_gtsgtr_known_issues].
- The page assigns `Knock 1` and `Knock 2` to pins 23 and 24 but not to cylinder groups.

## 4. GTTLink (Nissan R34 GTT)

G4X. Source of the pin data: [help: nissan_r34_gts_pinout] [img: r34_pinout.png]. Plug halves 101-124, 1-19,
20-43 and 44-80. Pin 6 has an empty row.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 101 | Inj 1 | Injection | 103 | Inj 3 | Injection |
| 104 | Aux 1 | Intake Solenoid / WG Solenoid (R34 RB25DET) | 105 | Inj 2 | Injection |
| 107 | Aux 5 | Air Jet Swirl Solenoid (RB20DE Only) | 108 | An Temp 4 | |
| 110 | Inj 5 | Injection | 111 | Aux 5 | FP Speed (RB25DET Only) |
| 112 | Inj 6 | Injection | 114 | Inj 4 | Injection |
| 117 | Aux 6 | VTC Cam Solenoid | 118 | Aux 7 | Oxy Heater |
| 1 | Ign 1 | Ignition | 2 | Ign 5 | Ignition |
| 3 | Ign 3 | Ignition | 4 | ECCS Relay Control | Pulls to ground when Ign is on |
| 5 | Aux 3 | Tacho (20% Duty Cycle) | 7 | Ign 6 | Ignition |
| 8 | Ign 2 | Ignition | 9 | Ign 4 | Ignition |
| 11 | Aux 4 | ISC Solenoid | 13 | Aux 2 | FP Relay |
| 14 | Inj 7 (Aux) | A/C Clutch | 17 | Aux 8 | CE Light |
| 20 | DI 2 | Start Signal | 21 | DI 3 | A/C In |
| 23 | An Volt 4 | TPS(Main) | 24 | Ignition Switch (+12V) | Used for Fan Flywheeling |
| 26 | DI 1 | Power Steer Switch | 29 | DI 4 | Vehicle Speed |
| 31 | 12V Ignition Sw Input | Controls Pin 4 | 44 | Trig 2 | Trig 2 |
| 45 | Trig 2 | Trig 2 | 46 | Trig 1 | Trig 1 |
| 47 | An Volt 3 | Factory MAP Signal (RB25DET Only) | 50 | An Volt 2 | Oxy Signal |
| 54 | An Volt 1 | MAF Signal | 56 | An Temp 1 | ECT |
| 62 | Knock 2 | Knock | 63 | Knock 1 | Knock |
| 78 | Inj 8 (Aux) | A/C Fan (RB25DE and RB25DET) | | | |

- **Supplies**: +12V constant - AC Clutch Relay Flywheeling: 109; +5V Out: 48; +14V (Main Relay) - ECU Power: 67,
  72.
- **Grounds**: Ground: 25, 116, 124; Ground (Signal): 43; Ground (MAF): 55.
- **nc with a named factory wire**: 37 4wd TPS Out (Not Connected); 80 +12V constant.
- **nc**: 10, 12, 15, 16, 18, 19, 22, 27, 28, 30, 32-36, 38-42, 49, 51-53, 57-61, 64-66, 68-71, 73-77, 79, 102,
  106, 113, 115, 119-123.
- **Blank on the page**: 6.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 2; 8 = An Temp 3; 9 = Ground (Signal); 10 = +5V Out; 11 = DI 7; 12 = DI 8; 13 = An Volt 10;
  14 = An Volt 9; 15 = Ign 7; 16 = Ign 8.
- **One channel on several pins**: Aux 5 = 107, 111; Trig 2 = 44, 45.

Notes:
- `Aux 5` is on pin 107 (RB20DE swirl solenoid) and pin 111 (RB25DET pump speed): one function per car
  [help: nissan_r34_gts_pinout].
- Tacho duty cycle: 20% for RB20DE and RB25DE, 70% for RB25DET [help: nissan_r34_gts_pinout]. The table text
  shows only 20%.
- `An Volt 1` is the MAF here and `An Volt 3` the factory MAP sensor (RB25DET only). The page lists no on-board
  MAP sensor [help: nissan_r34_gts_pinout].
- Pin 37, the 4WD TPS output, is not connected [help: nissan_r34_gts_pinout]. 4WD cars other than the GTR are not
  supported [help: nissan_r34_gts_known_issues].

## 5. S13Link (Nissan long header, CA18DET and S14 SR20DET)

G4X. Source of the pin data: [help: nissan_srca_long_header_pinout] [img: hmfile_hash_f5d4b298.jpg]. Plug halves
101-116, 1-20, 21-40 and 41-60.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 101 | Inj 1 | Injection | 103 | Inj 3 | Injection |
| 106 | Inj 5 (Aux) | ISC Solenoid | 110 | Inj 2 | Injection |
| 112 | Inj 4 | Injection | 113 | Aux 5 | VTC Cam Solenoid (S14 SR20DET) |
| 1 | Ign 1 | Ignition | 2 | Ign 2 | Ignition |
| 3 | Ign 3 | Ignition | 4 | Inj 5 (Aux) | ISC Solenoid |
| 5 | Aux 1 | Boost Solenoid (S13 CA18DET Only) | 6 | Inj 6 (Aux) | A/C Out |
| 7 | Aux 2 | Tacho | 8 | Aux 3 | Intake Runner Control (S13 CA18DET) |
| 9 | Inj 6 (Aux) | A/C Out | 11 | Ign 3 or 4 (via J1) | Ignition |
| 12 | Ign 4 | Ignition | 16 | ECCS Relay Control | Pulls to ground when Ign is on |
| 18 | Aux 4 | Fuel Pump Relay | 19 | Aux 3 | Engine Fan (Low Speed) (S14 SR20DET) |
| 23 | Knock 1 | Knock | 25 | Aux 6 | Boost Solenoid (S14 SR20DET) |
| 27 | An Volt 4 | AFM Signal | 28 | An Temp 1 | ECT |
| 29 | An Volt 1 | Oxy Signal | 32 | Aux 7 | CE Light (S14 SR20DET) |
| 33 | Aux 8 | Cat Light / Engine Fan (High) (S14 SR20DET) | 34 | DI 1 | Power Steer Switch (S14 SR20DET) |
| 35 | An Volt 2 | MAP (Factory Sensor) (S14 SR20DET) | 38 | An Volt 5 | TPS |
| 41 | Trig 2 | Trig 2 | 42 | Trig 1 | Trig 1 |
| 43 | DI 3 | Start Signal | 45 | 12V Ignition Sw Input | Controls Pin 16 |
| 46 | DI 4 | A/C In | 51 | Trig 2 | Trig 2 |
| 52 | Trig 1 | Trig 1 | 53 | DI 2 | Vehicle Speed |
| 55 | An Temp 2 | Factory IAT (some S13 CA18DET) | | | |

- **Supplies**: +12V constant - ISC Flywheeling: 109; +5V Out: 48; +14V ECCS Relay - ECU Power: 49, 59.
- **Grounds**: Ground: 10, 20, 107, 108, 116; Ground (O2 Heater): 115; Ground (AFM): 26; Ground (Signal): 30, 50,
  60.
- **nc**: 13-15, 17, 21, 22, 24, 31, 36, 37, 39, 40, 44, 47, 54, 56-58, 102, 104, 105, 111, 114.
- **On board**: On Board MAP: An Volt 3 (MAP).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = DI 7; 6 = An Volt 6;
  7 = An Temp 4; 8 = An Temp 3; 9 = Ign 5; 10 = Ign 6; 11 = Ign 7; 12 = Ign 8; 13 = An Volt 8; 14 = An Volt 9;
  15 = An Volt 10; 16 = An Volt 11.
- **One channel on several pins**: Inj 5 = 106, 4; Ign 3 = 3, 11; Inj 6 = 6, 9; Aux 3 = 8, 19; Trig 2 = 41, 51;
  Trig 1 = 42, 52.

Notes:
- Jumper J1 decides whether pin 11 is `Ign 3` or `Ign 4`: position S13 for CA18, S14 for SR20. The wrong position
  gives no or wrong spark on cylinders 3 and 4 [help: nissan_srca_long_header_pinout]
  [help: nissan_srca_long_header_ecu_bss].
- `Aux 3` is on pin 8 (CA18DET runner control) and pin 19 (S14 low speed fan): one function per car
  [help: nissan_srca_long_header_pinout].
- The boost solenoid is `Aux 1` on the S13 CA18DET and `Aux 6` on the S14 SR20DET
  [help: nissan_srca_long_header_pinout].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors
  [help: nissan_srca_long_header_pinout].

## 6. S15Link (Nissan SR20 short header)

G4X. Source of the pin data: [help: nissan_sr_short_header_pinout] [img: hmfile_hash_af254edb.jpg]. Plug halves
101-116, 1-14, 15-30 and 31-48.

**Jumpers 94-02: "1994 - 2002 (S13 Type-X, S14 and S15)".** Pins that depend on the vehicle:

| Pin | Link pin | S15 | S14/N14 distributed | S14 multi-coil | S13 Type-X |
| --- | --- | --- | --- | --- | --- |
| 102 | Aux 6 | nc | VVL Cam Lift (SR16VE) | Wastegate Solenoid | EGR |
| 104 | Aux 5 | Fuel Pump Relay (note 1) | Fuel Pump Relay (note 1) | - | Fuel Pump Relay (note 1) |
| 105 | Inj 5 (Aux) | Purge / VTC Cam | - | EGR Solenoid | Fuel Pump Control |
| 106 | Inj 6 (Aux) | Fuel Pump Relay (note 1) | Fuel Pump Relay (note 1) / VVL Cam Lift Solenoid (SR16VE) | Fuel Pump Relay | AC / Clutch |
| 111 | Aux 7 | Oxy Heater | Oxy Heater / Wastegate Solenoid | Oxy Heater | Wastegate Solenoid |
| 114 | Aux 8 | VTC Cam / Purge | Purge Solenoid | VTC Cam Solenoid | - |
| 115 | Inj 8 (Aux) | Wastegate Solenoid | - | - | - |

Pins that are the same on all four:

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 101 | Inj 1 | Injection | 103 | Inj 3 | Injection |
| 110 | Inj 2 | Injection | 112 | Inj 4 | Injection |
| 113 | Inj 7 (Aux) | ISC Solenoid | 1 | Ign 1 | Ignition |
| 2 | Aux 2 | Tacho | 3 | Ign 2 | Ignition (Coil on plug engines) |
| 4 | ECCS Relay Control | Pulls to ground when Ign is on | 5 | Ign 3 | Ignition (Coil on plug engines) |
| 9 | Aux 1 | A/C Fan (Engine Fan) | 10 | Aux 1 | A/C Fan (Engine Fan) |
| 11 | Aux 3 | A/C Clutch | 15 | An Temp 2 | Spare |
| 16 | An Volt 4 | AFM Signal (J8 jumper attaches a 1kOhm pullup) | 18 | An Temp 1 | ECT |
| 19 | An Volt 1 | Oxy Signal | 20 | An Volt 2 | TPS (Main) |
| 22 | Trig 2 | Trig 2 (Trig 1 via dip switch) | 24 | Aux 4 | CE Lamp |
| 25 | Ign 4 | Ignition (Coil on plug engines) | 27 | Knock 1 | Knock |
| 30 | Trig 2 | Trig 2 (Trig 1 via dip switch) | 31 | Trig 1 | Trig 1 (Trig 2 via dip switch) |
| 32 | DI 5 | Vehicle Speed | 34 | DI 2 | Start Signal |
| 35 | DI 4 | Neutral Switch | 36 | 12V Ignition Sw Input | Controls Pin 4 |
| 40 | Trig 1 | Trig 1 (Trig 2 via dip switch) | 41 | DI 1 | A/C In |
| 43 | DI 3 | Power Steer Switch | | | |

- **Supplies**: +12V constant - ISC Flywheeling: 109; +5V Out: 37; +14V ECCS Relay - ECU Power: 38, 47.
- **Grounds**: Ground: 6, 13, 39, 48, 107, 108, 116; Ground (AFM): 17; Ground (Signal): 21, 29.
- **nc**: 7, 8, 12, 14, 23, 26, 28, 33, 42, 44-46.
- **One channel on several pins**: Aux 1 = 9, 10; Trig 2 = 22, 30; Trig 1 = 31, 40.

**Jumpers 91-93: "1991 - 1993 (S13)".** Pins wired to another channel than with jumpers 94-02:

| Pin | 91-93 | Function on the page | 94-02 |
| --- | --- | --- | --- |
| 2 | Ign 2 | Ignition (Coil on plug engines) | Aux 2 (Tacho) |
| 3 | Aux 2 | Tacho | Ign 2 (Ignition (Coil on plug engines)) |
| 5 | nc | | Ign 3 (Ignition (Coil on plug engines)) |
| 8 | Ign 3 | Ignition (Coil on plug engines) | nc |
| 9 | Ign 4 | Ignition (Coil on plug engines) | Aux 1 (A/C Fan (Engine Fan)) |
| 10 | nc | | Aux 1 (A/C Fan (Engine Fan)) |
| 25 | Aux 1 | Ignition (Coil on plug engines) | Ign 4 (Ignition (Coil on plug engines)) |
| 36 | Ignition Switch | Controls ECCS Relay Output | 12V Ignition Sw Input (Controls Pin 4) |

Pins 101-116 use the same channels; the page words these functions differently for 91-93:

| Pin | Link pin | S14/N14 distributed | S14 multi-coil | S13 |
| --- | --- | --- | --- | --- |
| 111 | Aux 7 | Oxy Heater / Wastegate | Oxy Heater | Wastegate Solenoid |
| 115 | Inj 8 (Aux) | Spare | Spare | Spare |

**Expansion, bottom board V1.8 onwards**

- **On board**: On Board MAP: An Volt 3; E-Throttle Relay: Aux 12.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 5; 4 = An Volt 6; 5 = An Volt 7;
  6 = An Volt 8; 7 = Aux 9; 8 = Aux 10; 9 = Ground (Signal); 10 = +5V Out; 11 = Aux 11; 12 = DI 6; 13 = DI 7;
  14 = An Volt 9; 15 = An Temp 3; 16 = An Temp 4.

**Expansion, bottom board before V1.8**

- **On board**: On Board MAP: An Volt 3.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 6; 4 = DI 7; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 3; 8 = An Temp 4; 9 = Ign 5; 10 = Ign 6; 11 = Ign 7; 12 = DI 8; 13 = An Volt 8; 14 = An Volt 9;
  15 = An Volt 10; 16 = An Volt 11.

Notes:
- Note 1: the fuel pump relay can be on `Aux 5` or on `Inj 6` [help: nissan_sr_short_header_pinout]. Test both
  outputs.
- The jumper block selects the year range [help: nissan_short_header_ecu_bss] [img: s15_triggerjumpers.png].
  Check by the coil wires: cylinders 2, 3, 4 on pins 3, 5, 25 = 94-02; on pins 2, 8, 9 = 91-93
  [help: nissan_short_header_ecu_bss].
- The 91-93 table still words `Aux 1` on pin 25 as "Ignition". `Aux 1` is no ignition output, so the text is
  probably left over from the other table and the function is the A/C fan or spare [assumed].
- `Inj 7` has idle valve hardware and cannot drive an injector without modification
  [help: nissan_sr_short_header_pinout].
- Jumper J8 puts a 1 kOhm pull-up on `An Volt 4` (pin 16), so a temperature sensor can use the AFM wire
  [help: nissan_short_header_ecu_bss].
- Pin 15 (`An Temp 2`) is normally a diagnostics wire and is the suggested IAT input
  [help: nissan_sr_short_header_iat].
