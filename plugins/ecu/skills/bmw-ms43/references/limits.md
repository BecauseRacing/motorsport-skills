# BMW MS43: limits and protections

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and scope
- Engine speed limiter
- Raising the rev limit
- Limiter without a speed signal
- Ignition cut
- Vehicle speed limiter
- Overrun fuel cut
- Catalyst protection and catalyst heating
- Misfire detection
- Knock control
- MS42 differences
- What a log shows
- Flaws to look for

Fan, thermostat, DISA, exhaust flap, secondary air, fuel pump relay, A/C cut: [limits-devices.md](limits-devices.md).
Torque limits and limp home: [torque-throttle.md](torque-throttle.md). Fault codes: [dtc.md](dtc.md).

## Units and scope

Stock 430069 unless a section says otherwise. "All images" means the 13 factory 430069 calibrations
(E46 and E53). B30, B25, B22 are the M54 engines. The E39, Z3 and M52TUB28 images are ports made by
the MS4X team, not factory data [repo: ms4x-net/ms43/firmware/README.MD].

- A constant in 32 rpm steps ends at 8160 rpm. That value is used as "never".
- A config switch at 0 turns off function and diagnosis. A fault counter step (`c_abc_inc_*`) at 0 hides
  only the code, the function goes on [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes].

## Engine speed limiter

Two limiters by gear, one pair per gearbox [wiki: Siemens MS43#Engine Speed Limiter]:

- Soft: cuts single injectors in a pattern.
- Hard: cuts all cylinders at once.

rpm for gear 0 to 5 [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]:

| Item | B30 | B25 | B22 |
| --- | --- | --- | --- |
| `id_n_max_mt__gear` soft, manual and SMG | 6464, 6528 x3, 6560, 6592 | 6496 x4, 6656 x2 | 6496 x5, 6624 |
| `id_n_max_max_mt__gear` hard, manual and SMG | 6592, 6624 x3, 6656, 6688 | 6592 x4, 6688 x2 | 6592 x5, 6656 |
| `id_n_max_at__gear` soft, automatic | 6464, 6528 x3, 6592, 6624 | 6496 x3, 6560 x3 | 6496 x4, 6560 x2 |
| `id_n_max_max_at__gear` hard, automatic | 6592, 6624 x3, 6688, 6720 | 6592 x3, 6624 x3 | 6592 x4, 6624 x2 |

- The table has no 6th gear row. The axis `ldpm_gear_3` ends at 5. A 6-speed uses the last row
  [assumed: axis clamps / log the limiter in 6th].
- `id_n_max_cycnr__vs`: engine cycles per extra cylinder cut in the soft limiter, by road speed
  [xdf43: id_n_max_cycnr__vs]. B30 13 at 38 km/h to 26 from 196. B25 and B22 hold 1 at low speed, so the cut
  builds at once [bin: MS43_MS430069_E46_*M54*]. Lower = harder.
- `c_n_max_hys`: drop before injection comes back: B30 32 rpm, B25 and B22 0. `c_n_max_hys_max`: drop before
  all injectors are back: 320 rpm, B22 800 [xdf43: c_n_max_hys, c_n_max_hys_max; bin: MS43_MS430069_E46_*M54*].
- Hard, fast limiter: `c_n_max_hys` 0 and `c_n_max_hys_max` 32 [wiki: Siemens MS43#Engine Speed Limiter].
  B25 and B22 already have the first one at 0.
- `id_n_max_vs_max_mt__gear` and `id_n_max_vs_max_at__gear`: the wiki says the soft limiter is off above this
  rpm [wiki: Siemens MS43#Engine Speed Limiter]. The definition says it is the rpm limit used while the vehicle
  speed limiter works [xdf43: id_n_max_vs_max_mt__gear]. The name fits the definition. B30 6640-6720 manual, B22
  mostly 8000. Stock is below the soft limiter in some gears: B25 manual 4 and 5 (6500 against 6656), B30 automatic 5
  (6520 against 6624) [bin: MS43_MS430069_E46_*M54*]. At or above the hard limiter both readings are harmless.
- Reverse with an automatic: `c_n_max_dri_rvl` 4992. SMG fault: `c_n_max_amt_gp` 4000. Offset in an SMG
  shift: `c_n_max_amt_add` 224 [xdf43: c_n_max_dri_rvl, c_n_max_amt_gp, c_n_max_amt_add; bin: MS43_MS430069_E46_*M54*].

## Raising the rev limit

1. Write soft and hard for the gearbox in the car, better for both gearboxes. Stock gaps run from 32 to 128 rpm.
   Keep hard 64-128 rpm above soft [assumed: room for overshoot / log rpm at the limiter].
2. `id_n_max_vs_max_mt__gear`, `id_n_max_vs_max_at__gear`: at or above the hard value. Do not skip it: some stock cells
   are lower than the stock limiter.
3. `ip_n_max_diag__pvs_av` and `ip_n_max_mtc_cur_off__pvs_av` hold 6496 rpm above 10 °PVS
   [bin: MS43_MS430069_E46_*M54*]. They are the caps in a throttle fault state, see [torque-throttle.md](torque-throttle.md).
4. Tables end near 6500 rpm. Above the last breakpoint the last row is held. Move or extend rpm axes of
   fuel, ignition, VANOS and full load tables before you use the new range. A shared `ldpm_*` axis moves
   every table on it.
5. `c_n_max_er` = 6432: misfire detection ends there [xdf43: c_n_max_er]. Leave it unless you need misfire data.
6. `c_n_lim_min` = 7200 is the threshold for the stored overrev event [xdf43: c_n_lim_min]. It limits nothing.
7. Check injector duty and dwell at the new rpm: [injectors.md](injectors.md), [ignition.md](ignition.md).

## Limiter without a speed signal

`c_n_max_vs_diag` limits rpm when neither the ABS unit nor ASC/DSC gives a valid vehicle speed
[wiki: Siemens MS43#Engine Speed Limiter]. It applies to a swap or a dyno where the wheel sensor is missing.

| Images | rpm |
| --- | --- |
| MS43 M54B30 and M54B25 | 5248 |
| MS43 M54B22 | 6560 |
| MS42 M52TUB28 | 5248 |
| MS42 M52TUB20, TUB24, TUB25 | 6560 |

[bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*, MS42_0110C6_*]

- Symptom: a clean cut near 5250 rpm in every gear with vehicle speed at 0 in the log.
- Raise it to the hard limiter or supply speed. Without speed the gear is unknown too, so limiter by gear,
  idle entry and overrun tables run on wrong inputs [assumed: gear is derived from speed on a manual / log GEAR].
- Old differential sensor (E30, E34, E36): `c_vs_fac` about 1096-1100 pulses per km
  [wiki: Siemens MS43#Differential Vehicle Speed Sensor Mod For E30/E34]. With the patch
  `[patch43: E3x Vehicle Speed Sensor Accuracy Improvement]` the sources disagree: the patch text says about 1096, the wiki
  about 4384 [wiki: TunerPro MS43 Community Patchlist#E3x Differential Vehicle Speed Sensor Accuracy Improvement]. Set
  4384 and check against GPS, a wrong choice reads 4 times off. Reasoning: [engine-swaps.md](engine-swaps.md).
- Stock `c_vs_fac`: E46 B30 6248, B25 6274, B22 6270, E53 5325 [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].
  A smaller number reads faster. Correct it for tyre and final drive changes. Wiring: [can.md](can.md).

## Ignition cut

Stock software cuts fuel only.

| Software | Switch | How it works |
| --- | --- | --- |
| MS43X001 | `c_conf_n_max` 0 fuel, 1 ignition | uses `id_n_max_mt__gear` or `id_n_max_at__gear` and `c_n_max_hys_max`; goes back to fuel cut on a throttle safety fault [wiki: MS43X Custom Firmware#Engine Speed Limiter] |
| Patchlist 430069 | `[patch43: Ignition Cut Limiter]`, then `c_conf_n_max_max_td` = 1 | zero dwell while the **hard** limiter is active [wiki: TunerPro MS43 Community Patchlist#Ignition Cut Limiter] |
| Patchlist MS42 | `[patch42: Ignition Cut Limiter]` | cuts at the soft table minus an offset, see [ms42.md](ms42.md) |

- Patchlist on MS43: put the hard limiter below the soft one and both hysteresis items at 32 rpm, else the
  fuel cut comes first [wiki: TunerPro MS43 Community Patchlist#Ignition Cut Limiter].
- Fuel keeps flowing in an ignition cut and burns in the manifold, turbine or catalyst.
- Launch control, no lift shift and anti lag: [ms43x-features.md](ms43x-features.md), [patchlist.md](patchlist.md).

## Vehicle speed limiter

First stage cuts cylinders. Second stage, `c_vs_max_add` km/h higher, switches the fuel pump off
[wiki: Siemens MS43#Vehicle Speed Limiter].

| Item | B30 EU | B25 EU | B22 | US and both E53 |
| --- | --- | --- | --- | --- |
| `c_vs_max_mt_1` | 250 | 255 | 240 | 206 |
| `c_vs_max_at_1` | 245 | 238, Compact 255 | 240 | 206 |
| `c_vs_max_toil_max`, oil above `c_toil_max` | 245 | 238, Compact 255 | 255 | 206 |

Same in all: `c_vs_max_add` 5, `c_vs_max_hys` 3, `c_vs_max_amt` 80 km/h with an SMG fault, `c_n_min_vs_max` 800 rpm.
`c_toil_max` is 155 °C on B30 and US cars, 142.3 °C on the others [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

- Off: `c_n_min_vs_max` = 8160 [wiki: Siemens MS43#Vehicle Speed Limiter]. One item, both stages.
- Raise only: `c_vs_max_mt_1` and `c_vs_max_at_1` end at 255, `c_vs_max_add` at 31.9, so 287 km/h is the
  highest pump cut [wiki: Siemens MS43#Vehicle Speed Limiter]. The first stage still acts at 255.
- The second stage takes fuel pressure away at full load, so the engine goes lean there. For top speed
  runs switch the limiter off instead of running into it [assumed: the pump stops while injection goes on / lambda at the cut].

## Overrun fuel cut

Entry rpm, delays and pops: [fuel.md](fuel.md), section "Overrun fuel cut". Here the rest.

- Cut allowed only above `c_tco_dly_puc_min` 39.75 °C, all images [xdf43: c_tco_dly_puc_min; bin: MS43_MS430069_E46_*M54*].
- Off: every cell of `ip_n_min_puc__tco` and `ip_n_min_accin_puc__tco` above the limiter. The A/C table is used
  with the compressor on [wiki: Siemens MS43#Exhaust Pop Modifications]. Change one only and the cut depends on A/C.
- Hysteresis `id_n_hys_min_puc__vs__gear`, with drive engaged `id_n_hys_min_puc_dri__vs__gear`: B30 96-256 rpm by speed and gear,
  B25 and B22 448. Whether it is added at entry or taken off at return is not sourced.
  `c_conf_n_hys_puc` 0 conservative, 1 responsive: B30 1, B25 and B22 0
  [xdf43: id_n_hys_min_puc__vs__gear, c_conf_n_hys_puc; bin: MS43_MS430069_E46_*M54*].
- Ignition: `ip_iga_pu__n__tco` before the cut, `ip_iga_puc__n__tco` in it, `ip_iga_accin_puc__n__tco` with A/C.
- Depends on it: engine braking, oxygen purge of the catalyst, the misfire counter (below) and the
  post-cat sensor checks.

## Catalyst protection and catalyst heating

Protection (COP) enriches when load passes a threshold set by rpm and ignition retard. Tables, B30 values and
effect on a pull: [fuel.md](fuel.md), section "Catalyst protection enrichment".

- Off: **four tables**. The wiki names two: all cells of `ip_maf_min_cop__n__iga_dif` and `ip_maf_min_cop_ron__n__iga_dif`
  (poor fuel) to 1389 mg/stk, on MS43X001 2778 [wiki: Siemens MS43#Catalyst Overheating Prevention; xdf43x: ip_maf_min_cop*].
- A modelled temperature is a second input, which the wiki recipe leaves out. It has the same pair: `ip_temp_sub_cat_min_cop__iga_dif`,
  B30 839 °C with no retard to 803 at 15 °, and `ip_temp_sub_cat_min_cop_ron__iga`, 839 to 787 at 25 °
  [xdf43: ip_temp_sub_cat_min_cop__iga_dif, ip_temp_sub_cat_min_cop_ron__iga; bin: MS43_MS430069_E46_M54B30_EU4_LHD]. Set all cells of both to
  987 °C, the top of the cell, as well [assumed: whether they can trigger alone is not sourced / wideband on a long pull with only the two load tables raised].
  `c_temp_max_sub_cat` is 903. The model does not know a turbo or a different manifold [assumed: it uses load and ignition tables only].
- At 6016 rpm the B30 threshold is 229 mg/stk with no retard and 125 at 9 °
  [bin: MS43_MS430069_E46_M54B30_EU4_LHD]. Every full pull crosses it. With COP off that fuel is gone: put what
  you need in the full load table on purpose.

Heating retards ignition and changes fuel after a cold start. All items in this table at 0 turn it off
[wiki: Siemens MS43#CAT Heating].

| Stage | Items |
| --- | --- |
| 1 fuel | `ip_t_ch_ti__tco_st__km_ctr`, with catalyst preparation (`c_conf_cat` 0 or 1) `id_t_ch_ti_cat_var__tco_st` |
| 1 ignition | `ip_t_iga_ch__tco_st__km_ctr`, with catalyst preparation `id_t_iga_ch_cat_var__tco_st` |
| 2 | `ip_t_ch_2__tco_st__km_ctr` |
| 3 | `c_vs_max_ch_3` (B30 3 km/h, others 2), `c_n_max_ch_3` (3200 rpm) |

Stage 2 also raises idle speed, see [idle.md](idle.md). Turn heating off before judging cold-start
ignition or fuel.

## Misfire detection

Uses crank speed. On detection it can stop injection on the cylinder.

| Item | Stock, all images | Meaning |
| --- | --- | --- |
| `c_n_min_er`, `c_n_max_er` | 512, 6432 rpm | active range |
| `ip_maf_min_er__n_32` | 71 mg/stk at 736 rpm to 223 at 6144, E53 82 at 736 | lowest load |
| `c_mis_max_nr_off_iv` | 2 | most cylinders shut off [xdf43: c_mis_max_nr_off_iv] |
| `c_mis_min_nr_puc` | 4 | overrun cuts needed before they come back [xdf43: c_mis_min_nr_puc] |
| `c_mis_a_thd` | 1500 per 200 rev | threshold for shut-off [xdf43: c_mis_a_thd] |
| `schw_auss_b1`, `schw_auss_b4` | 93, US 48 per 1000 rev | code thresholds; MS43X001 names `c_mis_b1_thd`, `c_mis_b4_thd` |

[bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*; xdf43x: c_mis_b1_thd, c_mis_b4_thd]

- Stop the injector shut-off: `c_mis_max_nr_off_iv` = 0 [assumed: from the description / create one dead coil and watch
  injector pulses]. The wiki names `c_mis_nr_off_iv_igcfb` as the maximum
  [wiki: Siemens MS43#Misfire Detection], but the definition says it is the count before the ignition feedback
  factor is forced to 1 [xdf43: c_mis_nr_off_iv_igcfb]. Leave it stock and touch it only if cylinders still go off.
- Stop detection: `c_n_min_er` above the rev limit. For cams or a lumpy idle, just above idle speed is enough
  [wiki: Siemens MS43#Lumpy Idle / Ghost Cam].
- After a shut-off the cylinder stays dead until 4 overrun cuts. With the overrun cut disabled it stays dead
  until restart [assumed: from `c_mis_min_nr_puc`]. If you remove the cut, set the shut-off to 0.
- False triggers: light flywheel, solid engine mounts, big overlap, ignition cut
  [assumed: all disturb crank speed / misfire counters with and without].
- Coil feedback is a separate check: `c_tco_min_igcfb` 75.75 °C, `c_n_max_igcfb_diag` 4512 rpm,
  `c_abc_inc_igcfb` 2. Aftermarket coils can trip it
  [wiki: Siemens MS43#Ignition Current Feedback; bin: MS43_MS430069_E46_*M54*]. Off: `c_n_max_igcfb_diag` 0
  [assumed: it is the upper rpm of the check / start with the item at 0 and read faults]. Coils: [ignition.md](ignition.md).

## Knock control

Octane adaptation and timing tables: [ignition.md](ignition.md). Here thresholds and authority.

- Level 1 threshold = cylinder noise level x `ip_fac_knk_0__n__maf` .. `ip_fac_knk_5__n__maf`. Level 2 = level 1
  x `id_fac_knks_thd__tia`. Smaller = more sensitive [wiki: Siemens MS43#Knock Detection].
- Listening window: `id_knkwb_0__n__maf` .. `_5` start, `id_knkwe_0__n__maf` .. `_5` end.
- The index is the firing order 1-5-3-6-2-4, so index 2 is cylinder 3 [xdf43: id_knkwb_2__n__maf]. The text of
  `ip_fac_knk_2__n__maf` says cylinder 2 [xdf43: ip_fac_knk_2__n__maf]. That is a typing error.

| Item | B30 | B25 | B22 |
| --- | --- | --- | --- |
| `id_iga_dec_knk_1__n` step, light knock | 3.0, 3.4 at 992 rpm | 3.0-3.75 | 2.25-3.0 |
| `id_iga_dec_knk_2__n` step, heavy knock | 4.5 | 4.5, 4.9 at 4000 | 4.1-4.9 |
| `id_fac_knks_thd__tia` | 1.98, 1.5 at 70 °C | same | 1.98 falling to 1.0 at 70 °C |
| `c_iga_knk_ad_max` largest retard | -12 | -12 | -12 |
| `c_iga_knk_ad_max_ron` same, poor fuel | -15 | -15 | -15 |
| `c_n_min_knk_diag` sensor check from | 2848 rpm | 2848 | 2496 |

Degrees crank. [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- Recovery step `id_iga_inc_knk__n` is 0.12 (B22 0.10) at 480 rpm and 0.009 at 6016 rpm, added while no knock is detected
  [xdf43: id_iga_inc_knk__n; bin: MS43_MS430069_E46_*M54*]. The definition says ° per segment. So retard comes back slowly
  at high rpm, and one knock event can mark the rest of a pull [assumed: from the numbers / log `IGAKNK1` after one event].
- `ip_maf_min_knk__n__tco` sets the lowest load for knock control. Forged pistons and solid mounts: raise the
  factor tables a little where noise trips it, do not blind the window [assumed: noise raises the signal / compare sensor
  voltage with 5 ° less ignition].
- A sensor fault applies `ip_iga_knk_diag__n__maf` [assumed: from the name]. Zeroing `c_abc_inc_knk` (stock 3, limit 9)
  hides the code only.

## MS42 differences

Item list: [ms42-items.md](ms42-items.md). Limiter axis and patch: [ms42.md](ms42.md).

- Rev limiter `id_n_max_mt__nvs`, `id_n_max_max_mt__nvs`, `id_n_max_at__nvs`, `id_n_max_max_at__nvs` have three columns by
  rpm per km/h, not by gear [xdf42: id_n_max_*__nvs]. The wiki calls them gear dependent
  [wiki: Siemens MS42#Engine Speed Limiter]. A final drive or tyre change moves the gears to other columns. Write one
  value across all three.
- Catalyst protection has one load table, `ip_maf_min_cop__n__iga_dif`, and no temperature threshold table [xdf42: ip_maf_min_cop*].
- Vehicle speed: one item `c_vs_max_1`, 255 km/h, TUB20 216. `c_n_min_vs_max` 800 works the same
  [bin: MS42_0110C6_*].
- Secondary air, DISA, exhaust flap, thermostat: [limits-devices.md](limits-devices.md).

## What a log shows

| Question | Log | Reading |
| --- | --- | --- |
| Which limiter? | `[adx43: RPM, GEAR, VEHICLESPEED]` | 5248 with speed 0: missing signal. 6500-6700: normal. 1312: throttle limp home |
| Soft or hard? | `[adx43: RPM]` at the highest rate | soft holds rpm flat, hard saws by the hysteresis |
| Overrun cut | `[adx43: FD2C.8, FD2C.9]`, `[adx43x: PUSTATE, PUCSTATE]` | trailing throttle, then the cut |
| Cylinder shut off | `[adx43x: MISSTATE, MISSTATEOFFIV]` | stock: one bank's lambda integrator goes to the rich limit |
| Knock retard | `[adx43x: IGAKNK1, IGAKNK6]` and the ones between, `[adx42: ovigaknk1]` | the stock MS43 log has only the averaged noise levels of cylinders 3 and 4 [adx43: KNOCK1VOLT, KNOCK2VOLT] and `[adx43: RONADFACTOR]` |

## Flaws to look for

- Soft limiter raised above the hard limiter without the ignition cut patch: only the violent cut is left.
- Manual tables edited in a car with an automatic, or the reverse. SMG uses the manual tables.
- Rev limit raised, table axes still end at 6500 rpm.
- Swap without a speed signal, `c_n_max_vs_diag` stock.
- `c_vs_max_mt_1` at 255 taken for "limiter off".
- COP disabled in one load table only, or with the two modelled temperature tables still stock.
- COP disabled and the full load table not raised: the pull is leaner than before.
- Overrun cut disabled, misfire cylinder shut-off still on.
