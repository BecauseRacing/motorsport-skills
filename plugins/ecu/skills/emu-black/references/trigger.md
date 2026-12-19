# EMU Black: trigger and cam sync (engine position)
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Where the settings live
- Settings reference (primary, CAM 1, CAM 2, sensors, firing order)
- How tooth 0, First trigger tooth and Trigger angle fix the base timing
- Primary trigger types
- CAM 1 patterns (secondary trigger) and factor decoders
- CAM 2 patterns and the tooth range
- CAM sync window, level sync, camsync disable
- Sync and error channels
- Setting the base angle with a timing light
- Scope tool
- V2 and Classic differences
- Flaws to look for

Wizard presets (`XML/triggers/*.xml`) and base map trigger observations are in [trigger-presets.md](trigger-presets.md).
Electrical input settings (pullup, filter, VR threshold wiring) are in [inputs-switches.md](inputs-switches.md). Coil and
output assignment, dwell and wasted-spark mode are in [ignition.md](ignition.md). VVT cam angle control is in [vvt.md](vvt.md).

## Where the settings live
- `Ignition/Trigger wizard`, `Ignition/Firing order`, `Ignition/Triggers/{Primary trigger, Secondary trigger, CAM 2}` [menu: Ignition].
- `Sensors and inputs/Digital inputs/{Primary trigger, CAM 1, CAM 2, VSS}` plus tables `CAM 1 sensitivity`, `CAM 2 sensitivity`
  [menu: Sensors and inputs/Digital inputs]. The Ignition menu calls the cam-sync decoder "Secondary trigger", the Sensors menu "CAM 1"; the V3 help item for CAM 2 has id `Triggers/CAM1` [help: Ignition#Triggers/CAM1].
- Scope: `Log/Scope`, toolbar icon, `Tools/Scope`, key F5. It is always on in V3 [pdf: guide3 p52, p75].

## Settings reference
Defaults and min/max in the definition are raw values, shown value = raw / divider (check: `dwellTime` max 250 equals its
default FA, 12.5 ms at divider 20) [def: dwellTime]. The client does not enforce every definition max (see Flaws).

Primary trigger, `Ignition/Triggers/Primary trigger` [menu: Ignition/Triggers/Primary trigger]:

| Display name | Variable | Range / default | Meaning |
|---|---|---|---|
| Trigger type | `primTrigerType` | 0..32, default 0 | decoder, list below [def: primTrigerType] |
| Trigger edge | `primTrigEdge` | Falling 0, Rising 1; default 0 | edge the decoder uses [enum: signalEdge] |
| Num teeth (incl. missing) | `numTeeth` | 1..60, default 60 | see types; enabled only for some types |
| First trigger tooth | `firstTriggerTooth` | 0..57, default 0 | tooth index defining the first ignition event [def: firstTriggerTooth] |
| Trigger angle | `triggerAngle` | 30..120, default 45 | degrees from first tooth to cyl 1 TDC; caps advance [def: triggerAngle] |
| Cranking gap detection scale | `gapDetectionScaleCranking` | 50..250 %, default 100 | gap detector scaling while cranking |
| Sync with CAM level | `primTrigLevelSync` | Disable 0, Sync with CAM low level 1, Sync with CAM high level 2 | [enum: primTrigLevelSync] |
| Enable CAM sync tooth window | `ignSyncCrankWithCam` | bool, default 0 | restrict where the gap may be accepted |
| CAM sync window tooth min / max | `ignCAMToothMin` / `ignCAMToothMax` | 0..60, defaults 0 / 60 | window, in primary teeth after the cam signal |
| Input delay | `primTrigInputDelay` | 0..255 us, default 0 | compensates input and coil-driver delay |
| Ignition angle lock | `lockIgnition` | bool, default 0 | forces the spark angle |
| Locked angle | `lockIgnitionAngle` | sbyte, divider 2, raw -60..120, default 0 | angle used while locked |
| Disable fuel delivery | `disableFuelDelivery` | bool | injectors off, for timing-light work |
| Take skipped edges on scope | `scopeTakeSkippedEdges` | bool | show ignored edges as gray lines |

[def: primTrigEdge, numTeeth, gapDetectionScaleCranking, ignSyncCrankWithCam, ignCAMToothMin, ignCAMToothMax, primTrigInputDelay,
lockIgnition, lockIgnitionAngle, disableFuelDelivery, scopeTakeSkippedEdges]. `Locked angle` raw range -60..120 at divider 2 is
-30..60 deg if shown = raw/2, but the manual gives no range; test by typing a value in the client.

Secondary trigger (CAM 1 decoder), `Ignition/Triggers/Secondary trigger` [menu: Ignition/Triggers/Secondary trigger]:

| Display name | Variable | Range / default | Used by pattern |
|---|---|---|---|
| Pattern | `secTrigerPattern` | default 0 (Do not use) | all [def: secTrigerPattern] |
| Trigger edge | `secTrigerEdge` | list Falling 0, Rising 1, Both 2; default 0, def max 1 | all [enum: signalEdgeWithBoth] |
| Disable camsync above RPM | `disableCamSyncOver` | 500..20000 rpm, default 20000 | all |
| Nissan sync window width | `nissanCamSyncWindowWidth` | 4, 8, 12, 16; default 4 | Nissan trigger (7) |
| Factor longer | `camLongerFactor` | raw/128, raw 128..1280, default 192 (1.5) | Longer than factor (4) |
| Factor shorter | `camShorterFactor` | raw/128, raw 16..128, default 64 (0.5) | Shorter than factor (5) |
| Crank tooth min / max | `cam1ToothMin` / `cam1ToothMax` | 0..58, defaults 1 / 2 | Primary teeth window (6) |
| In range 1 min / max, In range 2 min / max | `camSequenceInRange1Min/Max`, `camSequenceInRange2Min/Max` | raw/128, defaults 128 (1.0); range 1 raw 0..16000, range 2 raw 16..16000 | Factors sequence (22) |

[def: secTrigerEdge, disableCamSyncOver, nissanCamSyncWindowWidth, camLongerFactor, camShorterFactor, cam1ToothMin,
cam1ToothMax, camSequenceInRange1Min, camSequenceInRange2Min; enum: nissanCamSyncWindowWidth]. The menu rules grey out each field unless its
pattern is chosen [menu: Ignition/Triggers/Secondary trigger].

CAM 2, `Ignition/Triggers/CAM 2` [menu: Ignition/Triggers/CAM 2]: `Pattern` `cam2Pattern` (default 0), `Trigger edge` `cam2Edge`
(list Falling/Rising/Both, def max 1), `Crank tooth min` / `Crank tooth max` `cam2ToothRangeMin` / `cam2ToothRangeMax` (0..120,
defaults 1 / 2, only for Primary teeth window) [def: cam2Pattern, cam2Edge, cam2ToothRangeMin, cam2ToothRangeMax].

Input blocks `Sensors and inputs/Digital inputs/{Primary trigger, CAM 1, CAM 2}` [menu: Sensors and inputs/Digital inputs]:

| Block | Sensor type | Adaptive | Pullup/Pulldown | Input filter |
|---|---|---|---|---|
| Primary trigger | `primTrigSensorType` (VR Sensor 0, Hall / Optical sensor 1), default 0 | `primTrigAdaptive` (Low 0, High 1), default 0 | `primTrigPullup`, default 4 | `primTrigInputFilter`, default 1 |
| CAM 1 | `secTrigSensorType` (VR Sensor 0, Hall / Optical sensor 1, VR Sensor sensitivity table 2), default 0 | none | `secTrigPullup`, default 4 | `secTrigInputFilter`, default 1 |
| CAM 2 | `cam2SensorType` (same list as CAM 1), default 0 | none | `cam2Pullup`, default 0 | `cam2InputFilter`, default 0 |

Pullup list `pupdList`: None 0, Pullup 4K7 1, Pullup 1K 2, Pullup 820 Ohm 3, Pulldown 4K7 4, Pulldown 1K 5, Pulldown 820 Ohm 6.
Filter list `ignInputFilter`: None 0, Low 1, Medium 2, High 3 (definition max is 1 for all three inputs)
[def: primTrigSensorType, primTrigAdaptive, primTrigPullup, primTrigInputFilter, secTrigSensorType, secTrigPullup,
secTrigInputFilter, cam2SensorType, cam2Pullup, cam2InputFilter; enum: pupdList, ignInputFilter, secTrigSensorType]. Vendor advice:
VR 1K pulldown (4K7 if no signal in cranking), Hall 1K pullup and no filter, lowest workable filter on VR (filters delay the signal);
VR adaptive threshold starts at 50 mV [help: Sensorsandinputs#Digitalinputs/Primarytrigger].

CAM tables `CAM 1 sensitivity` / `CAM 2 sensitivity` (`secTriggerSensitivity`, `cam2Sensitivity`): 12 cells over RPM
(`rpmBins8`), raw/51 = volts, raw 5..220, default `0A 1B 2B 3C 4D 50 53 56 59 5D 60 63` = 0.20 V to 1.94 V; used only with sensor type
VR Sensor sensitivity table. With plain "VR Sensor" the help states a built-in reference curve of 0.2 V at 0 rpm rising to 2 V
at 7000 rpm and above [def: secTriggerSensitivity, cam2Sensitivity, rpmBins8; help: Sensorsandinputs#Digitalinputs/CAM1].

Firing order, `Ignition/Firing order` [menu: Ignition/Firing order]: `numCylinders` (2..8, default 4), `firingOrder1..8`
(list None 0, Cylinder 1..8), `ignInvertPhase` "Invert phase" (bool); help: invert shifts the spark by 360 deg of the cycle
[def: numCylinders, firingOrder1, ignInvertPhase; enum: cylinderIdx; help: Ignition#Firingorder].

## How tooth 0, First trigger tooth and Trigger angle fix the base timing
- Tooth 0 after sync: missing-tooth wheels, the first tooth after the gap; additional-tooth wheel, the first tooth after the extra
  tooth; non-unique wheels (multitooth), the first crank tooth after the cam sync tooth [help: Ignition#Triggers/Secondarytrigger].
- Vendor definition: First trigger tooth = tooth index of the first ignition event; Trigger angle = crank degrees from that tooth to
  cylinder 1 TDC; max advance cannot exceed Trigger angle (50 to 60 deg suggested) [help: Ignition#Triggers/Primarytrigger;
  pdf: howto-trigger p5].
- Spark position is (Trigger angle - advance) degrees after the first trigger tooth edge: 60 - 35 = 25 deg after [pdf: howto-trigger p5].
  Tooth pitch = 360 / Num teeth (12 teeth 30 deg, 60 teeth 6 deg) [pdf: howto-trigger p5; help: Ignition#Triggers].
  So cyl 1 TDC sits at tooth First trigger tooth + Trigger angle / pitch. Check with the vendor example: 60-2, first tooth 9,
  angle 60 deg, TDC at tooth 19, next event 180 deg later at tooth 39 [help: Ignition#Triggers; pdf: howto-trigger p5].
- Direction: raising First trigger tooth by 1 retards the spark by one pitch; raising Trigger angle retards; lowering advances
  [pdf: howto-trigger p8]. An angle of 0 means spark can only be at or after TDC [pdf: howto-trigger p5].
- Constraints: 360 / Num teeth must be an integer, and Num teeth x 2 must divide by the number of cylinders; no ignition event may land
  on a missing tooth [help: Ignition#Triggers/Primarytrigger, Ignition#Triggers].
- Tooth indexes in cam-related fields run over the whole 720 deg cycle: scope shows "Primary tooth index (full cycle)" and CAM 2 tooth
  ranges in presets exceed Num teeth (BMW E46 N42B18 range 70-83 on a 60-tooth wheel) [pdf: guide3 p55; client: XML/triggers/BMW E46 N42B18.xml].
- `Input delay`: the help gives about 0.5 deg at 3000 rpm and 1 deg at 6000 rpm of delay, roughly 28 us (calculated) [help: Ignition#Triggers/Primarytrigger].
- The V2 change log adds a validation: Trigger angle at most 720 / cylinders [pdf: changelog2 p2]. V3 limits are a fixed 30..120; whether V3 applies that rule is not documented [def: triggerAngle].

## Primary trigger types
`primTrigerType` list in client order, value in brackets [enum: primTrigerType]. Flags from the menu rules: N = Num teeth enabled,
G = Cranking gap scale enabled, L = Sync with CAM level enabled, "-" = disabled, "?" = no rule [menu: Ignition/Triggers/Primary trigger].
W/C = vendor table "start in wasted spark / cam sync required" [help: Ignition#Triggers/Secondarytrigger]; blank = cell empty in the vendor table.

| Text (value) | N G L | W/C | Notes from help |
|---|---|---|---|
| 18-2-18-2 Wrangler / Hemi / Dodge / Nissan QR25DE (24) | - - - | No/Yes | tooth 0 after gap |
| Toothed wheel with 1 missing tooth (1) | N G L | Yes/No | tooth 0 after gap |
| Toothed wheel with 2 missing teeth (0) | N G L | Yes/No | 60-2 uses Num teeth 60 |
| Toothed wheel with 3 missing teeth (18) | N G L? | Yes/No | rule for L has a typo (`atrgt18`), help says L applies |
| Toothed wheel with additional tooth (4) | N G - | Yes/No | tooth 0 after the extra tooth; 12+1 uses Num teeth 12 |
| CAM toothed wheel with additional tooth (13) | N G - | No/No | Num teeth = half the cam teeth without the extra (24+1 gives 12); set CAM 1 to Do not use |
| CAM toothed wheel with missing tooth (30) | N ? - | not listed | Num teeth = half the cam teeth including missing (24-1 gives 12); CAM 1 Do not use |
| CAM toothed wheel with 2 missing teeth (32) | ? ? - | not listed | Num teeth = half incl. missing (48-2 gives 24); CAM 1 Do not use |
| Multitooth (2) | N - - | No/Yes | tooth 0 = next tooth after cam sync |
| Audi trigger 5 cyl 135 teeth (12) | - - - | No/Yes | 2 crank VR sensors + 1 cam Hall; 135 teeth to primary, pin to CAM 1 (Audi trigger home), CAM 2 (Audi trigger CAM); processed to 60 pulses per rev; only Injection angle control "Start at ignition event" |
| Audi trigger V8 136 teeth (31) | - - - | No/Yes | same row as 135 in the vendor table; no separate help text |
| BMW E30 M3 116 teeth (16) | - - - | No/No | pin on crank; 4 teeth per rev; CAM 1 = 1 tooth on crankshaft; needs distributor or wasted spark |
| Honda J35A8 (5) | - - - | Yes(?)/No | tooth 0 after 2nd gap |
| Mazda NB (27) | - - - | No/Yes | tooth-0 cell is "?????" |
| Mitsubishi Colt 1.5CZ 36-2-1 (17) | - - - | blank | no help text |
| Mitsubishi Lancer EVO X (22) | - - - | Yes/No | |
| Nissan trigger (3) | - - - | No/Yes | 360-pulse disc + home sensor, converted to 60 per rev; see Nissan below |
| Nissan 350Z (VQ35) (19) | - - - | No/Yes | 3 groups of 10 teeth, converted to multitooth 12; cam edge must be falling |
| Porsche 129 teeth (21) | - - - | No/Yes | 3 teeth per rev, CAM 1 = 1 tooth on crankshaft; distributor or wasted spark |
| Porsche 132 teeth (7) | - - - | No/Yes | 4 teeth per rev, same CAM 1 setting |
| Renault Clio Williams 44-2-2, RENIX 4 cyl (15) | - - - | No/No | 2 teeth per rev; distributor, no cam sync |
| Renault Alpine 66-2-2-2, RENIX 6 cyl (20) | - - - | No/No | 3 teeth per rev; distributor, no cam sync |
| Rover 18-1-18-1 (6) | - - - | No/Yes | tooth 0 after gap |
| Rover 13-1-2-1-14-1-3-1 (Elise) (8) | - - - | blank | |
| Subaru 36-2-2-2 (EJ/EZ) (9) | - - - | Yes/blank | multitooth conversion, Num teeth hidden; some models have 3 cam sensors |
| Subaru 6 teeth (10) | - - - | No/Yes | |
| Suzuki 36-2-2 (23) | - - - | Yes/No | tooth 0 after gap |
| TFI (14) | - - - | blank/No | PIP signal (TFI pin 6) to primary, Hall; coil driven directly; 6 cylinders only; Trigger edge not selectable |

Help text is in [help: Ignition#Triggers/Primarytrigger], flags in the menu rules above, W/C in the table in
[help: Ignition#Triggers/Secondarytrigger]. The V3 help for "Subaru 36-2-2-2" says Num teeth is hidden because the pattern is
converted to multitooth. The presets still store 12 for it (MAZDA MX-5 NC) and for the VQ35 wheel [client: XML/triggers/MAZDA MX-5 NC.xml, XML/triggers/NISSAN VQ35.xml].


Nissan trigger setup: sensor 1 (360 pulses) to Primary trigger, sensor 2 (home slots) to CAM 1; both optical, so Hall type, 820 ohm pullup,
falling edge on both, no filter; CAM 1 pattern Nissan trigger with `Nissan sync window width` = the number of primary pulses in the one
unique home slot; only injection angle control "Start at ignition event" works. Timing accuracy is limited by cam-mounted sensors
[help: Ignition#Triggers/Primarytrigger]. VQ35 cam decoding: Factors sequence with In range 1 1.7..2.6 and In range 2 0.297..0.7,
cam falling edge; which cam sensor is on CAM 1 decides Invert phase; the VQ35 wizard preset sets this
[help: Ignition#Triggers/Primarytrigger; client: XML/triggers/NISSAN VQ35.xml].

## CAM 1 patterns (secondary trigger) and factor decoders
Value in brackets [enum: secTrigerPattern]. Factor = ratio of the time between consecutive CAM teeth, shown on the scope (the help example:
14.93 / 33.86 = 0.4 and 33.77 / 14.93 = 2.3) [help: Ignition#Triggers/Secondarytrigger]. The V2 help states the same logic as "prevDT > DT x 2"
for N+1, so factor = current interval / previous interval [help2: Ignition_TriggerTypeCam1.html].

| Pattern (value) | Parameter | Behaviour |
|---|---|---|
| Do not use (0) | | no cam sync; distributor engines or wheels that fix position in one rev (60-2) |
| 1 tooth (1) | | one cam tooth; also the MAP-based sync mode: choose sensor type VR sensor sensitivity table, set the MAP voltage during cranking to sync on cyl 1, and set Disable camsync above RPM slightly above the cranking threshold |
| 1 tooth on crankshaft (17) | | pin on crank for ring-gear wheels (Porsche 129); distributor or wasted spark only, no full sequential fuel |
| N-1 (2) | internal longer-than 1.5 | missing-tooth cam wheel |
| N+1 (3) | internal shorter-than 0.5 | extra-tooth cam wheel |
| N+1 60% (14) | internal shorter-than 0.6 | |
| Longer than factor (4) | `camLongerFactor` | sync when factor exceeds the value; the next tooth is the sync tooth (help example: set 1.5, factor reaches 2.0) |
| Shorter than factor (5) | `camShorterFactor` | sync when factor is below the value; leave margin because crank speed varies in cranking |
| Factors sequence (22) | In range 1/2 min/max | sync when two consecutive factors fall in range 1 then range 2 (example 0.2..0.5 then 1.5..2.5 matches factors 0.3 and 2.0) |
| Primary teeth window (6) | Crank tooth min / max | pulses inside a primary-tooth window |
| VW 1.8T (15) | internal longer-than 1.66 | missing-tooth style |
| Nissan trigger (7) | Nissan sync window width | home slot of 4, 8, 12 or 16 primary pulses |
| 2JZ VVTi (8), 1UZ-FE VVTi (16), 3UZ-FE VVTi (9) | | dedicated decoders; 2JZ has constant tooth spacing so factors cannot be used |
| Mitsubishi Colt 1.5CZ (10), Suzuki Swift M16A (11), Lancer EVO / Mazda MX - 5 2 teeth (12), Subaru 7 teeth (13), Subaru 3 CAM sensors (18), Wrangler 1-2-3-2-1-3 (19), Hemi gen 3 (20), Audi trigger home (21) | | dedicated decoders, no help text |

[help: Ignition#Triggers/Secondarytrigger; menu: Ignition/Triggers/Secondary trigger]. Once synchronised the ECU re-syncs every engine cycle; if the
cam signal is lost it keeps the last sync. `Disable camsync above RPM` stops that re-sync above the rpm (noisy cam sensors) and must not
be used with VVT because cam angle calculation stops [help: Ignition#Triggers/Secondarytrigger]. `Trigger edge`: choose edges that put cam and crank
teeth as far apart as possible; if they overlap, belt or chain slack can move the cam signal across a crank tooth and shift timing by one tooth.
For unique wheels such as 60-2 the cam position only has to stay before the first tooth after the gap, which is why VVT engines tolerate it
[help: Ignition#Triggers/Secondarytrigger]. 

## CAM 2 patterns and the tooth range
CAM 2 is for the second cam in VVT, not for phase sync, except two fast-start modes [help: Ignition#Triggers/CAM1]. Values [enum: cam2Types2]:
Do not use 0, Audi trigger CAM 5, Primary teeth window 1, Mazda MX5 3 teeth 2, Honda F20C second CAM (fast start) 3, 1JZ, 2JZ second CAM (fast start) 4.
Fast-start patterns use CAM 2 only for the first sync, then CAM 1 alone; the 1JZ/2JZ option is for non-VVTi [help: Ignition#Triggers/CAM1].
Primary teeth window: Crank tooth min/max are primary tooth numbers; the CAM 2 tooth must stay inside the range over the full VVT travel and no
other CAM 2 tooth may enter it. The scope CAM#2 section prints the nearest primary tooth for exactly this purpose; help example 60-2 primary, 4 cam teeth, range 1 to 13
[help: Ignition#Triggers/CAM1; pdf: guide3 p56]. V2 adds: too wide a range lets the other CAM 2 edge in, seen as a jump in the CAM 2 angle channel
[help2: cam2.html]. Offsets for cam angle zero (`vvtCam1TriggerOffset`, `vvtCam2TriggerOffset`) are in [vvt.md](vvt.md).

## CAM sync window, level sync, camsync disable
- Enable CAM sync tooth window: for high-compression engines whose crank speed is uneven in cranking. It limits, in primary teeth after the
  cam sync signal, where a missing or extra tooth may be accepted. Min = Max forces sync at that tooth [help: Ignition#Triggers/Primarytrigger].
  Vendor example (V2 change log): gap decoded between tooth 9 and 11 after the cam tooth, so only tooth 10 qualifies [pdf: changelog2 p7].
- Sync with CAM level: for crank wheels with 1, 2 or 3 missing teeth. The ECU reads the cam sensor level at the first gap, takes the phase at once
  and starts fuel and spark without waiting for a cam edge. Scope marker at the first tooth after the gap: circle mid-height = cam low, top = cam high.
  It needs a stable, aligned cam signal, otherwise it falls back to edge detection [help: Ignition#Triggers/Primarytrigger]. The migration guide
  credits V3 with faster starting because ignition and injection start earlier [pdf: migration p8]. The BUB base map uses "Sync with CAM low level" [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Cranking gap detection scale: normal rule printed in the help is `isGap = T * 2 > previous T`, cranking rule multiplies by the scale. The help's prose
  says "current T at least twice the previous T", which is the opposite reading of the printed formula, so the direction of the effect is not documented; settle it
  by changing the value while watching `Trigger error` during cranking [help: Ignition#Triggers/Primarytrigger].

## Sync and error channels
Log definition `XML/Log/version3_061.xml` [logdef: ignSyncStatus, ignError, camSyncPrimTooth, camSyncPresent, cam2Present, triggerErrorCnt, ignSparkCount,
ignWastedSpark, ignLockCorr, cam1SignalLevel, cam2signalLevel, ignForcedFiltering, overdwell, dwellError]:

| Channel (userName) | Name | Storage | Values |
|---|---|---|---|
| Trigger sync status | `ignSyncStatus` | ubyte:2 | list `emuIgnStatus`: NOSYNC 0, SYNCHRONISING 1, SYNCHRONISED 2 [enum: emuIgnStatus] |
| Trigger error | `ignError` | ubyte | list `ignError` (flagged bitfield): NO ERROR 0, TOOTH OUT OF RANGE 1, UNEXPECTED MISSING TOOTH 2, FALSE SEC TRIGGER, FILTERED 5, FALSE PRIM TRIGGER, FILTERED 6, FALSE CAM2 TRIGGER, FILTERED 7 [enum: ignError] |
| Trigger error count | `triggerErrorCnt` | ubyte, unit % in definition | counts trigger errors; scaling not documented [pdf: migration p8] |
| CAM sync trigger tooth | `camSyncPrimTooth` | ubyte, gauge 0..120 | primary tooth at which cam sync was seen |
| CAM1 signal present / CAM2 signal present | `camSyncPresent` / `cam2Present` | yes/no | NO 0, YES 1 [enum: yesNo] |
| CAM1 input level / CAM2 input level | `cam1SignalLevel` / `cam2signalLevel` | Low 0, High 1 | group Switches [enum: signalLevel] |
| Executed sparks count | `ignSparkCount` | ubyte | counts up when sparks are produced |
| Wasted spark | `ignWastedSpark` | yes/no | |
| I.Ignition angle lock | `ignLockCorr` | yes/no | group "Ignition active corr." |
| Forced low pass filter | `ignForcedFiltering` | yes/no | group Debug; meaning not documented |

The status bar shows the same states in other spelling: IS = NO SYNC, SYNCHRONIZING, SYNCHRONIZED and TERR = NO ERROR, TOOTH OUT OF RANGE,
UNEXPECTED MISSING TOOTH, CAM SYNC ERROR, CAM SYNC ERROR, TOOTH OUT OF RANGE, FALSE SEC TRIGGER, FILTERED, FALSE PRIM TRIGGER, FILTERED, FALSE CAM2 TRIGGER, FILTERED
[pdf: guide3 p17]. The log definition has no entries for "CAM SYNC ERROR", so which log numbers (3 and 4 are unused) carry them is not documented.
Vendor's healthy trace: during cranking Trigger sync status goes NO SYNC to SYNCHRONIZED, Trigger error shows NO ERROR, CAM sync trigger tooth settles, Executed sparks count
rises; spark and injector pulses start only when synchronised [pdf: howto-trigger p5, p6; help: Ignition#Triggers]. Causes listed by the help when it stays unsynchronised: wrong primary type or edge, wrong cam type, no cam signal, poor ground routing [help: Ignition#Triggers]. For a multitooth primary, CAM sync trigger tooth must be constant;
any change while running means a bad edge choice or a poor wheel signal [help2: ignition_triggerEdge.html].


## Setting the base angle with a timing light
Vendor procedure for V3 [pdf: howto-trigger p2-p9; guide3 p78-p88; help: Ignition#Triggers]:
1. Engine at TDC cyl 1; mark pulley and cover; timing light on the HT lead of cylinder 1 (never on the coil control wire).
2. `Ignition/Coils/Ignition Outputs`: set Spark distribution and Coils type; test the coil with `Tools/Output Test`, `Ignition Out 1`.
3. Set sensor types in `Sensors and inputs/Digital inputs`, trigger type and CAM 1 pattern, then open the scope and crank to confirm decoding.
4. `Ignition/Firing order` plus `Ignition/Coils/Ignition Outputs` assign cylinders to outputs (V3 wiring need not follow firing order).
5. Enable `Ignition angle lock`, `Locked angle` 0, start from First trigger tooth 2 and Trigger angle 60 (theoretical). Set Disable fuel delivery to avoid flooding.
6. Crank, aim the light at the TDC mark. No flash at the mark: step First trigger tooth (each step moves one pitch, 30 deg in the 12-tooth example, 6 deg on 60-2).
   Then trim with Trigger angle until the marks coincide.
7. Check with another lock value, for example 10: cranking spark moves 10 deg earlier. Remove the lock afterwards, or it stays locked during mapping.
8. If the spark falls in the intake stroke (backfire in the exhaust or intake, stall in cranking): enable `Invert phase`.
Graph RPM, MAP, Trigger sync status, Trigger error, CAM sync trigger tooth, Executed sparks count while cranking [pdf: howto-trigger p5].
The `I.Ignition angle lock` channel shows whether the lock is on in a log [logdef: ignLockCorr].

## Scope tool
Capture: set sensor types and trigger, click the blue arrow, crank; the progress bar fills with the buffer. A stuck bar means no pulses on Primary trigger, CAM 1 or CAM 2.
Without a primary signal CAM traces are not shown either [pdf: guide3 p54, p77; help: MiscElements#log_Scope]. 
Files: `.emubscp3` for V3 [pdf: guide3 p6, p75]. Five sections: primary, CAM#1, CAM#2, ignition outputs, injection outputs. Title bar:
number of teeth, first tooth, trigger angle, cylinders, phase inversion, firing order, ignition angle at capture, file path [pdf: guide3 p54].
The sample title "Num tooth: 12, First trigger tooth: 9, Trigger angle: 55, Num cylinders: 6, Inv phase: 0" is the VQ35 preset [help: MiscElements#log_Scope; client: XML/triggers/NISSAN VQ35.xml].

| Section | Elements the vendor documents [pdf: guide3 p55-p56] |
|---|---|
| Primary | selected edge (Falling or Rising); thick red line = decoder sync point (for example the gap); red circle on it = cycle sync point; red lines = used pulses, gray = ignored (multitooth types, needs Take skipped edges on scope); primary tooth index over the full cycle |
| CAM#1 | edge; blue circle = CAM 1 sync point; pulse angle 0..720; factor between consecutive teeth |
| CAM#2 | edge; green circle = CAM 2 sync point; pulse angle 0..720; nearest primary tooth |
| Ignition | dashed line = expected spark angle; green = cylinder TDC; blue = dwell with its value; real spark angle; cylinder index |
| Injection | green = TDC; horizontal line = injector open period, purple circle = start of injection; time in ms; end angle before TDC |

Reading a trace as the vendor documents it:
- Good: lines for all three wheels appear and the primary pattern matches the wheel. How-to example: drag a selection from the first secondary edge to the last primary
  edge before the next secondary edge; the readout shows NE = 24 for a 12-tooth wheel, which is 12 teeth x 2 revolutions per cycle [pdf: howto-trigger p4].
  Selection readout fields: t, ts, te, dt, RPM, NE (edge count) [help2: scope.html].
- Bad, missing-tooth wheel with the wrong edge: the gap looks smaller than the decoder expects, so decoding fails [help2: ignition_triggerEdge.html].
- Bad, cam wheel: with the wrong edge all teeth look evenly spaced and a factor decoder cannot find the stroke; the other edge shows unequal gaps [help2: ignition_triggerEdge.html].
- Bad, multitooth primary: cam edge landing on a used primary edge (in the vendor image the green cam line sits on a red primary line); correct has maximum separation [help2: ignition_triggerEdge.html].

## V2 and Classic differences
Never carry a numeric list value across versions: lists were renumbered. Examples: primary type 24 is "18-2-18-2 Wrangler / Hemi / Dodge / Nissan QR25DE" in V3, "Wrangler 36-2-2" in V2, "VW 30-2-30-2" in Classic;
27 is "Mazda NB" in V3, "Mazda BP" in V2, "Nissan trigger alternative" in Classic; the CAM 1 list in V2 and Classic has "Nissan trigger" at 2 and "N+1" at 3, V3 has "N-1" at 2 and "N+1" at 3
and "Nissan trigger" at 7 [enum: primTrigerType, secTrigerPattern; enum2: primTrigerType, secTrigerType; enum1: primTrigerType, secTrigerType]. Map by text.
Types in the V2 or Classic list with no V3 entry: Viper V10, Seadoo 36-2, Yamaha FX 24-1, Nissan trigger (alternative), Mazda BP, VW 30-2-30-2, Ford Tierra, Masserati 6cyl,
and the stand-alone Dodge 18-2-18-2 (V3 folds it into value 24) [enum2: primTrigerType; enum1: primTrigerType]. Not in V2: CAM toothed wheel with 2 missing teeth (32, also in Classic)
and Audi trigger V8 136 teeth (31, V3 only).

| Subject | V2 (2.175) | Classic (1.227) |
|---|---|---|
| Menu | `Ignition/Triggers/{Primary trigger, Secondary trigger, CAM #2}`, sensor settings inside each block, tables `Sec. trig. sens.`, `CAM #2 sens.` [menu2: Ignition/Triggers] | blocks `Primary trigger`, `Secondary trigger`, `CAM #2` directly under `Ignition` [menu1: Ignition] |
| Firing order / outputs | no firing-order table; `Ignition/Coils/Ignition outputs` has `Output offset` and Ignition event 1..12 [menu2: Ignition/Coils/Ignition outputs] | same under `Ignition`, plus `DLI IGt` [menu1: Ignition] |
| Cylinders | `numCylinders` 2..12 inside Primary trigger [def2: numCylinders] | 2..12 [def1: numCylinders] |
| Wizard | no Trigger wizard in the menu (wizards: CLT, IAT, Coils dwell, DBW, Injectors, Sensor); V3 added it [menu2: Ignition; pdf: migration p8] | no Trigger wizard [menu1: Ignition] |
| Sensor input | `Sensor type`, `Pullup/Pulldown` (same 7-entry list as V3), `Input filter` None..High, `Adaptive threshold` [def2: primTrigPullup, primTrigInputFilter, primTrigAdaptive] | `Enable pullup` is a bool (`primTrigPullup`); no filter, no adaptive; `VR sensitivity switch` `primTrigSensSwitch` rpm, default 18000, 1000..20000, `Sensitivity switch RPM` `secTrigerSensRPM` default 18000 [def1: primTrigPullup, primTrigSensSwitch, secTrigerSensRPM] |
| Primary extras | `Next edge rejection angle` `nextEdgeAngleThreshold` 0..120 deg (rejects edges closer than that to the last edge); `Increase precision at high RPM` `highPrecisionTrigger`; `Enable scope` `primTriggerEnableScope` [def2: nextEdgeAngleThreshold, highPrecisionTrigger, primTriggerEnableScope; help2: ignition_primaryTrigger.html] | next-edge rejection, input delay, `Enable scope`; no high-precision option [def1: nextEdgeAngleThreshold, primTriggerEnableScope] |
| Gap scale | 50..250 % [def2: gapDetectionScaleCranking] | 50..150 % [def1: gapDetectionScaleCranking] |
| CAM sync window | `ignSyncCrankWithCam` is a list: Disable 0, Sync only during cranking 1, Sync always 2, Sync always, skip 2nd gap 3 [enum2: ignCkpCamSync]; V3 only on/off | not present as a window; `Enable advanced filter`, `Trigger tooth`, `Tooth deviation` in Secondary trigger [menu1: Ignition] |
| Level sync, factors | no `Sync with CAM level`, no factor decoders, no Take skipped edges, Disable fuel delivery, Invert phase | same absences |
| CAM 1 | `Trigger type` list 0..24 plus Scope 99; `Enable sync. without camsync`: Disable, Sync as soon as CAM is decoded, Sync at first fuel cut [enum2: enableSyncWithoutCamsyncTypes]; V3 keeps only the first two in the list and has no such setting [enum: enableSyncWithoutCamsyncTypes]; advanced filter: `camCrankTooth` tooth where cam sync must occur, `camMaxDeviation` 0..10, must be 0 for multitooth [help2: ignition_Secondarytrigger.html] | list adds User defined 98 with `User cam min/max tooth`, `Next edge rejection angle` [def1: secTrigUserMinToth, camNextEdgeRejectionAngle] |
| VR reference | plain VR sensor input fixed at 350 mV; sensitivity table optional [help2: ignition_Secondarytrigger.html] | |
| CAM 2 | `cam2Types` incl. Multitooth 1, VW R32 4 teeth 2, BMW Multitooth 4, Prim Trig tooth range 6, 1JZ, 2JZ second CAM 8; the help recommends Prim Trig tooth range and keeps the rest for compatibility [enum2: cam2Types; help2: cam2.html] | same list without 1JZ/2JZ [enum1: cam2Types] |
| disableCamSyncOver | 500..20000 rpm, default 20000 [def2: disableCamSyncOver] | 500..18000, default 18000 [def1: disableCamSyncOver] |
| Log | `ignError` values 0, 1, 2, CAM SYNC ERROR 4, CAM SYNC ERROR, TOOTH OUT OF RANGE 5, FALSE SEC TRIGGER, FILTERED 8, FALSE PRIM TRIGGER, FILTERED 16 [enum2: ignError]; names `Cam signal present`, `Cam #2 signal present`; no Trigger error count [logdef2: ignError, camSyncPresent] | same `ignError` numbers; same sync list [logdef1: ignError, emuIgnStatus] |
| Scope file | `.emubscp` per guide, V2 help says `*.emuscp`; Enable scope required [pdf: guide3 p75; help2: scope.html] | `*.emuscp` [help1: scope.html] |

`ignError` numbers differ: 5 is FALSE SEC TRIGGER in V3 and CAM SYNC ERROR, TOOTH OUT OF RANGE in V2 and Classic; V2 values are 1, 2, 4, 5, 8, 16 (bit values), V3 uses 1, 2, 5, 6, 7.
Decode a V2 log with V2's list. V2 change log items: advanced sync-window modes in 2.169 and "min = max forces the tooth in both revolutions" [pdf: changelog2 p2, p7].
Classic change log: Sync without camsync modes "as soon as CAM is decoded" and "at first fuel cut" [pdf: changelog1 p1].
V2 first-tooth and angle ranges equal V3 (0..57, 30..120) [def2: firstTriggerTooth, triggerAngle]. The migration guide warns that the V2 importer is limited and the
ignition timing must be checked with a timing light after the first start [pdf: migration p4].

## Flaws to look for
- Primary trigger type or CAM 1 pattern number from another firmware line (value 24, 27, 2 mean different things); compare the text, not the number [enum: primTrigerType; enum2: primTrigerType].
- `Num teeth` that does not match the type: 60-2 with 58, a CAM-wheel type with the full cam tooth count instead of half, a converted type (Subaru 36-2-2-2, VQ35) with something other than 12 [help: Ignition#Triggers/Primarytrigger].
- 360 / Num teeth not an integer, or Num teeth x 2 not divisible by `numCylinders`; ignition events on a missing tooth [help: Ignition#Triggers/Primarytrigger].
- `Ignition angle lock` still on in a tune; `lockIgnition` = 1 or `ignLockCorr` = YES in a log while the ignition table should apply [pdf: howto-trigger p8; logdef: ignLockCorr].
- Ignition table advance above `Trigger angle`; advance can never exceed it [pdf: howto-trigger p5].
- `Disable fuel delivery` left on after timing work: no injection [def: disableFuelDelivery].
- Multitooth primary with CAM 1 "Do not use" and no CAM 1 pattern: type 2 needs cam sync [help: Ignition#Triggers/Secondarytrigger]. CAM-wheel types (13, 30, 32) with a CAM 1 pattern other than Do not use.
- `Disable camsync above RPM` below redline on a VVT engine: cam angle calculation stops above it [help: Ignition#Triggers/Secondarytrigger].
- Cam and crank edges that overlap (Trigger edge): `CAM sync trigger tooth` wandering in a log of a multitooth engine [help2: ignition_triggerEdge.html].
- `Primary teeth window` range for CAM 1 or CAM 2 that excludes the real tooth over the VVT travel: jumps in `VVT CAM2 angle` [help2: cam2.html; logdef: cam2Angle].
- "Wasted spark only during cranking" with a primary type whose vendor row says it cannot start in wasted spark (multitooth, VQ35, Nissan, Rover 18-1-18-1) [help: Ignition#Coils/Ignitionoutputs; help: Ignition#Triggers/Secondarytrigger].
- Audi or Nissan trigger with `injAngleCtrl` other than "Start at ignition event" [help: Ignition#Triggers/Primarytrigger].
- Hall sensor with Pullup None or a Medium filter: the vendor advises pullup 1K and no filter for Hall, and a pulldown (1K) for VR [help: Sensorsandinputs#Digitalinputs/Primarytrigger].
- Logs with `Trigger sync status` flipping back to SYNCHRONISING, `Trigger error` non-zero, `Trigger error count` rising, or `CAM1 signal present` = NO while running [logdef: ignSyncStatus, ignError, triggerErrorCnt, camSyncPresent].
- Definition max ignored: `primTrigInputFilter` value 2 (Medium) in a project although the definition max is 1; the Lexus and Lotus presets do it [def: primTrigInputFilter; client: XML/triggers/LEXUS IS200 1G-FE.xml].
