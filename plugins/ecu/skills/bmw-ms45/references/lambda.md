# BMW MS45: Lambda control, adaptation and sensors

Contents (read only the section you need):

- Which system is in the car
- MS45.0: narrowband control
- MS45.1: wideband control
- MS45.1: trim control by the rear sensors
- Adaptation: the learned trims
- What the trims do at full load
- Diagnosis that reacts to rich targets
- Sensor configuration c_conf_cat
- Removing the rear sensors
- One wideband for a turbo manifold
- What a log shows
- Flaws to look for

## Which system is in the car

| | MS45.0 (4560BO) | MS45.1 (4570LO) |
|---|---|---|
| Front sensors | narrowband, one per bank | wideband, one per bank |
| Rear sensors | narrowband, one per bank | narrowband, one per bank |
| Control range | lambda 1 only | follows the setpoint, rich and lean |
| Sensor curve | thresholds `c_vls_afl`, `c_vls_afr`, both 0.454 V | `ip_lamb`, volts to lambda |

[wiki: Siemens MS45#Fuel Injection Maps, Siemens MS45 Pinout] [xdf450: c_vls_afl, c_vls_afr] [xdf451: ip_lamb] [bin: 4560BO00S0LA2B]

The MS45.1 board has two Bosch CJ120 controllers for LSU 4.2 sensors. The MS45.0 board lacks them. So an MS45.0 cannot be calibrated into a wideband system. [wiki: Siemens MS45 PCB Components]

The bank is selected by the exhaust: two front sensors, two independent controllers. Items ending in `_1` and `_2` are the banks.

## MS45.0: narrowband control

The controller steps when the sensor crosses its threshold: a jump (P), then a ramp (I) until the next crossing. [xdf450: ip_lam_pos_p, ip_lam_neg_p, ip_lam_i_1]

| Item | Job |
|---|---|
| `ip_lam_pos_p`, `ip_lam_neg_p` | jump, out of idle, rpm x load |
| `ip_lam_pos_p_is`, `ip_lam_neg_p_is` | jump at idle |
| `ip_lam_i_1`, `ip_lam_i_2`, `ip_lam_i_is_1`, `ip_lam_i_is_2` | ramp per bank, driving and idle |
| `ip_t_lam_dly_neg_mt_1`, `ip_t_lam_dly_pos_mt_1` and group | delay of the jump, own tables for manual (`mt`), automatic (`at`), idle (`is`) and bank |
| `c_lam_max`, `c_lam_min` | limits of the correction |
| `c_lam_n_min` | minimum rpm for closed loop |

[xdf450: ip_lam_*, ip_t_lam_dly_*, c_lam_max, c_lam_min, c_lam_n_min]

Values:

- Limits +28 % and -28 %; the upper one is +30 % in the 14 images BK2O, `0C*`, KK, LK and NK. [bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4560BO00S0LK2B]
- The jump, ramp and delay tables share one load axis (16 tables) and one rpm axis per state (12 tables each, driving and idle). Change cells, not axes. [xdf450: ip_lam_pos_p, ip_lam_i_1, ip_t_lam_dly_pos_mt_1]
- Closed loop from 320 rpm in B30, 544 rpm in B25. [bin: 4560BO00S0LA2B, 4560BO00S0KA2B]
- The delay tables shift the average mixture. A longer delay after the lean-to-rich change (`pos`) or the rich-to-lean change (`neg`) biases the average by a percent or so. The rear sensors fine-tune the delay with `ip_t_dly_p_1__vls_dif_dly` and `ip_t_dly_i_1__vls_dif_dly`. [xdf450: ip_t_lam_dly_pos_mt_1, ip_t_dly_p_1__vls_dif_dly, ip_t_dly_i_1__vls_dif_dly] [assumed: the size of the effect]
- A setpoint away from lambda 1 opens the loop. `c_lamb_sp_1_hys`, 0.030, is the window that still counts as lambda 1. [xdf450: c_lamb_sp_1_hys] [bin: 4560BO00S0LA2B] [assumed: that the loop opens outside the window]

What it means for tuning:

- Typing 0.95 into a part-load cell of `ip_lamb_bas_1` works, but the cell then runs without feedback, on the learned trims.
- On MS45.0 full load is always open loop, because the targets lie outside the lambda 1 window. You need your own wideband. [bin: 4560BO00S0LA2B] [assumed: from the window above]
- Larger injectors or a longer exhaust path make the control swing more. Shorten the ramp first: `ip_lam_i_1` and `ip_lam_i_2` down in proportion to the added delay. [assumed: tuning method]

## MS45.1: wideband control

The controller compares measured lambda with the setpoint and has four parts.

| Item | Part |
|---|---|
| `ip_lam_p` | proportional |
| `ip_lam_i` | integral |
| `ip_lam_i_i` | double integral |
| `ip_lam_d` | derivative |
| `ip_ex_dly_fac_1`, `ip_ex_dly_fac_2` | weight of the exhaust gas delay, load x rpm |
| `ip_t1_lamb_1`, `ip_t1_lamb_2` | time lag of the sensor model, load x rpm |
| `ip_lam_p_ctl_gain_swi` and the same for `i`, `i_i`, `d` | second gain set, 4 x 4 |
| `c_lam_out_max`, `c_lam_out_min` | limits of the output |
| `c_lam_i_i_max`, `c_lam_i_i_min`, `c_lam_p_max`, `c_lam_p_min`, `c_lam_d_max`, `c_lam_d_min` | limits of the parts |
| `ip_lam_maf_min` | minimum load for control |
| `c_lam_n_min` | minimum rpm |

[xdf451: ip_lam_p, ip_lam_i, ip_lam_i_i, ip_lam_d, ip_lam_*_ctl_gain_swi, ip_ex_dly_fac_*, ip_t1_lamb_*, c_lam_out_*, ip_lam_maf_min, c_lam_n_min]

- The gain tables have two time axes, not rpm and load: the modelled delay and the time constant of the exhaust path. The gains follow the engine by themselves as long as the time model is right. [xdf451: ip_lam_p] [assumed: the meaning of the two axes]
- The four gain tables share both axes. A changed axis point moves all four. [xdf451: ip_lam_p, ip_lam_i, ip_lam_i_i, ip_lam_d]
- `lc_ctl_gain_swi` allows the switch to the second gain set. It is 1 in most images and 0 in the group below. If you calm the controller, change both sets where it is 1. [xdf451: lc_ctl_gain_swi] [bin: 4570LO00S01J2R, 4570LO00S04J2R] [assumed: when the switch happens is not described]
- **The 04J2R group** has its own controller data: 02J2R, 02Q3R, 04J2R, 04Q3R, 06J2R and 06Q3R. Output limits are +28 % and -28 %, in this group -25 % on the lower side. [bin: 4570LO00S01J2R, 4570LO00S02Q3R, 4570LO00S04J2R, 4570LO00S06J2R]
- While the tank vent is active wider limits hold: +30 % and -40 % (`c_lam_out_max_cp`, `c_lam_out_min_cp`). [xdf451: c_lam_out_max_cp, c_lam_out_min_cp] [bin: 4570LO*]
- Control from 416 rpm and 50 mg/stk; M56 has no load minimum. [bin: 4570LO00S04J2R, 4570LO00S0OI3N]
- The sensor curve `ip_lamb` covers 0.71 at 0 V to 2.0 at 2.75 V. Lambda below 0.71 cannot be seen. [bin: 4570LO00S04J2R]

On MS45.1 the controller stays closed at full load and pulls towards `ip_lamb_fl__n`. The wiki says that MS45.1 will adapt during full load to reach that table. [wiki: Siemens MS45#Fuel Injection Maps] [assumed: that the controller itself stays closed; STFT that keeps moving in a pull confirms it]

Consequences:

- The lambda table is the only lasting way to change full load mixture. Extra fuel in `ip_mff_cor_1` is trimmed out again.
- A wrong MAF curve is hidden until the controller reaches its limit. Always read the trim together with lambda.
- If the sensor sits behind a leak or a silencer joint, the engine really runs at the wrong mixture while the log looks perfect. Compare with a second sensor once.
- A moved sensor (long tube headers, sensor behind the turbine) has more transport delay. That is `ip_ex_dly_fac_1` and `ip_ex_dly_fac_2`; `ip_t1_lamb_1` and `ip_t1_lamb_2` are the lag of the sensor itself. Raise the delay factors in steps if the trim swings after the move. All four tables share both axes and end at 398 mg/stk and 5000 rpm. [xdf451: ip_ex_dly_fac_1, ip_t1_lamb_1] [bin: 4570LO00S04J2R] [assumed: tuning method]

## MS45.1: trim control by the rear sensors

A slow correction of the front sensor by the rear sensor voltage.

- Rear voltage target: `ip_vls_sp_lam_adj_1` and `ip_vls_sp_lam_adj_2`, about 0.59 to 0.68 V. Their load axis has the 257x display error; see [load.md](load.md). [bin: 4570LO00S04J2R]
- Parts: `ip_lamb_delta_p_lam_adj`, `ip_lamb_delta_i_lam_adj`, `ip_lamb_delta_d_lam_adj`. [xdf451: ip_lamb_delta_*_lam_adj]
- It works only with a setpoint close to 1: 0.984 to 1.009 in most M54 images, 0.979 to 1.021 in the 04J2R group (`c_lamb_sp_min_lam_adj_act`, `c_lamb_sp_max_lam_adj_act`). [bin: 4570LO00S01J2R, 4570LO00S04J2R]
- The integral part may shift lambda by +0.030 and -0.025 in most M54 images, +-0.050 in the 04J2R group, +0.010 and -0.007 in M56 (`c_lamb_delta_i_max_lam_adj`, `c_lamb_delta_i_min_lam_adj`). [bin: 4570LO00S01J2R, 4570LO00S04J2R, 4570LO00S0OI3N]
- A fault is set when the learned shift passes +0.028 or -0.023 (`c_delta_lamb_i_max_diag`, `c_delta_lamb_i_min_diag`). [bin: 4570LO*]

Without catalysts the rear sensor sees unfiltered exhaust gas. Its average voltage moves and the trim control shifts the front sensor for no good reason. That is a mixture error at cruise, not only a trouble code. [assumed: follows from the function; compare cruise lambda with an external sensor]

## Adaptation: the learned trims

**MS45.0 and MS45.1.** Three learned values per bank. The two systems have the same items and nearly the same limits.

| Trim | Area | Limits |
|---|---|---|
| Additive | up to `c_n_mff_ad_add_max` 928 rpm, below `c_maf_mff_ad_add_max` 223 mg/stk | +-1.21 mg/stk (`c_mff_ad_add_max`, `c_mff_ad_add_min`) |
| Factor, lower area | above `c_n_mff_ad_fac_l_min`, load between `ip_maf_mff_ad_fac_l_min` and `ip_maf_mff_ad_fac_l_max` | +12 %, -8 % (`c_mff_ad_fac_l_max`, `c_mff_ad_fac_l_min`) |
| Factor, higher area | `c_n_mff_ad_fac_h_min` 2048 or 2304 to `c_n_mff_ad_fac_h_max` 6400 rpm, load from `ip_maf_mff_ad_fac_h_min` to `c_maf_mff_ad_fac_h_max` 700 mg/stk | +12 %, -8 % (`c_mff_ad_fac_h_max`, `c_mff_ad_fac_h_min`) |

[bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S04J2R] [xdf450: c_mff_ad_*, ip_maf_mff_ad_*] [xdf451: c_mff_ad_*, ip_maf_mff_ad_*]

Exceptions in MS45.0: the `0A*` images have -12 % as lower limit of the lower area and end the higher area at 4992 rpm. The upper limit of the lower area is +17 % in KK and +15 % in BK2O. The additive area ends at 200 mg/stk in M56. [bin: 4560BO00S0AA2O, 4560BO00S0KK2B, 4560BO00S0BK2O, 4570LO00S0OI3N]

- `c_maf_mff_ad_fac_l_min` is a second load limit of the lower area: 234 mg/stk in B30, 600 in B25. [bin: 4570LO00S04J2R, 4560BO00S0KA2B] [assumed: how it combines with the table of nearly the same name]
- Learning needs warm fluids: coolant from 72 or 80.25 C (`c_tco_mff_ad_min`), oil from 45 or 60 C (`c_toil_mff_ad_min`; M56 -40). It stops above 80.25 C intake air (`c_tia_mff_ad_max`), which a charge pipe sensor can reach. [bin: 4560BO00S0LA2B, 4570LO00S04J2R, 4570LO00S05J2R, 4570LO00S0OI3N]
- The weight over rpm is flat 0.996 for the factor (`ip_mff_ad_fac`). For the additive value it falls from 1.35 at 640 rpm to 0.008 at 6016 rpm (`ip_mff_ad_add`). So only the factor matters in a pull. [bin: 4560BO00S0LA2B, 4570LO00S04J2R]

The start of the higher area in 04J2R:

| rpm | 1216 | 2048 | 3040 | 3616 | 6528 |
|---|---|---|---|---|---|
| lower area up to, mg/stk | 261 | 479 | 321 | 272 | 147 |
| higher area from, mg/stk | 801 | 534 | 365 | 305 | 174 |

[bin: 4570LO00S04J2R]

At 6528 rpm the higher area starts at 174 mg/stk. So it is an area of high **airflow**, not a pure full load area.

- Between the two areas the DME blends by airflow: only the lower value under 180 kg/h, only the higher value over 195 kg/h in B30, 170 and 190 in B25, 150 and 170 in M56 (`c_maf_kgh_ad_fac_l`, `c_maf_kgh_ad_fac_h`). [bin: 4570LO00S04J2R, 4560BO00S0KA2B, 4570LO00S0OI3N] [xdf451: c_maf_kgh_ad_fac_l, c_maf_kgh_ad_fac_h]
- No learning above `c_maf_mff_ad_max`, 700 kg/h in M54, nor above 700 mg/stk. A boosted pull passes both: nothing is learned there, but the stored higher factor still acts. [bin: 4570LO00S04J2R, 4560BO00S0LA2B] [assumed: that it still acts]
- `lc_mff_ad_add`, `lc_mff_ad_fac_l` and `lc_mff_ad_fac_h` are 0. They allow the DME to force lambda 1 for learning. They do not switch the adaptation off. [xdf451: lc_mff_ad_add, lc_mff_ad_fac_l, lc_mff_ad_fac_h] [bin: 4570LO*, 4560BO*]

**The wiki and the tables differ.** The wiki says that MS45.1 has a second set of trims for full load, and presents it as a difference to MS45.0. The higher area exists in both. The real difference is the sensor: MS45.0 learns only while it controls at lambda 1, MS45.1 can also learn at a rich setpoint. [wiki: Siemens MS45#Fuel Injection Maps] [xdf450: c_mff_ad_fac_h_max] [assumed: the explanation]

**Learning off for a calibration session:** set `c_mff_ad_add_max`, `c_mff_ad_add_min` and the four factor limits to 0, then clear the learned values. The short trim then shows the whole error. Put the limits back afterwards. [assumed: that a limit of 0 also cuts a stored value; clearing makes it safe]

**Reset:** `lc_ad_clr_lam` is the constant that initialises the stored lambda values. `lc_ad_clr` does it for all groups, `lc_ad_clr_var` for the variants. They act while they are 1, so write them back to 0 after one start. [xdf451: lc_ad_clr_lam, lc_ad_clr, lc_ad_clr_var] [assumed: that they clear at every start]

## What the trims do at full load

- **MS45.0:** learned at part load, applied at full load too. A leak that taught the higher area +6 % makes the pull 6 % richer than the table. [wiki: Siemens MS45#Fuel Injection Maps]
- **MS45.1:** the higher area value acts, and the controller works on top.
- Order for a full load calibration: get cruise trims within +-2 %, reset, drive the learning areas, and only then judge a pull.

Example MS45.0: `ip_lamb_fl__n` asks for 0.88. The higher area has learned +6 %. Measured lambda is 0.88 / 1.06 = 0.83 if the full load airflow is read correctly. The table is right, the part-load airflow is read 6 % low. Correct the MAF at those voltages, not the full load table.

## Diagnosis that reacts to rich targets

**MS45.1: the active test of both sensors.** While the setpoint lies in a window the DME checks that the sensors follow. [xdf451: c_lamb_*_ls_act_test_afr, c_chk_ls_*_afr, c_t_max_chk_ls_up_down_afr]

| Item | Stock, all images | Job |
|---|---|---|
| `c_lamb_min_ls_act_test_afr` | 0.821 | lowest setpoint for the rich test |
| `c_lamb_max_ls_act_test_afr` | 0.930 | highest setpoint for the rich test |
| `c_lamb_sp_ls_act_test_afr` | 0.880 | setpoint of the test itself |
| `c_chk_ls_up_afr` | 0.998 | front sensor, lambda threshold |
| `c_chk_ls_down_afr` | 0.552 V | rear sensor, voltage threshold |
| `c_t_max_chk_ls_up_down_afr` | 25 s | timer |

[bin: 4570LO*] [xdf451: c_lamb_sp_ls_act_test_afr]

- Set `c_lamb_min_ls_act_test_afr` below the richest cell you use. Otherwise the DME keeps storing "system too rich". Example: richest target 0.78, new value 0.76. Catalyst protection can ask for less, `ip_lamb_cop` goes down to 0.40, so it can bring the code too. [wiki: Siemens MS45#Fuel Injection Maps] [bin: 4570LO00S04J2R]
- The test also reads the rear sensor. If the rear sensors are gone, a full load target between 0.821 and 0.930 can fail it. `lc_prj_auth_act_test` and `lc_prj_resu_act_test`, both 1, authorise the test; the counter is `c_abc_inc_chk_ls_down`. [xdf451: lc_prj_auth_act_test, lc_prj_resu_act_test, c_abc_inc_chk_ls_down] [assumed: the failure and that 0 stops the test]

**MS45.1: other items**

| Item | Stock | Job |
|---|---|---|
| `c_lamb_sp_afr_thd` | 0.850 (M56 0.880) | threshold that marks a setpoint as rich, for the lambda control |
| `c_lam_max_fsd`, `c_lam_min_fsd` | +18 % (M56 +20 %), -20 % | fuel system fault from the controller |
| `c_ti_lam_max_thd_diag_lam_out`, `c_ti_lam_min_thd_diag_lam_out` | +-27 % | swings of the controller from one limit to the other |

[bin: 4570LO00S04J2R, 4570LO00S0OI3N] [xdf451: c_lamb_sp_afr_thd, c_lam_*_fsd, c_ti_lam_*_thd_diag_lam_out]

- What the DME does differently below `c_lamb_sp_afr_thd` has no source. Compare STFT at targets of 0.86 and 0.84.
- The fuel system fault needs 65 s past the upper limit or 50 s past the lower one (75 s in M56), so a single pull does not trigger it. A wrong injector constant does, within minutes. [bin: 4570LO00S04J2R, 4570LO00S0OI3N] [xdf451: c_t_sum_max_max_fsd, c_t_sum_min_max_fsd] [assumed: that the counters belong to the two limits in this way]
- A rich target by itself gives no controller error here, because the controller compares with the setpoint. The trim limits fire when the base fuel is wrong. [assumed: from the controller structure]
- The XDF descriptions of `c_lam_max_fsd` and `c_lam_min_fsd` are swapped in both XDFs ("max" says minimum). Go by the sign. [xdf450: c_lam_max_fsd, c_lam_min_fsd] [xdf451: c_lam_max_fsd, c_lam_min_fsd]
- Switches: `lc_inh_fsd_man_deac` for the fuel system diagnosis (stock 0; that 1 means "off" is not proven), `lc_inh_man_diag_lam_out` = 1 inhibits the diagnosis of controller swings. [xdf451: lc_inh_fsd_man_deac, lc_inh_man_diag_lam_out]

**MS45.0**

- `c_lamb_sp_ls_act_afr` 0.90 and `c_lamb_sp_ls_act_afl` 1.10 are setpoint limits of the active test of the **rear** sensor. Below 0.90 it must read rich within an air mass of 100 g (`c_maf_int_afr_max_diag`). Stock full load targets already go below 0.90 at high rpm, so a richer target adds no new kind of fault. A missing rear sensor can fail it. [xdf450: c_lamb_sp_ls_act_afr, c_lamb_sp_ls_act_afl, c_maf_int_afr_max_diag] [bin: 4560BO*] [assumed: the sequence, from the group name and units]
- `c_lam_max_fsd` is +20 %. `c_lam_min_fsd` is -100 % in 30 images: the rich side cannot trigger through the controller, which ends at -28 %. In the nine images BK2O, CH2R, CO0R, KK, LK and NK it is -20 % and does trigger. [bin: 4560BO00S0LA2B, 4560BO00S0CH2R, 4560BO00S0LK2B]
- `lc_inh_ls_up_man_deac` belongs to the front sensor diagnosis and exists only here. Stock is 0; the description says 1 deactivates the diagnosis. [xdf450: lc_inh_ls_up_man_deac] [bin: 4560BO*] [assumed: not tested]

Trouble codes for each function are in [dtc.md](dtc.md).

## Sensor configuration c_conf_cat

`c_conf_cat` is a bit field for the exhaust type. [xdf450: c_conf_cat] [xdf451: c_conf_cat]

| Value | RomRaider name | Where |
|---|---|---|
| 0 | "Limited autolearning, 2 banks, control sensors or without CAT" | no stock image; the wiki uses it for "only front sensors" |
| 1 | "Autolearning for 2 banks. Checks control + monitor sensors" | 30 images of 4560BO |
| 2 | "No Autolearning, 2 banks, control + monitor sensors" | all 4570LO images; in 4560BO: BK2O, CH2R, CO0R, KK, LK and NK |

"Control" sensors are the front ones, "monitor" sensors the rear ones. [rr: 4570LO00/Exhaust configuration, 4560BO00/Exhaust configuration] [bin: 4570LO*, 4560BO00S0CH2R, 4560BO00S0CO0R, 4560BO00S0BK2O, 4560BO00S0LA2B] [wiki: Siemens MS45#Cat Delete]

- The configuration is a **learned variant**. A new value has no effect until the variants are reset with `lc_ad_clr_var` = 1. The wiki says this of MS45.1; RomRaider gives the same hint for both. [wiki: Siemens MS45#Cat Delete] [rr: 4560BO00/Exhaust configuration, 4560BO00/Reset learned variants]
- **The wiki contradicts itself on 0.** First it says that no configuration removes the catalysts without also disabling the front widebands. Then it uses 0 to run with the front sensors only. After setting 0, confirm in a log that STFT still moves on both banks. [wiki: Siemens MS45#Cat Delete]
- Only the catalysts gone, all four sensors present: leave the value alone. [assumed: 1 and 2 both name front and rear sensors]

## Removing the rear sensors

MS45.0 and MS45.1. Two ways. Choose one.

**By configuration.** `c_conf_cat` = 0, `lc_ad_clr_var` = 1 for one start, then `lc_ad_clr_var` = 0. The DME then looks for the front sensors only. On MS45.0 the value 0 can bring 800 s of late spark after a start, so zero the two `_wout_cat` tables below as well. [wiki: Siemens MS45#Cat Delete] [assumed: the reset to 0, and that 0 selects the variant without catalyst]

**By switches.** Leave `c_conf_cat` alone.

1. `lc_lsh_down_1` = 0 and `lc_lsh_down_2` = 0: rear heaters off.
2. `lc_inh_ls_down_man_deac` = 1: rear sensor diagnosis. RomRaider: 1 = deactivated. Stock is 0.
3. `lc_inh_cat_diag_man_deac`: catalyst diagnosis. RomRaider says 1 turns it off. The XDF reads "manual deactivation of cat diagnosis inhibition condition", which can mean the opposite. The recipe in [dtc.md](dtc.md) works either way.

[wiki: Siemens MS45#Cat Delete] [rr: 4570LO00/Manual deactivation of downstream oxygen sensor diagnosis, 4570LO00/Manual deactivation of cat diagnosis inhibition condition] [xdf450: lc_lsh_down_1, lc_inh_ls_down_man_deac, lc_inh_cat_diag_man_deac] [xdf451: lc_lsh_down_1, lc_inh_ls_down_man_deac, lc_inh_cat_diag_man_deac]

**Then take the rear sensors out of the control.** The wiki does not mention this step.

- MS45.1: narrow the window of the trim control until it can never be active, for example `c_lamb_sp_min_lam_adj_act` = 1.10 and `c_lamb_sp_max_lam_adj_act` = 0.90. Set `c_lamb_delta_i_max_lam_adj` and `c_lamb_delta_i_min_lam_adj` to 0. [xdf451: c_lamb_sp_min_lam_adj_act, c_lamb_sp_max_lam_adj_act, c_lamb_delta_i_max_lam_adj] [assumed: tuning method]
- MS45.0: fill `ip_t_dly_p_1__vls_dif_dly`, `ip_t_dly_i_1__vls_dif_dly` and the tables of bank 2 with 0. [xdf450: ip_t_dly_*__vls_dif_dly] [assumed: tuning method]

**Catalyst heating without catalysts.** Zero the activation times `ip_t_ch_tq_add`, `ip_t_ch_tq_add_is`, `ip_t_ch_n_sp_is` and `ip_t_ch_ivvt`. That removes late spark, raised idle and the cam shift of the first minutes. On MS45.0 also zero `ip_t_ch_tq_add_wout_cat` and `ip_t_ch_tq_add_is_wout_cat`, the set for the variant without catalyst: they hold up to 800 s and more. On MS45.1 they are 0 already. [wiki: Siemens MS45#Cat Delete] [xdf451: ip_t_ch_tq_add, ip_t_ch_tq_add_is, ip_t_ch_n_sp_is, ip_t_ch_ivvt] [bin: 4560BO*, 4570LO*]

## One wideband for a turbo manifold

**The calibration has no setting for one front sensor.** Each bank has its own controller, sensor circuit and learned values, and no item in either XDF selects "one sensor for both banks". `lc_lam_cbk_cps` has "bank 0, bank 1" in its description, but it belongs to the canister purge check. [xdf450: lc_lam_cbk_cps] [assumed: no such item was found by name or description]

**There is a code patch for one program.** RomRaider lists "O2 sensor configuration" with the states "Dual O2 Sensors (Stock)" and "Single O2 Sensor", made "for turbo applications". It is one byte in the MPC file of `4570LO02S`: the four bytes at 0x423CC change from A3 CD CC 1A to A3 CD CC 18. The stock bytes are in the MPC file of that program. [repo: pazi88/Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml]

- It needs a program write with flash and MPC file, not a calibration write. See [flashing.md](flashing.md).
- Not published for MS45.0 or the E60 programs. The same address holds other code there: do not write it.
- Which bank keeps its sensor is not stated. Before the first start on boost, unplug one front sensor at idle and see which log channel dies. Then check that STFT moves equally on both banks. The diagnosis and heater of the unused input may still set a fault. [assumed: no description and no test in the sources]

Without the patch, best first:

1. **Two sensors in a split manifold.** Keep the banks separate up to the sensors: cylinders 1 to 3 and 4 to 6 in a twin-scroll manifold, one bung each before the turbine. LSU 4.2 before the turbine sees higher pressure, reads further from 1 and lives shorter.
2. **Two sensors after the turbine, side by side.** Both controllers see the mixed gas of all cylinders. Each corrects its own bank, but reads both. The two loops influence each other. Make the banks equal (same constant, same `ip_mff_cor_1` and `ip_mff_cor_2`) and lower the integral gains `ip_lam_i` and `ip_lam_i_i`.
3. **Open loop with an external wideband.** Limits `c_lam_out_max` and `c_lam_out_min` to 0, and the pair `c_lam_out_max_cp` and `c_lam_out_min_cp` as well, adaptation limits to 0, front sensor diagnosis off. The base map must then be right in all conditions.

For option 2 change the second gain set too where `lc_ctl_gain_swi` is 1. [assumed: all three, from the structure of the controller; none was tried on a car]

Do not wire one sensor to both inputs. The heater control and the pump current loop of two controllers would work against each other. [assumed: from the CJ120 controller, one per bank]

## What a log shows

MS45.1 log definition. [adx: AFR-BANK1, AFR-BANK2, STFTBANK1, STFTBANK2, LOAD(MG/STK), MASSAIRFLOW]

- `AFR - Bank 1` is measured lambda x 14.7. Divide by 14.7 before comparing with a table.
- `STFT Bank 1` comes in steps of 0.78 %. It is the controller only. The learned trims are not in this log, so STFT near 0 does not prove a good base map.
- STFT that jumps to 0 in a pull: control has gone open loop. On MS45.1 look for a sensor fault or a protection.
- Both banks +8 % at 100 to 150 kg/h, 0 above: MAF curve. Only one bank: leak, injector or sensor of that bank.
- STFT at +28 or -28 (-25 in the 04J2R group): the controller is at its limit. Measured lambda is then the truth.

## Flaws to look for

- An MS45.0 tuned as if it had wideband feedback, or full load checked with the stock front sensors.
- `c_conf_cat` changed without the variant reset, or `lc_ad_clr_var` left at 1.
- `lc_ad_clr_lam` or `lc_ad_clr` left at 1: the DME starts without trims each time.
- Rear sensors removed, trim control of MS45.1 still active.
- MS45.1: full load target 0.78 with `c_lamb_min_ls_act_test_afr` at 0.821.
- MS45.1: controller gains changed, `_ctl_gain_swi` tables stock with `lc_ctl_gain_swi` = 1.
- The single sensor patch bytes in an MPC file of another program.
- Adaptation limits widened to +-25 % to "get rid of the code". The base is wrong, find out why.
- Full load judged directly after a reset, before the learning areas were driven.
- `lc_mff_ad_add` and the other two set to 0 to switch learning off. They are 0 from the factory.
