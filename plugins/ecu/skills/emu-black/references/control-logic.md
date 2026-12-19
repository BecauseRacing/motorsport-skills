# EMU Black: control logic, how the ECU decides

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. What the vendor publishes about order
- 2. Engine states and sync
- 3. Fuel: from sensors to injector pulse
- 4. Ignition: table, corrections, strategies that replace the angle
- 5. Torque reduction: who cuts fuel or spark, read from a log
- 6. DBW target: sources and priority
- 7. Table switching and blending: which table is live
- 8. From raw input to switch, function, timer and strategy
- 9. Defaults that act
- 10. Value conventions that surprise
- 11. Contradictions in the vendor files
- 12. What the sources do not settle
- 13. Where V2 and Classic publish formulas
- 14. Flaws to look for

V3 (3.061) throughout. Subject detail is in the files linked from each section; this file is the map between them.

## 1. What the vendor publishes about order

- V3 publishes **no fuel equation and no ignition equation**. The help names the inputs of the fuel model (VE, IAT,
  MAP, lambda target, ethanol content, injector size, displacement, regulator type and pressure, "other corrections")
  and says the ECU turns them into an injector opening time in ms [help: Fueling#Fueling]. The software guide adds no
  formula either (searched in full). The V2 and Classic equations (section 13) are not V3 facts.
- Documented orders: user functions run F1 to F12 in sequence, at 25 Hz, so a result may lag by up to 40 ms
  [help: Functions#Functions] [pdf: guide3 p35]; the rev limiter takes the lowest requested RPM
  [help: Ignition#Revlimiters]; the DBW target has a published priority list (section 6).
- Every other "who wins" question is answered from status channels: ECU State, cut source bitfields, the yes/no
  correction flags, DBW Target source, Rev. limiter target source, Active rev. limiter (sections 2 to 6).
- Task rates of fuel, ignition, idle, boost and DBW loops are not documented. Log rates are: 25 Hz for most channels,
  50 Hz for RPM, MAP, TPS, PPS and others, 100 Hz for Analog 1, 2, 3, 5, 6, 250 Hz for Analog 4
  [pdf: migration p5] [help: Sensorsandinputs#Analoginputs]. In the log definition this is `logFreqMult`
  (RPM 2, Analog 1 4, Analog 4 10) [logdef: RPM, analogIn1, analogIn4].

## 2. Engine states and sync

ECU State `EMUState` (3 bits) [logdef: EMUState] [enum: emuState]:

| Value | Text | What the vendor says it enables |
| --- | --- | --- |
| 0 | UNKNOWN | Not described |
| 1 | INACTIVE | No crank signal, no fuel, no spark [help: Enginestart#Enginestart]; "no calculations" [pdf: guide3 p17] |
| 2 | CRANKING | Fuel and spark to start the engine; lambda target from the cranking parameters instead of the table [help: Enginestart#Enginestart] |
| 3 | AFTERSTART | Afterstart enrichment active [help: Enginestart#Afterstart] |
| 4 | RUNNING | Normal operation [help: Enginestart#Enginestart] |
| 5 | DELAYED TURN OFF | ECU stays powered after key-off for the Delayed turn off strategy [help: Other#Delayedturnoff]; fuel and spark in this state not documented |

Trigger sync status `ignSyncStatus` [logdef: ignSyncStatus] [enum: emuIgnStatus]: 0 NOSYNC (no primary trigger
signal), 1 SYNCHRONISING (signal present, cam sync awaited if used, no fuel and no spark), 2 SYNCHRONISED (fuel and
ignition run) [help: MiscElements#log_Ignition]. A wasted-spark start mode fires coils in pairs during cranking
without waiting for sync [help: Enginestart#Enginestart]; see [trigger.md](trigger.md).

Transitions and what each state switches on:

- INACTIVE to CRANKING on crank signal. During CRANKING: base dose from the main VE table scaled by Cranking fuel
  (0 % no change, 100 % double) [help: Enginestart#Cranking/Crankingfuel1]; Fuel TPS correction (anti-flood)
  [help: Enginestart#Cranking/FuelTPScorrection]; prime pulse on the first trigger edges, not visible in Injectors PW
  [help: Enginestart#Cranking/Primepulse]; Cranking ign. angle (`crankingIgnAnlge`, sbyte, divider 2, default raw 20
  = 10°) [def: crankingIgnAnlge]; Lambda target (`crankingLambdaTarget`, default 1.00 λ) [def: crankingLambdaTarget];
  start delay in crank revolutions, optional spark off during it [help: Enginestart#Cranking/Startdelay]
  [menu: Engine start/Cranking/Parameters/Disable spark when start delay]; no injection below Minimum oil pressure to
  start, ignored on an oil sensor error [help: Enginestart#Cranking/Parameters]; Cranking airflow drives the idle
  actuator [help: Enginestart#Cranking/Crankingairflow].
- CRANKING to AFTERSTART above Cranking threshold (`crankingThreshold`, rpm, default 400)
  [menu: Engine start/Cranking/Parameters/Cranking threshold] [def: crankingThreshold].
- AFTERSTART to RUNNING when the ASE value reaches 0 % or engine runtime passes the last X bin of the ASE table
  [help: Enginestart#Afterstart/ASEtable1]. The ASE table defaults to 0 % [def: aseTbl], which by that
  rule ends AFTERSTART at once.
- After leaving CRANKING: optional afterstart ignition lock (fixed angle for a time, then a restore rate in °/rev)
  [help: Enginestart#Afterstart/Ignitionlock], flag "Ign. afterstart lock" [logdef: ignAfterstartLock]; idle state
  "Afterstart delay" for `idleControlAfterstartDelay` (s, divider 10, default 0.5 s) [help: Idle#Idle]
  [menu: Idle/Activation/Afterstart delay].
- Any state to INACTIVE below Engine stall rev limit (`engineStallRevs`, default 60, minimum 60): fuel and spark stop
  [help: Enginestart#Cranking/Parameters] [def: engineStallRevs].

Overrun is a strategy, not an ECU state: Overrun status `overrunStatus` 0 Disabled, 1 Inactive - conditions not met,
2 Enter ignition ramp, 3 Active, 4 Exit ignition ramp, 5 Blocked by idle, 6 Blocked by ALS, 7 Blocked by blip,
8 Blocked by CC, 9 Blocked by rev match, 10 Blocked by DBW CAN control, 11 Disabled by switch [enum: overrunStatus].
In the ramps the angle moves towards or away from the overrun table and no fuel correction applies; in Active the
overrun ignition, fuel correction (-100 % = cut) and optional DBW table act; on exit an enrichment decays
[help: Overrun#Overrun]. Idle state `idleState`: 0 Inactive, 1 Armed, 2 Active, 3 Cranking, 4 DBW blend,
5 Afterstart delay, 6 Cycling idle, 7 DC overriden [enum: idleState]. Detail: [fuel-start.md](fuel-start.md),
[idle.md](idle.md), [protection.md](protection.md).

## 3. Fuel: from sensors to injector pulse

What V3 documents, in data-flow order. Combination rules (multiply or add) are not documented.

1. **Load source.** Fueling type (`fuelingType`): 0 Speed density, 1 Alpha-N, 2 Alpha-N with MAP multiplication,
   3 Alpha-N with MAP based ignition, 4 Alpha-N with MAP mult. and MAP based ignition; default 0
   [menu: Fueling/General/Fueling type] [enum: fuelingType]. Speed density uses MAP, IAT and RPM; Alpha-N uses TPS
   and RPM; the MAP multiplication variants multiply by MAP [help: Fueling#General]. Use MAP for Lambda target
   makes the Alpha-N types use MAP instead of TPS for the lambda target [help: Fueling#General].
2. **Air.** VE from VE table 1/2 (`veTable`: u12, divider 10, %, 16 x 20, X = load bins `mapBins`, Y = `rpmBins`,
   default 40.0 %) [def: veTable]. Charge temp from the Charge temp. table: 0 % = IAT, 100 % = CLT
   [help: Fueling#Corrections/Chargetemp_]. Log: VE, Charge temp, Estimated airflow [logdef: VE, chargeTemp, airFlow].
3. **Target.** Lambda trgt. 1/2 (`lambdaTable`, divider 100) [def: lambdaTable], log "Lambda target from table"
   [logdef: lambdaTargetFromTable]. Shifted by the warmup Lambda target corr. (an adder, negative = richer)
   [help: Enginestart#Warmup/Lambdatargetcorr_1] and by any correction whose "modify" is Lambda target
   (section 9). Final value: "Lambda target" with all corrections [help: Fueling#Fueling]. In CRANKING the cranking
   lambda target replaces it (section 2). A lower lambda target gives a larger dose
   [help: Enginestart#Cranking/Crankingfuel1].
4. **Fuel properties.** Injector size, displacement, regulator type (4 modes) and base pressure, fixed or sensed
   ethanol content [help: Fueling#General]. Effective fuel pressure feeds the dead-time table and, with a pressure
   sensor whose status is OK, a dose correction [help: Fueling#General] [logdef: effectiveFuelPressure, fprCorrection].
5. **Percentage corrections** (each 0 % = none in V3 [pdf: migration p8]): warmup, ASE, acceleration, BARO, IAT user,
   EGT, fuel temperature, ethanol, custom 1 to 3, timers, LC, ALS, flat shift, overrun, nitrous, cranking. Each has a
   flag in "Fuel active corr." and most a value channel (section 5) [logdef: fuelCorrWarmup, Warmup, BaroCorr].
6. **Closed loop.** Short term trim corrects towards the target, off by default [def: shortTermEnable]; see
   [lambda.md](lambda.md).
7. **Per cylinder.** Fuel trim tables 1 to 4 (sbyte, -50 to 50 %) assigned per cylinder [def: fuelTrim1Table];
   log "Injector 1..8 trim" [logdef: inj1Trim].
8. **Dead time.** Injectors cal. (`injOpeningTimeTbl`, ms, divider 32) over battery voltage (X) and effective fuel
   pressure (Y) [def: injOpeningTimeTbl] [help: Fueling#Injectors/Injectorscal_]. Log "Injectors cal. time" is the
   dead time "added to the Injectors PW value" [help: Fueling#Fueling] [logdef: InjOpeningTime].
9. **Output.** Injectors PW (`pulseWidth`, word, divider 62, ms), Injectors DC (/2 %), injection angle
   [logdef: pulseWidth, injDC, injectionAngle]. Lambda error mult. estimates the VE change needed, valid only in steady
   state without cuts or transients [help: Fueling#Fueling].

Model, scaling and every table: [fuel.md](fuel.md), [fuel-start.md](fuel-start.md), [lambda.md](lambda.md).

## 4. Ignition: table, corrections, strategies that replace the angle

- **Base.** Ign. table 1/2 (`ignTable`: sbyte, divider 2, `°BTDC`, 16 x 20, X = load, Y = RPM, default 10°);
  positive = before TDC [def: ignTable] [help: Ignition#Ign_tables]. The X axis is MAP for Speed density and the two
  "MAP based ignition" types, TPS for Alpha-N and Alpha-N with MAP multiplication [help: Ignition#Ign_tables].
  Log "Ignition From Table" [logdef: ignFromTable].
- **Adders** (negative = retard): Custom corr. 1 to 3 with a condition [help: Ignition#Corrections/Customcorr_1];
  timer correction [logdef: timerIgnCorr]; idle ignition correction [logdef: idlePIDIgnCorr]; user function action
  "Set ignition correction" [help: Functions#Functions]. Strategies flag themselves in "Ignition active corr.": TC,
  Idle, KS, Custom 1 to 3, LC, Rev limiter, Nitrous, Pit limit, Rolling LC, Ignition angle lock, ALS, FS, Timer,
  Lambda guard, Spark cut active, DSG, Rev Matching, User fn [help: Ignition#Corrections]
  [logdef: ignRTCCorr, ignKSCorr, userFnIgnCorr, ignSparkCutActive].
- **Replacing angles** (fixed value, not added): Cranking ign. angle [def: crankingIgnAnlge]; afterstart Lock angle
  [def: afterstartIgnitionLockAngle]; overrun Ignition angle table [help: Overrun#Ignitionangle1]; Ignition angle lock
  with Locked angle, under Primary trigger, for timing checks
  [menu: Ignition/Triggers/Primary trigger/Ignition angle lock] [help: Ignition#Triggers/Primarytrigger]; pit limiter
  Ignition angle [menu: Sport/Pit limiter/Parameters/Ignition angle];
  cycling idle Ignition angle [help: Idle#Cyclingidle]. Which wins when two are active is not documented.
- **Per cylinder, outside the logged angle.** "Ignition Angle" (`IgnAngle`, sbyte /2) is the final angle without
  cylinder trims and knock retard [help: MiscElements#log_Ignition] [logdef: IgnAngle]. Cylinder trims need cam-based
  full sync [help: Ignition#Corrections/Cylinderstrim]. Knock retard per cylinder shows in "Knock ign retard cyl 1..8"
  [pdf: migration p10] [logdef: knockIgnCorrCyl1].
- No global min/max clamp on the angle exists in the V3 menu [menu: Ignition/Ign. tables/Ign. table 1]; only each
  table's range bounds it.

Detail: [ignition.md](ignition.md), [knock.md](knock.md), [idle.md](idle.md).

## 5. Torque reduction: who cuts fuel or spark, read from a log

Cut source bitfields, list value N = mask 2^(N-1) (the help prints the masks) [help: Functions#Fn1]:

| Mask | `injCutSrc` "Fuel cut source 1" | `sparkCutSrc` "Spark cut source" |
| --- | --- | --- |
| 1 | TC | TC |
| 2 | Idle | Idle |
| 4 | LC | LC |
| 8 | Rev limiter | Rev limiter |
| 16 | Flat shift | Flat shift |
| 32 | Pit limiter | Pit limiter |
| 64 | ALS | ALS |
| 128 | Rolling start | Rolling start |
| 256 | Gear shift | Gear shift |
| 512 | Overboost | Overrun |
| 1024 | Oil press. cut | Cycling idle |
| 2048 | Stuck throttle | DSG |
| 4096 | Start / stop | |
| 8192 | Overrun | |
| 16384 | Overpressure | |

[enum: injCutSrc, sparkCutSrc] `injCutSrc2` "Fuel cut source 2": 1 Per inj. cut, 2 Cycling idle, 8 Cut over RPM
(list values 1, 2, 4) [enum: injCutSrc2] [help: Functions#Fn1]. Both cut sources are words in group "FC reason" or
"Ignition active corr." [logdef: injCutSrc, injCutSrc2, sparkCutSrc]. Example: `injCutSrc` 8200 = 8192 + 8 = Overrun
and Rev limiter together.

How to tell which strategy acted:

1. Cut sources above, read as bits. Several may be set at once.
2. Amount: "Fuel cut percent" (`fcProbability`) and "Spark cut percent" (`sparkCutPercent`), aggregated over all
   active strategies [logdef: fcProbability, sparkCutPercent] (help texts swapped, section 11). "Fuel Cut" yes/no
   [logdef: fuelCut] and "F.Fuel cut" [logdef: fuelCorrFC].
3. Hard limit: Active rev. limiter `activeRevLimiter` 0 None, 1 Limiter 1, 2 Limiter 2, 3 RPM fuel cut,
   4 Launch control, 5 Rolling start [enum: activeRevLimiter]; target source `revLimiterTargetSource` 0 None, 1 CLT,
   2 IAT, 3 Oil temp, 4 Custom, 5 Ethanol content, 6 User function, 7 CAN BUS, 8 Fuel pressure prot., 9 Launch
   control, 10 Rolling start [enum: revLimiterSource]. RPM Limit is a full fuel cut [help: Ignition#Revlimiters]
   [menu: Fueling/Fuel cut/RPM Limit]. Launch and rolling start drive the rev limiter mechanism with their own
   settings [help: Ignition#Revlimiters].
4. Retard and throttle: flags in "Ignition active corr." (section 4), "Gear shift torque reduction" %
   [logdef: gearShiftTorqueReduction], DBW Target source (section 6).

Cut type per strategy (texts and numbers per list; all default to spark):

| Strategy | Variable | Options (value) |
| --- | --- | --- |
| Rev Limiter 1, 2 | `revLimit1CutType`, `revLimit2CutType` | Spark 0, Fuel 1, Per cylinder fuel cut 2 [enum: revLimiterCutType] |
| Flat shift, Pit limiter, Launch | `flatShiftCutType`, `pitLimitTorqueReductionMode`, `lcCutType` | Spark 0, Fuel 1 |
| TC, ALS, Rolling start, gear shift, post-shift | `tcCutType`, `alsCutType`, `ralCutType`, `gearShiftTorqueCutType`, `downshiftPostshiftCutType` | Spark cut 0, Fuel cut 1 |
| Idle spark / fuel cut | `idleCutCutType` | Disable 0, Spark 1, Fuel 2 [enum: idleCutType] |
| Cycling idle | `cyclingIdleMode` | Cut fuel 0, Cut spark 1 |

[def: revLimit1CutType, flatShiftCutType, pitLimitTorqueReductionMode, lcCutType, tcCutType, alsCutType]
[def: ralCutType, gearShiftTorqueCutType, downshiftPostshiftCutType, idleCutCutType, cyclingIdleMode]
Per cylinder fuel cut drops cylinders one by one across the Control range below the target
[help: Ignition#Revlimiters/RevLimiter1]. Detail: [protection.md](protection.md), [motorsport.md](motorsport.md),
[motorsport-als-launch.md](motorsport-als-launch.md), [traction.md](traction.md), [gearbox.md](gearbox.md).

## 6. DBW target: sources and priority

DBW Target source `dbwTargetSource` [logdef: dbwTargetSource] [enum: dbwTargetSource]: 0 Target table, 1 Override,
2 Idle, 3 Idle blend, 4 DSG blip, 5 CAN control, 6 Launch control, 7 Cruise control, 8 Rev limiter, 9 Overrun,
10 Flat shift, 11 Rev matching, 12 Pit limiter, 13 ALS, 14 Rolling start, 15 Gear shift.

Published priority, highest first [help: DBW#DBW]: Override (DBW overrides), Rev limiters, Gear cut (cut and blip),
CAN control, Rev matching, DSG Blip, Overrun (disabled while cruise control is active), Launch control, ALS, Cruise
control, Rolling launch control, Flat shift, Idle, Idle blend, Target table. Pit limiter is a source but not in the
priority list. Cruise control is suspended while the table target is above the cruise target [help: DBW#DBW].
"DBW Override" bitfield: DC 1, TARGET 2 [enum: dbwOverride] [help: Functions#Fn1]. A TPS or PPS fault puts the throttle
in limp position with the motor unpowered [help: DBW#DBW]. Detail: [dbw.md](dbw.md).

## 7. Table switching and blending: which table is live

Tables switching/Parameters picks, per pair, a switch, a function, VTEC or Flex Fuel [help: Tablesswitching#Parameters]:

| Pair | Variable | List | Flex Fuel blend |
| --- | --- | --- | --- |
| VE 1/2, IGN 1/2, Lambda 1/2, Cranking fuel, ASE, Warmup | `tblsVE`, `tblsIGN`, `tblsLambda`, `tblsCranking`, `tblsASE`, `tblsWarmup` | `switchesTblFF` (Flex Fuel 253, VTEC 254) | yes |
| Overrun, CAM 1, CAM 2 | `tblsOverrun`, `tblsCAM1`, `tblsCAM2` | `switchesTbl` (VTEC 254) | no |

[def: tblsVE, tblsIGN, tblsLambda, tblsCranking, tblsASE, tblsWarmup, tblsOverrun, tblsCAM1, tblsCAM2]
[enum: switchesTblFF, switchesTbl] All default 0 None: table 1 only.

- Flex Fuel blend: Blending % = FF blend table at the ethanol content; result = table 1 x Blending % + table 2 x
  (100 % - Blending %) [help: Tablesswitching#FFVEblend, Tablesswitching#FFIgnblend]. Default blend tables run from
  100 % at the first ethanol bin to 0 % at the last [def: tblsVEBlend, tblsFFIgnBlend].
- Log: FF Blend VE, IGN, Lambda, Warmup, Cranking Fuel, ASE (100 % = table 1); with a switch or function they show only
  100 or 0 [help: Tablesswitching#Tablesswitching] [logdef: ffBlendVE, ffBlendIgn, ffBlendAFR]. "VE table index",
  "Overrun tables index", "VVT CAM1/CAM2 table index": 0 Table 1, 1 Table 2 [enum: tableIdx]
  [logdef: veTableIdx, overrunIdx, cam1Idx]. "Tables set" [logdef: tablesSet], "ALS tables set" 0 = "1",
  1 = "2" [enum: tblSet].
- Other pairs with their own switch: Rev Limiter 1/2 (`revLimitersSwitchInputs`)
  [menu: Ignition/Rev limiters/General/Rev limiter switching input]; boost tables blend or switch
  [def: boostSwitchMode];
  DBW characteristic blend, where 0 % = characteristic 1 and 100 % = characteristic 2, the reverse of the FF blend
  channels [help: DBW#logGroup_DBW] [logdef: dbwBlendPercent].
- Which switch state selects table 2 is not stated; that active = table 2 is [assumed]. Detail: [fuel.md](fuel.md),
  [vvt.md](vvt.md), [boost.md](boost.md).

## 8. From raw input to switch, function, timer and strategy

1. **Pin to channel.** Analog input: pull-up/down and a digital filter (`an1DigitalFilter`: 500Hz (no filter) 0,
   50Hz 1, 25Hz 2, 10Hz 3, 5Hz 4, 2Hz 5, 1Hz 6) [def: an1DigitalFilter] [enum: digitalFilter]; the filter delays the
   signal [help: Sensorsandinputs#Analoginputs]. Logged as "Analog N" in V.
2. **Channel to switch.** User switch 1 to 8: an input from `switchesInputs` (Analog input 1 (B31) is 7, Analog input 2
   (B4) is 6, CAN analog 200 to 211, CAM 1 23, CAM 2 24, VSS 25, Flex fuel 26, Rx switch 27) plus Invert
   [def: switchInput1, invertSw1] [enum: switchesInputs]. Other kinds: 3 built-in switches, latching (4 positions),
   rotary (up to 10), MUX (3 on one input), clutch and brake, Rx switch (active high), CAN and BT switches
   [help: Sensorsandinputs#Switches]. The voltage at which an analog input reads as on is not documented.
3. **Switch to strategy.** Strategies take a number from a switch list: in `switches` Switch 1 (B10) 1, User switch 1
   4, Fn 1 20, MUX 40, CAN switch 1 50, Latching switch 1 A 90, BT switch 1 120, Brake pedal 251, Clutch pedal 252,
   Rx switch 253, Always active 255 [enum: switches].
4. **Functions.** Fn 1 to 12: operators on log channels grouped by AND, groups joined by OR; result 0 or 1 whatever
   the action; actions Set output only, Set rev limiter (lowest RPM wins), Set ignition correction, Set check engine
   [help: Functions#Functions]. 25 Hz, F1 to F12 in order, so Fn 1 reading Fn 2 sees the previous pass [assumed from
   the order]. A function feeds strategies as a switch (Fn 1 = 20), as a correction condition (Fn 1 = 1, Always active
   = 99 in `fuelCorrTrigger`) or as a timer trigger (Fn 1 = 1 in `timerTrigger`) [enum: fuelCorrTrigger, timerTrigger].
   Detail: [functions.md](functions.md).
5. **Timers.** Timer 1, 2 run while their trigger function is 1, up to 12.5 s; the Drag race timer needs its trigger
   (Fn, Clutch 100, Trans-brake 101) and an activation switch [help: Timers#Timers] [enum: dragRaceTrigger]. Fuel,
   ignition and boost correction tables follow the chosen timer only while its function is 1; flags "F.Timer
   correction", "I.Timer correction", channel "Active timers" (1 Timer 1, 2 Timer 2, 4 Drag) [help: Timers#Timers]
   [logdef: activeTimers]. Fuel corr. modify picks Lambda target (default) or Injectors PW
   [menu: Timers/Parameters/Fuel corr. modify].
6. **CAN.** Rev limiter target via CAN when "CAN BUS target control" is active; without a frame for 500 ms the CAN
   target becomes 20,000 RPM [help: Ignition#Revlimiters/General]. Brake and clutch inputs can be CAN-BUS (254)
   [enum: switchesPlusCANBUS]. Detail: [inputs-switches.md](inputs-switches.md), [can.md](can.md).

## 9. Defaults that act

A new V3 project (definition defaults, raw values converted):

| Item | Default | Effect |
| --- | --- | --- |
| RPM Limit | 6000 rpm | Full fuel cut above it [def: rpmLimit] |
| Fuel cut above pressure, delay | 400 kPa, 0 ms | Fuel cut above 400 kPa MAP [def: fuelCutAbovePressure, fuelCutAbovePressureDelay] |
| CLT, IAT, oil, ethanol, custom rev limit tables | 15000 RPM | No soft limiter below RPM Limit [def: revLimiterCLTTarget, revLimiterCustomTarget] |
| Every cut type | Spark (0) | Section 5; rev limiters at 90 % cut, 300 rpm range [def: revLimit1CutPercent, revLimit1ControlRange] |
| Custom corr. 1 to 3, IAT user corr., timer fuel corr. modify | Lambda target (0) | They shift the target, not the pulse [def: customFuelCorrectionModify, customIATCorrectionModify, customTimerCorrectionModify] |
| Fuel TPS correction | 0, 0, -11, -35, -65, -100 % at TPS 0, 50, 70, 85, 95, 100 % | Cranking fuel removed at open throttle [def: TPSScaleTbl, tpsCrankingBins] |
| Warmup 1 | up to +57 % (hex 39) at the coldest bin | Warmup enrichment acts [def: warmupTbl] |
| Lock during acc. enrichment | on | Short term trim held during acc. enrichment once enabled [def: shortTermLockDuringAccEnrch] |
| Use built in MAP; MAP analog input | on; Internal MAP analog input | [def: useBuiltInMap, mapAnalogIn] |
| CLT, IAT pullup 2K2; CAN terminator 120Ohm | on | [def: cltPullup, iatPullup, canBusTerminator] |
| Brake, Clutch pedal switch input | CAN-BUS (254) | Pedal state expected from CAN [def: brakePedalInput, clutchPedalInput] |
| Cranking threshold, stall limit, angle, lambda | 400, 60, 10°, 1.00 λ | [def: crankingThreshold, engineStallRevs, crankingIgnAnlge, crankingLambdaTarget] |
| VE, ignition, lambda tables | 40.0 %, 10°, 1.00 λ flat | [def: veTable, ignTable, lambdaTable] |

Off by default: Overrun, Short term trim, knock action, Lambda guard, Overboost protection, oil pressure cut, TC, pit
limiter, cruise control, afterstart ignition lock, baro correction, EGT correction, async acc. enrichment, flex fuel
sensor, delayed turn off [def: overrunEnable, shortTermEnable, knockActionActive, lgEnable, boostCutEnable]
[def: oilPressureCutEnable, tcEnable, pitLimitEnabled, cruiseControlEnable, afterstartEnableIgnLock, enableBaro]
[def: enableEGTCorrection, accEnableAsync, ffEnableFFSensor, dtoEnable]. Overrun is the strategy that cuts fuel on
a closed pedal [help: Overrun#Overrun]; while it is off nothing does. Detail per subject: [protection.md](protection.md), [base-map.md](base-map.md).

## 10. Value conventions that surprise

- **0 means none (V3), 100 meant none (V2).** V3 correction tables are 0 % = no correction; V2 used 100 % for most
  [pdf: migration p8]. Storage is unsigned with `offset="-100"` (40 symbols; 10 more use -40, 2 use 0)
  [def: warmupTbl, overrunFuel, crankingCorrTbl]. Project table data already holds the shifted value, signed hex: `TPSScaleTbl` data `-32 -64` =
  -50, -100 % [maps: AUDIA3_R32_BUB_FW_3_057_V1]; see [project-file.md](project-file.md).
- **Offset in raw units.** Short term trim: word, divider 16, offset -1600, gauge -100..100 %, so shown =
  (raw - 1600) / 16 [logdef: shorTermTrim] [assumed from the range]. Lambda error mult. has `offset="1"` with
  divider 2 [logdef: lambdaErrorMult]; its meaning is not documented.
- **Negative dividers.** `divider="-2"`, `-5`, `-10`, `-100` occur [def: upshiftTimeout, engineTorqueNm,
  maxEngineTrqNmINV] [logdef: revMatchTargetRPM, canEGT1, gpsSpeed]. Gauge ranges (ubyte /-100 rpm gauged to 15000,
  ubyte /-5 Nm to 1250) fit shown = raw x |divider| [assumed].
- **Raw min, max, default.** Limits and defaults in the definition are raw: Cranking ign. angle min -10, max 50,
  default 20 = -5°, 25°, 10° [def: crankingIgnAnlge]. Some defaults are already shifted: `overrunFuel` min 0, max 250
  (raw) but default -100 (shown) [def: overrunFuel]. Hex defaults appear without `defHex` (`aseRuntimeBin` "0 5 A 14
  28 50", `revLimiterCLTTargetBins` "-28 00 3c 5f 73" = -40, 0, 60, 95, 115 °C) [def: aseRuntimeBin,
  revLimiterCLTTargetBins]. Non-numeric defaults exist ("true", "false", "-")
  [def: dsgKickdownEnable, rotarySwitch1Input].
- **List numbers differ per list.** Fn 1 is 20 in `switches`, 1 in `fuelCorrTrigger` and `timerTrigger`; Always
  active is 255 or 99; 99 in `switches` is Latching switch 3 B; 253 is Rx switch in `switches` but Flex Fuel in
  `switchesTblFF`; Spark is 0 in rev limiter lists and 1 in `idleCutType` [enum: switches, fuelCorrTrigger,
  switchesTblFF, idleCutType]. Analog input numbers in `switchesInputs` run 7, 6, 5, 4, 11, 13 for inputs 1 to 6
  [enum: switchesInputs].
- **Definition `max` below its own list.** `fuelingType` max 1 (5 options); `idleCutCutType` max 1 (Fuel = 2);
  `injAngleCtrl` max 1 (value 2 exists); `an1DigitalFilter` max 5 (1Hz = 6); `revLimitCanBusControlCondition` max 1;
  `fuelCustomCorrTrigger` max 2 (Always active = 99); `timer1Trigger` max 3 (Fn 12 = 12)
  [def: fuelingType, idleCutCutType, injAngleCtrl, an1DigitalFilter, revLimitCanBusControlCondition]
  [def: fuelCustomCorrTrigger, timer1Trigger]. Read the paramlist, not min/max, to decode.
- **Odd units and blanks.** `revLimitersSwitchInputs` has unit "%", min 20, no default [def: revLimitersSwitchInputs];
  `crankingThreshold` and `engineStallRevs` have no unit [def: crankingThreshold, engineStallRevs].
- **Lambda scaling differs** between channels: Lambda target /1600, Lambda target from table /100 [logdef: lambdaTarget,
  lambdaTargetFromTable].

## 11. Contradictions in the vendor files

| Topic | Source A | Source B | Note |
| --- | --- | --- | --- |
| Cranking dose | "taken directly from Cranking fuel table" [pdf: guide3 p17] | VE-based dose scaled by Cranking fuel [help: Enginestart#Cranking/Crankingfuel1] | Table is "VE scale", offset -100 [def: crankingCorrTbl]; help fits |
| RPM Limit vs rev limiter | Fuel cut RPM below the rev limiter [help: Fueling#Fuelcut] | Rev limiters below RPM Limit [help: Ignition#Revlimiters] | Second fits a full-cut backstop |
| Cut percent texts | Spark cut percent = injector cut, Fuel cut percent = ignition cut [help: Ignition#Revlimiters/logGroup_Revlimiters] | Spark cut percent = ignition events cut [help: MiscElements#log_Ignition] | Swapped in the first |
| Overrun status 10 | "Blocked by DBW CAN control" explained as rev matching [help: Overrun#Overrun] | List text [enum: overrunStatus] | Copy error; 11 Disabled by switch missing in help |
| Launch control | Cut PID, Ignition PID, exit angle and cut settings [help: Sport#Launchctrl_/CutPID, Sport#Launchctrl_/IgnitionPID, Sport#Launchctrl_/Strategyexit] | `lcCutKP`, `lcIgnKP`, `lcExitIgnAngle` last in 3_056; absent from 3_057 on [client: XML/Project/version3_056.xml] | Help describes settings removed in 3.057 |
| Other help-only settings | Rolling start PID and limits (`ralP`, `ralMaxSC`) [help: Sport#Rollingstart]; EWG PID [help: Boost#EWG/Parameters]; `shortTermDisableDuringAccEnrch` [help: Fueling#Shorttermtrim/Parameters]; `customNitrousCorrectionModify` [help: Fueling#Corrections/General] | Not in 3.061 [client: XML/Project/version3_061.xml] | Last present 3_022, 3_029, 3_026, 3_045 [client: XML/Project/version3_045.xml] |
| Channel names | "I.Soft Rev Limiter Correction" [help: Ignition#Corrections]; "Idle air %" as `idleDC` [help: Idle#logGroup_Idle]; "ALS Active" `alsActive` [help: Sport#ALS/logGroup_ALS] | "I.Rev limiter correction", `idleAirflow`, no `alsActive` [logdef: ignSRLCorr, idleAirflow] | Renamed or removed channels |
| Rev limiter target source | List ends at Fuel pressure prot.; "Function", "Ethanol" [help: Ignition#Revlimiters/logGroup_Revlimiters] | Adds Launch control 9, Rolling start 10; "User function", "Ethanol content" [enum: revLimiterSource] | Use the list |
| VVT status | No value 6 [help: Functions#Fn1] | 6 Active - Target override [enum: vvtStatus] | Help list older |
| Log rates | 25, 50, 100 or 200 Hz [pdf: guide3 p47] | Analog 4 at 250 Hz [pdf: migration p5] [help: Sensorsandinputs#Analoginputs] | `logFreqMult` 10 [logdef: analogIn4] |
| Function rate | 25 Hz, "same as the log channels" [help: Functions#Functions] | Several log rates (row above) | 25 Hz is the base log rate |
| Timer length | Max 12.5 s [help: Timers#Timers] | Timer channels ubyte /10 s (to 25.5) [logdef: timer1] | Channel range wider than the stated limit |

## 12. What the sources do not settle

| Question | Test that settles it |
| --- | --- |
| V3 fuel equation: corrections multiplied or added | Steady cell, log Injectors PW with one correction active, then two; compare ratios |
| Whether Injectors PW includes dead time | Change Injectors cal. by a known amount at idle; watch Injectors PW move by that amount or not |
| How a % correction acts on the lambda target ("modify" = Lambda target) | Custom corr. 1 at +10 % Always active; compare Lambda target with Lambda target from table |
| Sum and order of ignition adders, priority of replacing angles | Log Ignition Angle, Ignition From Table and every correction value; compare the difference with their sum; enable two replacing strategies at once |
| What sets "Overpressure", "Cut over RPM", "Per inj. cut" | Trigger Fuel cut above pressure, RPM Limit, per cylinder fuel cut one at a time; read `injCutSrc`, `injCutSrc2` |
| Which switch state selects table 2 | Toggle the switch with the engine off; read VE table index |
| On/off voltage of an analog user switch | Sweep the input voltage; log the user switch |
| Negative divider = multiply | Enter a known value in the client; compare with the raw value in the saved file |
| Lambda error mult. `offset="1"` | Compare the channel with Lambda / Lambda target in a steady log |
| Fuel and spark in DELAYED TURN OFF | Log ECU State, Injectors PW and dwell after key-off with Delayed turn off on |
| Whether Pit limiter ranks in the DBW priority | Pit limiter with Override DBW active together with another source; read DBW Target source |
| Loop rates of fuel, ignition, idle, boost, DBW | Not testable from logs at 25 to 250 Hz; ask the vendor |

## 13. Where V2 and Classic publish formulas

These are V2 or Classic only. V3 publishes no equivalent (section 1).

- V2 fuel: Speed density PW = INJ_CONST x VE(map,rpm) x MAP x AirDensity x Corrections / LambdaTrgt + AccEnrich +
  InjOpeningTime; Alpha-N without MAP, Alpha-N with MAP multiplication with it; Corrections = Baro x Warmup x ASE x EGO
  x KS x NITROUS x IAT (multiplied); INJ_CONST is the stoichiometric time at MAP 100 kPa, IAT 21 °C, VE 100 %
  [help2: Fuelling_General.html]. Classic: the same without "/ LambdaTrgt" [help1: Fuelling_General.html]
  [pdf: manual-classic p55, p57].
- V2 ignition: Angle = IGN(load,rpm) + CYLCorr + IATCorr + CLTCorr + KSCorr + IDLECorr + LCCorr + Nitro(load,rpm) +
  TPSvsMAP(tps,MAP); the CLTCorr line says "intake air temperature", a vendor typo [help2: IgnitionStrategies.html].
  Classic help has the same [help1: IgnitionStrategies.html]; the Classic manual stops at LCCorr
  [pdf: manual-classic p81].
- V2 correction tables mostly use 100 % = none [pdf: migration p8]. Line differences:
  [migration-v2-v3.md](migration-v2-v3.md), [firmware-versions-v2-classic.md](firmware-versions-v2-classic.md).

## 14. Flaws to look for

- A V3 project or reasoning built on the V2 equation or on 100 % = no correction (sections 10, 13).
- `injCutSrc` read as an enumeration instead of bits; values like 8200 are two strategies (section 5).
- Cuts that sound rough or pop: every cut type defaults to Spark (sections 5, 9).
- Engine hits a hard fuel cut at 6000 rpm: RPM Limit left at its default; rev limiter tables at 15000 never act
  (section 9).
- Fuel cut at 400 kPa MAP with 0 ms delay on a high-boost engine (section 9).
- No deceleration fuel cut at all: Overrun off by default (section 9).
- Cranking with the throttle open gets no fuel: Fuel TPS correction default (section 9).
- Custom fuel corrections that seem to do nothing with short term trim off: "modify" left at Lambda target, or
  condition left at Disable (sections 8, 9).
- Brake or clutch dependent strategies dead: pedal inputs default to CAN-BUS with no CAN source (section 9).
- Ignition Angle compared with a timing light while knock retard or cylinder trims act: they are not in that channel
  (section 4).
- Ignition angle lock left on after a timing check: flag "I.Ignition angle lock" set (section 4).
- A switch-selected table judged by table 1 while VE table index shows 1, or an FF blend read with the DBW blend
  convention (section 7).
- A function chain where Fn 1 reads Fn 2: one 40 ms pass of lag (section 8).
- A drop-down decoded with another list's numbers (Fn 1 = 20 vs 1) or rejected by its definition `max` (section 10).
- Help text taken as the 3.061 menu: launch control PID and exit settings no longer exist (section 11).
