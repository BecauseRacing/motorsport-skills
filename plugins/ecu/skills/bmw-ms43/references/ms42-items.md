# BMW MS43: MS42 items and their MS43 counterparts

Contents:
- How to read and how names were matched
- Load
- Fuel
- Injectors
- Ignition
- Knock
- VANOS
- Throttle, pedal and torque
- Idle
- Lambda
- Limits
- DTC
- Logging
- Patches

Read [ms42.md](ms42.md) first for the behaviour differences and the raw value traps.

## How to read and how names were matched

Holds for MS42 0110C6 (definition v1.3) against stock MS43 430069 (v1.16).

"16x12, ms, .004" means rows x columns, unit, value per bit. A "+" or "-" term is the
offset. "same" means same name, shape and conversion; axes can still differ.

Matching, in this order:
1. Exact name.
2. MS43 names cut at 32 characters (`..._ivvt` on MS42 is `..._iv` on MS43).
3. A stray space inside an MS42 name (`ip_dri_acin_n_sp_ is__tco`).
4. Changed word order or suffix with the same description and shape (`ron_fac` to
   `fac_ron`, `c_t_iga_as_1` to `t_iga_as_0`). These pairs are inferred. [assumed:
   matched by description and shape; compare behaviour in a log]

1xN on MS42 against Nx1 on MS43 is orientation only.

## Load

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `id_maf_tab` | 256x1, kg/h, .015625 | `id_maf_tab__v_maf` | name only |
| `ip_maf_1_diag__n__tps_av` | 16x16, mg/stk, .021195 | same name | throttle axis 0-99.8 against 0-70 deg |
| `ip_maf_vo_1__map__n` to `_8` | 8x12, mg/stk, .021195 | same | rpm axis starts 544 against 320 on M54B30; MAP axis 50-1250 hPa both |
| `ip_nr_ip_maf__vo` | 8x1, .0039 | same | overlap breakpoints differ |
| `ip_vol_im__n__maf_mes`, `ip_vol_im_neg__n__maf_mes` | 6x6, dm3, .007027 + .993 | same names, plus `ip_vol_im_is__n__maf_mes`, `ip_vol_im_neg_is__n__maf_mes` | 8x6, .009348 + .9907 |
| `ip_maf_tco_cor__tco` | 8x1, .007812 | same | same |
| `c_maf_max` | mg/stk, 5.447 | none | stock 800.7 |
| `c_maf_min_diag`, `c_maf_max_diag` | kg/h, .25 | same | stock minimum 5.5 against 4 kg/h |
| `ip_maf_min_cop__n__iga_dif` | 10x6, mg/stk, 5.447 | same name | axes differ |
| `ip_maf_ign_crlc__n__maf_mes`, `c_maf_iga_hys` | 6x6, .0039; mg/stk, .021195 | same | same |
| `ip_crlc_maf_ivvt__n__maf_sub_diag`, `ip_fac_maf_sub_ivvt__maf_sub_diag` | 6x6, 6x1, .0039 | same | same |

[xdf42: *; xdf43: *; bin: MS42_0110C6_E46_M52TUB28_EU3_LHD, MS43_MS430069_E46_M54B30_EU4_LHD]

## Fuel

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_tib__n__maf` | 16x12, ms, .004 | same name | .0053333; on MS42 also the cold part load map |
| none | | `ip_ti_tco_1_pl_ivvt_1__n__maf`, `ip_ti_tco_1_pl_ivvt_2__n__maf` | MS43 only |
| `ip_ti_tco_2_pl_ivvt_1__n__maf`, `ip_ti_tco_2_pl_ivvt_2__n__maf` | 16x12, .004 | same | .0053333 |
| `ip_ti_tco_1_is_ivvt__n__maf`, `ip_ti_tco_2_is_ivvt__n__maf` | 6x6, .004 | same | .0053333 |
| `ip_ti_cst__n__tco`, `ip_tipr_cst__tco` | 3x8, 1x8, .004 | same | .0053333 |
| `id_ti_inc_wf__n`, `ip_ti_fast_wf_thd_min__tco` | ms, .004 | same | .0053333 |
| `ip_ti_wup__n__maf`, `ip_ti_tco_wup__tco__tco_st` | 8x8 .0039; 8x3 .0078 | same | same; MS43 adds `ip_ti_tco_wup_is__tco__tco_st` |
| `ip_ti_pvs__pvs__n` | 12x8, ms, .1285 | same | same conversion |
| `ip_ti_tco_sawup__tco`, `ip_ti_tco_sawup_is__tco` | 1x8, .0078 | `ip_ti_tco_sawup__tco__km_ctr`, `ip_ti_tco_sawup_is__tco__km_ctr` | 8x4, mileage axis added |
| `ip_ti_fac_cat_at__tco__t_ast`, `..._mt__...` | 8x8, .000244 + .5 | `ip_ti_fac_ch_at__tco__t_ast`, `..._mt__...` | name only [assumed: same conversion, shape and heating use] |
| `ip_ti_fl__n` | 1x16, .003906 | same name | MS43 subtracts 0.5; 16x1; see [ms42.md](ms42.md) |
| `c_t_max_fl` | s, .1 | `id_t_max_fl__gear`, `id_t_max_fl_at__gear` | per gear, 1 s |
| `c_n_min_fl`, `c_vs_min_fl`, `c_tco_min_fl`, `c_vs_max_fl` | 32 rpm, km/h, .75 - 48 C | same | same |
| `id_pvs_fl__n` | 1x16, deg, .4686 | same | same |
| `ip_t_puc_deacc__n__maf_mmv` | 6x4, s, .000128 | `ip_t_puc_deacc_1__n__maf_mmv` to `_5` | per gear, .00017067 |
| `ip_n_min_puc__tco` | 1x6, rpm, 32 | same | same |

[xdf42: *; xdf43: *]

## Injectors

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_ti_add_dly__vb` | 1x8, ms, .032 | same name | .042667, 8x1; battery axis same points |
| `c_ti_min_iv` | ms, .004 | same | .0053333 |
| `c_t_ti_as_1` to `c_t_ti_as_6` | .007813 | `t_ti_as_0` to `t_ti_as_5` | order differs, below |
| `ip_ti_ad_add__tco_ti_ad_add` | 5x5, .0039 | `ip_ti_ad_add_fac__tco__ti_ad_add` | name only |
| `ip_ti_ad_fac__tco__ti_ad_fac` | 5x5, .0039 | `ip_ti_ad_fac_fac__tco__ti_ad_fac` | name only |
| `c_ti_ad_add_mmv_dif` | ms, .004 | same | .0053333 |
| `c_acr_diag_iv_min`, `c_acr_diag_iv_max` | ms, .008 | same | .010667 |

[xdf42: *; xdf43: *]

Trim order. The MS43 index is the storage order: `_0` cyl 1, `_1` cyl 5, `_2` cyl 3,
`_3` cyl 6, `_4` cyl 2, `_5` cyl 4. MS42 stores `_1`, `_5`, `_3`, `_6`, `_2`, `_4` in the
same order, so the MS42 suffix is the cylinder number. Match by cylinder, never by
suffix. Same for ignition trims. [xdf43: t_ti_as_*, t_iga_as_*; xdf42: c_t_ti_as_*, c_t_iga_as_*]
[assumed: MS42 suffix = cylinder; confirm by trimming one cylinder and logging lambda]

MS42 and MS43 M54B22, B25 stock images carry matching injector data: dead time 3.6 ms
at 6 V and 0.8 ms at 12 V, minimum time 0.62 to 0.64 ms. M54B30 has its own (4.4 and
0.77 ms, minimum 0.725 ms). See [injectors.md](injectors.md). [bin: MS42_0110C6_*, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B30_EU4_LHD]

## Ignition

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_iga_ron_91_pl_ivvt__n__maf`, `ip_iga_ron_98_pl_ivvt__n__maf` | 20x16, deg, .375 - 23.625 | same | same conversion; axes 50-620 mg/stk, 600-6500 against 50-700, 320-6500 |
| `ip_iga_tco_1_pl_ivvt__n__maf` | 20x16 | same | as above |
| `ip_iga_tco_1_is_ivvt__n__maf`, `ip_iga_tco_2_is_ivvt__n__maf` | 6x6 | same | axes differ |
| `ip_igab__n__maf` | 16x12 | same | same conversion |
| `ip_td__vb`, `ip_td_ign_mpl__vb` | 1x8, ms, .004 | `ip_td_300__vb`, `ip_td_pc__vb`, `ip_td_ign_mpl_300__vb`, `_pc` | .0053333, one set per coil type |
| `id_t_igcfb_min__n__maf` | 8x6, ms, .004 | `id_t_igcfb_min_300__n__maf`, `_pc` | .0053333 |
| `c_t_iga_as_1` to `c_t_iga_as_6` | deg, .375 | `t_iga_as_0` to `t_iga_as_5` | order, see Injectors |
| `ip_iga_aj_ron91__n__maf`, `ip_iga_aj_ron98__n__maf` | 8x6 | `ip_iga_aj_ron_91__n__maf`, `..._98...` | name only |
| `ip_iga_tra_fac__tia__ron_fac` | 4x3, .0039 | `ip_fac_iga_tra__tia__fac_ron` | name only |
| `ip_iga_ad_ron__tia__tco` | 4x4, .0039 | `ip_fac_ron_ad_max__tia__tco` | name only |
| `c_ron_ad_fac_cold`, `c_cycnr_ron_fac` | .0078; count | `c_fac_ron_ad_cold`, `c_cycnr_fac_ron` | name only; same for `_hot` |
| `ip_iga_knk_diag__n__lm` | 8x8 | `ip_iga_knk_diag__n__maf` | load axis named differently, check values |
| `ip_iga_tqr__n__maf` | 9x8 | same, plus `ip_iga_tqr_amt__n__maf` | same axes; the extra one is for SMG |
| `ip_iga_optm_tco_1__n__maf`, `ip_iga_optm_tco_2__n__maf` | 16x12 | same | same conversion |
| `ip_iga_puc__n__tco` | 6x4 | same | same |
| `c_t_soi_as`, `c_t_isapwm_erg_as` | | `t_soi_as`, `t_isapwm_erg_as` | name only |

[xdf42: *; xdf43: *]

## Knock

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_fac_knk_0__n__maf` to `ip_fac_knk_5__n__maf` | 16x4, .03125 | same | load breakpoints 223, 327, 425, 501 against 223, 332, 441, 539 |
| `id_knkwb_0__n__maf` to `_5`, `id_knkwe_0__n__maf` to `_5` | 12x3 | same names | 16x4 |
| `id_fac_knks_thd__tia` | 1x6, .0078 | same | same |
| `id_iga_dec_knk_1__n`, `id_iga_dec_knk_2__n` | 1x6, -.375 | same | same |
| `id_fac_tra_cycnr_knk__n` | 1x4 | `id_fac_tra_n_cycnr_knk` | name only |

[xdf42: *; xdf43: *]

## VANOS

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_cam_sp_tco_1_in_is__n__maf_ivvt` and `_2`, `_ex` | 6x6, deg | `..._is__n__maf_iv` | name cut |
| `ip_cam_sp_tco_2_in_pl__n__maf_ivvt` and `_1`, `_ex` | 16x12, deg | `..._pl__n__maf_iv` | name cut |
| `ip_cam_sp_tco_1_in_fl__n`, `ip_cam_sp_tco_2_in_fl__n` | 16x1, .375 + 60 | same | rpm axis differs |
| `ip_cam_sp_tco_1_ex_fl__n` | 16x1, -.375 - 60 | same | rpm axis differs |
| `ip_cam_sp_add_in_ch_2_is__tco_st` | 1x8, .375 - 48 | `..._is_mt__tco`, `..._is_at__tco` | 8x4, mileage axis |
| `ip_cam_sp_add_ex_ch_2_is__tco_st` | 1x8, 48 - .375 | `..._is_mt__tco`, `..._is_at__tco` | 8x4, .375 - 48: sign flips |
| `ip_t_ivvt_adc_ex__nw_dif_ex__dly`, `ip_t_ivvt_adc_ex__nw_dif_in__dly` | 8x6, ms, .625 | `ip_t_ctl_ivvt_adc_ex__camdifex__`, `ip_t_ctl_ivvt_adc_in__camdifin__` | MS43 adds `_rtd_` maps |
| `ip_dly_rtd_ivvt_in__n__toil` | 8x8, 10*X ms | same | reads .1*X; see [ms42.md](ms42.md) |
| `ip_fac_ctl_ivvt_in__n` | 1x6, .015625 | same | reads X |
| `c_cam_op_in`, `c_cam_op_ex`, `c_cam_ini_in`, `c_cam_ini_ex`, `c_cor_cam_in_ref`, `c_cor_cam_ex_ref` | .375 based | same | same conversion; values below |
| `c_t_cam_sp_as_in`, `c_t_cam_sp_as_ex` | .375 | `t_cam_sp_as_in`, `t_cam_sp_as_ex` | name only |

[xdf42: *; xdf43: *]

Cam constants. All MS42 M52TU stock images: `c_cam_op_in` 227.9, `c_cam_ini_in` 120,
`c_cor_cam_in_ref` -1.875: the MS43 M54B22 and B25 values. M54B30 has 239.9, 126,
-7.875. [bin: MS42_0110C6_*, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B30_EU4_LHD]

## Throttle, pedal and torque

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_tps_sp_pvs_tco_1__pvs__n`, `_tco_2` | 12x12, deg, .00183 | `ip_tps_sp_pvs__pvs__n` | one map |
| `ip_isapwm_pvs_tco_1__pvs__n`, `_tco_2` | 10x12, .00153 | `ip_isapwm_pvs__pvs__n` | 12x12, one map |
| `ip_pvs_tqi_tco_1__n__tqi`, `_tco_2` | 12x12, deg | `ip_pvs_tqi__n__tqi` | one map |
| `ip_tqi_pvs_tco_1__n__pvs`, `_tco_2` | 12x12, Nm, 1 | `ip_tqi_pvs__n__pvs` | one map |
| `ip_tqi_maf__n__maf` | 16x2, Nm, 1 | same | 16x4 |
| `ip_tqfr__n__maf` | 8x2, Nm, 1 | same | 8x4, .03122 |
| `ip_add_tqfr__toil` | 1x8, Nm, 1 | `ip_tqfr_add__tco__toil` | 8x8, .03122 |
| `ip_pvs_isa_isapwm__isapwm` | 1x12, .001825 | same | same conversion |
| `ip_fac_pvs_isa__pvs_cor__n` | 12x12, .0156 | `ip_fac_pvs_isa__pvs_cor_rpl__n` | name only |
| `c_tq_stnd` | Nm, 1 | same | same, stock 400 |
| `c_tqi_max_msr` | Nm, 1 | `c_tq_max_msr` | name only |
| `c_thr_is` | deg, .4686, 1 byte | same | .00183, 2 bytes |
| `c_pvs_1_max_diag`, `c_tps_1_max_diag` | deg | `c_v_pvs_max_diag_1`, `c_v_tps_max_diag_1` | MS43 in volts |
| `c_acr_diag_mtc_min`, `c_acr_diag_mtc_max` | deg, .4688, 1 byte | same | .00729, 2 bytes |

[xdf42: *; xdf43: *]

## Idle

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_n_sp_is__tco`, `ip_dri_n_sp_is__tco` | 1x6, rpm, .25 | same | same |
| `ip_dri_acin_n_sp_ is__tco` | with a space | `ip_dri_acin_n_sp_is__tco` | name only |
| `ip_isapwm__tco` | 1x6, %, .0061 | same | same |
| `ip_isapwm_st__n__tco` | 3x8, %, .0061 | `ip_isapwm_sp_st__tco__n` | 8x4, .00153 |
| `ip_isapwm_cor_isa__isapwm_mmv` | 1x8 | `ip_isapwm_cor_isa__isapwm_tps` | input renamed |
| `c_n_isa_diag`, `ip_fac_pq_isa__isapwm` | 32 rpm; .0078 | same | same |

[xdf42: *; xdf43: *]

## Lambda

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `ip_lam_i__n__maf` | 8x8, .0039 | `ip_lam_i_1__n__maf`, `ip_lam_i_2__n__maf` | per bank; MS43 adds idle 2x2 maps |
| `ip_lam_pos_p__n__maf` | 8x8, .0039 | same | MS43 adds `ip_lam_pos_p_is__n__maf` |
| `ip_fac_lam_dly__n__maf` | 8x8, .0000305 | same | same |
| `c_lam_max`, `c_ti_ad_fac_max` | %, .001526 - 50 | same | same |
| `ip_vls_sp_dly__n__maf` | 4x4, V, .005 | same | 8x8 |

[xdf42: *; xdf43: *]

## Limits

| MS42 item | MS42 | MS43 item | Difference |
|---|---|---|---|
| `id_n_max_mt__nvs`, `id_n_max_max_mt__nvs` | 1x3, rpm, 32 | `id_n_max_mt__gear`, `id_n_max_max_mt__gear` | 6x1 by gear |
| `id_n_max_at__nvs`, `id_n_max_max_at__nvs` | 1x3 | `id_n_max_at__gear`, `id_n_max_max_at__gear` | 6x1 by gear |
| `c_n_max_vs_diag` | rpm, 32 | same | MS42: 5248 B28, 6560 B20 to B25. MS43: 5248, M54B22 6560 |
| `c_n_max_at_r` | rpm, 32 | `c_n_max_dri_rvl` | name only |
| `c_vs_max_1` | km/h | `c_vs_max_mt_1`, `c_vs_max_at_1` | split by gearbox |
| `c_vs_max_add` | km/h, .125 | same | same |
| `c_vs _n_end_is` | with a space | `c_vs_n_end_is` | name only |
| `c_vs_fac` | pulses/km, 1 | same | same |
| `c_vs_i_ac_max_fgr`, `c_ac_max_cru` | m/s2, .217 | same | .0543 |
| `c_n_min_er`, `c_n_max_er` | rpm, 32, 1 byte | same | 1 rpm, 2 bytes |
| `c_t_max_ecu` | s, X + 1 | same | s, X |
| `c_mis_max_nr_off_iv` | count | same | stock 2 both |

[xdf42: *; xdf43: *; bin: MS42_0110C6_*, MS43_MS430069_E46_M54B30_EU4_LHD]

## DTC

- MS42 has 150 code items, 134 `k_dtc_*` with German names and 16 `c_dtc_*`, one code each.
  MS43 has 647 `c_dtc_*`, up to four slots per fault. `c_abc_inc_*` 68 against 79,
  `c_abc_max_*` 78 against 86. Do not expect an MS43 DTC item to exist. All MS42 codes:
  [dtc.md](dtc.md#ms42-codes). [xdf42: k_dtc_*, c_dtc_*, c_abc_inc_*, c_abc_max_*; xdf43: c_dtc_*, c_abc_inc_*, c_abc_max_*]
- Suppression works the same way: increment to 0. [wiki: Siemens MS42#Suppressing Diagnostic Trouble Codes]

## Logging

Value ids in the MS42 v1.7 log: `RPM`, `TPS`, `ACCELERATORPED`, `MAF`, `IGNITION1` to
`IGNITION6`, `FUELPULSE1`, `FUELPULSE2`, `LAMBDA1%`, `LAMBDA2%`, `VANOSINTAKE`,
`VANOSEXHAUST`, `ENGINELOADTI`, `ENGINELOADIGA`, `ENGINELOADIVVT`, `ovigaknk1` to
`ovigaknk6`, `RONADFACTOR`, `MAPCALCULATED`, `ACTIVEVALVEOVE`. MS43 logs use different
ids, so scripts need a mapping. The scale of `FUELPULSE1`, `FUELPULSE2` is unsettled (a third too high if
the XDF is right). See [log-channels.md](log-channels.md#fuel-and-lambda). [adx42: RPM, TPS, ACCELERATORPED, MAF, IGNITION*, FUELPULSE*, LAMBDA*, VANOSINTAKE, VANOSEXHAUST, ENGINELOAD*, ovigaknk*, RONADFACTOR, MAPCALCULATED, ACTIVEVALVEOVE]

## Patches

| Patch | MS42 v1.7.1 | MS43 v2.9.2 |
|---|---|---|
| `Immobilizer Bypass`, `Clear Immobilizer Data`, `Checksum Bypass` | yes | yes |
| `M Cluster LED Support`, DS2 logging, speed and baud patches | yes | yes |
| `MAF Sensor Hack 2048kg/h` | yes | yes, also 4096 |
| `Ignition Cut Limiter`, `Alpha/N`, `MIL Knock Indicator` | yes | yes |
| `Launch Control & Rolling Anti Lag`, `Custom CAN - OLM Boost Gauge` | yes | yes |
| `Deceleration Maps Over Cruise Switch` | yes | `Fuel Cut Table Switch Over Cruise Control` |
| `Checksum Bypass (Full)`, `Force Bank 1 Injection Tables`, `Map Reduction Force Cold Maps` | yes | no (MS43 has `Map Reduction`) |
| `Boost Control`, `MAF Based Full Load Enrichment`, `Immobilizer Bypass DTC Fix`, `E3x Vehicle Speed Sensor Accuracy Improvement`, `Remove Deprecated Launch Control` | no | yes |

[patch42: *; patch43: *]

The MS42 `Immobilizer Bypass` already contains the DTC fix that is a separate patch on
MS43. [patch42: Immobilizer Bypass]

The MS42 list applies to 0110C6 and 0110C7. Patch details are in
[patchlist.md](patchlist.md). [wiki: TunerPro MS42 Community Patchlist]
