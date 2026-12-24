# BMW MS43: ignition

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Which map is active
- Stock numbers
- Corrections on top
- Fuel quality adaptation
- Optimum maps and the torque model
- Knock detection
- Knock retard
- Transient knock and anti-jerk
- Setting spark on a dyno
- Dwell and coils
- B58 coils
- Spark duration feedback
- Ignition cut
- Cylinder trim
- MS42 and MS43X001
- What a log shows
- Flaws to look for

Holds for stock 430069 unless a section says otherwise. B30, B25 and B22 mean the factory E46 M54 EU4 LHD images [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD]. Every stock value below is from these three. Angles are degrees crank, positive before TDC.

## Which map is active

| State | Map |
| --- | --- |
| Cranking | `ip_iga_st__n` |
| Idle, cold / warm | `ip_iga_tco_1_is_ivvt__n__maf` / `ip_iga_tco_2_is_ivvt__n__maf` |
| Part and full load, cold | `ip_iga_tco_1_pl_ivvt__n__maf` |
| Part and full load, warm | blend of `ip_iga_ron_98_pl_ivvt__n__maf` and `ip_iga_ron_91_pl_ivvt__n__maf` |
| VANOS fault | `ip_igab__n__maf`, idle `ip_igab_is__n__maf` |
| Overrun, fuel on / cut | `ip_iga_pu__n__tco` / `ip_iga_puc__n__tco`, with A/C `ip_iga_accin_puc__n__tco` |

Caption: [wiki: Siemens MS43#Ignition Timing Maps; xdf43: ip_iga_st__n, ip_igab__n__maf, ip_igab_is__n__maf, ip_iga_pu__n__tco, ip_iga_puc__n__tco, ip_iga_accin_puc__n__tco].

- There is no full load spark map. Full load uses the same maps, only at higher load.
- x is ignition load maf_iga, y is rpm. See [load.md](load.md) for how it differs from injection load.
- Cold to warm uses the same factors as fuel, `ip_fac_is_ivvt__tco__tco_st` and `ip_fac_pl_ivvt__tco__tco_st` [wiki: Siemens MS43#Cold-to-Warm Transition]. A B30 at 60 C coolant still has 28 to 53 % cold map, more after a colder start. A dyno pull there does not test the warm maps alone.
- Cranking spark, B30: 1.1, 3.4 and 12 deg at 80, 320 and 920 rpm.
- Axes: the two RON maps and the cold map share `ldpm_maf_iga_2` and `ldpm_n_14`. The optimum maps and the VANOS fault map share `ldpm_maf_iga_1` and `ldpm_n_4` [xdf43: ldpm_maf_iga_2, ldpm_n_14, ldpm_maf_iga_1, ldpm_n_4]. The sizes differ (20x16 against 16x12), so a RON map cannot be pasted into an optimum map. Interpolate.

## Stock numbers

Spark in deg for the B30:

| Point | RON98 | RON91 | Optimum | VANOS fault |
| --- | --- | --- | --- | --- |
| 2500 rpm, 250 mg/stk | 27.8 | 25.5 | 27.8 | 20.6 |
| 2500, 500 | 22.5 | 11.2 | 23.2 | 15.4 |
| 3500, 500 | 24.4 | 13.9 | 24.4 | 19.1 |
| 4500, 500 | 24.8 | 19.5 | 24.8 | 24.4 |
| 5500, 500 | 25.9 | 21.4 | 25.9 | 27.0 |
| 6500, 500 | 27.0 | 23.6 | 27.0 | 30.0 |
| 6500, 600 | 25.1 | 21.8 | 25.1 | 24.8 |

- RON98 minus RON91 is largest at low rpm and high load, up to 17 deg in the B30 (1500 rpm, 500 mg/stk). At 6500 it is 3 to 4 deg. So a car on poor fuel loses its low-end torque first.
- B25 at 500 mg/stk: RON98 18.4 at 2500 rpm, 22.5 at 4500, 24.8 at 6400. B22 at 380 mg/stk: 20.2, 25.9, 26.6 (6480). Same load, other bore and stroke, other spark. Do not paste between engines.
- **VANOS fault can add spark.** `ip_igab__n__maf` is 3 deg above RON98 at 6500 rpm and 500 mg/stk in the B30, and 6 deg above it at 2500 rpm in the B25 (24.8 against 18.4). The likely reason is that the parked cams leave the cylinder with other filling and residual gas [assumed: the maps give no reason / log a run with VANOS off]. On a boosted or high compression engine this map must come down with the others, or a VANOS fault turns into knock.
- The cells at low rpm and high load are negative (B30 RON98: -9.8 at 320 rpm and 700 mg/stk). They are right. Do not smooth them away.

## Corrections on top

| Item | What | B30 |
| --- | --- | --- |
| `ip_iga_maf_n__n__maf` x `ip_fac_tia_tco__tco__tia` | heat retard | up to -7.1 deg; weight 0 to 50 C intake at 84 C coolant, 0.40 at 60 C, 0.59 at 60 C and 97 C coolant |
| knock retard per cylinder | see below | to -12 deg |
| `ip_iga_ch__n__maf`, `ip_iga_ch_is__n` | catalyst heating retard | after cold start |
| `ip_iga_aj_ron_98__n__maf`, `ip_iga_aj_ron_91__n__maf` | anti-jerk | on fast pedal change |
| `ip_iga_cor_cam_dif_in__cam_dif`, `ip_iga_cor_cam_dif_ex__cam_dif` | adds spark while a cam is off target | up to 6 and 1.9 deg |
| torque interventions | ASC/DSC, gearbox, limiters, idle reserve | see [torque-throttle.md](torque-throttle.md) |

Caption: [xdf43: ip_iga_maf_n__n__maf, ip_fac_tia_tco__tco__tia, ip_iga_ch__n__maf, ip_iga_ch_is__n, ip_iga_aj_ron_98__n__maf, ip_iga_cor_cam_dif_in__cam_dif, ip_iga_cor_cam_dif_ex__cam_dif].

- Heat retard starts at different points. B25 and B22 already give 5 to 7 % weight at 40 C intake and 80 C coolant. On a boosted car behind a small intercooler this correction is the first line of protection. Extend it to the loads you run: the B30 axis ends at 501 mg/stk.
- The stock intake air sensor sits before a retrofitted compressor on many builds. Then this correction sees ambient air. Move the sensor.
- Cam error spark: a slow VANOS adds up to 6 deg during the transition. That is meant for a normal engine. If knock appears only in the second after a big VANOS step, look here.

## Fuel quality adaptation

The ECU learns a factor between the two RON maps from lasting knock retard [wiki: Siemens MS43#Fuel Octane Adaptation]. 0 is RON98, 1 is RON91 [assumed: the item names, and ip_fac_ron_ad_max is described as the value before switching fully to RON91 / log the factor against spark]. Log it as `[adx43: RONADFACTOR]`, which shows 0 to 100 %.

| Item | B30 | B25 | B22 |
| --- | --- | --- | --- |
| `ip_fac_ron_inc__n` step toward RON91 at 992 rpm | 0.00105 | 0.0040 | 0.0040 |
| `ip_fac_ron_dec__n` step back at 992 rpm | 0.00038 | 0.0020 | 0.0020 |
| `c_cycnr_ad_rtd_knk` cycles, retard | 10 | 10 | 10 |
| `c_cycnr_ad_adc_knk` cycles, advance | 20 | 15 | 30 |
| `c_iga_max_ad` / `c_iga_min_ad` | -3 / -1.5 deg | same | same |
| `c_iga_mv_knk_ron` mean retard for "low RON" state | -6 deg | -5.25 | -5.25 |

Caption: descriptions [xdf43: c_cycnr_ad_rtd_knk, c_cycnr_ad_adc_knk, c_iga_max_ad, c_iga_min_ad, c_iga_mv_knk_ron].

- It moves faster to RON91 than back, about 2 to 3 times in the B30. After one tank of bad fuel or one hot session the car is slow until many clean cycles have passed. **Read RONADFACTOR before the first pull and clear adaptations if it is not 0**, or you tune the wrong map.
- It learns only above a load limit by rpm, `id_maf_min_knk_ad_2__n`. B30: 310 mg/stk at 1216 rpm, 294 at 4000, 599 at 4512, then 1198. A stock B30 never gets there, so **above about 4500 rpm no learning happens**. B25 and B22 stop at 4000 rpm (1002 and 501). There the RON factor does not help, and knock is handled by the retard per cylinder. A second threshold, `id_maf_min_knk_ad__n`, is for "knock adaptation" without RON in its name. It is 250 to 349 mg/stk in the B30 at all rpm, so some learned retard may act at high rpm too [xdf43: id_maf_min_knk_ad__n, c_iga_inc_ad] [assumed: storage and size are not documented / compare IGNITION1 to IGNITION6 with the map on the first pull after a stop].
- On a boosted engine the load does pass 1198 or 501. Set the table on purpose, not by accident.
- `ip_fac_toil_facron__toil__facron` relates the factor to oil temperature. B30 output is 0 at 60 C, 0.34 to 0.39 at 91 C, about 1 at 120 C. The B22 has about 1 everywhere. The best reading is a weight on the learned factor: with cooler oil the B30 stays near RON98 [assumed: the item has no description, and only this reading makes sense of all three images / log oil temperature, RONADFACTOR and spark]. If so, a B30 with bad fuel gets slower as the oil gets hot.
- Knock retard on a stock engine with RON99 is common. The factory RON98 map is near the limit [wiki: Siemens MS43#Fuel Octane Adaptation].

Practical setups:

- One race fuel, tuned on the dyno: make RON91 a real fallback, 4 to 8 deg under RON98 at high load [assumed: stock distance is 3 to 17 deg / knock test on RON91]. Keep the learning. It is free protection.
- Tuning session: copy RON98 into RON91, so the factor cannot move spark. Restore RON91 at the end.
- Never leave them equal in a delivered file. The learned protection then does nothing.

## Optimum maps and the torque model

`ip_iga_optm_tco_1__n__maf` (cold) and `ip_iga_optm_tco_2__n__maf` (warm) are not spark targets. They hold the angle for best torque. The torque model, torque reduction and exhaust temperature calculations use the distance from it [wiki: Siemens MS43#Optimal Ignition].

- `ip_fac_iga_tqr__iga_dif` turns the distance into efficiency: 1.0 at 0, 0.954 at -12 deg, 0.707 at -24, 0.12 at -42. `ip_iga_dif_tqr__tqd_fac` is the same curve the other way [xdf43: ip_fac_iga_tqr__iga_dif, ip_iga_dif_tqr__tqd_fac].
- The wiki says spark above these maps is gradually pulled back [wiki: Siemens MS43#Optimal Ignition]. The stock data does not support a hard cap. Compared on interpolated axes, RON98 is above the warm optimum by one map step (0.375 deg) or more in many of the 320 cells: 15 in the B30 (at most 1.5 deg), 120 in the B25 (at most 4.9 deg, at 2500 rpm and 500 mg/stk) and 51 in the B22 (at most 3 deg). Treat it as an effect to check in a log, not as a rule.
- When dyno torque still rises above the stock optimum, raise the optimum map too, with its monitor copies `ip_iga_ref_mon` and `ip_iga_ref_mon2`. Then the torque model is right again.
- When you retard spark for boost, do not lower the optimum below real best torque. The distance is information: it feeds catalyst protection enrichment, see [fuel.md](fuel.md). At high boost real best torque is above what the fuel allows. The optimum map stays above the spark map there. The wiki also allows setting it equal to RON98 [wiki: Siemens MS43#Optimal Ignition]. Then the distance reads 0, that enrichment stays in its first table, and torque reductions are calculated from too low a base. With a CAN gearbox keep it at real best torque, see [can.md](can.md).
- Monitoring has its own copies: `ip_iga_ref_mon`, `ip_iga_ref_mon2`, `ip_eff_iga_mon`, `ip_eff_iga_mon2` [xdf43: ip_iga_ref_mon*, ip_eff_iga_mon*]. A large change in the main maps with stock copies can trip torque monitoring. See [torque-throttle.md](torque-throttle.md).
- `ip_iga_max_turb__n__maf` looks like a boost limit map. In stock all cells and both axes are zero. Do not count on it [xdf43: ip_iga_max_turb__n__maf].

## Knock detection

Per cylinder and combustion [wiki: Siemens MS43#Knock Detection]:

1. Sample the sensor in the window from `id_knkwb_0__n__maf` to `id_knkwe_0__n__maf` and take the highest value.
2. Average it into a noise level per cylinder, limited between `c_nl_min` 0.1 and `c_nl_max` 1.8 V.
3. Light knock: signal above noise x `ip_fac_knk_0__n__maf`. B30 factors run from 1.41 at 480 rpm to 2.31 at 3008 rpm.
4. Heavy knock: above the light threshold x `id_fac_knks_thd__tia`, 1.98 up to 60 C intake, 1.5 at 70 C. B22 falls from 40 C and is 1.0 at 70 C, where every event counts as heavy.

- A smaller factor is more sensitive [wiki: Siemens MS43#Knock Detection].
- `id_add_knk__n` adds 0.16 to 0.08 below 3000 rpm and nothing above.
- The six table sets are numbered in firing order: 0 to 5 are cylinders 1, 5, 3, 6, 2, 4. The definition's text for `ip_fac_knk_2__n__maf` says cylinder 2. That does not fit the order in `t_iga_as_2` and is cylinder 3 [xdf43: ip_fac_knk_2__n__maf, t_iga_as_*].
- Active above `ip_maf_min_knk__n__tco`: B30 at 90 C 218 mg/stk at 992 rpm, 153 at 4000, 196 at 6016. Cold engine 60 C 207 to 300.
- Load axes end at 539 mg/stk in the B30, 441 in the B25, 398 in the B22. Boost runs on the last column. Noise rises with load, so extend `ldpm_maf_5` and refill. It is the shared axis of windows and factors.

Setting it up for a changed engine: run it where it surely does not knock (3 to 4 deg less, best fuel) through all rpm. Any light events there are noise: solid lifters, forged pistons, solid engine mounts. Raise the factor in those cells only by what it takes. Then compare with a trace from knock headphones or a scope. Raising all factors to silence a log removes the protection.

`[patch43: MIL Knock Indicator]` lights the MIL on light or heavy knock [patch43: MIL Knock Indicator]. Useful on track without a laptop. Single mass flywheels can cause light events at low rpm [wiki: TunerPro MS43 Community Patchlist#MIL Knock Indicator].

## Knock retard

| Item | B30 | B25 | B22 |
| --- | --- | --- | --- |
| light, `id_iga_dec_knk_1__n` | 3.4 at 992 rpm, else 3.0 deg | 3.8 to 3.0 | 2.3 to 3.0 |
| heavy, `id_iga_dec_knk_2__n` | 4.5 | 4.5, 4.9 at 4000 | 4.1 to 4.9 |
| recovery, `id_iga_inc_knk__n` per segment | 0.12 at 480 rpm, 0.038 at 4000, 0.009 at 6016 | same | 0.10, 0.034, 0.009 |
| largest retard, `c_iga_knk_ad_max` | -12 | -12 | -12 |
| in low RON state, `c_iga_knk_ad_max_ron` | -15 | -15 | -15 |
| spread between cylinders, `c_iga_knk_dif_max_min` | 4.9 | 4.9 | 4.5 |

- Recovery of 3 deg, if a segment is one ignition event (three per revolution) [assumed: "seg" is 120 deg elsewhere in the definitions / time the recovery in a log]: 0.025 deg per segment at 5500 rpm is 120 segments or 0.44 s. 0.009 at 6016 rpm is 340 segments or 1.1 s. So one knock event close to 6000 rpm costs power for the rest of the gear, one at 4000 rpm (0.4 s) does not.
- A log with -3 deg steps that heal slowly is one event each. Steps on top of each other are real, repeating knock.
- The standard 430069 log definition has spark for each cylinder and two "knock voltages", but no knock retard per cylinder [adx43: KNOCK1VOLT, KNOCK2VOLT, IGNITION1]. The voltages are the averaged noise levels nl_2 and nl_5, so cylinder 3 and cylinder 4 only [assumed: same index order as the per-cylinder items]. They are not the sensor signal, and knock in the other four cylinders does not show there. Compare `[adx43: IGNITION1]` to `[adx43: IGNITION6]`: they are equal without knock control or trim. The difference is the retard. MS43X001 logs it directly [adx43x: IGAKNK*].

## Transient knock and anti-jerk

- `ip_iga_tra_knk__n__maf` retards at load steps, B30 -7.9 to -24.8 deg, times `ip_fac_iga_tra__tia__fac_ron` (more with hot air and with poor fuel) and `ip_fac_iga_tra_gear__gear__vs` (0.24 to 0.55 in the B30).
- Example: 24.8 x 0.52 x 0.27 = 3.5 deg at 60 C intake, RON98, third gear at 60 km/h.
- For knock at the moment boost comes in, raise this table or its factors before you take spark out of the steady map.
- Anti-jerk works above `c_tco_min_aj`: B30 6 C, B25 30, B22 9.75. At about 142.5 it never runs. On boosted engines it has been reported to add to transient knock. The wiki prefers adjusting the transient knock tables over switching it off alone [wiki: Siemens MS43#Anti-Jerk].

## Setting spark on a dyno

1. Coolant over 85 C, oil over 90. RONADFACTOR 0, or RON91 = RON98 for the session.
2. Log `[adx43: ENGINELOADIGA]`, IGNITION1 to 6, intake and coolant temperature, RONADFACTOR. **Compare spark with the map at ENGINELOADIGA, not at LOADMG/STK.** In transients and at the VO ceiling they are different loads.
3. Commanded minus map = corrections. In a clean pull it is 0, or the heat retard you can calculate. Find the reason for anything else before you change the map.
4. Steady state sweeps in 1.5 to 2 deg steps. The map step is 0.375 deg. Stop when torque gains less than about 0.5 % per degree or knock starts, whichever is first. Then take off 1.5 to 2 deg of margin where knock was the limit [assumed: step, stop and margin are dyno practice, not from the sources / repeat the pull with hot intake air].
5. Write the result to RON98, to RON91 minus margin, and to the optimum map where torque was the limit, then to `ip_iga_ref_mon` and `ip_iga_ref_mon2`.
6. Cold map and `ip_igab__n__maf`: **lower cells that are above the result, never raise the rest to it.** At 500 mg/stk the stock B30 has both 2 to 7 deg below RON98 from 1500 to 3500 rpm, and up to 4 deg above it at the top (cold map from 4000 rpm, `ip_igab__n__maf` from 5250). A plain copy of RON98 would add that spark at low rpm in a cold engine or a VANOS fault [bin: MS43_MS430069_E46_M54B30_EU4_LHD].

## Dwell and coils

| Volts | 8 | 10 | 12 | 14 | 16 |
| --- | --- | --- | --- | --- | --- |
| Bolt-on coils, `ip_td_300__vb` | 8.90 | 5.00 | 3.75 | 2.98 | 2.50 ms |
| Pencil coils, `ip_td_pc__vb` | 5.82 | 3.87 | 2.92 | 2.36 | 1.97 |
| Multispark, `ip_td_ign_mpl_300__vb` | 3.20 | 1.90 | 1.25 | 0.85 | 0.75 |
| Multispark, `ip_td_ign_mpl_pc__vb` | 2.40 | 1.36 | 0.96 | 0.73 | 0.58 |

Caption: the same in B30, B25 and B22. Multispark runs up to `c_n_max_ign_mpl`, 1312 rpm.

- Which set is used: hardware index 04 and later checks X60002 pin 12. Connected to terminal 87 means pencil coils, open means bolt-on. The result is stored in the EEPROM. Clear the learned variants to repeat it [wiki: Siemens MS43#Ignition Coil Detection].
- Pencil coils on an index 03 ECU, or without that wire: copy the `_pc` tables into the `_300` tables, dwell and multispark [wiki: Siemens MS43#Ignition Coil Detection]. Otherwise the coils get 26 % too much dwell at 14 V and overheat [assumed: from the two stock tables / current clamp].
- All tables share `ldpm_vb_1` with injector dead time. Do not move that axis.
- Misfire under boost: gap and dwell at the voltage actually present. The table already gives more dwell at lower voltage. Raise dwell only with a current clamp on the coil: the current must not flatten.
- Dwell limit by rpm: 120 degrees between events at 6500 rpm is 3.08 ms, but each cylinder has its own coil and driver, so a coil has 18.5 ms. Dwell of 3 ms is no problem at any rpm.

## B58 coils

For BMW 12138643360 [wiki: B58 Ignition Coil Conversion#ECU Modification]:

| Volts | 0 | 6 | 8 | 10 | 12 | 14 | 16 | 25 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Dwell, ms | 12.901 | 9.899 | 5.952 | 4.448 | 3.648 | 3.152 | 2.651 | 2.501 |
| Multispark, ms | 3.872 | 2.971 | 2.139 | 1.691 | 1.221 | 0.901 | 0.795 | 0 |

- Write them into the set the ECU has selected, `_300` or `_pc`. If in doubt, both.
- At 14 V this is 0.8 ms more than the pencil table and 0.17 more than the bolt-on table. B58 coils on the pencil table are undercharged by a quarter: they spark, but misfire under load.
- Coil pins: 1 = +12 V, 2 = ground, 3 = trigger [wiki: B58 Ignition Coil Conversion#Wiring Modification]. The conversion is worth it mainly for cars with the bolt-on coils. Pencil coil cars can take the current Eldor type 12138657273 without a change [wiki: B58 Ignition Coil Conversion].

## Spark duration feedback

- The ECU measures burn time on X60005 pin 6 through a 240 ohm shunt in the coil loom. Other coils or a custom loom can set false spark faults [wiki: Siemens MS43#Ignition Current Feedback].
- `id_t_igcfb_min_300__n__maf` and `id_t_igcfb_min_pc__n__maf` are the shortest accepted burn times. The check runs above `c_tco_min_igcfb` 75.75 C and up to `c_n_max_igcfb_diag` 4512 rpm. `c_cur_igc_max_diag` 121 mA checks the resistor.
- High cylinder pressure shortens burn time, so boost alone can trigger it. Lower the minimum table in the high load columns, but only after the plugs and gap are proven good.
- Some early M52TU heads have tight coil bores: a pencil coil touches the head and shorts the shunt. Kapton tape or clearance cures it [wiki: Siemens MS43#Ignition Current Feedback].

## Ignition cut

- Stock limiters cut fuel. `[patch43: Ignition Cut Limiter]` makes the hard limiter set dwell to zero, switched by `[patch43: c_conf_n_max_max_td]`.
- The hard limiter must sit below the soft one [wiki: TunerPro MS43 Community Patchlist#Ignition Cut Limiter], or the soft limiter cuts fuel first and the patch never acts. Hysteresis small: `c_n_max_hys` and `c_n_max_hys_max` 32. Stock is 32 and 320 in the B30, 0 and 320 in the B25, 0 and 800 in the B22 [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD]. For a hard fuel cut the wiki gives 0 and 32 [wiki: Siemens MS43#Engine Speed Limiter].
- With ignition cut the injectors keep spraying. The charge burns in the exhaust: turbine and catalyst temperature rise with every second on the limiter. More in [limits.md](limits.md).

## Cylinder trim

`t_iga_as_0` to `t_iga_as_5` offset spark per cylinder in firing order: 1, 5, 3, 6, 2, 4 [xdf43: t_iga_as_*]. Use them when plugs, EGT or the knock pattern show one weak cylinder. The definition calls them retard offsets. Check the sign with a timing light before you rely on them.

## MS42 and MS43X001

- MS42: same map idea, one dwell set `ip_td__vb` with `ip_td_ign_mpl__vb`, and one burn time table `id_t_igcfb_min__n__maf` [xdf42: ip_td__vb, ip_td_ign_mpl__vb, id_t_igcfb_min__n__maf]. See [ms42.md](ms42.md).
- MS43X001: no cold maps and no VANOS fault maps. RON91, RON98 and E85 maps instead, `ip_iga_ron91_pl__n__maf`, `ip_iga_ron98_pl__n__maf`, `ip_iga_e85_pl__n__maf`, and optimum maps for RON98 and E85 [xdf43x: ip_iga_ron91_pl__n__maf, ip_iga_ron98_pl__n__maf, ip_iga_e85_pl__n__maf, ip_iga_optm_ron98__n__maf, ip_iga_optm_e85__n__maf]. See [ms43x.md](ms43x.md).

## What a log shows

| Pattern | Reading |
| --- | --- |
| Spark between the two RON maps, all cylinders equal | learned factor above 0 |
| One cylinder 3 deg lower, slow recovery | single light knock event |
| All cylinders drop together, no knock voltage change | torque intervention, limiter or heat retard |
| Spark fine at 85 C coolant, 3 to 5 deg lower after ten laps | heat retard, then the learned factor |
| Spark above both RON maps | VANOS fault map, cam error correction, or a cold blend |
| Knock voltage flat near 0 on one channel | sensor, bolt torque or wiring. Channel 1 is the noise of cylinder 3, channel 2 of cylinder 4, so cylinders 1 to 3 or 4 to 6 are without protection [assumed: one sensor per three cylinders / wiring diagram] |

## Flaws to look for

- RON98 raised, RON91 stock or copied equal in a delivered file.
- `ip_igab__n__maf` and the cold map stock on a boosted engine, or overwritten with a copy of RON98.
- Spark maps extended to 1000 mg/stk with a stretched copy of the 700 column.
- Knock factors raised everywhere, or `ip_maf_min_knk__n__tco` set out of reach.
- Knock load axis still ending at 398 to 539 mg/stk on a boosted engine.
- Coil tables changed in the set the ECU does not use.
- `t_iga_as_0` to `t_iga_as_5` not zero without a note why.
- Ignition cut active with the soft limiter below the hard one.
