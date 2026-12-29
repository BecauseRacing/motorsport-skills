# Link G4X and G5: plug-in ECUs, vehicles, board settings and fitting

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (start with section 1, then read only the section of the vehicle; sections 9 Subaru and 10 Toyota are in
[plugins-2.md](plugins-2.md)):

- 1. Index of all plug-in ECUs
- 2. Which ECU fits: checks before the box is opened
- 3. Rules that hold for every plug-in
- 4. Audi, BMW, Mini, Holden, Polaris
- 5. Honda
- 6. Mazda
- 7. Mitsubishi
- 8. Nissan
- 11. Flaws to look for
- 12. Not documented

Per vehicle this file holds: compatibility, switches and jumpers, injectors and ballast, ignition hardware, loom
changes, ECU location and fitting. MAP, IAT and throttle inputs are in [plugins-setup-2.md](plugins-setup-2.md), the
common start procedure in [plugins-setup.md](plugins-setup.md), known issues and help contradictions in
[plugin-issues.md](plugin-issues.md), pins in [plugin-pinouts.md](plugin-pinouts.md), vehicle CAN in
[can-vehicle.md](can-vehicle.md).

## 1. Index of all plug-in ECUs

All names are those of the installation manual [help: pinout, known_issues]. "Sec" is the section: 4 to 8 below, 9 and
10 in [plugins-2.md](plugins-2.md). The basemap column lists files of the PCLink folder `Sample Maps` without the
common tail `G4X Xtreme Plugin.pclx` [pclink: Sample Maps]. The vehicle column is taken from the pages cited in the
section of that vehicle, from the pinout titles and from the basemap names; year ranges and the R32-R33 GTR rest on
basemap names.

| Product name | Vehicles and engines | Gen | Sec | Basemap name starts with |
| --- | --- | --- | --- | --- |
| `TTLink` | Audi TT (1.8T) | G4X | 4 | `Audi TT 7Bar` |
| `BMWLink` | BMW E36, M50TUB25 | G4X | 4 | `BMW E36 7Bar` |
| `MiniLink` | BMW Mini Cooper S R53 | G4X | 4 | `BMW Mini R53` |
| `VLLink` | Holden Commodore VL, RB30 | G4X | 4 | `Holden VL 7Bar` (`not tuned`) |
| `Polaris RZR XP900` | Polaris RZR XP 900 | G4X | 4 | none shipped |
| `CivicLink (95)` | Honda Civic 92-95 (some Integra pins) | G4X | 5 | `Honda Civic 92-95` (`not tuned`) |
| `CivicLink (98)` | Honda Civic 96-99 | G4X | 5 | `Honda Civic 96-99` (`not tuned`) |
| `DC5 Honda Integra Type R` | Integra DC5, K20 (manual also titled Civic Gen 7) | G4X | 5 | `Honda Integra Type R (DC5)` |
| `Honda S2000 AP1` | S2000 AP1 | G4X | 5 | `Honda S2000 AP1` |
| `MX5Link` | MX5/Miata NA 1.6 and 1.8, Mazda GTX | G4X | 6 | `Mazda MX5 1.6 7Bar`, `Mazda MX5 1.8 7Bar` |
| `MX5 NB1` | MX5 NB1 1.8 | G4X | 6 | `Mazda MX5 NB1 1.8` |
| `MX5 NB2` | MX5 NB2 1.8, turbo Mazdaspeed | G4X | 6 | `Mazda MX5 NB2 1.8 ... JDM` |
| `RX7Link (S6)` | RX-7 series 6 | G4X | 6 | `Mazda RX7 S6` |
| `RX7Link (S7-8)` | RX-7 series 7 and 8 | G4X | 6 | `Mazda RX7 S7-8` |
| `VR4Link` | Galant VR4 | G4X | 7 | `Mitsubishi VR4 7Bar` |
| `EVOLink (I-III)` | Lancer Evo 1-3 | G4X | 7 | `Mitsubishi EVO 1-3 7Bar` |
| `EVOLink (IV-VIII)` | Lancer Evo 4-8 | G4X | 7 | `... EVO 4-6 7Bar PCB V1.5+`, `... EVO 7-8 7Bar PCB V1.5+` |
| `EVOLink (IX)` | Lancer Evo 9, late JDM Evo 8 | G4X | 7 | `Mitsubishi EVO 9 7Bar PCB V1.6+` |
| `300ZLink` | 300ZX Z32 | G4X | 8 | `Nissan 300ZX 7Bar` |
| `350ZLink` | 350Z Z33, Skyline V35, Infiniti G35 | G4X | 8 | `Nissan 350Z Auto trans twin VVT 7Bar`, `Nissan 350Z Manual trans quad VVT 7Bar` |
| `GTRLink` | Skyline R32-R33 GTS, R32-R34 GTR | G4X | 8 | `Nissan R32-R33 GTS 7Bar`, `Nissan R32-R34 GTR 7Bar PCB V1.8+` |
| `GTTLink` | Skyline R34 GTS/GTT, 2WD only | G4X | 8 | `Nissan R34 GTT` |
| `S13Link` | Silvia S13-S14 long header, CA18DET, SR20DET | G4X | 8 | `Nissan S13-14 7Bar` |
| `S15Link` | Silvia S14-S15, S13, N14 short header, SR20DET | G4X | 8 | `Nissan S14-15 7Bar` |
| `Nissan Y61 Gen2 (2017+) TB48` | Patrol Y61 2017+, TB48 | **G5** | 8 | `Nissan Patrol Y61 Gen 2 Plug-in.pcl5` |
| `WRXLink (1-2)` | Impreza WRX V1-2 | G4X | 9 | `Subaru WRX V1-2` |
| `WRXLink (3-4)` | Impreza WRX V3-4 | G4X | 9 | `Subaru WRX V3-4` |
| `WRXLink (5-6)` | Impreza WRX V5-6 | G4X | 9 | `Subaru WRX V5-6` |
| `WRXLink (7-9)` | Impreza WRX/STI V7, V8, V9 | G4X | 9 | `Subaru WRX V7`, `V8`, `V9` |
| `WRXLink (04)` | WRX V10 2.5, 2004-2006 | G4X | 9 | `Subaru WRX V10` |
| `WRXLink (07)` | WRX V10 2.5, 2007 and some 2006 | G4X | 9 | `Subaru WRX V10` |
| `WRXLink (11)` = WRX11 | WRX/STI 2007-2014, STI 2015-2021, EJ, non-USDM pinout | G4X | 9 | `Subaru WRX V11 2007-2014 Key start.pclx` or `... Push button start.pclx`, `Subaru WRX STI V12 2015+ VAB ...` |
| WRX11USDM | US and Canada STI 2011-2021, EJ | G4X | 9 | same files as WRX11 |
| `AltezzaLink` | Altezza SXE10, 3S-GE | G4X | 10 | `Toyota Altezza SXE10 7Bar G4X plugin Modelled fuel.pclx` |
| `MR2Link V1` | MR2 Rev1, Celica ST185 (not RC) | G4X | 10 | `Toyota Celica ST185` (`not tuned`) |
| `MR2Link V2-3` | MR2 Rev2-3, Celica ST205, ST185RC | G4X | 10 | `Toyota Celica ST205` |
| `JZX90` | JZX90, 1JZ-GTE; pin compatible JZZ30 Soarer | G4X | 10 | `Toyota JZX90 7 Bar` |
| `JZX100` | JZX100, 1JZ-GTE VVT-i | G4X | 10 | `Toyota JZX100 7Bar Plugin.pclx` |
| `FZJ100Link` | Land Cruiser FZJ100, 1FZ-FE, manual | G4X | 10 | `FZJ100 plug-in modelled.pclx`, `FZJ100 plug-in traditional.pclx` |
| `SupraLink` | Supra Mk4, 2JZ **non** VVT-i | G4X | 10 | `Toyota Supra IV` |
| `Toyota GT86/Subaru BRZ` | GT86, BRZ, FR-S, FA20 | **G5** | 10 | six files `GT86-BRZ-FRS ...pcl5`, see [plugins-setup.md](plugins-setup.md) |

- Manual titles narrow three rows: DC5 "Civic Gen 7 and Integra Type R" [pdf: hc20x p1], Altezza 3SGE
  [pdf: taltx p1], Supra "2JZ (non VVT)" [pdf: ts2jzx p1]. The `GTRLink` manual title names R34 GTR and R32-R33
  GTS [pdf: ngtrx p1].
- The help uses "G5 Core plug-in ECUs" as a separate hardware class and names the GT86/BRZ plug-in apart from it, next
  to the G4X plug-ins, for output drives, PWM and stepper pins [help: output_limitations, auxiliary_outputs]. The TB48
  has `Aux 11`/`Aux 12` and a `Lambda 1` controller [help: tb48_pnp_pinout], which fits the "Core" class
  [assumed]. A G5 fact about "Core" ECUs does not apply to the GT86/BRZ unit.
- `MX5 NB2` basemap is named JDM only. `GTRLink` and `EVOLink` (IV-VIII, IX) maps carry a board revision in the name
  (`PCB V1.5+`, `V1.6+`, `V1.8+`): read the revision on the bottom board before loading. What to change on an older
  board is not in the help. (`V10` in the WRX map name is the car generation, not a board revision.)

## 2. Which ECU fits: checks before the box is opened

Same connector does not mean same pinout: the help names cases where similar models share the plug but not the pins
[help: compatibility_check].

| Case | Test | Result |
| --- | --- | --- |
| WRX V10 2.5 | Wires at ECU plug pins A1, A2, A3 (loom side) | Wires present: 2004-2006 version. No wires: 2007 version. Some 2006 cars need the 2007 ECU [help: subaru_v10_compat] |
| WRX V11 / STI | Wires in plug B134 positions 1, 2, 3 | Wires present: WRX11USDM. None: WRX11 [help: subaru_v11_compat] |
| Celica ST185 | ST185RC (Carlos Sainz) has another pinout | Use `MR2Link V2-3`, compare the loom with both pinouts [help: toyotast185compatibility] |
| FZJ100 | Manual gearbox only; OEM ECU with 3 or 4 plugs | Both fit; on 4-plug cars the plug without a mate stays disconnected, jumpers per [plugins-2.md](plugins-2.md) [help: fzj100compatibility] |
| 350Z family | VQ35DE, 2 or 4 cams with VVT, manual or auto | HR engine not supported [help: nissan_350z_compatibility] |
| Patrol Y61 | 2017+ (Gen 2) TB48 only | Earlier cars do not fit [help: tb48_pnp_compatability] |
| Late JDM Evo 8 | Runs on `EVOLink (IX)`, not (IV-VIII) | Check the spray relay pin, section 7 [help: mitsubishi_lancer_evolution_ix_loom] |
| R34 GTT, Stagea with 4WD | `GTTLink` has no 4WD support | Help names the blue plug loom with the GTR plug-in as the common fix [help: nissan_r34_gts_known_issues] |
| JZZ30 Soarer 1JZ-GTE | `JZX90` is pin compatible | Board does not fit the Soarer ECU case [help: jzx90_issues] |

## 3. Rules that hold for every plug-in

- **Internal MAP sensor.** G4X plug-ins with an on-board sensor changed from 4 bar to 7 bar absolute. 7 bar boards
  have a sticker on the bottom board that says 7 Bar, 4 bar boards have none. Electrical test: hose off, compare `MAP`
  with `BAP` for the selected calibration [help: manifold_absolute_pressure_sen, audi_tt_map_sensor]. Basemaps with
  `7Bar` in the name were added in PCLink 6.19.65 [help: pclink_version_information].
- **Injectors.** `VLLink` runs its factory 3 Ohm injectors directly. The help says most plug-ins drive high
  impedance only (more than 6 Ohm) [help: bmw_ecus_inj, holden_vl_inj, low_impedance_injectors], so without a
  statement to the contrary treat any other unit that way. Ballast to add: below 2 Ohm 2R2, 2 to 6 Ohm 4R7, above 6 Ohm none; 50 W parts; at most 2 low impedance
  injectors per drive, below 2 Ohm only one [help: low_impedance_injectors].

| Factory state | Plug-ins | On an injector change |
| --- | --- | --- |
| High impedance, no ballast | `BMWLink`, all Mazda, `350ZLink`, TB48, WRX V1-11, `AltezzaLink` | Low impedance needs a ballast pack [help: bmw_ecus_inj, mazda_ecus_inj, nissan_350z_inj_imped, nissan_tb48_injimpedance, subaru_v1-2_inj, talt_ecus_inj] |
| Low impedance with factory ballast | All Mitsubishi, `300ZLink`, `MR2Link V1`, `MR2Link V2-3`, `GTTLink`, GTR cars on `GTRLink`, GTiR on `S15Link`, some cars on `S13Link` | Keep the ballast with low impedance [help: mitsubishi_ecus_inj, nissan_300zx_inj, st185_inj_imp, nissan_r34_gts_ecu_inj, nissan_gtsgtr_ecu_inj, nissan_short_header_ecu_inj, nissan_srca_long_header_ecu_inj]. High impedance: remove the ballast (stated for `MR2Link V2-3`) [help: st205_inj_imp] |
| Low impedance 3 Ohm, peak and hold in the ECU | `VLLink` | 2 to 3 Ohm runs direct; high impedance needs no hardware change [help: holden_vl_inj] |
| Not stated in the injector section | TT, Mini, Honda, Polaris, JZX90, JZX100, FZJ100, Supra, GT86/BRZ | Measure the injector; GT86 output type is set by jumpers, [plugins-2.md](plugins-2.md) |

- **Internal igniters** exist only in `BMWLink`, `MiniLink` (`IGN 1`, `IGN 2`) and `Polaris RZR XP 900` (`IGN 1`,
  `IGN 2`); limit 10 A per channel, which bounds the dwell table [help: internal_ignitor,
  bmw_m50tub25_internal_ignitor, bmw_mini_cooper_s_r53_internal_ignitor, polaris_rzr_xp_900_internal_ig].
- **Spark edge.** Igniter polarity is right by default on all plug-ins except the two Civic ones
  [help: ignitor_polarity, honda_ignitors].
- **Board handling.** Earthed wrist strap (supplied), hold the board by the plastic header
  [help: ecu_handling_procedures]. Key OFF before the plug comes off; Mini: wait 10 minutes after key OFF
  [help: fitting_a_bmw_mini_ecu].
- **Case work.** Most units are a bare board that goes in the factory case: `TTLink`, `MiniLink`, `Polaris`,
  TB48 and GT86/BRZ come as complete units (`350ZLink` is a board in a Link lid on the factory base plate) [assumed: read from the fitting steps, the help has no list].
  Cable slots cut in the lid must be deburred [help: fitting_a_honda_ecu].
- **MAP hose** for an internal sensor: own port after the throttle, never shared with a boost gauge or blow-off valve;
  a tee in the fuel pressure regulator line is accepted [help: manifold_absolute_pressure_sen, fitting_a_bmw_ecu].
- After fitting do not crank: first do [plugins-setup.md](plugins-setup.md).

## 4. Audi, BMW, Mini, Holden, Polaris

### TTLink (Audi TT)
- ECU sits in the cavity under the windscreen below the black plastic panel, held by a sprung clip at the end of the
  case; complete unit swap [help: fitting_an_audi_tt_ecu] [img: dsc01237.jpg]. No board switches listed. Expansion
  pins are in the main header [help: audi_tt_map_sensor].

### BMWLink (E36 M50TUB25)
- ECU is behind a black panel in the engine bay firewall. The board goes on the factory bottom plate; remove the
  plastic centre clip; drill two holes in the lid (MAP hose, tuning cable) [help: fitting_a_bmw_ecu].
- **Coils are wired straight to the ECU** (internal igniters, 10 A). To run external igniters or coils with built-in
  igniter: per channel cut the coil wire from the output, feed the igniter input from it, add a 470 Ohm pull-up
  between ECU +5V and the output, set `ECU Settings > Ignition > Ignition Setup > Ignition Main > Spark
  Edge` to `Rising`. The edge is global, so all six channels must be converted together; 470 Ohm is a guide value, the
  igniter decides [help: bmw_m50tub25_internal_ignitor] [img: hmfile_hash_43ae58cd.png].

### MiniLink (Mini Cooper S R53)
- ECU in a black box in the engine bay, complete unit [help: fitting_a_bmw_mini_ecu]. Expansion cable: early cases
  have a drill mark; on later ones drill 10 mm, 37 mm in from the header end and 12 mm down from the edge, with the
  case off the ECU [help: bmw_mini_cooper_s_r53_pinout] [img: hmfile_hash_09bd633d.png].
- **Direct spark upgrade** (board V1.1 and later): pin 3 = `Ignition 1`, pin 4 = `Ignition 2`, both with igniter,
  drive plain coils direct; pin 1 = `Ignition 3`, pin 2 = `Ignition 4`, no igniter, need an external igniter or the
  ECU output is destroyed. All four coils without built-in igniter. Then `Ignition Mode` = `Direct Spark`, store,
  prove each coil with `Ignition Test` [help: bmw_mini_multicoil].

### VLLink (Holden VL RB30)
- ECU on the left A pillar behind the kick panel. Screw the Link heat sink to the case with two factory component
  screws. The fitting page recommends the internal MAP sensor below 1.5 bar boost [help: fitting_a_holden_ecu]; the
  sensor itself reads 3.0 or 6.0 bar boost [help: holden_vl_rb30_map].
- **Throttle:** manual RB30ET cars have a throttle switch, not a TPS. Fit the TPS of the automatic, use its flying
  lead plug, not the switch plug, and take the missing ground from the air flow meter plug pin 1 (black)
  [help: holden_vl_rb30].
- **Ignition upgrade:** `Ignition 1-6` are on the second expansion connector for wasted or direct spark on the latest
  board [help: holden_vl_ignition].

### Polaris RZR XP900
- ECU behind the left seat. The loom connector must be turned from its factory position to fit; connect the internal
  MAP hose [help: fitting_a_polaris_rzr_ecu].
- Internal igniter on `IGN 1` and `IGN 2` only, 10 A [help: polaris_rzr_xp_900_internal_ig]. `Injector 3` and
  `Injector 4` on the expansion connector can run staged injection [help: polaris_rzr_xp_900_staged_inj].

## 5. Honda

### CivicLink (95) and CivicLink (98)
- **Unplug the distributor (coil) before the ECU goes in and leave it off until `Spark Edge` is `Rising` and stored.**
  Honda igniters have the opposite polarity; the wrong edge can damage coil or igniter, because the coil stays charged
  between sparks [assumed for the reason] [help: honda_ignitors, honda_ignitor_ignition_mode_selection,
  fitting_a_honda_ecu]. The ECU should ship set right.
- ECU on the left A pillar about 20 cm above the floor; the centre bar of the case may have to be cut out
  [help: fitting_a_honda_ecu].
- Four ignition outputs are on the main header: `Ignition 1` on the distributor pin, 2-4 on factory-unused pins, for a
  multi-coil change [help: honda_civic_ignition].

### DC5 Honda Integra Type R
- **MAP jumper:** connects either the factory MAP sensor (pin A19) or the on-board sensor to `An Volt 1`; the PCB
  shows the positions. The basemap calibration is for the factory sensor, so moving the jumper needs a calibration
  change too [help: k20dc5_jumper].
- Fuel pump jumper: only on boards V1.8 and later, see [plugin-issues.md](plugin-issues.md)
  [help: k20dc5_known_issues].
- ECU in the passenger foot well under the heater box; two small bolts on the case side clamp components and must be
  loosened [help: k20dc5_fitting].
- `Injector 5` to `8` are on the main header, so sequential staged injection needs only loom work
  [help: k20dc5_staged].

### Honda S2000 AP1
- **Fuel pump jumper** (3 pins, bridge the centre to one end): USDM end sends `Aux 1` to pin A15, JDM end to pin A16;
  the square pad is the JDM end [help: s2000ap1_jumper] [img: jumper.png]. Wrong end: the pump output reaches an
  unused pin and the pump does not run [assumed].
- ECU on the left of the left foot well. Some cases need part of a mounting boss cut away to clear an expansion plug
  [help: s2000ap1_fitting].

## 6. Mazda

Fitting for all: bare board into the factory case; MX5 under the passenger carpet (RHD) or behind the pedals (LHD)
[help: fitting_an_mx5_ecu]; RX-7 on the left A pillar about 20 cm up [help: fitting_a_mazda_ecu].

### MX5Link (NA 1.6, 1.8, GTX)
- **Jumper marked `MX5 180...`** (2 pins): fit it for 1.8 cars (4-pin coil packs with built-in igniter); remove it or
  park it on one pin for 1.6 cars (separate igniter) [help: mx5_board_switch_settings]
  [img: hmfile_hash_7a61bac5.png].
- **Fuel pump, 1.6:** no ECU control from factory. The `Circuit Opening Relay` is fired by the starter signal (violet
  wire at 12 V), then by the flap switch in the AFM (light green wire to ground). With the AFM removed the pump stops
  after cranking. Recommended: wire a spare Aux to the light green wire (at the relay, AFM plug, or diagnostic `F/P`
  pin) and set it as fuel pump output [help: na_mx5_fuel_pump_control]. The other route bridges `BLK` and `LT GRN` in
  the AFM plug, which bypasses the switch permanently [help: maxda_piston_engines] [img: hmfile_hash_e672e975.png].
  The relay is near the steering column, yellow plug.
- **TPS, manual 1.6:** idle and full-throttle switches only. Acceleration enrichment, idle control and motorsport
  functions need an analog TPS [help: maxda_piston_engines]. Rewire at the ECU plug
  [help: mazda_miatamx5gt-x_tpswiring]

| Wire | From pin | To pin | Result |
| --- | --- | --- | --- |
| Red | 46 (1N) | 7 (2M) | TPS signal on `An Volt 1` |
| Black/light green | 12 and 25 (2C, 2D) | stays | Signal ground |
| Light green/white, MAF not used | 21 (2L) | 8 (2K), after light green/red is taken out of 8 | +5V to the TPS |
| Light green/white, MAF or its +5V used | 21 (2L) | spliced to the wire of pin 8 (2K) | +5V shared |

- **Mazda GTX:** four injectors in group fire. `Injection Mode` = `Multi-Point Group`, active drives `INJ1-2`, store,
  cycle the key [help: maxda_piston_engines].
- Direct ignition: `Ignition 3` and `4` are on the main header [help: mx5_ignupgrade]. Note pin 48
  (`Ignition 3 (Aux)`) is the A/C relay in the pinout [help: mazda_miatamx5gt-x_pinout].

### MX5 NB1
- **MAF jumper** (2 pins, `An Volt 4`): bridged = pull-down for the factory MAF; off or on one pin for any other
  sensor [help: mx5nb1_bss].
- **Fuel pump jumper:** `Ignition 5 (Aux)` goes to pin 3P (Euro position) or 3N (JDM/USA position), never both;
  positions printed on the board [help: mx5nb1_bss, mx5nb1_pinout].
- Direct ignition: `Ignition 3` and `4` on an expansion connector [help: mx5_ignupgrade].

### MX5 NB2
- **MAF jumper** (2 pins, `An Volt 3`): same rule as NB1. **3-pin jumper:** changes the pinout for the turbo
  Mazdaspeed; the help does not name the positions [help: mx5nb2_bss].
- `Aux 1` (VVT, or wastegate on Mazdaspeed) drives high side by extra hardware [help: mx5nb2_pinout]. Direct ignition
  as NB1.

### RX7Link (S6) and RX7Link (S7-8)
- Both can drive the factory metering oil pump (stepper on `Aux 5`-`8`). It must be configured and calibrated before
  the first start, or the rotor seals run without oil [help: mazda_rx-7_ecus, metering_oil_pump_wiring]. The S7-8
  basemap has pump table values since PCLink 6.16.64 [help: pclink_version_information].
- Trailing coils are crossed against the wire-in convention, see [plugin-issues.md](plugin-issues.md).

## 7. Mitsubishi

Factory ECU on the left A pillar about 30 cm up. The header plate is held by four plastic lugs and the board may be
partly glued: pry with four small screwdrivers [help: fitting_a_vr4_and_evo_i-iii, fitting_an_evo_iv-viii,
fitting_an_evo_ix]. All cars: low impedance injectors with factory ballast, keep it [help: mitsubishi_ecus_inj].

### VR4Link and EVOLink (I-III)
- No board switches listed. Fit as above [help: fitting_a_vr4_and_evo_i-iii].

### EVOLink (IV-VIII)
- **Intercooler spray jumper** (3 pins): `EVO8` = upper two pins, `EVO4-7` = lower two pins, as the label is read
  [help: mitsubishi_evo_4-8_bss] [img: hmfile_hash_a267cc9a.png]. It moves `Aux 2` between pin 55 (Evo 4-7) and pin 57
  (Evo 8) [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle].
- **Catalytic converter jumper** (2 pins, pin 40): pin 40 is the cat light or signal ground depending on model. Remove
  the jumper if the cat lamp stops working [help: mitsubishi_evo_4-8_bss]. The pinout says jumper to ground for Evo 8
  [help: mitsubishi_evolution_iv_-_viii_pinout_ethrottle].
- Short factory case: score and snap off the PCB extension, fit the aluminium end plate so that cables leave on the
  left of the header [help: fitting_an_evo_iv-viii].

### EVOLink (IX)
- **MAP jumper** (3-way): connects the factory or the internal sensor to `An Volt 1`; positions not described
  [help: mitsubishi_evo_ix_map].
- **Late JDM Evo 8:** the spray relay is often on another pin. Default is pin 56; if the relay does not answer there,
  join loom pin 35 to ECU pin 56 [help: mitsubishi_lancer_evolution_ix_loom].
- Supplied aluminium end plate, cables out on the left [help: fitting_an_evo_ix].

## 8. Nissan

`GTRLink`, `GTTLink`, `S13Link`, `S15Link`, `300ZLink`: ECU on the left A pillar behind the kick panel. The header
bolt pulls the plug in, but the plug often bends in the middle and leaves poor contact: press its sides in while
tightening. The fitting page recommends the internal MAP sensor below 3.0 bar boost [help: fitting_a_nissan_ecu]
(`GTTLink` has none listed [help: nissan_r34_gts_map]).

### GTRLink
- **Trigger DIP switches** [help: nissan_gtsgtr_ecu_bss] [img: gtrtriggersignaloptions.png]:

| Cars | SW1 | SW2 | SW3 | SW4 |
| --- | --- | --- | --- | --- |
| R34 GTR | ON | OFF | OFF | ON |
| Other models | OFF | ON | ON | OFF |

- **`TPS Out` jumper** (boards V1.2 and later; feeds the auto gearbox and 4WD controllers): factory manual car =
  `1:1` = jumper off; factory automatic = `2:3` = jumper fitted [help: nissan_gtsgtr_ecu_bss]
  [img: hmfile_hash_16264617.png].
- GTR fuel pump speed uses two Aux outputs (`FP Speed 1`, `FP Speed 2`) [help: nissan_gtsgtr_ecu_bss,
  nissan_gtsgtr_e-throttle].
- **GTRLink in a JDM 300ZX** (before `300ZLink` existed) [help: nissan_300zx]: splice the wire of pin 19 to pin 6
  (both fans on `Inj8`); move the power steering wire from pin 34 to 19 (`DI 1`); move pin 35 to pin 104 (fuel pump
  speed, `Aux 2`); cut any wire at pin 8 (R34 ECCS control); trigger switches to `Other Models`; power the fuel pump
  relay coil from the ignition relay; enter firing order 1,5,3,6,2,4 although the engine fires 1-2-3-4-5-6, because
  the ignition channels sit on other pins. Cross-reference the two orders for every individual cylinder trim.

### GTTLink
- No board switches. 2WD only, traction control and 4WD systems are not run, see [plugin-issues.md](plugin-issues.md).

### S13Link
- **Ignition jumper J1** (3 pins): `S13` = right two pins = CA18DET; `S14` = left two pins = SR20DET. Wrong: no or
  wrong spark on cylinders 3 and 4 [help: nissan_srca_long_header_ecu_bss] [img: s13_ignitionsignaljumpers.png].
- `Ignition Mode` = `Distributed` or `Direct Spark` must be chosen for the engine
  [help: nissan_srca_ignition_mode_selection].

### S15Link
- **Trigger DIP switches** [help: nissan_short_header_ecu_bss] [img: s15_triggersignaloptions.png]:

| Cars | SW1 | SW2 | SW3 | SW4 |
| --- | --- | --- | --- | --- |
| JDM, NZ | OFF | ON | OFF | ON |
| ADM | ON | OFF | ON | OFF |

- **Year jumper block:** 1991-1993 SR20DET = six jumpers vertical, the two pins marked with dots stay open; 1994-2002
  = seven jumpers horizontal, no pin open [img: s15_triggerjumpers.png]. Coil-on-plug cars prove it at the loom:
  cylinder 2, 3, 4 coils on pins 3, 5, 25 = 1994-2002; on pins 2, 8, 9 = 1991-1993
  [help: nissan_short_header_ecu_bss].
- **J8 `AFM/Temp Pullup`:** fitted = 1 kOhm pull-up on `An Volt 4`, so a temperature sensor can use the AFM signal
  wire (pin 16); set `An Volt 4` to `IAT-Ext Pull-up` [help: nissan_short_header_ecu_bss,
  nissan_sr_short_header_pinout] [img: nissanshortheaderj8.png]. Off for an AFM or MAP signal [assumed: the pull-up
  loads a voltage signal].
- `Ignition Mode` as for `S13Link` [help: nissan_srca_ignition_mode_selection].

### 300ZLink
- No board switches listed. Fits as the other long and short header Nissans.

### 350ZLink
- Behind the passenger side dash panel, header down, three 10 mm bolts, lever plug. Move the factory base plate to
  the Link lid (board already in it) with the four supplied cap screws. Hose from the ECU `MAP` port to the manifold port
  under the front engine cover [help: fitting_a_nissan_350z_ecu] [img: hmfile_hash_2c9c29b7.png].

### Nissan Y61 Gen2 (2017+) TB48 (G5)
- Complete unit, tunnel side of the driver foot well, three plugs, three nuts, USB-C under a rubber flap that must be
  open before mounting. The basemap uses the internal MAP sensor, so the hose is mandatory for that map
  [help: tb48_pnp_fitting]. Hose: off with the engine cover (4 nuts), tee in the small manifold hose, through the
  firewall boot, into the ECU fitting [help: tb48_map] [img: hmfile_hash_d09c41c6.jpeg].

## 11. Flaws to look for

- `AN`/Aux functions of the wrong basemap variant: compare the vehicle, starter type, board revision and number of VVT
  cams with the file name in section 1.
- Civic running with `Spark Edge` = `Falling`.
- `Ignition Mode` left at `Distributed` on a coil-on-plug `S13Link` or `S15Link`.
- `EVOLink (IX)`, `DC5` or `JZX90`: MAP jumper and MAP calibration that do not belong together. `MAP` and `BAP` differ
  at key-on.
- `MX5 NB1`/`NB2`: MAF removed, input reused for a sensor, but the pull-down jumper still fitted: the sensor reads low
  [assumed].
- Staged or low impedance injectors on a plug-in without ballast.
- `BMWLink` converted to external igniters on some channels only: the edge setting is common to all.
- V3-6 WRX, `S15Link`, `GTRLink`: rising trigger error count or no sync after fitting points at the DIP switches
  first.

## 12. Not documented

- Jumper positions in words for `EVOLink (IX)` MAP, `DC5` MAP, `JZX90` MAP, `MX5 NB2` 3-pin and GT86 blocks: the help
  refers to the PCB print. Ask the tuner for a photo.
- Bottom board revision lists: the help names revisions only where something changed (collected in
  [plugin-issues.md](plugin-issues.md)).
- No fitting page for `FZJ100Link`, no compatibility page for most products: engine and year ranges in section 1 then
  rest on basemap and pinout titles.
- Civic and VL basemaps are marked `not tuned` in the file name; how far the others are tuned is not said beyond "not
  recommended tuning values" [help: base_configuration].
