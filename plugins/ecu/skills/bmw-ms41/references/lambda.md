# BMW MS41: lambda control and adaptation

Contents (read only the section you need):

- The sensor: high voltage is lean
- Number of sensors and lambda control off
- What happens without lambda control
- When closed loop starts
- The controller
- Adaptation
- Fuel system monitor
- Sensors after the catalyst
- Wideband
- Flaws to look for
- What a log shows

## The sensor: high voltage is lean

Holds for all families.

MS41 uses a titanium dioxide sensor. It changes its resistance and does not produce a voltage. The DME feeds 5 V. [train: 69]

| Mixture | MS41 titania | Zirconia (other cars) |
| --- | --- | --- |
| Lean | about 4.6 V | about 0.1 V |
| Rich | about 0.1 V | about 0.9 V |

[train: 69] [assumed: zirconia column, general knowledge]

- **The direction is opposite and the range is 0 to 5 V.** Rules of thumb such as "0.9 V under load is good" do not apply. At full load a healthy signal is low. High at full load is lean.
- A zirconia sensor cannot replace it. The DME would see 0.1 to 0.9 V, all of it "rich", and take fuel out down to the limit.
- An open circuit reads high, so it looks lean. On the ID59 car a dead bank 1 sensor stood at 4.87 to 4.90 V through throttle, cut and idle, with STFT at exactly 0. [log: car-revtest.csv]
- Working sensor on the same car: 0.51 to 4.80 V, swinging. [log: car-b1fixed.csv]
- The sensor needs 600 to 700 C and is heated by a pulsed heater. [train: 70]
- Bank 1 is cylinders 1 to 3, bank 2 cylinders 4 to 6. [train: 72] The 323i and Z3 have a single sensor before the catalyst. [train: 69]

Heater base duty is `ip_lshpwm__n__maf` ("O2 Sensor Heater - Base Duty (vs RPM/Load) (new)"), 0 at high load. [bin: ID60-328i] `c_vls_sp` is called setpoint of the downstream trim in the XDF and "O2 Sensor Heater - Signal Center Reference (new)" by Diolum. The value reads 5.39 V, more than the 5 V the sensor has, so scaling or meaning is not settled. Leave it. [xdf: c_vls_sp] [dio: ID60/O2 Sensor Heater - Signal Center Reference (new)] [bin: ID60-328i]

## Number of sensors and lambda control off

`Byte 6 - O2 Feedback`, calibration offset 0x0006, holds the variant. **The codes differ between the families**, so a value from one must not be written into another.

| Family | One sensor | Two sensors | No lambda control | In the image |
| --- | --- | --- | --- | --- |
| ID41, ID43 | 0x00 coded, 0x18 detected | 0x08 coded, 0x1C detected | 0x04 | 0x1C (ID41-328i) |
| ID59 | 0x00 or 0x0C | 0x08 or 0x14 | 0x04 | 0x08 |
| ID42, ID60, ID12, ID85 | 0x0C | 0x14 | none listed | 0x14 (all four images) |

[dio: ID41/Byte 6 - O2 Feedback, ID43/Byte 6 - O2 Feedback, ID59/Byte 6 - O2 Feedback, ID42/Byte 6 - O2 Feedback, ID60/Byte 6 - O2 Feedback, ID12/Byte 6 - O2 Feedback, ID85/Byte 6 - O2 Feedback] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- Add 0x20 for CAN monitoring in every family, for example 0x34 for two sensors with CAN. [dio: ID60/Byte 6 - O2 Feedback] Change only the lambda bits and keep this one.
- Diolum marks 0x0C (one sensor) as the stock value of ID42, ID60 and ID85, yet the ID42 and both ID60 images hold 0x14. "Stock" depends on the car: the 323i and Z3 have one front sensor. [dio: ID60/Byte 6 - O2 Feedback] [train: 69] Read the byte before you call it changed.
- Rustle's definition lists 0x18 for one sensor in ID59, where Diolum has 0x00 or 0x0C, and it lists the ID41 codes for ID42, where the image holds 0x14. Diolum fits the images. [rr: ID59/Byte 6 - O2 Feedback, ID42/Byte 6 - O2 Feedback] [bin: ID42-alpina]
- One sensor is meant for a turbo manifold with one collector. [rr: ID60/Byte 6 - O2 Feedback] Both banks then follow the sensor of bank 1 [assumed: confirm with a log, the controller of bank 2 moves with bank 1].

### Off in ID60 and ID12

Rustle's 256 KB definition has an item in the program: "O2 Feedback Disable (Experimental)", file offset 0x2E311 (ID60) and 0x2DF95 (ID12), 0x0C = on, 0x11 = off. Byte 6 must be set to 0x04 as well. [rr: ID60/O2 Feedback Disable (Experimental), ID12/O2 Feedback Disable (Experimental)] The images hold 0x0C there. [bin: ID60-328i, ID60-528i, ID12-M3] The author calls it experimental, no source reports a result, and the offset belongs to program versions 096000 and 091202 only [assumed: other addresses move between versions, see [load.md](load.md)].

Nothing similar is published for ID42 and ID85.

Open loop without that patch, in every family: set six limits to 0. `c_lam_min` ("Lambda Integrator - Minimum Limit"), `c_lam_max` ("Lambda Integrator - Maximum Limit"), `c_ti_ad_fac_min` ("Adaptation Multiplicative - Minimum Limit"), `c_ti_ad_fac_max` ("Adaptation Multiplicative - Maximum Limit"), `c_ti_ad_add_min` ("Adaptation Additive - Minimum Limit"), `c_ti_ad_add_max` ("Adaptation Additive - Maximum Limit"). The controller then runs without effect. [assumed: follows from the items' purpose / check that the controller stays 0] What is stored in the adaptation from before may still act until it is reset.

## What happens without lambda control

A second set of tables exists for cars without catalyst (Siemens "cat_var", German KATV; Diolum "(No Lambda)"). It is used when no lambda control is coded or no sensor is detected. [wiki: Siemens MS41#Catalyst Preparation Mode]

| Table | ID41, ID43, ID42, ID60, ID85 | ID59 | ID12 |
| --- | --- | --- | --- |
| `ip_ti_cat_var__n__maf` ("Fuel Injection - Enleanment (No Lambda) (new)") | yes | yes | yes |
| `ip_fac_ti_cat_var__tco` ("Fuel Injection - Enleanment Weight (No Lambda) (vs ECT) (new)") | yes | yes | yes |
| `ip_igab_cat_var__n__maf` ("Ignition Timing - Base 2") | yes | no | no |
| `ip_iga_max_knk_cat_var__n__maf` ("Max. Knock Retard") | yes | no | no |
| `ip_iga_maf_n_cat_var__n__maf` ("Ignition Timing - Base - ECT/IAT Compensation - Nominal (No Lambda) (new)") | yes | no, shares the normal table (0x0F12) | no |
| `ip_iga_ch_cat_var__n__maf` ("CH - Ignition Timing (Part Load) (No Lambda) (new)") | yes | no | no |
| `ip_cppwm_min_cat_var__n__maf` ("Canister Purge - Min. Duty (vs RPM/Load) (No Lambda) (new)") | yes | yes | no |
| `c_n_min_fl_cat_var` ("Full Load Detection - Min. RPM (No Lambda) (new)") | yes | no | no |
| `c_maf_min_ivvt_cat_var` ("VANOS - Min. Load Offset (No Lambda) (new)") | yes | no | no |

[dio: */*No Lambda*, ID41/Ignition Timing - Base 2, ID43/Ignition Timing - Base 2, ID42/Ignition Timing - Base 2, ID60/Ignition Timing - Base 2, ID85/Ignition Timing - Base 2, ID41/Max. Knock Retard, ID43/Max. Knock Retard, ID42/Max. Knock Retard, ID60/Max. Knock Retard, ID85/Max. Knock Retard]

What follows:

- ID41, ID43: the byte selects the set. With 0x04 the engine ignites from "Ignition Timing - Base 2" [assumed: from byte state and table names]. A tune that edits only "Ignition Timing - Base" then has no effect.
- ID59 has the code but only one base ignition map and one heat correction table: both titles of the heat correction point at 0x0F12, so one edit serves both variants. [dio: ID59/Ignition Timing - Base - ECT/IAT Compensation*]
- ID42, ID60, ID85 have the tables. Diolum lists no code that selects them. Rustle has 0x04 for ID60, with the program patch above, and for ID42 among the ID41 codes, which do not fit the ID42 image. For ID85 nothing is published. ID12 has almost none of them.
- **Edit both sets alike** wherever both exist. If a sensor fault can select the second set, the engine must not fall back to stock timing at new load. Rustle suspects that the DME also changes to Base 2 on sensor heater or catalyst trouble, with a question mark. [rr: ID41/Ignition Timing - Base 2] See [ignition.md](ignition.md).

The enleanment map is the same in all six images: 0.05 between 174 and 376 mg/stroke (425 from 2816 rpm), 1120 to 6496 rpm, 0 elsewhere. Its weight is 0.625 at 65 C and 1.0 at 84.75 C. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] So with lambda control off, cruise runs 5 % lean on purpose. Set the map to 0 if you want the base map to be what you measure.

`c_tco_cat_var` ("K-Line - CO Adjust Min. ECT (new)") is 84.75 C: the manual mixture setting for these cars works from there. [xdf: c_tco_cat_var] [bin: ID60-328i]

## When closed loop starts

Holds for all families. Coolant limits depend on the coolant temperature at start.

| Item | ID41, ID59 | ID42 | ID60 | ID12 |
| --- | --- | --- | --- | --- |
| `id_lam_tco_min_is__tco_st` ("Closed Loop - Minimum Coolant Temperature - Idle"), C | 51.75 to 54 | 38.25 to 60 | 39.75 to 45 | 39.75 to 50.25 |
| `id_lam_tco_min__tco_st` ("Closed Loop - Minimum Coolant Temperature - Above Idle"), C | 53.25 to 54.75 | 38.25 to 60 | 45 | 38.25 to 45 |
| `c_lam_n_min` ("Closed Loop - Minimum RPM") | 416 | 416 | 416 | 640 |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]

- Measured on the ID59 car: closed loop between 53.6 and 59.6 C, as the table says. [repo: jjshoots/e36cli/car/research/session3-coldstart.md]
- Full load enrichment ends closed loop. See [fuel.md](fuel.md) for its trigger, which is throttle angle.
- A boosted engine stays in closed loop at lambda 1 until the throttle passes that angle, unless catalyst protection enriches first.

## The controller

Holds for all families.

The DME follows the highest and lowest voltage of each sensor and places its switching thresholds between them, so an aged sensor with a smaller swing still works. [assumed: from the names of `c_vls_fac_rich` ("Lambda - Detection Band Factor Upper (new)"), `c_vls_fac_lean` ("Lambda - Detection Band Factor Lower (new)"), `c_vls_mmv_hys` ("Lambda Tracker - Band Offset (new)") and the "Lambda Tracker" items] Swing below about 1.0 V counts as too small: `c_vls_dif_max_min_diag` ("Lambda - Min. Detection Band Width (new)") is 0.996 V. [bin: ID60-328i]

| Item | Value | What it does |
| --- | --- | --- |
| `c_lam_min`, `c_lam_max` ("Lambda Integrator - Minimum Limit", "Lambda Integrator - Maximum Limit") | -28 / +28 % | end of STFT |
| `c_lam_ini_max` ("Lambda - Controller Reset Value (new)") | 25 % | |
| `ip_lam_pos_p__n__maf`, `ip_lam_neg_p__n__maf` ("STFT - Pos P (new)", "STFT - Neg P (new)") | 8x8, up to 0.29 (ID12 0.40) | jump at each switch |
| `ip_lam_pos_i__n__maf`, `ip_lam_neg_i__n__maf` ("STFT - Pos I (new)", "STFT - Neg I (new)") | 8x8, up to 0.21 (ID42 0.26) | ramp between switches |
| `ip_fac_lam_pu__tco` ("STFT - Overrun Slowdown Factor (vs ECT) (new)") | 0.13 to 0.33 (ID42 0.42) | slower after a quick lift |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- At idle fixed P and I values replace the maps: `c_lam_pos_i_is` and its three relatives in ID41 and ID43, "Lambda PI - Idle Fixed I (Pos) (new)" and relatives in the others. [dio: ID41/Lambda PI - Fixed*, ID60/Lambda PI - Idle Fixed*]
- The load axes of the maps end at 523 mg/stroke (ID42 512). [bin: ID60-328i, ID42-alpina]
- If the sensors move further from the engine (long headers, turbo), the answer comes later and STFT starts to swing slowly and wide. Reduce I first, in the low rpm cells.
- Average mixture moves with the difference between the P values: more positive P than negative P is richer [assumed: positive P is the jump that adds fuel / watch the mean trim or a wideband at steady load].

## Adaptation

Holds for all families. There are two learned values per bank.

| | Additive | Multiplicative |
| --- | --- | --- |
| Works on | ms, felt at idle | percent, felt everywhere |
| Limits | `c_ti_ad_add_min`, `c_ti_ad_add_max`: -0.50 / +0.50 ms | `c_ti_ad_fac_min`, `c_ti_ad_fac_max`: -8 / +12 % |
| Learned | below 820 rpm (`c_n_ti_ad_add_max` ("Additive Fuel Learning - Maximum RPM (new)")) and below 223 mg/stroke (`c_maf_ti_ad_add_max` ("Additive Fuel Learning - Maximum Load"); ID12 169) | above 1250 rpm (`c_n_ti_ad_fac_min` ("Multiplicative Fuel Learning - Minimum RPM"); ID12 1500) and above 234 mg/stroke (`c_maf_ti_ad_fac_min` ("Multiplicative Fuel Learning - Minimum Load")) |
| Points to | air leak, dead time | sensor curve, fuel pressure, injector factor |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- ID12-M3 has `c_maf_ti_ad_fac_min` at 1002 mg/stroke, which would never be reached. The family has another item, "Multiplicative Fuel Learning - Minimum Load (above Min. RPM) (new)", at 103.5 mg/stroke. That one is the working limit [assumed: Rustle's definition puts the learning load at that address too]. [bin: ID12-M3] [dio: ID12/Multiplicative Fuel Learning - Minimum Load (above Min. RPM) (new)]
- Learning needs `c_tco_ti_ad_min` ("Adaptive Fuel Learning - Minimum ECT") 72 C (ID42, ID12 80.25), intake air below `c_tia_ti_ad_max` ("Adaptive Fuel Learning - Maximum IAT") 80.25 C, air below `c_maf_ti_ad_max` ("Adaptive Fuel Learning - Maximum MAF") 250 kg/h, and at least 5 switches of the sensor (`c_lam_p_sum_ad` ("Lambda - Adaptation Min. Switch Count (new)"); ID12 4). [bin: ID60-328i, ID42-alpina, ID12-M3]
- Learning speed: `c_ti_ad_cor_crlc_is` ("Lambda - Adaptation Step (Idle) (new)") 0.10 at idle, `c_ti_ad_cor_crlc` ("Lambda - Adaptation Step (Part Load) (new)") 0.02 at part load. [bin: ID60-328i] The multiplicative value needs much longer than the additive one; drive steadily for minutes before you read it.
- 250 kg/h is reached at about 2700 rpm with 515 mg/stroke. High load is never learned, but what was learned below **is applied there too**. [wiki: Siemens MS41#Injection]
- Learning while the tank vent is open has the step 0 (`c_ti_ad_cor_crlc_cp` ("Lambda - Adaptation Step (Purge Active) (new)")), so purge does not spoil the trims. [xdf: c_ti_ad_cor_crlc_cp] [bin: ID60-328i]
- Below operating temperature the learned values are weighted: `ip_ti_ad_fac__tco__ti_ad_fac` ("Adaptation Multiplicative - Warm-up Compensation"), `ip_ti_ad_add__tco_ti_ad_add` ("Adaptation Additive - Warm-up Compensation"), 0.35 when cold to 1.0. [bin: ID60-328i] On the ID59 car +12 % learned counted as +10.9 % at 30 C. [log: car-coldstart.csv]
- Adaptation and controller add up: total factor = 1 + adaptation + controller, measured on the ID59 car, see [log-channels.md](log-channels.md).
- Positive means the DME adds fuel. [train: 80]
- With a limit of 12 %, a base map more than about 40 % lean (28 + 12) cannot be corrected at all (total factor 1.40), and full load, where only the learned part works, is lean from 12 % on.

For tuning: reset the adaptations after each change of base map, injectors or sensor curve. If you prefer trims that stay at 0 during mapping, set the six limits listed under "Number of sensors and lambda control off" to 0 and restore them afterwards. With only the four adaptation limits at 0 the controller still moves.

## Fuel system monitor

Holds for ID42, ID60, ID12 and ID85 only. It stores a fault when the correction stays too large.

| Title | ID60, ID12 | ID42 |
| --- | --- | --- |
| "Fuel System Monitor - Lean Limit (new)" | 20 % | 30 % |
| "Fuel System Monitor - Rich Limit (new)" | -20 % | -31 % |
| "Fuel System Monitor - Min Load (new)" | 125 mg/stroke | 201.5 |
| "Fuel System Monitor - Min RPM (new)" | 992 | 2496 |
| "Fuel System Monitor - Lean Count Limit (new)" | 4950 | 50000 |

[bin: ID60-328i, ID60-528i, ID12-M3, ID42-alpina]

The ID42 image is set so that it hardly ever trips. Codes: [dtc.md](dtc.md).

## Sensors after the catalyst

| | ID41, ID43, ID59 | ID42, ID12 | ID60, ID85 |
| --- | --- | --- | --- |
| Rear sensor heater and circuit check | no | yes | yes |
| Catalyst monitor | no | yes | yes |
| Fuel trim from the rear sensor ("Post-Cat Trim - ...") | no | no | yes |
| Short enrichment after overrun ("Lambda Rich Bias - ...") | no | no | yes |

[dio: ID42/Rear O2*, ID12/Rear O2*, ID60/Rear O2*, ID60/Post-Cat Trim*, ID85/Post-Cat Trim*, ID60/Lambda Rich Bias*, ID42/Catalyst Monitor*]

- A healthy rear signal is steady at 3.5 to 4.6 V. If it swings like the front one, the catalyst no longer stores oxygen. [train: 71]
- The post-cat trim shifts the switching delay of the front control: "Post-Cat Trim - Max. Value (new)" 0.6 s, a step each 40 s, only in a load and rpm window. [bin: ID60-328i] Without a catalyst it learns from a meaningless signal. Set the maximum to 0 [assumed: a zero limit stops it].
- After overrun ID60 runs richer for a while to empty the catalyst, until the rear sensor falls below 1.99 V ("Lambda Rich Bias - Rear O2 End Threshold (new)"). [bin: ID60-328i] With a rear sensor removed that end never comes and the air mass limit has to end it [assumed].
- Without rear sensors: nothing to do in ID41, ID43, ID59. In ID42, ID60, ID12, ID85 set "DTC 77 (P0136) - Debounce Step (new)" (circuit) and "DTC 79 (P0141) - Debounce Step (new)" (heater) to 0, each for both banks, and leave the front ones. "DTC 225 - Debounce Step (new)" (catalyst) is 0 already in the images. [bin: ID42-alpina, ID60-328i, ID12-M3] ID60 and ID85 also need "Post-Cat Trim - Max. Value (new)" at 0. [dio: ID42/DTC 77*, ID60/DTC 79*, ID12/DTC 225*, ID85/Post-Cat Trim - Max. Value (new)] See [dtc.md](dtc.md#switching-a-code-off).

## Wideband

Holds for all families.

- MS41 cannot control on a wideband signal. No item takes a lambda target or a linear curve.
- A controller with a narrowband output for zirconia (0.1 V lean, 0.9 V rich) does not fit. It must give high = lean, low = rich, over a few volts, and switch at lambda 1. If its output is programmable, 4.5 V lean to 0.5 V rich with a steep step works in principle [assumed: from the sensor's levels / test STFT direction at idle first].
- To log it through a rear sensor input, widen the circuit limits to 0 and 5 V, so the DME does not store a fault: "Rear O2 Sensor Circuit - Low Voltage Limit (new)" and "Rear O2 Sensor Circuit - High Voltage Limit (new)", stock 0.059 and 4.961 V. [rr: ID12/Downstream O2 Sensor Minimum Voltage, ID12/Downstream O2 Sensor Maximum Voltage] [bin: ID12-M3] Then turn off catalyst monitor and post-cat trim, because they read the same input. The input has a pull-up for titania, so check the logged voltage against the controller's display at two points.
- ID41, ID43 and ID59 have no rear items. Log the wideband in a separate logger and line it up by rpm.

### A gauge that shows AFR

    lambda = gauge AFR / stoichiometric value set in the gauge

- This holds whatever fuel is in the tank. The sensor measures lambda, the gauge only multiplies it by its own setting. [assumed: from the sensor principle / set the gauge to lambda and compare]
- So never divide by the value of the fuel, unless the gauge is set to it. Example: the gauge is set to 14.7, the tank holds E10 with about 14.1. It shows 12.5: lambda = 12.5 / 14.7 = 0.850. Dividing by 14.1 gives 0.887, 4 % too lean. The true AFR would be 0.850 x 14.1 = 12.0. [assumed: usual figures, 14.7 petrol without ethanol, 14.1 E10 / data sheet of the fuel]
- What E10 does change is the fuel mass: 14.7 / 14.1 = 4 % more for the same lambda. In closed loop the trims carry it as the same percentage in every cell; at full load, without the learned part, the mixture is 4 % leaner in lambda, and the gauge shows that. A trim that differs from cell to cell is not the fuel. [assumed: usual figures, as above]
- Ask for the setting of the gauge **and** of the logger: a logger that converts a voltage has its own. Work in lambda from there on.

## Flaws to look for

- Byte 6 from another family, for example 0x1C (ID41, two sensors) in an ID60 file.
- Lambda control switched off in ID41, "Ignition Timing - Base 2" and the 5 % enleanment still stock.
- Zirconia sensors fitted. Trims at -28 %.
- Learning limits widened to 30 % or more to hide a wrong base map or sensor curve.
- `c_ti_ad_add_min` / `c_ti_ad_add_max` outside +-0.5 ms: at an idle pulse of 3 ms 0.5 ms is already 16 %.
- Rear sensors removed, post-cat trim still active (ID60, ID85).
- Limits set to 0 for mapping and never restored.

## What a log shows

- Healthy: front voltage swings between about 0.5 and 4.8 V, STFT moves around a mean. [log: car-b1fixed.csv]
- Voltage high and controller exactly 0: sensor open or no closed loop. Voltage high and controller rising: really lean.
- Overrun cut: about 4.8 V. [log: car-revtest.csv]
- On 1429373 (ID59) the published "Fuel Trim LT" address holds the **total** lambda factor, adaptation plus controller. So `ltft_b1` moved between 13.2 and 19.8 % within 46 seconds, beyond the 12 % limit of the adaptation. [log: car-b1fixed.csv] [ldef: Fuel Trim LT] Correct a map by its average over many switches and do not add the short trim. The adaptation alone is at 0xED6C (bank 1) and 0xEDA6 (bank 2), the controller at 0xED5A and 0xED94: [log-channels.md](log-channels.md).
- "Fuel Trim Additive" on the same car is the additive time in use: 0.16 to 0.23 ms on bank 1, 0.28 to 0.42 on bank 2, inside the limit. [log: car-b1fixed.csv] [ldef: Fuel Trim Additive]
- Other part numbers: the published "Fuel Trim LT" is the adaptation alone [assumed: from the ID59 result], so there add long and short trim. A value beyond +12 or -8 % shows that it is not.
- Judge each bank for itself, and never compare one with a dead or frozen bank (controller at exactly 0, voltage fixed): its trim is an old number.
- Both banks regulating and apart by more than about 5 %: air leak at one manifold end, one sensor, or an exhaust leak before it. A sensor curve or pressure fault moves both.
