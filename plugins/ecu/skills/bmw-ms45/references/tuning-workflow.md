# BMW MS45: tuning workflow, first contact to finished car

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Rules for every iteration
- What to ask for first
- Read the file before the engine
- Find edits with a stock image
- Find edits without a stock image
- Job file
- Order of work
- Stage details
- MS45.0 against MS45.1 while tuning
- E60 with RomRaider only
- Which stage a job starts at
- Changes that belong together
- Stop and look for a mechanical fault
- Wrong ideas from MS43
- What a log shows
- Flaws to look for

The agent reads files, compares, calculates and proposes. The human flashes, drives, measures and decides. Start at the stage the car is in, but check the pass condition of every earlier stage. Numbers and methods live in the subject pages. This page gives order and proof. From symptom to cause: [log-diagnosis.md](log-diagnosis.md).

No part of this order was tested on a car. All sections hold for MS45.0 and MS45.1 unless they say otherwise.

## Rules for every iteration

1. **Name three files with every log**: the image that ran, its definition, the ADX that recorded it.
2. **One subject per flash.** Air first. Load is an axis of spark, cams, torque and fuel correction, so a load error moves all of them at once.
3. **One question per log**, agreed before it is recorded. Lists per job: [logging.md](logging.md#what-to-ask-for-per-job).
4. **Know the trim state.** The learned trims act at full load too, and the log does not contain them. [wiki: Siemens MS45#Fuel Injection Maps] Either stop learning and clear, or read them with a diagnostic tool before and after. Items: [lambda.md](lambda.md#adaptation-the-learned-trims).
5. **A new file for every flash.** Number them `car_012_maf.bin`. Name the file to go back to in each proposal.
6. **Small steps.** Air mass and fuel by the measured error, at most 10 % per pass. Spark 1 to 2 deg. Cams 5 deg. Limiter only after duty is calculated for the new rpm: ms x rpm / 1200, in %.
7. **Name the opposite result.** Say which log pattern would prove the proposal wrong.

The loop, run from the skill folder:

```
python3 scripts/ms45_bin.py info   car_012.bin --def D.xdf
python3 scripts/ms45_bin.py check  car_012.bin --def D.xdf --ref car_000_orig.bin
python3 scripts/ms45_log.py info   pull.csv --def D.xdf --bin car_012.bin
python3 scripts/ms45_log.py events pull.csv --def D.xdf --bin car_012.bin
python3 scripts/ms45_bin.py apply  car_012.bin changes.json --def D.xdf -o car_013.bin
python3 scripts/ms45_bin.py diff   car_012.bin car_013.bin --def D.xdf
```

- The last line is the proof that only the intended items changed. Send it to the human with the new file: item, old, new, reason.
- `apply` corrects the monitoring sum and the CRC, also when they were already wrong in the input. It says "was wrong in the input". A changes file with `"changes": []` repairs the sums and nothing else. `apply` does not sign. The flash tool must, see [flashing.md](flashing.md#checks-before-a-file-leaves-you).
- **Work in ratios to stock.** Several factors are rounded in the definitions: in TunerPro `ip_mff_cor_1` shows 1.016 where the DME has 1.000, and a "neutral" 1.000 typed there takes 1.6 % away. `ms45_bin.py` corrects this factor: `show` prints 1 and `apply` takes 1.000 as neutral, so do not enter 1.016. `c_mff_fac` reads 4.9 % high in both. List: [load.md](load.md#factors-with-few-digits). `apply` prints the stored value beside the requested one. [xdf450: ip_mff_cor_1, c_mff_fac; xdf451: ip_mff_cor_1, c_mff_fac]
- `ms45_log.py` was only run on synthetic logs. On the first real log compare its `info` output with the CSV by eye.

## What to ask for first

| Ask | Why |
| --- | --- |
| Full read before any work: `_Flash` (1,048,576 bytes) and `_MPC` (458,752 bytes) | the way back needs both, see [flashing.md](flashing.md#take-a-full-backup) |
| The file that runs now, if it is another one | what the log belongs to |
| Hardware reference from the ident | MS45.0 or MS45.1. Market and year do not settle it, see [hardware.md](hardware.md) |
| Chassis, engine, gearbox, market, final drive | picks the stock image |
| Fault memory as the car arrived, P codes and BMW codes | substitute values explain maps. No .bin and no log holds it, so a warning light cannot be explained from files alone |
| Learned trims from a diagnostic tool | the log has only the short trim |
| Injectors: part number, flow **and at which pressure**, dead time table, and which set is in the car today; regulator type and rail pressure | constant and dead time |
| Air mass meter **and** housing | the curve belongs to the pair |
| Cams with opening angles, manifold, DISA fitted or not | air model and cam constants |
| Catalysts, rear sensors, secondary air pump: fitted or not | which diagnosis recipe applies, see [dtc.md](dtc.md) |
| Fuel for the road and for the track | the two RON maps |
| External wideband: make, scaling, position, bank | required on MS45.0, cross-check on MS45.1 |
| Goal: sprint, endurance, class rules | mixture and spark margin |

A 118,784-byte partial is enough for a calibration. It does not show the program version or a patch in the CPU flash. Ask for the full pair before you trust a 2048 kg/h air mass table.

## Read the file before the engine

1. **Identify.** `info` gives family, calibration id, sums, signature and whether the definition fits. The family decides everything else, see [software.md](software.md#families-and-what-fits-them). With both flash files add `--mpc`.
2. **Read the signature correctly.** Valid means that nothing changed since somebody signed. MS45 Flasher signs too. [repo: terraphantm/MS45-Flasher/README.md] Invalid means edited after signing. Neither says "stock" or "bad".
3. **Read the sums.** A wrong monitoring sum in a file that ran: look for `val_mo3_swi_cal_cks` = A5h, or for a tool that corrects only the CRC, such as MS45 Flasher after a TunerPro edit. The next `apply` repairs it. [xdf450: val_mo3_swi_cal_cks; xdf451: val_mo3_swi_cal_cks; repo: terraphantm/MS45-Flasher/MS45 Flasher/Checksums_Signatures.cs]
4. **Compare engine and id.** `c_fac_mff_ti_stnd_1` shows 0.32294 for B30, 0.38584 for B25 and B22, 0.33605 for M56. [xdf450: c_fac_mff_ti_stnd_1; xdf451: c_fac_mff_ti_stnd_1; bin: 4560BO00*, 4570LO00*] Another number: injectors were changed. Another engine's number: an engine swap or the wrong file.
5. **Contradictions.** `check` compares values inside the file. No finding is not an approval, because it does not know the engine.
6. **Differences.** The next two sections.
7. **The driver's story.** List every edit, then ask for the reason of each group. An edit nobody can explain goes to the `open` line of the job file.

## Find edits with a stock image

The right partner has the same calibration code, for example `01J2R`. Where to get one and how far to trust it: [software.md](software.md#use-an-image-as-a-stock-reference).

Expected distance between unmodified images. "Content" and "axes" are the two counts at the top of `diff`:

| From | To | Content | Axes |
| --- | --- | --- | --- |
| MS45.1 `01J2R` E46 B30 | `0HJ2R` same car, other year | 0 | 0 |
| `01J2R` | `03J2R` performance package | 12 | 0 |
| `01J2R` | `01Q3R` from 09/2005 | 38 | 14 |
| `01J2R` | `01O0R` DISA off: all six zones 0 % | 8 | 0 |
| `01J2R` | `02J2R` automatic | 99 | 18 |
| `01J2R` | `0LJ2B` E83 B30 | 475 | 94 |
| `01J2R` | `05J2R` E46 B25 | 680 | 211 |
| `01J2R` | `0OI3N` M56 | 1059 | 325 |
| MS45.0 `0LA2B` E83 B30 | `0NA2B` high speed version | 3 | 0 |
| `0LA2B` | `0LE2B` exhaust variant | 29 | 0 |
| `0LA2B` | `0LF2B` no OBD | 123 | 0 |
| `0LA2B` | `0LK2B` USA | 285 | 11 |
| `0LA2B` | `0CA2R` Z4 B30 | 539 | 84 |
| `0LA2B` | `0KA2B` E83 B25 | 721 | 231 |

[bin: 4570LO00*, 4560BO00*] The basis of the MS45.0 car names: [software.md](software.md#ms450-4560bo-code-letters).

- Some 10 to 150 changed items fit a real tune. [assumed: experience / count a few] Many hundreds in all categories, diagnosis too: wrong partner or another engine's file.
- An axis edit moves every table on that axis. Read the axis part of the diff first.
- Bytes changed outside all items go into the job file. In the program area they are patches. MS45.0 against MS45.1 works by name only, with `--def-b`. Use it to compare ideas, not to find edits.

## Find edits without a stock image

Take the nearest stock image: same family, same engine, same gearbox. Then use what the stock images have in common.

**1. Tables that identify an edit alone.** Inside one engine group these are equal in every stock image here, whatever the market:

- Spark: `ip_iga_bas_ron_98__n__maf`, `ip_iga_bas_ron_91__n__maf`, `ip_iga_bas__n__maf`, `ip_iga_ref__n__maf`.
- Fuel: `ip_lamb_fl__n`, `ip_mff_cor_1`, `ip_mff_cor_2`, `c_mff_fac`, `c_fac_mff_ti_stnd_1`, `c_fac_mff_ti_stnd_2`, `ip_ti_add_dly`, `c_ti_as`, `ip_pv_max_fl__n`.
- Air: `id_maf_tab`, `ip_fac_maf_kgh_cor`, `ip_eff_vol_slop_max`, `c_maf_max_diag`.
- Torque: `ip_fac_tq_req_driv`, `ip_maf_sp`, `ip_tqi_ref__n__maf`, `ip_tqi_ref_mon`, `ip_tqi_ref_mon2`, `ip_tqi_dif_max_mon`.
- Cams: `ip_cam_sp_1_in_fl__n`, `ip_cam_sp_1_ex_fl__n`, `ip_cam_sp_1_in_pl__n__maf_ivvt`, `ip_cam_sp_1_ex_pl__n__maf_ivvt`.
- Knock and trims: `ip_fac_thd_knk_0__n__maf`, `ip_maf_min_knk__n__tco`, `c_iga_dif_min_max_knk`, `c_mff_ad_fac_h_max`, `c_mff_ad_fac_h_min`.
- Limits and idle: `id_n_max_mt`, `id_n_max_at`, `c_n_lim_min`, `ip_n_sp_is`.

[bin: 4560BO00*, 4570LO00*]

The groups are L/N, C, K, B and A in 4560BO, and E46 B30, E46 B25, E83 and M56 in 4570LO. A difference in one of these tables against any image of the group is an edit. The known exceptions [bin: 4570LO00S0*]:

| Item | Where stock differs inside the group |
| --- | --- |
| three base spark maps, cells and rpm axis | `01R2R` and `03R2R` against the other E46 B30 images |
| `id_n_max_mt`, `id_n_max_at`, `c_add_n_max_fcut`, `c_vs_max` | performance package |

In 4570LO E83 `c_vs_max` is 206 in `0L*` and 255 in `0N*`. In 4560BO it differs between L and N images, `c_conf_cat` by market, `ip_mff_cst` in the C group. `ip_lamb_bas_1` and `ip_lamb_bas_2` are not in the list: they differ between manual and automatic in 4570LO. [bin: 4560BO00*, 4570LO00*]

**2. Everything else: two references.** Diff the car against A (same engine, other market or date) and against B (same market and date, other engine). An item that differs from both, while A and B agree, is probably an edit. The choice of A and B decides how good this is. Tried with unmodified images as "the car":

| References | False hits |
| --- | --- |
| A and B of the same chassis, gearbox and package, nearest date | 0 to 5, mostly 0 |
| 4570LO E46, A with another gearbox, package or date | up to 114 |
| 4560BO: `0KK*`; F and G images of the A and B groups against a C image | 14 to 28 |
| one of them from another chassis | 4560BO up to 24, 4570LO (E83, E46) 200 to 365 |

[bin: 4560BO00*, 4570LO00*] M56 and the 4570LO E83 have no second engine on the same chassis: only step 1 and step 3 work there. The method misses an edit where A and B differ from each other, so it cannot replace step 1.

**3. Any older file of this car.** It shows what the last tuner did. With `check --ref` it also finds axes that moved while their table did not.

What such a file allows:

| Allowed | Not allowed |
| --- | --- |
| all checks inside the file: injector constant of bank 1 against bank 2, main table against `_mon`, axis against table | "back to stock" for a whole table outside the list above |
| engine, final drive, sensors and limits read from the values | calling a diagnosis threshold "changed" because it differs from the neighbour |
| tuning forward from the file as it is, with the log as judge | copying a neighbour's calibration into the car to "clean" it |

Write into the answer which image you compared with and what could not be compared.

## Job file

Keep `job.md` next to the images. Leave out names, plates, VIN and immobiliser data.

```
car:       E46 330i, M54B30, manual, US
dme:       MS45.1, 4570LO00S01J2R, program 4570LO02S     def: ...  adx: ...
hardware:  injectors + pressure, MAF + housing, cams, manifold, sensors removed, wideband + position
baseline:  car_000_orig_Flash.bin + _MPC.bin (tool, date)     stock partner: 4570LO00S01J2R, or "none, nearest ..."
now runs:  car_012.bin      go back to: car_009.bin
learning:  off (six limits at 0), cleared before log 031
stage:     3 lambda and trims. Passed: 0-2. Open: idle trim bank 2
proved:    what, by which log
open:      question, and the log that will answer it
temporary: every item that must go back before delivery
| file | base | items changed | reason | log | result |
```

- One table row per file. Paste the short `diff` under it. The chain of diffs is the history of the tune, and a later session can rebuild any step from it.
- Keep each `changes.json`. After a change of the stock base, replay them by name with `apply`.
- `temporary` is the line that is forgotten. Usual entries [xdf450: c_mff_ad_add_max, c_mff_ad_fac_l_max, lc_ad_clr_lam, lc_ad_clr_var, c_lamb_sp_man, lc_lamb_sp_man_act, lc_isc_inh, c_cam_sp_as_in]:

| Item | Put back to |
| --- | --- |
| six adaptation limits `c_mff_ad_*` | stock of the partner |
| RON91 = RON98 for mapping | a real RON91 |
| `lc_ad_clr_lam`, `lc_ad_clr`, `lc_ad_clr_var`, `lc_ad_clr_ron` | 0 |
| fixed setpoints `lc_lamb_sp_man_act`, `lc_mff_sp_hom_man_act`, `lc_ti_hom_man_act` | 0 |
| idle test switches `lc_isc_inh`, `lc_tq_dif_p_d_inh_as`, `lc_tq_dif_i_inh_as` | 0 |
| cam offsets `c_cam_sp_as_in`, `c_cam_sp_as_ex` | 0 |

[xdf450: lc_mff_sp_hom_man_act, lc_ti_hom_man_act, lc_tq_dif_p_d_inh_as, lc_tq_dif_i_inh_as, c_cam_sp_as_ex, lc_ad_clr, lc_ad_clr_ron]

## Order of work

| Stage | Do | Pass condition |
| --- | --- | --- |
| 0 Baseline | full read, faults, trims, file read as above, one log as the car is | every edit listed, every fault explained |
| 1 Air and sensors | sensor check, curve of the fitted air mass meter, cam constants, final cam and DISA targets | the five [checks between channels](log-channels.md#checks-between-channels) hold; `MASSAIRFLOW` below the end of the curve |
| 2 Injectors and fuel mass | learning off and cleared, constant, dead time, minimum time | starts and idles; `STFTBANK1` and `STFTBANK2` within 10 % and the same sign at idle and cruise |
| 3 Lambda and trims | air mass curve corrected, then full load targets | both trims within 3 % in all used cells (MS45.0: where it runs closed loop); lambda within 0.02 of `ip_lamb_fl__n` from 2500 rpm to the limiter; duty from `INJECTIONTIME-` under 85 % |
| 4 Torque model | `ip_maf_sp` and `ip_tqi_ref__n__maf` as inverses, monitor copies, pedal map | `THROTTLEPOSITI` 80 deg or more at full pedal (`PVS` ends at 99.6 %); no torque fault after a drive |
| 5 Spark | RON98, then RON91 and the VANOS fault map | `IGNITIONTIMING` explained by map and corrections in three equal pulls; six knock voltages at their own usual level, hot |
| 6 Limits | rev, speed, torque by gear, overrun cut | `ENGINESPEED` holds within 2 steps (64 rpm) of the written limit in each gear used; each fallback driven once on purpose |
| 7 Idle and start | target, reserve, cranking, after start | `ENGINESPEED` within 2 steps (64 rpm) of the target in the image, loads on and off; cold start without help; clean return from overrun |
| 8 Delivery | temporary items back, learning on, final diff against the baseline | 30 min drive, learned trims within 5 % by diagnostic tool, fault memory empty after a cold start |

[adx: MASSAIRFLOW, STFTBANK1, STFTBANK2, INJECTIONTIME-, THROTTLEPOSITI, PVS, IGNITIONTIMING, ENGINESPEED; xdf450: ip_maf_sp, ip_tqi_ref__n__maf, ip_lamb_fl__n]

- The order follows which value feeds which. A later cam, manifold or air meter change sends you back to stage 1.
- **A raised limit opens rpm that no log has shown.** Go up in steps of 100 to 200 rpm and repeat the pass conditions of stages 3 and 5 for the new range each time.
- Stage 4 is short on an engine with stock filling: check that nobody touched it. An engine that hunts too badly to be logged gets a rough stage 7 first.

## Stage details

**1 Air and sensors.** Key on, cold engine: coolant, oil and intake temperature within 3 C, `AMP` at local pressure or up to 21 hPa below it, `MASSAIRFLOW` near 0, throttle 80 deg or more at full pedal (the setpoint ends at 81, one step is 1.87), both cams at rest. [adx: AMP, MASSAIRFLOW, THROTTLEPOSITI; xdf450: c_tps_sp_max] Set the known data of the fitted parts now. Corrections from lambda come in stage 3, after the injectors. Pages: [sensors.md](sensors.md), [load.md](load.md), [vanos.md](vanos.md#other-camshafts), [devices.md](devices.md#disa-intake-valve).

**2 Injectors and fuel mass.** One ratio in two constants, then dead time and minimum time. The constant ends at 0.393 on screen, so it can grow by 21.8 % on a B30, 17 % on M56 and only 1.9 % on a B25. A smaller injector may not fit. [bin: 4560BO00S0LA2B, 4560BO00S0KA2B, 4570LO00S0OI3N] Follow [injectors.md](injectors.md#order-of-work). An error at idle that fades with load is dead time. The same error everywhere is the constant or the flow figure.

**3 Lambda and trims.** Sort the error by air mass meter voltage first: that part belongs in `id_maf_tab`. What is left by rpm and load belongs in `ip_mff_cor_1` and `ip_mff_cor_2`. Method: [load.md](load.md#correcting-a-maf-curve). Then the targets: [fuel.md](fuel.md#lambda-targets). Coolant must be above 72 C and the pedal past `ip_pv_max_fl__n`, or an M54 does not use the full load table at all, see [fuel.md](fuel.md#full-load-detection). [xdf450: id_maf_tab, ip_mff_cor_1, ip_mff_cor_2, ip_pv_max_fl__n]

**4 Torque model.** Torque is not in the log. The evidence is throttle, load and the fault memory. Which table needs which copy: [torque-throttle.md](torque-throttle.md#which-edits-need-a-monitor-copy). A boosted engine does this stage before the first pull, see [forced-induction.md](forced-induction.md#order-of-work).

**5 Spark.** Only the timing of cylinder 1 is logged, and knock retard is not. The knock voltages of all six are. Calm voltages at 25 rows/s prove little, so use det cans for the last degrees. A B30 adds overlap offsets to the map, so the logged angle is not the RON98 cell. `ip_iga_bas__n__maf` is **not** a safe map from the factory. Pages: [ignition.md](ignition.md#setting-spark-on-a-dyno).

**6 Limits.** Basic and increased table of the fitted gearbox together, then `c_n_lim_min`, then the axes. Limit + `c_add_n_max_fcut` should stay 300 rpm below `c_n_lim_min`: 7000 + 140 leaves 60 under the stock 7200, so raise it. `check` reports only a real crossing. [xdf450: c_n_lim_min, c_add_n_max_fcut; bin: 4570LO00S01J2R] Steps: [limits.md](limits.md#raising-the-rev-limit). Fallbacks to try: one VANOS plug off at part load, then the air mass meter plug off.

**7 Idle and start.** A warm target above about 1030 rpm needs the monitor cap too; C images and M56 earlier. See [idle.md](idle.md#the-monitor-cap). Do not repair a bad start with the cranking mass after an injector change: that table is a mass and does not know the injector.

**8 Delivery.** Hand over the tuned file, the untouched original pair, the diff between them and the list of open points.

## MS45.0 against MS45.1 while tuning

| Point | MS45.0 | MS45.1 |
| --- | --- | --- |
| Pre-cat sensors | narrowband | wideband, one per bank |
| Lambda at full load | external wideband, no other way | `AFR-BANK1` and `AFR-BANK2`, checked once against an external one |
| AFR channels in the log | not a measurement. Never correct fuel from them | lambda x 14.7 |
| Full load fuel | open loop: what you write and what the learned trim adds | closed loop: the controller pulls to `ip_lamb_fl__n` |
| Full load too lean by 6 % | seen on the wideband | lambda looks right, the short trim stands at +6 % |
| Stage 3 passes on | wideband at target, trims frozen at 0 | lambda at target **and** both trims within 3 % |
| Extra fuel by `ip_mff_cor_1` | works, but hides the cause | the controller takes it out again |
| Rich targets | no new kind of fault, stock already goes below 0.90 | `c_lamb_min_ls_act_test_afr` below the richest target, or a "too rich" fault sets |
| Richest value the sensor can show | does not apply | 0.71 |

[wiki: Siemens MS45#Fuel Injection Maps; adx: AFR-BANK1, AFR-BANK2; xdf450: ip_lamb_fl__n, ip_mff_cor_1; xdf451: ip_lamb_fl__n, ip_mff_cor_1, c_lamb_min_ls_act_test_afr, ip_lamb; bin: 4570LO00S04J2R]

- **MS45.0, one wideband for two banks:** measure both banks once each. The short trims compare them only at part load.
- **MS45.1, always read lambda and trim together.** Lambda on target with a trim of +15 % is a failed pull: the reserve ends near +28 %, and the first change in fuel pressure shows as lean. [xdf451: c_lam_out_max; bin: 4570LO00S01J2R]
- Values go from one variant to the other by name and unit, never by address. More: [lambda.md](lambda.md), [hardware.md](hardware.md#ms450-against-ms451).

## E60 with RomRaider only

4560BN (MS45.0) and 4570LN (MS45.1). Coverage, address errors and tables found by content: [e60.md](e60.md).

| Stage | What changes |
| --- | --- |
| 0 | `--def` takes the RomRaider XML. It knows 160 (BN) or 199 (LN) items, so most changed bytes of a diff lie outside all items. Compare those with an image of the same family as byte ranges. [rr: 4560BN00/*, 4570LN00/*] `check` skips the rules whose items are missing and says so. A clean result covers less than on BO or LO. Stock BN and LN images pass. [bin: 4560BN00*, 4570LN00*] |
| 1, 2 | BN: no final drive, cam base or injector constants and no minimum times in the definition; addresses by content are [assumed]. Use `c_ti_as` and dead time. The ms items of the injector page are missing in BN and LN. The cranking table address in BN is one byte off: correct it first |
| 2, 3 | adaptation limits are there, `lc_ad_clr_lam` and `lc_ad_clr` are not. Clear with a diagnostic tool: `lc_ad_clr_var` is for variants |
| 3 | same. BN needs the external wideband, LN measures |
| 4 | BN: no reference torque and no air setpoint in the definition. Keep filling near stock |
| 6, 7 | LN: correct the limiter address first, or gear cells land one place off. Warm idle 660 rpm is stock |

- `apply` corrects the sums for both families. Edits need the same proof by `diff`.
- The ADX author names the E60, but opening speed and channels were not checked on one: [logging.md](logging.md#connecting).

## Which stage a job starts at

All need stage 0 and the sensor check of stage 1. Then:

| Job | Stages | Page to read first |
| --- | --- | --- |
| Stock engine, better fuel | 3 as a check, 5 | [ignition.md](ignition.md) |
| Rev limit only | 3 as a check, 6, then 3 and 5 for the new range | [limits.md](limits.md#raising-the-rev-limit) |
| Injectors only | 2, 3, 7 | [injectors.md](injectors.md) |
| Intake, air meter, manifold | 1, 3, 5, 7 | [load.md](load.md) |
| Cams | 1, 3, 5, 7, idle roughly first | [vanos.md](vanos.md#other-camshafts) |
| Boost | target sheet, then all in the order of that page | [forced-induction.md](forced-induction.md) |
| E85 | 2, 3, 5, 7. Use `c_mff_fac` x 1.5: with stock injectors the constants have no room for it, and stock injectors are too small at full load anyway. Cranking mass and `ip_ti_cor_maf_sp_wf` by hand | [fuel.md](fuel.md#e85-and-other-fuels) |
| Emission parts removed | recipe, then 3 as a check | [dtc.md](dtc.md) |
| Engine or gearbox swap | calibration of that engine as the new base, then all | [hardware.md](hardware.md#swap-a-dme-or-change-the-engine) |

[xdf450: c_mff_fac, ip_ti_cor_maf_sp_wf; xdf451: c_mff_fac, ip_ti_cor_maf_sp_wf]

- Stock engine: if stage 3 passes on the stock file, leave air and fuel alone. A trim beyond 5 % on stock hardware and stock file is a leak, a tired meter or fuel pressure.

## Changes that belong together

One without the others is a fault in the file.

| Change | Always with |
| --- | --- |
| any rpm or load axis | every table on that address, resampled. `explain` lists them |
| `c_fac_mff_ti_stnd_1` | `c_fac_mff_ti_stnd_2`, `ip_ti_add_dly` in all six columns, `c_ti_min` and `c_ti_min_thd`, the ms items of the [injector page](injectors.md#what-depends-on-the-injector-and-what-does-not) |
| `id_maf_tab` | manifold model, `c_maf_max_diag`, `ip_fac_maf_kgh_cor` of the same source |
| `ip_mff_cor_1`, `ip_lamb_bas_1` | the same factor on `ip_mff_cor_2`, `ip_lamb_bas_2`. Do not paste: the banks differ in stock |
| `ip_maf_sp` | `ip_tqi_ref__n__maf`. If its load axis moves, `ip_iga_ref__n__maf` on the same axis |
| `ip_tqi_ref__n__maf` | `ip_tqi_ref_mon`, `ip_tqi_ref_mon2` |
| `ip_fac_tq_req_driv` | the `_rng_l` map, and both monitor copies of each |
| `ip_iga_bas_ron_98__n__maf` | `ip_iga_bas_ron_91__n__maf`, `ip_iga_bas__n__maf` |
| full load cam maps | top load columns of the part load maps, cold maps, air model, spark |
| `id_n_max_mt`, `id_n_max_at`, `id_n_max_amt` | the matching `_h_` table, `c_n_lim_min`, stages 3 and 5 for the new range |
| `ip_n_sp_is` | the other three target tables, `ip_n_sp_is_mon_max_mon`, overrun return |
| any item in +0x240 to +0x7C7 | monitoring sum, then CRC. `apply` does both |
| new program | calibration of the same family and the matching MPC file |

[xdf450: c_ti_min, c_ti_min_thd, ip_fac_maf_kgh_cor, ip_lamb_bas_2, ip_fac_tq_req_driv_rng_l, id_n_max_h_mt, id_n_max_h_at, ip_n_sp_is_mon_max_mon]

## Stop and look for a mechanical fault

| Finding | Look for |
| --- | --- |
| trims of the banks differ by more than 5 % in the same cell | leak or injector on one side, sensor |
| a second pass moves the same cells the same way again | a drift: fuel pressure, temperature, tank purge |
| lambda goes lean with rpm while duty is under 80 % and `MASSAIRFLOW` is smooth | pump or filter. Log rail pressure outside, `FUELPRESSURE` has no sensor behind it |
| `MASSAIRFLOW` falls short, throttle fully open | filter, exhaust, DISA flap (first see if the image has DISA off) |
| one cylinder's knock voltage leaves its own level in every pull | plug, injector, oil, hot spot |
| a cam stays at rest or 5 deg off in steady state | solenoid, seals, oil pressure, oil outside the enable range |
| trims strongly positive only at idle | false air behind the meter |

[adx: MASSAIRFLOW, FUELPRESSURE]

## Wrong ideas from MS43

The full comparison is in [from-ms43.md](from-ms43.md). These cost the most time:

| Idea | On MS45 |
| --- | --- |
| "Rescale the fuel maps for the injectors" | there are no ms base maps. Two constants, dead time, minimum time |
| "A larger number in the full load table is richer" | `ip_lamb_fl__n` is lambda: smaller is richer |
| "The pedal map opens the throttle" | the pedal asks for torque. The throttle follows from the air model |
| "The final spark goes into the reference map too" | leave `ip_iga_ref__n__maf`. It feeds the torque model |
| "The flasher corrects the checksums" | MS45 Flasher corrects the CRC and signs, not the monitoring sum |
| "The item name is the same, so I can paste" | some scales, signs and axis orders differ: knock retard is positive here. Never paste hex |

[xdf450: ip_lamb_fl__n, ip_iga_ref__n__maf, id_iga_dec_knk_1__n; repo: terraphantm/MS45-Flasher/MS45 Flasher/Checksums_Signatures.cs]

## What a log shows

| Stage | Passing | Failing |
| --- | --- | --- |
| 1 | load equals `MASSAIRFLOW` x 5556 / rpm at steady state | constant factor: ADX or scaling. Flat top: end of the curve |
| 2 | trims small at idle and cruise | big at idle only: dead time or leak. Big everywhere: constant |
| 3 | trims swing around 0 in all cells | error follows meter voltage: curve. Follows rpm: cams, reversion |
| 3, full load | lambda parallel to target, duty under 85 % | duty and lambda rise together: injector or pump at its end |
| 4 | throttle full above 80 % pedal | throttle closes, spark normal: air path or limit. Spark falls too: intervention |
| 5 | same angle in three equal pulls | falls from pull to pull: heat. Drops at one point and recovers slowly: knock |
| 6 | flat rpm at the limit | early only in low gears: look-ahead. Saw-tooth: fuel cut |
| 7 | spark moves a few degrees, rpm steady | spark fixed, rpm swings slowly: reserve used up |

[adx: MASSAIRFLOW]

## Flaws to look for

Red flags in a file someone else tuned. "Look at" is the item for `show`, or the part of the `diff`.

| Red flag | Look at | Page |
| --- | --- | --- |
| Definition of another family used | axes that jump, absurd limits | [software.md](software.md) |
| Monitoring opened instead of aligned | `ip_tqi_dif_max_mon`, `ip_tq_max_clu_max_mon` above stock: highest cell 230 (C and M56 90) and 490 Nm (C 446, A 428, M56 356) | [torque-throttle.md](torque-throttle.md#process-monitoring) |
| Sum check switched off | `val_mo3_swi_cal_cks` not 0 | [flashing.md](flashing.md#checksums-and-signature) |
| Torque tables no longer inverse | `check` feeds `ip_maf_sp` into `ip_tqi_ref__n__maf` and compares | [torque-throttle.md](torque-throttle.md) |
| Only the main torque or pedal table changed | `ip_tqi_ref_mon`, `ip_tqi_ref_mon2`, `ip_fac_tq_req_driv_mon` | [torque-throttle.md](torque-throttle.md#which-edits-need-a-monitor-copy) |
| Axis moved, cells not | axis part of the diff | [load.md](load.md) |
| Tiny load axis "repaired" | one-byte axes that show 0 to 4.3 mg/stk are right as they are | [load.md](load.md#the-load-axis-scaling-error-in-the-xdfs) |
| Air meter curve halved | `id_maf_tab` at half of stock without the CPU patch | [flashing.md](flashing.md#the-2048-kgh-patch-in-the-mpc-file) |
| Air error hidden in fuel | `ip_mff_cor_1` far from stock, `id_maf_tab` stock | [load.md](load.md) |
| Only one bank edited | `c_fac_mff_ti_stnd_2` not equal to `_1`; `ip_mff_cor_2`, `ip_lamb_bas_2` not in the diff. `ip_mff_cor_1` and `_2` differ by up to 0.07 in stock | [injectors.md](injectors.md) |
| "Neutral" typed as 1.000 | `ip_mff_cor_1`, `ip_eff_vol_slop_amp`: neutral is 1.000 in `show` and 1.016 in TunerPro. A 1.000 typed in TunerPro shows as 0.984 in `show`; compare with stock, where some `ip_mff_cor_1` cells are near that too (M56 has a real curve in the second) | [load.md](load.md#factors-with-few-digits) |
| Injector constant clipped | `c_fac_mff_ti_stnd_1` at 0.393, typical for E85 on stock injectors | [injectors.md](injectors.md#the-injector-constant-and-its-rounding) |
| Injectors corrected twice | constant **and** `c_ti_as` changed | [injectors.md](injectors.md) |
| Dead time stock with other injectors | `ip_ti_add_dly` not in the diff | [injectors.md](injectors.md#dead-time) |
| Fuel hidden in the trims | six limits `c_mff_ad_*` wider than in the stock partner: factors +12 and -8 % in most, additive +-1.21 mg/stk | [lambda.md](lambda.md) |
| Learning left off | the same limits at 0 | [lambda.md](lambda.md) |
| Reset switch left on | `lc_ad_clr`, `lc_ad_clr_lam`, `lc_ad_clr_var`, `lc_ad_clr_ron` = 1 | [lambda.md](lambda.md) |
| Fixed setpoint left on | `lc_lamb_sp_man_act`, `lc_mff_sp_hom_man_act`, `lc_ti_hom_man_act` = 1: fuel edits do nothing | [fuel.md](fuel.md#fixed-setpoints-for-bench-work) |
| Full load fuel missing | a cell of `ip_lamb_fl__n` above stock (highest 0.91 to 0.97), or `ip_pv_max_fl__n` stock on boost | [fuel.md](fuel.md) |
| Knock control blunted | `ip_fac_thd_knk_0__n__maf` to `_5` raised, `ip_maf_min_knk__n__tco` above real load (B30 at 90 C: 142 to 174 mg/stk), `id_iga_dec_knk_1__n` below 3 deg | [ignition.md](ignition.md) |
| No octane fallback | RON91 equal to or above RON98 at high load. At light load stock has some 100 such cells | [ignition.md](ignition.md) |
| Untested VANOS fault map | `ip_iga_bas__n__maf` stock on a boosted engine | [ignition.md](ignition.md) |
| Limiter half raised | `id_n_max_h_mt` stock, or limit + `c_add_n_max_fcut` above `c_n_lim_min` | [limits.md](limits.md) |
| Fuel cut disabled | `lc_inh_fcut_n_max` = 1 | [limits.md](limits.md) |
| Idle above the monitor cap | warm cells of `ip_n_sp_is` against `ip_n_sp_is_mon_max_mon` | [idle.md](idle.md) |
| Fault silenced, cause left | `c_abc_inc_maf` at 0 (stock 2), other `c_abc_inc_*` at 0 where the partner is not. Some are 0 in stock | [dtc.md](dtc.md) |
| Damaged fault record | the four misplaced `.dtc[0]` items changed through the XDF | [dtc.md](dtc.md) |

[xdf450: ip_tqi_dif_max_mon, ip_tq_max_clu_max_mon, ip_maf_min_knk__n__tco, lc_inh_fcut_n_max, c_abc_inc_maf, ip_fac_tq_req_driv_mon; xdf451: ip_tqi_dif_max_mon, ip_tq_max_clu_max_mon, ip_maf_min_knk__n__tco, lc_inh_fcut_n_max, c_abc_inc_maf, ip_fac_tq_req_driv_mon]
