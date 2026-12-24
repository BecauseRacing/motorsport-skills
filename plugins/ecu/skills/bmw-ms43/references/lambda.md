# BMW MS43: lambda control and fuel trims

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Units and scope
- How the loop is built
- When closed loop runs
- Controller limits and gains
- Learned trims
- Why trims act at full load
- Cylinder trims
- Rear sensor trim
- Sensor layout switch
- Switching parts off for race use
- Correcting fuel tables from trims
- Wideband
- Full load handover
- MS43X001
- MS42 differences
- What a log shows
- Flaws to look for

## Units and scope

Stock 430069 unless a section says otherwise. "All images" means the 13 factory 430069 calibrations
(E46 and E53). B30, B25, B22 are the M54 engines. The E39, Z3 and M52TUB28 images are ports made by
the MS4X team, not factory data [repo: ms4x-net/ms43/firmware/README.MD].

- Trims are in % of injection time, or in ms for the additive part. Positive = ECU adds fuel = the base was lean.
- STFT is the lambda integrator. LTFT is the learned adaptation, two parts per bank.

## How the loop is built

One narrowband sensor per bank before the catalyst, each bank controlled alone. The sensor shows only rich or lean, so the ECU
swings around lambda 1.00 [wiki: Siemens MS43#Lambda Regulation]. It cannot hold any other target.

1. The integrator moves with P steps and an I ramp.
2. Its average feeds the learned trims, slowly.
3. The rear sensor shifts the switching delay a little.

## When closed loop runs

All must be true [wiki: Siemens MS43#Lambda Regulation]:

| Item | Condition | Stock |
| --- | --- | --- |
| `c_lam_n_min` | rpm above | 480, B25 512 |
| `id_t_max_ls__tco_st` | time since start, by start temperature | B30 5 s at 80 °C start, 15 at 45; cold: 40-130 s (US B30 40, E46 B30 EU4 LHD 130) |
| `id_lam_tco_min__tco_st` | coolant above, by start temperature | 27-44 °C; hot start B30 34.5, others 39.75 |

[bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- The time for the B25 is 10 s at 90 °C start [bin: MS43_MS430069_E46_M54B25_EU4_LHD].
- It stops in overrun cut and at full load. After an overrun cut it waits for `c_maf_int_min_dly_puc` 200 g of air, to refill the
  catalyst path [xdf43: c_maf_int_min_dly_puc].
- Open loop forever: `c_lam_n_min` = 8160 [assumed: it is the first condition / integrators stay at 0 in the log]. The stored learned trims
  still act, so this alone is not enough. Full list: [Switching parts off](#switching-parts-off-for-race-use).

## Controller limits and gains

| Item | Does | Stock |
| --- | --- | --- |
| `c_lam_max`, `c_lam_min` | integrator limits | +28, -28 %, B22 -25 |
| `ip_lam_i_1__n__maf`, `ip_lam_i_2__n__maf` | I part, bank 1 and 2 | B30 0.012 at 700 rpm low load to 0.27 at 6000 |
| `ip_lam_pos_p__n__maf` | P step from rich to lean | B30 0.24 to 0.06 |
| `ip_lam_neg_p__n__maf` | P step from lean to rich | |
| `c_lam_max_fsd`, `c_lam_min_fsd` | limits used by the fuel system diagnosis [assumed: from the name] | 20, -31.25; US -20 |

[xdf43: c_lam_max, c_lam_min, ip_lam_pos_p__n__maf, ip_lam_neg_p__n__maf; bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- A tune that lives at +20 % trim works but has no reserve and no closed loop at the limit. Fix the base.
- Oscillation at big injectors or long headers: delay is longer than the gains expect. Lower P and I at low load first. The I part has
  one table per bank: change both. A pre-cat sensor moved downstream or a turbo in between has the same effect
  [assumed: longer gas travel time / integrator swing in the log gets smaller].

## Learned trims

General conditions, all needed [wiki: Siemens MS43#Lambda Adaptation]:

| Item | B30, B25 | B22 |
| --- | --- | --- |
| `c_tco_ti_ad_min` coolant above | 72 °C | 78 |
| `c_tia_ti_ad_max` intake below | 80.25 °C | 79.5 |
| `c_maf_ti_ad_max` air flow below | 250 kg/h | 200 |

| | Additive, ms | Multiplicative, % |
| --- | --- | --- |
| Corrects | dead time, air leak, small-pulse errors | MAF scale, injector size, fuel pressure |
| Learns when | rpm below `c_n_ti_ad_add_max` (B30 920, B25 820, B22 900) and load below `c_maf_ti_ad_add_max` (B30 223 mg/stk, others 202) | rpm above `c_n_ti_ad_fac_min` (1250, B22 1280) and load above `c_maf_ti_ad_fac_min` or inside the window |
| Window | idle in practice | `ip_maf_ti_ad_min__n` to `ip_maf_ti_ad_max__n`: B30 82-327 mg/stk at 1216 rpm, 120-463 at 3008, 131-272 at 5600 |
| Limits | `c_ti_ad_add_max` +0.5, `c_ti_ad_add_min` -0.504; B22 +-0.4 | `c_ti_ad_fac_max` +12, `c_ti_ad_fac_min` -8; B22 +15, -12 |

[wiki: Siemens MS43#Lambda Adaptation; bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*]

- `c_maf_ti_ad_fac_min` is 234 mg/stk on B30, 207 on B25 and 1302 on B22. How it combines with the window is not in the sources.
- **The unit of the additive trim is unsettled.** All values here are ms as the definition shows them. It scales the limits with 0.004 ms per
  count, the MS42 step, but the axis `ldp_ti_ad_add_mmv` and `c_ti_ad_add_mmv_dif` with 0.005333 [xdf43: c_ti_ad_add_max, c_ti_ad_add_min, c_ti_ad_add_mmv_dif, ldp_ti_ad_add_mmv].
  For 0.005333: all other pulse items use it, and a shown 0.5 would then be 0.667 ms, also in the MS43X001 log [adx43x: TIADADD1]. For 0.004:
  0.5 and 0.4 are round only in that step, and the MS42 definition mixes the same two steps [xdf42: c_ti_ad_add_max, ldp_ti__ti_ad_add]
  [assumed: neither is proven / compare the logged trim with the change in pulse length]. Restoring stock or multiplying by an injector scale is
  right in both cases.
- Additive limits wider than stock after an injector change, with a dead time table that is still stock: the trim does the work of the dead
  time. Idle trims in % then look good, and clearing the adaptations brings the error back. Enter the dead time of the injector and set the limits to
  stock x scale (scale 0.584: +-0.29) [assumed: from what the additive trim corrects / idle integrator right after clearing].
- With a cold engine the learned values are weighted down by `ip_ti_ad_fac_fac__tco__ti_ad_fac` and `ip_ti_ad_add_fac__tco__ti_ad_add`: 1.0 at 90 °C,
  0.35-0.85 at -20 °C on B30 [wiki: Siemens MS43#Lambda Adaptation; bin: MS43_MS430069_E46_M54B30_EU4_LHD]. A car that is right warm and lean
  cold can simply have a large positive trim that counts only half when cold.
- A learned trim exactly at +12 or -8 %, or an integrator at +-28 %, is saturated. The true error is larger, so do not correct a map from it. With a wideband:
  true factor = (1 + trim / 100) x measured lambda. An integrator at +28 % and lambda 1.10 is a factor of 1.41. An error that big on both banks is a
  wrong scale, dead time or a pasted table, not a map to be trimmed [assumed: arithmetic of the pulse / steady cell, no misfire].

## Why trims act at full load

- The learned parts enter the injection time over the whole map [wiki: Siemens MS43#Lambda Adaptation].
- At full load the closed loop stops, but the learned trims stay applied [wiki: Siemens MS43#Full Load Operation].

So a trim learned at 2000 rpm cruise scales the 6000 rpm pull. Three results:

- Clearing adaptations changes full load lambda by up to the old trim: 12 % leaner is possible.
- Two dyno days with the same file can differ by the trim. Log it or clear it before every session.
- An air leak that is large at cruise and small at full load makes the pull rich. A leaking injector or purge valve does the opposite.

## Cylinder trims

A third trim, per cylinder, +-10 % (`c_ti_ad_max_cyl_lam`, `c_ti_ad_min_cyl_lam`). It works below `c_n_max_cyl_lam`
[wiki: Siemens MS43#Lambda Adaptation].

- Stock 4000 rpm. The two right-hand drive E46 B30 EU images hold 64, so off [bin: MS43_MS430069_E46_M54B30_EU2_RHD, MS43_MS430069_E46_M54B30_EU4_RHD].
- It learns only at 1400-2800 rpm and 152-398 mg/stk (`ip_maf_min_cyl_lam_ad__n`, `ip_maf_max_cyl_lam_ad__n`), with oil above
  `c_toil_min_cyl_lam` 10 °C [bin: MS43_MS430069_E46_*M54*]
  [assumed: the roles come from the names].
- It needs the stock exhaust gas travel time. Any other manifold can teach it wrong values [wiki: Siemens MS43#Lambda Adaptation].
- Headers or turbo manifold: `c_n_max_cyl_lam` = 0 [wiki: Siemens MS43#Lambda Adaptation], then clear adaptations.

## Rear sensor trim

- Target voltage `ip_vls_sp_dly__n__maf` 0.60-0.72 V [xdf43: ip_vls_sp_dly__n__maf; bin: MS43_MS430069_E46_*M54*]. Higher = richer average.
- Its I part works between `ip_maf_lam_dly_i_min__n` and `ip_maf_lam_dly_i_max__n`: about 1600-3008 rpm, 100 to 340 mg/stk (B25 310, B22 290)
  [xdf43: ip_maf_lam_dly_i_min__n; bin: MS43_MS430069_E46_*M54*]. Limits `c_t_dly_i_max` and `c_t_dly_i_min` +-50 ms.
- Without a catalyst the rear sensor sees the same swings as the front one and this trim pulls the mixture at random. Off: use a layout
  without rear sensors, or `c_t_dly_i_max` and `c_t_dly_i_min` 0 with adaptations cleared
  [assumed: from the item names / rear voltage no longer moves the fuel].

## Sensor layout switch

The values of `c_conf_cat` [wiki: Siemens MS43#Switches; xdf43: c_conf_cat].

| Value | Layout |
| --- | --- |
| 0 | learn: single bank with one pre-cat sensor, or no sensors (CATV) |
| 1 | learn: two banks with two pre-cat sensors, or CATV. **M54 or M52TU without rear sensors** |
| 2 | single bank, one pre-cat and one post-cat |
| 3 | two banks, two pre-cat and two post-cat |
| 4 | learn: two banks, with or without post-cat, or CATV |
| 5, 6 | MS43X001 only: forced single or twin bank, pre-cat only [xdf43x: c_conf_cat] |

Stock: 4 in European images, 3 in US images [bin: MS43_MS430069_E46_*M54*, MS43_MS430069_E53_*].

"Bank" means cylinders per pre-cat sensor, not the shape of the engine. The M54 and M52TU are straight sixes with two pre-cat sensors, so two banks:
rear sensors removed = 1, on MS43X001 6. The values 0, 2 and 5 are only for an exhaust rebuilt to a single pre-cat sensor.

- After a change unplug the sensors that are no longer used and clear the learned variants, else the old layout stays
  [wiki: Siemens MS43#Switches].
- Values 0, 1 and 4 learn at start. A sensor that is dead at that moment can put the car in CATV mode: no closed loop, fuel offset
  `ip_ti_cat_var__n__maf` on [assumed: from the switch text / unplug, clear variants, start and log the integrators].
- CATV in detail: section "Catalyst preparation" in [fuel.md](fuel.md).

## Switching parts off for race use

| Goal | Items | Keep in mind |
| --- | --- | --- |
| No rear sensors | `c_conf_cat` 1 (MS43X001: 6), `c_abc_inc_vls_down` 0, `c_abc_inc_vls_down_t` 0, unplug both, clear variants | [wiki: Additional Analog Inputs For Logging With MS43#Additional Inputs Available With Software Modification]; the freed inputs take a wideband. Heater codes: `c_abc_inc_lsh_down` 0 [assumed: only needed if they appear] |
| No learning, loop on | `c_tco_ti_ad_min` 140 °C | short term stays active [wiki: Siemens MS43#Lambda Adaptation]. Clear adaptations after it, the stored ones still act |
| No cylinder trims | `c_n_max_cyl_lam` 0 | clear adaptations. Not switched off by `c_tco_ti_ad_min` [assumed: separate conditions] |
| No learned effect at all | `c_ti_ad_fac_max`, `c_ti_ad_fac_min`, `c_ti_ad_add_max`, `c_ti_ad_add_min` 0 | [assumed: limits clamp the stored value / log MS43X001 LTFT or watch fuel pulse] |
| No closed loop | `c_lam_n_min` 8160, `c_tco_ti_ad_min` 140 °C, `c_n_max_cyl_lam` 0, clear adaptations | base map must be right in every temperature. With the first item alone the old trims stay in the fuel for ever |
| Narrow loop | `c_lam_max`, `c_lam_min` +-10 % | a failed sensor can then move fuel only 10 % [assumed: from the limits / unplug one sensor and log] |

- `c_conf_cat` 1 is a learning value, and it uses the catalyst preparation times for heating [wiki: Siemens MS43#CAT Heating]. With the
  front sensors dead or unplugged at start it can land in CATV, see above. To run without any sensor set the CATV offset
  `ip_ti_cat_var__n__maf` to 0 as well [assumed: same reason / log the fuel pulse against the map].
- Race fuel with lead kills the narrowbands. Then run "no closed loop" and unplug them with their codes off: `c_abc_inc_lsh_up`,
  `c_abc_inc_lsh_down` (stock 2) and `c_abc_inc_vls_up` (stock 1) 0 [assumed: lead poisons the sensor; codes from the descriptions]
  [xdf43: c_abc_inc_lsh_up, c_abc_inc_lsh_down, c_abc_inc_vls_up].
- Setting `c_abc_inc_vls_up` 0 hides a dead front sensor code. It does not stop the control
  [wiki: Siemens MS43#Suppressing Diagnostic Trouble Codes].
- For an endurance car keep closed loop and learning. They cover fuel batch and pressure drift
  [assumed: any slow error in % lands in the trims / compare trims over a stint].

## Correcting fuel tables from trims

The order and the 3 % limit are practice, not sourced [assumed: from how the trims add up / trims near 0 after the correction].

1. Fix leaks, fuel pressure, MAF curve and injector data first ([load.md](load.md), [injectors.md](injectors.md)).
2. `c_n_max_cyl_lam` 0, `c_tco_ti_ad_min` 140 °C, `c_t_dly_i_max` and `c_t_dly_i_min` 0, clear adaptations. Now the STFT is the whole error.
3. Engine warm, purge valve unplugged, steady cells. Log `[adx43: LAMBDA1%, LAMBDA2%, ENGINELOADTI, RPM]`.
4. Average the integrator per cell. Drop the first second after a load change, overrun and full load.
5. New cell = old cell x (1 + STFT / 100). +6 % means x 1.06. Bank by bank: `ip_ti_tco_2_pl_ivvt_1__n__maf` and `ip_ti_tco_2_pl_ivvt_2__n__maf`.
6. The same error in % at all loads: scale the MAF curve or injector constant, not the table. Error at small pulses only: dead time.
7. Repeat until cells are within 3 %. Restore the four items, clear adaptations, drive, and check that learned trims stay under 3 %.

If learning stayed on, the error is the sum: STFT + multiplicative + additive in ms divided by pulse length. The stock log has no learned trims, so
with learning on you cannot see the whole error in it.

STFT is worthless where the loop is off: full load, overrun, cold, CATV. Use a wideband there.

## Wideband

- Wiring, scaling and free inputs: [sensors.md](sensors.md), section "Rear O2 inputs and wideband signals".
- The ECU cannot close the loop on it. A wideband with a simulated narrowband output can replace a front sensor. The simulated switch point must be lambda 1.00;
  moving it to run cruise rich or lean moves every learned trim too [assumed: the ECU sees only rich or lean].
- One wideband per bank or one after the merge. A single sensor in one bank does not show the other.
- Full load correction: new = old x measured lambda / target lambda. Do it with learned trims at 0, else you tune them into the map.
- Position: 1 m from the ports needs a delay shift of several engine cycles at low rpm. Align log columns before building a histogram
  [assumed: gas travel time / shift until the lambda step follows the pulse step].

## Full load handover

The switch is the pedal: `id_pvs_fl__n`, 66.6 ° on B30 above 1600 rpm. Conditions and `ip_ti_fl__n`: section "Full load enrichment" in [fuel.md](fuel.md).

- Below the threshold the ECU forces lambda 1.00 at any load, also under boost.
- Test: at the threshold the integrator goes flat in `[adx43: LAMBDA1%, LAMBDA2%, ACCELERATORPED]`.

## MS43X001

- Target tables `ip_af_target_ron98__maf__n` and `ip_af_target_e85__maf__n`. Where the target is not `c_af_stoich_ron98` (14.7) or
  `c_af_stoich_e85` (9.8), injection goes to the full load state [wiki: MS43X Custom Firmware#Full Load Detection], so
  narrowband control is off.
- So a cruise cell at 14.6 instead of 14.7 is open loop. Keep closed loop cells exactly at the stoichiometric constant.
- The log has learned trims. Correct tables from STFT + LTFT without switching learning off.

## MS42 differences

- Closed loop from `c_lam_n_min` 320 rpm. Integrator limits +-28 % in all images [bin: MS42_0110C6_*].
- One I table `ip_lam_i__n__maf` for both banks. Weight tables are named `ip_ti_ad_fac__tco__ti_ad_fac` and `ip_ti_ad_add__tco_ti_ad_add`
  [xdf42: ip_lam_i__n__maf, ip_ti_ad_fac__tco__ti_ad_fac, ip_ti_ad_add__tco_ti_ad_add].
- Learned limits: TUB28 and TUB25 +12 % and 0.5 ms, TUB20 +15 % and 0.4 ms. Coolant from 72, TUB20 78 °C [bin: MS42_0110C6_*].
- No cylinder trims in the definition [xdf42: *].
- `c_conf_cat` is 3; the TUB20 CATV image holds 1 [bin: MS42_0110C6_*].

## What a log shows

| Question | Log | Reading |
| --- | --- | --- |
| Closed loop on? | `[adx43: LAMBDA1%, LAMBDA2%]` | a saw of a few %. Flat = open loop |
| Short term error | average of the same | see the correction steps |
| Learned trims | `[adx43x: TIADFAC1, TIADFAC2, TIADADD1, TIADADD2]` | MS43X001 only. Stock: diagnostic tool |
| State flags | `[adx43: LAMBDACONTROL1, LAMBDACONTROL2, FD42.2]`, `[adx43x: LAMCTRL1, LAMCTRL2, FLSTATE]` | lambda control bank 1 and 2, full load |
| Rear sensors | `[adx43: VOLTAGEDLS1, VOLTAGEDLS2]` | steady 0.6-0.7 V = good catalyst; swinging = none |

Patterns [assumed: from what each trim corrects / fix the cause and see the trim go to 0]:

| Pattern | Likely cause |
| --- | --- |
| Both banks + at idle, near 0 at load | air leak after the MAF, or dead time too short |
| Both banks + growing with load | MAF reads low, fuel pressure falls |
| Both banks + everywhere by the same % | injector constant, E10 or E20 fuel (about 3-7 %) |
| One bank only | manifold leak, injector or sensor on that bank |
| One bank at +28 % | dead sensor, exhaust leak before it, or a cylinder shut off by misfire detection |
| Trims jump with purge | purge valve; unplug it for mapping |

## Flaws to look for

- `c_ti_ad_*` cleared by a flash, then full load judged against yesterday's log.
- `c_tco_ti_ad_min` raised, stored trims not cleared: frozen trims act for ever. The same with `c_lam_n_min` at 8160.
- The wiki calls a write switch `c_conf_ad_ena`; in the definition it is `c_write_ad_ena` (0 in all images) and opens adaptation values for writing over DS2
  [xdf43: c_write_ad_ena; bin: MS43_MS430069_E46_*M54*].
- Aftermarket manifold with cylinder trims on.
- Post-cat sensors removed, `c_conf_cat` still 3.
- Learned trims saturated at +12 % and read as "only 12 % off".
- MAF curve, injector constant and table all corrected for the same error.
- Full load table tuned with a trim of 5-10 % in the background.
