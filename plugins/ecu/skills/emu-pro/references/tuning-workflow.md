# EMU PRO: tuning workflow, start to finish

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Rules for every iteration
- 2. Intake: what to collect first
- 3. Defaults and habits that differ from other ECUs
- 4. The stages
- 5. Stage by stage
- 6. Red flags in a project
- 7. Job file

The agent reads the project, logs and client folder, explains, calculates and proposes; the tuner connects the client,
applies, drives and decides. Enter at the engine's current stage, but check the "done" line of every earlier stage.
Nothing in this skill was tested on an ECU, and log reading is untested against a real file ([logging.md](logging.md)
section 1). Order of work inside the ECU: [control-logic.md](control-logic.md). Symptom to cause:
[log-diagnosis.md](log-diagnosis.md), [log-diagnosis-start.md](log-diagnosis-start.md).

## 1. Rules for every iteration

1. **One question per log.** Agree channels and rates before recording. Rates are set per channel (Logged Channels,
   F8) and serve both USB and PC logging [pdf: guide p73]; a channel without a rate is not in the log. The client
   refuses a rate that does not fit the bandwidth and takes none from other channels [pdf: guide p74].
2. **One subject per change set**: fuel or spark or idle or boost.
3. **Judge the data first**: `emupro_log.py info`, `channels`, `events`. Read every state and source channel through
   its paramlist ([log-channels.md](log-channels.md) section 4), never as a plain number. Lambda samples with
   `sensors/lambdaN/diagnostics` not 2 "OK" carry the fail-safe 0.980, not a mixture [help: sensors#lambda0/failSafe]
   [enum: eLambdaDiagnostics].
4. **Match log and project**: `emupro_log.py match`; each belongs to one definition version ([logging.md](logging.md) section 10).
5. **Causes before cells**: sensor scaling, injector data, fuel pressure model and trigger before any table.
6. **Small steps** [assumed]: VE 10 % per pass (the VE Tuner's "Apply selection 50%" sets the mean of current and
   proposed [pdf: howto-ve p3]), spark 1 to 2 deg, boost target 10 to 20 kPa, PID gains 20 to 30 %.
7. **The way back.** An edit made while connected acts at once but lives in a volatile copy; Make permanent (F2)
   writes the ECU flash and a file in `MyDocuments/EMU_PRO/<DeviceName>/QuickSave`; Save project writes only the PC
   file [pdf: guide p8, p20]. ECU RAM, ECU flash and the file can all differ. The long term trim table and the meters
   live in the ECU only [help: fuel#fuel] [pdf: guide p14]. Save what the ECU holds as a numbered file before each
   session (`car_012_ve-cruise.emupro`) and name the go-back file in every proposal.
8. **Red flags beat progress** (section 6).

Applying a change:
- A few cells: the tuner types them while connected, checks the result, presses F2.
- Larger: write a changes file, `emupro_project.py apply` writes a NEW project, `diff` shows it in displayed units.
  The tuner opens NEW and sends it with Restart project (F5), which sends the whole project and re-initialises all
  strategies [pdf: guide p10, p82], then F2. That this replaces the ECU project as intended is [assumed]
  ([control-logic.md](control-logic.md) section 5): read one changed value back after the restart.
- Trigger-scope settings carry `initMask="trigger"`; change them with the engine stopped [assumed]
  ([control-logic.md](control-logic.md) section 3).
- A password-protected project is encrypted on disk and the scripts cannot read it [pdf: howto-password p2].

Proposal: **Finding** (channel ids, time range, sample count, CSV export settings); **Change** (ids, displayed units);
**Why on this ECU** (mechanism, citation); **Confidence and what proves it wrong**; **Check first** (option numbers
via `emupro_project.py explain`, any [assumed] sign); **Next log** (channels, rates, abort condition); **Go back to**.

## 2. Intake: what to collect first

- **Project** `.emupro` (a zip holding one XML) and `emupro_project.py info`: client and family version, `variant`
  8 or 16, enabled functions ([project-file.md](project-file.md) sections 2, 12). An inherited project: `check`,
  `origin` (nearest shipped base map), then `diff` against that map to see what the last tuner changed.
- **Client folder** (the one holding `Xml/PRO`), passed as `--client DIR`; the scripts pick the definition of the
  project's own version ([sources.md](sources.md)).
- **Logs**: `.emuprolog` from the USB drive or PC logging, read here as CSV exported by Data Master or the client.
  Ask how it was exported (frequency "Same as channel" or fixed, separator) [pdf: datamaster p41]
  ([logging.md](logging.md) sections 8, 9).
- **Hardware**: PRO-8 or PRO-16 and its pin limits ([hardware.md](hardware.md) section 1); add-ons: GDI Driver (its
  profile lives in the driver, set in Light Client [pdf: howto-gdi p10-p11]), CAN Dual H-Bridge (DBW output 102 or
  EWG), Lambda to CAN (lambda source 43 through a receive channel), wheel speed, GPS, switch board, PMU or ADU
  ([shared-can-modules.md](shared-can-modules.md), [shared-pmu-adu.md](shared-pmu-adu.md)). The Diesel Driver has no
  settings in client 261.5 ([gdi.md](gdi.md) section 15).
- **Engine facts and who said so** (measured, data sheet, guessed): cylinders, firing order, bore, trigger wheel and
  cam, injectors (flow at which pressure, dead time source), fuel, regulator type (port to MAP, to baro, returnless),
  sensor part numbers, coils (with or without igniter), throttle body, VVT type, turbo and wastegate, gearbox.
- **Hard limits** agreed with the owner: rpm, boost kPa absolute, lambda at load, oil pressure, EGT.
- **Logging ready before the first crank**: real time clock set (Devices / Set Real Time Clock) [pdf: howto-usblog p6],
  FAT32 drive of 8 to 32 GB, `logger/flashDrive/state` 6 "Saving" [pdf: howto-usblog p7-p9] [enum: eFlashDriveState].

## 3. Defaults and habits that differ from other ECUs

- **Rev limit of a new project**: hard fuel cut at 4000 rpm (`engine/rpmLimiter/hardFuelCutTarget`, no enable
  switch), while the soft target defaults to 5000 rpm warm and its cut, retard and DBW tables to 0 %, 0 deg and
  100 %: the only rev limit is a full fuel cut at 4000 rpm [def: engine/rpmLimiter] ([protection.md](protection.md) section 3).
- **Rev limiter error sign**: the help writes error = target - RPM [help: engine#rpmLimiter/error]; the definition
  range of `minError` and the base map tables read as RPM - target. A contradiction, not settled: before shaping any
  limiter table, log `engine/rpmLimiter/error` and see whether it turns positive or negative when `engine/rpm`
  passes `engine/rpmLimiter/target` ([protection.md](protection.md) section 3).
- **Overboost protection is on by default** (`boost/protectEnable` 1): fuel cut above 250.0 kPa absolute MAP or
  50.0 kPa g above target, after 200 ms, held 200 ms; it stays enabled with `boost/mode` 0, where the client hides the
  group, and whether it acts then is not documented [def: boost/protectEnable] [def: boost] ([boost.md](boost.md) section 7).
- **Knock action responses are live once enabled**: `knock/action/enable` (default 0) shows fuel (1.0 %/% up to
  10.0 %) and boost target (-2.0 %/% down to -30.0 %) responses with no enable of their own [def: knock/action];
  a rate of 0 disables one [assumed] ([knock.md](knock.md) section 5).
- **Engine protections are off by default**: oil pressure, lambda guard and injector duty
  (`engine/protection/*Enable` 0) [def: engine/protection]. There is no EGT, coolant, fuel pressure or over-voltage cut
  ([protection.md](protection.md) sections 6, 10). Overrun cut and short term trim are off too [def: overrun/enable]
  [def: fuel/shortTermTrim/enable]; idle control is on, its air flow control off [def: idle/enable] [def: idle/airFlow/enable].
- **Fail-safe values look like readings**: CLT and IAT 20.0 °C, MAP 100.0 kPa, lambda 0.980 (also during sensor
  warm-up), fuel pressure 300 kPa g, ethanol 85.0 %; an unconfigured sensor reports its fail-safe, not zero
  [help: sensors#clt/failSafe] [def: sensors] ([sensors.md](sensors.md) section 8).
- **Gasoline means 5 % ethanol** by default (`fuel/rail1/ethanolContent`) [def: fuel/rail1/ethanolContent].
- **Table axes belong to each table**: any table can be scalar, 2D, 3D or 4D with any channel on any axis, and the
  edge value holds outside the axis [pdf: guide p23-p25]. Read the axes from the project: the B48 map puts efficiency
  load on the ignition X axis [maps: BMW B48B20A Gen 1].
- **Two load types**: efficiency load (VE, lambda target) defaults to 0 "MAP / Standard pressure", ignition load to
  3 "Air mass / Standard mass" [def: engine/efficiencyLoadType] [def: engine/ignitionLoadType].
- **Cuts do not add**: every strategy asking for a cylinder cut is a candidate; the highest request wins and names the
  source [help: engine#cylinderCutCandidates].
- **Pressure references**: `sensors/map` is kPa absolute; boost targets, `boost/pressure` and the overboost relative
  limit are kPa g; the overboost MAP limit is absolute ([boost.md](boost.md) section 2).
- **Log rates**: definition defaults include `engine/rpm` 50 Hz, `sensors/map` and lambda 25 Hz, most states 10 Hz,
  protection states 5 Hz [def: engine/rpm]; the shipped default preset logs `knock/detectedCylinders` at 1 Hz and
  knock levels at 5 Hz [client: Resources/LogPresets/default.emuprologpreset]. Maximum 500 Hz per channel; logging
  starts by itself when a drive is detected [pdf: howto-usblog p2, p6].

## 4. The stages

| Stage | Purpose | Scripts |
| --- | --- | --- |
| 0 Intake | Files, versions, facts, limits | `project info`, `project origin` |
| 1 Project | Base map or new project | `basemap list/rank/show`, `project check` |
| 2 Pins | Every function on the right pin, outputs tested | `project pins` |
| 3 Sensors | Every input believable | `log stats`, `log clipped` |
| 4 Pedal, throttle | APS and DBW calibrated | `log show` |
| 5 Trigger | Sync and base timing, fuel off | `log events` |
| 6 Fuel basics | Injectors, pressure model, GDI pump | `project explain` |
| 7 Start | Cranking, first start, warm-up | `log events` |
| 8 Idle | Stable warm idle, overrun | `log show` |
| 9 VVT | Cams follow target | `log stats` |
| 10 VE | Lambda meets target open loop | `log ve`, `project apply` |
| 11 Lambda | Target table, trims | `log stats` |
| 12 Spark, knock | Timing, knock detection, action | `log events` |
| 13 Protection | Limits set and seen working | `log events` |
| 14 Boost | Target held at load | `log clipped`, `log stats` |
| 15 Motorsport | Launch, ALS, pit, rolling launch, nitrous, traction | `log events` |
| 16 Gearbox | Shift cut, blip, RPM matching | `log show` |
| 17 Hand-over | Review, logging set-up, files | `project check/diff`, `can conflicts` |

`project` is `scripts/emupro_project.py`, `log` is `emupro_log.py`, `basemap` is `emupro_basemap.py`, `can` is
`emupro_can.py`; exact usage in SKILL.md. Order notes: pedal and throttle come before the first start because an APS
or TPS error with the default behaviour 0 "Disable DBW and fuel cut" stops the engine [def: dbw/apsTpsErrorBehaviour];
VVT comes before VE because cam position changes airflow [assumed]; protections come before boost and load.

## 5. Stage by stage

### 0. Intake
- Section 2. Done: versions, variant and facts listed with their source, unknowns as unknown; limits agreed; logging works.

### 1. Project: base map or new project
- Set: `emupro_basemap.py list`, `rank` with the engine facts, `show` for the description. A base map is one car's
  settings, not a recommendation ([base-map.md](base-map.md) section 1). In Connected mode, Load base map programs the
  project and firmware into the ECU and the ticked peripherals (GDI Driver, Gateway Lite); Offline only opens it; kits
  ask for options that add part files [pdf: guide p164-p165]. New project offline: File / Change target device, PRO-8
  or PRO-16 [pdf: guide p8]. Map firmware can predate 261.5 (S54B32: 216.6) ([sources.md](sources.md)).
- Done: `emupro_project.py check` clean or each item explained; project `variant` equals the ECU.

### 2. Pins and outputs
- Set: Tools / Assigned outputs and Assigned inputs against the harness [pdf: guide p167]; `emupro_project.py pins`.
  PRO-16 shared pins: Ignition 11/12 = H-bridge 4A/4B, Digital 9/10 = Analog 19/20 [pdf: pinout16 p7]; crank only on
  Digital 1, MAP only on Analog 1 ([pinouts.md](pinouts.md)). DBW, dual-solenoid VVT, EWG and an idle stepper share the
  3 (PRO-8) or 4 (PRO-16) H-bridges ([dbw.md](dbw.md) section 1). Set coil type (Active or Passive) before any coil is
  plugged in; Ignition 11 and 12 drive active coils only [pdf: pinout16 p3].
- Tools / Test outputs, with per-cylinder sequences for injectors and coils [pdf: guide p10].
- Done: no pin used twice; every injector and coil answers on its own cylinder.

### 3. Sensors
- Set: wizards for temperature and pressure tables, with the pull-up value of the input used [pdf: guide p26-p27];
  gauge or absolute per sensor; valid voltage windows; fail-safes ([sensors.md](sensors.md)). Lambda sources, heater
  outputs, `sensors/cylinderLambda` ([lambda.md](lambda.md) sections 1-4). Fuel pressure sensor and regulator settings
  ([fuel.md](fuel.md) section 6). Gear, wheel speed and clutch inputs when used ([drivetrain.md](drivetrain.md)).
- Log key-on, engine off, 60 s: `sensors/map` equals `sensors/baroPress` and the day's pressure; `sensors/clt` and
  `sensors/iat` equal ambient on a cold engine; `sensors/oilPress` near 0 kPa g; `ecu/batteryVoltage` matches a meter;
  every `.../diagnostics` 1 "OK" [enum: eSensorDiagnostics], lambda 2, switches 0 "In use" [enum: eSwitchDiagnostics].
- Done: no channel sitting on its fail-safe constant, no diagnostics below 0.

### 4. Pedal and throttle (DBW cars)
- Set: Throttles type DBW; Main and Check inputs; Output, Output frequency (OEM value), H-bridge current limit and
  Deadband before the DBW Tuner [help: dbw#throttles0/deadband] [pdf: howto-dbw p2-p3]; APS Tuner [pdf: howto-aps p4];
  DBW Tuner [pdf: howto-dbw p4]. The DBW Tuner resets Disable when no RPM: set it again [pdf: howto-dbw p5]. External Dual
  H-Bridge: EMU PRO default Input ID 0x773 against the module's 0x774 ([dbw.md](dbw.md) section 1).
- Log: `sensors/aps`, `sensors/aps/diagnostics`, `sensors/tps1`, `dbw/target`, `dbw/throttles1/posError`,
  `dbw/throttles1/dc`, `dbw/errorFlags`, `resources/hbridges1/state`.
- Done: pedal sweep with diagnostics 1 "OK" throughout, `dbw/errorFlags` 0, posError inside the deadband during holds.
  Pedal translation and rate tables are drivability work for stage 8 onward ([dbw.md](dbw.md) section 7).

### 5. Trigger and base timing (cranking, fuel off)
- Enter: stages 2 and 3 done; injectors unplugged; battery charger on.
- Set: input resource (type, pull, filter), pattern, teeth count, secondary pattern, First TDC angle from the engine
  geometry ([trigger.md](trigger.md) sections 2-5). Record a Scope while cranking [pdf: guide p39-p40].
- Timing: Ignition lock (`ignition/angle/lock`, Lock value default 10.0 °BTDC) and a strobe at cranking and idle;
  adjust `trigger/firstTdcAngle` until the strobe reads the lock value [help: ignition#angle/lock]. Which way a change
  moves the spark is [assumed]: test with a 1.0 deg step ([trigger.md](trigger.md) sections 5, 10). A strobe cannot
  see a 360 deg error; Invert engine phase fixes it.
- Log at 50 Hz or more: `trigger/syncState`, `trigger/syncLostCount`, `trigger/primary/rejectedSpikes`,
  `trigger/secondary/syncs`, `trigger/secondary/syncFullCycleTooth`, `engine/rpm`, `engine/state`,
  `ignition/coils/dwellTime/errorMax`.
- Done: `trigger/syncState` 5 "Synced" while cranking, `syncLostCount` flat, sync tooth away from the gap, strobe
  equal to the lock value at two speeds, lock off afterwards (`ignition/angle/source` never 6 "Ignition lock").

### 6. Injectors, fuel basics, GDI
- Set: rails, fuel type and ethanol content, injector type, reference flow and pressure, dead time (battery voltage x
  differential pressure), short pulse adder, regulator model, outputs per cylinder, injection angle, load types
  ([fuel.md](fuel.md) sections 2-8; injector swap: "Changing injectors" in section 5). GDI in the vendor order: wiring, Light Client, ECU sensors, measured pump data,
  then tuning [pdf: howto-gdi p6]; Rail 1 type, injector type 2, pump system type, displacement, delivery angle table,
  first lobe TDC offset, pressure max, cranking behaviour ([gdi.md](gdi.md) sections 5-12).
- Log: `fuel/rail1/injDiffPressure` against `sensors/map` and `sensors/fuelPress` with the pump primed. GDI:
  `sensors/fuelHighPress1`, `fuel/rail1/highPressTarget`, `.../highPressTarget/error1`, `.../highPressPump/control1/source`.
- Done: `injDiffPressure` equals the measured rail-to-manifold difference at idle and key-on (the regulator model is
  [assumed], [fuel.md](fuel.md) section 6); GDI pump dead time found by the zero-delivery test [pdf: howto-gdi p35-p36].

### 7. Cranking and first start
- Enter: stages 2 to 6 done; rev limits set for the first start (the hard cut default is 4000 rpm); one person on
  oil pressure and leaks.
- Set: `cranking/engineRpmMax` (500 rpm), `cranking/volumetricEff` (TPS axis), `cranking/lambdaTarget`,
  `cranking/fuelVolumeCorr` (revolutions after delay x CLT), `cranking/ignitionAngle`, prime pulse,
  `cranking/fuelCutAcceleratorMin` (90 %, flood clear), start delay, `cranking/idleAirFlow`, after-start and warm-up
  ([fuel-start.md](fuel-start.md) sections 1-4, [idle.md](idle.md) section 7). GDI: cranking behaviour "Build pressure
  min" and its timeout ([gdi.md](gdi.md) section 11).
- Log from key-on: `engine/state`, `cranking/state`, `trigger/syncState`, `engine/rpm`, `fuel/corrections/source`,
  `fuel/cutSource`, `fuel/volume`, `fuel/rail1/injPulseWidthAvg`, `sensors/lambda1` and diagnostics, `sensors/clt`,
  `ecu/batteryVoltage`, `sensors/oilPress`, `idle/state`.
- Done: starts and runs on its own; oil pressure within seconds; timing checked again with the lock; no sync loss.
  No start: [log-diagnosis-start.md](log-diagnosis-start.md).

### 8. Idle
- Set: target table, ignition Max, Target and Min with their PID (the main, fast loop), air flow base (feed-forward),
  actuator, air flow PID, which works towards the ignition Target angle, not RPM [help: idle#idle]
  [help: idle#airFlow/pid] ([idle.md](idle.md)). Overrun thresholds against the idle target
  ([fuel-start.md](fuel-start.md) section 6).
- Log: `idle/state`, `idle/target`, `engine/rpm`, `idle/ignition/angle`, `idle/ignition/pid/output`, `idle/airFlow`,
  `idle/airFlow/pid/output`, `overrun/state`, `ignition/angle/source`.
- Done: state 5 or 6 (closed loop) held 60 s without flipping to 9 or 10 [enum: eIdleState]; idle angle near Target
  with room to Max; air flow integral away from its limits [assumed thresholds].

### 9. VVT
- Set: cam counts, inputs and edges, actuator type and outputs, frequency, duty range; VVT Tuner with the engine warm
  at 2000 rpm or more. It drives the full phaser range, so do not run it on an engine where some cam positions can hit the
  valves [pdf: howto-vvt p5]. Then the target tables in °ADV, exhaust normally negative ([vvt.md](vvt.md) sections 3-7).
  Alternative: hold the cams fixed through stages 10 to 12 and tune VVT afterwards, then repeat VE [assumed].
- Log at 100 Hz or more: per cam `position`, target, target `source`, `solenoid/dutyCycle`, PID terms [pdf: howto-vvt p6].
- Done: steps of 5 and 25 (or -5 and -25) settle in about 200 to 300 ms without significant overshoot
  [pdf: howto-vvt p6]; position near 0 at rest.

### 10. VE
- Enter: injector data, pressure model and fuel settled; lambda target table built first [pdf: howto-ve p2]; long term
  trim applied or cleared [pdf: guide p129]; lambda sweep off; engine warm.
- Way 1, VE Tuner in the client: steady data, its channel list in the log, short term trim correction at 25 Hz or
  more when the trim runs [pdf: howto-ve p6, p8] ([lambda.md](lambda.md) section 10).
- Way 2, `emupro_log.py ve`: uses the correction in [lambda.md](lambda.md) section 11, whose fuel equation is not
  published, so the whole derivation is [assumed]. Before trusting it run the two tests there: a 5 % richer target cell
  with trims off must move `fuel/volume` by 1/1.05, and the short term trim sign ([lambda.md](lambda.md) section 6).
- Log: `engine/rpm`, `engine/efficiencyLoad`, `engine/volumetricEff` (or `bank1`/`bank2`), `fuel/lambdaTarget`,
  `sensors/lambda1` and diagnostics, `fuel/shortTermTrim/state1`, `correction1`, `fuel/film/state`,
  `engine/cylinderCut`, `fuel/cutSource`, `fuel/corrections/source`, `sensors/clt`.
- Done: lambda within about ±0.03 of `fuel/lambdaTarget` in the cells used with the trim near 0 [assumed thresholds];
  smooth table. A cell asking for more than 20 % points to injector or pressure data, not VE [assumed].

### 11. Lambda target and trims
- Set: `fuel/lambdaTarget/base`, corrections (CLT, charge and EGT can only enrich), Minimum table; short term trim
  windows, `lambdaDelay` over exhaust mass flow, gains and clamp (±10 % default); long term trim only after VE
  ([lambda.md](lambda.md) sections 5-7).
- Log: `fuel/lambdaTarget`, `fuel/lambdaTarget/correctionsSource`, `fuel/shortTermTrim/state1`, `correction1`,
  `fuel/shortTermTrim/lambdaTarget`, `sensors/lambda1`, `engine/exhaustMassFlow`.
- Done: steady samples mostly in trim states 1 to 3, rarely 4 "Maximum trim" or 5 "Minimum trim"
  [enum: eShortTermFuelTrimState]; no trim oscillation at idle flow.

### 12. Ignition and knock
- Best timing needs a dyno or a torque comparison; a log alone cannot find it. Say so.
- Set: base table (by default X ignition load, Y RPM; check the project's axes), CLT, charge temperature and custom
  corrections, limits, dwell ([ignition.md](ignition.md) sections 4-8). Knock: assignment, frequency index from the
  bore, gain, window, integrator, threshold above the knock-free signal, action last; the vendor gives no step-by-step
  method, so the sequence in [knock.md](knock.md) section 7 is [assumed].
- Log: `ignition/angle`, `ignition/angle/source`, `ignition/corrections/angle`, `ignition/corrections/source`,
  `ignition/angle/cylinder1`.., knock signal per cylinder at 50 Hz or more, `knock/levelCylinder1`..,
  `knock/detectedCylinders` (raise it from the 1 Hz default), `knock/action/retardCylinder1`.., `ecu/knockChipState`.
- Done: knock-free signal under threshold with margin everywhere visited; a controlled event shows level and detection.

### 13. Protection
- Set: soft limiter tables only after a log has shown the error sign; hard fuel cut above the soft target; oil
  pressure minimum against logged hot idle pressure; lambda guard; injector duty with `injDcMax` below 100 %; overboost
  limits inside the MAP sensor range; check light sources; DBW brake check; GDI pressure max under the relief valve
  ([protection.md](protection.md), [gdi.md](gdi.md) section 11).
- Prove each: raise or lower a threshold into reach, log its state, restore it.
- Log: `engine/rpmLimiter/state`, `error`, `target`, `engine/cylinderCut`, `cylinderCutSource`, `cylinderCutCandidates`,
  `fuel/cutSource`, `engine/protection/*State`, `boost/protectLimitState`.
- Done: every enabled protection seen active in a log with its own source number or bit.

### 14. Boost
- Set: mode, pressure reference (Standard pressure default), targets in kPa g, activation Min (30.0 kPa g default,
  set a bit under the spring pressure), feed-forward base table, then the PID (off by default), response delay; EWG
  position sensor and loop ([boost.md](boost.md) sections 2-6).
- Log: `boost/state`, `boost/pressure`, `boost/pressure/predicted`, `boost/target/pressure`, `boost/control`,
  `boost/control/pressure/pidOutput`, the actuator duty, `sensors/map`, `boost/protectLimitState`. The
  `sequential_gearbox` preset logs only boost pressure and target, at 1 Hz, and no boost state
  [client: Resources/LogPresets/sequential_gearbox.emuprologpreset].
- Done: `boost/state` 3 "Active - PID, pressure based" on target with the PID output off its limits; MAP under the
  sensor ceiling; then lambda and spark in the new cells, `fuel/rail1/injDutyCycleMax` inside the injector's range.

### 15. Motorsport functions
- One at a time; read the strategy's state channel first: negative = blocked with its reason ([motorsport.md](motorsport.md)
  section 1, [traction.md](traction.md) section 7). Defaults that surprise: launch `maxVss` 5.0 km/h,
  `useLCSwitch` 1, `deactivateWhenNoClutch` 1 [def: sport/launchControl]; traction torque reduction tables all 0
  [def: tractionCtrl/torqueReduction].
- Log: the state channel, `engine/cylinderCut`, `cylinderCutSource`, `cylinderCutCandidates`,
  `ignition/angle/source`, the strategy's cut, ignition and DBW channels, `tractionCtrl/torqueReduction` and slip.
- Done: each strategy activates when the driver expects, the winning cut source is the expected one, exit is clean.

### 16. Gearbox
- Set: type, gear sensor calibration, load detection, stage tables, torque reduction tables (all 0 by default),
  blip, RPM matching ([gearshift.md](gearshift.md) sections 2-10, [drivetrain.md](drivetrain.md) section 1).
- Log `drivetrain/gearbox/state` at 100 Hz or more, better 250 to 500 Hz [help: drivetrain#gearbox/state], with
  `sensors/gear/gearPos` and its voltage, `drivetrain/gearbox/torqueReduction`, `rpmMatchingState`, `engine/cylinderCutSource`.
- Done: shifts run through their stages with no rejected or limp state; gear diagnostics 1 "OK".

### 17. Hand-over and logging set-up
- `emupro_project.py check`, then `diff` against the first project, reviewed with the tuner; `emupro_can.py conflicts`.
- F2 and Save project; keep firmware and client version, the Light Client file of a GDI Driver and baseline logs
  (cold start, idle, cruise, pull) together.
- Logging: Enable channel `one`; file length longer than a session part (default 60 min); a Custom profile only with
  its column filled; reasons and states at 10 Hz or more; `engine/rpm` and MAP at 25 Hz or more; drive grade A or B in
  the status bar [pdf: howto-usblog p9] ([logging.md](logging.md) sections 3, 6).
- Password only by agreement: no vendor backdoor [pdf: howto-password p4].

## 6. Red flags in a project

The review list. One line each: what, id, file that explains it. Ranked within each group.

Project and versions:
- Read with the wrong definition: check `version` and `family` first ([project-file.md](project-file.md) section 12).
- Raw value read without its divider, or a divider below 1 applied the wrong way (`pressureMax` raw 150 = 300 bar)
  ([project-file.md](project-file.md) section 4).
- Table read with the definition's axes instead of the project's `<x channel>` ([project-file.md](project-file.md) section 5).
- A setting judged while its mode switch hides it: hidden values are still stored ([control-logic.md](control-logic.md) section 12).
- `hardware="PRO16"` options (Injector 9-16, Auxiliary 13-16, Ignition values 9, 10, 55, 56, H-bridge 4, Digital 9-10)
  in a `variant="8"` project ([pinouts.md](pinouts.md)).
- Manifest `variants` and project `variant` disagree (B48, B58 maps) ([project-file.md](project-file.md) section 10).
- Changes never made permanent: QuickSave or ECU differ from the file ([control-logic.md](control-logic.md) section 3).

Pins and hardware:
- A pin used twice; Ignition 11/12 with H-bridge 4A/4B; Digital 9/10 with Analog 19/20 ([pinouts.md](pinouts.md)).
- One H-bridge for DBW and VVT, EWG or stepper; current limit under the load ([dbw.md](dbw.md) section 1).
- PWM on an H-bridge A output; auxiliary above 2000 Hz; H-bridge above 8000 Hz ([hardware.md](hardware.md)).

Trigger and ignition:
- `trigger/firstTdcAngle` 0 or copied, with no strobe date in the job file ([trigger.md](trigger.md) section 10).
- `ignition/angle/lock` 1 left from the bench ([ignition.md](ignition.md) section 8).
- `ignition/coils/controlMethod` 0 "Sequential" with `trigger/secondary/pattern` 0 ([ignition.md](ignition.md) section 3).
- Hall input with `pullupdn` 0 and no external pull-up; VR with "Pullup 1K" ([trigger.md](trigger.md) section 2).
- N+1 teeth count including the extra tooth; Multitooth without a secondary ([trigger.md](trigger.md) section 3).
- `ignition/coils/type` against the coils; Ignition 11/12 "Passive" ([ignition.md](ignition.md) section 3).
- Coil assignment in firing order while wired output n to cylinder n ([ignition.md](ignition.md) section 3).
- `ignition/angle/limitMax` below the highest cell plus corrections: clipped table ([ignition.md](ignition.md) section 8).
- Ignition load type changed after the base table was tuned ([ignition.md](ignition.md) section 5).

Fuel, start and overrun:
- `engine/rpmLimiter/hardFuelCutTarget` 4000 on an engine that revs higher ([fuel-start.md](fuel-start.md) section 7).
- `fuel/rail1/fuelType` Gasoline with `ethanolContent` 5 % on pump gasoline or E85 without a sensor; flex fail-safe
  85 % on a gasoline car ([fuel.md](fuel.md) section 4).
- Returnless system with `pressRegulatorWithRefPort` 1 and reference MAP [assumed model] ([fuel.md](fuel.md) section 6).
- `injSetup/refPressure` not the pressure the flow was measured at; dead time flat at the 1.000 ms default
  ([fuel.md](fuel.md) section 5).
- `injOutputs` duplicated or "None"; injector type against impedance ([fuel.md](fuel.md) section 5).
- `engine/efficiencyLoadType` 3 without `sensors/maf` ([fuel.md](fuel.md) section 2).
- `injDutyCycleMax` near 100 % with `injDcEnable` 0 or `injDcMax` 100 % ([fuel.md](fuel.md) section 10).
- `cranking/engineRpmMax` above the lowest stable idle; `fuelCutAcceleratorMin` at or below the pedal used to start
  ([fuel-start.md](fuel-start.md) section 1).
- After-start or warm-up whose last column is not 0: held for ever ([fuel-start.md](fuel-start.md) section 4).
- Overrun "Absolute" threshold below hot idle plus hysteresis ([fuel-start.md](fuel-start.md) section 6).

Direct injection:
- `injSetup/type` not 2 on a DI rail; `injectionAngle/controlMethod` 1 on DI ([gdi.md](gdi.md) sections 6, 7).
- `longInjectionBehavior` 1 while "Direct injection too long" shows in the log: lean ([gdi.md](gdi.md) section 7).
- Delivery angle table at the default curve; `firstLobeTdcAngleOffset` measured from the missing tooth ([gdi.md](gdi.md) section 9).
- `pressureMax` under the highest target cell or within 10 bar of the relief valve ([gdi.md](gdi.md) section 11).
- Paired injectors on one high side less than 360 deg apart ([gdi.md](gdi.md) section 2).

Lambda and trims:
- Analog lambda with the flat 1.00 calibration; CAN lambda without error and warm-up channels ([lambda.md](lambda.md) section 3).
- `sensors/cylinderLambda` "None" for some cylinders; lambda banks unlike VE banks ([lambda.md](lambda.md) section 4).
- `lambdaDelay` flat 500 ms on a wide exhaust flow range ([lambda.md](lambda.md) section 6).
- Long term trim or lambda sweep on during VE work ([lambda.md](lambda.md) sections 7, 8).
- Lambda target Minimum above the richest base cell ([lambda.md](lambda.md) section 5).

Idle and DBW:
- Air flow enabled with actuator None (state -2); DBW blend point at or below DBW target max ([idle.md](idle.md) section 9).
- Idle ignition Target near Max: no torque reserve ([idle.md](idle.md) section 9).
- `tpsLimpVoltage` 5.0 and PID gains 0: the DBW Tuner never ran ([dbw.md](dbw.md) section 8).
- Main and Check on one input; check error tolerance raised to hide a mismatch ([dbw.md](dbw.md) section 11).
- Brake check off with no other overlap protection ([dbw.md](dbw.md) section 9).

VVT:
- Gains 0 or tooth angles at the 10.0 default: the tuner never ran ([vvt.md](vvt.md) section 12).
- Exhaust targets positive on a retarding phaser; targets beyond the measured range ([vvt.md](vvt.md) section 3).
- Start tooth 0 where a cam tooth crosses the sync gap; moving average hiding spikes ([vvt.md](vvt.md) section 2).

Knock:
- `knock/enable` 1 with `detection/sensorInputs` "None" for a cylinder ([knock.md](knock.md) section 3).
- Frequency or gain stored as a value instead of the paramlist index (7 is 1.57 kHz) ([knock.md](knock.md) section 3).
- Threshold flat over RPM while the signal rises ([knock.md](knock.md) section 7).
- Action on with default fuel and boost responses nobody meant ([knock.md](knock.md) section 5).
- `ignTrimRestoreRate` tiny with a high trim limit: retard stays for hundreds of revolutions ([knock.md](knock.md) section 5).

Boost and protections:
- Boost targets written in absolute kPa; overboost `protectMAPLimit` written as gauge or above the MAP sensor range
  ([boost.md](boost.md) sections 2, 7).
- Control Min pressure above the wastegate spring pressure; PID on with a flat base table ([boost.md](boost.md) section 4).
- Soft limiter tables at default, or shaped for the other error sign ([protection.md](protection.md) section 3).
- `oilPressMin` left at 200/200/300 kPa on an engine idling below 200 kPa; oil sensor unconfigured (state -2)
  ([protection.md](protection.md) section 4).
- Lambda guard with one `lambdaGuardErrorMax` for all loads; blind during any cut ([protection.md](protection.md) section 4).
- `checkLightKnock` 0 and no custom check light channel ([protection.md](protection.md) section 8).

Motorsport, traction, gearbox:
- Launch with `useLCSwitch` 1 and no source on `switches/launchControlActivation` (state -2) ([motorsport.md](motorsport.md)).
- Launch or ALS `ignAngle` written as a relative retard: it is absolute °BTDC ([motorsport.md](motorsport.md) section 1).
- ALS `activationBelowAPS` at or above `armingAboveAPS` ([motorsport.md](motorsport.md) section 3).
- Traction `driveType` wrong for the car; torque reduction tables all 0 ([traction.md](traction.md)).
- Gearbox type 1 with load cell source 0: never leaves Idle ([gearshift.md](gearshift.md) section 2).
- In-gear voltages at the definition defaults ([drivetrain.md](drivetrain.md) section 1).
- `downMaxRPM` 4000 on a high-revving engine ([gearshift.md](gearshift.md) section 7).
- Speed sensor `ratio` left at 1.000 km/h/Hz ([drivetrain.md](drivetrain.md) section 3).

Sensors, CAN, logging, user logic:
- Gauge sensor set as absolute or the reverse; pull-up value not the input's ([sensors.md](sensors.md) sections 2, 4).
- Pressure table typed in bar into a kPa table ([sensors.md](sensors.md)).
- One CAN ID used twice (Shiftec gear 0x770 and Dual H-Bridge 0x770); a user ID in 0x012-0x017 or 0x032-0x035 on CAN1
  ([can.md](can.md)).
- GDI Driver base ID in the driver unlike `sentOverCAN/canDriverOutBaseId` (B48 map 0x7F0) ([can.md](can.md)).
- A receive channel with `holdPrevious` 1 feeding a protection or logic ([outputs-custom.md](outputs-custom.md)).
- `engine/rpm` or `sensors/map` rate below 25 Hz; Enable channel not `one` ([logging.md](logging.md) section 12).
- Duties or thresholds typed as shown values where the file holds raw (fuel pump `dcMax` 190 = 95 %)
  ([outputs-custom.md](outputs-custom.md)).

## 7. Job file

Keep `tuning-journal.txt` next to the user's projects so another session can continue. Update it each iteration. Keep
owner names, plates, VINs and ECU serial numbers out of it.

```
# <project>
ECU: PRO-8/PRO-16 | firmware | client | project version/family | add-ons (GDI Driver fw, Light Client file)
Base map / origin:
Engine facts (who said so): cylinders, firing order, bore, trigger and cam, injectors (flow @ pressure, dead time
  source), fuel and ethanol, regulator type, coils, throttle body, VVT, turbo, gearbox
Limits agreed: rpm, boost kPa abs, lambda at load, oil pressure min, EGT
Verified on the engine: strobe (date, lock value, rpm), rev limiter error sign seen in log (date, sign),
  STT sign test, MAP = baro key-on, fuel pressure, knock event seen (date)
Open [assumed] items still untested:
Current stage:
| # | File | Change (ids) | Why | Log that proved it | Result | Next |
```
