# BMW MS45: torque, pedal and throttle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Scope and calibration groups
- Reading the numbers
- From pedal to throttle
- Pedal maps
- Slow path: torque to air to throttle
- Fast path: spark, lambda, fuel cut
- Reference spark and the torque model
- Losses and corrections
- Limits and interventions
- Process monitoring
- Which edits need a monitor copy
- One change, many effects
- Limp home
- What a log shows
- Flaws to look for

Idle control: [idle.md](idle.md). Speed limits: [limits.md](limits.md). Spark: [ignition.md](ignition.md). Load and manifold model: [load.md](load.md). Boost: [forced-induction.md](forced-induction.md). Checksums: [flashing.md](flashing.md).

## Scope and calibration groups

Item names hold for MS45.0 (4560BO) and MS45.1 (4570LO) unless a line says otherwise. Values differ, so every value names its group:

| Group | Calibration ids | Engine label |
| --- | --- | --- |
| 45.0 B30 L/N | `4560BO00S0L*`, `S0N*` | 3.0 [assumed: injector constant / engine code of the car] |
| 45.0 B30 C | `4560BO00S0C*` | 3.0 [assumed: same] |
| 45.0 B25 | `4560BO00S0A*`, `S0B*`, `S0K*` | 2.5; `S0A*` probably 2.2 with the same constant [assumed: same, see [software.md](software.md#ms450-4560bo-code-letters)] |
| 45.1 B30 | `4570LO00S01*`, `S02*`, `S0H*` | 3.0 |
| 45.1 ZHP | `4570LO00S03*`, `S04*`, `S0S*` | Performance Package 3.0 |
| 45.1 B25 | `4570LO00S05*`, `S06*`, `S0G*` | 2.5 |
| 45.1 E83 | `4570LO00S0L*`, `S0N*` | 3.0 |
| 45.1 M56 | `4570LO00S0O*`, `S0P*` | M56 |

The E83 group of MS45.1 is close to the L/N images of MS45.0: main torque, spark and VANOS tables are identical, axes included. The 45.1 B30 group shares its torque curves, reference spark and VANOS fault spark with the C images, but not RON98 or VANOS. [bin: 4560BO00S0LA2B, 4570LO00S0LJ2B, 4560BO00S0CA2R, 4570LO00S01J2R] The ZHP differs from the B30 in 12 items only: engine speed limits, `c_add_n_max_fcut`, vehicle speed limit and cruise maximum. Torque, spark and VANOS are the same. [bin: 4570LO00S01J2R, 4570LO00S03J2R]

E60 files (4560BN, 4570LN): the RomRaider definition has the two pedal maps and their monitor copies at other addresses. [rr: 4560BN00/Requested torque at clutch from driver, 4560BN00/Requested torque at clutch from driver in low range (process monitoring)] Stock values for them were not compared here.

## Reading the numbers

- Factors near 1.0 display 1.6 % too high. The definitions use 0.000031 where 1/32768 (0.0000305) fits. A displayed 1.0158 is 1.000: the raw word is 0x8000 = 32768, it fills hundreds of neutral cells. [xdf450: ip_eff_iga_add_tco_teg; bin: 4560BO00S0LA2B, 4570LO00S01J2R] The factor 0.000015 (for 1/65536) is 1.7 % too low instead: displayed 0.934 is 0.95. [xdf450: c_pq_sp_max]
- The same fault moves items with an offset of -1: a displayed 0.0158 is 0.
- `c_tqi_fac_fl` displays 1.0412 and 1.092, M56 1.0666. Corrected that is 1.025, 1.075 and 1.05. [xdf450: c_tqi_fac_fl; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N]
- Copy cells between files of one family as displayed: the fault cancels. Correct only when you calculate.
- One-byte load axes display 257 times too small in both XDFs: TunerPro shows 1.95 where 501 mg/stk is meant. Explanation and fix: [load.md](load.md#the-load-axis-scaling-error-in-the-xdfs). In this file that concerns `ip_iga_ref_vvt__n__maf` and `ip_iga_ref_temp__n__maf`. Load values on this page are real mg/stk. [xdf450: ip_iga_ref_vvt__n__maf, ip_iga_ref_temp__n__maf; xdf451: ip_iga_ref_vvt__n__maf, ip_iga_ref_temp__n__maf]

## From pedal to throttle

```
pedal % --> ip_fac_tq_req_driv --> share of available clutch torque
        --> limits, cruise, gearbox, stability control, idle, losses
        --> indicated torque request
   slow path: ip_maf_sp (Nm to mg/stk) --> manifold model --> ip_tps_sp_mdl_bas --> throttle and idle valve
   fast path: spark efficiency, fuel cut
```

[xdf450: ip_fac_tq_req_driv, ip_maf_sp, ip_tps_sp_mdl_bas] The order of the middle line is an inference from item names. [assumed: no function sheet is available / log pedal, load and throttle in slow sweeps]

There is no pedal to throttle table. The throttle angle is the result of a torque request, a load setpoint and a manifold model. The wiki puts it as "throttle is controlled based on torque demand". [wiki: Siemens MS45#Torque Maps]

## Pedal maps

`ip_fac_tq_req_driv` is 12x12, pedal % against rpm. The cell is a factor from 0 to 1 of the torque that is available, not Nm and not throttle. [xdf450: ip_fac_tq_req_driv]

Displayed cells, equal in all 4560BO images and in all 4570LO images except M56 [bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S01J2R]:

| Pedal | 1500 rpm | 3000 rpm | 4500 rpm |
| --- | --- | --- | --- |
| 5.1 % | 0.046 | 0.035 | 0.047 |
| 20.7 % | 0.43 | 0.26 | 0.19 |
| 33.2 % | 0.80 | 0.62 | 0.47 |
| 48 % | 0.95 | 0.90 | 0.86 |
| 69.9 % | 1.016 | 1.016 | 1.016 |

- Everything is requested from 70 % pedal. Full load recognition comes later: `ip_pv_max_fl__n` about 80 % above 2000 rpm. M56 falls from 74 % at 2200 rpm to 60 % at 6480. [bin: 4560BO00S0LA2B, 4570LO00S01J2R, 4570LO00S0OI2N]
- `ip_fac_tq_req_driv_rng_l` ("low range") is the steeper map, 0.48 instead of 0.26 at 20.7 % and 3000 rpm. It belongs to the sport switch. [assumed: "low range" and the switch items `c_v_sof_swi_*` / log throttle at 20 % pedal with the switch on and off]
- `lc_var_sof_swi` is 1 in the 45.0 A, B and C images and 0 in K, L, N and all 45.1 images. Its monitor twin `lc_var_sof_swi_mon` has the same value in every image: change both. The SMG flag `lc_var_sof_swi_amt` is 0 in all images. [xdf450: lc_var_sof_swi, lc_var_sof_swi_mon; xdf451: lc_var_sof_swi, lc_var_sof_swi_mon, lc_var_sof_swi_amt; bin: 4560BO00S0*, 4570LO00S0*]
- M56 has a second pedal breakpoint of 0.4 % instead of 5.1 %, 620 rpm instead of 700, and the same values in both maps, so its sport map changes nothing. [bin: 4570LO00S0OI2N]
- Both maps share both axes. Moving a pedal breakpoint moves it in both. [xdf450: ip_fac_tq_req_driv, ip_fac_tq_req_driv_rng_l]
- Cruise control uses the inverse, `ip_pv_cru` and `ip_pv_cru_rng_l`. After a pedal map change they no longer match. [xdf450: ip_pv_cru, ip_pv_cru_rng_l] Expect a step when cruise takes over. [assumed: it converts torque back into pedal / resume cruise after the edit]
- Softer or sharper pedal: edit the cells between 5 and 50 % only. Keep the 0 % column at 0 and the last column at its stock value.
- More at the top of the map gives nothing: the factor is already full.
- The change belongs in the monitor copies too, see [Which edits need a monitor copy](#which-edits-need-a-monitor-copy).

Smaller corrections on the pedal: `ip_fac_pv_bas_cor_mt`, `ip_fac_pv_bas_cor_at`, `ip_fac_pv_bas_cor_amt` and the matching `ip_fac_vs_pv_bas_cor_*` by road speed. [xdf450: ip_fac_pv_bas_cor_mt, ip_fac_pv_bas_cor_at, ip_fac_pv_bas_cor_amt, ip_fac_vs_pv_bas_cor_*]

## Slow path: torque to air to throttle

| Item | Turns | Axis end |
| --- | --- | --- |
| `ip_maf_sp` | indicated Nm and rpm into load setpoint, mg/stk | 3.0: 450 Nm. 2.5: 350 or 280 Nm. M56: 300 |
| `ip_tqi_ref__n__maf` | load and rpm into Nm at reference spark | 3.0: 750 mg/stk. 2.5: 600 or 550. M56: 596 |
| `ip_tps_sp_mdl_bas` | reduced throttle area, cm2, into throttle angle | 3.0 and M56 85 deg, 2.5 81 |
| `ip_ar_red_thr` | the inverse, throttle angle into area | |

[xdf450: ip_maf_sp, ip_tqi_ref__n__maf, ip_tps_sp_mdl_bas, ip_ar_red_thr*; bin: 4560BO00S0LA2B, 4560BO00S0AA2O, 4560BO00S0BA2O, 4570LO00S0OI2N]

- The first two are inverses of each other. Example at 3000 rpm, B30 L/N: 225 Nm asks for 395 mg/stk, and 375 mg/stk gives 214 Nm, 450 gives 257. [bin: 4560BO00S0LA2B]
- The round trip holds within about 2 Nm in stock, except in the last Nm column of the 3.0: 450 Nm asks for 736 to 956 mg/stk by rpm, the reference table ends at 750. Up to about 30 Nm are lost there. That is stock, not an edit. [bin: 4560BO00S0LA2B, 4570LO00S01J2R]
- Raise one without the other and the ECU sees more or less torque than it asked for. The idle controller, gearbox and monitor then work against the difference.
- `ip_tps_sp_mdl_bas` is described as the inverse of the area table. Another throttle body needs both. [xdf450: ip_tps_sp_mdl_bas]
- `c_tps_sp_max` is 81 deg in all images, `c_tps_max` 90. [bin: 4560BO00S0*, 4570LO00S0*]
- `c_pq_sp_max` is the pressure ratio at which the throttle opens fully: displayed 0.934, corrected 0.95. M56 0.973, corrected 0.99. [xdf450: c_pq_sp_max; bin: 4560BO00S0*, 4570LO00S0OI2N] It depends on the manifold model. Model air too low: full throttle comes too early in the pedal. Too high: it never opens fully. [wiki: Siemens MS45#Intake Manifold Model]

Method of the wiki for more air than stock [wiki: Siemens MS45#Torque Maps]:

1. Leave the Nm axis of `ip_maf_sp` and raise its mg/stk cells.
2. Raise the load axis of `ip_tqi_ref__n__maf` to match.
3. Do the same to the load axis of `ip_tqi_ref_mon`. The wiki stops here, but `ip_tqi_ref_mon2` needs it too, see [forced-induction.md](forced-induction.md#the-torque-model-for-boost).

The trap in step 2: `ip_tqi_ref__n__maf` shares its load axis with `ip_iga_ref__n__maf`, and its rpm axis also with `ip_maf_sp`. [xdf450: ip_tqi_ref__n__maf, ip_iga_ref__n__maf, ip_maf_sp; xdf451: ip_tqi_ref__n__maf, ip_iga_ref__n__maf] Stretch the axis and the reference spark stretches with it, so spark efficiency is wrong at every load. Interpolate `ip_iga_ref__n__maf` back onto the new axis. `ip_iga_ref_mon` and `ip_iga_ref_mon2` have load axes of their own that do not move, so after this they still fit. [xdf450: ip_iga_ref_mon, ip_iga_ref_mon2] Edit them only if the reference spark at a real load has changed.

## Fast path: spark, lambda, fuel cut

Torque that must go away at once is removed by spark, because the air is slow.

- `ipm_eff_iga__iga_dif`: degrees below reference spark into efficiency. `ip_iga_dif_sp__eff_iga_sp` is the inverse. [xdf450: ipm_eff_iga__iga_dif, ip_iga_dif_sp__eff_iga_sp]
- Efficiency, displayed [bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0BA2O, 4570LO00S0OI2N]:

| Retard | B30 L/N | B30 C, 45.1 B30 | 2.5 | M56 |
| --- | --- | --- | --- | --- |
| 10 deg | 0.97 | 1.02 | 0.97 | 0.95 |
| 20 deg | 0.84 | 0.96 | 0.83 | 0.79 |
| 30 deg | 0.61 | 0.79 | 0.57, A 0.61 | 0.55 |
| 40 deg | 0.31 | 0.50 | 0.30 | 0.22 |

- The C curve is flat for the first 10 deg because its reference spark lies far above the base map. [assumed: inference from both tables / none needed for tuning] See [ignition.md](ignition.md#reference-spark).
- `ip_eff_lamb__lamb_dif`: efficiency by lambda difference. One side stays neutral, the other falls. [xdf450: ip_eff_lamb__lamb_dif; bin: 4560BO00S0LA2B, 4560BO00S0BA2O] The falling side is lean of the reference. [assumed: positive = leaner / log spark while you change the lambda target]
- How far spark may go back is limited by the minimum spark tables, see [ignition.md](ignition.md#minimum-spark).
- Fuel cut per source has two switches each: `lc_inh_fcut_*` blocks it, `lc_ena_fcut_tot_*` sets a scaling factor. Blocked in stock: gearbox (`lc_inh_fcut_gs`, `lc_inh_fcut_gs_iga`) and `lc_inh_fcut_dcc`. Allowed: stability control (`lc_inh_fcut_asr`), SMG, rev limiter. [xdf450: lc_inh_fcut_*, lc_ena_fcut_tot_*; bin: 4560BO00S0LA2B, 4570LO00S01J2R]

## Reference spark and the torque model

Torque = `ip_tqi_ref__n__maf` x spark efficiency x lambda efficiency. [assumed: from descriptions and units / compare modelled torque with a dyno]

Reference spark = `ip_iga_ref__n__maf` + `ip_iga_ref_vvt__n__maf` + temperature part (`ip_iga_ref_temp__n__maf` x `ip_iga_ref_temp_fac__tia__tco`) + `ip_iga_ref_lamb__lamb_sp`. [xdf450: ip_iga_ref__n__maf, ip_iga_ref_vvt__n__maf, ip_iga_ref_temp__n__maf, ip_iga_ref_temp_fac__tia__tco, ip_iga_ref_lamb__lamb_sp] The sum is an inference from the item descriptions.

- More spark in the base map raises real torque and modelled efficiency together. It does not change the request.
- If the engine makes more torque than the model says, leave the reference tables alone unless you have a dyno value. They only have to be consistent with each other.

## Losses and corrections

- `ip_tqfr`: friction and pumping, 16x8 by load and rpm, negative Nm. The definition has the offset of -1024 here. B30 L/N, light to high load: -34 to -16 at 600 rpm, -40 to -24 at 3000, about -58 at 5500, -69 to -79 at 6500. [bin: 4560BO00S0LA2B]
- `ip_tqfr_add`: colder oil and coolant, to -78 Nm at -30 C (B30 L/N). `ip_tqfr_st` after start. `ip_tqfr_add_km_mt`, `ip_tqfr_add_km_at`: a new engine, fades with mileage. [xdf450: ip_tqfr_add, ip_tqfr_st, ip_tqfr_add_km_mt, ip_tqfr_add_km_at; bin: 4560BO00S0LA2B]
- Friction too low in the model: idle control has to add torque all the time. The learned value then runs to one of its limits, likely `c_tq_is_ad_min` because losses are negative Nm, see [idle.md](idle.md).
- An added pump, a supercharger drive or a missing alternator changes friction. The place is `ip_tqfr`, not the idle setpoint.

## Limits and interventions

| Item | Stock | Meaning |
| --- | --- | --- |
| `id_tq_p_max_mt`, `id_tq_p_max_at` | 999 Nm in all 13 cells, all images | torque limit by gear |
| `lc_tqi_p_max_inh_as` | 0 in 4560BO and in the 45.1 E83 group, 1 in 45.1 E46 and M56 | 0 = limit on |
| `ip_tq_lim_at` | 999 in 4560BO; 45.1 see below | limit by road speed, automatic |
| `c_tq_stnd`, `c_tqi_stnd_mon` | 400 Nm | torque scale for CAN |
| `c_tq_max_msr` | 1024 displayed | cap for engine drag control |

[xdf450: id_tq_p_max_mt, id_tq_p_max_at, lc_tqi_p_max_inh_as, ip_tq_lim_at, c_tq_stnd, c_tqi_stnd_mon, c_tq_max_msr; bin: 4560BO00S0*, 4570LO00S0*]

- **A free torque limit per gear.** Set `lc_tqi_p_max_inh_as` to 0 and write Nm at the clutch into the table for the gearbox. Useful for traction in gears 1 and 2 or a weak gearbox. [assumed: never used in stock, 999 everywhere / limit one gear to 150 Nm and log load]
- In the 45.1 E46 and M56 images `ip_tq_lim_at` holds 50 Nm in the first cell, 400 in the second, then about 1024. The switch is off there. If you switch the function on in an **automatic**, write 999 into this table first, or the car has 50 Nm at walking speed. The 45.1 E83 images hold 999 and 1022.8 with the switch on. [xdf451: ip_tq_lim_at; bin: 4570LO00S01J2R, 4570LO00S0OI2N, 4570LO00S0LJ2B]
- `c_tq_stnd` = 400: torque on CAN is a share of this. An engine above 400 Nm cannot report its torque. [assumed: from the description "standard torque" and the monitor twin "scaling factor for torque demands from CAN" / log the CAN torque byte at high load] The unit of the main item is 1/32 Nm, that of the monitor copy 2 Nm.
- The gearbox may ask for more torque only for a short time and within `ip_tq_max_tq_gs_inc` (50 Nm to 2000 rpm, 10 at 6000). The monitor has the same cells in `ip_tq_max_tq_gs_inc_mon`. [xdf450: ip_tq_max_tq_gs_inc, ip_tq_max_tq_gs_inc_mon; bin: 4560BO00S0LA2B]
- Anti-jerk: `c_n_thd_min_aj`, `c_n_dif_aj_*`, `ip_fac_tq_aj`, `id_fac_tq_de_aj_*`. A lighter flywheel moves the speed oscillation these react to. [xdf450: c_n_thd_min_aj, c_n_dif_aj_*, ip_fac_tq_aj, id_fac_tq_de_aj_*]
- Drive-off help: `ip_tq_drof_fast`, `ip_tq_drof_slow`, `id_tq_drof_ena`. See [idle.md](idle.md#drive-off).

## Process monitoring

The ECU calculates the torque a second time from simpler tables and compares.

- **Block 1**: items ending in `_mon` lie at 0x240 to 0x7C7 of the calibration area, 188 items in each definition, axes included. The block has its own sum in `val_mo3_cal_cks_high` and `val_mo3_cal_cks_low`. [xdf450: val_mo3_cal_cks_high, val_mo3_cal_cks_low; xdf451: val_mo3_cal_cks_high, val_mo3_cal_cks_low]
- **Block 2**: items ending in `_mon2` lie outside. Only the normal CRC covers them. [xdf450: ip_tqi_ref_mon2, ip_iga_ref_mon2, ip_fac_tq_req_driv_mon2]
- `val_mo3_swi_cal_cks` = A5h switches the fault of the sum test off. Stock is 0. [xdf450: val_mo3_swi_cal_cks; bin: 4560BO00S0*, 4570LO00S0*] Correct the sum anyway: it costs nothing with a script. Order and tools: [flashing.md](flashing.md).
- Trip level of block 1: actual torque above permitted torque by more than `ip_tqi_dif_max_mon`. 70 to 100 Nm above 1500 rpm, 230 at 512 rpm. C images and M56: 50 to 90.
- **Block 2 is tighter.** `ip_tqi_dif_max_mon2`, all images except C and M56: 230 Nm at 512 rpm, 70 to 110 at 1600, and from 1792 rpm only **40** between 50 and 250 Nm, 90 outside that. C and M56: 50 and 90. Judge an error in a copy against 40 to 50 Nm. [xdf450: ip_tqi_dif_max_mon, ip_tqi_dif_max_mon2; bin: 4560BO00S0*, 4570LO00S0*]
- Time: `c_t_tqi_mon` 1.2 s, C images and M56 0.6 s; `c_t_tqi_mon2` 0.6 s in all. The description is "dead time for torque decrease": how long torque may lag behind a falling request. It is not the time to the fault. Fault counter: +2 per event to 24 (`c_abc_inc_tqi_av_mon`, `c_abc_max_tqi_av_mon`); `c_abc_max_tqi_av_mon2` is 12 in M56. How often it counts is not in the sources. [xdf450: c_t_tqi_mon, c_t_tqi_mon2, c_abc_inc_tqi_av_mon, c_abc_max_tqi_av_mon; bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4570LO00S0OI2N]
- `ip_tq_max_clu_max_mon` caps the clutch torque the monitor accepts: B30 L/N 460-490 Nm, C 374-446, 2.5 B and K images 406-488, A images 306-428, 45.1 B30 and ZHP 458-490, 45.1 B25 406-488, M56 258-356. [bin: 4570LO00S01J2R, 4570LO00S05J2R, 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0BA2O, 4560BO00S0AA2O, 4570LO00S0OI2N] A boosted engine that keeps true Nm in its tables meets this first. The wiki's method (Nm as stock, more mg/stk) avoids it.
- `c_iga_ref_vvt_cor_lim_mon`, `c_iga_ref_temp_cor_lim_mon`, `c_iga_ref_lamb_cor_lim_mon` cap the three reference spark corrections in the monitor. In every group they equal the largest stock cell. M56 differs a little: VANOS cap 15.75 with cells to 17.25. Where the table is empty the cap is 0: VANOS in the 45.1 B25, lambda in the B30 L/N. [xdf450: c_iga_ref_vvt_cor_lim_mon, c_iga_ref_temp_cor_lim_mon, c_iga_ref_lamb_cor_lim_mon; bin: 4560BO00S0*, 4570LO00S0*] Raise a correction table above its cap and the two calculations separate. [assumed: the cap is a clip / raise one table alone and read codes]

## Which edits need a monitor copy

| Main table | Block 1 copy | Block 2 copy |
| --- | --- | --- |
| `ip_fac_tq_req_driv` | `ip_fac_tq_req_driv_mon` | `ip_fac_tq_req_driv_mon2` |
| `ip_fac_tq_req_driv_rng_l` | `ip_fac_tq_req_driv_rng_l_mon` | `ip_fac_tq_req_driv_rng_l_mon2` |
| `ip_tqi_ref__n__maf` | `ip_tqi_ref_mon` | `ip_tqi_ref_mon2` |
| `ip_iga_ref__n__maf` | `ip_iga_ref_mon` | `ip_iga_ref_mon2` |
| `ipm_eff_iga__iga_dif` | `ip_eff_iga_mon` | `ip_eff_iga_mon2` |
| `ip_tqi_min_req_pu` | `ip_tqi_min_req_pu_mon` | |
| `c_tq_stnd` | `c_tqi_stnd_mon` | |
| `ip_tqfr` | `ip_tq_loss_min_mon` | |
| `ip_tqfr_add` | `ip_tqfr_add_mon` | |
| `ip_tqfr_add_km_mt`, `ip_tqfr_add_km_at` | `ip_tqfr_add_km_mon` | |
| `ip_tq_max_tq_gs_inc` | `ip_tq_max_tq_gs_inc_mon` | |
| `ip_pv_lih_max` | `c_pv_lih_max_mon` | |
| `c_n_max_mtc_lih` | `c_n_max_mtc_lih_thd_mon` | `c_n_max_mtc_lih_thd_mon2` |
| `lc_var_sof_swi` | `lc_var_sof_swi_mon` | |
| idle setpoints | `ip_n_sp_is_mon_max_mon` | |
| `ip_p_d_is` | `ip_tq_dif_p_d_is_max_mon` | |
| `c_tq_tol_i_is` | `c_tq_dif_i_is_max_mon` | |
| `c_tq_is_ad_min` | `c_tq_dif_is_ad_min_mon` | |
| `ip_tq_drof_fast`, `ip_tq_drof_slow` | `ip_tq_drof_mon` | |
| `id_tq_drof_ena` | `id_tq_drof_ena_mon` | |
| `c_n_dif_drof_max`, `c_n_dif_drof_min` | `c_n_dif_drof_max_mon`, `c_n_dif_drof_min_mon` | |
| throttle body, `ip_ar_red_thr*` | `ip_maf_sub_mon`, `ip_maf_sub_thd_mon` | |

[xdf450: ip_fac_tq_req_driv_mon*, ip_fac_tq_req_driv_rng_l_mon*, ip_tqi_ref_mon*, ip_iga_ref_mon*, ip_eff_iga_mon*, ip_tqi_min_req_pu_mon, c_tqi_stnd_mon, ip_tq_loss_min_mon, ip_tqfr_add_mon, ip_tqfr_add_km_mon, ip_tq_max_tq_gs_inc_mon, c_n_max_mtc_lih_thd_mon, c_n_max_mtc_lih_thd_mon2, lc_var_sof_swi_mon, ip_tq_dif_p_d_is_max_mon, c_tq_dif_i_is_max_mon, c_tq_dif_is_ad_min_mon, ip_tq_drof_mon, id_tq_drof_ena_mon, c_n_dif_drof_max_mon, c_n_dif_drof_min_mon, ip_maf_sub_mon, ip_maf_sub_thd_mon] The pairs come from names and descriptions. From `ip_p_d_is` down the monitor item is a limit, not a copy: it only has to allow the new main value. [assumed: no function sheet / edit one pair and read codes]

- The copies are smaller (6x8, 8x8, 1x8). Interpolate, do not paste. The wiki names only `ip_tqi_ref_mon`. [wiki: Siemens MS45#Torque Maps]
- Factory copies are not exact. The pedal copy is within 0.03 of the main map, except M56 near 0 % pedal. `ip_tqi_ref_mon` is within about 6 Nm in C, 2.5 and M56 and within 11 in the 45.1 B30. In the B30 L/N and 45.1 E83 images it is off by -13 to +29 Nm, because these carry the 2.5 monitor table.
- `ip_tqi_ref_mon2` is off by -27 to +29 Nm inside the load range of the main table in the 2.5 and B30 L/N images. `ip_iga_ref_mon2` is 2 to 20 deg off there. Block 2 of these images holds 3.0 data. So copy your **change** (difference or factor) into the copies, not the absolute main values. [bin: 4560BO00S0LA2B, 4570LO00S0LJ2B, 4560BO00S0BA2O, 4560BO00S0AA2O, 4560BO00S0CA2R]
- `ip_tqi_min_req_pu_mon` is not a scaled copy: the main table holds 0 to 7.5 Nm, the monitor 48 to 71 in C and 35 to 187 in M56. Leave it unless the main table passes it. [bin: 4560BO00S0CA2R, 4570LO00S0OI2N]
- So a match to the last digit is not needed. The size of the error against the lower trip level counts.
- No copy needed: base spark, VANOS, rev limits, fuel. [assumed: no `_mon` twin exists / watch for torque monitoring codes after the edit]
- `ip_maf_sub_mon` is load by throttle angle and rpm. Another throttle body, manifold or boost makes it wrong, see [load.md](load.md) and [forced-induction.md](forced-induction.md). [xdf450: ip_maf_sub_mon]
- Less torque than permitted never trips the monitor. A softer pedal map works without copies, a sharper one may not. [assumed: the test is one-sided, "engine torque overflow" / sharpen the map alone and read codes]

## One change, many effects

| You change | It also moves |
| --- | --- |
| load axis of `ip_tqi_ref__n__maf` | `ip_iga_ref__n__maf` |
| rpm axis of `ip_maf_sp` | `ip_tqi_ref__n__maf`, `ip_iga_ref__n__maf` |
| pedal axis of the pedal map | the sport map |
| base spark up, reference unchanged | modelled efficiency, idle reserve, gearbox torque message |
| manifold model | throttle angle at the same pedal, predicted load, fuel in transients |
| `ip_tqfr` | idle air, overrun torque, drive-off |
| more real torque, tables stock | the gearbox sees too little torque and shifts too softly |

Moved a shared axis? Resample the cells of every table on it that should stay as it was: read the old curve at the new points. Moving the load axis of `ip_tqi_ref__n__maf` and refitting only its own cells leaves `ip_iga_ref__n__maf` stretched, several degrees off.

Axis addresses in each definition: the shared axis is one address used by several tables. [xdf450: ip_maf_sp, ip_tqi_ref__n__maf, ip_iga_ref__n__maf; xdf451: ip_maf_sp, ip_tqi_ref__n__maf, ip_iga_ref__n__maf] The effects are inferences from the chain above.

## Limp home

- Pedal fault: pedal capped by `ip_pv_lih_max`: 42.6 % at 992 rpm, 30.9 from 1600 to 4000, 8.6 at 6016, all images. Monitor twin: `c_pv_lih_max_mon`. [xdf450: ip_pv_lih_max, c_pv_lih_max_mon; bin: 4560BO00S0*, 4570LO00S0*]
- Throttle fault: `c_n_max_mtc_lih` 1312 rpm. With the actuator off `ip_n_max_mtc_cur_off__pv_av` 1312 at 1.6 % pedal, 6500 from 10 %. [xdf450: c_n_max_mtc_lih, ip_n_max_mtc_cur_off__pv_av]
- `c_tps_max_diag` 20 deg: largest opening when a throttle position channel has failed. [xdf450: c_tps_max_diag]
- Brake and pedal together: `c_pvs_bls_bts_plaus_conf` = 2 is the enable, `c_pv_av_pvs_bls_bts_plaus` 14.45 % pedal the threshold. [xdf450: c_pvs_bls_bts_plaus_conf, c_pv_av_pvs_bls_bts_plaus] What 2 means is not documented. Left-foot braking is tested by holding 20 % pedal on the brake while logging throttle.

## What a log shows

Channels that exist in the published log definitions: `PVS` pedal, throttle position, engine speed, load in mg/stk, ignition timing, `GEAR`. [adx: PVS, THROTTLEPOSITI, ENGINESPEED, LOAD(MG/STK), IGNITIONTIMING, GEAR] Torque itself is not among them. The list: [log-channels.md](log-channels.md).

- Pedal 100 %, throttle under 80 deg: a limit, the manifold model or an intervention holds it. Spark normal: slow path. Spark pulled as well: fast path (gearbox, stability control, limiter).
- Throttle fully open at 50 % pedal: the model has too little air in it, or `ip_maf_sp` is too high.
- Same pedal and rpm, other throttle angle than last week: air density, temperature or adaptation, not a fault. The ECU holds torque, not angle.
- Throttle closes to about 20 deg or rpm sticks near 1300: limp home.

## Flaws to look for

- `ip_tqi_ref__n__maf` load axis stretched, `ip_iga_ref__n__maf` not refitted.
- `ip_maf_sp` raised, `ip_tqi_ref__n__maf` stock, or the other way round. Check: feed one into the other and see if you get the same Nm back.
- Monitor tables edited, sum in `val_mo3_cal_cks_high` / `val_mo3_cal_cks_low` not corrected.
- `val_mo3_swi_cal_cks` = A5h: somebody worked around the sum. Compare the whole monitor block with stock.
- `ip_tqi_dif_max_mon` or `ip_tq_max_clu_max_mon` at maximum: monitoring opened instead of the tables aligned.
- Pedal map with 1.0 in the 20 % column: an on/off pedal.
- Only the normal pedal map changed. The sport map is now the softer one.
- `lc_tqi_p_max_inh_as` = 0 in a 45.1 E46 file with `ip_tq_lim_at` untouched: 50 Nm in the first cell.
- Values corrected by 1.6 % and then written back into a file that expects the displayed scale.
