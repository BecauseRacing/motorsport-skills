# Link G4X and G5: tuning workflow, first contact to finished tune

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How the agent works with a tune it cannot open
- 2. Getting the data out of PCLink
- 3. Rules for every iteration
- 4. Job file and proposal format
- 5. The stages at a glance
- 6. Stages 0 to 4: intake to first start
- 7. Stages 5 to 8: fuel, lambda, light-load spark, idle
- 8. Stages 9 to 12: protection, throttle, boost, knock and high load
- 9. Stages 13 to 15: cold work, functions, hand-over
- 10. Red flags in a tune

The agent reads, calculates and proposes. The tuner connects PCLink, edits, drives and decides. Enter at the
engine's present stage, but check the exit line of every earlier one: a fuel table tuned on wrong dead times or a
wrong trigger offset is tuned twice. A new engine starts in [base-map.md](base-map.md). Who decides what inside the
ECU: [control-logic.md](control-logic.md). From a symptom in a log to its cause:
[log-diagnosis.md](log-diagnosis.md).

## 1. How the agent works with a tune it cannot open

`.pclx` and `.pcl5` files are encrypted. Never claim to have read one. What the agent sees comes from:

| Source | Gives | Does not give |
| --- | --- | --- |
| `.lte` table exports | Axes and all cells of one table | Table name, unit, firmware ([pclink-2.md](pclink-2.md) section 1) |
| Log (`.llg5`, `.llgx`, or CSV) | What the engine did; pin functions in the channel names of a CSV | Settings and tables |
| Compare view, screenshots | Settings with names, units and differences | Anything not on the picture |
| Values read out | One setting | Its neighbours: ask for the unit and the mode setting too |

So keep a **settings list** in the job file: each value with its unit, who gave it, when, and whether it was
stored. Mark what was never seen as unknown. A review that lacks a setting says so; it does not assume a default,
because the help prints almost none.

## 2. Getting the data out of PCLink

Give the tuner the path, not only the name.

| Wanted | Path in PCLink |
| --- | --- |
| Firmware version | `Help > ECU Information` [help: firmware_version] |
| One table as a file | Right click the table, `Import/Export > Export to File` [help: importing_and_exporting_tables]. Ask for `.lte` ([pclink.md](pclink.md) section 13); put table name and units in the file name |
| One table as text | Right click, `Import/Export > Export to Clipboard`; it brings the axes [help: importing_and_exporting_tables] |
| Log as CSV | `Logging > Export`: `Full Log`, `CSV`, `File Time`, `Device Information` [help: exporting_logged_data] |
| ECU log | `ECU Controls > ECU Log File Download` or `D` ([logging.md](logging.md) section 5) |
| What changed between two tunes | Connect or open the first, then `File > Compare` and choose the second; `File > Compare Close` ends it [help: compare_base_map] |
| Maxima, limit counters, starts, stores | `ECU Controls > Show ECU Statistics` or `Ctrl + D` [help: ecu_statistics] |
| Fault codes | Runtimes `Fault Codes` and `Fault Code Count`, Event Log with `E` ([fault-codes.md](fault-codes.md) section 1) |
| All live values | `F12` or `R`, one tab per group; opened offline, the values of the last connection ([pclink.md](pclink.md) section 11) |
| Pins and their users | `Auxiliary Outputs`, `Digital Inputs`, `Analog Inputs`: `Output Pins` and `Input Pins` |
| Notes in the tune | Memo with `Ctrl + M` ([pclink.md](pclink.md) section 11) |
| Trigger picture | `ECU Controls > Trigger Scope`, `Capture`, `Save` ([logging.md](logging.md) section 12) |

- The native log is the better source: it has every channel in base units with its own time stamps. The CSV follows
  the display units ([logging-2.md](logging-2.md)).
- `Current Zoom` exports only what is on screen; ask for `Full Log` [help: exporting_logged_data].
- Whole tune at once: the pages of the shipped `New Tuning Layout` ([pclink-2.md](pclink-2.md) section 2), one
  screenshot per page, or Compare against the sample map the tune came from.

Scripts:

| Command | Use |
| --- | --- |
| `link_log.py info`, `channels`, `pins` | First look at any log: ECU, length, rates; channels with units; pin functions |
| `link_log.py stats`, `show`, `events` | Ranges, values over time, cuts, resyncs and state changes |
| `link_log.py ve` | Lambda against target sorted into table cells |
| `link_log.py trims`, `knock` | Closed loop trims by RPM and load; knock counts, levels and trims per allocation |
| `link_log.py clipped` | Sensors stuck at the end of their range |
| `link_log.py decode` | State numbers, fault codes and `Limits Flags Word` to text |
| `link_table.py show`, `diff`, `apply`, `interp` | Read, compare, change an `.lte`; value at one operating point |
| `link_can.py decode`, `summary`, `layout`, `conflicts` | CAN captures and stream layouts |

No `.lte` written by a script has been imported into PCLink so far. Let the tuner import the first one **offline**
and check the axes and the corner cells, because an online import writes to the ECU at once.

## 3. Rules for every iteration

1. **One question per log.** Agree what it must show, the channels and the rates before the run.
2. **One subject per change.** Fuel, or spark, or idle, or boost.
3. **Judge the data before the engine**: `link_log.py info`, `channels`, `events`. Sync loss, invalid lambda,
   voltage dips and cuts look like fuelling faults.
4. **Match log and tune.** A log holds no settings. Ask for the tune state of that moment, and check one table
   output in the log against the exported table with `link_table.py interp`. If they differ, the export is not the
   tune that ran, or another table was active.
5. **Fix the cause, not the cell.** Leaks, fuel pressure, plugs, ground, sensor calibration come before tables.
6. **Small steps** [assumed: working values]: fuel 10% per pass, 15% at idle and cruise on a new map; spark 1 to 2
   degrees below peak torque load and 1 degree at high load; boost target 10 to 20 kPa; gains 20 to 30%.
7. **The way back is ready.** Edits act at once and are lost at key off until `F4`; a Store cannot be undone except
   from a file ([pclink.md](pclink.md) section 4). So: `F2` with a new number **before** the change, `F4` only when
   the change is kept.
8. **State what you do not know.** [control-logic.md](control-logic.md) section 17 lists what the vendor leaves
   open.

Logging rates ([logging.md](logging.md) sections 2 to 4):

- A PC log has one rate for all channels, 40 Hz as shipped, about 60 Hz at best. Good for steady state fuel, idle
  and warm-up. An ECU log takes up to 250 channels, up to 1 kHz each, and must be set up first.
- Use an ECU log for knock, triggers, cuts, shifts, tip-in, throttle faults and boost spikes. Working values: 500
  to 1000 Hz for speed, MAP, cuts, knock level and throttle; 100 Hz for lambda, pulse width, ignition angle,
  pressures, duty; 20 to 50 Hz for states and trims; 1 to 5 Hz for temperatures.
- Download before the next session: a full memory overwrites the oldest data.
- An ECU log has gaps at each `Record Resume` that the time axis does not show. Do not calculate across them.

**Core set, in every log:** `Engine Speed`, `MAP`, `MGP`, `BAP`, `TPS (Main)`, `ECT`, `IAT`, `Batt Voltage`,
`Lambda 1` (or `Lambda Avg`), `Lambda 1 Status`, `AFR/Lambda Target`, `Injection Effective PW`,
`Injector Duty Cycle`, `Ignition Angle`, `% Fuel Cut`, `% Ignition Cut`, `Trig1 Err Counter`, `Fault Code Count`,
and both axis channels of every table under work. With e-throttle also `APS (Main)` and `E-Throttle 1 Target`. The
stages below name only what comes on top.

## 4. Job file and proposal format

Keep `tuning-journal.md` beside the tuner's files and update it at every step, so that another session can go on.
Keep names, plates, VINs, serial numbers and passwords out of it.

```
# <project>
ECU: model / G4X or G5 / firmware | PCLink version | tune protected y/n
Started from: sample map name, or customer tune
Engine facts (source: measured, data sheet, told, guessed): capacity, cylinders, firing order, injectors
  (flow at which pressure, dead time source), fuel system type, fuel and stoich, coils, trigger mode, cams,
  MAP sensor, wideband
Agreed limits: rpm, MAP kPa abs, lambda at load, duty, oil and fuel pressure
Display units on the tuner's PC: pressure, lambda or AFR, temperature
Verified on the engine: base timing (date, light, rpm), MAP = BAP key-on, fuel pressure, cam calibration
Settings seen: | Setting | Value and unit | Source | Date | Stored |
Never seen: ...
Stage:
| # | Tune file | Change | Why | Log | Result | Next |
```

**Proposal**, the only thing the agent hands back for a change:

| Setting or table | Where | Old | New | Reason |
| --- | --- | --- | --- | --- |
| `Fuel Table 1`, X `Engine Speed`, Y `MGP` kPa | 3500 to 4500 RPM, 20 to 60 kPa | 62.0 to 66.5 | +4.4% | Lambda 0.94 at target 0.90, 212 samples, no trims |

- Name cells by axis **values**, never by position. Give an operation PCLink has: `%`, `*`, `+`
  ([tables.md](tables.md) section 15).
- Add: which neighbours to smooth; what must be on or off while testing; the next log and its channels; what result
  would prove the change wrong; the file to go back to.
- For many cells deliver an `.lte` made by `link_table.py apply` **and** the printed difference.

## 5. The stages at a glance

| Stage | Purpose | Main references |
| --- | --- | --- |
| 0 Intake | Versions, files, facts, limits | [base-map.md](base-map.md), [firmware-versions.md](firmware-versions.md) |
| 1 Configuration and inputs | The tune describes this engine; every sensor reads true | [sensors.md](sensors.md), [hardware.md](hardware.md) |
| 2 Outputs and throttle, engine still | Every output proven, throttle calibrated | [outputs.md](outputs.md), [ethrottle.md](ethrottle.md) |
| 3 Trigger and base timing | Clean sync, timing seen with a light | [trigger.md](trigger.md), [trigger-2.md](trigger-2.md) |
| 4 First start | Runs, timing confirmed warm | [base-map.md](base-map.md) section 8 |
| 5 Fuel model and steady-state table | Lambda meets target | [fuel.md](fuel.md), [lambda-2.md](lambda-2.md) |
| 6 Closed loop lambda | Small trims, no oscillation | [lambda.md](lambda.md) |
| 7 Light-load spark, cams | Torque where knock is unlikely | [ignition.md](ignition.md), [vvt.md](vvt.md) |
| 8 Idle | Stable with every load | [idle.md](idle.md) |
| 9 Protection | Limits set and seen working | [protection.md](protection.md) |
| 10 Transients | Clean tip-in and lift-off | [fuel-start-transient.md](fuel-start-transient.md) |
| 11 Knock detection | Knock told apart from noise | [knock.md](knock.md) |
| 12 Boost and high load | Fuel, boost, then spark in steps | [boost.md](boost.md) |
| 13 Cold and hot start | Start tables, warm-up | [fuel-start-transient.md](fuel-start-transient.md) |
| 14 Functions | Launch, shifts, traction, CAN | [motorsport.md](motorsport.md), [gearshift.md](gearshift.md) |
| 15 Hand-over | Final review | section 10 |

Fix the cam targets, or tune VVT, before the fuel table: a cam step moves airflow. Fill dead times before any
table.

## 6. Stages 0 to 4: intake to first start

### Stage 0. Intake
- **Ask**: ECU model, `Help > ECU Information`, PCLink version, memo text, the tune's origin, a log if one exists,
  the questionnaire of [base-map.md](base-map.md) section 1.
- **Firmware**: list the actions between the version the tune was made on and the one in the ECU
  ([firmware-versions.md](firmware-versions.md) section 3). Any tune last timed below G4X 6.20.15 needs the timing
  light, whatever the trigger mode.
- A tune under password shows no settings; ask who holds it ([pclink.md](pclink.md) section 7).
- **Exit**: versions known, facts listed with source, unknowns listed, a numbered file saved.

### Stage 1. Configuration and inputs
- **Verify**: `Number of Cylinders`, `Engine Type`, `Firing Order Table`, `Custom TDC`
  ([ignition-2.md](ignition-2.md) section 1); `Injection Mode`, `Fuel Equation Mode`, `Equation Load Source`
  ([fuel-2.md](fuel-2.md) section 1, [fuel.md](fuel.md) sections 2 and 3).
- For each sensor: `Source`, `Calibration`, `Error Low`, `Error High`, `Error Value` ([sensors.md](sensors.md)
  sections 2 and 5).
- **Key-on record**, engine stopped, powered through the main pins: `MAP` within 1 kPa of `BAP`
  [help: map_sensor_calibration]; `MGP` 0; `ECT` and `IAT` near ambient; `Fuel Pressure` against a gauge; `5V Out`
  about 5 V; `TPS (Main)` 0 to 100; every switch on the `Digital` tab.
- MAP reads right at key-on and wrong under boost when the slope is wrong: the calibration only shifts an offset
  ([sensors-2.md](sensors-2.md) section 3).
- **Exit**: no fault codes, every used input seen moving, unused functions `OFF`.

### Stage 2. Outputs and throttle, engine still
- Test each output with `Test On` or `Test PWM` at 10 Hz [help: input_and_output_setup], set it back, and look at
  `Active State`. `Injector Test` and `Ignition Test` work at 0 RPM only and follow the drive reallocation
  ([fuel-2.md](fuel-2.md) section 11, [ignition-2.md](ignition-2.md) section 11).
- **Cable throttle**: `ECU Controls > TPS Setup` [help: tps_setup]; another page puts it under `Options`
  [help: tps_calibration].
- **E-throttle**: `Setup Mode`; `APS Calibration`; `TPS Calibration`; loop gains
  ([ethrottle.md](ethrottle.md) section 16); `On`; store [help: tps_calibration].
  Then sweep the pedal and log `APS (Main)`, `APS (Sub)`, `TPS (Main)`, `TPS (Sub)`,
  `E-Throttle 1 Target`, `E-Throttle 1 Motor DC` and the three error accumulators at 100 Hz or more.
- **Good log**: main and sub stay within 6% over the whole travel, accumulators near 0, motor duty clear of the
  clamps ([ethrottle.md](ethrottle.md) sections 6 and 10).
- **Exit**: `E-Throttle Mode` is `ON`, not `Setup Mode`; no test mode left on.

### Stage 3. Trigger and base timing
- `Injection Mode` to `OFF` in `Fuel > Fuel Setup > Fuel Main`, then store, so that a power dip does not bring fuel
  back; then `Triggers > Calibrate > Set Base Timing` [help: trigger_calibration].
- **Verify**: `Trigger Mode` first, because changing it resets the rest; tooth settings, edges, pull-ups, arming
  table, `Sync Mode` against the engine page ([trigger.md](trigger.md) sections 2 to 6, [engines.md](engines.md)).
- **Record**: a Trigger Scope capture while cranking, and a log with `Trig1 Signal`, `Trig2 Signal`,
  `Trigger 1 State`, `Trig1 Err Counter`, `Engine Speed`, `Batt Voltage`.
- **Good log**: steady cranking speed, counter still after the first turn, `Batt Voltage` well above 7 V on G4X
  ([hardware.md](hardware.md) section 7). `link_log.py events` lists counter steps and speed zeros.
- **Exit**: the light shows the locked angle; `Ignition Delay` set; `Done`, store; `Injection Mode` back on.

### Stage 4. First start
- Steps, checks and the temporary fuel aids: [base-map.md](base-map.md) section 8.
- **Exit**: warm, oil pressure confirmed, base timing repeated at 2000 to 4000 RPM [help: trigger_calibration], and
  `Injector Flow @ Rated Pressure` **back at its true value** if it was used to add fuel
  [help: first_time_startup].

## 7. Stages 5 to 8: fuel, lambda, light-load spark, idle

### Stage 5. Fuel model and steady-state table
Order from the vendor [help: fuel_tuning_procedure], with the checks of [fuel.md](fuel.md) section 9:

1. Corrections off, zero or known. Closed loop off. Cams fixed.
2. Real targets in `AFR/Lambda Target Table`.
3. Finish `Charge Temp Approximation Table` first; a later change needs a new fuel table.
4. Then by mode:

| | `Traditional` | `Modelled`, `Modelled - Multi Fuel` |
| --- | --- | --- |
| Before | Decide `Open Loop Lambda Correction` and `Charge Temp Correction` now | Capacity, flow with its rated pressure, `Fuel System Type`, `Base Fuel Pressure`, fuel data |
| Scale | `Master Fuel Trim` 0, then `Master Fuel` so that mid load sits near 50 | No scale. Constant error everywhere = wrong data, not VE |
| Then | Idle about 20 to 30, full power about 75 to 85 (vendor's typical numbers) | `Fuel Charge Cooling Coefficient` with the 1.0 and 0.90 swap ([fuel.md](fuel.md) section 4) |
| Dead times | Always | Always, first |
| Multi fuel | - | First fuel at blend 0, second at 100 ([fuel-extra.md](fuel-extra.md) section 1) |

5. Dead time check: steady warm engine, load the electrical system, watch lambda while `Batt Voltage` falls
   [help: first_time_startup]. Lambda moving lean as voltage falls means that the table is too flat.
6. Tune the cells: Quick Tune while holding load, Mixture Map or `link_log.py ve` from logs, Quick Trim for runs
   that cannot be held ([lambda-2.md](lambda-2.md) section 1).

- **Log on top**: `Fuel Table 1` (value and status), `Injection Actual PW`, `Injection Deadtime`,
  `Charge Temperature`, `Fuel Pressure`, `Differential Fuel Pressure`, every percent trim, `TPS Delta`. Steady
  state: 20 to 40 Hz is enough. Modelled: also `Air per Cylinder Estimated` and `Fuel per Cylinder`.
- **Filter**: `Lambda 1 Status` operating, `% Fuel Cut` 0, `Accel Fuel` 0, small `TPS Delta`, ECT past warm-up.
  Shift lambda earlier by the exhaust delay.
- **Good log**: several visits per cell with the same error, or in a sweep one steady hold of about 3 s per cell;
  `Lambda Target Error` scattered around 0; pulse width above the `Min Effective Pulse Width`; duty with reserve.
- **Hand back**: new cell = old x measured / target x (1 + closed loop trims), valid only with no other percent
  trim active; the full rule is in [fuel.md](fuel.md) section 1.
  The same error in all cells: check the lambda reading first, then correct `Master Fuel` or the injector data
  ([lambda-2.md](lambda-2.md) section 8).
- **Exit**: within about 2% [assumed: working value] in every steady cell reached; neighbours smoothed; cells never
  visited marked in the job file.

### Stage 6. Closed loop lambda
- **Verify**: `Lambda Mode` = `Auto Mode (Wide Band)`, bank source and injector allocation,
  `Startup Timer Lockout`, ECT, MAP, RPM and TPS lockouts, `Trim Limit Max` and `Min`, `Update Rate Table`
  ([lambda.md](lambda.md) sections 7 to 9). Long term trims to 0 after every new fuel table.
- **Log on top**: `CL Lambda Status 1`, `CL Lambda Fuel Corr.`, `CL Lambda LT corr.`, bank 2 as well,
  `Exhaust Pressure`.
- **Good log**: status alternates between `Increase Fuel` and `Decrease Fuel`, trims a few percent, no fixed
  rhythm. A clamp status means that the table or the sensor is off by more than the limit. Two banks running
  to opposite limits are swapped.

### Stage 7. Light-load spark, cams
- **Verify**: which function owns the angle ([control-logic.md](control-logic.md) section 6), `Maximum Advance`,
  `Spark Edge`, dwell against the coil data, 4D, 5D and `Dual Table Mode`.
- VVT: `Calibrate` after the offset is right; target reached, `Err Counter` still ([vvt.md](vvt.md) sections 7 and
  13). Then repeat stage 5 where the cam moves.
- **Log on top**: `Ignition Table1`, every ignition trim, `Max Ignition`, `Dwell Time`, cam position and target.
- **Exit**: `Ignition Angle` minus table equals the sum of the logged trims in all rows.

### Stage 8. Idle
- Open loop first, always; closed loop after it ([idle.md](idle.md) section 14); idle ignition last [assumed].
- **Verify**: `RPM Lockout` in the sense of the active mode, clamps with room above the highest cell, 0% target at
  0% pedal with e-throttle, `Idle Load Trims` only in `Traditional`.
- **Log on top**: `Idle Status`, `Idle Position`, `Idle Base Position`, `Idle Target`, `Idle Target Error`,
  `Ignition Idle Status`, `Idle Ignition Angle`, AC request, fan, `In Driving Gear`. 20 to 40 Hz.
- Runs: 60 s steady; each load alone on and off; a blip; a lift from 3000 RPM; later a cold start.
- **Good log**: `RPM Target` most of the time, `Idle Position` clear of the clamps, idle ignition near its own
  target.
- **Hand back**: base cells from settled `Idle Position`, one offset per load. Only the largest active offset
  counts; `Engine Fan Initial Offset` comes on top ([idle.md](idle.md) section 4).

## 8. Stages 9 to 12: protection, throttle, boost, knock and high load

### Stage 9. Protection
Before the first full-load run. Functions and gaps: [protection.md](protection.md) sections 1 and 14.

- **Verify**: `Limit Mode` really cuts (not `OFF` or `Disabled`); RPM limit with its range below the number;
  `MAP Limit` in **absolute** pressure, above target plus overshoot plus `Limit Control Range`; oil pressure
  through a `GP RPM Limit`; `Error Value` of each sensor used.
- There is no built-in lean, EGT, oil pressure or fuel pressure cut. Build what the owner wants and list what is
  not covered.
- **Prove each limit** with a low temporary value at light load, log its status and the cut, then restore the
  value. Log on top: `RPM Limit`, `MAP Limit`, `GP RPM Limit 1`, `GP RPM Limit 2`, `Limits Flags Word`,
  `Oil Pressure`. ECU log, 100 Hz or more.
- **Good log**: cut starts at limit minus range, settles inside the range, decays over `Cut Decay Time`.
- **Exit**: every limit seen acting once; the restored values read back.

### Stage 10. Transients
- **Order**: dead times and fuel table, then `Wall Wetting Compensation`, then `Accel Sens. Table`, then
  asynchronous injection ([fuel-start-transient.md](fuel-start-transient.md) section 8). Then overrun cut, section
  9 there.
- **Log on top**: `Accel Fuel`, `TPS Delta`, `MAP Delta`, `Overrun Fuel Cut Status`, `Overrun Ignition Trim`. ECU
  log, 100 Hz, steps of different size at two speeds.
- **Good log**: no lean peak at the start of the opening and no rich tail after it; `Accel Fuel` 0 at steady
  throttle; fuel back before the speed reaches the idle target.

### Stage 11. Knock detection
- Setup order: [knock.md](knock.md) section 13. Log first with `Ignition Retard Limit` 0 and safe timing.
- **Verify**: filter for the bore, window plus retard limit shorter than the firing interval, threshold filled for
  the **active mode family**, `RPM High Lockout` above the rev limit. Once the threshold is filled, the retard
  limit must leave 0, which is also its default.
- **Log on top**: `Knock System Status`, `Knock Threshold`, `Knock Level Global` or `Normalised`,
  `Knock Level Detected`, all `Knock Table X Counter` and `Knock I-Trim Cyl X`. ECU log, 500 Hz or more for levels.
- **Good log**: `Active` over the whole load range, levels clear of the threshold, counters still.

### Stage 12. Boost and high load
1. Minimum boost first: 0% duty must give spring pressure; if not, `Active State` or hoses ([boost.md](boost.md)
   section 11). Compare with `Boost Mode` open loop and the duty table at 0.
2. Lambda at that load, then the duty table row by row, then closed loop with soft gains ([boost.md](boost.md)
   sections 6 and 15).
3. Raise the target 10 to 20 kPa at a time. At each step: fuel, then spark, then the next step.
4. Injector duty, `Fuel Pressure` minus `MGP`, `MAP Limit` margin and knock counters decide whether the next step
   is allowed.

- **Log on top**: `Boost Status`, `Boost Target`, `Boost Target Error`, `WGate DC`, `Boost Base DC`, the P, I and D
  parts, `Fuel Pressure`, the knock channels of stage 11, `IAT`, `Exhaust Pressure`. ECU log, 100 Hz and more.
- **Good log**: target within a few kPa in stage 3, integral small, duty clear of the clamps, lambda on target with
  no step at the staging or boost onset, no counter steps.
- Peak load and speed must lie inside the axes of fuel, ignition, target, boost and dead time tables.
- With e-throttle: full pedal must give the target the tuner expects, also near the rev limit; torque based tables
  may stop below 100% on purpose ([torque.md](torque.md) section 7).

## 9. Stages 13 to 15: cold work, functions, hand-over

### Stage 13. Cold and hot start
- `Run When Stalled` = `Yes` for the session, `No` afterwards. Tune warm-up, then post-start, then crank and prime
  ([fuel-start-transient.md](fuel-start-transient.md) section 6). One cold soak gives one column.
- **Log on top**: `Prime Fuel`, `First Crank Prime`, `Crank Enrich`, `Post Start Enrich`, `Warm Up Enrichment`. For
  ECU logging a virtual aux that is always on as `IO On` catches the cranking ([logging.md](logging.md) section 3).
- **Good log**: fires in the first turns, no dip past 400 RPM or at the end of the decay, warm-up 0 at normal
  temperature. Repeat hot, with a heat soaked `IAT`.

### Stage 14. Functions
Set up one at a time, each with its own log, after the engine is right without it.

| Function | Needs first | Check in the log |
| --- | --- | --- |
| Launch, anti-lag | RPM limit; free-wheel speed for `Disarming Speed` | Statuses, `Ignition Angle`, cuts, the `TPS (Main)` rows actually used ([motorsport.md](motorsport.md)) |
| Gear shift | Gear detection, else only cell 0 works | `Gear Shift Status`, cuts, RPM target error at 500 Hz or more ([gearshift.md](gearshift.md) section 15) |
| Torque management, traction | Modelled fuel, finished tune, both speed sources | `Driver Torque Request` (2023 CSV: `Torque Request`) = `Estimated Torque` with no request ([torque.md](torque.md) section 11, [traction.md](traction.md) section 13) |
| Nitrous, power management, race timer | Speed or race timer source, stage lockouts | Stage status, trims, lambda ([motorsport-2.md](motorsport-2.md)) |
| Flex fuel | Two complete fuels at blend 0 and 100 | `Multi Fuel Blend`, `% Ethanol`, sensor status ([fuel-extra.md](fuel-extra.md)) |
| Automatic gearbox | Shifter position, speed source and ratios, torque management for torque limits | `Gear`, `Target Gear`, converter slip ([transmission.md](transmission.md) sections 2, 4, 7 and 12) |
| CAN devices, dash, PDM | Bus layout without duplicate IDs: `link_can.py conflicts` | [can.md](can.md) sections 15 and 16 |

### Stage 15. Hand-over
1. Go through section 10 once more with fresh screenshots.
2. Restore every temporary value: injector flow, `Run When Stalled`, limits, `Setup Mode`, test modes, zeroed
   corrections, `Master Fuel Trim`, `Ignition Retard Limit`.
3. `Clear Trim Tables` state decided; knock and long term trims looked at **before** the Store.
4. Clear fault codes and statistics, drive, read both again.
5. `F4`, power cycle, reconnect, Compare against the saved file: no differences means that the ECU holds what the
   file says.
6. Hand over: tune file, CAN File if one is used (it is not in the tune), last good log, the job file, the list of
   unvisited cells and of protections that do not exist.

## 10. Red flags in a tune

Concrete contradictions to look for in any Link tune. Each is explained in the section named.

| Look at | Red flag | Reference |
| --- | --- | --- |
| **Base** | Trigger offset not checked since an update past 6.20.15, or after a `Trigger Mode` change | [trigger.md](trigger.md) sections 2 and 10 |
| | `Trig1 Err Counter` rises while running | [trigger-2.md](trigger-2.md) section 1 |
| | `Direct Spark` or `Sequential` with a sync mode that gives 360 degrees | [trigger.md](trigger.md) sections 1 and 5 |
| | Arming table flat, or taken from peak to peak voltage | [trigger-2.md](trigger-2.md) section 9 |
| **Sensors** | `MAP` differs from `BAP` at key-on; `Error Value` in the healthy range of a protection sensor | [sensors.md](sensors.md) section 7, [protection.md](protection.md) section 15 |
| | `Lambda Avg` used on an axis or for a protection without handling 0 | [lambda.md](lambda.md) section 1 |
| **Fuel** | Fuel table load axis `MAP` with `Load=MAP` | [fuel.md](fuel.md) section 11 |
| | `Injector Flow @ Rated Pressure` not the data sheet value, or rated pressure from another figure | [fuel.md](fuel.md) section 6, [fuel-2.md](fuel-2.md) section 3 |
| | VE far above 100 on a naturally aspirated engine in a modelled mode | [fuel.md](fuel.md) section 11 |
| | `Fuel System Type` not `FP Sensor` although a sensor is fitted | [fuel.md](fuel.md) section 4 |
| | Short pulse adder equal to the help's ID1000 example with other injectors; dead times flat over voltage | [fuel-2.md](fuel-2.md) section 14 |
| | `Traditional` with `Open Loop Lambda Correction` `OFF` and a target table used to change the mixture | [fuel.md](fuel.md) section 11 |
| | `Warm Up Enrichment` above 0 when hot; IAT correction on top of charge temperature | [fuel-start-transient.md](fuel-start-transient.md) section 11, [fuel.md](fuel.md) section 5 |
| | Logged peak load or RPM beyond the last row or column | [tables.md](tables.md) section 2 |
| **Lambda** | Closed loop at a clamp; long term trims not 0 after a new table; both banks on `Lambda Avg`; a lockout that covers the range where the tuner expects closed loop (for example `TPS Low Lockout` above idle throttle) | [lambda.md](lambda.md) sections 8 and 13 |
| | Overlay entered in AFR size with lambda units | [lambda.md](lambda.md) section 6 |
| **Spark** | `Dual Table Mode` = `Overlay Table` with a full timing map in table 2 | [ignition.md](ignition.md) section 6 |
| | ECT or IAT trim in `3D Table` with RPM and load axes: a hidden second map | [ignition.md](ignition.md) section 15 |
| | `Maximum Advance` far above the plan, or below table values | [ignition.md](ignition.md) section 15 |
| | `Spark Edge` against the igniter type | [ignition.md](ignition.md) section 10 |
| **Knock** | Mode on, `Ignition Retard Limit` 0; `Gain Channel` 0; threshold left from the other mode family | [knock.md](knock.md) section 16 |
| | `RPM High Lockout` below the rev limit | [knock.md](knock.md) section 7 |
| **Idle** | `RPM Lockout` kept from open loop after a change to closed loop, or the reverse | [idle.md](idle.md) section 3 |
| | `Max Clamp` at the highest base cell; idle timing edited in the ignition table with idle ignition on | [idle.md](idle.md) section 18 |
| **Throttle** | `Setup Mode` in a tune that is driven; 0% pedal row above 0% with idle on the throttle; `Error High` below what a Toyota sub track reaches | [ethrottle.md](ethrottle.md) sections 7 and 19 |
| | `Overall Torque Request` on the throttle axis with torque management off | [torque.md](torque.md) section 9 |
| **Boost** | Target typed as gauge; duty table rows do not span the trimmed targets; `Stage 3 ON` above `Stage 2 ON` | [boost.md](boost.md) section 19 |
| **Limits** | `Limit Mode` = `Disabled`; `MAP Limit` as gauge, or closer to the target than overshoot plus range | [protection.md](protection.md) section 17 |
| | Fault code thresholds 56, 62, 68 or 122 taken for a cut | [protection.md](protection.md) section 13 |
| | Lean protection table built with the sign of `Lambda Target Error` reversed | [protection.md](protection.md) section 14 |
| **Speeds** | `Driving` and `Driven` sources swapped | [chassis.md](chassis.md) section 2 |
| **Launch** | Trim present, `Limit Mode` off; `Degrees Absolute` with numbers made for `Degrees` | [motorsport.md](motorsport.md) section 15 |
| **Outputs** | `Test` left on; PWM load on a pin without a flywheel diode; `Driver Type` High Side with `Active State` Low | [outputs.md](outputs.md) section 10 |
| **File** | The file differs from the ECU; CAN devices without a saved CAN File | [pclink.md](pclink.md) section 16 |

How to work through it: one Compare against the sample map or the last good file first, then the mode settings of
each function, then the tables that are active, then the log. An entry without data is reported as "not seen".
