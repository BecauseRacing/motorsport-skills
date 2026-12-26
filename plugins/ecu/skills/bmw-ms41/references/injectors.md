# BMW MS41: injectors

Contents (read only the section you need):

- What the DME knows about an injector
- Every item in milliseconds of injection
- What must not be scaled
- Dead time
- Minimum injection time
- The scale factor
- Worked rescale, ID60-328i image
- The ends of the number formats
- Duty cycle
- Flow and fuel pressure
- Order of work
- Flaws to look for
- What a log shows

## What the DME knows about an injector

Holds for all families.

There is no injector flow constant in MS41. The base map holds opening time directly, so the injector is built into every item that is stored in milliseconds. A swap means scaling all of them. [assumed: no flow item in the definitions of the seven families; `ip_tib__n__maf` is in ms]

Dead time is separate and is not part of the base map. In the ID60 image base time is close to proportional to load (6.09 ms at 250 and 16.8 ms at 700 mg/stroke, 5000 rpm: 0.0244 and 0.0240 ms/mg). A built-in dead time would show as an offset. [bin: ID60-328i]

## Every item in milliseconds of injection

Found by unit, by scaling (0.00533 ms per count) and by axis in the item list of all seven families; items in microseconds, counts and raw units were searched too. All of them exist in every family, with the same scaling. [dio: */Fuel Injection*, */Fuel - *, */Adaptation Additive*]

The wiki's list names only the first four plus dead time and minimum time. [wiki: Siemens MS41#Aftermarket Injector Scaling] The rest is small, but it is what makes a rescaled engine stumble on overrun exit or learn wrong trims.

| Item | ID60 images | Scale how |
| --- | --- | --- |
| `ip_tib__n__maf` ("Fuel Injection - Base") | 0.87 to 17 ms | x factor |
| `ip_ti_ivvt__n__maf` ("Fuel Injection - Base - VANOS Correction") | -0.83 to 1.19 ms | x factor **on the ms value**, raw is centred on 32768 |
| `ip_tipr_cst__tco` ("Fuel Injection - Cranking - Initial") | 240 to 13.75 ms | x factor |
| `ip_ti_cst__n__tco` ("Fuel Injection - Cranking") | 215 to 7.5 ms | x factor |
| `id_ti_add_stall__tco` ("Fuel Injection - Overrun Exit Correction A (vs ECT) (new)") | 0.75 to 0.96 ms | x factor, signed |
| `id_ti_add_rae__tco` ("Fuel Injection - Overrun Exit Correction B (vs ECT) (new)") | 0.55 to 0.016 ms | x factor, signed |
| `id_ti_add_rpl__tco` ("Fuel Injection - Overrun Exit Correction C (vs ECT) (new)") | 0.45 to -0.021 ms | x factor, signed |
| `id_ti_add_ris__tco` ("Fuel Injection - Overrun Exit Correction D (vs ECT) (new)") | 0.43 to -0.043 ms | x factor, signed |
| `c_ti_dec_reac` ("Fuel - Overrun Exit Correction Step (new)") | 0.3733 ms per 720 deg | x factor |
| `c_ti_dec_ris` ("Fuel - Overrun Exit Correction Step (Alt.) (new)") | 0.0053 (raw 1) | leave, one count is the smallest step |
| `c_ti_inc_reac` ("Fuel - Re-entry Correction Increment (new)") | 0.0053 (raw 1) | leave |
| `c_ti_lgrd_ast` ("Fuel - Injection Time Decrement Limit (new)"), how fast the time may change from start to normal running [xdf: c_ti_lgrd_ast] | 3.2 ms per 120 deg | x factor |
| `c_ti_ad_add_min`, `c_ti_ad_add_max` ("Adaptation Additive - Minimum Limit", "Adaptation Additive - Maximum Limit") | -0.50 / +0.50 ms | leave: they limit an error in ms, and the new dead time needs the room. Scaling them with the axis below is possible too |
| ms axis of `ip_ti_ad_add__tco_ti_ad_add` ("Adaptation Additive - Warm-up Compensation") | -0.50 to 0.50 ms | same as the two limits |
| ms axis of `ip_soi__n__ti` ("Injection Timing - Angle (vs RPM/Injection Time) (new)") | 1.75 to 45 ms | x factor |
| ms axis of `ip_soi_st__n__ti` ("Injection Timing - Angle (Cranking) (new)") | 2.25 to 200 ms | x factor |
| `ip_ti_add_dly__vb` ("Fuel Injector - Dead Time / Latency") | 3.58 to 0.085 ms | **new data**, never the factor |
| `c_ti_min_iv` ("Fuel - Minimum Injection Time (new)") | 0.352 ms | **new data** |
| "Injector - Dead Time Offset (new)" | 0 | leave at 0 |

[bin: ID60-328i, ID60-528i]

- `ip_soi__n__ti` and `ip_soi_ivvt__n__ti` ("Injection Timing - VANOS Correction (new)") share the ms axis. Scale it once. [dio: ID60/Injection Timing - Angle (vs RPM/Injection Time) (new)]
- The angle values themselves stay. With the axis scaled, the same operating point finds the same start angle as before. That injection then ends earlier, because it is shorter.
- Not in ms, but close by: `c_ti_cycnr_puc` ("Fuel - Overrun Exit Correction Counter Init (new)") is a number of cycles, 32 (ID12 45). Leave it. [bin: ID60-328i, ID12-M3]
- `c_ti_dec_reac` is 0.0053 in the ID42-alpina image and 0.0693 in ID12-M3, `c_ti_inc_reac` is raw 2 in ID12-M3, `c_ti_lgrd_ast` 2.501 there. Read your own file. [bin: ID42-alpina, ID12-M3]

The dead time offset is a signed byte with 85.3 us per count (16 x 5.333). [dio: ID60/Injector - Dead Time Offset (new)] It adds a constant to the whole voltage curve [assumed: from its title and unit]. It is 0 in all six images. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

## What must not be scaled

Holds for all families.

Factors multiply the injection time, so they follow by themselves:

- `ip_ti_fl__n` ("Fuel Injection - Open Loop Enrichment")
- warm-up `ip_ti_wup__n__maf` ("Fuel Injection - Warmup Enrichment"), `ip_ti_tco_wup__tco__tco_st` ("Fuel Injection - Warmup Enrichment (ECT Compensation)")
- after-start `ip_ti_cast__tia__tco` ("Fuel Injection - After-Start Enrichment (ECT vs IAT) (new)") and the decays `ip_ti_cr_cst__cyc__tco` ("Fuel Injection - Cranking - Decay (vs ECT/Cranking Cycles) (new)"), `ip_ti_cr_cast__cyc__tco` ("Fuel Injection - After-Start Enrichment Decay (ECT at Start vs Cycles) (new)") [wiki: Siemens MS41#Aftermarket Injector Scaling]
- catalyst heating and catalyst protection (`ip_ti_ch__n__maf` ("CH - Fuel Enrichment - Nominal"), `ip_ti_cop__n__maf` ("COP - Fuel Enrichment - Nominal") and their weights)
- acceleration and deceleration factors (`ip_ti_fac_*`)
- lambda controller maps, multiplicative adaptation and its limits
- `ip_ti_cat_var__n__maf` ("Fuel Injection - Enleanment (No Lambda) (new)")

These have the unit ms and nothing to do with fuel:

- dwell: `ip_td__vb`, `ip_td_ign_mpl__vb`, `c_bd_ign_mpl` ("Multi-Spark - Spark Off Time (new)")
- `id_t_igcfb_min__n__maf` ("Ignition Feedback Diagnosis - Min. Spark Duration (vs RPM/Load) (new)") (spark duration)
- the anti-jerk times and the ms/ms thresholds `ip_t_seg_grd_*`
- "Engine Roughness - Reference (vs RPM/Load) (new)", in microseconds: segment time, not injection

One item changes for the instrument cluster only: the consumption gauge factors `c_fco_fac` ("Fuel Economy Gauge - Scaling Factor") (0.75) and `c_fco_can_fac` ("Fuel Economy Gauge - Scaling Factor 2") (3) turn injection time into fuel used. Multiply by new flow / old flow if the gauge should stay right. [bin: ID60-328i] [assumed: direction follows from longer time = more fuel]

## Dead time

Holds for all families.

`ip_ti_add_dly__vb` has 8 cells, one byte each, x*10.87/255, so 0.0426 ms per count and an end at 10.87 ms. [dio: ID60/Fuel Injector - Dead Time / Latency] All six images hold the same curve:

| Battery, V | 6.02 | 7.04 | 7.95 | 9.99 | 12.03 | 13.97 | 16.01 | 24.98 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ms | 3.581 | 2.387 | 1.876 | 1.236 | 0.853 | 0.554 | 0.341 | 0.085 |
| raw | 84 | 56 | 44 | 29 | 20 | 13 | 8 | 2 |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- **Factor 0.0426, not the wiki's 0.032.** Not tested on a car. The wiki's dead time page calls the factor of old definitions wrong and gives 0.032, end 8.16 ms. [wiki: Fuel Injector Deadtimes] Against it for MS41:
  - All three definitions have 0.0426: x*0.04264, x*10.87/255. [xdf: ip_ti_add_dly__vb] [rr: ID41/Fuel Injector - Dead Time / Latency] [dio: */Fuel Injector - Dead Time / Latency] They may share ancestry.
  - All other injection times of MS41 count 0.005333 ms. 0.0426 is 8 of these counts, a plain shift; 0.032 would be 6. ms4x.net's MS42 definition counts 0.004 ms, and 8 x 0.004 = 0.032. So 0.032 belongs to that time base [assumed: arithmetic on the definitions, the MS42 one is not an MS41 source].
  - With 0.0426 the image curve lies on the wiki's M52TU curve from 6 to 14 V (3.58, 1.24, 0.85, 0.55 against 3.65, 1.23, 0.81, 0.55 ms).
  - Test on the car: add 5 counts to the 13.97 V cell and compare "Injector PW" at warm idle in closed loop. That channel has no dead time in it, so it falls by 0.21 ms if a count is 0.0426 and by 0.16 ms if it is 0.032.
- Using 0.032 by mistake writes counts 33 % too high: +0.28 ms at 14 V for a real 0.85 ms.
- **Some curves of that wiki page were read with 0.032.** M54B30, Alpina B3S (0280156370), Bosch 0280150945 and the preferred set of 0280155968 are whole multiples of 0.032. The Alpina B3S row is even the MS41 curve above, count for count (84 56 44 29 20 13 8 2), printed 25 % shorter. If such a curve came out of a DME with the 0.0426 step, the true times are 1.33 times the printed ones. The columns below are whole multiples of 0.0426 (DEKA, Bosch 0280158227) or independent of both (M52TU). [wiki: Fuel Injector Deadtimes] [assumed: from the rounding of the printed values / voltage test]
- **The voltage axis is shared by five tables**: dead time, `ip_td__vb` ("Ignition Timing - Dwell Time (new)"), `ip_td_ign_mpl__vb` ("Multi-Spark - Dwell Time (vs Battery Voltage) (new)"), "IACV - Latency" and "Canister Purge Valve - Battery Voltage Correction (new)". Do not move it to match a data sheet. Interpolate the data sheet onto the axis. [dio: */Fuel Injector - Dead Time / Latency]
- Data sheet with fewer voltages: interpolate between its points and hold the last value above its highest. Below its lowest point do not continue in a straight line, because the curves steepen there: the three wiki curves below and the DME's own curve grow 1.9 to 2.4 times from 8 to 6 V. Scale the shape of the DME's own curve to the lowest known point, and say which cells are not from the sheet. [assumed: same shape / cranking at low voltage] Use the column for 3.5 bar.
- Axis offsets: ID41 0x04CD, ID59 0x04A9, ID42 0x05F7, ID60 0x0619, ID12 0x05F3. [dio: ID41/Fuel Injector - Dead Time / Latency, ID59/Fuel Injector - Dead Time / Latency, ID42/Fuel Injector - Dead Time / Latency, ID60/Fuel Injector - Dead Time / Latency, ID12/Fuel Injector - Dead Time / Latency]
- One count is 0.043 ms. At an idle pulse of 1.5 ms that is 3 %, so a rounding error of half a count is 1.4 % at idle and nothing at full load.

Curves from the wiki, for 3.5 bar, in ms:

| V | Siemens DEKA 6900371, 475 cc | Bosch 0280158227, 435 cc | BMW M52TU, 237 cc |
| --- | --- | --- | --- |
| 6 | 4.44 | 4.91 | 3.65 |
| 8 | 1.88 | 2.35 | 1.84 |
| 10 | 1.15 | 1.62 | 1.23 |
| 12 | 0.94 | 1.19 | 0.81 |
| 14 | 0.85 | 0.94 | 0.55 |
| 16 | 0.77 | 0.85 | 0.39 |
| 25 | 0.04 | 0.85 | 0.06 |

[wiki: Fuel Injector Deadtimes#Siemens DEKA 6900371 440cc/min (42lb/hr)] [wiki: Fuel Injector Deadtimes#Bosch 0280158227 375cc] [wiki: Fuel Injector Deadtimes#BMW M52TU OEM injectors]

For the Bosch 0280155968 the wiki gives two sets that differ by a factor of about 1.5 to 2 at 10 to 14 V, and prefers the lower one. [wiki: Fuel Injector Deadtimes#Bosch 0280155968 440cc] With the 0.0426 step the lower set would be 0.47 ms at 14 V instead of 0.35, between the two. Settle it on the car: change electrical load at idle (headlamps, blower, rear screen). If the trim moves with voltage, the slope of the curve is wrong.

## Minimum injection time

Holds for all families.

`c_ti_min_iv` is 0.352 ms (raw 66) in all six images. Step 0.00533 ms. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] It is the shortest time without dead time: the wiki takes the smallest usable pulse and subtracts the dead time at 14 V. [wiki: Fuel Injector Deadtimes]

- DEKA 6900371: 0.501 ms = raw 94. Bosch 0280155968: 0.468 ms = raw 88. [wiki: Fuel Injector Deadtimes#Siemens DEKA 6900371 440cc/min (42lb/hr)] [wiki: Fuel Injector Deadtimes#Bosch 0280155968 440cc]
- A data sheet often gives the shortest **command**, dead time included. Then minimum = command - dead time at the same voltage and pressure.
- Do not apply the scale factor to it. Halving 0.352 would allow pulses that the new injector does not follow.
- A bigger injector reaches this floor earlier. Overrun is where it shows: at 80 mg/stroke the example below asks for 0.92 ms, still above 0.501. At a factor of 0.25 it would ask for 0.48 and the floor would hold the engine rich.

## The scale factor

    factor = old flow / new flow, both at the same pressure

[wiki: Siemens MS41#Aftermarket Injector Scaling]

- Use the same unit and the same test fluid for both. A mass flow in heptane against a volume flow in petrol gives a wrong factor.
- For another pressure: flow x sqrt(new pressure / old pressure). Data sheets often rate at 3.0 bar, MS41 runs 3.5: a 3.0 bar number is 8 % too low here.
- No source here gives the flow of the injectors MS41 engines left the factory with. The wiki's example uses 228 cc/min as "stock". [wiki: Siemens MS41#Aftermarket Injector Scaling] Look up the number on your injector, or measure the set you remove.
- The ID42-alpina image needs 11 to 29 % less time than ID60-328i from 175 to 525 mg/stroke, but at 50 and 75 it lies from 13 % below to 24 % above. [bin: ID42-alpina, ID60-328i] Larger injectors or higher pressure would explain the upper part only [assumed]. Either way, do not copy a base map between ID42 and the others with one set of injectors.

## Worked rescale, ID60-328i image

DEKA 6900371 (475 cc at 3.5 bar) in place of an assumed 228 cc: factor 228 / 475 = 0.48.

Time in ms = raw x 349.52 / 65535 = raw x 0.0053333.

**1. Base map**, raw x 0.48, rounded:

| rpm / load | Raw | ms | New raw | New ms |
| --- | --- | --- | --- | --- |
| 640 / 50 | 236 | 1.259 | 113 | 0.603 |
| 1920 / 125 | 576 | 3.072 | 276 | 1.472 |
| 5000 / 250 | 1142 | 6.091 | 548 | 2.923 |
| 5000 / 700 | 3150 | 16.80 | 1512 | 8.064 |
| 6500 / 700 | 2954 | 15.75 | 1418 | 7.563 |

[bin: ID60-328i] Rounding costs at most half a count, 0.0027 ms: at most 0.4 %, in the small cells (raw 220 becomes 106), under 0.1 % above 5 ms.

**2. VANOS correction**, new raw = 32768 + (raw - 32768) x 0.48:

| rpm / load | Raw | ms | New raw | New ms |
| --- | --- | --- | --- | --- |
| 640 / 700 | 32991 | +1.189 | 32875 | +0.571 |
| 5000 / 700 | 32787 | +0.101 | 32777 | +0.048 |
| 6500 / 700 | 32722 | -0.245 | 32746 | -0.117 |

[bin: ID60-328i] Multiplying the raw number (32787 x 0.48 = 15738) gives **-90.8 ms**: no injection at all with VANOS active. In TunerPro or RomRaider multiply the displayed ms and this cannot happen.

**3. Cranking**:

| Cell | Raw | ms | New raw | New ms |
| --- | --- | --- | --- | --- |
| `ip_tipr_cst__tco` at -30 C | 45000 | 240 | 21600 | 115.2 |
| `ip_tipr_cst__tco` at 0 C | 14063 | 75 | 6750 | 36.0 |
| `ip_tipr_cst__tco` at 90 C | 2578 | 13.75 | 1237 | 6.60 |
| `ip_ti_cst__n__tco` at 80 rpm, -30 C | 40313 | 215 | 19350 | 103.2 |
| `ip_ti_cst__n__tco` at 920 rpm, 90 C | 1406 | 7.50 | 675 | 3.60 |

[bin: ID60-328i]

**4. Overrun exit and limits** (signed values scaled about 0):

| Item | Old | New |
| --- | --- | --- |
| Correction A at 90 C | 0.960 ms (180) | 0.459 ms (86) |
| Correction D at 90 C | -0.0427 ms (-8) | -0.0213 ms (-4) |
| `c_ti_dec_reac` | 0.373 ms (70) | 0.181 ms (34) |
| `c_ti_lgrd_ast` | 3.2 ms (600) | 1.536 ms (288) |
| `c_ti_ad_add_max` / `c_ti_ad_add_min` | +-0.501 ms (32768 +- 94) | +-0.24 ms (32768 +- 45) |

[bin: ID60-328i]

**5. ms axes**: 1.749 2.752 6.251 10 15 45 becomes 0.837 1.323 3.003 4.8 7.2 21.6 for `ip_soi__n__ti`; 2.251 25 125 200.1 becomes 1.083 12 60 96.03 for `ip_soi_st__n__ti`. If the additive limits were scaled, scale the axis of `ip_ti_ad_add__tco_ti_ad_add` too: -0.24 -0.096 0 0.096 0.24.

**6. Dead time**, the DEKA curve interpolated onto the stock voltage axis:

| V | 6.02 | 7.04 | 7.95 | 9.99 | 12.03 | 13.97 | 16.01 | 24.98 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Wanted, ms | 4.420 | 3.115 | 1.940 | 1.153 | 0.939 | 0.851 | 0.769 | 0.042 |
| Raw | 104 | 73 | 46 | 27 | 22 | 20 | 18 | 1 |
| Reads, ms | 4.433 | 3.112 | 1.961 | 1.151 | 0.938 | 0.853 | 0.767 | 0.043 |

**7. Minimum time**: 0.501 ms, raw 94.

Total pulse at 5000 rpm, 700 mg/stroke, full load factor 0.1602, 14 V: before 16.80 x 1.1602 + 0.55 = 20.0 ms (84 % duty), after 8.064 x 1.1602 + 0.85 = 10.2 ms (43 %).

## The ends of the number formats

Holds for all families.

- 16 bit time ends at 349.52 ms (raw 65535). Base time never gets near it. The signed items (VANOS correction, additive limits, overrun exit) end at +-174.8 ms.
- **Smaller** injectors (factor above 1) can overflow the cranking maps. 240 ms clips above a factor of 1.456; the ID12-M3 image starts at 260 ms and clips above 1.344. A wrapped value gives almost no fuel at -30 C. [bin: ID60-328i, ID12-M3]
- Dead time ends at 10.87 ms. No curve above gets there.
- 8 bit steps `c_ti_dec_reac`, `c_ti_dec_ris`, `c_ti_inc_reac` end at 1.36 ms (raw 255). [assumed: 255 x 0.00533]
- Raw 1 cannot be halved. 0 would stop the ramp, so leave it at 1.

## Duty cycle

Holds for all families, sequential injection: one pulse in 720 degrees.

    cycle [ms] = 120000 / rpm        duty % = pulse [ms] x rpm / 1200

| rpm | 5000 | 6000 | 6500 |
| --- | --- | --- | --- |
| cycle, ms | 24.0 | 20.0 | 18.46 |
| 90 %, ms | 21.6 | 18.0 | 16.6 |

The wiki recommends at most about 90 %, with the full load factor included. [wiki: Siemens MS41#Injector Duty Cycle] Count base x (1 + full load factor) x trim + dead time. The logged "Injector PW" has no dead time in it: add it before you calculate duty.

ID60-328i at 6500 rpm and 475 mg/stroke: 10.72 x 1.2695 + 0.55 = 14.2 ms, 77 %. [bin: ID60-328i] So these injectors carry a stock engine and little more. At 700 mg/stroke the same row wants 20.6 ms in a cycle of 18.5: over 100 %.

## Flow and fuel pressure

- Regulator: 3.5 bar +-0.2, with a vacuum hose to the manifold, so the difference across the injector stays constant. [train: 23-24] With the hose connected, the pressure rises with boost and the flow number stays valid [assumed: the hose sees boost].
- Later E39 cars (from 9/97) have the regulator in a valve under the floor. [train: 21-22] Check that the hose is there and reaches the manifold after a turbo build.
- No calibration item describes fuel pressure. If pressure is not constant across the injector, no table can correct for it.
- Estimate from the ID60 image: 700 mg air at lambda 1 needs 47.6 mg fuel in 16.3 ms = 2.9 mg/ms = 175 g/min. [assumed: 14.7 stoichiometric, base map exactly lambda 1; a plausibility check, not a flow specification]
- `c_t_efp_prev` ("Fuel Pump - Prime Time (Ignition On) (new)") (fuel pump run at key-on) is 1.5 s, 2 s in ID12-M3, 2.5 s in ID59. [bin: ID60-328i, ID12-M3, ID59] A pump without check valve wants more. [wiki: Siemens MS41#Upgraded Fuel Pumps]

## Order of work

1. Log idle, cruise and a pull with the old injectors. Note the trims. Fit the new injectors and flash the new file together: neither works with the old counterpart of the other.
2. Set dead time and minimum time from the data sheet.
3. Scale all ms items by one factor.
4. Reset the learned adaptations (values in memory, not the limits in the calibration), start, let it reach closed loop.
5. Idle trim off, cruise trim right: dead time is wrong. Correct the 13.97 V cell.
6. Trim off by the same percentage everywhere: the factor is wrong. Correct all ms items by it once more, from the original file, not on top of the rounded one.
7. Only then touch cells of the base map.
8. Start fuel last, with the factors for after-start.

## Flaws to look for

- `ip_tib__n__maf` scaled, `ip_ti_ivvt__n__maf` untouched. Mixture then steps when VANOS switches, worst at 640 rpm and 700 mg/stroke, where the ID60 image adds 1.19 ms to 16.3 ms.
- VANOS correction scaled in raw: values around -90 ms.
- Dead time table multiplied by the flow factor.
- Dead time stock (0.554 ms at 14 V) with new injectors.
- Voltage axis changed: dwell, idle valve and purge valve correction moved with it.
- `c_ti_min_iv` still 0.352 or lowered.
- Factors (`ip_ti_fl__n`, `ip_ti_cast__tia__tco`) scaled along: lean at full load, no start when cold.
- Base map shrunk, cranking maps not: floods on a cold start.
- MAF curve scaled down instead of the injector items. Trims look right, but load is too low and ignition too early everywhere. See [load.md](load.md).
- Scaled twice: compare the ratio of base and cranking cells with the original file. Both must be the same factor.

## What a log shows

- "Injector PW" on the ID59 car: 3.925 ms at 707 rpm, 127.7 mg/stroke, 14.17 V, 65 C. The base map gives 3.15 ms there. [log: car-b1fixed.csv] [ldef: Injector PW] The difference is not dead time: 3.15 ms base x 1.172 total lambda factor + 0.20 ms additive = 3.90. So the channel is the time **without dead time**; the valve is energised about 0.55 ms longer. Ten memory reads of the same car confirm it for both banks, see [log-channels.md](log-channels.md).
- Additive trim large, multiplicative small: dead time or an air leak. Multiplicative trim off by the same amount everywhere: factor, pressure or sensor curve. On 1429373 the published trim addresses hold other words; use the corrected ones in [log-channels.md](log-channels.md).
- Pulse width flat at overrun while load still falls: the minimum time holds.
