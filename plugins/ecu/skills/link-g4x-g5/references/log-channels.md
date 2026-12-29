# Link G4X and G5: log channels, part 1 (reading them, fuel)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Which file holds which group
- 2. How runtime values and states appear
- 3. State numbers in a CSV export
- 4. Names that differ between help, export and config file
- 5. Sign of every "error" and trim value
- 6. Fuel: pulse width, duty, timing
- 7. Fuel: lambda, tables, staging
- 8. Fuel: start, trims, mass flow, fuel pressure
- 9. Multi fuel and idle fuel trims
- 10. Closed loop lambda
- 11. Fuel usage and virtual tank
- 12. Quick index: which state shows an intervention
- 13. Flaws to look for
- 14. Not documented

## 1. Which file holds which group

Groups follow the help section `Runtime Values and States` [help: runtime_values].

| File | Groups |
| --- | --- |
| this file | Fuel, Multi Fuel, Idle Fuel Trims, Closed Loop Lambda, Fuel Usage |
| [log-channels-2.md](log-channels-2.md) | Ignition, Engine Protection, Auxiliary Output, DI fuel pump, GP H-Bridges, Digital Inputs, Analog Inputs, ADIO, Triggers, Math |
| [log-channels-3.md](log-channels-3.md) | Anti-Lag, Gear Shift, Launch, Nitrous, Race Timer, Power Management, Traction, Torque Management |
| [log-channels-4.md](log-channels-4.md) | Idle, Electronic Throttle, Boost, Knock, VVT |
| [log-channels-5.md](log-channels-5.md) | Chassis and Body (gear, AC, speeds, starter, anti theft, cruise, automatic transmission), ECU Status, CAN, Dyno, PDM, DI Driver, GPS, RTC, Wi-Fi, ECU Logging, statistics, and the names found only in `DefaultParameterConfig.rtcr` |
| [fault-codes.md](fault-codes.md) | ECU fault codes, Link Lambda error codes (`Lambda 1 Error`), LED patterns |

## 2. How runtime values and states appear

- Open with F12 or the `Runtime Values` item of the Tuning menu; one tab per group. Some runtimes show only when
  their function is on, and some do not exist on every ECU [help: runtime_values].
- A runtime is either a *value* (number with unit) or a *status* (one state from a list). Several names exist as
  both: `RPM Limit`, `MAP Limit`, `Launch Limit`, `Fuel Table 1`, `Ignition Table1`, `Race Timer`, `Fuel left` and
  every `An Volt n` appear twice in an export with the same heading, once as state and once as value
  [web: sample-pc-log-csv]. Tell them apart by the unit row: the state column has no unit.
  `link_log.py` prints them as `MAP Limit#state` and `MAP Limit#value`; a `#2` never means table 2 or limit 2.
- Pin channels carry the assigned function in the heading, for example `Aux 3 Duty - Boost Control` and
  `An Volt 3 - MAP` [web: sample-pc-log-csv]. That shows part of the pin allocation without seeing the tune.
- Units follow the PCLink options, not the ECU. Lambda values switch to AFR with the key `U`
  [help: fuel_runtimes]. A sample export had psi, mph, gal(US) and AFR but `MAP Delta` still in kPa/100ms
  and `Acceleration` still in km/h/s [web: sample-pc-log-csv]. Read the unit row before using a number.
- With `Fuel Equation Mode` on `Modelled - Multi Fuel`, PCLink always uses Lambda units [help: options].
- Units given in these files come from the help. A unit marked (csv) comes only from the unit row of the sample
  export of a G4X PC log dated 2023-11-13 [web: sample-pc-log-csv].
- When the ECU runs on USB power only, voltage runtimes read zero and output statuses read Off
  [help: ecu_status_runtimes]. See `Ignition Power` in [log-channels-5.md](log-channels-5.md).

PCLink colours a value when it passes limits stored in the parameter configuration (`.rtcr`). These are display
limits only: they do not change the engine. "Soft" and "hard" warning are the PCLink names [help: parameters_menu].
Limits shipped with PCLink 7.8.2 (metric units, order low hard / low soft / high soft / high hard, "-" is unused)
as found in [pclink: DefaultParameterConfig.rtcr]:

| Runtime | Limits | Runtime | Limits |
| --- | --- | --- | --- |
| Engine Speed | - / - / 6000 / 8000 | Batt Voltage | 9 / 10 / 15.5 / 16 |
| MAP kPa | - / - / 250 / 280 | ECT | - / - / 103 / 110 |
| MGP kPa | - / - / 200 / 250 | IAT | - / - / 55 / 70 |
| Oil Pressure kPa | 100 / 170 / 650 / 750 | Oil Temperature | - / - / 120 / 140 |
| Fuel Pressure kPa | - / - / 500 / 600 | ECU Temperature | - / - / 70 / 75 |
| Injector Duty Cycle (all stages) | - / - / 90 / 95 | Lambda Avg | 0.5 / 0.6 / 1.3 / 1.5 |
| Trig1 Err Counter | - / - / 1 / 2 | Fault Code Count | - / - / 1 / 2 |
| VVT Err Counters | - / - / 1 / 2 | Dwell Time ms | - / - / 7 / 7.5 |
| CL Lambda Fuel Corr. and LT corr. % | -20 / -15 / 15 / 20 | WGate DC | - / - / 90 / 95 |
| Idle Target Error | -150 / -100 / 100 / 150 | Slip | -25 / -15 / 15 / 25 |
| 3.3V Internal | 2.4 / 2.7 / 3.6 / 3.8 | Knock Level Detected | - / - / 0 / 1 |

## 3. State numbers in a CSV export

A CSV export writes states as **numbers without text** [web: sample-pc-log-csv]. File layout (title row, names,
units, blank row): [logging-2.md](logging-2.md). The help gives numbers for data sent over CAN, not for CSV:

- Most digital input, Aux output, analog input and limit statuses: 0 Inactive, 1 Active, 2 Off. For specific ones
  use the CAN `Test Calculator` [help: dataforcan].
- Digital inputs and `CAN DI`: 3 Fault; a `CAN DI` turns Fault after 2 s without an update [help: can_inputs_outputs].

That the CSV uses the same numbers is [assumed: it fits the sample]. The other rows are **inferred**.

| Rule | Evidence in the sample [web: sample-pc-log-csv] | Confidence |
| --- | --- | --- |
| Pins, switches, limits: 0 Inactive, 1 Active, 2 Off | Unused pins and switches read 2; the start switch reads 0, then 1 while cranking; the fuel pump output goes 0 to 1 at cranking | [assumed: strong] |
| 3 = Fault on an Aux output (not given by the help) | 3 appears only on `Aux 7 - Fuel Pump` (briefly, engine stopped) and `Aux 8 - CE Light` (long spells, also running); no fault is confirmed | [assumed: weak] |
| Many longer lists: number = position in the help list, from 0 | `Trigger 1 State` takes 0, 1, 2, 3, 4, 7, 8, 12, which fits its list; ECU logs add 5, 6, 9 and 11, and `Lambda 1 Status` 1, 2, 4, 5, 6 with valid lambda only at 6 (Operating) [web: sample-ecu-log-llg5]. `AC Status` 11 = Request OFF. `Race Timer` 4 = Off. `Launch Control Status` 0 = Off. `Knock System Status` 7 = Startup Lockout and `Boost Status` 1 = RPM Lockout in every row | [assumed: fits for these lists only] |
| `Starter Control`: 6 = Off, because two states read "Engine Running" [help: chassis_and_body_runtimes] | value 6 in every row | [assumed] |
| `Fuel Table 1` / `2` and `Ignition Table1` / `2` statuses: 1 = Active, 2 = OFF, not the help order | table 2 not in use reads 2 | [assumed: strong] |
| `Idle Status` does not follow the help order | only 18 and 0, alternating many times, also while running; the help list has 14 states, so 18 is no position in it | [assumed: meaning unknown] |

**Numberings differ by function**: in the sample `Launch Control Status` reads 0 for off while the `Launch Limit`
status reads 2. A limit reading 2 (also `Cyclic Idle Limit`) is "not turned on", not "active at level 2".
`E-Throttle Limit`, `Under Voltage`, `Voltage Limit` and `Traction Limit` read 0 [web: sample-pc-log-csv].

The limit list also has `Activation Delay`, `Cut Decay Time` and `Startup Lockout` [help: limit_runtimes]. They would be
3, 4 and 5 by their place in the list [assumed: no page and no sample confirms it]; 3 on a limit is not Fault. For
longer lists ask the tuner to read the state text in PCLink at the cursor before you build a conclusion on a number.

## 4. Names that differ between help, export and config file

The config file uses development names, which also appear nowhere in the help. Matches below were made by meaning
and by position: `LoggingOptions.xml` lists `RecordIDs` in the same alphabetical order per group as the columns of
the sample export [pclink: LoggingOptions.xml] [web: sample-pc-log-csv].

| Help name | Export heading (sample) | Config file name (DataId) |
| --- | --- | --- |
| APS (Main), APS (Sub) | same | FP (Main) (1650), FP (Sub) (1654) |
| TPS (Main), TPS (Sub) | same | TP (Main) (1078), TP (Sub) (1646) |
| **Driving Wheel Speed** (powered wheels) | Driving Wheel Speed | **Driven Wheel Speed** (1462) |
| **Driven Wheel Speed** (free wheels) | Driven Wheel Speed | **Non Driven Wheel Speed** (1463) |
| Percentage Fuel / Ignition Cut | % Fuel Cut, % Ignition Cut | Percentage FCut (1680), Percentage ICut (1681) |
| Engine Kill Status | Engine Kill | Engine Kill Function Active RTS (2333) |
| Lambda Avg | Lambda Avg | Lambda Average RTV (3042) |
| Lambda Target Error | Lambda Target Error | ISC CL Trim (1707) [assumed: by position] |
| First Crank Prime | First Crank Prime | FP Speed (%DC) (1342) [assumed: by position] |
| Ethanol Sensor Status | Ethanol Sensor Status | second CAN Anti Theft Request (1270) [assumed: by position] |
| Air per Cylinder Measured | same | Air Mass per Cylinder (1085) |
| Trigger 1 Error Counter | Trig1 Err Counter | Trig1 Err Counter (1157) |
| no runtime page entry | Trig1 Arming, Trig2 Arming | DAC 1 (2092), DAC 2 (2093) [assumed: by position] |
| Estimated Torque | Estimated Torque | Ideal Torque (1845) [assumed: by position] |
| Torque Management Cut % | same | Torque Estimate (1852) [assumed: by position] |
| Driver Torque Request | Torque Request | Torque Request (1855) [assumed: by position] |
| Trq. Red. Ethrottle Trim | same | Min Torque (1853) [assumed: by position] |
| Torque Management Status | same | Trq. Red. Status (1854) [assumed: by position] |
| Knock Table X Level / Counter | same | Knk Level Cyl n, Knk Counter Cyl n |
| DI Fuel Pressure, DI Fuel Pressure Target | not in the sample (only the Target Error) | DI Rail Pressure twice: 1019 (range 0-20000), 1022 (range 0-100, quantity unclear) [assumed] |
| Internal H-Bridge Supply | Aux 9/10 Supply | E-Wire Supply (2144) [assumed: by position] |
| Gear Shift Status | same | Gear Cut Status (2041) |
| Load (Abs) | Load (Abs) | SAE Absolute Load (3003) |
| Injector Duty Cycle | same | Inj Duty Cycle (1007) |

**Names in real logs.** Match on the logged name. C = the CSV export of 2023 [web: sample-pc-log-csv], E = the three ECU
logs of a G5 Voodoo Pro, firmware 7.2.5 [web: sample-ecu-log-llg5]. n is a number. The words `(Status)` and `(Value)` of
the help do not appear in them, and a pin or GP channel can carry its function behind the name (section 2).

| Help or reference name | Name in the log | In |
| --- | --- | --- |
| Battery Voltage | `Batt Voltage` | C, E |
| 12 Volt Internal | `12V Internal` | C |
| Trigger 1 Error Counter | `Trig1 Err Counter` | C, E |
| Trigger 1 / 2 Signal Status | `Trig1 Signal`, `Trig2 Signal` | C, E |
| Trigger 1&2 Arming, Engine Rotation Direction | `Trig1 Arming`, `Trig2 Arming`, `Rotation Direction` | C |
| Internal H-Bridge Supply | `Aux 9/10 Supply` (1) | C, E |
| Internal H-Bridge 1 Status | `Aux 9/10 Status` (1) | C |
| Lambda 1 Temperature | `Lambda 1 Temperature.` (final dot; `Lambda 2 Temperature` has none) | C |
| Engine Kill Status, Under Voltage Limit | `Engine Kill`, `Under Voltage` | C |
| AntiLag Ignition Cut, Overrun Fuel Cut (limits) | `Anti-lag Cut`, `Overrun Fuel Cut Status` | C |
| Clutch Switch, Stop Switch, Oil Level Switch, Log Marker | `Clutch`, `Stop`, `Oil Level`, `Log Marker Status` | C |
| ANT n, ANV n, GP Temp n | `An Temp n`, `An Volt n`, `GP Temperature n` | C |
| Digital Input n Status, DI n Duty Cycle, DI n Frequency | `DI n`, `DI n Duty`, `DI n Freq` | C |
| Aux n, Aux Inj n, Aux Ign n: Status, Duty Cycle, Frequency | `Aux n`, `Inj n`, `Ign n`; with ` Duty`, ` Freq` | C |
| CAN DI n Frequency, CAN Analog n, CAN TC Cylinder n | `CAN Freq n`, `CAN An n`, `CAN TC n` | C |
| CAN Aux n Duty Cycle, Frequency | `CAN Aux n Duty`, `CAN Aux n Freq` | C |
| Math Block Output n | `Math Block n Output` | C |
| Ignition Table 1 & 2; 4D & 5D Ignition Trim; Fuel 4D & 5D Table | `Ignition Table1`, `Ignition Table2`; `4D Ignition Trim`, `5D Ignition Trim`; `Fuel 4D Table`, `Fuel 5D Table` | C |
| ITrim Cylinder #n, FTrim Cylinder #n | `ITrim Cylinder 1` to `8`, then `ITrim Cylinder #9` to `#12`; `FTrim Cylinder n` | C |
| CL Lambda Fuel Corr., Corr. 2 | `CL Lambda  Fuel  Corr.`, `CL Lambda  Fuel  Corr. 2` (double spaces) | C |
| Knock Level Global, Knock F-Trim Cyl n | `Knock Level  Global` (double space), `Knock F-Trim Inj n` | C |
| Gear Shift Ign Trim, Gear Shift Fuel | `Gear Shift Ignition Trim`, `Gear Shift Fuel Trim` | C |
| Launch Ign Trim, Anti-lag Ign Trim | `Launch Ignition Trim`, `Anti-Lag Ignition Trim` | C |
| Anti-lag Fuel Correction (also Anti-Lag Fuel), Anti-Lag Cyclic Limit | `Anti-lag Fuel Trim`, `AL Cyclic Limit` | C |
| Anti-Lag Active Fuel / Ignition / Ignition Cut Table Status | `AL Active Fuel Table`, `AL Active Ignition Table`, `AL Active Ignition Cut Table` | C |
| FP Speed (%DC), Engine Fan Trim | `FP Speed`, `Eng Fan Trim` | C |
| Fuel Left, Instantaneous Fuel/Distance | `Fuel left`, `Instantaneus Fuel/Distance` (sic) | C |
| Injection Deadtime (Sec), Injection Effective PW (Sec), Staged Injection Table (Sec) | `Injection Deadtime(Sec)`, `Injector PW (Sec)` (2), `Staged Injection Table` | C |
| Active Inlet / Exhaust Table | `VVT Active Inlet Table`, `VVT Active Exhaust Table` | C |
| Longitudinal (X), Lateral (Y) Acceleration | `Longitudinal (Y) Acceleration`, `Lateral (X) Acceleration` (3) | C |
| Driver Torque Request, Modified Possible Torque | `Torque Request`, `Modified Torque Request` (4) | C |

1. The help renamed the internal bridge runtimes in G4X 6.29.5 / G5 7.6.5 [help: ecu_firmware_version_information].
2. By its place in the list the effective pulse width [assumed].
3. Old names: the axis letters are swapped against the help [help: accelerometer]. Trust the direction word [assumed: a
   braking event in the log settles it].
4. Torque runtimes were renamed in G4X 6.31.2 / G5 7.8.2 [help: ecu_firmware_version_information]. The CSV is older, so
   older firmware logs these names [assumed]; expect the help names from newer firmware.

No log of firmware newer than 7.2.5 was available: accept both names in every row. VVT channels are `Inlet Bank 1 Signal`
and so on in the CSV, as in the help; `Inlet / LH Signal` exists only in the config file ([vvt.md](vvt.md) section 14).
Missing in the CSV although the help lists them: `Boost Target Error`, `RPM Limit Active Table`, `MAP Limit Active Table`,
`Target Gear`, `Current Gear Ratio`, `Overall Torque Request` and all nitrous runtimes.

## 5. Sign of every "error" and trim value

Link does not use one convention. Check the row before you say "above" or "below" target.

| Runtime | Formula | Positive means |
| --- | --- | --- |
| Lambda Target Error | target - `Lambda Avg` [help: fuel_runtimes] | richer than target |
| CL Lambda Target Error 1&2 | target - lambda of that bank; 0 in narrow band mode [help: cll_runtimes] | richer than target |
| Boost Target Error | target - boost pressure [help: boost_control_runtimes] | under target |
| Idle Target Error | engine speed - target [help: isc_runtimes] | idle too high |
| GearShift RPM Target Error | engine speed - target [help: gear_shift_runtimes] | above target |
| Auto Shift RPM Target Error | engine speed - target [help: chassis_and_body_runtimes] | above target |
| Power Management Speed Target Error | target - speed [help: powermanagementrt] | slower than target |
| DI Fuel Pressure (2) Target Error | target - actual [help: auxiliary_output_runtimes] | under target |
| Alt Control Error | target - battery voltage [help: auxiliary_output_runtimes] | undercharging |
| Knock Level Detected | level - threshold [help: knock_control_runtimes] | knock counted |
| Ignition trims | added to the angle in degrees BTDC [help: ignition_runtimes] | advance |
| Overrun Ignition Trim | "number of degrees retarded" [help: ignition_runtimes] | retard, by the wording [assumed: sign not checked in a log] |
| Clutch/TC Slip | engine speed against gear ratio [help: chassis_and_body_runtimes] | engine turns faster than it should |
| Slip | powered (driving) against free (driven) wheels, % of the driven [help: percent_slip_calculation] | wheelspin |

## 6. Fuel: pulse width, duty, timing

Source of sections 6 to 8 unless marked: [help: fuel_runtimes].

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Injection Actual PW | ms | Output on the primary drives = effective PW + short pulse width adder + dead time |
| Injection Actual PW (Sec), (Ter) | ms | The same sum for the secondary and tertiary stage |
| Injection Effective PW | ms | Calculated PW before adder and dead time |
| Injection Effective PW (Sec), (Ter) | ms | The same for the secondary and tertiary stage |
| Injector Duty Cycle | % | Share of time the primary injectors are open; 100 = continuously open. The help advises below 90 at full power |
| Injector Duty Cycle (Sec), (Ter) | % | The same for the other stages |
| Injection Actual PW Bank 2, Injection Effective PW Bank 2, Injector Duty Cycle Bank 2 | ms, ms, % | Used only when DI pump `Dual Pumps` = `Separate Fuel Rails`: injectors on the rail with the `DI Fuel Pressure 2` sensor |
| Injection Timing | deg BTDC | Start, middle or end of injection, as `Injection Timing Position` defines |
| Injection Timing (Sec) | deg BTDC | Used only when `Injection Mode` = `Direct/Port Injection` |
| Injection Deadtime, (Sec), (Ter) | ms | Dead time now in use, from system voltage and injector type; added to effective PW with the adder |

`Injection Actual PW (Sec)` as a runtime, and the staged lockout states, came with G4X 6.26.11 / G5 7.3.11
[help: ecu_firmware_version_information]. Negative dead times are allowed from the same version, minimum -1 ms
[help: ecu_firmware_version_information], so actual PW can be smaller than effective PW.

## 7. Fuel: lambda, tables, staging

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Lambda 1-12 | Lambda or AFR | Each wideband sensor. 1 and 2 by analog input, CAN or internal controller ([lambda.md](lambda.md)); 3-12 by CAN only. 9-12 from G4X 6.26.11 / G5 7.3.11 [help: ecu_firmware_version_information] |
| Lambda Avg | Lambda or AFR | Mean of all connected sensors that read inside 0.1 to 9 Lambda. Analog `Error High` / `Error Low` narrow this further. **0 when no sensor is in range** |
| AFR/Lambda Target | Lambda or AFR | Target table + open loop overlay table |
| AFR/Lambda Trgt Ovrly | Lambda or AFR | Overlay value added to the target table |
| Lambda Target Error | Lambda or AFR | Target - `Lambda Avg`; with a dead sensor (`Lambda Avg` = 0) it equals the target [assumed: follows from the two rules] |
| Fuel Table 1 & 2 (Value) | % (csv) | Interpolated value of the table |
| Staged Injection Table (Sec), (Ter) | % | Share of total fuel sent to that stage |

`Fuel Table 1 & 2 (Status)`: `OFF` not active; `Active` this table is used in the fuel calculation.

`Sec Injection Lockout` and `Ter Injection Lockout`:

- `Inactive` - not active because of `Injection Mode`, or the staging table is 0%
- `Active` - this stage injects
- `PW Lockout` - at least one cylinder has too little PW. 0.15 ms hysteresis once running. Individual cylinder
  trims, closed loop and knock fuel trims can pull one injector below the limit, and then **all** cylinders of the
  stage are locked out
- `RPM Lockout` - engine speed below the lockout value

## 8. Fuel: start, trims, mass flow, fuel pressure

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Prime Fuel | ms (csv) | Pre-crank prime of the last start; stays on display while running |
| First Crank Prime | ms (csv) | Prime that *will* be added at the first rotation; shown while stationary, 0 once the engine turns |
| Crank Enrich | % of base PW | Crank enrichment now |
| Post Start Enrich | % of base PW | Post-start enrichment now |
| Warm Up Enrichment | % of base PW | Warm-up enrichment now |
| Accel Fuel | ms, or mg/cyl x10 | Acceleration enrichment: ms in `Pulse Width` mode, "mg/cyl x10" in `Mass of Fuel` mode |
| Charge Temperature | temp | Estimated charge temperature |
| IAT Fuel Corr. | % of base PW | Air temperature correction |
| Fuel 4D & 5D Table | % of base PW | Trim of each overlay table |
| FTrim Cylinder #1-12, FTrim Injector #1-16 | % (csv) | Individual fuel trim. Visible only with `Individual Cylinder Fuel Correction` on. It acts on the injector **drive** of that number, not on the cylinder |
| Load (Abs) | % | SAE load: 100 = cylinder full at atmospheric pressure, 200 = 1.0 bar above |
| Air per Cylinder Estimated | g/cyl | From the user VE table |
| Mass Air Flow Estimated | g/s | From the user VE table |
| Air per Cylinder Measured | g/cyl | From the `Mass Air Flow` runtime (MAF) |
| Fuel per Cylinder | mg | From estimated air, lambda target, stoich ratio and active trims |
| Fuel per Cylinder (Primary), (Secondary), (Tertiary) | mg | The share of each stage |
| Mass Fuel Flow | g/s | Calculated fuel flow |
| Differential Fuel Pressure | pressure | See the table below; never negative |
| Gear Shift Fuel Trim | % | Enrichment from gear shift control |
| Anti-Lag Fuel (log: `Anti-lag Fuel Trim`) | % of base PW | See [log-channels-3.md](log-channels-3.md) |
| Launch Fuel Trim | % | From the launch fuel table |
| Limit Fuel Trim | % | The **largest** active or decaying `Limit Fuel Trim` of RPM Limit, MAP Limit, Speed Limit, GP RPM Limit 1 and 2 |
| Nitrous Fuel Trim, Nitrous Lambda Trim | see part 3 | See [log-channels-3.md](log-channels-3.md) |
| Knock F-Trim (log: `Knock F-Trim Inj 1`) | % | See [log-channels-4.md](log-channels-4.md) |

- `Load (Abs)`, both estimated air values, `Fuel per Cylinder` (all) and `Mass Fuel Flow` are valid only with
  `Fuel Equation Mode` = `Modelled` or `Modelled - Multi Fuel`. The air values also need the correct engine capacity
  and a calibrated MAP sensor. In Traditional mode treat them as unusable. The sample log shows the air and fuel
  mass values at 0 while `Load (Abs)` still moves [web: sample-pc-log-csv].

| Fuel Equation Mode | Fuel System Type | Differential Fuel Pressure |
| --- | --- | --- |
| Traditional | N/A | Fuel Pressure - MGP |
| Modelled or Modelled - Dual Fuel | None - No FP Correction | always 0 |
| same | MAP Referenced | always Base Fuel Pressure |
| same | Returnless | Base Fuel Pressure - MGP |
| same | FP Sensor | Fuel Pressure - MGP |

The help writes `Modelled - Dual Fuel` here and `Modelled - Multi Fuel` elsewhere on the same page.
Only the `FP Sensor` and `Traditional` rows contain a measurement. With `MAP Referenced` a flat trace proves
nothing about the pump. In direct injection modes the value is the low pressure system only.

## 9. Multi fuel and idle fuel trims

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Ethanol Temperature | temp | Fuel temperature from the ethanol sensor on a digital input. Also written to `Fuel Temperature` when that input is not set up [help: multi_fuel_runtimes] |
| % Ethanol | % | Ethanol content from the same sensor [help: multi_fuel_runtimes] |
| Multi Fuel Blend | % | Share of the **second** fuel's values: 75 = 25% table 1 + 75% table 2. Applies to charge cooling, injector flow, density, stoich ratio, lambda target and warm-up [help: multi_fuel_runtimes] |
| Drive Fuel Trim | ms (csv) | Drive idle load fuel trim [help: idle_fuel_runtimes] |
| AC Fuel Trim | ms (csv) | Air con idle load trim [help: idle_fuel_runtimes] |
| Engine Fan Trim (log: `Eng Fan Trim`) | ms (csv) | Engine fan idle load trim [help: idle_fuel_runtimes] |
| PS Idle Fuel Trim | ms (csv) | Power steer idle load trim [help: idle_fuel_runtimes] |
| GP Idle Fuel Trim | ms (csv) | General purpose idle load trim [help: idle_fuel_runtimes] |

`Ethanol Sensor Status` is a digital input status, see [log-channels-2.md](log-channels-2.md).

## 10. Closed loop lambda

Source of this section: [help: cll_runtimes]. Settings: [lambda.md](lambda.md).

`CL Lambda Status 1-4`, one per bank. With one bank set up, 2-4 stay `OFF`.

The setting names in this table are those of the runtime page. The settings page has separate low and high
limits (`ECT Low Lockout`, `TPS Delta Lockout >` and so on, [lambda.md](lambda.md) section 8).

| State | Meaning |
| --- | --- |
| OFF | Closed loop is turned off |
| Increase Fuel | Trim is rising |
| Decrease Fuel | Trim is falling |
| Max Clamp | Trim is at its upper limit |
| Min Clamp | Trim is at its lower limit |
| Lockout: RPM < 500 | Engine speed too low |
| Lockout: ECT | ECT below `ECT Lockout` |
| Lockout: Startup Timer | Startup timer not expired |
| Lockout: RPM High | Above `RPM Lockout High` |
| Lockout: RPM Low | Below `RPM Lockout Low` |
| Lockout: MAP | MAP above `MAP Lockout` |
| Lockout: %TPS | TPS (Main) above `TP Lockout` |
| Lockout: %TPS Delta | TPS Delta above `TP Delta Lockout` |
| Lockout: MAP Delta | MAP Delta above `MAP Delta Lockout` |
| Lockout: Anti-Lag | Anti-lag or cyclic idle is active |
| Lockout: Launch Control | Launch control is **armed** (not only when limiting) |
| Lockout: Lambda Error | Lambda outside the allowed range, possibly a sensor fault |
| Engine Cut | Fuel or ignition cuts are active |
| No Signal | Narrow band only: sensor below 0.05 V for more than 15 s |

| Runtime | Unit | Meaning |
| --- | --- | --- |
| CL Lambda Fuel Corr., and Corr. 2-4 (double spaces in logs, section 4) | % (csv) | Short term trim per bank. Corr. 2 is non-zero with two banks, Corr. 3 with three or more |
| CL Lambda Target Error 1&2 | Lambda or AFR | Target - current, per bank. 0 in narrow band mode |
| CL Lambda LT corr., LT corr. 2 | % (csv) | Long term trim, applied **in addition** to the short term trim |

Total closed loop action is therefore short term + long term. Banks 3 and 4 exist from G4X 6.26.11 / G5 7.3.11,
have no long term tables and work only with wideband [help: ecu_firmware_version_information].

## 11. Fuel usage and virtual tank

Source of this section: [help: fuel_usage_runtimes]. The Speed unit option chooses litres and km or US gallons and
miles. Runtimes exist from G4X 6.19.37 [help: ecu_firmware_version_information].

| Runtime | Unit | Meaning |
| --- | --- | --- |
| Accumulated Fuel Consumption | l or gal(US) | Fuel since the last reset (`Reset Accumulated Fuel Usage`), with primes, individual, knock, closed loop and long term trims and accel. **Without** asynchronous injection events. In `Secondary Extra` mode secondary fuel is ignored |
| Accumulated Distance | km or mi | Distance since the reset, from `Driven Wheel Speed` |
| Accumulated Fuel/Distance | l/100km or mpg(US) | From the two above; 0 when no distance was covered |
| Instantaneous Fuel/Distance (log: `Instantaneus Fuel/Distance`) | l/100km or mpg(US) | Now; 0 at wheel speed 0 |
| Inst. Fuel Consumption | cc/min | Rate of change of the accumulated value |
| Fuel Left (log: `Fuel left`) | l or gal(US) | Volume left in the virtual tank |
| Fuel Left (Status) | - | `OK`, or `ERROR LOW` at or below `Fuel left warning volume` |

Accuracy needs a correct dead time table and short pulse width adder table; in modelled modes also injector flow,
rated pressure and fuel pressure; in Traditional mode the `Fuel Flow Table` must be on and correct.

## 12. Quick index: which state shows an intervention

| Symptom in the log | Look at |
| --- | --- |
| Any cut | `% Fuel Cut`, `% Ignition Cut`, then each limit status and `Limits Flags Word` (part 2) |
| 100% fuel and ignition cut | `Engine Kill` (part 2) |
| Gear shift cut | No own cut runtime: it shows only in the two cut percentages (part 3) [help: gear_shift_runtimes] |
| Timing lower than the table | `Limit`, `Launch`, `Gear Shift`, `Anti-Lag`, `Torque Reduction`, `Transient` ignition trims, `Idle Ignition Angle` (part 2) |
| Timing clipped | `Max Ignition` (part 2) |
| Per-cylinder retard | `Knock I-Trim`, `ITrim Cylinder`: **not** contained in `Ignition Angle` (part 2) |
| Boost lower than target | `Boost Status` (part 4), `Torque Management Boost Trim` (part 3) |
| Throttle less open than the pedal | `Trq. Red. Ethrottle Trim`, `E-Throttle Limit`, fault codes 69-98 |
| Closed loop does nothing | `CL Lambda Status 1-4` (section 10) |
| Second stage does not run | `Sec Injection Lockout` (section 7) |
| Knock control does nothing | `Knock System Status` (part 4) |
| Cam does not move | `Sys Status` and `Signal` of that cam (part 4) |
| Nitrous stage does not fire | `Nitrous Control`, `Stage X` (part 3) |
| Converter does not lock | `Torque Converter Lockout` (part 5) |

## 13. Flaws to look for

- `Lambda Avg` of 0 is read as "very rich": it is the no-valid-sensor value (section 7).
- `Lambda Avg` used for a bank problem: one drifting sensor inside 0.1 to 9 Lambda is averaged in unnoticed. Log
  each `Lambda n`.
- `Lambda Target Error` read with the wrong sign: positive is **richer** than target (section 5).
- Fuel table corrected from `CL Lambda Fuel Corr.` alone while `CL Lambda LT corr.` is not zero (section 10).
- `CL Lambda Status` at `Max Clamp` or `Min Clamp` for long periods: the base fuel error is larger than the
  allowed trim, so the correction percentage understates the true error.
- `Injector Duty Cycle` read for the primary stage only on a staged setup; the fault code covers primary and
  secondary, see [fault-codes.md](fault-codes.md).
- Flat `Differential Fuel Pressure` reported as proof of good fuel supply with `Fuel System Type` =
  `MAP Referenced` (section 8). Compare `Fuel Pressure` - `MGP` by hand.
- Injector `FTrim` numbers read as cylinder numbers when the drives are not wired one to one (section 8).
- `First Crank Prime` read in the running part of a log, where it is always 0 (section 8).
- State value 2 read as "active" (section 3).

## 14. Not documented

- State numbers beyond those of section 3. A CSV export next to a PCLink screenshot of the same cursor time settles each list.
- Resolution and update rate of each runtime. The logging rate is not the calculation rate; the help is silent.
- The accepted lambda range behind `Lockout: Lambda Error`; the help gives 0.1 to 9 only for `Lambda Avg`.
- Whether `Injector Duty Cycle` can exceed 100 in a log. The shipped statistics screenshot shows a
  `Max Primary Injection DC` of 314.7% [img: hmfile_hash_6be53763.png], among evident test values.
