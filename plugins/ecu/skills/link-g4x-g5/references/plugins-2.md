# Link G4X and G5: plug-in ECUs for Subaru and Toyota, board settings and fitting

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (section numbers continue from [plugins.md](plugins.md)):

- 9. Subaru
- 10. Toyota

The index of all plug-ins, the compatibility checks and the rules for every plug-in (4 or 7 bar MAP sensor, injectors
and ballast, spark edge, case work) are in [plugins.md](plugins.md) sections 1 to 3. MAP, IAT and throttle inputs:
[plugins-setup-2.md](plugins-setup-2.md). Basemap choice for WRX11 and GT86/BRZ: [plugins-setup.md](plugins-setup.md).
Known issues: [plugin-issues.md](plugin-issues.md).

## 9. Subaru

V1-9 and V10: ECU under the steel plate below the passenger carpet; for a permanent USB cable cut a slot in the lid
beside the header [help: fitting_a_subaru_ecu, fitting_a_sub_v10_ecu].

### WRXLink (1-2)
- No switches listed. WRX RA: the fifth injector is on pin 25; take the wire out or unplug that injector, or it stays
  open [help: subaru_v1-2_pinout].

### WRXLink (3-4) and WRXLink (5-6)
- **Trigger DIP switches**: some cars have the crank and cam sensors wired the other way round; the switches swap
  them over [help: subaru_v3-4_ecu_bss, subaru_v5-6_ecu_bss, subaru_v3-4_pinout]
  [img: wrx6_triggersignalpolarity.png]. Switch by switch:

| V3-4 name | V5-6 name | SW1 | SW2 | SW3 | SW4 |
| --- | --- | --- | --- | --- | --- |
| Option 1 | `Immob.` | ON | OFF | OFF | ON |
| Option 2 | `No Immob.` | OFF | ON | ON | OFF |

- V5-6: which one applies usually follows whether the car had a factory immobiliser [help: subaru_v5-6_ecu_bss].
- V3-4: no rule by model, cars with a factory immobiliser may be the reverse. Wrong setting: engine does not run or
  runs very rough, unstable RPM, trigger errors counting up [help: subaru_v3-4_ecu_bss].

### WRXLink (7-9)
- **Jumper block, only two legal patterns:** `STi` = J1 and J2 fitted, J3 and J4 off; `WRX` = J3 and J4 fitted, J1 and
  J2 off. The labels can be wrong for the market of the car: wrong position means the ECU does not power up, and an
  STI that powers up in the WRX position is fine [help: subaru_v7-9_ecu_bss] [img: wrx9_triggersignaloptions.png]. The
  jumpers select the function of A-2 and A-6 (main relay control, A/C request) and of A-5 and A-14 (ignition
  switch) [help: subaru_v7-9_pinout_2].

### WRXLink (04) and WRXLink (07)
- **Year jumpers on the PCB, set before fitting** (unplug, take off one end plate, slide the board out)
  [help: subaru_v10_ecu_bss]
  - 4 pins in a square, two jumpers: 2004 = both vertical, 2005-2006 = both horizontal [img: wrx_jumpers2.png].
  - 3 pins in a row: `2006` = right two pins, `2007` = left two pins as the label is read [img: wrx_jumpers1.png].
  - The square block should be on the (04) board and the row on the (07) board, because the pinouts split 04 / 05-06
    and 06 / 07 the same way [assumed: from subaru_v102_pinout]. The year pairs swap main relay control, A/C
    request, ignition switch, speed input and pump speed pins [help: subaru_v102_pinout].
- (04) board too large for the case: snap off the two mounting ears and the strip on the marked lines
  [help: fitting_a_sub_v10_ecu] [img: subaruv10breakpoint.png].

### WRXLink (11) and WRX11USDM
- WRX11: 2007-2014 WRX and STI (GR, GV, GH, GE; JDM, AUDM, SADM, Euro), 2008-2010 USDM, 2015-2021 STI VA (JDM, AUDM,
  SADM, Euro), turbo EJ20 or EJ25. WRX11USDM: 2011-2014 STI GR/GV and 2015-2021 STI VA sold in the USA or Canada,
  manual only; FA20 not supported [help: subaru_v11_compat].
- Works: DCCD, SI-Drive, MFD with trip computer and gear, ABS and stability control, hill start assist, brake pressure
  and wheel speeds on CAN, CE lamp free for shift light or knock. Does not: secondary air pump, security lamp may stay
  on. A/C request and the CAN-driven CE lamp are reported not working on some 2013-2014 cars
  [help: subaru_v11_compat, wrx11_issues].
- **Four 2-way jumpers** move `An Volt 4` (left TGV), `An Volt 5` (right TGV), `An Volt 7` (rear O2) and `An Volt 8`
  (MAF) from the main header to the expansion plug [help: wrx11_bss, wrx11_pinout].
- Location: 2007-2014 under the passenger carpet plate, 2015+ behind the glovebox. Cut an 18 x 9 mm hole in the back
  wall of the case, 51 mm from the side and 9 mm up, for the USB plug; plug in USB after the lid is on, tie the cable.
  Expansion and CAN cables leave through the front cover beside the header [help: wrx11_fitting]
  [img: hmfile_hash_662b2719.png, hmfile_hash_5edc04cd.png].

## 10. Toyota

Location: Celica, JZX90, JZX100 centre under the dash; MR2 in the boot on the firewall; Supra under the passenger foot
panel. The case centre bar may need cutting out. The Supra header bolt spins after the thread ends, that is normal
[help: fitting_a_toyota_ecu].

### AltezzaLink
- ECU in the engine bay, left side. File three exits in the case edge (USB, expansion, MAP hose). Six lid screws go
  back; the centre screw on the edge opposite the header stays out [help: fitting_a_toyota_altezza_sxe10]
  [img: hmfile_hash_5899f44d.png].

### MR2Link V1
- **Ignition expansion plug** for wasted or direct spark: pins 1-4 = `Ignition 1`-`4`, wire side view 1 2 over 3 4
  [help: toyota_mr2_rev1_and_celica_st1_ignition] [img: hmfile_hash_b2d6f0b2.png].

### MR2Link V2-3
- No board switches. MR2 and Celica use different MAP inputs, see [plugins-setup-2.md](plugins-setup-2.md).

### JZX90
- **MAP jumper:** internal or factory sensor to `An Volt 1`; diagram on the PCB [help: jzx90_jumper].
- **Sequential injection** needs new wires: `Injector 4`, `5`, `6` are only on the expansion plug. Run each to its
  cylinder, set injection mode sequential, store, prove each with the injector test [help: jzx90_loom_modifcations].

### JZX100
- **`GND/+5V` jumper:** default ground. In the +5V position the MAF `EVG` pin (17) becomes a 5 V supply, so a MAP
  sensor can use the MAF plug: `EVG` supply, `E2` ground, `VG` signal on `An Volt 6`; an IAT sensor uses `THA`
  (`An Temp 3`) and `E2` [help: jzx100_board_switches] [img: jzx100jumper.png]. Which end is which follows the label
  order, left ground, right +5V [assumed: measure `EVG`].
- Two MAF pin orders exist. Resistance about 2.21 to 2.69 kOhm at 20 degC between pins 1 and 2 = early, between 4 and
  5 = late [help: jzx100_pinout].
- Boost solenoid without new wires: remove the ABV and use its wires, `Aux Inj 7` [help: jzx100_loom_modifications].
  Direct spark: spare ignition outputs on the expansion plug and unused header pins [help: jzx100_ign_upgrade].

### FZJ100Link
- **Six jumpers together:** `OEM 3 Plug` = all on the left two pins, `OEM 4 Plug` = all on the right two pins; count
  the plugs of the ECU that came out [help: toyotalandcruiser_ecu_bss] [img: hmfile_hash_28c6ce14.png,
  hmfile_hash_633dc439.png].

### SupraLink
- No board switches.

### Toyota GT86/Subaru BRZ (G5)
- **Three input jumpers**, independent, main header or expansion plug: `An Volt 6` (battery current sensor),
  `An Volt 11` (narrowband O2), `An Temp 4` (battery temperature) [help: gt86_jumper].
- **Four injector jumpers** on `Injector 1`-`4`: converted signal for the factory DI driver box, or straight output
  for port injectors after an engine swap. Positions printed on the board. In both cases PCLink stays on `Standard`,
  the board does the inversion and pull-up [help: gt86_jumper, gt86_pinout, gt86_known_issues].
- Board revision (`241-0001-04` or `-05` on the bottom board) decides basemap and wiring, see
  [plugins-setup.md](plugins-setup.md).
- Fitting: glovebox out; push-button cars also need `MAIN ECU ASSY` out (two screws); two nuts, slotted bracket, ECU
  leaves downwards. Move the factory bracket to the Link ECU. Expansion loom first, then plugs, USB-C with its
  retention screw [help: fitting_a_gt86].
