# Link G4X and G5: boost control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Modes
- 2. Units and signs
- 3. When boost control is active
- 4. Tables and how they are selected
- 5. Open loop: how the duty is built
- 6. Closed loop: the three stages
- 7. Closed loop: gains and clamps
- 8. Trims
- 9. Dome pressure control
- 10. Solenoid dead time
- 11. Solenoid output and plumbing
- 12. Electronic wastegate
- 13. Overboost protection
- 14. What else changes the boost target
- 15. Setup guide values
- 16. Runtime values to log
- 17. Boost Status
- 18. Reading a log
- 19. Flaws to look for
- 20. Firmware changes
- 21. Not documented

MAP Limit and the limiting system: [protection.md](protection.md). Torque requests: [torque.md](torque.md).
Throttle: [ethrottle.md](ethrottle.md). Tables: [tables.md](tables.md). MAP sensor: [sensors.md](sensors.md).

## 1. Modes

`Boost Mode` [help: boost_control_settings, boostcontrol]

| Mode | Controls | Output |
| --- | --- | --- |
| Open loop | duty from a table, no pressure feedback | `PWM Output` |
| Closed loop | duty table plus PID in three stages, on the `Boost Source` pressure | `PWM Output` |
| Dome pressure | **pressure in the wastegate dome**, not manifold pressure | `Pressure Output`, `Bleed Output` |
| `Disabled` | nothing; inputs, outputs and tables stay allocated | - |

- 0% duty = minimum boost (wastegate and spring decide). 100% = maximum boost, normally more than the engine can take
  [help: boostcontrol]. More duty means more boost only if plumbing and `Active State` agree (section 11).
- `Boost Source` (closed loop only): normally MAP; a pre-throttle pressure sensor can be used, which behaves better at
  part throttle [help: boost_control_settings]. Available since G4X 6.17.8 [help: ecu_firmware_version_information].
- Settings are in the windows `Boost Setup` and `Boost PID Setup` [img: boostactivation.png] [img: boostpid.png].

## 2. Units and signs

- **`Boost Target x Table` is absolute pressure** (target MAP) [help: boost_control_settings]. 1 bar of boost is about
  200 kPa absolute at sea level [help: absoluteandgaugepressure].
- In dome mode the same table holds the **dome** pressure target, in the scale of the dome sensor: gauge sensor, gauge
  target; absolute sensor, absolute target [help: boost_control_settings].
- `Boost Target Error` = target **minus** pressure. Positive means too little boost [help: boost_control_runtimes]. The
  idle error has the opposite sign ([idle.md](idle.md)).
- `Boost Target` and its error are zero in open loop [help: boost_control_runtimes].
- `MGP` = MAP minus BAP, gauge [help: analog_runtimes]. Do not compare it with a target.
- Logs may use psi for the same absolute value; the unit follows the PCLink options. 29 psi absolute is about 200 kPa.
- Wastegate trims are **percent of the base duty**; target trims are **pressure offsets** (section 8).

## 3. When boost control is active

- Active when engine speed is above `RPM Activation` **and** MAP is above `MAP Activation`
  [help: boost_control_settings]. MAP is named here, also when `Boost Source` is another sensor.
- Inactive: 0% duty in open loop [help: boostcontrol].
- `Deactivation Timeout`: how long control stays after either value falls below its limit. In closed loop this is the time
  stage 2 or 3 is kept [help: boost_control_settings].
- With the timeout at 0.0 (the guide's value) a short drop in MAP on a gear change ends the control and closed loop starts
  again in stage 1 [assumed: follows from the stage 1 rule in section 6].
- Status while waiting: `RPM Lockout` or `MAP Lockout` [help: boost_control_runtimes]. Open loop shows them since G4X
  6.18.8 [help: ecu_firmware_version_information].
- Vendor's typical values: 2000RPM and 80kPa [help: closed_loop_setup_guide]. For dome tuning with the engine off
  set both to 0 [help: boost_dome_setup].
- There is no TPS or gear condition; use table axes and trims.

## 4. Tables and how they are selected

| Table | Modes | Usual axes |
| --- | --- | --- |
| `Wastegate %DC x Table` | open and closed loop | open: X RPM, Y TPS; closed: X RPM, Y `Boost Target` |
| `Boost Target x Table` | closed loop, dome | X RPM (2D); others possible |
| `Boost Table Ratio Table` | with `Interpolate Between` | X chosen, for example % Ethanol |
| Wastegate trims: ECT, IAT, Gear, GP | open and closed loop | section 8 |
| Target trims: ECT, IAT, Gear, GP | closed loop, dome | section 8 |
| `Boost Solenoid Deadtime` | dome | battery voltage |

[help: boost_control_settings, closed_loop_setup_guide]

- `Active Tables`: `1 Table` to `3 Tables`, or `Interpolate Between`. Each target table is paired with the duty table of
  the same number [help: boost_control_settings].
- `Table x Activation`: the input that selects table 2 or 3. The higher number wins [help: boost_control_settings].
- `Interpolate Between`: 0% = table 1, 100 = table 2, in between a mix, for duty and target alike
  [help: boost_control_settings]. Only tables 1 and 2 take part.
- Why TPS is on the open loop axis: at part throttle the turbo pressure is above manifold pressure, and holding the same
  MAP at every throttle angle takes away the driver's control [help: boost_control_settings]. A closed loop tune with a
  target that ignores TPS or APS has this problem on MAP.
- Why `Boost Target` is on the closed loop axis: the base duty follows when a trim or a switch changes the target
  [help: boost_control_settings]. The rows must span the whole target range [help: closed_loop_setup_guide], including
  the lowest trimmed target; outside it the end row is held.
- `Boost Target` as axis with target tables switched off or in open loop reads 0 (section 2), so the table sits in its
  lowest row [assumed].

## 5. Open loop: how the duty is built

- Duty = active `Wastegate %DC` value plus the sum of the trims while active; 0% when not active [help: boostcontrol].
- Trims are percent of the base: base 50% with a trim of -50% gives 25% [help: boost_control_settings]. For several trims:
  base x (1 + sum/100) [assumed: from "sum of the trim tables"; test with two trims].
- `Voltage Compensation` (open and closed loop) corrects duty for battery voltage away from 14V
  [help: boost_control_settings]. Output duty and table then differ.
- `Min DC Clamp` and `Max DC Clamp` are listed only for closed loop and dome mode, yet the `Voltage Compensation` text, valid
  for open loop too, says the result stays between min and max [help: boost_control_settings].

## 6. Closed loop: the three stages

| Stage | Starts when | Duty |
| --- | --- | --- |
| 1 | control becomes active | fixed `Stage 1 Duty` (typical 90%) |
| 2 | pressure >= target - `Stage 2 ON` | base table + P + D |
| 3 | pressure >= target - `Stage 3 ON`, held for `Stage 3 ON Delay` | base + P + I |
| back to 2 | pressure < target - `Stage 3 ON` - `Stage 3 Hysteresis` | |

[help: boost_control_settings, boostcontrol]

Vendor's figure: target 250, `MAP Activation` 100, `Stage 2 ON` 50, `Stage 3 ON` 20, `Stage 3 Hysteresis` 10. Stage 1 runs
from 100 to 200, stage 2 from 200, stage 3 from 230 and back below 220 kPa [img: booststages.png].

- **Stage 1 does not come back when boost falls.** It restarts only after the RPM or MAP lockout level has been reached
  [help: boostcontrol]. So after a shift the turbo spools on stage 2 duty, unless MAP dropped below `MAP Activation`.
- **No integral in stage 2, no derivative in stage 3.** A steady offset in stage 2 is never removed. If the base duty leaves
  boost more than `Stage 3 ON` below target, stage 3 never starts [help: boost_control_settings].
- `Base DC Mode`: `Stage 2` freezes the base at its last stage 2 value during stage 3; `Stage 2-3` keeps following
  the table [help: boost_control_settings]. With `Stage 2`, a table that changes over RPM is not followed in a long pull, and
  the integral has to do that work, up to its clamp [assumed]. The setup guide uses `Stage 2`
  [help: closed_loop_setup_guide].
- At the change from stage 1 to 2 the duty jumps from `Stage 1 Duty` to the table value: too low a base gives a dip, too
  high an overshoot [assumed].
- Stage settings are pressure differences below target, so a target change moves all switch points.

## 7. Closed loop: gains and clamps

| Setting | Scaling in the help | Guide's first value |
| --- | --- | --- |
| `Proportional Gain` | gain 1.0 and 1 kPa error = 0.5% duty | 0.2 |
| `Integral Gain` | gain 1.00 and 1 kPa error = 25%/sec | 0.1 |
| `Derivative Gain` | gain 1.00 and 1kPa/millisecond = 1% | 0.1 |
| `Integral Clamp` | +/- percent duty | 15% |
| `Min DC Clamp` / `Max DC Clamp` | limits of the solenoid duty | 10.0% (shown) / 90% |

[help: boost_control_settings, closed_loop_setup_guide] [img: boostpid2.png]

- **The proportional scaling contradicts itself.** The definition says 0.5% per unit; the worked example uses gain 5.0,
  10kPa and 0.1% to get 5% more duty (55% from 50%) [help: boost_control_settings]. The definition would give 25% more.
  The example also writes the error as -10, which taken literally gives 45%. Determine it from a log:
  `Boost - Proportional` divided by (gain x `Boost Target Error`).
- The integral is fast: by the definition, gain 0.1 with 10 kPa error moves 25% per second and fills a 15% clamp in 0.6 s
  [assumed: arithmetic on the help's scaling].
- `Integral Clamp` reached: status `Integral Clamp Active`, target not reachable by the integral alone
  [help: boost_control_runtimes]. Correct the base table first; the help suggests a wider clamp when the target is missed at
  high RPM [help: boost_control_settings].
- P, I and D all 0 = open loop duty with the closed loop stages. This is the recommended way to tune the base table
  [help: boost_control_settings].
- `Max DC Clamp`: Link and Mac solenoids are fully open from about 77% duty, so more only slows the loop's recovery
  [help: boost_control_settings]. The setup guide still uses 90% [help: closed_loop_setup_guide].
- `Min DC Clamp`: should be 0% for the Link 3 port solenoids [help: boost_control_settings]; the guide's screenshot shows
  10.0% [img: boostpid.png]. A minimum above 0 keeps boost above spring pressure for as long as control is active
  [assumed].
- Whether the clamps also limit `Stage 1 Duty` is not stated. Keep `Stage 1 Duty` within the clamps.
- Live view of the terms: `PID Setup`, `Boost Control` (closed loop mode) [help: pid_setup].

## 8. Trims

| Source | Duty trim (percent of base) | Target trim (offset in pressure) |
| --- | --- | --- |
| Coolant | `Boost ECT Wastegate Trim Table` | `Boost ECT Target Trim Table` |
| Intake air | `Boost IAT Wastegate Trim Table` | `Boost IAT Target Trim Table` |
| Gear | `Boost Gear Wastegate Trim Table` | `Boost Gear Target Trim Table` |
| Free | `Boost GP Wastegate Trim Table` | `Boost GP Target Trim Table` |

[help: boost_control_settings]

- Modes: duty trims in open and closed loop; target trims in closed loop and dome [help: boost_control_settings].
- -10 in a duty trim removes 10% **of** the base (50 to 45). -10 in a target trim removes 10 kPa.
- The setup guide writes its IAT duty trim as "%DC" (-12 at 0, -8 at 10, -6 at 20, -4 at 30, -2 at 40, 0 at 50 degrees)
  [help: closed_loop_setup_guide], but the settings page defines percent of base [help: boost_control_settings].
- In closed loop, change duty and target trims together: a lower target with an untrimmed base gives overshoot
  [help: boost_control_settings]. If the base table has `Boost Target` on its axis, the base already follows the target;
  a duty trim then counts twice [assumed].
- Gear trims use the `Gear` runtime. The number of forward gears in gear detection sets how many cells are visible
  [help: chassis_and_body_runtimes, gear_detection]. No gear signal, no gear trim.
- GP tables: `GP Boost Tables` (`GP Wastegate Tables` in the closed loop screenshot) is OFF, ON or an input; trims apply
  while the input is active [help: boost_control_settings] [img: boostactivation.png].
- ECT and IAT duty trims act in open loop too, and are the usual reason why duty differs from the table.

## 9. Dome pressure control

- Two solenoids hold the pressure in the wastegate dome from a high pressure bottle (CO2) or an air supply. One PID gives
  a signed `WGate DC`: above 0 the pressure solenoid runs at that duty, below 0 the bleed solenoid, 0 = both shut
  [help: boostcontrol].
- **MAP is not in the loop.** Rough rule: manifold pressure rises by about the dome pressure added to the spring (10psi
  spring + 20psi dome = about 30psi). The relation must be measured and may bend at the extremes
  [help: boost_dome_setup]. A dome log with perfect target tracking can still have wrong boost.

| Setting | Meaning | Guide |
| --- | --- | --- |
| `Dome Pressure Source`, `Calibration`, `Error Value` | sensor and the value used in a fault | - |
| `PWM Frequency` | both solenoids | 30Hz |
| `Max Target Ramp Rate` | limit on target change, up and down; 0 = off | 800KPa/s |
| `Deadband` | both solenoids off within target +/- value | 0Kpa |
| `Min DC Clamp`, `Max DC Clamp` | | 0%, 70% |
| `Proportional Gain`, `Integral Gain`, `Derivative Gain` | | 0.2, 0, 0 |
| `Integral Clamp` | | 5% |
| `MAP Limit` | MAP above this: full bleed; 0 = no limit | - |
| `Reactivation Delay` | how long full bleed is held after MAP is back below | - |

[help: boost_control_settings, boost_dome_setup] [img: boostpiddome.png]

- **`Error Value` is the dome pressure used while the sensor input is in fault** [help: boost_control_settings,
  analog_pin_settings]. The help gives no advice on it. A value below the target makes the loop add pressure, one above the
  target makes it bleed [assumed: from target minus pressure], so it belongs above the highest target.
- `Max DC Clamp` in dome mode: 70% to start [help: boost_dome_setup]; typical 40% to 85% depending on wastegate,
  solenoid, plumbing and gas pressure [help: boost_control_settings]. Section 15 (90%) is closed loop.
- Supply regulated to about 1.5 to 2 times the highest dome pressure. Sensor in the dome or close to it, not at the tee
  by the solenoids, where the signal is noisy [help: boost_dome_setup].
- Tuning: plot `Dome Pressure` over `Boost Target`; step between about 20% and 80% of the maximum; raise P until it
  snaps to target with little overshoot; then a little I; D is rarely needed. Small spikes do not reach the
  manifold [help: boost_dome_setup] [img: boostpiddometune.png].
- A deadband saves gas and costs accuracy [help: boost_control_settings].
- Twin gates: tee one line to both; one gate carries the sensor [help: boost_control_plumbing].
- A gauge dome sensor reads 0 when vented, an absolute one about 100 kPa. A target below what a vented dome reads
  keeps the bleed open and can never be reached [assumed].

## 10. Solenoid dead time

- `Boost Solenoid Deadtime` exists only for dome mode [help: boost_control_settings]. In ms over battery voltage.
- It is applied **after** `WGate DC`, so the output's duty is higher than `WGate DC`
  [help: boost_control_settings]. At 30 Hz one period is 33.3 ms: 4 ms adds about 12% duty [assumed: arithmetic].
- PCLink ships tables for the Link 3 port solenoid at four supply pressures. Import the one closest to the bottle regulator
  pressure: right click the table, `Import/Export`, `Import from file` [help: boost_dome_setup]. The help names the folder
  `C:\Link G5\Calibration files` [help: boost_control_settings]; the 7.8.2 program folder has them in `Calibrations`.

| Volts | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 500 kPa | 8.90 | 7.15 | 6.00 | 5.10 | 4.50 | 4.00 | 3.65 | 3.35 |
| 600 kPa | 11.10 | 7.35 | 6.15 | 5.30 | 4.60 | 4.05 | 3.65 | 3.35 |
| 700 kPa | 20.00 | 7.25 | 6.40 | 5.55 | 4.80 | 4.25 | 3.75 | 3.45 |
| 800 kPa | 20.00 | 8.50 | 7.00 | 6.00 | 5.20 | 4.60 | 4.10 | 3.70 |

[pclink: Calibrations/Boost Solenoid Deadtime 500kpa.lte] [pclink: Calibrations/Boost Solenoid Deadtime 600kpa.lte]
[pclink: Calibrations/Boost Solenoid Deadtime 700kpa.lte] [pclink: Calibrations/Boost Solenoid Deadtime 800kpa.lte]

- The files run from 7 to 22 V, with 20.00 at 7 and 8 V. Their X axis is runtime 1081, `Batt Voltage`
  [pclink: DefaultParameterConfig.rtcr]. The unit ms is not in the file; it follows from the help's plot.
- Other solenoids: slow ramps between two targets with P only (guide: ramp 30 Kpa/s, P 0.40, clamps 0 and 100%), repeated
  at each voltage [help: boost_dome_setup] [img: boostpiddomedeadtime.png].

| In the ramp test | Meaning |
| --- | --- |
| dome lags the target, large `WGate DC` (14% at 0 ms in the plot) | dead time too small |
| dome on the target, `WGate DC` about 1 to 2% | right |
| dome and duty noisy, gas filled and dumped all the time | dead time too large |

[help: boost_dome_setup] [img: boostpiddomedeadtimeplot.png]

- Slightly too small is the better side: it acts as a small deadband and saves gas [help: boost_dome_setup].

## 11. Solenoid output and plumbing

- `PWM Frequency`: typical 20Hz in open and closed loop, 30Hz for dome [help: boost_control_settings]. Below the output
  setting the window shows the output's `Test` and `Active State` (`Low` in the guide) [img: boostactivation.png].
- One solenoid wire goes to switched 12V, the other to the output [img: hmfile_hash_fc04e87e.png].

| Layout | Port 1 | Port 2 | Port 3 |
| --- | --- | --- | --- |
| 3 port, internal gate | vent | wastegate | compressor |
| 3 port, external gate | compressor (tee, other branch to the lower gate port) | top of the gate | vent |
| Dome, pressure solenoid | from regulator | to the dome tee | plugged |
| Dome, bleed solenoid | from the dome tee | vent | plugged |

[img: hmfile_hash_fc04e87e.png] [img: hmfile_hash_1cadc0f3.png] [img: boostdomeplumbing.png] [img: hmfile_hash_e5847930.png]

- 4 port, external gate: `IN` compressor, `A` top, `B` bottom, `EX` vent [img: hmfile_hash_41bf2f84.png].
- Internal and external gate use ports 1 and 3 the other way round. A solenoid moved between layouts without changing hoses
  reverses the effect of duty [assumed].
- High duty needed for the target: the drawings suggest a restrictor in the supply line [img: hmfile_hash_fc04e87e.png].
- Firmware before G4X 6.20.15 with voltage compensation could leave the solenoid on while boost control was inactive
  [help: ecu_firmware_version_information].

## 12. Electronic wastegate

- Boost control has no electronic wastegate mode. The help's way: a `GP H-Bridge` in `Closed Loop - ON`, with the boost
  control output (`WGate DC`) on an axis of its `Target Table` and a position sensor as `Feedback Source`
  [help: gphbridge]. Available since G4X 6.28.1 / G5 7.5.1 [help: ecu_firmware_version_information].
- The GP H-bridge needs position settings, clamps and `Fault Delay` of its own; codes 124 and 125
  (`GP H-Bridge 1 Fault`, `GP H-Bridge 2 Fault`) come from its accumulator [help: gphbridge, ecu_fault_codes].
  Details: [outputs.md](outputs.md).
- Mind the sense: more `WGate DC` = more boost = gate more closed, so the position table usually falls as duty rises
  [assumed].

## 13. Overboost protection

| Function | Effect | Limits |
| --- | --- | --- |
| `MAP Limit` under engine protection | fuel and/or ignition cut | absolute MAP; cuts, does not lower duty [help: engine-protection] |
| `MAP Limit` in dome mode | full bleed | dome mode only; 0 = off [help: boost_control_settings] |
| Fault code 56 `MAP Above Fault Code Value` | a code only | value set by the user [help: ecu_fault_codes] |

- Two settings share the name `MAP Limit`. Ask which window a value comes from.
- The limit control range sits **below** the limit: 250kPa with a range of 10kPa starts cutting at 240
  [help: limiting_system]. The target plus normal overshoot must stay below that point.
- Boost control has no fault reaction of its own in the help for a MAP sensor failure in closed loop.

## 14. What else changes the boost target

- Torque management: the target is reduced at `Boost Trim Rate` until the torque request is met or the duty is at its
  minimum, and restored at `Boost Recovery Rate`. Only in closed loop mode [help: torque_management]. Runtime:
  `Torque Management Boost Trim` [help: torque_management_runtimes].
- `Overall Torque Request` (Nm) can replace pedal or throttle on the axis of the target table
  [help: torque_management_setup, torque_management_runtimes].
- Timers, flex fuel, speed or slip: through table axes, GP trims or table switching. Any runtime can be an
  axis since G4X 6.18.8 [help: ecu_firmware_version_information].
- The help lists no launch or anti-lag boost target; use `Table x Activation`.

## 15. Setup guide values

Vendor's starting points for up to 220kPa absolute [help: closed_loop_setup_guide]

1. Closed loop, output, 20 Hz, 2000RPM, 80kPa, timeout 0.0s, `Base DC Mode` = `Stage 2`.
2. `Stage 1 Duty` 90%, `Stage 2 ON` 50kPa, `Stage 3 ON` 15kPa, `Stage 3 Hysteresis` 10kPa, `Stage 3 ON Delay` 0.5s,
   `Max DC Clamp` 90%, gains 0, `Integral Clamp` 15%. Trims 0 except IAT duty.
3. Target table flat at 180. Duty table: RPM by `Boost Target` with rows 180, 200, 220. Tune row 180, then set the target to
   200 and tune that row, then 220. (The guide's "repeat steps 14 and 15" must mean steps 20 and 21.)
4. Soft gains: P 0.2, I 0.1, D 0.1. Test at several targets.

The screenshot shows row 180 at 25 to 35% and row 220 at 60 to 72.5%, an example, not data for an engine
[img: boosttargetwastegate.png].

## 16. Runtime values to log

| Name | Meaning |
| --- | --- |
| `Boost Status`, `Active Boost Table` | state and table in use |
| `Boost Target`, `Boost Target Error` | absolute (or dome) target; target minus actual |
| `WGate DC` | commanded duty; negative = bleed in dome mode |
| `Boost Base DC` | table duty before the trims |
| `Boost - Proportional`, `Boost - Integral`, `Boost - Derivative` | PID parts in duty |
| `ECT WGate Trim`, `IAT WGate Trim`, `Gear WGate Trim`, `GP WGate Trim` | duty trims |
| `Dome Pressure` | dome mode only |

[help: boost_control_runtimes]

- The help text of `Boost - Proportional` and `Boost - Derivative` is swapped: the page describes the first as the derivative
  part and the second as the proportional part [help: boost_control_runtimes]. Trust the names, and confirm with D gain at 0.
- Add engine speed, MAP, `Pre-Throttle Pressure`, `Throttle Differential Pressure`, `TPS (Main)`, `APS (Main)`, `Gear`,
  IAT, ECT, BAP, `Batt Voltage`, `Torque Management Boost Trim`, the `MAP Limit` status and value, and the
  duty of the solenoid output.
- There is no runtime for the size of the target trims or the stage switch points; compute them from the table.

## 17. Boost Status

| Text | Meaning |
| --- | --- |
| `OFF` | boost control off |
| `RPM Lockout` / `MAP Lockout` | below the activation value |
| `Open Loop` | running open loop |
| `Stage 1 (Pre-Spool)` | fixed `Stage 1 Duty` |
| `CL-Stage 2 Active` / `CL-Stage 3 Active` | P and D / P and I |
| `Integral Clamp Active` | integral at its clamp, target not reached |
| `Dome Control` / `Deadband` | dome mode running / inside the deadband |
| `MAP Limit` | dome mode, limit exceeded, full bleed |

[help: boost_control_runtimes]

- In a CSV these are numbers the help does not list. One third-party log shows 1 throughout, 0 to 1766 rpm, never on boost
  [web: sample-pc-log-csv]. Inferred: 1 = a lockout, probably `RPM Lockout` [assumed].

## 18. Reading a log

- Stays in `Stage 1 (Pre-Spool)`: pressure never came within `Stage 2 ON` of the target. Leak, turbo size, gate
  opening early, or a cut, such as a `MAP Limit` far below the target ([protection.md](protection.md) section 4).
  `WGate DC` is then the fixed `Stage 1 Duty`, not a clamp.
- Stays in `CL-Stage 2 Active` with a constant positive error: base duty too low, the integral never starts (section 6).
- Overshoot at the change from stage 1: raise `Stage 2 ON` or lower the base; the integral is not involved yet.
- Overshoot after stage 3 begins: integral built up during the approach, or `Stage 3 ON` too wide.
- Boost falls at high RPM in stage 3 with the integral climbing: frozen base (`Base DC Mode` = `Stage 2`) or turbo limit.
- Negative error with `WGate DC` at `Min DC Clamp`: boost creep; the gate cannot flow enough, or a hose is wrong.
- `WGate DC` at `Max DC Clamp` with positive error, in stage 2 or 3 only: no more control authority.
- MAP on target at part throttle with a high `Pre-Throttle Pressure`: the turbo works against the plate; use `Boost Source`
  before the throttle or a pedal axis.
- Dome mode: judge first dome against target, then MAP against the wanted boost. They are separate problems.

## 19. Flaws to look for

- Target typed as gauge: 100 for "1 bar" is atmospheric pressure, so the error is negative at any boost and
  the loop pulls duty down as far as the clamps allow.
- Dome target typed as manifold pressure, or absolute sensor with gauge targets.
- `Boost Target` rows of the duty table do not span the targets after trims.
- `Stage 3 ON` smaller than the real steady error of the base table.
- `Stage 3 ON` greater than `Stage 2 ON`: stage order makes no sense.
- `MAP Activation` above the MAP reached during spool: stage 1 starts late or never.
- Duty trim entered as absolute duty, or target trim entered as percent.
- `Max DC Clamp` below `Stage 1 Duty`.
- Engine `MAP Limit` closer to the target than the overshoot plus the control range.
- Dome mode with no dead time table: large steady error and high `WGate DC`.
- `Voltage Compensation` on and the solenoid duty compared with the table value.

## 20. Firmware changes

| Version | Change |
| --- | --- |
| G4X 6.15.16 | `Boost GP Target Trim Table` |
| G4X 6.16.15 | higher maximum D gain |
| G4X 6.17.8 | `Boost Base DC` runtime; pressure source selection |
| G4X 6.18.8 | voltage compensation on/off; lockouts shown in open loop |
| G4X 6.20.15 | solenoid no longer stays on through voltage compensation |
| G4X 6.21.12 | dome pressure control; switched GP tables; fault code 56 |
| G4X 6.24.370 / G5 7.1.370 | `Boost Target Error` runtime |
| G4X 6.30.2 / G5 7.7.2 | `Pre-Throttle Pressure`, `Throttle Differential Pressure` |

[help: ecu_firmware_version_information]

## 21. Not documented

- True scaling of `Proportional Gain` (section 7), and whether the dome loop uses the same scaling.
- Whether stage switch points use `Boost Source` or MAP: the text says manifold pressure.
- Integral behaviour at stage changes, lockout and table switch. Test: log `Boost - Integral` over a gear change.
- Closed loop reaction to a failed MAP or boost sensor. Test: unplug on the bench and watch `WGate DC`.
- How several trims combine, and whether a trimmed duty is clamped in open loop.
- Range limits of the settings. The help gives typical values only.
