# BMW MS43: VANOS

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Angles and signs
- Setpoint maps
- Range and calibration
- Overlap and the load model
- Stock full load setpoints
- Tuning the setpoints
- Warm-up transition
- Enable conditions and rates
- Other camshafts
- Sensors and mechanical timing
- Ghost cam and other known edits
- VANOS fault
- MS42 and MS43X001
- What a log shows
- Flaws to look for

Holds for stock 430069 unless a section says otherwise. B30, B25 and B22 mean the factory E46 M54 EU4 LHD images [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD]. Every stock value below is from these three unless another image is named.

## Angles and signs

- Degrees crank. Intake numbers are positive, exhaust numbers negative [xdf43: ip_cam_sp_tco_2_in_pl__n__maf_iv, ip_cam_sp_tco_2_ex_pl__n__maf_iv]. They are the distance of the cam's lobe center from gas exchange TDC [assumed: the wiki calls the reference items lobe centerline corrections / degree wheel].
- **Smaller number without the sign = closer to TDC = more overlap.** Intake 86 is fully advanced, 126 fully retarded. Exhaust -80 is fully retarded, -105 fully advanced [wiki: Siemens MS43#Explanation].
- Home position, no oil pressure or solenoid off: intake at its largest number, exhaust at -105. That is the least overlap.

## Setpoint maps

| State | Intake | Exhaust |
| --- | --- | --- |
| Idle, cold | `ip_cam_sp_tco_1_in_is__n__maf_iv` | `ip_cam_sp_tco_1_ex_is__n__maf_iv` |
| Idle, warm | `ip_cam_sp_tco_2_in_is__n__maf_iv` | `ip_cam_sp_tco_2_ex_is__n__maf_iv` |
| Part load, cold | `ip_cam_sp_tco_1_in_pl__n__maf_iv` | `ip_cam_sp_tco_1_ex_pl__n__maf_iv` |
| Part load, warm | `ip_cam_sp_tco_2_in_pl__n__maf_iv` | `ip_cam_sp_tco_2_ex_pl__n__maf_iv` |
| Full load, cold | `ip_cam_sp_tco_1_in_fl__n` | `ip_cam_sp_tco_1_ex_fl__n` |
| Full load, warm | `ip_cam_sp_tco_2_in_fl__n` | `ip_cam_sp_tco_2_ex_fl__n` |

Caption: [wiki: Siemens MS43#VANOS Setpoint Maps]. The wiki spells the ending `maf_ivvt`. The 430069 definition cuts it to `maf_iv` [xdf43: ip_cam_sp_tco_*]. Search with the short form.

- Idle maps 6x6, part load 16x12, full load by rpm only.
- Load axis is maf_ivvt, which at high load comes from the failsafe table and not from the meter. See [load.md](load.md).
- Full load starts at its own pedal threshold `id_pvs_fl_ivvt__n`, stock B30 69.8 deg, a little later than enrichment. See [fuel.md](fuel.md).
- Stock part load and full load maps do not match at the change. B30 warm at 4500 rpm, highest load: part load intake 100.5, full load 100.1, exhaust -101.2 and -100.1. Close, but at 3000 rpm the exhaust jumps from -99.0 to -100.5 and the intake from 91.5 to 87.4. If a log shows a torque step near 70 deg pedal, compare these two.
- All eight part load and full load maps share the rpm axis `ldpm_n_5`. The four part load maps share the load axis `ldpm_maf_ivvt_2`, which ends at 600 mg/stk in the B30, 440 in the B25 and 550 in the B22 [xdf43: ldpm_n_5, ldpm_maf_ivvt_2].

## Range and calibration

| Item | B30 | B25, B22 |
| --- | --- | --- |
| `c_cam_ini_in` home, intake | 126.0 | 120.0 |
| `c_cam_adj_rng_max_in` travel | 40.1 | 40.1 |
| Usable intake setpoints | 85.9 to 126.0 | 79.9 to 120.0 |
| `c_cam_ini_ex` home, exhaust | -105.0 | -105.0 |
| `c_cam_adj_rng_max_ex` travel | 25.1 | 25.1 |
| Usable exhaust setpoints | -79.9 to -105.0 | same |
| `c_cam_op_in` duration, intake | 239.9 | 227.9 |
| `c_cam_op_ex` duration, exhaust | 227.9 | 227.9 |
| `c_cor_cam_in_ref`, `c_cor_cam_ex_ref` | -7.875, -1.5 | -1.875, -1.5 |

- The wiki calculates the range as home minus travel and uses 40 deg as the general limit [wiki: Siemens MS43#Camshaft Calibration]. For the exhaust the image says 25.
- A setpoint outside the range is not reached. The control error stays, and with it the spark correction for cam error and possibly a fault. Clip your maps to the table above.
- The B30 intake cam has 12 deg more duration and a home position 6 deg later. **A B30 map pasted into a B25 file, or the reverse, asks for positions the other engine does not have**: 80 on a B30, 126 on a B25.
- A swapped M54B30 head or cams on a B25 file needs the six calibration items above together with the maps.

## Overlap and the load model

```
overlap = (c_cam_op_in + c_cam_op_ex) / 2 - |intake| - |exhaust|
```

[assumed: the definition only says that the two duration items are used for the overlap calculation. This form gives 2.9 and 68.1 at both ends of the range in B30, B25 and B22, and the overlap axis of ip_nr_ip_maf__vo runs from 3 to 67.88 / log ACTIVEVALVEOVE against logged cam angles]

| Setpoint, B30 | Overlap | Table (`ip_nr_ip_maf__vo`) |
| --- | --- | --- |
| 126 / -105 home | 2.9 | 1 |
| 118.5 / -105 warm idle | 10.4 | about 2.2 |
| 101.2 / -100.5 at 3900 full load | 32.2 | 4.7 |
| 85.9 / -85.9 at 1600 to 2000 full load | 62.1 | 7.3 |
| 85.9 / -79.9 full overlap | 68.1 | 8 |

- The table number chooses between `ip_maf_vo_1__map__n` and `ip_maf_vo_8__map__n`, with interpolation [wiki: Siemens MS43#Injection Load].
- So **every setpoint change moves the engine to another filling table**. In steady state the MAF corrects the result. In transients fuel follows the VO tables. After a big cam change watch lambda on throttle steps, and retune the VO tables in use.
- The number also feeds `ip_ti_vo_wup__tco__vo` (warm-up) and `ip_ti_pvs_vo_fac__vo` (tip-in) [xdf43: ip_ti_vo_wup__tco__vo, ip_ti_pvs_vo_fac__vo].
- Stock overlap goes up at part load, where it acts as internal exhaust gas recirculation, and at low rpm full load, where it scavenges. It closes above 5500 rpm.

## Stock full load setpoints

Warm maps, intake / exhaust:

| rpm | B30 | B25 | B22 |
| --- | --- | --- | --- |
| about 2000 | 85.9 / -85.9 | 80.3 / -80.3 | 79.9 / -79.9 (2200) |
| 3000 | 87.4 / -100.5 | 84.0 / -102.4 | 87.0 / -103.9 |
| about 4000 | 100.9 / -100.9 (4100) | 106.1 / -102.8 | 105.0 / -100.1 |
| about 4250 | | 94.9 / -105 (4200) | 94.5 / -101.2 |
| 5000 | 108.0 / -102 (4800) | 108.0 / -105 | 105.0 / -105 |
| about 5550 | 117.0 / -102 (5500) | 117.0 / -105 (5600) | |
| 6500 | 126.0 / -102 | 120.0 / -105 | 120.0 / -105 (6480) |

- Common pattern: both cams to large overlap below 2500 rpm, exhaust goes to or near home from 2500 to 3000 (the B30 stays at -102 at the top, 3 deg short of home), intake retards to home at 6000 to 6500.
- The intake jumps 10 to 11 deg forward again near 4200 rpm in the B25 and B22 (106.1 to 94.9 and 105.0 to 94.5). It sits where the intake resonance changes, near the DISA switch [assumed: from the position / sweep intake at 4000 and 4300 rpm with DISA open and closed]. Keep the step if the manifold is stock. With another manifold find it again. Do not smooth it.
- The cold maps differ from the warm ones mainly under about 3500 rpm. They hold less overlap.
- The Z3 B30 image has other values than the E46. It is a ported calibration [repo: ms4x-net/ms43/firmware/README.MD].

## Tuning the setpoints

- Directions: advancing both cams (smaller intake number, larger exhaust number) helps low-end torque. Retarding both helps the top end [wiki: Siemens MS43#Explanation]. Overlap changes scavenging and residual gas.
- Method for full load: fix rpm, spark a few degrees safe. Sweep intake in 5 deg steps, then exhaust in 5 deg steps, then intake again in 2 to 3 deg steps. Take torque, then tune spark [assumed: step sizes are dyno practice, not from the sources]. Moving the cams changes the knock limit: more residual gas burns slower and needs more spark, less gas needs less.
- Judge by load too. If measured load rises and torque does not, fresh air goes into the exhaust. Then lambda from the sensor reads lean although the cylinder does not.
- Turbo engine with exhaust pressure above boost pressure: overlap pushes exhaust into the cylinder. Reduce it where back pressure is higher than MAP, mostly above 4000 rpm. Below that, when boost is higher than back pressure, overlap brings the turbo in earlier. Measure turbine inlet pressure and you know where the change is [assumed: gas exchange physics, the rpm is only an example / turbine inlet pressure against MAP].
- Compressor driven by the crank: boost above back pressure at all rpm. Overlap blows boost through. Start with small overlap at high load [assumed: as above / lambda and torque with overlap swept].
- With a free flowing exhaust and intake more overlap can add power around 4000 rpm [wiki: Siemens MS43#Explanation]. With the stock exhaust manifold the wiki says to leave the exhaust cam alone.
- Always write the same values into the part load map at high load, or the engine changes position at the pedal threshold.
- After the cams, repeat VO tables, fuel, spark, in that order.

## Warm-up transition

`ip_fac_cam_sp_in_is__tco__tco_st`, `ip_fac_cam_sp_ex_is__tco__tco_st`, `ip_fac_cam_sp_in_pl__tco__tco_st` and `ip_fac_cam_sp_ex_pl__tco__tco_st` blend cold (1) and warm (0) targets. x is coolant at start, y coolant now [wiki: Siemens MS43#Cold-to-Warm Transition].

- B30: all warm at 84.75 C. At 60 C it is 0.28 after a start at 60 C and 0.53 after one at -10 C. It is 1 up to 20 C after a start at or below 0 C. It also reads 0 for any temperature when the start was at 84.75 C.
- B25 part load intake 0.31 to 0.47 at 60 C, B22 0.13 to 0.50 at 70 C depending on start temperature.
- Fuel and spark use a second pair, `ip_fac_is_ivvt__tco__tco_st` and `ip_fac_pl_ivvt__tco__tco_st`. **Keep the six in agreement** when you edit them, or cold fuel meets warm cams. In the stock B30 they are nearly identical. The stock B25 differs at idle: at 60 C fuel and spark are still 1.0 cold, the cams 0.5. All six share `ldpm_tco_st_4` and `ldpm_tco_17`, and `ip_fac_t_dly__tco__tco_st` of the lambda control uses the same two axes, so moving them shifts seven tables [xdf43: ldpm_tco_st_4, ldpm_tco_17].
- One set of maps for everything: set all six to 1.0 or use `[patch43: Map Reduction]`, then tune only `tco_1` maps [wiki: Siemens MS43#Map Reduction].

## Enable conditions and rates

| Item | Value | What |
| --- | --- | --- |
| `c_toil_min_ivvt_mt`, `c_toil_min_ivvt_at` | -5.0, -9.8 C | oil temperature to start, manual and automatic |
| `ip_toil_max_ivvt__n` | 125 C at 704 rpm to 155 at 3488 | above it VANOS stops |
| `c_vb_min_ivvt`, `c_vb_max_ivvt` | 10.5, 16.0 V | supply range |
| `c_t_ast_ivvt` | 1.2 s B30, 3.0 s B25 and B22 | delay after start |
| `c_t_cam_sp_lgrd` | 40 ms B30, 50 ms B25 and B22 | setpoint ramp |
| `t_cam_sp_as_in`, `t_cam_sp_as_ex` | 0 | live offset on the targets |

Caption: [xdf43: c_toil_min_ivvt_mt, c_toil_min_ivvt_at, ip_toil_max_ivvt__n, c_vb_min_ivvt, c_vb_max_ivvt, c_t_ast_ivvt, c_t_cam_sp_lgrd, t_cam_sp_as_in, t_cam_sp_as_ex].

- The oil limit is a track matter. At 704 to 1504 rpm it is 125 to 138 C. A hot engine in the pits drops VANOS at idle and loses idle quality. That is not a fault.
- `t_cam_sp_as_in` and `t_cam_sp_as_ex` move all targets at once. Good for a sweep on the dyno with a live tuning tool, and must be 0 in the final file.
- While a cam is off its target spark is corrected by `ip_iga_cor_cam_dif_in__cam_dif` and `ip_iga_cor_cam_dif_ex__cam_dif`. See [ignition.md](ignition.md).

## Other camshafts

For cams with other duration or lobe center change [wiki: Siemens MS43#Camshaft Calibration]:

1. `c_cam_op_in`, `c_cam_op_ex`: duration, on the same lift basis as stock. The stock values, 228 and 240, look like advertised duration, so a duration at 1 mm lift gives a wrong overlap [assumed: the definition does not name the lift / cam card of the stock cam].
2. `c_cam_ini_in`, `c_cam_ini_ex`: the real home position, measured with a degree wheel.
3. `c_cor_cam_in_ref`, `c_cor_cam_ex_ref`: offset between sensor edge and lobe center.
4. `c_cam_adj_rng_max_in`, `c_cam_adj_rng_max_ex`: only if travel is limited by blocks, or the VANOS hardware is another.
5. All setpoint maps, clipped to the new range.
6. The overlap axis of `ip_nr_ip_maf__vo`, if overlap can now exceed 67.9 deg. Otherwise the last table is used for everything above.
7. The VO tables, idle air and idle spark. See [idle.md](idle.md).

Valve to piston clearance: more duration or lift at the same VANOS travel brings the intake valve nearest the piston at full advance, the exhaust valve at full retard. Measure there, not at home. If clearance is short, limit travel mechanically. A map limit does not help when a solenoid sticks.

## Sensors and mechanical timing

- Intake sensor: static Hall, knows its state at 0 rpm, used for cylinder identification and as backup for engine speed. Exhaust sensor: dynamic Hall, needs some rpm, used for cam control only [wiki: Siemens MS43#Camshaft Position Sensors]. A dead exhaust sensor does not stop the engine. A dead intake sensor can mean long cranking.
- Expected edges in home position: exhaust at crank teeth 18 and 78, intake at 42 and 102, plus the reference corrections. Accepted: exhaust 14 to 26 and 74 to 86, intake 31 to 46 and 91 to 106 [wiki: Siemens MS43#Camshaft Parameters]. One tooth is 6 deg crank.
- Home position learnt more than a few degrees off after a head job: cam timing is mechanically wrong. Correct it on the engine, not with `c_cor_cam_in_ref`.

## Ghost cam and other known edits

- Ghost cam: more overlap at idle with the four idle maps. Limits are intake 86 (B30) or 80 (others), exhaust -80. Raise `c_n_min_er`, stock 512 rpm, above idle speed, or misfire detection reacts [wiki: Siemens MS43#Lumpy Idle / Ghost Cam].
- "VANOS tweak" for the B30: a pasteable part load pair on the wiki [wiki: Siemens MS43#VANOS Tweak for little extra midrange power]. Its exhaust table asks for -106.1 in several cells, 1 deg beyond home, so clip to -105. It is written for the stock B30 axes and only for part load, so it does nothing above the full load pedal threshold.
- Catalyst preparation scales part load targets with `c_fac_cam_sp_pl_cat_var`, 0.85 in B30 and B25, 0.996 in the B22 [xdf43: c_fac_cam_sp_pl_cat_var].

## VANOS fault

- Fuel changes to `ip_tib__n__maf`, spark to `ip_igab__n__maf` and `ip_igab_is__n__maf` [wiki: Siemens MS43#Map Reduction]. The cams go home, so top-end power is nearly normal and low-end torque is gone.
- On a tuned file these three maps are the usual leftovers. Test them on the dyno: unplug one VANOS solenoid and do a part load run first.
- Weak response with normal oil pressure: seals in the VANOS unit. Slow in one direction only: solenoid. Compare setpoint and actual while switching from 2000 rpm full load to idle [assumed: workshop experience, not in the sources / swap the two solenoids].

## MS42 and MS43X001

- MS42 0110C6 has the same principle and the same names in most places [xdf42: ip_cam_sp_tco_*]. See [ms42.md](ms42.md).
- MS43X001 has one set for RON98 and one for E85 instead of cold and warm, and spells the names with the full `maf_ivvt` ending: `ip_cam_sp_ron98_in_pl__n__maf_ivvt`, `ip_cam_sp_e85_in_pl__n__maf_ivvt` [xdf43x: ip_cam_sp_ron98_in_pl__n__maf_ivvt, ip_cam_sp_e85_in_pl__n__maf_ivvt]. Overlap selects one of eight VE tables through `ip_nr_ip_ve__vo` [xdf43x: ip_nr_ip_ve__vo, ip_map_ve_1__map__n]. There a wrong table choice is a direct fuel error, because no MAF corrects it in MAP mode. See [ms43x.md](ms43x.md).

## What a log shows

| Pattern | Reading |
| --- | --- |
| Actual follows target within 1 to 2 deg, settles in under 0.5 s | healthy |
| Actual stays at 126 (120) and -105 | home. Fault, oil temperature, voltage, or the delay after start |
| Actual stops short of target in one area | target outside the range |
| Torque step at about 70 deg pedal | part and full load maps differ |
| Load dips during a pull at 4200 rpm | intake step in the full load map not matched to the manifold |
| Lambda swings on throttle steps after a cam change | VO tables not matched |
| ACTIVEVALVEOVE near 8 at idle | ghost cam, or cam sensor and calibration items wrong |

Channels: [adx43: VANOSINTAKE, VANOSEXHAUST, ACTIVEVALVEOVE, ENGINELOADIVVT, MAPCALCULATED, OILTEMP, VANOSREADY, VANOSACTIVE, VANOSPASSIVE].

## Flaws to look for

- Setpoints outside home and travel: under 86 or over 126 for a B30 intake, under 80 or over 120 for B25 and B22, exhaust outside -80 to -105.
- Only warm maps changed, transition factors stock: another engine under 85 C.
- Full load maps changed, part load high load columns not.
- B30 maps in a B25 file without the calibration items.
- New cams with stock `c_cam_op_in` and `c_cam_ini_in`.
- The four cam transition tables were edited and the two for fuel and spark were not, or the reverse. Compare with the stock file first: the B25 differs at idle from the factory.
- `t_cam_sp_as_in` or `t_cam_sp_as_ex` not 0.
- Load axis of the part load maps unchanged on a boosted engine: everything above 600 mg/stk (B25 440) runs on the last column.
