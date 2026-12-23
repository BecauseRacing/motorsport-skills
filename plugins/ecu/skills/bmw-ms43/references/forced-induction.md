# BMW MS43: forced induction on MS43 and MS42

Contents (read only the section you need):

- Choose the route
- What clips, and at what boost
- Order of work
- MAF route on 430069 and MS42
- MAP route on MS43X001
- Injectors, pump and pressure
- Fuel under boost
- Spark and knock
- Intake temperature
- Torque model and monitoring
- DISA and intake manifold
- Boost control
- What a log shows
- Flaws to look for

Holds for stock 430069, MS43X001 and MS42 0110C6 as marked in each section. "B30", "B25", "B22" = the factory E46 M54 EU4 LHD images. "TU28" = the E46 M52TUB28 MS42 image. Numbers with no marker are calculated here.

## Choose the route

| Route | Load limit | Air limit | Load sensor | Fits |
| --- | --- | --- | --- | --- |
| 1. Stock program, MAF table untouched | 1389 mg/stk | 1024 kg/h | MAF | Small supercharger, to about 0.3 bar |
| 2. Stock program + MAF 2048 patch | 1389 | 2048 | MAF | MS42; MS43 up to about 1.3 bar on a B30 (load limit near 1.5) |
| 3. Extended load 430069 | 2778 | 2048 | MAF | Only an existing B30 build on this program |
| 4. MS43X001 | 2778 | 4096 | MAP, MAF or alpha-N | **Default for a turbo MS43** |

[xdf43: ldpm_maf_8, id_maf_tab__v_maf; xdf43x: ldpm_maf_8, id_maf_tab__v_maf, c_conf_load; xdf43ext: ldpm_maf_8; patch43: MAF Sensor Hack 2048kg/h; patch42: MAF Sensor Hack 2048kg/h; wiki: Siemens MS43 Extended Load Limit]

- Route 4 takes away three weak points of the MAF route: a MAF element in or before pressurised pipes, the calculated manifold pressure, and four fuel maps in ms. It also has overboost cut.
- MS42 has no speed density program and no extended load. For more than route 2 swap to an MS43 with MS43X001. See [ms42.md](ms42.md) and [engine-swaps.md](engine-swaps.md).
- A blow-through BMW MAF does not work well: density and turbulence after a compressor are not what the table was made for. Draw-through needs a recirculating blow-off valve, otherwise metered air leaves the engine and the mixture goes rich at each shift. [assumed: general MAF behaviour / log MAF and wideband at a lift]

## What clips, and at what boost

Estimate of load per stroke at VE 0.95 and 30 C in the manifold: `load = 0.95 x k x MAP[kPa]`, with k from [ms43x.md](ms43x.md#convert-vo-tables-to-ve). Airflow = load x rpm / 5555.6.

| MAP absolute | B30 mg/stk (kg/h at 6500) | TU28 | B25 | B22 |
| --- | --- | --- | --- | --- |
| 100 kPa | 541 (632) | 507 (594) | 453 (530) | 394 (461) |
| 130 | 703 (822) | 659 (772) | 589 (689) | 513 (600) |
| 150 | 811 (949) | 761 (890) | 680 (795) | 591 (692) |
| 180 | 973 (1138) | 913 (1068) | 816 (954) | 710 (830) |
| 200 | 1081 (1265) | 1015 (1187) | 906 (1060) | 789 (923) |
| 250 | 1351 (1581) | 1268 (1484) | 1133 (1325) | 986 (1153) |

Hot charge air lowers these by about 3 % for each 10 C.

**Ceilings on the stock program, in the order they are met:**

| Ceiling | B30 | B25 | B22 | TU28 (MS42) | After it |
| --- | --- | --- | --- | --- | --- |
| Top of the VO tables | 1250 hPa | 1300 | 1200 | 1250 | Injection load stops rising: the "lean wall" |
| Injection load axis | 700 mg/stk | 600 | 550 | 625 | Pulse of the last column |
| Ignition load axis `ldpm_maf_iga_2` | 700 | 600 | 550 | 620 | Timing of the last column |
| VANOS load axis `ldpm_maf_ivvt_2` | 600 | 440 | 550 | 575 | Cam target of the last column |
| MAF diagnosis `c_maf_max_diag` | 890 kg/h | 750 | 750 | 750 | MAF fault, throttle-based load |
| MAF table | 1024 kg/h | 778 | 778 | 778 | Flat airflow |
| Load variable | 1389 mg/stk | 1389 | 1389 | 1389 | Everything flat |

[bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD; xdf43: ldpm_map_1, ldpm_maf_8, ldpm_maf_iga_2, ldpm_maf_ivvt_2, c_maf_max_diag, id_maf_tab__v_maf; xdf42: ldpm_map_21_7, ldpm_maf_4_7, ldpm_maf__iga_ron_91_pl_ivvt, ldpm_maf_ivvt__cam_sp_tco_1_ex_pl]

- The numbers are stock. Read them from the file on the car, a tuned one can hold others.
- Small blower on a stock B30 file, 0.3 bar: the VO tables end first (1250 hPa, 0.25 bar), the injection and ignition axes at about the same boost (700 mg/stk, 130 kPa). At 6500 rpm the MAF diagnosis follows near 140 kPa and the MAF table near 160. The 1.3 bar of route 2 holds only after VO tables and axes are extended and the MAF patch is in.
- 1389 mg/stk is reached near 257 kPa on a B30, 274 on a TU28, 307 on a B25, all at VE 0.95. A cold day or better cams bring it down.
- So the load variable is rarely the first problem. **The axes and the VO tables are**, and they are free to change.
- Do not halve the MAF table to hide from the limit. All load maps would have to follow. See [load.md](load.md).

**Ceilings that remain in MS43X001** as shipped (B30 image):

| Item | Ships at | Set to |
| --- | --- | --- |
| `ldpm_ve_map` | 125 kPa | Peak boost + 20 to 30 kPa |
| `c_ob_thr_ron98`, `c_ob_thr_e85` | 199.5 kPa | Target + 15 to 20 kPa |
| `c_map_max_diag` | 220.9 kPa | Overboost threshold + 30 kPa, below the end of the sensor curve |
| `ldpm_maf_8` (AFR target) | 742 mg/stk | Peak load |
| `ldpm_maf_iga_2` (ignition) | 700 | Peak load |
| `ldp_map__ti_fac_map` | 150 kPa | Peak boost, if not all 1.0 |
| `ldp_bc_map_req` | 150 kPa | Highest target |

[xdf43x: ldpm_ve_map, c_map_max_diag, c_ob_thr_ron98, c_ob_thr_e85, ldpm_maf_8, ldpm_maf_iga_2, ldp_map__ti_fac_map, ldp_bc_map_req; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]

**The MAP fault trap.** Boost above 220.9 kPa (about 1.2 bar gauge) sets the load sensor fault. The ECU then takes load from the throttle-based table `ip_maf_1_diag__n__tps_av`, which does not see boost. With the shipped B30 table that is 550 mg/stk at most while the engine breathes 1100: half the fuel at full boost. 550 is the content of the stock table, not a limit. A tuned table can hold more, so read it from the file. [xdf43x: c_map_max_diag, ip_maf_1_diag__n__tps_av; bin: MS43_MS43X001_E46_M54B30_EU4_LHD; wiki: MS43X Custom Firmware#Sensor Diagnostics]

Keep this order: **target < overboost threshold < `c_map_max_diag` < end of the sensor curve.** The margin must hold the overshoot, not only the target. [assumed: size of the steps / peak MAP in the log of a pull]

| Target, absolute | `c_ob_thr_ron98` (steps of 2.12) | `c_map_max_diag` | Sensor curve ends |
| --- | --- | --- | --- |
| 200 kPa | 218.6 | 250 | 300 |
| 220 kPa | 237.8 | 270 | 300 |

With the threshold above `c_map_max_diag` the overboost cut comes too late: the fault acts first and the engine runs lean under boost instead of being cut.

The fallback in a log [assumed: from the load path in alpha-N, where MAP is calculated / DTC 8 read after the drive]:

- `MAFTI` drops in one step at the same throttle and rpm, to the value of the table at that `TPS` and rpm. Pulse width drops with it and the wideband goes lean.
- `MAP` drops in the same step to a lower, smooth value. It is now a calculated pressure, not the sensor. **The boost did not fall.**
- The rows after the step are not VE data. In cruise the table is still the load, so trims that were small before are now large on the same throttle and rpm: negative where the table holds more than the engine breathes, positive where it holds less.
- End the evaluation just before the step. `ms43_log.py ve` leaves out what follows when it recognises the step; check the time it prints, and use `--to` if it did not. Never answer the lean peak with more fuel: raise `c_map_max_diag` and repeat the pull. When the ECU goes back to MAP is not in the sources, so switch the ignition off and clear the fault first.

## Order of work

1. Mechanical base: compression test, leak test under pressure, colder plugs, crankcase ventilation that does not feed boost into the crankcase, a boost-proof DISA or none.
2. Read the car. Log a stock pull as reference. Pick the route.
3. Sensors: MAP or MAF, intake temperature after the intercooler, wideband, fuel pressure. Check each at rest against ambient.
4. Injectors and regulator, then idle and cruise until trims are within 3 to 5 %. No boost.
5. Extend all axes of the table above and re-sample every map that uses them. Fill the new area by extrapolation, rich and retarded.
6. Raise the torque limits and the copies in the monitoring level.
7. Set overboost protection or another boost cut. Test it at low boost.
8. Spring pressure, one gear, short pulls. VE or VO first, then AFR, then spark.
9. Raise boost in steps of 10 to 15 kPa. After each step compare modelled and measured MAP, duty of the injectors, knock per cylinder.
10. Transients, launch functions and cold start last.

[assumed: working order from the dependencies of the maps]

## MAF route on 430069 and MS42

1. **Range.** Apply the MAF patch when airflow can pass 1024 kg/h, then enter the new sensor curve through the patchlist item. Raise `c_maf_max_diag`. The wiki uses 1800 kg/h for the Audi RS4 sensor. [wiki: Audi RS4 MAF Sensor Conversion; patch43: id_maf_tab__v_maf (2048kg/h); xdf43: c_maf_max_diag] Curves and wiring: [sensors.md](sensors.md).
2. **VO tables.** Move `ldpm_map_1` (MS42: `ldpm_map_21_7`) up. One axis serves all eight tables. The wiki example takes target plus 500 hPa and drops the lowest rows, because less than about 150 hPa was never seen. New rows: extrapolate from the last two, filling grows nearly in a straight line above 1000 hPa. [wiki: Siemens MS43#Extending VO Tables For Forced Induction; xdf43: ldpm_map_1; xdf42: ldpm_map_21_7]
   For a B30 at 180 kPa: 150, 250, 400, 600, 900, 1100, 1600, 2300 hPa.
3. **Injection axis** `ldpm_maf_8`. It also serves other maps, listed in [load.md](load.md). Pulses above the old end grow in a straight line with load.
4. **Ignition axis** `ldpm_maf_iga_2`, VANOS axis `ldpm_maf_ivvt_2`, optimum timing axis `ldpm_maf_iga_1`. The monitor copies `ip_iga_ref_mon` and `ip_iga_ref_mon2` have their own axes and follow the optimum maps (none on MS42).
5. **Substitute table** `ip_maf_1_diag__n__tps_av`: fill the high throttle columns with loads of low boost. In a MAF fault it is the only load. MS43: carry it into the monitor copy `ip_maf_sub_mon`. [xdf43: ip_maf_1_diag__n__tps_av, ip_maf_sub_mon]
6. **Check the model.** Fit a MAP sensor for the log and compare with the calculated pressure. If the MAF is right and the calculated pressure drifts, correct the VO tables, not the MAF. [wiki: Siemens MS43#Extending VO Tables For Forced Induction]

Full detail of the load path: [load.md](load.md).

## MAP route on MS43X001

Start from [ms43x.md](ms43x.md#first-calibration-order). The M54B22 image needs repair first: MAF table four times too high, 22 load items not halved, VE table 1 copied from table 8 ([list](ms43x.md#errors-in-the-published-images)). Extra steps for boost:

- Sensor range: at least peak boost + 30 kPa. 0261230119 reads to 300 kPa and is the shipped curve. BMW 13628637897 reads to 425 kPa: build its curve from the equation, the ready wiki table holds the 250 kPa sensor. BMW TMAP outputs are weak and need a larger pull-down on the input. All in [sensors.md](sensors.md).
- VE rows: keep 100 kPa as a row. Spread the rest evenly to the top. Start with the VE of the 100 to 120 kPa rows in all higher rows. With a turbo, back pressure lowers VE at high rpm, most in the tables for large overlap (6 to 8).
- Take the sensor signal from the plenum, not from a single runner. Never from the pipe before the throttle: that reads boost at a closed throttle.
- Alpha-N must stay safe as the fallback: fill `ip_maf_1_diag__n__tps_av` for low boost.

## Injectors, pump and pressure

Flow needed for one injector at 6500 rpm, 90 % duty, 0.5 ms dead time:

| Load | Petrol, AFR 12.0 | E85, AFR 8.2 | Pump flow, petrol | E85 |
| --- | --- | --- | --- | --- |
| 700 mg/stk | 302 cm3/min | 413 | 95 l/h | 130 l/h |
| 811 (B30, 150 kPa) | 349 | 478 | 110 | 150 |
| 973 (180 kPa) | 419 | 574 | 132 | 180 |
| 1081 (200 kPa) | 466 | 637 | 146 | 200 |
| 1351 (250 kPa) | 582 | 797 | 183 | 250 |

- These are flows **at the pressure across the injector under boost.** The stock regulator vents to atmosphere. At 200 kPa absolute the difference falls from 3.5 to 2.5 bar and the flow to 85 %, at 250 kPa to 76 %.
- For boost fit a regulator with its reference on the manifold. Then the flow is constant, and in MS43X001 `ip_ti_fac_map__map` stays at 1.0 and `c_inj_flow` is the flow at 3.5 bar. Stock B30 injectors: enter 254 cm3/min, not the shipped 272, which runs 7 % lean with this regulator: [ms43x.md](ms43x.md#fuel-pressure-reference). The pump must then deliver at 3.5 bar plus boost. [wiki: MS43X Custom Firmware#Injector Linearization]
- Pierburg regulators for the M54 fuel rail position exist for 3.0, 3.5 and 5.0 bar. More pressure adds flow with the square root: 5.0 bar gives 20 % more. [wiki: E46 Fuel Pressure Regulator Modification]
- Stock B30 injectors (254 cm3/min of gasoline at 3.5 bar) are at the limit without boost. See the duty table in [fuel.md](fuel.md).
- Rescaling on 430069 and MS42 touches many items in ms. MS43X001 needs few. Item list, dead times and the scale conflict of `ip_ti_add_dly__vb`: [injectors.md](injectors.md).
- Pump: `c_t_efp_prev` is the prime time at ignition on. Lengthen it a little for a large rail. A pump without check valve needs an external one, or cranking gets long. [wiki: Siemens MS43#Upgraded Fuel Pumps; xdf43: c_t_efp_prev]
- After the injector change correct `ip_fco_map_cor__pq_main_col` for the consumption display. [wiki: Siemens MS43#Correcting the Fuel Consumption Gauge; xdf43: ip_fco_map_cor__pq_main_col]

## Fuel under boost

- 430069 and MS42: full load enrichment `ip_ti_fl__n` depends on rpm only. It cannot tell 100 kPa from 180. Options: put the richer mixture for boost into the high load columns of the injection maps, or use the MAF Based Full Load patch on MS43 with its rpm and load table. [xdf43: ip_ti_fl__n; xdf42: ip_ti_fl__n; patch43: MAF Based Full Load Enrichment]
- Full load on 430069 starts from the pedal. A turbo makes boost at half pedal, and there the narrowband control still pulls to lambda 1. **Lower `id_pvs_fl__n` or switch to load-based detection.** [xdf43: id_pvs_fl__n] MS43X001 does it by load. [wiki: MS43X Custom Firmware#Full Load Detection]
- The full load timer `id_t_max_fl__gear` is switched off in stock files by `c_vs_max_fl` = 255 km/h (250 in both M54B22 files). Check that nobody lowered that value. [xdf43: id_t_max_fl__gear, c_vs_max_fl; wiki: Siemens MS43#Time Limited Operation; bin: MS43_MS430069_*]
- Lambda targets to start on petrol: 1.0 below 100 kPa, 0.88 at 110, 0.82 at 150, 0.78 to 0.80 at 200 kPa. [assumed: common practice for port injection turbo engines]
- Catalyst protection adds fuel at high load when timing is far from optimum. Under boost that is always the case. Switch it off with 1389 while you tune, in **both** `ip_maf_min_cop__n__iga_dif` and `ip_maf_min_cop_ron__n__iga_dif` (bad fuel), and with 987 C in `ip_temp_sub_cat_min_cop__iga_dif` and `ip_temp_sub_cat_min_cop_ron__iga` [assumed: see [limits.md](limits.md#catalyst-protection-and-catalyst-heating)]. MS42 has only the first of the four. [wiki: Siemens MS43#Catalyst Overheating Prevention; wiki: Siemens MS42; xdf43: ip_maf_min_cop__n__iga_dif, ip_maf_min_cop_ron__n__iga_dif] On MS43X001 the load maximum reads 2778.

## Spark and knock

- Stock timing ends at the last column: on a B30 21.8 degrees at 4800 rpm and 700 mg/stk in the RON98 map. **Held over 1100 mg/stk that is far too much.** Extend the axis before the first boosted pull. [bin: MS43_MS430069_E46_M54B30_EU4_LHD; xdf43: ip_iga_ron_98_pl_ivvt__n__maf]
- Start value: take off 1 to 1.5 degrees for each 10 kPa above 100 kPa, from the timing at 550 mg/stk. With compression 10.2 : 1 more, on E85 less. [assumed: common practice / knock log and dyno]
- Both octane maps need the new rows. On lasting knock the ECU fades from RON98 to RON91. If the RON91 map is untouched, its last column is the only thing between knock and more knock. Keep at least the stock gap: on a B30 at 700 mg/stk it is 12 degrees at 3000 rpm, 8 at 4800 and 3 at 6500. Under boost use no less than 4 to 6 anywhere. [wiki: Siemens MS43#Knock Detection; xdf43: ip_iga_ron_91_pl_ivvt__n__maf; bin: MS43_MS430069_E46_M54B30_EU4_LHD] [assumed: the 4 to 6 / knock log]
- Optimum timing: set `ip_iga_optm_tco_1__n__maf` and `ip_iga_optm_tco_2__n__maf` to the measured best torque, and `ip_iga_ref_mon`, `ip_iga_ref_mon2` with them. The wiki also allows the values of the RON98 map; with a CAN gearbox do not, the reductions are calculated from this reference. By the wiki the ECU pulls spark above it back; stock data shows no hard cap, see [ignition.md](ignition.md#optimum-maps-and-the-torque-model). [wiki: Siemens MS43#Optimal Ignition; xdf43: ip_iga_optm_tco_1__n__maf, ip_iga_optm_tco_2__n__maf] Names on MS43X001 end in `_ron98` and `_e85`: `ip_iga_optm_ron98__n__maf`.
- Anti-jerk retards timing at fast pedal movement. On turbo engines it was reported together with knock on tip-in. Work on the transient knock items (`tra_knk`) first. [wiki: Siemens MS43#Anti-Jerk]
- Knock windows and noise factors use `ldpm_maf_5`, which ends at 539 mg/stk (B30). Above it the ECU works with factors of a naturally aspirated engine. Check knock with headphones before you trust the retard in the log. [xdf43: ldpm_maf_5; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- Plug gap about 0.6 to 0.7 mm. Dwell may need more time at high load. [assumed: common practice]

Detail: [ignition.md](ignition.md).

## Intake temperature

- A sensor in the MAF housing or before the compressor reads ambient air, not charge air. Fit a fast sensor after the intercooler and rewrite `ip_tia__v_tia`. [xdf43: ip_tia__v_tia] Curves: [sensors.md](sensors.md).
- Hot air timing = `ip_iga_maf_n__n__maf` x `ip_fac_tia_tco__tco__tia`. On the B30 the first holds up to -7 degrees, its load axis ends at 501 mg/stk. The second is 0 up to 50 C intake air at normal coolant temperature (84 C) and 0.5 at 70 C. So at 60 C charge air the ECU removes under 3 degrees. **Raise the factor from 40 C and extend the axis.** [xdf43: ip_iga_maf_n__n__maf, ip_fac_tia_tco__tco__tia; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- `id_fac_knks_thd__tia` multiplies the threshold for **heavy** knock (level 2) only. Smaller means more sensitive. The B30 only changes at 70 C (1.98 to 1.5). [wiki: Siemens MS43#Knock Detection; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- In MAP mode temperature also corrects the air mass. Which item does it is open, see [ms43x.md](ms43x.md#ve-tables).
- MS43X001 can run the electric fan by intake temperature. See [ms43x-features.md](ms43x-features.md#radiator-fan-by-intake-temperature).

## Torque model and monitoring

- The model `ip_tqi_maf__n__maf` ends at 599 mg/stk (B30, 346 Nm at most, 313 at 6400 rpm). Above it the ECU believes torque stays there. [xdf43: ip_tqi_maf__n__maf; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- `ip_tq_max__n__pvs_cor_rpl` limits torque by pedal: 400 Nm at large pedal, 60 to 270 near closed. Part throttle boost runs into the low cells and the throttle closes. Raise the table and its copies `ip_tq_max_mon` and `ip_tq_max_mon2` together. [xdf43: ip_tq_max__n__pvs_cor_rpl, ip_tq_max_mon, ip_tq_max_mon2]
- The load check `ip_maf_sub_mon` expects 540 mg/stk at most on the B30. Boost is far above. If throttle faults appear under boost, look here first. [xdf43: ip_maf_sub_mon; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- MS42 has no monitoring copies in its definition. [xdf42: *]

Rules for the copies and their checksum: [torque-throttle.md](torque-throttle.md).

## DISA and intake manifold

- The DISA valve works with vacuum from a small hole on the inside of its base plate. Boost gets in there, damages the drive and leaks. The wiki describes a modification that closes this path. [wiki: DISA Boost Proof Modification]
- The switch points are `id_vim_fl__n_vim` and `id_vim_pl__n_vim__maf` (B30: 1 to 4000 rpm, 0 from 4050 at full load). Its part load axis ends at 525 mg/stk. With DISA removed set all cells to one state, and stop the fault with `c_abc_inc_vim` = 0. [xdf43: id_vim_fl__n_vim, id_vim_pl__n_vim__maf, c_abc_inc_vim; bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- A change of manifold volume needs a new intake model `ip_vol_im__n__maf_mes`. In MAP mode the model matters less. [xdf43: ip_vol_im__n__maf_mes]
- The BMW S58 manifold with its built-in water intercooler fits with a two-piece adapter. DISA and idle valve go. [wiki: M5x To S58 Intake Conversion#Adapter]

## Boost control

| Way | Where | Notes |
| --- | --- | --- |
| Closed loop by MAP | MS43X001, pin X60003.50 | Per gear, overboost cut. [ms43x-features.md](ms43x-features.md#boost-controller) |
| Open loop by rpm and load | 430069 patch, canister purge output | 10 Hz, no pressure feedback, no cut, axis to 539 mg/stk. [patchlist.md](patchlist.md) |
| External controller | Any, only way on MS42 | Needs its own overboost cut |

[xdf43x: c_conf_bc; patch43: Boost Control; patch42: *]

On 430069 and MS42 nothing cuts fuel at overboost. Use a pressure switch or an external controller, or keep mechanical spring pressure within what the maps cover.

## What a log shows

| Pattern | Cause |
| --- | --- |
| AFR goes lean at one pressure, load for injection flat or falling, measured load rising, calculated MAP flat at the last `ldpm_map_1` value | Top of VO tables (430069, MS42). See [load.md](load.md#what-a-log-shows) |
| AFR goes lean above one load, pulse flat | End of the injection axis |
| AFR leaner with rpm, duty above 90 % | Injectors or pump |
| AFR leaner with boost, fuel pressure minus MAP falling | Regulator without manifold reference, or pump |
| Load jumps down at full boost, fault stored; on MS43X001 MAP jumps down with it | `c_map_max_diag` or `c_maf_max_diag` |
| All injectors off for a moment, MS43X001 | Overboost. See `OBPROTSTATE` |
| Lambda trims active and 14.7 under part-pedal boost | Full load detection by pedal |
| Throttle closes while the pedal is held | Torque limit or monitoring |
| Calculated MAP differs from the sensor, 430069 | VO tables or intake volume |
| Rich spike when lifting, draw-through MAF | Blow-off valve vents to atmosphere |

[assumed: follows from the ceilings above; adx43x: OBPROTSTATE]

## Flaws to look for

- Any of the axes in the two ceiling tables still stock.
- `ldpm_map_1` raised but the VO rows not re-sampled: the same numbers now sit at higher pressure and load reads low everywhere.
- MAF patch applied, `c_maf_max_diag` still 890 or 750.
- RON98 ignition extended, RON91 not.
- `ip_tq_max__n__pvs_cor_rpl` = 65535 with stock monitoring copies.
- MS43X001 with `c_map_max_diag` 220.9 and a target above 200 kPa.
- `c_ob_thr_ron98` above `c_map_max_diag` or above the MAP sensor range.
- Upper VE rows all equal: a start value that nobody has tuned yet.
- `c_vs_max_fl` below 250 on a 430069 turbo car: the full load mixture ends after a timer.
- Dead time copied from a wiki table without a look at the scale factor.
