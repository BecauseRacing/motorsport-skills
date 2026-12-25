# BMW MS45: Load, MAF and the intake manifold model

Contents (read only the section you need):

- Units and conversions
- The load axis scaling error in the XDFs
- Factors with few digits
- From MAF voltage to load
- The intake manifold model
- Pressure quotient and the ambient pressure controller
- DISA in the model
- Substitute load and MAF diagnosis
- Ceilings of every load and airflow item
- Correcting a MAF curve
- E60 software
- What a log shows
- Flaws to look for

## Units and conversions

MS45.0 and MS45.1.

- Load is air mass per cylinder stroke, in mg/stk. A six-cylinder has three strokes per revolution, so `load = kg/h x 5555.6 / rpm` and `kg/h = load x rpm / 5555.6`. Example: 610 kg/h at 6000 rpm is 565 mg/stk. [assumed: arithmetic from the units, a log with both channels confirms it]
- 16-bit load: 0.021195 mg/stk per count, end 1389 mg/stk. 8-bit load: 5.447 mg/stk per count, end 1389 as well. [xdf450: ip_maf_sp, ip_tqi_ref_mon; xdf451: ip_maf_sp, ip_tqi_ref_mon]
- MAF curve: 0.015625 kg/h per count, end 1024 kg/h. Other airflow items use 0.03125, end 2048. [xdf450: id_maf_tab, c_maf_max_diag; xdf451: id_maf_tab, c_maf_max_diag]
- Relative load (%) divides by `c_maf_ref`: 600 mg/stk in B30, M56 and the 4560BO AA group, 500 in the other B25 images. A relative load of 100 % is not the same air mass in every image. [bin: 4560BO00S0LA2B, 4560BO00S0AA2O, 4560BO00S0KA2B, 4570LO00S04J2R, 4570LO00S05J2R]
- Engine names of 4560BO images (LA2B, CA2R = B30; KA2B, AA2O = B25) follow the injector constant and are [assumed]. The `0A*` images are probably M54B22, which has the same constant. See [software.md](software.md#ms450-4560bo-code-letters).

Convert the boost target to mg/stk at each rpm before you touch a table. All axes that end too early are found by that number, not by kg/h.

| rpm | 400 kg/h | 600 kg/h | 800 kg/h | 1024 kg/h |
|---|---|---|---|---|
| 3000 | 741 | 1111 | 1481 | 1896 |
| 4000 | 556 | 833 | 1111 | 1422 |
| 5000 | 444 | 667 | 889 | 1138 |
| 6000 | 370 | 556 | 741 | 948 |
| 7000 | 317 | 476 | 635 | 813 |

Values over 1389 cannot be stored. Below about 4095 rpm the load limit of 1389 comes before the MAF limit of 1024 kg/h, above it the MAF limit comes first. [assumed: arithmetic from the two limits]

## The load axis scaling error in the XDFs

Both published XDFs. Read this before you judge an axis.

Some load axes are stored in 8 bits but carry the 16-bit factor 0.021195. TunerPro then shows 0 to 4.3 mg/stk where the DME means 0 to 1100. The true value is `shown x 257`, which is `raw x 5.447`. Counted by address, there are 19 such axes in the MS45.0 XDF and 21 in the MS45.1 XDF. Axes are shared, so 34 and 46 table axes are affected. [xdf450: ip_ti_fac_pos_fast_wf__n__maf; xdf451: ip_ti_fac_pos_fast_wf__n__maf]

Proof: every one of these axes is preceded by a length byte, and that byte equals the number of points in all 72 images. The cells are therefore really one byte wide, and one byte at 0.021195 could never pass 5.4 mg/stk. With 5.447 all of them rise steadily and end at 218 to 752 mg/stk, like the correct axes beside them (only `ip_maf_sub_thd_mon` ends at 1100). [bin: 4560BO*, 4570LO*]

Example: `ip_ti_fac_pos_fast_wf__n__maf` shows an axis of 0.297, 0.487, 0.678, 1.060, 1.463, 1.653, 2.035, 2.437. The real axis is 76, 125, 174, 272, 376, 425, 523, 626 mg/stk. [bin: 4570LO00S04J2R]

Tables with such an axis include `ip_ti_wup__n__maf`, `ip_ti_fac_pos_slow_wf__n__maf`, `ip_iga_ref_vvt__n__maf`, `ip_lamb_ref__n__maf`, `ip_iga_ref_temp__n__maf`, `ip_iga_tra_knk`, `ip_vls_sp_dly__n__maf` (MS45.0) and `ip_vls_sp_lam_adj_1` (MS45.1). [xdf450: ip_iga_ref_vvt__n__maf, ip_vls_sp_dly__n__maf; xdf451: ip_iga_ref_vvt__n__maf, ip_vls_sp_lam_adj_1]

Rule: an 8-bit load axis that ends below 5 mg/stk is this error. Fix the axis equation to `5.447059 * X` in your copy of the XDF, in every table that uses the axis. One 16-bit axis also ends low, at 2.29: `ip_iga_ref_egr_fac__n__maf` and `ip_fac_iga_ref_egr_lamb`. The first table is all 0, leave both alone. [bin: 4570LO00S04J2R, 4560BO00S0LA2B] Do not type real mg/stk values into the uncorrected axis: 600 does not fit in 8 bits at factor 0.021195.

## Factors with few digits

Both XDFs and RomRaider print factors with six decimals. Small factors lose digits, and the screen value is off by a constant ratio. The true factors are powers of two:

| Printed | True | Screen reads | Items on these pages |
|---|---|---|---|
| 0.000031 | 1/32768 = 0.00003052 | 1.6 % high | `ip_mff_cor_1`, `ip_mff_cor_2`, `ip_eff_vol_slop_amp`, `ip_eff_vol_ofs_amp`, `c_fac_maf_max_vim` |
| 0.000015 | 1/65536 = 0.00001526 | 1.7 % low | `c_pq_amp_ctl`, `c_pq_sp_max`, `c_pq_thd` |
| 0.000002 | 1/524288 = 0.000001907 | 4.9 % high | `c_mff_fac`, see [fuel.md](fuel.md) |
| 0.000006 | not settled | 0 to 4 % high | injector constants, see [injectors.md](injectors.md) |

[xdf450: ip_mff_cor_1, c_pq_sp_max, c_mff_fac, c_fac_mff_ti_stnd_1; xdf451: ip_mff_cor_1, c_pq_sp_max, c_mff_fac, c_fac_mff_ti_stnd_1]

Evidence: with the true factor the stock values become round numbers. `c_pq_sp_max` 0.934 is 0.950, `c_pq_amp_ctl` 0.786 is 0.800, `c_fac_maf_max_vim` 0.711 is 0.700, `ip_eff_vol_slop_amp` 1.016 is 1.000. [bin: 4560BO00S0KA2B, 4570LO00S05J2R] [assumed: powers of two, from the round values]

So a neutral `ip_mff_cor_1` or `ip_eff_vol_slop_amp` cell reads **1.016** on screen. Typing 1.000 there takes 1.6 % away. This page gives screen values. `ms45_bin.py` corrects the 0.000031 and 0.000015 rows and prints a note: it shows and takes the true values, 1.000 for neutral and 0.950 for a `c_pq_sp_max` of 0.934.

## From MAF voltage to load

MS45.0 and MS45.1.

1. The MAF voltage is read in 8 bits. One count is about 19.5 mV: 5 V / 256 in the log channel, 5 V / 255 in the voltage axes of the XDF. The two differ by 0.4 %. [adx: MAFVOLTAGE; xdf450: ip_tia__v_tia]
2. `id_maf_tab` turns the count into kg/h. It has 256 cells shown as 16 x 16; cell number = row label + column label. [xdf450: id_maf_tab; xdf451: id_maf_tab]
3. `ip_fac_maf_kgh_cor` multiplies the result. It has 16 points over airflow, up to 550 kg/h, in the `0C*` images of 4560BO up to 660. [xdf450: ip_fac_maf_kgh_cor; xdf451: ip_fac_maf_kgh_cor]
4. Airflow and rpm give load.

`ip_fac_maf_kgh_cor` is easy to miss, because the wiki does not name it. It is 0.953 at every point in the E46 B30 images of 4570LO, and 1.0 in the B25, M56 and E83 LJ/LQ images and in all 4560BO images. [bin: 4570LO00S04J2R, 4570LO00S0LJ2B, 4570LO00S05J2R, 4560BO00S0LA2B, 4560BO00S0CA2R]

Consequence: if you copy `id_maf_tab` from a 4560BO image to a US B30 4570LO image, the airflow is read 4.7 % low unless you copy the factor too. The `0C*` images of 4560BO have the same curve as the US B30 of 4570LO, cell for cell, but factor 1.0. [bin: 4560BO00S0CA2R, 4570LO00S04J2R] [assumed: that the factor multiplies, from its description]

Stock curve, a few cells:

| Cell | about V | B30 E46 (04J2R) | B30 (LA2B) | B25 (KA2B) |
|---|---|---|---|---|
| 128 | 2.50 | 122.7 | 122.1 | 93.1 |
| 192 | 3.75 | 402.5 | 399.7 | 328.4 |
| 245 | 4.79 | 1024 | 1024 | 862 |

[bin: 4570LO00S04J2R, 4560BO00S0LA2B, 4560BO00S0KA2B]

The B30 curve hits the 16-bit end at cell 245, M56 at cell 247. The KA2B curve ends at 969.5 kg/h in cell 255, the other B25 curve at 993. The B30 sensor table therefore has no headroom: every count above 244 reads 1024. [bin: 4570LO00S04J2R, 4560BO00S0KA2B, 4560BO00S0AA2O, 4570LO00S05J2R, 4570LO00S0OI3N]

The wiki notes that MS45 uses a different MAF sensor from MS42 and MS43. Do not paste the M54B30 curve of an MS43 page. [wiki: Aftermarket Upgrade Sensor Data#BMW M54B30 MAF Sensor]

The RomRaider definition has a second view of the curve, "MAF Sensor Scaling (2048 kg/hr)", with `x/32`. That view belongs to a patched program. On a stock program one count is 1/64 kg/h, so use the 1024 view. The wiki's patch page covers MS42 and MS43 only. RomRaider has a patch for the MPC file of program `4570LO02S`; none is published for 456BO02S (MS45.0). See [flashing.md](flashing.md#the-2048-kgh-patch-in-the-mpc-file). [rr: 4570LO00/MAF Sensor Scaling (2048 kg/hr); wiki: 2048kg h MAF Sensor Switch; repo: pazi88/Siemens_ms45_RR-definitions/RR-definitions/MS45 ECU Definitions.xml]

## The intake manifold model

MS45.0 and MS45.1. The model answers two questions: how much air the cylinders take at a given manifold pressure, and how far the throttle must open for a load. It serves both throttle control and fuelling. [wiki: Siemens MS45#Intake Manifold Model]

There is no manifold pressure sensor in the stock system: the inventory has no input curve for one. Every "MAP" value is modelled. [assumed: no item for a sensor curve in either XDF, only ambient pressure curves]

The form is a straight line:

`flow into cylinders (kg/h) = slope x manifold pressure (hPa) - offset`

[assumed: from the units kg/(h*hPa) and kg/h and the item names; a log of load, MAP and cam positions confirms the sign]

| Part | DISA open (VIM_AV 0 %) | DISA closed (VIM_AV 100 %) | Axes |
|---|---|---|---|
| Slope from overlap | `ip_eff_vol_slop_cam_vo` | `ip_eff_vol_slop_cam_vo_vim` | rpm x valve overlap |
| Slope from intake cam | `ip_eff_vol_slop_cam_in` | `ip_eff_vol_slop_cam_in_vim` | rpm x intake cam position |
| Offset | `ip_eff_vol_ofs` | `ip_eff_vol_ofs_vim` | rpm x valve overlap |
| Wide open throttle slope | `ip_eff_vol_slop_max` | same table | rpm |
| Wide open throttle offset | `ip_eff_vol_ofs_max` | same table | rpm |

[xdf450: ip_eff_vol_*; xdf451: ip_eff_vol_*]

- Total slope = overlap slope + intake cam slope. The intake cam part is a correction around zero: -0.056 to +0.054 in 04J2R, and about zero at the last axis point, 126 deg CRK. Only the US E46 B30 images of 4570LO and the `0C*` images of 4560BO use it. In all others both intake cam tables are flat at -0.0006, which is zero. [bin: 4570LO00S04J2R, 4560BO00S0CA2R, 4570LO00S0LJ2B, 4570LO00S05J2R, 4570LO00S0OI3N, 4560BO00S0LA2B, 4560BO00S0KA2B, 4560BO00S0AA2O]
- Ambient corrections: `ip_eff_vol_slop_amp` (flat 1.016 on screen in M54 images, which is 1.0: no correction; 0.987 to 1.168 in M56) and `ip_eff_vol_ofs_amp`. The axes end at 1100 hPa, in M56 at 1050. [bin: 4570LO00S04J2R, 4570LO00S0OI3N]
- Temperature corrections: `ip_eff_tco_fac__n_32__maf` and `ip_eff_tia_im_fac__n_32__maf`. Their load axes end at 660 mg/stk. [bin: 4570LO00S04J2R]
- Manifold volume for the filling delay: `ip_vol_im` is flat 9.19 dm3 in 04J2R, `ip_vol_im_neg` and `ip_vol_im_is_neg` 9.19 to 10.5, `ip_vol_im_is` 5.0 to 9.19. When the plenum volume changes, scale all four by the ratio and keep their shape. [bin: 4570LO00S04J2R]
- The wiki lists only three of the tables: slope at wide open throttle and the two overlap slopes. It leaves out the intake cam slopes and the offsets. For a percentage change of breathing, scale both slope parts by the same factor. Leave the offset for later: it stands for residual gas, not for flow. [wiki: Siemens MS45#Intake Manifold Model] [assumed: the meaning of the offset]

Range of a slope: 0.000184 per count. The wide open throttle table is unsigned and ends at 12.06. The others are signed and end at about +6.03. Stock values are below 0.75, so the model has room for a factor of eight. [xdf451: ip_eff_vol_slop_max, ip_eff_vol_slop_cam_vo]

Stock `ip_eff_vol_slop_max` at 6000 rpm: 0.664 (B30), 0.578 (B25, KA and 05J2R), 0.527 (AA2O). [bin: 4570LO00S04J2R, 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S05J2R, 4560BO00S0AA2O]

**Worked check.** 04J2R, 6000 rpm, DISA open, 33 deg overlap, intake cam near the end of its axis: slope 0.650, offset 37 kg/h, temperature and ambient corrections left out. At 1000 hPa: 0.650 x 1000 - 37 = 613 kg/h, which is 567 mg/stk. That is a plausible full-load value for a 3.0 litre, so the straight-line form fits. [bin: 4570LO00S04J2R] [assumed: the formula]

## Pressure quotient and the ambient pressure controller

MS45.0 and MS45.1. The pressure quotient is manifold pressure divided by ambient pressure.

| Item | Job | Values |
|---|---|---|
| `c_pq_amp_ctl` | switch from throttle area control to pressure control | 0.786; 0.614 in US E46 B30 and CA2R; 0.659 in M56 |
| `c_pq_sp_max` | quotient threshold of the setpoint | 0.934; 0.973 in M56 |
| `c_pq_thd` | threshold for the pressure calculation | 0.954 to 0.968 |

[bin: 4560BO00S0LA2B, 4560BO00S0CA2R, 4570LO00S04J2R, 4570LO00S0OI3N]

These are screen values. The true ones are 1.7 % higher: 0.800, 0.625 and 0.670; 0.950 and 0.990; 0.970 to 0.985. See "Factors with few digits".

If the modelled air is too low against the real flow, the throttle goes fully open too early in the pedal travel. If it is too high, the throttle never opens fully. [wiki: Siemens MS45#Intake Manifold Model]

Near full load the DME corrects its ambient pressure until model and MAF agree. The integral part may move +-340 hPa (`c_amp_mdl_dif_i_max`, `c_amp_mdl_dif_i_min`). The plausibility check trips at +-150 hPa (`c_amp_mdl_dif_max`, `c_amp_mdl_dif_min`). [bin: 4570LO*, 4560BO*] [assumed: how the controller uses the difference]

A learned ambient pressure that differs from the weather is therefore a model or MAF error, not a sensor fault. [assumed: follows from the controller above]

The ambient sensor itself has two curves, `ip_amp_raw_1__v_amp` (Motorola part) and `ip_amp_raw_2__v_amp` (Infineon part). They end at 1130 and 1140 hPa. The ambient value itself is limited by `c_amp_max`, 2000 hPa. [xdf451: ip_amp_raw_1__v_amp, ip_amp_raw_2__v_amp; bin: 4570LO00S04J2R]

## DISA in the model

MS45.0 and MS45.1. Two rpm thresholds and one load threshold make six zones. Each zone has a valve duty (`c_vimpwm_1` to `c_vimpwm_6`) and a model state (`c_vim_av_1` to `c_vim_av_6`). The two sets must agree. [wiki: Siemens MS45#DISA Maps]

| Item | B30 | B25 | AA2O | M56 |
|---|---|---|---|---|
| `c_n_vim_l` rpm | 2400 | 2420 | 2538 | 320 |
| `c_n_vim_h` rpm | 4050 | 4060 | 4160 | 4115 |
| `c_n_vim_hys` rpm | 32 | 30 | 30 | 32 |
| `c_fac_maf_max_vim` | 0.635 | 0.711 | 0.711 | 0.609 |

[bin: 4570LO00S04J2R, 4560BO00S0KA2B, 4560BO00S0AA2O, 4570LO00S0OI3N]

- `c_fac_maf_max_vim` reads 1.6 % high: 0.635 is 0.625, 0.711 is 0.700, 0.609 is 0.600.
- Stock M54: zones 1 to 4 are 100 %, zones 5 and 6 are 0 %. M56 also has 0 % in zone 1. [bin: 4570LO00S04J2R, 4570LO00S0OI3N]
- Five B30 images have 0 % in all six zones, duty and model state: `01O0R`, `01R1R`, `03O0R`, `03R1R` and `0CO0R`. No DISA item has an effect there, not even `c_n_vim_h`. [bin: 4570LO00S01O0R, 4570LO00S01R1R, 4570LO00S03O0R, 4570LO00S03R1R, 4560BO00S0CO0R]
- **All other stock M54 images react only to `c_n_vim_h`.** Zones 1 to 4 are equal, so moving `c_n_vim_l` or the load threshold changes nothing. To use them, first give the zones different values, in both item sets. [bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S04J2R] [assumed: which zone lies where]
- 100 % means the valve is closed and the manifold volume is smaller. [wiki: Siemens MS45#Intake Manifold Model]
- The wiki names an item "c_n_vim_l_hys". Neither XDF has it. The hysteresis is `c_n_vim_hys`, one value for both thresholds. [xdf450: c_n_vim_hys; xdf451: c_n_vim_hys]
- Valve removed: copy the `_vim` tables onto the tables without the suffix, or the other way round, for whichever state the manifold now resembles. All three pairs: overlap slope, intake cam slope, offset. Two more items depend on the valve state, see [devices.md](devices.md). Set `c_det_inc_vim` to 0 to stop the driver fault. [wiki: Siemens MS45#Deleted DISA and the Variable Intake Manifold]

## Substitute load and MAF diagnosis

MS45.0 and MS45.1. The DME always compares the MAF with a load built from throttle angle and rpm.

- `ip_maf_1_diag__n__tps_av` holds the substitute load, 16 x 16. Highest stock value in 04J2R: 520 mg/stk. [bin: 4570LO00S04J2R]
- `ip_maf_sub_mon` is the monitoring copy, 8 x 8, highest 528 mg/stk. `ip_maf_sub_thd_mon` is the allowed difference, 152.5 mg/stk. The counter goes up by `c_abc_inc_maf_mon` (2) to `c_abc_max_maf_mon` (24). [bin: 4570LO00S04J2R]
- So a measured load about 150 mg/stk over the substitute is a monitoring fault, not just a trouble code. A naturally aspirated engine stays inside. A boosted one leaves it at the first pull. The change needs the monitoring sum: see [forced-induction.md](forced-induction.md). [assumed: from names, units and values; a log of a boosted car confirms it]
- `c_maf_max_diag` is 890 kg/h in B30 and 750 in B25 and M56. `c_maf_min_diag` is 4 kg/h. Their XDF descriptions are swapped: the "max" item says "min. mass air flow". Go by name and value. [xdf451: c_maf_max_diag, c_maf_min_diag; bin: 4570LO00S04J2R, 4570LO00S05J2R]
- `c_maf_dif_hfm_mdl_mmv`, 35 kg/h, is the allowed averaged difference between MAF sensor and model. [xdf451: c_maf_dif_hfm_mdl_mmv; bin: 4570LO00S04J2R]

## Ceilings of every load and airflow item

What ends first, from low to high. mg/stk unless noted. 04J2R; other images differ in the last points. [bin: 4570LO00S04J2R]

| End | Item | What happens above it |
|---|---|---|
| 500 | `ip_lamb_bas_1`, `ip_lamb_bas_2` | last column is held |
| 523 | knock tables with a `__n__maf` axis | last column is held |
| 550 kg/h | `ip_fac_maf_kgh_cor` | last factor is held |
| 577 | `ip_iga_bas_max_knk__n__maf` (screen: 2.2) | last column is held |
| 600 | cam targets `ip_cam_sp_1_in_pl__n__maf_ivvt` and its group | cams stay at the last target |
| 640 | exhaust temperature model | modelled temperature stops rising |
| 660 | `ip_eff_tco_fac__n_32__maf`, `ip_eff_tia_im_fac__n_32__maf` | last factor is held |
| 700 | `ip_iga_bas_ron_98__n__maf`, `ip_mff_cor_1`, `c_maf_max_mis` | spark no longer falls with load |
| 746 | `ip_tqi_ref_mon`, `ip_iga_ref_mon`; **599 in the B30 images LA2B and LJ2B** | monitored torque stops rising |
| 750 | `ip_tqi_ref__n__maf`, `ip_iga_ref__n__maf` | modelled torque stops rising |
| 890 kg/h | `c_maf_max_diag` | MAF fault |
| 940 | highest cell of `ip_maf_sp` | no higher load can be requested |
| 1024 kg/h | `id_maf_tab` | flow reads flat, mixture goes lean |
| 1389 | every load value | number format ends |

Lower ends elsewhere, in mg/stk:

| | KA2B, 05J2R | AA2O | OI3N |
|---|---|---|---|
| cam targets | 480 | 480 | 440 |
| `ip_mff_cor_1` | 550 | 500 | 500 |
| `ip_iga_bas_ron_98__n__maf` | 600 | 550 | 600 |
| `ip_tqi_ref__n__maf` | 600 | 550 | 596 |
| `ip_tqi_ref_mon` | 599 | 550 | 594 |
| highest cell of `ip_maf_sp` | 683 | 664 | 669 |

`ip_lamb_bas_1` ends at 550 in all 4560BO images. [bin: 4560BO00S0KA2B, 4570LO00S05J2R, 4560BO00S0AA2O, 4570LO00S0OI3N, 4560BO00S0LA2B, 4570LO00S0LJ2B]

An axis can be moved. The hard ends are `id_maf_tab` at 1024 kg/h and the load format at 1389.

Holding the last cell outside an axis is [assumed: normal behaviour of table lookup, a bench run confirms it].

## Correcting a MAF curve

MS45.0 and MS45.1.

1. Set the injector data first. A wrong injector constant looks like a MAF error at every point. See [injectors.md](injectors.md).
2. Log load, mass air flow, MAF voltage, rpm, both short trims and the wideband at steady points. Lambda control must be off, or its correction added to the error.
3. For each point: `airflow factor = measured lambda / target lambda x (1 + total trim)`. Lean (measured above target) means the DME counted too little air, so the factor is above 1.
4. Sort the factors by MAF voltage, not by rpm. Errors that follow voltage belong in `id_maf_tab`. Errors that follow rpm at the same voltage are reversion or cam effects and belong in `ip_mff_cor_1` and `ip_mff_cor_2`.
5. Change `id_maf_tab` in smooth ranges and keep it rising from cell to cell.
6. If the error is one factor everywhere, check `ip_fac_maf_kgh_cor` before the curve.
7. Move the model with the MAF. If the curve now reads 8 % more at the same throttle, scale the slopes at that rpm by the same 8 %, or the two will disagree by 8 % and the ambient controller has to absorb it.
8. Reset the adaptations, then log again.

[assumed: tuning method, built on the signal path above]

**Example.** 4000 rpm, cell 192 (402.5 kg/h in 04J2R). Target lambda 0.89, measured 0.93, trims frozen at 0. Factor 0.93 / 0.89 = 1.045. New cell: 402.5 x 1.045 = 420.6 kg/h. The DME then injects 4.5 % more and measured lambda falls to 0.89. [bin: 4570LO00S04J2R] [assumed: the arithmetic]

New sensor or housing: type the maker's curve, resampled to 256 steps of 5 V / 256 (0.01953 V, the step of the log channel). [adx: MAFVOLTAGE] With a larger housing and the same element, scale the whole curve by the ratio of the cross sections, then correct from logs. [assumed: tuning method]

## E60 software

4560BN00 and 4570LN00. The RomRaider definition gives the MAF curve, both slopes and the offset with DISA on and off, the manifold volumes and the DISA items. Addresses differ from the E46 software. [rr: 4560BN00/MAF Sensor Scaling, 4570LN00/MAF Sensor Scaling, 4560BN00/Slope of the cylinder air-mass flow dependant on VO, DISA On]

Read the values from the file in front of you. The values in this page come from the 4560BO and 4570LO images, which are not E60 software.

## What a log shows

MS45.1 channels of the published TunerPro log definition. [adx: LOAD(MG/STK), MASSAIRFLOW, MAFVOLTAGE, MANIFOLDPRESSU, AMP]

- `Load (mg/stk)` and `Mass Air Flow`: check them against each other with the formula in the first section. A mismatch means a wrong channel definition or an active substitute load.
- `MAF Voltage`: 4.8 V or more with a flat 1024 kg/h is the end of the curve.
- `Manifold Pressure`: this is the model, not a sensor. It cannot prove boost. Log a separate sensor.
- `Ambient Pressure`: drift during a pull shows the controller at work.
- Load that steps to a smooth, throttle-shaped value while MAF voltage moves differently: the DME runs on the substitute.

[assumed: how the faults look, no MS45 log was available]

## Flaws to look for

- A load axis read as 0 to 4.3 mg/stk and "repaired" with values from another image. It is the XDF factor.
- `id_maf_tab` copied between images without `ip_fac_maf_kgh_cor`.
- `id_maf_tab` rescaled for 2048 kg/h (`x/32` view) without a code change. All loads are then half the real value.
- MAF curve changed, manifold model left stock. The throttle and the ambient controller then work against the new curve.
- Only `ip_eff_vol_slop_max` raised. Part load still uses the overlap and intake cam slopes.
- Overlap slopes raised, intake cam slopes left: wrong where the intake cam tables are not flat, see above.
- `ip_mff_cor_1` or `ip_eff_vol_slop_amp` set to 1.000 on screen to "neutralise" it. Neutral is 1.016.
- `c_n_vim_l` or `c_fac_maf_max_vim` changed on a stock M54 file: no effect as long as zones 1 to 4 are equal.
- DISA zones changed in `c_vimpwm_1` to `c_vimpwm_6` but not in `c_vim_av_1` to `c_vim_av_6`.
- An rpm axis of the model changed for one table. Eight tables share it. [xdf451: ip_eff_vol_*]
- MAF errors corrected in `ip_mff_cor_1`. Fuel is then right, but load, spark, cam targets and torque stay wrong.
