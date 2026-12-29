# Link G4X and G5: log diagnosis, running engine, part 2 (throttle, idle, VVT, trigger, driveline, sensors)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Electronic throttle faults and limp behaviour
- 2. Idle hunting, stall on return to idle
- 3. VVT not following its target
- 4. Misfire and trigger errors at speed
- 5. Gear shift cut
- 6. Launch and anti-lag
- 7. Traction control and torque reduction
- 8. Fuel pressure and injector duty
- 9. Voltage and sensor faults
- 10. CAN values that go stale
- 11. What the log cannot show
- 12. Flaws to look for
- 13. Not documented

Read [log-diagnosis.md](log-diagnosis.md) sections 1 to 4 first: method, what the log holds, oddities, which function was
in control. The tables are diagnostic reasoning built on the subject files named in each section; the subject file wins.

## 1. Electronic throttle faults and limp behaviour

Channels: `APS (Main)`, `APS (Sub)`, `TPS (Main)`, `TPS (Sub)`, `E-Throttle 1 Target`, `E-Throttle 1 Motor DC`,
`TPS/Target Error Accumulator`, `TPS Error Accumulator`, `APS Error Accumulator`, `Aux 9/10 Supply`, `5V Out`,
`E-Throttle Limit`, `Fault Codes`. Log the accumulators: they show the approach to a fault before the code.

| Pattern | Meaning | Look at |
| --- | --- | --- |
| Ceiling 1800 RPM, plate at rest, pedal without effect | Shut down; it lasts until a power cycle or mode change, also after the codes are cleared | the first accumulator or duty that reached its limit |
| `TPS/Target Error Accumulator` rises in steps, falls back | Plate slower than the target | gains, supply, friction |
| `E-Throttle 1 Motor DC` at a clamp, plate not moving | Jam, open motor circuit, no bridge supply | `Aux 9/10 Supply`, codes 69 to 71 |
| Main and Sub agree at small opening, part above about 65% | Sub range setting | `TPS (Sub) 100%`, `APS (Sub) 100%` |
| Sub or main jumps to an end value | Signal or `Error High` / `Error Low` | codes 78, 79, 85, 86 |
| `5V Out` low, all position signals move | Shared sensor supply | codes 72, 74 |
| Target itself low at full pedal | Not the motor: table, torque axis, torque trim | `E-Throttle 1 Active Table`, `Trq. Red. Ethrottle Trim` |
| TPS off target only at idle | By the help, idle control owns the plate and the target shows the table (next row) | section 2 |
| Target moves at constant pedal | Idle offsets, trims or a torque axis. One G5 log shows a startup ramp in it | [log-diagnosis-start.md](log-diagnosis-start.md) section 9 |

Healthy reference: in ECU Log 2024-03-22 11;20;32 am.llg5 the plate trails a fast step by up to 10% and the target
accumulator peaks at 6 [web: sample-ecu-log-llg5]. Short lag is normal; a peak of tens of percent is lost margin.
Wrong if: the RPM ceiling is there but `E-Throttle Limit` is inactive. Then it is another limit. Codes:
[fault-codes.md](fault-codes.md) section 8. Details: [ethrottle.md](ethrottle.md) sections 10 to 12 and 18.

## 2. Idle hunting, stall on return to idle

Channels: `Idle Status`, `Ignition Idle Status`, `Idle Target`, `Idle Position`, `Idle Base Position`,
`Idle Ignition Angle`, `Ignition Angle`, `Engine Speed`, `MAP`, `Lambda 1`, `CL Lambda  Fuel  Corr.`, `% Fuel Cut`,
`% Ignition Cut`, `APS (Main)` or `TPS (Main)`, `AC Request`, fan and `In Driving Gear`, `Batt Voltage`.

Find what leads the RPM swing:

| Leads or swings | Meaning | Setting | Wrong if |
| --- | --- | --- | --- |
| `Idle Position` | Air integral | `Integral Gain`, `Deadband` | Swing stays in open loop |
| `Idle Ignition Angle` between its clamps | Ignition loop | `Proportional Gain`, `Derivative Gain` | Swing stays with it off |
| `CL Lambda  Fuel  Corr.` | Lambda loop at long delay | `RPM Lockout Low` or `Update Rate Table` | Trim still |
| `% Fuel Cut` toggles | Overrun cut inside the idle range | `Overrun Deactivation RPM Table` | Cut 0 |
| `% Ignition Cut` above 0 | Cyclic idle or a limit, not idle control | [log-diagnosis.md](log-diagnosis.md) section 5 | - |
| `Idle Status` toggles | A lockout flickers; the dashpot restarts | `APS/TPS Lockout`, `RPM Lockout` | One state throughout |
| Nothing the ECU commands | Mixture, leak, cam, table steps between idle cells | fuel and ignition cells | - |

In the idle sample the plate stands still (13.6 to 13.8%) while `Ignition Angle` works between 8.3 and 22.8 deg
against RPM of 898 to 1023, low RPM with more advance [web: sample-ecu-log-llg5]. That is ignition holding the
idle, not a fault [assumed].

| Stall on return | Meaning | Setting |
| --- | --- | --- |
| RPM falls through the target, `Idle Status` still `Hold - Throttle Open` or `RPM Lockout` | Idle control never took over | lockouts; `RPM Lockout` differs by mode, [idle.md](idle.md) section 3 |
| Status right, `Idle Position` too small at entry | No air reserve on entry | `Dashpot Offset`, hold and decay times, base table |
| Fuel cut ends close to idle, RPM keeps falling | Fuel returns too late | `Overrun Deactivation RPM Table`, higher by ECT |
| Lean at the return | Wall film after the cut | [log-diagnosis.md](log-diagnosis.md) section 7 |
| `Idle Position` at `Min Clamp`, RPM high | Extra air; the ECU has no authority | leak, throttle stop |
| Dip with `AC Request`, fan or gear | Offset missing or late. Only the **largest** offset is applied | [idle.md](idle.md) section 4 |
| Dip in RPM with `Trig1 Err Counter` step | Trigger, not idle | section 4 |

## 3. VVT not following its target

Channels per cam: `Inlet Bank 1 Position`, `Target`, `Solenoid`, `Signal`, `Sys Status`, `Err Counter`;
`Oil Pressure`, `Oil Temperature`, `ECT`, `Batt Voltage`, `Trig1 Err Counter`.

| Pattern | Meaning | Setting | Wrong if |
| --- | --- | --- | --- |
| `Sys Status` not `Active` | Lockout, signal error, or a cam test left on. The target has no effect | `RPM Lockout`, `ECT Lockout`, `Startup Lockout`, `Cam Angle Test` | Status `Active` in the same rows |
| Position at rest, solenoid at its clamp | Supply, output, oil, lock pin | `PWM Output`, `Min & Max DC Clamp` | Position moves with a duty step |
| Runs to the stop and stays | Base duty wrong or duty direction reversed | `Base Duty Cycle` | It holds with zero I at base duty |
| Steady swing | Loop gain or signal delay | `Proportional Gain`, `Integral Gain`, `Filter` | Swing stays at fixed duty: oil or signal |
| Good warm, poor cold | Clamp cells for low ECT, or cold gain | `Min & Max DC Clamp`, `Cold Temperature Gain Compensation` | Same at both temperatures |
| Position jumps, `Err Counter` rises | Signal, not control | `Active Edge`, `Tooth Count`, `Tooth Offsets` | Counter still |
| All cams off by the same amount | Reference moved without a new `Calibrate` | `Trigger Offset`, `Tooth Offsets` | One bank only |
| Target beyond the travel | Table: exhaust numbers are normally 0 to negative | target tables | Lobe centre references in use |

Loss of cam control changes airflow, so a lambda error that begins with a change of `Sys Status` is a cam problem.
Details: [vvt.md](vvt.md) sections 3, 4, 9, 12 and 13.

## 4. Misfire and trigger errors at speed

The ECU has no misfire channel in the references. Build the case from `Engine Speed ROC`, `Lambda 1`, both cuts,
`Dwell Time`, `Trig1 Err Counter`, `Trigger 1 State`, `Batt Voltage`, `Injector Duty Cycle`, `MAP`.

| Pattern | Meaning | Setting or part | Wrong if |
| --- | --- | --- | --- |
| RPM dips, lambda spikes lean, cuts 0, counter still | Misfire: ignition energy, plug, mixture | dwell table, plug gap, fuel cell | Counter steps at the dips |
| Worse with MAP, `Dwell Time` as planned | Spark demand above what the coil gives | gap, coil, then dwell | Smaller gap changes nothing |
| `Dwell Time` falls at high RPM | Not enough time between events (distributor, wasted spark) | `Ignition Mode`, dwell table | Dwell constant |
| Counter steps, `Engine Speed` 0 or a spike in one row | Tooth count lost | `Trigger 1` settings | Counter still |
| Counter steps at one RPM every time | Wheel gap shape, sensor saturation, arming cell | arming table, wheel | Random RPM |
| Counter steps with load on coils or a pump | Interference | shield, ground, then `Trigger Filtering` | Same with the load off |
| Counter steps at lift or shift | Trigger 2 close to a tooth, moving wheel | sensor position, `Sync Tooth` | Steady state too |
| Feels like a limiter, cuts 0 | Trigger loss | as above | A cut above 0 |

- Healthy: `Trigger 1 State` 7 nearly always, with rare 8, 9 and 11, in the missing tooth samples
  [web: sample-ecu-log-llg5]. State 8 alone is no fault there.
- The value of `Trig1 Err Counter` is history; the step and its RPM are the evidence. It also rises for trigger 2
  faults. Next evidence is a scope capture at that RPM: [trigger-2.md](trigger-2.md) sections 1 to 5.

## 5. Gear shift cut

Channels, 200 Hz or more: `Gear Shift Status`, `Gear Shift Count`, `Gear Shift Last Shift Period`, both cuts,
`Gear`, barrel voltage, `GearShift RPM Target`, `GearShift RPM Target Error`, `Engine Speed`, `TPS (Main)`,
`Gear Shift Throttle Target`.

| Pattern | Meaning | Setting |
| --- | --- | --- |
| Request active, status stays `Waiting` | Request shorter than the validation | `Start Shift Validation Time` |
| Status is a lockout | The setting of that name | [gearshift.md](gearshift.md) section 5 |
| Status shifts, no cut | Table 0 in that cell, or cell 0 used because gear detection is off | `Dog Unload Cut Severity`, `Main Shift Cut` |
| Cut present, drum does not move | Unload too short or weak, or lever force too low | `Dog Unload Duration`, `Dog Unload Cut Severity` |
| Period always the maximum duration | The next gear is never "reached" | `Next Gear reached Voltage Margin`, gear voltages |
| RPM far below target at engagement | Main cut too strong or long | `RPM Match Limit Table`, or `Main Shift Cut` with the limiter off |
| Count rises without a request | Noisy request input | `Start Shift Validation Time`, force threshold |
| Stays at `Re-Activation Timeout` | The request input never goes inactive | input, lever force `Offset` |
| Long cut after engagement | Slow return, or decay of a limiter reached in the shift | `Torque Reintroduction Duration`, `Cut Decay Time` |

Wrong if: `RPM Limit` or `Launch Limit` was active in the same rows. A clutch switch that also serves launch can
bring the launch limit into every shift. More: [gearshift.md](gearshift.md) section 15,
[gearshift-2.md](gearshift-2.md) section 10.

## 6. Launch and anti-lag

Channels: `Launch Control Status`, `Launch Limit` (state and RPM), `Launch Ignition Trim`, `Launch Fuel Trim`,
`Driven Wheel Speed` (Link: the **unpowered** wheels), `TPS (Main)`, the activation input, `Anti-Lag Status`, both
cuts, `MAP`.

| Pattern | Meaning | Setting |
| --- | --- | --- |
| Limit value above 0, status not active | Input on, but time, speed or throttle condition missing | `Arming Time`, `Disarming Speed`, `TPS Activation` |
| Status active, no cut at launch RPM | Launch limiter off, or RPM still below the ramp | launch `Limit Mode` |
| Launch holds about 200 RPM under the number | The ramp lies below the limit | `Limit Control Range` |
| Drops out while the car stands | `TPS (Main)` too low, often closed by torque reduction | `TPS Activation` |
| Never drops out while rolling | `Driven Wheel Speed` stays 0 | speed source, `Disarming Speed` |
| Bog after release, cut fading | Decay | launch `Cut Decay Time` |
| RPM holds, no boost | Retard or fuel not applied: read the trims and `Ignition Angle` | launch trim tables |
| `Armed:AL Active` at wide throttle, power low | Anti-lag tables not 0 there | `Anti-Lag Ign Retard Table`, cut tables |
| Anti-lag never starts | Not armed, or RPM and throttle conditions not met | `AL Enable RPM`, `AL Enable TPS`, `TPS Hysteresis` |
| No overrun fuel cut | Normal while anti-lag is active | - |

Wrong if: a flag other than launch (512) or anti-lag (16, 32768) is set in the same rows. Conditions:
[motorsport.md](motorsport.md) sections 1, 2, 6 and 9.

## 7. Traction control and torque reduction

Channels: `Traction Status`, `Slip`, `Traction Target Slip`, `Driving Wheel Speed`, `Driven Wheel Speed`, the four
wheels, `Torque Management Status`, `Estimated Torque`, `Modified Possible Torque` (older logs
`Modified Torque Request`), `Torque Reduction Ignition Trim`, `Torque Management Cut %`,
`Torque Management Boost Trim`, `Trq. Red. Ethrottle Trim`.

| Pattern | Meaning | Setting |
| --- | --- | --- |
| Wheelspin, status a lockout | That condition blocks | `RPM Lockout`, `TPS Low Lockout`, `Speed Lockout`: [traction.md](traction.md) section 4 |
| Status `Off: Torque Module` | Torque management is off | `Torque Management Mode` |
| Status `Active`, torque management `Inactive` | Request above `Estimated Torque`: the estimate is too low | `Estimated Torque multiplier`, `Load (Abs) at Idle` |
| Torque management active, only retard moves | No cut allowed | `Cut Mode`, `Trq. Red. Max Ignition Trim` |
| Slip always 0 or negative | Speed sources swapped, or on one axle | speed sources |
| Intervention without spin | One wheel spikes, tyre size offset, target too low | `Slip Threshold Table` |
| Slip settles a little above target | Normal without an integral part | `Proportional Gain` |
| Power returns late | One of three rates | `Torque Recovery Rate`, `Boost Recovery Rate`, `E-Throttle Recovery Rate` |
| Cut, but `Traction Status` is `Ready` | Another function | [log-diagnosis.md](log-diagnosis.md) section 5 |

Wrong if: `Estimated Torque` is 0 or drifts at steady load: the torque model is not set up, so no torque-based
reading holds. In Traditional fuel mode do not trust it ([torque.md](torque.md) section 3).

## 8. Fuel pressure and injector duty

Channels: `Fuel Pressure`, `MGP`, `Differential Fuel Pressure`, `FP Speed`, `Injector Duty Cycle` (and `(Sec)`),
`Injection Actual PW`, `Engine Speed`, `Batt Voltage`, `Fuel Calculation`, `Fault Codes`.

| Pattern | Meaning | Wrong if |
| --- | --- | --- |
| `Fuel Pressure` - `MGP` falls with fuel flow | Pump, filter, line, voltage at the pump | Falls with RPM at no load too |
| It falls with boost only, flow small | Regulator reference or returnless system | Difference constant |
| `Differential Fuel Pressure` constant | Proves nothing unless `Fuel System Type` is `FP Sensor` or the mode is Traditional | - |
| Falls at once with `Batt Voltage` | Electrical supply | Voltage steady |
| `FP Speed` at its maximum, pressure falling | Pump at its limit or clamp | Duty below the clamp |
| Duty over 90%, lambda leans with RPM | Injector time used up | Pressure falls at the same point: fix that first |
| Direct injection: `DI Fuel Pressure Target Error` positive and growing, `DI Fuel Pump Flow Percentage` at 100 | High pressure pump at its limit, weak lift supply or wrong pump angle; code 118 (low pressure) | Flow percentage has reserve |
| `DI Driver 1 DCDC%` (also 2, 3) near 100 | Boost converter load; at 100 the injectors stop | Load stays low |
| Code 122, moderate steady duty | `Accel Fuel` peak or a low threshold | Duty over the threshold for 200 ms (the fault list says 100%, [fuel-2.md](fuel-2.md) section 8) |

Settings: `Fuel System Type`, `Base Fuel Pressure` ([fuel.md](fuel.md) section 4), pump mode, `Min DC Clamp`,
`Max DC Clamp`, `Fuel Pressure Target Table` ([outputs-functions-2.md](outputs-functions-2.md)),
`Injector Duty Cycle Fault Value`, DI pump ([fuel-extra-2.md](fuel-extra-2.md)).

Duty check, sequential four-stroke: `Injection Actual PW` x RPM / 1200 ([fuel-2.md](fuel-2.md) section 8). The
sample engine holds 385 to 404 kPa `Fuel Pressure` up to 6175 RPM; at wide throttle (MAP about 92 kPa) it averages
about 12 kPa less than at idle vacuum [web: sample-ecu-log-llg5]. Without a boost log this says nothing about
reserve.

## 9. Voltage and sensor faults

| Pattern | Meaning | Next |
| --- | --- | --- |
| Several analog channels step together, `5V Out` moves | Shared 5 V supply or ground | [fault-codes.md](fault-codes.md) section 13 |
| One channel steps to a constant, its pin status `Fault` (3 [assumed]) or a code | `Error Value` in use; every table on that axis follows it | [sensors.md](sensors.md) section 5 |
| Channel dead but no code | Error limits at the rail, or an open wire inside the limits | pin voltage `An Volt n` |
| Pin voltage moves, value constant | Function has another source or an error value | source setting |
| `Batt Voltage` falls with RPM or fans | Alternator, belt, wiring; dead time grows and dwell changes | [fuel-2.md](fuel-2.md) section 4 |
| `Voltage Limit` active, both cuts 100 | Over voltage kill | [protection.md](protection.md) section 7 |
| All voltages 0, outputs `Off` | USB power only | `Ignition Power` |
| Temperature jumps by tens of degrees in one step | Electrical, or removed log time | markers |

Wrong if: the raw pin voltage and the calibrated value agree with the calibration table. Then the sensor chain is
right and the reading is real. In a CSV the pin channel shows its use in the name, for example `An Volt 3 - MAP`.

## 10. CAN values that go stale

| Seen | Meaning |
| --- | --- |
| `CAN An n`, `CAN Freq n` or `CAN TC n` falls to exactly 0 | No message for 2 s: the value is **not** held |
| `CAN DI n` = 3 | `Fault`, the same timeout; 2 = never received since power-up |
| Constant value, alive bus | Sender still transmits an old number; the ECU cannot tell |
| Flicker between two values | Two sources write one channel |
| `Bus Off`, `Error Passive`, error counters move | Bus fault; two buses share the channel names in the CSV |
| Errors 0, value missing | ID, format or stream |

So a stale value lasts at most about 2 s, then becomes 0 and passes through the calibration of the sensor using it.
A lost CAN pressure can therefore look like a real drop and trigger a limit. Check that all channels of the same
sender fall in the same row. If only one falls, the sender is alive and the reading may be real. No fault code
reports a dead bus as such: [can.md](can.md) sections 8 to 11 and 15.

## 11. What the log cannot show

| Question | Why not | What would show it |
| --- | --- | --- |
| Real spark angle | The log has the command | Timing light |
| That an injector, coil or solenoid worked | Status and pulse width are commands | Output test, current clamp, lambda per bank |
| Shape and margin of the trigger signals | Only the counter and state are logged | Trigger scope, [trigger-2.md](trigger-2.md) section 3 |
| Which cylinder misfired | One lambda per bank, no misfire channel | EGT per cylinder, plugs |
| Which limiter cut, if no status was logged | Only percentages | `Limits Flags Word` |
| Settings and tables | Not in the file | Tune, `.lte`, screenshots |
| Real pressure or speed beyond a sensor's range | Clipped | Bigger sensor |
| Short events between samples | Rate | ECU log at 500 Hz or more |
| Anything during a pause or an open trigger scope window | ECU logging stops | Start conditions, [logging.md](logging.md) section 3 |
| Leak, compression, wrong cam timing | Only their effect | Mechanical test |

Say "the log is consistent with" for these, never "the log shows".

## 12. Flaws to look for

Errors of reading, each seen to be possible in the samples or following from the sections above:

- `Lambda Avg` 0 taken as rich; the target error then equals the target.
- Code in `Fault Codes` taken as present now, or only one of several rotating codes reported
  ([log-diagnosis.md](log-diagnosis.md) section 3).
- Limiter named from the cut percentage alone ([log-diagnosis.md](log-diagnosis.md) section 5).
- Fuel corrected from samples with a cut, a cold controller, or active trims ([log-diagnosis.md](log-diagnosis.md)
  section 6).
- Delay or rate computed across `Record Resume`.
- Status 2 read as "active", although it means `Off` for limits and pins.
- Column found by name although names occur twice (`MAP Limit`, `An Volt n`): use the unit row,
  [logging-2.md](logging-2.md) section 1.
- PC log in psi compared with an ECU log in kPa, or MAP with a gauge target.
- `Driven Wheel Speed` taken for the powered axle.
- `Ignition Angle` of two logs compared without knock trims.

## 13. Not documented

- How cuts of several functions combine, so shares cannot be assigned ([protection.md](protection.md) section 18).
- State numbers of most longer lists in a CSV.
- Whether trims (knock, closed loop) are held or reset in a lockout. Log them through one.
- When an entry leaves `Fault Codes` by itself; one sample keeps it for at least 24 s after the sensor recovered.
