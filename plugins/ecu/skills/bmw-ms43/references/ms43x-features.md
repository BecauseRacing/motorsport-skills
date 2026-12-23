# BMW MS43: MS43X001 features

Holds for MS43X001 only. Defaults are the same in all five published images. [bin: MS43_MS43X001_*] Stock 430069 and MS42 get some of these through patches: [patchlist.md](patchlist.md). Load, VE and fuel come first: [ms43x.md](ms43x.md).

Contents (read only the section you need):

- Before you switch anything on
- Boost controller
- Overboost protection
- Flex fuel
- Launch control
- No lift shift
- Rolling anti lag
- MIL as warning light
- M cluster lights
- Radiator fan by intake temperature
- Forced lambda sensor layout
- What a log shows
- Flaws to look for

## Before you switch anything on

| Switch | Values | Default |
| --- | --- | --- |
| `c_conf_bc` | 0 off, 1 fixed duty, 2 closed loop | 0 |
| `c_conf_ff` | 0 no sensor, 1 sensor | 0 |
| `c_conf_lc` | 0 off, 1 clutch, 2 clutch and cruise light on | 0 |
| `c_conf_nls` | 0 off, 1 clutch | 0 |
| `c_conf_ral` | 0 off, 1 cruise "-" button | 0 |
| `c_conf_icl` | 0 off, 1 on | 0 |
| `c_conf_n_max` | 0 fuel cut, 1 ignition cut | 0 |

[xdf43x: c_conf_bc, c_conf_ff, c_conf_lc, c_conf_nls, c_conf_ral, c_conf_icl, c_conf_n_max]

- Overboost protection has no switch. It works from its threshold.
- **Defaults are examples, not a calibration.** Flex fuel, boost tables and overboost need your values before the switch goes on.
- Boost control and overboost compare against manifold pressure. In MAF and alpha-N mode that pressure is a model value. [wiki: MS43X Custom Firmware#Load Acquisition] [assumed: the features then use the modelled value / log MAP with a sensor fitted and `c_conf_load` = 1] Use `c_conf_load` = 0 with a sensor for closed loop boost.
- Items ending in `_ron98` and `_e85` are blended by the flex fuel factor of their group.

## Boost controller

PWM on pin X60003.50, switched to ground, 30 Hz base frequency. [wiki: MS43X Custom Firmware#Designated I/O; wiki: MS43X Changelogs#Beta 25 – Pierburg Polka edition]

### Hardware

- The output stage is not on a stock board: one N-channel MOSFET, one 32 V Zener diode, 220 Ohm and 10 kOhm resistors. [wiki: MS43X Enable Boost Controller Output] See [hardware.md](hardware.md).
- Solenoid: one side to switched 12 V, the other to X60003.50.
- Plumb it so that 0 % duty gives spring pressure. Then every fault, `c_conf_bc` = 0 and a broken wire end at minimum boost.
- The older MS43 patch drives the canister purge output at 10 Hz. On MS43X001 the purge valve keeps its own job. [wiki: TunerPro MS43 Community Patchlist; wiki: MS43X Custom Firmware#Boost Controller]

### Items

| Item | Default | Meaning |
| --- | --- | --- |
| `c_bc_pwm_min` / `c_bc_pwm_max` | 0 / 100 % | Duty limits |
| `c_bc_map_thr` | 110 kPa | Mode 1: output starts above this manifold pressure |
| `ip_bc_fixed_pwm__n` | 90 % at 1500 to 2000 rpm, 60 at 3000 to 4000, 90 from 6000 | Mode 1 duty over rpm |
| `c_bc_map_req_thr` | 110 kPa | Mode 2: works when the **requested** pressure is above this. Set it near spring pressure |
| `ip_bc_map_req_ron98__gear__n`, `ip_bc_map_req_e85__gear__n` | 110 at 1500 to 150 kPa from 5000 rpm, all gears equal | Target, absolute kPa |
| `ip_bc_map_req_fac__pvs_av` | 1, 12, 24, 49, 74, 100 % at 0, 10, 20, 40, 60, 81 degrees pedal | Pedal factor on the target |
| `ip_bc_pwm_pilot__map_req__n` | 20 % at 115 kPa to 55 % at 150 kPa, flat over rpm | Pre-control duty |
| `ip_bc_pwm_p__n` | 20, 20, 15, then 1.5 % from 3000 rpm | P part |
| `ip_bc_pwm_i__n` | 0.144 rising to 0.224 % | I part |
| `ip_bc_pwm_d__n__map_err` | 0 at 7 and 45 kPa error, 5 to 15 % between | D part |
| `c_bc_i_max_thr` | 10 kPa | Error below which control changes from dynamic to steady state |
| `c_bc_scr_req_ofs_ron98`, `c_bc_scr_req_ofs_e85` | 0 kPa | Extra target while "+" is held and cruise is not active |

[xdf43x: c_bc_*, ip_bc_*; bin: MS43_MS43X001_*]

Axes: `ldpm_bc_n` 1500 to 7000 rpm, `ldp_bc_map_req` 115 to 150 kPa, `ldp_bc_map_err` 7 to 45 kPa, `ldp_bc_pvs_av` 0 to 81 degrees. [xdf43x: ldpm_bc_n, ldp_bc_map_req, ldp_bc_map_err, ldp_bc_pvs_av; bin: MS43_MS43X001_*]

Two conflicts:
- The wiki describes `c_bc_map_req_thr` as a manifold pressure threshold. The definition says manifold pressure **request**, and the name does too. This file follows the definition.
- The wiki spells the scramble items c_bc_scr_req_ron98_ofs. Search for `c_bc_scr_req_ofs_ron98`.

[wiki: MS43X Custom Firmware#Boost Controller; xdf43x: c_bc_map_req_thr, c_bc_scr_req_ofs_ron98]

The pedal factor seems to act on absolute pressure: at 40 degrees a 150 kPa target becomes 74 kPa, so the controller is off at part pedal. For boost at part pedal raise the middle cells. [assumed: from units and defaults / log MAPREQ against PVS]

### Set-up order

1. Finish load, VE and AFR up to spring pressure with `c_conf_bc` = 0. Set overboost first, see below.
2. Extend the axes: `ldp_bc_map_req` past your target. Raise `c_map_max_diag` (220.9 kPa) and the VE, AFR and ignition axes.
3. Mode 1, a flat duty of 20 %, then 30, 40 and so on. Log MAP and BCDC in third or fourth gear. If boost falls with more duty, the solenoid is plumbed the other way.
4. Fill `ip_bc_pwm_pilot__map_req__n` from these pulls: the duty that held each pressure at each rpm. At rpm where the turbo cannot reach the pressure, copy the neighbour.
5. Set target tables flat and low. Mode 2, P, I and D at 0. The pilot alone must land within about 10 kPa.
6. Add P until the response is quick without swing. Then I for the last kPa. D last, against overshoot.
7. Lower the targets of the low gears for traction. Row 0 is no gear.
8. Limit `c_bc_pwm_max` to a little above the highest pilot value.

[assumed: normal PID practice applied to the items above]

## Overboost protection

| Item | Default |
| --- | --- |
| `c_ob_thr_ron98`, `c_ob_thr_e85` | 199.5 kPa |
| `c_ob_thr_hys_ron98`, `c_ob_thr_hys_e85` | 99.8 kPa |

[xdf43x: c_ob_thr_ron98, c_ob_thr_e85, c_ob_thr_hys_ron98, c_ob_thr_hys_e85; bin: MS43_MS43X001_*]

- Above the threshold **all injectors are switched off** until pressure drops below the hysteresis value. [wiki: MS43X Custom Firmware#Overboost Protection]
- Pressure must stay above it for a 30 ms window, so a short spike does not trigger. [wiki: MS43X Changelogs#RC1 – It's getting serious Edition]
- One step is 2.12 kPa.
- Is the hysteresis an absolute pressure or a distance? The texts allow both, and the default does not tell: 199.5 - 99.8 gives 99.8 as well. The wiki words fit an absolute pressure. [assumed: read OBPROTSTATE and MAP at the moment fuel returns, with the threshold set low]
- Until that is known choose values where both readings are safe, for example 180 and 90 kPa.
- Order: target < threshold < `c_map_max_diag` < end of the sensor curve. Threshold 15 to 20 kPa above the highest target, `c_map_max_diag` about 30 kPa above the threshold, for example 200, 218.6, 250, 300 kPa. In the other order the sensor fault comes first: the ECU leaves MAP mode under boost and runs lean instead of cutting. Log pattern: [forced-induction.md](forced-induction.md#what-clips-and-at-what-boost). [assumed: the size of the margins / overshoot in the log]
- With a 250 kPa sensor the threshold must stay well below 250.

## Flex fuel

### Hardware

- Input X60002.2, 0 to 5 V. The pin is not connected inside a stock ECU. [wiki: MS43X Custom Firmware#Flex Fuel; wiki: Additional Analog Inputs For Logging With MS43#Additional Inputs Available With Hardware Modification]
- A GM or Continental sensor sends a frequency, so it needs an adapter with a 0 to 5 V output. [assumed: common sensor type; the wiki only says sensor or adapter board]

### Items

| Item | Default | Meaning |
| --- | --- | --- |
| `ip_ff__v_ff` | 0 % at 0.51 and 0.74 V, 7.8 at 1.0, 92.2 at 3.75, **0 at 4.01 and 4.50 V** | Volts to blend percent |
| `ip_ff_fac_ti__ff` | all 0 | Blend factor for injection |
| `ip_ff_fac_iga__ff` | all 0 | Ignition |
| `ip_ff_fac_cam__ff` | all 0 | VANOS |
| `ip_ff_fac_bc__ff` | all 0 | Boost target, scramble, overboost |
| `c_ff_lgrd` | 100 % / 100 ms | Rate limit of the percentage |
| `c_ff_v_min_diag` / `c_ff_v_max_diag` | 0.51 / 4.50 V | Fault window, DTC 94 |
| `c_ff_fac_ti_diag_sub`, `c_ff_fac_iga_diag_sub`, `c_ff_fac_bc_diag_sub`, `c_ff_fac_cam_diag_sub` | 0 | Blend factors in a fault, and with `c_conf_ff` = 0 |
| `c_abc_inc_ff` / `c_abc_max_ff` | 1 / 10 | Fault counter |

[xdf43x: ip_ff__v_ff, ip_ff_fac_*, c_ff_*, c_abc_inc_ff, c_abc_max_ff; bin: MS43_MS43X001_*; wiki: MS43X Custom Firmware#Flex Fuel; wiki: MS43X Changelogs#Beta 24 – Schrödinger’s Cat edition]

Factor 0 = RON98 values, 1 = E85 values. The wiki spells the substitutes without "fac" (c_ff_ti_diag_sub); the names above are from the definition.

### Traps in the defaults

1. **The sensor table falls back to 0 % above 3.75 V.** A 0 to 5 V adapter that reaches 4 V on E85 then injects for petrol. Fill the last two cells.
2. All factor tables are 0, so `c_conf_ff` = 1 alone changes nothing.
3. The E85 maps for ignition, VANOS, start, warm-up and boost are copies of the RON98 maps. Only stoichiometric AFR (9.8), density (0.77) and the AFR targets of launch, no lift shift and anti lag differ. Cold start on E85 needs its own `ip_ti_cst_e85__n__tco` and warm-up values. [bin: MS43_MS43X001_*]

### Set-up order

1. Finish the petrol calibration.
2. Enter the adapter curve. Check FFBLEND with a known fuel.
3. Injection: `ip_ff_fac_ti__ff` as a straight line that reaches 1.0 at the ethanol content for which you set 9.8. The constant 9.8 fits E85. If the axis is ethanol percent, that is 1.0 at 85 %. 100 % would then need 1.18, which the item can hold (range -4 to 3.97). [xdf43x: ip_ff_fac_ti__ff] [assumed: linear blending / trims at two contents]
4. Ignition: factor 1.0 is often reached early, at 40 to 60 % ethanol, because most of the knock gain comes first. Fill `ip_iga_e85_pl__n__maf` on a dyno.
5. Boost factor last, after fuel pressure and injector duty are proven on E85.
6. Substitutes: with petrol factors in a fault, E85 in the tank runs about a third lean. With E85 factors petrol runs about half too rich and badly, but not lean. For injection the E85 side protects the engine; for ignition and boost use 0.

Fixed E85 without a sensor: `c_conf_ff` = 0 and the four substitutes at 1.0. [wiki: MS43X Custom Firmware#Flex Fuel] An older changelog entry says the factor is zeroed when flex fuel is off. The wiki text for the release is newer. Confirm with AFTARGET, FFBLEND and the pulse width before the first load. [wiki: MS43X Changelogs#Beta 16 - Whack-a-Bug edition]

## Launch control

Active when the clutch is pressed, the pedal is above its threshold and road speed is below the limit. [wiki: MS43X Custom Firmware#Launch Control]

| Item | Default | Meaning |
| --- | --- | --- |
| `c_lc_n_max` | 3520 rpm | Limiter during launch |
| `c_lc_vs_max` | 20 km/h | Off above this speed |
| `c_lc_pvs_min` | 67.5 degrees | Pedal threshold |
| `c_lc_iga_ofs_ron98`, `c_lc_iga_ofs_e85` | 0 degrees | Ignition offset |
| `c_lc_af_target_ron98`, `c_lc_af_target_e85` | 13.0 / 8.7 | AFR target |

[xdf43x: c_lc_n_max, c_lc_vs_max, c_lc_pvs_min, c_lc_iga_ofs_ron98, c_lc_iga_ofs_e85, c_lc_af_target_ron98, c_lc_af_target_e85; bin: MS43_MS43X001_*]

- Set `c_lc_vs_max` a little below the first gear speed at `c_lc_n_max`. If the limiter holds too long after the launch, lower it. [wiki: MS43X Custom Firmware#Launch Control]
- Set `c_n_max_hys` and `c_n_max_hys_max` to 32 rpm for a steady limiter. The first ships at 32 (B30) or 0 (B25, B22), the second at 320 (B22: 800). These also act on the normal limiter. [wiki: MS43X Custom Firmware#Launch Control; bin: MS43_MS43X001_*]
- The wiki says "stationary", the item is a speed limit. With wheelspeed below `c_lc_vs_max` and the clutch down it also acts while rolling.
- No clutch switch signal, no launch control. Check `CSSTATE` in a log first, mainly after a gearbox swap.

Ignition or fuel cut? Launch, no lift shift and anti lag act through the engine speed limiter, so `c_conf_n_max` chooses for them too. [assumed: the wiki describes them as limiter set-points / watch injection time and ignition angle in a launch log] Fuel cut gives little boost. Ignition cut burns mixture in the manifold and turbine: more boost, much more exhaust heat, and unburnt fuel at the catalyst.

To build boost: ignition cut, offset -15 to -25 degrees, AFR near 12 to 12.5. Go in steps of 5 degrees and keep the hold under 3 to 4 s. [assumed: common practice, not from an MS43 source]

## No lift shift

Active when the clutch is pressed while moving with the pedal held down. [wiki: MS43X Custom Firmware#No Lift Shift]

| Item | Default | Meaning |
| --- | --- | --- |
| `c_nls_vs_min` | 20 km/h | Off below this speed |
| `c_nls_pvs_min` | 67.5 degrees | Pedal threshold |
| `c_nls_act_ofs_n_max` | 0 rpm | Limiter = rpm at activation + this |
| `c_nls_iga_ofs_ron98`, `c_nls_iga_ofs_e85` | -21 degrees | Ignition offset |
| `c_nls_af_target_ron98`, `c_nls_af_target_e85` | 13.0 / 8.7 | AFR target |

[xdf43x: c_nls_vs_min, c_nls_pvs_min, c_nls_act_ofs_n_max, c_nls_iga_ofs_ron98, c_nls_iga_ofs_e85, c_nls_af_target_ron98, c_nls_af_target_e85; bin: MS43_MS43X001_*]

- The offset may be negative: -500 lets rpm fall towards the next gear. The best value is the rpm drop of the shift, with the loss of time for the shift in mind.
- Keep `c_nls_vs_min` at or above `c_lc_vs_max`, so that the two never overlap.
- A changelog entry adds an option to switch it with the cruise button. The definition and the wiki list only 0 and 1. [wiki: MS43X Changelogs#Beta 26 – Where's That Pressure Coming From edition; xdf43x: c_conf_nls] [assumed: value 2 by analogy with launch control / test at standstill in a log]
- Clutch switch position matters: a switch that closes late lets rpm flare before the function acts.

## Rolling anti lag

Hold the cruise "-" button with the pedal above the threshold. The engine holds the rpm of that moment and builds boost. Release to go. [wiki: MS43X Custom Firmware#Rolling Anti Lag]

| Item | Default |
| --- | --- |
| `c_ral_pvs_min` | 67.5 degrees |
| `c_ral_act_ofs_n_max` | 0 rpm |
| `c_ral_iga_ofs_ron98`, `c_ral_iga_ofs_e85` | -21 degrees |
| `c_ral_af_target_ron98`, `c_ral_af_target_e85` | 13.0 / 8.7 |

[xdf43x: c_ral_*; bin: MS43_MS43X001_*]

- `c_ral_iga_ofs_ron98` is described as "no lift shift" in the definition and the wiki. It belongs to anti lag by name and category. [xdf43x: c_ral_iga_ofs_ron98; wiki: MS43X Custom Firmware#Rolling Anti Lag]
- Needs working cruise control buttons. The log has only one channel for cruise control on or off (CRUSWISTATE) and none for the "-" button. Test at low rpm: the limiter must hold while the button is pressed. [adx43x: CRUSWISTATE] [assumed: channel title only / press "-" and watch the log]

## MIL as warning light

| Item | Event |
| --- | --- |
| `lv_mil_ind_knk_lv_1` | Light knock |
| `lv_mil_ind_knk_lv_2` | Heavy knock |
| `lv_mil_ind_ff_err` | Flex fuel sensor fault |
| `lv_mil_ind_ob_prot` | Overboost protection active |
| `c_t_min_mil_ind` | Shortest light time, default 1 s, step 0.01 s |

[xdf43x: lv_mil_ind_*, c_t_min_mil_ind; bin: MS43_MS43X001_*]

The four events are bits of one 16-bit word at 0x707D0 (masks 1, 2, 4, 8), all 0 as shipped. Edit them as flags. [xdf43x: lv_mil_ind_*]

Use heavy knock and overboost for a race car. Light knock fires too often on a noisy engine until the knock thresholds are set. See [ignition.md](ignition.md).

## M cluster lights

For clusters of the M3 and M5 with shift lights. [wiki: MS43X Custom Firmware#M Cluster Shift Lights]

| Item | Default | Meaning |
| --- | --- | --- |
| `id_icl_seg__toil` | 7 segments at 55 C, down to 1 at 85 C | Moving red line by oil temperature |
| `id_icl_seg__n` | 0 at 5984 rpm to 7 at 6400 rpm | Shift lights by rpm |
| `id_icl_sup_n__toil` | 4000 rpm at 55 C, 5984 from 75 to 85 C, 4000 at 120 C | Flash point |
| `c_icl_sup_frq` | 5 Hz | Flash rate |

[xdf43x: id_icl_seg__toil, id_icl_seg__n, id_icl_sup_n__toil, c_icl_sup_frq; bin: MS43_MS43X001_*]

- `id_icl_seg__toil` has 7 segments again at 120 C: a hot oil warning.
- An E39 M cluster has four segments. **A higher number switches all of them off.** Limit both tables to 4. [wiki: MS43X Custom Firmware#M Cluster Shift Lights]
- Move the rpm axis `ldp_icl_seg__n` when you move the limiter.

## Radiator fan by intake temperature

`ip_n_ecf_tia__tia`: lowest stage of the electric fan over intake air temperature, 9.75 to 60 C. All 0 = off. Meant for a water-cooled intercooler at standstill. [xdf43x: ip_n_ecf_tia__tia; wiki: MS43X Custom Firmware#Electric Cooling Fan; bin: MS43_MS43X001_*]

- It only helps when the intake temperature sensor sits after the intercooler. With the sensor in the MAF it measures air before the turbo.
- Only acts on the electric fan. A car with a viscous main fan gains only its auxiliary fan.

## Forced lambda sensor layout

`c_conf_cat` has two new values: 5 = single bank, only a pre-cat sensor; 6 = twin bank, only pre-cat sensors. They skip the automatic learning. Images ship with 4 (US: 3). For a car without rear sensors set 6. [xdf43x: c_conf_cat; bin: MS43_MS43X001_*; wiki: MS43X Changelogs#Beta 24 – Schrödinger’s Cat edition] More: [lambda.md](lambda.md).

## What a log shows

| Channel | Read it as |
| --- | --- |
| `MAPREQ` against `MAP` | Boost error. MAPREQ is stored in steps of 2.12 kPa, so small stairs are normal |
| `BCDC` | Duty. At `c_bc_pwm_max` with MAP below MAPREQ: turbo, leak or spring limit, not a gain problem |
| `BCDC` swings with MAP about half a cycle late | P or I too high, or the pilot far off |
| `OBPROTSTATE` = 1 | Injectors off. TIBANK1 falls to 0 and the wideband goes full lean: not a fuel pump fault |
| `FFBLEND`, `FFERRSTATE` | Blend percent; the fault state means the substitutes are used |
| `AFTARGET` = 13.0 with the clutch down | Launch, no lift shift or anti lag is active |
| `IGAAVG` drops by the set offset | The same |
| `CRUSWISTATE` | "Cruise Control" on or off. Use it for launch mode 2. It does not prove the "+" and "-" buttons |

[adx43x: MAPREQ, MAP, BCDC, OBPROTSTATE, TIBANK1, FFBLEND, FFERRSTATE, AFTARGET, IGAAVG, CRUSWISTATE, CSSTATE]

`MAPREQ` is 0 while the boost controller is off. [wiki: MS43X Changelogs#Beta 16 - Whack-a-Bug edition]

## Flaws to look for

- `c_conf_bc` = 2 with the default pilot, target and PID tables.
- `c_ob_thr_ron98` at 199.5 kPa on a car with a 150 kPa target: 50 kPa of free overshoot.
- `c_ob_thr_ron98` above `c_map_max_diag`, or above the range of the sensor.
- `ip_bc_map_req_*` above the last point of `ldpm_ve_map`.
- `c_conf_ff` = 1 with factor tables at 0, or `ip_ff__v_ff` ending in 0 %.
- E85 blend above 0 while `ip_iga_e85_pl__n__maf` is a copy: safe for spark, but no gain.
- `c_conf_ff` = 0 and one substitute left at 1.0 from an earlier test.
- Launch control with `c_conf_n_max` = 0 and a complaint of no boost at the line.
- `c_n_max_hys_max` 800 in files that started from the B22 image.
- `id_icl_seg__n` with 7 segments on an E39 cluster.
