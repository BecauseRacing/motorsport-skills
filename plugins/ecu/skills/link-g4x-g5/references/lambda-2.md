# Link G4X and G5: Quick Tune, Mixture Map, Quick Trim, lambda error codes

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Which tool for which situation
- 2. Quick Tune: status and settings
- 3. Quick Tune: tune ahead
- 4. Quick Tune: manual and automatic
- 5. Mixture Map
- 6. Quick Trim
- 7. Histogram and XY plot as a mixture overview
- 8. Correcting by hand from an export
- 9. Lambda error codes
- 10. Runtime values to log
- 11. Flaws to look for
- 12. Not documented

Sensors, targets and closed loop: [lambda.md](lambda.md). Table editing, store and import:
[tables.md](tables.md). Logging: [logging.md](logging.md).

## 1. Which tool for which situation

| Tool | Works on | Needs | Best for |
| --- | --- | --- | --- |
| Quick Tune | Live engine, cell by cell | Connection, steady state, a wideband source or `Lambda Avg` | Dyno, holding load [help: quick_tune] |
| Mixture Map | A log file | Open log plus an open tune or connected ECU | Road or track logs, sweeps [help: mixture_map] |
| Quick Trim (`M`) | Selected cells, typed or logged values | Target and measured value | Power runs that cannot be held [help: quick_trim] |
| Long term trims | Running engine, in the ECU | Closed loop | Cruise area, see [lambda.md](lambda.md) |

Before any of them:

- `Traditional` with `Open Loop Lambda Correction` `OFF`, or any mode: the target table must hold the value you
  want to measure, as all tools aim at it [help: afr_correction, quick_tune].
- Closed loop off for Quick Tune [help: quick_tune], or account for the trim in Quick Trim [help: quick_trim].
- Ignition and boost tuned before, as they shift the mixture [help: quick_tune].
- Warm-up enrichment at 0% [help: quick_tune].
- Changes are in the ECU's live memory until `Store` (F4) [help: mixture_map].

The correction all of them approximate [assumed: arithmetic, the help prints no formula]: new cell = old cell x
measured lambda / target lambda. Measured 0.95 at target 0.90 is 5.6% too lean, so the cell rises by 5.6%. In AFR
the ratio is the same if both use the same stoich. With trims active use the rule of [fuel.md](fuel.md)
section 1: percent trims add, so (1 + closed loop trim) is a separate factor only when no other percent trim is
active.

This holds only while the fuel actually follows the table: not in the `Min Effective Pulse Width` clamp, not with
active ms trims, not at the duty limit and not with wrong dead times at short pulses.

## 2. Quick Tune: status and settings

Opens with `F10`. `Mode`: `Off`, `Manual`, `Automatic` [help: quick_tune], shown as `Auto` in the window
[img: hmfile_hash_69912790.png].

| Status | Meaning |
| --- | --- |
| `Ready` | Cell centred, adjustment possible |
| `Target Reached` | Cell tuned (automatic mode); `F11` resets it |
| `Not in Cell Centre` | Outside the centre tolerance |
| `Waiting` | Lambda settling time running |
| `No WB Source` | Wideband channel not set up |
| `ECT Lockout`, `Load Lockout`, `RPM Lockout` | Outside the range of the settings |

[help: quick_tune]

| Setting | Meaning | Value in the help screenshot |
| --- | --- | --- |
| `Fuel Table` | Table to change | Fuel Table 1 |
| `Measured WB Oxy Sources` | Sensor or `Lambda Avg` | Lambda 1 |
| `Filter` | 1 = none, higher = more damping | 1 |
| `Gauge Minimum`, `Gauge Maximum` | Display only | 0.7, 1.2 |
| `Precision` | Allowed distance from the target in lambda or AFR units | 0.01 |
| `Time in Cell Centre` | Settling time in s | 3.0 |
| `Load Centre Tolerance`, `RPM Centre Tolerance` | How close to the cell centre | 20%, 20% |
| `Tune Ahead`, `Tune Ahead Trim` | Copies the result to other cells, with a rise per cell | Off, 2.5% |
| `RPM Lockout Upper`, `Lower` | Working range | 8000, 500 |
| `Load Lockout Upper`, `Lower` | Working range, in the unit of the load axis | 250, -100 kPa |
| `ECT Lockout` | Lowest ECT | 70 C |
| `Max Auto Attempts` | Tries per cell | 8 |

[help: quick_tune] [img: hmfile_hash_69912790.png]. The help calls the settings in the screenshot suitable
starting values [help: quick_tune].

- Press Enter after each value or it is not taken [help: quick_tune].
- `Precision` follows the display unit: 0.01 lambda is 0.147 AFR. A value entered for lambda while AFR is shown
  asks for 0.01 AFR and never settles.
- Only channels assigned as Lambda are offered [help: quick_tune]. Lambda on a `GP Analog` channel is not usable.
- Load axis `MGP` means a lower lockout of -100 for full vacuum; with `MAP` it is 0 [help: quick_tune].

## 3. Quick Tune: tune ahead

- The page also calls the option 'Copy across and down'; copying only right or only down is possible
  [help: quick_tune].
- `Fill Right and Down` writes the tuned value into all cells to the right and below, with a rising trim: 50 with
  5% becomes 52.5, 55, 57.5 and so on [help: quick_tune]. The trim adds the same amount per step: it is not
  compounded in the help's example.
- It fills only if the new tuned number is higher than the last remembered one, so that going back to lower load
  does not overwrite finished cells [help: quick_tune].
- It **does** overwrite finished cells to the right and below when you tune a higher value later. Work from top
  left to bottom right.
- Vendor sequence in automatic mode: hold a speed, tune down the column by load, next column [help: quick_tune].
- Without tune ahead, a table far from right gets large steps between tuned and untuned neighbours; the untuned
  one can be very lean [help: quick_tune].
- With a throttle axis or a `MGP` axis the assumption "more load, more VE" holds only partly: check the filled
  cells afterwards.

## 4. Quick Tune: manual and automatic

- Manual: `F10` makes one calculated adjustment when the status is `Ready`. The cell turns blue, then green when
  within `Precision`. Usually one to three steps [help: quick_tune].
- Automatic: `F10` starts and stops. Quick Tune adjusts as soon as the cell is centred, until `Target Reached` or
  `Max Auto Attempts` [help: quick_tune].
- `F11` resets the current cell, `F9` resets markers in all tables, `Z` marks a cell as tuned, `Y` as partly
  tuned [help: quick_tune].
- `Ctrl + Z` does not undo Quick Tune or Mixture Map changes. Until the `Store`, right click on the table >
  `Undo Short Term Changes` reverts **all** unstored cells of it, as does an ECU power cycle
  [help: undo_short_term_changes]. Save the tune file before an automatic session.
- Because of interpolation the tuned cell is exact only at its centre. A wide tolerance (20%) lets neighbours
  share the error; tune a second pass.
- `Time in Cell Centre` must cover the exhaust delay plus the controller's response, longest at idle; the help
  names sensor position and sensor type as the factors [help: quick_tune].

## 5. Mixture Map

Tuning > Mixture Map. Conditions: ECU connected or tune open, log open, and both the fuel table and the target
table must have an X and a Y axis [help: mixture_map].

Cell content: `Actual` average measured, `Target`, `Samples`, `Error` (the page abbreviates them ACT, TRG, SMP,
ERR). Colours: green low error to red high error in 8 steps over `Highlight Range`; sky blue = already used for a
correction [help: mixture_map]. `Error` has no sign: 0.84 against 0.92 is shown as 0.08
[img: hmfile_hash_74445533.png], so compare `Actual` with `Target` for the direction.

| Setup item | Rule | Screenshot value |
| --- | --- | --- |
| `Fuel Table` | Table to correct | Fuel Table 1 |
| `RPM Source` | Log channel | Engine Speed |
| `Wideband Source` | Log channel | Lambda 1 |
| `Fuel Load Source` | **Must equal the load axis of the fuel table** | TPS (Main) |
| `Target Load Source` | **Must equal the load axis of the target table** | MAP |
| `Highlight Range` | Error span of the colours | 0.27 lambda |
| `Minimum Samples` | Hides cells with fewer | 5, on |
| `Active Zone Area` | Uses only samples within this percent of the way from centre to edge | 25%, on |
| `Conditional Filter 1-3` | Keep samples where a channel is above or below a value | off |
| `Transient Filter 1-3` | Keep samples by rate of change per second | off |

[help: mixture_map] [img: hmfile_hash_ad50ad3f.png]. The window labels the load channels `Fuel Load` and
`Target Load`.

- Recalculate with `Update Mixture Map` after a new log; blue marks are cleared by this [help: mixture_map].
- Double click a cell, or right click > `Correct Fuel Table`, applies the correction [help: mixture_map]. Do it
  once per log: a second click corrects the same error twice. Blue marks show what was done until the next
  update.
- The help shows no compensation for sensor delay, closed loop trim, warm-up or acceleration fuel. Filter them
  out.

Filters worth setting:

| Purpose | Filter |
| --- | --- |
| Warm engine only | Conditional: `ECT` above the end of warm-up enrichment |
| No overrun, no cuts | Conditional: `TPS (Main)` above closed throttle; `% Fuel Cut` below 1 |
| No transients | Transient: `TPS (Main)` and `Engine Speed` below a small rate |
| Valid sensor | Conditional: `Lambda 1` above 0.6. The help's own picture has a cell with `Actual` 0 over 62 samples: zeros are averaged in, not rejected [img: hmfile_hash_74445533.png] |

- Three conditional and three transient filters are available [img: hmfile_hash_ad50ad3f.png].
- A log without the load channel, target or lambda gives an empty map [help: mixture_map]. The logged rate
  decides the number of samples: 5 samples at 20 Hz is a quarter of a second, which is less than the exhaust
  delay at low speed.
- For a sweep, samples belong to the cell where the engine **was** when the gas left the cylinder. At 500 RPM/s
  and 0.3 s delay the shift is 150 RPM: small against 500 RPM columns, large against 250 RPM columns.

## 6. Quick Trim

`M` or right click on the fuel table; main fuel table only [help: quick_trim, keyboard_shortcuts].

- Fields: `Target lambda`, `Measured lambda`, `CL Lambda Fuel Corr.` [img: quicktrim.png]. They are filled from
  the log cursor if a log is open, else from live values [help: quick_trim].
- `CL Lambda Fuel Corr.` is filled only when closed loop is on with **one bank**; otherwise 0.0%
  [help: quick_trim]. With two or more banks type the mean yourself.
- Formula, not given in the help: new cell = old cell x measured / target x (1 + `CL Lambda Fuel Corr.` / 100)
  [assumed: a positive trim was fuel that the table lacked]. Test: a cell of 50.0 with target 1.000, measured 1.000
  and 10% must become 55.0; with 1.100 and 0% also 55.0.
- Any value from -50 to 50% may be typed, for example long term trim plus closed loop trim [help: quick_trim].
- With another percent trim active (IAT, overlay) that formula overstates the closed loop part
  ([fuel.md](fuel.md) section 1).
- A block of cells gets one common correction [help: quick_trim]. Use it on cells with the same error only.
- If a log is open but its cursor stands elsewhere, the wrong values are used. Check both numbers before `Ok`.
- PCLink 7.3.11 added the closed loop field and fixed the AFR conversion; 6.23.22 had fixed an earlier AFR fault
  [help: pclink_version_information]. In older PCLink versions work in lambda and count the trim yourself.

## 7. Histogram and XY plot as a mixture overview

A histogram with MAP or MGP as the parameter and lambda as the colour shows how much time each load spent in each
mixture range [help: histogram]. Use it to find the load area with a problem, then a Mixture Map for the cells.
An XY plot of lambda against RPM is part of a shipped layout [pclink: Layouts].

## 8. Correcting by hand from an export

For the agent, when the tuner sends a CSV log and the fuel table (`.lte` or pasted):

1. Read the units row: lambda or AFR, kPa or psi, MAP or MGP.
2. Keep samples with a valid sensor status, no cut, ECT warm, `Accel Fuel` 0, small `TPS Delta`, no knock fuel
   trim. Trims that stay active (IAT, 4D, 5D) need not be excluded: they go into S0 in step 4.
3. Allow for the lambda delay: shift lambda earlier by the measured delay, or use only samples where speed and
   load have stayed in the cell for longer than the delay. Find the delay from a sharp fuel change, for example
   the end of an overrun cut at that speed.
4. For each sample calculate factor = lambda / target x (1 + S/100) / (1 + S0/100), where S = the sum of all
   percent trims of the sample and S0 = those that stay active ([fuel.md](fuel.md) section 1). With S0 = 0 this
   is lambda / target x (1 + (closed loop + long term)/100).
5. Average per cell, weighted by closeness to the centre. Several separate visits prove more than one, but a steady
   dyno sweep holds each cell once, and that is enough for an error of 5% or more if the hold is much longer than the
   lambda delay. Mark such values "one visit" and confirm them with the next log. A smaller error seen once: no
   value yet. `link_log.py ve` works this way; with a known delay of 0.5 s or more it wants a second visit too.
6. Smooth the factors, not the cells, and leave cells without data unchanged or marked.
7. Limit one step (`link_log.py ve` caps at 15% and marks capped cells: find their cause first) and measure again.
8. Compare cylinder banks before you change the common table: a bank difference belongs in individual cylinder
   trims ([fuel-extra.md](fuel-extra.md)).

An error that depends on temperature belongs in charge temperature or warm-up.

### The same error in every cell

`ve` says COMMON ERROR. The log cannot tell a wrong lambda reading from wrong fuel. Correcting for a sensor that reads
5% lean makes a correct engine 5% rich. So give no cell values and do not run `--causes-checked` yet; ask for these
checks, in this order, and wait for the results:

1. **What changed** since the last log that was on target: sensor, controller, injectors, regulator, pump, fuel,
   firmware or a setting? An error that came with a part points at that part and its data. Two parts changed
   together: neither is proven.
2. **The lambda reading against an independent one**: a second wideband that is known to be good, in the same
   exhaust gas. The controller's display against `Lambda 1` ([lambda.md](lambda.md) section 4) tests only wiring
   and calibration; both agree when the sensor itself is wrong. Also exhaust leaks before the sensor, which read
   lean.
3. **Fuel pressure** with a gauge, against `Fuel Pressure` and `Base Fuel Pressure`.
4. **The entered data** against the data sheet of the fitted parts: flow per cylinder and its rated pressure,
   capacity, density and stoich ratio of the fuel in the tank ([fuel-2.md](fuel-2.md) section 3).

If the reading is wrong, repair it and change no fuel. If it is confirmed, correct the wrong number and leave the table alone. e = the error `ve` prints: + is
fuel missing (lean), - is too much; f = 1 + e/100. The rows follow from the formulas in [fuel.md](fuel.md) section 1.

| Mode | Setting that was wrong | New value | Lean by 5% | Rich by 5% |
| --- | --- | --- | --- | --- |
| `Traditional` | `Master Fuel` | old x f | x 1.050 | x 0.950 |
| `Modelled` | `Injector Flow @ Rated Pressure` | old / f | x 0.952 | x 1.053 |
| `Modelled` | `Injector Rated Fuel Pressure`, square root law | old x f x f | x 1.10 | x 0.90 |
| `Modelled` | `Engine Capacity` | old x f | x 1.050 | x 0.950 |
| `Modelled` | `Stoichiometric Ratio` or fuel density | old / f | x 0.952 | x 1.053 |

- The table gives the size of **one** wrong input, not a choice. Enter a value that a check supports: a flow of 1000
  cc/min that computes to 952 needs a data sheet or bench figure near 952. If the entered flow is proven, look
  at the next input.
- `Master Fuel` has no true value to look up: it is a scale, so it takes the error once the reading is confirmed.
  After an injector change it follows the flow: new = old x old flow / new flow, at the same pressure.
- `Modelled - Multi Fuel`: the second fuel has its own flow, density and stoich ratio [help: multi_fuel]. Correct the
  fuel that ran, from logs at blend 0 or 100.
- Dead time is not part of this: its error grows as the pulse shortens.
- If the reading and all data are proven, the table itself is off by one factor, for example an estimated VE table.
  Then scale all of it: `{"region": {}, "scale_percent": 5}` for `link_table.py apply`. `ve --causes-checked`
  leaves cells seen once with less than 5% unchanged, which would put steps into the table.
- Set the long term trims to 0 after the correction. Then log again: NO CHANGE is the proof.

## 9. Lambda error codes

`Lambda 1 Error`, `Lambda 2 Error`, for internal controllers and Link CAN-Lambda
[help: lambda_errors, analog_runtimes].

| Code | Text | Cause and check |
| --- | --- | --- |
| `OFF` | - | Control off, or no CAN-Lambda on this channel |
| `OK` | - | No error; sent as **1** in the CAN message [pdf: can-lambda-manual p17] |
| 2 to 8, 12, 19 to 25, 27 to 32 | Internal control error | No user action; report to the distributor. The CAN-Lambda manual counts 17 to 25 here [pdf: can-lambda-manual p17] |
| 9 | Heater Control Failure | As above |
| 10, 11, 15 | Calibration Error | As above |
| 13 | Calibration Resistor Error | Open or short in the calibration resistor circuit; wiring |
| 14 | Internal Error | Possible hardware fault of the ECU or CAN-Lambda; report to the distributor |
| 16 | Heated Too Long | Did not reach temperature: heater, wiring. Watch the temperature runtime. On CAN-Lambda typically a bad supply; the help suggests a 22 uF capacitor over the supply at its 4 pin plug |
| 17, 18 | Invalid Pump Current | Protection mode: very rich or lean gas, or a failing sensor. Reading invalid |
| 26 | Battery Under Voltage | Below 10.8 V; may occur while cranking |
| 33 | Open Circuit APE-IPE | Pump cell loop open |
| 34 | Open Circuit RE-IPE | Nernst cell loop open. CAN-Lambda: also check for a clean supply [pdf: can-lambda-manual p17] |
| 35 | Open Circuit RComp | Calibration resistor open; typical with **no sensor connected** |
| 36 | RComp Invalid | Resistor value out of range |
| 37, 38, 39 | IPE, RE, APE Short to Gnd | Wiring |
| 40 | IPE or APE Error | Short or open |
| 41, 42 | MES Under, Over Voltage | Short to ground, or above 9 V |
| 43, 44 | RE Under, Over Voltage | same |
| 45, 46 | IPE Under, Over Voltage | same |
| 47, 48 | APE Under, Over Voltage | same |
| 49 | Overheat Or Pump Cell Resistance Too Low | Sensor too hot or failing |
| 50 | Overheat Or Nernst Cell Resistance Too Low | Same |
| 51, 52 | Can't Read Switch On, Can't Read Diagnostics | Internal control error |
| 53 | Controller Not Found! | Possible ECU hardware fault |
| 54 | Excess Pump Current | Reads more oxygen than air has: faulty sensor |

[help: lambda_errors]

- 49 and 50 under long full load: the sensor sits too close to the engine or turbine. Compare with
  `Lambda 1 Temperature` above 780 C.
- 26 only while cranking with `Run When Stalled` `Yes` is expected. A false low voltage fault with `No` was fixed
  in 6.27.6 / 7.4.6 [help: ecu_firmware_version_information].
- 53 or 35 on a second channel that has no sensor or no controller: set that channel to off.
- The Fury's internal controller sometimes did not start before 6.20.33 [help: ecu_firmware_version_information].

## 10. Runtime values to log

For a Mixture Map: `Engine Speed`, the load axis channel of the fuel table, the load axis channel of the target
table, `Lambda 1` or `Lambda Avg`, `AFR/Lambda Target`, plus as filters `ECT`, `TPS (Main)`, `TPS Delta`,
`% Fuel Cut`, `Accel Fuel`, `CL Lambda Fuel Corr.`, `CL Lambda LT corr.`, `Lambda 1 Status`.
Spelling in logs: [log-channels.md](log-channels.md) section 4.

## 11. Flaws to look for

| Finding | Why |
| --- | --- |
| Mixture Map load source differs from the table axis | Every correction lands in the wrong row [help: mixture_map] |
| Fuel table with saw tooth values after a session | Corrections from few samples, or without tune ahead; smooth and log again |
| All tuned cells share the same offset from the target | Lambda reading or fuel data: the checks in section 8 |
| Lean cells next to tuned cells in a row not reached | Untuned base; fill before driving [help: quick_tune] |
| Quick Tune worked at idle with 0.5 s settling time | Delay longer than the wait |
| Closed loop active in the log and ignored | Table error hidden by the trim |

## 12. Not documented

- The formula of each tool, step limits in Quick Tune, and whether Mixture Map weights samples by distance.
- Whether Mixture Map or Quick Tune include closed loop trims. Assume they do not.
- Whether the tools can correct `Fuel Table 2` when it is an overlay. A percent table multiplied by a lambda
  ratio is wrong, so do not select it.
