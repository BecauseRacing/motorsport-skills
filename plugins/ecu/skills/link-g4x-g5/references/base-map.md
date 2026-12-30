# Link G4X and G5: base map for a new engine

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Questionnaire
- 2. Choosing the starting point
- 3. Loading it
- 4. What must be set, in order
- 5. Calculations: injectors and fuel
- 6. Calculations: load, limits, trigger, knock window
- 7. Starting values for the tables
- 8. First start
- 9. When a part changes later
- 10. Tune from G4X to G5, or from one model to another
- 11. Flaws to look for
- 12. Not documented

From "here is my engine" to a tune that cranks, syncs, fires and idles. The result is for the first start and light
load only. The work after that is in [tuning-workflow.md](tuning-workflow.md). The agent cannot open or write a
tune file: it hands over a settings list and `.lte` tables, and the tuner enters them in PCLink.

## 1. Questionnaire

An unknown in the last column stops the job until somebody measures or looks it up.

| Ask | Feeds | Never assume |
| --- | --- | --- |
| ECU model, hardware version on Atom and Monsoon, firmware, plug-in board revision | Pins, features, sample map | any of these |
| Engine code, capacity, cylinders, 2 stroke, 4 stroke or rotary, firing order, odd fire angles | `Number of Cylinders`, `Engine Type`, `Firing Order Table`, `Custom TDC`, `Engine Capacity` | firing order |
| Crank wheel, cam wheel, sensor types | `Trigger Mode`, trigger 1 and 2 settings | the mode |
| Injectors: part number, flow **and its pressure and fuel**, dead time over voltage, impedance, number per cylinder | `Injector Setup`, ballast | flow without pressure |
| Fuel system: regulator referenced to manifold or not, base pressure with pump on and engine stopped, pressure sensor and its scale | `Fuel System Type`, `Base Fuel Pressure` | the type |
| Fuel | `Stoichiometric Ratio`, `Fuel Density`, coefficient | ethanol content |
| MAP sensor type and range, IAT position, ECT and IAT curves | Calibrations, `Charge Temp Approximation Table` | the curve |
| Throttle: cable, electronic, one per cylinder | `Equation Load Source`, table axes, e-throttle setup | |
| Aspiration, wastegate spring, target boost | `MAP Limit`, load axes, boost | the boost |
| Coils: per cylinder, wasted, distributor; igniter inside or not; dwell data | `Ignition Mode`, `Spark Edge`, dwell table | igniter, dwell |
| Variable cams | `Cam Control Mode` | |
| Wideband: internal, Link CAN-Lambda, analog with its output scale | `Lambda Sensor Control`, calibration | the scale |
| Agreed rev limit, minimum oil pressure | Limits | the rev limit |

## 2. Choosing the starting point

The help calls sample settings a way to shorten setup time and **not** recommended tuning values
[help: base_configuration]. The folder `Sample Maps` holds 67 files; only the names can be read
([engines.md](engines.md) section 14). In this order:

| Case | Take | Watch |
| --- | --- | --- |
| Plug-in ECU in its car | Its own map by board revision, model year, starter type | Tables in [plugins.md](plugins.md) section 1 and [plugins-setup.md](plugins-setup.md) sections 3 to 5 |
| Wire-in ECU, engine has a plug-in or an engine sample | That map, loaded into the connected wire-in ECU | Pins and features are adapted at loading; check all of them |
| Wire-in ECU, engine on an engine page only | Default map of the model, plus the engine page | [engines.md](engines.md), [engines-2.md](engines-2.md), [engines-n-z.md](engines-n-z.md) |
| Wire-in ECU, unknown engine | Default map of the model | Trigger from a scope capture |

Names for wire-in ECUs [pclink: Sample Maps]:

| File | For |
| --- | --- |
| `Atom 1UZ sample map.pclx`, `Monsoon Honda K20. Modeled fuel. CLL. Launch. Sample map.pclx` | Engine samples for the small G4X |
| `Storm sample map.pclx`, `Fury default map.pclx`, `Xtreme default map.pclx` | G4X |
| `GM LSx Gen3 Cable throttle Xtreme base map.pclx`, also `Gen3 DBW`, `Gen4 Cable throttle`, `Gen4 DBW` | LS engines, Xtreme |
| `Voodoo Neo 4 default map.pcl5`, `Voodoo Neo 6 default map.pcl5`, `Voodoo Pro default map.pcl5`, `Voodoo Pro V2 default map.pcl5` | G5 |
| `Ford Ecoboost 2.0 R9DA Voodoo + Link DI4 driver.pcl5` | Direct injection on a G5 with the Link DI driver |

- A G4X sample may be loaded into any G4X or G5 ECU; a `.pcl5` does not open on G4X [web: kb-configuring-a-tune].
  So the plug-in samples are usable for a Voodoo as well.
- A fresh wire-in ECU already holds its sample map. Connect and save it before anything else
  [web: kb-configuring-a-tune].
- `not tuned` in a name means what it says. `7Bar` means the calibration of the 7 bar on-board sensor
  ([engines.md](engines.md) section 14).
- Ask for the fuel mode of the chosen map first. The names give it only for a few (`Modeled fuel`, `modelled`,
  `traditional`). `Traditional` is the vendor's advice for running an existing map without a new tune, `Modelled`
  only with exact data [help: fuel_equation_mode].
- Keep an untouched copy. It is the reference for Compare, so that every later review shows only what was changed.

## 3. Loading it

1. Connect to the ECU, then `File > Open`; large files take minutes [help: base_configuration]. Connecting first
   makes PCLink fit inputs, outputs and features to the real ECU [web: kb-configuring-a-tune].
2. Opening a tune while online writes it into the ECU. Save what was in it before ([pclink.md](pclink.md) section
   3).
3. Update the firmware before the setup, not after ([pclink.md](pclink.md) section 10).
4. Go through every used pin against the loom: `Auxiliary Outputs`, `Digital Inputs`, `Analog Inputs`.
5. `F4` and `F2`. A new ECU also needs its unlock code before it reads engine speed ([pclink.md](pclink.md) section
   9).

## 4. What must be set, in order

The plug-in manual's list before the first start: firmware version, base configuration, MAP calibration, TPS
calibration, IAT selection, ignition mode, inputs and outputs, trigger calibration [help: pre-start_configuration].
For a wire-in ECU the same list grows to:

| Step | Settings | Check | Detail |
| --- | --- | --- | --- |
| 1 Engine | `Number of Cylinders`, `Engine Type`, `Firing Order Table`, `Custom TDC` | TDC list in firing order | [ignition-2.md](ignition-2.md) sections 1 and 2 |
| 2 Fuel mode | `Injection Mode`, `Fuel Equation Mode`, `Equation Load Source` | Mode possible with this ECU and sync | [fuel-2.md](fuel-2.md) section 1, [ignition-2.md](ignition-2.md) section 4 |
| 3 Fuel data | Modelled: `Engine Capacity`, `Fuel System Type`, `Base Fuel Pressure`, stoich, density, coefficient. Traditional: `Master Fuel` | Section 5 | [fuel.md](fuel.md) section 4 |
| 4 Injectors | Flow per **cylinder** with its pressure, dead times, short pulse adder, `Min Effective Pulse Width` | Section 5 | [fuel-2.md](fuel-2.md) sections 3 to 7 |
| 5 Ignition | `Ignition Mode`, `Spark Edge`, dwell table, `Maximum Advance` | Dwell from the coil data | [ignition.md](ignition.md) sections 10 and 11 |
| 6 Trigger | `Trigger Mode` first, then types, pull-ups, edges, arming, `Sync Mode` | Scope capture | [trigger.md](trigger.md) sections 2 to 6 |
| 7 Sensors | MAP, BAP, ECT, IAT, TPS, fuel and oil pressure, lambda: source, calibration, error limits, `Error Value` | Key-on values | [sensors.md](sensors.md) |
| 8 Outputs | Fuel pump, fans, tacho, idle actuator, hold power, `Active State` | Output tests | [outputs.md](outputs.md), [outputs-functions-2.md](outputs-functions-2.md) |
| 9 Throttle, idle | TPS or e-throttle calibration; idle in open loop | Plate and valve move the right way | [ethrottle.md](ethrottle.md) section 16, [idle.md](idle.md) section 14 |
| 10 Cams | Preset mode; targets 0 for the first start | - | [vvt.md](vvt.md) section 2 |
| 11 Limits | Section 6 | Mode is a cutting mode | [protection.md](protection.md) |
| 12 Off for now | Closed loop lambda, knock retard, launch, anti-lag, nitrous, traction, torque management | Prefer `Disabled` where the function has it | [tables.md](tables.md) section 5 |
| 13 Boost | Open loop, duty table 0, after checking that 0% gives the lowest boost [web: kb-configuring-a-tune] | Spring pressure on the first pull | [boost.md](boost.md) section 11 |

Combinations of `Equation Load Source` and axes [assumed: summary]: one throttle, steady manifold pressure:
`Load=MAP` with an `MGP` axis. One throttle per cylinder: `TPS(Main)` on the axis. All vendor cases:
[fuel.md](fuel.md) section 3.

## 5. Calculations: injectors and fuel

Physics in the form of [fuel.md](fuel.md) section 1. The vendor prints no formula for the modelled mode, so use the
results as starting values and plausibility checks.

**Flow at another pressure.** flow2 = flow1 x sqrt(p2 / p1). 880 cc/min at 300 kPa is 1016 cc/min at 400 kPa. In
the modelled modes do **not** convert: enter the flow with the pressure it was measured at, and the ECU does the
rest.

**Flow per cylinder.** `Injector Flow @ Rated Pressure` is per cylinder: a V8 with 4 injectors gets half of one
injector's flow, staged engines the primary set only [help: injector_setup].

**Pulse width and duty at a planned point** (cylinder 500 cc, 40 C charge, petrol 14.7 and 0.745 g/cc, 880 cc/min):

| | Mid load: VE 80, 50 kPa, lambda 1.00 | Full load: VE 100, 200 kPa, lambda 0.80 |
| --- | --- | --- |
| Air per cylinder | 0.223 g | 1.113 g |
| Fuel per cylinder | 15.1 mg | 94.7 mg |
| Effective pulse | 1.39 ms | 8.66 ms |
| Duty at 7000 RPM, sequential, 1.0 ms dead time | - | (8.66 + 1.0) x 7000 / 1200 = 56% |

- The help advises less than 90% ([fuel-2.md](fuel-2.md) section 8). Leave room for enrichment, cylinder trims and
  a falling fuel pressure.
- Same engine on E85 (9.8, 0.7824 g/cc) and the same injector: 12.4 ms and 78%. The factor against petrol is (14.7
  / 9.8) x (0.745 / 0.7824) = 1.43 at equal lambda.
- On a returnless system use the differential pressure at the boost planned: rail minus `MGP`. 400 kPa rail at 100
  kPa boost leaves 300 kPa.

**`Master Fuel` for `Traditional`.** Definition: pulse in ms at table value 100 and 100 kPa, without corrections
[help: master]. The aim is a table value near 50 at mid load [help: master, fuel_tuning_procedure]. From the mid
load column above:

```
Master Fuel = effective pulse x (100 / table value) x (100 / load kPa)
            = 1.386 x (100 / 50) x (100 / 50) = 5.54 ms
Table value at full load = 8.66 / 5.54 x (100 / 200) x 100 = 78   [Open Loop Lambda Correction OFF]
                         = 78.1 x 0.80 = 62.5                      [ON: the target is divided out]
```

78 is inside the vendor's typical 75 to 85 for full power [help: fuel_tuning_procedure]. With
`Charge Temp Correction` on, the reference temperature is not documented, so the first value can be off by several
percent.

**Dead time table.** Fill it per voltage from the data for **this** injector. With a 1:1 referenced regulator take
the row of the base pressure and use the 2D table; with changing differential pressure use 3D on
`Differential Fuel Pressure` ([fuel-2.md](fuel-2.md) section 4). Data in other voltage steps: interpolate linearly.
Example Link EV14 1000C at 300 kPa: 13 V 1.12 ms, 14 V 1.01 ms ([fuel-2.md](fuel-2.md) section 6), so 13.5 V is
1.07 ms. Values must rise as voltage falls.

**Short pulse adder.** From the data sheet; without data set the whole table to 0 [help: injector_setup]. The
numbers printed on the help page belong to the Injector Dynamics ID1000.

**Prime and other tables in ms** scale with the injector: new ms = old ms x old flow / new flow, times 1.43 for
petrol to E85. That applies to `Pre-Crank Prime Time`, the idle load trims and `Accel Fuel` in `Pulse Width` mode.
Whether the prime time contains the dead time is not stated, so check a short prime on the engine.

**VE from a logged pulse**, for example when a running `Traditional` tune is moved to `Modelled`:

```
VE % = 100 x PW ms x (flow / 60000) x density x lambda x stoich x 287 x (charge temp C + 273) / (load kPa x cc)
     = 100 x 1.386 x 0.014667 x 0.745 x 1.00 x 14.7 x 287 x 313 / (50 x 500) = 80
```

Use the **measured** lambda and the effective pulse without trims, `flow` at the real differential pressure. It
gives starting cells, not a conversion: the help says that the numbers of the two modes mean different things, and
the table needs a new tune ([fuel.md](fuel.md) section 2).

## 6. Calculations: load, limits, trigger, knock window

| Task | Calculation | Example |
| --- | --- | --- |
| Boost to absolute | MAP = BAP + boost | 1.0 bar at 98 kPa: 198 kPa |
| Top row of `MGP` axes | Highest boost plus overshoot | 100 kPa planned: last row 130 or more |
| Linear sensor | value = A + (V - Va) x (B - A) / (Vb - Va) | `Link 4 Bar` at 2.98 V: 20 + 2.78 x 82.6 = 250 kPa ([sensors-2.md](sensors-2.md) section 2) |
| RPM limit seen by the driver | Cut starts at limit - `Limit Control Range` | 7000 with 200: from 6800 |
| `MAP Limit` | Target + overshoot + `Limit Control Range`, absolute | 200 + 15 + 10: at least 225 kPa |
| Trigger offset from the light | New = old + locked angle - angle seen (BTDC) | Locked 10, seen 6: +4 ([trigger.md](trigger.md) section 7) |
| Timing jump of one tooth | 360 / `Tooth Count` | 60 teeth: 6 deg |
| Knock window | `Window Length` + `Ignition Retard Limit` < shortest firing interval | V8: under 90 ([knock.md](knock.md) section 6) |
| Knock filter | 1800 / (3.14 x bore mm) kHz | 86 mm: 6.7 ([knock.md](knock.md) section 5) |
| Wheel speed | Teeth / tyre diameter m x 31.83 | 48 teeth, 0.64 m: 2387 ([chassis.md](chassis.md) section 1) |
| Spark interval for dwell, distributor | 120000 / (RPM x cylinders) ms | 8 cyl, 7000: 2.14 ([ignition.md](ignition.md) section 10) |

Limits for the first runs:

- `RPM Limit` low and flat, in a cutting `Limit Mode`. The vendor's typical limiter values are in
  [protection.md](protection.md) section 3.
- `MAP Limit` a little above spring pressure. In absolute pressure: 150 typed as boost trips at 0.5 bar.
- Oil pressure through `GP RPM Limit 1`, built from the help's example with a shorter `Activation Delay`
  ([protection.md](protection.md) section 5).
- If the e-throttle is still being set up, `Setup Mode` has no shutdown. Do not start the engine in it.

## 7. Starting values for the tables

The references hold no universal VE or spark table, and the sample tunes cannot be read. In order of value:

1. The tables of the sample map for the same engine, kept as they are.
2. Tables from a running tune of the same engine with another ECU, moved by axis **value**, with the unit and
   meaning checked: VE or pulse, MAP or `MGP`, BTDC. Compute cells between two source points with
   `link_table.py interp`.
3. A logged pulse turned into VE (section 5).
4. A smooth estimate by the tuner. Mark every such table "never run" in the job file.

| Table | Start | Reason |
| --- | --- | --- |
| Fuel | Same factor over the whole map until idle runs, then cells | Shape is wrong anyway; scale first |
| `AFR/Lambda Target Table` | Real targets from the start | Tools and closed loop aim at it ([fuel.md](fuel.md) section 9) |
| `Charge Temp Approximation Table` | The map's own; falls with speed and load | [fuel.md](fuel.md) section 5 |
| IAT fuel correction | Off in `Modelled` or with charge temperature correction | Density would count twice |
| 4D, 5D, table 2, cylinder trims | Off or 0 | One base first |
| Warm-up, post-start, crank | The map's own | Percent tables survive an injector change, ms tables do not |
| Ignition | The map's own, or the tuner's estimate; trims 0 | Compare with a light only against `Ignition Angle` |
| Dwell | Coil data over battery voltage | No values in the help |
| Knock threshold | Not used yet | Must be measured |
| Boost duty | 0 | Lowest boost |

Axis check for each table: highest planned load and speed inside the axis; `MGP` rows to -100 kPa for vacuum; no
two equal centres; the fuel table has 22 columns and 20 rows at most ([tables.md](tables.md) section 3). Answer the
interpolation question after an axis change on purpose ([tables.md](tables.md) section 4).

## 8. First start

**Before cranking.** From [help: first_time_startup] unless marked.

| Check | Good |
| --- | --- |
| Key off and on | Pump primes for a moment |
| `TPS (Main)` | 0 to 100%. E-throttle: `APS (Main)`, `APS (Sub)`, `TPS (Main)`, `TPS (Sub)` right, plate follows the target |
| `MAP` | About 101 kPa at sea level, else equal to `BAP` |
| `ECT`, `IAT` | Present temperatures |
| Digital inputs | Change as operated |
| Fuel data | `Master Fuel`, or capacity, base pressure, fuel properties, flow and rated pressure |
| `Engine Kill` | Not `Active` ([protection.md](protection.md) section 8) |
| `Ignition Power` | `ON`, on ECUs that can run from USB ([pclink.md](pclink.md) section 2) |
| Base timing | Set while cranking with injection off, stored; `Injection Mode` **switched back on** ([plugins-setup.md](plugins-setup.md) section 11) |
| Fault codes | None [assumed] |

**Start.**

1. Start an ECU log that covers cranking, or a PC log with `F8`. Channels: the core set of
   [tuning-workflow.md](tuning-workflow.md) section 3 plus `Crank Enrich`, `Prime Fuel`, `Injection Actual PW`,
   `Trig1 Signal`, `Trig2 Signal`, `Trigger 1 State`, `Oil Pressure`, `Fuel Pressure`.
2. Crank. Some throttle can be needed. One or two counts of the trigger error counter in the first turn are normal;
   a rising count is a trigger setup fault, so stop there [help: first_time_startup].
3. Correct the mixture with **one** number [help: first_time_startup]:

| Mode | To enrich | Afterwards |
| --- | --- | --- |
| `Traditional` | Raise `Master Fuel` | Keep; rescale later so that mid table is near 50 |
| Modelled modes | Lower the injector flow | **Put the true flow back**, correct VE or data |

4. With the internal or Link CAN wideband and `Run When Stalled` = `No`, lambda comes only about 30 s after the
   start ([lambda.md](lambda.md) section 2). Judge the first seconds by pulse width and engine behaviour.
5. Running: oil pressure [assumed], then the light. Warm up, repeat the base timing, store
   [help: first_time_startup].
   Reading at 2000 to 4000 RPM [help: trigger_calibration].

**It does not start.** Do not go on cranking; read the log in this order:

| Log | Then |
| --- | --- |
| `Engine Speed` 0 or jumping | Unlock code, `Trig1 Signal`, scope: [trigger-2.md](trigger-2.md) section 6 |
| Speed steady, `% Fuel Cut` and `% Ignition Cut` 100 | `Engine Kill` sources: [protection.md](protection.md) section 8 |
| Speed steady, `Injection Actual PW` 0 | `Injection Mode` still `OFF`, or no sync for this mode |
| Pulse present, no fuel pressure | Pump output, relay, `Active State` |
| Pops back, or fires at the wrong time | Offset wrong by 360 deg, firing order: [ignition-2.md](ignition-2.md) section 11 |
| Fires and dies past 400 RPM | Step from crank to post-start: [fuel-start-transient.md](fuel-start-transient.md) section 6 |
| `Batt Voltage` near 7 V while cranking on G4X | Supply reset: [hardware.md](hardware.md) section 14 |

**Exit** to the workflow: idles warm, timing confirmed with a light, no counter steps, no fault codes, temporary
aids listed in the job file, `F4` and `F2` done.

## 9. When a part changes later

"New" means it must be entered or tuned again. "Stays" holds only if the tune was right before.

| Change | `Traditional` | `Modelled` | Both |
| --- | --- | --- | --- |
| Injectors, same fuel and pressure | `Master Fuel` x old flow / new flow | Flow and rated pressure; VE stays | Dead times, short pulse adder, `Min Effective Pulse Width`, tables in ms, `Sec/Pri Ratio` |
| Fuel pressure | `Master Fuel` x sqrt(old / new) | `Base Fuel Pressure` only; flow with rated pressure stays | Dead times |
| Fuel type | `Master Fuel` x 1.43 petrol to E85, then check | Stoich, density, coefficient, flow on that fuel, charge cooling; VE nearly stays | Start enrichments, spark, prime |
| Regulator type | Fuel table over load | `Fuel System Type` | Dead time axis |
| MAP sensor | - | - | `Calibration`, `MAP Sensor Calibration`, error limits and `Error Value`; load axes and `MAP Limit` if the range grows |
| MAP or `MGP` axis | - | - | New centres; numbers do not convert by themselves ([tables.md](tables.md) section 4) |
| IAT position | Charge temperature table, IAT trims | same | Fuel table check |
| Capacity | `Master Fuel` x new / old | `Engine Capacity` | Fuel table shape, spark, knock filter for a new bore |
| Cams, intake, exhaust, turbo | Fuel table | VE table | Spark, idle, boost duty, knock threshold |
| Trigger wheel, sensor, cam timing | - | - | Trigger settings, arming, offset with a light, cam `Calibrate` |
| Coils, igniters | - | - | Dwell, `Spark Edge`, `Ignition Delay`; from wasted to direct also wiring and the 360 deg check |
| Lambda sensor or controller | - | - | Source, calibration, exhaust pressure `Sensor Type` |
| Gearbox, final drive, tyres | - | - | Gear ratios, speed calibration, launch table |

- Proof of a clean injector change in `Modelled`: lambda in the same cells is as before. If the error grows towards
  short pulses, dead time or adder data are wrong; if it is constant, flow or rated pressure.
- The rules of section 5 give the first number. A steady point with measured lambda gives the final one.

## 10. Tune from G4X to G5, or from one model to another

What the vendor says:

- A tune file carries its ECU model and firmware version. Loading it into another ECU, or one with newer firmware,
  converts it; any `.pclx` loads into any G4X or G5 ECU; a `.pcl5` does not open on G4X; tunes from newer firmware
  may not open on an older ECU [web: kb-configuring-a-tune].
- For the **Voodoo Pro V2** PCLink moves the **output** pin allocations by itself when a Voodoo Pro or G4X tune is
  loaded [help: pclink_version_information, ecu_firmware_version_information]. The notes name neither inputs nor
  other models.

Procedure:

1. On the old ECU: save the tune, save the CAN File, note the WiFi settings, take screenshots of all pins and of
   every function in use. CAN File and WiFi are not in the tune ([pclink.md](pclink.md) section 11).
2. Loom: compare the A header pin by pin ([pinouts-2.md](pinouts-2.md) section 3). **G5 pin A6 is the ignition
   switch input** and needs switched 12 V; on G4X it was +8 V out, knock or `DI 4`.
3. Update the new ECU, connect, open the old tune, store, save under a new name.
4. Compare the new file with the screenshots, pin by pin:

| Check | Why |
| --- | --- |
| Every output and input pin | Names differ on the same wire: wire A21 is `Aux 1` on G4X, `ADIO 1` on the Pro V2 |
| H-bridge pair and relay setting | `Aux 9/10` becomes `Aux 5/6` on Neo and `Aux 1/2` on the Pro V2 ([pinouts-2.md](pinouts-2.md) section 3) |
| `Ignition Switch` source, `ECU Hold Power` | G5 has `Internal` ([hardware.md](hardware.md) section 8) |
| Idle stepper or 3 wire valve | Other pins, no 4 wire stepper on Neo ([idle.md](idle.md) sections 9 and 10) |
| Diodes and currents of moved loads | [hardware.md](hardware.md) sections 4 and 6 |
| CAN 2 pins, CAN ports and modes | [pinouts-2.md](pinouts-2.md) section 3 |
| Temperature pull-ups, internal MAP sensor | Model dependent ([sensors.md](sensors.md) section 2, [hardware.md](hardware.md) section 3) |
| Internal wideband pins | They move or appear; heater outputs are then taken ([pinouts-2.md](pinouts-2.md) sections 3 and 4) |
| Firmware actions | A G4X tune counts in G4X numbers, including the old rows ([firmware-versions.md](firmware-versions.md) section 3) |

5. Then work as with a new installation: MAP against `BAP`, TPS and pedal calibration, output tests, base timing
   with a light, warm check of lambda. Fuel and spark tables should carry over, because the BAP sensors are
   calibrated and tune files are meant to give an equal state of tune between G4X and G5
   [help: map_sensor_calibration]; confirm it with a log of the same operating points before and after.

- G4 and G4+ tunes: single tables can be exported and imported, but fixed axes need manual setup
  [help: importing_and_exporting_tables]. An old trigger offset is no source ([trigger.md](trigger.md) section 7).

## 11. Flaws to look for

- Sample map values taken as tuned values, or a map of another board revision ([plugins-setup.md](plugins-setup.md)
  section 5).
- `Injector Flow @ Rated Pressure` still at the value of the first start (section 8).
- Flow per injector on an engine with one injector for two cylinders (section 5).
- Fuel data for petrol on an ethanol engine, or the reverse, copied with the sample.
- Dead times of the previous injectors. A `Traditional` map hides it at full load and shows it at idle.
- Load axes of a naturally aspirated sample on a boosted engine: the last row is held above its end.
- Limits of the sample map kept: read them, do not assume that they fit.
- `Trigger Mode` changed after the offset was set: all trigger settings are presets again.
- Outputs of the donor car still active on a wire-in loom, for example a fan function on a pin that now drives a
  relay.
- A tune converted to a G5 without a look at the inputs, because the note on moved pins speaks of outputs only.

## 12. Not documented

- The contents and defaults of the sample maps. PCLink shows them; a Compare of the default map with the tune in
  hand is the quickest way to get them.
- What PCLink does with a function whose pin does not exist on the new model: test offline by opening the tune,
  then look for functions without an output.
- Reference temperature of the charge temperature correction in `Traditional`, needed for an exact `Master Fuel`.
- Whether the converted file keeps G4X settings that G5 names differently.
