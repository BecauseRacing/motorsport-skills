# Link G4X and G5: limits, cuts and engine protection

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What exists and what does not
- 2. How a limit works out the cut
- 3. Limiter settings, one by one
- 4. RPM Limit and MAP Limit
- 5. GP RPM Limit 1 and 2
- 6. Speed Limit
- 7. System Voltage Limit
- 8. Engine Kill
- 9. E-Throttle limit, Rotary Oil Pump limit, Throttle Safety
- 10. Several limits at once, and what a cut switches off elsewhere
- 11. Runtime values to log
- 12. Limits Flags Word
- 13. Fault codes that warn but do not cut
- 14. Building a protection that has no function
- 15. What a failed sensor does to a limit
- 16. Changes by firmware version
- 17. Flaws to look for
- 18. Not documented

Launch, anti-lag and cyclic idle: [motorsport.md](motorsport.md). Gear shift cuts: [gearshift.md](gearshift.md).
Traction Limit: [traction.md](traction.md). Torque reduction: [torque.md](torque.md).

## 1. What exists and what does not

Menu: ECU Settings, `Engine Protection`. Five functions [help: engine-protection]:

| Function | Limits | Acts by |
| --- | --- | --- |
| `RPM Limit` | Engine speed, from a table (two with `Dual Tables`) | Fuel or ignition cut |
| `MAP Limit` | Manifold **absolute** pressure, from a table (two with `Dual Tables`) | Fuel or ignition cut; does not command boost |
| `GP RPM Limit` 1 and 2 | Engine speed, from tables with free axes and delays | Fuel or ignition cut |
| `Speed Limit` | Vehicle speed, two switched values | Fuel or ignition cut |
| `System Voltage Limit` | System voltage above `Shut Down Voltage` | Stalls the engine (Engine Kill); the page intro says "shuts down the ECU" |

- The page lists **no** dedicated lean cut, EGT cut, oil pressure cut, fuel pressure cut, knock cut, injector duty
  cut or coolant temperature cut [help: engine-protection]. Such a protection has to be built, normally from a
  GP RPM Limit table with the sensor on an axis (sections 5 and 14).
- Other functions make their own cuts through the same system: launch, cyclic idle, anti-lag cut tables, gear
  shift, traction control, torque management, power management, e-throttle fault, rotary oil pump, overrun fuel
  cut [help: limit_runtimes, gear_shift_runtimes, torque_management_runtimes, powermanagementrt].
- `Dome Pressure` boost control has its own `MAP Limit`: no cut, but full bleed of the wastegate solenoids; 0 = no limit
  [help: boost_control_settings]. Ask which of the two a tuner means: [boost.md](boost.md) sections 9 and 13.

## 2. How a limit works out the cut

The limiter is progressive. The cut in percent depends on two things: how far the limited value has gone into
the `Limit Control Range`, and `TPS (Main)` [help: limiting_system].

The range sits **below** the limit value: limit 7000 RPM with range 200 RPM works from 6800 to 7000 RPM; MAP
limit 250 kPa with range 10 kPa works from 240 to 250 kPa [help: limiting_system]. So the engine starts losing
power before the number in the table.

| Zone | Cut |
| --- | --- |
| Below limit - range | 0% |
| At limit - range | `Start Cut (TPS Low)` when TPS is below `TPS Low`; `Start Cut (TPS 100)` at 100% TPS; a straight line between the two for TPS in between [help: limiting_system] |
| Inside the range | Straight ramp from the start cut to `End Cut` [img: limitingsystem.jpg] |
| At the limit | `End Cut`, at any throttle position [img: limitingsystem.jpg] |
| Limit to limit + `Hard Limit Activation` | Stays at `End Cut` [img: limitingsystem.jpg] |
| Above limit + `Hard Limit Activation` | 100% on the events chosen in `Hard Limit`, if it is not `OFF` [help: limiting_system] |

Worked example with the help's typical values (limit 7000, range 200, `TPS Low` 15%, `Start Cut (TPS Low)` 30%,
`Start Cut (TPS 100)` 60%, `End Cut` 90%, `Hard Limit Activation` 200) [assumed: arithmetic on the rules above]:

| Engine speed | TPS 10% | TPS 57.5% | TPS 100% |
| --- | --- | --- | --- |
| 6799 | 0% | 0% | 0% |
| 6800 | 30% | 45% | 60% |
| 6900 | 60% | 67.5% | 75% |
| 7000 to 7199 | 90% | 90% | 90% |
| 7200 and up, hard limit on | 100% | 100% | 100% |

- With `Hard Limit` = `OFF` the cut never exceeds `End Cut` from this limit: at 90% one event in ten still fires,
  so a light flywheel can carry the engine past the limit [assumed]. No cut holds an engine that the wheels
  drive: RPM can still exceed the limit on down shifts or deceleration [help: engine-protection].
- If `Start Cut (TPS Low)` is set higher than `Start Cut (TPS 100)`, the higher value is used
  [help: limiting_system].
- Throttle here is `TPS (Main)`, not the pedal, also on e-throttle cars [help: limiting_system, analog_inputs].
- When the condition ends, the cut fades out over `Cut Decay Time` and the trims over `Trim Decay Time`. The
  status then reads `Cut Decay Time` [help: limiting_system, limit_runtimes]. A log that shows cut below the
  range right after a limiter event is this decay, not a second fault.

## 3. Limiter settings, one by one

The same set is used by `RPM Limit`, `MAP Limit`, `GP RPM Limit`, `Speed Limit` and launch control
[help: engine-protection, launch_adjustments]. The "typical" column is the vendor's starting point.

| Setting | Options or meaning | Typical [help: limiting_system] |
| --- | --- | --- |
| `Limit Mode` | `OFF`; `Ignition %Cut`; `Fuel %Cut`; `Disabled` (no limiting, but the table stays allocated with its values) | - |
| `Advanced Mode` | `OFF` forces the settings below to generic values and hides them | - |
| `Hard Limit` | `OFF`; `Ign 100% Cut`; `Fuel 100% Cut`; `Fuel & Ign 100% Cut` | - |
| `Cut Effect` | `Adaptive` (random sequence, so that one cylinder is not cut many times in a row) or `Constant` (fixed sequence per cut percentage) | `Adaptive` |
| `Limit Control Range` | Width of the ramp, below the limit | 200 RPM, 10 kPa |
| `Hard Limit Activation` | Distance past the limit where the hard cut starts | 200 RPM |
| `TPS Low` | Below this TPS the low start cut applies | 15% |
| `End Cut` | Cut at the limit | 90% |
| `Start Cut (TPS 100)` | Cut at the start of the range, 100% TPS | 60% |
| `Start Cut (TPS Low)` | Cut at the start of the range, low TPS | 30% |
| `Cut Decay Time` | Time to remove the cut | 500 ms |
| `Limit Ignition Trim` | Ignition trim while the limit is active, degrees, negative = retard | -5 |
| `Limit Fuel Trim` | Fuel trim while active, %. Visible only with `Ignition %Cut` (or `Disabled`) | 0% |
| `Trim Decay Time` | Time to remove both trims | 500 ms |

- `Limit Mode` = `Ignition %Cut` or `Fuel %Cut` picks the events of the progressive cut only. `Hard Limit` picks
  its own events, so a fuel limiter can end in an ignition hard cut or the other way round
  [help: limiting_system].
- `Advanced Mode` = `OFF` forces "default values" or "generic numbers"; the help does not say that they equal the
  typical values [help: limiting_system]. Only the 200 RPM range is confirmed as default [help: latched_launch_rpm_mode].
- With group injection the help recommends ignition cut for a smooth limit, with a hard fuel cut if wanted
  [help: limiting_system].
- Tuning for a stable limit [help: limiting_system]: the cut percentage should settle inside the range. Softer
  gradient settles easier: widen `Limit Control Range`, or bring start and end cut closer. If the engine
  overshoots at full throttle and then settles, raise `Start Cut (TPS 100)`.

## 4. RPM Limit and MAP Limit

Both have the limiter settings of section 3 plus [help: engine-protection]:

| Setting | Meaning |
| --- | --- |
| `Dual Tables` | Turns on a second table |
| `Dual Limit Activation` | DI or virtual aux. While active, table 2 applies and table 1 does not |
| `RPM Limit Table`, `RPM Limit Table 2` | Limit in RPM |
| `MAP Limit Table`, `MAP Limit Table 2` | Limit in pressure |

- Table 2 **replaces** table 1. It can be higher or lower; the ECU does not take the lower of the two
  [help: engine-protection].
- `MAP Limit` compares with MAP, which is absolute pressure [help: engine-protection, analog_inputs]. A limit
  entered as a gauge figure (150 kPa meant as boost) trips at 0.5 bar of boost at sea level [assumed: arithmetic].
  PCLink can show psi, and that is absolute too: in a sample log `MAP` equals `BAP` with the engine stopped, and
  `MAP Limit` reads 26.107 psi, which is 180 kPa absolute (about 11.4 psi of boost) [web: sample-pc-log-csv].
- The help intends `MAP Limit` as a backstop that a working boost control never reaches [help: engine-protection].
- **A limit far below `Boost Target` also holds closed loop boost in stage 1.** While the cut keeps MAP more than
  `Stage 2 ON` under the target, `WGate DC` is the fixed `Stage 1 Duty` [help: boost_control_settings], not a clamp.
  Judge duty, wastegate and plumbing only in a log with the limit raised. Nothing above the old cut has been proven:
  raise limit and target in steps, and log MAP, lambda, injector duty, knock and timing at each [assumed: method].
- Maximum values: RPM limit 20,000 RPM since G4X 6.16.27 [help: ecu_firmware_version_information]; MAP limit
  1000 kPa since PCLink 6.22.25, 500 kPa before [help: pclink_version_information].
- Axes: the help shows RPM Limit as an example of a 2D table [help: table_graphing] and says that ECT is used for
  engine speed limiting [help: analog_inputs]. Table axes can be any runtime value or status since G4X 6.18.8
  [help: ecu_firmware_version_information]. A coolant-based RPM limit is therefore normally done in this table:
  look at what the axis is before you call the rev limit "fixed".
- The live limit is a runtime, `RPM Limit` in RPM and `MAP Limit` in pressure; the table in use is in the active
  table statuses (since G4X 6.24.370 and G5 7.1.370) [help: limit_runtimes, ecu_firmware_version_information].
- `Cyclic Idle` interpolates up to the standard RPM limit and does not work correctly if no RPM limit is set up
  [help: antilag_cyclic_idle].

## 5. GP RPM Limit 1 and 2

Two free tables that give an RPM limit from any condition. Limiter settings of section 3 plus [help: engine-protection]:

| Setting | Meaning |
| --- | --- |
| `Startup Lockout` | Seconds after engine start in which the limit is not checked |
| `Activation Delay` | Seconds that engine speed must be above the table value before the limit acts |
| `GP RPM Limit` tables | Limit in RPM on free axes |

- The `Activation Delay` timer starts when **engine speed exceeds the table value** [help: engine-protection].
  It does not start when the sensor goes bad: if oil pressure fails at low RPM, below the value in the table, no
  timer runs until RPM rises above it.
- Status sequence in a log: `Inactive`, then `Activation Delay`, then `Active`, then `Cut Decay Time`. After a start:
  `Startup Lockout` [help: limit_runtimes].
- To keep the table out of the way, use a number above every other limit (the help uses 10000)
  [help: engine-protection].

Vendor example, oil pressure, `Startup Lockout` 10 s, `Activation Delay` 3 s [help: engine-protection][img: hmfile_hash_7210e47e.png]:

| Oil Pressure (psi) \ Engine Speed | 0 | 500 | 1000 | 3000 | 5000 | 7000 |
| --- | --- | --- | --- | --- | --- | --- |
| 0.0 | 500 | 500 | 500 | 300 | 0 | 0 |
| 4.9 | 1000 | 1000 | 1000 | 500 | 0 | 0 |
| 10.0 | 1500 | 1500 | 1500 | 1500 | 0 | 0 |
| 20.0 | 10000 | 10000 | 10000 | 10000 | 4000 | 4000 |
| 40.0 | 10000 | 10000 | 10000 | 10000 | 10000 | 10000 |

- How to read it: at 5000 RPM and 10 psi or less the limit is 0, so the engine is cut fully until RPM falls into the
  columns with a value, then it holds a low speed. A 0 in the low RPM columns stalls the engine, which the
  help mentions as an option [help: engine-protection].
- Interpolation between 20 and 40 psi at 7000 RPM gives 7000 at 30 psi: in that band the table starts to
  limit already [assumed: linear interpolation]. Check the rows just below the healthy pressure for this.
- The help's text is stricter than its table: it says below 20 psi the limit is 500 to 1500 RPM, or 0 at high RPM
  [help: engine-protection]. Interpolated, 15 psi gives 5750 at 3000 RPM and 2000 at 7000 RPM [assumed: arithmetic].
- The 3 s delay is long for a loss of pressure at high RPM. The help chose it for near-stall dips
  [help: engine-protection]. With RPM on one axis you cannot have a different delay per speed; use limit 1 and
  limit 2 with different delays for that [assumed].
- The help also suggests throttle position on the other axis, and the slip runtime for a simple traction limit
  [help: engine-protection, percent_slip_calculation].

## 6. Speed Limit

| Setting | Meaning [help: engine-protection] |
| --- | --- |
| `Speed Source` | `Driving` or `Driven` speed |
| `Speed Limit Switch` | Input that turns limit 1 on. `Always On` for a permanent limit |
| `Speed Limit` | Limit 1 |
| `Speed Limit Switch 2`, `Speed Limit 2` | Second limit, since G4X 6.16.15 [help: ecu_firmware_version_information] |

- **Link's words:** the *driving* wheels are the wheels connected to the drivetrain; the *driven* wheels are the
  free-rolling ones [help: speed_sources, percent_slip_calculation]. This is the reverse of common use and
  matters for every speed setting in this ECU.
- With both switches active, the lower value applies [help: engine-protection].
- `Limit Control Range` works below the value here too, in speed units. Pit limiter of 60 km/h: cut starts below
  60 [help: limiting_system]. The help advises tuning `Advanced Mode` so that it holds without surging
  [help: engine-protection].
- With `Driving` as source, wheelspin counts as speed. With `Driven` as source and no such sensor set up, the
  speed stays 0 and the limit never acts [assumed].

## 7. System Voltage Limit

- One threshold, `Shut Down Voltage`. When system voltage is above it, the ECU stalls the engine
  [help: engine-protection]. It counts as an Engine Kill source, `Over Voltage Limit` [help: limit_runtimes].
- The status is `Voltage Limit`. A separate status `Under Voltage Limit` (log: `Under Voltage`) and a flag
  `Low Supply Voltage Flag` exist [help: limit_runtimes]. The help gives no setting and no threshold for the low side.
- A sudden stall with full fuel and ignition cut on a car with a jump pack, a loose battery cable or a failed
  alternator regulator: check `Batt Voltage` and `Voltage Limit` in the log first [assumed].

## 8. Engine Kill

Engine Kill is a 100% fuel and 100% ignition cut. Any one of these can cause it [help: limit_runtimes]:

| Source | Condition |
| --- | --- |
| Stop Switch | Kill while the input is active [help: switch-functions] |
| Ignition Switch | Kill while the input is inactive. If nothing is wired, the function must be `OFF` or `Always On` [help: switch-functions] |
| ECU Hold Power | Part of the shut-down sequence. `Kill Until Stalled` = Yes keeps the kill until RPM is zero [help: ecu_hold_power] |
| Starter Motor Control | In Start/Stop or Touch Start modes [help: limit_runtimes] |
| Anti-Theft | Immobilised [help: limit_runtimes, anti_theft] |
| Over Voltage Limit | Section 7 |

- `Engine Kill` statuses: `Inactive`, `Active`, `Off` (not set up), `Fault` [help: limit_runtimes].
- The Throttle Safety function also applies an engine kill (section 9), although the list on the runtime page does
  not name it [help: switch-functions, analog_inputs].
- A no-start with cranking RPM present and `% Fuel Cut` and `% Ignition Cut` both 100 is an Engine Kill, not a
  trigger fault [assumed]. Go through the table above.

## 9. E-Throttle limit, Rotary Oil Pump limit, Throttle Safety

- **E-Throttle fault.** With `E-Throttle Mode` = `ON`, any e-throttle fault shuts the throttle down and applies an
  1800 RPM limit. It stays until ECU power is cycled or the mode is changed. In `Setup Mode` neither the
  shut-down nor the limit applies [help: electronic_throttle_safety_fea]. Status: `E-Throttle Limit`. It is not an
  Engine Kill [help: limit_runtimes]. Fault codes: 69 to 72, 75 to 79, 84 to 87, 93 to 98, 116, 121, listed in
  [ethrottle.md](ethrottle.md) and [fault-codes.md](fault-codes.md).
- **Rotary Oil Pump.** A stepper oil pump fault can apply an engine limit, not a kill. The status shows as
  `Rotary Oil Pump Limit` or `Closed Loop Stepper Limit`; the latter is shared with stepper idle controllers
  [help: limit_runtimes]. The limit value is not given.
- **Throttle Safety Switch**, for throttles that can freeze open [help: analog_inputs]:

| Mode | Input | Throttle position | Result |
| --- | --- | --- | --- |
| Digital | Switch not active | 8% or more | Engine killed |
| Analog | 0 - 0.99 V, 2.01 - 2.49 V, 3.51 - 5 V | any | Engine killed (circuit fault) |
| Analog | 1 - 2 V (lever released) | 0 - 3% | Runs |
| Analog | 1 - 2 V (lever released) | 4 - 100% | Engine killed (stuck throttle) |
| Analog | 2.5 - 3.5 V (lever pressed) | any | Runs |

Status: `Throttle Safety`, `Active` means the kill is on [help: analog_runtimes].

## 10. Several limits at once, and what a cut switches off elsewhere

- `% Fuel Cut` and `% Ignition Cut` are "calculated based on all of the active limits" [help: limit_runtimes]. The
  help does not say if the highest value wins or if cuts add up. One page states a rule for one case: in a
  paddle down shift the larger of the speed matching cut and the dog unload cut is used
  [help: gear_shift_control_settings].
- `Limit Fuel Trim` takes the **largest** trim among the active or decaying limits of `RPM Limit`, `MAP Limit`,
  `Speed Limit`, `GP RPM Limit 1` and `GP RPM Limit 2` [help: fuel_runtimes].
- `Limit Ignition Trim` also contains the torque management trim [help: torque_management_runtimes]. Of
  `Limit Ignition Trim` and `Launch Ignition Trim`, "the greater" is applied, not the sum [help: ignition_runtimes].
  Whether that means more retard or the higher signed number is not stated.
- Any fuel or ignition cut puts closed loop lambda in `Engine Cut`, disabled [help: cll_runtimes].
- A nitrous stage with `Disable During Limiting` on drops out at any cut above 0% [help: nitrouscontrol_runtimes].
- `Estimated Torque` is lowered by the cut percentages and by `Limit Ignition Trim`
  [help: torque_management_runtimes].
- During ignition cut the cut cylinders send unburnt air and fuel past the lambda sensor. The sensor reads the
  free oxygen as lean. Do not correct the fuel table from samples with cut above 0% [assumed: general
  combustion knowledge, not in the help].

## 11. Runtime values to log

Names as PCLink writes them in a log export. Status names and the value names can be identical: one is a state,
the other has a unit [web: sample-pc-log-csv].

| Runtime | Shows |
| --- | --- |
| `% Fuel Cut`, `% Ignition Cut` | Cut applied now, from all sources [help: limit_runtimes] |
| `RPM Limit` (status) and `RPM Limit` (RPM) | State, and the limit in force |
| `MAP Limit` (status) and `MAP Limit` (pressure) | State, and the limit in force |
| `RPM Limit Active Table`, `MAP Limit Active Table` | Table 1 or 2 with dual tables [pclink: DefaultParameterConfig.rtcr] |
| `GP RPM Limit 1`, `GP RPM Limit 2` | State. The help lists no runtime for the GP limit value [help: limit_runtimes] |
| `Speed Limit`, `Speed Limit Switch` | State; which switch is active (`Inactive`, `Limit 1`, `Limit 2`) [help: limit_runtimes] |
| `Voltage Limit`, `Under Voltage` | States |
| `Engine Kill`, `E-Throttle Limit`, `Rotary Oil Pump Limit` | States |
| `Launch Limit`, `Cyclic Idle Limit`, `Anti-lag Cut`, `Traction Limit`, `Overrun Fuel Cut Status` | States of the other limits |
| `Limit Fuel Trim`, `Limit Ignition Trim` | Trims in force [help: fuel_runtimes, ignition_runtimes] |
| `Limits Flags Word` | All limits in one number, section 12 |

Limit statuses [help: limit_runtimes]: `Inactive` (on, not limiting), `Active`, `Off` (not turned on),
`Activation Delay`, `Cut Decay Time`, `Startup Lockout`.

For CAN, the help numbers most limit statuses 0 `Inactive`, 1 `Active`, 2 `Off` [help: dataforcan]. A CSV export
holds plain numbers; that they are the same is [assumed: fits one sample, which has only 0 and 2]
[web: sample-pc-log-csv]. `Activation Delay`, `Cut Decay Time` and `Startup Lockout` would be 3, 4 and 5 by their place in
the help list [assumed: no page and no sample confirms it]. Numberings differ by function ([log-channels.md](log-channels.md) section 3).

**To find which limit cut:** take the samples with `% Fuel Cut` or `% Ignition Cut` above 0, then see which status
is `Active` or `Cut Decay Time`. If none is, look at `Gear Shift Status`, `Torque Management Cut %`,
`Power Management Cut`, `Anti-Lag Status` and `Overrun Fuel Cut Status`: gear shift has no cut runtime of its own
[help: gear_shift_runtimes].

## 12. Limits Flags Word

One number, one bit per limit, 1 = active. Meant for sending over CAN [help: limit_runtimes].

| Bit | Value | Limit | Bit | Value | Limit |
| --- | --- | --- | --- | --- | --- |
| 0 | 1 | RPM Limit | 8 | 256 | Low Supply Voltage Flag |
| 1 | 2 | MAP Limit | 9 | 512 | Launch RPM Limit |
| 2 | 4 | Speed Limit | 10 | 1024 | Empty |
| 3 | 8 | Maximum Ignition Flag | 11 | 2048 | GP RPM Limit 1 |
| 4 | 16 | Anti-lag Cut | 12 | 4096 | Rotary Oil Pump Limit |
| 5 | 32 | High Supply Voltage Limit | 13 | 8192 | GP RPM Limit 2 |
| 6 | 64 | Overrun Flag | 14 | 16384 | EThrottle Limit |
| 7 | 128 | Traction Limit | 15 | 32768 | Cyclic Idle Active |

- Example: 2050 = 2048 + 2 = GP RPM Limit 1 and MAP Limit. Bit 3 is not a cut: the ignition angle is held at
  `Maximum Advance` [help: ignition_runtimes].
- No bit for gear shift, torque management, power management or engine kill [help: limit_runtimes]. A cut with this
  word at 0 comes from one of those, or from a limit in `Cut Decay Time` if its bit is already 0 [assumed].

## 13. Fault codes that warn but do not cut

These use thresholds that look like protections. The fault code page describes only a code, no engine action
[help: ecu_fault_codes].

| Code | Text | Trigger |
| --- | --- | --- |
| 56 | MAP Above Fault Code Value | MAP above a user value |
| 62 | ECT Above Fault Code Value | ECT above a user value |
| 68 | Low Oil Pressure | `Oil Pressure Switch` status `Active`, engine running longer than `Fault Code Startup Lockout`, RPM at or above `Min RPM` [help: ecu_fault_codes, switch-functions] |
| 122 | Maximum Injector Duty Cycle Reached | Requested duty above `Injector Duty Cycle Fault Value` for 200 ms [help: injdc_fault]; the fault list says 100% duty. See [fault-codes.md](fault-codes.md) section 9 |

- Codes 56, 62 since G4X 6.21.12; code 68 since G4X 6.31.2, G5 7.8.2 [help: ecu_firmware_version_information].
- `Oil Pressure Switch` must read `Active` when pressure is **too low**. Its source can be a real switch, a virtual aux
  or a math block, so a pressure sensor plus logic can trigger it [help: switch-functions].

## 14. Building a protection that has no function

The parts below are documented one by one. The combinations are [assumed]: test each with safe thresholds.

| Goal | Build | Why |
| --- | --- | --- |
| Oil pressure limit | `GP RPM Limit` with Oil Pressure against Engine Speed | Vendor example, section 5 [help: engine-protection] |
| Lean at load | `GP RPM Limit` with `Lambda Avg` or `Lambda Target Error` on one axis, MAP on the other | Any runtime can be an axis [help: ecu_firmware_version_information] |
| Fuel pressure loss | `GP RPM Limit` with `Differential Fuel Pressure` against MAP | Same, but only where the value is measured, see below |
| Coolant or oil temperature | `RPM Limit Table` or `MAP Limit Table` with ECT or Oil Temperature as axis | Same |
| Softer engine after a fault | `Dual Tables` with a virtual aux on `Dual Limit Activation`; table 2 holds the reduced limits | Virtual aux is an allowed input [help: engine-protection] |
| Full stop | Logic output as the source of the `Stop Switch` function | Kill is 100% fuel and ignition; virtual auxes are allowed sources of the switch functions [help: switch-functions] |

- Sign for a lean rule: `Lambda Target Error` = target minus `Lambda Avg` [help: fuel_runtimes]. Lean gives a
  **negative** number. A table with its low limits on the positive side protects against rich.
- `Differential Fuel Pressure` = `Fuel Pressure` - `MGP` only in Traditional mode or with `Fuel System Type` =
  `FP Sensor`. In the modelled modes `None - No FP Correction` gives a constant 0, `MAP Referenced` always the base
  pressure, `Returnless` base pressure - MGP [help: fuel_runtimes]: these three never show a failing pump.
- `Lambda Avg` averages only sensors that read between 0.1 and 9 lambda and falls to **0** when none is valid
  [help: fuel_runtimes]. On a lambda axis, 0 is the richest end: a dead sensor looks rich and the lean rule goes
  blind.
- A GP RPM Limit has two instances only. Combine conditions in a math block or virtual aux and use that as the
  axis if you need more [assumed]. See [outputs.md](outputs.md).

## 15. What a failed sensor does to a limit

- When an analog input is outside its error limits, the function uses its `Error Value`, in the units of the
  function [help: analog_pin_settings]. Every limit that uses this sensor then sees that fixed number.
- So for every sensor behind a protection, look at two settings: do `Error High` and `Error Low` catch a broken
  wire, and is the `Error Value` on the side that you want. An oil pressure `Error Value` of 400 kPa switches the oil
  pressure limit off when the wire breaks; 0 kPa limits the engine when the wire breaks [assumed].
- An error is raised after the voltage has been out of range for longer than one second [help: ecu_fault_codes].
  Whether the `Error Value` is used from the first sample or after that second is not stated.
- All limits use `TPS (Main)` for the start cut [help: analog_inputs]. With TPS in fault the limiter still works, but its
  start cut follows the TPS error value [assumed].

## 16. Changes by firmware version

All from [help: ecu_firmware_version_information] unless marked. No entry there names a changed limiter default.

| Version | Change |
| --- | --- |
| G4X 6.16.15 | Second speed limit |
| G4X 6.16.27 | Maximum RPM limit 20,000 RPM |
| G4X 6.19.37 | `Limit Fuel Trim` added; handling of trims with several limits improved |
| G4X 6.21.12 | Fault codes for over boost and over temperature |
| PCLink 6.22.25 | Maximum MAP limit 1000 kPa instead of 500 kPa [help: pclink_version_information] |
| G4X 6.22.8 | MAP limit statistics fixed |
| G4X 6.23.6 | Limit statuses improved |
| G4X 6.24.370, G5 7.1.370 | RPM and MAP limit active table statuses |
| G4X 6.31.2, G5 7.8.2 | Low Oil Pressure fault code |

## 17. Flaws to look for

- `Limit Mode` = `Disabled` (section 3), or fault code 56 or 62 taken for a cut (section 13): nothing limits.
- MAP limit entered as gauge pressure, or the limit value read in psi and compared as kPa (section 4).
- MAP limit less than `Limit Control Range` above the boost target: the ramp starts below the limit value, so
  normal boost already causes cut (section 2).
- Shift light or shift RPM inside the range below the RPM limit: cut before the driver shifts (section 2). The help
  wants the limit above the shift RPM values [help: shift_light_pwm].
- `Hard Limit` = `OFF` with a low `End Cut`: the engine runs through the limit (section 2).
- `Start Cut` and `End Cut` far apart with a narrow range: the cut oscillates instead of settling.
- GP RPM Limit for oil pressure with the help's `Activation Delay` 3 s on an engine that lives at high RPM (section 5).
- GP RPM Limit axis on a sensor whose `Error Value` is in the healthy range (section 15).
- A lean protection table built with the sign of `Lambda Target Error` reversed (section 14).
- `Ignition Switch` function set to an input that is not wired: permanent Engine Kill (section 8).

## 18. Not documented

| Open point | What would settle it |
| --- | --- |
| How cuts from several sources combine (highest or sum) | Log two limits active at once with different cut values |
| The values forced when `Advanced Mode` is off | Turn it on in PCLink on a fresh basemap and read them |
| Default limits in the sample maps (`.pclx` and `.pcl5` cannot be read here) | Tuner opens the map in PCLink |
| Under Voltage threshold and its action | Log with a bench supply |
| Rotary Oil Pump limit RPM | Bench test, or ask Link |
| `Shut Down Voltage` range, default and delay | Read the setting in PCLink |
| Hysteresis of the limits (only decay times are described), and the cylinder order in `Constant` mode | Log and scope around the limit |
