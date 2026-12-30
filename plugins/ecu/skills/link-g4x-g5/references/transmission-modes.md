# Link G4X and G5: gearbox modes, Nissan, Subaru and CAN gearboxes

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Which mode for which gearbox
- 2. Outputs that can drive the solenoids
- 3. Jatco 4 Speed mode: solenoid logic
- 4. Factory line pressure circuit (Nissan and Subaru)
- 5. Nissan Patrol GU TB45 RE4R03A
- 6. Nissan 76 pin blue plug cars (separate TCU)
- 7. Nissan RB grey plug (R34, Stagea C34)
- 8. Subaru 4EAT: common settings
- 9. Subaru 4EAT: pins per car
- 10. Shifter lists for Nissan and Subaru
- 11. Gearboxes with their own controller over CAN
- 12. Nissan VH45DE factory pinout
- 13. Flaws to look for
- 14. Contradictions in the help
- 15. Not documented

Toyota and GM gearboxes: [transmission-modes-2.md](transmission-modes-2.md). Strategy and settings:
[transmission.md](transmission.md), [transmission-2.md](transmission-2.md).

Pin lists hold only what the gearbox needs. Abbreviations: HS = high side (the driver switches +12 V, the other side
is grounded), LS = low side (the driver switches ground), OSS = output shaft speed, PU = pull-up of the input.

## 1. Which mode for which gearbox

| `Mode` | Gearboxes named in the help | Tested by Link |
| --- | --- | --- |
| `Jatco 4 Speed (RE4R0xA/4EAT)` | Nissan RE4R01A, RE4R03A; Subaru phase 1 4EAT | Patrol GU RE4R03A, Subaru BD/BG Legacy non turbo |
| `Toyota A340E` | A340E, A340F, A341E, A343E, A241E | the page only says "should work" |
| `GM 4L60/65/70/75E` | these, controlled by the engine ECU | Holden Commodore VS V6 |
| `GM 4L80/85E` | 4L80E, 4L85E; should also suit GM 4T40E and Ford 4R70W | not stated |

[help: automode_jatco4, automode_toyotaa340, automode_gm4l60e, automode_gm4l80e, autocontrol_settings].

Solenoid pattern per mode. On = `Active` [help: automode_jatco4, automode_toyotaa340, automode_gm4l60e,
automode_gm4l80e].

| Gear | Jatco 1 / 2 | Toyota S1 / S2 | 4L60E 1-2 / 2-3 | 4L80E 1-2 / 2-3 |
| --- | --- | --- | --- | --- |
| P, R, N | On / On | On / Off | On / On | On / Off |
| 1 | On / On | On / Off | On / On | On / Off |
| 2 | Off / On | On / On | Off / On | Off / Off |
| 3 | Off / Off | Off / On | Off / Off | Off / On |
| 4 | On / Off | Off / Off | On / Off | On / On |

- Both solenoids dead: 3rd with Jatco and 4L60E, 4th with Toyota, 2nd with 4L80E [assumed: from the pattern]. A box
  that sits in this one gear in all D conditions points to wiring, supply or outputs, not to shift tables.
- Swapped solenoid wires, Jatco and 4L60E: commanded 1, 2, 3, 4 gives 1, 4, 3, 2 [assumed: from the pattern].
- Jatco and 4L60E share the same solenoid pattern; the drive side differs (HS against LS) and so does the overrun
  output.

## 2. Outputs that can drive the solenoids

Nissan, Subaru and Toyota shift solenoids are grounded inside the gearbox and need HS drive. GM solenoids are LS
switched [help: automode_jatco4, automode_toyotaa340, automode_gm4l60e, automode_gm4l80e].

| ECU | HS capable pins |
| --- | --- |
| G4X Atom and Monsoon | none |
| G4X Fury, Xtreme | Aux 5-8 (0.5 A), Aux 9-10 (H-bridge) |
| G4X Storm | Aux 5-8 (0.5 A) only, see below |
| G4X plug-ins and GT86/BRZ plug-in | Aux 5-8 on some ECUs, Aux 9-10 on selected ECUs |
| G5 Voodoo Pro | Aux 5-8 (0.5 A), Aux 9-12 (H-bridge) |
| G5 Voodoo Neo 4 and Neo 6 | Aux 3-6 (H-bridge) |
| G5 Voodoo Pro V2 | ADIO 5-8 (0.5 A), Aux 1-4 (H-bridge) |
| G5 Core plug-ins | Aux 5-8 on some ECUs, Aux 9-12 |

[help: auxiliary_output_wiring, auxiliary_current]. These help tables also give the Storm Aux 9-10, but the
Storm X guide lists `Aux 1-8` only [pdf: stormx-quickstart-guide-2020-02-05 p3] ([hardware.md](hardware.md)). H-bridge current: 4 A on G4X and
Voodoo Pro; 10 A maximum, 3 A nominal continuous on the other G5 [help: auxiliary_current].

- Aux 5-8 in HS mode cannot PWM and carry little current; the help calls them most likely unsuitable for shift
  solenoids [help: autotrans_bd-bg_legacy_na]. Numbers: 25.6 ohm (Legacy) is about 0.55 A at 14 V, 14 ohm (KZN130)
  about 1 A, both above 0.5 A [assumed: Ohm's law from the resistances in the pages].
- Enough H-bridge pins for two shift solenoids exist on Fury and Xtreme; then no internal H-bridge is left for
  an electronic throttle. The other HS loads need FETs, relays (switched loads only) or a PDM.
- HS PWM loads (lockup, line pressure, AWD): Link Razor PDM or a FET circuit that inverts the LS signal
  [help: automode_jatco4]. An inverting stage swaps the duty sense; correct it in the Active State of the output,
  not in the tables [assumed].

## 3. Jatco 4 Speed mode: solenoid logic

`Overrun Clutch` output. `Active` = solenoid powered; HS in all tested vehicles
[help: autocontrol_overrunclutch, automode_jatco4].

| Gear | Shifter P/R/N | 1 | 2 | 3 or O/D Off | 4 or D | M, M-, M+ |
| --- | --- | --- | --- | --- | --- | --- |
| P/R/N | Inactive | Inactive | Active | Active | Active | Inactive |
| 1 | Inactive | Inactive | Active | Active | Active | Inactive |
| 2 | Inactive | Inactive | Inactive | Active | Active | Inactive |
| 3 | Inactive | Inactive | Inactive | Inactive | Active | Inactive |
| 4 | Inactive | Inactive | Inactive | Inactive | Active | Active |

- Engine braking exists where the output is **Inactive**: `Extra Engine Braking` copies the manual column, which is
  Inactive in 1 to 3 [help: autocontrol_overrunclutch] [assumed: conclusion]. So the powered solenoid releases the
  overrun clutch. The help never says whether power applies or releases it, and `D` and `M` keep the output Active
  in 4th, so the rule says nothing about 4th.
- During a 3 to 2 downshift with the pedal above `Max APS/TPS` the output is forced Inactive for 200 ms or until the
  shift ends [help: autocontrol_overrunclutch].
- The BG Legacy and the Patrol cannot overrun in 1st in `D`, only in `1` or `L` [help: autocontrol_overrunclutch].
- `Mode` `Extra Engine Braking` needs G4X 6.31.2 or G5 7.8.2 [help: ecu_firmware_version_information].
- Lockup: HS PWM in all tested cars. Transmission temperature calibration: `Std Bosch NTC` [help: automode_jatco4].
- No accumulator output on these gearboxes [help: autotrans_nissanpatrolgu, autotrans_bd-bg_legacy_na].

Listed as "should work": Cefiro A31, Laurel C33/C34, S13 89-91, S14 93-96, R32/R33 and Z32 with blue plug ECU; S15
(looks like the Patrol TCU); R34 and Stagea C34 grey plug; VH41/45DE "might" have this TCU; Subaru BC/BF, BD/BG non
turbo, GC/GF non turbo 93-97 [help: automode_jatco4].

## 4. Factory line pressure circuit (Nissan and Subaru)

One solenoid, two HS outputs: a direct one and one through a dropping resistor [help: automode_jatco4].

- Factory: 50 Hz. Both go on together. The direct output goes off after 3 ms (15% duty), the resistor output stays
  on for the full requested duty. Below 15% both go off together [help: automode_jatco4, autotrans_bc-bf_legacy].
- Legacy BG: solenoid 3.5 ohm, with resistor 16 ohm in total: 4 A peak, 0.875 A hold
  [help: autotrans_bd-bg_legacy_na].
- Copy with a Razor PDM: HP Output 1 and 2 share one timer. One follows a CAN Aux with the line pressure duty, the
  other a math block with the same duty limited to 15% [help: autotrans_bd-bg_legacy_na].
- Direct output alone was used on an RE4R03A without a known problem, at a higher average current; the solenoid life
  may be shorter [help: autotrans_bd-bg_legacy_na, automode_jatco4].
- Duty means bleed: more duty, less pressure [help: autocontrol_linepressure].

## 5. Nissan Patrol GU TB45 RE4R03A

Separate TCU; mode `Jatco 4 Speed` [help: autotrans_nissanpatrolgu].

| White plug | Function | Note |
| --- | --- | --- |
| 1 | Line pressure direct | HS PWM 50 Hz, section 4 |
| 2 | Line pressure via dropping resistor | HS PWM 50 Hz |
| 3 | Lockup | HS PWM 50 Hz, 5% high = unlocked |
| 10, 19 | +14 V supply | A/T control fuse 7.5 A |
| 11 | Shift solenoid A | `Solenoid 1`, HS switched |
| 12 | Shift solenoid B | `Solenoid 2`, HS switched |
| 13 | Power lamp | LS, active low |
| 16 / 17 | Idle switch / 50% throttle switch | not needed |
| 20 | Overrun clutch solenoid | HS switched |
| 22 | O/D Off switch | PU on, active low |

| Grey plug | Function | Note |
| --- | --- | --- |
| 1, 24 | Power ground | |
| 2 / 3 / 10 / 11 / 12 | Shifter 1 / 2 / D / R / N or P | PU off, active high |
| 5 | OSS, reluctor | 21 teeth per revolution |
| 15 | Tacho | 3 per revolution |
| 16 | Vehicle speed from cluster | about 18 Hz at 50 kph |
| 17 | TPS from factory ECM | |
| 18 | Signal ground | temperature and OSS |
| 19 / 20 | Power switch / Hold switch | PU off, active high |
| 23 | Transmission temperature | `Std Bosch NTC` |

[help: autotrans_nissanpatrolgu]. White 5, 6, 7 and 14 and grey 8 go to the factory ECM; white 18 and 24 are cruise
control [help: autotrans_nissanpatrolgu].

- High/low transfer case: the speed source must be the OSS. GP RPM with calibration 21, input PU off
  [help: autotrans_nissanpatrolgu].
- Duties: `Unlocked DC%` 5 (measured here), `Start Locking DC%` 30 and `Locked DC%` 95 (measured on a BG Legacy)
  [help: autotrans_nissanpatrolgu]. `Hold DC%` is not given.
- Gear ratios on the page: 3.059, 1.625, 1.000, 2.294 [help: autotrans_nissanpatrolgu]. **4th at 2.294 cannot be
  right**: an overdrive is below 1. The first three equal the GM 4L60E values on the Commodore page
  [help: autotrans_holdencommodorevsv6], and the Nissan pages give other ratios (section 6). Do not use this row;
  calibrate the ratios from a log with the converter locked.
- The Hold lamp follows the Hold switch by itself. Drive the Power lamp with a `GP Output` (LS, active low) with the
  Power switch as its condition [help: autotrans_nissanpatrolgu]. The Power switch can also be the Table 2
  activation input.

## 6. Nissan 76 pin blue plug cars (separate TCU)

R32, R33, C33, C34, A31 RB engines; Z32; S14 93-96; S13 89-91 [help: autotrans_nissanskyline]. The TCU pin numbers
are Link's "educated guess" from a photo, **not confirmed on a vehicle** [help: autotrans_nissanskyline]
[img: hmfile_hash_716c5f7b.jpg]. Check by wire before use.

| TCU pin | Function | TCU pin | Function |
| --- | --- | --- | --- |
| 1 | Line pressure direct (HS PWM) | 20 | Shifter R (active high) |
| 2 | Line pressure via resistor (HS PWM) | 21 | Full throttle switch (active high) |
| 3 | Power lamp (active low) | 23 | +12 V constant |
| 4, 9 | +12 V ignition | 24 | Tacho from ECU |
| 5 | Lockup (HS PWM) | 25 | OSS (reluctor) |
| 6 | Shift solenoid A (HS) | 27 | Speed from cluster (Hall type) |
| 7 | Shift solenoid B (HS) | 31 | TPS, shared with ECU |
| 8 | Overrun clutch (HS) | 33 | Transmission temperature |
| 10, 11, 12 | To ECU pins 5, 14, 15 | 34 | To ECU pin 56 and ABS |
| 14 | Idle switch (active high) | 35 | Signal ground |
| 15, 48 | Ground | 36 | Power switch (active high) |
| 16 | Shifter 1 (active high) | 39 | O/D Off switch (active low) |
| 17 | Shifter 2 (active high) | 41 | Kickdown switch (active low, PU on) |
| 18 | Shifter D (active high) | 42 | Snow switch (active high) |
| 19 | Shifter P/N (active high) | 28, 29, 30 | Rx, CLK?, Tx |

[help: autotrans_nissanskyline]. Switches are PU off unless noted.

- Speed source: OSS on 25 is the direct signal but may not read at low speed (reluctor). The cluster signal on 27
  reads at any speed but is lost with the factory cluster [help: autotrans_nissanskyline]. GP RPM calibration =
  number of parking pawl teeth [help: autotrans_nissanskyline]; count them, the page gives no number.
- Lockup duties 5 / 30 / 95% (unlocked / start / locked), measured on a BG Legacy [help: autotrans_nissanskyline].
- Ratios by the last letter of the gearbox code [help: autotrans_nissanskyline, autotrans_nissanstagea].

| Last letter | 1 | 2 | 3 | 4 |
| --- | --- | --- | --- | --- |
| A | 2.785 | 1.545 | 1.000 | 0.694 |
| B | 3.027 | 1.619 | 1.000 | 0.694 |

## 7. Nissan RB grey plug (R34, Stagea C34)

ECU and gearbox control in one unit, 4 speed cars only. Link has not tested one [help: autotrans_nissanstagea].

| ECU pin | Function | ECU pin | Function |
| --- | --- | --- | --- |
| 106 | Line pressure direct (HS PWM) | 39 | Shifter P/N (active high) |
| 113 | Line pressure via resistor (HS PWM) | 40 | Shifter R (active high) |
| 115 | Overrun clutch (HS) | 38 | Shifter D (active high) |
| 120 | Lockup (HS PWM) | 35 | Shifter 2 (active high) |
| 121 | Shift solenoid A | 34 | Shifter 1 (active high) |
| 122 | Shift solenoid B | 68 | O/D Off (PU on, active low) |
| 58 | OSS (reluctor) | 64 / 70 | Power switch / Snow switch (active high) |
| 29 | Speed from cluster (Hall type) | 119 | Power lamp (active low) |
| 60 | Transmission temperature (`Std Bosch NTC`) | 28, 52, 65, 69, 66 | SB1, SB2, DB1, DB2, DB3 of the shift computer (RB25DET M-AT) |

[help: autotrans_nissanstagea]. Further pins from the factory diagram: 59 turbine speed sensor (not RB20DE), 43
sensor ground for temperature, OSS and turbine [img: hmfile_hash_0eae1c08.png].

- Ratios: table in section 6. Lockup duties 5 / 30 / 95% [help: autotrans_nissanstagea].
- How the factory manual mode computer (Shift C/U, steering wheel buttons) talks to the ECU is not known
  [help: autotrans_nissanstagea]. Wire own buttons to `M+`, `M-`, `M`.

## 8. Subaru 4EAT: common settings

[help: autotrans_bc-bf_legacy, autotrans_bd-bg_legacy_na, autotrans_gc-gf_impreza_2plug,
autotrans_gc-gf_impreza_3plug]

- Ratios 2.785, 1.545, 1.000, 0.694 on all four pages.
- Speed source: the OSS (reluctor, both wires exposed), as GP RPM or GP Speed. On a Razor PDM an ADIO with PWM input
  can read it. The cluster speed comes from the rear drive shaft and is wrong while the front to rear clutch slips.
- Shift solenoids HS, 25.6 ohm; overrun clutch HS, 30 ohm; lockup HS, 14 ohm (values from the BD/BG page).
- Lockup: factory 50 Hz, 5% unlocked, 95% locked. `Switched` mode is also accepted by the help.
- Line pressure: section 4. `Min DC Clamp` above 0, or the overrun clutch stops working
  [help: autocontrol_overrunclutch].
- **AWD solenoid** (12 ohm): HS PWM at 50 Hz from a spare `GP PWM`. Unpowered = 50/50 split and binding in corners;
  always high = front wheel drive. More duty = less rear torque. The gearbox function does not control it: the tuner
  must build the table, for example over throttle, slip and gear.
- Example shift tables: [transmission.md](transmission.md) section 5.
- No accumulator control.

## 9. Subaru 4EAT: pins per car

| Function | BC/BF Legacy | BD/BG Legacy non turbo | GC/GF Impreza 95-97, 3 plug | GC/GF Impreza 93-94, 2 plug |
| --- | --- | --- | --- | --- |
| Shift solenoid 1 | B83-14 | B52-14 | B52-14 | B52-10 |
| Shift solenoid 2 | B83-13 | B52-13 | B52-13 | B52-9 |
| Lockup | B83-5 | B52-5 | B52-5 | B52-7 |
| Line pressure direct | B83-8 | B52-8 | B52-8 | B52-11 |
| Line pressure via resistor | B83-7 | B52-7 | B52-7 | B52-12 |
| Overrun clutch | B83-15 | B52-15 | B52-15 | B52-8 |
| AWD solenoid | B83-3 | B52-3 | B52-3 | B52-6 |
| OSS (reluctor) | B85-12 | B96-12, ground B96-7 | B96-12, ground B96-7 | B53-15 |
| Speed from cluster (Hall) | B84-11 | B53-11 | B53-11 | B52-5 |
| Transmission temperature | B85-10 | B96-10, ground B53-20 | B96-10, ground B53-20 | B53-19, ground B53-4 |
| Shifter P | B84-9 | B53-9 | B53-9 | B53-12, P and N together |
| Shifter R | B84-10 | B53-10 | B53-10 | B52-3 |
| Shifter N | B84-8 | B53-8 | B53-8 | B53-12 |
| Shifter D / 3 / 2 / 1 | B85-1 / 2 / 3 / 4 | B96-1 / 2 / 3 / 4 | B96-1 / 2 / 3 / 4 | B53-11 / 3 / 10 / 9 |
| TPS | B85-8, ground B85-7 | B96-8 | B96-8 | B53-20 |
| FWD switch | B84-2 | B53-2 | B53-2 | B52-2 |
| Power, Economy or Manual switch | B84-4 Economy, B84-6 Manual | B53-4 Power, B53-6 Hold/Snow | B53-4 Power | B53-13 Manual |
| Kickdown switch | B84-18 | B53-18, not on all cars | nc | not listed |
| Lamps (active low) | B83-11 temperature, B83-12 Power | B52-12 Power, B52-2 FWD | B52-12 temperature, B52-2 FWD | B53-18 Power |
| Torque control to and from ECU | not listed | B52-16, B53-16 | B52-16, B53-16 | not listed |
| +14 V supply | B83-1, B85-6 | B52-1, B96-6 | B52-1, B96-6 | B52-15, B52-16 |
| +12 V constant | B84-14 | B53-14 | B53-14 | B52-1 |
| Ground | B83-10, B84-1 | B52-10, B53-1 | B52-10, B53-1 | B52-13, B52-14 |

[help: autotrans_bc-bf_legacy, autotrans_bd-bg_legacy_na, autotrans_gc-gf_impreza_3plug,
autotrans_gc-gf_impreza_2plug]. Plug order and numbering were compared with the plug drawings
[img: hmfile_hash_f2ba5efb.png] [img: hmfile_hash_994a6358.png] [img: hmfile_hash_a3f0810c.png]. All shifter
switches are active low.

The same connector number means other pins on the 2 plug Impreza: B52-7 is the lockup there and the line pressure
resistor on the 3 plug car.

## 10. Shifter lists for Nissan and Subaru

`Gear Detection Mode` = `Auto Digital`, `Number Gears` = 4. Order of `Gear A`, `Gear B`, ... [help:
autotrans_nissanpatrolgu, autotrans_nissanskyline, autotrans_nissanstagea, autotrans_bc-bf_legacy,
autotrans_gc-gf_impreza_2plug].

| Cars | Plain list | With manual inputs |
| --- | --- | --- |
| Nissan (all three pages) | P/N, R, 1, 2, O/D Off, D | P/N, R, 1, M+, M-, 2, O/D Off, M, D |
| Subaru with P and N separate | P, R, N, 1, 2, 3, D | P, R, N, 1, M+, M-, 2, 3, M, D |
| Subaru 2 plug | P/N, R, 1, 2, 3, D | P/N, R, 1, M+, M-, 2, 3, M, D |

- P/N on one wire: set the position to either `P` or `N` [help: autotrans_nissanpatrolgu].
- D last may use `Always On` without a wire [help: autotrans_nissanpatrolgu]. A broken wire of any other position
  then reads as D.
- Active high switches with PU off can use An Volt or DI pins. O/D Off on Nissan needs a pull-up: An Temp, DI or an
  external resistor [help: autotrans_nissanpatrolgu].

## 11. Gearboxes with their own controller over CAN

Leave the automatic control `Mode` `Off` and `Gear Detection Mode` on `Off / CAN`; the CAN mode writes the gear
values [help: can_gmtransmission, gt86_can].

**`GM Transmission Control`** (GM Global A gearboxes put into other cars) [help: can_gmtransmission].

- Tested only with GM 6L; TCU software Holden 24256125 (modules 2010 to 2017) and 24249179 (2007 to 2009). 8L and
  10L share the CAN platform but are not tested.
- Shift points stay in the TCU; it needs its own flash tuning, also for final drive and tyre size. Fault codes for
  missing modules may have to be switched off there.
- Writes `Gear`, `Target Gear`, `Gear Shifter Position`, `Transmission Maximum Torque Request` and, from G4X 6.31.x
  and G5 7.8.x, `Transmission Minimum Torque Request`.

| Signal from TCU | 6.31.x / 7.8.x or newer | 6.30.2 / 7.7.2 |
| --- | --- | --- |
| Output shaft speed, rpm | CAN Freq 1 | CAN Freq 1 |
| Sport mode feedback | CAN DI 1 | CAN DI 2 |
| Oil temperature, degC | CAN An 1 | CAN An 2 |
| Minimum torque request | runtime directly | CAN DI 1 active, CAN An 1 value |

[help: can_gmtransmission]. A tune from 6.30.2 opened in newer firmware keeps the old assignments: CAN DI 1 then
means sport mode, not torque request. Reassign temperature, sport mode and the torque logic
[help: ecu_firmware_version_information].

- The ECU sends Engine Speed, driving and driven wheel speed (with one sensor set both sources to it), brake
  switches, `APS (Main)`, `TPS (Main)`, `E-Throttle 1 Target`, ECT, IAT, BAP, `Estimated Torque`, and the tap shift
  inputs.
- `Torque Management` must be set up; set `Load (Abs) at Idle` in P or N. It makes the upshift torque cuts.
- Downshift blips: `Driver Torque Request` tables over `APS (Main)`, and `Overall Torque Request` instead of
  `APS (Main)` on the e-throttle target table axis. See [torque.md](torque.md).
- Manual mode, Upshift, Downshift and Sport Mode inputs are under `CAN > Vehicle Modes`; manual mode must be a
  toggle. Tap shift over CAN is not fully tested; it can be wired to the TCU instead.

**Other CAN modes with factory automatics**

| Mode | What it does for the gearbox |
| --- | --- |
| Toyota GT86 / Subaru BRZ | Automatic support since G4X 6.25.5 and G5 7.2.5. Reads maximum and minimum torque request; writes `Gear` and `Gear Shifter Position` if TCU messages are present and detection is `Off / CAN`. CAN DI 6 Sport, CAN DI 7 Snow. Rev matching since 6.31.2 / 7.8.2 [help: gt86_can, ecu_firmware_version_information] |
| Nissan 350Z, TB48 | Torque reduction arrives in `Torque Reduction % Request`, which is relative to the `Driver Torque Request` table. CAN Freq 5 = input shaft speed [help: nissan_350z_can_mode, nissan_tb48_can_mode]. TB48 automatics: the known issues page says no reduction value arrives [help: tb48_pnp_known_issues] |

With an empty `Driver Torque Request` table a percentage request has nothing to act on. Frames and channels:
[can-vehicle.md](can-vehicle.md).

## 12. Nissan VH45DE factory pinout

A help page without a place in the outline; the mode page says VH41/45DE "might" have the Patrol type TCU
[help: automode_jatco4]. Pins with a possible gearbox role: 34 and 35 "Auto?", 36 and 37 "TCM?", 56 "TPS Out?
Auto?", 44 Neutral switch, 53 Vehicle Speed, 38 TPS, 7 Tacho [help: autotrans_nissanvh45de]. The question marks are
Link's.

| Group | Pins |
| --- | --- |
| Injectors 1 to 8 | 101, 106, 112, 113, 114, 105, 103, 110 |
| Ignition 1 to 8 | 1, 15, 11, 14, 13, 12, 3, 2 |
| Triggers | Trig 1: 42; Trig 2: 41 and 51 |
| Sensors | AFM 27, ECT 28, TPS 38, EGR temperature 39, O2 RHS 29, O2 LHS 55, knock RHS 23, knock LHS 24 |
| Actuators | ISC 111, VTC 104, EGR 102, purge 8, fan low 4, fan high 5, A/C relay 9, CE light 32, tacho 7, O2 heater 115 |
| Fuel pump | relay 18, control unit 6 and 19 |
| Switches | start 43, neutral 44, ignition 45, A/C 46, idle 54, power steering 40 |
| Supply | ECCS relay control 16; +12 V 109, 49, 59; constant 58; +5 V 48, 57 |
| Ground | 10, 20, 107, 108, 116; signal 26, 30, 50, 60 |

[help: autotrans_nissanvh45de].

## 13. Flaws to look for

- Shift or overrun solenoids on Aux 5-8 (section 2); lockup or line pressure PWM on Aux 5-8 as HS outputs: no PWM
  there.
- Razor PDM or FET that inverts the signal, with the unlocked duty of 5% entered: the solenoid sees 95% and the
  converter stays locked.
- Overrun output expected to be `Active` for engine braking in the Jatco mode; it is the other way round (section
  3).
- Patrol with the page's 4th ratio of 2.294: Clutch/TC Slip in 4th is far off, `Max Slip` blocks lockup and 3 to 4
  shifts end wrongly.
- Patrol with a wheel speed as source: all shift points and slip change in low range.
- Blue plug TCU wired by pin number from the help without a continuity check.
- Subaru AWD solenoid left unconnected (binds) or tied high (front drive only).
- Both line pressure outputs driven at the same full duty: the direct one then carries about 4 A for the whole duty
  (section 4).
- `GM Transmission Control` tune moved from 6.30.2 to 6.31.2 without new CAN DI and CAN An assignments.
- `Gear Detection Mode` not `Off / CAN` on a GT86 automatic: the CAN mode no longer writes the gear.

## 14. Contradictions in the help

- 2 plug Impreza: the text names "Pin 15 on B83" for the OSS, "B52 pin 5" as the reluctor and "B84 pin 11" as
  cluster speed. The pin table has OSS B53-15 and cluster speed B52-5, and the drawing shows only plugs B53 and B52
  [help: autotrans_gc-gf_impreza_2plug] [img: hmfile_hash_a3f0810c.png]. Section 9 follows the table.
- BD/BG Legacy: text says lockup on "B83 pin 5", the table B52-5 [help: autotrans_bd-bg_legacy_na].
- Subaru 3 plug Impreza: the table says the shifter inputs need PU on, the setup text says PU off
  [help: autotrans_gc-gf_impreza_3plug]. An active low switch gives no high level without a pull-up. With the
  factory TCU still connected it provides one; without it set PU on [assumed: check the open voltage]. This also
  concerns the other Subaru cars.
- Blue plug O/D Off (pin 39): the table says PU off, the setup list PU on [help: autotrans_nissanskyline]. Without
  the TCU use PU on [assumed].
- Grey plug: the temperature sensor ground is given as "Grey Plug pin 18", which is the Patrol plug
  [help: autotrans_nissanstagea]. The diagram returns it to ECU pin 43 [img: hmfile_hash_0eae1c08.png].
- Grey plug: the page says no car of this type was tested, yet calls the 5% unlocked duty "measured on test
  vehicle" (the sentence matches the Patrol page) [help: autotrans_nissanstagea, autotrans_nissanpatrolgu].
- Storm `Aux 9-10`: listed in the help tables, absent from the Storm X header (section 2).

## 15. Not documented

- `Hold DC%`, ramp times, shift durations, line pressure duty tables for any of these cars.
- Number of teeth on the OSS except for the Patrol (21).
- Turbo Subaru gearboxes (BD/BG and GC/GF turbo) and their ratios.
- Whether R34 and blue plug pin data were checked on a car; the help says no for both.
