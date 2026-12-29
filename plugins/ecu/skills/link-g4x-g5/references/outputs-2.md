# Link G4X and G5: timers, math blocks, GP H-Bridge, table slots

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Timers
- 2. Math blocks: rules
- 3. Math blocks: function reference
- 4. GP H-Bridge
- 5. Table Allocation
- 6. Runtime values to log
- 7. Flaws to look for
- 8. Not documented

GP Output conditions, Virtual Aux and CAN Aux chains, pin capability: [outputs.md](outputs.md). Ready-made output
functions: [outputs-functions.md](outputs-functions.md).

## 1. Timers

Four timers. `Timer 1` to `Timer 4` can be a table axis or a GP Output condition [help: timers].

| Setting | Meaning [help: timers] |
| --- | --- |
| `Label` | Text for the runtime name |
| `Activation` | The input that resets the timer: digital input or Virtual Aux |
| `Max Time` | The timer stops here and **holds this value** |
| `Polarity` | Reset (held at 0) while activation is off; reset (held at 0) while on; or reset on any change of state, not held |

The help quotes one option text, `Reset when off`: the timer counts while the activation is on. Resolution 0.001 s,
maximum 16,000,000 s [help: timers].

- **`Max Time` must be longer than any upper bound that ends an action.** With `Max Time` = 2.000 and a condition
  `Timer 1 <= 2.000`, the timer parks at 2.000 and the output stays on for as long as the activation holds. The
  help's example uses 5.000 s for that 2 s pulse [help: timers].
- The lower condition `> 0` is needed: without it, `<= 2.000` is also true while the timer is held at 0.
- As a table axis, `Max Time` decides the last cell reached. Vendor example: Virtual Aux 3 on above 120 kPa,
  `Reset when off`, `Max Time` 15 s, 4D fuel table on `Timer 1`: 0% up to 10 s, then +2% per second to 10% at 15 s
  [help: timers] [img: timer.png]. When MAP falls below the threshold, the timer jumps to 0 and the trim goes at
  once.
- With change-of-state polarity the timer restarts on both press and release.
- MAP that dips below the threshold for an instant resets the timer. Add `Off Delay` to the Virtual Aux that
  activates it.
- Fixes: rounding in 6.15.8; timers drifting apart in 6.24.370 / 7.1.370 [help: ecu_firmware_version_information].
- The `Race Timer` is separate, with release or press start and a pause input: [motorsport-2.md](motorsport-2.md)
  section 9.

## 2. Math blocks: rules

Eight blocks. Settings: `Label`, `Parameter a` to `d`, `Decimal Places`, `Equation` [help: math].

- **Everything is metric inside the ECU**, whatever PCLink displays: kPa, degrees C, kph, m, km, Lambda, litres,
  l/100km. The `U` key changes the display only [help: math]. An equation written with psi or AFR numbers is wrong.
- Up to 4 parameters, entered in lower case (`a`, `b`, `c`, `d`); constants may be typed in [help: math].
- Equation limit 30 characters; 20 before 6.24.370 / 7.1.370 [help: math, ecu_firmware_version_information]. Split
  long formulas over blocks; a block can use another block's output, as "any ECU runtime value" [help: math].
- Calculated at 250 Hz (every 4 ms); parameters are sampled at that moment [help: math].
- `Decimal Places` changes the display of the runtime only [help: math]; whether it also rounds the value used by
  other functions is not stated.
- Only one `pk`, `dt`, `av`, `cnt` or `ed` of each kind per block [help: math].
- **Statuses as numbers**: 0 Inactive, 1 Active, 2 Off (CAN data [help: dataforcan]), 3 Fault (CAN DI
  [help: can_inputs_outputs]). In logic any non-zero value is true [help: math]. So `a&b` with a digital input that
  is not set up (2) or in fault (3) gives 1 [assumed: the math block sees the same numbers; bench test]. Write `a=1`,
  for example `(a=1)&(b>200)`.
- **`=` is contradicted.** The math page: exact comparison (`7.9=8.0` gives 0), changed from older firmware that
  cast to an integer first [help: math]. The release notes: 6.29.5 / 7.6.5 added `=`, based on an int32 cast, and
  date no later change (6.29.7 / 7.6.7 only says "Math block parsing issue") [help: ecu_firmware_version_information].
  On measured values use a band, `abs(a-b)<0.5`, which works either way.
- Precedence between operators is not documented. Use brackets around every comparison.

Firmware traps [help: ecu_firmware_version_information]:

| Firmware | Change |
| --- | --- |
| 6.21.12 | Blocks failed when all 20 characters were used |
| 6.23.6 | Loop rate fixed; results of `av`, `dt`, `pk`, `cnt` change, so re-check equations made earlier |
| 6.24.370 / 7.1.370 | `mod` and `pow` fixed, 30 characters, some parameter selections fixed |
| 6.29.5 / 7.6.5 | `=`, `min(a,b)`, `max(a,b)` added |
| 6.29.7 / 7.6.7 | Parsing fix |

Where a block can be a source: GP Output conditions, table axes, GP Speed/RPM/Frequency source [help: gp_speed],
gear position source (since 6.22.8 [help: ecu_firmware_version_information]), APS source (taken directly as 0-100,
without calibration or error limits [help: e-throttle_aps_setup]), Oil Pressure Switch [help: switch-functions], GP
H-Bridge `Enable Input` [help: gphbridge], keypad LED tables, where decimals are floored [help: can_keypads].

## 3. Math blocks: function reference

All rows [help: math]. Examples are the vendor's.

| Syntax | Result |
| --- | --- |
| `+` `-` `*` `/` | Arithmetic |
| `a%b` | Remainder: `6%5` = 1 |
| `a^b`, `pow(a,b)` | Power |
| `sqrt(a)`, `exp(a)`, `ln(a)`, `log(a)` | Root, e^a, natural log, log base 10 |
| `sin(a)`, `cos(a)`, `tan(a)` | Radians (`cos(pi)` = -1) |
| `abs(a)` | Absolute value |
| `ceil(a)`, `floor(a)` | Up / down: `ceil(-25.6)` = -25, `floor(-25.6)` = -26 |
| `int(a)` | "Rounds to a whole number", does not truncate toward zero: `int(3.4)` = 3, `int(-9.7)` = -10 |
| `round(a,n)` | Rounds to n decimals; stored as a float |
| `min(a,b)`, `max(a,b)` | Two arguments; nest for more: `max(a,max(b,c))` |
| `e`, `pi` | Constants |
| `bool(a)` | `bool(7)` = 1, `bool(-2)` = 1, `bool(0.5)` = 0, `bool(0)` = 0 |
| `cmp(a,b)` | -1 if a < b, 0 if equal, 1 if a > b |
| `if(a,b,c)` | b if a is true, otherwise c: `if(5>3,7,2)` = 7 |
| `!a` | 1 if a is 0, otherwise 0 |
| `a&b`, `a\|b` (type a plain bar) | 1 if both are non-zero / if either is non-zero |
| `xor(a,b)` | 1 if exactly one is non-zero |
| `>` `<` `>=` `<=` `=` `!=` | 1 or 0. Not equal is `!=` here, but `/=` in a GP Output |
| `pk(a,s)` | Peak of a. If a does not change within s seconds, the peak returns to the current value. s = 0 holds for ever |
| `dt(a,s)` | Change of a over s seconds |
| `av(a,s)` | Average of 20 evenly spaced samples over s seconds |
| `t` | Seconds since ECU start-up |
| `cnt(a)` | Counts 1 per millisecond while a is not 0; 0 resets it. The result is in **ms**, a Timer is in s |
| `ed(a,b)` | Counts rising edges of a "from less than 1 to greater than 1"; b = 0 resets it |

Reading notes:

- The two `int` examples fit both round-to-nearest and `floor`. Test `int(3.6)` before an equation relies on it.
- `dt` gives a difference, not a rate. For a rate per second divide by s: `dt(a,0.5)/0.5`.
- With `av(a,s)` the sample spacing is s/20: 1.0 s gives one sample every 50 ms, so short spikes are missed.
- Taken literally, `ed` would not count a status going from 0 to 1. Scale it (`ed(a*2,b)`) if the count does not
  move [assumed: test on the bench]. `Off` (2) would count as high.
- `bool(0.5)` = 0 although `!100.1` = 0 treats non-zero as true: do not use `bool` on fractions.
- Misprints on the page: `5>0 = 0` in the "less than" row means `5<0`; `pow(2^5)` should be `pow(2,5)`.
- Vendor examples: `(a*9/5)+32` shows ECT in degrees F; `a/6.895` shows MAP in psi (absolute, because MAP is
  absolute).

Useful patterns within 30 characters [assumed: built from the table, not tested]:

| Need | Equation |
| --- | --- |
| Difference with validity check | `if(c=1,a-b,0)` |
| Oil pressure low against a speed line | `(a>2000)&(b<(a/20))` with a = `Engine Speed`, b = `Oil Pressure` in kPa |
| Electrical load index for the alternator table | `(a=1)*2+(b=1)*2+(c=1)` with fan and AC statuses |
| Condition true for 0.5 s | `cnt(a>200)>500`; the page shows only a plain parameter inside `cnt`, so feed `a>200` from another block if this fails |

## 4. GP H-Bridge

Two bridges (runtimes and fault codes exist for 1 and 2 [help: ecu_fault_codes]), from 6.28.1 / 7.5.1; behaviour
around frequency change and power cycling improved in 6.31.2 / 7.8.2 [help: ecu_firmware_version_information]. For
electronic wastegates, valve lift motors, a throttle body used as blow-off valve, intake runners. Not for the
throttle that controls engine air: it has one analog feedback and fewer checks [help: gphbridge]. All of this
section is from [help: gphbridge] unless marked.

| `Mode` | Behaviour |
| --- | --- |
| `OFF` | Off, settings hidden |
| `Closed Loop - ON` | PID position control. Error detection trips a fault and stops the bridge |
| `Closed Loop - Setup` | Same control, `Error Accumulator` runs, but never faults |
| `Closed Loop - Disabled` | No control; settings, pins and target table stay reserved |
| `Open Loop - ON` | Fully open or fully closed, no feedback |
| `Open Loop - Disabled` | No control, settings stay visible |

Selecting an ON mode before `PWM Output` is set falls back to the matching Disabled mode.

**When it runs.** `Enable Input` must be active (closed loop; `Always On` possible). `When Stalled`: `Off` = only
with the engine running, `Active` = also at standstill. "Running" starts above 400 rpm and ends at 0 rpm. An
inactive `Enable Input` overrides `When Stalled`.

**Closed loop.** Position % = `Feedback Source` voltage scaled by `Fully Closed` (0%) and `Fully Open` (100%).
Target = `Target Table`, both axes free: for an electronic wastegate use the boost control output on one axis.
Drive = `Feed Forward Table` + P + I + D, within `Min Clamp` and `Max Clamp`.

| Setting | Detail |
| --- | --- |
| `Deadband` | An absolute error at or below this counts as on target |
| `Integral Clamp` | Limits accumulated I; **0 = no clamp** |
| `Fault Delay` | Time for the accumulator to go from 0 to 100% under continuous error |
| `Feed Forward Table` | Holding effort per position; read it from `GP H-Bridge X Motor DC` when settled |

**Fault rule.** `Error Accumulator` rises while position minus target is more than 6%, and falls otherwise. At 100%
in mode ON, fault 124 (bridge 1) or 125 (bridge 2) is set and the bridge stops [help: auxiliary_output_runtimes,
ecu_fault_codes]. A repeated error can trip sooner than `Fault Delay`, because the accumulator may not be back at
0. It restarts after an ECU power cycle, a drop of `Enable Input`, an engine stop when `When Stalled` is Off, or a
`Mode` change [help: auxiliary_output_runtimes]. The help does not say whether 6% is absolute; a target below the
position must be covered too, so assume it is.

**Open loop.** `Open Input` active for `On Delay` -> `Open DC` for `Drive Duration` -> `Open Hold DC`. Inactive for
`Off Delay` -> `Close DC` for `Drive Duration` -> `Close Hold DC`. The position runtime shows 0% closed, 50%
moving, 100% open [help: auxiliary_output_runtimes], which is the command and not a measurement.

`Motor DC` positive = opening, negative = closing; 0% when disabled or faulted [help: auxiliary_output_runtimes].
The PID Setup view does not list the GP H-Bridge [help: pid_setup]: tune P, I and D from a log of target, position
and motor DC. Internal bridges need the supply on the `+14V Aux 9/10` pin (G4X) [help: 14v_in]; runtime
`Internal H-Bridge Supply`. Reversed direction: see `Active State` in [outputs.md](outputs.md), section 3.

## 5. Table Allocation

`Table Allocation` lists which function holds which table slot. It is read-only: the ECU assigns slots when
functions are switched on or off. Check for free slots before you add a function that needs tables
[help: table_allocation].

- The number of slots is not stated. Read it from the view.
- "Disabled" modes keep their tables: GP H-Bridge closed loop [help: gphbridge], E-throttle
  [help: e-throttle_first_time], individual cylinder ignition `Table Disabled`
  [help: individual_cylinder_ignition_trim]. To free a slot, set the function to `OFF`.
- Dual tables for RPM and MAP limits allocate two tables each [help: engine-protection].
- The status `Table Allocation` reports an allocation fault [help: ecu_status_runtimes].

## 6. Runtime values to log

| Runtime | Use |
| --- | --- |
| `Timer 1-4` | Elapsed time in s; stops at `Max Time` [help: auxiliary_output_runtimes, timers] |
| `Math Block Output 1-8` (log: `Math Block 1 Output`) | Result, with `Label` and `Decimal Places` applied to the display [help: math_runtimes] |
| `GP H-Bridge X Position`, `GP H-Bridge X Target` | 0-100% [help: auxiliary_output_runtimes] |
| `GP H-Bridge X Motor DC` | Signed effort; also the source for the feed forward table [help: auxiliary_output_runtimes] |
| `GP H-Bridge X Error Accumulator` | Must return to 0 between moves; 100% trips the fault [help: auxiliary_output_runtimes] |
| `Internal H-Bridge Supply` (log: `Aux 9/10 Supply`) | Supply voltage of the internal bridges [help: ecu_status_runtimes] |
| `Internal H-Bridge 1 Status` and `2` | `OK` or `ERROR` [help: ecu_status_runtimes] |
| `Internal H-Bridge 1 Fault` and `2` | Cause text: over-current, open load, short to ground or power per output, supply over or under voltage, temperature. Several faults are shown in rotation [help: ecu_status_runtimes]. Fault codes 84 (bridge 1) and 87 (bridge 2) [help: ecu_fault_codes] |
| `Table Allocation` (Status) | Fault while allocating tables [help: ecu_status_runtimes] |

Internal bridge numbering [help: ecu_status_runtimes]: G4X with internal bridge (the page also names Storm, but Storm X
has no Aux 9/10 pins, [outputs.md](outputs.md), section 2): Aux 9/10 = 1. Voodoo Pro and G5
Core: Aux 9/10 = 1, Aux 11/12 = 2. Neo 4 and Neo 6: Aux 3/4 = 1, Aux 5/6 = 2. Pro V2: Aux 1/2 = 1, Aux 3/4 = 2. Do
not confuse "Internal H-Bridge 1" (a pin pair) with "GP H-Bridge 1" (a function that can use any pair). The
runtimes were renamed from Aux 9/10 names in 6.29.5 / 7.6.5 [help: ecu_firmware_version_information]; an older log
shows `Aux 9/10 Status` [web: sample-pc-log-csv].

## 7. Flaws to look for

- Timer pulse with `Max Time` at or below the upper bound, or without the `> 0` condition (section 1).
- Timer started by a noisy threshold: it resets on every dip (section 1).
- Math in psi, degrees F, AFR or mph; `/=` or upper case parameters in an equation.
- A status used as true or false without `=1`: `Off` and `Fault` count as true (section 2).
- `=` on measured decimals: practically never true with exact comparison.
- `cnt` compared with seconds; it counts milliseconds.
- Equations with `av`, `dt`, `pk` or `cnt` written before 6.23.6 and never re-checked.
- `int()` used to truncate toward zero; it does not. Use `floor()` or `round(a,0)` so that the intent is defined.
- GP H-Bridge left in `Closed Loop - Setup`: it never trips a fault.
- `Integral Clamp` = 0 with a target at the end stop: the integral can wind up.
- `Motor DC` stays at 0% with a target away from the position: the bridge has faulted, `Enable Input` is inactive,
  or the engine is not running with `When Stalled` = Off (section 4).
- A function set to a Disabled mode "to free tables": it does not (section 5).

## 8. Not documented

| Open point | What would settle it |
| --- | --- |
| Timer and math evaluation order against GP Outputs | Log a chain at the highest rate |
| What math value counts as "active" when a block feeds a switch input | Bench test with 0.5, 1, 2 and -1; output 0 or 1 until known |
| Operator precedence, division by zero, whether spaces count towards the 30 characters | Test block with constants |
| Whether a block may use its own output, and the calculation order of blocks 1 to 8 | Bench test |
| Which firmware made `=` exact | Test block `a=8.0` with a = 7.9 |
| Timer values after a power cycle | Power cycle with logging |
| Exact option texts of timer `Polarity` other than `Reset when off` | Read the list in PCLink |
| GP H-Bridge loop rate, gain units, default gains | PCLink edit boxes; log |
| Number of table slots per model | `Table Allocation` view |
