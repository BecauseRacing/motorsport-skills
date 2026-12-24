# BMW MS43: cooling, flaps, pumps and other switched outputs

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and scope
- Cooling fan
- Electric thermostat
- DISA
- Exhaust flap
- Secondary air pump
- Fuel pump, A/C cut, other switches
- MS42 differences
- What a log shows
- Flaws to look for

Rev, speed, knock, misfire and catalyst limits: [limits.md](limits.md). Fault codes: [dtc.md](dtc.md).

## Units and scope

Stock 430069 unless a section says otherwise. "All images" means the 13 factory 430069 calibrations
(E46 and E53). B30, B25, B22 are the M54 engines. The E39, Z3 and M52TUB28 images are ports made by
the MS4X team, not factory data [repo: ms4x-net/ms43/firmware/README.MD].

- A config switch at 0 turns off function and diagnosis, except `c_conf_sap`, where 0 means learn. A fault counter step
  (`c_abc_inc_*`) at 0 hides only the code, the function goes on [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes].
- Outlet = water leaving the radiator, a second sensor. Oil temperatures are in steps of 0.8 °C, water in 0.75.

## Cooling fan

Electric fan on a PWM output. The highest request wins [assumed: "minimum stage" in every description / raise one table and log].

| Item | Values | Meaning |
| --- | --- | --- |
| `c_conf_ecf` | 1 | 0 = no fan, no diagnosis |
| `ip_n_ecf__tco_ex` | 0, 1, 4.5, 8.2, 11.3, 15 at 80.25, 84.75, 90, 95.25, 99.75, 105 °C | stage by **radiator outlet** |
| `ip_n_ecf_temp_cat__temp_cat` | B30 0 at 355 °C to 4 at 523 | stage by modelled catalyst temperature |
| `id_n_ecf_min_accin__n_ecf` | 0-15, straight through | A/C request over CAN |
| `ip_n_ecf_vs_cor__vs` | 1 to 120 km/h, 0 at 140 | speed weight |
| `ip_n_perc_ecf__n_ecf_cor_fil` | stage 1 = 33 %, 8 = 67 %, 15 = 100 % | stage into duty |
| `c_ecfpwm_min`, `c_ecfpwm_max` | 5.1, 92.2 % | output range |

[xdf43: c_conf_ecf, ip_n_ecf__tco_ex, ip_n_ecf_temp_cat__temp_cat; bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- Earlier fan: move `ldp_tco_ex__n_ecf` down or raise the stages. The input is outlet water, colder than engine water, so
  match it to `[adx43: COOLANTTEMPEX]`, not to the gauge [assumed: from the table axis / log outlet temperature at fan start].
- At 140 km/h the speed table turns the fan off. `c_tco_ex_max_vs` 110.25 °C is the outlet temperature threshold of that
  correction [xdf43: c_tco_ex_max_vs]: above it the fan should run at any speed [assumed: direction from the value / log].
- Fan load moves idle: `ip_isapwm_ecf_add__ecfpwm` adds up to 3.4 % ICV duty on B30
  [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- MS43X001 adds `ip_n_ecf_tia__tia`, all 0 in the delivered files. See [ms43x-features.md](ms43x-features.md).

## Electric thermostat

Target water temperature by rpm and substitute load `maf_sub`, the load calculated from throttle and rpm.

| State | Item | Value |
| --- | --- | --- |
| oil below `c_toil_min_ect` (B30 97.7, others 95.3 °C), ambient below 7 °C or intake below 12 °C | `c_tco_sp_toil_min` | 105 °C |
| normal, A/C off | `id_tco_sp_ect__n__maf_sub` | 102; B30 90 at 4000 rpm or 398 mg/stk, 87 from 4512 rpm or 425 mg/stk; others 87 from 4000 rpm or from 321 (B25), 251 mg/stk (B22) |
| normal, A/C on | `id_tco_sp_ect_acin__n__maf_sub` | same break points: 102, then 80.25 (B30 87.75 between) |
| radiator outlet above `c_tco_ex_max_ect` 105 °C | `c_tco_sp_tco_ex_max` | 84.75 °C |
| intake above `c_tia_max_ect` 72 °C or oil above `c_toil_max_ect` 125.5 °C | `c_tco_sp_tia_max` | 82.5 °C |
| cold water request from outside | `c_tco_bol_ect` | 69.75 °C |

Conditions: [wiki: Siemens MS43#Engine Coolant Temperature Control]. Values: [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

- Colder engine for track, all of these:
  1. Both target tables.
  2. `c_tco_sp_toil_min`. Else the target stays 105 °C until oil passes 98 °C (B25, B22 95), sometimes the whole short session.
     On a cold day it stays 105 °C for good: ambient below 7 °C or intake below 12 °C selects the same item.
  3. `c_tco_sp_tia_max` 82.5 and `c_tco_sp_tco_ex_max` 84.75, if your target is lower. Else hot oil, hot intake air or a hot radiator
     **raises** the target [assumed: they replace the table value / log coolant when oil passes 125 °C].
- Heater duty for a target is in `id_ectpwm_add__n__tco_sp`: 90 % at 80.25 °C, 0 at 101 °C. A P and an I part add to it
  (`ip_ectpwm_p__tco_dif`, `ip_ectpwm_i__tco_dif`). Below 80.25 °C the base duty rises no further, only P and I still react.
- The heater can only open the thermostat earlier than its wax does unheated. A target above the unheated opening point is not
  reached, and a plain cold thermostat ignores all of this [assumed: how a heated wax element works / log coolant with duty at 0].
- The wiki reports power loss on B30 with coolant too cold [wiki: Siemens MS43#Engine Coolant Temperature Control].
  Check the temperature corrections in fuel and ignition, and `_tco_1` and `_tco_2` blending [assumed: the wiki gives no cause].
- Learning needs warm water. Fuel trims: `c_tco_ti_ad_min` 72, B22 78 °C, see [lambda.md](lambda.md). Idle: `c_tco_ad_min_is` 78,
  B25 and B22 80.25 °C, see [idle.md](idle.md). A colder engine needs both lowered or it stops learning.

## DISA

Intake flap. Table output 1 or 0. In stock data the state is 1 at low rpm. Which one is the closed flap is not in the sources.

| Item | B30 | B25 | B22 |
| --- | --- | --- | --- |
| `id_vim_fl__n_vim` full load | 1 to 4000, 0 from 4050 rpm | 1 to 2400, 0 from 4120 | 1 to 3800, 0 from 4100 |
| `id_vim_pl__n_vim__maf` part load | same | also 1 at 6100 rpm, and at 5500 up to 80 mg/stk | same |
| `c_n_hys_vim` | 30 rpm | 25 | 32 |

[bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- Both tables share the axis `ldpm_n_vim_1`. Move the switch point there. The cells are not blended, so the switch falls on a
  breakpoint: 4050, 4120 or 4100 rpm, not somewhere between two of them [assumed: tables named id do not interpolate / log `DISA`, on MS43X001 `VIMSTATE`].
- `ip_n_vim_tia__tia` shifts the rpm input with intake temperature: B30 +140 rpm at -10 °C to -85 at 80 °C
  [bin: MS43_MS430069_E46_M54B30_EU4_LHD].
- Finding the point: two full pulls, one with all 1, one with all 0. Switch where the curves cross. Repeat after
  a manifold, cam or turbo change [assumed: the better state differs by rpm only / torque or air mass of both pulls].
- Manifold without DISA: fill **both** tables with one value so the ECU does not switch, and set `c_abc_inc_vim` 0 (stock 1), which
  hides the circuit code. Then smooth the step the stock load and VANOS tables have near 4100 rpm
  [assumed: the step belongs to the flap / lambda and torque through 4100 rpm].
- Full load threshold: `id_pvs_fl_vim__n_vim`, separate from the fuel one [wiki: Siemens MS43#Activation].

## Exhaust flap

`c_conf_ef`: 1 on all E46 images, 0 on both E53 [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

- Removed flap: `c_conf_ef` = 0 stops function and diagnosis [xdf43: c_conf_ef]. A flap left in place then rests in its spring
  position [assumed: no drive / look at it].
- Keep it and change when it moves: pedal thresholds by gear `ip_pvs_min_mt_1_ef__n_32` .. `ip_pvs_min_mt_5_ef__n_32`
  and `ip_pvs_min_at_1_ef__n_32` .. `ip_pvs_min_at_5_ef__n_32`. 119.5 °PVS means never (B25, US, E53 below 2500 rpm in every gear, EU B30 in
  4th and 5th). B22 uses 112.5 for the same [assumed: no pedal gets there].
- Below `c_vs_min_ef_mt` or `c_vs_min_ef_at` (15 km/h) the state comes from `c_state_vs_min_ef_mt`, `c_state_vs_min_ef_at`:
  0 on EU B30, 1 on B25 and US. B22: manual 0, automatic 1 [bin: MS43_MS430069_E46_*M54*]. Which number is open is not in the
  sources: look at the flap.
- `c_t_ef_ast` 2 s after start (B22 4), `c_state_ch_2_ef` 1 during catalyst heating.

## Secondary air pump

`c_conf_sap`: 0 learn, 1 not present, 2 present without air flow meter, 3 with air flow meter
[xdf43: c_conf_sap].

| Stock | Images |
| --- | --- |
| 0 | B22, B25 EU, Compact, E46 B30 EU4 left-hand drive |
| 1 | E46 B30 EU2 and EU4 right-hand drive, E53 EU |
| 2 | all US images |

[bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- Removal: `c_conf_sap` = 1, then clear the learned variants [wiki: Siemens MS43#Secondary Air Pump Removal]. Without
  the clear, a car on 0 keeps the old result.
- `c_abc_inc_sap` and `c_abc_inc_sav` are already 0 in the four EU B30 E46 images; E53 US holds only `c_abc_inc_sav` at 0. In the
  others set both to 0 if a circuit code stays after the removal [assumed: `c_conf_sap` 1 should already stop the check].
- `c_conf_sav_diag` and `c_conf_lam_sav_diag` are 0 in all images: nothing to do there.
- Run time after start: `ip_t_sap_off__tco_st__km_ctr`, 43-90 s where a pump is fitted, 0.1 s = off elsewhere. The definition
  prints the unit as "0.1s" but the equation already gives seconds [xdf43: ip_t_sap_off__tco_st__km_ctr].

## Fuel pump, A/C cut, other switches

- Air flow above `c_maf_max_diag` (B30 890, B25 and B22 750 kg/h) sets the MAF fault and drops to substitute load, before the
  1024 kg/h end of the MAF table [xdf43: c_maf_max_diag; bin: MS43_MS430069_E46_*M54*]. See [load.md](load.md).
- Fuel pump relay only, no speed control. `c_t_efp`: run-on after key off. `c_t_efp_prev`: run time after reset with the
  engine stopped. `c_tout_efp_crash`: 1000 ms to pump off after a crash signal
  [xdf43: c_t_efp, c_t_efp_prev, c_tout_efp_crash]. The first two are in steps of 0.1 s. Their equations use the variable names X0000 and
  X000 instead of X, so some tools show no value.
- Bigger pump: the relay fault counter is `c_abc_inc_rly_efp`. Upgrades: [fuel.md](fuel.md), [injectors.md](injectors.md).
- A/C off at full pedal: `c_pvs_fl_accin` B30 65.2, B22 50.2, B25 0 °PVS
  [wiki: Siemens MS43#Activation; bin: MS43_MS430069_E46_*M54*]. 0 on the B25 means "always over the threshold" or "off"; not sourced.
- Anti-jerk retard: `c_tco_min_aj` to 142.5 °C disables it [wiki: Siemens MS43#Anti-Jerk]. It also ends at `c_n_max_aj`
  (B30 6528, others 5984 rpm) and `c_vs_max_aj`.
- `c_conf_dmtl` 1 only in US images: tank leak module. `c_conf_teg` 1 = no exhaust temperature sensors.
  `c_conf_tco_ex` 1 only in US images: thermostat check from the outlet sensor. `c_conf_mil` 3, EU2 images 0
  [xdf43: c_conf_dmtl, c_conf_teg, c_conf_tco_ex, c_conf_mil; bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

## MS42 differences

Item list: [ms42-items.md](ms42-items.md).

- Secondary air: no `c_conf_sap`, though the MS42 wiki page tells you to set it
  [wiki: Siemens MS42#Secondary Air Pump Removal; xdf42: c_conf_*]. Only the five right-hand drive images for E46, E39 and Z3 run a pump:
  `id_t_sap_off__tco_st` 80 s at 5-32 °C start, `c_abc_inc_sap` 2. The other 11 hold 0.1 s and 0 [bin: MS42_0110C6_*]. Removal: copy
  those values, 0.1 s in every cell and 0. `id_t_sap_on__tco_st` is 0.1 everywhere already
  [assumed: from the left-hand drive images / no pump output and no code after a cold start].
- DISA full load on TUB28 and TUB25 goes back to 1 at 5940 and 6100 rpm; TUB20 does not. Part load on all three switches by load below
  4000 rpm too. `c_conf_ef` is 0 on E38 and E39 [bin: MS42_0110C6_*].
- Thermostat has no ambient or intake minimum [xdf42: c_*_ect].

## What a log shows

| Question | Log | Reading |
| --- | --- | --- |
| Thermostat, fan | `[adx43: COOLANTTEMP, COOLANTTEMPEX, OILTEMP]` | target follows the table with minutes of delay |
| Oil still under the threshold? | `[adx43: OILTEMP]` | below 98 °C (B25, B22 95) the target is `c_tco_sp_toil_min` |
| DISA, flap, pump relay | v2.9 `DISA`, `FD1C4&FDC8.6`, `FDC8.5` [adx43: DISA, FDC8.5]; `[adx43x: VIMSTATE, EFSTATE, EFPRLYSTATE]` | output state, not the position of the part |

## Flaws to look for

- Thermostat tables lowered, `c_tco_sp_toil_min` still 105.
- Target below 82 °C, `c_tco_sp_tia_max` and `c_tco_sp_tco_ex_max` stock: the hottest state asks for warmer water.
- Coolant target below the learning minimum of fuel or idle.
- Fan thresholds set from the gauge instead of the outlet sensor.
- DISA removed, only one of the two tables filled.
- `c_conf_sap` changed without clearing learned variants.
