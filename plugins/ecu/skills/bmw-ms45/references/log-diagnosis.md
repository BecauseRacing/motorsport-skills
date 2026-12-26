# BMW MS45: log diagnosis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What the log cannot show
- Judge the log first
- Wrong definition or wrong scaling
- Missing power: order of checks
- Lean at full load
- Rich at full load
- Lean or rich at cruise, trims that jump
- Load clipped or substitute load
- Injector out of duty
- Throttle closes at full pedal
- Cut or limp mode by torque monitoring
- Limiter too early
- Flat torque, timing pulled
- Knock or sensor noise
- VANOS fault and its spark map
- Dead or frozen sensors
- What a log shows
- Flaws to look for

No real MS45 log was available for this page. Item names and numbers come from the definitions and stock images. Every log pattern is [assumed] and follows from the maps. Idle hunting, stalls, no start and low battery: [log-diagnosis-start.md](log-diagnosis-start.md). Numbers without a variant hold for MS45.0 and MS45.1.

## What the log cannot show

Both published ADX files hold 35 values in 41 data bytes. [adx: *] These things are not among them, so each needs another measurement:

| Missing | What to use instead |
| --- | --- |
| commanded lambda | the bin: `ip_lamb_fl__n`, `ip_lamb_bas_1` |
| lambda on MS45.0 | external wideband |
| learned trims | diagnosis tool, adaptation values |
| knock retard, octane factor | logged timing against the RON98 and RON91 maps |
| timing of cylinders 2 to 6 | nothing; `IGNITIONTIMING` is cylinder 1 |
| VANOS setpoints | the setpoint maps at the logged rpm and load |
| torque request, limits, who intervenes | fault codes, a repeat with DSC off |
| fuel cut and limiter flags | injection time at zero, wideband very lean |
| manifold pressure, fuel pressure | external sensors; `MANIFOLDPRESSU` is a model, `FUELPRESSURE` has no sensor |
| exhaust temperature | thermocouple; `EGTTEMP-BANK1` is a model |
| DISA position, idle valve duty | function test with a tool |
| crank and cam synchronisation, immobiliser release | fault codes, oscilloscope |

Details: [log-channels.md](log-channels.md#not-in-the-log). Read the fault memory with every log: half of the cases below are decided by it. Codes: [dtc.md](dtc.md#faults-a-tuner-meets).

## Judge the log first

1. **Identity.** Program number and variant of the bin that was in the car, see [software.md](software.md#identify-a-file). Without the bin a log gives symptoms, not causes.
2. **Rate.** A pull needs 20 rows/s or more. About 10 rows/s means the link still runs at 9600 baud. [logging.md](logging.md#sample-rate)
3. **Operating state.** Coolant over 72 C (`c_tco_min_fl`; M56 has no such limit), or full load enrichment does not start. [xdf450: c_tco_min_fl]
4. **Pedal.** Full load detection needs more than 80 % pedal above 2000 rpm (`ip_pv_max_fl__n`). [xdf450: ip_pv_max_fl__n] M56: 77 % falling to 60. The pedal map asks for all torque from 70 %, so a pull at 75 % has full air at lambda 1: that is not a lean fault. [fuel.md](fuel.md#full-load-detection)
5. **Gear.** One gear, 2000 rpm to the limiter, at least 3 s.
6. **Script.** `ms45_log.py stats`, then `events` with `--def` and `--bin`. It names events, not causes. All its thresholds are [assumed]. [logging.md](logging.md#what-the-events-mean)

## Wrong definition or wrong scaling

Check these before you believe any symptom:

| Check | Good | Bad means |
| --- | --- | --- |
| load against `MASSAIRFLOW` x 5555.6 / rpm | within 5 % | factor 2 or 0.5: 2048 kg/h patch and ADX do not match |
| `THROTTLEPOSITI` at full pedal | 80 to 90 deg (setpoint ends at 81) | 320 to 360: divide by 3.98 |
| `AMP`, engine off | fits the altitude, up to 21 hPa low by the step | wrong conversion |
| coolant, intake, oil after a night | equal within a few degrees | sensor or conversion |
| cams, engine off | near rest: intake 126 (3.0) or 120 (2.5, M56), exhaust -105 | wrong channel or sign |
| lambda in a fuel cut of 1 s | far lean | a setpoint or a dead channel, not a reading |

[adx: LOAD(MG/STK), MASSAIRFLOW, THROTTLEPOSITI, AMP, AFR-BANK1; bin: 4560BO00S0LA2B, 4570LO00S0OI2N]

- **All channels stand still for several rows:** the logger repeats packets.
- **Load twice too high in the log, car runs well:** wrong ADX. **Load doubled and rich after the 2048 kg/h patch:** raw `id_maf_tab` not halved. [flashing.md](flashing.md)
- **Definition of the wrong variant:** open the bin with the XDF and look at a known map, for example the idle target (600 to 700 rpm warm). Noise there means the wrong XDF: load the right one, never "repair" values.
- **XDF load axes near 0 to 3 mg/stk:** a display error of the one-byte axes, factor 257. The bin is fine. [load.md](load.md#the-load-axis-scaling-error-in-the-xdfs)

## Missing power: order of checks

Go from 2000 rpm up, stop at the first "no".

| # | Question | If no |
| --- | --- | --- |
| 1 | Pedal over 80 %, better 100 %? | pedal sensor, or the driver |
| 2 | Throttle at 80 deg or more (one step is 1.87)? | Throttle closes at full pedal |
| 3 | Load follows air mass / rpm and is not flat at one number? | Load clipped or substitute load |
| 4 | Load as high as a healthy pull of the same car? | air: filter, DISA, VANOS, exhaust, intake leak, MAF reads low (then lean or trim positive too) |
| 5 | Lambda within 5 % of `ip_lamb_fl__n`? | Lean or Rich at full load |
| 6 | Injector duty under 85 %? | Injector out of duty |
| 7 | Timing between the RON98 map and 3 deg under it, after overlap offset (3.0, M56) and temperature? | Flat torque, timing pulled |
| 8 | Cams on the setpoint maps? | VANOS fault and its spark map |
| 9 | Rpm runs to the limiter of that image? | Limiter too early |

All nine "yes" and still slow: compression, catalyst back pressure, clutch slip (rpm rises faster than speed), wheel speed. No table fixes those.

DISA has no channel. Stock M54 opens the flap at about 4050 rpm (`c_n_vim_h`), never in the five images with all duties 0. Load low only above that speed: flap stuck closed. Low only below it: stuck open or broken. The air model then uses the wrong table pair, but the MAF still doses the fuel. Test the flap. [xdf450: c_n_vim_h; bin: 4560BO00S0LA2B] [devices.md](devices.md#disa-intake-valve)

## Lean at full load

**The log shows:** pedal over 80 %, coolant warm, lambda more than 5 % above `ip_lamb_fl__n` at the same rpm for 0.3 s or longer. Allow 0.2 s for the gas to reach the sensor.

**MS45.0, no own reading.** The AFR channel comes from narrowband hardware or repeats a target. Never correct fuel from it. [log-channels.md](log-channels.md#afr-channels-on-ms450-and-ms451) Fit an external wideband. The DME runs open loop here, so the error on the wideband is the whole error, learned trim included.

**MS45.1, own wideband.** The controller stays closed towards `ip_lamb_fl__n`. Read lambda and `STFTBANK1`/`STFTBANK2` together:

| Lambda | Trim | Meaning |
| --- | --- | --- |
| on target | near 0 | fine |
| on target | +10 to +25 % | same fault, hidden by the controller |
| lean | at the end, +25 to +28 % | the controller has nothing left |
| lean | exactly 0, not moving | open loop, or full load not recognised: the target was not `ip_lamb_fl__n` |

Limits: `c_lam_max` in MS45.0 +28 to +30 %. [xdf450: c_lam_max] MS45.1: [lambda.md](lambda.md#ms451-wideband-control). A positive trim adds fuel [assumed].

**What tells the causes apart:**

| Pattern | Cause | Extra measurement |
| --- | --- | --- |
| error grows with fuel mass, injection time long | pump, filter, regulator | rail pressure at full load; no channel has it |
| same error at cruise and full load | injector constant `c_fac_mff_ti_stnd_1`, `c_fac_mff_ti_stnd_2`, fuel type | none |
| error follows MAF voltage, any rpm | `id_maf_tab` after a housing or filter change | none |
| error follows rpm, one band | `ip_mff_cor_1`, `ip_mff_cor_2` | none |
| only one bank | injector, sensor, exhaust leak before that sensor, misfire | swap the parts between banks, read P030x |
| injection time flat while load climbs | time or load limit | see the next two sections |
| only the first 0.5 s after tip-in | `c_t_ti_dly_fl_1` 0.2 s (M56 0), wall film | none |

[xdf450: c_fac_mff_ti_stnd_*, id_maf_tab, ip_mff_cor_*, c_t_ti_dly_fl_1]

**Supply test.** Raise injected mass by 5 % for one pull. MS45.0: lambda on the wideband must move by 5 %. MS45.1: the trim must fall by about 5, or lambda moves if the trim stood at its end. If nothing moves, the fuel does not arrive and no table helps. [injectors.md](injectors.md#global-correction-factor)

**Smallest change:** the one table the pattern names, only in the cells that were driven, by measured / target. Lambda measured 0.93 and target 0.88 needs 0.93 / 0.88 = 1.057. On MS45.1 multiply with the trim too: 1.057 x 1.10 = 1.16 when the trim stood at +10 %. The learned value is hidden in both: read it, or reset it and drive the learning areas before the pull. Do not hide a supply fault by a richer `ip_lamb_fl__n`: the pump still cannot deliver.

## Rich at full load

| Pattern | Cause | What to do |
| --- | --- | --- |
| rich against 0.88, but equal to the table of this image | no fault | read `ip_lamb_fl__n` in the bin first |
| gets richer second by second at the same rpm | catalyst protection, `ip_lamb_cop` above `ip_teg_cop_sp` | [fuel.md](fuel.md#catalyst-protection-enrichment) |
| MS45.0, constant % rich | positive learned part load trim is applied open loop (leak, exhaust leak, misfire, MAF) | bring cruise to +-2 %, reset, drive the learning areas, repeat |
| MS45.1, trim at the negative end | constant or MAF curve too high | constant, then `id_maf_tab` |
| only the first second after a lift | rich phase after fuel cut, `ip_delta_lamb_sp_puc` | normal |
| rich stumble at tip-in after an injector change | `ip_ti_cor_maf_sp_wf` is a time table and was not scaled | [injectors.md](injectors.md#what-depends-on-the-injector-and-what-does-not) |

[xdf450: ip_lamb_fl__n, ip_lamb_cop, ip_teg_cop_sp, ip_ti_cor_maf_sp_wf; xdf451: ip_delta_lamb_sp_puc]

- **Example, MS45.0:** table 0.88, learned +6 %. Measured 0.88 / 1.06 = 0.83. The table is right; the part load airflow is read 6 % low. [lambda.md](lambda.md#what-the-trims-do-at-full-load)
- **Learned trim from the injection time.** `ms45_log.py events` prints it as `fuel-time` on MS45.0. By hand: calculate the time of a full load row as in [fuel.md](fuel.md#worked-example-a-full-load-cell) and divide: (logged time - dead time) / (calculated time - dead time). A ratio of 1.12 on every full load row is a trim of +12 % that the log does not show, near the upper limit of the factor. Up to 4 % can be the rounded constant. [assumed: arithmetic; a diagnosis tool confirms it]
- `EGTTEMP-BANK1` is the model that starts the protection, so it does show when enrichment is due. It does not show the real gas temperature. Its load axis ends at 640 mg/stk: a boosted engine runs hotter than the channel says. [load.md](load.md#ceilings-of-every-load-and-airflow-item)
- **MS45.1:** `ip_lamb` starts at 0.71. A flat 0.71 means "0.71 or richer". [xdf451: ip_lamb]
- **Smallest change:** correct airflow or constant first, `ip_lamb_fl__n` last.

## Lean or rich at cruise, trims that jump

Collect steady rows: pedal still for 2 s, coolant over 80 C, no overrun. Sort `STFTBANK1` and `STFTBANK2` by load and rpm (`ms45_log.py trims`). The learned part is not logged: a short-term trim of 0 with a learned +10 % looks perfect. Read the adaptation with a tool, or reset it and log again at once.

| Trim picture | Cause | Tell apart by |
| --- | --- | --- |
| both banks, same % everywhere | constant, rail pressure, fuel | rail pressure gauge |
| large at idle, fades with kg/h, both banks | air leak after the MAF | trim positive; same load at twice the rpm: trim halves; smoke test |
| large at idle, fades with injection time, both banks | dead time `ip_ti_add_dly` | same load at twice the rpm: trim stays |
| follows `MAFVOLTAGE` or grows with kg/h, both banks | meter reads low: other intake or filter in front of it, dirty element, then `id_maf_tab` | same voltage, different rpm: same trim |
| scattered at one voltage, air mass jumps at steady throttle, since an intake change | turbulence at the MAF, reversion | straighten the flow; do not average it into `id_maf_tab` |
| follows rpm at one voltage | `ip_mff_cor_1` | same rpm, different voltage |
| one bank positive, most at idle and light load | exhaust leak before the sensor: it reads lean, the engine runs rich | pressure test of the exhaust |
| one bank positive, rough, P030x | misfire: unburnt oxygen reads as lean, fuel is added for nothing | ignition and injector first, trims later |
| one bank, any load | injector, sensor | swap them between banks |
| rich spells for some seconds, warm, repeating | canister purge | clamp the purge hose, log again |

[xdf450: ip_ti_add_dly, id_maf_tab, ip_mff_cor_1]

**Jumps:**

- **To exactly 0 and back:** open loop, not a repair. Full load on MS45.0, fuel cut, cold sensor.
- **A step near 180 to 195 kg/h (B30), 170 to 190 (B25), 150 to 170 (M56):** the learned value changes from the lower to the upper area there. [lambda.md](lambda.md#adaptation-the-learned-trims) The two areas disagree. The cause is the MAF curve or the constant.
- **To the limit in one step:** sensor or wiring. A real mixture error builds up over several rows.
- **MS45.1, slow drift of both lambda values by up to 0.03 (0.05 in the 04J2R group) with test pipes:** the rear sensors shift the mixture. [lambda.md](lambda.md#ms451-trim-control-by-the-rear-sensors)

**MS45.0:** the short-term trim swings around its mean in normal narrowband control. Use the mean of at least 5 s, never single rows.

**Lean cruise with trims near zero:** the setpoint maps `ip_lamb_bas_1` and `ip_lamb_bas_2` are about 1.0 in stock. Compare the bin before you look for a leak.

**Code first:** P0171, P0174 (lean) and P0172, P0175 (rich) mean the correction stood past a threshold for about a minute: MS45.1 +18 % (M56 +20) and -20 %, MS45.0 +20 %. 30 of 39 MS45.0 images have -100 % on the rich side: a missing P0172 proves nothing there. [lambda.md](lambda.md#diagnosis-that-reacts-to-rich-targets) [xdf450: c_lam_max_fsd, c_lam_min_fsd; xdf451: c_lam_max_fsd, c_lam_min_fsd; bin: 4560BO00*, 4570LO00*]

**Smallest change:** repair the leak, then the MAF cells that were driven, by the mean total trim. [load.md](load.md#correcting-a-maf-curve)

## Load clipped or substitute load

Calculate load = air mass x 5555.6 / rpm for each row and compare with `LOAD(MG/STK)`.

| Pattern | Cause |
| --- | --- |
| `MASSAIRFLOW` flat at 1024, voltage still climbs | end of `id_maf_tab`: B30 from 4.79 V, M56 from 4.82. B25 rises to the last cell, 993 or 969.5 kg/h |
| voltage flat below 5 V, rpm climbs, lambda goes lean | the sensor itself is at its end. Without the lean part the engine simply takes in no more air |
| air mass still climbs, load flat at 1389 | number format of a stock program |
| air mass reads 0, end value or nonsense, load looks smooth | substitute load from throttle and rpm |
| load never above about 520, same curve in every pull | `ip_maf_1_diag__n__tps_av`, highest cell 520 (B30), 511 (B25), 479 (M56) |

[xdf450: id_maf_tab, ip_maf_1_diag__n__tps_av; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4560BO00S0KA2B, 4570LO00S0OI2N; adx: MAFVOLTAGE, MASSAIRFLOW, LOAD(MG/STK)]

- **Substitute load has no flag in the log.** The sign: load follows throttle and rpm only and ignores `MAFVOLTAGE`. The codes settle it: P0102, P0103 for the sensor, P0101 for the comparison. [load.md](load.md#substitute-load-and-maf-diagnosis)
- **B30 over 890 kg/h, B25 and M56 over 750 kg/h:** `c_maf_max_diag` sets the sensor fault while the sensor is healthy. [xdf450: c_maf_max_diag; bin: 4560BO00S0LA2B, 4560BO00S0BA2O, 4570LO00S0OI2N] The log then jumps to substitute load, near the same air mass each time.
- **Flat table, load still climbing:** the maps end before the load does. Spark stays on the last column (700 mg/stk on B30, 600 or 550 on 2.5), knock maps at 523 (2.5: 398 or 441), cams at 600 (B25 480, M56 440). [load.md](load.md#ceilings-of-every-load-and-airflow-item)
- **Leak after the MAF on a boosted car:** air is lost in boost, so measured load is too high and lambda rich or the trim negative. A leak behind the throttle also draws air in vacuum: lean at idle, rich in boost. Pressure test.
- **Smallest change:** raise the one item that ends first, then its monitoring partner. More airflow than the table holds needs a larger housing and a rescaled `id_maf_tab`, or the 2048 kg/h patch (`4570LO02S` only). [forced-induction.md](forced-induction.md#where-the-numbers-end)

## Injector out of duty

**Duty = injection time in ms x rpm / 1200.** Stock B30 is at about 75 (LA2B) to 80 % (04J2R) at 6000 rpm and 565 mg/stk. [fuel.md](fuel.md#worked-example-a-full-load-cell) 100 % is 18.5 ms at 6500 rpm.

- **Lambda goes lean as duty passes about 95 %:** injector too small, or pressure too low and time long because the controller adds. Check: calculate the expected time from load. If the logged time is more than 10 % above it, look at the trim, then at pressure. [injectors.md](injectors.md#the-items)
- **Lean from a certain fuel mass, duty only 70 %:** the pump, not the injector.
- **Under boost, lean by the square root of pressure:** the regulator has no manifold hose. At 0.5 bar boost flow falls by about 7 %. Fit the hose and set `ip_fac_ti_prs` to 1.0. The table alone cannot repair it: the model sees no boost. [injectors.md](injectors.md#boost-and-fuel-pressure)
- **Extra measurement:** rail pressure on a gauge through the whole pull. `FUELPRESSURE` in the ADX has no sensor behind it.
- **Smallest change:** none in the tables. Lower rpm or load, or fit larger injectors and set both constants, dead time and the time tables.

## Throttle closes at full pedal

The throttle angle answers a torque request. Look at spark, rpm, speed and load in the same rows:

| In the same rows | Cause | Item |
| --- | --- | --- |
| rpm within 150 of the limit | rev limiter closes ahead of the cut | `id_n_max_mt`, `id_t_n_max_pred_mt__gear` |
| speed constant at 206 to 254 km/h | speed limiter | `c_vs_max` |
| spark falls at the same time, short, then all back | fast intervention: gearbox shift, DSC | none; repeat with DSC off |
| load 150 mg/stk or more over `ip_maf_sub_mon` | torque monitoring | next section |
| opens only to 50 to 75 deg, steady, no pull of spark | manifold model too high for `ip_maf_sp`, or a torque limit | `ip_eff_vol_*`, `ip_tps_sp_mdl_bas`, `id_tq_p_max_mt` |
| throttle about 20 deg and stays | limp home of the position sensor | `c_tps_max_diag` |
| `PVS` itself falls while the foot is down | pedal sensor, floor mat, brake pedal together with gas | `ip_pv_lih_max` |

[xdf450: id_n_max_mt, id_t_n_max_pred_mt__gear, c_vs_max, ip_maf_sub_mon, ip_eff_vol_*, ip_tps_sp_mdl_bas, id_tq_p_max_mt, c_tps_max_diag, ip_pv_lih_max]

**After boost was added** the picture names the half that is missing [wiki: Siemens MS45#Boosted Applications]:

| Picture | Cause |
| --- | --- |
| full throttle far too early in the pedal | stock model: too little air in it |
| never fully open, from the start of the pull, the same angle at the same rpm in every gear | model raised, `ip_maf_sp` not |
| opens fully, then closes as load climbs, limp mode or a code | monitoring: `ip_maf_sub_mon` or a torque copy left stock |
| `AMP` drifts by two steps or more in the pull | MAF and model disagree. One step (21 hPa) is nothing |

- **Tell the model from a limit:** read the codes, then repeat with DSC off and in another gear. A limit follows gear, speed or time. A model fault follows rpm and is there in every pull.
- **Extra measurement:** real manifold pressure on an external sensor; torque and intervention status are not logged.
- **Smallest change:** one factor per rpm for the slopes of the model, the cells of `ip_maf_sp` and the load axis of `ip_tqi_ref__n__maf`, refit `ip_iga_ref__n__maf` on that axis, then the monitoring copies. [forced-induction.md](forced-induction.md#the-torque-model-for-boost) Opening the monitoring limits alone does not open the throttle.

**Full throttle at half pedal** without boost: the model has too little air in it, or `ip_maf_sp` is too high.

## Cut or limp mode by torque monitoring

**The log shows:** a healthy pull, then the throttle shuts within a few rows, load collapses, spark may drop. Afterwards power stays low until the ignition is cycled. A counter decides (+2 per event to 24, `c_abc_max_tqi_av_mon`); how often it counts has no source, so no trip time can be given. `c_t_tqi_mon` is not one: it is the lag allowed after a falling request. [xdf450: c_t_tqi_mon, c_abc_inc_tqi_av_mon, c_abc_max_tqi_av_mon; bin: 4560BO00S0LA2B]

| Pattern | Likely check | Code |
| --- | --- | --- |
| high load, any rpm | calculated torque over permitted, `ip_tqi_dif_max_mon`, and the tighter `ip_tqi_dif_max_mon2` (40 to 50 Nm in mid range) | P16C1 / 28AD |
| load about 150 mg/stk over throttle-based load | `ip_maf_sub_mon` with `ip_maf_sub_thd_mon` 152.5 | P16A7, P16A8 / 28A2 |
| only above a torque, all gears | `ip_tq_max_clu_max_mon` | read the memory |
| from the first start after a flash | monitoring sum wrong, `val_mo3_cal_cks_high`, `val_mo3_cal_cks_low` | read the memory |

[xdf450: ip_tqi_dif_max_mon*, ip_maf_sub_mon, ip_maf_sub_thd_mon, ip_tq_max_clu_max_mon, val_mo3_cal_cks_*; bin: 4560BO00S0LA2B]

**Limp home forms:** rpm held near 1312 (`c_n_max_mtc_lih`): throttle fault. Pedal capped at 43 % at low rpm and 31 % from 1600: pedal fault. Throttle never above 20 deg: position sensor. [torque-throttle.md](torque-throttle.md#limp-home)

- **Sensor or tables?** The same thing on the stock file: hardware (pedal, throttle, MAF). Only on the tuned file: a main table without its monitoring copy. The pairs: [torque-throttle.md](torque-throttle.md#which-edits-need-a-monitor-copy).
- **Smallest change:** carry the change of `ip_tqi_ref__n__maf`, `ip_iga_ref__n__maf` or the pedal map as a factor or difference into `ip_tqi_ref_mon`, `ip_iga_ref_mon`, `ip_fac_tq_req_driv_mon` and their `_mon2` twins, interpolated on their own axes. Correct the monitoring sum, then the CRC. Raise the margins `ip_tqi_dif_max_mon` and `ip_tqi_dif_max_mon2` only when the two calculations agree and it is still short.

## Limiter too early

**The log shows:** rpm stops or saws, injection time drops to 0 or the throttle closes first, lambda jumps lean. Read the rpm and compare with the image. Steps are 32 rpm.

| Rpm | What it is |
| --- | --- |
| 6480 to 6620 | normal limit of most images; automatic about 100 higher in high gears |
| 6700 | increased limit of the MS45.0 C images, 2nd gear (SMG 2nd and 3rd) |
| 6800, 6900 | ZHP; the automatic image has 5380 from 5th gear below 225 km/h |
| about 5000 in reverse | reverse limit |
| about 4000 | SMG gearbox fault |
| near 1300 | throttle limp home |
| 50 to 150 under the set limit | look-ahead closes early in low gears |

[limits.md](limits.md#stock-rev-limits) and [limits.md](limits.md#other-rpm-limits)

- **You raised the limit and nothing changed:** wrong gearbox table (`id_n_max_mt` against `id_n_max_at`), or only the normal and not the increased set `id_n_max_h_*`. [limits.md](limits.md#the-increased-limit)
- **Limit right in some gears only:** the gear or speed signal. `GEAR` 0 while driving uses the first cell. After a swap without wheel speeds see [limits.md](limits.md#without-a-speed-signal).
- **Soft in first and second gear:** `id_t_n_max_pred_mt__gear` looks ahead. Normal.
- **Injection time present, power gone, spark breaks up:** not a limiter. Coil, plug gap or crank signal. An oscilloscope decides.
- **Smallest change:** the cell of the gear in the basic and the `_h_` table, below `c_n_lim_min`. [limits.md](limits.md#raising-the-rev-limit)

## Flat torque, timing pulled

Compare `IGNITIONTIMING` with the RON98 map `ip_iga_bas_ron_98__n__maf` at the same rpm and load, then with RON91. Stock L/N at 500 mg/stk and 2500, 4500, 6500 rpm: RON98 22.5, 25.5, 25.5; RON91 about 12, 19, 20 deg. [bin: 4560BO00S0LA2B]

| Timing | Cause | Check |
| --- | --- | --- |
| on RON98 plus overlap offset | spark is not the problem | next step of the power table |
| 3.0: -5 to +4 deg off RON98 at high load, repeatable | overlap offset, stock behaviour. Large overlap takes spark away, small adds | [ignition.md](ignition.md#overlap-offsets) |
| 2 to 8 deg under, smooth, all rpm, hot day | temperature table `ip_iga_bas_temp_cor__tco__tia` | at 97 C coolant -2.6 to -3.8 at 50 C intake, -6.8 to -8.3 at 80 C |
| the same after standing hot, fades while driving | heat soak: the intake sensor sits in the warm MAF housing | `INTAKEAIRTEMP` falls during the pull; repeat after 2 min of cruise |
| between RON98 and RON91, same share everywhere | octane adaptation learned poor fuel | better fuel, then drive at load below 4500 rpm, where it learns |
| sudden steps of 3 to 5 deg, slow return | knock retard | next section |
| only 0.5 s after tip-in, up to 20 deg | load-step retard `ip_iga_tra_knk`, 3.0 images | normal |
| under RON91, throttle closes as well | intervention or limiter | gear, DSC, rpm |
| under RON91, throttle open | fault reaction or edited map | codes, compare the bin |

[xdf450: ip_iga_bas_ron_98__n__maf, ip_iga_bas_temp_cor__tco__tia, ip_iga_tra_knk; bin: 4560BO00S0LA2B, 4570LO00S04J2R]

- **What is missing:** no channel gives octane factor or retard. Calculate base map + overlap + temperature first; only the rest is adaptation or knock.
- **Only the timing of cylinder 1 is logged**, though all six knock voltages are. Knock on cylinder 4 can cost power while logged timing stays perfect.
- **Flat torque with correct timing, lambda and load:** cam or DISA switching point, or exhaust. Not spark.
- **Smallest change:** intake heat and fuel first. If poor fuel stays, lower the RON98 cells that were driven by 1 to 2 deg. [ignition.md](ignition.md#knock-fuel-quality-adaptation)

## Knock or sensor noise

`KNOCKVOLTAGE1` to `KNOCKVOLTAGE6` are noise levels of the sensors, not knock counts. The cylinders differ in level because of their distance to the sensor. [adx: KNOCKVOLTAGE*] Compare each cylinder only with itself at the same rpm and load.

| Knock | Noise or fault |
| --- | --- |
| one cylinder jumps to about twice its own level for a row or two | all six rise together with rpm: engine noise |
| logged timing steps back 3 to 5 deg soon after (if it is cylinder 1) | timing does not react over several events |
| at high load, near peak torque, hot intake | at light load or in overrun: mechanical, valve train |
| gone with 2 deg less timing or better fuel | stays with less timing |
| comes and goes | one cylinder higher by the same factor at idle, cruise, full load **and in fuel cut**: no combustion there, so not knock |

- **Two sensors serve six cylinders**, so there is no sensor to swap between two single cylinders. One high cylinder with calm neighbours is not a dead sensor or wire, which shows on three. Look for a noise near that cylinder or a wrong window. Taking timing out does not change it. [xdf450: ip_knkwb_*] [assumed: sensor 1 hears cylinders 1 to 3, sensor 2 hears 4 to 6]
- **Control is off** below about 125 to 190 mg/stk at 90 C coolant, by image and rpm (`ip_maf_min_knk__n__tco`). A jump under that gives no retard. [xdf450: ip_maf_min_knk__n__tco]
- **Flat near 0 or near 5 V, three cylinders together:** sensor or wire, BMW code 27E2 or 27E3. The plausible window is about 0.1 to 4.8 V (`c_nl_min_diag`, `c_nl_max_diag`). A fault takes timing away on all cylinders. [xdf450: c_nl_min_diag, c_nl_max_diag, fmy_id_knks_*]
- **Missed events:** at 25 rows/s and 6000 rpm twelve combustions pass between two rows. A clean log does not prove a clean engine. Use det cans or an independent knock monitor for the last degrees.
- **Always the same cylinder, any fuel:** lean injector, deposits, coolant flow, plug. Swap injector and plug to another cylinder and see if it follows.
- **Smallest change:** 2 deg out of the cells concerned, or cooler air. Do not raise the threshold factors `ip_fac_thd_knk_0__n__maf` to quiet a noise before det cans prove it is noise. [ignition.md](ignition.md#knock-detection-and-retard)

## VANOS fault and its spark map

**The log shows:** `INTAKEVANOS` and `EXHAUSTVANOS` stand at rest for the whole pull: intake 126 (3.0) or 120 (2.5, M56), exhaust about -105. Torque is weak in the middle.

**Judge between 1600 and 2800 rpm.** Stock full load maps put the exhaust within 10 deg of rest from 3000 rpm and the intake at rest from 6000 (2.5) or 6500 (3.0). There a healthy cam looks stuck. The M56 exhaust is near rest from 2200 already. [vanos.md](vanos.md#stock-setpoints)

| Condition in the log | Meaning |
| --- | --- |
| oil below -11 C or above 125 to 155 C (by rpm) | normal release limit, `ip_toil_max_ivvt` |
| `BATTERYVOLTAGE` under 10.5 | `c_vb_min_ivvt` |
| both at rest, oil and battery good | fault stored, or solenoid plug off |
| one cam stuck, the other moves | solenoid, seal or gear of that cam |
| both late by more than 0.5 s after a step | oil pressure, worn seals |
| both on target of another map | bin and log do not belong together, or the full load map took over near 85 % pedal (M56 77 to 60 %), or coolant is under 85 C and the cold maps still weigh in |

[xdf450: ip_toil_max_ivvt, c_vb_min_ivvt; bin: 4560BO00S0LA2B; adx: INTAKEVANOS, EXHAUSTVANOS]

**Spark in this state** comes from `ip_iga_bas__n__maf`, not from the RON maps. [wiki: Siemens MS45#Basic Timing Maps] At light load it is mostly higher than RON98, at high load on the 3.0 a few degrees lower than RON98 plus the small overlap offset. [ignition.md](ignition.md#stock-numbers) So timing that fits `ip_iga_bas__n__maf` and not the RON maps, with both cams at rest, marks the fault map. A tune that lowered only the RON maps has its old timing here, and a boosted engine can knock exactly when the VANOS fails.

- **Extra measurement:** solenoid test with a tool, oil pressure. The setpoint is not logged: read it from the maps, [vanos.md](vanos.md#setpoint-maps).
- **Smallest change:** repair the hardware. In the file: bring `ip_iga_bas__n__maf` down to the level of the RON maps in the load range you use.

## Dead or frozen sensors

A substitute value is constant to the last digit while the engine works. Known ones:

| Channel | Suspicious constant | Item |
| --- | --- | --- |
| `OILTEMPERATURE` | 145 C | `c_toil_sub_diag` |
| `INTAKEAIRTEMP` | 60 or 0 C | `c_tia_sub_tol`, `c_tia_sub_bol` |
| `TCO` | 114, -5.25 (M56 30) or 50.25 C | `c_tco_sub_tol`, `c_tco_sub_bol_1`, `c_tco_sub_bol_2` |

[xdf450: c_toil_sub_diag, c_tia_sub_*, c_tco_sub_*; bin: 4560BO00S0LA2B; adx: OILTEMPERATURE, INTAKEAIRTEMP, TCO]

- **Consequences to expect:** oil at 145 parks the cams below about 2000 rpm; intake at 60 takes timing; coolant at 50 stops full load enrichment on M54.
- **Bad value instead of a constant:** when someone set the fault counter `c_abc_inc_*` to 0, the DME keeps the raw value, for example -40 or 140 C.
- **`MASSAIRFLOW` near 0 with the engine running:** sensor or plug. **Slow and low at high flow, right at idle:** dirty element; trims positive and growing with air mass.
- **Constant in every log:** maybe no sensor at all. [log-channels.md](log-channels.md#channels-without-a-sensor-behind-them)
- **Extra measurement:** voltage at the DME pin with the plug on. [pinouts.md](pinouts.md)
- **Smallest change:** the sensor or the wire, never the curve.

## What a log shows

A finding is ready when it has four parts: rows (time, rpm, load), expected value with its item, measured value, and the test that excludes the second cause.

Example: "3.2 s, 5200 rpm, 540 mg/stk. `ip_lamb_fl__n` 0.88, wideband 0.95, both trims +28 %. Injection time 19.4 ms, duty 84 %; 15.3 ms expected without trim, so the controller did add its 28 %. Fuel is still short, so supply or airflow. Rail pressure next: a drop during the pull means pump; steady pressure means MAF curve or constant." (invented log, 04J2R tables, MS45.1)

When channels do not decide it, say which measurement does.

## Flaws to look for

- Fuel corrected from the AFR channel of an MS45.0.
- Lambda on target on MS45.1 called good while the trim stands at +20 %.
- Short-term trim near 0 called healthy without the learned value.
- `MANIFOLDPRESSU`, `FUELPRESSURE` or `EGTTEMP-BANK1` used as a measurement.
- M54 pull at 70 to 79 % pedal judged against the full load table.
- Lambda compared with the row of the same time, not 0.2 s earlier, at fast rising rpm.
- Timing of cylinder 1 taken as proof that no cylinder is retarded.
- Knock levels compared between cylinders.
- Timing of a 3.0 compared with the bare RON98 cell, without the overlap offset.
- Trims corrected in a table while an exhaust leak or a misfire is still there.
- Closing throttle "fixed" by a wider `ip_tqi_dif_max_mon`, torque tables still wrong.
- Two changes between two logs.
- Limits taken from another image. Compare with the bin that was in the car.
- Codes not read, or cleared before the log.
