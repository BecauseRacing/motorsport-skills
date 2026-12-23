# BMW MS43: naming

Contents (read only the section you need):

- Software covered
- Name anatomy
- Prefixes
- Axis part
- Index and bank suffixes
- Abbreviations
- Finding a map by keyword
- Flaws to look for

## Software covered

This file covers the item names in three inventories: stock 430069 (the XDF v1.16 names, also used by 430037, 0055, 0056, 0064 and 0066, which share most names), MS43X001 (the community firmware on 430069), and MS42 0110C6. The names are the same kind of string in all three. Where a name differs, the file says so. Counts below come from a scan of the three inventories, not from a published source.

## Name anatomy

An item name is `<prefix>_<base>[_<index>...][__<axis>[__<axis>]]`.

- The prefix gives the kind of data (table below).
- The base is the function, in short Siemens words. `ip_tib__n__maf` has base `tib`, which the XDF calls "Basic injection time" [xdf43: ip_tib__n__maf].
- Each `_` splits a word. Each `__` starts the axis list.
- Trailing `_0` to `_5`, `_1`, `_2` and similar are index or bank parts. See [Index and bank suffixes](#index-and-bank-suffixes).
- **430069 names are cut at 32 characters.** The end of a long name, often the axis part, can be missing: `ip_cam_sp_tco_1_ex_pl__n__maf_iv` stands for maf_ivvt, `ip_iga_lgrd_fac_st__tco__cycnr_s` for cycnr_st. MS43X001 has some names in a longer form. Search for the start of a name, not the whole of it.
- Names are lower case and have no spaces in 430069 and MS43X001.
- MS42 names can carry a bracketed note after the name, for example ` [No Translation]`. Some MS42 names also contain a stray space or a note inside the name, for example `ip_ti_fl__n (Lambda)` and `c_vs _max_accin`. The inventory keeps these spellings. Strip the note before you search, and spell the name exactly as the XDF has it.
- One row of the 430069 and MS43X001 inventories is a label, not a map: `-----Softwareversion-----` (a 1x6 table at 0x70042, described as for 430069 only).

## Prefixes

Prefix definitions come from the wiki key table [wiki: Siemens Keyword Translation]. The counts are items per inventory. "Kind" is the kind column of the inventory.

| Prefix | Kind | 430069 | MS43X001 | MS42 | Meaning | Example |
| --- | --- | --- | --- | --- | --- | --- |
| c_ | constant | 2236 | 2256 | 1141 | calibration data, changeable with the application system | `c_tco_st` [xdf43: c_tco_st] |
| ip_ | table | 733 | 733 | 466 | index table with interpolation (1 or 2 axes) | `ip_tib__n__maf` [xdf43: ip_tib__n__maf] |
| id_ | table | 131 | 129 | 118 | index table without interpolation: the value is picked, not blended | `id_add_knk__n` [xdf43: id_add_knk__n] |
| ldp_ | table | 386 | 394 | 219 | list of data points: one axis, used by one map (exceptions below) | `ldp_n_32__ectpwm_add` [xdf43: ldp_n_32__ectpwm_add] |
| ldpm_ | table | 218 | 222 | 185 | list of data points used repeatedly: one axis shared by several maps | `ldpm_n_11` [xdf43: ldpm_n_11] |
| t_ | constant | 26 | 25 | 6 | 24 of 25 are `t_*_as`: offsets and factors the application system adds to dwell, injection, spark, duty or distance. Not only times | `t_td_as` [xdf43: t_td_as] |
| lc_ | constant | 9 | 9 | 0 | logic calibration data, mostly on/off switches | `lc_dhp_ltc` [xdf43: lc_dhp_ltc] |
| lv_ | flag | 0 | 4 | 0 | logic variables data (MS43X001 MIL indicator flags) | `lv_mil_ind_ff_err` [xdf43x: lv_mil_ind_ff_err] |
| cal_ | constant | 3 | 3 | 0 | calibration checksums | `cal_cks` [xdf43: cal_cks] |
| schw_ | constant | 2 | 0 | 2 | German "Schwelle", threshold. MS43X001 calls the two items `c_mis_b1_thd` and `c_mis_b4_thd`. [assumed: MS42 descriptions use SCHW where the name says thd] | `schw_auss_b1` [xdf43: schw_auss_b1] |
| k_ | constant | 0 | 0 | 141 | MS42 only. Not in the wiki key table. [assumed: German "Konstante", constant] | `k_dtc_cs` [xdf42: k_dtc_cs] |
| kf_ | table | 0 | 0 | 12 | MS42 only. Not in the wiki key table. [assumed: German "Kennfeld", map] | `kf_a_neg_be_fgr__n__pwg_fgr` [xdf42: kf_a_neg_be_fgr__n__pwg_fgr] |
| acr_, uls_, tab_ | constant, table | 0 | 0 | 10 | MS42 only, no translation in the inventory (5, 3 and 2 items) | `acr_diag_set_is_nmin` [xdf42: acr_diag_set_is_nmin] |
| 8 single-item prefixes | constant | 0 | 0 | 8 | MS42 only, one item each: n_, ubel_, code_, dtp_, dif_, fp_, poti_, a_ | `code_chksum_ke` [xdf42: code_chksum_ke] |

The ip_, id_, ldp_ and ldpm_ names are the map and axis tables. Counts are rows. Three names occur twice: `t_n_perc_ecf_as` in 430069, `ldp_pow_lsh_mmv_up_i` in MS43X001 and `c_vls_sap_dly_max_down` in MS42.

The c_ names hold scalars, switches, thresholds and DTC codes. The c_ count includes the debounce items and the DTC codes, see [dtc.md](dtc.md).

## Axis part

After the first `__`, the name lists the axes of the map: `<base>__<axis 1>__<axis 2>`. In the 430069 inventory, the two-axis names are all ip_ or id_ tables (363 names).

- The first axis is the row (y) axis and the second is the column (x) axis in 360 of these 363 names. Example: `ip_tib__n__maf` has y `n` (`ldpm_n_11`, rpm) and x `maf` (`ldpm_maf_8`, mg/stk) [xdf43: ip_tib__n__maf].
- Three names carry the axes the other way round: `ip_lamb_up_cat_sa__maf_cyl__teg`, `ip_ctr_dly_tco_ex_plaus__tco_st__tia` and `ip_mres_ngrd__fac_pvs_mdres_pl__n_grd` [xdf43: ip_lamb_up_cat_sa__maf_cyl__teg, ip_ctr_dly_tco_ex_plaus__tco_st__tia, ip_mres_ngrd__fac_pvs_mdres_pl__n_grd].
- The axis item can use another word than the map name. `ip_pq_main_col_tq__n__tps_sum` has y `ldp_n_32__pq_main_col_tq` and x `ldp_mtc_sum__pq_main_col_tq` [xdf43: ip_pq_main_col_tq__n__tps_sum].

Read the x and y columns of the inventory or the XDF axis links to be sure.

An ldp_ axis names its own map after the second `__`: `ldp_n_32__ectpwm_add` is the rpm axis of `id_ectpwm_add__n__tco_sp` [xdf43: ldp_n_32__ectpwm_add]. In 430069, 380 of 386 serve one table. Six serve two: `ldp_ecfpwm_ecf__temp_ecf_up_1`, `ldp_ecfpwm_ecf__temp_ecf_up_2`, `ldp_ftl__t_rough_leak_test`, `ldp_maf__o2_int_max_at`, `ldp_n__o2_int_max_at` and `ldp_saf_kgh__temp_sap_up`.

An ldpm_ axis is meant to be shared, and 206 of 218 are. `ldpm_n_11` is the axis of 12 maps in 430069. Editing it changes all of them [xdf43: ip_tib__n__maf]. A few, such as `ldpm_pvs_1` and `ldpm_maf_6`, serve one table only.

The token n_32 is engine speed in steps of 32 rpm: n_32 axes are one byte per point, times 32 [xdf43: ldp_n_32__ectpwm_add]. The plain n axes are mostly two bytes with 1 rpm steps. A new breakpoint on an n_32 axis must be a multiple of 32.

## Index and bank suffixes

- **Cylinder index, `_0` to `_5`.** The index is the position in the firing order 1-5-3-6-2-4, not the cylinder number: `_0` cylinder 1, `_1` cylinder 5, `_2` cylinder 3, `_3` cylinder 6, `_4` cylinder 2, `_5` cylinder 4 [wiki: Diagnostic Trouble Code Translation]. It holds for the DTC items and for the per-cylinder maps, for example `t_iga_as_1`, `t_ti_as_1` and `id_knkwb_1__n__maf` are cylinder 5 [xdf43: t_iga_as_1, t_ti_as_1, id_knkwb_1__n__maf]. The description of `ip_fac_knk_2__n__maf` says "Cylinder 2". By the index it is cylinder 3. Exception: the MS42 trims `c_t_ti_as_1` to `_6` and `c_t_iga_as_1` to `_6` carry the cylinder number, see [ms42-items.md](ms42-items.md#injectors).
- **Gear index.** Not every `_0` to `_5` is a cylinder. In the ip_pvs_cor_ maps for tip-in (`ip_pvs_cor_rpl_lgrd_1__npvscor`) it is the gear, 0 for neutral [xdf43: ip_pvs_cor_rpl_lgrd_1__npvscor]. So it is in the ip_tps_req_ltc_ maps [assumed: they have no description].
- **Step index.** In the VO load maps, ip_maf_vo_1 to ip_maf_vo_8, the number is the valve overlap step, see [load.md](load.md).
- **Slot, `_0` to `_3`, after a cylinder index.** A DTC item like `c_dtc_igcfb_0_1` has a cylinder index `0` and a slot `1`. The four slots hold one to three different P codes for one fault group, and slots can repeat a code. What each slot means is in [dtc.md](dtc.md) [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- **Slot only, no cylinder.** `c_dtc_cam_ex_0` to `c_dtc_cam_ex_3` are slots of one group with no cylinder index [xdf43: c_dtc_cam_ex_0].
- **Bank, `_1` and `_2`.** In lambda sensor, catalyst and mixture items: bank 1 and bank 2, as the wiki's P-code text names them. Example: `c_dtc_lsh_up_1_0` is the heater of bank 1 sensor 1, and `c_dtc_lsh_up_2_0` is bank 2 sensor 1 [wiki: Diagnostic Trouble Code Translation].
- **Sensor position, `up` and `down`.** `up` is the sensor before the catalyst (sensor 1). `down` is the sensor after it (sensor 2). `c_dtc_lsh_down_1_0` is bank 1 sensor 2 [wiki: Diagnostic Trouble Code Translation].
- **Camshaft, `_in` and `_ex`.** `_in` is intake (A camshaft), `_ex` is exhaust (B camshaft). Example: `c_dtc_cam_in_ivvt` is the A camshaft VANOS fault and `c_dtc_cam_ex_ivvt` the B one [wiki: Diagnostic Trouble Code Translation].
- **Sensor number, `_1` and `_2`.** Throttle, pedal and similar items use `_1` and `_2` for sensor 1 and sensor 2. Example: `c_abc_inc_tps_1` is "Throttle position sensor 1" [xdf43: c_abc_inc_tps_1].
- **Map set, tco_1 and tco_2.** In ignition, cam and fuel maps, tco_1 is the cold map and tco_2 the warm one. It is not a bank or a sensor. In `ip_ti_tco_1_pl_ivvt_2__n__maf`, the last `_2` is the bank [xdf43: ip_ti_tco_1_pl_ivvt_2__n__maf].
- **List number, `_8`, `_11`, `_32`.** The number after ldpm_n_ or ldpm_maf_ names one list variant. No source explains the numbers. [assumed: list variant numbers; confirm by comparing the list values in two images.]

## Abbreviations

The table lists the wiki keys [wiki: Siemens Keyword Translation] that occur as a word in an item name, plus a few words the wiki lacks: 390 entries. Each row has one item name that uses the word, from 430069 where it occurs there. `*` marks a meaning we corrected or added from the item descriptions and units [assumed: the wiki key is missing, or does not fit the items].

- A few keys have two meanings on the wiki: `ast` is "after start" and "reset", `sum` is "sum" and "symptom", `ena` is "enable" and "end of air". Check the context.
- About 125 words in 430069 and MS43X001 names are not in the wiki list. Read the item description and unit instead of guessing. German MS42 words are in [German names in MS42](#german-names-in-ms42).

| Abbr. | Meaning | Example item | Abbr. | Meaning | Example item |
| --- | --- | --- | --- | --- | --- |
| `abc` | anti-bounce counter | `c_abc_inc_ef` | `abs` | absolute value; ABS brakes only in brake items* | `c_drv1_vls_up_abs_max` |
| `ac` | acceleration | `c_ac_max_cru` | `acc` | air conditioning compressor | `ip_fac_tq_loss_acc_on__t_acc` |
| `accin` | air conditioning compressor request | `c_accin_dly_1` | `accout` | air conditioning compressor output* | `c_accout_dly_er` |
| `acin` | airconditioning request signal | `ip_isapwm_acin__tco` | `acr` | actuator | `c_acr_diag_n_max` |
| `act` | active | `c_ctr_dly_sa_act` | `ad` | adaptive | `c_t_ti_ad_1` |
| `adc` | advance (early) | `c_ivvtpwm_adc_ex` | `add` | additive | `c_vs_max_add` |
| `adj` | adjustment | `c_cam_adj_rng_max_ex` | `ae` | acceleration enrichment | `ip_ti_pvs_cr_ae__n` |
| `afl` | air fuel mixture lean | `c_vls_afl_eol` | `afr` | air fuel mixture rich, not air fuel ratio | `c_vls_afr_eol` |
| `aj` | anti-jerk function | `c_n_max_aj` | `alter` | alternator | `ip_cur_alter__n` |
| `amp` | ambient pressure | `c_amp_hys` | `amt` | automated manual gearbox (SMG)* | `c_state_clu_amt_st` |
| `as` | application system | `t_td_as` | `asa` | after sales service | `c_vb_dmtl_asa_max` |
| `asc` | traction control (ASC)* | `c_t_cru_asc_off` | `asr` | anti slip regulation | `lc_scc_asr` |
| `ast` | after start | `c_t_ef_ast` | `at` | automatic shifted transmission | `c_vs_max_at_1` |
| `av` | actual value | `c_tps_av_bol` | `bas` | base | `c_tps_sp_rst_chk_bas` |
| `bd` | burning duration | `c_bd_ign_mpl_pc` | `bit` | bit | `c_t_max_msw_bit_diag` |
| `bls` | brake light switch | `c_abc_inc_bls` | `boff` | bus off mode | `c_dtc_can_boff_0` |
| `bol` | bottom limit | `c_tps_av_bol` | `brake` | brake | `c_t_cru_esp_brake_off` |
| `bts` | brake test switch | `c_conf_bts` | `c` | calibration data (constant) | `c_mon2` |
| `cal` | calibration | `cal_cks` | `cam` | camshaft | `c_cam_op_ex` |
| `can` | controller area network | `c_tq_conv_can` | `cast` | cold after start | `ip_ti_cast__tia__tco` |
| `cat` | catalyst | `c_conf_cat` | `cc` | converter clutch | `c_state_cc_ctl` |
| `cdn` | condition | `c_cha_cdn_bat_hys` | `ch` | catalyst heating | `c_n_max_ch_3` |
| `chk` | check | `c_tps_sp_rst_chk` | `cks` | checksum | `cal_cks` |
| `clc` | calculated | `c_lam_sum_mv_mmv_clc` | `close` | close | `c_mtcpwm_close` |
| `clu` | clutch | `c_state_clu_amt_st` | `cnl` | cancel | `c_sum_cnl_small_leak_mes_max` |
| `cod` | code | `c_cod_dmtl` | `col` | collector | `ip_pq_main_col_tq_mon` |
| `cold` | cold | `c_fac_ron_ad_cold` | `con` | constant | `c_ctr_max_pvs_av_con` |
| `conf` | configuration | `c_conf_ef` | `conv` | converter | `c_tq_conv_can` |
| `cop` | catalyst overheating prevention | `c_ti_cor_cop` | `cor` | correction | `c_ti_cor_cop` |
| `cp` | canister purge | `c_t_cp_1` | `cppwm` | PWM of canister purge | `t_cppwm_as` |
| `cps` | canister purge solenoid | `c_dtc_cps_0` | `cr` | controlled reset | `c_ti_cr_slow_wf` |
| `crash` | crash | `c_tout_efp_crash` | `crk` | crankshaft/crankshaft angle | `c_dtc_crk_0` |
| `crlc` | filter constant* | `c_nl_crlc` | `cru` | cruise control | `c_ac_max_cru` |
| `crus` | cruise control switch | `c_t_crus` | `cs` | clutch switch | `c_dtc_cs_0` |
| `cst` | cold start | `ip_tipr_cst__tco` | `ctc` | clamped tube check | `c_sum_stk_max_ctc` |
| `ctl` | control | `c_lam_ctl_conf` | `ctr` | counter | `t_km_ctr_as` |
| `cur` | current | `c_cur_cns` | `cyc` | cycle | `c_sum_cyc_min_diag` |
| `cycnr` | number of cycles* | `c_cycnr_fac_ron` | `cyl` | cylinder | `c_n_max_cyl_lam` |
| `d` | differential parts of PID | `c_n_grd_min_d` | `dc` | driving cycle | `c_sum_dc_ready` |
| `deac` | deactivation | `c_v_conv_thd_deac_mon` | `dec` | decrementation | `c_ti_dec_cop` |
| `delta` | delta | `c_delta_tia` | `det` | detection | `c_t_dly_det_refu` |
| `dft` | default | `c_state_cc_dft` | `dhl` | down hill | `c_t_wait_dhl` |
| `dhp` | dashpot | `lc_dhp_ltc` | `diag` | diagnosis | `c_tco_diag` |
| `diagcps` | diagnosis canister purge solenoid | `c_n_diagcps` | `dif` | difference | `c_tqi_dif` |
| `disp` | display | `c_eng_disp` | `dist` | distance | `ip_dist_min__tco_st` |
| `dly` | delay | `c_t_dly_aj` | `dmtl` | tank leak diagnosis module* | `c_conf_dmtl` |
| `down` | down | `lc_lam_dly_down` | `dr` | driver (HW) | `c_dtc_mtc_dr_0` |
| `dri` | Drive (Gear engaged) | `c_n_max_dri_rvl` | `drift` | drift | `id_ivvthpwm_cor_ad__vel_drift` |
| `driv` | driver | `ip_pvs_lgrd_asr__pvs_driv` | `drv1` | derivative 1 | `c_drv1_vls_up_max` |
| `drv2` | derivative 2 | `ip_fac_drv2_at_er__n_32` | `dtc` | diagnostic trouble code | `c_dtc_cs_0` |
| `dtp` | differential fuel tank pressure | `dtp_thd` | `ducy` | duty cycle | `c_acr_diag_ivvt_ducy_ex_max` |
| `dyn` | dynamic | `c_dyn_max_t_seg_ad_er` | `dyw` | dynamic window | `c_n_dyw` |
| `ecf` | electronically controlled cooling fan | `c_vb_ecf` | `ecfpwm` | electronic coolant fan PWM | `c_ecfpwm_max` |
| `ect` | electrically heated (map) thermostat | `c_dtc_ect_0` | `ectpwm` | map thermostat heater duty | `ip_ectpwm_i__tco_dif` |
| `ecu` | electronic control unit | `c_dtc_ecu_0` | `edge` | edge | `c_nr_cam_1_edge_ebr_det` |
| `ef` | exhaust flap | `c_conf_ef` | `eff` | efficiency | `ip_eff_iga_mon` |
| `efp` | electric fuel pump | `c_t_efp` | `eg` | exhaust gas | `ldp_temp_mmv_sub_wall_down_1__eg` |
| `egr` | exhaust gas recirculation | `id_iga_egr_mon2__idx` | `egy` | energy | `c_fac_egy_dew_stop` |
| `el` | electrical | `c_v_tps_ad_el_bol_1_mon` | `ena` | enable (also: end of air) | `c_ena_fco_diag` |
| `end` | end | `c_vs_n_end_is` | `eng` | engine | `c_eng_disp` |
| `eoi` | end of injection | `ip_eoi_tipr__tco` | `eol` | end of line | `c_ti_cor_eol` |
| `eolp` | end of line programming | `c_ti_cor_eolp` | `er` | engine roughness | `c_n_max_er` |
| `err` | error | `c_t_err_wheel` | `es` | engine stop | `c_t_es_heat` |
| `esp` | electronic stability program | `c_t_cru_esp_off` | `etc` | electronic throttle control | `c_t_min_etc` |
| `etcu` | automatic gearbox control unit: EGS | `c_etcu_1_cycnr_max` | `ex` | Exhaust | `c_cam_op_ex` |
| `fac` | factor , coefficient | `c_vs_fac` | `fast` | fast | `c_ti_cr_fast_wf_is` |
| `fco` | fuel consumption | `c_ena_fco_diag` | `fct` | functional | `c_deac_fct` |
| `fcut` | Fuel cutoff | `id_pat_fcut__nr_pat` | `fil` | filter | `c_fac_vs_fil` |
| `fl` | full load | `c_n_max_fl` | `flow` | flow | `c_inj_flow` |
| `fp` | fast pulse | `c_t_tldp_fp` | `frq` | frequency | `c_fac_vls_frq_2` |
| `frs` | fuel reserve signal (4-liter-signal) | `c_dtc_mis_frs` | `fsd` | fuel system diagnosis | `c_lam_max_fsd` |
| `ftl` | fuel tank level | `c_maf_ftl_max` | `fuc` | fuel cap | `c_v_fuc_h` |
| `fuel` | fuel | `c_fuel_density_ron98` | `gain` | gain | `ip_gain_knk__n` |
| `gear` | gear | `c_tq_max_gear` | `gen` | generator; does not fit the pedal items, open | `c_pvs_grd_gen` |
| `gnd` | ground | `c_t_vls_gnd_up_diag` | `gp` | gear protection | `c_n_max_amt_gp` |
| `gr` | gear ratio | `c_gr_rax_sp` | `grd` | gradient/slope | `c_n_grd_min` |
| `gs` | gearshift signal | `c_amt_gs_dly_er` | `h` | high | `c_v_fuc_h` |
| `heat` | heat | `c_t_es_heat` | `hfm` | hot film air mass meter | `c_sum_hfm_max` |
| `hld` | hold | `c_fac_dly_ivvt_hld` | `hot` | hot | `c_fac_ron_ad_hot` |
| `hst` | hot start | `c_maf_int_dly_hst_max` | `hys` | hysteresis | `c_amp_hys` |
| `i` | Integral part of PID | `c_lam_fac_i_1` | `icl` | instrument cluster | `c_icl_2_cycnr_max` |
| `id` | index table without interpolation | `id_pvs_fl__n` | `idx` | index | `id_ans_mon2__idx` |
| `iga` | ignition angle | `c_iga_sas` | `igc` | ignition coil | `c_cur_igc_dec` |
| `igcfb` | ignition current feedback | `c_abc_inc_igcfb` | `igk` | ignition key | `c_t_dly_igk_ftl` |
| `ign` | ignition | `c_bd_ign_mpl_pc` | `ilsh` | current in the lambda sensor heater | `c_ilsh_max_pha` |
| `im` | intake manifold | `ip_vol_im__n__maf_mes` | `imob` | immobiliser: EWS | `c_tout_imob` |
| `imp` | impulse | `c_sum_imp_msw` | `in` | intake | `c_cam_op_in` |
| `inc` | increment (of a counter)* | `c_abc_inc_ef` | `ind` | individual | `c_t_min_mil_ind` |
| `inf` | intercept function | `ip_n_max_inf__tco` | `inh` | inhibition | `c_t_amt_inh_mon` |
| `ini` | initialization | `c_cam_ini_ex` | `inj` | injection | `c_inj_flow` |
| `int` | integral | `c_t_tps_dif_int` | `intr` | interrupt | `c_vs_max_ch_2_intr` |
| `ip` | index table with interpolation | `ip_nl_sp__n` | `ipm` | IP table used in different places | `ldp_ipm_stk__fp_zyk_cnt` |
| `is` | idle speed | `c_thr_is` | `isa` | idle speed actuator | `c_n_isa_diag` |
| `isapwm` | duty of the idle valve* | `c_t_isapwm_off` | `iv` | injection valve | `c_ti_min_iv` |
| `ivvt` | variable valve timing: VANOS | `c_t_ast_ivvt` | `ivvthpwm` | holding PWM of variable valve timing | `c_ivvthpwm_ad_ofs_ex` |
| `ivvtpwm` | PWM of variable valve timing (VANOS) | `c_ivvtpwm_adc_ex` | `jam` | jam | `c_tps_jam` |
| `jump` | jump-start | `c_vb_min_jump` | `kd` | kick down | `c_v_pvs_thd_kd` |
| `kgh` | kilogram per hour | `c_saf_kgh_dif` | `km` | kilometer | `t_km_ctr_as` |
| `knk` | knock control | `c_abc_inc_knk` | `knks` | knock control signal | `id_fac_knks_thd__tia` |
| `knkwb` | beginning of knock control window | `id_knkwb_0__n__maf` | `knkwe` | end of knock window | `id_knkwe_0__n__maf` |
| `l` | low | `c_v_fuc_l` | `lam` | lambda controller | `c_lam_max` |
| `lamb` | lambda | `ip_lamb_ch_max_sa__tco` | `lc` | logic calibration data | `lc_dhp_ltc` |
| `ld` | loading degree determination | `c_sum_max_ld` | `ldc` | limited dynamic conditions | `c_vs_max_diag_ldc` |
| `ldp` | list of data points | `ldp_n_32` | `ldpm` | repeatedly used list of data points | `ldpm_n_1` |
| `len` | length | `c_fac_t_cur_dmtl_stat_len` | `level` | level | `c_toil_temp_sub_level_min` |
| `lfc` | long fuel circulation | `c_sum_ctr_max_frs_lfc_rul` | `lgrd` | limiting gradient | `c_iga_lgrd_1` |
| `lih` | Limp home | `c_n_sp_is_lih` | `lim` | limitation | `c_n_lim_min` |
| `load` | load | `ip_load_clc__amp_mes` | `lock` | lock | `c_t_sync_lock` |
| `loss` | loss | `c_tq_loss_hpa` | `ls` | lambda sensor | `c_r_ls_min_diag` |
| `lsh` | lambda sensor heater | `c_tco_lsh` | `lshpwm` | PWM of lambda sensor heater | `t_lshpwm_as_up_1` |
| `ltc` | load transient correction | `lc_dhp_ltc` | `lv` | logic variables data | `lv_mil_ind_knk_lv_1` |
| `maf` | mass air flow | `c_maf_dyw` | `mafm` | mass air flow meter | `c_dtc_maf_mafm_0` |
| `main` | main | `c_dtc_rly_main_0` | `map` | manifold air pressure | `c_map_grd_dly_er` |
| `max` | maximum | `c_nl_max` | `mdl` | model | `c_saf_mdl_add_eol` |
| `mec` | mechanic | `c_dtc_ect_mec_0` | `mes` | measured | `c_saf_mes_thd` |
| `mil` | malfunction indication light | `c_conf_mil` | `min` | minimum | `c_nl_min` |
| `mis` | misfire | `c_mis_a_thd` | `mmv` | moving mean value | `c_maf_mmv_hys` |
| `mon` | monitoring | `c_t_tqi_mon` | `mon2` | copy of process monitoring | `c_mon2` |
| `mpl` | Multiple | `c_bd_ign_mpl_pc` | `mres` | torque reserve* | `c_vs_pl_mres` |
| `msr` | deceleration slip control (MSR) | `c_tq_max_msr` | `msw` | multifunctional steering wheel | `c_dtc_msw_2_0` |
| `mt` | Manual transmission | `c_vs_max_mt_1` | `mtc` | main throttle control | `c_dtc_mtc_dr_0` |
| `mtcpwm` | PWM-signal of MTC | `c_mtcpwm_hys` | `mv` | mean value | `c_lam_mv_dyw` |
| `n` | engine speed | `c_n_dyw` | `neg` | negative | `c_ac_neg_cru_ac` |
| `nl` | noise level | `c_nl_max` | `not` | not | `c_ctr_ftl_not_vld` |
| `nr` | number | `c_mis_a_min_nr` | `nvmy` | non volatile memory | `c_dtc_tqi_n_max_nvmy_mon_0` |
| `o2` | oxygen | `c_o2_cat_mv_max` | `off` | off | `c_t_isapwm_off` |
| `ofs` | offset | `c_v_pvs_ofs_1` | `on` | on | `c_t_crus_on` |
| `op` | opening angle, cam duration* | `c_cam_op_ex` | `open` | open | `c_lam_hys_open` |
| `optm` | optimum | `ip_iga_optm_tco_1__n__maf` | `p` | proportional part of PID | `c_p_sum_cp` |
| `par` | parity | `c_abc_inc_par_err_imob` | `pas` | passive | `c_maf_iga_pas` |
| `pat` | pattern | `id_pat_fcut__nr_pat` | `per` | period | `c_acr_diag_iv_t_per_max` |
| `perc` | per cent | `t_n_perc_ecf_as` | `pha` | Phase | `c_ilsh_max_pha` |
| `pl` | part load | `c_vs_pl_mres` | `plaus` | plausible | `c_tco_es_plaus` |
| `pos` | positive | `c_ac_pos_cru_ac` | `post` | post | `c_maf_int_vls_cat_post_puc` |
| `poti` | potentiometer | `c_vcc_dif_poti` | `pow` | power | `c_fac_pow_lsh` |
| `pq` | pressure quotient | `ip_fac_pq_isa_mon` | `prev` | previous | `c_t_efp_prev` |
| `prop` | proportional | `ip_fac_prop_cru__vs_sp_cru__vs_d` | `prot` | protection | `lv_mil_ind_ob_prot` |
| `pste` | Power steering | `c_iga_lgrd_pste` | `pu` | pull: overrun, throttle closed* | `c_t_lam_pu` |
| `puc` | overrun fuel cut* | `c_n_hys_puc_st` | `pur` | pull reduction | `ip_ti_pvs_cr_pur__n` |
| `pv` | pedal value | `c_pv_pvs_slop_mon` | `pvs` | accelerator pedal sensor* | `c_pvs_grd_pu` |
| `pwl` | power latch | `c_t_dly_es_pwl` | `pwm` | pulse width modulation | `ip_bc_fixed_pwm__n` |
| `r` | Resistance | `c_r_dmtl` | `ramp` | ramp | `c_fac_ramp_slop` |
| `ratio` | ratio | `c_dtc_pvs_ratio_0` | `raw` | raw value | `ip_tco_raw__v_tco` |
| `reac` | reactivation | `c_t_dly_reac_fsd` | `ready` | readiness identification | `c_t_ready_cru` |
| `rec` | record | `ldpm_tst_rec_idx_mon2` | `red` | reduction | `c_temp_wall_red` |
| `ref` | reference | `c_amp_ref` | `refu` | refuel | `c_t_dly_det_refu` |
| `req` | request | `c_tps_req_ltc_min` | `rest` | restart | `c_t_max_rest` |
| `resu` | resume | `c_ac_pos_cru_resu` | `ris` | reactivation idle speed | `c_t_min_ris` |
| `rly` | relay | `c_dtc_rly_efp_0` | `rng` | range | `c_vs_dif_rng_cru` |
| `ron` | research octane number | `c_cycnr_fac_ron` | `rpl` | reactivation part load | `c_pvs_cor_max_rpl` |
| `rr` | rough road | `c_dly_er_rr` | `rs` | reed switch | `c_abc_max_open_rs` |
| `rtd` | retard | `c_ivvtpwm_rtd_ex` | `rul` | running losses | `c_sum_ctr_max_frs_lfc_rul` |
| `rvl` | reversing light | `c_n_max_dri_rvl` | `sa` | secondary air | `c_n_max_sa` |
| `saf` | secondary air flow | `c_crlc_saf` | `sap` | secondary air pump | `c_conf_sap` |
| `sas` | safety cut off | `c_iga_sas` | `sav` | secondary air valve | `c_dtc_sav_0` |
| `sawup` | secondary air warm up | `c_t_sawup_on` | `scc` | single cylinder cut off, for ASR or ESP* | `lc_scc_asr` |
| `seg` | segment | `c_dtc_mis_t_seg` | `set` | set | `c_acr_diag_set_is_max` |
| `sf` | status flag | `id_sf_1_mon2__idx` | `shift` | shift | `c_t_pvs_fac_shift` |
| `sif` | aerial interface | `c_n_sp_add_max_sif` | `slop` | slope | `c_tps_slop` |
| `slow` | slow | `c_n_min_slow_pu` | `sp` | setpoint | `c_gr_rax_sp` |
| `spi` | serial peripheral interface | `c_abc_inc_spi` | `spr` | spring | `c_tps_sp_spr_chk_up` |
| `st` | starting | `c_tco_st` | `stat` | stationary | `c_t_cur_dmtl_stat` |
| `state` | state | `c_state_cc_ctl` | `step` | step | `c_t_cop_step_2` |
| `stk` | stroke | `c_dtc_vls_stk_1_0` | `stnd` | standardization | `c_tq_stnd` |
| `stop` | stop | `c_stop_max_fsd` | `sub` | substitute | `c_tam_sub` |
| `sum` | sum (also: symptom) | `c_p_sum_cp` | `sup` | shift up | `c_icl_sup_frq` |
| `supp` | suppress | `c_cycnr_supp_st` | `susp` | suspicion | `c_dist_refu_rough_leak_susp_min` |
| `swi` | switch | `c_tco_swi_wup` | `syn` | synchro | `c_t_dly_syn` |
| `sys` | system | `c_pq_turb_sys_isa_diag` | `t` | time | `c_t_efp` |
| `tam` | ambient temperature | `c_ref_tam` | `tco` | coolant temperature | `c_tco_st` |
| `td` | time dwell | `t_td_as` | `teg` | exhaust gas temp. | `c_conf_teg` |
| `temp` | temperature | `c_temp_wall_st` | `test` | test | `c_t_ref_test_rough_leak` |
| `tgt` | tightness | `c_acr_diag_ivvt_tgt_ex_max` | `thd` | threshold | `c_n_thd_aj` |
| `thr` | throttle | `c_thr_is` | `ti` | injection time | `t_ti_as_0` |
| `tia` | intake air temperature | `c_tia_diag` | `tib` | basic injection time* | `ip_tib__n__maf` |
| `tip` | tip | `c_ac_neg_cru_tip` | `tipr` | pre-injection time* | `ip_tipr_cst__tco` |
| `tldp` | tank leakage detection pump | `c_sum_stk_max_tldp` | `tmag` | coil temperature of magnetic valve | `ip_tmag__toil__tco` |
| `tog` | toggle | `c_dtc_msw_tog_0` | `toil` | oil temp | `c_toil_max` |
| `tol` | top limit | `c_tps_sp_tol` | `tooth` | tooth | `c_t_tooth_max` |
| `tors` | torsion | `ip_tors_0_at__n_32` | `tot` | total | `c_tps_sp_lgrd_tot` |
| `tout` | time out | `c_tout_imob` | `tps` | throttle position sensor | `c_tps_max` |
| `tq` | torque | `c_tq_stnd` | `tqd` | driving torque at clutch | `c_lgrd_tqd_mtc_cat` |
| `tqfr` | friction torque | `c_tqfr_dec_st` | `tqi` | indicated engine torque | `c_tqi_dif` |
| `tqr` | torque reduction (MSR) | `ip_iga_tqr__n__maf` | `tra` | transient | `c_fac_tra_knk` |
| `trig` | trigger | `c_sum_trig_aj` | `trt` | total running time | `c_trt_dmtl_eol_max` |
| `turb` | turbulence | `c_pq_turb_sys_isa_diag` | `up` | before the catalyst (sensor); else upper or up* | `c_abc_inc_vls_up` |
| `v` | voltage* | `c_v_fuc_h` | `val` | valuated | `ip_ti_cyl__vls_dif_val` |
| `var` | variant | `c_v_var_amp` | `vb` | battery-voltage | `c_vb_ecf` |
| `vcc` | supply voltage | `c_vcc_dif_poti` | `vel` | velocity | `id_ivvthpwm_cor_ad__vel_drift` |
| `vepu` | venturi pump | `c_abc_inc_vepu` | `vim` | variable intake manifold: DISA | `c_dtc_vim_0` |
| `vld` | valid | `c_crk_vld_tooth` | `vls` | lambda sensor voltage | `c_vls_hys` |
| `vo` | valve overlap | `ip_nr_ip_maf__vo` | `vol` | volume | `ip_vol_im__n__maf_mes` |
| `vs` | vehicle speed | `c_vs_fac` | `wait` | wait | `c_t_sap_wait_max` |
| `wf` | wall film | `c_pvs_hys_wf` | `wheel` | wheel speed | `c_t_err_wheel` |
| `win` | window | `c_v_tps_ad_win_bol` | `wup` | warm up* | `c_tco_swi_wup` |

### German names in MS42

MS42 names with k_, kf_, uls_, acr_ and many plain ones are German. The key table does not apply to them. The MS42 item descriptions carry the original German name next to a translated one, which gives this list [xdf42: *]. [assumed: matched by us, not published as a key.]

| German | English word | German | English word |
| --- | --- | --- | --- |
| tkw | `tco`, coolant temperature | fgr | `cru`, cruise control |
| mdk | `tps`, `mtc`, throttle | pwg | `pvs`, pedal sensor |
| lmm, lm | `maf`, air mass meter | ews | `imob` |
| ldp | tank leak pump, not an axis | toel | `toil`, oil temperature |
| zw | `iga`, ignition angle | ll | `is`, idle |
| vl | `fl`, full load | tl | `pl`, part load |
| nw | `cam` | kw | crankshaft |
| sa | `puc`, overrun fuel cut, **not** secondary air | sls, slp, slv | secondary air system, pump, valve |
| nkat | `down`, post-cat | vkat | `up`, pre-cat |
| uls | `vls`, lambda sensor voltage | ev | `iv`, injector |
| schw | `thd`, threshold | lu | `er`, engine roughness |
| kr | `knk`, knock | gang | `gear` |
| tev | `cps`, purge valve | disa | `vim` |
| tumg | `tam`, ambient temperature | anz | count |
| verb_auss | misfire | kfk | map thermostat |

## Finding a map by keyword

1. Search the titles in the user's XDF. The item name is the `<title>` text, so `grep -o '<title>[^<]*maf[^<]*</title>' file.xdf` lists every title with "maf" in it [xdf43: c_abc_inc_maf]. Use the same search on the wiki abbreviation table, for example the base `tib` or the axis ldpm_n_.
2. Match the keyword on word boundaries. `grep -E '(^|_)maf(_|$)'` finds `maf` as a word and skips `mafm` or `dmaf`.
3. Once you have the map, follow its axis part. Search each axis name as a title and read its x and y columns. The axis may be an ldpm_ list shared with other maps (see [Axis part](#axis-part)).
4. Read the description. The XDF description text is often the fastest way to a map: for example, "Basic injection time" is the description of `ip_tib__n__maf` [xdf43: ip_tib__n__maf].
5. If the same name has a different address in another image, use the address in that image. The name is the same, the address is not: `c_abc_inc_iv` is at 0x7097c in 430037 and at 0x70a4b in 430069 [xdf43: c_abc_inc_iv].

## Flaws to look for

- An ldpm_ axis edited for one map changes every map that uses it. Check the list of users before you change it.
- Axis columns in the wrong order. Three names are swapped (see [Axis part](#axis-part)).
- A cylinder index treated as the cylinder number. `_1` is cylinder 5, not cylinder 2. Per-cylinder trims set in plain 1 to 6 order land on the wrong cylinders.
- A gear or map set index treated as a cylinder or a bank.
- `sa` read as overrun cut in an MS43 name, or as secondary air in a German MS42 name. It is the other way round.
- A search for a full name that finds nothing because the 430069 name is cut at 32 characters.
- A bank, sensor or camshaft suffix read backwards. `_up` is before the catalyst and `_in` is intake.
- MS42 names with a bracket or a stray space. A search that does not strip the note returns no match.
- A name taken from another image. The names repeat across 430037 to 430069, but the addresses do not.
