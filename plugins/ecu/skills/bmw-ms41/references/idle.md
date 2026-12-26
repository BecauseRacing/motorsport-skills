# BMW MS41: idle, dashpot and anti-jerk

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What sets idle air
- Target speed
- Valve pre-control
- A/C and gear engagement
- Speed controller
- Spark and fuel at idle
- Learning
- Entering idle: closed throttle, intercept, dashpot
- Anti-jerk
- Starting
- Faults
- What a log shows
- Tuning order
- Flaws to look for

MS41 has a cable throttle. Idle air comes through the idle air control valve (IACV, two-winding rotary valve) and past the closed throttle plate. [train: 11] Values are from one image per family; ID60-328i and ID60-528i differ here and are listed apart. ID43 and ID85: items in the definition, no image, untested.

## What sets idle air

Valve duty = pre-control by coolant + throttle and rpm map + A/C and gear terms + catalyst heating terms + controller (P, I, D) + learned value + dashpot. The sum is then corrected for battery voltage (`ip_fac_isapwm_vb__vb`, "IACV - Latency") and put through the valve curve (`ip_isapwm_cor_isa__isapwm_mmv`, "IACV - PWM", 5 to 95 %). [assumed: the order of the sum; the parts are named in the definitions / log duty and controller terms] [xdf: ip_isapwm_cor_isa__isapwm_mmv, ip_fac_isapwm_vb__vb]

## Target speed

Four tables over coolant (-30, -10, 10, 30, 60, 90 C). The wiki lists them without the `__tco` ending. [wiki: Siemens MS41#Idlespeed]

| Item | ID41 | ID59, ID60-328i | ID60-528i | ID42 | ID12 |
|---|---|---|---|---|---|
| `ip_n_sp_is__tco` ("Nominal Idle Speed"), -30 / 30 / 60 / 90 C | 1120 / 780 / 720 / 700 | same | 1120 / 785 / 755 / 750 | 1120 / 820 / 755 / 750 | 1160 / 800 / 720 / 700 |
| `ip_acin_n_sp_is__tco` ("Nominal Idle Speed (A/C on)"), A/C on, 60 / 90 C | 750 / 740 | 720 / 700 | 785 / 780 | 785 / 780 | 760 / 740 |
| `ip_dri_n_sp_is__tco` ("Nominal Idle Speed (A/T in Drive)"), automatic in Drive | 690 / 680 | 690 / 680 | 750 / 750 | 750 / 750 | 700 / 680 |
| `ip_dri_acin_n_sp_is__tco` ("Nominal Idle Speed (A/T in Drive and A/C on)"), both | 725 / 720 | 690 / 680 | 780 / 780 | 780 / 780 | 720 / 720 |

[bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]

- ID59 and ID60-328i do not raise idle with the A/C on. [bin: ID59, ID60-328i]
- A floor by battery voltage sits above the target: `id_n_sp_min_vb__vb_mmv` ("Idle Speed Target - Floor (M/T or Neutral) (new)") 780 rpm at 10 V, else 700; in Drive `id_dri_n_sp_min_vb__vb_mmv` ("Idle Speed Target - Floor (A/T in Drive) (new)") 760 and 680. ID12 holds 700 and 680 at any voltage. A target below 700 has no effect until the floor is lowered too. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] [assumed: floor means the higher value wins / set 650 and log the target]
- Adders: `c_n_sp_add_ch` ("CH - Idle Speed Target Offset (new)") 20 rpm during catalyst heating, `ip_n_sp_add_ch_2__tco_st` ("CH 2 - Idle Speed Target Increase (M/T or Neutral) (new)") for the second function. [wiki: Siemens MS41#Idlespeed] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- The target moves at `c_n_sp_lgrd_is` ("Idle Speed - Target Rise Rate (new)") 0.25 rpm per 10 ms, 25 rpm per second. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- A tester can store an offset above 84.75 C coolant (`c_n_sp_add_max_sif` ("K-Line - Idle Speed Offset Max. (new)"): 80 in ID41, 1 in ID59 and ID60, 100 in ID42 and ID12). If idle is higher than every table says, look for a stored offset. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## Valve pre-control

One table per target table, same axis. Change a pair together. If the target moves and the duty does not, the controller has to supply the difference and runs into its limit. [wiki: Siemens MS41#Idlespeed]

| Target | Duty | ID41 | ID59, ID60-328i | ID60-528i | ID42 | ID12 |
|---|---|---|---|---|---|---|
| `ip_n_sp_is__tco` | `ip_isapwm__tco` ("IACV - ECT (M/T or A/T in Neutral)") | 14.1 | 14.1 | 15.2 | 14.1 | 12.1 |
| `ip_acin_n_sp_is__tco` | `ip_isapwm_acin__tco` ("IACV - ECT (M/T or A/T in Neutral and AC on)") | 14.8 | 14.1 | 16.4 | 16.4 | 12.9 |
| `ip_dri_n_sp_is__tco` | `ip_isapwm_dri__tco` ("IACV - ECT (A/T in Drive)") | 19.9 | 19.9 | 23.0 | 23.0 | 17.6 |
| `ip_dri_acin_n_sp_is__tco` | `ip_isapwm_dri_acin__tco` ("IACV - ECT (A/T in Drive and AC on)") | 20.7 | 19.9 | 25.0 | 25.0 | 18.75 |

Percent at 90 C. At -30 C: 71 to 73 in neutral, 85 to 90 in Drive. [bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]

- The ID60 pair is a ready example of the step for 50 rpm at 90 C: 700 to 750 rpm with 14.1 to 15.2 %. [bin: ID60-328i, ID60-528i]
- `ip_isapwm_pvs__n__pvs_av` ("IACV - TPS") adds duty by rpm and throttle: near zero or negative at idle speed, 60 to 72 % at 4192 and 5216 rpm with the throttle closed (ID12 40 to 60 %). It keeps air flowing on overrun and is the first place to look when the engine hangs or burbles on a lift. [bin: ID41-328i, ID12-M3]
- During catalyst heating a twin map is used, `ip_isapwm_pvs_ch__n__pvs_av` ("CH - IACV - TPS (new)"). Edit both. [xdf: ip_isapwm_pvs_ch__n__pvs_av]
- Raised targets are also covered by `ip_isapwm_n_sp__n__n_sp_dif` ("IACV - Raised Idle Target Correction (vs RPM/Target Difference) (new)"), 0 to 1.6 % for 10 to 120 rpm. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## A/C and gear engagement

- A/C air: `ip_isapwm_accin__tq_accin_can__tia` ("IACV - AC Compressor Pre-control (vs AC Pressure/IAT) (new)") (lambda variant) and `ip_isapwm_accin_cat_var__tq_accin_can__tia` ("IACV - AC Compressor Pre-control (vs AC Pressure/IAT) (No Lambda) (new)") (variant without lambda control), scaled by `ip_isapwm_accin_n_maf__n__pq` ("IACV - AC Compressor Pre-control Scale (vs RPM/Load) (new)") and `ip_isapwm_accin_n_maf_cat_var__n__pq`.
- Not every family has both: the ID59 definition has only the one without lambda control, ID12 only the lambda one. [dio: ID59/IACV - AC Compressor Pre-control*, ID12/IACV - AC Compressor Pre-control*]
- Values: 2.7 to 4.7 % (ID41), 3.5 to 5.5 % (ID59, ID60-328i, ID42; the ID42 table without lambda control up to 5.9 %), 3.1 to 8.2 % rising with the pressure level (ID60-528i), and only level 4 at 3.9 % (ID12). [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID60-528i, ID12-M3]
- With the A/C clutch removed these terms do nothing. With an electric or other compressor that uses the request line they still act.
- Drive engagement is ramped: up 0.1 % per 10 ms cold to 0.59 % warm, down 0.49 to 4.5 % (`ip_isapwm_dri_lgrd_inc__tco` ("IACV - Drive Engage Ramp Up (vs ECT) (new)"), `ip_isapwm_dri_lgrd_dec__tco` ("IACV - Drive Engage Ramp Down (vs ECT) (new)")). [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## Speed controller

Error = target minus actual, so positive means the engine is too slow and the output is positive. [assumed: from the signs in the tables]

| Item | ID41, ID59, ID60 | ID42 | ID12 |
|---|---|---|---|
| P `ip_isapwm_p_is__n_dif_cor` ("ISR - Proportional"), % | -7.4 to +8.2 | -7.4 to +4.3 | -0.8 to +1.95 |
| P dead band, rpm | -20 to +20 | -20 to +20 | -60 to +40 |
| I limits standing `c_isapwm_i_min_is` ("ISR - Minimum Integral Limit (Vehicle Stopped)"), `c_isapwm_i_max_is` ("ISR - Maximum Integral Limit (Vehicle Stopped)"), % | -10, +24 | -10, +16 | -10, +16 |
| I limits moving `c_isapwm_vs_i_min_is` ("ISR - Minimum Integral Limit (Vehicle Moving)"), `c_isapwm_vs_i_max_is` ("ISR - Maximum Integral Limit (Vehicle Moving)"), % | +0.8, +2.0 | +0.6, +1.25 | -1.0, +7.2 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- Two integrator tables: `ip_isapwm_pos_i_is__n_dif_cor` ("ISR - Integral - Converging") while the error shrinks, `ip_isapwm_neg_i_is__n_dif_cor` ("ISR - Integral - Diverging") while it grows. The second is the stronger one near idle. [bin: ID41-328i]
- The names hold for all, the strengths do not: in ID12 the converging table is the stronger one from +120 rpm (0.15 against 0.05 % per 40 ms). [bin: ID12-M3]
- D: `ip_isapwm_d_is__n_grd` ("ISR - Derivative"), up to 3.5 % (ID12 5.1 %) in the first cell, 0 in the last. The axis is read in two ways. Diolum prints 1600 to 3488 rpm/s, Rustle subtracts 128 first, which gives -2496 to -608. [dio: ID41/ISR - Derivative] [rr: ID41/ISR - Derivative] Rustle's reading makes sense: most air for the fastest fall. Use it when you move an axis point. [assumed: a derivative that vanishes at fast change is no use / log a stall with the first cell changed] [bin: ID41-328i, ID12-M3]
- A coolant weight, `ip_isapwm_tco_fac_is__tco` ("ISR - Aggression - ECT Compensation"), runs from 1.25 at -30 C to 0.75 at 90 C. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- Hunting on a big injector or big cam engine: first fuel and the pre-control, then the diverging I table, then P. A slow wave (over 2 s) points to I, a fast one to P, spark or fuel.
- While rolling, the integrator may only stay in a narrow band. A car that idles well at standstill but dips while coasting to a stop needs pre-control or dashpot, not a stronger I.

## Spark and fuel at idle

- The controller also moves spark: `ip_iga_n_dif_is__n_dif_cor` ("Ignition Timing - Idle - ISR Correction 2 (vs RPM Error) (new)") -22.5 to +15 degrees (ID12 -7.1 to +6), times `ip_iga_fac_is__tco` ("Ignition Timing - Idle - ISR Correction Weight (vs ECT) (new)") 0.5 (0.35 at -30 C). At 40 rpm too slow an ID41 adds 4.5 x 0.5 = 2.25 degrees. Base values are on [ignition.md](ignition.md). [bin: ID41-328i, ID12-M3]
- Spark is the fast part, the valve the slow one. If the base map is so high that extra spark adds no torque, idle loses its fast correction. Raise idle air, not base spark, on a lumpy cam.
- `ip_ti_is__n_dif_cor` ("Fuel Injection - Idle - ISR Correction (vs RPM Error) (new)") enriches when too slow: +15 % at 100 rpm in ID41, ID59 and ID60; 6 % at 120 rpm in ID42; in ID12 5 % at 100 and 14 % at 300 rpm. When too fast it leans by up to 6 %, in ID12 not at all. With injectors that are badly scaled at low pulse width this feeds a hunt. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

## Learning

- Learned range `c_isapwm_min_ad_is` ("Idle Air Adaptation - Lower Limit (new)") -10 % to `c_isapwm_ad_max_is` ("Idle Air Adaptation - Upper Limit (new)") +7.5 % in all images. With the A/C on `c_isapwm_accin_min_ad_is` ("Idle Air Adaptation - Lower Limit (A/C on) (new)") -6 to `c_isapwm_accin_max_ad_is` ("Idle Air Adaptation - Upper Limit (A/C on) (new)") +8 %, ID60-528i -1.6 to +2.4 %. [bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]
- It learns with coolant between `c_tco_ad_min_is` ("Idle Air Adaptation - Min. ECT (new)") 81.75 and `c_tco_ad_max_is` ("Idle Air Adaptation - Max. ECT (new)") 110.25 C (ID12 83.25 to 105.75 C), with the A/C on from 62.25 C (ID12 90 C), and only while speed is steady within 60 rpm (`c_n_ad_dyw_is` ("Idle Air Adaptation - Settle Threshold (new)")). [xdf: c_n_ad_dyw_is] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] A thermostat that holds 80 C stops idle learning with the A/C off.
- After a change to idle tables clear the adaptations and let it relearn at 85 to 95 C, all loads off.
- Read the learned value first: near +7.5 % the engine lacks air (dirty valve, throttle stop closed too far, pre-control low); near -10 % it has an air leak or a throttle plate open too far.

## Entering idle: closed throttle, intercept, dashpot

- Closed throttle is below `c_thr_is` ("Detection - Closed Throttle") 1.875 degrees. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] [rr: ID41/Detection - Closed Throttle] Check that the sensor on another throttle body reads below it at rest.
- Intercept: with the throttle closed, rpm below `c_n_max_stall` ("Intercept - RPM") 1248 (ID12 2240) and falling faster than `c_n_grd_isapwm_i_add` ("Detection - Rapid Engine Speed Drop") -928 rpm/s (ID12 -704), the integrator gets a kick of `c_isapwm_add_i` ("Rapid Engine Speed Drop - Integral Additive"): 0.6 %, ID42 0.35 %, ID12 1.5 %. [rr: ID41/Detection - Rapid Engine Speed Drop] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- With a light flywheel raise the intercept rpm and the kick toward the ID12 values before you raise idle speed.
- Dashpot: `ip_isapwm_dhp__n__pvs_av` ("Dashpot - Nominal") adds valve opening as the throttle closes. Largest cell 23 % (ID41, ID60), 34 % (ID59), 37 % (ID42), 13 % (ID12). Rustle notes it may need a change for a larger throttle body. [bin: ID41-328i, ID60-328i, ID59, ID42-alpina, ID12-M3] [rr: ID41/Dashpot - Nominal]
- It decays at `ip_isapwm_lgrd__n` ("Dashpot - Decay Limitation") 0.4 to 1.3 % per 40 ms in ID41 and ID60, up to 1.7 in ID59, 1.8 in ID42, 2.4 in ID12. Smaller is softer and hangs longer. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] [rr: ID41/Dashpot - Decay Limitation]
- `c_n_min_dhp` ("Dashpot - Min. RPM (new)") is 7008 rpm in all images but ID12, where it is 0. The XDF describes it as the speed above which fuel cut waits for the end of the dashpot: with 7008 fuel cut does not wait below that speed, in ID12 it always does. [assumed: plain reading of that text / log a lift from 4000 rpm in both] [xdf: c_n_min_dhp] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- Overrun fuel cut and its resume speed are on [limits.md](limits.md).

## Anti-jerk

After a fast throttle change the DME looks for driveline oscillation in the segment times and answers with short spark retard.

| Item | ID41, ID60 | ID59 | ID42 | ID12 |
|---|---|---|---|---|
| Retard `ip_iga_aj__n__maf` ("Ignition Timing - Anti-Jerk (new)"), strongest | -24.4 | -21.4 | -21.4 | -15 |
| Factor 2nd / next oscillation `c_fac_iga_aj_2` ("Anti-Jerk - Retard Factor (2nd Oscillation) (new)"), `c_fac_iga_aj_3` ("Anti-Jerk - Retard Factor (Next Oscillations) (new)") | 0.68 / 0.32 | 0.63 / 0.23 | 0.63 / 0.23 | 0.93 / 0.93 |
| Most interventions `c_sum_trig_aj` ("Anti-Jerk - Max. Detections (new)") | 4 | 4 | 3 | 3 |
| Coolant above `c_tco_min_aj` ("Anti-Jerk - Minimum ECT (new)") | 6.75 C | 6.75 C | 6.75 C | 60 C |
| Rpm `c_n_min_aj` ("Anti-Jerk - Minimum RPM (new)") to `c_n_max_aj` ("Anti-Jerk - Maximum RPM (new)") | 640-4800 | 640-4800 | 640-4800 | 640-3616 |
| Speed `c_vs_min_aj` ("Anti-Jerk - Minimum Vehicle Speed (new)") to `c_vs_max_aj` ("Anti-Jerk - Maximum Vehicle Speed (new)"), km/h | 6-132 | 6-132 | 6-132 | 6-60 |

[bin: ID41-328i, ID60-328i, ID59, ID42-alpina, ID12-M3]

- To switch it off, set `c_tco_min_aj` to about 142.5 C. [wiki: Siemens MS41#Anti-Jerk]
- To make it milder, scale `ip_iga_aj__n__maf`, or lower the top speed and rpm toward the ID12 values.
- Detection thresholds are `ip_t_seg_grd_st_1_aj__n__maf` ("Anti-Jerk - Detection Threshold (First Oscillation) (new)") (first) and `ip_t_seg_grd_st_2_aj__n__maf` ("Anti-Jerk - Detection Threshold (Next Oscillations) (new)") (next), negative, larger magnitude = less sensitive [assumed: a gradient threshold / count the interventions in a log]. In ID59 they have no load axis: 10 points over rpm. [dio: ID59/Anti-Jerk - Detection Threshold (First Oscillation) (new)]
- The throttle gradient titles are swapped against the XDF: `c_pvs_grd_min_aj` carries "TPS Gradient - Threshold (A/T in Drive) (new)" and `c_pvs_grd_min_dri_aj` the plain title, while the XDF describes the second as the one with Drive engaged. Follow the Siemens name [assumed: ID12 has 2988, never, in the second; under Diolum's titles that would switch anti-jerk off for every manual M3, although it has its own anti-jerk values / change one of them and log a tip-in]: 59 to 82 deg/s for manual or neutral, 328 for Drive, 2988 (never) in ID12. [xdf: c_pvs_grd_min_aj, c_pvs_grd_min_dri_aj] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- On boosted engines anti-jerk has been reported to add to transitional knock. The wiki prefers the tip-in knock retard ("tra_knk") over switching anti-jerk off. [wiki: Siemens MS41#Anti-Jerk] See [ignition.md](ignition.md).
- A stiffer clutch, solid mounts or a short diff change the oscillation. Stumbles of 0.1 s right after a gear change with spark 10 to 20 degrees low are anti-jerk, not misfire.

## Starting

- `ip_isapwm_fac_st__n__tco` ("IACV - Cranking") multiplies valve opening: about 4 at 80 rpm warm, 1.1 at 920 rpm. ID12 keeps 3.1 at 920 rpm and 90 C. [bin: ID41-328i, ID12-M3]
- The integrator starts at `ip_isapwm_ini_i_st__tco` ("ISR - Integral - Initial Value at Start (vs ECT) (new)"): 25 % at -30 C to 10 % at 90 C, ID12 24 to 7 %. [bin: ID41-328i, ID12-M3] Flare after start: lower this and the cranking factor at the matching coolant.
- After-start overshoot is also cut with spark: `ip_iga_ast__n_dif_cor` ("Ignition Timing - After-Start Overshoot Limit (vs RPM Error) (new)") -12.4 at 480 rpm too fast, ID42 and ID60-328i -18.4, ID60-528i -15; ID12 -12.4 at 320 rpm. [bin: ID41-328i, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

## Faults

- Codes 27 and 53 are the two windings of the valve. [xdf: c_abc_inc_isa_1, c_abc_inc_isa_2] [dio: ID41/DTC 27 - Debounce Step (new), ID41/DTC 53 - Debounce Step (new)] More on [dtc.md](dtc.md).
- With a valve fault the engine speed is limited by throttle: 1504, 3488, 6016 rpm. See [limits.md](limits.md).

## What a log shows

- One ID59 car: about 790 rpm at 30-31 C and 770 at 34 C within 50 s of the start, 715 at 65 C. [log: car-coldstart.csv, car-b1fixed.csv] Its notes give 704 at 80 C. [repo: jjshoots/e36cli/car/research/session3-coldstart.md] That follows the target table: 780 at 30 C, 720 at 60 C, 700 at 90 C. [bin: ID59]
- The logger channel "Idle Valve Pos" goes negative (-2.2 at warm idle), so it is a controller term and not the valve opening. [ldef: Idle Valve Pos] [log: car-b1fixed.csv]
- Log rpm, load, coolant, closed-throttle bit, lambda correction and spark together. Lambda correction that swings in step with rpm means fuel; steady lambda with swinging spark and rpm means the controller.

## Tuning order

1. No air leaks, throttle stop and sensor right, valve free, lambda near zero correction at idle.
2. Targets, floor and pre-control in pairs, for each gearbox and A/C state the car has.
3. Clear adaptation, warm up, read the learned value. Move `ip_isapwm__tco` by that amount and repeat until it is within 2 %.
4. Then intercept and dashpot with lifts from 2000 and 4000 rpm, clutch in and out.
5. Controller gains last.

## Flaws to look for

- Target raised, duty table left alone; or only the neutral table changed on an automatic car.
- Target set below 700 with the voltage floor unchanged.
- ID60-528i idle tables taken as "the ID60 values" for a 2.8, or the reverse.
- "TPS Gradient - Threshold (new)" edited for a manual car.
- Anti-jerk retard taken for knock retard, or for an ignition fault.
- Idle tuned with coolant below 82 C, where nothing is learned.
- Throttle stop screw used to set idle speed: the DME then learns to the lower limit.
- Advice about pedal maps or an electronic throttle: MS41 has none.
