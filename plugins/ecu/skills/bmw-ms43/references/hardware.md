# BMW MS43: DME hardware, variants and stock firmware

Contents (read only the section you need):

- Which DME is in the car
- Identification
- Processor and board
- Memory layout
- Board parts that matter for modifications
- Variant switches
- Automatic variant detection
- Stock firmware
- Flaws to look for

## Which DME is in the car

| Engine | Chassis | DME |
| --- | --- | --- |
| M54 (B22, B25, B30) | E46 incl. Compact, E39, E53, E36/7 Z3 | MS43 |
| M52TU (B20, B24, B25, B28) | E46, E39, E38, E36/7 Z3 | MS42 |
| M54 by date and market | some US E46 (from 03/2003), E83, E85, E60 | MS45, see the `bmw-ms45` skill |

[wiki: Firmware Files#Siemens MS43, Firmware Files#Siemens MS42, Firmware Files#457LO02S, Firmware Files#4560BN02S; wiki: First steps and requirements; wiki: Definition Files]

- An M54 is not proof of MS43. Read the label before picking any file.
  [wiki: First steps and requirements]
- Alpina used MS43 on later B3 3.3 cars (software 430037; early ones have MS42 0110C6), the B3 S 3.4 (430056) and the
  E85 Roadster S. The Roadster S runs a firmware of its own (430070), which no
  definition here covers. [wiki: Alpina Firmware Preservation; xdf43: *]

## Identification

- The model is on a sticker on the silver DME case. On an E46 the case is in the
  plastic box at the upper right of the engine bay. [wiki: First steps and requirements]
- Neither the label nor the part number gives the software version, because a dealer
  may have reflashed it. Read the DME. [wiki: First steps and requirements]

Version strings in a file:

| File | Offset | Text |
| --- | --- | --- |
| MS43 full (524,288 bytes) | 0x70008 | `43006901` |
| MS43 partial (65,536 bytes) | 0x8 | `43006901` |
| MS43 full | 0x70042 | `430069.DAT` |
| MS43X001 full | 0x70008, 0x70042 | `43X00101`, `43X001.DAT` |
| MS42 0110C6 full | 0x48008 | `0110C601` |

[bin: MS43_MS430069_*, MS43_MS43X001_*, MS42_0110C6_*]

Known versions: MS43 430037, 430055, 430056, 430064, 430066, 430069. MS42 0110AD,
0110C6, 0110C7, 0110CA. [wiki: First steps and requirements]

## Processor and board

| Part | MS43 | MS42 |
| --- | --- | --- |
| CPU | Infineon C167CR, 24 MHz | C167CR, 20 MHz |
| Flash | AMD AM29F400BB, 4 Mbit = 512 KiB | same type |

[wiki: Siemens MS43; wiki: Siemens MS42]

MS43 only, as listed by the wiki: ST M93C86 EEPROM (16 kbit), 8 MHz crystal, 8K x 8
SRAM, a second microcontroller (Mitsubishi M37477M2) that belongs to the
drive-by-wire system, CAN transceiver, ISO 9141 K-line driver, knock filter IC.
[wiki: Siemens MS43 PCB Components]

## Memory layout

Offsets are positions in a 524,288 byte full file.

MS43 (stock 430069 and MS43X001):

| Range | Content |
| --- | --- |
| 0x00000-0x0FFFF | bootloader, immobiliser data, user information fields (UIF) |
| 0x10000-0x6FFFF | program |
| 0x70000-0x7FFFF | calibration, 64 KiB (the "partial") |

MS42 0110C6:

| Range | Content |
| --- | --- |
| 0x00000-0x0FFFF | bootloader, immobiliser data, UIF |
| 0x10000-0x3FFFF | program, part 1 |
| 0x40000-0x47FFF | unused |
| 0x48000-0x4FFFF | calibration, 32 KiB (the "partial") |
| 0x50000-0x7FFFF | program, part 2 |

[wiki: Siemens MS43#Memory Layout; wiki: Siemens MS42#Memory Layout]

The boot section is written once by design. Over the OBD port it cannot be
rewritten. See [flashing.md](flashing.md). [wiki: How to connect#OBD Programming]

## Board parts that matter for modifications

| Function | Part and pins (MS43) | Matters when |
| --- | --- | --- |
| Ignition drivers | six IGBTs (14CL40, later BTS2140-1B), cylinder 6 top, 1 bottom | coil swaps, a dead channel |
| Injector drivers | two TY94084FB; cyl 1-3 on X60003.33/34/35, cyl 4-6 on X60003.36/37/38 | injector wiring faults |
| Throttle H-bridge | MC33186DH, X60003.43 and .44 | throttle faults |
| VANOS solenoids | low-side driver ATM38E, intake X60003.40, exhaust X60003.41 | wiring |
| DISA | ATM39B, X60003.49 | intake manifold swaps |
| Temperature inputs | via HC4851 multiplexer: coolant and oil with 828 Ohm pull-up, intake air 2.49 kOhm | non-stock sensors |
| Ambient pressure | on board, Motorola MPXAZ4115A or Infineon KP120 | swapping DMEs or files |
| Supplies | 5 V rails of 450 mA, 100 mA and 50 mA | adding sensors |

[wiki: Siemens MS43 PCB Components]

Full pin tables are in [pinouts-ms43.md](pinouts-ms43.md) and [pinouts-ms42.md](pinouts-ms42.md).

Hardware work that MS43X001 features need:

- MAP sensor input X60004.15: the 5 V supply needs a solder bridge on the board or a
  tap on the throttle body 5 V wire. [wiki: MS43X Custom Firmware#Hardware Prerequisites]
- Boost solenoid output X60003.50: add a MOSFET, a zener and two resistors to the board.
  [wiki: MS43X Enable Boost Controller Output; wiki: MS43X Custom Firmware#Designated I/O]
- Flex fuel uses the "EGT pre-cat bank 1" input, which is not wired to the connector
  from the factory (X60002.2). [wiki: MS43X Custom Firmware#Hardware Prerequisites]

Stock-software logging can borrow unused inputs (rear lambda, secondary air MAF, DMTL,
fuel cap, EGT): 8 or 9 spare analog inputs, depending on whether the board has pencil
coil detection. [wiki: TunerPro MS43 Community Patchlist#DS2 Logging Extensions]

## Variant switches

Constants in the calibration (stock 430069; MS43X001 keeps them except `c_conf_teg`).
The full value list is on the wiki. [wiki: Siemens MS43#Switches; xdf43: c_conf_*; xdf43x: c_conf_*]

| Item | Meaning | Values in the 18 published 430069 images |
| --- | --- | --- |
| `c_conf_cat` | lambda sensor layout: 0, 1 learn (single/dual bank), 2, 3 fixed with monitor sensors, 4 learn. MS43X001 adds 5 (one bank) and 6 (two banks), pre-cat sensors only | 3 on US, 4 on all others |
| `c_conf_dmtl` | tank leak module | 1 on US only |
| `c_conf_eobd` | MIL distance over OBD | 0 on US only |
| `c_conf_tco_ex` | thermostat diagnosis from radiator outlet | 1 on US only |
| `c_conf_sap` | secondary air pump: 0 learn, 1 none, 2 without flow meter, 3 with | 2 on US; 1 on E46 B30 EU2, E46 B30 EU4 RHD and E53 EU4; 0 on the rest |
| `c_conf_cru_main_swi` | cruise main switch; 1 = Z3 | 1 on Z3 only |
| `c_conf_ef` | exhaust flap | 0 on E39 and E53, 1 on E46 and Z3 |
| `c_conf_ecf` | electric cooling fan | 0 on Z3 only |
| `c_conf_cha_cdn_bat` | charge balancing idle: 0 off, 1 MT, 2 AT, 3 both | 0 on E39, 2 on the rest |
| `c_conf_tq_lim_gear` | first gear torque limit (`c_tq_max_gear`) | 0 in all 18 images |
| `c_conf_n_hys_puc`, `c_conf_n_hys_puc_dri` | fuel cut hysteresis, MT and AT | see the image |

[bin: MS43_MS430069_*]

The wiki names the E53 as the user of the first gear limit, but both stock E53 430069
images hold 0. [wiki: Siemens MS43#Torque Management; bin: MS43_MS430069_E53_M54B30_*]

- Changing `c_conf_cat`: unplug the lambda sensors the new layout does not use, then
  reset the "learned variants" adaptation. [wiki: Siemens MS43#Switches]
- Secondary air pump removed (MS43 only, MS42 has no `c_conf_sap`): `c_conf_sap` = 1, then
  reset learned variants.
  [wiki: Siemens MS43#Secondary Air Pump Removal]

MS42 has `c_conf_vepu` (venturi pump). Its definition has no `c_conf_teg`,
`c_conf_tq_lim_gear`, `c_conf_sap`, `c_conf_dmtl` or `c_conf_cha_cdn_bat`.
[wiki: Siemens MS42#Switches; xdf42: c_conf_*]

## Automatic variant detection

The DME decides these by itself, stores the result, and repeats the detection only after
the "learned variants" adaptation is cleared (ambient sensor excepted).

| What | How it is detected | Software |
| --- | --- | --- |
| Gearbox | CAN `EGS1` seen = automatic; `SSG1` seen = automated manual; neither = manual | MS43; MS42 has no SSG case |
| Air conditioning | CAN `INSTR3` seen | MS43, MS42 |
| Steering angle sensor | CAN `LWS1` seen | MS43 |
| Ignition coils | X60002.12 wired to terminal 87 = pencil coils; open = 300 g coils | MS43 from 430055 |
| Ambient pressure sensor | pin voltage against `c_v_var_amp`: below = Motorola, else Infineon | MS43 from 430055 |

[wiki: Siemens MS43#Gearbox Variant Detection, Siemens MS43#Air Conditioning System Detection, Siemens MS43#Steering Angle Sensor Detection, Siemens MS43#Ignition Coil Detection, Siemens MS43#Ambient Pressure Sensor Detection; wiki: Siemens MS42#Gearbox Variant Detection; xdf37: ip_td__vb; xdf55: c_v_var_amp, c_v_var_ign_coil_pc]

Coils:

- Pencil coil detection came with hardware index 04. Each coil type has its own dwell
  and feedback items: `ip_td_300__vb`, `ip_td_pc__vb`, `id_t_igcfb_min_300__n__maf`,
  `id_t_igcfb_min_pc__n__maf`. Multiple spark has its own pair too:
  `ip_td_ign_mpl_300__vb`, `ip_td_ign_mpl_pc__vb`, `c_bd_ign_mpl_300`, `c_bd_ign_mpl_pc`.
  [wiki: Siemens MS43#Ignition Coil Detection; xdf43: ip_td_*, id_t_igcfb_min_*]
- Pencil coils on an index 03 DME, or without the X60002.12 jumper, run on the `_300`
  tables. Copy the `_pc` values into all the `_300` items above.
  [wiki: Siemens MS43#Ignition Coil Detection]

Ambient sensor:

- The result is stored in the boot section at 0x3EEC-0x3EF1: A5 bytes = Motorola,
  5A bytes = Infineon. [wiki: Siemens MS43#Ambient Pressure Sensor Detection]
- It is learned once. Only a boot mode write of FF to those six bytes resets it.
  [wiki: Siemens MS43#Ambient Pressure Sensor Detection]
- So a boot mode read moved to a DME with the other sensor scales ambient pressure
  wrongly until the six bytes are reset. [wiki: How to connect#Boot Mode Programming]

## Stock firmware

### Who made each image

| Images | Origin |
| --- | --- |
| E46, E46 Compact, E53 430069 | stock 430069 |
| E39 and E36/7 Z3 430069 | 430066 calibration ported to the 430069 code by the MS4X team; BMW never released 430069 for these cars |
| E46 M52TUB28 430069 | built by the MS4X team from MS42 and early MS45.0 prototype data; no factory 2.8 calibration for MS43 exists |

[repo: ms4x-net/ms43/firmware/README.MD]

When a ported or built image misbehaves, the port is a suspect. Compare with the car's
own original read. [assumed: follows from the provenance; a diff would confirm]

The first 0x70000 bytes (boot and program) are identical in all 18 MS43 430069 images,
so they differ only in calibration. [bin: MS43_MS430069_*]

### MS43 430069 (18 images)

| Chassis | Engine and market |
| --- | --- |
| E46 | M54B22 EU4 LHD, RHD |
| E46 | M54B25 EU4 LHD, RHD; US |
| E46 | M54B30 EU2 LHD, RHD; EU4 LHD, RHD; US |
| E46 Compact | M54B25 EU4 LHD |
| E46 | M52TUB28 EU4 LHD (swap, community built) |
| E39 | M54B25 EU4 LHD; M54B30 EU4 LHD, US |
| E53 | M54B30 EU4, US |
| E36/7 Z3 | M54B30 EU4 |

[bin: MS43_MS430069_*]

The wiki also lists an E39 M54B22 EU4 file that the repository copy does not have.
[wiki: Firmware Files#Siemens MS43; repo: ms4x-net/ms43/firmware/README.MD]

MS43X001 base images exist for E39 M54B30, E46 M54B22, B25 and B30 (EU4 LHD) and E46
M54B30 US. [bin: MS43_MS43X001_*] The wiki also links E39 US and Z3 files.
[wiki: MS43X Custom Firmware#Downloads]
The E46 M54B22 image is faulty as published: the MAF table reads four times too much air, 22 load items
stand at twice the stock load and VE table 1 is a copy of table 8. Correct them before the first start:
[ms43x.md](ms43x.md#errors-in-the-published-images).

### MS42 0110C6 (16 images)

| Chassis | Engine and market |
| --- | --- |
| E36/7 Z3 | B20 EU3; B28 EU3 LHD, RHD |
| E38 | B28 EU3 |
| E39 | B20 EU3; B25 and B28 EU3 LHD, RHD |
| E46 | B20 EU2 CATV, EU3; B24 Thai RHD; B25 and B28 EU3 LHD, RHD |

[bin: MS42_0110C6_*]

### How to choose

1. Match engine, chassis, market and steering side. A car read before any tuning beats
   a public file. [assumed: the car's own read carries its options]
2. Do not look for separate manual and automatic files. The gearbox is detected and both
   limiter sets are in one file (`id_n_max_mt__gear`, `id_n_max_at__gear`).
   [wiki: Siemens MS43#Gearbox Variant Detection; xdf43: id_n_max_*]
3. LHD and RHD differ in the exhaust temperature model (catalyst layout); US and EU
   differ in diagnosis setup. [wiki: Firmware Files]

Size of the differences, as changed item names against E46 M54B30 EU4 LHD: RHD 42,
EU2 20, E39 102, Z3 119, E53 176, US 283, M54B25 964.
[bin: MS43_MS430069_*]

The engine needs its own file: between B30 and B25 the load, ignition, fuel time,
pedal and idle items all move. [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD]

Vehicle speed limit (`c_vs_max_mt_1`) is a quick market tell: 206 km/h in the US images
and the E53 EU4, 240 to 255 km/h in the other EU images.
[bin: MS43_MS430069_*]

## Flaws to look for

- Calibration of the wrong engine: compare the file against the stock image for the
  engine on the car, not only the one the owner names. [assumed]
- US car flashed with an EU file or the reverse: `c_conf_cat`, `c_conf_dmtl`,
  `c_conf_tco_ex` and `c_conf_eobd` disagree with the hardware.
  [bin: MS43_MS430069_E46_M54B30_US, MS43_MS430069_E46_M54B30_EU4_LHD]
- Pencil coils without detection and `_300` tables left stock: wrong dwell.
  [wiki: Siemens MS43#Ignition Coil Detection]
- Gearbox or sensors changed without clearing learned variants: the old variant is
  still active. [wiki: Siemens MS43#Gearbox Variant Detection]
- Ambient pressure in a key-on log far from local barometric pressure after a DME or
  file swap: check 0x3EEC-0x3EF1. [assumed: from the detection logic; a log would confirm]
