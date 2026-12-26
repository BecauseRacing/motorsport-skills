# BMW MS41: fuel

Contents (read only the section you need):

- How the injection time is built
- Base map and VANOS correction
- Full load enrichment
- Reading the full load table as lambda or AFR
- When full load is detected
- Cranking and after-start
- Warm-up and catalyst heating
- Throttle changes
- Overrun fuel cut
- Catalyst protection enrichment
- Injection timing and small items
- Flaws to look for
- What a log shows

Cell values are from the images named. ID43 and ID85 have the same items, but no image was read for them.

## How the injection time is built

Holds for all families.

    pulse = (base + VANOS correction) x (1 + enrichments) x (1 + adaptation + controller)
            + additive trim          (this is the logged "Injector PW")
            + dead time              (not in the logged value)

- Measured on the ID59 car at warm idle: base map of the image x total lambda factor + additive term gives the logged injection time, for both banks, without dead time. See [log-channels.md](log-channels.md). [log: car-b1fixed.csv] [bin: ID59]
- Measured at the cold start of the same car: 1 + after-start part + warm-up part gives the rest of the factor, 1.43 calculated against 1.46 logged just after the start, 1.15 against 1.13 after 1000 segments, within 5 % over 47 rows. [log: car-coldstart.csv] [bin: ID59] So a factor table holds **the part added to 1**. Whether several enrichments add or multiply cannot be told from it: the two differ by less than the scatter.
- For full load, catalyst protection and VANOS there is no capture; their place in the formula is [assumed: same kind of item].

- Base and VANOS correction are ms. Enrichments count from 0: 0.20 means 20 % more fuel. Exceptions: the two "Additive" tables of catalyst heating and of the second warm-up set count around 1, see below. "COP - Fuel Enrichment - Additive" is no exception: it counts from 0 and is signed. [dio: ID60/CH - Fuel Enrichment - Additive, ID60/Warm-up Enrichment - Additive (new)]
- There is no lambda target table. The base map is the lambda 1 map, and every richer mixture is a factor on top. [assumed: no item with such a unit in any family]
- Injector items and rescaling: [injectors.md](injectors.md). Load: [load.md](load.md).

## Base map and VANOS correction

Holds for all families.

| | `ip_tib__n__maf` ("Fuel Injection - Base") | `ip_ti_ivvt__n__maf` ("Fuel Injection - Base - VANOS Correction") |
| --- | --- | --- |
| Meaning | base time, used alone with a VANOS fault | deviation with VANOS active |
| Size | 16 rpm x 12 load, 16 bit | the same, same axes |
| Scaling | x*349.52/65535 ms | (x-32768)*349.52/65535 ms |
| ID41 / ID43 / ID59 | 0x09F8 / 0x09FA / 0x09CA | 0x0BCC / 0x0BCE / 0x0B9E |
| ID42 / ID60 | 0x0B22 / 0x0B44 | 0x0CF6 / 0x0D18 |
| ID85 / ID12 | 0x0B4E / 0x0B14 | 0x0D22 / 0x0CE8 |

[xdf: ip_tib__n__maf, ip_ti_ivvt__n__maf] [dio: */Fuel Injection - Base, */Fuel Injection - Base - VANOS Correction]

Rustle describes the correction as something multiplied by the cam angle. Diolum's unit and the Siemens text say a time in ms. The values (within +-3 ms, 0 in most of the light load area) fit the second. Whether it is weighted with the actual cam position is not settled. [rr: ID60/Fuel Injection - Base - VANOS Correction] [xdf: ip_ti_ivvt__n__maf]

| Image | Base, ms | VANOS correction, ms |
| --- | --- | --- |
| ID41-328i, ID59, ID60-328i | 0.87 to 17.1 | -0.83 to +1.19 |
| ID42-alpina | 1.07 to 14.4 | -1.17 to +2.77 |
| ID12-M3 | 0.89 to 17.4 | -0.075 to +0.107 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- The ID41-328i and ID60-328i base maps are identical. ID59 differs from them in two cells (920 and 1120 rpm at 475 mg/stroke, 4.4 % less). ID60-528i differs from ID60-328i between 125 and 625 mg/stroke from 2220 rpm up, by -5.4 to +5.6 %. [bin: ID41-328i, ID60-328i, ID59, ID60-528i]
- In the ID12-M3 image the VANOS correction is nearly zero. In the 328i images it is not: 1.19 ms on 16.3 ms at 640 rpm and 700 mg/stroke. A base map change made with VANOS active must take both maps into account. [bin: ID12-M3, ID60-328i]
- Values follow load in a nearly straight line, about 0.024 ms per mg/stroke. Above 125 mg/stroke a cell that breaks the line by more than 10 % deserves a question. [bin: ID60-328i]

ID60-328i, 5000 rpm:

| Load | 50 | 125 | 250 | 375 | 475 | 525 | 625 | 700 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ms | 1.02 | 3.04 | 6.09 | 9.02 | 11.31 | 12.38 | 15.10 | 16.80 |

[bin: ID60-328i]

To correct a cell from a log in closed loop: new = old x (1 + total trim), only from steady points close to the cell. Total trim is a fraction, averaged over many sensor switches:

- Part numbers with published addresses: short trim + long trim [assumed: carried over from the ID59 result, see [log-channels.md](log-channels.md#injection-time-and-trims)].
- 1429373 (ID59) read at the published addresses: the "long trim" word already is the total, 1 + adaptation + controller. Its scaling is raw / 4096, so 4096 means no trim. Take it alone; adding the short trim counts the controller twice. At the corrected addresses add controller and adaptation. [log: car-b1fixed.csv, car-revtest.csv]

If VANOS is active, apply the factor to the sum and leave the correction map alone, or scale both. Correct the additive trim through dead time, not here.

## Full load enrichment

Holds for all families.

`ip_ti_fl__n` ("Fuel Injection - Open Loop Enrichment"): 16 cells over rpm, one byte, x/256. [dio: ID60/Fuel Injection - Open Loop Enrichment]

| Image | Range | At 5000 (ID12: 5100) | At 6500 (ID12: 6437) |
| --- | --- | --- | --- |
| ID41-328i, ID59 | 0.094 to 0.215 | 0.125 | 0.199 |
| ID60-328i | 0.094 to 0.270 | 0.160 | 0.270 |
| ID60-528i | 0.113 to 0.230 | 0.156 | 0.230 |
| ID42-alpina | 0.055 to 0.180 | 0.113 | 0.090 |
| ID12-M3 | 0.078 to 0.324 | 0.203 | 0.191 |

[bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]

- It depends on rpm only, not on load. 400 and 700 mg/stroke get the same factor, so an engine with boost cannot be given more enrichment for more boost here. That has to go into the base map columns.
- The rpm axis is that of the base maps. Moving it moves them.
- Rustle's view in percent uses 0.392 instead of 0.390625, a difference of 0.4 % of the value. [rr: ID60/Fuel Injection - Open Loop Enrichment]

## Reading the full load table as lambda or AFR

Holds for all families.

The wiki offers `1-(0.0039058823*X-0.5)` for lambda and `14.7-14.7*(0.0039058823*X-0.5)` for AFR. [wiki: Siemens MS41#Full Load Enrichment] **It reads 0.5 lambda too lean.** An empty cell (X = 0, no enrichment, lambda 1) shows 1.5. The factor 0.0039058823 is simply 1/256 in rounded form; the 0.5 does not belong there.

The XDF has its own view, `ip_ti_fl__n (Lambda)`, with `1-(0.0039058823*X)`. [xdf: ip_ti_fl__n (Lambda)] That is an approximation. What the sources say: the Siemens text calls the item an enrichment factor for the nominal injection time, Rustle's says "how much more fuel to add" in percent, the wiki says the injection time is multiplied by it. [xdf: ip_ti_fl__n] [rr: ID60/Fuel Injection - Open Loop Enrichment] [wiki: Siemens MS41#Full Load Enrichment] A bare multiplication by 0.16 would cut the fuel, so the multiplier is 1 + X/256. The warm-up and after-start tables, same scaling, are measured to work that way (first section). For this table itself it is [assumed: no capture at full load / wideband on one pull]. Fuel times 1 + X/256 means lambda is the inverse:

    lambda = 256 / (256 + X)        AFR = 14.7 x 256 / (256 + X)
    X = 256 x (1 / lambda - 1)

| Raw X | Factor | True lambda | True AFR | XDF view | Wiki lambda | Wiki AFR |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0 | 1.000 | 14.70 | 1.000 | 1.500 | 22.05 |
| 24 | 0.094 | 0.914 | 13.44 | 0.906 | 1.406 | 20.67 |
| 41 | 0.160 | 0.862 | 12.67 | 0.840 | 1.340 | 19.70 |
| 52 | 0.203 | 0.831 | 12.22 | 0.797 | 1.297 | 19.06 |
| 69 | 0.270 | 0.788 | 11.58 | 0.730 | 1.230 | 18.09 |
| 83 | 0.324 | 0.755 | 11.10 | 0.676 | 1.176 | 17.28 |

Whoever types a target of 0.85 into the wiki view gets raw 166, a factor of 0.65, true lambda 0.61. The same target in the XDF view gives raw 38 and lambda 0.87.

| Wanted lambda | 0.90 | 0.85 | 0.80 | 0.78 | 0.75 |
| --- | --- | --- | --- | --- | --- |
| Raw X | 28 | 45 | 64 | 72 | 85 |

All of it holds only if the base map really gives lambda 1 at full load. In closed loop you only prove that for the cells you can cruise in.

## When full load is detected

Holds for all families.

The trigger is **throttle angle over rpm**, not load. Enrichment starts above the angle in the table: `id_pvs_fl__n` ("Detection - Open Loop Enrichment"), degrees, x*119.5/255. [dio: ID60/Detection - Open Loop Enrichment] [xdf: id_pvs_fl__n] The logger shows throttle in percent of the byte: percent x 1.195 = degrees, so 67.5 degrees is 56.5 %. [ldef: Throttle Position]

| Image | 640 rpm | 920 | 1120 | 1660 to 3100 | 3600 | from 4100 |
| --- | --- | --- | --- | --- | --- | --- |
| ID41-328i, ID59 | 24.8 | 39.4 | **119.5** | **119.5** | 72.2 | 67.5 |
| ID60-328i, ID60-528i | 24.8 | 39.4 | 62.3 | 67.5 | 67.5 | 67.5 |
| ID42-alpina | 24.8 | 39.4 | 67.5 | 72.6 | 72.6 | 72.6 |

ID12-M3: 24.8 at 450 rpm, 31.9 at 900, 62.3 from 1100 up. [bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3]

- 119.5 degrees is the end of the scale. In the ID41-328i and ID59 images there is **no full load enrichment from 1120 to 3100 rpm**, even at full throttle. The prefix id in the name stands for a table without interpolation, so the step to 72.2 degrees comes at 3600 rpm, not on a ramp before it [assumed: from the name]. [wiki: Siemens Keyword Translation] A naturally aspirated engine survives lambda 1 there; with more load it is the first thing to change.
- Below the angle the engine stays in closed loop at lambda 1, at any load.

Further conditions:

| Item | ID41, ID42, ID59, ID60 | ID12 |
| --- | --- | --- |
| `c_tco_min_fl` ("Full Load Detection - Min. ECT (new)") | 75 C | -9.75 C |
| `c_vs_min_fl` ("Full Load Detection - Min. Vehicle Speed (new)") | 120 km/h | 0 |
| `c_n_min_fl` ("Full Load Detection - Min. RPM (Lambda) (new)") | 0 | 0 |

[bin: ID41-328i, ID42-alpina, ID59, ID60-328i, ID12-M3]

Coolant and speed belong together: below the coolant limit the speed limit must be passed, above it speed does not matter. [xdf: c_tco_min_fl, c_vs_min_fl] So a 328i at 70 C coolant and 80 km/h runs a full throttle pull without enrichment. On a dyno with a cold engine this looks like a lean base map. Set the speed to 0 as in the M3 image.

`c_t_vls_fl` ("Full Load Detection - O2 Sensor Hold Time (new)") is 20 s in all images and belongs to the sensor check at full load. [xdf: c_t_vls_fl] [bin: ID60-328i]

## Cranking and after-start

Holds for all families unless noted.

| Item | Unit | ID60-328i | ID12-M3 |
| --- | --- | --- | --- |
| `ip_tipr_cst__tco` ("Fuel Injection - Cranking - Initial") | ms | 240 at -30 C, 75 at 0 C, 13.75 at 90 C | 260 to 13 |
| `ip_ti_cst__n__tco` ("Fuel Injection - Cranking") | ms | 215 to 7.5 | 200 to 5.0 |
| `ip_ti_cr_cst__cyc__tco` ("Fuel Injection - Cranking - Decay (vs ECT/Cranking Cycles) (new)") | factor | 0.52 to 1.0 | 0.52 to 1.0 |
| `ip_ti_st_rest__tco` ("Fuel Injection - Cranking - Hot Start Factor (vs ECT) (new)") | factor | 0.70 to 0.85 | 0.73 to 0.95 |
| `ip_ti_cast__tia__tco` ("Fuel Injection - After-Start Enrichment (ECT vs IAT) (new)") | factor | 0.03 to 1.80 | 0.016 to 2.31 |
| `ip_ti_cr_cast__cyc__tco` ("Fuel Injection - After-Start Enrichment Decay (ECT at Start vs Cycles) (new)") | factor | 0 to 1.0 | 0 to 0.65 |
| `c_t_max_rest` ("Hot Restart - Max. Time (new)") | s | 240 | 150 |

[bin: ID60-328i, ID12-M3]

- Whether the first start pulse factor multiplies the initial table is not shown [assumed: from its name].
- Hot start factors work after a stop shorter than `c_t_max_rest` [assumed: from the titles].
- `ip_ti_cast_rest__tco` ("Fuel Injection - After-Start Enrichment - Hot Start Factor (vs ECT) (new)") does not exist in ID59. [dio: ID60/Fuel Injection - After-Start Enrichment - Hot Start Factor (vs ECT) (new)]
- First start pulse factor: `c_tipr_fac_st_es` ("Fuel Injection - Cranking - Initial Pulse Factor (new)") in ID41 and ID43, "Fuel Injection - Cranking - First Start Pulse Factor (new)" in the others. 0.75, ID12-M3 0.949. [bin: ID41-328i, ID60-328i, ID12-M3]
- Injectors are fired in groups at start and in sequence afterwards. [train: 31-32]

Starts, then dies: after-start factor or its decay. Does not fire at all: first pulse and cranking time.

## Warm-up and catalyst heating

Warm-up, all families: enrichment = `ip_ti_wup__n__maf` ("Fuel Injection - Warmup Enrichment") x `ip_ti_tco_wup__tco__tco_st` ("Fuel Injection - Warmup Enrichment (ECT Compensation)"). [wiki: Siemens MS41#Engine Warm Up] The second one is up to 1.41 at -30 C (ID12-M3 1.15), about 0.23 at 30 C and 0 at 84.75 C, so a warm engine gets nothing from the first. [bin: ID60-328i, ID12-M3]

ID42, ID60, ID12 and ID85 have a second set: "Warm-up Enrichment - Nominal (new)", "Warm-up Enrichment - Multiplicative (Idle) (new)", "Warm-up Enrichment - Multiplicative (above Idle) (new)", "Warm-up Enrichment - Additive (new)", and "Fuel Enrichment - Additive Factor (Secondary Air Inactive) (new)" (0.25). [dio: ID60/Warm-up Enrichment - *] When the DME uses which set is not published [assumed: it depends on secondary air]. "Warm-up Enrichment - Additive (new)" counts around 1: 0.90 to 1.10 in the ID60 image, 0.78 to 0.98 in ID12-M3. Nominal x multiplicative + this gives the whole factor [assumed: like catalyst heating below]. [bin: ID60-328i, ID12-M3] If warm-up changes do nothing in these families, change the other set.

Catalyst heating, all families: `ip_ti_ch__n__maf` ("CH - Fuel Enrichment - Nominal") x `ip_ti_tco_ch_is__tco` ("CH - Fuel Enrichment - Multiplicative (Idle)") at idle or `ip_ti_tco_ch__tco` ("CH - Fuel Enrichment - Multiplicative (above Idle)") above idle, plus `ip_ti_fac_ch__tco__t_ast` ("CH - Fuel Enrichment - Additive"). [rr: ID60/CH - Fuel Enrichment - Nominal] The additive table counts around 1: Diolum shows 0.87 to 0.96 (ID12 1.0 to 1.13), Rustle shows the same bytes as -13 to -4 %. [dio: ID60/CH - Fuel Enrichment - Additive] [rr: ID60/CH - Fuel Enrichment - Additive] [bin: ID60-328i, ID12-M3] So 0.87 is 13 % **less** fuel, not 87 % more. A 0 there does not switch the function off; it cuts fuel. `ip_ti_wup__n__maf` and `ip_ti_ch__n__maf` share their axes. [dio: ID60/CH - Fuel Enrichment - Nominal]

`ip_ti_is__n_dif_cor` ("Fuel Injection - Idle - ISR Correction (vs RPM Error) (new)") adds fuel at idle when rpm is off target: -6 to +15 % in the ID60 image, 0 to +14 % in ID12-M3. [bin: ID60-328i, ID12-M3] If the idle hunts after a cam change it takes part in it.

## Throttle changes

Holds for all families. All are factors; none changes with the injectors.

| Item | What it does |
| --- | --- |
| `ip_ti_fac_pvs_ae__tco__pvs_grd` ("Fuel Enrichment - Increasing TPS") | first enrichment by coolant and throttle speed, up to 1.99 (ID12 1.42) |
| `id_maf_fac_pvs_ae__maf` ("Fuel Enrichment - Increasing TPS - Initial") | weight of it by load |
| `ip_ti_fac_ae__n__maf` ("Fuel Enrichment - Increasing Load - Initial") | enrichment for rising load |
| `ip_ti_fac_tra_ae__maf_quo__tco` ("Fuel Enrichment - Increasing Load - Nominal") | the same by load ratio and coolant |
| `ip_ti_cycnr_ae__n__tco` ("Fuel Enrichment - Increasing Load - Initial Session Denominator") | how long, in 120 degree segments, 225 to 1284 (ID12 230 to 1070) |
| `ip_ti_fac_cr_ae_1__cyc` ("Fuel Enrichment - Increasing Load - Reduction Gradient (Low ECT)"), `ip_ti_fac_cr_ae_2__cyc` ("Fuel Enrichment - Increasing Load - Reduction Gradient (Normal ECT)") | fade, cold and warm. Switch at `c_tco_cr_ae` ("Fuel - Correction Table ECT Threshold (new)") 72.75 C (ID12 80.25) |
| `ip_ti_fac_pur__n__maf` ("Fuel Enleanment - Decreasing TPS"), `ip_ti_fac_tra_pur__maf_quo__tco` ("Fuel Enleanment - Decreasing TPS - Multiplicative") | less fuel on a closing throttle |

[bin: ID60-328i, ID12-M3]

Lean only in the first few cycles of a tip-in: "Increasing TPS". Lean while load is still rising: "Increasing Load". The load axes end at 523 mg/stroke. [bin: ID60-328i]

## Overrun fuel cut

Holds for all families.

| Item | ID41, ID59, ID60 | ID42 | ID12 |
| --- | --- | --- | --- |
| `ip_n_min_puc__tco` ("Fuel Restore - RPM"), cold to hot | 1600 to 1024 | 1600 to 928 | 1600 to 1024 |
| `ip_n_min_accin_puc__tco` ("Fuel Restore - RPM (AC on)") | 1600 to 1056 | 1600 to 960 | 1600 to 1056 |
| `c_n_hys_max_puc` ("Fuel Cut - RPM Hysteresis (Maximum)") | 928 | 928 | 928 |
| `c_n_hys_min_puc` ("Fuel Cut - RPM Hysteresis (Minimum)") | 224 | 224 | 160 |
| `c_cycnr_hys_puc` ("Fuel Cut - Hysteresis Delay Counter"), segments | 1080 | 1080 | 240 |
| `c_tco_min_puc_st` ("Fuel Cut - Hysteresis - ECT Threshold") | 60.75 C | 60.75 C | 120 C |
| `c_n_hys_puc_st` ("Fuel Cut - RPM Hysteresis (below ECT Threshold)") | 5600 | 2016 | 1536 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

Fuel returns at the restore speed. With the throttle closed the cut begins above restore speed plus hysteresis. Each cut starts the delay counter: while it runs the maximum applies, once it is 0 the minimum. [rr: ID60/Fuel Cut - RPM Hysteresis (Maximum), ID60/Fuel Cut - Hysteresis Delay Counter] ID60 warm: normally a cut above 1024 + 224 = 1248 rpm, but shortly after an earlier cut only above 1952. That is not a fault. The cut also needs rpm above `c_n_max_stall` ("Intercept - RPM"): 1248, ID12 2240. [rr: ID60/Fuel Cut - RPM Hysteresis (Maximum)] [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] More: [limits.md](limits.md#overrun-fuel-cut).

- Cut off completely: raise the restore speed above the limiter. The table ends at 8160 rpm (one byte x 32).
- After a start below 60.75 C coolant the "below ECT Threshold" value replaces the maximum. [rr: ID60/Fuel Cut - RPM Hysteresis (below ECT Threshold)] 5600 rpm on top of the restore speed means no cut on a cold ID60 engine while the delay counts (`c_cycnr_hys_puc_st` ("Fuel Cut - Hysteresis Delay Counter (below ECT Threshold)"), 5500 segments, 9000 in the other families). [bin: ID60-328i, ID41-328i, ID59, ID42-alpina, ID12-M3]
- The restore speed must stay above idle target plus a margin, or the engine dips on the way to idle. See [idle.md](idle.md).
- Four ms tables over coolant shape the return: `id_ti_add_stall__tco` ("Fuel Injection - Overrun Exit Correction A (vs ECT) (new)") when the DME catches a stall, `id_ti_add_rae__tco` ("Fuel Injection - Overrun Exit Correction B (vs ECT) (new)") on return with acceleration, `id_ti_add_rpl__tco` ("Fuel Injection - Overrun Exit Correction C (vs ECT) (new)") at part load, `id_ti_add_ris__tco` ("Fuel Injection - Overrun Exit Correction D (vs ECT) (new)") at idle. [xdf: id_ti_add_stall__tco, id_ti_add_rae__tco, id_ti_add_rpl__tco, id_ti_add_ris__tco] They follow the injectors.

## Catalyst protection enrichment

Holds for all families. It is a second rich mixture, active **in closed loop range too, depending on load and rpm**. It is the only steady enrichment that answers to load.

- `ip_maf_min_cop__n__iga_dif` ("COP - Minimum Load"): active above this load. Axis is ignition retard against the base: more retard, earlier. [xdf: ip_maf_min_cop__n__iga_dif]
- `c_iga_min_cop` ("COP - Minimum Ignition Correction") is 0 in all images. Rustle's text: with that value catalyst protection is active only while the ignition correction from knock control and ECT/IAT compensation is below 0. [rr: ID60/COP - Minimum Ignition Correction] [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] That is the only source, and the tables also hold real values in the 0 degree column (below). If the comparison includes 0, protection starts by load alone. Treat "needs retard" as [assumed: one definition text / wideband on a pull with 0 correction above the 0 degree load].
- `ip_ti_cop__n__maf` ("COP - Fuel Enrichment - Nominal"): factor over rpm and load.
- `ip_ti_cop_iga__iga_dif` ("COP - Fuel Enrichment - Additive"): added, counts from 0 (not around 1 like the two above), negative at small retard.
- Result = nominal + additive, not below 0. [rr: ID60/COP - Fuel Enrichment - Additive]
- `c_ti_inc_cop` ("COP - Fuel Enrichment - Step Size") 0.0117 per step, `c_maf_hys_cop` ("COP - Minimum Load Hystersis") 27 mg/stroke (ID42, ID12 22). [bin: ID60-328i, ID42-alpina, ID12-M3]

ID60-328i:

| rpm | Min. load at 0 deg | at -3 deg | at -15 deg | Nominal at 577 mg/stroke |
| --- | --- | --- | --- | --- |
| 3008 | 899 | 899 | 659 | 0.106 |
| 4000 | 703 | 577 | 272 | 0.273 |
| 4992 | 414 | 381 | 234 | 0.434 |
| 6016 | 294 | 272 | 163 | 0.586 |

[bin: ID60-328i]

Example, 6016 rpm, 577 mg/stroke: 3 degrees of retard gives 0.586 - 0.238 = 0.348, lambda 0.74. At -15 degrees the additive part is 0: 0.586, lambda 0.63. At 0 degrees it would be 0.586 - 0.277 = 0.309, lambda 0.76. A knocking engine that pulls timing therefore goes very rich as well. [bin: ID60-328i]

- Highest nominal value: 0.50 (ID41, ID59), 0.605 (ID60-528i), 0.44 (ID42, ID12). [bin: ID41-328i, ID59, ID60-528i, ID42-alpina, ID12-M3]
- To switch it off set the minimum load to the end of the scale (raw 255, 1389 mg/stroke) in every cell. Lowering the enrichment to 0 works too.
- Full load and catalyst protection can both apply at full throttle. Whether they add or the larger wins is not in the sources. Measure lambda before you change either.

## Injection timing and small items

Holds for all families.

- `ip_soi__n__ti` ("Injection Timing - Angle (vs RPM/Injection Time) (new)"): start angle over rpm and ms, with corrections for VANOS (`ip_soi_ivvt__n__ti` ("Injection Timing - VANOS Correction (new)")) and coolant (`ip_soi_tco__tco` ("Injection Timing - ECT Correction (new)")). Its ms axis ends at 45. [bin: ID60-328i]
- "Fuel Injection - Trim per Cylinder (new)": six cells, 100 = neutral, 100 in every image. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] A place to correct one lean cylinder, if you measure per cylinder.
- `c_ti_cor_cop` ("Rev Limiter - Catalyst Protection Fuel Factor (new)") 0.15 and `c_ti_cor_vs_max` ("Vehicle Speed Limiter - Fuel Factor (new)") 0.15 to 0.22: fuel factors of the limiters. [bin: ID60-328i, ID12-M3] See [limits.md](limits.md).

## Flaws to look for

- Full load table edited through the wiki's lambda or AFR view: factors around 0.6 instead of 0.18.
- Enrichment table raised, throttle threshold left at 119.5 (ID41, ID59): no effect from 1120 to 3600 rpm.
- Threshold set to 0 to force open loop: then the enrichment applies at idle and cruise too.
- Base map richer at high load to get power fuel while the full load factor stays: both apply at full throttle, and at part throttle the lambda controller takes the richness out and learns it as a trim.
- Base map changed, VANOS correction forgotten.
- Catalyst protection forgotten: mixture richer than the full load table explains from about 4000 rpm on, whenever knock retard or hot intake air pulls timing.
- Restore speed of the overrun cut below idle target.
- Base map in ms copied from ID42 or from another injector.

## What a log shows

- Overrun cut on the ID59 car: front sensor of bank 2 at 4.8 V with the throttle at 0 from 4074 down to 921 rpm. Lean reads **high** on MS41, see [lambda.md](lambda.md). [log: car-revtest.csv]
- Fuel after a snap opening: the same sensor falls to 0.50 V at 2942 rpm and 27 % throttle (32 degrees). That is below the full load angle, so it is the throttle and load enrichment. [log: car-revtest.csv]
- "Full Load" is a logger channel, but on the ID59 car it reads as set at idle, so it is no proof there. [ldef: Full Load] [log: car-b1fixed.csv] Tell full load from the front sensor (steady low), the controller (stops) and the injection time.
- Controller still moving at high load: closed loop, lambda 1, no full load enrichment.
- Cold log: warm-up factors hide the base map. Judge base cells only above 80 C coolant. The warm-up weight is 0 from 84.75 C; at 80 C up to 2 % is left at high load, under 0.5 % at light load. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3]
