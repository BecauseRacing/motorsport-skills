# rusEFI: protection, cuts and limits

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Two kinds of cut
- 2. Cut codes: "Fuel: Cut Code" (`fuelCutReason`) and "Ign: Cut Code" (`sparkCutReason`)
- 3. Each protection
  - Hard rev limit
  - Boost cut
  - Oil pressure
  - Injector duty
  - Lambda protection
  - Launch control
  - Rolling launch
  - Shift torque reduction / flat shift
  - Anti-lag
  - Traction control
  - Nitrous
  - Rotational idle
  - Electronic throttle limits
  - Lua cuts and limits
  - Other
- 4. Protection set before the first hard pull
- 5. Warning and error codes tuners meet

Every reason the ECU cuts or limits fuel, spark, boost or throttle, how it shows in logs and on CAN,
and a protection set to enable before the first hard pull. Timing and loop rates are in
[control-logic.md](control-logic.md).

## 1. Two kinds of cut

1. **Whole-engine cuts (LimpManager).** Re-evaluated every 5 ms. Each cut lasts exactly as long as
   its condition (plus its own hysteresis) [fw: controllers/limp_manager.cpp:93-100]. When fuel is cut,
   no injection is scheduled on any cylinder [fw: controllers/engine_cycle/main_trigger_callback.cpp:203-209].
   When spark is cut, no new dwell starts; a dwell already started still fires
   [fw: controllers/engine_cycle/spark_logic.cpp:597-601]. The reason is logged as a number.
   Only a fatal error and an ETB jam latch until reboot.
2. **Spark-skip limiters (per event).** Random skipping of individual sparks, used by launch pre-window,
   rolling launch, flat shift, traction control and Lua. These **do not show in the cut code**
   [fw: controllers/engine_cycle/spark_logic.cpp:672-679]. The "hard" skipper skips with probability =
   ratio; the "soft" skipper never skips two in a row, so it tops out near 50 %
   [fw: controllers/algo/launch_control.cpp:235-241]. Rotational idle is the only deterministic pattern
   and the only one that can skip fuel.

There is **no** cut for low or high battery voltage, overheating, low fuel pressure, or trigger errors.

## 2. Cut codes: "Fuel: Cut Code" (`fuelCutReason`) and "Ign: Cut Code" (`sparkCutReason`)

Numbers from the `ClearReason` list [fw: controllers/limp_manager.h:13-37]; TunerStudio shows them via
`fuelIgnCutCodeList`. The value is written only when the fuel or spark code runs on a trigger tooth, so
with the engine stopped it can be stale [fw: controllers/engine_cycle/main_trigger_callback.cpp:206].

| # | TS text | Cuts | Condition |
|---|---|---|---|
| 0 | None | - | |
| 1 | fatal error | fuel+spark+ETB+trigger | firmware/critical error, latched |
| 2 | setting disabled | fuel or spark | `isInjectionEnabled` or `isIgnitionEnabled` off. Not "tune invalid" |
| 3 | RPM limit | per `cutFuelOnHardLimit` / `cutSparkOnHardLimit` | hard rev limit |
| 4 | ETB RPM limit | fuel | above 1500 RPM after an ETB jam, latched |
| 5 | boost cut | fuel | MAP above `boostCutPressure` |
| 6 | oil pressure | fuel | any of the three oil checks |
| 7 | stop requested | fuel | stop button / Lua / TS stop, for `engineShutDownPeriod` |
| 8 | ETB problem | ETB only | ETB permission removed by a jam (not a fuel cut; the 1500 RPM fuel limit is code 4) |
| 9 | launch control | fuel and/or spark | RPM above `launchRpm` while launch is active |
| 10 | max injector duty | fuel | duty limiter |
| 11 | flood clear | fuel | not running, pedal > 90 %, `isCylinderCleanupEnabled` |
| 12 | engine sync | fuel+spark | no phase sync where it is required |
| 13 | kickstart | spark | `kickStartCranking` below 800 RPM (spark is routed off the trigger edge instead) |
| 14 | ign off | fuel+spark | ignition input below 6 V |
| 15 | Lua | fuel or spark | `setFuelDisabled()` / `setIgnDisabled()` |
| 16 | ACR | | Harley compression release |
| 17 | Lambda Prot | fuel | lambda protection |
| 18 | GDI Comms | fuel | external GDI module silent > 1 s |
| 19 | Brake | | defined; nothing in this tree sets it |
| 20 | Fatal | fuel | fault rev limit 0 after fatal error |
| 21 | GDI limits | fuel | PT2001 hold time exceeded (`mc33_t_hold_tot`) |
| 22 | Pump limit | | defined; nothing in this tree sets it |
| 23 | Immobilizer | fuel+spark | board immobilizer hook |

ETB status, "ETB1: etbErrorCode" (`etb1etbErrorCode`, list `etbCutCodeList`), values
[fw: controllers/limp_manager.h:43-57]. 0 None, 1 engine stopped, 2 TPS error, 3 PPS error,
4 TPS noise, 5 Autotune, 6 Lua, 7 TPS Calib, 8 not configured (TS shows "N/A"), 9 Redundancy, 10 PPS noise, 11 Jam.
Any non-zero status powers the motor off; the throttle springs to its rest position.

**CAN.** The rusEFI verbose broadcast (`enableVerboseCanTx`, base `verboseCanBaseAddress`, default
0x200) frame base+0 carries warning count (bytes 0-1) and last error code (2-3). Byte 4 bit 0 is
"revLimit", which is really **any fuel or spark cut**; bit 5 is lambda protection active. Byte 5 is the
detected gear [fw: controllers/can/can_verbose.cpp:28-70]. The cut reason number is not broadcast;
send it with Lua if a dash needs it (see [can.md](can.md)).

## 3. Each protection

### Hard rev limit (Setup > Limits and protection > Limits and fallbacks; dialogs "Limits", "Soft RPM Limit")
- Limit = `rpmHardLimit` (default 7000), or the `cltRevLimitRpm` curve over `cltRevLimitRpmBins` when
  `useCltBasedRpmLimit` [fw: controllers/limp_manager.cpp:68-81].
- Cuts above the limit and resumes below limit - `rpmHardLimitHyst` (default 50 RPM). Both
  `cutFuelOnHardLimit` and `cutSparkOnHardLimit` default to on
  [fw: controllers/algo/defaults/default_base_engine.cpp:434-437]. The cut is whole-engine, not a
  cylinder-by-cylinder pattern.
- Soft zone between resume RPM and the limit: timing retard ramps 0 to `rpmSoftLimitTimingRetard`
  (default 4 deg) and fuel add ramps 0 to `rpmSoftLimitFuelAdded` %
  [fw: controllers/limp_manager.cpp:77-80]. Traps: the retard applies only if spark cut is enabled,
  the fuel add only if fuel cut is enabled [fw: controllers/limp_manager.cpp:422-432], and with the
  default 50 RPM hysteresis the soft zone is just 50 RPM wide. Retard is ignored in fixed timing.
- **`cltRevLimitRpm` has no default values (all 0).** Only its 4 bins default (-20, 0, 40, 80 degC).
  Enabling `useCltBasedRpmLimit` without filling the curve means a 0 RPM limit
  [fw: controllers/algo/defaults/default_base_engine.cpp:444-445]. A failed CLT reads 0 degC here, so
  the cold limit applies. TunerStudio hides the "Soft RPM Limit" panel while the CLT curve is on, but the
  two soft-limit settings still apply [fw: tunerstudio/generated/rusefi_uaefi.ini:12359-12362].
- Spark cut on some engines (valve float, backfire) is harsh; fuel-only cut is gentler but leans out
  under boost [assumed: engine dependent].

### Boost cut (dialog "Limits", same menu)
- `boostCutPressure` kPa absolute MAP, 0 disables; `boostCutPressureHyst` resume band. Defaults
  300 / 20 kPa [fw: controllers/actuators/boost_control.cpp:388-389]. Fuel only, by design (spark cut
  under boost hurts valves) [fw: controllers/limp_manager.cpp:180-196]. The setting help text says
  "fuel/ign"; the code cuts fuel only.
- While MAP is invalid the cut keeps its last state [fw: controllers/limp_manager.cpp:183-187].
- Warning P0234 "Boost pressure fuel cut", at most once per 30 s for the cut-warning group.
- Trap: the 300 kPa default is far above most setups. Set it per engine.

### Oil pressure (Setup > Limits and protection > Low / High oil pressure protection)
Three independent fuel cuts, all running-only, all skipped while the sensor is invalid. Source
[fw: controllers/limp_manager.cpp:198-259].
- **After start**: `minOilPressureAfterStart` kPa (0 = off). If a valid sensor never exceeded it in
  the first 5 s after start, fuel is cut until the engine stops. Checked once.
- **Running minimum**: `enableOilPressureProtect`, curve "Minimum oil pressure"
  (`minimumOilPressureValues` over `minimumOilPressureBins` RPM), delay `minimumOilPressureTimeout`
  (default 0.5 s). Skipped during the 5 s after start only while `minOilPressureAfterStart` is above 0.
  Resumes as soon as pressure recovers.
- **Running maximum**: curve "Maximum oil pressure" (`maximumOilPressureValues`), 0 = off, delay
  `maxOilPressureTimeout`. Useful to catch a sensor shorted high or a stuck relief valve.
- No DTC for a failed oil sensor, and a reading above its calibrated maximum is invalid
  [fw: init/sensor/init_fluid_pressure.cpp:52-55], so all three checks are skipped. Calibrate
  the top point above any real pressure.

### Injector duty (dialog "Injector Duty Cycle Limiter", inside "Limits")
- Cut if duty > `maxInjectorDutyInstant` (default 110 %) at once, or > `maxInjectorDutySustained`
  (default 96 %) for `maxInjectorDutySustainedTimeout` (default 0.5 s). Resumes only below 20 % duty,
  forcing a lift [fw: controllers/limp_manager.cpp:287-318],
  [fw: controllers/algo/defaults/default_fuel.cpp:457-460]. Warning C9013.
- Log "Fuel: injector duty cycle" (`injectorDutyCycle`).
- Wiki names `injectorDutyCycleWarning/Critical` do not exist [wiki: Engine-Protection].

### Lambda protection (Setup > Limits and protection > Lambda protection; dialog table "Lambda Difference Table", table editor "Maximum Lambda Deviation")
- Lambda counts as bad when all of these hold: `lambdaProtectionEnable` (default off); RPM >= `lambdaProtectionMinRpm` (2500);
  fuel load >= `lambdaProtectionMinLoad` (60); TPS1 (throttle blade, not pedal) > `lambdaProtectionMinTps`
  (50); not within `noFuelTrimAfterDfcoTime` of DFCO; no other cut in the last 2 s; lambda 1 valid and
  >= target lambda + `lambdaMaxDeviationTable` (4x4, lambda units, load x RPM)
  [fw: controllers/math/lambda_monitor.cpp:57-106], [fw: controllers/math/lambda_monitor.cpp:16-24].
- Bad for longer than `lambdaProtectionTimeout` (0.5 s): whole-engine fuel cut, P0171.
- Restores only when RPM <= `lambdaProtectionRestoreRpm` (2000) AND load <=
  `lambdaProtectionRestoreLoad` (30) AND TPS1 <= `lambdaProtectionRestoreTps` (20): the driver must lift
  [fw: controllers/algo/defaults/default_fuel.cpp:337-348].
- **`lambdaMaxDeviationTable` has no default (all 0)**: enabling it unfilled cuts fuel whenever lambda
  reaches target. **Invalid lambda counts as good**, and a lean off-scale CAN wideband reads invalid.
  Only bank 1 is checked. Wiki "lambdaProtectionThreshold" does not exist.
- Logs "Lambda Monitor: lambdaMonitorCut", "Lambda Monitor: Good", "Lambda Monitor: Time since good".

### Launch control (Advanced > Launch Control)
- Needs `launchControlEnabled`. Active when the switch condition (`launchActivationMode`: button
  `launchActivatePin`, clutch, brake, Lua, or "Speed Based" which means always on) AND speed <
  `launchSpeedThreshold` (default 30 km/h, 0 = ignore; **invalid VSS blocks launch**) AND pedal >
  `launchTpsThreshold` (minimum 3) [fw: controllers/algo/launch_control.cpp:22-116].
- Window: pre-launch from `launchRpm` - `launchRpmWindow` (defaults 3000 / 500). In the window,
  `launchSparkCutEnable` skips sparks from `initialIgnitionCutPercent` rising to
  `finalIgnitionCutPercentBeforeLaunch` at `launchRpm` - `launchCorrectionsEndRpm`
  [fw: controllers/algo/launch_control.cpp:183-200]. Above `launchRpm`: full spark cut and/or full fuel cut
  (`launchFuelCutEnable`), cut code 9 [fw: controllers/limp_manager.cpp:338-348].
- `launchTimingRetard` is the **timing to hold, not an amount removed**, and only applies with
  `enableLaunchRetard`. IAT/CLT corrections and knock still apply on top
  [fw: controllers/algo/ignition/ignition_state.cpp:145-161], [fw: controllers/algo/engine2.cpp:119-125].
  `launchSmoothRetard` ramps to it. `launchFuelAdderPercent` adds fuel at launch only.
- `launchRpmThreshold` > 0: latch only if the switch was pressed below that RPM.
- No boost-target or throttle effect. STFT/LTFT pause during launch. `launchActivateDelay` is unused.
- Logs "Launch: Triggered" (`isLaunchCondition`), "Launch: isPreLaunchCondition".

### Rolling launch (Advanced > Rolling Launch Control; since Unreleased [changelog: Unreleased])
- Arms on its pin or Lua `setRollingLaunchTrigger()` with VSS >= `rollingLaunchMinVss` and RPM >=
  `rollingLaunchMinArmRpm`. Captures RPM; target = captured + `rollingLaunchRpmWindow` (max
  `rollingLaunchMaxRpm`). Hard spark skip ramps 0..100 % between them, timing minus
  `rollingLaunchTimingRetard`, fuel + `rollingLaunchFuelAdderPercent`
  [fw: controllers/modules/rolling_launch/rolling_launch.cpp:63-141].

### Shift torque reduction / flat shift (Advanced > Torque Control)
- Needs `torqueReductionEnabled`. Active when switch (`torqueReductionActivationMode`) AND RPM >=
  `torqueReductionArmingRpm` AND pedal >= `torqueReductionArmingApp`, and CLT at or above
  `torqueReductionActivationTemperature` (default 60 degC, 0 = no gate) [fw: controllers/algo/shift_torque_reduction_controller.cpp:15-110].
- Spark skip from the "Torque Reduction Ignition Cut Table" (%, by gear), timing from the "Torque
  Reduction Ignition Retard Table", which **replaces** base timing as an absolute angle despite its "retard"
  name [fw: controllers/algo/ignition/ignition_state.cpp:164-168]. With the table's X axis unset it
  returns 0, meaning 0 deg absolute timing [fw: controllers/algo/shift_torque_reduction_controller.cpp:165-170]. Duration from
  `torqueReductionTimeTable` if `limitTorqueReductionTime`. No fuel cut.
- Log "TrqRed: FFS Condition" (`isFlatShiftConditionSatisfied`).

### Anti-lag (Advanced > Anti-Lag ALS)
- Active when `ALSMinRPM` < RPM < `ALSMaxRPM` (400 / 3200), `ALSMinCLT` < CLT < `ALSMaxCLT`, pedal <
  `ALSMaxTPS` (5 %), and the switch or mode allows it; stops after `ALSMaxDuration` s (default 3; 0 =
  unlimited) until a condition drops [fw: controllers/algo/antilag_system.cpp:64-98].
- Effects: timing from `ALSTimingRetardTable`, fuel `ALSFuelAdjustment`, throttle + `ALSEtbAdd`,
  idle valve + `ALSIdleAdd`. ALS spark skip tables exist but the code is disabled
  [fw: controllers/engine_cycle/spark_logic.cpp:686-702].
- Log "ALS: isAntilagCondition".

### Traction control (Advanced > Traction Control ...)
- Table-driven only, no closed-loop slip controller. Input is wheel slip ratio from CAN or aux speed
  sensors; missing = 0. Tables over slip (`tractionControlSlipBins`) x speed: timing drop, spark skip
  (`tractionControlIgnitionSkip`, hard or soft skipper per `useHardSkipInTraction`), ETB drop
  (`tractionControlEtbDrop`) [fw: controllers/algo/ignition/ignition_state.cpp:81-87].
- Logs "Traction: timing correction", "tractionControlSparkSkip".

### Nitrous (Advanced > Nitrous Control)
- Arms on pin or Lua gauge; needs speed >= `nitrousMinimumVehicleSpeed`, pedal >= `nitrousMinimumTps`
  (80), CLT >= `nitrousMinimumClt` (60), MAP <= `nitrousMaximumMap`, AFR <= `nitrousMaximumAfr`
  (14.0; invalid lambda fails), RPM between `nitrousActivationRpm` (4000) and
  `nitrousDeactivationRpm` (7000) with window [fw: controllers/algo/nitrous_controller.cpp:29-135].
- Adds `nitrousFuelAdderPercent`, removes `nitrousIgnitionRetard`. The relay drops immediately on any
  fuel cut. Log "Nitrous: isCondition".

### Rotational idle (Advanced > Rotational Idle)
- Needs `rotationalIdleController_enabled`. Skips spark, fuel or both (`rotationalIdleController_cut_mode`) with up to three accumulator patterns. Engages when warm
  (`rotationalIdleController_auto_engage_clt_enable`) **or** (`rotationalIdleController_auto_engage` and pedal below `rotationalIdleController_max_tps`); these are OR-ed, so with CLT engage on it
  runs at any throttle once warm [fw: controllers/engine_cycle/rotational_idle.cpp:8-41]. No RPM gate.

### Electronic throttle limits (dialog "Electronic Throttle Limiting", inside "Limits and fallbacks")
- RPM limiter: target closes linearly from `etbRevLimitStart` (0 = off) to start +
  `etbRevLimitRange` (default 250) [fw: controllers/actuators/electronic_throttle.cpp:361-374].
- Target clamped to `etbMinimumPosition`..`etbMaximumPosition`.
- Jam: |target - actual| > `etbJamDetectThreshold` (10 %) for `etbJamTimeout` s, with ignition on,
  disables the ETB and limits fuel above 1500 RPM until reboot. **`etbJamTimeout` defaults to 0 = off**
  [fw: controllers/actuators/electronic_throttle.cpp:712-734], [fw: controllers/actuators/electronic_throttle.cpp:914].
- Sensor faults: see the ETB status list above. More than 50 TPS or PPS fault transitions latch
  "TPS noise"/"PPS noise" until key off.

### Lua cuts and limits
`setFuelDisabled()`, `setIgnDisabled()` (whole-engine, code 15); `setSparkSkipRatio()` (soft) and
`setSparkHardSkipRatio()` take 0..1, not % (log "Ignition: Lua Spark Skip"); `setTimingAdd()`,
`setFuelMult()`, `setBoostTargetAdd()`, `setEtbAdd()` (expires after 0.2 s without refresh)
[fw: controllers/lua/lua_hooks.cpp:732-955]. A script reload does not clear skip ratios, launch or ALS
requests [fw: controllers/algo/engine.cpp:355-380]. See [lua.md](lua.md).

### Other
- **Knock**: each event removes `knockRetardAggression` % of the distance from current timing down to
  -20 deg, capped by `maxKnockRetardTable` (default 2 deg everywhere), and may add fuel
  (`knockFuelTrim`, up to 30 %). Timing returns at `knockRetardReapplyRate` (3 deg/s). Both reset below
  `knockSuppressMinTps` (default 10 %, TPS1). One global value, not per cylinder. Not applied with fixed timing
  [fw: controllers/engine_cycle/knock_controller.cpp:64-182], [fw: controllers/algo/engine2.cpp:120-125]. Log "Knock: Retard".
- **Trigger errors**: each error drops sync and the events until the next good sync gap; no
  threshold cut [fw: controllers/trigger/trigger_decoder.cpp:298-318]. Log "Trigger Error Counter".
- **Dwell**: a queued spark is forced at 1.5x dwell [fw: controllers/engine_cycle/spark_logic.cpp:508-527].
- **Voltage**: no cut. Warning P0562 after 1 s of cranking below 7 V [fw: controllers/algo/engine.cpp:200-207].
- **Phase sync**: cut code 12 until cam sync on symmetrical wheels or with
  `isPhaseSyncRequiredForIgnition`; popup C6005 "Phase sync required per Setting".
- **Temperature**: no overheat cut. Use the CLT rev-limit curve, `ignitionCltCorrTable`, or Lua.

## 4. Protection set before the first hard pull

| Item | Setting | How to choose | How to test safely |
|---|---|---|---|
| Rev limit | `rpmHardLimit`, `rpmHardLimitHyst`, fuel+spark cut | 200-500 RPM under the mechanical or valve-float limit; hysteresis 100-200 RPM [assumed: builder's figure] | In neutral, temporarily set 3000 RPM, rev, see code 3 and RPM hold; restore |
| Cold rev limit | `useCltBasedRpmLimit`, fill all 4 points of `cltRevLimitRpm` (bins default -20/0/40/80 degC) | e.g. 4000 up to the 40 degC bin, full limit at the 80 degC bin [assumed] | Check the curve has no zeros before enabling; cold rev in neutral |
| Boost cut | `boostCutPressure`, `boostCutPressureHyst` | 20-30 kPa above the highest target, below the turbo/head-gasket limit [assumed] | Set just above wastegate pressure on a low pull; see code 5 and P0234 |
| Oil after start | `minOilPressureAfterStart` | about half of warm idle pressure [assumed: check sender log] | Set the value above warm idle pressure for one start; the engine should stop about 5 s after start with code 6. Restore. (Unplugging the sender makes the sensor invalid, which skips the check.) |
| Oil running | `enableOilPressureProtect`, min curve, 0.5-1.0 s timeout | 70 % of the lowest healthy hot reading at each RPM from a log [assumed] | Raise one cell above live pressure at idle; confirm code 6 |
| Injector duty | keep 110 % instant / 90-96 % sustained (`maxInjectorDutyInstant`, `maxInjectorDutySustained`) | Below the point where the injector stops metering | Check "Fuel: injector duty cycle" peak on a part pull |
| Lambda | `lambdaProtectionEnable`, fill `lambdaMaxDeviationTable` (0.10-0.15 at boost) | Allowed lean error on target; min load above cruise, min TPS around 60 % [assumed] | Fill the table first; verify "Lambda Monitor: Good" stays 1 on a pull |
| ETB | `etbJamTimeout` 0.5-1 s, `etbRevLimitStart` a little below the hard limit | Jam threshold 10 % default | No safe in-car test: a jam latches fuel limit 1500 RPM until reboot and a blocked blade stalls the motor. If you must, do it on the bench with the body off the engine, key on, `disableEtbWhenEngineStopped` off, and block the blade with a tool, never fingers; expect status 11 |
| Knock | `maxKnockRetardTable` 6-10 deg | Only if the knock input has been validated | Tap test, confirm "Knock: Retard" |
| Sensors | `mapEstimateTable` from a good log; `etbSplit` default | So a MAP fault is not fatal | Unplug MAP at idle, check "fallbackMap" |
| Key input | key pin set where the board has one | Avoid Vbatt-only ignition detection | Key off at idle: code 14 |

Test each protection in neutral or at low load first, with a log running, and look for the cut code
and the warning. Restore the real value and burn after the test.

## 5. Warning and error codes tuners meet

| Code | Name | Practical meaning |
|---|---|---|
| P0106/0107/0108 | MAP timeout/low/high | MAP wiring or `mapErrorDetectionTooLow/High` wrong; fallback table in use |
| P0112/0113, P0117/0118 | IAT, CLT low/high | Short / open thermistor or wrong bias resistor |
| P0111 | thermistor config | Fatal: thermistor table not ascending |
| P0121 | TPS configuration | Fatal: TPS closed/open too close, or both channels identical |
| P0122..., P2135 / P2137 | TPS, PPS faults / correlation | Redundant pair disagrees by more than `etbSplit` |
| P0171 | too lean bank 1 | Lambda protection cut |
| P0234 | overboost | Boost cut active |
| P0341 | cam range | Fewer cam events than expected: VVT/cam input or `vvtMode` wrong |
| P0562 | system voltage low | Cranking below 7 V for 1 s, or battery outside CEL window |
| P0606 | processor fault | Critical error; reboot needed, read the message |
| P0638 | throttle range | ETB jam latched |
| P0642/0643 | 5 V reference | Sensor 5 V supply outside +-10 % |
| P2226 | baro circuit | No usable baro sample at key-on |
| P2900 | wideband 1 fault | CAN wideband reports a heater/sensor fault |
| C6005 | need phase | Waiting for cam sync because the setting requires it |
| C6032/C6033 | dwell zero/too long | Dwell table empty or longer than the cycle allows at this RPM |
| C9002/C9003 | primary too many / not enough teeth | Noise, wrong wheel, VR polarity or threshold |
| C9004/C9005 | cam too many / not enough teeth | Cam noise or wrong cam mode |
| C9006, C9007/C9008 | doubled edge, tooth early/late | Electrical noise or a damaged wheel |
| C9009 | skipped spark | Coil fired twice: cylinder count, firing order or ignition mode wrong |
| C9013 | too long fuel injection | Injector duty cut, or GDI hold-time limit |

Codes are from obd_error_codes.h [fw: controllers/algo/obd_error_codes.h]. The wiki says cut code 2
means "configuration not valid"; in code it means the user switched fuel or spark off
[wiki: Error-Codes]. The wiki also calls the "Fatal" rev limit (code 20) a reduced limit; it is 0 RPM, a total
cut [fw: controllers/limp_manager.cpp:380].
