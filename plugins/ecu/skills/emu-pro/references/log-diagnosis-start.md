# EMU PRO: log diagnosis, start, sync, power, CAN and USB logger

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Before reading a start log
- 2. No start
- 3. No sync, or sync lost while running
- 4. Starts, then stalls
- 5. ECU resets and supply voltage
- 6. CAN errors and USB logger states
- 7. Flaws to look for

Faults from key-on to the first minute of running, sync loss at any speed, supply voltage, ECU resets, CAN bus errors
and USB logger states. Running faults and the general method are in [log-diagnosis.md](log-diagnosis.md): read its
sections 1 and 2 first. Trigger
set-up: [trigger.md](trigger.md). Start fuel: [fuel-start.md](fuel-start.md). Idle after start: [idle.md](idle.md).
Each block: look, states, tell apart, likely causes ranked, next test. Log reading is untested against a real file.

## 1. Before reading a start log

- Start the log before cranking (USB logging starts by itself when a drive is present [pdf: howto-usblog p6]).
  Definition defaults: `engine/rpm` 50 Hz, `engine/state` and `trigger/syncState` 10 Hz [def: engine/rpm]
  [def: trigger/syncState]; the default preset logs `cranking/state` and `idle/state` at 5 Hz
  [client: Resources/LogPresets/default.emuprologpreset]. At 250 rpm a 10 Hz channel gets about 2 samples per crank
  turn; raise states to 50 Hz or more for start work [assumed].
- The Scope panel records the trigger edges themselves; a log shows only states and counters [pdf: guide p39-p40].
- `trigger/syncLostCount` replaced "Unexpected missing tooth" in 232.0 [pdf: changelog p8]. The shipped default preset
  still lists `trigger/primary/unexpectedMissingTeeth` and has no row for `syncLostCount`
  [client: Resources/LogPresets/default.emuprologpreset]; check that the project gives it a rate.
- `sensors/clt` at key-on must be the real temperature with `sensors/clt/diagnostics` 1 "OK": every start table runs
  on CLT, and a CLT in error reads the 20.0 °C fail-safe [help: sensors#clt/failSafe] [enum: eSensorDiagnostics].

## 2. No start

- Look: `engine/rpm`, `engine/state`, `cranking/state`, `trigger/syncState`, `fuel/cutSource`,
  `fuel/corrections/source`, `engine/cylinderCutSource`, `fuel/volume`, `fuel/rail1/injPulseWidthAvg`,
  `ignition/angle`, `ignition/angle/source`, `ignition/coils/dwellTime`, `trigger/ignInterventions`,
  `ecu/batteryVoltage`, `sensors/clt`, `sensors/aps` and diagnostics, `dbw/errorFlags`, `outputs/fuelPump/state`,
  `sensors/fuelPress`; GDI: `sensors/fuelHighPress1`, `fuel/rail1/highPressPump/control1/source`.
- States [enum: eCrankingState]: -4=Blocked: gearbox safety condition; -3=Blocked: clutch switch active required;
  -2=Blocked: brake switch active required; -1=Blocked: accelerator position fuel cut; 0=Inactive; 1=Start delay;
  2=Active. `engine/state` [enum: eEngineState]: 0=Inactive; 1=Cranking; 2=Running. Fuel cut bits that matter here
  [enum: eFuelCutSource]; 0 Cranking, 4 DBW safety check, 5 Stop engine switch, 6 Oil pressure protection, 8 High
  pressure fuel pump cranking, 10 Delayed turn off.
- Tell apart:
  - `engine/rpm` 0 while the starter turns, or `trigger/syncState` below 5 "Synced": section 3.
  - Synced, `cranking/state` negative: the state names the block. -1: pedal above `cranking/fuelCutAcceleratorMin`
    (default 90 %, flood clear); on DBW cars check the pedal calibration. -2, -3: `cranking/requiresBrake`,
    `requiresClutch`. -4: `cranking/gearboxSafetyCondition` (DSG, automatic, GM 8L) [help: cranking#fuelCutAcceleratorMin]
    [help: cranking#requiresBrake] [def: cranking/gearboxSafetyCondition].
  - State 1 "Start delay" for long: `cranking/startDelay` (a table since 220.1) [pdf: changelog p17]. When fuel cut bit
    0 "Cranking" is set is not documented; the start delay is the documented no-fuel window [help: cranking#startDelay].
  - Bit 4 "DBW safety check": an APS or TPS error with `dbw/apsTpsErrorBehaviour` 0 "Disable DBW and fuel cut"
    [def: dbw/apsTpsErrorBehaviour]; read `dbw/errorFlags` ([log-diagnosis.md](log-diagnosis.md) section 3.6).
  - Bit 5: `switches/stopEngine` active [def: switches/stopEngine]. Bit 10: delayed turn off running [help: ecu#delayedTurnOff].
  - Bit 8 on GDI: cranking behaviour "Build pressure min" cuts injectors until `startUpRailPressureMin` (default 50 bar)
    or `crankingFuelCutTimeout` (default 2.0 s); pump source 2 "Cranking build pressure min" [help: fuel#eHighPressPumpCranking]
    [enum: eHighPressCtrlSource]. Rail pressure that never rises: pump valve output, delivery angle table, first lobe
    TDC offset, `crankingWaitForSynchronization` ([gdi.md](gdi.md) sections 9-11).
  - Fuel commanded (`fuel/volume` and pulse width above 0, no cut bit) and no firing: spark. `ignition/angle/source`
    3 "Cranking" with `cranking/ignitionAngle`; 6 "Ignition lock" means the lock is on [enum: eIgnitionAngleSource].
    Coil type and assignment ([ignition.md](ignition.md) section 3); `trigger/ignInterventions` rising means coil on-time
    timeouts [help: trigger#ignInterventions].
  - Wet plugs: cranking fuel too high at the logged CLT, or CLT on its fail-safe. Cranking fuel is `cranking/volumetricEff`
    (X `sensors/tps1`), `cranking/lambdaTarget` and `cranking/fuelVolumeCorr` (X revolutions after delay, Y CLT)
    [help: cranking#volumetricEff] [def: cranking/fuelVolumeCorr]; a hot row above 0 % floods hot starts.
  - Fires and spits but never runs with a correct strobe: 360 deg out; Invert engine phase
    [help: trigger#secondary/invertEnginePhase]. A strobe on the crank cannot show it.
  - `outputs/fuelPump/state` 0 "Inactive" or `sensors/fuelPress` near 0 kPa g: supply; priming runs 1.0 s after ECU
    start by default [def: outputs/fuelPump/primingTime].
  - `ecu/batteryVoltage` low while cranking: dead time (X battery voltage) and dwell (X battery voltage) both depend on
    it [def: fuel/rail1/injSetup/deadTime] [def: ignition/coils/dwellTime].
- Likely causes, ranked [assumed]: sync or trigger; a block state or cut bit; phase 360 deg out; fuel quantity at the
  logged CLT; spark energy or coil wiring.
- Next test: strobe while cranking against `ignition/angle` (proves spark and timing); starting fluid in the intake: it
  fires on fluid but not on fuel, so delivery is the fault, not spark or sync.

## 3. No sync, or sync lost while running

- Look: `trigger/syncState`, `engine/rpm`, `trigger/primary/samples`, `trigger/secondary/samples`,
  `trigger/secondary/syncs`, `trigger/secondary/syncFullCycleTooth`, `trigger/syncLostCount`, `trigger/stopsCount`,
  `trigger/primary/rejectedSpikes`, `trigger/secondary/rejectedSpikes` (1 Hz in the default preset),
  `trigger/ignInterventions`, `trigger/ignLastIntervention`, `ignition/coils/dwellTime/errorMax` and `errorCyl1`..,
  `trigger/queueFullCount` [def: trigger] [client: Resources/LogPresets/default.emuprologpreset].
- States [enum: eSyncState] [help: trigger#syncState]: 0=No sync (nothing on the primary); 1=Skipping time (Initial
  reading delay, default 10 ms); 2=Skipping impulses; 3=Searching (counting teeth for sync); 4=Primary synced (crank
  synced, waiting for the secondary); 5=Synced (events generated).
- Tell apart:
  - 0 with `primary/samples` flat: no crank signal. Crank input is Digital 1 only; Hall uses a fixed 2.5 V threshold;
    VR on Digital 1 sets its threshold automatically [help: trigger#primary/sensorInput] ([trigger.md](trigger.md) section 2).
  - 3 "Searching" forever with `primary/samples` rising: pattern, teeth count or edge wrong, or the gap not seen while
    the crank slows on compression; gap detection 1 "High compression ratio decoder" exists for N-1, N-2, N-3 and
    FA24DIT [help: trigger#primary/pattern/gapDetection].
  - 4 without 5: the cam is not recognised. `secondary/samples` flat: input, sensor type, pull, VR threshold table
    `trigger/camshaftsVrThreshold` (default 1.0 V) [def: trigger/camshaftsVrThreshold]. Samples rising but `syncs` flat:
    pattern, factor Value or window ([trigger.md](trigger.md) section 4). Above `disableSyncAboveRPM` the cam is ignored.
  - `syncFullCycleTooth` at or next to tooth 0 or the gap: the cam edge sits on the gap; use the other edge or move the
    window [help: trigger#secondary/syncFullCycleTooth].
  - Running, `syncLostCount` rising at steady RPM: since 232.0 the decoder drops sync and re-syncs when it sees
    interference on the primary input [pdf: changelog p6, p7]; with `rejectedSpikes` rising it is noise: shield, grounds,
    `sensorPulseDurationMin` (5 µs), input filter. Legacy firmware 216.x, 225.x, 226.x below .7 lacks the later noise
    fixes [pdf: changelog p2, p12].
  - `stopsCount` rises when more than 200 ms passes between two primary teeth [help: trigger#stopsCount].
  - `ignInterventions` rising: an ignition output stayed on too long (trigger errors or software); `ignLastIntervention`
    is the firing position [help: trigger#ignLastIntervention].
  - Large `dwellTime/errorCylN` on the cylinders near the gap: wrong trigger edge on a gapped wheel
    [help: ignition#coils/dwellTime/errorCylS].
  - `queueFullCount` above 0: development value that should stay 0 [help: trigger#queueFullCount].
- Likely causes, ranked [assumed]: wiring, pull or sensor type; edge; pattern or teeth count; noise; cam window.
- Next test: Scope while cranking (Get scope data, run the starter, stop when the graph appears), "f" button for the
  factors, compare with the pattern table [pdf: guide p39-p40] ([trigger.md](trigger.md) sections 3, 8).

## 4. Starts, then stalls

- Look over the first 20 s: `engine/rpm`, `engine/state`, `engine/runTime`, `idle/state`, `idle/airFlow`,
  `idle/ignition/angle`, `ignition/angle/source`, `fuel/corrections/source`, `fuel/cutSource`, `sensors/lambda1` and
  diagnostics, `fuel/lambdaTarget`, `sensors/clt`, `engine/protection/oilPressState`, `sensors/oilPress`,
  `dbw/errorFlags`, `trigger/syncState`; GDI: `fuel/rail1/highPressTarget/error1`,
  `fuel/rail1/highPressPump/control1/source`.
- States: `idle/state` [enum: eIdleState] 2=Cranking air flow, 3=Afterstart delay, then 5, 6, 9 or 10 (control);
  `oilPressState` [enum: eEngProtOilPressState] -2=Blocked: sensor error, -1=Blocked: engine runtime low, 0=Disabled,
  1=Inactive, 2=Active: pressure low, 3=Active: pressure high, 4=Active: low pressure switch.
- Tell apart by when it dies:
  - When RPM passes `cranking/engineRpmMax` (500 rpm default): cranking VE, lambda and volume correction stop; after-start
    (X runtime 0, 2, 4 s, Y CLT, default all 0 %) and warm-up take over [help: cranking#engineRpmMax]
    [def: fuel/corrections/afterStart]. Lean dip without bit 2 "Afterstart" in `fuel/corrections/source`: after-start
    empty. An engine that idles below `engineRpmMax` is detected late.
  - Idle air: `idle/state` 3 holds the cranking air for `afterstartDelay` (0.3 s default), then control starts
    [help: idle#activation/afterstartDelay]. RPM falls while `idle/ignition/angle` sits at Max: too little air
    (`idle/airFlow/base`), or air flow control off (default) ([idle.md](idle.md) section 1).
  - About 6 s: oil pressure protection, blocked for `oilPressEngRuntimeMin` (5.0 s), then active after
    `oilPressDiagDelay` (1.0 s); state 2, 3 or 4 with fuel cut bit 6. Reset method 1 or 2 needs an engine stop or a
    power cycle [def: engine/protection] ([protection.md](protection.md) section 4). Oil reading near 100 kPa high or
    low: gauge versus absolute set-up ([sensors.md](sensors.md) section 4).
  - About 1.5 to 2 s on GDI: "Pump off" keeps delivery off for `crankingFuelCutMaintainTime` (1.5 s) after start;
    "Build pressure min" times out at 2.0 s [help: fuel#eHighPressPumpCranking]. `error1` (target minus measured)
    large and positive: pump not delivering ([log-diagnosis.md](log-diagnosis.md) section 3.3).
  - Up to 2 s with fuel cut bit 4: APS on a CAN source stays in 2 "Initialization" for up to 2 s, then becomes a CAN
    timeout error [help: sensors#eApsDiagnostics].
  - `trigger/syncState` drops before RPM falls: section 3.
  - Not causes here: short term trim waits for 50 s runtime and 65 °C CLT by default, lambda guard for 3000 rpm and
    5.0 s [def: fuel/shortTermTrim/engRuntimeMin] [def: engine/protection/lambdaGuardEngRpmMin].
- Likely causes, ranked [assumed]: idle air at the hand-over; after-start fuel; oil protection set-up; GDI rail
  pressure; DBW initialisation.
- Next test: restart and hold 1500 rpm on the pedal for 20 s. It survives: idle air or after-start; it dies at the same
  second: a timed protection or cut (read its bit).

## 5. ECU resets and supply voltage

- Look: `ecu/batteryVoltage` (filtered, `batteryVoltageFilter` default 30 ms), `ecu/batteryVoltageUnfiltered`,
  `ecu/resetCount`, `ecu/resetCause`, `ecu/boardTemperature`, `ecu/fiveVoltSourceA`, `ecu/cpuLoad`,
  `ecu/cpuOverruns`, `resources/hbridges1/state`.., `ecu/knockChipState`, `ecu/delayedTurnOff/active`
  [def: ecu] [help: ecu#batteryVoltage].
- States: `ecu/resetCause` bits [enum: eResetCause]: 0 POR, 1 BOD, 2 EXT, 3 WDT, 4 JTAG, 5 BOD33, 6 CLIENT,
  7 CPUERR. The help has no text for the reset channels; BOD and BOD33 as brown-out and WDT as watchdog follow common
  microcontroller naming [assumed]. `resetCount` and `resetCause` default to 1 Hz [def: ecu/resetCause]; whether the
  count clears at power-on is not documented.
- Tell apart:
  - `resetCount` steps mid-log: the ECU restarted. With BOD or BOD33: a supply dip; read `batteryVoltageUnfiltered`
    at that moment. With WDT: firmware or driver fault; 115.2 and 116.2 fixed watchdog resets from H-bridge
    initialisation [pdf: changelog p24, p25]. CLIENT: probably a reset from the client (Reboot device) [assumed].
  - Voltage dips in step with fans, pump or starter: supply wiring and grounds. Operating range 6 to 22 V
    [pdf: manual p4]; there is no over- or under-voltage cut [def: ecu] ([protection.md](protection.md) section 10).
    H-bridge state bit 11 "Undervoltage" [enum: eHbridgeErrors].
  - Several sensors wrong together with `fiveVoltSourceA` off 5.00 V: shared 5 V supply or sensor ground.
  - `boardTemperature` has no limit action [def: ecu/boardTemperature]. `cpuOverruns` has no description; read a rise
    only as a hint [assumed].
  - Chip states: `knockChipState` -2 "Chip error", -1 "SPI error"; injector driver chips (`eMC33816ChipState`) and
    `boardGpioState` bits 0-3 "Chip 1-4 error" [enum: eKnockChipState] [enum: eMC33816ChipState] [enum: eBoardGpioState].
  - Fuel error that follows voltage: dead time over battery voltage; misfire that follows it: dwell base over battery
    voltage ([fuel.md](fuel.md) section 5, [ignition.md](ignition.md) section 4).
- Likely causes, ranked [assumed]: supply and grounds; a load on a shorted output; firmware.
- Next test: log `batteryVoltageUnfiltered` at 100 Hz or more while switching fan, pump and lights; a dip that matches
  the reset time names the load.

## 6. CAN errors and USB logger states

- CAN: `communication/can1/errors`, `can2/errors` bits [enum: eCanBusErrors]: 0 Bus off, 1 Acknowledge, 2 Form, 3 CRC,
  4 Stuffing, 5 Bit, 6 Passive mode, 7 Bus off mode; `transmissionErrors`, `receptionErrors` (1 Hz) [def: communication/can1].
  Client status words: `ack` adapter alone on the bus or CANH/CANL broken or swapped; `bitrec` no terminator; `bitdom`
  CANH and CANL shorted; `stuff`/`form` devices at different bit rates; `bit` two devices sending one ID with different
  data [pdf: guide p16]. CAN 1 is fixed at 1 Mbps; CAN 2 defaults to 500 kbps [pdf: manual p4].
- Device side: APS -11 "Error: CAN communication timeout", sensors -8 "Error: CAN IO error", SENT -2 "Error: CAN
  communication timeout" [enum: eApsDiagnostics] [enum: eSentInterfaceDiag]. A receive channel with `holdPrevious` keeps
  its last value after a timeout ([can.md](can.md)). ID conflicts: `emupro_can.py conflicts`.
- USB logger: `logger/flashDrive/state` [enum: eFlashDriveState]: -3=Memory too slow; -2=Memory is full;
  -1=Unrecognized file system; 0=Disconnected; 1=Accessing USB; 2=Testing memory; 3=Memory not ready; 4=Mounting file
  system; 5=Waiting; 6=Saving. Healthy start: Disconnected, Accessing USB, Saving; D+ and D- swapped: Disconnected,
  Accessing USB, Disconnected, no change [pdf: howto-usblog p9]. Overload: `bufferUsageMax` near 100 %, `memoryTooSlow` 1,
  state -3 [help: logger#flashDrive/bufferUsageMax]; lower the rates or use a drive graded A or B.
- A gap in a USB log with state not 6: nothing was written then ([logging.md](logging.md) section 12).

## 7. Flaws to look for

- A start log begun after cranking, or with states at 5 to 10 Hz.
- `syncLostCount` without a log rate because the old default preset was applied.
- CLT on its fail-safe during start work: every start table read at 20.0 °C.
- Crank, after-start and warm-up tables changed together between two attempts.
- `fuelCutAcceleratorMin` at or below the pedal position used while cranking a DBW car.
- Oil pressure protection blamed on the engine before the sensor's gauge or absolute type was checked.
- Trigger settings changed without a Scope capture showing why.
- A reset read as a stall: check `resetCount` before tuning fuel or idle.
- A USB log with gaps read as continuous: check `logger/flashDrive/state` 6 "Saving" through the session.
