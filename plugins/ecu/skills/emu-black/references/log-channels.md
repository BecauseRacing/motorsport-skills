# EMU Black: log channels (V3 3.061), part 1

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How to read the tables
- 2. Channel tables, groups ALS to Outputs
- 3. What the groups report (help notes, unexplained channels)

Part 2 ([log-channels-2.md](log-channels-2.md)) has the remaining groups (Overrun to WBO), the full state texts of all
58
enums, and the V2 and Classic differences. How logs are made and the definition file structure:
[logging.md](logging.md). Using the channels to find faults: [log-diagnosis.md](log-diagnosis.md).

## 1. How to read the tables

- Source of every row: a `<symbol>` of `black3/app/XML/Log/version3_061.xml` [logdef: analogIn4]. 564 channels
  in 54 groups; the `group` attribute of a channel is a comma list, here each channel sits under its first group that is
  not marked with `!`, and extra groups are not shown. The Graph Log has its own 57 `logGroups` (for example "Engine
  basic", "Sensors status"), which overlap but do not equal these [logdef: Engine basic].
- Line format: `symbol | display name | unit | /divider | storage | note | V2 C`. `display name` is `userName`
  (vendor spelling kept, for example "Erorrs", "otuputs", "corection"); `-` = the channel has no `userName`. Units as
  in the file.
- Displayed value = raw / divider; raw is the stored integer, signed for `sbyte`, `sword`. Checked once against the V2
  sample (`Batt` raw 498 / 37 = 13.5 V) [sample: Drag.emublog]. Where `offset` is in the note the definition adds it to
  the scaled value [assumed]; negative dividers are not explained by any source.
- Storage `ubyte` `sbyte` = 1 byte, `word` `sword` = 2 bytes; `ubyte:N`, `word:N` are narrow fields (N bits) and
  `percent7` a 7-bit percent [assumed]. `percent7` channels: `wboHeaterDC`, `sparkCutPercent`, `fcProbability`.
- Note column: `enum NAME` = the value is a state, texts are in part 2; `bool`; `off N` = `offset`; `xN` = `logFreqMult`
  (rate = 25 Hz x N; absent = 25 Hz [assumed base]; 1, 2, 4, 10 appear: 25, 50, 100, 250 Hz); `interp` = `interpolate`;
  `prec N` = `precision`. Rows like `canSwitch{1..20}` stand for the numbered family.
- `V2 C` column: `2` the same symbol name exists in V2 2_175, `1` in Classic 1_227, `~2` only some of a family, `-`
  neither.
  A name missing in V2 can still exist under another name, see part 2.

## 2. Channel tables, groups ALS to Outputs

Help links name the item in `MiscElements.xml`; the `gauge_*` items there only repeat channel names and add nothing.

### ALS (5) [help: MiscElements#log_ALS]
alsStatus | ALS state |  | /1 | ubyte | enum alsStatus | -
alsIgnAngle | ALS ignition angle | ° | /2 | sbyte |  | 21
alsSparkCut | ALS cut | % | /1 | ubyte |  | 21
alsFuelCorr | ALS fuel correction | % | /1 | sbyte |  | 21
alsTablesSet | ALS tables set |  | /1 | ubyte:1 | enum tblSet | -
### Alternator (1) [help: MiscElements#log_Alternator]
batteryVoltageTarget | Battery voltage target | V | /10 | ubyte |  | -
### Analog inputs (13) [help: MiscElements#log_Analoginputs]
analogIn4 | Analog 4 | V | /51 | ubyte | x10 | 21
analogIn{1,2,3,5,6} | Analog {1..6} | V | /51 | ubyte | x4 | 2~1
tpsVoltage | TPS voltage | V | /51 | ubyte | x2 | 21
ppsVoltage | PPS Voltage | V | /51 | ubyte | x2 | -
tpsCheckError | TPS check error | V | /51 | ubyte | x2 | -
ppsCheckError | PPS check error | V | /51 | ubyte | x2 | -
cltVoltage | CLT Voltage | V | /51 | ubyte |  | 2
iatVoltage | IAT Voltage | V | /51 | ubyte |  | 2
internalMapVoltage | Internal MAP voltage | V | /51 | ubyte |  | -
### Analog inputs CAN (12) [help: MiscElements#log_AnaloginputsCAN]
CANain{1..12} | CAN Analog {1..12} | V | /51 | ubyte |  | ~2~1
### Basic (15) [help: MiscElements#log_Basic]
RPM | - | rpm | /1 | word | x2 | 21
MAP | - | kPa | /1 | word | x2 | 21
TPS | - | % | /10 | word | x2 | 21
PPS | - | % | /10 | word | x2 | -
Boost | - | kPa g | /1 | word |  | -
IAT | - | °C | /1 | sbyte |  | 21
Batt | Battery voltage | V | /37 | word |  | 21
wasReset | ECU Reset |  | /1 | ubyte |  | 21
Baro | Baro | kPa | /1 | ubyte |  | 21
CLT | - | °C | /1 | sword |  | 21
fuelLevel | Fuel level | % | /1 | ubyte |  | 21
EMUState | ECU State |  | /1 | ubyte:3 | enum emuState | 21
tablesSet | Tables set |  | /1 | ubyte:2 |  | 21
engineRuntime | Engine runtime | s | /1 | word |  | -
airFlow | Estimated airflow | g/s | /10 | word |  | 2
### Boost (17) [help: MiscElements#log_Boost]
boostDC | Boost DC | % | /2 | ubyte |  | 21
boostDCFromTable | Boost DC feedback table | % | /2 | ubyte |  | 21
boostTarget | Boost Target | kPa g | /1 | word |  | 21
boostTargetCorr | Boost target correction | % | /1 | ubyte |  | -
boostTargetFromTable | Boost Target From Table | kPa g | /1 | word |  | 21
boostSource | Boost source |  | /1 | ubyte:1 | enum boostSource | -
boostOutOfMargins | Boost out of margin |  | /1 | ubyte:1 | enum yesNo | -
lgBoostCorrection | Boost lambda guard corr. |  | /1 | ubyte:1 | enum yesNo | 2
boostTablesBlend | Boost tables blend | % | /1 | ubyte |  | 2
boostOutputDisabled | Boost output disabled |  | /1 | ubyte:1 | enum yesNo | -
ewgTarget | EWG target | % | /1 | ubyte |  | 2
ewgDC | EWG output DC | % | /1 | sbyte |  | 2
ewgPosition | EWG position | % | /2.55 | ubyte |  | 2
co2OutputDC | CO2 output DC | % | /1 | sbyte |  | -
boostPIDCorrection | Boost PID correction | % | /1 | sbyte |  | 21
turboShaftSpeed | Turboshaft speed | kRPM | /100 | word |  | -
boostTargetLimit | Boost target limit | kPa g | /1 | word |  | -
### Cruise control (4) [help: MiscElements#log_Cruisecontrol]
cruiseControlIsInMargin | Cruise control is in margin |  | /1 | ubyte:1 | enum yesNo | -
cruiseControlTargetSpeed | Cruise control target | km/h | /16 | word |  | 2
cruiseControlState | Cruise control state |  | /1 | ubyte:3 | enum ccStatus | -
cruiseControlPIDCorrection | Cruise control PID corr. | % | /1 | sbyte |  | -
### DBW (11) [help: MiscElements#log_DBW]
dbwOutputDC | DBW Out. DC | % | /1 | sbyte | x2 | -
dbwTarget | DBW target | % | /10 | word | x2 | -
etcFrictionCorr | DBW friction corr. |  | /2 | sbyte |  | 21
dbwChar2 | DBW characteristic 2 |  | /1 | ubyte:1 | enum yesNo | 2
dbwPortOutState | DBW control line active |  | /1 | ubyte:1 | enum yesNo | -
dbwOverride | DBW Override |  | /1 | ubyte:2 | enum dbwOverride | 2
dbwTargetSource | DBW Target source |  | /1 | word:4 | enum dbwTargetSource | -
dbwDeltaError | DBW Delta error | % | /10 | sword |  | -
dbwBlendPercent | DBW target blend percent | % | /1 | ubyte |  | -
dbwCalibrationToolState | DBW cal. tool state |  | /1 | ubyte:4 | enum calibrationToolState | -
dbwHWState | DBW HW state |  | /1 | ubyte:3 | enum dbwHWState | -
### Debug (11) [help: MiscElements#log_Debug]
frameStamp | - |  | /1 | ubyte |  | 21
cpuLoad | CPU Load | % | /2 | ubyte | x2 | 2
debugW | - | ms | /1 | sword |  | 21
ewpActive | EWP active |  | /1 | ubyte:1 | enum yesNo | -
stackOverflow | SOVERFLOW |  | /1 | ubyte:1 | enum yesNo | 2
ignForcedFiltering | Forced low pass filter |  | /1 | ubyte:1 | enum yesNo | -
ffInputState | FF input state |  | /1 | ubyte:1 |  | -
m32Active | M32 active |  | /1 | ubyte:1 | enum yesNo | -
dbwPIDTu | PID Tu | ms*2 | /1 | ubyte |  | -
dbwPIDAmp | PID Ampl | % | /2 | ubyte |  | -
flexFuelStatus | FF status |  | /1 | ubyte:2 | enum FFStatus | -
### Diff control (3) [help: MiscElements#log_Diffcontrol]
difCtrlActive | Diff ctrl active |  | /1 | ubyte:1 | enum yesNo | 2
difCtrlPumpActive | Diff ctrl oil pump active |  | /1 | ubyte:1 | enum yesNo | 2
difCtrlActiveTable | Diff ctrl active table |  | /1 | ubyte:2 |  | 2
### Differentials (1) no help item
difCtrlPumpError | Diff. ctrl pump error |  | /1 | ubyte:1 | enum yesNo | -
### DSG (22) [help: MiscElements#log_DSG]
dsgGearboxTorqueRedRqst | DSG gearbox torque red. request | % | /1 | ubyte |  | -
dsgClutchEngaged | DSG clutch |  | /1 | ubyte:1 | enum disengagedEngaged | 2
dsgClutchError | DSG clutch error |  | /1 | ubyte:1 | enum yesNo | 2
dsgFault | DSG fault |  | /1 | ubyte:1 | enum yesNo | 2
dsgTorqueRed | DSG torque reduction |  | /1 | ubyte:1 | enum yesNo | 2
dsgBlip | DSG blip |  | /1 | ubyte:1 | enum yesNo | 2
dsgShiftUp | DSG shift up |  | /1 | ubyte:1 | enum yesNo | 2
dsgShiftDown | DSG shift down |  | /1 | ubyte:1 | enum yesNo | 2
dsgIgnCorr | I.DSG correction |  | /1 | ubyte:1 | enum yesNo | 2
dsgNextGear | DSG next gear |  | /1 | ubyte:4 |  | 2
dsgMode | DSG mode |  | /1 | ubyte:4 | enum atModeList | 2
actualTorque | Engine torque % | % | /1 | sbyte |  | 2
dsgBlipTarget | DSG blip rpm target | rpm | /1 | word |  | 2
dsgEmulatedSelectorPos | DSG emulated selector pos |  | /1 | ubyte:3 | enum dsgSelector | -
fuelCorrDSG | F.DSG correction |  | /1 | ubyte:1 | enum yesNo | 2
dsgLaunchControl | DSG LC |  | /1 | ubyte:1 | enum yesNo | 2
engineTorqueNm | Engine actual torque | Nm | /-5 | ubyte |  | 2
engineTorqueLosses | Engine torque losses | % | /1 | ubyte |  | -
dsgTorqueLosses | DSG torque losses | % | /2 | ubyte |  | 2
dsgEngineStartBlock | DSG block engine start |  | /1 | ubyte:1 | enum yesNo | -
userFnIgnCorr | I.User fn correction |  | /1 | ubyte:1 | enum yesNo | -
dsgLoad | DSG combined load | % | /2 | ubyte |  | 2
### ECU (8) [help: MiscElements#log_ECU]
m32CRCErrors | M32 CRC Erorrs |  | /1 | ubyte |  | -
pqueueElements | Priority queue elements |  | /1 | ubyte |  | -
ecuResetCause | ECU reset cause |  | /1 | ubyte:5 | enum resetCause | -
dataChanging | Data changing |  | /1 | ubyte:1 | enum yesNo | -
wastegateSensorStatus | Wastegate dome press. status |  | /1 | ubyte:3 | enum sensorStatus | -
hbridge1Mode | HBRIDGE 1 mode |  | /1 | ubyte:1 | enum hbridge1Mode | -
m32Reset | M32 reset |  | /1 | ubyte:1 | enum yesNo | -
commInputBufferOverflow | Comm buffer overflow |  | /1 | ubyte:1 | bool | -
### EDL (3) [help: MiscElements#log_EDL]
edlIsConnected | EDL connected |  | /1 | ubyte:1 | enum yesNo | -
edlWriteBlockErrors | EDL write errors |  | /1 | ubyte |  | -
edlReadBlockErrors | EDL read errors |  | /1 | ubyte |  | -
### EGT (10) [help: MiscElements#log_EGT]
Egt{1..2} | EGT {1..2} | °C | /1 | word |  | 21
canEGT{1..8} | CAN EGT {1..8} | °C | /-2 | word:10 |  | 21
### Enrichments (6) [help: MiscElements#log_Enrichments]
TPSRate | TPS Rate | %/s | /1 | sword | x2 | 21
Warmup | Warmup enrichment | % | /1 | ubyte | off -100 | 21
ase | Afterstart Enrichment | % | /1 | ubyte |  | 21
accEnrich | Acc. enrichment % | % | /1 | sword |  | 21
mapSensorRate | MAP rate | kPa/s | /1 | sword |  | -
asyncAccPW | Acc. enrich. async PW | ms | /62 | word |  | -
### FC reason (2) [help: MiscElements#log_FCreason]
injCutSrc | Fuel cut source 1 |  | /1 | word | enum injCutSrc | -
injCutSrc2 | Fuel cut source 2 |  | /1 | word | enum injCutSrc2 | -
### Flat shift (2) [help: MiscElements#log_Flatshift]
flatShiftActive | Flat Shift Active |  | /1 | ubyte |  | 21
flatShiftCutSpark | Flat shift cut % |  | /1 | ubyte |  | 21
### Flex Fuel (4) [help: MiscElements#log_FlexFuel]
flexFuelFrequency | FF sensor frequency | Hz | /1 | word |  | 21
flexFuelEthanolContent | Ethanol content | % | /2 | ubyte |  | 21
fuelTemperature | Fuel Temperature | °C | /1 | sbyte |  | -
fuelTempCorr | Fuel Temp Correction | % | /1 | ubyte | off -100 | -
### Fuel (4) [help: MiscElements#log_Fuel]
accEnrichCorr | Acc. enrichment correction | % | /1 | sbyte |  | -
lambdaGuardStatus | Lambda guard status |  | /1 | ubyte:4 | enum lambdaGuardStatus | -
edlSDCardState | EDL SD card state |  | /1 | ubyte:4 | enum edlSDCardState | -
edlBTState | EDL BT state |  | /1 | ubyte:2 | enum edlBTState | -
### Fuel active corr. (22) [help: MiscElements#log_Fuelactivecorr_]
fuelCorrASE | F.ASE correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrWarmup | F.Warmup correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrIAT | F.IAT user corr. |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrEGT | F.EGT correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCustomCorr{1,3,2} | F.Custom correction {1..2} |  | /1 | ubyte:1 | enum yesNo | -
fuelCorrBARO | F.BARO correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrFPR | F.FPR correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrFTemp | F.Fuel temp. correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrALS | F.ALS correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrLC | F.LC correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrDecc | F.Decelerate correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrAcc | F.Accelerate correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrFC | F.Fuel cut |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrEGO | F.Short term trim |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrFS | F.Flat shift correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelTimerCorr | F.Timer correction |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrCyclingIdle | F.Cycling idle correction |  | /1 | ubyte:1 | enum yesNo | -
lgFuelCorrection | F. Lambda guard |  | /1 | ubyte:1 | enum yesNo | 2
fuelCorrRevMatch | F.Rev matching |  | /1 | ubyte:1 | enum yesNo | -
nitrousFuelCorrection | F.Nitrous correction |  | /1 | ubyte:1 | enum yesNo | -
### Fueling (35) [help: MiscElements#log_Fueling]
VE | - | % | /10 | word |  | 21
InjOpeningTime | Injectors cal. time | ms | /32 | ubyte |  | 21
pulseWidth | Injectors PW | ms | /62 | word |  | 21
shorTermTrim | Short term trim | % | /16 | word | off -1600 | -
BaroCorr | BARO Correction | % | /1 | ubyte | off -100 | 21
injDC | Injectors DC | % | /2 | ubyte |  | 21
iatFuelCorr | IAT user correction | % | /1 | ubyte | off -100 | 21
crankingFuelCorrection | Cranking correction | % | /1 | word | off -100 | -
fuellPressureError | Fuel pressure error | kPa | /1 | sword |  | -
fprCorrection | Fuel pressure correction | % | /1 | word | off -100 | 21
inj{1..8}Trim | Injector {1..8} trim | % | /1 | ubyte |  | ~2~1
chargeTemp | Charge temp | °C | /1 | sbyte |  | 21
lambdaTarget | Lambda target | λ | /1600 | word | prec 3 | 21
scondarypulseWidth | Secondary inj. PW | ms | /62 | word |  | 21
secondaryInjDC | Secondary inj. DC | % | /2 | ubyte |  | 21
secondaryInjSplit | Secondary inj. split | % | /2 | ubyte |  | 21
fcProbability | Fuel cut percent | % | /1 | percent7 |  | 21
fuelUsage | Fuel usage | l/h | /100 | word |  | 21
injectionAngle | Injection angle | ° | /1 | word |  | 21
fuelCut | Fuel Cut |  | /1 | ubyte:1 | enum yesNo | 21
lambdaErrorMult | Lambda error mult. | % | /2 | sbyte | off 1 | 2
fuelUsed | Fuel used | l | /100 | word |  | 2
lambdaTargetFromTable | Lambda target from table | λ | /100 | ubyte | prec 3 | -
fuelCustomCorr{1..3}Value | Fuel custom correction {1..3} | % | /1 | ubyte | off -100 | -
ethanolCorrection | Ethanol correction | % | /1 | ubyte |  | -
effectiveFuelPressure | Effective fuel pressure | kPa g | /1 | word:12 |  | -
### Gear shift (9) [help: MiscElements#log_Gearshift]
gearShiftState | Gear shift state |  | /1 | ubyte | enum gearShiftState, x4 | -
gearShiftTorqueReduction | Gear shift torque reduction | % | /1 | ubyte | x4 | -
gearUnknown | Gear unknown |  | /1 | ubyte:1 | enum yesNo | -
gearBoxPosSensorStatus | Gearbox sensor status |  | /1 | ubyte:3 | enum sensorStatus | -
gearLeverLoadCell | Gear lever load cell voltage | V | /51 | ubyte |  | -
gearLeverLoadCellStatus | Gear lever load cell sensor status |  | /1 | ubyte:3 | enum sensorStatus | -
gearLeverLoadCellState | Gear lever action |  | /1 | ubyte:3 | enum gearLeverState | -
gearLeverSwitchShiftUp | Gear lever switch up |  | /1 | ubyte:1 | bool | -
gearLeverSwitchShiftDown | Gear lever switch down |  | /1 | ubyte:1 | bool | -
### Idle (14) [help: MiscElements#log_Idle]
idleTarget | Idle target | rpm | /1 | word |  | 21
idleAirflow | Idle air % | % | /2 | ubyte |  | -
idleStep | Idle motor step | step | /1 | ubyte |  | 21
idlePIDIgnCorr | Idle ignition correction | ° | /2 | sbyte |  | -
curentPIDCorrection | Idle PID air % correction |  | /16 | sword |  | 21
idleIgnCutPercent | Idle cut percent | % | /1 | ubyte |  | 21
idleControlActive | Idle control active |  | /1 | ubyte:1 | enum yesNo | 21
idleIsCustomAirflowCorrActive | Idle airflow custom corr. active |  | /1 | ubyte:1 | enum yesNo | -
idleForceOpenLoop | Idle force open loop |  | /1 | ubyte:1 | enum yesNo | -
idleState | Idle state |  | /1 | ubyte:3 | enum idleState | -
idleRampDownOffset | Idle ramp down offset | RPM | /1 | word |  | -
idleEffectiveDC | Idle effective DC | % | /2 | ubyte |  | -
idleIgnTarget | Idle ignition target | °BTDC | /2 | sbyte |  | -
idleCustomAirflowCorr | Idle airflow custom corr. |  | /1 | sbyte |  | -
### Ignition (18) [help: MiscElements#log_Ignition]
camSyncPrimTooth | CAM sync trigger tooth |  | /1 | ubyte | x2 | 21
IgnAngle | Ignition Angle | °BTDC | /2 | sbyte | x2 | 21
dwellTime | Dwell Time | ms | /20 | ubyte |  | 21
dwellError | Dwell Error | ms | /62 | sbyte |  | 21
ignFromTable | Ignition From Table | ° | /2 | sbyte |  | 21
ignError | Trigger error |  | /1 | ubyte | enum ignError | 21
sparkCutPercent | Spark cut percent | % | /1 | percent7 |  | 21
ignSparkCount | Executed sparks count |  | /1 | ubyte |  | 21
overdwell | Overdwell |  | /1 | ubyte:1 | enum yesNo | 21
ignSyncStatus | Trigger sync status |  | /1 | ubyte:2 | enum emuIgnStatus | 21
camSyncPresent | CAM1 signal present |  | /1 | ubyte:1 | enum yesNo | 21
cam2Present | CAM2 signal present |  | /1 | ubyte:1 | enum yesNo | 21
triggerErrorCnt | Trigger error count | % | /1 | ubyte |  | -
ignWastedSpark | Wasted spark |  | /1 | ubyte:1 | enum yesNo | -
ignCustomCorr{1..3}Value | Ign. custom correction {1..3} | ° | /2 | sbyte |  | -
ignAfterstartLock | Ign. afterstart lock |  | /1 | ubyte:2 | enum yesNo | -
### Ignition active corr. (19) no help item
ignRTCCorr | I.TC correction |  | /1 | ubyte:1 | enum yesNo | 2
ignIdlCorr | I.Idle |  | /1 | ubyte:1 | enum yesNo | 2
ignKSCorr | I.KS correction |  | /1 | ubyte:1 | enum yesNo | 2
ignCustomCorr{1..3} | I.Custom correction {1..3} |  | /1 | ubyte:1 | enum yesNo | -
ignLCCorr | I.LC correction |  | /1 | ubyte:1 | enum yesNo | 2
ignSRLCorr | I.Rev limiter correction |  | /1 | ubyte:1 | enum yesNo | 2
ignNitrousCorr | I.Nitrous correction |  | /1 | ubyte:1 | enum yesNo | 2
ignPitLimitCorr | I.Pit limit correction |  | /1 | ubyte:1 | enum yesNo | 2
ignRLCCorr | I.Rolling LC correction |  | /1 | ubyte:1 | enum yesNo | 2
ignLockCorr | I.Ignition angle lock |  | /1 | ubyte:1 | enum yesNo | 2
ignALSCorr | I.ALS correction |  | /1 | ubyte:1 | enum yesNo | 2
ignFSCorr | I.FS correction |  | /1 | ubyte:1 | enum yesNo | 2
ignTimerCorr | I.Timer correction |  | /1 | ubyte:1 | enum yesNo | 2
lgIgnCorrection | I. Lambda guard |  | /1 | ubyte:1 | enum yesNo | 2
ignSparkCutActive | I. Spark cut active |  | /1 | ubyte:1 | enum yesNo | 2
ignRevMatching | I.Rev Matching |  | /1 | ubyte:1 | enum yesNo | 2
sparkCutSrc | Spark cut source |  | /1 | word | enum sparkCutSrc | -
### Knock Sensing (22) [help: MiscElements#log_KnockSensing]
knockLevel | Knock Level Peak | V | /51 | ubyte | x1 | 21
engineNoise | Knock Engine Noise | V | /51 | ubyte | x1 | 21
knockCylinders | Knocking cylinders |  | /1 | ubyte | enum knockCylindersBits | -
knockActionsStatus | Knock action status |  | /1 | ubyte | enum knockActionStauts | -
knockVoltagePeakCyl{1..8} | Knock voltage peak cyl {1..8} | V | /51 | ubyte |  | -
knockCount | Knock count |  | /1 | word |  | -
knockIgnCorrCyl{1..8} | Knock ign retard cyl {1..8} | ° | /8 | ubyte |  | -
unused22 | Knock ign corection | ° | /8 | ubyte |  | -
### Launch control (6) [help: MiscElements#log_Launchcontrol]
lcIgnRetard | LC ignition angle | ° BTDC | /2 | sbyte |  | 21
lcFuelEnrich | LC fuel enrichment | % | /1 | ubyte | off -100 | 21
lcState | LC State |  | /1 | ubyte:3 | enum lcState | -
lcRPMTarget | LC RPM target | RPM | /1 | word |  | -
lcBoostTarget | LC boost target | kPa g | /1 | word |  | -
lcSparkCut | LC cut |  | /1 | ubyte:1 | bool | 2
### Nitrous (9) [help: MiscElements#log_Nitrous]
nitrousIgnMod | Nitrous ign. mod. | ° | /2 | sbyte |  | 21
nitrousStage{1..2}DC | Nitrous stage {1..2} DC | % | /1 | ubyte |  | -
nitrousActive | Nitrous active |  | /1 | ubyte:1 | enum yesNo | 21
nitrousS{1..2}Output | Nitrous stage {1..2} output |  | /1 | ubyte:1 | enum onOff | -
nitrousStage{1..2}Time | Nitrous stage {1..2} time | s | /10 | ubyte |  | -
nitrousFuelAdder | Nitrous fuel adder | ms | /512 | sword |  | 21
### Other (34) [help: MiscElements#log_Other]
pqueuOverflow | Priority queue overflow |  | /1 | ubyte:1 | enum yesNo | 2
makingPermanent | Making permanent |  | /1 | ubyte:1 | bool | -
injOutputs | INJ outputs |  | /1 | ubyte | enum injOutputs | -
pidPTerm | Monitored P term |  | /256 | sword |  | 21
pidITerm | Monitored I term |  | /256 | sword |  | 21
pidDTerm | Monitored D term |  | /256 | sword |  | 21
emuTemp | ECU Temperature | °C | /1 | sbyte |  | 21
cel | Check engine code |  | /1 | word | enum checkEngine | 21
canBUSState | CANBUS State |  | /1 | ubyte | enum canBusState | 21
auxOutputs | AUX otuputs |  | /1 | ubyte | enum auxOutputs | -
realTimeAutoTune | Real time autotune active |  | /1 | ubyte:1 | enum yesNo | 2
fwVersion | Firmware version |  | /1 | ubyte |  | -
isEMUClassic | EMU Classic |  | /1 | ubyte:1 | enum yesNo | -
shiftLightOn | Shift light |  | /1 | ubyte:1 | enum yesNo | 21
zero | Zero |  | /1 | ubyte:1 |  | -
acClutch | AC Clutch |  | /1 | ubyte:1 | enum yesNo | 21
ccEngineStartBlock | Cruise control engine start block |  | /1 | ubyte:1 | enum yesNo | -
autoTuneRejectionReason | Autotune rejection reason |  | /1 | ubyte:5 | enum autotuneRejection | -
steeringAngle | Steering wheel angle | ° | /2 | sword |  | 2
yawRate | Yaw Rate | °/s | /2 | sbyte |  | 2
lateralG | Lateral G | g | /64 | sbyte |  | 2
canBusOverload | CANBUS overload |  | /1 | ubyte:1 | enum yesNo | 2
canBusLoad | CANBUS load | % | /2 | ubyte |  | 2
CANRxBufferFull | CANBUS Rx buffer full |  | /1 | ubyte:1 | enum yesNo | 2
engineProtection | Engine protection code |  | /1 | ubyte | enum engineProtection | 2
tablesCRCError | Tables CRC |  | /1 | ubyte:1 | enum crc | -
variablesCRCError | Variables CRC |  | /1 | ubyte:1 | enum crc | -
one | One |  | /1 | ubyte:1 |  | -
userFnCheckEngineFlag | User fn check engine flag |  | /1 | ubyte:1 | enum yesNo | -
scopeNumReadPulses | Scope buffer used |  | /1 | ubyte |  | -
debugW2 | DebugW2 |  | /1 | word |  | -
freqOutput | Frequency output | Hz | /1 | ubyte |  | -
fuelPumpDC | Fuel pump DC | % | /1 | ubyte |  | -
mainRelayStatus | Main relay state |  | /1 | ubyte:1 | enum onOff | -
### Outputs (16) [help: MiscElements#log_Outputs]
outputTestActive | Outputs test state |  | /1 | ubyte:1 | enum outputState | 2
fn{1..12} | Fn {1..12} |  | /1 | ubyte:1 | enum outputState | -
cfanOutput | Coolant fan |  | /1 | ubyte:1 | enum outputState | 2
fpumpOutput | Fuel pump state |  | /1 | ubyte:1 | enum outputState | 2
coolantFanDC | Coolant fan DC | % | /1 | ubyte |  | 2

## 3. What the groups report (help notes)

All from the `log_*` items of `MiscElements.xml`; text is paraphrased. State texts with numbers: part 2.

- **ALS** [help: MiscElements#log_ALS]: fuel correction and spark/fuel cut percent are the live values from the ALS
  strategy; the angle channel is a correction or an absolute angle depending on ALS settings.
- **Alternator** [help: MiscElements#log_Alternator]: target voltage, actual voltage, duty of the PWM output the
  strategy
  is assigned to.
- **Analog inputs** [help: MiscElements#log_Analoginputs]: `...Voltage` is the input voltage; `tpsCheckError` and
  `ppsCheckError` are the difference between expected and measured voltage of the check sensor.
- **Boost** [help: MiscElements#log_Boost]: `boostOutputDisabled` is set when MAP is under "Disable Output Under MAP"
  or the
  disable function is true; `boostOutOfMargins` tells whether pressure is inside the margin parameters; `boostSource`
  says MAP or pre-throttle sensor; `boostTablesBlend` is the percent blend of Boost Target 1 and 2; `ewgPosition` and
  `ewgTarget` run 0% = wastegate fully open to 100% = fully closed; `ewgDC` is -100 to 100 with 0 = no motor current.
- **Cruise control** [help: MiscElements#log_Cruisecontrol]: `Suspended` happens when the driver asks for more throttle
  than the strategy computes and ends when the driver backs off; `cruiseControlIsInMargin` ("is in range") tells whether
  speed is within Margin Below Target, which is what switches the PID on.
- **DBW** [help: MiscElements#log_DBW]: `dbwBlendPercent` 0% = characteristic table 1, 100% = table 2; `dbwChar2` is 1
  when the
  blend is over 50%; `dbwTargetSource` names the strategy that currently drives the throttle target; `dbwOverride` shows
  an active DC or target override; `...Status` channels give main and check sensor health for TPS and PPS.
- **DSG** [help: MiscElements#log_DSG]: torque channels in % and Nm; `dsgMode` P R N D S M; `dsgEngineStartBlock` =
  the ECU is
  withholding fuel for start (brake not pressed, selector not in P); `dsgBlip` and `dsgTorqueRed` flag ECU actions.
- **EGT** [help: MiscElements#log_EGT]: `Egt1`, `Egt2` are the built-in inputs; `canEGT1` to `8` come from a CAN EGT
  module.
- **Flex Fuel** [help: MiscElements#log_FlexFuel]: status Disabled, OK, Sensor error (contamination, a non-ethanol
  alcohol, air bubbles) or Connection error (no signal); `ffInputState` with the input used as a switch: 0 = grounded,
  1 = open.
- **Idle** [help: MiscElements#log_Idle]: the help says `idleControlActive` is Yes "when the idle state is Inactive",
  which
  reads inverted; check against `idleState` in a real log. `idleStep` is clipped at 255; `idleForceOpenLoop` = all
  PIDs off and integrals reset.
- **Knock Sensing** [help: MiscElements#log_KnockSensing]: `knockLevel` = peak knock since the last sample, 0 = none;
  the
  help writes it as noise minus peak voltage, while also saying knock is when the peak exceeds the noise reference, so
  the
  sign as printed disagrees with the description; `knockCount` stops at 65535; per-cylinder retard channels.
- **Launch control** [help: MiscElements#log_Launchcontrol]: the item prints the state list under a nitrous heading
  (copy
  error); states Inactive, Wait for activation, Active prestage, Active, Wait for exit, Exit. Compare with `lcState`
  in part 2.
- **Nitrous** [help: MiscElements#log_Nitrous]: `Post active` = fuel or ignition correction still held after the
  solenoid closed
  (Fuel Off Delay or Ign. Corr. Off Delay above 0); `Finished` needs the activation conditions to be met again.
- **Other** [help: MiscElements#log_Other]: `fwVersion` is the firmware that recorded the log (3.xx); table and
  variable CRC are
  CRC16 of tables and variables; monitored P, I, D terms follow the PID chosen in the settings; steering angle, yaw
  rate and lateral G are filled by some CAN streams (Evo X, Subaru STI) only.
- **Outputs** [help: MiscElements#log_Outputs]: `injOutputs` and `auxOutputs` are logged at 25 Hz, so PWM is not
  resolved.
- **Gear shift** [help: MiscElements#log_Gearshift]: sensor status `Short to ground` means voltage under the defined
  minimum,
  `Short to 5V` over the maximum; `gearUnknown` = sensor voltage outside every gear window.

### Channels no source explains by display name

Searched by normalised display name in all `log_*` help items and the V2 `logChannels.html`; wording variants checked by
hand. No explanation found for: `m32CRCErrors`, `m32Reset`, `frameStamp`, `debugW`,
`dbwPortOutState`, `dbwCalibrationToolState`, `dbwHWState`, `ignSRLCorr`, `ignPitLimitCorr`,
`ignCustomCorr1Value` to `3Value`, `userFnIgnCorr`, `boostPIDCorrection`, `co2OutputDC`, `turboShaftSpeed`,
`internalMapVoltage`, `wastegateSensorStatus`, `nitrousPressureSensorStatus`, `ignAfterstartLock`, `difCtrlPumpError`,
`commInputBufferOverflow`, `alsTablesSet`, `fuelPumpDC`, `mainRelayStatus`, `unused22`, the `lamik...` channels of the
Data Master file, and every symbol whose `group` is `Debug`. Meaning of these is not documented; the test that settles
one is to log it while forcing the function (for example toggle the Fuel pump to see `fuelPumpDC`).
