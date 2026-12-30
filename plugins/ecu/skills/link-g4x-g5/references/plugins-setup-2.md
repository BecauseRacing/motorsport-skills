# Link G4X and G5: plug-in ECUs, MAP, IAT and e-throttle inputs per vehicle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read section 1, then the section of the vehicle):

- 1. How to read this file
- 2. Summary table
- 3. Audi, BMW, Mini, Holden, Polaris
- 4. Honda
- 5. Mazda
- 6. Mitsubishi
- 7. Nissan
- 8. Subaru
- 9. Toyota
- 10. Flaws to look for
- 11. Not documented

Setup procedures are in [plugins-setup.md](plugins-setup.md), jumpers in [plugins.md](plugins.md) (Subaru, Toyota:
[plugins-2.md](plugins-2.md)), full pin lists in [plugin-pinouts.md](plugin-pinouts.md).

## 1. How to read this file

- **MAP and IAT through the expansion connector** is an option on nearly every plug-in, with sensor supply, ground and
  spare inputs; it is not repeated below. The `WRXLink (04)`, `(07)`, `(11)` MAP page does not list it, but the plugs
  have spare inputs [help: subaru_impreza_wrx_v10_map, subaru_v102_pinout, wrx11_pinout].
- **Through the AFM/MAF plug** means a new sensor on the factory air meter wires. The air meter must then be
  impossible to plug back in [help: audi_tt_map_sensor]. A MAP sensor needs a +5V feed; the MX5 NB air meter plug
  carries 12 V [help: mx5nb1_mx5nb2_map].
- An `An Volt` input reads an NTC sensor only with a pull-up to +5V, typically 1 kOhm
  [help: mitsubishi_evolution_iv_-_viii_iat, subaru_v1-2iat].
- **"4/7 bar"** = internal sensor, 4 bar absolute on old boards or 7 bar absolute on boards with the `7 Bar` sticker
  [help: manifold_absolute_pressure_sen].
- **E-throttle, three cases:** *factory* = the car has it; *direct* = `Aux 9`/`Aux 10` reach a plug, so the ECU drives
  a motor; *external* = the bridge is not wired out, two other Aux outputs drive an external controller. A conversion
  needs three more analog inputs: `TPS (Sub)`, `APS (Main)`, `APS (Sub)`. Where only two are free, one comes from the
  main header or the APS signals come over CAN [help: ethrottle_output_plugin, bmw_m50tub25_e-throttle].
- *Dummy relay* = the plug-in has no e-throttle relay and the bridge shares the ECU supply. Some Aux must still be
  assigned as `E-Throttle Relay`, but it cannot cut the motor power [help: mitsubishi_evolution_iv_-_viii_e-throttle].
  So the ECU's relay cut-off does not isolate the throttle on these units.
- Wrong direction of the blade: `Aux 9` active state in `Electronic Throttle` > `E-Throttle 1` > `E-Throttle Setup`,
  or swap motor plus and minus [help: audi_tt_e-throttle].

## 2. Summary table

AV = `An Volt`, AT = `An Temp`. "Pin" facts come from the pinout pages. **(!)** = help pages disagree, see the vehicle
section.

| Product | Internal MAP | Factory MAP | AFM/MAF signal | Factory or AFM IAT | E-throttle | Relay |
| --- | --- | --- | --- | --- | --- | --- |
| `TTLink` | AV1, 4/7 bar | - | AV2 | AT2 | factory, Aux 9/10 | `Aux 8` |
| `BMWLink` | AV1, 4/7 bar | - | AV6 | AT2 | external, Aux 1/2 | - |
| `MiniLink` | none | AV1 post, AV2 pre supercharger | - | AT2 | factory, Aux 9/10 | none, map uses `Aux 7` |
| `VLLink` | AV3 or AV1 (!), 4/7 bar | - | - | AT2 (AFM pin 6) | external, Aux 1/2 | - |
| `Polaris RZR XP900` | AV3, 4/7 bar | AV1, atmosphere only | - | AT2 | external, Aux 3/4 | - |
| `CivicLink (95)` | none | AV3 | - | AT2 | external, Aux 1/2 | - |
| `CivicLink (98)` | none | AV1 | - | AT1 | external, Aux 3/4 | - |
| DC5 | AV1 by jumper, 7 bar | AV1 by jumper | - | AT2 | direct | `Aux 16` |
| S2000 AP1 | none | AV1 | - | AT1 | direct | `Aux 6` |
| `MX5Link` | AV3, 4/7 bar | - | AV4 | AT2 | external, Aux 1/2 | - |
| `MX5 NB1` | AV1, 7 bar | - | AV4 | AT2 | direct | `Aux 16` |
| `MX5 NB2` | AV1, 7 bar | - | AV3 | AT2, AT3 Mazdaspeed | direct | `Aux 16` |
| `RX7Link (S6)` | none | AV3 | - | AT1 | external, Aux 1/2 | - |
| `RX7Link (S7-8)` | none | AV4 | - | AT3 | external, or direct on V1.4 (!) | `Aux 16` on V1.4 |
| `VR4Link` | AV3, 4/7 bar | - | AV2 | AT1 | external, Aux 1/2 | - |
| `EVOLink (I-III)` | AV1, 4/7 bar | - | AV2 | AT2 | external, Aux 3/4 | - |
| `EVOLink (IV-VIII)` | AV1, 4/7 bar | AV8 | AV2 | AT2 | direct | dummy |
| `EVOLink (IX)` | AV1 by jumper, 4/7 bar | AV1 by jumper | AV2 | AT2 factory, AT3 MAF | direct | dummy |
| `300ZLink` | AV1, 4/7 bar | - | AV2 | AT2 (fuel temp wire) | external, Aux 1/2 | - |
| `350ZLink` | AV9, 4/7 bar | - | AV3 | AT2 (MAF) | factory, Aux 9/10 | `Ignition 7` |
| `GTRLink` | AV1, 4/7 bar | - | AV4 rear, AV5 or AV6 front (!) | AT2, GTR only | direct from V1.7, else external Aux 1/2 | `Aux 12` |
| `GTTLink` | none | AV3, RB25DET | AV1 | none | external, Aux 3/4 | - |
| `S13Link` | AV3, 4/7 bar | AV2, S14 SR20DET | AV4 | AT2, some CA18 | external | - |
| `S15Link` | AV3, 4/7 bar | - | AV4 | none, AT2 spare on pin 15 | direct from V1.8, else external Aux 3/4 | `Aux 12` |
| TB48 | AV11, 4 bar | - | AV5 | AT2 (MAF) | factory, Aux 9/10 | `Ignition 8` |
| `WRXLink (1-2)` | none | AV1 | AV2 | none | external, Aux 1/2 | - |
| `WRXLink (3-4)` | none | AV1 | AV2 | AT2, some cars | external, Aux 1/2 | - |
| `WRXLink (5-6)` | none | AV1 | AV2 | none | direct from V1.4, else external | not stated |
| `WRXLink (7-9)` | none | AV1 | AV2 | AT1 MAF, AT3 Spec C | direct | dummy |
| `WRXLink (04)`, `(07)` | none | AV1 | AV8 | AT2 MAF (!) | factory, Aux 9/10 | `Ignition 8` |
| WRX11, WRX11USDM | none | AV1 | AV8 by jumper | AT2 and AT3 (!) | factory, Aux 9/10 | `Aux 13` (!) |
| `AltezzaLink` | AV11 or AV3 (!), 4/7 bar | - | AV4 | AT2 | factory, Aux 9/10 | `Aux 7` (clutch) |
| `MR2Link V1` | none | AV3 | AV4 | AT2 AFM, AT3 pin 45 | external, Aux 1/2 | - |
| `MR2Link V2-3` | none | AV3 Celica, AV4 MR2 | - | AT3 manifold, AT2 air box | external, Aux 1/2 | - |
| `JZX90` | AV1 by jumper, 4/7 bar | AV1 by jumper | - | AT2 | direct | `Aux 16` |
| `JZX100` | AV11, 4/7 bar | - | AV6 | AT3 | direct | `Aux 15` |
| `FZJ100Link` | none | AV6 | AV4 | AT4 ambient | external | - |
| `SupraLink` | none | AV1 | AV2 | AT2 | direct | dummy |
| GT86/BRZ | none | AV1 | AV5 | AT2 (MAF) | factory, Aux 9/10 | `Aux 11` |

Sources: the per-vehicle pages cited in sections 3 to 9.

## 3. Audi, BMW, Mini, Holden, Polaris

- **TTLink.** MAP: internal, or through the AFM signal wire, or the expansion pins inside the main header
  [help: audi_tt_map_sensor]. IAT: factory sensor [help: audi_tt_iat]. E-throttle: [help: audi_tt_e-throttle].
- **BMWLink.** MAP: internal, or AFM wire [help: bmw_m50tub25_map_sensor]. IAT: factory
  [help: bmw_m50tub25_iat_sensor]. E-throttle: Aux 1 and 2 are the two idle valve outputs, two inputs free on the
  expansion plug [help: bmw_m50tub25_e-throttle].
- **MiniLink.** `MAP` source is the post supercharger sensor with the BMW Mini calibration
  [help: bmw_mini_cooper_s_r53_map]; the pre supercharger sensor is on `An Volt 2`
  [help: bmw_mini_cooper_s_r53_pinout]. IAT: factory [help: bmw_mini_cooper_s_r53_iat]. The basemap assigns `Aux 7` as
  e-throttle relay, connected to nothing: do not reuse or clear it [help: bmw_mini_cooper_s_r53_e-throttle].
- **VLLink.** Internal MAP: the MAP page says `An Volt 1` [help: holden_vl_rb30_map], the pinout says `An Volt 3` and
  gives `An Volt 1` to the TPS [help: holden_vl_rb30_pinout]. The pinout fits the rest of the pin list, so try AV3
  first [assumed: the input that follows a hose pressure change is the right one]. IAT: AFM plug pin 6 (tan) is
  `An Temp 2`, ground at pin 1 (black) [help: holden_vl_rb30_iat]; `An Temp 2` is also on the expansion plug
  [help: holden_vl_rb30_pinout], so one sensor only. E-throttle: Aux 1 is the red CE lamp, Aux 2 the idle solenoid;
  two free inputs [help: holden_vl_rb30_e-throttle].
- **Polaris RZR XP900.** Use the internal sensor on `An Volt 3` with its hose [help: polaris_rzr_xp900_map]; the
  factory sensor on `An Volt 1` sees atmosphere only [help: polaris_rzr_xp900_pinout]. IAT: factory
  [help: polaris_rzr_xp900_iat]. E-throttle: `Aux 10` not wired out, too few free inputs
  [help: polaris_rzr_xp900_e-throttle].

## 4. Honda

- **CivicLink (95).** Factory MAP is good for 1.2 bar of boost [help: honda_civic_gen_5_map]. IAT:
  [help: honda_civic_gen_5_iat]. E-throttle: Aux 1 idle solenoid, Aux 2 CE light, exactly three free inputs
  [help: honda_civic_gen_5_e-throttle].
- **CivicLink (98).** Factory MAP, range not stated [help: honda_civic_gen_6_map]. IAT is `An Temp 1` here and `ECT`
  is `An Temp 2`, the reverse of the (95) [help: honda_civic_gen_6_iat, honda_civic_gen_6_pinout]. E-throttle: Aux 3
  A/C clutch, Aux 4 CE light [help: honda_civic_gen_6_e-throttle].
- **DC5.** Jumper on factory sensor: calibration `Honda K20`. Jumper on internal: `7 Bar` (6.0 bar boost)
  [help: k20dc5_map]. IAT [help: k20dc5_iat]. E-throttle plug with `Aux 9`, `Aux 10` and four `An Volt`
  [help: k20dc5_e-throttle].
- **S2000 AP1.** Factory MAP, calibration `Honda 92-99` [help: s2000ap1_map]. IAT [help: s2000ap1_iat]. E-throttle
  plug with four `An Volt` [help: s2000ap1_e-throttle]; their numbers changed with board V1.6 (6 to 9 after, 7 to 10
  before), and before V1.6 `Aux 6` is also on expansion pin 3, which must stay empty when the relay is used
  [help: s2000ap1_pinout].

## 5. Mazda

- **MX5Link.** MAP: internal, or AFM wires [help: mazda_miatamx5gt-x_map]. IAT: the AFM sensor is accepted for
  naturally aspirated engines only; with boost fit a fast sensor before the throttle, on the AFM wires or the
  expansion plug [help: mazda_miatamx5gt-x_iat]. E-throttle: Aux 1 idle solenoid, Aux 2 free, fan relay or overboost
  buzzer by model [help: mazda_miatamx5gt-x_e-throttle].
- **MX5 NB1, NB2.** MAP through the MAF plug needs its own +5V feed (the MAF has 12 V) and the MAF pull-down jumper
  removed [help: mx5nb1_mx5nb2_map]. IAT: air box sensor, naturally aspirated only; its wires can carry the new
  sensor; `An Temp 3` and `4` on the expansion plug, but on Mazdaspeed `An Temp 3` is the factory second IAT
  [help: mx5nb1_mx5nb2_iat]. E-throttle plug with four `An Volt` [help: mx5nb1_mx5nb2_ethrottle].
- **RX7Link (S6).** Factory sensor is a 220 kPa part [help: mazda_rx-7_s6-7_map], about 1.2 bar boost if read
  as absolute [assumed]. IAT
  [help: mazda_rx-7_s6-7_iat]. E-throttle: Aux 1 boost solenoid, Aux 2 idle solenoid, two free inputs
  [help: mazda_rx-7_s6-7_e-throttle].
- **RX7Link (S7-8).** Factory sensor 220 kPa [help: mazda_rx-7_s7-8_map_ext]. IAT [help: mazda_rx-7_s7-8_iat_exp].
  E-throttle: the page says `Aux 9`/`10` are not wired out [help: mazda_rx-7_s7-8_e-throttle]; the pinout has them on
  expansion pins 8 and 7 with relay `Aux 16` on board V1.4 [help: mazda_rx-7_s7-8_pinout]. Trust the pinout for V1.4
  [assumed].

220 kPa is the end of both factory RX-7 sensors: above it `MAP` flat-lines and a MAP limit set higher cannot trip.

## 6. Mitsubishi

- **VR4Link.** MAP: internal, or AFM wire [help: mitsubishi_vr4_map]. IAT: `An Temp 1` if the car has the sensor;
  `ECT` is `An Temp 2` [help: mitsubishi_vr4_iat, mitsubishi_galant_vr4_gen_6_pinout]. E-throttle: Aux 1 boost
  solenoid, Aux 2 EGR, two free inputs [help: mitsubishi_galant_vr4_gen_6_e-throttle].
- **EVOLink (I-III).** No suitable factory IAT; AFM temperature wire is `An Temp 2`
  [help: mitsubishi_evolution_i_-_iii_iat]. E-throttle: Aux 3 MIVEC, Aux 4 boost solenoid
  [help: mitsubishi_evolution_i_-_iii_e-throttle]. AFM plug of the Evo 3, 8 positions, seen from the wire side with
  the latch up, left to right [help: mitsubishi_evolution_i_-_iii_map] [img: hmfile_hash_62f9bad3.png], position 1 =
  +5V, 3 = `An Volt 2`, 4 = +12V, 5 = ground, 6 = `An Temp 2`.
- **EVOLink (IV-VIII).** AFM plug, 7 pins, looking into the AFM, latch up, 1 at the left
  [help: mitsubishi_evo_iv_-_viii_map] [img: hmfile_hash_960dd019.png], pin 1 = +5V, 3 = `An Volt 2`, 4 = +14V, 5 =
  signal ground, 6 = `An Temp 2`. The factory MAP sensor (some models) has no fixed calibration, it varies by model
  [help: mitsubishi_evo_iv_-_viii_map]. IAT: no suitable factory sensor; the fuel temperature pin 77 (`An Temp 3`)
  with ground pin 92 works; the expansion plug has only `An Volt`, so add 1 kOhm to +5V
  [help: mitsubishi_evolution_iv_-_viii_iat]. E-throttle: [help: mitsubishi_evolution_iv_-_viii_e-throttle].
- **EVOLink (IX).** Factory MAP: calibration `EVO 9` [help: mitsubishi_evo_ix_map]. That page calls the jumper choice
  "Internal 4 Bar" although the same page allows 7 bar. Factory IAT exists on cars that are not Euro spec
  [help: mitsubishi_evolution_ix_iat]. E-throttle: [help: mitsubishi_evolution_ix_e-throttle].

## 7. Nissan

- **300ZLink.** MAP [help: nissan_300zx_z32_map]. No factory IAT is listed; use the fuel temperature sensor wire
  (`An Temp 2`) or the expansion plug [help: nissan_300zx_iat]. E-throttle: Aux 1 boost solenoid, Aux 2 `FP Speed 1`
  [help: nissan_300zx_z32_e-throttle].
- **350ZLink.** MAP on `An Volt 9` [help: nissan_350z_map]. The MAF sits outside the manifold; the help advises an
  aftermarket IAT sensor on the MAF IAT wires or expansion plug [help: nissan_350z_iat]. Relay is written
  `Aux Ignition 7` [help: nissan_350z_e-throttle].
- **GTRLink.** Front AFM (GTR): the MAP page says `An Volt 6` [help: nissan_gtsgtr__map], both pinouts say `An Volt 5`
  (pin 35) and give `An Volt 6` to the front O2 signal [help: nissan_gtsgtr_pinout]. IAT [help: nissan_gtsgtr_iat].
  E-throttle from board V1.7: own plug, four `An Volt`, relay `Aux 12`; before V1.7 the external route takes
  `FP Speed 1` and `2`, so the pump speed method must change [help: nissan_gtsgtr_e-throttle].
- **GTTLink.** Factory MAP (RB25DET only [help: nissan_r34_gts_pinout]) reads 125 kPa (18 psi) of boost, calibration
  `Nissan R34`, and **must be re-plumbed** to a source with vacuum and boost [help: nissan_r34_gts_map]. IAT only
  through the expansion plug [help: nissan_r34_gts_iat]. E-throttle: pins must be rearranged to free Aux 3 and 4
  [help: nissan_r34_gts_e-throttle].
- **S13Link.** MAP [help: nissan_srca_long_header_map]; the S14 SR20DET factory MAP sensor is on pin 35, `An Volt 2`,
  only in the pinout [help: nissan_srca_long_header_pinout]. IAT [help: nissan_srca_long_header_iat]. E-throttle:
  rearrange pins to free Aux 1/2 or 3/4 and keep tacho and fuel pump [help: nissan_srca_long_header_e-throttle].
- **S15Link.** MAP [help: nissan_sr_short_header_map]. IAT: header pin 15 (`An Temp 2`, a diagnostic wire) to ground
  pin 17, 21 or 29; or pin 16 with jumper J8 on `An Volt 4` [help: nissan_sr_short_header_iat]. E-throttle by board:
  V1.8 and later direct; before, Aux 3 (A/C clutch) and Aux 4 (CE lamp) [help: nissan_sr_short_header_e-throttle].
- **TB48.** Internal sensor 4 bar, calibration `4 Bar`; or MAF wire `An Volt 5` [help: tb48_map]. IAT in the MAF; an
  aftermarket sensor can take over its wires [help: tb48_pnp_iat]. A second e-throttle can run on `Aux 11`/`12`,
  expansion plug [help: tb48_pnp_e-throttle].

## 8. Subaru

- **WRXLink (1-2) to (7-9), MAP.** Factory sensor limit: V1-6 125 kPa (18 psi) boost, V7-9 23 psi (about 160 kPa).
  Upgrade by replacing the sensor in place [help: subaru_v1-22_map].
- **V1-2.** No factory IAT. AFM signal wire (`An Volt 2`) with a 1 kOhm pull-up, or expansion plug
  [help: subaru_v1-2iat]. E-throttle: Aux 1 idle close, Aux 2 idle open [help: subaru_v1-2_e-throttle].
- **V3-4.** Some cars have a factory IAT (`An Temp 2`) [help: subaru_v3-4_iat]. E-throttle as V1-2
  [help: subaru_v3-4_e-throttle].
- **V5-6.** No factory IAT and no wire into the engine bay: expansion plug [help: subaru_v5-6_iat]. E-throttle plug
  from board V1.4: `Aux 9`, `Aux 10`, three inputs, 5 V, ground; no relay output is named
  [help: subaru_v5-6_e-throttle].
- **V7-9.** `An Temp 3` only on Spec C (without that sensor the wires do not reach the engine bay). The AFM IAT is
  called unsuitable for tuning; its wire (`An Temp 1`) can take a proper sensor. Or a new wire in pin D14 with ground
  from B19 [help: subaru_v7-9_iat]. E-throttle: expansion plug, dummy relay [help: subaru_v7-9_e-throttle].
- **V10 and V11, MAP.** Factory sensor good for 160 kPa (23 psi) boost, replace in place for more. V11: `Subaru V9` or
  `Subaru V7-8` calibration by the BAP comparison [help: subaru_impreza_wrx_v10_map].
- **V10 and V11, IAT.** The page covers both: AFM IAT `An Temp 2` (unsuitable where it is, wire can be reused), and
  "some STI" a factory sensor near the throttle on `An Temp 3` [help: subaru_v102_iat]. AFM plug, looking into the
  loom plug, latch up [img: hmfile_hash_1e0b03ae.png], pin 1 = +14V, 2 = ground, 3 = MAF, 4 = IAT, 5 = ground. The
  pinouts narrow this:

| ECU | `An Temp 2` | `An Temp 3` |
| --- | --- | --- |
| `WRXLink (04)`, `(07)` | IAT from MAF | **Fuel temperature** [help: subaru_v102_pinout] |
| WRX11 | MAF temperature | IAT (pin A4) [help: wrx11_pinout] |
| WRX11USDM | IAT (pin C31) | free, expansion pin 4 [help: wrx11_pinout] |

- So on a V10 `An Temp 3` set as IAT reads the fuel sensor, or nothing [assumed: check at key-on on a cold car].
- **V10 and V11, e-throttle relay.** The page says `Ignition 8` for all three [help: subaru_v102_e-throttle]. That is
  right for V10 [help: subaru_v102_pinout]. On WRX11 and USDM the pinout has the relay on `Aux 13` and the **tacho**
  on `Ignition 8` [help: wrx11_pinout]. A WRX11 tune with the relay on `Ignition 8` leaves the throttle motor without
  power [assumed].

## 9. Toyota

- **AltezzaLink.** Internal MAP: the MAP page says `An Volt 3` [help: toyota_altezza_sxe10_map], the pinout says
  `An Volt 11`, and `An Volt 3` is `APS (Main)` there [help: toyota_altezza_sxe10_pinout]. Use AV11 [assumed].
  Test: key on, watch `An Volt 3` and `An Volt 11`, put vacuum or pressure on the sensor hose: the one that moves is MAP.
  Moving the pedal only shows which one is APS. The calibration does not depend on that conflict: `7 Bar` sticker on the bottom board =
  7 bar absolute, no sticker = 4 bar absolute; or change the calibration at atmospheric pressure until `MAP` fits
  [help: toyota_altezza_sxe10_map]. IAT is in the AFM, pin P16 of the pinout ("A16" on the IAT page)
  [help: toyota_altezza_sxe10_iat, toyota_altezza_sxe10_pinout]. `Aux 7` is the clutch in the throttle body and serves
  as relay output [help: toyota_altezza_sxe10_e-throttle, toyota_altezza_sxe10_pinout]; the general rule for such
  throttles is relay on the clutch output, or that output on test PWM at 250 Hz [help: e-throttle_first_time].
- **MR2Link V1.** Factory MAP 125 kPa (18 psi) boost [help: toyota_mr2_rev1_and_celica_st1_map]. IAT: the AFM sensor
  is unsuitable where it sits; its wire or header pin 45 (`An Temp 3`) can take a new one
  [help: toyota_mr2_rev1_and_celica_st1_iat]. E-throttle: three inputs on the expansion plug
  [help: toyota_mr2_rev1_celica_e-throttle], but one of them, `An Volt 4`, is also the AFM pin
  [help: toyota_mr2_rev1_celica_pinout], so the
  AFM must be disconnected.
- **MR2Link V2-3.** Factory MAP 180 kPa (26 psi) boost; `An Volt 3` on a Celica, `An Volt 4` on an MR2
  [help: toyota_mr2_rev2-3_celica_st205_map]. The shipped map is named for the ST205, so an MR2 needs the source
  changed [assumed: from the file name]. IAT: manifold sensor `An Temp 3` on some cars; the air box sensor
  (`An Temp 2`) is unsuitable, its plug can be reused [help: toyota_mr2_rev2-3_celica_st205_iat]. E-throttle
  [help: toyota_mr2_celica_e-throttle].
- **JZX90.** MAP jumper picks factory or internal, both on `An Volt 1` [help: jzx90_map]. IAT [help: jzx90_iat].
  E-throttle plug with four `An Volt` [help: jzx90_ethrottle].
- **JZX100.** Internal MAP `An Volt 11`; or the MAF plug with the +5V jumper, `An Volt 6` [help: jzx100_map_sensor].
  IAT through the MAF plug `An Temp 3` [help: jzx100_iat]. E-throttle plug, relay `Aux 15` [help: jzx100_e-throttle];
  the pinout does not list `Aux 15` [help: jzx100_pinout].
- **FZJ100Link.** Factory MAP `An Volt 6`, AFM wire `An Volt 4` [help: fzj100_map]. IAT: the factory ambient sensor
  wire `An Temp 4`, better with a new sensor [help: fzj100_iat]. `ECT` is `An Temp 3` [help: fzj100_pinout].
  E-throttle: rearrange pins to free Aux 1/2 or 3/4 [help: fzj100_e-throttle].
- **SupraLink.** Factory MAP, range not stated [help: toyota_supra_mk4_map]. IAT [help: toyota_supra_mk4_iat].
  E-throttle: `Aux 9` on the expansion plug, `Aux 10` on the purge pin of the main header (B74), dummy relay
  [help: toyota_supra_e-throttle, toyota_supra_pinout].
- **GT86/BRZ.** The factory MAP sensor must be replaced for boost, plug included if the new one differs
  [help: gt86_map]. IAT is in the MAF; with forced induction fit a sensor after the compressor, on the MAF temperature
  wires (`An Temp 2`) or `An Temp 4`, which needs its jumper on expansion, or uses the battery temperature wires with
  the jumper on the header side [help: gt86_iat]. E-throttle [help: gt86_e-throttle].

## 10. Flaws to look for

- `MAP` source does not match the table in section 2, especially `VLLink`, `AltezzaLink`, `MR2Link V2-3` and
  `GTTLink`.
- Boost or a MAP limit above the range of a factory sensor: V1-6 WRX, MR2 V1 and R34 GTT 125 kPa boost, V7-11 WRX 160
  kPa boost, ST205 180 kPa boost, RX-7 220 kPa absolute, Civic (95) 1.2 bar boost. The reading saturates, so fuel,
  boost control and the limit are blind above it.
- R34 GTT with `MAP` that never goes into vacuum: the factory sensor was not re-plumbed.
- IAT reading that follows ambient while boost rises: the AFM or air box sensor is still used on a boosted car.
- `E-Throttle Relay` set to `Ignition 8` on a WRX11, or unset on the dummy relay units.
- AFM or MAF still plugged in while its wire carries another sensor.
- Aux 1/2 or 3/4 used for an external throttle controller while the idle valve, boost solenoid or CE lamp function is
  still assigned.

## 11. Not documented

- Range of the factory sensors of `CivicLink (98)`, S2000, DC5, `EVOLink (IV-VIII)`, `EVOLink (IX)`, Mini, Supra,
  FZJ100, JZX90 and GT86.
- Temperature sensor types of the factory IAT and ECT sensors per vehicle: see the basemap or
  [sensors.md](sensors.md).
- Relay output for the V5-6 e-throttle plug.
