# BMW MS41: ignition timing

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and scaling
- Which spark map is used when
- Base maps in the images
- VANOS correction
- Heat correction (coolant and intake air)
- Idle, cranking and after start
- Catalyst heating retard
- Overrun, traction control and torque reduction
- Rate limits
- Tip-in retard
- Per-cylinder trim and firing order
- Dwell, multi-spark and coil feedback
- What a log shows
- Working order
- Flaws to look for

Item names are the Siemens names of the 1429861 (ID41) XDF. The other families carry the same items under the same Diolum title at other addresses. Values below are from one image per family; for ID60 the ID60-328i and ID60-528i images agree on every item here except the after-start limit. ID43 and ID85 have the items in the definition, but no image was available, so their addresses and values are untested.

## Units and scaling

| Item kind | Storage | Degrees |
|---|---|---|
| Base, idle, cranking maps, intercept | u8 | raw x 0.375 - 23.625, range -23.6 to +72.0 BTDC |
| Corrections and retards | u8 | (raw - 128) x 0.375, range -48 to +47.6 |
| Rate limits | u16 | raw x 3 / 2048 per 120 degrees crank |

- One raw step is 0.375 degrees, so 1.0 degree is not representable: use 1.125 or 0.75. [dio: ID41/Ignition Timing - Base, ID41/Ignition Timing - Base - VANOS Correction]
- Base maps are degrees before TDC; negative is after TDC. Corrections add, negative is retard. [rr: ID41/Ignition Timing - Base]
- No "maximum advance" item turned up in the published definitions of any family. The only hard ceiling found is the storage format (72 degrees). The effective limits are the base maps themselves and knock control, see [knock.md](knock.md).

## Which spark map is used when

| State | Map | Families |
|---|---|---|
| Idle | `ip_igab_is__n__maf` ("Ignition Timing - Idle - Base"), 4x4 | all |
| Part and full load | `ip_igab__n__maf` ("Ignition Timing - Base"), 16x12 | all |
| Part and full load, variant without lambda control | `ip_igab_cat_var__n__maf` ("Ignition Timing - Base 2"), 16x12 | ID41, ID42, ID60, ID43, ID85; not in ID59 and ID12 |
| VANOS advanced | `ip_iga_ivvt__n__maf` ("Ignition Timing - Base - VANOS Correction"), 16x12, degrees added to the base; when exactly is open, see below | all |
| Cranking | `ip_iga_st__n` ("Ignition Timing - Cranking") + `ip_iga_tco_st__tco` ("Ignition Timing - Cranking - ECT Correction (new)") | all |

- Idle, part/full load and the variant without lambda control are named this way by the wiki. The load axis is the filtered load of the ignition system, `maf_iga`, not the raw load. [wiki: Siemens MS41#Ignition Timing Maps]
- There is no separate full-load spark map. The top load columns of the base map are full load.
- "Without lambda control" is the set with cat_var in the name (KATV in the German names). Rustle describes "Base 2" as the map the DME changes to when it sees sensor-heater or catalyst trouble, with question marks of their own. [xdf: ip_igab_cat_var__n__maf] [rr: ID41/Ignition Timing - Base 2] What selects the variant is on [lambda.md](lambda.md).
- In the ID41-328i, ID42-alpina and both ID60 images "Base 2" is a byte-for-byte copy of the base map, on the same two axes. Write every spark change into both, or the car runs the old timing as soon as the variant is active. [bin: ID41-328i, ID42-alpina, ID60-328i, ID60-528i]
- Not every "No Lambda" twin is a copy. The catalyst heating map `ip_iga_ch_cat_var__n__maf` ("CH - Ignition Timing (Part Load) (No Lambda) (new)") differs from its partner in all three families, the knock limit differs in ID42 ([knock.md](knock.md)), the heat table in ID42 by one cell. Compare before you copy one over the other. [bin: ID41-328i, ID42-alpina, ID60-328i, ID60-528i]
- The contradiction about the base map:
  - The XDF describes `ip_igab__n__maf` and `ip_igab_is__n__maf` as the target angle "when there is an active vanos error". Read alone, that says a healthy engine uses something else. [xdf: ip_igab__n__maf, ip_igab_is__n__maf]
  - The wiki calls the same map the target for part and full load, with no condition. [wiki: Siemens MS41#Ignition Timing Maps]
  - The images show no second complete spark map for a healthy engine. The VANOS map holds only signed corrections on the same axes, so the base map must be part of the sum in every state. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
  - Working model: spark = base map, plus the correction while VANOS is active. [xdf: ip_iga_ivvt__n__maf] [rr: ID41/Ignition Timing - Base - VANOS Correction] [assumed: active means the cam is commanded advanced / the test below]
  - One log speaks against that reading. At warm idle the ID59 car shows a constant 17.25 degrees at 0xE98D, at 63-66 C and again at 84-90 C coolant. That is exactly 15 (idle map) + 2.25 (VANOS map, every cell up to 175 mg), although the load table keeps VANOS off below 992 rpm. [log: car-b1fixed.csv, car-ram-dump.jsonl] [repo: jjshoots/e36cli/car/research/1429373-probe.md] [bin: ID59] Then the correction would also be added with the cam at rest, and only a VANOS fault would leave the base map alone, as the XDF says. The idle controller or a chance match can give the same number, so this is not proof either.
  - No published log shows spark on the base map: the rev test file has no ignition channel. [log: car-revtest.csv]
  - Test: write 0 instead of 2.25 into the correction cells around 640-920 rpm and 50-175 mg, log warm idle. Spark 2.25 lower means the correction is added with the cam at rest. Until then calculate a target both ways; the two differ by the correction cell.
- Rustle labels the VANOS map a "multiplier" of the measured cam angle and scales it with 0.392. The XDF and Diolum give degrees with 0.375. With 0.375 the common value is exactly 2.25 degrees; use degrees. [rr: ID41/Ignition Timing - Base - VANOS Correction] [xdf: ip_iga_ivvt__n__maf]

## Base maps in the images

Axes `ldpm_maf_1_3` ("X Axis - Load") (load, mg/stroke) and `ldpm_n_2_3` ("Y Axis - Engine Speed") (rpm) are shared with the injection base map, the VANOS fuel map and "Base 2"; the rpm axis also feeds the full-load enrichment and its throttle threshold. Moving a breakpoint moves fuel and spark together, so all tables on the axis need re-interpolation. [xdf: ldpm_maf_1_3, ldpm_n_2_3] See [fuel.md](fuel.md).

| Image | Load axis end | Rpm axis | Lowest / highest cell | 3100 rpm, 325 mg | Top rpm row, 475 mg |
|---|---|---|---|---|---|
| ID41-328i | 700 | 640-6500 | -0.75 / 36.4 | 27.75 | 24.4 |
| ID59 | 700 | 640-6500 | -0.75 / 36.4 | 22.5 | 24.4 |
| ID42-alpina | 750 | 640-6500 | 0.4 / 36.4 | 31.9 | 28.9 |
| ID60-328i, ID60-528i | 700 | 640-6500 | -1.9 / 36.4 | 27.75 | 18.75 |
| ID12-M3 | 700 | 450-6437 | -5.25 / 44.25 | 22.5 | 30.75 |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- ID59 has less timing than ID41 up to 3600 rpm from 175 mg up, by up to about 8 degrees, and the same values from 4100 rpm. A base map from one MS41.0 image is not a neutral start for the other. [bin: ID41-328i, ID59]
- ID60 equals ID41 at light load but has less at high load: at 5000 rpm / 525 mg it has 18.4 against 23.6. [bin: ID41-328i, ID60-328i]
- ID12 has up to 44.25 degrees at 75-125 mg above 4100 rpm, and 25.5 at 625-700 mg in the top row. Its column at 25 mg drops to about 24.4 in the same rows. [bin: ID12-M3]
- At 3600 rpm / 700 mg the ID41, ID59 and ID60 images hold a single low cell of 9.75, while 625 mg next to it holds 21 to 22.9 and 3100 rpm above it 15.75 to 19.9. The 4100 rpm cell is also low (12.4 to 13.5). A boosted engine that reaches 700 mg runs through this hole. Whether it is deliberate is not documented; decide it, do not smooth over it unseen. [bin: ID41-328i, ID59, ID60-328i]
- The ID42 map is less smooth than the others: 31.5 at 3600 rpm / 475 mg between 27.4 and 25.1, 12.75 at 1660 rpm / 650 mg between 18 and 17.6. Do not copy cells from it as a reference shape. [bin: ID42-alpina]
- Load above the last column is assumed to use the last column, not proven. Then the spark no longer falls with load above 700 mg/stroke (ID42 750): re-axis or enter the retard for the highest expected load in the last column, see [forced-induction.md](forced-induction.md). [assumed: usual end-of-axis behaviour / log load and spark past 700 mg]

## VANOS correction

- ID41, ID59 and ID60 hold the same table: +2.25 flat up to 175 mg, up to +3.75 at 250 mg, down to -4.9 at low rpm and high load, and +0.4 to +3 everywhere from 3100 rpm. [bin: ID41-328i, ID59, ID60-328i]
- ID42 swings from -4.9 to +17.6; the highest cell is at 920 rpm / 250 mg. ID12 runs from -6 to +10.1 and is zero up to 125 mg from 4100 rpm. [bin: ID42-alpina, ID12-M3]
- Rows above the VANOS switch-off rpm do nothing in ID41, ID59 and ID60 if the correction follows the cam command [assumed: see the open question above / the idle test there]. They hold real values, not zeros, so do not assume they are dead. If you raise the switch-off rpm in [vanos.md](vanos.md), these rows become live and need real values.
- Tune in this order: the base map with VANOS held off, then the correction with VANOS on. For the first step log the real spark: if the correction is still in it, set the correction to 0 for that session. Changing the base also moves the VANOS-on timing by the same amount.

## Heat correction (coolant and intake air)

Retard = `ip_iga_maf_n__n__maf` ("Ignition Timing - Base - ECT/IAT Compensation - Nominal", 8x6) x `ip_fac_tia_tco__tco__tia` ("Ignition Timing - Base - ECT/IAT Compensation - Multiplicative", 6x6). It applies outside idle. [xdf: ip_iga_maf_n__n__maf, ip_fac_tia_tco__tco__tia]

Weight in the ID41, ID59, ID42 and ID60 images: [bin: ID41-328i, ID59, ID42-alpina, ID60-328i]

| Coolant | IAT 20 C | 30 C | 40 C | 50 C | 60 C | 80 C |
|---|---|---|---|---|---|---|
| 50 C | 0 | 0 | 0.10 | 0.20 | 0.25 | 0.30 |
| 95 C | 0 | 0 | 0.15 | 0.35 | 0.50 | 0.67 |
| 105 C | 0 | 0.10 | 0.25 | 0.46 | 0.62 | 0.75 |
| 115 C | 0.15 | 0.30 | 0.50 | 0.60 | 0.75 | 0.91 |

- ID12 holds zero up to 40 C intake air at 97 C coolant, then 0.30 at 50 C, 0.50 at 60 C, 0.67 at 80 C. Its rows from 105 C are the same as above. [bin: ID12-M3]
- Strongest nominal retard: -12.4 (ID41, ID42), -10.1 (ID59), -10.9 (ID60), -10.5 (ID12), all at low rpm and high load. The load axis ends at 523 mg. [bin: ID41-328i, ID42-alpina, ID59, ID60-328i, ID12-M3]
- High rpm gets little protection: ID41 has -1.1 to -1.9 at 5408 rpm from 376 mg; ID60 has zero in the 6496 rpm row; ID12 keeps -6 to -9 from 250 mg and 3904 rpm, still -6 to -7.5 at 6496 rpm. For boost or track heat, fill these rows; the shape of the weight table is already usable. [bin: ID41-328i, ID60-328i, ID12-M3]
- Below 180 mg the correction is zero in all images. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- The variant without lambda control has its own nominal table, `ip_iga_maf_n_cat_var__n__maf` ("Ignition Timing - Base - ECT/IAT Compensation - Nominal (No Lambda) (new)"), in ID41, ID42 and ID60. Edit both. In ID59 both titles point at one table (0x0F12): name only one of them in a changes file, `apply` refuses the second. ID12 has only the normal title. [dio: ID41/Ignition Timing - Base - ECT/IAT Compensation*, ID59/Ignition Timing - Base - ECT/IAT Compensation*, ID12/Ignition Timing - Base - ECT/IAT Compensation*]
- An intake air sensor that reads hot (heat soak, wrong sensor curve) removes timing here first. Check [sensors.md](sensors.md) before you add base timing.

## Idle, cranking and after start

- `ip_igab_is__n__maf`: 15 degrees in the 640 and 920 rpm rows from 80 to 160 mg, 19.9 falling to 7.5 at 480 rpm, 7.5 rising to 15 at 1200 rpm. ID12 has a last load column at 340 mg, with -5.25 at 480 rpm. Up to 80 mg slower means more timing, which works against stalling. From 160 mg it is the other way round: a loaded engine that drops to 480 rpm loses timing. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- `ip_iga_tco_is__tco` ("Ignition Timing - Idle - ECT Compensation") adds 6.4 at -30 C, 1.5 at 30 C, 0.75 at 60 C, 0 at 90 C (ID12: 7.5 at -30 C, 6 at 10 C). [bin: ID41-328i, ID12-M3]
- The idle controller adds and removes spark on top; the tables are on [idle.md](idle.md).
- Cranking: `ip_iga_st__n` 0 / 2.6 / 17.6 at 80 / 320 / 920 rpm (ID42 24.4 at 920; ID12 -2.6 / 0 / 14.25), plus +6 at -30 C to -4.9 at 90 C (ID12 +2.6 to -2.25). [bin: ID41-328i, ID42-alpina, ID12-M3]
- The training text agrees: cold cranking is at TDC to slightly retarded, a warm engine slightly advanced, a hot one is held back to unload the starter. [train: 54]

## Catalyst heating retard

After a cold start the `_ch` maps retard spark to heat the catalyst. [wiki: Siemens MS41#Catalyst Heating] The retard at a cell is the map value times a weight over coolant and time after start.

| Item | What it does | Images |
|---|---|---|
| `id_t_iga_ch__tco_st` ("CH - Duration - Ignition Retard") | duration by start coolant | ID41, ID59: 0 at -10 C, 120 s at 5 C, 220 s at 17-33 C, 60 s from 60 C; ID42, ID60, ID12: 300 s at -10 C, 240 s at 17-33 C, 60 s at 52-60 C, but 200-240 s again from 80 C (ID12 90 C) |
| `ip_iga_ch__n__maf` ("CH - Ignition Timing (Part Load) (new)") | part load retard | to -24 (ID41, ID60), -21.75 (ID59), -19.1 (ID12), -16.9 (ID42); zero at 4096 rpm |
| `ip_iga_ch_is__n` ("CH - Ignition Timing (Idle) (new)") | idle retard | to -20.25; ID12 -10.1 |
| `ip_iga_ch_2__n__pvs_av` ("CH 2 - Ignition Timing (vs RPM/TPS) (new)") | second function, by throttle | to -18; ID12 -7.1 |
| `ip_iga_tco_ch_is__tco__t_ast` ("CH - Ignition Weight (Idle) (ECT vs Time) (new)"), `ip_iga_tco_ch_mt__tco__t_ast` ("CH - Ignition Weight (Part Load) (MT) (new)"), `ip_iga_tco_ch_at__tco__t_ast` ("CH - Ignition Weight (Part Load) (AT) (new)") | weights: idle, manual, automatic | idle: up to 0.5 (ID41, ID59, ID42), 0.6 (ID60), 1.0 (ID12); manual: 0.70 (ID41, ID59, ID60), 0.99 (ID42, ID12); automatic: 0.99, ID60 0.78 |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

- To stop the retard without touching shapes, set `id_t_iga_ch__tco_st` to 0 (and `id_t_iga_ch_cat_var__tco_st` ("CH - Duration - Ignition Retard (No Lambda) (new)") where present; ID41 holds 650 s there at 17-33 C). CH 2 has its own weight table `ip_fac_iga_ch_2__tco__t_ast` ("CH 2 - Ignition Weight (ECT vs Time) (new)"); zero that too. [bin: ID41-328i]
- The retard at idle comes to about 10 degrees in every family but ID60 (12): map times weight. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- A third function works on a **warm** engine. By its items: after 200 to 240 s of idling (`c_t_min_is_ch_3` ("CH 3 - Min. Idle Time (new)")), above 84.75 C coolant (`c_tco_min_ch_3` ("CH 3 - Min. ECT (Lambda) (new)"); ID42 129.75, so never), it applies a weight `c_fac_iga_ch_3` ("CH 3 - Ignition Weight (new)") of 0.5 (ID42, ID60 0.65, ID12 0.93) up to 3200 rpm and 272 mg, with part-load times of 8 and 120 s. [xdf: c_t_min_is_ch_3, c_tco_min_ch_3, c_fac_iga_ch_3, c_n_max_ch_3, c_maf_max_ch_3, c_t_min_ch_3_act_pl, c_t_min_ch_3_pas_pl] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] Light-load spark after a long wait on the dyno can be low for this reason. To rule it out raise `c_tco_min_ch_3` to 129.75 as in the ID42 image. [assumed: sequence from item names / log light-load spark after five minutes of idle]
- Judge base timing only after all this has ended. A cold-start log shows spark far below the base map for minutes with nothing wrong.

## Overrun, traction control and torque reduction

- Throttle closing: `ip_iga_pu__n__tco` ("Ignition Retard - Decreasing TPS") -2.6 to -22.9, more when warm. ID12 -7.9 at most. [bin: ID41-328i, ID12-M3]
- Overrun with fuel cut: `ip_iga_puc__n` ("Ignition Retard - Decreasing TPS (Closed)") -23 to -30, ID42 -20 to -27, ID12 -25.5 to 0. With A/C on `ip_iga_puc_accin__n` ("Ignition Retard - Decreasing TPS (Closed) (AC on)") applies. A fast lift uses `ip_iga_max_puc__n` ("Ignition Retard - Fast Decreasing TPS (Closed)") at once, -12.4 to -32.6. [bin: ID41-328i, ID42-alpina, ID12-M3] [rr: ID41/Ignition Retard - Fast Decreasing TPS (Closed)]
- Recovery to idle: `ip_igab_adc__tco` ("Ignition Timing - Intercept Advance (vs ECT) (new)") 17.6 to 24.75 degrees. [bin: ID42-alpina, ID12-M3]
- ASC: `ip_iga_tcs__n__maf` ("Ignition Retard - ASC") -7.9 to -16.1, ID12 -1.9 to -13.1. [bin: ID41-328i, ID12-M3]
- Torque reduction over CAN: `ip_iga_tqr__n__maf` ("Torque Model - Latest Ignition Angle (vs RPM/Load) (new)") is the largest spark retard allowed for it, -20 to -36 degrees; [xdf: ip_iga_tqr__n__maf] `ip_tqr_max__n__maf` ("Torque Model - Max. Reduction Factor (vs RPM/Load) (new)") the largest allowed reduction, 0.33 to 0.81. Load axis ends at 588 mg. [bin: ID41-328i]

## Rate limits

Spark moves to a new target at a limited rate per 120 degrees crank (one ignition event): `c_iga_lgrd_1` ("Ignition Timing - Ramp Down Rate (new)"), `c_iga_lgrd_2` ("Ignition Timing - Ramp Up Rate (Load) (new)"), `c_iga_lgrd_3` ("Ignition Timing - Ramp Up Rate (Low Load) (new)").

| Image | Down | Up, load | Up, low load | Load threshold |
|---|---|---|---|---|
| ID41-328i, ID59, ID60-328i | 0.63 | 0.82 | 1.75 | 223 mg |
| ID42-alpina | 0.63 | 0.75 | 1.75 | 223 mg |
| ID12-M3 | 0.20 | 0.20 | 5.0 | 321 mg |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- The names "down" and "up" are Diolum's. The XDF only says area 1, 2 and 3, chosen by an rpm and a load threshold. [xdf: c_iga_lgrd_1, c_iga_lgrd_2, c_iga_lgrd_3, c_iga_n_lgrd, c_iga_maf_lgrd]
- The rpm threshold `c_iga_n_lgrd` ("Ignition Timing - Ramp RPM Threshold (new)") is 2250 rpm in all images. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- At 0.20 per event, 10 degrees take 50 events, about 17 revolutions. On a boosted M3 the retard for rising load can lag the load: 0.5 s at 2000 rpm. [assumed: the "down" rate limits the change to the base target / log load and spark in a fast tip-in]

## Tip-in retard

A fast throttle opening triggers a temporary retard. It is the first tool for transitional knock. [wiki: Siemens MS41#Anti-Jerk]

| Item | ID41, ID59, ID60 | ID42 | ID12 |
|---|---|---|---|
| Trigger `id_pvs_grd_iga_tra__n` ("Detection - Fast Increasing TPS (new)"), deg/s | 176-258 | 70, 12 at 1216 rpm | 70, 12 at 800 rpm |
| Retard `ip_iga_tra_knk__n__maf` ("Ignition Retard - Fast Increasing TPS (new)") | -1.9 to -16.5, strongest at 272 mg | -3.75 to -25.1 | same values as ID42 |
| Load axis end | 425 mg | 485 mg | 485 mg |
| Weight by IAT `ip_iga_tra_fac__tia__ron_fac` ("Ignition Retard - Fast Increasing TPS (IAT Compensation) (new)") | 0.38 at -10 C to 0.82 at 81 C | 0 to 0.88 | 0.30 to 0.50 |
| Duration `id_iga_cycnr_tra_knk__n` ("Ignition Retard - Fast Increasing TPS - Duration (new)") at 704 / 1216 (ID12 800) / 2208 / 4224 rpm | 4 / 6 / 16 / 26 | 8 / 10 / 14 / 20 | 6 / 3 / 3 / 6 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- In ID41, ID59 and ID60 the retard falls to -1.9 to -6.4 in the last load column, 425 mg. For boost, raise that column first: the load after the tip-in lies above it.
- `id_iga_rpl__n__tco` ("Ignition Timing - Re-entry Correction (Part Load) (vs RPM/ECT) (new)") is a different thing: retard when fuel returns after overrun, -15 to -30 in ID41. [bin: ID41-328i]

## Per-cylinder trim and firing order

- Firing order is 1-5-3-6-2-4. [train: 53]
- Tables with an index 0 to 5 follow the firing order: index 0 to 5 is cylinder 1, 5, 3, 6, 2, 4. The knock tables show it in their names. [xdf: id_fac_knk_0__n__maf, id_fac_knk_1__n__maf, id_fac_knk_2__n__maf, id_fac_knk_3__n__maf, id_fac_knk_4__n__maf, id_fac_knk_5__n__maf]
- "Knock Control - Retard Offset per Cylinder (new)" has six values, 0.375 degrees per step, all 0 in every image. It is the only per-cylinder spark trim found. Its cylinder order is not stated. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] [assumed: firing order like the knock tables / trim one entry by -6 at idle and find the cylinder with a timing light]

## Dwell, multi-spark and coil feedback

- `ip_td__vb` ("Ignition Timing - Dwell Time (new)") is the same in all images: 20 ms at 6-7 V, 8.9 at 8 V, 5.0 at 10 V, 3.75 at 12 V, 2.98 at 14 V, 2.5 at 16 V, 1.45 at 25 V. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- For other coils change this table. The dwell feedback steps `c_cur_igc_inc` ("Ignition Dwell - Per Cylinder Step (new)") and `c_cur_igc_dec` ("Ignition Dwell - Reduction Step (new)") are 0 in all images, so nothing adapts it. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] [assumed: a step of 0 means no correction / swap coils and log dwell on a scope]
- Its voltage axis is shared by five tables: with the injector dead time, the idle valve voltage factor, the multi-spark dwell and the purge valve correction. Do not move breakpoints for one of them. See [injectors.md](injectors.md).
- At 6400 rpm one engine cycle is 18.75 ms and each cylinder has its own coil, so 3 ms dwell fits; longer dwell heats the coil and driver before it runs out of time.
- Multi-spark at start: up to 9 sparks per 720 degrees. The training text ends it above 55 C or 800 rpm; `c_tco_max_ign_mpl` ("Multi-Spark - Max. ECT (new)") is 60 C in all images. Trust the image. [train: 54] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- Spark plug cleaning (+3 degrees) has a coolant window of -39.75 to -39 C in all images: never active in practice. [dio: ID41/Spark Plug Cleaning*] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
- Coil feedback: the DME times how long the voltage over a shunt in the coil harness stays above 2 V. The training text says about 235 ohm, the wiki 240 ohm: one part. [train: 47] [wiki: Siemens MS41#Ignition Current Feedback]
- With other coils or a harness without the shunt you get "spark duration too short" or "no spark" faults on a healthy ignition. Fit the shunt, or change the thresholds: `id_t_igcfb_min__n__maf` ("Ignition Feedback Diagnosis - Min. Spark Duration (vs RPM/Load) (new)") (minimum duration), `c_n_max_igcfb_diag` ("Ignition Feedback Diagnosis - Max. RPM (new)") (4512 rpm in all images), `c_tco_min_igcfb` ("Ignition Feedback Diagnosis - Min. ECT (new)") (84.75 C in all images). [wiki: Siemens MS41#Ignition Current Feedback] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] Codes are on [dtc.md](dtc.md).

## What a log shows

From one ID59 car, idle only: [log: car-coldstart.csv, car-b1fixed.csv]

- The logger channel "Ignition Advance" (0xE989) stood at 24.14 in every sample of both files, engine off included. It is not the live spark on this software. [log: car-coldstart.csv, car-b1fixed.csv]
- The channel "Knock Retard" (0xE98D) behaves like the live spark angle: 17.25 at warm idle, -3 to +0.75 during cold catalyst heating, -4.9 in one sample at 514 rpm. [ldef: Knock Retard] [assumed: live angle with this scaling / compare with a timing light at two rpm points]
- 17.25 is not fully explained. The idle map gives 15 and the coolant table about 0.65 at 64 C; 1.6 degrees remain. It does not move while rpm drifts from 690 to 865, so the idle controller is a poor explanation; the 2.25 of the VANOS map is the other candidate, see "Which spark map is used when". [bin: ID59] [log: car-b1fixed.csv]
- Do not report "24 degrees at idle" or "16 degrees of knock retard at idle" from these names. The channel list is on [log-channels.md](log-channels.md).

## Working order

1. Prove load, injector data and full-load fuel first ([load.md](load.md), [fuel.md](fuel.md)).
2. Check heat correction: compare intake air and coolant in the log with the weight table, and note how much retard is already in.
3. Tune the base map with VANOS off, then the VANOS correction.
4. Copy to "Ignition Timing - Base 2" where the family has it.
5. Check tip-in retard and rate limits with a fast throttle opening, then confirm with [knock.md](knock.md) data at the same cells.

## Flaws to look for

- Spark changed in "Ignition Timing - Base" but not in "Ignition Timing - Base 2" (ID41, ID42, ID60, ID43, ID85).
- Load or rpm axis moved for spark without re-interpolating fuel, the VANOS maps and full-load enrichment.
- The 9.75 cell at 3600 rpm / 700 mg left in, or overwritten without a word.
- VANOS switch-off rpm raised, correction rows above it left at old values.
- Load runs past the last column while the last column still holds naturally aspirated timing.
- Heat correction zeroed "for power": nothing else removes timing for hot intake air before knock.
- Timing judged from the 0xE989 channel, during catalyst heating, or at light load right after minutes of idling.
- An ID59 or ID12 file edited with "Base 2" advice, or an M3 (ID12) map copied into a 2.8 family without converting the axes.
