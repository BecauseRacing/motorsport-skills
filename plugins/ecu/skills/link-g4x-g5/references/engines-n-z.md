# Link G4X and G5: engine setup pages, makes N to Z
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents
- 1. How to read and use the blocks
- 2. Nissan
- 3. Polaris
- 4. Porsche
- 5. Renault
- 6. Subaru
- 7. Suzuki
- 8. Toyota
- 9. Volkswagen
- 10. Yamaha

Makes A to L: [engines.md](engines.md). Mazda, Mitsubishi, sample tune files, wiring per engine, firmware changes
per mode: [engines-2.md](engines-2.md).

## 1. How to read and use the blocks
- The marker in a block heading covers every line of the block that has no marker of its own. The values are a
  general guide that must be confirmed on the engine [help: engine_specific_information].
- Left out unless different: `Engine Type` `4 Stroke`, `Spark Edge` `Falling (Dwell Edge = Rising)`, trigger
  filtering `Level 1 (Low)`. "Blank" lists fields the page shows without a value.
- `T1`, `T2` = Trigger 1, Trigger 2. "arming" = volts at 500, 1000, 2000, 3000, 4000, 5000, 6000 and 7000+ rpm.
  "delay" = `Ignition Delay`; "to be set" = the page leaves it to the installer. "VVT: mode" = the cam control
  mode; Hz = solenoid PWM frequency.
- Sync mode `Cam` in a block is taken as the option `Cam Pulse 1x` [assumed]. More on spellings and on which ECU
  model offers which ignition mode: [engines.md](engines.md), section 1.
- Changing `Trigger Mode` resets all trigger settings, so set it first and check the rest after
  [help: trigger_setup].
- A `Trigger Offset` here is only a start value and most blocks have none. Set it with a timing light through
  `Set Base Timing`; if the spark falls while the valves are open, add or subtract 360
  [help: trigger_calibration_full]. Check again at 2000 to 4000 rpm [help: trigger_calibration].
- Arming voltages: replace with half the lowest tooth amplitude measured at each rpm
  [help: setting_trigger_arming_voltage].

## 2. Nissan
### Nissan Micra HR16DE [help: nissan_micra_hr16de]
- 4 cyl, firing `1-3-2-4`.
- `Trigger Mode`: `Nissan Micra HR16DE`.
- T1: `Optical/Hall`, pull-up ON, edge `Falling`.
- T2: `Hall`, pull-up ON, edge `Falling`.
- Blank: `Ignition Mode`, `Spark Edge`, `Ignition Delay`.
- Firing order 1-3-2-4 is unusual for an inline 4. Verify it on the engine
  [assumed: 1-3-4-2 is the common order].
### Nissan Sentra QR25DE [help: nissan_sentra_qr25de]
- 4 cyl, firing `1-3-2-4`.
- `Trigger Mode`: `Nissan Micra HR16DE`.
- T1: `Optical/Hall`, pull-up ON, edge `Falling`.
- T2: `Hall`, pull-up ON, edge `Falling`.
- Blank: `Ignition Mode`, `Spark Edge`, `Ignition Delay`.
- Page: same trigger pattern as the HR16DE. Same firing order doubt.
### Nissan SR/CA/RB/VG/VH/FJ [help: nissanrb]
- SR, CA, FJ 4 cyl `1-3-4-2`; RB 6 cyl `1-5-3-6-2-4`; VG 6 cyl `1-2-3-4-5-6`; VH 8 cyl `1-8-7-3-6-5-4-2`
  (unconfirmed). Ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Nissan 360 Opto`; distributor motors `Nissan 360 Opto with Distributor`.
- T1: `Optical/Hall`, pull-up ON, edge `Rising`.
- T2: `Optical/Hall`, pull-up ON, edge `All`.
- Knock filter, Bosch aftermarket sensor: SR20DET 6kHz; RB26DETT 6kHz or 7kHz Narrow Band Filter.
- Third variant `Nissan 360 Opto Widest Slot`, limits of the optical sensor and firmware fixes:
  [engines-2.md](engines-2.md), section 5.
### Nissan VK56 (Non VVT) [help: nissan_vk56_non_vvt]
- 8 cyl, firing `1-8-7-3-6-5-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Nissan VK56 (non-VVT)`.
- T1 and T2: `Optical/Hall`, pull-up Off, edge `Falling`.
- Blank: `Spark Edge`.
### Nissan VK56 (VVT) [help: nissan_vk56_vvt]
- 8 cyl, firing `1-8-7-3-6-5-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Nissan VK56 (VVT)`.
- T1 and T2: `Optical/Hall`, pull-up Off, edge `Falling`.
- VVT: `VVT Mode` `Holden V6 VVTi`.
- Blank: `Spark Edge`.
- The cam setting is labelled `VVT Mode` here and takes the Holden option.
### Nissan VQ30 [help: nissanvq30]
- 6 cyl, firing `1-2-3-4-5-6`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Nissan VQ30`.
- T1 and T2: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
### Nissan VQ35DE [help: nissanvq35]
- 6 cyl, firing `1-2-3-4-5-6`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Nissan VQ35`.
- T1: `Optical/Hall`, pull-up Off, edge `Falling`.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Nissan VQ35`; 250 Hz; cam sensors: pull-up ON, edge `Falling`.
- Both inlet cam sensors must be connected and set up or the mode does not work: one on Trigger 2, one on a DI.
- Triggers improved in G4X 6.20.15, which also made them work on the VR38
  [help: ecu_firmware_version_information].
### Nissan VQ35HR/VQ37 [help: nissanvq35hr]
- 6 cyl, firing `1-2-3-4-5-6`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Nissan VQ35HR/VQ37`.
- T1: `Optical/Hall`, pull-up Off, edge `Falling`.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Nissan VQ35`; 250 Hz; cam sensors: pull-up ON, edge `Falling`.
- The bank 2 inlet cam sensor must be connected and set up or the mode does not work.

## 3. Polaris
### Polaris RZR XP Turbo [help: polarisrzrxpturbo]
- 2 cyl, `Engine Type` `2 Stroke`, firing `1-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Polaris RZR XP Turbo`.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
- `Custom TDC` On, points 0 and 450. Wiring: Ign 1 = Mag, Ign 2 = PTO. T2 not used: ground the pin.
- The page combines `2 Stroke` with a TDC point of 450, but 2 stroke points run only 0 to 360
  [help: engine_configuration]. 0 and 450 fit a 4 stroke; confirm `Engine Type` in the tune.
- G4X 6.22.8 added an RZR XP trigger mode [help: ecu_firmware_version_information].

## 4. Porsche
### Porsche 944 [help: porsche944]
- 4 cyl, firing `1-3-4-2`, `Distributed`, delay to be set.
- `Trigger Mode`: `Porsche 944 (132 Crank)`.
- T1 and T2: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
- Blank: `Sync Mode`.
- Page subject: 132 teeth on the crank wheel.
### Porsche 996 [help: porsche_996]
- 6 cyl, firing `1-6-2-4-3-5`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Porsche 996`.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
- T2: `Optical/Hall`, edge `Rising`.
- Blank: `Trigger 2 Pull-up`.

## 5. Renault
### Renault Clio II RS [help: renaultclio2]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Renault Clio 2 RS`.
- T1: `Reluctor`, arming 0.8, 0.8, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- If it does not run correctly on this mode see the wheel modification below.
### Renault Clio III RS VVTi [help: renaultclio3]
- 4 cyl, firing `1-3-4-2`, `Wasted Spark`, delay to be set.
- `Trigger Mode`: `Renault Clio 3 RS VVT`.
- T1: `Reluctor`, arming 0.8, 0.8, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Renault Clio 3`; 250 Hz.
- First arming cell shown at 0 rpm; it is 500 rpm since G4X 6.17.8 [help: ecu_firmware_version_information].
- Renault pattern VVT fixed in G4X 6.20.33 [help: ecu_firmware_version_information].
### Renault Clio trigger wheel modification [help: renault_clio_trigger_wheel_mod]
- Some Clio engines do not run correctly on the Renault modes. Fix per the help: modify the wheel and run the
  multi-tooth missing mode as 60-2.
- The drawing cuts the one long tooth beside the gap down to the size of the others, which leaves a 60-2 wheel
  [img: renaultcliomodifiedtriggerwheel.png]. The new `Trigger Offset` is not given.

## 6. Subaru
### Subaru EJ20 Quad AVCS [help: subaruquadavcs]
- 4 cyl, firing `1-3-2-4`, `Direct Spark`, delay 115 us.
- `Trigger Mode`: `Subaru EJ20 Quad AVCS`.
- T1: `Reluctor`, arming 0.8, 0.8, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Subaru Quad AVCS`; 250 Hz; inlet cam sensors: pull-up ON, edge `Falling`; exhaust cam sensors:
  pull-up Off, edge `Falling`.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter.
### Subaru EZ30/36 [help: subaruez30]
- 6 cyl, firing `1-6-3-2-5-4`, `Direct Spark`, delay 115 us.
- `Trigger Mode`: `Subaru EZ30/36 AVCS`.
- T1: `Reluctor`.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, edge `Falling`.
- VVT: mode `Subaru AVCS EZ30/36`; 250 Hz; cam sensors: pull-up ON, edge `Falling`.
- Blank: `Trigger 1 Arming Threshold`.
- Page: use a `Trigger Offset` of 360 with this mode, as checked on an EZ30R.
### Subaru WRX/STi V1-V2, RS Legacy [help: subaruv1-2]
- 4 cyl, firing `1-3-2-4`, `Direct Spark`, delay to be set, approx 115 us.
- `Trigger Mode`: `Subaru V1-6`.
- T1 and T2: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 3.0, 3.5, 3.5, 3.5.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter.
### Subaru WRX/STi V3-V4 [help: subaruv3-4]
- 4 cyl, firing `1-3-2-4`, `Wasted Spark`, delay to be set, approx 115 us.
- `Trigger Mode`: `Subaru V1-6`.
- T1 and T2: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 3.0, 3.5, 3.5, 3.5.
- Differs from the V1-V2 page only in `Ignition Mode`.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter.
### Subaru WRX/STi V5-V6 [help: subaruv5-6]
- 4 cyl, firing `1-3-2-4`, `Wasted Spark`, delay to be set, approx 115 us.
- `Trigger Mode`: `Subaru V1-6`.
- T1 and T2: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 3.0, 3.5, 3.5, 3.5.
- Same as V3-V4. Both pages keep the V1-V2 model line in their introduction.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter.
### Subaru V7-V9, V10(JDM) [help: subaruv7-9]
- 4 cyl, firing `1-3-2-4`, `Direct Spark`, delay 100 us.
- `Trigger Mode`: `Subaru V7-10(JDM)`.
- T1 and T2: `Reluctor`, arming 0.5, 2.0, 2.5, 3.0, 3.0, 3.0, 3.0, 3.0.
- VVT: mode `Subaru AVCS EJ20`; 300 Hz; cam sensors: pull-up OFF, edge `Falling`.
- Built-in offset moved by 360 degrees in G4X 6.16.27; re-check on tunes from older firmware
  [help: ecu_firmware_version_information].
- PCLink 6.19.99 changed the default T2 type of this mode to reluctor [help: pclink_version_information].
- Fuel pump speed controller: wire a spare Auxiliary or Aux-Ign output (not Aux-Fuel) to its signal wire, set
  the output to FP Speed and select the Subaru V7-9 mode.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter. Knock filter, factory sensor: 13kHz Narrow
  Band Filter.
### Subaru WRX/STi V10 (EJ25 AVCS) [help: subaruv10]
- 4 cyl, firing `1-3-2-4`, `Direct Spark`, delay 115 us.
- `Trigger Mode`: `Subaru EJ25 AVCS`.
- T1: `Reluctor`, arming 0.8, 0.8, 1.5, 2.0, 2.5, 3.0, 3.5, 3.5.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Subaru AVCS EJ25`; 250 Hz; cam sensors: pull-up ON, edge `Falling`.
- Fuel pump speed controller: wire a spare Auxiliary or Aux-Ign output (not Aux-Fuel) to its signal wire, set
  the output to FP Speed and select the Subaru V7-9 mode. The page adds "Low->" at 20% and "Med->High" at 40%,
  taken as `Low -> Med Duty Cycle` 20 and `Med -> High Duty Cycle` 40 [assumed]; setting names
  [help: fuelpump].
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter. Knock filter, factory sensor: 13kHz Narrow
  Band Filter.

## 7. Suzuki
### Suzuki Alto K6A [help: suzuki_alto_k6a]
- 3 cyl, firing `1-3-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Suzuki K6A VVT`.
- T1: `Optical/Hall`, pull-up ON, edge `Falling`.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- Page: values still need to be tested and confirmed.
- PCLink 6.16.64 removed "vvt" from the option name because the mode serves both
  [help: pclink_version_information], so current PCLink may not spell it as this page does [assumed].
  Sync improved in G4X 6.24.370 / G5 7.1.370 [help: ecu_firmware_version_information].
### Suzuki Baleno [help: suzukibaleno]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Suzuki Baleno`.
- T1: `Reluctor`, arming 0.5, 1, 1.5, 2, 3, 3.5, 3.5, 3.5.
- T2: `Optical/Hall`, pull-up ON, edge `Rising`.
- G4X 6.22.8 added a separate Baleno G16 mode [help: ecu_firmware_version_information].
### Suzuki Hayabusa [help: suzuki_hayabusa]
- 4 cyl, firing `1-2-4-3`, `Direct Spark`, delay to be set (50us).
- `Trigger Mode`: `Multi-tooth / Missing`; `Multi-Tooth Posn` Crank, `Tooth Count` 24, `Missing Teeth` 1,
  `Number of Gaps` 1, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4.
- T2: `Reluctor`, `Sync Mode` `Cam`, arming 0.5, 1, 1.5, 2, 2.5, 3, 3.5, 4.
- Calibrate: `Trigger Offset` 256, `Ref Timing` 0.
### Suzuki Swift VTC [help: suzukiswift]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Suzuki Swift VTC`.
- T1: `Optical/Hall`, pull-up ON, edge `Falling`.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Suzuki Swift VTC`; 250 Hz.
### Suzuki Swift V2 VTC [help: suzuki_swift_v2_vtc]
- 4 cyl, firing `1-3-4-2`, delay to be set.
- `Trigger Mode`: `Suzuki Swift V2 VTC`.
- T1: `Optical/Hall`, edge `Falling`.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, edge `Falling`.
- Blank: `Ignition Mode`, `Trigger 1 Pull-up`, `Trigger 2 Pull-up`.
### Suzuki Swift ZC32S [help: suzuki_swift_zc32s_engine_info]
- 4 cyl.
- `Trigger Mode`: `Suzuki Swift ZC32S`.
- T1 and T2: `Optical/Hall`, pull-up ON, edge `Falling`.
- Blank: `Firing Order`, `Ignition Mode`, `Spark Edge`, `Ignition Delay`.
### Suzuki Vitara J20A [help: suzuki_j20a]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay 30 us.
- `Trigger Mode`: `Suzuki J20A`.
- T1: `Reluctor`, arming 0.5, 3.0, 5.0, 7.0, 7.0, 7.0, 7.0, 7.0.
- T2: `Optical/Hall`, pull-up ON, edge `Falling`.

## 8. Toyota
### Toyota 4A-GE 16V [help: toyota4age16v]
- 4 cyl, firing `1-3-4-2`, ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Cam, `Tooth Count` 24 (4 on some early models), `Sync Tooth`
  1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Cam Pulse 1x`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- Calibrate: `Trigger Offset` 5 (must check), `Ref Timing` 0.
### Toyota 4A-GE 20V [help: toyota4age20v]
- 4 cyl, firing `1-3-4-2`, ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Cam, `Tooth Count` 24, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Cam Pulse 1x`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
### Toyota 4A-GZE [help: toyota4agze]
- 4 cyl, firing `1-3-4-2`, ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Cam, `Tooth Count` 24.
- T1: `Reluctor`, `Sync Mode` `Cam Pulse 1x`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Cam`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- The page lists a sync mode twice: `Cam Pulse 1x` under Trigger 1 and `Cam` under Trigger 2. No
  `Sync Tooth` is listed.
### Toyota 2AZ-FE [help: toyota_2az-fe]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Toyota 2NZ VVTi`.
- T1: `Reluctor`, arming 0.3, 0.7, 1.9, 3.5, 4.0, 4.0, 4.0, 4.0.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Reluctor`, arming 0.3, 0.7, 1.9, 3.5, 4.0, 4.0, 4.0, 4.0.
- VVT: mode `Toyota 2NZ-FE`; 300 Hz.
- The option is spelled `Toyota 2NZ VVT` on three other pages
  [help: toyota2nzfe, toyota1zz_vvti, toyota_2zz-ge_vvti].
### Toyota 1GR-FE [help: toyota_1gr-fe]
- 6 cyl, firing `1-2-3-4-5-6`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Toyota 1GR-FE`.
- T1: `Reluctor`, arming 0.5, 1.5, 2.5, 3.0, 3.0, 3.0, 3.0, 3.0.
- T2: `Optical/Hall`, pull-up OFF (see the wiring line), edge `Falling`.
- VVT: mode `Toyota 1GR-FE`; 250 Hz; cam sensors: pull-up OFF (see the wiring line), edge `Falling`.
- Wiring: as the 2GR-FE, 2.2k external from +5V to signal, ECU pull-up off [help: toyota_2gr-fe_cam].
### Toyota 2GR-FE [help: toyota2gfe]
- 6 cyl, firing `1-2-3-4-5-6`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Toyota 2GR-FE`.
- T1: `Reluctor`, arming 0.5, 1.5, 2.5, 3.0, 3.0, 3.0, 3.0, 3.0.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up OFF (see the wiring line), edge
  `Falling`.
- VVT: mode `Toyota 2GR-FE`; 250 Hz; cam sensors: pull-up OFF (see the wiring line), edge `Falling`.
- Wiring: the cam sensor output is low and often needs an external 2.2k pull-up from +5V to the signal, with
  the ECU pull-up off [help: toyota_2gr-fe_cam].
### Toyota 1JZ-GTE non-VVTi [help: toyota1jz]
- 6 cyl, firing `1-5-3-6-2-4`, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Crank, `Tooth Count` 12, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Cam`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- Calibrate: `Trigger Offset` 355 (must check), `Ref Timing` 0.
- Blank: `Ignition Mode`.
### Toyota 1JZ-GTE VVTi [help: toyota1jzvvti]
- 6 cyl, firing `1-5-3-6-2-4`, delay to be set.
- `Trigger Mode`: `Toyota 1-JZ V VTi`.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Reluctor`.
- VVT: mode `Toyota 1JZ`; 250 Hz.
- Blank: `Ignition Mode`, `Trigger 2 Arming Threshold`.
### Toyota 2JZ-GTE [help: toyota2jz]
- 6 cyl, firing `1-5-3-6-2-4`, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Crank, `Tooth Count` 12, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0.
- T2: `Reluctor`, `Sync Mode` `Cam Pulse 1x`, arming 0.5, 1.0, 1.5, 2.0, 3.5, 2.5, 3.5, 4.0.
- Calibrate: `Trigger Offset` -6 degrees (must check), `Ref Timing` 0.
- Blank: `Ignition Mode`.
- T2 arming dips from 3.5 at 4000 to 2.5 at 5000 rpm; T1 has 2.5 then 3.0 there. Probably a typing error
  [assumed]. Those cells do not act at cranking speed: not a cause of a no start.
### Toyota 2NZ-FE VVTi [help: toyota2nzfe]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Toyota 2NZ VVT`.
- T1: `Reluctor`, arming 0.5, 1, 2.5, 3, 3, 3, 3, 3.
- T2 (wired to Bank 1 Inlet CAM): `Reluctor`, arming 0.5, 1, 2.5, 3, 3, 3, 3, 3.
- VVT: mode `Toyota 2NZ-FE`; 300 Hz.
### Toyota 3S-GE NON-BEAMS [help: toyota3sge_nonbeams]
- 4 cyl, firing `1-3-4-2`, ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Cam, `Tooth Count` 24, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Cam`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
### Toyota 3S-GE BEAMS [help: toyota3sge]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Toyota 3SGE VVTi`.
- T1: `Reluctor`, arming 1, 3, 5, 8, 8, 8, 8, 8.
- T2 (wired to Bank 1 Inlet CAM): `Reluctor`, arming 0.5, 3, 5, 8, 8, 8, 8, 8.
- VVT: mode `Toyota 3SGE`; 300 Hz; cam sensors: pull-up OFF, edge `Falling`.
### Toyota 3S-GTE [help: toyota3sgte]
- 4 cyl, firing `1-3-4-2`, ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Multi-tooth`; `Multi-Tooth Posn` Cam, `Tooth Count` 24, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- T2: `Reluctor`, `Sync Mode` `Cam`, arming 0.5, 2, 3, 3.5, 3.5, 3.5, 3.5, 3.5.
- Gen1 to Gen3 (manifold over the rocker cover): the centre two cylinders commonly run slightly lean; Individual
  Cylinder Fuel Trims are often used.
- Knock filter, Bosch aftermarket sensor: 6kHz Narrow Band Filter.
### Toyota 3UR-FE VVTi [help: toyota_3ur-fe_v_vti]
- 8 cyl, firing `1-8-7-3-6-5-4-2` (Not confirmed), ignition mode depends on the vehicle, delay to be set.
- `Trigger Mode`: `Toyota 3UR-FE VVTi`.
- T1 and T2: `Hall`, pull-up ON, edge `Falling`.
- VVT: mode `Toyota 3UR-FE VVTi`; 300 Hz; cam sensors: pull-up ON, edge `Falling`.
### Toyota 1UZ-FE [help: toyota1uzfe]
- 8 cyl, firing `1-8-4-3-6-5-7-2`, `Twin Distributor`, delay to be set.
- `Trigger Mode`: `Multi Tooth`; `Multi-Tooth Posn` Crank, `Tooth Count` 12, `Sync Tooth` 1.
- T1: `Reluctor`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
- T2: `Reluctor`, `Sync Mode` `Cam`, arming 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.0, 3.0.
- Calibrate: `Trigger Offset` -4 (must check), `Ref Timing` 10 deg BTDC.
- Coil 1 serves cylinders 1, 4, 6, 7 and coil 2 serves 8, 3, 5, 2 [help: ignitionsetup].
- Knock filter, factory sensors: 6kHz Narrow Band Filter.
### Toyota 1UZ-FE VVT [help: toyota1uzfe_vvt]
- 8 cyl, firing `1-8-4-3-6-5-7-2`, `Direct Spark`, delay 115 us (must check).
- `Trigger Mode`: `Toyota 1UZFE VVT`.
- T1 and T2: `Reluctor`, arming 0.5, 2.0, 2.5, 3.0, 3.0, 3.0, 3.0, 3.0.
- VVT: mode `Toyota 1UZFE VVT`; 300 Hz; cam sensors: pull-up OFF, edge `Falling`.
- Knock filter, factory sensors: 6kHz Narrow Band Filter.
### Toyota 1ZZ-FE VVTi [help: toyota1zz_vvti]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Toyota 1ZZ VVT`; some engines use `Toyota 2NZ VVT`.
- T1: `Reluctor`, arming 0.5, 1, 2.5, 3, 3, 3, 3, 3.
- T2 (wired to Bank 1 Inlet CAM): `Reluctor`, arming 0.5, 1, 2..5, 3, 3, 3, 3, 3.
- VVT: mode `Toyota 1ZZ`; 300 Hz.
- T2 arming at 2000 rpm is typed `2..5` on the page, read as 2.5.
### Toyota 2ZZ-GE [help: toyota_2zz-ge_vvti]
- 4 cyl, firing `1-3-4-2`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Toyota 2NZ VVT`.
- T1: `Reluctor`, arming 0.5, 0, 2.5, 3, 3, 3, 3, 3.
- T2 (wired to Bank 1 Inlet CAM): `Reluctor`, arming 0.5, 0, 2.5, 3, 3, 3, 3, 3.
- VVT: mode `Toyota 2NZ-FE`; 300 Hz.
- Page: some 2ZZ-GE engines were found to need the 2NZ-FE mode, which is the mode listed. It does not name the
  alternative.
- The 0 at 1000 rpm breaks the rising curve and is probably a typing error for 1.0
  [assumed: similar pages show 1 there]. Set it from a scope trace.

## 9. Volkswagen
### VR6 [help: vr6]
- 6 cyl, firing `1-5-3-6-2-4`, `Direct Spark`, delay to be set.
- `Trigger Mode`: `Holden V6 Ecotec III VVT`.
- T1: `Optical/Hall`, pull-up On, edge `Falling`.
- T2 (wired to Bank 1 Inlet Cam Position Sensor): `Optical/Hall`, pull-up ON, edge `Falling`.
- Calibrate: `Trigger Offset` 9 (must check), `Ref Timing` blank.
- VVT: mode `Holden V6 VVTi`; 250 Hz; cam sensors: pull-up ON, edge `Falling`.
- Blank: `Ref Timing`.
- The Ecotech III page has `Holden V6 Alloytec III VVTi` [help: holdenecotec3], taken as the same option
  [assumed].

## 10. Yamaha
### Yamaha Wave Runner [help: yamahawave]
- 2 cyl, firing `1, 2`, `Direct Spark`, `Spark Edge` `Falling`, delay to be set.
- `Trigger Mode`: `Yamaha Wave Runner`.
- T1: `Reluctor`, arming 0.5, 1, 2, 3, 3, 3, 3, 3.
- T2: `Optical/Hall`, pull-up On, edge `Falling`.
