# Link G4X and G5: paddle shift, neutral and reverse, compressor

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What is different from manual shifts
- 2. Which paddle shift type runs
- 3. Lockouts
- 4. Paddle Up Shift, stage by stage
- 5. Paddle Down Shift, stage by stage
- 6. Mis-shift, retries and a failed barrel sensor
- 7. Stacked down shifts
- 8. Neutral and reverse, half shift
- 9. Compressor control
- 10. Runtime values to log
- 11. Setup order
- 12. Flaws to look for
- 13. Contradictions in the help
- 14. Not documented

Applies to `Start Shift Mode` = `Digital Paddle Shift`, sequential gearboxes only, since G4X 6.22.8 [help:
gear_shift_control_settings, ecu_firmware_version_information]. RPM target, limiter table, blip output, cut mode
and the "0" cell rule are shared: [gearshift.md](gearshift.md).

## 1. What is different from manual shifts

- The ECU moves the gearbox through an actuator, so it can fail and retry [help: gear_shift_control_settings].
- There is no `End Shift Mode`; the barrel sensor always ends the shift [help: gear_shift_control_settings]. The
  barrel settings (`Source`, `Gear X`, `Volt X`, `Volt Tolerance (+/-)`) are therefore needed whatever the
  `Gear Detection Mode`.
- Actuator response was made faster in G4X 6.27.6 and G5 7.4.6 [help: ecu_firmware_version_information]: recheck
  `Dog Unload Cut Delay` after an update across that version [assumed].
- Actuator outputs: `Up Shift Actuator Output`, `Down Shift Actuator Output`. Only PWM capable outputs can be
  selected, also without half shift [help: gear_shift_control_settings].
- To the driver the order is always R N 1 2 3 4 5 6, whatever the drum order: first is one up from N, reverse is
  one down from N [help: gear_shift_control_settings].
- The driven/overrun decision is used only in paddle down shifts, for two things: unload cut if driven, limiter
  hold if overrun [help: gear_shift_control_settings].

## 2. Which paddle shift type runs

| Request | In reverse | In neutral | In first | In second or higher |
| --- | --- | --- | --- | --- |
| Up | Reverse Up Shift (to N) | Neutral Up Shift (to 1) | Paddle Up Shift | Paddle Up Shift |
| Down | None, `End Of Gears` | Neutral Down Shift (to R) | First Down Shift (to N) | Paddle Down Shift |

[help: gear_shift_control]. Only Paddle Up and Paddle Down use cuts, blips and retries. The other four only drive
the actuator.

`Auto Up Shift Enable`: while this input is active, the ECU starts an up shift by itself when Engine Speed is at
or above the `Auto Up Shift RPM` cell **and** `TPS (Main)` is at or above the `Auto Up Shift TPS` cell of the
current gear [help: gear_shift_control_settings]. Since G4X 6.24.370 and G5 7.1.370
[help: ecu_firmware_version_information].

## 3. Lockouts

[help: gear_shift_control, gear_shift_control_settings, gear_shift_runtimes]

| Lockout | Applies to | Blocks when | `Gear Shift Status` |
| --- | --- | --- | --- |
| `Compressor Pressure Lockout` | All | Pressure below the value, also when compressor control is off | `Compressor Pressure Lockout` |
| `User Defined Lockout` | All | Input active | `User Defined Lockout` |
| End of gears | All | Above `Number of Gears`, below reverse. Always on here | `End Of Gears` |
| `RPM Low Lockout` | Paddle up shift | RPM below the value | `RPM Low Lockout` |
| `Upshift TPS/APS Low Lockout` | Paddle up shift | Throttle below the value; 0 = off | `TPS Low Lockout` |
| `Maximum Down Shift RPM` | Paddle down shift | RPM above the cell of the current gear | `RPM High Lockout` |
| `DownShift TPS/APS High Lockout` | Paddle down shift | Throttle **above** the value; 0 = off | `TPS High Lockout` |
| `Use Clutch Lockout` | Into first from N, into N, into R | `Clutch Switch` status not active | `Clutch Lockout` |
| `Use Speed Lockout`, folder `Reverse` | N to R | Driving wheel speed above 0 | `Speed Lockout` |
| `Use Speed Lockout` + `Speed Lockout`, folder `Neutral` | R to N, 1 to N | Driving wheel speed above the value | `Speed Lockout` |
| `Paddle Hold Time` | Into first from N, into N, into R | Paddle not yet held for this time **on top of** the validation time | `Paddle Hold Time` |
| `User Defined Lockout`, folders `Neutral` and `Reverse` | Into that gear | Input active, see section 13 | `Neutral User Lockout`, `Reverse User Lockout` |

- The `First Gear`, `Neutral` and `Reverse` folders hold lockouts for shifts **into** that gear. `First Gear`
  covers N to 1 only, not 2 to 1 [help: gear_shift_control_settings].
- The general `Speed Lockout` of the manual modes does not exist in paddle mode [help: gear_shift_control_settings].
- Vendor start for the down shift throttle lockout: about 20%, source TPS; source APS if anti-lag is used
  [help: gear_shift_control_settings]. The likely reason: anti-lag holds the throttle open [assumed].
- The clutch lockout reads the `Clutch Switch` function under digital inputs
  [help: gear_shift_control_settings, switch-functions].

## 4. Paddle Up Shift, stage by stage

Two things run in parallel from the start of the shift [help: gear_shift_control, gear_shift_control_settings]:

- **Actuator:** on after `Actuator Delay`, off at the start of torque reintroduction. Delay typically 0 for
  pneumatic actuators; a very fast solenoid may need one.
- **Engine stages:**

| Stage | Action | Length |
| --- | --- | --- |
| Dog Unload Delay | No cut, no trims | `Dog Unload Cut Delay` (vendor value 40 ms) |
| Dog Unload | Cut and trims from the unload tables | `Dog Unload Duration` (10 to 20 ms) |
| Closed Loop Main (barrel sensor good) | `Main Shift Cut`, or `RPM Match Limit Table` with the limiter on; main shift trims | Until the next gear is reached, or `mis-shift timeout` |
| Open Loop Main (barrel sensor in fault) | `Main Shift Cut` and trims, limiter not used | `Main Shift Duration` |
| Torque Reintroduction | Everything fades to 0 in a straight line | `Torque Reintroduction Duration` |
| Retry Wait | All off | `Mis-Shift wait time`, then back to Dog Unload Delay |

- `Dog Unload Cut Delay` is there because air needs time to build force on the shift fork. The unload cut should
  start when the fork is already loaded. To find it: log the actuator output and the barrel voltage, and measure
  the time to the first small movement [help: gear_shift_control_settings].
- The choice between closed and open loop is made at the end of dog unload [help: gear_shift_control_settings].
- `mis-shift timeout` counts from the **entry of the shift**, so it includes the delay and unload stages. It is
  checked only in the closed loop stage [help: gear_shift_control_settings]. With 40 ms delay, 15 ms unload and a
  timeout of 100 ms, the main stage has 45 ms [assumed: arithmetic].

## 5. Paddle Down Shift, stage by stage

[help: gear_shift_control_settings]

- **Actuator:** as above, with its own `Actuator Delay`.
- **Unload:** only if the shift is driven. Starts after `Dog Unload Cut Delay`, runs in parallel with the blip.
  When limiter cut and unload cut act together, the larger one is used.

| Stage | Action | Next |
| --- | --- | --- |
| Blip | Blip output on for at most `Blip Duration`. Limiter cuts for the whole stage if the limiter is on and the barrel sensor is good | Below |
| Limiter Hold | Only overrun **and** limiter on. `Limiter Hold Duration` | Torque Reintroduction |
| Torque Reintroduction | Fade to 0 | Post shift |
| Retry Wait | All off for `Mis-Shift wait time` | Blip again, all timers reset |

`Blip End Mode` in paddle mode [help: gear_shift_control_settings]:

| Option | Blip off when |
| --- | --- |
| `Gear Barrel Position` (vendor suggestion) | Next gear reached, or Engine Speed above target if `RPM Target Calculation` is on. Barrel sensor must be good |
| `Time` | `Blip Duration` over |

The **stage** ends at the first of these [help: gear_shift_control_settings]:

| Blip Duration over? | Barrel sensor | Also needed |
| --- | --- | --- |
| Yes | Fault | `DownShift Open Loop Duration` over |
| Yes | Good | Next gear reached |
| Not needed | Good | `Blip End Mode` = `Gear Barrel Position` and next gear reached |
| Yes | - | `mis-shift timeout` over |

- So with `Blip End Mode` = `Time`, a gear that is in early still waits for the full `Blip Duration`: the shift is
  slower and the throttle stays open with the gear engaged.
- `DownShift Open Loop Duration` shorter than `Blip Duration` has no effect; the blip duration then counts
  [help: gear_shift_control_settings].
- The blip target is a position, not a trim; 0 = no blip [help: gear_shift_control_settings].

## 6. Mis-shift, retries and a failed barrel sensor

| Setting | Meaning [help: gear_shift_control_settings] |
| --- | --- |
| `mis-shift timeout` | Up and down have their own |
| `Retry Limit` | Number of retries, up and down separately |
| `Mis-Shift wait time` | Pause before a retry. Long enough for the actuator to release and the engine to recover some torque |

- On a timeout the counter `MisShift Up Counter` or `MisShift Down Counter` goes up by 1, for each failed
  **attempt**. If retries are left: `Mis-Shift Wait`, then again. If not: torque comes back (or limiter hold on a
  down shift) [help: gear_shift_control_settings].
- `Gear Shift Count` does not count retries [help: gear_shift_runtimes].
- Neutral, reverse and first down shifts never retry [help: gear_shift_control_settings].
- **Barrel sensor in fault:** paddle shifts go on in open loop with fixed times. Stacked shifts are cleared. The
  limiter is not used [help: gear_shift_control, gear_shift_control_settings]. The driver may notice only rougher
  shifts, so check that `Main Shift Duration`, `Main Shift Cut` and `DownShift Open Loop Duration` hold real
  values, also when the closed loop never uses them.
- "In fault" means outside `Error High` or `Error Low` of the input [help: analog_pin_settings]. A sensor that
  drifts or sticks inside the range is not in fault: every shift then runs to the timeout.

## 7. Stacked down shifts

- Down shift requests made during a paddle down shift or during `Re-activation Timeout` are stored, up to
  `Max Stacked Shifts`. 0 = no stacking; the vendor suggests to start there. Up shifts are never stacked
  [help: gear_shift_control, gear_shift_control_settings].
- After the timeout the ECU checks the lockouts and starts the next one by itself [help: gear_shift_control].

| Stored shifts are cleared | [help: gear_shift_control_settings] |
| --- | --- |
| `Clear Stacked Shifts Time` after the last successful shift | Yes |
| On a shift into reverse or neutral | Yes |
| When the barrel input is in fault | Yes |
| When `TPS High Lockout` is hit at the start of a stacked shift | Yes: the driver is back on the throttle |
| When any other shift type runs | Yes |

- On other lockouts, such as `RPM High Lockout`, the stored shift waits and starts when the lockout ends, until the
  clear time is over [help: gear_shift_control, gear_shift_control_settings].
  That is the useful case: braking with several pulls. A long clear time lets a down shift come when the driver no
  longer expects it.
- `Target Gear` shows the shift in progress, not the end of the stack [help: chassis_and_body_runtimes].

## 8. Neutral and reverse, half shift

Options of `Half Shift for Neutral` [help: gear_shift_control_settings]:

| Option | Gearbox | Neutral reached by |
| --- | --- | --- |
| `Disabled` | N is a full drum position between R and 1 | Full actuator force |
| `N between 1st & 2nd` | Motorcycle type, no reverse | Half shift, requested with a **down** paddle in first |
| `N between R & 1st` | N half way; a full shift skips it | Half shift |

- Half shift: PWM at `Half Shift PWM Frequency`, starting at `Half Shift starting DC`, rising by
  `Half Shift DC adder rate` **per millisecond** (loop of 1 kHz) up to `Half Shift max DC`, until neutral is
  reached or the timeout is over [help: gear_shift_control_settings]. The ramp covers the change of needed force
  with gearbox temperature.
- Arithmetic: from 20% to 60% with a rate of 0.5 takes 80 ms. The timeout must be longer than the ramp [assumed].
- Too high a max duty pushes through neutral into the next gear [help: gear_shift_control_settings].

| Shift | Actuator | Duty | Margin cell |
| --- | --- | --- | --- |
| Neutral Up (N to 1) | Up; **Down** with `N between 1st & 2nd` | 100% | 1 |
| Reverse Up (R to N) | Up | 100%, or ramp with half shift | 0 |
| Neutral Down (N to R) | Down | 100% | 0 |
| First Down (1 to N) | Down | 100%, or ramp with half shift | 0 |

[help: gear_shift_control_settings]

- Neutral and reverse **share cell 0** of `Next Gear reached Voltage Margin`. Before G4X 6.24.370 and G5 7.1.370
  the margin did not work correctly for these two [help: ecu_firmware_version_information].
- After the gear is reached, or after the timeout, `Actuator Hold` keeps the actuator on at the last duty
  [help: gear_shift_control_settings]. For Reverse Up and Neutral Up the overview says that the actuator is
  released at once with half shift on; for First Down it agrees with the hold [help: gear_shift_control]. See
  section 13.
- For `N between 1st & 2nd` the help names the down actuator for First Down. On such a drum, neutral lies between
  first and second, so the drum has to move in the up direction from first [assumed]. Check the direction with the
  engine off.

## 9. Compressor control

For the air tank of pneumatic actuators [help: gear_shift_control_settings].

| Setting | Rule |
| --- | --- |
| `Pressure Source`, calibration, `Error Value` | Works for logging and lockout also with the control off |
| `Compressor Pressure Lockout` | No paddle shifts below this pressure |
| `Mode`, `Output` | Turns the control on; output for the compressor |
| `Target Pressure`, `Hysteresis` | Off at the target, on again at target minus hysteresis |
| `Voltage Lockout` | Compressor off below this battery voltage |
| `RPM Low Lockout` | Compressor off below this RPM |
| `Startup Lockout` | Compressor off for this time after RPM passes 400. With 0 here and 0 in `RPM Low Lockout` it runs with the engine off |
| `User Lockout` | Compressor off while the input is active |

- `Compressor Pressure Lockout` must be below target minus hysteresis, otherwise shifts are blocked in normal
  cycling [assumed].
- Pressure sensor failure: the lockout sees the `Error Value`. A low value blocks every shift; a high value hides
  an empty tank and stops the compressor [assumed].
- Maximum pressure 6500 kPa since G4X 6.26.11 and G5 7.3.11 [help: ecu_firmware_version_information].

`Compressor Status`: `Inactive`, `Active`, `Off`, `Voltage Lockout`, `Startup Lockout`, `RPM Low Lockout`,
`User Defined Lockout` [help: gear_shift_runtimes].

## 10. Runtime values to log

Beyond the list in [gearshift.md](gearshift.md) section 14 [help: gear_shift_runtimes]:

| Runtime | Meaning |
| --- | --- |
| `Stacked Shifts` (`GearShift Stacked Shifts` on the settings page) | Down shifts still waiting after the current one |
| `MisShift Up Counter`, `MisShift Down Counter` | Failed attempts |
| `Compressor Status`, `Compressor Pressure` | Air supply |
| Both paddle inputs, both actuator outputs | Request and force |
| Barrel sensor voltage and `Gear` | Movement of the drum |

Extra states of `Gear Shift Status`: `Paddle Up Shift`, `Paddle Down Shift`, `Neutral Up Shift`,
`Neutral Down Shift`, `Reverse Up Shift`, `First Down Shift`, `Mis-Shift Wait`, `Clutch Lockout`,
`Paddle Hold Time`, `Compressor Pressure Lockout`, `Neutral User Lockout`, `Reverse User Lockout`,
`TPS High Lockout` [help: gear_shift_runtimes].

| Picture in the log | Likely cause [assumed] |
| --- | --- |
| Actuator on, voltage does not move, then `Mis-Shift Wait` | Dogs still loaded: unload too early, too short or too weak; low air pressure |
| Voltage moves clearly (more than the first small movement) before the unload cut | `Dog Unload Cut Delay` too long |
| Unload cut before any fork load, RPM dips, shift late | `Dog Unload Cut Delay` too short |
| Voltage reaches the new gear, stage goes on | Voltage of that gear or its margin wrong |
| Shift ends, `Gear` falls back | Margin too wide or `Actuator Delay` too long, dogs only partly in |
| Mis-shifts increase through a session | Air pressure or gearbox temperature |

## 11. Setup order

[assumed: order built from the functions above]

1. Barrel voltage for every gear, with gears fully engaged. Margins smaller than half the smallest step between
   gears.
2. Lockouts and `Max Stacked Shifts` = 0.
3. Actuators at standstill: neutral, first, reverse. Compressor and pressure lockout.
4. Measure the delay from output to drum movement. Set `Dog Unload Cut Delay`.
5. Gear ratios and `RPM Target Calculation`; limiter on with the vendor table.
6. Up shifts at moderate load, then full load. Read `Gear Shift Last Shift Period` and the mis-shift counters
   after each run.
7. Down shifts: blip target per gear, blip end, hold.
8. Open loop tables: copy the measured shift times into them.

## 12. Flaws to look for

- `mis-shift timeout` shorter than delay + unload + real drum time: every shift "fails" and is retried (section 4).
- `Mis-Shift wait time` 0 or very short: the retry starts with an unloaded engine, so the unload cut has no effect
  (section 6).
- Open loop tables left at 0 (section 6).
- `Compressor Pressure Lockout` inside the compressor's normal range (section 9).
- `DownShift TPS/APS High Lockout` with source TPS and anti-lag active: down shifts blocked (section 3).
- Blip end `Time` on a car with a good barrel sensor: slow down shifts (section 5).
- `Reverse` speed lockout on, but no driving wheel speed sensor: speed reads 0 and the lockout never blocks
  (section 3) [assumed].
- Margin in cell 0 wide enough that neutral and reverse voltages overlap (section 8).
- Many stacked shifts with a long clear time (section 7).

## 13. Contradictions in the help

| Subject | One place | Other place |
| --- | --- | --- |
| Neutral and reverse `User Defined Lockout` | The input **must be active** for the shift [help: gear_shift_control] | Shifts are **prevented while active** [help: gear_shift_control_settings, gear_shift_runtimes] |
| `TPS High Lockout` | Shown when throttle is **below** the value [help: gear_shift_runtimes] | Shift needs throttle at or below the value [help: gear_shift_control, gear_shift_control_settings] |
| Actuator after an up shift (R to N, N to 1) with half shift on | Off at once [help: gear_shift_control] | Held for `Actuator Hold` at the last duty [help: gear_shift_control_settings] |
| Down shift timeout | Checked in "Closed Loop Main" [help: gear_shift_control_settings], setting text | A down shift has no such stage; it ends the blip stage [help: gear_shift_control_settings], stage text |
| `Blip End Mode` = `Time` | "Next gear reached and duration reached" [help: gear_shift_control_settings], option text | Blip off at `Blip Duration` in any case [help: gear_shift_control_settings], stage text |

For the first two, the second column is stated on more pages or fits the name of the setting [assumed]. Test the
user lockout with the engine off before you rely on it.

## 14. Not documented

| Open point | What would settle it |
| --- | --- |
| Units of `Half Shift DC adder rate` (percent per loop is the likely reading) | Read in PCLink |
| When the counters reset | Watch over a power cycle |
| Whether a retry of a down shift repeats the blip in full | Log a forced mis-shift. The stage text says that the blip stage starts again |
| Barrel fault that starts in the middle of a shift | Bench test |
| Reaction to both paddles at once | Bench test |
