# MaxxECU: hardware

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Platforms, models and revisions
- 2. Model comparison
- 3. Output types and limits
- 4. Injector drivers
- 5. Ignition outputs
- 6. Inputs: analog, digital, pulse, pull-ups
- 7. Power, ground and fusing
- 8. Sensors: 5 V, MAP, EGT, knock, ethanol
- 9. CAN, wireless, logging and scripting by model
- 10. Wideband lambda
- 11. E-throttle wiring
- 12. Plug-in and terminated harness products
- 13. Noise and interference
- 14. Conflicts between the sources
- Flaws to look for

Pin numbers are in [pinouts.md](pinouts.md). The PDM20, the expansion module and the other CAN modules are in [pdm.md](pdm.md).

## 1. Platforms, models and revisions

- GEN1: MINI, STREET, SPORT, V1 (discontinued), RACE, RACE H2O, PRO. Molex CMC connectors. GEN2: SPORT, TRACK, RACE. Superseal 1.0 connectors, IP68 aluminium case, USB-C. Plug-in ECUs are GEN1 or GEN2 hardware on an adapter harness (section 12). [help: wirings-maxxecu_pinout, wirings-maxxecu_gen2_pinout], [pdf: quickstart p3, race-gen2 p3]
- GEN1 MINI, RACE H2O and PRO are waterproof (engine bay, connectors facing down, away from heat); STREET, SPORT and RACE are not and go inside the vehicle. GEN2 units are IP68 but the guide still recommends the cabin. [pdf: quickstart p6, race-gen2 p4]
- ECU engine ground to the cylinder head; engine and battery negative to the chassis. [pdf: quickstart p6, race-gen2 p4]
- The tune header holds the hardware: `EcuHWType` (MINI, STREET, SPORT, V1, RACE, PRO, GEN2 TRACK, GEN2 RACE) and `ECUHWVersion`. The 172 base maps carry RACE 5, 7, 8, 9, 13, 14; MINI 9, 11; SPORT 8, 9, 11, 12; STREET 9, 11; PRO 6, 9, 10, 12; V1 3, 5 to 9; GEN2 RACE 11; GEN2 TRACK 2. For GEN1 this is probably the REV of the wiring PDFs [inferred]; for GEN2 it is not (the maps say 11 and 2, the GEN2 documents speak of REV1 to REV4). A GEN1 tune can be imported into a GEN2 device (crash fixed in 1.162). [maps: EcuHWType], [help: software_releases]
- GEN1 revisions (V1 handbook, help): REV4 and later: GPO 8 tacho output voltage selectable, GPO 7 usable as DIN 3; REV6 and later: internal wideband reads lambda below 0.65 with an LSU 4.2; REV7 and later: DIN 1 and 2 take VR sensors directly, up to 8 A per injector output (4 A before; the fuel help says REV6), 118 channels in internal logging (44 before); REV9: LSU 4.9 support; PRO REV10: built-in knock; PRO REV9 and earlier have none. [pdf: v1 p4], [help: output_functions-use_as_digital_input_3, settings-configuration-ecu_logging_settings, wirings-lambda_sensors, advanced-built_in_knock_control]
- GEN2 revisions: REV1 and 2 disconnect the CAN termination resistor when the ECU is off, REV3+ keep it with a latching relay; REV2+ have adjustable H-bridge current limits; REV4+ have the pulse filter option SENT and BSD need (RACE REV4 announced for late 2026). [help: settings-can-settings, settings-outputs_modes, settings-inputs-pulse, input_functions-sent_protocol_input]
- The channel definitions tag each real-time channel with the models that have it (`ecuVis`: `all-mini`, `pro`, `g1`, `g2all`, `pro+g2all`, `g2r`, `g2p` and combinations; `g2r` is probably TRACK and `g2p` RACE [inferred]). The tag is coarse (IGN 10 to 12 and GPO 10 show for all GEN2); use the pin tables for what exists. [mtune: ecuRealtimeDataDefinitions.xml]

## 2. Model comparison

GEN1, from the quick start (2021-03-03): [pdf: quickstart p3]

| | MINI | STREET | SPORT | RACE | PRO |
| --- | --- | --- | --- | --- | --- |
| Sequential cylinders | 4 | 6 | 6 | 8 | 12 |
| Wasted spark cylinders | 8 | 12 | 12 | 16 | 16 |
| Injector outputs | 4 saturated | 6 saturated | 6 peak/hold | 8 peak/hold | 16 peak/hold |
| Ignition outputs | 4 | 6 | 6 | 8 | 12 |
| Extra outputs to GND | 4 | 5 | 7 | 9 | 18 |
| Extra outputs +12 V | 0 | 0 | 0 | 2 | 8 |
| H-bridge motor outputs | none | none | 2 (single e-throttle) | 2 (single e-throttle) | 4 (dual e-throttle) |
| Extra analog inputs | 2 | 4 | 8 | 8 | 22 |
| Extra digital inputs | 2 (Hall only) | 2 (Hall only) | 2 (Hall only) | 4 VR/Hall | 4 VR and 6 Hall |
| Trigger inputs | 1 | 2 | 2 | 2 | 2 |
| Built-in wideband | no | 1 | 1 | 1 | 2 |
| Built-in EGT | no | no | no | 8 | 12 |
| Built-in knock | no | no | no | yes | yes (REV10+) |
| Bluetooth | no | no | yes | yes | yes |
| CAN buses | 1 | 1 | 1 | 1 | 2 |
| Built-in MAP | 3 bar boost | 3 bar | 3 bar | 3 bar | 3 bar |

- V1 (REV9+ wiring page names it with RACE and PRO): 8 injector, 8 ignition and 8 extra outputs (max 1.5 A), 2 trigger inputs, 2 temperature, 2 0-5 V and 2 digital inputs, 8 EGT amplifiers, CAN, USB and Bluetooth, up to 8 MB (4 MB before REV7) logging at up to 100 Hz, 8 to 22 V supply, ignition resolution 0.1 deg, injector 0.001 ms, 2000 fuel and ignition updates per second. [pdf: v1 p4 p28]
- Built-in MAP reads up to 3 bar boost (43.5 psi); use an external 0-5 V MAP above that. [pdf: quickstart p3 p5, v1 p28]

GEN2: [pdf: sport-gen2 p3, race-gen2 p3 p9-15, track-gen2 p9-13], [help: wirings-maxxecu_gen2_pinout]

| | GEN2 SPORT | GEN2 TRACK | GEN2 RACE |
| --- | --- | --- | --- |
| Connectors | MX1, MX2 | MX1, MX2, MX3 | MX1 to MX4 |
| Sequential cylinders | 6 | 8 | 12 |
| Injector outputs | 6 | 8 | 16 |
| Ignition outputs | 6 | 8 | 12 |
| GP out to GND | 7 | 8 | 8 |
| GP out +12 V | 0 | 4 (GP 9 to 12) | 4 (GP 9 to 12) |
| H-bridge pairs | 1 | 2 | 2 |
| Analog inputs | 12 | 16 | 24 |
| Pulse inputs | 4 | 6 | 8 |
| Wideband | 1 | 2 | 2 |
| Knock inputs | 2 | 2 | 2 |
| EGT | no | no | 8 |
| CAN buses | 1 | 2 | 2 |
| Wi-Fi | yes (PDF) | yes | yes |

- The SPORT PDF states up to 6 cylinders sequential and up to 12 wasted spark (1 to 12 cylinders). The TRACK and RACE counts in the table are read from the injector and ignition pins, not stated by the vendor [inferred]. [pdf: sport-gen2 p3]
- GEN2 SPORT technical data: 550 kPa MAP (4.5 bar boost, BSP 1/8 thread), 3-axis accelerometer to 8 G, 6 to 22 V operation, 4 GB internal log at 1000 Hz for all 2000+ channels, -40 to 105 C ECU temperature, ignition resolution 0.1 deg, injector 0.001 ms, 3000 fuel and ignition calculations per second, 2000 Hz input sampling, all inputs and outputs protected against overvoltage, reverse polarity and short circuit. [pdf: sport-gen2 p3]
- Lua user scripts: GEN2 only, four slots; Mini Scripts run on all. [help: advanced-lua_user_scripts, advanced-mini_scripts]

## 3. Output types and limits

Figures come from the vendor; where two sources disagree both are shown, and the lower number is the design limit. Pin classes are in [pinouts.md](pinouts.md) section 10.

| Output | GEN1 | GEN2 |
| --- | --- | --- |
| Low-side GPO (sinks to ground, floating when off) | GPO 1 to 7, 9, 10: 2 A in the help table, 1.5 A on every wiring diagram; GPO 8: 5 A; PRO GPO 23 to 30: 1.5 A. 30 V flyback built in | 3 A continuous, overload and short protected, 30 V flyback |
| High-side +12 V GPO | GPO 15 to 22 (RACE 15 and 16, PRO 15 to 22): 4 A in the help, 2 A on the RACE diagram, 1.5 A on the PRO diagram | 5 A continuous, overload protected; total 30 A across the 12 V pins |
| H-bridge | GPO 11 to 14: 2 A, 5 A peak; off = grounded, on = +12 V | GP 13 to 16: peak limit 7.5 A or 15 A, continuous 5 A (help, Output modes page, SPORT PDF) or 10 A (RACE and TRACK PDF) |
| Injector output used as a general output | peak and hold PWM current control not used; up to 10 A peak and 5 A continuous | 10 A peak, 5 A continuous |

[help: wirings-gpo, wirings-injector_outputs, wirings-maxxecu_gen2_pinout, settings-outputs_modes], [pdf: race p1 p2, race-gen2 p6, sport-gen2 p6, track-gen2 p6, v1 p4]

- GEN2 H-bridge peak limit: MTune Outputs, Output modes, H-bridge output current limit per pair, tune `GEN2 HBridge Current 1` and `2`, since MTune 1.154. The vendor page offers only 7.5 A ("recommended for most applications") and 15 A; the page says adjustable limits need GEN2 REV2 or later. Stored values: 0 in 154 of the 172 base maps (older tunes), 1 in the default tunes and 8 maps, 3 in the BMW M54 GEN2 TRACK plug-in map. The expansion module byte uses 1 = 7.5 A, 2 = 9 A, 3 = 10.5 A, 4 = 12.5 A, 5 = 15 A, so 1 is probably 7.5 A and 3 probably 10.5 A, which the page does not list [inferred]. A tooltip `GEN1 HBridge Current 1` and `2` exists but no such setting is in the definition file. [mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml, default.MaxxECU-save], [maps: GEN2 HBridge Current 1], [help: settings-outputs_modes, can-expansion_module]
- GEN2 injector outputs used for other functions have a flyback setting: High 35 V (fast close, standard) or Low 0.5 V (slow close, linear PWM for some VVT solenoids). Outputs set to fuel injection always use the high flyback. Tune `InjOut LowFlybackMode N`, GEN2 only, since 1.162, default 0. The pin-out page and PDFs say 30 V. [help: settings-outputs_modes, wirings-maxxecu_gen2_pinout], [mtune: ecuSettingsDefinitions.xml]
- Flyback and external diodes: every output has built-in flyback protection to about 30 V. An external diode (1N5408 or 1N4001 type) is only for solenoids that control better with a lower flyback (some VVT and idle solenoids); it makes them "float" more. PRO GPO 23 to 30 use 30 V unless the F1 pin is wired to the solenoid +12 V (then 12 V flyback). [help: wirings-flyback_diodes], [pdf: pro p4]
- GPO 8 / tacho: GEN1 has a 660 ohm pull-up to +5 V or +12 V, selectable in software, on all models; the higher flyback with inductive loads lets a coil-triggered tachometer run from a relay coil used as the pull-up to +12 V. Tacho voltage selectable from REV4. [help: wirings-gpo, wirings-pullup_with_a_coil]
- Relays: usually a low-side GPO to the coil; a high-side GPO also works; only low-side outputs can be the power hold relay. [help: wirings-relay, wirings-power_hold_relay]
- Output test: Diagnostics, Output test runs injector and ignition outputs without cranking; the Test button in Output config pulses a GPO at 100 % for about 0.8 s (absent for injector and ignition functions). [help: settings-outputs-config, settings-diagnostics_output_test]
- What each output may drive (load wiring): low-side GPO and injector outputs sink the load, which goes between the output and a switched +12 V; high-side GPO sources +12 V, load to ground; H-bridge: a motor between two outputs, or a general load between one output and ground (GEN2: output is +12 V when active, ground when off, so the load is energised only while that output is active); ignition outputs carry signals only (GEN1 +5 V through 100 ohm; GEN2 100 mA push-pull, or switch-to-ground at 1 A). A GPO that drives an LED can glow from leakage current; the help adds about 120 ohm / 3 W across the LED. [help: wirings-gpo, wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p6 p8]
- PWM limits: the vendor gives no output-hardware PWM limit. The frequency ranges in the definition file are per function: general PWM output 1 to 20,000 Hz, boost 15 to 20,000, fuel pump 100 to 20,000, e-throttle 100 to 10,000, alternator 8 to 10,000, user PID 10 to 10,000; Lua `io.pwm` 10 to 20,000 Hz. Current limits above still apply at any duty. [mtune: ecuSettingsDefinitions.xml], [help: advanced-lua_user_scripts-api_reference-io]

## 4. Injector drivers

- MINI and STREET: saturated drivers, high impedance injectors only. Impedance above 8 ohm: no resistor. Below 8 ohm: a power resistor of about 4.7 ohm in series with each injector (injector plus resistor about 10 ohm). Without it the ECU is damaged. [pdf: quickstart p9, mini p1, street p1], [help: wirings-injector_outputs]
- SPORT, V1, RACE, PRO and all GEN2: peak and hold drivers for low and high impedance injectors with no resistors. MTune: Fuel, Fuel inj general: `Fuel Injdrv Use PHDriver` must be on for injectors below 8 ohm and off for high impedance ones. [help: settings-fuel-fuel_inj_general, wirings-injector_outputs]
- Peak current opens the injector, hold current keeps it open. Typical 3 to 4 A peak and 1 A hold (3000 to 4000 mA, 1000 mA); up to 5 A peak and 1.5 A hold for a 2430 cc Siemens Deka. Higher is not better and can damage injectors. The definition ranges are 1000 to 10000 mA peak and 500 to 3500 mA hold (`Fuel Injdrv Peakcurrent`, `Fuel Injdrv Holdcurrent`, in mA; the secondary and auxiliary injector groups have the same ranges). [help: wirings-injector_outputs, settings-fuel-fuel_inj_general], [mtune: ecuSettingsDefinitions.xml]
- Peak extension time (GEN2 only): holds peak current for a fixed time before hold; 0 ms for most injectors, 1 ms for large ones at high pressure or when the maker asks; no effect on fuel quantity. [help: settings-fuel-fuel_inj_general]
- Several injectors per output multiply the current. The wiring page allows any number as long as the total stays within 10 A peak and 3.5 A hold; the fuel settings page limits peak and hold injectors to 2 per output on V1, RACE and PRO (REV7+), high impedance to 3 per output, and says currents above 5 A per output need 2 injectors on that output. REV6 and later allow up to 8 A peak per output. [help: wirings-injector_outputs, settings-fuel-fuel_inj_general]
- Injectors are not polarity sensitive but wire all the same way; unused injector outputs are general outputs to ground. [help: wirings-injector_outputs], [pdf: quickstart p9]

## 5. Ignition outputs

- GEN1: +5 V through 100 ohm (about 50 mA at most); never a ground output (+5 V or floating). Ground-triggered boxes (MSD) need a GPO. Coils without a built-in driver need an external module. The MaxxECU IGBT driver (ID 1972) or any 5 V trigger SSR on an IGN output can drive NOS solenoids and the like. [help: wirings-ignition_outputs], [pdf: quickstart p9, mini p1]
- GEN2: each output is 5 V or 12 V push-pull (about 100 mA limit) or switch-to-ground (about 1 A limit). MTune: Outputs, Output modes: `IgnOut N Mode` (since 1.133; default 0 = push-pull [inferred]) and one shared voltage, `Ign Output Voltage` (since 1.114; default 0 = 5 V [inferred]). Switch-to-ground must not drive coils directly: it can damage the ECU. 12 V output only for coils or modules made for 12 V control. All outputs share one voltage. [help: settings-outputs_modes, wirings-maxxecu_gen2_pinout], [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]
- Wire ignition outputs in cylinder order; disconnect ignition products while configuring. [pdf: quickstart p9]

## 6. Inputs: analog, digital, pulse, pull-ups

GEN1 [help: settings-analog_inputs, wirings-analog_inputs, wirings-digital-inputs]:

- Two analog types. AIN (temperature): fixed 2.5 kohm pull-up, for temperature sensors and switches to ground (no polarity). AIN (0-5 V): no pull-up, for pressure and position sensors; a temperature sensor on it needs an external 2.5 kohm pull-up to +5 V. All analog inputs survive +12 V but measure only 0 to 5.0 V. Since MTune 1.149 a temperature input can also read 0 to 5 V (most pressure sensors work, potentiometers do not).
- Sample rate: AIN 1 to 4 at 1 kHz, AIN 5 to 12 at 100 Hz, the rest about 50 Hz. BARO comes from the internal MAP at power-on.
- A switch to ground on an AIN (temperature) or a DIN with the pull-up on makes a digital input. An AIN (0-5 V) is a digital input above 3.00 V (active high with a +5 V or +12 V source through a switch). User tables turn an AIN into any custom channel.
- DIN: pull-up 1.0 kohm to +5 V when enabled; digital threshold 3.3 to 3.5 V, up to 10 kHz; VR input zero crossing needs a signal of -0.16 to +0.16 V (0.32 V peak to peak), up to 10 kHz (REV7+ on DIN 1 and 2). All DIN tolerate +12 V. GPO 7 becomes DIN 3 (fixed +5 V pull-up) on V1, RACE and PRO REV4+. Long push counts as 0.5 s.
- Pull-up settings in the tune: `DIN 1 Pullup`, `USERAIN N Pullup` (since 1.149), `IATSensor Pullup Enable` and `IATSensor External Pullup` (100 to 10000 ohm). [mtune: ecuSettingsDefinitions.xml]

GEN2 [help: wirings-maxxecu_gen2_pinout, settings-inputs-pulse], [pdf: race-gen2 p5, sport-gen2 p4 p5]:

- AIN: 0 to 5 V or digital, maximum 24 V, digital threshold 3 V, selectable 2.5 kohm pull-up to 5 V, sampled at 2 kHz, input resistance 200 kohm. Ethanol sensors, BSD and SENT are not for AIN; use pulse inputs.
- Pulse (digital or VR): up to 200 V, 25 kHz (help) or 30 kHz (PDFs), input resistance 62 kohm. Negative input grounded or floating (floating only for piggyback use on a shared trigger or ABS sensor; Pulse 1 and 2 only; tune `Pulse N Floating Enable`, default 0). Pulse 1 and 2 have a sensor supply (off, 5 V or 12 V; `Pulse N Supply Enable`, default 1 which is probably 5 V [inferred]) on the pink wire. Digital thresholds default 3.5 V rising, 2.0 V falling, or custom; VR zero crossing needs about -0.16 to +0.16 V, or level trigger; automatic VR tracking uses 17 % of peak at rest, 33 % running. Pull-up: the help says 1.0 kohm to 5 V, the MTune tooltip for `Pulse N Pullup Enable` says 2.5 kohm (default 1 = on in the default tunes; Pulse 1 and 2 supply default 1); verify with a meter if the value matters. REV4 and later filter: default 20 kHz or high speed 100 kHz with 1.0 kohm pull-up for SENT and BSD (`Pulse N FilterLevel`, since 1.162). [help: settings-inputs-pulse], [mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml]
- SENT on GEN2 is unsupported on boards before REV4 because the input filter removes the signal; the help says a small capacitor can be changed by hand on earlier boards. [help: input_functions-sent_protocol_input]
- GEN2 pulse and AIN functions are assigned in MTune; there are no fixed trigger or home pins. [pdf: race-gen2 p8]

## 7. Power, ground and fusing

- ECU ground: engine ground pin to the cylinder head. Sensor ground never to chassis or engine ground; cable shields are grounded only through the ECU (prewired). The second engine ground (RACE connector 2, PRO) goes to the same point as connector 1's. [pdf: quickstart p6, race p1 p2, race-gen2 p9]
- GEN1 diagrams: a 15 A fuse for the ECU supply and a separate 15 A for ignition (PRO also 15 A for ECU 2); a relay switched from the ignition for ECU and injector feed; extra output +12 V wired with its own fuse. The extra 12-pin connector: small pins 15 A, big pins 25 A. V1 handbook: every wire fused near the battery; thin-wall wire 0.5 mm2 10 A, 1 mm2 15 A, 1.5 mm2 20 A, 4 mm2 40 A, 6 mm2 50 A, regular wire about half of that for the small sizes. [pdf: race p1, pro p1, v1 p10]
- GEN2 supply: 12V 1 is always the ECU supply and must be present to run the engine. 12V 2 and 12V 3 have ideal diodes that separate the inputs. Settings: `12V2 Function` and `12V3 Function` (since 1.143): 12V 2 is ECU supply, ignition key 12 V (power-hold signal) or constant 12 V; 12V 3 is ignition key or constant only (never ECU supply). Constant 12 V charges the clock capacitor (0.6 mA on 12V 3 keeps it over 2 weeks). If the 12 V driving outputs together exceed 10 A, wire both 12V 1 and 12V 2; the RACE PDF says to wire both in all setups. [help: settings-inputs-ecu_supply, wirings-maxxecu_gen2_pinout], [pdf: race-gen2 p10]
- GEN2 limits: 30 A total on the 12 V supply pins; ground total 45 A in the help (generic) against 30 A in the SPORT PDF. The ground pins are 15 A each and the engine ground pins are MX1, MX2 and (TRACK, RACE) MX3 pin 9, so 30 A is probably the SPORT figure (two pins) and 45 A the TRACK and RACE figure [inferred]. 12V 1 and 12V 2 15 A each, 12V 3 0.5 A. The SPORT PDF derates by temperature: all outputs at their maximum (60 A total) only from -40 to 60 C, 40 A continuous total up to 85 C. The RACE diagram fuses 15 A for ECU supply and 15 A for ignition. Fusing (SPORT PDF): one 15 A fuse for a single supply pin; for two supply pins one 15 A per pin or one 30 A for both; a separate fuse for the ignition coils; extra fuses if total output current exceeds 30 A; ECU supply and loads fused or PDM-protected. Cable length: 12 V supply, power ground and lambda wiring up to 3 m; other wiring up to 30 m. [help: wirings-maxxecu_gen2_pinout], [pdf: sport-gen2 p5]
- Power hold (ECU stays on after key-off for fans or idle homing): a low-side GPO or injector output drives a relay, output function ECU power hold relay, an input set to Ignition key, hold time in Outputs, Power hold (fixed or table). GEN1 needs external 1N4004G diodes on the key-in; the PRO has them in KEY IN 12V (K3, connector 3). On GEN2, 12V 2 or 3 can be the key input. [help: wirings-power_hold_relay, settings-inputs-ecu_supply]
- Voltage: V1 8 to 22 V supply, GEN2 SPORT 6 to 22 V. Battery voltage channel [log]: ID 21; GEN2 channels `12V 1 Voltage` (1250), `12V 2 Voltage` (395), `12V 3 Voltage` (1251), `5V VRef voltage` (16), `5V2 VRef voltage` (394, PRO). Error codes 17 "5V overload" and 18 "12V2 missing" exist. [pdf: v1 p4, sport-gen2 p3], [mtune: ecuRealtimeDataDefinitions.xml]
- Power-up order: first connect only +12 V and ground and talk to MTune; add sensors, injectors and ignition one at a time and check each; the ignition switch must cut ECU power; connect a lambda sensor only after its type is set and never with power on; any CAN module must be powered before or with the ECU; the ECU is updated only with all outputs disconnected. [pdf: v1 p14, quickstart p4 p7], [help: can-modules]

## 8. Sensors: 5 V, MAP, EGT, knock, ethanol

- 5 V sensor supply: peak 0.5 A, maximum 150 mA continuous per supply pin (MINI, GEN1 48-pin and PRO supplies 1 to 3). GEN2 5 V on MX1 pin 22 (no current figure anywhere; size it to the GEN1 150 mA [assumed]). PRO also has a configurable 5 to 10 V supply and two 0 to 5 V outputs. [help: wirings-maxxecu_pinout, wirings-maxxecu_gen2_pinout]
- Sensor GND is a separate net from engine ground; on GEN2 shield GND too must never go to chassis or engine. The PDM and the expansion module have their own 5 V and sensor GND: never tie them to the ECU's. A 0-5 V sensor uses 5 V, signal and sensor GND; a two-wire temperature sensor uses sensor GND and a temperature input. Calibrate CLT, IAT and TPS in Inputs, Sensors. [help: wirings-analog_inputs], [pdf: quickstart p7]
- TPS wire G2 doubles as an AIN when e-throttle is on ("AIN on TPS input"). With e-throttle the TPS value is pedal position; read the throttle position from the main throttle position RT values (log: main throttle 1 position 204, pedal backup 207). [help: settings-inputs-ain_on_tps_input, wirings-e-throttle_bodies], [log]
- Internal MAP: GEN1 3 bar boost (400 kPa per V1 handbook), GEN2 550 kPa (4.5 bar). The internal sensor is also the BARO sensor at power-on unless a BARO or external MAP input is set; an external MAP makes the internal one the BARO sensor. A calibration option for the internal MAP and BARO exists (see the release notes). `Internal MAP` is its own real-time value (ID 1649). Dual MAP is possible on ITB engines, one sensor for cam sync and one for load. [help: settings-analog_inputs, settings-advanced-calibration], [mtune: ecuRealtimeDataDefinitions.xml]
- EGT: type K or N thermocouples in a built-in amplifier (RACE 8, PRO 12, GEN2 RACE 8). Thermocouple wire and connectors only (yellow plus, red minus); the tip must be insulated from ground. STREET, SPORT, MINI and GEN2 SPORT, TRACK have none: use an external amplifier into a 0-5 V input (the vendor module gives 4 mV per C, 0 to 1250 C). Error codes 71 to 78 (EGT 1 to 8), 66 to 69 (EGT 9 to 12) and 79 (short circuit). [help: settings-inputs-egt_sensors, wirings-external_egt, wirings-maxxecu_pinout], [pdf: race-gen2 p15], [mtune: ecuRealtimeDataDefinitions.xml]
- Knock: two inputs (knock 1 and 2 and a knock ground), Bosch 0261 231 046 or similar two-wire sensors, not polarity sensitive; one-wire Nissan, Toyota and GM sensors are not supported. Built in on RACE, GEN2 RACE and PRO REV10 and later; the GEN2 SPORT and TRACK PDFs and pin tables also have two knock inputs. Knock frequency falls with bore (11 to 12 kHz at 50 mm, 2.8 to 3 kHz at 200 mm). [help: advanced-built_in_knock_control], [pdf: sport-gen2 p3, track-gen2 p11]
- Ethanol sensor (GM/Continental): pulse (digital) input, not a GEN2 AIN; reads 85 % and 0 C with no sensor, 125 C with wrong polarity (flip the active level). On an error it keeps the last value and uses E85 stoichiometry (9.7). [help: wirings-connector_pinouts-ethanol_sensor]

## 9. CAN, wireless, logging and scripting by model

- CAN 1 has a built-in 120 ohm resistor on all models. GEN1 PRO CAN 2 has no termination; fit about 120 ohm outside. GEN2 CAN 2 has a selectable resistor. The MTune setting `CAN1 Termination Enable` / `CAN2 Termination Enable` (since 1.150, default 1) is documented for GEN2 only but exists in GEN1 tunes. GEN2 REV1 and 2 drop the resistor when the ECU is off. The expansion module has none; the PWM module comes with an external one. Bitrate 500 kbit for MaxxECU modules and most OEM protocols; restart the ECU after changing it. [pdf: race p1, pro p4, race-gen2 p8 p15, expansion p1], [help: settings-can-settings], [mtune: ecuSettingsDefinitions.xml]
- Bluetooth (MDash): SPORT, RACE, PRO and GEN2, default PIN 123456. Wi-Fi (MTune): GEN2 only, default 172.23.45.1; USB and Wi-Fi are exclusive. [help: settings-configuration-bluetooth]
- Internal logging: V1 up to 100 Hz; GEN1 REV7+ 118 channels (quick start says 144) at up to 1000 Hz; GEN2 TRACK and RACE all values or up to 170 selected; GEN2 SPORT PDF 4 GB at 1000 Hz, 2000+ channels. At most 16 log files (8 on the V1). Logs under about 10 s may be empty (4 K per write). [help: settings-configuration-ecu_logging_settings], [pdf: quickstart p3, sport-gen2 p3]

## 10. Wideband lambda

- Internal controller: STREET, SPORT, V1, RACE (one), PRO (two), GEN2 SPORT (one), TRACK and RACE (two). MINI has none; use an external 0-5 V controller on AIN 3 or 4 or a CAN module. Supported sensors: Bosch LSU 4.2, 4.9 (GEN1 REV9+, GEN2), 5.2 (GEN2 only). NTK sensors need an external CAN or 0-5 V controller. [help: wirings-lambda_sensors, settings-inputs-lambda_sensor], [pdf: quickstart p3]
- Sensor data: LSU 4.2: warm-up 16 s, lambda 0.45 to 1.7, step response 200 ms, rugged, recommended for most uses. LSU 4.9: 8 s, 0.35 to 1.7, 150 ms, fragile, not for engines with big backfires. LSU 5.2: 4.5 s, 0.35 to 1.7, 60 ms, rugged, recommended for GEN2. Bosch 4.9 and 5.2 work on very rich methanol. Bosch part numbers (PDFs): LSU 4.2 0 258 007 057; 4.9 0 281 004 191 or 0 258 017 025; 5.2 0 258 037 010 or 0 258 037 022; the GEN2 RACE kit ships the 5.2. [help: wirings-lambda_sensors], [pdf: race-gen2 p10, race p1]
- Select the sensor type in MTune before connecting; a wrong type damages the sensor. Never connect or disconnect it with the power on. Sensor type in Inputs, Lambda sensor; the page lists only LSU 4.2 and 4.9 for the internal controller. Calibration: default automatic (reads the factory resistor) or manual free-air; a 2021 calibration curve is the default for new tunes and shifts the readings slightly from the legacy one. [pdf: quickstart p7], [help: settings-inputs-lambda_sensor]
- Pin tables and the LSU 4.2 heater-pin conflict (neither colours nor drawings settle it; the heater is a resistor and polarity does not matter, the pair must only land on the heater leads): [pinouts.md](pinouts.md) section 11. Heater drive: GEN1 heater minus is a low-side output shared with GPO 9 (or GPO 10 for sensor 2); GEN2 heater minus shares GP out 7 (sensor 1) and GP out 8 (sensor 2); the heater plus comes from the ECU supply. [help: wirings-maxxecu_pinout, wirings-maxxecu_gen2_pinout]
- Warm-up options: with the ECU (valid in 10 to 15 s), with engine start (cranking; plug-ins that feed the LSU from the fuel pump relay) or delayed. Sensor shutdown 120 s after engine stop by default. Broken-sensor lean error: error code 112 when the sensor reads leaner than a threshold for a time while running. Back-pressure correction (sensor before the turbo, above 0.5 bar) needs a calibrated absolute exhaust pressure sensor. [help: settings-inputs-lambda_sensor]
- CAN lambda: the MaxxECU module (up to 8 extra, LSU 4.2 prewired) and external CAN controllers (AEM X-series, HV Electronics, Link, Motec, ECUMaster, Haltech). Lambda wiring up to 3 m on GEN2. [help: wirings-wbo_can_module, settings-inputs-lambda_sensor], [pdf: sport-gen2 p5]

## 11. E-throttle wiring

- The H-bridge outputs drive the throttle motor: GEN1 RACE and SPORT motor 1 (GPO 11, 12), PRO two bodies; GEN2 H-bridge 1 (GP 13, 14) and 2 (GP 15, 16). Bodies have a main and a backup position sensor: wire both to analog inputs. Pedals have two sensors: wire both to analog inputs; a pedal with one analog and one PWM signal takes the PWM on a digital or pulse input. Use the lowest numbered AIN: a lower AIN has higher priority (AIN 5 before AIN 10). With e-throttle active, "TPS" is the pedal position. [pdf: race p2], [help: wirings-e-throttle_bodies, wirings-e_pedals, wirings-gpo]
- Power-hungry bodies (BMW S54): paralleling all four H-bridge outputs is recommended; the help gives GPO 12 and 14 to motor plus, GPO 11 and 13 to motor minus (GEN1 numbering; GEN2 numbering is not given; on the PDM the same sentence is copied into the Output 3-8 modes page but the PDM must not be paralleled). [help: wirings-engine_specifics-bmw_s54]
- Some bodies output a backup that reaches 100 % at 50 % main (Ford Barra FG/FGX 2008 to 2016, Coyote 2011 to 2014): set the backup sensor output type to Nonlinear (table), called "backup vs. main table" on the body pages (the other choice is Linear). GM 12678223 uses SENT on DIN 1 (SENT1) or DIN 2 (SENT2), GEN1 only. [help: wirings-e-throttle_bodies, input_functions-sent_protocol_input]
- Throttle body and pedal pin-outs (verified against the help page only) are in [pinouts.md](pinouts.md) section 13. Unknown body: the two pins at 0.1 to 10 ohm are the motor; of the rest the two with nearly constant resistance (1 to 10 kohm) are 5 V and ground; the two left are main and backup (not for active-circuit bodies). [help: wirings-e-throttle_bodies]

## 12. Plug-in and terminated harness products

- Plug-in GEN1 adapters take the OEM ECU connector and fit V1, RACE or PRO (STREET with rewiring); plug-in GEN2 adapters (BMW M54 MS43, Audi ME 7.1 / 7.1.1 / 7.5, Volvo S60 ME70) fit GEN2 RACE and TRACK only. Each page maps OEM pins to MaxxECU outputs (M54: six injectors on INJ 1 to 6, six ignition on IGN 1 to 6 through an IGBT, e-throttle on GPO 13 and 14); a plug-in uses connector 1 only, extra harnesses add connector 2 (RACE) or 2 to 4 (PRO). [help: wirings-plugin_ecu-solutions, wirings-plugin_gen2, wirings-pluginecu-toyota_supra_2jz, wirings-plugin_gen2-bmw_m54_ms43]
- Adapter revisions change the pin map (Corvette C6 E38: some functions only on REV2 or REV3; Nissan S14 76-pin REV1 and REV2; Audi A4 AEB: REV2 only, no e-throttle). Terminated harnesses (BMW M50, GM LS, Toyota 2JZ, Volvo T5): unmarked is REV1; the 2JZ REV1 pin-out is mirrored (trust the wire labels); some GM LS harnesses mislabel e-pedal AIN 5 and 8 and 16-pin AIN 6 and 7. [help: wirings-pluginecu-chevrolet_corvette_c6_e38_ecm, wirings-pluginecu-nissan_s14_sr20_76_pin, wirings-pluginecu-audi_a4_aeb, wirings-terminated_engine_harness-toyota_2jz, wirings-terminated_engine_harness-bmw_m50, wirings-terminated_engine_harness-gm_ls]
- GM LS harness (RACE only): INJ 1 to 8, IGN 1 to 8, one LSU 4.2 plus a CAN lambda module; GEN III and GEN IV differ in knock sensors, cam position and crank connector. Feeds: wire A ignition +12 V (20 A fused), wire G ECU +12 V (15 A fused). Base maps: folders Plugin, PluginV1, GEN2 Plugin, TerminatedHarness. [help: wirings-terminated_engine_harness-gm_ls], [maps: BaseMaps]

## 13. Noise and interference

- The ignition system is the main source; induced pulses read as false trigger signals. The vendor puts non-resistor spark plugs behind about 90 % of its cases (a resistor plug has more than 500 ohm between terminal and electrode). Others: low-resistance leads with non-resistor plugs, a trigger sensor in a distributor next to a high-energy ignition, grounding faults. [help: information-noise_interference_problems]
- MTune 1.70 and later store a warning and error code 19 ("EMI detected") when interference is high; Advanced, Filters/Error codes, "Disable EMI warnings" turns it off. Severe interference also hits the internal MAP sensor, so find the source first. [help: information-noise_interference_problems], [mtune: ecuRealtimeDataDefinitions.xml]
- Wiring practice: trigger signals on shielded twisted wire, shields grounded only at the ECU, sensor ground separate, ignition grounded at the cylinder head, 10 uF capacitor near the coil if needed. [pdf: race p1, race-gen2 p8]

## 14. Conflicts between the sources

- H-bridge continuous current: 5 A (help GEN2 pin page, Output modes page, SPORT PDF) against 10 A (RACE and TRACK PDFs, expansion module PDF). Design for 5 A; measure the current under load before going higher.
- GEN2 ground total: 45 A (help) against 30 A (SPORT PDF). Design for 30 A.
- Pulse input: pull-up 1.0 kohm (help) against 2.5 kohm (tooltip); maximum frequency 25 kHz (help) against 30 kHz (GEN2 PDFs); GEN1 digital inputs 10 kHz.
- GEN1 low-side GPO: 2 A (help table) against 1.5 A (diagrams, V1 handbook). +12 V GPO: 4 A (help) against 2 A (RACE PDF) and 1.5 A (PRO PDF). Design for 1.5 A on GEN1.
- Injector current: "10 A peak, 5 A continuous" (injector wiring page) against "8 A, REV6/7+" (fuel settings, V1 handbook); injectors per output: any number up to 10 A peak and 3.5 A hold, against 2 per output for peak and hold. The conservative reading is 8 A peak per GEN1 output and 2 peak and hold injectors per output.
- Flyback 30 V (pin pages, PDFs) against 35 V for "High" (Output modes page). Knock: the help names RACE, GEN2 RACE and PRO REV10, the GEN2 SPORT and TRACK PDFs also show knock inputs. Wi-Fi, "log all values", 12V 2 and 12V 3 settings: the help names TRACK and RACE, the SPORT PDF lists them (treat SPORT as having them).
- Logging channels 118 (help, REV7+) against 144 (quick start). Analog sampling GEN1 AIN 1 to 4 at 1 kHz, 5 to 12 at 100 Hz (help); GEN2 2 kHz.
- LSU 4.2 heater pins 3 and 4 (pinouts.md section 11). The settings page lists only LSU 4.2 and 4.9 while GEN2 ships LSU 5.2.
- CAN termination setting: documented as GEN2 only, stored in GEN1 tunes. MX3 H-bridge 2 wires are 1.0 mm2 with 20 AWG; the expansion module 12 V pins 1.5 mm2 with 20 AWG.

## Flaws to look for

- A low impedance injector on MINI or STREET without the series resistor; the peak and hold driver on for a high impedance injector or off for a low one. [help: settings-fuel-fuel_inj_general]
- Peak current well above the injector maker's figure (the setting allows 10 A), or the peak and hold driver left at its default of off with a low impedance injector (`Fuel Injdrv Use PHDriver` 0, peak 3000 mA, hold 1000 mA in the default tune). [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save]
- GEN2 ignition output in switch-to-ground mode on a coil, or the 12 V ignition voltage selected for 5 V coils. [help: settings-outputs_modes]
- Loads above the GPO limit (a fuel pump on a GPO instead of a relay), or a solenoid that wants low flyback left at the default. [help: wirings-gpo, wirings-flyback_diodes]
- Only 12V 1 wired with more than 10 A on 12 V outputs; 12V 3 set as ECU supply; no fuse per supply pin. [help: settings-inputs-ecu_supply], [pdf: sport-gen2 p5]
- Sensor ground tied to the engine; knock wired on a PRO older than REV10; LSU type selected differently from the sensor; LSU 4.2 wiring order reused for an LSU 4.9. [pdf: quickstart p7, pro p4]
- EMI warning disabled with non-resistor plugs fitted. [help: information-noise_interference_problems]
- An e-throttle backup sensor wired to a high-number AIN, or the backup type left at Linear on a body whose backup saturates at 50 % of main. [help: wirings-e_pedals, wirings-e-throttle_bodies]
- A tune from one hardware type loaded into another keeps assignments to outputs and inputs the target lacks. [maps: EcuHWType]
- GEN1 STREET tune with GPO 4 to 7, IGN 7 or 8, INJ 7 or 8 assigned: the pins do not exist. [help: wirings-maxxecu_pinout]
