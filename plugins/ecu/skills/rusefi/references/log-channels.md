# rusEFI: log channels

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Where names come from, and why they differ between logs
- 2. Is the log trustworthy?
- 3. Channels by question
  - 3.1 Is the engine synced and running?
  - 3.2 Fuel: what was wanted, what was delivered, what was measured
  - 3.3 Ignition and knock
  - 3.4 Idle, throttle, boost, VVT
- 4. Codes inside channels
  - 4.1 "Fuel: Cut Code" / "Ign: Cut Code"
  - 4.2 "Engine" status bits
  - 4.3 "STFT: stftCorrectionState" and STFT learning state
  - 4.4 "Idle: idleState"
  - 4.5 "ETB1: etbErrorCode"
  - 4.6 SD and wideband
  - 4.7 Warnings: "Warning: last", "Warning code 1".."Warning code 8", "Warning: counter"
- 5. Common mistakes

The channels that answer tuning questions, how to read them, and the number codes inside them.
Not a full list: run `scripts/rusefi_log.py channels LOG` for that. How to record a log is in
[logging.md](logging.md); what to do with a symptom is in [log-diagnosis.md](log-diagnosis.md).

Notation: "Label" is the column name in the log file. `name` is the output channel in the `.ini`
`[OutputChannels]` (also the TunerStudio gauge source). Labels below are from the pinned commit
[ini: Datalog]; older names follow in brackets.

## 1. Where names come from, and why they differ between logs

- SD-card `.mlg` fields and the TunerStudio `[Datalog]` list come from the same generator and use
  the same label for a channel [repo: java_tools/configuration_definition_base/src/main/java/com/rusefi/output/SdCardFieldsContent.java:92].
  The label is the first line of the field comment in the `.txt` struct file, else the C name,
  with a struct prefix such as "Fuel: " and a 34-character limit [repo: java_tools/configuration_definition_base/src/main/java/com/rusefi/output/DataLogConsumer.java:101].
- The field sets differ. On the uaefi build the SD log has about 1030 fields, the `[Datalog]`
  1084. Missing on SD: the `WBO1:`/`WBO2:` wideband block, VVT PID terms, most TCU fields
  [fw: console/binary/generated/log_fields_generated.h:8]. Each board and feature flag changes the
  list, so read names from the file header, never by column number.
- PID blocks: TunerStudio uses `idleStatus_pTerm`, the SD file `idleStatus.pTerm` (same for
  `etbStatus`, `boostStatus`, `wastegateDcStatus`, `lua_*` flags) [fw: console/binary/generated/log_fields_generated.h:200].
- TunerStudio rewrites some characters in `.msl` headers: "Fuel pressure (low)" is written as
  "Fuel pressure _low" [repo: java_console/ui/src/test/resources/logview/test-log-1.msl].
  `rusefi_log.py` matches names on letters and digits only as a fallback.
- An invalid sensor is logged as 0, not as a fault value. Only the "Error: CLT" style bits show
  the fault [fw: console/status_loop.cpp:366]. Enum channels hold the number only; decode with section 4.
- Board `.ini` files can rename channels. A 2026-09 Harley build logs "Front Lambda"/"Rear Lambda"
  instead of "Lambda"/"Lambda 2" [repo: java_console/ui/src/test/resources/logview/test-log-1.msl].

Labels that changed between versions, seen in real logs and in the pinned `.ini`:

| Meaning | Pinned commit (Dec 2026) | lts 2026-09 TS log | 2025-05 TS log | 2024-07 SD/TS log |
|---|---|---|---|---|
| Final ignition timing | "Ignition: Timing: ignition" | "Timing: ignition" | "Timing: ignition" | "Timing: ignition", "Ignition: Timing" |
| STFT bank 1 | "STFT: Bank 1" | "STFT: Bank 1" | "Fuel: Trim bank 1" | "Fuel: Trim bank 1" |
| VE in use | "Fuel: VE" | "currentVe" | "currentVe" | "Fuel: VE" |
| TPS AE added fuel | "Fuel: TPS AE (ms or fraction)" | "Fuel: TPS acceleration add fuel m" | "Fuel: TPS AE add fuel ms" | same as 2025 |
| TPS AE active flag | "Fuel: TPS AE: Active" | "Fuel: TPS AE Active" | same | same |
| Wall wetting | "Fuel Wall: correction" | "Fuel: wall correction" | same | same |
| ETB 1 final target | "ETB1: final target" | "etb1ETB: final target" | "etb1Adjusted target" | "ETB Target" |
| ETB 1 status code | "ETB1: etbErrorCode" | "etb1etbErrorCode" | same | absent |
| Crank sync flag | "Sync: We have sync" | "sync: We have sync" | absent | absent |

Sources: the logs [repo: java_console/ui/src/test/resources/logview/test-log-1.msl]
[repo: java_console/ui/src/test/resources/logview/test-log-binary-1.mlg], a 2024-07 Passat log in the
wiki repository (`OEM-Docs/VAG/2006-Passat-B6/2024.07`), and [ini: Datalog]. The wiki still names wall wetting "Fuel: wall correction" [wiki: X-tau-Wall-Wetting].

## 2. Is the log trustworthy?

| Label | `name` | Unit | Read it as |
|---|---|---|---|
| "Time" | (none) | s | Seconds since ECU boot in SD logs, ms resolution. A step back = reboot or a new file. Use it, not the 16-bit record stamp, which wraps every 0.655 s [fw: console/binary_mlg_log/binary_mlg_logging.cpp:139] |
| "Uptime" | `seconds` | s | Falls to a small value after a reboot (power dip, watchdog, fatal error) |
| "Tune CRC16" | `tuneCrc16` | | Changes when the tune changes. Several values in one log = several tunes |
| "transitionEventCode" | `transitionEventCode` | | 1 tune burn, 2 trigger error, 3 engine phase re-sync, 4 config version change, 5 ETB PID reset, 6 cruise control [fw: controllers/algo/transition_events.h:7] |
| "needBurn" | `needBurn` | bit | Tune changed in RAM but not burned. The running tune may differ from any saved file |
| "SD: Logging state" | `sdLoggingState` | enum | See section 4.6 |
| "sd_error" | `sd_error` | | Last FatFS result of a file open (0 = OK) [fw: hw_layer/mmc_card.cpp:470] |
| "firmware" | `firmwareVersion` | | Build date number. Compare with the tune signature |

SD logs written by the ECU carry no tune: the info offset in the header is written as 0
[fw: console/binary_mlg_log/binary_mlg_logging.cpp:85]. Logs recorded by TunerStudio or the rusEFI
console (v2 `.mlg`) can embed the tune; `rusefi_log.py extract-tune` writes it out. The changelog
line "logs have embedded tune" applies to those PC logs [changelog: Unreleased].

## 3. Channels by question

### 3.1 Is the engine synced and running?

| Label | `name` | Read it as |
|---|---|---|
| "RPM" | `RPMValue` | Averaged per revolution |
| "sync: instant RPM" | `instantRpm` | Tooth-to-tooth speed. Jagged at steady RPM = misfire or signal noise |
| "Sync: We have sync" | `m_hasSynchronizedCrank` | Crank pattern found. Drop while turning = sync loss |
| "Sync: We Know Engine Phase" | `m_hasSynchronizedPhase` | Cam phase known. Needed for sequential and for cut code 12 |
| "Trigger Error Counter" | `totalTriggerErrorCounter` | Total since boot. +1 = tooth count wrong between sync gaps; +100 = gap ratio above 3000 while synced, a noise sign [fw: controllers/trigger/trigger_decoder.cpp:118] [fw: controllers/trigger/trigger_decoder.cpp:606] |
| "orderingErrorCounter" | `orderingErrorCounter` | Same edge direction twice in a row: noise, wrong edge or polarity [fw: controllers/trigger/trigger_decoder.cpp:553] |
| "Sync: Phase Re-Sync Counter" | `phaseResyncCounter` | 8-bit, wraps at 256. Rising while running = cam keeps moving the phase [fw: controllers/trigger/trigger_decoder.cpp:277] |
| "Error: Trigger" | `isTriggerError` | Decode error in the last 0.3 s, or more than 4 in the recent window [fw: console/status_loop.cpp:228] |
| "Hardware events since boot 1" (to 4) | `hwEventCounters1` | Raw edges: primary fall, primary rise, secondary fall, secondary rise. 16-bit [fw: controllers/core/state_sequence.h:19] |
| "Engine" | `engine` | Status bits, section 4.2. Bit 1 is the real cranking flag. "Idle: cranking" is only the idle controller's view [fw: console/status_loop.cpp:331] |

The ECU is cranking from the first teeth until RPM reaches `cranking_rpm`. A later dip below it
does not go back to cranking until the engine stops [fw: controllers/engine_cycle/rpm_calculator.cpp:186].

### 3.2 Fuel: what was wanted, what was delivered, what was measured

Fuel is mass based. Air mass comes from VE, MAP (or TPS/MAF) and charge temperature; fuel mass =
air mass / (target lambda x stoich) [fw: controllers/algo/fuel/fuel_computer.cpp:22]. Then running
corrections multiply it [fw: controllers/algo/fuel_math.cpp:128], then per-bank trims
(STFT x LTFT), per-cylinder trim and knock fuel trim [fw: controllers/algo/engine2.cpp:141].
Only then does the injector model turn mass into time.

| Label | `name` | Unit | Read it as |
|---|---|---|---|
| "Fuel: VE" | `currentVe` | % | VE actually used, after idle-VE blend, second VE table and VE blends [fw: controllers/algo/airmass/airmass.cpp:113] |
| "Fuel: Load" | `fuelingLoad` | kPa or % | Load used for fuel. Speed density: MAP, or MAP / (baro/101.325) when `useCompensatedMap` is on [fw: controllers/algo/airmass/speed_density_airmass.cpp:35] |
| "Fuel: target lambda" / "Fuel: target AFR" | `targetLambda` / `targetAFR` | | Target after AFR blends and WOT enrichment [fw: controllers/algo/fuel/fuel_computer.cpp:36] |
| "Lambda" / "Lambda 2" | `lambdaValue` / `lambdaValue2` | | Measured. 0 when the sensor is invalid or not ready |
| "Air/Fuel Ratio" | `AFRValue` | AFR | Lambda x the current stoich ratio, not x 14.7 [fw: console/status_loop.cpp:428] |
| "Fuel: Stoich ratio" | `stoichiometricRatio` | | Blends `stoichRatioPrimary` to `stoichRatioSecondary` by ethanol % [fw: controllers/algo/fuel/fuel_computer.cpp:69] |
| "Fuel: base cycle mass" | `running_baseFuel` | mg | Before corrections. There is no base pulse width in ms |
| "Fuel: Total correction" | `totalFuelCorrection` | ratio | Baro x IAT x CLT x post-crank x launch/ALS/nitrous x limiter |
| "Fuel: CLT correction" | `running_coolantTemperatureCoefficient` | ratio | Warm-up multiplier from `cltFuelCorr` |
| "Fuel: Post cranking mult" | `running_postCrankingFuelCorrection` | ratio | After-start enrichment, never below 1 [fw: controllers/algo/fuel_math.cpp:449] |
| "Fuel: Last inj pulse width" | `actualLastInjection` | ms | Final pulse including dead time |
| "Fuel: injector lag" | `m_deadtime` | ms | Dead time used now (battery voltage, fuel pressure) |
| "Fuel: injector duty cycle" | `injectorDutyCycle` | % | Pulse x injections per cycle / cycle time [fw: controllers/algo/fuel_math.cpp:304] |
| "Fuel pressure (low)" | `lowFuelPressure` | kPa | Only if a sensor is configured |

Closed loop:

| Label | `name` | Read it as |
|---|---|---|
| "STFT: Bank 1" / "STFT: Bank 2" | `stftCorrection1` | Percent; raw 1.05 shows as +5. Limit per region by `stft_cellCfgs1_maxAdd` / `stft_cellCfgs1_maxRemove`, hard cap 25 % [fw: controllers/math/closed_loop_fuel_cell.cpp:51] |
| "STFT: input Lambda error 1" | `stftInputError1` | Measured minus target lambda at the same moment, no transport delay, shown x100; 0 when the sensor is invalid [fw: controllers/math/closed_loop_fuel_cell.cpp:40] |
| "STFT: stftCorrectionState" | `stftCorrectionState` | Why STFT is off, section 4.3 |
| "STFT: used bin" | `stftCorrectionBinIdx` | Region: 0 idle, 1 overrun, 2 power, 3 cruise |
| "LTFT: Bank 1" / "LTFT: Total Bank 1" | `ltftCorrection1` / `ltftAccummulatedCorrection1` | Learned trim, percent. LTFT tables are separate from VE |
| "Knock: Fuel trim when knock" | `m_knockFuelTrimMultiplier` | Extra fuel while knock is pulled (`knockFuelTrim`), as a fraction: 0 = none, 0.1 = +10 %. Fuel is multiplied by 1 + this value, despite the name [fw: controllers/engine_cycle/knock_controller.cpp:131] |

Transient fuel:

| Label | `name` | Read it as |
|---|---|---|
| "Fuel: TPS AE (ms or fraction)" | `tpsAccelFuel` | Added fuel: ms in adder mode, fraction in percent mode, per `accelEnrichmentMode` |
| "Fuel: TPS AE: Active" | `isAboveAccelThreshold` | Means only "TPS change above `tpsAccelEnrichmentThreshold`". With a tiny threshold it is 1 most of the time; judge AE by the added-fuel channel [fw: controllers/algo/accel_enrichment.cpp:254] |
| "Fuel Wall: correction" / "Fuel Wall: amount" | `wallFuelCorrection` / `wallFuel` | mg, injection event 0 only. No tau or beta channel [fw: controllers/algo/wall_fuel_state.txt:5] |
| "dfcoActive" | `dfcoActive` | Overrun fuel cut. Never shown as a cut code |

### 3.3 Ignition and knock

| Label | `name` | Read it as |
|---|---|---|
| "Ignition: Timing: base ignition" | `baseIgnitionAdvance` | Table value plus CLT/IAT/idle corrections |
| "Ignition: Timing: ignition" | `correctedIgnitionAdvance` | After knock retard and soft-limiter retard [fw: controllers/algo/engine2.cpp:120] |
| "Ign: Timing Cyl 1" | `ignitionAdvanceCyl1` | After per-cylinder trim |
| "Ignition: CLT correction" / "Ignition: IAT correction" | `cltTimingCorrection` / `timingIatCorrection` | Degrees added |
| "Idle: Timing adjustment" | `timingPidCorrection` | Idle timing PID output |
| "Ignition: coil charge time" | `sparkDwell` | Dwell in ms after battery correction |
| "Ignition: Dwell deviation" | `dwellActualRatio` | Measured vs wanted dwell (where supported) |
| "Knock: Retard" | `m_knockRetard` | Degrees pulled now, decays at `knockRetardReapplyRate` |
| "Knock: Cyl 1" | `m_knockCyl1` | Level per cylinder, dBv; compare to "Knock: Threshold" |
| "Knock: Count" | `m_knockCount` | Total events. Rising at idle with no retard = threshold or noise floor not set |

### 3.4 Idle, throttle, boost, VVT

| Label | `name` | Read it as |
|---|---|---|
| "Idle: Target RPM" | `idleTarget` | Target including CLT curve `cltIdleRpm`, A/C and fan bumps |
| "Idle: Position" | `currentIdlePosition` | Final valve or ETB idle %, open loop plus PID |
| "Idle: Closed loop active" | `isIdleClosedLoop` | RPM PID running (needs RPM within `idlePidRpmUpperLimit` of target) |
| "Idle: idling" | `isIdling` | Idle logic thinks it is idling (TPS below `idlePidDeactivationTpsThreshold`) |
| "Idle: idleState" | `idleState` | Section 4.4 |
| "ETB1: final target" | `etb1m_adjustedTarget` | Throttle target after idle, trims, Lua |
| "TPS" | `TPSValue` | Actual throttle; with an ETB this is the position to compare |
| "ETB: Duty" | `etb1DutyCycle` | Motor duty, signed. Pegged at the limit = mechanical or wiring trouble |
| "ETB1: etbErrorCode" | `etb1etbErrorCode` | Section 4.5 |
| "Boost: Target" / "Boost: Output" | `boostControlTarget` / `boostOutput` | kPa target and solenoid duty |
| "Boost: Open loop" / "Boost: Closed loop" | `openLoopPart` / `boostControllerClosedLoopPart` | Split of the duty. Large closed-loop part = open-loop table off |
| "VVT: bank 1 intake" | `vvtPositionB1I` | Measured cam position; also exhaust and bank 2 |
| "vvtTargets 1".."4" | `vvtTargets1` | Targets: B1 intake, B1 exhaust, B2 intake, B2 exhaust [fw: controllers/can/can_verbose.cpp:239] |

## 4. Codes inside channels

### 4.1 "Fuel: Cut Code" / "Ign: Cut Code" (`fuelCutReason` / `sparkCutReason`)

Only one reason is logged: the first check that blocks wins [fw: controllers/limp_manager.cpp:100].
0 means allowed now. Ignore `fuelCutReasonBlinker`: it flashes to 0 every 0.3 s for the gauge
[fw: console/status_loop.cpp:667]. Enum at [fw: controllers/limp_manager.h:13].

| Code | Meaning | Comes from |
|---|---|---|
| 0 | none | |
| 1 | fatal error | latched after a critical firmware error |
| 2 | setting disabled | `isInjectionEnabled` or `isIgnitionEnabled` off. The wiki says "config not valid" [wiki: Error-Codes]; the code checks only these two |
| 3 | RPM hard limit | `rpmHardLimit` (or `cltRevLimitRpm` with `useCltBasedRpmLimit`), per `cutFuelOnHardLimit` / `cutSparkOnHardLimit` |
| 4 | ETB jam RPM limit | ETB jam latches a 1500 rpm limit |
| 5 | boost cut | `boostCutPressure`, fuel only |
| 6 | oil pressure | `minOilPressureAfterStart`, or `enableOilPressureProtect` curve |
| 7 | stop requested | start/stop button, Lua, console |
| 8 | ETB problem | only the ETB-allow latch uses it (jam); the fuel and spark cut channels never show 8. A jam shows as 4 [fw: controllers/limp_manager.cpp:369] |
| 9 | launch control | `launchControlEnabled` |
| 10 | injector duty | `maxInjectorDutyInstant` or `maxInjectorDutySustained`; re-arms below 20 % [fw: controllers/limp_manager.cpp:287] |
| 11 | flood clear | `isCylinderCleanupEnabled`, not running, pedal above 90 % |
| 12 | no engine phase | cam sync missing and required (`isPhaseSyncRequiredForIgnition` or symmetric crank) |
| 13 | kick start | `kickStartCranking`, spark |
| 14 | ignition off | ECU sees no ignition voltage |
| 15 | Lua | Lua requested a cut |
| 16 | ACR | declared; no producer found |
| 17 | lambda protection | `lambdaProtectionEnable`, also warning 171 |
| 18 | GDI comms | external GDI module silent over 1 s |
| 19 | brake | declared; no producer found |
| 20 | fatal-error RPM limit | after code 1 |
| 21 | GDI limits | injection longer than `mc33_t_hold_tot` |
| 22 | GDI pump limit | declared; no producer found |
| 23 | immobilizer | board hook. The wiki table stops at 22 [wiki: Error-Codes] |

Soft-limiter fuel and timing changes before the cut show no code: look for an RPM plateau and
pulled timing.

### 4.2 "Engine" status bits (`engine`)

bit 0 running, bit 1 cranking, bit 2 post-crank enrichment active, bit 3 warm-up (CLT) enrichment
active, bit 4 accelerating (AE adder, MAP prediction or Lua AE), bit 5 decelerating or DFCO
[fw: console/status_loop.cpp:331]. `bit(Engine, 1)` in a `rusefi_log.py --where` filter.

### 4.3 "STFT: stftCorrectionState" and STFT learning state

One list of codes, two channels. `stftCorrectionState` only reaches 0 to 5: 0 enabled, 1 off in settings
(`fuelClosedLoopCorrectionEnabled`), 2 VE tuning in progress, 3 not running, 4 start-up delay
(`stft_startupDelay`), 5 CLT below `stft_minClt` or CLT invalid [fw: controllers/math/closed_loop_fuel.cpp:69].
The per-bank learning channels "STFT: stftLearningState 1"/"2" (`stftLearningState1`) use 0 and 6 to 10:
6 AFR out of range (also 0 lambda), 7 after DFCO (`noFuelTrimAfterDfcoTime`), 8 after AE
(`noFuelTrimAfterAccelTime`), 9 within 2 s of any cut, 10 launch; they pause learning without resetting the
trim [fw: controllers/math/closed_loop_fuel.cpp:102] [ini: stftStateList].

### 4.4 "Idle: idleState" (`idleState`)

0 init, 1 TPS above idle threshold, 2 RPM dead zone, 4 PID running, 16 PID upper, 64 blip
[fw: controllers/algo/rusefi_enums.h:616].

### 4.5 "ETB1: etbErrorCode" (`etb1etbErrorCode`)

0 none, 1 engine stopped, 2 TPS error, 3 pedal error, 4 intermittent TPS, 5 autotune, 6 Lua,
7 autocalibrate, 8 not configured, 9 redundancy, 10 intermittent pedal, 11 jam detected
[fw: controllers/limp_manager.h:43]. A jam also gives cut code 4 and warning 638.

### 4.6 SD and wideband

"SD: Logging state": 0 disabled, 1 suppressed from console, 2 failed, 3 unconditional, 4 active,
5 stop delay, 6 waiting for RPM, 7 waiting for condition, 8 button off
[fw: controllers/algo/engine_types.h:428]. "WBO1: State code" (TunerStudio only): 0 preheat,
1 warm-up, 2 closed loop, 3 failed to heat, 4 overheat, 5 underheat, 6 not heating, 7 CAN silent
[ini: wboStateList].

### 4.7 Warnings: "Warning: last", "Warning code 1".."Warning code 8", "Warning: counter"

"Warning: counter" is the number of warnings active now, not a running total. A code stays active
for `warningPeriod` seconds (minimum 3) [fw: controllers/gauges/malfunction_central.cpp:130].
"Warning code 1".."8" hold active codes; positions shift as codes expire. "Warning: last" keeps
the last code raised. Codes are `ObdCode` numbers [fw: controllers/algo/obd_error_codes.h]:

| Code | Meaning | Code | Meaning |
|---|---|---|---|
| 105-108 | MAP circuit / timeout / low / high | 2125-2133 | pedal sensor faults |
| 110-113 | IAT faults | 2135-2137 | TPS1, TPS2, pedal redundancy disagree |
| 115-118 | CLT faults | 2900, 2901 | wideband 1 / 2 fault |
| 120-123 | TPS1 faults | 6006 | not firing until cam sync |
| 171 | too lean, lambda protection | 6037 | impossibly short injection |
| 234 | overboost, boost cut | 9002 / 9003 | too many / not enough crank teeth |
| 300 | random misfire (misfire module) | 9004 / 9005 | too many / not enough cam teeth |
| 201-212 | injector circuit 1-12 | 9006 | doubled trigger edge |
| 351-362 | ignition circuit 1-12 | 9009 | skipped spark: scheduler, not misfire |
| 562 | low system voltage, cranking on low battery | 9013 | injection too long / duty cut |
| 606 | processor fault, watchdog | 9351-9362 | coil overcharge cylinder 1-12 |
| 638 | ETB range/performance, jam | | |

2133 is shared by "pedal secondary high" and "wideband firmware mismatch"; check both
[fw: controllers/algo/obd_error_codes.h:1079].

## 5. Common mistakes

- Reading "Fuel: TPS AE: Active" as "AE fuel added". It is a threshold flag.
- Reading "Warning: counter" as a total. It is the number of active codes.
- Treating 0 °C, 0 kPa or 0 % as a real reading during a fault. Check the "Error:" bits.
- Using "Idle: cranking" as the cranking flag. Use "Engine" bit 1 or RPM vs `cranking_rpm`.
- Comparing "Lambda" with "Fuel: target lambda" row by row. The sensor lags by the exhaust
  transport time plus sensor response, so shift lambda later by about 0.05 to 0.3 s depending on
  flow [assumed: confirm from a tip-in in the same log].
- Expecting the SD log to contain the tune, or the `.msq` on disk to match the log. Compare
  "Tune CRC16" and "needBurn".
