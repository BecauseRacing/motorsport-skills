# Link G4X and G5: fuel equation and fuel table

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How the pulse width is built
- 2. Choosing and changing the equation mode
- 3. Equation Load Source
- 4. Modelled mode settings
- 5. Charge temperature
- 6. Fuel table
- 7. Overlay, dual and blended tables
- 8. Air temperature and idle load trims
- 9. Tuning order
- 10. Runtime values to log
- 11. Flaws to look for
- 12. Version notes
- 13. Not documented

Injection modes, injector data, dead time, pulse width limits: [fuel-2.md](fuel-2.md). Cold start, acceleration,
overrun: [fuel-start-transient.md](fuel-start-transient.md). Lambda targets and closed loop:
[lambda.md](lambda.md). Flex fuel, staging, injector timing, cylinder trims: [fuel-extra.md](fuel-extra.md).
Direct injection: [fuel-extra-2.md](fuel-extra-2.md).

## 1. How the pulse width is built

`Injection Actual PW` = `Injection Effective PW` + `Injection Deadtime` + short pulse width adder
[help: fuel_runtimes]. The three `Fuel Equation Mode` options differ only in how the effective value is reached.

| `Fuel Equation Mode` | Inputs of the calculation | Meaning of a `Fuel Table` number |
| --- | --- | --- |
| `Traditional` | `Fuel Table`, `Master Fuel`, load, optional lambda target, optional charge temperature; then dead time and short pulse adder [img: hmfile_hash_d8e10ae4.png] | VE mixed with other constants [help: fueltable] |
| `Modelled` | VE table, load, engine capacity, number of cylinders, fuel charge cooling, charge temperature give the air charge; lambda target, stoich ratio, fuel density and its temperature coefficient give the fuel; injector flow, rated pressure, fuel pressure, dead time, short pulse adder, minimum PW give the pulse [img: hmfile_hash_ecc9c0e3.png] | Volumetric efficiency [help: fueltable] |
| `Modelled - Multi Fuel` | As `Modelled`, with two sets of fuel properties, injector flow and lambda target blended by `Multi Fuel Blend`; the two VE tables have their own blend. Dead times, short pulse adder, minimum PW and rated pressure are not blended [img: hmfile_hash_350a0145.png] | Volumetric efficiency |

`Traditional` as a formula. The help defines `Master Fuel` as the pulse width in ms at table value 100 and 100
kPa manifold pressure, without any other correction [help: master]. Load and lambda target act as described in
[help: equation_load_source, afr_correction], which gives this form:

```
effective PW = Master Fuel x (1 + Master Fuel Trim/100) x (Fuel Table/100) x (load kPa/100)
               x (1 + sum of percent trims/100)
               [/ lambda target                  if Open Loop Lambda Correction is ON]
               [x Tref / (charge temp C + 273)   if Charge Temp Correction is ON; Tref not documented]
               [+ ms trims: Accel Fuel, Idle Load Trims]
actual PW    = effective PW + dead time + short pulse adder
```

- `Master Fuel Trim` example of the help: 9 ms with 4% gives 9.36 ms [help: master].
- **Percent trims add to each other before they multiply: fitted on one log for two trims, not documented.** The help only
  calls each trim a percentage of the base pulse width [help: 4dfueltable, warmupenrichment, fuel_runtimes]. In
  one CSV log, 466 samples carry an injection pulse. `Injection Effective PW` / (`Load (Abs)`/100, there table x MAP) / (1 +
  (`Crank Enrich` + `IAT Fuel Corr.`)/100) is 15.995 to 16.021 ms in all of them, while the IAT trim moved
  from 0.8 to 3.4% and crank enrichment from 137 to 135%. Multiplying the two trims gives 15.93 at the low and
  15.70 at the high IAT trim [web: sample-pc-log-csv].
  - What that log does **not** show: every other trim was 0 throughout, the engine never left crank enrichment,
    and the ECU model, firmware and tune are unknown. `Traditional` and a master value of 16.0 are inferred from
    the numbers. For overlays, warm-up, closed loop and the rest it is [assumed: same behaviour], so +10%
    `IAT Fuel Corr.` with +30% warm-up is 1.40, not 1.43.
  - Same log: the lambda target moved by 5% without any effect on the pulse, so there
    `Open Loop Lambda Correction` was off. `Injection Actual PW` minus `Injection Effective PW` equals
    `Injection Deadtime` to 0.001 ms, so the short pulse adder was 0 [web: sample-pc-log-csv].
- `Accel Fuel` in `Pulse Width` mode and the `Idle Load Trims` are milliseconds added to the pulse, not percent
  [help: accelenrichment, idleloadtrims]. Whether they show inside `Injection Effective PW` is not stated.
- Fuel pressure is not in the `Traditional` equation. It can act only through a 3D dead time table on
  `Differential Fuel Pressure` [help: fuelsetup, injector_setup]; the flow change must be in the table values.
- 1 / absolute charge temperature: three vendor screenshots show 18 C with 14.464 ms, 75 C with 12.136 ms and
  76 C with 12.100 ms [img: hmfile_hash_59c137de.png, hmfile_hash_f551303c.png, hmfile_hash_b928d681.png]. Pulse x
  (C + 273) is constant within 0.4%. The equation mode of these screenshots is not given.

`Modelled` as a check. The help names the inputs but **prints no formula**. The following is physics, not the
vendor's text; use it to see whether logged values belong together [assumed: ideal gas, no charge cooling term,
square root pressure law].

```
air per cylinder [g]   = VE/100 x load kPa x cylinder volume cc / (287 x (charge temp C + 273))
fuel per cylinder [mg] = 1000 x air g / (lambda target x stoich ratio) x (1 + sum of percent trims/100)
density [g/cc]         = density at 20 C x (1 - coefficient x (fuel temp C - 20))
flow [cc/min]          = rated flow x sqrt(differential fuel pressure / rated pressure)
effective PW [ms]      = fuel mg / density g/cc / 1000 / (flow cc/min / 60000)
```

The fuel line is supported by one log of the **previous generation** (G4+ Xtreme, firmware 5.6.8, modelled mode,
359 samples, [linklog.llg](https://github.com/ClassicMiniDIY/UltraLog/tree/main/exampleLogs/link)): logged air /
(fuel x lambda target) x (1 + crank + accel trim) stays at 14.70 to 14.73 in 90% of the samples, with trims from 0
to 44% [assumed: that G4X and G5 kept it].

Example: 500 cc cylinder, VE 90, 100 kPa, 40 C gives 0.501 g air; lambda 1.0 petrol 14.7 gives 34.1 mg; density
0.745 and 880 cc/min give 3.12 ms. Compare with `Air per Cylinder Estimated` (g/cyl), `Fuel per Cylinder` (mg)
and `Injection Effective PW`. A constant ratio error over the whole log points at capacity, stoich, density or
injector flow; an error that follows pressure points at the fuel pressure settings; one that grows at short
pulses points at dead time or short pulse data [assumed].

Correcting a `Fuel Table` cell from logged lambda, hot engine, no cuts or transients [assumed: from the formulas
above].

```
new cell = old cell x (measured lambda / target lambda) x (1 + S/100) / (1 + S0/100)
S  = all percent trims active in the sample; S0 = those that stay active afterwards (for example IAT)
closed loop off and trims unchanged: new cell = old cell x measured lambda / target lambda
```

- **The same error in every cell is not a table error.** Checks first, then the data, not the cells:
  [lambda-2.md](lambda-2.md) section 8.
- The rule is the same in all three modes, for every `Equation Load Source` and every table axis, and with
  `Open Loop Lambda Correction` on or off: all of these are factors that the correction does not change. Use lambda,
  not AFR of two different fuels. `Interpolate Between` needs the split between two tables, see section 7.
- Closed loop and long term corrections belong in S and not in S0 when they are to be moved into the table.
- Dead time stays outside, because only the effective pulse scales. If the needed factor grows as the pulse gets
  shorter or `Batt Voltage` falls, correct [fuel-2.md](fuel-2.md) data first. Samples held at
  `Min Effective Pulse Width`, or with `Accel Fuel` or ms trims above 0, do not follow the rule: leave them out.
- Switching `Open Loop Lambda Correction` from `OFF` to `ON` on a tuned table: multiply each cell by the lambda
  target of that point; from `ON` to `OFF`: divide [assumed: the pulse is divided by the target when it is on].

## 2. Choosing and changing the equation mode

The vendor's own summary: the `Traditional` table gives a pulse width, the `Modelled` table gives the engine's
air intake, from which the pulse is calculated [web: kb-fuel-systems].

Path: Fuel > Fuel Setup > Fuel Main for the equation settings, Fuel > Fuel Setup > Injector Setup for the
injector [help: first_time_startup].

- The vendor recommends `Traditional` to run an existing tune or base map without retuning, and as the fastest to
  set up; `Modelled` only with measured data for injectors, fuel and engine; `Modelled - Multi Fuel` for two
  fuels with accurate data for both [help: fuel_equation_mode].
- All modes use dead time and short pulse width data [help: fuel_equation_mode].
- `Modelled` calculates per cylinder and assumes one injector per cylinder, or two for staged injection
  [help: fuel_equation_mode]. For other layouts enter the flow **per cylinder** in
  `Injector Flow @ Rated Pressure`: a V8 with 4 injectors gets half the flow of one injector
  [help: injector_setup].
- Moving a tuned table between `Traditional` and `Modelled` is not a conversion: the numbers mean different
  things [help: fueltable]. Retune.

Which settings are visible in which mode [help: fuelsetup].

| Setting | `Traditional` | `Modelled` | `Modelled - Multi Fuel` |
| --- | --- | --- | --- |
| `Injection Mode`, `Equation Load Source`, `Active Drives`, `Injection Rate`, `Min Effective Pulse Width`, `Stoichiometric Ratio`, lambda overlay, injector setup and test | yes | yes | yes |
| `Master Fuel`, `Master Fuel Trim` | yes | no | no |
| Open loop lambda correction as a choice | yes | always on [help: afr_correction] | always on |
| `Charge Temp Correction` | switchable | always used, no switch [help: charge_temp_correction] | always used |
| `Engine Capacity`, `Fuel System Type`, `Base Fuel Pressure`, `Fuel Density`, `Fuel Density Temperature Coefficient`, `Fuel Charge Cooling Coefficient` | no | yes | yes |
| `Idle Load Trims` | yes [help: idleloadtrims] | no | no |
| `Traditional Mode Fuel Flow Table` | yes [help: injector_setup] | no | no |
| Multi fuel settings | no | no | yes |

## 3. Equation Load Source

The load is the ECU's estimate of the pressure that pushes air into the cylinder. It multiplies the table value,
and it is a separate choice from the table axis [help: equation_load_source].

| Option | Load used | Use and limits |
| --- | --- | --- |
| `Load=MAP` | MAP | Preferred mode. Doubling MAP doubles the fuel at a constant table value |
| `Load=BAP` | BAP | Only for naturally aspirated engines without a usable MAP signal. A MAP sensor is still required if differential fuel pressure correction is wanted |
| `Load=BAP/MAP XOver` | BAP while MAP is below BAP, MAP above it | Rare: forced induction with a weak or erratic MAP signal in vacuum |

All rows: [help: equation_load_source].

- With `Load=BAP` and `Load=BAP/MAP XOver` air that enters after the throttle (idle bypass, brake booster) is not
  counted, so the mixture moves with it, most at idle and low load [help: equation_load_source]. An idle valve
  movement that shifts lambda in these modes is a property of the mode, not a VE error.
- The release notes say that `Pre-Throttle Pressure` can be selected as the "Fuel Load Source" from G4X 6.30.2
  and G5 7.7.2 [help: ecu_firmware_version_information]. The `Equation Load Source` page still lists only the
  three options above. Whether the new option is there or on a table axis is not stated.

Combinations given by the help [help: equation_load_source, fueltable, afr_correction].

| Engine | `Equation Load Source` | `Fuel Table` load axis | Extra |
| --- | --- | --- | --- |
| Stable manifold pressure, NA or boosted | `Load=MAP` | `MGP` | - |
| NA, unstable manifold pressure | `Load=BAP` | `TPS (Main)` | - |
| Boosted, unstable pressure below atmospheric | `Load=BAP/MAP XOver` | `TPS (Main)` | `4D Fuel Table` load axis `MGP`, starting at 0 kPa with a first row of 0 |
| Individual throttles or long overlap cams | `Load=MAP` | `TPS (Main)` | `Open Loop Lambda Correction` `ON`, lambda target Y axis `MAP` or `MGP` |

- Why `MGP` and not `MAP`: with `Load=MAP` the barometric correction enters the calculation only through an `MGP`
  axis [help: equation_load_source]. The help advises against `MAP` as the fuel table load axis in every listed
  setup [help: fueltable].
- The last row differs from the second on purpose. Both are described for engines with throttles per cylinder. In
  the last one manifold pressure is still in the equation, so the table holds only what depends on throttle and
  speed. For one throttle per port **with a turbo** the help also names `Load=MAP` with `TPS (Main)`
  [help: equation_load_source], although the row "boosted, unstable" gives the crossover setup.
- Changing the option on a tuned table needs new numbers: `Load=MAP` to `Load=BAP` means old cell x MAP / BAP at
  that point [assumed: from the load term]. Changing only the axis keeps the equation: each cell must be read at the
  MAP that belongs to its new axis value (MAP = `MGP` + `BAP`).
- In the crossover setup a non-zero first row of the `4D Fuel Table` (0 kPa `MGP`) adds fuel in the whole vacuum
  range, because the table clamps to its first row there [assumed: edge values are held outside the axis].

## 4. Modelled mode settings

| Setting | Unit | What it does and how it is defined |
| --- | --- | --- |
| `Engine Capacity` | cc | Cylinder air charge and `Load (Abs)` [help: engine_capacity] |
| `Fuel System Type` | - | How the differential pressure over the injector is found; low pressure system only [help: fuel_system_type] |
| `Base Fuel Pressure` | pressure | Rail pressure with the pump on and the engine stopped, for both MAP referenced and returnless systems. Used only with `MAP Referenced` and `Returnless` [help: base_fuel_pressure] |
| `Fuel Density` | g/cc | At 20 C [help: fuel_density] |
| `Fuel Density Temperature Coefficient` | 1/C | Set it in all cases; the correction acts only with a working fuel temperature input [help: fuel_density_temp_coeff] |
| `Stoichiometric Ratio` | :1 | Fuel mass, `AFR Average` and the Lambda to AFR display (`U` key) [help: stoichiometric_ratio] |
| `Fuel Charge Cooling Coefficient` | C | Cooling of the charge by fuel evaporation; 0 switches it off; 10 C typical for petrol (vendor starting point) [help: fuel_charge_cooling_coefficien] |
| `Injector Flow @ Rated Pressure`, `Injector Rated Fuel Pressure` | cc/min, pressure | See [fuel-2.md](fuel-2.md) |

`Fuel System Type` and the resulting `Differential Fuel Pressure` [help: fuel_system_type, fuel_runtimes].

| Option | `Differential Fuel Pressure` | Notes |
| --- | --- | --- |
| `None - No FP Correction` | always 0 | Entered flow is used as is. A 3D dead time table on `Differential Fuel Pressure` then stays in its 0 row [assumed] |
| `MAP Referenced` | always `Base Fuel Pressure` | A pump that runs out of flow is invisible to the equation |
| `Returnless` | `Base Fuel Pressure` - `MGP` | Needs a valid MAP signal. Flow falls with boost, the equation adds pulse width |
| `FP Sensor` | `Fuel Pressure` - `MGP` | Needs fuel pressure and MAP sensors. The only option that supports a rising rate regulator |
| any, in `Traditional` | `Fuel Pressure` - `MGP` | Shown; there is no flow setting for the equation to correct [help: fuelsetup] |

- Returnless rails: the vendor recommends a sensor at the end of the rail, because differential pressure falls
  with boost and flow; with a sensor fitted `Fuel System Type` must be changed to `FP Sensor`, else it is only
  displayed [web: kb-fuel-systems]. With `FP Sensor` the `Base Fuel Pressure` setting has no effect
  [web: kb-configuring-a-tune; help: base_fuel_pressure], although the `Fuel System Type` page still asks for a
  correct value in that mode [help: fuel_system_type].
- `Differential Fuel Pressure` cannot go below 0. In the direct injection modes it is the low pressure system
  only [help: fuel_runtimes].
- `Fuel Pressure` and `Base Fuel Pressure` are gauge values: `MGP` is subtracted, and 200 kPa of fuel pressure at
  200 kPa `MGP` means no pressure over the injector [web: kb-fuel-systems]. A sensor calibration in absolute
  pressure reads about 100 kPa too high; the ECU then assumes too much flow and the engine runs lean [assumed].
- Fuel temperature comes from the `Fuel Temperature` analog input; if none is set up, the ethanol sensor
  temperature is written to it [help: analog_inputs, e85_sensor].

Vendor guide values [help: fuel_density, fuel_density_temp_coeff, stoichiometric_ratio].

| Fuel | Density g/cc at 20 C | Coefficient 1/C | Stoich |
| --- | --- | --- | --- |
| Petrol | 0.745 | 0.00095 | 14.7 |
| E85 (interpolated) | 0.7824 | 0.00107 | 9.7 to 9.8 |
| Ethanol | 0.789 (99%), 0.8077 (95% with 5% water) | 0.00109 | 9.0 |
| Methanol | 0.791 | 0.00149 | 6.4 to 6.5 |
| Diesel / LPG (propane) | - | - | 14.6 / 15.5 to 15.8 |

`Fuel Charge Cooling Coefficient` procedure [help: fuel_charge_cooling_coefficien].

1. Injector data, dead times first, must be right. Hold a steady mid load point with the target at lambda 1.0
   around it and trim the VE cells until measured lambda is 1.0.
2. Change the target to 0.90 without touching VE. If measured lambda is lower than the target (rich), reduce the
   coefficient; if higher (lean), increase it.
3. Swap between 1.0 and 0.9 until both match.
4. Do this before the final VE tune. Changing the coefficient later changes the fuelling everywhere.

## 5. Charge temperature

`Charge Temperature` = IAT + (ECT - IAT) x `Charge Temp Approximation Table` / 100. 0% gives IAT, 100% gives ECT,
50% the middle: ECT 100 and IAT 50 give 75 C [help: charge_temp_correction]. A lower `Charge Temperature` gives a
longer effective pulse, as air density rises [help: charge_temp_correction].

- The example table in the help has `MGP` by engine speed axes and holds 90% at 0 RPM and -100 kPa, 35% from
  4000 RPM at -100 kPa, 15% from 2000 RPM at 0 kPa and 0% from 50 kPa `MGP` [img: hmfile_hash_6f5c3532.png].
- Values fall with airflow: higher speed and higher load need lower values [help: charge_temp_correction].
- It is independent of `IAT Fuel Correction` and warm-up. Start with `IAT Fuel Correction` off and the warm-up
  table at zero, tune this table, then use the other two only for what is left [help: charge_temp_correction].
  Running `IAT Fuel Correction` on top without that intent corrects air density twice [assumed].
- A sensor before the throttle body misses manifold heating; a heat soaked manifold sensor reads the metal.
  Sensor position changes the table [help: charge_temp_correction].
- Finish this table before the fuel table; a later change means retuning [help: fuel_tuning_procedure].

Correction from a log: if measured lambda is richer than the target and ECT is above IAT, raise the table value
(charge hotter, less fuel); if leaner, lower it. The help moves 50 to 75 or 25 in its examples
[help: charge_temp_correction].

Check first what the table can do. Fuel follows 1 / absolute charge temperature (section 1). In the
help's own example (ECT 40, IAT 20, table 50, target 0.90, measured 0.80) the 25 point step moves the charge from
30 to 35 C, which is 1.6% fuel, while the error is 11%. With ECT close to IAT this table cannot fix a large
error; look at the fuel table, warm-up or post-start. With ECT 90 and IAT 20 the full span
(table 0 to 100) takes away 19% of the fuel.

## 6. Fuel table

- Up to 22 columns by 20 rows, free spacing; axis setup with the `X` key or right click > Axis Setup
  [help: fueltable]. Speed belongs on the X axis in nearly every application [help: fueltable].
- Values between cell centres are interpolated: halfway between 50.0 and 51.0 gives 50.5 [help: fuel_runtimes].
  So one changed cell acts on the area up to its neighbours.
- Higher numbers always mean more fuel [help: fueltable].
- `Fuel Table 1` and `Fuel Table 2` exist twice as runtime names: a status (`OFF`, `Active`) and a value
  [help: fuel_runtimes]. In a CSV export the two columns have the same header; the value column has the unit %
  [web: sample-pc-log-csv].

`Traditional` scaling: choose `Master Fuel` so that the middle of the table sits near 50 at the target mixture;
then idle is typically 20 to 30 and full power 75 to 85 [help: master, fuel_tuning_procedure]. A larger master
with smaller numbers gives the same fuel [help: master]. Rescaling: new table = old table x old master / new
master.

First start in `Modelled`: the vendor accepts temporarily lowering `Injector Flow` to add fuel, but the true
value must go back afterwards [help: first_time_startup]. A flow value that does not match the data sheet may be
a leftover of this trick.

## 7. Overlay, dual and blended tables

Path: Fuel > Fuel Corrections.

| Table | Mode setting | Effect | Runtime |
| --- | --- | --- | --- |
| `4D Fuel Table`, `5D Fuel Table` | `4D/5D Fuel Mode` `ON` or `OFF`, `Table Activation` (input or output, or `Always ON`) | Percent of the base pulse width. -10 on a table value of 50 acts as 45. Both axes free | `Fuel 4D Table`, `Fuel 5D Table` |
| `Fuel Table 2` | `Dual Table Mode` = `Overlay Table` | As 4D and 5D, but larger, so preferred for overlays | `Fuel Table 2` |
| `Fuel Table 2` | `Dual Table Mode` = `Dual Table` | Replaces table 1 while `Table Activation` is met | statuses of `Fuel Table 1`, `Fuel Table 2` |
| `Fuel Table 2` | `Dual Table Mode` = `Interpolate Between` | `Fuel Table Ratio Table`: 0 = table 1 only, 100 = table 2 only, 50 = half each. X axis free, usually `% Ethanol`, `Multi Fuel Blend` or an analog input | both |

All rows: [help: 4dfueltable, dualfueltables]. The multi fuel guide calls the mode setting `Table 2 Mode`
[help: multi_fuel_setup_guide]. The help text of the ratio table speaks of ignition tables by mistake; the fuel
meaning is as above [help: dualfueltables].

- `Table Activation` is available only in the `Dual Table` and `Overlay Table` modes [help: dualfueltables].
- Changing `Fuel Table 2` from overlay to dual without refilling it turns values like 5% into VE numbers.
- Barometric effects on turbo efficiency are a use case the help names for the 4D table [help: 4dfueltable].

## 8. Air temperature and idle load trims

`IAT Fuel Correction`: `IAT Mode` `ON` or `OFF`, table with IAT and a load axis. Ideal value at 20 C is 0,
positive below and negative above. Switch it off if there is no IAT sensor [help: iatcorrection]. The help
recommends it for all applications on this page and recommends leaving it off while tuning charge temperature on
another [help: iatcorrection, charge_temp_correction]. In `Modelled` charge temperature already carries air
density, so expect small numbers here.

`Idle Load Trims` (`Traditional` only), in **ms** added to the pulse [help: idleloadtrims].

| Setting | Active when | Runtime [help: idle_fuel_runtimes] |
| --- | --- | --- |
| `Air Con Trim` | AC clutch engaged | `AC Fuel Trim` |
| `Drive Trim` | Transmission in a driving gear: any gear except 0, -, N and P; clutch and neutral/park switches count | `Drive Fuel Trim` |
| `Engine Fan Trim` | Engine fan on | `Engine Fan Trim` (log: `Eng Fan Trim`) |
| `GP Idle Fuel Trim` | GP idle input on | `GP Idle Fuel Trim` |
| `PS Idle Fuel Trim` | PS switch on | `PS Idle Fuel Trim` |

Each needs `Idle Speed Control` to be active as well; if idle control is turned off, engine speed must be below
2000 RPM [help: idleloadtrims]. A value typed as percent (for example 5) adds 5 ms.

Trims from other functions that change fuel, to rule out while tuning:

| Runtime | Source | Unit | Detail in |
| --- | --- | --- | --- |
| `Gear Shift Fuel Trim` | gear shift | % [help: fuel_runtimes] | [gearshift.md](gearshift.md) |
| `Launch Fuel Trim` | `Launch Fuel Table` | % | [motorsport.md](motorsport.md) |
| `Anti-lag Fuel Correction` (log: `Anti-lag Fuel Trim`) | anti-lag | % of base pulse [help: antilagruntimes] | [motorsport.md](motorsport.md) |
| `Limit Fuel Trim` | largest active or decaying limit trim of RPM, MAP, speed and GP RPM limits | % | [protection.md](protection.md) |
| `Nitrous Fuel Trim` | sum of nitrous stages | %InjDC in `Traditional`, g/s in the modelled modes [help: nitrouscontrol_runtimes] | [motorsport.md](motorsport.md) |
| `Nitrous Lambda Trim` | sum of nitrous stages | added to the lambda target | [motorsport.md](motorsport.md) |
| Knock fuel trims | `Knock Fuel Trim X Table`; in group fuel modes the largest trim goes to all injectors [help: knock_control_settings] | % | [knock.md](knock.md) |

Uncited rows: [help: fuel_runtimes].

## 9. Tuning order

From [help: fuel_tuning_procedure], with the reason where another page gives it:

1. Check engine, injector and fuel settings. Late changes force a retune.
2. Set every correction table to off, zero or a known value.
3. Fill the `AFR/Lambda Target Table` with real targets, and tune to them, so that a later target change needs no
   retune [help: afr_correction]. In `Traditional` this works only with `Open Loop Lambda Correction` `ON`;
   decide that before tuning, because the pulse width is divided by the target when it is on
   [help: afr_correction].
4. Finish `Charge Temp Approximation Table`.
5. `Traditional`: `Master Fuel Trim` 0%, then set `Master Fuel` at mid load. `Modelled`: confirm that fuel
   pressure and temperature are stable and that the pressure holds over the whole range, then set
   `Fuel Charge Cooling Coefficient`.
6. Tune the fuel table. Tools: [lambda-2.md](lambda-2.md).
7. Add corrections, cold start last, as they need the base to be right.

Changing the target with `Open Loop Lambda Correction` `OFF` changes no fuel in `Traditional`, only the closed loop
target.

## 10. Runtime values to log

Names as in the help. PCLink CSV headers can differ slightly, see [log-channels.md](log-channels.md).

| Question | Values |
| --- | --- |
| Is the base right | `Fuel Table 1`, `AFR/Lambda Target`, `Lambda 1` or `Lambda Avg`, `CL Lambda Fuel Corr.`, `CL Lambda LT corr.`, `Engine Speed`, `MAP`, `MGP`, `BAP`, `TPS (Main)` |
| Is another trim active | `Warm Up Enrichment`, `Post Start Enrich`, `Crank Enrich`, `Accel Fuel`, `IAT Fuel Corr.`, `Fuel 4D Table`, `Fuel 5D Table`, and the trims of section 8 |
| Is the model consistent | `Air per Cylinder Estimated` (g/cyl), `Fuel per Cylinder` (mg), `Mass Air Flow Estimated` (g/s), `Mass Fuel Flow` (g/s), `Load (Abs)`, `Charge Temperature` |
| Is supply enough | `Fuel Pressure`, `Differential Fuel Pressure`, `Injector Duty Cycle`, `Batt Voltage` |

- Supply is good when, at the highest fuel flow, `Differential Fuel Pressure` holds its setting and the duty has
  reserve. `Fuel Pressure` alone moves with MGP on a referenced regulator, so look at the difference.
- `Load (Abs)`, the estimated air masses and all `Fuel per Cylinder` values need a modelled mode, a correct
  `Engine Capacity` and a calibrated MAP sensor [help: fuel_runtimes]. In one `Traditional` log the air and fuel
  masses were 0 and `Load (Abs)` equalled table value x MAP / 100 kPa [web: sample-pc-log-csv], so it is not a
  load percentage there.
- `Air per Cylinder Measured` comes from the MAF sensor (`Mass Air Flow`), not from the equation
  [help: fuel_runtimes].
- `Air per Cylinder Estimated` and `Fuel per Cylinder` read 0 at zero engine speed from 6.22.13
  [help: ecu_firmware_version_information].

## 11. Flaws to look for

| Finding | Why it matters |
| --- | --- |
| `Fuel Table` Y axis `MAP` with `Load=MAP` | No barometric correction in the calculation; altitude shifts the mixture [help: equation_load_source] |
| `Load=BAP` on a boosted engine | Boost is not in the load; all of it must come from the table [help: equation_load_source] |
| `Traditional` with `Open Loop Lambda Correction` `OFF`, tuner changes targets and expects a mixture change | The pulse is not divided by the target [help: afr_correction] |
| `Modelled` with VE far above 100 on an NA engine or far below 60 at full load | Capacity, injector flow, rated pressure, density or stoich is wrong and VE hides it |
| Rated pressure left at another value than the flow figure belongs to | Flow is only defined at its pressure [help: injector_setup] |
| `Fuel System Type` `MAP Referenced` on a system that loses pressure at power | The equation assumes `Base Fuel Pressure` [help: fuel_runtimes]; log `Fuel Pressure` and use `FP Sensor` |
| `Base Fuel Pressure` entered from an idling MAP referenced engine | It is defined with the engine stopped [help: base_fuel_pressure]; at idle vacuum the rail reads lower, so the setting is too low and the engine rich |
| E85 with stoich 14.7 or petrol density | Modelled mass and AFR display are both wrong [help: stoichiometric_ratio] |
| `Charge Temp Approximation Table` at 0 with a sensor before the throttle | Charge temperature follows IAT only; heat soaked idle runs rich or lean depending on the tune point |
| Fuel charge cooling or charge temperature changed after the VE tune | Whole table shifts [help: fuel_charge_cooling_coefficien, fuel_tuning_procedure] |
| Table numbers at 100 in the boost area in `Traditional` | Raise `Master Fuel` and rescale; vendor range at full power is 75 to 85 [help: fuel_tuning_procedure] |
| `Idle Load Trims` missing after a change to `Modelled` | They exist only in `Traditional` [help: idleloadtrims] |

## 12. Version notes

[help: ecu_firmware_version_information], G4X unless a G5 number is given:

| Version | Change |
| --- | --- |
| 6.16.15 | Multi fuel equation; closed loop fuel pump; knock fuel trims |
| 6.19.37 | Fuel trims in limits; `Traditional` fuel consumption table; wall wetting compensation |
| 6.22.8 | g/s air and fuel runtimes; `AFR/Lambda Target` up to 5.0, overlay up to +/-2.0 |
| 6.22.13 | Higher maximum for injector flow settings |
| 6.24.370 / G5 7.1.370 | New fuel runtimes; fuel per second calculation fixed |
| 6.26.11 / G5 7.3.11 | Multi fuel % now updates with the engine stopped |
| 6.30.2 / G5 7.7.2 | `Pre-Throttle Pressure` selectable as fuel load source |

## 13. Not documented

- How percent trims combine. Section 1 has a log result for crank plus IAT only. Test: a steady point with two known
  trims of 20%, for example `Fuel 4D Table` and `Fuel 5D Table`: 1.40 or 1.44 in `Injection Effective PW`.
- The reference temperature of charge temperature correction in `Traditional`, and whether charge cooling enters
  as a temperature offset.
- The pressure law of the flow correction (square root is expected). Test: log `Fuel per Cylinder` and
  `Injection Effective PW` at two values of `Differential Fuel Pressure`.
- Limits and defaults of `Master Fuel`, `Engine Capacity` and most settings: the help prints almost none. Read
  them in PCLink.
- What the equation does when MAP or the fuel pressure sensor fails, beyond using the input's `Error Value`
  [help: analog_pin_settings], see [sensors.md](sensors.md) section 5.
