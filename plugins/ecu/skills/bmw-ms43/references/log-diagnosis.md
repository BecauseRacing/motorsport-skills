# BMW MS43: log diagnosis, engine running
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Judge the log first
- Missing power: order of checks
- Lean or rich at part load
- Trims by region
- MAF scaling
- Load clipped
- Lean or rich at full load
- Timing pulled
- Knock
- Throttle closes under power
- Limp mode
- Limiters and fuel cuts
- Flat spots and tip-in
- VANOS faults
- DISA faults
- Boost not reached
- Fallback to alpha-N on MS43X001
- What a log shows
- Flaws to look for

From symptom to cause: the pattern, the check that separates the causes, the item to change. Car that does not start, stalls or
hunts at idle: [log-diagnosis-start.md](log-diagnosis-start.md). Channel ids are those of the v2.9 ADX for 430069; the MS43X001 id
follows after a slash. MS42 v1.7 uses nearly the same ids as v2.9, but its injection time and duty may read a third too high (unsettled): [log-channels.md](log-channels.md#fuel-and-lambda). Items are 430069 unless marked X001.

## Judge the log first

1. `ms43_log.py info LOG`: rate, gaps, mapped channels. Then `events LOG --xdf X --bin B` (without the bin it cannot check the load axes, the model ceiling or the load sensor fault), then `show` or `stats` around each event with `--from`, `--to`, `--where`.
2. Which image ran, and does the ADX fit it? A v2.9 ADX on MS43X001 waits for another reply header, so expect no data. On extended load it shows half the load. [adx43: LOADMG/STK; adx43x: MAFMES] [assumed: headers compared in the files] See [logging.md](logging.md#logging-command-and-patch).
3. Warm? `COOLANTTEMP` / `TCO` above 80 C for fuel and spark work. Cold maps, warm-up and catalyst heating act before.
4. Faults stored? Read them before any theory. A MAF, throttle, VANOS or speed fault replaces values and maps.
5. State: `FD2C.7PARTLOAD`, `FD42.2`, `FD2C.9`, `LAMBDACONTROL1` / `PLSTATE`, `FLSTATE`, `PUCSTATE`, `LAMCTRL1`. An integrator is only a
   measurement while its control bit is on. [adx43: FD2C.7PARTLOAD, FD42.2, FD2C.9, LAMBDACONTROL1; adx43x: PLSTATE, FLSTATE, PUCSTATE, LAMCTRL1]
6. Not in the v2.9 log: learned trims, knock retard, misfire state, target lambda, cam targets, measured manifold pressure. `MAPCALCULATED` is a model.
   Do not conclude from their absence. Learned trims need a diagnostic tool. Cam targets are in no log: read them from the map at
   `ENGINELOADIVVT` / `MAFIVVT` and rpm, at full load from the curve by rpm. [adx43: MAPCALCULATED, ENGINELOADIVVT; adx43x: MAFIVVT]

## Missing power: order of checks

Take one full-load pull and stop at the first line that fits. Holds for all software.

| # | Look at | If | Go to |
| --- | --- | --- | --- |
| 1 | `TPS` against `ACCELERATORPED` / `PVS` | throttle lower than in the good pull | Throttle closes under power |
| 2 | `RPM` / `N` | flat or sawing at one value | Limiters and fuel cuts |
| 3 | `IGNITION1` to `IGNITION6` / `IGA1` to `IGA6` | lower than the map | Timing pulled |
| 4 | `VANOSINTAKE`, `VANOSEXHAUST` / `CAMAVIN`, `CAMAVEX` | at home or away from the map value | VANOS faults |
| 5 | wideband, `DUTYCYCLE%` / `INJDC` | off target | Lean or rich at full load |
| 6 | `LOADMG/STK` / `MAFTI` | lower than the good pull, all above fine | air: filter, DISA, valve timing, boost |

[adx43: TPS, ACCELERATORPED, RPM, IGNITION1, IGNITION6, VANOSINTAKE, VANOSEXHAUST, DUTYCYCLE%, LOADMG/STK; adx43x: PVS, N, IGA1, IGA6, CAMAVIN, CAMAVEX, INJDC, MAFTI]

## Lean or rich at part load

In closed loop lambda reads 1.00 and hides the error, up to the integrator limits of +28 and -28 % (B22 -25, the side that removes fuel). The error is integrator plus learned
trim. [bin: MS43_MS430069_E46_*M54*]

| Pattern | Cause | Separating check | Change |
| --- | --- | --- | --- |
| Integrators + at idle, near 0 at load | false air after the MAF, or dead time short | drop battery voltage by 1 V at idle: moves = dead time, stays = air | leak; `ip_ti_add_dly__vb` |
| Same % everywhere | injector scale, fuel type, rail pressure | gauge on the rail; fuel sample | group A items / X001 `c_inj_flow` |
| Error follows `MAF` in kg/h, any rpm | MAF curve | plot trim over `MAF`, not over load | MAF table |
| Error only in one rpm band, all loads | intake or cam resonance not in the base map | same band on both banks | fuel map cells / X001 VE cells |
| Error changes with cam position | VO selection or VE table | log `ACTIVEVALVEOVE` / `ACTIVEVE` beside the trim | VO or VE table in use |
| One bank | leak, sensor, injector on that bank | swap the front sensors, clear, repeat | no map change |
| Rich in patches, integrators jump both ways | purge valve | unplug it | none |
| Right warm, lean cold | cold maps or a big hidden learned trim, weighted down when cold | clear adaptations, log cold again | `ip_ti_tco_1_pl_ivvt_1__n__maf`, `_2`, warm-up |

[adx43: MAF, ACTIVEVALVEOVE, LAMBDA1%, LAMBDA2%; adx43x: ACTIVEVE; wiki: Siemens MS43#Lambda Adaptation]

Correction: new = old x (1 + trim / 100) on the axis `ENGINELOADTI`, not `LOADMG/STK`. Method: [lambda.md](lambda.md#correcting-fuel-tables-from-trims).

## Trims by region

Stop learning first, then the integrator is the whole error: `c_tco_ti_ad_min` 140, `c_n_max_cyl_lam`, `c_t_dly_i_max` and `c_t_dly_i_min` 0, clear
adaptations. [xdf43: c_n_max_cyl_lam, c_t_dly_i_max, c_t_dly_i_min]
`ms43_log.py trims LOG --xdf X.xdf --bin CAR.bin` gives sums per cell.

| Idle | Cruise | High load | Reading |
| --- | --- | --- | --- |
| + | 0 | 0 | small false air, or dead time |
| + | + | + (same) | scale |
| 0 | + | ++ | MAF reads low, or fuel pressure falls with flow |
| - | 0 | 0 | dead time long, leaking injector, purge |
| 0 | - | -- | MAF reads high, or regulator pressure high |
| both banks opposite | | | cross-over: bank maps or sensors swapped |

- Additive trim is learned below 920 rpm and 223 mg/stk on the B30; the multiplicative one above 1250 rpm. A leak that is large at idle therefore
  sits in the additive part and does little at full load. [bin: MS43_MS430069_E46_M54B30_EU4_LHD]
- X001: total = `LAM1` + `TIADFAC1` + `TIADADD1` in ms over the pulse `TIBANK1`. [adx43x: LAM1, TIADFAC1, TIADADD1, TIBANK1]
- A learned trim (diagnostic tool, X001 `TIADFAC1`) at +12 or -8 % (B22 +15, -12) is saturated. [bin: MS43_MS430069_E46_*M54*]
- Sensors swapped left to right: one integrator runs to + limit, the other to - limit, while the wideband is near 1.0 only on average.

## MAF scaling

| Pattern | Reading | Item |
| --- | --- | --- |
| Load wrong by a factor of 2 or 4 | range patch bytes and table do not match | program bytes, `id_maf_tab__v_maf`: [load.md](load.md#maf-range-hacks) |
| Load 22 to 25 % low, everything else healthy | B30 housing with the B25 or B22 curve | MAF table of the housing |
| Trim steps at one voltage | bad cell: the table is not interpolated [wiki: Siemens MS43#Mass Air Flow Sensor] | smooth that cell |
| `MAF` rises, falls and rises again in a steady pull | turbulence, reversion or a wrong element angle | housing, screen. No map |
| `MAF` flat at 1024 kg/h (B30) or 778 (B25, B22) | end of the curve | range patch |
| Load jumps to a smooth value that follows `TPS` | MAF fault, substitute table in use, codes P0102, P0103 | `c_maf_max_diag` (stock B30 890, others 750 kg/h; read the file) if airflow is real |

[adx43: MAF, TPS, LOADMG/STK; bin: MS43_MS430069_E46_*M54*]

MAF or fuel map? Error at one airflow over all rpm belongs to the MAF. Error at one load over all rpm belongs to the map or VO table.

## Load clipped

Compare four channels on one pull: `LOADMG/STK` (meter), `ENGINELOADTI` (fuel), `ENGINELOADIGA` (spark), `FUELPULSEAVG`.
[adx43: LOADMG/STK, ENGINELOADTI, ENGINELOADIGA, FUELPULSEAVG]

| Meter | Fuel load | Pulse | Ceiling | Item |
| --- | --- | --- | --- | --- |
| rises | flat or falling | flat | top of the VO tables, `MAPCALCULATED` stands at the last `ldpm_map_1` value (stock B30 1250 hPa); spark load still follows the meter | `ldpm_map_1` and all eight VO tables. Not on X001: that axis is unused there, never edit it |
| rises | rises | flat | injection axis end, B30 700 mg/stk | `ldpm_maf_8` and its maps |
| flat, falls with rpm | same | same | MAF table end, constant kg/h | range patch |
| flat at 1389 | flat | flat | load variable | X001 or extended load |
| jumps down | jumps | jumps | MAF fault | `c_maf_max_diag` |

[bin: MS43_MS430069_E46_M54B30_EU4_LHD; wiki: Siemens MS43#Ignition Load; patch43: MAF Sensor Hack 2048kg/h]

- Proof that a VO ceiling makes it lean: `LOADMG/STK` / `ENGINELOADTI` equals measured lambda / table lambda, 1 / (1 + `ip_ti_fl__n`), row by row. Then the full load table is right: extend the VO axis and all eight tables, do not add fuel by rpm. [assumed: from the load path; shift the wideband for its delay first]
- mg/stk = kg/h x 5555.6 / rpm. Check that both logged values agree before blaming a map.
- Spark at the last column (B30 700 mg/stk) is constant over load at one rpm. The VANOS axis ends at 600 (B25 440). [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD]
- `ms43_log.py events LOG --kind load-axis --xdf X --bin B` lists samples past the last axis value.
- X001 has the same axis ends in other places: `ldpm_ve_map` 125 kPa, `ldpm_maf_8` 742, `ldpm_maf_iga_2` 700 on the B30 image. [bin: MS43_MS43X001_E46_M54B30_EU4_LHD]

## Lean or rich at full load

First: is the ECU in full load? `FD42.2` / `FLSTATE` on, integrators frozen. X001 has no pedal threshold, it goes by the AFR target table. The B30 needs 66.6 degrees of pedal above 1600 rpm and, after a start, coolant above 72 C
or 120 km/h once. [adx43: FD42.2; adx43x: FLSTATE; bin: MS43_MS430069_E46_M54B30_EU4_LHD; wiki: Siemens MS43#Activation]

| Pattern | Cause | Separating check | Change |
| --- | --- | --- | --- |
| Lambda 1.00, bit off | threshold not reached | `ACCELERATORPED` peak: does the pedal reach its stop? | `id_pvs_fl__n` / X001 AFR target cell = stoichiometric |
| Lean by the same % over rpm | base map, or trims cleared since the last pull | X001 `TIADFAC1`; 430069: read them with a diagnostic tool before and after | base map, not the enrichment |
| Leaner with rpm, `DUTYCYCLE%` over 90 | injectors | duty = ms x rpm / 1200 | injectors or pressure |
| Leaner with rpm, duty under 80 | rail pressure falls | gauge in the pull | pump, filter, regulator |
| Lean above one load, pulse flat | clipped | section above | axes, VO |
| Rich only above about 4300 rpm | catalyst protection: the B30 threshold falls from 452 mg/stk at 4256 rpm to 229 at 6016, and it adds fuel without any retard | switch it off, all four tables (MS42 has only the first), pull again: leaner = this | `ip_maf_min_cop__n__iga_dif`, `ip_maf_min_cop_ron__n__iga_dif`, `ip_temp_sub_cat_min_cop__iga_dif`, `ip_temp_sub_cat_min_cop_ron__iga`: [limits.md](limits.md#catalyst-protection-and-catalyst-heating) |
| Richer in the second half of a hot session | knock or heat retard feeds the same function | `IGNITION1` lower too | fix spark first |
| Lambda goes rich first, cams move only with more pedal | separate pedal thresholds: B30 and B25 fuel 66.6, cams 69.8 degrees | cam angles against `FD42.2` | align `id_pvs_fl_ivvt__n` |
| Full load ends after some seconds at speed | timer enabled, 430069 and MS42 | `c_vs_max_fl` lowered (stock 255, B22 250) | 255 |

[adx43: ACCELERATORPED, DUTYCYCLE%, IGNITION1; bin: MS43_MS430069_E46_M54B30_EU4_LHD; wiki: Siemens MS43#Time Limited Operation, Siemens MS43#Catalyst Overheating Prevention]

New full-load cell: (1 + new factor) = (1 + old factor) x measured lambda / target lambda. X001: correct VE (MAP mode) or MAF curve (MAF mode) until measured
AFR equals `AFTARGET`; do not bend the target. [adx43x: AFTARGET]

## Timing pulled

Set the logged cylinders against the map value at `ENGINELOADIGA` / `MAFIGA` and rpm. [adx43: ENGINELOADIGA; adx43x: MAFIGA]

| Pattern | Cause | Check | Item |
| --- | --- | --- | --- |
| One cylinder 3 or 4.5 degrees lower, heals slowly | knock event | next section | |
| All equal, between the RON98 and RON91 maps | octane factor: `RONADFACTOR` / `RONADFAC` above 0 | clear adaptations, repeat | fuel, then the maps |
| All equal, falls with intake temperature | heat correction | plot spark over `INTAKEAIRTEMP` | `ip_iga_maf_n__n__maf`, `ip_fac_tia_tco__tco__tia` |
| All equal, only at part load under 3500 rpm, returns slowly after a pedal step | torque reserve (off in the stock B22) | `c_tco_pl_mres_on` and `c_tco_st_pl_mres_on` to 143.25 for the test | same two |
| All equal, only on load steps | transient knock or anti-jerk | slow ramp: gone | `ip_iga_tra_knk__n__maf`, `c_tco_min_aj` |
| All lower than the map only where it is above `ip_iga_optm_tco_2__n__maf` | pull-back to the optimum. Wiki only: stock maps pass it by up to 4.9 degrees | raise the optimum, repeat | optimum to true MBT, with `ip_iga_ref_mon`, `ip_iga_ref_mon2` |
| All off by the same amount while a cam is away from its target | cam error correction | cam angles against the map | `ip_iga_cor_cam_dif_in__cam_dif`, `_ex`: fix the cam |
| All drop at once with a wheel slip or a shift | ASC, DSC or gearbox request: `STATE_TQ_INTV`, `tqi_etcu_can` / `TQINTVASR`, `TQINTVGEAR`, `TQINTVAMT` | repeat with DSC off | none |
| Spark from neither RON map | cold blend, or VANOS fault map `ip_igab__n__maf` (not on X001) | `COOLANTTEMP`, VANOS bits | the map in use |

[wiki: Siemens MS43#Fuel Octane Adaptation, Siemens MS43#Optimal Ignition, Siemens MS43#Torque Reserve; adx43: RONADFACTOR, INTAKEAIRTEMP, STATE_TQ_INTV, tqi_etcu_can; adx43x: RONADFAC, TQINTVASR, TQINTVGEAR, TQINTVAMT; xdf43: ip_iga_cor_cam_dif_*]

Factor direction: a higher octane factor means more of the RON91 map. The definition calls the upper limit the value before switching fully to RON91.
[xdf43: ip_fac_ron_ad_max__tia__tco] `RONADFACTOR` runs 0 to 100, `RONADFAC` 0 to 1. [adx43: RONADFACTOR; adx43x: RONADFAC]

## Knock

| Software | Where to see it |
| --- | --- |
| v2.9 | difference between `IGNITION1` to `IGNITION6`. `KNOCK1VOLT`, `KNOCK2VOLT` are averaged noise levels of cylinders 3 and 4 only: no verdict, and blind for the other four |
| X001 | `IGAKNK1` to `IGAKNK6` |
| MS42 v1.7 | `ovigaknk1` to `ovigaknk6` |

[adx43: IGNITION1, IGNITION6, KNOCK1VOLT, KNOCK2VOLT; adx43x: IGAKNK1, IGAKNK6; adx42: ovigaknk1, ovigaknk6]

| Pattern | Reading | Next step |
| --- | --- | --- |
| Single 3 degree step, heals over about a second at 6000 rpm | one light event | note rpm and load, no change yet |
| Steps on steps in the same cell on every pull | real knock | 2 degrees out of that area, check lambda and intake temperature first |
| One cylinder always | plug, injector, cooling, oil | swap the plug with a neighbour: does it follow? |
| `KNOCK1VOLT` or `KNOCK2VOLT` flat near 0 at any rpm | one sensor dead, P0327 or P1327 (the wiki lists P0332 for sensor 2) | sensor bolt, wiring |
| Below 2500 rpm at light load, all cylinders at random | mechanical noise, light flywheel | raise `ip_fac_knk_0__n__maf` to `_5` only in those cells |
| Only when boost arrives | transient | `ip_iga_tra_knk__n__maf` |
| None anywhere, even with too much spark | load under `ip_maf_min_knk__n__tco`, factors raised, or load past the axis end (B30 539, B25 441, B22 398 mg/stk): detection runs on with the factors of the last column | item check, then a headset |

[bin: MS43_MS430069_E46_M54B30_EU4_LHD; xdf43: id_iga_dec_knk_1__n, ip_maf_min_knk__n__tco; wiki: Siemens MS43#Knock Detection]
Larger factors make detection less sensitive. [wiki: Siemens MS43#Knock Detection]

## Throttle closes under power

Pattern: `ACCELERATORPED` constant, `TPS` falls, load follows. Holds for MS43. [adx43: ACCELERATORPED, TPS]

| Also seen | Cause | Check | Change |
| --- | --- | --- | --- |
| 0 to 15 degrees of pedal, or boost at part pedal, no fault, `ENGINETORQUE` at the table value | torque limit `ip_tq_max__n__pvs_cor_rpl`: 60 to 374 Nm there on the B30 | raise the limit and both monitor copies to 510, repeat | the three tables together, small pedal columns |
| Above 25 degrees of pedal, `ENGINETORQUE` near 400 | same table, 400 Nm there. Only if `ip_tqi_maf__n__maf` was raised, or on a B22 (its table reaches 408) | same | the three tables together |
| Fault P1602, P1603 or P1604, `EMLLIGHT` on | monitoring: more torque than asked for longer than 0.4 s, or load above `ip_maf_sub_mon` (B30 539 mg/stk) | was only the main table changed? | `_mon` twins, `ip_tqi_ref_mon`, `ip_tqi_ref_mon2`, `ip_maf_sub_mon` |
| `STATE_TQ_INTV` / `TQINTVASR` on | ASC or DSC | wheel speeds, DSC off | none in the DME |
| First gear only | gear limit `c_conf_tq_lim_gear` = 1 (0 in all stock images) / `TQINTVGEAR` [assumed: titled Torque Intervention Gear] | item | `c_tq_max_gear` |
| P1636 to P1639 | throttle motor or position control | does `TPS` hunt at constant pedal with the engine off? | throttle body, no map |

[xdf43: ip_tq_max_mon, ip_tq_max_mon2, c_t_tqi_mon, c_tq_max_gear; bin: MS43_MS430069_E46_M54B30_EU4_LHD; wiki: Diagnostic Trouble Code Translation, Siemens MS43#Torque Management; adx43: ENGINETORQUE, EMLLIGHT, STATE_TQ_INTV; adx43x: TQINTVASR, TQINTVGEAR]

`ENGINETORQUE` is a table value from load, not a measurement. The stock table ends at 599 mg/stk: B30 346 Nm, B25 322. A boosted engine stays there
in the log, whatever the dyno says.

The v2.9 log does carry intervention bits (`STATE_TQ_INTV` for ASC and DSC, `tqi_etcu_can` for the automatic), but none for the ECU's own torque limit. On X001 there is
`TQINTVLIMIT`. [adx43: STATE_TQ_INTV, tqi_etcu_can; adx43x: TQINTVLIMIT]

MS42 has no torque limit table of this kind. [xdf42: *] A closing throttle there is ASC, a fault or the motor.

## Limp mode

| Pattern | State | Fix |
| --- | --- | --- |
| rpm will not pass about 1300 with the pedal free or barely touched | electronic throttle limp home, `c_n_max_etc_lih` 1312, `ip_n_max_diag__pvs_av` 1312 at 1.4 degrees | pedal P2120 to P2123, P2127, P2128 (the wiki lists P1120 to P1123, P1222, P1223); throttle P0121 to P0123, P0221 to P0223, P1636 to P1639 |
| Throttle never above 20 degrees | same family, `c_tps_max_diag` | same |
| Idle target near 1470 | `c_n_sp_is_lih` 1472 | same |
| Clean cut at 6496 with less than the limiter | the 6496 cells of `ip_n_max_diag__pvs_av` on an engine with a raised limiter | the fault first, then the cells |
| Load smooth, follows throttle, no boost effect | MAF or X001 load sensor fault | MAF scaling; Fallback to alpha-N |
| Cams at home, `VANOSREADY` off / `VANOSLIMPHOME` on | VANOS fault | VANOS faults |
| One cylinder dead until the car has been driven off throttle | misfire shut-off, back after 4 overrun cuts | cause of the misfire; `c_mis_max_nr_off_iv` |

[bin: MS43_MS430069_E46_*M54*; xdf43: c_mis_min_nr_puc; wiki: Diagnostic Trouble Code Translation; adx43: VANOSREADY; adx43x: VANOSLIMPHOME]

Setting the counter of such a fault to 0 removes the code, not the limp state. [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes]

## Limiters and fuel cuts

| rpm behaviour | Cause | Item |
| --- | --- | --- |
| Held flat, engine rough but not violent | soft limiter: single injectors cut [wiki: Siemens MS43#Engine Speed Limiter] | `id_n_max_mt__gear`, `id_n_max_at__gear` |
| Violent saw 32 to 128 rpm higher | hard limiter, all cylinders | `id_n_max_max_mt__gear`, `id_n_max_max_at__gear` |
| Clean cut at 5248 (B22 6560) in every gear | no valid road speed: `VEHICLESPEED` 0 | speed signal, `c_vs_fac`; `c_n_max_vs_diag` |
| Cut at another rpm in one gear | gear value, or wrong gear from speed | `GEAR`, `c_vs_fac` |
| Cut at 3520 with the clutch down | launch control | `c_n_max_lc` (patch) / X001 `c_lc_n_max` |
| Dead for a moment under boost, X001 | overboost: `OBPROTSTATE`. Fuel returns only near 100 kPa | `c_ob_thr_ron98`, `c_ob_thr_hys_ron98`; find why boost ran over |
| Fuel cut at part throttle on the way down | overrun cut `FD2C.9` / `PUCSTATE` | `ip_n_min_puc__tco`: 1024 rpm warm on the B30, 1056 on B25 and B22 |
| `VEHICLESPEED` at one value | speed limiter, B30 250, B25 255, B22 240, US and E53 206 km/h (automatic up to 245): cuts cylinders. The second stage stops the pump 5 km/h later, lean | `c_vs_max_mt_1`, `c_vs_max_at_1`, `c_vs_max_add` |

[bin: MS43_MS430069_E46_*M54*, MS43_MS43X001_E46_M54B30_EU4_LHD; adx43: VEHICLESPEED, GEAR, FD2C.9; adx43x: OBPROTSTATE, PUCSTATE; patch43: c_n_max_lc; wiki: Siemens MS43#Vehicle Speed Limiter]

A cut shows in `FUELPULSEAVG` only when all injectors are off. Single-cylinder cuts of the soft limiter do not show there; look for a lean wideband with a normal pulse. [adx43: FUELPULSEAVG]

## Flat spots and tip-in

| Pattern | Cause | Change |
| --- | --- | --- |
| Lean peak in the first 0.2 s of a pedal step | pedal enrichment | `ip_ti_pvs__pvs__n` up in 5 % steps [wiki: Siemens MS43#Tip-In Enrichment / Cylinder Rewetting] |
| Rich peak at each step after an injector change | the same table, in ms, was not scaled | multiply it by the injector scale |
| Lean for the following second, `ENGINELOADTI` lags `LOADMG/STK` | manifold model or VO tables | `ip_vol_im__n__maf_mes`, VO |
| Dip at one rpm in every gear | DISA or cam step in the full-load curves | DISA faults; `ip_cam_sp_tco_2_in_fl__n` |
| Dip when crossing about 66 to 70 degrees of pedal (X001: 392 mg/stk on the B30) | fuel, DISA and cams change to full load at different points | align part- and full-load maps there |
| Hesitation, throttle ramps slowly, mixture fine | pedal input correction or torque reserve | [torque-throttle.md](torque-throttle.md) |
| Spark drops on the step, lambda fine | transient knock, anti-jerk | `ip_iga_tra_knk__n__maf`, `c_tco_min_aj` |
| Rich and dead after lift with a turbo and draw-through MAF | blow-off to atmosphere | recirculate it |

[xdf43: ip_vol_im__n__maf_mes, ip_cam_sp_tco_2_in_fl__n; adx43: ENGINELOADTI, LOADMG/STK]

## VANOS faults

Home is 126 degrees intake on the B30, 120 on B25 and B22, and -105 exhaust. [bin: MS43_MS430069_E46_*M54*]

| Pattern | Cause | Check |
| --- | --- | --- |
| Both cams at home, no fault stored | not enabled: oil under -5 C (automatic -9.8), over 125 C at idle to 155 at 3500 rpm, supply under 10.5 V, or the delay after start | `OILTEMP`, `BATTERYVOLTAGE` |
| Both at home with a fault | limp: fuel on `ip_tib__n__maf`, spark on `ip_igab__n__maf` (X001 has neither) | codes below |
| One cam slow in both directions | seals, oil pressure | hot and cold compared |
| One cam slow in one direction | solenoid | swap test |
| Stops short of the target always at the same angle | target outside travel, or cam constants wrong | `c_cam_ini_in` minus `c_cam_adj_rng_max_in` |
| Map steps, cam overshoots, lambda swings | setpoint map too steep, or VO tables wrong | smooth the map |

[bin: MS43_MS430069_E46_*M54*; adx43: OILTEMP, BATTERYVOLTAGE; wiki: Siemens MS43#Base Injection Maps, Siemens MS43#Camshaft Calibration]

Codes: P0012 (intake) and P0015 (exhaust) come from the mechanical position check, P0011 and P0014 from the adaptation of the home position, P0010, P2088, P2089 (intake)
and P0013, P2090, P2091 (exhaust) from the solenoid circuits, P0340 and P0365 from the cam sensors. The wiki lists P1523 to P1525 and P1529 to P1531 for the solenoids, which
the MS43 images do not hold. MS42 has P1525 and P1529 there: [dtc.md](dtc.md). [xdf43: c_dtc_cam_*; bin: MS43_MS430069_E46_*M54*] [assumed: roles read from the group names]

If low-end torque is gone and the top end is normal, look at the cams before any map.

## DISA faults

Items and stock tables: [limits-devices.md](limits-devices.md#disa). Stock switch point at full load: B30 4050 rpm, B25 4120, B22 4100, moved a little by intake temperature. The table value is 1 below and 0 above. [bin: MS43_MS430069_E46_*M54*]

| Pattern | Reading |
| --- | --- |
| `DISA` / `VIMSTATE` changes, `LOADMG/STK` shows no change of slope | flap stuck, broken, or vacuum lost |
| Load low below the switch point and normal above | flap stays in the high-rpm state |
| Load normal below it and falling above | flap stays in the low-rpm state |
| P1512, P1513 | solenoid circuit only, and only the two E46 US images store the codes: all others, E39 US and E53 US too, hold 0. A broken flap sets no code |
| Load step at the switch on a manifold without DISA | tables still switch: fill both with one value |

[adx43: DISA, LOADMG/STK; adx43x: VIMSTATE; wiki: Diagnostic Trouble Code Translation]

## Boost not reached

Holds for MS43X001 with the boost controller. On 430069 the patch gives open-loop duty by load and nothing here applies. `MAPREQ` stays 0 while the controller is off. [patch43: Boost Control]

| `MAPREQ` | `BCDC` | `MAP` | Cause |
| --- | --- | --- | --- |
| 0, or low | 0 | spring pressure | 0: `c_conf_bc` 0 (as shipped). Low: request under `c_bc_map_req_thr` 110 kPa |
| low at part pedal | | | pedal factor: 49 % at 40 degrees |
| capped near 150 | | | target table and axis as shipped end at 150 kPa |
| right | at `c_bc_pwm_max` | under | turbo, leak, wastegate, back pressure. No PID work |
| right | in the middle, steady | under by a constant | pilot table low, I part low |
| right | moves | no reaction | solenoid, plumbing, output stage |
| right | falls while `MAP` is under | | temperature or gear target; check `GEAR` row |
| right | swings | swings | P too high, or signal hose too long |
| right | high | over | plumbed the other way, or wastegate too small: then overboost |

[adx43x: MAPREQ, BCDC, MAP, GEAR; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]

Boost present but no power: go through "Missing power". Typical is spark on the 700 mg/stk column or VE past the 125 kPa row.

## Fallback to alpha-N on MS43X001

Trigger: the active load sensor leaves its window, stock limits 8 and 220.9 kPa for MAP. The ECU sets DTC 8 (read out as P0102 or P0103) and runs on `ip_maf_1_diag__n__tps_av`.
[wiki: MS43X Custom Firmware#Sensor Diagnostics; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]

- Pattern: `MAFTI` jumps in one step at steady throttle, then depends on `TPS` and rpm only: it equals the `ip_maf_1_diag__n__tps_av` cell. The ceiling is that table's highest cell, 550 mg/stk in the stock B30 file. **Read the car's file**, a tuned table can hold 1000 or more. Under boost the wideband goes lean at once if the table is lower than the real load. [adx43x: MAFTI, TPS; xdf43x: ip_maf_1_diag__n__tps_av; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]
- `MAP` can step at the same moment and then no longer fit the boost gauge: treat it as a substitute value. [assumed: no source says what `MAP` shows in the fallback / compare with a separate gauge]
- It can last after the pull. Sign at cruise: trims far from those at the same rpm and pedal before the step. The sources do not say when the fault clears, see [dtc.md](dtc.md#how-a-fault-becomes-a-code). Treat every row from the step to the next ignition off as alpha-N, unless load is seen to follow `MAP` again. Cut the log there (`--to`) before any VE correction.
- Jump at the same pressure each time: `c_map_max_diag` or the sensor range. At random: plug, 5 V, ground.
- Jump at idle or on overrun: MAP under 8 kPa, sensor signal lost.
- Overboost must act first: target, then overboost threshold (`c_ob_thr_ron98`, `c_ob_thr_e85`), then `c_map_max_diag`, then the sensor range, each with room for overshoot. Shipped values are 199.5 and 220.9. [xdf43x: c_ob_thr_ron98, c_ob_thr_e85, c_map_max_diag]
- Lean or rich in cruise with DTC 8 stored: the substitute table was never filled for this engine.
- The same symptom without DTC 8: `c_conf_load` = 2, or a very smooth VE error. Read the item.
- `c_abc_inc_load` 0 hides DTC 8 **and** removes the fallback: load then follows a dead sensor.

On 430069 the matching case is a MAF fault, `c_maf_max_diag`.

## What a log shows

| Two channels | Rule |
| --- | --- |
| `LOADMG/STK` and `ENGINELOADTI` | equal in steady state, also with wrong VO tables. A gap is a ceiling, a gap in transients is the manifold model |
| `ENGINELOADTI` and `ENGINELOADIGA` | equal, or spark up to 30 above for a moment |
| `MAPCALCULATED` and `HPA` | equal within 5 % at full throttle without boost |
| `IGNITION1` and `IGNITION6` | equal unless knock or a cylinder trim `t_iga_as_*` |
| `FUELPULSE1` and `FUELPULSE2` | B30: equal within the difference of the trims. B25 and B22 bank maps differ by up to 9 % in single cells |
| X001 `MAFMES` and `MAFTI` | same rule as line 1, only with a MAF fitted |
| X001 `AFTARGET` and wideband | equal; in MAP mode the ratio is the VE correction |

[adx43: LOADMG/STK, ENGINELOADTI, ENGINELOADIGA, MAPCALCULATED, HPA, IGNITION1, IGNITION6, FUELPULSE1, FUELPULSE2; adx43x: MAFMES, MAFTI, AFTARGET; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

## Flaws to look for

Mistakes in the diagnosis itself.

- Integrator 0 % read as "fuel is right" while the control bit was off.
- Full-load lambda compared between two days with different learned trims.
- `MAPCALCULATED` used as proof of boost. It is limited by the same tables that are under suspicion.
- Cylinder multipliers `t_ti_as_*` active: they do not show in the logged pulse.
- Wideband not shifted in time: a lean cell appears one or two rpm rows too late.
- One wideband in bank 1 used to correct both banks.
- A fault caused by a patch or an open connector treated as a tuning problem. Compare with the baseline fault memory.
