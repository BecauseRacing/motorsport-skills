# BMW MS45: injectors

Contents (read only the section you need):

- The items
- The injector constant and its rounding
- Stock constants as flow rates
- New injectors: the calculation
- Global correction factor
- Dead time
- Minimum injection time
- What depends on the injector and what does not
- Fuel pressure
- Boost and fuel pressure
- Order of work
- E60 software
- What a log shows
- Flaws to look for

## The items

MS45.0 and MS45.1.

| Item | Job | Unit |
|---|---|---|
| `c_fac_mff_ti_stnd_1`, `c_fac_mff_ti_stnd_2` | fuel mass to injection time, bank 1 and 2 | ms/(mg/stk) |
| `c_ti_as` | factor on all injection times | - |
| `c_ti_as_cyl[0]` to `c_ti_as_cyl[5]` | factor per cylinder | - |
| `ip_ti_add_dly` | dead time over voltage | ms |
| `c_ti_min`, `c_ti_min_thd` | minimum time and its threshold | ms |
| `ip_fac_ti_prs` | correction for the pressure across the injector | - |
| `c_fup_nom` | nominal fuel pressure | hPa |
| `ip_fup_cor` | fuel pressure correction over voltage and fuel flow | hPa |

[xdf450: c_fac_mff_ti_stnd_1, c_ti_as, ip_ti_add_dly, c_ti_min, ip_fac_ti_prs, c_fup_nom, ip_fup_cor; xdf451: c_fac_mff_ti_stnd_1, c_ti_as, ip_ti_add_dly, c_ti_min, ip_fac_ti_prs, c_fup_nom, ip_fup_cor]

A larger injector needs a **smaller** constant.

## The injector constant and its rounding

The XDF factor of the constant is printed as 0.000006. One digit is left, so from the rounding alone the true factor lies anywhere from 0.0000055 to 0.0000065. Two clues narrow it down. [xdf450: c_fac_mff_ti_stnd_1; xdf451: c_fac_mff_ti_stnd_1]

| Clue | True factor | B30 constant |
|---|---|---|
| Program arithmetic: 0.004 ms per time count, 0.021195 mg per mass count, divided by a power of two (32768) | 0.00000576 | 0.310 |
| `ip_ti_cor_maf_sp_wf` in the US B30 is 0.02186 ms per mg of air. As a lambda 1 time at 1/14.7 to 1/14.9 | 0.00000597 to 0.00000604 | 0.321 to 0.325 |

[bin: 4570LO00S04J2R] [assumed: both derivations; a logged injection time at known load and lambda decides]

So the screen value is right or up to 4 % too high.

What stays exact: every ratio. If you multiply the shown value by 0.535, the DME injects 0.535 times as long. So work with ratios to the stock injector, not with an absolute g/min figure.

Range: 16 bits, end at 0.393 on screen. That is 1.218 times the B30 value, 1.170 times M56, 1.019 times B25. The B25 constant is already 0.386. An injector more than 2 % smaller than the B25 part, or 18 % smaller than the B30 part, does not fit. Use `c_ti_as` above 1 for that rare case. [bin: 4560BO00S0KA2B, 4560BO00S0LA2B, 4570LO00S0OI3N]

## Stock constants as flow rates

Flow in g/min = 60 / constant, because 1/constant is mg per ms, which is g per s. Computed from the screen value; the real flow may be up to 4 % higher.

| Engine | Constant | Flow by formula | Nominal pressure |
|---|---|---|---|
| B30 | 0.32294 | 185.8 g/min | 3500 hPa |
| B25 | 0.38584 | 155.5 g/min | 3500 hPa |
| M56 | 0.33605 | 178.5 g/min | 5000 hPa |

[bin: 4570LO00S04J2R, 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S05J2R, 4570LO00S0OI3N]

**What the B30 value means.** 1 / 0.32294 = 3.097 mg/ms = 3.097 g/s = 185.8 g/min. The published M54B30 injector is 186 g/min static with n-heptane, 254 cc/min at 3.5 bar. [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors]

The match shows that the constant is the static mass flow at nominal pressure, without a large hidden factor. It does not prove the last 4 %: with the other clue the B30 gives 193.6 g/min, and the same injector passes about 4 % more mass of petrol than of the lighter n-heptane. [assumed: one injector only; a second one with a known constant decides]

The constant tells you the engine of an unknown image. It is the same in both banks in all stock images. [bin: 4560BO*, 4570LO*]

## New injectors: the calculation

`new constant = stock constant x stock flow / new flow`

Both flows must be at the same pressure and in the same unit. For the B30: `new constant = 82.0 / (cc/min at 3.5 bar)`.

| New injector, cc/min at 3.5 bar | Constant from B30 | Ratio |
|---|---|---|
| 254 (stock B30) | 0.3229 | 1.000 |
| 350 | 0.2344 | 0.726 |
| 475 | 0.1727 | 0.535 |
| 550 | 0.1491 | 0.462 |
| 750 | 0.1094 | 0.339 |
| 1000 | 0.0820 | 0.254 |

[bin: 4570LO00S04J2R] [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors] [assumed: arithmetic]

Flow at another pressure: `flow x square root of (new pressure / old pressure)`. 440 cc/min at 3.0 bar is 440 x sqrt(3.5 / 3.0) = 475 cc/min at 3.5 bar, which is what the data sheet says. [wiki: Fuel Injector Deadtimes#Siemens DEKA 6900371 440cc/min (42lb/hr)] If the sheet has flows above and below the pressure, start from the nearest and check against the other: a sheet with 380 at 3.0 and 430 at 4.0 bar gives 410 and 402 at 3.5. Take the wiki's figure for that part number if it has one, and correct from the trims.

The page is not consistent about the test fluid: 186 g/min and 254 cc/min give 0.732 g/cc for the B30 injector, while its M52TU entry gives 0.684 g/cc, which is n-heptane. Compare flows of the same fluid, and prefer g/min against g/min. Expect 5 to 7 % otherwise. [wiki: Fuel Injector Deadtimes#BMW M52TU OEM injectors, Fuel Injector Deadtimes#BMW M54B30 OEM injectors]

**Worked example: Siemens DEKA 440 cc (42 lb) on a B30.**

1. Flow at 3.5 bar: 475 cc/min. Ratio 254 / 475 = 0.535.
2. `c_fac_mff_ti_stnd_1` and `c_fac_mff_ti_stnd_2`: 0.32294 x 0.535 = 0.1727.
3. Dead time from the data page: 0.85 ms at 14 V, 0.94 at 12 V, 1.15 at 10 V, 1.88 at 8 V, 4.44 at 6 V. Fill all six columns.
4. Minimum time on the page: 0.501 ms. See the section on minimum time.
5. Check full load. The example in [fuel.md](fuel.md) needs 47.9 mg/stk at 6000 rpm: 47.9 x 0.1727 + 0.85 = 9.1 ms, or 46 % duty instead of 80 %.
6. Check idle. 5.5 mg/stk x 0.1727 + 0.85 = 1.8 ms. That is over the minimum, so idle is safe.

[wiki: Fuel Injector Deadtimes#Siemens DEKA 6900371 440cc/min (42lb/hr)] [bin: 4570LO00S04J2R] [assumed: the idle fuel mass, a log gives the real one]

The wiki reports 0.508 as a good `c_ti_as` for the Bosch 42 lb "green giants", also listed with 475 cc/min at 3.5 bar. The ratio here gives 0.535. The 5 % between them is the size of error to expect from data sheets, test fluids and dead time. Correct it from the trims. [wiki: Siemens MS45#Non Stock Injector Maps, Fuel Injector Deadtimes#Bosch 0280155968 440cc]

## Global correction factor

MS45.0 and MS45.1. `c_ti_as` does the same job near the end of the path. The wiki says to choose one of the two and never both. [wiki: Siemens MS45#Non Stock Injector Maps]

| | `c_fac_mff_ti_stnd_1` | `c_ti_as` |
|---|---|---|
| Storage | 16 bits | 8 bits |
| Step | 0.002 % of the B30 value | 1/128 = 0.78 % of full, 1.5 % at 0.5 |
| Range | any larger injector | 0 to 1.99 |
| Banks | separate | both together |
| Other functions see the right time | yes | no |

[xdf451: c_fac_mff_ti_stnd_1, c_ti_as]

- Use the constant for an injector change. The wiki gives the reason: other calculations use it, for example catalyst heating, diagnosis and torque interventions. [wiki: Siemens MS45#Non Stock Injector Maps]
- 0.508 on `c_ti_as` is exactly 65/128. 0.535 is not reachable: the neighbours are 0.531 and 0.539.
- `c_ti_as` is useful as a test: +5 % for one pull shows whether a lean area is fuel supply (lambda does not move) or calibration (it moves 5 %).
- `c_ti_as_cyl[0]` to `c_ti_as_cyl[5]` are for cylinder differences, for example with a manifold that feeds unevenly. Whether index 0 is cylinder 1 or the first in the firing order is not settled: the XDF only says "cyl. 0". [xdf451: c_ti_as_cyl*]

## Dead time

MS45.0 and MS45.1. `ip_ti_add_dly`: 8 rows of voltage, 6 columns of pressure. The columns run from 2.7 to 15.9 hPa (raw 1 to 6), which is no real fuel pressure. All columns are equal in stock images. Write the same value into all six. [bin: 4570LO00S04J2R, 4560BO00S0KA2B] [assumed: the pressure axis is a stub]

| Volts | 0 and 6 | 8 | 10 | 12 | 14 | 16 | 25 |
|---|---|---|---|---|---|---|---|
| B30, M56 | 4.44 | 1.88 | 1.148 | 0.768 | 0.508 | 0.34 | 0.04 |
| B25 | 3.628 | 1.828 | 1.188 | 0.808 | 0.548 | 0.38 | 0.04 |

[bin: 4570LO00S04J2R, 4570LO00S0OI3N, 4560BO00S0KA2B, 4560BO00S0AA2O]

- The wiki's page for the same B30 injector shows other values (3.328 ms at 6 V, 0.864 at 10 V). For the stock injector keep the MS45 table. [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors]
- **Check wiki data before you type it in.** All values of that B30 table are 3/4 of the MS45 values, so other tables on the page may be on the same short scale. And the DEKA 440 table equals the stock MS45 B30 table at 6, 8, 10 and 25 V, so only its 12 to 16 V values are its own. Prefer the maker's sheet. [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors, Fuel Injector Deadtimes#Siemens DEKA 6900371 440cc/min (42lb/hr)] [bin: 4570LO00S04J2R] [assumed: the scale of the other tables]
- An error in dead time is a fixed time. It hurts at idle and vanishes at full load. 0.1 ms is 6 % at 1.8 ms and 1 % at 9 ms.
- Dead time grows with pressure across the injector. The table cannot follow it, so take the value for your real pressure.
- To find it on the car: hold idle, change system voltage by switching loads on, and watch the trim. Trim that moves with voltage is a wrong slope in this table. [assumed: tuning method]

## Minimum injection time

MS45.0 and MS45.1.

| Image | `c_ti_min` | `c_ti_min_thd` |
|---|---|---|
| B30 | 0.924 | 0.900 |
| B25 | 0.896 | 0.896 |
| M56 | 1.0 | 1.0 |

[bin: 4570LO00S04J2R, 4560BO00S0KA2B, 4570LO00S0OI3N]

**Not settled: which is which on MS45.1.** The published definitions swap the addresses of the two items. The wiki XDF has the minimum at +0x5E0A and the threshold at +0x5E0E; a B30 then reads minimum 0.924, threshold 0.900. RomRaider names the same two addresses the other way round. The wiki text says the threshold should be slightly higher than the minimum, which fits RomRaider. Against it: on MS45.0 XDF and RomRaider agree on +0x5D6C as the minimum, and there a B30 also has minimum 0.924 and threshold 0.900. [xdf451: c_ti_min, c_ti_min_thd] [xdf450: c_ti_min, c_ti_min_thd] [rr: 4570LO00/Minimum Injection Time, 4570LO00/Minimum Injection Time Threshold, 4560BO00/Minimum Injection Time] [wiki: Siemens MS45#Non Stock Injector Maps]

Practical way out: set both to the same value. Both B25 and M56 are delivered like that, so equal values are safe, and the swap no longer matters. [bin: 4560BO00S0KA2B, 4570LO00S0OI3N]

- Value: the maker's minimum time. A sheet that says "without offset" means without dead time. For the DEKA 440 the page gives 0.501 ms. The page's minimum times are pulse width **minus** dead time at 14 V. Whether MS45 compares its limit with the time before or after dead time is not known. If in doubt, use minimum + dead time at 14 V as the start and reduce it while overrun and idle stay stable. [wiki: Fuel Injector Deadtimes, Fuel Injector Deadtimes#Siemens DEKA 6900371 440cc/min (42lb/hr)] [assumed: the method]
- Signs of a value that is too high: rich idle and rich light load that no table can lean out, with the trim at its lower limit.
- `c_ti_min_post_pulse`, 0.3 ms, limits an extra pulse after the main one. [xdf451: c_ti_min_post_pulse] [bin: 4570LO00S04J2R]

## What depends on the injector and what does not

MS45.0 and MS45.1. This is the main difference from a time-based DME: most tables are fuel mass or plain factors. Do not rescale them.

**Times: check or rescale with a new injector**

| Item | What to do |
|---|---|
| `ip_ti_add_dly` | new data, all six pressure columns. Sheets start at 6 V: use that value for the 0 V row too, stock has both equal |
| `c_ti_min`, `c_ti_min_thd`, `c_ti_min_post_pulse` | new data |
| `ip_ti_cor_maf_sp_wf` | cells x ratio; 15.3 to 22.4 ms at 700 mg/stk in B30 images |
| `ip_ti_dif_wf_thd__tco`, `ip_ti_fast_wf_thd__tib`, `ip_ti_slow_wf_thd__tib` | x ratio, and the ms axis of the last two |
| `ip_ti_add_wf_neg_lam`, `ip_ti_add_wf_pos_lam` (MS45.1 only) | x ratio |
| `c_ti_add_wf_dec`, `c_ti_add_wf_min_ldc`, `c_ti_add_wf_sum_max` | x ratio (fuel system diagnosis) |
| `c_ti_add_wf_max_diag_sa`, `c_ti_add_wf_min_diag_sa` | x ratio (secondary air diagnosis) |
| `c_ti_hom_man` | only if you use the fixed time, see [fuel.md](fuel.md) |
| `ip_eoi_bas`, `ip_eoi_bas_is` | ms axis x ratio, so that the end of injection stays at the same load |

[xdf450: ip_ti_cor_maf_sp_wf, ip_ti_*_wf_thd__tib, ip_eoi_bas; xdf451: ip_ti_cor_maf_sp_wf, ip_ti_*_wf_thd__tib, ip_ti_add_wf_*_lam, c_ti_add_wf_*, ip_eoi_bas] [assumed: the advice to rescale, from the unit ms]

`ip_ti_cor_maf_sp_wf` is the one people forget. With injectors twice the size and the stock table, every pedal movement is corrected with twice the fuel.

**Fuel mass: leave alone**

- Start: `ip_mffpr_cst`, `ip_mff_cst`, `ip_mff_lgrd_ast`.
- Adaptation limits: `c_mff_ad_add_max`, `c_mff_ad_add_min`.
- Load threshold of the setpoint wall film: `c_thd_maf_sp_wf`, an air mass.
- Wall film steps: `id_mff_inc_wf`, `id_mff_dec_wf`.

[xdf450: ip_mffpr_cst, ip_mff_cst, c_mff_ad_add_max; xdf451: ip_mffpr_cst, ip_mff_cst, c_mff_ad_add_max]

**Factors without a unit: leave alone**

- `ip_mff_cor_1`, `ip_mff_cor_2`, `ip_ti_cast__tia__tco`, `ip_fac_ti_tco_wup`, `ip_ti_tco_wup__tco__tco_st`.
- Wall film factors `ip_ti_tco_pos_fast_wf__n__tco` and its group. Spray pattern and targeting may still ask for changes, but not by the flow ratio. [assumed: they multiply a mass or a basic time]

**Unknown:** `c_fac_mff_fco`, "transition factor MFF to FCO", 0.0283 in B30 and 0.0292 in B25. It differs by engine, but by far less than the injectors. Probably the fuel consumption output. It does not touch the mixture. [xdf451: c_fac_mff_fco] [bin: 4570LO00S04J2R, 4570LO00S05J2R] [assumed: the purpose]

If start and warm-up go wrong after an injector change, the constant or the dead time is wrong. Do not "repair" `ip_mff_cst`.

## Fuel pressure

MS45.0 and MS45.1. `ip_fup_cor` could describe a pressure that drops with voltage and fuel flow (6 x 6, V x l/h, in hPa). It is 0 in all stock images, and in M56 the axes are 0 too. [bin: 4560BO00S0LA2B, 4570LO00S04J2R, 4570LO00S0OI3N]

`c_fup_nom` is 3500 hPa, in M56 5000. [bin: 4570LO00S04J2R, 4570LO00S0OI3N]

`ip_fac_ti_prs` runs from 1.0 at 3500 hPa to 0.881 at 4500 hPa. Every point follows `square root of (3500 / pressure)`: sqrt(3500 / 4500) = 0.882. In M56 the same rule starts at 5000. [bin: 4570LO00S04J2R, 4570LO00S0OI3N]

So the axis is the pressure across the injector, and it is higher at idle (manifold vacuum) than at full load. That means: the DME assumes a rail pressure that is constant against ambient, not against the manifold. [assumed: from the axis range and the rule]

| Change | What to do |
|---|---|
| Regulator raised from 3.5 to 4.0 bar, same type | constant x sqrt(3.5 / 4.0) = x 0.935. Axis and `c_fup_nom` x 4.0 / 3.5 |
| Regulator with a manifold pressure hose | pressure across the injector is constant: set all of `ip_fac_ti_prs` to 1.0 |
| New injectors, same pressure | nothing |

[assumed: follows from the rule above]

## Boost and fuel pressure

MS45.0 and MS45.1. With the stock type of regulator the pressure across the injector falls by the amount of boost. The table ends at 3500 hPa with 1.0 and holds it. The DME does not see the loss.

| Boost | Pressure across the injector | Missing factor |
|---|---|---|
| 0.3 bar | 3.2 bar | 1.046 |
| 0.5 bar | 3.0 bar | 1.080 |
| 0.8 bar | 2.7 bar | 1.139 |
| 1.0 bar | 2.5 bar | 1.183 |

[assumed: square root rule with 3.5 bar nominal]

Fit a regulator with a manifold hose and flatten the table to 1.0. That is one change and it is right at every point. Moving the axis below 3500 does not help by itself, because the modelled manifold pressure stays near ambient on a stock model. See [forced-induction.md](forced-induction.md).

## Order of work

1. Learning off: six adaptation limits to 0, see [lambda.md](lambda.md#adaptation-the-learned-trims). Otherwise the learned trims hide the error.
2. Note the stock constant and find the engine from it.
3. New flow at real pressure, then the ratio.
4. Constant for both banks.
5. Dead time, all six columns.
6. Minimum times, both the same.
7. ms items from the table above.
8. Clear the learned values. Start, idle, then light load. The trim at idle shows dead time, the trim at cruise shows the constant.
9. Correct the constant by the cruise trim: `new = old x (1 + trim)`. On stock injectors it can grow by 21.8 % (B30), 17 % (M56) or 1.9 % (B25), then the 16 bits are full.
10. Put the six limits back when the trims are small.

[assumed: tuning method]

## E60 software

4570LN00: RomRaider has the constants, dead time and minimum times. 4560BN00: RomRaider has dead time and `c_ti_as`, but no injector constant. For 4560BN00 use the global factor. A search by content puts the constants at +0x58EE and +0x58F0 and the minimum times at +0x5D00 and +0x5D06 [assumed: proof in [e60.md](e60.md#addresses-found-by-content)]. [rr: 4570LN00/Fuel mass flow to injection time - Bank 1, 4560BN00/Injector dead time correction, 4560BN00/Global injection time correction (ALL)]

## What a log shows

MS45.1 log definition. [adx: INJECTIONTIME-, BATTERYVOLTAGE, STFTBANK1, STFTBANK2, FUELPRESSURE, ENGINESPEED]

- Duty = injection time x rpm / 1200 (in %, time in ms). Over 85 to 90 % the injector no longer closes cleanly. Size for more air: needed flow = flow now x air ratio x (time now - dead time) / (time allowed - dead time), with the time allowed at 85 % duty.
- Same trim on both banks at all loads: constant. Trim that shrinks as injection time grows: dead time.
- Trim at the lower limit at idle and injection time that never goes below one value: minimum time.
- `Fuel Pressure` in the log: no fuel pressure sensor on the stock car is documented here. Do not trust the channel before you compare it with a gauge. [assumed: no source for a sensor]

## Flaws to look for

- Constant **raised** for larger injectors.
- Constant and `c_ti_as` both changed for the same injectors.
- Constant changed for bank 1 only: bank 2 runs far rich.
- Flow figures at 3.0 bar used with 3.5 bar rail pressure: 8 % rich.
- Dead time written into one column.
- Start tables scaled by the injector ratio: hard start, because fuel is now cut twice.
- `ip_ti_cor_maf_sp_wf` left stock: rich stumble at tip-in.
- Constant computed as an absolute number from g/min. It can be 4 % off, because the XDF factor is rounded. Use the ratio.
- A constant at 0.393 on screen: the number format has clipped it.
- `c_ti_min` left at 0.92 with 1000 cc injectors: idle needs about 5.5 x 0.082 + 0.95 = 1.4 ms, light overrun fuelling less, so the margin is small.
