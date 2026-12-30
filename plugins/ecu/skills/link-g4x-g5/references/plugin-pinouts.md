# Link G4X and G5: plug-in ECU pinouts (index, Audi, BMW, Holden, Polaris)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (section 1 names the file of each ECU):

- 1. Index of plug-in ECUs
- 2. How to read the tables
- 3. Channels with special hardware
- 4. Flaws to look for, not documented
- 5. TTLink (Audi TT)
- 6. BMWLink (BMW M50TUB25)
- 7. MiniLink (BMW Mini Cooper S R53)
- 8. VLLink (Holden VL RB30)
- 9. Polaris RZR XP900

## 1. Index of plug-in ECUs

Vehicle names come from the page titles, the compatibility pages and the sample map names [help: pinout,
nissan_350z_compatibility, subaru_v11_compat] [pclink: Sample Maps]. MAP columns: channel of the on-board sensor
and of the factory sensor, from the pinout page of each ECU ("-" = none listed).

| Plug-in ECU | Vehicle | File, section | On-board MAP | Factory MAP |
| --- | --- | --- | --- | --- |
| TTLink | Audi TT | [plugin-pinouts.md](plugin-pinouts.md), 5 | `An Volt 1` | - |
| BMWLink | BMW with M50TUB25; sample map "BMW E36" | [plugin-pinouts.md](plugin-pinouts.md), 6 | `An Volt 1` | - |
| MiniLink | Mini Cooper S R53 | [plugin-pinouts.md](plugin-pinouts.md), 7 | - | `An Volt 1` (after the supercharger), `An Volt 2` (before) |
| VLLink | Holden Commodore VL, RB30 | [plugin-pinouts.md](plugin-pinouts.md), 8 | `An Volt 3` (conflict, see the section) | - |
| Polaris RZR XP900 | Polaris RZR XP900 | [plugin-pinouts.md](plugin-pinouts.md), 9 | `An Volt 3` | `An Volt 1` (atmospheric only) |
| CivicLink (95) | Honda Civic 92-95; Integra where noted | [plugin-pinouts-2.md](plugin-pinouts-2.md), 1 | - | `An Volt 3` |
| CivicLink (98) | Honda Civic 96-99; Integra where noted | [plugin-pinouts-2.md](plugin-pinouts-2.md), 2 | - | `An Volt 1` |
| DC5 Honda Integra Type R | Honda Integra Type R DC5; notes for RSX, CR-V, Civic D17 | [plugin-pinouts-2.md](plugin-pinouts-2.md), 3 | `An Volt 1` (jumper) | `An Volt 1` (jumper) |
| Honda S2000 AP1 | Honda S2000 AP1 | [plugin-pinouts-2.md](plugin-pinouts-2.md), 4 | - | `An Volt 1` |
| EVOLink (I-III) | Mitsubishi Lancer Evolution 1-3 | [plugin-pinouts-2.md](plugin-pinouts-2.md), 5 | `An Volt 1` | - |
| EVOLink (IV-VIII) | Mitsubishi Lancer Evolution 4-8 | [plugin-pinouts-2.md](plugin-pinouts-2.md), 6 | `An Volt 1` | `An Volt 8` |
| EVOLink (IX) | Mitsubishi Lancer Evolution 9; late JDM Evolution 8 | [plugin-pinouts-2.md](plugin-pinouts-2.md), 7 | `An Volt 1` (jumper) | `An Volt 1` (jumper) |
| VR4Link | Mitsubishi Galant VR4 (page name: generation 6) | [plugin-pinouts-2.md](plugin-pinouts-2.md), 8 | `An Volt 3` | - |
| MX5Link | Mazda MX5 1600 and 1800 (NA), GTX/GTR | [plugin-pinouts-3.md](plugin-pinouts-3.md), 1 | `An Volt 3` | - |
| MX5 NB1 | Mazda MX5 NB1 | [plugin-pinouts-3.md](plugin-pinouts-3.md), 2 | `An Volt 1` | - |
| MX5 NB2 | Mazda MX5 NB2, Mazdaspeed (MS) by jumper | [plugin-pinouts-3.md](plugin-pinouts-3.md), 3 | `An Volt 1` | - |
| RX7Link (S6) | Mazda RX-7 series 6 | [plugin-pinouts-3.md](plugin-pinouts-3.md), 4 | - | `An Volt 3` |
| RX7Link (S7-8) | Mazda RX-7 series 7 and 8 | [plugin-pinouts-3.md](plugin-pinouts-3.md), 5 | - | `An Volt 4` |
| Nissan Y61 Gen2 (2017+) TB48 (G5) | Nissan Patrol Y61, 2017 and later, TB48 | [plugin-pinouts-3.md](plugin-pinouts-3.md), 6 | `An Volt 11` | - |
| 300ZLink | Nissan 300ZX Z32 | [plugin-pinouts-4.md](plugin-pinouts-4.md), 1 | `An Volt 1` | - |
| 350ZLink | Nissan 350Z Z33 2002-2006, Skyline V35 and Infiniti G35 2003-2006, VQ35DE | [plugin-pinouts-4.md](plugin-pinouts-4.md), 2 | `An Volt 9` | - |
| GTRLink | Nissan R32-R33 GTS, R32-R34 GTR | [plugin-pinouts-4.md](plugin-pinouts-4.md), 3 | `An Volt 1` | - |
| GTTLink | Nissan R34 GTS/GTT (RB20DE, RB25DE, RB25DET) | [plugin-pinouts-4.md](plugin-pinouts-4.md), 4 | - | `An Volt 3` (RB25DET) |
| S13Link | Nissan Silvia S13 CA18DET, S14 SR20DET with long header | [plugin-pinouts-4.md](plugin-pinouts-4.md), 5 | `An Volt 3` | `An Volt 2` (S14 SR20DET) |
| S15Link | Nissan S13 (1991-1993), S13 Type-X, S14, S15, N14 | [plugin-pinouts-4.md](plugin-pinouts-4.md), 6 | `An Volt 3` | - |
| WRXLink (1-2) | Subaru WRX/STi V1-2, RS Legacy | [plugin-pinouts-5.md](plugin-pinouts-5.md), 1 | - | `An Volt 1` |
| WRXLink (3-4) | Subaru WRX/STi V3-4, Legacy GTB (single turbo conversion) | [plugin-pinouts-5.md](plugin-pinouts-5.md), 2 | - | `An Volt 1` |
| WRXLink (5-6) | Subaru WRX/STi V5-6 | [plugin-pinouts-5.md](plugin-pinouts-5.md), 3 | - | `An Volt 1` |
| WRXLink (7-9) | Subaru WRX/STi V7-9 | [plugin-pinouts-5.md](plugin-pinouts-5.md), 4 | - | `An Volt 1` |
| Toyota GT86/Subaru BRZ (G5) | Toyota GT86, Subaru BRZ, FRS | [plugin-pinouts-5.md](plugin-pinouts-5.md), 5 | - | `An Volt 1` |
| WRXLink (04) | Subaru WRX V10 2004-2006, 2500 cc | [plugin-pinouts-6.md](plugin-pinouts-6.md), 1 | - | `An Volt 1` |
| WRXLink (07) | Subaru WRX V10 2006-2007, 2500 cc | [plugin-pinouts-6.md](plugin-pinouts-6.md), 2 | - | `An Volt 1` |
| WRXLink (11), WRX11 | Subaru WRX/STI 2007-2014 (JDM, AUDM, SADM, Euro), USDM 2008-2010, STI VA 2015-2021 outside the USA | [plugin-pinouts-6.md](plugin-pinouts-6.md), 3 | - | `An Volt 1` |
| WRX11USDM | Subaru WRX STI USA and Canada 2011-2014 and 2015-2021, EJ engine, manual | [plugin-pinouts-6.md](plugin-pinouts-6.md), 4 | - | `An Volt 1` |
| AltezzaLink | Toyota Altezza SXE10 | [plugin-pinouts-7.md](plugin-pinouts-7.md), 1 | `An Volt 11` (conflict, see the section) | - |
| MR2Link V1 | Toyota MR2 revision 1, Celica ST185 | [plugin-pinouts-7.md](plugin-pinouts-7.md), 2 | - | `An Volt 3` |
| MR2Link V2-3 | Toyota MR2 revision 2-3, Celica ST205, ST185RC | [plugin-pinouts-7.md](plugin-pinouts-7.md), 3 | - | `An Volt 4` (MR2), `An Volt 3` (Celica) |
| JZX90 | Toyota JZX90; pin compatible with the 1JZ-GTE Soarer JZZ30 | [plugin-pinouts-7.md](plugin-pinouts-7.md), 4 | `An Volt 1` (jumper) | `An Volt 1` (jumper) |
| JZX100 | Toyota JZX100 | [plugin-pinouts-7.md](plugin-pinouts-7.md), 5 | `An Volt 11` (from the MAP page) | - |
| FZJ100Link | Toyota Land Cruiser FZJ100, 1FZ-FE, manual | [plugin-pinouts-7.md](plugin-pinouts-7.md), 6 | - | `An Volt 6` |
| SupraLink | Toyota Supra MK4 (IV) | [plugin-pinouts-7.md](plugin-pinouts-7.md), 7 | - | `An Volt 1` |

Every ECU without a mark is G4X. The generation follows from the wording of the installation pages ("G4X TTLink",
"G5 Nissan Y61") and from the sample map type: `.pclx` = G4X, `.pcl5` = G5
[help: tb48_map, gt86_map, audi_tt_map_sensor] [pclink: Sample Maps]. Most G4X plug-in sample
maps are named "G4X Xtreme Plugin", so the channel set is probably that of the Xtreme [assumed]; limits are in
[hardware.md](hardware.md).

## 2. How to read the tables

- All pinouts look into the ECU, from the wire side [help: pinout]. Some drawings state another view (RZR XP900,
  Y61 expansion plug), given in their sections.
- **Pin** is the number in the Link table. A code in brackets is the vehicle maker's name of the same pin. Lists
  shorten runs: "A 5, 7-9" means A5, A7, A8, A9.
- **Link pin** is the channel to select in PCLink. The help writes "Injector 5 (Aux)" and "Ignition 5 (Aux)";
  this skill writes `Inj 5 (Aux)` and `Ign 5 (Aux)`. "(Aux)" means the drive works as an auxiliary output here.
  In the log these are `Aux Inj 5 Duty Cycle` and `Aux Ign 5 Duty Cycle` [pclink: DefaultParameterConfig.rtcr].
- **Function** is the wording of the page, which describes the factory wire and the sample map. It is not a fixed
  assignment: the tune decides.
- nc = not connected in the ECU. Where the page names the factory wire on such a pin, the name is listed, because
  that signal is lost to the ECU.
- ECU power pins are usually fed through the vehicle main relay, and on many ECUs an ignition switch input
  controls that relay through the ECU [help: bmw_m50tub25_pinout, nissan_gtsgtr_pinout]. The EVOLink (IV-VIII)
  and (IX) tables call their supply unregulated +14V [help: mitsubishi_evolution_ix_pinout].
- The page tells the tuner to verify every output with `Test On` or `Test PWM` (10 Hz) and every input in the
  Digital and Analog tabs of the Runtime Values window (F12 or R) [help: input_and_output_setup].
- Expansion connector: +5V Out also feeds the other sensors, so an overload pulls them all down. Its ground is
  for sensors only, never for the chassis [help: expansion_connector].
- A spare `An Volt` input can read a temperature sensor with an added pull-up to +5V [help: audi_tt_iat].

## 3. Channels with special hardware

| ECU | Channel | What is different |
| --- | --- | --- |
| CivicLink (95), CivicLink (98) | `Aux 5`, `Aux 6` | High side through FETs; configure as low side [help: honda_civic_gen_5_pinout, honda_civic_gen_6_pinout] |
| DC5 | `Aux 14` | VTEC solenoid, drives high side [help: k20dc5_pinout] |
| MX5 NB2 | `Aux 1` | High side [help: mx5nb2_pinout] |
| JZX90 | `Inj 8` | High side, main relay [help: jzx90_pinout] |
| EVOLink (IV-VIII), (IX), SupraLink | `Inj 8` | Hold power hardware, no injector [help: mitsubishi_evolution_ix_pinout, toyota_supra_pinout] |
| GTRLink | `Inj 7` | Diode to 12 V, no injector [help: nissan_gtsgtr_pinout] |
| S15Link | `Inj 7` | Idle valve hardware, no injector [help: nissan_sr_short_header_pinout] |
| S2000 | `Ign 5`, `Ign 6` | VTEC and tacho hardware, no ignition [help: s2000ap1_pinout] |
| WRX11, WRX11USDM | `Ign 8` | Pull-up, no ignition [help: wrx11_pinout] |
| WRX11, WRX11USDM | `An Volt 6`, `An Volt 11` | Pull-ups [help: wrx11_pinout] |
| EVOLink (IV-VIII) | `An Volt 5` | 4k7 pull-up to 5 V [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle] |
| Y61 TB48 | `An Volt 10` | 1 kOhm pull-up to 5 V [help: tb48_pnp_pinout] |
| GT86/BRZ PCB 05+ | `An Volt 4` | 8.2 kOhm pull-up to 5 V [help: gt86_pinout] |
| S15Link | `An Volt 4` | 1 kOhm pull-up with jumper J8 [help: nissan_sr_short_header_pinout] |
| MX5 NB1 / MX5 NB2 | `An Volt 4` / `An Volt 3` | Pull-down with the MAF jumper [help: mx5nb1_bss, mx5nb2_bss] |
| BMWLink | `Ign 1`-`Ign 6` | Internal igniters, 10 A [help: bmw_m50tub25_internal_ignitor] |
| MiniLink, RZR XP900 | `Ign 1`, `Ign 2` | Internal igniters, 10 A [help: bmw_mini_cooper_s_r53_internal_ignitor, polaris_rzr_xp_900_internal_ig] |

## 4. Flaws to look for, not documented

- A MAP input that does not match section 1, or both MAP jumper positions assumed at once: on DC5, EVO IX and
  JZX90 the on-board and the factory sensor share `An Volt 1`, but they need different calibrations.
- One channel set up for two different loads. Look at "One channel on several pins" in the section: all listed
  pins follow the same output.
- A main header input and its expansion pin both wired, for example `An Temp 3` on the TTLink or `DI 1` on an
  early S2000 board.
- A sample map from another bottom board: S2000 (V1.6), GTRLink (V1.7), S15Link (V1.8), RX7Link S7-8 (V1.4) and
  GT86 (PCB 05) changed channels between versions.
- A high side output set with the wrong active state (first rows of section 3).
- Staged injection set on `Inj 7` or `Inj 8` where the section says that they are not exposed.
- Conflicts inside the help: VLLink and AltezzaLink (on-board MAP channel), GTRLink (front AFM), WRX11 (throttle
  relay), RX7Link S7-8 (throttle outputs). Each is explained in its section. The pinout page fits the other
  assignments of the same ECU better in the MAP cases [assumed]; confirm with the live voltage.

Not documented in the pinout pages:

- Wire colours, and current limits per pin (the pinout pages give some only for the RZR XP900; internal igniter
  limits are on their own pages). General limits: [hardware.md](hardware.md).
- Which `Knock` input belongs to which cylinders on ECUs with two inputs, except on the GT86/BRZ and the Y61 (by
  its grounds).
- The bottom board version of the ECU in front of you: it is printed on the board. The help shows no way to read
  it in PCLink on these pages.
- Pins of CAN 1, USB and other connectors that are not on the main header; see [can.md](can.md) and
  [can-vehicle.md](can-vehicle.md) section 13.

## 5. TTLink (Audi TT)

G4X. Source of the pin data: [help: audi_tt_pinout] [img: tt_pinout.png]. Two plugs: 1-81 and 82-121.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 5 | Inj 5 (Aux) | O2 Sensor #1 Heater | 21 | Power Relay Control | some models only |
| 28 | DI 9 | Spare (also on expansion) | 29 | An Volt 2 | AFM |
| 34 | An Volt 6 | APS 2 (Sub) | 35 | An Volt 5 | APS 1 (Main) |
| 37 | Aux 1 | Tacho | 39 | DI 4 | Clutch |
| 40 | DI 6 | A/C Request | 41 | DI 7 | A/C Compressor State |
| 48 | Aux 7 | CE Light | 49 | DI 5 | PS Switch |
| 54 | DI 1 | Vehicle Speed | 55 | DI 2 | Brake NC |
| 56 | DI 3 | Brake NO | 58 | CAN 2 Low | |
| 60 | CAN 2 High | | 63 | Inj 7 (Aux) | O2 Sensor #2 Heater |
| 64 | Aux 6 | Purge Canister | 65 | Aux 5 | Fuel Pump Relay |
| 67 | DI 8 | Crash Signal | 69 | An Volt 9 | O2 Sensor 2 (Some) |
| 70 | An Volt 8 | O2 Sensor 1 | 82 | Trig 1 | Trig 1 (Crank) |
| 84 | An Volt 4 | TPS (Sub) | 85 | An Temp 2 | IAT |
| 86 | Trig 2 | Trig 2 (Cam) | 88 | Inj 4 | Injection |
| 89 | Inj 2 | Injection | 92 | An Volt 3 | TPS (Main) |
| 93 | An Temp 1 | ECT | 94 | Ign 4 | Ignition |
| 95 | Ign 2 | Ignition | 96 | Inj 1 | Injection |
| 97 | Inj 3 | Injection | 101 | An Volt 7 | Intercooler Pressure |
| 102 | Ign 1 | Ignition | 103 | Ign 3 | Ignition |
| 104 | Aux 3 | Wastegate Solenoid | 105 | Aux 2 | Turbo Recirculation valve |
| 106 | Knock 1 | Knock | 107 | Knock 2 | Knock |
| 110 | An Temp 3 | Spare (also on expansion) | 111 | An Volt 10 | Spare (also on expansion) |
| 112 | DI 9 | Spare (also on expansion) | 113 | Ign 6 (Aux) | Spare (also on expansion) |
| 115 | Inj 6 (Aux) | | 117 | Aux 9 | E-Throttle Motor (+) |
| 118 | Aux 10 | E-Throttle Motor (-) | | | |

- **Supplies**: +12V - ECU Power: 3; +5V Out (AFM): 53; +5V Out (APS 2): 72; +5V Out (APS 1): 73; +5V Out (TPS):
  83; +5V Out (MAP, Trig): 98.
- **Grounds**: Ground: 1, 2; Ground (AFM): 27; Ground (APS 2): 33; Ground (APS 1): 36; Ground (PS): 50; Ground
  (O2 Sensor): 51; Ground (O2 Sensor 2): 68; Ground (Trig 1): 90; Ground (TPS): 91; Ground (Knock): 99; Ground
  (Shield): 108.
- **nc with a named factory wire**: 43 K Line; 62 +12V constant.
- **nc**: 4, 6-20, 22-26, 30-32, 38, 42, 44-46, 52, 57, 59, 71, 74-81, 87, 100, 109, 116, 119-121.
- **Blank on the page**: 47, 61, 66, 114.
- **On board**: On Board MAP: An Volt 1 (MAP); EThrottle Relay: Aux 8 (EThrottle Relay).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Temp 3; 4 = An Volt 10; 5 = An Volt 11;
  6 = DI 10; 7 = DI 9; 8 = Ign 6 (Aux).
- **One channel on several pins**: DI 9 = 28, 112, Expansion 7; An Temp 3 = 110, Expansion 3; An Volt 10 = 111,
  Expansion 4; Ign 6 = 113, Expansion 8.

Notes:
- The spare inputs `DI 9`, `An Temp 3`, `An Volt 10` and the output `Ign 6` sit both on main header pins and on
  the expansion connector. Use one of the two places, not both [help: audi_tt_pinout].
- `Inj 8` is not exposed and lacks the hardware to drive an injector [help: audi_tt_pinout].
- Pin 115 is `Inj 6 (Aux)` with no function on the page: a spare output on the main header [assumed].
- The electronic throttle is factory: motor on `Aux 9` and `Aux 10`, relay on `Aux 8` [help: audi_tt_e-throttle].

## 6. BMWLink (BMW M50TUB25)

G4X. Source of the pin data: [help: bmw_m50tub25_pinout] [img: hmfile_hash_f3990bda.jpg]. One 88-pin plug.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Aux 8 (Shared with pin 38) | Fuel Pump Relay | 2 | Aux 1 | Idle Speed Control (Close) |
| 3 | Inj 5 | Injection | 4 | Inj 6 | Injection |
| 5 | Inj 4 | Injection | 7 | Aux 3 | Camshaft Solenoid |
| 8 | Aux 6 | Check Engine Light | 11 | Aux 7 | Throttle Valve Position (Transmission Control Module) |
| 13 | An Volt 3 | Oxy Sensor | 16 | Trig 1 | |
| 17 | Trig 2 | | 23 | Ign 4 (Internal Ignitor) | Ignition |
| 24 | Ign 6 (Internal Ignitor) | Ignition | 25 | Ign 5 (Internal Ignitor) | Ignition |
| 27 | Main Relay Control | | 29 | Aux 2 | Idle Speed Control (Open) |
| 31 | Inj 3 | Injection | 32 | Inj 2 | Injection |
| 33 | Inj 1 | Injection | 36 | Ign 8 (Aux) | Purge Solenoid |
| 38 | Aux 8 (Shared with pin 1) | O2 Sensor Heater | 41 | An Volt 6 | MAF Hot Wire Input (spare) |
| 42 | DI 1 | Speed | 46 | Aux 4 | Fuel Consumption Signal |
| 47 | Aux 5 | Tachometer | 48 | Ign 7 (Aux) | Air Con Compressor |
| 50 | Ign 1 (Internal Ignitor) | Ignition | 51 | Ign 2 (Internal Ignitor) | Ignition |
| 52 | Ign 3 (Internal Ignitor) | Ignition | 56 | Ignition Switch | Controls Main Relay |
| 57 | DI 4 | Timing Intervention Request (Transmission Control Module) | 64 | DI 3 | Blower Idle Up |
| 65 | DI 2 | A/C Request | 69 | Knock | |
| 70 | Knock | | 73 | An Volt 2 | TPS (Main) |
| 77 | An Temp 2 | IAT | 78 | An Temp 1 | ECT |
| 81 | DI 5 | Automatic Trans Range Switch (Transmission Control Module) | | | |

- **Supplies**: +14V from Main relay - ECU Power: 54; +5V Out: 59.
- **Grounds**: Ground: 6, 15, 34; Ground (Shielding): 28, 45; Ground (O2 sensor): 40; Ground (Trig 1): 43; Ground
  (Sensors): 44; Ground (Ignition): 55; Ground (Knock): 71.
- **nc with a named factory wire**: 26 Constant 12V.
- **nc**: 9, 10, 12, 14, 18-22, 30, 35, 37, 39, 49, 53, 58, 60-63, 66-68, 72, 74-76, 79, 80, 82-88.
- **On board**: Internal MAP: An Volt 1 (MAP).
- **Expansion connector**: 1 = Ground; 2 = +5V Out; 3 = DI 7; 4 = DI 8; 5 = An Volt 5; 6 = An Volt 4;
  7 = An Temp 4; 8 = An Temp 3.
- **One channel on several pins**: Aux 8 = 1, 38.

Notes:
- All six ignition outputs have internal igniters, 10 A per channel, and drive the coils directly
  [help: bmw_m50tub25_internal_ignitor].
- `Aux 8` switches the fuel pump relay (pin 1) and the O2 heater (pin 38) together [help: bmw_m50tub25_pinout]. A
  PWM heater strategy on `Aux 8` would also chop the pump relay [assumed].
- Pins 69 and 70 read only "Knock" without a channel number [help: bmw_m50tub25_pinout]. Presumably `Knock 1` and
  `Knock 2` [assumed: Runtime Values while tapping near one sensor].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: bmw_m50tub25_pinout].
- `Aux 9` and `Aux 10` are not exposed [help: bmw_m50tub25_e-throttle].

## 7. MiniLink (BMW Mini Cooper S R53)

G4X. Source of the pin data: [help: bmw_mini_cooper_s_r53_pinout] [img: mini_pinout.png]. Two plugs: 1-81 and
82-121.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 1 | Ign 3 (No Ignitor) | spare | 2 | Ign 4 (No Ignitor) | spare |
| 3 | Ign 1 (Internal Ignitor) | Ignition | 4 | Ign 2 (Internal Ignitor) | Ignition |
| 5 | Inj 5 (Aux) | O2 Sensor #1 Heater | 8 | Knock 1 | Knock |
| 9 | An Volt 7 | O2 Sensor #1 | 10 | An Volt 5 | Throttle Position #A |
| 11 | An Volt 6 | Throttle Position #B | 19 | Inj 4 | Injection |
| 20 | Inj 2 | Injection | 21 | Inj 1 | Injection |
| 22 | Inj 3 | Injection | 24 | Aux 3 | Purge Solenoid |
| 25 | An Temp 3 | Transmission Oil | 26 | An Temp 1 | ECT |
| 27 | An Temp 2 | IAT | 29 | An Volt 2 | MAP - Pre Supercharger |
| 31 | An Volt 1 | MAP - Post Supercharger | 42 | Aux 2 | Leak Diag Pump Sol |
| 43 | Inj 6 (Aux) | O2 Sensor #2 Heater | 52 | DI 1 | Alternator Load |
| 53 | Trig 2 | Trig 2 | 54 | DI 2 | Cruise Control PWM |
| 55 | Trig 1 | Trig 1 | 63 | Aux 10 | E-Throttle - |
| 64 | Aux 10 | E-Throttle - | 65 | Aux 9 | E-Throttle + |
| 66 | Aux 9 | E-Throttle + | 85 | DI 3 | Clutch Switch |
| 88 | Ign 6 (Aux) | Engine Fan | 90 | An Volt 9 | A/C Pressure |
| 93 | DI 10 | Leak Diag Pump Switch | 94 | Aux 6 | A/C compressor Relay |
| 95 | Ign 7 (Aux) | Engine Fan 2 | 96 | Aux 5 | Gear Shift Interlock |
| 97 | Main Relay Control | | 98 | DI 4 | Brake Light Switch |
| 99 | DI 5 | Brake Light Switch Test | 101 | DI 6 | Steering Wheel Button Pad |
| 105 | Ign 5 (Aux) | Fuel Pump Relay | 107 | An Volt 4 | APS Position #B |
| 108 | An Volt 3 | APS Position #A | 109 | An Volt 8 | O2 Sensor #2 |
| 110 | CANH2 | | 111 | CANL2 | |
| 113 | DI 7 | OBD2 Plug (Pin 9) | 118 | Ignition Switch | Controls Main Relay |

- **Supplies**: +5V Out (TPS): 13; +5V Out (MAP): 51; +5V Out (APS A): 82; +5V Out (APS B): 83; +5V Out (AC
  Pressure): 91; +14V - ECU Power: 120.
- **Grounds**: Ground (NB Oxy 1): 6; Ground (Knock): 7; Ground (TPS): 12; Ground (Trans Oil Temp): 45; Ground
  (ECT): 46; Ground (MAP/IAT): 47; Ground (Knock Shield): 48; Ground: 61, 62, 80, 81, 114, 115; Ground (O2 1
  Shield): 71; Ground (Trig 2): 72; Ground (Cruise Control): 73; Ground (Trig 1): 74; Ground (APS A): 86; Ground
  (APS B): 87; Ground (AC Pressure): 100; Ground (NB Oxy 2): 112.
- **nc with a named factory wire**: 121 Constant 12V.
- **nc**: 14-18, 23, 28, 30, 32-41, 44, 49, 50, 56-60, 67-70, 75-79, 84, 89, 92, 102-104, 116, 117, 119.
- **Blank on the page**: 106.
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = An Volt 11; 4 = An Volt 10; 5 = An Temp 4;
  6 = DI 9; 7 = DI 8; 8 = Aux 1.
- **One channel on several pins**: Aux 10 = 63, 64; Aux 9 = 65, 66.

Notes:
- `Ign 1` and `Ign 2` have internal igniters (10 A). `Ign 3` and `Ign 4` (pins 1 and 2, spare) are logic level
  and need external igniters [help: bmw_mini_cooper_s_r53_internal_ignitor, bmw_mini_multicoil]. A coil wired
  straight to `Ign 3` or `Ign 4` damages the ECU. In the direct spark upgrade, none of the four coils may have a
  built-in igniter [help: bmw_mini_multicoil].
- Direct spark needs PCB V1.1 or later [help: bmw_mini_multicoil].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors
  [help: bmw_mini_cooper_s_r53_pinout].
- There is no throttle relay output. The sample map assigns `Aux 7`, which is not connected
  [help: bmw_mini_cooper_s_r53_e-throttle].
- The expansion cable needs a 10 mm hole. Earlier cases have a drill mark; for later ones the drawing puts the
  hole 37 mm from the connector end and 12 mm from the top edge [help: bmw_mini_cooper_s_r53_pinout]
  [img: hmfile_hash_09bd633d.png].

## 8. VLLink (Holden VL RB30)

G4X. Source of the pin data: [help: holden_vl_rb30_pinout] [img: hmfile_hash_e3461e01.png]. Plugs 101-115 and
1-36. The table also lists 37-48 as nc; the drawing has no such pins.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 101 | Inj 1 | Injection (Peak and Hold Drivers) | 102 | Inj 5 | Injection (Peak and Hold Drivers) |
| 103 | Inj 3 | Injection (Peak and Hold Drivers) | 104 | Inj 4 | Injection (Peak and Hold Drivers) |
| 105 | Inj 2 | Injection (Peak and Hold Drivers) | 106 | Inj 6 | Injection (Peak and Hold Drivers) |
| 1 | Aux 1 | CE Light (Red) | 2 | Aux 2 | ISC Solenoid |
| 5 | Ign 1 | Ignition | 6 | ECCS Relay Control | Pulls Low when Pin 34 High |
| 8 | Trig 1 | Trig 1 | 9 | DI 1 | Start Signal |
| 10 | DI 2 | Neutral/Park | 11 | Aux 3 | CE Light (Green) |
| 16 | Aux 4 | Fuel Pump | 17 | Trig 2 | Trig 2 |
| 18 | An Volt 1 | TPS / Idle Switch | 19 | Aux 5 | Fuel Pressure Reg |
| 21 | Knock 1 | Knock | 22 | DI 4 | A/C In |
| 23 | An Temp 1 | ECT | 24 | An Volt 2 | Oxy Sensor |
| 29 | DI 3 | Vehicle Speed | 30 | An Temp 2 | AFM Signal ( Use for IAT) |
| 34 | Ignition Switch | Controls ECCS Relay | | | |

- **Supplies**: +5V Out: 25; +14V (Main Relay) - ECU Power: 27, 35.
- **Grounds**: Ground: 26, 28, 36, 107, 109, 112, 113.
- **nc**: 3, 4, 7, 12-15, 20, 31-33, 37-48, 108, 110, 111, 114, 115.
- **On board**: Internal MAP: An Volt 3 (MAP).
- **Expansion connector**: 1 = Ground (Signal); 2 = +5V Out; 3 = DI 5; 4 = DI 6; 5 = An Volt 5; 6 = An Volt 6;
  7 = An Temp 2; 8 = An Temp 3; 9 = An Temp 4; 10 = Ign 6; 11 = Ign 5; 12 = Ign 4; 13 = Ign 3; 14 = Ign 2;
  15 = Ign 1; 16 = Ground (Signal).
- **One channel on several pins**: Ign 1 = 5, Expansion 15; An Temp 2 = 30, Expansion 7.

Notes:
- The injector outputs are marked as peak and hold drivers [help: holden_vl_rb30_pinout].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: holden_vl_rb30_pinout].
- `Ign 1`-`Ign 6` are on the expansion connector (pins 10-15) for a wasted or direct spark upgrade. Only the
  latest hardware version has this [help: holden_vl_ignition].
- **Conflict**: the pinout has the internal MAP sensor on `An Volt 3` and the TPS on `An Volt 1`
  [help: holden_vl_rb30_pinout]; the MAP sensor page says `An Volt 1` [help: holden_vl_rb30_map]. `An Volt 3` is
  the likely one, because `An Volt 1` is taken [assumed: check both voltages in the Analog tab].
- The manual RB30-ET has a throttle switch on this input, not a potentiometer [help: holden_vl_rb30].

## 9. Polaris RZR XP900

G4X. Source of the pin data: [help: polaris_rzr_xp900_pinout] [img: hmfile_hash_85b78a41.png]. One 56-pin field,
looking into the ECU side connector: 1-12 in the bottom row, 49-56 on top.

| Pin | Link pin | Function | Pin | Link pin | Function |
| --- | --- | --- | --- | --- | --- |
| 2 | Inj 5 (Aux) | EFI Relay | 4 | Aux 2 | Engine Fan |
| 5 | Inj 1 | Injection | 9 | DI 1 | Ignition Switched 12v+ |
| 10 | An Volt 2 | TPS | 16 | Inj 2 | Injection |
| 17 | Inj 6 (Aux) | AWD Hub Coil | 19 | Aux 1 | Fuel Pump Relay |
| 22 | An Volt 1 | Factory MAP signal (Atmospheric pressure only) | 23 | An Volt 4 | Transmission Position Switch |
| 24 | An Temp 2 | Intake Air Temperature | 25 | Aux 6 | ISC Stepper |
| 26 | Aux 7 | ISC Stepper | 28 | DI 3 | AWD Switch |
| 32 | DI 4 | Input for equipment not fitted to all models | 36 | CAN 2 High | |
| 37 | Aux 5 | ISC Stepper | 38 | Aux 8 | ISC Stepper |
| 39 | Trig 1 | Trig 1 | 44 | An Temp 1 | ECT |
| 45 | DI 2 | Vehicle Speed | 48 | CAN 2 Low | |
| 54 | Aux 3 | | 55 | Ign 1 | |
| 56 | Ign 2 | | | | |

- **Supplies**: +5V Out: 7; +14V - ECU Power: 53.
- **Grounds**: Ground (Signal): 27, 30, 42; Ground: 50-52.
- **nc**: 1, 3, 6, 8, 11-15, 18, 20, 21, 29, 31, 33-35, 40, 41, 43, 46, 47, 49.
- **On board**: On Board MAP: An Volt 3 (MAP).
- **Expansion connector**: 1 = CAN1 High; 2 = Aux 9; 3 = Aux 4; 4 = Inj 4 (Aux); 5 = Inj 3 (Aux); 6 = +5V Out;
  7 = CAN1 Low; 8 = DI 5; 9 = Knock 1; 10 = An Volt 5; 11 = An Temp 3; 12 = Ground (Signal).

Notes:
- `Ign 1` and `Ign 2` have internal igniters, 10 A each; `Ign 3` and above have none
  [help: polaris_rzr_xp900_pinout] [help: polaris_rzr_xp_900_internal_ig].
- The factory MAP input (pin 22) reads atmospheric pressure only; engine load comes from the on-board sensor on
  `An Volt 3` [help: polaris_rzr_xp900_pinout].
- Limits on the expansion connector: `Aux 4` and `Aux 9` 2 A to ground, `Inj 3` and `Inj 4` 5 A
  [help: polaris_rzr_xp900_pinout].
- Expansion plug drawn looking into the ECU: pins 6-1 on top, 12-7 below [img: hmfile_hash_a1257b11.png]. Mating
  parts: connector MX23A12SF1, retainer MA23A12Xf1, 12 terminals M23S05K351 [help: polaris_rzr_xp900_pinout].
- `Inj 3` and `Inj 4` are meant for staged injection [help: polaris_rzr_xp_900_staged_inj].
- `Inj 7` and `Inj 8` are not exposed and lack the hardware to drive injectors [help: polaris_rzr_xp900_pinout].
