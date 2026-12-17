# MaxxECU: e-throttle (drive by wire), pedal and cruise control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Overview and first set-up
- 2. Pedal and throttle calibration
- 3. Targets
- 4. Motor control
- 5. Idle through the throttle
- 6. Error checking and fail-safe behaviour
- 7. Cruise control
- 8. Wiring notes
- 9. Flaws to look for

Boost, fans and other outputs: [airpath.md](airpath.md). Idle control strategy: [idle.md](idle.md).
Throttle blip and throttle based limiters: [motorsport.md](motorsport.md).

## 1. Overview and first set-up

- The E-Throttle menu pages only appear after an output is set to "E-Throttle motor +/-" (RACE or PRO motor outputs, or the CAN E-Throttle module) [help: output_functions-e_throttle_motor, settings-ethrottle].
- With E-throttle active the RealTime value "TPS" is the pedal position. The throttle body position is "Main throttle 1 position" (log channel 204) and the backup pedal is channel 207 [help: settings-ethrottle] [log].
- The TPS analog wire was discarded in MTune before 1.108 while E-throttle was on. From 1.108 it can be used as another 0 to 5 V input (Inputs, AIN on TPS input) [help: settings-ethrottle, settings-inputs-ain_on_tps_input].
- Order the vendor gives: activate the output, wire body and pedal, calibrate pedal and throttle, test direction and find feed-forward duties, tune PID, then idle [help: settings-ethrottle]. Pedal and throttle position must be fully set up before the Throttle control page is touched [help: settings-ethrottle-throttle_control].
- Disconnect the throttle connector while activating the output and set Throttle control, enable = Disabled, then reconnect before calibrating [help: settings-ethrottle].
- Motor H-bridge outputs: GPO 11/12 and 13/14. Their current sensing is "DBW Current 1" and "DBW Current 2" [help: output_functions-actuator_control]. Hardware limits: 9 A per channel, circuit over 175 degC raises error 14 [help: information-error_codes-14].
- Predefined throttles: picking one from the list replaces your current throttle settings; later edits stay [help: settings-ethrottle-throttle_control]. The list grew in 1.108, 1.116, 1.127 [help: software_releases-1_108, software_releases-1_127].
- Tune settings begin `DBW ` (pedal: `DBW FPS *`, throttle: `DBW TPS *`, second throttle: `DBW TPS 2 *`, `DBW 2 Enable`). 53 of 166 base maps have `DBW Enable` 1 [maps: DBW Enable].

## 2. Pedal and throttle calibration

Pages: E-Throttle, Pedal position and Throttle position [help: settings-ethrottle-pedal_position, settings-ethrottle-throttle_position].

- Closed and open voltage for main and backup, each with a "get current voltage" button. Throttle calibration needs the throttle moved by hand to both ends, or by the test duty (careful) [help: settings-ethrottle-throttle_position].
- Backup/error checking: allowed error (percent difference between main and backup, 0 to 25%; 10% in 140 base maps for the pedal, 138 for the throttle, and in the default tune) [mtune: ecuSettingsDefinitions.xml] and backup output type: Linear or Nonlinear (table) [help: settings-ethrottle-pedal_position] [maps: DBW FPS Backup Allowed Error, DBW TPS Backup Allowed Error].
- Backup type values in the tune: 0, 2 and 3 occur; the help names only two types. The default tune holds pedal 3, throttle 0. Do not translate a number without checking the page in MTune [maps: DBW FPS Backup Type, DBW TPS Backup Type] [mtune: default.MaxxECU-save].
- Ford Barra and Coyote throttles: the backup signal reaches 100% at 50% of main. Use the nonlinear table type [help: wirings-e-throttle_bodies].
- Pedal "allowed voltage error": how far main or backup voltage may leave its closed to open range before the ECU assumes a wiring or sensor fault, sets an error and runs the safety shutdown. Added in 1.131 to allow a kickdown range. Range 0 to 1 V; it is switched on by `DBW Pedal Enable Custom OutsideVoltage` (4 base maps). Base maps 0 in 161 [help: settings-ethrottle-pedal_position, software_releases-1_131] [maps: DBW Pedal OutsideVoltage] [mtune: ecuSettingsDefinitions.xml].
- Pedal filter: `DBW PedalFilter Enable`, `DBW PedalFilter Alpha` [maps: DBW PedalFilter Alpha]. The help has no text on it.
- Sample calibrations in the help: pedal main 0.405 to 4.395 V, backup 0.348 to 4.381 V (screenshot clip0003). Base maps and the default tune carry placeholder values 1/4 V and 4/1 V (pedal main closed 1 V in 95 maps); only calibrated maps (e.g. 0.734/3.808 V) are real [maps: DBW FPS Main Voltage Closed].
- Resolution trap: any user table that feeds an E-throttle target must use the same scale as the value it modifies; 0.1 is the common scale. A 0.01 table gives a wrong target [help: settings-ethrottle-throttle_targets].

## 3. Targets

- Pedal to throttle table (`DBW PedalToThrottleTable Table`): X RPM [61], Y Main pedal position [206], Z none; result is target throttle in percent [maps: DBW PedalToThrottleTable Table data] [mtune: ecuRealtimeDataDefinitions.xml].
- The help examples: 5% throttle at 10% pedal, 15% at 30% pedal, and a cap of 50% at full pedal at any rpm, for big bodies [help: settings-ethrottle-throttle_targets].
- Extra adjustments: multiply by a user table, or add a user table (`DBW ExtraAjd Multiply`, `DBW ExtraAjd Add`). Help example (multiply): with the MDash switch off the user table gives 50% of the target; with it on, 80 to 100% depending on undriven wheel speed [help: settings-ethrottle-throttle_targets, settings-ethrottle-pedal_to_throttle_table].
- Apply idle control: the idle controller adds its throttle through the target (`DBW Target Apply Idle`) [help: settings-ethrottle-throttle_targets].
- Second throttle: same as throttle 1, or a separate table (`DBW Target Use Secondary Table`, `DBW Target2 Table`) [help: settings-ethrottle-throttle_targets].
- Throttle limiter (1.160): a position limit table, enabled always, or from warning level 1 or 2 of the advanced warning outputs, with a ramp for increasing, decreasing or both. The help lists "level 1" twice; the third option is level 2. Tune names `ThrottleLimiter 1 *` and `2 *` exist in 12 base maps [help: settings-ethrottle-throttle_targets, software_releases-1_160] [maps: ThrottleLimiter 1 Enable].
- Target ramp (`ThrottleCtrl Target 1 Pos Ramp Table`, 10 maps) and the speed limiter throttle control (`SpeedLimiter ThrottleCtrl *`) also move the target [maps: ThrottleCtrl Target 1 Ramp Enable, SpeedLimiter ThrottleCtrl Enable] [help: software_releases-1_136, software_releases-1_161].

## 4. Motor control

Page: E-Throttle, Throttle control [help: settings-ethrottle-throttle_control].

### Enable and test

- Throttle 1/2 enable: Disabled (not driven), Enable (PID drives it), Test mode constant duty (user duty only) [help: settings-ethrottle-throttle_control].
- Motor activation: Always on, Engine running (quieter), Pedal > 0 (only for normally closed bodies such as BMW S54; the help adds "Uses target position, otherwise idle control wont work", read as activation follows target position so idle works at 0% pedal (inferred)) [help: settings-ethrottle-throttle_control].
- Test duty sign: positive duty opens, negative closes, 0 is the rest position. If a positive duty closes the throttle, swap motor + and motor - in output config. Return to 0 after every test [help: settings-ethrottle].
- Test mode can break a throttle body. Do not leave a duty on [help: settings-ethrottle].

### PID

- PID mode: standard, dual, tables (1.142 for tables) [help: settings-ethrottle-throttle_control, software_releases-1_142].
- Gains are "%/100" duty per error as on all PIDs [help: information-pid_control]. Error is in percent of throttle: Throttle 1 target error [489] is logged in % [mtune: ecuRealtimeDataDefinitions.xml]. P and D range 0 to 2000 in 0.1 steps, I 0 to 650 in 0.01 steps, rescaled in 1.103 [mtune: ecuSettingsDefinitions.xml]. "PID gain multiplier" (`DBW PID Multiply`) exists for backward compatibility.
- PID speed: Fast is recommended, and PID values must be retuned when it changes [help: settings-ethrottle-throttle_control]. Base maps: 1 in 120 maps, inferred as Fast [maps: DBW PID Speed].
- PWM frequency: 3000 to 6000 Hz is quietest. The help says 0 means 1000 Hz [help: settings-ethrottle-throttle_control], but the current definition allows 100 to 10000 Hz (since 1.136), so 0 only appears in old tunes (16 base maps) [mtune: ecuSettingsDefinitions.xml]. Base maps use 1000 in 141 [maps: DBW PWM Freq].
- Deadband holds duty constant near target; use 0, or 0.1 if hunting persists. Range 0 to 5%. Base maps: 0.2 in 84, 0 in 81; default tune 0 [maps: DBW Deadband] [mtune: ecuSettingsDefinitions.xml].
- Hysteresis: extra duty on direction change for friction. The help says 0.4 to 0.8% is usually right and a faint flutter is audible when set. Base maps hold 2 to 4 (2.8 in 78; default tune 2), several times the help's figure; range 0 to 20% [help: settings-ethrottle-throttle_control] [maps: DBW Hysteresis] [mtune: ecuSettingsDefinitions.xml]. These are per-throttle presets; do not carry them to another body.
- Dual PID: secondary gains `P/I/D gain low`, switched below a TPS (`DBW DualPID Switch TPS`) or when closing. MTune 1.106 added switching below the rest position (`DBW DualPID SwitchAtRest`) [help: settings-ethrottle-throttle_control, software_releases-1_106].
- Integral limiter modes: Default (limit 100%), Table simple (recommended; limit vs position error), Table dynamic (1.161). Use high limits near the target and low far from it; zero error may allow 40 to 60% of the work to I [help: settings-ethrottle-throttle_control]. Base maps split 81 default, 85 on (value 1, also in the default tune) [maps: DBW IntegralLimiter Mode]; 1 as "Table simple" is inferred.
- Gain tables: P, I, D tables. In 1.162 the I term is held, not reset, when table gain is zero [help: software_releases-1_162].

### Feed-forward and end stops

- Feed-forward only for spring loaded bodies. Linear needs max, min and rest position; table mode needs the first row 0% and last 100% with the rest position among the points [help: settings-ethrottle-throttle_control].
- Find the values with the test duty: duty that fully opens, duty that fully closes, duty at rest. Rest position typically 5 to 20%; 0% if the spring closes fully [help: settings-ethrottle, settings-ethrottle-throttle_control]. 148 of 166 base maps hold a rest of 10 [maps: DBW FF Rest Pos].
- End position damping: higher values slow the approach. Negative = near closed, positive = near open. Range 0 to 100. Base maps: 0 in 68, 30 in about 55, 20 in about 40; default tune 20 [help: settings-ethrottle-throttle_control] [maps: DBW Neg damper, DBW Pos damper] [mtune: default.MaxxECU-save].
- End stop limitation: either limit the usable range to 0.7 to 99.3% (most throttles), or use 0 to 100% with max duty limits in the last 1% of travel; limits ramp linearly, 40 to 50% duty in most cases. The text quotes the upper limit as both 97.0 and 99.3; trust the option label [help: settings-ethrottle-throttle_control]. Base maps: type 0, limits -40 and +40. The negative limit is the closing direction: the help says so and the definition allows -100 to 0 for it [maps: DBW PosLimit Type, DBW PosLimit Neg] [mtune: ecuSettingsDefinitions.xml].
- 1.136 added the 0 to 100% option so the body can be driven to true 0 and 100% [help: software_releases-1_136].

## 5. Idle through the throttle

- Idle control min and max throttle define the 0% and 100% of the idle controller. Help example: idle duty 0% = 2% throttle, 100% = 10% [help: settings-ethrottle, settings-ethrottle-throttle_control].
- Set min just below the opening that gives your warm idle speed [help: settings-ethrottle]. Base maps: min 0.7 in 80 maps, max 5 in 85; default tune 3 and 10 [maps: DBW Idle Min Pos, DBW Idle Max Pos] [mtune: default.MaxxECU-save].
- Get the throttle control accurate before touching idle control [help: settings-ethrottle].

## 6. Error checking and fail-safe behaviour

| Error code | Meaning |
| --- | --- |
| 61, 64 | throttle 1 or 2: main and backup differ too much |
| 62 | pedal error, usually main vs backup |
| 63, 65 | throttle 1 or 2 cannot reach its target |
| 14 | E-throttle circuit: supply below 5 V, over 175 degC, over 9 A per channel, or shorted motor output |
| 85 | no CAN contact with the E-throttle module |
| 94 | slave CPU lost (RACE, PRO): connector 2 functions incl. E-throttle stop |

[help: information-error_codes-61, information-error_codes-62, information-error_codes-63, information-error_codes-64, information-error_codes-65, information-error_codes-14, information-error_codes-85, information-error_codes-94]

- On an E-throttle error code all E-throttle outputs are disabled and the throttle returns to its mechanical rest position. No other ECU limit is applied (no cut). The throttle is uncontrolled, so a raised idle is normal [help: information-error_codes-61, information-error_codes-62, information-error_codes-63, information-error_codes-64, information-error_codes-65]. The pages of 14, 85 and 94 do not repeat this note. With no cut, the engine keeps the airflow of the rest opening, which on a body resting at 15 to 20% is more than idle air [assumed]. So the failure state is the spring rest position, not closed. Rest position and idle fuelling depend on the body [help: settings-ethrottle-throttle_control].
- Sensor error delay default 0.1 s (main/backup mismatch, floating input, short). Target error delay default 1 s; after tuning 0.5 s or less is possible. Both 0 to 4 s; 10 base maps hold 0. Added 1.140 [help: settings-ethrottle-throttle_control, software_releases-1_140] [maps: DBW ErrorTime Sensor, DBW ErrorTime Target] [mtune: ecuSettingsDefinitions.xml].
- Target error threshold: maximum allowed deviation between actual and target position (1.162). Base maps carry 30 in 6 maps; other maps lack the setting, so it is a recent feature [help: settings-ethrottle-throttle_control, software_releases-1_162] [maps: DBW Position Error Threshold]. Unit percent, range 2 to 50, default 30 [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save].
- "Disable TPS and pedal errors" disables all checking, including the safety. Eight base maps hold it set; never leave it on for running [help: settings-ethrottle-throttle_control] [maps: DBW Disable TPSFPS Errors]. RealTime values "Throttle position sensor error" and "Pedal position sensor error" show the current mismatch [help: settings-ethrottle].
- Log while tuning or after a fault: Target throttle position 1 [208], Main throttle 1 position [204], Throttle 1 motor duty [388], Pedal position sensor error [373], Throttle 1 position sensor error [374], Throttle 1 target error [489], Throttle overload counter [510] [mtune: ecuRealtimeDataDefinitions.xml].
- 1.129 improved detection of voltages outside the calibrated range; 1.161 fixed E-throttle 2 fault detection under some conditions [help: software_releases-1_129, software_releases-1_161].

Error 63 or 65 on quick stabs, in this order [assumed, from the settings above]:
1. Log one stab: target [208], position [204], target error [489], motor duty [388], battery [21].
2. Duty at its limit while the blade lags: supply voltage, duty limits, a sticking blade, or motor + and - swapped.
3. Duty well below its limit: PID speed and gains, feed-forward, hysteresis (section 4).
4. Steps in the pedal table that ask for more than the motor can do.
Widening the threshold or the delay hides the fault. `DBW Disable TPSFPS Errors` removes the checks altogether.

## 7. Cruise control

Since MTune 1.116. Needs a calibrated, well tuned throttle [help: settings-ethrottle-cruise_control].

- Inputs: Set (minimum, also makes the page visible), Abort (needed), Brake pedal/stop light active (needed to cancel), Accelerate (recommended), Decelerate, Resume (optional); Cruise control enable switch since 1.136. Buttons must be momentary [help: settings-ethrottle-cruise_control, software_releases-1_136].
- OEM CAN with built in cruise: BMW E46 330i MS43 and Porsche 996 2001 ME 7.8, plus more added later. Do not set cruise inputs at the same time [help: settings-ethrottle-cruise_control, software_releases-1_154].
- Limits: min speed, max speed, max rpm, max rpm change (allowed difference from the locked rpm). Plus P, I, D [help: settings-ethrottle-cruise_control]. Tune names `Cruise Min Speed`, `Cruise Max Speed`, `Cruise Max RPM`, `Cruise Max RPM Diff`, `Cruise PID P Gain`; `Cruise MaxTPS Table` [maps: Cruise Min Speed]. `Cruise Enable` is 1 in 8 and 2 in one base map [maps: Cruise Enable].
- Tuning steps: check "CruiseCtrl Filtered Speed", and that "CruiseCtrl State" is 0; set all PID to 0; press Set, state becomes 1 and the speed locks (CruiseCtrl Locked Speed); press the brake, state returns to 0; then raise the gains until locked and filtered speed agree without hunting [help: settings-ethrottle-cruise_control].
- Overrun fuel cut interplay: bugs with overrun while cruise was active were fixed in 1.142 and 1.143 [help: software_releases-1_142, software_releases-1_143].

## 8. Wiring notes

- Pedal signals go to MaxxECU analog inputs or the discontinued CAN E-throttle module. Use the lowest AIN numbers, since lower numbers have higher priority (AIN 5 over AIN 10) [help: wirings-e_pedals].
- Body and pedal pin tables for about 15 parts are in the help pages wirings-e-throttle_bodies and wirings-e_pedals. Pin order differs between bodies with the same look; do not use a table from memory [help: wirings-e-throttle_bodies].
- GM 12678223 (SENT) throttle: the SENT input exists on GEN1, not on GEN2 [help: wirings-e-throttle_bodies].
- Unknown body: the two pins of 0.1 to 10 ohm are the motor; the pair with near constant resistance (1 to 10 kohm) is supply and ground; the remaining two are main and backup. Above 10 kohm everywhere means an active sensor that this method cannot identify [help: wirings-e-throttle_bodies].
- Volvo pedal: one analog output and one PWM signal [help: wirings-e_pedals].
- CAN E-throttle module analog inputs can be used as any 0 to 5 V function since 1.113 [help: software_releases-1_113].

## 9. Flaws to look for

- "Disable TPS and pedal errors" on, or allowed error 0, or sensor or target error delay 0 or raised to hide noise.
- Pedal calibrated with main only; backup voltages copied from a base map placeholder (1/4 V and 4/1 V).
- Backup type linear on Barra or Coyote bodies.
- Motor + and - swapped: positive test duty closes the throttle; PID then runs away until error 63 or 65.
- Feed-forward rest position left at the base map 10% on a body that closes fully.
- Hysteresis copied from another throttle.
- Integral limiter off with a high I gain: overshoot and hunting at small steps.
- Idle min throttle set below what holds warm idle, so idle control hits its floor.
- Target table cap hides full throttle (a 50% cap is legitimate on a big body, an accident on a small one).
- A user table at 0.01 resolution feeding the target.
- Cruise active with no brake input assigned.
