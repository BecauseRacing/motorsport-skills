# Link G4X and G5: multi fuel, staged injection, injector timing, cylinder trims

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Multi Fuel: what is blended and what is not
- 2. Ethanol sensor
- 3. Staged injection: staging modes
- 4. Staged injection: tables and lockouts
- 5. Injector timing
- 6. Individual Cylinder Fuel Correction
- 7. Runtime values to log
- 8. Flaws to look for
- 9. Not documented

Fuel equation: [fuel.md](fuel.md). Injection modes and drive order: [fuel-2.md](fuel-2.md). Direct injection and
its pump: [fuel-extra-2.md](fuel-extra-2.md).

## 1. Multi Fuel: what is blended and what is not

`Fuel Equation Mode` = `Modelled - Multi Fuel`. The `Multi Fuel Blend Ratio Table` gives `Multi Fuel Blend`: 0% =
first fuel, 100% = second fuel, 50% = halfway [help: multi_fuel].

| Quantity | Controlled by |
| --- | --- |
| Stoich ratio, injector flow, fuel density, density temperature coefficient, charge cooling coefficient, lambda target | `Multi Fuel Blend`, always [help: multi_fuel] |
| Warm-up enrichment | `Multi Fuel Blend`, if the warm-up table is in `Multi Fuel` mode [help: warmupenrichment] |
| VE table 1 and 2 | Own `Fuel Table Ratio Table`; does nothing unless `Dual Table Mode` (`Table 2 Mode` in the guide) = `Interpolate Between` [help: multi_fuel_setup_guide, dualfueltables] |
| Ignition table 1 and 2 | Own ratio table under Ignition > Ignition Corrections > Dual Ign Table; `% Ethanol` can fit better than the blend [help: multi_fuel_setup_guide] |
| Prime, crank, post-start | 3D tables with `Multi Fuel Blend` or `% Ethanol` as second axis [help: multi_fuel_setup_guide] |
| Boost | Only if you put the blend on a table axis [help: multi_fuel] |
| Dead time, short pulse adder, `Min Effective Pulse Width`, rated pressure | One set for both fuels [img: hmfile_hash_350a0145.png] |

Settings of the second fuel [help: multi_fuel]: `Injector Flow @ Rated Pressure`, `Fuel Density @ 20 deg C`,
`Fuel Density Temp. Coeff.`, `Stoich Ratio`, `Fuel Charge Cooling Coeff.`, `AFR/Lambda Target Table 2`,
`Multi Fuel Blend Ratio Table`.

- There is one `Injector Rated Fuel Pressure`. Both flows must be rated at that pressure [help: multi_fuel].
- With `Specified Flow Rate` staging the secondary and tertiary injectors have their own second fuel flow in the
  staged injection folder [help: multi_fuel, stagedinjection].
- PCLink shows lambda only in this mode [help: options].
- Two similar petrols often need only switched ignition tables [help: multi_fuel].

`Multi Fuel Blend Ratio Table`: free X axis. The help shows these examples [help: multi_fuel]
[img: mfblendratiotables.png]
(numbers per column):

| Case | X axis | Table |
| --- | --- | --- |
| A | `% Ethanol` 0, 20, 40, 60, 80, 100 | 0, 20, 40, 60, 90, 100 |
| B | `% Ethanol` 0, 15, 30, 50, 70, 85 | 0, 20, 40, 60, 80, 100 |
| C | `Multi Fuel Switch` 0, 1 | 0, 100 |
| D | `AN 4 - Voltage 0-5V` 0 to 5 | 0, 20, 40, 60, 80, 100 |

- **The table must give exactly 0 while the first fuel is tuned and exactly 100 while the second is tuned**
  [help: multi_fuel]. If the second fuel measures 78% ethanol while the 100% point is at 85, all second fuel data
  are tuned at a blend of about 91, and later corrections shift.
- The table must not run past its end: with case B and 100% ethanol the blend stays at 100, but the fuel is
  leaner in energy than the second fuel data [help: multi_fuel].
- Pump E85 is often not 85%; measure at tuning time [help: multi_fuel].
- Blend by ethanol **volume** is not linear in stoich ratio by mass. The help's remedy is to tune the table at
  blends in 10% steps [help: multi_fuel_setup_guide].
- The multi fuel value did not update with the engine stopped before 6.26.11 / 7.3.11
  [help: ecu_firmware_version_information].

Setup order [help: multi_fuel_setup_guide].

1. Pure first fuel, mode `Modelled`. Complete tune including cold starts, with the 3D start tables already
   prepared.
2. Pure second fuel, mode `Modelled - Multi Fuel`. Enter all second fuel data. Copy lambda target table 1 to
   table 2 and adapt. Blend table linear. Check that `Multi Fuel Blend` reads 100%.
3. Second VE table only if needed; radical changes such as petrol to ethanol may need it.
4. Tune on the second fuel, changing **only** its settings: target table 2, VE table 2, charge cooling 2.
5. For blends: add the second fuel in steps of about 10% and correct only the blend table.

Common mistake in step 4: editing `Fuel Table 1` while running at 100% blend with the ratio table at 100. The
edit has no effect now and spoils the first fuel.

## 2. Ethanol sensor

Digital input function. GM/Siemens and Continental sensors use the same calibration [help: e85_sensor].

| Sensor | `Active Edge` | Pull-up |
| --- | --- | --- |
| Link `#ECS` | `Rising` | on |
| GM/Siemens | `Falling` | off |
| Continental A2C53344228 | `Falling` | on |

[help: ethanol_content_sensor_wiring]. **Contradiction:** the settings page says that on G4X and G5 the active
edge typically has to be `Rising` [help: e85_sensor]. The edge changes how pulse length is measured, which is the
temperature signal [assumed]. So a correct `% Ethanol` with an absurd `Ethanol Temperature` points at the edge:
try the other one.

| Setting | Meaning |
| --- | --- |
| `Ethanol Sensor Fault Value` | Content used while the sensor is in fault |
| `Ethanol Sensor Lockout Time` | After power up the last stored value is used for this time, as the sensor needs fuel flow |
| `Injector DC Clamp` | Above this **primary** duty cycle the reading is frozen, because little fuel returns through the sensor |

All rows: [help: e85_sensor].

- `Ethanol Temperature` is also written to `Fuel Temperature` if no analog fuel temperature input is set up, and
  then acts in the modelled equation [help: e85_sensor].
- `Ethanol Sensor Status`: `Inactive`, `Active`, `Off`, `Fault`, `Startup Lockout`, `Max DC Clamp`
  [help: digital_input_runtimes]. A constant `% Ethanol` in a power run with `Max DC Clamp` is normal.
- After refuelling with another blend the engine starts on the old stored value until the lockout time has passed
  and new fuel reaches the sensor. Expect a wrong mixture for the content of the line.
- Fault code 3 `Ethanol Sensor Fault`: calculated content out of range [help: ecu_fault_codes].
- The value is stored over power cycles from 6.21.12; 0% at key on fixed in 6.26.11 / 7.3.11; a false 20% without
  an input fixed in 6.27.6 / 7.4.6; duty clamp from 6.16.15 [help: ecu_firmware_version_information].
- The safe fault value is the content that leads to the mildest combination of ignition and boost **and** enough
  fuel. These two pull in opposite directions: low content means less fuel, high content means more timing. Check
  both against the tables.

## 3. Staged injection: staging modes

Visible only with the staged modes Group/Staged, Sequential/Staged, Direct/Port and Sequential/Multi-Point Group
Staged [help: stagedinjection]; the page does not list Three Stage Sequential, but describes its tertiary
settings.

| `Staging Mode` | Split | Use |
| --- | --- | --- |
| `Sec/Pri Flow Ratio` | One calculated pulse is shared by percent, corrected with `Sec/Pri Ratio` | Recommended, also for modelled equation [help: stagedinjection] |
| `Specified Flow Rate` | Fuel **mass** is shared; each stage has flow, rated pressure and its own pressure source. Modelled modes only, from 6.24.370 / 7.1.370 [help: ecu_firmware_version_information] | Recommended for Direct/Port [help: injectionmode]; best where pressures differ |
| `Secondary Extra` | Primary unchanged, secondary added on top | Marked as being removed; wrong with modelled equation; no tertiary stage [help: stagedinjection] |

Effect at 10 ms `Injection Effective PW`, or 40 mg per cylinder [help: stagedinjection].

| Table value | `Sec/Pri Flow Ratio` primary / secondary | `Secondary Extra` | `Specified Flow Rate` |
| --- | --- | --- | --- |
| 25% | 7.5 / 2.5 ms | 10 / 12.5 ms | 30 / 10 mg |
| 50% | 5 / 5 ms | 10 / 15 ms | 20 / 20 mg |
| 75% | 2.5 / 7.5 ms | 10 / 17.5 ms | 10 / 30 mg |

- The help's millisecond example for `Sec/Pri Flow Ratio` ignores the ratio setting, so it is true only for a
  ratio of 1. The ratio "determines the injection pulse widths" [help: stagedinjection]. Expected: secondary PW =
  total x table% / ratio.
- `Secondary Extra` formula of the help: secondary = table% x primary + primary [help: stagedinjection]. A small
  value like 1% therefore gives a full extra pulse, not 1%.

`Sec/Pri Ratio` = total secondary flow / total primary flow, sums over all injectors: four 240 cc and two 650 cc
give 1300 / 960 = 1.354 [help: stagedinjection]. `Ter/Pri Ratio` is the same for the third stage
[help: stagedinjection].

- Set it before tuning. Too high: engine goes **lean** when the secondaries come in. Too low: rich
  [help: stagedinjection].
- Use flows at the pressures that the stages really see.
- In the modelled modes `Injector Flow @ Rated Pressure` is the flow **per cylinder** of the primary stage, not
  always per injector [help: injector_setup]. In `Specified Flow Rate` the other stages are set in the same way
  [help: stagedinjection], so two secondaries of 650 cc for four cylinders would be 325 cc [assumed: same rule].

## 4. Staged injection: tables and lockouts

- `Sec Injection Staging Table`: percent of total fuel through the secondaries. 0% = primaries only; 100% =
  secondaries only, **primaries off** [help: stagedinjection].
- Equal pulse widths: value = 100 x ratio / (1 + ratio). Ratio 2.9 gives 74.4% [help: stagedinjection].

| `Sec/Pri Ratio` | Equal pulse at |
| --- | --- |
| 0.5 | 33.3% |
| 1.0 | 50% |
| 1.354 | 57.5% |
| 2.0 | 66.7% |
| 2.9 | 74.4% |

- `Ter Injection Staging Table`: the primaries get the rest. 25% secondary and 30% tertiary leave 45%. If both
  add up to more than 100%, the **tertiary has priority**: 40% and 70% become 30%, 70% and 0% primary
  [help: stagedinjection].
- Duty of both sets must be watched; the staging table moves the limit from one set to the other
  [help: stagedinjection].

| Setting | Rule |
| --- | --- |
| `Sec PW Lockout`, `Ter PW Lockout` | Minimum pulse including short pulse adder, without dead time. Below it the stage stays off and the primaries deliver **all** the fuel |
| `Sec RPM Lockout`, `Ter RPM Lockout` | Stage off below this speed |
| `Sec Accel Fuel`, `Ter Accel Fuel` | Number of primary injection events after the stage comes on in which the primaries also deliver the stage's fuel (total = primary + 2 x secondary). 2.5 = two full events and one with half |

All rows: [help: stagedinjection].

- Once a stage runs, the PW lockout has 0.15 ms hysteresis. If **one** cylinder falls below the limit because of
  cylinder, closed loop or knock trims, all cylinders are locked out [help: fuel_runtimes].
- `Sec Injection Lockout` and `Ter Injection Lockout` statuses: `Inactive`, `Active`, `PW Lockout`, `RPM Lockout`
  [help: fuel_runtimes].
- When the PW lockout releases, the primary pulse falls from 100% to its share in one step. With large
  secondaries raise the table quickly through the short pulse range rather than holding small values: 5% of a 10
  ms total is a 0.5 ms secondary pulse at ratio 1.
- `Sec Accel Fuel` covers the travel time from distant injectors. Lean for a moment as the stage opens: raise it.
  Rich: lower it. It became one value in 6.19.37 and must be checked after an update
  [help: ecu_firmware_version_information].
- Each stage has its own dead time and short pulse table [help: stagedinjection]. An empty secondary dead time
  table makes the mixture lean as soon as the stage opens, in the same way as a wrong ratio. Tell them apart: a
  dead time error shrinks with longer secondary pulses, a ratio error grows with the table percentage.
- `Min Effective Pulse Width` protects primaries only [help: min_effective_pulse_width]. High secondary
  percentages push the primaries into it, and the engine goes rich.
- Set injector timing to `Start of Injection` on staged and rotary engines so that fuel cuts work correctly
  [help: injectortiming, injector_timing_settings].
- Fixes: ratio mode in modelled staging and Group/Staged in 6.26.11 / 7.3.11; fuel cut in some staged modes in
  6.25.5 / 7.2.5 [help: ecu_firmware_version_information]. Do not judge staged fuelling on older firmware without
  checking this.

Commissioning order: tune with the staging table at 0 as far as primary duty allows; bring in the stage at one
steady point; compare lambda before and after; correct ratio or dead time until there is no change; only then
continue with the fuel table. The fuel table must not contain a step at the staging line.

## 5. Injector timing

| Setting | Options |
| --- | --- |
| `INJ Timing Mode` | `Single Zone` (one number) or `Table` (speed and load) |
| `INJ Timing Position` | `End of Injection`, `Center of Injection`, `Start of Injection` |
| `Injector Timing`, `Injector Timing Table` | Degrees BTDC of **firing** TDC |
| `Secondary Injector Timing`, `Secondary Injector Timing Table` | Only in Direct/Port Injection: secondary = port |

[help: injector_timing_settings]

- 0 = firing TDC, 360 = TDC between exhaust and intake stroke, 540 = bottom dead centre after the power stroke.
  Larger numbers are earlier [help: injector_timing_settings] [img: injectiontiming.jpg].
- Range 0 to 720 on a 4 stroke, 0 to 360 on a 2 stroke and on a rotary [help: injectortiming].
- Port injection: end just before the inlet valve opens. The help says "approximately 360"
  [help: injectortiming]; its diagram ends the pulse at roughly 420 BTDC, where the inlet valve just starts to lift
  [img: injectiontiming.jpg]. With a cam that opens 20 degrees before TDC the opening is at 380 BTDC.
- `End of Injection` is the most common choice [help: injector_timing_settings]. With it the ECU opens earlier as
  the pulse grows.
- `Injection Timing` in a log is the angle of the chosen reference point (start, centre or end), not always the
  start [help: fuel_runtimes].
- Pulse in crank degrees = `Injection Actual PW` ms x RPM x 0.006. 15 ms at 7000 RPM is 630 degrees: at high duty
  timing has no more meaning, as fuel is delivered during most of the cycle.
- Group modes: timing refers to TDC of cylinder 1; further events per cycle are spaced evenly
  [help: injectortiming].
- Separate secondary timing outside Direct/Port does not exist: in Sequential/Staged both sets use the same
  number [help: injectionmode, fuel_runtimes].
- Test: at steady light load with closed loop off move the timing in steps of 30 degrees. The richest reading at
  a constant pulse shows where most fuel reaches the cylinder. Changing timing after the VE tune shifts lambda,
  most at low load.

## 6. Individual Cylinder Fuel Correction

Options of `Indiv Cylinder Fuel Mode` [help: individual_cylinder_fuel_correction].

| Option | Effect |
| --- | --- |
| `OFF` | No trim |
| `Single` | One percentage per drive in `Individual Cyl Fuel Trim Table`, over the whole range |
| `Table` | `Cyl X Allocation` assigns each drive one of up to twelve 3D tables; tables may be shared |
| `Disabled` | Not applied, but tables and values stay |

- The trim is per injector **drive**. Drive = cylinder only in Sequential and Sequential/Staged
  [help: individual_cylinder_fuel_correction]. The number is the cylinder number, not the position in the firing
  order.
- Example of the help: cylinders 1 and 4 share `Cyl1 FTrim Table`, 2 and 3 share `Cyl2 FTrim Table`
  [help: individual_cylinder_fuel_correction].
- Runtime `FTrim Cylinder #1-12`, `FTrim Injector #1-16`, visible only while the function is on
  [help: fuel_runtimes].
- The displayed pulse widths do not include the trim [help: min_effective_pulse_width], so `Injector Duty Cycle`
  probably does not either [assumed]. The richest cylinder then runs at a higher duty than the log says: at 88%
  displayed duty a +8% trim is about 95%.
- Cylinder, closed loop and knock trims also act on the secondary and tertiary pulses: the help names them as a
  reason why one cylinder falls below the stage's PW lockout [help: fuel_runtimes]. Whether a secondary follows its
  cylinder's trim or has its own is not stated; runtimes up to injector 16 suggest one per drive.
- One wideband in the collector cannot resolve cylinders. Use a sensor or EGT per runner. `Lambda 3` to
  `Lambda 12` over CAN can carry them, but closed loop handles four banks at most ([lambda.md](lambda.md)).
- The mean of all trims should be near 0. A common offset belongs in the fuel table.
- Ways to correct a cylinder pattern: injector flow differences scale with fuel (percent is right); dead time
  differences are constant ms and need larger percentages at short pulses, so a `Single` value cannot fix both.

## 7. Runtime values to log

| Function | Values |
| --- | --- |
| Multi fuel | `% Ethanol`, `Ethanol Temperature`, `Fuel Temperature`, `Ethanol Sensor Status`, `Multi Fuel Blend`, `Fuel Table 1`, `Fuel Table 2`, `AFR/Lambda Target` |
| Staging | `Staged Injection Table (Sec)`, `Staged Injection Table (Ter)`, `Sec Injection Lockout`, `Ter Injection Lockout`, `Injection Effective PW`, `Injection Effective PW (Sec)`, `Injection Actual PW (Sec)`, `Injector Duty Cycle`, `Injector Duty Cycle (Sec)`, `Fuel per Cylinder (Primary)`, `Fuel per Cylinder (Secondary)`, the same with `(Ter)` or `(Tertiary)` |
| Timing | `Injection Timing`, `Injection Timing (Sec)` |
| Cylinder trims | `FTrim Cylinder #n`, knock fuel trims, `CL Lambda Fuel Corr.` per bank |

Names: [help: fuel_runtimes, multi_fuel_runtimes, digital_input_runtimes].

## 8. Flaws to look for

| Finding | Why |
| --- | --- |
| `Multi Fuel Blend` not at 0 or 100 while a pure fuel was tuned | Both data sets are mixed into the tune [help: multi_fuel] |
| Second fuel flow or stoich equal to the first on petrol and ethanol | Injector flow and stoich differ [help: multi_fuel] |
| `Fuel Table Ratio Table` axis not the same quantity as the blend, or numbers left at 0 | VE stays on table 1 [help: multi_fuel_setup_guide] |
| Second warm-up table empty in `Multi Fuel` mode | At 100% blend there is no warm-up enrichment [help: warmupenrichment] |
| Crank tables still 2D on a flex fuel tune | No extra fuel for a cold start on ethanol |
| Ethanol fault value 0 with an E85 only car | Fault leans the engine by about a third in fuel mass |
| `Injector DC Clamp` at 100 | Content can drift in a long pull with a starved return line |
| `Sec Injection Lockout` flickers between `Active` and `PW Lockout` | Table value too close to the lockout |
| Lambda step exactly at the staging line | Ratio, dead time or `Sec Accel Fuel`, section 4 |
| Primaries near 0% share at high load | Table values above the equal pulse value waste primary flow |
| `End of Injection` on a staged or rotary engine with fuel cut limiters | Help asks for `Start of Injection` [help: injectortiming] |
| Cylinder trims used in a group mode as if per cylinder | Trims act on drives [help: individual_cylinder_fuel_correction] |

## 9. Not documented

- Which trim a secondary or tertiary injector takes, that of its cylinder or of its drive.
- How the staging table interacts with `Min Effective Pulse Width` when the primaries are clamped.
- The ethanol range that counts as a fault, only that it was widened in 6.22.8
  [help: ecu_firmware_version_information].
- Defaults and maximum values of the staging lockouts.
