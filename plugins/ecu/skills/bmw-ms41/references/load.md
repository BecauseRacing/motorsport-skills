# BMW MS41: load and air mass

Contents (read only the section you need):

- What load is
- The ceilings, in the order an engine meets them
- The air mass sensor curve
- The 2048 kg/h mode
- Changing the sensor
- The main load axis and what shares it
- Other load axes
- Load filter
- Alpha-N mode above a throttle angle
- Air mass diagnosis
- Substitute load (alpha-N)
- Flaws to look for
- What a log shows

Offsets are 24 KB calibration offsets. In a 256 KB file as stored on disk add 0x14000, for example 0x0B44 becomes 0x14B44. [bin: ID60-328i] The definitions for ID43 and ID85 were not tested against an image.

## What load is

Holds for all families.

The DME turns the air mass signal and engine speed into air per intake stroke. Every main map uses that number.

    load [mg/stroke] = air mass [kg/h] x 5555.56 / rpm

The factor is 1,000,000 mg / 60 min / 3 intake strokes per revolution (six cylinders). [assumed: arithmetic; it fits the maps and the log below]

- Idle at 65 C coolant on one ID59 car: 16.25 kg/h at 707 rpm = 127.7 mg/stroke. [log: car-b1fixed.csv]
- There is no torque model in front of the fuel and ignition maps. Load goes straight in. [assumed: the axes of `ip_tib__n__maf` and `ip_igab__n__maf` are rpm and mg/stroke in every family]
- There is no manifold pressure item in the supported families. Boost is only visible as more mg/stroke. [assumed: no such item in the definitions of the seven families]

Two number formats occur:

| Format | Step | End |
| --- | --- | --- |
| 16 bit, main axis | x*1389/65535 = 0.0212 mg/stroke | 1389 |
| 8 bit, thresholds and small axes | x*1389/255 = 5.447 mg/stroke | 1389 |

[dio: ID60/Fuel Injection - Base, ID60/COP - Minimum Load]

1389 mg/stroke is the end of the number format in every version. [web: openms41]

## The ceilings, in the order an engine meets them

Holds for all families; the table values are from the images. "Last breakpoint" means the map has no data above it.

**Not proven: what a map returns above its last breakpoint.** This skill assumes the last column is held [assumed: usual for such lookups, no MS41 source says it / log injection time and calculated load above the last breakpoint: flat time = held]. Do not build on either answer. What is right in both cases: put the last breakpoint above the highest load the engine reaches, with real values in it.

| Load, mg/stroke | What ends there |
| --- | --- |
| 501 (ID42, ID12: 550) | knock threshold and window tables |
| 523 | warm-up, catalyst heating and lambda controller maps, `ip_iga_max_knk__n__maf` ("Max. Knock Retard (Lambda) (new)") |
| 577 (ID42, ID12: 626) | catalyst protection enrichment `ip_ti_cop__n__maf` ("COP - Fuel Enrichment - Nominal") |
| 588 | torque interface tables |
| 700 (ID42: 750) | base fuel and base ignition |
| 725 kg/h (ID42: 838 kg/h) | highest value in the sensor curve: 671 (776) mg/stroke at 6000 rpm |
| 801 | `c_maf_max` ("Torque Model - Max. Air Mass (new)") |
| 1002 | `c_maf_max_diag` ("Maximum Mass Air Threshold for MAF Error") |
| 1024 kg/h | end of the sensor number format: 948 mg/stroke at 6000 rpm |
| 1389 | end of the load number format |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

So "the load limit is 1389" is true and of little use. A boosted engine runs off the knock tables near 500, off the fuel and ignition maps at 700, and out of the sensor curve near 670 at 6000 rpm. See [forced-induction.md](forced-induction.md).

Which of the two format ends comes first depends on speed: 1024 kg/h equals 1389 mg/stroke at 4096 rpm. Below that speed the load format ends first, above it the air mass format.

| rpm | 725 kg/h | 838 kg/h | 1024 kg/h |
| --- | --- | --- | --- |
| 4000 | 1007 | 1163 | 1389 (clipped) |
| 5000 | 806 | 931 | 1138 |
| 6000 | 671 | 776 | 948 |
| 6500 | 620 | 716 | 875 |

## The air mass sensor curve

Holds for all families.

`id_maf_tab__v_maf_1__v_maf_2 (1x256)` ("MAF") is one table of 256 cells, 16 bit, 0.015625 kg/h per count, 0 to 1024 kg/h. The definitions show it twice, as 16x16 and as 256x1 ("MAF (1024 kg/hr Mode) (256x1)"). Both views are the same bytes. [dio: ID60/MAF, ID60/MAF (1024 kg/hr Mode) (256x1)]

| Family | ID41 | ID43 | ID59 | ID42 | ID60 | ID85 | ID12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Offset | 0x2B4A | 0x2B4C | 0x2892 | 0x2C74 | 0x2DB6 | 0x2DC0 | 0x2AD6 |

[dio: ID41/MAF, ID43/MAF, ID59/MAF, ID42/MAF, ID60/MAF, ID85/MAF, ID12/MAF]

The cell index is the sensor voltage in 256 steps: index = the logger's 10-bit count / 4 = V x 51.15, 0.0196 V per cell, cell 255 = 4.98 V. The XDF labels cell 255 with 5.018 V (x 50.8), the curve catalog uses x 51.2: under 1 % apart, and the log cannot tell them apart. [xdf: id_maf_tab__v_maf*] [repo: CAATZ/bimmerstein-tuning-suite/ecueditor/core/maf_scaling/data/catalog-v1.json] Logged voltage and air mass of the ID59 car fit the curve of the ID59 image that way. [log: car-coldstart.csv, car-b1fixed.csv] [bin: ID59]

| Cell (V) | ID41, ID59, ID60, ID12 | ID42-alpina |
| --- | --- | --- |
| 64 (1.25) | 29.47 | 36.39 |
| 128 (2.50) | 113.20 | 161.66 |
| 192 (3.75) | 350.36 | 432.48 |
| 224 (4.38) | 532.31 | 617.16 |
| 240 (4.69) | 628.5 | 725.45 |
| 255 (4.98) | 725.09 | 837.55 |

kg/h. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- The ID12-M3 image has the same 256 values as the 328i images. The M3 calibration does not carry a bigger curve. [bin: ID12-M3, ID60-328i]
- The curve is steep at the top: the last 15 cells (0.29 V) cover 97 kg/h. Noise there moves load a lot.

## The 2048 kg/h mode

The switch is program code, not calibration. It can only be set in a 256 KB file.

Each 256 KB definition of Diolum has five items the 24 KB one lacks: "Checksum - Program Code Section (new)", "Checksum - Program Code CRC (new)", "Checksum - Boot Sector CRC (new)", "MAF Mode - 2048 kg/hr (new)" and "MAF (2048 kg/hr Mode) (EDIT) (new)". [dio: ID60/MAF Mode - 2048 kg/hr (new), ID60/MAF (2048 kg/hr Mode) (EDIT) (new)]

- The mode item is one byte: 0x42 = 1024 kg/h (as delivered), 0x32 = 2048 kg/h. [dio: ID60/MAF Mode - 2048 kg/hr (new)]
- The byte sits at another place in each program version:

| Program text at 0x6007 | File offset | Seen as 0x42 in an image |
| --- | --- | --- |
| 064101 (ID41) | 0x28621 | not tested |
| 064100 (ID41) | 0x28635 | not tested |
| 064300 (ID43) | 0x28621 | not tested |
| 065900 (ID59) | 0x281D7 | yes |
| 094201 (ID42) | 0x30CBD | yes |
| 096000 (ID60) | 0x32951 | yes |
| 096001 (ID60) | 0x32981 | not tested |
| 098500 (ID85) | 0x32959 | not tested |
| 091202 (ID12) | 0x30ED5 | yes |
| 091201 (ID12) | 0x30E99 | not tested |

[dio: */MAF Mode - 2048 kg/hr (new)] [bin: ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

The offsets are for a normal 256 KB file. In a memory read (`.mem`, CPU order) the program text is at 0x2007 and each offset is 0x4000 higher, for example 0x2C1D7 for 065900. [dio: ID59/MAF Mode - 2048 kg/hr (new)]

Read the program text first. In the ID60 image with 096000 the byte at the 096001 offset is 0xF4, so the wrong row writes into other code. [bin: ID60-328i]

What changes with 0x32:

1. The same 256 cells now count 0.03125 kg/h each. "MAF (2048 kg/hr Mode) (EDIT) (new)" is the same table with the doubled factor. [dio: ID60/MAF (2048 kg/hr Mode) (EDIT) (new)]
2. An untouched table therefore reads twice the air. Each raw cell must be halved for the same sensor. [web: openms41] The load axes, thresholds and base maps stay: load comes out the same [assumed: only the curve has a doubled item in the definition / compare logged idle air before and after].
3. Program bytes changed, so the program checksum must be recalculated. See [software.md](software.md) and [flashing.md](flashing.md).
4. In a 24 KB file nothing shows the mode. Write it into the file name: the same bytes mean 725 or 1450 kg/h. [assumed: the switch byte lies outside the calibration]

No image has 0x32 and no source here logs an engine in this mode. The load format still ends at 1389 mg/stroke. [web: openms41] In 2048 mode that is reached at 1500 kg/h at 6000 rpm, so the last quarter of the range is of no use below about 8190 rpm. [assumed: arithmetic]

The wiki page on a 2048 switch covers MS42 and MS43. Its addresses are not for MS41. [wiki: 2048kg/h MAF Sensor Switch]

## Changing the sensor

The BimmerStein tuning suite ships 256-point curves. Two of them match images cell for cell: the M52 3 inch curve is the common one above, the Alpina 3.5 inch curve is the one in ID42-alpina. That is the best check that its voltage grid fits MS41. [repo: CAATZ/bimmerstein-tuning-suite/ecueditor/core/maf_scaling/data/catalog-v1.json] [bin: ID60-328i, ID42-alpina]

| Curve in the catalog | Cell 128 | Cell 192 | Highest value, kg/h | Fits 1024 mode |
| --- | --- | --- | --- | --- |
| M52 3 inch 1703275 | 113.20 | 350.36 | 725.09 | yes |
| Alpina 3.5 inch | 161.66 | 432.48 | 837.55 | yes |
| E46 330Ci 7567451 | 127.03 | 381.13 | 1023.98 | exactly |
| M50 3 inch 1747155 | 207.5 | 558.5 | 1042.75 | clips at the end |
| S50 Euro 3.5 inch 1403123 | 213.75 | 580.75 | 1122.75 | no |
| Porsche 803 | 259.8 | 676.4 | 1236.6 | no |
| M62 82 mm 1433567 | 123.6 | 436.8 | 1349.6 | no |
| Audi RS4 83 mm | 151.72 | 588.72 | 1795.8 | no |
| HPX 3 inch | 324.94 | 1037.79 | 2386.7 | no, and past 2048 |

[repo: CAATZ/bimmerstein-tuning-suite/ecueditor/core/maf_scaling/data/catalog-v1.json]

Sources disagree on two sensors. OpenMS41 lists, with question marks of its own, the Euro M3 sensor at 834 kg/h and the 540i one at 843 kg/h; the catalog has 1122.75 and 1053.5 (M60 1702078). [web: openms41] Different housings or part numbers would explain it [assumed: neither source gives the housing for certain]. Compare a logged idle and a logged pull before trusting either.

Rules for the swap:

1. Replace all 256 cells. Raw = kg/h x 64 in 1024 mode, x 32 in 2048 mode. Limit 65535.
2. Values over 65535 must be clipped, not wrapped. A wrapped cell reads near zero air at the highest flow.
3. The curve must rise in every cell above the zero region. The HPX curves of the catalog start below zero: clip those cells to 0.
4. A curve belongs to one housing diameter. The same insert in another tube needs all cells multiplied by the area ratio as a start. [assumed: flow at equal velocity]
5. A sensor that needs a pull-up depends on the DME's input. The suite's presets use 8,980 ohm for MS41 and 4,700 ohm for MS43, so a curve made on MS43 is off on MS41. [repo: CAATZ/bimmerstein-tuning-suite/manual/USER_MANUAL.md]
6. Leave base fuel alone. If the sensor is right, load is right, and trims stay where they were.

Correcting part of a curve from trims (`ms41_log.py fuel` lists the voltages and start values, `check` a bend in the stored curve):

- New cell = old cell x (1 + trim) inside the voltages that several speeds confirm.
- At an end where the log stops inside the error, fade the correction evenly to 0 over the next 0.1 to 0.2 V, up to the first voltage with a trim near 0 if the log has one. No step, no falling cell. [assumed: a sensor curve is smooth / log those voltages after the change]
- A bend in the stored curve at the same place as the trims is a second, independent sign that the curve was edited. That is enough for a first correction; the next log confirms it.
- Curve first, then a new log, then the map. Map cells whose error shows at voltages where the curve is right can go into the same file, no others.

Do not hide a wrong sensor curve in `ip_tib__n__maf`: ignition, VANOS and catalyst protection use the same load and stay wrong.

## The main load axis and what shares it

The 12 point axis `ldpm_maf_1_3` ("X Axis - Load") is stored once. Changing it moves several maps.

| | ID41 | ID43 | ID59 | ID42 | ID60 | ID85 | ID12 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Load axis offset | 0x077C | 0x077E | 0x074E | 0x08A6 | 0x08C8 | 0x08D2 | 0x0898 |
| Maps on it | 5 | 5 | 4 | 5 | 5 | 5 | 4 |
| rpm axis offset | 0x0796 | 0x0798 | 0x0768 | 0x08C0 | 0x08E2 | 0x08EC | 0x08B2 |
| Tables on it | 7 | 7 | 6 | 7 | 7 | 7 | 6 |

[dio: */Fuel Injection - Base, */Ignition Timing - Base]

On the load axis:

1. `ip_tib__n__maf` ("Fuel Injection - Base")
2. `ip_ti_ivvt__n__maf` ("Fuel Injection - Base - VANOS Correction")
3. `ip_igab__n__maf` ("Ignition Timing - Base")
4. `ip_iga_ivvt__n__maf` ("Ignition Timing - Base - VANOS Correction")
5. `ip_igab_cat_var__n__maf` ("Ignition Timing - Base 2"), which ID59 and ID12 do not have

The 16 point rpm axis `ldpm_n_2_3` ("Y Axis - Engine Speed") also carries `ip_ti_fl__n` ("Fuel Injection - Open Loop Enrichment") and `id_pvs_fl__n` ("Detection - Open Loop Enrichment").

Breakpoints in the images:

- ID41-328i, ID59, both ID60: 50 75 125 175 250 325 375 425 475 525 625 700
- ID42-alpina: the same up to 525, then 650 750
- ID12-M3: 25 75 125 175 250 325 375 425 475 550 625 700

[bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]

### Moving the axis: example

ID60-328i image, base fuel at 5000 rpm. New axis 50 75 125 175 250 325 400 475 550 650 800 950: the points 375, 425, 525, 625, 700 make way for 400, 550, 650, 800, 950.

| New point | Axis raw | Base time raw | ms | How |
| --- | --- | --- | --- | --- |
| 400 | 18873 | 1800 | 9.60 | between 1691 (375) and 1909 (425) |
| 475 | 22411 | 2121 | 11.31 | unchanged |
| 550 | 25950 | 2449 | 13.06 | between 2321 (525) and 2832 (625) |
| 650 | 30668 | 2938 | 15.67 | between 2832 (625) and 3150 (700) |
| 800 | 37745 | 3600 | 19.20 | 3150 x 800/700 |
| 950 | 44822 | 4275 | 22.80 | 3150 x 950/700 |

[bin: ID60-328i] The two points above 700 are extrapolated in proportion to load, a start value only.

Then do the same interpolation in all rows of the other four maps (three in ID59 and ID12). Ignition above 700 needs numbers of its own; extrapolating is not possible. The two VANOS corrections are signed: the fuel one is centred on raw 32768, the ignition one on 128. Between two points interpolate as usual. Above 700 never multiply the raw number by the load ratio: scale the ms value, and hold the ignition correction. [dio: */Fuel Injection - Base - VANOS Correction, */Ignition Timing - Base - VANOS Correction]

## Other load axes

Holds for the image named. Only the last breakpoint is given, because it decides what a boosted engine loses. mg/stroke.

| Tables | ID41, ID59, ID60 | ID42 | ID12 |
| --- | --- | --- | --- |
| Idle ignition | 240 | 240 | 340 |
| Oxygen sensor heater duty | 452 | 452 | 452 |
| Knock threshold and window (`ldpm_maf_1_9`, "Knock Tables X Axis (Load)") | 501 | 550 | 550 |
| Catalyst protection enrichment | 577 | 626 | 626 |
| Torque interface | 588 | 588 | 588 |
| Load filter (the deceleration one: 327, ID12 654) | 801 | 801 | 752 |
| Lambda controller, warm-up, accel and decel factors | 523 | 523 | 523 |

[bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]

18 tables share the knock axis in every family (threshold factor, window start and window end for six cylinders), so it can be stretched in one step, with all 18 re-interpolated. [dio: */Knock Tables X Axis (Load)] See [knock.md](knock.md). ID42's short-term lambda maps end at 512. [bin: ID42-alpina]

## Load filter

Holds for all families.

- `ip_crlc__n__maf_mes` ("Load Filter - Coefficient (vs RPM/Air Mass) (new)"): weight of the new reading, 0 to 1. Higher is faster. [assumed: usual meaning of a filter factor x/256]
- `ip_crlc_pur__n__maf_mes` ("Load Filter - Coefficient (Deceleration) (vs RPM/Air Mass) (new)"): the same on a closing throttle.
- `ip_maf_ini_st_is__tco` ("Air Mass - Initial Value at Start (vs ECT) (new)"): load used at start, 283 to 474 mg/stroke, ID12 365 to 403. [bin: ID60-328i, ID12-M3]

Three single values do the same at idle and on overrun: `c_crlc_is` ("Load Filter - Coefficient (Idle) (new)") 0.125 (ID12 0.195), `c_crlc_stall` ("Load Filter - Coefficient (Intercept) (new)") 0.324 (ID12 0.5) and the curve `ip_crlc_pu__n` ("Load Filter - Coefficient (Idle/Overrun) (vs RPM) (new)"). [bin: ID60-328i, ID12-M3]

The ID60 image has 0.10 to 0.55, slowest at low rpm and high load (0.10 at 800 rpm, 801 mg/stroke). The ID12-M3 image has 0.11 to 0.93, fastest at 1600 rpm and low load. [bin: ID60-328i, ID12-M3] A larger throttle or a sensor far from the throttle is a reason to touch them; a wrong mixture in steady state is not.

## Alpha-N mode above a throttle angle

Holds for all families. Three items that look like part of the normal load calculation, not of the substitute for a dead sensor [assumed: from the Siemens text below]:

| Item | ID41, ID59, ID60 | ID42 | ID12 |
| --- | --- | --- | --- |
| `c_thr_maf_add_min` ("Alpha-N Mode - Minimum TPS (new)") | 36.1 deg | 17.8 | 32.3 |
| `c_maf_add_cor_min` ("Alpha-N Mode - Min. Load Correction (new)") | 223 mg/stroke | 223 | 354 |
| `c_maf_add_crlc` ("Alpha-N Mode - Filter Coefficient (new)") | 0.035 | 0.012 | 0.148 |

[bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3] ID12 adds an rpm window, 2016 to 3488, in "Alpha-N Mode - Min. RPM (new)" and "Alpha-N Mode - Max. RPM (new)". [bin: ID12-M3]

- The Siemens text calls it an additive air mass correction, from a minimum throttle angle and above a minimum threshold. [xdf: c_thr_maf_add_min, c_maf_add_cor_min, c_maf_add_crlc] Diolum's title says alpha-N. How the load is changed is not in the sources.
- It matters because the angle is passed on every pull. Compare the logged load channel with air mass x 5555.56 / rpm above that angle at steady speed. If they part, the DME corrects load from throttle, and boost would be read wrongly [assumed: from the names / that comparison].

## Air mass diagnosis

Holds for all families unless noted.

| Item | Images | Meaning |
| --- | --- | --- |
| `c_maf_max_diag` ("Maximum Mass Air Threshold for MAF Error") | 1002 mg/stroke | above it the sensor counts as shorted to battery [xdf: c_maf_max_diag] |
| `c_maf_min_diag` ("Minimum Mass Air Threshold for MAF Error") | 5.447 mg/stroke (raw 1) | below it the sensor counts as dead |
| `c_n_min_maf_diag` ("Air Mass Plausibility - Min. RPM (new)") | 1216 rpm | plausibility check from here |
| `c_thr_min_maf_diag` ("Air Mass Plausibility - Min. TPS (new)") | 5.155 deg | and from this throttle angle |
| `c_abc_inc_maf` ("DTC 8 - Debounce Step (new)") | 2 | fault counter step |
| `c_abc_max_maf` ("DTC 8 - Confirmation Threshold (new)") | 20 | counter value that stores the fault |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- With forced induction set the maximum to 1389. [rr: ID12/Maximum Mass Air Threshold for MAF Error] At 1002 the DME takes the real reading for a sensor fault at the point of highest load.
- Rustle labels the threshold's unit as RPM. The scaling is mg/stroke. [rr: ID12/Maximum Mass Air Threshold for MAF Error] [dio: ID12/Maximum Mass Air Threshold for MAF Error]
- A sensor that reads 0 on reverse flow (Audi RS4) trips the minimum. Set it to 0 or fill the zero cells of the curve with a small value. [rr: ID12/Minimum Mass Air Threshold for MAF Error]

A second check compares air mass with throttle angle. It exists only in ID42, ID60, ID12 and ID85:

| Title | ID60, ID12 | ID42 |
| --- | --- | --- |
| "MAF/TPS Plausibility - Min RPM (new)" | 1504 | 1216 |
| "MAF/TPS Plausibility - Max RPM (new)" | 3488 | 3488 |
| "MAF/TPS Plausibility - Min Load (new)" | 152.5 | 152.5 |
| "MAF/TPS Plausibility - Max Load (new)" | 348.6 | 397.6 |
| "MAF/TPS Plausibility - Min Ratio (new)" | 0.5 | 0.0625 |
| "MAF/TPS Plausibility - Max Ratio (new)" | 1.5 | 16 |

[bin: ID60-328i, ID60-528i, ID12-M3, ID42-alpina]

A turbo that spools at part throttle gives far more air than the throttle angle explains, and trips it. Rustle's way out is the rpm window. [rr: ID12/MAF Plausibility Check - High RPM Threshold] The ID42 image shows another: a ratio window so wide (0.0625 to 16) that it hardly ever fails. [bin: ID42-alpina]

## Substitute load (alpha-N)

Holds for all families. When the sensor has failed, load comes from throttle angle, idle valve duty and rpm. [train: 11]

    load = ((idle valve part x throttle factor) + throttle part) x intake temperature factor

[rr: ID12/AlphaN - TPS]

| Item | Content |
| --- | --- |
| `ip_maf_diag_1__n__pvs_av` ("AlphaN - TPS") | 6x8, highest value 545 (ID41, ID59, ID60), 670 (ID42), 643 (ID12) |
| `ip_maf_diag_2__n` ("AlphaN - TPS (DTC 12)") | rpm only, used with a throttle fault too, 49 to 142 |
| `ip_maf_isapwm_diag_1__n__isapwm_mmv` ("AlphaN - IACV") | idle valve part |
| `ip_maf_pvs_fac_diag_1__n__pvs_av` ("AlphaN - IACV (TPS Compensation)") | throttle factor on the idle valve part |
| `ip_maf_add_tia_fac__tia` ("AlphaN - IAT Compensation") | intake temperature factor |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

The table is naturally aspirated air. A boosted engine that falls back to it is fuelled for the throttle angle, not for the boost: at 900 mg/stroke of real air and 545 in the table, 40 % of the fuel is missing. Rustle says never to run it with forced induction. [rr: ID12/AlphaN - TPS]

The temperature factor in the ID60 image rises with temperature (0.83 at -30 C, 1.125 at 90 C), the opposite of air density. [bin: ID60-328i] Rustle shows the same bytes with the sign turned round, `-(x-128)`: about +13 % at -30 C and -12.5 % at 90 C, which fits density. [rr: ID60/AlphaN - IAT Compensation] So read it as a divisor and do not "correct" it [assumed: the definitions disagree / compare logged load at two temperatures with the sensor unplugged].

## Flaws to look for

- Curve scaled by a flat factor to "fix" fuel trims while the sensor is unchanged. Load is then wrong for ignition too.
- Mode byte 0x32 with a table that was not halved, or 0x42 with a halved one: load off by a factor of 2.
- Mode byte written at the offset of another program version.
- Curve that falls or jumps between neighbouring cells, or has a cell near 0 after a wrapped value.
- Load axis stretched but only base fuel re-interpolated. Compare the ignition cells with the original at the same mg/stroke.
- Axis points not rising, or two equal.
- Base maps extended to 950 while the curve still ends at 725 kg/h: the new columns are never reached above 4240 rpm.
- `c_maf_max_diag` at 1002 on a boosted engine.
- `c_maf_max_diag` raised to hide a real sensor fault on an engine without boost. Load cannot reach 1002 there.
- Curve from another maker's sensor taken over without the matching housing diameter.

## What a log shows

- "Mass Air Flow" counts 0.25 kg/h, so idle air is only 50 to 70 counts. [ldef: Mass Air Flow]
- "Engine Load" read about 90 times too low on the ID59 car (1.378 where air mass and rpm give 127.7): the published address holds the air mass there. On 1429373 load is at 0xFAFA with the normal scaling, see [log-channels.md](log-channels.md). For every other part number calculate load from "Mass Air Flow" and rpm until your own log shows that the channel fits. [ldef: Engine Load] [log: car-b1fixed.csv]
- Idle on that car below 800 rpm at 63 to 66 C: 12.5 to 22.5 kg/h, mostly 12.5 to 17. [log: car-b1fixed.csv]
- Sensor at its end: "MAF Sensor Voltage" goes flat near 5 V while rpm still climbs, and calculated load falls with rpm. [assumed: follows from the table end]
- Load jumps to a smooth value that follows the throttle only: the substitute load is active, read the fault memory. See [dtc.md](dtc.md).
