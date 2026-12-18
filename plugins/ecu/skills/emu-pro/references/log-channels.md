# EMU PRO: log channels

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Where channels come from and how to read the rows
- 2. Counts per scope and how to list the rest
- 3. Channels a tuner needs
- 4. Enum and flag decoding
- 5. Flaws to look for

How channels are logged and exported: [logging.md](logging.md). Settings behind the channels:
[trigger.md](trigger.md), [fuel.md](fuel.md), [protection.md](protection.md), [gdi.md](gdi.md).
Raw log sample files were not available; names, units and scaling are from the definition XML only.

## 1. Where channels come from and how to read the rows

- Each `<channel>` in `Xml/PRO/Project/project0_261_05.xml` has `name`, `id`, `type`, `divider`, `multiplier`,
  `offset`, `unit`, `freq` (default log rate in Hz), `minFreq` (lowest rate). The id path is the chain of
  `scope` ids plus the channel id, joined with `/` [def: engine/rpm].
- Nested `<channel>` elements keep the scope path of the parent: `Rate` under `RPM` is `engine/rpmRate`
  [def: engine/rpmRate]. A channel with `id="^"` is the value of its own scope or variable
  (`engine/volumetricEff` is "Average") [def: engine/volumetricEff].
- A variable of a sensor type (for example `sensors/oilPress`, struct `eGaugePressureSensorWithCSB`) brings its own
  channels: `Value`, `Voltage`, `Diagnostics` and, for pressure sensors, a companion in the other
  reference (a gauge sensor gets `Absolute` in kPa, `sensors/baroPress/gauge` is the reverse)
  [def: sensors/oilPress/absolute] [def: sensors/baroPress/gauge]. `count="N"` makes N copies (`$` is the index).
- Raw to shown value: shown = raw x multiplier / divider (+ offset). The column "scale" gives `/10` for
  divider 10, `x100/1024` for multiplier 100 and divider 1024, and a trailing offset. This formula is
  [assumed] from the attribute names; example: `ecu/batteryVoltage` has divider 100 and unit V, so a raw
  1380 would read 13.80 V [def: ecu/batteryVoltage]. Confirm against one logged value. The enum `type` columns
  hold the raw number only.
- Units carry the reference: `kPa g` is gauge pressure, `kPa` is absolute, `bar g` gauge, `ΔkPa` a
  difference. `ignition/angle` is `°BTDC`; correction and VVT channels use `°ADV` and knock retard uses `°RTD`
  (an unsigned u8) [def: ignition/angle] [def: knock/action/retardMax]. VVT position is degrees advance, negative
  is retard [pdf: guide p114]. The units file puts `°BTDC` and `°ADV` in one quantity, "Ignition advance", and
  `°ATDC` and `°RTD` in "Ignition retard" [client: Xml/PRO/Units/units0_261_05.xml]: a positive `°ADV` correction
  adds advance (see [ignition.md](ignition.md) section 1).
- `Hz` is the `freq` default (for a table auto-channel such as `ignition/angle/base` it is `channelFreq`); `-` means
  no `freq` attribute; `min` is `minFreq`. A project can change `Hz`; the `<channel id base custom>` rows of the
  project hold the rate in use [maps: Camaro Gen6 LT1/LT4].
- State and flag channels give the raw number in the log; section 4 maps number to text. Flag channels
  ("bit numbers") count the bit position, and several bits can be set at once [enum: eFuelCutSource].
  That the number is a bit position is read from `bitfield="1"` in the paramlist; ordering of bits in the
  raw value is not documented.

## 2. Counts per scope and how to list the rest

`<channel>` elements by XML parse: 718 in total, 465 inside the configuration scopes and 253 inside
`<structures>` (resource and sensor templates) [def: engine/rpm]. In the scopes:

| Scope | engine | trigger | cranking | ignition | fuel | idle | overrun | vvt | knock | boost | tractionCtrl | sport |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `<channel>` | 34 | 22 | 1 | 5 | 57 | 5 | 2 | 1 | 13 | 35 | 23 | 43 |

| Scope | drivetrain | vehicle | dbw | outputs | sensors | communication | logger | ecu | custom | switches | resources |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `<channel>` | 60 | 14 | 7 | 37 | 14 | 14 | 26 | 49 | 3 | 0 | 0 |

- Expanded with `count`, struct templates and table auto-channels, the tree has far more ids than `<channel>` elements;
  the default log preset lists 1536, in 22 groups: fuel 218, sensors 292, resources 128, drivetrain 118,
  switches 117, ecu 92, outputs 82, sport 72, boost 56, knock 47, engine 44, tractionCtrl 40, dbw 36,
  vvt 35, logger 29, idle 28, vehicle 18, trigger 25, ignition 37, cranking 8, overrun 6, communication 8
  [client: Resources/LogPresets/default.emuprologpreset]. Sensors, switches and resources are variables
  with channel members, so most of their ids have no `<channel>` element of their own.
- User channels from the Project Tree (Numbers, Logical Functions, CAN receive channels, Tables) are logged
  too; 200 8-bit, 100 16-bit and 20 32-bit user channels are allowed: the definition has `unified8Channels$` count
  200 and firmware 111.0 raised 8-bit from 100 to 200 [def: custom/unified8Channels$] [pdf: changelog p28]; the
  guide page still says 100 [pdf: guide p69]. The status bar shows the live limits. User channel names exist only in
  the project; they appear as `custom/...` ids.
- To list or look up any other id: `emupro_project.py explain <id>` with `--client DIR`, which reports what the
  definition XML says about that id (name, unit, divider, enum text). The same path is the id used in the log
  preset and in `[def: ...]` markers.

## 3. Channels a tuner needs

### Engine

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `engine/state` | State |  | 1 | 10 | 10 | eEngineState |
| `engine/rpm` | RPM | rpm | 1 | 50 | 25 | u16 |
| `engine/rpmRate` | RPM / Rate |  | 1 | 25 | 25 | s16 |
| `engine/runTime` | Runtime | s | /100 | 10 |  | u32 |
| `engine/efficiencyLoad` | Efficiency load | % | /10 | 25 | 25 | u16 |
| `engine/ignitionLoad` | Ignition Load | % | /10 | 25 | 25 | u16 |
| `engine/volumetricEff` | Volumetric efficiency / Average | % | /10 | 25 | 25 | u16 |
| `engine/volumetricEff/bank1` | Volumetric efficiency / Bank 1 | % | /10 | 25 | 25 | u16 |
| `engine/volumetricEff/bank2` | Volumetric efficiency / Bank 2 | % | /10 | 25 | 25 | u16 |
| `engine/intakeAirMass` | Intake / Air mass | mg | /10 | 10 |  | u32 |
| `engine/intakeAirMass/flow` | Intake / Air mass / Flow | g/s | /100 | 10 |  | u32 |
| `engine/intakeChargeTemp` | Intake / Charge temperature | °C | /10 | 10 |  | s16 |
| `engine/checkLight` | Check light |  | 1 | 5 | 5 | bool |
| `engine/checkLightSource` | Check light / Source |  | 1 | 5 | 5 | eCheckLightSource |
| `engine/cylinderCut` | Cylinders / Cut | % | 1 | 10 |  | u8 |
| `engine/cylinderCutSource` | Cylinders / Cut / Source |  | 1 | 10 |  | eCylindersCutSource |
| `engine/rpmLimiter/state` | RPM / Limiter / State |  | 1 | 10 |  | eRpmLimiterState |
| `engine/rpmLimiter/target` | RPM / Limiter / Target | rpm | 1 | 10 |  | u16 |
| `engine/rpmLimiter/cylinderCut` | RPM / Limiter / Cylinders cut | % | /2 | 10 |  | u8 |
| `engine/protection/oilPressState` | Protection / Oil pressure / State |  | 1 | 5 |  | eEngProtOilPressState |
| `engine/protection/lambdaGuardState` | Protection / Lambda guard / State |  | 1 | 5 |  | eEngProtLambdaGuardState |
| `engine/protection/injDcState` | Protection / Injectors duty cycle / State |  | 1 | 5 |  | eEngProtInjDcState |

### Trigger

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `trigger/syncState` | Sync state |  | 1 | 10 | 10 | eSyncState |
| `trigger/primary/rejectedSpikes` | Primary / Diagnostics / Rejected pulses |  | 1 | 1 |  | u8 |
| `trigger/secondary/rejectedSpikes` | Secondary / Diagnostics / Rejected pulses |  | 1 | 1 |  | u8 |
| `trigger/ignInterventions` | Diagnostics / Ignition interventions |  | 1 | 10 |  | u8 |
| `trigger/executedSparkCut` | Diagnostics / Executed spark cut |  | 1 | 10 |  | eAllCylinders |
| `trigger/executedFuelCut` | Diagnostics / Executed fuel cut |  | 1 | 10 |  | eAllCylinders |

### Cranking

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `cranking/state` | State |  | 1 | - |  | eCrankingState |

### Ignition

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `ignition/angle` | Angle | °BTDC | /10 | 25 | 25 | s16 |
| `ignition/angle/source` | Angle / Source |  | 1 | 10 |  | eIgnitionAngleSource |
| `ignition/angle/base` | Angle / Base | °BTDC | /10 | 10 |  | s12 |
| `ignition/corrections/angle` | Corrections / Angle | °ADV | /10 | 10 |  | s16 |
| `ignition/coils/dwellTime` | Coils / Dwell time | ms | /1000 | 25 | 25 | u16 |

### Fuel

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `fuel/lambdaTarget` | Lambda target | λ | /1000 | 25 | 25 | u16 |
| `fuel/lambdaTarget/base` | Lambda target / Base | λ | /1000 | 5 |  | u12 |
| `fuel/lambdaTarget/correctionsSource` | Lambda target / Corrections / Source |  | 1 | 10 |  | eLambdaTargetCorrectionSource |
| `fuel/volume` | Volume | uL | /100 | 10 |  | u32 |
| `fuel/massFlow` | Flow / Mass flow | g/s | /1000 | 10 |  | u32 |
| `fuel/corrections/source` | Corrections / Source |  | 1 | 10 |  | eFuelCorrectionSource |
| `fuel/cutSource` | Cut source |  | 1 | 10 |  | eFuelCutSource |
| `fuel/rail1/injPulseWidthAvg` | Rail 1 / Injectors / Pulse width / Average | ms | /1000 | 25 | 25 | u16 |
| `fuel/rail1/injPulseWidthEffective` | Rail 1 / Injectors / Pulse width / Effective | ms | /1000 | 25 | 25 | u16 |
| `fuel/rail1/injDutyCycleAvg` | Rail 1 / Injectors / Duty cycle / Average | % | /10 | 10 |  | u16 |
| `fuel/rail1/injDutyCycleMax` | Rail 1 / Injectors / Duty cycle / Maximum | % | /10 | 10 |  | u16 |
| `fuel/rail1/injSetup/deadTime` | Rail 1 / Injectors / Setup / Dead time | ms | /1000 | - |  | u16 |
| `fuel/rail1/injDiffPressure` | Rail 1 / Injectors / Differential pressure | ΔkPa | 1 | 10 |  | u16 |
| `fuel/rail1/injectionAngle` | Rail 1 / Injection angle | °BTDC | 1 | - |  | u16 |
| `fuel/shortTermTrim/state1` | Short term trim / States / State 1 |  | 1 | 10 |  | eShortTermFuelTrimState |
| `fuel/shortTermTrim/correction1` | Short term trim / Corrections / Correction 1 | % | /10 | 10 |  | s16 |
| `fuel/shortTermTrim/correctionAverage` | Short term trim / Corrections / Correction average | % | /10 | 10 |  | s16 |
| `fuel/longTermTrim/correction` | Long term trim / Correction | % | /100 | - |  | s16 |
| `fuel/longTermTrim/acquisitionState` | Long term trim / Acquisition state |  | 1 | - |  | eLongTermAcquisitionState |
| `fuel/longTermTrim/correctionState` | Long term trim / Correction / State |  | 1 | - |  | eLongTermCorrectionState |
| `fuel/film/state` | Film / State |  | 1 | 10 |  | eFuelFilmState |
| `fuel/rail1/highPressTarget` | Rail 1 / High pressure target | bar g | /10 | 25 |  | u16 |
| `fuel/rail1/highPressTarget/error1` | Rail 1 / High pressure target / Error 1 | bar | /10 | 25 |  | s16 |
| `fuel/rail1/highPressPump/control1/dc` | Rail 1 / High pressure pumps / Control / Pump 1 / Duty cycle | %DC | /10 | 0 |  | u16 |
| `fuel/rail1/highPressPump/control1/deliveryAngle` | Rail 1 / High pressure pumps / Control / Pump 1 / Delivery angle | ° | /10 | 25 |  | u16 |

### Idle

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `idle/state` | State |  | 1 | 5 |  | eIdleState |
| `idle/target` | Target | rpm | 1 | 5 |  | u16 |
| `idle/airFlow` | Air flow | % | /10 | 5 |  | u16 |
| `idle/ignition/angle` | Ignition / Angle | °BTDC | /10 | 5 |  | s16 |

### Overrun

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `overrun/state` | State |  | 1 | - |  | eOverrunState |

### Knock

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `knock/levelMax` | Level / Max | % | x100/1024 | - |  | u16 |
| `knock/detectedCylinders` | Detected |  | 1 | 1 |  | eAllCylinders |
| `knock/action/active` | Action / Active |  | 1 | 10 |  | bool |
| `knock/action/retardMax` | Action / Ignition / Retard / Max | °RTD | /10 | - |  | u8 |
| `knock/detection/threshold` | Detection / Threshold | % | x100/1024 | - |  | u12 |
| `knock/detection/signalMax` | Detection / Sensors / Signal / Max | % | x100/1024 | - |  | u16 |
| `knock/action/fuelCorrection` | Action / Fuel / Correction | % | /10 | - |  | u16 |

### Boost

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `boost/state` | State |  | 1 | 10 |  | eBoostState |
| `boost/pressure` | Pressure | kPa g | /10 | 25 | 1 | u16 |
| `boost/target/pressure` | Target / Pressure | kPa g | /10 | 25 | 1 | u16 |
| `boost/target/pressure/base` | Target / Pressure / Base | kPa g | /10 | 10 |  | u16 |
| `boost/control/pressure/pidOutput` | Control / Pressure / PID / Output | % | /100 | 10 |  | s16 |
| `boost/actuator/solenoid/dc` | Actuator / Solenoid / Duty cycle | % | /10 | 10 |  | u16 |
| `boost/actuator/ewg/dc` | Actuator / Electronic wastegate / Duty cycle | % | /10 | 10 |  | s16 |
| `boost/protectLimitState` | Overboost protection / State |  | 1 | 10 |  | eOverboostProtectionState |
| `boost/protectFuelCut` | Overboost protection / Fuel cut | % | /2 | 10 |  | u8 |

### VVT

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `vvt/switched/state` | Switched / State |  | 1 | - |  | eVvtSwitchedState |
| `vvt/timing/intakePosTarget` | Timing / Intake / Intake position target | °ADV | /10 | 25 | 25 | s16 |
| `vvt/timing/exhaustPosTarget` | Timing / Exhaust / Exhaust position target | °ADV | /10 | 25 | 25 | s16 |
| `vvt/timing/intakeCam1/position` | Timing / Intake / Intake camshaft 1 / Position | °ADV | /10 | 25 | 25 | s16 |
| `vvt/timing/exhaustCam1/position` | Timing / Exhaust / Exhaust camshaft 1 / Position | °ADV | /10 | 25 | 25 | s16 |
| `vvt/timing/intakeCam1/solenoid/dutyCycle` | Timing / Intake / Intake camshaft 1 / Actuator / Solenoid / Duty cycle | % | /10 | 10 |  | s16 |

### DBW and pedal/throttle sensors

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `dbw/target` | Target | % | /10 | 25 | 25 | u16 |
| `dbw/target/source` | Target / Source |  | 1 | 10 |  | eDbwTargetSource |
| `dbw/target/unlimited` | Target / Unlimited | % | /10 | 10 |  | u16 |
| `dbw/errorFlags` | Safety / State |  | 1 | 10 | 10 | eDbwErrorFlags |
| `dbw/throttles1/dc` | Throttle 1 / Duty cycle | %DC | /10 | 10 |  | s16 |
| `dbw/throttles1/posError` | Throttle 1 / Position / Error | % | /10 | 10 |  | s16 |
| `dbw/throttles1/targetSpringPos` | Throttle 1 / Target spring position | % | /10 | 10 |  | s16 |
| `sensors/aps` | Sensors / Accelerator position | % | /10 | 25 | 25 | u16 |
| `sensors/aps/diagnostics` | Sensors / Accelerator position / Diagnostics |  | 1 | 5 |  | eApsDiagnostics |
| `sensors/tps1` | Sensors / Throttle 1 position | % | /10 | 25 | 25 | u16 |
| `sensors/tps1/diagnostics` | Sensors / Throttle 1 position / Diagnostics |  | 1 | 5 |  | eTpsDiagnostics |

### Sensors

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `sensors/map` | Manifold pressure | kPa | /10 | 25 | 25 | u16 |
| `sensors/baroPress` | Baro pressure | kPa | /10 | 10 |  | u16 |
| `sensors/clt` | Coolant temperature | °C | /10 | 5 |  | s16 |
| `sensors/iat` | Intake air temperature | °C | /10 | 5 |  | s16 |
| `sensors/oilPress` | Oil pressure | kPa g | 1 | 10 |  | u16 |
| `sensors/oilTemp` | Oil temperature | °C | /10 | 5 |  | s16 |
| `sensors/fuelPress` | Fuel pressure | kPa g | 1 | 10 |  | u16 |
| `sensors/fuelHighPress1` | Fuel high pressure 1 | bar g | /10 | 10 |  | u16 |
| `sensors/lambda1` | Lambda / Lambda 1 | λ | /1000 | 25 | 25 | u16 |
| `sensors/lambda1/diagnostics` | Lambda / Lambda 1 / Diagnostics |  | 1 | 5 |  | eLambdaDiagnostics |
| `sensors/lambda2` | Lambda / Lambda 2 | λ | /1000 | 25 | 25 | u16 |
| `sensors/egtMax` | Exhaust gas temperature / Exhaust gas temperature max | °C | 1 | 5 |  | s16 |
| `sensors/egt1` | Exhaust gas temperature / Exhaust gas temperature 1 | °C | 1 | 5 |  | s16 |
| `sensors/vehicleSpeed` | Vehicle speed | km/h | /100 | 10 |  | u16 |
| `sensors/gear` | Gear |  | 1 | 10 |  | eGear |
| `sensors/preThrottlePress` | Pre-throttle pressure | kPa | /10 | 10 |  | u16 |
| `sensors/exhaustPressure1` | Exhaust manifold pressure / Exhaust manifold 1 pressure | kPa | /10 | 10 |  | u16 |
| `sensors/wastegatePos` | Wastegate position | % | /10 | 10 |  | s16 |
| `sensors/turboshaftSpeed1` | Turboshaft speed / Turboshaft 1 speed | krpm | /10 | 5 |  | u16 |
| `sensors/map/estimate` | Manifold pressure / Estimate | kPa | /10 | 10 |  | u16 |

### Sport

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `sport/launchControl/state` | Launch control / State |  | 1 | 10 |  | eLaunchControlState |
| `sport/launchControl/rpmTarget` | Launch control / RPM target | rpm | 1 | 10 |  | u16 |
| `sport/rollingLC/state` | Rolling launch control / State |  | 1 | 10 |  | eRollingLCState |
| `sport/als/state` | Anti-lag system / State |  | 1 | 10 |  | eALSState |
| `sport/pitLimiter/state` | Pit limiter / State |  | 1 | 10 |  | ePitLimiterState |
| `sport/nitrous/state` | Nitrous / State |  | 1 | 10 |  | eNitrousState |

### Drivetrain

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `drivetrain/gearbox/state` | Gearbox / Gear shift / State |  | 1 | 10 |  | eGearboxState |
| `drivetrain/gearbox/gearTarget` | Gearbox / Gear shift / Target |  | 1 | - |  | eGear |
| `drivetrain/gearSelector/position` | Gear selector / Position |  | 1 | 10 |  | eGearSelectorPosition |
| `drivetrain/torqueEstimation/engineTorque` | Torque estimation / Engine torque | Nm | /10 | 10 |  | s16 |
| `drivetrain/torqueEstimation/driverRequestTorque` | Torque estimation / Driver requested torque | Nm | /10 | 10 |  | u16 |
| `drivetrain/gearbox/torqueReduction` | Gearbox / Torque reduction | % | /10 | 10 |  | u16 |

### Traction control

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `tractionCtrl/state` | State |  | 1 | 10 |  | eTractionCtrlState |
| `tractionCtrl/torqueReduction` | Torque reduction | % | /10 | 10 |  | u16 |
| `tractionCtrl/relative/slip` | Wheel speed based / Relative / Wheels slip | % | /100 | 10 |  | s16 |

### Vehicle

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `vehicle/speedLimiter/state` | Speed limiter / State |  | 1 | 1 |  | eActiveInactiveState |

### Outputs

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `outputs/fuelPump/state` | Fuel pump / State |  | 1 | 5 |  | eActiveInactiveState |
| `outputs/fuelPump/dc` | Fuel pump / Duty cycle | % | /10 | 5 |  | u16 |
| `outputs/alternator/dc` | Alternator / Duty cycle | % | /10 | 5 |  | u16 |
| `outputs/mainRelay/state` | Main relay / State |  | 1 | 5 |  | eActiveInactiveState |

### ECU health

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `ecu/batteryVoltage` | Battery voltage | V | /100 | 10 |  | u16 |
| `ecu/boardTemperature` | Board temperature | °C | x125/1024 -50 | 10 |  | s16 |
| `ecu/fiveVoltSourceA` | 5V source A | V | x10/4095 | 10 |  | u16 |
| `ecu/cpuLoad` | Performance / CPU load | % | /2 | 500 |  | u8 |
| `ecu/cpuOverruns` | Performance / CPU overruns |  | 1 | 1 |  | u8 |
| `ecu/resetCount` | Reset / Count |  | 1 | 1 | 1 | u8 |
| `ecu/resetCause` | Reset / Cause |  | 1 | 1 | 1 | eResetCause |
| `ecu/delayedTurnOff/active` | Delayed turn off / Active |  | 1 | 10 |  | bool |

### Logger

| id | vendor name | unit | scale | Hz | min | type |
| --- | --- | --- | --- | --- | --- | --- |
| `logger/userMarker` | User marker |  | 1 | 5 |  | bool |
| `logger/flashDrive/state` | Flash drive / State |  | 1 | 10 |  | eFlashDriveState |
| `logger/flashDrive/bufferUsageMax` | Flash drive / Buffer usage max | % | x100/256 | 10 |  | u8 |
| `logger/flashDrive/memoryPresent` | Flash drive / Memory present |  | 1 | - |  | bool |
| `logger/flashDrive/memoryFull` | Flash drive / Memory full |  | 1 | - |  | bool |
| `logger/flashDrive/memoryTooSlow` | Flash drive / Memory too slow |  | 1 | - |  | bool |

## 4. Enum and flag decoding

Option number = text, copied from `Xml/PRO/Log/log0_261_05.xml`. For `gearbox/state` (`eGearboxState`, 122
entries) and the other enums not listed here (`eAllCylinders`: bit n is cylinder n+1; `eGear`: -3 Unknown, -2 Park,
-1 Reverse, 0 Neutral, 1 to 10 the gear [enum: eGear]), run `emupro_project.py explain <id>`.

- [enum: eEngineState] (u8): 0=Inactive; 1=Cranking; 2=Running
- [enum: eSyncState] (u8): 0=No sync; 1=Skipping time; 2=Skipping impulses; 3=Searching; 4=Primary synced; 5=Synced
- [enum: eCrankingState] (s8): -4=Blocked: gearbox safety condition; -3=Blocked: clutch switch active required;
  -2=Blocked: brake switch active required; -1=Blocked: accelerator position fuel cut; 0=Inactive; 1=Start delay;
  2=Active
- [enum: eRpmLimiterState] (s8): 0=Inactive; 1=Active - base table target source; 2=Active - injector DC protection
  target source; 3=Active hard limit; 4=Restore
- [enum: eEngProtOilPressState] (s8): -2=Blocked: sensor error; -1=Blocked: engine runtime low; 0=Disabled;
  1=Inactive; 2=Active: pressure low; 3=Active: pressure high; 4=Active: low pressure switch
- [enum: eEngProtLambdaGuardState] (s8): -6=Blocked: cylinders cut; -5=Blocked: fuel cut; -4=Blocked: throttle
  position low; -3=Blocked: manifold pressure low; -2=Blocked: engine RPM low; -1=Blocked: engine runtime low;
  0=Disabled; 1=Inactive; 2=Active
- [enum: eEngProtInjDcState] (s8): 0=Disabled; 1=Inactive; 2=Active: engine RPM limiter override
- [enum: eCheckLightSource] (u8): 0=None; 1=Engine coolant temperature; 2=Intake air temperature; 3=Manifold absolute
  pressure; 4=Lambda sensors; 5=Knocking; 6=Flex fuel; 7=Throttle; 254=Custom
- [enum: eCylindersCutSource] (u8): 0=None; 1=Down-shift RPM matching; 2=Gear shift; 3=Traction control; 4=Pit
  limiter; 5=Launch control; 6=Anti-lag; 7=Max speed limiter; 8=Cranking; 9=RPM limiter; 10=Overboost protection;
  11=Rolling launch control; 12=Injector duty cycle high; 13=Overrun
- [enum: eFuelCutSource] (u16, bit numbers): 0=Cranking; 1=Overrun; 2=Hard RPM limit; 3=Boost limit; 4=DBW safety
  check; 5=Stop engine switch; 6=Oil pressure protection; 7=Lambda guard; 8=High pressure fuel pump cranking;
  9=High pressure fuel pump diagnostics; 10=Delayed turn off
- [enum: eIgnitionAngleSource] (u8): 0=Ignition table; 1=Overrun; 2=Idle; 3=Cranking; 4=Anti-lag; 5=Launch control;
  6=Ignition lock
- [enum: eIgnitionCorrectionSource] (u16, bit numbers): 0=Ramping; 1=Coolant temperature; 2=Intake charge
  temperature; 3=Knock detection; 4=Nitrous; 5=Traction control; 6=Pit limiter; 7=Max Speed limiter; 8=Gear shift;
  9=Down-shift RPM matching; 10=RPM limit; 11=VVT switched; 12=Custom; 13=Rolling launch Control
- [enum: eFuelCorrectionSource] (u16, bit numbers): 0=Prime pulse; 1=Cranking; 2=Afterstart; 3=Warmup; 4=Overrun;
  5=Short term trim; 6=Long term trim; 7=Ethanol content; 8=Knock detection; 9=Launch control; 10=Anti-lag;
  11=Nitrous; 12=Nitrous adder; 13=Custom; 14=Rolling launch control; 15=Direct injection too long
- [enum: eLambdaTargetCorrectionSource] (u16, bit numbers): 0=VVT switched; 1=Nitrous limit; 2=Coolant temperature;
  3=Intake charge temperature; 4=Exhaust gas temperature; 5=Custom; 6=Minimum
- [enum: eFuelFilmState] (u8): 0=Disabled; 1=Instant correction; 2=Increasing film; 3=Decreasing film; 4=No fuel - film
  decay
- [enum: eActiveInactiveState] (u8): 0=Inactive; 1=Active
- [enum: eShortTermFuelTrimState] (s8): -17=Blocked: No lambda assignment; -16=Suspended: Custom channel;
  -15=Suspended: Efficiency load high; -14=Suspended: Efficiency load low; -13=Blocked: Eng runtime low;
  -11=Suspended: Cylinders cut; -10=Suspended: Fuel cut; -9=Suspended: Fuel film active; -8=Suspended: Eng RPM
  transient; -7=Suspended: Eng load transient; -6=Suspended: Eng RPM high; -5=Suspended: Eng RPM low; -4=Blocked:
  Eng coolant temp low; -3=Blocked: Eng coolant temp error; -2=Blocked: Lambda not ready; -1=Blocked: No lambda
  source; 0=Disabled; 1=No trim; 2=Positive trim; 3=Negative trim; 4=Maximum trim; 5=Minimum trim
- [enum: eLongTermAcquisitionState] (s8): -4=Blocked: Short term too low; -3=Blocked: Engine coolant temp;
  -2=Blocked: Engine runtime; -1=Blocked: Custom condition; 0=Disabled; 1=Active
- [enum: eLongTermCorrectionState] (s8): -5=Blocked: Efficiency Load; -4=Blocked: Engine RPM; -3=Blocked: Engine
  coolant temp; -2=Blocked: Engine runtime; -1=Blocked: Custom condition; 0=Disabled; 1=Active
- [enum: eIdleState] (s8): -4=Blocked: cruise control override; -3=Actuator not yet implemented; -2=No air flow
  actuator (air flow control enabled); -1=Blocked: gear shift blip override; 0=Disabled; 1=Inactive; 2=Cranking air
  flow; 3=Afterstart delay; 4=Accelerator blend after exit; 5=Ignition control (CL); 6=Ignition and air flow
  control (CL); 7=Target ramp down; 8=Armed; 9=Ignition control (OL); 10=Ignition and air flow control (OL)
- [enum: eOverrunState] (s8): -5=Blocked: Activation delay; -4=Blocked: cruise control override; -3=Blocked: ALS
  override; -2=Blocked: gear shift blip override; -1=Blocked: idle override; 0=Disabled; 1=Inactive; 2=Enter
  ignition ramp; 3=Active; 4=Exit ignition ramp
- [enum: eBoostState] (s8): -17=Diagnostics EWG; -16=CO2 dome pressure deadband - 0%DC; -15=Above turbospeed max -
  0% control; -14=Below turbospeed min - 0%DC; -13=Below turbospeed min - 100% control; -12=Above turbospeed target
  margin - 0% control; -11=Below turbospeed target margin - 100% control; -10=Turbospeed limiter active; -9=Above
  pressure max - 0% control; -8=Below pressure min - 0%DC; -7=Below pressure min - 100% control; -6=Above pressure
  target margin - 0% control; -5=Below pressure target margin - 100% control; -4=Below min RPM - 0%DC; -3=Below min
  RPM - 0% control; -2=Engine OFF - 0%DC; -1=Engine OFF - 0% control; 0=Disabled; 1=Active - no PID, pressure
  based; 2=Active - no PID, turbospeed based; 3=Active - PID, pressure based; 4=Active - PID, turbospeed based
- [enum: eOverboostProtectionState] (s8): 0=Inactive; 1=Armed - manifold pressure limit; 2=Armed - above target
  limit; 3=Active fuel cut - manifold pressure limit; 4=Active fuel cut - above target limit; 5=Active soft fuel
  cut - manifold pressure limit; 6=Active soft fuel cut - above target limit
- [enum: eVvtSwitchedState] (s8): -5=Blocked: VTEC oil pressure low; -4=Blocked: engine oil temperature low;
  -3=Blocked: engine coolant temperature low; -2=Blocked: engine runtime low; -1=Blocked: actuator output not
  selected; 0=Disabled; 1=Inactive; 2=Active
- [enum: eDbwErrorFlags] (u16, bit numbers): 0=Accelerator position sensor error; 1=Throttle 1 position sensor
  error; 2=Throttle 2 position sensor error; 3=DBW1 target keeping error; 4=DBW2 target keeping error; 5=DBW1 high
  opening while braking error; 6=DBW2 high opening while braking error; 7=Accelerator position sensor wrong
  configuration; 8=Accelerator position sensor initialization; 9=Throttle 1 position sensor initialization;
  10=Throttle 2 position sensor initialization
- [enum: eApsDiagnostics] (s8): -11=Error: CAN communication timeout; -10=Error: error channel true; -9=Error:
  check signal frequency high; -8=Error: check signal frequency low; -7=Error: main signal frequency high;
  -6=Error: main signal frequency low; -5=Error: check signal error too high; -4=Error: check signal too high;
  -3=Error: check signal too low; -2=Error: main signal too high; -1=Error: main signal too low; 0=Unused; 1=OK;
  2=Initialization
- [enum: eTpsDiagnostics] (s8): -7=Error: SENT error; -6=Error: BMW S65 error; -5=Error: check signal error too
  high; -4=Error: check signal too high; -3=Error: check signal too low; -2=Error: main signal too high; -1=Error:
  main signal too low; 0=Unused; 1=OK; 2=Initialization
- [enum: eLambdaDiagnostics] (s8): -6=Error: custom value too low; -5=Error: custom value too high; -4=Error: error
  channel true; -3=Error: voltage too low; -2=Error: voltage too high; -1=Error: general; 0=Unused; 1=Not ready;
  2=OK
- [enum: eSensorDiagnostics] (s8): -8=Error: CAN IO error; -7=Error: SENT error; -6=Error: custom value too low;
  -5=Error: custom value too high; -4=Error: error channel true; -3=Error: voltage too low; -2=Error: voltage too
  high; -1=Error: general; 0=Unused; 1=OK
- [enum: eLaunchControlState] (s8): -12=Blocked - wrong ignition control configuration; -11=Inactive - blocked by
  rolling launch control; -10=Inactive - recovery delay; -9=Inactive - RPM below min; -8=Inactive - vehicle speed
  above max; -7=Inactive - CLT above max; -6=Inactive - CLT below min; -5=Inactive - EGT above max; -4=Inactive -
  APS below activation position; -3=Inactive - clutch released; -2=Inactive - launch control switch off;
  -1=Inactive - custom channel false; 0=Disabled; 1=Active - no PID; 2=Active - Cylinders cut PID; 3=Active -
  Ignition angle PID; 4=Active - DBW target PID; 5=Active - Ignition angle and cylinders cut PIDs; 6=Active -
  Ignition angle and DBW target PIDs; 7=Active - Cylinders cut (automatic)
- [enum: eTractionCtrlState] (s8): -6=Blocked - wheels speed error; -5=Inactive - below min speed; -4=Inactive -
  below min RPM; -3=Inactive - gear shift activation delay; -2=Inactive - custom channel false; -1=Inactive -
  traction control off switch active; 0=Disabled; 1=Armed - differential mode; 2=Armed - differential/relative
  blend; 3=Armed - relative mode; 4=Active - differential mode; 5=Active - differential/relative blend; 6=Active -
  relative mode; 7=Restore
- [enum: eResetCause] (u8, bit numbers): 0=POR; 1=BOD; 2=EXT; 3=WDT; 4=JTAG; 5=BOD33; 6=CLIENT; 7=CPUERR

## 5. Flaws to look for

- A state channel read as a number without the table above (for example `fuel/shortTermTrim/state1` = -9
  is "Suspended: Fuel film active", not an error) [enum: eShortTermFuelTrimState].
- Lambda error read while `fuel/shortTermTrim/state1` is below 0 (Blocked or Suspended) or 0 (Disabled): the
  short term trim is not correcting at that moment [enum: eShortTermFuelTrimState].
- Knock judged on `knock/levelMax` alone: the scale is x100/1024, so a raw 1024 is 100 %; the retard
  applied is `knock/action/retardMax` in `°RTD` [def: knock/levelMax] [def: knock/action/retardMax].
- `fuel/cutSource` is a bit field: several sources can be set in one sample, so a plain equality test on the
  number misses combinations [enum: eFuelCutSource].
- `boost/pressure` is `kPa g` and `sensors/map` is `kPa` absolute: comparing them without the baro offset
  gives a false mismatch [def: boost/pressure] [def: sensors/map].
- `ecu/resetCount` above zero or `ecu/resetCause` showing a bit other than 0 (POR) after a pull: the ECU may have
  restarted during the session [assumed: the help gives these reset channels no description, only the eResetCause
  texts; whether the count resets at power-on is not documented]; decode with eResetCause (bit numbers)
  [enum: eResetCause].
- `ecu/cpuLoad` is logged at 500 Hz by default and is the only channel at 500 Hz in the default preset
  [def: ecu/cpuLoad] [client: Resources/LogPresets/default.emuprologpreset].
- Rates lower than `min` for the channels in section 3: a project edited by hand or a preset from another job
  (see logging.md section 6). Both shipped presets still name 13 `drivetrain/gearbox/dsg/...` ids and
  `trigger/primary/unexpectedMissingTeeth`; 261.5 has `drivetrain/gearbox/tcu/...` and `trigger/syncLostCount`.
- `sensors/lambda1` with `eLambdaDiagnostics` not 2 (OK): the diagnostics report a state other than OK (1 = Not ready,
  negative = an error), so treat the value as unconfirmed [enum: eLambdaDiagnostics].
