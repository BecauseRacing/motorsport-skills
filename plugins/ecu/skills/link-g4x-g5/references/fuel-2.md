# Link G4X and G5: injection modes and injector data

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Injection modes
- 2. Active Drives and Injection Rate
- 3. Injector flow and pressure
- 4. Dead time
- 5. Short pulse width adder
- 6. Calibration data in the help
- 7. Min Effective Pulse Width
- 8. Duty cycle and fault 122
- 9. Injector drive hardware
- 10. Injector Drive Reallocation
- 11. Injector Test
- 12. Fuel consumption values
- 13. Runtime values to log
- 14. Flaws to look for
- 15. Not documented

The fuel equation itself: [fuel.md](fuel.md). Staging tables and lockouts, injector timing:
[fuel-extra.md](fuel-extra.md). Direct injection: [fuel-extra-2.md](fuel-extra-2.md). Wiring diagrams:
[wiring-outputs.md](wiring-outputs.md).

## 1. Injection modes

`Injection Mode` [help: injectionmode]. N = number of cylinders or rotors.

| Mode | Drives used | Which drive feeds what | Needs |
| --- | --- | --- | --- |
| `Off` | none | Cranking without fuel | - |
| Single-Point Group | `Active Drives` | All drives fire together, wiring order free | - |
| Multi-Point Group | `Active Drives` | Odd drives are one group, even drives the other, fired out of phase | - |
| Sequential | N | Drive = cylinder number | 720 degree sync on a 4 stroke |
| Semi-Sequential | N / 2 | Each drive feeds a pair of cylinders | 720 degree sync |
| Group/Staged | `Active Drives` | **Odd drives primary, even drives secondary** | - |
| Sequential Staged | 2N | Primary 1 to N, secondary N+1 to 2N | sync |
| Sequential/Multi-Point Staged | N + 2 | Primary 1 to N, secondary group 1 on N+1, group 2 on N+2 | 720 degree sync on a 4 stroke |
| Three Stage Sequential | 3N | Primary 1 to N, secondary N+1 to 2N, tertiary 2N+1 to 3N | sync |
| Direct Injection | N | As Sequential; pressure correction from the DI rail pressure | sync |
| Direct/Port Injection | 2N | As Sequential Staged; primary = direct, secondary = port | sync |

Option texts [help: engine_configuration]: `Single-Point Group`, `Multi-Point Group`, `Sequential`,
`Semi-Sequential`, `Group/Staged`, `Sequential/Staged`, `Sequential/Multi-Point Group Staged`,
`Three Stage Sequential`, `Direct Injection`, `Direct/Port Injection`.

- In the sequential modes wire drive to cylinder number. The firing order is entered in the `Firing Order Table`,
  not in the wiring [help: injectionmode].
- **Staged wiring differs by mode.** On a 4 cylinder, Group/Staged has primaries on 1, 3, 5, 7; Sequential Staged
  has them on 1, 2, 3, 4 [help: injectionmode]. Changing the mode without rewiring (or without
  `Injector Drive Reallocation`) mixes the two sets.
- Three Stage Sequential came with 6.26.11 / 7.3.11, Semi-Sequential with 6.15.11 [help: ecu_firmware_version_information].
  The DI modes came with G5 7.1.370, then on the Voodoo Pro only [help: ecu_firmware_version_information]; no G4X has
  them [help: engine_configuration, output_limitations].
- Group modes have no per-cylinder knowledge: cylinder trims act on the drive, and knock fuel trim gives every
  injector the largest trim [help: individual_cylinder_fuel_correction, knock_control_settings].

Drive counts and the largest engine per mode, in cylinders [help: injectionmode, engine_configuration].

| ECU | Drives | Sequential | Sequential/Staged | Sequential/Multi-Point Group Staged | Three Stage | Direct | Direct/Port |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G4X Atom, Monsoon | 4 | 4 | 2 | 2 | 1 | no | no |
| G4X Storm, Xtreme, Fury | 8 | 8 | 4 | 6 | 2 | no | no |
| G5 Voodoo Neo 4 | 8 | 8 | 4 | 6 | 2 | 8 | 4 |
| G5 Voodoo Neo 6 | 12 | 12 | 6 | 10 | 4 | 12 | 6 |
| G5 Voodoo Pro, Voodoo Pro V2 | 16 | 12 | 8 | 12 | 5 | 12 | 8 |

- Engines up to 12 cylinders are listed [help: engine_configuration]. Semi-Sequential is offered for even
  cylinder numbers only. On a 12 cylinder with the Voodoo Pro or Pro V2, `Sequential/Multi-Point Group Staged`
  cannot be combined with direct spark [help: engine_configuration], because injection 13 to 16 and ignition 9 to
  12 share pins [help: output_limitations].
- G5 Core plug-ins have injector drives 1 to 8 [help: output_limitations].
- With 8 drives: 5 or 6 cylinders staged must use Sequential/Multi-Point Staged, 8 or more cylinders Group/Staged
  [help: injectionmode].
- Unused drives are free as auxiliary outputs [help: active_drives]. On a DI engine the spill valve also needs a
  spare injection or ignition drive, see [fuel-extra-2.md](fuel-extra-2.md).

Semi-Sequential pairs given by the help [help: injectionmode].

| Engine | Pairs on drive 1, 2, 3, ... | Timing effect |
| --- | --- | --- |
| 6 cylinder, 1-5-3-6-2-4 | 1+5, 2+4, 3+6 | Fuel waits 120 degrees longer in the higher numbered cylinder |
| 8 cylinder, 1-8-4-3-6-5-7-2 | 1+7, 2+8, 3+5, 4+6 (as the factory Toyota 1UZ-FE) | Does not follow the pairing rule |
| 10 cylinder, 1-10-9-4-3-6-5-8-7-2 | 1+10, 2+7, 3+6, 4+9, 5+8 | Cylinder 10 gets fuel 72 degrees early, cylinder 9 72 degrees late |

The rule: pair cylinders that are neighbours in the firing order, on the drive of the lower cylinder number
[help: injectionmode].

## 2. Active Drives and Injection Rate

- `Active Drives` exists only in the three group modes: `INJ1-2`, `INJ1-4`, `INJ1-6`, `INJ1-8`, `INJ1-10`,
  `INJ1-12`, `INJ1-16` [help: active_drives]. The page marks 10, 12 and 16 as "G5 Voodoo Pro only", although the
  Voodoo Neo 6 has 12 drives and the Pro V2 has 16 [help: active_drives, injectionmode]. Check the list in PCLink
  for those two.
- `Injection Rate Per Engine Cycle` exists in the group modes and Sequential/Multi-Point Group Staged. Options 1,
  2, 4; Single-Point Group has 1 to 12 [help: injection_rate].
- Interval of one injector = cycle / rate, with a cycle of 720 degrees on a 4 stroke and 360 on a 2 stroke
  [help: injection_rate].

| Mode | Rate 1, 4 stroke | Rate 2 | Rate 4 | Offset between the two groups |
| --- | --- | --- | --- | --- |
| Single-Point Group | 720 | 360 | 180 | none |
| Multi-Point Group | 720, offset 360 | 360, offset 180 | 180, offset 90 | half the interval, odd against even |
| Group/Staged | 720 | 360 | 180 | none between primary and secondary |
| Sequential/Multi-Point Staged, secondaries only | 720, offset 360 | 360, offset 180 | 180, offset 90 | half the interval between the two secondary groups |

All values are halved on a 2 stroke [help: injection_rate].

- Single-point: typically half the number of cylinders on a 4 stroke, for one shot per TDC [help: injectionmode].
- Each extra event per cycle opens the injector once more, so it costs one more dead time and shortens the
  effective pulse; at rate 4 an idle pulse falls into the non-linear range or below `Min Effective Pulse Width`.
  The help does not say whether `Injection Effective PW` is shown per event or per cycle.
- `Accel Decay` counts injection events, so the rate also changes how long acceleration enrichment lasts
  [help: accelenrichment].
- Changing `Injection Rate` broke the RPM reading before 6.26.11 / 7.3.11
  [help: ecu_firmware_version_information].

## 3. Injector flow and pressure

Path: Fuel > Fuel Setup > Injector Setup.

| Setting | Meaning |
| --- | --- |
| `Injector Flow @ Rated Pressure` | cc/min **per cylinder**, primary injectors only when staged. Modelled modes only, and for `Inst. Fuel Consumption` |
| `Injector Rated Fuel Pressure` | Differential pressure at which that flow was measured. Modelled modes only |
| `Traditional Mode Fuel Flow Table` | `Traditional` only: switches the `Fuel Flow Table` on, the flow of **one** injector in cc/min, used only for the fuel consumption runtimes. Axis `Differential Fuel Pressure` with a pressure sensor, else `MGP`; without a sensor on a constant pressure system also `Differential Fuel Pressure`, with the `Fuel Pressure` error value set to the real pressure |
| `Fuel Usage Fudge Factor` | Multiplier on newly counted fuel use. No effect on injection |

All rows: [help: injector_setup].

- The two settings are one data point. 550 cc/min at 300 kPa entered with 400 kPa makes the ECU believe the
  injector is smaller than it is at 300 kPa, and the engine runs rich (about 15% by the square root law
  [assumed]).
- Directions: flow entered too high, or rated pressure entered too low, makes the pulse too short: **lean**. Flow
  too low or rated pressure too high: **rich**. Size and correction: [lambda-2.md](lambda-2.md) section 8.
- Flow changes with the fuel; petrol data are not valid for alcohol [help: fuel_equation_mode, multi_fuel].
- In `Traditional` flow and pressure are not inputs. A new regulator pressure or new injectors need a new
  `Master Fuel` and new dead times [help: master, first_time_startup].

## 4. Dead time

Added to the effective pulse. It depends on battery voltage, differential fuel pressure and drive type (saturated
or peak and hold) [help: injector_setup].

- `Deadtime Table`: 2D with a fixed battery voltage axis, or 3D with free axes. The choice applies to the primary
  **and** secondary tables [help: injector_setup].
- For pressure correction use 3D with `Differential Fuel Pressure` on the Y axis; needs MAP and fuel pressure
  sensors [help: injector_setup]. In the modelled modes this value also exists without a pressure sensor in
  `Returnless`, but it is constant in `MAP Referenced` and 0 in `None - No FP Correction` [help: fuel_runtimes].
- With a 1:1 referenced regulator the differential pressure is constant and only voltage matters
  [help: injector_setup].
- Values must rise as voltage falls. Typical: just under 1 ms at 14 V and 3 bar [help: injector_setup].
- Negative values down to -1 ms are allowed from 6.26.11 / 7.3.11 for direct injectors that open faster than they
  close [help: ecu_firmware_version_information, injector_setup].
- The injectors must share the ECU's supply, otherwise the ECU corrects with a voltage the injector does not see
  [help: fuel_injector_drives].

Finding it [help: first_time_startup].

- Flow bench: working pressure, fixed voltage, find the shortest pulse that still flows. Repeat per voltage.
- On the engine: warm, stable mixture, precise wideband. Load the electrical system (for example by removing the
  alternator main fuse) and trim the dead time cells as voltage falls so that lambda stays constant. Keep the
  curve smooth.
- Any change of fuel pressure or injectors needs new values.

Log signs: lambda moves lean as `Batt Voltage` drops while the target is constant means dead times that are too
flat [help: injector_setup]. The error is largest where `Injection Effective PW` is short: 0.1 ms is 5% at 2 ms
and 1% at 10 ms.

## 5. Short pulse width adder

`Injector Short Pulse Width Adder Table`: ms added as a function of effective pulse width, for the non-linear
range, often below 4.0 ms [help: injector_setup]. Data sheets call it "GM Small Pulse Adder"
[help: injector_setup].

- Without data, set the whole table to 0 [help: injector_setup]. A copied table from another injector is worse
  than none.
- The adder may be negative: the Link EV14 table below is.

Injector Dynamics ID1000 example of the help, ms [help: injector_setup].

| Effective PW | 0 | 0.125 | 0.25 | 0.375 | 0.5 | 0.625 | 0.75 | 0.875 | 1.0 | 1.25 | 1.5 | 1.75 | 2.0 | 2.5 | 3.0 and up |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Adder | 0 | 0.173 | 0.134 | 0.101 | 0.077 | 0.059 | 0.047 | 0.038 | 0.031 | 0.023 | 0.019 | 0.015 | 0.011 | 0.006 | 0 |

## 6. Calibration data in the help

Link Bosch EV14 1000C: flow 880 cc/min, rated pressure 300 kPa, `Min Effective Pulse Width` 0.250 ms
[help: injector_calibrations]. The "1000" in the name is not the flow at 300 kPa.

Dead time, ms [help: injector_calibrations].

| kPa | 8 V | 9 V | 10 V | 11 V | 12 V | 13 V | 14 V | 15 V |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 200 | 2.39 | 2.15 | 1.97 | 1.83 | 1.72 | 1.64 | 1.58 | 1.51 |
| 250 | 2.27 | 1.98 | 1.73 | 1.62 | 1.45 | 1.35 | 1.25 | 1.20 |
| 300 | 2.22 | 1.85 | 1.58 | 1.41 | 1.23 | 1.12 | 1.01 | 0.94 |
| 350 | 2.21 | 1.76 | 1.45 | 1.24 | 1.06 | 0.93 | 0.79 | 0.72 |
| 400 | 2.24 | 1.70 | 1.35 | 1.10 | 0.90 | 0.77 | 0.61 | 0.51 |

- In this table dead time **falls** with pressure above 8 V. Many other injectors show the opposite, so check the
  source of the data before copying the trend.

Short pulse adder, ms; 0 from 0 to 1.125 ms and from 3.0 ms up [help: injector_calibrations].

| PW | 1.25 | 1.375 | 1.5 | 1.625 | 1.75 | 1.875 | 2.0 | 2.125 | 2.25 | 2.375 | 2.5 | 2.625 | 2.75 | 2.875 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Adder | -0.050 | -0.140 | -0.100 | -0.100 | -0.125 | -0.140 | -0.140 | -0.125 | -0.120 | -0.075 | -0.075 | -0.050 | -0.025 | -0.030 |

No other injector is listed on that page. The vendor's knowledge base announces injector data shipped with PCLink
from version 7.9 [web: kb-first-start]; 7.8.2 does not have it [pclink: Calibrations]. DI and port injector flows
measured on two Toyota engines are in [fuel-extra-2.md](fuel-extra-2.md).

## 7. Min Effective Pulse Width

The shortest effective **and** shortest actual pulse the ECU allows, primary injectors only
[help: min_effective_pulse_width].

- If either the effective PW or effective + dead time + adder is below the limit, the ECU raises the effective PW
  until the smaller of the two equals the limit [help: min_effective_pulse_width].
- With a positive dead time the effective PW is the smaller one and is clamped. With a negative dead time (DI)
  the actual PW decides [assumed: follows from the rule].
- It works per injector when cylinder trims (closed loop, knock fuel, individual cylinder) are active. The
  displayed values do not include those trims [help: min_effective_pulse_width].
- Secondary and tertiary injectors use `Sec PW Lockout` and `Ter PW Lockout` instead
  [help: min_effective_pulse_width].
- The value belongs to the injector data sheet [help: min_effective_pulse_width].

Log sign: `Injection Effective PW` flat at one value on overrun or idle while `Fuel Table 1`, MAP or trims move,
and lambda goes rich against the target. Closed loop then sits at `Min Clamp`, because the ECU cannot shorten the
pulse. The cure is a lower rate in a group mode, lower pressure, smaller primary injectors or staging, not lower
VE numbers.

The clamp logic changed slightly in 6.26.11 / 7.3.11 [help: ecu_firmware_version_information].

## 8. Duty cycle and fault 122

- `Injector Duty Cycle` is the percent of time the injector is open; the help advises to stay below 90% at full
  power [help: fuel_runtimes]. The shipped display limits warn at 90 and flag an error at 95
  [pclink: DefaultParameterConfig.rtcr].
- Check (sequential, 4 stroke): duty % = `Injection Actual PW` ms x RPM / 1200. 18.506 ms at 705 RPM is 10.9%, as
  shown in a sample log [web: sample-pc-log-csv]. At rate 2 the interval halves, so the same total fuel shows a
  higher duty through the second dead time.
- Available time per cycle: 20 ms at 6000 RPM, 15 ms at 8000 RPM on a 4 stroke.
- `Injector Duty Cycle Fault Value`: threshold of fault 122; requested duty must exceed it for 200 ms without a
  break; primary **or** secondary duty can trigger it; typical 90 to 100% [help: injdc_fault].
- The fault list describes 122 as "Maximum Injector Duty Cycle Reached" at 100% [help: ecu_fault_codes]. The
  vendor's web list ([fault codes](https://support.linkecu.com/pclink/latest/fault-codes)) says the same. The entered
  value is the likely trip point [assumed]. Read `Injector Duty Cycle Fault Value` and the logged duty.
- Badly tuned acceleration enrichment can trigger 122 [help: ecu_fault_codes]. Check `Accel Fuel` at the moment
  of the fault before you blame the injectors.
- Direct injectors above 50% duty: engine misfire and a fault code [help: di_pump_control_tuning], see [fuel-extra-2.md](fuel-extra-2.md).

## 9. Injector drive hardware

- Drives switch to ground; the injector gets switched 12 V from the ECU's supply [help: fuel_injector_drives].
- 5 A maximum per drive, saturated, unprotected [help: fuel_injector_drives]. No G4X or G5 ECU has peak and hold
  drivers [help: fuel_injector_wiring_setup_tech_note], although the dead time text mentions them.
- High impedance is above 6 Ohm and needs no ballast; below 6 Ohm a ballast is needed
  [help: fuel_injector_drives]. Up to two injectors per drive, high impedance or with ballast
  [help: high_impedance_injectors, low_impedance_injectors].
- Ballast per injector, in series: 2.2 Ohm for injectors below 2 Ohm (one injector per drive only), 4.7 Ohm for 2
  to 6 Ohm, 50 W type [help: low_impedance_injectors].
- Current = battery voltage / (injector + ballast), summed over the injectors on the drive. Two 2 Ohm injectors
  with 4.7 Ohm each at 12 V draw 3.58 A [help: fuel_injector_wiring_setup_tech_note].
- A ballast slows opening, so data sheet dead times measured without it are too short.
- Plug-in specifics (which vehicles need ballast or jumpers): [plugins.md](plugins.md).

## 10. Injector Drive Reallocation

`Off`: channels go to the drives of section 1. `On`: the `Injector Drive Reallocation` table maps each channel of
the fuel equation (X axis) to a physical drive (cell value) [help: injector_drive_allocation].

- Example: X 1 to 8 with values 5, 6, 7, 8, 1, 2, 3, 4 swaps primaries and secondaries on a 4 cylinder with two
  injectors per cylinder [help: injector_drive_allocation] [img: injreallocexample.png].
- Added in 6.24.370 / 7.1.370 [help: ecu_firmware_version_information].
- With reallocation on, `Injector Test` selects the channel, not the drive [help: injector_test].
- Two channels with the same drive number, or a missing one, leave a cylinder without fuel or feed one twice. The
  help does not say whether PCLink refuses such a table.

## 11. Injector Test

Works only at 0 RPM [help: injector_test].

| Option | Action |
| --- | --- |
| `OFF` | No test |
| `Inj X (2ms 10Hz)` | Channel X pulses 2 ms at 10 Hz until `OFF` |
| `Adv Test Inj 1` | Drive 1 only: `Test Injection Counts`, `Test Injection Frequency`, `Test Injection PW`, then returns to `OFF` |

- Example: 30 counts, 10 Hz, 5.0000 ms runs 3.0 s [help: injector_test].
- The fuel pump does not run during the test. For flow tests set the pump output to `Test (On)` and set it back
  to `Fuel Pump` afterwards [help: injector_test]. A pump output left on `Test (On)` runs the pump all the time.
- The test pulse is a plain on time: whether dead time is added is not stated.
- From 6.30.2 / 7.7.2 test modes are forced off at power up; before 6.31.2 / 7.8.2 the test ignored the
  `Inversed with pull-up` DI drive mode [help: ecu_firmware_version_information].
- Flow at two pulse widths on the same pressure and voltage gives slope and dead time: dead time = PW1 - flow1 x
  (PW2 - PW1) / (flow2 - flow1).

## 12. Fuel consumption values

| Runtime | Content |
| --- | --- |
| `Accumulated Fuel Consumption` | Fuel since reset: includes prime, first crank prime, cylinder, knock, closed loop and long term trims and acceleration fuel; excludes asynchronous injection |
| `Inst. Fuel Consumption` | cc/min, from the change of the accumulated value |
| `Accumulated Distance`, `Accumulated Fuel/Distance`, `Instantaneous Fuel/Distance` | Use `Driven Wheel Speed`; show 0 without speed or distance |
| `Fuel Left` (log: `Fuel left`) | Virtual fuel tank, see [chassis.md](chassis.md) |

All rows: [help: fuel_usage_runtimes].

- In `Secondary Extra` staging all secondary fuel is missing from the count [help: fuel_usage_runtimes].
- Needs correct dead times, short pulse data, flow and pressure; in `Traditional` the `Fuel Flow Table` must be
  on [help: fuel_usage_runtimes].
- Units follow the speed unit option: l and l/100km, or gal(US) and mpg(US) [help: fuel_usage_runtimes].
- Use it as an independent check of injector data: measured tank fuel against `Accumulated Fuel Consumption`.
  Correct the injector data first and leave the fudge factor at its neutral value.

## 13. Runtime values to log

`Injection Effective PW`, `Injection Actual PW`, `Injection Deadtime`, `Injector Duty Cycle`, `Batt Voltage`,
`Differential Fuel Pressure`, `Fuel Pressure`; the staged versions end in `(Sec)` and `(Ter)` (a 2023 log has
`Injector PW (Sec)` and `Injection Deadtime(Sec)` [web: sample-pc-log-csv]); with two DI rails
also `Injection Actual PW Bank 2`, `Injection Effective PW Bank 2`, `Injector Duty Cycle Bank 2`
[help: fuel_runtimes]. `Injection Actual PW (Sec)` exists from 6.26.11 / 7.3.11
[help: ecu_firmware_version_information].

## 14. Flaws to look for

| Finding | Why |
| --- | --- |
| Dead time table flat over voltage, or falling as voltage falls | Must rise as voltage falls [help: injector_setup] |
| `Injection Deadtime` constant in a log while `Batt Voltage` moves | 2D table not filled, or the wrong axis in 3D |
| Short pulse table equal to the ID1000 example with other injectors | Example data left in the tune [help: injector_setup] |
| Flow entered per injector on an engine with fewer or more injectors than cylinders | Setting is per cylinder [help: injector_setup] |
| `Injector Flow` reduced for first start and never restored | [help: first_time_startup] |
| Low impedance injectors, no ballast | 3 Ohm at 14 V draws 4.67 A, two on one drive exceed 5 A [help: fuel_injector_wiring_setup_tech_note] |
| Staged engine, mode changed between group and sequential staging | Drive order differs, section 1 |
| Sequential mode without cam sync | Mode needs the 720 degree position [help: injectionmode] |
| Fault 122 with moderate steady duty | Acceleration enrichment peak, or a low fault value |

## 15. Not documented

- Whether pulse widths in group modes are shown per event or per cycle, and how the modelled mode divides the
  fuel over several events. Test: change the rate at steady idle and compare `Injection Effective PW`.
- Behaviour above 100% requested duty.
- Default dead times and flows. Read the tune.
