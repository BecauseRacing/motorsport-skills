# EMU Black: tuning workflow, red flags in a project

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [tuning-workflow.md](tuning-workflow.md); the sections below were moved here unchanged.

## 1. Red flags in a project

The review list, for a `.emub3` unless marked. One line each: condition, names, file that explains it.

Project and versions:
- Read with the wrong definition (`version` not matched) or raw values read without divider and offset
  ([project-file.md](project-file.md) "Values: raw, divider, offset, radix" and
  [project-file-definition.md](project-file-definition.md) "Versions: which definition, 1.0 and 0.000").
- V3 project whose V2-era settings were never reviewed after import: overrun off, rev limiter tables 15000
  ([migration-v2-v3.md](migration-v2-v3.md) "Review checklist for a migrated project").

Fuel:
- `injectorsSize` (cc/min) not equal to the flow the user gives for the fitted injectors: compare it with the
  datasheet value the user names; the skill holds no injector data, so never guess a flow [def: injectorsSize]
  ([fuel.md](fuel.md) "Engine, injectors and dead time").
- Boosted engine with the load axes ending near atmospheric pressure: `mapBins` (VE and ignition tables) and
  `mapBinsL8` (lambda target tables) end at 105 and 110 kPa in the Audi base map [maps: AUDIA3_R32_BUB_FW_3_057_V1;
  def: veTable, ignTable, lambdaTable]. What the ECU uses above the last bin is not documented (hold the last column
  is [assumed]; a log at boost of VE, Ign. angle and Lambda target against the last column settles it)
  ([fuel.md](fuel.md) "VE and lambda target tables").
- `engineDisplacement` 2000, `injectorsSize` 240, `fuelRailBasepressure` 350 untouched on an engine that is not that
  ([fuel.md](fuel.md) "Engine, injectors and dead time").
- `fuelRailType` 0 "MAP referenced" on a returnless system; a "+ fuel pressure sensor" type with no fuel pressure
  sensor assigned ([fuel.md](fuel.md) "Regulator, effective pressure, DFPR, fuel composition").
- `fuelComposition` fixed with `ethanolContentPercent` at the 5 % default on E0 or E85 ([fuel.md](fuel.md) "Regulator,
  effective pressure, DFPR, fuel composition").
- `injOpeningTimeTbl` at the definition default curve ([fuel.md](fuel.md) "Engine, injectors and dead time").
- `veTable` or `lambdaTable` flat at 40.0 % / 1.00 in the load area the car uses ([fuel.md](fuel.md) "VE and lambda
  target tables").
- `accEnrichType` 0 "Disable" on a running car ([fuel.md](fuel.md) "Acceleration and deceleration enrichment").
- `minOilPressureToDeliverFuel` above cranking oil pressure ([fuel-start.md](fuel-start.md) "Start delay and oil
  pressure").

Trigger and ignition:
- `lockIgnition` 1 or `disableFuelDelivery` 1 left from the bench ([trigger.md](trigger.md)).
- `firstTriggerTooth` 0 and `triggerAngle` 45 (defaults) with no strobe date in the job file ([trigger.md](trigger.md)).
- `coilsType` not matching the coils; `ignOutputsMode` 0 "Sequential" with `secTrigerPattern` 0 "Do not use"
  [enum: ignOutputsMode, secTrigerPattern] ([ignition.md](ignition.md) "Ignition outputs and coil types").
- Ign. table cells beyond `triggerAngle`: the guide says advance cannot exceed it [pdf: howto-trigger p5].

Idle:
- `idleValveType` 0 "Disable" with an idle valve output wired; ignition PID gains 0 with Control type "Use PID"
  [enum: idleIgnitionType] ([idle.md](idle.md)).

Knock:
- `knockActionActive` 1 with `knockMaxIgnRetard` 0 or every `ksInputCylinderN` 0; `knockNoiseTable` flat at the
  1.96 V default ([knock.md](knock.md)).

Limits and protections:
- `rpmLimit` 6000 on an engine that revs higher, or below the intended limiter target
  ([protection.md](protection.md) "Hard RPM limit and fuel cut above pressure").
- All five rev limiter tables at 15000 with no function or CAN target: `rpmLimit` (full injector cut) is the only
  limit; `rpmLimit` set to the requested limit N with the tables left there means a fuel cut at N, never the limiter.
  The help items disagree on which sits lower: `Ignition#Revlimiters` wants the limiter target at N and `rpmLimit`
  above it (the base map's layout), `Fueling#Fuelcut` wants `rpmLimit` below the limiter (the definition defaults'
  layout); the first as intended is [assumed] [help: Ignition#Revlimiters, Fueling#Fuelcut]
  ([protection.md](protection.md) "Rev limiters (Rev Limiter 1 and 2, target tables)", "Setting a requested limit").
- `customRevLimitInput` 0 "Disable" with a shaped Custom rev limit table, or one left at a vendor value (the Audi base
  map holds 4000 RPM with the input disabled [maps: AUDIA3_R32_BUB_FW_3_057_V1]): no rotary switch selects a cell
  [help: Ignition#Revlimiters/General]; that the table then never acts is [assumed]
  ([protection.md](protection.md) "Rev limiters (Rev Limiter 1 and 2, target tables)").
- `fuelCutAbovePressure` at or above the MAP sensor's top on a boosted engine
  ([protection.md](protection.md) "Hard RPM limit and fuel cut above pressure").
- `fuelCutAbovePressure` at or below the boost the user wants: it is absolute kPa (the naturally aspirated Audi base
  map holds 120) while `boostTarget1`/`boostTarget2` are `kPa g`, so the target plus about 100 kPa must stay under it
  [def: fuelCutAbovePressure, boostTarget1; maps: AUDIA3_R32_BUB_FW_3_057_V1] ([boost.md](boost.md) "1. Pressure
  reference and raw versus displayed").
- Turbo engine with `boostCutEnable` 0, or `boostControlType` 0 with a boost output assigned ([boost.md](boost.md)).
- `oilPressureCutEnable` 1 with no oil pressure input, or a table above logged hot idle pressure
  ([protection.md](protection.md) "Oil pressure cut and start interlock").
- `lgEnable` 1 with all three actions 0: it only reports [assumed] ([protection.md](protection.md) "Lambda guard").
- `checkEngineLightOutput` 0 "None": the report boxes do nothing ([protection.md](protection.md) "Check engine light,
  protection codes, alarms, logbook").

Traction:
- `tcEnable` 1 with `tcTRCut` and `tcTRIgnitionRetard` all zero (the definition default): TC reports activity but
  cannot reduce anything [def: tcEnable, tcTRCut, tcTRIgnitionRetard] ([traction.md](traction.md) "Torque reduction
  output").

Gearbox and speed:
- `gearBoxEnable` 1 with gear ratios or `speedRatio` at 1.000; gear sensor voltages at defaults
  ([gearbox.md](gearbox.md)).

V2 `.emub` and Classic `.emu` (V3 settings above do not exist there):
- `enableSoftRevLimiter` 0: only the `rpmLimit` fuel cut limits RPM; `revLimit` at or above `rpmLimit`
  [def2: enableSoftRevLimiter, revLimit; help2: ignition_softrevlimiter.html].
- `warmupTbl` or `aseTbl` cells under 100 at operating CLT: 100 means no change, so these lean the engine
  [help2: enrichments_warmup_1.html; def2: aseTbl; def1: warmupTbl, aseTbl].
- `passwdEnabled` 1, if the project holds it (no base map does): protected project (V2 Other / Password protection, Classic Other / Protection)
  [def2: passwdEnabled; def1: passwdEnabled]. V3 has no such variable.
