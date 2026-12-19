# EMU Black: tuning workflow, start to finish

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Rules for every iteration
- 2. Defaults that act in a new V3 project
- 3. The stages
- 4. Stage by stage
- 5. Red flags in a project
- 6. Job file
- V2 and Classic differences
- Flaws to look for

The agent reads the project, logs and client folder, explains, calculates and proposes; the tuner connects the client,
applies, drives and decides. Enter at the engine's current stage, but check the "Done" line of every earlier stage.
Nothing in this skill was tested on an ECU; V3 log reading is untested because no `.emublog3` sample exists
([logging.md](logging.md)). Symptom to cause: [log-diagnosis.md](log-diagnosis.md),
[log-diagnosis-start.md](log-diagnosis-start.md). Order of calculation inside the ECU:
[control-logic.md](control-logic.md).

## 1. Rules for every iteration

1. **One question per log.** V3 logs RPM, MAP, TPS, PPS and some other channels at 50 Hz, analog 1, 2, 3, 5, 6 at
   100 Hz, analog 4 at 250 Hz; V2 logs everything at 25 Hz [pdf: migration p5]. The client records the whole frame,
   not only the channels on screen, and a log not saved by hand is lost ([logging.md](logging.md) section 2).
2. **One subject per change set**: fuel or spark or idle or boost.
3. **Read states through their lists**, never as plain numbers: `EMUState`, `ignSyncStatus`, `idleState`,
   `overrunStatus`, `lambdaGuardStatus`, `knockActionsStatus`, `activeRevLimiter`, `revLimiterTargetSource`,
   `injCutSrc`, `injCutSrc2`, `sparkCutSrc`, `engineProtection` [logdef: EMUState, ignSyncStatus, idleState,
   overrunStatus, lambdaGuardStatus, knockActionsStatus, activeRevLimiter, revLimiterTargetSource, injCutSrc,
   injCutSrc2, sparkCutSrc, engineProtection] ([log-channels.md](log-channels.md)).
4. **Causes before cells**: sensor calibration, injector data, regulator type, trigger before any table.
5. **Small steps** [assumed]: VE 5 to 10 % per pass (Autotune "Apply selection 50%" sets the mean of current and
   proposed [help: Fueling#Autotune]), spark 1 to 2 deg, boost target 10 to 20 kPa, PID gains 20 to 30 %.
6. **The way back.** A change made while connected goes to the ECU at once but only into a temporary copy; Make
   permanent (F2) writes it to flash and saves a quicksave copy [pdf: guide3 p6, p8]. ECU RAM, ECU flash and the PC
   file can all differ. Save the project as a numbered file before each session (`car_012_ve-cruise.emub3`) and name
   the go-back file in every proposal ([software.md](software.md) section 2).
7. **Red flags beat progress** (section 5).

Applying a change: a few cells, the tuner types them while connected, checks, presses F2. Larger: a changes file,
`emublack_project.py apply` writes a NEW project, `diff` shows it in displayed units; the tuner opens and writes it,
then reads one changed value back. Option numbers come from `emublack_project.py explain <name>`, never from memory.

Proposal: **Finding** (channels, time range, sample count); **Change** (names, displayed units); **Why on this ECU**
(mechanism, citation); **Confidence and what proves it wrong**; **Check first** (any [assumed] sign); **Next log**
(channels, abort condition); **Go back to** (file name).

## 2. Defaults that act in a new V3 project

Definition defaults, shown values (raw / divider). A project built from defaults behaves like this until changed.

- **Rev limit**: Fueling / Fuel cut, RPM Limit `rpmLimit` 6000 rpm, full fuel cut, no enable switch; the five Rev
  limiter target tables default to 15000 RPM, so no rev limiter acts below the fuel cut until a table, a function or a
  CAN target is lowered; both limiters default to Cut type 0 "Spark" [def: rpmLimit, revLimiterCLTTarget,
  revLimiterEthTarget, revLimiterIATTarget, revLimiterOILTarget, revLimiterCustomTarget, revLimit1CutType;
  enum: revLimiterCutType]. The target is the lowest of the requests [help: Ignition#Revlimiters].
- **Fuel cut above pressure** `fuelCutAbovePressure` 400 kPa, delay 0 ms [def: fuelCutAbovePressure,
  fuelCutAbovePressureDelay]; the built-in MAP sensor is 4 bar [pdf: manual-black p3], so 400 never trips on it
  [assumed].
- **Off**: Overrun Enable `overrunEnable` 0 (no deceleration fuel cut at all), Lambda guard `lgEnable`, Overboost
  protection `boostCutEnable`, Oil pressure cut `oilPressureCutEnable`, Fuel pressure prot. `fprFailSafeEnable`,
  Stuck throttle `stEnable`, Short term trim `shortTermEnable`, knock Action `knockActionActive`, Boost PID
  `boostPIDEnable` [def: overrunEnable, lgEnable, boostCutEnable, oilPressureCutEnable, fprFailSafeEnable, stEnable,
  shortTermEnable, knockActionActive, boostPIDEnable].
- **Disabled by option 0**: Acc. enrichment type `accEnrichType` 0 "Disable", boost Control type 0 "Disable", idle
  Actuator type 0 "Disable", every knock Cylinder N input 0 "Disable" [def: accEnrichType, boostControlType,
  idleValveType, ksInputCylinder1; enum: accEnrichType, boostControlType, idleValveType, knockInput].
- **Coils type** `coilsType` 1 "Coils without amplifier" [def: coilsType; enum: coilsType]; Test outputs drives the
  coil with the polarity of this setting [pdf: guide3 p69].
- **Fuel**: displacement 2000 cc, injector 240 cc/min, regulator 0 "MAP referenced", base pressure 350 kPa g, fuel
  composition fixed with Ethanol content 5.0 % (raw 10, divider 2) [def: engineDisplacement, injectorsSize,
  fuelRailType, fuelRailBasepressure, fuelComposition, ethanolContentPercent; enum: fuelRailType, fuelComposition].
- **Tables**: VE table 1 40.0 % everywhere, Lambda trgt. 1 1.00 everywhere, Ign. table 1 10.0 °BTDC everywhere
  [def: veTable, lambdaTable, ignTable].
- **Trigger**: 60 teeth, First trigger tooth 0, Trigger angle 45 (range 30 to 120), Locked angle 0 [def: numTeeth,
  firstTriggerTooth, triggerAngle, lockIgnitionAngle].
- **Idle**: all ignition, airflow and cut PID gains 0 [def: idleIgnitionKP, idleAirFlowKP, idleCutKP]; Idle Target
  RPM 1000 at every CLT; Target ign. angle 6.0 °BTDC [def: idleRPM, idleIgnitionTargetTbl].
- **Knock**: Max ignition retard `knockMaxIgnRetard` 0°, so an enabled action has no retard to give until it is
  raised [def: knockMaxIgnRetard] [assumed effect].
- **Armed once enabled**: overrun Fuel corr. -100 % (full cut) above 2200 rpm with PPS under 2.0 %; overboost 20 kPa
  over target for 200 ms; oil cut table 0.5 bar at all RPM [def: overrunFuel, overrunRPMActive, overrunPPSOn,
  boostCutOverboostLimit, boostCutOverboostDuration, oilPressureCutTbl]. Full list: [protection.md](protection.md)
  section 15.

## 3. The stages

| Stage | Purpose | Scripts |
| --- | --- | --- |
| 0 Collect | Files, versions, line, facts, limits | `project info`, `project origin` |
| 1 Project hygiene | Version, origin, pins, sensors, the vendor's list | `project check`, `project pins` |
| 2 Trigger | Sync and base timing, fuel off | `log events` |
| 3 First start | Cranking, afterstart, warm-up | `log events` |
| 4 Idle, warm-up | Stable idle cold to hot | `log show` |
| 5 VE | Lambda meets target, low load then load | `log ve`, `project apply` |
| 6 Spark, knock | Timing, knock detection, action | `log stats` |
| 7 Transients | Acceleration enrichment, overrun | `log show` |
| 8 Boost, protections | Target held; every protection proven | `log events`, `log clipped` |
| 9 Motorsport, gearbox | Launch, flat shift, gear cut, blip | `log events` |
| 10 Logging, hand-over | Make permanent, files, logbook | `project check`, `project diff` |

`project` is `scripts/emublack_project.py`, `log` is `emublack_log.py`, `basemap` is `emublack_basemap.py`; exact
usage in SKILL.md. Protections that guard the engine (oil, lambda guard) can be set before stage 5 and proven in 8.

## 4. Stage by stage

### 0. Collect
- **Line**: `.emub3` = V3, `.emub` = V2, `.emu` = Classic; the root `version` attribute names the definition file
  ([project-file.md](project-file.md) section 10). A `.emub` on an EMU Black: decide first whether to migrate. V3
  installs on any EMU Black hardware revision; the importer converts most settings and all major fuel and ignition
  maps, and every importer message must be checked [pdf: migration p3, p4]. Going back needs V2 client 2.163 or later
  [pdf: migration p3]. Procedure and checklist: [migration-v2-v3.md](migration-v2-v3.md). Classic hardware has no V3
  firmware (planned) [pdf: migration p3]: tune it as Classic.
- **Versions**: firmware shows as FV in the status bar [pdf: guide3 p19]; a newer client talks to older firmware, not
  the reverse [pdf: guide3 p5] ([firmware-versions.md](firmware-versions.md)). Hardware revision and pin limits:
  [hardware.md](hardware.md), [pinouts.md](pinouts.md); plug-in units: [plug-in-ecus.md](plug-in-ecus.md).
- **Files**: project, client folder for `--client`, logs `.emublog3` / `.emublog` / `.emulog` or EDL-1 files
  ([logging.md](logging.md) section 4), the device's quicksave folder.
- **Engine facts and who said so** (measured, data sheet, guessed): cylinders, firing order, displacement, crank
  wheel and cam pattern, injectors (flow at which pressure, dead time source), fuel and ethanol, regulator (MAP or baro
  referenced, sensor or not), coils (with or without amplifier), throttle (cable or DBW), sensors by part number,
  turbo and wastegate, gearbox. Limits agreed with the owner: rpm, boost kPa, lambda at load, oil pressure.
- Done: line, versions and facts listed with their source; unknowns written as unknown.

### 1. Project hygiene
- **Version match**: project `version` against the firmware; a project from a newer firmware than the client cannot
  be read with this client's definitions ([firmware-versions.md](firmware-versions.md)).
- **Origin**: `emublack_project.py origin` names the nearest shipped base map; `diff` against it shows what the last
  tuner changed. A base map is one car, not a recommendation; two of three V3 web maps are encrypted
  ([base-map.md](base-map.md)).
- **Pins**: Tools / Inputs assignment and Outputs assignment mark a pin used by more than one function in red
  [pdf: guide3 p68, p69]; `emublack_project.py pins` does the same from the file ([pinouts.md](pinouts.md)).
- **Sensors**: IAT and CLT wizards, MAP (built-in or external, `useBuiltInMap`), TPS Voltage for 0 % and 100 %
  (defaults 0.10 V and 4.90 V), oxygen sensor type [def: useBuiltInMap, tpsMin, tpsMax, oxygenSensorType]
  ([sensors.md](sensors.md), [lambda.md](lambda.md)).
- **The vendor's own list** before tuning: Engine displacement, Injector size, Fuel pressure regulator type and Base
  pressure, Fuel composition (all Fueling / General), injector dead time (Injectors cal.), IAT and CLT sensors, Lambda
  target [help: Fueling#Fueling] ([fuel.md](fuel.md)). Fueling type (Speed density, Alpha-N and three Alpha-N
  variants) is set here too [enum: fuelingType].
- Check: key on, engine off, a short log: MAP equals Baro and the day's pressure, CLT and IAT equal ambient on a cold
  engine, battery voltage matches a meter, every used `...SensorStatus` reads 1 "OK" [logdef: MAP, Baro, CLT, IAT,
  Batt, cltSensorStatus; enum: sensorStatus], TPS 0 % closed and 100 % open.
- Mistakes this ECU invites: injector size left at 240 and displacement at 2000; a sensor status 0 "Unassigned" or
  4 "CAN-BUS" read as a reading [enum: sensorStatus]; ethanol content left at 5 % on fuel that has none.
- Done: `emublack_project.py check` clean or each item explained; no pin red; every sensor OK.

### 2. Trigger and sync (cranking, fuel off)
- Enter: stage 1 done; battery charger on.
- Set: sensor type, pull-up and filter in Sensors and inputs / Digital inputs (V3 moved them there from Ignition /
  Triggers) [pdf: howto-trigger p3]; Trigger type, Num teeth (incl. missing), CAM 1 Pattern, edges in Ignition /
  Triggers; Number of cylinders and firing order in Ignition / Firing order; Spark distribution, Coils type and
  cylinder outputs in Ignition / Coils / Ignition outputs [pdf: howto-trigger p2, p7] ([trigger.md](trigger.md),
  [ignition.md](ignition.md)). Test one coil with Tools / Test outputs before cranking [pdf: howto-trigger p2-p3].
- Fuel off: Disable fuel delivery `disableFuelDelivery` in Ignition / Triggers / Primary trigger [def:
  disableFuelDelivery], or injectors unplugged.
- Timing: Ignition angle lock `lockIgnition` on, Locked angle 0, start from First trigger tooth 2 and Trigger angle 60;
  step the tooth (one tooth pitch per step; a larger tooth retards), then trim Trigger angle (larger retards); check
  with a second Locked angle such as 10; switch the lock off afterwards [pdf: howto-trigger p7-p8]. The guide's
  example with Trigger angle 0 is outside the definition range 30 to 120 [pdf: howto-trigger p5; def: triggerAngle].
- Log: RPM, MAP, Trigger sync status, Trigger error, CAM sync trigger tooth, Executed sparks count
  [pdf: howto-trigger p5] (`ignSyncStatus`, `ignError`, `camSyncPrimTooth`, `ignSparkCount`); `ignLockCorr` shows the
  lock [logdef: ignSyncStatus, ignError, camSyncPrimTooth, ignSparkCount, ignLockCorr]. Scope (F5) while cranking.
- Done: `ignSyncStatus` 2 "SYNCHRONISED" [enum: emuIgnStatus], `ignError` 0, `camSyncPrimTooth` constant, strobe equal
  to two lock angles, lock and Disable fuel delivery off again. After a migration, the strobe check is mandatory
  [pdf: migration p4].

### 3. First start
- Enter: stage 2 done; RPM Limit set for the engine (default 6000); someone on oil pressure and leaks.
- Set: Engine start / Cranking (Cranking threshold default 400, Cranking ign. angle 10°, Lambda target 1.00, Cranking
  fuel table, Prime pulse, Start delay, Fuel TPS correction for flood clear, Minimum oil pressure to start), Afterstart
  (ASE table, ignition lock) and Warmup [def: crankingThreshold, crankingIgnAnlge, crankingLambdaTarget]
  ([fuel-start.md](fuel-start.md)). Checklist in order: [base-map.md](base-map.md) "First-start checklist in order".
- Log from key on: `EMUState` (1 INACTIVE, 2 CRANKING, 3 AFTERSTART, 4 RUNNING) [enum: emuState], `ignSyncStatus`,
  RPM, `pulseWidth`, `crankingFuelCorrection`, `ase`, `Warmup`, `wboLambda`, CLT, Batt, `oilPressure`
  [logdef: pulseWidth, crankingFuelCorrection, ase, Warmup, wboLambda, oilPressure].
- Done: starts and holds RUNNING without help; timing checked again with the lock at idle; no sync loss.
  No start: [log-diagnosis-start.md](log-diagnosis-start.md).
- Mistakes: Minimum oil pressure to start above what the pump makes while cranking (no fuel below it)
  [help: Enginestart#Cranking/Parameters]; cranking fuel tuned while the lambda target still holds a guess.

### 4. Idle and warm-up
- Set in the vendor's order [help: Idle#Idle]: Activation, Idle Target RPM, Target ign. angle with PID gains 0,
  Actuator type, Override airflow to find the air, Active state air flow so RPM follows the target without PID, Armed
  state air flow, ramp down, then the ignition PID and last the airflow PID ([idle.md](idle.md) section 11). Warm-up
  and its lambda correction from cold starts ([fuel-start.md](fuel-start.md)).
- Log: `idleState`, `idleTarget`, RPM, `idlePIDIgnCorr`, `idleAirflow`, `IgnAngle`, CLT, `Warmup`, `wboLambda`
  [logdef: idleState, idleTarget, idlePIDIgnCorr, idleAirflow, IgnAngle].
- Done: `idleState` 2 "Active" [enum: idleState] held 60 s at several CLT, RPM on target without the PID doing most
  of the work, ignition correction with room both ways [assumed thresholds].
- Mistakes: PIDs used to hide a fuel problem (the help: unstable idle with constant air means fuel or injection, not
  PID) [help: Idle#Idle]; Actuator type left 0 "Disable" while an idle valve is wired.

### 5. VE: low load, then load
- Enter: stages 1 to 4 done; Lambda trgt. table built first [help: Fueling#Autotune]; engine at operating CLT;
  `lambdaIsValid` 1 [logdef: lambdaIsValid]. VE table 1 is X = load (`mapBins`), Y = RPM (`rpmBins`) [def: veTable];
  Alpha-N types fuel from throttle position and RPM instead of MAP [help: Fueling#General]
  ([fuel.md](fuel.md) section 1).
- Tools: Autotune (Tools / Autotune; settings Min./Max. RPM, TPS, MAP, Transients delay, VE table; short term trim
  allowed during collection; the VE table chosen must be the one used while logging; Apply selection 100 % or 50 %)
  [help: Fueling#Autotune; pdf: guide3 p30-p31]; Tune Display (F7, live or at the graph cursor) [pdf: guide3 p58];
  Scatter Plot (RPM against MAP coloured by lambda, filtered by the graph selection) [pdf: guide3 p59-p60]; channel
  `lambdaErrorMult`, valid only in steady running with no cut and no transient [help: Fueling#Fueling].
- Data is used only when: no fuel or spark cut (`injCutSrc` 0, `fuelCut` 0), no acceleration enrichment
  (`fuelCorrAcc` 0), no afterstart or warm-up (`fuelCorrASE`, `fuelCorrWarmup` 0), overrun not active, lambda valid,
  the transient delay passed [logdef: injCutSrc, fuelCut, fuelCorrAcc, fuelCorrASE, fuelCorrWarmup]
  ([lambda.md](lambda.md)).
- `emublack_log.py ve` instead of Autotune: the V3 fuel equation is not published (the help lists its inputs only)
  [help: Fueling#Fueling], so its correction is [assumed]; test it: raise one lambda target cell 5 % with trims off,
  the pulse width must move by about 1/1.05.
- Log: RPM, MAP, TPS, VE, `lambdaTarget`, `wboLambda`, `shorTermTrim`, `lambdaErrorMult`, `pulseWidth`, `injDC`
  [logdef: VE, lambdaTarget, shorTermTrim, lambdaErrorMult, injDC].
- Done: lambda within about ±0.03 of target in the cells used with trim near 0 [assumed thresholds]; Injectors DC under
  90 % [help: Fueling#Fueling]. Then Short term trim if wanted: window defaults Min CLT 50 °C, 900 to 5000 rpm, 20 to
  70 kPa, TPS limit 60 % [def: shortTermMinClt, shortTermMinRPM, shortTermMaxRPM, shortTermMinMAP, shortTermMaxMAP,
  shortTermMaxTPS].
- Mistakes: injector size or regulator wrong and fixed in VE; a VE cell asked to move more than 20 % (look at injector
  data first) [assumed]; Autotune run on the other VE table than the one the log used.

### 6. Ignition and knock
- Best timing needs a dyno or a torque comparison; a log alone cannot find it. Say so.
- Set: Ign. table 1 (X load, Y RPM, °BTDC) [def: ignTable], corrections and cylinder trims, coil dwell
  ([ignition.md](ignition.md)). Knock, in the order the help implies ([knock.md](knock.md) "Calibration as the vendor
  documents it"): Knock frequency from F = 900 / (pi x R), sensor input per cylinder, gains so clean combustion stays
  under 2 to 3 V over the whole RPM range [help: Knocksensors#Knocksensors, Knocksensors#Sensorparameters], window,
  Engine noise table from a clean sweep, then Action with Max ignition retard above 0.
- Log: `IgnAngle`, `knockVoltagePeakCyl1`.., `engineNoise`, `knockLevel`, `knockCylinders`, `knockActionsStatus`,
  `knockIgnCorrCyl1`.. [logdef: knockVoltagePeakCyl1, engineNoise, knockLevel, knockCylinders, knockActionsStatus,
  knockIgnCorrCyl1].
- Done: clean signal under the noise table with margin everywhere visited; `knockActionsStatus` reaches 2 "Inactive -
  no knock" in the action window [enum: knockActionStauts].
- Mistakes: knock inputs left 0 "Disable"; gain or frequency stored as a value instead of the list index (gain 29 is
  "0.50", frequency 0 is "1.22 kHz") [enum: knockSensorGain, knockFrequency].

### 7. Transients
- Acceleration: Acc. enrichment type 1 "TPS based (recommended)" or 2 "MAP based" (default 0 "Disable"), thresholds,
  Hold cycles, Decay rate, Acc. enrichment table (negative values lean on closing), CLT correction, optional
  asynchronous pulse [enum: accEnrichType; def: accEnrichment] ([fuel.md](fuel.md) section 11). The help asks for the
  shortest TPS rate update interval and a correct injection timing [help: Fueling#Acceleration].
- Overrun: Enable, PPS and RPM thresholds, Ignition angle, Fuel corr. (-100 % = full cut, 0 % none), Spark cut,
  DBW override, exit enrichment [help: Overrun#Fuelcorr_1] ([protection.md](protection.md) section 14).
- Log: TPS, `TPSRate`, `accEnrich`, `asyncAccPW`, `wboLambda`, `overrunStatus`, `overrunFuelCorrection`
  [logdef: TPSRate, accEnrich, asyncAccPW, overrunStatus, overrunFuelCorrection].
- Done: lambda dip and spike on tip-in and tip-out inside the agreed band [assumed band]; `overrunStatus` 3 "Active"
  on a closed-throttle run-down and back to 1 on exit [enum: overrunStatus].
- Mistakes: overrun left off after a V2 import (V2 cut on deceleration with no enable switch)
  ([migration-v2-v3.md](migration-v2-v3.md) section 9).

### 8. Boost and protections
- Boost: Control type, output and frequency, Boost target tables in kPa g, base duty table, then Boost PID Enable,
  margins; Disable output under MAP defaults to 100 kPa [def: boostDisableSolenoidUnderMap] ([boost.md](boost.md)).
  Log `Boost`, `boostTarget`, `boostDC`, `boostOutOfMargins` [logdef: Boost, boostTarget, boostDC, boostOutOfMargins].
- Rev limits: lower the target tables (CLT limit at least) under RPM Limit, pick Cut type, Control range, Ignition
  retard per limiter; the help wants the limiters below RPM Limit [help: Ignition#Revlimiters]
  ([protection.md](protection.md) section 4).
- Overboost: Enable, Overboost limit (kPa above the boost target), duration, fuel cut duration
  [help: Boost#Overboostprotection].
- Lambda guard: window (CLT, RPM, MAP, TPS), Lean limit, Max lean time, actions; all actions 0 = detect only
  [help: Fueling#Lambdaguard] ([protection.md](protection.md) section 6).
- Oil pressure: table against logged hot idle pressure, delays, Disable when the sensor fails
  [help: Engineprotection#Oilpress_cut/Parameters] ([protection.md](protection.md) section 7).
- Prove each: move a threshold into reach, log, restore. Log `revLimiterTarget`, `revLimiterTargetSource`,
  `activeRevLimiter`, `injCutSrc`, `injCutSrc2`, `sparkCutSrc`, `engineProtection`, `lambdaGuardStatus`
  [logdef: revLimiterTarget].
- Done: each enabled protection seen acting with its own source number: rev limiter 1 or 2 in `activeRevLimiter`,
  `injCutSrc` 10 "Overboost" or 11 "Oil press. cut", `lambdaGuardStatus` 1 "Active" [enum: activeRevLimiter,
  injCutSrc, lambdaGuardStatus].

### 9. Motorsport functions and gearbox
- One at a time, each with its state channel first: `lcState`, `alsStatus`, `tcStatus`, `gearShiftState`
  [logdef: lcState, alsStatus, tcStatus, gearShiftState]. Launch, ALS:
  [motorsport-als-launch.md](motorsport-als-launch.md);
  rolling start, pit limiter: [motorsport.md](motorsport.md); flat shift, gear cut, blip, rev matching:
  [gearbox.md](gearbox.md); DSG: [gearbox-dsg.md](gearbox-dsg.md); traction: [traction.md](traction.md).
- Gearbox inputs first: gear detection type, gear ratios and Speed ratio (all default 1.000), gear sensor voltages
  [def: gearDetectionType, gearRatio1, speedRatio].
- Done: each strategy activates when the driver expects; the winning cut source in `injCutSrc` / `sparkCutSrc` is the
  expected one; exit is clean.

### 10. Logging set-up and hand-over
- `emublack_project.py check`, then `diff` against the stage 0 project, reviewed with the tuner.
- Make permanent (F2), then save the project as a file [pdf: guide3 p6, p8]; the Logbook's "Last make permanent"
  shows when flash was last written [pdf: guide3 p70].
- Logbook (Tools / Logbook): read and record max RPM, MAP, CLT, IAT, EGT, VSS, error codes and watchdog count at
  hand-over [pdf: guide3 p70].
- Logging: EDL-1 or PC; set the EDL-1 clock (Tools / Set EDL-1 datalogger time) [pdf: guide3 p70]
  ([logging.md](logging.md)). Keep baseline logs (cold start, idle, cruise, pull) with the project.
- Device password only by agreement: a lost password needs a factory reset [pdf: migration p6].

## 5. Red flags in a project

The review list, for a `.emub3` unless marked. One line each: condition, names, file that explains it.

Project and versions:
- Read with the wrong definition (`version` not matched) or raw values read without divider and offset
  ([project-file.md](project-file.md) sections 3, 10).
- V3 project whose V2-era settings were never reviewed after import: overrun off, rev limiter tables 15000
  ([migration-v2-v3.md](migration-v2-v3.md) section 11).

Fuel:
- `engineDisplacement` 2000, `injectorsSize` 240, `fuelRailBasepressure` 350 untouched on an engine that is not that
  ([fuel.md](fuel.md) section 3).
- `fuelRailType` 0 "MAP referenced" on a returnless system; a "+ fuel pressure sensor" type with no fuel pressure
  sensor assigned ([fuel.md](fuel.md) section 4).
- `fuelComposition` fixed with `ethanolContentPercent` at the 5 % default on E0 or E85 ([fuel.md](fuel.md) section 4).
- `injOpeningTimeTbl` at the definition default curve ([fuel.md](fuel.md) section 3).
- `veTable` or `lambdaTable` flat at 40.0 % / 1.00 in the load area the car uses ([fuel.md](fuel.md) section 5).
- `accEnrichType` 0 "Disable" on a running car ([fuel.md](fuel.md) section 11).
- `minOilPressureToDeliverFuel` above cranking oil pressure ([fuel-start.md](fuel-start.md) section 6).

Trigger and ignition:
- `lockIgnition` 1 or `disableFuelDelivery` 1 left from the bench ([trigger.md](trigger.md)).
- `firstTriggerTooth` 0 and `triggerAngle` 45 (defaults) with no strobe date in the job file ([trigger.md](trigger.md)).
- `coilsType` not matching the coils; `ignOutputsMode` 0 "Sequential" with `secTrigerPattern` 0 "Do not use"
  [enum: ignOutputsMode, secTrigerPattern] ([ignition.md](ignition.md) section 3).
- Ign. table cells beyond `triggerAngle`: the guide says advance cannot exceed it [pdf: howto-trigger p5].

Idle:
- `idleValveType` 0 "Disable" with an idle valve output wired; ignition PID gains 0 with Control type "Use PID"
  [enum: idleIgnitionType] ([idle.md](idle.md)).

Knock:
- `knockActionActive` 1 with `knockMaxIgnRetard` 0 or every `ksInputCylinderN` 0; `knockNoiseTable` flat at the
  1.96 V default ([knock.md](knock.md)).

Limits and protections:
- `rpmLimit` 6000 on an engine that revs higher, or below the intended limiter target
  ([protection.md](protection.md) section 3).
- All five rev limiter tables at 15000: the only limit is the full fuel cut ([protection.md](protection.md) section 4).
- `customRevLimitInput` 0 "Disable" with a shaped Custom rev limit table: no rotary switch selects a cell
  [help: Ignition#Revlimiters/General]; that the table then never acts is [assumed]
  ([protection.md](protection.md) section 4).
- `fuelCutAbovePressure` at or above the MAP sensor's top on a boosted engine
  ([protection.md](protection.md) section 3).
- Turbo engine with `boostCutEnable` 0, or `boostControlType` 0 with a boost output assigned ([boost.md](boost.md)).
- `oilPressureCutEnable` 1 with no oil pressure input, or a table above logged hot idle pressure
  ([protection.md](protection.md) section 7).
- `lgEnable` 1 with all three actions 0: it only logs ([protection.md](protection.md) section 6).
- `checkEngineLightOutput` 0 "None": the report boxes do nothing ([protection.md](protection.md) section 11).

Gearbox and speed:
- `gearBoxEnable` 1 with gear ratios or `speedRatio` at 1.000; gear sensor voltages at defaults
  ([gearbox.md](gearbox.md)).

V2 `.emub` and Classic `.emu` (V3 settings above do not exist there):
- `enableSoftRevLimiter` 0: only the `rpmLimit` fuel cut limits RPM; `revLimit` at or above `rpmLimit` [def2:
  enableSoftRevLimiter, revLimit; help2: ignition_softrevlimiter.html].
- `warmupTbl` or `aseTbl` cells under 100 at operating CLT: 100 means no change, so these lean the engine
  [help2: enrichments_warmup_1.html; def2: aseTbl].
- Classic `passwdEnabled` 1 (Other / Protection) [def1: passwdEnabled]: protected project.

## 6. Job file

When asked to tune start to finish, keep `emublack-job.md` next to the user's projects and update it after every
iteration so another session can continue. Keep owner names, plates, VINs and ECU serial numbers out of it.

```markdown
# <project>
- Line: V3 / V2 / Classic | firmware | client | project version | migrated from (file, date) or not
- Hardware: EMU Black or Classic, revision, plug-in kit, add-ons (EDL-1, CAN modules, DBW)
- Base map / origin:
- Engine facts (who said so): cylinders, firing order, displacement, trigger and cam, injectors (flow @ pressure,
  dead time source), fuel and ethanol, regulator, coils, throttle, turbo, gearbox
- Limits agreed: rpm, boost kPa, lambda at load, oil pressure min
- Verified on the engine: strobe (date, lock angles, rpm), MAP = baro key-on, VE correction test, knock event seen,
  each protection seen acting (date, source number)
- Open [assumed] items:
- Current stage:

| # | File in | File out | Change (names, shown units) | Why | Log that proved it | Result | Next |
| --- | --- | --- | --- | --- | --- | --- | --- |
```

## V2 and Classic differences

What changes in the order of work. Full lists: [v2-differences.md](v2-differences.md),
[classic-differences.md](classic-differences.md).

- **Correction tables are 100-based.** V2 Warmup 100 % means no enrichment [help2: enrichments_warmup_1.html]; ASE
  tables run 100 to 255 with default 100 in V2 and Classic [def2: aseTbl; def1: aseTbl]; V2 lambda guard Fuel
  correction runs 100 to 150 % [def2: lgFuelCorrection]. V3 uses 0-based values for the same jobs (ASE 0 to 255 %
  default 0, lambda guard Fuel correction 0 to 100 %) [def: aseTbl, lgFuelCorrection0Based]
  ([project-file.md](project-file.md) section 3). Stage 3 and 4 numbers do not carry over.
- **Fuel equation is published** for V2 and Classic: pulse width = constant x VE x MAP x air density x corrections,
  plus acceleration enrichment and injector opening time, with Alpha-N variants [help2: Fuelling_General.html;
  help1: Fuelling_General.html; pdf: manual-classic p55]. Stage 5 VE corrections can be computed, not assumed.
- **Rev limit**: one Soft Rev Limiter (Enable, default off; Rev limit 5000) under RPM Limit, in Ignition / Soft Rev
  Limiter [def2: enableSoftRevLimiter, revLimit; menu2: Ignition/Soft Rev Limiter]. No target tables.
- **Overrun has no enable**: deceleration cut is part of Fueling / Fuel cut (Fuel cut under pressure 15 kPa, TPS
  limit 3 %, above 2300 rpm, resume below 2000) [def2: fuelCutUnderPressure, fuelCutTPSLimit, fuelCutAboveRPM,
  fuelResumeBelow; help2: Fuelling_Fuelcut.html]. Classic has the same block [def1: fuelCutUnderPressure].
- **Parametric outputs instead of functions**: V2 Outputs / Parametric, Classic Param. output 1 to 4 and Virt. param
  out 1 and 2 [menu2: Outputs/Parametric; help2: Outputs_param_output1.html; help1: Outputs_param_output1.html];
  V3 has Functions ([functions.md](functions.md)).
- **Classic** targets AFR, not lambda: `afrTable`, divider 10, default 14.7 [def1: afrTable]; closed loop is EGO
  Feedback (`egoEnableControl`, default off) [def1: egoEnableControl]; the 1.227 definition has no lambda guard and
  no overboost protection symbols (`lgEnable`, `boostCutEnable` absent). Protection is Other / Engine protection
  (CLT-based rev limits)
  and Other / Oil press. cut [def1: enableHighCLTProtection, oilPressureCutEnable].
- **V2** keeps Overboost protection and Oil press. cut under Engine protection with V3 names [def2: boostCutEnable,
  oilPressureCutEnable]; Short term trim limits are single values, not tables [def2: shortTermRichLimit].
- **Trigger**: same lock procedure and names (`lockIgnition`, `firstTriggerTooth`, `triggerAngle`), sensor settings
  under Ignition / Triggers, and no Disable fuel delivery: unplug injectors [def2: lockIgnition, triggerAngle]
  [pdf: howto-trigger p3].
- **Autotune** exists in V2 and Classic with the same three steps [help2: autotune.html; help1: autotune.html].
- **Logs**: V2 logs every channel at 25 Hz [pdf: migration p5]; the per-strategy status channels of V3 mostly do
  not exist ([log-channels-2.md](log-channels-2.md)).

## Flaws to look for

- A VE pass whose samples include `fuelCorrAcc`, `fuelCorrASE`, `fuelCorrWarmup` 1 or `injCutSrc` not 0 (section 4,
  stage 5).
- A changed project never made permanent: Logbook "Last make permanent" older than the last session (section 4,
  stage 10).
- A V2 project tuned on in V3 without the strobe check after import (stage 2) or with V2 100-based numbers typed into
  V3 tables (V2 and Classic differences).
- Protections enabled but never seen acting in any log (stage 8).
- Job file with no strobe date while timing work has started (section 6).
