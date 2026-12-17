# MaxxECU: control logic, priorities and the tune life cycle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- 1. What the vendor documents about order
- 2. Power-up, key-off and power hold
- 3. Cranking to running
- 4. Sync states
- 5. Enable conditions, function by function
- 6. Several cuts at once
- 7. Who sets the ignition angle
- 8. Who moves the throttle, the boost and the idle air
- 9. When a sensor fails
- 10. Tables: interpolation, edges, axes, 4D, resolution
- 11. Tune selector and boost selector
- 12. MTune and the ECU: live writes, restarts, read and write
- 13. Partial loads, compare, backup, firmware changes
- 14. Flaws to look for

What the ECU does and in which order, as far as the vendor says, and how a tune moves between
MTune, a file and the ECU. Subject detail: [fuel.md](fuel.md), [ignition.md](ignition.md),
[trigger.md](trigger.md), [idle.md](idle.md), [airpath.md](airpath.md), [protection.md](protection.md),
[motorsport.md](motorsport.md), [tables.md](tables.md), [firmware-versions.md](firmware-versions.md).
The working order on a car is in [tuning-workflow.md](tuning-workflow.md).

## 1. What the vendor documents about order

The help describes each function on its own page. It has no page on task scheduling, on the
order of corrections, or on arbitration between functions that act on the same output. What exists:

- The fuel formula and a partial order of fuel steps ([fuel.md](fuel.md) section 1).
- Reason channels that say which functions are acting now: Fuel cut reason [584], Ignition cut reason
  [585], Retard reason [590], all bit fields, so several can be on together
  [mtune: ecuRealtimeDataDefinitions.xml] [help: mtune-engine_cut_and_retard_reasons].
- Single statements of precedence in release notes and on function pages (section 6).
- Engine control has priority over Lua; Lua and the ECU logger run in a low-priority loop
  [help: advanced-lua_user_scripts, settings-configuration-ecu_logging_settings].

Not documented, so not stated here as fact: the order in which the ignition corrections add up, how
the percent fuel corrections combine (add or multiply), how two cut percentages combine, the order
of throttle target modifiers, and table edge behaviour for the main tables. Where this file gives a
rule for those it says [assumed]. The way to settle each on a car is to log the reason channels and the
per-function channels listed in sections 6 to 8.

## 2. Power-up, key-off and power hold

What happens at power-on, in no documented order:

| Event | Detail | Source |
| --- | --- | --- |
| BARO sampled | Internal MAP read once at power-on (V1: own BARO sensor), Baro pressure [95] kPa abs. AIN "BARO-sensor" replaces sampling; "map-sensor" makes internal MAP the BARO; "map-sensor, with BARO sampling" takes both from the external sensor | [help: advanced-realtime_data, settings-analog_inputs] |
| MAP plausibility | MAP at or below 40 kPa with the engine off at power-on sets code 29. Checked only then | [help: information-error_codes-29] |
| Fuel pump prime | `Pump Prime Time`, default 3 s | [help: settings-fuel-fuel_prime] [mtune: default.MaxxECU-save] |
| Idle stepper homing | Homes at power-on when no power hold is set up; with power hold it homes at power-off and goes straight to position at the next power-on | [help: output_functions-idle_stepper_x_5_or_6_wire] |
| Wideband heater | Starts at ECU power-on (readings in 10-15 s), during cranking, or a set time after start; error detection starts with it | [help: settings-inputs-lambda_sensor] |
| Sensor errors | CLT, IAT and TPS errors are delayed at start-up so that they do not fire spuriously (1.136) | [help: software_releases-1_136] |
| ECU log | Logging mode "Always on" starts a new file each time the ECU resets | [help: settings-configuration-ecu_logging_settings] |
| Counters | ECU on time [124] restarts at each power-up; Engine runtime [69] at each engine start | [help: advanced-realtime_data] |

- BARO is held from power-on: on a hill climb the ECU keeps the start value; the help says fit an
  external sensor [help: settings-analog_inputs, settings-fuel-fuel_baro_trim]. Lowest internal BARO
  30 kPa since 1.157 (was 40) [help: software_releases-1_157].
- If the ECU resets with the engine turning (supply dip), it samples MAP under vacuum; what the
  firmware does then is not documented, BARO [95] in the log shows it. BARO feeds the baro trim, boost
  targets "above current baro", baro corrected boost activation and the fuel pressure modes
  [help: settings-boost_control-closed_loop_targets, settings-boost_control-closed_loop_pid,
  settings-fuel-pressure_sensor]. The help's example for baro corrected activation (120 kPa, BARO 95,
  gives 115) does not follow its own "subtract BARO" rule; log Boost Stage [281] to see where it starts.
- Power-up bugs fixed: BARO not sampled (1.136), BARO sampling improved (1.155), digital input
  functions briefly active at start (1.157 to 1.159); more in [firmware-versions.md](firmware-versions.md)
  [help: software_releases-1_136, software_releases-1_155, software_releases-1_159].

Key-off and power hold [help: output_functions-ecu_power_hold_relay, input_functions-ignition_key]:
- Needs an output set as "ECU power hold relay" (low-side GPO or INJ only) and a digital input set as
  "Ignition key". GEN2 TRACK and RACE can use the 12V 2 or 12V 3 supply pin as the key input
  [help: settings-inputs-ecu_supply].
- Key off: the engine stops at once by fuel and ignition cut. The relay is held for the additional
  time (fixed value or table, 4D allowed), for fans and stepper homing, then released.
- "Abort power hold by throttle": more than 90% pedal after the engine stops ends the hold.
- Without a power hold, the ECU dies with the key and nothing runs after it.

## 3. Cranking to running

The switch point is "Engine Max Crank RPM" (`Engine Crank RPM`, 100 to 4500 rpm, default 300). Below
it the ECU is cranking; above it the engine counts as running and the crank fuel table hands over to
the normal fuel model [help: settings-configuration-engine_settings] [mtune: ecuSettingsDefinitions.xml,
default.MaxxECU-save]. What happens if RPM falls back under it while running (a stall, a big cut) is
not documented.

| Phase | Fuel | Ignition | Idle air | Source |
| --- | --- | --- | --- | --- |
| First trigger edge / sync | Prime pulse, on first trigger signal or on sync (`Primepulse Enable`) | | | [help: settings-fuel-fuel_prime] |
| Cranking | `Fuel Crank Table`, % of normal fuel vs CLT | `Ign Crank Angle` or `Ign CrankAngle Table`; retard reason 4096 Crank | `Idle Crank Duty` (default 90%) | [help: settings-fuel-fuel_start_warmup_ase, settings-ignition-ignition_settings, settings-idle_control-settings] |
| Just above crank RPM | Crank fuel held for `Fuel Startup Hold Time`, then ramped out (1.154; ramps down to normal fuel since 1.160) | Main table and corrections | Crank duty held for `Idle Afterstart Hold Time`, then moved to the open loop table (blended when the hold is over 1 s) | [help: software_releases-1_154, software_releases-1_160] [mtune: helpDef.eng.xml] |
| After start | ASE table (% vs run time and CLT), forced to 0 after 300 s | | Afterstart duty (fixed or table) | [help: settings-fuel-fuel_start_warmup_ase] |
| Warm-up | Warm-up table (% vs CLT) | CLT and IAT corrections | Open loop table vs CLT, then closed loop when its conditions hold | [help: settings-fuel-fuel_start_warmup_ase, settings-idle_control-settings] |
| Closed loop lambda | Allowed after `Lambdareg MinRuntime` (default 15 s) and `Lambdareg MinCLT` | | | [help: settings-fuel-lambda_control] [mtune: default.MaxxECU-save] |

- Cranking fuel shows in Total fuel trim since 1.143 [help: software_releases-1_143].
- Flood clear is a fuel cut since 1.157; its trigger condition is not documented
  [help: software_releases-1_157].
- The input "Stop engine / prevent start" stops a running engine or blocks a start; the help warns to
  keep its conditions off during cranking [help: input_functions-stop_engine_or_prevent_start].
  CTRL+K in MTune stops the engine [help: mtune-keyboard_shortcuts]. Reason bit 4096 in [584]/[585] is
  "Commanded Engine Stop" [mtune: ecuRealtimeDataDefinitions.xml].

## 4. Sync states

- In Sync [38] = 0: no injection, no spark. Lost sync count [39], Last sync error [40], Sync
  without cam [497] [help: solutions_and_faq-trigger_problems] [mtune: ecuRealtimeDataDefinitions.xml].
- Missing-tooth crank with cam: at the first tooth after the gap, the ECU checks for a cam match in the
  last 360 degrees; with it, tooth 0 is set and fuel, dwell and spark start. After sync the cam is
  ignored until crank sync is lost. An even-tooth crank needs the cam match all the time
  [help: settings-inputs-triggers]. Most patterns have one sync point per 720 degrees: up to two
  turns before the first spark.
- Unsynchronized start (missing-tooth crank only): wasted spark and 360-degree fuel until the cam is
  seen, then sequential. No cam within the window: "stops if cam is missing" stops the engine with
  error 39; "keeps running" runs on in wasted spark and 360 fuel, with no VVT and no knock control
  [help: settings-inputs-triggers, information-error_codes-39]. The window was 3 s and is 6 s since 1.144
  [help: software_releases-1_144]; the trigger page and the error 39 page still say 3 s. "Keeps running"
  exists since 1.145 [help: software_releases-1_145]; the error 39 page, older, still says running on
  without cam is not allowed. In 360 fuel the injector duty runs out earlier than in sequential, and wrong
  dead times change the fuel delivered. Not supported with MAP sync. The vendor asks for a proven
  sequential start before enabling it [help: settings-inputs-triggers, information-error_codes-39].
- Sequential fuel or coil-on-plug with a crank sensor only: error 21 stops the misconfigured function
  and the engine never starts [help: information-error_codes-21].
- MAP sync (ITB, V-twin) syncs only at start and cannot resync while running
  [help: trigger_system-map_sensor_as_sync_on_itb].
- Error 32 (trigger timeout) at every engine stop is normal ([error-codes.md](error-codes.md)).
  Details and the fault table: [trigger.md](trigger.md).

## 5. Enable conditions, function by function

Every function below needs its own enable and all of its gates; settings and pages are in the linked
files. A gate not met means the function does nothing and sets no reason bit [assumed].

| Function | Gates (all must hold) | File |
| --- | --- | --- |
| Closed loop lambda | Controller type set; CLT above min; run time above min; TPS and MAP rate below limits; no cut above 20% (1.125); reactivation delay after cuts and transients | [lambda.md](lambda.md) |
| Fuel adaptation | Enable (or input); start CLT; adapts only where closed loop runs; the learned table is applied even when adaptation is off | [lambda.md](lambda.md) |
| Closed loop idle | Closed loop on; RPM, TPS and speed under the disable values | [idle.md](idle.md) |
| Overrun fuel cut | TPS below max, MAP below "Under MAP" (unless MAP use is off), delay run, RPM above the deactivation RPM; disabled by its input and by a blip request (1.142) | [fuel.md](fuel.md) |
| Closed loop boost | Mode closed loop; MAP above `ClosedBoost Activation MAP` (default tune 110 kPa, help 120); PID on delay; stages 0-3. The page also wants the target above it; 1.159 removed that check [help: settings-boost_control-closed_loop_pid, software_releases-1_159] | [airpath.md](airpath.md) |
| Launch | Activation (switch, clutch, always active); TPS above "disable below TPS"; speed below "disable above speed" (0 = ignore speed except in always active) | [motorsport.md](motorsport.md) |
| Anti-lag | Enable method; TPS, RPM, speed, min CLT, max EGT gates; timeout; cooldown | [motorsport.md](motorsport.md) |
| Traction | Enabled (or not disabled by its input); undriven speed above min | [motorsport.md](motorsport.md) |
| Power management | Enable; timer started by its start mode; gear and speed disables | [motorsport.md](motorsport.md) |
| Shift cut | Enable (or input); above TPS and RPM; reactivation time; max time | [motorsport.md](motorsport.md) |
| Knock control | Enabled; cam sync for per-cylinder use; paused during launch and while a cut exceeds 20%, plus 200 ms (1.157) | [knock.md](knock.md) |
| Lean power cut | Wideband valid; MAP, RPM and TPS above their minimums; soft then full time | [protection.md](protection.md) |
| Boost, EGT cut | Level and delay; EGT needs on-board channels; reactivation by TPS | [protection.md](protection.md) |
| Warning system cut | Global cut enable, channel cut flag, above RPM and TPS, delay, min run time | [protection.md](protection.md) |
| VVT | Enable; cam position valid (999.9 = invalid) | [vvt.md](vvt.md) |
| Nitrous | Enable; stage conditions; every enabled safety | [nitrous.md](nitrous.md) |

## 6. Several cuts at once

- Each cut function computes its own percent of events to skip. Fuel cut [100] and Ignition cut [101]
  hold the result; the reason channels show every function that is cutting, as a sum of bits
  [mtune: ecuRealtimeDataDefinitions.xml]. How two requests combine is not documented: the highest
  percent winning is the likely rule [assumed]. Prove it on a log where two bits are set together.
- One cut pattern for all. "Cut pattern" on the rev limit page (`Revlimit Cut Type`, random or
  sequential, 1.113) is used by every percentage cut: launch, traction, anti-lag and the rest
  [help: settings-limits-rev_limit].
- Fixed cuts that override everything: over-voltage (full fuel and ignition cut), a tune locked to
  another ECU (error 115, constant 100%), the hard RPM lock (100% above its RPM), the ECU RPM lock
  stored in the ECU [help: settings-advanced_filters_error_codes, information-error_codes-115,
  settings-configuration-ecu_lock].

Documented precedence and interlocks:

| Pair | Rule | Source |
| --- | --- | --- |
| Overrun cut vs anti-lag | Overrun won before 1.136; fixed so anti-lag works | [help: software_releases-1_136] |
| Rolling launch vs speed limiter | Rolling launch overrides the speed limiter (1.136) | [help: software_releases-1_136] |
| Launch stage 3 vs stage 2 | Stage 3 wins when both inputs are on | [help: settings-motorsport-launch_control] |
| Secondary rev limit vs traction and power management | With `Revlimit Secondary disable traction` on, the secondary limit turns both off (burnouts) | [help: settings-limits-rev_limit] |
| Blip vs overrun cut | A blip request disables overrun cut (1.142) | [help: software_releases-1_142] |
| Shift cut vs lean cut | Lean cut no longer triggers during a shift cut (1.146) | [help: software_releases-1_146] |
| Rolling launch vs lean cut | Rolling launch no longer triggers lean cut (1.114) | [help: software_releases-1_114] |
| Anti-lag limiter vs cooldown fuel drop | The limiter could override the cooldown drop until 1.162 | [help: software_releases-1_162] |
| Cuts vs nitrous | `N2O Safety Cut disable` = 1 (default) turns nitrous off at any fuel or ignition cut, including traction and power management cuts | [help: settings-nitrous-protection] [mtune: default.MaxxECU-save] |
| Cuts vs knock | Knock functions pause during launch and while a cut is above 20%, plus 200 ms (1.157); knock retard is held over shift cuts (1.160) | [help: settings-ignition-knock_control, software_releases-1_157, software_releases-1_160] |
| Cuts vs closed loop lambda | Closed loop pauses above 20% cut, then waits the cut reactivation delay | [help: software_releases-1_125, settings-fuel-lambda_control] |
| Cuts vs autotune | Live autotune does not run during fuel or ignition cuts or acceleration events | [help: mtune-tuning-operations_3d] |
| E-throttle fault vs cuts | Codes 61-65: no other ECU limit, throttle to its spring position. Bit 2048 "Throttle Safety" in [584] exists, trigger undocumented | [help: information-error_codes-61] [mtune: ecuRealtimeDataDefinitions.xml] |
| ALPL vs launch | ALPL needs launch control | [help: settings-motorsport-after_launch_power_limit] |

Reading a log: split 584 and 585 into bits (`maxxecu_log.py events` does this), then look at the
function's own channel: Rev-limit RPM [487], GP Limiter 1-3 RPM [586-588], Launch RPM [1110],
Launchcontrol stage [288], Antilag active [286], Shiftcut active [289], Power limit [258], Speed
Limiter Active [1107] [mtune: ecuRealtimeDataDefinitions.xml]. Bit list: [protection.md](protection.md).

## 7. Who sets the ignition angle

- Base: `IgnAdv Table 1` (or blended with extra tables), in degrees BTDC [help: settings-tuning-extra_ignition_tables].
- Added corrections, in degrees: CLT, IAT, extra tables, acceleration, cylinder trims, knock, launch,
  rolling launch, rev limit, traction, shift cut, nitrous, idle, overrun (1.162), power management.
  Total ignition correction [80] is the sum shown by the ECU; several have their own channel: Knock
  correction [479], Antilag correction [550], Launch ctrl. correction [553], Rev-limiter correction
  [554], Traction ctrl. correction [555], Shiftcut correction [556] [mtune: ecuRealtimeDataDefinitions.xml].
  The order of addition is not documented [help: settings-ignition-angle_correction].
- Replacements, not additions:
  - Lock ignition angle overrides everything, cranking angle and corrections included
    [help: settings-inputs-triggers]. Retard reason 8192 "Locked".
  - Anti-lag "direct control" sets the final angle below a TPS and ignores the main table and all
    compensations (1.123) [help: settings-motorsport-anti_lag].
  - Launch "table for main ignition table" is an absolute angle [help: settings-motorsport-launch_control].
  - Cranking angle replaces the table below crank RPM.
  - Idle ignition control moves the angle inside its own range; whether IAT and CLT corrections still
    apply is a setting (`Ign UserAdj on idle`) [help: settings-ignition-idle_control].
- Limits last: the final angle is clipped to the angle range (default 80 BTDC, 50 ATDC)
  [help: settings-ignition-ignition_settings]. Power management contradicts itself: a note says power
  management plus time-after-launch limiting can only retard the total, while its "allow ignition advance"
  option says it can add advance over the base table [help: settings-motorsport-power_management]. Log
  [80] with the option on before trusting either.
- Sign traps between functions: [motorsport.md](motorsport.md) section 1, [tables.md](tables.md) section 5.

## 8. Who moves the throttle, the boost and the idle air

E-throttle target [help: settings-ethrottle-throttle_targets, settings-limits-rev_limit]:
1. Pedal to throttle table (pedal x RPM, 4D allowed).
2. Extra adjustment: multiply or add a user table.
3. Idle control adds its throttle through the target when "apply idle control" is on.
4. Throttle limiter table (1.160), always or from warning level 1 or 2, with ramps.
5. Other writers: target ramp, speed limiter throttle control, rev limit throttle control (1.161,
   closes the throttle while the RPM regulator is cutting), throttle blip (opens on downshift),
   anti-lag air by e-throttle, cruise control.
The numbering is page order, not a documented order of application; which writer wins is not
documented. Log Target throttle position 1
[208] against Main throttle 1 position [204]. On any e-throttle code the motor is switched off and the
body returns to its rest position, whatever the target [help: information-error_codes-61].

Boost [help: settings-boost_control-closed_loop_targets, settings-boost_control-open_loop, settings-boost_control-control_stages]:
- Target: the active target table (section 11), plus up to two extra tables in kPa, through the ramp.
- Launch: "launch control override" forces open loop boost duty to set values, three levels
  (`BoostCtrl Launch Duty` and the stage copies); open loop only.
- Stage 0 (off): engine not running, input disables, water/methanol fault forcing low boost.
- Boost cut acts on fuel or ignition, not on the solenoid ([protection.md](protection.md)).
- Idle: "close above MAP" shuts the idle solenoid under boost ([idle.md](idle.md)).
- Power adder adjustment changes nothing until a boost or nitrous table uses it as an axis
  [help: settings-motorsport-power_management].

Idle air: open loop table plus closed loop PID; idle-ups (A/C, fan, clutch); anti-lag air through the
idle valve when chosen; overrun cut runs alongside, with no documented interaction
[help: settings-idle_control-settings, settings-motorsport-anti_lag]. Ignition idle control and
dual mode: [idle.md](idle.md).

## 9. When a sensor fails

| Input | Detected by | Value used | Source |
| --- | --- | --- | --- |
| CLT | Voltage outside thresholds, fail-safe mode on | 30 C in default mode, or your value; fan forced on; code 12 | [help: settings-inputs-sensors, information-error_codes-12] |
| CLT with no input feeding it | No channel updates the value | 125 C since 1.161 (70 C before) | [help: software_releases-1_161] |
| IAT | Same | 30 C or your value; code 11 | [help: settings-inputs-sensors] |
| MAP | Power-on check only | Nothing documented while running | [help: information-error_codes-29] |
| Mechanical TPS | Fail detect | Not documented; code 13 | [help: information-error_codes-13] |
| E-throttle sensors | Main vs backup, target error | Motor off, spring position; no cut | [help: information-error_codes-61] |
| Wideband | Status channel, lean-error check | Lambda reads 0.001 (warm-up) or 0.002 (error); closed loop off on lean error | [mtune: ecuRealtimeDataDefinitions.xml] [help: settings-inputs-lambda_sensor] |
| Ethanol | Sensor error | Contradicted: last value with E85 stoich, or 0% | [help: information-error_codes-28, software_releases-1_124] |
| Cam | Not seen within the window | Unsync start rules, section 4 | [help: settings-inputs-triggers] |
| Any analog input | Your voltage thresholds | Your fail-safe value and/or a code; off by default | [help: settings-analog_inputs] |
| CAN-fed value | Timeout setting per input | Your timeout value | [can.md](can.md) |
| Lua-fed AIN | Not refreshed for 100 ms | Reverts to the default input | [help: advanced-lua_user_scripts-api_reference-io] |

- MTune defaults: `IATSensor Failsafe` and `CLTSensor Failsafe` 0 (off), `TPS Faildetect` 1
  [mtune: default.MaxxECU-save]; off, a broken sensor is read as its voltage says.
- A 30 C fail-safe CLT reads as a cold engine: warm-up enrichment returns and CLT warnings stay quiet
  ([protection.md](protection.md) section 10).

## 10. Tables: interpolation, edges, axes, 4D, resolution

- The ECU interpolates between cells on every axis, Z included; the 4D example gives the mean of two
  pages halfway between them, so linear [help: mtune-true_4d]. Per-axis modes: step mode (1.106), a mode
  per axis (1.112), "Use next cell when larger" (1.151) [help: software_releases-1_106,
  software_releases-1_112, software_releases-1_151]. `StepMode` is "False" on every axis of the 172 base
  maps; where the 1.151 mode is stored is not visible [maps].
- Edges: for the main tables, what the ECU uses outside the axis range is not documented. The fuel
  adaptation and knock trim tables use the edge value outside their range, with a choice for the
  adaptation table: update and apply, apply only, or no correction outside [help: settings-fuel-adaptation]
  [mtune: helpDef.eng.xml]. Holding the last cell is the likely rule for the others [assumed]: extend
  the axes past the highest RPM and MAP the engine will see, so that a boost spike or over-rev reads a
  cell you filled.
- Axis source: any table axis can follow any real-time channel; the tune stores it as `AxisDataSource`,
  the channel ID [help: mtune-common_operations] [maps]. Changing source, rescaling and adding cells can be
  done with the engine running. "Import axis" copies axes from another table (any table since 1.136)
  [help: mtune-common_operations, software_releases-1_136].
- 4D (1.109): any table can get a Z axis; ethanol is the default Z source; MTune copies the nearest page
  when a Z value is added [help: mtune-true_4d]. Local autotune ignores the Z axis
  [help: mtune-autotune_local]. Each page costs table memory: above 93% use MTune warns, and a later
  firmware update can fail to create new tables; the vendor suggests extra tables instead of a 4D
  ignition table for ethanol [help: settings-diagnostics-tune_problems-memory_almost_full_or_fragmented].
- Resolution: values are int16 with a scale (RPM 1, CLT 0.1, MAP 0.1, battery 0.01). A user table,
  CAN input or comparison must use the same scale as what it feeds; a user table at 0.01 feeding a
  throttle target gives a wrong target [help: information-resolution]. Raw-value settings:
  [tables.md](tables.md) section 5.
- Cell locks stop keyboard edits and autotune but not interpolation or right-click operations, and
  they are lost at ECU reboot or MTune restart [help: mtune-tuning_operations_cell_locking].

## 11. Tune selector and boost selector

Tune selector [help: settings-inputs-tune_selector, mdash-tune_selector_switch]:
- A multi-position value from a potentiometer on an analog input (function "Tune selector"), or from
  MDash (`MDash Controlled Tune Selector`, 1.137). Positions 3 (default) to 16; a stabilization time
  (0-2 s, 1.142) before a new position is taken; one voltage per position, switching halfway to the
  next. Names `Tune Selector Textname 1..16` (1.137). Count and voltages are probably
  `SwitchMultiplex 3 Used Inputs` (default 3) and `SwitchMultiplex 3 Voltage n` (inferred from the tooltip)
  [mtune: ecuSettingsDefinitions.xml, helpDef.eng.xml, default.MaxxECU-save].
- Channels: Tune Selector [503] (0-16), Tune Selector Raw V [565] [mtune: ecuRealtimeDataDefinitions.xml].
- It does nothing by itself. It acts only where a table axis uses channel 503. In the base maps that is
  the `TrqMgm Target Table` row axis (164 maps, positions 1-4), `TrqMgm Openloop Cut Table` and
  `TrqMgm Openloop Retard Table` (96 maps) and `Launch Stage 1..3 RPM Table` (150-161 maps, 1-5); single
  maps use it on a user table, the traction slip target or a boost extra table [maps]. So with a stock
  base map, turning the selector changes launch RPM and power management, and on a few maps more.

Boost selector [help: settings-boost_control-closed_loop_targets, input_functions-boost_target_switch_use_table_x, mdash-boost_selector_switch]:
- Target tables: single, dual (input "Boost target switch (use table 2)"), triple (inputs for table 2
  and 3), or triple from MDash. Names per level (`BoostCtrl Lvl1 Name`) show in MDash. Active boost table
  [73] shows the choice [mtune: ecuRealtimeDataDefinitions.xml]. Which table wins when both inputs are on
  is not documented.
- MDash reads names only when it connects; restart MDash after renaming [help: mdash-boost_selector_switch].
- Open loop boost: an extra duty table on the tune selector axis is the vendor's way to get 5 steps
  [help: settings-inputs-tune_selector].

## 12. MTune and the ECU: live writes, restarts, read and write

Live writes:
- MTune sends a change to the ECU as you make it: table edits, multiplication, axis changes and
  rescales take effect at once, engine running, no restart [help: mtune-tuning_operations_2d,
  mtune-common_operations]. Autotune writes cells straight to the ECU [help: mtune-autotune_from_logfile].
- There is no "burn" or "store" step. The V1 handbook says online changes are real time, need no save,
  and persist when the ECU loses power [pdf: v1 p17]; the help names no store step either. Tune notes
  are the exception: written when the text box loses focus [help: settings-configuration-tune_notes].
  So the ECU always holds the newest tune and the file on the laptop is older until you save it. How
  long after an edit the ECU commits it to memory is not documented.
- ECU-written data: the fuel adaptation and knock trim tables (`Trim Fuel Table`, `Trim Ignition Table`,
  bank 2 copies) are written by the ECU (`spec="ecuupdate"`) and survive a reboot
  [mtune: ecuSettingsDefinitions.xml] [help: settings-fuel-adaptation]. Since 1.160 they are left out of
  the read/write comparison, and a glitch when MTune wrote while the ECU updated them was fixed
  [help: software_releases-1_160].
- Undo (CTRL+Z, 1.110) writes live too; until 1.129, undoing past the last step wrote the default tune
  to the ECU [help: software_releases-1_110, software_releases-1_129].

Changes that need a restart:

| Change | Restart | Source |
| --- | --- | --- |
| Ignition output polarity | ECU power cycle | [help: settings-ignition-ignition_settings] |
| Firing angles (manual TDC angles) | Restart ECU | [help: settings-configuration-engine_settings] |
| CAN bitrate | Page and tooltip: restart; 1.136: no longer needed. Restart anyway | [help: settings-can-settings, software_releases-1_136] [mtune: helpDef.eng.xml] |
| PDM CAN bitrate | Power-cycle ECU and PDM | [help: settings-pdm-settings] |
| Bluetooth password | Restart ECU | [help: mdash-installation_and_setup] |
| Memory reorganise, firmware update | Restart ECU | [help: information-error_codes-95, settings-configuration-manual_firmware_update] |
| MDash names (boost levels, tune selector) | Restart MDash | [help: mdash-boost_selector_switch] |
| Lua script | "Save" stores only; "Deploy" compiles and runs | [help: settings-advanced-user_scripts-code] |
| VVT outputs first enabled | Needed a restart before 1.136 | [help: software_releases-1_136] |
| Oil pressure cut "shut down" mode | ECU power cycle to run again | [help: settings-limits-oil_pressure_cut] |
| OEM gauge driven by a CAN analog output function (BMW MS42/43 fuel meter) | Restart ECU | [help: can-oem_bmw_e46_328i_ms42] |
| After code 214 (external TCU) or 215 (DCT shifter, must be powered at ECU boot) | Restart ECU | [help: information-error_codes-214, information-error_codes-215] |
| Cell locks | Lost at ECU reboot or MTune restart | [help: mtune-tuning_operations_cell_locking] |

This is what the help names. Any other setting is not proven to act without a restart: check the
channel it drives.

Read and write at connection [help: software_releases-1_114, software_releases-1_156] [pdf: v1 p15, p17]:
- When MTune connects and its open tune differs from the ECU ("MTune settings is different from
  MaxxECU"), it asks: "Read from MaxxECU" (ECU to laptop), "Write to MaxxECU" (laptop to ECU) or
  "Disconnect".
- Write replaces the whole ECU tune with the open file: every online edit not saved to a file is gone.
  Read replaces what MTune shows with the ECU tune; unsaved offline edits in MTune are gone. Whether
  Read also changes the file on disk is not documented; save under a new name.
- Default answer when unsure: Read, then save under a new name. The ECU holds the newest work (live
  writes, above); Write is right only when you mean to replace the ECU tune with that file, e.g. a
  prepared change set or the default-tune step of a firmware change. Disconnect if you do not know.
- Opening a file while online also offers to write it to the ECU; the vendor's firmware route uses this
  [help: information-mtune_upgrade_test_version_to_the_same_release_version]. Whether a Write is safe
  with the engine running is not documented; do it with the engine stopped [assumed].
- False prompts on identical tunes were fixed in 1.114, 1.160 (ECU trim tables) and 1.162.1 (empty
  math and mini scripts) [help: software_releases-1_160, software_releases-1_162_1]. On older MTune a
  prompt does not prove a difference.
- Offline, MTune edits a file only; since 1.161.1 the title bar shows the versions it was saved with
  [help: software_releases-1_161_1].

## 13. Partial loads, compare, backup, firmware changes

- Load a page: right-click a page or a group in the settings tree, "Load page/pages from another
  file..." (1.122). MTune asks "The settings will be overwritten. Continue?" and replaces every setting
  of that page, or of every page in the group (CAN Inputs: user CAN 1-14), with the file's values; the
  vendor ships "load in" files in BaseMaps for this [help: software_releases-1_122,
  can-external_devices-canchecked_mce18]. Online, the result goes to the ECU like any edit [assumed].
  Since 1.160 the non-locked pages of a partly locked tune can be loaded [help: software_releases-1_160];
  loading into the log settings page failed until 1.142 [help: software_releases-1_142]. What happens to
  settings the file lacks (older MTune) is not documented. Importing a GEN1 tune into a GEN2 ECU crashed
  MTune until 1.162 [help: software_releases-1_162]. Check the page after loading.
- Single tables: copy and paste cells (CTRL+C, CTRL+V), import axes [help: mtune-keyboard_shortcuts].
- Compare (1.109): the base is the open file, or the ECU when online; the compare icon picks the other
  file [help: mtune-compare_tune_files]. Deprecated settings hidden since 1.142
  [help: software_releases-1_142]. Offline: `maxxecu_tune.py diff A B`.
- "Clear and disable unused" (firmware update page) erases data of tables that are not enabled; the help
  asks for a backup first [help: settings-configuration-manual_firmware_update].
- Backup: save the tune to a file at the start and end of every session, and after every firmware
  update [help: settings-configuration-manual_firmware_update]. A `.MaxxECU-Zip-log` also holds a tune:
  the one in the ECU at log start (PC log), or the one read after the download (ECU log)
  [help: mtune-file_formats].
- Not in any tune file: the ECU RPM lock (1.161) and the hardware key (GEN2, 1.160) live in the ECU.
  Loading a tune or a factory reset does not remove the RPM lock [help: settings-configuration-ecu_lock,
  settings-configuration-manual_firmware_update]. A tune locked to an HWID (1.162) runs on no other ECU.
- Firmware change from a test MTune to the same release number, the vendor route is: save the tune,
  update, write `default.MaxxECU-save` to set every new setting to its default, then open the saved
  tune online and write it [help: information-mtune_upgrade_test_version_to_the_same_release_version].
  Using the same route for a normal update is our choice, not the vendor's [assumed]. Downgrading from
  1.109 or later to 1.108 or older corrupts the tune in the ECU. Version rules:
  [firmware-versions.md](firmware-versions.md).

## 14. Flaws to look for

1. BARO [95] below the day's pressure after an ECU reset with the engine turning, or a hill climb on
   power-on BARO: every baro-referenced function is offset.
2. "Read" and "Write" confused at connect: see section 12 before answering the prompt.
3. `Engine Crank RPM` near idle RPM, or a stall-prone idle close to it: the ECU can fall back into
   cranking fuel and angle.
4. Cranking fuel hold and ramp, idle afterstart hold and ASE all long at once: three enrichments
   overlap after start.
5. A stock base map with a tune selector wired: launch RPM and power management change with the knob
   because their tables use axis 503.
6. A Z axis added with one page edited and the other left as the copy: the interpolated value is not
   what the tuner believes.
7. Axes that end below the real RPM or boost: the engine runs on an edge cell nobody tuned.
8. A user table, CAN input or Lua RT-value with a scale different from the channel it feeds.
9. Two reason bits set together in a log and the result read as one function's work.
10. Lock ignition angle, `Inhibit Fuel` or `Inhibit Ignition` left on after bench work.
11. A tune written to the ECU from a file of an older MTune without the default-tune step: new settings
    keep whatever was in the ECU [assumed].
12. "Write to MaxxECU" chosen at connect with an old file: the online work since that file is gone.
    Only a file saved at the end of each session protects it.
13. `Ign Invert` changed and the engine cranked without a power cycle: the new polarity is not in effect.
