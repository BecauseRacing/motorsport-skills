# BMW MS43: fuel

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- How the pulse is built
- Base tables
- Correcting the base tables
- Full load enrichment
- Catalyst protection enrichment
- Start and after-start
- Warm-up and temperature
- Transients
- Overrun fuel cut
- Catalyst preparation
- Lambda trims in the pulse
- Duty cycle
- E85
- Stock differences
- MS42 and MS43X001
- What a log shows
- Flaws to look for

Holds for stock 430069 unless a section says otherwise. B30, B25 and B22 mean the factory E46 M54 EU4 LHD images [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD]. Every stock value below is from these three unless another image is named. TU28 is the image the MS4X team built, not a factory file [repo: ms4x-net/ms43/firmware/README.MD].

## How the pulse is built

```
pulse = base time (rpm, maf_ti)
        x corrections (full load, warm-up, after-start, temperature, catalyst, lambda trims)
        + wall film amount
        + dead time (battery voltage)
```

The order and the way factors combine are [assumed: from item names and units / compare a logged pulse with the tables]. What is certain is the kind of each item, and the kind decides what an injector change does to it:

- **Time in ms**: changes with injector size.
- **Factor without unit**: does not change. Most are additive fractions, where 0.10 means 10 % more fuel and 0 means no effect. The offset -0.5 in the equation of `ip_ti_fl__n` is one such case [xdf43: ip_ti_fl__n].

Pulse items are stored in steps of 0.005333 ms [xdf43: ip_tib__n__maf]. Two one-byte items are not: dead time, and pedal enrichment `ip_ti_pvs__pvs__n` with 0.1285 ms per count [xdf43: ip_ti_add_dly__vb, ip_ti_pvs__pvs__n]. The additive trim limits are doubtful, see [below](#lambda-trims-in-the-pulse).

## Base tables

| Table | Active when |
| --- | --- |
| `ip_ti_tco_1_is_ivvt__n__maf` | idle, cold |
| `ip_ti_tco_2_is_ivvt__n__maf` | idle, warm |
| `ip_ti_tco_1_pl_ivvt_1__n__maf`, `ip_ti_tco_1_pl_ivvt_2__n__maf` | part and full load, cold, bank 1 and bank 2 |
| `ip_ti_tco_2_pl_ivvt_1__n__maf`, `ip_ti_tco_2_pl_ivvt_2__n__maf` | part and full load, warm, bank 1 and bank 2 |
| `ip_tib__n__maf` | VANOS fault |

Caption: [wiki: Siemens MS43#Base Injection Maps]. Idle maps are 6x6, the others 16x12. x is maf_ti in mg/stk, y is rpm [xdf43: ip_ti_tco_2_is_ivvt__n__maf, ip_ti_tco_2_pl_ivvt_1__n__maf].

- Cold and warm are blended by `ip_fac_is_ivvt__tco__tco_st` and `ip_fac_pl_ivvt__tco__tco_st`. 1 is all cold, 0 all warm. The axes are coolant at start and coolant now [wiki: Siemens MS43#Cold-to-Warm Transition].
- The B30 is fully warm at 84.75 C. At 60 C it still uses 28 % cold map after a start at 60 C, 44 % after a start at 20 C and 53 % after one at -10 C. The B25 holds the cold idle map fully until 60 C. The B22 idle factor is 0 everywhere, so its cold idle map is never used.
- A thermostat or oil cooler that keeps coolant under 80 C leaves part of the cold map active for good. Tune both, or set the warm breakpoint lower.
- Force one set: all six transition tables to 1.0, or the ready-made `[patch43: Map Reduction]`. Then only the `tco_1` maps work, plus the VANOS fault tables, which stay separate [wiki: Siemens MS43#Map Reduction].
- After any base map work copy the result to `ip_tib__n__maf`. It is the only fuel map with a VANOS fault [wiki: Siemens MS43#Base Injection Maps].

What the numbers mean: the tables hold time for stoichiometric fuel without dead time. Check it yourself with

```
flow [g/min] = load [mg/stk] / 14.7 / time [ms] x 60
```

B30 warm at 4100 rpm gives 200 g/min at 250 mg/stk and 187 at 500. The wiki lists the injector at 186 g/min [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors]. Flow falls with load because pressure is regulated against atmosphere: more manifold pressure means less pressure across the injector [wiki: MS43X Custom Firmware#Injector Linearization] [assumed: that this causes the drop / fuel pressure gauge plus MAP log]. So 186 g/min and the table are not the same quantity. See [injectors.md](injectors.md) for the flow figures.

Use the formula on any file: a cell that implies 10 % more flow than its neighbours is a tuning artefact or a filling error hidden in the fuel map.

## Correcting the base tables

1. Set load right first: MAF curve and VO tables, see [load.md](load.md). Fuel fixes on a wrong load also leave spark, cams and torque at the wrong cell.
2. Set dead time and injector scale, see [injectors.md](injectors.md).
3. Closed loop: new = old x (1 + trim). Trim is integrator plus learned adaptation. See [lambda.md](lambda.md).
4. Open loop: new = old x measured lambda / target lambda. With full load active the target contains `ip_ti_fl__n`. Correct the base map only for the error, not for the enrichment.
5. Both banks: apply a common error to both tables. Different values per bank are only right if a wideband per bank shows it.

Histogram axes: `[adx43: ENGINELOADTI]` and rpm. With `[adx43: LOADMG/STK]` transients land in the wrong cells.

## Full load enrichment

`ip_ti_fl__n` is an rpm-only table. It multiplies the part-load time while full load is active [wiki: Siemens MS43#Full Load Enrichment].

| rpm | 1000 | 2000 | 3000 | 4500 | 5500 | 6000 | 6500 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B30 factor | 0.121 | 0.082 | 0.078 | 0.117 | 0.117 | 0.168 | 0.172 |
| lambda, 1/(1+x) | 0.89 | 0.92 | 0.93 | 0.90 | 0.90 | 0.86 | 0.85 |

- The wiki converts with lambda = 1 - x [wiki: Siemens MS43#Full Load Enrichment]. That is an approximation. Fuel x 1.172 is lambda 0.853, not 0.828. At a factor of 0.30 the two give 0.77 and 0.70. The engine is **leaner than the wiki display says**: a cell shown as lambda 0.80 (x = 0.20) runs at 0.833, one shown as 0.70 at 0.77. The `___lambda` and `___afr` items of the patchlist use the same formula [patch43: ip_ti_fl__n__maf___lambda, ip_ti_fl__n__maf___afr]. Use x = 1/lambda - 1 to fill the table. The largest value it can hold is 0.496, lambda 0.67 [xdf43: ip_ti_fl__n].
- The table is right only when the base map gives lambda 1.00 without it.
- B25 peaks at 0.148 (6000 rpm up), B22 at 0.125 (6480 rpm). B25 has a local 0.152 at 1400 rpm.

When it switches on [wiki: Siemens MS43#Activation]:

| Condition | B30 | B25 | B22 |
| --- | --- | --- | --- |
| rpm above `c_n_min_fl` | 320 | 480 | 0 |
| pedal above `id_pvs_fl__n`, injection | 45 deg at 600 rpm, 66.6 from 1600 | 66.6 | 76.9 at 400 rpm falling to 60 at 6480 |
| pedal above `id_pvs_fl_ivvt__n`, cams | 50 to 69.8 | 69.8 | same as injection |
| after start, coolant above `c_tco_min_fl` | 72 C | -39.75 | -39.75 |
| or speed above `c_vs_min_fl` | 120 km/h | 120 | 90 |

- The trigger is **pedal**, not load or boost. A turbo engine makes boost at part pedal and stays in closed loop at lambda 1 there. Fixes: lower `id_pvs_fl__n`, or `[patch43: MAF Based Full Load Enrichment]`. It gives a 16x12 table `[patch43: ip_ti_fl__n__maf]` for fuel and load thresholds for cams, DISA and A/C. In that table 0.00 means no enrichment and closed loop stays on, any other value switches to open loop [wiki: TunerPro MS43 Community Patchlist#MAF Based Full Load Enrichment]. The table is new, so apply its DATA patch (M54B30) or fill it before the first start.
- On a dyno the B30 coolant limit matters only until it is passed once. After that the check is off until the next start [wiki: Siemens MS43#Activation].
- Injection, cams and DISA (`id_pvs_fl_vim__n_vim`) have separate thresholds. Between 66.6 and 69.8 deg pedal the stock B30 is enriched but still on part-load cam maps.
- A time limit exists in `id_t_max_fl__gear` and `id_t_max_fl_at__gear`. `c_vs_max_fl` at 255 (B22 250) keeps it off [wiki: Siemens MS43#Time Limited Operation]. If somebody lowered `c_vs_max_fl`, enrichment ends in the middle of a pull and stays off until the pedal is lifted below the threshold. First gear allows 2 s in the B30.
- Learned trims stay active in full load, closed-loop control does not [wiki: Siemens MS43#Full Load Operation]. A +8 % long-term trim makes the pull 8 % richer.

## Catalyst protection enrichment

A second enrichment, separate from full load, and easy to miss.

- `ip_maf_min_cop__n__iga_dif` is the load above which it works, by rpm and by distance between actual and optimum spark. `ip_maf_min_cop_ron__n__iga_dif` is the version for poor fuel [wiki: Siemens MS43#Catalyst Overheating Prevention].
- The enrichment is in `ip_ti_cop_nr_1_1__n__maf` to `ip_ti_cop_nr_5_2__n__maf`: first digit the table, second the bank. `ip_nr_ti_cop__iga_dif` picks table 1 to 5 from the spark difference, 0 to 21 deg in the B30 [xdf43: ip_ti_cop_nr_*, ip_nr_ti_cop__iga_dif].
- B30 with no spark difference: threshold 899 mg/stk at 2208 rpm, 452 at 4256, 185 at 6368. Table 1 is zero up to 4256 rpm and reaches 0.164 at 6368 rpm and 599 mg/stk. Table 5 reaches 0.609 there. Bank 2 has its own copies. The load axis `ldpm_maf_11` ends at 599.
- Consequence: retarded spark adds fuel. Pulling 10 deg on a knock-limited pull moves the lookup from table 1 to table 4: at 6016 rpm and 599 mg/stk from 0.16 to about 0.33. Raising `ip_iga_optm_tco_2__n__maf` without raising the spark map does the same.
- Tune with it known. To switch it off set both load tables to 1389 [wiki: Siemens MS43#Catalyst Overheating Prevention] and the two temperature tables `ip_temp_sub_cat_min_cop__iga_dif` and `ip_temp_sub_cat_min_cop_ron__iga` to 987 C [assumed: see [limits.md](limits.md#catalyst-protection-and-catalyst-heating)]. Tune base and full load, then restore all four if the engine has a catalyst.
- Whether it adds to `ip_ti_fl__n` or the larger of the two wins is not documented. Log lambda with and without it. On a stock B30 the threshold without spark distance is 452 mg/stk at 4256 rpm and 185 at 6368. A normal full load pull therefore passes it from about 4300 rpm, and the full load lambda measured there is not that of `ip_ti_fl__n` alone.

## Start and after-start

| Item | Kind | B30 |
| --- | --- | --- |
| `ip_tipr_cst__tco` | ms, one pre-injection | 205.8 at -30 C, 32.5 at 30, 11.1 at 90 |
| `ip_ti_cst__n__tco` | ms, cranking | 123 at -30 C and 80 rpm, 28.2 at 30 C, 9.24 at 90; falls with rpm |
| `ip_ti_cast__tia__tco` | factor, after start | 0.328 at 30 C coolant, 0.078 at 90 (intake -9.75 C) |
| `ip_ti_cr_cst__cyc__tco`, `ip_ti_cr_cast__cyc__tco` | factor, decay per cycle | |
| `ip_ti_lgrd_ast__tco` | ms per segment, ramp | 3.66 at -30 C, 1.13 at 90 |
| `ip_ti_st_rest__tco`, `ip_ti_cast_rest__tco` | factor, restart | |

Caption: [xdf43: ip_tipr_cst__tco, ip_ti_cst__n__tco, ip_ti_cast__tia__tco, ip_ti_lgrd_ast__tco, ip_ti_st_rest__tco, ip_ti_cast_rest__tco; wiki: Siemens MS43#Engine Start].

- Fires, then dies in 1 to 3 s: after-start factor or its decay. Does not fire: pre-injection or cranking time. Black smoke and slow firing when hot: cranking time not scaled for bigger injectors.
- Priming time of the pump is `c_t_efp_prev`, run-on `c_t_efp`. Raise `c_t_efp_prev` when the pump or lines lose pressure while parked [wiki: Siemens MS43#Upgraded Fuel Pumps].
- The B22 after-start factor at 30 C is 0.64, twice the B30 and B25.

## Warm-up and temperature

- Warm-up: `ip_ti_wup__n__maf` (8x8 factor) weighted by `ip_ti_tco_wup__tco__tco_st` off idle, `ip_ti_tco_wup_is__tco__tco_st` at idle, and `ip_ti_vo_wup__tco__vo` for overlap [wiki: Siemens MS43#Engine Warm Up].
- Large raw numbers are normal. The B30 warm-up table reaches 0.96. The weight decides how much of it is used.
- Cold air: `ip_ti_fac_n_maf__n__maf` weighted by `ip_ti_fac_tia_toil__tia__toil` and `ip_ti_fac_tco__tco` [wiki: Siemens MS43#Temperature Correction]. The B30 uses it. In the B22 all three tables are zero. The B25 has values only below about 830 rpm.
- Ambient pressure: `ip_ti_amp_cor__fac_amp`, B30 1.042 at 0.753 to 0.983 at 1.098.
- Catalyst heating: `ip_ti_ch__n__maf` weighted by `ip_ti_tco_ch__tco` and a gearbox-specific factor `ip_ti_fac_ch_mt*` or `ip_ti_fac_ch_at*`. To switch it off, zero the duration tables such as `ip_t_ch_ti__tco_st__km_ctr` [wiki: Siemens MS43#CAT Heating].

Tune cold fueling last, with the warm base map finished. Otherwise every later base change moves it again.

## Transients

Two systems work side by side [wiki: Siemens MS43#Tip-In Enrichment / Cylinder Rewetting]:

| System | Amount | Decay |
| --- | --- | --- |
| Pedal | `ip_ti_pvs__pvs__n` in **ms**, difference between two pedal points, times `ip_ti_pvs_tco_fac__tco` | `ip_ti_pvs_cr_ae__n` opening, `ip_ti_pvs_cr_pur__n` closing |
| Load, slow | `ip_ti_tco_pos_wf__n__tco`, `ip_ti_tco_neg_wf__n__tco` | `c_ti_cr_slow_wf`, `c_ti_cr_neg_slow_wf` |
| Load, fast | `ip_ti_tco_pos_fast_wf__n__tco`, `ip_ti_tco_neg_fast_wf__n__tco` | `ip_ti_cr_pos_fast_wf__n`, `ip_ti_cr_neg_fast_wf__n` |

Caption: [xdf43: ip_ti_pvs__pvs__n, c_ti_cr_slow_wf, c_ti_cr_neg_slow_wf, ip_ti_cr_pos_fast_wf__n]. The wiki names two decay tables, ip_ti_cr_pos_wf and ip_ti_cr_neg_wf, by rpm and coolant. The 430069 definition has no such items. The two constants in the slow row are what exists.

- Thresholds below which nothing happens: `ip_ti_slow_wf_thd_min__tco` and `ip_ti_fast_wf_thd_min__tco`, in ms. B30 at 90 C 0.315 and 0.341.
- **Direction.** The amount is the difference between two pedal points, so the same table adds fuel when the pedal opens and removes fuel when it closes [assumed: from the wiki's description and the separate closing decay `ip_ti_pvs_cr_pur__n` / FUELPULSE1 during a lift]. Tip-in rich: lower `ip_ti_pvs__pvs__n`, lean: raise it. On a lift the direction turns round. The wiki gives the tip-in rule for a throttle-release test, which contradicts its own description [wiki: Siemens MS43#Tip-In Enrichment / Cylinder Rewetting]. Tune on tip-in, in steps of 5 % of the whole table, and check the lift afterwards.
- Lean spike in the first 0.2 s of tip-in: pedal part. Lean for the next second: load part, or maf_ti lagging because of VO tables or manifold volume.
- The pedal axis counts pedal, not throttle. A changed pedal map does not change this table, but it changes how much air the same pedal step brings. Recheck tip-in after pedal map work.

## Overrun fuel cut

| Item | B30 | B25, B22 |
| --- | --- | --- |
| `ip_n_min_puc__tco` cut allowed above, 90 C | 1024 rpm | 1056 |
| `ip_n_min_accin_puc__tco` with A/C on, 90 C | 1056 | 1216 |
| both at -30 C | 1600 | 1600 |
| `c_n_hys_max_puc` | 480 rpm | 480, 640 |
| `ip_t_puc_deacc_1__n__maf_mmv` first gear delay | 0.75 to 1.34 s | 0.90 to 1.40, 1.30 to 2.45 |

- Delay tables exist per gear, `ip_t_puc_deacc_1__n__maf_mmv` to `ip_t_puc_deacc_5__n__maf_mmv`. `c_t_puc_deacc_vs` is the delay at standstill [wiki: Siemens MS43#Exhaust Pop Modifications].
- Longer delay plus low `ip_iga_pu__n__tco` burns fuel in the exhaust. Raising `ip_n_min_puc__tco` out of reach removes the cut. The A/C table then works as a dash switch [wiki: Siemens MS43#Exhaust Pop Modifications]. The mechanism that breaks parts: unburnt mixture burns at the turbine or catalyst, so temperature there rises on overrun, when a tuner is not watching.
- `[patch43: Fuel Cut Table Switch Over Cruise Control]` moves the switch to the cruise control status.
- Hunting between cut and fuel at 1000 to 1300 rpm in gear: the threshold is too near the idle target. Raise it by 100 to 200 rpm [assumed: usual size of the step / rpm and FUELPULSE1 in the log].

## Catalyst preparation

Used without closed-loop control, for example when no lambda sensors are detected [wiki: Siemens MS43#Catalyst Preparation Mode].

- `ip_ti_cat_var__n__maf` weighted by `ip_fac_ti_cat_var__tco`. B30 0 to 0.070, zero at the highest load column.
- The wiki says the table leans the mixture. The definition gives no sign: the values are positive factors [xdf43: ip_ti_cat_var__n__maf]. Check with a wideband before relying on it. Zero it when you tune a car without lambda sensors, and the question is gone.
- `c_conf_cat` is 4 in all three EU4 images and 3 in the US B30 [bin: MS43_MS430069_E46_M54B30_US]. 0 or 1 select catalyst preparation [wiki: Siemens MS43#CAT Heating]. See [lambda.md](lambda.md) for the variants.

## Lambda trims in the pulse

| Item | B30, B25 | B22 |
| --- | --- | --- |
| `c_ti_ad_fac_max`, `c_ti_ad_fac_min` | +12, -8 % | +15, -12 % |
| `c_ti_ad_add_max`, `c_ti_ad_add_min` | +0.500, -0.504 ms | +0.4, -0.4 |
| `c_tco_ti_ad_min` learning above | 72 C | 78 C |
| `c_ti_ad_max_cyl_lam`, `c_ti_ad_min_cyl_lam` per cylinder | +10, -10 % | same |

- The multiplicative trim corrects flow errors, the additive one dead time and air leaks. A big additive trim after an injector change means dead time is wrong.
- **The unit of the additive trim is unsettled.** Values are ms as the definition shows them, see [lambda.md](lambda.md#learned-trims).
- Turn learning off or reset it before a base map session. See [lambda.md](lambda.md).

## Duty cycle

One injection per 720 degrees, so the time available is

```
cycle [ms] = 120000 / rpm        duty [%] = pulse [ms] x rpm / 1200
```

The log item uses the same formula [adx43: DUTYCYCLE%]. Worked with B30 stock values at 6500 rpm, cycle 18.46 ms, warm map, bank 1, 14 V:

| Load | Map | x 1.172 full load | + 0.512 dead time | Duty |
| --- | --- | --- | --- | --- |
| 500 mg/stk | 10.91 ms | 12.78 | 13.30 | 72 % |
| 600 | 13.93 | 16.32 | 16.84 | 91 % |
| 700 | 16.40 | 19.22 | 19.73 | 107 % |

Caption: [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. Catalyst protection enrichment is not counted, but it is active here. If it adds to the full load factor, table 1 brings the first row to 80 % and the second over 100 %.

- The wiki limit is about 90 %, with all corrections included [wiki: Siemens MS43#Injector Duty Cycle]. So stock B30 injectors end near 600 mg/stk at 6500 rpm at lambda 0.85, or near 550 with catalyst protection added. The stock engine's 630 kg/h is 538 mg/stk there, 78 to 87 % duty. There is no room for boost.
- Load limit for any injector: solve backwards. Pulse allowed = 0.9 x cycle - dead time. Load [mg/stk] = pulse [ms] / (1 + factor) x flow [g/min] x 14.7 / 60. Use the flow your map implies at high load (B30: 174 g/min at 6500 rpm and 700 mg/stk). Example for 254 cc/min against 500 cc/min at the same pressure: flow and load both scale by 1.97.
- Whether the logged pulse contains dead time is not documented. To find out, hold a steady warm idle with trims near zero and compare the logged pulse with the idle map at the same load and rpm. A surplus of about 0.5 ms at 14 V on stock injectors means it is included. If it is not, add it before you judge duty.
- Over 100 % the injector stays open. More map does nothing, and the engine leans out with rpm.

## E85

Stock 430069 has no ethanol sensor, no blend and no lambda target table. E85 on this software is a fixed-fuel calibration.

1. Injection time factor = 14.7 / 9.8 = 1.50 for E85 with that ratio. The two numbers are the values in the MS43X001 image [bin: MS43_MS43X001_E46_M54B30_EU4_LHD; xdf43x: c_af_stoich_ron98, c_af_stoich_e85]. Real pump E85 varies, so measure it.
2. Multiply group A of the item list in [injectors.md](injectors.md) without the additive trim limits: all base tables, cranking, pre-injection, `ip_ti_lgrd_ast__tco`, `ip_ti_pvs__pvs__n` and the wall film items. Dead time and `c_ti_min_iv` do not change. Leave the injection timing axes too: the pulse really is longer and must start earlier, which is what the stock table does.
3. Narrowband control still holds lambda 1. No change there. Full load factors are relative, so 0.17 is still lambda 0.85.
4. Cold start needs much more than 1.5 below about 15 C, because ethanol evaporates badly [assumed: fuel property, the size is not in the sources / start tests]. Raise `ip_tipr_cst__tco`, `ip_ti_cst__n__tco` and `ip_ti_cast__tia__tco` at the cold end.
5. Stock B30 injectors at 6500 rpm: 500 mg/stk needs 12.78 x 1.5 = 19.2 ms against a cycle of 18.46. They are too small even for the stock engine at full power.
6. Leave `ip_fco_map_cor__pq_main_col` alone. The injectors are the same and more volume really is used, so the gauge stays correct.

The extended load patchlist adds a physical model with injector flow, fuel density and stoichiometric ratio (`c_inj_flow`, `c_fuel_density`, `c_af_stoich`), after which the injection tables become correction factors [patch43: c_inj_flow, c_fuel_density, c_af_stoich]. It fits that binary only. MS43X001 has flex fuel, see [ms43x-features.md](ms43x-features.md).

## Stock differences

- E46 B30 EU2, EU4 and US images share base maps, dead time and minimum time. The EU2 image differs in only 20 items (catalyst heating times, secondary air, oil temperature limits), the US image in about 280 (also warm idle spark, catalyst heating fuel, diagnosis) [bin: MS43_MS430069_E46_M54B30_EU2_LHD, MS43_MS430069_E46_M54B30_US].
- B30 has the same map for both banks. B25 and B22 do not: single cells differ up to 18 % in the cold B25 map, 7 % in the warm one and 9 % in the B22, average near zero. A tool that copies bank 1 to bank 2 loses that.
- B22 has equal cold and warm maps.
- Warm map against `ip_tib__n__maf` in the B30: up to 13 % apart at 2500 rpm and low load, under 5 % at high load.
- Implied injector flow at 4000 rpm and 500 mg/stk: B30 187 g/min, B25 172, B22 166. B25 and B22 have the smaller injector. Fitting B30 injectors to a B25 is a rescale by 0.87 or 0.91. The first comes from the wiki's n-heptane figures (162 / 186 g/min, if the B25 has the M52TU injector), the second is the mean of the two stock maps. Start at 0.9 and trim. Why not 0.93: see [injectors.md](injectors.md#injector-data). For a B22 the maps give 0.88.

## MS42 and MS43X001

- MS42 0110C6: pulse items count 0.004 ms, not 0.005333 [xdf42: ip_tib__n__maf]. Copy times as ms. A raw paste from MS42 to MS43 is 33 % rich, one from MS43 to MS42 25 % lean. In the second case full throttle can look healthy, because the short pulse and an `ip_ti_fl__n` that reads 0.5 too high nearly cancel, while idle and cruise sit at the trim limit. Numbers and repair: [ms42.md](ms42.md#never-copy-raw-values) [xdf42: ip_ti_fl__n; xdf43: ip_ti_fl__n; bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD]. Unsettled: the scale of MS42 logged injection time. If the XDF is right, logged time and duty read a third too high, see [log-channels.md](log-channels.md#fuel-and-lambda) [adx42: FUELPULSE1, DUTYCYCLE%]. See [ms42.md](ms42.md).
- MS43X001 has none of the base maps above. Fuel comes from load, injector flow, stoichiometric ratio and a target table [xdf43x: c_inj_flow, ip_af_target_ron98__maf__n, ip_af_target_e85__maf__n]. Do not carry this file's procedures over. See [ms43x.md](ms43x.md).

## What a log shows

| Pattern | Reading |
| --- | --- |
| Lean only above a load, pulse flat, duty well under 90 % | axis end or VO ceiling, not the injectors: compare the two loads first, see [load.md](load.md#what-a-log-shows) |
| Lean growing with rpm, duty over 90 % | injector or fuel pressure limit |
| Lean at full pedal, trims big and positive before the pull | base map lean, learned trim hides it |
| Lambda 1.00 under boost at part pedal | full load threshold not reached |
| Richer when knock retard starts | catalyst protection enrichment |
| DISA, enrichment and cams switch one after the other | different pedal thresholds, normal. B30 above 1600 rpm: DISA 62.3, enrichment 66.6, cams 69.8 deg. On the B22 enrichment and cams switch together |
| Trim positive at idle, near zero at load | dead time too short, or an air leak after the MAF |

Channels: [adx43: ENGINELOADTI, FUELPULSE1, FUELPULSE2, DUTYCYCLE%, LAMBDA1%, LAMBDA2%, ACCELERATORPED].

## Flaws to look for

- Only bank 1 or only the warm map changed.
- `ip_tib__n__maf` left stock after injectors or base map work.
- Full load factor used to repair a wrong base map: lambda is right at full pedal and wrong just below it.
- `ip_ti_fl__n` set to 0 or below on a boosted file.
- Pedal thresholds stock on a turbo engine.
- Catalyst protection thresholds stock while spark is far below the optimum maps: unexplained rich areas at high rpm.
- Lambda learning active during base map tuning.
- Base map with a step at the cell where the logger data ended.
