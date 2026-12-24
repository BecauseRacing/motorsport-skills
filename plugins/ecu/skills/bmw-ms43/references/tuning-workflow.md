# BMW MS43: tuning workflow, first contact to finished car
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Rules for every iteration
- What to ask for first
- Read the file before the engine
- Job file
- Stages of every job
- Case: stock engine, no boost
- Case: injectors changed
- Case: intake or MAF changed
- Case: camshafts changed
- Case: boost on 430069 or MS42
- Case: MS43X001 on the MAF
- Case: MS43X001 speed density
- Case: engine swap
- Changes that belong together
- Stop and look for a mechanical fault
- Flaws to look for
- What a log shows

The agent reads files, compares, calculates and proposes. The human flashes, drives, measures and decides. Start at the
stage the car is in, but check the exit test of every earlier stage. Method and numbers live in the subject files; this
file gives order and proof. From symptom to cause: [log-diagnosis.md](log-diagnosis.md). Car does not run:
[log-diagnosis-start.md](log-diagnosis-start.md).

## Rules for every iteration

These hold for all software.

1. **Name three files with every log**: the image that ran, the definition (XDF) for that software, the ADX that recorded it.
   A v2.9 ADX on MS43X001 waits for another reply header, so expect no data: [logging.md](logging.md#logging-command-and-patch).
   [adx43: LOADMG/STK; adx43x: MAFMES] [assumed: headers compared in the files / connect once]
2. **One subject per flash.** Air, then fuel, then spark. A load error moves the cell of fuel, spark, cams and torque at once,
   so nothing after it can be judged until load is right.
3. **One question per log**, agreed before it is recorded. Channel lists per job: [logging.md](logging.md).
4. **Know the trim state.** Learned trims stay applied at full load [wiki: Siemens MS43#Full Load Operation], and the v2.9 log
   does not contain them [adx43: LAMBDA1%, LAMBDA2%]. Stop learning **and** clear adaptations before a session, and write it down:
   the four items in [lambda.md](lambda.md#correcting-fuel-tables-from-trims).
5. **A flash of the calibration is a new file.** `ms43_bin.py apply` never overwrites. Number files `car_012_fuel-pl.bin` and name
   the one to go back to in each proposal.
6. **Steps**: fuel cells by the measured error, at most 10 % per pass (`ms43_log.py ve` stops at 5 %); spark 1 to 2 degrees; boost 10 to 15 kPa; limiter only
   after duty and dwell are checked at the new rpm.
7. **Prove it with the opposite test.** State which log pattern would show that the proposal was wrong.

Normal loop:

```
ms43_bin.py info  car_012.bin --xdf X.xdf
ms43_bin.py check car_012.bin --xdf X.xdf
ms43_log.py info  pull.csv
ms43_log.py events pull.csv --xdf X.xdf --bin car_012.bin
ms43_bin.py apply car_012.bin changes.json --xdf X.xdf -o car_013.bin
ms43_bin.py diff  car_012.bin car_013.bin --xdf X.xdf
```

The last line proves that only the intended items changed. `ms43_log.py` was tested on synthetic logs, so check its `info` output
against the file on the first real log.
`apply` writes values in the calibration area only and corrects its two checksums. A program patch from the patchlist is applied by the
human in TunerPro, and the program checksums come from the flasher: [flashing.md](flashing.md).

## What to ask for first

| Ask | Why |
| --- | --- |
| Full 512 KiB read made before any work, and how it was read (OBD or boot mode) | the way back. An OBD read lacks a small area with ECU keys and must not be written in boot mode [wiki: How to connect#Boot Mode Programming] |
| The file that runs now, if it is another one | what the log belongs to |
| Engine, chassis, gearbox, market, LHD or RHD | picks the stock image to compare with |
| Fault memory, raw, with the engine as it arrived | faults explain substitute values before any map does |
| Injectors: part number, flow **and at which pressure**, dead time table | scale and dead time |
| Regulator type and rail pressure | the stock one is atmosphere-referenced [wiki: MS43X Custom Firmware#Injector Linearization] |
| MAF element **and** housing | the curve belongs to the pair |
| Intake, cams (duration and lift basis, lobe centers), DISA fitted or not | VO tables, VANOS constants |
| Rear sensors, catalysts, secondary air pump fitted or not | sensor layout switch [lambda.md](lambda.md) |
| Coils, flywheel, engine mounts | coil feedback and misfire detection |
| Fuel used and fuel used on track | the two RON maps |
| Wideband: make, 0 to 5 V scaling, position, bank | lambda numbers mean nothing without it |
| Goal: sprint, endurance, class rules on fuel or boost | mixture and spark margin |

If only a 64 KiB partial exists, patches in the program area cannot be judged. Ask for a full read before a patched function is
blamed or trusted.

## Read the file before the engine

1. `ms43_bin.py info`. Calibration ID text: `43006901` is 430069, `43X00101` is MS43X001, `0110C601` is MS42.
   [bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B30_EU4_LHD, MS42_0110C6_E46_M52TUB28_EU3_LHD]
   An older version: decide on the update to 430069 now, because every item address moves. See [flashing.md](flashing.md).
2. `ms43_bin.py check`. It reports contradictions inside the file, not taste. A stock 430069 file has none between its items.
   The published MS43X001 M54B22 image does not pass: its MAF table reads four times too high. `check` does not see that image's bad
   VE table 1. On MS43X001 it cannot check load ceilings or duty.
3. `ms43_bin.py diff STOCK CAR`. The right stock image is the one with the fewest changed items.

Expected distance between unmodified images, in changed items out of 3745:

| From E46 EU4 LHD | to | Items |
| --- | --- | --- |
| M54B30 | same, EU2 LHD / EU4 RHD / US | 20 / 42 / 283 |
| M54B30 | E53 EU4 / E53 US | 176 / 379 |
| M54B30 | M54B25 / M54B22 EU4 LHD | 964 / 1131 |
| M54B25 | E39 B25 / Compact / EU4 RHD / US | 3 / 26 / 62 / 261 |
| M54B25 | M54B22 / M52TUB28 image | 897 / 496 |

[bin: MS43_MS430069_*]

- Hundreds of changed items in every category mean the wrong stock image or an engine swap file, not a heavy tune. Try the other engines first.
- The 430069 images for E39 and Z3 are 430066 data ported by the MS4X team, and the M52TUB28 image is built from MS42 and MS45.0
  data. They are a comparison, not a factory reference. [repo: ms4x-net/ms43/firmware/README.MD]
- MS43X001: compare with the MS43X001 image of the same engine, then check that image for its own
  [published errors](ms43x.md#errors-in-the-published-images). Against stock 430069 use `--xdf-b`.
- **No stock image at hand:** ask for the first read of this car, then for a published image of the same software, engine and market [wiki: Flash Files MS43].
  Until one is there:
  - `info`, `check` and the log need no stock file. Nor do you need one for anything that must agree inside the file: axis and maps, bank 1 and 2, main item and `_mon`
    copy, one scale across the injection items, dead time counts against the injector.
  - Diff against any older file of this car. That shows what the last tuner changed.
  - The stock numbers in these references belong to the image named beside them. A different value means "changed, or another image", not a fault.
    Never write "back to stock" from them for whole tables. Say in the answer what could not be compared.
- `diff` lists changed bytes outside all items. In the program area those are patches: identify them with [patchlist.md](patchlist.md).

## Job file

Keep `job.md` next to the images. Leave out names, plates, VIN and ISN.

```
car:      E46 330i, M54B30, manual, EU4 LHD
dme:      430069 + patches: DS2 logging, baud switch     xdf: ...  adx: v2.9 M54B30
hardware: injectors, regulator + pressure, MAF + housing, cams, manifold, coils, sensors removed
baseline: car_000_orig.bin (OBD read, date)              stock twin: E46_M54B30_EU4_LHD
now runs: car_012.bin      go back to: car_009.bin
learning: off (4 items, lambda.md), adaptations cleared before log 031
stage:    4 part-load fuel. Done: 0-3. Open: tip-in
proved:   what, by which log
open:     question, and the log that will answer it
temporary: list of every item that must go back before delivery
| file | changed items | reason | log | result |
```

The `temporary` line matters most on this ECU. Usual entries: the four learning items, catalyst protection off, torque reserve off, RON91 set equal to RON98, cylinder multipliers
`t_ti_as_*`, purge valve unplugged, torque limit opened, overrun cut moved. [xdf43: t_ti_as_*]

## Stages of every job

| Stage | Do | Log or test that closes it |
| --- | --- | --- |
| 0 Baseline | full read, fault memory, `info`, `check`, `diff`, one log of the car as it is | faults explained, all patches named |
| 1 Sensors | key on, engine off | cold engine: coolant, oil and intake temperature agree; `MAF` near 0; `HPA` equals local pressure; MS43X001 `MAP` equals `AMP` within 3 kPa, with `c_conf_load` 0 only (else `MAP` is calculated) |
| 2 Hardware data | MAF curve, injector scale, dead time, cam constants, switches for removed parts | starts, idles, no new faults after a drive |
| 3 Air | cam targets and DISA first if they will change, then MAF, VO or VE tables, substitute table | `ENGINELOADTI` follows `LOADMG/STK` to full load (no ceiling); `MAPCALCULATED` equals a gauge, near ambient at full throttle without boost (VO tables) |
| 4 Part-load fuel | learning stopped, steady cells | integrators within 3 % over the used cells |
| 5 Idle and transients | base duty, targets, tip-in, overrun | returns to idle without undershoot; no lean or rich spike over 0.05 lambda at tip-in |
| 6 Full load fuel | decide on catalyst protection, then wideband, one gear | lambda on target to the limiter, `DUTYCYCLE%` under 90 |
| 7 Spark | RON98 first, then the fallback | no repeated knock retard on the race fuel, hot |
| 8 Limits and fallback | limiters, torque limit, VANOS fault map, substitute table | each fallback driven once on purpose |
| 9 Delivery | undo temporary items, clear adaptations, final `diff` against the baseline | 30 min drive, learned trims small, fault memory empty |

[adx43: MAF, HPA, LOADMG/STK, ENGINELOADTI, MAPCALCULATED, DUTYCYCLE%; adx43x: MAP, AMP]
The order is [assumed: from which value feeds which map, see [load.md](load.md)]. Equal `LOADMG/STK` and `ENGINELOADTI` do not prove the
VO tables: in steady state they agree with wrong ones too. A cam change after stage 3 sends you back to stage 3.

Stage 8 is the one most often skipped. On 430069 and MS42 a VANOS fault moves fuel to `ip_tib__n__maf` [wiki: Siemens MS43#Base Injection Maps]. If that
map is stock on bigger injectors, a single solenoid fault makes the mixture wrong by the whole injector scale. MS43X001 has no VANOS fault maps.

## Case: stock engine, no boost

Holds for 430069 and MS42; item names for MS42 are in [ms42-items.md](ms42-items.md).

1. Stages 0 and 1. Read the learned trims with a diagnostic tool, the log has only the integrators. Repair first: an M54 with a sum outside
   +-5 % at stock calibration has a leak, a tired MAF or low fuel pressure, not a map error.
2. Do not touch MAF curve, VO or part-load maps if stage 4 passes with the stock file.
3. Cams, before fuel and spark because they move the load. Sweep the full-load curves `ip_cam_sp_tco_2_in_fl__n` and `ip_cam_sp_tco_2_ex_fl__n` in
   5 degree steps at held rpm. Copy the result into the high-load columns of `ip_cam_sp_tco_2_in_pl__n__maf_iv` and `ip_cam_sp_tco_2_ex_pl__n__maf_iv`
   (MS42: same names, ending `_ivvt`). [vanos.md](vanos.md#tuning-the-setpoints)
4. DISA: two pulls, all cells 1 and all cells 0, switch where the curves cross. Move the breakpoint in `ldpm_n_vim_1`: the cells are not blended, and
   `id_vim_fl__n_vim` and `id_vim_pl__n_vim__maf` share that axis. Repeat this after a cam or manifold change. [limits-devices.md](limits-devices.md#disa)
5. Full load fuel: `ip_ti_fl__n`, factor on the base map. The full-load state needs the pedal above `id_pvs_fl__n` [wiki: Siemens MS43#Activation].
   Lambda is 1 / (1 + factor) only while catalyst protection adds nothing. On a stock B30 it adds fuel from about 4300 rpm in a full pull, so
   settle it first: [limits.md](limits.md#catalyst-protection-and-catalyst-heating). Details: [fuel.md](fuel.md#full-load-enrichment).
6. Spark: `ip_iga_ron_98_pl_ivvt__n__maf` on the race fuel, then `ip_iga_ron_91_pl_ivvt__n__maf` as a real fallback. In the cold map and
   `ip_igab__n__maf` lower only the cells that are above the result. New spark above `ip_iga_optm_tco_2__n__maf`: raise that map to the measured
   best torque, with `ip_iga_ref_mon` and `ip_iga_ref_mon2`. The wiki says the ECU pulls spark above it back, stock data shows no hard cap.
   [wiki: Siemens MS43#Fuel Octane Adaptation, Siemens MS43#Optimal Ignition; xdf43: ip_iga_ref_mon*] [ignition.md](ignition.md#setting-spark-on-a-dyno)
7. Rev limit: the item list in [limits.md](limits.md#raising-the-rev-limit).

Proof: pulls before and after in the same gear with equal intake temperature, `IGNITION1` to `IGNITION6` equal to the map at `ENGINELOADIGA`, and
`RONADFACTOR` where it was before the first pull. [adx43: IGNITION1, IGNITION6, ENGINELOADIGA, RONADFACTOR]

## Case: injectors changed

1. Put the new flow at the **same pressure** next to the old one. Scale = old / new.
2. 430069 and MS42: group A items x scale, dead time and minimum time replaced. Leave the injection timing axes for the first start. Full list with the
   items missing on the wiki: [injectors.md](injectors.md#full-item-list-for-a-rescale). `t_ti_as_*` back to 1.0 if they were used for the first start.
   MS43X001: `c_inj_flow` as the flow at 3.5 bar, dead time, minimum time and its ms tables: [ms43x.md](ms43x.md#fuel-pressure-reference).
3. Dead time: compare raw counts. The same bytes show as other milliseconds in the 430069 and the MS43X001 definition.
   [xdf43: ip_ti_add_dly__vb; xdf43x: ip_ti_add_dly__vb]
4. Stop learning, clear adaptations. First start, warm idle, then steady 300 mg/stk.
5. Proof: integrators equal at idle and at 300 mg/stk, unchanged when the battery voltage drops by 1 V. `ms43_bin.py check` compares
   the scale across the base maps on 430069 and MS42. Then the consumption gauge.
6. Then cold start on three mornings before the car leaves: cranking and after-start items are the ones tuned last.

## Case: intake or MAF changed

| Part | Items | Proof |
| --- | --- | --- |
| MAF or housing | MAF table, `c_maf_max_diag` | trim error gone at all rpm for the same `MAF` value |
| Air box only | nothing, or the MAF table if flow over the element changed | as above |
| Manifold (M50, S54 type) | `ip_vol_im__n__maf_mes` and its three partners, VO tables, DISA maps, `ip_maf_1_diag__n__tps_av`, `ip_tia__v_tia` if the sensor is another | `MAPCALCULATED` against a gauge; lambda flat through a throttle step |
| DISA removed | `c_abc_inc_vim` 0 for the fault, both DISA maps to one state, then the step near 4100 rpm in load and VANOS tables | no torque step at the old switch rpm |

[xdf43: ip_vol_im__n__maf_mes, c_abc_inc_vim; wiki: Siemens MS43#Injection Load]

A manifold change does not alter what the MAF measures. Steady fuel stays right and transients go wrong. Correcting that in the
part-load fuel maps breaks steady fuel.

## Case: camshafts changed

1. Mechanical: degree wheel numbers, piston clearance at full travel, not at home position.
2. Constants before maps: `c_cam_op_in`, `c_cam_ini_in`, `c_cor_cam_in_ref` and the `_ex` partners [wiki: Siemens MS43#Camshaft Calibration].
   Read the cam adaptation with a diagnostic tool before loading the engine.
   Travel limited by blocks: `c_cam_adj_rng_max_in`, `c_cam_adj_rng_max_ex`. Overlap past 67.9 degrees: extend `ldp_vo__nr_ip_maf`.
3. Setpoints inside home and travel, in cold, warm, idle and full-load maps. A target outside is never reached: the control error stays and
   corrects spark all the time (`ip_iga_cor_cam_dif_in__cam_dif`, `ip_iga_cor_cam_dif_ex__cam_dif`).
4. `ip_maf_1_diag__n__tps_av` from a log of load over `TPS` and rpm, with its copy `ip_maf_sub_mon`. It feeds the VANOS load, so it comes before the
   part-load cam maps are tuned. [wiki: Siemens MS43#VANOS Load; xdf43: ip_maf_sub_mon]
5. VO or VE tables, then idle ([idle.md](idle.md)), part-load fuel, full-load fuel, spark.
6. Misfire detection lower limit `c_n_min_er` (stock 512 rpm) above the lumpy range, or it can shut injectors off at idle.
   [bin: MS43_MS430069_E46_*M54*; wiki: Siemens MS43#Lumpy Idle / Ghost Cam]

Proof: `VANOSINTAKE` and `VANOSEXHAUST` follow the maps, lambda is flat when the throttle opens at 2000 rpm. [adx43: VANOSINTAKE, VANOSEXHAUST]

## Case: boost on 430069 or MS42

Route and ceilings: [forced-induction.md](forced-induction.md). Decide first whether the MAF code is the right base at all; for a
turbo MS43 the default is MS43X001.

| Step | Gate before the next step |
| --- | --- |
| Pressure test of the intake, plugs, crankcase breathing, fuel pump | no leak at target pressure |
| Boost cut in the boost hardware or external controller | cuts at a low test pressure |
| Injectors and regulator, engine out of boost | trims within 5 % |
| MAF range, `c_maf_max_diag` | logged peak `MAF` at least 10 % below both |
| Axes and maps resampled: VO pressure, injection, spark, optimum, VANOS, knock (`ldpm_maf_5`), hot-air and transient spark | `ms43_bin.py check` clean; `diff` shows axis **and** map for each |
| Spark in all new columns lowered **before** the first boosted pull, RON91 below it | `show` of the last columns |
| `ip_tq_max__n__pvs_cor_rpl`, `ip_tqi_maf__n__maf`, substitute table, each with its monitor copies | no throttle closing or P1602 to P1604 on a pull at spring pressure |
| Full-load entry: pedal thresholds, or the load-based patch | lambda goes rich before pressure passes ambient |
| Catalyst protection set on purpose, all four tables, [limits.md](limits.md#catalyst-protection-and-catalyst-heating) | no step in lambda when spark is changed |
| Spring pressure, then 10 to 15 kPa steps | `ENGINELOADTI` rises with `LOADMG/STK` to the top, spark cylinders equal |

[adx43: MAF, ENGINELOADTI, LOADMG/STK]

There is no overboost cut on this software. The boost cut must come from the boost hardware or an external controller. The patchlist's
boost control is open loop by load and exists for 430069 only. MS42 has no monitor copies in its definition. [patch43: Boost Control; xdf42: *]

## Case: MS43X001 on the MAF

The published images ship with `c_conf_load` = 1, the MAF. [bin: MS43_MS43X001_E46_M54B30_EU4_LHD, MS43_MS43X001_E46_M54B25_EU4_LHD, MS43_MS43X001_E46_M54B22_EU4_LHD]

1. Start from the MS43X001 image of the engine and bring values in by physical value: [ms43x.md](ms43x.md#move-a-430069-calibration).
   Fix the known image errors first: the B22 image reads four times too much air, has 22 load items at twice their value and a wrong VE table 1.
2. `c_inj_flow`, `c_eng_disp`, dead time, `ip_ti_fac_map__map` for the fitted regulator. The shipped factor is 1.0 everywhere, which
   is right for a manifold-referenced regulator only [wiki: MS43X Custom Firmware#Injector Linearization]. The shipped flow (272 on the B30) is not
   the flow at 3.5 bar (254). Change flow and factor **together**: [ms43x.md](ms43x.md#fuel-pressure-reference).
3. Steady fuel error follows the MAF curve. VE tables work in this mode too, for the calculated pressure and transients
   [wiki: MS43X Custom Firmware#Load Acquisition]. So do not correct VE from steady lambda here; `ms43_log.py ve` refuses it unless told `--allow-maf`.
4. AFR target table instead of a full-load curve. Any target away from stoichiometric opens the loop [wiki: MS43X Custom Firmware#Full Load Detection].

Proof: `MAFMES` and `MAFTI` agree in steady state, `LAM1` and `LAM2` near 0 with `TIADFAC1` and `TIADFAC2` near 0. [adx43x: MAFMES, MAFTI, LAM1, LAM2, TIADFAC1, TIADFAC2]

## Case: MS43X001 speed density

1. Steps 1 and 2 above. With a MAF fitted, finish them in MAF mode. B22 image: VE table 1 is a copy of table 8 and gives almost no fuel at idle.
   Convert the stock VO tables first: [ms43x.md](ms43x.md#convert-vo-tables-to-ve).
2. MAP curve, then the limits in this order: target < overboost threshold < `c_map_max_diag` < end of the sensor curve
   ([margins](forced-induction.md#what-clips-and-at-what-boost)), then `c_conf_load` = 0. Only now is `MAP` the sensor; in MAF mode it is
   calculated. Key on, engine off: `MAP` equals `AMP` within 3 kPa (`AMP` moves in steps of 2.12). Do not start before it does. [adx43x: MAP, AMP]
3. Before the first start in this mode fill `ip_maf_1_diag__n__tps_av`. A MAP fault drops the ECU into alpha-N on that table. Leave `c_abc_inc_load` at 2: with 0 the fallback is lost.
   [wiki: MS43X Custom Firmware#Sensor Diagnostics; bin: MS43_MS43X001_E46_M54B30_EU4_LHD]
4. VE at idle and cruise, then upward: `ms43_log.py ve LOG --xdf X --bin B --out ve.json`, read it, then `apply`. Log steady holds: the script
   drops rows while MAP moves fast, so a pull fills few cells. End the range before any [fallback](forced-induction.md#what-clips-and-at-what-boost) with `--to`. It needs a wideband column and
   `AFTARGET`. With narrowbands only, add `--source trims`: closed-loop cells, nothing at full load. Clear adaptations after each flash.
   Correct VE when the error moves with MAP or overlap, `c_inj_flow` when it is the same factor everywhere.
5. Before boost: extend `ldpm_ve_map` (ends at 125 kPa on the B30 image), `ldpm_maf_8` (742 mg/stk) and `ldpm_maf_iga_2` (700). Set the overboost threshold.
   With the stock regulator also `ldp_map__ti_fac_map` (150). Torque, knock and the rest: [forced-induction.md](forced-induction.md#order-of-work).
   [bin: MS43_MS43X001_E46_M54B30_EU4_LHD]
6. Boost control open loop first, closed loop when the spring curve is known: [ms43x-features.md](ms43x-features.md#boost-controller).

Proof per step: measured AFR against `AFTARGET`, `MAP` against `MAPREQ`, `IGAKNK1` to `IGAKNK6` near 0. [adx43x: AFTARGET, MAPREQ, IGAKNK1, IGAKNK6]

## Case: engine swap

Images, wiring and switch lists: [engine-swaps.md](engine-swaps.md). Workflow gates:

1. Pinout checked wire by wire at the DME, not at the engine plug. MS42 and MS43 share plugs but not all pins: [pinouts-ms42.md](pinouts-ms42.md#what-differs-from-ms43).
2. Start image by engine, not by car. Immobiliser route decided before the first crank.
3. Clear learned variants, so gearbox, A/C, coils and sensors are detected again [wiki: Siemens MS43#Variants Configuration].
4. First start: rpm while cranking, battery voltage, temperatures plausible, fuel pump relay. Then stage 2.
5. Road speed against GPS, `c_vs_fac`. Without speed the limiter is 5248 rpm on B30 and B25 files, 6560 on B22, and the gear is unknown. [bin: MS43_MS430069_E46_*M54*]
6. Missing CAN modules: only the fault counters named in [can.md](can.md#missing-modules-in-a-swap), not every code that shows up.

## Changes that belong together

One changed without the others is a fault in the file. Holds for 430069; MS43X001 where the item exists.

| Change | Always with | If forgotten |
| --- | --- | --- |
| Load or rpm axis `ldpm_*` | every map on that axis, resampled | same numbers sit at another load |
| `ip_iga_ron_98_pl_ivvt__n__maf` | RON91; cold map and `ip_igab__n__maf` where they are above it | bad fuel or a VANOS fault meets untested spark |
| `ip_iga_optm_tco_2__n__maf` | `ip_iga_optm_tco_1__n__maf`, `ip_iga_ref_mon`, `ip_iga_ref_mon2` | the monitor works with another torque |
| Warm fuel maps, bank 1 | bank 2, cold maps, `ip_tib__n__maf` | banks differ; wrong cold or in a VANOS fault |
| Injector size | cranking, after-start ramp, `ip_ti_pvs__pvs__n`, additive trim limits | runs well, starts and tips in badly |
| Cam setpoints | cold maps, VO tables, the six transition tables in agreement (four cam, `ip_fac_pl_ivvt__tco__tco_st`, `ip_fac_is_ivvt__tco__tco_st`) | other engine during warm-up |
| MAF patch bytes | table through the patchlist item, `c_maf_max_diag` | load wrong by 2 or 4 |
| `ip_tq_max__n__pvs_cor_rpl` | `ip_tq_max_mon`, `ip_tq_max_mon2` | the monitor closes the throttle |
| `ip_tqi_maf__n__maf` | `ip_tqi_ref_mon`, `ip_tqi_ref_mon2` | as above |
| Any `_mon` item | the 32-bit monitor sum, then the CRC: `ms43_bin.py apply` does both | engine does not start [wiki: Siemens MS43#Checksums] |
| Soft limiter | hard limiter, the gearbox twin, `id_n_max_vs_max_mt__gear`, `ip_n_max_diag__pvs_av`, `ip_n_max_mtc_cur_off__pvs_av` | early or violent cut |
| Idle target | base duty for the same condition | controller runs out of range [wiki: Siemens MS43#Idlespeed] |
| `ip_n_min_puc__tco` | `ip_n_min_accin_puc__tco` | overrun cut depends on the A/C [wiki: Siemens MS43#Exhaust Pop Modifications] |
| Overrun cut removed | `c_mis_max_nr_off_iv` 0 | a cylinder shut off once stays off |
| Catalyst protection off: `ip_maf_min_cop__n__iga_dif` 1389 (MS43X001 2778) | `ip_maf_min_cop_ron__n__iga_dif` the same, `ip_temp_sub_cat_min_cop__iga_dif` and `ip_temp_sub_cat_min_cop_ron__iga` 987 [assumed: see [limits.md](limits.md#catalyst-protection-and-catalyst-heating)], and the fuel put into the full-load table | rich steps in a low-RON state, or lean without them |
| No catalysts fitted | the two rows for catalyst protection and rear sensors in this table, then full load fuel set on purpose in `ip_ti_fl__n` | protection still adds fuel in a full pull, and hides what the full load table does |
| Rear sensors removed, M54 or M52TU (two pre-cat sensors) | `c_conf_cat` 1 (MS43X001 6), `c_abc_inc_vls_down` and `c_abc_inc_vls_down_t` 0, unplug both, clear variants | dead rear trim keeps acting |
| Checksum bypass | program part and calibration part in one write | permanent checksum fault [wiki: TunerPro MS43 Community Patchlist#Checksum Bypass] |

## Stop and look for a mechanical fault

Stop calibrating when one of these holds. A map can hide each of them for one session.

| Finding | Look for |
| --- | --- |
| Integrators differ by more than 5 % between banks in the same cell | exhaust or intake leak on one side, sensor, injectors |
| Learned trim at its limit, +12 or -8 % (B22 +15, -12) [bin: MS43_MS430069_E46_*M54*] | leak, pressure, MAF. The true error is larger |
| A second pass moves the same cells the same way again | the correction is chasing a drift: pressure, temperature, purge valve |
| Lambda right at 4000 rpm and lean above it with duty under 80 %, `ENGINELOADTI` still on `LOADMG/STK` | fuel pump or filter; log rail pressure. If the two loads part, it is the [VO ceiling](load.md#what-a-log-shows), not a mechanical fault |
| One cylinder pulls timing on every pull, others clean | plug, injector, oil, hot spot |
| Knock retard at light load and low rpm | flywheel or chain noise. Light knock events are known with single mass flywheels [wiki: TunerPro MS43 Community Patchlist#MIL Knock Indicator] |
| Cam does not reach a target that lies inside its travel | VANOS seals, solenoid, oil pressure |
| Measured pressure (`MAP` in MAP mode, or a gauge) well below ambient at full throttle | filter, throttle opening, DISA flap in pieces |
| Idle duty far under the base table when warm | false air |

## Flaws to look for

Red flags in an image someone else tuned. "See" is the item for `ms43_bin.py show` or the part of the `diff`.

| Red flag | See | Reference |
| --- | --- | --- |
| Knock control disabled | `ip_fac_knk_0__n__maf` to `ip_fac_knk_5__n__maf` raised, `ip_maf_min_knk__n__tco` above any real load, `c_iga_knk_ad_max` toward 0 | B30 factors (cylinder 0) 1.41 to 2.31; threshold 131 to 436 mg/stk; -12 degrees |
| RON91 equal to RON98 | both maps side by side | stock maps differ; the octane fallback is dead |
| Fuel hidden in the trims | `c_ti_ad_fac_max`, `c_ti_ad_fac_min`, `c_lam_max` widened | +12, -8, 28 % |
| Dead time hidden in the trims | `c_ti_ad_add_max`, `c_ti_ad_add_min` wider than stock, `ip_ti_add_dly__vb` still stock with other injectors | stock limits +0.5, -0.504 ms as shown. The limits belong at stock x scale; dead time is never scaled, it needs the table of the new injector: [injectors.md](injectors.md#full-item-list-for-a-rescale) |
| Learning frozen | `c_tco_ti_ad_min` 140 or so | 72 C, B22 78 |
| Enrichment on a wrong base | `ip_ti_fl__n` far from stock while base maps are stock | 0.08 to 0.22 on B30 |
| Fault counters at 0 for load, pedal, throttle, cams | `c_abc_inc_*` in the diff | `c_abc_inc_maf` 2. The function behind it stays in limp mode |
| Load ceiling left in place | `ldpm_map_1`, `ldpm_maf_8`, `ldpm_maf_iga_2` stock on a boosted car | B30 1250 hPa, 700, 700 mg/stk |
| Axis moved, map bytes untouched | axis in the diff, one of its maps not | each map on the axis must be in the diff too. Compare old and new at equal load, not cell by cell |
| Torque limit opened alone | `ip_tq_max__n__pvs_cor_rpl` changed, `_mon` twins not | |
| Soft limiter above hard (right only with the ignition cut patch) | `id_n_max_mt__gear`, `id_n_max_max_mt__gear` | B30 6464 to 6592 / 6592 to 6688 rpm |
| Cylinder multipliers left in | `t_ti_as_0` to `t_ti_as_5`, `t_iga_as_0` to `t_iga_as_5` | 1.0 and 0 |
| Dead time equals stock with other injectors | `ip_ti_add_dly__vb` not in the diff while fuel maps are scaled | |
| Undeclared program patches | changed bytes in the program area | [patchlist.md](patchlist.md#ms43-patches-is-it-applied) |
| Checksum check disabled | `lc_swi_cal_mon_cks` 165 | turns off the monitor sum only; the CRC needs program bytes too [wiki: Siemens MS43#Disabling Calibration Checksums]: [flashing.md](flashing.md#checksums) |
| MS43X001 edited with the stock definition | loads and axes half or double | [ms43x.md](ms43x.md#the-one-change-that-breaks-everything) |
| MS43X001 load fault disabled | `c_abc_inc_load` 0 | 2 |

[bin: MS43_MS430069_E46_M54B30_EU4_LHD, MS43_MS430069_E46_M54B22_EU4_LHD, MS43_MS43X001_E46_M54B30_EU4_LHD; wiki: Siemens MS43#Disabling Calibration Checksums]

A `check` without findings is not approval. It compares values inside the file and does not know the engine.

## What a log shows

| Stage | Passing pattern | Failing pattern |
| --- | --- | --- |
| 3 Air | `ENGINELOADTI` on `LOADMG/STK` to full load, `MAPCALCULATED` on the gauge | gap that grows with load: ceiling. Equal loads, wrong pressure: VO tables |
| 4 Part load | integrators swing around 0 | same sign over the map: scale. Changes with load: MAF or dead time |
| 6 Full load | `DUTYCYCLE%` under 90, lambda parallel to target | lambda and duty rise together: injectors or pump |
| 7 Spark | six cylinders equal and on the map | one drops: knock. All drop: heat, octane factor, torque |
| 8 Fallback | mixture still usable with a VANOS plug off | lambda off by the injector scale |

[adx43: ENGINELOADTI, LOADMG/STK, MAPCALCULATED, DUTYCYCLE%, LAMBDA1%, IGNITION1]
