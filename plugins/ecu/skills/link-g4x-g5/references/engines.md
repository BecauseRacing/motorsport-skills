# Link G4X and G5: engine setup pages, makes A to L, and sample tunes
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents
- 1. How to read and use the blocks
- 2. Audi
- 3. BMW
- 4. Buick
- 5. Chevrolet
- 6. Chrysler
- 7. Daihatsu
- 8. Dodge
- 9. Ferrari
- 10. Ford
- 11. Holden
- 12. Honda
- 13. Lotus
- 14. Sample tune files shipped with PCLink

Makes N to Z: [engines-n-z.md](engines-n-z.md). Mazda, Mitsubishi, VANOS and trigger wiring per engine, 360 opto
sensor, firmware changes per mode: [engines-2.md](engines-2.md). Settings explained: [trigger.md](trigger.md),
[vvt.md](vvt.md), [ignition.md](ignition.md).

## 1. How to read and use the blocks
- The marker in a block heading covers every line of the block that has no marker of its own. Setting names and
  option texts are as the page spells them.
- The help calls these values a general guide that the installer must confirm for the application
  [help: engine_specific_information]. The pages do not say whether G4X or G5 was used.
- Defaults left out of the blocks: `Engine Type` is `4 Stroke`, `Spark Edge` is `Falling (Dwell Edge = Rising)`,
  trigger filtering is `Level 1 (Low)`. A block states only a different value; "Blank" lists fields that the page
  shows without a value.
- `T1`, `T2` = Trigger 1, Trigger 2. "arming" = `Trigger Arming Threshold` in volts at 500, 1000, 2000, 3000,
  4000, 5000, 6000 and 7000+ rpm. Reluctor inputs only [help: trigger_setup]. "delay" = `Ignition Delay`,
  "to be set" = the page leaves it to the installer.
- "VVT: mode" is called `Cam Control System` on these pages and `Cam Control Mode` in the settings help
  [help: vvt_settings]; taken as one setting [assumed]. The Hz value is the solenoid PWM frequency.
- Spellings differ between pages. `Multi-tooth`, `Multi-tooth / Missing`, `Cam Pulse 1x` and `Crank Pulse 1x` are
  the names in the settings help [help: trigger_setup]; `MultiTooth / Missing`, `Multi Tooth` and the sync modes
  `Cam` and `Crank` in the blocks are taken as the same options [assumed].
- Ignition options in the settings help are `Distributor`, `Twin Distributor`, `Wasted-spark`, `Direct Spark`,
  `Rotary - Leading Wasted` [help: ignitionsetup]; `Distributed` and `Wasted Leading` in the blocks are taken as
  `Distributor` and `Rotary - Leading Wasted` [assumed].

Order of work after choosing a block:

1. Changing `Trigger Mode` resets **all** trigger settings to preset values, so set the mode first, then type,
   pull-up, edge, filtering and arming, then check `Trigger Offset` [help: trigger_setup].
2. Most blocks give no `Trigger Offset`. A given one is only a start value. Set it with a timing light in
   `Triggers > Calibrate > Set Base Timing`: adjust the offset until the light shows the
   `Lock Ignition Timing To` value. A larger number advances ignition **and** injection
   [help: trigger_calibration_full].
3. A light cannot show an error of 360 degrees in wasted spark [assumed]. If the spark falls while the valves are
   open, add or subtract 360 [help: trigger_calibration_full].
4. Check again at 2000 to 4000 rpm; cranking readings are inaccurate [help: trigger_calibration].
5. Set `Ignition Delay` from 0 upwards until timing no longer retards with rpm; 40 to 80 us is typical
   [help: trigger_calibration_full].
6. Arming voltage: half the amplitude of the lowest tooth at each rpm, from a scope
   [help: setting_trigger_arming_voltage]. The values in the blocks depend on sensor gap and wheel [assumed].
7. VVT needs the offset and all sensor polarities right first [help: vvt_settings]. When the cam sensor also gives
   sync it goes to Trigger 2 and that cam's sensor input is set to `Trig 2` [help: generic_vvt_wiring].
8. Turn trigger pull-ups off when a factory ECU shares the sensor [help: trigger_setup].

Ignition modes by cylinder count [help: engine_configuration]: `Direct Spark` on 6 cylinders is offered on every
model except Atom and Monsoon; on 8 cylinders only on Storm, Xtreme, Voodoo Neo 6, Voodoo Pro and Pro V2; on 10
and 12 only on Voodoo Pro and Pro V2. A block that says `Direct Spark` does not mean the ECU in hand can do it.

## 2. Audi
### Audi 135 tooth [help: audi135]
- 5 cyl, firing `1-2-4-5-3`, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Crank, `Tooth Count` 135, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 1, 2, 3, 3, 3, 3, 3.
- T2: `Optical/Hall`, pull-up On, edge `Falling`, `Sync Mode` `Crank Pulse 1x`.
- Blank: `Ignition Mode`.
- `Crank Pulse 1x` gives 360 degree sync only: group fuel, distributed or wasted spark on a 4 stroke
  [help: trigger_setup].
- 135 does not divide evenly into 360, which the general rule for `Tooth Count` requires [help: trigger_setup].
  The two pages disagree; compare timing between cylinders with a light.
### Audi 4.2L V8 VVT [help: audi_4_2l_v8_vvt]
- 8 cyl, firing `1-5-4-8-6-3-7-2`, `Direct Spark`.
- `Trigger Mode`: `Audi 4.2L V8 VVT`.
- T1: `Reluctor`.
- T2: `Optical/Hall`, edge `Falling`.
- Blank: `Spark Edge`, `Ignition Delay`, `Trigger 1 Arming Threshold`, `Trigger 2 Pull-up`.
### Audi TT 8N 1.8T [help: audi_tt_8n_1_8t_engine_info]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, `Spark Edge` `Falling`, delay 60 us.
- `Trigger Mode`: `MultiTooth / Missing`; `Multi-Tooth Posn` Crank, `Tooth Count` 60, `Missing Teeth` 2,
  `Number of Gaps` 1, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2: `Optical/Hall`, pull-up ON, edge `Rising`, `Sync Mode` `Cam Level`.
- Calibrate: `Trigger Offset` 279 degrees, `Ref Timing` 0.0 degrees.

## 3. BMW
### BMW E30 M3 [help: bmwm3]
- 4 cyl, firing `1-3-4-2`, `Distributed`, delay to be set.
- `Trigger Mode`: `BMW M3 (116 Crank)`.
- T1 and T2: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
- Page subject: E30 M3 with 116 teeth on the crank wheel.
### BMW M50TUB25 [help: bmw_m50tub25]
- 6 cyl, firing `1-5-3-6-2-4`, `Direct Spark`, `Spark Edge` `Falling`, delay 115 us.
- `Trigger Mode`: `MultiTooth / Missing`; `Multi-Tooth Posn` Crank, `Tooth Count` 60, `Missing Teeth` 2,
  `Number of Gaps` 1, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 1.2, 1.6, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2: `Optical/Hall`, pull-up ON, edge `Rising`, `Sync Mode` `Cam Level`.
- Calibrate: `Trigger Offset` -328 degrees, `Ref Timing` 0.0 degrees.
### BMW M52 [help: bmw_m52]
- 6 cyl, firing `1-5-3-6-2-4`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `BMW M52`.
- T1: `Optical/Hall`, edge `Falling`.
- T2 (wired to Exhaust Bank 1 Cam Position Sensor): `Optical/Hall`, edge `All`.
- Blank: `Trigger 1 Pull-up`, `Trigger 2 Pull-up`.
### BMW Mini Cooper S R53 [help: bmw_mini_cooper_s_r53_engine_info]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, `Spark Edge` `Falling`, delay 0 us.
- `Trigger Mode`: `MultiTooth / Missing`; `Multi-Tooth Posn` Crank, `Tooth Count` 60, `Missing Teeth` 2,
  `Number of Gaps` 1, `Sync Tooth` 1.
- T1: `Optical/Hall`, pull-up ON, edge `Falling`.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`, `Sync Mode` `Cam Level`.
- Calibrate: `Trigger Offset` 94 degrees, `Ref Timing` 0.0 degrees.
- A 0 us delay is outside the typical 40 to 80 us [help: trigger_calibration_full]; check for retard with rpm.
### BMW S50B30Euro (Single Vanos) [help: bmws50b30euro]
- 6 cyl, firing `1-5-3-6-2-4`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `MultiTooth / Missing`.
- T1 and T2: `Reluctor`, arming 0.5, 1.2, 1.6, 2.0, 2.5, 3.0, 3.5, 3.5.
- VVT: mode blank; Bank 1 inlet cam sensor: pull-up Off, edge `Falling`.
- Blank: `Frequency`.
- Mode given without tooth data. VANOS solenoid wiring and diode removal: [engines-2.md](engines-2.md), section
  3.
### BMW S52 [help: bmws52]
- 6 cyl, firing `1-5-3-6-2-4`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `BMW S52`.
- T1: `Reluctor`, arming 1, 3, 5, 8, 8, 8, 8, 8.
- T2 (wired to Exhaust Bank 1 Cam Position Sensor): `Reluctor`, arming 0.5, 2, 5, 8, 8, 8, 8, 8.
- VVT: mode `BMW Dual Vanos S52`; 50 Hz; Bank 1 inlet cam sensor: pull-up Off, edge `Falling`.
- Mode improved in G4X 6.27.6 / G5 7.4.6 [help: ecu_firmware_version_information]. VANOS solenoid wiring and
  diode removal: [engines-2.md](engines-2.md), section 3.
### BMW S54 [help: bmws54]
- 6 cyl, firing `1-5-3-6-2-4`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `BMW S54`.
- T1: `Reluctor`, arming 1, 3, 5, 7, 7, 7, 7, 7.
- T2 (wired to Bank 1 Exhaust Cam Position Sensor): `Optical/Hall`, pull-up On, edge `Falling`.
- VVT: mode `BMW S54 Dual Vanos`; 50 Hz; Bank 1 inlet cam sensor: pull-up ON, edge `Falling`.
- Mode improved in G4X 6.27.6 / G5 7.4.6 [help: ecu_firmware_version_information]. VANOS solenoid wiring and
  diode removal: [engines-2.md](engines-2.md), section 3.
### BMW S62 [help: bmws62]
- 8 cyl, firing `1-5-4-8-6-3-7-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `BMW S62`.
- T1: `Reluctor`, arming 0.5, 1.5, 2.0, 2.0, 2.0, 2.0, 2.0, 2.0.
- T2 (wired to Bank 1 Exhaust Cam Position Sensor): `Optical/Hall`, pull-up On, edge `Rising`.
- VVT: mode `User Defined`; `Valve Type` `Dual Solenoid`; 100 Hz; Bank 1 inlet cam sensor: pull-up ON, edge
  `Falling`; Bank 2 inlet cam sensor: pull-up ON, edge `Falling`; Bank 2 exhaust cam sensor: pull-up ON, edge
  `Rising`.
- The mode exists only from G4X 6.31.2 / G5 7.8.2 [help: ecu_firmware_version_information].
- The factory VANOS has diodes like other BMW VANOS. The test vehicle kept them: a Link Razor PDM drove the
  solenoids with high side PWM, commanded by the ECU over CAN.
- `User Defined` with dual solenoids contradicts the User Defined page, which allows one solenoid per cam only
  [help: user_defined_vvt_mode].
### BMW S65B40 (M3 V8) [help: nissanvq35_2]
- 8 cyl, firing `1-5-4-8-7-2-6-3`, `Direct Spark`.
- `Trigger Mode`: `BMW S85 V10`.
- T1: `Reluctor`, arming 1, 3, 5, 8, 8, 8, 8, 8.
- T2 (wired to Bank 1 Exhaust Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `BMW S85 V10`; 250Hz; cam sensors: pull-up On, edge `Falling`.
- The page types the firing order as `1-5-4-8-7--2-6-3`. The V8 uses the V10 mode for trigger and cams; there is
  no S65 option on the page.
### BMW S85 V10 [help: bmw_s85_v10]
- 10 cyl, firing `1-6-5-10-2-7-3-8-4-9`, page: must run in `Wasted Spark`, delay to be set.
- `Trigger Mode`: `BMW S85 V10`.
- T1: `Reluctor`.
- T2 (wired to Bank 1 Exhaust Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `BMW S85 V10`; 250Hz; cam sensors: pull-up On, edge `Falling`.
- Blank: `Spark Edge`, `Trigger 1 Arming Threshold`.
- With 10 cylinders `Direct Spark` is offered only on Voodoo Pro and Pro V2, `Wasted Spark` on every model
  except Atom and Monsoon [help: engine_configuration].
- Two e-throttle bodies, one coil per cylinder, four VANOS solenoids for the whole system.

## 4. Buick
### Buick 3.8L [help: buick3800]
- 6 cyl, firing `1-6-5-4-3-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Buick 3.8L`.
- T1: `Optical/Hall`, pull-up On, edge `Rising`.
- T2: `Optical/Hall`, pull-up On, edge `Falling`.

## 5. Chevrolet
### Chevrolet LT1 [help: chevlt1]
- 8 cyl, firing `1-8-4-3-6-5-7-2`, delay to be set.
- `Trigger Mode`: `Nissan 360 Opto Widest Slot`, with `ECCS Widest Slot` as an extra setting (the page gives no
  value).
- T1: `Optical/Hall`, pull-up On, edge `Rising`.
- T2: `Optical/Hall`, pull-up On, edge `All`.
- Blank: `Ignition Mode`.
- Find the slot value with a trigger scope while cranking: count T1 teeth inside the widest T2 gap, typically a
  multiple of 4 [help: specific_trigger_modes].

## 6. Chrysler
### Eagle Talon (Gen 1) [help: eagle_talon_gen_1_engine_info]
- The page only refers to the Mitsubishi Galant VR4 page, see that block in [engines-2.md](engines-2.md).
### PT Cruiser [help: pt_cruiser_engine_info]
- 4 cyl.
- `Trigger Mode`: `Chrysler PT Cruiser`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- Blank: `Firing Order`, `Ignition Mode`, `Spark Edge`, `Ignition Delay`.
- Both PT Cruiser modes came with G4X 6.18.8 [help: ecu_firmware_version_information].
### PT Cruiser 2.4 & Dodge Neon SRT4 [help: pt_cruiser_2_4_engine_info]
- 4 cyl, firing `1-3-4-2`.
- `Trigger Mode`: `Chrysler PT Cruiser 2.4`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- Blank: `Ignition Mode`, `Spark Edge`, `Ignition Delay`.

## 7. Daihatsu
### Copen JB-DET [help: copen_jb-det_engine_info]
- 4 cyl.
- `Trigger Mode`: `Daihatsu Copen JB-DET`.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2: `Reluctor`, arming 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5.
- Blank: `Firing Order`, `Ignition Mode`, `Spark Edge`, `Ignition Delay`.
- Mode added in G4X 6.16.27 [help: ecu_firmware_version_information].

## 8. Dodge
### Dodge Hemi 6.1L [help: dodge_hemi_6_1l]
- 8 cyl, firing `1-8-4-3-6-5-7-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Dodge Hemi 6.1L`.
- T1: `Optical/Hall`, pull-up ON, edge `Falling`.
- T2: `Optical/Hall`, pull-up ON, edge `Rising`.
- Blank: `Spark Edge`.
### Dodge Viper (Gen 2) [help: dodge_viper_gen_ii_]
- 10 cyl, firing `1-10-9-4-3-6-5-8-7-2` (needs `Custom TDC`), `Wasted Spark`.
- `Trigger Mode`: `Dodge Viper V10 Gen 2`.
- T1 (Crank): `Optical/Hall`, pull-up ON, edge `Falling`.
- T2: `Optical/Hall`, pull-up ON, edge `All`.
- Blank: `Spark Edge`, `Ignition Delay`.
- Wasted pairs: Ign 1 = cyl 1 & 6, Ign 2 = 10 & 5, Ign 3 = 9 & 8, Ign 4 = 4 & 7, Ign 5 = 3 & 2.
- The page requires Custom TDC but gives no `TDC Points Table` values. Entries go in firing order, 0 to 720
  degrees on a 4 stroke [help: engine_configuration].

## 9. Ferrari
### Ferrari F40 V8 [help: ferrari_f40_v8]
- 8 cyl.
- `Trigger Mode`: `Cosworth RS500`.
- T1 and T2: `Reluctor`.
- Blank: `Firing Order`, `Ignition Mode`, `Spark Edge`, `Ignition Delay`, `Trigger 1 Arming Threshold`,
  `Trigger 2 Arming Threshold`.
- The V8 uses the Cosworth mode; the page states nothing else.

## 10. Ford
### Cosworth RS500 [help: cosworthrs500]
- 4 cyl, firing `1-3-4-2`, `Distributed`, delay to be set.
- `Trigger Mode`: `Cosworth RS500`.
- T1 and T2: `Reluctor`, arming 0.5, 2, 3, 3.5, 4.5, 4.5, 4.5, 4.5.
### Ford BA XR6 Turbo [help: fordbaxr6]
- 6 cyl, firing `1-5-3-6-2-4`, `Wasted Spark`, delay 70 us.
- `Trigger Mode`: `Ford BA XR6 VTC`.
- T1: `Reluctor`, arming 0.2, 1.5, 3.0, 4.0, 5.0, 5.0, 5.0, 5.0.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Reluctor`, arming 0.2, 0.6, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
- VVT: mode `Ford BA XR6 VTC`; 300 Hz; Bank 1 exhaust cam sensor: pull-up Off, edge `Falling`.
- G4X 6.20.15 added Half Sync for Ford Barra engines [help: ecu_firmware_version_information].
### Ford Duratec Focus [help: fordduratec]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`.
- `Trigger Mode`: `Ford Duratec`.
- T1: `Reluctor`, arming 0.2, 1.5, 3.0, 4.0, 5.0, 5.0, 5.0, 5.0.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Reluctor`, arming 0.2, 1.5, 3.0, 4.0, 5.0, 5.0, 5.0, 5.0.
- VVT: mode `Ford Duratec VTC`; 300 Hz.
- Blank: `Ignition Delay`.
### Ford Modular V8 4.6L VVT [help: ford_modular_v8_4_6l_vvt]
- 8 cyl, firing `1-3-7-2-6-5-4-8`, `Direct Spark`.
- `Trigger Mode`: `Ford Modular V8 4.6L VVT`.
- T1: `Reluctor`.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Reluctor`.
- Blank: `Spark Edge`, `Ignition Delay`, `Trigger 1 Arming Threshold`, `Trigger 2 Arming Threshold`.
### Ford F150 Raptor 6.2L [help: ford_f150_raptor_6_2l]
- 8 cyl, firing `1-5-4-8-6-3-7-2`, `Direct Spark`.
- `Trigger Mode`: `Ford Coyote 5.0L V8 VVT`.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up OFF, edge `Falling`.
- VVT: mode `Ford Raptor 6.2 V8`; 250 Hz; Bank 1 exhaust cam sensor: pull-up ON, edge `Falling`.
- Blank: `Ignition Delay`.
- This page puts the first arming cell at 0 rpm; it is 500 rpm since G4X 6.17.8
  [help: ecu_firmware_version_information].
### Ford TFI [help: fordtfi]
- cylinders engine dependent, firing order engine dependent, `Distributed`, `Spark Edge` `Rising` with the
  Motorcraft module on the distributor, `Falling` with everything else, delay to be set.
- `Trigger Mode`: `Ford TFI`.
- T1: `Optical/Hall`, pull-up On, edge `All`.
- T2: `Optical/Hall`, pull-up On, edge `Falling`.
- T2 is not used. The settings above only hold its pin high through the pull-up.

## 11. Holden
### Holden LS1 3/12 [help: holden_ls1_312]
- 8 cyl, firing `1-8-7-2-6-5-4-3`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Chev LS1 3-12`.
- T1: `Optical/Hall`, pull-up ON, edge `All`.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.
### Holden LS1 5/10 [help: holden_ls1_510]
- 8 cyl, firing `1-8-7-2-6-5-4-3`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Chev LS1 5-10`.
- T1: `Optical/Hall`, pull-up ON, edge `All`.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.
### Holden LS2 [help: holden_ls2]
- 8 cyl, firing `1-8-7-2-6-5-4-3`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Chev LS2 / LS7`; some vehicles need `Chev LS2 / LS7 (90 Offset)` because the cam sync sits
  elsewhere.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `Falling`.
### Holden RB [help: holden_rb]
- The page only refers to Nissan RB, see `Nissan SR/CA/RB/VG/VH/FJ` in [engines-n-z.md](engines-n-z.md).
### Holden V6 Ecotech II [help: holdenecotec2]
- 6 cyl, firing `1-6-5-4-3-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Holden V6 Alloytec II VVTi`.
- T1: `Reluctor`, arming 0.8, 0.8, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Holden V6 VVTi`; 250 Hz; cam sensors: pull-up ON, edge `Falling`.
- Page subject: Commodore VN-VR.
- The heading says Ecotech, the mode and VVT names say Alloytec. Confirm the engine before using the VVT part
  [assumed: the page may mix two engines].
### Holden V6 Ecotech III [help: holdenecotec3]
- 6 cyl, firing `1-6-5-4-3-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Holden V6 Alloytec III VVTi`.
- T1: `Optical/Hall`, pull-up ON, edge `Falling`.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Holden V6 VVTi`; 250 Hz; cam sensors: pull-up ON, edge `Falling`.
- Page subject: Commodore VS-VY. Same name conflict as Ecotech II.
- The VR6 page has `Holden V6 Ecotec III VVT` [help: vr6], taken as the same option [assumed].

## 12. Honda
### Honda 15x JetSki [help: hondajetski]
- 4 cyl, firing `1-3-4-2` (not confirmed), `Direct Spark`, delay to be set.
- `Trigger Mode`: `Honda 15x JetSki`.
- T1 and T2: `Reluctor`, arming 0.5, 0, 2.5, 3, 3, 3, 3, 3.
- The 0 at 1000 rpm breaks the rising curve and is probably a typing error for 1.0
  [assumed: similar pages show 1 there]. Set it from a scope trace.
### Honda B16 / B18 [help: hondab16]
- 4 cyl, firing `1-3-4-2`, ignition mode depends on the vehicle, `Spark Edge` `Rising (Dwell Edge = Falling)`,
  delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Cam, `Tooth Count` 24, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Cam Pulse 1x`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- CivicLink (95) and (98) with the Honda ignitor also need `Spark Edge` `Rising`
  [help: honda_ignitor_ignition_mode_selection].
### Honda K20 VTC [help: hondak20]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Honda K20 VTC`.
- T1: `Optical/Hall`, pull-up ON, edge `Rising`.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Honda K20 VTC`; 300 Hz; Bank 1 inlet cam sensor: pull-up ON, edge `Rising`.
- Sensors on the wiring drawing: T1 crank, T2 exhaust cam, DI 1 inlet cam, all hall
  [img: hmfile_hash_d334ba46.png].
### Honda K24 VTC [help: hondak24]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Honda K20 VTC`.
- T1: `Optical/Hall`, pull-up ON, edge `Rising`.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Honda K20 VTC`; 300 Hz; Bank 1 inlet cam sensor: pull-up ON, edge `Rising`.
- Same values as the K20 page, including the mode names.
### Honda S2000 [help: honda_s2000_plugs]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, `Spark Edge` `Falling`, delay to be set.
- `Trigger Mode`: `Honda S2000`.
- T1 and T2: `Reluctor`, arming 0.5, 1.5, 2, 2.5, 3, 3, 3, 3.

## 13. Lotus
### Lotus Elise S160 (Rover K Engine) [help: lotus_elise_rover_engine]
- 4 cyl, firing `1-3-4-2`, `Distributor`, `Spark Edge` `Falling`, delay to be set.
- `Trigger Mode`: `Rover K Series 1L6`.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- No Trigger 2 on the page. Cam sensor support came in G4X 6.20.15, the `Sync Mode` choice (`None`,
  `Cam Pulse 1x`, `Cam Level`) in G4X 6.23.6
  [help: ecu_firmware_version_information, pclink_version_information].
### Lotus Esprit Turbo [help: lotus_esprit_turbo]
- 4 cyl, firing `1-3-4-2`, ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Lotus Esprit Turbo`.
- T1: `Reluctor`.
- Blank: `Spark Edge`, `Trigger 1 Arming Threshold`.

## 14. Sample tune files shipped with PCLink
The folder `Sample Maps` holds 67 tunes [pclink: Sample Maps]. The contents are binary, so only the names are
known; the plug-in and engine page given for a file, and engine codes not in its name, are read from the file
name and the plug-in list [assumed]. Plug-in names: [help: known_issues].
The help calls them starting settings, **not** recommended tuning values [help: base_configuration]. `.pclx` =
G4X, `.pcl5` = G5 [help: file_types]. In the first table every name ends in ` G4X Xtreme Plugin.pclx` unless the
full name is given. G4X plug-in on-board MAP sensors changed from 4 bar to 7 bar
[help: manifold_absolute_pressure_sen]; "7Bar" marks a file calibrated for the newer one, and a 4 bar board
needs the other calibration [assumed].

| File name (start) | Plug-in | Engine page |
| --- | --- | --- |
| `Audi TT 7Bar` | TTLink | Audi TT 8N 1.8T |
| `BMW E36 7Bar` | BMWLink | M50TUB25 |
| `BMW Mini R53` | MiniLink | Mini Cooper S R53 |
| `Holden VL 7Bar ... not tuned` (RB30) | VLLink | Nissan RB |
| `Honda Civic 92-95 ... not tuned`, `Honda Civic 96-99 ... not tuned` | CivicLink (95), CivicLink (98) | B16 / B18 |
| `Honda Integra Type R (DC5)`, `Honda S2000 AP1` | DC5, S2000 AP1 | K20 VTC, S2000 |
| `Mazda MX5 1.6 7Bar`, `Mazda MX5 1.8 7Bar` | MX5Link | MX5 |
| `Mazda MX5 NB1 1.8`; full name `Mazda MX5 NB2 1.8 G4X Xtreme Plugin JDM.pclx` | MX5 NB1, MX5 NB2 | MX5 OBD2, MX5 VVTi |
| `Mazda RX7 S6`, `Mazda RX7 S7-8` | RX7Link (S6), RX7Link (S7-8) | 13B S6+S7+S8 |
| `Mitsubishi EVO 1-3 7Bar`, `Mitsubishi EVO 4-6 7Bar PCB V1.5+` | EVOLink (I-III), (IV-VIII) | Evolution I to VI |
| `Mitsubishi EVO 7-8 7Bar PCB V1.5+`, `Mitsubishi EVO 9 7Bar PCB V1.6+` | EVOLink (IV-VIII), (IX) | Evolution VII to IX |
| `Mitsubishi VR4 7Bar` | VR4Link | Galant VR4 |
| `Nissan 300ZX 7Bar` | 300ZLink | Nissan VG |
| `Nissan 350Z Auto trans twin VVT 7Bar`, `Nissan 350Z Manual trans quad VVT 7Bar` | 350ZLink | VQ35DE |
| `Nissan R32-R33 GTS 7Bar`, `Nissan R32-R34 GTR 7Bar PCB V1.8+`, `Nissan R34 GTT` | GTRLink, GTTLink | Nissan RB |
| `Nissan S13-14 7Bar`, `Nissan S14-15 7Bar` | S13Link, S15Link | Nissan SR/CA |
| `Subaru WRX V1-2`, `V3-4`, `V5-6`, `V7`, `V8`, `V9`, `V10` | WRXLink (1-2) to (7-9), (04)/(07) | WRX by version |
| `Toyota Celica ST185 ... not tuned`, `Toyota Celica ST205` | MR2Link V1, MR2Link V2-3 | 3S-GTE |
| `Toyota JZX90 7 Bar`; full name `Toyota JZX100 7Bar Plugin.pclx` | JZX90, JZX100 | 1JZ-GTE |
| `Toyota Supra IV`; full `Toyota Altezza SXE10 7Bar G4X plugin Modelled fuel.pclx` | SupraLink, AltezzaLink | 2JZ-GTE, 3S-GE BEAMS |

| Full file name | For |
| --- | --- |
| `Subaru WRX V11 2007-2014 Key start.pclx`, `... Push button start.pclx`, `Subaru WRX STI V12 2015+ VAB Key start.pclx`, `... Push button start.pclx` | WRXLink (11). All assume 4 AVCS cams; without exhaust AVCS set the exhaust `Cam Sensor Input` to OFF and `PWM Output` to None [help: wrx11_baseconfig] |
| `FZJ100 plug-in modelled.pclx`, `FZJ100 plug-in traditional.pclx` | FZJ100Link, 1FZ-FE, manual only [help: fzj100compatibility] |
| `GT86-BRZ-FRS Key Start` or `Push Start`, each ` pre 2017 PCB 04.pcl5`, ` pre 2017 PCB 05.pcl5`, ` 2017+ PCB 05.pcl5` | G5 GT86/BRZ plug-in, six files; manual and automatic [help: gt86_baseconfig] |
| `Nissan Patrol Y61 Gen 2 Plug-in.pcl5` | G5 Y61 Gen2 (2017+), TB48 [help: tb48_pnp_compatability] |
| `GM LSx Gen3 Cable throttle Xtreme base map.pclx`, `GM LSx Gen3 DBW ...`, `GM LSx Gen4 Cable throttle ...`, `GM LSx Gen4 DBW ...` | Wire-in Xtreme on LS engines |
| `Atom 1UZ sample map.pclx`, `Monsoon Honda K20. Modeled fuel. CLL. Launch. Sample map.pclx` | Wire-in Atom on a 1UZ, Monsoon on a K20 |
| `Ford Ecoboost 2.0 R9DA Voodoo + Link DI4 driver.pcl5` | G5 Voodoo, direct injection through the Link DI4 driver |
| `Fury default map.pclx`, `Storm sample map.pclx`, `Xtreme default map.pclx`, `Voodoo Neo 4 default map.pcl5`, `Voodoo Neo 6 ...`, `Voodoo Pro ...`, `Voodoo Pro V2 ...` | Default maps per wire-in model |

- GT86, 2017+ car on a PCB 04 board (loads a pre 2017 sample): `Trigger 1 Type` must be changed to
  `Optical/Hall` with the pull-up ON for the hall crank sensor. The same page lists DI fuel pressure changes.
  PCB 05 boards use the `2017+` samples [help: gt86_known_issues, gt86_baseconfig].
- Sample offsets were changed in PCLink releases: ST185 and ST205 by 360 degrees in 6.19.105, all Nissan 360 opto
  maps in 7.1.21 [help: pclink_version_information]. A tune built on an older sample keeps its old offset
  [assumed].
