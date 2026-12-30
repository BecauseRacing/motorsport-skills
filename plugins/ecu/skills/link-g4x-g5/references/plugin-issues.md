# Link G4X and G5: plug-in ECUs, known issues per vehicle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents:

- 1. How to use this list
- 2. Vendor status of every plug-in
- 3. Board revisions that matter
- 4. Audi, BMW, Mini, Holden, Polaris
- 5. Honda
- 6. Mazda
- 7. Mitsubishi
- 8. Nissan
- 9. Nissan 360 opto trigger sensor
- 10. Subaru
- 11. Toyota
- 12. Outputs with extra hardware
- 13. Where help pages disagree
- 14. Symptom to cause
- 15. Not documented

## 1. How to use this list

- State of the help of PCLink 7.8.2, 29/04/2026. The vendor asks to check the newest installation manual before
  fitting, and says that not every vehicle variant was tested [help: known_issues].
- "Vendor" facts come from the known issues pages. "Pinout" facts come from notes under the pin tables. Section 13
  lists contradictions found by comparing pages; those are not on any vendor list.
- Ask for the **bottom board revision** first (section 3). It is printed on the bottom board, on some also as a part
  number such as `240-0001-03` or `241-0001-05` [help: mx5nb1_issues, gt86_baseconfig].

## 2. Vendor status of every plug-in

| Status | Plug-ins |
| --- | --- |
| "No known issues" | `TTLink`, `BMWLink`, `VLLink`, `CivicLink (95)`, `CivicLink (98)`, `RX7Link (S6)`, `RX7Link (S7-8)`, `EVOLink (I-III)`, `EVOLink (IX)`, `Polaris RZR XP900`, `WRXLink (1-2)`, `WRXLink (3-4)`, `MR2Link V1`, `MR2Link V2-3`, `JZX100`, `SupraLink` [help: audi_tt_known_issues, bmw_m50tub25_known_issues, holden_vl_rb30_known_issues, honda_civic_gen_5_known_issues, honda_civic_gen_known_issues, mazda_rx-7_s6-8_known_issues, mazda_rx-7_s7_8_knownissues, mitsubishi_evolution_i_-_iii_known_issues, mitsubishi_evolution_ix_known_issues, polaris_rzr_xp900_known_issues, subaru_v1-2_known_issues, subaru_v3-4_known_issues, toyota_mr2_rev1_celica_known_issues, toyota_mr2_celica_known_issues, toyota_jzx100_known_issues, toyota_supra_known_issues] |
| Issues listed | `MiniLink`, DC5, S2000, `MX5Link`, `MX5 NB1`, `MX5 NB2`, `EVOLink (IV-VIII)`, `VR4Link`, `300ZLink`, `350ZLink`, `GTRLink`, `GTTLink`, `S13Link`, `S15Link`, TB48, `WRXLink (5-6)`, `(7-9)`, `(04)`, `(07)`, `(11)`, `AltezzaLink`, `JZX90`, GT86/BRZ, `FZJ100Link` |

"No known issues" does not cover pinout notes and contradictions: `VLLink`, `RX7Link`, `EVOLink (IX)`,
`CivicLink`, `WRXLink (1-2)`, `(3-4)`, both MR2 units and `JZX100` have entries below.

## 3. Board revisions that matter

| Product | Revision | Difference |
| --- | --- | --- |
| `MiniLink` | V1.1 and later | Direct spark upgrade possible [help: bmw_mini_multicoil] |
| DC5 | V1.7 and earlier | Fuel pump output on pin E1 only. V1.8 and later: jumper [help: k20dc5_known_issues] |
| S2000 AP1 | before V1.6 | Other expansion pinout; `Injector 7`, `8` not wired; `DI 1` and `Aux 6` shared [help: s2000ap1_pinout] |
| `MX5Link` | V1.4 and earlier | Two expansion labels wrong [help: mazda_miatamx5gt-x_known_issues] |
| `MX5 NB1` | V1.3 (`240-0001-03`) | Header 5 mm off, trim the case [help: mx5nb1_issues] |
| `MX5 NB2` | 04 and older | VVT does not work correctly, vendor repair [help: mx5nb2_issues] |
| `RX7Link (S7-8)` | V1.4 | 24-pin expansion with `Aux 9`/`10` and relay `Aux 16`; V1.3 and earlier 16-pin without [help: mazda_rx-7_s7-8_pinout] |
| `EVOLink (IV-VIII)` | V1.5 and later | Named in the basemap files [pclink: Sample Maps] |
| `EVOLink (IX)` | V1.6 and later | Named in the basemap file [pclink: Sample Maps] |
| `GTRLink` | V1.2 and later | `TPS Out` scale jumper exists [help: nissan_gtsgtr_ecu_bss] |
| `GTRLink` | V1.7 and later | E-throttle plug with relay `Aux 12`; A/C out on pin 9 is `Ignition 8`, before V1.7 `Aux 3`; the A/C back feed is listed for older boards only [help: nissan_gtsgtr_e-throttle, nissan_gtsgtr_pinout, nissan_gtsgtr_known_issues] |
| `GTRLink` | V1.7 and V1.8 | Expansion label wrong [help: nissan_gtsgtr_known_issues]. V1.8+ is named in the GTR basemap [pclink: Sample Maps] |
| `S15Link` | V1.8 and later | E-throttle plug with relay `Aux 12`, other expansion pinout [help: nissan_sr_short_header_e-throttle, nissan_sr_short_header_pinout] |
| `WRXLink (5-6)` | V1.4 and later | E-throttle plug [help: subaru_v5-6_e-throttle] |
| `JZX90` | V1.4 and earlier | Two idle stepper wires crossed [help: jzx90_issues] |
| `JZX90` | V1.5 and earlier | Hot start trigger problem [help: jzx90_issues] |
| GT86/BRZ | 04 and earlier or 05 and later | Fan outputs, rail pressure pull-up, basemap [help: gt86_pinout, gt86_baseconfig] |

## 4. Audi, BMW, Mini, Holden, Polaris

- **MiniLink:** the extra gauges of the factory `Chrono Pack` are not supported
  [help: bmw_mini_cooper_s_r53_known_issues].
- **MiniLink:** `Ignition 3` and `4` have no igniter; a plain coil on them destroys the output
  [help: bmw_mini_multicoil].
- **VLLink:** internal MAP input is contradictory, section 13.
- **Polaris:** the factory MAP input reads atmosphere only; the internal sensor needs its hose
  [help: polaris_rzr_xp900_pinout, fitting_a_polaris_rzr_ecu].

## 5. Honda

- **DC5, immobiliser lamp:** may keep flashing. The vendor may have a software fix: contact support
  [help: k20dc5_known_issues].
- **DC5, fuel pump does not prime or run** on a car built without the factory immobiliser, board V1.7 or earlier: some
  of these cars use another pin. Move the fuel pump wire from pin E10 to E1. V1.8 and later: set the jumper instead
  [help: k20dc5_known_issues].
- **DC5:** the dash (temperature gauge, AC switch, battery light, pin E24) and the immobiliser (pin E27) talk K-line;
  both serial port modes must be set, see [plugins-setup.md](plugins-setup.md) section 18. `Aux 15` must be on (active
  low) or the ECU does not work right [help: k20dc5_pinout]. The alternator output `Aux 8` is a switch between about
  13 V (on, active low) and 14.5 V (off), not PWM, except some later alternators [help: k20dc5_pinout].
- **S2000:** part of one case boss may have to go for an expansion plug [help: s2000ap1_issues].
- **S2000 before V1.6:** `DI 1` is on header pin C29 and expansion pin 8, `Aux 6` on the e-throttle relay and
  expansion pin 3. Use one of each pair [help: s2000ap1_pinout].
- **Civic (95), (98):** igniter polarity is reversed against other cars: `Spark Edge` = `Rising`
  [help: honda_ignitor_ignition_mode_selection].

## 6. Mazda

- **MX5Link:** boards V1.4 and earlier label the expansion inputs `An Volt 10` and `An Volt 11` as 9 and 10. A sensor
  on the print "9" is `An Volt 10` in PCLink, on the print "10" it is `An Volt 11`
  [help: mazda_miatamx5gt-x_known_issues].
- **MX5Link 1.6:** no ECU fuel pump control and no TPS from factory, see [plugins.md](plugins.md) section 6
  [help: na_mx5_fuel_pump_control, mazda_miatamx5gt-x_tpswiring].
- **MX5 NB1:** board V1.3 (`240-0001-03`), header 5 mm to one side, trim the factory case [help: mx5nb1_issues].
- **MX5 NB1:** tacho pin and tacho output selection were wrong in basemaps before PCLink 6.23.22 and 7.1.21
  [help: pclink_version_information].
- **MX5 NB2:** board 04 and older, VVT does not work correctly: no tune can cure it, contact support for the repair
  [help: mx5nb2_issues].
- **RX-7 (both):** plug-ins have `Ignition 2` on the rear trailing coil and `Ignition 3` on the front trailing coil,
  the reverse of the wire-in order. Use a trigger offset of about 180, **or** `Ignition Drive Reallocation` (channel
  2 to drive 3, channel 3 to drive 2; the help also writes `Ignition Reallocation`) [help: mazda_13b_ignition_wiring,
  ignitionsetup]. Both together, or neither, leave the trailing sparks 180 deg out [assumed].
- **RX-7:** the metering oil pump must be configured before the first start [help: mazda_rx-7_ecus].

## 7. Mitsubishi

- **EVOLink (IV-VIII):** on some cars the fuel pump output and A/C clutch output are swapped; change the output
  functions in the tune [help: mitsubishi_evolution_iv_-_viii_known_issues]. In the pinout these are `Injector 5`
  (pump, pin 8) and `Ignition 3` (A/C, pin 22) [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle]. Sign: the pump
  runs when A/C is requested, or the engine dies after the prime.
- **EVOLink (IV-VIII):** `An Volt 5` has a 4.7 kOhm pull-up, so it is no general voltage input. `Injector 8` carries
  the hold power circuit, not for an injector [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle].
- **EVOLink (IX) in a late JDM Evo 8:** spray relay pin, see [plugins.md](plugins.md) section 7
  [help: mitsubishi_lancer_evolution_ix_loom]. No inlet cam position signal on that car
  [help: mitsubishi_evolution_ix_pinout].
- **VR4Link:** the idle stepper may be wired in reverse. Swap the wires of `Aux 5` and `Aux 6`, or set
  `Stepper Motor direction` to `Reverse` [help: mitsubishi_galant_vr4_gen_6_known_issues].

## 8. Nissan

- **350ZLink:** with four O2 sensors the two rear heaters do not work. If the front sensors are factory wideband types
  they are not read: fit an aftermarket wideband with a 0 to 5 V output [help: nissan_350z_known_issues].
- **GTRLink, warning lamp** on some GTR and 4WD cars: `TPS Out` level too low for the 4WD controller. Turn the TPS
  body slightly to raise the closed voltage, then repeat the TPS calibration [help: nissan_gtsgtr_known_issues]. Check
  the `TPS Out` jumper too [help: nissan_gtsgtr_ecu_bss].
- **GTRLink, automatic cars:** some need the TPS idle switch fed with 12 V. Take the wire out of pin 57 (idle switch
  power, +5V) and join it to the wire of pin 59 (ECU power). Not an issue on manual cars
  [help: nissan_gtsgtr_known_issues].
- **GTRLink, 5 V supply dragged down:** one report of a short on this circuit, cured by removing the wire from pin 57
  [help: nissan_gtsgtr_known_issues]. All sensors on +5V read wrong at once.
- **GTRLink, R34 GTR, boards before V1.7:** the A/C relay is fed hot, so it feeds back into the ECU and drains the
  battery. Move the relay feed to a switched source (the injector ballast resistor supply is suitable) or disconnect
  `Aux 3` (pin 9) [help: nissan_gtsgtr_known_issues].
- **GTRLink, some R34 GTR:** A/C request `DI 4` may need the low side state with the pull-up on
  [help: nissan_gtsgtr_known_issues].
- **GTRLink, RB20DET looms** (the pinout adds RB20DE): injector 4 and 6 pins are swapped in the factory loom. Swap the
  two pins at the ECU plug or the injector sub loom plug [help: nissan_gtsgtr_known_issues, nissan_gtsgtr_pinout].
  With sequential injection the mistake runs, but individual cylinder trims for 4 and 6 act on the other cylinder.
- **GTRLink, V1.7 and V1.8:** the expansion pin labelled `An Volt 2` is `An Volt 12`
  [help: nissan_gtsgtr_known_issues].
- **GTTLink, 4WD cars** (R34 non-GTR 4WD, Stagea): engine runs, the 4WD lamp stays on and the system may not work
  right. Common fix: blue plug loom and the GTR plug-in [help: nissan_r34_gts_known_issues].
- **GTTLink, factory traction control:** no longer works, TCS and slip lamps on [help: nissan_r34_gts_known_issues].
- **GTTLink, tacho duty:** 20% for RB20DE and RB25DE, 70% for RB25DET [help: nissan_r34_gts_pinout].
- **S15Link:** the fuel pump relay is on `Aux 5` or `Injector 6` depending on the car
  [help: nissan_sr_short_header_pinout].
- **300ZLink, GTRLink, GTTLink, S13Link, S15Link:** trigger sensor, section 9.
- **TB48:** the `Nissan Patrol Y61 Gen 2` CAN mode does not work for automatic cars, because no torque reduction value
  for shifts is received [help: tb48_pnp_known_issues]. The CAN page describes this value as received, section 13.

## 9. Nissan 360 opto trigger sensor

Applies to `300ZLink`, `GTRLink`, `GTTLink`, `S13Link`, `S15Link` with the factory cam angle sensor
[help: n300_issues, nissan_gtsgtr_known_issues, nissan_r34_gts_known_issues, nissan_srca_long_header_known_issues,
nissan_sr_short_header_known_issues].

- Cause: the sensor sits on the cam drive. High rpm, aftermarket cams and stiffer valve springs shake it out of true.
- Signs: misfire, or what feels like a rev limit below the set one. Compare with `Trig1 Err Counter` and the limit
  status values before blaming fuel or coils.

| Remedy | Vendor's view |
| --- | --- |
| Crank trigger with cam sync | Best, costly and harder to fit |
| Aftermarket disc inside the factory sensor, or an aftermarket cam trigger | Most common |
| Keep the sensor, remove play: new O-ring on the shaft, tight spline, correct belt tension (perhaps a new tensioner), OEM or better belt that is not worn or stretched | Lowers the chance |
| New factory sensor | Normally cures it, dear and hard to find |

- Firmware: tolerance and sync of this mode were changed several times, see
  [firmware-versions.md](firmware-versions.md) and [trigger.md](trigger.md). Offsets in the Nissan 360 opto basemaps
  changed in PCLink 7.1.21 [help: pclink_version_information], so do not copy an offset between an old tune and a new
  basemap; set the base timing again.

## 10. Subaru

- **WRXLink (1-2), WRX RA:** the fifth injector is on pin 25 and stays on. Remove that wire or unplug the injector
  [help: subaru_v1-2_pinout].
- **WRXLink (3-4):** speed input pull-up was wrong in basemaps before PCLink 7.1.21
  [help: pclink_version_information].
- **WRXLink (5-6):** some V6 cars need the `Subaru V7-8` MAP calibration. The right one gives about 101 kPa at key-on
  [help: subaru_v5-6_known_issues].
- **WRXLink (7-9), AUDM:** on some cars pin D11 is alternator control, not the spray relay, and the spray has its own
  module; pin B12 (spray switch) is then empty. The car runs, but the basemap output on D11 (`Injector 6`) must be
  changed: a spray function there would switch the alternator control [help: subaru_v7-9_known_issues,
  subaru_v7-9_pinout_2].
- **WRXLink (7-9):** wrong jumper position = the ECU does not power up; jumper labels can be wrong for the market
  [help: subaru_v7-9_ecu_bss].
- **WRXLink (04), (07):** cars without a fuel temperature sensor: turn that input off, or its false value corrects the
  fuel [help: subaru_v10_known_issues].
- **WRX V7 to V10:** trigger offset moved by 360 deg in firmware 6.16.27 (PCLink 6.16.64). Older tunes need the
  offset checked [help: ecu_firmware_version_information, pclink_version_information].
- **WRX11, key start cars:** the security or immobiliser lamp may stay on [help: wrx11_issues].
- **WRX11, 2013-2014 cars:** AC request and CE lamp over CAN reported dead, the vendor had no car to test
  [help: wrx11_issues]. Later firmware touches the same area: 6.29.5/7.6.5 added a CE light output (`CAN Aux 1`) to
  the 07-14 modes, 6.30.2/7.7.2 added a second AC request input to the 2015+ modes
  [help: ecu_firmware_version_information]. The CAN page gives `CAN Aux 1` as CE light in the 2015+ modes, and in
  the older modes on 2012-2014 cars only [help: wrx11_can]. So update first, then test the lamp; AC request on
  2013-2014 stays open.
- **WRX11:** the secondary air pump is not supported [help: subaru_v11_compat]. No exhaust AVCS: turn those cams off
  in the basemap [help: wrx11_baseconfig].
- **WRX11:** `An Volt 6` (A33) and `An Volt 11` (B24) have pull-ups. `Injector 8` is not wired out, so staged
  injection is group only. WRX11USDM has `Injector 5` to `8` on the expansion plug, sequential staging possible
  [help: wrx11_pinout].

## 11. Toyota

- **AltezzaLink:** no traction control; the `TRC` lamp flashes, the vendor's only cure is to remove the bulb; ABS
  works. On the facelift car (from April 2001) the fuel level and instant consumption gauges do not work
  [help: toyota_altezza_sxe10_known_issues].
- **JZX90, TRC lamp** may come on, factory TRC is not supported [help: jzx90_issues].
- **JZX90, idle stepper does not work right**, board V1.4 and earlier: two stepper wires are crossed. Swap the pins of
  `Aux 6` and `Aux 7` (header 21 and 22) [help: jzx90_issues, jzx90_pinout].
- **JZX90, hard or no start when hot**, board V1.5 and earlier: 0 rpm or wild rpm while cranking although the trigger
  scope looks acceptable. The traction ECU shares the crank signal and adds a DC offset. Disconnect the wire of ECU
  pin 60; no side effects reported [help: jzx90_issues].
- **JZX90 in a JZZ30 Soarer (1JZ-GTE):** pins match, the board does not fit the Soarer case [help: jzx90_issues].
- **JZX100:** two factory MAF pin orders exist, measure before using the plug [help: jzx100_pinout].
- **MR2 (both plug-ins):** the AC request comes from the A/C clutch, not from the button
  [help: toyota_mr2_rev1_celica_pinout, toyota_mr2_celica_pinout].
- **FZJ100Link:** automatic gearboxes do not work with this ECU [help: fzj100_known_issues].

GT86/BRZ (G5) [help: gt86_known_issues]:

- Storing (`F4`) can switch on the ABS and CE lamps. Turn the car off and on; not a fault of the tune.
- The factory wide range air fuel sensor is not supported, the narrowband is. Fit an aftermarket wideband.
- 2017+ cars have a LIN alternator; the ECU has no link to it, charging sits near 13.8 V. Battery current and
  temperature are LIN too, so `An Volt 6` and `An Temp 4` show nothing useful from the header on these cars [assumed
  for the last part]: put the jumpers to expansion.
- 2017+ car on a board before 05: crank sensor type, rail pressure sensor wiring and calibration must be changed,
  values in [plugins-setup.md](plugins-setup.md) section 5. The DI fuel pressure source moves from `An Volt 3` to
  `An Volt 4` (pin C7) [help: gt86_known_issues], which the pinout labels `Bank 2 DI Rail Pressure`
  [help: gt86_pinout], see section 13.
- `Aux 14` must be active and low, or the DI box has no power: no DI injection, no DI pump.
- `DI Injector drive mode` stays `Standard`; the board does the polarity change and pull-up. `Inversed with pull-up`
  would invert twice.
- Starter relay logic differs between key start and push button cars: a key start car with the relay off cannot crank.
- USB trouble of this plug-in was fixed in firmware 7.6.6 [help: ecu_firmware_version_information].

## 12. Outputs with extra hardware

These channels do not behave as the generic drive tables say. Do not reassign them without the pinout page.

| Product | Channel | What it is |
| --- | --- | --- |
| Civic (95), (98) | `Aux 5`, `Aux 6` | High side at the pin; set as low side in PCLink [help: honda_civic_gen_5_pinout, honda_civic_gen_6_pinout] |
| S2000 | `Ignition 5`, `Ignition 6` | VTEC solenoid and tacho hardware, not for coils [help: s2000ap1_pinout] |
| `MX5 NB2` | `Aux 1` | High side (VVT or wastegate) [help: mx5nb2_pinout] |
| `GTRLink` | `Injector 7 (Aux)` | Diode to 12 V, not for an injector [help: nissan_gtsgtr_pinout] |
| `S15Link` | `Injector 7` | Idle solenoid hardware, not for an injector [help: nissan_sr_short_header_pinout] |
| `EVOLink (IV-VIII)`, `EVOLink (IX)`, `SupraLink` | `Injector 8` | Hold power [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle, mitsubishi_evolution_ix_pinout, toyota_supra_pinout] |
| `VR4Link`, `WRXLink (5-6)` | `Injector 6` | ECU hold power; the pages name no special hardware [help: mitsubishi_galant_vr4_gen_6_pinout, subaru_v5-6_pinout] |
| `JZX90` | `Injector 8` | Main relay control, high side [help: jzx90_pinout] |
| WRX11, USDM | `Ignition 8` | Pull-up for the tacho [help: wrx11_pinout] |
| TB48 | `An Volt 10` | 1 kOhm pull-up, cruise switches [help: tb48_pnp_pinout] |
| Many others (see pinout) | `Injector 7`, `Injector 8` | Not wired out and without injector hardware [help: bmw_m50tub25_pinout, subaru_v3-4_pinout, toyota_mr2_celica_pinout] |

The `Aux 5`-`8` high side driver chip is not fitted on every plug-in, so stepper or TGV control by these pins must be
confirmed in the pinout [help: output_limitations].

## 13. Where help pages disagree

The pinout is the better source in most rows, because it is consistent with the other channels of the same table
[assumed]. Prove it on the car.

| Product | Page A | Page B | Test |
| --- | --- | --- | --- |
| `VLLink` internal MAP | `An Volt 1` [help: holden_vl_rb30_map] | `An Volt 3`; `An Volt 1` is TPS [help: holden_vl_rb30_pinout] | Vacuum on the hose, watch both inputs |
| `AltezzaLink` internal MAP | `An Volt 3` [help: toyota_altezza_sxe10_map] | `An Volt 11`; `An Volt 3` is `APS (Main)` [help: toyota_altezza_sxe10_pinout] | Same. Calibration, 4 or 7 bar: [plugins-setup-2.md](plugins-setup-2.md) section 9 |
| WRX11 e-throttle relay | `Ignition 8` [help: subaru_v102_e-throttle] | `Aux 13`; `Ignition 8` is tacho [help: wrx11_pinout] | Compare with the shipped WRX11 basemap |
| GT86 2017+ DI rail pressure | C7 (`An Volt 4`) is bank 2 rail pressure [help: gt86_pinout] | 2017+ on an old board: DI fuel pressure source moves from `An Volt 3` to `An Volt 4` [help: gt86_known_issues] | Log `An Volt 3` and `An Volt 4` against rail pressure |
| WRX V10 `An Temp 3` | Factory IAT on some STI [help: subaru_v102_iat] | Fuel temperature [help: subaru_v102_pinout] | Cold reading, unplug the sensor |
| `GTRLink` front AFM | `An Volt 6` [help: nissan_gtsgtr__map] | `An Volt 5`; `An Volt 6` is O2 [help: nissan_gtsgtr_pinout] | Pin 35 |
| `RX7Link (S7-8)` e-throttle | `Aux 9`/`10` not wired out [help: mazda_rx-7_s7-8_e-throttle] | On the plug from board V1.4, relay `Aux 16` [help: mazda_rx-7_s7-8_pinout] | Board revision |
| `JZX90` internal MAP | "7 Bar (3 Bar of boost)" [help: jzx90_jumper] | 4 bar = 3.0 boost, 7 bar = 6.0 boost [help: jzx90_map] | Sticker, key-on `MAP` against `BAP` |
| `EVOLink (IX)` jumper | "Internal 4 Bar" | 4 or 7 bar by board age, same page [help: mitsubishi_evo_ix_map] | Same |
| TB48 automatic | No torque reduction value received [help: tb48_pnp_known_issues] | Requests arrive in `Torque Reduction % Request` [help: tb48_pnp_can] | Log that runtime through a shift; the `.rtcr` lists only `Torque Reduction Request` [pclink: DefaultParameterConfig.rtcr] |
| Trailing ignition, RX-7 | Offset "~180" [help: mazda_13b_ignition_wiring] | Offset 180, or reallocation [help: ignitionsetup] | Timing light on both rotors, leading and trailing |
| WRX V10 naming | `WRXLink (10)`, "2004-2006" and "2007" [help: subaru_v10_compat] | `WRXLink (04)` and `(07)` [help: subaru_v102_pinout] | Same two products |

## 14. Symptom to cause

| Symptom after fitting | Look at |
| --- | --- |
| ECU does not power up | WRX V7-9 jumper block; WRX V10 year jumpers (main relay pin); bent Nissan header plug |
| Pump does not prime | S2000 jumper; `MX5 NB1` jumper; DC5 without immobiliser; Evo 4-8 pump and A/C swap; MX5 1.6 without AFM; `S15Link` `Aux 5` or `Injector 6` |
| No sync, trigger errors | DIP switches on WRX V3-6, `S15Link`, `GTRLink`; `JZX90` pin 60 when hot; GT86 2017+ on an old board (Hall sensor) |
| No spark on cylinders 3 and 4 | `S13Link` J1; `S15Link` year jumpers (cylinders 2 to 4) |
| Coil overheats on a Civic | `Spark Edge` not `Rising` |
| Misfire only at high rpm, Nissan | Section 9 |
| Idle control acts the wrong way | `VR4Link` stepper direction; `JZX90` crossed wires |
| Battery flat overnight | R34 GTR A/C relay, board before V1.7 |
| All 5 V sensors wrong together | Expansion +5V overload; `GTRLink` pin 57 |
| Fuel trim drifts with a sensor that is not there | WRX V10 fuel temperature |
| `MAP` wrong at key-on | 4 or 7 bar calibration, MAP jumper, Subaru `V7-8` or `V9` |
| No DI fuel pressure on GT86 | `Aux 14`; rail sensor pull-up and calibration |
| Dash lamps on, engine fine | GTT 4WD and TCS, Altezza and JZX90 TRC, WRX11 key start security, DC5 immobiliser, GT86 after `F4` |

## 15. Not documented

- Fix status or dates for the vendor issues; the help names a firmware only for the GT86 USB fault.
- Whether the board repair for `MX5 NB2` VVT changes a visible marking.
- Which DC5, Evo 4-8, V6 and AUDM V7-9 cars are the exceptions: test the output or the pin.
