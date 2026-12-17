# MaxxECU: PDM20 and CAN modules

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What the PDM20 is
- 2. Outputs, pins and current limits
- 3. Inputs and the 5 V supply
- 4. Power, ground and wire rules
- 5. Per-output settings: max current, retry, undercurrent, soft start
- 6. General settings, supply, low power mode
- 7. Output functions and input functions
- 8. Lights, wipers, washer, starter, actuators
- 9. CAN link, dual PDM, firmware
- 10. Faults and error codes
- 11. Hardware revisions
- 12. Expansion module
- 13. PWM module and other CAN modules
- Flaws to look for

Pin numbers for the ECU are in [pinouts.md](pinouts.md); electrical rules for the ECU are in [hardware.md](hardware.md).

## 1. What the PDM20 is

- A power distribution module with 20 outputs, 7 raw analog or digital inputs, a 5 V sensor supply and a CAN link. It is configured from MTune through the ECU: the ECU is the CAN-USB adapter for the PDM, and the PDM works only with a MaxxECU. [help: settings-pdm]
- Outputs have current sensing, current limiting and fault handling. Outputs 3 to 8 are H-bridges (12 V or ground) and have current sensing for motor end-stop detection. [help: wirings-maxxecu_pdm20, settings-pdm-output_3_8_modes, settings-pdm-actuator_control]
- Maximum total current 230 A. Above 160 A total the PDM20 must be mounted on a larger heat-conducting surface. [help: wirings-maxxecu_pdm20]
- User outputs run inside the PDM even when the ECU is off. Outputs set to "Controlled from the ECU" are off when the ECU is off. [help: pdm_output_functions-pdm_user_outputs, pdm_output_functions-controlled_from_ecu]
- PDM settings live in the tune under the names `PDM1 ...` (a second PDM `PDM2 ...`). The MTune definition file gives the version that added each: output current, supply and Auto Fault Reset from 1.1; undercurrent, soft start and low power mode from 1.125; output default state and output type from 1.133; PDM module ID from 1.151; brake-light strobe from 1.154; actuator control from 1.157. [mtune: pdmSettingsDefinitions.xml]

## 2. Outputs, pins and current limits

Connector 1 is 34-pin (4-1437290-0), connector 2 is 26-pin (3-1437290-7), AMP Superseal 1.0, 58 terminals 3-1447221-3. Each pin carries at most 10 A (help text; the PDF only lists the pins), so a higher output current needs every pin listed for the output: 3 pins for the 25 A outputs, 2 pins for 15 A, 1 pin for 8 A. [help: wirings-maxxecu_pdm20], [pdf: pdm20 p1]

| Output | Max A | Connector, pins | Type |
| --- | --- | --- | --- |
| OUT 1 | 25 | 1: 1, 10, 18 | +12V; default ECU power |
| OUT 2 | 25 | 1: 2, 11, 19 | +12V |
| OUT 3 | 25 | 1: 3, 12, 20 | H-bridge (+12V or GND) |
| OUT 4 | 25 | 1: 4, 13, 21 | H-bridge |
| OUT 5 | 25 | 1: 5, 14, 22 | H-bridge |
| OUT 6 | 25 | 1: 6, 15, 23 | H-bridge |
| OUT 7 | 25 | 1: 7, 16, 24 | H-bridge |
| OUT 8 | 25 | 1: 8, 17, 25 | H-bridge |
| OUT 9 | 15 | 2: 1, 8 | +12V |
| OUT 10 | 15 | 2: 2, 9 | +12V |
| OUT 11 | 15 | 2: 3, 10 | +12V |
| OUT 12 | 15 | 2: 4, 11 | +12V |
| OUT 13 | 15 | 2: 5, 12 | +12V |
| OUT 14 | 15 | 2: 6, 13 | +12V |
| OUT 15 | 8 | 2: 7 | +12V |
| OUT 16 | 8 | 2: 19 | +12V |
| OUT 17 | 8 | 2: 26 | +12V; default "always on" (ignition key feed or keypad supply) |
| OUT 18 | 15 | 1: 33, 34 | +12V |
| OUT 19 | 8 | 1: 9 | +12V |
| OUT 20 | 15 | 1: 31, 32 | +12V |
| GND | | 1: 26, 27, 28, 29, 30 | PDM ground; wire all five to chassis |

[help: wirings-maxxecu_pdm20], [pdf: pdm20 p1]

- The table was compared pin by pin between the help page and the PDF drawing (rendered page); they agree for all 20 outputs, ground, inputs, CAN and 5 V.
- Parallel outputs of the same function: up to 4 outputs can share one function, which adds their current (2 x 20 A for 40 A). Different ratings can be mixed, but the sharing is not exact: do not plan 40 A on a large plus a small output, keep it under 35 A. Outputs set to H-bridge mode must not be paralleled (the same help page also repeats the ECU's S54 advice to parallel e-throttle outputs; that sentence is for the ECU H-bridges, not the PDM). [help: settings-pdm-output_functions, settings-pdm-output_settings, settings-pdm-output_3_8_modes]
- The help also says an output in H-bridge mode must not be used to drive ordinary electrical loads. Use the 12V driving mode for ordinary loads. [help: settings-pdm-output_3_8_modes]
- Output type on 3 to 8 (MTune, PDM, Output 3-8 modes; tune `PDM1 OutputType 3` and so on): 12V driving, H-bridge, or 12V driving with wiper park grounding (grounds the output when the wipers are off to lock their position). The default is 0, which is the plain 12 V mode [inferred]. [help: settings-pdm-output_3_8_modes], [mtune: default.MaxxECU-save]
- MTune shows per output: pin, function, description, current in amps, duty 0 to 100 %. [help: settings-pdm-output_functions]

## 3. Inputs and the 5 V supply

| Pin (connector 2) | Input | Note |
| --- | --- | --- |
| 14 | AIN RAW 1 (0 to 24 V) | default Ignition key (key in) |
| 15 | AIN RAW 2 | |
| 16 | AIN RAW 3 | |
| 17 | AIN RAW 4 | |
| 20 | AIN RAW 5 | |
| 21 | AIN RAW 6 | |
| 22 | AIN RAW 7 | |
| 23 | +5 V sensor supply | separate from the ECU 5 V |
| 24 | sensor ground | keep apart from ECU sensor ground |
| 18, 25 | CAN L, CAN H | |

[help: wirings-maxxecu_pdm20], [pdf: pdm20 p1]

- Each of the seven inputs works as a digital switch input with the pull-up enabled (15 kohm to battery voltage) or as an analog input. Input impedance is 115 kohm without pull-up, analog sample rate 1000 Hz. [help: wirings-maxxecu_pdm20, settings-pdm-input]
- The PDM sends its real-time data to the ECU at 20 Hz in the default PDM-to-ECU protocol; faster values need User CAN outputs. Custom analog sensors on the PDM must be calibrated in the PDM input settings and sent to the ECU by CAN, where a CAN input receives them. [help: settings-pdm-input]
- Digital input options per input: function, up to three functions with a latch (push on, push off; long push; step through 2 or 3 functions), active level. Tune names `PDM1 DIN PinFunc N`, `PDM1 DIN Latch N`, `PDM1 DIN ActiveLevel N`, `PDM1 DIN PullUp N`; analog `PDM1 Input N AIN Class`, `PDM1 Input N Filter`, `PDM1 Input N MinVoltage`, `PDM1 Input N MaxVoltage`. [help: settings-pdm-input], [mtune: pdmSettingsDefinitions.xml]
- Ways to switch an input: to ground with the pull-up on, to 12 V from a non-PDM source, to 12 V from a PDM output set to always on, or to the PDM 5 V output. These are also the ways to wake the PDM from low power mode. [help: settings-pdm-settings], [pdf: pdm20 p2]
- If the PDM 5 V reference feeds a sensor, use the PDM sensor ground for it. Do not mix the PDM 5 V or sensor ground with the ECU's. [pdf: pdm20 p2]
- An output set to Disabled can be read as a voltage in a user output setup. [help: pdm_output_functions-disabled]

## 4. Power, ground and wire rules

- The PDM ground pins (connector 1 pins 26 to 30) carry the flyback pulses of PWM-controlled loads and the PDM's own supply and capacitor current. Wire all five to chassis ground, at most 300 mm from the PDM. [pdf: pdm20 p2]
- PWM-controlled loads need star grounding: each load's plus and minus wire twisted together, load ground returned to the PDM ground point. On/off loads can be grounded anywhere. [pdf: pdm20 p2]
- Battery disconnect switch and main fuse rated 200 A (300 A for larger engine starters). [pdf: pdm20 p2]
- The ECU is fed from OUT 1 (ECU supply). [pdf: pdm20 p1, p2]
- Wire current rating, thin-wall (TXL, R2) versus regular (RK, RKUB) wire; wire in an engine loom or a heavily loaded loom needs more area than shown: [pdf: pdm20 p2]

| mm2 | Thin-wall A | Regular A |
| --- | --- | --- |
| 0.5 | 11 | 5 |
| 0.75 | 14 | 7.5 |
| 1 | 16 | 10 |
| 1.5 | 21 | 15 |
| 2.5 | 29 | 25 |
| 4 | 39 | 30 |
| 6 | 50 | 40 |
| 8 | 60 | 50 |
| 10 | 70 | 60 |
| 16 | 90 | 80 |

- The V1 handbook prints a similar table that differs: thin-wall 0.5 mm2 10 A, 1 mm2 15 A, 1.5 mm2 20 A, 4 mm2 40 A (PDM table 11, 16, 21, 39); regular 2.5 mm2 20 A against 25 A, 10 mm2 70 A against 60 A. Where the two differ, use the lower figure. [pdf: v1 p10]

## 5. Per-output settings: max current, retry, undercurrent, soft start

MTune: PDM, Output settings. [help: settings-pdm-output_settings]

- Max A: the current limit and the overcurrent fault threshold. Tune `PDM1 PinCurrent N`, range 1 to 30 A in 0.01 A steps, for every output, whatever its hardware rating (a 25 A output takes at most 25 A, an 8 A output 8 A). If an output is overloaded it turns off; the time to shut-off depends on the overload size, from about one minute down to 0.001 s, so a small overload can run for a long time. [help: settings-pdm-output_settings], [mtune: pdmSettingsDefinitions.xml]
- Overcurrent reset (retry logic): after a fault the output turns off, then retries after "Overcurrent reset (retry time)" seconds, up to "Overcurrent reset (retry count)" times; when the retries are used up it stays off until a manual fault reset, the Reset PDM faults input, or a power cycle that resets the fault code (main 12 V or the ECU supply, depending on settings). Automatic fault reset (section 6) also restores the retry counters when the ECU turns on. The retry settings are probably the per-output byte `PDM1 FaultReset N` (0 to 255, since 1.1; 0 in 88 base maps, 51 = 0x33 in 77, so probably two packed 4-bit values [inferred]); the numbers are not in the help. [help: settings-pdm-output_settings, settings-pdm-settings], [mtune: pdmSettingsDefinitions.xml, helpDef.eng.xml], [maps: PDM1 FaultReset 1]
- Undercurrent: a delay before the fault is raised, and a minimum current. The fault threshold is 75 % of the minimum current set; for PWM outputs the minimum is scaled by the duty and no undercurrent fault is raised below 30 % duty. Tune `PDM1 MinPinCurrent N` (0 to 30 A) and `PDM1 UndercurrentMode N` (an option number, 0 in the defaults). [help: settings-pdm-output_settings], [mtune: pdmSettingsDefinitions.xml, default.MaxxECU-save]
- Soft start: a PWM ramp over a set time to limit inrush of heavy fans and pumps. Twisted-pair wiring is needed, as on the wiring diagram. Never use it on electronic loads. Tune `PDM1 Softstart N`; default 0 (off). [help: settings-pdm-output_settings], [mtune: default.MaxxECU-save]
- Defaults in the shipped default tune: Max A 15 A on OUT 1 and 10 A on the others, min current 1 A. A default of 10 A is above the hardware rating of OUT 15, 16, 17 and 19 (8 A), so the limiter would not trip before the output is overloaded. The base maps agree (10 A on nearly every output). The default tune made for GEN2 has all PDM values at 0 (PDM unconfigured). [mtune: default.MaxxECU-save, default2.MaxxECU-save], [maps: PDM1 PinCurrent 15]
- Output default states (MTune, PDM, Output default states): per output, what to do during a CAN failure (on, off, hold) and Force off, which switches a user output off with the ignition. Example: a fan output forced on during CAN failure so the engine cannot overheat. Tune `PDM1 Out DefaultState N`, `PDM1 Out ForceOff N` (the default tune stores 2 for output 3, so the default is not 0). [help: settings-pdm-output_default_states], [mtune: default.MaxxECU-save]

## 6. General settings, supply, low power mode

MTune: PDM, PDM settings. [help: settings-pdm-settings]

- 5 V output activation: always on, or only when the ECU is on. Tune `PDM1 5V Supply Mode`. [help: settings-pdm-settings]
- Automatic fault reset: disabled (reset by input, MTune or power cycle) or clear faults when the ECU is turned on, which also resets error codes and retry counters (a persisting fault trips again). Tune `PDM1 Auto Fault Reset`, default 0 = disabled [inferred]. [help: settings-pdm-settings]
- Force one output to ECU supply: enabled by default. With no output assigned as ECU supply, OUT 1 reverts to ECU supply at boot. If disabled and nothing is ECU supply, the ECU must be powered another way to talk to the PDM. Tune `PDM1 Disable ECUSupply Check`. [help: settings-pdm-settings, settings-pdm-output_functions]
- Constant on mode: the PDM is always on whatever the inputs say; "Ignition on" is kept active. For installations with an external main switch. Tune `PDM1 Force ON`. [help: settings-pdm-settings]
- Low power mode (LPM), tune `PDM1 LPM Mode`, `PDM1 LPM Timeout`, `PDM1 LPM Custom Time` (definition range 20 to 31,536,000, scale 0.1; the help calls it seconds; added 1.152, and before 1.162 the time ran 10 times too short), `PDM1 LPM 5V`, `PDM1 LPM 12V`: [help: settings-pdm-settings, software_releases-1_152, software_releases-1_162], [mtune: pdmSettingsDefinitions.xml]
  - Needs a hardware revision that has LPM (section 11). The PDM enters LPM after a time with no input change and "Ignition on" off: 1 h, 12 h, 1 day, 2 days, custom, or 10 s for testing.
  - In LPM the PDM turns off all outputs, the 5 V supply, CAN and the pull-ups. It wakes within 2 seconds on a change on any PDM input 1 to 7. CAN keypads cannot wake it.
  - To read switches the PDM briefly turns on the 5 V output and the Always on outputs (30 ms every 2 seconds) when "Turn on 5V in LPM" and "Turn on always on outputs in LPM" are enabled.
  - A CAN keypad fed from a plain Always on output flashes its LEDs every 2 seconds in LPM: feed it from "Always on (no wakeup pulse in low power mode)".
  - If a keypad provides Ignition on, a separate switch input (door, brake) must be the wake source.
  - LPM is disabled while the PDM main supply is off; restart the PDM to return to normal mode.
- Current draw: REV4 25 mA powered and 1.5 mA asleep; REV3 70 mA powered and 4 mA asleep; REV2 70 mA at all times. The help quotes 0.6 Ah per day powered against 0.036 Ah per day in LPM (REV4). [help: settings-pdm_version, settings-pdm-settings]
- Keypad wiring in the PDM20 PDF: keypad as ignition on/off without LPM: OUT 1 ECU supply, OUT 17 always on feeding the keypad and AIN 1 (Ignition on); AIN 1 must be tied to +12 V temporarily to power the ECU before the keypad is programmed. With LPM: OUT 16 as Always on (no wakeup pulse) for the keypad, OUT 17 Always on, any AIN as the wake switch. [pdf: pdm20 p2]

## 7. Output functions and input functions

PDM output functions (MTune, PDM, Output functions; tune `PDM1 PinFunction N`, 0 to 255; the help does not give the numbers): [help: pdm_output_functions], [mtune: pdmSettingsDefinitions.xml]

| Function | What it does |
| --- | --- |
| Always on | constant +12 V in normal mode; pulses every 2 s in LPM |
| Always on, no wakeup pulse in LPM | constant 12 V in LPM too, no pulse |
| Controlled from the ECU | an ECU output (Output config, PDM, out N) drives it; off when the ECU is off |
| Direct PDM output control | on while the PDM input "Direct PDM output control" is active |
| Disabled | off; readable as a voltage |
| ECU supply | on with the "Ignition on" input; supplies ECU, injectors, solenoids |
| ECU supply, power hold | as ECU supply, stays on after ignition off for the ECU power hold time |
| ECU auxiliary supply | on with Ignition on; off during firmware updates; ignition and other ECU loads |
| ECU auxiliary supply, power hold | as above, with the power hold time |
| Horn, Light high beam, Light low beam, Lights brake, Lights park | follow the matching input function |
| PDM user outputs | conditions A to E on PDM values (and ECU values when the ECU is on); runs without the ECU |
| Starter motor solenoid | from the Starter input; no ECU needed; the PDM turns off high and low beams and wipers while the starter runs |
| Turn signal left, right | flash at 3 Hz from the turn signal inputs and hazard |
| Turn signal light, constant flashing | blinks at all times at the blink rate; no input |
| Wipers low speed, high speed | from the wiper inputs |
| Windshield washer pump | from the washer input |
| Actuator control | drives two-direction motors between two positions |

- Default tune: OUT 1 has function number 3 and OUT 17 has number 1, which matches the PDF defaults (ECU supply and always on) [inferred]. [mtune: default.MaxxECU-save]
- The ECU can talk to the PDM only when it is powered. Use OUT 1 for ECU supply; OUT 1 is assigned at first PDM start. [help: pdm_output_functions-ecu_supply]
- Power hold needs no extra wiring with the PDM; the extra time comes from the ECU power hold function (Outputs, Power hold). [help: pdm_output_functions-ecu_supply_power_hold]
- ECU functions drive PDM outputs through Outputs, Output config: choose the PDM output and the function (PWM fuel pump, fan PWM). [help: pdm_output_functions-controlled_from_ecu]
- PDM input functions (a wired input, a keypad button or a PDM internal output can trigger them; one active source is enough): Direct PDM output control, Horn, Ignition on, Lights brake, flash to pass, high beam, low beam, park, Main power safety shutdown, No direct function, Reset PDM faults, Starter, Turn signal hazard, left, right, Wipers high speed, low speed, park, Windshield washer, Actuator control. [help: pdm_input_functions]
- Main power safety shutdown: all outputs go off except Always on outputs. The PDM main power must then be off for a few seconds before it restarts. Raises error 91. [help: pdm_input_functions-main_power_safety_shutdown, information-pdm_error_codes_91]
- PDM internal outputs (MTune, PDM, Internal outputs): like the ECU internal output system but they only trigger PDM inputs (and some ECU RT values). Conditions A to E, on and off delay, invert, flash slow or fast, up to two extra PDM input functions. Tune names `PDM1 GPO N ...`. [help: settings-pdm-internal_outputs], [mtune: pdmSettingsDefinitions.xml]

## 8. Lights, wipers, washer, starter, actuators

- Turn signals (MTune, PDM, Turn signal control): stalk or switch (on while active) or momentary buttons (hold over 1 s to latch, one push to cancel); timeout (0 = no limit, range 0 to 3600 s); latch time 0.01 to 1 s; one-touch blink 2, 3 or 4; cancel mode; blink rate 60 to 200 blinks per minute. Hazard is both signals together at 3 Hz; in button mode, holding both inputs over 1 s also gives hazard. Tune `PDM1 Turnsignal Timeout`, `PDM1 Turnsignal LatchTime`, `PDM1 Turnsignal CancelMode`, `PDM1 Blinker Rate`. [help: settings-pdm-turn_signal_control, settings-pdm-turn_signal_blinker, pdm_input_functions-turn_signal_hazard], [mtune: pdmSettingsDefinitions.xml]
- Brake light: engine stall warning (flashes the brake lights after an engine stop, after a minimum runtime of 2 to 3600 s, until restart); strobe brake light with on and off times 0.01 to 1 s and a speed below which the light stays constant. A PDM brake-light signal also sets the ECU brake switch active. Tune `PDM1 Brake Stall Warning Enable`, `PDM1 Brake Stall Warning MinTime`, `PDM1 Brakelight Strobe Enable`. [help: settings-pdm-brake_light_settings, pdm_output_functions-light_brake], [mtune: pdmSettingsDefinitions.xml]
- Low beam: with no input configured the lights come on when the engine runs and go off 60 s after it stops (ignition on). Park lights: with no input configured they come on when the ECU is powered. [help: pdm_output_functions-light_low_beam, pdm_output_functions-light_park]
- High beam and flash to pass: input type switch or momentary; flash time 0.1 to 3 s, count 2 to 20 (the help examples show three blinks); high beam latch time 0.05 to 3 s. Tune `PDM1 FlashToPass Time`, `PDM1 FlashToPass Count`, `PDM1 Highbeam LatchTime`. [help: settings-pdm-high_beam], [mtune: pdmSettingsDefinitions.xml]
- Wipers: intermittent output (low or high), intermittent time from the park signal, park input delay low and high. With both speed inputs active only the high speed output is on. The park input stops the wipers when it activates. PWM wiper control: frequency 50 to 1000 Hz, low and high duty 0 to 100 %. Tune `PDM1 Wipers PWM Freq`, `PDM1 Wipers PWM Duty Low`, `PDM1 Wipers PWM Duty High`. [help: settings-pdm-wiper_control, settings-pdm-wiper_pwm_control, pdm_output_functions-wipers_high_speed], [mtune: pdmSettingsDefinitions.xml]
- Windshield washer: wipers start with the pump (low or high speed) after an on delay and stop after an off delay; post-wipe after the pump stops has its own mode, delay and runtime. [help: settings-pdm-windshield_washer]
- Actuator control (exhaust cutouts, flaps, wings): an output pair drives a motor open or closed for a set time (0.1 to 600 s) when the control input changes state. Current end-stop detection uses the motor current on a PDM H-bridge (outputs 3 to 8) and stops at a maximum current (0.3 to 15 A); the output stays off until the direction reverses. Tune `PDM1 Actuator N Timeout`, `PDM1 Actuator N Currentlimit Enable`, `PDM1 Actuator N Currentlimit Current`. [help: pdm_output_functions-actuator_control, settings-pdm-actuator_control], [mtune: pdmSettingsDefinitions.xml]
- Starter: for auto-start and interlocks use the ECU Starter motor control function through "Controlled from the ECU". [help: pdm_input_functions-starter]

## 9. CAN link, dual PDM, firmware

- PDM CAN bitrate 500 kbit (default) or 1 Mbit. To change: set it in PDM settings with communication up, change the ECU bitrate, then power-cycle both. Tune `PDM1 CAN BitRate`. [help: settings-pdm-settings]
- PDM ID PDM1 (default) or PDM2 (cannot be changed with two PDMs connected), tune `PDM1 Module ID`. Two PDMs are supported on one bus since MTune 1.151. The second PDM is programmed as PDM2 with PDM1 not on the bus and the ECU on constant power (not fed from the PDM). Ignition on and Main power safety shutdown pass between PDMs automatically; all other PDM-to-PDM signals need User CAN messages. Motec and Grayhill keypads are not supported in dual mode; the Blink Marine backlight is controlled by PDM 1. The PDM needs the bootloader update that MTune 1.151 performs. [help: settings-pdm]
- PDM firmware ships inside MTune. A manual update needs the ECU on PDM OUT 1 as ECU supply (or with power hold) and stable power during the flash. Recovery from a failed update: constant power on ECU and PDM, run the manual PDM update with the firmware file from the MTune folder, and if it fails set both bitrates to 500 kbit. [help: settings-pdm_version]
- ECU-side names: `CANMOD PDM1 Output Func N` (N = 1 to 20) is the output function the ECU sends or uses for PDM output N [inferred from the name]. [maps: CANMOD PDM1 Output Func 1]

## 10. Faults and error codes

- 11 to 30: output overload or short circuit (the output current exceeded Max A). 31 to 50: output current below the minimum (the undercurrent fault). 91: shutdown from the Main power safety shutdown input. The output number is probably code minus 10 or minus 30 [inferred from 20 outputs]. [help: information-pdm_error_codes, information-pdm_error_codes_11, information-pdm_error_codes_31, information-pdm_error_codes_91]
- Reset: the MTune reset codes button or the R key, the Reset PDM faults input, Auto fault reset, or a power cycle. MDash cannot erase PDM error codes. [help: information-pdm_error_codes]
- ECU error code 87 means "CAN: No PDM" in the real-time lookup. [mtune: ecuRealtimeDataDefinitions.xml]
- Real-time channels in the ECU (output N = 1 to 20; MTune shows them as "PDM1 Out N {name} Voltage" and so on): voltage ID 599+N (V), current ID 619+N (A, 0.01 steps, range 0 to 45), state ID 671+N (duty %, lookup -1 = Fault); input voltages 639+N; PDM input voltage 647, PDM 5 V out voltage 648, PDM temperature 649 (C). The log has 675 (out 4) and 688 (out 17), which fits 671+N. Use the current channel to check what an output carries against its pin rating. [mtune: ecuRealtimeDataDefinitions.xml], [log]

## 11. Hardware revisions

- REV2 (prototype): no LPM, 70 mA with all outputs off, use a battery switch for storage. REV3: first LPM, 4 mA asleep, 70 mA powered. REV4: new LPM, 1.5 mA asleep, 25 mA powered. [help: settings-pdm_version]
- MTune shows the PDM firmware version, hardware revision and serial in PDM, PDM version. [help: settings-pdm_version]

## 12. Expansion module

A CAN module with 12 analog inputs, 4 pulse inputs, 2 H-bridges (4 outputs) and 4 switched +12 V outputs, on a connector with the GEN2 MX1 key (kit 2416). [help: wirings-maxxecu_expansion_module], [pdf: expansion p1-2]

| Pin | Function | Pin | Function |
| --- | --- | --- | --- |
| 1 | PULSE 1+ | 18 | AIN 7 |
| 2 | PULSE 2+ | 19 | AIN 8 |
| 3 | PULSE 3+ | 20 | AIN 9 |
| 4 | PULSE 4+ | 21 | AIN 10 |
| 5 | SENSOR GND | 22 | AIN 11 |
| 6 | SENSOR GND | 23 | AIN 12 |
| 7 | CAN L | 24 | SENSOR GND |
| 8 | CAN H | 25 | 12V supply 2 |
| 9 | 5 V sensor supply | 26 | OUT 8 (12 V) |
| 10 | AIN 1 | 27 | OUT 7 (12 V) |
| 11 | AIN 2 | 28 | OUT 6 (12 V) |
| 12 | AIN 3 | 29 | OUT 5 (12 V) |
| 13 | AIN 4 | 30 | OUT 4 (H-bridge 2) |
| 14 | AIN 5 | 31 | OUT 3 (H-bridge 2) |
| 15 | AIN 6 | 32 | OUT 2 (H-bridge 1) |
| 16 | SENSOR GND | 33 | OUT 1 (H-bridge 1) |
| 17 | 12V supply 1 | 34 | power GND (main ground) |

[help: wirings-maxxecu_expansion_module], [pdf: expansion p1-2]

- Supply: 12V supply 1 is the main supply; supply 2 is used if the total load exceeds 10 A. The PDF shows a 10 to 30 A fuse. Pin 34 is "ENGINE GND" in the PDF pin list and "Power GND, main GND" in the help; the diagram draws it to "engine or chassis" with the label "ENGINE GND [MX1:9]" (MX1 numbering, a leftover from the GEN2 drawing). The GEN2 ECU rule is the cylinder head. The module must power on with the ECU (any CAN module must be powered before or together with the ECU). [pdf: expansion p1-2], [help: can-modules]
- Sensors: sensor ground pins 5, 6, 16, 24 are interchangeable and never go to chassis or engine ground. Do not connect the ECU 5 V and the module 5 V; sensors on the module use the module 5 V. Shields are grounded only at the module end, to a sensor ground wire (no shield pin). The module has no built-in CAN termination resistor. [pdf: expansion p1]
- Inputs: each AIN has a selectable pull-up (`Expmod 1 AIN 1 Pullup`, since MTune 1.160); pulse inputs take digital or VR with a selectable 5 V pull-up (`Expmod 1 Pulse 1 Pullup Enable`). Four modules exist in the tune (`Expmod 1` to `Expmod 4`). [pdf: expansion p1], [mtune: ecuSettingsDefinitions.xml]
- Outputs: H-bridge "max 15 A selectable, 10 A continuous", 12 V outputs 5 A. The H-bridge PWM current limit is a configuration byte: 1 = 7.5 A, 2 = 9 A, 3 = 10.5 A, 4 = 12.5 A, 5 = 15 A (tune `Expmod 1 HBridge Current 1`). [pdf: expansion p1], [help: can-expansion_module]
- CAN: default base ID 0x2010, little endian. Base+0 status (H-bridge currents, input digital states); base+3 to +5 input voltages in mV (inputs 1 to 12); base+6 pulse 1 frequency; base+10 to +13 set PWM 1 to 8 (frequency 0 = ignore, duty 0 to 1000 = 0 to 100 %); base+14 on/off mask and data; base+0x10 to +0x16 configuration. Bitrate byte: 0 = 500 kbit, 0x10 = 1 Mbit, 0x20 = 250 kbit; a bitrate change needs the key bytes 0xCC 0xAA, an address change 0xCA 0xAC. The help leaves gaps (status bytes 4 and 5, pulse 2 to 4 frames). [help: can-expansion_module]

## 13. PWM module and other CAN modules

- PWM CAN module: high-current PWM output for fuel pump, fan, water pump, lights. Supply 8 to 24 V, 60 A intermittent, 50 A continuous, -40 to 125 C. Up to four modules; REV3 and later can change the module ID. [pdf: pwm-can p1], [help: can-modules_pwm]
- CAN: output messages (module to ECU) IDs 0x111 to 0x114: temperature (40 = -40 C, 380 = 130 C), current (2048 = 0 A, 4095 = 50 A), error status (0 = OK, 1 = overload). Input messages 0x301 to 0x304: frequency 20 to 1000 Hz, duty 0 to 1000 (= 0 to 100 %), sent at least 10 times a second or the output turns off. [help: can-modules_pwm]
- CAN wiring for modules: twisted 0.5 mm2 (20 AWG), bus length up to 25 m, branches up to 100 mm, 120 ohm termination (supplied); the manual says cables over 3 m do not need it. [pdf: pwm-can p1]
- CAN lambda module (WBO): 4-pin Superseal 1 +12 V, 2 CAN H, 3 CAN L, 4 engine ground; up to 8 extra on one ECU. [help: wirings-wbo_can_module, settings-inputs-lambda_sensor]
- E-throttle, input, output and traction modules are discontinued. [help: can-modules]

## Flaws to look for

- ECU supply not on OUT 1, or no output assigned and "Force one output to ECU supply" disabled: the ECU cannot talk to the PDM. [help: settings-pdm-settings]
- Max A left at the 10 A default on an 8 A output (15, 16, 17, 19), or a continuous load above 10 A per pin: Max A allows up to 30 A on any output, the pins do not. [mtune: pdmSettingsDefinitions.xml], [help: wirings-maxxecu_pdm20]
- Soft start on an electronic load (ECU, gauges). [help: settings-pdm-output_settings]
- H-bridge outputs paralleled, or an H-bridge mode output used as a plain 12 V output. [help: settings-pdm-output_3_8_modes]
- Undercurrent fault set on a PWM load without allowing for duty: the minimum scales with duty and nothing is checked below 30 %. [help: settings-pdm-output_settings]
- Fans or pumps without a default state for a CAN failure. [help: settings-pdm-output_default_states]
- A keypad as the only wake source in LPM, or a keypad fed from a pulsing Always on output. [help: settings-pdm-settings]
- PDM 5 V or sensor ground shared with the ECU's, or PDM ground over 300 mm to chassis. [pdf: pdm20 p2]
- Two PDMs powered together when the second is programmed as PDM2. [help: settings-pdm]
- Expansion module not powered with the ECU, or its 5 V tied to the ECU 5 V. [help: can-modules], [pdf: expansion p1]
