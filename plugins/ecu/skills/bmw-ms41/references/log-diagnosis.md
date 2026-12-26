# BMW MS41: log diagnosis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What an MS41 log cannot show
- Judge the log first
- Rebuild load and expected fuel
- Which trim is which
- Lean or rich at idle and part load
- Lean or rich at full load
- Trim at its limit, one bank off
- Injector out of duty
- Air mass meter at its end, load beyond the map
- Spark lower than the map, knock
- VANOS not switching
- Idle hunting, stall after a lift
- Cut at a limiter
- Overrun and catalyst protection
- Start and warm-up
- Battery and sensors
- What a log shows
- Flaws to look for

What is measured comes from one ID59 car (1429373) in neutral, up to 4074 rpm. No published log shows an MS41 at load, at full throttle, with knock or at a limiter. So every pattern for those states is [assumed: from the tables and items named / the test in the same row]. Values are from the images named; compare with the bin that was in the car.

## What an MS41 log cannot show

| Missing | Use instead |
| --- | --- |
| air-fuel ratio | external wideband. The front sensors show only rich or lean of lambda 1 [train: 69] |
| commanded lambda | the bin: MS41 has no lambda target table. Full load is `ip_ti_fl__n` ("Fuel Injection - Open Loop Enrichment") on top of the base map, [fuel.md](fuel.md) |
| boost, fuel pressure, exhaust temperature | external sensors. No such channel is published |
| knock events, knock sensor voltage | learned knock grids at 0xD840 before and after, det cans, [knock.md](knock.md) |
| which spark map or correction is active | base map, heat and tip-in tables, calculated by hand |
| target idle speed, idle valve duty | `ip_n_sp_is__tco` ("Nominal Idle Speed") in the bin. "Idle Valve Pos" goes negative, so it is a controller part [log: car-b1fixed.csv] |
| VANOS command | no proven channel. Switch points are in the bin, [vanos.md](vanos.md) |
| full load, fuel cut, closed loop as a flag | the published state bits do not work on 1429373. Use throttle, speed, sensor voltage and trims |

Address lists and proofs: [log-channels.md](log-channels.md). Read the fault memory with every log, before and after: [dtc.md](dtc.md).

## Judge the log first

Start with `scripts/ms41_log.py summary LOG`. It covers checks 2 to 6 and 8, dead and frozen channels, rebuilt load, what the long trim holds. `show` prints the corrected rows; `maps`, `fuel`, `duty`, `spark`, `idle` and `warmup` serve the sections below; `maps` needs `--def` and `--bin`. The script's thresholds are assumed (`--set` changes them), and it names states, not causes. A log that fails 1 to 3 gives no fuel or spark numbers until it is corrected.

| # | Check | Good | Bad means |
| --- | --- | --- | --- |
| 1 | part number of the program known, and the address column the tool used | the column of that number | shared channels are right; load, trims and battery are not. 1429373 with the 1429861 column is the known case |
| 2 | load channel against air mass x 5556 / rpm, steady rows | within 10 % | wrong address: rebuild it, next section. Check at two speeds: newer e36cli files on 1429373 scale the air mass word to fit at idle only |
| 3 | battery, engine running | 13 to 14.5 V | 0 to 5 V: wrong address |
| 4 | a channel that never changes | explained by the state (speed 0 in the garage) | dead address or dead sensor, see below |
| 5 | time column | rises, steps even | a step back or a step over 3 x the median: joined files or a lost link |
| 6 | rows per second against the event | 9 or more for a pull | at 1 row/s only steady states count |
| 7 | coolant | over 80 C for map work | warm-up factors are still in the fuel |
| 8 | each bank for itself: sensor swings, controller moves | both banks do | that bank is open loop. Its trim is an old number: do not compare it with the other bank |

[ldef: Engine Load, Battery Voltage, Coolant Temp] [log: car-b1fixed.csv, car-coldstart.csv] The limits in rows 2, 5, 6 and 7 are working values [assumed: practical margins / your own steady rows].

- **Part number and column.** 1429861, 1437806 and 1406464 have published columns that no capture confirms. 1429373 has its own corrected addresses; with the 1429861 column it shows load 1 to 2 at idle, battery 0 to 5 V, long trim near -43 % or additive trim near -175 ms. 1430144, 7505858 and 1437804 have none: only shared channels and the status block. [log-channels.md](log-channels.md)
- **Frozen by address:** "Ignition Advance" (0xE989) stood at 24.14 deg in all three states, engine off, start and idle. It is no angle. "Knock Retard (Global)" stood at -48. [log: car-coldstart.csv, car-b1fixed.csv] **Frozen by a dead part:** a front sensor at 4.87 to 4.90 V with its controller at exactly 0, while other channels move. [log: car-revtest.csv]
- **Units.** Throttle is percent of the byte: x 1.195 gives the degrees of the calibration tables, so 67.5 deg is 56.5 %. [dio: ID60/Detection - Open Loop Enrichment] [ldef: Throttle Position] Injection time has no dead time in it (shown at idle only). Front sensors are 0 to 5 V, **high is lean**. [train: 69] Newer e36cli files show them as percent rich.
- **Rate.** e36cli wrote 0.96 rows/s with 31 channels and 2.1 rows/s with 11. [log: car-coldstart.csv, car-revtest.csv] A tip-in or a knock event lies between two such rows. For the first half second after a throttle change a log at this rate proves nothing.
- **One row is not one moment** with memory reads. The first blip row gives 119.5 kg/h at 794 rpm = 836 mg/stroke, which this engine did not breathe; the next row gives 362. [log: car-revtest.csv] Drop rows in which rpm changes by more than about 10 % to the next row before you divide channels.
- **Joined logs.** Coolant or adaptation that jumps between two rows while time runs on: two drives, or two calibrations. Split there. An adaptation at 0 after the joint means it was cleared. Rows with a time and no values mark a lost link in an e36cli file. [repo: jjshoots/e36cli/src/e36cli/datalog.py]

## Rebuild load and expected fuel

For every log, whatever the load channel says (`ms41_log.py maps` compares both with the bin):

    load [mg/stroke]   = air mass [kg/h] x 5556 / rpm
    expected PW [ms]   = (base + VANOS correction) x (1 + enrichment)
    fuel ratio         = (logged Injector PW - additive time in use) / expected PW
    duty [%]           = (Injector PW + dead time) x rpm / 1200

- Base is `ip_tib__n__maf` ("Fuel Injection - Base"), the correction `ip_ti_ivvt__n__maf`, both at this rpm and load. Enrichment is 0 warm in closed loop and `ip_ti_fl__n` at full load.
- At warm idle on the ID59 car the ratio is the total trim. The additive time, 0.16 to 0.42 ms there, is up to a tenth of the pulse; at full load it hardly counts. [log: car-b1fixed.csv] [bin: ID59] At full load it should show the learned trim that no wideband shows [assumed: the learned value is applied there too / one pull with cleared adaptations].
- A ratio far above 1 + trim at high load: catalyst protection or load enrichment is in, or the bin is not the one in the car.

Example, ID60-328i image, 4600 rpm, 352 kg/h, full throttle: load 425. Base 10.26 ms, enrichment 0.148, so 11.78 ms expected with VANOS off. Logged 12.5 ms is a ratio of 1.061: +6 % learned. Duty (12.5 + 0.55) x 4600 / 1200 = 50 %. [bin: ID60-328i] (the logged value is invented, additive time 0)

## Which trim is which

| Program | Correction the DME applies | Do not |
| --- | --- | --- |
| 1429373, published addresses (`ltft_b1`, or `lambda_integrator_b1` in newer files) | that channel alone, it is the total factor, plus the additive time | add the short trim |
| 1429373, corrected addresses | adaptation + controller, plus the additive time | |
| others, published addresses | long + short trim [assumed: from the ID59 result / one warm idle read] | trust it before the check below |

- Positive adds fuel. [train: 80] Check: a real adaptation stays inside -8 to +12 % and stands still for a minute. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] A "long trim" of 13 to 20 % that moves is the total. [log: car-b1fixed.csv]
- Average over at least ten sensor switches. In that log the total swung between 13.2 and 19.8 % at steady idle; its mean was 17.2 %. [log: car-b1fixed.csv]
- Controller exactly 0.00: open loop, fuel cut or a dead sensor. Not a perfect map. The short trim of 1429373 is no proof of the opposite: it holds its last value in a fuel cut. [log: car-revtest.csv]

## Lean or rich at idle and part load

**Idle.** Use rows with coolant over 80 C, throttle 0, rpm steady, "EVAP Purge Duty" 0. Only for banks that pass check 8.

| Pattern | Cause | Item | Test that settles it |
| --- | --- | --- | --- |
| both banks positive, fades with rising air mass | air leak behind the meter | none | same load at twice the rpm: a leak halves, dead time stays. Smoke test |
| both banks off, fades with longer pulse, not with air mass | dead time | `ip_ti_add_dly__vb` ("Fuel Injector - Dead Time / Latency") | headlamps and blower on: the trim moves with battery voltage |
| both banks negative after an injector swap | pulse at its floor, or items not scaled | `c_ti_min_iv` 0.352 ms, [injectors.md](injectors.md) | "Injector PW" flat while air mass still falls |
| both banks negative, sensors rich | pressure too high, regulator diaphragm, dripping injector | none | pressure gauge, vacuum hose of the regulator dry |
| both banks negative, purge duty above 0 | fuel vapour from the canister | [devices.md](devices.md) | clamp the hose, log again |
| one bank positive | leak at that end of the manifold, exhaust leak before that sensor, injector | none | "Trim at its limit, one bank off" |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] [ldef: EVAP Purge Duty, Injector PW]

- The additive value is learned below 820 rpm and 223 mg/stroke (ID12 169), the multiplicative one above 1250 rpm (ID12 1500). [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] Large additive, small multiplicative: leak or dead time.
- `ip_ti_is__n_dif_cor` adds up to 15 % when idle is 100 rpm too slow. [bin: ID41-328i, ID59, ID60-328i] Fuel that follows the rpm error is this table.

**Part load.** Steady rows only, 2 s of constant throttle, controller moving. Sort the total correction by load, rpm and meter voltage.

| Pattern, both banks | Cause | Item | Test |
| --- | --- | --- | --- |
| same percent everywhere | injector factor, fuel pressure, fuel | all ms items | pressure gauge |
| follows meter voltage at any rpm | sensor curve or other housing | `id_maf_tab__v_maf_1__v_maf_2` ("MAF") | same voltage at two speeds gives the same trim |
| follows rpm and load cell, not voltage | base map | `ip_tib__n__maf`, with `ip_ti_ivvt__n__maf` | same voltage, other rpm: other trim |
| steps at about 1000 or 4100 rpm, or where load crosses the VANOS threshold | one of the two fuel maps | `ip_ti_ivvt__n__maf` | plot against the switch points of the bin |
| 5 % lean on a wideband, controller 0 all the time | lambda control off, the enleanment map works | `ip_ti_cat_var__n__maf` ("Fuel Injection - Enleanment (No Lambda) (new)") | Byte 6, [lambda.md](lambda.md) |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- Both can be in one log: sort by voltage first, then by cell.
- Lean on the wideband, trims near 0 and the front sensor switching: trust neither first. The DME holds lambda 1 at its own sensor. Exhaust leak or wideband calibration.
- New cell = old cell x (1 + mean correction). With VANOS active correct the sum of both maps. [fuel.md](fuel.md)

## Lean or rich at full load

The first question is whether the DME asked for a rich mixture. The trigger is throttle angle over rpm, `id_pvs_fl__n` ("Detection - Open Loop Enrichment").

| Condition | ID41, ID59 | ID60 | ID42 | ID12 |
| --- | --- | --- | --- | --- |
| throttle channel needed from 4100 rpm (ID41, ID59 at 3600: 60 %) | 56.5 % | 56.5 % | 61 % | 52 % |
| 1120 to 3100 rpm | **never** (119.5 deg): lambda 1 there is the calibration | 52 to 56.5 % | 56.5 to 61 % | 52 % |
| coolant below 75 C needs | 120 km/h | 120 km/h | 120 km/h | no such limit |

[bin: ID41-328i, ID59, ID60-328i, ID60-528i, ID42-alpina, ID12-M3] [xdf: id_pvs_fl__n, c_tco_min_fl, c_vs_min_fl]

| Controller | Front sensor | Wideband | Meaning | Look at |
| --- | --- | --- | --- | --- |
| still moving | switches | about 1.0 | closed loop: no enrichment asked | the table above, throttle opening, coolant |
| stops | steady low | equals 256 / (256 + X), X = raw cell | as mapped | nothing |
| stops | low | off by about the controller part at cruise | correction not learned yet: only the adaptation acts here | base map, sensor curve |
| stops | low, high only past lambda 1 | leaner than mapped, worse with fuel mass | supply, or injector out of duty | duty, then fuel pressure gauge through the pull |
| stops | low | much richer than mapped, more with rpm or retard | catalyst protection | `ip_maf_min_cop__n__iga_dif` ("COP - Minimum Load") |

- A low front sensor does not prove the target: at lambda 0.98 it still reads rich. Without a wideband a log cannot clear full load.
- Decide between supply and map by the fuel ratio. PW as expected and lean: the fuel does not arrive, or the air is not measured. PW too short: load, map or trigger. Then raise fuel by 5 % for one pull: if the wideband does not move by 5 %, no table helps.
- Example for a finding: 4600 rpm, 425 mg/stroke, ID60-328i. Mapped lambda 256 / (256 + 38) = 0.871, ratio 1.06 as learned at cruise, wideband 0.98. It needs 12.5 % more fuel on top of what cruise needs. Pressure next. [bin: ID60-328i] (invented log)

## Trim at its limit, one bank off

A value at its end is a lower bound of the error. Limits in the images: controller -28 / +28 %, adaptation -8 / +12 %, additive -0.50 / +0.50 ms. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

On 1429373 the published channel is the total: it ends at +40 / -36 %.

| Pattern | Cause | Test |
| --- | --- | --- |
| one bank frozen with controller 0, the other high | **the frozen bank has the dead sensor.** The high bank may show an error of both | repair the sensor, then compare |
| both banks at +12 %, controller positive too | sensor curve, pressure, leak | tables above |
| one bank at +12 %, other normal and its sensor swinging | that bank: injector, manifold or exhaust leak, sensor | swap parts between banks |
| controller at -28 %, sensor never above 0.9 V | zirconia sensor or converter fitted: always read as rich | look at the part, wideband shows lean |
| controller at -28 %, sensor swung to 4.8 V before | really rich | pressure, dripping injector, purge, injector items |
| controller 0, sensor 4.9 V flat | open circuit, dead or cold sensor, or no closed loop yet | code 25 or 55 (heater); the other bank switches when warm. 75 and 76 can stay silent: 4.88 V is under their limit of 4.96 V |
| controller at +28 %, sensor high but moving at times | really lean, or exhaust leak | wideband, then pressure test of the exhaust |

[train: 69]

- Bank 1 is cylinders 1 to 3, bank 2 cylinders 4 to 6. [train: 72] A fault on three cylinders is a bank. A fault on one shows as a weak trim on its bank, plus a misfire.
- **Misfire reads lean**: unburnt oxygen passes the sensor and the DME adds fuel for nothing. Rough running with one bank positive: ignition first, trims later.
- The logged car shows why. Bank 1 stood at 4.88 V with its trim fixed at +5.5 %, bank 2 had its adaptation at the +12 % limit: it looks like a fault of bank 2. [log: car-revtest.csv] After the repair of the bank 1 sensor circuit both banks stood 16 to 17 % positive: one common cause. [log: car-b1fixed.csv] That cause is not known.
- ID42, ID60 and ID12 store a fuel system fault at +-20 % (ID42 +30 / -31). [bin: ID42-alpina, ID60-328i, ID12-M3] MS41.0 has no such monitor, so no code there proves nothing.

## Injector out of duty

Add the dead time first (`ms41_log.py duty` does): 0.554 ms at 14 V, 0.853 at 12 V in all images, step not tested on a car. [bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] 100 % is 120000 / rpm: 20 ms at 6000, 18.5 at 6500. The wiki advises at most about 90 %. [wiki: Siemens MS41#Injector Duty Cycle] The channel can show more time than a cycle has [assumed: the value is calculated, no limit item found / a log above 100 %].

| Pattern | Cause | Test |
| --- | --- | --- |
| duty over 90 %, wideband leaner with rpm | injector too small | same load at lower rpm is right |
| duty under 80 %, lean from a certain air mass on | pump, filter, regulator | pressure gauge |
| lean only with boost, by the root of the pressure | regulator hose off | hose, gauge against manifold pressure |

## Air mass meter at its end, load beyond the map

Compare "MAF Sensor Voltage" and "Mass Air Flow" with the curve in the bin: cell = V x 51.15, [sensors.md](sensors.md). Two rows show which curve is in the DME.

| Pattern | Cause | Test |
| --- | --- | --- |
| voltage and air mass do not fit the bin | other bin in the car, or 2048 kg/h mode (factor 2) | mode byte, [load.md](load.md) |
| fit is good, trims grow with voltage | sensor dirty, other housing or filter | clean or swap, same tables |
| air mass flat at 725 kg/h (ID42 838), voltage near 5 V, rpm climbs | meter pegged | rebuilt load falls with rpm, wideband goes lean |
| air mass flat, voltage well below 5 V | the engine takes no more air | lambda stays right |
| air mass jumps at steady throttle and voltage is noisy | reversion or turbulence | flow straightener, longer pipe; do not average it into the curve |
| voltage dead, load smooth and following only throttle | substitute load `ip_maf_diag_1__n__pvs_av` ("AlphaN - TPS") | code 8 |
| load part from rebuilt load above a throttle angle (36 deg, ID42 18, ID12 32), steady | `c_thr_maf_add_min` ("Alpha-N Mode - Minimum TPS (new)") | needs a proven load address |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] [ldef: MAF Sensor Voltage, Mass Air Flow]

- Rebuilt load comes from the meter. It cannot show that the DME left the meter: use "Injector PW" / base time to see the load the DME really used.
- A boosted engine trips the sensor fault at 1002 mg/stroke (`c_maf_max_diag`), and in ID60 and ID12 the throttle check in early spool, 1504 to 3488 rpm at 153 to 349 mg/stroke. The ID42 image has that check opened wide. [bin: ID60-328i, ID12-M3, ID42-alpina]

| Rebuilt load, mg/stroke | What has ended | Sign in the log |
| --- | --- | --- |
| 501 (ID42, ID12 550) | knock windows and thresholds | none |
| 523 | heat correction, lambda maps, knock retard limit | spark no longer falls further with heat |
| 700 (ID42 750) | base fuel and spark | PW stops while air mass per stroke climbs, wideband lean |
| 1002 | sensor fault limit | PW drops to a throttle-only value |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3]

- PW flat above 700 at rising load proves that the last column is held. PW that still rises means the DME extrapolates. No source settles it. [load.md](load.md)
- Lean factor if held: rebuilt load / 700. 800 mg/stroke turns a mapped 0.80 into 0.91. Remedy: stretch the axis, not more enrichment. [forced-induction.md](forced-induction.md)

## Spark lower than the map, knock

Read the angle from the channel published as "Knock Retard" (0xE98D). On the ID59 car it behaves like the live angle: 17.25 deg at warm idle. [log: car-b1fixed.csv] Its scaling and its meaning on other programs are not proven: warm idle must read near the idle table (15 deg in ID59), not 24.14 or -48. Whether it is one cylinder or a common value is not known. Calculate: base `ip_igab__n__maf`, then the heat correction. Do it with and without `ip_iga_ivvt__n__maf`; which one is right is open, see [ignition.md](ignition.md). Only what is left over needs a cause.

| What is left over | Cause | Item | Test |
| --- | --- | --- | --- |
| smooth, grows with intake air and coolant | heat correction | `ip_iga_maf_n__n__maf` x `ip_fac_tia_tco__tco__tia` | repeat with cool intake air |
| only just after the throttle opens, 2 to 25 deg | tip-in retard | `ip_iga_tra_knk__n__maf` | gone in a pull from steady full throttle |
| steps of 3 or 4.5 deg, slow way back | knock retard | [knock.md](knock.md) | 2 deg less base timing or better fuel: the steps go |
| first minutes, up to 10 deg and more | catalyst heating | `id_t_iga_ch__tco_st` | gone after it ends |
| light load, after minutes of warm idle, not ID42 | third heating function | `c_tco_min_ch_3` | drive 2 min, repeat |
| 0.1 s dips after a throttle change or a shift, up to 24 deg | anti-jerk; torque reduction or ASC | `ip_iga_aj__n__maf`; `ip_iga_tqr__n__maf`, `ip_iga_tcs__n__maf` | anti-jerk only under 4800 rpm and 132 km/h (ID12 3616, 60); then ASC off |
| constant, all loads | bin in the car is another one, or Base 2 is active (not in ID59, ID12) | `ip_igab_cat_var__n__maf` | compare the bin, Byte 6 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]

- **Recovery is the mark of knock.** At 6016 rpm a 3 deg step takes about 340 engine cycles, 7 s: the retard stays for the rest of the pull. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] Look for the rpm where it first steps. Knock below about 174 to 262 mg/stroke (90 C) gives no retard at all, because the control is blind there. [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3]
- Best evidence is the grid at 0xD840 (address not checked on a car): read it before and after three pulls. No new cells proves nothing. One cylinder in many cells is hardware, all cylinders in one cell is the map. [repo: jjshoots/e36cli/research/ms41-data.md] With code 57 or 59 the timing is a fixed conservative one. [train: 55]

## VANOS not switching

There is no proven command channel, and the "VANOS Measured Angle" (0xE9E6) stood at 18.73 deg with the engine off and at idle. [log: car-coldstart.csv] Its zero and direction are open: use it only to see a jump. The other ways, injection time against the VANOS fuel map and a pull with the solenoid plug off, are in [vanos.md](vanos.md). Expected at full throttle, warm: on from about 770 rpm to 4128 (ID41, ID59, ID60), 864 to 4160 (ID42), by road speed to 4200 to 5090 (ID12). [bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] At light load the load table decides.

| Pattern | Cause | Test |
| --- | --- | --- |
| angle channel jumps at one switch point and back at the other | probably works | plug off: the jump is gone |
| angle never changes in a pull, air mass weak at 1500 to 3500 rpm | solenoid, oil pressure, or not released | codes 21 (electrical) and 212 (mechanical); power the solenoid by hand at idle: the engine must run rough |
| same air mass curve with the solenoid plug off | it did not work before either | this comparison settles it without any channel |
| weak only until warm | release waits for coolant: 60 to 65 C after a start at 0 C intake air or less | `id_ivvt_tco_min__tia_st` |
| ID12: drops out near 4200 rpm in low gears or on a dyno | speed signal low or 0 | vehicle speed channel |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] [assumed: what the engine does in each row / the test named there]

## Idle hunting, stall after a lift

| Pattern | Cause | Look at |
| --- | --- | --- |
| total trim and rpm swing in step, sensor switches | fuel | dead time, leak, base cells at idle |
| trim steady, spark swings against rpm | controller | `ip_iga_n_dif_is__n_dif_cor`, then the I tables |
| slow wave over 2 s, idle controller value swings | too much I, or pre-control wrong | `ip_isapwm_neg_i_is__n_dif_cor`, `ip_isapwm__tco` |
| throttle channel not 0 at rest | throttle stop or sensor: closed is below 1.875 deg, 1.6 % | `c_thr_is` |
| idle steady but higher than every table | leak, stored tester offset, voltage floor | [idle.md](idle.md) |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] One row per second cannot separate these. Log rpm, air mass, controller value, spark and one trim only.

**Stall after a lift**: look at rpm where fuel returns, and at the sensor.

| Pattern | Cause | Change |
| --- | --- | --- |
| sensor lean (4.8 V) down to below 1000 rpm, then stall | fuel returns too late | `ip_n_min_puc__tco` ("Fuel Restore - RPM"), 1024 warm, up by 100 to 200 |
| sensor rich (0.5 V) at the moment of stall | too little air, or rich after overrun | dashpot `ip_isapwm_dhp__n__pvs_av`, `ip_isapwm__tco`; blow-off valve that vents measured air |
| only with a light flywheel, rpm falls very fast | intercept too weak | `c_n_max_stall`, `c_isapwm_add_i` |

[bin: ID41-328i, ID59, ID60-328i, ID12-M3] The logged car went from 4074 rpm to 751 with the sensor at 4.8 V until 921 rpm, and caught itself. [log: car-revtest.csv]

## Cut at a limiter

| Rpm or speed where it stops | What it is |
| --- | --- |
| 6496 (ID42 7008; ID12 manual 6720, 6496 at 120 km/h) | hard limit |
| 5248 (ID41, ID60), 6560 (ID42) | speed signal fault. ID59 and ID12 have it above the hard limit |
| 6016, 3488, 1504 at 30, 5.2, 1.4 deg throttle | idle valve fault |
| 4000 | anti-theft limit |
| 2496 | throttle and air mass fault together |
| 1216 | throttle fault |
| same road speed, any rpm: 210 km/h (ID60), 223 (ID12), 254 (ID42) | speed limit |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID60-528i, ID12-M3] More: [limits.md](limits.md).

- **"Effective Fuel Limiter RPM"** gives the limit in force, native protection included. [ldef: Effective Fuel Limiter RPM] On 1429373 it is at 0xED50, not 0xED52. A value of 5248 there names the speed fault at once.
- Speed fault or low hard limit: "Vehicle Speed" at 0 while the car drives, or a stored code: Rustle's text names 217, [rr: ID41/Engine Speed Limiter (VSS Error)] a title in ID12 214. [rr: ID12/DTC 214 - Vehicle Speed Sensor] 217 alone is also the missing gearbox control, [dtc.md](dtc.md). On a dyno without wheel speed it is expected.
- **Limiter or ignition break-up:** at a limiter rpm returns to the same number in every gear. Break-up moves with load and has no fixed rpm. A log at 9 rows/s cannot show single cut cylinders.
- Rpm flat, air mass and PW normal: clutch slip or a gearbox shift, no cut.

## Overrun and catalyst protection

**Overrun.** Closed throttle alone does not prove a cut. Measured on one car: [log: car-revtest.csv]

| After the lift | Sensor | Total factor | Meaning |
| --- | --- | --- | --- |
| at 4074 rpm | 4.80 to 4.82 V down to 921 rpm | +11.99 %, the adaptation alone | fuel cut |
| at 2362 and 2230 rpm | 0.44 to 0.61 V for 3 to 6 s | falls slowly | fuel on, rich |

- Warm, a cut starts near 1248 rpm, or near 1952 while the delay counter runs. ID12 does not cut below 2240. After a cold start ID41, ID59 and ID60 hardly cut. [bin: ID41-328i, ID59, ID60-328i, ID12-M3] Why the lifts at 2362 and 2230 rpm gave no cut is open: the file has no coolant channel.
- In the cut the controller is 0 and the short trim keeps an old value. Leave out all rows with throttle 0 above idle speed, and about 1 s after them.
- Spark on overrun is mapped 20 to 30 deg down. [bin: ID41-328i, ID42-alpina] That is no knock.

**Catalyst protection** shows as a mixture richer than the full load table, from about 4000 rpm, growing over the pull in small steps (0.0117 each).

| Load above which it may act, 6016 rpm (ID42, ID12 6400) | 0 deg | -3 deg (ID41, ID59 -4.9) | -12 deg (ID41, ID59, ID60-328i -15) |
| --- | --- | --- | --- |
| ID41, ID59 | 294 | 256 | 120 |
| ID60-328i | 294 | 272 | 163 |
| ID42 | 703 | 354 | 202 |
| ID12 | 381 | 294 | 185 |

[bin: ID41-328i, ID59, ID60-328i, ID42-alpina, ID12-M3] The columns are spark correction against the base.

- Rich and retarded in the same rows: find the reason for the retard first, the rich mixture follows from it. Whether it also acts at 0 deg is not settled, [fuel.md](fuel.md); a pull with the minimum load at 1389 in all cells shows its share.

## Start and warm-up

Measured cold start at 30 C: battery down to 9.99 V, first pulse 7.0 ms, then 8.7, and 930 rpm at the peak. Closed loop came between 53.6 and 59.6 C. [log: car-coldstart.csv] [repo: jjshoots/e36cli/car/research/session3-coldstart.md]

| Pattern | Cause | Look at |
| --- | --- | --- |
| rpm 0 in several rows while the starter turns | crank signal: no fuel, no pump | code 83, oscilloscope. One row proves nothing: the healthy start above has rpm 0 at 9.99 V |
| cranking rpm there, PW 0 | no release for injection: immobiliser | codes 18, 209 |
| cranks long, PW there, then fires | first pulse, fuel pressure lost overnight | `ip_tipr_cst__tco`, `c_t_efp_prev` |
| fires and dies within seconds | after-start part or idle air | `ip_ti_cast__tia__tco`, `ip_isapwm_fac_st__n__tco` |
| bad only after a hot stop | under 240 s (ID12 150): hot start factors. Longer: heat-soaked intake sensor, vapour in the rail | `ip_ti_st_rest__tco`, `c_t_max_rest`; intake air channel |
| lean or rich between 40 and 80 C, right when hot | warm-up set | `ip_ti_wup__n__maf`; ID42, ID60, ID12 have a second set, [fuel.md](fuel.md) |
| closed loop never starts, coolant stays under 60 C | thermostat or coolant sensor | `id_lam_tco_min__tco_st` |
| both sensors have begun to swing, then stay at 4.8 V after a cold start, ID42, ID60, ID12 | secondary air pump | [devices.md](devices.md) |

[xdf: ip_tipr_cst__tco, c_t_efp_prev, ip_ti_cast__tia__tco, ip_isapwm_fac_st__n__tco, ip_ti_st_rest__tco, c_t_max_rest, ip_ti_wup__n__maf, id_lam_tco_min__tco_st] [bin: ID60-328i, ID12-M3]

- Spark far below the map in the first minutes is catalyst heating: -10.5 to +0.8 deg in the logged cold idle. [log: car-coldstart.csv] Before closed loop the controller stands at 0 and both sensors near 4.9 V. [log: car-coldstart.csv] A cold sensor and a dead one look the same: bank 1 was dead in that log, and only a warm log showed it.

## Battery and sensors

| Channel | Suspicious | Meaning |
| --- | --- | --- |
| battery | under 13 V running | charging. From 14 to 12 V dead time grows by 0.30 ms, 10 % at a 3 ms idle pulse |
| front sensor | 4.87 to 4.90 V flat | open, dead or cold. A live lean signal is 4.80 to 4.82 |
| front sensor | near 0.1 V flat | short to ground or very rich |
| throttle | 25 %, constant (30 deg) | substitute `c_thr_sub_diag` [assumed: if the channel shows the substitute / unplug it once] |
| throttle volts | 0 or 5 V; closed is 0.63 V | wire or 5 V supply. Several sensors wrong at once: common supply or ground first |
| intake air | exactly 60 or 0 C | substitutes `c_tia_sub_tol`, `c_tia_sub_bol` |
| coolant | jumps to 30 or 50 C, then climbs with air flow to 120 | substitute, code 10 |
| meter volts | under 0.1 V, engine running | dead meter or its supply: it reads 0.09 V with the engine off |

[bin: ID41-328i, ID59, ID42-alpina, ID60-328i, ID12-M3] [xdf: c_thr_sub_diag, c_tia_sub_tol, c_tia_sub_bol, c_tco_sub_bol_1, c_tco_sub_bol_2, c_tco_sub_tol] [log: car-coldstart.csv, car-revtest.csv]

- After a night coolant and intake air must agree: 29.7 and 30.4 C on the logged car. [log: car-coldstart.csv] A gap of more than 3 C is a sensor or a wrong curve.

## What a log shows

A finding is ready when it has five parts: the rows (time, rpm, rebuilt load), the expected value with its item and image, the logged value, the second cause and why it is out, and the test that would prove you wrong.

- Say "not visible in this log" when it is so, and name the one channel or gauge that would decide.
- State part number, address column, rows per second and the bin in the car. Without the bin a log gives symptoms, not causes.
- One change between two logs, same gear and temperatures.

## Flaws to look for

- High sensor voltage read as rich, or a dead bank compared with a live one.
- Throttle percent compared with degrees in the bin.
- Knock excluded because the log shows none, at 1 or 2 rows/s.
- A pattern from this page quoted as measured. Only rows with a log marker are.
