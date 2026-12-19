# EMU Black: ignition angle, coils, dwell and spark cut

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Units, signs and storage
- 2. Firing order and ignition events
- 3. Ignition outputs and coil types
- 4. Dwell
- 5. Ignition tables and table switching
- 6. How the final angle is built
- 7. Corrections, one by one
- 8. Ignition angle lock, cranking, afterstart lock, output test
- 9. Spark cut and the rev limiter's ignition part
- 10. Log channels
- 11. Base maps and presets as observations
- V2 and Classic differences
- Flaws to look for

Scope: from the TDC reference to the spark. Trigger decoding, First trigger tooth, Trigger angle and the
Scope: [trigger.md](trigger.md). Knock retard: [knock.md](knock.md). Idle ignition control: [idle.md](idle.md).
Launch, ALS, rolling start, pit limiter, flat shift: [motorsport.md](motorsport.md). Gear shift torque
reduction, DSG, rev matching: [gearbox.md](gearbox.md). Traction control: [traction.md](traction.md).
Nitrous: [nitrous.md](nitrous.md). Rev limiters beyond the ignition part: [protection.md](protection.md).
Output driver limits and pins: [hardware.md](hardware.md), [pinouts.md](pinouts.md).

## 1. Units, signs and storage

- Displayed value = raw / divider. Angles are almost all stored with divider 2, so 0.5° steps (raw 20 =
  10.0°) [def: ignTable, ignitionTrim1, customIgnitionCorrection, lockIgnitionAngle, crankingIgnAnlge].
- Absolute angles: unit `°BTDC`, positive = spark before TDC, negative = after TDC, 0 = at TDC
  [def: ignTable; help: Ignition#Ign_tables, Ignition#Ign_tables/Ign_table1]. The log channel
  `IgnAngle` uses the same unit [logdef: IgnAngle].
- Corrections: unit `°`, positive = advance, negative = retard (cylinder trims, custom corrections,
  function correction) [help: Ignition#Corrections/Cylinderstrim, Ignition#Corrections/Customcorr_1;
  help: Functions#Functions]. The rev limiter "Ignition retard" is stored as a positive number (0 to
  50°) that means retard [def: revLimit1IgnRetard; help: Ignition#Revlimiters/RevLimiter1].
- `min`/`max` in the definition are raw values: `ignTable` raw -120..120 = -60.0..+60.0° [def: ignTable].
- Project files store variables as decimal raw values and table data as hexadecimal raw values
  (`ignTable` cell `4E` = 78 raw = 39.0°) [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Look up any name with `emublack_project.py explain <name>`; print a table with `show`.

## 2. Firing order and ignition events

Menu `Ignition/Firing order` [menu: Ignition/Firing order].

| Display name (variable) | Range, options | Notes |
| --- | --- | --- |
| Number of cylinders (`numCylinders`) | 2 to 8, default 4 | also used by injection [def: numCylinders; help: Ignition#Firingorder] |
| 1 ... 8 (`firingOrder1`..`firingOrder8`) | 0 "None", 1 "Cylinder 1" ... 8 "Cylinder 8" | cylinder fired at the Nth event [enum: cylinderIdx; help: Ignition#Firingorder] |
| Invert phase (`ignInvertPhase`) | bool, default 0 | moves the spark by 360° of the cycle [def: ignInvertPhase; help: Ignition#Firingorder] |

- The firing order drives the sequence of both spark and injection events [help: Ignition#Firingorder].
- In V3 the cylinder-to-output wiring does not have to follow the firing order: firing order is set
  here, and each cylinder gets its own output under Coils (section 3) [pdf: guide3 p84, p87; pdf: migration p8].
- Spark in the wrong stroke (backfire, stall during cranking): enable Invert phase [pdf: guide3 p87, p88].
- The Trigger wizard can fill the trigger, firing order, coil assignment and injectors for listed
  engines [help: Ignition#Triggerwizard; client: XML/triggers/2JZ VVTI.xml]. Details: [trigger.md](trigger.md).

## 3. Ignition outputs and coil types

Menu `Ignition/Coils/Ignition outputs` [menu: Ignition/Coils/Ignition outputs].

| Display name (variable) | Options (value "text") | Default |
| --- | --- | --- |
| Spark distribution (`sparkDistribution`) | 0 "Coils", 1 "Distributor", 2 "Dual distributor" [enum: sparkDistribution] | 0 |
| Coils type (`coilsType`) | 0 "Coils with built in amplifier", 1 "Coils without amplifier", 2 "CDI pulse, spark at falling", 3 "CDI pulse, spark at rising" [enum: coilsType] | 1 |
| Mode (`ignOutputsMode`) | 0 "Sequential", 1 "Wasted spark", 2 "Wasted spark only during cranking" [enum: ignOutputsMode] | 0 |
| Cylinder 1 ... 8 (`ignCyl1`..`ignCyl8`) | 0 "None", 1 "Ignition output 1 (15A, G8)", 2 "Ignition output 2 (15A, G16)", 3 "Ignition output 3 (15A, G9)", 4 "Ignition output 4 (15A, B14)", 5 "Ignition output 5 (15A, B1)", 6 "Ignition output 6 (15A, G1)" [enum: ignitionOutputs] | none given |

- Spark distribution tells the ECU how to time the start of dwell [help: Ignition#Coils/Ignitionoutputs].
- Coils type, as the help describes the signal [help: Ignition#Coils/Ignitionoutputs]:
  - "Coils with built in amplifier": active coils or an external igniter; charge starts on the rising
    edge of the output signal, spark on the falling edge.
  - "Coils without amplifier": passive coils; the output pulls low to charge. Up to 15 A, so never two
    passive coils on one output. Two active coils on one output are allowed [help: Ignition#Coils].
  - "CDI pulse, spark at falling" / "spark at rising": for CDI modules; spark on that edge, then the
    module's capacitor recharges.
- The definition gives `coilsType` max 2, so value 3 "CDI pulse, spark at rising" lies outside its own
  min/max [def: coilsType]. Whether the client accepts it is not documented.
- A wrong coil type can give no spark even with a correct trigger [help: Ignition#Coils]. Guide step:
  passive coils = "Coils without amplifier", active coils or module = "Coils with built in amplifier"
  [pdf: guide3 p78].
- Mode [help: Ignition#Coils/Ignitionoutputs]:
  - "Sequential": one spark per cylinder per cycle in firing order (needs cam phase, see [trigger.md](trigger.md)).
  - "Wasted spark": coils paired by the firing order.
  - "Wasted spark only during cranking": pairs during cranking, full sequential after cam sync. Needs a
    primary trigger that fixes crank position within one revolution (help examples 60-2, 36-1, 24+1).
    Engine start help gives the same use: start without waiting for cam sync [help: Enginestart#Enginestart].
- Cylinder N: the output that drives the coil of cylinder N. The help suggests cylinder 1 on IGN 1,
  cylinder 2 on IGN 2 and so on [help: Ignition#Coils/Ignitionoutputs].
- 8 cylinder slots, 6 ignition outputs [def: ignCyl8; enum: ignitionOutputs]. How a wasted spark pair
  is mapped to outputs when two cylinders share one output is not documented beyond "paired according to
  the firing order".
- Wiring pictures for passive and active coils: help images `ignition/coilsPassive.png`,
  `ignition/coilsActive.png` [help: Ignition#Coils].

## 4. Dwell

Menu `Ignition/Coils` [menu: Ignition/Coils].

| Table (variable) | Size, X axis | Storage, unit | Range | Default |
| --- | --- | --- | --- | --- |
| Coil dwell time (`dwellTime`) | 12, `vbattVBins` battery V | ubyte, divider 20, `ms` | raw 10..250 = 0.5..12.5 ms | see below [def: dwellTime] |
| Dwell RPM corr. (`dwellRPMCorr`) | 20, `rpmBins` | ubyte, offset -100, `%` | raw 50..150 | 0 [def: dwellRPMCorr] |
| Dwell MAP corr. (`dwellMAPCorr`) | 16, `mapBins` | ubyte, offset -100, `%` | raw 25..200 | 0 [def: dwellMAPCorr] |

- `vbattVBins`: word, divider 37, default `DE`..`275` hex = 6.0 to 17.0 V in 1 V steps [def: vbattVBins].
- `dwellTime` default (6 to 17 V): 12.5, 9.05, 6.6, 5.55, 4.5, 4.25, 3.75, 3.4, 3.05, 2.6, 2.4, 2.2 ms
  [def: dwellTime].
- Lower battery voltage needs longer dwell; too short gives a weak spark, too long heats the coil
  [help: Ignition#Coils/Coildwelltime].
- Dwell RPM corr. and Dwell MAP corr.: 0 = no correction, positive lengthens dwell, negative shortens
  [help: Ignition#Coils/DwellRPMcorr_, Ignition#Coils/DwellMAPcorr_]. Typical uses per help: more dwell at
  low RPM, more dwell at high MAP (boost).
- The scaling of these two is not fully clear: the definition has `offset="-100"` with raw min 50 / max
  150 (RPM) and 25 / 200 (MAP), the default is 0 and base maps store `0` for "no correction"
  [def: dwellRPMCorr, dwellMAPCorr; maps: AUDIA3_R32_BUB_FW_3_057_V1]. The editable range is probably
  -50..+50% (RPM) and -75..+100% (MAP) [assumed]; confirm by entering the limit in the client and
  reading the saved project.
- Shared axes: `dwellRPMCorr` uses `rpmBins` and `dwellMAPCorr` uses `mapBins`, the same breakpoints as
  Ign. table 1 and VE table 1. Changing those axes moves the dwell corrections too [def: dwellRPMCorr,
  dwellMAPCorr, ignTable, veTable].
- Coils dwell wizard (`Ignition/Coils/Coils dwell wizard`): fills `dwellTime` from a coil preset. It does
  not store which coil was chosen, so pick the coil again on every run [menu: Ignition/Coils/Coils dwell
  wizard; help: Ignition#Coils/Coilsdwellwizard]. Its "Sensor type" field (`coilType`) is not a project
  variable [def: coilType is absent].
- Presets come from `<coils>` in `XML/Sensors.xml`: 14 entries, each 12 hex raw values for the 12
  voltage bins [client: XML/Sensors.xml]:
  Bosch double fire 0 221 503 002 (5 A / 7 A), 0 221 503 407 (5 A / 7 A), Bosch P35 0 221 504 030
  (5 A / 7 A), Bosch P65 0 221 50 40 24 (5 A / 7 A), Magneti Marelli BAE 801, Magneti Marelli BAEQ029,
  NGK U5014 (10A), NGK U5018 48061 (8A), BMW BOSCH 0 221 504 464, VW 06E 905 115 E.
  Example: "VW 06E 905 115 E" = 7.15 ms at 6 V, 2.1 ms at 14 V, 1.65 ms at 17 V.
- Three presets hold first values above the table maximum of 250 raw (`10E`, `106`, `12C` = 13.5, 13.1,
  15.0 ms at 6 V) [client: XML/Sensors.xml; def: dwellTime]. Whether the wizard clips them is not
  documented.
- Test outputs limits coil on-time to 20 ms per cycle [pdf: guide3 p69]. A running-engine overdwell
  limit is not documented; the log flag `overdwell` shows when the requested dwell did not fit between
  events, critical with a distributor at high RPM [help: MiscElements#log_Ignition; logdef: overdwell].

## 5. Ignition tables and table switching

Menu `Ignition/Ign. tables`: Ign. table 1 (`ignTable`), Ign. table 2 (`ignTable2`) [menu: Ignition/Ign. tables].

| Property | Value |
| --- | --- |
| Size | 16 X (load) by 20 Y (RPM); X runs fastest in `data`: 16 values per RPM row [def: ignTable; maps: AUDIA3_R32_BUB_FW_3_057_V1] |
| Storage | sbyte, divider 2 (0.5° steps), unit `°BTDC`, raw -120..120 = -60..+60°, default raw 20 = 10.0° in every cell [def: ignTable, ignTable2] |
| X breakpoints | `mapBins`: 16 words, kPa, default 20, 30, 40, 50, 70, 90 ... 270, 290 kPa [def: mapBins] |
| Y breakpoints | table 1 `rpmBins`, table 2 `rpmBins2`: 20 words, default 750, 1000, 1250, 1500, 2000 ... 9500 rpm [def: rpmBins, rpmBins2] |

- Load axis follows `Fueling/General/Fueling type` (`fuelingType`) [help: Ignition#Ign_tables; enum: fuelingType]:
  "Speed density" MAP; "Alpha-N" TPS; "Alpha-N with MAP multiplication" TPS; "Alpha-N with MAP based
  ignition" MAP; "Alpha-N with MAP mult. and MAP based ignition" MAP. The definition names only
  `mapBins` as X; which breakpoints the TPS case uses is not documented (`tpsBins`, 16 words, divider
  10, % exists) [def: tpsBins]. See [fuel.md](fuel.md).
- Shared axes: `veTable` uses `mapBins` + `rpmBins`, `veTable2` uses `mapBins` + `rpmBins2` [def: veTable,
  veTable2]. Rescaling the VE axes rescales the ignition table axes; cell values stay where they were.
- These tables are the base angle only; active strategies change the final value. The values are only
  valid when the primary and secondary trigger give the correct base angle [help: Ignition#Ign_tables].
- The maximum possible advance is limited by the trigger angle setup [pdf: guide3 p81]. See [trigger.md](trigger.md).

Table switching: `Tables switching/Parameters/Switch IGN tables` (`tblsIGN`), default 0 [menu: Tables
switching/Parameters; def: tblsIGN]. Options [enum: switchesTblFF]: 0 "None", 254 "VTEC", 253 "Flex
Fuel", 1..3 "Switch 1 (B10)", "Switch 2 (B23)", "Switch 3 (B36)", 4..11 "User switch 1..8", 20..31
"Fn 1..12", 40..42 "MUX switch 1..3", 120..127 "BT switch 1..8", 50..69 "CAN switch 1..20", 70..89
"CAN switch 1..20 inverted", 90..105 "Latching switch 1 A" .. "Latching switch 4 D". Switches: [inputs-switches.md](inputs-switches.md).

- Flex Fuel blend: table `FF Ign blend` (`tblsFFIgnBlend`), 9 cells, ubyte divider 2, %, X
  `flexFuelEthanolContentBins` (ubyte divider 2: default 0, 11.5, 22.5, 34, 45, 56.5, 67.5, 79, 90 %
  ethanol) [def: tblsFFIgnBlend, flexFuelEthanolContentBins]. Default blend 100, 87, 75, 62, 50, 37, 25,
  12, 0 % [def: tblsFFIgnBlend].
- Formula: angle = table 1 x blend + table 2 x (100% - blend). Blend 100% = all table 1
  [help: Tablesswitching#FFIgnblend]. With a switch or function instead of Flex Fuel, the log channel
  "FF Blend Ign." reads only 100% (table 1) or 0% (table 2) [help: Tablesswitching; logdef: ffBlendIgn].

## 6. How the final angle is built

- V3 publishes no formula. What is documented:
  - "Ignition Angle" (`IgnAngle`) is the final calculated angle, but cylinder trims and knock
    corrections are not in it [help: MiscElements#log_Ignition]. Knock acts per cylinder and shows in
    "Knock ign retard cyl 1..8" [pdf: migration p10; logdef: knockIgnCorrCyl1].
  - "Ignition From Table" (`ignFromTable`) is the value read from the ignition table(s), after the
    Flex Fuel blend [help: MiscElements#log_Ignition] [assumed for "after the blend"].
  - Each active correction raises a yes/no flag in the log group "Ignition active corr." (section 10).
  - Some strategies replace the angle instead of adding to it: Ignition angle lock, afterstart lock,
    cranking angle, overrun ignition table, pit limiter "Ignition angle" (`pitLimitIgnition`, `°BTDC`)
    [help: Enginestart#Afterstart/Ignitionlock, Overrun; def: pitLimitIgnition]. Whether launch "Ignition
    angle" (`lcIgnitionAngleTable`, unit `°`, -30..+10°) replaces or adds is in [motorsport.md](motorsport.md).
  - The angle actually fired is visible per cylinder in the Scope: dashed line = expected angle, real
    spark angle and dwell length are printed [pdf: guide3 p56].
- Order of addition, priority between replacing strategies, and the sum of several active corrections
  are not documented. Test: log `IgnAngle`, `ignFromTable` and the correction value channels together
  and compare `IgnAngle - ignFromTable` with the sum of the values.
- Global min/max clamps on the final angle: none found in the V3 definition (no limit variable under
  `Ignition`) [menu: Ignition]. The only bounds are each table's range.

## 7. Corrections, one by one

V3 has no dedicated IAT or CLT ignition correction table; use a custom correction with IAT or CLT on an
axis [menu: Ignition/Corrections; enum: pwm2AxisType].

Custom corrections (`Ignition/Corrections/Custom corrections`, tables `Custom corr. 1..3`) [menu: Ignition/Corrections]:

| Item | Variables | Details |
| --- | --- | --- |
| X axis, Y axis | `ignCustomCorrXAxisType`, `ignCustomCorrYAxisType` (`...2`, `...3`) | channel from `pwm2AxisType`: 0 "MAP", 1 "TPS", 2 "CLT", 3 "IAT", 4..9 "Analog 1..6", 10 "RPM", 11 "VSS", 13 "Ethanol content", 22/23 "EGT 1/2", 24 "TPS rate", 81 "Engine oil temp.", 115 "Baro", 111 "Boost", 50..54 "Rotary switch 1..5" and more [enum: pwm2AxisType]. Default X 1 "TPS", Y 0 "MAP" [def: ignCustomCorrXAxisType, ignCustomCorrYAxisType] |
| Condition | `ignCustomCorrTrigger` (`2`, `3`) | 0 "Disable", 99 "Always active", 1..12 "Fn 1".."Fn 12"; default 0 [enum: fuelCorrTrigger; def: ignCustomCorrTrigger] |
| Table | `customIgnitionCorrection` (`2`, `3`) | 8 x 8, sbyte divider 2, `°`, raw -100..100 = -50..+50°, default 0 [def: customIgnitionCorrection] |
| Breakpoints | `customIXBins8`, `customIYBins8` (`IX2/IY2`, `IX3/IY3`) | sword; X divider 2, default 0, 16, 33.5, 46.5, 60, 73.5, 86.5, 100; Y divider 1, unit given as "RPM" but desc "MAP", default 50..244 [def: customIXBins8, customIYBins8] |

- Negative = retard, positive = advance; active only while the condition holds [help: Ignition#Corrections/Customcorr_1].
- When the axis channel changes, the breakpoint divider/unit in the definition stays fixed (X divider 2
  "%", Y divider 1). How the client rescales for another channel is not documented; check the
  breakpoints with `show` after changing an axis.
- `customIYBins8` default lists 10 values for an 8-wide axis [def: customIYBins8]; a vendor quirk.

Cylinders trim (`Ignition/Corrections/Cylinders trim`): `ignitionTrim1`..`8` "Ignition angle trim cyl. N",
sbyte divider 2, `°`, raw -70..70 = -35..+35°, default 0 [def: ignitionTrim1; menu: Ignition/Corrections/Cylinders trim].
Per cylinder, not per event. Works only with full cycle sync from the cam signal [help:
Ignition#Corrections/Cylinderstrim]. Not included in `IgnAngle` [help: MiscElements#log_Ignition].

Other sources of ignition change (owner file holds the details):

| Source | Menu and variable | Log flag | File |
| --- | --- | --- | --- |
| Function action "Set ignition correction" | `Functions/Fn 1..12`, Value field | `userFnIgnCorr` | [functions.md](functions.md) [help: Functions#Functions; pdf: guide3 p34] |
| Timers | `Timers/Parameters/Ign. corr. timer` (`ignCorrTimer`: 0 "None", 1 "Timer 1", 2 "Timer 2", 3 "Drag race time"); table `timerIgnCorrection` 10 cells, divider 2, -32..+32° | `ignTimerCorr` | [functions.md](functions.md) [def: ignCorrTimer, timerIgnCorrection; enum: timersList] |
| Idle ignition control | `Idle/Ignition` tables and PID | `ignIdlCorr` | [idle.md](idle.md) [menu: Idle/Ignition] |
| Knock | `Knock sensors/Action` | `ignKSCorr` | [knock.md](knock.md) |
| Rev limiter retard | `Ignition/Rev limiters/Rev Limiter 1/2/Ignition retard` | `ignSRLCorr` | section 9, [protection.md](protection.md) |
| Lambda guard | `Fueling/Lambda guard/Ignition retard` (`lgIgnitionRetard`) | `lgIgnCorrection` | [lambda.md](lambda.md) [menu: Fueling/Lambda guard] |
| Overrun | `Overrun` tables "Ignition angle 1/2" (`overrunIgnition`, `°BTDC`, absolute), "Spark cut 1/2" | state channel | [fuel.md](fuel.md) [def: overrunIgnition; help: Overrun] |
| Launch, rolling start, ALS, pit limiter, flat shift | `Sport/...` | `ignLCCorr`, `ignRLCCorr`, `ignALSCorr`, `ignPitLimitCorr`, `ignFSCorr` | [motorsport.md](motorsport.md) |
| Gear shift torque reduction, DSG, rev matching | `Sport/Gear shifts/Torque reduction/Igntion corr.`, `DSG Gearbox`, `Sport/Rev matching` | `dsgIgnCorr`, `ignRevMatching` | [gearbox.md](gearbox.md) |
| Traction control | `Traction control` table "Ignition retard" | `ignRTCCorr` | [traction.md](traction.md) |
| Nitrous | `Nitrous/Stage 1/2` "Stage N ignition" | `ignNitrousCorr` | [nitrous.md](nitrous.md) |

Sources: [menu: Sport/Gear shifts/Torque reduction, Traction control, Nitrous/Stage 1; logdef: ignRTCCorr,
ignNitrousCorr, dsgIgnCorr, ignRevMatching]. The menu name "Igntion corr." is spelled so in the definition.

## 8. Ignition angle lock, cranking, afterstart lock, output test

Ignition angle lock, in `Ignition/Triggers/Primary trigger` [menu: Ignition/Triggers/Primary trigger]:

| Display name (variable) | Range | Notes |
| --- | --- | --- |
| Ignition angle lock (`lockIgnition`) | bool, default 0 | fixes the angle to Locked angle [def: lockIgnition; help: Ignition#Triggers/Primarytrigger] |
| Locked angle (`lockIgnitionAngle`) | sbyte divider 2, raw -60..120 = -30..+60°, default 0; unit empty | grayed out unless the lock is on [def: lockIgnitionAngle] |
| Disable fuel delivery (`disableFuelDelivery`) | bool, default 0 | injectors off while checking timing on the starter [def: disableFuelDelivery; help: Ignition#Triggers/Primarytrigger] |

- Guide procedure: lock at 0°, crank, align marks with First trigger tooth and Trigger angle, then lock at
  10° as a cross-check; unlock when done [pdf: guide3 p84, p85]. Log flag "I.Ignition angle lock"
  (`ignLockCorr`) [logdef: ignLockCorr]. Trigger side: [trigger.md](trigger.md).

Cranking and afterstart (`Engine start`) [menu: Engine start/Cranking/Parameters, Engine start/Afterstart/Ignition lock]:

| Display name (variable) | Range | Default |
| --- | --- | --- |
| Cranking ign. angle (`crankingIgnAnlge`) | sbyte divider 2, raw -10..50 = -5..+25°, unit empty | raw 20 = 10.0° [def: crankingIgnAnlge] |
| Disable spark when start delay (`disSparkWhenCrankDelay`) | bool | 0 [def: disSparkWhenCrankDelay] |
| Enable afterstart ignition lock (`afterstartEnableIgnLock`) | bool | 0 |
| Lock angle (`afterstartIgnitionLockAngle`) | sbyte divider 2, raw -50..50 = -25..+25°, `°` | raw 10 = 5.0° |
| Lock duriation (`afterstartIgnitionLockTime`) | ubyte divider 25, `s`, raw 0..250 = 0..10 s | raw 20 = 0.8 s |
| Angle restore rate (`afterstartIgnRestoreRate`) | sbyte divider 8, `°/rev`, raw 1..160 | raw 4 = 0.5°/rev |

- Cranking ign. angle applies in the CRANKING state [help: Enginestart#Cranking/Parameters]. The afterstart lock holds
  a fixed angle for the set time after leaving cranking, then ramps to the normal angle at the restore
  rate; log `ignAfterstartLock` "Ign. afterstart lock" [help: Enginestart#Afterstart/Ignitionlock;
  def: afterstartIgnitionLockAngle, afterstartIgnitionLockTime, afterstartIgnRestoreRate]. Start strategy:
  [fuel-start.md](fuel-start.md).

Test outputs (`Tools / Test outputs`, toolbar) [pdf: guide3 p69]:

- Pulses one chosen output: Output, Num cycles, Cycle on time (ms), Cycle off time (ms). Coil output
  polarity follows the Coils type setting; coil on-time is capped at 20 ms per cycle; timing is
  approximate.
- Guide use: set coil type, pulse Ignition output 1 with a timing light on cylinder 1's lead; no flash
  and no spark at a grounded plug means wrong coil type, supply or ground [pdf: guide3 p78, p79].
  The help also points to this tool for checking coils [help: Ignition#Coils].

## 9. Spark cut and the rev limiter's ignition part

- Rev limiters live under `Ignition/Rev limiters` in V3 [menu: Ignition/Rev limiters; pdf: migration p13].
  Ignition-related parameters of Rev Limiter 1 and 2 [def: revLimit1CutType, revLimit1IgnRetard, revLimit1ControlRange]:

| Display name (variable, limiter 1) | Range, options | Default |
| --- | --- | --- |
| Control range (`revLimit1ControlRange`) | 1..1000 rpm | 300 |
| Cut type (`revLimit1CutType`) | 0 "Spark", 1 "Fuel", 2 "Per cylinder fuel cut" [enum: revLimiterCutType] | 0 "Spark" |
| Ignition retard (`revLimit1IgnRetard`) | ubyte divider 2, `°`, raw 0..100 = 0..50° | 0 |

- "Spark" cuts a percentage of spark events; Ignition retard is the maximum retard, interpolated over
  the Control range below the target RPM [help: Ignition#Revlimiters/RevLimiter1]. The default Cut type of
  a new project is "Spark" [def: revLimit1CutType]. Target sources (CLT, IAT, oil, ethanol, custom,
  function, CAN) and the lowest-wins rule: [protection.md](protection.md) [help: Ignition#Revlimiters].
- In V3 the limiter works at trigger-decoding level, for ignition cut and fuel cut, and launch control
  uses the same mechanism [pdf: migration p13].
- Spark cut pattern or random/sequential choice: no setting in V3 (V2 and Classic had one, see below).
  How V3 distributes cut events is not documented.
- Spark cut sources, log `sparkCutSrc` (word, `bitfield="1"`): 0 "None", 1 "TC", 2 "Idle", 3 "LC", 4 "Rev
  limiter", 5 "Flat shift", 6 "Pit limiter", 7 "ALS", 8 "Rolling start", 9 "Gear shift", 10 "Overrun",
  11 "Cycling idle", 12 "DSG" [logdef: sparkCutSrc; enum: sparkCutSrc]. Whether the numbers are bit
  positions or plain values is not documented; decode both ways if a log shows values above 12.
- Spark cut percent (`sparkCutPercent`) is the aggregate of all active strategies [help: Ignition#Revlimiters/logGroup_Revlimiters].
- Overrun has its own spark cut tables (`overrunSparkCut`, 8 cells, 0..100 %) [def: overrunSparkCut].

## 10. Log channels

From `XML/Log/version3_061.xml` (display = raw / divider):

| Channel (symbol) | Storage, divider, unit | Meaning |
| --- | --- | --- |
| Ignition Angle (`IgnAngle`) | sbyte, 2, `°BTDC` | final angle without cylinder trims and knock [logdef: IgnAngle; help: MiscElements#log_Ignition] |
| Ignition From Table (`ignFromTable`) | sbyte, 2, `°` | value from the ign. table(s) [logdef: ignFromTable] |
| Ign. custom correction 1/2/3 (`ignCustomCorr1Value`..`3Value`) | sbyte, 2, `°` | custom correction values [logdef: ignCustomCorr1Value] |
| Dwell Time (`dwellTime`) | ubyte, 20, `ms` | actual dwell [logdef: dwellTime] |
| Dwell Error (`dwellError`) | sbyte, 62, `ms` | difference between requested and actual dwell (sign not documented); from angular acceleration or trigger errors [logdef: dwellError; help: MiscElements#log_Ignition] |
| Overdwell (`overdwell`) | bit, yes/no | requested dwell longer than time between events [logdef: overdwell] |
| Wasted spark (`ignWastedSpark`) | bit, yes/no | running in wasted spark [logdef: ignWastedSpark] |
| Executed sparks count (`ignSparkCount`) | ubyte | +1 per spark, rolls over [logdef: ignSparkCount] |
| Spark cut percent (`sparkCutPercent`) | `percent7`, 1, `%` | spark events cut now [logdef: sparkCutPercent] |
| Spark cut source (`sparkCutSrc`) | word, list | section 9 [logdef: sparkCutSrc] |
| I. Spark cut active (`ignSparkCutActive`) | bit | [logdef: ignSparkCutActive] |
| FF Blend Ign. (`ffBlendIgn`) | ubyte, 2, `%` | table 1 share [logdef: ffBlendIgn] |
| Ign. afterstart lock (`ignAfterstartLock`) | 2 bits, yes/no | [logdef: ignAfterstartLock] |
| Knock ign retard cyl 1..8 (`knockIgnCorrCyl1`..`8`) | ubyte, 8, `°` | [logdef: knockIgnCorrCyl1]; see [knock.md](knock.md) |
| Idle ignition correction (`idlePIDIgnCorr`), Idle ignition target (`idleIgnTarget`) | sbyte, 2 | see [idle.md](idle.md) [logdef: idlePIDIgnCorr, idleIgnTarget] |
| Timer ign. corr. (`timerIgnCorr`), LC ignition angle (`lcIgnRetard`, `° BTDC`), ALS ignition angle (`alsIgnAngle`), Rolling start ign. correction (`ralIgnition`), Nitrous ign. mod. (`nitrousIgnMod`) | sbyte, 2 | strategy values [logdef: timerIgnCorr, lcIgnRetard, alsIgnAngle, ralIgnition, nitrousIgnMod] |

Flags in group "Ignition active corr." (bit, yes/no): `ignIdlCorr` "I.Idle", `ignKSCorr` "I.KS
correction", `ignCustomCorr1..3` "I.Custom correction 1..3", `ignLCCorr` "I.LC correction", `ignSRLCorr`
"I.Rev limiter correction", `ignNitrousCorr` "I.Nitrous correction", `ignPitLimitCorr` "I.Pit limit
correction", `ignRLCCorr` "I.Rolling LC correction", `ignLockCorr` "I.Ignition angle lock", `ignALSCorr`
"I.ALS correction", `ignFSCorr` "I.FS correction", `ignTimerCorr` "I.Timer correction", `lgIgnCorrection`
"I. Lambda guard", `dsgIgnCorr` "I.DSG correction", `ignRevMatching` "I.Rev Matching", `userFnIgnCorr`
"I.User fn correction", `ignRTCCorr` "I.TC correction" [logdef: ignIdlCorr, ignSRLCorr, userFnIgnCorr].
The help list names some differently, for example "I.Soft Rev Limiter Correction" and "I.Pit Limiter
Correction" [help: Ignition#Corrections]; the log definition names are what a log file holds.

Trigger channels (sync status, trigger error, CAM sync trigger tooth): [trigger.md](trigger.md).

## 11. Base maps and presets as observations

`AUDIA3_R32_BUB_FW_3_057_V1` (VR6 3.2, 6 cylinders) [maps: AUDIA3_R32_BUB_FW_3_057_V1]:

- Firing order 1-5-3-6-2-4, Invert phase 1, Coils, "Coils with built in amplifier", Mode "Wasted spark
  only during cranking", cylinder N on Ignition output N.
- Dwell 11.25 ms at 6 V, 3.0 at 11 V, 2.15 at 13 V, 1.8 at 14 V, 1.35 at 15 V, 0.95 at 17 V; RPM and
  MAP dwell corrections all 0.
- Ign. table 1: MAP axis 20..105 kPa, RPM axis 750..7500. 750 rpm row 5.0 to 11.5°; 4658 rpm row 37.5°
  at 20 kPa to 19.5° at 105 kPa; table range 5.0 to 42.0°. Ign. table 2 left at default 10.0°,
  `tblsIGN` 0 "None".
- Cranking ign. angle raw 40 = 20.0°; afterstart lock off; Rev Limiter 1 "Fuel", retard raw 40 = 20°,
  control range 100 rpm; Rev Limiter 2 "Fuel", retard 10°.
- The client's `AUDIA3_R32_BUB_FW_3_047_V1.emub3` is a zip holding an encrypted project; it cannot be read.

Trigger wizard presets (11 files) set `coilsType` 0 in 7 and 1 in 4, `ignOutputsMode` 0 in 5 and 2 in 6,
`sparkDistribution` 0 in all [client: XML/triggers/2JZ VVTI.xml, XML/triggers/NISSAN VQ35.xml].

## V2 and Classic differences

Menus: V2 `Ignition/Coils`, `Ignition/Corrections`, `Ignition/Ign. tables`, `Ignition/Soft Rev
Limiter`, `Ignition/General`; Classic has most of these items directly under `Ignition` [menu2: Ignition; menu1: Ignition].

- Final angle formula is documented for V2 and Classic (same help file in both): Angle = IGN(load,rpm) +
  CYLCorr + IATCorr + CLTCorr + KSCorr + IDLECorr + LCCorr + Nitro(load,rpm) + TPSvsMAP(tps,MAP)
  [help2: IgnitionStrategies.html; help1: IgnitionStrategies.html]. Do not assume it holds in V3.
- No firing order table. Ignition outputs map ignition *events* to outputs: `ignitionEvent1..12`
  "Ignition event N", plus "Output offset" (`ignitionOutputOffset`, 0..10) that rotates the event
  assignment when the trigger setup lands on a cylinder other than 1; it shifts injection and knock events
  too [def2: ignitionEvent1, ignitionOutputOffset; help2: ignition_ignitionoutputs.html]. V3 importer
  output must be checked against the firing order [pdf: migration p4, p8].
- Output lists include paired outputs for wasted spark: V2 values 7..15 "Ignition output 1 + 2 (G8 +
  G16)" ... "Ignition output 4 + 5 (B14 + B1)" [enum2: ignitionOutputs]. Classic: 10 A outputs on G8,
  G16, G9, B16, B8, G1, pairs 7..14 [enum1: ignitionOutputs]. V3 has single outputs and a Mode setting.
- Wasted spark start: V2/Classic "Ign. out. cranking" (`enableOutputCrankTable`, `ignitionEventCranking1..12`),
  needs "Enable sync. without camsync"; not for multitooth [def2: enableOutputCrankTable;
  help2: ignition_ign_out_cranking.html]. V3 uses Mode 2.
- `numCylinders` 2..12 in V2/Classic (V3 2..8), set in the Primary trigger block [def2: numCylinders; def1: numCylinders].
- Coils type has only 0 "Coils with built in amplifier", 1 "Coils without amplifier" [enum2: coilsType;
  enum1: coilsType]. Classic Spark distribution adds 3 "DLI" with `dliIGt`, `dliIGdA`, `dliIGdB`
  [enum1: sparkDistribution; menu1: Ignition/Ignition outputs]. V2 has rotary trailing spark
  ("Ign. out. trailing", `trailingSparkDelay` 8 x 8) [menu2: Ignition/Coils/Ign. out. trailing; def2: trailingSparkDelay].
- Dwell RPM/MAP corr. are scales: 100% = no change, default 100, no offset [def2: dwellRPMCorr,
  dwellMAPCorr; def1: dwellRPMCorr]. V2 base maps hold `64` hex (100) and some `78` (120%) at low RPM
  [maps: Ford_Focus_ST_RS_Mk2_B5254T, Subaru_Impreza_STI_EJ20_(4_triggers)]. V3 uses 0 = none
  [pdf: migration p8]. `dwellTime` min is raw 0 in V2/Classic, 10 in V3 [def2: dwellTime; def: dwellTime].
- Corrections only in V2/Classic: "Ignition vs CLT" (`ignCLTTrim`), "Ignition vs IAT" (`ignIATTrim`), 16
  cells, divider 2, -15..+15°; "Analog in corr." (`ignitionAINCorrection` vs 0-5 V, condition
  `ainIgnCorrCond`); "Acc. Ignition" (`accDTPSIgnCorr`, -10..+10°) [def2: ignCLTTrim, ignIATTrim,
  ignitionAINCorrection, accDTPSIgnCorr]. Classic adds "TPS vs MAP corr." (`tpsMapIgnCorrection`, 12 x 12,
  unit typo `def`) [def1: tpsMapIgnCorrection]. V2 has one custom correction table, Classic none
  [menu2: Ignition/Corrections/Custom correction]. V2 condition list: 0 "Always active", 1..3 "Virtual
  output #1..3", 4..8 "Param. output #1..5" [enum2: fuelCorrTrigger].
- Trims are per ignition event (`ignitionTrim1..12` "Ignition trim for event N"), not per cylinder
  [def2: ignitionTrim1; help2: ignition_ignitioneventtrims.html].
- Ign. table 2 shares `rpmBins` with table 1 (V3: own `rpmBins2`) [def2: ignTable2; def1: ignTable2].
  Classic angle unit is `deg` [def1: ignTable].
- Table switching: `Other/Tables switch/Switch IGN Table` (`tblSwitchIGN`, bool) with a common switch
  input; Flex Fuel blend by `Flex Fuel/Parameters/Blend IGN tables` (`ffBlendIGN`) [menu2: Other/Tables
  switch, Flex Fuel/Parameters; def2: tblSwitchIGN, ffBlendIGN].
- Spark cut: `Ignition/General/Ignition cut type` (`ignitionCutType`): 0 "Random", 1 "Pattern"
  [enum2: ignCutType; enum1: ignCutType]. Soft Rev Limiter: enable, Rev limit (default 5000), Control
  range (300), Cut type 0 "Spark" / 1 "Fuel", Spark cut percent (default 90), Ignition retard
  [def2: revLimit, softLimiterCurSparkPercent; enum2: cutType; help2: ignition_softrevlimiter.html].
- Classic has no afterstart ignition lock [def1: afterstartEnableIgnLock is absent]; V2 has it under
  `Enrichments/Afterstart/Parameters` [menu2: Enrichments/Afterstart/Parameters].
- Log: V2/Classic have `iatIgnTrim`, `cltIgnTrim`, a single `knockIgnRetard` and `accIgnCorr`; no
  per-cylinder knock channels [logdef2: iatIgnTrim, knockIgnRetard; logdef1: cltIgnTrim]. Classic spells
  "Igntion Angle" [logdef1: IgnAngle].

## Flaws to look for

- `lockIgnition` = 1 in a project, or "I.Ignition angle lock" = yes in a log (section 8).
- `disableFuelDelivery` = 1 left on after a timing check.
- `coilsType` 1 "Coils without amplifier" with active coils, or 0 with passive coils (no spark, or wrong
  polarity on Test outputs); `coilsType` 3 is outside the definition's max.
- Two cylinders on one output with `coilsType` 1 (passive): forbidden by the help.
- `ignOutputsMode` 0 "Sequential" or 2 on a setup without a cam signal; mode 2 on a multitooth primary.
- Backfire or no start with plausible trigger values: check `ignInvertPhase`.
- `ignCyl` assignment copied from a V2 event list (follows firing order) while the loom is wired
  cylinder N to IGN N, or the reverse.
- Non-zero `ignitionTrim` values with no cam sync: the trims do nothing.
- `dwellTime` copied from another coil; flat dwell across voltage; `overdwell` = yes at high RPM
  (distributor); `dwellError` swinging in one RPM band (trigger problem per help).
- V2 import: `dwellRPMCorr`/`dwellMAPCorr` still at 100 (V2 "no correction") in a V3 project, meaning
  +100% in V3 terms [assumed until the scaling is confirmed, section 4].
- VE axes rescaled after the ignition table was tuned (shared `mapBins`/`rpmBins`).
- `tblsIGN` 253 "Flex Fuel" with Ign. table 2 still at the 10.0° default.
- Custom correction condition 99 "Always active" with a table left from testing; axis changed but
  breakpoints still on TPS/MAP values.
- Rev limiter Cut type 0 "Spark" left at the default while the tuner expects a fuel cut limiter.
- `IgnAngle` versus timing light mismatch blamed on the table: remember trims and knock are outside
  `IgnAngle`, and check the trigger angle setup first ([trigger.md](trigger.md)).
- V2 project with IAT/CLT ignition trims: these tables do not exist in V3; rebuild them as custom
  corrections after migration ([migration-v2-v3.md](migration-v2-v3.md)).
