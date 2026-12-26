# BMW MS45: DISA, secondary air, fan, thermostat, pumps and power

Contents (read only the section you need):

- Engines and image ids
- DISA intake valve
- Secondary air
- Electric fan
- Map thermostat
- Evap purge and DMTL leak test
- Fuel pump control
- Exhaust flap
- Alternator and battery
- Air conditioning
- Oil level and oil temperature
- Flaws to look for
- What a log shows

## Engines and image ids

MS45.0 (4560BO) and MS45.1 (4570LO). Removal recipes and fault codes are in [dtc.md](dtc.md).

| Label used here | Images |
| --- | --- |
| MS45.0 M54B25 | suffix first letter A, B, K (`4560BO00S0A*`, `B*`, `K*`) [assumed: injector constant 0.38584]. A is probably M54B22 with the same constant, see [software.md](software.md#ms450-4560bo-code-letters) |
| MS45.0 M54B30 | suffix first letter C, L, N [assumed: injector constant 0.32294] |
| MS45.1 E46 M54B30 | 01 to 04 and 0H, 0S codes, with 01R2R and 03R2R |
| MS45.1 E46 M54B25 | 05, 06, 0G codes |
| MS45.1 E83 M54B30 | 0LJ, 0LQ, 0NJ, 0NQ |
| MS45.1 E46 M56B25 | 0OI, 0OP, 0PI, 0PP |

The MS45.1 assignment follows BMW assembly numbers listed in the wiki's Firmware_Files page [wiki: Firmware Files]. Exception: the list has 01R2R and 03R2R as E83 automatic, but their content is E46 manual, see [software.md](software.md#ms451-4570lo-codes-and-the-assembly-list). 01O0R, 01R1R, 03O0R and 03R1R are not in that list; they carry the M54B30 injector constant. Neither are 0LQ3B, 0NQ3B, 0OI2N and 0PI2N, placed here by their code letters [assumed]. [bin: 4570LO00S01R2R, 4570LO00S0LJ2B] The MS45.0 labels come from the injector constant [xdf450: c_fac_mff_ti_stnd_1].

## DISA intake valve

MS45.0 and MS45.1. The DME calls it VIM (variable intake manifold). Output on pin 40 `S_DISA` [pdf: MS45.X_Pinout_v1.0].

| Item | Meaning |
| --- | --- |
| `c_n_vim_l`, `c_n_vim_h` | lower and higher engine speed threshold |
| `c_n_vim_hys` | speed hysteresis |
| `c_fac_maf_max_vim`, `c_fac_maf_max_vim_hys` | load threshold and hysteresis, as a fraction |
| `ip_fac_n_vim` | intake air temperature correction for the switch thresholds, 1.0 at 25 to 30 degC. M54B30 (both variants) and M56: 1.06 at -10 degC to 0.95 at 80 degC. M54B25 (both variants): 1.04 cold to 0.92 at 142 degC |
| `c_vimpwm_1` to `c_vimpwm_6` | output duty for each of six positions |
| `c_vim_av_1` to `c_vim_av_6` | manifold position the air model assumes for the same six |
| `ip_t_vim_eff_vol` | transition time of volumetric efficiency at switching |

[xdf450: c_n_vim_*, c_fac_maf_max_vim*, ip_fac_n_vim, c_vimpwm_*, c_vim_av_*, ip_t_vim_eff_vol; bin: 4560BO00*, 4570LO00*]

No source says whether `ip_fac_n_vim` multiplies the threshold or the measured speed. Multiplied with the threshold, hot air would switch earlier; multiplied with the speed, hot air would switch later. Runner resonance moves up with air temperature, which fits the second reading [assumed: physics; log the switch point at 10 and at 50 degC intake air].

Stock thresholds [bin: 4560BO00*, 4570LO00*]:

| Engine | `c_n_vim_l` | `c_n_vim_h` | hys | load | load hys |
| --- | --- | --- | --- | --- | --- |
| M54B30, both variants | 2400 | 4050 | 32 | 0.635 | 0.051 |
| M54B25 MS45.1 | 2420 | 4060 | 30 | 0.711 | 0.071 |
| M54B25 MS45.0 | 2420 or 2538 | 4060 or 4160 | 30 | 0.711 | 0.071 |
| M56B25 | 320 | 4115 | 32 | 0.609 | 0.051 |

The higher MS45.0 B25 pair is in the 0A* images.

**Six zones.** Two speed thresholds make three speed bands, one load threshold splits each in two. RomRaider shows the six values as a map of three speed rows by two load columns [rr: 4570LO00/DISA PWM Output Duty, 4570LO00/DISA VE Percentage]:

| Speed band | Low load | High load |
| --- | --- | --- |
| below `c_n_vim_l` | 1 | 2 |
| between | 3 | 4 |
| above `c_n_vim_h` | 5 | 6 |

Stock M54 holds 100 % in 1 to 4 and 0 % in 5 and 6, for duty and `vim_av`. **So on a stock M54 only `c_n_vim_h` has an effect.** `c_n_vim_l` and the load threshold separate zones with equal values: moving them does nothing until the zone values differ. M56 holds 0 in zone 1 only, which with 320 rpm is not reached by a running engine. That pattern fits the map order [assumed: RomRaider layout plus both patterns; confirm by giving each `c_vimpwm_*` its own duty and measuring pin 40]. The five calibrations with 0 everywhere are in [dtc.md](dtc.md).

Wiki points to correct: the hysteresis item is `c_n_vim_hys` (there is no separate lower one), and `ip_fac_n_vim` and `ip_t_vim_eff_vol` also depend on VIM, not only the air model tables [wiki: Siemens MS45#DISA Maps].

**Change it.**
- Move thresholds: keep `c_vimpwm_*` and `c_vim_av_*` paired. A valve moved without `vim_av` makes the air model read the wrong table ([load.md](load.md)).
- The `_vim` tables apply at `vim_av` 100 % [xdf450: ip_eff_vol_slop_cam_in_vim, ip_eff_vol_ofs_vim]. 100 % means flap closed, small manifold volume [wiki: Siemens MS45#Intake Manifold Model]. RomRaider's text "100 % duty means that DISA isn't active" and the wiki's "100 % means DISA is on" describe the same state in opposite words [wiki: Siemens MS45#DISA Maps; rr: 4570LO00/DISA PWM Output Duty].
- To find better switch points, log two dyno pulls with the valve held each way (all six duties and `vim_av` 0, then 100), and put the threshold where the curves cross.
- Remove: [dtc.md](dtc.md).

## Secondary air

Relay on pin 3, valve on pin 39. The air mass meter on pins 5 and 15 (`SHFM`) is listed for MS45.1 only [pdf: MS45.X_Pinout_v1.0]. The wiki agrees [wiki: Siemens MS45].

| Item group | Purpose |
| --- | --- |
| `ip_t_sa_off_0`, `ip_t_sa_off_1` | run time against temperature |
| `ip_t_sa_off_dyn_diag` | longer run time when the diagnosis did not complete. MS45.0 peaks at 95 to 105 s, MS45.1 all 0 |
| `c_tco_max_diag_sa` | 69.75 degC in MS45.1 and US MS45.0; -48 in the other MS45.0 images, which switches the diagnosis off [assumed] |
| `c_t_dly_sap_on`, `c_t_dly_sav_on`, `c_t_dly_sap_off`, `c_t_dly_sa_act` | sequencing |
| `c_n_max_sa_deac`, `c_n_max_sa_act`, `c_maf_max_diag_sa`, `c_vb_min_sa` | stop, restart and permit limits |
| `c_temp_coil_sap_max`, `ip_temp_coil_sap_virt` | pump motor protection |
| `ip_saf_mdl`, `ip_fac_saf_amp`, `ip_fac_saf_tam`, `id_saf_tab` | modelled and measured air flow |
| `lc_sa_swi_acq` | model (0) or air meter (1) |
| `lc_sap_det_di` | disables learning whether a pump is fitted |

[xdf451: ip_t_sa_off_0, ip_t_sa_off_dyn_diag, c_tco_max_diag_sa, c_t_dly_sap_on, c_n_max_sa_deac, c_temp_coil_sap_max, ip_saf_mdl, id_saf_tab, lc_sa_swi_acq, lc_sap_det_di]

Stock [bin: 4570LO00*, 4560BO00S0LA2B]:

- MS45.1: run time table identical in all images, 41 s at 5 degC, 18 s from 17 to 33 degC, 0 at and below 0 degC and at 35 degC. `lc_sa_swi_acq` = 1, `lc_sap_det_di` = 1.
- MS45.0: run time differs by calibration, five versions. The longest entry is 80 to 105 s; 4560BO00S0LA2B runs up to 95 s. Only group C is 0 at and below 0 degC. `lc_sa_swi_acq` = 0 in all. `lc_sap_det_di` = 0 in groups A and B, 1 in group C (groups in [dtc.md](dtc.md)).
- Both: stop above 4000 rpm, restart below 2496 rpm, motor limit 125 degC.

The description of `lc_sa_swi_acq` is garbled. The reading 0 = model, 1 = meter is from the wiki and fits the stock values [wiki: Siemens MS45#Secondary Air Pump].

Change: shorten the run by scaling both time tables, and `ip_t_sa_off_dyn_diag` with them on MS45.0. The lambda control waits for the end of the function (`c_t_dly_sa_end`) [xdf450: c_t_dly_sa_end]. Removal: [dtc.md](dtc.md). The pinout lists an `EAC` sensor on pin 25 for M56 [pdf: MS45.X_Pinout_v1.0]. Only the two M56 calibrations 0OP3N and 0PP3N enable it: `lc_var_eac` = 1 and a non-zero error class [xdf451: lc_var_eac, fmy_id_eac.c_err_clas; bin: 4570LO00S0OP3N, 4570LO00S0PP3N].

## Electric fan

PWM output `T_ELUE` on pin 4 [pdf: MS45.X_Pinout_v1.0].

| Item | Purpose |
| --- | --- |
| `ip_n_ecf` | fan stage (0 to 15) against temperature |
| `ip_n_perc_ecf` | stage to duty % |
| `ip_n_ecf_temp_cat`, `ip_n_ecf_temp_gb` | minimum stage from exhaust and gearbox temperature |
| `id_n_ecf_min_accin`, `ip_n_ecf_vs_cor`, `c_n_ecf_hys` | AC request, road speed correction, hysteresis |
| `c_ecfpwm_min`, `c_ecfpwm_max` | duty limits, max 92.19 % |
| `c_ecfpwm_ecf_sub_diag` | duty on failure, 92.19 % |
| `lc_ecfpwm_ecf_man`, `c_ecfpwm_ecf_man` | fixed duty for testing |

[xdf450: ip_n_ecf, ip_n_perc_ecf, ip_n_ecf_temp_cat, ip_n_ecf_temp_gb, id_n_ecf_min_accin, c_ecfpwm_*, lc_ecfpwm_ecf_man]

Stock stage curves. The axis temperature source is not named; read it as coolant [assumed].

| Images | temperature points degC | stages | duty % over stages 0.9, 1, 4.5, 8, 11.5, 15 |
| --- | --- | --- | --- |
| MS45.0 0A*, 0B*, 0C* | 68 to 105 | 0, 1, 4.5, 8.2, 11.3, 15 | 7, 11, 13, 58, 80, 92 |
| MS45.1 E46 | 80 to 105 | 0, 1, 4.5, 8.2, 11.3, 15 | 0, 33, 50, 67, 83, 99.6 |
| MS45.0 0K*, 0L*, 0N*; MS45.1 E83 | 80 to 105 | 0, 1, 1, 1, 4.5, 15 | 0, 33, 50, 67, 83, 92 |

[bin: 4560BO00S0AA2O, 4560BO00S0LA2B, 4570LO00*]

The 99.6 % of the E46 curve is never reached: `c_ecfpwm_max` = 92.19 % limits it [xdf451: c_ecfpwm_max].

Change: for track use move `ip_n_ecf` to lower temperatures or raise the stages. `c_ecfpwm_max` caps the duty. The stage curve is only one input: exhaust, gearbox and AC tables set minimum stages. From stage 0.9 to 1 the duty jumps from 0 to 33 % except in the MS45.0 0A*, 0B*, 0C* images.

## Map thermostat

Heater output `S_KFK` on pin 12 [pdf: MS45.X_Pinout_v1.0]. Heating the wax lowers the coolant temperature [assumed: map thermostat principle].

| Item | Purpose |
| --- | --- |
| `id_tco_sp_ect` | target coolant temperature, no AC (load by rpm) |
| `id_tco_sp_ect_acin` | target with AC |
| `c_tco_min_ect`, `c_tco_bol_ect`, `c_tco_ex_max_ect` | thresholds for full heating and special cases |
| `c_tia_max_ect`, `c_tam_max_ect`, `c_toil_max_ect` | hot operation thresholds |
| `c_tco_tco_ex_plaus_min` | opening temperature of the thermostat, 96 degC |

[xdf450: id_tco_sp_ect, id_tco_sp_ect_acin, c_tco_*_ect, c_tco_tco_ex_plaus_min, c_tia_max_ect, c_tam_max_ect, c_toil_max_ect]

Stock targets are the same in every image of both variants [bin: 4560BO00*, 4570LO00*]:

| Target degC | Light load | Upper two load columns |
| --- | --- | --- |
| no AC | 102 up to about 3500 rpm, 87-90 above | 87 to 90 |
| with AC | 102 up to about 3500 rpm, 80-88 above | 80 to 88 |

M56 differs only in `c_tam_max_ect` (45, else 38.25) and `c_tia_max_ect` (72, else 62.25) [bin: 4570LO00S0PP3N].

Change: for a cooler-running engine, put the target tables at 80 to 87 degC everywhere. The setpoint cannot go below what the wax element and radiator allow. Change both tables: the AC one is separate. A lower coolant temperature moves the temperature dependent fuel and ignition tables. Removal: [dtc.md](dtc.md).

## Evap purge and DMTL leak test

Purge valve: PWM items `ip_cppwm__flow_cor_cps__prs_cps`, `ip_rel_flow_max_cps__n_32__maf`, with `c_t_1_cp` (first purge phase) and `c_t_2_cp`, `c_tco_min_cp` and `c_n_max_cp` as limits [xdf450: ip_cppwm__flow_cor_cps__prs_cps, ip_rel_flow_max_cps__n_32__maf, c_t_1_cp, c_tco_min_cp, c_n_max_cp].

Leak test: the DMTL module (pump, valve, heater) measures pump current at engine off. Enable window: `c_tam_dmtl_min` 1.5 to `c_tam_dmtl_max` 38.25 degC, `c_vb_dmtl_min` 10.9 to `c_vb_dmtl_max` 14.5 V, `c_amp_dmtl_max` 730 hPa, fuel level `c_ftl_dmtl_min` to `c_ftl_dmtl_max`, engine off time `c_t_es_dmtl_min` 300 min [xdf450: c_tam_dmtl_*, c_vb_dmtl_*, c_amp_dmtl_max, c_ftl_dmtl_*, c_t_es_dmtl_min]. `c_conf_dmtl` is 1 in MS45.1 and in the nine US images of MS45.0 (market group C in [dtc.md](dtc.md#scope-and-image-groups)), 0 in the other 30 [bin: 4560BO00*, 4570LO00*].

The pinout lists the DMTL wires for MS45.1 only [pdf: MS45.X_Pinout_v1.0], but those nine MS45.0 files enable it. Ring out the pins on a US MS45.0 car, see [pinouts.md](pinouts.md).

Change: leave purge on for drivability and canister safety. Purge changes mixture in a log: see [lambda.md](lambda.md). No single on/off switch for purge was found. Removal: [dtc.md](dtc.md).

## Fuel pump control

| Engine | Hardware | Items |
| --- | --- | --- |
| M54, both variants | relay, `S_EKP` pin 10 | `c_t_efp_prev`, `c_t_efp`, `ip_t_efp_ast_max`; `ip_vff_efp_fl` all 254 |
| M56B25 (MS45.1) | separate pump control unit (EKPS) on local CAN, pins 31 and 35 | `c_conf_swi_efp_out` = 1, `lc_level_on_efp` = 1, `ip_vff_efp_fl`, `c_vb_efp_ref` = 13.5 |

[pdf: MS45.X_Pinout_v1.0; xdf451: ip_vff_efp_fl, c_conf_swi_efp_out, lc_level_on_efp, c_vb_efp_ref]

- Prime with the engine stopped: `c_t_efp_prev`, 3 s on M54, 2.5 s on M56 [xdf450: c_t_efp_prev; xdf451: c_t_efp_prev].
- `ip_t_efp_ast_max` is not the prime time. It is how long the pump is driven at full duty (99.6 %) from pump-on: M54 16 s at -30 degC down to 4 s at 90 degC; M56 3 s at -35, 1.5 s from 5 to 95 and 3 s at 115 degC [xdf450: ip_t_efp_ast_max; bin: 4560BO00S0LA2B, 4570LO00S01J2R, 4570LO00S0PP3N].
- M56 full load delivery request: 55 l/h at 800 rpm to 130 l/h at 6496 rpm [bin: 4570LO00S0PP3N].

Change: with more fuel demand on M56, raise `ip_vff_efp_fl` above the engine's real consumption [assumed: it is the delivery request; confirm with rail pressure at full load]. On M54 the relay pump runs at full speed and pump capacity is hardware. No source gives its flow, so measure rail pressure at full load: it must hold what the regulator sets. The demand is fuel mass per stroke x rpm x 0.00018 kg/h, six cylinders [assumed: arithmetic]. Larger injectors do not change it; more air or E85 does. Overspeed limiting is in [limits.md](limits.md); the wiki's claim that the speed limiter works through the fuel pump control was not confirmed by any item [wiki: Siemens MS45#Engine Speed Limiter].

## Exhaust flap

Solenoid on pin 18 `S_AKL` [pdf: MS45.X_Pinout_v1.0].

- `ip_pv_min_mt_1_ef` to `ip_pv_min_mt_5_ef`, `ip_pv_min_at_1_ef` to `ip_pv_min_at_5_ef`: pedal threshold against rpm, by gear group.
- `c_vs_min_ef_mt`, `c_vs_min_ef_at`: below this speed the flap is held in the state `c_state_vs_min_ef_mt`, `c_state_vs_min_ef_at` ("continuously opened exhaust flap").
- `c_state_ch_ef`: state during catalyst heating with raised idle. `c_t_ef_ast`: 2 s during cranking. `c_pv_hys_ef`: pedal hysteresis.

[xdf450: ip_pv_min_mt_1_ef, ip_pv_min_at_1_ef, c_vs_min_ef_mt, c_state_vs_min_ef_mt, c_state_ch_ef, c_t_ef_ast, c_pv_hys_ef]

Stock [bin: 4560BO00*, 4570LO00*]:

| Images | gear group 1, manual | gear group 5, manual | speed limit km/h, state |
| --- | --- | --- | --- |
| MS45.0 0K* | 0 % everywhere | 0 % everywhere | 255, state 0 |
| MS45.0 0A*, 0B*, 0C* | 0.4 % everywhere | 120 % to 2080 rpm, 72 % to 3200, then 9.8 % | 15, state 1 |
| MS45.1 E46 M54B25 | same | same | 15, state 1 |
| MS45.1 E46 M54B30 | 0.4 % everywhere | 120 % to 2080 rpm, 95 % to 3200, then 9.8 % | 15, state 0 |
| MS45.0 0L*, 0N*; MS45.1 E83 | 120 % to 2496 rpm, 30 % to 3168, under 1 % from 3200 | same steps, 90 % in the middle | 13, state 1 |
| MS45.1 M56 0OI, 0OP | 45 % to 3200 rpm, then 9.8 % | 120 % to 2080 rpm, 80 % to 3200, then 9.8 % | 1, state 1 |
| MS45.1 M56 0PI, 0PP | 120 % to 2496 rpm, 40 % to 3168, 9.8 % at 3200, 1.6 % at 6016 | 120 %, 70 %, 9.8 %, 1.6 % | 15, state 1 |

120 % means never: the pedal cannot reach it. The groups in between lie between these two. In every image but 0K* the high gears hold the flap state longer, so check all five gear groups, not only group 1. `c_state_ch_ef` has the same value as the speed state in each image.

Pedal above the threshold probably requests "open" [assumed: thresholds fall with rpm; confirm by watching the flap]. To hold one state at all times: all ten pedal tables flat (0 or 119.92), and set `c_state_vs_min_ef_mt`, `c_state_vs_min_ef_at` and `c_state_ch_ef` to match. The 0K* images show another way: speed limits at 255 km/h, so the speed state always applies. Flap or solenoid removed: `c_det_inc_ef` = 0 for the output check (P0477 to P0479) [xdf450: c_det_inc_ef; bin: 4560BO00S0KA2B].

## Alternator and battery

The alternator talks over the bit serial data line, pin 19 `D_BSD` [pdf: MS45.X_Pinout_v1.0].

- Torque loss: `ip_tq_loss_alter`, default on generator error `c_tq_loss_alter_lih` (-8 Nm on M54, 0 on M56). The monitoring limits are `c_tq_loss_alter_lih_mon` (-45 Nm) and `c_tq_loss_alter_min_mon` (-45 to -52 Nm in MS45.0): a loss larger than that needs them too, and they sit in the monitoring sum [xdf450: ip_tq_loss_alter, c_tq_loss_alter_lih, c_tq_loss_alter_lih_mon, c_tq_loss_alter_min_mon; bin: 4560BO00*, 4570LO00S0PP3N].
- `lc_pow_cord_inh`: configuration of alternator power management, 0 in all images. RomRaider says 1 shuts power management off [xdf450: lc_pow_cord_inh; rr: 4570LO00/Alternator Powermanagment].
- `c_v_sp_gen`: substitute generator voltage when the CAN signal is invalid, 14 V, 10.6 V on M56 [xdf451: c_v_sp_gen].
- Faults: `fmy_id_gen.dtc[0]`, `fmy_id_gen_if.dtc[0]`, `fmy_id_gen_diag.dtc[0]`, `fmy_id_bsd.dtc[0]`; counters `c_abc_inc_gen`, `c_abc_inc_gen_if`, `c_abc_inc_gen_diag` (0 on M54), `c_abc_inc_bsd` [xdf450: c_abc_inc_gen*, c_abc_inc_bsd].
- Battery sensor faults `fmy_id_bat_sens.dtc[0]` and alternator bus faults `fmy_id_alter_bn.dtc[0]` also exist. `c_abc_inc_bat_sens` is 0 in MS45.0 and on M54 in MS45.1, 1 on M56 [xdf450: c_abc_inc_bat_sens; xdf451: c_abc_inc_bat_sens]. All their error classes are 0 on BO and LO, except the two alternator bus entries in the 18 images 0A*, 0B* and 0C* of MS45.0, so they probably belong to the BN2000 cars [assumed]. See [e60.md](e60.md).

No charge voltage target map was found. An alternator delete gives gen and BSD faults; zero the counters above, and expect the battery voltage to fall below the DMTL window (10.9 V). Secondary air is not affected: `c_vb_min_sa` is 7 V [xdf450: c_vb_min_sa].

## Air conditioning

The DME drives the compressor relay and suppresses the compressor (ACC) at high load.

- `c_pvs_fl_accin`: pedal threshold 87.5 %, 60 % on M56.
- `c_tco_max_accin`: 117 to 127.5 degC by chassis. `c_toil_max_accin`: 125 to 160 degC. `c_temp_gb_max_accin`: 130 or 150 degC.
- `c_vs_max_accin`: speed condition at high load, 255 km/h, 15 km/h on M56.

[xdf451: c_pvs_fl_accin, c_tco_max_accin, c_toil_max_accin, c_temp_gb_max_accin, c_vs_max_accin; bin: 4570LO00*]

For more power at wide open throttle lower `c_pvs_fl_accin`. Compressor relay fault: `fmy_id_rly_accout.dtc[0]` (XDF address is wrong, see [dtc.md](dtc.md)), `c_det_inc_rly_accout`. Idle with AC: [idle.md](idle.md).

## Oil level and oil temperature

Level sensor `F_OLN` on pin 50, oil pressure switch on pin 16, oil temperature on pin 44 [pdf: MS45.X_Pinout_v1.0].

- No level warning threshold was found in either definition. Only the faults `fmy_id_toil_level.dtc[0]` (P1127 to P1129, `c_abc_inc_toil_level`, 2, 1 on M56) and `fmy_id_qoil_sens.dtc[0]` (no counter) exist [xdf450: c_abc_inc_toil_level, fmy_id_qoil_sens.dtc[0]].
- `c_conf_oil_level_sens` = 1; its description talks about fuel pump control, so do not trust the name alone [xdf450: c_conf_oil_level_sens].
- Oil temperature warnings: `c_toil_chk_ctl_1`, `c_toil_chk_ctl_2`, `c_toil_gs_max`, `ip_n_max_1__toil`, `ip_n_max_2__toil` [xdf450: c_toil_chk_ctl_1, ip_n_max_1__toil]. Speed limits: [limits.md](limits.md). Sensor linearisation `ip_toil__v_toil`: [sensors.md](sensors.md).

## Flaws to look for

- `c_vimpwm_*` changed without the paired `c_vim_av_*`.
- DISA values copied between engines: the M56 lower threshold of 320 rpm on an M54.
- Fan curve from a K, L or N image on a car with another radiator: it holds stage 1 to 92 degC.
- `lc_ecfpwm_ecf_man` = 1 left in a file.
- Thermostat targets lowered but fuel and ignition never checked at the new temperature.
- `ip_vff_efp_fl` edited on M54: nothing listens [assumed: all 254].
- `lc_sap_det_di` = 1 with no pump: the DME still runs and judges it [wiki: Siemens MS45#Secondary Air Pump].
- `c_n_vim_l` or `c_fac_maf_max_vim` moved with all four lower zones still equal: no effect.
- Exhaust flap changed in gear group 1 only.

## What a log shows

The TunerPro definitions give `TCO`, `OILTEMPERATURE`, `SAFVOLTS`, `DMTLVOLTS`, `BATTERYVOLTAGE`, `ENGINESPEED`, `LOAD(MG/STK)` and `RELATIVELOAD`, but no DISA, fan, flap, pump or secondary air output channel [adx: TCO, OILTEMPERATURE, SAFVOLTS, DMTLVOLTS].

- Fan: compare `TCO` with the stage curve and listen, or measure duty on pin 4.
- Secondary air: `SAFVOLTS` rises when the pump moves air (MS45.1) [assumed: meter signal].
- Thermostat: `TCO` against the target in `id_tco_sp_ect` at the same rpm and load.
- DISA and flap: measure the pins or watch the actuator.
