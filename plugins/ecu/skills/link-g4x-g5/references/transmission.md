# Link G4X and G5: automatic transmission control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What it controls and which firmware has it
- 2. How the ECU decides a gear
- 3. Shifter position: detection modes and priority
- 4. Mode, speed source and gear ratios
- 5. Shift tables, forced upshift, downshift limit
- 6. The shift itself: duration, end detection
- 7. Torque reduction during a shift
- 8. Manual mode
- 9. Dyno mode
- 10. Status values and their states
- 11. Runtime values to log
- 12. Reading a log
- 13. Flaws to look for
- 14. Contradictions in the help
- 15. Not documented

Converter lockup, line pressure, overrun clutch, accumulator: [transmission-2.md](transmission-2.md). Per gearbox
and per vehicle (solenoid patterns, pins, ratios): [transmission-modes.md](transmission-modes.md) (Nissan, Subaru,
CAN gearboxes) and [transmission-modes-2.md](transmission-modes-2.md) (Toyota, GM). Sequential and paddle shift
gearboxes: [gearshift.md](gearshift.md). Gear ratio calibration: [chassis.md](chassis.md).

## 1. What it controls and which firmware has it

- `Automatic Control` shifts 4 speed automatics that select the gear with two shift solenoids: GM 4L60/65/70/75E, GM
  4L80/85E, Nissan RE4R0xA, Subaru 4EAT, Toyota A340E and variants, Toyota A241E [help: automatic_control].
- Menu: `Chassis and Body > Automatic Control > Auto Control Settings` [help: autocontrol_settings]. The shifter
  position is set up elsewhere: `Chassis and Body > Gear Detection` [help: automatic_control].
- Added in G4X 6.30.2 and G5 7.7.2 (8-12-25), together with the `Auto ...` gear detection modes,
  `Gear Normalise Ratio` and the Clutch/TC Slip runtime. G4X 6.31.2 and G5 7.8.2 (29-04-26) added the engine braking
  setting for the Jatco mode and an 11th gear selection (K) [help: ecu_firmware_version_information].
- Newer gearboxes with their own controller (GM 6L, GT86, 350Z) are not driven by this function. They work over CAN:
  see [transmission-modes.md](transmission-modes.md).
- The help states no difference between G4X and G5 in the strategy. The hardware differs: the count and type of high
  side outputs (table in [transmission-modes.md](transmission-modes.md)).

## 2. How the ECU decides a gear

1. `Gear Shifter Position` comes from a gear detection mode or directly from CAN [help: autocontrol_settings].
2. The mode and the shifter position give `Max Gear`, the highest forward gear allowed
   [help: chassis_and_body_runtimes].
3. `Target Gear` is the forward gear the logic wants. Its source is, in this order: `Dyno Mode` (overrides manual
   mode and shift tables) [help: autocontrol_dynomode]; manual requests (shift tables are ignored)
   [help: autocontrol_settings]; the active pair of shift tables plus the forced upshift
   [help: autocontrol_settings].
4. In state `Waiting` a difference between `Target Gear` and `Gear`, a lower forward shifter position, or a move in
   or out of P/R/N starts a shift [help: chassis_and_body_runtimes]. A downshift also needs engine speed at or below
   the `Max DownShift RPM Table` value [help: autocontrol_settings].
5. A positive `Torque Converter Shift Delay` first unlocks the converter and holds the shift back (state
   `Torque Converter Shift Delay`) [help: autocontrol_torqueconvlockup].
6. State `Shifting`: solenoids change, the shifting tables for line pressure, accumulator and torque are active, the
   converter is unlocked [help: autocontrol_shifting].
7. State `Re-Activation Timeout`: no further shift and no lockup for this time after the shift has completed,
   including torque reintroduction [help: autocontrol_settings]. Then back to `Waiting`.

`Gear` is written by this function; do not also expect RPM / Speed detection to write it
[help: autocontrol_settings] [help: gear_detection]. The gearbox still goes through the gears one at a time to reach
a distant target [help: autocontrol_dynomode].

What limits what: P/R/N and the shifter position (`Max Gear`) limit everything, including forced upshift and dyno
mode [help: autocontrol_settings, autocontrol_dynomode]. `Max Gear` can be lower than the actual `Gear` for a while:
the lever was moved down but `Max DownShift RPM Table` blocks the shift [help: chassis_and_body_runtimes].

The line pressure, lockup, accumulator and overrun solenoids are not operated while the engine is not running [help:
autocontrol_linepressure, autocontrol_torqueconvlockup, autocontrol_accumulator, autocontrol_overrunclutch]. A bench
test with ignition on and engine off therefore shows nothing on these outputs.

## 3. Shifter position: detection modes and priority

`Gear Detection Mode` options for automatics; they write `Gear Shifter Position`, not `Gear` [help: gear_detection].

| Mode | Inputs | Priority |
| --- | --- | --- |
| `Auto Digital` | One switched input per position (`Gear A` with `Gear A Input`, ...) | First active input from A to J wins |
| `Auto Analog` | One analog input, `Volt A` ... and `Volt Tolerance (+/-)` | Order does not matter; windows must not overlap |
| `Auto Digital/Analog` | Gear A to D switched, Gear E to J analog | Built-in rules, below |
| `Auto GM 3 Switch` | Three switches combined, plus M-, M+ and M | Built-in rules, below |

[help: gear_detection, shifterpos]. The pages describe A to J; from G4X 6.31.2 and G5 7.8.2 there is also a K
selection in the analog, digital and mixed modes [help: ecu_firmware_version_information].

Selectable positions: `1` to `8`, `P (9)`, `R (10)`, `N (11)`, `D (12)`, `L`, `O/D Off`, `M`, `M-`, `M+`
[help: shifterpos, chassis_and_body_runtimes]. `Number Gears` sets the visible cells of gear tables, also in boost
and gearshift tables [help: gear_detection].

**Auto Digital rules** [help: shifterpos].
- `Always On` as the input of the last selection gives the position used when nothing else is active. Toyota
  gearboxes use it for `D`, because the factory wires no D switch.
- `O/D Off` is a special case: it counts only when the first other active input is `D (12)`, so its place in the
  list does not matter. The same holds in `Auto Digital/Analog`.
- Order when manual inputs are used: P, R, N first (buttons must not override them); then `1` (nothing to shift to);
  then `M+`, `M-`; then every gear in which the buttons shall work (`3`, `2`); then `M` below all gears except D;
  last `D`. `1` may also stand below the buttons.
- `M` below D would never be reached when D is always active, and `M` above `2` would allow all gears in position 2.

**Auto Digital/Analog rules** [help: shifterpos]. put `M-` and `M+` in A and B, `M` in C, `O/D Off` in D.
- Analog reads P, R or N: the switches are ignored.
- `M` counts only while the analog reads D. `O/D Off` counts only while the analog reads D or 0.
- `M-` and `M+` override every analog position except P, R, N.

**Auto GM 3 Switch** truth table (inputs `Gear A Input`, `Gear B Input`, `Gear C Input`) [help: gear_detection].

| Position | A | B | C |
| --- | --- | --- | --- |
| Park or Neutral, both shown as Neutral | Inactive | Active | Inactive |
| Reverse | Active | Active | Inactive |
| Drive | Inactive | Active | Active |
| Three | Inactive | Inactive | Active |
| Two | Inactive | Inactive | Inactive |
| One | Active | Inactive | Inactive |

All three inputs were Active Low on the test vehicle. The manual inputs work only in 2, 3 and D. `M-` beats `M+` and
`M`; `M+` beats `M` [help: gear_detection]. With all three wires open (active low, pulled up) the table reads `Two`:
a disconnected plug looks like position 2, not like a fault [assumed: from the truth table].

If P, R and N are not wired (most Toyota setups), the ECU shows D while the lever is in P, R or N. The gear is set
hydraulically by the lever, so the box works [help: shifterpos]. But `In Driving Gear` depends on `Gear`, the clutch
switch and the Neutral/Park switch [help: chassis_and_body_runtimes], so wire the factory Neutral/Park switch to the
`Neutral/Park` function if the idle offset and starter lockout shall follow the lever.

## 4. Mode, speed source and gear ratios

`Mode` [help: autocontrol_settings]. `Off`, `Jatco 4 Speed (RE4R0xA/4EAT)`, `Toyota A340E`, `GM 4L60/65/70/75E`,
`GM 4L80/85E`. It sets the solenoid pattern, the overrun clutch logic and the maximum gear. With `Off`, shifter
position, transmission temperature and line pressure inputs still work [help: autocontrol_settings]; all other
groups are hidden.

Outputs: `Solenoid 1`, `Solenoid 2`, and in the Toyota mode `Solenoid S4` (only for gearboxes such as the JZS161;
else `None`) [help: autocontrol_settings].

`Speed Source` is used by the shift tables, Clutch/TC Slip, the upshift limiter minimum speed, the lockup minimum
speed and force first gear [help: autocontrol_settings]. Options named in the help: `Driving Wheel Speed`, GP Speed
1-4, GP RPM 1-4 [help: chassis_and_body_runtimes].

| Source type | Units in shift tables and speed limits | `Gear Ratio Table` holds | `Gear Normalise Ratio` |
| --- | --- | --- | --- |
| GP RPM 1-4 | rpm of the output shaft | true gearbox ratios | not used for slip |
| `Driving Wheel Speed`, GP Speed 1-4 | kph or mph | ratios; table x normalise = engine rpm / speed | must close the equation |

[help: autocontrol_settings, autocontrol_torqueconvlockup, chassis_and_body_runtimes].

- What must be right is engine speed against **gearbox output shaft** speed. With a high/low transfer case take the
  speed before the transfer case, preferably as GP RPM, and give idle control and other functions a separate vehicle
  speed from after it [help: autocontrol_settings]. The same pin can feed a GP RPM and a GP Speed at the same time
  [help: autocontrol_settings].
- `Wheel Speed Alternative Calibration` changes the wheel speeds, so it also moves the shift points if
  `Driving Wheel Speed` is the source. Use GP RPM or a GP Speed instead [help: autocontrol_settings].
- Clutch/TC Slip, RPM source = ((engine rpm / shaft rpm) / gear ratio - 1) x 100%. With a speed source the divisor
  is gear ratio x `Gear Normalise Ratio`. Positive: the engine turns faster than the ratio predicts
  [help: autocontrol_torqueconvlockup, autocontrol_shifting].
- Check: converter locked in a constant gear must read about 0% in **every** gear. The same non-zero value in all
  gears points to the normalise ratio or speed calibration; a wrong value in one gear points to that table cell.
- Normalise ratio for a speed source in kph = 5.305 x final drive / tyre diameter in m (geometry: rpm at the wheel
  is kph x 1000 / 60 / (pi x diameter)) [assumed: arithmetic, confirm against a locked converter log].
  For mph the constant is 8.54.

## 5. Shift tables, forced upshift, downshift limit

- `Automatic UpShift Table 1` to `3` and `Automatic DownShift Table 1` to `3`. X axis: a selectable engine load
  parameter, the same for both tables of a pair, may differ between pairs; the columns are separate per table. Y
  axis: the current **actual** gear, 1 to n-1 for upshift and 2 to n for downshift [help: autocontrol_settings].
- Upshift is requested when speed is **greater** than the upshift value, downshift when speed is **less** than the
  downshift value. If both are true, no shift is requested [help: autocontrol_settings].
- Rule from the help: in each pair the upshift value must be at or above the downshift value for the same gear and
  load [help: autocontrol_settings]. That avoids a dead state, but not hunting. After an n to n+1 shift the ECU uses
  row n+1 of the downshift table, so upshift row n must also be clearly above downshift row n+1 at the same load
  [assumed: follows from the table lookup above].

`Number of Shift Tables` [help: autocontrol_settings].

| Option | Behaviour |
| --- | --- |
| `1 Table` | pair 1 always |
| `2 Tables` | pair 2 while the Table 2 activation input is active, else pair 1 |
| `3 Tables` | pair 3 while its input is active (wins over 2), else pair 2, else pair 1 |
| `Interpolate Between` | blend of pairs 1 and 2 by `Shift Table Ratio Table`: 0% = table 1, 100% = table 2 |

Example given for the 4EAT, in kph over `TPS (Main)` [img: hmfile_hash_24da1f51.png]:

| Upshift from | 15.0% | 50.0% | 87.5% | 88.0% |
| --- | --- | --- | --- | --- |
| 1 | 13.0 | 27.5 | 43.0 | 55.0 |
| 2 | 20.0 | 57.0 | 89.0 | 110.0 |
| 3 | 40.0 | 100.0 | 132.0 | 170.0 |

| Downshift from | 30.0% | 40.0% | 50.0% | 93.5% | 94.0% |
| --- | --- | --- | --- | --- | --- |
| 2 | 10.0 | 10.0 | 10.0 | 10.0 | 45.0 |
| 3 | 20.0 | 20.0 | 25.0 | 65.0 | 90.0 |
| 4 | 35.0 | 46.0 | 57.0 | 105.0 | 160.0 |

The two last columns only 0.5% apart build a kickdown step. The factory chart next to it says the 4EAT is not
shifted to 4th below about 10 degC oil temperature [img: hmfile_hash_74ef1829.png]; the help names no such function
in the Link logic.

- `Force UpShift RPM Table` with `Force UpShift Delay`: when engine speed stays above the value for the whole delay,
  `Target Gear` goes up by one. The axis is configurable (ECT is typical). A value of 0 switches it off. It cannot
  exceed `Max Gear`, and if the downshift table asks for a downshift at the same time, no shift happens
  [help: autocontrol_settings].
- `Max DownShift RPM Table`: engine speed **before** the shift, looked up in the gear being left. 3 to 2 uses cell
  `3`; the shift is allowed at or below the value [help: autocontrol_settings]. It also blocks manual and lever
  downshifts [help: autocontrol_manualmode, chassis_and_body_runtimes]. Upper bound for cell n: redline x ratio(n) /
  ratio(n-1), less a margin for converter slip [assumed: geometry].

## 6. The shift itself: duration, end detection

The state `Shifting` ends by slip, but never earlier than `Shifting Min Duration Table` and never later than
`Shifting Max Duration Table` [help: autocontrol_shifting].

- At the start the ECU stores the slip calculated with the old gear ratio and with the new gear ratio. Then share
  left (current slip taken with the new ratio) = (current slip - start slip old gear) / (start slip new gear - start slip old gear).
  When it falls to
  `Shift End % of Shift Start Slip` (example 20%) the shift is finished [help: autocontrol_shifting].
- Worked example: 2nd (1.5) to 3rd (1.0) at 3000 rpm and 1667 rpm shaft speed. Start slip 20% for the old and 80%
  for the new gear. Slip 40% = 33% left; slip 32% = 20% left, end of shift [help: autocontrol_shifting]
  [img: hmfile_hash_c35b558d.png].
- In a log Clutch/TC Slip jumps when the ratio of the new gear is used, stays flat while pressure builds, then ramps
  down [img: hmfile_hash_c35b558d.png]. The flat part is the hydraulic delay, the ramp is the clutch working.
- Wrong gear ratios or a wrong speed source make this detection useless, and the shift runs to the maximum or ends
  at the minimum duration.

Layout of `Shifting Min Duration Table`, `Shifting Max Duration Table`, `Shifting Max Torque` and
`Shifting Torque Delay` [help: autocontrol_shifting].

| Row | Column 0 | Column n (the gear before the shift) | Unused |
| --- | --- | --- | --- |
| `-1` downshift | into P, R or N | 3 to 2 uses column 3 | column 1 |
| `1` upshift | out of P, R or N into a forward gear | 2 to 3 uses column 2 | highest gear |

The shift duration also sets how long these are active: shifting line pressure tables, torque limit, accumulator
table value, the 3-2 solenoid of the 4L60E, and the unlocked converter [help: autocontrol_shifting].

## 7. Torque reduction during a shift

Two separate methods. Both show no effect if their preconditions fail.

**UpShift limiter** (ignition retard, fuel trim, cut). Only for forward gear to forward gear upshifts
[help: autocontrol_shifting].
- Active from `UpShift Limiter Start % of Shift Start Slip` down to `Shift End % of Shift Start Slip`. So the start
  value must be larger than the end value, or the window is empty. Set the start so that it begins when slip starts
  to move, not in the flat part [help: autocontrol_shifting].
- No action below `UpShift Limit Min Speed` (unit of the speed source) [help: autocontrol_shifting].
- `UpShift Ignition Trim`, `UpShift Fuel Trim`: seen in `Limit Ignition Trim` and `Limit Fuel Trim`
  [help: autocontrol_shifting].
- `UpShift Cut Mode` and `UpShift Cut Table`; table axis `Auto Shift RPM Target Error`: large error, large cut
  [help: autocontrol_shifting].

**Shifting torque limit** (all shift types) [help: autocontrol_shifting].
- `Shifting Max Torque` (Nm, estimated torque) is written to `Transmission Maximum Torque Request` after
  `Shifting Torque Delay` from the start of `Shifting`, and removed when the state leaves `Shifting`.
- Works only with `Torque Management` set up and tuned; it reduces only if `Estimated Torque` is above the limit.
- 0 Nm in that request means "no request"; the smallest effective value is 1 Nm [help: torque_management_runtimes].
  A cell of 0 therefore does not cut torque to zero; it does nothing.
- Torque management order: ignition retard to its limit, then cuts; boost trim at once, throttle after boost is at
  its minimum [help: torque_management]. Details: [torque.md](torque.md).

## 8. Manual mode

Requests come only through `Gear Shifter Position` (`M`, `M-`, `M+`) [help: autocontrol_manualmode].

| Case | Behaviour |
| --- | --- |
| `M+` or `M-` while not in `M` | Temporary manual: `Target Gear` changes if possible and is held for `Re-Activation Timeout`, then back to the shift tables |
| Temporary manual after `M-` | Held longer while the pedal stays below `Coast APS/TPS` (for engine braking) |
| `M` active | Full manual. `Re-Activation Timeout` is then how long an unfulfilled request stays pending, for example one blocked by `Max DownShift RPM Table` |

[help: autocontrol_manualmode]. This `Re-Activation Timeout` is a different setting from the one with the same name
in the main group (section 2).

- `Allow RPM Forced UpShift`: `No` = no forced upshift in manual, the engine stays on its limiter
  [help: autocontrol_manualmode].
- `Force First Gear at Low Speeds` with `Force First Speed`: sets target 1 once when the speed falls below the
  value. The driver can then select 2nd for the start. It acts again only after the speed has been above the value
  [help: autocontrol_manualmode].

## 9. Dyno mode

`Mode` On: `Target Gear` is fixed to the dyno `Target Gear`, and the converter locks above
`Torque Converter Min Speed` [help: autocontrol_dynomode].

- Overrides the shift tables, manual mode and the lockup conditions marked "yes" in
  [transmission-2.md](transmission-2.md) [help: autocontrol_dynomode].
- Does not override `Max Gear`, the shifter position, the shifting lockout, `Force Enable` and `Force Disable`
  [help: autocontrol_dynomode].
- It is a stored setting. Left on, the car drives in one target gear and locks the converter with no load, slip or
  temperature protection. `Active Shift Table` shows `Dyno Mode` [help: chassis_and_body_runtimes].

## 10. Status values and their states

[help: chassis_and_body_runtimes]

| Runtime | States |
| --- | --- |
| `Automatic Control Status` | `Off`, `Waiting`, `Shifting`, `Re-Activation Timeout`, `Torque Converter Shift Delay` |
| `Active Shift Table` | `Table 1`, `Table 2`, `Table 3`, `Interpolate Between`, `Manual Control`, `Dyno Mode` |
| `Torque Converter Status` | `Inactive`, `Locked`, `Validation Time`, `Locking`, `Unlocking`, `Lockout` |
| `Torque Converter Lockout` | `No Lockout`, `Force Enable`, `Force Disable`, `Shifting Lockout`, `Min Speed Lockout`, `Gear Lockout`, `APS/TPS Low Lockout`, `APS/TPS High Lockout`, `High Load Lockout`, `Transmission Temperature Lockout`, `High Slip Lockout`, `Dyno Mode` |
| `Gear Shifter Position` | `0`, `1` to `8`, `P`, `R`, `N`, `D`, `H`, `L`, `M`, `M-`, `M+`, `O/D Off` |

The help gives no numbers for these states, and a CSV export writes numbers: see [log-channels.md](log-channels.md)
section 3 before you interpret one.

## 11. Runtime values to log

Name in the help, then the name and `DataId` in PCLink's parameter file, which other tools may show
[help: chassis_and_body_runtimes] [pclink: DefaultParameterConfig.rtcr]. The pairing is by meaning [assumed].

| Help name | Parameter file | DataId |
| --- | --- | --- |
| `Automatic Control Status` | Automatic Control Status | 4532 |
| `Active Shift Table` | Auto Control Active Shift Table | 4246 |
| `Gear` / `Target Gear` | Gear / Target Gear | 2587 / 4498 |
| `Max Gear` | Automatic Control Max Gear | 4573 |
| `Gear Shifter Position` | Gear Shifter Position | 2590 |
| `Clutch/TC Slip` | Automatic Control Torque Converter Slip | 4534 |
| `Torque Converter Status` | Automatic Control Torque Converter Status | 4533 |
| `Torque Converter Lockout` | Automatic Control Torque Converter Lockout Status | 4779 |
| `Auto Shift RPM Target` / `Auto Shift RPM Target Error` | Automatic Shift RPM Target / ... Error | 4756 / 4757 |
| `Line Pressure` / `Line Pressure Target` | Automatic Control Line Pressure RTV / ... Target RTV | 4511 / 4518 |
| `Transmission Temperature` | Transmission Temperature RTV or Automatic Control Temperature RTV | 2734, 4504 |
| `Transmission Maximum Torque Request` | Trans Absolute torque request | 1846 |

Add: Engine Speed, the speed source runtime, `APS (Main)` or `TPS (Main)`, the load axis, `Limit Ignition Trim`,
`Limit Fuel Trim`, `Percentage Fuel & Ignition Cut`, `Estimated Torque`, `Current Gear Ratio`. In the parameter file
`TC Max`, `TC Min`, `CAN TC Cyl 1` and similar are thermocouples (0 to 1000 range), not the torque converter
[pclink: DefaultParameterConfig.rtcr] [assumed: meaning from range and names].

`Auto Shift RPM Target` and its error show 0 outside `Shifting`; error = engine speed - target
[help: chassis_and_body_runtimes].

Fault codes: the list has no code of its own for the transmission function. Its analog inputs raise the general An
Volt and An Temp codes when the pin voltage is outside `Error Low` / `Error High` for more than one second
[help: ecu_fault_codes]. See [fault-codes.md](fault-codes.md).

## 12. Reading a log

| Seen | Read as |
| --- | --- |
| `Target Gear` above `Gear`, status `Waiting` | `Max Gear` too low: check `Gear Shifter Position` (`O/D Off`, `3`) |
| `Target Gear` below `Gear`, status `Waiting` | engine speed above `Max DownShift RPM Table` for that gear |
| `Shifting` always exactly as long as the max table | slip never reaches the end share: slipping clutch, wrong ratio, or end share too small |
| `Shifting` always the min table value | end detected too early (wrong ratios, end share too large) or min value too long |
| Slip rises under load in one gear, converter open | converter slip is normal here; judge clutches only with the converter locked |
| Engine speed flare during an upshift | shifting line pressure too low, or the torque limit starts too late |
| No drop in torque at a shift | torque management off, cell 0, speed below `UpShift Limit Min Speed`, or empty limiter window |

These readings follow from the rules above [assumed: no log of this function was available].

## 13. Flaws to look for

- Upshift value below the downshift value of the same gear and load: in the speed window between them both
  requests cancel, the box stays in gear, and the forced upshift is blocked too (section 5).
- Upshift row n near or below downshift row n+1: hunting (section 5).
- Speed source changed between a speed and a GP RPM without rewriting the shift tables and speed limits: the unit
  changes (section 4); whether PCLink converts the numbers is not documented.
- GP RPM calibration from firmware before G4X 6.21.12: it was revolutions per second, a factor of 60 off after an
  update [help: ecu_firmware_version_information].
- Speed source after a high/low transfer case, or `Driving Wheel Speed` with an alternative calibration (section 4).
- Speed source that reads 0 below some speed: factory shaft sensors are reluctors and can drop out at low speed
  [help: autotrans_nissanstagea]. A lost speed signal looks like standstill, so the tables ask for downshifts; only
  `Max DownShift RPM Table` holds them back [assumed]. Never leave that table at very high values.
- `UpShift Limiter Start %` at or below `Shift End %`: the limiter never runs (section 7).
- `Shifting Max Torque` filled while `Torque Management` is off or `Estimated Torque` is not calibrated (section 7).
- `Shifting Max Duration` shorter than `Shifting Torque Delay`: the torque limit never starts (section 7).
- Manual inputs above P, R, N, or `M` above `2` and `3` in the `Auto Digital` list (section 3).
- `Always On` on any selection that is not the last: everything below it is dead (section 3).
- Dyno mode left on in a delivered tune (section 9).
- Forced upshift RPM above the RPM limit: it can never trigger.

## 14. Contradictions in the help

- **Shifter position "0":** in `Auto Digital/Analog` the O/D rule names analog D or `0`; elsewhere only D
  [help: shifterpos].
- **Line pressure tables, lockup ramps, load lockout:** see [transmission-2.md](transmission-2.md).

## 15. Not documented

- Default values and ranges of nearly all settings; send a screenshot of the group.
- Which solenoid state is used on an unknown shifter position (`0`), on an ECU reset while driving, or with the
  engine off.
- What happens on failure of the speed source, the shifter analog input or the line pressure sensor (only that an
  `Error Value` exists). Test: unplug on a hoist and log `Gear`, `Target Gear`, `Max Gear`.
- Skip shifts, shift counters, adaptation of pressure or timing: not mentioned.
- Whether the pedal kickdown switch has a function: none is described; kickdown is made in the shift tables.
- Whether `Max Gear` for `2` and `O/D Off` is 2 and 3 in every mode; log `Max Gear` while moving the lever.
