# BMW MS45: turbo and supercharger on stock software

Contents (read only the section you need):

- The key idea
- What cannot be done on stock software
- Numbers first: a target sheet
- Where the numbers end
- Axes that move other tables
- Order of work
- The manifold model for boost
- The torque model for boost
- Monitoring copies and the monitoring sum
- MAF for boost
- Fuel for boost
- Spark, knock and temperature
- Pressure sensors
- What the wiki leaves out
- What a log shows
- Flaws to look for

## The key idea

MS45.0 and MS45.1. The stock software does not know boost. It has no manifold pressure sensor, only ambient pressure. It measures air with the MAF and models everything else. [assumed: neither XDF has a manifold sensor curve, see [load.md](load.md)]

The accepted method treats boost as better breathing: raise the slopes of the manifold model, and move the load axes of the torque tables by the same factor. The torque **values** stay. The DME then believes in an engine that takes in more air at the same manifold pressure. [wiki: Siemens MS45#Boosted Applications]

The two steps belong together. Only the model raised: the throttle never opens fully. Nothing raised: it opens fully far too early. [wiki: Siemens MS45#Boosted Applications]

The method works well with a supercharger, where boost follows rpm. With a turbo, boost also depends on time and gear. One value per rpm is then a compromise: the model is right on full boost and too high while the turbo spools. [assumed: follows from the axes of `ip_eff_vol_slop_max`]

## What cannot be done on stock software

- **Boost control.** Neither XDF has an item for a wastegate or a boost target. Use an external controller. [assumed: no such item found]
- **Boost cut from pressure.** No sensor. Limits can only work on load, torque and rpm.
- **Modelled pressure over ambient as a real value.** `c_pq_sp_max`, the quotient of the setpoint, is 0.950 in M54 (0.934 on screen, see [load.md](load.md)). The model thinks in fractions of ambient pressure. [bin: 4570LO00S04J2R]
- **Load over 1389 mg/stk.** The number format ends there. That is about 2.2 bar absolute with cool air on a B30 at 4500 rpm, 2.5 bar at 6000. [xdf451: ip_maf_sp] [assumed: the pressure figures, from 634 mg/stk by `ip_eff_vol_slop_max` and 565 by the example below, both at 1 bar]
- **Airflow over 1024 kg/h.** Format of `id_maf_tab`. RomRaider has a code patch for 2048 kg/h in the MPC file. Its bytes fit program `4570LO02S`. For 456BO02S (MS45.0, 4560BO) no address is published. For the E60 and older programs see the warning in [flashing.md](flashing.md). The patches on the wiki page are for MS42 and MS43. [rr: 4570LO00/MAF Sensor Scaling (2048 kg/hr)] [repo: pazi88/Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml] [wiki: 2048kg h MAF Sensor Switch]
- **One front sensor for both banks.** No calibration item. A one-byte patch exists for the MPC file of `4570LO02S` only, see [lambda.md](lambda.md).
- **Speed density.** The published MAP sensor retrofit is for MS43. No MS45 patch is in the sources. [wiki: Siemens MS43 Retrofit MAP Sensor]

## Numbers first: a target sheet

Do this before you open a table. Example: B30, MS45.1, 04J2R, supercharger with 0.5 bar at 6000 rpm.

1. Stock airflow at 6000 rpm from the model: about 610 kg/h, 565 mg/stk. A log of the stock car is better: the full load slope `ip_eff_vol_slop_max` alone gives 664 kg/h at 1000 hPa.
2. Expected: 610 x (1.5 pressure ratio) x 0.95 for hotter air = 870 kg/h.
3. Load: 870 x 5555.6 / 6000 = 806 mg/stk.
4. Factor: 806 / 565 = **1.43**.
5. Fuel mass at lambda 0.82: 806 x 0.0673 / 0.82 x 1.12 = 74.1 mg/stk. The 1.12 is `ip_mff_cor_1` at its last load point, 1.137 on screen; 0.0673 is the true `c_mff_fac`, 0.0705 on screen.
6. Time with the stock injector: 74.1 x 0.323 + 0.5 = 24.4 ms at 3.5 bar across the injector. The cycle has 20 ms. New injectors are needed.
7. With 550 cc/min at 3.5 bar: 74.1 x 0.149 + 0.9 = 11.9 ms, 60 % duty.

[bin: 4570LO00S04J2R] [assumed: charge temperature loss of 5 %, dead time of 0.9 ms, arithmetic; see [fuel.md](fuel.md) and [injectors.md](injectors.md)]

Repeat for 2000, 3000, 4000, 5000 and 6500 rpm. The result is a row of factors, one per rpm. All model and torque changes use that row.

## Where the numbers end

Last axis point or limit, 04J2R. The list has the items that matter at full load; many more table axes end below 806 mg/stk. [bin: 4570LO00S04J2R]

| Group | Item | End | At 1.43 x 565 = 806 mg/stk |
|---|---|---|---|
| Lambda | `ip_lamb_bas_1`, `ip_lamb_bas_2` | 500 mg/stk | past the end |
| Knock | `ip_fac_thd_knk_0__n__maf`, `ip_gain_knk_0__n__maf`, `ip_itc_knk_0__n__maf` groups | 523 | past the end |
| Knock window | `ip_knkwb_0__n__maf`, `ip_knkwe_0__n__maf` groups | 539 | past the end |
| Minimum spark | `ip_iga_min_n_maf` group | 550 | past the end |
| Largest knock retard | `ip_iga_bas_max_knk__n__maf`, `ip_iga_ofs_max_knk__n__maf` | 577 | past the end |
| Cam | `ip_cam_sp_1_in_pl__n__maf_ivvt` group | 600 | past the end |
| Exhaust heat model | `ip_teg_stat_up_1`, `ip_teg_stat_up_2` | 640 | past the end |
| Air density | `ip_eff_tia_im_fac__n_32__maf`, `ip_eff_tco_fac__n_32__maf` | 660 | past the end |
| Learning | `c_maf_mff_ad_fac_h_max`, `c_maf_mff_ad_max` | 700, 700 kg/h | no learning, the trim stays |
| Spark | `ip_iga_bas_ron_98__n__maf`, `ip_iga_bas_ron_91__n__maf` | 700 | past the end |
| Misfire | `c_maf_max_mis` | 700 | past the end |
| Fuel correction | `ip_mff_cor_1`, `ip_mff_cor_2` | 700 | past the end |
| Monitoring | `ip_tqi_ref_mon`, `ip_iga_ref_mon` | 746 | past the end |
| Torque | `ip_tqi_ref__n__maf`, `ip_iga_ref__n__maf` | 750 | past the end |
| Load request | `ip_maf_sp`, top cells | 752 to 940 | past the end at high rpm |
| MAF diagnosis | `c_maf_max_diag` | 890 kg/h | 870 kg/h, just inside |
| MAF curve | `id_maf_tab` | 1024 kg/h | inside |
| Load format | all | 1389 | inside |

Two conclusions:

- The first limits are axes, and axes can be moved. All of them can go to 1389.
- The first hard limit is the MAF curve at 1024 kg/h. That is about 948 mg/stk at 6000 rpm and 1138 at 5000. With the MPC patch the load format is next.

B25 images end earlier: spark and torque at 600 mg/stk, cams at 480, knock at 441, `c_maf_max_diag` at 750 kg/h. [bin: 4560BO00S0KA2B, 4570LO00S05J2R]

The monitoring copies `ip_tqi_ref_mon` and `ip_iga_ref_mon` differ inside the B30 group too: they end at 599 mg/stk in LA2B and LJ2B, at 752 in CA2R. M56 ends at 594. Read the axis in your own bin. [bin: 4560BO00S0LA2B, 4570LO00S0LJ2B, 4560BO00S0CA2R, 4570LO00S0OI3N]

## Axes that move other tables

MS45.0 and MS45.1. The XDF shows the axis inside each table, but the bytes exist once. Move the axis once, then re-interpolate the cells of **every** table in the row.

| Load axis of | Also belongs to |
|---|---|
| `ip_tqi_ref__n__maf` | `ip_iga_ref__n__maf` |
| `ip_iga_bas_ron_98__n__maf` | `ip_iga_bas_ron_91__n__maf`, `ip_iga_bas__n__maf` (cams passive), `ip_iga_bas_add_max_ivvt__n__maf`, `ip_iga_bas_add_min_ivvt__n__maf` |
| `ip_lamb_bas_1` | `ip_lamb_bas_2` |
| `ip_cam_sp_1_in_pl__n__maf_ivvt` | the exhaust table and both tables of set 2 |
| `ip_fac_thd_knk_0__n__maf` | all 18 tables of knock threshold, gain and integration time |
| `ip_knkwb_0__n__maf` | all 12 tables of window begin and end |
| `ip_iga_min_n_maf` | 6 more tables of minimum spark |
| `ip_eff_tia_im_fac__n_32__maf` | `ip_eff_tco_fac__n_32__maf` |
| `ip_teg_stat_up_1` | 17 more tables of the exhaust, coolant and oil temperature models |

[xdf450: ip_tqi_ref__n__maf, ip_iga_bas_*, ip_lamb_bas_*, ip_cam_sp_*, ip_fac_thd_knk_*, ip_knkwb_*, ip_iga_min_n_maf*, ip_eff_t*_fac__n_32__maf, ip_teg_stat_*] [xdf451: ip_tqi_ref__n__maf, ip_iga_bas_*, ip_lamb_bas_*, ip_cam_sp_*, ip_fac_thd_knk_*, ip_knkwb_*, ip_iga_min_n_maf*, ip_eff_t*_fac__n_32__maf, ip_teg_stat_*]

- The rpm axis of `ip_maf_sp` is also that of `ip_tqi_ref__n__maf` and `ip_iga_ref__n__maf`. Eight model tables share one rpm axis. Leave rpm axes alone. [xdf451: ip_maf_sp, ip_eff_vol_*]
- The monitoring copies have axes of their own. Nothing moves with the main table. [xdf451: ip_tqi_ref_mon, ip_iga_ref_mon, ip_tqi_ref_mon2, ip_iga_ref_mon2]

## Order of work

MS45.0 and MS45.1.

1. Hardware: injectors, fuel pressure regulator with manifold hose (then `ip_fac_ti_prs` to 1.0), pump, intake air sensor in the charge pipe, colder spark plugs.
2. Target sheet as above.
3. Injector data. Drive it off boost until the trims are right.
4. MAF: housing or sensor, then `id_maf_tab`, then `c_maf_max_diag`.
5. Manifold model.
6. Torque model.
7. Substitute load and all monitoring copies.
8. Axes of spark, lambda, knock, cam and heat tables. Fill the new cells with safe values: rich and late.
9. Full load detection, so that boost at part pedal gets fuel.
10. Monitoring sum, then the calibration CRC. See [flashing.md](flashing.md).
11. First pulls at the lowest boost, spark late, one gear, external wideband and boost gauge.
12. Correct the MAF from the wideband, then model against MAF, then spark.

[assumed: tuning method]

Moving an axis is a two-step job: change the axis, then re-interpolate all cells to the new points. If you only stretch the axis, stock 500 mg/stk spark lands at 700. For the torque tables that shift is what you want, for spark it is wrong.

Stretching gives up points at low load, where the cells are needed for drivability. Prefer to move only the last two or three points, and check that the points still rise. [assumed: tuning method]

## The manifold model for boost

MS45.0 and MS45.1.

- Multiply by the factor of each rpm: `ip_eff_vol_slop_max`, `ip_eff_vol_slop_cam_vo`, `ip_eff_vol_slop_cam_vo_vim`. [wiki: Siemens MS45#Intake Manifold Model]
- The same factor on `ip_eff_vol_slop_cam_in` and `ip_eff_vol_slop_cam_in_vim`. They are the second part of the same slope. The wiki leaves them out. [xdf451: ip_eff_vol_slop_cam_in, ip_eff_vol_slop_cam_in_vim] [assumed: that both parts add up]
- Offsets `ip_eff_vol_ofs`, `ip_eff_vol_ofs_vim`: leave at stock at first.
- DISA removed: make each table equal to its `_vim` partner. [wiki: Siemens MS45#Intake Manifold Model]

**Full load table, 6000 rpm.** `ip_eff_vol_ofs_max` is 0 at every rpm in M54, so the factor is used as it is: 0.664 x 1.43 = 0.949. [bin: 4570LO00S04J2R, 4560BO00S0LA2B]

**Overlap tables, 6000 rpm.** Stock: 0.650 x 1000 - 37 = 613 kg/h. Wanted: 870. Slope = (870 + 37) / 1000 = 0.907. Factor 0.907 / 0.650 = 1.40, a little less than the airflow factor 1.43, because the offset stays. [bin: 4570LO00S04J2R] [assumed: the straight-line formula in [load.md](load.md)]

The offset grows with overlap, from 37 to 111 kg/h at 6000 rpm, so work out the slope factor per cell or accept the small error at high overlap. Range is no problem: the format of the slope ends at about 6. [xdf451: ip_eff_vol_slop_cam_vo] [bin: 4570LO00S04J2R]

**Part load.** At light pedal, a bypassed supercharger or a sleeping turbo breathes like stock. The model has rpm and cam axes, but no pressure axis. If you raise the overlap slopes by the full factor, light load is modelled too high. The MAF still doses the fuel, but the throttle opens too little and `c_maf_dif_hfm_mdl_mmv` (35 kg/h) sees the difference. Use the full factor in `ip_eff_vol_slop_max`. Raise the cam tables by the full factor only where boost is present at every pedal position; otherwise by less. [bin: 4570LO00S04J2R] [assumed: tuning method, from the axes]

**Ambient controller.** Near full load the difference between MAF and model goes into the learned ambient pressure, up to +-340 hPa, with a plausibility limit of +-150 hPa. A model that is 15 % off therefore ends in an ambient pressure fault. Correct the model, not the limits. See [load.md](load.md). [xdf451: c_amp_mdl_dif_i_max, c_amp_mdl_dif_max] [assumed: the link to the fault]

## The torque model for boost

MS45.0 and MS45.1. Details of the torque path are in [torque-throttle.md](torque-throttle.md).

1. `ip_maf_sp`: the load needed for a torque. Multiply the **cells** by the factor of their rpm row. The format ends at 1389: the top cell of 940 at 416 rpm allows a factor of 1.47, the one of 752 at 6528 rpm allows 1.84. [wiki: Siemens MS45#Torque Maps] [bin: 4570LO00S04J2R]
2. `ip_tqi_ref__n__maf`: torque for a load. Multiply the **load axis**. Leave the torque cells. [wiki: Siemens MS45#Torque Maps]
3. `ip_tqi_ref_mon`: move the load axis the same way. [wiki: Siemens MS45#Torque Maps] `ip_tqi_ref_mon2` too; the wiki leaves it out.
4. `ip_iga_ref__n__maf`: its load axis has moved with step 2. Re-interpolate its cells so that each real load keeps its reference spark. The copies `ip_iga_ref_mon` and `ip_iga_ref_mon2` then stay as they are: their last columns are nearly flat. If you leave the cells of `ip_iga_ref__n__maf` alone instead, stretch the axes of both copies by the same factor. Main table and copies must describe the same curve. [xdf451: ip_iga_ref__n__maf, ip_iga_ref_mon, ip_iga_ref_mon2] [bin: 4570LO00S04J2R] [assumed: the method, from the shared axis]

**The two tables are inverses of each other.** 04J2R at 6528 rpm: `ip_maf_sp` says 450 Nm needs 752 mg/stk. `ip_tqi_ref__n__maf` says 750 mg/stk gives 446 Nm. After your change that still has to be true at every point. It is the best check of a boosted file. [bin: 4570LO00S04J2R]

**The axis is common to all rpm.** One load axis cannot follow a factor that changes with rpm. With 1.10 at 2000 rpm and 1.43 at 6000 rpm:

- Multiply the axis by the largest factor, 1.43.
- Correct the torque cells of the other rows, so that the table is again the inverse of `ip_maf_sp`.
- Do the same in `ip_tqi_ref_mon` and `ip_tqi_ref_mon2`. Their rpm rows differ from the main table and torque comes in steps of 2 Nm.

The wiki's rule "leave the torque values" is exact only for one factor over all rpm. [assumed: follows from the shape of the table]

**Why the values stay.** Torque in the DME is then a scaled number: 300 Nm indicated in the table is about 430 Nm indicated in reality. Everything that uses torque is off by the same factor: gearbox pressure, stability control, idle reserve. A manual car tolerates it. On an automatic, too little reported torque means too little clutch pressure. Then use real torque values instead: raise the cells of `ip_tqi_ref__n__maf` and the torque limits, and check the ends. [assumed: follows from the torque interface; see [can.md](can.md)]

Torque ends to know when you use real values:

| Item | End |
|---|---|
| `ip_maf_sp`, torque axis | 450 Nm in 04J2R, can be moved |
| `ip_tqi_ref_mon`, `ip_tqi_ref_mon2` | 510 Nm, 8 bits at 2 Nm |
| `c_tqi_av_max_mis` | 410 Nm, load scale of the misfire monitor |
| `c_tq_stnd`, `c_tqi_stnd_mon` | 400 Nm, reference for torque demands over CAN |
| `ip_tq_max_clu_max_mon` | 458 to 490 Nm in 04J2R, 374 to 446 in CA2R; monitored maximum torque at the clutch |
| `c_tqi_req_lim_pas` | 500 Nm in M54, 390 in M56 |
| `c_tqi_max_pas` | 500 Nm in 4570LO M54 and 4560BO B30; 1024 in 4560BO B25 |

[bin: 4570LO00S04J2R, 4570LO00S05J2R, 4570LO00S0OI3N, 4560BO00S0LA2B, 4560BO00S0KA2B, 4560BO00S0CA2R] [xdf451: ip_tqi_ref_mon, ip_tqi_ref_mon2, c_tq_stnd, c_tqi_stnd_mon, ip_tq_max_clu_max_mon, c_tqi_req_lim_pas]

`c_tq_stnd` is part of the CAN scaling. Changing it alone makes gearbox and DSC demands wrong. [xdf451: c_tqi_stnd_mon] [assumed: from the description of the monitoring copy]

So 510 Nm indicated is a hard end for real values, because the monitoring copy cannot hold more.

## Monitoring copies and the monitoring sum

MS45.0 and MS45.1. The process monitoring calculates torque a second time with its own tables. If the copy disagrees with the main path by too much, the DME should set a torque fault and close the throttle. [assumed: from the item names and the fault counters; no source describes the reaction]

| Main | Copy 1 | Copy 2 |
|---|---|---|
| `ip_tqi_ref__n__maf` | `ip_tqi_ref_mon` | `ip_tqi_ref_mon2` |
| `ip_iga_ref__n__maf` | `ip_iga_ref_mon` | `ip_iga_ref_mon2` |
| `ip_maf_1_diag__n__tps_av` | `ip_maf_sub_mon` | - |

[xdf450: ip_tqi_ref_mon, ip_tqi_ref_mon2, ip_iga_ref_mon, ip_iga_ref_mon2, ip_maf_sub_mon] [xdf451: ip_tqi_ref_mon, ip_tqi_ref_mon2, ip_iga_ref_mon, ip_iga_ref_mon2, ip_maf_sub_mon]

- The wiki names only `ip_tqi_ref_mon`. Change the load axes of both torque copies. Treat the two spark copies as described in step 4 above.
- **Substitute load.** `ip_maf_sub_mon` ends at 528 mg/stk in 04J2R (LA2B 534, CA2R 474) and the allowed difference `ip_maf_sub_thd_mon` is 152.5. At wide throttle a measured load over about 680 is a monitoring fault, from 1280 rpm up. The table has a throttle axis: at a smaller angle the limit is lower, so compare at the logged angle. At 806 mg/stk you are 125 over that. Multiply the wide-throttle cells of `ip_maf_sub_mon` and of `ip_maf_1_diag__n__tps_av` by the factor of their rpm. [bin: 4570LO00S04J2R, 4560BO00S0LA2B, 4560BO00S0CA2R] [xdf451: c_n_min_maf_diag_mon] [assumed: how the threshold is used; see [load.md](load.md)]
- `ip_maf_sub_thd_mon` has two cells. Change both.
- **Intake air sensor in the charge pipe.** `ip_fac_maf_sub_cor_mon` corrects the substitute by ambient pressure and air temperature. At 950 hPa it falls from 0.92 at 30 C to 0.84 at 60 C. A hot charge pipe therefore lowers the substitute by another 9 %. Plan the threshold for the hottest pull. [bin: 4570LO00S04J2R] [xdf451: ip_fac_maf_sub_cor_mon]
- The fault counter goes up by `c_abc_inc_maf_mon` (2) to `c_abc_max_maf_mon` (24). An increment of 0 would remove the comparison entirely, also for a real MAF or throttle fault. [xdf451: c_abc_inc_maf_mon, c_abc_max_maf_mon] [assumed: the effect of 0]
- With a turbo the load at one throttle angle varies widely. Put the cells in the middle of the range and raise the threshold to half of the spread. Example: 480 to 900 mg/stk at full throttle: cells at 690, threshold over 210. The step is 5.447 mg/stk. [xdf451: ip_maf_sub_thd_mon] [assumed: tuning method]
- `ip_pq_mon` is a pressure quotient over throttle and rpm, up to 0.992. Leave it when you scale the model as "better breathing". [bin: 4570LO00S04J2R] [assumed: from its meaning]

**The sum.** The first copies lie in a protected area with its own sum in `val_mo3_cal_cks_high` and `val_mo3_cal_cks_low`. Every change there needs the new sum first and the calibration CRC after it. All items ending in `_mon` lie in it, both on MS45.0 and MS45.1. All `_mon2` items lie outside and need only the CRC. Area, method and tools: [flashing.md](flashing.md). [xdf451: val_mo3_cal_cks_high, val_mo3_cal_cks_low, ip_tqi_ref_mon, ip_tqi_ref_mon2] [wiki: Siemens MS45#Checksums and Signatures]

## MAF for boost

MS45.0 and MS45.1.

- The stock B30 curve reaches 1024 kg/h at 4.8 V. It has no free range above that. Past it `MASSAIRFLOW` stands still while `MAFVOLTAGE` still climbs, load falls with rpm, and lambda drifts lean until the trim catches up. A richer `ip_lamb_fl__n` hides that and does not repair it. The size of the error on MS45.1: real flow = shown flow x measured lambda / target lambda x (1 + trim). [assumed: arithmetic, sound wideband] [bin: 4570LO00S04J2R]
- A larger housing with the stock element moves the voltage down for the same airflow, but the table end stays 1024. It helps the sensor, not the format. [assumed: from the sensor principle; no MS45 source gives data for a housing]
- The stock sensor is the wiki's "BMW N52 MAF Sensor", which it also lists for M54 with MS45. Its curve ends at 1024 as well, but does not match any stock image: keep the curve of the bin, see [sensors.md](sensors.md#transfer-curve). [wiki: Aftermarket Upgrade Sensor Data#BMW N52 MAF Sensor]
- The wiki has curves for the Audi S4, Audi RS4 (82 mm bore, up to 1800 kg/h) and HPX sensors. They were written for MS42 and MS43. Resample to 256 steps (step size: [load.md](load.md#from-maf-voltage-to-load)) and check them on the car. Use of values over 1024 needs the MPC patch. [wiki: Aftermarket Upgrade Sensor Data#Audi RS4 MAF Sensor, Audi RS4 MAF Sensor Conversion] [assumed: that they fit MS45 after resampling]
- Another MAF means another intake air sensor: the stock one is inside the MAF. [wiki: Siemens MS45#IAT Sensor Scaling]
- **With the 2048 patch:** all bytes of `id_maf_tab` mean twice the airflow, so halve the raw table first. Steps in [flashing.md](flashing.md). Nothing else in this page changes, because loads stay real. [repo: pazi88/Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml] [assumed: that only the MAF curve is affected]
- Draw-through: the sensor sees clean, cold, steady air. All corrections stay valid. A dump valve must return its air behind the MAF.
- Blow-through needs a sensor that is made for it, and a new curve from logs.
- `c_maf_max_diag`: raise it over your real peak. With an unpatched program the curve ends at 1024, so 1024 or more only switches the upper limit off: it does not add range, and flow above 1024 stays invisible. The format ends at 2048. [xdf451: c_maf_max_diag]
- `ip_amp_dec__maf_cyl` and `ip_amp_dec__maf_kgh_sp` are the pressure drop of the air cleaner, 60 hPa at 640 kg/h, the last point. Another filter box or a compressor inlet needs other values. [xdf451: ip_amp_dec__maf_cyl, ip_amp_dec__maf_kgh_sp] [bin: 4570LO00S04J2R]
- `ip_fac_maf_kgh_cor` ends at 550 kg/h (660 in the `0C*` images of 4560BO). The last factor acts above it. [bin: 4570LO00S04J2R, 4560BO00S0CA2R]

**Without the patch: scaling trick for more than 1024 kg/h, with its price.** Store half of the real airflow in `id_maf_tab`, and raise `c_mff_fac` or the injector constant to match. All loads are then half of reality, so every load axis, the manifold model and all torque tables need the same scaling. `c_mff_fac` ends at 1.86 times stock, so take a scale of 0.6 instead of 0.5. The injector constant ends at 0.393 on screen: with stock injectors that is 21.8 % more in B30 and 1.9 % in B25, so doubling fits only when large injectors have already lowered it below 0.196. This is a complete recalibration and only worth it above about 1000 kg/h. [bin: 4570LO00S04J2R] [xdf451: c_mff_fac] [assumed: the method; not tried]

## Fuel for boost

MS45.0 and MS45.1.

- Fuel pressure: with a regulator without a hose the pressure across the injector falls by the boost pressure, and the DME does not correct it. 0.5 bar costs 7 % flow. Table and solution: [injectors.md](injectors.md).
- `ip_lamb_fl__n` has no load axis. Use it for the full boost target. For the rise in between use `ip_lamb_bas_1` and `ip_lamb_bas_2` with an axis up to your peak load.
- Full load comes from the pedal only, 80 % above 1600 rpm in 04J2R. Lower `ip_pv_max_fl__n`, or part pedal on boost runs at lambda 1. [bin: 4570LO00S04J2R]
- Floor of the basic setpoint: `c_lamb_bas_cor_min` 0.70 or 0.60. No limit in practice. [bin: 4570LO00S04J2R, 4560BO00S0KA2B]
- MS45.1: move `c_lamb_min_ls_act_test_afr` below the richest target. See [lambda.md](lambda.md).
- Catalyst protection: its heat model ends at 640 mg/stk, so it will not save the engine or the turbine. Put the fuel into the tables. [bin: 4570LO00S04J2R]

## Spark, knock and temperature

MS45.0 and MS45.1. Values and method: [ignition.md](ignition.md).

- Both octane tables end at 700 mg/stk (B30). Above that the spark of 700 is held, which is far too early at 806. Extend both axes first. [bin: 4570LO00S04J2R]
- Knock tables end at 523 mg/stk, the measuring windows at 539. Above it the last values are held, while noise from a boosted engine is higher. Expect false knock or missed knock; log it before you trust it. [bin: 4570LO00S04J2R]
- `ip_iga_ref__n__maf` belongs to torque. If you change base spark by several degrees, decide whether the best-torque spark has really moved. Only then change it, and its two copies with it. A retarded base spark alone needs no change: the torque model sees the lower efficiency. See [torque-throttle.md](torque-throttle.md). [assumed: from the torque model]
- The intake air sensor must sit after the compressor. The stock sensor sits in the MAF and does not see the charge temperature. The wiki uses the MS42/MS43 sensor with a new `ip_tia__v_tia`. Curves: [sensors.md](sensors.md). [wiki: Siemens MS45#IAT Sensor Scaling]
- Air density in the model uses `ip_eff_tia_im_fac__n_32__maf`, load axis to 660 mg/stk. Move that axis as well. [bin: 4570LO00S04J2R]
- Cam targets: overlap that helps a naturally aspirated engine blows charge air into the exhaust. Set them for the new load range. At full load the DME has separate tables over rpm only, `ip_cam_sp_1_in_fl__n` and `ip_cam_sp_1_ex_fl__n`: change them too. See [vanos.md](vanos.md). [xdf451: ip_cam_sp_1_in_fl__n, ip_cam_sp_1_ex_fl__n] [assumed: general tuning knowledge]

## Pressure sensors

MS45.0 and MS45.1. The only pressure input is the ambient sensor, two curves for two makes. They end at 1130 and 1140 hPa. [xdf451: ip_amp_raw_1__v_amp, ip_amp_raw_2__v_amp] [bin: 4570LO00S04J2R]

- Do not connect that input to the manifold. The value corrects the air model, the altitude functions and the diagnoses. It would change with every pedal movement.
- Boost is logged with an external sensor. A free analog input of the DME needs code that no source provides for MS45. The published use of rear lambda inputs and the MAP retrofit are for other DMEs. [wiki: Siemens MS43 Retrofit MAP Sensor, Use Rear O2 Inputs For Analog Sensors]
- `Manifold Pressure` in the log is a calculated value and stays near ambient on boost. Boost calculated from air mass is a guess: it holds the volumetric efficiency, the charge temperature and, past 1024 kg/h, a clipped meter. Name it as a guess or leave it out. [adx: MANIFOLDPRESSU] [assumed: from the model]

## What the wiki leaves out

The wiki section gives three model tables, `ip_maf_sp`, and two axes. For a car that runs without faults you also need: [wiki: Siemens MS45#Boosted Applications]

1. `ip_eff_vol_slop_cam_in`, `ip_eff_vol_slop_cam_in_vim`.
2. `ip_maf_1_diag__n__tps_av`, `ip_maf_sub_mon`, `ip_maf_sub_thd_mon`.
3. `ip_tqi_ref_mon2`, and the cells of `ip_iga_ref__n__maf` or its two copies.
4. The monitoring sum before the CRC.
5. `c_maf_max_diag`.
6. The axes of spark, lambda, knock, cam and heat tables, with all tables that share them.
7. `ip_fac_ti_prs` or a referenced regulator.
8. `ip_pv_max_fl__n`.
9. `c_maf_max_mis` for the misfire load scale, and `c_tqi_av_max_mis` if you use real torque values.
10. MS45.1: `c_lamb_min_ls_act_test_afr`.

[assumed: the list follows from the ends above; no boosted MS45 log was available]

## What a log shows

MS45.1 log definition. [adx: LOAD(MG/STK), MASSAIRFLOW, MAFVOLTAGE, AMP, THROTTLEPOSITI, PVS, AFR-BANK1, INJECTIONTIME-, IGNITIONTIMING]

| Picture | Cause |
|---|---|
| `Throttle Position` stops at half with full pedal | model raised, `ip_maf_sp` not, or torque limit |
| Full throttle at 30 % pedal | model too low |
| Throttle closes in the middle of a pull, then limp mode | monitoring: substitute load or a copy with the old axis |
| Load flat while MAF voltage climbs | `id_maf_tab` at 1024 kg/h |
| Load flat and MAF voltage flat | sensor at its end |
| `Ambient Pressure` drifts in the pull | model and MAF disagree |
| Lambda leaner with boost, trim to the plus limit | fuel pressure, pump, or duty over 90 % |
| Spark the same at 700 and 850 mg/stk | axis not extended |

[assumed: from the functions above]

## Flaws to look for

- Load axis of `ip_tqi_ref__n__maf` stretched, `ip_maf_sp` left stock, or the reverse. Check that they are inverses.
- `ip_tqi_ref_mon` changed, `ip_tqi_ref_mon2` stock.
- Load axis of `ip_tqi_ref__n__maf` stretched, cells of `ip_iga_ref__n__maf` and both spark copies untouched: reference spark and its copies differ at part load.
- Spark axis moved for RON 98, cells of `ip_iga_bas_ron_91__n__maf` and `ip_iga_bas__n__maf` not re-interpolated.
- `id_maf_tab` halved without the MPC patch, or the patch without the halved table.
- Monitoring tables changed, only the CRC corrected.
- Spark axis stretched by the factor without new cells: 500 mg/stk spark at 700 mg/stk.
- `ip_maf_sub_mon` stock, and the fault "solved" by a very large threshold only.
- `c_maf_max_diag` stock at 890 (B30) or 750 kg/h (B25).
- `ip_pv_max_fl__n` stock.
- `c_amp_max` raised in the hope of boost: it is already 2000 hPa and only limits ambient pressure. [bin: 4570LO00S04J2R]
- XDF axes with the 257x display error "corrected" to boost loads. See [load.md](load.md).
- An automatic with scaled torque values: slipping clutches.
