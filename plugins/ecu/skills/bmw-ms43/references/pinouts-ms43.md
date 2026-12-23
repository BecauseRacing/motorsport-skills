# BMW MS43: pinout

Contents (read only the section you need):

- Reading the tables
- X60001 supply (9 pin)
- X60002 peripherals (24 pin)
- X60003 engine (52 pin)
- X60004 vehicle (40 pin)
- X60005 ignition (9 pin)
- Pins for extra sensors and outputs
- MS43X001 inputs and outputs
- Flaws to look for
- What a log shows

## Reading the tables

Holds for MS43 hardware with stock 430069; MS43X001 changes are in their own section. The MS42 pinout is in [pinouts-ms42.md](pinouts-ms42.md). Pins not listed are empty.

Types: in, out, gnd, I/O. Wire: cross section in mm2 and DIN colour (BR brown, BL blue, GE yellow, GN green, GR grey, OR orange, RT red, SW black, VI violet, WS white). "Unused" = provided on the board design but never used in production.

Each table is from [wiki: Siemens MS43 Pinout].

## X60001 supply (9 pin)

| Pin | Type | Wire | Signal |
|---|---|---|---|
| 1 | in | 0.5 GN | terminal 15 (injector relay K6327) |
| 3 | I/O | 0.5 WS/VI | diagnostic K-line TXD |
| 4 | gnd | 1.5 BR/OR | ground 31E (X6454) |
| 5, 6 | gnd | 1.5 BR | power ground (X6458) |
| 7 | in | 1.5 RT | terminal 30 |
| 8 | in | 1.5 RT/WS/GE | terminal 87 (main relay) |
| 9 | in | 1.5 RT/WS/GE | optional injector supply (K6327) |

[wiki: Siemens MS43 Pinout#X60001 - Voltage Supply]

## X60002 peripherals (24 pin)

| Pin | Type | Wire | Signal |
|---|---|---|---|
| 1 | out | 0.5 BR | PWM heater, pre-cat O2 bank 1 |
| 2 | in | - | unused: EGT pre-cat bank 1, 0-5 V (MS43X flex fuel) |
| 3 | I/O | 0.35 SW | gearbox CAN low |
| 4 | I/O | 0.35 GE | gearbox CAN high |
| 5 | in | - | unused: EGT pre-cat bank 2, 0-5 V |
| 6 | I/O | 0.5 WS/VI | gearbox diagnostic TXD2 |
| 7 | out | 0.5 BR | PWM heater, post-cat O2 bank 1 |
| 8, 9 | gnd | - | unused: EGT pre-cat grounds, bank 1 and 2 |
| 10, 11 | gnd | - | unused: EGT post-cat grounds, bank 1 and 2 |
| 12 | in | 0.5 RT/WS | pencil coil detection (main relay voltage) |
| 13 | out | 0.5 BR | PWM heater, pre-cat O2 bank 2 |
| 14 | in | 0.5 GE | pre-cat O2 signal bank 1 |
| 15 | in | 0.5 GE | pre-cat O2 signal bank 2 |
| 16 | in | 0.5 GE | post-cat O2 signal bank 1 |
| 17 | in | - | unused: EGT post-cat bank 2, 0-5 V |
| 18 | in | 0.5 GE | post-cat O2 signal bank 2 |
| 19 | out | 0.5 BR | PWM heater, post-cat O2 bank 2 |
| 20 | gnd | 0.5 SW | pre-cat O2 ground bank 1 |
| 21 | gnd | 0.5 SW | pre-cat O2 ground bank 2 |
| 22 | gnd | 0.5 SW | post-cat O2 ground bank 1 |
| 23 | out | 0.5 BR/WS | main relay K6300 control |
| 24 | gnd | 0.5 SW | post-cat O2 ground bank 2 |

[wiki: Siemens MS43 Pinout#X60002 - Peripherals]

## X60003 engine (52 pin)

| Pin | Type | Wire | Signal |
|---|---|---|---|
| 1 | in | 0.5 GE | MAF signal 0-5 V |
| 2 | in | 0.5 GE | exhaust cam sensor |
| 3 | out | - | unused spare output 1 |
| 5 | in | 0.5 GE | intake cam sensor |
| 7 | out | 0.5 BR/WS | +5 V throttle body |
| 8 | in | 0.5 GE | crank sensor |
| 10 | in | 0.5 BR/BL | throttle pot 2 |
| 11 | out | - | unused spare output 3 |
| 15 | gnd | 0.5 BR | exhaust cam sensor ground |
| 17 | gnd | 0.5 SW | MAF ground |
| 18 | gnd | 0.5 BR | intake cam sensor ground |
| 19 | in | 0.5 BR/VI | throttle pot 1 |
| 20 | gnd | 0.5 BR/GR | throttle body ground |
| 21 | gnd | 0.5 BR | crank sensor ground |
| 22 | in | 0.5 GR | intake air temperature |
| 23 | gnd | 0.5 GR/BR | intake air temperature ground |
| 24 | in | 0.5 BR/RT | coolant temperature |
| 25 | gnd | 0.5 GR/BR | coolant temperature ground |
| 27 | in | 0.5 RT/BL | oil temperature |
| 28 | gnd | 0.5 GR/BR | oil temperature ground |
| 29, 30 | in | 0.5 GE, SW | knock sensor cyl 1-3 (A, B) |
| 31, 32 | in | 0.5 GN, BR | knock sensor cyl 4-6 (A, B) |
| 33 | out | 0.75 BR/WS | injector 1 |
| 34 | out | 0.75 BR/RT | injector 2 |
| 35 | out | 0.75 BR/GE | injector 3 |
| 36 | out | 0.75 BR/BL | injector 4 |
| 37 | out | 0.75 BR/GN | injector 5 |
| 38 | out | 0.75 BR/VI | injector 6 |
| 40 | out | 0.5 GN/BL | PWM VANOS intake |
| 41 | out | 0.5 GN/VI | PWM VANOS exhaust |
| 42 | out | 0.5 BR | PWM fuel tank vent valve |
| 43 | out | 0.75 GR/WS | throttle motor 1 |
| 44 | out | 0.75 BR/SW | throttle motor 2 |
| 45 | out | 0.5 GR/BR | map-controlled thermostat |
| 46 | out | 0.5 WS/GN | idle valve closing coil |
| 47 | out | 0.5 WS/GE | idle valve opening coil |
| 48 | gnd | shield | knock sensor shield |
| 49 | out | 0.5 BR/BL | DISA flap |
| 50 | - | - | empty in production (MS43X boost solenoid) |
| 51 | out | 0.75 SW/RT | PWM DMTL heater |
| 52 | out | 0.5 BR/WS | secondary air valve |

[wiki: Siemens MS43 Pinout#X60003 - Engine]

## X60004 vehicle (40 pin)

| Pin | Type | Wire | Signal |
|---|---|---|---|
| 3 | out | 0.35 BR/BL | secondary air pump relay |
| 4 | out | 0.5 SW/GN | PWM electric fan |
| 5 | gnd | 0.5 SW/GE | secondary air MAF ground |
| 7 | gnd | 0.35 BR/GN | pedal sensor 1 ground |
| 8 | in | 0.35 WS | pedal sensor 1 signal |
| 9 | out | 0.35 GE | +5 V pedal sensor 1 |
| 10 | in | 0.35 SW/VI | fuel pump relay signal (the page types it as input) |
| 12 | gnd | 0.35 BR | pedal sensor 2 ground |
| 13 | in | 0.35 WS/GN | pedal sensor 2 signal |
| 14 | out | 0.35 GE/GN | +5 V pedal sensor 2 |
| 15 | in | 0.5 SW/RT | secondary air MAF signal 0-5 V |
| 16 | out | - | unused spare output 4 |
| 17 | out | 0.35 SW | engine speed signal to OBD socket |
| 18 | out | 0.5 GR/VI | exhaust flap (xi and 3.0) |
| 20 | in | 0.5 SW/GN | DMTL signal 0-5 V |
| 22 | in | 0.35 WS/GN | rear right wheel speed from ABS unit |
| 23 | in | 0.35 BL/BR | clutch switch |
| 24 | in | 0.35 BL/RT | brake light switch |
| 26 | in | 0.5 GN/VI | terminal 15 (fuse F29) |
| 27 | in | 0.35 BL/SW | steering wheel button data |
| 28 | in | 0.35 BR/GR | brake light test switch |
| 29 | out | 0.5 SW/BL | A/C compressor relay |
| 30 | out | 0.75 BR/BL | DMTL pump |
| 32 | I/O | 0.5 WS/VI | engine diagnostic TXD (OBD socket) |
| 33 | I/O | 0.35 SW/VI | EWS immobiliser link |
| 34 | in | - | fuel cap switch input |
| 35 | gnd | 0.5 BR/OR | cruise interface ground (Z3) |
| 36 | I/O | 0.5 GE/RT | chassis CAN high |
| 37 | I/O | 0.5 GE/BR | chassis CAN low |
| 38 | gnd | 0.35 SW/GN | radiator outlet temperature ground |
| 39 | in | 0.35 SW/GR | radiator outlet temperature |

[wiki: Siemens MS43 Pinout#X60004 - Vehicle]

The page lists pin 19 as an output with no description, and pin 6 as empty (the MAP retrofit puts +5 V on it). [wiki: Siemens MS43 Pinout, Siemens MS43 Retrofit MAP Sensor]

## X60005 ignition (9 pin)

| Pin | Type | Wire | Signal |
|---|---|---|---|
| 1 | out | 1.5 SW/GE | coil 3 |
| 2 | out | 1.5 SW/RT | coil 2 |
| 3 | out | 1.5 SW/WS | coil 1 |
| 5 | gnd | 2.5 BR | coil ground (X6458) |
| 6 | in | 0.5 BR | coil current feedback |
| 7 | out | 1.5 SW/VI | coil 6 |
| 8 | out | 1.5 SW/GN | coil 5 |
| 9 | out | 1.5 SW/BL | coil 4 |

[wiki: Siemens MS43 Pinout#X60005 - Ignition]

## Pins for extra sensors and outputs

Holds for stock 430069. Inputs are 0-5 V, 10 bit (4.88 mV); a 12 V signal needs a divider. [wiki: Additional Analog Inputs For Logging With MS43]

| Pin | Needs | Notes |
|---|---|---|
| X60004.15 secondary air MAF | nothing | 4.7 kohm pull-down; sensors that can only drive 0.2 mA (B38/B48/B58/S58 TMAP) need it changed to more than 20 kohm |
| X60004.20 DMTL signal | nothing | only free where no DMTL module is fitted |
| X60004.34 fuel cap | nothing | 4.7 kohm pull-up to 5 V, so it reads an NTC directly; the resistor can be removed |
| X60002.16, X60002.18 post-cat O2 | calibration | `c_conf_cat` = 0 or 1, `c_abc_inc_vls_down` = 0, `c_abc_inc_vls_down_t` = 0, clear variant adaptations; see [sensors.md](sensors.md) |
| X60002.2, .5, .12, .17 EGT | soldering | not wired to the connector; bridge the pads on the board, ideally with 20 kohm in series. Do not use .12 on a pencil coil car: it carries main relay 12 V. Leave `c_conf_teg` at stock 1 (no sensors fitted) |

[wiki: Additional Analog Inputs For Logging With MS43#Additional Inputs Available Without Modification, Additional Analog Inputs For Logging With MS43#Additional Inputs Available With Software Modification, Additional Analog Inputs For Logging With MS43#Additional Inputs Available With Hardware Modification; xdf43: c_conf_cat, c_abc_inc_vls_down, c_abc_inc_vls_down_t, c_conf_teg; bin: MS43_MS430069_*]

The logging article calls the DMTL analog input X60003.51. The pinout has X60003.51 as the DMTL heater output and X60004.20 as the DMTL signal; use X60004.20. [wiki: Additional Analog Inputs For Logging With MS43, Siemens MS43 Pinout]

Outputs:
- X60003.3, X60003.11, X60004.16: unused spare outputs; driver type and software control are not documented. [wiki: Siemens MS43 Pinout]
- X60003.50: unused switched-ground output, needs added parts on the board (MS43X001 boost solenoid). [wiki: MS43X Enable Boost Controller Output]
- X60003.42 tank vent PWM: the patchlist and older builds use it for boost control, at the cost of the vent function. [patch43: Boost Control]
- +5 V for a new sensor: bridge X60004.9 to X60004.6 (board or Y lead), or tap X60003.7. A short on that lead takes down the pedal sensor or throttle supply with it. [wiki: Siemens MS43 Retrofit MAP Sensor#Create Additional +5V Output, Audi RS4 MAF Sensor Conversion]

## MS43X001 inputs and outputs

Holds for MS43X001. Assignments are fixed; they cannot be moved in the calibration. [wiki: MS43X Custom Firmware#Designated I/O]

| Pin | Signal | Suggested wire | Hardware work |
|---|---|---|---|
| X60002.2 | flex fuel sensor 0-5 V | 0.5 VI/BL | solder the EGT input through |
| X60003.50 | boost solenoid, PWM ground | 0.5 VI/GR | MOSFET, Zener and two resistors on the board |
| X60004.15 | MAP sensor signal | 0.5 VI/WS | none for the pin; see MAP retrofit |
| X60004.5 | MAP sensor ground | 0.5 SW | none |
| X60004.6 | +5 V to MAP sensor | 0.5 RT/GN | bridge from X60004.9 or tap throttle 5 V |

[wiki: MS43X Custom Firmware#Designated I/O, MS43X Custom Firmware#Hardware Prerequisites, MS43X Enable Boost Controller Output]

- Immobiliser logic is removed, so X60004.33 (EWS link) does nothing. [wiki: MS43X Custom Firmware#Immobilizer]
- The extended log command carries six analog inputs, usable while their function is off: post-cat O2 bank 1 and 2, DMTL, fuel cap, EGT pre-cat bank 2 (.5), EGT post-cat bank 2 (.17). Volts = raw * 0.01953125. [wiki: MS43X Custom Firmware#Data Logging; adx43x: LSDOWNINPUT1, LSDOWNINPUT2, DTMLINPUT, FUCINPUT, TEGUPINPUT2, TEGDOWNINPUT2]
- Pin features and switches: [ms43x-features.md](ms43x-features.md).

## Flaws to look for

- MS43X001 wideband or MAP wired to the wrong input: the MAP signal is fixed on X60004.15.
- Sensor on X60002.12 of a pencil coil harness (12 V on an ADC input).
- Sensor ground taken from a heater pin (.1, .7, .13, .19): these are PWM outputs, not ground. [wiki: Use Rear O2 Inputs For Analog Sensors]
- Post-cat pins reused while `c_conf_cat` still learns or expects post-cat sensors.

## What a log shows

Voltages on the v2.9 stock log: `VOLTAGEDLS1`, `VOLTAGEDLS2` (post-cat), `SAPMAFINPUTVOL` (X60004.15), `DTMLINPUTVOLTA`, `FUELCAPVOLTAGE`, `VEGTUP1`, `VEGTUP2`, `VEGTDOWN2`. All are raw * 0.00488 V. Pull a sensor plug to confirm which channel moves. [adx43: VOLTAGEDLS1, VOLTAGEDLS2, SAPMAFINPUTVOL, DTMLINPUTVOLTA, FUELCAPVOLTAGE, VEGTUP1, VEGTUP2, VEGTDOWN2]
