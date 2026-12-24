# BMW MS43: engine load

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and limits
- MAF voltage to kg/h
- The four load signals
- Injection load
- Ignition load
- VANOS load
- MAF failsafe and Alpha/N
- Where load clips
- MAF range hacks
- Extended load binary
- What else moves with a rescale
- Forced induction on the MAF code
- Stock differences
- MS42 and MS43X001
- What a log shows
- Flaws to look for

Holds for stock 430069 unless a section says otherwise. B30, B25 and B22 below mean the factory E46 M54 EU4 LHD images. TU28 means the M52TUB28 430069 image, which the MS4X team built from MS42 and an early MS45.0 prototype. E39 and Z3 images are 430066 calibrations they ported. Do not call those three "factory 430069" [repo: ms4x-net/ms43/firmware/README.MD].

## Units and limits

Load is air mass per intake stroke, in mg/stk. For six cylinders:

```
mg/stk = kg/h x 5555.6 / rpm        kg/h = mg/stk x rpm / 5555.6
```

Derived: 1 kg/h is 1,000,000 mg per 60 min, and there are 3 intake strokes per revolution. The formula does not depend on displacement.

| Limit | Value | Comes from |
| --- | --- | --- |
| 16-bit load items | 1389 mg/stk | factor 0.021194781 [xdf43: ldpm_maf_8, ip_maf_vo_1__map__n] |
| 8-bit load axes and tables | 1389 mg/stk, step 5.447 | factor 5.4470588 [xdf43: ldpm_maf_5, ip_maf_min_knk__n__tco] |
| MAF table | 1024 kg/h | 16 bit, 0.015625 kg/h per count [xdf43: id_maf_tab__v_maf] |

The axes of the main fuel, spark and cam maps are 16 bit and take any value. Those of the knock, warm-up and manifold volume tables are 8 bit, so typed values snap to 5.447 mg/stk steps [xdf43: ldpm_maf_8, ldpm_maf_iga_2, ldpm_maf_ivvt_2, ldpm_maf_5, ldpm_maf_9, ldpm_maf_mes_1].

| MAF flow | 3000 rpm | 4000 | 5000 | 6000 | 6500 |
| --- | --- | --- | --- | --- | --- |
| 600 kg/h | 1111 | 833 | 667 | 556 | 513 |
| 800 kg/h | 1481 | 1111 | 889 | 741 | 684 |
| 1024 kg/h | 1896 | 1422 | 1138 | 948 | 875 |

The two limits meet at about 4096 rpm. Below it the 1389 mg/stk limit comes first. Above it the 1024 kg/h limit comes first. So a small fast-spooling turbo needs more load range, and a big one at high rpm needs more MAF range.

## MAF voltage to kg/h

- One table, two views. `id_maf_tab__v_maf` is 256x1 with a voltage axis. `id_maf_tab__v_maf_1__v_maf_2` is 16x16 without one. Both read the same bytes, so edit one only [xdf43: id_maf_tab__v_maf, id_maf_tab__v_maf_1__v_maf_2]. The wiki calls the first one `id_maf_tab`. That name exists only in the MS42 definition [wiki: Siemens MS43#Mass Air Flow Sensor; xdf42: id_maf_tab].
- The ECU cuts the 10-bit ADC value to 8 bits and looks the cell up without interpolation [wiki: Siemens MS43#MAF Sensor Scalar Adjustments]. One cell is about 19.6 mV of a 0 to 5 V input. Steps between cells are real steps in load, so a rough curve makes rough load.
- **Definition trap.** `id_saf_tab__v_saf`, the secondary air MAF curve, points at the main MAF table (0x70EC6) in the 430069 v1.16 and extended load definitions. Writing it overwrites the MAF scalar. The real secondary air table is at 0x710C6, item `id_saf_tab__v_saf_1__v_saf_2` [xdf43: id_saf_tab__v_saf, id_saf_tab__v_saf_1__v_saf_2; xdf43ext: id_saf_tab__v_saf]. That sensor was never used in production [wiki: Siemens MS43#Mass Air Flow Sensor].

| Cell (of 0 to 255) | B30 kg/h | B25, B22, TU28 kg/h |
| --- | --- | --- |
| 128 (about 2.5 V) | 127.0 | 99.5 |
| 200 (about 3.9 V) | 434.2 | 332.9 |
| 225 (about 4.4 V) | 662.8 | 495.2 |
| 255 | 1024 | 777.9 |

Caption: stock scalars [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M52TUB28_EU4_LHD].

- The B30 meter is a larger tube. A B25 car with a B30 meter and the B25 table reads about 22 to 25 % low in the middle and upper range (99.5/127.0 at cell 128, 495.2/662.8 at cell 225). Load falls with it, so fuel is lean and spark is high.
- The E53 and E39 B30 scalars differ from the E46 B30 by about 1 to 2 % (655.8 and 657.0 against 662.8 at cell 225). Move the scalar together with the housing it came from [bin: MS43_MS430069_E53_M54B30_EU4, MS43_MS430069_E39_M54B30_EU4_LHD].
- Pasteable curves for the Audi S4 (0280218038), Audi RS4 (0280218067), M54B30, N52 and HPX meters are on [wiki: Aftermarket Upgrade Sensor Data#Mass Air Flow Sensors]. The RS4 meter measures up to 1800 kg/h and needs a stable 5 V reference on its pin 4, for example from X60003 pin 7 [wiki: Audi RS4 MAF Sensor Conversion].
- Fuel trims plotted against MAF voltage show the error of the curve in the closed-loop area [wiki: Siemens MS43#MAF Sensor Scalar Adjustments]. Correct the curve when the error follows voltage. Correct the injection map when it follows rpm and load. See [lambda.md](lambda.md).

Input diagnosis:

| Item | B30 | B25, B22, TU28 |
| --- | --- | --- |
| `c_maf_max_diag` | 890 kg/h | 750 |
| `c_maf_min_diag` | 4 kg/h | 4 |
| `c_n_min_maf_diag` | 1600 rpm | 1600 |
| `c_thr_min_maf_diag` | 11.25 deg TPS | 11.25 |

Caption: [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M52TUB28_EU4_LHD]. The wiki calls the first two load or voltage thresholds. The definition says kg/h, and the values only make sense as kg/h [xdf43: c_maf_max_diag, c_maf_min_diag].

A reading above `c_maf_max_diag` sets a MAF fault and switches to the failsafe table [wiki: Siemens MS43#Input Monitoring]. On a B30 that is 890 kg/h: a boosted engine loses its MAF signal there, before the 1024 limit. Raise it above the highest flow you expect. The wiki uses 1800 with the RS4 meter [wiki: Audi RS4 MAF Sensor Conversion].

A reading below `c_maf_min_diag` does the same: MAF fault (short to ground) and load from `ip_maf_1_diag__n__tps_av` [wiki: Siemens MS43#Input Monitoring]. The usual reasons are a dead signal wire or a zeroed curve. `c_n_min_maf_diag` and `c_thr_min_maf_diag` set the least rpm and throttle for the check [xdf43: c_n_min_maf_diag, c_thr_min_maf_diag]. Below them, so at idle, expect no fault and the low reading used as it is: almost no load and almost no fuel [assumed: from the two descriptions; whether they gate both ends is not sourced / unplug the MAF and log LOADMG/STK]. A curve at 0 kg/h everywhere is often the [secondary air view](sensors.md#secondary-air-table-that-points-at-the-maf-table) edited by mistake.

## The four load signals

| Signal | Wiki name | Used for | Log channel |
| --- | --- | --- | --- |
| Measured | maf_mes | raw MAF load, input of the others | `[adx43: LOADMG/STK]` |
| Injection | maf_ti | injection maps, VANOS fault fuel | `[adx43: ENGINELOADTI]` |
| Ignition | maf_iga | ignition maps | `[adx43: ENGINELOADIGA]` |
| VANOS | maf_ivvt | cam setpoint maps | `[adx43: ENGINELOADIVVT]` |

Caption: [wiki: Siemens MS43#Engine Load]. There is also a moving mean, `[adx43: ENGINELOADMMV]`, used by overrun delay and other tables with `maf_mmv` in the name.

They differ in transients and at high load. Put the matching signal on the axis of a histogram or you correct the wrong cells.

## Injection load

This is a speed-density calculation fed by the MAF [wiki: Siemens MS43#Injection Load]:

1. Air into the manifold is the measured load. Air out is what the VO tables say the engine takes. The difference fills or empties the manifold volume, which gives a calculated manifold pressure.
2. Effective volume comes from `ip_vol_im__n__maf_mes` (rising load), `ip_vol_im_neg__n__maf_mes` (falling), and the pair for idle, trailing throttle and overrun cut, `ip_vol_im_is__n__maf_mes`, `ip_vol_im_neg_is__n__maf_mes`. The B30 rising-load table runs from about 5.2 to 9.0 dm3, the falling-load table from 5.9 to 14.0 [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
3. `ip_nr_ip_maf__vo` turns valve overlap into a table number from 1 to 8. The ECU interpolates between the two nearest tables.
4. `ip_maf_vo_1__map__n` to `ip_maf_vo_8__map__n` return mg/stk from pressure and rpm. **Here rpm is the x axis and pressure in hPa the y axis**, the other way round from the injection maps [xdf43: ip_maf_vo_1__map__n].
5. The result is multiplied by `ip_maf_tco_cor__tco`: 1.188 at -30 C to 1.0 at 95 C in the B30 [bin: MS43_MS430069_E46_M54B30_EU4_LHD].

In steady state the loop settles where air out equals air in, so maf_ti follows the MAF and a VO error shows up as a wrong calculated pressure, not as a wrong load. In a transient the VO tables and volumes decide the load. This stops being true at the top of the table, see [Where load clips](#where-load-clips) [assumed: follows from the wiki's description of the loop / log ENGINELOADTI against LOADMG/STK in steady state].

| Image | Overlap axis of `ip_nr_ip_maf__vo` | Pressure axis `ldpm_map_1`, last rows | Highest cell of the 8 tables |
| --- | --- | --- | --- |
| B30 | 3 to 67.88 | 900, 1050, 1250 hPa | 902 mg/stk |
| B25 | 3 to 67.88 | 933, 1100, 1300 hPa | 667 |
| B22 | 3 to 67.88 | 900, 1000, 1200 hPa | 554 |

Caption: [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD]. All eight tables share `ldpm_map_1` and `ldpm_n_32_10`. One axis edit re-scales all of them.

A cam or VANOS setpoint change moves the engine to another VO table. After it, the tables in use must describe the new filling, or transients go lean or rich. See [vanos.md](vanos.md).

For an M50 or similar manifold the wiki suggests the intake volume tables of the Alpina B3S as a closer start [wiki: Siemens MS43#Extending VO Tables For Forced Induction].

## Ignition load

The ECU uses maf_ti, or a filtered MAF load when that is higher [wiki: Siemens MS43#Ignition Load]:

- maf_ign moves toward maf_mes by the factor in `ip_maf_ign_crlc__n__maf_mes` each cycle.
- It takes over when it exceeds maf_ti by `c_maf_iga_hys`, stock 30 mg/stk. It hands back below maf_ti plus `c_maf_iga_pas`, stock 20 [bin: MS43_MS430069_E46_M54B30_EU4_LHD].

Effect: when maf_ti is stuck at the top of the VO tables, spark still follows the MAF. Fuel and spark then sit at different loads. The engine is lean but its timing looks right.

## VANOS load

maf_ivvt is a blend of the measured load and the failsafe table [wiki: Siemens MS43#VANOS Load]. `ip_fac_maf_sub_ivvt__maf_sub_diag` is the weight of the MAF, `ip_crlc_maf_ivvt__n__maf_sub_diag` the filter.

| Failsafe table load | 125 | 223 | 272 | 327 | 376 | 425 mg/stk |
| --- | --- | --- | --- | --- | --- | --- |
| MAF weight, B30, B25 | 0.996 | 0.977 | 0.926 | 0.773 | 0.500 | 0.074 |

Caption: [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD]. The B22 holds 0.996 to about 300 and reaches 0 at 349 [bin: MS43_MS430069_E46_M54B22_EU4_LHD].

So at high part load the cams follow `ip_maf_1_diag__n__tps_av`, not the meter. An engine with more air and a stock failsafe table reads the wrong column of the cam maps. In full load the cams use rpm-only tables, and this does not matter there.

## MAF failsafe and Alpha/N

- `ip_maf_1_diag__n__tps_av` gives load from throttle angle (x) and rpm (y). It has three jobs: load after a MAF fault, the VANOS load above, and MAF plausibility [wiki: Siemens MS43#Failsafe Mode].
- Highest cells: B30 550 mg/stk, B25 511, B22 406 [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD].
- `ip_maf_2_diag__n` is rpm-only. B30 71 to 142 mg/stk, enough to limp [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. It is used when MAF and throttle signal both fail [xdf43: ip_maf_2_diag__n].
- To fill the table, log measured load, rpm and throttle angle, and build a histogram [wiki: Siemens MS43#Failsafe Mode]. The wiki text says to log the accelerator pedal. The axis is throttle position, so log `[adx43: TPS]`. Carry the result into the monitor copy `ip_maf_sub_mon` (8x8, own axes) [xdf43: ip_maf_sub_mon].
- `[patch43: Alpha/N]` makes the ECU run on this table. The table knows neither altitude nor intake temperature. Boost does not appear in it at all: same throttle, same rpm, same load at 0 and 1 bar.

## Where load clips

Five ceilings, in the order a boosted stock B30 file usually meets them:

| Ceiling | B30 value | Sign in a log |
| --- | --- | --- |
| End of map axes | injection 700 mg/stk, knock 539, VANOS 600 | load rises, pulse width does not |
| Last VO row | 712 to 773 mg/stk at 6016 rpm, 902 at most | ENGINELOADTI flat or falling, LOADMG/STK still rising, MAPCALCULATED flat at 1250 hPa |
| MAF diagnosis | 890 kg/h | MAF fault, load jumps to the failsafe table |
| MAF table | 1024 kg/h | MAF flat at 1024 |
| Load variable | 1389 mg/stk | LOADMG/STK flat at 1389 |

Caption: [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. Map lookups hold the last column past the end of an axis [assumed: normal table behaviour / log pulse width above 700 mg/stk].

The second row is the "lean wall" of MAF-based boost builds [wiki: Siemens MS43#Engine Load]. In the stock B30 the last row falls toward high rpm (table 1: 812 mg/stk at 4992 rpm, 740 at 6016), so on the wall injection load drops while rpm rises. The highest cells of the eight tables are 612 to 667 mg/stk in a B25 and 520 to 554 in a B22, so their files need the VO rework earlier.

## MAF range hacks

Both change two program bytes and leave the load limit at 1389.

| Range | Bytes 0x3B4C3 and 0x3B4E7 | Table factor | View table in |
| --- | --- | --- | --- |
| 1024 (stock) | 4E | 0.015625 | `id_maf_tab__v_maf` |
| 2048 | 3E | 0.03125 | `[patch43: id_maf_tab__v_maf (2048kg/h)]` |
| 4096 | 2E | 0.0625 | `[patch43: id_maf_tab__v_maf (4096kg/h)]` |

Caption: [patch43: MAF Sensor Hack 2048kg/h, MAF Sensor Hack 4096kg/h]. Offsets for other software versions are on [wiki: 2048kg h MAF Sensor Switch]. The stock 4E was read at both offsets in the image [bin: MS43_MS430069_E46_M54B30_EU4_LHD].

Order of work:

1. Apply the patch in the full 512 KB file. It is program code, so the program checksum changes. See [flashing.md](flashing.md).
2. Halve (2048) or quarter (4096) the raw MAF table. The patch does not do it. With the patch and old raw bytes the ECU reads 2 or 4 times the real flow.
3. Always view the table through the matching patchlist item. The stock item shows half or a quarter of the real value.
4. Enter the new sensor curve, then raise `c_maf_max_diag`.

Resolution drops to 0.031 or 0.0625 kg/h per count. That is far below the sensor noise [assumed: 0.06 kg/h against a few kg/h of scatter in a log]. Prefer 2048 for its history: the wiki calls it extensively tested and lists its offsets for more versions [wiki: Siemens MS43#MAF Sensor Scalar Adjustments, 2048kg h MAF Sensor Switch]. There is no accuracy reason.

## Extended load binary

- A separate full image with the load limit at 2778 mg/stk, for the E46 M54B30 EU4 LHD only. The 2048 kg/h hack is already in it. It needs its own XDF and ADX [wiki: Siemens MS43 Extended Load Limit].
- Load factors double: 0.04239 and 10.894 [xdf43ext: ldpm_maf_8, ldpm_maf_5]. 152 items have a changed factor. A stock calibration flashed onto this program puts every load breakpoint at twice its value, and nothing checks for it [wiki: Siemens MS43 Extended Load Limit].
- Copy values as mg/stk through both definitions. Never copy raw bytes or hex.
- The MAF item in its v1.16 XDF still has factor 0.015625 [xdf43ext: id_maf_tab__v_maf]. The program has the 2048 hack, so that view shows half the real flow. Set the factor to 0.03125 before editing [assumed: from the wiki statement and the patchlist's 3E base byte / compare logged kg/h with the table].
- Its patchlist offers only the 4096 hack. The second byte is at 0x3B4E3 there, not 0x3B4E7. Use the patchlist made for this image.

## What else moves with a rescale

After stretching the load range check every item below. Shared axes first, because one edit moves several maps.

| Item | Why |
| --- | --- |
| `ldpm_maf_8` | axis of four part-load injection maps and `ip_tib__n__maf` |
| `ldpm_maf_iga_2` | axis of `ip_iga_ron_91_pl_ivvt__n__maf`, `ip_iga_ron_98_pl_ivvt__n__maf`, `ip_iga_tco_1_pl_ivvt__n__maf` |
| `ldpm_maf_iga_1` | axis of `ip_iga_optm_tco_1__n__maf`, `ip_iga_optm_tco_2__n__maf`, `ip_igab__n__maf` |
| `ldpm_maf_ivvt_2` | axis of four part-load cam maps |
| `ldpm_maf_5` | knock windows and noise factors, ends at 539 mg/stk in the B30 |
| `ldpm_map_1` and the eight VO tables | the injection load ceiling |
| `ip_vol_im__n__maf_mes` and the three others | manifold model |
| `ip_tqi_maf__n__maf` | load to torque. Left at stock, the torque model limits or misreports. See [torque-throttle.md](torque-throttle.md) |
| `ip_maf_1_diag__n__tps_av`, `ip_maf_sub_mon*` | failsafe table and its monitoring copy |
| `id_vim_pl__n_vim__maf` | DISA switching in part load |
| `ip_maf_min_cop__n__iga_dif`, `ldpm_maf_11` | catalyst protection threshold, and the load axis of its ten enrichment tables (ends at 599 in the B30), see [fuel.md](fuel.md) |
| `ldp_maf__iga_maf_n`, `ldp_maf_iga__iga_tra_knk` | axes of heat retard and transient knock retard, end at 501 and 425 in the B30, see [ignition.md](ignition.md) |
| `ldp_maf__iga_ref_mon`, `ldp_maf__iga_ref_mon2`, `ldp_maf__tqi_ref_mon`, `ldp_maf__tqi_ref_mon2` | axes of the monitoring copies of spark and torque |

Caption: [xdf43: ldpm_maf_8, ldpm_maf_iga_1, ldpm_maf_iga_2, ldpm_maf_ivvt_2, ldpm_maf_5, ldpm_map_1, ip_tqi_maf__n__maf, ip_maf_sub_mon*, id_vim_pl__n_vim__maf, ip_maf_min_cop__n__iga_dif, ldpm_maf_11, ldp_maf__iga_maf_n, ldp_maf_iga__iga_tra_knk, ldp_maf__iga_ref_mon*, ldp_maf__tqi_ref_mon*; bin: MS43_MS430069_E46_M54B30_EU4_LHD].

Changing an axis does not re-interpolate the cells. Resample every map on that axis in the same step.

A scaling trick to avoid: entering half the real flow in the MAF table to stay under 1389 mg/stk. Torque, cam, knock and spark items all read load, so all of them must be halved too.

## Forced induction on the MAF code

1. Stretch `ldpm_map_1`. It is 16 bit and goes far beyond any boost pressure [xdf43: ldpm_map_1]. Target is planned pressure plus headroom. The wiki example uses 1500 hPa plus 500 [wiki: Siemens MS43#Extending VO Tables For Forced Induction].
2. Make room by dropping a row at the bottom. The wiki authors never logged less than about 150 hPa in use [wiki: Siemens MS43#Extending VO Tables For Forced Induction].
3. Extrapolate the new rows from the last two rows of all eight tables. Above 1000 hPa filling rises almost linearly with pressure [wiki: Siemens MS43#Extending VO Tables For Forced Induction].
4. Extend the injection and ignition axes to the load you expect.
5. Check calculated pressure against a real MAP sensor in a log.

More in [forced-induction.md](forced-induction.md).

## Stock differences

- A stock M54B30 reaches about 600 mg/stk and 630 kg/h in cold air [wiki: Siemens MS43#MAF Sensor Scalar Adjustments].
- Last column of the injection maps: B30 700, B25 600, B22 550, TU28 625 mg/stk [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M52TUB28_EU4_LHD]. A cam or manifold build on a B25 file runs off the axis first.
- Axes differ between engines. Pasting a B30 map into a B25 file without its axis shifts every cell.

## MS42 and MS43X001

- MS42 0110C6 has the same 1389 mg/stk and 1024 kg/h limits and the same VO method. Item names differ in places. See [ms42.md](ms42.md) [xdf42: id_maf_tab, ip_maf_vo_*].
- MS43X001 replaces the VO tables with VE tables, can take load from a MAP sensor, and doubles the load factors. Its MAF table is in the 4096 kg/h scale [xdf43x: ip_map_ve_1__map__n, c_conf_load, id_maf_tab__v_maf, ldpm_maf_8]. Move load values as mg/stk, never as raw bytes. See [ms43x.md](ms43x.md).

## What a log shows

| Pattern | Reading |
| --- | --- |
| ENGINELOADTI flat or falling, LOADMG/STK rising, pulse width flat, MAPCALCULATED constant at the last `ldpm_map_1` value | top of the VO tables |
| All loads about half the usual value, tables end at half the usual load | extended load image read with the normal definition or ADX. Change the definition, not the file: [software.md](software.md#loads-read-half-or-double) |
| MAF flat at 1024 or 777.9 kg/h | meter range or last table cell reached |
| Load jumps to a smooth value that follows the throttle | MAF fault, failsafe table active |
| MAPCALCULATED above ambient at full throttle on an NA engine | VO tables too low for the engine, or MAF reads high |
| MAPCALCULATED far below ambient at full throttle | intake restriction, VO tables too high, or MAF reads low |
| ENGINELOADIGA above ENGINELOADTI by 30 or more in steady state | maf_ti is clipped or the manifold model is wrong |

Caption: channels [adx43: MAPCALCULATED, ENGINELOADTI, ENGINELOADIGA, LOADMG/STK, MAF]; readings are [assumed: from the load path above / confirm with a MAP sensor and wideband].

Proof for the VO ceiling: compare two ratios at several rpm of the pull, LOADMG/STK / ENGINELOADTI and measured lambda / commanded lambda, 1 / (1 + `ip_ti_fl__n`). If both leave 1.00 at the same rpm and grow alike, the engine gets the right fuel for the wrong load. Then the repair is `ldpm_map_1` with all eight VO tables. Injectors and pump are not the cause, and more `ip_ti_fl__n` fits only this one boost level because it knows rpm only. If the loads agree and lambda alone drifts, look at duty and fuel pressure [assumed: from the fuel path / both ratios back at 1.00 after the change].

## Flaws to look for

- `c_maf_max_diag` still 890 (B30) or 750 (B25, B22) with more airflow planned.
- 2048 patch bytes set but the raw MAF table unchanged, or the table edited through the stock item.
- VO tables stock while the injection map axis goes to 1000 mg/stk or more. The new columns are never reached.
- An axis edited and only some of its maps resampled.
- B25 or B22 file with a B30 meter, or the reverse.
- Failsafe table stock on a cam or boost build: wrong VANOS columns even without a MAF fault.
- Stock partial on the extended load program, or a stock XDF used to read that image.
- Alpha/N patch active on a boosted engine.
