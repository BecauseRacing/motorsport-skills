# BMW MS45: VANOS

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Angles and signs
- Setpoint maps
- Cold to warm
- Range and calibration
- Stock setpoints
- Differences between images
- Enable, rates and limits
- Overlap and the other models
- Tuning the setpoints
- Other camshafts
- VANOS fault
- What a log shows
- Flaws to look for

Items hold for MS45.0 (4560BO) and MS45.1 (4570LO). Image groups are defined in [torque-throttle.md](torque-throttle.md#scope-and-calibration-groups). The ECU's own word for VANOS is IVVT. E60 files have the same twelve setpoint tables at other addresses. [rr: 4560BN00/Intake VANOS target - Warm Engine, 4570LN00/Intake VANOS target - Warm Engine]

## Angles and signs

- Degrees crank. Intake values are positive, exhaust values negative. The definitions call them "target spread". [xdf450: ip_cam_sp_2_in_pl__n__maf_ivvt, ip_cam_sp_2_ex_pl__n__maf_ivvt]
- They are the distance of the valve lift peak from gas exchange TDC. [assumed: usual meaning of spread, and it fits the opening angles / degree wheel]
- **Closer to 0 = more overlap.** Intake 86 is advanced, 126 retarded. Exhaust -80 is retarded, -105 advanced.
- Rest position: `c_cam_ini_in` and `c_cam_ini_ex`, "spread with IVVT passive". This is the least overlap. [xdf450: c_cam_ini_in, c_cam_ini_ex]

## Setpoint maps

| State | Intake | Exhaust | Size |
| --- | --- | --- | --- |
| Idle, cold | `ip_cam_sp_1_in_is__n__maf_ivvt` | `ip_cam_sp_1_ex_is__n__maf_ivvt` | 6x6 |
| Idle, warm | `ip_cam_sp_2_in_is__n__maf_ivvt` | `ip_cam_sp_2_ex_is__n__maf_ivvt` | 6x6 |
| Part load, cold | `ip_cam_sp_1_in_pl__n__maf_ivvt` | `ip_cam_sp_1_ex_pl__n__maf_ivvt` | 16x12 |
| Part load, warm | `ip_cam_sp_2_in_pl__n__maf_ivvt` | `ip_cam_sp_2_ex_pl__n__maf_ivvt` | 16x12 |
| Full load, cold | `ip_cam_sp_1_in_fl__n` | `ip_cam_sp_1_ex_fl__n` | 16, by rpm |
| Full load, warm | `ip_cam_sp_2_in_fl__n` | `ip_cam_sp_2_ex_fl__n` | 16, by rpm |
| Catalyst heating | `ip_cam_sp_ch_in`, in gear `ip_cam_sp_ch_dri_in` | `ip_cam_sp_ch_ex`, `ip_cam_sp_ch_dri_ex` | 8x8 |

[xdf450: ip_cam_sp_1_*, ip_cam_sp_2_*, ip_cam_sp_ch_*] The XDFs say "thermal condition 1" and "2". RomRaider labels them cold and warm. [rr: 4560BN00/Intake VANOS target - Cold Engine, 4560BN00/Intake VANOS target - Warm Engine]

- `ip_cam_sp_2_in_is__n__maf_ivvt` is described as "condition 1". The name is right, the text is a copy fault. [xdf450: ip_cam_sp_2_in_is__n__maf_ivvt]
- Full load starts at `ip_pv_max_fl_ivvt__n`: 85.2 % pedal from 2000 rpm in 4560BO B30 and 45.1 E83, 84.0 in the 2.5 and 45.1 E46 images, M56 77 falling to 60 % with rpm. Below 2000 rpm the limit is lower: about 62 % at 600 rpm, 75 at 1000. [bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S0OI2N] Full load fuel starts a little earlier, near 80 %. [bin: 4560BO00S0LA2B]
- The pedal map asks for full torque from 70 % already. So between 70 and 85 % pedal the engine is at full load on the **part load** maps. Both sets should be close at the top of the load axis. Stock differs there by up to 7 deg on the intake (L/N at 3900 rpm: 98.6 part load, 105.4 full load). [bin: 4560BO00S0LA2B]
- All four part load maps share the load axis (to 600 mg/stk on the B30, 480 on the 2.5, 440 on M56). All eight part and full load maps share the rpm axis. [xdf450: ip_cam_sp_1_in_pl__n__maf_ivvt, ip_cam_sp_2_in_fl__n; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N]

## Cold to warm

Weight tables `ip_fac_cam_in_is__tco__tco_st`, `ip_fac_cam_ex_is__tco__tco_st`, `ip_fac_cam_in_pl__tco__tco_st`, `ip_fac_cam_ex_pl__tco__tco_st`, by coolant now and coolant at start. [xdf450: ip_fac_cam_*]

- 1 = cold map, 0 = warm map. [assumed: 1 at -10 C, 0 at 85 C, and the heating tables fit / log cam angles while warming up]
- B30: 0.28 at 60 C, 0.16 at 73 C, 0 from 85 C. The 2.5 part load is 0.31 at 60 C. [bin: 4560BO00S0LA2B, 4560BO00S0BA2O]
- A pull at 70 C coolant does not test the warm maps alone.
- M56 has 0 everywhere in both idle weight tables: idle always uses the warm map. [bin: 4570LO00S0OI2N]
- To tune with one set only: write the warm maps into the cold ones. Do it at higher loads first. There the cold maps hold less overlap. Idle is the exception: the B30 cold idle map has the exhaust at -97.4 from 600 rpm, 7 deg more overlap than warm. [bin: 4560BO00S0LA2B, 4570LO00S01J2R]

## Range and calibration

| Item | 3.0 | 2.5, M56 |
| --- | --- | --- |
| `c_cam_ini_in` rest, intake | 126 | 120 |
| `c_cam_adj_rng_max_in` travel | 40.1 | 40.1 |
| Usable intake | 86 to 126 | 80 to 120 |
| `c_cam_ini_ex` rest, exhaust | -104.9 | -104.9 |
| `c_cam_adj_rng_max_ex` travel | 25.1 | 25.1 |
| Usable exhaust | -80 to -105 | -80 to -105 |
| `c_cam_op_in` opening angle | 239.9 | 227.9 |
| `c_cam_op_ex` opening angle | 227.9 | 227.9 |

[bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S01J2R, 4570LO00S05J2R, 4570LO00S0OI2N; xdf450: c_cam_adj_rng_max_in, c_cam_adj_rng_max_ex, c_cam_op_in, c_cam_op_ex] The usable rows are rest minus travel.

- A setpoint outside the range cannot be reached. The control error stays and counts for the diagnosis.
- A 3.0 map in a 2.5 file, or the reverse, asks for positions that engine does not have: 126 against 120, 80 against 86.
- Overlap = (`c_cam_op_in` + `c_cam_op_ex`) / 2 - intake - |exhaust|. Rest: 3 deg on both engines. Full: 68. [assumed: geometry of two symmetrical lobes / overlap at 1 mm lift on the engine]

## Stock setpoints

Full load, warm, intake / exhaust:

| rpm, 3.0 | rpm, 2.5 and M56 | 45.0 B30, 45.1 E83 | 45.1 E46 B30, ZHP | 45.0 B, K | 45.1 B25 | M56 |
| --- | --- | --- | --- | --- | --- | --- |
| 2000 | 2000 | 85.9 / -85.8 | 85.9 / -85.8 | 80.6 / -81.6 | 85.1 / -91.0 | 85.5 / -95.5 |
| 3000 | 3000 | 87.4 / -100.4 | 90.0 / -100.4 | 85.1 / -102.3 | 86.6 / -100.8 | 91.5 / -103.8 |
| 3900 | 3800 | 105.4 / -100.4 | 109.9 / -97.4 | 102.0 / -101.1 | 99.0 / -101.9 | 103.1 / -101.1 |
| 4100 | 4200 | 100.1 / -103.4 | 100.1 / -103.4 | 97.5 / -104.9 | 97.5 / -104.9 | 94.9 / -104.9 |
| 5500 | 5600 | 117.0 / -101.9 | 118.5 / -101.9 | 117.0 / -104.9 | 117.0 / -104.9 | 117.0 / -104.9 |
| 6500 | 6500 | 126 / -101.9 | 124.9 / -102.6 | 120 / -104.9 | 120 / -104.9 | 120 / -104.9 |

[bin: 4560BO00S0LA2B, 4570LO00S01J2R, 4560BO00S0BA2O, 4570LO00S05J2R, 4570LO00S0OI2N] The A images equal B and K here, except exhaust -97.8 at 4200 rpm. [bin: 4560BO00S0AA2O]

- Pattern: large overlap to about 2500 rpm, exhaust near rest from 3000, intake back to rest at 6000 to 6500.
- The intake moves forward again near 4100 rpm (105 to 100, 110 to 100). That is where the intake manifold changes its resonance. [assumed: the position / sweep intake at 3900 and 4200 rpm with DISA open and closed] Keep the step with a stock manifold. Do not smooth it. DISA: [devices.md](devices.md).
- Warm idle: 3.0 intake 118.5, exhaust -105. 2.5 and M56 112.1 and -104.9. [bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N]
- Part load runs large overlap at 1500 to 3000 rpm: 3.0 warm down to about 90 / -85. This is internal exhaust gas recirculation. It lowers pumping loss and slows combustion.

## Differences between images

- All 4560BO B30 images share the warm part load and all full load maps. The C images have less overlap in the cold part load maps at light load. [bin: 4560BO00S0LA2B, 4560BO00S0CA2R]
- The 45.1 E83 group has the 4560BO L/N maps. The 45.1 E46 B30 and ZHP have other warm values from 3000 rpm up. [bin: 4570LO00S0LJ2B, 4570LO00S01J2R]
- ZHP and normal B30 have the same VANOS tables, although the ZHP engine has other cams. [bin: 4570LO00S01J2R, 4570LO00S03J2R] [assumed: the cams, from general knowledge / part number]
- The 45.1 B25 and M56 have their own warm maps, not those of the 45.0 B and K. [bin: 4570LO00S05J2R, 4570LO00S0OI2N, 4560BO00S0BA2O]
- The A images are a separate 2.5 calibration with more overlap at 2000 to 3000 rpm in the warm part load map. [bin: 4560BO00S0AA2O]

## Enable, rates and limits

| Item | Value | Meaning |
| --- | --- | --- |
| `c_toil_min_ivvt` | -11 C oil | lowest temperature |
| `ip_toil_max_ivvt` | 125 C at 704 rpm, 145 at 2016, 155 from 3488 | highest oil temperature |
| `c_toil_hys_ivvt` | 5 C | hysteresis |
| `c_n_max_ivvt_1`, `c_n_max_ivvt_2` | 5000, 6000 rpm | not documented |
| `c_vb_min_ivvt`, `c_vb_max_ivvt` | 10.5, 16.0 V | names only: battery voltage limits |
| `id_dly_st_ivvt` | 5 s at -25 C, 2 at 33, 2.6 at 105, 6 at 150 | name only: delay after start |
| `c_cam_sp_dif_max` | 0.73 deg | setpoint hysteresis |
| `c_lgrd_cam_sp_vo_inc` | 2.0 deg per 10 ms | rate toward more overlap |
| `c_lgrd_cam_sp_vo_dec` | 768 | rate toward less overlap: free |
| `c_lgrd_cam_sp_tra` | 0.49 deg per 10 ms | rate in the transition function |
| `c_cam_sp_as_in`, `c_cam_sp_as_ex` | 0 | additive offset on the setpoint |

[xdf450: c_toil_min_ivvt, ip_toil_max_ivvt, c_toil_hys_ivvt, c_n_max_ivvt_1, c_n_max_ivvt_2, c_vb_min_ivvt, c_vb_max_ivvt, id_dly_st_ivvt, c_cam_sp_dif_max, c_lgrd_cam_sp_*, c_cam_sp_as_in, c_cam_sp_as_ex; bin: 4560BO00S0*, 4570LO00S0*]

- **Hot oil parks the cams at low rpm first.** 135 C oil in traffic is above the limit at 1000 rpm (130) but not at 3500. On track, idle and pit exit change character when the oil is hot. The log shows both cams at rest.
- `c_cam_sp_as_in` and `c_cam_sp_as_ex` move the whole intake or exhaust setpoint for a quick test. [assumed: description "additive share" / log the cam angle with +5] Return them to 0 and write the maps.
- Parking function at shutdown (`c_cam_sp_park_in`, `c_cam_sp_park_ex`, `lc_ena_ivvt_park`) is on in the M56 images only: `lc_ena_ivvt_park` 1, intake to 112. [xdf450: lc_ena_ivvt_park; bin: 4570LO00S0OI2N, 4560BO00S0LA2B, 4570LO00S01J2R]
- Catalyst heating by the cams runs for `ip_t_ch_ivvt`, 21 to 60 s in most images, and pauses above `c_vs_max_ch_ivvt` 3 km/h. So the first minute after a cold start does not show the idle maps. [xdf450: ip_t_ch_ivvt, c_vs_max_ch_ivvt; bin: 4560BO00S0LA2B, 4570LO00S01J2R]
- `c_fac_cam_sp_pl_wout_cat` weakens the part load spread in the variant without catalyst: 0.65 to 0.85 in 4560BO and the 45.1 E83 group, displayed 0.996 (off) in the other 4570LO images. [bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S01J2R] Coding a car as "no catalyst" with `c_conf_cat` can therefore change cam timing on any MS45.0 and on an MS45.1 E83. [assumed: from the description / log cam angles before and after]

## Overlap and the other models

A setpoint change reaches further than the cams:

- **Air model**: `ip_eff_vol_slop_cam_vo`, `ip_eff_vol_slop_cam_vo_vim` by overlap and `ip_eff_vol_slop_cam_in`, `ip_eff_vol_slop_cam_in_vim` by intake angle. The throttle angle and predicted load come from there. See [load.md](load.md). [xdf450: ip_eff_vol_slop_cam_vo, ip_eff_vol_slop_cam_vo_vim, ip_eff_vol_slop_cam_in, ip_eff_vol_slop_cam_in_vim]
- **Spark**: the overlap offsets on 3.0 and M56, see [ignition.md](ignition.md#overlap-offsets).
- **Reference spark**: `ip_iga_ref_vvt__n__maf`.
- **Fuel in warm-up**: `ip_ti_vo_wup__tco__vo`. [xdf450: ip_ti_vo_wup__tco__vo]
- **Injection end**: `lc_eoi_cor_ivvt_vvl` corrects the end of injection for intake cam position. [xdf450: lc_eoi_cor_ivvt_vvl]

In steady state the air mass meter corrects the load. In transients the model rules. After a large change look at lambda on throttle steps before you touch the base fuel.

## Tuning the setpoints

1. Fix rpm at full load, spark 3 to 4 deg safe.
2. Intake in 5 deg steps, best torque. Then exhaust in 5 deg steps. Then intake again in 2 to 3 deg steps.
3. Spark for each new position: more residual gas needs more spark, less gas needs less.
4. Write the result into the full load map and into the top load columns of the part load map.
5. Air model, then fuel, then spark again.

The steps are dyno practice, not from the sources.

- Load rises, torque does not: fresh air goes straight into the exhaust. The lambda sensor reads lean, the cylinder is not.
- Turbo, exhaust pressure above boost: overlap pushes exhaust back into the cylinder. Cut it at high rpm. Below the crossing point overlap helps the turbo to spool.
- Belt-driven compressor: boost is above back pressure everywhere, overlap blows boost through. Start with little overlap at high load.
- Below 1200 rpm more overlap makes the idle rough before it helps torque.

## Other camshafts

- Longer duration: enter the new `c_cam_op_in` and `c_cam_op_ex`, or the overlap number in the air model is wrong. [xdf450: c_cam_op_in, c_cam_op_ex]
- Other lobe centre: `c_cam_ini_in` and `c_cam_ini_ex` hold the rest position. Adaptation accepts a difference of `c_cam_hys_ref_ivvt` 8.6 deg or `c_cam_hys_diag_ivvt` 7.5. [xdf450: c_cam_ini_in, c_cam_ini_ex, c_cam_hys_ref_ivvt, c_cam_hys_diag_ivvt] How the two act together is not documented.
- 3.0 head or cams on a 2.5 calibration: move `c_cam_ini_in`, `c_cam_op_in` and all intake maps together.
- With a big cam reduce idle and light load overlap to rest first: 126 or 120 and -105. Then add overlap where the engine wants it. Idle: [idle.md](idle.md#big-cams-and-light-flywheels).
- Rumble at idle on stock cams: exhaust setpoint in the warm idle map toward -85, one step at a time. The spark reserve gets smaller with every step.

## VANOS fault

- Both cams go to rest, and `ip_iga_bas__n__maf` replaces the RON maps. [wiki: Siemens MS45#Basic Timing Maps]
- That map is higher than RON98 at light load, but not a safe map for more filling, see [ignition.md](ignition.md#stock-numbers).
- Solenoid duty: `c_ivvtpwm_adc_in` 93.4 % advances and `c_ivvtpwm_rtd_in` 12.1 % retards the intake. The exhaust is mirrored: `c_ivvtpwm_adc_ex` 12.1, `c_ivvtpwm_rtd_ex` 93.4. [bin: 4560BO00S0*, 4570LO00S0*]
- Sticking detection runs with oil from 1 C up to 110 C at 700 rpm, 130 at 2000 and 135 from 3000. At 608 rpm the upper limit is 0 C, so it is off below about 610 rpm (`ip_toil_min_ivvt_diag`, `ip_toil_max_ivvt_diag`). [bin: 4560BO00S0LA2B, 4570LO00S01J2R] Codes: [dtc.md](dtc.md).

## What a log shows

- Actual intake and exhaust angle. [adx: INTAKEVANOS, EXHAUSTVANOS] The setpoint is not in the published definitions. Compare with the map by hand.
- Both at rest during a pull: oil temperature limit, fault, or a mapped rest position.
- Actual follows, but late on throttle opening: oil pressure, worn seals, thick oil. The ECU allows 2 deg per 10 ms, so 40 deg need 0.2 s at best.
- One cam stays 5 deg or more off the map in steady state: setpoint outside the range, or a mechanical fault.
- Step in torque near 85 % pedal: part load and full load maps disagree by more than stock does.

## Flaws to look for

- Full load maps changed, top load columns of the part load maps not.
- Intake cells below 86 or above 126 on a 3.0, below 80 or above 120 on a 2.5. Exhaust above -80 or below -105.
- Exhaust sign lost: a positive exhaust cell.
- 3.0 maps in a 2.5 file with `c_cam_ini_in` still 120.
- `c_cam_sp_as_in` or `c_cam_sp_as_ex` not 0 in a finished file.
- Warm maps tuned, cold maps stock, and pulls done at 70 C coolant.
- VANOS changed on a 3.0, spark judged with the old overlap offset.
