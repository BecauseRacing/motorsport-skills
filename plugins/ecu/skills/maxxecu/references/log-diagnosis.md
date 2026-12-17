# MaxxECU: log diagnosis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Judge the data first
- 2. Cut and retard reason method
- 3. Symptoms
  - 3.1 Idle hunting
  - 3.2 Lean or rich areas
  - 3.3 Lean at high load or high RPM
  - 3.4 Tip-in stumble
  - 3.5 Misfire
  - 3.6 Cut at a given RPM or boost
  - 3.7 Boost over or undershoot
  - 3.8 Launch problems
  - 3.9 Throttle fault
  - 3.10 Knock
  - 3.11 Sensor fault
  - 3.12 Wheel speed and gear
- 4. Traps
- 5. Flaws to look for

From symptom to cause: channels (with IDs) to look at, values that prove or rule out a cause, the setting, the smallest
change, and the log that would prove it wrong. No start, no sync, stalls in the first seconds, voltage and resets:
[log-diagnosis-start.md](log-diagnosis-start.md). Channel meanings are in [log-channels.md](log-channels.md), how to record in
[logging.md](logging.md). Mechanisms: [fuel.md](fuel.md), [lambda.md](lambda.md), [ignition.md](ignition.md),
[trigger.md](trigger.md), [idle.md](idle.md), [airpath.md](airpath.md), [ethrottle.md](ethrottle.md), [knock.md](knock.md),
[protection.md](protection.md), [motorsport.md](motorsport.md); where this file and those disagree, those win. IDs are the numbers
in brackets in the log header.

Tool: `scripts/maxxecu_log.py` (see `--help`). Order of work: `info LOG` (rate, gaps, units, tune in a zip); `match LOG --tune TUNE`
(stop on mismatch); `events LOG`, then `show` and `stats` with `--where` and `--from/--to` around each event; `ve`,
`track lambda|boost|etb|vvt|idle`, `tipin` for tuning questions (`--mtune DIR` for units and lookups). Propose one change and name
the log that will prove it wrong.

## 1. Judge the data first

| Check | How | Failing means |
| --- | --- | --- |
| Right tune | `match`; VE table 1 [70] equals the tune's table at the logged RPM and MAP | Analysis against the wrong file. A zip log from an ECU download holds the tune read after the download [help: mtune-file_formats] |
| Time axis | Log Timestamp [498] present; steps near 1/rate | Without it durations are guessed. The first row can hold -0.01 [log] |
| Rate fits the question | median step of [498] | 100 ms steps cannot show a single cut, misfire or dropped tooth (section 4) |
| Units | CLT near 190 hot, MAP near 14 with engine off | imperial file read as metric (`info` prints "UNITS?"); the ECU logs metric since 1.146 [help: software_releases-1_146] |
| Lambda is a mixture | [5] not 0.001 or 0.002 | those are warm-up and error states, not mixtures [mtune: ecuRealtimeDataDefinitions.xml] |
| Sensors in range | MAP [20] not on a plateau; lambda not at 0.3 or 2.4 | the true value is unknown (section 4) |
| Closed loop state | Lambda corr state [670]: 0 off, 1 active, 2 hold | a correction of 0 may only mean it was off [mtune: ecuRealtimeDataDefinitions.xml] |
| Warm | CLT [18] above about 70 C for VE work | warm-up enrichment hides VE error |
| Cuts | [584], [585] zero in the rows you analyse | a cut row is not a steady row |
| Slow channels | ECU stores only changed values and fills gaps on download | a flat run on a slow channel is normal, not a stuck sensor [help: settings-configuration-ecu_logging_settings] |

A log cannot prove a mechanical fault (leak, weak pump, cracked plug, wrong cam timing); it narrows the list. Ignition angle [60] is what the ECU
commanded; confirm with a timing light once per trigger set-up ([ignition.md](ignition.md) section 5).

## 2. Cut and retard reason method

Do this before any tune conclusion for "power missing", "stumble", "flat at X rpm" or "timing is pulled".

1. Find the row of the event (RPM [61] drops, MAP falls, boost target not followed).
2. Read Fuel cut % [100], Ignition cut % [101], Fuel cut reason [584], Ignition cut reason [585], Retard reason [590] on that row and the
   rows around it. Split the number into powers of two: 1 Revlimit, 2 Antilag, 4 Traction, 8 Blip/Revmatch, 16 Speed limiter, 32 Launch,
   64 Boost-cut, 128 EGT-cut, 256 Warning Sys cut, 512 Leancut, 1024 Shiftcut, 2048 Throttle Safety, 4096 Commanded Engine Stop, 8192 GP Limit,
   16384 Overrun, 32768 Other. Retard [590]: 1 Antilag, 2 Extra table, 4 CLT corr, 8 IAT corr, 16 Launch, 32 Rolling, 64 Revlimit,
   128 Traction, 256 Shiftcut, 512 Nitrous, 1024 Idle, 2048 Knock, 4096 Crank, 8192 Locked, 16384 Acc, 32768 Overrun
   [mtune: ecuRealtimeDataDefinitions.xml].
3. Percent without a reason: an event between logged rows, or a cause with no documented bit. Oil cut, over-voltage and the hardware-ID
   lock fall under Other (32768) or show no reason; no source says which. Use Last error code [71] and the count [108] (46 oil,
   48 over-voltage, 115 tune locked to another ECU) [help: information-error_codes-46, information-error_codes-48, information-error_codes-115].
4. Match the bit to its limit channel and setting:

| Bit (584/585) | Check against | Setting |
| --- | --- | --- |
| 1 | RPM [61] versus Rev-limit RPM [487] | `Revlimit RPM`, `Revlimit Ctrlrange` (cut ramps from the limit to limit plus range) [mtune: helpDef.eng.xml] |
| 64 | MAP [20] peak versus the boost cut level; error 41 | `BoostCut MAP level` (kPa absolute, default 200) or `BoostLimiter Table`, `BoostCut Delay` (default 0.4 s); fuel or ignition cut by `BoostCut Enable` [help: settings-limits-boost_cut] [mtune: default.MaxxECU-save] |
| 512 | Each wideband ([110], [111]), not only the average [5], versus the threshold for the soft then full time; error 42 | `LeanPowerCut Lambda` or target plus `Leancut LambdaTable Deviation`, `LeanPowerCut Soft Time` (0.4 s), `LeanPowerCut Time` (0.8 s); active only above min MAP 180 kPa, RPM 3000, TPS 80% (defaults) [mtune: default.MaxxECU-save] |
| 128 | EGT channels 128..135 | `EGT Cut ...`; error 43 |
| 256 | Warning System Channel [537] | advanced warning system, cut above its RPM and TPS ([protection.md](protection.md) section 6) |
| 32, 4, 1024 | Launchcontrol stage [288], traction correction [555], Shiftcut active [289] | [motorsport.md](motorsport.md) |
| 16384 | TPS below `OverrunFuelCut MaxTPS` (0.5%), MAP below `OverrunFuelCut MaxMAP` (24 kPa), RPM above the deactivation RPM table, delay passed | [help: settings-fuel-overrun_fuel_cut] [mtune: default2.MaxxECU-save] |
| 2048 | not documented; e-throttle codes 61 to 65 apply no cut | [help: information-error_codes-61] |
| 32768 | error code [71] | Other: no source lists what it covers |

5. A cut that outlasts its cause is normal: after boost, lean and EGT cuts, power returns only when TPS falls below a value (default 10%),
   or, in the "below fixed TPS or throttle change" mode, also when TPS changes by a percentage (default 20%) from the fault point
   (`BoostCut React Mode` and siblings) [help: settings-limits-boost_cut] [mtune: default.MaxxECU-save]. With an e-throttle, TPS here is the pedal.
   MAP back under the limit while [584] still shows the bit is this rule, not a stuck limit.
6. Retard: Ignition angle [60] below the main table value [1368] by Total ignition correction [80]; [590] names the cause. Knock
   retard is [479] with bit 2048. Retard bits CLT corr or IAT corr with a hot engine mean the correction table, not protection.
7. Last error code [71] holds one code, so two faults in a run leave one code [log]. Bits [584]/[585] at the full rate show both.
8. Logs from firmware before 1.118 can show the live reason rather than the logged one, and 1.142 fixed lean soft cut showing no reason
   [help: software_releases-1_118, software_releases-1_142].

## 3. Symptoms

Each block: look, tell apart, setting, smallest change, wrong if.

### 3.1 Idle hunting

- Look: Idle target [818], Idle RPM error [562], [61], duty Ign [72], duty Air [563], step position [77], PID terms [151], [152], [153], [60],
  [590] (bit 1024 = idle ignition acting), TPS [19] or [204], [20], [5], [81], Lambda corr A [102], [670], [584].
- Tell apart:
  - Error [562] flips sign at a steady period and a duty swings by more than the error needs: gains too high. Defaults P 25, I 5, D 20
    (%/100 rpm, %/100 rpm/s). In dual mode these drive ignition; the air loop has its own `Idle closedloop P Slow Gain` and
    `Idle closedloop I Slow Gain` (default 20 each) [help: settings-idle_control-settings] [mtune: default.MaxxECU-save].
  - Duty saturates at the control range (`Idle closedloop Min Pos`, `Idle closedloop Max Pos`) while error persists: range or open-loop base wrong.
  - Closed loop switching on and off: TPS above `Idle closedloop disable TPS` (default 0.5%) or RPM above target plus `disable RPM` (default 800),
    or speed above `Idle closedloop Disable Spd`. [72] or [563] jump to the open-loop value in step with [19] or [61].
  - [102] swinging at the idle period: the lambda loop is in the ring. At idle the transport delay is longest, so a lambda PI tuned
    for load oscillates here. Fix VE at idle and limit or hold the idle correction before touching idle PID.
  - Timing table: a steep slope of `IgnAdv Table 1` across the idle cells (advance changing strongly with RPM or MAP) feeds RPM
    back into torque. Ignition idle control at its limits: [60] sits at `Ign Idle Max Retard` or `Ign Idle Max Advance`, range too
    narrow [help: settings-ignition-idle_control].
  - Overrun cut at idle: [584] bit 16384 flickers: `OverrunFuelCut MaxMAP` above idle MAP [help: settings-fuel-overrun_fuel_cut].
- Cheap decisive tests, one per log: idle loop to open loop (`Idle ClosedLoop Enable` 0); ignition locked (`Ign Enable Lock Angle`);
  closed-loop lambda off. The test that stops the cycle names the loop. Still cycling with all three: air leak, cam, or a lumpy idle table.
- Setting: `Idle closedloop P Gain`, `Idle closedloop I Gain`, `Idle closedloop D Gain`; `Idle closedloop deadband` (default 25 rpm); `Idle closedloop Ramp Time`.
- Smallest change: halve I, or widen the deadband by 10 rpm. One at a time.
- Wrong if: in open loop with ignition locked, RPM still cycles at the same period: no control loop is the cause.

### 3.2 Lean or rich areas

- Look: [5] against [81] by cell (RPM [61] by MAP [20], or the table's own axes), [102] and [123] trims, [670], [806] Total fuelling target error,
  CLT trim [67], ASE trim [68], [106], [584], Fuel pulse [63], effective pulse [568], Deadtime [501], battery [21], fuel pressure [499], baro [95].
- The error: lambda/target x (1 + Lambda corr/100) x (1 + long term trim/100); the VE needs that factor [lambda.md](lambda.md) section 5.
  Use rows with [584] = 0, [670] not 2, [106] = 0, [5] above 0.3, steady for 0.5 s or more.
- Tell apart by how the error scales:
  - Same percent at all load and RPM: injector flow (`Fuel Injflow`, cc/min at 3 bar), the entered pressure (`Fuel pressureadj`),
    stoich, or sensor calibration [help: settings-fuel-fuel_inj_general]. Fix it globally, never in VE cells.
  - Same milliseconds, so the percent grows as the pulse shrinks (worst at idle, light cruise and overrun recovery): dead time
    (list by voltage, or table by voltage and pressure) or the small-pulse region (`Fuel PW Adder Table`) ([fuel.md](fuel.md) section 5).
    Test: plot error % against 1/[568]. A line through zero is a fixed time error; a flat line is a flow or VE error.
    A second test: the same idle cell logged at two battery voltages (alternator loaded and unloaded). If lambda moves with [21],
    the dead time curve is wrong at those volts.
  - Error in a few cells: VE. Only during warm-up: warm-up and ASE tables. Only at heat soak: IAT trim.
  - Error that follows MAP above 100 kPa, the same at every RPM: fuel pressure model (section 3.3).
  - [102] pinned at a limit (`Lambda max corr Table`, default +30%) and error remains: base map is off beyond what closed loop may fix, or the sensor is wrong.
  - Two banks: Lambda A [110] and B [111] differ: check `O2 Cyl N Lambdabank` before editing the VE.
- Setting: `VE Table 1`, `Lambda target` table, `Fuel Injflow`, dead time, trims.
- Smallest change: apply the computed factor to the cells with enough data, at most about 10% per pass; fix a global error before cells.
- Wrong if: after the change the next steady log shows the same percent error in unrelated cells (global cause) or the closed loop
  correction [102] keeps the old size (the table was never the cause).

### 3.3 Lean at high load or high RPM

- Look: [5] and each sensor [110]/[111] against [81], Fuel duty [64], [63], [499], Primary fuel pressure error [557] (actual minus target),
  [20], [61], [21], [102], `Primary Injectors FuelPressure Source` in the tune.
- [499] is the differential across the injector (section 4). What it should do depends on the regulator:
  1:1 MAP-referenced: flat. Fixed (returnless or no reference): falls 1 kPa per kPa of MAP, so [499] + [20] (absolute rail) is flat.
- Tell apart:
  - [64] at about 90% or more: injector capacity. The pulse cannot grow in the time available; VE, trims and target do nothing.
    Bigger injectors, more pressure, or staging ([fuel-extra.md](fuel-extra.md)).
  - [64] well below that, and the reference quantity (flat [499], or flat [499] + [20]) falls with RPM, with time into the pull, or
    with [21]: pump, filter, pump wiring or pump voltage. [557] goes negative when a target is set. VE changes only chase it.
  - Fixed regulator and the fuel model on "Fixed value" (it assumes a 1:1 regulator): the ECU uses the entered differential at
    every MAP while the real one falls as boost rises. Flow scales with the square root of the differential: rail 400 kPa absolute
    and MAP 250 kPa gives 150 kPa instead of 300, sqrt(0.5) = 0.71, 29% less fuel than planned. The lean error follows MAP, not
    RPM. Set fuel pressure tracking to fixed pressure (1.112) or the sensor ([fuel.md](fuel.md) section 5). A 1:1 regulator with a
    split or blocked reference hose logs the same falling [499] on a car that should be flat.
  - [64] moderate, pressure flat, lean in some cells only, [102] able to fix it: VE or target. Section 3.2.
- Wrong if: a pull with the target 5% richer shows [64] and [499] unchanged in shape and lambda moving by about 5%: supply had
  margin, the VE was the cause. Lambda moving less than the target change: a supply or injector limit.

### 3.4 Tip-in stumble

- Look: TPS rate [103], MAP rate [1314], Acc enrichment [106], Acc-enrich trigger [107], [5] against [81] with a delay, [670], [60], [590] (bit 16384 Acc),
  [20], [584] (overrun just ended), e-throttle [208] and [204] and the pedal [206], [18].
- Tell apart (shift lambda by the transport delay first; `tipin` measures it):
  - [106] = 0 while [103] is large: trigger threshold (`AccEnrichment MinTpsDot`, default 25 %/s) too high, or the wrong source
    (`AccEnrichment Source`): on an e-throttle car [19] can read 0 [log]. Check which channel moves.
  - [106] non-zero, lambda goes lean then recovers: too little AE (`AccEnrichment Table`, % of base fuel by RPM and TPS rate) or too
    short a hold. The wall film takes fuel on tip-in, more when cold: lean only when cold points at `AccEnrichment CLTCorr Table`.
  - Lean dip then a rich tail: amount right at the start, hold or decay too long (`AccEnrichment HoldTime`, `DecayTime`, or events
    and decay rate in event mode). Rich from the first row: too much.
  - Rich on lift-off: the film evaporating; negative TPS-rate rows of the AE table remove fuel (they did not work in event mode
    before 1.160) [help: settings-fuel-fuel_acc_enrich, software_releases-1_160].
  - Lean on re-apply after a lift long enough for overrun cut ([584] bit 16384 just cleared): the film dried during the cut.
    Reactivation enrichment table, since 1.157 (`Overrun ReactivationEnrichment Enable`, off by default)
    [help: settings-fuel-overrun_fuel_cut, software_releases-1_157].
  - MAP slow to rise at a fast throttle ([1314] low): MAP filtering or an ITB set-up; speed-density fuel follows MAP, so it lags.
  - Closed loop pauses above `Lambdareg Max TPSRate New` (default 25 %/s) and `Lambdareg Max MAPRate New` (default 40 kPa/s), so it does
    not hide a tip-in fault [help: settings-fuel-lambda_control].
  - Timing pulled at tip-in ([60] drops, [590] bit 16384 or 2048): not a fuel fault.
- Smallest change: one AE table cell at the failing RPM and rate; for time versus event mode change only one thing at a time.
- Wrong if: a log with AE disabled shows the same stumble depth: the cause was not enrichment.

### 3.5 Misfire

- Look: Real dwell [105] against Target dwell [104], Battery [21], [20], [5] spikes against [81], knock channels [479], [669], RPM FAST [819] ripple,
  [100] and [101] partial cuts, [590], [60], [499], [64].
- Tell apart:
  - [100] or [101] between 0 and 100 with a reason: rev control band, soft lean cut or launch cut, not a misfire (section 2).
  - [105] below [104] at low [21]: the voltage correction (`Ign Dwell VBattPt`, `Ign Dwell BattcorrPt`) is short at those volts.
  - [105] below [104] only at high RPM: the time between sparks per coil is used up; raising `Ign Dwelltime` does nothing. Min discharge
    time (`Ign Minsparktime`, default 1.0 ms, under 0.5 ms risks overlap) takes its share; on a distributor or wasted spark the
    coil fires more often than on coil-on-plug [help: settings-ignition-ignition_settings]. [105] read wrong during ignition cuts
    before 1.160 [help: software_releases-1_160].
  - Breakup above a boost level, [5] spikes lean, dwell reached, [499] and [64] normal: spark blown out (a misfire passes oxygen,
    so the wideband reads lean). Close the plug gap or go one step colder. Lean spikes with [499] falling or [64] high: real lean (3.3).
  - Rich [5] with breakup: too much fuel at that cell.
  - Knock retard flapping ([479] steps) can feel like a misfire: separate by [590] bit 2048.
  - One cylinder only: cylinder trims, a coil or an injector.
- Smallest change: dwell by 0.2 ms within the coil's data, or plug gap 0.1 mm smaller.
- Wrong if: a log with the same dwell but a fresh plug set still breaks up at the same MAP and RPM: not spark energy; then lambda and fuel
  pressure at that point.
- 10 Hz logs show only the aftermath of single misfires (section 4); log 100 Hz or more.

### 3.6 Cut at a given RPM or boost

- Method: section 2. Then:
  - [584]/[585] = 1 at a fixed RPM equal to [487]: rev limit; [487] moves with the predictive limiter, secondary RPM input or table; check which limit is in force.
    The sample log has six rows at 7782 to 8008 rpm with reason 1 [log].
  - Bit 64 at one MAP: MAP [20] at the row versus the boost cut level, after the delay. Check that MAP is not clipped (section 4): a clipped MAP never reaches the level.
  - Bit 512 under load only: lean cut min MAP, RPM and TPS conditions; lean longer than the soft time (misfire), then the full time. Any one
    wideband lean triggers it [help: settings-limits-lean_power_cut]. A fixed threshold of 0.90 against a boost target of 0.80 lets the
    engine run lean before the timer starts; the target-plus-deviation mode (`Leancut Use LambdaTable`, 1.113) does not.
  - Cut with no bit: [71]; code 48 over-voltage above 18 or 22 V for 0.2 s cuts fuel and ignition [help: settings-advanced_filters_error_codes].
  - RPM caps with no cut and [487] normal: limiter by torque or throttle: [208] target versus [204] (e-throttle limits, rev limiter throttle
    control since 1.161), traction or power management retard ([590] bit 128, correction [508]), shiftcut [289].
- Setting and smallest change: change the limit that the bit names by one step (for example boost cut delay), not the protection off.
- Wrong if: a repeat run shows the same cut at a different RPM or MAP: it follows time, temperature or voltage, not the set limit.

### 3.7 Boost over or undershoot

- Look: Boost Target MAP [280], MAP [20], Boost Pressure Error [496], Boost solenoid duty [119], open-loop duty [801], Boost Stage [281], PID terms
  [385], [386], [387], gear [90], TPS [19] or [204], Baro [95], [5], [584], [585].
- Stages: 1 spool (maximum duty, no PID) until MAP is within the spool threshold (default 50 kPa) of target, 2 approach (open loop duty, D term),
  3 closed (full PID) within the control threshold (15 kPa) [help: settings-boost_control-control_stages] [maps: ClosedBoost Spool Threshold].
  [496] is target minus actual, so positive = under target (inferred) [help: settings-boost_control-closed_loop_pid].
- Tell apart overshoot:
  - Overshoot as [281] leaves 1: full duty held too long. A fast turbo or a slow wastegate still rises after duty drops; raise the spool
    threshold (or its table) so stage 2 starts earlier.
  - Overshoot in stage 2 or at the 2 to 3 step: base duty (`ClosedBoost Duty Table`, [801]) too high at that RPM and target.
  - Overshoot after a long climb in stage 3: I term [386] wound up while under target. `ClosedBoost ILimiter` bounds it; base maps leave it off.
  - Overshoot with [119] at its floor: not control. Wastegate too small for the flow (creep), solenoid plumbing that holds pressure off
    the gate at 0%, or a min duty table holding duty up ([airpath.md](airpath.md) section 4).
  - Overshoot only on a target step (gear change, table switch): ramp (`ClosedBoost BoostRampRate`, kPa/s, 0 = instant) or gear ramp.
- Tell apart undershoot:
  - [119] at max (100 or `ClosedBoost Max Duty`) and [496] positive: hardware (turbo, wastegate spring, leak) or a target above what the engine makes.
  - [281] never reaches 2 or 3: MAP (before 1.159 also the target) below `ClosedBoost Activation MAP` (default 110 kPa); no regulation below it.
  - [119] low with [496] positive in stage 3: P and I too small, a deadband (`ClosedBoost Deadband`), "off below duty" (`ClosedBoost Min Duty`), or a slow ramp.
- Oscillation: fast swings with [385] and [387] large: P or D too high; slow swings with [386] large: I too high. Defaults P 20, I 30, D 40.
- Different between runs by altitude or day: target reference (above sea-level pressure or above current baro) [help: settings-boost_control-closed_loop_targets].
- Launch boost duty works only with open loop (simple) boost control [help: settings-motorsport-launch_control].
- [496] is limited to plus or minus 300 kPa; a clipped MAP gives a false "under target" and more duty (section 4).
- Setting: `ClosedBoost Duty Table` first (open loop part), then `ClosedBoost Spool Threshold`, then the PID gains.
- Smallest change: lower the base duty by a few points in the overshoot cells at the approach point.
- Wrong if: a log in "open loop (base table tuning)" mode with the changed table gives the same MAP: the controller was not the cause.

### 3.8 Launch problems

- Look: Launchcontrol stage [288], Launch RPM [1110], [61], [487], Launch ctrl correction [553], [100], [101], [584] bit 32, [590] bit 16,
  Time after launch [260], Wheel slip [256], [89], [254], [255], [19] or [206], clutch [662], brake [663], [20], [119], [5].
- Tell apart:
  - [288] stays 0: activation. Switch or clutch input, `Launchctrl Min TPS`, speed above `Launchctrl VSS Limit` (default 10 km/h): a wheel sensor
    reading above that at standstill disables launch. With the limit at 0 on firmware before 1.151 launch did not arm from clutch
    or stage switch [help: settings-motorsport-launch_control, software_releases-1_151].
  - [61] sits above [1110] or oscillates at it: the drop shape (progressive, stepped, table, RPM control); cut and retard bands are widths above the start RPM,
    and the help reads three ways for the cut start, so read it from the log ([motorsport.md](motorsport.md) section 2).
  - No boost on the line: retard instead of cut (more retard builds boost), [119] open-loop launch duty, MAP [20] versus a target [280]; [5] too lean
    from cut ([584] 32 with lean spikes) or too rich from the launch fuel trim.
  - Knock control is off during launch and for 200 ms after (since 1.157), so [479] reads 0 there [help: settings-ignition-knock_control, software_releases-1_157].
  - Wheelspin: [256] versus target slip [257]; [254] undriven and [255] driven speeds must agree at standstill.
  - Bog on the hand-over: [590] bit 16 clears while [60] jumps; look at [260]. Too much launch fuel also spoils the hand-over [help: settings-motorsport-launch_control].
- Setting: `Launch Stage 1 RPM Table` or fixed RPM, drop mode and max drop (`LaunchCtrl Max Drop 1`), `Launchctrl Retard Mode`, `Launchctrl Fuel Trim`.
- Smallest change: one of start RPM by 100, max drop by 10 points, or fuel trim by 2 points.
- Wrong if: a run with launch off but the same hold shows the same MAP and lambda: launch is not the limit.

### 3.9 Throttle fault

- Look: pedal main [206] and backup [207], volts [212], [213], target [208], throttle [204], [205], target error [489], motor duty [388], pedal error
  [373], throttle sensor error [374], overload counter [510], 5V ref [16], battery [21], [71].
- Tell apart:
  - [373] or [374] a constant offset: calibration (two-point at 0 and 100%) or a wrong backup type; time-varying and spiking: connector or wiring.
    Codes: 61 and 64 throttle 1 or 2 main and backup differ, 62 pedal, 63 and 65 throttle 1 or 2 cannot reach target
    [help: information-error_codes-61, information-error_codes-62, information-error_codes-63, information-error_codes-64, information-error_codes-65].
  - [388] saturated near plus or minus 100 and [489] large: jammed or mechanical, or the motor connected backwards (positive duty must open it).
  - [388] small and [489] slow to close: PID or feed-forward too weak.
  - Code 14: e-throttle supply below 5 V, over 175 C or over 9 A per channel [help: information-error_codes-14]. Code 94: second CPU lost,
    connector 2 functions on RACE and PRO stop [help: information-error_codes-94].
  - After a code, all e-throttle outputs are off and the body returns to its spring position, with no other cut. High idle with the code set is expected
    [help: information-error_codes-61].
  - No code ever, with obvious mismatch: `DBW Disable TPSFPS Errors` set, or error delays at their maximum.
- Setting: pedal and throttle calibration, `DBW ErrorTime Sensor` (default 0.1 s), `DBW ErrorTime Target` (default 1 s), `DBW Position Error Threshold`
  (default 30%, since 1.162) [mtune: default2.MaxxECU-save].
- Smallest change: recalibrate before any delay or threshold; never lengthen delays to hide a mismatch.
- Wrong if: [373] stays flat at its offset after recalibration with the connector wiggled: then it was the connector.

### 3.10 Knock

- Look: Knock correction [479], accumulated [486], peak levels (all [656], per cylinder 475, 476, 962..971), Knock Count [488], Detected [669],
  Last knock cylinder [655], Knock Sensitivity [815], Control Active [1620], [60], [1368], [590], [20], [61], [17], [5].
- Tell apart:
  - Peak rises smoothly with RPM, no retard: the mechanical noise floor, normal. The sensitivity table (`KnockCtrl Sens`) must sit above
    it with margin and below the level at onset. Retard stepping at light load with a quiet engine: the table is below the noise at that RPM.
  - Retard on fast throttle or RPM changes only: transient noise; transient hold (1.162) [help: settings-ignition-knock_sensing].
  - Peak jumps on one cylinder only: that cylinder lean or hot, sensor assignment (`KnockCtrl CylMap1..12`), or mechanical noise.
  - Levels about 20 times a GEN1 tune's: GEN2 input sensitivity (`Knock GEN2 Normalize`) [help: settings-ignition-knock_sensors].
  - Wrong bore: `KnockCtrl Diameter` (default 86 mm) sets the filter frequency; a wrong value mistunes it.
  - [479] 0 during launch and cuts above 20%: knock control pauses (1.157) [help: settings-ignition-knock_control].
  - Retard stays long after the knock: advance rate (`KnockCtrl AdvRate`, deg/s) at the default 0.01 to 0.05 needs minutes to recover
    10 deg; or [486] at the cap `KnockCtrl Retard MaxRet` (default 10 deg) ([knock.md](knock.md) section 2).
  - The peak holds 200 ms, so a 10 or 25 Hz log still catches it; fast levels need 1000 Hz [help: settings-ignition-knock_control].
- Setting: sensitivity table cell at that RPM and load; then timing in the cells where real knock sits.
- Smallest change: pull 1 to 2 degrees in the knocking cell; raise the sensitivity cell only where retard happens with a quiet engine.
- Wrong if: `Knock Induce Time` and `Knock Induce Angle` at idle (forced angle) gives no rise in the peak: the sensor or filter is not hearing.

### 3.11 Sensor fault

- Look: [71], [108], CLT [18], IAT [17], MAP [20], Internal MAP [1649], baro [95], TPS [19], 5V ref [16], 12V rails [1250], [395], [1251], lambda [5] state values.
- Tell apart:
  - [18] or [17] flat with code 12 or 11: fail-safe value in use (30 C in default mode, your value in custom mode); with code 12 the fan is
    forced on. Fail-safe is off in the default tune, so a dead sensor can read the end of its curve instead [help: information-error_codes-12]
    [mtune: default.MaxxECU-save] ([protection.md](protection.md) section 8).
  - A user analog input at a fixed value: its fail-safe; default analog error detection is off, so a dead sensor can read a plausible value with no code
    [help: settings-analog_inputs].
  - MAP: code 29 is checked only at power-up with the engine off (reading at or below 40 kPa); a MAP fault while running sets no code
    [help: information-error_codes-29]. Compare [20] with [95] at key-on and with [1649] when an external MAP is used.
  - Several sensors lost together and [16] below 5.00 V: shared 5 V or ground; check 5V overload code 17.
  - Lambda 0.001: warming up; 0.002: sensor error [mtune: ecuRealtimeDataDefinitions.xml]. Internal wideband codes: [protection.md](protection.md) section 8.
- Setting: fail-safe values and detection per input; calibration curves.
- Smallest change: a fail-safe value that trips the protection (hot CLT, low oil pressure), not a plausible one.
- Wrong if: disconnecting the sensor in a key-on log does not move [71] or the channel: the channel is not that input.

### 3.12 Wheel speed and gear

- Look: wheel speeds RL, RR, FL, FR [248]..[251], undriven [254] and driven [255] averages, VSS Speed [89], VSS Gear [90],
  Wheel Slip [256], Driveshaft RPM [253], Analog gear position [467].
- Tell apart:
  - Left and right differ at constant speed in a straight line: teeth count, tire size or sensor gap.
  - Spikes to very high speed: noise above the maximum input frequency; `Wheelspeed n MaxFreq` (start 3000 Hz for 40 teeth, 1500 Hz for 8 teeth) and smoothing alpha
    (85 to 95 if filtering is needed) [help: settings-wheel_transmission_speed-sensors].
  - Driven versus undriven ratio rising with speed: tire growth correction (linear from 0 km/h to the "at speed" value)
    [help: settings-wheel_transmission_speed-wheel_setup].
  - [256] large at standstill: one wheel sensor probably dead; slip is always computed since 1.154, even with undriven wheels stopped [help: software_releases-1_154].
  - Single driven sensor: speeds were summed instead of taking the highest before 1.162.1, so driven speed and driveshaft RPM read wrong [help: software_releases-1_162_1].
  - [90] wrong with an analog gear sensor: each gear has a calibrated sensor value with a min and max range (20% with 4 and 6 accepts 16 to 26%);
    "Between gears" picks neutral or keep last value [help: settings-wheel_transmission_speed-speed_gear].
- Setting: `Wheelspeed n ...` per sensor, wheel circumference, `TireGrowth 1 Corr`, gear calibration.
- Wrong if: GPS speed and [89] diverge by a constant ratio at all speeds: circumference, not noise. A divergence growing with speed: tire growth.

## 4. Traps

- Clipped MAP. [20] flat at one value while RPM rises at full throttle, the same number across several pulls, [281] stage 1 or [119] rising, [496] positive and [5]
  drifting lean. Speed-density fuel stops rising and the boost controller sees "under target" and adds duty. The plateau is the sensor ceiling:
  the built-in sensor is rated 3 bar boost (about 400 kPa absolute) [pdf: quickstart p3], range by model in [hardware.md](hardware.md). Internal MAP [1649]
  is defined to 500 kPa and MAP [20] to 2000 kPa [mtune: ecuRealtimeDataDefinitions.xml], so only the flat top shows clipping. A boost cut set above
  the ceiling never fires. Fit an external MAP. Not clipping: target held with [281] = 3 and the duty falling.
- Lambda 0.001 and 0.002. Raw values 1 and 2 in a channel scaled 0.001: warm-up and error, 0.000 no reading. They look like extremely rich
  mixtures to any filter on the number. Exclude them from every average, VE factor and lean check [mtune: ecuRealtimeDataDefinitions.xml].
- Transport delay. Lambda lags the cause by the exhaust path and the sensor response, a few tenths of a second at idle and less at high flow. Never
  compare a lambda sample to the throttle or MAP of the same row in a transient. Measure the delay on a tip-in in the same log (`tipin`), then shift.
  Steady holds of 3 to 5 s avoid it.
- 10 Hz logs miss events. One row is 100 ms: 16 crank turns at 9500 rpm. A rev-limit cut that pulses shows as a few rows with reason 1, and
  the cut percent is whatever it was on that row (the sample log shows 6 of 11,528 rows [log]). Single misfires, dropped teeth, short knock bursts (the fast level) and
  dwell dips are not seen. The peak knock level holds 200 ms and survives. Use 100 Hz or 1000 Hz with few channels, and the trigger logger for teeth.
- Fuel pressure [499] is the differential across the injector, not the rail pressure [help: settings-fuel-pressure_sensor]. With a fixed-pressure regulator on a
  manifold-referenced injector the reading falls 1 kPa per kPa of MAP: the sample log shows 374 kPa at MAP 29 and 302 at MAP 101 [log], a fixed regulator,
  not a failing pump; the fuel model must know it (3.3). A MAP-referenced regulator gives a flat line; a drop there is a real fault. Absolute rail pressure is
  [499] plus [20]. An absolute sensor set as a vented one reads about 1 bar high; error channel [557] is actual minus target ([fuel.md](fuel.md) section 14).
- Held values: take rates from [103] and [1314], not from differences of a stepped channel.
- Cam position 999.9 is "invalid", not an angle; throttle position [19] constant 0 on e-throttle engines: use [204] [log].
- Finding a dead or weak cylinder: Diagnostics, Temporary cylinder shutoff cuts fuel, ignition or both on one cylinder while its button is held (`OutputTest TempShutoff Outputs`, 1.123) [help: settings-diagnostics-temporary_cylinder_shutoff] [mtune: ecuSettingsDefinitions.xml]. A cylinder whose cut barely drops RPM is the weak one [assumed].

## 5. Flaws to look for

- Lean conclusions from 0.001 or 0.002 rows, or VE changed from rows with a cut or Acc enrichment on.
- A global error (flow, pressure model, dead time) spread into VE cells: the VE table then carries a MAP or pulse-width shape.
- Lean at high load cured with VE while [64] is near 100% or [499] is falling.
- A fixed or returnless regulator with fuel pressure tracking on "Fixed value".
- Boost control tuned with a clipped MAP, or a cut level set above the sensor ceiling.
- Tuning knock from sensitivity without a noise check (`Knock Induce Angle`), or `KnockCtrl Diameter` still 86.
- Cut limits raised to cure a "stumble" without reading [584] and [585].
- Several settings changed between two logs.
- A 10 Hz log used for misfire, launch drop shape or sync.
- Throttle error delays raised or `DBW Disable TPSFPS Errors` set to silence a code.
- A fail-safe value that looks normal (30 C, a plausible pressure), hiding a dead sensor.
