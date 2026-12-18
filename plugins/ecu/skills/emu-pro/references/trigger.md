# EMU PRO: trigger, sync and base timing

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Model and id map
- 2. Input hardware and per-input settings
- 3. Primary trigger settings and patterns
- 4. Secondary trigger settings and patterns
- 5. First TDC angle, engine geometry, phase
- 6. Sync states, counters and diagnostic channels
- 7. Cranking detection
- 8. Scope panel
- 9. Base maps as observations
- 10. Verifying base timing
- 11. Changes by firmware version
- Flaws to look for

Scope: crank and cam decoding, the TDC reference and how to check it. Spark tables and coil outputs:
[ignition.md](ignition.md). Cam position for VVT control: [vvt.md](vvt.md). Pins and electrical limits:
[pinouts.md](pinouts.md), [hardware.md](hardware.md). How values are stored in the file:
[project-file.md](project-file.md).

## 1. Model and id map

- Engine position (where TDC is) comes only from the primary trigger. Engine phase (which of the two
  revolutions) comes only from the secondary trigger [help: trigger#trigger].
- An asymmetric crank wheel (missing or extra teeth, uneven spacing) gives TDC on its own and allows
  wasted spark. Fully sequential operation on a 4-stroke needs a cam (secondary) signal. 2-stroke and rotary
  need no secondary trigger [help: trigger#syncState, trigger#primary].
- A symmetric crank wheel needs the secondary trigger even for TDC [help: trigger#primary].
- Scope ids: `trigger/syncState`, `trigger/primary/...`, `trigger/secondary/...`, `trigger/firstTdcAngle`,
  `trigger/camshaftsVrThreshold`, diagnostic channels under `trigger/` [def: trigger].
- Sensor type, pull resistor, filter and threshold are not in the trigger scope. They belong to the input
  resource: `resources/digitalInputs` (array of 10, struct `eDigitalInputResource`) [def: resources/digitalInputs].
- Most trigger settings carry `initMask="trigger"` in the definition. What the client does on a change of
  such a setting (for example a restart of the decoder) is not documented.

## 2. Input hardware and per-input settings

| Fact | Value | Source |
| --- | --- | --- |
| Crank input | Digital 1 only (`ePrimaryDigitalInputIndex`: 1 = "Digital 1"), pin A21, both models | [enum: ePrimaryDigitalInputIndex] [pdf: pinout8 p4] [pdf: pinout16 p4] |
| Cam (secondary) input | Digital 2 to 8; Digital 9 and 10 exist on PRO-16 only (`hardware="PRO16"`) | [enum: eDigitalInputIndex] |
| Sensor kinds | VR, Hall or magnetoresistive | [pdf: pinout16 p2] [pdf: pinout8 p2] |
| Max input voltage | Digital 1: 120 V; other digital inputs: 50 V | [pdf: pinout16 p2] |
| Threshold sharing (PRO-16) | Digital 7 with 9, Digital 8 with 10; Digital 9/10 share pins with Analog 19/20 | [pdf: pinout16 p2] |
| Wiring example | crank on Digital 1 with shield, Digital GND A20; cams on Digital 2 and 3 | [pdf: wiring-4cyl p1] |

Per-input settings `resources/digitalInputs` [def: resources/digitalInputs]:

| Setting (id) | Options or range | Default |
| --- | --- | --- |
| Sensor type (`sensorType`) | 0 "VR", 1 "Hall" [enum: eSensorType] | 1 Hall |
| Pullup / pulldown (`pullupdn`) | 0 "None", 1 "Pullup 1K", 2 "Pulldown 1K" [enum: eDigitalInputPuPd] | 0 |
| Filter (`filter`) | 0 "No filter", 1 "Filter low", 2 "Filter medium", 3 "Filter high" [enum: eDigitalInputFilter] | 0 |
| Threshold (`threshold`) | raw 0 to 255, divider 51, so 0 to 5.0 V; shown only when Sensor type = VR | 0 |

- Hall: threshold is fixed at 2.5 V and the Threshold field is ignored, on both primary and secondary
  [help: trigger#primary/sensorInput, trigger#secondary/sensorInput].
- VR on Digital 1: a dedicated circuit sets the threshold automatically. The Threshold field is not used
  for Digital 1 [help: trigger#primary/sensorInput].
- VR on the secondary input: the threshold comes from the table "Camshafts VR threshold" (the help calls
  it "Camshafts VR sensitivity" under Trigger/Settings) [help: trigger#secondary/sensorInput].
  `trigger/camshaftsVrThreshold`: 8 points over `engine/rpm`, raw divider 10, 0 to 5.0 V, default 1.0 V.
  A low value invites noise, a high value loses the signal; VR output rises with RPM
  [def: trigger/camshaftsVrThreshold] [help: trigger#camshaftsVrThreshold].
- What the per-input Threshold field does for the secondary input is not documented (help: "not used").
- Pull resistor advice: pull-down for VR; pull-up for a Hall sensor without an internal pull-up
  [help: trigger#primary/sensorInput].
- Digital # State channel: 1 above the threshold, 0 below [help: resources#digitalInputs0/state].

## 3. Primary trigger settings and patterns

Settings [def: trigger/primary]:

| Setting (id) | Unit, range, default | Meaning |
| --- | --- | --- |
| Input (`sensorInput`) | 1 = Digital 1 | fixed |
| Edge (`sensorEdge`) | 0 "Falling", 1 "Rising" [enum: eEdge]; default 0 | edge used for decoding; marked on the Scope [help: trigger#primary/sensorEdge] |
| Initial reading delay (`sensorInitialReadingDelay`) | ms, 0 to 250, default 10 | signal on Digital 1 ignored this long after the start, to drop start-up noise [help: trigger#primary/sensorInitialReadingDelay] |
| Pulse duration min (`sensorPulseDurationMin`) | µs, 0 to 10, default 5 | pulses shorter than this are ignored (added 232.0) [pdf: changelog p6] |
| Pattern (`pattern`) | `ePrimaryTriggerPattern`, default 0 None | table below |
| Teeth count (incl. missing) (`pattern/nominalTeethCount`) | 1 to 60, default 60 | teeth including missing ones, excluding extra ones: 60-2 = 60, Honda 12+1 = 12 [help: trigger#primary/pattern/nominalTeethCount] |
| Multitooth divider (`pattern/multitoothDivider`) | 1 to 60, default 1 | N: Multitooth uses every nth tooth [help: trigger#primary/pattern/multitoothDivider] |
| Multitooth offset (`pattern/multitoothOffset`) | 0 to 59, default 0 | which tooth is counted when the divider is above 1 [help: trigger#primary/pattern/multitoothOffset] |
| Gap detection (`pattern/gapDetection`) | 0 "Standard decoder", 1 "High compression ratio decoder" [enum: ePrimaryGapDetection] | see below |

Gap detection: option 1 is meant for the missing-tooth patterns (N-1, N-2, N-3) and Subaru FA24DIT, on
engines whose crank slows down a lot while cranking, such as high compression or single-cylinder engines
[help: trigger#primary/pattern/gapDetection]. Added in 222.0 [pdf: changelog p15].

Primary patterns, all options of `ePrimaryTriggerPattern` in paramlist order [enum: ePrimaryTriggerPattern].
"Sub-settings" = which of teeth count (T), divider/offset (D) and gap detection (G) the client shows,
from the `<control>` rules [def: trigger/primary]. Tooth 0 notes are from the help
[help: trigger#primary/pattern].

| Value | Option text | Sub-settings | Tooth 0 and notes |
| --- | --- | --- | --- |
| 0 | None | none | |
| 1 | N-1: Toothed wheel with 1 missing tooth | T, G | tooth after the gap |
| 2 | N-2: Toothed wheel with 2 missing teeth | T, G | tooth after the gap |
| 3 | N-3: Toothed wheel with 3 missing teeth | T, G | tooth after the gap |
| 4 | N+1: Toothed wheel with additional tooth | T | tooth after the extra tooth; Honda K20 12+1: T = 12 |
| 9 | N: Multitooth | T, D (offset only if divider > 1) | needs a secondary trigger; T is the count after the divider |
| 27 | CAM N-1: Toothed wheel with 1 missing tooth | T, G | experimental; wheel on the cam, wired to Digital 1 |
| 28 | CAM N-2: Toothed wheel with 2 missing teeth | T, G | experimental |
| 29 | CAM N-3: Toothed wheel with 3 missing teeth | T, G | experimental |
| 30 | CAM N+1: Toothed wheel with additional tooth | T | experimental |
| 19 | Audi 135 teeth | none | divided by three to 45 teeth per rev; works with secondary "Audi 135 secondary trigger" |
| 20 | BMW E30 M3 116 teeth | none | no help text |
| 8 | Ford TFI | T | factory Ford TFI wheel |
| 14 | Honda J35A8: 24-1-1 | none | no help text |
| 21 | Lamborghini Gallardo 5.0: 36-1-1-1-1 | none | 3, gap, 13, gap, 2, gap, 14, gap; tooth 0 = first of the group of three |
| 12 | Mazda RX8: 36-2-2-2 | none | no help text |
| 13 | Mitsubishi EvoX: 36-2-1 | none | 17, 1 missing, 16, 2 missing; tooth 0 after the double gap |
| 16 | Mitsubishi 3A92: 36-2-1-1 | none | no help text |
| 5 | Nissan 350Z: 3*(12-2) | none | three groups of 10; cam sync picks which gap is tooth 0 |
| 6 | Nissan RB: 180 teeth | none | reduced to a 60-tooth wheel (÷3); pairs with "Nissan RB windows" |
| 17 | Porsche 129 teeth | none | no help text |
| 18 | Porsche 132 teeth | none | no help text |
| 22 | Renault 5: 2*(22-2) | none | experimental |
| 7 | Subaru EJ: 36-2-2-2 | none | 13, 2 missing, 16, 2 missing, 1, 2 missing; tooth 0 after the double gap split by one tooth |
| 10 | Subaru EZ: 36-2-2-2 | none | 19, 2 missing, 11, 2 missing, 1, 2 missing |
| 24 | Subaru FA24DIT: 36-3-2 | G | experimental; 16, 2 missing, 17, 3 missing; tooth 0 after the 3-gap; vendor advises G = 1 |
| 11 | Viper V10: 5*(4-2) | none | no help text |
| 25 | Dodge Neon: 16-2-2-4 | none | experimental; 3, 4 missing, 4, 2 missing, 1, 2 missing; edge choice matters [pdf: changelog p9] |
| 15 | 2*(30-2) | none | no help text |

- `experimental="1"` is set on values 22, 24, 25 and 27 to 30 in the definition [enum: ePrimaryTriggerPattern].
  How the client treats experimental options is not documented.
- The CAM patterns read a cam-mounted wheel on Digital 1 (added 232.0) [pdf: changelog p6].
- The changelog of 230.5 writes FA24DIT as "36-2-3"; the paramlist says "36-3-2" [pdf: changelog p9].

## 4. Secondary trigger settings and patterns

Settings [def: trigger/secondary]:

| Setting (id) | Unit, range, default | Meaning |
| --- | --- | --- |
| Input (`sensorInput`) | `eDigitalInputIndex`: 0 "None", 2 to 10 "Digital n"; default 0 | |
| Edge (`sensorEdge`) | 0 "Falling", 1 "Rising"; default 0 | |
| Pattern (`pattern`) | `eSecondaryTriggerPattern`, default 0 | table below |
| Invert engine phase (`invertEnginePhase`) | bool, default 0 | for swapped engine cycles; moves ignition and injection events of each cylinder by 360° [help: trigger#secondary/invertEnginePhase] |
| Disable sync above engine RPM (`disableSyncAboveRPM`) | rpm, 500 to 20000, default 20000 | secondary signal ignored above this RPM; 20000 = off [help: trigger#secondary/disableSyncAboveRPM] |

Patterns, all options of `eSecondaryTriggerPattern` [enum: eSecondaryTriggerPattern]; extra settings from
the `<control>` rules [def: trigger/secondary]; behaviour from [help: trigger#secondary/pattern]:

| Value | Option text | Extra settings | How sync is found |
| --- | --- | --- | --- |
| 0 | None | | no phase; wasted spark only |
| 1 | 1 tooth | | one tooth per cycle; tooth 0 = next primary tooth (multitooth) or the next gap/extra tooth |
| 5 | N-1 | | sync when DT > 1.50 × prevDT, same as "Longer than factor" 1.50 |
| 2 | N+1 | | sync when DT < 0.50 × prevDT, same as "Shorter than factor" 0.50 |
| 3 | Longer than factor | Value (`factorMin`) | the tooth whose factor exceeds Value; pick Value just under the largest factor |
| 8 | Shorter than factor | Value (`factorMax`) | the tooth whose factor is under Value; pick Value just over the smallest factor |
| 9 | Factor sequence | First/Second/Third factor + values | two or three consecutive factors, read left to right on the Scope; third may be "None" |
| 6 | Primary teeth window | Primary window start/end (`primaryWindowStart`, `primaryWindowEnd`) | a cam edge inside a window counted in primary teeth around the gap |
| 7 | Primary impulses before tooth #0 | Primary impulses (`primaryImpulsesBeforeTooth0`) | a cam edge in the last n primary pulses before the gap |
| 11 | Signal level | | cam input level at the start of a crank revolution; high = cycle start; needs a primary wheel with exactly one sync point (for example 60-2) |
| 10 | Audi 135 secondary trigger | Mask input (`sensor2Input`) | crank pin sensor on the secondary input, cam Hall on Mask input; sync on the selected edge while Mask is high |
| 52 | Hemi Gen 3 (15 teeth) | | OEM HEMI Gen III (5.7, 6.2, 6.4) cam wheel |
| 4 | Nissan RB windows | Nissan sync window width (`nissanSyncWindowWidth`) | windows 4, 6, 8, 10 primary teeth wide; tooth 0 = first tooth after the edge opening the chosen window (the primary "Nissan RB" help instead puts tooth 0 in the next window: width 4 gives tooth 0 in window 6) |
| 51 | Nissan GTR | | OEM R35 VQ38DETT wheel |

- Factor = current tooth interval divided by the previous one, both measured edge to edge on the same
  edge type. The client computes factors; the Scope shows them with the "f" toolbar button
  [help: trigger#secondary/pattern].
- Factor scaling [def: trigger/secondary/pattern]: `factorMin` raw divider 50, 0.02 to 20.0, default
  raw 150 = 3.00; `factorMax` divider 100, 0.01 to 1.00, default 0.60. Sequence values divider 100.
  `eFactorCondition`: 0 "None", 1 "Shorter than", 2 "Longer than", 3 "In range" [enum: eFactorCondition].
  The first condition cannot be None (min 1).
- Window and count settings: `primaryWindowStart` 0 to 100 tooth (default 0), `primaryWindowEnd` 1 to
  100 (default 99), `primaryImpulsesBeforeTooth0` 0 to 250 (default 5), `nissanSyncWindowWidth` 1 to 30
  (default 4) [def: trigger/secondary/pattern].
- The cam wheel turns at half crank speed, so the Scope range covers exactly two primary cycles
  [help: trigger#secondary/pattern].
- From 225.0 the "Signal level" pattern can sync on either phase, which can save one crank turn at start
  [pdf: changelog p14]. "Signal level" was added for the BMW N52 in 220.1 [pdf: changelog p16].
- Cam sync and VVT: the same cam sensor input may feed both the secondary trigger and a VVT position
  read-out (all base maps in section 9 do this). For VVT pick the edge that gives evenly spaced teeth,
  which may differ from the sync edge [pdf: guide p114]. VVT set-up: [vvt.md](vvt.md).

## 5. First TDC angle, engine geometry, phase

- First TDC angle (`trigger/firstTdcAngle`): raw divider 10, unit `°cycle`, 0 to 719.9, default 0
  [def: trigger/firstTdcAngle]. It is the angle from primary tooth 0 (first tooth after the gap) to TDC
  of the first cylinder in the firing order, set from the engine design. The firing order should normally
  start with cylinder 1. The help drawing shows a 36-1 wheel, falling edge, with 80° between tooth 0 and
  the sensor when cylinder 1 is at TDC [help: trigger#firstTdcAngle].
- [assumed] Which way a change moves the real spark is not stated in any source. In the help drawing,
  tooth 0 has already passed the sensor by 80° (rotation arrow) when cylinder 1 is at TDC, so TDC is read
  as First TDC angle degrees after tooth 0 reaches the sensor. If that holds, a larger value moves the
  ECU's TDC later and every spark later (strobe shows less advance). Test: with the lock on, raise the
  value by 1.0° and check that the strobe reading drops by 1° (section 10).
- `engine/type` (`eEngineType`): 0 "Four stroke", 1 "Two stroke", 2 "Rotary" [enum: eEngineType].
  Cycle is 720° for 4-stroke and 360° for 2-stroke and Wankel [help: trigger#primary/fullCycleTooth].
- Cylinder count, firing order (1-based: 1 = "Cylinder 1"), TDC spacing ("Even fire" / "Odd fire") and
  Custom TDC positions are in the engine scope and set event spacing; details in
  [ignition.md](ignition.md) section 2 [def: engine/cylindersCount, engine/firingOrder, engine/tdcSpacing].
- Phase: if cylinders fire one revolution off, set Invert engine phase (section 4). A strobe on the crank
  marks cannot show a 360° error, because both crank TDCs look the same.

## 6. Sync states, counters and diagnostic channels

`trigger/syncState` uses `eSyncState` [enum: eSyncState] [help: trigger#syncState]:

| Value | Text | Meaning |
| --- | --- | --- |
| 0 | No sync | nothing seen on the primary input |
| 1 | Skipping time | waiting out Initial reading delay before counting |
| 2 | Skipping impulses | a minimum number of teeth must pass first |
| 3 | Searching | counting teeth, looking for sync |
| 4 | Primary synced | crank synced; only used when a secondary trigger is set |
| 5 | Synced | events are generated; with a secondary: TDC and phase known; without: TDC known |

- The status bar shows this channel. The Software Guide still lists the old text "Fully synced"
  [pdf: guide p15]; it was renamed "Synced" in 98.0 [pdf: changelog p42].
- The Scope marks the Searching state with the letter "s" [pdf: changelog p47].

Diagnostic channels [def: trigger] [help: trigger]:

| Channel (id) | Meaning |
| --- | --- |
| `primary/samples`, `secondary/samples` | tooth pulse counters; wrap to zero |
| `primary/fullCycleTooth` ("Cycle tooth") | 0 up to the teeth in one cycle (720° or 360°) |
| `primary/rotationToggle` | flips 0/1 each crank turn |
| `primary/rejectedSpikes`, `secondary/rejectedSpikes` ("Rejected pulses") | rejected noise events (renamed from "Rejected spikes" in 232.0 [pdf: changelog p8]) |
| `primary/missingToothPosition` | for software development |
| `secondary/syncs` | count of cam sync recognitions |
| `secondary/syncFullCycleTooth` ("Sync cycle tooth") | primary tooth where cam sync happened; keep it away from the gap around tooth 0 |
| `syncLostCount` | sync losses; replaced "Unexpected missing tooth" in 232.0 [pdf: changelog p8] |
| `stopsCount` ("Stops") | counted when more than 200 ms passes between two primary teeth |
| `ignitionEvent` | event number 1, 2, ... in firing order; development value |
| `ignInterventions`, `ignLastIntervention` | coil on-time timeouts (trigger errors) and the event number of the last one |
| `pumpInterventions`, `pumpLastIntervention` | high-pressure pump equivalent; see [gdi.md](gdi.md) |
| `queueSize`, `queueSizeMax`, `queueFullCount` | development values; queue full count should stay 0 |
| `executedSparkCut`, `executedFuelCut` | per-cylinder cut flags, bitfield `eAllCylinders` (bit 0 = cylinder 1) |

- Since 232.0 the decoder drops sync and re-syncs when it sees interference on the primary input, so a
  rising `syncLostCount` with normal running points at noise [pdf: changelog p6, p7].
- Ignition intervention: a timeout turns an ignition output off when it stays on too long, from trigger
  errors or software faults. The last-intervention event number is the cylinder's position in the
  firing order [help: trigger#ignInterventions, trigger#ignLastIntervention].
- Dwell error per cylinder also exposes trigger faults; a wrong edge on a gapped wheel gives large dwell
  errors near the gap [help: ignition#coils/dwellTime/errorCylS]. See [ignition.md](ignition.md) section 4.
- No check-light source exists for trigger faults (`eCheckLightSource` has none) [enum: eCheckLightSource].

## 7. Cranking detection

- `engine/state` (`eEngineState`): 0 "Inactive", 1 "Cranking", 2 "Running" [enum: eEngineState].
- Cranking / Activation / Engine RPM max (`cranking/engineRpmMax`): the speed above which the engine
  counts as running [help: cranking#engineRpmMax]. Stored raw u8 with `divider="0.1"`, so displayed
  RPM = raw × 10: 0 to 2000 rpm, default raw 50 = 500 rpm [def: cranking/engineRpmMax].
- Cranking ignition angle: `cranking/ignitionAngle`, °BTDC, -120.0 to 80.0, default axis CLT with
  20.0° at 0 °C and 10.0° at 70 °C [def: cranking/ignitionAngle]. Used while cranking is active
  [help: cranking#ignitionAngle]. Cranking fuel and blocks: [fuel-start.md](fuel-start.md).
- Since 110.5 a small Teeth count (for example 2) no longer makes the decoder see an engine stop at the
  start of cranking [pdf: changelog p29]. Since 91.0 RPM is computed in Searching too, which removed
  RPM spikes while cranking [pdf: changelog p47].

## 8. Scope panel

- Records primary, secondary and all cam inputs; shows calculated TDC, injection, dwell and knock window
  per cylinder. Inputs must be assigned (with correct type, pull and filter) to see a signal; the pattern
  may be left unset [pdf: guide p39] [help: trigger#trigger]. Open with F9 and search "Scope".
- Toolbar: Open scope, Save scope, More commands > Configure VVT angles, zoom, Get scope data, Draw
  vertical lines (bar per primary tooth interval), Show factors, Lock to engine cycle, Show ignition
  output timing [pdf: guide p39, p40].
- Show ignition output timing on: real output timing. Off: theoretical spark timing including latency.
  The latency value is stored in the scope file; a change needs a new recording [pdf: guide p40].
- To record: click Get scope data, crank, and stop when the graph appears. Event rows: `tdc#`, `inj#`, `ign#`
  (dwell and spark), `knk#` (knock window), `pump#` [pdf: guide p40].
- A saved trace can be used for later analysis or vendor support [pdf: guide p39]. The Guide does not name the
  scope file extension.

## 9. Base maps as observations

Shipped maps, all on a 60-tooth wheel with 2 missing (pattern 2, Teeth count 60, edge Falling)
[maps]. Not recommendations.

| Map | Digital 1 | Secondary | First TDC angle | Other |
| --- | --- | --- | --- | --- |
| BMW B48B20A Gen 1 | Hall, Pullup 1K | D2, "Signal level", Falling | 90.0 | |
| BMW B58TU Gen 2 | Hall, Pullup 1K | D2, "Signal level", Falling | 86.0 | |
| BMW S54B32 | VR, no pull, Filter high | D4, "N-1", Falling | 88.0 | |
| BMW S65B40 | VR, no pull, Filter medium | D4, "N+1", Rising | 65.0 | Invert engine phase on |
| Camaro / Corvette LT1, LT4 (4 files) | Hall, Pullup 1K | D2, "Signal level", Rising | 78.0 | |
| Mini R56 N14 | Hall, Pullup 1K | D2, "Longer than factor", Value raw 75 = 1.50 | 116.0 | |

- In every map the secondary input is also a VVT position input (B48, LT, N14: intake cam on D2; S54,
  S65: exhaust cam on D4). The LT maps sync on the rising edge and read VVT on the falling edge [maps].
- Initial reading delay 10 ms and Disable sync above 20000 rpm in all maps; Pulse duration min 5 µs and
  Gap detection 0 where present [maps]. Camshafts VR threshold is the default 1.0 V everywhere.
- Map files saved before 232 (S54 and S65 at project format 0.216, N14 at 0.225) still list a channel
  `unexpectedMissingTeeth`, the name that 232.0 replaced [maps: BMW S54B32, BMW S65B40, Mini R56 N14]
  [pdf: changelog p8].
- LT1/LT4 adapter: crank on Digital 1, cam on Digital 2 [pdf: lt1-adapter p6].

## 10. Verifying base timing

The vendor method is the ignition lock plus a strobe; the help asks for a strobe check after each
trigger change [help: trigger#trigger, ignition#angle/lock].

1. Set the input resource (type, pull, filter), then record a Scope while cranking. Check edge polarity
   and, for factor patterns, the factors [pdf: guide p39, p40].
2. Set pattern, teeth and secondary. Confirm Sync state reaches 5 "Synced" while cranking, `syncs`
   counts, and Sync cycle tooth is not at the gap.
3. Enter First TDC angle from the engine geometry (section 5).
4. Ignition / Angle / Lock on (`ignition/angle/lock`), Lock value (`lockValue`, °BTDC, default 10.0)
   [def: ignition/angle/lock]. While locked every strategy's angle is replaced; Angle Source reads 6
   "Ignition lock" [help: ignition#angle/lock] [enum: eIgnitionAngleSource]. Per the help schematic the
   lock also bypasses per-cylinder trim and knock retard [help: ignition#angle].
5. Strobe cylinder 1 at cranking and at idle. Adjust First TDC angle until the marks read the lock value.
   The lock is also the vendor's way to verify the coil assignment [help: ignition#angle/lock].
6. Check at higher RPM. Ignition latency (`ignition/latency`, µs, 0 to 200, default 40) is a fixed time,
   so its angle grows with RPM: 40 µs is 1.44° at 6000 rpm (6 × rpm × time). The help does not
   describe what the setting does [def: ignition/latency] [help: ignition#latency].
7. Turn the lock off; the help asks to disable it after the check [help: ignition#angle/lock].

## 11. Changes by firmware version

| Version | Change | Source |
| --- | --- | --- |
| 96.0 | secondary "N-1" now uses a 150% factor; old projects are converted to "Longer than factor 200%" | [pdf: changelog p43] |
| 98.0 | "Fully synced" renamed "Synced" | [pdf: changelog p42] |
| 110.0 | EvoX 36-2-1 decoder changed: before 110.0 two cylinders were 10° retarded; re-check base table and per-cylinder corrections | [pdf: changelog p30] |
| 111.0 | Audi 135, BMW 116, Porsche 129/132 | [pdf: changelog p28] |
| 219.0, 220.1 | Renault 5; secondary "Signal level" | [pdf: changelog p18, p16] |
| 222.0 | Gap detection | [pdf: changelog p15] |
| 230.5 | Subaru FA24DIT, Dodge Neon | [pdf: changelog p9] |
| 232.0 | Pulse duration min; CAM patterns; auto re-sync on noise; Sync lost count; Rejected pulses | [pdf: changelog p6 to p8] |
| 216.6, 225.4, 226.4 | primary decoder more resistant to noise | [pdf: changelog p12] |
| 216.7, 225.7, 226.7 (legacy, with client 261.2.2) | same, when Disable sync above engine RPM is used | [pdf: changelog p2] |

## Flaws to look for

- Secondary Pattern 0 "None" with a Secondary Input set, or Secondary Input 0 "None" with a Secondary Pattern
  set, in a sequential project [def: trigger/secondary].
- Hall sensor with `pullupdn` 0 and no external pull-up; VR with Pullup 1K (help: pull-down for VR).
- Secondary on Digital 9 or 10 in a PRO-8 project (those inputs are PRO-16 only).
- Pattern 9 "N: Multitooth" with Secondary pattern 0: no TDC reference is possible.
- Multitooth Teeth count entered before the divider instead of after it.
- N+1 Teeth count including the extra tooth (Honda 12+1 must be 12).
- `firstTdcAngle` left at 0 (default) or copied from another engine without a strobe check.
- `syncLostCount`, `rejectedSpikes` or `ignInterventions` rising in a log with steady RPM.
- `secondary/syncFullCycleTooth` at or next to tooth 0 or the gap.
- `queueFullCount` above 0.
- Disable sync above engine RPM below 20000 on legacy firmware 216.x, 225.x or 226.x older than .7: the
  primary-noise fix for this option came in 216.7, 225.7 and 226.7.
- `ignition/angle/lock` left on (Angle Source 6 in a log).
- EvoX 36-2-1 project from firmware before 110.0 carried forward without re-checking cylinder trims.
- Project or log that still uses `unexpectedMissingTeeth`: made before 232.0; channel names differ.
