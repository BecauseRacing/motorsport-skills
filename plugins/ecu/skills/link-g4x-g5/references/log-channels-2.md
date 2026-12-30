# Link G4X and G5: log channels, part 2 (ignition, limits, inputs, outputs, triggers)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Ignition
- 2. Engine protection: cut, kill, limit states
- 3. Limits Flags Word
- 4. Auxiliary outputs
- 5. Closed loop stepper, fans, timers
- 6. DI fuel pump control
- 7. GP H-Bridges
- 8. Digital inputs
- 9. Ethanol sensor status
- 10. Analog inputs: pins and states
- 11. Analog inputs: named values
- 12. Lambda controller status
- 13. ADIO
- 14. Triggers: values
- 15. Triggers: Trigger 1 State
- 16. Math
- 17. Flaws to look for
- 18. Not documented

Units, state numbers in CSV files and sign rules: [log-channels.md](log-channels.md). "(csv)" marks a unit known only
from a sample export [web: sample-pc-log-csv].

## 1. Ignition

Source of this section: [help: ignition_runtimes]. Trims are in degrees BTDC: positive advances, negative retards.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Ignition Angle | deg BTDC | Angle **before** individual cylinder and knock trims: table + all other trims, or an angle set directly by a function (idle, launch, anti-lag) |
| Ignition Table 1 & 2 | deg BTDC | Value of each table |
| Dwell Time | ms | **Measured** dwell, not the table value |
| 4D & 5D Ignition Trim | deg | Trim of the 4D and 5D tables |
| ECT Ignition Trim | deg | Coolant temperature trim |
| IAT Ignition Trim | deg | Air temperature trim |
| Trailing Split | deg | Rotary: negative = trailing spark after the leading spark, positive = before |
| Idle Ignition Angle | deg BTDC | Angle asked by idle ignition. While idle ignition is active it **replaces** the calculated angle |
| ITrim Cylinder #1-12 | deg | Individual cylinder trim, by cylinder in every ignition mode. Without full sync it can be half an engine cycle out |
| Overrun Ignition Trim | deg | Degrees retarded during overrun fuel cut |
| Limit Ignition Trim | deg | Trim from an active limit or from torque management. Goes into `Estimated Torque` |
| Gear Shift Ignition Trim | deg | Trim from gear shift control |
| Launch Ignition Trim | deg | Trim from launch control. With `Launch Ignition Retard Mode` = `Degrees Absolute` it is the angle itself and replaces the calculated angle |
| Anti-Lag Ignition Trim | deg | `Anti-lag Ign Trim` on the anti-lag page [help: antilagruntimes]; [log-channels-3.md](log-channels-3.md) |
| Torque Reduction Ignition Trim | deg | See [log-channels-3.md](log-channels-3.md); feeds `Limit Ignition Trim` [help: torque_management_runtimes] |
| Transient Ignition Trim | deg | From the `Transient Ign Retard Table` [help: transientignitionretard] |
| Max Ignition (Status) | - | Active = angle is clamped at `Maximum Advance` |

- `Limit Ignition Trim` and `Launch Ignition Trim` do not add up: the "greater" one is applied. The help does not
  say what greater means for negative (retard) trims; log both and `Ignition Angle`.
- Real spark angle of cylinder n = `Ignition Angle` + `ITrim Cylinder n` + the `Knock I-Trim Cyl X` of its allocation: that
  number counts knock table allocations, not cylinders ([knock.md](knock.md) section 11).
- `Ignition Table 1 & 2 (Status)`: `OFF` not active; `Active` gives the base angle. In `Interpolate Between` mode
  both are active.

## 2. Engine protection: cut, kill, limit states

Source of this section: [help: limit_runtimes]. Setting details: [protection.md](protection.md).

`% Fuel Cut` and `% Ignition Cut` (help: "Percentage Fuel & Ignition Cut"), unit %: the cut now applied, calculated
from all active limits. They are the only place where a gear shift cut is visible [help: gear_shift_runtimes].

`Engine Kill Status` (log: `Engine Kill`) - a 100% fuel and ignition cut:

- `Inactive` - not active
- `Active` - engine kill is applied
- `Off` - not set up
- `Fault` - engine kill had a fault

It is invoked by: Stop Switch, Starter Motor Control (Start/Stop or Touch Start modes), Ignition Switch, ECU Hold
Power, Anti-Theft, Over Voltage Limit. An inactive `Ignition Switch` input kills the engine, so an unused function must be `OFF` or
`Always On` [help: switch-functions]. `Throttle Safety` also applies it [help: analog_runtimes].
Rotary Oil Pump Stepper and E-Throttle faults apply an engine **limit**, not an engine kill.

`Limit Status`, one shared state list:

| State | Meaning |
| --- | --- |
| Inactive | Limit on, not acting |
| Active | Limit acting |
| Off | Limit not turned on |
| Activation Delay | Condition is met, waiting for the `Activation Delay` time |
| Cut Decay Time | Condition is gone, cut and trims are being removed |
| Startup Lockout | Waiting for the startup lockout time |

It applies to: RPM Limit, MAP Limit, Speed Limit, GP RPM Limit 1&2, Voltage Limit, Under Voltage Limit, Launch
Limit, Cyclic Idle Limit, AntiLag Ignition Cut, E-Throttle Limit, Rotary Oil Pump Limit, Overrun Fuel Cut, Traction
Limit. Three log headings differ: `Under Voltage`, `Anti-lag Cut`, `Overrun Fuel Cut Status` [web: sample-pc-log-csv].
The `Closed Loop Stepper Limit` status serves the rotary oil pump and stepper idle controllers.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| RPM Limit, MAP Limit (value) | rpm, pressure | The value the ECU limits to now. The cut begins **below** it: limit minus `Limit Control Range` [help: limiting_system] |
| RPM Limit Active Table, MAP Limit Active Table | - | Table in use with `Dual Tables` on. From G4X 6.24.370 / G5 7.1.370 [help: ecu_firmware_version_information] |

`Speed Limit Switch`: `Inactive` no speed limit applied; `Limit 1` limits to the Speed Limit 1 value; `Limit 2` to
the Speed Limit 2 value. With both active the lower value applies.

## 3. Limits Flags Word

One number, sum of the bits, meant for CAN; 1 = active [help: limit_runtimes].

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

Example: 2050 = 2048 + 2 = GP RPM Limit 1 and MAP Limit. Engine kill, gear shift cut, power management cut and
torque management cut have no bit.

## 4. Auxiliary outputs

Source of sections 4 to 7 unless marked: [help: auxiliary_output_runtimes].

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Aux 1-10, Aux Inj 1-8, Aux Ign 1-8 Duty Cycle | % | Duty of the pin. Only PWM functions show a value; injection, ignition and simple switching show 0 |
| Aux 1-10, Aux Inj 1-8, Aux Ign 1-8 Frequency | Hz | The same rule |
| Aux 1-16, Aux Injector 1-8, Aux Ignition 1-8, Virtual Aux 1-8 Status | - | See the states below |
| Alt Control Target | V | From the `Alternator Control Target Table` |
| Alt Control Error | V | Target - battery voltage. 0 when not used or engine not running |
| ECU Hold Power | - | States below |
| FP Speed | % DC | Duty of the fuel pump output in `Open Loop`, `Closed Loop` and `Three Speed PWM Module` modes |
| Fuel Pressure Target | pressure | Target of closed loop pump control; 0 in all other modes |

Log headings [web: sample-pc-log-csv]: status `Aux n`, `Inj n`, `Ign n`, `Virtual Aux n`; duty and frequency `Aux n Duty`,
`Aux n Freq` and likewise for `Inj` and `Ign`, with the pin function behind them (`Aux 3 Duty - Boost Control`).

Output status (a PWM, injection or ignition pin counts as active while duty is above 0; a switched pin while it is
in its `Active State`):

- `Inactive` - set up, not active
- `Active` - active
- `Off` - not set up
- `Fault` - on Aux 11-16 possible when `Open Circuit Detection` is on; on all other pins the driver reports a
  hardware problem. H-bridge fault texts: [log-channels-5.md](log-channels-5.md)

States of `ECU Hold Power` [help: ecu_hold_power]: `OFF` not used; `Inactive` used, ECU powered normally with the ignition
switch on; `Active` relay held on after ignition off, the shut-down sequence runs.

The help names Aux 1-16, Inj 1-8 and Ign 1-8. The config file also has duty and frequency for Aux 11-16, Inj 9-12
and Ign 9-12, see [log-channels-5.md](log-channels-5.md).

## 5. Closed loop stepper, fans, timers

- `CL Stepper Position`, %: position of the closed loop stepper or rotary oil pump in its full range.
- `Timer 1-4`, s (csv): current time of each timer.
- `Engine Fan 1-3 Output`: `Inactive` set up, not active; `Active`; `Off` not set up. The parameter file has
  `Engine Fan 1 Status` [pclink: DefaultParameterConfig.rtcr], the sample export `Engine Fan 1 Output`
  [web: sample-pc-log-csv].

`CL Stepper Status`:

| State | Meaning |
| --- | --- |
| Off | Function not turned on |
| Fully Open | Calibration mode. The help text says "fully closed" here |
| Fully Closed | Calibration mode. The help text says "fully open" here |
| Active | Moving to a new position |
| Hold | At the target position |
| Fault | Operation fault. In `Rotary Oil Pump` mode this applies an engine limit |
| No Feedback Selected | No position feedback analog input chosen |

The two calibration states have crossed descriptions in the help. Trust the state name [assumed: move the stepper by
hand in calibration mode to confirm].

## 6. DI fuel pump control

| Runtime | Unit | Meaning |
| --- | --- | --- |
| DI Fuel Pressure, DI Fuel Pressure 2 | pressure | High pressure rail. 2 is used with `Dual Pumps` = `Separate Fuel Rails` |
| DI Fuel Pressure Target | pressure | Current target |
| DI Fuel Pressure Target Error, DI Fuel Pressure 2 Target Error | pressure | Target - actual |
| Base Pump Control effort | % (assumed) | From the `Base Pump Control Effort Table` |
| Pump Control Effort Trim | % (assumed) | From the `Pump Control Effort Trim Table` |
| DI Fuel Pump Flow Percentage, DI Fuel Pump 2 Flow Percentage | % | Base effort + trim + PI output, as share of the maximum pump flow |

With `Spill Valve - Normally Open` or `Spill Valve - Normally Closed` pump types the pressure value updates at a constant rate with the
engine stopped, and in step with pump control when it runs. Range up to 50,000 kPa from G4X 6.26.11 / G5 7.3.11
[help: ecu_firmware_version_information].

## 7. GP H-Bridges

X is 1 or 2.

| Runtime | Unit | Meaning |
| --- | --- | --- |
| GP H-Bridge X Position | % | 0-100, from the feedback source and the `Fully Closed` / `Fully Open` settings. Open loop: 0 holding closed, 100 holding open, 50 while moving |
| GP H-Bridge X Target | % | 0-100, from the target table |
| GP H-Bridge X Motor DC | % | Negative closes, positive opens. 0 whenever the bridge is disabled (enable input, `When Stalled`, fault). Use it to fill the feed forward table |
| GP H-Bridge X Error Accumulator | % | Rises while position minus target is above 6% (help wording; both signs [assumed]), else falls. Speed set by `Fault Delay` |

At 100% with the mode On, the fault is thrown and the bridge stays off until: an ECU power cycle, or the enable
input goes inactive, or the engine stops with `When Stalled` = `Off`, or the mode is changed.

## 8. Digital inputs

Source of sections 8 and 9 unless marked: [help: digital_input_runtimes].

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Digital Input 1-11 Status | - | `Inactive`, `Active`, `Off` (not set up). A PWM or frequency input shows Active with any changing signal |
| DI 1-11 Duty Cycle | % | Only for PWM or frequency functions (ethanol, turbo speed, wheel speed), else 0 |
| DI 1-11 Frequency | Hz | The same rule |
| GP Frequency 1-4 | Hz | Frequency of the input |
| GP Speed 1-4 | speed unit | Calibrated speed |
| GP RPM 1-4 | rpm | Rotational speed |
| Turbo Speed | x1000 rpm | Impeller speed: 120 means 120,000 rpm |
| Timer 1-4 | s (csv) | Current timer time |

Switch functions with `Inactive` / `Active` / `Off` (`Off` = input not set up): `Brake NC`, `Brake NO`,
`Clutch Switch`, `Fault Code Clear Switch`, `GP Input 1-8`, `Ignition Switch`, `Log Marker`, `Neutral/Park`,
`Oil Level Switch`, `Oil Pressure Switch`, `Power Steer Switch`, `Start Position`, `Stop Switch`,
`Throttle Safety Switch`.

- Log headings [web: sample-pc-log-csv]: `DI n`, `DI n Duty`, `DI n Freq`; `Clutch`, `Stop`, `Oil Level`,
  `Log Marker Status` for the switch functions of those names.
- `Oil Pressure Switch` **Active = pressure too low**. With `Engine Running Time` above the startup lockout setting it
  throws fault code 68; the engine speed must also reach `Min RPM` [help: switch-functions].
- `Neutral/Park` is Active when its source is active, or, with the source `Off`, when `Gear` is Neutral or Park. The
  gear rule came with G4X 6.30.2 / G5 7.7.2 [help: ecu_firmware_version_information].
- `Stop Switch` Active applies an engine kill [help: switch-functions].

## 9. Ethanol sensor status

| State | Meaning |
| --- | --- |
| Inactive | Set up, not active |
| Active | Working |
| Off | Not set up |
| Fault | Outside the range the calibration allows (fault code 3) [help: digital_input_runtimes, ecu_fault_codes] |
| Startup Lockout | `Ethanol Sensor Lockout Time` since ECU start has not passed |
| Max DC Clamp | Injector duty is above `Injector DC Clamp` |

## 10. Analog inputs: pins and states

Source of sections 10 to 12 unless marked: [help: analog_runtimes].

- `ANT1-4 and ANV1-16 (Voltage)`, V: voltage at the pin. Export heading `An Temp n` and `An Volt n`
  [web: sample-pc-log-csv]. Fault codes exist up to `An Volt 23` [help: ecu_fault_codes].
- `ANT1-4 and ANV1-16 (Status)`:
  - `Inactive` - only when the pin is used as a digital input: set up, not active
  - `Active` - working
  - `Off` - not set up
  - `Fault` - outside the analog error settings (`Error High`, `Error Low`)
- For a CAN analog that already carries the final value, use `Calibration None`.

## 11. Analog inputs: named values

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Acceleration X, Y, Z | g | `Longitudinal (X) Acceleration`, `Lateral (Y) Acceleration`, `Vertical (Z) Acceleration`; a 2023 log has `Lateral (X)` and `Longitudinal (Y)`, see [log-channels.md](log-channels.md) section 4. Braking is negative longitudinal; vertical reads 1 g at rest when zeroed [help: accelerometer] |
| Altitude | m (csv) | From `BAP`, assuming 101.3 kPa at sea level; weather moves it up to +/-200 m |
| Ambient Temperature | temp | - |
| BAP | pressure, absolute | Used for `MGP` and `Altitude` |
| Battery Voltage | V | Main supply into the ECU; log heading `Batt Voltage` [web: sample-pc-log-csv, sample-ecu-log-llg5] |
| Brake Pressure | pressure | - |
| ECT | temp | Used by fans, purge, boost, protection, fuel, ignition, idle, VVT |
| Exhaust Pressure | pressure, **gauge** | 0 = atmosphere, negative = vacuum. Constant minus `BAP` in the sample CSV [web: sample-pc-log-csv], see [lambda.md](lambda.md) section 5. Corrects built-in and Link CAN Lambda readings |
| Fuel Level | selected unit | - |
| Fuel Pressure | pressure | Input to modelled fuel |
| Fuel Temperature | temp | From its own input or from the ethanol sensor |
| GP Analog 1-4 | calibration unit | - |
| GP Pressure 1-4 | pressure | - |
| GP Temp 1-4 (log: `GP Temperature 1`) | temp | - |
| GP Rotary Switch 1-4 | integer | Switch position |
| IAT | temp | - |
| Lambda 1 & 2 | Lambda or AFR | See [log-channels.md](log-channels.md) |
| Lambda 1 & 2 Temperature (log: `Lambda 1 Temperature.` with a dot, `Lambda 2 Temperature` without) | temp | Sensor temperature, only with an internal controller or Link CAN Lambda. LSU 4.9 works at 780 deg C |
| Mass Air Flow | g/s | Measured air mass; can be the load |
| MAP | pressure, absolute | - |
| MAP Delta | kPa/100ms | Rate of change of MAP |
| MGP | pressure, gauge | MAP - BAP |
| Oil Pressure | pressure | - |
| Oil Temperature | temp | - |
| Pre-Throttle Pressure | pressure | From G4X 6.30.2 / G5 7.7.2 [help: ecu_firmware_version_information] |
| Throttle Differential Pressure | pressure | Pre-throttle pressure - MAP |
| TGV Bank 1&2 | % (csv) | TGV position |
| TPS (Main) | % | 0 closed, 100 open |
| TPS Delta | %/100ms | Rate of change of TPS (Main) |

`Throttle Safety`: `Inactive` on, throttle working properly; `Active` the sensor reports an error with the throttle and
**engine kill is on**; `Off` turned off.

## 12. Lambda controller status

`Lambda 1 & 2 Status`, set only by an internal wideband controller or a Link CAN Lambda:

| State | Meaning |
| --- | --- |
| OFF | Control turned off |
| Disabled / Diagnostics | On, but stopped by an error, or the engine is not running with `Run When Stalled` = No |
| Initialising | Testing and configuring the control hardware |
| Diagnostics | Testing sensor wiring before running the sensor |
| Calibration | Measuring for error correction, with the calibration resistor of the sensor |
| Heating | Controlled heating |
| Operating | At temperature. **Only now is the lambda value valid** |

`Lambda 1 Error`, `Lambda 2 Error` hold `OFF`, `OK` or a code 2-54: see [fault-codes.md](fault-codes.md).
Observed in ECU Log 2024-03-22 (Voodoo Pro, 7.2.5): the status runs 1, 2, 4, 5, 6 and `Lambda 1` is 0 until 6, which fits
this list counted from 0 [web: sample-ecu-log-llg5].
A wideband with its own controller on an analog input shows `OFF` here and has no validity flag besides the analog
error limits.

## 13. ADIO

Source of this section: [help: adio_runtimes]. Fault codes for ADIO pins: [fault-codes.md](fault-codes.md).

| Runtime | Unit | Meaning |
| --- | --- | --- |
| ADIO X Voltage | V | Pin voltage as switched input, analog input or unused pin; 0.00 when used as output. **Tops out at 5 V** even with 12-14 V on the pin |
| ADIO X (Status) | - | States below |
| ADIO X Freq | Hz | PWM outputs only |
| ADIO X Duty | % | PWM outputs only |

`Inactive` set up, not active (digital input or output); `Active` as input or output; `Off` not set up; `Fault` outside
the analog error settings (analog input only).

## 14. Triggers: values

Source of sections 14 and 15 unless marked: [help: trigger_runtimes].

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Engine Cycle Count | cycles | Full firing cycles: two crank turns on a four stroke, one on a two stroke or rotary. Stops at 60000 |
| Engine Running Time | s | Stops at 60000 s |
| Engine Speed | rpm | An erratic value points to a trigger problem |
| Engine Speed ROC | rpm/s | Rate of change |
| Trigger 1 Error Counter (log: `Trig1 Err Counter`) | count | May rise at the start of cranking. A rise at any other time: configuration, wiring or sensor |
| Trigger 1 Signal Status, Trigger 2 Signal Status (log: `Trig1 Signal`, `Trig2 Signal`) | - | `No` no signal; `Yes` signal present |
| Engine Rotation Direction (log: `Rotation Direction`) | - | `Forwards`, `Reverse`. Only on certain Link Powersport plug-in ECUs |

`Trig 1 Error Counter` on the generic dash CAN stream is limited to 0-255 [help: device_specific_can_informatio].

## 15. Triggers: Trigger 1 State

The number is the position in the help list, from 0 [assumed: it fits four sample logs]. Seen: 0-4, 7, 8 and 12 in the CSV
[web: sample-pc-log-csv]; 0, 2, 5, 6, 7, 8, 9 and 11 in the ECU logs of a Voodoo Pro, where 5 and 6 come at the
start of cranking with `Engine Speed` already above 0 [web: sample-ecu-log-llg5]. 10 and 13 to 23 have not been seen.

| No. | State | Meaning |
| --- | --- | --- |
| 0 | Idle | No triggers, engine stalled |
| 1 | Blank Time | Got a tooth, waits before looking for more (sensor on a tooth edge, rocking engine) |
| 2 | Blank Teeth | Starts counting teeth |
| 3 | First Tooth | Starts to calculate speed |
| 4 | Second Tooth | Speed calculated |
| 5 | Test Gap | Looks for a trigger 1 gap (multi/missing) |
| 6 | Verify Gap | Found a suspected gap, checks it (multi/missing) |
| 7 | Counting | Counts teeth from the last sync point |
| 8 | Counting Timeout | Trigger 1 teeth stopped while counting. Also occurs right after `Tooth After Gap` in multi/missing mode, where it is normal |
| 9 | Tooth Before Gap | Counted round to the gap (multi/missing) |
| 10 | Extra Tooth | As `Tooth After Gap`, for modes with extra teeth |
| 11 | Tooth After Gap | Gap confirmed, count resets (multi/missing) |
| 12 | Tooth After Sync | The same for modes without missing teeth |
| 13 | Verify Double Gap | Two gaps in a row |
| 14 | Tooth in Double Gap | Tooth between two consecutive gaps |
| 15 | Tooth After Double Gap | Tooth after two consecutive gaps |
| 16 | Start Counting | Sync on complex patterns |
| 17 | Count Small | Complex patterns |
| 18 | Count Large | Complex patterns |
| 19 | Count Medium | Complex patterns |
| 20 | Test Wide Tooth | As `Test Gap`, wide tooth |
| 21 | Test Narrow Tooth | As `Test Gap`, narrow tooth |
| 22 | Count Narrow Teeth | Complex patterns |
| 23 | Start Counting Large | Sync on complex patterns |

States 0-6 mean no sync yet, even with a speed on display. A running engine that falls back to them lost sync [assumed].

## 16. Math

`Math Block Output 1-8` (log: `Math Block 1 Output` [web: sample-pc-log-csv]): result of each math block.
Decimals and label come from the block settings
[help: math_runtimes], so a heading may also be the label the tuner typed [assumed].

## 17. Flaws to look for

- Spark angle judged from `Ignition Angle` alone while `Knock I-Trim` or `ITrim Cylinder` is not zero (section 1).
- `Launch Ignition Trim` read as an offset when the retard mode is absolute (section 1).
- `% Ignition Cut` above 0 while no limit status and no flag is set: look at gear shift, power management and torque
  management, which have no bit in the flags word (sections 2 and 3).
- `RPM Limit` value above the speed where the cut starts reported as a limiter fault: the control range lies below the
  limit (section 2).
- Status `Activation Delay` read as "limit working": there is no cut yet (section 2).
- Lambda used for tuning while `Lambda 1 Status` is not `Operating` (section 12).
- ADIO voltage flat at 5.00: the pin may see 12 V (section 13).
- `Trigger 1 Error Counter` rising with the engine running, `Counting Timeout` between correct counts on a pattern
  without missing teeth (sections 14, 15).
- `An Volt` status 3 or `Fault` on a sensor that the function still seems to use: check what error value the
  function falls back to, see [sensors.md](sensors.md).
- `Exhaust Pressure` compared with absolute `MAP` (section 11).

## 18. Not documented

- Whether GP Pressure is gauge or absolute: the page says only "pressure"; the calibration decides [assumed].
- Averaging time of `Engine Speed ROC`, `MAP Delta` and `TPS Delta`.
- Which event sets `Engine Kill Status` = `Fault`.
- Units of `Base Pump Control effort` and `Pump Control Effort Trim`; the sum rule suggests %.
- A separate state for "limit reached but cut 0%". Watch the cut percentage, not the status, to measure severity.
