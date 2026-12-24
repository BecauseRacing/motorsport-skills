# BMW MS45: coming from MS43

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- The short version
- Same concept, other place
- No counterpart on MS45
- New on MS45
- Same name, other scale
- Same name, other shape or axes
- What still holds
- Habits that go wrong
- Moving a tune from MS43
- Repairing pasted hex
- Flaws to look for

For a tuner who knows MS43. MS43 facts without a marker come from the `bmw-ms43` skill, which carries their sources; MS43 numbers mean stock 430069. MS45 means MS45.0 (4560BO) and MS45.1 (4570LO), unless a line says otherwise.

## The short version

1. The pedal asks for **torque**, not for an angle. There is no pedal to throttle table.
2. Fuel tables hold **mass and lambda**, not milliseconds.
3. An air model with DISA, cams and manifold volume sits between the torque request and the throttle.
4. A second torque calculation watches the first one, with its own sum in the file.
5. About 700 item names are common with MS43. **Not one address is meant to match**, and some of these names have another scale.

Counted: the MS43 definition has about 3,750 items. 748 of the names also exist in the MS45.0 definition and 690 in the MS45.1 one, out of about 5,460 and 5,710. [xdf450: *; xdf451: *] So nine of ten MS45 items are new to you.

## Same concept, other place

| Subject | MS43 | MS45 | Page |
| --- | --- | --- | --- |
| Pedal | `ip_tps_sp_pvs__pvs__n`, `ip_isapwm_pvs__pvs__n`: deg throttle and % valve duty | `ip_fac_tq_req_driv`: share of available torque | [torque-throttle.md](torque-throttle.md#pedal-maps) |
| Pedal unit | deg PVS | % | same |
| Sport switch | one set of driver's wish tables | `ip_fac_tq_req_driv_rng_l` | same |
| Load to throttle | none, the throttle comes first | `ip_maf_sp`, manifold model, `ip_tps_sp_mdl_bas` | [load.md](load.md#the-intake-manifold-model) |
| Base fuel | `ip_ti_tco_2_pl_ivvt_1__n__maf` and others, ms | load x `c_mff_fac` / lambda, corrected by `ip_mff_cor_1`, `ip_mff_cor_2` | [fuel.md](fuel.md#the-fuel-path-step-by-step) |
| Injector size | rescale of all ms tables | `c_fac_mff_ti_stnd_1`, `c_fac_mff_ti_stnd_2` | [injectors.md](injectors.md) |
| Dead time | `ip_ti_add_dly__vb` | `ip_ti_add_dly` | [injectors.md](injectors.md#dead-time) |
| Full load fuel | `ip_ti_fl__n`, added fraction | `ip_lamb_fl__n`, lambda | [fuel.md](fuel.md#lambda-targets) |
| Catalyst protection | `ip_ti_cop_nr_*` by rpm, load and spark | lambda from a modelled exhaust temperature, `ip_teg_cop_sp`, `ip_lamb_cop` | [fuel.md](fuel.md#catalyst-protection-enrichment) |
| Spark, warm | `ip_iga_ron_98_pl_ivvt__n__maf`, `ip_iga_ron_91_pl_ivvt__n__maf` | `ip_iga_bas_ron_98__n__maf`, `ip_iga_bas_ron_91__n__maf` | [ignition.md](ignition.md#which-map-is-active) |
| Spark, cold and idle | own maps | none, the same base maps | same |
| Spark, VANOS fault | `ip_igab__n__maf`, `ip_igab_is__n__maf` | `ip_iga_bas__n__maf` only | same |
| Spark on overrun | `ip_iga_pu__n__tco`, `ip_iga_puc__n__tco` | a minimum, `ip_iga_min_n_maf_pu` | [ignition.md](ignition.md#overrun) |
| Optimum spark | `ip_iga_optm_tco_*` | `ip_iga_ref__n__maf` plus corrections | [ignition.md](ignition.md#reference-spark) |
| Dwell | `ip_td_pc__vb`, `ip_td_300__vb` by coil type | one table, `ip_td__vb` | [ignition.md](ignition.md#dwell-and-multispark) |
| Idle target | `ip_n_sp_is__tco` and three more | the same four without the `__tco` | [idle.md](idle.md#target-speed) |
| Idle control | % valve duty, `ip_isapwm_p_is__n_dif_cor` | Nm, `ip_p_d_is`, `ip_tq_i_is` | [idle.md](idle.md#the-controller) |
| Friction | `ip_tqfr__n__maf` | `ip_tqfr` | [torque-throttle.md](torque-throttle.md#losses-and-corrections) |
| Rev limit | soft `id_n_max_mt__gear` + hard `id_n_max_max_mt__gear`, gears 0 to 5 | `id_n_max_mt` + offset `c_add_n_max_fcut`, cells 0 to 8 | [limits.md](limits.md#how-the-rev-limiter-works) |
| Speed limit | `c_vs_max_mt_1` + `c_vs_max_add` for the pump, off by `c_n_min_vs_max` | `c_vs_max`, 255 = free | [limits.md](limits.md#vehicle-speed-limiter) |
| Overrun cut | `ip_n_min_puc__tco` | by gear and gearbox: `ip_n_min_puc__tco__gr_mt` | [limits.md](limits.md#overrun-fuel-cut) |
| DISA | tables `id_vim_fl__n_vim`, `id_vim_pl__n_vim__maf` | thresholds and six duties; on a stock M54 only `c_n_vim_h` switches, and nothing in the five images with all duties 0 | [devices.md](devices.md#disa-intake-valve) |
| Checksums | program and calibration | monitoring sum, CRC-32 and RSA signature | [flashing.md](flashing.md#checksums-and-signature) |

[wiki: Siemens MS43#Drivers Wish Tables, Siemens MS43#Base Injection Maps, Siemens MS43#Full Load Enrichment, Siemens MS43#Ignition Timing Maps, Siemens MS43#Engine Speed Limiter, Siemens MS43#Vehicle Speed Limiter, Siemens MS45#Torque Maps, Siemens MS45#Fuel Injection Maps, Siemens MS45#Basic Timing Maps, Siemens MS45#Engine Speed Limiter, Siemens MS45#Vehicle Speed Limiter, Siemens MS45#Checksums and Signatures; xdf450: ip_fac_tq_req_driv, ip_maf_sp, ip_tps_sp_mdl_bas, ip_lamb_fl__n, ip_iga_ref__n__maf, ip_td__vb, ip_p_d_is, c_add_n_max_fcut, c_n_vim_*]

## No counterpart on MS45

Do not search for these. The names are in neither MS45 definition. [xdf450: *; xdf451: *]

| MS43 item | Job there | On MS45 |
| --- | --- | --- |
| `c_n_max_vs_diag` | rpm limit without speed signal | none found |
| `ip_pvs_dif_neg_fac__pvs_max__n` | dashpot | none by this name; filling and torque model do the work |
| `ip_iga_tco_1_pl_ivvt__n__maf` | cold part load spark | cold engine uses the base maps + temperature correction |
| `ip_isapwm__tco` | idle valve base duty | follows from the torque request |
| `c_isapwm_i_max` | integrator limit | `c_tq_tol_i_is`, in Nm |
| `c_n_max_hys` | limiter return | gains and `c_tqi_n_max_inc` |
| `id_n_max_vs_max_mt__gear` | rpm during speed limiting | no table: the ECU calculates N_MAX_VS_MAX, see `c_t_gear_vs_max_mt` |
| `c_cor_cam_in_ref` | cam reference offset | none by this name |
| `ip_iga_cor_cam_dif_in__cam_dif` | spark for cam error | overlap offsets, 3.0 and M56 only |
| `ldpm_*`, `ldp_*` | named shared axes | axes have addresses, not names |

[xdf450: c_tq_tol_i_is, c_tqi_n_max_inc, c_t_gear_vs_max_mt] A search of the descriptions for dashpot, cam error spark and cam reference found nothing either.

- **Shared axes are invisible on MS45.** On MS43 a common axis name warns you. Here two tables point to one address and nothing says so. Check the axis address in the XDF before you change a breakpoint.
- Community patches and the MS43X firmware are MS43 only. For MS45 only two patches are published, both for the MPC file of program `4570LO02S`: [2048 kg/h](flashing.md#the-2048-kgh-patch-in-the-mpc-file) and [a single O2 sensor](lambda.md#one-wideband-for-a-turbo-manifold). There is no MAF based enrichment patch, no ignition cut, no extended load binary, no launch control.

## New on MS45

- **Manifold model**, `ip_eff_vol_*`: slope and offset of air against pressure, by rpm and overlap. [xdf450: ip_eff_vol_*] After cam, head or manifold work this is the first thing to calibrate. MS43 has only overlap tables for the load.
- **Lambda targets** in all states: `ip_lamb_bas_1`, `ip_lamb_bas_2`, `ip_lamb_fl__n`. [xdf450: ip_lamb_bas_1, ip_lamb_bas_2, ip_lamb_fl__n]
- **Torque reserve at idle in Nm** and learned friction in Nm.
- **Torque limit per gear**, ready but at 999 Nm: `id_tq_p_max_mt`, `id_tq_p_max_at`. [xdf450: id_tq_p_max_mt, id_tq_p_max_at]
- **Overlap offsets on spark**: a B30 does not run the RON98 cell, see [ignition.md](ignition.md#overlap-offsets).
- **Reference spark that counts**: `ip_iga_ref__n__maf` is part of the torque calculation, not a table for the display. See [torque-throttle.md](torque-throttle.md#reference-spark-and-the-torque-model).
- **Monitor copies**: 188 items ending in `_mon` between +0x240 and +0x7C7. Their sum must be right. [xdf450: val_mo3_cal_cks_high; xdf451: val_mo3_cal_cks_high]

## Same name, other scale

The most dangerous group: the item opens, looks familiar, and a pasted number is wrong. MS43 side: its 430069 definition. MS45 side: [xdf450: ip_iga_ref_mon, id_iga_dec_knk_1__n, c_toil_*, ip_toil__v_toil, c_maf_max_diagcps, c_maf_min_fsd, c_lam_max_fsd, c_tqi_amt_can_es, c_tqi_amt_can_es_mon, c_tqi_amt_diag, c_pvs_fl_accin, c_t_tco_sub_is_1, c_t_efp, ip_dist_min__tco_st, c_crlc_vb_dmtl_fil, c_tam_*, c_tq_stnd, c_tq_max_msr, c_n_max_amt_add, c_n_max_dri_rvl, c_n_sp_lgrd_is, c_cam_ini_ex, c_cam_sp_dif_max, c_accin_dly_1, c_maf_max_diag, c_vs_max_diag, c_vs_fac, c_nl_min].

| Item | MS43 | MS45 |
| --- | --- | --- |
| `ip_iga_ref_mon` and `ip_iga_ref_mon2`; all base spark | raw x 0.375 - 23.625 | raw x 0.375 - 35.625 |
| `id_iga_dec_knk_1__n`, `id_iga_dec_knk_2__n` | signed raw x -0.375: 3 deg is hex F8 | raw x 0.375: 3 deg is hex 08 |
| `c_toil_max_ect`, `ip_toil__v_toil` and other oil temperatures | raw x 0.796 - 48 | raw - 40 |
| `c_tam_min_ect`, ambient | raw x 1, signed | raw x 0.75 - 48 |
| `c_tq_stnd`, `c_tq_max_msr` | 1 Nm | 1/32 Nm, `c_tq_max_msr` with offset -1024 |
| `c_tqi_amt_diag`, `c_tqi_amt_cond_diag` | 1 Nm | 1/32 Nm |
| `c_tqi_amt_can_es`, `c_tqi_amt_can_es_mon` | **%**, 0.39 per count | **Nm**, 1/32 and 2 per count |
| `c_n_max_amt_add`, `c_n_max_amt_gp`, `c_n_max_dri_rvl` | 32 rpm per count, 1 byte | 1 rpm, 2 bytes |
| `c_n_sp_lgrd_is` | 0.25 rpm per 10 ms | 0.0625 |
| `c_n_sp_inc_cs`, `c_n_sp_dec_cs` | 0.03125 | 0.0625 |
| `c_cam_ini_ex` | raw x -0.375 - 60 | raw x -0.375 - 40 |
| `c_cam_sp_dif_max` | 0.375 deg | 0.0234 deg, 2 bytes |
| `c_accin_dly_1` | 0.1 s | 0.01 s, 2 bytes |
| `c_maf_max_diag`, `c_maf_min_diag` | 0.25 kg/h | 0.03125 kg/h |
| `c_maf_max_diagcps`, `c_maf_max_diag_sa` | 5.447 mg/stk | 0.0212 mg/stk |
| `c_maf_min_fsd` | 0.0212 mg/stk | 5.447 mg/stk |
| `c_lam_max_fsd`, `c_lam_min_fsd` | %, with offset -50 | %, twice the step, no offset |
| `c_pvs_fl_accin`, `c_pvs_slop_1`, `c_pvs_slop_2` | deg PVS | % |
| `c_t_tco_sub_is_1`, `c_t_tco_sub_is_2`, `c_t_tco_sub_puc` | 10 s | 1 s |
| `c_accin_dly_1_lock_fl` | 1 s | 0.01 s |
| `ip_dist_min__tco_st` | 1 m | 100 m |
| `c_vs_max_diag` | 0.0078 km/h, 2 bytes | 1 km/h, 1 byte |
| `c_vs_fac` | pulses per km | metres, 4 bytes; TunerPro shows 0 because the factor has too few digits |
| `c_nl_min` | 0.0000778 V | 0.0196 V |

The table holds the items a tuner meets. More time constants (`c_t_*`), sensor voltages and diagnosis limits differ too, so compare the equation of every item you carry over.

- Copy **displayed values**, never hex. A spark byte moved from MS43 to MS45 reads 12 deg lower. The other way round it reads 12 deg higher.
- Knock retard: both editors show a positive number, 3.0 stays 3.0. The raw byte is not the same. MS43 hex F8 reads **93 deg** on MS45, and one knock would take all spark out down to the limit. MS45 hex 08 reads -3 on MS43, the wrong direction. [xdf450: id_iga_dec_knk_1__n; bin: 4560BO00S0LA2B]
- Even displayed values lie in one group: one-byte load axes show 257 times too small on MS45, 1.95 for 501 mg/stk. Do not paste an MS43 load axis there. See [load.md](load.md#the-load-axis-scaling-error-in-the-xdfs). [xdf450: ip_iga_ref_vvt__n__maf; xdf451: ip_iga_ref_vvt__n__maf]
- Very small factors are rounded in the MS45 definitions, for example the injector constant. Work with ratios to stock. See [injectors.md](injectors.md#the-injector-constant-and-its-rounding).

## Same name, other shape or axes

| Item | MS43 | MS45 |
| --- | --- | --- |
| `ip_ti_wup__n__maf` | load across, rpm down | rpm across, load down |
| `ip_ti_vo_wup__tco__vo` | overlap across, coolant down | coolant across, overlap down |
| `ip_tqi_ref_mon`, `ip_tqi_ref_mon2` | 16 rows x 4 | 6 rows x 8 |
| `ip_ti_cast__tia__tco` | 2 x 8 | 2 x 10 |
| `ip_ti_tco_wup__tco__tco_st` | 8 x 3 | 3 x 8, turned |
| `id_iga_dec_knk_1__n` | 6 cells | 3 cells |
| `id_n_grd_max_knk__n` | 16 cells | 8 cells |
| `ip_mtcpwm_add__tps_sp_lih_dif` | 12 cells | 8 cells |
| ten test vectors `id_*_mon2__idx` | 10 cells | 12 cells |

[xdf450: ip_ti_wup__n__maf, ip_ti_vo_wup__tco__vo, ip_tqi_ref_mon, ip_ti_cast__tia__tco, ip_ti_tco_wup__tco__tco_st, id_iga_dec_knk_1__n, id_n_grd_max_knk__n, ip_mtcpwm_add__tps_sp_lih_dif, id_*_mon2__idx; xdf451: ip_ti_wup__n__maf, ip_ti_vo_wup__tco__vo, ip_tqi_ref_mon]

- `ip_ti_wup__n__maf` and `ip_ti_vo_wup__tco__vo` are 8x8 on both. A paste fits and is mirrored. Transpose it.
- The order in the name suffix is no proof of the axis order. Read the units.
- A 1x8 against 8x1 is only another way of drawing the same row.

## What still holds

Same name, same scale, same idea:

- MAF curve in x/64 kg/h, 256 values. The name is `id_maf_tab` here. The curves themselves are for another sensor. [xdf450: id_maf_tab; wiki: Aftermarket Upgrade Sensor Data#BMW M54B30 MAF Sensor]
- Load in mg/stk per intake stroke, and the formula kg/h x 5555.6 / rpm.
- MAF substitute map `ip_maf_1_diag__n__tps_av`, 16x16. [xdf450: ip_maf_1_diag__n__tps_av]
- Cam angles, travel and opening angles: `c_cam_adj_rng_max_in` 40.1, `c_cam_op_in` 239.9 on a 3.0. Setpoints can be compared one to one as displayed. [bin: 4560BO00S0LA2B]
- `c_n_lim_min` 7200 and `c_n_max_er` 6432. [xdf450: c_n_lim_min, c_n_max_er; bin: 4560BO00S0*]
- Two RON maps with a learned position between them. [wiki: Siemens MS43#Fuel Octane Adaptation, Siemens MS45#Basic Timing Maps]
- Name grammar: `c_`, `ip_`, `id_`, `lc_`, suffixes with two underscores. See [naming.md](naming.md).

## Habits that go wrong

| Habit from MS43 | On MS45 |
| --- | --- |
| Reshape the pedal map to open the throttle earlier | everything is requested from 70 % pedal; above that the air model decides |
| Rescale ms tables for new injectors | change `c_fac_mff_ti_stnd_1` and `c_fac_mff_ti_stnd_2`, dead time and minimum time. No fuel map. The constant has a ceiling with stock injectors: B30 +21.8 %, M56 +17 %, B25 +1.9 %, see [injectors.md](injectors.md) |
| Fix a lean spot in the fuel map first | first ask if load is right: the target is a lambda, the mass comes from air |
| Write -x % into full load for richer | `ip_lamb_fl__n` is lambda: a **smaller** number is richer |
| Copy the final spark into the optimum map | leave `ip_iga_ref__n__maf`: a copy removes idle reserve and falsifies torque |
| Raise the idle target and then the base duty | target only, plus the monitor cap, see [idle.md](idle.md#raising-the-idle) |
| Set the integrator limit in % | Nm |
| Hard limiter by `c_n_max_hys` 0 | small `c_add_n_max_fcut` |
| Speed limiter off by `c_n_min_vs_max` | `c_vs_max` = 255 |
| Overrun pops by the overrun spark map | light load columns of both RON maps, bounded by the minimum spark table |
| Block pops with one coolant table | four tables: manual or automatic, with or without A/C |
| Extend the range by editing a VO table | extend `ip_maf_sp`, the reference torque axis, its monitor copies and the model. That axis also serves `ip_iga_ref__n__maf`: refit its cells |
| Set the MAF table to zero and tune Alpha/N | the substitute map exists, but the torque model still needs correct air |
| Edit, flash, done | correct the monitoring sum and CRC. Any edit breaks the RSA signature, see [flashing.md](flashing.md#checksums-and-signature) |
| Read hex from a neighbour project | the address belongs to one software family, see [software.md](software.md) |

[wiki: Siemens MS45#Non Stock Injector Maps, Siemens MS45#Torque Maps, Siemens MS45#Exhaust Pop Modifications, Siemens MS45#Checksums and Signatures; xdf450: ip_lamb_fl__n, c_fac_mff_ti_stnd_1, c_fac_mff_ti_stnd_2, ip_maf_sp, c_add_n_max_fcut, c_vs_max]

## Moving a tune from MS43

What can go across for the same engine, as displayed values, interpolated to the new axes:

1. **VANOS setpoints.** Same angles. Then calibrate the air model for them.
2. **Spark**, as a difference to stock, not as absolute cells. MS43 warm part load maps are commanded spark. An MS45 B30 adds its overlap offsets afterwards. Subtract them, or the result is up to 9 deg off.
3. **Lambda targets.** Convert the MS43 full load factor: lambda = 1 / (1 + factor).
4. **Rev limit**: the basic and the `_h_` table, all nine cells, with `c_n_lim_min` above limit + `c_add_n_max_fcut`. See [limits.md](limits.md#raising-the-rev-limit).

What cannot: injection times, pedal maps, idle valve tables, idle gains, torque tables, MAF curve of another meter, anything as hex.

Order on the new ECU: MAF curve, injector constant, air model, lambda, VANOS, spark, idle, limits.

## Repairing pasted hex

A pasted cell shows a value, but not the one meant. Decode the byte with the MS43 equation to see what the tuner wanted, then enter that number or go back to stock.

| Item | On screen now | Meant on MS43 | Repair |
| --- | --- | --- | --- |
| base spark, RON maps | x | x + 12 deg (raw + 32) | the car's own first read. x + 12 gives the MS43 map, not the MS45 one: an MS45 B30 adds overlap offsets on top |
| `id_iga_dec_knk_1__n` | 92.6 or 93 deg (raw F7, F8) | 3.375 or 3.0 deg | the car's own first read, or 3 to 3.75 deg as in stock |
| `c_toil_max_ect` | 178 C (raw 218) | 125.5 C | 125 or 126 C |

[xdf450: ip_iga_bas_ron_98__n__maf, id_iga_dec_knk_1__n, c_toil_max_ect] [assumed: arithmetic from the equations above]

- Put the faults in order by what they do without knock. A late RON map costs torque in every cell, all the time. A wrong knock step acts only after a knock.
- No first read: take the table from a stock image with the same calibration id. This skill ships none, so the customer or the flash tool's file collection must supply it. An image of another id is a guess, see [software.md](software.md). Without either, say so and leave the table open. Do not flash the rest as if it were finished.

## Flaws to look for

- Spark 12 deg too late everywhere: hex copied from MS43. In a RON map it costs torque over the whole range, without a fault code, and is the first suspect for a flat car. A log of load and spark shows whether anything else is wrong. RON91 then stands above RON98, so knock advances the spark. See [Repairing pasted hex](#repairing-pasted-hex).
- Knock steps near 90 deg on MS45: raw bytes from MS43, where they are signed.
- Oil temperature thresholds off by 8 C at the cold end and up to 60 at the hot end: a raw byte carried over. Raw 200 is 111 C on MS43 and 160 C on MS45.
- Warm-up fuel wrong in one corner only: a mirrored 8x8 paste.
- Advice that names `ip_tps_sp_pvs__pvs__n`, `c_n_min_vs_max` or `ldpm_*` for an MS45: it was written for MS43.
- Fuel tuned by `ip_mff_cor_1` cells of 1.2 and more: somebody corrected air or injector error in the last place.
