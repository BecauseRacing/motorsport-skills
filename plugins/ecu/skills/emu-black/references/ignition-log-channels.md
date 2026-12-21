# EMU Black: ignition, log channels and base maps

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [ignition.md](ignition.md); the sections below were moved here unchanged.

## 1. Log channels

From `XML/Log/version3_061.xml` (display = raw / divider; for log channels this rule is [assumed], supported
by the gauge ranges and, for V2, by the samples; see [logging.md](logging.md) section 11):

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
| Spark cut source (`sparkCutSrc`) | word, list | [ignition.md](ignition.md) section 9 [logdef: sparkCutSrc] |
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

## 2. Base maps and presets as observations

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
