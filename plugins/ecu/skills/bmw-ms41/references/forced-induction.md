# BMW MS41: forced induction

Contents (read only the section you need):

- What MS41 can and cannot do
- What a boosted engine meets first
- Fuel above the last load column
- Part throttle boost runs at lambda 1
- Items to change
- Target sheet
- Ignition and knock
- Sensor and air path
- Boost control
- Order of work
- Flaws to look for
- What a log shows

## What MS41 can and cannot do

Holds for all supported families (ID41, ID43, ID59, ID42, ID60, ID12, ID85).

- No boost pressure sensor, no boost target, no wastegate output, no overboost cut in the calibration. Diolum's category "Forced Induction" holds only the two air mass error thresholds. [dio: ID60/Maximum Mass Air Threshold for MAF Error, ID60/Minimum Mass Air Threshold for MAF Error]
- Boost shows up as load in mg/stroke through the air mass sensor. That works as long as all air passes the sensor and the sensor is not at its end.
- The throttle is a cable. The DME cannot close it to limit torque.
- SS1v2 is a modified program with speed density and boost functions. It is another definition and not covered here.

## What a boosted engine meets first

Holds for all families, values from the images. "Map ends" means its last breakpoint; what the DME returns above it is not proven, see the next section. Rough scale: 500 mg/stroke is about what a stock engine draws at its best [assumed: the axes end at 700 and the knock tables at 501]. mg/stroke rises in proportion to manifold pressure at equal temperature, so 0.5 bar gives about 750 and 1 bar about 1000.

| Load, mg/stroke | Limit | Effect |
| --- | --- | --- |
| any | full load trigger is throttle angle | boost at part throttle runs at lambda 1 |
| 349 (ID42 398) | upper end of the window of the air mass against throttle check, 1504 to 3488 rpm; ID42, ID60, ID12, ID85 | plausibility fault in early spool |
| 501 (ID42, ID12 550) | knock threshold and window tables end | thresholds stay at the last column [assumed: held] |
| 523 | lambda controller, max. knock retard, throttle change maps end | |
| 577 (ID42, ID12 626) | catalyst protection enrichment ends | |
| 700 (ID42 750) | **base fuel and base ignition end** | fuel no longer follows air [assumed: held] |
| 671 at 6000 rpm (ID42 776) | sensor curve ends at 725 kg/h (838) | load stops rising |
| 801 | `c_maf_max` ("Torque Model - Max. Air Mass (new)") | torque value for the gearbox stops |
| 948 at 6000 rpm | 1024 kg/h number format ends | |
| 1002 | `c_maf_max_diag` | sensor fault, substitute load |
| 1389 | load format ends | |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

The order depends on rpm. At 3500 rpm the fuel map ends first, the sensor much later (1151 mg/stroke). At 6500 rpm the stock curve ends at 620, before the map.

## Fuel above the last load column

Holds for all families.

**This whole section rests on one assumption: the last map column is held above its breakpoint.** No MS41 source proves it. See [load.md](load.md). What is right in either case:

1. Put the last breakpoint above the highest load the engine will reach, with a reserve of about 5 %, and fill the new columns with real fuel and ignition values. Then nothing is read above the axis.
2. Raise boost only while the calculated load of the last pull (air mass x 5555.56 / rpm) stays below that breakpoint.
3. To learn the answer on your DME: at steady speed go a little above the last breakpoint at low boost with a wideband, and compare "Injector PW" with load. Flat time means held. Rising time means the DME extrapolates, and then the ignition map goes on falling or rising with its last slope too.

If the column is held, injection time stays constant while air rises:

    real lambda = commanded lambda x real load / 700        (ID42: 750)

| Real load | 700 | 800 | 900 | 1000 |
| --- | --- | --- | --- | --- |
| Factor on lambda | 1.00 | 1.14 | 1.29 | 1.43 |
| Commanded 0.80 becomes | 0.80 | 0.91 | 1.03 | 1.14 |

The same happens when the sensor is at its end, only that the log then shows a load that stops too. In both cases a pull that looks right at 0.4 bar goes lean within a few hundred rpm at 0.7 bar.

Start values for a new column: fuel = old last column x new load / old last load, in ms without dead time. Keep the VANOS correction at its last value. [assumed: time in proportion to air / wideband at each new column] Spark there comes from the dyno, not from arithmetic.

So stretch the axis before boost rises, whichever way the DME reads. One axis `ldpm_maf_1_3` ("X Axis - Load") serves fuel and ignition, 5 maps (4 in ID59 and ID12), 12 points and no more. A worked example is in [load.md](load.md).

## Part throttle boost runs at lambda 1

Holds for all families.

`id_pvs_fl__n` ("Detection - Open Loop Enrichment") looks at throttle angle over rpm. 60 degrees at 3500 rpm with 0.5 bar is still closed loop, with the controller actively holding lambda 1.

1. **Lower the angle.** In the ID41-328i and ID59 images it is 119.5 degrees from 1120 to 3100 rpm, which means never. [bin: ID41-328i, ID59] A start: the angle at which your engine reaches about 100 kPa in the manifold at that rpm, read from a log.
2. **Remove the side conditions**: `c_vs_min_fl` ("Full Load Detection - Min. Vehicle Speed (new)") 120 to 0 km/h. The speed is asked for only while the coolant is colder than 75 C (`c_tco_min_fl` ("Full Load Detection - Min. ECT (new)")); ID12 has 0 and -9.75 C already. [xdf: c_vs_min_fl, c_tco_min_fl]
3. **The enrichment knows only rpm.** `ip_ti_fl__n` ("Fuel Injection - Open Loop Enrichment") gives the same factor at 400 and at 1000 mg/stroke. For more fuel with more boost make the base map richer in the columns above about 600 mg/stroke. Below the trigger angle the lambda controller takes that away again, up to 28 %, and may learn it below 250 kg/h.
4. Catalyst protection (`ip_ti_cop__n__maf` ("COP - Fuel Enrichment - Nominal")) does depend on load, and it can enrich below the trigger angle, but by one definition text only while ignition is being retarded. [rr: ID60/COP - Minimum Ignition Correction] Not proven: its tables hold values for 0 degrees too. Measure lambda before you count on it or rule it out. See [fuel.md](fuel.md).

## Items to change

Holds for all families unless noted.

| Item | Change | Page |
| --- | --- | --- |
| Air mass curve, mode byte | new sensor; 2048 kg/h mode needs program code and a program checksum | [load.md](load.md) |
| `c_maf_max_diag` ("Maximum Mass Air Threshold for MAF Error") | 1002 to 1389 [rr: ID12/Maximum Mass Air Threshold for MAF Error] | [load.md](load.md) |
| `c_maf_min_diag` ("Minimum Mass Air Threshold for MAF Error") | 0, only with a sensor that reads 0 on reverse flow | [load.md](load.md) |
| "MAF/TPS Plausibility - Max RPM (new)" | below "MAF/TPS Plausibility - Min RPM (new)", or widen "MAF/TPS Plausibility - Max Ratio (new)" as ID42 does (16) [assumed: an empty rpm window never matches]. ID42, ID60, ID12, ID85 | [load.md](load.md) |
| `ldpm_maf_1_3` | stretch, re-interpolate all maps on it | [load.md](load.md) |
| `c_thr_maf_add_min` ("Alpha-N Mode - Minimum TPS (new)") | first check: does the DME correct load by throttle above 36 degrees (ID42 18, ID12 32)? | [load.md](load.md) |
| all ms items | factor for the injectors | [injectors.md](injectors.md) |
| `id_pvs_fl__n`, `ip_ti_fl__n`, `c_vs_min_fl` | earlier and richer | [fuel.md](fuel.md) |
| `ip_maf_min_cop__n__iga_dif` ("COP - Minimum Load"), `ip_ti_cop__n__maf` | decide: use it as load enrichment or switch it off | [fuel.md](fuel.md) |
| `ip_igab__n__maf` ("Ignition Timing - Base"), `ip_igab_cat_var__n__maf` | new values above 500, both maps | [ignition.md](ignition.md) |
| `ldpm_maf_1_9` ("Knock Tables X Axis (Load)") | stretch, 18 tables follow | [knock.md](knock.md) |
| "VANOS - Min. Load (Light Throttle) (MT)", "VANOS - Min. Load (Light Throttle) (AT)" | cells of 1002 to 1302 mean "off": to 1389, or boost switches the cam on | [vanos.md](vanos.md) |
| "Ignition Retard - Fast Increasing TPS (new)" | last load column, 425 (ID42, ID12 485) mg/stroke: it stands for all load above | [ignition.md](ignition.md) |
| "Ignition Timing - Base - ECT/IAT Compensation - Nominal", with its "(No Lambda)" twin in ID41, ID43, ID42, ID60, ID85 | last load column, 523 mg/stroke, and the rows at high rpm | [ignition.md](ignition.md) |
| Byte 6 | one sensor, if the manifold has one | [lambda.md](lambda.md) |

An automatic gearbox gets a torque value from load. The torque tables end at 588 and `c_maf_max` at 801 mg/stroke, so the gearbox underestimates a boosted engine and shifts with too little pressure [assumed: from the table names]. [bin: ID60-328i]

## Target sheet

Example for an ID60, 1000 mg/stroke at 5500 rpm. Replace the numbers with yours.

| Step | Calculation | Result |
| --- | --- | --- |
| Air mass | 1000 x 5500 / 5555.56 | 990 kg/h |
| Sensor | stock 725, format 1024 | new sensor; 1024 mode is just enough, no reserve |
| Base time, stock injector | 16.8 ms x 1000 / 700 | 24.0 ms |
| Lambda 0.78 | x 1.28 (`ip_ti_fl__n` raw 72) | 30.7 ms |
| Cycle at 5500 rpm | 120000 / 5500 | 21.8 ms |
| Injector factor for 80 % duty | (0.80 x 21.8 - 0.85) / 30.7 | 0.54 |
| Injector flow | 228 / 0.54, 228 being the wiki's example for stock | 422 cc/min at the same pressure |
| Load axis | last point 5 % above the target | 1050 mg/stroke, raw 49540 |

[bin: ID60-328i] [wiki: Siemens MS41#Aftermarket Injector Scaling] The dead time of 0.85 ms is that of the DEKA in [injectors.md](injectors.md). Duty says only that the injector can deliver; whether it is asked to is decided by the trigger and the load axis above.

The 1024 kg/h format is the point to decide early. Above about 1000 kg/h (roughly 450 to 500 hp [assumed: 2 kg/h per hp]) use the 2048 mode, because the table has to be made anew for it. No image has that mode, so it is untested here; the switch byte depends on the program version, see [load.md](load.md#the-2048-kgh-mode).

## Ignition and knock

Holds for all families. Details in [ignition.md](ignition.md) and [knock.md](knock.md).

- Base ignition above 700 mg/stroke is whatever the last column says [assumed: held; if not, it continues the last slope]. In the ID60-328i image that is 15 to 17 degrees from 4600 rpm up, at 700. [bin: ID60-328i] The ID12-M3 image has 25.5 at 6437 rpm. [bin: ID12-M3] Neither was made for boost. In ID41, ID59 and ID60 the cell at 3600 rpm and 700 mg/stroke holds 9.75: extrapolate the new columns from 625 there, or the hole spreads. [bin: ID41-328i, ID59, ID60-328i]
- "Ignition Timing - Base 2" exists in ID41, ID43, ID42, ID60, ID85. Change it too: it holds stock timing. [dio: ID41/Ignition Timing - Base 2, ID43/Ignition Timing - Base 2, ID42/Ignition Timing - Base 2, ID60/Ignition Timing - Base 2, ID85/Ignition Timing - Base 2]
- Knock thresholds above 501 mg/stroke come from the last column. Boost raises engine noise, so false knock at high load is likely until the axis and thresholds are redone [assumed: compare "knock voltage" channels with load].
- Retard reaches at most `ip_iga_max_knk__n__maf` ("Max. Knock Retard (Lambda) (new)") [assumed: the meaning is disputed, see [knock.md](knock.md)]. Its load axis ends at 523. [bin: ID60-328i] Do not count on it to rescue a map that is 10 degrees too early.
- Intake temperature compensation matters more than before. Its load axis ends at 523 as well. [bin: ID60-328i] The sensor must sit after the intercooler.

## Sensor and air path

Holds for all families.

- Sensor before the compressor (draw through): the curve stays valid, but a blow-off valve must return its air behind the sensor. Vented air has been measured and is fuelled: rich at each lift.
- Sensor after the compressor (blow through): the curve of the housing no longer holds; flow around the element changes. Recalibrate all cells [assumed: practice, no MS41 source].
- Any leak between sensor and engine under boost: air measured but lost, rich at high load. Under vacuum the same leak is lean at idle. Rich at boost with positive additive trim at idle is therefore a leak, not a map.
- Pulses at low rpm and high load, or reverse flow after a lift, can push a reading to 0 and trip `c_maf_min_diag`. [rr: ID12/Minimum Mass Air Threshold for MAF Error]
- The substitute load has no boost in it (545 to 670 mg/stroke at most). [bin: ID60-328i, ID42-alpina] If the sensor is unplugged or set as faulty under boost, the engine is lean at once.
- Fuel pressure must rise with boost: hose from the regulator to the manifold. See [injectors.md](injectors.md).

## Boost control

MS41 has none. It is done outside: wastegate spring, manual or electronic controller. What the DME can do to stop the engine:

- rpm limit, see [limits.md](limits.md)
- no load-based fuel cut was found in the definitions of the supported families [assumed: searched by title and unit]. An overboost cut needs a pressure switch or a controller of its own.

## Order of work

1. Log the engine before the change: air mass at full load over rpm, throttle angle, trims, front sensors.
2. Sensor and curve. Check at idle and cruise that trims stay within 5 %.
3. Injectors with all ms items. Trims again within 5 %.
4. Stretch the main load axis and the knock axis, fill the new columns. Check that the old operating points give the same time and timing as before.
5. Raise `c_maf_max_diag`, handle the plausibility check, set the full load trigger and its side conditions.
6. Ignition above 500 mg/stroke low to begin with, in both base maps.
7. First pulls at wastegate pressure, wideband recorded with rpm and air mass. Compare calculated load with the last axis point and the sensor voltage with 5 V.
8. Then raise boost in steps, one step per checked log.

## Flaws to look for

- Load axis still ends at 700 on a car said to make boost.
- Axis stretched, but fuel in the new columns equal to the old last column: lean in proportion to load. Values must rise with load.
- Ignition in the new columns the same as at 700.
- Full load trigger at 119.5 degrees between 1120 and 3100 rpm (ID41, ID59).
- `c_maf_max_diag` at 1002 with about 1 bar or more.
- Air mass curve ends at 725 kg/h with a bigger sensor fitted, or 2048 mode set in a file for another program version.
- Injector ms items only partly scaled.
- Base 2 left stock.
- Maximum knock retard raised or thresholds raised to quiet knock without a noise log.
- Tuned by duty cycle alone, no lambda record.

## What a log shows

- Calculated load flat while rpm rises, "MAF Sensor Voltage" near 5 V: sensor at its end. [ldef: MAF Sensor Voltage]
- Calculated load still rising, "Injector PW" flat: past the last column of the base map, and proof that it is held. The channel has no dead time in it. [ldef: Injector PW]
- Controller swinging at 600 mg/stroke or more: closed loop under boost. The angle threshold is too high.
- Front sensor at 4.5 V or more under load: lean, not rich. See [lambda.md](lambda.md).
- Load drops to a value that follows only throttle, with a stored air mass fault: substitute load. Check the two thresholds and the plausibility window.
- Use air mass and rpm for load: 990 kg/h at 5500 rpm is 1000 mg/stroke. "Engine Load" read far too low on the one car tested because the published address is wrong for it. [log: car-b1fixed.csv] See [log-channels.md](log-channels.md).
