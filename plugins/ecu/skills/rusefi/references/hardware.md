# rusEFI: hardware

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Identify the board and firmware target
- 2. Universal boards: what the connector files say
- 3. How tune pin settings map to connector pins
- 4. What the firmware assigns by default
- 5. Output and input electrical types
- 6. Power, grounds and sensor wiring
- 7. Wiring faults and what they look like
- 8. Status LEDs
- 9. Bench test

Use this to identify the board, wire it, check what the firmware assigns by default, and bench-test it.
Pin counts below come from the board's connector `.yaml` files, which generate the TunerStudio pin lists.
"not found" means neither the firmware nor the wiki states it. For anything that will carry current, the
interactive pinout and the schematic for the board revision in hand take precedence over this file. Nothing here was tested on hardware.

## 1. Identify the board and firmware target

- The TunerStudio signature names the target: `rusEFI master.<yyyy.mm.dd>.<target>.<hash>`, for example
  `rusEFI master.2026.12.15.uaefi.3963913530`. [fw: tunerstudio/generated/rusefi_uaefi.ini:47] The .msq stores the
  same string, so a tune file tells you which board it was saved from.
- The target is `SHORT_BOARD_NAME` in the board's `meta-info*.env`. The same file gives the MCU:
  `PROJECT_CPU=ARCH_STM32F4` or `ARCH_STM32F7`. [fw: config/boards/hellen/uaefi/meta-info.env]
  [fw: config/boards/hellen/uaefi/meta-info-uaefi_pro.env]
- `FIRMWARE_ID` in `board.mk` is not the target. super-uaEFI builds with `FIRMWARE_ID` "uaefi" but its target is
  `super-uaefi`. [fw: config/boards/hellen/super-uaefi/board.mk:10] [fw: config/boards/hellen/super-uaefi/meta-info.env]
- Huge and AlphaX Platinum are one board ("previously known as 8chan"), target `alphax-8chan_f7`.
  [wiki: AlphaX-Platinum] [wiki: rusEFI-Huge]
- Proteus F7 legacy (0.6) builds as `proteus_f7` too, with `PROTEUS_LEGACY=TRUE`.
  [fw: config/boards/proteus/meta-info-proteus_legacy.env]
- nano has a release bundle on the wiki but no board folder in this firmware tree. Do not guess its pins. [wiki: nano]
- Wrong bundle for the board = wrong pin map. Every output label in TunerStudio will be wrong, so check the
  signature before diagnosing any wiring fault.

## 2. Universal boards: what the connector files say

Abbreviations: LS low-side, HS high-side, H-br H-bridge (one per DC throttle), VR variable reluctance,
WBO on-board wideband controller (Bosch LSU 4.9). Pins are connector designators as printed on the pinout.

| Board (target, MCU) | Injectors | Coils (5 V logic) | Other LS / HS | H-br | Crank / cam inputs | Knock | CAN | WBO | Conflicts and notes |
|---|---|---|---|---|---|---|---|---|---|
| uaEFI (`uaefi` F4; `uaefi_pro` F7) | 6: B1-B6 (B6 is inj 1, B1 is inj 6) | 6: B10-B15 (not in order, see §3) | LS 6: B7, B8, B9, B16, B17, B18. B17 and B18 can be inj 7 and 8. HS none | 2: A1/A5, A2/A6 | VR: C16/C17 MAX9924 (also Hall), C18/C19 discrete. Hall: C5, C6, C7 | D14 | 1: D7 H, D8 L | 1 (E1-E6) | Wiki: second CAN is a solder option on uaEFI and populated on PRO; on-board MAP and EGT are solder options. [fw: config/boards/hellen/uaefi/connectors/B.yaml] [fw: config/boards/hellen/uaefi/connectors/C.yaml] [fw: config/boards/hellen/uaefi/connectors/D.yaml] [fw: config/boards/hellen/uaefi/connectors/uaefi-A.yaml] [wiki: uaEFI] |
| uaEFI 121 (`uaefi121`, F4) | 8: 44a-51a | 6. Each coil appears on two pins (8a-13a and 27a-32a) | LS 6: 14a, 15a, 16a, 88a, plus 86a, 87a (relay-capable "HOT"). HS 1: 43a, 2 A [wiki] | 2: 1a/2a, 4a/5a | VR: 17a/18a discrete, 19a/20a MAX9924. Hall: 34a, 35a, 36a (VSS) | 81a | 1: 82a H, 83a L | 2 | SD card fixed. [fw: config/boards/hellen/uaefi121/connectors/uaefi121.yaml] [wiki: uaefi121] |
| super-uaEFI (`super-uaefi`, F7) | 8: 13B..8B are inj 1..6, 19B inj 7, 18B inj 8 | 6: 2B-7B | LS 6: 20B, 21B, 22B, 31C, plus 29C, 30C ("HOT"). HS 1: 20D, 2 A [wiki] | 2: 6D/7D, 4D/5D | VR: 10D/11D MAX9924, 12D/13D discrete. Hall: 8A (VSS), 17A, 9A | 9D | 1: 19D H, 18D L | 2 | SD removable. Firmware default fan is 29C, which the yaml labels "fuel relay" (§4). [fw: config/boards/hellen/super-uaefi/connectors/60pin.yaml] [fw: config/boards/hellen/super-uaefi/connectors/C-34pins-4k.yaml] [fw: config/boards/hellen/super-uaefi/connectors/26pin_4k.yaml] [wiki: super-uaEFI] |
| Huge / AlphaX Platinum (`alphax-8chan_f7`; F4 `alphax-8chan`) | 12: 1D-7D, 13D, 19D, 26D, 25D, 24D | 12 on connector C | LS: VVT1-4, fan 10D, main 11D, NOS 12D, fuel pump 9D, tach 15D, boost 22D, LS1-LS7. HS: 5C, 6C, 7C | 4: ETB, DC1, DC2, DC3 | VR1 1B/2B MAX9924, VR2 3B/4B, VR3 5B/6B (shares pin with Hall 2), VR4 7B/13B. Hall 1-5, VSS 26A | 22B, 21B | 2 | 2 | Wiki: 3 VR, 5 Hall, no HS; yaml: 4 VR, 6 Hall-type, 3 HS. Temp pull-ups switchable (§4). [fw: config/boards/hellen/alphax-8chan/connectors/8chan-A-B.yaml] [fw: config/boards/hellen/alphax-8chan/connectors/8chan-C.yaml] [fw: config/boards/hellen/alphax-8chan/connectors/8chan-D.yaml] [wiki: rusEFI-Huge] [wiki: ECU-Comparison] |
| Power4GDI (`alphax-4k-gdi`, F7) | 4 port: 4A..1A are inj 1..4. 4 direct (GDI) with own + and -: 8B/9B inj 1 .. 2B/3B inj 4. HPFP 1B/10B | 4: 14B..11B are coil 1..4 | LS: main 5A, fuel pump 7A, fan 8A, fan 2 9A, VVT1-4 29A-32A, wastegate 33A, AC 34A | 2: DC 25A/17A, ETB 25B/17B | Crank 11A/10A MAX9924, cam 13A/12A discrete, VSS 15A/14A discrete. Digital 21A, 22A, 27A, 28A, flex 18A | 16A | 1: 15B H, 16B L | 1 | ECU-Comparison: no VR, 1 Hall, 6 analog, 1 DC output, no baro. Firmware: 3 VR pairs, 8 analog, 2 H-bridges, baro pins set. Firmware maps default injectors to the port outputs. [fw: config/boards/hellen/alphax-4K-GDI/connectors/gdi-A.yaml] [fw: config/boards/hellen/alphax-4K-GDI/connectors/gdi-B.yaml] [fw: config/boards/hellen/alphax-4K-GDI/board_configuration.cpp:16-36] [wiki: ECU-Comparison] |
| Proteus (`proteus_f7`; `proteus_f4` for 0.3-0.5 and 0.7) | Lowside 1-9 typed injector, Lowside 10-12 "injector or relay" | 12 on black35 | Lowside 13-16 with flyback. HS 4: black35 1, 2, 13, 14 | 2: black23 7/6, 15/8 | VR1 black23 5/13, VR2 4/12. Digital 1-6 on black23 | white35 34, 35 | 2: black23 17 H/16 L, 22 H/21 L | none | LS 4 A and HS 3 A in Proteus-Manual; 3 A and 1 A in Hardware. [fw: config/boards/proteus/connectors/black35.yaml] [fw: config/boards/proteus/connectors/black23.yaml] [fw: config/boards/proteus/connectors/white35.yaml] [wiki: Proteus-Manual] [wiki: Hardware] |
| microRusEFI (`mre_f4`, `mre_f7`, `mre-legacy_f4`) | 4: pins 37, 38, 41, 42 | 4: pins 9-12 | LS 2: pin 7 (VVT), pin 3 (idle). GP out 1-4 (pins 35, 34, 33, 43), GP out 5-6 (pins 14, 13). Main relay control pin 29 | 1: pin 4 +, pin 8 - | Crank 45 (VR+ or Hall), 46 (VR-, leave open for Hall). Cam Hall 25 | none | 1: 48 H, 47 L | none | Wiki: legacy board, 4 cylinders only. [fw: config/boards/microrusefi/connectors/main.yaml] [wiki: microRusEFI-Manual] |
| AlphaX 4chan (`alphax-4chan`, `alphax-4chan_f7`) | 6: A8, B8, D1, E1, aux X2, X4 | 6: A6, A7, D6, D7, aux X6, X8 | LS: pump A3, fan C1, idle C8, idle2 F1, VVT F2, F4, main F5, boost D2, NOS E2, tach A4. HS 2 on aux X9, X10 ("2A-ish") | 1: F8 +, E8 - | Crank C2/C3 (VR or Hall), cam E5/E6 VR or E6 Hall, C7 cam Hall or VR, digital C4, D3, E3, E4, flex E7 | F3, shared with digital 5 | 1: C5 H, C6 L | none | Wiki: 4 inj, 4 coils; the extra 2 of each are on the aux connector. Several pins differ by revision (F2, F4, A4). [fw: config/boards/hellen/alphax-4chan/connectors/main.yaml] [fw: config/boards/hellen/alphax-4chan/connectors/alphax-4chan-aux.yaml] [wiki: AlphaX-4chan] |
| AlphaX 2chan (`alphax-2chan`, F4) | 4: A8, B8, aux X2, X4 | 4: A6, A7, aux X6, X8 | LS: pump A3, fan C1, idle C8, tach A4. HS 2: aux X9, X10 | none | Crank C2/C3 (VR or Hall), cam C7, digital C4 | not found | 1: C5 H, C6 L | none | Firmware assigns only 2 injectors and 2 coils (§4). [fw: config/boards/hellen/alphax-2chan/connectors/main.yaml] [fw: config/boards/hellen/alphax-2chan/connectors/alphax-2chan-aux.yaml] |
| AlphaX Gold (`alphax-gold`, F7) | 8: 4B..1B are inj 1..4, 4A..1A are inj 5..8 | 8: 13B..10B coil 1..4, 13A..10A coil 5..8 | LS: 5A (labelled "Main Relay", described "Fuel Pump Relay"), pump 5B, idle 6B, tach 14B, LS3-5 6A-8A | 2: ETB 17A/25A, DC 18A/26A | VR 1-3 share pins with digital inputs; VR3 is MAX9924 | 21A, 22A | 1: 7B H, 8B L | 2 | Wiki page has no specs. [fw: config/boards/hellen/alphax-gold/connectors/34pins-3k-A.yaml] [fw: config/boards/hellen/alphax-gold/connectors/34pins-4k-B.yaml] |
| AlphaX Silver (`alphax-silver`; rev A `alphax-silver-a`) | 4: 4A..1A are inj 1..4 | 4: 13A..10A coil 1..4 | LS: pump 5A, idle 6A, tach 14A, boost X2, VVT2 X3, VVT1 X4 | 1: X6 +, X1 - | MAX9924 VR on 24A/25A or Hall 1-2; discrete VR on 16A/17A or Hall 3-4 | 15A | 1: 7A H, 8A L | 1 | Wiki: 4 extra outputs with flyback; up to 8 injectors with diodes removed. [fw: config/boards/hellen/alphax-silver/connectors/alphax-silver.yaml] [fw: config/boards/hellen/alphax-silver/connectors/alphax-silver-aux.yaml] [wiki: AlphaX-Silver] |
| small-can-board (`small-can-board`, F4) | none | none | 4 LS "5A": A7, A8, B8, C8, assigned to Lua outputs | none | 1 digital/SENT, C3 (2.7 k pull-up) | none | 2: C5/C6, A3/A4 | none | Wiki: 3 analog, 3 digital; yaml: 8 analog/digital pins. [fw: config/boards/hellen/small-can-board/connectors/small.yaml] [fw: config/boards/hellen/small-can-board/board_configuration.cpp:21-24] [wiki: Small-CAN-Board] |

Sensor supply and grounds per board are in the same yaml files (types `5v`, `agnd`, `gnd`, `12v`). Wire every
sensor return to an `agnd` (sensor ground) pin, never to a `gnd` (power ground) pin. [wiki: Grounding]

### OEM plug-and-play boards

These follow the original car harness. The yaml `pin:` is the OEM connector cavity. Read the yaml before
re-using any spare pin.

| Board | Target | Connector file | Wiki |
|---|---|---|---|
| Nissan 121 | `hellen121nissan` | [fw: config/boards/hellen/hellen121nissan/connectors/main.yaml] | [wiki: Hellen-121-Nissan] |
| VAG 121 | `hellen121vag` | [fw: config/boards/hellen/hellen121vag/connectors/main.yaml] | [wiki: Hellen121VAG] |
| Mercedes 128 | `hellen128` | [fw: config/boards/hellen/hellen128/connectors/main.yaml] | [wiki: Hellen-128-Mercedes] |
| Hyundai 154 | `hellen154hyundai`, `hellen154hyundai_f7` | [fw: config/boards/hellen/hellen154hyundai/connectors/main.yaml] | [wiki: Hellen-154-Hyundai] |
| Honda K | `hellen-honda-k` | [fw: config/boards/hellen/hellen-honda-k/connectors/main.yaml] | [wiki: Hellen-125-Honda-K] |
| Miata NA6 | `hellenNA6` | [fw: config/boards/hellen/hellenMiataNA6/connectors/main.yaml] | [wiki: Hellen64-Miata-NA6-94] |
| Miata NA 1996 | `hellenNA8_96` | [fw: config/boards/hellen/hellenMiataNA96/connectors/main.yaml] | [wiki: Hellen-NA96] |
| Miata NB1 | `hellen-nb1` | [fw: config/boards/hellen/hellenMiataNB1/connectors/main.yaml] | [wiki: Hellen-NB1] |
| Miata NB2 | `hellen72` | [fw: config/boards/hellen/hellenMiataNB2/connectors/main.yaml] | [wiki: Hellen-NB2] |

Builds are switched off in this tree for Hellen 81, Hellen 88 BMW, Hellen 112-17 and GM E67. Coyote and
Hyundai PB have connector files only. Treat any pin claim for those as unverified.
[fw: config/boards/hellen/hellen-gm-e67/meta-info.env.disable] [fw: config/boards/hellen/hellen81/meta-info.disabled_env]

## 3. How tune pin settings map to connector pins

- Pin settings are enums whose option text is "<connector pin> <yaml ts_name>", for example
  `B1 injector output 6`, `D9 MAP`, `A7 Voltage From Key`. Output pins use `output_pin_e_list`, event and trigger
  inputs `brain_input_pin_e_list`, analog inputs `adc_channel_e_list`. [fw: tunerstudio/generated/rusefi_uaefi.ini:109-111]
- The .msq stores the option text, not a number. A real uaEFI tune from 2024: `mainRelayPin` =
  "B9 Main Relay Weak Low Side output 1", `triggerInputPins1` = "C17 VR2-/HALL max9924".
  [repo: java_tools/tune-tools/src/test/resources/online-tune-1615-2024.msq:6-9] The current ini label is
  "B9 Main Relay Weak Low Side output 1 (no flyback here)". Labels change between versions, so compare pins by the
  leading designator, not the full text.
- `INVALID` options are MCU pins with no connector pin on this board. Never pick one.
- CAN, SPI and similar pins (`canTxPin`) use `gpio_list`, raw MCU names such as `PD1`. Leave them at the board
  default. [fw: tunerstudio/generated/rusefi_uaefi.ini:107] [fw: tunerstudio/generated/rusefi_uaefi.ini:216]
- Output numbering is not connector order. uaEFI coils: B15 coil 1, B14 coil 2, B12 coil 3, B11 coil 4, B13 coil 5,
  B10 coil 6. Injectors: B6 inj 1 up to B1 inj 6. [fw: config/boards/hellen/uaefi/connectors/generated_outputs.h:12-30]
- Output modes (`fanPinMode`, `mainRelayPinMode`): "default", "default inverted", "open collector",
  "open collector inverted". Input modes (`brakePedalPinMode`, `clutchUpPinMode`): DEFAULT, PULLUP, PULLDOWN and
  INVERTED variants. `PULLUP` is an input mode only. [fw: tunerstudio/generated/rusefi_uaefi.ini:120-121]
- The yaml `type` field (`inj`, `ign`, `ls`, `hs`, `etb`, `vr`, `hall`, `din`, `av`, `at`, `wbo`, `can`, `5v`,
  `12v`, `gnd`, `agnd`) is a label for the pinout page. Many real pins have no type (uaEFI knock, sensor grounds).
  Read `ts_name` and `function` too.

## 4. What the firmware assigns by default

After a fresh flash or a reset to defaults, only these outputs are assigned. Every other cylinder, relay and
sensor must be set in the tune.

| Board | Injectors / coils set | Main relay / fuel pump / fan | Primary trigger | Thermistor pull-up |
|---|---|---|---|---|
| uaEFI | 6 / 6 [fw: config/boards/hellen/uaefi121/mega-uaefi.cpp:44-60] | B9 / B16 / B8 [fw: config/boards/hellen/uaefi/board_configuration.cpp:93-95] | C17 MAX9924; cams C5, C6; VSS C7 [fw: config/boards/hellen/uaefi/board_configuration.cpp:31-35] | 4700 ohm [fw: config/boards/hellen/uaefi/board_configuration.cpp:49] |
| uaEFI 121 | 6 / 6 (same code) | 86a / 87a / none [fw: config/boards/hellen/uaefi121/board_configuration_uaefi121.cpp:55-56] | not checked | 4700 [fw: config/boards/hellen/uaefi121/mega-uaefi.cpp:22] |
| super-uaEFI | 6 / 6 (same code) | 30C / 31C / 29C [fw: config/boards/hellen/super-uaefi/board_configuration.cpp:82-84] | not checked | 4700 [fw: config/boards/hellen/super-uaefi/board_configuration.cpp:55] |
| Huge | 4 / 4, `cylindersCount` 4 [fw: config/boards/hellen/alphax-8chan/board_configuration.cpp:28-43] | 11D / none / none [fw: config/boards/hellen/alphax-8chan/board_configuration.cpp:126] | 1B (VR1) [fw: config/boards/hellen/alphax-8chan/board_configuration.cpp:48] | 4700 via the Hellen module, plus a switch (below) [fw: config/boards/hellen/hellen_common.cpp:207] |
| Power4GDI | 4 port / 4 [fw: config/boards/hellen/alphax-4K-GDI/board_configuration.cpp:28-36] | 5A / 7A / 8A [fw: config/boards/hellen/alphax-4K-GDI/board_configuration.cpp:52-54] | not checked | 4700 [fw: config/boards/hellen/alphax-4K-GDI/board_configuration.cpp:17] |
| Proteus | 12 / 12 [fw: config/boards/proteus/board_configuration.cpp:14-42] | Lowside 12 / 10 / 11 [fw: config/boards/proteus/board_configuration.cpp:165-167] | not checked | 2700 [fw: config/boards/proteus/board_configuration.cpp:133-134] [fw: config/boards/proteus_meta.h:13] |
| microRusEFI | 4 / 4 [fw: config/boards/microrusefi/board_configuration.cpp:27-37] | not set / GP out 1 / GP out 2 [fw: config/boards/microrusefi/board_configuration.cpp:162] [fw: config/boards/microrusefi/board_configuration.cpp:172] | not checked | 2700 [fw: config/boards/microrusefi/board_configuration.cpp:127-128] |
| AlphaX 4chan | 4 / 4, `cylindersCount` 4 [fw: config/boards/hellen/alphax-4chan/board_configuration.cpp:29-44] | F5 / A3 / C1 [fw: config/boards/hellen/alphax-4chan/board_configuration.cpp:165-167] | not checked | 4700 [fw: config/boards/hellen/alphax-4chan/board_configuration.cpp:128] |
| AlphaX 2chan | 2 / 2 (coil slots 1 and 3) [fw: config/boards/hellen/alphax-2chan/board_configuration.cpp:24-39] | none / A3 / C1 [fw: config/boards/hellen/alphax-2chan/board_configuration.cpp:141-142] | not checked | 4700 [fw: config/boards/hellen/alphax-2chan/board_configuration.cpp:113] |
| AlphaX Gold | 8 / 8, `cylindersCount` 8 [fw: config/boards/hellen/alphax-gold/board_configuration.cpp:26-44] | 5A / none / none [fw: config/boards/hellen/alphax-gold/board_configuration.cpp:124] | not checked | 2700 [fw: config/boards/hellen/alphax-gold/board_configuration.cpp:87] |
| AlphaX Silver | 4 / 4 [fw: config/boards/hellen/alphax-silver/board_configuration.cpp:17-27] | not checked | not checked | 4700 via the Hellen module [fw: config/boards/hellen/alphax-silver/board_configuration.cpp:47] |

- `clt_bias_resistor` and `iat_bias_resistor` ("Pull-up resistor value on your board", dialog "CLT sensor") must
  equal the board's real pull-up. A wrong value skews CLT and IAT across the whole range.
  [fw: tunerstudio/generated/rusefi_uaefi.ini:285] [fw: config/boards/hellen_logic.h:105-112]
- Huge: `boardUseTempPullUp` switches the IAT/CLT pull-ups. "Piggyback Mode" removes them, for sharing a sensor
  with another ECU. Default is with pull-ups. `boardUseCrankPullUp` selects VR or Hall on crank input 1B/2B.
  [fw: config/boards/hellen/alphax-8chan/board_config.txt:1-5] [fw: config/boards/hellen/alphax-8chan/board_configuration.cpp:122]
- super-uaEFI: the default fan output (29C) is the pin the yaml calls "LS6_HOT fuel relay", and the default fuel
  pump output (31C) is "LS4". Wire to match the tune, or change the tune. [fw: config/boards/hellen/super-uaefi/connectors/C-34pins-4k.yaml]
- Proteus: Lowside 12 is both the default main relay and the default injector 12. Fine below 12 cylinders; on a V12
  move the main relay.
- Most Hellen boards and Proteus set on-board baro pins (`lps25BaroSensorScl`) and enable the SD card
  (`isSdCardEnabled`) by default. [fw: config/boards/hellen/uaefi121/mega-uaefi.cpp:66] [fw: config/boards/proteus/board_configuration.cpp:141-157]

## 5. Output and input electrical types

- Coil outputs are 5 V logic. They drive smart coils (igniter inside) directly. A dumb coil needs an igniter
  between output and coil. [wiki: FAQ-Ignition]
- Pin count does not identify a smart coil: some Bosch dumb coils have 3 pins, wasted-spark packs 3 to 5.
  [wiki: FAQ-Ignition]
- uaEFI, uaEFI 121 and super-uaEFI accept on-board IGBT igniters as a solder option (the named part is ISL9V3040D3ST). Stock
  boards expect smart coils. [wiki: uaEFI] [wiki: super-uaEFI] [wiki: uaefi121]
- Coil-per-cylinder, wasted spark and distributor all work; coil outputs need not be used in order.
  [wiki: FAQ-Basic-Wiring-and-Connections]
- Injectors are switched low-side, one output per injector. Only saturated (high-impedance, above 8 ohm)
  injectors are supported. Low-impedance injectors need a series ballast resistor per injector.
  [wiki: FAQ-Basic-Wiring-and-Connections]
- Flyback: uaEFI B7, B16, B17, B18 have flyback diodes; B8 and B9 do not. Put a diode across any inductive load on
  B8 or B9, or use a relay with one. [fw: config/boards/hellen/uaefi/connectors/generated_outputs.h:18-23]
  Proteus Lowside 13-16 have flyback. [fw: config/boards/proteus/connectors/black35.yaml]
- One H-bridge drives one DC throttle. A 4-wire bipolar stepper needs two. Unipolar steppers are not supported.
  [wiki: FAQ-Basic-Wiring-and-Connections]
- uaEFI input conditioning, from the yaml: Hall inputs C5-C7 have a 4.7 k pull-up and are 12 V tolerant; FLEX D5
  has 10 k pull-up; BUTTON1-3 (D2, D10, C9) have a 10 k pull-down and are 12 V tolerant; AUX analog inputs have
  a 500 k pull-down. [fw: config/boards/hellen/uaefi/connectors/C.yaml] [fw: config/boards/hellen/uaefi/connectors/D.yaml]
  So a BUTTON input expects a switch to +12 V. A switch to ground will not register unless the board is changed.
- The uaEFI MAX9924 input (C16/C17) becomes a Hall input when resistor R1 is fitted. [wiki: uaEFI]
- Analog voltage inputs have a weak pull-down and can read a 12 V "active high" switch. Check the board first.
  [wiki: FAQ-Basic-Wiring-and-Connections]

## 6. Power, grounds and sensor wiring

- Two power feeds: key power for the CPU, and main-relay power for drivers, H-bridges and high-sides.
  Battery power is not needed to keep settings. [wiki: FAQ-Basic-Wiring-and-Connections]
- uaEFI: A7 "Voltage From Key", A8 "+12V From Main Relay", A3/A4 power ground, C8 power ground and VR shield,
  C11-C13 and D11-D12 sensor ground, C1, C2, D3, D4 sensor 5 V. [fw: config/boards/hellen/uaefi/connectors/uaefi-A.yaml]
  [fw: config/boards/hellen/uaefi/connectors/C.yaml] [fw: config/boards/hellen/uaefi/connectors/D.yaml]
- Proteus: black23 pin 18 "Battery Sense" from the ignition switch; pin 23 from the main relay output, feeding ETB
  and high-side drivers. Two 5 V sensor supplies (150 mA each per wiki) on white35 9/21/32 and 10/22/33. Protected
  12 V for sensors on white35 11, 12. [fw: config/boards/proteus/connectors/black23.yaml] [fw: config/boards/proteus/connectors/white35.yaml] [wiki: Proteus-Manual]
- ECU-switched main relay: key on, ECU powers up, ECU grounds the relay coil, relay powers injectors, coils and
  ECU drivers. Ignition-switched relay: link the key feed and the relay-output feed so battery voltage reads
  correctly. [wiki: FAQ-Basic-Wiring-and-Connections]
- Grounds: power grounds to block or battery negative with heavy wire; bond engine, battery and chassis with
  straps; keep sensor grounds on the ECU sensor-ground pins; ground VR and knock shields at the ECU end only.
  [wiki: Grounding]
- Knock: two-core shielded cable; signal to the knock pin, sensor's other pin and shield to sensor ground.
  [wiki: FAQ-Basic-Wiring-and-Connections]
- Thermistors: one wire to the ECU input, the other to sensor ground (or the engine block for single-wire
  senders). [wiki: FAQ-Basic-Wiring-and-Connections]
- microRusEFI USB in a harness: shielded all the way, shield not connected at the ECU, one ground path only.
  [wiki: microRusEFI-Manual]

## 7. Wiring faults and what they look like

| Fault | Symptom | Source |
|---|---|---|
| Wrong firmware bundle for the board | Outputs fire the wrong pins; pin labels in TunerStudio do not match the connector | [fw: tunerstudio/generated/rusefi_uaefi.ini:47] |
| Dumb coil on a logic output, no igniter | No spark; possible damage | [wiki: FAQ-Ignition] |
| Low-impedance injector, no ballast | Driver overload | [wiki: FAQ-Basic-Wiring-and-Connections] |
| Sensor return on power ground | Noisy or offset TPS, MAP, CLT; trigger errors | [wiki: Grounding] |
| Bias resistor setting not equal to board pull-up | CLT/IAT wrong over the whole range | [fw: config/boards/hellen_logic.h:105] [assumed] symptom |
| Relay-output feed not wired back on an ignition-switched relay | Battery voltage reads wrong | [wiki: FAQ-Basic-Wiring-and-Connections] |
| Switch to ground on a uaEFI BUTTON input | Input never changes | [fw: config/boards/hellen/uaefi/connectors/D.yaml] [assumed] symptom |
| Only 4 cylinders run on Huge or 4chan with a bigger engine | Extra cylinders never assigned (§4) | [fw: config/boards/hellen/alphax-8chan/board_configuration.cpp:28-43] |
| Injector or coil on the wrong channel | Wrong cylinder fires; only a bench test finds it | [wiki: Bench-Testing] |

## 8. Status LEDs

Most boards: blue comms, red fatal, green engine, orange warning; simple units only blue and red. [wiki: LED-states]

- At start, all LEDs light once then go off. [fw: console/status_loop.cpp:253-258] The bootloader also blinks all
  four. [wiki: LED-states]
- Blue (code): about 33 ms on, 19 ms off; 99 ms on, 59 ms off once USB serial is up; 33 on, 100 off while a tuning
  tool is connected; 500 on, 500 off while a settings write is pending; 450 on, 50 off after a firmware error.
  [fw: console/status_loop.cpp:273-294] The wiki says 50 percent duty; the code differs.
- No blue blink at all: no power or no firmware. Hold PROG while powering up with USB to reach the STM32
  bootloader. [wiki: LED-states]
- Orange: lit while a trigger error is active. [fw: console/status_loop.cpp:300-303]
- Green (code): off when stopped, solid while cranking, toggling every 50 ms when running.
  [fw: controllers/engine_controller.cpp:150-158] The wiki says blinking means cranking and solid means running;
  the code does the reverse.
- Red solid: fatal error, power cycle needed. [wiki: LED-states]

## 9. Bench test

TunerStudio: "Bench Test & Commands" dialog. Its injector, coil, solenoid and Lua-output buttons do nothing unless
the engine is stopped. [fw: tunerstudio/generated/rusefi_uaefi.ini:13356] [fw: controllers/bench_test.cpp:838-870]
Pulses use `benchTestOnTime` (default 4 ms), `benchTestOffTime` (500 ms) and `benchTestCount` (3).
[fw: controllers/bench_test.cpp:966-977]

Console commands (Messages tab) have no engine-stopped check in the code. Never send them with the engine running.
[fw: controllers/bench_test.cpp:982-1016]

| Command | Arguments | Drives |
|---|---|---|
| `fuelbench` | on ms, off ms, count | Injector 1 |
| `fuelbench2` | cylinder, on ms, off ms, count | Chosen injector (1-based) |
| `sparkbench` | on ms, off ms, count | Coil 1 |
| `sparkbench2` | coil, on ms, off ms, count | Chosen coil |
| `fuelpumpbench` / `fuelpumpbench2` | none / duration ms | Fuel pump, 3000 ms default |
| `mainrelaybench` | none | Main relay, 1000 ms |
| `starterbench` | none | Starter output, 4000 ms. The wiki lists "starterrelaybench", which does not exist |
| `fanbench` / `fanbench2` | none / duration ms | Fan 1, 2000 ms default. Wiki says `fanbench2` is fan 2; code drives fan 1 |
| `fan2bench` | none | Fan 2, 3000 ms |
| `acrelaybench`, `milbench`, `boostbench`, `hpfpbench` | none | A/C relay, check-engine light, boost valve, HPFP valve |
| `tcusolbench` | solenoid, on ms, off ms, count | Transmission solenoid |
| `ping_wideband` | index | Asks a CAN wideband to answer |
| `set_wideband_index` | hw index, index | Sets a CAN wideband's index |
| `update_wideband` | hw index | Updates CAN wideband firmware (if built in) |

Durations: [fw: controllers/generated/rusefi_generated_uaefi.h:101-104] [fw: controllers/generated/rusefi_generated_uaefi.h:150]
[fw: controllers/bench_test.cpp:299-319]. Stop a running engine with the stop button on the bench test screen,
not by cutting ECU power. [wiki: Bench-Testing]

Order before first start: fuel pressure off or injectors out; fuel pump; each injector against the cylinder it
should feed; each coil against its plug; relays; then the trigger with cranking. If an output does nothing,
check the pin setting and §3 numbering before rewiring.
