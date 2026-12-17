# MaxxECU: scripting and programmable logic

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. Which tool for which job
- 2. Units, resolution and int16 limits
- 3. User tables
- 4. Internal output system, user outputs, custom expressions
- 5. Virtual digital inputs (legacy)
- 6. Counters and timers
- 7. Rate of change
- 8. Bit builder channels
- 9. Math channels
- 10. Mini scripts
- 11. Mini script outputs
- 12. User PWM, pulse, frequency/duty, stepper
- 13. User PID
- 14. Lua user scripts: summary
- 15. Capacity table and version history
- 16. Flaws to look for

The full Lua API, worked Lua examples and Lua limits are in [lua.md](lua.md).

## 1. Which tool for which job

| Job | Use | Where it runs | Notes |
| --- | --- | --- | --- |
| On/off from up to 5 conditions, drives a pin | User output | all ECUs | Conditions A-E, delays, latch, flash [help: output_functions-user_output] |
| Conditions that press an input function (launch, logging, anti-lag) | Internal output system | all ECUs | Same logic as user output, no pin. Replaces virtual inputs [help: settings-advanced-internal_output_system, settings-advanced-virtual_digital_inputs] |
| Momentary button to latching switch | Counter (0..1, reset at limits) plus internal output | all | [help: advanced-toggle_functions] |
| Time window or stopwatch | Timer input functions, or SETTMR/GETTMR in a mini script | all | [help: settings-inputs_timer, advanced-mini_scripts] |
| New value from at most 5 inputs | Math channel, function MINI SCRIPTS | all | Fixed formulas are frozen, vendor says use mini scripts [help: settings-advanced-math_channels] |
| Derivative of any channel | Rate of change channel | all | [help: settings-advanced-rate_of_change] |
| Value looked up by axes, usable as axis or as a sensor | User table | all | [help: settings-advanced-user_tables] |
| Status byte for a CAN message | Bit builder, then CAN output | all | [help: settings-advanced-bit_builder_channels] |
| Output with logic (hold-off, latch, ramp) in 10 lines | Mini script output (4) | all | on/off or PWM [help: output_functions-mini_script_outputs] |
| Table-driven PWM or fixed-duty PWM pin | User PWM | all | [help: output_functions-user_pwm] |
| Closed-loop actuator, own sensor | User PID | all | [help: output_functions-user_pid] |
| Read or send arbitrary CAN, virtual sensors, state machines, storage | Lua user scripts | GEN2 only | [help: advanced-lua_user_scripts] |
| Survive power-off | Counter "save when not powered", or Lua `store` | all / GEN2 1.162+ | [help: input_functions-counters, advanced-lua_user_scripts-api_reference-store] |

Rule of thumb: use the lowest tool that does the job. Conditions and delays belong in an
internal or user output. One formula belongs in a math channel. Anything needing loops, strings,
CAN frames or 32-bit integers needs Lua, so GEN2. Mini scripts have no loops and no functions [help: advanced-mini_scripts].

Which ECU is "GEN2": the Lua page lists MINI, STREET, SPORT, RACE, RACE H20 and PRO as GEN1 [help: advanced-lua_user_scripts].
Product names repeat across generations. GEN2 RACE, GEN2 SPORT and GEN2 TRACK exist [pdf: race-gen2, sport-gen2, track-gen2].
Check the hardware before promising Lua. See [hardware.md](hardware.md).

## 2. Units, resolution and int16 limits

- Real-time values are int16 inside the ECU with a scale (resolution). Examples: RPM 1250 stored 1250 (scale 1); CLT 85 C stored 850 (0.1); battery 12.54 V stored 1254 (0.01) [help: settings-advanced-user_tables].
- Rule from the vendor: every value in one comparison or table must use the same resolution. The help's bad example is a user table at 0.01 feeding a throttle target table that expects 0.1, so 25 % arrives as something else [help: settings-advanced-user_tables].
- Find a channel's scale in the real-time view (decimals shown) or in `ecuRealtimeDataDefinitions.xml` in the MTune folder, parameter `scale` [help: settings-advanced-user_tables].
- Resolution choices for user tables and math channel outputs: 1 (-32768..32767), 0.1 (-3276.8..3276.7), 0.01 (-327.68..327.67), 0.001 (-32.768..32.767). Changing the resolution rescales stored table values [help: settings-advanced-user_tables, settings-advanced-math_channels].
- On a math channel the resolution is for the output only, not for the inputs [help: settings-advanced-math_channels].
- 0.1 is the most used resolution in MaxxECU [help: settings-advanced-user_tables].
- Mini scripts calculate in 32-bit float and convert the result to the scaled int16 on return [help: advanced-mini_scripts]. A result outside the output range will not fit. Behaviour out of range (clip or wrap) is not documented.

## 3. User tables

- A user table is a normal table whose output is a new real-time value. It can be the axis source of any table where axes can be changed (main VE, ignition and so on) [help: settings-advanced-user_tables].
- Settings: name, unit, resolution, smoothing alpha, "use as analog input function" [help: settings-advanced-user_tables].
- Smoothing alpha is exponential: 0 % = off, 90-95 % recommended. A high value slows the response [help: settings-advanced-user_tables].
- "Use as analog input function" binds the table result to an analog input function in place of a pin. The final (smoothed) table value is what the function sees. The vendor example fakes the speed input of the pedal-to-throttle table to open the throttle more at speed [help: settings-advanced-user_tables].
- Tune names: `UserTable1 data` ... `UserTable20 data`, `Usertable 1 Enable`, `UserTable1 Scale`, `UserTable1 Smoothing Alpha`, `UserTable1 Smoothing Enable`, `UserTable1 TextName`, `UserTable1 TextUnit`, `UserTable1 AINClass` [maps: UserTable1 data]. 20 tables: 12 since 1.133, 8 more in 1.137 [help: software_releases-1_133, software_releases-1_137].
- Release notes: ethanol set from a user table has an internal limiter (1.154); an old bug ignored the table enable (fixed 1.129) [help: software_releases-1_154, software_releases-1_129].
- Axis sources in the tune are real-time IDs. See [tables.md](tables.md) for table structure.

## 4. Internal output system, user outputs, custom expressions

Same logic block in both. A user output drives a physical output (assign it under Outputs, Output Config). An internal output has no pin and only presses input functions. Menu: Advanced, Internal output system [help: settings-advanced-internal_output_system, output_functions-user_output].

- Up to five conditions A-E. Each is a variable, a comparison operator, a value, and hysteresis (see below) [help: settings-advanced-internal_output_system, software_releases-1_106].
- Since 1.106 a condition can compare two variables, not just a constant [help: software_releases-1_106].
- Hysteresis example: ON above 90 C, OFF below 85 C [help: settings-advanced-internal_output_system].
- Output function: predefined combination (for example `(A and B) or C`) or a custom Boolean expression. Custom expressions are available on user outputs 1-5 and internal outputs 1-5 only [help: custom_expressions, software_releases-1_136].
- Expression syntax: variables A-E, `&` AND, `|` OR, `!` NOT, parentheses. AND and OR have the same precedence, evaluated left to right. Always bracket: `A & (B | C)` [help: custom_expressions].
- Turn-on delay and turn-off delay in seconds [help: settings-advanced-internal_output_system].
- Output mode: Normal, Inverted, Latch push ON / push OFF (each activation toggles), Latch push ON / long push OFF [help: settings-advanced-internal_output_system]. Latch options added to all in 1.146 [help: software_releases-1_146].
- Output flash: none, slow or fast while active, slow or fast while inactive. For lamps and LEDs [help: settings-advanced-internal_output_system].
- "Input function to control": the chosen digital input function is active while the result is true. Since 1.106 one block can press two input functions [help: software_releases-1_106].
- Output enabled = Disable forces the conditions false. An inverted output therefore stays physically ON while disabled [help: settings-advanced-internal_output_system, output_functions-user_output].
- Rule: when an input (DIN x) is the source of an internal output, do not also assign a function to that same input [help: advanced-toggle_functions].
- Tune names for a condition block: `GPO N In A ID`, `In A Compare`, `In A Op`, `In A Hysteresis`, `In A Second Var ID`, same for B, C (hysteresis), D, E, plus `GPO N Final Op`, `Expression`, `On Delay`, `Off Delay`, `Output Blink`, `Output Invert`, `VDIN Func` [maps: GPO 1 In A ID]. Hysteresis and second-variable fields exist only for A (and hysteresis for B, C) in the tune. Conditions D and E have none. [maps: GPO 1 In A Hysteresis]. The help does not say that D and E lack hysteresis. 40 such blocks in the tunes. The help does not map them to "user output n" [maps].
- Examples in the help: start logging on `(A and B) or C` (RPM > 3000, MAP > 140 kPa, error count > 0) with 120 s turn-off delay; one DIN pressing anti-lag and traction-control-disable; MDash switch plus boost level 3 selecting the second rev limit [help: settings-advanced-internal_output_system].
- Counter value is selectable as a condition variable: `Counter 1 Value == 1` [help: advanced-toggle_functions].
- The vendor prefers the advanced warning system for plain warning lamps [help: output_functions-user_output].

## 5. Virtual digital inputs (legacy)

The page says to use the internal output system instead. A virtual input pairs a user output condition with an input function [help: settings-advanced-virtual_digital_inputs]. Tunes still carry `Virtual inputs PinFunc N` and `OutpFunc N` [maps: Virtual inputs PinFunc 1]. Convert on review: one internal output block does the same.

## 6. Counters and timers

Counters [help: input_functions-counters, advanced-toggle_functions]:
- Input functions "Counter X up" (and other control inputs) make a "Counter X" settings page appear under Inputs. Each press steps the counter [help: input_functions-counters].
- Settings: mode ("Reset at limits" is the option shown), save when not powered (Enable or Disabled), min value, max value [help: input_functions-counters].
- With min 0, max 1 and reset at limits it flips 0, 1, 0, 1. That is the toggle switch [help: advanced-toggle_functions]. Other mode options are not listed in the help.
- Tune: `Counter1 Mode`, `Counter1 MinVal`, `Counter1 MaxVal`, `Counter1 Save`, `Counter1 TextName`, up to Counter6 [maps: Counter1 Mode]. Defaults seen: min 0, max 100, save 0 [maps: Counter1 MaxVal]. 1.116 fixed counters not resetting to Min value [help: software_releases-1_116].
- Counters can be driven by internal outputs [help: input_functions-counters].

Timers [help: settings-inputs_timer, input_functions-timer-start_stop_reset]:
- Input functions: Timer X start/stop/hold/reset. "Hold" added in 1.151 [help: software_releases-1_151].
- Modes: Disabled; run when active, reset when inactive; run when active, count backwards to zero when inactive; run when active, restart at max; run when active, reset/stop with reset input; run when active, reset with reset-input pulse; start with pulse, stop/reset with reset input [help: settings-inputs_timer].
- Max timer value in seconds. The timer stops at max [help: settings-inputs_timer].
- Tune: `Timer 1 Enable` (mode code), `Timer 1 StopTime`, `Timer 1 Scale`, `Timer 1 Textname`, up to Timer 6. Common stop times 300 and 600 [maps: Timer 1 StopTime]. Mode numbers: not worked out, weak evidence.
- Timers and counters combine: counter steps, timer gates, internal output reads both [help: input_functions-timer-start_stop_reset].
- Do not confuse with the 8 mini-script timers (section 10) or the launch "time after launch" timer.

## 7. Rate of change

Menu: Advanced, Rate of change. Measures current minus previous sample, applies exponential filtering, scales to a time base [help: settings-advanced-rate_of_change].
- Scaling: 1000 ms = change per second (resolution 0.1); 100 ms = per 0.1 s (0.1); 10 ms = per 0.01 s (resolution 1.0) [help: settings-advanced-rate_of_change].
- Result limited to -32000..32000 raw, i.e. -3200.0..3200.0 at 0.1 [help: settings-advanced-rate_of_change]. All 8 channels are defined with scale 0.1 and that range [mtune: ecuRealtimeDataDefinitions.xml]. The help lists the 10 ms base as resolution 1.0, which does not fit a 0.1 channel. Check the real channel in the log before comparing it with a threshold. Pick the time base so values stay inside. Fast signals need the short base, slow ones the long base.
- Exponential smoothing alpha 0-99 %. Use 85-95 % if filtering is needed. Higher means more filter [help: settings-advanced-rate_of_change].
- Source variable is any real-time value; check its resolution (section 2).
- Use: as a 4D axis. The vendor example selects among six boost tables by suspension-shock-sensor rate [help: settings-advanced-rate_of_change].
- Tune: `RateOfChange 1 Enable`, `RT Index`, `Scaling`, `Alpha`, `TextName`, `TextUnit`, 8 channels [maps: RateOfChange 1 Alpha]. 1.116 introduced it [help: software_releases-1_116].

## 8. Bit builder channels

Build one byte (bits 0-7, bit 0 is the rightmost) from conditions, as the source of a CAN output [help: settings-advanced-bit_builder_channels].
- Each bit: Always 0, Always 1, or user condition [help: settings-advanced-bit_builder_channels].
- Vendor example: a fan controller listens to ID 0x400 byte 0 bit 1. Bit 1 is a condition on coolant above 90 C, other bits Always 0. In CAN Outputs use "BIT BUILDER X" as the variable [help: settings-advanced-bit_builder_channels].
- Because the whole byte is sent, bits you do not map go out as 0 and may overwrite bits that the receiver uses.
- Tune: `BitBuild 1 Enable`, `BitBuild 1 Bit 0 Enable/ID/Op/Compare`, 3 channels on the ECU (1.132) and `PDM1 BitBuild ...` 6 on a PDM (1.136) [maps: BitBuild 1 Bit 0 ID, PDM1 BitBuild 1 Enable; help: software_releases-1_132, software_releases-1_136].
- Lua alternative for bytes with several fields: [lua.md](lua.md). CAN setup: [can.md](can.md).

## 9. Math channels

Menu: Advanced, Math channels. Ten channels (6 in 1.133, 4 more in 1.140) [help: software_releases-1_133, software_releases-1_140; maps: Math 10 Function].
- Settings: name, unit (free text, shown in the logger), output resolution, smoothing alpha (0 off, 90-95 % recommended), function, terms A-E [help: settings-advanced-math_channels].
- Each term is a constant or a variable (any real-time value, including user tables) [help: settings-advanced-math_channels].
- Function = Not used, MINI SCRIPTS, or one of 18 fixed formulas, for example `A+B`, `(A*B)+C`, `(A*B)/C`, `((A/B)+C)*D`, `A*B*C*D*E`. The vendor will add no new fixed formulas [help: settings-advanced-math_channels].
- Imperial units: the equation must include the conversion [help: settings-advanced-math_channels].
- Fixed-formula bugs in old firmware, relevant when reviewing a tune from an old base: multiplication by a negative factor wrong (fixed 1.136); `((A*B)/C)+D` was shown as `-D` in MTune (fixed 1.140); calculation fix in 1.124 [help: software_releases-1_136, software_releases-1_140, software_releases-1_124].
- Tune: `Math N Function`, `Math N Const 1..5`, `Math N Var 1..5`, `Math N VarType 1..5`, `Math N Scale`, `Math N Smoothing`, `Math N TextName`, `Math N TextUnit`, and the script as `<MiniScript name="Math N Script">` [maps: Math 1 Function]. In the 172 shipped maps no Math script contains text [maps]. Function value 255 appears in 97 of the maps for channel 1. Its meaning is not worked out.
- Empty math or mini-script outputs used to trigger a false Read/Write prompt in MTune (fixed 1.162.1) [help: software_releases-1_162_1].

## 10. Mini scripts

A small formula language (MTune 1.161, 2026-07-20) on all ECUs, GEN1 and GEN2. Used in math channels and mini script outputs [help: advanced-mini_scripts, software_releases-1_161].

Syntax:
- A formula alone is the result. No `return`, no semicolon: `A*0.5+10` [help: advanced-mini_scripts].
- With `if` you must write `return` for every result. The one-line form works only when there is no `if` [help: advanced-mini_scripts].
- `if / elseif / else / end`. Comparisons `> < >= <= == !=`. Logic `and or not` [help: advanced-mini_scripts].
- `local name = expr`, at most 8 locals, declared at first use [help: advanced-mini_scripts].
- Comments start with `--` [help: advanced-mini_scripts].
- Inputs A, B, C, D, E: read-only, cannot be shadowed by a local. Live values: `RTDATA.NAME` (read-only). The editor autocompletes the names after `RTDATA.` [help: advanced-mini_scripts].
- Number literals: `5`, `12.34`, `1.5e-3`, hex `0x0F`, binary `0b1100` [help: advanced-mini_scripts].
- Operators: `+ - * / % **` and bitwise `& | ^ ~ << >>` [help: advanced-mini_scripts].
- Bitwise operands are forced to 16-bit unsigned 0..65535: fraction dropped, wider values wrap, shift of 16 or more gives 0. `~A` flips 16 bits [help: advanced-mini_scripts]. Use brackets with comparisons: the vendor writes `A & 0b0100 != 0`, whose precedence the page does not state. Write `(A & 4) != 0`.

Functions (all documented):

| Group | Functions |
| --- | --- |
| Basic | `ABS SIGN SQRT POW EXP LOG` |
| Trig (radians) | `SIN COS TAN` |
| Rounding | `FLOOR CEIL ROUND` |
| Range | `MIN(x,y) MAX(x,y) CLAMP(x,lo,hi) LERP(a,b,t) MAP(x,inMin,inMax,outMin,outMax)` |
| Validity | `ISNAN(x)` gives 1 if invalid |
| Globals | `GET(i)`, `SET(i,x)` (returns x), i = 0..7 |
| Timers | `GETTMR(i)` seconds left, `SETTMR(i,s)` (returns s), i = 0..7 |

- `MAP` clamps to the output range and accepts falling ranges, e.g. `MAP(x,44,-10,0,123)` [help: advanced-mini_scripts].
- Globals and timers are shared by every expression on the ECU. Give each job its own number and note it somewhere. A clash is silent [help: advanced-mini_scripts].
- Timer: counts down by itself, stops at 0. Ticks of 1 ms for short times, whole seconds for very long ones. `SETTMR(i,0)` or negative = already finished. Calling `SETTMR` again restarts. Test with `GETTMR(i) <= 0` [help: advanced-mini_scripts]. Where the switch from ms to s happens is not given.
- Errors: divide by zero gives 0, `SQRT` of a negative gives 0, `LOG` of zero or less gives 0. A runaway formula is cut by a work limit and the result is 0 [help: advanced-mini_scripts]. A zero result from a failed calculation looks like a real zero. `A / MAX(C, 0.001)` keeps a large quotient where you want one [help: advanced-mini_scripts].
- Not available: loops, own functions, strings, more than 8 locals, writing A-E or RTDATA [help: advanced-mini_scripts].
- Not documented: how often a script runs, whether `GET` starts at 0, whether globals and timers survive power-off, the work-limit size, the RTDATA name list (autocomplete only).
- Frozen-value detector in the help: store last value with `SET`, compare to the live value, restart a 2 s timer on any change, return 1 when the timer is 0 [help: advanced-mini_scripts]. It depends on the script running faster than the sensor updates.

Own examples (functions as documented above):

```
-- Math channel: A = target, B = actual. Error clamped to +-50
return CLAMP(B - A, -50, 50)
```
```
-- Mini script output, on/off: stays on 10 s after the last time the condition was true. Timer 2 reserved here.
if RTDATA.RPM > 300 and RTDATA.COOLANT_TEMP > 95 then
 SETTMR(2, 10)
end
if GETTMR(2) > 0 then
 return 1
end
return 0
```
```
-- Latch: A sets, B resets (B wins). Global 4 reserved here.
if A > 0 then
 SET(4, 1)
end
if B > 0 then
 SET(4, 0)
end
return GET(4)
```
```
-- Mini script output, PWM: duty ramps 0..100 % between 85 and 100 C (MAP clamps outside the range)
return MAP(RTDATA.COOLANT_TEMP, 85, 100, 0, 100)
```
The coolant examples assume RTDATA.COOLANT_TEMP is in degrees C, as the vendor examples do (`> 90`) [help: output_functions-mini_script_outputs].

## 11. Mini script outputs

Menu: Output functions, Mini script output X. Four outputs (1.161), GEN1 and GEN2 [help: output_functions-mini_script_outputs, software_releases-1_161].
- Settings: description, enabled, mode (on/off or PWM), PWM frequency when PWM [help: output_functions-mini_script_outputs]. The help's two bullets under "Enabled" both say "Disabled": a typo.
- On/off mode: return 1 for on, 0 for off. PWM: return duty 0-100 [help: output_functions-mini_script_outputs].
- A negative return means "do not change the output" (vendor transfer-pump example). The page shows it for PWM. The on/off case is not stated [help: output_functions-mini_script_outputs].
- Tune: `MiniscriptOutput N Enable`, `Mode`, `PWM Freq`, `Script`, `TextName`, `VDIN Func` (it can also press an input function) [maps: MiniscriptOutput 1 Mode]. `VDIN Func` is not mentioned in the help.
- A removed mini script could stay active and disturb a reassigned output (fixed 1.161.3). Old firmware: re-check [help: software_releases-1_161_3].
- Vendor example: pump starts on an AIN5 button, runs 120 s or until fuel level above 95 %. It uses `SETTMR` on a button level, so every call restarts the timer while the button is held [help: output_functions-mini_script_outputs].

## 12. User PWM, pulse, frequency/duty, stepper

User PWM (6 channels; 3 added in 1.127) [help: output_functions-user_pwm, software_releases-1_127; maps: GPPWM6 Frequency]:
- Rate: frequency 5-500 Hz, or period 1-5000 ms for slow rates. Period entry since 1.136; very low periods were internally limited until 1.157 [help: output_functions-user_pwm, software_releases-1_136, software_releases-1_157].
- On condition: not used (always) or enabled with an activation condition on any real-time value [help: output_functions-user_pwm].
- 100 % condition: when true the duty table is ignored and the output is 100 %. Without it the output follows the duty table, whose axes can be changed like any table [help: output_functions-user_pwm].
- Vendor uses: gauge drive (Toyota 1GR-FE CLT gauge, Suzuki Jimny CLT gauge at 1 Hz, 54-92 % duty, response about 5 s) [help: output_functions-user_pwm].
- Tune: `GPPWM1 Frequency`, `PeriodMode`, `PeriodTime`, `On Cond Enable`, `On ID/Op/Compare`, `Max Cond Enable`, `Max Duty`, `Min Duty`, `Table N data` [maps: GPPWM1 Frequency]. `Min Duty` and `Max Duty` are not in the help.

User pulse (2 channels) for servos and oil pumps [help: output_functions-user_pulse; maps: GPPulse2 Enable]:
- Pulse width mode: 0-30 ms at 1 us resolution, or 0-30 s at 1 ms. Frequency mode: 0-3200 Hz or 0-3200 pulses per minute. Both from tables. Activation: always, or user condition [help: output_functions-user_pulse]. Added in 1.151 [help: software_releases-1_151].

User frequency/duty (2 channels) [help: output_functions-user_frequency_or_duty; maps: GPFreq2 DutyMode]:
- Frequency from a table, duty fixed at 50 % or from a table. Target frequency refreshed about 1 kHz, actual frequency updated at each edge. Minimum 1 Hz (was 5 Hz until 1.149) [help: output_functions-user_frequency_or_duty, software_releases-1_149]. Vendor: speedometer and fuel-consumption meter on a Volvo V70.

User stepper motor (2 channels; 1.121) [help: output_functions-user_stepper_motor, software_releases-1_121; maps: Stepper2 Enable]:
- Bipolar steppers only on bridge outputs GPO 11-14. Unipolar on any output [help: output_functions-user_stepper_motor].
- Step mode (no feedback): homes at power-up and drives into the end stop, 0 % = home, 100 % = step count. Closed loop: position from an analog input, deadband setting, no homing [help: output_functions-user_stepper_motor].
- Hold current is a PWM duty %; 50 % gives about 6 V on the output [help: output_functions-user_stepper_motor].
- Error code 113: user stepper 1 too far from target (since 1.151) [help: software_releases-1_151]. See [error-codes.md](error-codes.md).

## 13. User PID

Four channels: the page says four and tunes carry `GPPID1`-`GPPID4`. Release notes add 2 channels in 1.144 and 2 in 1.146, so the older count was lower [help: output_functions-user_pid, software_releases-1_144, software_releases-1_146; maps: GPPID4 Enable]. Introduced 1.120. For actuators such as active aero on H-bridge outputs [help: output_functions-user_pid].

Formula: `Output = FF + P*error + I*sum(error) - D*delta_error +- deadtime`, clamped between min and max duty [help: output_functions-user_pid]. The sign convention of `error` is not stated.

| Setting | What it does |
| --- | --- |
| Control enabled | Disabled (accumulators reset); test mode (fixed test duty, PID bypassed); enabled always; enabled with the digital input "User PID X enable control" [help: output_functions-user_pid, input_functions-user_pid_enable_control] |
| Process variable | Any channel, range -3200.0..3200.0; normally a 0-100 % analog input [help: output_functions-user_pid] |
| Target | A target value table [help: output_functions-user_pid] |
| Direction | Normal: more duty raises the process variable. Inverted: more duty lowers it (1.160) [help: output_functions-user_pid, software_releases-1_160] |
| Mode | Solenoid control (deadtime compensation) or motor control (none) [help: output_functions-user_pid] |
| PWM frequency / PID frequency | PID rate never above PWM rate. 100-200 Hz suits most [help: output_functions-user_pid] |
| Min / max duty | Limits. Negative duty goes to the second (inverted) PWM output if configured. A single output clamps negatives to 0 [help: output_functions-user_pid] |
| Deadtime | Set to a pulse width just below where the valve starts to flow: `10 * start_flow% / frequency` ms. 24 % at 50 Hz = 4.8 ms, use about 4.3 ms [help: output_functions-user_pid] |
| Gains | Fixed values, or P/I/D tables (tables on PID outputs 1 and 2 only) [help: output_functions-user_pid, software_releases-1_157] |
| D filter | None, low, medium, high. The help labels "low (fast processes)" as strong filtering and "high (slow processes)" as light filtering, so the names run against the effect. Read the description, not the name [help: output_functions-user_pid] |
| I limiter | Default +-50 %, table +/-, or table positive only [help: output_functions-user_pid, software_releases-1_149, software_releases-1_154] |
| Feed-forward | Disabled, or a duty added before the PID terms, from a table [help: output_functions-user_pid] |

- Process and target must have the same resolution. A bug with different resolutions was fixed in 1.150 [help: software_releases-1_150].
- Deadtime added in 1.129, D filter in 1.136, I limiter in 1.149, PID tables in 1.157 [help: software_releases-1_129, software_releases-1_136, software_releases-1_149, software_releases-1_157].
- Tune: `GPPID1 Enable`, `Mode`, `Direction`, `Process RT Index`, `Setpoint Table data`, `PID Freq`, `PWM Freq`, `PGain`, `IGain`, `DGain`, `Use PID Tables`, `DTerm Filter`, `ILimiter Enable`, `ILimiter Table data`, `FF Enable`, `FF Table data`, `Deadtime`, `MinDuty`, `MaxDuty`, `TestDuty` [maps: GPPID1 Enable].
- Built-in controllers (boost, idle, DBW, cruise) have their own PID: [airpath.md](airpath.md), [idle.md](idle.md). General PID theory page: [help: information-pid_control].

## 14. Lua user scripts: summary

Full detail in [lua.md](lua.md). Short form:
- GEN2 hardware only. MTune 1.160 (2026-04-21) first, later builds add features (section 15) [help: advanced-lua_user_scripts, software_releases-1_160].
- Lua 5.5. Four script slots, each its own thread, below the engine control in priority [help: advanced-lua_user_scripts].
- Ten script outputs, twelve virtual digital inputs, twelve virtual analog inputs, 4 script slots, up to 96 script RT-values [help: advanced-lua_user_scripts-api_reference-io, software_releases-1_161].
- No `io`, `os`, `debug`, `package` libraries. `io` is the ECU API [help: advanced-lua_user_scripts-api_reference].
- Choose Lua over mini scripts when you need CAN frames, state machines, 32-bit integers, persistent storage or loops [help: advanced-mini_scripts].

## 15. Capacity table and version history

| Item | Count | Source |
| --- | --- | --- |
| User tables | 20 | [help: software_releases-1_137; maps: Usertable 20 Enable] |
| Math channels | 10 | [maps: Math 10 Function] |
| Rate of change channels | 8 | [maps: RateOfChange 8 Enable] |
| Bit builders | 3 (PDM: 6) | [help: software_releases-1_132, software_releases-1_136] |
| Counters, timers | 6 each | [maps: Counter6 Mode, Timer 6 Enable] |
| Mini script outputs | 4 | [help: software_releases-1_161] |
| User PWM / pulse / freq-duty / stepper / PID | 6 / 2 / 2 / 2 / 4 | [maps: GPPWM6, GPPulse2, GPFreq2, Stepper2, GPPID4] |
| Mini script globals, timers, locals | 8, 8, 8 | [help: advanced-mini_scripts] |
| Lua slots, script RT-values | 4, 96 | [help: software_releases-1_160, software_releases-1_161] |
| Lua outputs, DIN, AIN | 10, 12, 12 | [help: advanced-lua_user_scripts-api_reference-io] |

Counts of user outputs and internal outputs are not stated in the help. The release notes add blocks in steps (1.136: 6 more user outputs; 1.137: 12 more internal outputs; PDM adds its own) [help: software_releases-1_136, software_releases-1_137].

MTune versions that matter for a review (the tune records the MTune version; see [firmware-versions.md](firmware-versions.md)):
- 1.106 hysteresis, two-variable compare, 5 conditions. 1.116 rate of change. 1.122 math channels. 1.132 bit builder. 1.133 counters, timers, 12 user tables, 6 math. 1.136 custom expressions, PWM period. 1.145 virtual outputs as real-time values. 1.146 latch. 1.160 Lua. 1.161 mini scripts, `smooth`/filter API, 96 RT-values. 1.162 `store`.
- 1.145: any output can be assigned to an RT value for CAN outputs, bit builders and tables [help: software_releases-1_145].

## 16. Flaws to look for

- Two mini scripts using the same `SET`/`GET` index or `SETTMR` timer. Look for repeated numbers across all math channels and outputs.
- Mixed resolutions: a user table at 0.01 feeding a 0.1 table, a PID with process and target at different scales, comparisons against a channel whose scale was never checked [help: settings-advanced-user_tables].
- Inverted user output left Disabled: the pin is ON [help: output_functions-user_output].
- Expression with `A | B & C` and no brackets: equal precedence, left to right [help: custom_expressions].
- Internal output reading a DIN that also has its own input function [help: advanced-toggle_functions].
- Counter toggle where min/max are not 0/1, or without the intended reset mode.
- Mini script that returns a value outside the channel's int16 range at the chosen resolution.
- Reliance on `/` by zero giving 0 where a limit was meant.
- Math channel still on a fixed formula in a tune made before 1.140 (the `+D` mis-label) or 1.136 (negative multiply).
- Rate-of-change channel with a time base that saturates at 32000 or never leaves 0.
- User PID: deadtime copied from another valve, PID frequency above PWM frequency, enable input never assigned, I limiter left at default with a long dwell.
- Hysteresis assumed on condition D or E: the tune has none [maps].
- Lua points: see the list at the end of [lua.md](lua.md).
