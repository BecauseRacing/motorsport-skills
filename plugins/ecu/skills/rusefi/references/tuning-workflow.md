# rusEFI: tuning workflow, start to finish

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Rules for every iteration
  - Keep a job file
  - Proposal format
- 2. The stages
  - 0. Intake
  - 1. Configuration
  - 2. Bench
  - 3. Cranking without fuel
  - 4. First start
  - 5. Warm idle
  - 6. Steady-state VE
  - 7. Light-load spark
  - 8. Transients
  - 9. Protection
  - 10. High load
  - 11. Cold and hot
  - 12. Features
  - 13. Hand-over
- 3. Who does what
- 4. Stop and tell the human

How to run a whole tuning job with a human at the car. The agent reads files,
explains, calculates and proposes. The human connects, checks, applies, drives
and decides. Work through the stages in order; enter at the engine's current
stage, but check the exit criteria of every earlier stage first.

The order matters because each stage relies on the one before. A VE table tuned
with a wrong injector dead time or trigger offset has to be tuned again.

## 1. Rules for every iteration

1. **One question per log.** Agree what the log must show before recording it.
2. **One subject per change set.** Fuel or spark or idle, never together. If two
   things change, the next log cannot say which one worked.
3. **Judge the data before the engine.** Sync errors, a dead sensor or a voltage
   dip can look like a fuelling fault. Run `rusefi_log.py info` and `events` first.
4. **Fix the cause, not the cell.** Exhaust the mechanical and electrical causes
   before bending a table around them: leaks, fuel pressure, plugs, grounds.
5. **Small steps.** Suggested limits per pass, all [assumed], for the human to
   tighten or relax: VE 10 % (15 % at idle and cruise on a fresh map), spark +1
   to 2 deg below peak-torque load and +1 deg at high load, boost 10 to 20 kPa,
   PID gains 20 to 30 %.
6. **The way back is ready.** Never overwrite a file. Number tunes
   (`car_012_ve-cruise.msq`) and name the one to go back to in every proposal.
7. **Match log and tune.** A log means little without the tune that was running.
   Ask for both each time, and compare signatures.
8. **Stop rules beat progress.** See section 4.

### Keep a job file

Keep `tuning-journal.md` next to the user's tunes, so that another session can
continue. Update it every iteration. Keep names, plates and VINs out of it.

```
# <project>
Signature / board:
Engine facts: (with who said so: measured, data sheet, or guessed)
Hard limits agreed with the owner: rpm, boost, EGT, lambda at load, fuel
Verified on the engine: timing light yes/no + date, fuel pressure, wideband, MAP vs baro
Current stage:
| # | Tune file | Change | Why | Log | Result | Next |
```

### Proposal format

Write a changes file, run `rusefi_tune.py apply` to make a **new** .msq, and show
the printed diff. Around it, state:

- **Finding**: what the data shows, with channel, time range and sample count.
- **Change**: the diff.
- **Why it works on this ECU**: one or two sentences of mechanism with the citation.
- **Confidence and what would prove it wrong.**
- **Check before applying**, for the human.
- **Next log**: what to do, which channels, when to abort.
- **Go back to**: file name.

The human opens the new file in TunerStudio, uses its difference report to check
it against the running tune, loads it with the engine stopped, and burns.
[control-logic.md](control-logic.md) explains why the engine must be stopped:
which settings need a restart, and when a burn reaches flash.

## 2. The stages

| Stage | Purpose | Main references |
| --- | --- | --- |
| 0 Intake | Facts, files, limits | [base-map.md](base-map.md), [firmware-versions.md](firmware-versions.md) |
| 1 Configuration | A tune that describes this engine and loom | [base-map.md](base-map.md), [hardware.md](hardware.md), [tables.md](tables.md) |
| 2 Bench | Every input and output proven, engine not turning | [hardware.md](hardware.md), [airpath.md](airpath.md) |
| 3 Cranking, no fuel | Clean sync, right timing | [trigger.md](trigger.md), [ignition.md](ignition.md) |
| 4 First start | Runs, oil pressure, timing confirmed | [fuel.md](fuel.md), [protection.md](protection.md) |
| 5 Warm idle | Stable enough to tune | [idle.md](idle.md), [fuel.md](fuel.md) |
| 6 Steady-state VE | Measured lambda meets target, light load | [fuel.md](fuel.md) |
| 7 Light-load spark | Best torque where knock is unlikely | [ignition.md](ignition.md) |
| 8 Transients | Clean tip-in and lift-off | [fuel.md](fuel.md) |
| 9 Protection | Cuts set and tested **before** load | [protection.md](protection.md) |
| 10 High load | VE, then spark, then boost, in steps | [fuel.md](fuel.md), [ignition.md](ignition.md), [airpath.md](airpath.md) |
| 11 Cold and hot | Cold start, warm-up, heat soak | [fuel.md](fuel.md), [idle.md](idle.md) |
| 12 Features | Closed loop, VVT, launch, CAN, Lua | [protection.md](protection.md), [can.md](can.md), [lua.md](lua.md) |
| 13 Hand-over | Final review, baseline logs | [log-diagnosis.md](log-diagnosis.md) |

VVT changes airflow, so if the engine has it, settle the cam targets before the
final VE pass: either fix the cams at rest for stages 5 to 8, or tune VVT at
stage 6 and repeat VE.

### 0. Intake
- Get the signature and the matching .ini, the tune, wiring information, and the
  engine facts from the questionnaire in [base-map.md](base-map.md).
- Agree hard limits with the owner, and who does what at the car.
- Exit: the signature is known; unknown facts are listed as unknown, not filled in.

### 1. Configuration
- `rusefi_tune.py check` on the current tune. Fix errors first, then warnings.
- For a new engine, build the base with `rusefi_basemap.py` and review each table
  with the human against what they know of the engine.
- Exit: `check` has no unexplained errors; the human has confirmed pins against
  the loom, coil type, and injector data.

### 2. Bench
- Fuel pump, injectors and coils **unplugged** until output polarity is confirmed.
  A wrong coil polarity setting charges the coil all the time and destroys it.
- Sensors at rest: MAP equals baro with the engine off, CLT equals IAT equals
  ambient on a cold engine, TPS and pedal sweep 0 to 100 % smoothly, battery
  voltage matches a multimeter, wideband in air reads lean or invalid.
- Output test for each injector and coil: the right cylinder clicks or sparks.
- Fuel pressure measured with a gauge; no leaks. ETB calibrated, no fault code.
- Log: key-on, 60 s, sweep the pedal. Exit: every channel believable.

### 3. Cranking without fuel
- Injectors disabled or unplugged, plugs out if possible, battery charger on.
- RPM steady, no sync errors over 10 s of cranking, cam sync if fitted.
- Fixed timing and timing light on cylinder 1: the mark agrees with the commanded
  angle. Check again at stage 4 at higher RPM: an error that grows with RPM is
  delay or wrong dwell/edge, not offset.
- Exit: the human has **seen** the timing with a light. Do not start without it.

### 4. First start
- Extinguisher present, one person watching oil pressure and leaks, a hand on the
  kill switch. Set a low rev limit for this stage, for example 3500 rpm.
- Log from before cranking. Use the no-start table in
  [log-diagnosis.md](log-diagnosis.md) instead of guessing with more fuel.
- Running: oil pressure within 5 s, then timing light again in fixed timing mode,
  then restore dynamic timing.
- Exit: runs by itself, timing confirmed, no leaks, no sync errors.

### 5. Warm idle
- Warm up fully while watching CLT and fans. Use open-loop idle at first: a
  closed loop on top of wrong fuel hunts.
- Set air for target RPM, then lambda, then timing; repeat once. Closed loop last.
- Exit: idle RPM and lambda steady for 60 s, warm.

### 6. Steady-state VE
- STFT and LTFT off, engine warm, no AE, no cuts. [fuel.md](fuel.md) section 14
  gives the correction and which samples do not count.
- Hold cells for 3 to 5 s on a dyno or an empty private road, low load first.
- `rusefi_log.py ve` proposes; smooth the result with the human. A cell needing
  more than 20 % points to bad data or wrong injector data, not to VE.
- Exit: error under 3 to 5 % in the cells used at light load, and a smooth
  surface. Repeat after any change to injector data, VVT or dead time.

### 7. Light-load spark
- Needs a dyno, or careful steady-state torque comparison. From logs alone an
  agent cannot find best timing; say so.
- Exit: smooth table, idle region flat, no step where idle timing takes over.

### 8. Transients
- VE first, always. Then tip-ins at constant RPM: slow, medium, fast.
- Lean spike at once: too little enrichment, or too late. Rich tail: the
  enrichment decays too slowly. Tune one enrichment model, not two at once.

### 9. Protection
- Do the whole table "Protection set before the first hard pull" in
  [protection.md](protection.md). With default tables, several protections look
  enabled but do nothing, or cut at once.
- Exit: each cut has been **seen** working in a log. No test, no load.

### 10. High load
- Needs: known fuel, wideband, knock detection that has been proven to hear
  knock, stages 1 to 9 done. Without knock detection stop at moderate load.
- Short pulls, few at a time: third or fourth gear, raise RPM and load in steps.
  Check the log after every pull, before the next one.
- Order: lambda on target, then boost level, then spark. Start from conservative
  spark. When boost goes up, spark in the new cells starts retarded again.
- Back off spark at once on knock, and find out why before trying again.
- Exit: plugs inspected, lambda within 2 to 3 % of target at load, duty with
  margin, no knock in repeated hot pulls.

### 11. Cold and hot
- One real cold start per day is the limit, so plan the log carefully. Change
  cranking fuel, after-start and warm-up separately: each owns a time window.
- Hot restart after 20 minutes of heat soak is its own test.

### 12. Features
- Enable one at a time. STFT with narrow limits first, and only once VE is right:
  trims then show drift instead of hiding errors.

### 13. Hand-over
- `check` once more, full `diff` against the first tune, reviewed by the human.
- Save tune, .ini, firmware file and baseline logs (cold start, idle, cruise,
  pull) together. Set up permanent logging, see [logging.md](logging.md).

## 3. Who does what

| The agent can | Only the human can |
| --- | --- |
| Read and compare tunes, lint them, find contradictions | Confirm what is wired and bolted on |
| Compute injector, airflow and VE numbers | Measure fuel pressure, compression, timing with a light |
| Explain what the ECU did at a given moment in a log | Hear, smell, feel and see the engine |
| Propose a change and the test that would disprove it | Decide that it is safe, apply it, and drive |

## 4. Stop and tell the human

Tell the user to stop running the engine, and do not propose tuning around it, when:

- Oil pressure is missing or falling, or coolant temperature climbs unexpectedly.
- Timing has not been confirmed with a light, or no longer agrees.
- RPM or sync errors appear under load: the spark may be at a random angle.
- Lambda goes lean of target under load by more than about 5 %, or the wideband
  drops out under load.
- Knock is seen or heard, or there is no way to detect it and load is next.
- Injector duty is over about 85 to 90 %, or fuel pressure falls with load.
- MAP is at the sensor maximum: real boost is then unknown.
- The throttle does not follow the pedal.
- The log and the tune do not belong together, or the result cannot be explained.
  An unexplained improvement counts too.
