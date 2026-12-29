# Link G4X and G5: control logic, who decides and in which order

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How to answer "why did it do that"
- 2. From key-on to a running engine
- 3. Speeds at which the ECU changes behaviour
- 4. Sensors to injection
- 5. Lambda and its trims
- 6. Sensors to spark
- 7. Cuts, limits and kills
- 8. Throttle, idle air and boost
- 9. Torque, traction, shifts and motorsport functions
- 10. What locks out what
- 11. When a sensor fails
- 12. Units, references and signs
- 13. Tables: lookup, selection, combination
- 14. Live, stored, and which side wins at connect
- 15. Firmware updates and safe mode
- 16. Model and generation differences that change behaviour
- 17. Order and precedence the help does not give

This file is the map of the others: one line per rule, with the file and section that hold the detail, the citation
and the exceptions. A rule without a pointer is a conclusion drawn here. Where a rule decides a tuning change, read
the section it points to first. From a symptom to its cause: [log-diagnosis.md](log-diagnosis.md).

## 1. How to answer "why did it do that"

Work from what was commanded to who commanded it.

1. **Is the data valid?** `Trig1 Err Counter` steps, `Engine Speed` zeros, `Lambda 1 Status`, `Batt Voltage`,
   `Ignition Power`, time cuts at `Record Resume` markers ([logging.md](logging.md) section 6).
2. **Was the engine cut?** `Engine Kill`, `% Fuel Cut`, `% Ignition Cut`. Then find the source: section 7.
3. **Which phase was it in?** Cranking, hold, decay, warm-up, overrun: sections 2 and 3.
4. **Which function had the output?** The status tells, not the table. Use the list below.
5. **Which table was active, and at which cell?** Status of table 1 and 2, both axis channels, section 13.
6. **Which trims were on top?** Log every trim that is switched on. Rebuild the number with the arithmetic of
   sections 4 and 6. A remainder is a contribution that was not logged.
7. **Is it documented at all?** Section 17 lists the open points. Say so, and name the test, instead of filling the
   gap from another ECU.

| Output | Status that names the owner | Details |
| --- | --- | --- |
| Fuel table in use | `Fuel Table 1`, `Fuel Table 2` status | [fuel.md](fuel.md) section 6 |
| Mixture trim | `CL Lambda Status 1` to `4` | [lambda.md](lambda.md) section 8 |
| Spark | `Ignition Idle Status`, `Launch Control Status`, `Anti-Lag Status`, `Max Ignition` | [ignition.md](ignition.md) sections 1, 2 and 10 |
| Knock retard | `Knock System Status` | [knock.md](knock.md) section 7 |
| Idle actuator | `Idle Status` | [idle.md](idle.md) section 16 |
| Throttle plate | `E-Throttle 1 Active Table`, `Idle Status`, `Gear Shift Throttle Target` | [ethrottle.md](ethrottle.md) sections 4 and 20 |
| Boost duty | `Boost Status`, `Active Boost Table` | [boost.md](boost.md) sections 17 and 18 |
| Any cut | the limit statuses, `Limits Flags Word` | [protection.md](protection.md) sections 11 and 12 |
| Shift | `Gear Shift Status` | [gearshift.md](gearshift.md) section 14 |
| Torque reduction | `Torque Management Status`, `Traction Status` | [torque.md](torque.md) section 11 |
| Cams | `Sys Status` and `Signal` of each cam | [vvt.md](vvt.md) section 12 |

A CSV export writes these states as numbers. Most numberings are inferred from logs, and they differ by
function: 0 is `Off` for launch control and `Inactive` for a limit. See [log-channels.md](log-channels.md) section
3 before you name a state from a number. The tuner can read the CAN numbering of any status from the
`Test Calculator` in PCLink ([can-stream.md](can-stream.md) section 4); that a CSV uses the same numbers is likely,
not documented.

## 2. From key-on to a running engine

The help has no page on the overall sequence. This order is put together from the function pages; items in one row
have no documented order among themselves.

| Phase | What happens | Detail |
| --- | --- | --- |
| ECU powers up | Un-stored edits of the last session are gone. Test modes of injection, ignition and DI pump are forced off (6.30.2 / 7.7.2 on) | [pclink.md](pclink.md) section 4 |
| | Pump primes for `Prime Time`; `Pre-Crank Prime` injects if `Prime Mode` = `Key On` | [outputs-functions-2.md](outputs-functions-2.md) section 1, [fuel-start-transient.md](fuel-start-transient.md) section 2 |
| | Knock trims go to 0, or come back as last stored, by `Clear Trim Tables` | [knock.md](knock.md) section 12 |
| | Ethanol content is the stored value until `Ethanol Sensor Lockout Time` has passed | [fuel-extra.md](fuel-extra.md) section 2 |
| | Idle stepper resets if set to key-on; can hold fuel and spark with `Key-On Fuel Lockout` | [idle.md](idle.md) section 10 |
| First teeth | `Trigger 1 State` climbs through its steps. Speed can read 0 although teeth arrive | [trigger-2.md](trigger-2.md) section 2 |
| Sync | 360 or 720 degrees, set by `Sync Mode`. Direct spark and sequential injection need 720 | [trigger.md](trigger.md) sections 1 and 5 |
| First turn | `First Crank Prime` on top of crank enrichment | [fuel-start-transient.md](fuel-start-transient.md) section 1 |
| Cranking | `Crank Enrichment`; idle actuator at base plus startup offset | same, [idle.md](idle.md) section 4 |
| Past 400 RPM | `Crank Hold Time`, then `Post-Start Enrichment`: hold, then linear decay **to the warm-up value** | [fuel-start-transient.md](fuel-start-transient.md) sections 1 and 4 |
| Running | Startup lockouts run out: closed loop lambda, knock, VVT, GP RPM limits, ethanol | [lambda.md](lambda.md) section 8, [knock.md](knock.md) section 7, [vvt.md](vvt.md) section 4, [protection.md](protection.md) section 5, [fuel-extra.md](fuel-extra.md) section 2 |
| Warm | `Warm-up Enrichment` reaches 0; closed loop allowed by `ECT Low Lockout` | [lambda.md](lambda.md) section 8 |
| Key off | With `ECU Hold Power`: engine kill, then stepper reset and `Keep Alive Time` | [hardware.md](hardware.md) section 8 |

- A new ECU that was never unlocked does not read engine speed: rule that out before the trigger
  ([pclink.md](pclink.md) section 9).
- On USB power only, outputs are off and voltages read 0 ([pclink.md](pclink.md) section 2).

## 3. Speeds at which the ECU changes behaviour

Fixed values that no setting shows. A step in the log at one of these speeds is a rule, not a table fault.

| RPM | What changes | Detail |
| --- | --- | --- |
| 400 | Crank enrichment ends (plus `Crank Hold Time`) | [fuel-start-transient.md](fuel-start-transient.md) section 3 |
| 400 | Fuel pump `Startup Override Pressure` ends (closed loop pump) | [outputs-functions-2.md](outputs-functions-2.md) section 4 |
| 400 | AC clutch allowed; idle startup hold time starts (by the diagram) | [idle.md](idle.md) section 4 |
| 400 | VVT `Startup Lockout` counts from here; CAN-Lambda module enables | [vvt.md](vvt.md) section 4, [lambda.md](lambda.md) section 3 |
| 500 | Below: closed loop lambda, knock control and anti-lag are off | [lambda.md](lambda.md) section 8, [knock.md](knock.md) section 7, [motorsport.md](motorsport.md) section 6 |
| 1800 | Ceiling after any e-throttle fault with the mode `ON` | [ethrottle.md](ethrottle.md) section 10 |
| 2000 | Idle load fuel trims stay on up to here when idle control is off | [idle.md](idle.md) section 13 |
| cyclic limit + 500 | 100% fuel cut in cyclic idle | [motorsport.md](motorsport.md) section 9 |

## 4. Sensors to injection

`Fuel Equation Mode` decides what a fuel table number **means** ([fuel.md](fuel.md) section 1):

| Step | `Traditional` | `Modelled`, `Modelled - Multi Fuel` |
| --- | --- | --- |
| Table number | Share of `Master Fuel` | Volumetric efficiency |
| Load | Factor, from `Equation Load Source` | Same, gives air mass |
| Air temperature | Factor, only if `Charge Temp Correction` is on | Always, through `Charge Temperature` |
| Lambda target | Divides, only if `Open Loop Lambda Correction` is `ON` | Always divides |
| Fuel pressure | Not in the equation | Through `Fuel System Type` |
| Injector and fuel data | Hidden in `Master Fuel` | Entered; an error is spread over the whole map |

What multiplies and what adds, after that:

1. **Percent trims add to each other, then multiply the base.** Fitted on one log for crank enrichment plus IAT
   trim, not documented ([fuel.md](fuel.md) section 1). 30% warm-up with 10% IAT is 1.40, not 1.43.
2. **Millisecond trims add to the pulse**: `Accel Fuel` in `Pulse Width` mode and the idle load trims. Their effect
   in percent is larger at short pulses ([fuel.md](fuel.md) sections 1 and 8).
3. **Staging** divides the total between the injector sets. `Secondary Extra` adds on top instead
   ([fuel-extra.md](fuel-extra.md) section 3).
4. **`Min Effective Pulse Width`** raises a pulse that is too short, whatever the tables say
   ([fuel-2.md](fuel-2.md) section 7).
5. **Dead time and short pulse adder** are added last, so no percentage trim scales them ([fuel-2.md](fuel-2.md)
   sections 4 and 5).
6. **Per injector**: cylinder trim, closed loop, knock fuel trim. The displayed pulse widths do not contain them
   ([fuel-2.md](fuel-2.md) section 7).

- Two different things are called load. `Equation Load Source` is a factor in the equation. The table axis only
  selects the cell. Changing one does not change the other ([fuel.md](fuel.md) section 3).
- With `Load=MAP`, altitude correction needs an `MGP` axis ([fuel.md](fuel.md) section 3).
- `Load (Abs)` is a real load only in the modelled modes. In `Traditional` one log shows it as table value times
  MAP ([fuel.md](fuel.md) section 10).
- Extra fuel can also come from asynchronous injection, which has no runtime
  ([fuel-start-transient.md](fuel-start-transient.md) section 8).
- Overrun cut: status `Active` first means retard only. Fuel is off when `% Fuel Cut` is 100
  ([fuel-start-transient.md](fuel-start-transient.md) section 9).

## 5. Lambda and its trims

1. `AFR/Lambda Target` = target table + overlay. The overlay **adds** ([lambda.md](lambda.md) section 6). The
   nitrous stage trims move the target too ([motorsport-2.md](motorsport-2.md) section 7).
2. Closed loop compares the lambda of each bank with that target, only while no lockout is true
   ([lambda.md](lambda.md) section 8), and trims per injector **drive**.
3. The long term trim is applied **in addition** to the short term trim. Total = both ([lambda.md](lambda.md)
   section 10).
4. The sum is limited by nothing the help names; each trim has its own limits ([lambda.md](lambda.md) sections 9
   and 10).

- Narrow band mode ignores the target table and aims at stoich ([lambda.md](lambda.md) section 7).
- With `Open Loop Lambda Correction` `OFF`, changing the target in `Traditional` moves only the closed loop aim.
- `Lambda Avg` = 0 means that no sensor is valid, not "very rich" ([lambda.md](lambda.md) section 1).

## 6. Sensors to spark

```
Ignition Angle   = active table (or blend) + every trim switched on            [normal case]
                 = Idle Ignition Angle                                         [idle ignition in control]
                 = launch or anti-lag value                                    [Degrees Absolute mode, active]
                 = Lock Ignition Timing To                                     [Set Base Timing window open]
then             clipped at Maximum Advance (status Max Ignition)
fired angle, cyl n = Ignition Angle + ITrim Cylinder n + Knock I-Trim of the allocation of cylinder n
```

All from [ignition.md](ignition.md) sections 1, 2 and 10. Whether the clip also covers the cylinder and knock
trims is open (section 17).

- Cylinder trim and knock trim act on absolute angles as well [help: ignition]. So idle ignition or absolute launch
  retard does not hide knock retard. A log of `Ignition Angle` alone does hide it.
- Knock trims are counted by **allocation**, not by cylinder ([knock.md](knock.md) section 11).
- `Limit Ignition Trim` and `Launch Ignition Trim` do not add up. "The greater" applies, and the help does not say
  whether that is by size ([ignition.md](ignition.md) section 1).
- `Torque Reduction Ignition Trim` is already inside `Limit Ignition Trim`. Do not count it twice.
- In anti-lag `Degrees Absolute`, 0 means normal timing, not TDC ([motorsport.md](motorsport.md) section 8).
- No minimum angle is documented, so stacked retards have no known floor ([ignition.md](ignition.md) section 16).
- `Dwell Time` in the log is measured, not the table value ([ignition.md](ignition.md) section 11).

## 7. Cuts, limits and kills

Three different things ([protection.md](protection.md)):

| | Action | Seen in |
| --- | --- | --- |
| Limit | Progressive cut **below** the limit value, over `Limit Control Range`, then `End Cut`, then the optional hard limit | its status, `% Fuel Cut`, `% Ignition Cut` |
| Engine kill | 100% fuel and ignition cut from stop switch, ignition switch, hold power, starter, anti-theft, over voltage, throttle safety | `Engine Kill` |
| Fault code | A message. Engine reaction is documented for the e-throttle codes only ([fault-codes.md](fault-codes.md) section 15) | `Fault Codes` |

- The cut depends on `TPS (Main)`, also on e-throttle cars ([protection.md](protection.md) section 2).
- `Cut Decay Time` continues the cut after the cause is gone ([protection.md](protection.md) section 2).
- Cyclic idle is the exception: its range lies **above** its limit ([motorsport.md](motorsport.md) section 9).
- `Dual Tables`: table 2 replaces table 1, also when it is higher. Two active speed limits: the lower one wins
  ([protection.md](protection.md) sections 4 and 6).
- `MAP Limit` cuts the engine. The setting of the same name in dome boost control only opens the wastegate
  ([protection.md](protection.md) section 1).

Finding the source of a cut, in this order:

1. `Engine Kill` = `Active`: go through its sources.
2. A limit status `Active` or `Cut Decay Time`, or a bit in `Limits Flags Word`.
3. No status and no bit: `Gear Shift Status`, `Torque Management Cut %`, `Power Management Cut`. These have no bit
   ([protection.md](protection.md) section 12).
4. Nothing at all, but the engine stumbles: no commanded cut. Look at triggers, dwell, fuel supply.

## 8. Throttle, idle air and boost

**Throttle plate** ([ethrottle.md](ethrottle.md) sections 4 and 5): active target table, plus torque management
trim. Replaced by the idle position at idle, by the `ISC Override` table in anti-lag or cyclic idle, and by the
blip table in a shift; cruise control also moves the plate. According to the help, `E-Throttle 1 Target` does not
show the idle command; one G5 log differs, see [ethrottle.md](ethrottle.md) section 4. A second throttle with its
own tables gets none of these ([ethrottle.md](ethrottle.md) section 13).

**Idle air** ([idle.md](idle.md) sections 2 to 6): base table + the **largest** active offset + closed loop, then
the clamps. Offsets do not add up (exception: `Engine Fan Initial Offset`). Idle ups (RPM) act only in closed loop.

- `RPM Lockout` is an absolute speed in open loop and an amount above target in closed loop or with idle ignition
  ([idle.md](idle.md) section 3).
- Above any lockout the ECU does not pull a high idle down. That is design, not a weak gain.
- Idle ignition has P and D only: a steady speed error must be corrected by air ([idle.md](idle.md) section 7).

**Boost** ([boost.md](boost.md) sections 3 to 7): active only above both `RPM Activation` and `MAP Activation`.
Open loop: table plus percent trims. Closed loop: stage 1 fixed duty, stage 2 base + P + D, stage 3 base + P + I.

- No integral in stage 2: an error larger than `Stage 3 ON` is never removed.
- Stage 1 does not return after a shift unless RPM or MAP fell below its activation value.
- Boost control has no overboost cut of its own. That is the `MAP Limit` under engine protection.

## 9. Torque, traction, shifts and motorsport functions

- **Torque management** takes the lowest of all maximum requests; maximum beats minimum. It retards, then cuts;
  the boost target falls in parallel from the start, the e-throttle target after boost is at its minimum, and the
  fast actuators are given back as the slow ones take over ([torque.md](torque.md) sections 2 and 5). 0 Nm in the
  DSC or transmission maximum means "no request" (section 1 there).
- **Traction control** has no actuator of its own; it sends a maximum to torque management
  ([traction.md](traction.md) section 6). Without a modelled fuel equation `Load (Abs)`, and with it the torque
  estimate, is wrong (section 1 there).
- **Gear shift control** makes its own cuts; the help describes no link to torque management
  ([gearshift.md](gearshift.md) section 13). Without gear detection only cell 0 of its tables counts (section 3).
- **Power management** acts from a speed target table, without slip; no page says that it uses torque
  management ([motorsport-2.md](motorsport-2.md) sections 10 and 11).
- **Launch** needs four conditions at once: input, `Arming Time`, speed below `Disarming Speed`, throttle above
  `TPS Activation` ([motorsport.md](motorsport.md) section 1).
- **Anti-lag** stays on by RPM alone. The timeout starts only when RPM **and** throttle are below
  ([motorsport.md](motorsport.md) section 6).
- **Nitrous**: global lockouts first, then the stage lockouts. Trims of active stages add up
  ([motorsport-2.md](motorsport-2.md) sections 2 to 7).

## 10. What locks out what

| Active | Switches off or changes | Detail |
| --- | --- | --- |
| Any fuel or ignition cut | Closed loop lambda (`Engine Cut`) | [lambda.md](lambda.md) section 8 |
| Any cut above 0% | Nitrous stages with `Disable During Limiting` | [motorsport-2.md](motorsport-2.md) section 3 |
| Launch armed | Closed loop lambda | [motorsport.md](motorsport.md) section 12 |
| Launch armed and limiting | Knock control | [knock.md](knock.md) section 7 |
| Anti-lag or cyclic idle | Closed loop lambda; idle ignition; the idle position with `ISC Override`. Knock control is **not** listed | [motorsport.md](motorsport.md) section 12 |
| Anti-lag `Armed:AL Active` | Overrun fuel cut | [fuel-start-transient.md](fuel-start-transient.md) section 9 |
| Overrun up or down shift | Overrun fuel cut | [gearshift.md](gearshift.md) section 13 |
| Torque request above 0 Nm (6.31.2 / 7.8.2) | Overrun fuel cut. The sources name two different values | [torque.md](torque.md) section 8 |
| Trigger Scope or log download window open | ECU logging | [logging.md](logging.md) section 3 |
| `Table 2`, `Table 3` activation | The lower numbered boost, throttle or torque table | [boost.md](boost.md) section 4, [ethrottle.md](ethrottle.md) section 5, [torque.md](torque.md) section 4 |
| E-throttle fault, mode `ON` | Throttle off and 1800 RPM limit, until a power cycle or mode change | [ethrottle.md](ethrottle.md) section 12 |
| VVT lockout or cam error | Cam control; the target table has no effect | [vvt.md](vvt.md) section 4 |

## 11. When a sensor fails

The general rule ([sensors.md](sensors.md) section 5): voltage outside `Error Low` to `Error High` puts the pin in
`Fault`, the function works with its `Error Value`, and after more than one second the fault codes set. The engine
goes on with that number in **every** table and limit that reads the sensor.

| Sensor | What to expect | Detail |
| --- | --- | --- |
| MAP | Fuel, spark, boost and MAP limit use the `Error Value`. At 0 kPa they fall to the lowest row | [sensors.md](sensors.md) section 15 |
| ECT, IAT | A round constant number in the log | [sensors.md](sensors.md) section 15 |
| TPS or pedal, with e-throttle | Shutdown and 1800 RPM; clearing the code does not restart it | [ethrottle.md](ethrottle.md) sections 10 and 12 |
| Lambda | Internal controller: status leaves `Operating`. `Lambda Avg` drops invalid sensors, 0 if none is left. A controller parked in range stays in the mean | [lambda.md](lambda.md) section 1 |
| Ethanol | `Ethanol Sensor Fault Value` | [fuel-extra.md](fuel-extra.md) section 2 |
| Dome pressure | Its `Error Value`: below target means that the loop adds pressure | [boost.md](boost.md) section 9 |
| Oil pressure behind a GP RPM limit | The `Error Value` decides whether a broken wire limits the engine or disarms the limit | [protection.md](protection.md) section 15 |
| CAN value | A `CAN DI` turns `Fault` after 2 s; a `CAN Analog` or CAN frequency goes to 0 | [sensors.md](sensors.md) section 5 |
| Knock sensor | No fault code exists | [knock.md](knock.md) section 17 |
| Trigger | No fault code exists; only `Trig1 Err Counter` | [trigger-2.md](trigger-2.md) section 1 |

A value that is wrong but **in range** sets nothing. For each sensor that a protection depends on, ask for
`Error Low`, `Error High` and `Error Value`, and work out what the table does at that number. Codes read together:
[fault-codes.md](fault-codes.md) section 13.

## 12. Units, references and signs

| Quantity | Reference | Detail |
| --- | --- | --- |
| `MAP`, `MAP Limit`, `Boost Target`, `MAP Activation`, `MAP Lockout` | **absolute** | [boost.md](boost.md) section 2, [protection.md](protection.md) section 4 |
| `MGP`, `Fuel Pressure`, `Base Fuel Pressure`, `Exhaust Pressure` | **gauge** | [fuel.md](fuel.md) section 4, [lambda.md](lambda.md) section 5 |
| Dome pressure target | As its sensor: absolute or gauge | [boost.md](boost.md) section 2 |
| Injector rated pressure | Differential, rail to manifold | [fuel-2.md](fuel-2.md) section 3 |

| Value | Positive means | Detail |
| --- | --- | --- |
| Ignition trims | Advance. Retard is negative | [ignition.md](ignition.md) section 1 |
| `Overrun Ignition Trim` | By the wording, degrees of **retard** | [log-channels.md](log-channels.md) section 5 |
| Fuel trims | More fuel, percent of base; idle load trims are ms | [fuel.md](fuel.md) section 8 |
| `Lambda Target Error` | **Richer** than target | [lambda.md](lambda.md) section 6 |
| `Boost Target Error` | Too little boost | [boost.md](boost.md) section 2 |
| `Idle Target Error` | Engine too fast | [idle.md](idle.md) section 6 |
| `Power Management Speed Target Error` | Too slow | [motorsport-2.md](motorsport-2.md) section 11 |
| `GearShift RPM Target Error` | Engine too fast | [gearshift.md](gearshift.md) section 9 |
| Wastegate duty | More boost, if plumbing and `Active State` agree; negative = bleed in dome mode | [boost.md](boost.md) sections 1 and 9 |
| Wastegate trim, target trim | Percent **of** the duty; pressure offset | [boost.md](boost.md) section 8 |
| Injection timing | Degrees before **firing** TDC; larger = earlier | [fuel-extra.md](fuel-extra.md) section 5 |
| Trigger offset | Larger advances spark and injection | [trigger.md](trigger.md) section 7 |
| Cam position | Advanced; exhaust targets are normally negative | [vvt.md](vvt.md) section 3 |

- **`Driving Wheel Speed` = powered wheels. `Driven Wheel Speed` = free-rolling wheels.** The reverse of common
  use, and the reverse of the names in PCLink's parameter file ([chassis.md](chassis.md) section 2).
- PCLink shows pressure, lambda and temperature in the unit each user has chosen. `Metric` can be set to psi and
  AFR ([tables.md](tables.md) section 11). Read the unit on each number.
- Numbers with a second meaning: 0 in the CLL delta lockouts, knock `TP Delta Lockout`, cyclic limit and dome
  `MAP Limit` means **off**. 0 in `Maximum Down Shift RPM` blocks every down shift, and 0 in the nitrous
  `Stage Max RPMs` probably the stage ([lambda.md](lambda.md) section 8, [knock.md](knock.md) section 7,
  [motorsport.md](motorsport.md) section 9, [boost.md](boost.md) section 9, [gearshift.md](gearshift.md) section 5,
  [motorsport-2.md](motorsport-2.md) section 4).

## 13. Tables: lookup, selection, combination

- Labels are cell centres. Between them the ECU interpolates linearly, so up to four cells take part
  ([tables.md](tables.md) section 1). One corrected cell acts as a tent up to its neighbours.
- Beyond the last centre: held at the edge value [assumed for most tables]. `Linear Calibration` is the exception:
  it extrapolates ([tables.md](tables.md) section 2).
- Switched tables replace each other. Where a function has three, the higher number wins ([boost.md](boost.md)
  section 4, [ethrottle.md](ethrottle.md) section 5); for VVT the help does not say.
  `Overlay Table`, 4D and 5D come on top: percent for fuel, **degrees** for ignition. `Interpolate Between`: 0 =
  table 1, 100 = table 2 ([tables.md](tables.md) section 6).
- The same numbers mean something else after a mode change: table 2 from overlay to dual, fuel table between
  `Traditional` and `Modelled`, knock threshold between the regular and normalised modes, nitrous fuel between
  `%InjDC` and `g/s`. Refill such a table, do not carry it over.
- A function without a free table slot does not work; `Table Allocation` shows it. `Disabled` keeps the table,
  `OFF` gives it up ([tables.md](tables.md) section 5).
- A new axis without interpolation moves the whole map with no cell marked as edited ([tables.md](tables.md)
  section 4).

## 14. Live, stored, and which side wins at connect

From [pclink.md](pclink.md) sections 3 to 5 and 11 unless another file is named.

| Action | Result |
| --- | --- |
| Edit a cell or setting online | Acts at once, lost at power off unless stored with `F4` |
| Connect | The ECU's settings are downloaded and replace what PCLink shows. One help page can be read the other way: save offline edits to a file first |
| Open a tune file while online | Writes it to the ECU |
| Import a table while online | Writes it to the ECU |
| Save the file (`F2`) | A file on the PC, not a Store |
| Long term lambda trims | Kept by the ECU without a Store |
| Knock trims | Lost at power off, unless a Store caught them and `Clear Trim Tables` is `OFF` |
| WiFi settings, serial baud rate | Need a Store **and** a power cycle |
| CAN Files, WiFi settings, layouts, logging list | Not part of the tune file |
| Clearing e-throttle codes | Does not restart the throttle |

So "the change did nothing" has four usual reasons: not stored, another table active, a function that replaces the
output, or a value outside its clamp.

## 15. Firmware updates and safe mode

- The tune is kept, but new functions appear, and some settings change meaning. Read the actions for **every**
  version passed: [firmware-versions.md](firmware-versions.md) sections 3 and 4.
- Passing G4X 6.20.15 needs the trigger offset checked with a light on every engine
  ([firmware-versions.md](firmware-versions.md) section 3).
- "ECU is in Safe Mode" after an update is normal: do the Store it asks for. What the ECU does in that mode is not
  documented ([pclink.md](pclink.md) section 6).
- A behaviour that differs between two cars with the same tune: compare the firmware first.

## 16. Model and generation differences that change behaviour

| Subject | Difference | Detail |
| --- | --- | --- |
| Direct injection | G5 only | [fuel-extra-2.md](fuel-extra-2.md) section 1 |
| Ignition switch | G5 wire-in: own pin A6, must be fed. G4X: an optional input; if set but not wired the engine is killed | [hardware.md](hardware.md) sections 7 and 8, [sensors.md](sensors.md) section 8 |
| Traction control | Not on G4X Atom, Monsoon, Storm | [traction.md](traction.md) section 1 |
| Knock control, analog trigger scope | G4X Atom and Monsoon only from hardware V3.0 | [knock.md](knock.md) section 1, [trigger-2.md](trigger-2.md) section 3 |
| E-throttle bridge | G4X Fury and Xtreme one, G5 Voodoo two. Storm none, against tables in the help | [ethrottle.md](ethrottle.md) section 1 |
| Internal wideband | G4X: Fury only. G5: number by model; not on the GT86/BRZ plug-in | [lambda.md](lambda.md) section 1, [plugins-setup.md](plugins-setup.md) section 15 |
| Cylinder count by mode | Set by the number of drives | [ignition-2.md](ignition-2.md) sections 3 and 4 |
| Aux, Ign and ADIO pins | Same function, other pin, current and diode | [hardware.md](hardware.md) sections 4 to 6 |
| USB power | Neo, Pro V2 and G5 Core run without 12 V and then blank voltages and outputs | [pclink.md](pclink.md) section 2 |
| Features by firmware | G4X 6.x and G5 7.x are released in step | [firmware-versions.md](firmware-versions.md) section 5 |

## 17. Order and precedence the help does not give

Do not state a rule for these. The named section says what is known; most of these files give a test under
`Not documented`.

| Open point | Where |
| --- | --- |
| How percent fuel trims combine beyond the one fitted case | [fuel.md](fuel.md) section 13 |
| Whether crank and post-start enrichment overlap in `Crank Hold Time` | [fuel-start-transient.md](fuel-start-transient.md) section 1 |
| How cuts of several sources combine (highest or sum) | [protection.md](protection.md) section 18 |
| Meaning of "the greater" of limit and launch trim | [ignition.md](ignition.md) section 1 |
| Whether `Maximum Advance` limits the angle after cylinder and knock trims | [ignition.md](ignition.md) section 16 |
| Launch absolute against anti-lag absolute against idle ignition | [ignition.md](ignition.md) section 16 |
| Priority of idle, blip, cruise and torque trim on the throttle | [ethrottle.md](ethrottle.md) section 21 |
| Whether knock retard stays applied during a knock lockout | [knock.md](knock.md) section 17 |
| Whether closed loop trims reset or hold at a lockout | [lambda.md](lambda.md) section 14 |
| Table 2 against table 3 for VVT; edge behaviour of ordinary tables | [vvt.md](vvt.md) section 17, [tables.md](tables.md) section 18 |
| Rate and order of GP outputs, virtual auxes and math blocks | [outputs.md](outputs.md) section 11 |
| Number of wrong teeth before sync is dropped | [trigger-2.md](trigger-2.md) section 10 |
