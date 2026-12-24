# BMW MS45: ignition

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Which map is active
- Stock numbers
- Overlap offsets
- Temperature correction
- Knock: detection and retard
- Knock: fuel quality adaptation
- Load-step retard
- Reference spark
- Minimum spark
- Start and catalyst heating
- Overrun
- Dwell and multispark
- Setting spark on a dyno
- What differs between images
- What a log shows
- Flaws to look for

Items hold for MS45.0 (4560BO) and MS45.1 (4570LO). Groups such as "B30 L/N" or "C images" are defined in [torque-throttle.md](torque-throttle.md#scope-and-calibration-groups). Angles are degrees crank before TDC. E60 files (4560BN, 4570LN) have the same base maps and start map at other addresses. [rr: 4560BN00/Basic ignition angle for RON 98, 4570LN00/Basic ignition angle for RON 98]

Load values on this page are real mg/stk. Some tables have a one-byte load axis that TunerPro shows 257 times too small, 1.95 for 501 mg/stk: see [load.md](load.md#the-load-axis-scaling-error-in-the-xdfs). They are marked (x257) here: the temperature weights, the knock retard limits, load-step retard, part load catalyst heating and the overlap and temperature parts of the reference spark.

## Which map is active

| State | Map | Size |
| --- | --- | --- |
| Normal | blend of `ip_iga_bas_ron_98__n__maf` and `ip_iga_bas_ron_91__n__maf` by knock history | 20x16 |
| VANOS fault or inactive | `ip_iga_bas__n__maf` | 20x16 |
| Cranking | `ip_iga_st_bas` (rpm x coolant) + `ip_iga_st_cyc_st_cor` + `ip_iga_st_amp_cor` | 6x8 |
| Catalyst heating | `ip_iga_ch_cold_is`, `ip_iga_ch_hot_is`, `ip_iga_ch_cold_pl`, `ip_iga_ch_hot_pl` (both x257) as the latest allowed spark | |

[wiki: Siemens MS45#Basic Timing Maps; xdf450: ip_iga_bas_ron_98__n__maf, ip_iga_bas__n__maf, ip_iga_st_bas, ip_iga_st_cyc_st_cor, ip_iga_st_amp_cor, ip_iga_ch_*]

- There is no separate idle, cold or full load base map. Idle runs in the low cells of the same maps, and idle control moves spark around them.
- The three base maps and both overlap offsets share one load axis and one rpm axis. Move a breakpoint and five tables move. [xdf450: ip_iga_bas__n__maf, ip_iga_bas_ron_98__n__maf, ip_iga_bas_ron_91__n__maf, ip_iga_bas_add_max_ivvt__n__maf, ip_iga_bas_add_min_ivvt__n__maf]
- Load axis ends at 700 mg/stk (B30), 600 (B and K images, 45.1 B25, M56), 550 (A images). The rpm axis ends at 6500, M56 6400. [bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0AA2O, 4570LO00S0OI2N] Above that the last cell holds. [assumed: normal table clamping / log spark above the axis]

## Stock numbers

RON98 at 500 mg/stk, deg:

| Images | 2500 rpm | 4500 | 6500 |
| --- | --- | --- | --- |
| 45.0 B30 L/N | 22.5 | 25.5 | 25.5 |
| 45.0 B30 C | 22.1 | 25.5 | 27.0 |
| 45.1 B30 and ZHP | 21.8 | 25.9 | 25.9 |
| 45.0 A | 20.3 | 24.4 | 23.6 |
| 45.0 B and K, 45.1 B25 | 18.4 | 21.0 | 22.1 |
| M56 | 21.0 | 25.1 | 25.5 |

RON91 at the same points: L/N 12.0 / 19.1 / 20.3, C 9.4 / 18.4 / 22.9, 45.1 B30 10.9 / 19.5 / 22.9, A 11.3 / 18.0 / 19.5, B and K 11.3 / 17.6 / 16.5, M56 12.4 / 21.4 / 22.5.

[bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4570LO00S01J2R, 4560BO00S0AA2O, 4560BO00S0BA2O, 4570LO00S0OI2N]

- The gap between the maps is largest at low rpm and high load. Near 1200 rpm and 500 to 600 mg/stk it is 14 to 18 deg on the B30 and 10 to 16 on the 2.5 and M56. A car on poor fuel loses its low-end torque first.
- **The VANOS fault map is not a safe map.** `ip_iga_bas__n__maf` is above RON98 in 221 of 320 cells in the C images (up to 9 deg at 600 rpm), 274 in the 45.1 B30, 151 in the L/N images, 113 in the B images, 48 in M56. [bin: 4560BO00S0CA2R, 4570LO00S01J2R, 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N] Most of that is light load and low rpm, where parked cams leave little residual gas. Compare it at load with RON98 plus the small overlap offset, because that is what a B30 runs with parked cams. Above 350 mg/stk and 2000 rpm it is then lower nearly everywhere, by 2.6 to 4.5 deg on average on the B30. So it holds a little margin for stock filling, none for more. On a boosted or high compression engine, bring it down with the others. The wiki says the same in one line: keep the other tables safe. [wiki: Siemens MS45#Basic Timing Maps]

## Overlap offsets

- `ip_iga_bas_add_max_ivvt__n__maf` is for large overlap, `ip_iga_bas_add_min_ivvt__n__maf` for small. [xdf450: ip_iga_bas_add_max_ivvt__n__maf, ip_iga_bas_add_min_ivvt__n__maf] Between them the actual overlap decides. [assumed: names "VO max" and "VO min" / hold rpm and load, move the cams, log spark]
- B30: large overlap +19.9 deg at low load and low rpm. At high load and speed -3 to -5 in the L/N and 45.1 images, only -0.8 to -3 in the C images. Small overlap -7.9 to +4.1. The sum is limited to +9 / -9 by `c_iga_bas_add_max` and `c_iga_bas_add_min`. [bin: 4560BO00S0LA2B, 4570LO00S01J2R; xdf450: c_iga_bas_add_max, c_iga_bas_add_min]
- 2.5 images: both tables are 0. M56: +1.9 constant for large overlap, 0 to -3.8 for small, limits +1.9 / -4.1. [bin: 4560BO00S0BA2O, 4570LO00S05J2R, 4570LO00S0OI2N]
- So on a B30 logged spark is not the RON98 cell, even warm and without knock. Difference up to 9 deg. On a 2.5 it should match.
- After a VANOS change on a B30, spark changes too. Decide on the cams first, spark second.
- Do not copy B30 spark into a B25 file without these tables, and the other way round.

## Temperature correction

`ip_iga_bas_temp_cor__tco__tia`, 6x6 by coolant and intake air, runs from +4 to +7.5 deg cold to -10 to -11 at the hot end. It is weighted by `ip_fac_iga_pos__n_32__maf` when positive and `ip_fac_iga_neg__n_32__maf` when negative, both by load (x257) and rpm. [xdf450: ip_iga_bas_temp_cor__tco__tia, ip_fac_iga_pos__n_32__maf, ip_fac_iga_neg__n_32__maf; bin: 4560BO00S0LA2B, 4570LO00S01J2R]

| Intake air, coolant 97 C | 45.1 B30 | 45.1 B25 (105 C) |
| --- | --- | --- |
| 25 to 30 C | -0.4 to -1 | -1.9 |
| 50 C | -3.8 | -5 |
| 80 C | -8.3 | -9.4 |

[bin: 4570LO00S01J2R, 4570LO00S05J2R] The B25 cells between breakpoints are interpolated.

- The negative weight is 0 at the first load breakpoint (142 mg/stk on a B30, TunerPro shows 0.55; 174 on the 2.5, 202 on M56). On the B30 it is 0.75 to 0.99 at the last (501, shown 1.95). So hot air costs spark at load only. Above 501 mg/stk the last weight holds.
- For boost this table is the first protection. It works only if the intake air sensor sits after the compressor and cooler.
- A pull with 20 C more intake air shows 2 to 4 deg less spark without any knock. Compare runs at the same intake temperature.

## Knock: detection and retard

- Two sensors, windows by crank angle, one threshold factor table per cylinder. [xdf450: ip_knkwb_*, ip_knkwe_*, ip_fac_thd_knk_0__n__maf, ip_gain_knk_*]
- Active above a load limit, `ip_maf_min_knk__n__tco`. B30 at 90 C: 142 to 174 mg/stk. Colder means a higher limit: 360 to 409 at 30 C. [xdf451: ip_maf_min_knk__n__tco; bin: 4570LO00S01J2R] A cold engine has no knock control at half load.
- Retard per knock: light `id_iga_dec_knk_1__n` 3 to 3.75 deg, heavy `id_iga_dec_knk_2__n` 4.1 to 4.9. [xdf450: id_iga_dec_knk_1__n, id_iga_dec_knk_2__n; bin: 4560BO00S0LA2B, 4570LO00S01J2R] Stored positive, and positive means retard.
- Return: `ip_iga_inc_knk__n` 0.20 deg per step at 992 rpm, 0.013 at 5504. [xdf451: ip_iga_inc_knk__n; bin: 4570LO00S01J2R] The step length in time is not documented. At high rpm the return is slow, so one knock stays visible for the rest of a pull.
- Two limits of the retard, both x257: `ip_iga_ofs_max_knk__n__maf` is the largest offset (B30 about -7 to -11 deg), `ip_iga_bas_max_knk__n__maf` is an angle, the latest spark knock control may reach. [xdf450: ip_iga_ofs_max_knk__n__maf, ip_iga_bas_max_knk__n__maf; bin: 4560BO00S0LA2B] [assumed: which one acts, the earlier angle of the two / knock log at low rpm] If you take more than about 10 deg out of the base map for boost, check the second table: a base below it leaves knock control no room.
- Too sensitive with forged pistons or solid mounts: raise the threshold factors `ip_fac_thd_knk_0__n__maf` to `ip_fac_thd_knk_5__n__maf`. Verify with det cans. Never lower the retard steps instead.

The log definitions offer knock voltage per cylinder, not retard. [adx: KNOCKVOLTAGE1, KNOCKVOLTAGE6]

## Knock: fuel quality adaptation

The ECU learns a position between the RON98 and RON91 maps. [wiki: Siemens MS45#Basic Timing Maps]

- Steps: `ip_fac_ron_inc__n_32` toward one map, `ip_fac_ron_dec__n_32` back. [xdf450: ip_fac_ron_inc__n_32, ip_fac_ron_dec__n_32]
- Mean retard thresholds: `c_iga_max_ad` -2.25 to -3 deg, `c_iga_min_ad` -0.75 to -1.5. [bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4570LO00S01J2R, 4570LO00S0OI2N] More mean retard than the first moves toward RON91, less than the second back. [assumed: names and order of size / log spark on two fuels]
- Coolant from 75 C, `c_tco_ad_min_ron`. [xdf450: c_tco_ad_min_ron]
- Load limit `id_maf_min_knk_ad_2__n_32`. 45.1 B30 and C images: 305 to 403 mg/stk from 1216 to 4000 rpm, 801 from 4512. L/N images start at 1504 rpm. [bin: 4570LO00S01J2R, 4560BO00S0CA2R, 4560BO00S0LA2B] A naturally aspirated engine does not reach 801, so **above about 4500 rpm nothing is learned**. The 2.5 images learn to 4992 rpm, the 45.1 B25 there at 398 mg/stk, M56 to 4256. Their blocked cells hold 1002 instead of 801. [bin: 4570LO00S05J2R, 4560BO00S0BA2O, 4570LO00S0OI2N] The knock factors for each cell have their own limit, `id_maf_min_ad_knk__n`. [xdf450: id_maf_min_ad_knk__n]
- A boosted engine can pass 801 mg/stk, on a 2.5 or M56 1002. Then it learns at high rpm, which stock never did. Set the row on purpose.
- The second adaptation circuit is off: `c_cycnr_ad2_dec_knk` and `c_cycnr_ad2_inc_knk` are 65535 and `c_swi_ad_knk` 0. [bin: 4560BO00S0*, 4570LO00S0*]

Working with it:

- Tuning session: copy RON98 into RON91, so the learned position cannot move spark. Put a real RON91 back at the end.
- Finished file: keep RON91 4 to 8 deg below RON98 at high load and speed, more at low rpm. Stock has 3 to 6 deg at high rpm. Equal maps remove the learned protection.
- After bad fuel the engine stays slow until enough clean driving in the learning window. Clear adaptations before a dyno run. In the file `lc_ad_clr_ron` initializes the learned position. Stock is 0, and it must go back to 0. [xdf450: lc_ad_clr_ron]

## Load-step retard

On a fast rise in load the ECU takes spark out before knock starts.

- Amount `ip_iga_tra_knk` (load x257 on y, rpm on x) x `ip_fac_iga_tra` x `ip_fac_iga_tra_gear_mt` or `ip_fac_iga_tra_gear_at`. B30 -10 to -22 deg, B, K and the 45.1 B25 -5 to -20, A images -5 to -10. [xdf450: ip_iga_tra_knk, ip_fac_iga_tra*; bin: 4560BO00S0LA2B, 4560BO00S0AA2O] The product is an inference from the names.
- Trigger: `id_maf_dif_tra_knk__n`. B30 70 mg/stk at 704 rpm to 350 at 4224. 2.5 and M56 694 everywhere, which a naturally aspirated engine never reaches in one step. [bin: 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0OI2N] There is a throttle speed trigger too, `id_tps_grd_iga_tra_knk`. [xdf450: id_tps_grd_iga_tra_knk]
- Seen as a dip in spark in the first tenths after tip-in. Do not chase it in the base map.

## Reference spark

`ip_iga_ref__n__maf` is the spark for which `ip_tqi_ref__n__maf` holds. It is not a limit and not a target. Its parts: [torque-throttle.md](torque-throttle.md#reference-spark-and-the-torque-model).

- Mostly above RON98 on the B30 and 2.5. On M56 it is above in only 154 of 320 cells. [bin: 4570LO00S0OI2N] C images at 3500 rpm, 500 mg/stk: 34.9 against 23.6. L/N: 26.1 against 22.9. [bin: 4560BO00S0CA2R, 4560BO00S0LA2B] The C and 45.1 B30 images also hold large overlap corrections in `ip_iga_ref_vvt__n__maf` (x257), to +40 deg, L/N only to about 8. [bin: 4560BO00S0CA2R, 4570LO00S01J2R, 4560BO00S0LA2B] These are two ways to describe the same engine. Never mix tables from both.
- It shares its load axis with `ip_tqi_ref__n__maf`. Move a breakpoint and the torque model moves. [xdf450: ip_iga_ref__n__maf, ip_tqi_ref__n__maf]
- After a spark change leave it alone, unless you raise the base above it over a wide range. Then efficiency is capped at 1 and the model misses torque.

## Minimum spark

| Item | Used in |
| --- | --- |
| `ip_iga_min_n_maf` | normal running |
| `ip_iga_min_n_maf_ext` | torque reduction from outside [assumed: the suffix / gear shift log] |
| `ip_iga_min_n_maf_pu` | trailing throttle, before the fuel cut |

[xdf450: ip_iga_min_n_maf, ip_iga_min_n_maf_ext, ip_iga_min_n_maf_pu]

- B30 L/N, normal: -12 to -16 at 320 rpm, -5 to -16 at 1600, +13.5 to 0 at 5600 rpm from light to high load. B and K images at the same points: -21 to -24, -12 to -17, +20 to +13. [bin: 4560BO00S0LA2B, 4560BO00S0KA2B]
- The three tables share both axes with `ip_iga_dif_min_delta` and their coolant factors `ip_fac_iga_min_tco`, `ip_fac_iga_min_tco_ext` and `ip_fac_iga_min_tco_pu`. The factors show the load axis x257. [xdf450: ip_iga_min_n_maf, ip_fac_iga_min_tco, ip_fac_iga_min_tco_ext, ip_fac_iga_min_tco_pu]
- A colder engine and the first cycles after start raise the minimum: `ip_iga_dif_min_tco`, `ip_iga_dif_min_cyc_mt`, `ip_iga_dif_min_cyc_at`, `ip_iga_dif_min_cyc_amp_mt`. `ip_iga_dif_min_cyc_at` alone holds 38.6 deg at -30 C and 13.5 at 90 C in the first cycles, `ip_iga_dif_min_cyc_mt` 20.3 and 8.3. Both end at 0 after 60 cycles. So there is little spark reserve in the first seconds. The definition describes `_at` as manual and `_mt` as automatic, the reverse of the names: change both. [xdf450: ip_iga_dif_min_tco, ip_iga_dif_min_cyc_mt, ip_iga_dif_min_cyc_at, ip_iga_dif_min_cyc_amp_mt; bin: 4560BO00S0LA2B]

Exhaust temperature protection:

- `ip_iga_dif_min_teg__teg` limits retard by modelled exhaust temperature. B30: no limit to 800 C, -40 deg at 900, -20 at 950. 2.5: no limit to 860, -20 at 880, 0 at 910. [bin: 4560BO00S0LA2B, 4560BO00S0BA2O]
- `c_teg_max_iga` 865 C (hysteresis 35) on 3.0 and M56, 890 (25) on 2.5: highest temperature for retard control. [xdf450: c_teg_max_iga, c_teg_max_iga_hys; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N]
- With hot exhaust the ECU has less spark to give away. Torque reduction then needs fuel cut or throttle. A rough shift only when hot has its reason here.
- The first 13 breakpoints of the M56 axis are 0 to 0.56 C, an unfinished axis. Only 800, 850 and 900 matter. [bin: 4570LO00S0OI2N]

## Start and catalyst heating

- `ip_iga_st_bas`: 7 deg at 80 rpm and -30 C, 17 at 920 rpm. At 90 C -2.3 and +2.3. Nearly equal in all images. [bin: 4560BO00S0LA2B, 4570LO00S01J2R, 4570LO00S0OI2N] `lc_iga_st_ena` = 1 switches the separate start spark on. [xdf450: lc_iga_st_ena]
- Kickback on a high compression engine or a slow starter: lower the 80 to 320 rpm rows by a few degrees.
- Heating at idle: `ip_iga_ch_cold_is` about -11 to -17 deg around 900 rpm, `ip_iga_ch_hot_is` -4 to -10. [bin: 4560BO00S0LA2B, 4570LO00S01J2R, 4570LO00S0OI2N] With the alternator on, `ip_iga_ch_cold_is_alter` and `ip_iga_ch_hot_is_alter` hold instead: change the pairs together. [xdf450: ip_iga_ch_cold_is_alter, ip_iga_ch_hot_is_alter] A value of 60 (54 in the A images) in the part load tables means "no heating here".
- Duration by start temperature and mileage: `ip_t_ch_tq_add_is`, `ip_t_ch_tq_add`, 45 to 215 s in the L/N images, longer with mileage. 0 for starts at -12 C and below. [xdf450: ip_t_ch_tq_add_is, ip_t_ch_tq_add; bin: 4560BO00S0LA2B]
- A variant without catalyst has its own times, `ip_t_ch_tq_add_is_wout_cat` and `ip_t_ch_tq_add_wout_cat`. In 4570LO they are 0. In 4560BO they hold **800 to 815 s** for starts at 17 to 33 C. [bin: 4570LO00S01J2R, 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0BA2O] So `c_conf_cat` 0 on an MS45.0 can bring 13 minutes of late spark. [assumed: `c_conf_cat` selects this variant / log spark after a start at 20 C]
- Heating off: set `ip_t_ch_tq_add`, `ip_t_ch_tq_add_is`, `ip_t_ch_n_sp_is` (idle speed) and `ip_t_ch_ivvt` (cams) to 0. [wiki: Siemens MS45#Cat Delete] On MS45.0 also the two `_wout_cat` tables. Leave the angle tables.

## Overrun

- The spark of the last seconds before the cut is held by `ip_iga_min_n_maf_pu`, and `c_iga_min_puc_lgrd` and `ip_t_iga_min_puc` set how fast it falls there. [xdf450: c_iga_min_puc_lgrd, ip_t_iga_min_puc]
- Pops: the wiki retards the 50 and 75 mg/stk columns (100 with boost) of both RON maps and delays the fuel cut. [wiki: Siemens MS45#Exhaust Pop Modifications] The same cells are used at idle and light cruise. Leave the rows below 1500 rpm alone, or idle gets soft.
- The minimum table stops the retard. At 1600 rpm and 76 mg/stk the trailing throttle table allows -8.6 in the L/N images, -14.8 in C, about -13 in A and B, -4.8 in K and the 45.1 B25, -5.3 in the 45.1 B30. [bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0AA2O, 4560BO00S0BA2O, 4560BO00S0KA2B, 4570LO00S05J2R, 4570LO00S01J2R]
- The cut itself: [limits.md](limits.md#overrun-fuel-cut).

## Dwell and multispark

- `ip_td__vb`, equal in all images: 5.8 ms at 8 V, 3.9 at 10, 2.9 at 12, 2.4 at 14, 2.0 at 16. [bin: 4560BO00S0*, 4570LO00S0*] There is no rpm axis, so nothing shortens dwell at high speed in this table.
- Other coils: replace the row with the maker's values. Log battery voltage at full load first. [adx: BATTERYVOLTAGE]
- Multispark at start and idle: `ip_nr_mpl_st`, `ip_nr_mpl_is` by coolant, up to 6 sparks from about -10 C coolant upward, at start from about 10 C, below `c_n_max_ign_mpl` 2016 rpm and 16 V. [xdf450: ip_nr_mpl_st, ip_nr_mpl_is, c_n_max_ign_mpl, c_vb_max_mpl; bin: 4560BO00S0LA2B] Its dwell table `ip_td_mpl` has a voltage axis that shows 22 to 91 V, a scaling fault: it is the same axis in the file as that of `ip_td__vb`, 6 to 25 V. Move a breakpoint and both tables move. [xdf450: ip_td_mpl, ip_td__vb]
- Coils that cannot take short repeats: both counts to 0.
- Trim per cylinder: `c_iga_as` for all, `c_iga_as_cyl[0]` to `c_iga_as_cyl[5]`, stock 0. [xdf450: c_iga_as, c_iga_as_cyl*] The definition calls them "spark retard", so a positive number may take spark out. Index 0 to 5 is firing order or cylinder number, not documented. Test sign and cylinder with 5 deg at idle before you use it.

## Setting spark on a dyno

1. Learned position out of the way: RON98 copied into RON91, adaptations cleared.
2. Set the B30 overlap offsets into your calculation, or hold the cams fixed while mapping.
3. Same intake air and coolant temperature for every run.
4. Steady load cells first, 2 deg steps. Stop at best torque or 2 to 3 deg before knock.
5. Then full pulls. Compare commanded spark with your map: the difference is temperature, overlap, knock or load step.
6. Build RON91 and `ip_iga_bas__n__maf` from the result, with your margin.

The numbers in these steps are dyno practice, not from the sources.

## What differs between images

- ZHP uses the same spark as the normal 45.1 B30. The extra rpm runs on the last row, 6500. [bin: 4570LO00S01J2R, 4570LO00S03J2R]
- Files `01R2R` and `03R2R` have their own RON maps: same load axis, one rpm breakpoint at 4300 instead of 4500, other cells from 3000 to 6000 rpm. They hold less spark, mostly at 300 to 600 mg/stk between 3900 and 4800 rpm. At 4100 rpm RON98 is up to 3 deg lower, RON91 up to 2.6. The knock learning items differ too. [bin: 4570LO00S01R2R, 4570LO00S03R2R, 4570LO00S01J2R] They look like a later revision. [assumed: knock items changed together / the software history of the maker]
- B, K and 45.1 B25 have the same RON91 map and the same axes. RON98 differs: the 45.1 B25 is up to 2 deg lower from 1600 to 2500 rpm at 130 to 380 mg/stk, the K images are up to 12 deg lower below 1500 rpm from 250 mg/stk. [bin: 4560BO00S0BA2O, 4560BO00S0KA2B, 4570LO00S05J2R]
- `ip_iga_bas_lamb__lamb_sp` adds spark by lambda target. It is 0 except in the C images (-0.75 rich, +0.75 at 1.1) and M56 (-1.1 rich, +3 at 1.05, +21 at 1.4). [xdf450: ip_iga_bas_lamb__lamb_sp; bin: 4560BO00S0CA2R, 4570LO00S0OI2N]

## What a log shows

- Ignition timing for cylinder 1 only. [adx: IGNITIONTIMING] Knock on another cylinder is not in it. Use the six knock voltages.
- Spark below the map: check in this order: intake temperature, overlap offset (B30), load-step retard, knock, learned position, torque reduction.
- The same deficit in every run at low rpm, none above 4500: learned position toward RON91.
- Deficit that starts in one spot and fades slowly with rpm: a knock event.
- Spark off the RON maps for a whole run with a VANOS code stored: the fault map is active. At light load it is usually higher, at high load lower or equal.

## Flaws to look for

- `ip_iga_bas__n__maf` left stock on a boosted engine.
- RON91 equal to or above RON98 at high load in a delivered file. At light load and low rpm stock has a few such cells.
- One RON map stretched by editing the axis. The other tables on that axis moved with it.
- B25 file with B30 spark, overlap offsets still 0.
- Knock steps, threshold factors or `ip_maf_min_knk__n__tco` changed to hide knock.
- `ip_iga_ref__n__maf` overwritten with the base map: idle reserve and shift torque go wrong.
- Spark cells above 60 or a step of more than 5 deg between neighbours outside the 600 to 1500 rpm area.
