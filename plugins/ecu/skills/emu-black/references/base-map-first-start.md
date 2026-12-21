# EMU Black: base map, first start

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [base-map.md](base-map.md); the sections below were moved here unchanged.

Contents (read only the section you need):
- Choosing a start point for an engine with no base map
- What must be set before first start (V3)
- First-start checklist in order

## Choosing a start point for an engine with no base map

1. Match what the ECU needs to decode the engine first: crank wheel and cam signal. A wrong trigger type gives no sync;
   the engine does not run. Use the V3 trigger wizard presets if one fits (list below), else the nearest base map with the
   same wheel and cam pattern, then adjust `numTeeth`, `firstTriggerTooth`, `triggerAngle`.
2. Match cylinder count, then ignition type (wasted spark pairs versus sequential coils): see the ignition column.
3. Match the sensor ranges that change calibration: MAP sensor range (top of `mapSensorCal`), TPS range for Alpha-N,
   injector size (cc/min).
4. Only then the engine family: VE and ignition values depend on the engine, so another engine's base map is a structure,
   not a tune. M16, M17, M18 and M27 hold a fixed spark only.
5. When no map fits, start from a project with defaults and set the V3 items below. V3 defaults shown by the definition:
   `numCylinders` 4, `injectorsSize` 240, `triggerAngle` 45, `fuelingType` Speed density, VE table cells 40 %, ignition
   table cells 10 deg (default 20, divider 2) and `engineDisplacement` 2000 cc [def: numCylinders, injectorsSize, triggerAngle, fuelingType, veTable, ignTable].
6. The base map set is small (V3: 1 readable, V2: 6, Classic: 25, plug-in: 5). `emublack_basemap.py rank` orders the maps by
   engine facts, `emublack_basemap.py presets` lists the trigger wizard, DBW and sensor presets; `emublack_project.py origin`
   only finds which map an existing project came from.

V3 trigger wizard presets (`Ignition/Trigger wizard`, files `XML/triggers/*.xml`) [menu: Ignition/Trigger wizard; client: XML/triggers].
Each is a project fragment (version `1.0`) that sets sensor types, pullups, cylinder count, firing order, ignition and
injector outputs, trigger type, `numTeeth`, `firstTriggerTooth`, `triggerAngle`, cam pattern and edge, and `injAngleCtrl`:

| Preset | Cyl | Primary (type, teeth, first tooth, angle) | Cam pattern, edge | Coils, mode | Invert phase |
| --- | --- | --- | --- | --- | --- |
| 2JZ VVTI | 6 | 2 missing teeth, 36, 9, 63, rising; VR, no pullup | 2JZ VVTi, falling | amp, Sequential | 0 |
| BMW E36 M52B20 | 6 | 2 missing, 60, 47, 43, falling; Hall, pullup 4K7 | 1 tooth, rising | no amp, WS cranking | 0 |
| BMW E46 N42B18 | 4 | 2 missing, 60, 11, 48, falling; Hall, 4K7 | Shorter than factor, rising | no amp, WS cranking | 1 |
| BWM E46 M54B30 | 6 | 2 missing, 60, 45, 54, falling; Hall, pullup 1K | 1 tooth, falling | no amp, WS cranking | 1 |
| FORD FOCUS MK2 ST225 B5254 | 5 | 2 missing, 60, 4, 59, rising; VR, pulldown 4K7 | Shorter than factor, rising | amp, Sequential | 1 |
| LEXUS IS200 1G-FE | 6 | 2 missing, 36, 9, 65, falling; VR | 2JZ VVTi, falling | amp, Sequential | 0 |
| LOTUS ELISE CUP 2ZR-FE | 4 | 2 missing, 36, 14, 73, falling; VR | N-1, falling | amp, WS cranking | 0 |
| MAZDA MX-5 NC | 4 | Subaru 36-2-2-2 (EJ/EZ), 12, 5, 40, falling; Hall, 4K7 | Longer than factor, falling | amp, Sequential | 0 |
| MINI COOPER R50 R53 | 4 | 2 missing, 60, 34, 60, falling; Hall, pullup 1K | 1 tooth, falling | no amp, WS cranking | 0 |
| NISSAN VQ35 | 6 | Nissan 350Z (VQ35), 12, 9, 55, falling; Hall, 4K7 | Factors sequence, falling | amp, Sequential | 1 |
| VW R32 BUB BFH | 6 | 2 missing, 60, 4, 56, falling; VR, adaptive High | N+1, rising | amp, WS cranking | 1 |

Sources: [client: XML/triggers/2JZ VVTI.xml, XML/triggers/BMW E36 M52B20.xml, XML/triggers/BMW E46 N42B18.xml,
XML/triggers/BWM E46 M54B30.xml, XML/triggers/FORD FOCUS MK2 ST225 B5254.xml, XML/triggers/LEXUS IS200 1G-FE.xml,
XML/triggers/LOTUS ELISE CUP 2ZR-FE.xml, XML/triggers/MAZDA MX-5 NC.xml, XML/triggers/MINI COOPER R50 R53.xml,
XML/triggers/NISSAN VQ35.xml, XML/triggers/VW R32 BUB BFH.xml; enum: primTrigerType, secTrigerPattern]
- The 11 presets also set `injAngleCtrl` (End of injection (table) in all but MAZDA MX-5 NC, which uses Start at ignition event).
  The MINI R50 R53 preset maps `ignCyl` 1,2,2,1 (two coils for four cylinders). `ignInvertPhase` is 1 in the BMW E46
  (both), FORD FOCUS, NISSAN VQ35 and VW R32 presets and 0 in the others; the NISSAN VQ35 file (not the VW R32 one) carries the comment that the
  Invert phase parameter (Ignition / Firing order) depends on which cam sensor is on the CAM #1 input
  [client: XML/triggers/NISSAN VQ35.xml].
- A preset sets trigger and cam inputs, firing order, `ignCyl1..8` and `injCyl1..8` (cylinder n on output n, except the Mini),
  `dwellTime` (a 12-point table with its `vbattVBins`), the cam sensitivity tables `secTriggerSensitivity` and `cam2Sensitivity`
  and cam window values (`cam1ToothMin/Max`, `camLongerFactor`, ...). It does not set injector size, MAP, VE or ignition
  tables, cranking fuel or any other output [client: XML/triggers/VW R32 BUB BFH.xml, XML/triggers/MINI COOPER R50 R53.xml]. Trigger details and the full list of trigger types: [trigger.md](trigger.md).

## What must be set before first start (V3)

Each item is set in the menu path shown; the subject file has the details.

| Item | Setting (variable) | Menu path | Subject file |
| --- | --- | --- | --- |
| Engine displacement (cc) | `engineDisplacement` | Fueling/General | [fuel.md](fuel.md) |
| Fueling type | `fuelingType`: Speed density, Alpha-N and three Alpha-N variants | Fueling/General | [fuel.md](fuel.md) |
| Injector size (cc/min) | `injectorsSize` | Fueling/General | [fuel.md](fuel.md) |
| Fuel pressure regulator and base pressure | `fuelRailType` (MAP referenced, MAP referenced + fuel pressure sensor, Baro referenced, Baro referenced + fuel pressure sensor), `fuelRailBasepressure` | Fueling/General | [fuel.md](fuel.md) |
| Fuel composition | `fuelComposition`, `ethanolContentPercent` | Fueling/General | [fuel.md](fuel.md) |
| Injector dead time | `injOpeningTimeTbl` through the Injectors wizard (its "Sensor type" drop-down is not stored in the project; `injectorsSize` is) | Fueling/Injectors | [fuel.md](fuel.md) |
| Injector phase | `injAngleCtrl`, `injCyl1..8` | Fueling/Injectors/Injectors phase | [fuel.md](fuel.md) |
| IAT and CLT sensors | IAT sensor wizard (`iatSensorType`, `iatTbl`), CLT sensor wizard (`cltSensorType`, `cltTbl`) | Sensors and inputs/IAT, CLT | [sensors.md](sensors.md) |
| Lambda target | `lambdaTable` | Fueling/Fuel tables/Lambda trgt. 1 | [fuel.md](fuel.md), [lambda.md](lambda.md) |
| Oxygen sensor | `oxygenSensorType`, `wboHeaterMode` | Sensors and inputs/Oxygen Sensor | [lambda.md](lambda.md) |
| MAP | `useBuiltInMap`, `mapAnalogIn`, `builtInMAPOffset`, `mapValidVoltageMin/Max`, `failSafeMAPValue`, `baroOption` | Sensors and inputs/MAP, BARO | [sensors.md](sensors.md) |
| TPS | `tpsInputMain`, `tpsMin`, `tpsMax` (volts for 0 % and 100 %) | Sensors and inputs/TPS, PPS | [sensors.md](sensors.md) |
| Trigger inputs | `primTrigSensorType`, `primTrigAdaptive`, `primTrigPullup`, `primTrigInputFilter`, `secTrigSensorType`, `secTrigPullup` | Sensors and inputs/Digital inputs | [trigger.md](trigger.md) |
| Trigger | `primTrigerType`, `primTrigEdge`, `numTeeth`, `firstTriggerTooth`, `triggerAngle`, `secTrigerPattern`, `secTrigerEdge` | Ignition/Triggers | [trigger.md](trigger.md) |
| Firing order | `numCylinders`, `firingOrder1..8`, `ignInvertPhase` | Ignition/Firing order | [trigger.md](trigger.md), [ignition.md](ignition.md) |
| Ignition outputs | `sparkDistribution`, `coilsType`, `ignOutputsMode`, `ignCyl1..8` | Ignition/Coils/Ignition outputs | [ignition.md](ignition.md) |
| Coil dwell | Coils dwell wizard (its "Sensor type" drop-down is not stored), `dwellTime` table | Ignition/Coils | [ignition.md](ignition.md) |
| Cranking | `crankingThreshold`, `crankingIgnAnlge`, `crankingLambdaTarget`, `crankingCorrTbl`, `primePulseTable`, `engineStartDelay` | Engine start/Cranking | [fuel-start.md](fuel-start.md) |
| Rev limit | `rpmLimit` | Fueling/Fuel cut | [protection.md](protection.md) |
| Throttle (DBW engines) | DBW autotune wizard | DBW/DBW autotune | [dbw.md](dbw.md) |

Sources: [help: Fueling; menu: Fueling/General, Fueling/Injectors, Fueling/Fuel tables, Sensors and inputs, Ignition, Engine start/Cranking,
Fueling/Fuel cut, DBW/DBW autotune; def: engineDisplacement, fuelRailType, crankingThreshold, tpsMin, tpsMax; enum: fuelRailType]

- Rev limit: the help contradicts itself on the order of the two limits. Fuel cut help: RPM Limit should be below the rev
  limiter; rev limiter help: the limiters should be below RPM Limit [help: Fueling#Fuelcut; help: Ignition#Revlimiters]. Read both values in the project and check which one acts first in a log.

- The V3 help opens the fueling chapter with this list as the set that must be right before tuning starts: engine
  displacement, injector size, fuel pressure regulator type and base pressure, fuel composition, injector dead time
  calibration, IAT and CLT sensors, lambda target [help: Fueling].
- Cranking: the engine is in INACTIVE, CRANKING, AFTERSTART or RUNNING state. In CRANKING the lambda target comes from
  the cranking parameter, not from the lambda table. The V3 help says the base dose is the VE dose scaled by the Cranking fuel
  table (0 % = no change, 100 % = double) [help: Enginestart#Cranking/Crankingfuel1]; the guide's status bar text (like the V2 and Classic
  status bar help) says the dose is taken directly from the Cranking fuel table [pdf: guide3 p17; help2: statusBar.html;
  help1: statusBar.html]: contradiction. The 3.061 table is a % with offset -100 and description "VE scale", which sides
  with the help [def: crankingCorrTbl]; settle it with a Cranking-state log (compare Injectors PW with the VE dose).
  Details: [fuel-start.md](fuel-start.md) section 1.
  Prime pulse is one simultaneous dose on all injectors on the first crank or cam pulses. Wasted spark during cranking
  (`ignOutputsMode`) makes the coils fire in pairs before sync [help: Enginestart; help: Enginestart#Cranking/Primepulse].
- Sensors.xml presets: 19 temperature sensors, 127 injectors (curve of dead time as a hex row), 14 coils, 4 pressure sensors.
  The injector presets fill `injOpeningTimeTbl` through the wizard; a name such as "Siemens 15211390 (Mini Cooper S)" or
  "Bosch 0 280 150 447 [@225ccm] - Audi 1.8T AEB (OEM)" ties a preset to an engine, but the preset does not change
  sizes. The wizard receives `injectorsSize` as a parameter; whether it writes it is not documented [client: XML/Sensors.xml; menu: Fueling/Injectors/Injectors wizard].
  Pressure presets: ECM/WHP 7 BAR fuel pressure, ECM/WHP 10 BAR oil pressure, MINI COOPER R53 AC pressure, Bosch 0 261 230 340
  oil temp./pres.; temperature presets include "CLT Mini Cooper R53" and "Toyota 1JZ-GTE" [client: XML/Sensors.xml].
- Wizards receive several variables: the injector wizard `injOpeningTimeTbl`, `injectorsType` and `injectorsSize`
  (`injectorsType` is not a symbol of the V3 definition, so the chosen preset is not stored); the IAT and CLT wizards receive the
  table, `iatSensorCal`/`cltSensorCal` and `iatSensorType`/`cltSensorType`. Which of them a wizard writes is not documented
  [menu: Fueling/Injectors/Injectors wizard, Sensors and inputs/IAT, CLT/IAT sensor wizard; def: iatSensorType; pdf: guide3 p30].

## First-start checklist in order

1. Connect and save the ECU's current project to a file before changing anything (project files are `.emub3`, V2 `.emub`) [pdf: guide3 p73].
2. Load the closest base map or start a project; confirm `numCylinders`, `engineDisplacement`, `fuelingType`.
3. Injectors: pick a preset in the Injectors wizard or enter `injectorsSize` and measure dead time into `injOpeningTimeTbl`;
   set `fuelRailType` and `fuelRailBasepressure`; set `fuelComposition`.
4. Sensors, key off then on, engine stopped: compare CLT and IAT readings to a thermometer, MAP to barometric (about 100 kPa),
   TPS 0 % closed and 100 % open. The plug-in manuals give the same checks, read from the Basic log group
   [pdf: pnp-r53 p7; pnp-r53-old p8; pnp-3sgte p9].
5. Trigger inputs: `primTrigSensorType` (VR or Hall), pullup, `primTrigAdaptive`; then trigger type, edge, teeth, cam pattern.
   Use the preset if one fits.
6. Ignition outputs: `sparkDistribution`, `coilsType`, firing order and `ignCyl`. Test each output with Tools / Output Test
   against a timing light [pdf: howto-trigger p2].
7. Lock ignition: Ignition/Triggers `lockIgnition` on and `lockIgnitionAngle` 0, then adjust `firstTriggerTooth` and
   `triggerAngle` with the timing light until the crank mark meets the TDC mark. Each tooth step moves the angle by the tooth
   pitch (30 deg on a 12-tooth wheel in the example); a larger trigger tooth retards, a larger trigger angle retards
   [pdf: howto-trigger p5-8; menu: Ignition/Triggers/Primary trigger]. The maximum ignition advance cannot exceed the trigger angle
   [pdf: howto-trigger p5]. Check with a second lock angle (10 deg in the guide).
   Log Trigger Sync Status, Trigger Error, Cam Sync Trigger Tooth and Executed Sparks Count while cranking; fuel and spark
   run only when the status reads Synchronized [pdf: howto-trigger p5].
8. Injection outputs and phase: `injCyl1..8`, `injAngleCtrl`; check injector firing order against the cylinder order.
9. Cranking: `crankingThreshold`, `Cranking fuel 1`, `Prime pulse`, `crankingLambdaTarget`, `crankingIgnAnlge`; afterstart
   (ASE table 1); Warmup [help: Enginestart].
10. Oxygen sensor: `oxygenSensorType`, then check the Lambda channel after warm-up.
11. Throttle (DBW): run the DBW autotune wizard before the first run on a drive-by-wire engine [pdf: pnp-r53 p9].
12. Set `rpmLimit` and the other limits for the engine, remove the base map's values that belong to another engine
    (see [base-map.md](base-map.md) "Flaws to look for"), turn the ignition lock off, then tune lambda against the VE table.
13. Make the tables permanent (F2 in the Mini manuals) and save the project [pdf: pnp-r53-old p6; pnp-r53 p9]; V3 menu: File / Make permanent (F2) [pdf: guide3 p8].

Sources: [def: lockIgnition, lockIgnitionAngle, firstTriggerTooth, triggerAngle, rpmLimit; menu: Ignition/Triggers/Primary trigger]
