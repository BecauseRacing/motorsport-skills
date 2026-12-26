# BMW MS41: rev limit, speed limit and fault limits

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Quick answer: raise the rev limit
- Rev limit items and addresses
- ID12: curves over vehicle speed
- How the cut works
- Limits that come from faults
- Tables that end below a raised limit
- Injector time at high rpm
- Speed limit
- Overrun fuel cut
- What a log shows
- Flaws to look for

All rpm limits are one byte, raw x 32, so 8160 rpm is the highest value and steps are 32 rpm. [dio: ID41/Engine Speed Limiter (Hard Limiter)] Values are from one image per family; the two ID60 images agree on every limit except `c_vs_fac` ("VSS Limiter - Time Base Divisor (new)"). ID43 and ID85: addresses from the definition only, no image, untested.

## Quick answer: raise the rev limit

This is the complete list of limiter items; the other pages link here.

| Family | Change | Why it is not enough to change one item |
|---|---|---|
| ID41, ID59, ID42, ID60 (ID43, ID85 untested) | `c_n_max` ("Engine Speed Limiter (Hard Limiter)"), `c_n_max_max` ("Engine Speed Limiter (Immediate)"), `c_n_max_vs_diag` ("Engine Speed Limiter (VSS Error)"); above 7000 also `c_n_min_dhp` ("Dashpot - Min. RPM (new)") | the second cuts at once; the third takes over when the speed signal has a fault |
| ID12 | "Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new)" and "Engine Speed Limiter (Immediate) vs Vehicle Speed - Manual (new)", or the same two for "Automatic", the values of all 5 points, not the speed axis; `c_n_max_vs_diag`. `c_n_min_dhp` is 0 here: leave it | there is no `c_n_max` in ID12; the value at 120 km/h is lower than the rest for the manual car |

1. Keep the immediate limit 64 to 96 rpm above the hard limit, as in the images.
2. Set the speed-sensor-fault limit to the new hard limit or just above it. It is easy to forget on a swap, a kart-type dash or a dyno without wheel speed.
3. Check the last axis points in the tables below and fill the last rows for the new rpm.
   `c_n_min_dhp` is 7008 rpm in every family but ID12 (0): from this speed fuel cut waits for the end of the dashpot. Above a limit of 7000 it becomes reachable; raise it with the limit. [xdf: c_n_min_dhp] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
   With an idle valve fault `ip_n_max_diag_1__pvs_av` still stops at 6016 rpm, see the fault table.
4. Check injector time at the new rpm, and valve springs, oil pump nut and damper for the engine in hand: the hard limit does not protect against a missed downshift. [train: 34]
5. On an automatic car the gearbox module picks the full-load shift rpm. A higher DME limit alone does not move it.
6. Correct the checksums, see [flashing.md](flashing.md).

## Rev limit items and addresses

Calibration addresses in the family's own image: see [software.md](software.md#file-order-and-offsets) for the offset in a 256 KB file.

| Item | ID41, ID43 | ID59 | ID42 | ID60 | ID85 |
|---|---|---|---|---|---|
| `c_n_max` ("Engine Speed Limiter (Hard Limiter)") | 0x01CA | 0x01B0 | 0x02B5 | 0x02D2 | 0x02D8 |
| `c_n_max_max` ("Engine Speed Limiter (Immediate)") | 0x01D3 | 0x01B9 | 0x02BE | 0x02DB | 0x02E1 |
| `c_n_max_vs_diag` ("Engine Speed Limiter (VSS Error)") | 0x01CE | 0x01B4 | 0x02B9 | 0x02D6 | 0x02DC |
| `c_n_max_hys` ("Engine Speed Limiter (Hysteresis B)") | 0x01D1 | 0x01B7 | 0x02BC | 0x02D9 | 0x02DF |
| `c_n_max_hys_max` ("Engine Speed Limiter (Hysteresis A)") | 0x01D2 | 0x01B8 | 0x02BD | 0x02DA | 0x02E0 |

[dio: ID41/Engine Speed Limiter*, ID43/Engine Speed Limiter*, ID59/Engine Speed Limiter*, ID42/Engine Speed Limiter*, ID60/Engine Speed Limiter*, ID85/Engine Speed Limiter*]

| Value, rpm | ID41-328i | ID59 | ID42-alpina | ID60 (both) | ID12-M3 |
|---|---|---|---|---|---|
| Hard | 6496 | 6496 | 7008 | 6496 | curves |
| Immediate | 6592 | 6592 | 7072 | 6592 | curves |
| Speed signal fault | 5248 | 6560 | 6560 | 5248 | 6816 |
| Hysteresis A / B | 320 / 32 | 320 / 32 | 320 / 32 | 320 / 32 | 160 / 32 |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- An ID41 or ID60 car that stops at about 5250 rpm: look for a speed signal fault (code 217 in Rustle's text, an ID12 title says 214) before fuel. 5248 is the value in the ID41-328i and both ID60 images. [rr: ID41/Engine Speed Limiter (VSS Error), ID12/DTC 214 - Vehicle Speed Sensor] [bin: ID41-328i, ID60-328i, ID60-528i]
- In the ID59 image the fault limit lies 64 rpm above the hard limit, in ID42 448 rpm below it, in ID12 at the immediate value of the manual car. In ID59 and ID12 it should not be felt. [assumed: the lowest active limit wins / pull the speed signal and log the cut]
- ID42 is the Alpina B3 3.2; 7008 is not a value for other MS41.1 cars.

## ID12: curves over vehicle speed

| Curve | Address | 10 | 40 | 90 | 110 | 120 km/h |
|---|---|---|---|---|---|---|
| "Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Manual (new)" | 0x1956 | 6720 | 6720 | 6720 | 6720 | 6496 |
| "Engine Speed Limiter (Immediate) vs Vehicle Speed - Manual (new)" | 0x194E | 6816 | 6816 | 6816 | 6816 | 6592 |
| "Engine Speed Limiter (Hard Limiter) vs Vehicle Speed - Automatic (new)" | 0x193E | 6496 | 6496 | 6496 | 6496 | 6496 |
| "Engine Speed Limiter (Immediate) vs Vehicle Speed - Automatic (new)" | 0x1946 | 6592 | 6592 | 6592 | 6592 | 6592 |
| Fault, hysteresis B, hysteresis A (single values) | 0x02B6, 0x02B9, 0x02BA | 6816, 32, 160 | | | | |

[bin: ID12-M3] [dio: ID12/Engine Speed Limiter (Hard Limiter) vs Vehicle Speed*, ID12/Engine Speed Limiter (Immediate) vs Vehicle Speed*]

- The falling end is real, not a reading error. In the file each of the four curves starts with a pointer to the same axis; that axis has the count byte 5 and the values 10, 40, 90, 110, 120, rising, and Diolum and Rustle both call it vehicle speed. The low cell is the last one of the manual curves. [bin: ID12-M3] [rr: ID12/Engine Speed Limiter (MT)]
- From 120 km/h up the manual M3 is limited to 6496 rpm. Between 110 and 120 km/h the limit steps or slopes; which one is not documented. A tune that raises only the first four points still cuts at 6496 in the higher gears.
- Rustle's file has the same four curves as "Engine Speed Limiter (MT)" and "(AT)", the immediate ones with "(High Load)" in the title. High load is a wrong label: they are the immediate limits. [rr: ID12/Engine Speed Limiter (MT) (High Load)] [assumed: they sit 96 rpm above the hard curve, as the immediate limit does in the other families / raise one curve only and log the cut]
- The single limiter bytes of ID41, ID42 and ID60 do not exist here. Their ID60 addresses hold other items in ID12: 0x02D2 is "Idle Control (P0505) - Max RPM below Target (new)" (100 rpm in the image) and 0x02DB is "CH 3 - Part Load Max. RPM (new)" (3200 rpm). A limiter written there by hand spoils both and limits nothing. [dio: ID60/Engine Speed Limiter (Hard Limiter), ID12/Idle Control (P0505) - Max RPM below Target (new), ID12/CH 3 - Part Load Max. RPM (new)] [bin: ID12-M3]
- In a log, `ms41_log.py limiter` lists where the fuel stops in each gear and compares it with these curves. The same rpm in two gears is a limiter; different rpm does not rule one out here, since 6720 and 6496 are both stock. [assumed: a mechanical fault does not repeat one rpm / fault codes]
- The speed axis is shared with the two VANOS heavy throttle tables. Do not move it, see [vanos.md](vanos.md).
- The training text gives 6500 rpm and "7600 rpm M3", for an engine it calls S50B32. [train: 2, 34] The ID12-M3 image has 6720 at most, and its fuel and spark rpm axis ends at 6437, heat correction at 6496. A 7600 limit does not fit this calibration. Quote the image. [bin: ID12-M3]
- "Max. RPM Record - Threshold (new)" 7200 only stores an over-rev. It is not a limiter. [bin: ID12-M3]
- The "Hard Use Monitor" items of ID12 (from 3488 rpm) are not limiters either. [dio: ID12/Hard Use Monitor*]

## How the cut works

- The cut is by fuel, cylinder by cylinder. [train: 34] No spark limiter is in the published definitions. "Ignition Cut" and "Launch" exist only as patches of the BimmerStein tool, see [software.md](software.md). [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]
- Above the hard limit the DME raises the number of cut cylinders in steps. `id_n_max_cycnr__vs` ("Engine Speed Limiter (Resume Delay)") is 13, 19, 23, 26, 26 at 38, 90, 142, 196, 234 km/h, the same in all images. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
  - XDF: number of cycles until the cut goes up by one cylinder. Rustle: delay before fuel returns. [xdf: id_n_max_cycnr__vs] [rr: ID41/Engine Speed Limiter (Resume Delay)]
  - The XDF text fits a staged cut and values that grow with speed (softer in high gears). [assumed: XDF reading / log injector time and rpm at the limit with the first value halved]
- Above the immediate limit: Rustle says immediate fuel cut; the BimmerStein manual says the hard path speeds up the staged cut and does not cut all at once. [rr: ID41/Engine Speed Limiter (Immediate)] [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md] Either way, do not set it equal to the hard limit.
- Return of fuel: `c_n_max_hys` (B, 32 rpm) below the limit the injectors start to come back one after another; `c_n_max_hys_max` (A, 320 rpm, ID12 160) below it all are on. Both are subtracted from the limit, so with 6496 return starts below 6464 and is complete below 6176 at the latest. [xdf: c_n_max_hys, c_n_max_hys_max] [repo: CAATZ/BimmerStein-ECU-Tool/manual/USER_MANUAL.md]
- A smaller hysteresis gives a harsher limiter. [rr: ID41/Engine Speed Limiter (Hysteresis A), ID41/Engine Speed Limiter (Hysteresis B)] With a staged fuel cut under boost some cylinders burn with neighbours cut: the lambda sensor reads lean during the cut although the firing cylinders are not. Do not add fuel from samples in the limiter.
- "Rev Limiter - Catalyst Protection Fuel Factor (new)" (`c_ti_cor_cop`) is 0.15 in all images. The XDF describes it as an injection time correction for catalyst protection during the fuel shut-off of the vehicle speed limitation, so Diolum's "Rev Limiter" in the title is doubtful. [xdf: c_ti_cor_cop] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

## Limits that come from faults

| Item | Rpm, all images | When |
|---|---|---|
| `c_n_max_vs_diag` | see above | speed signal fault |
| `ip_n_max_diag_1__pvs_av` ("Engine Speed Limiter - IACV Fault (vs TPS) (new)") | 1504 / 3488 / 6016 at 1.4 / 5.2 / 30 degrees throttle | idle valve fault |
| `c_n_max_diag_2` ("Engine Speed Limiter - TPS & MAF Fault (new)") | 2496 | throttle and air mass fault together |
| `c_n_max_diag_thr_isa` ("Engine Speed Limiter - TPS Fault (new)") | 1216 | throttle / idle valve plausibility |
| `c_n_max_als` ("Engine State - Running RPM Threshold (Anti-Theft) (new)") | 4000 | XDF: anti-theft system active |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] [xdf: ip_n_max_diag_1__pvs_av, c_n_max_diag_2, c_n_max_diag_thr_isa, c_n_max_als]

- An engine that will not pass 1200, 1500, 2500, 3500, 4000 or 5250 rpm: read the codes and match the number here before touching fuel or spark.
- `ip_n_max_diag_1__pvs_av` is read in two ways. The XDF ties it to an idle valve fault with a good throttle sensor. Rustle calls the same bytes the lowest rpm of a throttle / air mass plausibility check, one that a turbo engine can trip. [xdf: ip_n_max_diag_1__pvs_av] [rr: ID41/MAF Plausibility Check - Low RPM Threshold] For a boosted car raise it only after the code has shown which check fired; the load side is on [load.md](load.md).
- At 30 degrees throttle and more it still allows only 6016 rpm. After a rev limit change raise the last point too if the car has no idle valve. [assumed: a removed valve sets the fault / codes 27 and 53 after a run]

## Tables that end below a raised limit

What the DME reads above the last point is not proven. This page assumes that the last row is held [assumed: usual end-of-axis behaviour / log spark past the last row]. Tables that act only at part load, idle or lift-off (purge 5984, fast-lift retard 5800 to 5900) are left out. Last rpm point per image: [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

| Table | ID41, ID59, ID60 | ID42 | ID12 |
|---|---|---|---|
| Base fuel, base spark, their VANOS maps, full-load enrichment | 6500 | 6500 | 6437 |
| Heat correction `ip_iga_maf_n__n__maf` ("Ignition Timing - Base - ECT/IAT Compensation - Nominal") | 6496 | 6496 | 6496 |
| Injection timing `ip_soi__n__ti` ("Injection Timing - Angle (vs RPM/Injection Time) (new)") with its VANOS map, dwell current `ip_cur_igc_sp__n__maf` ("Ignition Dwell - Target Ignition Current (vs RPM/Load) (new)") | 6400 | 6400 | 6400 |
| Fuel table without lambda control `ip_ti_cat_var__n__maf` ("Fuel Injection - Enleanment (No Lambda) (new)") | 6496 | 6496 | 6496 |
| Lambda controller P and I `ip_lam_pos_p__n__maf` ("STFT - Pos P (new)") and its three partners | 6000 | 6000 | 6000 |
| Substitute load and air mass check `ip_maf_diag_1__n__pvs_av` ("AlphaN - TPS") and partners | 6208 | 6208 | 6496 |
| Coil feedback `id_t_igcfb_min__n__maf` ("Ignition Feedback Diagnosis - Min. Spark Duration (vs RPM/Load) (new)") | 6496, ID60 5888 | 6496 | 6496 |
| Anti-jerk `ip_iga_aj__n__maf` ("Ignition Timing - Anti-Jerk (new)") | 6208 | 6208 | 6208 |
| Traction control retard `ip_iga_tcs__n__maf` ("Ignition Retard - ASC") | 5504 | 5504 | 5792 |
| Torque reduction `ip_iga_tqr__n__maf` ("Torque Model - Latest Ignition Angle (vs RPM/Load) (new)"), `ip_tqr_max__n__maf` ("Torque Model - Max. Reduction Factor (vs RPM/Load) (new)") | 6400 | 6400 | 6400 |
| Knock windows, thresholds | 6240 | 6240 | 6240 |
| Maximum knock retard, minimum knock load | 6016 | 6016 | 6016 |
| Catalyst protection `ip_ti_cop__n__maf` ("COP - Fuel Enrichment - Nominal"), `ip_maf_min_cop__n__iga_dif` ("COP - Minimum Load") | 6016 | 6592 | 6400 |
| VANOS switch tables | 4128 | 4416, heavy 5120 | 5216, heavy 5152 |

- For 7000 rpm the base maps need a new last row. The rpm axis is shared by fuel, spark, both VANOS maps and full-load enrichment; stretch the last two points (for example 5900 to 6200, 6500 to 7000) and re-interpolate every table on it. See [ignition.md](ignition.md) and [fuel.md](fuel.md).
- Or leave the axis and make the last row right for the whole range above it. That is enough while volumetric efficiency falls slowly.
- Knock detection keeps the 6240 row. Its window is in crank degrees, so it still fits; the noise is higher, so watch the thresholds.
- Misfire detection has its own rpm axes: thresholds to 6240 (ID42, ID60) and 6496 (ID12), minimum load to 6240 (ID42) and 6496 (ID60, ID12), weights to 6016. ID41 and ID59 have no such tables in the definitions. In ID42-alpina "Misfire - Detection Min RPM (new)" is 8160, so the monitor never runs there. [bin: ID42-alpina, ID60-328i, ID12-M3] More in [dtc.md](dtc.md).

## Injector time at high rpm

One engine cycle is 120000 / rpm in milliseconds: 18.5 ms at 6500, 17.1 at 7000, 16.0 at 7500. The wiki advises no more than about 90 % of it, with full-load enrichment counted in. [wiki: Siemens MS41#Injector Duty Cycle]

- Raising the limit from 6500 to 7000 takes 7 % of the available time. Check the pulse in the last row against 15.4 ms (90 % at 7000 rpm) before you raise it. See [injectors.md](injectors.md).

## Speed limit

| Item | ID41 | ID59 | ID42 | ID60 | ID12 |
|---|---|---|---|---|---|
| `c_vs_max` ("Vehicle Speed Limit"), km/h | 255 | 255 | 254 | 210 | 223 |
| Address (ID43 0x0274, ID85 0x03C4) | 0x0272 | 0x024E | 0x039A | 0x03BB | 0x0395 |
| `c_vs_max_hys` ("Vehicle Speed Limiter - Hysteresis (new)"), km/h | 3 | 3 | 3 | 3 | 0 |
| `c_vs_max_cycnr` ("Vehicle Speed Limiter - Timer (new)"), s between two cylinders | 2 | 2 | 2 | 2 | 0 |
| `c_ti_cor_vs_max` ("Vehicle Speed Limiter - Fuel Factor (new)") | 0.15 | 0.15 | 0.18 | 0.15 | 0.22 |
| `c_vs_fac`, pulses per km | 6089 | 6089 | 6438 | 6089, 528i 5858 | 6185 |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] [dio: ID43/Vehicle Speed Limit, ID85/Vehicle Speed Limit]

- 255 switches the limit off. [rr: ID41/Vehicle Speed Limit] Use 255, not 254.
- It cuts injectors one by one, like the rev limiter, at any rpm. [train: 34] On track it feels like a misfire at a fixed road speed.
- `c_vs_fac` scales the speed signal. [xdf: c_vs_fac] Correct it for another speed source or tyre: new value = old value x DME speed / true speed. In ID12 it moves the rev limit and VANOS speed points as well.
- `c_var_vs_max_act` ("Vehicle Speed Limiter - Mode (new)") is 0 in all images although the limits differ. Do not use it as the off switch; the meaning of its states is not documented. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

## Overrun fuel cut

With the throttle closed fuel stops above resume rpm plus hysteresis and returns at the resume rpm. [rr: ID41/Fuel Restore - RPM, ID41/Fuel Cut - RPM Hysteresis (Maximum)]

| Item | ID41, ID59, ID60 | ID42 | ID12 |
|---|---|---|---|
| Resume `ip_n_min_puc__tco` ("Fuel Restore - RPM") at -30 / 30 / 90 C | 1600 / 1056 / 1024 | 1600 / 1056 / 928 | 1600 / 1056 / 1024 |
| With A/C `ip_n_min_accin_puc__tco` ("Fuel Restore - RPM (AC on)"), 90 C | 1056 | 960 | 1056 |
| Hysteresis first `c_n_hys_max_puc` ("Fuel Cut - RPM Hysteresis (Maximum)") | 928 | 928 | 928 |
| Hysteresis later `c_n_hys_min_puc` ("Fuel Cut - RPM Hysteresis (Minimum)") | 224 | 224 | 160 |
| Delay between them `c_cycnr_hys_puc` ("Fuel Cut - Hysteresis Delay Counter"), count | 1080 | 1080 | 240 |
| Started below this coolant `c_tco_min_puc_st` ("Fuel Cut - Hysteresis - ECT Threshold") | 60.75 C | 60.75 C | 120 C |
| then hysteresis `c_n_hys_puc_st` ("Fuel Cut - RPM Hysteresis (below ECT Threshold)") | 5600 | 2016 | 1536 |
| for `c_cycnr_hys_puc_st` ("Fuel Cut - Hysteresis Delay Counter (below ECT Threshold)"), count | 9000 (ID60 5500) | 9000 | 9000 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- Warm: cut starts near 1024 + 928 = 1952 rpm, and near 1248 rpm once the counter has run out. The counter is loaded at each cut and runs down while fuel is on. [rr: ID41/Fuel Cut - Hysteresis Delay Counter]
- Rpm must also be above `c_n_max_stall` ("Intercept - RPM"): 1248, in ID12 2240. So a warm ID12 does not cut below 2240 rpm. [rr: ID41/Fuel Cut - RPM Hysteresis (Maximum)] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- After a cold start ID41, ID59 and ID60 hardly cut at all: 1024 + 5600 is above the rev limit. A lean or rich reading on overrun in the first minutes is normal.
- In ID12 the coolant limit of 120 C means every start uses the "cold" values first: cut from about 2560 rpm.
- The XDF and Diolum count the delay in segments of 120 degrees; Rustle says it counts every engine revolution. At 2000 rpm 1080 counts are 11 or 32 seconds. [xdf: c_cycnr_hys_puc] [dio: ID41/Fuel Cut - Hysteresis Delay Counter] [rr: ID41/Fuel Cut - Hysteresis Delay Counter] Take segments [assumed: the unit in two definitions, which may share ancestry / time the cut on a long descent].
- To switch the cut off raise `ip_n_min_puc__tco` and its A/C twin above the rev limit. [rr: ID41/Fuel Restore - RPM] Spark on overrun is then still retarded by the tables in [ignition.md](ignition.md): with fuel on, that is exhaust heat and noise.
- Stalling when coasting down: raise the resume rpm by 100 to 200 before you raise idle. See [idle.md](idle.md).
- With `c_n_min_puc_diag` ("Fuel Cut - Min. RPM (Diagnosis) (new)") the cut works from 2016 rpm in limp home. [xdf: c_n_min_puc_diag] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## What a log shows

- Rev limit: rpm saws within about 50 rpm of the hard limit, injector time drops to 0 or stays with single cylinders out, spark stays. A flat rpm with normal injector time is a slipping clutch or a gearbox.
- Speed limit: the same picture at a constant road speed and any rpm.
- Fault limit: the same picture at one of the numbers in the fault table, with a stored code.
- ID12 manual above 120 km/h: cut at 6496 with the lower gears at 6720 is the curve of the ID12-M3 image.

## Flaws to look for

- Only the hard limit raised: the immediate limit now lies below it.
- ID12: last point left at 6496 / 6592, or only the automatic curves edited on a manual car.
- ID12: a tune sheet that names `c_n_max` at an address from another family. That byte is something else in ID12.
- Speed-fault limit left at 5248 on a car without a speed signal.
- `c_n_min_dhp` still 7008 with a limit above it.
- A limit above 8160 rpm asked for: the byte cannot hold it.
- Last rows of fuel, spark and heat correction still the 6500 rpm values with a 7200 limit.
- Lambda samples from the limiter or overrun used for fuel corrections.
- `c_vs_max` 210 blamed on power at top speed in an ID60 car.
- Checksums not corrected after the change.
