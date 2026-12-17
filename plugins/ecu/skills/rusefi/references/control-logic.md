# rusEFI: control logic (what happens when)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Task rates
- 2. Key-on to key-off timeline
- 3. Sensors: valid, invalid, fallback
- 4. Errors, warnings and the check-engine light
- 5. Editing, burning, rebooting
- 6. Second tables, blends and tune switching
- 7. Speed and gear as inputs
- Common mistakes

Read this first to learn how the ECU runs: which code runs when, what each sensor falls back to, and
what a burn does. Cut and limit features are in [protection.md](protection.md). Fuel and
ignition maths are in [fuel.md](fuel.md) and [ignition.md](ignition.md). Trigger decoding is in
[trigger.md](trigger.md).

## 1. Task rates

| Loop | Rate | What runs there |
|---|---|---|
| Fast callback | 200 Hz (5 ms) [fw: controllers/core/main_loop.h:47] | fuel and ignition maths: dwell, CLT/IAT corrections, DFCO, rev-limit state, after-start enrichment, injection mass (times the Lua fuel multiplier, plus the Lua fuel adder), STFT/LTFT, injection offset, launch control, shift torque reduction, spark advance and its corrections, per-cylinder trims [fw: controllers/algo/engine2.cpp:70-156]. LimpManager re-evaluates every cut here. Most PIDs (idle, boost, alternator, HPFP) integrate with this period. |
| Slow callback | 20 Hz (50 ms) [fw: controllers/core/main_loop.h:51] | start/stop button, stall detection, O2 heater, slow sensors and the injector model update, VR thresholds, GPPWM, then `onSlowCallback()` of every module (main relay, fuel pump, ignition-key detection, gear detector, LTFT, fan, A/C) [fw: controllers/algo/engine.cpp:163-217] |
| Each trigger tooth | engine-synchronous | RPM, TDC mark, MAP-sampling windows, then fuel and spark scheduling [fw: controllers/engine_cycle/main_trigger_callback.cpp:232-280]. Nothing is scheduled while RPM is 0. |
| Fast ADC | 10 kHz [fw: hw_layer/adc/adc_inputs.h:60] | MAP and other "fast" analog inputs. MAP is averaged over an angle window each cylinder event (see below). |
| Lua `onTick` | default 5 ms plus the script's own run time, so a bit under 200 Hz [fw: controllers/lua/lua.cpp:299]. Lua `setTickRate()` accepts 1..2000 Hz [fw: controllers/lua/lua.cpp:44] | CAN RX callbacks run before each tick. |
| CAN TX thread | 200 Hz [fw: controllers/can/can.h:31] | verbose broadcast every `canSleepPeriodMs` (default 50 ms) [fw: controllers/algo/engine_configuration.cpp:339] |
| SD log | `sdCardLogFrequency`, default 50 Hz, clamped to 1..250 [fw: controllers/algo/engine_configuration.cpp:402] | Output channels are refreshed when TunerStudio polls and when an SD log block is written, not on their own timer [fw: console/binary/tunerstudio_commands.cpp:37]. |

### Per tick or per cycle?
- The **fuel mass, injection duration estimate and spark advance are computed at 200 Hz**, not per
  cycle. Each injection event recomputes wall wetting and the pulse from the latest per-cylinder mass
  when its start angle falls between this tooth and the next
  [fw: controllers/engine_cycle/main_trigger_callback.cpp:49-99].
- The injection start angle is `injectionOffset` minus 0, half or all of the pulse angle for
  `injectionTimingMode` Start / Center / End. It is measured after that cylinder's TDC
  [fw: controllers/engine_cycle/fuel_schedule.cpp:89-141].
- **Spark angle is latched one cycle ahead.** The next cycle's dwell and spark angles for a coil are
  prepared right after that coil fires [fw: controllers/engine_cycle/spark_logic.cpp:307]. A timing
  change reaches a cylinder about one engine cycle late. A spark cut does not stop a dwell that has
  already started [fw: controllers/engine_cycle/spark_logic.cpp:455].
- **MAP** is sampled once per cylinder event. The window starts at `map_samplingAngle` (curve over
  `map_samplingAngleBins`) and is `map_samplingWindow` degrees long (own bins `map_samplingWindowBins`), clamped to 10 deg and to one
  cylinder interval minus 10 deg [fw: controllers/modules/map_averaging/map_averaging.cpp:193-208].
  The value used is the minimum of the last `mapMinBufferLength` window averages, then smoothed with
  `mapExpAverageAlpha`. `mapMinBufferLength` defaults to 1, so there is no min filter by default
  [fw: controllers/modules/map_averaging/map_averaging.cpp:100-121].
  `isMapAveragingEnabled` turns this on. With `measureMapOnlyInOneCylinder` only cylinder 1 is used.
- **Fixed timing skips the corrections.** With `timingMode` = fixed, advance is `fixedTiming` with no
  IAT/CLT/idle corrections and no knock, soft-limiter, launch, flat-shift, nitrous or ALS timing
  changes [fw: controllers/algo/ignition/ignition_state.cpp:256-259],
  [fw: controllers/algo/engine2.cpp:120-125]. Lua timing add/multiplier and per-cylinder trims still
  apply. Spark cuts and skips still work.

## 2. Key-on to key-off timeline

```
t=0      Power on. Board init, then settings are loaded from flash (copy 1, else copy 2).
         CRC fail or no settings: full reset to defaults. Validation fail: critical error, engine control not started.
         Second tables and the Lua script load from their own flash pages.
key on   Ignition detected (key pin, else key-voltage input, else Vbatt) > 6.0 V, 0.2 s debounce.
         Main relay on. Fuel pump runs `startUpFuelPumpDuration` (default 4 s) for prime.
+0.6 s   Injector prime pulse after `primingDelay` (default 0.5 s) + 100 ms: all injectors at once,
         mass from `primeValues` vs `primeBins` (CLT). Not on every key-on (see below).
+5 s     Sensor-fault DTCs begin (checker waits 5 s after key-on and 5 s after a burn).
crank    Teeth arrive. RPM > 0, below `cranking_rpm` (default 550) = CRANKING.
         Until sync no fuel or spark. After crank sync: batch fuel, wasted spark if no cam sync yet.
         Cranking fuel = `crankingCycleBaseFuel` x `crankingFuelCoef`(CLT) x `crankingTpsCoef`.
         Cranking timing `crankingTimingAngle` (default 6 deg), dwell `ignitionDwellForCrankingMs` (6 ms).
         Pedal above 90 % with `isCylinderCleanupEnabled` while not running: no fuel (flood clear;
         the setting's help text says 95 %, the code uses 90) [fw: controllers/limp_manager.cpp:22], [fw: controllers/limp_manager.cpp:330-335].
cam sync Full sequential fuel and individual coils, if configured.
550 rpm  RUNNING. Running fuel and spark tables, after-start enrichment `postCrankingFactor` decays
         over `postCrankingDurationBins` (revolutions). Idle control takes over.
+5 s     Oil pressure after-start check (`minOilPressureAfterStart`), once.
key off  Ignition < 6 V for > 0.2 s: fuel and spark cut at once (cut code "ign off").
         Main relay held `mainRelayDisableTime` (default 1 s), then off.
```

Details and traps:
- **Settings load** tries two flash copies. CRC failure or missing settings resets everything to the
  default engine type. An incompatible version resets but keeps `engineType`
  [fw: controllers/flash_main.cpp:211-259]. If validation fails at boot, engine control is not
  started at all [fw: rusefi.cpp:294].
- **Ignition-on threshold is a fixed 6.0 V** with a 0.2 s debounce. It uses the key digital pin if
  set, else the key-voltage input, else battery voltage [fw: controllers/ignition_controller.cpp:12-48].
  If neither key input is set and the battery voltage reading is broken or mis-scaled, the ECU thinks
  the key is off and cuts fuel and spark.
- **Fuel pump** runs `startUpFuelPumpDuration` seconds after key-on, then only while the engine
  turned recently [fw: controllers/modules/fuel_pump/fuel_pump.cpp:125-136].
- **Prime pulse** is skipped if CLT has failed (zero duration), the engine is already turning,
  `isCylinderCleanupEnabled` is set with TPS1 above 90 %, injection is off or fuel is cut
  [fw: controllers/engine_cycle/prime_injection.cpp:12-19], [fw: controllers/engine_cycle/prime_injection.cpp:45-53],
  [fw: controllers/engine_cycle/prime_injection.cpp:108-112]. A key-on counter in backup RAM allows a prime only when it
  is 0. Each key-on adds 1, and above 10 it wraps to 0, so a few key cycles without cranking do not
  flood the engine. A turning engine resets it to 0 [fw: controllers/engine_cycle/prime_injection.cpp:63-89],
  [fw: controllers/engine_cycle/prime_injection.cpp:149-155]. Boards without backup RAM always read 0 and
  prime on every key-on [fw: controllers/engine_cycle/prime_injection.cpp:100-106]. Log: "Fuel: Prime: IsFuelPriming" (`m_isPriming`).
- **Running state** has hysteresis: once RUNNING, dropping below `cranking_rpm` keeps RUNNING
  [fw: controllers/engine_cycle/rpm_calculator.cpp:181-201]. Cranking fuel and timing apply only
  coming up from stop.
- **Sequential before cam sync.** With a cam input, sequential injection runs as batch until phase
  sync [fw: controllers/algo/engine.cpp:609-631]. Individual coils run wasted until phase sync
  [fw: controllers/math/engine_math.cpp:78-92]. **Without a cam input, "sequential" runs on a guessed
  phase**: half the starts inject on the wrong stroke. Symmetrical crank wheels (for example 36-2-2-2
  style "x times per cycle" modes) will not fire at all until cam sync; this shows as cut code
  "engine sync" [fw: controllers/limp_manager.cpp:44-60]. `isPhaseSyncRequiredForIgnition` forces
  this for any wheel.
- **Cranking timing** is `crankingAdvance` (curve) if `useSeparateAdvanceForCranking`; otherwise it
  blends from `crankingTimingAngle` at the lowest cranking RPM to the running table at `cranking_rpm`
  [fw: controllers/algo/ignition/ignition_state.cpp:239-246].
- **After-start enrichment counts cranking revolutions too.** The revolution counter is reset only at
  stop [fw: controllers/engine_cycle/rpm_calculator.cpp:259], so a long crank eats part of the
  `postCrankingDurationBins` window. Log: "revolutionCounterSinceStart".
- **Stall** is declared when no tooth arrives for 10x the average tooth time at 25 RPM, clamped to
  0.1..2.4 s, unless `triggerEventsTimeoutMs` overrides it [fw: controllers/trigger/trigger_central.h:162-178].
- **Stop request** (start/stop button, Lua, console, TunerStudio) cuts fuel and forces "not spinning"
  for `engineShutDownPeriod` seconds (default 3) [fw: controllers/shutdown_controller.h:49-55].
  Spark is not cut by this. Cut code "stop requested".
- **Start button**: starter is released when RUNNING or after `startCrankingDuration` s (default 3)
  [fw: controllers/start_stop.cpp:61-76]. The button debounce equals the same setting times 1000 ms
  [fw: controllers/start_stop.cpp:20], so a default setup ignores presses for 3 s.
- **No delayed power-off routine.** The main relay is held only `mainRelayDisableTime`
  [fw: controllers/actuators/main_relay.cpp:6-35]. There is no throttle park, stepper park or flash
  save at key-off; the shutdown code is disabled [fw: controllers/algo/engine.cpp:538-607]. LTFT does
  not ask for delayed shut-off [fw: controllers/long_term_fuel_trim.cpp:337].
- **Stepper idle valve** parks at boot if its saved position is invalid, the engine is not running and
  the pedal is above 90 %, or `stepperForceParkingEveryRestart` is set [fw: hw_layer/stepper.cpp:88-95].
- `starterRelayDisable` output is "RPM below `cranking_rpm`" [fw: controllers/algo/engine.cpp:174].

## 3. Sensors: valid, invalid, fallback

Every sensor read returns a value plus a valid flag. Many consumers read "value or zero", so a failed
sensor can look like a real 0 (0 degC, 0 %) [fw: controllers/sensors/core/sensor.h:87-96].

How a sensor becomes invalid:
- **Timeout**: thermistors and TPS/PPS 10 ms, MAP slow and baro 50 ms, fast MAP 200 ms, oil/fuel
  pressure 50 ms, Vbatt 100 ms, VSS 500 ms, flex 30 s [fw: init/sensor/init_thermistors.cpp:17],
  [fw: init/sensor/init_map.cpp:10-24].
- **Range**: thermistor below 0.05 V (short) or above 98 % of supply (open), or a result outside
  -50..250 degC [fw: controllers/sensors/converters/resistance_func.cpp:15-24]. MAP outside
  `mapErrorDetectionTooLow`/`mapErrorDetectionTooHigh` (defaults 5 / 410 kPa). TPS/PPS outside
  `tpsErrorDetectionTooLow`/`tpsErrorDetectionTooHigh` (defaults -10 / 110 %)
  [fw: controllers/algo/engine_configuration.cpp:562-631]. Oil and fuel pressure are limited to -5 kPa
  and their top calibration point [fw: init/sensor/init_fluid_pressure.cpp:52-55].
- **Redundancy**: TPS1/TPS2 and PPS1/PPS2 are averaged. If either channel is invalid, or they differ by
  more than `etbSplit` (default and maximum 5 %), the combined value is invalid. **There is no
  single-sensor limp**: one dead channel fails the pair [fw: controllers/sensors/redundant_sensor.cpp:17-41].
  Log: "tps1Split", "accPedalSplit".
- **Configuration errors that stop the engine** (fatal): thermistor temperatures not ascending
  (P0111); TPS closed/open less than 0.5 V apart, or both channels calibrated the same (P0121)
  [fw: init/sensor/init_tps.cpp:86-151].

### If X fails, then Y

| Sensor fails | What the ECU does | Tuner impact |
|---|---|---|
| MAP (speed density) | Uses `mapEstimateTable` (RPM x TPS1); no enable switch, default flat 60 kPa [fw: controllers/algo/airmass/speed_density_airmass.cpp:176-192], [fw: controllers/algo/defaults/default_fuel.cpp:405] | Fill the table from a good log, or a MAP fault runs the engine at 60 kPa fuelling. Log "fallbackMap". Boost cut holds its last state. |
| CLT | Warm-up mult 1.0; cranking coef as 20 degC; cranking base fuel, after-start, idle target and CLT rev limit as 0 degC; CLT timing correction 0; STFT off; fan forced on [fw: controllers/algo/fuel_math.cpp:51-62], [fw: controllers/algo/fuel_math.cpp:412-444] | Mixed assumptions. With `useCltBasedRpmLimit` a failed CLT applies the cold rev limit. Prime pulse skipped. |
| IAT | IAT fuel mult 1.0, IAT timing correction 0. Charge temperature uses 0 degC for air [fw: controllers/math/speed_density.cpp:66-85] | Speed-density air mass is too high (cold air assumed): rich. |
| TPS | Alpha-N: no air mass, engine stops [fw: controllers/algo/airmass/alphan_airmass.cpp:7-12]. AE sees 0 %. Idle closed loop needs a valid pedal/TPS intent [fw: controllers/actuators/idle_thread.cpp:482-487]. MAP fallback looks up TPS 0. ETB disables after 50 fault transitions. | Never run alpha-N on a single non-redundant TPS without a plan. |
| PPS | Pedal treated as 0 %: throttle goes to idle position [fw: controllers/actuators/electronic_throttle.cpp:291-297] | Car idles; ETB status "PPS error" or "PPS noise". |
| Lambda | STFT paused (trim kept). Lambda protection treats it as good. An off-scale lean CAN wideband reads invalid [fw: controllers/sensors/impl/AemXSeriesLambda.cpp:227-238] | A wideband that pegs lean disables lean protection exactly when it matters. |
| Oil pressure | All oil-pressure protections are skipped while invalid [fw: controllers/limp_manager.cpp:198-259]. No sensor DTC. | A broken wire silently removes oil protection. |
| Fuel pressure | Flow compensation 1.0; dead time at `fuelReferencePressure` [fw: controllers/algo/fuel/injector_model.cpp:94-134]. No protection. | Silent. Watch the channel yourself. |
| Battery voltage | Injector dead time at 12 V; dwell voltage correction at 0 V; ignition may read as off [fw: controllers/algo/fuel/injector_model.cpp:212] | Set a key input pin if the board has one. |
| Flex | Running stoich = primary fuel (E0); cranking and prime use 50 % ethanol [fw: controllers/algo/fuel/fuel_computer.cpp:55-58], [fw: controllers/engine_cycle/prime_injection.cpp:27] | |
| Baro | Uses 101.325 kPa [fw: controllers/algo/fuel_math.cpp:455-474] | |
| VSS | Read as 0 by most users; launch is blocked (invalid VSS fails the speed condition) | |

Sensor-fault DTCs exist only for TPS, PPS, MAP, CLT, IAT and flex, and only once ignition has been on
for 5 s [fw: controllers/sensors/sensor_checker.cpp:170-203]. There is a separate 1 s debounced
voltage CEL check for battery 6..18 V and MAP/IAT/TPS1 raw 0.2..4.8 V (defaults; settings `cel_battery_min_v`, `cel_battery_max_v`, `cel_map_min_v` and the like change them)
[fw: controllers/modules/check_engine_light/check_engine_light.cpp:89-112].

## 4. Errors, warnings and the check-engine light

| Class | Effect | Cleared by | Visible as |
|---|---|---|---|
| Warning (`warning`) | Engine keeps running. Code is active for `warningPeriod` s (default 10, minimum 3) after its last report [fw: controllers/gauges/malfunction_central.cpp:128-136] | time | "Warning: Active" (`isWarnNow`), "Warning: counter" (`warningCounter` = codes active now, not a lifetime count), "Warning: last" (`lastErrorCode`, sticky), "Warning code 1..8" |
| TS-report warning | As above plus a TunerStudio popup text [fw: controllers/core/error_handling.cpp:691-697] | time | also sets "Error: Active" |
| Config error | Message only; engine not stopped [fw: controllers/core/error_handling.h:96-128] | fixing the setting | "Error: Active" (`hasCriticalError`) |
| Firmware/critical error | Latched. Fuel, spark, ETB and trigger input off for good, fault rev limit 0, all outputs off, message saved to backup RAM and SD [fw: controllers/core/error_handling.cpp:807-871] | **reboot only** | "Error: Active", cut code "fatal error", P0606 for critical |

Codes are printed as P0xxx (OBD) or C6xxx+ (rusEFI custom, number >= 6000)
[fw: controllers/algo/obd_error_codes.h:2201]. After a fatal error a burn is stored but not applied;
reboot [fw: console/binary/tunerstudio.cpp:629-633]. A watchdog reset raises its own fatal error that
points to the SD report file. Common codes and their meaning: see [protection.md](protection.md).

## 5. Editing, burning, rebooting

- **Live edits**: TunerStudio writes each change into the ECU's RAM copy at once. Table and scalar
  changes take effect on the next 200 Hz tick with no re-init
  [fw: console/binary/tunerstudio.cpp:382-402]. They are lost at power-off unless burned.
- **Burn** (Ctrl+B): the ECU first runs a fix-up step, which silently replaces some
  zeros (for example `engineShutDownPeriod` 0 becomes 3, `mainRelayDisableTime` 0 becomes 1)
  [fw: controllers/algo/defaults/default_base_engine.cpp:132-160]. It then validates (ETB limits,
  knock frequency in Hz, injector flow > 0, cylinder count, ascending axes).
  **An invalid configuration is not saved or re-applied, and it raises a critical error**: fuel and
  spark stay off until a reboot, even after you correct the setting. The live RAM value stays
  changed [fw: controllers/engine_controller.cpp:565-626], [fw: util/math/efi_interpolation.h:63-75],
  [fw: console/binary/tunerstudio.cpp:620-645], [fw: controllers/limp_manager.cpp:374-381]. Never burn a half-edited
  axis or a zero injector flow on a running engine. A valid burn re-applies
  hardware: pins, sensors, trigger inputs, CAN pins, idle/boost/VVT hardware, fast-ADC map; the
  trigger decoder is rebuilt if trigger type, cam inputs, `vvtMode` or `globalTriggerAngleOffset`
  changed [fw: controllers/algo/engine_configuration.cpp:117-167].
- **Reboot**: nothing in the code demands one, except chip-select pins on external GPIO chips
  [fw: hw_layer/hardware.cpp:211-222] and recovery from a fatal error. Rebooting after pin, trigger,
  CAN or SD changes is still the safe habit [assumed: confirm by checking the change in a log].
- **Flash write waits for the engine to stop** on MCUs that freeze while writing internal flash (all
  F4, most F7, AT32, Kinetis) [fw: controllers/storage.cpp:37-77]. A burn while running is active in
  RAM at once but reaches flash only after the engine stops. If power is lost first, the burn is lost.
- Second tables (page 4) and the Lua script are burned separately but queue the same flash write
  [fw: console/binary/tunerstudio.cpp:671-691].
- Lua `setFuelAdd()`, `setTimingAdd()` and similar hold until changed. A script reload clears fuel and
  timing adds, fuel/spark cuts and the rolling-launch trigger, but not spark-skip ratios or the launch
  trigger [fw: controllers/algo/engine.cpp:355-380] (see [lua.md](lua.md)).

### What survives power loss
| Item | Where | Notes |
|---|---|---|
| Settings, tables, Lua script | internal flash (two copies) | only after a completed write |
| LTFT trims | flash, every 1000 learning hits [fw: controllers/long_term_fuel_trim.cpp:192-201] | not at key-off; recent learning can be lost |
| Stepper position, prime key counter, odometer, last fatal error | backup RAM [fw: hw_layer/backup_ram.h:14-45] | lost when the backup supply is lost |
| Past DTCs, fault report | SD card (`past-codes.csv`, report file) | needs a card |
| STFT, knock retard, learned idle | RAM | reset every key cycle |

## 6. Second tables, blends and tune switching

- **Second VE / second ignition table** (page 4). Hard switch: `secondVeTableInput` or
  `secondIgnitionTableInput` pin active replaces the main table
  [fw: controllers/algo/airmass/airmass.cpp:37-46]. Or blend: `secondVeBlendParameter` through
  `secondVeBlendBins`/`secondVeBlendValues` (%) interpolates between main and second.
- **Generic blend tables**: `veBlends1_table`.., `ignBlends1_table`.., `boostOpenLoopBlends1_table`..,
  `boostClosedLoopBlends1_table`.., `targetAfrBlends1_table`... Each has a blend parameter
  (`veBlends1_blendParameter` etc.; any GPPWM channel: Lua gauge, aux input, flex, gear,
  VSS...), a bias curve and an 8x8 table [fw: integration/rusefi_config.txt:2361-2384]. VE blend is
  **multiplicative** (+5 means x1.05); ignition and open-loop boost blends are **additive**
  [fw: controllers/algo/airmass/airmass.cpp:92-110]. An invalid Y-axis override channel reads as 0.
  Logs: "veBlendBias 1".., "ignBlendBias 1"..
- There is no "tune 1 / tune 2" selector. Multiple tunes are built from the above, or by Lua writing
  settings.

## 7. Speed and gear as inputs

- **VSS pin**: kph = Hz x 3600 / (`driveWheelRevPerKm` x `vssGearRatio` x `vssToothCount`); defaults
  1000, 3.73, 21; 500 ms timeout [fw: init/sensor/init_vehicle_speed_sensor.cpp]. **CAN VSS**:
  `enableCanVss` with `canVssNbcType`, scaled by `canVssScaling` [fw: controllers/can/can_vss.cpp:155-200].
  Log "Vehicle Speed".
- **Gear** = RPM / (VSS x `driveWheelRevPerKm` / 60 x `finalGearRatio`), matched against
  `gearRatio` for `totalGearsCount` gears. Neutral when VSS < 3 kph, the clutch is in, or the ratio is
  far outside the table. No hysteresis [fw: controllers/modules/gear_detector/gear_detector.cpp:73-176].
  **`finalGearRatio` defaults to 1**, so detection is wrong until set
  [fw: controllers/algo/engine_configuration.cpp:624]. Log "Detected Gear".
- Users of speed and gear: launch speed gate, idle (`maxIdleVss`), DFCO gear gate, traction-control
  tables, open-loop boost gear adder, shift torque reduction tables, nitrous minimum speed, rolling
  launch.

## Common mistakes
- Assuming a burn while running is saved. On most boards it is saved when the engine stops.
- Leaving `mapEstimateTable` at 60 kPa: a MAP fault then runs very lean on boost.
- Single-channel TPS with alpha-N, or treating a redundant pair as fault tolerant.
- No cam input with sequential injection: random-phase starts.
- Fixed timing left on after setting base timing: all timing protections and corrections are off.
- Battery voltage as the only key signal with a wrong `vbattDividerCoeff`: the ECU thinks the key is off and cuts fuel and spark.
