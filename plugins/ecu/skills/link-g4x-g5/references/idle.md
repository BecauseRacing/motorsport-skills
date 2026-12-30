# Link G4X and G5: idle speed control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Modes and what each one uses
- 2. How the actuator position is built
- 3. Lockouts: when idle control is off
- 4. Offsets and idle ups
- 5. Clamps
- 6. Closed loop
- 7. Idle ignition control
- 8. Actuator: 2 wire solenoid
- 9. Actuator: 3 wire solenoid
- 10. Actuator: stepper
- 11. Actuator: E-Throttle
- 12. What overrides or bypasses idle control
- 13. Idle load fuel trims
- 14. Setup order from the help
- 15. Runtime values to log
- 16. Status texts
- 17. Reading a log
- 18. Flaws to look for
- 19. Firmware changes
- 20. Not documented

Throttle hardware and faults: [ethrottle.md](ethrottle.md). Anti-lag and cyclic idle: [motorsport.md](motorsport.md).
AC clutch logic: [chassis.md](chassis.md). Output pins and drivers: [outputs.md](outputs.md).
Fuel at start: [fuel-start-transient.md](fuel-start-transient.md).

## 1. Modes and what each one uses

The help calls the function Idle Speed Control (ISC). The mode setting is `Idle Speed Mode`, with `Open Loop` and
`Closed Loop` named in the setup guides [help: open_loop_isc_control, closed_loop_1_isc_control]. One page calls it
`Idle Speed Control Mode` [help: antilag_settings].

| Function | Position from | Uses `Idle Target RPM` table | Uses idle ups | Integral |
| --- | --- | --- | --- | --- |
| Open loop | `Idle Base Position Table` + offset | no | no | no |
| Closed loop | the same, plus the closed loop correction | yes | yes | yes |
| Idle ignition control | adds timing control to either mode | yes | only in closed loop mode | no (P and D only) |

[help: idlespeedcontrol, open_loop_isc_control, closed_loop_1_isc_control, idle_correction_settings, idle_ignition_control]

- In open loop the target RPM table has no effect on the actuator. It is visible only when idle ignition control is in
  use [help: open_loop_isc_control]. A target table in an open loop tune does not mean the idle speed is regulated.
- The table is named three ways in the help: `Idle Target RPM Table`, `Idle Target RPM Position Table`,
  `Idle RPM Table` [help: idlespeedcontrol, closed_loop_1_isc_control].
- Idle ignition can run with no idle actuator. That case has its own startup lockout and uses `Ignition Idle Target`
  during the start since G4X 6.16.15 [help: ecu_firmware_version_information].

## 2. How the actuator position is built

1. `Idle Base Position Table`: percent open, 0 to 100%. Created with one axis, `ECT`; a second axis can be added with
   right click, `Axis Setup`, or the `X` key [help: open_loop_isc_control].
2. Plus the offset that applies (section 4).
3. In closed loop, plus the closed loop correction, which is added after the offsets [help: closed_loop_1_isc_control].
4. Limited to `Min Clamp` and `Max Clamp`. Table cells may lie outside the clamps, but the actuator does not follow them
   [help: open_loop_isc_control].

- `Idle Base Position` shows the table value before any trim (AC, startup, fan, closed loop).
  `Idle Position` shows the final position in percent of the full range [help: isc_runtimes]; the overview page says it
  can be duty, steps or E-Throttle percent [help: idlespeedcontrol].
- So `Idle Position` minus `Idle Base Position` is the sum of offset and closed loop correction, unless a clamp or an
  override acts [assumed: follows from the two definitions].

## 3. Lockouts: when idle control is off

If **any** condition is true, idle speed control is disabled [help: idle_lockouts]. Idle ignition uses the same
lockouts [help: idle_ignition_control].

| Lockout | Compared value | Off when | Notes |
| --- | --- | --- | --- |
| `Speed Lockout` | source set by `Speed Lockout Source`: `OFF`, `Driven Wheel Speed`, `Driving Wheel Speed`, `In Driving Gear`, `GPS Speed` | speed > value | `Driven Wheel Speed` is the **unpowered** wheels [help: speed_sources]. `In Driving Gear` locks out while that status is active, no speed needed |
| `APS/TPS Lockout` | `APS (Main)` if `Actuator Type` is Ethrottle, else `TPS (Main)` | position > value | |
| `RPM Lockout` | engine speed | see below | meaning depends on the mode |
| `MAP Lockout` | MAP | MAP > value | meant for cars without a proper TPS |

[help: idle_lockouts]

**`RPM Lockout` changes meaning with the mode** [help: idle_lockouts].

- Closed loop, or any mode with idle ignition on: limit = RPM target **plus** the setting.
- Open loop without idle ignition: the setting **is** the limit in RPM.
- So 300 in a pure open loop tune locks idle control out above 300 rpm, and 1500 carried over into closed loop
  puts the limit at target + 1500 rpm. Check this first after any mode change.
- `In Driving Gear` is `Yes` in R, D, H, L and 1 to 8 with neither the clutch switch nor the Neutral/Park switch active.
  It is `No` for gear 0, N, P, unknown (`-`), or if either switch is active [help: chassis_and_body_runtimes].
- No lockout has a documented hysteresis or delay [help: idle_lockouts].

What the actuator does during a lockout:

- E-Throttle: the position follows the E-Throttle target (pedal), and may pass the clamps [help: idle_correction_settings].
- Solenoid or stepper: not stated. The text activates the dashpot on re-entry [help: idle_correction_settings]; its diagram
  shows the full `Dashpot Offset` from the moment the lockout occurs [img: hmfile_hash_afb2f1f1.png]. If the diagram is
  right, the valve waits at base plus dashpot offset [assumed: confirm with `Idle Position` in a lift-off log].

## 4. Offsets and idle ups

- **Offset**: percent added to the base position, in open and closed loop. **Idle up**: RPM added to the target, used
  in closed loop only [help: idle_correction_settings].
- **They do not add up.** Of all active offsets only the largest is applied, and of all active idle ups only the
  largest [help: idle_correction_settings]. Fan 3% with AC 5% gives 5%, not 8%. The clamp rule in the open loop guide sums
  them instead [help: open_loop_isc_control] (section 5); the explicit note is the better evidence [assumed].
- One stated exception: `Engine Fan Initial Offset` comes on top of `Engine Fan Offset`
  [help: idle_correction_settings] [img: hmfile_hash_9bde8c2c.png].

| Load | Settings | Active while |
| --- | --- | --- |
| Start | `Startup Offset Table`, `Startup Hold Time` (s), `Startup decay time` | start, then hold, then a linear decay to 0 |
| Engine fan | `Engine Fan Offset`, `Engine Fan Initial Offset`, `Initial Engine Fan Time` (s), `Engine Fan Idle Up` | an engine fan is on |
| Power steering | `Power Steer Offset`, `Power Steer Idle Up` | `Power Steer Switch` active |
| Gear | `Gear/Drive Offset Type` (single value or 3D table), `Gear/Drive Offset`, `Gear/Drive Idle Up` (always a single value) | `In Driving Gear` = `Yes` |
| Dashpot | `Dashpot Offset`, `Dashpot Hold Time` (s), `Dashpot Decay Time` | re-entry after a lockout |
| General purpose | `GP Idle Source`, `GP Idle Offset`, `GP Idle Up` | the chosen DI is active |
| Air conditioning | `AC Offset Table`, `AC Idle Up` | **AC request**, not the clutch output |

[help: idle_correction_settings]

- Start timing: the text starts the hold time when the ECU first sees engine speed [help: idle_correction_settings]. The
  diagram holds the full offset below 400 RPM and starts `Startup Hold Time` above 400 RPM
  [img: hmfile_hash_c0523f1e.png]. The diagram means a long crank does not use up the hold time.
- AC: the offset starts at the request so that air is there before the clutch. `Clutch Delay` in AC control is the time
  between request and clutch, and also applies to release [help: idle_correction_settings, ac_control]. With
  `Clutch Delay` at 0 the lead is lost [assumed].
- An AC request below 400 RPM, or in `Full` mode outside the pressure or evaporator temperature limits, does not engage the
  clutch [help: ac_control]. The idle offset looks only at the request [help: idle_correction_settings], so extra air
  without load is possible [assumed].
- Gear/Drive used the Neutral switch before G4X 6.26.11 / G5 7.3.11 and `In Driving Gear` since then
  [help: ecu_firmware_version_information]. A tune moved over that version needs gear detection or a Neutral/Park input,
  or the offset never becomes active or never leaves [assumed].
- Since G4X 6.30.2 / G5 7.7.2, Neutral/Park follows the `Gear` value when `Neutral/Park Source` is `OFF`
  [help: ecu_firmware_version_information].
- The 3D gear offset is meant for automatics: with wheel speed on one axis it follows converter load from standstill to
  rolling [help: idle_correction_settings].

## 5. Clamps

- `Min Clamp` and `Max Clamp`: the percent range idle control may command [help: idle_correction_settings].
- They do not limit the anti-lag ISC override, nor an E-Throttle moved by the pedal while idle is locked out
  [help: idle_correction_settings].
- `Min Clamp` accepts values up to 100 since PCLink 6.18.20 [help: pclink_version_information].

| Actuator | `Min Clamp` in the guide | `Max Clamp` in the guide |
| --- | --- | --- |
| Stepper | lowest table value **minus** the sum of all idle up adjustments | highest table value |
| Solenoid | lowest table value | highest table value **plus** the sum of all idle up adjustments |
| E-Throttle | lowest table value | highest table value; elsewhere 10% or less |

[help: open_loop_isc_control, idle_actuator_type]

- The rule conflicts with the rest of the help in two ways. It sums the adjustments although only the largest is applied
  [help: idle_correction_settings], and for the stepper and E-Throttle it leaves no room above the table, so an
  offset on the highest cell is clamped away [assumed: from the definition of the clamp]. Prefer: `Max Clamp` at or
  above the highest cell plus the largest simultaneous offset, plus room for closed loop.
- E-Throttle idle upper limit in the settings: raised to 20% in PCLink 6.20.37, then to 35% in
  G4X 6.22.8 [help: pclink_version_information, ecu_firmware_version_information].

## 6. Closed loop

- It compares engine speed with the target and corrects continuously, but only with all lockouts clear
  [help: closed_loop_1_isc_control].
- `Deadband`: the **total** RPM width around the target; half on each side. 100 means +/-50 rpm
  [help: closed_loop_1_isc_control]. Inside it the status is `RPM Target` [help: isc_runtimes].
- `Integral Gain`: the only documented closed loop gain for the actuator. The guide starts at 1
  [help: closed_loop_1_isc_control]. There is no documented proportional or derivative gain for air; fast correction
  is the job of idle ignition.
- `Idle Target Error` = engine speed **minus** target [help: isc_runtimes]. Positive means too fast. This is the
  opposite sign to `Boost Target Error` ([boost.md](boost.md)).
- The integral terms are visible in PCLink's `PID Setup` view: choose Idle Speed Control (closed loop only) or Idle
  Ignition Control. It shows `Max Integral`, `Min Integral`, `Feed Forward`, `Proportional`, `Integral`, `Derivative`
  [help: pid_setup].
- Learning the base table is manual: read `Idle Position` when the speed is stable and type it into the base cell
  [help: closed_loop_1_isc_control]. The help describes no automatic or stored learning.

## 7. Idle ignition control

| Setting | Meaning |
| --- | --- |
| `Ignition Control` | ON or OFF |
| `Target Mode` | `Ignition Idle Target` as a single value or a 2D table |
| `Ignition Idle Target` | the angle the control starts from |
| `Ignition Max Clamp`, `Ignition Min Clamp` | highest and lowest angle allowed |
| `Proportional Gain` | on the difference between actual and target |
| `Derivative Gain` | on the change of that difference |

[help: idle_ignition_control]

- When active it **replaces** the calculated ignition angle: `Idle Ignition Angle`, in degrees BTDC, overwrites the
  ignition table result [help: ignition_runtimes]. Changing the ignition table in the idle cells then does nothing.
  Cylinder and knock trims still add on top [help: ignition], other trims do not ([ignition.md](ignition.md) section 2).
- No integral, so a steady error stays: the timing sits off its target value until the air is corrected
  [assumed: from the P and D structure].
- The 2D target table came with G4X 6.24.370 / G5 7.1.370, with a selectable axis
  [help: ecu_firmware_version_information].
- Reserve: `Ignition Idle Target` must lie well below the angle of best torque, and between the clamps, or advance
  cannot add torque [assumed]. The help gives no starting values.
- Neighbouring ignition cells at low RPM and load should be similar: large steps between them can make closed loop idle
  hunt [help: closed_loop_1_isc_control]. This matters while idle ignition is off or locked out [assumed].

## 8. Actuator: 2 wire solenoid

- Needs switched power and one output. Settings: `Output`, `PWM Frequency` (vendor's typical value 200Hz),
  `Voltage Compensation` [help: idle_actuator_type].
- `Voltage Compensation` corrects the duty for battery voltage away from 14V, still inside the clamps
  [help: idle_actuator_type]. The on/off setting came with G4X 6.18.8 [help: ecu_firmware_version_information].
  With it on, output duty and `Idle Position` differ away from 14V [assumed].
- Wiring: Auxiliary 1 to 10, or an ignition or injection channel with an external flywheel diode. A spring closes the
  valve. Some Nissan valves have constant battery feed, which must be changed to switched power
  [help: two_terminal_isc_solenoid].
- Since G4X 6.16.27 idle solenoids are off with the engine off [help: ecu_firmware_version_information].

## 9. Actuator: 3 wire solenoid

- One power feed and a **pair** of outputs, one opening and one closing. Settings: `Output` (the pair),
  `PWM Frequency` (typical 200Hz). No voltage compensation is listed [help: idle_actuator_type].

| ECU | Pairs |
| --- | --- |
| All G4X, GT86/BRZ plug-in, G5 Voodoo Pro, G5 Core plug-ins | Aux 1/2, Aux 3/4 |
| G5 Voodoo Neo 4 and Neo 6 | Aux 1/2, ADIO 1/2 |
| G5 Voodoo Pro V2 | ADIO 1/2, ADIO 3/4 |

[help: auxiliary_outputs]

- Wire the **closing** coil to the first output and the opening coil to the second, and set the `Active State` of the
  first to `High`. If wired the other way, change that active state. Each coil should measure more than 10 ohms to the
  common [help: three_terminal_isc_solenoid].
- One third-party CSV names Aux 1 `ISC Solenoid Open` and Aux 2 `ISC Solenoid Close`, the reverse of the wiring page's order.
  At `Idle Position` 57.57% they showed 57.6% and 42.4%, so the two duties add up to 100%. At 0 rpm both showed 100%
  [web: sample-pc-log-csv]. Check the direction on the engine, not by the pin name.
- Since G4X 6.18.8 both pins float with the engine off, whatever the active state [help: ecu_firmware_version_information].

## 10. Actuator: stepper

| ECU | 6 wire (unipolar) | 4 wire (bipolar) |
| --- | --- | --- |
| G4X Atom, Monsoon | no | no |
| G4X Storm, Xtreme, Fury, G4X plug-ins, G5 Voodoo Pro, GT86/BRZ plug-in | Aux 5, 6, 7, 8 | Aux 5, 6, 7, 8 |
| G5 Voodoo Neo 4 | Aux 7, 8, 9, 10 | no |
| G5 Voodoo Neo 6 | Inj 9, 10, 11, 12 | no |
| G5 Voodoo Pro V2 | ADIO 5, 6, 7, 8 | ADIO 5, 6, 7, 8 |
| G5 Core plug-ins | Aux 5, 6, 7, 8 | Aux 5, 6, 7, 8 in specific plug-ins |

[help: idle_actuator_type]

| Setting | Notes |
| --- | --- |
| `Stepper Motor Type` | the reverse types swap which direction is open |
| `Stepper Motor Steps` | full travel in steps; defines what a percent means |
| `Stepper Reset` | `Key-On`, `Key-Off` (needs ECU Hold Power), `Key-On Fuel Lockout` |
| `Stepper Hold Duty Cycle` | duty when standing still, typical 20 to 30% |

[help: idle_actuator_type]

- `Key-On Fuel Lockout` holds fuel and ignition until the stepper is in position. Pre-crank fuel is still injected
  [help: idle_actuator_type]. Key-on resets lengthen cranking; key-off reset with hold power avoids that
  [help: four_terminal_isc_stepper_moto]. A key-on reset can also over-rev at start [help: power_supplies].
- The stepper has no position feedback. `Idle Position` is the assumed position, so lost steps do not show in it
  [help: closed_loop_stepper_control]. Bottoming out during a reset loses the position; the help advises low base numbers
  (about 50) at first, and says a few key cycles may be needed [help: closed_loop_1_isc_control].
- Key-off homing starts once the engine has stopped, since G4X 6.16.27 [help: ecu_firmware_version_information].
- ECU Hold Power for this: the `Ignition Switch` input must be set, and an output (on G5 also `Internal`) assigned
  [help: ecu_hold_power, power_supplies].
- A 6 wire motor's supply must come from the same source as the ECU supply. Otherwise it feeds back through the outputs
  and keeps the ECU powered after key off [help: idle_actuator_type].
- Wrong direction: change the type, or swap the wires of **one** output pair, not both
  [help: idle_actuator_type, four_terminal_isc_stepper_moto].
- First pair to one coil, second pair to the other coil. Windings below 20 ohms are not recommended
  [help: four_terminal_isc_stepper_moto]. GM LS stepper connector order: Aux 5, 6, 7, 8 [img: hmfile_hash_9c547f29.png].
- `CL Stepper Control` in the auxiliary outputs is for motors with position feedback, such as rotary oil pumps. It must
  not be used for idle [help: closed_loop_stepper_control].

## 11. Actuator: E-Throttle

- The throttle is held slightly open. The ECU blends idle position with pedal target, so the plate reacts to the pedal
  at once and moves over to the target table a short way past the idle position [help: idle_actuator_type].
- **`E-Throttle 1 Target` at idle.** Help: it keeps showing table plus trims while the throttle goes to the idle position
  [help: ethrottle_runtimes]. Observed in ECU Log 2024-02-8 (Voodoo Pro, 7.2.5), pedal at 0.1%: target and plate hold
  21.0%, then fall together by 2.5%/s [web: sample-ecu-log-llg5], like a startup offset and its decay [assumed].
  So log target, `TPS (Main)` and `Idle Position` together.
- Put 0% in the target table at 0% APS. Any value above 0 there raises the real idle position
  [help: e-throttle_first_time].
- Vendor starting point: `Max Clamp` 10% or less. Base values and offsets must be far smaller than for a valve, since a
  tiny plate movement changes engine speed a lot [help: idle_actuator_type].
- Sticky plate at idle: the E-Throttle `Deadband` prevents big swings [help: e-throttle_first_time].
- The lockout uses the pedal (`APS (Main)`), not the plate [help: idle_lockouts].
- Idle does not move `E-Throttle 2` when that throttle has its own target tables [help: e-throttle_first_time].

## 12. What overrides or bypasses idle control

| Source | Effect |
| --- | --- |
| Anti-lag or cyclic idle with `ISC Override` ON | `AL ISC Override Table` or `Cyclic ISC Override Table` sets the position and ignores both clamps [help: antilag_settings, antilag_cyclic_idle] |
| Gear shift blip with `Blip Output` = `Idle Controller` | the `Blip Idle Target` table is the position, not a trim; 0 means no blip [help: gear_shift_control_settings, gear_shift_runtimes] |
| Any lockout | section 3 |

- The override tables appear only if `ISC Override` is ON and idle control is not off [help: antilag_settings].
- During an override idle ignition shows `Inactive` [help: isc_runtimes].
- **Cyclic idle is a limiter, not idle control.** It cuts to hold `Cyclic Idle Limit` when surplus air is always
  present, with a 100% fuel cut 500RPM above it [help: antilag_cyclic_idle]. An idle with cuts in the log is cyclic
  idle or a limit, never the ISC integral.
- Overrun fuel cut: its deactivation RPM must stay above idle (the help suggests about 500 RPM above, more when cold)
  [help: overrun_fuel_cut_settings]. A raised target or idle up can move idle into the cut range [assumed].

## 13. Idle load fuel trims

- `Air Con Trim`, `Drive Trim`, `Engine Fan Trim`, `GP Idle Fuel Trim`, `PS Idle Fuel Trim`: milliseconds added to the
  pulse width. They exist **only in the traditional fuel equation mode** [help: idleloadtrims].
- Active when the load is on and idle control is active. With idle control turned off: when the load is on and engine
  speed is below 2000rpm [help: idleloadtrims].
- `Air Con Trim` acts on the **clutch**, while the air offset acts on the **request**
  [help: idleloadtrims, idle_correction_settings]. Runtimes: `AC Fuel Trim`, `Drive Fuel Trim`, `Engine Fan Trim`,
  `GP Idle Fuel Trim`, `PS Idle Fuel Trim` [help: idle_fuel_runtimes].

## 14. Setup order from the help

Open loop first, always [help: open_loop_isc_control, closed_loop_1_isc_control]

1. Tune warm-up enrichment. Check that the actuator moves engine speed at least 300 RPM to each side of the wanted idle
   at every temperature. Rising numbers must raise engine speed.
2. `Idle Speed Mode` = `Open Loop`, all offsets 0, clamps suited to the actuator.
3. Start cold; fill each base cell while the engine warms up; extend to the cells outside the range reached.
4. Warm: switch on each load alone and set its offset. Then hold and decay times, clamps, lockouts.
5. `Closed Loop`: idle ups 0, `Integral Gain` 1, fill the target table, start cold again.
6. At each temperature let the RPM settle, read `Idle Position`, type it into the base table.
7. Tune `Integral Gain` with free revs: judge the return to idle.

## 15. Runtime values to log

| Name | Meaning |
| --- | --- |
| `Idle Status` | section 16 |
| `Idle Position` | final position, % of range |
| `Idle Base Position` | base table value before trims |
| `Idle Target` | target RPM; updated only in closed loop or with idle ignition |
| `Idle Target Error` | engine speed minus target; same condition |
| `Ignition Idle Status` | section 16 |
| `Idle Ignition Angle` | requested angle, degrees BTDC |

[help: isc_runtimes, ignition_runtimes]

- Add engine speed, `TPS (Main)` or `APS (Main)`, MAP, ECT, battery voltage, `In Driving Gear`, AC request, fan and power
  steering status, the output duty, `% Ignition Cut` and `% Fuel Cut`.
- Other spellings: the display config lists `Idle Ign Angle`, `Idle Ign Status`, `Idle Base Position RTV`, and an
  `ISC CL Trim` that no help page explains [pclink: DefaultParameterConfig.rtcr]. Match by meaning in a CSV.
- PCLink shows the values under the `Aux Functions` tab of the runtime window (R or F12)
  [help: closed_loop_1_isc_control].

## 16. Status texts

`Idle Status` [help: isc_runtimes, idlespeedcontrol]

| Text | Meaning | Idle regulated? |
| --- | --- | --- |
| `OFF` | not set up or turned off | no |
| `OFF: RPM = 0` | on, engine not running | no |
| `Startup` / `Startup Decay` | start position / start offset decaying | position set, not regulated [assumed] |
| `Open Loop Mode` | open loop running | position only |
| `Dashpot Hold Time` / `Dashpot Decay Time` | full dashpot offset / decaying | entering |
| `Hold - Throttle Open` | pedal or throttle above the lockout | no |
| `RPM Lockout` | above the RPM lockout | no |
| `Hold - Speed` | speed lockout | no |
| `Hold - MAP` | MAP lockout | no |
| `Active` | closed loop correcting | yes |
| `RPM Target` | closed loop, inside the deadband | yes |
| `ISC Override` | anti-lag or cyclic idle sets the position | no |

- The older list on the overview page has `Crank % DC` for the start and `Hold - RPM Lockout` [help: idlespeedcontrol].
- `Ignition Idle Status`: `OFF`, `Inactive` (lockout or override), `Active`, `Min Ignition`, `Max Ignition` (at a clamp),
  `Hold - Throttle Open`, `RPM Lockout`, `Hold - Speed`, `Hold - MAP` [help: isc_runtimes].
- CSV exports hold numbers, not texts, and the help does not number the texts. One third-party log shows `Idle Status` 18 at
  0 rpm and 0 with the engine turning (a few rows cross over), to 1766 rpm [web: sample-pc-log-csv]. The meaning is
  unknown; 18 = `OFF: RPM = 0` is only a guess [assumed]. Do not read 0 as `OFF`.

## 17. Reading a log

- Steady idle, wrong speed, status `Active`: the integral is still working or `Idle Position` stands at a clamp.
- `RPM Lockout` with idle too high: the ECU will not pull the speed down, because it is locked out. Raise `RPM Lockout`
  or find the extra air [assumed].
- Idle too high with `Idle Position` at `Min Clamp`: air leak, throttle stop, or a clamp too high. Too low at
  `Max Clamp`: not enough valve flow or clamp too low [assumed].
- Speed dips on load: compare the time of the load status with the step in `Idle Position`.
- `Idle Position` steps but engine speed does not follow: wiring, direction, stuck valve, lost stepper position.
- Hunting: if `Idle Position` leads the RPM swing, lower `Integral Gain`; if `Idle Ignition Angle` swings between its
  clamps, lower the ignition gains; if both stand still, look at fuel and closed loop lambda [assumed].

## 18. Flaws to look for

- `RPM Lockout` not converted after a change between open loop and closed loop or idle ignition (section 3).
- Offsets tuned one by one and expected to add: two loads together get only the largest (section 4).
- Idle ups entered in an open loop tune: they do nothing.
- `Max Clamp` at the highest base cell: cold start offset and load offsets have no effect at that cell.
- E-Throttle idle with a target table above 0% at 0% APS.
- E-Throttle idle with solenoid-size numbers (30 to 60%) or `Max Clamp` far above 10%.
- `APS/TPS Lockout` below the noise or closed-throttle reading: status flickers to `Hold - Throttle Open`, and the
  dashpot restarts each time [assumed].
- `Speed Lockout Source` = `In Driving Gear` without gear detection: the status stays `No` and never locks out.
- Stepper with `Key-Off` reset but no ECU Hold Power, or on Atom or Monsoon, or 4 wire on a Voodoo Neo.
- Ignition table edited to change idle while idle ignition is active.
- Idle ignition with target at `Ignition Max Clamp`: timing can only be taken away.
- Fuel idle trims expected in the modelled fuel equation (section 13).

## 19. Firmware changes

| Version | Change |
| --- | --- |
| G4X 6.16.15 | smoother transitions: idle ignition to table, E-Throttle idle to target |
| G4X 6.17.8 | `Idle Base Position` runtime added; idle ignition angle glitch on re-entry fixed |
| G4X 6.18.8 | voltage compensation on/off; 3 wire pins float with engine off; fix when leaving E-Throttle idle mode |
| G4X 6.20.33 | AC offset and idle up activation improved |
| G4X 6.22.8 | E-Throttle idle limit 35%; idle ignition obeys the RPM lockout during startup |
| G4X 6.24.370 / G5 7.1.370 | 2D idle ignition target table |
| G4X 6.26.11 / G5 7.3.11 | Gear/Drive offset and idle up use `In Driving Gear` |
| G4X 6.27.6 / G5 7.4.6 | voltage compensation no longer applies `Min Clamp` with the engine off |

[help: ecu_firmware_version_information]

## 20. Not documented

- Units and scaling of `Integral Gain` and of the idle ignition gains. Test: a step in target with one gain, logged.
- Limits of the integral and whether it is held, reset or kept through a lockout. Test: log `Integral` in `PID Setup`
  over a lift-off.
- Valve position during a lockout for solenoid and stepper (section 3).
- Whether startup and dashpot offsets take part in the "largest offset" rule. Test: load on during startup decay.
- Defaults and ranges of nearly all idle settings.
- Which wins if the anti-lag override and a gear shift blip are active together.
- An idle actuator fault: the fault code list has none by name [help: ecu_fault_codes].
