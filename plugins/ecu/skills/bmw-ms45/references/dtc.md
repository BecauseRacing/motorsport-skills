# BMW MS45: trouble codes and fault suppression

Contents (read only the section you need):

- Scope and image groups
- Fault record items
- Decoding the stored numbers
- Debounce counters
- Ways to suppress a fault
- Faults a tuner meets
- Recipe: catalysts removed
- Recipe: rear sensors removed
- Recipe: secondary air removed
- Recipe: DISA removed
- Recipe: evap removed
- Recipe: map thermostat removed
- Readiness and OBD bytes
- Flaws to look for
- What a log shows

## Scope and image groups

MS45.0 (4560BO) and MS45.1 (4570LO). E60 families are not covered here. Device items are in [devices.md](devices.md).

MS45.0 calibrations differ by market. The second letter of the id suffix (`4560BO00S0?X??`, X) sorts them. These group names are used below [bin: 4560BO00*].

| Group | Suffix letter X | `c_obd_state_2` | `c_conf_cat` | `c_conf_dmtl` |
| --- | --- | --- | --- | --- |
| A | A, B, E, N | 97 | 1 | 0 |
| B | F, G | 0 | 1 | 0 |
| C | H, K, O | 109 | 2 | 1 |

All MS45.1 images have 109, 2 and 1 [xdf451: c_obd_state_2, c_conf_cat, c_conf_dmtl]. Group C is the US set [assumed: from the switches]: `lc_var_gs_eobd`, "variant EOBD (=1) or US (=0)", is 0 in group C and in MS45.1, 1 in groups A and B [xdf450: lc_var_gs_eobd; xdf451: lc_var_gs_eobd; bin: 4560BO00*, 4570LO00*]. Groups A and B are useful as a pattern: they show how the factory switched off the US-only checks on the same program.

Every edit below needs the checksums redone, see [software.md](software.md) and [flashing.md](flashing.md). Counters whose name ends in `_mon` (0x296 to 0x2BF) also need the monitoring sum. The `_mon2` counters, all other counters and all fault records lie outside that range and need only the CRC and signature [xdf450: c_abc_inc_*_mon, c_abc_max_*_mon, c_abc_inc_*_mon2; xdf451: c_abc_inc_*_mon, c_abc_inc_*_mon2].

## Fault record items

MS45.0 and MS45.1. Each diagnosis instance has three items. Instances: 245 in MS45.0, 257 in MS45.1 [xdf450: fmy_id_*; xdf451: fmy_id_*].

| Sub-item | Shape | Description says | What to know |
| --- | --- | --- | --- |
| `fmy_id_maf.dtc[0]` | 6 words | diagnostic trouble codes for the instance | five P code slots and one BMW code, see below |
| `fmy_id_maf.envd` | 4 bytes | environment data of the customer specific freeze frame | four variable numbers. The list behind the numbers is not in the sources |
| `fmy_id_maf.c_err_clas` | 1 byte | error class for the instance | meaning of the value is not documented |

Error class values differ by market, not only by fault: the MAF instance is 180 or 184 in group A, 16 in group B, 68 in group C and in MS45.1 [xdf450: fmy_id_maf.c_err_clas; xdf451: fmy_id_maf.c_err_clas]. The tables `id_clas_a_fmt` and `id_clas_b_fmt` carry no real description, so what MIL, storage or limp behaviour a value selects is unknown.

Class 0 marks an entry that calibration does not use [assumed: `sa_sys`, `sa_safm`, `sa_sav` are 0 in all MS45.0 images, the DMTL entries are 0 in 26 of the 30 images without DMTL, and in MS45.1 `gen_diag` is 0 exactly where its counter increment is 0; confirm by provoking a fault] [bin: 4560BO00*, 4570LO00*]. Copying a non-zero class from another market changes the reaction in an unknown way.

## Decoding the stored numbers

MS45.0 and MS45.1. **Write each word in hexadecimal. The four hex digits are the code.** No flag bits have to be masked.

| Index | Content |
| --- | --- |
| 0 to 3 | P code per failure type: 0 high or short to battery, 1 low or short to ground, 2 open, 3 implausible [assumed: pattern of the P codes below] |
| 4 | a fifth P code slot, used by few instances. Its failure type is not known |
| 5 | BMW code, the four hex digits a BMW tester shows [assumed: meaning; the number match is proven below] |

0 means no code in that slot. The digits are hexadecimal, not decimal: P167A (`dcc`), P111E (`tia_plaus`) and P150C (`bat_sens`) contain letters [xdf450: fmy_id_dcc.dtc[0], fmy_id_tia_plaus.dtc[0], fmy_id_bat_sens.dtc[0]].

Proof of the number format: `id_err_dtc_mis` (DTC table declaration for misfire diagnosis) holds in decimal 769 773 771 774 770 772 768 787 in row 1. That is hex 0301 0305 0303 0306 0302 0304 0300 0313. Row 2 holds 10050 to 10055, 10062 and 10386, hex 2742 to 2747, 274E and 2892. Those are index 5 of `mis_0` to `mis_5`, `mis_mpl` and `mis_low_fuel`. Both variants hold the same table [xdf450: id_err_dtc_mis; xdf451: id_err_dtc_mis].

Instances that agree with their own name, both variants [bin: 4560BO00S0LA2B, 4570LO00S0PP3N]:

| Instance name (item prefix fmy id) | Stored words, decimal | Read as |
| --- | --- | --- |
| maf | 259, 258, 0, 0, 0, 10115 | P0103, P0102, BMW 2783 |
| iv_0 | 610, 609, 513, ... | P0262, P0261, P0201: injector 1 high, low, open |
| tco_el | 280, 279, ... | P0118, P0117: coolant sensor |
| mis_0 | 769, 769, 769, ..., 10050 | P0301, BMW 2742 |
| cat_diag_1, cat_diag_2 | 1056 and 1072 | P0420, P0430 |

**Four `.dtc[0]` items point 8 bytes too far in both XDFs**: `rly_accout`, `ecf_el`, `tecu`, `ecu_ram`. Every record is 18 bytes: 12 bytes of codes, 4 of `.envd`, 1 class, 1 filler. For these four the XDF starts at the fifth word, so it shows the BMW code in index 1, then the environment and class bytes, then the start of the next record. Read 12 bytes from the XDF address minus 8. Writing zeros through the XDF item destroys the BMW code, environment and class of this record and the first code of the next record (for `rly_accout`: P1414 of `sap`) [bin: 4560BO00S0LA2B, 4570LO00S0PP3N].

| Instance | XDF address 450 / 451 | Real start 450 / 451 | Codes |
| --- | --- | --- | --- |
| rly_accout (A/C relay) | 0x9322 / 0x961A | 0x931A / 0x9612 | P0647 P0646 P0645, BMW 27C2 |
| ecf_el (electric fan) | 0x9358 / 0x9650 | 0x9350 / 0x9648 | P0692 P0691 P0480, BMW 279D |
| tecu (ECU temperature) | 0x96A6 / 0x999E | 0x969E / 0x9996 | P0669 P0668, BMW 2893 |
| ecu_ram | 0x96CA / 0x99C2 | 0x96C2 / 0x99BA | P0604 P0604, BMW 2779 |

`fmy_id_bn_*` instances are CAN related and store only index 5 (CD94 to CDA9), except that `bn_tq_etcu` and `bn_tq_amt` also hold P codes in MS45.1 [xdf450: fmy_id_bn_*; xdf451: fmy_id_bn_tq_etcu.dtc[0]].

To find the instance behind a code, decode all `.dtc[0]` items of the user's own bin and search index 0 to 5.

## Debounce counters

MS45.0 and MS45.1.

- `c_abc_inc_maf`: added to the counter at each failed check [xdf450: c_abc_inc_*].
- `c_abc_max_maf`: the fault is recognised when the counter reaches it [xdf450: c_abc_max_*].
- `c_det_inc_*`, `c_det_max_*`: the same pair for output driver and electrical checks (VIM, SAP, SAV, purge valve, fan, thermostat heater, sensor heaters, DMTL, exhaust flap, idle valve, VANOS solenoid) [xdf450: c_det_inc_*].
- Only a few counters have a decrement item: `c_abc_dec_isc`, `c_abc_dec_ftl_min` and the `c_abc_dec_bn_*` set [xdf450: c_abc_dec_*]. How the others count down is not known.

MAF: increment 2, limit 30, so 15 failed checks from zero. Injector: 2 and 10 [xdf450: c_abc_inc_maf, c_abc_max_maf, c_abc_inc_iv, c_abc_max_iv; bin: 4560BO00S0LA2B].

To stop a fault from setting, zero the increment, not the limit [assumed: 0 never reaches the limit; a limit of 0 might trip at once].

Instances with no counter of either kind include misfire, catalyst efficiency, mixture (`fsd`), leak test result, `diagcps` and the secondary air flow checks [xdf450: c_abc_inc_*].

Stock images already ship increments at 0 where a check is not wanted, for example `c_det_inc_sav` in MS45.0, `c_abc_inc_ect_mec` and the three DMTL increments in groups A and B, and every `c_abc_inc_bn_*` [bin: 4560BO00*, 4570LO00*]. This is the factory's own way to switch a counter off.

## Ways to suppress a fault

MS45.0 and MS45.1.

| Way | Switches off | Keeps running |
| --- | --- | --- |
| Increment to 0 | the fault never becomes active | the monitor, the function and its outputs. A substitute value or limp action tied to the fault probably never engages either [assumed] |
| `.dtc[0]` words to 0 | the reported number only [assumed] | detection, fault memory entry, substitute functions and limp mode [assumed]. Avoid |
| Enable window out of reach | the check never starts: `c_tco_max_diag_sa` -48, `c_tco_min_diagcps` 141.75, `c_tam_min_tco_ex_plaus_diag` 142.5 degC. Factory state of groups A and B [bin: 4560BO00S0LA2B] | the hardware function itself |
| Error threshold out of reach | the check runs and always passes: `c_cat_max_diag` | the monitor and any test it commands |
| `lc_inh_*_man_deac` = 1 | one diagnosis group: cat, rear sensors, front sensors (`lc_inh_ls_up_man_deac`, MS45.0), mixture, secondary air. **Direction not certain, see below** | the hardware function itself [xdf450: lc_inh_*_man_deac] |
| Configuration byte | function and diagnosis of the device (`c_conf_dmtl`) [assumed: a factory calibration without DMTL uses 0 with zero DMTL increments] | |
| Global switch `lc_mis_inh` = 1 | all misfire monitoring modules [xdf450: lc_mis_inh] | stock 0 in all images |
| `c_obd_state_2` bit | the monitor is reported as not supported [assumed] | monitor and fault codes |

**Direction of `lc_inh_*_man_deac`.** Stock is 0 in every image, so the bins do not show it. The sources disagree:

| Item | Siemens description | Reads as 1 = |
| --- | --- | --- |
| `lc_inh_ls_down_man_deac`, `lc_inh_ls_up_man_deac` | deactivation of the sensor diagnosis | diagnosis off |
| `lc_inh_cat_diag_man_deac`, `lc_inh_sa_man_deac`, `lc_inh_fsd_man_deac` | deactivation of the inhibition (conditions) | nothing inhibits the diagnosis any more: it may run more often |
| `lc_inh_safm_man_deac` | "switch of the inhibition (=1)" | the same |

[xdf450: lc_inh_ls_down_man_deac, lc_inh_ls_up_man_deac, lc_inh_cat_diag_man_deac, lc_inh_sa_man_deac, lc_inh_fsd_man_deac, lc_inh_safm_man_deac]

The wiki and the RomRaider definition use 1 = diagnosis off for cat, rear sensors and secondary air [wiki: Siemens MS45#Secondary Air Pump; rr: 4570LO00/Manual deactivation of cat diagnosis inhibition condition, 4570LO00/Manual deactivation of SA diagnosis]. Neither shows a test. For the rear sensors all sources agree. For the others use the window or threshold item in the recipes below, which works whichever way the switch reads, and treat the switch as optional [assumed: a drive cycle with the fault present and only the switch set would settle it].

Substitute behaviour that a fault can start and that has its own items: fan duty in case of failure `c_ecfpwm_ecf_sub_diag` (92.19 %), alternator loss default `c_tq_loss_alter_lih`, generator voltage substitute `c_v_sp_gen` [xdf450: c_ecfpwm_ecf_sub_diag, c_tq_loss_alter_lih, c_v_sp_gen]. MAF and throttle faults are in [load.md](load.md) and [torque-throttle.md](torque-throttle.md).

## Faults a tuner meets

Codes are P codes of slots 0 to 4 without zeros, then the BMW code. 450 and 451 mean MS45.0 and MS45.1 only. All numbers from [bin: 4560BO00S0LA2B, 4570LO00S0PP3N].

| Area | Instance | P codes / BMW | Items |
| --- | --- | --- | --- |
| MAF | maf | 0103 0102 / 2783 | `c_abc_inc_maf`, `c_abc_max_maf` |
| MAF against throttle | load_tps_plaus | 0101 1510 2227 / 28DD | `c_abc_inc_load_tps_plaus` |
| Torque monitor, load | maf_tps_mon_1 | 16A7 16A8 / 28A2 | `c_abc_inc_maf_mon` [assumed: name] |
| Mixture limit | fsd_1, fsd_2 | 0171 0172, 0174 0175 / 2882, 2883 | `lc_inh_fsd_man_deac`. 30 of 39 MS45.0 images (groups A and B) have `c_lam_min_fsd` -100 %, so the controller cannot set 0172 or 0175 there. 0171 and 0174 are too lean, 0172 and 0175 too rich, the first pair bank 1 [assumed: SAE numbering]. A wrong injector constant sets them within minutes, see [lambda.md](lambda.md) |
| Front sensors, 450 | vls_up_*, ls_up_swt_*, ls_up_frq_* | 0132 0131 0134 and 0152 0151 0154; 0133 and 0153 among others | `c_abc_inc_vls_up_max`, `lc_inh_ls_up_man_deac` |
| Front sensors, 451 | el_lsl_*, oc_lsl_*, ls_up_dyn_vld_* | 0132 0131 3014; 2243 2251 2237 2626; 0133 | `c_abc_inc_el_lsl_1`, see [lambda.md](lambda.md) |
| Front heaters | lsh_up_1, lsh_up_2 | 0032 0031 0030, 0052 0051 0050 | `c_det_inc_lsh_up` |
| Rear sensors | vls_down_max, _min, _oc | 0138 0137 0140, 0158 0157 0160 | `c_abc_inc_vls_down_max`, `lc_inh_ls_down_man_deac` |
| Rear heaters | lsh_down_1, lsh_down_2 | 0038 0037 0036, 0058 0057 0056 / 2716, 2717 | `c_det_inc_lsh_down` |
| Rear heater function | obd2_lsh_down_1, _2 | 0141, 0161 / 289C, 289D | no counter |
| Catalyst | cat_diag_1, cat_diag_2 | 0420, 0430 / 2738, 273D | `c_cat_max_diag`, `lc_inh_cat_diag_man_deac` |
| Misfire | mis_0 to mis_5 (cyl 1, 5, 3, 6, 2, 4) | 0301 0305 0303 0306 0302 0304 / 2742-2747 | `lc_mis_inh`, `id_err_dtc_mis` |
| Misfire, multiple and low fuel | mis_mpl, mis_low_fuel | 0300 / 274E, 0313 / 2892 | `c_abc_inc_mis_low_fuel` |
| Secondary air flow | sa_sys, sa_sap, sa_safm, sa_sav | 1418 1411 0411 1412; 0491 0492; 2430; 2440 | `c_tco_max_diag_sa`, `lc_inh_sa_man_deac`, `lc_inh_safm_man_deac` |
| Secondary air outputs | sap, sav | 1414 1413 1453; 0412 0414 0413 | `c_det_inc_sap`, `c_det_inc_sav` |
| Secondary air MIL | sa_sap_mil | 0411 / 2760 | none found |
| DISA | vim | 1513 1512 1511 / 281E | `c_det_inc_vim` |
| VANOS solenoid | slv_ivvt_in_1, _ex_1 | 2089 2088 0010, 2091 2090 0013 | `c_det_inc_slv_ivvt` |
| VANOS mechanical and reference | mec_ivvt_*, ref_ivvt_* | 0012, 0015, 0011, 0014 | `c_abc_inc_ref_ivvt`; see [vanos.md](vanos.md) |
| Thermostat heater | ect_el | 0599 0598 0597 / 279C | `c_det_inc_ect_el` |
| Thermostat mechanical | ect_mec | 0128 / 279B | `c_abc_inc_ect_mec` |
| Purge valve output, purge flow | cps, diagcps | 0443 0445 0444 / 2772; 0440 / 276D | `c_det_inc_cps`; `c_tco_min_diagcps` |
| DMTL parts | dmtls, dmtl_pump, dmtlh, dmtlm | 2420 2419 2418; 2402 2401 2400; 1431 1430 1429; 1449 1448 1434 1447 | `c_det_inc_dmtls`, `c_det_inc_dmtl_pump`, `c_det_inc_dmtlh`, `c_conf_dmtl` |
| Tank leak | dmtl_leak | 450: 0455 0442 (group C and 451: 0442 0456) / 27CC | `c_conf_dmtl` |
| Exhaust flap | ef | 0478 0477 0479 / 279E | `c_det_inc_ef` |
| Fan, A/C relay | ecf_el, rly_accout | 0692 0691 0480 / 279D; 0647 0646 0645 / 27C2 | `c_det_inc_ecf_el`, `c_det_inc_rly_accout` |
| Torque monitor | tqi_av_mon_1, tqi_n_max_mon_1 | 16C1, 16C2 / 28AD, 28B1 | `c_abc_inc_tqi_av_mon`, `c_abc_inc_tqi_n_max_mon` |
| EWS immobiliser | imob_1 to imob_4 | 1668 1667 1666 1665; 1660 1661 1662; 1655 1663 1664 / 2737, 27A4, 27DC, 2894 | `c_abc_inc_imob_1`, `c_abc_inc_imob_2` |

The `vls_down_min` and `_oc` instances have no counter of their own name. `c_abc_inc_vls_down_max` probably serves them [assumed].

The secondary air flow checks, misfire and catalyst monitors judge the engine, not a wire: they set because hardware was changed. EWS is the key transponder check over a serial line. A flasher tool can remove it ([flashing.md](flashing.md)); zeroing the counters only hides the code.

A monitoring fault (`_mon`) is the second line that guards torque. Fix the model it disagrees with ([torque-throttle.md](torque-throttle.md)). Zeroing its counter removes the reaction to a real runaway torque [assumed].

## Recipe: catalysts removed

Rear sensors stay in place or not (next section). Items exist in both variants.

| Step | Item | MS45.0 | MS45.1 |
| --- | --- | --- | --- |
| 1. Raise the error threshold to the end of its range | `c_cat_max_diag` | 12.81 (A, B) or 5.98 (C): 2-byte item, set 1000 | 0.5: 1-byte item, end 3.98. Also `c_cat_max_sum_diag` and `c_cat_max_50_diag` |
| Alternative used by the community | `lc_inh_cat_diag_man_deac` 0 to 1 | direction not certain | direction not certain |
| 2. Optional: stop catalyst heating | `lc_inh_tq_add_ch` 0 to 1 removes only the torque reserve request | optional | optional |
| 3. Optional: readiness report | `c_obd_state_2` bit 0 to 0 | A: 97 to 96. C: 109 to 108. B: already 0 | 109 to 108 |

Step 1 works because a higher CAT_DIAG value means a worse catalyst: the MS45.1 limit for "efficiency lower than 50 %" (1.80) lies above the emission limit (0.5) [xdf450: c_cat_max_diag; xdf451: c_cat_max_diag, c_cat_max_50_diag, c_cat_max_sum_diag]. MS45.1 judges both banks together (`lc_cat_diag_resu` = 1), so the common limit `c_cat_max_sum_diag` matters most there [xdf451: lc_cat_diag_resu] [assumed: that no-catalyst values stay below the end of the 1-byte range; confirm with a fault readout].

The monitor still runs in this case. In MS45.1 it commands its own lambda swings while active (`ip_lamb_sp_de_cat_diag_pls`). `c_n_32_cat_diag_deac_thd`, 4000 rpm stock, is the speed above which it is switched off: 0 should keep it off entirely [xdf451: ip_lamb_sp_de_cat_diag_pls, c_n_32_cat_diag_deac_thd] [assumed: from the description].

For full removal of catalyst heating, zero the four time tables `ip_t_ch_tq_add`, `ip_t_ch_tq_add_is`, `ip_t_ch_n_sp_is` and `ip_t_ch_ivvt` (ignition, first idle, idle speed and VANOS share of it) [xdf450: ip_t_ch_*; wiki: Siemens MS45#Cat Delete]. In MS45.0 also zero `ip_t_ch_tq_add_wout_cat` and `ip_t_ch_tq_add_is_wout_cat`: the "vehicle variant without catalyst" set still holds 800 and 815 s in the rows from 17 to 33 degC in every image, so the ignition part keeps running if that variant is active. In MS45.1 both are all zero [bin: 4560BO00*, 4570LO00*].

`c_conf_cat` sets the exhaust and sensor layout. RomRaider names the values: 0 limited auto learning, front sensors only or no catalyst; 1 auto learning, front and rear sensors; 2 no auto learning, front and rear sensors [rr: 4570LO00/Exhaust configuration]. Stock is 1 in groups A and B, 2 in group C and MS45.1. The wiki contradicts itself on 0: once it only drops the rear sensors, once it also disables the front wideband sensors. Leave it alone when only the catalysts are gone. On MS45.0 the value 0 can bring 800 s of late spark after a start: zero both `_wout_cat` tables first [assumed: 0 selects the variant without catalyst / log spark after a start at 20 C]. After any change set `lc_ad_clr_var` = 1 to relearn the variants, then back to 0 [wiki: Siemens MS45#Cat Delete] [assumed: it initialises at every start while 1].

## Recipe: rear sensors removed

The rear sensors also trim the lambda control and feed the catalyst monitor, so do the catalyst step too.

| Step | Item | MS45.0 | MS45.1 |
| --- | --- | --- | --- |
| 1. Catalyst monitor | step 1 of the catalyst recipe | yes | yes |
| 2. Rear sensor diagnosis | `lc_inh_ls_down_man_deac` = 1 | yes | yes |
| 3. Heating off | `lc_lsh_down_1`, `lc_lsh_down_2` = 0 | yes | yes |
| 4. Heater driver check | `c_det_inc_lsh_down` = 0 | yes | yes |
| 5. Signal counters, only if a code still sets | `c_abc_inc_vls_down_max` = 0 | plus `c_abc_inc_chg_ls_down` (sensors swapped check) | plus `c_abc_inc_chk_ls_down`, `c_abc_inc_vls_down_fl`, `c_abc_inc_vls_down_puc` |

Not covered by any counter: the heater function check (P0141, P0161). It should fall under step 2 [assumed: the switch names the whole rear sensor diagnosis; read the fault memory to confirm]. `c_abc_inc_vls_down_min_cold` is 0 already [bin: 4560BO00*, 4570LO00*]. The description of `lc_lsh_down_1` is "enable oxygen sensor heating" [xdf450: lc_lsh_down_1]. The wiki's other route is `c_conf_cat` = 0 plus a variant reset instead of steps 2 and 3 [wiki: Siemens MS45#Cat Delete]; see its contradiction and the `_wout_cat` tables in the catalyst recipe. No on/off switch for the rear trim control was found, only its enable windows and reactivation thresholds: see [lambda.md](lambda.md) and check the trim values in a log. Bit 5 and bit 6 of `c_obd_state_2` also cover the front sensors, so leave them.

## Recipe: secondary air removed

Whether the DME expects a pump is a learned variant: `lc_sap_det_di` disables that auto learning [xdf450: lc_sap_det_di]. The wiki says that with learning disabled the DME assumes a pump is fitted and runs it, and that with learning on an absent pump disables the diagnosis [wiki: Siemens MS45#Secondary Air Pump].

| Step | Item | MS45.0 | MS45.1 |
| --- | --- | --- | --- |
| 1. Flow diagnosis never starts | `c_tco_max_diag_sa` = -48 (raw 0) | A, B: already -48. C: 69.75, set -48 | 69.75, set -48 |
| 2. Never run the pump | `ip_t_sa_off_0` and `ip_t_sa_off_1` all 0 | yes | yes |
| 3. No extended run for an incomplete diagnosis | `ip_t_sa_off_dyn_diag` all 0 | stock holds up to 95, 100 or 105 s: **set 0** | already 0 |
| 4. Use the model, not the meter | `lc_sa_swi_acq` = 0 | stock | stock 1, set 0 |
| 5. Relay output check, if the relay is gone | `c_det_inc_sap` = 0 | yes | yes |
| 6. Valve output check | `c_det_inc_sav` | already 0 | 0 on M54, 1 on M56: set 0 |
| 7. Forget the learned pump | `lc_sap_det_di` = 0, then variant reset (`lc_ad_clr_var`) | A, B: stock 0. C: stock 1 | stock 1 |
| 8. Readiness report | `c_obd_state_2` bit 3 to 0 | C: 109 to 101. A, B: already 0 | 109 to 101 |
| Community switches | `lc_inh_sa_man_deac`, `lc_inh_safm_man_deac` = 1 | direction not certain | direction not certain |

Step 1: the item has no description, but it sits in the secondary air monitoring category and the factory set it to the bottom of its range in all 30 EOBD images, whose pump runs without this diagnosis [xdf450: c_tco_max_diag_sa; bin: 4560BO00*] [assumed: highest coolant temperature for the diagnosis]. Least edits: steps 1 to 3, plus 4 on MS45.1; add 5 and 6 for removed wiring [assumed: nothing left can run or judge the system; confirm with a cold start and a fault readout]. Step 7 is the wiki route.

Step 3 is easy to miss: the table is "time delay to terminate SA function (in reason of not complete SA diagnosis)" and shares its temperature axis with the two run time tables. With only those zeroed the DME may still run the pump [xdf450: ip_t_sa_off_dyn_diag].

The wiki says `ip_t_sa_off_1` appears unused [wiki: Siemens MS45#Secondary Air Pump]. Stock holds the same data in both, so zero both [xdf450: ip_t_sa_off_0, ip_t_sa_off_1].

## Recipe: DISA removed

Same items in both variants. Device details: [devices.md](devices.md).

1. `c_det_inc_vim` = 0: the driver check never counts.
2. `c_vimpwm_1` to `c_vimpwm_4` = 0 and `c_vim_av_1` to `c_vim_av_4` = 0. Positions 5 and 6 are 0 already. The model then uses only the tables without `_vim` [xdf450: ip_eff_vol_slop_cam_vo_vim, ip_eff_vol_slop_cam_vo].
3. Tune the air model to the new manifold: [load.md](load.md).

The factory ships that state: `c_vimpwm_1` to `c_vimpwm_4` and `c_vim_av_1` to `c_vim_av_4` are all 0 in one MS45.0 calibration and in four MS45.1 calibrations [bin: 4560BO00S0CO0R, 4570LO00S01O0R, 4570LO00S01R1R, 4570LO00S03O0R, 4570LO00S03R1R].

The wiki instead makes the `_vim` and plain tables identical and zeroes the counter [wiki: Siemens MS45#Deleted DISA and the Variable Intake Manifold]. That works too and needs more edits.

## Recipe: evap removed

| Step | Item | MS45.0 groups A, B | MS45.0 group C and MS45.1 |
| --- | --- | --- | --- |
| 1. Leak test off | `c_conf_dmtl` 1 to 0 | already 0 | yes |
| 2. DMTL output checks | `c_det_inc_dmtl_pump`, `c_det_inc_dmtls`, `c_det_inc_dmtlh` = 0 | already 0 | yes |
| 3. Purge valve output check | `c_det_inc_cps` = 0 | yes | yes |
| 4. Purge flow check (P0440) never starts | `c_tco_min_diagcps` and `c_tco_min_diagcps_1` = 141.75 | already 141.75 | 85.5 and 45 or 48.75: set 141.75 |
| 5. Readiness report | `c_obd_state_2` bit 2 to 0 | already 0 | 109 to 105 |

Least edits: steps 1 to 4. Steps 1, 2 and 4 copy what groups A and B ship [bin: 4560BO00S0LA2B]. The items of step 4 are the minimum coolant temperature for the purge valve function check: 141.75 degC is never reached [xdf450: c_tco_min_diagcps, c_tco_min_diagcps_1]. The purge function itself still opens the output and corrects fuel for it: see [devices.md](devices.md).

## Recipe: map thermostat removed

A plain wax thermostat in place of the heated one.

| Step | Item | MS45.0 groups A, B | MS45.0 group C and MS45.1 |
| --- | --- | --- | --- |
| 1. Heater output check | `c_det_inc_ect_el` = 0 | yes | yes |
| 2. Warm-up check (P0128) | `c_abc_inc_ect_mec` = 0 | already 0 | yes |
| 3. Radiator outlet sensor plausibility (P2183), only if it sets | `c_tam_min_tco_ex_plaus_diag` = 142.5 | already 142.5 | -9.75, set 142.5 |

Step 3 compares coolant and radiator outlet temperature around an opening point of 96 degC (`c_tco_tco_ex_plaus_min`), which a cooler wax thermostat does not meet [xdf450: c_tam_min_tco_ex_plaus_diag, c_tco_tco_ex_plaus_min] [assumed: 142.5 degC minimum ambient blocks the check, as in groups A and B]. Zero step 2 only if the engine really cannot reach temperature. With a working thermostat the check is a useful warning.

## Readiness and OBD bytes

MS45.0 and MS45.1.

- `c_obd_state_2` holds which non-continuous monitors are supported: bit 0 catalyst, 2 evap, 3 secondary air, 5 oxygen sensors, 6 sensor heaters [rr: 4570LO00/Catalyst monitoring, 4570LO00/Evaporative system monitoring, 4570LO00/Secondary air system monitoring, 4570LO00/Oxygen sensor monitoring, 4570LO00/Oxygen sensor heater monitoring]. 97 against 109 differ exactly in evap and secondary air.
- `c_obd_state_1` is the same for the continuous monitors: bits 0 to 2 supported (misfire, fuel system, components), bits 4 to 6 their status [rr: 4570LO00/Misfire monitoring supported, 4570LO00/Misfire monitoring status]. It is 7 in groups A, C and MS45.1, 0 in B [xdf450: c_obd_state_1].
- `c_clc_ready_obd_1`, "calibration byte to force readiness to 0 without calculation", is 112 (bits 4 to 6) in every image [xdf450: c_clc_ready_obd_1]. That matches the status bits of `c_obd_state_1`, so it forces the three continuous monitors to complete. It does **not** reach catalyst, evap or secondary air, and no second byte for those exists in either definition [assumed: from the `_1` suffix and the bit pattern].
- `c_conf_mil` is 6, 1 in group B [xdf450: c_conf_mil]. Its meaning is not documented.

**The wiki's readiness trick is mixed up.** It tells you to set `lc_ls_cat_diag_cdn_man_act` to 1 and calls it "switch to set the fault of the CAL data ROM test inactive" [wiki: Siemens MS45#Cat Delete]. RomRaider labels the same item "disable CAT efficiency diagnosis" [rr: 4570LO00/Manual deactivation of CAT efficiency diagnosis]. In both XDFs `lc_ls_cat_diag_cdn_man_act` is "flag to set diagnosis condition manually", stock 0: 1 would release the diagnosis, not stop it [assumed: description]. The quoted text belongs to `val_mo3_swi_cal_cks`, the monitoring checksum switch, where A5h means inactive [xdf450: lc_ls_cat_diag_cdn_man_act, val_mo3_swi_cal_cks]. Do not write 1 to either for readiness. To take the catalyst out of the readiness report clear bit 0 of `c_obd_state_2`: the monitor then reads as not supported, not as complete.

## Flaws to look for

- `.dtc[0]` zeroed instead of the counter: the reaction to the fault is still there, now with no code.
- One of the four misplaced `.dtc[0]` items (`rly_accout`, `ecf_el`, `tecu`, `ecu_ram`) written through the XDF: the next record is damaged too.
- `lc_inh_cat_diag_man_deac` or `lc_inh_sa_man_deac` = 1 as the only edit: the direction is not proven.
- MS45.0 pump delete with `ip_t_sa_off_dyn_diag` left at stock (up to 105 s).
- `c_abc_max_*` lowered or zeroed instead of the increment.
- `lc_ls_cat_diag_cdn_man_act` or `val_mo3_swi_cal_cks` changed "for readiness".
- A `_mon` counter changed and the monitoring sum not corrected.
- `lc_mis_inh` = 1 in a race file: no misfire protection of the catalyst or the engine.
- `lc_sap_det_di` = 1 kept with the pump removed.
- Error class bytes edited by copying from another market's file.
- Values copied from MS45.0 to MS45.1 by address. Names match, addresses do not.

## What a log shows

The public log definitions have no fault or readiness channel [adx: TCO, SAFVOLTS, DMTLVOLTS]. Read the fault memory with a flasher or an OBD tool before and after a full warm cycle. Compare both the P code and the BMW code with the table above. To prove that a recipe worked: clear faults, do a cold start and a drive with idle, cruise and overrun, then read the memory again.
