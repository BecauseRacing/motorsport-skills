# MaxxECU: boost control and engine auxiliaries

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What is where
- 2. Boost: outputs, modes and units
- 3. Boost: open loop
- 4. Boost: closed loop
- 5. Boost: wastegate back pressure (CO2)
- 6. Air bleed and electronic wastegate
- 7. Fans
- 8. Electric water pump
- 9. A/C clutch
- 10. Fuel pump
- 11. Alternator
- 12. Flaws to look for

E-throttle is in [ethrottle.md](ethrottle.md). VVT is in [vvt.md](vvt.md). Boost cut
(`BoostCut *`) and the boost limiter belong to [protection.md](protection.md).
Launch control boost levels: [motorsport.md](motorsport.md).

## 1. What is where

| Item | MTune page | Needs output function |
| --- | --- | --- |
| Open loop boost | Boost control (simple/open loop) | Boost solenoid (simple/open loop) [help: settings-boost_control-open_loop] |
| Closed loop boost | Outputs, Boost control (closed loop): tabs PID, Solenoids, Targets | Boost solenoid (closed loop) [help: settings-boost_control-closed_loop_pid] |
| Back pressure boost | same page, mode "closed loop (wastegate back pressure control)" | closed loop solenoid plus "decrease solenoid" [help: advanced-boost_control_closed_loop_wastegate_back_pressure_control] |
| Air bleed valve or motor | Boost control, Air Bleed, Output / Targets | Air Bleed Solenoid/Motor (MTune 1.162) [help: output_functions-air_bleed_solenoid_motor, software_releases-1_162] |

Inverted variants of the open and closed loop solenoid functions invert the
output signal [help: output_functions-boost_solenoid_closed_loop_inverted, output_functions-boost_solenoid_simple_or_open_loop_inverted].
The old pages under Advanced, Boost control only point to the Settings pages [help: advanced-boost_control].

## 2. Boost: outputs, modes and units

- Solenoids are not polarity sensitive: one wire +12 V, the other to the ECU output (ground switched) [help: wirings-boost_solenoids].
- Duty direction is not stated in the help for the plain function. Stage 1 of the closed loop commands "maximum duty to spool" [help: settings-boost_control-control_stages], and the default `ClosedBoost Duty Table` rises from 0% at a 100 kPa target to higher duty at higher targets [mtune: default.MaxxECU-save]. So on the non-inverted function higher duty = more boost (inferred). The spool threshold tooltip instead says the solenoid is "completely closed" below the threshold [mtune: helpDef.eng.xml]; probably the wastegate port, not the solenoid duty [assumed]. Confirm on a log (Boost Stage [281] against Boost solenoid duty [119]) [mtune: ecuRealtimeDataDefinitions.xml]. What 0% duty does depends on the plumbing and the solenoid type [assumed]. Use the inverted function only if the solenoid is wired or ported the other way.
- Two independent controllers exist in the tune: `BoostCtrl *` (open loop) and `ClosedBoost *` (closed loop). Which one drives the output depends on the output function chosen. Both sets of settings exist in most base maps (166 maps) [maps: BoostCtrl Mode, ClosedBoost Mode].
- `ClosedBoost Mode`: help lists Open loop (base table tuning), closed loop, wastegate back pressure in that order [help: settings-boost_control-closed_loop_pid]. Values 0, 1, 2 in the tune are inferred from that order: 140 maps hold 1; one back pressure tune (Honda GSXR1000) holds 2 with P 280, I 80, D 0 and 90 Hz solenoid [maps: ClosedBoost Mode].
- All boost pressure values (targets, thresholds, spool, deadband, ramp) are kPa. A closed loop target of 200 means 200 kPa absolute (about 1 bar over atmosphere) when the reference is "Target map" [help: settings-boost_control-closed_loop_targets]. Base maps use that reference (value 0) and a target table whose first row is 100 at 0% throttle [maps: ClosedBoost BoostTablePressureMode, ClosedBoost Target1 Table].
- References for targets [help: settings-boost_control-closed_loop_targets]:
  - Target map (above absolute vacuum): value is absolute MAP.
  - Boost pressure (above air pressure, sea level): the value is added to sea level pressure; power stays roughly constant with altitude.
  - Boost pressure (above air pressure, current baro): the value is added to the measured BARO; relative boost stays constant.
- Gauge vs absolute in the definitions: `ClosedBoost Activation MAP` and `BoostCtrl Activation MAP` are absolute (20 to 200 kPa). Spool and control threshold, deadband and the extra target tables are pressure differences; ramp rates are pressure per second. The target tables carry the difference unit class too, although "Target map" makes them absolute [mtune: ecuSettingsDefinitions.xml]. How MTune converts such a table in PSI or bar mode is not documented: compare the shown value with the kPa value before you edit in PSI [assumed]. The logged Boost Target MAP [280] is absolute, and Boost Pressure Error [496] is a difference of up to plus or minus 300 kPa [mtune: ecuRealtimeDataDefinitions.xml].
- MAP is absolute. A gauge sensor is only used for the wastegate top-can pressure in the back pressure mode [help: advanced-boost_control_closed_loop_wastegate_back_pressure_control].
- MTune unit mode matters: until 1.162 the ramp-rate table used kPa while MTune showed PSI, and the I limiter table was cut to whole numbers in bar mode until 1.160 [help: software_releases-1_162, software_releases-1_160]. Check the firmware before trusting a table edited in PSI.
- Boost solenoid frequency is typically 20 Hz in base maps (149 of 166; the default tune holds 32 Hz, which applies only with a User defined solenoid) and the MAC preset is the common solenoid (20101 in 138 maps, inferred as the MAC preset because the help screenshot shows "MAC Boost Solenoid") [maps: BoostCtrl Freq, BoostCtrl Predef Solenoid].

## 3. Boost: open loop

Open loop outputs a duty from a table. No feedback, so it cannot follow temperature, altitude or load [help: settings-boost_control].

- Mode `BoostCtrl Mode`: Disabled, Enabled, Enabled with digital input (input "Boost Control Enable") [help: settings-boost_control-open_loop]. The digital input option for open loop arrived in MTune 1.145 [help: software_releases-1_145].
- "Active above MAP" (`BoostCtrl Activation MAP`): below it the output is not pulsed. The help and the tooltip say default 120 kPa; base maps hold 110 (163 of 165), and so does the default tune. Range 20 to 200 kPa absolute [help: settings-boost_control-open_loop] [maps: BoostCtrl Activation MAP] [mtune: default.MaxxECU-save, ecuSettingsDefinitions.xml]. Before MTune 1.145 the MAP had to exceed 120 kPa whatever the setting [help: settings-boost_control-open_loop].
- Up to 3 duty tables (`BoostCtrl New DC Table 1 data` to 3). Selection by switch input "Boost target switch" or by the MDash boost selector. The active level is shown in RealTime Data, Boost control, Active boost table [help: settings-boost_control-open_loop].
- Duty table axes in the base maps: X RPM [61], Y MAP [20] [maps: BoostCtrl New DC Table 1]. These tables belong to the open loop function only. The closed loop function has its own 8x8 base duty table, `ClosedBoost Duty Table`, with a fixed source axis [help: advanced-boost_control_closed_loop]: X RPM [61], Y Boost Target MAP [280] in 162 base maps [maps: ClosedBoost Duty Table].
- Corrections, all multiply the table unless noted:
  - TPS adjustment: table of "% of normal duty" over throttle position. Help example: duty table 80% at 120 kPa; adjustment 0% at 0 to 20% throttle, 50% at 40 to 60%, 100% at 80 to 100%, so 40% duty at half throttle [help: settings-boost_control-open_loop] (screenshot clip2126).
  - Gear adjustment: "% of normal duty" per gear; needs a wheel speed sensor. Since MTune 1.129 it can also add boost, so values above 100% are valid [help: settings-boost_control-open_loop, software_releases-1_129].
  - Extra table: user table, either added in percentage points ("add % to main table", 90% + 5% = 95%) or multiplied ("100% = no change") [help: settings-boost_control-open_loop].
  - Launch control can force three fixed boost duties (`BoostCtrl Launch Duty`, 2, 3) [help: settings-boost_control-open_loop, software_releases-1_121]. The launch page says the launch duty works only in open loop [help: settings-motorsport-launch_control].
- Contradiction: the gear example text says gears 1, 2 and 5 get 50% and 4, 5, 6 get 100%. The screenshot shows 1, 2, 3 at 50% and 4, 5, 6 at 100%. Trust the screenshot logic and check the actual table [help: settings-boost_control-open_loop].

## 4. Boost: closed loop

Closed loop uses its base duty table (`ClosedBoost Duty Table`, logged as Boost openloop duty [801]) plus a PID on the MAP error [help: settings-boost_control-closed_loop_pid, software_releases-1_122] [mtune: helpDef.eng.xml].

Start in "Open loop (base table tuning)". Set a low target, tune the duty table until that target is reached, raise the target stepwise and repeat, then switch to closed loop [help: advanced-boost_control_closed_loop]. The vendor says not to start in closed loop.

### Stages

The RealTime value "Boost stage" shows 0 to 3 [help: settings-boost_control-control_stages].

| Stage | When | Output |
| --- | --- | --- |
| 0 off | engine not running, target 0, disabled by input, meth injection forces low boost | none |
| 1 spool | MAP below target by more than the spool threshold | maximum solenoid duty, no PID |
| 2 approach | within spool threshold, not yet within the control threshold | open loop table duty, D term only |
| 3 closed | near target | full PID |

- The wastegate spring sets the lowest boost. Below about baro plus spring pressure the duty table has no effect, so leave those rows at 0 and put the first useful target above it [assumed, physics]. With a 0.7 bar spring that is about 170 kPa absolute.
- Base map values: spool threshold 50 kPa (155 maps), control threshold 15 kPa (160) [maps: ClosedBoost Spool Threshold, ClosedBoost Control Threshold].
- The spool threshold can be a table (`ClosedBoost Spool Threshold Table`) [help: settings-boost_control-closed_loop_pid].
- Contradiction: the PID page says full PID (stage 3) starts at "target minus spooled threshold". The tooltips agree with the stage list instead: spool threshold = distance below target where solenoid control starts (stage 1 to 2); control threshold = distance below target where I control starts (stage 2 to 3) [help: settings-boost_control-closed_loop_pid] [mtune: helpDef.eng.xml]. Confirm with Boost Stage [281] in a log.
- Log while tuning: Boost Stage [281], Boost Target MAP [280], Boost Pressure Error [496], Boost solenoid duty [119], Boost openloop duty [801], Boost PID P, I, D Term [385, 386, 387] [mtune: ecuRealtimeDataDefinitions.xml].
- Contradiction: stage 0 lists "target boost is zero", but MTune 1.159 removed the target boost check from the closed loop [help: software_releases-1_159]. Use the "target boost above 0" enable mode if you need that behaviour.
- "Control activation delay" (`ClosedBoost PID On Delay`, 1.154): after conditions are met, only open loop duty runs for this time before stage 3 is allowed [help: settings-boost_control-closed_loop_pid]. Range 0 to 10 with 0.001 steps, so seconds (inferred); 0 in base maps [mtune: ecuSettingsDefinitions.xml] [maps: ClosedBoost PID On Delay].

### Activation and PID

- "Active above MAP" and its mode (`ClosedBoost Activation MAP`, `ClosedBoost Activation MAP Mode`). Mode baro corrected exists since 1.148 and is off in all base maps [help: software_releases-1_148] [maps: ClosedBoost Activation MAP Mode]. The help text and the tooltip both say the threshold has the barometric pressure "subtracted", but their example (120 kPa, baro 95 kPa, effective 115 kPa) fits threshold + (baro - 100): the threshold moves down by the baro deficit from 100 kPa. Subtracting baro would give 25 kPa, scaling by baro/100 would give 114. Use the example as the working rule (inferred) and check the activation point on a log at your altitude [help: settings-boost_control-closed_loop_pid] [mtune: helpDef.eng.xml].
- Stage 2 or 3 needs MAP above the activation MAP. Below it the controller stays in stage 0 or stage 1 (spool duty) [help: settings-boost_control-closed_loop_pid]. Before 1.159 the target had to be above it too, so a lower target table never regulated; 1.159 removed that check [help: software_releases-1_159], but the PID page still describes it.
- Gain unit is "%/100": percent duty per 100 units of error. In the help example, gain 100 with error 100 gives 100% duty [help: information-pid_control]. Error = target - actual in kPa [help: settings-boost_control-closed_loop_pid] [mtune: ecuRealtimeDataDefinitions.xml], so a positive error (under target) adds duty (inferred). Gains 0 to 3000, 0.1 steps [mtune: ecuSettingsDefinitions.xml].
- P, I and D are fixed values or 3D tables (1.154). I acts only in stage 3, D in stage 2 and in back pressure mode [help: settings-boost_control-closed_loop_pid, software_releases-1_154].
- Base maps and default tune: P 20, I 30 (146 maps), D 40, PID frequency 25 Hz (range 10 to 1000), solenoid 20 Hz [maps: ClosedBoost P Gain, ClosedBoost I Gain, ClosedBoost PID Freq] [mtune: default.MaxxECU-save]. PID frequency can be above the solenoid frequency here; the VVT page forbids that, the boost page is silent.
- I limiter [help: settings-boost_control-closed_loop_pid]: disabled (fixed internal limit 500), enabled with default values (limit 50% at 0 kPa error, 30% at 100 kPa, 10% at 200 kPa), or a table. Base maps leave it at 0 (159 of 166), the default tune holds 1 (inferred "enabled, default values") [maps: ClosedBoost ILimiter] [mtune: default.MaxxECU-save]. The table mode defaulted to fixed mode until 1.161 [help: software_releases-1_161].
- Deadband: no PID inside plus or minus the value (kPa, 0 to 100). Maps 0 in 147; the default tune holds 10 kPa [help: settings-boost_control-closed_loop_pid] [maps: ClosedBoost Deadband] [mtune: default.MaxxECU-save].

### Targets and ramp

- Target tables: single, dual (switch), triple (switch), triple (MDash) [help: settings-boost_control-closed_loop_targets]. Base maps use a single table in 160 maps.
- Target table axes in the base maps: X RPM [61], Y TPS [19] [maps: ClosedBoost Target1 Table].
- Extra tables adjust the target in kPa (add or remove). Up to two per level; the second one for level 1 arrived in 1.157 [help: settings-boost_control-closed_loop_targets, software_releases-1_157].
- Ramp: Disabled (see the next point), Fixed, Gear based, Table. Rate in kPa per second (shown in the MTune unit, 0 to 20000), 0 = instant [help: settings-boost_control-closed_loop_targets]. Ramp direction: "ramp both up and down" or "ramp only up, instant down". The second snaps the target back on deceleration or lift-off, but if grip is lost at full boost with the pedal still down, the target only falls at the ramp rate [help: settings-boost_control-closed_loop_targets].
- Surprise: both the Targets page and the older page say ramp "Disabled" means closed loop is not running [help: settings-boost_control-closed_loop_targets, advanced-boost_control_closed_loop]. The 1.151 release note fixed "ramping used even when set to disabled", which reads as Disabled = no ramp only [help: software_releases-1_151]. Which is true is open: check Boost Stage [281] reaches 3 with ramp Disabled. The tune value `ClosedBoost GearRampEnable` is 0 in 142 maps and 255 in 24 and in the default tune, although the definition caps it at 1; the number to option mapping is unknown [maps: ClosedBoost GearRampEnable] [mtune: ecuSettingsDefinitions.xml].

### Solenoid

- "Control enable": Always active (solenoid pulses even with the engine off), Always when running, target boost above 0, with digital input [help: settings-boost_control-closed_loop_solenoids]. Base maps use the first option (value 0 in 164 maps) [maps: ClosedBoost EnableMode]. Inference: 0 is "Always active"; order from the help.
- Frequency fixed or table (table indexed e.g. by error). Duty limits follow the frequency: min duty table (1.154), max duty table [help: settings-boost_control-closed_loop_solenoids, software_releases-1_154].
- Dead time compensation is disabled when a predefined solenoid is selected; change to user defined to use it [help: settings-boost_control-closed_loop_solenoids]. 1.133 fixed min/max duty being taken from the user solenoid when a preset was chosen [help: software_releases-1_133].
- "Off below duty" (`ClosedBoost Min Duty`, 0 in 165 maps) switches the solenoid off under the threshold. The min duty table (`ClosedBoost Min Duty Table`) clamps duty up to its value, but is ignored when duty is below "off below duty". "Max duty" (`ClosedBoost Max Duty`) is a cap; base maps: 100 in 153 [help: settings-boost_control-closed_loop_solenoids] [mtune: helpDef.eng.xml] [maps: ClosedBoost Min Duty, ClosedBoost Max Duty].

## 5. Boost: wastegate back pressure (CO2)

Compressed gas feeds the top of the wastegate. Manifold pressure goes to the bottom port. Two 3-port solenoids: one raises top-can pressure (closed loop solenoid), one lowers it (decrease solenoid) [help: advanced-boost_control_closed_loop_wastegate_back_pressure_control].

- Supply pressure: 1.5 times the top-can pressure needed (30 psi wanted, 45 psi regulated), adjust later [help: advanced-boost_control-co2_control].
- Sensor: a gauge type pressure sensor on the top can, 0 to 75 psi recommended, because gauge sensors read 0 at ambient [help: advanced-boost_control-co2_control]. Log it as Wastegate/Dome Pressure [214] (1.161); that channel is defined in the absolute unit class with a -100 kPa minimum, so check how it reads at ambient [mtune: ecuRealtimeDataDefinitions.xml] [help: software_releases-1_161].
- The target table holds wastegate top-can pressure, not boost. Axes can be gear (0 = neutral or launch), RPM, TPS, timers, G sensors [help: advanced-boost_control_closed_loop_wastegate_back_pressure_control].
- Open loop cells (`ClosedBoost Duty Table`) must be filled with 0, otherwise the function does not work as a CO2 controller [help: advanced-boost_control_closed_loop_wastegate_back_pressure_control].
- PID: D can be 0. Separate PID for the decrease solenoid is optional (since 1.121 "differential PID"). Deadband start about 1 psi (7 kPa); PID frequency start 100 Hz. Solenoid start 20 Hz and 5 ms dead time [help: advanced-boost_control_closed_loop_wastegate_back_pressure_control, software_releases-1_121].
- The input "Boost Control Enable" switches this controller on and off. The input page says it is only for this mode; the open loop page says it also works there since 1.145. Both are true for different controllers [help: input_functions-boost_control_enable, settings-boost_control-open_loop].
- Ramp units: the setup text says "1 = 1 psi per second", the settings text "50 = 50 kPa/s". Both fit: the ramp is shown in the MTune pressure unit [mtune: ecuSettingsDefinitions.xml]. Until 1.162 the ramp table form stayed in kPa while MTune showed PSI [help: software_releases-1_162].
- Test with control enable "always active" while the engine is off; the pulsing solenoids can pull the battery down [help: advanced-boost_control-co2_control].
- The reference list for back pressure is "above air pressure" or "above absolute vacuum"; the help says imperial and metric respectively, which describes display habit, not a different physical reference [assumed].

## 6. Air bleed and electronic wastegate

MTune 1.162 added the Air Bleed Solenoid/Motor function [help: software_releases-1_162].

- Output mode: PWM (pneumatic valve for wastegate or dump valve) or Position control (PID on a motor valve, "E-gate or E-throttle") [help: settings-boost_control-air_bleed_output]. Base maps in the 6 tunes that have it hold mode 1 (inferred Position control; the help lists it second), valve PWM 40 Hz, motor PWM 2000 Hz [maps: AirBleedOutput Mode, AirBleedOutput Motor PWM Freq].
- Motor PWM 1000 to 12000 Hz; the help recommends 2000 Hz on GEN1, 9000 Hz on GEN2 [help: settings-boost_control-air_bleed_output]. The definition accepts 20 to 20000 Hz; valve PWM 10 to 1000 Hz where the tooltip says 20 to 100 Hz [mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml].
- Test mode: test duty (check direction before PID) or test position [help: settings-boost_control-air_bleed_output].
- PID recommendation for the valve: P 10 to 200, I 10 to 200, D 50 to 200. Maps: 20, 10, 100. Hysteresis 0 to 3%. Feed forward and I limiter are optional [help: settings-boost_control-air_bleed_output] [maps: AirBleedOutput Position PGain].
- End-stop damping (levels 0 to 8) slows the target near the ends. The end-stop current limit is mandatory for E-gate and E-throttle where the valve must close fully at 0% target; it is off (`AirBleedOutput Current Limit Enable` 0) in all 6 maps and the default tune. "Force valve closed" holds a current at a 0% target: low current at low boost, higher at boost to stop leaks [help: settings-boost_control-air_bleed_output] [maps: AirBleedOutput Current Limit Enable]. Maps: 0.3 A low, 1 A above 150 kPa; tooltips suggest about 0.5 A low and 1 to 3 A high [maps: AirBleedOutput Low Boost Current Limit, AirBleedOutput High Boost Threshold] [mtune: helpDef.eng.xml].
- Targets: a position table for normal operation and one for launch control. Virtual blowoff opens the valve for a set time when TPS falls below a threshold after a MAP threshold was reached (maps: 150 kPa, 10% TPS) [help: settings-boost_control-air_bleed_targets] [maps: AirBleedTarget Virtual Blowoff MAP Threshold].
- Controls are disabled in all 6 base maps (`AirBleedOutput Enable` 0) [maps: AirBleedOutput Enable].
- `EWastegate *` settings (enable 1 and 2, P I D, test value) exist in 165 base maps, all zero. They date from 1.133, and log channels E-Wastegate Target Position [666] and Duty 1, 2 [667, 668] exist, but the help has no page for them. Treat as undocumented [maps: EWastegate Enable 1] [mtune: ecuSettingsDefinitions.xml, ecuRealtimeDataDefinitions.xml].

## 7. Fans

Output "Radiator FAN 1/2" (relay, on/off) and "Radiator FAN PWM" [help: output_functions-engine_fan, output_functions-radiator_fan_pwm].

- Start temperature 1 and 2 (`Fan Ctrl Temp`, `Fan Ctrl Temp2`), hysteresis (`Fan Ctrl Hysteresis`, normal 2 degC), on delay (1.157), disable above speed, run on A/C, disable when engine off (`Radiator Fan not when off`) [help: output_functions-engine_fan, software_releases-1_157].
- Base maps: start 86 degC in 64 maps; temperature 2 is 0 in 163 (inferred as unused); hysteresis 2 in 154 [maps: Fan Ctrl Temp, Fan Ctrl Temp2, Fan Ctrl Hysteresis].
- Dual fan mode: one output at a time, or both can be on. Help example: fan 1 at 86 degC, fan 2 also on at 90 degC [help: output_functions-engine_fan].
- Invert output: all, PWM only, or on/off only. "Invert all": function off means output on [help: output_functions-engine_fan].
- PWM fan: duty table, frequency, "off below duty", max duty (1.149). Some of the other settings are unavailable in PWM use [help: output_functions-radiator_fan_pwm]. PWM duty table names: `Radiatorfan PWM Duty Table`, `Radiatorfan PWM Freq`, `Radiatorfan PWM MaxDuty` [maps: Radiatorfan PWM MaxDuty].
- Post key cooldown needs the ECU power hold relay and an external relay [help: output_functions-engine_fan]. `Fan Ctrl Aftercool *` [maps: Fan Ctrl Aftercool Time].
- Fan override input forces the fan on regardless of settings and also extends power hold [help: input_functions-fan_override].
- Fail-safe: error 12 (CLT sensor) turns the fan on as a safety measure. The page text says "Throttle sensor", but its title and wiring text are the CLT sensor [help: information-error_codes-12].
- Idle up before fan start: idle control setting, `Idle RadFan Duty Up` [help: software_releases-1_116] [maps: Idle RadFan Duty Up].

## 8. Electric water pump

On/off and PWM output functions [help: output_functions-electric_waterpump_control_on_or_off, output_functions-electric_waterpump_control_pwm].

- On/off: pulses before target temperature to avoid hot spots, short pulses when cold, more frequent as temperature rises, fully on from 6 degC below target [help: output_functions-electric_waterpump_control_on_or_off].
- PWM: 40% duty constantly from 6 degC below target, ramping to 100% at the target (vendor text). The min duty setting is "used in normal operation", so check which one wins on your firmware [help: output_functions-electric_waterpump_control_pwm].
- Target fixed or table (1.154). Control band: inside it duty does not change. Min and max duty, frequency (`PWM Waterpump Freq` 150 Hz in 163 maps) [help: output_functions-electric_waterpump_control_pwm] [maps: PWM Waterpump Freq].
- Warmup: On/Off pulses at warmup duty, or constant duty until within 10 degC of target. A 300 s warmup timeout then disables the warmup control [help: output_functions-electric_waterpump_control_pwm].
- "Off below CLT" with and without engine running. Max duty setting once leaked into the on/off pump (fixed 1.151) [help: software_releases-1_151].
- PWM output types: regular, Pierburg CWA400, CWA400 inverted, BSD bus. Since about March 2024 the CWA400 only takes LIN bus; PWM control no longer works, only on/off [help: output_functions-electric_waterpump_control_pwm].
- Bleed mode: timed duty pattern (full, off, partial) for air purging; stops after about 5 minutes or above 500 rpm [help: output_functions-electric_waterpump_control_on_or_off].
- Override input forces the pump on and extends power hold [help: input_functions-electric_waterpump_override].

## 9. A/C clutch

Needs input "AC request/idle up" and an output "AC magnetic clutch" [help: output_functions-ac_magnetic_clutch]. Some OEM CAN protocols provide the request.

- Settings: disable above TPS, min and max engine rpm (min 600 gives "engine started" behaviour), activation delay (to let idle rise first), reactivation delay (stops oscillation), min and max A/C pressure [help: output_functions-ac_magnetic_clutch]. Set both pressures to 0 with no sensor [help: output_functions-ac_magnetic_clutch].
- Pressure unit is not stated. Base map values 16 to 22 suggest bar [maps: AC Max Pressure]. Leave 0 unless the unit is confirmed.
- A zero or very small reactivation delay caused bugs in 1.121 and 1.122 (fixed). Run a current firmware [help: software_releases-1_121, software_releases-1_122].
- Idle compensation: `Idle AC Duty Up`, `Idle closedloop AC RPM` [maps: Idle AC Duty Up].

## 10. Fuel pump

- Relay output: on for the prime time after power up (default 3 s, `Pump Prime Time`; 150 of 165 maps hold 3), then on from the first crank trigger signal; it switches off immediately when trigger signals are lost [help: output_functions-fuel_pump_relay, settings-fuel-fuel_prime] [maps: Pump Prime Time].
- PWM fuel pump control: PWM output, with a cranking duty (1.142), see PWM CAN module. Legacy Supra 2JZ function: do not use in new installs [help: output_functions-pwm_fuel_pump_control, output_functions-supra_2jz-gte_fuel_pump_control, software_releases-1_142].
- Fuel pump override input: relay and PWM pump go to 100% [help: input_functions-fuel_pump_override].
- Manual prime: with throttle above 95% before cranking, runs the pump (optional run time) then pulses injectors [help: settings-fuel-fuel_prime].
- RealTime value "Fuel pump state" since 1.145 [help: software_releases-1_145].

## 11. Alternator

Output "Alternator control", PI regulator on battery voltage [help: output_functions-alternator_control].

- Output type: normal (high duty = high power) or inverted (low duty = high power) [help: output_functions-alternator_control]. `AltCtrl Invert` holds 0 in 162 maps and 255 in 3; treat 255 as an unset byte [maps: AltCtrl Invert].
- Target voltage fixed or table (1.157). Base maps 14.2 V in 158 [maps: AltCtrl TargetVoltage].
- Frequency must match the alternator. Minimum is 8 Hz (since 1.150). The help example is a Coyote alternator at 120 Hz and warns that a wrong frequency can badly damage engine or alternator. Base maps hold 1000 Hz in 157 maps, so set it on every build [help: output_functions-alternator_control, software_releases-1_150] [maps: AltCtrl Freq].
- Min duty, max duty fixed or table. Use an engine run time axis on the max duty table so the alternator does not load the engine to a stall right after start. Base maps: max 90% [help: output_functions-alternator_control, software_releases-1_149] [maps: AltCtrl MaxDuty].
- P and I only; no D [help: output_functions-alternator_control].
- BSD alternator control is separate (`BSD1 Alt Voltage`) [help: software_releases-1_157] [maps: BSD1 Alt Voltage].

## 12. Flaws to look for

- Closed loop enabled while the open loop duty table is empty or untuned. Check the table first [help: settings-boost_control-closed_loop_pid].
- "Control enable: always active" with the engine off or at idle: solenoid pulsing for no reason, or the wastegate over-driven when the table duty is high at low MAP [help: settings-boost_control-closed_loop_solenoids].
- Activation MAP above the real boost threshold or wrongly in baro mode, so PID starts late; or, before 1.159, a target table that never exceeds the activation MAP, so it never regulates.
- Air bleed in position control with the end-stop current limit off.
- Target table in the wrong reference (absolute vs above baro) after copying from another tune: a 200 target is 1 bar boost in one and 2 bar in the other.
- Spool threshold larger than the target minus activation MAP: stage 3 never reached, boost sits on table duty.
- PID with D = 0 and big I and no I limiter: overshoot after stage 2 to 3. Check the limiter state and `ClosedBoost PID On Delay`.
- Ramp "ramp only up, instant down" with a very slow ramp rate: after traction loss at full pedal the target falls only at the ramp rate.
- Gear adjustment cells above 100% on firmware older than 1.129.
- Back pressure mode with non-zero cells in `ClosedBoost Duty Table`, or a non-gauge top-can sensor.
- Predefined solenoid selected and dead time expected to work.
- Alternator frequency left at 1000 Hz. Water pump set to Pierburg CWA400 PWM on a post-2024 pump.
- Fan 2 start below fan 1 start, or hysteresis larger than the gap between the two.
- A/C min and max pressure non-zero without a pressure sensor.
