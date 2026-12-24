# BMW MS43: MS43X001 custom firmware against stock 430069

Holds for MS43X001 (definition 1.0.0). Features that did not exist before (boost, flex fuel, launch) are in [ms43x-features.md](ms43x-features.md).

Contents (read only the section you need):

- What it is
- The one change that breaks everything
- Item differences in numbers
- Load source
- VE tables
- Convert VO tables to VE
- Injection from scalars
- AFR target
- Full load detection
- Engine speed limiter
- Fixed inputs and outputs
- Serial and logging
- Errors in the published images
- Move a 430069 calibration
- First calibration order
- What a log shows
- Flaws to look for

## What it is

- Custom firmware of the MS4X community, built on 430069. It succeeds the 430069 patchlist: new features go only into this firmware. Released October 2025. [wiki: MS43X Custom Firmware#Changelog; repo: ms4x-net/MS43X-Custom-Firmware/MS43X001/README.md]
- Calibration ID text at 0x70008 is `43X00101` (stock 430069: `43006901`). Check it before you pick a definition. [bin: MS43_MS43X001_*]
- Five images exist: E46 M54B22, M54B25, M54B30 (EU4 and US) and E39 M54B30 EU4. No E53, Z3 or M52TUB28 image in the repository. The wiki also lists Z3 and E39 US files. [repo: ms4x-net/MS43X-Custom-Firmware/MS43X001/README.md; wiki: MS43X Custom Firmware]
- The immobiliser (EWS) logic is removed. The `c_abc_inc_imob` and `c_abc_inc_tout_imob` items no longer exist, so there is nothing to switch off. [wiki: MS43X Custom Firmware#Immobilizer; xdf43: c_abc_inc_imob, c_abc_inc_tout_imob]
- Do not apply the 430069 patchlist to it. The patch addresses belong to the 430069 program. [wiki: TunerPro MS43 Community Patchlist] [assumed: the base bytes must match the 430069 code / compare them in the image]

## The one change that breaks everything

**All engine loads use half the raw resolution, so the load ceiling is 2778 mg/stk instead of 1389.** The addresses did not move. The same raw byte means twice the load.

| Type | 430069 | MS43X001 | Full scale |
| --- | --- | --- | --- |
| 16-bit load | 0.0211948 x raw | 0.04239 x raw | 1389 -> 2778 mg/stk |
| 8-bit load | 5.447 x raw | 10.894 x raw | 1389 -> 2778 mg/stk |
| MAF table `id_maf_tab__v_maf` | 0.015625 x raw | 0.0625 x raw | 1024 -> 4096 kg/h |
| Manifold and ambient pressure | hPa | kPa | same raw, display only |

[xdf43: ldpm_maf_8, ldpm_maf_1, id_maf_tab__v_maf, ldpm_map_1; xdf43x: ldpm_maf_8, ldpm_maf_1, id_maf_tab__v_maf, ldpm_map_1]

Consequences:
- A stock 64K partial written into an MS43X001 ECU doubles every load axis and load threshold, and multiplies the MAF table by four. It also writes old fuel tables over the AFR target and boost data. Never mix partials between the two.
- Copy **decoded values**, never raw bytes, between the two definitions. The one exception is injector dead time, see [below](#move-a-430069-calibration).
- An 8-bit load axis now moves in 10.9 mg/stk steps. Small shifts against stock (up to about 5.5 mg/stk) in the community images are rounding, not tuning. [bin: MS43_MS43X001_E46_M54B30_EU4_LHD]

### Checked in the bytes

- MAF table: the raw values of the M54B30 (EU4, US) and M54B25 images are a quarter of stock. Decoded with 0.0625 they match the stock curve within 0.08 kg/h. So factor and bytes agree. The M54B22 image is the exception, see [errors](#errors-in-the-published-images). [bin: MS43_MS43X001_E46_M54B30_*, MS43_MS43X001_E46_M54B25_EU4_LHD, MS43_MS430069_E46_*]
- The patch byte agrees too. The byte that the MAF patches change at 0x3B4C3 is 4E (1024 kg/h) in stock and 2E in all MS43X001 images. 2E is the value of the 4096 kg/h patch. [bin: MS43_MS43X001_*, MS43_MS430069_E46_M54B30_EU4_LHD; patch43: MAF Sensor Hack 4096kg/h]
- The extended load version of 430069 also doubles its loads (152 items), but its definition keeps 0.015625 for the MAF table. Its program holds the 2048 kg/h change, which needs 0.03125. That definition shows **half** the real airflow. [xdf43ext: id_maf_tab__v_maf, ldpm_maf_8; wiki: Siemens MS43 Extended Load Limit; patch43: id_maf_tab__v_maf (2048kg/h)] [assumed: from patch data and wiki, no extended load image was available / compare the last table cell with 1024 kg/h in stock]

## Item differences in numbers

430069 has 3,745 items, MS43X001 has 3,776. 150 names are gone, 181 are new. 60 of these pairs are only renames at the same address, shape and scale. The rest: 90 items really gone, 121 really new. No common item changed its shape. One changed address (`ldp_toil__toil_pl_mres`, see [errors](#errors-in-the-published-images)). [xdf43: *; xdf43x: *]

### Changed scale: 163 common items

| Count | What | Change |
| --- | --- | --- |
| 144 | Loads in mg/stk: all load axes, thresholds and load tables | x2 |
| 14 | Pressures in hPa | shown in kPa |
| 2 | `id_maf_tab__v_maf`, `id_maf_tab__v_maf_1__v_maf_2` | x4 |
| 2 | `ip_maf_max_isa__pq_turb_sys`, `ip_maf_max_isa_mon` (kg/h) | x2 |
| 1 | `ip_ti_add_dly__vb` (injector dead time) | 0.0427 -> 0.032 ms per bit |

The last row is a definition conflict, not a firmware change. All five images hold the same dead time bytes as their stock twins (M54B30: 104 at 6 V, 12 at 14 V). The stock definition reads 12 as 0.512 ms, MS43X001 as 0.384 ms. The wiki calls 0.032 the correct factor. [xdf43: ip_ti_add_dly__vb; xdf43x: ip_ti_add_dly__vb; wiki: Fuel Injector Deadtimes; bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS43X001_*]

0.042667 ms is probably the right scale for MS43, including MS43X001, and 0.032 looks inherited from MS42. All other injection times count 0.005333 ms on MS43 and 0.004 on MS42; eight of those counts are 0.042667 and 0.032. [xdf43: c_ti_min_iv; xdf43x: c_ti_min_iv; xdf42: c_ti_min_iv] [assumed: from the time base / an oscilloscope on an injector at a known voltage] Detail in [injectors.md](injectors.md#dead-time-which-scale-is-right).

### Renamed, same data and address

| 430069 | MS43X001 |
| --- | --- |
| `ip_iga_ron_98_pl_ivvt__n__maf`, `ip_iga_ron_91_pl_ivvt__n__maf` | `ip_iga_ron98_pl__n__maf`, `ip_iga_ron91_pl__n__maf` |
| `ip_iga_tco_1_pl_ivvt__n__maf` (cold) | `ip_iga_e85_pl__n__maf` |
| `ip_iga_tco_2_is_ivvt__n__maf` / `ip_iga_tco_1_is_ivvt__n__maf` | `ip_iga_ron98_is__n__maf` / `ip_iga_e85_is__n__maf` |
| `ip_cam_sp_tco_2_*` (warm) / `ip_cam_sp_tco_1_*` (cold) | `ip_cam_sp_ron98_*` / `ip_cam_sp_e85_*` |
| `ip_iga_optm_tco_2__n__maf` / `ip_iga_optm_tco_1__n__maf` | `ip_iga_optm_ron98__n__maf` / `ip_iga_optm_e85__n__maf` |
| Start and warm-up tables, for example `ip_ti_cst__n__tco`, `ip_ti_cast__tia__tco`, `ip_ti_wup__n__maf` | same name with `_ron98`, plus a new `_e85` twin |
| `ip_nr_ip_maf__vo` | `ip_nr_ip_ve__vo` |
| `c_abc_inc_maf`, `c_abc_max_maf`, `c_n_min_maf_diag` | `c_abc_inc_load`, `c_abc_max_load`, `c_n_min_load_diag` |
| `c_dtc_safm_0` to `c_dtc_safm_3` | `c_dtc_ff_0` to `c_dtc_ff_3` |

[xdf43: ip_iga_*, ip_cam_sp_tco_*, c_dtc_safm_*; xdf43x: ip_iga_*, ip_cam_sp_*, c_dtc_ff_*]

The old cold and warm table pairs became RON98 and E85 pairs. The warm set lives on as RON98. A cold-engine VANOS or ignition set no longer exists.

### Gone

- Fuel: `ip_tib__n__maf`, the six `ip_ti_tco_*_ivvt*` tables, `ip_ti_fl__n`.
- Load: eight `ip_maf_vo_*__map__n` tables. **Their axis `ldpm_map_1` is still listed, but its bytes (0x75252) now belong to the flex fuel axis `ldp_ff__v_ff` (0x75251): never edit it.** [xdf43x: ldpm_map_1, ldp_ff__v_ff]
- Fallback ignition: `ip_igab__n__maf`, `ip_igab_is__n__maf` (used by 430069 in a VANOS fault). [wiki: Siemens MS43#Map Reduction]
- VANOS: the four cold-to-warm factor tables `ip_fac_cam_sp_*` and 16 position-control and delay tables (`ip_t_ctl_ivvt_*`, `ip_t_fac_*`, `ip_dly_*`, `ip_fac_ctl_ivvt_*`). [xdf43: ip_fac_cam_sp_*, ip_t_ctl_ivvt_*, ip_t_fac_*, ip_dly_*, ip_fac_ctl_ivvt_*]
- Full load by pedal and time: `id_pvs_fl__n`, `id_pvs_fl_ivvt__n`, `id_pvs_fl_vim__n_vim`, `c_pvs_fl_accin`, `id_t_max_fl__gear`, `id_t_max_fl_at__gear`, `c_n_max_fl`, `c_vs_max_fl`.
- Immobiliser, measured exhaust temperature, secondary air MAF, and 20 lambda sensor heater and diagnosis constants. [xdf43: c_tout_imob, c_conf_teg, id_saf_tab__v_saf, c_vls_*]

`ip_fac_pl_ivvt__tco__tco_st` and `ip_fac_is_ivvt__tco__tco_st` are still in the definition although the pairs they blended are gone. Do not expect them to do anything. [xdf43x: ip_fac_pl_ivvt__tco__tco_st, ip_fac_is_ivvt__tco__tco_st] [assumed: no cold/warm pair is left / change them and log]

## Load source

`c_conf_load`: 0 MAP sensor, 1 MAF sensor, 2 alpha-N. All five images ship with 1. [xdf43x: c_conf_load; bin: MS43_MS43X001_*]

| Mode | Chain | Tune first |
| --- | --- | --- |
| 0 MAP | Measured MAP -> VE table -> load | Sensor table, VE, `c_eng_disp` |
| 1 MAF | MAF -> intake model gives a calculated MAP -> VE table -> load | MAF table, intake model `ip_vol_im__n__maf_mes`, VE |
| 2 alpha-N | `ip_maf_1_diag__n__tps_av` -> calculated MAP -> VE table -> load | That table over throttle angle and rpm |

[wiki: MS43X Custom Firmware#Load Acquisition; xdf43x: ip_vol_im__n__maf_mes, ip_maf_1_diag__n__tps_av]

- MAF and MAP have separate inputs. Both can stay connected while you switch `c_conf_load`. [wiki: MS43X Custom Firmware#Load Acquisition]
- The VE tables act in **every** mode. A wrong VE table spoils MAF mode too.
- MAP mode is the right one for boost: the MAF mode MAP is a model, and the boost controller compares against MAP.
- The airflow substitute table `ip_maf_1_diag__n__tps_av` is indexed by throttle angle. It cannot see boost. In MAP mode it is still the limp-home map.

### Load sensor diagnosis

| Item | Default | Note |
| --- | --- | --- |
| `c_map_min_diag` / `c_map_max_diag` | 8.0 / 220.9 kPa | **Raise the maximum above peak boost** |
| `c_maf_min_diag` / `c_maf_max_diag` | 4 / 890 kg/h (B30), 5 / 750 (B25), 4 / 750 (B22) | Raise with a larger MAF |
| `c_abc_inc_load` / `c_abc_max_load` | 2 / 10 | Do not set the increment to 0 |

[bin: MS43_MS43X001_*; xdf43x: c_map_min_diag, c_map_max_diag, c_maf_min_diag, c_maf_max_diag, c_abc_inc_load, c_abc_max_load]

Outside the window the ECU sets DTC 8 and falls back to alpha-N. With `c_abc_inc_load` at 0 it cannot see the fault and does not fall back. [wiki: MS43X Custom Firmware#Load Acquisition] Above 220.9 kPa a healthy sensor becomes a fault, at full boost. Order of limits, margins, log pattern: [forced-induction.md](forced-induction.md#what-clips-and-at-what-boost).

### MAP sensor table

`id_map_tab__v_map_1__v_map_2` (16x16) and `id_map_tab__v_saf` (256x1) are the same bytes. The images hold the curve of the Bosch 0261230119 (20 to 300 kPa). Any other sensor needs its own 256 values: build them from the sensor equation in [sensors.md](sensors.md), which also names one wrong table on the wiki. [xdf43x: id_map_tab__v_map_1__v_map_2, id_map_tab__v_saf; bin: MS43_MS43X001_*]

## VE tables

`ip_map_ve_1__map__n` to `ip_map_ve_8__map__n`: 16 x 16, x = rpm (`ldpm_ve_n`), y = MAP in kPa (`ldpm_ve_map`), value 1.0 = 100 %. All eight share both axes. Stock 430069 had 12 rpm x 8 MAP points and mg/stk. [xdf43x: ip_map_ve_1__map__n, ldpm_ve_n, ldpm_ve_map; xdf43: ip_maf_vo_1__map__n]

`ip_nr_ip_ve__vo` picks the table from valve overlap (`ldp_ve__nr_ip_sd`, degrees crank). Values between two numbers blend two tables. Set all eight entries to 8.0 to run on table 8 only. [wiki: MS43X Custom Firmware#Volumetric Efficiency; wiki: Siemens MS43#Injection Load]

| Table | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Overlap, M54B30 images | 3 | 9 | 15 | 24 | 36 | 48 | 60 | 67.9 |
| Overlap, M54B25 image | 3 | 7.9 | 10.5 | 18 | 28.1 | 38.3 | 48 | 67.9 |
| Overlap, M54B22 image | 3 | 7.9 | 18 | 28.1 | 38.3 | 48 | 58.1 | 67.9 |

[bin: MS43_MS43X001_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B25_EU4_LHD, MS43_MS43X001_E46_M54B22_EU4_LHD]

- The one-table shortcut only fits an engine with fixed cams or a fixed overlap. With working VANOS the same MAP and rpm fill very differently: at 992 rpm and 50 kPa the M54B30 image has 0.71 in table 1 and 0.18 in table 8. [bin: MS43_MS43X001_E46_M54B30_EU4_LHD]
- The MAP axis of the images ends at 125 kPa (B30), 130 (B25), 120 (B22). **For boost, move the upper breakpoints out past peak boost.** Rows are shared by all eight tables, so all eight must be re-sampled. [bin: MS43_MS43X001_*]
- Above the last breakpoint the last VE is held. In MAP mode load still rises with pressure if the firmware multiplies by the measured MAP. [assumed: tables clamp at the edge / log MAFTI against MAP above the last row]
- `c_eng_disp`: 2.979 B30, 2.793 B28, 2.494 B25, 2.171 B22, 1.990 B20 (litres). [wiki: MS43X Custom Firmware#Volumetric Efficiency; bin: MS43_MS43X001_*]
- Temperature corrections still in the definition: `ip_maf_tco_cor__tco` (1.19 at -30 C to 1.00 at 95 C coolant) and `ip_maf_add_tia_fac__tia` (1.20 at -30 C, 0.97 at 30 C, 0.80 at 90 C intake air). [xdf43x: ip_maf_tco_cor__tco, ip_maf_add_tia_fac__tia; bin: MS43_MS43X001_E46_M54B30_EU4_LHD] The second one has no description and nobody states that it corrects the speed density load. Log MAFTI at one MAP and rpm with cold and hot intake air before you trust it.

## Convert VO tables to VE

Load of one cylinder at VE 1.0 is proportional to pressure. Dividing the stock VO tables by the community VE tables at the shared breakpoints gives one constant for each engine:

`VE = VO [mg/stk] / (k x MAP [kPa])`

| Engine | k, mg/stk per kPa | How found |
| --- | --- | --- |
| M54B30, 2.979 l | 5.69 | 609 shared cells with VE from 0.2 up, all within 0.6 % |
| M54B25, 2.494 l | 4.77 | 501 shared cells, all within 0.7 % |
| M54B22, 2.171 l | 4.15 | from displacement; the B22 image does not match |
| M52TUB28, 2.793 l | 5.34 | from displacement |

`k = 1.911 x displacement [l]`. This equals the ideal gas law at 30.7 C for one sixth of the displacement. [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD, MS43_MS43X001_E46_M54B25_EU4_LHD] [assumed: the firmware uses the same constant / compare logged MAFTI with VE x k x MAP on a warm engine]

If you have tuned VO tables, convert them this way and keep your work. Remember that VO axes are in hPa in the stock definition.

## Injection from scalars

The fuel tables in ms are gone. The ECU calculates:

`ti [ms] = 60 x load [mg/stk] / (AFR target x density [kg/dm3] x flow [cm3/min])`

then applies `ip_ti_fac_map__map`, `ip_ti_fac_ti__ti`, the other corrections and dead time. The wiki prints a formula that multiplies by flow and density. Units and the stock tables only agree with the division above. [wiki: MS43X Custom Firmware#Injection] [assumed: unit check / log TIBANK1, MAFTI and AFTARGET]

Check with the B30 defaults: 400 mg/stk, 14.7, 0.72, 272 gives 8.34 ms. Stock `ip_tib__n__maf` has 8.68 ms at 2500 rpm. At 600 mg/stk it is 12.5 against 13.3 ms. So the shipped flow starts 4 to 6 % leaner than the stock tables there, and rich at low load. See [below](#fuel-pressure-reference). [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B30_EU4_LHD]

| Item | Default | Note |
| --- | --- | --- |
| `c_inj_flow` | 272 B30, 225 B25, 210 B22 cm3/min | Flow at 3.5 bar is 254 for the B30 injector. **Do not keep 272**, see [below](#fuel-pressure-reference) |
| `c_fuel_density_ron98` / `c_fuel_density_e85` | 0.72 / 0.77 kg/dm3 | |
| `c_af_stoich_ron98` / `c_af_stoich_e85` | 14.7 / 9.8 | Also scales the AFR target tables |
| `ip_ti_fac_map__map` | 1.0 everywhere, axis 5 to 150 kPa | Fuel pressure reference |
| `ip_ti_fac_ti__ti` | 1.0 everywhere, axis 0.027 to 51.2 ms | Small-pulse nonlinearity |
| `ip_ti_add_dly__vb`, `c_ti_min_iv` | stock injector | Change with the injectors. Mind the dead time factor |

[bin: MS43_MS43X001_*; xdf43x: c_inj_flow, c_fuel_density_ron98, c_fuel_density_e85, c_af_stoich_ron98, c_af_stoich_e85, ip_ti_fac_map__map, ip_ti_fac_ti__ti, ip_ti_add_dly__vb, c_ti_min_iv]

**Injector swap = `c_inj_flow` + dead time + `c_ti_min_iv` + every item still in ms.** Scale these by old flow / new flow:

- Start and wall film: `ip_ti_cst_ron98__n__tco`, `ip_ti_cst_e85__n__tco`, `ip_tipr_cst__tco`, `ip_ti_slow_wf_thd_min__tco`, `ip_ti_fast_wf_thd_min__tco`, `id_ti_inc_wf__n`, `id_ti_dec_wf__n`, `c_ti_add_wf_tra`, `ip_ti_lgrd_ast__tco`.
- **Pedal enrichment `ip_ti_pvs__pvs__n`.** The wiki list leaves it out. Forgotten, it gives a rich spike at each tip-in.
- Additive trim: `c_ti_ad_add_max`, `c_ti_ad_add_min`, `c_ti_ad_add_mmv_dif`.

Leave the injection timing axes `ldpm_ti_tot_1`, `ldpm_ti_tot_2`, `ldp_ti__soi_st` for the first start [assumed: they hold real pulse length / idle quality and trims both ways].

[xdf43x: ip_ti_cst_ron98__n__tco, ip_ti_cst_e85__n__tco, ip_tipr_cst__tco, ip_ti_slow_wf_thd_min__tco, ip_ti_fast_wf_thd_min__tco, id_ti_inc_wf__n, id_ti_dec_wf__n, c_ti_add_wf_tra, ip_ti_lgrd_ast__tco, ip_ti_pvs__pvs__n, c_ti_ad_add_*, ldpm_ti_tot_1, ldpm_ti_tot_2, ldp_ti__soi_st; wiki: Siemens MS43#Aftermarket Injector Scaling] Full list with reasons: [injectors.md](injectors.md#full-item-list-for-a-rescale).

### Fuel pressure reference

`ip_ti_fac_map__map` at 1.0 assumes a **manifold-referenced** regulator. The stock M54 regulator is referenced to atmosphere and needs the table filled. [wiki: MS43X Custom Firmware#Injector Linearization]

**The shipped scalars on a stock car are rich at low load and lean at full load.** Flow that the warm stock B30 tables imply at AFR 14.7 and density 0.72, against the shipped 272 with factor 1.0:

| Load, mg/stk | 75 | 125 | 250 | 400 | 600 | 700 |
| --- | --- | --- | --- | --- | --- | --- |
| Implied flow, cm3/min | 299 | 290 | 276 | 265 | 252 | 251 |
| Image against stock | 10 % rich | 7 % rich | 1 % rich | 3 % lean | 7 % lean | 8 % lean |

B25 (225) is about 23 % rich at 70 mg/stk and 4 % rich at 600. B22 (210) is about 26 % and 9 % rich. [bin: MS43_MS430069_E46_*, MS43_MS43X001_E46_*]

Start values for a 3.5 bar regulator vented to atmosphere at 100 kPa. **Change both together:**

- `ip_ti_fac_map__map` = `sqrt(350 / (450 - MAP[kPa]))`: 0.887 at 5 kPa, 0.935 at 50, 1.0 at 100, 1.080 at 150.
- `c_inj_flow` = the flow at 3.5 bar: 254 for the M54B30 injector. [wiki: Fuel Injector Deadtimes#BMW M54B30 OEM injectors] Density stays 0.72: only the product counts. This pair gives 13.4 ms at 600 mg/stk (stock 13.3) and 5.25 at 250 (stock 5.1 to 5.2). The root table with 272 is 7 % lean everywhere. B25 and B22: start at 237. [wiki: Fuel Injector Deadtimes#BMW M52TU OEM injectors] [assumed: near 100 kPa the stock tables imply 254 for B30, about 240 for B25, 232 for B22 / trims and wideband] Test fluids and other injectors: [injectors.md](injectors.md#injector-data).

The wiki starting table (0.789 at 5 kPa, 0.875 at 50, 1.164 at 150) follows 350 / (450 - MAP), a flow proportional to pressure. Flow follows the square root, and the stock B30 tables agree. With 272 the wiki table is about 13 % lean at 50 kPa. [wiki: MS43X Custom Firmware#Injector Linearization; bin: MS43_MS430069_E46_M54B30_EU4_LHD]

For boost extend `ldp_map__ti_fac_map` past 150 kPa, or fit a referenced regulator, leave 1.0 and still use the 3.5 bar flow.

The table also replaces the altitude factor `ip_ti_amp_cor__fac_amp`, which is 1.0 in the images except B22. [wiki: MS43X Changelogs#Beta 16 - Whack-a-Bug edition; xdf43x: ip_ti_amp_cor__fac_amp; bin: MS43_MS43X001_*]

## AFR target

`ip_af_target_ron98__maf__n`, `ip_af_target_e85__maf__n`: 12 load rows (`ldpm_maf_8`) x 16 rpm columns (`ldpm_n_11`). [xdf43x: ip_af_target_ron98__maf__n, ip_af_target_e85__maf__n]

- Stored as a factor and shown as `(1 - (0.0039059 x raw - 0.5)) x stoich`. Changing `c_af_stoich_ron98` therefore moves every displayed cell; lambda stays. A reader that ignores the linked constant shows no value. [xdf43x: ip_af_target_ron98__maf__n, c_af_stoich_ron98]
- B30 images: 14.7 up to 343 mg/stk, richer from 400, last four rows equal: 12.92 at 1000 rpm, 13.55 at 3000, 12.17 at 6500. The axis ends at 742 mg/stk. Rewrite the top rows and move the axis for boost.
- B25 and B22 images hold the same cells on their own axes: 14.7 only up to 287 (B25) and 202 (B22), end at 621 and 550. It is not the enrichment of these engines. Set your own. [bin: MS43_MS43X001_*]
- The table is commanded AFR from a calculation. Real lambda is only right after VE and scalars are right. Tune with a wideband sensor.

## Full load detection

- Injection enters the full load state, with narrowband control off, wherever the AFR target differs from stoichiometric. [wiki: MS43X Custom Firmware#Full Load Detection; xdf43x: ip_af_target_ron98__maf__n]
- VANOS and DISA switch by load, not by pedal: `id_maf_fl_ivvt__n`, `id_maf_fl_vim__n_vim`. AC compressor: `c_maf_fl_accin`. [xdf43x: id_maf_fl_ivvt__n, id_maf_fl_vim__n_vim, c_maf_fl_accin]
- Defaults, flat over rpm: 392 mg/stk B30, 327 B25, 207 B22. [bin: MS43_MS43X001_*]
- The time limit for full load is gone. `c_n_min_fl`, `c_vs_min_fl` and `c_tco_min_fl` remain. [wiki: MS43X Custom Firmware#Full Load Detection; xdf43x: c_n_min_fl, c_vs_min_fl, c_tco_min_fl]
- A single AFR cell a little off 14.7 in the cruise area switches lambda control off in that cell. Use exactly stoichiometric where trims must work.

## Engine speed limiter

`c_conf_n_max`: 0 fuel cut (default), 1 ignition cut. [xdf43x: c_conf_n_max; bin: MS43_MS43X001_*]

- Ignition cut uses `id_n_max_mt__gear` or `id_n_max_at__gear` and the hysteresis `c_n_max_hys_max`. If the ECU sees a fault in the throttle safety system it goes back to fuel cut. [wiki: MS43X Custom Firmware#Engine Speed Limiter]
- Defaults for `c_n_max_hys_max`: 320 rpm, B22 image 800. That is a wide bounce for launch control; the wiki advises 32. [bin: MS43_MS43X001_*; wiki: MS43X Custom Firmware#Launch Control]
- Hard limits `id_n_max_max_mt__gear` and `id_n_max_max_at__gear` still exist. See [limits.md](limits.md). [xdf43x: id_n_max_max_mt__gear, id_n_max_max_at__gear]

## Fixed inputs and outputs

The pins are fixed, not configurable. [wiki: MS43X Custom Firmware#Designated I/O]

- MAP signal X60004.15, flex fuel X60002.2, boost solenoid X60003.50 (switched ground).
- MAP needs 5 V on X60004.6, which is not there on a stock board. Flex fuel needs the input soldered through. The boost output needs a driver stage on the board.

Wiring and board work: [pinouts-ms43.md](pinouts-ms43.md), [hardware.md](hardware.md). Sensor curves: [sensors.md](sensors.md).

## Serial and logging

- After a request to change the baud rate the ECU handles serial faster. The engine no longer has to be off for the change. [wiki: MS43X Custom Firmware#Serial Communication]
- One command, `0B B0`, returns the log packet: 35 digital and 49 analogue values plus six free 5 V inputs. [wiki: MS43X Custom Firmware#Data Logging]
- Only the MS43X001 ADX decodes it. The v2.9 one for the patched 430069 waits for another reply header, so expect no data. [adx43x: MAFTI; adx43: *]

See [log-channels.md](log-channels.md).

## Errors in the published images

Found by comparing each image with its stock twin. Check them in every tune that started from one.

1. **M54B22: the MAF table was not converted.** The bytes equal the stock ones, so the new scale reads four times too much air (stock 101 kg/h reads as 406). The image ships in MAF mode. Copy the decoded table from the M54B25 image, which holds the same sensor curve as stock. [bin: MS43_MS43X001_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS43X001_E46_M54B25_EU4_LHD]
2. **M54B22: 22 load items were not halved**, so they mean twice the stock load. Among them `c_maf_dyw`, `c_maf_iga_hys_knk`, `c_maf_min_is_knk`, `c_maf_ti_ad_add_max`, `c_maf_ti_ad_fac_min`, `c_maf_hys_vim`, `c_maf_max_hfm_diag`. Set them to the stock decoded values. [bin: MS43_MS43X001_E46_M54B22_EU4_LHD]
3. **M54B22: `c_maf_fl_accin` is 1166 mg/stk.** That is the old pedal threshold byte read as a load, so the AC never drops out. About 207 matches its neighbours. [bin: MS43_MS43X001_E46_M54B22_EU4_LHD]
4. **M54B22: VE table 1 is a copy of table 8**, and the others do not follow from the stock VO tables. At 992 rpm and 35 kPa table 1 holds 0.006, about 1 mg/stk; the stock VO table 1 has 94. In MAP mode the engine gets almost no fuel at idle and small overlap. Tables 2 to 4 have a hole at 10 to 15 kPa from 6500 rpm up. Convert all eight stock VO tables yourself. [bin: MS43_MS43X001_E46_M54B22_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD]
5. **All images: monitoring axes were not halved**: `ldp_maf__iga_ref_mon2`, `ldp_maf__tqi_ref_mon2`, `id_maf_mon2__idx`. Also doubled: `ldp_maf_mes__ip_load_clc` (all but B22), `c_maf_min_int_cdn_tia_plaus` (all but US), B25 `c_maf_ti_ad_add_max` (403, stock 201.5) and `c_maf_iga_hys`, US `c_maf_diagcps`. `c_maf_max_is_diag` is raw 1 and cannot be halved. For the monitoring items this may be intended. [bin: MS43_MS43X001_*] [assumed: the second monitoring level may keep old scaling / ask the authors or test for torque monitoring faults]
6. **`ldp_toil__toil_pl_mres` has a wrong address in the MS43X001 definition: 0x746FC.** That is the pedal axis `ldp_fac_pvs_mdres_pl__mres_pvs`, so an edit there damages the pedal map. All five images still hold the 10 to 90 C oil axis at the stock address. Set the address to 0x749D2 in your copy of the definition. [xdf43x: ldp_toil__toil_pl_mres, ldp_fac_pvs_mdres_pl__mres_pvs; xdf43: ldp_toil__toil_pl_mres; bin: MS43_MS43X001_*]
7. **M54B22: `ip_ti_amp_cor__fac_amp` still holds the stock altitude curve** (1.016 to 0.995). Set it to 1.0 once `ip_ti_fac_map__map` is filled. [bin: MS43_MS43X001_E46_M54B22_EU4_LHD]
8. **E39: the MAF table is the E46 M54B30 curve**, up to 5.8 kg/h away from the E39 stock table. For an E39 MAF housing take the decoded E39 stock table. [bin: MS43_MS43X001_E39_M54B30_EU4_LHD, MS43_MS430069_E39_M54B30_EU4_LHD]

The E39 M54B30 stock twin is itself a 430066 calibration ported by the MS4X team, not a factory 430069 file. [repo: ms4x-net/ms43/firmware/README.MD]

## Move a 430069 calibration

Start from the MS43X001 image of the same engine. Put your values into it. Do not convert your old file in place.

| Copy as | Which items |
| --- | --- |
| **Physical value** (read with one definition, enter with the other) | Everything with load, airflow or pressure in the cell **or on an axis**. This is safe for all other items as well |
| **Raw count** | Only `ip_ti_add_dly__vb`. Same bytes, same pulse |
| Not at all | 64K partials, hex blocks, items from [Gone](#gone) |

Dead time: a stock 14 V cell reads 0.512 ms in the 430069 definition. Typed as 0.512 into MS43X001 it becomes raw 16 instead of 12, a third too much. Compare raw 12 with raw 12. For data in true ms from an injector maker, the answer depends on the open question about the factor. If 0.042667 is right, ms typed into the MS43X001 definition open the injector a third too long. Then enter 0.75 x the true value. [xdf43: ip_ti_add_dly__vb; xdf43x: ip_ti_add_dly__vb] [assumed: see the factor conflict above / pulse measurement]

| Your 430069 data | What to do |
| --- | --- |
| Warm ignition, RON98 and RON91 | Copy decoded values into `ip_iga_ron98_pl__n__maf` and `ip_iga_ron91_pl__n__maf`, with the load axis `ldpm_maf_iga_2` |
| Warm VANOS targets | Into the `ip_cam_sp_ron98_*` tables, with `ldpm_maf_ivvt_2` |
| VO tables | Convert to VE as above, re-sample to 16 x 16 |
| Fuel tables, `ip_ti_fl__n` | Do not copy. Their residual shape shows up in VE and `ip_ti_fac_map__map`; full load factor f becomes AFR target 14.7 / (1 + f). The images use 14.7 x (1 - f), up to 3 % richer |
| Injector scaling | `c_inj_flow`, minimum time, start and wall-film tables; dead time as raw counts |
| MAF table | Decoded kg/h values |
| Load thresholds, knock and misfire load limits | Decoded values |
| Idle, throttle, torque tables without load | Copy as they are |
| Pedal full load thresholds | No target. Choose load thresholds |
| Any patch from the patchlist | Drop it, use the built-in function |
| Launch and shift light settings | Enter again; names and addresses differ |
| Immobiliser data | Not used |

[xdf43: ip_iga_ron_98_pl_ivvt__n__maf, ip_maf_vo_*, ip_ti_fl__n; xdf43x: ip_iga_ron98_pl__n__maf, ldpm_maf_iga_2, ip_cam_sp_ron98_*, ldpm_maf_ivvt_2; wiki: MS43X Custom Firmware#Behavior Changes]

The ignition trap: in the M54B25 image RON98 ignition and VANOS hold the stock **cold** tables (`ip_iga_tco_1_pl_ivvt__n__maf`), in the B22 and B30 images the stock RON98 and warm ones. Compare before you call one of them "stock". [bin: MS43_MS43X001_E46_M54B25_EU4_LHD, MS43_MS430069_E46_M54B25_EU4_LHD]

After the change of firmware clear the adaptations. Old trims were learned against another fuel model. For writing the full image see [flashing.md](flashing.md).

## First calibration order

1. Pick the image by engine. Fix the [image errors](#errors-in-the-published-images).
2. Set `c_eng_disp`, `c_inj_flow` (flow at 3.5 bar, not the shipped value), `ip_ti_add_dly__vb`, `c_ti_min_iv`, fuel density and stoichiometric AFR.
3. Set `ip_ti_fac_map__map` for the regulator that is fitted.
4. MAP sensor: table, then `c_map_max_diag`. Set `c_conf_load` = 0, otherwise MAP shows the model. Ignition on, engine off: logged MAP must equal AMP within about 3 kPa (AMP moves in 2.12 kPa steps).
5. Keep all feature switches at 0. Start in the load mode you will use.
6. Adjust idle and cruise until trims are near zero. Correct VE, not the injector flow, when the error changes with MAP or overlap. Correct flow when it is one constant factor everywhere.
7. Extend `ldpm_ve_map`, `ldpm_maf_8`, `ldpm_maf_iga_2` and the full load rows before the first boost run.
8. Fill `ip_maf_1_diag__n__tps_av` from the log, so that limp-home and the VANOS load are right.
9. Then [features](ms43x-features.md), one at a time.

The VE auto-tuner of handmade0octopus works on these eight tables from logs with wideband or trims. Its rule for a log line with a non-zero trim is 1 + trim/100, otherwise AFR / target. [repo: handmade0octopus/ms43x-ve-auto-tuner/README.md]

## What a log shows

| Channel (ADX id) | Use |
| --- | --- |
| `MAP`, `AMP` | Sensor check. In MAF and alpha-N mode MAP is calculated |
| `ACTIVEVE` | Fractional table number; 4.3 = 70 % table 4, 30 % table 5 |
| `MAFTI`, `MAFIGA`, `MAFIVVT` | Loads that fuel, spark and VANOS really use |
| `MAFMES` | Raw MAF load, only meaningful with a MAF |
| `AFTARGET` | Commanded AFR; compare with the wideband |
| `LAM1`, `TIADFAC1`, `TIADADD1` | Short and long trims, bank 1 |
| `INJDC` | Injector duty; the ADX calculates it from time and rpm |

[adx43x: MAP, AMP, ACTIVEVE, MAFTI, MAFIGA, MAFIVVT, MAFMES, AFTARGET, LAM1, TIADFAC1, TIADADD1, INJDC; repo: handmade0octopus/ms43x-ve-auto-tuner/README.md]

Expected load in mg/stk: VE x k x MAP. If MAFTI is off by a constant factor, look at displacement and sensor scaling; by a factor of 2 or 4, at a raw copy from 430069.

## Flaws to look for

- ID text `43X00101` but the file was edited with the 430069 definition: loads look plausible at half their real value.
- Highest load axis value about 1400 mg/stk where the stock car has 700: raw axes copied from 430069.
- `c_conf_load` = 0 with `c_map_max_diag` below `c_ob_thr_ron98` or below peak boost plus overshoot.
- `ldpm_ve_map` ends at 125 kPa on a boosted car.
- `ldpm_maf_iga_2` ends at 700 mg/stk (B30) on a boosted car: the ignition of the 700 row is used for all higher loads.
- `ip_ti_fac_map__map` still 1.0 with an atmosphere-referenced regulator, or filled while `c_inj_flow` is still 272.
- `c_conf_load` = 0 with the shipped B22 VE tables.
- `ip_nr_ip_ve__vo` all 8.0 with active VANOS.
- AFR target cells between 14.5 and 14.9 at cruise by accident.
- `c_abc_inc_load` = 0.
- B22 MAF table with a last value above 3000 kg/h.
- Dead time at 14 V of raw 16 on stock B30 injectors: 0.512 ms was typed over from the 430069 definition.
