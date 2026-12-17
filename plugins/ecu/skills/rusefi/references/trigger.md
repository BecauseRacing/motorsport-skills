# rusEFI: trigger, sync and engine position

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Mechanism in one page
- 2. Settings (Setup > Trigger, Setup > Advanced Trigger, Setup > Trigger Gap Override)
- 3. Choosing a trigger
- 4. Sensors, edges and polarity
- 5. Setting the trigger offset with a timing light
- 6. RPM and instant RPM
- 7. Diagnostic channels and tools
- 8. Symptom checks
- 9. Configuration flaws to flag

Scope: how crank and cam signals become engine position, how to pick and set up a trigger,
how to set the trigger offset with a timing light, and how to diagnose sync problems from logs.
Spark timing itself is in [ignition.md](ignition.md). VVT closed-loop control is in
[airpath.md](airpath.md). Log capture mechanics are in [logging.md](logging.md).

## 1. Mechanism in one page

Order of processing for every primary edge [fw: controllers/trigger/trigger_central.cpp:577]:

1. Edge polarity is flipped by `invertPrimaryTriggerSignal` / `invertSecondaryTriggerSignal`
   before anything else, so "rising" below always means "after inversion" [fw: controllers/trigger/trigger_central.cpp:587].
2. The edge goes to the tooth/composite logger *before* any filtering, so the logger shows noise
   too [fw: controllers/trigger/trigger_central.cpp:616].
3. If the selected pattern uses only rising edges, falling edges are dropped here
   [fw: controllers/trigger/trigger_simulator.cpp:21].
4. Optional noise filter (`useNoiselessTriggerDecoder`), then the "tooth expected now" check
   (above 1000 RPM, an edge less than 0.5 deg after the previous one is ignored as a doubled edge)
   [fw: controllers/trigger/trigger_central.cpp:831].
5. Decoder: counts edges, measures the time between considered edges, and looks for the sync gap.
6. With sync: phase of this tooth from the sync point minus the TDC position gives engine phase
   ("Sync: TDC Engine Phase", `currentEngineDecodedPhase`) [fw: controllers/trigger/trigger_central.cpp:1000],
   then RPM, then fuel/spark scheduling for events near this tooth.

### Gap detection (skipped-tooth and most OEM wheels)

- At each considered edge the decoder computes `d0/d1` (interval just finished divided by the one
  before). Logged as "Trg Sync: Trigger Latest Ratio" (`trgtriggerSyncGapRatio`).
- A sync point needs every configured ratio window to pass: window 0 tests `d0/d1`, window 1 tests
  `d1/d2`, and so on backwards in time [fw: controllers/trigger/trigger_decoder.cpp:991].
- Generic N-M wheels: window 0 = (M+1) x 0.75 to (M+1) x 1.25; when N > 6 a second window
  `d1/d2` = 0.75 to 1.25 is added [fw: controllers/trigger/decoders/trigger_universal.cpp:58]
  [fw: controllers/trigger/decoders/trigger_structure.h:17]. So 60-2: 2.25-3.75, 36-1: 1.5-2.5.
- The 36-2 preset uses 1.6-3.5 then 0.7-1.3 [fw: controllers/trigger/decoders/trigger_structure.cpp:704].
- The sync point is the first considered edge after the gap (the edge that ends the long interval).
- At each sync point the decoder checks that the number of edges since the previous sync equals the
  pattern's count. A mismatch is a trigger error: sync is dropped and the next gap re-syncs
  [fw: controllers/trigger/trigger_decoder.cpp:877].
- Running past the expected tooth count with no gap found is also an error ("too many teeth")
  [fw: controllers/trigger/trigger_decoder.cpp:961].
- A ratio above 3000 while synced adds 100 to the error counter (a huge stall or dropout)
  [fw: controllers/trigger/trigger_decoder.cpp:608].
- Wheels with no missing tooth (custom N-0, N>2) have no sync point: the decoder only counts edges,
  so the first edge seen becomes "tooth 0". Position relative to cylinder 1 is arbitrary. Use N-0
  only with a distributor (`ignitionMode` = "Single Coil") and non-sequential fuel
  [fw: controllers/trigger/decoders/trigger_universal.cpp:64] [fw: controllers/trigger/trigger_decoder.cpp:771].

### Crank sync vs phase sync (the 720 deg problem)

- A crank-speed wheel repeats every 360 deg; a 4-stroke cycle is 720 deg. The firmware alternates
  revolutions by a sync counter, so after crank sync it knows position, but the phase (which
  revolution holds cylinder 1 compression) is a guess.
- Phase needs disambiguation for every crank-speed operation mode; cam-speed patterns and
  2-stroke do not [fw: controllers/trigger/decoders/trigger_structure.cpp:136].
- A cam input with an engine-sync-capable `vvtMode1` / `vvtMode2` fixes the phase: on the cam sync tooth the
  firmware checks the crank revolution parity and, if wrong, shifts phase by 360 deg
  [fw: controllers/trigger/trigger_decoder.cpp:262] [fw: controllers/trigger/trigger_central.cpp:186].
  Each correction increments "Sync: Phase Re-Sync Counter" (`phaseResyncCounter`), and
  "Sync: phase adjustment" (`m_phaseAdjustment`) shows the shift.
- Only the cam chosen by `engineSyncCam` ("Cam for engine sync resolution") is used for phase;
  others only measure VVT. If that cam has no input pin, the firmware raises a critical error
  [fw: controllers/trigger/trigger_central.cpp:472].
- `vvtOffsets1..4` does not take part in the phase decision; it only shifts the VVT angle readout
  [fw: controllers/trigger/trigger_central.cpp:445].
- `maxCamPhaseResolveRpm` ("Maximum cam/VVT sync RPM", 50 RPM steps, 0 = always): above it the cam
  no longer changes phase. Use it when a cam signal is noisy at high RPM
  [fw: controllers/trigger/trigger_central.cpp:188].
- "Honda K Intake" cannot be the sync cam (4 even teeth) [fw: controllers/trigger/trigger_central.cpp:243].
- "Sync by MAP" (`vvtMode1` = 13) derives phase from instant MAP: compares MAP at
  `mapCamDetectionAnglePosition` with MAP 360 deg later; a rise above `mapSyncThreshold` marks the
  phase. It only runs below `cranking_rpm` [fw: controllers/trigger/trigger_central.cpp:728].
  Intended for odd-fire twins.

### What runs before full phase sync

| Condition | Ignition | Injection |
| --- | --- | --- |
| `ignitionMode` "Individual Coils", phase unknown or spinning up | runs as wasted spark [fw: controllers/math/engine_math.cpp:78] | - |
| `injectionMode` "Sequential", phase unknown, a cam input is configured | - | runs as batch, cranking or running [fw: controllers/algo/engine.cpp:609] |
| "Sequential", crank-only wheel, no cam pin | wasted spark forever | stays sequential on a guessed phase (wrong about half of the starts) [fw: controllers/algo/engine.cpp:616] |
| Symmetrical crank pattern (repeats 2, 3, 5, 6 or 12 times per cycle) | no spark until cam sync | no fuel until cam sync, warning 6006 "Not firing until we get cam sync" [fw: controllers/limp_manager.cpp:25] |
| `isPhaseSyncRequiredForIgnition` = yes ("Require cam/VVT sync for ignition") | no spark until cam sync | no fuel until cam sync [fw: controllers/limp_manager.cpp:28] |
| `ignitionMode` "Single Coil" (distributor) | fires without phase | per mode [fw: controllers/limp_manager.cpp:39] |

Log check: "Ignition: Mode" (`currentIgnitionMode`, 0 single, 1 individual, 2 wasted, 3 two
distributors) and "Sync: We Know Engine Phase" (`m_hasSynchronizedPhase`).
Flaw to flag: sequential injection on a crank-only wheel. Either add a cam sensor or use "Batch".

### Trigger errors and what they reset

On a count mismatch at sync the decoder drops crank sync, drops phase sync (back to wasted spark
and batch until the next cam tooth), discards instant RPM and re-plans all events
[fw: controllers/trigger/trigger_decoder.cpp:298]. Expect a short misfire or stumble per error.
If no edge arrives for more than 1 s, the decoder resets its whole state, including
"Trigger Error Counter" [fw: controllers/trigger/trigger_decoder.cpp:535] [fw: controllers/algo/engine.cpp:407].
So that counter counts errors since the engine last stopped, not since boot.

## 2. Settings (Setup > Trigger, Setup > Advanced Trigger, Setup > Trigger Gap Override)

| Setting (.msq name) | UI label (dialog) | Notes |
| --- | --- | --- |
| `twoStroke` | "Strokes" (Primary Trigger) | Four Stroke / Two Stroke. |
| `trigger_type` | "Trigger type" | Named OEM pattern or generic. Default 60-2 [fw: controllers/algo/defaults/default_base_engine.cpp:470]. |
| `trigger_customTotalToothCount`, `trigger_customSkippedToothCount` | "Total tooth count", "Missing/skipped tooth count" | Only for "custom toothed wheel". Count tooth positions including the missing ones (60-2: 60 and 2). |
| `skippedWheelOnCam` | "Skipped wheel location" | Only asked for generic wheels (custom, 60-2, 36-1, Half Moon, 3-1 skipped, 36_2_2_2 and a few more). Named OEM patterns fix this themselves [fw: controllers/engine_cycle/rpm_calculator.cpp:75]. Wrong value = RPM doubled or halved. |
| `globalTriggerAngleOffset` | "Trigger Angle Advance" | deg BTDC, -720..720. Angle from the sync point to TDC #1: positive when the sync point comes before TDC [fw: controllers/math/engine_math.h:45]. Default 0. |
| `triggerInputPins1`, `triggerInputPins2` | "Crank Sensor (Primary channel)" or "Cam Sensor (Primary channel)", "Secondary channel" | The secondary input is ignored unless the pattern uses two channels [fw: controllers/trigger/trigger_central.cpp:577]. |
| `invertPrimaryTriggerSignal`, `invertSecondaryTriggerSignal` | "Primary Edge", "Secondary Edge" | "Rising" = as wired, "Falling" = inverted. |
| `vvtMode1`, `vvtMode2` | "Cam mode (intake)", "Cam mode (exhaust)" (Cam Inputs) | Shared by both banks. The Single Tooth default for `vvtMode1` exists only in simulator builds [fw: controllers/algo/defaults/default_base_engine.cpp:473]; on hardware the first entry (Inactive) is the default, so set it explicitly. |
| `camInputs1..4` | "Cam sensor bank 1 intake" ... "Cam sensor bank 2 exhaust" | A cam with mode Inactive still raises warning 6727 when it sees edges. |
| `invertCamVVTSignal`, `invertExhaustCamVVTSignal` | "intake Cam Edge Select", "exhaust Cam Edge Select" | Simple cam modes (Single Tooth, Toyota 3 tooth, Honda K intake, MAP) use only the rising edge after this inversion [fw: controllers/trigger/trigger_central.cpp:140]. |
| `vvtOffsets1..4` | "VVT offset bank 1 intake" ... | Set so VVT reads 0 at the parked (default) cam position. |
| `engineSyncCam` | "Cam for engine sync resolution" | Which cam resolves phase. |
| `camSyncOnSecondCrankRevolution` | "Cam sync crank revolution" (Advanced Trigger) | "second" adds 360 deg to the TDC position, same effect as offset +360 [fw: controllers/math/engine_math.h:45]. |
| `isPhaseSyncRequiredForIgnition` | "Require cam/VVT sync for ignition" | Required for GDI; the firmware errors on GDI without it [fw: controllers/limp_manager.cpp:33]. |
| `maxCamPhaseResolveRpm` | "Maximum cam/VVT sync RPM" | See section 1. |
| `useNoiselessTriggerDecoder` | "Enable noise filtering" | Shown for 60-2 and 36-1 only. Rejects an edge arriving sooner than 2/3 of the previous same-level period [fw: controllers/trigger/trigger_central.cpp:709]. Primary channel only. |
| `overrideTriggerGaps`, `gapTrackingLengthOverride`, `triggerGapOverrideFrom1..8`, `triggerGapOverrideTo1..8` | Trigger Gap Override | Replaces all built-in windows; checks beyond the chosen count are off [fw: controllers/trigger/trigger_central.cpp:1297]. The VVT gap override (`overrideVvtTriggerGaps`) applies to the first cam pattern only [fw: controllers/trigger/trigger_central.cpp:1322]. |
| `isFasterEngineSpinUpEnabled` | "Faster engine spin-up" (Cranking > Cranking settings > Advanced) | Default enabled [fw: controllers/algo/defaults/default_cranking.cpp:22]. RPM comes from instant RPM before sync, and firing starts as soon as there is sync. |
| `cranking_rpm` | Cranking settings | Default 550 [fw: controllers/algo/defaults/default_cranking.cpp:7]. Also gates MAP phase sync. |
| `vrThreshold1_pin`, `vrThreshold1_rpmBins`, `vrThreshold1_values` | Sensors > "VR Sensor Threshold" | Boards with a PWM-set VR threshold: volts vs RPM, 0..2.5 V. Default 0.6 to 1.2 V across the RPM bins [fw: controllers/sensors/vr_pwm.cpp:69]. |
| `triggerCompCenterVolt`, `triggerCompHystMin`, `triggerCompHystMax`, `triggerCompSensorSatRpm` | - | Only for boards with comparator VR inputs. |
| `engineSnifferRpmThreshold` | "Engine Sniffer Threshold" (Controller > rusEFI console) | Default 2500 [fw: controllers/algo/engine_configuration.cpp:513]. Above it the engine sniffer, tooth and composite loggers and verbose sync prints all stop [fw: controllers/algo/engine.cpp:232] [fw: console/binary/tooth_logger.cpp:262]. |
| `verboseTriggerSynchDetails`, `silentTriggerError` | Console Logging panel | Gap prints in the rusEFI console. `silentTriggerError` defaults to "don't print" [fw: controllers/algo/defaults/default_base_engine.cpp:551], which hides error prints for patterns with more than 40 edges. |
| `triggerErrorPin` | - | Output high on a decoding error; wire an LED for road tests. |
| `alwaysInstantRpm` | Controller > Experimental 1 ("Experimental/Broken") | Leave "no". |
| `triggerEventsTimeoutMs` | Controller > Experimental 2 | 0 = off. If set, "engine stopped" after this many ms without edges [fw: controllers/trigger/trigger_central.h:164]. Too small kills RPM while cranking. |

## 3. Choosing a trigger

1. Find the engine's wheel in the "Trigger type" list ([wiki: All-Supported-Triggers]). A named
   OEM pattern carries its own TDC position, so the offset is usually near 0; the dialog says so.
   Still verify with a timing light (section 5).
2. Generic crank wheel plus a cam phase sensor: crank on the primary input, `trigger_type` =
   60-2 / 36-1 / custom, `skippedWheelOnCam` = "On crankshaft", cam on `camInputs1`, `vvtMode1` =
   the matching cam pattern ("Single Tooth" for one tooth or one window) [wiki: Trigger]. This is
   the normal way to get sequential on an aftermarket wheel, even without VVT [wiki: VVT].
3. Single cam-speed wheel with a gap: generic pattern, `skippedWheelOnCam` = "On camshaft". Full
   phase is known without a cam input.
4. Distributor with N even windows: custom N-0 at cam speed, "Single Coil", "Simultaneous" fuel.
5. A crank wheel without a gap (symmetrical) needs a cam pattern for any fuel or spark at all.
6. Teeth limits: the gap windows assume the engine does not change speed much across the gap.
   N-1 wheels at very low cranking RPM on high-compression engines can fail window 0; see the
   36-2 case study in [wiki: Trigger-Configuration-Guide] where cranking ratios hit 3.7-3.8.

## 4. Sensors, edges and polarity

- Hall / optical: digital output. Open-collector types need a pull-up (board-specific). Either
  edge decodes, but the edge choice moves the sync point by one tooth width, so set the edge first
  and the offset after. Hall works down to 0 RPM [wiki: Trigger-Hardware].
- VR: only the zero crossing is accurate. On MAX992x-style inputs the wiring polarity must be right
  in hardware: in the tooth logger a correct 60-2 shows equal low periods and one long high period
  at the gap; a long low before the long high means swap VR+ and VR-
  [wiki: Trigger-Configuration-Guide]. Bipolar inputs (for example microRusEFI) can fix polarity
  with "Primary Edge" instead.
- Wiki vs code: the wiki still says to set "Use only rising edge". That option no longer exists;
  each pattern picks its edges itself [changelog: December 2022]. Only "Primary Edge" remains.
- "60-2 Wrong Polarity" is a separate preset (renamed from "60/2 VW" [changelog: August 2024]).
  Prefer fixing polarity on a plain 60-2.
- VR noise: raise the threshold curve at the RPM where noise appears; too high a threshold at
  cranking loses teeth. Shielded twisted pair, shield grounded at the ECU end only, away from coil
  wiring.

## 5. Setting the trigger offset with a timing light

Code facts behind the procedure:
- "fixed" `timingMode` makes the base advance `fixedTiming` ("Fixed Timing", deg) in cranking and
  running, with no knock or limiter corrections [fw: controllers/algo/ignition/ignition_state.cpp:254].
- But per-cylinder ignition trims, `sparkHardwareLatencyCorrection` and Lua timing adders are still
  applied in fixed mode [fw: controllers/algo/engine2.cpp:153] [fw: controllers/algo/ignition/ignition_state.cpp:289].
- `fixedModeTiming` exists in the tune but nothing reads it. Use `fixedTiming`.
  (The "Ignition hardware" dialog shows the right one.)

Steps (fuel off throughout the static part) [wiki: How-Do-I-Set-My-Trigger-Offset]:
1. Confirm stable sync first: cranking with fuel and spark off, "Sync: We have sync"
   (`m_hasSynchronizedCrank`) = 1 and "Trigger Error Counter" (`totalTriggerErrorCounter`) flat.
2. Fuel off: injection disabled and injector fuse out. Fire extinguisher at hand.
3. Zero every per-cylinder ignition trim and `sparkHardwareLatencyCorrection`; check no Lua script
   alters timing.
4. Ignition > Ignition hardware: `timingMode` = "fixed", `fixedTiming` = a value that has a mark on the
   pulley (0 or 10 BTDC).
5. Plugs out (smooth cranking speed), timing light on cylinder 1's lead. With coil-on-plug, extend
   coil 1 with a spare lead and a grounded plug. Never let a coil fire with nothing to ground to: it
   can damage the coil and shock you. Keep fuel and fuel vapour away from open sparks, and keep
   hands off the leads while cranking [assumed: standard shop safety].
6. Crank. Change `globalTriggerAngleOffset` until the light shows the `fixedTiming` value.
   A larger offset tells the ECU that TDC comes later after the sync point, so the real spark
   moves later. Light shows too much advance: increase the offset. Too little: decrease it.
   Confirm the direction with one 5 deg step.
7. Plugs back, fuel on, start with a safe fixed value (for example 10 BTDC), re-check at idle.
   If the reading at idle differs from cranking, the difference is trigger edge lag or ignition latency;
   correct it with `sparkHardwareLatencyCorrection` (us, raising it advances timing), not the offset.
8. Check again near 3000 RPM in fixed mode if it is safe to do so. Drift with RPM means VR zero
   crossing lag, a wrong edge, or the light's own delay.
9. Set `timingMode` back to "dynamic" and restore the trims.

A timing light cannot see a 360 deg error: with wasted spark both sparks land on the mark, and with
coil-on-plug the spark lands on the mark at the wrong TDC. See section 8 for the 360 check.

## 6. RPM and instant RPM

| Log label | Channel | Meaning |
| --- | --- | --- |
| "RPM" | `RPMValue` | Average over one engine cycle (720 deg on 4-stroke), updated once per cycle at sync tooth 0 [fw: controllers/engine_cycle/rpm_calculator.cpp:337]. At 600 RPM that is every 200 ms. Above 30000 it is forced to 0. |
| "sync: instant RPM" | `instantRpm` | From the time of the last ~90 deg of rotation, every tooth [fw: controllers/trigger/instant_rpm_calculator.cpp:73]. Below 25 RPM it holds the last value. |
| "sync: instant RPM range" | `instantRpmRange` | Max minus min instant RPM over the previous cycle [fw: controllers/trigger/instant_rpm_calculator.cpp:128]. |
| "dRPM" | `rpmAcceleration` | RPM rate. |

- Engine state: RPM 0 = stopped, below `cranking_rpm` = cranking, at or above = running. A dip
  below `cranking_rpm` while running stays "running" [fw: controllers/engine_cycle/rpm_calculator.cpp:186].
- During spin-up (`isFasterEngineSpinUpEnabled`) "RPM" follows instant RPM until the first cycle
  completes [fw: controllers/engine_cycle/rpm_calculator.cpp:366].
- Spinning is declared stopped after 2 s without a cycle or when edges stop for about
  10 average tooth periods at 25 RPM [fw: controllers/engine_cycle/rpm_calculator.cpp:126].
- Instant RPM range at idle reflects firing pulses and is normal; a sudden spike in one cycle
  with a flat "RPM" points at a bad tooth, not combustion.

## 7. Diagnostic channels and tools

| Log label | Channel | Use |
| --- | --- | --- |
| "Sync: We have sync" | `m_hasSynchronizedCrank` | Crank position known. |
| "Sync: We Know Engine Phase" | `m_hasSynchronizedPhase` | 720 deg phase known. |
| "Trigger Error Counter" | `totalTriggerErrorCounter` | +1 per count mismatch, +100 per >3000 ratio. Resets at engine stop. |
| "Error: Trigger" | `isTriggerError` | Error within the last 0.3 s, or more than 4 of the last 6 sync cycles bad [fw: console/status_loop.cpp:228] [fw: controllers/trigger/trigger_central.cpp:1455]. The wiki says "4 of 6"; the code needs 5. |
| "Trg Sync: Trigger Latest Ratio" | `trgtriggerSyncGapRatio` | `d0/d1` at the last considered edge; sampled at log rate, so only min/max over time are meaningful. |
| "Trg Sync: triggerCountersError" | `trgtriggerCountersError` | Edges seen minus expected at the last sync: negative = lost teeth, positive = extra (noise). |
| "Trg Sync: wheel sync counter" | `trgsynchronizationCounter` | Revolutions since sync. |
| "Hardware events since boot 1" .. "4" | `hwEventCounters1..4` | 1 primary fall, 2 primary rise, 3 secondary fall, 4 secondary rise, after inversion and filtering. On rise-only patterns counter 1 stays 0. 16-bit, wraps. |
| "triggerPrimaryRise", "triggerPrimaryFall" | `triggerPrimaryRise`, `triggerPrimaryFall` | Same counts, 32-bit. |
| "triggerIgnoredToothCount" | `triggerIgnoredToothCount` | Doubled edges thrown away (above 1000 RPM). |
| "orderingErrorCounter" | `orderingErrorCounter` | Same edge twice in a row on both-edge patterns: a lost edge. |
| "Sync: trigger angle error" | `triggerToothAngleError` | Where the tooth arrived versus where the pattern says it should (deg; + early). Above 1000 RPM an error of 10-180 deg raises warning 9007 (early) or 9008 (late) [fw: controllers/trigger/trigger_central.cpp:851]. |
| "Sync: Phase Re-Sync Counter" | `phaseResyncCounter` | Should be 0 or 1 per start. Climbing while running = cam noise or cam tooth near crank sync. |
| "Sync: total cams front counter" | `vvtCamCounter` | Cam edges seen. Fewer than 60 cam events per 256 crank cycles sets P0341 [fw: controllers/trigger/trigger_central.cpp:1265]. |
| "vvtEventRiseCounter 1", "vvtEventFallCounter 1" | `vvtEventRiseCounter1`, `vvtEventFallCounter1` | Raw cam edges per input. |
| "VVT: bank 1 intake" | `vvtPositionB1I` | Cam angle; 0 until phase sync [fw: controllers/trigger/trigger_central.cpp:493]. |
| "Trg Sync: Cam Position 1" | `trgvvtToothPosition1` | Cam sync tooth position before wrapping. |
| "triggerChannel1", "bank 1 intake cam input" | `triggerChannel1`, `vvtChannel1` | Live input levels (slow, for bench checks). |

Warning codes: 9002 too many teeth, 9003 count mismatch at sync (any sign; the name says "not
enough"), 9004/9005 the same for a cam, 9006 doubled edge, 9007/9008 tooth early/late, 6675 cam
sync tooth within 7 deg after crank sync, 6006 waiting for cam sync, 6005 phase sync required by
setting, 6727 cam edges with mode Inactive, P0341 no cam
[fw: controllers/algo/obd_error_codes.h:2149].

Tools:
- TunerStudio "Composite Logger": primary/secondary levels, cam 1-4, sync, TDC marks, coils 1-8 and
  injectors 1-8 with timestamps. Use it to see cam-to-crank relation and that coil 1 fires near the
  TDC mark. "Primary Tooth Time Logger": rising primary edges and tooth times only; the gap shows
  as one tall bar every revolution. Both stop above `engineSnifferRpmThreshold`
  [fw: console/binary/tooth_logger.cpp:262].
- "Trigger Oscilloscope": analog VR voltage, only on boards with discrete VR hardware
  [changelog: February 2023].
- rusEFI console Engine Sniffer: same events per engine cycle with the TDC #1 line from the
  configured offset. It shows what the ECU believes, not mechanical TDC [wiki: Trigger].
- SD card: `sdLoggerMode` "Trigger bin" / "Trigger CSV" writes tooth logs without a laptop; it uses
  the same logger, so it is also cut off above `engineSnifferRpmThreshold`. Raise that setting
  temporarily to capture high-RPM sync loss.
- Console commands: `triggerinfo` (pattern, active gap window, edge counters, total errors),
  `reset_trigger`, `enable trigger_details` / `disable trigger_details` [wiki: Trigger].

Reading a tooth log: count teeth between gaps (60-2: 58 rising edges), check every gap has the
same count, compare the gap ratio against the windows above at the slowest cranking revolution,
and look for short spikes (noise) or a missing tooth in one revolution only (VR threshold, damaged
wheel).

## 8. Symptom checks

### No RPM while cranking
1. `hwEventCounters2` (primary rise) or `triggerPrimaryRise` rising? No: wrong pin in
   `triggerInputPins1`, sensor supply, missing pull-up, VR threshold too high, VR amplitude too low.
2. Edges rise but "Sync: We have sync" stays 0: wrong `trigger_type` or tooth counts, wrong edge,
   gap windows failing at cranking speed (enable `verboseTriggerSynchDetails` and read the measured
   ratios), noise adding teeth (positive `trgtriggerCountersError`).
3. Sync but no fuel or spark: symmetrical pattern waiting for cam (6006), or
   `isPhaseSyncRequiredForIgnition` with no cam edges (check `vvtCamCounter`, `vvtMode1`,
   `camInputs1`, `engineSyncCam`).
4. RPM shows 2x or 0.5x: `skippedWheelOnCam` wrong.
5. `triggerEventsTimeoutMs` set too small.

### Unstable or jumping RPM
- "Trigger Error Counter" and "Error: Trigger" climbing: noise or lost teeth. Sign of
  `trgtriggerCountersError` tells which. Check shielding, coil wiring routing, VR threshold curve,
  and try `useNoiselessTriggerDecoder` on 60-2/36-1.
- `triggerIgnoredToothCount` climbing: doubled edges (ringing VR, slow Hall edges).
- Warnings 9007/9008 at steady RPM: the pattern does not match the wheel, or a damaged tooth.
- Errors only at a particular RPM band: resonance or VR threshold curve point.

### Wrong phase by 360 deg (sequential engines)
Signs: timing light correct but the engine will not start or pops through the intake in
sequential, starts fine in "Wasted Spark" + "Batch"; "Sync: phase adjustment" changes by 360 on
every start; injector 1 in the composite log fires around the wrong TDC.
Check: the cylinder 1 spark must land at the compression TDC (both valves closed), not at the
overlap TDC 360 deg away. Confirm mechanically (cam timing marks, valve positions, or the TDC mark
on the cam sprocket) and compare with the coil 1 and injector 1 events in the composite log
[assumed: standard practice; the code cannot tell which TDC is the compression one]. Fix: add 360 to or subtract 360 from
`globalTriggerAngleOffset`, or flip `camSyncOnSecondCrankRevolution`; then re-zero `vvtOffsets1..4`
because the cam readout shifts by 360 too. With wasted spark both choices run, so test with
sequential spark and fuel before declaring it correct.

### Sync loss at high RPM
- Raise `engineSnifferRpmThreshold` above the problem RPM, capture a composite log, put it back.
- VR: threshold too low lets ignition noise through; amplitude at high RPM can exceed the input
  range on weak conditioners. Hall: pull-up too weak rounds edges at high frequency.
- Cam noise only: "Sync: Phase Re-Sync Counter" climbs at high RPM; set `maxCamPhaseResolveRpm`
  just above cranking/idle.
- Gap ratio above 3000 adds 100 errors at once: a dropout of many teeth (loose connector).
- Composite log shows edges arriving too early (9007) only under load: crank torsional vibration
  or a loose wheel.

## 9. Configuration flaws to flag

- `globalTriggerAngleOffset` never verified with a timing light, or copied from another engine.
- `timingMode` left "fixed" after setup (no table, no knock, no limits).
- Sequential injection on a crank-only wheel (random phase each start).
- "Individual Coils" without a cam: silently runs wasted spark; coils fire twice per cycle, so
  check dwell and coil heat.
- Cam pin set on a VVT input but `vvtMode1` / `vvtMode2` Inactive (warning 6727, no phase).
- `engineSyncCam` pointing at a cam with no input pin.
- Cam sync tooth within a few deg of a crank sync point. The 6675 warning only fires when the cam
  tooth is just after the first crank sync; a tooth just before it or near the 360 deg sync is not
  flagged [fw: controllers/trigger/trigger_central.cpp:479]. Inspect the composite log instead.
- Gap overrides enabled with one window where the built-in pattern had two (loses noise guard).
- `alwaysInstantRpm` = yes (experimental) or `triggerEventsTimeoutMs` non-zero without reason.
- `silentTriggerError` left at "don't print" while chasing sync issues.
- GDI without `isPhaseSyncRequiredForIgnition` (firmware errors).
