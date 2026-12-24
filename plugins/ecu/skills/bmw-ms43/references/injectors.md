# BMW MS43: injectors

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Dead time: which scale is right
- What to enter with each definition
- Which scale a published table is in
- Minimum time
- Rescaling step by step
- Full item list for a rescale
- Worked example
- Consumption gauge
- Fine tuning after the change
- Injector data
- MS42 and MS43X001
- What a log shows
- Flaws to look for

Holds for stock 430069 unless a section says otherwise. B30, B25 and B22 mean the factory E46 M54 EU4 LHD images [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD].

## Dead time: which scale is right

`ip_ti_add_dly__vb` is one byte per voltage point. Its axis `ldpm_vb_1` is also the axis of the coil dwell tables. The definitions disagree on what a count is worth:

| Source | ms per count | Highest value |
| --- | --- | --- |
| Stock definitions v1.16, 430037 to 430069, and extended load | 0.042667 | 10.88 |
| MS43X001 definition | 0.032 | 8.16 |
| MS42 0110C6 definition | 0.032 | 8.16 |
| Wiki text, "correct conversion factor" | 0.032 | 8.16 |

Caption: [xdf43: ip_ti_add_dly__vb; xdf37: ip_ti_add_dly__vb; xdf43ext: ip_ti_add_dly__vb; xdf43x: ip_ti_add_dly__vb; xdf42: ip_ti_add_dly__vb; wiki: Fuel Injector Deadtimes].

The stored bytes are the same in 430069 and MS43X001. Only the display differs:

| Volts | 6 | 8 | 10 | 12 | 14 | 16 | 25 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B30 raw counts | 104 | 44 | 27 | 18 | 12 | 8 | 1 |
| at 0.042667 ms | 4.437 | 1.877 | 1.152 | 0.768 | 0.512 | 0.341 | 0.043 |
| at 0.032 ms | 3.328 | 1.408 | 0.864 | 0.576 | 0.384 | 0.256 | 0.032 |
| B25, B22 raw counts | 85 | 43 | 28 | 19 | 13 | 9 | 1 |
| at 0.042667 ms | 3.627 | 1.835 | 1.195 | 0.811 | 0.555 | 0.384 | 0.043 |
| MS42 M52TUB25 raw counts | 113 | 57 | 38 | 25 | 17 | 12 | 2 |
| at 0.032 ms | 3.616 | 1.824 | 1.216 | 0.800 | 0.544 | 0.384 | 0.064 |

Caption: [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS42_0110C6_E46_M52TUB25_EU3_LHD]. The 0 V point equals the 6 V point in all of them.

**Conclusion: 0.042667 ms is the likely right scale for MS43, including MS43X001, and 0.032 looks inherited from MS42** [assumed: from the two points below / an oscilloscope on an injector at a known voltage, compared with the logged pulse, would settle it].

- Time base. All other injection times count 0.005333 ms on MS43, also in the MS43X001 definition, and 0.004 ms on MS42 [xdf43: c_ti_min_iv; xdf43x: c_ti_min_iv; xdf42: c_ti_min_iv]. Eight counts are 0.042667 on MS43 and 0.032 on MS42.
- Same curve, other step. The factory B25 counts are 0.75 times the MS42 M52TUB25 counts at every point, within one count. 0.75 is 0.004 / 0.005333. In ms, with each ECU's own step, the two curves agree within 0.021. `c_ti_min_iv` is 0.624 ms in both. That fits one injector type in both engines. With 0.032 on MS43 the same injector would be 25 % faster there for no reason.

What the difference does: at 14 V the stock B30 value is 0.512 or 0.384 ms, 0.13 ms apart. On a 2.5 ms idle pulse that is 5 % fuel. At 11 V it is about 0.24 ms.

## What to enter with each definition

"True ms" means manufacturer or bench data. Column 3 holds if the conclusion above is right.

| Task | Definition with 0.042667 (stock v1.16) | Definition with 0.032 (MS43X001, older stock files) |
| --- | --- | --- |
| Enter true ms | type the value | type 0.75 x the value |
| Read a value as true ms | as shown | shown value x 1.333 |
| Copy from another MS43 or MS43X001 file | copy raw counts | copy raw counts |
| Copy from an MS42 file | copy the ms value | type 0.75 x the ms value |

- Example, 0.80 ms at 14 V: 19 counts either way. The first definition shows 0.811, the second 0.608.
- Simplest fix: change the equation of the item in your copy of the definition to `0.042666667*X`. Then every table on this page needs no conversion. Write the change into the file name, because the next tuner will open your file with the original.
- Typing true ms straight into the 0.032 definition stores a third too much. At 0.80 ms and 14 V that is 25 counts, 1.07 ms real: rich at idle, and lean/rich swings when battery voltage changes.
- If you distrust the conclusion, keep counts. Injectors that ran well on 430069 with certain counts need the same counts on MS43X001.
- Check which equation your definition has before you type. Older 430069 files (v1.15) also use 0.032.

## Which scale a published table is in

Test: divide the 14 V to 6 V values by 0.032 and by 0.042667. Whole numbers for one and not for the other show which editor scale the table went through. 0.128 ms and its multiples fit both. Tables rounded to two decimals need several matching points.

A grid match shows the editor, not the origin. Values read out of an MS43 file through 0.032 need x 1.333. Real data typed into such an editor was only rounded to its grid and is already ms.

| Table on [wiki: Fuel Injector Deadtimes] | Grid | What to do for true ms |
| --- | --- | --- |
| M54B30 | 0.032, all points; equals the stock counts | x 1.333 |
| Alpina B3S 0280156370 | 0.032, all points; read from an ECU file | x 1.333 |
| 0280150945 | 0.032; the M54B30 table rounded to two decimals | do not use. Not data of this injector |
| 0280155968, "official", 3.5 bar | 0.032; its 3 bar column is on no grid | use as it is. Vendor data rounded by an editor |
| 0280155968, community values | 0.032, all points | origin unknown. x 1.333 if found on an MS43, as it is if on an MS42 |
| Lucas 01D030B | 0.032 | origin unknown, same rule |
| 0280158227 | 0.042667 | use as it is |
| DEKA FI114961 | 0.042667 | use as it is |
| DEKA 6900371 | 0.042667, but 0 to 10 V and 25 V are the stock M54B30 counts (104, 44, 27, 1) | only 12, 14 and 16 V are its own. Replace the rest |
| 0280158123, 0280158124, 0280158040, DEKA FI114991, ID1050X | none | use as it is, plain ms data |
| M52TU | two decimals, matches the MS42 image within 0.04 ms | use as it is |

Caption: grid test and comparison with [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS42_0110C6_E46_M52TUB25_EU3_LHD]. The action column is [assumed: it depends on the 0.042667 conclusion and on the origin of each table / bench flow data].

## Minimum time

- `c_ti_min_iv`: B30 0.725 ms, B25 0.624, B22 0.640. Its scale is 0.005333 in both definitions, so there is no conflict here [xdf43: c_ti_min_iv; xdf43x: c_ti_min_iv].
- The wiki calculates it as smallest usable pulse minus dead time at 14 V [wiki: Fuel Injector Deadtimes]. So it is a time without dead time. Dead time in the wrong scale makes this number wrong too.
- The pulse is held at this minimum. Too high with big injectors: light-load and decel cells are rich and lambda control hangs at its lean limit. Too low: the injector does not open the same way each time, and idle lambda scatters.

## Rescaling step by step

1. Flow of both injectors **at the same pressure**. Scale = old flow / new flow. Convert with flow x sqrt(new pressure / old pressure). The rail is at 3.5 bar [wiki: Fuel Injector Deadtimes].
2. Do not mix units or test fluids. For the stock B30 injector use 186 g/min or 272 cm3/min against a flow measured with n-heptane, 254 cm3/min against one measured with gasoline. See [Injector data](#injector-data).
3. Multiply every item in group A of the list below.
4. Replace dead time and minimum time with data of the new injector. Never multiply them.
5. Decide on the injection timing axes in group C.
6. Divide the gauge table by the scale.
7. Leave group D alone.
8. Reset lambda adaptations. Old additive trims are absolute ms.

For a first start you can use the application multipliers `t_ti_as_0` to `t_ti_as_5` instead of steps 3 and 5: factor per cylinder, highest 1.99 [xdf43: t_ti_as_*]. The index is firing order: 0 to 5 are cylinders 1, 5, 3, 6, 2, 4. The wiki numbers them 1 to 6, which are not names in the definition. A small factor on one cylinder moves the lambda of its bank by a third of it, so only a probe or temperature sensor in that runner can confirm it. They do not show in the logged pulse, so set them back to 1.0 when the maps are scaled [wiki: Siemens MS43#Aftermarket Injector Scaling]. If they stay active and the maps are scaled too, the engine gets the factor squared.

## Full item list for a rescale

**A. Multiply by the scale** (pulse widths in ms). Every row, also the ones the wiki list leaves out.

| Item, all x scale | Named in the wiki list |
| --- | --- |
| `ip_ti_tco_1_is_ivvt__n__maf`, `ip_ti_tco_2_is_ivvt__n__maf` | yes |
| `ip_ti_tco_1_pl_ivvt_1__n__maf`, `ip_ti_tco_1_pl_ivvt_2__n__maf`, `ip_ti_tco_2_pl_ivvt_1__n__maf`, `ip_ti_tco_2_pl_ivvt_2__n__maf` | yes |
| `ip_tib__n__maf` | yes |
| `ip_tipr_cst__tco`, `ip_ti_cst__n__tco` | yes |
| `ip_ti_slow_wf_thd_min__tco`, `ip_ti_fast_wf_thd_min__tco` | yes |
| `ip_ti_pvs__pvs__n` | missing there, **scale it too** |
| `ip_ti_lgrd_ast__tco` | missing there, **scale it too** |
| `id_ti_inc_wf__n`, `id_ti_dec_wf__n`, `c_ti_add_wf_tra` (never let a cell become 0) | missing there, **scale it too** |
| `c_ti_ad_add_max`, `c_ti_ad_add_min`, `c_ti_ad_add_mmv_dif` | missing there, **scale it too** |

Caption: [wiki: Siemens MS43#Aftermarket Injector Scaling; xdf43: ip_ti_pvs__pvs__n, ip_ti_lgrd_ast__tco, id_ti_inc_wf__n, id_ti_dec_wf__n, c_ti_add_wf_tra, c_ti_ad_add_*]. The rows missing on the wiki are in ms in the definition, so they shrink with a bigger injector like the rest [assumed: from the unit / tip-in and restart lambda after the change]. The list is complete: it holds every item of the 430069 definition in ms of injection time that is not in group B or C.

Two items are coarse. `id_ti_inc_wf__n` is 1 to 5 counts in stock and `id_ti_dec_wf__n` 1 to 3 in the B30, so a scale of 0.4 rounds most cells to 0. A step of 0 may stop the wall film from following. Keep at least 1 count. `ip_ti_pvs__pvs__n` has one byte with 0.1285 ms per count, stock 7 to 112 counts, so its small cells also round [xdf43: id_ti_inc_wf__n, id_ti_dec_wf__n, ip_ti_pvs__pvs__n; bin: MS43_MS430069_E46_M54B30_EU4_LHD]. That factor is the same on MS42, where it is 32 counts of 0.004 ms. On MS43 it may really be 0.171 [assumed: same pattern as dead time / logged pulse on a pedal step]. Scaling by a ratio is right in either case.

`ip_ti_pvs__pvs__n` is the one that hurts. Left at stock with injectors twice the size, it makes pedal enrichment twice as big: a rich stumble on every tip-in. The same table removes fuel on a closing pedal, so there is also a lean spike on lift [assumed: sign from the wiki's description / lambda on tip-in and lift]. The usual wrong repair is to cut the wall film factors.

The additive trim limits: +-0.5 ms as shown times the scale, so +-0.29 at 0.584. Left at stock they let a trim move the small idle pulse by 30 % or more. **Wider than stock is a sign**: with a dead time table that still holds the stock counts, somebody let the trim cover the missing dead time. Good trims prove nothing in such a file. The unit of this trim is unsettled, see [lambda.md](lambda.md#learned-trims), the ratio is right either way.

**B. Replace** with new injector data: `ip_ti_add_dly__vb`, `c_ti_min_iv`.

**C. Axes and limits in ms**

| Item | Why |
| --- | --- |
| `ldpm_ti_tot_1`, `ldpm_ti_tot_2`, `ldp_ti__soi_st` | pulse axes of the start-of-injection maps, see below |
| `ldp_ti_ad_add_mmv` | axis of the additive trim |
| `c_ti_add_wf_max_sa_diag`, `c_ti_add_wf_min_sa_diag` | diagnosis limits |
| `c_acr_diag_iv_max`, `c_acr_diag_iv_min` | 1.504 and 0.907 ms test pulse limits, diagnosis only |

The timing maps give the start of injection. Longer pulses start earlier. For short pulses the stock B30 map holds the **end** of injection nearly fixed. At 4800 and 6200 rpm, start plus pulse length is 294 to 311 deg on the map's scale for pulses of 1.25 to 4.25 ms, and about 330 at 6.25 ms [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. So there are two choices. Axes left alone: the shorter pulse starts later and ends about where a stock pulse of that length ends. Axes multiplied by the scale: the same fuel mass keeps its stock start and ends earlier. The wiki does not mention these axes. Leave them for the first start [assumed: the ECU was calibrated for real pulse length / compare idle quality and trims both ways].

**D. Do not touch** (factors without unit): `ip_ti_cast__tia__tco`, `ip_ti_cr_cst__cyc__tco`, `ip_ti_cr_cast__cyc__tco`, `ip_ti_wup__n__maf`, `ip_ti_fl__n`, `ip_ti_cop_nr_*`, `ip_ti_ch__n__maf`, `ip_ti_tco_pos_wf__n__tco`, `ip_ti_tco_neg_wf__n__tco`, `ip_ti_tco_pos_fast_wf__n__tco`, `ip_ti_tco_neg_fast_wf__n__tco`, `ip_ti_pvs_tco_fac__tco`. The load based wall film works from the change of the already scaled pulse [wiki: Siemens MS43#Tip-In Enrichment / Cylinder Rewetting].

## Worked example

B30 with Bosch 0280158123, 660 cc/min at 3.5 bar [wiki: Fuel Injector Deadtimes#Bosch 0280158123 627cc]. The 627cc in that heading is only the name of the entry. Its own list gives 610 at 3.0 bar and 660 at 3.5, and the rail is at 3.5:

- Scale = 254 / 660 = 0.385. The wiki names a test fluid for the BMW and Alpina injectors only, not for the 660 or any other aftermarket entry. If it is n-heptane the scale is 272 / 660 = 0.412, 7 % richer. Load the engine only after the trims have shown which one fits.
- Warm map at 4100 rpm and 500 mg/stk: 10.89 becomes 4.19 ms.
- Dead time at 14 V from 0.512 to 0.496 ms. Counts for 6, 8, 10, 12, 14, 16 V in the 0.042667 scale: 54, 39, 25, 17, 12, 10. The stock curve is 104, 44, 27, 18, 12, 8, so the difference shows only while cranking. The MS43X001 definition shows the same 12 counts at 14 V as 0.384 ms: that is this value, not a wrong one.
- `c_ti_min_iv` 0.448 ms.
- Low end check: the 1000 rpm, 75 mg/stk cell goes from 1.536 to 0.591 ms, still above the minimum. The 35 mg/stk cell goes from 0.661 to 0.255, below it, so the ECU holds 0.448 and light decel is rich. An overrun cut that starts sooner (shorter `ip_t_puc_deacc_1__n__maf_mmv` and the other gears) and holds to a lower rpm (`ip_n_min_puc__tco`) helps more than map work.
- Top end check at 6500 rpm, 700 mg/stk, full load factor 0.172: 16.40 x 0.385 x 1.172 + 0.50 = 7.9 ms of 18.46, 43 % duty.

For a bigger one, ID1050X at 1235 cc: scale 0.206. The 75 mg/stk cell becomes 0.316 ms against a minimum of 0.200. Resolution of 0.005333 ms is then 1.7 % per count at idle, coarse but usable.

Quick limits at 6500 rpm, full load factor 0.172, 90 % duty, dead time about 0.5 ms, from the B30 map. At 6500 rpm and 700 mg/stk its 16.40 ms imply 174 g/min of gasoline at 14.7. That is a number out of the map, not the 186 g/min n-heptane rating of the injector. Capacity of the bigger injectors is in proportion to 254 cm3/min:

| Injector at 3.5 bar | Load reachable on gasoline | On E85 |
| --- | --- | --- |
| 254 cc | about 585 mg/stk | 390 |
| 435 | about 1000 | 670 |
| 660 | about 1520 | 1010 |

Caption: calculated. Holds for a fixed rail pressure. With atmosphere-referenced regulation, 1 bar of boost takes 1 bar off the injector: flow falls by the square root, 3.5 to 2.5 bar is 15 % less, so multiply the load by 0.85. Catalyst protection enrichment is not counted, see [fuel.md](fuel.md).

## Consumption gauge

- `ip_fco_map_cor__pq_main_col` over a filling axis. B30 5.02 to 4.34, B25 4.57 to 3.81, B22 4.57 to 3.85.
- Divide it by the injector scale. Scale 0.46 means divide by 0.46. The cluster itself can trim about +-25 % in its hidden test 20 [wiki: Siemens MS43#Correcting the Fuel Consumption Gauge].
- The item is 16 bit with a maximum near 195, so range is no problem [xdf43: ip_fco_map_cor__pq_main_col].
- The stock B25 values are 9 to 12 % lower than the B30. That is the smaller injector [assumed: matches the implied flows in fuel.md / part numbers on the car].

## Fine tuning after the change

Order matters, because dead time and scale look alike in one point and different in two:

1. Fully warm, learning off, no leaks. Log trims at idle and at a steady 300 mg/stk or more.
2. Same percentage error at both: scale is wrong. Multiply group A again by 1 + error.
3. Error at idle, none at load: dead time is wrong. Correct ms = idle error x idle pulse.
4. Voltage test: at steady idle switch on heavy consumers so voltage drops by 1 V or more. If trims move, the slope of the dead time table is wrong. Repeat until they do not.
5. Only then touch single map cells.

The wiki target is integrators within about +-5 % [wiki: Siemens MS43#Aftermarket Injector Scaling].

## Injector data

**Stock flows: which number to use.** The wiki gives both stock injectors twice, at 3.5 bar [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors, Fuel Injector Deadtimes#BMW M52TU OEM injectors]:

| | g/min, n-heptane | cm3/min | g/min over cm3/min |
| --- | --- | --- | --- |
| M54B30 | 186 | 254 | 0.73 |
| M52TU | 162 | 237 | 0.68 |

- n-heptane has 0.684 g/cm3. The M52TU pair fits it, the M54B30 pair does not: 186 g/min of n-heptane is 272 cm3/min, and that is what the MS43X001 B30 image has in `c_inj_flow` [bin: MS43_MS43X001_E46_M54B30_EU4_LHD]. 254 cm3/min fits gasoline (0.73 to 0.745 g/cm3) [assumed: from the densities / a flow bench].
- **`c_inj_flow` on MS43X001: 254 for the stock B30 injector, density left at 0.72.** Not the shipped 272. Only the product of flow and density counts, and the stock B30 fuel tables imply 254 at 0.72 near 100 kPa. 272 makes every pulse 7 % shorter: 7 % lean once `ip_ti_fac_map__map` fits the regulator. Any other injector: its gasoline flow at 3.5 bar, or an n-heptane volume x 0.93 (254 / 272) [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B30_EU4_LHD] [assumed: the stock tables are right / wideband at full load]. Both values change together with the pressure table: [ms43x.md](ms43x.md#fuel-pressure-reference).
- So 237 / 254 = 0.93 compares two fluids. The like-for-like ratio is 162 / 186 = 237 / 272 = **0.87**.
- The stock maps give 0.91 as the mean for B30 against B25 (0.86 to 0.95 by cell) and 0.88 against B22 (0.82 to 0.92). They also hold the differences between the engines [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD].
- **B30 injectors on a B25 or M52TU file: start at 0.9**, expect 0.87 to 0.91, let the trims decide. Take the B30 dead time and minimum time with them.
- The B30 map implies 174 to 211 g/min of gasoline, falling with load. At light load the vacuum adds pressure across the injector, and errors of the map are in it too. Use it for what the ECU will command, not as a rating.

All at 3.5 bar unless noted. The wiki states the coil only for 0280158123, 0280158124 (12 ohm) and FI114991 (high impedance). Measure others before you connect them. Times in ms as printed on the wiki. The column "x" is the multiplier to true ms from the scale section.

| Injector | cc/min | Min time | 6 V | 8 V | 10 V | 12 V | 14 V | 16 V | 25 V | x |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| M52TU, A2C59511971, BMW 1427240 | 237 | 0.624 / 0.640 | 3.65 | 1.84 | 1.23 | 0.81 | 0.55 | 0.39 | 0.06 | 1 |
| M54B30, A2C59514053, BMW 1439800 | 254 | 0.725 | 3.328 | 1.408 | 0.864 | 0.576 | 0.384 | 0.256 | 0.032 | 1.333 |
| Alpina B3S, 0280156370 | 249 | 0.352 | 2.688 | 1.408 | 0.928 | 0.640 | 0.416 | 0.256 | 0.064 | 1.333 |
| Bosch 0280158124 | 410 | 0.203 | 2.082 | 1.514 | 0.951 | 0.650 | 0.490 | 0.338 | 0.338 | 1 |
| Bosch 0280158227, Ford BR3E-E5A | 435 | 0.460 | 4.91 | 2.35 | 1.62 | 1.19 | 0.94 | 0.85 | 0.85 | 1 |
| Lucas 01D030B | 445 | 0.410 | 4.35 | 1.82 | 1.12 | 0.77 | 0.58 | 0.51 | 0.10 | ? |
| Bosch 0280155968, official | 475 | 0.468 | 5.216 | 2.208 | 1.376 | 0.960 | 0.704 | 0.480 | 0.480 | 1 |
| Bosch 0280155968, community | 475 | 0.468 | 3.552 | 1.472 | 0.896 | 0.608 | 0.352 | 0.224 | 0.032 | ? |
| DEKA 6900371 | 475 | 0.501 | stock copy | stock copy | stock copy | 0.94 | 0.85 | 0.77 | stock copy | 1 |
| DEKA FI114961, 2.7 bar | 630 | 0.981 | 2.60 | 1.45 | 0.94 | 0.64 | 0.43 | 0.26 | 0.26 | 1 |
| Bosch 0280158123 | 660 | 0.448 | 2.307 | 1.669 | 1.073 | 0.733 | 0.496 | 0.406 | 0.406 | 1 |
| DEKA FI114991, 3.0 bar | 875 | 0.600 | 2.811 | 1.777 | 1.288 | 1.017 | 0.801 | 0.639 | 0.639 | 1 |
| Bosch 0280158040 | 950 | 0.460 | 2.404 | 2.268 | 1.518 | 1.142 | 0.896 | 0.771 | 0.771 | 1 |
| ID1050X | 1235 | 0.200 | 2.025 | 2.025 | 1.475 | 1.160 | 0.955 | 0.825 | 0.825 | 1 |

Caption: [wiki: Fuel Injector Deadtimes]. The 0 V point of the item equals the 6 V point. The cc in the wiki headings (375 for the 0280158227, 440 for the 0280155968, 627 for the 0280158123) are names; use the flow line under them.

- **Which of the two 0280155968 tables is right is not settled.** The "x" column only says how to read each one. The wiki advises the community values first and the official ones if they do not work. Decide on the car with the idle and voltage tests in [Fine tuning](#fine-tuning-after-the-change).
- The two rows differ by a factor of two at 14 V. The wiki authors got better results with the community values. With x 1.333 those become 0.47 ms at 14 V, still a third below the official 0.704 (which is also the higher of the two at every voltage). Expect to trim this injector on the car.
- The Alpina flow entry shows 150 g/min next to 249 cc/min. That is 0.60 g/cc and cannot be. Use the cc figure.
- The Bosch 0280158123, 0280158124 and 0280158040 entries on the wiki have dead times for 2.5 to 6 bar. Use the column of the real pressure across the injector.
- Stock harness plugs are EV1. EV6, EV14 and USCAR injectors need adapters [wiki: Fuel Injector Deadtimes]. The 0280158040 needs 14 mm top hats and an extension harness on the M54 manifold and is not recommended there for pump gasoline, because its idle pulse is too small [wiki: Fuel Injector Deadtimes#Bosch 0280158040 980cc].

## MS42 and MS43X001

- MS42: dead time and times as shown in its definition, 0.032 and 0.004 ms per count. The per-cylinder multipliers are `c_t_ti_as_1` to `c_t_ti_as_6` [xdf42: ip_ti_add_dly__vb, c_ti_min_iv, c_t_ti_as_*]. Unsettled: the scale of MS42 logged injection time. If the XDF is right, logged time and duty read a third too high, see [log-channels.md](log-channels.md#fuel-and-lambda).
- MS43X001: no base maps to scale. Set `c_inj_flow` (cm3/min, 254 for the stock B30 injector, see [Injector data](#injector-data)), `c_ti_min_iv` and `ip_ti_add_dly__vb` [xdf43x: c_inj_flow, c_ti_min_iv, ip_ti_add_dly__vb]. Items that are still ms there follow the rules above: cranking, pre-injection, `ip_ti_pvs__pvs__n`, `ip_ti_lgrd_ast__tco`, `id_ti_inc_wf__n`, `id_ti_dec_wf__n`, `c_ti_add_wf_tra`, the additive trim limits and the wall film thresholds. Leave the injection timing axes for the first start here too [xdf43x: ip_tipr_cst__tco, ip_ti_pvs__pvs__n, ip_ti_lgrd_ast__tco, id_ti_inc_wf__n, id_ti_dec_wf__n, c_ti_add_wf_tra, ip_ti_*_wf_thd_min__tco]. The default calibration expects a regulator with manifold reference. With the stock one fill `ip_ti_fac_map__map`. `ip_ti_fac_ti__ti` corrects big injectors at short pulses [wiki: MS43X Custom Firmware#Injector Linearization]. More in [ms43x.md](ms43x.md).
- In MS43X001 dead time error and wrong `c_inj_flow` cannot hide in a map. They come out as VE errors that change with rpm and load, so get them right before VE tuning.

## What a log shows

| Pattern | Reading |
| --- | --- |
| Trims +10 % at idle, 0 at load | dead time too short |
| Trims -10 % at idle, 0 at load | dead time too long, typical for true ms typed into the 0.032 definition |
| Trims equal everywhere | scale wrong |
| Trims move with battery voltage | dead time curve wrong |
| Logged pulse never under a fixed value on decel | minimum time reached |
| Rich spike at each tip-in, lean spike on lift, after bigger injectors | `ip_ti_pvs__pvs__n` not scaled |
| Hot start slow and black | cranking tables not scaled |

Channels: [adx43: FUELPULSE1, FUELPULSE2, LAMBDA1%, LAMBDA2%].

## Flaws to look for

- Dead time table still stock counts (104, 44, 27, 18, 12, 8, 1) with other injectors in the car.
- `c_ti_ad_add_max` and `c_ti_ad_add_min` wider than stock: look at the dead time table next.
- Dead time multiplied by the injector scale.
- `ip_tib__n__maf`, cold maps or cranking not scaled with the warm maps.
- `t_ti_as_0` to `t_ti_as_5` not 1.0 in a finished file.
- Scale computed from flows at different pressures.
- `ip_ti_fl__n` or after-start factors multiplied by the scale.
- Dead time copied as displayed ms between a stock and an MS43X001 definition.
- `ldpm_vb_1` moved to fit injector data: all dwell tables moved with it. See [ignition.md](ignition.md).
