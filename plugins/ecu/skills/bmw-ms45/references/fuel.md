# BMW MS45: fuel path, lambda targets and corrections

Contents (read only the section you need):

- The fuel path step by step
- Which direction is richer
- Lambda targets
- Full load detection
- Worked example: a full load cell
- Correction tables
- Start
- After start and warm-up
- Transient fuel
- Overrun fuel cut and pops
- Catalyst protection enrichment
- E85 and other fuels
- Fixed setpoints for bench work
- E60 software
- What a log shows
- Flaws to look for

## The fuel path step by step

MS45.0 and MS45.1. Fuel is a mass per stroke (mg/stk) almost to the end. Time appears only when the injector constant is applied. So most fuel tables do not depend on the injector.

| Step | What | Items |
|---|---|---|
| 1 | Air mass per stroke | load from MAF and model, see [load.md](load.md) |
| 2 | Stoichiometric fuel mass | x `c_mff_fac` |
| 3 | Divide by the lambda setpoint | `ip_lamb_bas_1`, `ip_lamb_bas_2`, `ip_lamb_fl__n`, `ip_lamb_cop`, warm-up part |
| 4 | Warm-up and after-start factors | `ip_fac_ti_tco_wup`, `ip_ti_wup__n__maf`, `ip_ti_cast__tia__tco` and others |
| 5 | Lambda control and adaptation | factor and additive part in mg/stk, see [lambda.md](lambda.md) |
| 6 | Operating point correction | x `ip_mff_cor_1`, x `ip_mff_cor_2` (bank 2) |
| 7 | Mass to time | x `c_fac_mff_ti_stnd_1`, `c_fac_mff_ti_stnd_2` |
| 8 | Pressure at the injector | x `ip_fac_ti_prs` |
| 9 | Global and cylinder trim | x `c_ti_as`, x `c_ti_as_cyl[0]` to `c_ti_as_cyl[5]` |
| 10 | Wall film | + or - time |
| 11 | Dead time | + `ip_ti_add_dly` |
| 12 | Minimum time | `c_ti_min`, `c_ti_min_thd` |

[xdf450: c_mff_fac, ip_mff_cor_1, c_fac_mff_ti_stnd_1, ip_fac_ti_prs, c_ti_as; xdf451: c_mff_fac, ip_mff_cor_1, c_fac_mff_ti_stnd_1, ip_fac_ti_prs, c_ti_as] [wiki: Siemens MS45#Fueling] [assumed: the exact order of steps 8 to 11, only the disassembled code would prove it]

The wiki gives the order of steps 3 to 7: lambda setpoint, warm-up, adaptation, correction table, injector. `c_ti_as` acts near the end. [wiki: Siemens MS45#Fueling, Siemens MS45#Non Stock Injector Maps]

All these factors multiply, so the order does not change the result, except for the three additive parts: additive adaptation, wall film and dead time.

**`c_mff_fac` reads 5 % high in the XDF.** TunerPro shows 0.0705, which looks like AFR 14.2. The XDF prints its factor rounded, 0.000002. The original factor is 0.000001907, which is 1/524288 and gives 0.0673, or 1/14.9. With the wiki's 0.00000193 the same stock count reads as AFR 14.7. [xdf451: c_mff_fac] [wiki: Siemens MS45#E85] [bin: 4570LO*, 4560BO*]

Consequence: scale the value you see relative to stock. Do not type 1/AFR into the XDF view. This page gives the numbers TunerPro shows, and says so where it matters.

The injector constant has the same problem, see [injectors.md](injectors.md). `ip_mff_cor_1` and `ip_mff_cor_2` read 1.6 % high: 1.016 on screen is exactly 1.0. See [load.md](load.md).

## Which direction is richer

| Item | Raise it and the mixture gets |
|---|---|
| `ip_lamb_bas_1`, `ip_lamb_bas_2`, `ip_lamb_fl__n`, `ip_lamb_cop` | leaner (the value is lambda) |
| `ip_lamb_bas_wup_cor` | leaner (stock values are negative, more negative is richer) |
| `ip_fac_lamb_wup`, `ip_fac_lamb_wup_is` | richer (weight of the negative correction) |
| `c_mff_fac`, `ip_mff_cor_1`, `ip_mff_cor_2` | richer |
| `ip_fac_ti_tco_wup`, `ip_ti_wup__n__maf`, `ip_ti_cast__tia__tco` | richer |
| `ip_mffpr_cst`, `ip_mff_cst` | richer |
| `c_fac_mff_ti_stnd_1`, `c_fac_mff_ti_stnd_2`, `c_ti_as` | richer |
| `ip_ti_add_dly` | richer, most at idle and light load |

[assumed: from the units and descriptions of the items]

Closed loop hides a change at lambda 1 within seconds. Judge a table by trims there, and by the wideband only at full load.

## Lambda targets

| Table | Size | Stock |
|---|---|---|
| `ip_lamb_bas_1`, `ip_lamb_bas_2` | 8 x 8, load x rpm | MS45.0: 0.9994 everywhere (raw 16384, exactly 1.0). MS45.1: 0.989 to 1.004 |
| `ip_lamb_fl__n` | 12 points over rpm | see below |

[bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4560BO00S0AA2O, 4570LO00S04J2R]

`ip_lamb_bas_1` ends at 550 mg/stk and 6016 rpm in 4560BO, and at 500 mg/stk and 5024 rpm in 4570LO. The last cell is held outside. [bin: 4560BO00S0LA2B, 4570LO00S04J2R] [assumed: holding the last cell]

Stock full load lambda (`ip_lamb_fl__n`):

| Image | near 1000 rpm | near 3000 | near 6500 |
|---|---|---|---|
| 04J2R, B30 MS45.1 | 0.911 | 0.898 | 0.882 |
| LA2B, B30 MS45.0 | 0.911 | 0.871 | 0.882 |
| CA2R, B30 MS45.0 Z4 | 0.890 | 0.924 | 0.891 |
| KA2B, B25 MS45.0 | 0.943 | 0.914 | 0.871 |
| AA2O, B25 or B22 MS45.0 | 0.970 | 0.931 | 0.875 |
| OI3N, M56 | 0.890 | 0.915 | 0.866 |

[bin: 4570LO00S04J2R, 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0KA2B, 4560BO00S0AA2O, 4570LO00S0OI3N] Car and engine names of the MS45.0 images are [assumed], see [software.md](software.md#ms450-4560bo-code-letters).

- The full load table has no load axis. For boost you get one lambda per rpm, whether the pull is at 0.2 or 1.0 bar. Load dependent enrichment has to go into `ip_lamb_bas_1` and `ip_lamb_bas_2`, with a longer axis.
- When not at full load the full load setpoint takes its passive value `c_lamb_fl_pas`, 22.0. The passive value of catalyst protection, `c_lamb_cop_sp_pas`, is 2.0. Such high passive values fit a rule "the lowest of all setpoints wins". [bin: 4570LO*, 4560BO*] [assumed: the minimum rule]
- Under that rule a richer cell in `ip_lamb_bas_1` also works at full load. Check it on a log before you rely on it.
- `c_lamb_bas_cor_min`, "minimum value for lambda setpoint", is the floor: 0.70 in B30 images and in 4570LO B25 images, 0.60 in 4560BO B25 images and M56. A target below the floor is cut. [bin: 4570LO00S04J2R, 4570LO00S05J2R, 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S0OI3N]
- MS45.1: with a target below 0.821 also lower `c_lamb_min_ls_act_test_afr` under your richest value, or the DME stores "system too rich". MS45.0 has no such item. See [lambda.md](lambda.md). [wiki: Siemens MS45#Fuel Injection Maps] [bin: 4570LO*]

## Full load detection

MS45.0 and MS45.1. All conditions must hold. [xdf450: ip_pv_max_fl__n, c_n_min_fl, c_tco_min_fl; xdf451: ip_pv_max_fl__n, c_n_min_fl, c_tco_min_fl]

| Item | Meaning | M54 | M56 |
|---|---|---|---|
| `ip_pv_max_fl__n` | pedal threshold over rpm | 57 % at 600 rpm, 80 % from 1600 to 2000 | 77 % at 400 rpm, falling to 60 % at 6480 |
| `c_n_min_fl` | minimum rpm | 320 (B25 4560BO: 416) | 320 |
| `c_tco_min_fl` | minimum coolant temperature | 72 C | -46.5 C |
| `c_t_min_fl_dly`, `c_t_max_fl_dly` | window of time after start | 10 s, 1200 s | 0 s, 0.1 s |
| `c_n_min_fl_dly`, `c_n_max_fl_dly` | rpm window that belongs to it | 1216, 3424 | 32, 64 |
| `c_t_ti_dly_fl_1`, `c_t_ti_dly_fl_2` | delay, manual | 0.2 s | 0 s |
| `c_t_ti_dly_fl_at_1`, `c_t_ti_dly_fl_at_2` | delay, automatic | 0.2 s | 0 s |

[bin: 4570LO00S04J2R, 4560BO00S0KA2B, 4570LO00S0OI3N]

- Detection is by pedal, not by load. On a boosted engine 60 % pedal can make full boost without full load fuel. Lower `ip_pv_max_fl__n` to the pedal value where boost starts, or put the enrichment in `ip_lamb_bas_1` and `ip_lamb_bas_2`.
- Below 72 C coolant there is no full load enrichment at all in M54 images. A cold pull runs at the basic setpoint plus warm-up.
- The exact role of the time and rpm windows is [assumed: they delay full load for some time after start; a log just after start confirms it].

## Worked example: a full load cell

MS45.1, 04J2R, 6000 rpm, 565 mg/stk, warm, no trims.

1. Stoichiometric fuel: 565 x 0.0673 = 38.0 mg/stk (true factor, not the 0.0705 on screen).
2. Lambda setpoint near 6000 rpm: 0.883. 38.0 / 0.883 = 43.0 mg/stk.
3. `ip_mff_cor_1` near 6000 rpm and 550 mg/stk: 1.131 on screen, 1.113 true. 43.0 x 1.113 = 47.9 mg/stk.
4. Injector constant: 47.9 x 0.323 = 15.5 ms.
5. Pressure factor near full load: about 1.0. Dead time at 14 V: 0.51 ms. Total 16.0 ms.
6. One engine cycle at 6000 rpm takes 120000 / 6000 = 20 ms. Duty: 80 %.

[bin: 4570LO00S04J2R] [assumed: order and arithmetic; the displayed injector constant may be up to 4 % high, a log of injection time settles it]

The same cell at lambda 0.80 needs 38.0 / 0.80 = 47.5, then x 1.113 x 0.323 + 0.51 = 17.6 ms, or 88 % duty. The stock B30 injector has little left at 6000 rpm. The number tells you when to change injectors, before you touch boost.

To make the cell 3 % richer, change the lambda in `ip_lamb_fl__n` from 0.883 to 0.883 / 1.03 = 0.857. Do not raise `ip_mff_cor_1`: the wideband would read the same, but on MS45.1 the controller would see an error against the setpoint and take the 3 % out again.

## Correction tables

MS45.0 and MS45.1. `ip_mff_cor_1` (bank 1) and `ip_mff_cor_2` (bank 2), 16 rpm x 12 load points. [xdf450: ip_mff_cor_1, ip_mff_cor_2; xdf451: ip_mff_cor_1, ip_mff_cor_2]

- They are not "1.0 and small trims". Read them before you compare two images. Stock range of bank 1 on screen, where 1.016 is neutral:

| 04J2R | LA2B | CA2R | KA2B | AA2O | OI3N |
|---|---|---|---|---|---|
| 1.08 to 1.14 | 0.97 to 1.10 | 1.00 to 1.29 | 0.96 to 1.07 | 0.90 to 1.11 | 0.97 to 1.16 |

[bin: 4570LO00S04J2R, 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0KA2B, 4560BO00S0AA2O, 4570LO00S0OI3N]

- The set `id_maf_tab`, `ip_fac_maf_kgh_cor`, `ip_mff_cor_1` and `ip_mff_cor_2` belongs together in each image. If you copy one, copy all four. [assumed: they were matched together on the engine]
- The wiki says changes here should not normally be needed and that they skew the adaptation. [wiki: Siemens MS45#Fuel Injection Maps]
- Use them for errors that follow rpm and load but not MAF voltage. Always change both banks unless the banks really differ.
- The load axis ends at 700 mg/stk in B30, 550 in KA2B, 500 in AA2O. [bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4560BO00S0AA2O]

## Start

MS45.0 and MS45.1. All in fuel mass, so the injector size does not matter here.

| Item | Job | 04J2R at -30 / 9.75 / 90 C |
|---|---|---|
| `ip_mffpr_cst` | one injection before cranking | 741 / 142 / 27 mg/stk |
| `ip_mff_cst` | cranking, 80 rpm row | 401 / 145 / 30 mg/stk |
| `ip_mff_cst` | cranking, 920 rpm row | 194 / 96 / 20 mg/stk |

[bin: 4570LO00S04J2R]

- `ip_ti_st_amp_fac__amp` corrects cranking fuel for altitude. `ip_ti_st_rest` reduces it on a restart when the stop time is unknown. `ip_mffpr_fac_st_es` scales the prestart shot after an aborted start. [xdf451: ip_ti_st_amp_fac__amp, ip_ti_st_rest, ip_mffpr_fac_st_es]
- An engine that fires and dies has its problem in the [next section](#after-start-and-warm-up), not here. An engine that needs long cranking has it here.
- Do not paste cranking tables from MS42 or MS43. Those are in ms, these in mg/stk. [wiki: Siemens MS45#E85]

## After start and warm-up

MS45.0 and MS45.1. Two mechanisms work together.

**Through the lambda setpoint**

- `ip_lamb_bas_wup_cor` (8 x 8, two temperature axes) is added to the basic setpoint. 04J2R: -0.189 at -30/-30 C, about 0 when warm. [bin: 4570LO00S04J2R]
- `ip_fac_lamb_wup` weights it over load and rpm: 0.42 at low load and rpm, 1.0 at 525 mg/stk, 0.10 at high rpm and low load. `ip_fac_lamb_wup_is` does the same at idle. [bin: 4570LO00S04J2R]
- On MS45.1 the wideband can hold this richer setpoint. On MS45.0 the narrowband control waits for lambda 1. [assumed: from the sensor type]

**Through the injection factor**

- `ip_ti_cast__tia__tco` is the start value of the after-start enrichment: 1.59 at -30 C, 0.94 at 9.75 C, 0.31 at 90 C (extra share of fuel). It decays over cycles. `ip_ti_cast_fac_tco` and `ip_ti_cast_fac_map` weight it. [bin: 4570LO00S04J2R] [assumed: that the value is an added share]
- `ip_ti_tco_wup__tco__tco_st` depends on present and start temperature, 1.19 at -30/-30 C to 0 at 84.75 C. `ip_ti_wup__n__maf` weights it over rpm and load; its load axis has the 257x display error, see [load.md](load.md). [bin: 4570LO00S04J2R]
- `ip_fac_ti_tco_wup` is a plain factor. Stock is below 1 when cold: 0.914 at 0 C, 1.0 at 84.75 C. That is normal, not a mistake. [bin: 4570LO00S04J2R]
- The wiki uses `ip_fac_ti_tco_wup` to add fuel for the first 30 seconds before the sensors work. [wiki: Siemens MS45#Fuel Injection Maps]

For a rough first half minute, change `ip_ti_cast__tia__tco` at the start temperature first: it fades by itself. `ip_fac_ti_tco_wup` stays active until the engine is warm.

## Transient fuel

MS45.0 and MS45.1. A wall film model with a fast and a slow part, for load rise and load drop.

| Part | Rise | Drop |
|---|---|---|
| Fast, over rpm and coolant | `ip_ti_tco_pos_fast_wf__n__tco` | `ip_ti_tco_neg_fast_wf__n__tco` |
| Fast, over rpm and load | `ip_ti_fac_pos_fast_wf__n__maf` | `ip_ti_fac_neg_fast_wf__n__maf` |
| Slow, over rpm and coolant | `ip_ti_tco_pos_slow_wf__n__tco` | `ip_ti_tco_neg_slow_wf__n__tco` |
| Slow, over rpm and load | `ip_ti_fac_pos_slow_wf__n__maf` | `ip_ti_fac_neg_slow_wf__n__maf` |

[xdf450: ip_ti_*_wf__n__tco, ip_ti_*_wf__n__maf; xdf451: ip_ti_*_wf__n__tco, ip_ti_*_wf__n__maf]

- Amounts at 85 C are small against cold ones. Fast rise, 608 rpm: 32 at -30 C, 7 at 84.75 C. [bin: 4570LO00S04J2R]
- The load axes have the 257x display error. They really end at 626 mg/stk. [bin: 4570LO00S04J2R]
- `ip_ti_cor_maf_sp_wf` adds a correction from the load setpoint, so fuel moves before the air does. It is a time in ms over load. At 700 mg/stk it is 15.3 ms in the US B30 images and 22.4 ms in LA2B and LJ2B; M56 has 32.8 ms at 500. In the US B30 it matches the injection time of that air mass at lambda 1 (0.0219 ms per mg of air). So it depends on the injector **and** on the fuel. [bin: 4570LO00S04J2R, 4570LO00S0LJ2B, 4560BO00S0LA2B, 4570LO00S0OI3N; xdf451: ip_ti_cor_maf_sp_wf] [assumed: the meaning, from the numbers]
- Small changes are ignored below `ip_ti_dif_wf_thd__tco`, `ip_ti_fast_wf_thd__tib` and `ip_ti_slow_wf_thd__tib`, all in ms. [xdf451: ip_ti_dif_wf_thd__tco, ip_ti_fast_wf_thd__tib, ip_ti_slow_wf_thd__tib]

Order of work: get steady state fuel and dead time right, then warm transients, then cold. Lean only at the first moment of a tip-in: fast part. Lean for a second or more: slow part. Rich after a lift: the drop tables. [assumed: tuning method]

## Overrun fuel cut and pops

MS45.0 and MS45.1. The cut starts above an rpm and after a delay.

| Item | Meaning | 04J2R |
|---|---|---|
| `ip_n_min_puc__tco__gr_mt`, `ip_n_min_puc__tco__gr_at` | lowest rpm for the cut, AC off | manual, 90 C: 1024 to 928 by gear |
| `ip_n_accout_min_puc__tco__gr_mt`, `ip_n_accout_min_puc__tco__gr_at` | same, AC on | manual, 90 C: 1056 to 960 |
| `ip_t_min_pu__n__tco` | delay | 0.34 s at 600 rpm, 0.22 s at 6500 |
| `ip_t_min_pu_rng_l__n__tco` | delay in low range | own table |
| `c_t_min_pu`, `c_t_min_pu_rng_l` | delay with clutch pressed or cruise active | 0 s |
| `c_t_min_pu_vs` | delay at standstill | 0.18 s |
| `c_t_max_pu` | longest delay | 0.62 s |

[bin: 4570LO00S04J2R; wiki: Siemens MS45#Exhaust Pop Modifications]

Other images differ a lot in the delay: AA2O has 0.46 s at 600 rpm and 0.02 s at 6500 rpm when warm, CA2R 0.62 to 0.54 s, M56 0 s everywhere. The 0 and 0.18 s of the last constants hold only for MS45.1 E46 M54. Clutch or cruise, then standstill: 0.01 and 0.01 s in the K, L, N and E83 images, 0 and 0.46 in A and B, 0.24 and 0.32 in C, 0 and 0 in M56. [bin: 4560BO00*, 4570LO00*]

- **Always on, or on with the AC button:** raise the rpm tables above any rpm the engine reaches. The format ends at 8160 rpm. With only the AC-on tables raised, the AC button is the switch. [wiki: Siemens MS45#Toggleable exhaust pops; xdf451: ip_n_min_puc__tco__gr_mt]
- **Timed:** raise the delays `ip_t_min_pu__n__tco` and, if used, the low range table, plus the three constants for clutch, cruise and standstill. A time above `c_t_max_pu` may need that raised too, see [limits.md](limits.md#overrun-fuel-cut). The cut then follows after the set time. [wiki: Siemens MS45#Timered exhaust pops]
- Edit the table of the gearbox in the car. An automatic never reads the `_mt` tables.
- The loudness comes from spark, at 50 to 100 mg/stk in `ip_iga_bas_ron_91__n__maf` and `ip_iga_bas_ron_98__n__maf`. See [ignition.md](ignition.md). [wiki: Siemens MS45#Exhaust Pop Modifications]
- Pops need full cylinders of air and fuel burning late. Without cut, exhaust temperature rises over a long overrun; the timed version limits it to the first second or two.
- `lc_inh_puc_req` looks like a switch for the cut, but it only stops the cut state from entering the minimum torque calculation. [xdf451: lc_inh_puc_req]
- After a cut MS45 shifts the setpoint rich for a time with `ip_delta_lamb_sp_puc` to empty the catalyst of oxygen. Rich readings straight after an overrun are normal. [xdf450: ip_delta_lamb_sp_puc; xdf451: ip_delta_lamb_sp_puc] [assumed: the direction]

## Catalyst protection enrichment

MS45.0 and MS45.1. It works from a modelled exhaust temperature.

- Target temperature: `ip_teg_cop_sp`, 850 to 870 C. `ip_teg_cop_sp_dif` gives a time dependent offset, +20 C after 60 s. With a fault active `ip_teg_cop_sp_lim` holds, 820 to 830 C. [bin: 4560BO00S0LA2B, 4570LO00S04J2R]
- Lambda: `ip_lamb_cop`, from 1.08 down to 0.40. [bin: 4570LO00S04J2R]
- The rate limits are `c_lgrd_lamb_cop_inc` and `c_lgrd_lamb_cop_dec`. [xdf451: c_lgrd_lamb_cop_inc, c_lgrd_lamb_cop_dec]
- The result is a lambda setpoint, so it competes with `ip_lamb_fl__n`. A pull that gets richer second by second, below your table, is this function. [assumed: the minimum rule above]
- The temperature model ends at 640 mg/stk. Above it the model does not see more heat, so protection comes too late on a boosted engine. [bin: 4570LO00S04J2R] [assumed: that the last cell is held]
- No catalyst: raise `ip_teg_cop_sp` and `ip_teg_cop_sp_lim` out of the way and put the fuel you want into the lambda tables. Exhaust valves and turbine still need it.

## E85 and other fuels

MS45.0 and MS45.1.

1. Scale `c_mff_fac` relative to stock. Factor for pure E85 against petrol: 14.7 / 9.8 = 1.50. New value in the XDF view: 0.0705 x 1.50 = 0.1058. The 16-bit item ends at 1.86 times stock. [xdf451: c_mff_fac] [bin: 4570LO00S04J2R] [assumed: 9.8 is the wiki's stoichiometric value for E85]
2. Typing 9.8 into the wiki's AFR view, or into the RomRaider table, lands on the same count. [wiki: Siemens MS45#E85]
3. Lambda targets stay lambda. Gasoline targets are a valid start.
4. `ip_mffpr_cst` and `ip_mff_cst` are fuel masses, so `c_mff_fac` does not scale them. Raise them by hand: x 1.5 warm, more below 10 C, where the wiki sees the greatest need. [wiki: Siemens MS45#E85] [assumed: that they bypass c_mff_fac]
5. Injector time rises by 1.5. The worked example above goes from 80 to about 120 % duty: stock injectors cannot do E85 at full load.
6. The wiki's other way is 30 to 40 % more in `c_fac_mff_ti_stnd_1` and `c_fac_mff_ti_stnd_2`. **With stock injectors it does not fit in 16 bits:** the B30 constant can grow by 21.8 %, M56 by 17.0 %, B25 by 1.9 %. It is also less than the 50 % that E85 needs, so the trims have to add 7 to 15 %. It is possible only with larger injectors, and it scales start fuel too. Use one way, not both. [wiki: Siemens MS45#E85] [bin: 4570LO00S04J2R, 4570LO00S0OI3N, 4560BO00S0KA2B]
7. For blends: factor = blend stoichiometric need / petrol need. E50 is close to 1.25. There is no ethanol sensor input in the stock items. [assumed: arithmetic; no such item found in either XDF]
8. `ip_ti_cor_maf_sp_wf` is a time and does not follow `c_mff_fac`. Multiply its cells by the same factor, 1.5 for E85. Otherwise the tip-in is short of fuel. [xdf451: ip_ti_cor_maf_sp_wf] [assumed: from the stock values, see "Transient fuel"]

## Fixed setpoints for bench work

MS45.0 and MS45.1. All three switches are 0 in stock images. [bin: 4560BO*, 4570LO*]

| Switch | Value it activates |
|---|---|
| `lc_lamb_sp_man_act` | `c_lamb_sp_man`, a fixed lambda setpoint |
| `lc_mff_sp_hom_man_act` | `c_mff_sp_man`, a fixed fuel mass |
| `lc_ti_hom_man_act` | `c_ti_hom_man`, a fixed injection time |

[xdf450: lc_lamb_sp_man_act, lc_mff_sp_hom_man_act, lc_ti_hom_man_act; xdf451: lc_lamb_sp_man_act, lc_mff_sp_hom_man_act, lc_ti_hom_man_act]

A fixed setpoint of 1.0 or 0.9 on a dyno is a quick test of the MAF curve, because no table takes part. Check these three first when a customer file ignores all fuel changes.

## E60 software

4560BN00 and 4570LN00. The RomRaider definition has the basic setpoints, the full load table, both correction tables, the stoichiometric constant, prestart and cranking tables, and the overrun items. The meaning is the same, the addresses are not. [rr: 4560BN00/Full load lambda enrichment, 4560BN00/Stoichiometric air to fuel ratio, 4570LN00/Full load lambda enrichment]

## What a log shows

MS45.1 log definition. [adx: AFR-BANK1, AFR-BANK2, INJECTIONTIME-, STFTBANK1, EGTTEMP-BANK1, LOAD(MG/STK)]

- `AFR - Bank 1` is a lambda value times 14.7, whatever the fuel. On E85 read it as lambda x 14.7.
- `Injection Time - Cyl 1` with load: divide time minus dead time by the constant. The result is fuel mass; compare it with the worked example.
- `EGT Temp - Bank 1` is the model that drives catalyst protection. No sensor is behind it. [assumed: no sensor item found]
- Setpoint rich at 80 % pedal but not at 70 %: full load detection, not a table fault.
- Injection time 0 on overrun, then a short rich phase: normal cut and catalyst purge.

## Flaws to look for

- `ip_lamb_fl__n` filled with values above 1 or with AFR numbers.
- Enrichment typed as a larger number in a lambda table: that leans the engine.
- `c_mff_fac` "corrected" to 0.0680 (1/14.7) in the XDF view: 3.6 % lean everywhere, then hidden by the adaptation.
- Both `c_mff_fac` and `c_fac_mff_ti_stnd_1` raised for the same E85 change: up to 2.25 times fuel.
- E85 file with stock injectors and 30 % more in `c_fac_mff_ti_stnd_1`: the editor clips the value at 0.393, or the number wraps around to a very short time. [assumed: depends on the editor]
- Only bank 1 changed. `ip_lamb_bas_2`, `ip_mff_cor_2` and `c_fac_mff_ti_stnd_2` are separate.
- `ip_mff_cor_1` cells set to 1.000 as "neutral": 1.6 % lean. Neutral is 1.016 on screen.
- `ip_mff_cor_1` used to make a richer mixture at full load on MS45.1. The controller removes it.
- Setpoints below `c_lamb_bas_cor_min`.
- E85 file with stock `ip_mff_cst` and `ip_mffpr_cst`.
- Pops: only the `_mt` tables changed on an automatic.
- A boosted file with stock `ip_pv_max_fl__n`: lean at part pedal on boost.
