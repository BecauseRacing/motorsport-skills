# rusEFI: air path and auxiliary actuators

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Electronic throttle (ETB)
- 2. Boost control
- 3. Electronic (DC) wastegate
- 4. VVT control
- 5. Cooling fans
- 6. A/C
- 7. Alternator
- 8. Main relay and fuel pump
- 9. Wiki versus code

Scope: electronic throttle (ETB), boost control (solenoid and DC electronic wastegate), VVT control,
cooling fans, A/C, alternator, main relay and fuel pump. Idle control and the idle-to-ETB handoff
are in [idle.md](idle.md). Cam decoding and trigger setup are in [trigger.md](trigger.md). Fuel and
spark cuts (boost cut, rev limits) are in [protection.md](protection.md). Log label lookup is in
[log-channels.md](log-channels.md).

Notation: `setting` = .msq/.ini name; double quotes = TunerStudio log column or dialog text. `channel` = output channel.
fw paths are under firmware/.

## 1. Electronic throttle (ETB)

### 1.1 Mechanism, in execution order

The DC thread runs every throttle controller at a fixed 500 Hz [fw: controllers/actuators/electronic_throttle_impl.h:25].
Each cycle, for an H-bridge whose `etbFunctions1`/`etbFunctions2` is "Throttle 1"/"Throttle 2":

1. Status check. Any of these disables the motor (plate falls to its spring opening) and sets
   "ETB1: etbErrorCode" (`etb1etbErrorCode`): more than 50 new TPS faults since key-on (code 4 "TPS noise"),
   `disableEtbWhenEngineStopped` with no crank motion (1), more than 50 new pedal faults (10), Lua
   disable (6), limp manager forbids ETB, which means a latched jam (11), pedal not redundant (9)
   [fw: controllers/actuators/electronic_throttle.cpp:603-673]. Faults count only once ignition has
   been on for 5 s, and not in the 5 s after a burn; a key cycle clears the counters
   [fw: controllers/sensors/sensor_checker.cpp:170-180].
2. Setpoint [fw: controllers/actuators/electronic_throttle.cpp:303-388]:
   - Pedal: invalid pedal is replaced by 0 %, so the throttle goes to the idle position rather than
     being disabled (line 291-297).
   - `pedalToTpsTable` lookup, X = RPM, Y = pedal % (line 323, axes at line 1059).
   - Idle compression: final = idle + table x (100 - idle)/100, where idle = idle position % x
     `etbIdleThrottleRange` / 100. Table 0 % gives the idle opening; table 100 % stays 100 % (line 327-334).
   - Lua adjustment (Lua function setEtbAdd), dropped if not refreshed within 0.2 s (line 398-406).
   - Anti-lag adder `ALSEtbAdd` while anti-lag is active and the pedal is valid (line 340-347).
   - Traction-control drop `tractionControlEtbDrop` (slip x speed) (line 349-351).
   - Throttle 2 only: `throttle2TrimTable` (RPM x target), clamped to +-10 % (line 355; table at
     electronic_throttle.cpp:408-410).
   - ETB rev limiter: linear taper from `etbRevLimitStart` (100 % of target) to start +
     `etbRevLimitRange` (fully closed). 0 disables (line 361-375).
   - Clamp to `etbMinimumPosition` .. min(`etbMaximumPosition`, 100) (line 377-384).
3. Plant: TPS1 (or TPS2). Invalid TPS gives no output: motor disabled, code 2 "TPS error"
   [fw: controllers/closed_loop_controller.h:25-29] [fw: controllers/actuators/electronic_throttle.cpp:697-699].
4. Output = bias curve(target) + PID(target, TPS). Bias: `etbBiasBins` (target %) -> `etbBiasValues`
   (duty %) [fw: controllers/actuators/electronic_throttle.cpp:417]. PID uses measured dt; I-term bounded by
   `etb_iTermMin`/`etb_iTermMax` (line 203-204, 537-541).
5. Duty clamp to +-90 %, then scaled by 14 V / battery voltage and clamped to 100 %
   [fw: controllers/actuators/electronic_throttle.cpp:162-164] [fw: controllers/system/dc_motor.cpp:61].
   So gains are tuned as if at 14 V.
6. Motor is driven only if limp allows ETB, `pauseEtbControl` is off and output is valid
   (line 575-600).

### 1.2 Sensors: TPS/PPS redundancy

| Rule | Value | Source |
| --- | --- | --- |
| ETB refuses to start without a second TPS channel | code 9 "Redundancy" | [fw: controllers/actuators/electronic_throttle.cpp:182-193] |
| PPS configured but no ETB | critical error | [fw: controllers/actuators/electronic_throttle.cpp:996-998] |
| Each channel: open vs closed calibration less than 0.5 V apart | firmware error, sensor unusable | [fw: init/sensor/init_tps.cpp:85-95] |
| Primary and secondary calibrations both within 0.2 V of each other (closed and open) | firmware error (one sensor wired to both inputs?) (pedal: unless `allowIdenticalPps`) | [fw: init/sensor/init_tps.cpp:136-151] |
| Channel out of `tpsErrorDetectionTooLow`..`tpsErrorDetectionTooHigh` (default -10 / 110 %) | that channel invalid | [fw: controllers/algo/engine_configuration.cpp:562-563] [fw: controllers/sensors/converters/linear_func.cpp:22-28] |
| Both valid and differ by more than `etbSplit` | combined sensor invalid; else average of the two | [fw: controllers/sensors/redundant_sensor.cpp:27-40] |
| `etbSplit` range | 0.1 % steps, max 5 %; 0 or more than 5 is forced to 5; default 5 | [fw: init/sensor/init_tps.cpp:156-158] [fw: controllers/algo/defaults/default_base_engine.cpp:558] |
| Ford/Toyota split-range mode (`useFordRedundantTps`, `useFordRedundantPps`) | secondary scaled to `tpsSecondaryMaximum`/`ppsSecondaryMaximum` (min 20 %); averaged below 90 % of that point, primary alone above it | [fw: controllers/sensors/redundant_ford_tps.cpp:29-52] [fw: init/sensor/init_tps.cpp:267-270] |
| Driver intent (used by boost target, flood clear, etc.) | pedal if a pedal input is set, else TPS1 | [fw: init/sensor/init_tps.cpp:377-381] |
| Smoothing | `ppsExpAverageAlpha`, `tpsExpAverageAlpha` (1 = off, default); TPS smoothing added in Unreleased | [fw: init/sensor/init_tps.cpp:236-249] [changelog: Unreleased] |

TPS calibration values (`tpsMin`, `tpsMax`, `tps1SecondaryMin`, `tps1SecondaryMax`, same for TPS2)
are volts in TunerStudio, stored as 10-bit ADC counts in the ECU
[fw: controllers/actuators/electronic_throttle_impl.h:283-293]. Pedal: `throttlePedalUpVoltage`,
`throttlePedalWOTVoltage`, `throttlePedalSecondaryUpVoltage`, `throttlePedalSecondaryWOTVoltage` in
volts (Sensors > Accelerator pedal, buttons "Grab Idle/Up" and "Grab WOT/Down").

### 1.3 Setup steps (engine off)

1. "DC motor actuator(s) function": set `etbFunctions1` = Throttle 1. Leave H-bridge hardware
   (`etb_use_two_wires`, `etbIo1_*`) at board defaults.
2. Assign `tps1_1AdcChannel`, `tps1_2AdcChannel`, both pedal channels. Power-cycle.
3. Electronic Throttle Body dialog: "Bench Test ETB 1 (open 300ms)" opens the plate at +50 % for
   300 ms (since August 2026) [fw: controllers/actuators/electronic_throttle_impl.h:208-223] [changelog: August 2026].
   It must open. If it closes, swap ETB+ and ETB- wires before calibrating: the auto calibration
   labels the +50 % position "open". Keep fingers out of the throttle bore during bench test,
   calibration and autotune; the plate moves with no pedal input.
4. "Auto Calibrate ETB 1" (needs RPM = 0): drives +50 % for 1 s, records open voltages, -50 % for 1 s,
   records closed voltages, then sends all four values to TunerStudio. Burn afterwards. Under 0.5 V of
   travel stops with "Auto calibrate failed" [fw: controllers/actuators/electronic_throttle_impl.h:233-306].
5. Pedal: grab up/down for both channels, burn, power-cycle. Check that "accPedalSplit" (`accPedalSplit`)
   stays within +-1 % over the full travel (limit is `etbSplit`, max 5 %). Not meaningful in Ford mode.
6. "Start ETB PID Autotune" (RPM must be 0, throttle 1 only): relay test of +-20 % duty around a 50 %
   target; computes Kp = 0.35 Ku, Ki = 0.25 Ku/Tu, Kd = 0.08 Ku Tu and sends P, I, D to TunerStudio in
   turn, each for 5 plate cycles [fw: controllers/actuators/electronic_throttle.cpp:436-516]. Run 10 to
   15 s, stop, burn. Values apply to both throttles (one `etb` PID).
7. Set jam detection (off by default, see 1.6). Set `etbRevLimitStart` if wanted
   ("Limits and fallbacks" > "Electronic Throttle Limiting").

Defaults: PID P 1, I 10, D 0.05, min/max -100/100, I-term +-30; bias bins 0,1,2,4,7,98,99,100 % with
duty -20,-18,-17,0,20,21,22,25 %; pedal map 1:1 at all RPM; `etbIdleThrottleRange` 15 %; `etbFreq` 800 Hz
(floor 100 Hz); `etbMinimumPosition` 1 %, `etbMaximumPosition` 100 %
[fw: controllers/actuators/electronic_throttle.cpp:881-942] [fw: controllers/actuators/dc_motors.cpp:35]
[fw: controllers/algo/defaults/default_base_engine.cpp:587-588].

### 1.4 Tuning procedure

| Step | How | Good result |
| --- | --- | --- |
| Bias curve | Hold several targets with the pedal (0, below spring, spring, just above, 20, 50, 100 %); once error settles, "ETB: Duty" minus the P/D share is the holding duty; enter it | Negative below spring point, a steep jump through it, small slope above |
| PID | Autotune first, then step the pedal and log at the fastest rate | Error under 1 to 2 % in steady state; no ringing; "etbStatus_iTerm" small because bias carries the spring |
| Pedal map | X RPM, Y pedal; shape for drivability only | Monotonic in pedal; first rows gentle on large throttles |
| Idle range | `etbIdleThrottleRange` = smallest opening that covers cold idle plus A/C; see [idle.md](idle.md) | Idle position rarely saturates |
| Rev limiter | `etbRevLimitStart` a few hundred RPM under the fuel/spark hard limit, range 200 to 500 RPM | "ETB1: etbRevLimitActive" toggles before "Fuel: Cut Code" does |

Rule-of-thumb numbers in this table are [assumed]; confirm on a log of target versus TPS.

### 1.5 Log signatures

| Label (`channel`) | Healthy | Problem |
| --- | --- | --- |
| "TPS" (`TPSValue`) vs "ETB1: final target" (`etb1m_adjustedTarget`) | Track within 1 to 2 % | Lag or overshoot: PID/bias; constant offset: bias or I-term limit |
| "etbStatus_error" (`etbStatus_error`), "etbStatus_iTerm" | Error near 0; I-term small and steady | I-term pinned at `etb_iTermMax`: bias wrong or plate binding |
| "ETB: Duty" (`etb1DutyCycle`) | Mostly within +-40 % | Near +-90 % for long periods: weak supply, binding, or wrong bias sign |
| "ETB1: etbFeedForward" | Follows bias curve | Spikes when target crosses the spring point |
| "ETB1: etbErrorCode" (`etb1etbErrorCode`) | 0 | 1 engine stopped, 2 TPS error, 4 TPS noise, 5 autotune, 6 Lua, 7 TPS calibration, 9 redundancy, 10 PPS noise, 11 jam (ini `etbCutCodeList`) |
| "ETB1: state" (`etb1state`) | 7 Active | 4 limp prohibited, 5 paused, 6 no output, 2 no motor, 9 not initialised [fw: controllers/actuators/electronic_throttle.h:50-63] |
| "ETB1: TPS error counter", "ETB1: pedal error counter" | 0 | Rising: intermittent wiring; 51 disables ETB until key cycle |
| "tps1Split" (`tps1Split`), "accPedalSplit" | Under 1 % | Approaching `etbSplit`: recalibrate or fix a sensor ground |
| "ETB1: jamDetected", "ETB1: jam timer" | 0 | Timer climbing: plate cannot reach target |
| "Error: TPS" (`isTpsError`), "Error: Pedal" (`isPedalError`) | 0 | 1: see raw channels "RAW: TPS1 Primary", "RAW: PPS Primary (instant)" |
| "ETB1: last PID dT" | About 2 ms | Large or jittery: CPU overload |

### 1.6 Faults and limp behaviour

| Event | What the firmware does | Source |
| --- | --- | --- |
| Pedal invalid (out of range or split) | Pedal treated as 0 %; throttle held at idle opening under closed loop | [fw: controllers/actuators/electronic_throttle.cpp:291-297] |
| TPS invalid | Motor disabled; plate rests on its spring; no rev limit is imposed by ETB code | [fw: controllers/actuators/electronic_throttle.cpp:697-699] |
| 51 new TPS or pedal fault events since key-on | Motor disabled until key cycle | [fw: controllers/actuators/electronic_throttle.cpp:652-661] |
| Jam: error above `etbJamDetectThreshold` (default 10 %) for `etbJamTimeout` s (0 to 5 s, 0.02 s steps) with ignition on | Latched until reboot: ETB disabled and a 1500 RPM fuel-cut fault limit; warning "ETB jam protection active" every 30 s | [fw: controllers/actuators/electronic_throttle.cpp:712-735] [fw: controllers/limp_manager.cpp:106-107] [fw: controllers/limp_manager.cpp:369-372] |
| Jam detection default | `etbJamTimeout` has no default (0), so jam detection is OFF in a fresh tune | [fw: controllers/actuators/electronic_throttle.cpp:914-915] |
| Fatal error | ETB, fuel and spark disabled | [fw: controllers/limp_manager.cpp:374-381] |
| "Temporarily disable jam detection" button | Ignores jam latch until power cycle | [fw: controllers/limp_manager.cpp:393-395] |

### 1.7 Flaws to look for in a tune

- `etbJamTimeout` = 0 (jam protection off). Suggest 0.5 to 1 s with threshold 10 to 15 % [assumed].
- `pauseEtbControl` = yes: no TunerStudio dialog shows it, so it survives unnoticed in a .msq.
- `etbNeutralPosition` set and assumed to do something: its only use is compiled out
  [fw: controllers/actuators/electronic_throttle.cpp:1000-1011].
- Bias curve left at defaults on a throttle whose spring point is not near 4 %.
- `etbMaximumPosition` under 100 limits power without any warning.
- Pedal map not reaching 100 at 100 % pedal, or not monotonic.
- `etbIdleThrottleRange` too large (sloppy idle resolution) or too small (idle position saturates).
- `etb_iTermMin`/`etb_iTermMax` widened to hide a wrong bias curve.
- `disableEtbWhenEngineStopped` = yes: the plate does not move at key-on, which looks like a fault.
- Inverted pedal channels (up voltage above WOT voltage) are fine; up and WOT less than 0.5 V apart are
  rejected at init.

### 1.8 What tuners from other ECUs get wrong

- The split threshold cannot exceed 5 %. Sloppy calibrations that pass on other ECUs fail here.
- A pedal fault does not cut the motor; it closes to idle. A TPS fault cuts the motor.
- There is no plausibility check between pedal and throttle, only within each sensor pair.
- The idle adder compresses the pedal table rather than adding to it; table 0 % already means
  the idle position.
- One PID set (`etb`) serves both throttles; throttle 2 can only be trimmed by `throttle2TrimTable`.

## 2. Boost control

### 2.1 Mechanism

Runs in the fast callback, 200 Hz [fw: controllers/core/main_loop.h:47]. Active only when
`isBoostControlEnabled` and either `boostControlPin` is set or an H-bridge is "Wastegate"
[fw: controllers/actuators/boost_control.cpp:340-361].

1. Gate: if RPM < `boostControlMinRpm` (default 2000) or TPS1 < `boostControlMinTps` (default 30 %) or
   MAP < `boostControlMinMap` (default 110 kPa), output = `boostControlSafeDutyCycle`
   [fw: controllers/actuators/boost_control.cpp:283-293] [fw: controllers/actuators/boost_control.cpp:387-393].
2. Target (closed loop only): `boostTableClosedLoop`, X = RPM (`boostRpmBins`), Y = driver intent
   (pedal, else TPS1) on `boostClosedLoopLoadBins`; plus closed-loop blend tables; then x Lua mult,
   + Lua add, + `cltBoostAdder` + `iatBoostAdder` (kPa) [fw: controllers/actuators/boost_control.cpp:78-120].
3. Open loop: `boostTableOpenLoop`, X = RPM, Y = `boostOpenLoopYAxis` (any GPPWM channel, default TPS)
   x `cltBoostCorr` x `iatBoostCorr` + Lua add + open-loop blends + `gearBasedOpenLoopBoostAdder`
   [fw: controllers/actuators/boost_control.cpp:122-163] [fw: controllers/algo/engine_configuration.cpp:317].
   Gear adder index = detected gear + 1, so without gear detection the second cell applies
   [fw: controllers/actuators/boost_control.cpp:157-158].
4. Closed loop: PID on MAP (absolute kPa) with dt 5 ms, only when `boostType` = "Open + Closed Loop",
   RPM above 0 and MAP at or above `minimumBoostClosedLoopMap`; below that the PID is reset and only open
   loop acts [fw: controllers/actuators/boost_control.cpp:165-193]. I-term is fixed to +-20 regardless of
   settings [fw: controllers/actuators/boost_control.cpp:280-281].
5. Output = open + closed, clamped 0 to 100 %. Missing pieces (invalid driver intent, invalid MAP in
   closed-loop mode) give the safe duty. In open-loop mode an invalid MAP is read as 0 and control continues
   [fw: controllers/actuators/boost_control.cpp:68-76] [fw: controllers/actuators/boost_control.cpp:253-273].
6. Solenoid at `boostPwmFrequency` (default 33 Hz), polarity `boostControlPinMode`; with an
   electronic wastegate the same % becomes the wastegate position target (section 3).

Boost cut is fuel-only in the limp manager: MAP above `boostCutPressure` (default 300 kPa absolute, 0 =
off) until it falls `boostCutPressureHyst` (default 20) below; an active cut is kept if MAP goes invalid
[fw: controllers/limp_manager.cpp:180-196] [changelog: Unreleased]. Details in [protection.md](protection.md).

### 2.2 Tables and settings

| Item | Size / units | Menu |
| --- | --- | --- |
| `boostTableOpenLoop` | 8x8, duty 0.5 % steps | "Boost control Open loop base duty cycle" (Y-axis selector on top) |
| `boostTableClosedLoop` | 8x8, kPa absolute, 2 kPa steps, 0 to 510 | "Boost control target" |
| `boostRpmBins` | 8, 100 RPM steps | shared by both tables |
| `boostPid_pFactor`, `boostPid_iFactor`, `boostPid_dFactor`, `boostPid_minValue`, `boostPid_maxValue` | default P 0.5, I 0.3, min/max -20/20 | "Boost control PID" |
| `minimumBoostClosedLoopMap` | kPa | "Enable closed loop above" |
| `cltBoostCorr`, `iatBoostCorr` | ratio, default 1.0 | "CLT boost duty multiplier", "IAT boost duty multiplier" |
| `cltBoostAdder`, `iatBoostAdder` | kPa, limit 0 to 5 in the ini | "CLT boost target adder", "IAT boost target adder" |
| `boostOpenLoopBlends1_table`, `boostClosedLoopBlends1_table` (and 2) | 8x8 each, own axes and blend parameter | "Boost Blends" |

Sources: [fw: controllers/actuators/boost_control.cpp:297-320]
[fw: controllers/algo/engine_configuration.cpp:456-459]. Separate open/closed Y axes since June 2025;
CLT/IAT corrections since February 2025 [changelog: June 2025] [changelog: February 2025].

### 2.3 Setup and tuning procedure

1. Spring-only run: safe duty 0, log MAP. That is your floor; it is also what you get on any fault.
2. Open loop first (`boostType` = Open Loop). Fill duty by RPM; raise in 5 % steps [assumed] until
   MAP matches the wanted boost in third/fourth gear.
3. Lower `boostControlMinMap` to about 100 kPa and `boostControlMinTps` to your spool threshold if you
   want the table to act while spooling; with defaults the table is ignored below 110 kPa.
4. Switch to "Open + Closed Loop". Set the target table in absolute kPa (e.g. 200 = about 1 bar gauge).
   Replace the default target table, which is a copy of its load bins (0 to 100 kPa)
   [fw: controllers/actuators/boost_control.cpp:310-314].
5. `minimumBoostClosedLoopMap` 10 to 20 kPa below target [assumed]. Start P small, I small.
6. Set `boostCutPressure` 15 to 25 kPa above the highest target [assumed].

### 2.4 Log signatures

| Label (`channel`) | Good | Bad |
| --- | --- | --- |
| "MAP" (`MAPValue`) vs "Boost: Target" (`boostControlTarget`) | Overshoot under 10 kPa, settles in under 1 s | Oscillation: P too high; slow creep: I too low; steady offset with "boostStatus_iTerm" at +-20: open loop table wrong |
| "Boost: Open loop" (`openLoopPart`), "Boost: Closed loop" (`boostControllerClosedLoopPart`) | Closed loop small | Closed loop at its min/max: fix open loop table |
| "Boost: Output" (`boostOutput`) | Follows table | Stuck at safe duty: read the flags below |
| "Boost: isBoostControlled", "Boost: rpmTooLow", "Boost: tpsTooLow", "Boost: mapTooLow" | 1, 0, 0, 0 under load | Gate active while spooling |
| "Boost: isBelowClosedLoopThreshold", "Boost: isPlantValid", "Boost: isTpsInvalid" | 0, 1, 0 | Closed loop never engaging, MAP or pedal fault |
| "Boost: openLoopYAxis" | Expected axis value | Wrong axis selected |
| "Fuel: Cut Code" (`fuelCutReason`) | 0 | Boost cut firing |

### 2.5 Flaws and wrong assumptions

- Closed-loop target Y axis is pedal on a drive-by-wire car, not TPS; the TunerStudio table shows
  `TPSValue` as the live cursor, which misleads.
- Gate uses TPS1, even on a drive-by-wire car where TPS is lower than pedal.
- Below the gates the output is safe duty, not zero and not the table.
- Target is absolute pressure; entering gauge values (e.g. 100 for 1 bar boost) gives no boost.
- There is no I-term limit setting for boost (fixed +-20); `boostPid_minValue`/`boostPid_maxValue` limit the whole correction.
- A value of 0 in `cltBoostCorr` or `iatBoostCorr` multiplies duty to 0; if the first two bins are
  zero, the correction is disabled [fw: util/containers/Map2D.h:46-48].
- `isBoostControlEnabled` off forces 0 % even if a pin is set [fw: controllers/actuators/boost_control.cpp:257-260].
- No overboost protection without `boostCutPressure`; that cut is fuel only, never spark.
- Closed loop assumes MORE duty = MORE boost: the PID raises duty while MAP is under target
  [fw: controllers/actuators/boost_control.cpp:165-193]. If the solenoid is plumbed so more duty
  vents the wastegate (less boost), closed loop drives the output to its limit and boost runs away.
  Prove the direction in open loop first (raise duty a few percent, MAP must rise), and keep
  `boostCutPressure` set below what the engine tolerates [assumed: depends on valve plumbing].
- `boostControlPinMode` inverted flips the electrical polarity of the PWM, so duty means the opposite
  of what the log says. Confirm with a scope or by the solenoid behaviour before running boost.
- Default `boostCutPressure` is 300 kPa absolute (about 2 bar boost): too high for most stock engines.

## 3. Electronic (DC) wastegate

Set `etbFunctions1` or `etbFunctions2` = "Wastegate" and `isBoostControlEnabled`; leave
`boostControlPin` empty. The boost output % is the wastegate position target; the same ETB thread holds
it with `etbWastegatePid_pFactor`, `etbWastegatePid_iFactor`, `etbWastegatePid_dFactor` (default P 1, min/max `etbWastegatePid_minValue`/`etbWastegatePid_maxValue` -60/60) plus `dcWastegateBiasBins` ->
`dcWastegateBiasValues`, I-term fixed at +-30 [fw: controllers/actuators/boost_control.cpp:316-319]
[fw: controllers/actuators/electronic_throttle.cpp:202-209] [fw: controllers/actuators/electronic_throttle.cpp:420-422].
Position sensor `wastegatePositionSensor`, `wastegatePositionClosedVoltage`,
`wastegatePositionOpenedVoltage`; "Auto Calibrate EWG" writes these. Lua function: setEwgAdd. Since February 2023 [changelog: February 2023].

- No jam detection, no redundancy, no intermittent counter: status checks skip non-throttle functions
  [fw: controllers/actuators/electronic_throttle.cpp:613-616]. Invalid position sensor = motor off.
  With the motor off the wastegate sits at its spring position; on some actuators that is closed
  (full boost). Check yours, and rely on `boostCutPressure` as the backstop [assumed: actuator-specific].
- Logs: "Wastegate position sensor" (`wastegatePositionSensor`), "ETB1: DC: wastegatePosition" (target),
  "wastegateDcStatus_error", "wastegateDcStatus_output", "RAW: Wastegate position sensor".
- Flaw: tuning the DC wastegate with ETB PID values. The menu "Electronic Wastegate actuator" is
  only visible when boost control is enabled.

## 4. VVT control

### 4.1 Mechanism

Four controllers at 200 Hz: #1 bank 1 intake, #2 bank 1 exhaust, #3 bank 2 intake, #4 bank 2 exhaust.
Intake cams share `vvtTable1` and `auxPid1_*`; exhaust cams share `vvtTable2` and `auxPid2_*`
[fw: controllers/actuators/vvt.cpp:29] [fw: controllers/actuators/vvt.cpp:270-277].

1. Enabled only if RPM > `vvtControlMinRpm` (default 600), CLT > `vvtControlMinClt`, and time since
   start > `vvtActivationDelayMs` (default 6000 ms) [fw: controllers/actuators/vvt.cpp:42-46]
   [fw: controllers/algo/defaults/default_base_engine.cpp:422] [fw: controllers/algo/engine_configuration.cpp:445].
2. Target: X = RPM, Y = fuelling load (MAP kPa in speed density) [fw: controllers/actuators/vvt.cpp:99-100].
3. Basic mode rest-zone: with normal direction, control turns on at target > 3 deg and off below 1 deg;
   inverted cam: on below -3, off above -1. Off means 0 % duty, not hold duty
   [fw: controllers/actuators/vvt.cpp:111-122] [fw: controllers/actuators/vvt.cpp:180-191].
4. Feedback: cam position must be updated within 1 s and the engine must have full phase sync;
   otherwise 0 % duty and PID reset [fw: controllers/trigger/trigger_central.cpp:77-80]
   [fw: controllers/trigger/trigger_central.cpp:492-498] [changelog: Unreleased].
5. Basic PID: output = "Hold Duty" (`auxPid1_offset`) + P + I + D, clamped to min/max (intake default
   10 to 90 %, P 2, I 0.005, hold 33 %) [fw: controllers/algo/engine_configuration.cpp:415-429].
   Exhaust PID has no P/I/hold defaults. Direction: `invertVvtControlIntake`/`invertVvtControlExhaust`
   "advance" = more duty makes the reading more positive [fw: controllers/actuators/vvt.cpp:135-140].
6. Advanced mode (`vvtAdvancedModeEnabled`, Unreleased): base duty from oil pressure curve and P from a
   distance-to-target curve; I and D from `auxPid1_iFactor`/`auxPid1_dFactor` (exhaust: `auxPid2_*`); no rest-zone; I-term bounds `vvtIntake_iTermMin` etc.
   [fw: controllers/actuators/vvt.cpp:147-167] [changelog: Unreleased].
7. Solenoid PWM at `vvtOutputFrequency` (default 300 Hz) [fw: controllers/algo/engine_configuration.cpp:422].

Measured position = `vvtOffsets1` .. `vvtOffsets4` minus the cam tooth angle after TDC, wrapped to +-360 deg
[fw: controllers/trigger/trigger_central.cpp:445-494]. Cam mode `vvtMode1` (intake) / `vvtMode2` (exhaust)
applies to both banks.

### 4.2 Setup and tuning

1. With VVT pins unset and the engine idling warm, set each of `vvtOffsets1` .. `vvtOffsets4` so "VVT: bank 1 intake" reads near 0 at the
   locked (rest) position. Sign follows the cam direction; check with the bench button.
2. Set pins; confirm direction with "Bench bank 1" in "VVT outputs and PID" (engine stopped).
3. Hold duty: find the duty that holds a mid target with I = 0. Then P, then a small I.
4. Fill the target tables; keep 0 where the cam should stay locked.

### 4.3 Log signatures and sync errors

| Label (`channel`) | Good | Bad |
| --- | --- | --- |
| "VVT: bank 1 intake" (`vvtPositionB1I`) vs "vvtTargets 1" (`vvtTargets1`) | Within 2 deg, steady | Hunting: P too high or hold duty wrong |
| "vvtStatus1_output", "vvtStatus1_iTerm" | Near hold duty | Pinned at max: wrong direction or no oil pressure |
| "VVT: signed target error" (`vvtDistance`) | Only in advanced mode, else 0 | |
| "Sync: total cams front counter" (`vvtCamCounter`), "VVT1I Sync: triggerCountersError" | Steady counts | Warning "No Camshaft Position Sensor signals" if under 60 cam events per 256 crank cycles [fw: controllers/trigger/trigger_central.cpp:1259-1268] |
| Warning "VVT sync position too close to trigger sync" | absent | Sync cam tooth within 7 deg of crank sync point; move the cam edge or the `vvtOffsets1` value [fw: controllers/trigger/trigger_central.cpp:479-486] |

PID status channels update only while control is active; stale values persist when it is off.

### 4.4 Flaws and wrong assumptions

- Target tables are absolute cam angle relative to the offset, not degrees of advance from a base.
- Basic mode: control starts when the target passes 3 deg (inverted: -3) and stops below 1 deg
  (inverted: above -1); between those points the previous state holds. Stopped means 0 % duty, not
  hold duty.
- Exhaust PID left at zero gains.
- `vvtControlMinClt`: no default found, so 0; VVT stays off below 0 deg C [assumed default 0].
- `vvtOffsets1` changed after the trigger is synced on the cam: also moves engine phase on the sync cam.

## 5. Cooling fans

Slow callback (20 Hz). Each fan: relay mode or PWM mode (`fan1PwmEnabled`, since August 2026).

Relay priority [fw: controllers/modules/fan_control/fan_control.cpp:51-99]:
1. Board forced on. 2. Off while cranking, while stopped (`disableFan1WhenStopped`), above
   `disableFan1AtSpeed` (hysteresis `disableFan1AtSpeedHysteresis`, default 5; invalid VSS clears it).
3. On if CLT invalid. 4. On for A/C pressure (`fan1AcMode` = Pressure). 5. On for A/C (`fan1AcMode` =
   Relay and A/C enabled). 6. On above `fanOnTemperature` (default 92 C). 7. Off below
   `fanOffTemperature` (88 C). 8. Else keep state. Fan 2 defaults 95/91 C
   [fw: controllers/modules/fan_control/fan_control.cpp:262-297].

PWM mode: demand from `fan1TempBins` -> `fan1PwmValues`; on/off temps ignored. Inhibit uses the first
curve value; CLT fault, A/C relay mode and board force use the last value. Duty = `fan1MinPwm` +
demand x (`fan1MaxPwm` - `fan1MinPwm`); soft start `fan1SoftStartSec` (default 2 s) on increases only
[fw: controllers/modules/fan_control/fan_control.cpp:163-232].

Ignition off: no fan after-run feature. The main relay holds only for `mainRelayDisableTime` and
fuel-trim saving [fw: controllers/actuators/main_relay.cpp:13-22].

Logs: "Fan1: On" (`fan1m_state`), "Fan1: radiatorFanStatus" (1 cranking, 2 engine stopped, 3 too fast,
5 CLT broken, 6 A/C, 7 hot, 8 cold, 9 previous, 12 A/C pressure)
[fw: controllers/modules/fan_control/fan_control.h:6-20], "Fan1: Above hot threshold", "Fan1: disabledBySpeed",
"Fan1: Fan speed target", "Fan1: PWM duty applied", "CLT" (`coolant`).

Flaws: on temp at or below off temp; on temp above the thermostat-plus-margin region (fan on after boiling);
`disableFan1WhenStopped` = yes on a car that heat-soaks at idle stop, or `disableFan1AtSpeed` set low
(these inhibits beat the hot-temperature rule, so the fan stays off even when CLT is high); PWM curve first value above 0
(fan never off); `fan1ExtraIdle` (default 2 %) in PWM mode: the idle adder reads the pin state, which
toggles with PWM, so the adder flickers [fw: controllers/actuators/idle_thread.cpp:182-187] [assumed effect].

## 6. A/C

Slow callback [fw: controllers/actuators/ac_control.cpp:25-111]. Compressor allowed only if:
RPM at least 500 (hard-coded), RPM under `maxAcRpm` (default 5000, deadband 200), CLT valid and under
`maxAcClt` (100 C, deadband 5), TPS1 under `maxAcTps` (75 %, deadband 5), A/C pressure (if a sensor is set)
valid and between `minAcPressure` and `maxAcPressure` (hysteresis `acPressureEnableHyst`), not disabled by
Lua, and the `acSwitch` input requests it [fw: controllers/algo/engine_configuration.cpp:450-452].
Relay `acRelayPin` turns on `acDelay` s (0 to 10 s) after all conditions hold.

Idle and alternator react to the switch (`acButtonState`), not the compressor:
`acIdleRpmTarget` (absolute idle RPM, since December 2023), `acIdleExtraOffset` (open-loop idle %), and
`acRelayAlternatorDutyAdder` [fw: controllers/actuators/idle_thread.cpp:46]
[fw: controllers/actuators/idle_thread.cpp:178-180] [fw: controllers/actuators/alternator_controller.cpp:60-63].
This gives the idle a head start during `acDelay`, but the bump stays even when a limit blocks the compressor.

Logs: "AC: switch", "AC: enabled", "AC: compressor on", "AC: engine too slow", "AC: engine too fast",
"AC: engine too hot", "AC: tps too high", "AC: no CLT", "AC: pressure too low", "AC: pressure too high",
"A/C pressure" (`acPressure`).

Likely firmware bug: `acLowRpmLimit` ("RPM low threshold" in A/C Settings, default 500) is not read by
the A/C logic; the 500 RPM limit is fixed [fw: controllers/actuators/ac_control.cpp:28]. Changing it does nothing.

## 7. Alternator

Runs at 200 Hz only if `alternatorControlPin` is set [fw: controllers/actuators/alternator_controller.cpp:26-38].
Enabled with `isAlternatorControlEnabled` and RPM above cranking RPM (`cranking_rpm`). Target from
`alternatorVoltageTargetTable` (4x4 volts, Y fuelling load, X RPM); plant = battery voltage; output =
A/C adder (switch on) + `alternatorControl_offset` + PID, clamped to `alternatorControl_minValue` ..
`alternatorControl_maxValue` (default 0 to 90 %), I-term `alternator_iTermMin`/`alternator_iTermMax`,
dt 5 ms. Disabled = 0 % duty [fw: controllers/actuators/alternator_controller.cpp:40-79]. PWM at
`alternatorPwmFrequency` (default 300 Hz). Default P 30 [fw: controllers/algo/defaults/default_base_engine.cpp:19-21].

Logs: "alternatorStatus_output", "alternatorStatus_error", "alternatorStatus_iTerm", "VBatt" (`VBatt`).
Wrong assumptions: the PID raises duty when voltage is low, so check whether your regulator charges more
with higher duty or lower; invert with `alternatorControlPinMode` if needed [assumed].

## 8. Main relay and fuel pump

Main relay (`mainRelayPin`): on with ignition voltage; held `mainRelayDisableTime` s (1 to 60, default 1)
after key-off, longer while fuel trim modules ask for delayed shutoff
[fw: controllers/actuators/main_relay.cpp:6-35]. Log "Main relay: On" (`mainRelayState`).

Fuel pump [fw: controllers/modules/fuel_pump/fuel_pump.cpp:125-145]: on for `startUpFuelPumpDuration` s
after ignition on (default 4 s) [fw: controllers/algo/defaults/default_base_engine.cpp:572], then while the
crank moved recently (gap under 0.1 to 2.4 s, depending on tooth count, unless `triggerEventsTimeoutMs`
is set) [fw: controllers/trigger/trigger_central.h:162-178]; off on any firmware error. `fuelPumpMode`:
"Single relay", "Dual relay" (`fuelPump2Pin` above `secondaryFpActivationRpm`, `secondaryFpActivationLoad`,
`secondaryFpActivationTps`, all three with hysteresis), "PWM pressure control" (target table + base duty +
PID on the low fuel pressure sensor, max duty while priming) [fw: controllers/modules/fuel_pump/fuel_pump.cpp:147-272].
Logs: "Fuel pump: isFuelPumpOn", "Fuel pump: pump PWM duty", "Fuel pump: pres feedback active".

Flaws: pump powered from a relay that the ECU main relay does not feed; prime 0 s (long crank on a
drained rail); a dual-relay threshold in TPS on a drive-by-wire car (uses TPS1, not pedal).

## 9. Wiki versus code

- [wiki: Electronic-Throttle-Body] lists the throttle rev limiter as not implemented; code has it
  (`etbRevLimitStart`) [fw: controllers/actuators/electronic_throttle.cpp:361-375].
- [wiki: Electronic-Throttle-Body-Configuration-Guide] places TPS autocalibration in the TPS window; in
  this firmware the button is in the Electronic Throttle Body dialog ("ETB 1 TPS sensor calibration").
- [wiki: VVT] still documents first-half single-tooth modes; they were merged into one single-tooth
  mode in October 2023, so re-check `vvtOffsets1` on old tunes [changelog: October 2023].
