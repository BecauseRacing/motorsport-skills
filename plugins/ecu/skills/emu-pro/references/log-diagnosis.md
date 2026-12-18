# EMU PRO: log diagnosis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. What a log can and cannot show here
- 2. Reading why power or timing changed
- 3. Symptoms
  - 3.1 Power cut or misfire at high RPM
  - 3.2 Lean or rich under load
  - 3.3 GDI rail pressure not following target
  - 3.4 Knock retard
  - 3.5 Idle hunting, stall on overrun or return to idle
  - 3.6 DBW faults and limp
  - 3.7 Boost not reaching or overshooting target
  - 3.8 VVT not following target
  - 3.9 Gear shift cut or blip problems
  - 3.10 Launch, ALS, traction, pit, rolling launch, nitrous not activating
  - 3.11 Sensors clipped or on a fail-safe value
- 4. Traps
- 5. Flaws to look for

No start, no sync, sync lost, stalls after start, supply voltage, ECU resets, CAN errors and USB logger states:
[log-diagnosis-start.md](log-diagnosis-start.md).
Paramlists: [log-channels.md](log-channels.md); recording: [logging.md](logging.md); mechanisms: the subject files
linked in each block, which win where they disagree with this file. Each block: look, states, tell apart, likely
causes ranked, next test. Tool: `emupro_log.py` (see SKILL.md).

## 1. What a log can and cannot show here

- **Path**: `.emuprolog` files on a FAT32 USB drive, or the client's Graph Log saved [pdf: howto-usblog p6]
  [pdf: guide p34]. The `.emuprolog` layout is not documented; read CSV exported by Data Master (GUI or
  `DATA_MASTER.exe -csv-export`) or the client, whose CSV layout is not documented either [pdf: datamaster-export p3]
  ([logging.md](logging.md) sections 8, 9).
  **Log reading in this skill is untested**: no `.emuprolog` or exported CSV was available ([sources.md](sources.md)).
- **A channel without a rate is not in the log.** Rates are per channel, Base and Custom profile; the Custom column
  replaces Base while `logger/customProfileEnableChan` is non-zero [pdf: guide p73].
- **Default rates** [def: engine/rpm] [client: Resources/LogPresets/default.emuprologpreset]: `engine/rpm` 50 Hz; MAP,
  lambda, `ignition/angle`, `fuel/lambdaTarget`, pulse widths, APS, TPS1, VVT positions 25 Hz; most states 10 Hz;
  protection, idle, overrun, cranking states and knock levels 5 Hz; `knock/detectedCylinders`, rejected pulses and
  reset channels 1 Hz. Maximum 500 Hz per channel [pdf: howto-usblog p2].
- **Events shorter than the log step are invisible** (a dropped tooth, a misfire); trigger edges: Scope [pdf: guide p39].
- **States are numbers** in the ECU data; decode each through its paramlist (`emupro_log.py decode`). Data Master shows
  text labels for EMU PRO enums since firmware 98.0.1 [pdf: changelog p41]; whether an exported CSV holds the text or
  the number is not documented.
- **Bit fields** (`fuel/cutSource`, `ignition/corrections/source`, `fuel/corrections/source`, `dbw/errorFlags` ...)
  list bit numbers and several can be set at once [enum: eFuelCutSource]. Raw value = sum of 2^bit is [assumed]
  ([log-channels.md](log-channels.md) section 1); confirm on a known event: overrun alone should give `fuel/cutSource` 2.
- **Fail-safe values look like data** (section 3.11). Lambda 0.980 with `diagnostics` not 2 "OK" is not a mixture
  [help: sensors#lambda0/failSafe].
- **Cannot show**: mechanical faults; the real spark angle (the log holds the command); GDI Driver internal errors
  (decoding into EMU PRO channels is not documented [pdf: gdi-driver p23]); the long term trim table [help: fuel#fuel].

Judge the data before the engine:

| Check | How | Failing means |
| --- | --- | --- |
| Right project | `emupro_log.py match` | analysis against the wrong file |
| Lambda valid | `sensors/lambdaN/diagnostics` 2 "OK" [enum: eLambdaDiagnostics] | 0.980 fail-safe or warm-up |
| Trim acting | `fuel/shortTermTrim/state1` 1 to 5 [enum: eShortTermFuelTrimState] | a correction of 0 may mean blocked |
| Warm | `sensors/clt` above the warm-up table's end | warm-up hides VE error |
| No cut | `engine/cylinderCut` 0, `fuel/cutSource` 0 | a cut row is not a steady row |
| Sensors healthy | every `.../diagnostics` 1 "OK" | value is a fail-safe constant |

## 2. Reading why power or timing changed

Four separate paths, each with its own channel [help: engine#cylinderCutCandidates] ([protection.md](protection.md)
sections 1, 2):

- **Cylinder cut**: `engine/cylinderCut` (%), `engine/cylinderCutSource` (one value) [enum: eCylindersCutSource]:
  0=None; 1=Down-shift RPM matching; 2=Gear shift; 3=Traction control; 4=Pit limiter; 5=Launch control; 6=Anti-lag;
  7=Max speed limiter; 8=Cranking; 9=RPM limiter; 10=Overboost protection; 11=Rolling launch control; 12=Injector duty
  cycle high; 13=Overrun. `engine/cylinderCutCandidates`: bit n = source n+1, all strategies asking; the highest
  request wins, requests do not add [enum: eCylindersCutCandidates].
- **Full fuel cut**: `fuel/cutSource` bits [enum: eFuelCutSource]: 0 Cranking; 1 Overrun; 2 Hard RPM limit; 3 Boost
  limit; 4 DBW safety check; 5 Stop engine switch; 6 Oil pressure protection; 7 Lambda guard; 8 High pressure fuel pump
  cranking; 9 High pressure fuel pump diagnostics; 10 Delayed turn off.
- **Ignition**: `ignition/angle/source` [enum: eIgnitionAngleSource]: 0=Ignition table; 1=Overrun; 2=Idle;
  3=Cranking; 4=Anti-lag; 5=Launch control; 6=Ignition lock. `ignition/corrections/source` bits
  [enum: eIgnitionCorrectionSource]; 0 Ramping; 1 Coolant temperature; 2 Intake charge temperature; 3 Knock detection;
  4 Nitrous; 5 Traction control; 6 Pit limiter; 7 Max Speed limiter; 8 Gear shift; 9 Down-shift RPM matching; 10 RPM
  limit; 11 VVT switched; 12 Custom; 13 Rolling launch Control. Knock retard and cylinder trim are added per cylinder
  after `ignition/angle`, so they show only in `ignition/angle/cylinderN` [help: ignition#angle].
- **DBW**: `dbw/target/source` [enum: eDbwTargetSource]: 0=Accelerator translation; 1=Accelerator blend after idle;
  2=Idle control; 3=Cranking idle air flow; 4=Anti-lag; 5=Cruise Control; 6=Overrun. `dbw/target/corrections` bits
  [enum: eDbwTargetCorrections]; 0 Launch control; 1 Max speed limiter; 2 Pit limiter; 3 Gear shift; 4 External torque
  modify; 5 Traction control; 6 RPM limiter; 7 Rolling launch control.

Method: find the event row (`emupro_log.py events`); read the four paths there and around it; match the source to
its strategy's state channel; `trigger/executedSparkCut` and `executedFuelCut` show per cylinder what was cut (bit 0 =
cylinder 1) [help: trigger#executedSparkCut]. A cut with no source: sync loss or an event between rows. Fuel changes:
`fuel/corrections/source` and `fuel/lambdaTarget/correctionsSource` bits [enum: eFuelCorrectionSource].

## 3. Symptoms

### 3.1 Power cut or misfire at high RPM

- Look: `engine/rpm`, `engine/rpmLimiter/state`, `target`, `error`, `cylinderCut`; the four paths of section 2;
  `engine/protection/oilPressState`, `lambdaGuardState`, `injDcState`; `boost/protectLimitState`, `boost/protectFuelCut`;
  `fuel/rail1/injDutyCycleMax`; `sensors/oilPress`; `sensors/lambda1` and diagnostics; `ignition/coils/dwellTime` and
  `dwellTime/errorMax`; `ecu/batteryVoltage`; `trigger/syncLostCount`; `knock/action/retardMax`.
- States [enum: eRpmLimiterState]: 0=Inactive; 1=Active - base table target source; 2=Active - injector DC protection
  target source; 3=Active hard limit; 4=Restore (not explained). [enum: eEngProtLambdaGuardState]: -6=Blocked: cylinders
  cut; -5=Blocked: fuel cut; -4=Blocked: throttle position low; -3=Blocked: manifold pressure low; -2=Blocked: engine
  RPM low; -1=Blocked: engine runtime low; 0=Disabled; 1=Inactive; 2=Active. [enum: eEngProtInjDcState]: 0=Disabled;
  1=Inactive; 2=Active: engine RPM limiter override. [enum: eOverboostProtectionState]: 0=Inactive; 1=Armed - manifold
  pressure limit; 2=Armed - above target limit; 3=Active fuel cut - manifold pressure limit; 4=Active fuel cut - above
  target limit; 5=Active soft fuel cut - manifold pressure limit; 6=Active soft fuel cut - above target limit.
  Oil: [log-diagnosis-start.md](log-diagnosis-start.md) section 4.
- Tell apart:
  - Limiter state 3 with fuel cut bit 2: `engine/rpmLimiter/hardFuelCutTarget`, default 4000 rpm
    [def: engine/rpmLimiter/hardFuelCutTarget].
  - State 1 with cut source 9 and correction bit 10: soft limiter. If it acts while `engine/rpm` is below `target`,
    its tables are shaped for the other error sign (help and base maps disagree).
    This log settles it: `error` turns positive (RPM - target) or negative as RPM passes `target`
    ([protection.md](protection.md) section 3).
  - State 2 with cut source 12 and `injDcState` 2: injector duty protection; `injDutyCycleMax` against `injDcMax`. The
    RPM it imposes is not documented [help: engine#protection/Injectorsdutycycle].
  - Fuel cut bit 3 with cut source 10: overboost. States 1, 3, 5 = absolute `protectMAPLimit` (compare `sensors/map`,
    kPa); 2, 4, 6 = `protectLimitRelative` above target (compare `boost/pressure` with `boost/target/pressure`, kPa g)
    [help: boost#protectMAPLimit] ([boost.md](boost.md) section 7).
  - Bit 6 with `oilPressState` 2, 3 or 4: oil pressure low, high (`oilPressMax` 700.0 kPa default) or switch
    [def: engine/protection].
  - Bit 7 with `lambdaGuardState` 2: lambda minus target above `lambdaGuardErrorMax` (0.10 default) for 1.0 s
    [help: engine#protection/lambdaGuardErrorMax]. A sensor on fail-safe 0.980 against a 0.85 target reads lean
    ([lambda.md](lambda.md) section 9). Reset by method: 0 after accelerator release, 1 after power cycle.
  - Bit 4: DBW safety (3.6). Bits 8, 9: GDI pump (3.3). DI: fuel correction bit 15 "Direct injection too long": the
    pulse did not fit the injection window ([gdi.md](gdi.md) section 7).
  - `dbw/target/corrections` bit 6 with `dbw/target` below `dbw/target/unlimited`: the limiter's DBW table.
  - A candidate bit set while the source names another strategy: the other asked for more cut.
  - No source anywhere: misfire or sync. `dwellTime/errorMax` rising with RPM; dwell base too short at the logged
    voltage; `trigger/ignInterventions` rising; `syncLostCount` rising ([log-diagnosis-start.md](log-diagnosis-start.md)
    section 3). Lean spikes with fuel pressure and duty normal: spark blown out [assumed].
- Likely causes, ranked [assumed]: a limiter or protection named by a source; injector capacity; ignition; sync.
- Next test: the four paths and the named state at 50 Hz; move the named limit one step, then back.

### 3.2 Lean or rich under load

- Look: `sensors/lambda1`/`2` and diagnostics, `fuel/lambdaTarget`, `fuel/lambdaTarget/correctionsSource`,
  `fuel/shortTermTrim/state1`, `correction1`, `fuel/shortTermTrim/lambdaTarget`, `fuel/longTermTrim/correction`,
  `fuel/corrections/source`, `fuel/volume`, `fuel/rail1/injPulseWidthAvg`, `injPulseWidthEffective`, `injDutyCycleMax`,
  `injDiffPressure`, `sensors/fuelPress`, `sensors/map`, `sensors/baroPress`, `engine/volumetricEff`,
  `engine/intakeChargeTemp`, `ecu/batteryVoltage`, `fuel/film/state`, `sensors/flexFuel/ethanolContent`.
- States [enum: eShortTermFuelTrimState]: 4=Maximum trim, 5=Minimum trim (clamp, default ±10 %); negatives are blocked
  or suspended with the reason in the text (-9=Suspended: Fuel film active, -10 fuel cut, -11 cylinders cut, -2=Blocked:
  Lambda not ready, -17=Blocked: No lambda assignment). [enum: eFuelFilmState]: 1=Instant correction, 2=Increasing film,
  3=Decreasing film, 4=No fuel - film decay.
- Tell apart (error = measured / target; steady rows only, section 1):
  - Same percent everywhere: injector `refFlow` or `refPressure`, fuel type or ethanol content (Gasoline defaults to
    5 %), or the lambda sensor calibration ([fuel.md](fuel.md) sections 4, 5). Fix globally, never in VE cells.
  - Error growing as the pulse shrinks (idle, light cruise): dead time or short pulse adder. Dead time has battery
    voltage on X: the same cell at two voltages separates them ([fuel.md](fuel.md) section 5).
  - Error following MAP: pressure model. Compare `injDiffPressure` with `sensors/fuelPress` + baro - MAP; the regulator
    model behind `injDiffPressure` is [assumed] ([fuel.md](fuel.md) section 6). Gauge sensor set as absolute adds about
    baro.
  - `injDutyCycleMax` near 100 %: capacity; the port-injection duty reference is not documented ([fuel.md](fuel.md)
    section 10). `sensors/fuelPress` falling through a pull: pump or its supply; with a closed-loop pump, its PID at the
    limit.
  - Unexpected bits in `fuel/corrections/source`: 2 Afterstart, 3 Warmup, 8 Knock detection, 9 Launch control, 10
    Anti-lag, 11/12 Nitrous, 13 Custom; in `correctionsSource`: 2 Coolant, 3 Charge temperature, 4 EGT, 6 Minimum.
  - Lean or rich only on transients with film states 1 to 3: film target or durations ([fuel-start.md](fuel-start.md)
    section 5). Its `corrLambda` axis defaults to the measured lambda, so a failed sensor moves the film target.
  - Lambda 1 and 2 differ: `sensors/cylinderLambda` against the VE banks ([lambda.md](lambda.md) section 4). Only after
    heat soak: charge temperature correction (default 0 %, charge temp = IAT) ([fuel.md](fuel.md) section 2).
  - Flex car: `ethanolContent` at 85.0 % with sensor diagnostics in error is the fail-safe ([fuel.md](fuel.md) section 4).
  - Error in a few cells only, trims able to fix it: VE ([lambda.md](lambda.md) sections 10, 11).
- Likely causes, ranked [assumed]: bad lambda data; global fuel data; pressure model; capacity; VE.
- Next test: one cell's target 5 % richer with trims off. Lambda moves about 5 %: supply had margin, VE was the cause;
  it moves less: supply or injector limit [assumed].

### 3.3 GDI rail pressure not following target

- Look: `sensors/fuelHighPress1` and diagnostics, `fuel/rail1/highPressTarget`, `highPressTarget/error1` (target minus
  measured, bar), `highPressTarget/rate`, `fuel/rail1/highPressPump/control1`, `control1/base`, `control1/source`,
  `control1/deliveryAngle`, the pump PID output and terms, `fuelCompression/adder`, `sensors/fuelPress` (low side),
  `fuel/volume`, `fuel/cutSource`, `trigger/pumpInterventions`, `ecu/batteryVoltage` [def: fuel/rail1/highPressTarget]
  [def: fuel/rail1/highPressPump].
- States: `control1/source` [enum: eHighPressCtrlSource]: 0=Regular; 1=Cranking pump off; 2=Cranking build pressure
  min; 3=Over max pressure protection; 4=Over margin pressure protection; 5=Diagnostics delivery angle override;
  6=Diagnostics zero delivery angle; 7=Engine off.
- Tell apart:
  - `error1` positive, PID at `outMax` (15.0 % default), `control1` high: feed-forward short. The base is fuel volume
    over pump displacement, so wrong injector data, displacement or delivery angle table all show here; low-side
    pressure low; pump capacity ([gdi.md](gdi.md) section 10).
  - `error1` positive with `control1` low in source 0: gains or `ctrlAdder` too small.
  - Overshoot after a target step: compression compensation or PID; source 3 or 4 sends the pump to 0 % and the
    pressure then falls: margin or hysteresis too tight for the overshoot ([gdi.md](gdi.md) section 11).
  - Pressure rising during the zero-delivery test: pump dead time too long [pdf: howto-gdi p35].
  - Sources 1 or 2 at start with fuel cut bit 8: cranking behaviour; bit 9 "High pressure fuel pump diagnostics" is not
    explained in the help.
  - Sensor diagnostics in error: control runs on the 50.0 bar g fail-safe [def: sensors/fuelHighPress1]; SENT
    sensors: `eSentInterfaceDiag` and the CRC and sync counters ([gdi.md](gdi.md) section 13).
  - `pumpInterventions` rising: a pump output stayed on too long; firmware stops a pump output powered longer than
    300 ms [pdf: changelog p21] [help: trigger#pumpInterventions].
- Likely causes, ranked [assumed]: pump feed-forward data; low-side supply; tight protections; sensor.
- Next test: `diagDeliveryAngleOverride` at a fixed angle with the engine steady, watch pressure; Scope pump rows
  [pdf: guide p40].

### 3.4 Knock retard

- Look: `knock/levelCylinder1`.., `knock/levelMax`, `knock/detection/signalCylinder1`.., `knock/detection/threshold`,
  `knock/detectedCylinders`, `knock/action/active`, `knock/action/retardCylinder1`.., `retardMax`, `fuelCorrection`,
  `boostCorrection`, `ignition/angle/cylinder1`.., `ignition/corrections/source` (bit 3),
  `engine/cylinderCutTimeFromLastCut`, `ecu/knockChipState` [def: knock].
- Scaling: level and signal are % with raw x 100 / 1024; Level = Signal - Threshold, unsigned; retard is °RTD
  (positive = retard) [def: knock/levelCylinder$] [help: knock#Grouplevel]. Defaults log detection at 1 Hz and levels at
  5 Hz: raise them to 50 Hz or more for knock work [client: Resources/LogPresets/default.emuprologpreset].
- Tell apart:
  - Signal rising with RPM on every cylinder and retard at light load: threshold below the mechanical noise.
  - Signal near 100 %: integrator saturated, sensor gain too high (index 0 is the highest gain) [enum: eKnockGainType].
  - One cylinder only: `detection/sensorInputs` assignment, `cylGain`, or real knock in a lean or hot cylinder.
  - Level above 0 but no retard: outside the action window (`minRPM` 2000, `maxRPM` 6000, `minAPS` 30.0 %,
    `ignCutDelay`, custom channel) [def: knock/action].
  - Retard lingering: `ignTrimRestoreRate` is per revolution, slow at low RPM [help: knock#action/ignTrimRestoreRate].
  - Fuel and boost target also moving: the default action responses (fuel correction bit 8, boost correction bit 5)
    [def: knock/action] ([knock.md](knock.md) section 5).
  - `knockChipState` -2 "Chip error" or -1 "SPI error" [enum: eKnockChipState].
- Likely causes, ranked [assumed]: threshold or gain against noise; real knock; assignment.
- Next test: action off, log signal per cylinder knock-free; then a small timing step in one cell and watch level and
  detection ([knock.md](knock.md) section 7, [assumed] method).

### 3.5 Idle hunting, stall on overrun or return to idle

- Look: `idle/state`, `idle/target`, `engine/rpm`, `idle/ignition/angle`, `idle/ignition/pid/output` and terms,
  `idle/airFlow`, `idle/airFlow/pid/output`, `idle/airFlow/corrections/source`, the actuator output
  (`idle/airFlow/actuator/dbwTarget` or `pwmDutyCycle`), `overrun/state`, `fuel/cutSource` (bit 1),
  `ignition/angle/source`, `dbw/target/source`, `sensors/aps`, `fuel/shortTermTrim/state1`, `correction1`,
  `fuel/film/state` [def: idle/state].
- States [enum: eIdleState]: -4=Blocked: cruise control override; -3=Actuator not yet implemented; -2=No air flow actuator
  (air flow control enabled); -1=Blocked: gear shift blip override; 0=Disabled; 1=Inactive; 2=Cranking air flow;
  3=Afterstart delay; 4=Accelerator blend after exit; 5=Ignition control (CL); 6=Ignition and air flow control (CL);
  7=Target ramp down; 8=Armed; 9=Ignition control (OL); 10=Ignition and air flow control (OL). [enum: eOverrunState]:
  -5=Blocked: Activation delay; -4=Blocked: cruise control override; -3=Blocked: ALS override; -2=Blocked: gear shift
  blip override; -1=Blocked: idle override; 0=Disabled; 1=Inactive; 2=Enter ignition ramp; 3=Active; 4=Exit ignition ramp.
- Tell apart:
  - State toggling 5 and 9 (or 6 and 10): closed loop margins (300/300 rpm default) narrower than the RPM wobble.
  - Idle angle swinging between Min and Max at a steady period: ignition PID gains; or the air flow PID (P, I), which
    the help wants slow, fast enough to fight the ignition loop [help: idle#idle].
  - Idle angle pinned at Max with RPM low: not enough air; air flow control off (default) or base table low.
  - State 8 "Armed" long after lift-off: RPM above target + ramp down offset + margin [pdf: changelog p7].
  - Stall on return from overrun: state 3 "Active" still at low RPM: "Absolute" threshold under hot idle plus
    hysteresis, or a small idle target offset (default 200 rpm) ([fuel-start.md](fuel-start.md) section 6). Film state 4
    "No fuel - film decay" on re-entry: the film refill on return.
  - `correction1` swinging at the idle period: the trim loop; `lambdaDelay` at low exhaust flow ([lambda.md](lambda.md)
    section 6).
  - Dip at A/C or fan switch-on with no air flow correction bit 0, 2 or 3 [enum: eIdleAirFlowCorrSource].
- Likely causes, ranked [assumed]: air flow base; loop gains; overrun thresholds; trim at idle.
- Next test, one per log: air flow control off; short term trim off; idle ignition gains halved. The change that stops
  the cycle names the loop. Cycling with all three: air leak or mechanical.

### 3.6 DBW faults and limp

- Look: `dbw/errorFlags`, `sensors/aps` and diagnostics, `sensors/tps1`/`tps2` and diagnostics, `dbw/target`,
  `dbw/target/unlimited`, `dbw/target/source`, `dbw/target/corrections`, `dbw/throttles1/dc`, `posError`,
  `targetSpringPos`, `resources/hbridges1/state` (or the Dual H-Bridge state), `fuel/cutSource` (bit 4),
  `engine/checkLightSource` (7 Throttle), `ecu/batteryVoltage`, `ecu/fiveVoltSourceA` [def: dbw/throttles/posError].
- States: `dbw/errorFlags` bits [enum: eDbwErrorFlags]: 0 Accelerator position sensor error; 1 Throttle 1 position
  sensor error; 2 Throttle 2 position sensor error; 3 DBW1 target keeping error; 4 DBW2 target keeping error; 5 DBW1 high
  opening while braking error; 6 DBW2 high opening while braking error; 7 Accelerator position sensor wrong
  configuration; 8 Accelerator position sensor initialization; 9 Throttle 1 position sensor initialization; 10 Throttle
  2 position sensor initialization. [enum: eApsDiagnostics] -5 to -1 = check signal error too high, check too high,
  check too low, main too high, main too low; -11 CAN communication timeout; 2 Initialization. `resources/hbridgesN/state`
  bits [enum: eHbridgeErrors]: 2 Current limit, 4 Overtemperature, 6 to 9 shorts, 11 Undervoltage, 12 to 14 open load.
- Tell apart:
  - Bit 0 or 1 with diagnostics -1 to -5: a constant offset is calibration; spikes are wiring or connector.
  - Bit 3 or 4: target keeping triggers only when the throttle is more open than commanded [pdf: changelog p40];
    `posError` (TPS minus target) positive for long with `dc` negative at its limit: drag, spring, direction or gains.
  - Bit 5 or 6: brake check, DBW target above 25 % with the brake switch on for 500 ms; clears after 10 s without
    brake [help: dbw#disableBrakeCheck]. Brake input wrong or inverted, or left-foot braking.
  - Bits 8 to 10: initialisation, up to 2 s on CAN sources [help: sensors#eApsDiagnostics].
  - Fuel cut bit 4 with an error: `apsTpsErrorBehaviour` 0 "Disable DBW and fuel cut"; 1 only disables DBW
    [enum: eApsTpsErrorSafetyBehaviour]. What "disable" does to the bridge is not documented.
  - H-bridge Current limit bit with large posError: limit (6.6 A default) under the throttle's need.
  - No error, throttle short of pedal: `dbw/target/corrections` bits (limiters, gear shift, traction) or the
    opening rate table ([dbw.md](dbw.md) section 7).
- Likely causes, ranked [assumed]: wiring; calibration; mechanical drag; brake input.
- Next test: engine off, key on, slow pedal sweep logged at 50 Hz; then the DBW Tuner check ([dbw.md](dbw.md) section 5).

### 3.7 Boost not reaching or overshooting target

- Look: `boost/state`, `boost/pressure` (kPa g), `boost/pressure/predicted`, `boost/target/pressure`,
  `boost/target/source`, `boost/target/corrSource`, `boost/control`, `boost/control/baseSource`,
  `boost/control/pressure/pidOutput` and terms, `boost/actuator/solenoid/dc` or `boost/actuator/ewg/dc` with
  `sensors/wastegatePos`, `sensors/map`, `sensors/baroPress`, `boost/protectLimitState`, `knock/action/boostCorrection`.
- States [enum: eBoostState]: -9=Above pressure max - 0% control; -8=Below pressure min - 0%DC; -7=Below pressure min -
  100% control; -6=Above pressure target margin - 0% control; -5=Below pressure target margin - 100% control; -4=Below
  min RPM - 0%DC; -3=Below min RPM - 0% control; -10=Turbospeed limiter active; 0=Disabled; 1=Active - no PID, pressure
  based; 3=Active - PID, pressure based. 100 % control builds boost [help: boost#state].
- Tell apart, under target:
  - -8 with pressure stuck near spring pressure: control Min (30.0 kPa g default) above the spring pressure; the
    solenoid sits at 0 %DC below it ([boost.md](boost.md) section 4).
  - -4 or -3: below `minEngineRPM` (1400 default).
  - -5 held, control at 100 %: hardware (wastegate, leak, turbo) or a target the engine cannot make.
  - State 3 with `pidOutput` at its max (15.0 % default) and actuator duty high: feed-forward table too low.
  - Target lower than expected: `corrSource` bits 0 CLT, 1 ethanol, 2 gear, 3 speed, 4 user, 5 knock; limit bits 6 to 10
    [enum: eBoostTargetCorrectionsSource].
  - `boost/pressure` flat at one value over several pulls: MAP sensor ceiling; `emupro_log.py clipped`.
- Tell apart, over target:
  - -6 and -5 alternating: margins (±30.0 kPa g) narrower than the overshoot; control jumps 0 to 100 %.
  - Overshoot with control at 0 %: wastegate flow, EWG not moving (`wastegatePos`), plumbing or Invert output.
  - Overshoot on the approach in state 3: base table high, or `responseDelay` (100 ms) short for the turbo
    ([boost.md](boost.md) section 2).
  - -9: above `maxPressure` (140.0 kPa g default). Protection states 3 to 6: section 3.1.
  - Different by altitude: reference Standard pressure (MAP - 100) against Baro sensor [enum: eBoostPressureReference].
- Likely causes, ranked [assumed]: feed-forward table; activation window; hardware; sensor ceiling.
- Next test: `pidEnable` 0, base table only; the same overshoot means base table or hardware.

### 3.8 VVT not following target

- Look at 100 Hz or more [pdf: howto-vvt p6]: `vvt/timing/intakePosTarget` and `exhaustPosTarget` with their `source`,
  per cam `position`, `solenoid/dutyCycle`, `solenoid/pidOutput` and terms; `engine/rpm`, `sensors/clt`,
  `sensors/oilTemp`, `engine/runTime`; `vvt/switched/state`.
- States: target `source` [enum: eCamPositionTargetSource]: -4=Below min RPM; -3=Below min oil temperature; -2=Below min
  CLT; -1=Runtime lockout; 0=Position target base table; 1=Anti-lag; 2=Launch control.
  [enum: eVvtSwitchedState]; -5=Blocked: VTEC oil pressure low; -4=Blocked: engine oil temperature low; -3=Blocked:
  engine coolant temperature low; -2=Blocked: engine runtime low; -1=Blocked: actuator output not selected; 0=Disabled;
  1=Inactive; 2=Active.
- Tell apart:
  - Source negative: lockout (defaults 600 rpm, 50 °C CLT, 20 °C oil, 5.0 s). What the solenoid does then is not
    documented ([vvt.md](vvt.md) section 4).
  - Position flat while duty moves: sensor input, edge, start tooth; or no oil pressure to the phaser.
  - Duty pinned and integral at its limit: target outside the measured range, wrong control direction, steady state
    duty wrong.
  - Noisy position: gains high, PWM frequency, tooth angles; spikes: tooth angles or start tooth crossing the sync tooth.
  - Steady offset: I gain 0 or limit, control deadband (0.5 deg) [def: vvt/timing/intakeCam/solenoid/ctrlDeadband].
  - No VVT error flag or check light source exists: only position against target shows it [enum: eCheckLightSource].
- Likely causes, ranked [assumed]: tooth angles or direction; gains; oil supply; targets out of range.
- Next test: the step test, whole target map at one value, steps of 5 and 25 deg ([vvt.md](vvt.md) section 7).

### 3.9 Gear shift cut or blip problems

- Look at 100 Hz or more, better 250 to 500 Hz [help: drivetrain#gearbox/state]: `drivetrain/gearbox/state`,
  `stateTimer`, `gearTarget`, `gearChangeSource`, `sensors/gear`, `sensors/gear/gearPos` with its voltage and
  diagnostics, `drivetrain/gearbox/torqueReduction`, `torqueReduction/requestedValue`, `blipLevel`, `rpmMatchingState`,
  `rpmMatchingRpmTargetError`, `engine/cylinderCutSource`, `ignition/corrections/source`, `dbw/target`, the paddles,
  clutch and actuator pressure.
- States: `gearbox/state` [enum: eGearboxState] (122 entries, [gearshift.md](gearshift.md) section 3): negative =
  Blocked (configuration) or Rejected, the reason in the text; 1 to 6 and 18 to 23 limp; 7 to 17 down-shift stages,
  24 to 32 up-shift stages. [enum: eRpmMatchingState]: -7=Rejected - incorrect RPM target from gearbox; -6=Rejected -
  unknown gear; -5=Rejected - wrong gear; -4=Rejected - above max APS; -3=Rejected - below min RPM; -2=Rejected -
  driven axle speed zero; -1=Rejected - driven axle speed error; 0=Disabled; 1=Idle; 2=Armed; 3=Active; 4=Restore.
  Gear sensor [enum: eGearPosSensorDiagnostics]: -6=Error: voltage matches two gears; -5=Error: voltage out of any
  gear range.
- Tell apart:
  - Rejected states name the condition: -14/-3 unknown gear (gear sensor bands), -13/-2 low RPM, -12/-1 low vehicle
    speed, -21/-11 low actuator pressure, -7 max RPM exceeded (`downMaxRPM` 4000 default).
  - Blocked: -42/-43 actuator not configured, -40 DBW not configured, -41 cable blipper not configured.
  - Stages reached, no cut: `requestedValue` above 0 while the reduction tables give 0 retard, cut and DBW (all 0 by
    default) ([gearshift.md](gearshift.md) section 8).
  - Cut too long: stages end on their timeouts because the gear voltage never enters the target band.
  - No blip: `blipMethod` 0 None, or DBW target not rising; idle shows -1 "Blocked: gear shift blip override" by design.
  - Cut source names another strategy (traction 3, RPM limiter 9): it asked for more cut.
- Likely causes, ranked [assumed]: gear sensor bands; empty reduction tables; activation limits; actuator pressure.
- Next test: one shift at 500 Hz for state, gear voltage and `requestedValue`; compare stage times with the tables.

### 3.10 Launch, ALS, traction, pit, rolling launch, nitrous not activating

Read the strategy's state first: negative = inactive or blocked with the reason, 0 = Disabled
([motorsport.md](motorsport.md) section 1). Then `engine/cylinderCutSource` to see whether another strategy won.

- `sport/launchControl/state` [enum: eLaunchControlState]: -12=Blocked - wrong ignition control configuration;
  -11=Inactive - blocked by rolling launch control; -10=Inactive - recovery delay; -9=Inactive - RPM below min;
  -8=Inactive - vehicle speed above max; -7=Inactive - CLT above max; -6=Inactive - CLT below min; -5=Inactive - EGT above
  max; -4=Inactive - APS below activation position; -3=Inactive - clutch released; -2=Inactive - launch control switch
  off; -1=Inactive - custom channel false; 1 to 7 active modes. Common: -2 no switch source with `useLCSwitch` 1; -3 with
  `deactivateWhenNoClutch` 1 and no clutch switch; -8 a wheel speed reading above `maxVss` (5.0 km/h) at standstill;
  -4 pedal below 70.0 % [def: sport/launchControl]. -12's trigger is not documented.
- `sport/als/state` [enum: eALSState]: -11=Inactive - blocked by rolling launch control; -10=Inactive - ALS switch off;
  -9=Inactive - custom channel false; -8=Inactive - below min vehicle speed; -7=Inactive - above max CLT; -6=Inactive -
  below min CLT; -5=Inactive - above max EGT; -4=Inactive - exceeded max duration time; -3=Inactive - above disarming
  APS; -2=Inactive - below arming RPM; -1=Inactive - below arming APS; 0=Disabled; 1=Armed; 2=Active. Arms on APS above
  70 % and 2000 rpm, activates when APS falls below 20 % [help: sport#als/armingAboveAPS]. How the EGT condition acts
  with no EGT sensor is not documented. Overrun cut at ALS exit with overrun disabled: bug on 230.5 to 261.0
  [pdf: changelog p4].
- `tractionCtrl/state` [enum: eTractionCtrlState]: -6=Blocked - wheels speed error; -5=Inactive - below min speed;
  -4=Inactive - below min RPM; -3=Inactive - gear shift activation delay; -2=Inactive - custom channel false;
  -1=Inactive - traction control off switch active; 0=Disabled; 1 to 3 Armed; 4 to 6 Active; 7=Restore. Active with no
  effect: `torqueReduction` above 0 while its ignition, cut and DBW tables are all 0 (default) ([traction.md](traction.md)
  section 5). Slip negative under power: `driveType` wrong.
- Rolling launch (`sport/rollingLC/state`), pit limiter (`sport/pitLimiter/state`) and nitrous (`sport/nitrous/state`):
  same reading, full lists in [motorsport.md](motorsport.md) sections 4-6 [enum: eRollingLCState] [enum: ePitLimiterState]
  [enum: eNitrousState]. Active rolling launch blocks launch and ALS (-11); nitrous -15 is "Armed - activation delay",
  -13 "Blocked - jet output not configured".
- Next test: work the condition the state names (switch, clutch, wheel speed at standstill), state logged at 25 Hz.

### 3.11 Sensors clipped or on a fail-safe value

- Look: each sensor and its `diagnostics`, `ecu/fiveVoltSourceA`, `engine/checkLightSource`.
- States [enum: eSensorDiagnostics]: -8=Error: CAN IO error; -7=Error: SENT error; -6=Error: custom value too low;
  -5=Error: custom value too high; -4=Error: error channel true; -3=Error: voltage too low; -2=Error: voltage too high;
  -1=Error: general; 0=Unused; 1=OK. Lambda [enum: eLambdaDiagnostics]: 1=Not ready, 2=OK.
- Tell apart:
  - Flat on a fail-safe constant with diagnostics below 1: CLT and IAT 20.0 °C, MAP 100.0 kPa, fuel pressure 300 kPa g,
    oil pressure 0 kPa g, rail 50.0 bar g, lambda 0.980, ethanol 85.0 % [def: sensors] [help: sensors#clt/failSafe].
    An unconfigured sensor (0 Unused) reports its fail-safe too.
  - -2 or -3: voltage outside the valid window (0.10 to 4.90 V default) [help: sensors#clt/validVoltageMin].
  - Clipped: the value flat at the top of its calibration while related channels keep moving (MAP flat while RPM and
    boost duty rise): `emupro_log.py clipped`. A protection limit above that ceiling never trips.
  - Several sensors wrong together with `fiveVoltSourceA` off 5.00 V: shared supply or ground.
  - About 100 kPa off at rest: gauge versus absolute set-up ([sensors.md](sensors.md) section 4).
  - Consequences to check: MAP on fail-safe fuels a boosted engine as at atmospheric pressure; oil sensor in error blocks
    the oil protection (state -2); lambda fail-safe can trip the lambda guard ([protection.md](protection.md) section 9).
  - `checkLightSource` shows only the first active source [help: engine#checkLightSource].
- Next test: unplug the suspect sensor in a key-on log; nothing moves: the channel is not that input.

## 4. Traps

- A state or source compared as a plain number, or a bit field tested for equality: combinations are missed.
- Enum numbers taken from the help: it still carries older lists (`eCylinderCutSource`) with other numbers; use the
  log paramlist ([protection.md](protection.md) section 11).
- `boost/pressure` is kPa g, `sensors/map` kPa absolute; the overboost MAP limit is absolute.
- Knock retard is not in `ignition/angle`; it is in `ignition/angle/cylinderN` [help: ignition#angle].
- Rev limiter error sign: unsettled until a log shows it (section 3.1).
- Renamed channels change CSV headers: `unexpectedMissingTeeth` became `syncLostCount`, "Rejected spikes" became
  "Rejected pulses" (232.0), "Fully synced" became "Synced" (98.0) [pdf: changelog p8, p42].
- "Same as channel" exports keep each rate; their row alignment is not documented: state the export setting with every
  number [pdf: datamaster p41]. Data Master applies a time correction to EMU PRO logs since 2026.3
  [pdf: datamaster-changelog p1].

## 5. Flaws to look for

- Lean or rich conclusions from rows with lambda diagnostics not 2, or with the trim blocked or suspended.
- VE changed from rows with a cut, film correction or warm-up bit active.
- A global error (flow, pressure model, dead time) spread into VE cells.
- A limiter "fixed" by raising its target without reading the four cut paths.
- Rev limiter tables reshaped before the error sign was seen in a log.
- Knock judged from a 1 Hz `detectedCylinders` or 5 Hz levels.
- Boost tuned with a clipped MAP, or a protection limit above the sensor ceiling.
- Gear shift or launch timing read from a 10 Hz state channel; several settings changed between two logs.
- A protection trusted while its sensor sits on a fail-safe.
