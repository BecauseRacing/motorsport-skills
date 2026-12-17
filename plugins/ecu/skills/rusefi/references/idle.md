# rusEFI: idle control

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. The big picture
- 2. Hardware
- 3. Target RPM and the idle thresholds
- 4. Phases: when the ECU thinks it is idling
- 5. Open loop, in code order
- 6. Closed-loop air PID
- 7. Idle ignition timing
- 8. Idle VE
- 9. Interactions
- 10. Long-term idle trim (LTIT): learns but is not applied
- 11. Modeled flow idle (experimental)
- 12. Tuning procedure
- 13. Log diagnosis
- 14. Flaws to look for in a tune
- 15. What tuners from other ECUs get wrong
- 16. Wiki versus code

Scope: idle air hardware, how the idle controller decides the valve position, when it believes the
engine is idling, closed-loop air and timing control, idle VE, interaction with A/C, fans, DFCO and
fuel trims, a tuning procedure, and log diagnosis. Firmware 57e686f (Dec 2026). Paths under
`firmware/`. Throttle hardware, pedal map and ETB PID are in [airpath.md](airpath.md); the main VE
and timing tables are in [fuel.md](fuel.md) and [ignition.md](ignition.md).

## 1. The big picture

- One controller computes an **idle position in %** at 200 Hz (fast callback)
  [fw: controllers/actuators/idle_thread.cpp:549-557] [fw: controllers/core/main_loop.h:47].
  The same number goes to every idle actuator: solenoid duty, stepper steps, ETB idle adder,
  DC idle valve [fw: controllers/actuators/idle_hardware.cpp:52-101].
- Position = **open loop** (always) + **closed loop** (PID, only in the Idling phase and only when
  `idleMode` = "Open Loop + Closed Loop"), clamped to 0..100 % [fw: controllers/actuators/idle_thread.cpp:476-494].
- The open loop runs in every phase, including normal driving. There is no "hold last idle
  position" while driving: off idle the valve sits at open loop plus the dashpot adder.
- The PID works on **instant RPM**, not the averaged "RPM" channel [fw: controllers/actuators/idle_thread.cpp:551].
- Default `idleMode` is open loop only [fw: controllers/algo/engine_configuration.cpp:536]. A fresh
  tune has no closed loop until someone switches it on.
- "Idle position %" is a command, not airflow. For a solenoid it is PWM duty, for a stepper a share of
  `idleStepperTotalSteps`, for ETB a share of `etbIdleThrottleRange`. It is rarely linear in airflow.

TunerStudio: menu **Idle** > "Idle settings", "Idle hardware", "Idle Target RPM from CLT", "Idle
Position from CLT vs Idle Target RPM", "Idle After Start (Crank-to-Run) Taper vs CLT",
"Closed-loop Ignition idle timing", "Coasting Idle position", "Idle VE", "Idle Ignition advance".
The cranking valve curve is under the cranking menu as "Cranking Air Amount vs CLT".

## 2. Hardware

| Hardware | Settings ("Idle hardware" dialog) | Behaviour |
|---|---|---|
| PWM solenoid, 1 wire | `idle_solenoidPin`, `idle_solenoidFrequency` (default 300 Hz [fw: integration/rusefi_config.txt:217]), `idle_solenoidPinMode` | Duty = position %. Output is forced to 0 % when the engine is not turning, unless `keepIdleSolenoidWhenStopped` (since Aug 2026, holds the cranking value for up to 60 s) [fw: controllers/actuators/idle_hardware.cpp:70-85] [fw: controllers/actuators/idle_hardware.h:22] |
| Double solenoid (Subaru/BMW style rotary) | `isDoubleSolenoidIdle`, `secondSolenoidPin` | Open = 1 % + 98 % x pos, close = 1 % + 98 % x (1 - pos). Missing second pin is a critical error [fw: controllers/actuators/idle_hardware.cpp:88-99] [fw: controllers/actuators/idle_hardware.cpp:130-133] |
| Stepper via step/dir driver | `useStepperIdle`, `idle_stepperStepPin`, `idle_stepperDirectionPin`, `stepperEnablePin` | Target steps = pos % x `idleStepperTotalSteps` (default 200) [fw: controllers/actuators/idle_hardware.cpp:65] |
| Stepper via two H-bridges / 4 push-pull pins | `useHbridgesToDriveIdleStepper`, `stepperDcIo1_*`, or `useRawOutputToDriveIdleStepper`, `stepper_raw_output1..4` | Same, `stepperNumMicroSteps` for micro-stepping |
| ETB used as idle valve (normal drive-by-wire) | `etbIdleThrottleRange` (default 15 %) | Idle % compresses the pedal map: ETB target = idle + pedalTarget x (100 - idle)/100, idle = pos % x range/100 [fw: controllers/actuators/electronic_throttle.cpp:327-334] [fw: controllers/actuators/electronic_throttle.cpp:882] |
| DC motor idle valve (VW mini-ETB, late 90s German) | `etbFunctions1`/`etbFunctions2` = "Idle Valve", `idlePositionChannel` | ETB PID drives it to the idle % directly, feedback from "Idle: Position sensor" [fw: controllers/actuators/electronic_throttle.cpp:276-283] |

Stepper notes:
- On start it parks by retracting `idleStepperTotalSteps` x (1 + `stepperParkingExtraSteps`/100) steps.
  `stepperForceParkingEveryRestart` defaults to yes [fw: hw_layer/stepper.cpp:89-107]
  [fw: controllers/algo/defaults/default_base_engine.cpp:555].
- `idleStepperReactionTime` (ms per step, default 3) sets the slew rate: 200 steps take about 0.6 s. A
  slow stepper limits how fast any PID can act; tune gains for that.
- Wrong total steps scales every table; a valve that misses steps drifts. "Idle: Stepper target
  position" `idleStepperTargetPosition` shows commanded steps.

Changing stepper pins or type needs an ECU restart; solenoid settings apply on burn
[fw: controllers/actuators/idle_hardware.cpp:103-119].

## 3. Target RPM and the idle thresholds

| Quantity | Formula | Log |
|---|---|---|
| Base target | `cltIdleRpm` vs `cltIdleRpmBins` (16 points, 20 RPM resolution) | "Idle: Target RPM base" `targetRpmByClt` |
| A/C target | `acIdleRpmTarget` while A/C **switch** is on, else 0 | "Idle: Target A/C RPM" `targetRpmAc` |
| Closed-loop target | max(base, A/C) [+ return ramp] | "Idle: Target RPM" `idleTarget` |
| Entry threshold | target + `idlePidRpmUpperLimit` | "Idle: Entry threshold" `idleEntryRpm` |
| Exit threshold | target + 1.5 x `idlePidRpmUpperLimit` | "Idle: Exit threshold" `idleExitRpm` |

[fw: controllers/actuators/idle_thread.cpp:37-69]

- `acIdleRpmTarget` is an **absolute floor**, not an addition (changed December 2023)
  [changelog: December 2023]. With target 1100 cold and `acIdleRpmTarget` 900, A/C changes nothing.
- Entry/exit use the target **before** the return ramp. Defaults: `idlePidRpmUpperLimit` 300,
  `idlePidRpmDeadZone` 50 [fw: controllers/actuators/idle_thread_io.cpp:131-134]. Default target curve
  1350 RPM at -30 C to 900 at 90-100 C, 1100 at 120 C [fw: controllers/algo/engine_configuration.cpp:267-270].
- Return ramp (`idleReturnTargetRamp`, **off by default**; `idleReturnTargetRampDuration`, default 3 s;
  both fields visible only with `idleMode` = closed loop): on entering Idling the target starts at the
  current RPM (between the normal target and target + upper limit) and falls linearly to the normal target [fw: controllers/actuators/idle_thread.cpp:55-63] [fw: controllers/actuators/idle_thread.cpp:455-469].
- Lua setIdleRpm(x) overwrites the whole `cltIdleRpm` curve in the configuration
  [fw: controllers/lua/lua_hooks.cpp:892-896]. A burn after that saves the flat curve.

## 4. Phases: when the ECU thinks it is idling

Evaluated top to bottom each tick; first match wins [fw: controllers/actuators/idle_thread.cpp:82-139].

| # | Condition | Phase | Closed loop |
|---|---|---|---|
| 1 | RPM calculator not "running" (below `cranking_rpm`, default 550 [fw: controllers/algo/defaults/default_cranking.cpp:7]) | Cranking | off |
| 2 | Driver throttle intent invalid | Running ("Idle: badTps") | off |
| 3 | Driver throttle intent > `idlePidDeactivationTpsThreshold` (default 5 %) | Running | off |
| 4 | RPM latched "coasting" (set above exit, cleared below entry), not in taper, clutch not down | Coasting | off |
| 5 | `maxIdleVss` > 0, speed > it, clutch not down | Running ("Idle: looksLikeRunning") | off |
| 6 | Crank-to-run taper not finished | CrankToIdleTaper | off |
| 7 | otherwise | Idling | on |

- "Driver throttle intent" is the **pedal** on drive-by-wire and TPS on cable throttle. TPS/pedal
  must read 0 % at rest or the PID loses gain (section 6).
- A configured clutch-down input (`clutchDownPin`, or Lua setClutchDownState()) skips both Coasting
  and the speed gate: clutch in at 3000 RPM, closed throttle, is Idling and the PID pulls the valve
  toward its minimum [fw: controllers/actuators/idle_thread.cpp:100-123] [fw: controllers/algo/engine.cpp:236-244].
- `maxIdleVss` defaults to 0 = closed loop at any speed. On a manual car rolling in gear with
  throttle closed and RPM between entry and exit, the PID runs and fights engine load.
- "Idle: idling" `isIdling` is true in Idling and CrankToIdleTaper. "Idle: Closed loop active"
  `isIdleClosedLoop` only in Idling with auto mode. "Idle: coasting" `isIdleCoasting` in Coasting.
- Other modules read this phase: idle VE and idle timing (Idling, plus taper if
  `useSeparateIdleTablesForCrankingTaper`) [fw: controllers/actuators/idle_thread.h:92-94], and the
  engine state machine (suppresses accel/decel states while Idling)
  [fw: controllers/modules/engine_state_machine/engine_state_machine.cpp:205-216].

## 5. Open loop, in code order

### Cranking and after-start
1. Cranking: position = `cltCrankingCorr` vs `cltCrankingCorrBins` (8 points, default 50 % flat)
   [fw: controllers/actuators/idle_thread.cpp:154-156] [fw: controllers/algo/defaults/default_cranking.cpp:17].
2. After start: taper fraction = cycles since start / `afterCrankingIACtaperDuration` (vs CLT, 6
   points, default 200 cycles) [fw: controllers/actuators/idle_thread.cpp:146-149]
   [fw: controllers/algo/defaults/default_cranking.cpp:19]. The counter counts engine cycles from
   first sync and includes cranking [fw: controllers/engine_cycle/rpm_calculator.cpp:217-220].
3. Output = linear blend from cranking position to running open loop as fraction goes 0 to 1
   [fw: controllers/actuators/idle_thread.cpp:271]. The PID stays off until the taper ends.

There is no separate "after-start adder" table: extra air after start comes only from the cranking
value blending out. A cranking value far above running position gives a long flare.

### Running open loop (all running phases)
Sum, then clamp 0..100 [fw: controllers/actuators/idle_thread.cpp:169-233]:

| Term | Setting (dialog) | Note |
|---|---|---|
| Base | `cltIdleCorrTable` 8 CLT x 2 rows ("Idle Position from CLT vs Idle Target RPM") | Row axis `rpmIdleCorrBins` is the closed-loop **target RPM** (including A/C floor and return ramp), not actual RPM [fw: controllers/actuators/idle_thread.cpp:441-442]. Defaults: rows about 600-700 and 7000, values 75 % cold to 50 % hot [fw: controllers/algo/engine_configuration.cpp:365-371] |
| A/C | `acIdleExtraOffset` ("Open Loop Idle" > "A/C adder") | Only in Idling/taper, on A/C switch, not compressor |
| Fans | `fan1ExtraIdle`, `fan2ExtraIdle` (default 2 % each [fw: controllers/algo/defaults/default_base_engine.cpp:380-381]) | Only if `fanPin`/`fan2Pin` assigned and the output is on |
| Lua | setIdleAdd(x) | "Idle: Lua Adder" `luaAdd` |
| Park/Neutral | `idleParkNeutralOffset` (since Sep 2026, signed) | Only when Lua calls setParkNeutral(true) |
| Anti-lag | `ALSIdleAdd` | Only while ALS active |
| Dashpot | `iacByTpsTaper` (default 2 %), `iacByTpsHoldTime`, `iacByTpsDecayTime` ("Extra Idle Features") | Adder = iacByTpsTaper x min(TPS, threshold)/threshold. After release, TPS used is held at the threshold for hold time, then decays to the real TPS over decay time [fw: controllers/actuators/idle_thread.cpp:198-221]. With both times 0 it vanishes instantly |
| RPM taper | `airByRpmTaper` (no dialog) | See bug below |

Coasting override: if `useIacTableForCoasting` and phase is Coasting, the result is the
`iacCoasting` curve vs actual RPM (+ A/C adder) and everything above is skipped
[fw: controllers/actuators/idle_thread.cpp:252-265].

## 6. Closed-loop air PID

Active only in Idling with `idleMode` = "Open Loop + Closed Loop" and valid throttle intent
[fw: controllers/actuators/idle_thread.cpp:479-492]. Per tick [fw: controllers/actuators/idle_thread.cpp:318-406]:

1. Leaving Idling sets output 0 and flags a reset. On re-entry the PID is **always reset** (I-term
   cleared, despite a comment saying positive I is kept) [fw: controllers/actuators/idle_thread.cpp:321-330].
2. Dead zone: if |RPM - target| <= `idlePidRpmDeadZone`, hold the last output and do not integrate.
   Ignored for 0.5 s after an A/C switch change [fw: controllers/actuators/idle_thread.cpp:351-358].
3. Error x (1 + `pidExtraForLowRpm`/100) when RPM is below target.
4. After every reset the error gain ramps 0 to 1 over a fixed 1 s [fw: controllers/actuators/idle_thread.cpp:374-378].
   For the first second after entering idle, the open loop alone holds the engine.
5. PID (industrial form, dt 5 ms): output = P x err + I + D, clamped to `idleRpmPid_minValue` /
   `idleRpmPid_maxValue`; I clamped to `idlerpmpid_iTermMin`/`idlerpmpid_iTermMax`
   [fw: util/math/efi_pid.cpp:277-303]. Units: P in % per RPM; I in % per RPM per second.
6. Optional multiplier `iacPidMultTable` (8x8, load x RPM) if `useIacPidMultTable`. Values above 1.0
   act as 1.0 because of a clamp, although the table allows 0..10 [fw: controllers/actuators/idle_thread.cpp:387-396].
7. Output scaled down linearly by throttle intent: full at 0 %, zero at the TPS threshold
   [fw: controllers/actuators/idle_thread.cpp:402]. A pedal reading 2.5 % with threshold 5 halves the PID.

Effective defaults: P 0.05, I 0.002, D 0, output and I-term limits -20..+20 %
[fw: controllers/algo/engine_configuration.cpp:521-525]
[fw: controllers/actuators/idle_thread_io.cpp:119-120]. `idleRpmPid_offset` is forced to 0 at start
[fw: controllers/actuators/idle_thread_io.cpp:140]. `useCicPidForIdle` ("Cic") has **no output
clamp** [fw: util/math/efi_pid.cpp:247-249]; it has no dialog; leave it on "Industrial".
`idle_antiwindupFreq` and `idle_derivativeFilterLoss` (no dialog) tune the industrial PID's
anti-windup and D filter; leave them at 0 unless you know why.

## 7. Idle ignition timing

Two independent features, both added on top of the main timing:

| Feature | Settings | Behaviour |
|---|---|---|
| Idle advance curve | `useSeparateAdvanceForIdle`, `idleAdvance` vs `idleAdvanceBins` (8, RPM), `useIdleAdvanceWhileCoasting` | Replaces main table advance in Idling (and taper if `useSeparateIdleTablesForCrankingTaper`, and Coasting if enabled). Full idle curve below threshold/2, linear blend to the main table at the TPS threshold [fw: controllers/algo/ignition/ignition_state.cpp:115-129] |
| Timing PID | `useIdleTimingPidControl`, `idleTimingPid_pFactor` (default 0.1 deg/RPM), `idleTimingPid_iFactor`, `idleTimingPid_dFactor`, `idleTimingPid_minValue`/`idleTimingPid_maxValue` (-10/+10), `idleTimingSoftEntryTime` ("Closed-loop Ignition idle timing") | Only in Idling, on instant RPM, reset outside it. RPM below target = advance [fw: controllers/actuators/idle_thread.cpp:285-308] [fw: controllers/actuators/idle_thread_io.cpp:122-129] |

- The timing PID has **no dead zone** in this firmware (the old one from December 2022 is gone; no
  such setting in the .ini). Small hunting from a high P shows as timing that never settles.
- Timing PID output: "Idle: Timing adjustment" `timingPidCorrection`, added in the corrections step
  with IAT/CLT corrections [fw: controllers/algo/ignition/ignition_state.cpp:214].
- Soft entry is computed once per ECU power-up, from the first idle entry after boot
  [fw: controllers/actuators/idle_thread.cpp:132-135]. It does not repeat on each return to idle.
- A flat idle advance curve wastes the stabiliser: give it more advance below target and less above
  (e.g. 20 deg at target-200, 12 deg at target, 8 deg at target+300) [assumed; confirm on the engine].

## 8. Idle VE

`useSeparateVeForIdle`, `idleVeTable` 4x4 (`idleVeRpmBins` x `idleVeLoadBins`), load axis
`idleVeOverrideMode` (None = same as main VE, MAP, TPS). Used in Idling (and taper with
`useSeparateIdleTablesForCrankingTaper`); full below threshold/2, blend to main VE at the threshold
[fw: controllers/algo/airmass/airmass.cpp:70-89]. Since August 2026 the blend uses the pedal on DBW
[changelog: August 2026]. More in [fuel.md](fuel.md).

## 9. Interactions

| With | What happens | Watch for |
|---|---|---|
| A/C | Target and `acIdleExtraOffset` follow the A/C **switch** at once; compressor relay waits `acDelay` [fw: controllers/actuators/ac_control.cpp:102-107]. Bump stays even if a limit blocks the compressor | `acDelay` 0 = load and air arrive together = dip. Set 0.3..0.5 s [assumed] |
| Fans | Fixed open-loop adder when the fan output is on | Dip each time the fan turns on with no adder; PWM fans: adder flickers (see [airpath.md](airpath.md)) |
| DFCO | Independent of idle phase. Cuts when TPS < `coastingFuelCutTps` and RPM > `coastingFuelCutRpmHigh`, resumes below `coastingFuelCutRpmLow` [fw: controllers/algo/fuel/dfco.cpp:51-66] | `coastingFuelCutRpmLow` below idle exit + margin makes fuel return too late = dip/stall. Keep it at least 300 RPM above the warm target [assumed] |
| STFT | Idle region is RPM < `stft_maxIdleRegionRpm` (default 1000), or the state machine's Idle state if `stateBasedStft` [fw: controllers/math/closed_loop_fuel.cpp:24-50] [fw: controllers/algo/defaults/default_fuel.cpp:209] | A fast idle STFT and a fast idle PID can chase each other; slow one down |
| Engine state machine | Uses the idle phase; no accel/decel states while Idling | |
| Rotational idle | Separate spark-cut feature ("Rotational Idle" dialog), not part of this controller | |

## 10. Long-term idle trim (LTIT): learns but is not applied

`ltitEnabled` and the `ltit*` settings (no dialog) make the ECU learn a per-CLT multiplier from the
idle I-term and write it to `ltitTable` a few seconds after ignition off
[fw: controllers/math/closed_loop_idle.cpp:103-253]. In this build no code calls the function that
would apply it (the apply function is used only by unit tests), so it changes nothing except causing a
configuration flash write at key-off [fw: controllers/math/closed_loop_idle.cpp:67-77]. Keep it off.

## 11. Modeled flow idle (experimental)

`modeledFlowIdle` (in a developer dialog with `idleMaximumAirmass`): position % becomes a share of
`idleMaximumAirmass`; a 20 Hz high-pass part goes to timing via `airmassToTimingBins`/`Values`, the rest
to valve position via the `idleFlowEstimateFlow`/`Position` curve. Forces closed loop, skips the
after-start taper [fw: controllers/actuators/idle_thread.cpp:428-532]. Do not use for a base tune.

## 12. Tuning procedure

Prerequisites: trigger, fuel and ignition basics done; TPS/pedal read 0.0 % closed; CLT correct;
warm engine, no vacuum leak; timing at idle checked with a light.

1. **Hardware check** (engine off, key on): command positions with the bench test / "idlebench", hear or
   see the valve move. Stepper: confirm direction (the firmware parks by retracting [fw: hw_layer/stepper.cpp:99-107]; check on the bench that this is the closed end for your valve [assumed]) and total steps.
2. **Target curve**: `cltIdleRpm`, e.g. 1300-1400 cold to OEM spec hot [assumed].
3. **Open loop first**, `idleMode` = "Open Loop". Set `rpmIdleCorrBins` to bracket your targets
   (e.g. 800 and 1300) so both rows matter. Warm engine, no loads: adjust the hot cells of
   `cltIdleCorrTable` until RPM sits at target. Repeat on cold starts as the engine warms, cell by
   cell. Aim for open loop within 50 RPM of target everywhere [assumed].
4. **Loads**: A/C on, fan forced on, P/N vs D: set `acIdleExtraOffset`, `fan1ExtraIdle`,
   `idleParkNeutralOffset` so RPM barely moves.
5. **Cranking and after-start**: `cltCrankingCorr` a few % above the running value at the same CLT;
   `afterCrankingIACtaperDuration` so the flare decays in 2-5 s [assumed]. Too much = flare then
   dip when the PID engages; too little = stall 1-2 s after start.
6. **Return to idle**: `iacByTpsTaper` + hold/decay, or `useIacTableForCoasting` + `iacCoasting`,
   so RPM falls to target without dipping. Remember the PID has near zero gain for 1 s after entry.
7. **Closed loop**: `idleMode` = "Open Loop + Closed Loop". Start from the defaults (P 0.05, I 0.002, D 0)
   or lower, limits -10..+10, and change one gain at a time [assumed]. Raise P until RPM overshoots after a load step, then back off
   30 %. Add I until a steady offset disappears within 2-3 s. Keep `idlePidRpmDeadZone` 25-50.
8. **Idle timing**: `useSeparateAdvanceForIdle` with a sloped curve, or `useIdleTimingPidControl`
   with P 0.03-0.1, I 0, limits -5..+8 [assumed]. Timing reacts in one cycle; air takes hundreds of ms.
9. **Idle VE** last, with timing stable, so STFT reads near 0 at idle.
10. **Verify**: cold start log, warm start, A/C cycling, fan cycling, coast-downs in gear and in neutral.

## 13. Log diagnosis

Log at least: "RPM", "Idle: Target RPM", "Idle: Position", "Idle: base value", "Idle: Closed loop",
"idleStatus_pTerm", "idleStatus_iTerm", "idleStatus_error", "Idle: Closed loop active",
"Idle: coasting", "Idle: dead zone", "Idle: iacByTpsTaper portion", "Idle: Timing adjustment",
"Throttle pedal position" or "TPS", "CLT", "AC: switch", "Fan1: On", "dfcoActive", "Lambda",
"STFT: Bank 1", "Ignition: Timing: ignition".

| Symptom in log | Likely cause | Setting |
|---|---|---|
| **Hunting**: RPM oscillates ±50-200 RPM, 0.5-2 s period, "Idle: Closed loop" swings in phase | P or I too high for valve speed; timing PID P too high | Lower `idleRpmPid_pFactor`/`idleRpmPid_iFactor`; `idleTimingPid_pFactor`; raise `idlePidRpmDeadZone`; slow stepper needs lower gains |
| Hunting slowly (5-20 s) with "STFT: Bank 1" swinging opposite | STFT and idle PID fighting, or VE wrong at idle | Fix `idleVeTable`; slow STFT idle region |
| Hunting only with timing PID on, "Idle: Timing adjustment" saw-tooth | Timing PID has no dead zone | Lower timing P, or use the idle advance curve instead |
| **Hanging**: RPM stays 200-500 above target after lift, "Idle: coasting" = 1, "Idle: Closed loop active" = 0 | RPM never drops below entry threshold, so the PID never engages | Lower open loop/`iacCoasting`/dashpot; check vacuum leak; check `idlePidRpmUpperLimit` |
| Hanging with "Idle: Closed loop active" = 0 and pedal/TPS a few % | Throttle intent above `idlePidDeactivationTpsThreshold` | Recalibrate TPS/pedal zero |
| Hanging with closed loop on but "Idle: Closed loop" at min limit | Too much base air or air leak | Reduce `cltIdleCorrTable`; widen `idleRpmPid_minValue` only after fixing air |
| **Dipping** on return to idle, undershoot within 1 s of entering Idling | Open loop too low; PID has near zero gain for 1 s | Raise dashpot (`iacByTpsTaper`, hold/decay) or `iacCoasting`; idle advance curve |
| Dip as "dfcoActive" goes 1 to 0 near idle | Fuel resumes too late | Raise `coastingFuelCutRpmLow` |
| Dip when "AC: switch" or "Fan1: On" goes 1 | Adder too small, `acDelay` 0 | `acIdleExtraOffset`, `fan1ExtraIdle`, `acDelay` |
| Slow sag 1-3 s after start, closed loop off, "Idle: looksLikeCrankToIdle" = 1 | Cranking value too low or taper too short | `cltCrankingCorr`, `afterCrankingIACtaperDuration` |
| **Stalling** at stop with clutch in | Clutch-down skips coasting, PID driven to min at high RPM | Larger `idleRpmPid_minValue` (less negative), more open loop, `pidExtraForLowRpm` |
| Stall on tip-out with "Lambda" lean spike | Not idle air: decel fuel or wall wetting | See [fuel.md](fuel.md) |
| "Idle: Position" pinned at 0 or 100 | Saturated: base table wrong or `etbIdleThrottleRange` too small | Fix open loop / range |
| "Idle: badTps" = 1 | Throttle intent invalid; open loop only | Sensor fault, see [airpath.md](airpath.md) |

Read "idleStatus_iTerm" at steady warm idle: it is the open-loop error. Move that amount into
`cltIdleCorrTable` at the current CLT so I sits near 0. A large I at every temperature means the base
table is wrong, not the PID.

## 14. Flaws to look for in a tune

- `idleMode` still "Open Loop" on a finished tune (factory default) with no reason.
- `rpmIdleCorrBins` left at default (about 600-700 and 7000): the second row is never used.
- `cltIdleCorrTable` still 75 → 50 % default: far too open for most solenoids.
- `airByRpmTaper` non-zero (old tune): because of how the code interpolates it acts as a constant
  adder at any RPM above `idlePidRpmUpperLimit` (always, when running), not a taper
  [fw: controllers/actuators/idle_thread.cpp:223-229]. Set it to 0 and move the value to the base table.
- `iacPidMultTable` values above 1.0: no effect.
- `useCicPidForIdle` = "Cic": no output limits.
- `idlePidDeactivationTpsThreshold` lower than the throttle's rest reading, or above 10 %.
- `idlePidRpmUpperLimit` < 100 (phase flips constantly between Idling and Coasting) or > 500 (PID runs during coasting).
- `acIdleRpmTarget` set as if it were an RPM addition (e.g. 100-200).
- `iacByTpsTaper` large with hold/decay 0: adder disappears instantly, dip after lift.
- `ltitEnabled` = yes: learns, never applied (section 10).
- Timing PID limits wider than ±10 deg, or idle advance curve flat.
- `coastingFuelCutRpmLow` within 200 RPM of the warm idle exit threshold.
- `maxIdleVss` 0 on a car with VSS where creeping in gear with closed throttle is common.

## 15. What tuners from other ECUs get wrong

- Expecting the PID to catch the return to idle: it starts from zero, at zero gain, ramping over 1 s.
- Treating the open-loop table as RPM-based: its second axis is target RPM.
- Expecting an after-start adder table: only the cranking value blending out.
- Expecting A/C target as "+RPM": it is an absolute target.
- Assuming idle detection uses TPS on DBW: it uses the pedal.
- Assuming the valve holds its idle position while driving: it runs open loop + dashpot adder.

## 16. Wiki versus code

The wiki page [wiki: Idle-Control] (edited Oct 2026) describes features that **do not exist** in
firmware 57e686f: "A/C RPM addition" as an adder, "A/C Idle Air vs Pressure", "External Idle Air
Requests", "Use cranking air curve", "Cranking RPM Flare vs CLT", hold curves, "Fixed ETB target
during cranking", "Off-idle RPM Addition", "Clutch/neutral speed-gate override", and says the return
ramp has no effect. None of these is in `rusefi_uaefi.ini` of this build. Follow the code and this
file; ask the user which firmware they run before using any of those names.
