# Engine tuning: method

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Rules for every change
- 2. The stages
- 3. Step sizes
- 4. Proposals, journal and reviews
- 5. Stop and tell the human
- 6. Who does what

How to run a tuning job on any engine and any ECU. Everything here is working
practice chosen for safety, not measured fact. If the skill for the ECU has its own
workflow, follow that one and use this file to check that nothing is missing.

## 1. Rules for every change

1. **One question per log or pull.** Agree what it must show before recording it.
2. **One subject per change.** Fuel, spark or boost, never together. The exception is
   a change that forces another: boost up means spark down in the new cells first.
3. **Judge the data before the engine.** A dead sensor, a sync error or a voltage dip
   can look like a fuelling fault. See [log-analysis.md](log-analysis.md).
4. **Fix the cause, not the cell.** Rule out leaks, fuel pressure, plugs, grounds and
   calibration before bending a table. One odd cell in a smooth table is usually a
   symptom.
5. **Approach a limit from the safe side.** Start rich of the expected target, retarded
   and at low boost, then move towards best torque in small steps. "Safe" has limits
   too: very rich misfires and washes bores, very late spark overheats the exhaust.
   On a diesel the safe side is less fuel, not more.
6. **Change only what was measured.** Blend into the neighbours by a smaller amount and
   say which cells are extrapolated. Keep them conservative.
7. **Repeat before you believe.** Compare pulls at the same starting temperatures. A gain
   smaller than the spread between two identical pulls is not a gain.
8. **The way back is ready.** Never overwrite a tune. Number them, and name the one to
   return to in every proposal.

## 2. The stages

Work in order. If the engine is further along, check the exit of each earlier stage
first. Later stages are wrong if an earlier one was: a VE table tuned with bad
injector data has to be tuned again.

| # | Stage | Do | Exit | Read |
| --- | --- | --- | --- | --- |
| 0 | Intake | Profile the engine, agree hard limits with the owner, collect tune, logs and ECU version | Unknown facts are listed as unknown | [engine-profile.md](engine-profile.md) |
| 1 | Mechanical | Compression or leak-down, plugs, fuel pressure with a gauge, leaks, oil, coolant | No known fault left to "tune around" | [engine-types.md](engine-types.md) |
| 2 | Configuration | Injector data, sensors, trigger, firing order, coil dwell, load model, axes that reach the planned load | Numbers come from data sheets or measurement | [fuelling.md](fuelling.md), [ignition.md](ignition.md) |
| 3 | Bench and cranking | Sensors believable at rest, outputs on the right cylinder, clean sync, **timing confirmed with a light** | A person saw the timing mark agree | ECU skill |
| 4 | First start and idle | Oil pressure, timing again at higher rpm, warm idle with closed loops off | Steady when warm | [driveability.md](driveability.md) |
| 5 | Light-load fuel | Steady cells, low load first, trims off or divided out | Error small and the surface smooth | [fuelling.md](fuelling.md) |
| 6 | Cams, if variable | Find cam positions for torque, then repeat stage 5 | Cam targets fixed | [naturally-aspirated.md](naturally-aspirated.md) |
| 7 | Light-load spark | Find best torque where knock is unlikely | Torque measured, not guessed | [ignition.md](ignition.md) |
| 8 | Protection | Set each cut and alarm, then **see it work** in a log at a harmless threshold | Every item on the pre-load list done | [limits.md](limits.md) |
| 9 | High load | Short pulls, low boost first. At each boost step: lambda on target, then spark, then the next step. Read the log after every pull | Repeated hot pulls without knock, fuel supply with margin | The file for the engine type |
| 10 | Transients | Tip-in, lift-off, gear changes. Fuel table first | Clean response warm | [driveability.md](driveability.md) |
| 11 | Cold, hot, altitude | One real cold start per day. Change cranking, after-start and warm-up separately. Then the temperature, baro and fuel temperature corrections, one condition at a time | Starts in every condition it will be used in; hot pulls show the hot corrections work | [driveability.md](driveability.md), [corrections.md](corrections.md) |
| 12 | Features | Closed-loop fuel and boost, launch, flex, nitrous. One at a time | Each has a tested failure behaviour | [forced-induction.md](forced-induction.md), [power-adders.md](power-adders.md) |
| 13 | Hand-over | Full review and diff against the first tune, baseline logs, written limits (fuel, octane, boost) | Owner knows what voids the tune | [log-analysis.md](log-analysis.md) |

A diesel has no stage 7 or lambda target. Use the order of work in [diesel.md](diesel.md).

**High load, in detail (stage 9).** For each boost or throttle step:

1. Predict it first: airflow, injector duty and MAP at this step
   (`scripts/engine_calc.py`). If the prediction runs out of injector, pump or sensor
   range, stop here.
2. Fill the cells the engine will reach, conservatively, before the pull. A pull must
   never run in cells nobody has looked at.
3. Pull, lift at any warning, read the log.
4. Compare with the prediction. Explain a difference before the next pull.
5. Correct lambda. Then add spark in small steps until torque stops rising or the first
   sign of knock. Keep a margin for hot days and poor fuel.
6. Only then the next step.

## 3. Step sizes

Starting points for the human to tighten or relax. All [assumed]: they are chosen so
that one wrong step is survivable.

| Subject | Largest step per pass | Ask why if |
| --- | --- | --- |
| VE or base fuel, light load | 10 %, or 15 % on a new map | A cell needs over 20 % |
| VE or base fuel, full load | 5 % towards lean. Towards rich, whatever the reading needs | Neighbours disagree in direction |
| Spark, light load | 2 deg | Torque does not react |
| Spark, high load | 1 deg | Best torque is far from what the engine family normally needs |
| Boost | 10 to 20 kPa | Airflow does not rise with pressure |
| Diesel quantity, full load | 5 % | Smoke rises or lambda falls under the limit |
| Control gains | 20 to 30 % | It oscillates in open loop too |

## 4. Proposals, journal and reviews

**Proposal.** State, in this order:

- **Finding**: what the data shows, with signal, time or rpm range and number of samples.
- **Mechanism**: why this engine does that.
- **Change**: the diff, with old and new values and which cells are extrapolated.
- **Confidence**, the tag of each fact used, and what would prove it wrong.
- **Check before applying**, for the human.
- **Next log**: what to do, which signals, when to abort.
- **Go back to**: the tune to return to.

Example:

```
Finding: lambda 0.87 to 0.89 against a target of 0.82, 4800 to 6200 rpm, 180 kPa abs, 3 pulls,
  94 samples. Fuel pressure difference constant, duty 71 %. Knock signal at background.
Mechanism: base fuel too low. Supply is not the cause: pressure holds, duty has margin.
Change: VE, rows 170 and 190 kPa, 4800 to 6200 rpm: 92 -> 99 (measured / target = 1.07).
  Rows above 190 kPa +7 % too, extrapolated, not yet reached.
Confidence: good for the measured rows. Disproved if the trim needed is not the same next time.
Check: wideband calibrated, no exhaust leak.
Next log: same pull, same start temperatures. Lift if lambda is over 0.85 above 170 kPa.
Go back to: tune 014, and stay under 150 kPa with it, because it is lean above that.
```

**Journal.** Keep `tuning-journal.md` next to the user's tunes so that another session can
continue. No names, plates or VINs.

```
# <project>
ECU and firmware:
Engine profile: (each fact with who said so: measured, data sheet or guessed)
Hard limits agreed: rpm, boost, EGT, lambda at load, fuel and octane
Verified: timing light (date), fuel pressure, wideband, MAP against baro, knock detection
Stage:
| # | Tune | Change | Why | Log | Result | Next |
```

**Review of a tune.** In this order, because an early error makes later findings meaningless:

1. Does the configuration describe this engine (profile, units, sensors, injector data)?
2. Protection: what stops the engine from destroying itself ([limits.md](limits.md))?
3. High load: spark, lambda and boost in the cells that the engine reaches and one step
   beyond. Do the axes cover the highest load? What happens past the last cell?
4. Plausibility: smooth surfaces, load and rpm trends that make physical sense.
5. Light load, idle, transients, temperature corrections.
6. Report by danger: can destroy the engine, wrong, could be better, needs measurement.

## 5. Stop and tell the human

Tell the user to stop running the engine, and do not propose tuning around it, when:

- Oil pressure is missing or falling, or a temperature climbs unexpectedly.
- Base timing has not been confirmed with a light, or no longer agrees.
- Speed or sync errors appear under load: spark may be at a random angle.
- Lambda goes leaner than target under load and the cause is unknown, or the wideband
  drops out under load (spark ignition).
- Knock or pre-ignition is seen or heard, or load is next and nothing can detect it.
- Injectors are near their maximum duty, or fuel pressure falls under load.
- MAP sits at the top of the sensor range: real boost is then unknown.
- EGT is over the limit for this engine, or still climbing at the end of a pull.
- Power falls suddenly, the exhaust note changes, or there is new smoke. Inspect before
  the next start: compression, plugs, oil.
- A diesel revs without fuel being commanded. Shut off its air, see [diesel.md](diesel.md).
- The log and the tune do not belong together, or the result cannot be explained. An
  unexplained improvement counts too.

Thresholds for these are in [limits.md](limits.md).

## 6. Who does what

| The agent can | Only the human can |
| --- | --- |
| Read and compare tunes and logs, find contradictions | Confirm what is fitted and wired |
| Calculate airflow, injectors, pressure ratios, corrections | Measure pressure, compression, torque, and timing with a light |
| Explain the mechanism and what limits the engine | Hear, smell, feel and see the engine |
| Propose a change and the test that would disprove it | Decide that it is safe, apply it, and drive |
