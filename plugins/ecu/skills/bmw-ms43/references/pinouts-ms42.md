# BMW MS43: MS42 pinout (M52TU)

Contents (read only the section you need):

- Source and layout
- X60001 and X60002
- X60003 engine
- X60004 vehicle
- X60005 ignition
- What differs from MS43
- Spare inputs
- Flaws to look for
- What a log shows

## Source and layout

Holds for MS42 (0110C6). Same five connectors as MS43 (9, 24, 52, 40, 9 pins). The page gives no wire colours; do not carry MS43 colours over without checking the harness. Pins not listed are empty. Each table is from [wiki: Siemens MS42 Pinout].

## X60001 and X60002

| X60001 pin | Signal |
|---|---|
| 1 | terminal 15 in (ignition coil relay K6326) |
| 3 | diagnostic K-line TXD |
| 4, 5, 6 | ground (X6454) |
| 7 | terminal 30 |
| 8, 9 | terminal 87 |

| X60002 pin | Signal |
|---|---|
| 1, 13 | pre-cat O2 heater PWM, bank 1, bank 2 |
| 2 | reversing light switch in |
| 3, 4 | gearbox CAN low, high |
| 6 | gearbox diagnostic TXD2 |
| 7, 19 | post-cat O2 heater PWM, bank 1, bank 2 |
| 12 | DMTL 3-way valve out (US only) |
| 14, 15 | pre-cat O2 signal, bank 1, bank 2 |
| 16, 18 | post-cat O2 signal, bank 1, bank 2 |
| 20, 21 | pre-cat O2 ground, bank 1, bank 2 |
| 22, 24 | post-cat O2 ground, bank 1, bank 2 |
| 23 | main relay control |

[wiki: Siemens MS42 Pinout#X60001 - Voltage Supply, Siemens MS42 Pinout#X60002 - Peripherals]

## X60003 engine

| Pin | Signal |
|---|---|
| 1, 17 | MAF signal, MAF ground |
| 2, 15 | exhaust cam sensor signal, ground |
| 3 | suction jet pump shut-off valve out |
| 4, 7 | +5 V throttle body circuit 1, circuit 2 |
| 5, 18 | intake cam sensor signal, ground |
| 8, 21 | crank sensor signal, ground |
| 9 | throttle body circuit 2, "pedal value sensor" signal |
| 10 | throttle body circuit 2, throttle position signal |
| 12 | engine start feedback in |
| 13 | alternator charge lamp in |
| 14, 20 | throttle body ground circuit 1, circuit 2 |
| 16 | throttle body circuit 1, "pedal value sensor" signal |
| 19 | throttle body circuit 1, throttle position signal |
| 22, 23 | intake air temperature, ground |
| 24, 25 | coolant temperature, ground |
| 26 | oil pressure switch in |
| 27, 28 | oil temperature, ground |
| 29, 30 | knock cyl 1-3 (A, B) |
| 31, 32 | knock cyl 4-6 (A, B) |
| 33-38 | injectors 1-6 |
| 39 | oil level sensor PWM in |
| 40, 41 | VANOS intake, exhaust solenoid |
| 42 | tank vent valve |
| 43, 44 | throttle motor 1, 2 |
| 45 | map-controlled thermostat |
| 46, 47 | idle valve closing, opening coil |
| 48 | knock sensor shield |
| 49 | DISA flap |
| 52 | secondary air valve |

[wiki: Siemens MS42 Pinout#X60003 - Engine]

## X60004 vehicle

| Pin | Signal |
|---|---|
| 1 | charge lamp out to cluster |
| 2 | engine start feedback out to cluster |
| 3 | secondary air pump relay |
| 4 | electric fan PWM |
| 10 | fuel pump relay |
| 11 | oil pressure out to cluster |
| 17 | engine speed signal |
| 18 | exhaust flap (RHD) |
| 19 | reversing light out to cluster |
| 21 | oil level PWM out to cluster |
| 22 | rear right wheel speed from ABS unit |
| 23 | clutch switch |
| 24 | brake light switch |
| 26 | terminal 15 (fuse F29) |
| 27 | steering wheel button data |
| 28 | brake light test switch |
| 29 | A/C compressor relay |
| 30 | DMTL pump |
| 32 | engine diagnostic TXD |
| 33 | EWS immobiliser link |
| 34 | DMTL signal 0-5 V |
| 35 | cruise interface ground (Z3) |
| 36, 37 | CAN high, low |
| 38, 39 | radiator outlet temperature ground, signal |

[wiki: Siemens MS42 Pinout#X60004 - Vehicle]

## X60005 ignition

1 coil 3, 2 coil 2, 3 coil 1, 5 coil ground, 6 coil current feedback, 7 coil 6, 8 coil 5, 9 coil 4. Same as MS43. [wiki: Siemens MS42 Pinout#X60005 - Ignition]

## What differs from MS43

| Area | MS42 | MS43 |
|---|---|---|
| Accelerator pedal | cable to the throttle body: no pedal sensor pins on X60004 | pedal sensor on X60004.7-9 and .12-14 |
| Throttle body wiring | two 5 V circuits, X60003.4, .7, .9, .10, .14, .16, .19, .20 | one supply .7, signals .10 and .19, ground .20 |
| Cluster signals | charge lamp, start feedback, oil pressure, oil level pass through the DME (X60003.12, .13, .26, .39 to X60004.2, .1, .11, .21) | wired directly, not through the DME |
| Reversing light | X60002.2 in, X60004.19 out | none |
| X60004.34 | DMTL signal | fuel cap switch |
| X60003.3 | suction jet pump | unused spare |
| Pencil coil detect | none | X60002.12 |
| Secondary air MAF | none | X60004.15 signal, .5 ground |
| Tank leak module | signal X60004.34, pump X60004.30, valve X60002.12 | signal X60004.20, pump X60004.30, heater X60003.51 |

[wiki: Siemens MS42 Pinout, Siemens MS43 Pinout, HowTo: Convert M52TU Engine to MS43#Cluster Signals Adapter]

Running an M52TU on MS43 needs harness adapters; see [engine-swaps.md](engine-swaps.md). [wiki: HowTo: Convert M52TU Engine to MS43]

## Spare inputs

Holds for MS42 with 0110C6.

- The only inputs that can be freed for 0-5 V sensors are the two post-cat O2 inputs: X60002.16 (ground .22) and X60002.18 (ground .24). **Only bank 1, pin 16, can be logged** with the v1.7 patch and log definition; see "What a log shows". The inputs MS43 offers elsewhere are used by MS42 for heater current monitoring. [wiki: TunerPro MS42 Community Patchlist#DS2 Logging Extensions]
- To free them set `c_conf_cat` for no post-cat sensors (0 or 1), zero `c_abc_inc_vls_down` and `c_abc_inc_vls_down_t`, clear variant adaptations. Stock `c_conf_cat` is 3, on the E46 M52TUB20 EU2 image 1. [wiki: Additional Analog Inputs For Logging With MS43#Additional Inputs Available With Software Modification; xdf42: c_conf_cat, c_abc_inc_vls_down, c_abc_inc_vls_down_t; bin: MS42_0110C6_*]
- No spare output is documented on the MS42 page. [wiki: Siemens MS42 Pinout]

## Flaws to look for

- MS43 pin assignments applied to an MS42 harness (X60002.2, X60004.34, X60003.3 differ).
- Extra sensor planned on a pin that exists only on MS43.
- Wideband on X60002.18 for logging: that channel is corrupted. Use X60002.16.

## What a log shows

- `VOLTAGEDLS1` on the v1.7 log is the bank 1 post-cat input (X60002.16), raw * 0.00488 V. [adx42: VOLTAGEDLS1]
- `VOLTAGEDLS2` (X60002.18) is not usable. It is 2 bytes at offset 68 of a 69-byte packet, so its low byte is the checksum and the value is off by up to 1.25 V. Put a logged sensor on bank 1 (X60002.16). [adx42: VOLTAGEDLS1, VOLTAGEDLS2]
