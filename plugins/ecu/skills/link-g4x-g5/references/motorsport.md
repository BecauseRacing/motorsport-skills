# Link G4X and G5: launch control, anti-lag and cyclic idle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Launch control: modes and conditions
- 2. Launch RPM limit and its limiter
- 3. 3D Launch RPM Table: filling it
- 4. Latched Launch RPM: rolling start
- 5. Launch ignition trim and fuel trim
- 6. Anti-lag: when it is active
- 7. Anti-lag: settings
- 8. Anti-lag: the four tables and dual tables
- 9. Cyclic idle
- 10. Air bleed: ISC override, solenoid and e-throttle
- 11. Four setups from the help
- 12. What launch and anti-lag switch off elsewhere
- 13. Runtime values to log
- 14. Changes by firmware version
- 15. Flaws to look for
- 16. Not documented

Nitrous, race timer and power management: [motorsport-2.md](motorsport-2.md). The limiter settings used by launch:
[protection.md](protection.md) sections 2 and 3. Gear shift control: [gearshift.md](gearshift.md). Traction control:
[traction.md](traction.md). The help pages here make no difference between G4X and G5.

## 1. Launch control: modes and conditions

Menu: `Motorsport`, `Launch Control` [help: launchcontrol]:

| Mode | Launch RPM comes from | Use |
| --- | --- | --- |
| `OFF` | - | - |
| `Single Launch RPM` | One value, `Launch RPM`. Not speed dependent | Clutch switch or transbrake launch |
| `3D Launch RPM Table` | `Launch RPM Table` against vehicle speed | RPM rises with speed to hold a chosen slip |
| `Latched Launch RPM` | Engine speed at the moment the switch was pressed | Rolling start |
| `Disabled` | - | Function off, settings and tables kept |

Launch is `Active` only when **all four** conditions below are met
[help: launch_control_runtimes, launch_control_mode_single].

| Condition | Setting | Rule |
| --- | --- | --- |
| Input | `Activation Control` | Input active |
| Time | `Arming Time` [s] | Input active for at least this long. Stops an unwanted limit during gear changes on a clutch switch |
| Speed | `Disarming Speed` [kph] | Off when **driven** wheel speed is above this value |
| Throttle | `TPS Activation` [%] | Off when `TPS (Main)` is below this value. Since G4X 6.17.8 [help: ecu_firmware_version_information] |

- In Link's words the *driven* wheels are the free-rolling ones and the *driving* wheels are connected to the
  engine [help: speed_sources, percent_slip_calculation]. So `Disarming Speed` looks at the undriven axle:
  wheelspin does not disarm launch. With no driven speed source set up the speed reads 0, launch never
  disarms on speed, and a clutch switch brings the launch limit back at every shift that is longer than
  `Arming Time` [assumed].
- `TPS Activation` uses `TPS (Main)`, also on e-throttle cars [help: launch_control_mode_single]. When a torque or
  traction function closes the throttle below this value, launch drops out [assumed].
- Statuses: `Off`, `Inactive` (on, conditions not met), `Active` [help: launch_control_runtimes]. There is no status
  that says which condition is missing. Log the input, driven wheel speed and `TPS (Main)` next to it.

## 2. Launch RPM limit and its limiter

Launch has its own copy of the limiter settings: `Limit Mode`, `Advanced Mode`, `Hard Limit`, `Cut Effect`,
`Limit Control Range`, `Hard Limit Activation`, `TPS Low`, `End Cut`, `Start Cut (TPS 100)`,
`Start Cut (TPS Low)`, `Cut Decay Time`, `Limit Ignition Trim`, `Limit Fuel Trim`, `Trim Decay Time`
[help: launch_adjustments]. Meaning and typical values: [protection.md](protection.md) section 3.

- The range lies below the limit. With `Launch RPM` 5000 and the default range of 200 RPM the cut starts at 4800
  [help: launch_adjustments, latched_launch_rpm_mode].
- `Limit Mode` = `OFF` or `Disabled` in the launch folder: launch can be `Active` and apply its trims, but no RPM
  limit acts [assumed].
- `Cut Decay Time` also delays the return of torque when the clutch switch is released: 500 ms is the typical
  value of the help [help: launch_adjustments]. On a launch this shows as cut that fades after the status left
  `Active` [assumed].
- `Launch RPM` has a resolution of 1 RPM since PCLink 6.16.26, 100 RPM before [help: pclink_version_information].
- Start with a limit that is too low for the speed, then raise it [help: launch_adjustments].

## 3. 3D Launch RPM Table: filling it

The table gives the RPM limit at each vehicle speed. The speed must come from a wheel that does not slip. More
slip is needed at low speed so that the engine does not stall [help: launch_control_mode_3dtable].

The help gives this formula for zero slip [help: launch_control_mode_3dtable]:

    0% slip RPM = (Speed x Cal x Ratio) / 360
    Speed in km/h, Cal = speed calibration of the digital input, Ratio = un-normalised gear ratio
    Example: 25 x 260 x 169.3 / 360 = 3057 RPM; with 12% slip: 3057 x 1.12 = 3424 RPM

**The Ratio in this formula is not the number in today's Gear Ratio Table.** `Cal` is pulses per 100 m
[help: speed_sources], so Speed x Cal / 360 is the sensor frequency in Hz (25 x 260 / 360 = 18.06 Hz), and the
formula needs RPM per Hz [assumed: unit check]. The gear detection page mixes both: its text says engine speed to
"speed sensor frequency", its equation and its manual entry rule say RPM / speed in kph [help: gear_detection].
The runtime `Gear Ratio Calc.` is in RPM/kph [web: sample-pc-log-csv]. With that number [assumed: arithmetic]:

    0% slip RPM = Speed (km/h) x Gear Ratio (RPM per km/h) x Gear Normalise Ratio
    Same example: 169.3 RPM/Hz x 260 / 360 = 122.3 RPM per km/h; 25 x 122.3 = 3057 RPM

- `Gear Ratio Calc.` shows this number live, from the driving wheel speed; it is 0 unless `Gear Detection Mode` is
  `RPM / Speed` [help: gear_detection, chassis_and_body_runtimes]. Read it without wheelspin.
- To add slip to the whole table: select the cells, press Ctrl and +, type for example `12%`, Enter
  [help: launch_control_mode_3dtable].

## 4. Latched Launch RPM: rolling start

- The driver presses and holds a button. After `Arming Time` the ECU limits to the RPM at which the switch was
  pressed. The car holds speed while the throttle opens. Releasing the button ends launch
  [help: latched_launch_rpm_mode].
- The help describes the latch point in one sentence as the RPM "at which the switch was pressed (after the
  Arming time has passed)" [help: latched_launch_rpm_mode]. It is not clear if the RPM is taken at the press or at
  the end of the arming time. `Launch Limit` in RPM shows the number that was latched.
- The default range of 200 RPM is wrong for this mode: the cut would pull the engine 200 RPM below the latch
  point. The help recommends `Limit Control Range` = 0 RPM, which needs `Advanced Mode` = `ON`
  [help: latched_launch_rpm_mode].
- With range 0 there is no ramp left. The cut at the limit is then set by `End Cut` and `Hard Limit` [assumed].
- `Activation Control` = `Always ON` is not suitable here [help: latched_launch_rpm_mode].
- `Disarming Speed` must be above the rolling speed, otherwise launch never becomes active [assumed: follows from
  the condition in section 1].

## 5. Launch ignition trim and fuel trim

Used by all modes [help: launch_adjustments].

| Setting | Meaning |
| --- | --- |
| `Ign Retard Mode` | `Degrees`: added to the normal timing. `Degrees Absolute`: replaces the timing |
| `Ignition Retard Adjust Mode` | One value (single zone) or a 3D table |
| `Launch Ign Trim` | The single value. Negative = retard |
| `Ign Trim Activation (TP)` | Trim applies when throttle is above this **and** RPM is above the next setting. Single zone only |
| `Ign Trim Activation (RPM)` | See above. Single zone only |
| `Ign Trim Decay Time` | Time for the trim to fade out. Single zone only. No decay in `Degrees Absolute` |
| `Fuel Trim Table` | Turns on a 3D fuel trim table, % |

| Mode | Value | Normal timing | Result [help: launch_adjustments] |
| --- | --- | --- | --- |
| `Degrees` | -30 | 12 BTDC | 18 ATDC |
| `Degrees Absolute` | -35 | any | 35 ATDC |

- Vendor starting points: a trim that ends at about 20 degrees ATDC; `Ign Trim Activation (TP)` 85%; trim 0 for
  engines without a turbo [help: launch_adjustments].
- In `Degrees` mode the final angle moves with the ignition table, ECT and IAT trims. Judge it by
  `Ignition Angle`, not by the trim.
- `Limit Ignition Trim` and `Launch Ignition Trim` are not added. "The greater" is applied [help: ignition_runtimes];
  whether that means more retard or the higher signed number is not stated.
- Example table, for a rev limit of 7000 RPM: 0 up to 4500 RPM or up to 50% TPS; -15 from 5000 to 6500 RPM at 60
  to 90% TPS; -30 at 100% TPS [help: launchfuelignitiontables][img: launchretardtable.png]. The step in throttle
  lets the driver stage with little retard and build boost with full throttle.
- Typical axes: Engine Speed and `TPS (Main)` [help: launchfuelignitiontables].
- `Launch Ignition Trim` reads the trim in `Degrees`. In `Degrees Absolute` the ignition angle is set to this value
  [help: ignition_runtimes].

## 6. Anti-lag: when it is active

Two steps: the system is **armed** by an input, then becomes **active** by RPM and throttle
[help: antilag_settings].

    armed   = Anti-Lag System Arming input active (DI, virtual aux or Always ON)
    enter   = armed AND RPM > AL Enable RPM AND TPS (Main) > AL Enable TPS + TPS Hysteresis
    stay    = RPM above AL Enable RPM, OR TPS above AL Enable TPS - TPS Hysteresis
    leave   = RPM below AND TPS below, both for the whole AL Deactivation Timeout
    abort   = arming input off: anti-lag stops at once, no timeout

- Hysteresis example: `AL Enable TPS` 70%, `TPS Hysteresis` 10%: enter above 80%, leave below 60%
  [help: antilag_settings].
- **RPM alone keeps it on.** With `AL Enable RPM` 3000 the function stays active for as long as RPM is above 3000,
  also with the throttle closed for a minute [help: antilag_settings]. The timeout is not a limit on total
  anti-lag time. It starts only when RPM has also dropped. The help gives no maximum time setting.
- Below 500 RPM anti-lag is disabled, status `OFF: RPM < 500` [help: antilagruntimes].
- While active, all anti-lag tables apply at **every** throttle position. That is why the retard, fuel and cut
  tables must be 0 from about half throttle up [help: antilagretardtable, antilagfueltable].
- The help writes `AL Enable TP` and `AL Enable TPS` for the same setting.

## 7. Anti-lag: settings

| Setting | Meaning [help: antilag_settings] |
| --- | --- |
| `Anti-Lag Mode` | Master `ON` / `OFF` |
| `Anti-Lag System Arming` | DI, virtual aux or `Always ON` |
| `Anti-Lag Solenoid` | Output that is on with anti-lag **or** cyclic idle; bleeds air |
| `AL Ign Cut Table` | Turns on the ignition cut table |
| `AL Fuel Cut Table` | Turns on the fuel cut table, since G4X 6.24.370 and G5 7.1.370 [help: ecu_firmware_version_information] |
| `ISC Override` | Lets anti-lag and cyclic idle take over the idle actuator or e-throttle |
| `AL Ign Retard Mode` | `Degrees` or `Degrees Absolute` |
| `AL Enable RPM`, `AL Enable TPS`, `TPS Hysteresis`, `AL Deactivation Timeout` | Section 6 |
| `AL ISC Override Table`, `Cyclic ISC Override Table` | Section 10 |

## 8. Anti-lag: the four tables and dual tables

| Table | Unit | Vendor example (0 from 40% TPS up and at 1000 RPM and below; cut tables 0 also at 1500) |
| --- | --- | --- |
| `Anti-Lag Ign Retard Table` | Degrees, negative = retard | -50 at 0 to 20% TPS, -25 at 30% TPS, 1500 to 7000 RPM [img: hmfile_hash_5a48e4ad.png]. Text: -25 to -50 [help: antilagretardtable] |
| `Anti-Lag Fuel Trim Table` | % extra fuel, 0 = no change; can also remove fuel | 5.0 at 0 to 20% TPS, 2.5 at 30% [img: hmfile_hash_8fd1f017.png]. Text: 0 to 10% [help: antilagfueltable] |
| `Anti-Lag Ignition Cut Table` | % cut | At 0 to 10% TPS: 30 at 2000 to 2500 RPM, 60 from 3000 RPM. 15 to 30 at 30% TPS [img: hmfile_hash_37a67040.png]. Text: around 50% [help: antilagigncuttable] |
| `Anti-Lag Fuel Cut Table` | % cut | 30 at 2000 RPM to 70 at 7000 RPM at 0% TPS; 25 to 55 at 30% TPS [img: hmfile_hash_f30f5e63.png]. Text: around 50% [help: antilagfuelcuttable] |

- Axes in all examples: Engine Speed and `TPS (Main)`.
- `Degrees`: the value is added. Normal timing 25 BTDC with -50 gives 25 ATDC. **The help states 35 ATDC for this
  example** [help: antilagretardtable]; the arithmetic 25 - 50 = -25 does not support that.
- `Degrees Absolute`: the value is the timing. **0 is a special case: it means normal timing**, not TDC
  [help: antilagretardtable, antilagruntimes]. Between a cell with -25 and a cell with 0 the interpolated value
  is a real command, for example -5, so timing passes through about TDC and then jumps to the normal angle when
  the value reaches exactly 0 [assumed: linear interpolation]. Expect a torque step at the edge of the zone.
- Ignition cut sends unburnt fuel to the exhaust, where it burns: more turbine energy, more heat. Fuel cut sends
  a cylinder of cool air: it lowers EGT and works with an ignition-cut strategy or with retard plus positive
  fuel trim [help: antilag_settings].
- Both cut tables on at once: how the two percentages share the cylinders is not documented.

**Dual tables** [help: antilag_dual_tables]: `Ign Retard Table2 Activation`, `Fuel Table2 Activation`,
`Ign Cut Table2 Activation`. Each has its own DI or virtual aux; while active, table 2 replaces table 1. The help
names no second fuel **cut** table, although PCLink has an active table status for it (`AntiLag Fuel Cut Table RTS`)
[pclink: DefaultParameterConfig.rtcr].

## 9. Cyclic idle

Purpose: hold idle speed with a **fuel cut** when the throttle is permanently open for anti-lag. Needed only when
the ECU cannot remove the extra air. Not needed with e-throttle [help: antilag, antilag_with_electronic_throt].
Anti-lag and cyclic idle are never on at the same time [help: antilag].

| Setting | Meaning [help: antilag_cyclic_idle] |
| --- | --- |
| `Cyclic Idle Mode` | `OFF`; `Always ON` (also when disarmed); `Cool Down` (a set time after anti-lag goes from active to armed); `ON = System Armed` |
| `Cyclic Idle Limit` | RPM. Typical 1800. 0 = no limit (since G4X 6.24.370, G5 7.1.370) [help: ecu_firmware_version_information] |
| `Cyclic Idle Low` | TPS below which the cyclic limit applies in full. About 2% above the closed throttle position |
| `Cyclic Idle High` | TPS above which the normal RPM limit applies |
| `Cool Down Timeout` | Duration in `Cool Down` mode |
| `Advanced Mode` | `ON` shows `Limit Range`, `Cut Effect`, `Start Cut`, `End Cut` |
| `Limit Range` | Typical 200 RPM. Smaller = more aggressive sound |
| `Cut Effect` | `Adaptive` or `Constant` |
| `Start Cut`, `End Cut` | Typical 30% and 90% |

- Between `Low` and `High` the RPM limit is interpolated from the cyclic limit to the normal RPM limit; halfway in
  throttle is halfway in RPM [help: antilag_cyclic_idle][img: cyclicidlelimit.jpg]. So the RPM limit table must be
  set up, or cyclic idle does not work correctly [help: antilag_cyclic_idle].
- **The range is on the other side than for other limits.** `Start Cut` applies at the `Cyclic Idle Limit` and
  `End Cut` at limit **plus** `Limit Range` [help: antilag_cyclic_idle]. All other limiters work below their
  limit.
- Fixed backstop: 100% fuel cut when RPM is more than 500 above the cyclic limit [help: antilag_cyclic_idle].
- `Low` and `High` must both be larger than the throttle position at cyclic idle. Throttle held at 20%: for example
  22% and 26% [help: antilag_cyclic_idle].
- The page contradicts itself on the gap: "normally 3 to 5%" in the notes, "approximately 5-10% higher" in the
  setting. It also calls the function a fuel cut, but describes `Start Cut` and `End Cut` as ignition cut
  [help: antilag_cyclic_idle]. Check `% Fuel Cut` and `% Ignition Cut` in a log.
- Except in `Always ON`, cyclic idle needs the arming input. For cyclic idle without anti-lag: zero the anti-lag
  tables and set the enable values very high [help: antilag_cyclic_idle].

## 10. Air bleed: ISC override, solenoid and e-throttle

- `ISC Override` = `ON`: during anti-lag the actuator follows `AL ISC Override Table`, during cyclic idle the
  `Cyclic ISC Override Table`. The override ignores the idle `Min Clamp` and `Max Clamp`
  [help: antilag_settings, idle_correction_settings]. The tables are visible only with `ISC Override` = `ON` and an
  idle control mode other than `Off` [help: antilag_settings].
- A standard idle valve usually does not flow enough for anti-lag [help: antilag_settings].
- **E-throttle:** while anti-lag or cyclic idle is active with `ISC Override` on, the throttle follows **only** the
  override table [help: antilag_with_electronic_throt]. The normal target table has no effect. So the override
  table must cover the full pedal range up to 100%, or the driver loses throttle.
- Vendor table on `APS (Main)`: 25.0% at 0% pedal, then straight up to 100% at 100% (32.5 at 10%, 62.5 at 50%)
  [img: airbleed_example.png]. The text gives 20 to 25% throttle at 0% pedal [help: antilag_with_electronic_throt].
- Consequence for the other tables: with 25% throttle at closed pedal, the anti-lag tables on `TPS (Main)` are read
  at the 25% row, not at 0%. The row that matters is the one at the bleed position [assumed].
- Firmware bugs: G4X before 6.22.13 could set the throttle to 0%; before 6.21.12 the target dipped when the
  override started [help: ecu_firmware_version_information].

## 11. Four setups from the help

All from [help: antilag_setup_examples]. RPM 3000 and TP 60% are the vendor's example values.

| | Group N, throttle always open | RPM/TP activated | Switch activated | With cool down |
| --- | --- | --- | --- | --- |
| Arming | `Always ON` | DI | DI | DI |
| `Cyclic Idle Mode` | `Always ON` | `OFF` | `OFF` | `Cool Down` |
| `AL Enable RPM` | 3000 | 3000 | 500 | 3000 |
| `AL Enable TP` | 60% | 60% | 0 | 60% |
| Anti-lag solenoid | No (throttle stop at 15 to 25%) | Yes | Yes | Yes |
| Ends by | Timeout | Timeout or switch | Switch only | Timeout, then cool down |

- Cool down: after anti-lag ends, the solenoid stays on and cyclic idle holds the RPM for `Cool Down Timeout`
  [help: antilag_setup_examples].
- Switch activated: anti-lag runs from the moment the switch is on [help: antilag_setup_examples]. `TPS Hysteresis`
  is added to `AL Enable TPS` on entry [help: antilag_settings], so with 0% and a hysteresis above the closed
  throttle reading it waits for throttle [assumed]: set the hysteresis to 0 for this setup. 500 RPM keeps it off
  during cranking [help: antilag_setup_examples].

## 12. What launch and anti-lag switch off elsewhere

| Function | Effect |
| --- | --- |
| Closed loop lambda | Off with `Lockout: Anti-Lag` (anti-lag or cyclic idle active), `Lockout: Launch Control` (launch armed), `Engine Cut` (any cut) [help: cll_runtimes] |
| Overrun fuel cut | Off while anti-lag status is `Armed:AL Active` [help: overrun_fuel_cut_settings], since G4X 6.17.8 [help: ecu_firmware_version_information] |
| Knock control | Off with `Lockout - Launch Control`: launch armed and its limit active [help: knock_control_runtimes]. No anti-lag lockout is listed there |
| Idle ignition control | Inactive during the anti-lag or cyclic idle override [help: isc_runtimes] |
| Nitrous stages | Off during any cut if `Disable During Limiting` is on [help: nitrouscontrol] |

- Knock control is not listed as locked out by anti-lag. Exhaust noise and burning in the exhaust during anti-lag
  can look like knock and pull timing after it [assumed]. Check knock level against `Anti-Lag Status`.

## 13. Runtime values to log

| Runtime | States or unit |
| --- | --- |
| `Launch Control Status` | `Off`, `Inactive`, `Active` [help: launch_control_runtimes] |
| `Launch Limit` (status) | `Inactive`, `Active`, `Off`, `Cut Decay Time` [help: limit_runtimes] |
| `Launch Limit` [RPM] | The limit in force; 0 when launch is off or the input is not active [help: launch_control_runtimes] |
| `Launch Ignition Trim`, `Launch Fuel Trim` | Degrees, % |
| `Anti-Lag Status` | See below |
| `AL Cyclic Limit` | RPM the cyclic idle limits to now [help: antilagruntimes] |
| `AL Active Ignition Table`, `AL Active Ignition Cut Table`, `AL Active Fuel Table` | `OFF`, `Table 1`, `Table 2` [help: antilagruntimes] |
| `Anti-Lag Ignition Trim`, `Anti-lag Fuel Trim` | Degrees (negative = retard by, not to), % |
| `Anti-lag Cut`, `Cyclic Idle Limit` | Limit statuses |
| `% Fuel Cut`, `% Ignition Cut`, `Ignition Angle`, `TPS (Main)`, `APS (Main)`, Engine Speed, MAP, `Driven Wheel Speed` | Needed for every judgement |

The `Anti-Lag Status` states are [help: antilagruntimes]: `OFF` (disarmed), `Armed:AL Active`, `OFF: RPM < 500`,
`Sys Armed: Cyclic OFF`, `Armed: Cyclic Active`, `Cyclic Cooldown Active`, `Dis-armed: Cyclic Active`.

In a log export the names are as in this table [web: sample-pc-log-csv]; the help pages spell some
of them differently (`Anti-lag Ign Trim`, `Launch Ign Trim`, `Anti-Lag Cyclic Limit`). In that sample `Launch Control Status` reads 0 while
`Launch Limit` reads 2, both probably `Off`: the two numberings differ [assumed: from one log].

## 14. Changes by firmware version

| Version | Change [help: ecu_firmware_version_information] |
| --- | --- |
| G4X 6.17.8 | `TPS Activation` in launch; `Launch Limit` RPM runtime; overrun fuel cut off during anti-lag |
| G4X 6.20.33 | Closed loop lambda lockout for launch and anti-lag improved |
| G4X 6.21.12 | Fixed the dip in e-throttle target when entering anti-lag or cyclic override |
| G4X 6.22.13 | Fixed anti-lag setting the throttle to 0% |
| G4X 6.24.370, G5 7.1.370 | Anti-lag fuel cut; cyclic limit of 0 RPM means no limit |

## 15. Flaws to look for

- Launch retard or fuel trim present but `Limit Mode` off: boost builds with no RPM limit (section 2).
- Launch comes back during upshifts: `Arming Time` shorter than the clutch time and `Disarming Speed` too high, or
  no driven wheel speed (section 1).
- `Latched Launch RPM` with the default 200 RPM range: the car slows when the button is pressed (section 4).
- 3D launch table calculated from today's RPM/kph gear ratio with the formula of the help (section 3).
- Launch or anti-lag trim typed with a positive sign: that is advance (sections 5 and 8).
- `Degrees Absolute` chosen with values written for `Degrees`: -30 means 30 ATDC, whatever the base timing.
- Anti-lag retard, fuel or cut above 0 at half to full throttle: power loss on throttle while the status is
  `Armed:AL Active` (section 6).
- Anti-lag that "does not switch off": RPM stays above `AL Enable RPM` (section 6).
- `AL Enable TPS` + `TPS Hysteresis` at 100% or more: anti-lag never starts.
- E-throttle override table that is flat at the bleed value: the pedal does nothing in anti-lag (section 10).
- `Cyclic Idle Low` below the held throttle position: idle limit is not applied in full (section 9).
- Cyclic idle used without a normal RPM limit (section 9).
- `Cyclic Idle Limit` judged as a normal limiter: its cut starts at the limit, not below (section 9).

## 16. Not documented

| Open point | What would settle it |
| --- | --- |
| How launch, anti-lag and RPM limit cuts combine | Log with both active |
| Order of anti-lag trim, launch trim and limit trim when all are active; only launch against limit is given | Log all ignition trims and `Ignition Angle` |
| Whether the launch fuel and ignition tables also fade in table mode | Log the exit of a launch |
| Which edge latches the RPM in latched mode | Log `Launch Limit` [RPM] with the button input |
| Cylinder sharing between the anti-lag ignition cut and fuel cut | Scope the outputs |
| What anti-lag does when TPS is in fault | Bench test; the function sees the TPS `Error Value` [assumed] |
