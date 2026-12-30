# Link G4X and G5: plug-in ECUs, configuration before and at the first start

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents:

- 1. Order of work
- 2. Connecting, drivers, firmware
- 3. Basemap choice
- 4. WRX11 and WRX11USDM: settings to change in the basemap
- 5. GT86/BRZ: basemap by facelift, starter type and board revision
- 6. MAP sensor selection and calibration
- 7. TPS and accelerator calibration
- 8. IAT selection
- 9. Ignition mode and spark edge
- 10. Inputs and outputs check
- 11. Trigger calibration
- 12. First start
- 13. After the first start
- 14. Expansion connector
- 15. Internal wideband on G5 plug-ins
- 16. G5 plug-ins: GPS, Wi-Fi and Ethernet plugs
- 17. R34 GTR multi function display
- 18. Settings needed by single vehicles
- 19. Runtime values to log
- 20. Flaws to look for
- 21. Not documented

Channels of each vehicle are in [plugins-setup-2.md](plugins-setup-2.md), switches and fitting in
[plugins.md](plugins.md) (Subaru, Toyota: [plugins-2.md](plugins-2.md)), known issues in
[plugin-issues.md](plugin-issues.md), general tuning order in [tuning-workflow.md](tuning-workflow.md).

## 1. Order of work

1. Board switches, injectors, loom changes, fitting [plugins.md](plugins.md).
2. PCLink and its USB driver on the laptop **before** the ECU is plugged in; otherwise Windows can bind a wrong driver
   that is hard to remove [help: pc_tuning, installing_pclink].
3. The manual's list, in this order [help: pre-start_configuration]: firmware version, base configuration, MAP
   calibration, TPS calibration, (R34 GTR display), IAT selection, ignition mode, inputs and outputs, trigger
   calibration.
4. First start, second trigger calibration when warm, dead times, `Master Fuel` or injector flow rate back to true
   values [help: first_time_startup].

`F4` (Store) after every step: a change that is not stored is lost at power off [help: connecting_to_the_ecu].

## 2. Connecting, drivers, firmware

- USB cable to the ECU, key ON (this powers the ECU), `Options` > `Connection` (USB is the fastest; `Auto` searches
  Wi-Fi, USB and COM ports), `F3` connects and disconnects. The corner of the window must show `ONLINE`
  [help: connecting_to_the_ecu].
- A second `ONLINE` symbol means powered by USB only, not by 12 V [help: connecting-to-an-ecu]; the help names Core
  plug-ins (not the GT86/BRZ unit) as USB power capable [help: ecu_status_runtimes]. Outputs and sensor checks need
  key ON.
- Firmware version: `Help` > `ECU Information`. Update: `ECU Controls` > `Update Firmware` [help: firmware_version].
  Changes that force a re-check (trigger offsets and CAN allocations) are in
  [firmware-versions.md](firmware-versions.md).
- A cable with serial wires on the `CAN 1/RS232` plug of older boards can act as an aerial and stop USB
  [help: ngtr_can, mitsubishi_lancer_evolution_ix_can, subaru_wrx_v10_can].

## 3. Basemap choice

- The ECU ships with a sample configuration; PCLink holds the sample maps. Connect, `File` > `Open`, choose the
  `.pclx` (G4X) or `.pcl5` (G5), the map loads into the ECU, which can take minutes [help: base_configuration]. Files
  per product: [plugins.md](plugins.md) section 1.
- The values are for a first start, not tuning values [help: base_configuration].
- One ECU covers several models, so pin functions have to be matched to the car by the tuner
  [help: input_and_output_setup].
- `7Bar` in a map name means the calibration of the 7 bar internal sensor. On an older 4 bar board the same map gives
  a wrong `MAP`: change the calibration, prove with section 6 [assumed: from manifold_absolute_pressure_sen and the
  file names].

Basemap corrections by PCLink release [help: pclink_version_information]. A tune that began on an older basemap keeps
the old value:

| Release | Change |
| --- | --- |
| 6.16.64 (17-04-20) | WRX V10: TGV function added. RX-7 S7-8: oil pump table values added. Subaru V7-10 trigger offset moved 360 deg by the firmware |
| 6.17.22 (01-07-20) | JZX100 map added. 350Z: engine fan function added. WRX V10: several fixes |
| 6.19.65 (25-11-20) | 7 bar maps added for plug-ins with on-board MAP sensor |
| 6.19.99 (01-02-21) | BMW E36: `DI 1` pull-up changed to On. Subaru V7-10 trigger 2 default type changed to Reluctor |
| 6.19.105 (10-02-21) | ST185 and ST205 maps: trigger offset changed by 360 deg |
| 6.20.37 (20-04-21) | VL and E36 maps changed (not said what) |
| 6.22.38 (07-06-22) | WRX11 maps added |
| 6.23.22 (27-10-22) | MX5 NB1 tacho output pin corrected |
| 7.1.21 (06-09-23) | Trigger offsets changed in Nissan 360 opto maps (S13, S15, GTR, GTT and others). MX5 NB1 tacho output selection corrected. WRX V3-4 and ST185 speed input pull-up corrected |
| 7.4.3 (10-09-24) | WRX11USDM maps added |
| 7.7.2 (08-12-25) | FZJ100 maps added |
| 7.8.2 (29-04-26) | TB48 map added. GT86/BRZ maps updated for rev matching on automatics [help: ecu_firmware_version_information] |

## 4. WRX11 and WRX11USDM: settings to change in the basemap

Load the map nearest in year and starter type (`Key start` or `Push button start`), then check
[help: wrx11_baseconfig]

| Item | What to set |
| --- | --- |
| CAN mode | If ABS or DCCD lamps stay on, try the other modes of the same year range. A key-start mode in a button car or an AUDM mode in a USDM car is acceptable. Cycle the key after each change |
| Engine capacity | Match EJ20 or EJ25 |
| AVCS | All maps assume four controlled cams. No exhaust AVCS: `VVT Control` > `Bank 1/2` > `Exhaust Bank1/2`, `Cam Sensor Input` = `OFF` and `PWM Output` = `None`, or cam errors are stored |
| Rear O2 heater, USDM only | `Auxiliary Outputs` > `GP Output` > `GP Output 1`: output `Aux 16`, active state `High`. The pinout adds that Aux 16 low disables the heater and floating enables it [help: wrx11_pinout] |
| MAP calibration | Most STI: `Subaru (V9)`. Some, mostly plain WRX: `Subaru (V7-8)`. The right one makes `MAP` equal `BAP` at key-on [help: subaru_impreza_wrx_v10_map] |
| AC request | `DI 7` on 2007-2011 cars. `CAN DI 5` from 2015 (WRX11) or 2012 (USDM) [help: wrx11_pinout]; `CAN DI 8` is an alternative on some 2015+ cars [help: wrx11_can] |

## 5. GT86/BRZ: basemap by facelift, starter type and board revision

Read the revision on the bottom board or its sticker, for example `241-0001-05`. Automatic and manual cars use the
same files [help: gt86_baseconfig].

| Board | Car | Key start | Push button |
| --- | --- | --- | --- |
| 04 or older | before 2017 | `GT86-BRZ-FRS Key Start pre 2017 PCB 04.pcl5` | `GT86-BRZ-FRS Push Start pre 2017 PCB 04.pcl5` |
| 04 or older | 2017 and later | the same 04 file, plus wiring and tune changes below | the same 04 file, plus changes below |
| 05 or newer | before 2017 | `GT86-BRZ-FRS Key Start pre 2017 PCB 05.pcl5` | `GT86-BRZ-FRS Push Start pre 2017 PCB 05.pcl5` |
| 05 or newer | 2017 and later | `GT86-BRZ-FRS Key Start 2017+ PCB 05.pcl5` | `GT86-BRZ-FRS Push Start 2017+ PCB 05.pcl5` |

Changes for a 2017+ car on a board older than 05 [help: gt86_known_issues]:

- Crank sensor is a Hall type: `Trigger 1 Type` from `Reluctor` to `Optical/Hall`, `Trigger 1 Pull-up` = `ON`.
- DI rail pressure sensor has 4 pins: wire 8.2 kOhm between C7 (`An Volt 4`) and 5 V, move the DI fuel pressure source
  from `An Volt 3` to `An Volt 4`, calibration 0 kPa at 4.06 V and 30,000 kPa at 0.46 V. The slope is **negative**: an
  open or pulled-up signal reads low pressure.

The board revisions also differ in outputs: fan 1 is `Aux 6` (04) or `Aux 15` (05+), fan 2 is `Aux 7` (04) or `Aux 16`
(05+); the freed pairs are on the expansion plug, the other way round [help: gt86_pinout]. A file for the wrong
revision therefore drives the fans through the wrong pins.

Starter logic [help: gt86_known_issues, gt86_pinout]:

- Key start: `Aux 12` (starter relay) must already be low before the key can crank; `DI 7` only reports that the
  starter runs. The ECU can block, not start.
- Push button: `DI 7` is the request, `Aux 12` runs the starter.
- `Aux 14` low powers the factory DI driver box; without it no DI injectors and no DI pump. Keep
  `DI Injector drive mode` = `Standard`.

## 6. MAP sensor selection and calibration

- `Analog Inputs` > `MAP`: `Source` = the input of the sensor, `Calibration` = its type. Then `MAP sensor calibration`
  in the MAP window or in `ECU Controls` [help: map_sensor_calibration].
- Engine off, key on: `MAP` must match `BAP` within 1 kPa after calibration [help: map_sensor_calibration]. The BAP
  sensor is on the board and calibrated at the factory, so BAP is the reference.
- The calibration only adds an offset, and it refuses to run when `MAP` and `BAP` differ by more than 5 kPa: then the
  calibration type is wrong or the sensor is damaged [help: map_sensor_calibration_full]. An offset fits one point,
  atmosphere, so a slope error stays hidden until boost [assumed].
- 4 bar or 7 bar board: with the hose off, the calibration that shows `MAP` near `BAP` is the fitted sensor
  [help: manifold_absolute_pressure_sen].
- Range check: 4 bar absolute is 3.0 bar boost, 7 bar absolute is 6.0 bar boost [help: audi_tt_map_sensor].

## 7. TPS and accelerator calibration

Cable throttle [help: tps_calibration]: `Analog Inputs` > `Throttle Position Sensor`, check `TPS (Main)` source,
`Options` > `TPS calibration`, then closed = 0% and full = 100%. The PCLink manual page gives `ECU Controls` > `TPS Setup`,
or a double click on `TPS Calibration` in the sensor window [help: tps_setup].

E-throttle [help: tps_calibration]:

1. `Electronic Throttle` > `E-Throttle 1` > `E-Throttle 1 Setup`: mode `Setup Mode`.
2. `Accelerator Position Sensor`: sources `APS (Main)` and `APS (Sub)`, then `APS Calibration`.
3. `E-Throttle 1` > `Throttle Position Sensor`: sources `TPS (Main)` and `TPS (Sub)`, then `TPS Calibration`. Repeat
   for `E-Throttle 2` if used.
4. `APS (Main)` and `APS (Sub)` read 0% released, 100% pressed; then mode `On` and store.

- The blade runs the wrong way: change the `Aux 9` active state in `E-Throttle Setup` or swap the motor wires
  [help: audi_tt_e-throttle].
- An `E-Throttle Relay` output must be selected even where the plug-in has no relay hardware, otherwise the e-throttle
  stays in fault code 121 (No Ethrottle Relay Selected) [help: electronic_throttle_safety_fea, ethrottle_runtimes].
  Relay output per vehicle: [plugins-setup-2.md](plugins-setup-2.md).
- Control details and faults: [ethrottle.md](ethrottle.md).

## 8. IAT selection

- Select the `An Temp` channel, function `Inlet Air Temperature` on **that channel only**, then the sensor type;
  compare with ambient [help: iat_sensor_calibration].
- Position: before the throttle, not in the manifold (heat soak); a fast sensor on boosted engines [help: iat_sensor].
- An `An Volt` input can read a temperature sensor when a pull-up to +5V is added [help: audi_tt_iat]; 1 kOhm is the
  value given [help: mitsubishi_evolution_iv_-_viii_iat, subaru_v1-2iat]. The function is then an external pull-up
  type, on `S15Link` `IAT-Ext Pull-up` [help: nissan_short_header_ecu_bss].

## 9. Ignition mode and spark edge

| ECU | Setting |
| --- | --- |
| `CivicLink (95)`, `CivicLink (98)` | `Spark Edge` = `Rising`, store, key off, only then reconnect the coil [help: honda_ignitor_ignition_mode_selection] |
| `S13Link`, `S15Link` | `Ignition Mode` = `Distributed` or `Direct Spark` by engine [help: nissan_srca_ignition_mode_selection] |
| RX-7 (both) | Trailing coils crossed: trigger offset about 180, or `Ignition Drive Reallocation` with channel 2 on drive 3 and channel 3 on drive 2 (the help also writes `Ignition Reallocation`). One of the two, not both [help: ignitionsetup, mazda_13b_ignition_wiring] |
| `MiniLink` upgraded to four coils | `Direct Spark` [help: bmw_mini_multicoil] |
| `BMWLink` with external igniters | `Spark Edge` = `Rising` [help: bmw_m50tub25_internal_ignitor] |

## 10. Inputs and outputs check

- Aux outputs: `Test On`, or `Test PWM` at 10 Hz [help: input_and_output_setup].
- Digital inputs on the `Digital` tab, analog volts and temperatures on the `Analog` tab of the runtime window (`F12`
  or `R`) [help: input_and_output_setup].
- Check at least: fuel pump, fans, A/C clutch, tacho, idle valve direction, start signal. These are the items that
  differ between variants in [plugin-issues.md](plugin-issues.md).

## 11. Trigger calibration

1. `Fuel` > `Fuel Setup` > `Fuel Main`: `Injection Mode` = `OFF`, store, so a power dip cannot restore fuel
   [help: trigger_calibration].
2. `Triggers` > `Calibrate` > `Set Base Timing`; crank with a timing light, set the offset.
3. Repeat with the engine running at 2000 to 4000 rpm: cranking speed varies too much for an exact value
   [help: trigger_calibration].
4. Rotary: check leading and trailing [help: trigger_calibration].

Restore `Injection Mode` before the first start: the first start page does not mention it [help: first_time_startup].
Offsets and modes: [trigger.md](trigger.md), [engines.md](engines.md), [engines-n-z.md](engines-n-z.md).

## 12. First start

Checks at key-on, engine off [help: first_time_startup]:

- The fuel pump primes for a moment at power up.
- `TPS` 0 to 100%; with e-throttle also `APS (Main)`, `APS (Sub)`, `TPS (Main)`, `TPS (Sub)`, and the blade follows
  the target.
- `MAP` about 101 kPa at sea level, else equal to `BAP`. `ECT` and `IAT` plausible. Digital inputs switch.

| Step | Traditional fuel mode | Modelled fuel modes |
| --- | --- | --- |
| Before | `Fuel` > `Fuel Setup` > `Fuel Main` > `Master Fuel` | Engine capacity, base fuel pressure, fuel properties; `Injector Setup`: flow rate and rated pressure |
| Too lean or rich while starting | Raise `Master Fuel` to enrich | Lower `Injector Flow Rate` to enrich |
| Idling | Adjust `Master Fuel` for best running | Adjust `Injector Flow Rate`, a temporary aid: **put the true value back later** |

- The trigger error counter may rise by one or two in the first revolution. A count that goes on rising is a trigger
  setup fault [help: first_time_startup].
- Warm up, then repeat the base timing, then store [help: first_time_startup].

## 13. After the first start

- **Dead time** before table work. The table is dead time over battery voltage and must rise as voltage falls; typical
  is just under 1 ms at 3 bar and 14 V. Any change of injector or fuel pressure needs a new table
  [help: first_time_startup]. The figure is a vendor example, not a target.
- On the engine: warm, stable mixture, a wideband, then load the electrical system (the help suggests pulling the
  alternator fuse) and trim the cells until the mixture stays constant while voltage drops [help: first_time_startup].
- Traditional mode: choose `Master Fuel` so that the middle of the fuel table ends near 50 [help: first_time_startup].
  Moving it later rescales every cell.

## 14. Expansion connector

- `+5V Out` is protected but shared with the factory sensors: an overload or a short on it pulls down TPS and MAP too
  [help: expansion_connector].
- The ground pin is a sensor ground: never tie it to the chassis (ground loop) and use it only for sensors isolated
  from the chassis [help: expansion_connector].
- Pin lists: [plugin-pinouts.md](plugin-pinouts.md). Check the pinout for the **board revision**: the expansion plug
  changed on S2000 (V1.6), RX-7 S7-8 (V1.4), GTR (V1.7), S15 (V1.8); WRX V5-6 gained an
  e-throttle plug (V1.4) [help: s2000ap1_pinout, mazda_rx-7_s7-8_pinout, nissan_gtsgtr_pinout,
  nissan_sr_short_header_pinout, subaru_v5-6_pinout].
- Some channels are on both the header and the expansion plug (one input, two pins): use one only
  [help: audi_tt_pinout, jzx100_pinout, s2000ap1_pinout].

## 15. Internal wideband on G5 plug-ins

- "Most G5 plug-in ECUs" have one or more controllers for the Bosch LSU 4.9 [help: g5pnp_internalwideband]. TB48: one
  [help: tb48_pnp_wideband]. GT86/BRZ: the pinout shows no wideband pins [help: gt86_pinout] and the known issues
  advise an aftermarket wideband [help: gt86_known_issues]; the knowledge base claims built-in control for all G5 ECUs
  [web: kb-lsu-lifespan], so trust the pinout. **No G4X plug-in** is listed with an internal controller:
  of the G4X range only the Fury is named [help: onboard_wideband].
- TB48: `Analog Inputs` > `Lambda 1` > `Lambda Sensor Controller` = `Internal`. `Lambda 2` offers `Internal` too but
  has no hardware [help: tb48_pnp_wideband].

| LSU 4.9 pin | Wire | Function | TB48 expansion pin |
| --- | --- | --- | --- |
| 1 | Red | `APE` | 1 |
| 2 | Yellow | `IPE` | 14 |
| 3 | White | `Heater` | 3 |
| 4 | Grey | +12 V switched | 16 |
| 5 | Green | `MES` | 2 |
| 6 | Black | `RE` | 15 |

Sources of the table: [help: g5pnp_internalwideband, tb48_pnp_wideband].

- Mounting: tilted, ideally within 60 degrees of horizontal; exhaust at the sensor not above about 730 to 750 degC so
  that it can hold 780 degC; far enough up to heat fully; near atmospheric exhaust pressure, because pressure shifts
  the reading; never left in the exhaust without heater control [help: g5pnp_internalwideband].
- Watch lambda status, error and temperature values: [lambda.md](lambda.md).

## 16. G5 plug-ins: GPS, Wi-Fi and Ethernet plugs

Not on the GT86/BRZ unit [help: g5plugin_connections]. GPS: SMA standard, socket centre on the ECU. Wi-Fi: RP-SMA, pin
centre on the ECU. Both antennas and a USB cable are in the box, the Ethernet cable is not. The two aerial plugs look
alike but do not mate properly with each other's antenna [assumed].

Ethernet plug WEiPU SF810B/P8 [img: hmfile_hash_9bcdf858.jpg], pin 1 orange/white, 2 orange, 3 green/white, 4 green, 5
blue/white, 6 blue, 7 brown/white, 8 brown. This is not the RJ45 pin order (there blue is 4 and green 6), so match by
colour [assumed: T568B].

## 17. R34 GTR multi function display

The display needs its own throttle calibration [help: nissan_multi_function_display_]: calibrate and store the TPS in
PCLink; key off; hold `Return` and `Mode`, key on; release at the GT-R logo; press the joystick five times before the
logo goes; pedal released, press joystick; pedal fully down, press joystick; check 0 to 100%; key off 5 s, key on,
compare with PCLink.

## 18. Settings needed by single vehicles

| Vehicle | Setting |
| --- | --- |
| DC5 | `Serial Port 1 Mode` = `Honda Integra DC5 immobiliser`, `Serial Port 2 Mode` = `Honda Integra DC5 Dash` [help: engine_configuration]. AC request arrives on `CAN DI 1`; `Aux 15` must be on (active low) or the ECU does not work right [help: k20dc5_pinout] |
| TB48 | `CAN 2` mode `Nissan Patrol Y61 Gen 2`; AC request `CAN DI 1`; `Gear Detection Mode` = `Off/CAN`; give both engine fans an unused virtual aux as output, or the CAN fan command is not sent [help: tb48_pnp_can] |
| GT86/BRZ | Estimated torque, `Driver Torque Request Table` and fuel flow must be set up, because the car's CAN uses them; CE light on `CAN Aux 1` [help: gt86_can] |
| WRX11 2015+ | CE light on `CAN Aux 1`; `Vehicle CAN Speed Units` if cruise speed is in mph [help: wrx11_can] |
| WRX V10 | No fuel temperature sensor in the car: turn that input off [help: subaru_v10_known_issues] |
| S2000, Civic, others with extra drive hardware | Civic `Aux 5` and `Aux 6` are high side at the pin but set as low side in PCLink [help: honda_civic_gen_5_pinout, honda_civic_gen_6_pinout]; S2000 `Ignition 5` and `6` drive VTEC and tacho, never coils [help: s2000ap1_pinout] |

More on vehicle CAN: [can-vehicle.md](can-vehicle.md).

## 19. Runtime values to log

Names as in the PCLink parameter list [pclink: DefaultParameterConfig.rtcr]: `MAP`, `BAP`, `MGP`, `ECT`, `IAT`,
`Batt Voltage`, `Trig1 Err Counter`, `Fault Codes`, `Fault Code Count`, `Differential Fuel Pressure`, `AC Request`,
`Gear`, `Lambda 1`, `Lambda 1 Status`, `Lambda 1 Error`, `Lambda 1 Temperature` (internal wideband),
`E-Throttle Target`, `Aux 9 Duty Cycle`, `Aux 9/10 Supply Status`. The manual calls `Trig1 Err Counter` "Trigger Error
Counter".

## 20. Flaws to look for

- `MAP` and `BAP` differ by more than 1 kPa at key-on: wrong source, wrong calibration (4 or 7 bar, Subaru V9 or
  V7-8), or a jumper on the other sensor.
- `MAP` stays near `BAP` with the engine running: hose of the internal sensor not connected, or on Polaris the source
  is the factory sensor, which reads atmosphere only [help: polaris_rzr_xp900_pinout].
- `Injector Flow Rate` in a modelled tune that differs from the injector data: the first-start aid was never undone.
- `Injection Mode` still `OFF`: engine cranks with good RPM and no injector pulse.
- Two inputs set to `Inlet Air Temperature`.
- Basemap for the wrong starter type or board revision on GT86/BRZ and WRX11.
- Cam errors on a WRX11 without exhaust AVCS.
- E-throttle left in `Setup Mode`.

## 21. Not documented

- Which settings differ between two basemap variants: the files are not readable by scripts, use PCLink's Compare
  view.
- Any expected sensor value besides MAP at key-on.
- What the ECU does when the start signal logic of the wrong starter type is loaded; on a car test `DI 7` and `Aux 12`
  on the runtime window.
