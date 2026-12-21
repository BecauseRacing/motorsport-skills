# EMU Black: fuel at start, afterstart and warm-up

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. ECU states and thresholds
- 2. Cranking parameters
- 3. Cranking fuel
- 4. Anti-flood: Fuel TPS correction
- 5. Prime pulse
- 6. Start delay and oil pressure
- 7. Cranking airflow and cranking ignition
- 8. Afterstart enrichment and ignition lock
- 9. Warm-up enrichment and lambda target correction
- 10. Flex fuel blends of start tables
- 11. Start/Stop switch and fuel pump at key-on
- 12. What depends on CLT
- 13. Base maps as observations
- 14. Reading a start in a log
- V2 and Classic differences
- Flaws to look for

Scope: V3 client 3.061, menu Engine start [menu: Engine start]. Fuel model, injectors, corrections and the 0 %/100 %
convention: [fuel.md](fuel.md) (section 2 there). Idle air after start: [idle.md](idle.md); throttle:
[dbw.md](dbw.md); cranking ignition and wasted-spark start: [ignition.md](ignition.md); trigger sync:
[trigger.md](trigger.md); table switching: [functions.md](functions.md); overrun: [protection-overrun.md](protection-overrun.md).
Shown value = project value / `divider`; `offset="-100"` tables are stored as shown, 0 % = no change
([fuel.md](fuel.md) section 2). In table data X runs fastest [maps: AUDIA3_R32_BUB_FW_3_057_V1].

## 1. ECU states and thresholds

ECU State (`EMUState`): 0 UNKNOWN, 1 INACTIVE, 2 CRANKING, 3 AFTERSTART, 4 RUNNING, 5 DELAYED TURN OFF
[enum: emuState] [logdef: EMUState].
- INACTIVE: no crank or cam signal, no fuel, no spark [help: Enginestart#Enginestart].
- CRANKING: fuel and spark while the starter turns, RPM typically about 200; leaves for AFTERSTART when RPM exceeds
  Cranking threshold [help: Enginestart#Enginestart].
- AFTERSTART: afterstart enrichment active; ends when the ASE value reaches 0 % or engine runtime passes the last X
  bin of the ASE table, then RUNNING [help: Enginestart#Afterstart].
- Below Engine stall rev limit the ECU stops fuel and spark and returns to INACTIVE
  [help: Enginestart#Cranking/Parameters].
- **The sources disagree on the cranking dose.** The guide's status bar text says that in CRANKING the dose is "taken
  directly from Cranking fuel table" [pdf: guide3 p17], as the V2 and Classic status bar help says
  for their ms tables [help2: statusBar.html; help1: statusBar.html] (see V2 and Classic differences); the V3 help says the
  VE-based dose is scaled by the table (section 3) [help: Enginestart#Enginestart]. The 3.061 table is a % with
  offset -100 and description "VE scale", which sides with the help [def: crankingCorrTbl].

## 2. Cranking parameters

[menu: Engine start/Cranking/Parameters] [help: Enginestart#Cranking/Parameters]

| Display name | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Cranking threshold | `crankingThreshold` | rpm (unit blank), 100-2000 | 400 |
| Engine stall rev limit | `engineStallRevs` | rpm (unit blank), 60-250 | 60 |
| Cranking ign. angle | `crankingIgnAnlge` (sic) | ° (unit blank), divider 2, -5.0..25.0 | raw 20 = 10° |
| Lambda target | `crankingLambdaTarget` | λ, divider 100, 0.60-1.20 | 1.00 |
| Minimum oil pressure to start | `minOilPressureToDeliverFuel` | bar, divider 16, 0-5.6 | 0 |
| Disable spark when start delay | `disSparkWhenCrankDelay` | bool | 0 |

[def: crankingThreshold, engineStallRevs, crankingIgnAnlge, crankingLambdaTarget, minOilPressureToDeliverFuel]
[def: disSparkWhenCrankDelay]
- Rules: Cranking threshold must stay above Engine stall rev limit; the client rejects the reverse order
  [menu: Engine start/Cranking/Parameters].
- Lambda target: used in CRANKING instead of Lambda trgt. table; lower value = more fuel
  [help: Enginestart#Enginestart] [help: Enginestart#Cranking/Crankingfuel1]. Log check: the Lambda target channel
  should equal this value while ECU State is CRANKING.
- Cranking ign. angle: ignition advance in CRANKING [help: Enginestart#Cranking/Parameters]; details in
  [ignition.md](ignition.md).

## 3. Cranking fuel

Cranking fuel 1 and 2 (`crankingCorrTbl`, `crankingCorrTbl2`), described in the help under Cranking fuel 1
[menu: Engine start/Cranking] [help: Enginestart#Cranking/Crankingfuel1].
- 8 x 5, u12, offset -100, %, shown -100..+800 % (stored 0-900); definition desc "VE scale"; default 0.
- X `cltBinsCranking` CLT °C, default -40, -20, 0, 20, 40, 60, 80, 100. Y `crankRevCntBins` engine revolutions
  (unit Revs), default 1, 2, 3, 10, 32; the Y axis has no log dependency (`logdep` empty), so no log channel shows the
  revolution count [def: crankingCorrTbl, cltBinsCranking, crankRevCntBins].
- Meaning: the table scales the calculated dose: **0 % = unchanged, 100 % = double**. The base dose is computed as when running,
  from the main VE table and the corrections; the help names the main VE table explicitly. Fuel also depends on the
  cranking Lambda target [help: Enginestart#Enginestart] [help: Enginestart#Cranking/Crankingfuel1].
- Shape advised by the help: falling with revolutions, higher at low CLT [help: Enginestart#Enginestart].
- Whether VE table 2 or the FF VE blend applies while cranking is not documented.
- Log: Cranking correction (`crankingFuelCorrection`, word, offset -100, %) [logdef: crankingFuelCorrection].
- History: up to firmware 3.018 cranking fuel was an absolute time table `crankingTbl` (8 x 5, divider 10, ms); the
  % table appears in 3.019 [def: crankingCorrTbl]. A project older than 3.019 carries ms values, not %.

## 4. Anti-flood: Fuel TPS correction

Fuel TPS correction (`TPSScaleTbl`) [menu: Engine start/Cranking] [help: Enginestart#Cranking/FuelTPScorrection]:
6 x 1, offset -100, %, shown -100..0 % (stored 0-100); X `tpsCrankingBins` TPS (divider 10, %), default 0, 50, 70,
85, 95, 100 %; default 0, 0, -11, -35, -65, -100 % [def: TPSScaleTbl, tpsCrankingBins]. -100 % stops fuel with an
open throttle, to clear a flooded engine [help: Enginestart#Cranking/FuelTPScorrection]. Applies to the cranking dose
[help2: enginestart_fuelTPSScale.html]; for V3 the help says only "open throttle".

## 5. Prime pulse

Prime pulse (`primePulseTable`) [menu: Engine start/Cranking] [help: Enginestart#Cranking/Primepulse]:
- 8 x 1, ubyte, divider 8, ms, 0-31.875 ms; X `cltBinsCranking` CLT; default 0 ms [def: primePulseTable].
- One extra dose, all injectors at once, at the first crank or cam pulses, so vapour is present at the first spark.
- **Not shown in the Injectors PW log channel**; only the internal Scope shows it
  [help: Enginestart#Cranking/Primepulse] [pdf: guide3 p52].
- V3 has no separate enable switch (V2 had one); a table of zeros means no prime pulse [assumed].

## 6. Start delay and oil pressure

- Start delay (`engineStartDelay`): 8 x 1, Revs, 0-200, X CLT (`cltBinsCranking`), default 0: crank revolutions to
  wait before starting, to build oil pressure [def: engineStartDelay] [help: Enginestart#Cranking/Startdelay].
  Disable spark when start delay also suppresses spark during the delay [help: Enginestart#Cranking/Parameters].
- Minimum oil pressure to start: injectors stay off below it; on an oil pressure sensor error the limit is ignored
  [help: Enginestart#Cranking/Parameters]. Added in 3.045 [def: minOilPressureToDeliverFuel]. Sensor setup:
  [sensors.md](sensors.md).
- Not the same as the Start delay of the Start/Stop switch (section 11), which delays the starter relay.

## 7. Cranking airflow and cranking ignition

Cranking airflow (`idleCrankingDC`) [menu: Engine start/Cranking] [help: Enginestart#Cranking/Crankingairflow]:
4 x 1, divider 2, %, 0-100 %; X `cltBins4` CLT (default -40, 0, 70, 110 °C); default raw 100 = 50 %
[def: idleCrankingDC, cltBins4]. 0 % = DBW target min / PWM Min DC / start of stepper range, 100 % = the maximum of
each [help: Enginestart#Cranking/Crankingairflow]. Actuator setup: [idle.md](idle.md), [dbw.md](dbw.md). Wasted-spark
start before sync: [ignition.md](ignition.md) [help: Enginestart#Enginestart].

## 8. Afterstart enrichment and ignition lock

ASE table 1 and 2 (`aseTbl`, `aseTbl2`) [menu: Engine start/Afterstart] [help: Enginestart#Afterstart/ASEtable1]:
- 6 x 6, ubyte, %, 0-255; **no offset: 0 % = no enrichment**; default 0 [def: aseTbl].
- X `aseRuntimeBin` engine runtime s (logdep `engineRuntime`), default 0, 5, 10, 20, 40, 80 s; Y `aseCltBins` CLT,
  default -40, -20, 0, 20, 40, 60 °C [def: aseRuntimeBin, aseCltBins].
- Starts when RPM passes Cranking threshold; ends at 0 % or past the last runtime bin (state goes to RUNNING)
  [help: Enginestart#Afterstart].
- Log: Afterstart Enrichment (`ase`, ubyte %, no offset), flag F.ASE correction [logdef: ase, fuelCorrASE].

Ignition lock [menu: Engine start/Afterstart/Ignition lock] [help: Enginestart#Afterstart/Ignitionlock]: a fixed
advance for a time after CRANKING ends.

| Display name | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Enable afterstart ignition lock | `afterstartEnableIgnLock` | bool | 0 |
| Lock angle | `afterstartIgnitionLockAngle` | °, divider 2, -25..25 | raw 10 = 5° |
| Lock duriation (sic) | `afterstartIgnitionLockTime` | s, divider 25, 0-10 s | raw 20 = 0.8 s |
| Angle restore rate | `afterstartIgnRestoreRate` | °/rev, divider 8, 0.125-20 | raw 4 = 0.5 |

[def: afterstartEnableIgnLock, afterstartIgnitionLockAngle, afterstartIgnitionLockTime, afterstartIgnRestoreRate]
Log: Ign. afterstart lock (`ignAfterstartLock`), I.Ignition angle lock [logdef: ignAfterstartLock, ignLockCorr].

## 9. Warm-up enrichment and lambda target correction

[menu: Engine start/Warmup] [help: Enginestart#Warmup] [help: Enginestart#Warmup/Warmup1]

| Table | Symbol | Size, storage | Shown | X | Y |
| --- | --- | --- | --- | --- | --- |
| Warmup 1, 2 | `warmupTbl`, `warmupTbl2` | 10 x 4, ubyte, offset -100 | -100..+155 % | `cltBinsWarmup` CLT | MAP |
| Lambda target corr. 1, 2 | `warmupTblLambdaCorrTbl`, `..2` | 10 x 4, sbyte, /100 | -0.30..+0.30 λ | same | same |

[def: warmupTbl, warmupTbl2, warmupTblLambdaCorrTbl, warmupTblLambdaCorrTbl2, cltBinsWarmup, mapBinsWarmup]
- Warmup: 0 % none, 100 % twice the fuel, -50 % half [help: Enginestart#Warmup/Warmup1]. Rows are load: help lists
  TPS or MAP for the axes (units printed as "[rpm]" for TPS, a help error); default Y bins 20, 111, 202, 270 kPa
  [help: Enginestart#Warmup/Warmup1] [def: mapBinsWarmup].
- Default Warmup row: 57, 51, 44, 37, 30, 15, 7, 3, 0, 5 % at -20, -10, 0, 10, 20, 40, 60, 80, 90, 110 °C: the
  default adds 5 % at 110 °C [def: warmupTbl, cltBinsWarmup].
- Lambda target corr.: an adder to the lambda target; negative = richer [help: Enginestart#Warmup/Lambdatargetcorr_1].
  Enriching through the target keeps the enrichment when short term trim is active, which a % dose correction would
  not [help: Enginestart#Warmup] [help: Fueling#Corrections]. Default 0. Added in 3.003 [def: warmupTblLambdaCorrTbl].
- Log: Warmup enrichment (`Warmup`, ubyte, offset -100, %), flag F.Warmup correction [logdef: Warmup, fuelCorrWarmup].
  No log channel for the lambda target correction alone; it is inside Lambda target [assumed].

## 10. Flex fuel blends of start tables

Cranking fuel, ASE and Warmup tables 1/2 can be switched or blended by ethanol: Switch Cranking tables, Switch ASE
tables, Switch Warmup tables (`tblsCranking`, `tblsASE`, `tblsWarmup`: None, VTEC, Flex Fuel, switches, functions)
[enum: switchesTblFF] [menu: Tables switching]. Final value = table 1 x Blending% + table 2 x (100 % - Blending%),
Blending% from FF Crank. fuel blend / FF ASE blend / FF Warmup blend over ethanol content
[help: Tablesswitching#FFCrank_fuelblend] [help: Tablesswitching#FFASEblend] [help: Tablesswitching#FFWarmupblend].
The flex sensor must be enabled [help: Enginestart#Cranking/Crankingfuel1]. Log: FF Blend Cranking Fuel, FF Blend ASE,
FF Blend Warmup (/2 %, 100 = table 1) [logdef: ffBlendCrankingFuel, ffBlendASE, ffBlendWarmup]. Whether the Lambda
target corr. tables follow the warm-up switch is not documented. More: [functions.md](functions.md).

## 11. Start/Stop switch and fuel pump at key-on

Start/Stop switch, a paramblock in [menu: Other] [help: Other#StartStopswitch]:

| Display name | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Enable start switch | `startSwitchEnable` | bool | 0 |
| Start switch input | `startInput` | `switches` list | None |
| Starter output | `starterOutput` | output list | None |
| Autostart time | `autoStartTime` | s, divider 50, 0-5.1 | 0 |
| Start delay | `startDelay` | s, divider 100, 0-2.0 | 0 |
| Enable stop switch | `stopSwitchEnable` | bool | 0 |
| Stop switch input | `stopInput` | `switches` list | None |
| Stop switch timeout | `stopSwitchTimeout` | s, divider 50, 0-4.0 | raw 5 = 0.1 s |

[def: startSwitchEnable, startInput, starterOutput, autoStartTime, startDelay, stopSwitchTimeout]
- Autostart time 0: starter relay on while the button is held or until the state leaves CRANKING; above 0: on for that
  time or until CRANKING ends. Start delay: button to relay. With only a start button, a second press stops the
  engine by cutting injectors; the stop button must be held for the timeout [help: Other#StartStopswitch].
- A stop should show in Fuel cut source 1 as the Start / stop bit (mask 4096; the channel is a bit field)
  [enum: injCutSrc] [help: Functions].
- Fuel pump: After start activity runs the pump at key-on (default 0.2 s), then on RPM ([fuel.md](fuel.md) section 13)
  [help: Outputs#Fuelpump].

## 12. What depends on CLT

| Function | CLT axis | Other axis |
| --- | --- | --- |
| Cranking fuel 1/2 | X, 8 bins | revolutions |
| Prime pulse, Start delay | X, 8 bins (`cltBinsCranking`) | |
| Cranking airflow | X, 4 bins | |
| ASE table 1/2 | Y, 6 bins | runtime s |
| Warmup 1/2, Lambda target corr. 1/2 | X, 10 bins | MAP (or TPS) |

[def: crankingCorrTbl, primePulseTable, engineStartDelay, idleCrankingDC, aseTbl, warmupTbl]
Cranking threshold, stall limit, cranking lambda target, cranking ignition angle and anti-flood do not depend on CLT
[def: crankingThreshold, crankingLambdaTarget, TPSScaleTbl]. Acceleration enrichment has its own CLT corrections:
[fuel.md](fuel.md) section 11.

## 13. Base maps as observations

R32 BUB VR6, 3.057 (identical file in the client and on the web site); the client's 3.047 R32 map is an encrypted
zip and unreadable [maps: AUDIA3_R32_BUB_FW_3_057_V1]:
- Cranking threshold 400, stall 60, cranking lambda target 0.80, cranking ign. angle 20° (file value 40, divider 2).
- Cranking fuel: revolution bins 1, 3, 6, 8, 10; +100 % at -40..0 °C on the first revolution, +70 % hot; +20 % at 8
  revolutions; +6..7 % at 10.
- Fuel TPS correction: 0 % to 44 % TPS, -50 % at 70 %, -100 % at 100 % (TPS bins 0, 7.6, 23.1, 44.2, 70, 100).
- Prime pulse 5 ms at all CLT; start delay 0; oil pressure minimum 0; cranking airflow 30, 30, 20, 20 %.
- ASE 10, 10, 8, 5, 3, 0 % over 0-10 s, same at every CLT row: afterstart lasts 10 s.
- Warmup 50, 48, 41, 34, 27, 16, then 0 % from 63 °C (CLT bins -30..110 °C), same in all MAP rows; Lambda target
  corr. -0.10 to -0.14 λ up to 32 °C, -0.03 at 47 °C, 0 from 63 °C.
- Ignition lock off; table switching None; Start/Stop off.

## 14. Reading a start in a log

Channels to plot together [logdef: EMUState, ignSyncStatus, RPM, CLT, engineRuntime, crankingFuelCorrection]
[logdef: lambdaTarget, pulseWidth, ase, Warmup, TPS, Batt, oilPressure, IgnAngle, injCutSrc, wboLambda, lambdaIsValid].
- ECU State: INACTIVE, CRANKING, AFTERSTART, RUNNING in order; a fall back to INACTIVE = RPM under the stall limit.
- Trigger sync status (`ignSyncStatus`): NOSYNC, SYNCHRONISING, SYNCHRONISED [enum: emuIgnStatus]; long SYNCHRONISING
  while cranking is a trigger matter ([trigger.md](trigger.md)), not fuel.
- In CRANKING: Cranking correction follows the table for the logged CLT; Lambda target equals the cranking Lambda
  target; Injectors PW (/62 ms) is the scaled dose; TPS shows whether anti-flood cut in; Batt shows the dead-time
  voltage; Engine oil pressure (/16 bar) against the start minimum. The prime pulse does not appear.
- Revolution count since start is not a channel; estimate it from RPM and time.
- In AFTERSTART: Afterstart Enrichment decays with Engine runtime (s); Warmup enrichment follows CLT. RUNNING begins
  when ASE reaches 0 % or runtime passes the last bin.
- Lambda 1 is useful only once Lambda is valid = yes (sensor heated) ([lambda.md](lambda.md)).
- Fuel cut source 1 non-zero during a failed start names the blocker; it is a bit field, so decode the mask (Start / stop
  4096, Oil press. cut 1024) [enum: injCutSrc] [help: Functions].
- V3 logs some channels (RPM, MAP, TPS) at 50 Hz; V2 logged all at 25 Hz [pdf: migration p5]. Log decoding of
  `.emublog3` is untested: no V3 sample log exists ([logging.md](logging.md)).

## V2 and Classic differences

- **Cranking fuel is an absolute injector time** in V2 and Classic: Cranking fuel #1/#2 (`crankingTbl`), ubyte,
  divider 10, ms, 0-25.5 ms; V2 16 x 5 (CLT x revolutions) from definition 2_010, 16 x 1 before it; Classic 16 x 1
  (CLT only) plus Time correction
  (`crankTimeCorrection`, 8 x 1, 100 = none, scales the cranking pulse by cranking time)
  [def2: crankingTbl] [def1: crankingTbl, crankTimeCorrection] [help1: enginestart_timeCorrection.html].
  In CRANKING the dose is the Cranking fuel table; VE starts in AFTERSTART [help2: enginestart_parameters.html].
  V2/Classic definitions have no `crankingLambdaTarget` or `minOilPressureToDeliverFuel`.
- V2/Classic Engine start Parameters add Enable prime pulse (`enablePrimePulse`), Batch all injectors (all injectors
  fire at every ignition event) and Use injectors cal. (battery correction of prime and cranking times)
  [def2: enablePrimePulse, batchInjectors, crankingUseInjCal] [help2: enginestart_parameters.html].
- Fuel TPS scale (V2/Classic, `TPSScaleTbl`): 16 x 1 over `tpsBins`, 100 = unchanged, 0 = no fuel; V2 default 100 %
  in the first 13 bins, then 90, 60, 0 [def2: TPSScaleTbl]. Same variable name as V3, opposite convention.
- Prime pulse and Start delay: 16 x 1 over `cltBins` in V2 [def2: primePulseTable, engineStartDelay]; the 1.227
  definition has no `engineStartDelay` or `disSparkWhenCrankDelay` (Classic) [def1: primePulseTable].
- Afterstart in V2/Classic is in Enrichments/Afterstart: ASE table#1/#2, 16 x 1 over CLT, 100-based (min 100);
  ASE Duration (`aseDuration`, cycles, default 100): the initial value decays linearly to none over that many cycles
  [def2: aseTbl, aseDuration] [help2: enrichments_afterstart.html].
- Warm-up in V2: Enrichments/Warmup, Warmup #1/#2 16 x 4 (CLT x MAP) from definition 2_067, 16 x 1 up to 2_066 (a
  2.035 or 2.056 project must be read with its own shape), 100 = no enrichment; Classic 16 x 1. No Lambda
  target corr. tables in V2 or Classic [def2: warmupTbl] [def1: warmupTbl] [help2: enrichments_warmup_1.html].
- Ignition lock: V2 has it under Enrichments/Afterstart with Lock duriation divider 20 (V3: 25): the same raw value
  means a different time [def2: afterstartIgnitionLockTime]. Classic has no ignition lock.
- Flex blends of cranking/ASE/warm-up: V2/Classic checkboxes in Flex Fuel (Blend fuel when cranking tables...) with
  their own blend tables [def2: ffBlendCrankingFuel, flexFuelCrankingBlend].
- Start/Stop switch exists in V2 [def2: startSwitchEnable], not in Classic.
- Logs: V2/Classic Warmup enrichment and Afterstart Enrichment are 100-based (gauges 50-250 and 100-250)
  [logdef2: Warmup, ase] [logdef1: Warmup, ase].
- Migrating: V3 imports the main fuel and ignition maps [pdf: migration p3]; rebuild cranking (ms to %), ASE (1D to
  runtime x CLT) and all 100-based tables by hand, then compare with [migration-v2-v3.md](migration-v2-v3.md).

## Flaws to look for

- Cranking fuel 1 still holds ms-like numbers (for example 50 = 5.0 ms read as +50 %) from a pre-3.019 or V2 project
  (section 3).
- V2-style 100 left in Warmup, ASE or Fuel TPS correction after import: +100 % fuel, or anti-flood no longer cutting
  (sections 4, 8, 9).
- Cranking threshold below the cranking speed: AFTERSTART starts during cranking; above the lowest stable idle:
  cranking fuel continues after the engine fires (section 2).
- Cranking Lambda target at the default 1.00 while cranking fuel is tuned rich: the two compensate each other
  (section 2).
- Fuel TPS correction at 0 % across all TPS: no flood clear (section 4).
- Prime pulse expected but table 0 ms, or a large prime pulse at hot CLT (section 5).
- Start delay or Minimum oil pressure set with no oil pressure sensor reason, or with a sensor reading low (section 6).
- ASE with a last runtime column above 0 % at long runtime: afterstart ends abruptly at the last bin (section 8).
- Warmup above 0 % at operating temperature (the default keeps +5 % at 110 °C), or Warmup rows that differ by MAP
  unintentionally (section 9).
- Warm-up done only as % while short term trim runs from a low Min CLT: trim removes it (section 9).
- FF blend selected for cranking/ASE/warm-up while Flex fuel is disabled (section 10).
