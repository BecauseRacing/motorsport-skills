# EMU Black: log diagnosis, start, sync, resets, locked or mismatched ECU

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Before reading a start log
- 2. ECU state through a start
- 3. No sync, or sync lost
- 4. Synced, cranks, no start
- 5. Start interlocks: start/stop switch, oil pressure, gearbox, OEM CAN
- 6. Starts, then stalls
- 7. ECU resets during cranking or at key-on
- 8. Password-locked device, wrong firmware or project version
- V2 and Classic differences
- Flaws to look for

From key-on to the first seconds of running. Running faults, cut sources and the bit-mask rule for `injCutSrc` and
`ignError`: [log-diagnosis.md](log-diagnosis.md) (read its sections 1 and 2 first). Trigger set-up and the Scope:
[trigger.md](trigger.md). Start fuel: [fuel-start.md](fuel-start.md). Idle after start: [idle.md](idle.md). V3
(3.061) channel names are the Log definition symbols. Tested formats: `.emublog` (V2) only, on two samples with a
fitted layout; `.emublog3`, `.emulog` and CSV untested, EDL-1 refused ([logging.md](logging.md) sections 11, 12).

## 1. Before reading a start log

- Log from key-on, before cranking. Graph Log data is held temporarily and lost unless saved [pdf: guide3 p73].
  `events` lists the `EMUState`, sync and reset changes of a decoded log; `show` prints the rows around one.
- Rates: `RPM` is logged at 2x the base rate, states and most channels at the base rate, so at about 25 Hz a 200 rpm
  crank gives about 7 rows per revolution [logdef: RPM; help: MiscElements#log_Graph_1] [assumed for the base rate].
  A single tooth or spark is never visible in a log: use the Scope (section 3).
- Check `CLT` with `cltSensorStatus` 1 "OK": every start table runs on CLT, and a failed sensor reads CLT failsafe value
  (default 80 °C) [enum: sensorStatus; def: failSafeCLTValue]. A cold engine started on 80 °C tables gets too little
  fuel.
- Read the Logbook (Tools) after a failure: error codes since its last reset and the watchdog reset count
  [pdf: guide3 p70].

## 2. ECU state through a start

`EMUState` (ECU State) [enum: emuState; help: Enginestart#Enginestart]:

| Value | Text | Meaning |
| --- | --- | --- |
| 0 | UNKNOWN | not documented [pdf: guide3 p17] |
| 1 | INACTIVE | powered, no crank signal, no fuel, no spark |
| 2 | CRANKING | fuel and spark while cranking (about 200 rpm); left when RPM exceeds Cranking threshold |
| 3 | AFTERSTART | running with afterstart enrichment |
| 4 | RUNNING | normal operation |
| 5 | DELAYED TURN OFF | no text; by its name the Delayed turn off hold after ignition off [assumed] |

- Cranking threshold `crankingThreshold` (default 400, unit blank, 100 to 2000) and Engine stall rev limit
  `engineStallRevs` (default 60, 60 to 250), Engine start / Cranking / Parameters [def: crankingThreshold,
  engineStallRevs]. Below the stall limit the ECU stops fuel and spark and returns to INACTIVE
  [help: Enginestart#Cranking/Parameters].
- An engine that runs but never passes the cranking threshold stays in CRANKING on cranking fuel and cranking
  ignition angle: a threshold above the real first-fire RPM looks like a weak start.
- `idleState` 3 "Cranking", then 5 "Afterstart delay" for Idle / Activation / Afterstart delay
  (`idleControlAfterstartDelay`, default 0.5 s), then idle control [enum: idleState; def: idleControlAfterstartDelay;
  help: Idle#Idle].
- **Contradiction**: the guide's status bar says that in CRANKING the dose comes straight from the Cranking fuel table
  [pdf: guide3 p17]; the V3 help says the dose is the normal VE-based dose scaled by Cranking fuel (0 % = no change),
  with the cranking Lambda target [help: Enginestart#Enginestart, Enginestart#Cranking/Crankingfuel1]. The log channel
  `crankingFuelCorrection` (Cranking correction, %, offset -100) fits the help's reading [logdef:
  crankingFuelCorrection] [assumed]; a start log where `pulseWidth` follows `VE` and `lambdaTarget` at constant
  correction settles it ([fuel-start.md](fuel-start.md)).

## 3. No sync, or sync lost

- Look at: `ignSyncStatus`, `ignError`, `triggerErrorCnt`, `camSyncPrimTooth`, `camSyncPresent`, `cam2Present`,
  `cam1SignalLevel`, `cam2signalLevel`, `ignForcedFiltering`, `ignSparkCount`, `dwellError`, `RPM`, `Batt`
  [logdef: ignSyncStatus, triggerErrorCnt, ignForcedFiltering].
- `ignSyncStatus` (Trigger sync status) [enum: emuIgnStatus; help: MiscElements#log_Ignition]:
  - 0 NOSYNC: no signal at the primary trigger input.
  - 1 SYNCHRONISING: primary signal present, decoder trying to sync; with CAM sync used it also waits for the cam.
    No injection and no ignition in this state.
  - 2 SYNCHRONISED: fuel and ignition run.
- `ignError` (Trigger error), V3 Log definition list, options 0 NO ERROR, 1 TOOTH OUT OF RANGE, 2 UNEXPECTED MISSING TOOTH,
  5 FALSE SEC TRIGGER, FILTERED, 6 FALSE PRIM TRIGGER, FILTERED, 7 FALSE CAM2 TRIGGER, FILTERED [enum: ignError].
  The logged value is a bit mask (bit-field list): 1, 2, 16, 32, 64 for these. The help also lists CAM SYNC ERROR 4 and CAM SYNC
  ERROR, TOOTH OUT OF RANGE 8 [help: Functions#Fn1]. The guide's status bar (TERR) shows both CAM SYNC ERROR texts too
  [pdf: guide3 p17]; the Log definition has no entry for them (list values 3 and 4 are unused), so a decoder using the
  definition alone prints mask 4 or 8 as unknown.
- Meanings [help: MiscElements#log_Ignition]:
  - TOOTH OUT OF RANGE: the gap (missing or extra tooth) was not seen where expected: wiring, shielding, edge.
  - UNEXPECTED MISSING TOOTH: a gap seen where none was expected; also trigger wheel run-out. With a VR primary the
    help suggests a 4.7 to 20 kΩ series resistor and the pull-down.
  - FALSE PRIM / SEC / CAM2 TRIGGER, FILTERED: an unexpected pulse on that input was ignored (noise that the filter
    caught).
- `triggerErrorCnt` (Trigger error count) adds 1 per trigger error and wraps from 255 to 0; the unit "%" in the
  definition is meaningless [help: MiscElements#log_Ignition; logdef: triggerErrorCnt].
- `camSyncPrimTooth`: primary tooth after which cam sync happened. On a multitooth primary it must stay constant;
  a wandering value moves the base timing [help: MiscElements#log_Ignition; help2: Ignition_troubleshooting.html].
- `camSyncPresent` / `cam2Present` NO: no signal at all on CAM1 / CAM2; `cam1SignalLevel`, `cam2signalLevel` show
  the pin level (Low, High) [help: MiscElements#log_Ignition, MiscElements#log_Switches].
- `ignForcedFiltering` YES: a low-pass filter is forced on the trigger input, typically with no crank signal
  [help: MiscElements#log_Ignition].
- `dwellError` jumping: angular acceleration or trigger decoding errors [help: MiscElements#log_Ignition].
- Tell apart:
  - NOSYNC while the starter turns: no primary signal (sensor, supply, wiring, sensor type or pull-up).
  - SYNCHRONISING for the whole crank with `camSyncPresent` NO: cam signal missing; with YES: wrong primary type, edge
    or cam pattern, or poor ground routing (the help's list) [help: Ignition#Triggers].
  - Syncs, then drops back during cranking with `ignError` 1 or 2: gap detection on a slow, uneven crank (high
    compression); Cranking gap detection scale and Enable CAM sync tooth window exist for this
    [help: Ignition#Triggers/Primarytrigger] ([trigger.md](trigger.md)).
  - Sync lost while running, `triggerErrorCnt` stepping with `ignError` FALSE ... FILTERED: noise. Look for a load
    switching at the same rows (fan, pump, coils) and shielding grounded at one end only
    [help2: Ignition_troubleshooting.html].
  - Fires and spits but never runs with correct strobe timing: 360° out of phase; the vendor's sign is backfire in
    intake or exhaust, fix with Invert phase ([trigger.md](trigger.md)).
- **The Scope is the tool here** [help: Ignition#Triggers]: configure sensors and trigger, click the blue arrow in the
  Scope window (F5), crank; the bar fills and the capture shows primary, CAM1, CAM2, ignition and injection rows. A
  bar that does not move means no pulses on Primary trigger, CAM1 or CAM2 [pdf: guide3 p52, p54;
  help: MiscElements#log_Scope]. Reading the capture: [trigger-tools.md](trigger-tools.md) Scope tool section.

## 4. Synced, cranks, no start

- Look at: `EMUState`, `RPM`, `CLT`, `crankingFuelCorrection`, `lambdaTarget`, `pulseWidth`, `InjOpeningTime`,
  `injDC`, `TPS`, `IgnAngle`, `ignLockCorr`, `ignSparkCount`, `dwellTime`, `Batt`, `fpumpOutput`, `fuelPressure`,
  `fuelPressureSensorStatus`, `oilPressure`, `injCutSrc`, `fuelCut`, `dsgEngineStartBlock`, `ccEngineStartBlock`.
- **Fuel commanded?** `pulseWidth` above 0 and `fuelCut` NO. `crankingFuelCorrection` (Cranking correction) follows
  Cranking fuel 1/2 at the logged CLT; `lambdaTarget` should equal the cranking Lambda target
  (`crankingLambdaTarget`, default 1.00) [def: crankingLambdaTarget; help: Enginestart#Enginestart]. The prime pulse
  is not in `pulseWidth`; only the Scope shows it [help: Enginestart#Cranking/Primepulse].
- **Pulse width 0 while synced**. Look for:
  - `injCutSrc` set: it names the strategy (Start / stop, Oil press. cut) [enum: injCutSrc].
  - Fuel TPS correction (anti-flood): fuel is suspended with the throttle open
    [help: Enginestart#Cranking/FuelTPScorrection]. A TPS reading high at rest (calibration, or a DBW plate at limp
    position) would cut fuel on every start [assumed].
  - Start delay (`engineStartDelay`, crank revolutions by CLT, default 0) delays the start to build oil pressure;
    with Disable spark when start delay also no spark [help: Enginestart#Cranking/Startdelay,
    Enginestart#Cranking/Parameters; def: engineStartDelay, disSparkWhenCrankDelay].
  - Minimum oil pressure to start (section 5).
  - Disable fuel delivery (`disableFuelDelivery`, Ignition / Triggers / Primary trigger) left on after timing work
    [def: disableFuelDelivery].
- **Spark**: `ignSparkCount` rising = sparks are executed [help: MiscElements#log_Ignition]. `IgnAngle` in CRANKING is
  Cranking ign. angle (`crankingIgnAnlge`, sic, default raw 20 = 10°) [def: crankingIgnAnlge]; `ignLockCorr` YES =
  Ignition angle lock is on [logdef: ignLockCorr; def: lockIgnition]. `dwellTime` comes from Coil dwell time over
  battery voltage ([ignition.md](ignition.md)).
- **Fuel supply**: `fpumpOutput` (Fuel pump state) should be Active at key-on for After start activity
  (`fuelPumpASActivity`, default 0.2 s), then again once RPM is seen; the pump stops when the engine stops
  [def: fuelPumpASActivity; help: Outputs#Fuelpump]. Test pump (Outputs / Fuel pump / Parameters) runs it regardless
  of RPM [help: Outputs#Fuelpump/Parameters]. With Control type "BMW E9x EKP CAN" the pump runs from a CAN frame and
  Output should be None [enum: fuelPumpControlType; help: Outputs#Fuelpump/Parameters]; the duty comes from the EKP
  pump DC table over airflow [def: fuelPumpDC; help: Outputs#Fuelpump]. Log `fuelPumpDC` (Fuel pump DC, %) has no help
  text; that it logs this duty is [assumed] [logdef: fuelPumpDC]. `fuelPressure` (bar) with sensor status OK
  shows whether pressure built; a failed sensor reads Fuel pressure failsafe value (raw 48 = 3.0 bar)
  [def: fuelPressureFailSafe].
- **Main relay**: Outputs / Main relay, output `mainRelayControlOutput`, switched on when the EMU powers up; inactive
  if no output is assigned [def: mainRelayControlOutput; help: Outputs#Mainrelay]. Log `mainRelayStatus` (Main relay
  state, ON/OFF) has no help text [logdef: mainRelayStatus].
- **Battery voltage while cranking**: `Batt` low lengthens dead time (Injectors cal., X battery voltage) and dwell
  (Coil dwell time, X battery voltage); both axes start at 6.0 V by default [def: injOpeningTimeTbl, dwellTime,
  vbattVBins]. Below the first bin the value is held [assumed]. A dip that ends in a `wasReset` step is a reset
  (section 7).
- Next test: strobe on cylinder 1 while cranking against `IgnAngle` proves spark and timing; starting spray in the
  intake that fires proves spark and sync, so fuel delivery is the fault [assumed].

## 5. Start interlocks: start/stop switch, oil pressure, gearbox, OEM CAN

- **Start/Stop switch** (Other / Start/Stop switch): starter relay on an EMU output, start button, optional stop
  button. Autostart time 0 keeps the relay on while the button is held or until the state leaves CRANKING; above 0, for
  that time or until CRANKING ends. With only a start button a second press stops the engine by cutting injectors; the
  stop button must be held for Stop switch timeout [help: Other#StartStopswitch; def: startSwitchEnable,
  stopSwitchTimeout]. The stop shows as `injCutSrc` "Start / stop" [enum: injCutSrc]. No crank at all with the switch
  enabled: Starter output or Start switch input not assigned [assumed]. Its Start delay (`startDelay`, default 0 s) only
  delays the relay after the press [def: startDelay; help: Other#StartStopswitch].
- **Oil pressure start interlock**: Minimum oil pressure to start (`minOilPressureToDeliverFuel`, Engine start /
  Cranking / Parameters, bar /16, default 0 = off): no fuel below it; ignored on an oil pressure sensor error
  [def: minOilPressureToDeliverFuel; help: Enginestart#Cranking/Parameters]. Compare `oilPressure` with it while
  cranking; a gauge-versus-absolute sensor mistake keeps it from ever passing ([sensors.md](sensors.md)).
- **Oil pressure cut after start**: inactive for Oil pressure start delay (default 5 s), then cuts fuel when pressure
  stays under the table (section 6) [def: oilPressureStartDelay; help: Engineprotection#Oilpress_cut/Parameters].
- **Gearbox and cruise control blocks**: `dsgEngineStartBlock` YES = the DSG strategy blocks fuel until its start
  conditions are met (for example brake pressed, selector in P); `ccEngineStartBlock` YES = cruise control blocks the
  start awaiting the brake pedal [help: MiscElements#log_DSG, MiscElements#log_Other]. Check `brakeSwitch`.
  DSG set-up: [gearbox-dsg.md](gearbox-dsg.md).
- **Immobiliser and OEM CAN**: the 3.061 definition has no immobiliser setting outside CAN, Serial / CAN setup.
  Documented cases, all from [help: CANSerial#CANsetup]:
  - Renault Clio 3 RS: the immobiliser frame 0x511 must match the car. Send IMMO code (ID 0x511)
    (`sendClio3ImmoMessage`, CAN, Serial / CAN setup, default on) can be turned off and
    the frame read from the OEM ECU sent by User defined CAN [def: sendClio3ImmoMessage].
  - Alfa Romeo GT 937/947: frame 0x40 read from the OEM ECU, sent by User defined CAN.
  - Fiat Grande Punto 2008 and Fiat 500 streams list "Immo" among the transmitted data and CAN Switch 16 as crank
    request.
  - VW group: the coding sent must match the OEM ECU's, read with a USB-to-CAN interface and Tools / Decode VW
    coding; a mismatch upsets other modules (ABS, ESP).
  A missing or wrong frame shows nowhere in the EMU log; the car's own module refuses the start. CAN bus health:
  `canBUSState`, `canBusOverload`, `CANRxBufferFull` ([log-diagnosis.md](log-diagnosis.md) section 3.12,
  [can.md](can.md)).

## 6. Starts, then stalls

- Look at, over the first 20 s: `EMUState`, `RPM`, `engineRuntime`, `ase`, `Warmup`, `lambdaTarget`, `wboLambda`,
  `lambdaIsValid`, `idleState`, `idleAirflow`, `IgnAngle`, `ignAfterstartLock`, `injCutSrc`, `oilPressure`,
  `engineProtection`, `ignSyncStatus`, `tpsStatusMain`, `ppsStatusMain`, `Batt`, `wasReset`.
- Tell apart by when it dies:
  - At the hand-over from CRANKING: cranking fuel and cranking lambda stop, ASE and warm-up take over. `ase`
    (Afterstart Enrichment, %, 0 = none) at 0 right after start: empty ASE table [logdef: ase; def: aseTbl].
    AFTERSTART ends when ASE reaches 0 % or runtime passes the last ASE bin [help: Enginestart#Afterstart].
  - `ignAfterstartLock` YES: the afterstart ignition lock holds a fixed angle (Lock angle, default 5°) for Lock
    duriation (sic, default 0.8 s), then restores at Angle restore rate [help: Enginestart#Afterstart/Ignitionlock;
    def: afterstartIgnitionLockAngle, afterstartIgnitionLockTime].
  - Idle air: `idleState` 5 holds cranking air for the afterstart delay, then 2 Active [help: Idle#Idle]. RPM sagging
    while `idleState` goes to 2 with low `idleAirflow`: airflow tables ([idle.md](idle.md)).
  - About 5 s after start with `injCutSrc` "Oil press. cut" and `engineProtection` OILP: oil pressure under the cut
    table once the start delay ended [help: Engineprotection#Oilpress_cut/Parameters]. Check
    `oilPressureSensorStatus` and the pressure type before blaming the engine.
  - Throttle status not OK (DBW): motor power off, plate at limp position [help: DBW#DBW]; idle cannot hold.
  - `ignSyncStatus` drops before RPM falls: section 3.
  - `RPM` under Engine stall rev limit: state back to INACTIVE by design (section 2).
  - Not causes in the first seconds: short term trim waits for Min CLT (default 50 °C) and its other conditions;
    lambda guard needs Min RPM (default 3000) [def: shortTermMinClt, lgMinRPM] ([lambda.md](lambda.md)).
- Next test: restart and hold 1500 rpm on the pedal for 20 s. If it survives: idle air or ASE. If it dies at the same
  second: a timed protection; read its source [assumed].

## 7. ECU resets during cranking or at key-on

- `wasReset` (ECU Reset) jumps to 20 at power-on or reset and counts down to 0 (the V2 samples step to 10
  [sample: Dyno.emublog]); `ecuResetCause` 0 Power on,
  1 Watchdog, 2 Software reset, 3 JTAG, 4 Other [help: MiscElements#log_Enginebasic, MiscElements#log_ECU;
  enum: resetCause].
- Power on in mid-crank: the ECU supply fell out. Read `Batt` in the rows before; the starter draw is the usual load.
  Check ECU feed and grounds, the main relay, and Delayed turn off wiring: that strategy needs Battery +12V straight
  from the battery and Ignition +12V from the switch, and drops its hold below 10 V [help: Other#Delayedturnoff].
- Watchdog: uncommon; the vendor asks for log and project [help: MiscElements#log_ECU]. The Logbook counts them
  (WDR cntr) [pdf: guide3 p70].
- `tablesCRCError` or `variablesCRCError` 1 "Data corrupted" after a reset [enum: crc; logdef: tablesCRCError]: no help
  text; read it as damaged calibration in flash and reload the project [assumed].
- A reset during firmware upgrade: restart the device and repeat the upgrade [pdf: guide3 p6].

## 8. Password-locked device, wrong firmware or project version

- **Password (V3)**: Tools / Device password; a padlock in the status bar. After an ECU restart the password is
  needed to connect; the client keeps it for the session; Quick save is disabled. On connect: Quit, Enter password,
  Load package (not yet available), Restore to default (erases all data and the password) [pdf: guide3 p42]. A lost
  password cannot be recovered; only the factory reset remains [pdf: migration p6]. There is no password parameter in
  the V3 project.
- **Client and firmware**: the client talks to older firmware, but an older client does not work with newer firmware;
  use the latest client with the latest firmware [pdf: guide3 p5]. The status bar shows the firmware (FV:)
  [pdf: guide3 p19]; a V3 log carries `fwVersion` [logdef: fwVersion].
- **V2 against V3**: the V3 client detects a V2 device and offers to upgrade it; the V2 client (2.163 or later)
  offers the downgrade from V3 [pdf: migration p3]. A V2 `.emub` is not loaded into V3 directly: File / Import EMU
  BLACK V2 file, then check every importer message; check ignition timing with a strobe after the first start
  [pdf: migration p4]. Correction tables changed from 100 % = no correction (V2) to 0 % (V3) [pdf: migration p8]: an
  import read the wrong way gives double or zero fuel at start.
- **Project newer than the definitions**: a project `version` above 3.061 (web base maps 3.066, 3.069 are encrypted)
  cannot be decoded here ([firmware-versions.md](firmware-versions.md)). A log decoded with another firmware's
  definition shows nonsense in channels after the first changed one ([logging.md](logging.md) section 9).
- Symptoms of a mismatch: states outside their lists, `Batt` far from 12 to 14 V, `RPM` not 0 at key-on in a decoded
  log [assumed]. `match` checks a log against a project.

## V2 and Classic differences

- **Channels**: V2 and Classic logs have `EMUState`, `ignSyncStatus`, `ignError`, `camSyncPrimTooth`,
  `camSyncPresent`, `cam2Present`, `wasReset`, `fuelCut`, `Batt`, `pulseWidth`, `ase` [logdef2: EMUState, ignError,
  wasReset; logdef1: EMUState, ignError, wasReset]. Not in either: `triggerErrorCnt`, `ecuResetCause`,
  `cam1SignalLevel`, `ignForcedFiltering`, `idleState`, `crankingFuelCorrection`, `ignAfterstartLock`,
  `mainRelayStatus`, `dsgEngineStartBlock`, `ccEngineStartBlock`.
- **ECU state**: Classic `emuState` lacks 5 DELAYED TURN OFF [enum1: emuState]. Cranking threshold and stall limit
  sit in Engine start / Parameters, stall limit max 200 in Classic, 250 in V2 [menu2: Engine start/Parameters;
  def1: engineStallRevs; def2: engineStallRevs].
- **Trigger error** `ignError` (V2 and Classic): 0 NO ERROR, 1 TOOTH OUT OF RANGE, 2 UNEXPECTED MISSING TOOTH, 4 CAM
  SYNC ERROR, 5 CAM SYNC ERROR, TOOTH OUT OF RANGE, 8 FALSE SEC TRIGGER, FILTERED, 16 FALSE PRIM TRIGGER, FILTERED
  [enum2: ignError; enum1: ignError]. Not marked bitfield: the values are the codes, 5 has its own text (4 + 1); no
  CAM2 entry. The V3 masks for the same texts differ (section 3): V2 code 16 is FALSE PRIM, V3 mask 16 is FALSE SEC.
  V2 help: FALSE SEC TRIGGER can appear only with Secondary trigger / Advanced filter on
  [help2: Ignition_troubleshooting.html].
- **Fuel pump**: V2 `fpumpOutput`; Classic packs it in `miscOutputs` (list entry 4 FPUMP) [logdef2: fpumpOutput;
  enum1: miscOutputsMask]. After start activity default 0.2 s in both [def2: fuelPumpASActivity;
  def1: fuelPumpASActivity].
- **Interlocks**: Minimum oil pressure to start is absent from `version2_175.xml` and `version1_227.xml`. V2 logs
  `fcrStartStop`, `fcrOilProt` and `atEngineStartBlock` (AT Blocks START) [logdef2: fcrStartStop,
  atEngineStartBlock]; V2 `torqueCorrFlags` has 11 ENGINE START BLOCKED [enum2: torqueCorrectionFlags].
- **CAN**: Classic `canBUSState` 1 MODULE DISCONNECTED means the external CAN module is not on the extension port;
  4 BOOTLOADER [enum1: canBusState; help1: statusBar.html].
- **Password**: V2 and Classic keep it in the project: Enable password protection, Password, Enable log when
  protected (V2 Other / Password protection, Classic Other / Protection) [def2: passwdEnabled, enableLogWhenProtected;
  def1: passwdEnabled]. Without the log option a locked device gives no log [help2: other_passwordprotection.html].
  Both have Logging level when protected (0 Log all, 1 Log limited) [enum2: loggingLevel; enum1: loggingLevel]; in
  Classic 1.161 "Log limited" leaves out ignition angle, injector PW and DC, lambda and AFR targets, cam angles and
  targets, VE [pdf: changelog1 p6]. A lost password: factory reset, all data lost
  [help2: other_passwordprotection.html].
- **Scope**: V2 and Classic need Enable scope in the primary trigger settings [def2: primTriggerEnableScope;
  def1: primTriggerEnableScope] ([trigger.md](trigger.md), [trigger-tools.md](trigger-tools.md)).

## Flaws to look for

- A start log that begins after cranking, or one never saved from the Graph Log.
- Start tables judged while `cltSensorStatus` is not OK: every start table read at the failsafe CLT.
- `ignError` decoded with the Log definition list only: mask 4 or 8 (CAM SYNC ERROR) shows as unknown.
- A V2 or Classic `ignError` 5 read as FALSE SEC TRIGGER.
- `crankingThreshold` above the real first-fire RPM: the engine stays on cranking fuel.
- `disableFuelDelivery` or `lockIgnition` left on after timing work.
- Fuel TPS correction cutting fuel because TPS reads high at rest.
- `minOilPressureToDeliverFuel` set with an oil sensor in the wrong pressure type.
- A reset (`wasReset` step) read as a stall.
- A V2 project loaded without the importer, or imported corrections left on V2's 100 % = none.
