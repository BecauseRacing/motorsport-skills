# MaxxECU: tuning workflow, start to finish

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Rules for every iteration
- 2. The stages
- 3. Stage by stage
- 4. Red flags in a tune
- 5. Red flags in a log

How to run a whole job with a human at the car. The agent reads files, explains, calculates and
proposes. The human connects MTune, checks, applies, drives and decides. Work through the stages in
order; enter at the engine's current stage, but check the exit criteria of every earlier stage.

Each stage relies on the one before. A VE table tuned on a wrong dead time, stoich or first tooth
angle is tuned twice. What the ECU does in which order, and what needs a restart: [control-logic.md](control-logic.md).

## 1. Rules for every iteration

1. **One question per log.** Agree what the log must show before it is recorded, and which channels.
   The default GEN2 ECU log list has no cut reasons, VE or knock ([log-channels.md](log-channels.md)).
2. **One subject per change set.** Fuel or spark or idle or boost. Two subjects in one change and the
   next log cannot say which worked.
3. **Judge the data before the engine.** `maxxecu_log.py info`, then `channels` and `events`: sync
   loss, status lambda (0.001 warm-up, 0.002 error), units in doubt, voltage dips and cut reasons look
   like fuelling faults.
4. **Match log and tune.** `maxxecu_log.py match LOG --tune TUNE`. A zip log from ECU logging holds the
   tune read after the download, not necessarily the one that ran [help: mtune-file_formats].
5. **Fix the cause, not the cell.** Leaks, fuel pressure, plugs, grounds and sensor scaling before tables.
6. **Small steps** [assumed], for the human to tighten or relax: VE 10% per pass (15% at idle and
   cruise on a fresh map), spark +1 to 2 deg below peak-torque load and +1 deg at high load, boost
   target 10 to 20 kPa, PID gains 20 to 30%. MTune autotune has an internal 30% correction limit (per pass or in total: unstated)
   [help: mtune-autotune_local].
7. **The way back is ready.** MTune writes every edit to the ECU at once and the ECU keeps it through
   power loss; there is no "burn" ([control-logic.md](control-logic.md) section 12). So the ECU is always
   newer than any file, and the file saved before the change is the only undo across sessions. Number the files (`car_012_ve-cruise.MaxxECU-save`) and name the one to go
   back to in every proposal.
8. **Red flags beat progress** (sections 4 and 5).

### Job file

Keep `tuning-journal.md` next to the user's tunes so another session can continue. Update it every
iteration. Keep owner names, plates, VINs and ECU serials out of it.

```
# <project>
ECU: model / GEN / hardware rev (EcuHWType, ECUHWVersion) | firmware | MTune version
Locks: page lock y/n, RPM lock (tune) rpm, ECU RPM lock rpm, HWID lock y/n, who holds passwords
Base map used:
Engine facts (who said so: measured, data sheet, guessed): bore, cylinders, firing order, injectors
  (flow at 3 bar, dead time source), fuel and stoich, coils, trigger and cam, MAP sensor range, wideband
Hard limits agreed with the owner: rpm, boost kPa abs, EGT, lambda at load, oil pressure min
Verified on the engine: timing light (date, lock angle, rpm), fuel pressure, MAP = BARO key-on,
  wideband in free air, knock heard in a log (date)
Current stage:
| # | Tune file | Change | Why | Log | Result | Next |
```

### Proposal format

Two ways to apply a change. Small edits (a few cells, one setting): the human types them in MTune
while connected; they take effect at once. Larger edits: write a changes file, run
`maxxecu_tune.py apply TUNE CHANGES -o NEW`, show the printed diff. Then the human, engine stopped:
connects and answers the prompt with **Read**, saves the ECU tune as the go-back file; presses Compare
and picks NEW (base = ECU) [help: mtune-compare_tune_files]; if the differences are only the intended
ones, opens NEW while online and writes it to the ECU
[help: information-mtune_upgrade_test_version_to_the_same_release_version]. TUNE must be the ECU tune
as just read, or the write also reverts every online edit since TUNE was saved. Loading a page from a
`--partial` file is not documented for settings the file lacks: compare the page afterwards.
For either, state:

- **Finding**: what the data shows, with channel IDs, time range and sample count.
- **Change**: the diff or the list of cells, with units as MTune shows them.
- **Why it works on this ECU**: one or two sentences of mechanism, with the citation.
- **Confidence, and what would prove it wrong.**
- **Check before applying**: anything that needs an ECU restart ([control-logic.md](control-logic.md)
  section 12), any option number taken from this skill (inferred, confirm in MTune).
- **Next log**: what to do, which channel IDs, when to abort.
- **Go back to**: the file name.

## 2. The stages

| Stage | Purpose | References | Scripts |
| --- | --- | --- | --- |
| 0 Intake | Versions, files, facts, limits | [firmware-versions.md](firmware-versions.md), [base-map.md](base-map.md) | `tune info`, `tune defaults` |
| 1 Configuration | A tune that describes this engine and loom | [engines.md](engines.md), [hardware.md](hardware.md), [pinouts.md](pinouts.md), [tables.md](tables.md) | `tune check`, `tune explain`, `tune presets` |
| 2 Bench | Every input and output proven, engine still | [hardware.md](hardware.md), [ethrottle.md](ethrottle.md), [can.md](can.md) | `log channels`, `can tune` |
| 3 Cranking, no fuel | Clean sync, timing seen | [trigger.md](trigger.md), [ignition.md](ignition.md) | `log events` |
| 4 First start | Runs, oil pressure, timing confirmed again | [fuel.md](fuel.md), [error-codes.md](error-codes.md) | `log events` |
| 5 Warm idle | Stable enough to tune | [idle.md](idle.md) | `log track idle` |
| 6 Steady-state VE | Lambda meets target at light load | [fuel.md](fuel.md), [lambda.md](lambda.md) | `log ve`, `tune apply` |
| 7 Light-load spark | Best torque where knock is unlikely | [ignition.md](ignition.md) | `log stats` |
| 8 Transients | Clean tip-in and lift-off | [fuel.md](fuel.md) | `log tipin` |
| 9 Protection | Cuts set and seen working before load | [protection.md](protection.md) | `log events` |
| 10 Knock detection | Knock heard and told apart from noise | [knock.md](knock.md) | `log stats` |
| 11 High load | VE, boost, then spark, in steps | [fuel.md](fuel.md), [airpath.md](airpath.md), [ignition.md](ignition.md) | `log track boost`, `log ve` |
| 12 Cold and hot | Cold start, warm-up, heat soak | [fuel.md](fuel.md), [idle.md](idle.md) | `log tipin`, `log show` |
| 13 Features | Closed loop, adaptation, VVT, motorsport, CAN, scripts | [lambda.md](lambda.md), [vvt.md](vvt.md), [motorsport.md](motorsport.md), [scripting.md](scripting.md) | `log track`, `can conflicts` |
| 14 Hand-over | Final review, baselines, locks | [logging.md](logging.md), [log-diagnosis.md](log-diagnosis.md) | `tune check`, `tune diff` |

`tune` is `scripts/maxxecu_tune.py`, `log` is `scripts/maxxecu_log.py`, `can` is
`scripts/maxxecu_can.py`. Pass `--mtune DIR` (the user's MTune program folder) when available.

VVT changes airflow. Fix the cams (control off or a flat target) for stages 5 to 8, or tune VVT at
stage 6 and repeat VE. With an e-throttle, idle and pedal mapping depend on the throttle calibration
of stage 2.

## 3. Stage by stage

### 0. Intake
- Enter: a tune file, or a base map choice, and the MTune version on the laptop.
- Get the tune (or a zip log) and run `maxxecu_tune.py info`: MTune version, firmware, ECU type, partial
  or full, enabled functions. A tune saved by an older MTune than the firmware lacks newer settings
  ([firmware-versions.md](firmware-versions.md)). Only one MTune version can be installed per PC
  [help: settings-configuration-manual_firmware_update].
- Locks: page locks show `[L]`; a tune locked to an HWID gives error 115 on any other ECU; the ECU RPM
  lock is not in any file [help: settings-configuration-ecu_lock].
- Agree hard limits with the owner and who does what at the car.
- Exit: versions known; engine facts listed with their source; unknown facts listed as unknown.

### 1. Configuration
- Enter: stage 0 done.
- `maxxecu_tune.py check TUNE --mtune DIR`; errors first, then warnings. `defaults` shows what still
  sits at MTune defaults: `Revlimit RPM` 5000, `Fuel Injflow` 819, `Trigger Firsttoothangle` 90 are
  defaults, not engine data [mtune: default.MaxxECU-save].
- MTune pages: Configuration > Engine settings (cylinders, displacement, firing order, `Engine Crank
  RPM`); Inputs > Trigger/Home inputs; Inputs > sensors and AIN; Fuel > Fuel general (injectors,
  `Multiply Lambda`, stoich); Ignition > Ignition settings (method, dwell, `Ign Invert`); Outputs >
  Output config. MTune flags known conflicts as "configuration problem detected"
  [help: settings-diagnostics-tune_problems].
- Firing order is stored zero based; stoich is AFR x 10 ([tables.md](tables.md) section 5).
- Exit: `check` has no unexplained errors; MTune shows no configuration problem; the human has
  confirmed pins against the loom, coil type and injector data.

### 2. Bench
- Enter: stage 1 done; fuel pump, injectors and coils unplugged until polarity is confirmed.
- `Ign Invert` must match the coils before any coil is plugged in: inverted on inductive coils damages
  them, and a change needs an ECU power cycle [help: settings-ignition-ignition_settings].
- Key-on, engine off, log 60 s: MAP [20] equals Baro [95] and the day's pressure (code 29 if MAP is at
  or below 40 kPa at power-on [help: information-error_codes-29]); CLT [18] and IAT [17] equal ambient on
  a cold engine; TPS [19] or pedal [206]/[207] sweep 0 to 100%; battery [21] matches a meter; 5V VRef
  [16] near 5.00 V; Error code count [108] 0 [help: advanced-realtime_data]. Wideband in free air reads
  lean or a status value, not a mixture.
- Diagnostics > injection and ignition output test: each injector and coil, in firing order, with the
  right cylinder answering [help: settings-diagnostics_output_test]. "Disable fuel" or "Disable
  ignition" on the trigger page blocks the test [help: settings-inputs-triggers].
- E-throttle: calibrate pedal and body, check main/backup agree, run the motor test
  ([ethrottle.md](ethrottle.md)). CAN: `maxxecu_can.py tune` and `conflicts`.
- Exit: every channel believable; every output answers on the right cylinder; no error codes.

### 3. Cranking without fuel
- Enter: stage 2 done; `Inhibit Fuel` on or injectors unplugged; battery charger on.
- Watch In Sync [38], Lost sync count [39], Last sync error [40] and RPM [61]. Use the trigger
  oscilloscope and logger when sync fails ([trigger.md](trigger.md) fault table).
- Lock ignition angle at a known value, timing light on cylinder 1, correct `Trigger Firsttoothangle`
  until the mark matches; the direction is not stated by the vendor, so test it with a 5 deg step
  ([trigger.md](trigger.md) section 8).
- Exit: Lost sync count [39] not rising and In Sync [38] = 1 over 10 s of cranking [assumed]; the human
  has **seen** the timing with a light. No start without it.

### 4. First start
- Enter: stage 3 done. Low `Revlimit RPM` for this stage (for example 3500) [assumed]; prime, crank
  table and ASE from the base map; one person on oil pressure and leaks, one on the kill switch.
- Log from key-on. If it will not start, read the log before adding fuel: sync, cut reasons, crank fuel
  ([log-diagnosis.md](log-diagnosis.md)).
- Running: oil pressure [804] within seconds; timing light again with the lock at higher RPM. A mark
  that drifts with RPM is `Ign Delay` (default 40), not the tooth angle ([ignition.md](ignition.md)).
  Unlock afterwards.
- Exit: runs on its own; timing confirmed at two speeds; no leaks; no sync loss; `Ign Enable Lock
  Angle` back to 0.

### 5. Warm idle
- Enter: stage 4 done. Warm up while watching CLT [18] and the fans.
- Idle open loop first: the vendor says the open loop table must be tuned first whatever control is
  used later [help: settings-idle_control-settings]. Then lambda at idle, then idle timing, then the
  open loop table again [assumed], then closed loop.
- Log Idle Target RPM [818], Idle RPM error [562], Idle ctrl duty Air [563] and Ign [72].
- Exit: warm, 60 s with Idle RPM error [562] within ±75 rpm (`log track idle` default) and lambda
  within 0.02 of target [assumed]; Idle ctrl duty Air [563] away from its limits.

### 6. Steady-state VE
- Enter: stage 5 done; injector data right (flow, dead time over pressure and voltage); `Multiply
  Lambda` on and the lambda table filled [help: mtune-autotune_local]; closed loop off or narrow; fuel
  adaptation off and `Trim Fuel Table` all zero ([lambda.md](lambda.md)).
- Log at least 61, 20, 5, 81, 102, 670, 106, 100, 584, 18, 70, 498. Hold cells 3 to 5 s, low load first.
- `maxxecu_log.py ve LOG --tune TUNE --out CHANGES.json` proposes a changes file (per-cell cap 15%
  by default); smooth it with the human; `apply`.
  MTune autotune (CTRL+T, or a log selection) writes straight to the ECU, ignores 4D pages and works on
  VE 1 only ([lambda.md](lambda.md)). A cell that wants more than 20% points to bad data or bad injector
  data, not to VE.
- Exit: Lambda [5] within ±0.03 of target [81] in the light-load cells used, with Lambda corr A [102]
  near 0 if closed loop ran [assumed], and a smooth surface. Repeat after any change
  to injector data, stoich, `Multiply Lambda` or VVT.

### 7. Light-load spark
- Needs a dyno or careful steady-state torque comparison; a log alone cannot find best timing. Say so.
- Log Ignition angle [60], Total ignition correction [80], Retard reason [590]. A value in [80] when
  you expect none means a correction is active (CLT, IAT, idle, extra table).
- Exit: smooth table; no step where idle ignition control hands over.

### 8. Transients
- VE first, always. Then tip-ins at constant RPM: slow, medium, fast. `maxxecu_log.py tipin`.
- Lean dip at once: too little enrichment or too late. Rich tail: decay too slow. One model at a time
  ([fuel.md](fuel.md) section 9). Check overrun cut entry and exit for stumble.
- Exit: lambda within agreed limits on tip-in and lift-off.

### 9. Protection
- Enter: before any load beyond light cruise.
- Set and test: rev limit (range 200 rpm or more), boost cut on a turbo (absolute kPa), lean power cut
  (table mode, gates that cover part throttle), oil pressure cut with a sensor, EGT cut only with
  on-board channels, warning system with the global cut on, IAT/CLT fail-safes on, over-voltage on.
  Order of work and pitfalls: [protection.md](protection.md).
- Each cut must be seen in a log with its reason bit in [584]/[585]. Raise a threshold into reach for
  the test, then put it back.
- Exit: every enabled cut has a log that shows it working. No test, no load.

### 10. Knock detection
- Enter: stage 9 done; built-in knock on RACE, PRO REV10+, GEN2 RACE (GEN2 SPORT and TRACK have knock inputs
  in their PDFs); the rest need an external unit ([knock.md](knock.md)).
- `KnockCtrl Diameter` set to the real bore; sensor to cylinder assignment checked; sensitivity table
  from logged noise per RPM and load, not copied.
- Exit: a log shows the knock level rise on a known event, clear of the noise; retard acts.
  Without this, stop at moderate load.

### 11. High load
- Enter: stages 1 to 10 done; known fuel; wideband trusted at load.
- Short pulls, third or fourth gear, raise RPM and load in steps; read the log after each pull.
- Order: lambda on target, then boost, then spark. Boost: open loop base duty first, low target, then
  closed loop; the vendor says not to start in closed loop ([airpath.md](airpath.md)). Log 280, 20, 281,
  496, 119, 801. When boost rises, spark in the new cells starts retarded.
- Back off spark at once on knock and find out why before the next pull.
- Exit: Lambda [5] within ±0.02 of target [81] at load; Fuel duty primary [64] under 85%; Knock count
  [488] flat over repeated hot pulls; plugs inspected [assumed].

### 12. Cold and hot
- One real cold start per day: plan the log. Crank fuel, startup hold and ramp, ASE and warm-up each
  own a window ([control-logic.md](control-logic.md) section 3); change one per start.
- Hot restart after 20 minutes of heat soak; IAT trim against a heat-soaked log.

### 13. Features
- One at a time. Closed loop lambda with narrow limits first, then adaptation at a low rate. VVT. Then
  motorsport in the order of [motorsport.md](motorsport.md) section 12. CAN: `maxxecu_can.py conflicts`.
  Scripts: keep Lua source outside the ECU; "Save" is not "Deploy" ([lua.md](lua.md)).
- A tune selector or boost selector: list what each position changes, and check the base map's launch
  and power management tables, which already use the tune selector axis ([control-logic.md](control-logic.md)
  section 11).

### 14. Hand-over
- `maxxecu_tune.py check` once more; `diff` against the first tune, reviewed with the human.
- Save tune, firmware version, MTune version and baseline logs (cold start, idle, cruise, pull) together.
  Set up ECU logging with the reason channels ([logging.md](logging.md)). Tune notes in Configuration >
  Tune notes.
- Locks only by agreement: page lock, RPM lock in the tune, ECU RPM lock, HWID lock. Passwords cannot be
  recovered by the vendor [help: settings-configuration-ecu_lock].

## 4. Red flags in a tune

Ranked: the first ones break hardware or run the engine blind. State each with its evidence in one line.
Most come from the "Flaws to look for" sections of the subject files.

1. `Ign Invert` not 0 with inductive coils: the help says inductive systems are damaged; the change
   needs a power cycle [help: settings-ignition-ignition_settings].
2. `Ign Enable Lock Angle` = 1, `Inhibit Fuel` or `Inhibit Ignition` not 0: fixed timing at any load, or
   no fuel, left over from the bench [help: settings-inputs-triggers].
3. `Trigger Firsttoothangle` copied from a base map with no timing-light date in the journal: one
   engine family holds 84 to 86 in some maps and 324 in others ([trigger.md](trigger.md)).
4. `Engine Fireorder 1` and siblings one-based, duplicated, or in output order on an engine wired
   otherwise: fuel and spark on the wrong cylinder.
5. `DBW Disable TPSFPS Errors` = 1: no e-throttle sensor or target checks; the tooltip says not to drive
   with it [mtune: helpDef.eng.xml].
6. `Trigger MissingTooth StartWithoutCam` in the "keeps running" mode on an engine with VVT or knock
   control: on cam loss it runs 360-degree fuel and wasted spark with both off [help: information-error_codes-39].
7. `BoostCut Enable` 0 on a turbo, or `BoostCut MAP level` written as gauge: it is kPa absolute, 120 to
   2000 [mtune: ecuSettingsDefinitions.xml].
8. `Fuel StoichAFR` not AFR x 10 of the fuel in the tank, or `Multiply Lambda` off with a rich lambda
   table: every target is wrong and closed loop fights VE.
9. `LeanPowerCut Lambda` fixed far above the boost target, or `LeanPowerCut Min TPS` at 80% (the
   default): part throttle lean is never cut ([protection.md](protection.md)).
10. `KnockCtrl Diameter` 86 (the default) on another bore, or a GEN1 sensitivity table on a GEN2 unit at
    full gain: the filter or the threshold is wrong ([knock.md](knock.md)).
11. `Lambda min corr Table` with negative authority in the boost rows: a wideband reading falsely rich
    pulls fuel at load, and a correction is held, not zeroed, when closed loop drops out. The default
    allows -5 to -10% at 130 kPa, 0 from 200 kPa, and +30% everywhere [help: settings-fuel-lambda_control]
    [mtune: default.MaxxECU-save] ([lambda.md](lambda.md)).
12. `IATSensor Failsafe` or `CLTSensor Failsafe` 0 (default): a broken sensor is read as a real temperature.
13. `WarnSys CH1 Level1` and siblings written in shown units: they are raw (102 C on CLT is 1020)
    ([tables.md](tables.md)).
14. `Revlimit Ctrlrange` under 200 rpm, or ignition-type limiting with `Revlimit IgnAdjust New` 0; the
    old `Revlimit IgnAdjust` edited instead of the `New` field.
15. `Supress EMI Warning` or `Ignore Some TriggerErrors` hiding codes on a car with an unexplained misfire.
16. 6553.5, 65.535, 65535 or -0.1 in a setting the tune relies on: memory never written.
17. `Voltage Cut Enable` 0, or 22 (16 V battery mode) on a 12 V car [help: settings-advanced_filters_error_codes].
18. `N2O Safety RPM Limit disable` or `N2O Safety Cut disable` 0 (default 1 = safety on); the vendor
    allows the cut safety off for drag use ([nitrous.md](nitrous.md)).
19. A tune selector wired with stock launch and power management tables on axis 503.
20. Non-zero `Trim Fuel Table` during VE work: a hidden correction even with adaptation off.
21. Any option number changed by hand from this skill's tables without checking in MTune: all inferred.

## 5. Red flags in a log

1. In Sync [38] dropping, or Lost sync count [39] rising under load: spark may fire at a random angle.
2. Oil pressure [804] low or falling, or CLT [18] climbing. A CLT stuck at 125 C is the 1.161 default for
   no input; a CLT stuck at 30 C is the fail-safe value, not a reading.
3. Knock count [488] or Knock detected [669] during a pull, or Knock correction [479] at its maximum.
4. Lambda [5] lean of target [81] at load (compare [5] with [81]: the sign of [589] is unclear,
   [lambda.md](lambda.md) section 5); Lambda corr [102] at
   its limit. Exclude 0.001 and 0.002: sensor states.
5. Fuel duty primary [64] above 85 to 90%, or Primary fuel pressure [499] falling more than MAP rises
   ([log-channels.md](log-channels.md)).
6. MAP [20] at the sensor's top: real boost unknown. Boost Pressure Error [496] that does not settle, or
   Boost Stage [281] never reaching 3.
7. Throttle 1 target error [489] or sensor errors [373]/[374] rising: e-throttle fault ahead.
8. Error code count [108] above 0: the log holds only Last error code [71]; read the full list on the
   MTune diagnostics page.
9. A cut reason bit in [584]/[585] that nobody asked for, or 32768 "Other".
10. Baro pressure [95] not the day's pressure: power-on sampling under vacuum or a bad sensor.
11. Battery [21] below about 11 V while cranking or above 18 V (over-voltage cut).
12. No Log Timestamp [498], or `match` failing: the time axis or the tune is unknown. An unexplained
    improvement counts as a red flag too.
