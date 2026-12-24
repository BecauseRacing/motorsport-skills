# BMW MS43: trouble codes (DTC)

Contents (read only the section you need):

- Software covered
- How a fault becomes a code
- Stored P codes and slots
- MS43 code table
- MS42 codes
- Suppressing a code
- What else switches off
- Flaws to look for
- What a log shows

## Software covered

Stock 430069, MS43X001, and MS42 0110C6 where it is noted. The siblings 430037 to 430066 share most of these items. The MS42 inventory uses the same suppression items but different code names, see [MS42 codes](#ms42-codes). Item names and their parts are in [naming.md](naming.md).

## How a fault becomes a code

Each monitored fault has a debounce counter. A fault must be detected a set number of times before it becomes active [wiki: Siemens MS43#Diagnostic Trouble Codes (DTC)].

- c_abc_inc_<name> is added to the counter at each detection.
- c_abc_max_<name> is the limit. The fault is active when the counter reaches it [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes].
- The sources do not say how the counter goes down or resets, nor whether an active fault clears while the engine runs or only at ignition off. That includes the MS43X001 load input fault (DTC 8, `c_abc_inc_load` 2, `c_abc_max_load` 10) and its alpha-N fallback. [bin: MS43_MS43X001_E46_M54B30_EU4_LHD] [assumed: test by reading the fault memory before and after an ignition cycle.] In a log see [log-diagnosis.md](log-diagnosis.md#fallback-to-alpha-n-on-ms43x001).

Stock values in 430069 E46 M54B30 EU4 LHD: `c_abc_inc_iv` = 2 and `c_abc_max_iv` = 10, so five detections in a row make the injector fault active if the counter starts at zero [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. `c_abc_inc_knk` = 3 with `c_abc_max_knk` = 9, and `c_abc_max_lsh_up` = 20 [bin: MS43_MS430069_E46_M54B30_EU4_LHD].

Counts per inventory: 430069 has 79 c_abc_inc_ and 86 c_abc_max_ items. MS43X001 has 77 and 84. MS42 has 68 and 78. In 430069, seven max items have no increment item, so they cannot be zeroed: `c_abc_max_bts_1`, `c_abc_max_bts_2`, `c_abc_max_cs`, `c_abc_max_lam`, `c_abc_max_mis`, `c_abc_max_pvs_h_r_1`, `c_abc_max_pvs_h_r_2`. The wiki says "Not all DTCs can be suppressed" [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes].

## Stored P codes and slots

The ECU turns an active code into an OBD P code through c_dtc_<group>[_<cylinder>]_<slot> items [wiki: Diagnostic Trouble Code Translation]. Each group is one function, for example c_dtc_iv for the injectors, with a cylinder index in some groups (see [naming.md](naming.md#index-and-bank-suffixes)).

**Decode a stored value: keep the lower 14 bits (value AND 0x3FFF) and read them as four hex digits.** Bits 15 and 14 are flags, not part of the code.

| Item | Raw | Code |
| --- | --- | --- |
| `c_dtc_igcfb_0_1` | 0x1301 | P1301 |
| `c_dtc_iv_0_0` | 0x8262 | P0262 |
| `c_dtc_tps_1_0` | 0xC123 | P0123 |
| `c_dtc_isa_1_0` | 0xD506 | P1506 |

All four are from [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. In stock images the flags occur in slot 0 only. Some MS43X001 images also have them on `c_dtc_maf_1` to `c_dtc_maf_3`. The sources do not explain the flags. When you copy a code to another item, copy the raw value. A raw value of 0 means no P code is stored for that slot.

Slots of a circuit fault [assumed: read from the stored codes, no source says it]:

- Slot 0: signal too high or short to battery.
- Slot 1: signal too low or short to ground.
- Slot 2: open circuit, or the general code.
- Slot 3: general or implausible. Often the same as slot 2.

Exceptions: igcfb has the misfire code in slot 1. In cps the open circuit code P0444 is in slots 2 and 3 and the general code P0443 in slot 0. In mis_0 to mis_5, slot 3 is P0313 (misfire with low fuel).

## MS43 code table

The codes are the values stored in stock 430069 [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B30_US], decoded as above. Read the columns this way:

- **Group**: put c_dtc_ in front, and the slot `_0` to `_3` behind. mis_frs, mis_multi and mis_t_seg have no slot.
- **Stored code**: one code means every slot holds it. Four codes are slots 0, 1, 2, 3. 0 means no code. "US" is the value in the US image where it differs.
- **Wiki only**: codes the wiki table lists for the group [wiki: Diagnostic Trouble Code Translation] that neither image stores. The ECU reports the stored code, so use that one. P0xxx is the wiki's placeholder for "no code".
- **Suppress**: the word after c_abc_inc_. `*` means the name differs and was matched by its description [assumed: confirm by setting the fault]. `-` means the group has no increment item.

Compared across all 18 published 430069 images, the EU images store the same codes. Three US images (E46 M54B25, E46 M54B30, E53) add the US codes shown, except vim, which only the two E46 have. The E39 US image (a 430066 port by the MS4X team) has P0344 in cam slot 0, P0369 in cam_ex slot 0, P0455 in dmtl_leak slot 0, and P0411 in slot 0 of sap_safm, sav_safm and sav_1_safm. In several images `c_dtc_lsh_down_2_0` holds 0x2058, which reads P2058. [assumed: a data error in the stock file, P0058 is meant.]

| Group | Stored code | Wiki only | Suppress | Fault |
| --- | --- | --- | --- | --- |
| ad_mec_ref_ivvt_ex | P0014 |  | ad_mec_ref_ivvt* | Exhaust cam over-advanced, reference position |
| ad_mec_ref_ivvt_in | P0011 |  | ad_mec_ref_ivvt* | Intake cam over-advanced, reference position |
| amp | P2229 P2228 P2228 P2228 | P0107 P0108 | amp | Ambient pressure sensor |
| bls_plaus | P0571 |  | bls* | Brake light switch |
| cam | P0340 P0340 P0340 P0341 | P0344 | cam | Intake camshaft sensor |
| cam_ex | P0365 P0365 P0365 P0366 | P0369 | cam_ex | Exhaust camshaft sensor |
| cam_ex_ivvt | P2091 P2090 P0013 P0013 | P1529 P1530 P1531 | ivvt* | Exhaust VANOS solenoid circuit |
| cam_in_ivvt | P2089 P2088 P0010 P0010 | P1523 P1524 P1525 | ivvt* | Intake VANOS solenoid circuit |
| can_boff | P1610 |  | can_boff | CAN bus off |
| cat_diag_1 | P0420 |  | - | Catalyst efficiency, bank 1 |
| cat_diag_2 | P0430 |  | - | Catalyst efficiency, bank 2 |
| cat_eff_1 | P0421 |  | - | Catalyst warm-up efficiency, bank 1 |
| cat_eff_2 | P0431 |  | - | Catalyst warm-up efficiency, bank 2 |
| cps | P0443 P0445 P0444 P0444 |  | cps | Canister purge valve circuit |
| crk | P0339 P0339 P0339 P0335 |  | crk | Crankshaft sensor |
| cs | 0 | P0xxx | - | Clutch switch |
| diagcps | P0441 |  | - | Purge flow incorrect |
| dmtl | P2402 P2401 P2401 P1444 | P1445 P1446 | dmtl | DMTL pump circuit |
| dmtl_leak | 0 P0456 P0456 P0456 (US: P0442 P0456 P0456 P0456) | P0455 | - | Tank system leak |
| dmtlm | P1449 P1448 P1447 P1447 |  | - | DMTL pump current |
| ecf | P0480 |  | ecf | Electric cooling fan circuit |
| ect | P0599 P0598 P0598 P0598 | P1619 P1620 | ect | Map thermostat heater circuit |
| ect_mec | P0128 |  | ect_mec | Thermostat, mechanical |
| ecu | P0604 |  | - | Internal RAM error |
| ef | P0478 P0477 P0477 P0477 |  | ef | Exhaust flap circuit |
| er_ad | 0 | P0xxx | - | Misfire (roughness) adaptation |
| ftl_can | 0 (US: P0460) | none | ftl_can | Fuel level over CAN |
| ftl_obd | 0 (US: P0461) | none | - | Fuel level, OBD check |
| igcfb_0 | P0351 P1301 P0351 P0351 |  | igcfb | Ignition coil cylinder 1 |
| igcfb_1 | P0355 P1305 P0355 P0355 |  | igcfb | Ignition coil cylinder 5 |
| igcfb_2 | P0353 P1303 P0353 P0353 |  | igcfb | Ignition coil cylinder 3 |
| igcfb_3 | P0356 P1306 P0356 P0356 |  | igcfb | Ignition coil cylinder 6 |
| igcfb_4 | P0352 P1302 P0352 P0352 |  | igcfb | Ignition coil cylinder 2 |
| igcfb_5 | P0354 P1304 P0354 P0354 |  | igcfb | Ignition coil cylinder 4 |
| imob | P1666 P1666 P1660 P1660 |  | imob | EWS immobiliser |
| is | P0505 |  | - | Idle control |
| isa_1 | P1506 P1507 P1508 P1508 |  | isa_1 | Idle valve, opening coil circuit |
| isa_2 | P1502 P1503 P1504 P1504 |  | isa_2 | Idle valve, closing coil circuit |
| iv_0 | P0262 P0261 P0201 P0201 |  | iv | Injector cylinder 1 |
| iv_1 | P0274 P0273 P0205 P0205 |  | iv | Injector cylinder 5 |
| iv_2 | P0268 P0267 P0203 P0203 |  | iv | Injector cylinder 3 |
| iv_3 | P0277 P0276 P0206 P0206 |  | iv | Injector cylinder 6 |
| iv_4 | P0265 P0264 P0202 P0202 |  | iv | Injector cylinder 2 |
| iv_5 | P0271 P0270 P0204 P0204 |  | iv | Injector cylinder 4 |
| knk_1 | P0327 |  | knk | Knock sensor 1 circuit |
| knk_2 | P1327 | P0332 | knk | Knock sensor 2 circuit |
| lam_dly_down_1 | P2097 P2096 P2096 P2096 | P0096 P0097 | - | Post-cat sensor signal delay, bank 1 (note 1) |
| lam_dly_down_2 | P2099 P2098 P2098 P2098 | P0098 P0099 | - | Post-cat sensor signal delay, bank 2 (note 1) |
| lam_dly_up_1 | P1090 P1092 P1092 P1092 |  | - | Pre-cat fuel trim (note 2) |
| lam_dly_up_2 | P1091 P1093 P1093 P1093 |  | - | Pre-cat fuel trim (note 2) |
| lam_lim_1 | P2177 P2178 P2178 P1314 | P1083 P1084 | - | Lambda control at limit, bank 1 |
| lam_lim_2 | P2179 P2180 P2180 P1314 | P1085 P1086 | - | Lambda control at limit, bank 2 |
| lam_stop_1 | P0171 P0172 P0172 P1314 |  | - | Mixture adaptation limit, bank 1 |
| lam_stop_2 | P0174 P0175 P0175 P1314 |  | - | Mixture adaptation limit, bank 2 |
| ls_frq_1 | P1087 P1088 P0133 P0133 |  | - | Pre-cat sensor slow, bank 1 |
| ls_frq_2 | P1089 P1094 P0153 P0153 |  | - | Pre-cat sensor slow, bank 2 |
| lsh_down_1 | P0038 P0037 P0036 P0036 |  | lsh_down | Post-cat heater circuit, bank 1 |
| lsh_down_2 | P0058 P0057 P0056 P0056 |  | lsh_down | Post-cat heater circuit, bank 2 |
| lsh_obd_down_1 | P0141 |  | - | Post-cat heater function, bank 1 |
| lsh_obd_down_2 | P0161 |  | - | Post-cat heater function, bank 2 |
| lsh_obd_up_1 | P0135 |  | - | Pre-cat heater function, bank 1 |
| lsh_obd_up_2 | P0155 |  | - | Pre-cat heater function, bank 2 |
| lsh_up_1 | P0032 P0031 P0030 P0030 |  | lsh_up | Pre-cat heater circuit, bank 1 |
| lsh_up_2 | P0052 P0051 P0050 P0050 |  | lsh_up | Pre-cat heater circuit, bank 2 |
| maf | P0103 P0102 P0102 P0102 |  | maf | MAF sensor circuit |
| maf_mafm | P0101 |  | - | MAF range or performance |
| mec_isa | P1500 P1501 P1501 P1501 |  | - | Idle valve stuck open or closed |
| mec_ivvt_ex | P0015 |  | - | Exhaust cam over-retarded |
| mec_ivvt_in | P0012 |  | - | Intake cam over-retarded |
| mec_sav | P0411 |  | - | Secondary air flow incorrect |
| min_saf | P0491 |  | - | Secondary air flow too low |
| mis_0 | P0301 P0301 P0301 P0313 | P1342 P1343 | - | Misfire cylinder 1 |
| mis_1 | P0305 P0305 P0305 P0313 | P1350 P1351 | - | Misfire cylinder 5 |
| mis_2 | P0303 P0303 P0303 P0313 | P1346 P1347 | - | Misfire cylinder 3 |
| mis_3 | P0306 P0306 P0306 P0313 | P1352 P1353 | - | Misfire cylinder 6 |
| mis_4 | P0302 P0302 P0302 P0313 | P1344 P1345 | - | Misfire cylinder 2 |
| mis_5 | P0304 P0304 P0304 P0313 | P1348 P1349 | - | Misfire cylinder 4 |
| mis_frs | P0313 | none | - | Misfire with low fuel level |
| mis_multi | P0300 | none | - | Multiple cylinder misfire |
| mis_t_seg | P0336 | none | t_seg_diag* | Segment time (crank signal) |
| mon_plaus | P1602 |  | - | Self test, control module |
| mon_tqi_av | P1603 |  | - | Self test, torque monitoring |
| mon_tqi_n_max | P1604 |  | - | Self test, speed monitoring |
| msw_2 | P1565 |  | msw_2 | Steering wheel buttons |
| msw_3 | P1565 |  | msw_3 | Steering wheel buttons |
| msw_tog | P1567 |  | msw_tog | Steering wheel buttons, toggle bit |
| mtc_ctl_1 | P1638 |  | - | Throttle stuck for a short time |
| mtc_ctl_2 | P1639 |  | - | Throttle stuck permanently |
| mtc_ctl_3 | P1637 |  | - | Throttle control deviation |
| mtc_dr | P1636 |  | mtc_dr | Throttle motor circuit |
| pvs_1 | P2123 P2122 P2122 P2122 | P1122 P1123 | pvs_sp_1* | Pedal sensor 1 circuit |
| pvs_2 | P2128 P2127 P2127 P2127 | P1222 P1223 | pvs_sp_2* | Pedal sensor 2 circuit |
| pvs_bls_bts_plaus | 0 | P0xxx | - | Brake light switch against brake test switch |
| pvs_pvs | P2120 | P1120 | - | Pedal sensor 1 against 2 |
| pvs_ratio | P2121 | P1121 | pvs_ratio | Pedal sensor ratio |
| r_igcfb | P0350 |  | r_igcfb | Ignition feedback resistance |
| rly_accout | P0533 P0532 P0532 P0532 |  | rly_accout | A/C compressor relay output |
| rly_efp | P0232 P0231 P0231 P0231 |  | rly_efp | Fuel pump relay circuit |
| rly_main | P1695 |  | rly_main | Main relay |
| rly_main_dly | 0 | P0xxx | - | Main relay delay |
| sa_1 | P0491 |  | - | Secondary air flow too low, bank 1 |
| sa_2 | P0492 |  | - | Secondary air flow too low, bank 2 |
| sa_conf | P0411 |  | - | Secondary air flow incorrect |
| safm | P1419 |  | - | Secondary air MAF sensor |
| sap | P1414 P1413 P1413 P1413 |  | sap | Secondary air pump relay circuit |
| sap_safm | 0 | P0411 | - | Secondary air flow incorrect |
| sav | P0413 P0414 P0414 P0414 |  | sav | Secondary air valve circuit |
| sav_1_safm | 0 | P0411 | - | Secondary air flow incorrect |
| sav_safm | 0 (US: P2440) | P0411 | - | Secondary air flow incorrect |
| t_es | 0 (US: P1515) | none | t_es | Engine-off time plausibility |
| t_igcfb_2 | P0350 |  | - | Ignition feedback |
| t_lam_act | P0125 |  | - | Coolant too cold for closed loop |
| tam_can | 0 (US: P0070) | none | tam_can | Ambient temperature over CAN |
| tco | P0118 P0117 P0117 P0117 |  | tco | Coolant temperature sensor circuit |
| tco_ex | P2185 P2184 P2184 P2184 | P1111 P1112 | tco_ex | Radiator outlet temperature sensor circuit |
| tco_ex_plaus | 0 (US: P2185 P2183 P2183 P2183) | none | - | Radiator outlet temperature plausibility |
| tco_max | P0116 |  | - | Coolant temperature range or performance |
| tco_stuck | 0 (US: P3199) | none | - | Coolant temperature stuck |
| teg_down_2 | 0 | P0431 | teg* | Exhaust gas temperature post-cat, bank 2 (note 3) |
| teg_up_1 | 0 | P0431 | teg* | Exhaust gas temperature pre-cat, bank 1 (note 3) |
| teg_up_2 | 0 | P0431 | teg* | Exhaust gas temperature pre-cat, bank 2 (note 3) |
| tia | P0113 P0112 P0112 P0112 |  | tia | Intake air temperature sensor circuit |
| tia_plaus | 0 (US: P111E P111F P0111 P0111) | none | tia_plaus | Intake air temperature plausibility |
| toil | P0198 P0197 P0197 P0197 |  | toil | Oil temperature sensor circuit |
| tout_amt_1 | P1611 |  | tout_amt_1 | CAN timeout, AMT/SMG gearbox |
| tout_asr_1 | P1613 |  | tout_asr_1 | CAN timeout, ASR 1 |
| tout_asr_3 | P1613 |  | tout_asr_3 | CAN timeout, ASR 3 |
| tout_etcu_1 | P0600 |  | tout_etcu_1 | CAN timeout, automatic gearbox |
| tout_icl_2 | P1612 |  | tout_icl_2 | CAN timeout, instrument cluster 2 |
| tout_icl_3 | P1612 |  | tout_icl_3 | CAN timeout, instrument cluster 3 |
| tout_imob | P1661 P1661 P1661 P1662 |  | tout_imob | EWS, no message |
| tout_pste_1 | 0 | P0xxx | tout_pste_1 | CAN timeout, power steering |
| tps_1 | P0123 P0122 P0122 P0122 |  | tps_1 | Throttle sensor 1 circuit |
| tps_2 | P0223 P0222 P0222 P0222 |  | tps_2 | Throttle sensor 2 circuit |
| tps_ad | P1632 P1633 P1634 P1635 |  | tps_ad_bol* | Throttle adaptation: condition, limp-home position, spring test, lower stop |
| tps_maf_1 | P0121 |  | - | Throttle sensor 1 against MAF |
| tps_maf_2 | P0221 |  | - | Throttle sensor 2 against MAF |
| tps_st_chk_1 | P1675 |  | - | Throttle sensor 1 stuck |
| tps_st_chk_2 | P1694 |  | - | Throttle sensor 2 stuck |
| tqi_amt_1 | P1670 P1653 P1654 P1654 |  | tqi_amt_1 | Torque does not follow the AMT gearbox request |
| tqi_lim | P1605 |  | - | Torque limiting criteria |
| tqi_n_max_nvmy_mon | P1604 |  | - | Self test, speed monitoring |
| var_amp | P1171 P1172 P1173 P1173 |  | - | Ambient sensor type learning |
| vcc_poti_1 | P1624 |  | vcc_poti | Pedal sensor supply 1 |
| vcc_poti_2 | P1625 |  | vcc_poti | Pedal sensor supply 2 |
| vdmtl | P2420 P2419 P2419 P2419 | P1451 P1452 | vdmtl | DMTL switching solenoid circuit |
| vim | 0 (US: P1513 P1512 P1512 P1512) |  | vim | DISA circuit |
| vls_down_1 | P0138 P0137 P0140 P0140 |  | vls_down | Post-cat sensor signal, bank 1 |
| vls_down_2 | P0158 P0157 P0160 P0160 |  | vls_down | Post-cat sensor signal, bank 2 |
| vls_down_act_chk_1 | P2271 P2270 P2270 P2270 | P1143 P1144 | - | Post-cat sensor activity check, bank 1 (wiki: "???") |
| vls_down_act_chk_2 | P2273 P2272 P2272 P2272 | P1149 P1150 | - | Post-cat sensor activity check, bank 2 (wiki: "???") |
| vls_down_afl_1 | P0139 |  | - | Post-cat sensor slow, bank 1 |
| vls_down_afl_2 | P0159 |  | - | Post-cat sensor slow, bank 2 |
| vls_down_post_puc_1 | P1097 |  | vls_down_post_puc | Post-cat sensor slow after overrun fuel cut, bank 1 |
| vls_down_post_puc_2 | P1098 |  | vls_down_post_puc | Post-cat sensor slow after overrun fuel cut, bank 2 |
| vls_down_t_1 | P0139 |  | vls_down_t | Post-cat sensor slow, bank 1 |
| vls_down_t_2 | P0159 |  | vls_down_t | Post-cat sensor slow, bank 2 |
| vls_jump_1 | P1088 P1088 P1178 P1119 |  | - | Pre-cat sensor slow switching, bank 1 |
| vls_jump_2 | P1096 P1096 P1095 P1114 |  | - | Pre-cat sensor slow switching, bank 2 |
| vls_stk_1 | P0136 |  | - | Post-cat sensor circuit, bank 1 |
| vls_stk_2 | P0156 |  | - | Post-cat sensor circuit, bank 2 |
| vls_up_1 | P0132 P0131 P0134 P0134 |  | vls_up | Pre-cat sensor signal, bank 1 |
| vls_up_2 | P0152 P0151 P0154 P0154 |  | vls_up | Pre-cat sensor signal, bank 2 |
| vs | P0500 |  | - | Vehicle speed sensor |

Notes:

1. The wiki calls P0096 to P0099 "Intake Air Temperature Sensor 2". That is the generic text for those numbers and does not fit this group. The stored P2096 to P2099 are the post-cat trim codes [assumed: from the general OBD code list].
2. The wiki calls P1090 and P1092 too lean, bank 1 and bank 2, and P1091 and P1093 too rich, bank 1 and bank 2. That does not fit groups split by bank. Bank and direction are open.
3. The wiki gives P0431, which is a catalyst code. The images store no code.

MS43X001: the safm slots are now `c_dtc_ff_0` to `c_dtc_ff_3`, the flex fuel sensor, with P0179 in slot 0 and P0178 in the others. The E46 M54B22 image still holds P1419 there [bin: MS43_MS43X001_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B22_EU4_LHD]. A bad load input reports P0103 or P0102 through `c_dtc_maf_0` to `c_dtc_maf_3`.

## MS42 codes

MS42 has 134 k_dtc_ and 16 c_dtc_ items. They hold one code each, with no slots, and the same flag bits. The values are equal in all stock images [bin: MS42_0110C6_E46_M52TUB28_EU3_LHD]. The names are German, see [naming.md](naming.md#german-names-in-ms42). Bank or cylinder order is as written.

| Items | Code |
| --- | --- |
| `k_dtc_ev_0` to `k_dtc_ev_5` (injector, cylinder 1, 5, 3, 6, 2, 4) | P0201 P0205 P0203 P0206 P0202 P0204 |
| `k_dtc_verb_auss_0` to `k_dtc_verb_auss_5` (misfire) | P0301 P0305 P0303 P0306 P0302 P0304 |
| `k_dtc_multi_mis`, `k_dtc_mis_seg` | P0300, P0370 |
| `k_dtc_lm`, `k_dtc_lm_hfm` (MAF) | P0101 |
| `k_dtc_mdk1`, `k_dtc_mdk2`, `k_dtc_mdk_plau`, `k_dtc_mdk_adap`, `k_dtc_sk_mdk` (throttle) | P0120 |
| `k_dtc_mdk_mech_kl`, `k_dtc_mdk_mech_ko`, `k_dtc_h_bridge` | P0505 |
| `k_dtc_mdk1_supply`, `k_dtc_mdk2_supply` | P0608 |
| `k_dtc_pwg1`, `k_dtc_pwg2`, `k_dtc_pwg_plau`, `k_dtc_pwg_mdk_plau`, `k_dtc_sk_pwg` (pedal) | P0220 |
| `k_dtc_tkw`, `k_dtc_tkw_max` (coolant), `k_dtc_tal` (intake air), `k_dtc_toel` (oil) | P0116, P1115, P0111, P1161 |
| `k_dtc_kw` (crank), `c_dtc_cam`, `c_dtc_cam_ex` | P0335, P0340, P0340 |
| `k_dtc_kr1`, `k_dtc_kr2` (knock) | P0325, P0330 |
| `c_dtc_cam_in_ivvt`, `c_dtc_cam_ex_ivvt` (VANOS solenoid) | P1525, P1529 |
| `c_dtc_mec_ivvt_in`, `c_dtc_mec_ivvt_ex` (VANOS mechanical) | P1522, P1523 |
| `k_dtc_rv_ad_mech_ref_e`, `k_dtc_rv_ad_mech_ref_a` (VANOS reference, intake, exhaust) | P1519, P1520 |
| `c_dtc_is`, `c_dtc_isa_1`, `c_dtc_isa_2`, `c_dtc_isa_mec` (idle) | P0505 |
| `k_dtc_uls_lb_up_1`, `k_dtc_uls_lb_up_2` (pre-cat sensor) | P0130, P0150 |
| `k_dtc_uls_sprung_1`, `k_dtc_uls_sprung_2`, `k_dtc_ls_freq_1`, `k_dtc_ls_freq_2` | P0133, P0153, P0133, P0153 |
| `k_dtc_uls_hub_1`, `k_dtc_uls_hub_2` | P0134, P0154 |
| `k_dtc_lsh_up_1`, `k_dtc_lsh_up_2`, `k_dtc_lsh_down_1`, `k_dtc_lsh_down_2` (heaters) | P0135, P0155, P0141, P0161 |
| `k_dtc_lr_grz_1`, `k_dtc_lr_grz_2` (lambda control limit) | P0170, P0173 |
| `k_dtc_katw_1`, `k_dtc_katw_2` (catalyst) | P0420, P0430 |
| `k_dtc_slp`, `k_dtc_slv`, `k_dtc_sls_1`, `k_dtc_sls_2` (secondary air) | P0418, P0412, P0410, P0410 |
| `k_dtc_tev` (purge valve), `k_dtc_ldp`, `k_dtc_leck_gr`, `k_dtc_leck_kl`, `k_dtc_leck_05mm` | P0443, P1470, P0441, P0442, P1478 |
| `k_dtc_disa`, `k_dtc_kfk`, `k_dtc_kfk_mech` (DISA, map thermostat) | P1593, P1622, P1624 |
| `k_dtc_tv` (road speed), `k_dtc_timeout_egs1` | P0500, P0600 |
| `k_dtc_cu`, `k_dtc_stg`, `c_dtc_mccu_comm` (ECU) | P0601 |
| `k_dtc_uls_ksma_up_1`, `k_dtc_uls_ksma_up_2`, `k_dtc_uls_ksub_up_1`, `k_dtc_uls_ksub_up_2` | P0130, P0150, P0130, P0150 |
| `k_dtc_uls_ksma_down_1`, `k_dtc_uls_ksma_down_2`, `k_dtc_uls_ksub_down_1`, `k_dtc_uls_ksub_down_2` | P0136, P0156, P0136, P0156 |
| `k_dtc_uls_nkat_fm_1`, `k_dtc_uls_nkat_fm_2` (post-cat sensor) | P0139, P0159 |
| `k_dtc_uls_nkat_sa_1`, `k_dtc_uls_nkat_sa_2`, `k_dtc_uls_nkat_nsa_1`, `k_dtc_uls_nkat_nsa_2`, `k_dtc_uls_nkat_time_1`, `k_dtc_uls_nkat_time_2` | P0140, P0160, P0140, P0160, P0140, P0160 |
| `k_dtc_lsh_obd_up_1`, `k_dtc_lsh_obd_up_2`, `k_dtc_lsh_obd_down_1`, `k_dtc_lsh_obd_down_2` (heaters) | P0135, P0155, P0141, P0161 |
| `k_dtc_lr_anschl_1`, `k_dtc_lr_anschl_2`, `k_dtc_lr_trim_vk_1`, `k_dtc_lr_trim_vk_2`, `k_dtc_lr_trim_nk_1`, `k_dtc_lr_trim_nk_2` | P0170, P0173, P0170, P0173, P0170, P0173 |
| `k_dtc_pwg1_adap`, `k_dtc_pwg2_adap`, `k_dtc_slv_mech`, `k_dtc_t_lr_akt` | P0220, P0220, P0410, P0125 |
| `k_dtc_fc_tev`, `k_dtc_ct`, `k_dtc_rs_cc`, `k_dtc_rs_ctoc`, `k_dtc_rs_otcc`, `k_dtc_rul`, `k_dtc_low_fuel` | P0440, P1476, P1475, P1477, P1477, P1145, P1250 |

These store 0, so they give no P code: the EWS items, `c_dtc_ef`, `k_dtc_can_b_o`, `k_dtc_cs`, the seven k_dtc_t_zsr_ items, the three k_dtc_mfl_ items, the ASC and instrument timeouts, `k_dtc_bls_plaus`, `k_dtc_bls_pwg`, `k_dtc_elm`, `k_dtc_lu_adap`, `k_dtc_mtc_off`, `k_dtc_rl_kk`, `k_dtc_rl_kp`, `k_dtc_tka`, `k_dtc_vepu` and `c_dtc_igcfb_r`. The wiki table is for MS43: its codes differ here for the idle valve, the exhaust cam sensor and the mechanical VANOS faults.

## Suppressing a code

The wiki's method is to zero the increment item [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes]: set c_abc_inc_<name> to 0, so the counter never rises and the code never becomes active. The MS42 page gives the same method [wiki: Siemens MS42#Suppressing Diagnostic Trouble Codes].

- The item name is c_abc_inc_ plus the group name without c_dtc_. For a group with a cylinder index, drop the index: c_dtc_iv_0 uses `c_abc_inc_iv`. For a group whose name ends in a number that is part of the name, keep it: c_dtc_tps_1 uses `c_abc_inc_tps_1`.
- In 430069, 43 wiki groups have an increment item with the same name, and 28 more have one once the index is dropped. For 13 groups the name differs, see the `*` rows of the table. The rest have none, for example tps_maf_1, mis_0 and cat_diag_1.
- One increment can serve several groups. `c_abc_inc_vls_down` covers both banks, and `c_abc_inc_iv` all six injectors.
- The threshold is c_abc_max_<name>. It sets how many detections are needed. Zero the increment, not the threshold.
- Some increments are 0 in the stock file, so a fault that never sets may be off by design. E46 M54B30 EU4: `c_abc_inc_dmtl`, `c_abc_inc_ect_mec`, `c_abc_inc_ef`, `c_abc_inc_ftl_can`, `c_abc_inc_r_igcfb`, `c_abc_inc_sap`, `c_abc_inc_sav`, `c_abc_inc_t_es`, `c_abc_inc_tam_can`, `c_abc_inc_teg`, `c_abc_inc_tia_plaus`, `c_abc_inc_tout_asr_3`, `c_abc_inc_tout_pste_1`, `c_abc_inc_vdmtl` and `c_abc_inc_vls_down_post_puc` [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. In the US image only `c_abc_inc_ef`, `c_abc_inc_r_igcfb`, `c_abc_inc_teg` and `c_abc_inc_vls_down_post_puc` are 0 [bin: MS43_MS430069_E46_M54B30_US].
- The sources describe no class or mask value for suppression. The only mechanism written down is the increment and the threshold. Do not assume a mask.
- Suppressing a code does not switch off the function it reports. The wiki says so for MS43 and MS42 [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes].

## What else switches off

- **Config switches that turn a function and its diagnosis off together.** At 0, the 430069 inventory describes `c_conf_dmtl`, `c_conf_ecf` and `c_conf_ef` as "function and diagnosis not active". `c_conf_sav_diag` at 0 turns off the diagnosis [xdf43: c_conf_dmtl, c_conf_ecf, c_conf_ef, c_conf_sav_diag]. [assumed: with the diagnosis off, its code cannot set.]
- **Single diagnosis switches.** `lc_ena_ftl_plaus` at 0 turns off the fuel tank level plausibility check [xdf43: lc_ena_ftl_plaus]. `lc_inh_diag_tam_plaus` is the reverse: at 1 the ambient temperature plausibility check is off [xdf43: lc_inh_diag_tam_plaus].
- **Immobiliser, MS43X001.** The release has no EWS logic and no imob or tout_imob item. The changelog note that c_conf_imob shares its address with `c_abc_inc_tout_imob` belongs to a beta version [wiki: MS43X Changelogs].
- **Load input, MS43X001.** `c_abc_inc_load` must not be zero. The wiki says that zeroing it stops the ECU from detecting a bad load input, and so disables the fall back to Alpha/N [wiki: MS43X Custom Firmware]. The matching threshold is `c_abc_max_load`.
- **Flex fuel input, MS43X001.** A bad input substitutes the blending values `c_ff_fac_ti_diag_sub`, `c_ff_fac_iga_diag_sub`, `c_ff_fac_bc_diag_sub` and `c_ff_fac_cam_diag_sub`. The wiki writes these names without fac_, which the inventory does not have, so the inventory spelling is used here. Its detection is `c_abc_inc_ff`. The wiki does not say whether zeroing it stops the substitution. With `c_conf_ff` at 0 the same four values are the fixed blending factors [wiki: MS43X Custom Firmware].
- **Idle control valve delete, M54B30.** The page zeroes `c_abc_inc_isa_1` and `c_abc_inc_isa_2`, sets `c_n_isa_diag` to 8160 and sets the factor map `ip_fac_pq_isa_mon` to 1.000 [wiki: ICV Delete Values]. The page changes more idle and pedal maps than these. The full list is in [idle.md](idle.md).
- **Post-cat lambda sensors, analog inputs.** The page zeroes `c_abc_inc_vls_down` and `c_abc_inc_vls_down_t`, sets `c_conf_cat` to 0 or 1, then clears variant adaptations [wiki: Additional Analog Inputs For Logging With MS43].

## Flaws to look for

- An increment at 0 hides the code, but the function still runs. A tune that depends on a hidden code hides a real fault.
- Load input increment at 0 in MS43X001. The Alpha/N fall back is lost [wiki: MS43X Custom Firmware].
- A P code read from the slot number. The slot is not the cylinder, and some groups repeat a code in two slots (see [Stored P codes and slots](#stored-p-codes-and-slots)).
- A P code taken from the wiki table where the ECU stores another one, for example P0107 for the ambient sensor (stored: P2229 and P2228). Use the stored column.
- A raw value read without the mask. 0xD506 is P1506, not P5506.

## What a log shows

The two MS43 log definitions in the sources (v2.9 M54B30 and MS43X001) have no DTC field. Read codes with the flasher instead. The MS4x Flasher has a DTC reader with raw hex output [wiki: MS4x Flasher]. That output is the ECU's internal fault record, not a P code. The sources do not document its layout. The MS43X001 pages use internal fault numbers too: 8 for the load input and 94 for the flex sensor [wiki: MS43X Custom Firmware].
