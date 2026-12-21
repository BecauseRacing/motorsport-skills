# EMU Black: log channels (V3 3.061), part 2

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Channel tables, groups Overrun to WBO
- 2. State texts of all paramlists (enums)
- 3. V2 and Classic differences
- Flaws to look for

Part 1 ([log-channels.md](log-channels.md)) explains the line format and holds the groups ALS to Outputs plus the help
notes ([log-channels-notes.md](log-channels-notes.md)). File structure and logs: [logging.md](logging.md).

## 1. Channel tables, groups Overrun to WBO

Same format as part 1: `symbol | display name | unit | /divider | storage | note | V2 C`.

### Overrun (2) [help: MiscElements#log_Overrun]
overrunFuelCorrection | Overrun fuel corr. | % | /1 | ubyte | off -100 | -
overrunStatus | Overrun status | % | /1 | ubyte:4 | enum overrunStatus | -
### Paddle shift (9) [help: MiscElements#log_Paddleshift]
paddleShiftStates | Paddle shift states |  | /1 | ubyte | enum paddleShiftStates, x4 | -
paddleShiftUp | Paddle up |  | /1 | ubyte:1 | enum yesNo | 2
paddleShiftDown | Paddle down |  | /1 | ubyte:1 | enum yesNo | 2
nSwitch | N switch |  | /1 | ubyte:1 | enum yesNo | -
rSwitch | R switch |  | /1 | ubyte:1 | enum yesNo | -
paddlePerformingDownShift | Performing downshift |  | /1 | ubyte:1 | enum yesNo | -
paddlePerformingUpShift | Performing upshift |  | /1 | ubyte:1 | enum yesNo | -
paddleHoldSwitches | Paddle hold switches |  | /1 | ubyte:4 | enum paddleHoldSwitches | -
paddleShiftStatus | Paddle shift status |  | /1 | word:4 | enum psStatus | -
### Pit limiter (3) [help: MiscElements#log_Pitlimiter]
pitLimiterTorqueReduction | Pit limiter cut | % | /1 | ubyte |  | 21
pitLimiterActive | Pit limiter state |  | /1 | ubyte:1 | enum outputState | 21
pitLimitSpeedTarget | Pit limiter speed target | km/h | /1 | ubyte |  | -
### Pressure (10) [help: MiscElements#log_Pressure]
oilPressure | Engine oil pressure | bar | /16 | ubyte | prec 1 | 21
fuelPressure | Fuel pressure | bar | /16 | ubyte | prec 1 | 21
acPressure | AC Pressure | kPa | /1 | word |  | 21
backPressure | Back pressure | bar | /32 | ubyte |  | 2
diffOilPressure | Differential oil pressure | bar | /8 | ubyte | prec 0 | 2
nitrousPressure | Nitrous pressure | bar | /1 | ubyte |  | -
coolantPressure | Coolant pressure | kPa | /1 | ubyte |  | 2
crankCasePressure | Crankcase pressure | kPa | /1 | ubyte |  | 2
wastegateDomePressure | Wastegate dome pressure | kPa g | /1 | word |  | -
preThrottleBoostPressure | Pre throttle boost pressure | kPa g | /1 | word |  | -
### PWM (2) [help: MiscElements#log_PWM]
pwmOutputDC | PWM1 DC | % | /1 | ubyte |  | 21
pwm2OutputDC | PWM2 DC | % | /1 | ubyte |  | 2
### Rev limiters (4) [help: MiscElements#log_Revlimiters]
revLimiterTargetSource | Rev. limiter target source |  | /1 | ubyte:4 | enum revLimiterSource | -
activeRevLimiter | Active rev. limiter |  | /1 | ubyte:3 | enum activeRevLimiter | -
revLimiterTarget | Rev. limiter target | RPM | /1 | word |  | -
canBusRevLimiterTarget | Rev limiter target CAN BUS | RPM | /1 | word |  | -
### Rev matching (4) [help: MiscElements#log_Revmatching]
revMatchEnable | Rev. match active |  | /1 | ubyte:1 | enum yesNo | 2
revMatchGear | Rev. match gear target |  | /1 | ubyte:4 |  | 2
revMatchArmed | Rev. match armed |  | /1 | ubyte:1 | enum yesNo | 2
revMatchTargetRPM | Rev. match RPM target | rpm | /-100 | ubyte |  | 2
### Rolling start (4) [help: MiscElements#log_Rollingstart]
ralTarget | Rolling start target | rpm | /1 | word |  | 21
ralIgnition | Rolling start ign. correction | ° | /2 | sbyte |  | 21
ralState | Rolling start state | kPa | /1 | ubyte:2 | enum ralState | -
ralFuelCorr | Rolling start fuel corr. | % | /1 | sbyte |  | -
### Sensors (30) [help: MiscElements#log_Sensors]
cltSensorStatus | CLT status |  | /1 | word:3 | enum sensorStatus | -
iatSensorStatus | IAT status |  | /1 | word:3 | enum sensorStatus | -
acEvapSensorStatus | AC evap status |  | /1 | word:3 | enum sensorStatus | -
preICTempSensorStatus | Pre IC temp. status |  | /1 | word:3 | enum sensorStatus | -
diffTempSensorStatus | Diff. oil temp. status |  | /1 | word:3 | enum sensorStatus | -
fuelTemppSensorStatus | Fuel temp. status |  | /1 | word:3 | enum sensorStatus | -
gearboxOilTempSensorStatus | Gearbox oil temp. status |  | /1 | word:3 | enum sensorStatus | -
powerSteeringSensorStatus | Power steering fluid temp. status |  | /1 | word:3 | enum sensorStatus | -
oilPressureSensorStatus | Engine oil pressure status |  | /1 | word:3 | enum sensorStatus | -
fuelPressureSensorStatus | Fuel press. status |  | /1 | word:3 | enum sensorStatus | -
oilTempSensorStatus | Engine oil temp. status |  | /1 | word:3 | enum sensorStatus | -
diffOilPressureSensorStatus | Diff. oil press. status |  | /1 | word:3 | enum sensorStatus | -
coolantPressureSensorStatus | Coolant fluid press. status |  | /1 | word:3 | enum sensorStatus | -
crankcasePressureSensorStatus | Crankcase press. status |  | /1 | word:3 | enum sensorStatus | -
postICTemperatureStatus | Post IC temp. status |  | /1 | word:3 | enum sensorStatus | -
backPressureSensorStatus | Back press. status |  | /1 | word:3 | enum sensorStatus | -
acPressureSensorStatus | AC press. status |  | /1 | word:3 | enum sensorStatus | -
mapPressureSensorStatus | MAP status |  | /1 | word:3 | enum sensorStatus | -
baroPressureSensorStatus | BARO status |  | /1 | word:3 | enum sensorStatus | -
brakeFluidTemperatureStatus | Brake fluid temp. status |  | /1 | word:3 | enum sensorStatus | -
cylHeadTemp{1..2}Status | Cyl. head temp. {1..2} status |  | /1 | ubyte:3 | enum sensorStatus | -
ambientTemperatureStatus | Ambient temp. status |  | /1 | ubyte:3 | enum sensorStatus | -
tpsStatusMain | TPS main status |  | /1 | word:3 | enum tpsStatus | -
tpsStatusCheck | TPS check status |  | /1 | word:3 | enum tpsStatus | -
ppsStatusMain | PPS main status |  | /1 | word:3 | enum tpsStatus | -
ppsStatusCheck | PPS check status |  | /1 | word:3 | enum tpsStatus | -
preThrottleBoostSensorStatus | Pre throttle boost sensor status |  | /1 | ubyte:3 | enum sensorStatus | -
ewgPosSensorStatus | EWG pos sensor status |  | /1 | ubyte:4 | enum sensorStatus | -
nitrousPressureSensorStatus | Nitrous pressure status |  | /1 | ubyte:4 | enum sensorStatus | -
### Switches (20) [help: MiscElements#log_Switches]
switchState{1..3} | Switch {1..3} |  | /1 | ubyte:1 | enum onOff | 2
brakeSwitch | Brake pedal switch |  | /1 | ubyte:1 | enum yesNo | 2
clutchPedal | Clutch pedal switch |  | /1 | ubyte:1 | enum yesNo | 2
cam2signalLevel | CAM2 input level |  | /1 | ubyte:1 | enum signalLevel | -
cam1SignalLevel | CAM1 input level |  | /1 | ubyte:1 | enum signalLevel | -
btSwitch{8,7,6,5,4,3,2,1} | BT switch {8..1} |  | /1 | ubyte:1 |  | -
rotarySwitchBT{2,1,4,3} | Rotary switch BT {2,1,4,3} |  | /1 | ubyte:4 |  | -
rxSwitch | Rx switch (active high) |  | /1 | ubyte:1 | enum yesNo | -
### Switches CAN (20) [help: MiscElements#log_SwitchesCAN]
canSwitch{1..20} | CAN Switch {1..20} |  | /1 | ubyte:1 | enum onOff | ~2
### Switches latching (4) [help: MiscElements#log_Switcheslatching]
lswitchState | Latching SW1 |  | /1 | ubyte:2 | enum lSwitchState | -
lswitchState{2..4} | Latching SW{2..4} |  | /1 | ubyte:2 | enum lSwitchState | -
### Switches MUX (4) [help: MiscElements#log_SwitchesMUX]
muxSwitch{1..3} | MUX switch {1..3} |  | /1 | ubyte:1 | enum onOff | 2
switchesRawVoltage | Mux switch voltage raw | V | /51 | ubyte |  | 2
### Switches rotary (9) [help: MiscElements#log_Switchesrotary]
rotarySwitch2 | Rotary switch 2 |  | /1 | word:4 |  | -
rotarySwitch{1,3,4,5} | Rotary switch {1..5} |  | /1 | ubyte:4 |  | -
rotarySwitchCAN{1..4} | Rotary switch CAN {1..4} |  | /1 | ubyte:4 |  | -
### Switches user (8) [help: MiscElements#log_Switchesuser]
userSwitch{1..8} | User switch {1..8} |  | /1 | ubyte:1 | enum onOff | -
### Tables (8) [help: MiscElements#log_Tables]
ffBlendIgn | FF Blend Ign. | % | /2 | ubyte |  | 21
ffBlendAFR | FF Blend Lambda | % | /2 | ubyte |  | 21
ffBlendCrankingFuel | FF Blend Cranking Fuel | % | /2 | ubyte |  | 21
ffBlendWarmup | FF Blend Warmup | % | /2 | ubyte |  | 21
ffBlendASE | FF Blend ASE | % | /2 | ubyte |  | 21
overrunIdx | Overrun tables index |  | /1 | ubyte:1 | enum tableIdx | -
veTableIdx | VE table index |  | /1 | ubyte:1 | enum tableIdx | -
ffBlendVE | FF Blend VE | % | /2 | ubyte |  | 21
### TC (8) [help: MiscElements#log_TC]
tcStatus | TC status |  | /1 | ubyte:4 | enum tcStatus | -
tcdRPM | TC dRPM | revs/s | /10 | word |  | 21
tcdRPMRaw | TC dRPM Raw | revs/s | /10 | word |  | 21
tcTorqueReduction | TC torq. reduction | % | /2 | ubyte |  | 21
tcAdjPos | TC user rotary pos |  | /1 | ubyte |  | 21
tcIntervention | TC intervention |  | /1 | ubyte:1 | enum yesNo | 2
tcSlip | TC slip |  | /10 | word |  | 2
tcSlipTarget | TC slip target | % | /10 | word |  | 2
### Temperature (11) [help: MiscElements#log_Temperature]
acEvap | AC EVAP temp. | °C | /1 | sbyte |  | 21
preICTemperature | Pre IC temperature | °C | /1 | ubyte | off -40, prec 0 | 2
powerSteeringTemperature | Power steering fluid temp | °C | /1 | ubyte | off -40, prec 0 | 2
gearBoxOilTemp | Gearbox oil temperature | °C | /1 | ubyte | off -40, prec 0 | 2
diffOilTemp | Differential oil temperature | °C | /1 | ubyte | off -40, prec 0 | 2
postICTemperature | Post IC temperature | °C | /1 | ubyte | off -40, prec 0 | -
brakeFluidTemperature | Brake fluid temperature | °C | /1 | ubyte | off -40, prec 0 | -
oilTemperature | Engine oil temperature | °C | /1 | ubyte | off -40, prec 0 | 21
ambientTemperature | Ambient temperature | °C | /1 | ubyte | off -40, prec 0 | -
cylHeadTemp{1..2} | Cylinder head temp. {1..2} | °C | /1 | ubyte |  | -
### Timers (9) [help: MiscElements#log_Timers]
timer{1..2} | Timer {1..2} | s | /10 | ubyte |  | 21
timerFuelEnrich | Timer fuel corr. | % | /1 | ubyte | off -100 | 21
timerBoostCorr | Timer boost corr. | % | /1 | ubyte | off -100 | 21
timerIgnCorr | Timer ign. corr. | ° | /2 | sbyte |  | 21
dragRaceTimer | Drag race timer | s | /10 | ubyte |  | -
activeTimers | Active timers |  | /1 | ubyte:3 | enum activeTimers | -
nitrousStage{1..2}State | Nitrous stage {1..2} state |  | /1 | ubyte:3 | enum nitrousStageState | -
### Trans-brake (2) [help: MiscElements#log_Trans_brake]
transBrakeState | Trans-brake state |  | /1 | ubyte:2 | enum transBrakeState | -
hbridge2Mode | HBRIDGE 2 mode |  | /1 | ubyte:2 | enum hbridge2Mode | -
### Vss and gears (12) [help: MiscElements#log_Vssandgears]
undrivenSpeed | Undriven axle speed | km/h | /16 | word |  | 2
vssDrivenAxleInputFreq | Driven axle input frequency | Hz | /16 | word |  | -
vssSpeed | Vehicle Speed | km/h | /16 | word | prec 0 | 21
gearRatio | Gear speed to RPM ratio |  | /4096 | word | prec 4 | 21
gear | Gear | Gear | /1 | sbyte |  | 21
wheelSpeedFL | Wheel speed FL | km/h | /16 | word |  | 21
wheelSpeedFR | Wheel speed FR | km/h | /16 | word |  | 21
wheelSpeedRL | Wheel speed RL | km/h | /16 | word |  | 21
wheelSpeedRR | Wheel speed RR | km/h | /16 | word |  | 21
gpsSpeed | GPS speed | km/h | /-2 | ubyte |  | 2
drivenSpeed | Driven axle speed | km/h | /16 | word |  | 2
vssNonDrivenAxleInputFreq | Non-driven axle input frequency | Hz | /16 | word |  | -
### VVT (11) [help: MiscElements#log_VVT]
cam{1..2}Angle | VVT CAM{1..2} angle | ° | /2 | sword | interp | 21
cam{1..2}ValveDC | VVT CAM{1..2} solenoid DC | % | /1 | ubyte | interp, prec 1 | 21
cam{1..2}AngleTarget | VVT CAM{1..2} angle target | ° | /2 | sword | interp, prec 1 | 21
vtecOn | VTEC active |  | /1 | ubyte:1 | enum yesNo | 21
vvt1Status | VVT CAM1 status |  | /1 | ubyte:3 | enum vvtStatus | -
vvt2Status | VVT CAM 2 status |  | /1 | ubyte:3 | enum vvtStatus | -
cam{1..2}Idx | VVT CAM{1..2} table index |  | /1 | ubyte:1 | enum tableIdx | -
### WBO (12) [help: MiscElements#log_WBO]
riADC | WBO IP ADC | V | /51 | ubyte | x2 | -
wboRI | WBO RI | V | /51 | ubyte |  | 21
wboHeaterDC | WBO Heater DC | % | /1 | percent7 |  | 21
wboVS | WBO VS | V | /51 | ubyte | prec 3 | 21
wboIPMeas | WBO IP Meas. | mA | /1024 | sword |  | 21
wboAFR | AFR | AFR | /10 | ubyte |  | 21
wbo2AFR | AFR 2 | AFR | /10 | ubyte |  | 2
wboCalibration | WBO is calibrating |  | /1 | ubyte:1 | enum yesNo | -
lambdaIsValid | Lambda is valid |  | /1 | ubyte:1 | enum yesNo | 2
wboTemperature | WBO sensor temperature | °C | /4 | word | prec 1 | -
wboLambda | Lambda 1 | λ | /1024 | word |  | 21
wboLambda2 | Lambda 2 | λ | /1024 | word |  | -

## 2. State texts of all paramlists (enums)

58 `<paramlist>` elements of `version3_061.xml` [logdef: tblSet]. Format `value=text`, texts exactly as in the file
(case and typos kept). Square brackets hold the channels that use the list.

**Bit sets.** A list marked `(bitfield=1)` is a bit set, not a code: 0 = none, option N = bit 2^(N-1), and several bits
can be set at once (Fuel cut source 1 = 8200 is Rev limiter 8 plus Overrun 8192). The V3 help prints the masks for
14 of the 15 lists: `checkEngine`, `engineProtection`, `injCutSrc`, `injCutSrc2`, `sparkCutSrc`, `ignError`,
`injOutputs`, `auxOutputs`, `knockCylindersBits`, `dbwOverride`, `dbwHWState`, `paddleShiftStates`,
`paddleHoldSwitches`, `activeTimers` [help: Functions#Fn1]. Not printed: `muxSwitch`, which no channel uses. Each
list's masks follow from its own numbers (`injCutSrc2` has no option 3, so Cut over RPM, option 4, is 8). The help
also prints masks the 3_061 lists lack: `checkEngine` DSG 4096, `ignError` CAM SYNC ERROR 4 and CAM SYNC ERROR,
TOOTH OUT OF RANGE 8 [help: Functions#Fn1; enum: checkEngine, ignError]. Lists without the attribute are codes. The
V3 guide prints the check engine texts without DSG, as the enum does, and the engine protection codes
[pdf: guide3 p18; enum: checkEngine, engineProtection].

- `tblSet` [alsTablesSet]: 0=1, 1=2
- `edlBTState` [edlBTState]: 0=Not connected, 1=Initialisation, 2=Working, 3=Error
- `edlSDCardState` [edlSDCardState]: 0=No card, 1=Mounting, 2=Idle, 3=Recording, 4=Card error
- `lambdaGuardStatus` [lambdaGuardStatus]: 0=Disabled, 1=Active, 2=Lean cond. waiting, 3=Not active, 4=RPM not in
  range, 5=MAP not in range, 6=TPS not in range, 7=WBO sensor not valid, 8=CLT too low, 9=Transient fuel
- `resetCause` [ecuResetCause]: 0=Power on, 1=Watchdog, 2=Software reset, 3=JTAG, 4=Other
- `nitrousStageState` [nitrousStage1State, nitrousStage2State]: 0=Inactive, 1=Active delay, 2=Active LC, 3=Active
  timer, 4=Post active, 5=Finished
- `activeTimers` (bitfield=1) [activeTimers]: 0=None, 1=Timer 1 active, 2=Timer 2 active, 3=Drag timer active
- `hbridge1Mode` [hbridge1Mode]: 0=Outputs, 1=DBW
- `hbridge2Mode` [hbridge2Mode]: 0=Outputs, 1=EWG, 2=MQB signal on output A
- `transBrakeState` [transBrakeState]: 0=Inactive, 1=Active, 2=Active bump, 3=Active creep
- `paddleShiftStates` (bitfield=1) [paddleShiftStates]: 0=Inactive, 1=Preload, 2=Solenoid up, 3=Solenoid down,
  4=Performing upshift, 5=Performing downshift
- `dbwHWState` (bitfield=1) [dbwHWState]: 0=No error, 1=Error no signal, 2=Error wrong freq, 3=DBW mode
- `calibrationToolState` [dbwCalibrationToolState]: 0=Disable, 1=TPS sensor dir, 2=TPS return to limp, 3=Find 10%,
  4=Pre find 90%, 5=Find 90%, 6=Find 85%, 7=Return to limp, 8=Find -30%, 9=Find -80%, 10=Find -75%, 11=Write data to
  ECU, 12=PID tuning
- `signalLevel` [cam2signalLevel, cam1SignalLevel]: 0=Low, 1=High
- `FFStatus` [flexFuelStatus]: 0=Disabled, 1=OK, 2=Sensor error, 3=Connection error
- `psStatus` [paddleShiftStatus]: 0=OK, 1=Rejected - RPM, 2=Rejected - VSS, 3=Rejected - clutch, 4=Rejected - gear out
  of range, 5=Rejected - gear unknown
- `paddleHoldSwitches` (bitfield=1) [paddleHoldSwitches]: 1=Paddle up, 2=Paddle down, 3=N switch, 4=R switch
- `autotuneRejection` [autoTuneRejectionReason]: 0=Accepted, 1=Rejected RPM, 2=Rejected MAP, 3=Rejected TPS,
  4=Rejected transient, 5=Rejected overrun, 6=Rejected fuel cut, 7=Rejected spark cut, 8=Rejected acc enrich,
  9=Rejected WBO
- `gearShiftState` [gearShiftState]: 0=Disabled, 1=Not active, 2=Rejected - clutch engaged, 3=Rejected - gearbox
  sensor error, 4=Rejected - leaver sensor error, 5=Rejected - low RPM, 6=Rejected - downshift high RPM, 7=Rejected -
  gear unknown, 8=Rejected - gear neutral, 9=Rejected - gear reverse, 10=Rejected - VSS too low, 11=Rejected - upshift
  tps too low, 12=Rejected - downshift tps too high, 13=Upshift - shift, 14=Upshift - recovery, 15=Downshift - shift,
  16=Downshift - recovery, 17=Rearm
- `gearLeverState` [gearLeverLoadCellState]: 0=No action, 1=Up shift request, 2=Down shift request, 3=Error,
  4=Unassigned
- `boostSource` [boostSource]: 0=MAP, 1=Pre throttle sensor
- `ralState` [ralState]: 0=Inactive, 1=Conditions not met, 2=Active, 3=Exit
- `alsStatus` [alsStatus]: 0=Disable, 1=Not armed, 2=Armed, 3=Active, 4=Exit, 5=Inactive above CLT, 6=Inactive below
  CLT, 7=Inactive above EGT, 8=Inactive below VSS
- `dsgSelector` [dsgEmulatedSelectorPos]: 0=P, 1=R, 2=N, 3=D, 4=S
- `overrunStatus` [overrunStatus]: 0=Disabled, 1=Inactive - conditions not met, 2=Enter ignition ramp, 3=Active,
  4=Exit ignition ramp, 5=Blocked by idle, 6=Blocked by ALS, 7=Blocked by blip, 8=Blocked by CC, 9=Blocked by rev
  match, 10=Blocked by DBW CAN control, 11=Disabled by switch
- `knockActionStauts` [knockActionsStatus]: 0=Disabled, 1=Inactive - conditions not met, 2=Inactive - no knock,
  3=Active
- `tableIdx` [overrunIdx, veTableIdx, cam1Idx +1]: 0=Table 1, 1=Table 2
- `activeRevLimiter` [activeRevLimiter]: 0=None, 1=Limiter 1, 2=Limiter 2, 3=RPM fuel cut, 4=Launch control, 5=Rolling
  start
- `revLimiterSource` [revLimiterTargetSource]: 0=None, 1=CLT, 2=IAT, 3=Oil temp, 4=Custom, 5=Ethanol content, 6=User
  function, 7=CAN BUS, 8=Fuel pressure prot., 9=Launch control, 10=Rolling start
- `injOutputs` (bitfield=1) [injOutputs]: 0=None, 6=INJ 6, 5=INJ 5, 4=INJ 4, 3=INJ 3, 2=INJ 2, 1=INJ 1
- `auxOutputs` (bitfield=1) [auxOutputs]: 0=None, 1=AUX 6, 2=AUX 5, 3=AUX 4, 4=AUX 3, 5=AUX 2, 6=AUX 1
- `injCutSrc` (bitfield=1) [injCutSrc]: 0=None, 1=TC, 2=Idle, 3=LC, 4=Rev limiter, 5=Flat shift, 6=Pit limiter, 7=ALS,
  8=Rolling start, 9=Gear shift, 10=Overboost, 11=Oil press. cut, 12=Stuck throttle, 13=Start / stop, 14=Overrun,
  15=Overpressure
- `injCutSrc2` (bitfield=1) [injCutSrc2]: 0=None, 1=Per inj. cut, 2=Cycling idle, 4=Cut over RPM
- `sparkCutSrc` (bitfield=1) [sparkCutSrc]: 0=None, 1=TC, 2=Idle, 3=LC, 4=Rev limiter, 5=Flat shift, 6=Pit limiter,
  7=ALS, 8=Rolling start, 9=Gear shift, 10=Overrun, 11=Cycling idle, 12=DSG
- `ccStatus` [cruiseControlState]: 0=Disabled, 1=Inactive under vss, 2=Inactive, 3=Suspended, 4=Active, 5=Active with
  PID
- `tcStatus` [tcStatus]: 0=Disabled, 1=Inactive - switch off, 2=Inactive - below RPM, 3=Inactive - below VSS,
  4=Inactive - gear shift, 5=Inactive - ESP , 6=Active - differential, 7=Active - percent, 8=Active - RPM based,
  9=Active - ESP
- `vvtStatus` [vvt1Status, vvt2Status]: 0=Disabled, 1=Inactive - start delay, 2=Inactive - below RPM, 3=Inactive -
  below CLT, 4=Active - DC override, 6=Active - Target override, 5=Active
- `crc` [tablesCRCError, variablesCRCError]: 0=OK, 1=Data corrupted
- `idleState` [idleState]: 0=Inactive, 1=Armed, 2=Active, 3=Cranking, 4=DBW blend, 5=Afterstart delay, 6=Cycling idle,
  7=DC overriden
- `lcState` [lcState]: 0=Inactive, 1=Wait for activation, 2=Active prestage, 3=Active, 4=Wait for exit, 5=Exit
- `dbwTargetSource` [dbwTargetSource]: 0=Target table, 1=Override, 2=Idle, 3=Idle blend, 4=DSG blip, 5=CAN control,
  6=Launch control, 7=Cruise control, 8=Rev limiter, 9=Overrun, 10=Flat shift, 11=Rev matching, 12=Pit limiter,
  13=ALS, 14=Rolling start, 15=Gear shift
- `tpsStatus` [tpsStatusMain, tpsStatusCheck, ppsStatusMain +1]: 0=Unassigned, 1=OK, 2=Short to ground, 3=Short to 5V,
  4=Check error
- `sensorStatus` [cltSensorStatus, iatSensorStatus, acEvapSensorStatus +26]: 0=Unassigned, 1=OK, 2=Short to ground,
  3=Short to 5V, 4=CAN-BUS
- `dbwOverride` (bitfield=1) [dbwOverride]: 0=NONE, 1=DC, 2=TARGET
- `knockCylindersBits` (bitfield=1) [knockCylinders]: 0=NO KNOCK, 1=CYL 1, 2=CYL 2, 3=CYL 3, 4=CYL 4, 5=CYL 5, 6=CYL
  6, 7=CYL 7, 8=CYL 8
- `lSwitchState` [lswitchState, lswitchState2, lswitchState3 +1]: 0=LSW_A, 1=LSW_B, 2=LSW_C, 3=LSW_D
- `muxSwitch` (bitfield=1) [unused]: 0=NONE, 1=MUXS1, 2=MUXS2, 3=MUXS3
- `atModeList` [dsgMode]: 0=UNKNOWN, 2=P, 3=R, 4=N, 5=D, 6=S, 7=M, 8=TT_PL, 9=TT_MI, 10=FAULT
- `canBusState` [canBUSState]: 0=BUS OK, 1=MODULE DISCONNECTED, 2=BUS ERROR
- `outputState` [outputTestActive, pitLimiterActive, fn1 +13]: 0=Inactive, 1=Active
- `ignError` (bitfield=1) [ignError], options (masks): 0=NO ERROR, 1=TOOTH OUT OF RANGE (1), 2=UNEXPECTED MISSING TOOTH (2),
  5=FALSE SEC TRIGGER, FILTERED (16), 6=FALSE PRIM TRIGGER, FILTERED (32), 7=FALSE CAM2 TRIGGER, FILTERED (64); the help also
  prints CAM SYNC ERROR 4 and CAM SYNC ERROR, TOOTH OUT OF RANGE 8, absent from the list [help: Functions#Fn1]
- `emuIgnStatus` [ignSyncStatus]: 0=NOSYNC, 1=SYNCHRONISING, 2=SYNCHRONISED
- `emuState` [EMUState]: 0=UNKNOWN, 1=INACTIVE, 2=CRANKING, 3=AFTERSTART, 4=RUNNING, 5=DELAYED TURN OFF
- `checkEngine` (bitfield=1) [cel]: 0=NONE, 1=CLT, 2=IAT, 3=MAP, 4=WBO, 5=EGT1, 6=EGT2, 7=EGT ALARM, 8=KNOCK, 9=FF
  SENSOR, 10=DBW, 11=FPR, 12=DIFF CTRL, 14=EWG, 15=OILP
- `engineProtection` (bitfield=1) [engineProtection]: 0=NONE, 1=CLT, 2=EGT, 3=FPRD, 4=OILTL, 5=OILTH, 6=OVEB, 7=STT,
  8=OILP
- `disengagedEngaged` [dsgClutchEngaged]: 1=Engaged, 0=Disengaged
- `yesNo` [ignRTCCorr, pqueuOverflow, realTimeAutoTune +99]: 0=NO, 1=YES
- `onOff` [canSwitch1, canSwitch2, canSwitch3 +34]: 1=ON, 0=OFF

## 3. V2 and Classic differences

Counts [logdef: flags1; logdef2: flags1; logdef1: flags1]:

| | V3 3_061 | V2 2_175 | Classic 1_227 |
| --- | --- | --- | --- |
| channels (`<symbol>`) | 564 | 384 | 208 |
| paramlists | 58 | 16 | 17 |
| presets | 16 | 12 | 8 |
| `<logGroups>` | 57 | none | none |
| frame size, bytes, bit fields packed ([logging.md](logging.md) section 8) | 436 | 291 | 256 |
| rate | 25 to 200 Hz per channel [pdf: guide3 p47; help: MiscElements#log_Graph_1], but 250 Hz for Analog 4 [pdf: migration p5; help: Sensorsandinputs#Analoginputs, Sensorsandinputs#VSSandGearbox/Gearpositionsensor]: contradiction, part 1 section 1 | 25 Hz, all channels [pdf: migration p5] | not documented |

- Same symbol name in V3 and V2: 282; in V3 and Classic: 148; in V2 and Classic: 190. In V3 and not in V2: 282 (marked
  `-` or `1` in the `V2 C` column of the tables). In V3 and not in Classic: 416. The same name does not mean the
  same scaling (below).
- **Renamed (same display name, other symbol)**: V2 and Classic `etcDC`, `etcTarget`, `etcDeltaError` are V3
  `dbwOutputDC`, `dbwTarget`, `dbwDeltaError`; V2 `ffTemp`, `ffTempFuelCorr` are V3 `fuelTemperature`, `fuelTempCorr`;
  V2 `wbo2Lambda` is V3 `wboLambda2`; Classic `gearBoxOilTemperature` is `gearBoxOilTemp` in V2 and V3. Scaling
  changed with the rename: `etcDC` ubyte /2 to `dbwOutputDC` sbyte /1, `etcTarget` ubyte /2 to word /10,
  `etcDeltaError` sbyte /4 to sword /10, `wbo2Lambda` ubyte /128 to word /1024, `fuelTempCorr` gains offset -100
  [logdef2: etcDC, etcTarget, etcDeltaError; logdef: dbwOutputDC, dbwTarget, dbwDeltaError].
- **In V2 2_175, absent from V3** (102 minus 6 renamed): `knockValue`, `tcActive`, `idleDC`, `idleAngleCorr`,
  `accEnrichPW`, `egoCorrection`, `knockFuelEnrich`, `knockIgnRetard`, `iatIgnTrim`, `cltIgnTrim`, `vssFreq`,
  `boostCorrection`, `boostTableSet`, `nitrousFuelScale`, `flatShiftCutFuel`, `accIgnCorr`, `etcPos`, `etcError`,
  `ffBlendBoost`, `dbwPotError`, `canBUSSwitech`, `trailingIgnAngle`, `deltaFPR`, `boostDCErrCor`, `knockBits`,
  `decEnrich`, `decEnrichPW`, `mswitchState`, `mswitchState2`, `mswitchState3`, `mswitchState4`, `ffFuelScale`,
  `alsActive`, `ralActive`, `gcActive`, `lcActive`, `alsSet2`, `fuelCorrTPSMAP`, `fuelCorrKS`, `ignCltCorr`,
  `ignAccEnrichCorr`, `ignTPSMAPCorr`, `ignIATCorr`, `fuelCorrMAPRPM`, `fuelCorrTPSRPM`, `parametricOutput1`,
  `parametricOutput2`, `parametricOutput3`, `parametricOutput4`, `parametricOutput5`, `virtualOutput1`,
  `virtualOutput2`, `virtualOutput3`, `lcSet2`, `lgDBWCorrection`, `lgActive`, `fcrRevLimiter`, `fcrOverrun`,
  `fcrCLTProt`, `fcrOilProt`, `fcrStuckThrottleProt`, `fcrFRP`, `fcrOilTemp`, `fcrPitlitmi`, `fcrFlatShift`,
  `fcrGearCut`, `fcrIdle`, `fcrPerInj`, `fcrLC`, `fcrStartStop`, `fcrOverPressure`, `ignGearCutSparkCutActive`,
  `fcrOverboost`, `fcrEthanolContent`, `ainIgnTrim`, `fuelCorrResume`, `cam2Swtich`, `ignAnalogInTrim`,
  `dsgTorqueReductionRequest`, `reserved3`, `reserved4`, `reserved5`, `raceChronoTx`, `dsgBlipActive`, `debug6`,
  `ignAftersartLock`, `debug3`, `debug4`, `debug1`, `cruiseControlSuspended`, `cruiseControlActive`,
  `torqueCorrFlags`, `reserved7`, `dkgFlags`, `atEngineStartBlock`, `ompPosition`.
- **In Classic 1_227, absent from V3** (60 minus 4 renamed): `debugUnused`, `knockValue`, `ignDTH`, `ignDTL`,
  `mainLoopSpeed`, `idleDC`, `idleAngleCorr`, `accEnrichPW`, `egoCorrection`, `wboIPNorm`, `afrTarget`, `profiler`,
  `knockFuelEnrich`, `knockIgnRetard`, `iatIgnTrim`, `cltIgnTrim`, `vssFreq`, `lcActive`, `boostCorrection`,
  `boostTableSet`, `nitrousFuelScale`, `flatShiftCutFuel`, `parametricOutput1`, `parametricOutput2`, `accIgnCorr`,
  `parametricOutput3`, `parametricOutput4`, `etcPos`, `etcError`, `ffBlendBoost`, `ffTemp`, `ffTempFuelCorr`,
  `alsActive`, `dbwPotError`, `canBUSSwitech`, `RPM2nd`, `deltaFPR`, `muxSwitch`, `boostDCErrCor`, `knockBits`,
  `ralActive`, `canSwitch`, `miscOutputs`, `miscFlags`, `decEnrich`, `decEnrichPW`, `ignCorrections`,
  `fuelCorrections`, `mswitchState`, `ffFuelScale`, `gcActive`, `btSwitches`, `edlVersion`, `reserved2`, `reserved3`,
  `reserved4`. Of these, absent also from V2: `debugUnused`, `ignDTH`, `ignDTL`, `mainLoopSpeed`, `wboIPNorm`,
  `afrTarget`, `profiler`, `RPM2nd`, `muxSwitch`, `canSwitch`, `miscOutputs`, `miscFlags`, `ignCorrections`,
  `fuelCorrections`, `btSwitches`, `edlVersion`, `reserved2`.
- **Flags**: V3 logs each correction or switch as its own 1-bit channel (`fuelCorrASE`, `canSwitch1` to `20`, `fn1` to
  `12`, `muxSwitch1` to `3`). V2 has the 1-bit form for many, plus `mswitchState` (`ubyte:2`), `torqueCorrFlags`
  (`word`), `dkgFlags` (`ubyte:4`) and `knockBits` (`word`, `knockEventsBits`). Classic packs them in whole bytes or
  words with a list of bit numbers: `canSwitch` (0=NONE, 1 to 8=SW 1 to SW 8), `muxSwitch`, `btSwitches`, `miscFlags`
  (1=PER INJ FC, 2=ALS set 2, 3=DBW char. 2), `miscOutputs` (1=VO#1, 2=VO#2, 3=CFAN, 4=FPUMP), `fuelCorrections`
  (word, 1=ASE to 16=FS), `ignCorrections` (word, 1=IDLE to 15=TIMER), `knockBits`, `mswitchState` [logdef1:
  canSwitch, fuelCorrections, ignCorrections, miscFlags, miscOutputs; logdef2: torqueCorrFlags, dkgFlags]. These lists
  carry `bitfield="1"` like the V3 bit sets (section 2), so option N reads as bit 2^(N-1); the V3 help documents that
  rule for V3 lists only, so for V2 and Classic it is [assumed]. Reading such a word as one code gives nonsense. V2
  and Classic `ignError` has no `bitfield` attribute: a plain list whose values 4, 5, 8, 16 are codes (5 has its own
  text), so raw 16 is FALSE PRIM TRIGGER there [enum2: ignError; enum1: ignError].
- **Scaling changes V2 to V3** (st = storage, `/` = divider, off = offset) [logdef2: TPS, wboLambda, lambdaTarget;
  logdef: TPS, wboLambda, lambdaTarget]: `TPS` and `airFlow` ubyte /1 to word /10 (0.1 unit steps in V3); `wboLambda`
  ubyte /128 to word /1024; `wboIPMeas` /128 to /1024; `lambdaTarget` ubyte /100 to word /1600; `lambdaErrorMult` /200
  to /2; `gearRatio` /8 to /4096; `vssSpeed` /4 to /16; `wheelSpeedFL FR RL RR` ubyte /-2 to word /16; `boostDC`,
  `boostDCFromTable`, `cpuLoad` /1 to /2; `pidPTerm`, `pidDTerm` /128 to /256, `pidITerm` /32 to /256;
  `curentPIDCorrection` sbyte /1 to sword /16; `TPSRate` sbyte to sword; `accEnrich` ubyte to sword; `tcdRPM`,
  `tcdRPMRaw` /1 to /10 and unit rpm to revs/s; `timer1`, `timer2` /4 to /10, unit sec to s; `nitrousFuelAdder` ubyte
  /8 to sword /512; `tcSlip`, `tcSlipTarget` ubyte /5 to word /10; `ewgPosition` /2 to /2.55;
  `cruiseControlTargetSpeed` ubyte /1 to word /16; `engineTorqueNm` sbyte /-10 to ubyte /-5; `canEGT1` to `8` ubyte
  /-4 off 200 to `word:10` /-2 off 0; `preICTemperature`, `powerSteeringTemperature` sbyte off 60 to ubyte off -40;
  `frameStamp` word to ubyte; `backPressure` word to ubyte; `debugW` word to sword; `ralIgnition` ubyte to sbyte;
  `lcSparkCut` ubyte unit % to `ubyte:1` bool. Offsets -100 appear in V3 on `Warmup`, `BaroCorr`, `lcFuelEnrich`,
  `iatFuelCorr`, `fprCorrection`, `timerFuelEnrich`, `timerBoostCorr`; offset -40 on `oilTemperature`,
  `gearBoxOilTemp`, `diffOilTemp`; none in V2 for these. Units: V2 `boostTarget`, `boostTargetFromTable` kPa, V3 `kPa
  g`; `lcIgnRetard` unit ° to `° BTDC`.
- **Scaling changes Classic to V3** (only those not already in the V2 list) [logdef1: fuelPressure; logdef:
  fuelPressure]: `fuelPressure` /32 to /16, `flexFuelFrequency` /2 to /1, `fcProbability` /2 to /1 (`percent7` in all
  three); `lcIgnRetard` ubyte to sbyte; `EMUState`, `ignSyncStatus`, `tablesSet`, `idleControlActive`, `overdwell`,
  `fuelCut`, `shiftLightOn`, `nitrousActive`, `camSyncPresent`, `cam2Present`, `vtecOn`, `acClutch` byte to narrow
  field; Classic units spelled `C`, `deg`, `RPM`, `Bar`, `sec` against V3 `°C`, `°`, `rpm`, `bar`, `s`.
- **State text changes** [enum2: dbwOverride, atModeList, outputState, ignError, checkEngine; enum1: onOff, emuState,
  ignError, checkEngine, canBusState]: Classic `onOff` is 0=ON, 1=OFF, V3 0=OFF, 1=ON (inverted); V2 `dbwOverride`
  2=TAREGT, V3 2=TARGET; V2 `atModeList` FAULT=15, V3 FAULT=10; V2 and Classic `outputState` 0=INACTIVE, 1=ACTIVE in
  capitals; `ignError` in V2 and Classic: 4=CAM SYNC ERROR, 5=CAM SYNC ERROR, TOOTH OUT OF RANGE, 8=FALSE SEC TRIGGER,
  FILTERED, 16=FALSE PRIM TRIGGER, FILTERED; V3 bit masks: 16=FALSE SEC TRIGGER, FILTERED, 32=FALSE PRIM TRIGGER, FILTERED,
  64=FALSE CAM2 TRIGGER, FILTERED (4 and 8 absent from the list); `checkEngine` V2 has 13=DSG, Classic stops at 11=FPR; Classic `emuState` lacks
  5=DELAYED TURN OFF; Classic `canBusState` has 4=BOOTLOADER.
- **Bit lists not in V3**: in V2 and Classic `knockEventsBits` 0=NO KNOCK, 1 to 12=EVNT1 to EVNT12 and `mSwitchState`
  0=MS1_A, 1=MS1_B, 2=MS1_C [enum1: knockEventsBits, mSwitchState]; in V2 only `torqueCorrectionFlags` 0=NONE,
  1=NITROUS, 2=TRACTION CONTROL, 3=AUTOMATIC TRANSMITION, 4=IDLE INCREASE, 5=SPARK CUT, 7=FUEL CUT, 8=REV. MATCHING,
  9=AIR CONDITIONING, 10=CLUTCH ADAPTATION, 11=ENGINE START BLOCKED [enum2: torqueCorrectionFlags].
- Per-channel help for V2 and Classic names: `logChannels.html`, the same file in both [help2: logChannels.html;
  help1: logChannels.html]. The V2 and Classic help contains no group-level state texts like the V3 `log_*` items.

## Flaws to look for

- A Classic log read with V3 state texts: `onOff` channels come out inverted (section 3).
- A V2 or Classic channel scaled with the V3 divider: `TPS` x10 too low or high, `wboLambda` x8 off, `gearRatio` x512
  off, timers 2.5 times off (section 3). Always use the definition of the file's own line.
- `...SensorStatus` = 0 ("Unassigned") on a channel that a map relies on: the sensor input is not assigned, so the
  paired value is not a measurement [enum: sensorStatus]. `4=CAN-BUS` means the value comes from CAN.
- `knockActionsStatus` at "Disabled" while `knockLevel` shows knock: the action strategy is not enabled, so no retard
  is applied whatever the level [help: MiscElements#log_KnockSensing].
- A V3 bit-set channel (`cel`, `injCutSrc`, `sparkCutSrc`, `engineProtection`, `ignError`) read as one code: a value
  such as 8200 is two sources at once, not an unknown code (section 2). V2 and Classic `ignError` is a plain list.
- Boost `kPa g` channels against `MAP` in kPa absolute: mixing them shifts boost by the barometric pressure [logdef:
  boostTarget, MAP].
- `dbwBlendPercent` and the `Tables` blends run opposite ways (DBW 0% = table 1; Tables 100% = table 1) [help:
  MiscElements#log_DBW, MiscElements#log_Tables].
- `edlIsConnected` = No in a log recorded through the EDL-1 while `edlSDCardState` = 4 (Card error) or `edlBTState` =
  3: gaps in the file are logger faults, not ECU faults [enum: edlSDCardState].
- A log whose `fwVersion` is above 3.061: channels may be missing from the 3_061 definition (see
  [logging.md](logging.md), section 10).
