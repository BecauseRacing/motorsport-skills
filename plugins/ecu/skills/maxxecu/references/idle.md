# MaxxECU: idle control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Methods and how they combine
- 2. Setup order
- 3. Control mode and the open loop base
- 4. PWM solenoid
- 5. Stepper motor
- 6. E-throttle idle
- 7. Targets and idle-ups
- 8. Closed loop conditions and PID
- 9. Ignition idle control
- 10. Dual mode
- 11. Interaction with overrun cut, A/C and other functions
- 12. Lumpy idle
- 13. Flaws to look for

Scope: idle speed control by air valve, E-throttle and ignition. E-throttle PID and calibration:
[ethrottle.md](ethrottle.md). Ignition basics: [ignition.md](ignition.md). Option numbers below
marked "inferred" are not documented; the help shows lists without numbers.

## 1. Methods and how they combine

Menu: Idle control --> Idle control settings, Idle control target RPM (the Idle control tab moved to the
root of the tree in MTune 1.113) [help: settings-idle_control, software_releases-1_113]. Supported:
1. PWM solenoid, or stepper motor.
2. E-throttle.
3. Ignition idle control (Ignition --> Ignition lock/idle control).
4. Ignition plus E-throttle, PWM solenoid or stepper in closed loop, dual mode.
[help: settings-idle_control]

- Idle duty is a 0 to 100% quantity for every method, and higher duty always means more RPM. For E-throttle 0% =
  idle min throttle, 100% = idle max throttle; for ignition 0% = max retard angle (lowest RPM), 100% = max advance
  angle; a PWM solenoid is closed at 0% (Close above MAP drives it to 0%); a stepper homes closed and 1% = 1 step
  when the range is 100 [help: settings-ethrottle-throttle_control, settings-ignition-idle_control,
  settings-idle_control-settings, output_functions-idle_stepper_x_5_or_6_wire][mtune: helpDef.eng.xml].
- Channels: Idle ctrl duty Air 563 (%), Idle ctrl duty Ign 72 (%), Idle Target RPM 818, Idle RPM error 562,
  Idle step position 77, Idle PID P/I/D 151/152/153, Idle Fast Ctrl error 564 [mtune: ecuRealtimeDataDefinitions.xml].
  Idle Target RPM is a real-time value since 1.126.
- The sample log has none of these channels [log].

## 2. Setup order

From the vendor examples [help: settings-idle_control-settings]:
1. Get the actuator working first: PWM solenoid output and frequency, stepper test, or a calibrated e-throttle
   with its own PID.
2. Tune the open loop table (Open loop idle duty vs coolant temp) until idle sits near target. "Must be tuned
   firstly, regardless of control method finally to be used."
3. Tune the cranking duty, afterstart hold or afterstart table.
4. Set the idle RPM target table.
5. Switch Control to closed loop and set the closed loop conditions and PID. Closed loop corrects around the
   open loop value, so a poor base table makes it work harder and slower.
6. Add idle-ups (A/C, clutch, radiator fan) and test each with the engine hot.
7. For ignition control: set throttle stop so idle with cold engine and no ignition control is 100 to 200 rpm above
   target (vendor example 1100 to 1200 for a 1000 target), then use the ignition range
   [help: settings-idle_control-settings].

E-throttle: the PID values are low, because large changes are not wanted; the open loop table matters most.

## 3. Control mode and the open loop base

Control (`Idle ClosedLoop Enable`):

| Option | Value | Meaning |
| --- | --- | --- |
| Open loop | 0 | Base tables only |
| Closed loop, single mode (air or ignition) | 1 | PID on solenoid, stepper, e-throttle or ignition |
| Closed loop, dual mode (air and ignition) | 3, inferred | Main PID controls ignition, secondary PID controls air |
| Test mode | 2, inferred | Fixed duty from Idle stepper dutyTest |

Option text [help: settings-idle_control-settings]. Values inferred: base maps hold 0 (94), 1 (43) and 3 (29); 23 of the
29 maps with 3 have Idle angle mode 2 (ignition controlled by idle control), 6 have mode 1 (locked/table) [maps]. The help
lists dual mode third, so by list order it would be 2; no base map holds 2, and 29 shipped maps in test mode is
unlikely, so 3 = dual is the better guess. Dual mode arrived in 1.116 [help: software_releases-1_116]. Default is 0
[mtune: default.MaxxECU-save].

Settings:
- Open loop idle duty (`Idle OpenloopDutyTable`, %, X coolant temp): the base. Base maps run 8 columns, -30 to 90 C
  [maps]. N54 map example: 28% at -30 C falling to 10% hot.
- After start duty mode (`Idle Afterstart Duty`): fixed value, or table (`Afterstart IdleDutyTable`, X engine
  runtime in seconds, Y coolant temp; 1.106). The table's right-most values must be zero so it hands over to the open
  loop table [help: settings-idle_control-settings][maps]. A 1.119 fix: wrong duty used during cranking when
  afterstart was set to Table.
- Idle crank duty (`Idle Crank Duty`, 0 to 100%, default 90): fixed duty while cranking.
- Idle afterstart hold time (`Idle Afterstart Hold Time`, 0 to 10 s, default 0.5): how long crank duty is held
  before the open loop table. Above 1.0 s the ECU interpolates between the two [help: settings-idle_control-settings, mtune: helpDef.eng.xml].
  The PWM solenoid page says the ramp starts above 2 s [help: output_functions-idle-pwm-solenoid]. Contradiction; use
  the settings page and the tooltip (1.0 s).
- Close above MAP (`Idle CloseAboveMap`, 50 to 2000 kPa, default 500): MAP at which the solenoid closes to 0% duty,
  for boost.
- 1.162 added idle duty and RPM adjust tables (`IdleCtrl User Duty Adjust Table`, -100 to 100; `IdleCtrl User RPM Adjust
  Table`, -2000 to 2000, with enables). The help has no page for them [mtune: ecuSettingsDefinitions.xml]. In 6 base maps
  they are 1 by 1 tables of 0 [maps].

## 4. PWM solenoid

Assign "Idle PWM solenoid" to a GPO; a new Idle category then appears [help: output_functions-idle-pwm-solenoid].
- Frequency (`Idle PWM Freq`, 20 to 500 Hz, default 50). The help says "usually 50 to 150 Hz" on one page and "50 to 250" on
  the settings page; follow the solenoid maker's figure.
- Test mode with the duty entered 0 to 100% shows how duty changes RPM.
- Some solenoids need a flyback diode, mostly when a tiny duty change moves a lot of air [help: settings-idle_control-settings].
- On a solenoid the min and max PID positions are the PWM duties used directly.
- With closed loop disabled by a condition (the example: speed over 3 km/h) the open loop tables take over.
- Wiring: [help: wirings-idle_solenoids].

## 5. Stepper motor

[help: output_functions-idle_stepper_x_5_or_6_wire]
- Bipolar steppers run only from the bridge outputs GPO 11 to 14; unipolar from any output. MINI/STREET/SPORT drive
  unipolar (5 and 6 wire) only; RACE and PRO also drive 4-wire bipolar on GPO 11 to 14.
- 4-wire mapping: 1a to GPO 11 (A), 2a to GPO 12 (B), 1b to GPO 13 (C), 2b to GPO 14 (D). Stage 1 puts 12 V on GPO 11, stage 2
  on 12, stage 3 on 13, stage 4 on 14, all others grounded. A wrong sequence reverses direction.
- Homing: with no power hold relay, the stepper homes at power up (closes the set number of steps, then goes to the
  commanded position). With power hold it closes at power off, then opens 100%; next power-up goes straight to
  the commanded position. 1.146 fixed homing at power up even with power hold.
- Test: set steps to 100 (1% = 1 step), use test mode, step the Idle stepper dutyTest through 1, 2, 3 and watch direction
  and stability; try the combinations until the motor turns the right way.
- Settings: `Idle Stepper Range` (steps, 20 to 1000, default 100), `Idle Stepper Steptime` (2 to 100, default 10, unit not stated),
  `Idle Stepper Invert` (0 or 1; 157 maps hold 1), `Idle Stepper DutyTest` (0 to 100) [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save][maps].
- A second stepper system with its own settings exists from 1.121 (`Stepper ...`, `Stepper2 ...`); it is not the idle stepper.

## 6. E-throttle idle

- Menu: E-Throttle --> Throttle control --> Idle control min throttle and max throttle. 0% idle duty equals the min position, 100% the max
  [help: settings-ethrottle-throttle_control]. Tunes: `DBW Idle Min Pos`, `DBW Idle Max Pos` (0 to 100%); base maps hold 0.7 and 5 most often
  [maps]. Vendor example: 2% and 10%; another 7% and 22%.
- Min = the position needed for the lowest idle speed, with a hot engine. Put it just under the normal idle opening. If idle opening is
  8%, a min of 2% wastes range [help: settings-idle_control-settings, settings-ethrottle-throttle_control].
- E-Throttle --> Throttle targets --> "Apply idle control" (`DBW Target Apply Idle`) must be on [help: settings-ethrottle-throttle_targets].
- Throttle motor mode "Pedal > 0": motor control active only above 0% pedal. The help adds "Uses target position, otherwise
  idle control wont work": read as the activation check uses throttle target position, not pedal, so idle can still open the
  throttle at 0% pedal (inferred). Used with some normally closed throttles such as BMW S54 [help: settings-ethrottle-throttle_control].
- Calibrate and make the throttle PID accurate before trying idle [help: settings-ethrottle].
- Idle control disable input: when active, closed loop idle is off. Used on an Audi throttle body where the idle solenoid affects
  TPS [help: input_functions-idle_control_disable].

## 7. Targets and idle-ups

Menu: Idle control --> Idle control target RPM [help: settings-idle_control_target_rpm].
- Idle RPM target table (`Idle ClosedloopTargetTable`, X coolant temp channel 18, 0 to 10000 rpm). Used wherever the
  system needs a target. Base map example: 1200 at -30 to 0 C, 1100 at 15 to 30, 1050 at 50, 1000 at 70, 950 hot [maps].
- A/C idle up RPM (`Idle closedloop AC RPM`, 0 to 500) and Clutch idle up RPM (`Idle closedloop Clutch RPM`, 0 to 600): rpm added to the
  target when the A/C clutch output is active or the clutch input is active. Base maps: A/C 220 in 87 maps, 100 in 48; Clutch 0 in 155 [maps].
- A/C idle up and Clutch idle up in %, for open loop: `Idle AC Duty Up`, `Idle Clutch Duty Up` (0 to 100% duty added).
- Radiator fan idle up (`Idle RadFan Duty Up`, 0 to 100%, 1.116): duty added before the engine fan output switches on, so idle does not
  sag when the fan loads the alternator. A 1.137 bug added the duty even when the fan condition was not met.
- The A/C request input "AC request/idle up" is triggered by the AC magnetic clutch output being active and also by the idle PWM
  solenoid output (as the help words it) [help: input_functions-ac_request_or_idle_up]. The A/C clutch output has a delay used to
  raise idle before the clutch closes [help: output_functions-ac_magnetic_clutch].
- GEN1 DCT sends the actual idle target on CAN (1.146) [help: software_releases-1_146]. Idle target ramp down arrived in 1.129.

## 8. Closed loop conditions and PID

[help: settings-idle_control-settings][mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml]
- Control deadband (`Idle closedloop deadband`, 0 to 100 rpm, default 25): inside it the controller does nothing.
- Disable over RPM (`Idle closedloop disable RPM`, 100 to 5000, default 800): "target + RPM"; above it the open loop table is used.
  Base maps: 500 in 95, 800 in 54. 1.129 changed this setting's maximum.
- Disable over TPS (`Idle closedloop disable TPS`, 0.2 to 15 %, default 0.5).
- Disable over speed (`Idle closedloop Disable Spd`, 0 to 3000 in the speed unit; the vendor screenshot uses 3.0 km/h). Tunes store
  engineering units (dwell 2.0 ms, not 2000), so the default 300 is 300 km/h and the speed condition is in effect off on a
  new tune; 108 base maps hold 3, 45 hold 300 [mtune: ecuSettingsDefinitions.xml, default.MaxxECU-save][maps]. With no speed
  input the setting does nothing ("if there is any").
- Activation delay (`Idle closedloop Act Delay`, 0 to 100 s). Min CLT (`Idle closedloop Min CLT`, -40 to 300) and min runtime
  (`Idle closedloop Min Runtime`, 0 to 3000 s), both 1.136.
- Closed loop ramp down time (`Idle closedloop Ramp Time`, 0 to 20 s, 1.129): starts idle control earlier after a rev-up so RPM does not
  undershoot the target. The vendor screenshots show a Coyote 5.0 going below target with 0 s and not with 1 s.
- PID: P gain (`Idle closedloop P Gain`, %/100rpm, default 25), I gain (%/100rpm/sec, default 5), D gain (%/100rpm/sec as the
  screenshot labels it, default 20), each 0 to 3000 [help: settings-idle_control-settings][mtune: default.MaxxECU-save,
  ecuSettingsDefinitions.xml]. The vendor's ignition-only example uses 14, 8, 4. Base maps most often hold P 7, I 5, D 0 [maps].
  In dual mode these three drive ignition. 1.142 fixed a PID glitch after start-up; 1.154 fixed oscillation after a gradual
  RPM drop [help: software_releases-1_142, software_releases-1_154].
- Closed loop control range, range mode (`Idle closedloop Range Mode`, 1.136): absolute position (min and max PID range are the final
  overall duty, 0 to 100) or relative to open loop (how much the loop can add or remove; min should be negative; example -10 and +20).
  Relative is 1 (inferred: 3 of the 4 maps with a negative min hold 1) [maps]. `Idle closedloop Min Pos` is -100 to 100, `Idle closedloop Max Pos` 0 to 100,
  defaults 0 and 100. On a solenoid the absolute min and max are the PWM duties.
- Slow air PID: Secondary air PID control disabled (fixed air flow) or enabled (corrects air flow), with P and I of its own
  (`Idle closedloop Enable Slow PID`, `Idle closedloop P Slow Gain`, `Idle closedloop I Slow Gain`, 1.116; screenshot units %/% and %/%/s). It requires ignition idle control.

When closed loop runs (all must hold): Control set to a closed loop mode; RPM below target + Disable over RPM; TPS below
Disable over TPS; speed below Disable over speed; Activation delay elapsed; CLT at or above Min CLT and runtime at or above
Min runtime; Idle control disable input not active. Otherwise the open loop table drives the actuator
[help: settings-idle_control-settings, input_functions-idle_control_disable]. The help does not say whether the
activation delay counts from start-up or from each return to idle.

## 9. Ignition idle control

Menu: Ignition --> Ignition lock/idle control [help: settings-ignition-idle_control].
- Idle angle mode (`Ign Idlelock Enable`): Disabled; "idle ignition locked/by separate table" (hold a fixed angle or table at idle);
  "idle ignition controlled by the idle control system" (ignition is the actuator). Inferred 0, 1, 2 in that order: 23 of 29 maps
  in idle dual mode hold 2, and maps with 2 have tuned retard/advance ranges while most maps with 1 keep the -10/35 defaults [maps].
- Ignition angle from (`IdleLockAngle Table Enable`): fixed value (`Ign Idlelock Angle`, -20 to 60, default 10) or table
  (`IdleLockAngle Table`). The table's X axis is channel 562, Idle RPM error, -400 to 400 in 159 maps. The sign of that error
  is not documented [mtune: ecuRealtimeDataDefinitions.xml]. The help says the right-most cell must always be 0
  [help: settings-ignition-idle_control]. Base maps disagree: 59 hold 30 deg at -400 falling to 0 at +200 and above (fits the
  rule if error = RPM minus target: more advance when RPM sags); the default tunes and 76 maps hold 0 at -400 rising to 24 at
  +400, which breaks the rule [mtune: default2.MaxxECU-save][maps]. Log 562 against RPM and Idle Target RPM [818] to learn the
  sign before you fill the table. Added 1.116; the old closed loop anti-stall was removed in 1.116 (`Idle AntiStall *` settings
  remain in tunes, ignore them).
- Limits that switch the function off: max TPS (`Ign Idlelock MaxTPS`, 0 to 25 %, default 1.0), max RPM (`Ign Idlelock MaxRPM`,
  0 to 5000, default 2400; help suggests 2000 to 2500), max MAP (1.136, 20 to 1000 kPa), max speed (1.119, 0 to 1000)
  [help: settings-ignition-idle_control][mtune: default.MaxxECU-save, ecuSettingsDefinitions.xml]. Base maps: max RPM mostly
  1600 to 2400 (1000 to 3000 seen).
- Idle control max retard angle (`Ign Idle Max Retard`, default -10) is the angle at 0% idle duty and gives the lowest RPM. Max advance angle
  (`Ign Idle Max Advance`, default 35) is the angle at 100% duty and the highest RPM. Range -50 to 50. Base maps: retard -40 to 20
  (-40 in 36 maps), advance 15 to 50 [maps].
  The help words them as the minimum and maximum advance the function can use; the screenshots label them as above.
- Apply adjustments when idle ign active (`Ign UserAdj on idle`, default off): when on, IAT, CLT and other correction tables still act on the idle
  angle; when off they do not [help: settings-ignition-idle_control][mtune: helpDef.eng.xml].
- Raised max RPM limit in 1.129. Retard reason value 1024 "Idle" shows this function acting [mtune: ecuRealtimeDataDefinitions.xml].
- Vendor example, ignition only: range 4 to 36 deg BTDC, target about 1050 rpm; then change Control to closed loop single mode
  [help: settings-idle_control-settings].

## 10. Dual mode

Ignition control plus air (e-throttle, solenoid or stepper) [help: settings-idle_control-settings]:
1. Enable ignition idle control with the angle range (example -4 to 35 deg).
2. Enable e-throttle idle control and set idle min and max throttle (example 7% and 22%).
3. Tune the open loop table.
4. Control = closed loop, dual mode. The main PID now drives ignition.
5. Enable Secondary air PID control with its own P and I.
Behaviour: ignition moves first to approach target; air is slowly added or removed while ignition is pulled to its 50% duty
midpoint. Watch Idle ctrl duty Air 563 and Idle ctrl duty Ign 72; ignition at 50% with RPM on target is the settled state. If the main PID
fights air, check that the ignition range is wide enough to work ("allowed big control area").

## 11. Interaction with overrun cut, A/C and other functions

- Overrun fuel cut must not trigger at idle: its Under MAP value must sit below idle MAP and just above engine-braking MAP; max TPS
  limits activation. Vendor example: idle 35 kPa, engine braking 20 kPa at 2000 rpm, so use 25 [help: settings-fuel-overrun_fuel_cut].
  The help does not say how closed loop idle and an active overrun cut share the throttle or air valve [assumed to be independent].
- Overrun ignition retard (1.162; `Overrun Retard Mode`, ramp in and out time 0 to 3 s, rampout angle 0 to 30 deg) smooths cut in and out; the
  help says it is mainly for automatic transmissions. Retard reason bit 32768 is Overrun [mtune: ecuSettingsDefinitions.xml].
- A/C, clutch and radiator fan: section 7. Closed loop is also off above the disable RPM, TPS and speed values (section 8).
- Idle solenoid and TPS: the idle control disable input exists because a solenoid can alter TPS on some bodies (section 6).
- Boost: Close above MAP shuts the solenoid (section 3).

## 12. Lumpy idle

[help: solutions_and_faq-lumpy_idle]
- The aim is the "idle chop" sound by swinging timing fast between advance and retard at idle.
- The ECU can step timing about 20 degrees per ignition event, but the default timing response rate is fixed and slow, so the
  idle sways instead of chopping. Fuel cut, ignition cut and timers do not give the sound.
- Method shown: an extra ignition table 1, function "Add +/- degrees to main ignition table", Y axis throttle position (%),
  X axis RPM FAST (channel "RPM fast", reacts to each crank tooth; normal RPM is averaged and too slow).
  Screenshot, throttle 0% row: +1 at 0 and 250, +10 at 500 and 900, then -33 at 950, 1250, 1500 and 1750; rows above 0.5% throttle are 0.
  So timing is pushed up under about 900 rpm and dropped hard above 950, and the engine rpm crossing that edge makes it chop.
  [help: solutions_and_faq-lumpy_idle] The vendor calls this an example setup, not a tuned value.
- Keep the idle ignition function and closed loop from fighting this: lumpy tables act on the same angle (section 9 corrections).

## 13. Flaws to look for

- Open loop table never tuned, closed loop doing all the work, or PID so strong it hunts.
- Afterstart table whose right-most cells are not zero; hold time and crank duty that make start-up surge.
- Closed loop disable RPM so low that idle cannot recover, or disable TPS so low that a normal idle TPS reading disables it (0.5 default).
- E-throttle idle min above the real idle opening (range wasted), or max too low to reach the cold target.
- Idle target table below what the cam allows, or A/C idle up on while the target has no headroom.
- Max retard above max advance (the ends swapped), a range so narrow ignition cannot catch a stall, or the lock table shaped
  against the logged sign of Idle RPM error.
- Idle ignition limits (max RPM, max TPS) so wide that the idle angle stays on at part load.
- `Ign UserAdj on idle` off on a cold-start engine that needs CLT correction at idle.
- Dual mode selected while Idle angle mode is not "controlled by the idle control system" (6 base maps do this).
- Disable over speed left at the default 300 km/h when the car has a speed input: closed loop stays on while rolling.
- Stepper range not matching the real step count, or stepper invert wrong (it homes the wrong way).
- Solenoid frequency far from the maker's figure; no flyback diode when duty is very sensitive.
- Overrun cut Under MAP above idle MAP: the engine cuts at idle.
- Leftover Idle AntiStall settings or lumpy idle extra table left active in a finished tune.
