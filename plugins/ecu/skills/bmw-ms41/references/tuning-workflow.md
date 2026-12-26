# BMW MS41: tuning workflow, first file to finished car

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Rules for every iteration
- What to ask for first
- Identify the file and prove the fit
- Read the file before the first change
- Order of work
- Stage details
- Trims off or trims watched
- Where ID12 differs
- Hand over a change
- Job: injector change
- Job: air mass sensor change
- Job: boost conversion
- Job: higher rev limit
- Job: cams or displacement
- Job: lambda control or rear sensors absent
- Job: move a calibration between families
- Changes that belong together
- What a log shows
- Flaws to look for

The agent reads files, compares, calculates and proposes. The human flashes, drives and measures. Numbers and methods live on the subject pages; this page gives order and proof. Everything holds for all families unless a line says otherwise. ID43 and ID85 have a definition but no image, so nothing here was tried on them. The order was not tested on a car. The pass numbers are ours [assumed: from step sizes and item ranges / tighten them with your own repeat logs].

## Rules for every iteration

1. **Name two files with every log**: the image that ran and the channel definition that recorded it, with the DME part number.
2. **Air first.** Load is the axis of fuel, spark, knock and VANOS. A load error moves all of them at once.
3. **One subject per flash, one question per log.** Agree the question before the drive.
4. **Know the trim state.** What was learned at part load also acts at full load. [wiki: Siemens MS41#Injection]
5. **A new file for every flash**: `car_012_maf.bin`. Say in each proposal which file to go back to.
6. **Small steps.** Air and fuel by the measured error, at most 10 % per pass. Spark 0.75 or 1.125 deg (one count is 0.375). Rev limit 100 to 200 rpm.
7. **Say what would prove you wrong**: the log pattern that contradicts the proposal.

The loop. `T` is the script in this skill's folder. `D` is a RomRaider XML that holds the family, or for ID41 the XDF; give the real file, a symbolic link is refused:

```
T=path/to/bmw-ms41/scripts/ms41_bin.py
python3 $T info  car_012.bin --def D
python3 $T check car_012.bin --def D --ref car_000_first.bin
python3 $T show  car_012.bin --def D "Fuel Injection - Base"
python3 $T apply car_012.bin changes.json --def D -o car_013.bin
python3 $T diff  car_012.bin car_013.bin --def D
python3 $T check car_013.bin --def D --ref car_012.bin
```

- `explain --def D --family ID60 NAME` prints unit, step, range and which tables share an axis. `list --def D --family ID60 WORD` finds an item.
- Use titles for names. With a RomRaider file only the main items answer to a Siemens name, and one unknown name makes `apply` write nothing. Titles with "(new)" exist in Diolum's file only; with the ID41 XDF use the Siemens name of the subject page. `TITLE.x` and `TITLE.y` are the axes.
- `check` compares values inside the file. No contradiction is not an approval: it does not know the engine.
- Logs: the log script of this skill, or the formulas below.

## What to ask for first

| Ask | Why |
| --- | --- |
| Full 256 KB read from before any work, and the file that runs now | the way back, and what the log belongs to. A 24 KB partial shows neither program version, 2048 mode nor program patches |
| EEPROM copy, kept by the owner | a flash read does not contain it, see [flashing.md](flashing.md#partial-and-full-writes). Do not ask for its content |
| DME part number from the identify reply or the label | picks the family and the RAM addresses of the log |
| Engine, chassis, gearbox, market | gearbox decides which VANOS table and, in ID12, which limiter curve is read |
| Fault memory as the car arrived | substitute values and fault limits explain many "bad maps" |
| Learned trims and the learned knock grid, before and after | a pull does not show them |
| Injectors: part number, flow **and at which pressure**, dead time data; rail pressure and regulator hose | factor and dead time |
| Air mass sensor **and** housing diameter, its place in the intake | a curve belongs to one housing |
| Cams, compression, head, displacement, throttle body, intake manifold | load range, idle, cam rest position |
| Front sensors (one or two), rear sensors, catalyst, secondary air: fitted or not | variant byte and diagnosis |
| Wideband: make, scaling, place, own logger, stoichiometric value set in the gauge | the DME has no lambda signal for full load. A gauge in AFR: [lambda.md](lambda.md#a-gauge-that-shows-afr) |
| Dyno type, and whether it turns the speed sensor | ID12 switches VANOS and rev limit by road speed |
| Goal: fuel, longest full load time, rev range, class rules | mixture and spark margin |

## Identify the file and prove the fit

1. `info FILE --def D` gives the kind of file (partial, full, memory read), family, part number, all sums and whether the definition fits. The proof is on the bytes: axis counts and pointers, see [software.md](software.md#which-definition-fits-which-family).
2. Program and calibration must be one family. A mix does not run, see [flashing.md](flashing.md#byte-order-and-family-traps).
3. "Does not fit" ends the job until the right definition is found. Part 1432402 (family text 0941) has none: do not use ID42 addresses on it. [bin: 0941-alpina] An ID12 text with the "SS1" marker is MS41.3, community firmware these pages do not cover: [software.md](software.md#families).
4. A wrong sum in a file that ran: look for control byte 7 bit 4 (check of the calibration off) and byte 0x605C in the program (check of the program off), then ask which tool wrote the file. See [software.md](software.md#checksums).
5. Full file only: read the 2048 kg/h mode byte at the offset of **this** program version, see [load.md](load.md#the-2048-kgh-mode). In that mode a 1024 kg/h item shows half the kg/h.
6. Decode bytes 4 to 8: VANOS, gearbox, number of sensors, purge, diagnosis. See [software.md](software.md#control-bytes).

## Read the file before the first change

1. `check FILE --def D`, with `--ref` if any older read of this car exists.
2. `diff REFERENCE FILE --def D` against an image of the same family. We know one image per family (two for ID60), so a difference means "not like that car", not "edited". Two ID60 cars, 328i and 528i, already differ in 44 items and 2 axes. [bin: ID60-328i, ID60-528i]
3. List what engine, gearbox or market do not explain, and ask why.
4. Read these first, they decide the job:

| Question | Item | Page |
| --- | --- | --- |
| Injectors changed? | `ip_tib__n__maf` ("Fuel Injection - Base") against `ip_ti_cst__n__tco` ("Fuel Injection - Cranking") and `ip_ti_add_dly__vb` ("Fuel Injector - Dead Time / Latency"): same factor in the first two, own data in the third | [injectors.md](injectors.md) |
| Sensor changed? | last cell of `id_maf_tab__v_maf_1__v_maf_2` ("MAF"): 725 kg/h in the images, ID42 838 [bin: ID41-328i, ID59, ID60-328i, ID12-M3, ID42-alpina] | [load.md](load.md) |
| Load axis moved? | `ldpm_maf_1_3` ("X Axis - Load") ends at 700, ID42 750 [bin: ID41-328i, ID59, ID60-328i, ID12-M3, ID42-alpina] | [load.md](load.md) |
| Second spark map left behind? | `ip_igab__n__maf` ("Ignition Timing - Base") against `ip_igab_cat_var__n__maf` ("Ignition Timing - Base 2") | [ignition.md](ignition.md) |
| Knock control alive? | byte 5 bit 7, threshold factors, maximum retard | [knock.md](knock.md) |
| Faults silenced? | "Debounce Step" items at 0 where the image has a value | [dtc.md](dtc.md) |

5. Baseline log with the file as it is: idle warm, steady cruise, one full pull with wideband. No pull if injectors, sensor or boost were changed and the file was not: do stages 1 and 2 first. A stock engine that fails stage 1 or 3 on its own file has a leak, a tired sensor or a fuel pressure fault. Repair first.

## Order of work

The numbers in "Go on when" are ours [assumed: see top].

| Stage | Log | Go on when |
| --- | --- | --- |
| 0 Baseline | all of the above | file identified, every fault and every edit explained or on the open list |
| 1 Sensors, air mass curve | rpm, air mass, meter voltage, coolant, intake air, throttle, front sensors | channels proven; cold engine shows coolant and intake air within 3 C; no flat top in air mass |
| 2 Injectors, dead time | injection time, battery voltage, all trims, idle and 2500 rpm | total trim within 5 % at idle and at cruise, same sign, and it does not move with electrical load |
| 3 Base fuel | rpm, air mass, trims or wideband, throttle | error within 3 % in every cell used, both cam positions |
| 4 Enrichment, start | wideband, throttle, injection time; then a cold start | lambda within 0.02 of the target from the trigger angle to the limiter; duty under 85 %; cold start without help |
| 5 Spark, knock | ignition angle, load, intake air, coolant; learned knock grid; microphone | three equal pulls with the same angle; no new cells in the grid; angle explained by map and corrections |
| 6 VANOS | two full pulls in one gear, cam on and cam off | switch point at the torque crossing, no step in lambda over 3 % when it switches |
| 7 Idle | rpm, coolant, trims, ignition angle, lifts from 2000 and 4000 rpm | speed within 50 rpm of target, learned air within 2 %, clean return |
| 8 Limits | rpm to the limiter in each gear used | cut where the item says; stages 3 to 5 hold in the new range |
| 9 Delivery | 30 min drive, cold start next day | temporary items back, fault memory empty, trims within 5 % |

- The order follows which value feeds which. A later change of sensor, cam, manifold or turbo sends you back to stage 1.
- An engine that hunts too much to log gets a rough stage 7 first.
- Where the load ceiling is near, do the load axis in stage 1: a later stretch touches every fuel and spark cell.

## Stage details

**1 Sensors and air.** First prove the channels, because only part number 1429373 (ID59) was checked on a car: [log-channels.md](log-channels.md#test-a-channel-before-you-trust-it). For every other number calculate load from air mass and rpm:

    load [mg/stroke] = air mass [kg/h] x 5556 / rpm

Then the curve of the fitted sensor and housing, all 256 cells. Check it with logged pairs of meter voltage and air mass. If a logged load channel parts from the formula at steady speed above the angle in `c_thr_maf_add_min` ("Alpha-N Mode - Minimum TPS (new)"), the DME corrects load by throttle: settle that before mapping, see [load.md](load.md#alpha-n-mode-above-a-throttle-angle).

**2 Injectors.** Dead time and minimum time from data, one factor on every item in ms. Then read the pattern: error at idle that fades with load is dead time or a leak; the same percentage everywhere is factor or pressure. Correct the factor from the **original** file, not on top of a rounded one.

**3 Base fuel.** Hold the cam at rest for the first pass, then correct `ip_ti_ivvt__n__maf` ("Fuel Injection - Base - VANOS Correction") with the cam advanced. How to hold it, and the names of the VANOS tables: [vanos.md](vanos.md#changing-the-switch-points). Sort the error by meter voltage first: that part belongs in the air mass curve. Correct it, log again, then put what remains by rpm and load in `ip_tib__n__maf`. Use steady rows only: throttle and rpm quiet for 2 s, coolant above 80 C, no overrun, no limiter.

    new cell = old cell x (1 + total trim)                    closed loop
    new cell = old cell x measured lambda / lambda expected   wideband, open loop

**4 Enrichment.** Full load is detected by throttle **angle** and rpm, not by load: `id_pvs_fl__n` ("Detection - Open Loop Enrichment"). The logged throttle percent x 1.195 is that angle. ID41 and ID59 hold 119.5 deg from 1120 to 3100 rpm, so there is no full load enrichment there at all. [bin: ID41-328i, ID59] Target: `ip_ti_fl__n` ("Fuel Injection - Open Loop Enrichment") is an added factor, lambda = 256 / (256 + raw) where the base map alone gives lambda 1. Duty:

    duty [%] = (Injector PW + dead time) x rpm / 1200

The logged "Injector PW" has no dead time in it. Start and warm-up come after that: [fuel.md](fuel.md#cranking-and-after-start).

**5 Spark and knock.** Order on the page: [ignition.md](ignition.md#working-order). Before you judge an angle, rule out catalyst heating, heat correction and tip-in retard. The spark target can be calculated with and without the VANOS correction cell; which one is right with the cam at rest is open. On the one ID59 car logged, the channel "Knock Retard" (0xE98D) behaves as the ignition angle and "Ignition Advance" (0xE989) does not. [log: car-b1fixed.csv] So knock evidence is the learned grid from 0xD840, angle steps of 3 or 4.5 deg, and a microphone; a grid without new cells proves nothing: [knock.md](knock.md#what-a-log-shows). Write every spark change into "Ignition Timing - Base 2" too (ID41, ID42, ID60, ID43, ID85). A cell that knocked holds its retard for seconds, so look where the retard starts.

**6 VANOS switch points.** The cam is on or off, there is no angle to map. After moving a switch rpm the correction rows up to the new rpm are live: map them for fuel and spark, then repeat the full pull. On a pull through the switch point lambda must not step.

**7 Idle.** Fuel first, then target, voltage floor and valve pre-control as a set, then learning, then lifts, gains last: [idle.md](idle.md#tuning-order). Learning works with coolant between 81.75 and 110.25 C only (ID12 83.25 to 105.75); with the A/C on from 62.25 (ID12 90). [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

**8 Limits.** A raised limit opens rpm no log has shown. Repeat stages 3 to 5 after each step.

**9 Delivery.** Put back everything temporary: trim limits, VANOS held off, speed columns set equal for the dyno, catalyst heating 3 blocked, a test gearbox code. Diff the delivery file against the first read and explain each line.

Row rate decides what a log can prove. At 1 row/s a pull has 3 or 4 rows: good for steady work, useless for spark and fuel over rpm. See [logging.md](logging.md#sample-rate).

## Trims off or trims watched

| | Watched | Off |
| --- | --- | --- |
| Set | nothing | "Lambda Integrator - Minimum Limit", "Lambda Integrator - Maximum Limit", and the "Minimum Limit" and "Maximum Limit" of both "Adaptation Multiplicative" and "Adaptation Additive" to 0 |
| Before the log | reset the adaptations, note the learned values | reset the adaptations |
| Judge | total trim = controller + learned part. On 1429373 the published "long trim" already is that total: do not add the short trim, see [log-channels.md](log-channels.md#injection-time-and-trims) | wideband against lambda 1 |
| Good for | part load, sensor curve, injectors | full load, a car with a doubtful front sensor, large errors |
| Limit | full load runs on the learned part alone | the six values are temporary: restore them |

[xdf: c_lam_min, c_lam_max, c_ti_ad_fac_min, c_ti_ad_fac_max, c_ti_ad_add_min, c_ti_ad_add_max]

- That zero limits hold the controller at 0 follows from the items' purpose only [assumed: no log shows it / first log after the change must show both controllers at raw 32768]. More: [lambda.md](lambda.md).
- Do not switch lambda control off by the variant byte just to map: other tables run then, with 5 % less fuel at cruise.
- Titania front sensors: high voltage is lean. [train: 69]

## Where ID12 differs

An ID12 (1406464, M3 S52) file breaks habits from the other families: [bin: ID12-M3]

| Subject | ID12 | Page |
| --- | --- | --- |
| Rev limit | no `c_n_max`; four curves over road speed, manual and automatic, lower at 120 km/h for the manual car | [limits.md](limits.md#id12-curves-over-vehicle-speed) |
| VANOS at heavy throttle | table over rpm **and** road speed; with speed 0 on a dyno the 10 km/h column applies [assumed: first column held below its breakpoint] | [vanos.md](vanos.md#id12-speed-matters) |
| Speed axis | shared by limiter and VANOS tables | same |
| Base maps | own axes: load from 25 mg/stroke, rpm 450 to 6437 | [load.md](load.md#the-main-load-axis-and-what-shares-it) |
| Second spark map | none, and almost no "(No Lambda)" tables | [lambda.md](lambda.md#what-happens-without-lambda-control) |
| Full load trigger | 62.3 deg, side conditions practically off | [fuel.md](fuel.md#when-full-load-is-detected) |
| Multiplicative learning | from 1500 rpm; the working load limit is "Multiplicative Fuel Learning - Minimum Load (above Min. RPM) (new)" | [lambda.md](lambda.md#adaptation) |
| Spark rate limit | 0.20 deg per event against 0.6 to 0.8: spark follows a load step late | [ignition.md](ignition.md#rate-limits) |
| Overrun, intercept | no fuel cut below 2240 rpm warm | [limits.md](limits.md#overrun-fuel-cut) |
| Idle | own valve duties, weaker P, wider dead band, floor 700 rpm at any voltage | [idle.md](idle.md) |

## Hand over a change

Write the changes as the JSON file `apply` reads, with a `reason` in each entry. The format is in `ms41_bin.py --help`. Deliver:

1. **The cell list** (`apply` prints it): item, cell with its rpm and load, old, new, stored value, reason. The stored value is what the bytes can hold and may differ from the request.
2. **The new file** under a new name, never over the old one. For a calibration change deliver the 24 KB partial (`apply` with `--cal-only` from a full file). It leaves program, boot and identity alone.
3. **The proof**: `diff` old against new shows the intended items and no bytes outside all items; `info` on the new file shows every sum right.
4. **What to log next**, what confirms, what refutes, and the file to go back to.
5. **What was not checked.** For example: log channel addresses unverified for this part number; behaviour above the last axis point unknown; no wideband; automatic items left alone.

```
base  car_012.bin (ID60, 096001)     new  car_013.bin     go back to  car_012.bin
| item | cell | old | new | reason |
| Ignition Timing - Base   | 4100 rpm, 475 mg | 24.0 | 22.875 | knock grid cyl 3 and 5, log 031 |
| Ignition Timing - Base 2 | same             | 24.0 | 22.875 | second spark map, kept equal |
sums: calibration corrected, boot and program unchanged
not checked: automatic tables, load above 700 mg/stroke
```

These numbers are an example. `apply` never edits the program part. A program byte (2048 kg/h mode, sensor patch) is set with another editor; `apply` with `{"changes": []}` then corrects the program sum, and the car needs a **full** write. The script warns that the input sum was wrong, which is expected there.

## Job: injector change

Stages 2, 3, 4, 7. Page: [injectors.md](injectors.md#order-of-work).

1. Factor = old flow / new flow at the same pressure; convert with sqrt(p new / p old), sheets often rate at 3.0 bar. Duty for the goal first.
2. New data, not the factor: all 8 cells of "Fuel Injector - Dead Time / Latency", and `c_ti_min_iv` ("Fuel - Minimum Injection Time (new)"). Keep the voltage axis: dwell and idle valve use it too.
3. Factor on the **ms value** of every row marked "x factor" in the complete list, which gives the titles: [injectors.md](injectors.md#every-item-in-milliseconds-of-injection). It holds more than the base map: VANOS correction, cranking, overrun exit, single values and two ms axes. `"scale"` in `apply` works on the physical value, so the signed VANOS table comes out right.
4. Leave factors alone: full load, warm-up, after-start, throttle enrichment. Leave the additive trim limits too.
5. `check --ref` names a main table that missed the factor. It does not cover the small ms items: compare those in the `diff`. After a right rescale it still reports the moved ms axes (intended, do not resample) and base cells below the minimum time: ID12-M3 at factor 0.48 and 0.501 ms has 16, down to 0.427 ms, all at 25 mg/stroke. [bin: ID12-M3]

ID12 and ID42 hold other values in the small overrun items: read them, do not copy them from an ID60 example.

## Job: air mass sensor change

Stages 1, 3, 5. Page: [load.md](load.md#changing-the-sensor).

1. All 256 cells of "MAF" for sensor and housing. It must rise, and not pass 1023.98 kg/h in the normal mode.
2. Above that: 2048 kg/h mode. Program byte by program version, all cells halved in raw, full write. No image has it, so it is untested here.
3. `c_maf_max_diag` ("Maximum Mass Air Threshold for MAF Error") above the highest load; `c_maf_min_diag` ("Minimum Mass Air Threshold for MAF Error") only for a sensor that reads 0 on reverse flow.
4. ID60, ID12, ID85: the "MAF/TPS Plausibility - ..." window (the ID42 image has it wide open). ID41, ID43 and ID59 do not have it.
5. Leave the base fuel map alone. A right curve leaves load, trims and spark where they were. If the trims are off, sort them by meter voltage and correct the curve.
6. The substitute load `ip_maf_diag_1__n__pvs_av` ("AlphaN - TPS") does not come from the sensor. Change it only if the air path or the engine changed.

## Job: boost conversion

All stages, in the order of [forced-induction.md](forced-induction.md#order-of-work). Fill its [target sheet](forced-induction.md#target-sheet) before you edit.

Ceilings to test against the target, at every rpm:

| Ceiling | Value | Way out |
| --- | --- | --- |
| Base fuel and spark axis | 700 mg/stroke, ID42 750 | stretch "Fuel Injection - Base.x", resample all maps on it: 5, in ID59 and ID12 4 |
| Stock air mass curve | 725 kg/h, ID42 838 | other sensor |
| Air mass format | 1024 kg/h, for example 948 mg/stroke at 6000 rpm | 2048 mode |
| Sensor fault threshold | 1002 mg/stroke | raise to 1389 |
| Load format | 1389 mg/stroke | none in the stock program |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

- **What the DME returns above the last axis point is not proven.** Put the last point about 5 % above the highest load, and raise boost only while the load calculated from the last pull stays below it.
- Part throttle boost stays at lambda 1 until the throttle passes "Detection - Open Loop Enrichment". Lower the angle and the side conditions "Full Load Detection - Min. Vehicle Speed (new)" and "Full Load Detection - Min. ECT (new)", see [fuel.md](fuel.md#when-full-load-is-detected).
- Fault checks: "Maximum Mass Air Threshold for MAF Error" to 1389, and in ID60, ID12, ID85 the "MAF/TPS Plausibility - ..." window, which trips in early spool (wide open in the ID42 image): [forced-induction.md](forced-induction.md#items-to-change).
- Decide what catalyst protection adds (`ip_ti_cop__n__maf`, "COP - Fuel Enrichment - Nominal"), and test whether the DME corrects load above "Alpha-N Mode - Minimum TPS (new)".
- Knock axis `ldpm_maf_1_9` ("Knock Tables X Axis (Load)") ends at 501, in ID42 and ID12 at 550: stretch it, 18 tables follow. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- Retard in the new load columns, in the last column of the tip-in table "Ignition Retard - Fast Increasing TPS (new)", and in "Ignition Timing - Base - ECT/IAT Compensation - Nominal". Its "(No Lambda)" twin and "Ignition Timing - Base 2" follow in the other families, not in ID59 and ID12. In ID59 the twin is the same table: `apply` refuses both in one file.
- "Off" cells of "VANOS - Min. Load (Light Throttle) (MT)" and "VANOS - Min. Load (Light Throttle) (AT)" hold 1002 to 1302 mg/stroke. Set them to 1389, or boost switches the cam on. [bin: ID59, ID12-M3]
- MS41 has no boost control and no overboost cut in the definitions. Agree an external cut before the first pull.

## Job: higher rev limit

Stages 3 and 5 as a check, 8, then 3 to 5 for the new range. Page: [limits.md](limits.md#quick-answer-raise-the-rev-limit).

The complete list of limiter items with titles is there. In short: hard limit, immediate limit 64 to 96 rpm above it, speed fault limit, and from 7008 rpm the dashpot item. ID12 has no single limit but curves over road speed, a pair for manual and a pair for automatic: raise all five points, the last one is lower for the manual car.

- `check` finds a hard limit above the immediate one, not a fault limit left low, old last rows or the other gearbox's curves. Without an idle valve the IACV fault limit still stops at 6016.
- Duty at the new rpm first. Then the last rows of fuel, spark, both VANOS corrections, full load and heat correction, which end at 6500 rpm or below: [limits.md](limits.md#tables-that-end-below-a-raised-limit).
- One step is 32 rpm, the end 8160. The gearbox module, not the DME, picks the full load shift point of an automatic.

## Job: cams or displacement

Stages 7 (rough), 1, 6, 3, 4, 5, 7. Base calibration: the family that is in the DME, not a file "for that engine" from another family.

1. Load is measured air per stroke, so it needs no displacement constant. More displacement means higher load numbers: check the axis end as for boost.
2. A longer cam disturbs the sensor signal at low rpm. If air mass swings at steady idle, do not map the swing: use the mean, and steady cells above it.
3. Cam rest position against `c_cam_ini` ("VANOS - Cam Rest Position Default (new)"): 25.9 deg, ID12 12.4. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] An M3 head on another family needs it checked before code 212 is blamed on the solenoid: [vanos.md](vanos.md#cam-position-check-and-faults).
4. Find the switch rpm anew with two pulls: [vanos.md](vanos.md#changing-the-switch-points). Then base fuel, both corrections, spark.
5. Idle: air (`ip_isapwm__tco`, "IACV - ECT (M/T or A/T in Neutral)") and target ("Nominal Idle Speed") together, not base spark: [idle.md](idle.md#spark-and-fuel-at-idle).
6. Substitute load ("AlphaN - TPS" and its partners) for the new air path, else a dead sensor runs on the old engine's air.
7. Listen for valve noise inside the knock window before you touch thresholds: [knock.md](knock.md#detection-window).
8. Without VANOS: light throttle tables to 1389, heavy to 0, "CH - On/Off - VANOS" to 0; titles in [vanos.md](vanos.md#cam-position-check-and-faults).

## Job: lambda control or rear sensors absent

Page: [lambda.md](lambda.md#number-of-sensors-and-lambda-control-off).

| Family | One front sensor | No front sensors |
| --- | --- | --- |
| ID41, ID43 | byte 6 = 0x00 or 0x18 | byte 6 = 0x04 |
| ID59 | 0x00 or 0x0C | 0x04 |
| ID60, ID12 | 0x0C | 0x04 **and** the program patch, which its author calls experimental: program text 096000 or 091202 only, full write; or the six zero limits above |
| ID42, ID85 | 0x0C | the six zero limits. Rustle lists 0x04 for ID42, but with the ID41 codes, which do not fit the ID42 image |

[dio: */Byte 6 - O2 Feedback] [rr: ID42/Byte 6 - O2 Feedback, ID60/O2 Feedback Disable (Experimental), ID12/O2 Feedback Disable (Experimental)]

- Keep bit 0x20 (CAN monitoring) if it is set. Never carry a code from one family to another.
- With lambda control coded off the "(No Lambda)" tables run. Edit "Ignition Timing - Base 2" and its partners first (list: [lambda.md](lambda.md#what-happens-without-lambda-control)), and set "Fuel Injection - Enleanment (No Lambda) (new)" to 0 or count its 5 % in.
- Then map with a wideband from idle to the limiter. Nothing corrects altitude, fuel or a leak any more.
- Rear sensors absent: nothing to do in ID41, ID43, ID59. The others need two or three items at 0: [lambda.md](lambda.md#sensors-after-the-catalyst).
- A step at 0 silences the code, not the reaction: see [dtc.md](dtc.md#switching-a-code-off).

## Job: move a calibration between families

Two jobs. **To run the other software**, write program and calibration of that family as one full image, for hardware that takes it: [flashing.md](flashing.md#byte-order-and-family-traps). **To carry values over**, work by title and unit:

1. `diff SOURCE TARGET --def D --missing` with a RomRaider file that holds both families. It pairs items by name, compares physical units, and lists the names only one side has.
2. Expect real distance: ID60 against ID12 share 943 names, 566 with equal content, and 123 tables have other axis points. ID60 against ID41 share 673, with 10 such tables. [bin: ID41-328i, ID60-328i, ID12-M3]
3. For a table with other axis points interpolate the source at the target's points. Do not move the target's axes to fit: other tables hang on them.
4. Write with `apply` in physical values, by title. A source map goes into "Ignition Timing - Base" and, where the target has it, into "Ignition Timing - Base 2". Never copy bytes, offsets, raw counts of another definition, or control bytes 4 to 8.
5. Take values only for parts the target car has. Spark and fuel belong to the engine, ms items to the injectors, the curve to the sensor.
6. No partner exists for: `c_n_max` and "Base 2" in ID12, "Base 2" in ID59, the ID12 tables over road speed in any other family, the monitors of the later families in ID41, ID43 and ID59. Decide each one by hand and list it.
7. `check` the result, then start at stage 1.

## Changes that belong together

| Change | Always with |
| --- | --- |
| "Fuel Injection - Base.x" (load) or "Fuel Injection - Base.y" (rpm) | every table on it resampled; the rpm axis also carries full load enrichment and its trigger. `apply` lists the tables, it does not resample |
| base fuel by injector factor | all ms items, new dead time and minimum time |
| "Ignition Timing - Base" | "Ignition Timing - Base 2" where the family has it |
| `ip_iga_max_knk__n__maf` ("Max. Knock Retard (Lambda) (new)") | "Max. Knock Retard", same reason |
| "Knock Tables X Axis (Load)" | 18 knock tables, adaptation cleared |
| hard limit | immediate limit, speed fault limit, last rows |
| VANOS switch rpm | light, heavy and throttle split tables, correction rows |
| VANOS or limiter speed axis in ID12 | the other of the two |
| idle target | pre-control of the same state, voltage floor |
| any calibration change that moves fuel or spark | adaptations reset before the next log |

[dio: */Fuel Injection - Base, */Knock Tables X Axis (Load)]

## What a log shows

| Stage | Passing | Failing |
| --- | --- | --- |
| 1 | calculated load smooth over rpm | flat while rpm rises, meter near 5 V: curve or sensor at its end |
| 2 | trims small at idle and cruise | big at idle only: dead time or leak. Same everywhere: factor |
| 3 | trims swing around 0 | error follows meter voltage: curve. Two regulating banks differ: leak, sensor or injector, not a map. Judge each bank for itself; never compare with a dead or frozen bank |
| 4 | lambda on target, injection time rises with load | time flat while load rises: end of the axis. Lambda leaner with rpm under 85 % duty: pump or filter |
| 5 | same angle in three pulls | falls from pull to pull: heat correction. Drops by 3 or 4.5 deg and recovers slowly: knock |
| 6 | no lambda step at the switch rpm | step: a correction table was not mapped |
| 7 | rpm steady, lambda quiet | lambda swings with rpm: fuel. Spark swings, lambda quiet: controller |
| 8 | cut at the item's rpm | cut at 1216, 1504, 2496, 3488, 4000, 5248 or 6016: a fault limit, read the codes |

## Flaws to look for

- Fuel tuned before the sensor curve was proven, or a wrong curve hidden in the base map.
- A log judged with the channel addresses of another part number: load near 1 at idle, long trim near -43 %.
- Full load corrected while old learned trims still acted.
- Fuel corrected from samples in overrun, limiter, warm-up or a throttle movement.
- Temporary items delivered: six zero trim limits, VANOS held off, equal speed columns.
- Axis moved, cells not. `diff` reports it as "AXIS MOVED, CELLS NOT RESAMPLED".
- One of two spark maps, one of two gearbox tables or one of two ID12 curve pairs changed.
- A program patch delivered as a 24 KB partial: it does nothing.
- "Stock" claimed from our one image of the family.
- A proposal without the file to go back to, or without its list of what was not checked.
