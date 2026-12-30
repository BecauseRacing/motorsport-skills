# Link G4X and G5: vehicle CAN modes and plug-in CAN ports

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How a vehicle mode works
- 2. What most modes need from the tune
- 3. Input allocation: Europe
- 4. Input allocation: Japan
- 5. Input allocation: Ford and Polaris
- 6. Toyota GT86 and Subaru BRZ
- 7. Subaru WRX 07-14 and 2015+
- 8. Nissan 350Z and Patrol Y61 Gen 2
- 9. Porsche
- 10. Fiat and Alfa
- 11. GM Transmission Control
- 12. Mode choice by model
- 13. Plug-in ECUs: which CAN port is what
- 14. Plug-ins with a preset stream: AltezzaLink, JZX100, DC5
- Runtime values to log
- Flaws to look for
- Not documented

The `CAN Freq n` of the help is the runtime `CAN DI n Frequency`; `CAN An n` is `CAN Analog n`; logs use the
short names too [web: sample-pc-log-csv]. General rules of
these inputs (2 s timeout, latches) are in [can.md](can.md).

## 1. How a vehicle mode works

- Choose it in `ECU Controls` > `CAN Setup` > `Mode` tab for the module wired to the car, `Apply`, `Ok`, Store.
  Plug-in ECUs use them; wire-in ECUs can use them in a supported vehicle [help: usercansetup].
- The mode writes received data into fixed `CAN Freq`, `CAN DI` and `CAN An` numbers, or directly into a runtime.
  The tuner must then select those inputs in the ECU functions, for example `LF Wheel Speed` = `CAN DI 1 Frequency`
  [help: speed_sources]. The exceptions are the rows marked "direct".
- The numbers used are taken: a keypad, E888, IC7 or user stream must use others.
- Extra settings sit in `CAN` > `Vehicle Modes` (one page: `CAN` > `Vehicle Mode`): GM tap shift inputs, the
  Porsche model, `Vehicle CAN Speed Units` [help: can_gmtransmission, porsche_9x7_vehiclecanmode,
  subaru_wrx_2015_can_mode].
- The help documents what the data is used for, never the vehicle's frame layout. Only GM lists its CAN IDs.

Firmware that added or changed a mode [help: ecu_firmware_version_information]. A mode or input missing from the
ECU's list points to older firmware:

| G4X / G5 | Modes |
| --- | --- |
| 6.18.8 / - | VW Golf MkV, Vauxhall Astra, Polaris RZR added |
| 6.19.37 / - | Subaru WRX V11 mode added |
| 6.24.370 / 7.1.370 | Porsche 987 and 997, Subaru 2015+, Toyota GT86, Fiat T-Jet, Mini R56 added |
| 6.27.6 / 7.4.6 | Fiat/Alfa extended ID added, Fiat renamed; Porsche improved |
| 6.29.5 / 7.6.5 | Porsche modes replaced by two; WRX 07-11 renamed 07-14 with CE light |
| 6.30.2 / 7.7.2 | GM Global A transmission and Patrol Y61 Gen 2 added; WRX 2015+ second AC input |
| 6.31.2 / 7.8.2 | GM inputs changed; GT86 rev-matching; more Porsche modes; more Mini R56 data |

## 2. What most modes need from the tune

| Requirement | Modes |
| --- | --- |
| `Estimated Torque` (Torque Management set up) | GT86, WRX 07-14, WRX 2015+, Porsche, Mini R56, Fiat/Alfa, GM transmission |
| `Driver Torque Request Table` on and filled | GT86, Porsche, Mini R56, 350Z automatic, Patrol Y61 automatic, GM transmission for blips |
| Clutch Switch and Gear | GT86 manual, WRX 07-14, WRX 2015+, Fiat/Alfa |
| `Inst Fuel Consumption` (Modelled mode, or Traditional with the Fuel Flow table set up) | GT86; also read by both WRX modes, Fiat/Alfa, Mini R56 |
| `Gear Detection Mode` = `Off / CAN` (the mode pages write `Off/CAN`) | automatics of 350Z, Patrol, Fiat/Alfa, GT86, and GM transmission |
| Source = `CAN` for `Brake Pressure` (and Ambient Temperature on Fiat) | GT86, Fiat/Alfa; any mode that writes it |
| A function assigned to a virtual aux so its state exists | Engine Fan 1 and 2 on 350Z and Patrol |

Sources: the mode pages [help: toyota_gt86_can_mode, subaru_wrx_v11_can_mode, subaru_wrx_2015_can_mode,
mini_r56_canmode, porsche_9x7_vehiclecanmode, fiat_tjet_can_mode, nissan_350z_can_mode, nissan_tb48_can_mode,
can_gmtransmission]. With any other gear detection mode, the CAN gear and shifter position do not overwrite `Gear`
[help: nissan_350z_can_mode]. See [torque.md](torque.md) for the torque tables.

`Cruise Control Switch Type` = `CAN Vehicle Mode` lets the mode set the cruise states directly. It exists since G4X
6.31.2 / G5 7.8.2 and is described for Porsche and Fiat/Alfa. The same happens when `Cruise Control Mode` is `OFF`
[help: ecu_firmware_version_information, porsche_9x7_vehiclecanmode, fiat_tjet_can_mode].

## 3. Input allocation: Europe

Wheel speeds are `CAN Freq 1` LF, `2` RF, `3` LR, `4` RR in every mode of sections 3 to 9 that has them, and in
Fiat/Alfa.

| Mode | Received | Direct to runtime | Sent |
| --- | --- | --- | --- |
| Audi TT [help: audi_tt_can_mode] | wheel speeds | steering position and rate (some cars) | not stated |
| VW GTi [help: vw_gti_can_mode] | wheel speeds | steering position and rate | not stated |
| VW Golf MkV GDI [help: can_mode_vw_golf_mkv_gdi] | wheel speeds, CAN An 1 Oil Temperature | - | Brake NO, Brake NC, Clutch Switch, Ignition Switch, APS (Main), APS (Sub), TPS (Main), Charge Temperature, MGP, Oil Temperature, Cruise Control State |
| Vauxhall Astra [help: can_mode_vauxhall_astra] | wheel speeds, CAN DI 1 Sport button, 2 AC Request, 3 Start Signal, 4 Traction Disable Switch | - | Brake NO, Brake NC, Ignition Switch, AC Request, Clutch, Oil pressure Switch, Driving Wheel Speed, Charge Temperature |

| Mini R50-R53 and R56 | Function [help: mini_r50-r53_can_mode, mini_r56_canmode] |
| --- | --- |
| CAN DI 1 | Aircon request flag |
| CAN DI 2 | Bonnet open |
| CAN DI 3 | Handbrake on |
| CAN DI 4 | Seatbelt on |
| CAN DI 5 | DSC switch |
| CAN DI 6 | Headlights on |
| CAN An 1 | AC Evap temperature |
| direct | steering wheel position, steering rate |

Mini R56 also sends `Estimated Torque`, `Driver Torque Request`, AC Clutch, brake and clutch switches, ECT, Oil
Temperature, Inst. Fuel Consumption, APS (Main), TPS (Main), and takes the CE light from `CAN Aux 1`
[help: mini_r56_canmode]. The R53 stream carries Oil Temperature and Oil Pressure since G4X 6.23.6
[help: ecu_firmware_version_information].

## 4. Input allocation: Japan

Details in sections 6 to 8. Overview of the numbers in use:

| Mode | CAN Freq | CAN DI | CAN An | CAN Aux |
| --- | --- | --- | --- | --- |
| GT86/BRZ | 1-5 | 1-10 | 1 | 1 |
| WRX 07-14 | 1-4 | 1-4 | 1-6 | 1 (2012 to 2014 cars) |
| WRX 2015+ | 1-5 | 1-8 | 1-3 | 1 |
| 350Z | 1-5 | 1 | - | - |
| Patrol Y61 Gen 2 | 1-5 | 1-2 | - | - |

## 5. Input allocation: Ford and Polaris

- **Ford BA Falcon**: wheel speeds on CAN Freq 1-4 (4-7 before G4X 6.22.8), CAN DI 1 AC Request, CAN An 1 Evap
  Temperature. The car itself drops the AC request when the evaporator is out of range, so An 1 is not needed in
  the AC setup [help: ba_falcon_can_mode, ecu_firmware_version_information].
- **Polaris RZR**: sends only. Uses the `Speed Limit` value even with the speed limit off, takes the front diff
  lock state from `Aux Injector 6`, and sends `Driving Wheel Speed` as dash speed [help: can_mode_polaris_rzr,
  polaris_rzr_xp900_can].

## 6. Toyota GT86 and Subaru BRZ

[help: toyota_gt86_can_mode] The vendor notes that the mode is not yet widely tested in all regions and variants.

| Input | Function | Input | Function |
| --- | --- | --- | --- |
| CAN Freq 5 | Vehicle Speed | CAN DI 6 | Sport Mode (automatic) |
| CAN DI 1 | Traction Control Disable | CAN DI 7 | Snow Mode (automatic) |
| CAN DI 2 | VSC Sport Mode on | CAN DI 8 | VSC Off shown on dash (1 = VSC Off) |
| CAN DI 3 | Brake Pedal pressed | CAN DI 9 | ABS Fault (1 = Fault) |
| CAN DI 4 | Handbrake on | CAN DI 10 | Rear Defogger Status |
| CAN DI 5 | AC Request | CAN An 1 | Brake Pressure (Bar) |

- Direct: `Brake Pressure` (source `CAN`), steering position (not its rate), four tyre pressures (some cars),
  `Transmission Maximum Torque Request` (shifts), `Transmission Minimum Torque Request` (rev-match),
  `DSC Maximum Torque Request`.
- `CAN Aux 1` drives the CE light.
- Automatic rev-matching works only if `Overall Torque Request` can move the throttle: `APS (Main)` on the axis of
  the Driver Torque Request table and `Overall Torque Request` instead of `APS (Main)` on the axis of the
  E-Throttle Target table.
- History [help: ecu_firmware_version_information]: automatics since G4X 6.25.5 / G5 7.2.5; TPMS since 6.29.5 /
  7.6.5; rev-matching, demister, VSC and ABS inputs, and the manual gear display fix since 6.31.2 / 7.8.2.

## 7. Subaru WRX 07-14 and 2015+

| Input | WRX 07-14 [help: subaru_wrx_v11_can_mode] | WRX 2015+ [help: subaru_wrx_2015_can_mode] |
| --- | --- | --- |
| CAN Freq 5 | - | Average Wheel Speed |
| CAN DI 1 | Traction Control Switch | Traction Control and DSC Disabled |
| CAN DI 2 | Rear Demister | Rear Demister |
| CAN DI 3 | Handbrake | Handbrake |
| CAN DI 4 | DCCD Auto/Manual (0 = Manual, 1 = Auto) | same |
| CAN DI 5 | - | AC Request |
| CAN DI 6 | - | Trac Mode |
| CAN DI 7 | - | Brake Pedal Pressed |
| CAN DI 8 | - | Alternate AC Request for some models |
| CAN An 1 | SI Drive: 1 S#, 2 I, 3 S | same |
| CAN An 2 | **Ambient temp** (deg C) | **Brake Pressure** (Bar) |
| CAN An 3 | **Brake Pressure** (Bar) | DCCD bargraph in manual; in auto 1 Auto, 2 Auto-, 3 Auto+ |
| CAN An 4 | DCCD Auto Level: 1 Auto, 2 Auto-, 3 Auto+ | - |
| CAN An 5 | Fuel Level (Ohms) | - |
| CAN An 6 | DCCD bargraph | - |
| direct | steering position (not rate) | same |
| CAN Aux 1 | CE Light, 2012 to 2014 cars only | CE Light |

- 07-14: AC clutch, CE light and cruise lights are on CAN in some models and wired in others
  [help: subaru_wrx_v11_can_mode]. AC request and CE lamp over CAN are reported not working on some 2013-2014 cars
  [help: wrx11_issues].
- The 07-14 modes were called 07-11 before G4X 6.29.5 / G5 7.6.5 [help: ecu_firmware_version_information]; the
  WRXLink (11) page still uses the old name, with button start and key start variants [help: wrx11_can].
- 2015+ modes are `2015-2017 WRX JDM`, `2015-2017 WRX AUDM`, `2018+ WRX AUDM`. If the AC does not respond on DI 5,
  try DI 8. Set `Vehicle CAN Speed Units` if the cruise speed shows in the wrong unit
  [help: subaru_wrx_2015_can_mode].

## 8. Nissan 350Z and Patrol Y61 Gen 2

| Item | 350Z [help: nissan_350z_can_mode] | Patrol Y61 Gen 2 [help: nissan_tb48_can_mode] |
| --- | --- | --- |
| CAN Freq 5 | transmission input shaft speed (automatic) | same |
| CAN DI 1 | AC Request: set `AC Request Source` to it | same |
| CAN DI 2 | - | VCD Disabled |
| Anti-theft | CAN immobiliser signal; use is optional | same |
| Gear, shifter | direct, automatic only | same |
| Torque cut on shifts | `Torque Reduction % Request`; needs the Driver Torque Request table | same |
| Sent | Engine Fan 1 and 2, AC Clutch | same |

- The known issues page of the Patrol says the mode does **not** work for automatics yet: no shift torque reduction
  value is received [help: tb48_pnp_known_issues]. The mode page describes it as if it did. Trust a log of
  `Torque Reduction % Request`.
- 350Z: the reduction was in Nm before G4X 6.30.2 / G5 7.7.2. Fans and AC clutch are forced off when the ignition
  switch input goes Inactive, since G4X 6.22.8. V35/G35 wheel speed messages since 6.26.11 / 7.3.11
  [help: ecu_firmware_version_information].

## 9. Porsche

Choose `Porsche Cayman/Boxster` or `Porsche 911`, then the car in `Porsche Vehicle Mode`
[help: porsche_9x7_vehiclecanmode]. After an update to G4X 6.29.5 / G5 7.6.5 or later the mode and model must be
selected again [help: ecu_firmware_version_information].

| `Porsche Cayman/Boxster` | `Porsche 911` |
| --- | --- |
| '05-'08 Boxster/Cayman 2.7L (was 987.1 Non S) | '05 Carrera 3.6L; '05 Carrera 3.8L |
| '06-'08 Boxster/Cayman S 3.4L (was 987.1 S) | '06-'08 Carrera 3.6L (997.1 Non S); Carrera S 3.8L (997.1 S) |
| '05 Boxster/Cayman S 3.2L | '09-'12 Carrera 3.6L (997.2 Non S); Carrera S 3.8L (997.2 S) |
| | '06-'08 GT2 3.6L TT; '06-'08 GT3 3.8L TT; '07-'08 Turbo 3.6L TT (997.1) |

| Input | Function | Input or output | Function |
| --- | --- | --- | --- |
| CAN DI 1 | Clutch Switch | CAN DI 9 | Cruise Resume |
| CAN DI 2 | Start Switch | CAN An 1 | AC Pressure (Bar) |
| CAN DI 3 | AC Request | CAN An 2 | Brake Pressure (Bar), also direct |
| CAN DI 4 | Rear Demister | direct | CAN Anti-Theft Request |
| CAN DI 5 | Cruise On | CAN Aux 1 | CE Light |
| CAN DI 6 | Cruise Set/Speed Increase | CAN Aux 2 | Charge Lamp |
| CAN DI 7 | Cruise Speed Decrease | CAN Aux 3 | Oil Pressure CEL |
| CAN DI 8 | Cruise Off/Cancel | CAN Aux 4 | Fan Speed, from its **duty cycle** |

Manual gearboxes only, no DSG or twin clutch. Also sends AC Clutch, Oil Pressure, Oil Temperature, ECT. The 2005
modes are not fully tested and may leave the ABS light on [help: porsche_9x7_vehiclecanmode].

## 10. Fiat and Alfa

[help: fiat_tjet_can_mode] The help calls the two options the "Fiat Alfa Normal ID" and "Fiat Alfa Extended ID"
mode. Normal: Abarth Grande Punto (199), Fiat Bravo T-Jet (198), Alfa 159 (939). Extended: Alfa Mito 2008-2018
(955). Untested: Fiat 500 T-Jet, Giulietta 2010-2016, Dodge Dart 1.4. Developed on a manual car.

| Input | Function | Input or output | Function |
| --- | --- | --- | --- |
| CAN DI 1 | Start Switch | CAN An 1 | Brake Pressure (Bar) |
| CAN DI 2 | Handbrake On | CAN An 2 | Drive Mode: 0 Normal/N, 1 Sport/D, 2 Winter/A |
| CAN DI 3 | ASR Status | direct | Ambient Temperature, Brake Pressure (source `CAN`), steering position |
| CAN DI 4 | AC Request (some cars are wired) | CAN Aux 1 | Oil Pressure Warning light |
| CAN DI 5 | Cruise On | CAN Aux 2 | Generic Warning light |
| CAN DI 6 | Cruise Plus | CAN Aux 3 | Coolant Over-Temp light |
| CAN DI 7 | Cruise Minus | CAN Aux 4 | Flashing oil warning light |
| CAN DI 8 | Cruise Resume | Math 1 | Turbo Pressure Gauge, about 4.5 per display bar |

`Math 1` is taken by the gauge: any other use of math block 1 moves the needle.

## 11. GM Transmission Control

For GM Global A automatics with their own TCU in another car; the ECU imitates part of the factory bus. Tested only
with 6L gearboxes; 8L and 10L share the platform. Added in G4X 6.30.2 / G5 7.7.2. Shift points are changed by
flashing the TCU, not in the ECU [help: can_gmtransmission].

| Input | G4X 6.31.x / G5 7.8.x or newer | G4X 6.30.2 / G5 7.7.2 |
| --- | --- | --- |
| CAN Freq 1 | Output Shaft Speed (RPM) | same |
| CAN DI 1 | **Transmission Sport Mode** | **Minimum Torque Request Active** |
| CAN DI 2 | - | Transmission Sport Mode |
| CAN An 1 | **Transmission Oil Temperature** (deg C) | **Min Torque Request value** |
| CAN An 2 | - | Transmission Oil Temperature (deg C) |
| direct | Transmission Maximum and **Minimum** Torque Request, Gear, Target Gear, Gear Shifter Position | the same without the minimum request |

- Received IDs (decimal): 249, 257, 393, 409, 413, 501, 800, 1225 [help: can_gmtransmission].
- Sent IDs (decimal): 190, 193, 197, 201, 241, 272, 288, 292, 296, 298, 398, 401, 417, 442, 489, 497, 499, 761,
  896, 977, 1001, 1217, 1257, 1265, 1417 [help: can_gmtransmission]. On the same bus, 1001 collides with DASH2PRO
  at base 1000.
- Sent values: engine speed, driving and driven wheel speed, brake, APS (Main), TPS (Main), E-Throttle 1 Target,
  ECT, IAT, Ambient Temperature, BAP, Estimated Torque, tap shift inputs. With one speed input set both wheel
  speeds to it [help: can_gmtransmission].
- Set `Load (Abs) at Idle` in Park or Neutral. Torque Management cuts power on upshifts. For downshift blips use
  APS (Main) in the Driver Torque Request tables and `Overall Torque Request` on the axis of the E-Throttle Target
  table (and Boost Control Target table), tuned so `Estimated Torque` matches the request
  [help: can_gmtransmission].
- Tap shift: `Manual Mode` must be a toggle, not a momentary input. Tap shift over CAN is not fully tested; it can
  be wired to the TCU instead [help: can_gmtransmission].
- Tested TCU calibrations: Holden 24256125 (2010 to 2017) and 24249179 (2007 to 2009). DTCs for missing modules may
  have to be switched off in the TCU; the ECU's silence during TCU flashing is not fully tested
  [help: can_gmtransmission].

## 12. Mode choice by model

| Car | Bus on the plug-in | Mode |
| --- | --- | --- |
| Audi TT (TTLink) | CAN 2 [help: vw_audi_1_8t_can] | Audi TT |
| Mini R53 (MiniLink) | vehicle bus, number not stated [help: bmw_mini_cooper_s_r53_can] | Mini R50-R53 |
| 350Z (350ZLink) | vehicle bus, number not stated [help: nissan_350z_can_plugin] | Nissan 350Z |
| Patrol Y61 Gen 2 (2017+) TB48 | CAN 2 [help: tb48_pnp_can] | Nissan Patrol Y61 Gen 2 |
| WRXLink (11) | CAN 2, on the main header [help: wrx11_can] | WRX 07-14 or 2015+ |
| GT86/BRZ | CAN 2, on the main header [help: gt86_can] | Toyota GT86 |
| Polaris RZR XP900 | CAN 2 [help: polaris_rzr_xp900_can] | Polaris RZR |

For TTLink, MiniLink and 350ZLink the 5 pin `CAN 1/RS232` plug is called an additional connector, so the car is on
CAN 2; only TTLink says so in words.

## 13. Plug-in ECUs: which CAN port is what

Connector pinouts are in [can.md](can.md) section 1. "5+5" = 5 pin `CAN 1/RS232` and 5 pin `CAN 2/OBD`; "4+4" = 4
pin plug each.

| Plug-in | Ports for aftermarket devices | Source |
| --- | --- | --- |
| BMWLink, VLLink, CivicLink (98), MX5Link, EVOLink (I-III), (IV-VIII), (IX), 300ZLink, GTTLink, S13Link, WRXLink (1-2), (3-4), (7-9), (04), (07), MR2Link V2-3, FZJ100Link, SupraLink | 5+5 | [help: bmw_m50tub25_can, hvlc_can, honda_civic_gen_6_can, mx5_can, n300_can, nissan_skyline_r34_gts_can, nissan_long_can, toyota_fzj100_can, toyota_supra_can] |
| CivicLink (95), RX7Link (S6), VR4Link, MR2Link V1 | one bus only: 5 pin `CAN 1/RS232` | [help: honda_civic_gen_5_can, mazda_rx-7_s6_can, mitusbishi_vr4_can, toyota_mr2_rev1_and_celica_st185_can] |
| DC5 Integra Type R, S2000 AP1, MX5 NB1 and NB2, JZX90 | 4+4 | [help: k20dc5_can, s2000ap1_can, mx5nb1_mx5nb2_can, jzx90_can] |
| RX7Link (S7-8) | bottom board 1.3 and earlier 5+5, 1.4 4+4 | [help: mazda_rx-7_s7-8_can] |
| GTRLink | before bottom board V1.7 5+5, from V1.7 4+4 | [help: ngtr_can] |
| S15Link | before bottom board V1.8 5+5, from V1.8 4+4 | [help: nissan_silvia_180sx_200sx_sr_s] |
| WRXLink (5-6) | before bottom board V1.4 5+5; from V1.4 4+4 plus a second 5 pin plug on the same CAN 1 | [help: subaru_wrx_v5-v6_can] |
| WRXLink (11), GT86/BRZ | CAN 1 on 4 pin; CAN 2 is the car | [help: wrx11_can, gt86_can] |
| TTLink, MiniLink, 350ZLink, AltezzaLink | CAN 1 on 5 pin; the other bus is the car | [help: vw_audi_1_8t_can, bmw_mini_cooper_s_r53_can, nissan_350z_can_plugin, toyota_altezza_sxe10_can] |
| Patrol Y61 Gen 2 | CAN 1 on expansion plug and 4 pin WEiPU; CAN 2 is the car | [help: tb48_pnp_can] |
| JZX100 | CAN 1 not connected anywhere; CAN 2 has a preset (section 14) | [help: toyota_jzx100_can] |
| Polaris RZR XP900 | CAN 1 on the expansion connector: pin 1 CAN H, pin 7 CAN L | [help: polaris_rzr_xp900_can] |

The remaining 5+5 pages: [help: mitsubishi_lancer_evolution_i_can, mitsubishi_lancer_evolution_iv,
mitsubishi_lancer_evolution_ix_can, subaru_wrx_v1-v2_can, subaru_wrx_v3-v4_can, subaru_wrx_v7-v9_can,
subaru_wrx_v10_can, toyota_mr2_rev2-3_and_celica_st205_can].

## 14. Plug-ins with a preset stream: AltezzaLink, JZX100, DC5

These arrive configured; deleting or reusing the channel breaks a factory function.

| Plug-in | Module 2 setup |
| --- | --- |
| AltezzaLink (CAN to BEAN converter) | `User Defined`, 1 Mbit/s. Channel 1 `Transmit User Stream 1`, ID 88, Standard, 20 Hz, file `Link G4X Altezza Plug-in Transmit`. Channel 2 `Receive User Stream 2`, ID 89, Standard, file `Link G4X Altezza Plug-in Receive` [help: toyota_altezza_sxe10_can] |
| JZX100 | `User Defined`, 1 Mbit/s. Channel 1 `Transmit User Stream 1`, ID 11000, **Extended**, 10 Hz, file `Link G4X JZX100 Plugin Transmit`. Sends ECT to the dash gauge and the AC system [help: toyota_jzx100_can] |

- AltezzaLink sends engine speed, ECT, ambient temperature (An Temp 3), Fuel Per Cylinder, AC request, Snow button
  (CAN DI 2), alternator light (DI 5); receives AC request on CAN DI 1 and the Snow button on CAN DI 2
  [help: toyota_altezza_sxe10_can].
- **DC5 Integra** talks to the car over two serial buses, not CAN: `Serial Port 1 Mode` =
  `Honda Integra DC5 Immobiliser`, `Serial Port 2 Mode` = `Honda Integra DC5 Dash` [img: dc5serialsetup.png]. The
  AC request arrives on CAN DI 1 all the same [help: k20dc5_can], so CAN DI 1 is not free.

## Runtime values to log

Wheel speeds with their `CAN DI n Frequency` source, `AC Request` and its CAN DI, `Gear`, `Gear Shifter Position`,
`Estimated Torque`, `Driver Torque Request`, `Overall Torque Request`, `Transmission Maximum Torque Request`,
`Transmission Minimum Torque Request`, `DSC Maximum Torque Request`, `Torque Reduction % Request`, plus `Bus Off`
of the vehicle bus.

## Flaws to look for

- Vehicle mode active, wheel speeds zero: speed sources still on `Digital Input`, or the wrong module.
- GM mode carried from 6.30.2 / 7.7.2 to 6.31.2 / 7.8.2: a `CAN An 1` table axis that was minimum torque now gets
  oil temperature, and the DI 1 switch that was "minimum torque active" now means sport mode.
- Porsche tune updated past 6.29.5 / 7.6.5 without choosing the model again.
- WRX settings copied from an 07-14 car to a 2015+ car: brake pressure moves from An 3 to An 2, so An 2 is no
  longer ambient temperature and An 3 now carries DCCD data.
- Automatic with gear detection by speed ratio: the TCU's gear is ignored. Set `Off / CAN`.
- Automatic without torque cut on shifts, or a dash showing wrong torque: Driver Torque Request table off or empty.
- 350Z or Patrol fans dead: no output (virtual aux) assigned to Engine Fan 1 and 2.
- `Brake Pressure` flat at zero after an update to 6.29.5 / 7.6.5: source not on `CAN`.
- A keypad or E888 added to a car with a vehicle mode without moving its CAN DI and CAN An numbers.
- CE light never comes on: function not assigned to `CAN Aux 1` on GT86, WRX, Porsche or R56.

## Not documented

- Bit rate, IDs and frame layouts of all modes except the GM ID list. Whether a mode sets its own bit rate is not
  stated.
- What the Audi TT and VW GTi modes send.
- Whether OBD works on the vehicle bus next to a vehicle mode; the OBD page only asks for any mode other than
  `OFF`.
