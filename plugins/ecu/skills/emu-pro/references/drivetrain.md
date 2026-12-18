# EMU PRO: drivetrain and vehicle

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Gear detection
- 2. Vehicle speed
- 3. Wheel speed sensors and axles
- 4. Clutch switch and clutch position
- 5. Gearbox speed sensors and rear axle
- 6. Automatic planetary gearbox
- 7. Gear selector, park and cranking safety
- 8. Torque estimation
- 9. Center differential and oil pressure pump
- 10. Speed limiter and cruise control
- 11. Vehicle CAN stream and air conditioning
- 12. Base map observations
- 13. Source conflicts and gaps
- 14. Flaws to look for

Sequential, paddle-shift, H-pattern, Shiftec, DSG and GM 8L shift strategies, blip and RPM matching:
[gearshift.md](gearshift.md). Launch, ALS, pit limiter, rolling launch, nitrous: [motorsport.md](motorsport.md).
Traction control: [traction.md](traction.md). Rev limiter and cylinder cut sources: [protection.md](protection.md).
Throttle: [dbw.md](dbw.md). CAN: [can.md](can.md). Outputs: [outputs-custom.md](outputs-custom.md). Log channel ids:
[log-channels.md](log-channels.md). Values are displayed (raw / divider; divider 819 on a voltage means raw 4095 =
5.00 V, divider 2 on a percent means raw 200 = 100 %).

## 1. Gear detection

`sensors/gear` (channel eGear: -3=Unknown; -2=Park; -1=Reverse; 0=Neutral; 1=First .. 10=Tenth)
[def: sensors/gear] [enum: eGear].

- `source` (Source), eGearSource: 0=Calculated; 1=Gear position sensor; 2=Gearbox strategy; default 0
  [enum: eGearSource]. With 1 (or a CAN source) the calculated gear is used while that source reports an error
  [help: sensors#gear]. "Gearbox strategy" was renamed from "Vehicle Specific CAN Stream" in 92.5 and serves DSG and
  Shiftec [pdf: changelog p45]; the 261 help adds automatic transmissions and rules it out for sequential and
  manual gearboxes [help: sensors#gear/source].
- `count` (Forward gears count) 6, 1..10; neutral, reverse and park do not count [help: sensors#gear/count].
  Maximum 10 forward gears: `count` max 10 and `eGear` ends at 10=Tenth [def: sensors/gear/count] [enum: eGear].
- Calculated: `calculated` picks the gear whose ratio is nearest to `ratioValue` = `sensors/vehicleSpeed` /
  `engine/rpm` x 1000, in km/h/1000rpm; it shows Unknown while `switches/clutchDisengaged` is active
  [help: sensors#gear/calculated]. `ratioDelay` (Change delay) 500 ms (0..1000): after a ratio change the calculated
  channel shows Unknown and `sensors/gear` keeps the old gear for this time [help: sensors#gear/ratioDelay].
- Ratios `ratioReverse` .. `ratioTenth`, km/h per 1000 rpm, 0..200.0; defaults R 100.0, 1st 8.5, 2nd 14.0, 3rd 20.0,
  4th 26.6, 5th 33.4, 6th 41.5, 7th 50.0, 8th 60.0, 9th 70.0, 10th 80.0 [def: sensors/gear/ratioFirst]. Enter each as
  the vehicle speed at 1000 rpm in that gear. They are eleven single variables (group Ratio), not an array; the
  client shows Second..Tenth only up to `count` (`count≻=2: ratioSecond` .. `count≻=10: ratioTenth`), Reverse and
  First always [def: sensors/gear]. These are not the gearbox ratios of section 6.

Position sensor `sensors/gear/gearPos` (struct eGearPositionSensor) [def: sensors/gear/gearPos]:

- `source`, eGearPosSensorSource: 0=None; 1=Analog input; 2=Custom voltage channel; 4=Vehicle specific CAN Stream;
  5=Two digital inputs [enum: eGearPosSensorSource]. Analog: `input`, `voltageReference` (eSensorReference 0=5V
  absolute; 1=5V output A; 2=5V output B), `filter` (Analog only) [help: sensors#gear/gearPos/filter]. Custom:
  `customChannel`, `errorChannel`.
- In-gear voltage per gear (`inGearVoltReverse` .. `inGearVoltTenth`), defaults R 0.49, N 1.10, 1st 1.71, 2nd 2.32,
  3rd 2.93, 4th 3.54, 5th 4.15, 6th 4.76, 7th-10th 5.00 V. A gear is engaged while the voltage is within in-gear
  voltage + lower tolerance .. in-gear voltage + upper tolerance; `toleranceUp*` default +0.10 V, `toleranceDown*`
  default -0.10 V (stored negative) [help: sensors#gear/gearPos/Ingearvoltage] [def: sensors/gear/gearPos/inGearVoltFirst].
- `toleranceEngageFactor` 100 % (10..100) is a hysteresis: an engaged gear holds until the voltage leaves its full
  tolerance band, but the next gear is detected only inside in-gear voltage - factor x lower tolerance .. + factor x
  upper tolerance (help writes the lower tolerance as a magnitude) [help: sensors#gear/gearPos/toleranceEngageFactor]
  [pdf: changelog p17]. At the 100 % default there is no narrowing.
- `errorDelay` 400 ms (20..5000): time the voltage may sit outside every band before Diagnostics shows an error
  [help: sensors#gear/gearPos/errorDelay].
- Two digital inputs (H-pattern PWM sensors): `digitalInputX` (transverse), `digitalInputY` (longitudinal), channels
  `dutyCycleX`/`dutyCycleY`; thresholds `treshold12And34DutyCycleX` 60 %, `treshold34And56DutyCycleX` 50 %,
  `treshold56And7RDutyCycleX` 40 %, `oddGearsThresholdDutyCycleY` 45 %, `evenGearsThresholdDutyCycleY` 62 % (vendor
  spelling "treshold") [help: sensors#gear/gearPos/Thresholds] [def: sensors/gear/gearPos/digitalInputX]. Voltage
  bands, tolerances and error delay are hidden for sources 4 and 5 [def: sensors/gear/gearPos].
- `diagnostics`, eGearPosSensorDiagnostics: -7=Error: timeout; -6=Error: voltage matches two gears; -5=Error:
  voltage out of any gear range; -4=Error: error channel true; -3=Error: voltage too low; -2=Error: voltage too high;
  -1=Error: general; 0=Unused; 1=OK [enum: eGearPosSensorDiagnostics].

Switches `switches/neutralGearEngaged` and `switches/reverseGearEngaged` take source eGearsSwitchSource: 0=None;
1=Input; 2=Custom channel; 3=Vehicle specific CAN Stream; 4=Gear position sensor; 5=CAN I/O
[def: switches/neutralGearEngaged] [enum: eGearsSwitchSource] [enum: eSwitchSourceBase].

## 2. Vehicle speed

`sensors/vehicleSpeed`, km/h with 0.01 resolution [def: sensors/vehicleSpeed]:

- `source`, eVssSource: 0=Driven axle; 1=Undriven axle; 2=Average wheel speed; 3=Fastest wheel; 4=Slowest wheel;
  5=GPS; default 0 [enum: eVssSource].
- `correction` (Speed correction) %, -64.0..63.5, default 0; a coefficient on the source speed
  [help: sensors#vehicleSpeed/correction].
- `filter` (Filtering) %, 5..100, default 100. The help describes a weighted average where this value weights the
  previous value and 100 % minus it weights the new raw value [help: sensors#vehicleSpeed/filter]. Taken literally the
  default 100 % would freeze the value, so the real direction is not settled: compare raw wheel speed with
  `sensors/vehicleSpeed` in a log.
- `diagnostics`, eVssDiagnostics: -5=Error: GPS disabled; -4=Error: GPS error; -3=Error: all wheels errors;
  -2=Error: source axle error; -1=Error: general; 0=Unused; 1=OK; 2=OK: GPStoCAN 2D Fix; 3=Warning: GPStoCAN No Fix;
  4=Warning: one wheel error; 5=Warning: two wheels errors; 6=Warning: three wheels errors [enum: eVssDiagnostics].

## 3. Wheel speed sensors and axles

`sensors/wheelSpeed` [def: sensors/wheelSpeed], as follows:

- `driveType` (Drive type), eDriveType: 0=Front; 1=Rear; 2=All wheels drive; default 0 [enum: eDriveType].
- `speedMax` (Diagnostic speed max) 500 km/h (0..500); above it a wheel reports -3=Error: speed high
  [enum: eWheelSpeedDiagnostics] [pdf: changelog p27].
- `sensor1` .. `sensor4` (eSpeedSensor), for sensors on digital inputs or a custom frequency channel
  [help: sensors#wheelSpeed/Sensors]; `source` = a digital input or 52=Custom channel; `customFreqChannel`,
  `errorChannel`; `ratio` km/h/Hz, default 1.000 (0.001..65.535); channels `speed`, `frequency` (Hz), `diagnostics`
  [def: sensors/wheelSpeed/sensor1] [enum: eSpeedSensorSource]. Speed = frequency x ratio, so for a toothed wheel
  ratio = 3.6 x rolling circumference (m) / teeth per revolution (derived from the unit km/h/Hz, [assumed]).
- `wheelFL`, `wheelFR`, `wheelRL`, `wheelRR`: `source` eWheelSpeedSource 0=None; 1=CAN stream; 2=Speed sensor 1;
  3=Speed sensor 2; 4=Speed sensor 3; 5=Speed sensor 4; diagnostics eWheelSpeedDiagnostics -3=Error: speed high;
  -2=Error: error channel true; -1=Error: general; 0=Unused; 1=OK [enum: eWheelSpeedSource].
- `drivenAxle`, `undrivenAxle`: for front or rear drive, the average of that axle's wheels
  [help: sensors#wheelSpeed/drivenAxle]. `bias` % (defaults 50 driven, 20 undriven) and `speedCorr` %, -64.0..63.5;
  diagnostics eAxleSpeedDiagnostics -2=Error: all axle wheels errors; -1=Error: general; 0=Unused; 1=OK;
  2=Warning: one wheel error [def: sensors/wheelSpeed/drivenAxle] [enum: eAxleSpeedDiagnostics]. What `bias` does,
  and how axles are formed for All wheels drive, is not documented.

## 4. Clutch switch and clutch position

`switches/clutchDisengaged` (Clutch disengaged), struct eSwitchWithSensorNoConfig with source overridden to
eClutchSwitchSource: 0=None; 1=Input; 2=Custom channel; 3=Vehicle specific CAN Stream; 4=Clutch position sensor;
5=CAN I/O; default 0 [def: switches/clutchDisengaged] [enum: eClutchSwitchSource]. Input settings: `activeHighLow`
eActiveHighLow 0=Active low; 1=Active high; `voltageThreshold` 2.50 V and `voltageHysteresis` 0.50 V (analog inputs);
`debounceTime` 10 ms (0..500) [def: switches/clutchDisengaged/debounceTime] [enum: eActiveHighLow]. The help has no
text for this switch [help: switches#clutchDisengaged].

`sensors/clutchPos` (Clutch position), % of pedal travel: 0 % = pedal released, clutch engaged; 100 % = fully pressed
[help: sensors#clutchPos]. `minVoltage` 0.20 V, `maxVoltage` 4.80 V; `engagedMaxPosition` (Engaged threshold) 15 %,
`disengagedMinPosition` (Disengaged threshold) 85 %, `thresholdHysteresis` 5 % (0..20); `state` eClutchState
0=Clutch engaged; 1=Clutch slipping; 2=Clutch disengaged [def: sensors/clutchPos] [enum: eClutchState].

Documented users of the clutch switch: calculated gear (Unknown while active), gear-shift reject and limp states,
neutral/first/reverse "Reject if clutch switch inactive", H-pattern activation methods ([gearshift.md](gearshift.md)),
cruise control (section 10), `cranking/requiresClutch` (hidden for DSG, Automatic planetary and GM 8L)
[def: cranking/requiresClutch]. Launch use: [motorsport.md](motorsport.md).

## 5. Gearbox speed sensors and rear axle

- `sensors/gearboxInputSpeed` (eRpmSensor): rpm; `source` = digital input, 52=Custom channel or 53=Vehicle specific
  CAN Stream; `teethCount` 60 (1..255) [def: sensors/gearboxInputSpeed] [enum: eRpmSensorSource].
- `sensors/gearboxOutputSpeed` (Gearbox output, eRpmSpeedSensor): `speed` (rpm) and `wheelSpeed` (km/h from output rpm,
  `rearAxle/finalRatio` and `rearAxle/tireDiameter`); used for planetary slip and shift thresholds
  [help: sensors#gearboxOutputSpeed] [help: sensors#gearboxOutputSpeed/wheelSpeed].
- `drivetrain/rearAxle`: `finalRatio` 3.800 (0.001..10.000), `tireDiameter` 600 mm (1..1200); the definition shows it
  for Automatic planetary [def: drivetrain/rearAxle] [help: drivetrain#rearAxle].
- Also `sensors/gearboxLinePress` (gauge pressure, added with the input/output sensors in 115.0) and
  `sensors/gearboxTemp`; a 212.0 regression on gearbox speed sensors was fixed in 216.0 [pdf: changelog p26]
  [pdf: changelog p20].

## 6. Automatic planetary gearbox

Gearbox type 6 "Automatic planetary". `drivetrain/gearbox/autoModel` (Model), eGearboxAutoModel, exactly three
options: 0="Toyota A340E"; 1="GM 4L60E"; 2="GM 4L80E"; default 0 [def: drivetrain/gearbox/autoModel]
[enum: eGearboxAutoModel]. A340 support came as experimental in 115.0; GM 4L60E/4L80E, torque reduction and blip in
219.0 [pdf: changelog p26] [pdf: changelog p18]. Type 7 "GM 8L" is a separate CAN-controlled type
([gearshift.md](gearshift.md)); a `gmModel` variable and a paramlist eGearboxGmModel with the single option
"GM 8L90" are commented out in the 261.5 definition, so there is no model choice [def: drivetrain/gearbox/type]. DSG models:
[gearshift.md](gearshift.md).

- Type 6 shows `autoModel`, `automatic`, `torqConverter` and `gearRatios` [def: drivetrain/gearbox]. The control
  covers four forward gears: states and shifts go up to 4th (5th to 8th commented out) [enum: eGearboxAutoState]; `gearRatios` has
  `first`..`fourth` only [def: drivetrain/gearbox/gearRatios]. These are gearbox ratios without unit (divider 1000), used for internal slip [help: drivetrain#gearbox/automatic/slip].
  `sensors/gear/source` 2 "Gearbox strategy" gives the gear the strategy has engaged [help: sensors#gear/source];
  with source 0 the gear is calculated from `count` and the km/h/1000rpm ratios of section 1.
- State `automatic/state`, eGearboxAutoState: 0=Idle: park; 1=Idle: reverse; 2=Idle: neutral; 3=Idle: 1st gear;
  4=Idle: 2nd gear; 5=Idle: 3rd gear; 6=Idle: 4th gear; 19=Shifting from park/neutral; 20=Downshift: 2 -> 1;
  21=Downshift: 3 -> 2; 22=Downshift: 4 -> 3; 30=Upshift: 1 -> 2; 31=Upshift: 2 -> 3; 32=Upshift: 3 -> 4
  [enum: eGearboxAutoState]. `automatic/slip` (Internal slip, %) from input speed, output speed and gear ratios
  [help: drivetrain#gearbox/automatic/slip].
- Shift solenoids `outputA`, `outputB` (eStandardOutputIdx). `next` channel, eGearboxShift: 0=None; 1=2 -> 1;
  2=1 -> 2; 3=3 -> 2; 4=2 -> 3; 5=4 -> 3; 6=3 -> 4 [enum: eGearboxShift].
- `threshold` (km/h, 1..600, default 200; x `engine/efficiencyLoad`, y next shift): up-shift when the speed is above,
  down-shift when below; speed source `thresholdSpeedSrc` eGearShiftThresholdSpeedSrc 0=Gearbox output wheel speed
  [help: drivetrain#gearbox/automatic/gearShift/threshold] [enum: eGearShiftThresholdSpeedSrc].
- Help diagrams give the sequence: shift request, accumulator change (accumulator `changeDuration`), line pressure
  change (line pressure `changeDuration`), solenoid switch and gear shift (`upDuration`/`downDuration`), line pressure
  restored [help: drivetrain#gearbox/automatic/gearShift/Upshift] [help: drivetrain#gearbox/automatic/gearShift/Downshift].
- Up shift: `upTorqReduction` % (single value, default 0) starts with the line pressure change, holds until the shift
  is done and line pressure restored, then ramps out over `upTorqRecoveryDuration` (10 ms steps, default 500 ms);
  `upDuration` ms (x load, y next, default 300) is the wait after switching the solenoids. Down shift: `downBlipLevel`
  % (default 0) starts with the solenoid switch and lasts `downBlipDuration` (default 200 ms); `downDuration` 300 ms
  [help: drivetrain#gearbox/automatic/gearShift/upTorqReduction] [def: drivetrain/gearbox/automatic/gearShift].
- GM 4L60E only: 3-2 solenoid `solenoid32output` (ePwmOutputIdx) at 50 Hz; `downSolenoid32DC` (x gearbox output
  wheel speed, default 90 %) applies during a 3-2 down-shift only; otherwise 90 % in 2nd-4th and 0 % elsewhere
  [help: drivetrain#gearbox/automatic/gearShift/downSolenoid32DC].
- Line pressure: `output` (ePwmOutputIdx), `pwmFrequency` 300 Hz; `control` 0..100 % maps to `dcMin` 30 % ..
  `dcMax` 100 %; `controlInPN` 100 % in park/neutral, `controlInGear` and `controlShifting` tables (x load, y rpm,
  default 0 %); `changeDuration` 50 ms (2 ms steps), a wait after each control change
  [help: drivetrain#gearbox/automatic/linePressure/control] [def: drivetrain/gearbox/automatic/linePressure].
  `gearShift/durationFromPN` 1000 ms: leaving P/N, control ramps linearly from In park/neutral to In gear
  [help: drivetrain#gearbox/automatic/gearShift/durationFromPN].
- Accumulator: own output, 300 Hz, min 30 %, max 100 %; `control` table (x load, y next) is used while shifting,
  100 % when shifting from P/N, 0 % otherwise; `changeDuration` 50 ms
  [help: drivetrain#gearbox/automatic/accumulator/control].
- Torque converter `drivetrain/gearbox/torqConverter`: output, 300 Hz, min 30 %, max 100 %; activation `gearMin` 4
  (1..4), `engCoolantTempMin` 60 °C, `acceleratorMin` 5.0 %, `acceleratorMax` 40.0 %; `lockThreshold` 150 km/h and
  `unlockThreshold` 120 km/h of gearbox output wheel speed (x load); `lockControl` (x `lockDuration` ms, default
  0 % at 0 ms to 100 % at 1000 ms); channels `slip` (engine rpm vs input speed), `lockDuration`
  [def: drivetrain/gearbox/torqConverter] [help: drivetrain#gearbox/torqConverter/slip].
- `gearRatios`: `first` 2.480, `second` 1.480, `third` 1.000, `fourth` 0.750 (0.001..10.000)
  [def: drivetrain/gearbox/gearRatios].

## 7. Gear selector, park and cranking safety

`drivetrain/gearSelector` (moved from Switches in 115.0 [pdf: changelog p26]): `type`, eGearSelectorType 0=None;
1=Custom; 2=Gearbox CAN stream; default 0 [def: drivetrain/gearSelector/type] [enum: eGearSelectorType].
`position`, eGearSelectorPosition: -1=Error; 0=Unknown; 1=Park; 2=Neutral; 3=Drive; 4=Reverse; 5=Sport; 6=Manual;
7=Up shift; 8=Down shift; 10=Low; 11=1st; 12=2nd [enum: eGearSelectorPosition]. Custom type shows one switch per
position: `park`, `reverse`, `neutral`, `drive`, `sport`, `low`, `first`, `second`, `manual`, `overdriveDisable`
(eSwitchGearSelector: source eSwitchSourceBase 0=None; 1=Input; 2=Custom channel; 5=CAN I/O; analog inputs use a
`voltageMin`..`voltageMax` window, default 2.50..2.50 V; debounce 10 ms) [def: drivetrain/gearSelector/park].

`parkSafetyCondition` (Park engage safety condition), eGearboxParkSafety: 0=Vehicle speed zero and brake active;
1=Vehicle speed zero [enum: eGearboxParkSafety]. Parking lock actuator: [gearshift.md](gearshift.md) section 14.

`cranking/gearboxSafetyCondition` (Gearbox safety condition), eGearboxCrankingSafety: 0=Neutral or parking gear
engaged; 1=Parking gear engaged; shown for DSG, Automatic planetary and GM 8L [def: cranking/gearboxSafetyCondition]
[enum: eGearboxCrankingSafety]. Cranking for Automatic planetary and GM 8L arrived in 232.0 [pdf: changelog p7].

## 8. Torque estimation

`drivetrain/torqueEstimation` feeds gearbox controllers; it needs tuning only with a DSG or another external
controller that wants torque data [help: drivetrain#torqueEstimation]. Gearbox state -51 blocks a shift strategy when
torque estimation is disabled ([gearshift.md](gearshift.md) section 3).

| Id (name) | Unit, axes | Default |
| --- | --- | --- |
| `torqueEstimationEnable` (Enable) | bool | off |
| `torqueMax` (Torque max): the engine's maximum reachable torque | Nm, 50..1500 | 400 |
| `zeroWhenInactive`, `zeroWhenOverrun` (Torque 0 when engine inactive / overrun active) | bool | on, on |
| `engineTorqueBase` (Base): dyno torque at the crank without losses | Nm, x efficiency load, y rpm | 0 |
| `ignAngleCorr` (Ignition angle): % torque loss, x `ignition/corrections/angle` | % | -90 % at -60°, 0 at 0°, +15 % at +10° |
| `cylinderCutCorr` (Cylinders cut correction), x `engine/cylinderCut` | % | 0 at 0 %, -100 % at 100 % |
| `customCorr` (Custom, no axis); `customCorrAdder` (Custom adder, x `sport/nitrous/state`) | %; Nm | 0 |
| `engineTorqueLosses` (Engine losses), x load, y rpm | Nm, -500..0 | 0 |
| `driverRequestTorqueUseEngTrqBase` (Use engine torque base) | bool | on |
| `driverRequestTorqueBase` (Base, shown when the above is off), x `sensors/aps`, y rpm | Nm | 0 |

[def: drivetrain/torqueEstimation] [help: drivetrain#torqueEstimation/engineTorqueBase]. Channels: `engineTorque` (with
corrections and losses), `engineTorquePercent`, `engineTorqueWithoutLosses`, `engineTorqueBasePercent`,
`engineTorqueLossesPercent`, `dsgEngineTorque` (shown with gearbox type 3), `driverRequestTorque` (from the pedal,
for OEM or TCU streams), `driverRequestTorqueWithCorr`, each with a percent twin
[help: drivetrain#torqueEstimation/driverRequestTorque].
How corrections combine (product of percentages or sum) is not documented. Since 101.0 VW/DSG torque is clamped to
torque max [pdf: changelog p35].

## 9. Center differential and oil pressure pump

`drivetrain/centerDiff`, `enable` default off; `state` eCenterDiffState: -1=Blocked - no actuator output; 0=Disabled;
1=Active - Acceleration; 2=Active - Braking; 3=Active - Handbrake override; 4=Active - Launch control override;
5=Active - Engine off override; 6=Active - Debug override [def: drivetrain/centerDiff] [enum: eCenterDiffState].

- Actuator: `actuatorOutput` (ePwmCanOutputIdx), `actuatorPwmFreq` 500 Hz, `actuatorInvertOutput`, `actuatorMinDc`
  0 %, `actuatorMaxDc` 100 %.
- Duty: `actuatorDC/acceleration` (x `sensors/vehicleSpeed` 0..200 km/h, y `sensors/tps1` 0..100 %), `braking`
  (x vehicle speed); overrides `useHandbrakeOverrideDC` (0 %, optional "Do not use when brake pressed"),
  `useLaunchOverrideDC` (100 % for `launchOverrideDcSustainTime` 1.0 s, 0..25), `useEngineOffFixedDC` (on, 0 %),
  `useDiagFixedDcOverride` (50 %) [def: drivetrain/centerDiff/actuatorDC].
- Oil pressure pump: `mode` eActiveDiffPumpControlMode 0=Off; 1=Pressure based; `output`, `invertOutput`;
  `oilPressMin` 800 kPa, `oilPressMax` 1300 kPa, `oilTempMax` 120 °C, `activeTimeout` 5.0 s (0..25); state
  eCenterDiffOilPumpState -2=Blocked - max oil temperature; -1=Blocked - timeout reached; 0=Disabled; 1=Armed;
  2=Active [def: drivetrain/centerDiff/oilPressurePump] [enum: eActiveDiffPumpControlMode] [enum: eCenterDiffOilPumpState].
  Which sensors supply the oil pressure and temperature is not documented.

## 10. Speed limiter and cruise control

Speed limiter `vehicle/speedLimiter` holds a maximum vehicle speed always, or only while its custom channel is true
(the help suggests full course yellow) [help: vehicle#speedLimiter]:

- `enable` off; `state` eActiveInactiveState 0=Inactive; 1=Active; custom condition `useCustomChannel` /
  `activationChannel`. `targetErrorMin` -10 km/h (-20..20): the help says no action below "target speed minus this
  value", which with -10 reads target + 10 km/h; its error definition and axis advice give target - 10 km/h, as for the
  pit limiter. Unsettled until a log of `state` against `targetError` shows it [def: vehicle/speedLimiter]
  [help: vehicle#speedLimiter/targetErrorMin] [help: vehicle#speedLimiter/dbwTargetLimit].
- `target` 250 km/h (10..500); `variableTarget` with `variableTargetChannel` (km/h) replaces it.
- `targetError` = actual speed minus target, km/h with 0.1 resolution; negative below target
  [help: vehicle#speedLimiter/targetError].
- Means, in order of use: `dbwTargetLimit` (%, x target error, y gear; default 5.0 %); `ignAngleCorrectionBase`
  (°ADV, -120..0, x target error) rate-limited by `ignAngleCorrRateMax` 3.00 °/rev; `cylinderCutBase` (%, x target
  error, y gear), `cylinderCutType` eCylindersCutType (0=Ignition and fuel; 1=Only fuel; 2=Only ignition; default 0),
  `cylinderCutRateMax` 3.00 %/rev [help: vehicle#speedLimiter] [def: vehicle/speedLimiter/dbwTargetLimit].
- The help asks that the first x breakpoint of each table equal `targetErrorMin` while the axis is the target error
  [help: vehicle#speedLimiter/dbwTargetLimit]. The definition defaults do not: x starts at -5 km/h (DBW, cut) and
  -2 km/h (ignition) against -10.
- Cut source 7=Max speed limiter in `engine/cylinderCutSource` is probably this strategy [enum: eCylindersCutSource]
  [assumed]. The pit limiter is separate: [motorsport.md](motorsport.md).

Cruise control `vehicle/cruiseControl` [help: vehicle#cruiseControl] [def: vehicle/cruiseControl]:

- Needs `switches/ccCancel`, `brakeActive` and `clutchDisengaged` configured (clutch not needed with DSG); the clutch
  or brake switch must be pressed to activate; speed within `vehicleSpeedMin` 30 .. `vehicleSpeedMax` 255 km/h;
  optional custom channel. Driver switches: `ccSet`, `ccResume`, `ccCancel`, `ccDisable`, `ccPlus`, `ccMinus`.
- `vehicleSpeedTargetMargin` 20 km/h: below target minus margin the DBW target goes to `dbwTargetMax` (50.0 %) at
  20 %/s, otherwise to `dbwTargetMin` (3.5 %) [help: vehicle#cruiseControl/vehicleSpeedTargetMargin];
  `vehicleSpeedChangeStep` 5 km/h per plus/minus press; `vehicleSpeedTargetRamp` 5 km/h/s.
- `dbwTargetBase` (%, x gear, y target speed) plus PID: P 4.00 %/(km/h), I 1.00 %/(km/h s), D 0.000, integral limit
  15.0 %, output -50.0..50.0 %.
- `state` eCruiseControlState: -6=Blocked: vehicle speed out of range; -5=Blocked: canceled by RPM limiter;
  -4=Blocked: engine is not running; -3=Blocked: custom activation condition not met; -2=Blocked: none of required
  switches pressed; -1=Blocked: required switch(es) not configured; 0=Disabled; 1=Inactive; 2=Inactive: suspended by
  user; 5=Active; 6=Active: suspended by Overrun; 7=Active: suspended by ALS; 8=Active: suspended by blip; 9=Active:
  suspended by acceleration pedal [enum: eCruiseControlState]. Camaro/Corvette stream cruise was fixed in 261.5
  [pdf: changelog p1].

## 11. Vehicle CAN stream and air conditioning

`vehicle/canStream/type`, eVehicleCANStreamType: 0=None; 1=Ford RS/ST220 MK2; 2=Continental ABS MK60; 3=Nissan 350Z;
4=Lotus Evora Manual; 5=Lotus Evora Automatic; 6=Lotus Exige; 7=Lotus Exige Cup R; 8=VW Golf MK4 R32; 9=VW PQ35;
10=BMW Z4; 11=BMW E46; 12=BMW E46 M3; 13=Mini Cooper R53; 14=Mitsubishi Lancer Evo X; 15=Can-Am Maverick 900 Turbo;
16=Can-Am Maverick X3 Turbo RR; 20=Polaris RZR; 21=Mazda RX8; 22=Toyota GT86/Subaru BRZ; 23=BMW E90; 24=Renault
Clio; 25=Renault Clio 3; 26=Chevrolet Corvette C6; 27=Seat Leon Cupra III (MQB); 28=Suzuki Jimny IV; 29=Subaru
Impreza III (GH); 30=Chevrolet Corvette C7 / Camaro 6; 31=Mini Cooper R56 [enum: eVehicleCANStreamType]. The ECU
emulates the OEM ECU for other modules [help: vehicle#canStream]. `canBus` default CAN 2; CAN 1 is fixed at 1 Mbps,
CAN 2 speed is set under Communication [help: vehicle#canStream/canBus]. Type-specific options (VW codes and module
emulation, BMW E90/Mini R56 ABS/CAS/airbag/comfort emulation, Lotus TPMS, Clio 3 IMMO frame 0x511, Polaris, Can-Am,
Ski-Doo Mach Z (rule on type 19, which the enum lacks), RX-8, Corvette/Camaro warning temperatures and channels) follow the type
[def: vehicle/canStream].
Each emulation replaces a module that must be absent. Frames and buses: [can.md](can.md).

Air conditioning `vehicle/ac`: `mode` eAcMode 0=Disabled; 1=Compressor clutch engage; 3=External module control
(hides the clutch and activation groups) [enum: eAcMode]. Clutch `clutchOutput`, invert, `clutchEngageDelay` 250 ms
(0..1000). Activation (all conditions must hold): RPM 500..5000, refrigerant pressure 300..2000 kPa with 500 kPa hysteresis, TPS
max 70 %, coolant max 115 °C, `recoveryDelay` 2.0 s [def: vehicle/ac] [help: vehicle#ac/Groupactivation].
`requestedFanSpeed` (definition "Requested coolant fan speed") rises linearly from 0 % at pressure min to 100 % at
pressure max for PWM fans [help: vehicle#ac/requestedFanSpeed]. State eAcState: -8=Blocked: Recovery delay;
-7=Blocked: Coolant temperature high; -6=Blocked: Throttle position high; -5=Blocked: Pressure high; -4=Blocked:
Pressure low; -3=Blocked: RPM high; -2=Blocked: RPM low; -1=Blocked: Evaporator temp. cycling switch active;
0=Inactive; 1=Active: clutch engage delay; 2=Active [enum: eAcState].

## 12. Base map observations

Shipped values, not recommendations. Four of the seven base maps carry a non-default gearbox type: BMW S54B32
(1=Sequential manual lever), BMW S65B40 (2=Sequential paddle-shift), and the Camaro and Corvette maps, whose LT1
project uses 7=GM 8L while the LT4 project uses 0 (their transmission parts switch to 5 or 7). B48, B58 and Mini
R56 use 0 [maps: BMW S54B32] [maps: BMW S65B40] [maps: Camaro Gen6 LT1 LT4] [maps: Corvette C7 LT1 LT4].

- BMW S54B32 (project 0.216): gear source 1 on Analog 14 with default ratios and default in-gear voltages; vehicle
  speed source 2=Average wheel speed, rear drive; speed sensors 1..4 on custom channels `ABS_wheel_FL/FR/RL/RR`,
  ratio 0.065 km/h/Hz; but `wheelFL` and `wheelFR` both use 3=Speed sensor 2 (the FR channel); sensor 1 is unused;
  clutch switch None; rear axle defaults [maps: BMW S54B32].
- BMW S65B40 (project 0.216): gear position on Analog 5 with 5V output B, bands R 0.38, N 0.71, 1st 1.33 .. 6th
  4.56 V, gear tolerances 0.17..0.25 V (R and N 0.10..0.20 V); ratios 13.1..32.0 km/h/1000rpm; all wheels from CAN
  stream, vehicle speed from the driven (rear) axle [maps: BMW S65B40].
- S54 note: its speed sensor inputs are CAN-received user channels (`ABS_wheel_*`, factor 1, offset -10), so 0.065
  scales CAN counts, not a tooth frequency [maps: BMW S54B32].
- Camaro/Corvette manual part: gear source 1 with 5=Two digital inputs (X Digital 4, Y Digital 3), 7 gears;
  clutch switch 4=Clutch position sensor on Analog 5 (4.05 V released, 1.25 V pressed, engaged below 20 %,
  disengaged above 85 %); `cranking/requiresClutch` on; output speed sensor with 30 teeth. Automatic part: gear source
  2=Gearbox strategy, 8 gears, selector 2=Gearbox CAN stream. The Camaro description says 6-speed manual while the
  part sets 7 forward gears [maps: Camaro Gen6 LT1 LT4].
- Torque estimation is enabled in B48 (max 350 Nm), LT1 (650 Nm, base peak 599 Nm, x axis rebinned to ignition load)
  and LT4 (900 Nm, peak 868 Nm) [maps: BMW B48B20A Gen 1] [maps: Camaro Gen6 LT1/LT4]. Of the "Torque 0" options
  (default on/on), B48 keeps "when engine inactive" on and "when overrun active" off; the LT1 and LT4 projects in
  both LT maps turn both off [maps: BMW B48B20A Gen 1] [maps: LT1_Base_v1.3, LT4_Base_v1.3].
- Speed limiter, cruise control and center differential are off in all seven.

## 13. Source conflicts and gaps

- The help for `sensors/gear` still calls source 2 "Vehicle specific CAN Stream"; the enum text "Gearbox strategy" is
  what the client shows. Help ids count arrays from 0 (`tps0`), projects and channels from 1 (`sensors/tps1`).
- The help gives the clutch, neutral-engaged and reverse-engaged switches eWithSensorSwitchSource (4=Sensor input); the
  definition overrides them with eClutchSwitchSource and eGearsSwitchSource.
- The help for `clutchPos/disengagedMinPosition` says "considered to be engaged" (should read disengaged).
- The vehicle speed filter description conflicts with its 100 % default (section 2).
- Speed limiter: default table axes do not start at the default `targetErrorMin`, and the help's activation
  sentence contradicts its error sign (section 10).
- `drivetrain/rearAxle` has a stray `-->` after its control rule in the definition.
- Not documented: wheel speed `bias`, AWD axle handling, torque estimation combination rule, oil pump sensor
  sources, line pressure change duration semantics beyond "delay". The Software Guide has no drivetrain chapter.

## 14. Flaws to look for

- `sensors/gear/source` 1 with in-gear voltages at the definition defaults (raw 400, 900, 1400 ...): bands not
  calibrated; check `gearPos/diagnostics` for -5/-6.
- Tolerances wider than half the gap to the next gear: -6=Error: voltage matches two gears.
- Calculated gear with ratios at defaults (1st 8.5 km/h/1000rpm): wrong gear in gear-based tables.
- Wheel source mapped to the wrong speed sensor (S54 pattern: FL on Speed sensor 2): front axle speed equals one wheel.
- `driveType` 0=Front on a rear-drive car: driven/undriven axles swapped for traction control and vehicle speed.
- Speed sensor `ratio` left at 1.000 km/h/Hz with a real toothed wheel: speed typically 5 to 20 times too high
  (section 3 formula).
- Clutch switch on custom channel "zero" or None while launch, cruise or reject-if-clutch logic is used.
- Automatic planetary with `rearAxle` defaults: output wheel speed, shift thresholds and lock thresholds wrong.
- Line pressure `dcMin`/`dcMax` not matched to the solenoid's duty-to-pressure direction: control 0..100 % works
  backwards [assumed].
- Torque estimation off with DSG or Shiftec: torque frames carry no estimated torque; gearbox state -51.
- `engineTorqueBase` above `torqueMax`: percent channels and TCU torque saturate.
- Speed limiter tables whose first x value differs from `targetErrorMin`.
- Cruise control enabled without `ccCancel` configured: state -1.
