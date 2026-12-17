# MaxxECU: error codes

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Reading and clearing codes
- 2. What to do first for the common codes
- 3. ECU error codes
- 4. PDM error codes
- 5. Where the help disagrees with itself
- 6. Flaws to look for

Read this when a code shows in MTune, MDash or the PDM page. The red "configuration problem detected" label is not a code: see [tune-problems.md](tune-problems.md). Start with section 2 for trigger, lambda, e-throttle and sensor codes. Each row in section 3 gives the meaning in short, what sets the code, what the ECU does when the help says so, and the first thing to check. "Not stated" means the help page says nothing about the ECU action. Do not infer one from the code name. Version history of the code behaviour is in [firmware-versions.md](firmware-versions.md).

## 1. Reading and clearing codes

- ECU codes: MTune Diagnostics page, Error codes. Press the help button on a row for the page. Reset with the Reset codes button or the R key anywhere in MTune [help: information-error_codes, settings-diagnostics-error_codes].
- MDash: long-press the code in the Diagnostics tab to erase it [help: information-error_codes].
- PDM codes: MTune PDM error page, same Reset button. MDash cannot erase PDM codes yet [help: information-pdm_error_codes].
- Codes 221-237 are user-defined by the advanced warning system; the help cannot say why they fired without the tune and a log. The 101-116 page says the same for 101-116 and adds that seeing such a code means the firmware is too old. 111, 112 and 113 are also real codes, see section 5 [help: information-error_codes-101, information-error_codes-221].
- The last code is channel 71 "Last error code" and the count is channel 108 [mtune: ecuRealtimeDataDefinitions.xml]. A digital input function "clear all codes" exists (1.148) [help: input_functions-error_codes_clear_all_codes, software_releases-1_148].
- Codes 214 and 215 say the ECU must be restarted after the code appears. Code 115 stays while the tune is locked to another ECU [help: information-error_codes-214, information-error_codes-215, information-error_codes-115].

## 2. What to do first for the common codes

Trigger (32-39) [help: solutions_and_faq-trigger_problems, information-error_codes-37]:
1. The pages for 33-36 give only a name and a link; they do not say what the ECU does. Look at the signal, not at the code.
2. Trigger oscilloscope (Diagnostics): input voltage, polarity, VR arming voltage, crank and cam swapped. When cranking, start at 200 ms. For a VR sensor the help advises arming at about 50 % of the peak voltage at the current RPM.
3. Trigger logger (Diagnostics): the bars must show the wheel pattern: for 60-2, 57 equal bars, then one about 3 times longer. Spikes, gaps or a pattern that does not repeat mean the input is wrong (arming too high merges teeth, wrong polarity makes the tooth after the gap long). Fix the input before touching the trigger system settings.
4. Live-logger: In Sync must be 1 while cranking and running. 0 means no fuel and no spark. Trigger counter and Home counter must rise.
5. Signal with no zero crossing: an external resistor of about 3 kohm in series with the sensor output. Adaptive cranking tolerances only if the logger shows the compression pattern, never "just in case".
6. Then trigger decoder settings (37, 38, 33, 34) and whether the pattern is supported at all.
7. Code 32 is only the engine stopping. Advanced, Filters/error codes, "hide some trigger errors" (`Ignore Some TriggerErrors`, 1.116) hides sporadic ones, so a tune with it on can show fewer codes than the signal deserves.

Lambda (23-27, 54-57, 112, 191-196, 42) [help: information-error_codes-23, settings-inputs-lambda_sensor]:
1. The help's order: wiring (the pin table for LSU 4.2, 4.9 or 5.2), then the MTune lambda configuration, then replace the sensor and test with a new one, then the ECU driver.
2. Check the output "Internal lambda sensor heater" is assigned and wired to that sensor.
3. Heater and error detection start at the "sensor warmup" choice: ECU startup, engine startup, or a delay table in seconds after the engine counts as started (delay option since 1.133). Check which one is set before judging a cold or heater code [help: settings-inputs-lambda_sensor, software_releases-1_133].
4. 112 means the sensor read leaner than the lean threshold for longer than the delay while running; the ECU sets the code and turns lambda control off. Swap the sensor first (the help says probably bad sensor).
5. For 42 (lean power cut) check the sensor and the logged lambda first, then fuel pump, filters and injectors (the help calls a mechanical fault most common), then boost outside the tuned area.
6. The option "lambda sensor overheating: ignore" (`Lambdareg IgnoreOverheat`) suppresses the lambda over-temperature code (which of 27, 57 or 195 is [assumed]) [help: settings-advanced_filters_error_codes] [mtune: helpDef.eng.xml].

E-throttle (14, 61-65) [help: settings-ethrottle-throttle_control, information-error_codes-61]:
1. Any e-throttle code switches all e-throttle outputs off and the body goes to its spring rest position. Idle is a bit high; no other limit is applied.
2. 61, 64 (throttle) and 62 (pedal): main and backup disagree. Read RealTime "Throttle position sensor error" and "Pedal position sensor error" while moving the pedal slowly: [assumed] a constant offset points to calibration or the allowed error (`DBW TPS Backup Allowed Error`, `DBW FPS Backup Allowed Error`, 10 in the default tune, range 0-25), a jump points to wiring.
3. Sensor error delay `DBW ErrorTime Sensor` (default 0.1 s) covers floating inputs, shorts and main/backup mismatch.
4. 63, 65: the body did not reach the target. The help names a blocked throttle, wiring problems and incorrect settings as causes. `DBW ErrorTime Target` default 1 s (the help says it can drop to 0.5 s or less once tuned); `DBW Position Error Threshold` (1.162, default 30, range 2-50) is the allowed deviation.
5. 14 is the built-in driver: supply under 5 V briefly, over 175 C, over 9 A per channel, or shorted motor outputs. Check motor wiring and supply first.
6. "Disable TPS and pedal errors" (`DBW Disable TPSFPS Errors`) turns the checks and the safety off.

Sensors (11, 12, 13, 17, 28, 29) [help: information-error_codes-11]:
1. Unplug the sensor and read the raw input in Analog inputs: IAT and CLT should read about 5 V, TPS about 0 V.
2. The sensor ground goes to Sensor GND, never engine ground. This is the first check on pages 11, 12, 13 and 19.
3. Then the wiring to the right input (CLT page: Sensor GND and the CLT input, two wires; TPS three wires).
4. Code 12 switches the engine fan on. With no input channel updating coolant the ECU assumes 125 C (since 1.161; it was 70 C), which looks like a hot engine. A failed CLT with the fail-safe on reads 30 C ([protection.md](protection.md) section 8).
5. CLT, IAT and TPS errors are delayed at startup since 1.136. Custom fail-safe voltage thresholds for IAT and CLT exist (`IAT Custom Failsafe Min Volt` and the CLT/Max variants) [mtune: helpDef.eng.xml].
6. 17 (5 V output): unplug all 5 V sensors, clear, see if it returns; then read the 5 V reference.
7. 29 is checked once at power on: MAP 40 kPa or lower with the engine off. About 100 kPa is normal. A frozen reading means a clogged or stuck sensor; also check that no AIN is set as external MAP.

## 3. ECU error codes

| Code | Meaning | What sets it | ECU action | First checks | Marker |
|---|---|---|---|---|---|
| 11 | IAT sensor | Intake air sensor open or shorted | Not stated | Two-wire sensor: one pin to Sensor GND (not engine ground), one to the IAT input. Unplugged input reads about 5 V | [help: information-error_codes-11] |
| 12 | CLT sensor | Coolant sensor open or shorted (the body text says "throttle"; see section 5) | Engine fan output is switched on as a fail-safe | Two-wire sensor on Sensor GND and the CLT input. Unplugged input reads about 5 V. With no coolant input updating, the ECU uses 125 C since 1.161 | [help: information-error_codes-12] |
| 13 | TPS error | Throttle position sensor open or shorted. Not for e-throttle | Not stated | Three wires: Sensor GND, +5 V, signal. Unplugged signal reads about 0 V | [help: information-error_codes-13] |
| 14 | E-throttle overtemperature or short | Supply dips below 5 V briefly; driver above 175 °C; motor over 9 A per channel; motor outputs shorted | Not stated on page (codes 61-65 disable e-throttle outputs) | Motor wiring for shorts; supply voltage; driver temperature. 1.113 changed the +5 V reference sensitivity because it sometimes caused this code | [help: information-error_codes-14, software_releases-1_113] |
| 15 | VVT position sensor | Invalid cam position while running, with a position sensor or VVT control enabled | Not stated | Trigger pattern, wiring and base tune. On a non-VVT engine, remove the VVT output or sensor input that is enabled | [help: information-error_codes-15] |
| 16 | VVT control | Cam cannot reach its target | Not stated | VVT settings page | [help: information-error_codes-16, settings-vvt] |
| 17 | 5 V output | 5 V supply shorted or overloaded | Not stated | Unplug all 5 V sensors, clear, see if it returns. Check the 5 V reference is about 5 V | [help: information-error_codes-17] |
| 18 | 12V2 missing (PRO only) | Power supply 2 has no +12 V | Not stated | Feed +12 V to the 12V2 input (harness 3) when many outputs are used. Warning can be disabled (`Supress 12V2 Warning`, 0 by default), see section 6 | [help: information-error_codes-18, settings-advanced_filters_error_codes] [mtune: default.MaxxECU-save] |
| 19 | EMI detected | Interference level above the internal limit (added in MTune 1.70) | Not stated. Help warns it can also affect internal sensors such as MAP | Resistor spark plugs (over 500 ohm; the page says non-resistor plugs were the cause in 90 % of the trigger disturbances it has seen); low-resistance leads; trigger sensor in the distributor near HT leads; grounding; Sensor GND wired to engine ground. Warning is `Supress EMI Warning`, 0 by default | [help: information-error_codes-19] [mtune: default.MaxxECU-save] |
| 21 | Invalid fuel/ignition mode for trigger | Sequential injection without a home or cam signal. Sequential on crank-only is not possible | Ignition or fuelling stopped (whichever is wrong). Engine will not start | Add the cam or home signal, or select a non-sequential mode | [help: information-error_codes-21] |
| 22 | Wrong cylinder count for mode | Wasted spark on 5 cylinders and similar | Ignition and fuelling stopped. Engine will not start | Match the ignition or fuel mode to the cylinder count | [help: information-error_codes-22] |
| 23 | O2 sensor, reference / invalid reference voltage (sensor 1) | Wideband (LSU) sensor reference fault | Not stated | Wiring for the sensor type (see section 5), MTune lambda configuration, sensor, controller. Heater output assigned | [help: information-error_codes-23] |
| 24 | O2 sensor, invalid pump signal (sensor 1) | Pump current signal fault | Not stated | As 23 | [help: information-error_codes-24] |
| 25 | O2 sensor, heating error (sensor 1) | Heater not reaching or holding state | Not stated | As 23, plus the internal heater output assignment | [help: information-error_codes-25] |
| 26 | O2 sensor, too cold (sensor 1) | Sensor element below operating temperature | Not stated | Heater output and wiring; warm-up time for the sensor type | [help: information-error_codes-26] |
| 27 | O2 sensor, too hot (sensor 1) | Sensor element above operating temperature | Not stated | Heater control and wiring | [help: information-error_codes-27] |
| 28 | Flex fuel sensor | No or faulty ethanol sensor signal | Keeps the last ethanol content and uses E85 stoich (9.7) | Digital input active level; live value 85 % and 0.0 °C means no sensor; 125 °C means polarity reversed; pin 2 to Sensor GND only | [help: information-error_codes-28] |
| 29 | MAP sensor | Checked at power-on only: MAP at or below 40 kPa with engine off | Not stated | About 100 kPa is normal with engine off. A value that does not move means a stuck or clogged sensor. Check no AIN is set to external MAP | [help: information-error_codes-29] |
| 32 | Trigger timeout | Trigger signal stopped | Not stated. Help says this is the normal engine-stop case | Trigger problems page | [help: information-error_codes-32, solutions_and_faq-trigger_problems] |
| 33 | Too few trigger teeth before the sync signal | Name only; page has no detail | Not stated | Section 2 trigger steps, then decoder settings | [help: information-error_codes-33] |
| 34 | Too many trigger teeth before the sync signal | Name only; page has no detail | Not stated | As 33 | [help: information-error_codes-34] |
| 35 | Trigger signal too early | Name only. 1.154 loosened internal thresholds on several systems to cut false 35 and 36 | Not stated | Section 2 trigger steps | [help: information-error_codes-35, software_releases-1_154] |
| 36 | Trigger signal too late | Name only. A GEN2 bug that gave random 36 was fixed in 1.159 | Not stated | Section 2 trigger steps | [help: information-error_codes-36, software_releases-1_159] |
| 37 | Trigger/CAM pattern not found | Expected pattern not seen, or pattern not supported | Not stated | Decoder settings; capture the trigger signal | [help: information-error_codes-37, settings-inputs-triggers] |
| 38 | Trigger/CAM pattern expected | Same page text as 37 | Not stated | As 37 | [help: information-error_codes-38] |
| 39 | No cam signal or wrong pattern | Unsynchronised start on and no cam signal within the window. Page and settings help say 3 s; release 1.144 says 6 s | Runs 360-degree fuelling (and wasted spark) until the cam is seen. Then it stops or keeps running, depending on the unsync option ("stops if cam is missing" or "keeps running") | Cam sensor and pattern. VVT and knock do not work without cam sync. Stopping the engine from a digital input gave a false 39 before 1.143 | [help: information-error_codes-39, settings-inputs-triggers, software_releases-1_144, software_releases-1_143] |
| 41 | Boost limit activated | Boost above the boost limiter setting | Fuel or ignition cut, as set in `BoostCut Enable`; reactivates below a TPS setting or a TPS change | Log the boost; wastegate hoses; boost pipe leak test | [help: information-error_codes-41, settings-limits-boost_cut] |
| 42 | Lean power cut | Engine ran leaner than the lean power cut settings allow | Power cut per lean power cut settings. False activations fixed in 1.114, 1.115 and 1.146 (during a shiftcut); an unspecified fix in 1.149 | Lambda sensor (help lists it first). Then fuel pump, filters and injectors: the help calls a mechanical lean fault the most common cause. Then boost outside the tuned area | [help: information-error_codes-42, settings-limits-lean_power_cut, software_releases-1_149] |
| 43 | EGT power cut | EGT above the EGT power-cut setting | Power cut per EGT power-cut settings | EGT probe and thresholds | [help: information-error_codes-43, settings-limits-egt_power_cut] |
| 44 | Warning system level 1 | Level 1 of the advanced warning system reached | Per advanced warning outputs | Which channel fired (see logs) | [help: information-error_codes-44, settings-limits-advanced_warning_outputs] |
| 45 | Warning system level 2 | Level 2 reached | Per advanced warning outputs | As 44 | [help: information-error_codes-45] |
| 46 | Low oil pressure cut | Oil pressure cut function active. Older MTune used this number for nitrous | Cut per oil pressure cut settings | Oil pressure sensor and cut threshold. Nitrous has its own real-time value | [help: information-error_codes-46, settings-limits-oil_pressure_cut] |
| 47 | External lambda error | External CAN wideband controller reports error, or the external-lambda-error digital input is active | Not stated | External controller; the input function | [help: information-error_codes-47, input_functions-external_lambda_error] |
| 48 | Overvoltage cut | Battery voltage above 18 V (12 V batteries) or 22 V (16 V batteries) for more than 0.2 s. Setting "Over voltage engine cut", `Voltage Cut Enable`; the default tune holds 18, so on at 18 V (inferred from the option text) | Complete fuel and ignition cut to protect the ECU and vehicle peripherals | Alternator and regulator (assumed). Raising to 22 V only suits a 16 V battery system | [help: information-error_codes-48, settings-advanced_filters_error_codes] [mtune: default.MaxxECU-save] |
| 51 | High load on injector output | Overload current on one or more injector outputs | Not stated | Injector wiring for a short; injector resistance | [help: information-error_codes-51] |
| 54 | O2 sensor, invalid pump signal (sensor 2) | As 24, second sensor | Not stated | As 24 | [help: information-error_codes-54] |
| 55 | O2 sensor, heating error (sensor 2) | As 25, second sensor | Not stated | As 25 | [help: information-error_codes-55] |
| 56 | O2 sensor, too cold (sensor 2) | As 26, second sensor | Not stated | As 26 | [help: information-error_codes-56] |
| 57 | O2 sensor, too hot (sensor 2) | As 27, second sensor | Not stated | As 27 | [help: information-error_codes-57] |
| 61 | E-throttle TPS 1 error | Main and backup TPS of throttle 1 too far apart | All e-throttle outputs off; throttle to mechanical rest. No other limits. Slightly high idle is expected | Section 2 e-throttle steps: RealTime "Throttle position sensor error", `DBW TPS Backup Allowed Error` | [help: information-error_codes-61] |
| 62 | E-throttle pedal error | Main and backup pedal positions too far apart | As 61 | RealTime "Pedal position sensor error", `DBW FPS Backup Allowed Error`, pedal wiring. A pedal voltage outside its calibrated range by more than the allowed voltage error also sets an error and the safety shutdown (code not named) | [help: information-error_codes-62, settings-ethrottle-pedal_position] |
| 63 | E-throttle position control, throttle 1 | Throttle 1 did not reach its target | As 61 | Blocked throttle, wiring, wrong settings (the page's causes); `DBW ErrorTime Target`, `DBW Position Error Threshold` (1.162) | [help: information-error_codes-63, settings-ethrottle-throttle_control] |
| 64 | E-throttle TPS 2 error | Main and backup TPS of throttle 2 too far apart | As 61 | As 61 for throttle 2. 1.161 fixed an issue in throttle 2 fault detection | [help: information-error_codes-64, software_releases-1_161] |
| 65 | E-throttle position control, throttle 2 | Throttle 2 did not reach its target | As 61 | As 63 for throttle 2 | [help: information-error_codes-65] |
| 66-69 | EGT sensor 9-12 error | Error on the probe (EGT channels 9-12) | Not stated | Probe and cable; cable routed away from exhaust heat | [help: information-error_codes-66, information-error_codes-67, information-error_codes-68, information-error_codes-69] |
| 71-78 | EGT sensor 1-8 error | Error on the probe (EGT channels 1-8) | Not stated | As 66-69 | [help: information-error_codes-71, information-error_codes-72, information-error_codes-73, information-error_codes-74, information-error_codes-75, information-error_codes-76, information-error_codes-77, information-error_codes-78] |
| 79 | EGT sensor shorted to ground | EGT ground circuit shorted | Not stated | If no probe is fitted and the code is set, the EGT circuit is likely damaged | [help: information-error_codes-79] |
| 81 | Water/methanol low level | Low-level digital input active (1 s delay) | Per `MethInj FailMode`: code only, or active boost table 0 and pump off ([fuel-extra.md](fuel-extra.md)) | Tank or bottle level; float sensor | [help: information-error_codes-81, input_functions-water_methanol_injection_low_level_sensor, output_functions-water_methanol_injection] |
| 82 | CAN: no input module | No CAN contact with the input module | Not stated | CAN H and L swapped is the usual cause | [help: information-error_codes-82] |
| 83 | CAN: no PWM module | No CAN contact with the PWM module | Not stated | As 82 | [help: information-error_codes-83] |
| 84 | CAN: PWM module overtemp or overcurrent | PWM module over its temperature or current limit | Not stated | PWM module load and cooling | [help: information-error_codes-84] |
| 85 | CAN: no e-throttle module | No CAN contact with the e-throttle module | Not stated | As 82 | [help: information-error_codes-85] |
| 86 | CAN: no expansion module | No CAN contact with the expansion module. Before 1.160 this meant the old traction module | Not stated | As 82 | [help: information-error_codes-86] |
| 87 | CAN: no PDM module | No CAN contact with the PDM | Not stated | As 82 | [help: information-error_codes-87] |
| 91 | Internal I2C error | Repeated internal I2C faults | Not stated | Contact support | [help: information-error_codes-91] |
| 92 | Internal high temperature | Board over 100 °C with battery above 9 V | Not stated | Mounting away from heat, transmission tunnel | [help: information-error_codes-92] |
| 93 | Internal debug error | Page is empty ("work in progress") | Not stated | None on page | [help: information-error_codes-93] |
| 94 | Slave CPU error (RACE, PRO) | Main CPU cannot talk to the slave CPU | Connector 2 (e-throttle, EGT) does not work; connector 1 works | Manual firmware update, then bootloader, slave CPU and slave bootloader | [help: information-error_codes-94, settings-configuration-manual_firmware_update] |
| 95 | Table CRC error | Memory layout fault in the table store | Not stated | Configuration, Manual firmware update, memory usage, reorganise memory, restart. Then load the default tune and reload the saved one with write | [help: information-error_codes-95] |
| 97 | Hard fault or memory protection | Unexpected CPU operation; firmware or config fault | Not stated | Contact support with the base tune and a short PC log | [help: information-error_codes-97] |
| 98 | Watchdog reset | Watchdog reset | Not stated | Contact dealer; probably replacement unit | [help: information-error_codes-98] |
| 99 | Bootloader error | Bootloader damaged | Not stated | Contact dealer | [help: information-error_codes-99] |
| 101-116 | Warning system, channel high or low | User-defined by the advanced warning system. The page says seeing 101-116 means firmware too old (newer firmware uses 221-237 [assumed]). 111-113 are also fixed codes below | Per the warning settings | Warning settings and a log. Update MTune and firmware | [help: information-error_codes-101, settings-limits-advanced_warning_outputs] |
| 111 | Too many PWM channels | Internal limit of 20 PWM channels reached | Not stated | Reduce PWM outputs | [help: information-error_codes-111] |
| 112 | Lambda sensor too lean | Sensor read leaner than the lean threshold for longer than the error delay while running | Code set and lambda control disabled | Probably a bad sensor (swap it). Enable, threshold and delay: `LeanError Enable`, `LeanError Threshold`, `LeanError Delay` (off in the default tune, since 1.146) | [help: information-error_codes-112, settings-inputs-lambda_sensor, software_releases-1_146] [mtune: default.MaxxECU-save] |
| 113 | User stepper 1 too far from target | Stepper output off its target | Not stated | Stepper motor, its end stops, calibration (assumed) | [help: information-error_codes-113, output_functions-user_stepper_motor] |
| 114 | Hardware verification required (GEN2, firmware 1.160 or newer) | One-time key check not done | Not stated | Get Key Online, then Set Key. Needs internet | [help: information-error_codes-114, software_releases-1_160] |
| 115 | Wrong hardware ID | Tune is locked to a different ECU HWID | Constant 100 % fuel and ignition cut. Engine does not run | ECU lock page. Use the tune on the ECU it was locked to | [help: information-error_codes-115, settings-configuration-ecu_lock] |
| 121-175 | Analog input error | Analog input outside its user threshold | Fail-safe if set on that input. CEL code if set | Input fail-safe min and max voltage thresholds and the raw voltage. Failsafe and error detection exist for all analog inputs since 1.122 | [help: information-error_codes-121] |
| 181-188 | Wideband CAN module X error | No communication with the CAN wideband module (MTune names: W/Lambda 1-8 Err) | Not stated | CAN lambda module wiring and setup | [help: information-error_codes-181, wirings-wbo_can_module, settings-can_lambda_module_setup], [mtune: ecuRealtimeDataDefinitions.xml] |
| 189 | SENT protocol error | SENT device on a digital input has a fault | Not stated | SENT wiring and the input settings | [help: information-error_codes-189, input_functions-sent_protocol_input] |
| 191 | Lambda module, invalid reference voltage | Reference fault in the wideband driver | Not stated | As 23 | [help: information-error_codes-191] |
| 192 | Lambda module, invalid pump signal | Pump signal fault | Not stated | As 23 | [help: information-error_codes-192] |
| 193 | Lambda module, heating error | Heater fault | Not stated | As 25 | [help: information-error_codes-193] |
| 194 | Lambda module, sensor too cold | Sensor below operating temperature | Not stated | As 26 | [help: information-error_codes-194] |
| 195 | Lambda module, sensor too hot | Sensor above operating temperature | Not stated | As 27 | [help: information-error_codes-195] |
| 196 | Lambda module, communication error | Lost contact with the wideband module | Not stated | Wiring and module power (assumed) | [help: information-error_codes-196] |
| 211 | DCT clutch slip, engine cut | Clutch slip above the allowed amount | Engine cut. On by default | Clutch slip settings; do not disable without a reason | [help: information-error_codes-211] |
| 212 | DCT upshift too long | Upshift took longer than allowed | Not stated | DCT warnings page; clutch slip rise at higher power | [help: information-error_codes-212, advanced-bmw_dct-hardware_upgrade] |
| 213 | DCT downshift too long | Downshift took longer than allowed | Not stated | Torque sent during downshift. Throttle blip needed in Sport and Drivelogic 4-6 | [help: information-error_codes-213, settings-dct_control] |
| 214 | No response from external TCU | Lost contact with the external TCU | Restart the ECU | Wiring and TCU power | [help: information-error_codes-214] |
| 215 | No response from shifter (E9x) | Shifter not present at boot | Restart the ECU | Shifter powered at boot; DCT wiring | [help: information-error_codes-215, wirings-bmw_dct_gearbox] |
| 221-237 | Warning system channel 1-16 | User-defined. 221 is CH 1, 222 is CH 2, and so on. No 230 | Per warning settings | As 101-116 | [help: information-error_codes-221] |
| 240 | External TCU code checksum | TCU program not supported | Not stated | TCU firmware version | [help: information-error_codes-240] |
| 241 | External TCU calibration checksum | TCU calibration not supported | Not stated | TCU calibration | [help: information-error_codes-241] |

### Codes with no help page (lookup only)

The MTune definitions give 164 codes for "Last error code" (channel 71). The help pages above cover most. These have a name only: no help page, so trigger and action are not documented. Read the name and check the wiring of that input or module.

| Code | Name in MTune | Note | Marker |
|---|---|---|---|
| 96 | Default firmware | Firmware running its default build. Meaning and action not stated | [mtune: ecuRealtimeDataDefinitions.xml] |
| 122-124, 148, 149, 151-167 | AIN 2-4, AIN 5-6, AIN 7-22 error | Analog input error on that channel. Page 121 covers the range | [mtune: ecuRealtimeDataDefinitions.xml], [help: information-error_codes-121] |
| 125-128 | CAN module temperature 1-4 error | Temperature fault on a CAN module | [mtune: ecuRealtimeDataDefinitions.xml] |
| 129, 131-134 | CAN module AIN 1-5 error | Analog input on a CAN module | [mtune: ecuRealtimeDataDefinitions.xml] |
| 135-139, 141-147 | Traction module AIN 1-12 error | Traction module is discontinued (section 3 of firmware-versions) | [mtune: ecuRealtimeDataDefinitions.xml] |
| 168 | TPS AIN error | Analog TPS input fault | [mtune: ecuRealtimeDataDefinitions.xml] |
| 169, 171-173 | E-throttle AIN 1-4 error | E-throttle analog input fault. Failsafe per code 61 applies (assumed) | [mtune: ecuRealtimeDataDefinitions.xml] |
| 238 | DCT cool down | DCT cool-down state. Meaning and action not stated | [mtune: ecuRealtimeDataDefinitions.xml] |
| 239 | DCT stored TCU errors | TCU has stored error codes. Read the TCU, not the ECU | [mtune: ecuRealtimeDataDefinitions.xml] |

Codes 113, 240 and 241 have pages in section 3. Codes 221-237 are the warning system channels.

## 4. PDM error codes

The MTune definitions have no PDM error-code channel. PDM fault state is per output: channels "PDM1 Out n State" and "PDM2 Out n State" use the lookup `-1=Fault` [mtune: ecuRealtimeDataDefinitions.xml]. The PDM codes 11-30, 31-50 and 91 below come from the help only.

| Code | Meaning | What sets it | PDM action | First checks | Marker |
|---|---|---|---|---|---|
| 11-30 | PDM output overload or short (per output) | Output current above that output's Max A | Output switched off. The time before it shuts off depends on the overload size, from 1 min to 1 ms. Retries after the reset time, up to the retry count. Then latched until manual fault reset or power cycle | Max A against the real load; short in the load wiring | [help: information-pdm_error_codes, information-pdm_error_codes_11, settings-pdm-output_settings] |
| 31-50 | PDM output current too low (per output) | Current below the min current setting | Undercurrent fault after the set delay. Threshold is 75 % of min current, scaled by duty. No faults below 30 % duty | Load disconnected or open circuit; min current setting. Undercurrent faults did not always work before 1.151 | [help: information-pdm_error_codes_31, settings-pdm-output_settings, software_releases-1_151] |
| 91 | System shutdown from shutdown input | Main power safety shutdown input active | All outputs off except those set to always-on | Source of the shutdown input | [help: information-pdm_error_codes_91, pdm_input_functions-main_power_safety_shutdown] |

## 5. Where the help disagrees with itself

- Code 12: the page title says CLT sensor. The body says "throttle sensor". The wiring text is for CLT. Treat the page as CLT.
- Code 38 repeats the text of 37. The index lists 38 under a different name.
- Code 23 is named "Reference short circuit" on the index and "Invalid reference voltage" on its page. Codes 23-27 and 54-57 share the same wiring text, which covers three sensor types: LSU 4.2 (GEN1), LSU 4.9 (rev 9 and later), LSU 5.2 (GEN2 only). The help says NTK sensors are not supported on the internal controller.
- Code 46 was called "Nitrous protection" in older MTune. Nitrous now has its own real-time value.
- Codes 113, 114 and 115 have pages but are missing from the index list.
- Code 86 used to mean the old traction module. Its page says so for versions before 1.160.
- Code 93 has no content.
- 101-116 are called user-defined, yet 111 (too many PWM channels), 112 (lambda too lean) and 113 (user stepper) are fixed codes, and 114 and 115 are hardware codes. On current firmware, 111-115 have the fixed meaning.
- Code 39: the trigger settings page and the 39 page say 3 s without a cam signal; release 1.144 raised it to 6 s. Check the actual behaviour on the firmware in use.
- Code 28: the page says the ECU keeps the last ethanol content on a sensor fault; release 1.124 says the value is set to 0.0 % with E85 AFR. The page still uses 9.7 for E85 stoich.
- The 111 page names the limit as 20 PWM channels. The index does not say which firmware sets it.

## 6. Flaws to look for

When you review someone else's tune or log:

- EMI warning disabled (Advanced, Filters/error codes, Disable EMI warning, `Supress EMI Warning` = 1). The help says not to turn it off before the source is found; strong interference can also disturb internal sensors such as MAP. A missing EMI code on a car with non-resistor plugs is a warning sign.
- 12V2 warning disabled on a PRO (`Supress 12V2 Warning` = 1). The help says to supply +12 V to 12V2 when many outputs are used.
- "Hide some trigger errors" on (`Ignore Some TriggerErrors`): sporadic trigger codes are not shown.
- Lambda over-temperature ignore (`Lambdareg IgnoreOverheat` = 1) or lean-sensor error off (`LeanError Enable` = 0, the default): a failing wideband sets no code.
- E-throttle error checking off (`DBW Disable TPSFPS Errors`), or allowed errors and error delays raised to hide noise.
- Unsynchronised start left on. Then 360-degree fuelling runs and VVT and knock sensing are off until the cam is seen. The help says the tuner must know this.
- Trigger or cam decoder that gives code 37 or 38 is a wrong pattern, not a wrong tune.
- A 115 code after loading a file means the tune is locked to another ECU. The engine will not run.
- Sensor GND tied to engine ground. The help calls this a "big no no" for codes 11, 12 and 19.
- Code 39 on a sequential tune usually means the cam signal is missing, not a logic fault.
- Lean power cut (42) recorded alongside a lambda warning (112, 23-27). Rule out the sensor and then the fuel system, as the help orders it.
- Overvoltage cut off or set to 22 V on a 12 V battery car. The cut exists to protect the ECU and vehicle peripherals (18 V, 0.2 s).
- Repeated 91 (I2C) or 97 (hard fault) on firmware that just changed. The help says to contact support, with the base tune and a PC log.
