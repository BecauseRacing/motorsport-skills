# Link G4X and G5: log diagnosis, running engine, part 1 (method, cuts, fuel, knock, boost)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Method
- 2. What a PC log and an ECU log hold
- 3. Oddities proven in sample logs
- 4. Which function was in control
- 5. Power cut or flat spot
- 6. Lean or rich under load
- 7. Lean or rich in transients
- 8. Closed loop lambda fights or is pinned
- 9. Knock activity and retard
- 10. Boost over or under target, oscillation

Part 2, [log-diagnosis-2.md](log-diagnosis-2.md): e-throttle, idle, VVT, misfire, gear shift, launch, traction, fuel
pressure, sensors, CAN, limits of a log. Start, stall after start and resets: [log-diagnosis-start.md](log-diagnosis-start.md).
Channel meanings, signs and state numbers: [log-channels.md](log-channels.md). Channel names below are those of real
logs; the help spells some differently ([log-channels.md](log-channels.md) section 4). The tables are diagnostic reasoning
built on the subject files named in each section. If this file and a subject file disagree, the subject file wins.

## 1. Method

Tool: `scripts/link_log.py`, subcommands `info`, `channels`, `pins`, `stats`, `show`, `events`, `trims`, `knock`,
`clipped`, `ve`, `decode`.

1. **What log is it.** PC or ECU log, firmware, time range, real sample step, markers (`info`). Section 2.
2. **What is missing.** List the channels against the question (`channels`). A missing channel is an answer
   "unknown", not "zero". If the deciding channel is absent, name it, its rate, and stop short of a conclusion.
3. **Units and signs.** MAP is absolute, MGP is gauge. `Lambda Target Error` and `CL Lambda Target Error 1`:
   positive = **richer** than target. `Boost Target Error`: positive = too little boost. `Idle Target Error`:
   positive = too fast. See [log-channels.md](log-channels.md) section 5.
4. **Sensors before conclusions.** Section 3 and [log-diagnosis-2.md](log-diagnosis-2.md) section 9: pinned,
   clipped, substituted or not yet valid values.
5. **Who was in control.** Section 4. Read the status channel at the event, not the average.
6. **Order of events.** Find the first channel that moves. The cause is the earliest change, and its lead must be
   longer than the sample step of the slowest channel involved; otherwise the order is unknown.
7. **One cause, one test.** State the setting, the smallest change, and the channel that would prove you wrong.

A tune is not inside the log. Ask for the tune saved with it, or for the tables as `.lte` files or screenshots:
without them you can say what the ECU did, not whether the table asked for it.

## 2. What a PC log and an ECU log hold

| | Sample PC log (CSV) | Three sample ECU logs (`.llg5`, Voodoo Pro) |
| --- | --- | --- |
| Channels | 754, nearly everything | 30, 43 and 50, chosen by the tuner |
| Rate | 40 Hz for all | per channel: 0.002, 0.01, 0.02, 0.05, 0.2 s |
| Limit states, `Limits Flags Word`, `Engine Kill` | present | **absent in all three** |
| Idle, boost, knock, closed loop, fuel trims other than `Accel Fuel` | present | absent in all three |
| `% Fuel Cut`, `% Ignition Cut`, `Fault Codes`, trigger state and counter | present | present |
| Units | display units of the PC | base units: kPa, deg C, lambda, kph |

[web: sample-pc-log-csv, sample-ecu-log-llg5]

- In all three ECU logs you can prove **that** the ignition was cut, not **which** limiter did it. Ask for
  `Limits Flags Word` (one channel, 15 flags, [protection.md](protection.md) section 12), `Engine Kill` and
  `Gear Shift Status` in the next ECU log.
- A 40 Hz row is 25 ms: at 6000 RPM a four-stroke turns 2.5 revolutions between rows. A single dropped tooth or a
  10 ms unload cut can fall between rows. Counters (`Trig1 Err Counter`, `Knock Count Global`, `Gear Shift Count`)
  keep the evidence.
- Statuses in a CSV are numbers. The help gives 0 Inactive, 1 Active, 2 Off for most pins and limits sent over CAN
  [help: dataforcan]; that a CSV uses them is [assumed]. Other functions number differently. Use
  [log-channels.md](log-channels.md) section 3 before you decode one, and ask for the state text at the cursor when the conclusion rests on it.

## 3. Oddities proven in sample logs

All observations [web: sample-ecu-log-llg5] or [web: sample-pc-log-csv]; how to read them is [assumed].

| Seen | Read it as | Check |
| --- | --- | --- |
| `LF Wheel Speed` and `RF Wheel Speed` constant 2559.4 kph for 21 s | Invalid filler, not a speed | Any single value for the whole log |
| In the same log `LR` and `RR Wheel Speed` constant 5.6 kph while `GPS Speed` is 0 to 0.2 | Also pinned, but **plausible**. A range check does not catch it, only "never changes" does | Compare with a second source |
| `Lambda 1` 0 for 25.7 s, then 0.83, 0.69, 0.79 within 0.3 s | Controller not in `Operating`; 0 is "no data", and the first values settle | `Lambda 1 Status`: 1, 2, 4, 5, then 6 (operating) |
| `Fault Codes` alternates 60 and 61; 60 (lambda 1) still shown at 49 s, `Lambda 1 Status` 6 from 25.7 s | The code outlived its cause. 61 can be live: `Lambda 2 Status` ends at 5 | The status decides, not the code |
| `Fault Codes` alternates 29 and 59 about every 2 s (ECU Log 2024-02-8) | Several codes are shown in turn. Two codes, not a fault that comes and goes | Collect all values of the channel |
| `Oil Pressure` 0 throughout, with codes 29 and 59 | 59 = oil pressure signal, 29 = `An Volt 7` low: the sensor input failed, the pressure is unknown | [fault-codes.md](fault-codes.md) sections 5 and 7 |
| `Exhaust Pressure` -12.198 psi, exactly minus `BAP`, constant | No sensor, but an absolute type is assumed. It feeds the lambda correction of internal and CAN controllers | [lambda.md](lambda.md) section 5 |
| 28 `Record Resume` markers in 53 s (ECU Log 2024-02-8) | Logging paused: hidden time between two neighbouring samples | Never take a rate or delay across one |
| Unrelated channels absurd from 50.0 s of 50.8 s (4116 V, -48 RPM; ECU Log 2024-03-22) | Damaged file end | Cut the log there |
| Step 0.002 s with some of 0.001 s | Uneven grid | Use the time stamps, not sample count x period |
| PC log starts at -1.602 s | Pre-trigger history, taken before the recording began | [logging.md](logging.md) section 2 |

**Cut time.** `Record Resume` in ECU Log 2024-02-8 3;56;20 pm.llg5: RPM 260 to 114, ECT 17.7 to 20.4 deg C, battery
12.9 to 10.1 V between neighbouring samples [web: sample-ecu-log-llg5]. That is a stall and a new cranking with the
pause removed. A jump in ECT within one step is the giveaway when a CSV has no markers.

**Pinned or clipped, quick test:** a channel with one distinct value; a value that sits at its highest reading in a
flat line while a related channel still moves (MAP flat while boost must rise: sensor range,
[plugins-setup-2.md](plugins-setup-2.md) section 10); a round constant that begins in one step (`Error Value`,
[sensors.md](sensors.md) section 5).

## 4. Which function was in control

| Quantity | It was decided by | Unless this is active |
| --- | --- | --- |
| Ignition angle | `Ignition Table1` (and 2) plus trims | `Idle Ignition Angle` replaces it; `Launch Ignition Trim` or `Anti-Lag Ignition Trim` in absolute mode replace it; `Max Ignition` clamps it |
| Angle of one cylinder | `Ignition Angle` | `ITrim Cylinder n` and the `Knock I-Trim Cyl n` of its allocation (n is not the cylinder) come on top, not in it |
| Fuel | `Fuel Table 1` x load, sum of trims | `% Fuel Cut` 100; minimum pulse clamp; `Fuel Calculation` not OK |
| Throttle | `E-Throttle 1 Target` | idle control, anti-lag or cyclic override, gear shift blip, torque trim |
| Idle air | `Idle Base Position` plus largest offset plus closed loop | any lockout, `ISC Override` |
| Boost duty | duty table plus trims | `Boost Status` lockout, stage 1 duty, clamps, `Torque Management Boost Trim` |
| Torque | driver request | lowest maximum or largest minimum request, see [torque.md](torque.md) section 2 |
| Firing at all | - | `Engine Kill`, limits, `% Fuel Cut`, `% Ignition Cut` |

Sources: [ignition.md](ignition.md) sections 1 and 2, [fuel.md](fuel.md) section 1, [fuel-2.md](fuel-2.md)
section 7, [ethrottle.md](ethrottle.md) section 4, [idle.md](idle.md) sections 2 and 12, [boost.md](boost.md) sections 5 to 7.

## 5. Power cut or flat spot

Channels: `Engine Speed`, `% Fuel Cut`, `% Ignition Cut`, `Limits Flags Word`, the limit statuses,
`Limit Ignition Trim`, `Limit Fuel Trim`, `Ignition Angle`, `TPS (Main)`, `APS (Main)`, `MAP`, `Trig1 Err Counter`,
`Fault Codes`.

First split: is a cut percentage above 0?

| `% Fuel Cut` / `% Ignition Cut` | Then |
| --- | --- |
| Both 100 | `Engine Kill` (stop switch, ignition switch, over voltage, anti theft, starter control, hold power) or `Throttle Safety`: [protection.md](protection.md) sections 7 to 9. Two limits, or one with `Hard Limit` = `Fuel & Ign 100% Cut`, look the same: the status decides |
| One above 0 | A limit, launch, traction, shift, torque or power management. Next table |
| Both 0, power missing | No cut. Look for retard, throttle, boost, fuel, knock, trigger loss: last table |

Which function cut (order of checking):

| Evidence in the same rows | Function | Setting to read |
| --- | --- | --- |
| `RPM Limit` active (flag 1), cut grows with RPM below the value of `RPM Limit` | RPM limiter; the ramp lies **below** the limit | `Limit Control Range`, `RPM Limit Table` |
| `MAP Limit` active (flag 2), cut follows MAP | Boost cut. Compare the limit less its range with `Boost Target`: both are absolute, a limit typed as gauge sits far below it. Then boost control was never tested: [protection.md](protection.md) section 4 | `MAP Limit Table`, range |
| `GP RPM Limit 1` or `2` active (2048, 8192) at a normal RPM | Protection built on a sensor axis: find that sensor | GP RPM limit table, `Activation Delay` |
| `E-Throttle Limit` active (16384), ceiling 1800 RPM | E-throttle fault. [log-diagnosis-2.md](log-diagnosis-2.md) section 1 | - |
| `Speed Limit` active (4) | Pit or speed limit; wheelspin counts with a `Driving` source | `Speed Source` |
| `Traction Limit` (128) | [log-diagnosis-2.md](log-diagnosis-2.md) section 7 | - |
| `Anti-lag Cut` (16), `Cyclic Idle Limit` (32768), `Launch Limit` (512) | [log-diagnosis-2.md](log-diagnosis-2.md) section 6 | - |
| `Overrun Fuel Cut Status`, fuel cut 100 with a closed throttle | Overrun, normal. A long ramp-in delays it | [fuel-start-transient.md](fuel-start-transient.md) section 9 |
| All flags 0, `Gear Shift Status` changes or `Gear Shift Count` steps | Shift cut; it has no bit and no runtime of its own | [log-diagnosis-2.md](log-diagnosis-2.md) section 5 |
| All flags 0, `Torque Management Cut %` or `Power Management Cut` above 0 | That function | [torque.md](torque.md), [motorsport-2.md](motorsport-2.md) |
| Status `Cut Decay Time`, RPM already below the range | Rest of the last event, faded over `Cut Decay Time` | Not a second fault |

What a limiter looks like: in ECU Log 2024-02-8 3;56;20 pm.llg5 `% Ignition Cut` rises from 1 to 100% between about
3800 and 4000 RPM, holds 73 to 77% at 3950 RPM, `% Fuel Cut` stays 0 and `Ignition Angle` is about 4 to 5 deg
lower than at the same MAP at 3300 to 3500 RPM [web: sample-ecu-log-llg5]. It fits a 4000 RPM limit with a 200 RPM
range and -5 deg trim, close to the vendor's typical values ([protection.md](protection.md) section 3) [assumed];
without `Limit Ignition Trim` in the log, the angle drop can also be the table. No status channel was logged, so
the limiter is unnamed: the shape also fits a GP RPM limit or a launch limit.

Both cuts 0, power missing:

| Pattern | Meaning | Disproved by |
| --- | --- | --- |
| `Ignition Angle` below `Ignition Table1`, one trim channel negative | That trim. Names in [ignition.md](ignition.md) section 14 | All trims 0: then table 2, idle ignition or a clamp |
| `Knock I-Trim Cyl n` negative (n is a table allocation, not a cylinder) | Knock retard, invisible in `Ignition Angle` | Trims 0 |
| `TPS (Main)` flat below 100 with `APS (Main)` at 100 | Target table, torque trim or throttle fault | Target 100 and TPS 100 |
| MAP below target, throttle open | Section 10 | `Boost Target Error` near 0 |
| `Trig1 Err Counter` steps, `Engine Speed` drops to 0 or spikes | Trigger loss, not a limiter | Counter still at the event |
| Everything as commanded | Mechanical, ignition energy, or a wrong table: [log-diagnosis-2.md](log-diagnosis-2.md) section 11 | - |

- Do not use samples with a cut for lambda or VE work: a cut cylinder sends free oxygen to the sensor. An ignition
  cut therefore reads lean although no fuel is missing: change no fuel for it.
- A flat spot with both cuts at 0 and a limit status of `Activation Delay`: that limit is about to act, it has not
  cut yet ([log-channels-2.md](log-channels-2.md) section 2).

## 6. Lean or rich under load

Channels: `Lambda 1` (each sensor, not only `Lambda Avg`), `Lambda 1 Status`, `AFR/Lambda Target`, `Fuel Table 1`,
`Injection Effective PW`, `Injection Deadtime`, `Injector Duty Cycle`, `Fuel Pressure`, `MGP`, `MAP`,
`Batt Voltage`, `CL Lambda  Fuel  Corr.`, `CL Lambda LT corr.`, all percent trims, `% Fuel Cut`, `% Ignition Cut`.

Accept a sample only if: controller status `Operating`, both cuts 0, `Accel Fuel` 0, TPS steady, closed loop state
known, and the lambda trace shifted back by the transport delay.

| Pattern of the error (measured / target, closed loop included) | Cause | Setting | Wrong if |
| --- | --- | --- | --- |
| Same percentage everywhere | Lambda reading, or injector flow, capacity, stoich, `Master Fuel` | Checks and arithmetic: [lambda-2.md](lambda-2.md) section 8 | It changes with RPM or pressure |
| Grows as the pulse shortens or voltage falls | Dead time or short pulse adder | [fuel-2.md](fuel-2.md) sections 4 and 5 | Same error at 12 and 14 V (not dead time) and at any pulse length (not the adder) |
| Grows with RPM and duty, `Fuel Pressure` - `MGP` falls | Pump, filter, supply | [log-diagnosis-2.md](log-diagnosis-2.md) section 8 | Differential constant |
| Follows `MGP`, pressure difference as entered | `Fuel System Type` or `Base Fuel Pressure` wrong | [fuel.md](fuel.md) section 4 | Error equal at equal airflow and other boost |
| A few cells | `Fuel Table 1` | [fuel.md](fuel.md) section 1, correction rule | Second pass gives another direction |
| Error follows IAT or time after a stop | `Charge Temperature`, `IAT Fuel Corr.` | [fuel.md](fuel.md) section 5 | Error the same at both temperatures |
| One bank only | Sensor, injector, air leak, bank assignment | [lambda.md](lambda.md) section 7 | Error follows the sensor when the two are swapped: then it is the sensor alone |
| Step at the staging line | Ratio, secondary flow or dead time | [fuel-extra.md](fuel-extra.md) section 4 | `Sec Injection Lockout` unchanged at the step |
| `Injection Effective PW` flat while MAP falls, mixture rich | Minimum pulse clamp | [fuel-2.md](fuel-2.md) section 7 | Pulse still moves |

- Correct a cell with measured / target x (1 + S/100) / (1 + S0/100): S all percent trims in the sample, S0 those
  that stay active afterwards ([fuel.md](fuel.md) section 1).
- `Lambda Avg` averages all sensors in range. One drifting sensor bends it without a trace.
- A misfire reads lean on a rich mixture. If "lean" comes with RPM dips, more fuel is not the first answer:
  [log-diagnosis-2.md](log-diagnosis-2.md) section 4.
- Changing the target changes fuel only in the modelled modes or with `Open Loop Lambda Correction` `ON`
  ([lambda.md](lambda.md) section 6).

## 7. Lean or rich in transients

Channels: `TPS (Main)`, `TPS Delta`, `MAP`, `MAP Delta`, `Accel Fuel`, `Injection Effective PW`, `Lambda 1`,
`% Fuel Cut`, `E-Throttle 1 Target`, `ECT`. Rate 50 Hz or more. First separate the steady error: hold the same
cells steady. If the steady cells are off, fix those and stop here.

| Pattern after a throttle opening | Meaning | Setting |
| --- | --- | --- |
| Lean spike at once, `Accel Fuel` 0 | Rate below `Accel DeadBand`, mode `OFF`, or a slow signal | `Accel DeadBand`, `Accel Mode` |
| Lean spike at once, `Accel Fuel` present | Too little, or one event late | `Accel Sens. Table`, `Asynchronous Injection` |
| Right at first, lean later | Enrichment decays too fast | `Accel Decay` |
| Rich tail | Decays too slowly | `Accel Decay` |
| Only cold | Cold factor | `Accel Cold Correction Table` |
| Boosted: lean while MAP climbs, throttle already steady | Not acceleration fuel: load signal lag or cells at that MAP | MAP `Filter`, `Fuel Table 1` |
| `Accel Fuel` above 0 at steady throttle | Noise above the dead band | `Accel DeadBand` |
| Lean or a jerk right after `% Fuel Cut` returns to 0 | Wall film rebuilt after overrun | `Wall Wetting Compensation` |
| Rich on lift-off | Wall film, no reduction exists for falling fuel | [fuel-start-transient.md](fuel-start-transient.md) section 8 |

- Settings in [fuel-start-transient.md](fuel-start-transient.md) sections 7 and 8. Wrong if: the same step with
  doubled or zero `Accel Sens.` leaves the spike unchanged; then it is airflow, sensor delay or ignition.
- A lambda dip without `Accel Fuel` can be asynchronous fuel, which has no runtime of its own.

## 8. Closed loop lambda fights or is pinned

Channels: `CL Lambda Status 1`, `CL Lambda  Fuel  Corr.`, `CL Lambda LT corr.`, `CL Lambda Target Error 1`,
`Lambda 1`, `AFR/Lambda Target`, `Lambda 1 Status`, both cuts.

| Pattern | Meaning | Setting | Wrong if |
| --- | --- | --- | --- |
| Trim flat 0 | Off or locked out. The status names the lockout | [lambda.md](lambda.md) section 8 | Status is `Increase Fuel` or `Decrease Fuel` |
| Constant at the limit, `Max Clamp` or `Min Clamp` | Base error larger than allowed. The trim **understates** the error | Fuel table; not the limit | Lambda reaches target at the clamp |
| `Min Clamp`, pulse flat at a minimum | The ECU cannot shorten the pulse | `Min Effective Pulse Width` | Pulse still falls |
| Bank 1 at the upper, bank 2 at the lower limit | Banks swapped | `Injector X` bank, `Bank 1-4 Source` | Swapping changes nothing |
| Regular swing, constant period at one RPM | Update rate faster than the exhaust delay, or gain | `Update Rate Table`, gain table | Swing stays with closed loop off |
| Swing only in the stoich modes | Dither, by design | `Gain Control` | - |
| Trim climbs positive with RPM dips | Misfire read as lean | Ignition first | The added fuel stops the dips: it was lean |
| Trim jumps after a cut | Oxygen of cut cylinders still at the sensor | `Reactivation Delay` | No cut before the jump |
| Error returns after a table change | Long term cells kept | clear `CLL Long Term Trim Table` | `CL Lambda LT corr.` is 0 |

Sign check: a rich engine has a positive `CL Lambda Target Error 1` and a negative trim. If both have the same sign
for longer than the exhaust delay, the trim is still catching up or the wrong bank is being corrected.

## 9. Knock activity and retard

Channels: `Knock System Status`, `Knock Threshold`, `Knock Level  Global` or `Knock Level Normalised`,
`Knock Level Detected`, `Knock Count Global`, `Knock Table 1 Counter` and up, `Knock I-Trim Cyl n`,
`Knock Load Status`, `Ignition Angle`, `Engine Speed`, `MAP`, `IAT`, `Lambda 1`. The number n is an **allocation**,
not always a cylinder.

| Pattern | Meaning | Setting | Wrong if |
| --- | --- | --- | --- |
| Status not `Active` | No detection: zero counts prove nothing | lockouts, [knock.md](knock.md) section 7 | - |
| Counter steps, `Knock I-Trim` 0 | Counted, no retard allowed | `Ignition Retard Limit` 0, or fuel-only mode | Trim moves between logged rows |
| Trim constant at its limit, counter climbs | Reaction used up, knock goes on or the threshold is wrong | timing, fuel, then limit | 2 deg less base timing changes nothing: threshold or noise |
| Counts at one RPM, all allocations, any load | Mechanical noise | threshold in that cell, `Window Start`, filter | They vanish with less timing |
| Counts at high load, fall with less timing | Knock | ignition table | Unchanged at -2 to -3 deg |
| Slow rise in a normalised mode | Filter runaway | `RPM Delta Level`, threshold | Single-sample spikes |
| No counts in fast pulls, `Changing RPM` throughout | Raised threshold in the whole pull | `RPM Delta Threshold Gain` | `Stable` in the pull |
| Retard with no counts now | Left in the cell from before, or stored | `Clear Trim Tables` | Trim 0 at key-on |
| Level near 0 at any RPM | Dead sensor or gain 0; no fault code exists for it | wiring, `Gain Channel` | Level rises with RPM |

Compare two logs only with knock trims added to the angle. Mechanisms: [knock.md](knock.md) sections 4, 8, 10 and
12.

## 10. Boost over or under target, oscillation

Channels: `Boost Status`, `Boost Target`, `Boost Target Error`, `MAP`, `WGate DC`, `Boost Base DC`,
`Boost - Proportional`, `Boost - Integral`, `Boost - Derivative`, `ECT WGate Trim` and the other trims,
`TPS (Main)`, `Pre-Throttle Pressure` where it exists, `Gear`, `Torque Management Boost Trim`, both cuts.

First: `Boost Target` 0 means open loop or target tables off, not a fault. In dome mode the target is dome pressure, not MAP.

| Pattern | Meaning | Setting | Wrong if |
| --- | --- | --- | --- |
| Under target by more than `Stage 2 ON`, `WGate DC` constant at `Stage 1 Duty` (typical 90%) | Stage 1: a fixed pre-spool duty, not a clamp. It says nothing about control authority | Find what keeps pressure down: a cut (`MAP Limit`), a leak, too little load | `Boost Status` is stage 2 or 3 |
| Under target in stage 2 or 3, `WGate DC` at `Max DC Clamp` | No authority left: spring, leak, turbo, exhaust, plumbing | hardware, clamp | A higher clamp raises boost: only the clamp was short |
| Under target, stage 2, constant error | Integral never starts | base duty, `Stage 3 ON` | Status is stage 3 |
| Under target, `Integral Clamp Active` | Base table too low | duty table, not the I gain | Integral below its clamp |
| Stage 1 for the whole pull | Pressure never came near the target | leak, `Stage 2 ON` | MAP within `Stage 2 ON` |
| Under target, `WGate DC` below table | Trims: IAT, ECT, gear, torque | the trim that is not 0 | All trims 0 |
| Over target, `WGate DC` at minimum | Boost creep or hose layout | hardware, [boost.md](boost.md) section 11 | Duty above minimum |
| Overshoot at the change from stage 1 | Pre-spool held too long or base high | `Stage 2 ON`, base | Peak comes after stage 3 |
| Overshoot after stage 3 | Integral built up on the way | `Stage 3 ON`, I gain | Integral small at the peak |
| Swing, `Boost - Proportional` in phase with the error | Loop gain | P, then I | Swing remains at fixed duty |
| Swing at fixed duty | Not the loop: surge, wastegate, solenoid frequency | hardware | Stops with P and I at 0 |
| MAP falls with a cut, or stands at the cut far under target | `MAP Limit`, not boost control. After raising it, go up in steps: nothing above the old cut is proven | section 5, [protection.md](protection.md) section 4 | Cuts 0 |

Stage 1 and a clamp can show the same number, 90% in the vendor's guide. Without `Boost Status` in the log ask for
it, or for `Stage 1 Duty`, `Stage 2 ON` and `Max DC Clamp`. Stage 1 lasts from activation until the pressure first
comes within `Stage 2 ON` of the target, and does not return when boost only falls ([boost.md](boost.md) section
6).

A target typed as gauge gives a permanent negative error at any boost ([boost.md](boost.md) section 19). MAP pinned
at its highest value hides the true overshoot: treat target tracking at that value as unknown.
