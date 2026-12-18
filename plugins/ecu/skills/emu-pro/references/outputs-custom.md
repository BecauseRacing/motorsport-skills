# EMU PRO: outputs, switches and user logic (custom elements)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Output assignment model
- 2. Output resources, test tools, H-bridge limits
- 3. Built-in output functions at a glance
- 4. Function details
- 5. LIN devices, thermostat, oil pressure regulator
- 6. Custom outputs A to J, custom DC motor, custom stepper
- 7. Switches
- 8. Project Tree: tables, Numbers, Logical Functions, Timers, groups, limits and quotas
- 9. Scripting
- 10. How user items are stored
- Flaws to look for

Pin numbers and electrical limits: [pinouts.md](pinouts.md), [hardware.md](hardware.md). CAN frames, keypads and CAN-fed
inputs: [can.md](can.md). Sensors: [sensors.md](sensors.md). Log rates: [logging.md](logging.md). File layout:
[project-file.md](project-file.md).

## 1. Output assignment model

- Every function that drives hardware has an `output` variable whose drop-down is a resource list (`resourceType="output"`).
  The stored value is the list number, so the same number means the same pin everywhere. The Smart Grid resolves conflicts when
  an output is assigned twice; hidden outputs no longer conflict (226.0). [def: outputs/fuelPump/output], [pdf: changelog p13]
- Numbers (the `hardware="PRO16"` items exist only on PRO-16):

| Resource | Values | PRO-8 | PRO-16 extra |
| --- | --- | --- | --- |
| None | 0 | | |
| Ignition 1 to 8 | 1 to 8 | yes | Ignition 9, 10 = 9, 10; Ignition 11, 12 = 55, 56 (active coils only, same pins D14, D20 as H-bridge 4A, 4B [pdf: pinout16 p3]) |
| Injector 1 to 8 | 11 to 18 | yes | Injector 9 to 16 = 19 to 26 |
| Auxiliary 1 to 12 | 27 to 38 | yes | Auxiliary 13 to 16 = 39 to 42 |
| H-bridge 1A to 3A / 1B to 3B | 43 to 45 / 47 to 49 | yes | 4A = 46, 4B = 50 |
| H-bridge 1 to 3 (full bridge) | 51 to 53 | yes | H-bridge 4 = 54 |
| CAN I/O Output 1 to 4 | 57 to 60 | module outputs | |
| CAN | 71 | | |
| LIN | 72 | | |

  [enum: eIgnitionOutputIdx], [enum: eInjectorOutputIdx], [enum: eAuxiliaryOutputIdx], [enum: eHbridgeOutputAIdx],
  [enum: eHbridgeOutputBIdx], [enum: eHbridgeOutputIdx], [enum: eCSBOutputIdx], [enum: eCanOutputIdx], [enum: eLinOutputIdx]
- Lists a function offers (the base lists are merged):
  `eStandardOutputIdx` = Auxiliary + Injector + single H-bridge outputs (A and B); `eStandardCSBOutputIdx` adds CAN I/O
  outputs; `eStandardCanOutputIdx` adds CAN; `eStandardCanCSBOutputIdx` adds both; `ePwmOutputIdx` = Auxiliary + Injector +
  H-bridge B outputs only (so no A output and no ignition output can do PWM); `ePwmCanOutputIdx` adds CAN;
  `ePwmCanLinOutputIdx` adds CAN and LIN; `eDirectOutputIdx` = Injector + single H-bridge; `eLambdaControllerHeaterOutputIdx`
  = Auxiliary 1 to 4 only. Unused injector outputs can therefore serve as extra auxiliary outputs. [enum: eStandardOutputIdx],
  [enum: ePwmOutputIdx], [enum: eStandardCanCSBOutputIdx], [enum: ePwmCanLinOutputIdx], [enum: eLambdaControllerHeaterOutputIdx]
- Output types: `eOutputType` On/Off = 0, PWM = 1; custom outputs add Frequency = 2; test types `eOutputTestType` On/Off = 1,
  PWM = 2, Saturated = 4, Peak and Hold = 8. [enum: eOutputType], [enum: eCustomOutputType], [enum: eOutputTestType]
- Inversion: most functions have `invertOutput` (bool). The setting is hidden when the output is CAN (71), and the help calls it
  a way to test the relay. For H-bridge single outputs the electrical side is the resource's Active state, `eActiveState`:
  "Low side (GND)" = 1, "High side (12V)" = 2 (default 1). [def: outputs/mainRelay/invertOutput],
  [def: resources/hbridgesA/activeState], [enum: eActiveState], [help: outputs#mainRelay/invertOutput]
- Tools: Tools, Assigned outputs and Assigned inputs list every pin with its function (custom names and connector pin numbers
  in exports since 226.0). Tools, Test outputs switches outputs of each category on and off, sets PWM frequency and runs
  per-cylinder sequences for ignition and injectors. [pdf: guide p10], [pdf: guide p11], [pdf: changelog p13]
- Base-map text tells the user to check Assigned outputs and Assigned inputs before loading a map. [maps: BMW S54B32]

## 2. Output resources, test tools, H-bridge limits

`resources` scope, groups with counts: Digital 10, Analog 20, Precision analog 8, Lambda controllers 2, SENT messages 4,
SENT channels A and B 4 each, CAN I/O switch inputs 8, CAN I/O analog inputs 8; outputs: Injector 16, Auxiliary 16, H-bridge
A 4, H-bridge B 4, H-bridge 4, CAN I/O outputs 4. Counts exceed PRO-8; the unused entries are hidden. [def: resources]

- Auxiliary and Injector resources: `current` channel (u8, 5 Hz, scale raw x 3050 / 32767, unit A, gauge 0 to 25). Test
  variables: type, enable, PWM frequency (auxiliary 20 to 2000 Hz, injector 20 to 10000 Hz), duty cycle 0 to 100 %, and for
  injectors peak current, peak time, hold current, test frequency (0 to 500 Hz) and test time. [def: struct eInjectorResource],
  [def: struct eAuxiliaryResource]
- H-bridge A resource: `active` channel, `activeState`, on/off test only. B resource: also test output type, DC and
  frequency 5 to 8000 Hz. Full H-bridge resource: `currentLimit` (`eHbridgeMaxCurrent`: 1.5 A = 0, 4.0 A = 1, 6.6 A = 2
  default, 8.6 A = 3), `state` bitfield, `resetCommand`, test type, DC (signed, -100 to 100 %) and frequency. [def: struct
  eHbridgeResource], [enum: eHbridgeMaxCurrent]
- Current limit behaviour (help): current is measured on the high side; above the limit for 11 us the low side output
  switches high (both outputs high); it reconnects when current is below the limit and 100 us have passed. It works only when
  the bridge is used as an H-bridge; as single outputs only overtemperature and short protections remain. Two bridges can be
  synced (the other must be H-bridge 1 as master) and the limit is then disabled for both. [help: resources#hbridges0/currentLimit],
  [help: outputs#customDcMotor/syncedOutput]
- `eHbridgeErrors` bits of the bridge state: 0 Write error, 1 Wrong chip ID, 2 Current limit, 3 Current reduction,
  4 Overtemperature, 5 Outputs disabled, 6 Short to battery OUTA, 7 Short to ground OUTA, 8 Short to battery OUTB,
  9 Short to ground OUTB, 10 Short across load, 11 Undervoltage, 12 Open load (hbridge), 13 Open load OUTA, 14 Open load OUTB.
  [enum: eHbridgeErrors]
- CAN I/O outputs: resource with test output state only; they work after `communication/canSwBoard` is set, see
  [can.md](can.md) section 9. [def: struct eCSBOutResource]

## 3. Built-in output functions at a glance

All in scope `outputs` unless noted. "Out" is the list used. State channels are 5 Hz.

| Function (id) | Out | Notes |
| --- | --- | --- |
| Main relay (`mainRelay`) | Std CAN CSB | `enableEngineOff` default 0 |
| Starter relay (`starterRelay`) | Std CAN CSB | `autostartTimeout` shown if cranking requires brake or clutch, or when an output is set |
| Fuel pump (`fuelPump`) | Std CAN | mode On/Off, PWM open loop, PWM closed loop; `canType` |
| Start lock (`startLock`) | Std CAN CSB | requires brake and clutch switches by default |
| Coolant fans (`coolantFan`, 2 items) | Std CAN, PWM CAN | modes Disabled, On/Off, PWM, 2-speed |
| Tacho (`tacho`), Speedometer (`speedometer`) | PWM | frequency per rpm or per speed |
| Alternator (`alternator`) | PWM CAN LIN | voltage target table, PID, LIN models |
| Shift light (`shiftLight`) | Std CAN CSB | RPM per gear |
| Water pump (`waterPump`), Wipers (`wipers`) | LIN | LIN only |
| Thermostat (`thermostat`) | PWM or H-bridge | electronic thermostat, PID |
| Oil pressure regulator (`oilPressRegulator`) | Std (binary), PWM | on/off, PWM open or closed loop |
| Custom outputs A to J (`customOutputA`...) | Std CSB | free assignment to any channel |
| Custom stepper (`customStepperMotor`), custom DC motor (`customDcMotor`) | H-bridge | position control |
| Air conditioning (`vehicle/ac`) | Std CAN CSB | clutch output, scope Vehicle |
| Check light (`engine/checkLight`) | none | channel only, no output (section 4) |

The outputs scope holds only the functions above. Other strategies carry their own output variables in their own scopes (the
nitrous jet output is `ePwmCanOutputIdx`, for example); anything without a strategy goes through a custom output.
[def: outputs], [def: sport/nitrous] Outside `outputs`, "CAN" (71) is offered by the nitrous jet and bottle heater, the gearbox
up-shift, down-shift, shift pump and cable blipper outputs and the center diff actuator and oil pump; custom outputs do not
offer it. Full id list: [shared-pmu-adu.md](shared-pmu-adu.md) section 4. [enum: eCanOutputIdx]

## 4. Function details

Raw to display: displayed = raw / `divider`; a fractional divider multiplies (divider 0.5 means displayed = raw x 2).

**Main relay.** `output`, `invertOutput`, `enableEngineOff` (default 0). Help: the relay supplies injectors and coils; with the
option off it is active only when Engine/State is not Inactive. [def: outputs/mainRelay], [help: outputs#mainRelay/enableEngineOff]

**Starter relay.** `state` (eStarterRelayState: -4 Blocked stop engine switch, -3 Blocked engine running, -2 Blocked cranking
blocked state, -1 Blocked autostart interrupted, 0 Inactive, 1 Autostart, 2 Active). `autostartTimeout`: u16 ms, raw 0 to 250,
divider 0.1 (shows 0 to 2500 ms), default 0. Help: with a Start/Stop switch the starter engages when the clutch or brake switch is recognised and
stays on until the engine runs or the timeout ends. [def: outputs/starterRelay], [enum: eStarterRelayState],
[help: outputs#starterRelay/autostartTimeout]

**Fuel pump.** [def: outputs/fuelPump]
- `mode` (`eFuelPumpMode`): On/Off 0, PWM open loop 1, PWM closed loop 2. `canType` (`eFuelPumpCanType`): None, BMW EKP E90,
  GM pressure based, GM duty cycle based. `invertOutput` and `mode` are hidden when the output is CAN. [enum: eFuelPumpMode],
  [enum: eFuelPumpCanType]
- Priming: `primingTime` u8 raw 0 to 255 divider 10 (default 10 = 1.0 s); `usePrimimgPressMax` (bool) with `primingPressMax`
  (kPa g, raw 0 to 250, divider 0.2, default 60 = 300 kPa g) so priming runs only when fuel pressure is below the threshold.
  Priming exists when an output is set or a CAN pump type is chosen.
- PWM: `freq` 10 to 2000 Hz default 100 (shown when output is not CAN, mode is not On/Off and the CAN type is not GM duty
  cycle based); `dcBase` table
  (u16, divider 10, default 1000 = 100 %);
  `dcMin` raw 20 (10 %), `dcMax` raw 180 (90 %), `dcPriming` raw 20 (10 %), `dcEngineOff` raw 20 (10 %), all divider 2 (raw 200
  = 100 %); `dc` channel. The axis of `dcBase` is not set in the definition or the help; the S54 map uses `fuel/volumetricFlow`.
  [enum: eFuelPumpMode], [maps: BMW S54B32]
- Closed loop: `pressureTarget` channel with `pressureTargetBase` table (kPa g, default 500) and `pressureTargetCranking`
  (default 500, 10 to 1200); PID P 40, I 400 (divider 100, units % per kPa g and % per (kPa g x s)), D 0 (divider 1000),
  `pidOutMin` -100, `pidOutMax` 100, `pidIntegralTLimit` 50. `flowTarget` (table, u8 %, default 50) is BMW EKP only; the target
  channel also shows for the GM CAN types.

**Start lock.** `state`; Activation group: `requireBrake` and `requireClutch`, both default 1 (shown when output is not None).
Help: active when the engine is not running and the conditions are met. [def: outputs/startLock], [help: outputs#startLock]

**Coolant fans** (two items, struct `eCoolantFan`). [def: outputs/coolantFan]
- `mode`: Disabled 0, On/Off 1, PWM 2, 2-speed 3 (`eCoolantFanMode`). `controlSource` (default 1): Custom (open loop) 0, Coolant
  temperature 1, Radiator coolant temperature 2, Oil temperature 3. `state` (eCoolantFanState: -5 Blocked custom deactivation
  channel true, -4 Blocked above vehicle speed limit, -3 Blocked engine off, -2 Blocked cranking, -1 Inactive, 0 Disabled, 1
  Active engage delay, 2 Active slow, 3 Active, 4 Active sensor error, 5 Active CLT above critical temperature, 6 Active
  thermostat in engine off cooling). [enum: eCoolantFanMode], [enum: eCoolantFanControlSource], [enum: eCoolantFanState]
- Outputs: `output` (std CAN), `outputPWM` (PWM CAN), `outputSlow` for 2-speed, `fastBothOutputsActive` (default 1: both
  outputs on in fast; off: in fast the slow output is off and the main output on), `freq` 10 to 2000 Hz default 100.
- Temperature group: `tempTarget` table (u8 degC, default 90), `tempHysteresis` (default 2 degC), `tempTargetSlow` (default 80
  degC), `targetError` channel; `useThermostatTarget` with `thermostatTargetOffset` (-50 to 0, default -10) for the radiator
  source. PWM duty `dcBase` is a table on the temperature error (axis -1, 0, 1, 2, 5, 10 degC), `dcMin` and `dcMax` divider 2.
- Activation group: `tempTargetErrorMin` (default -10 degC, PWM mode only, not for open loop), `vssMax` (default 100 km/h, max raised
  to 500 in a later release), `inactiveWhenEngineOff` (0), `activateWhenEngineOffCooling` (1) with
  `engineOffCoolingDcMin` (raw 40 = 20 %) and slow
  or fast, `inactiveWhenCranking` (1), `useCustomChannel` with `deactivationChannel` (non-zero turns the fan off),
  `activateWhenACActive` (1) with `acActiveDcMin` (raw 40 = 20 %) and slow or fast, `engageDelay` (On/Off and 2-speed, raw 125 divider 0.5 = 250 ms),
  `activateWhenSensorError` (1), `criticalCltTemp` (default 110 degC). Open loop in On/Off and 2-speed adds `openLoopActivationChannel` (and a
  slow one): active when non-zero. [def: struct eCoolantFan], [enum: eCoolantFanSlowFast], [help: outputs#coolantFan0/tempTarget],
  [pdf: changelog p16], [pdf: changelog p17]

**Air conditioning (`vehicle/ac`).** `mode` (eAcMode: Disabled 0, Compressor clutch engage 1, Variable displacement compressor
2, External module control 3); `state` (eAcState: -8 Recovery delay, -7 Coolant temperature high, -6 Throttle position high,
-5 Pressure high, -4 Pressure low, -3 RPM high, -2 RPM low, -1 Evaporator temp. cycling switch active, 0 Inactive, 1 Active
clutch engage delay, 2 Active). Clutch: output, invert, `clutchEngageDelay` (raw 125 divider 0.5 = 250 ms). Activation defaults (all
must hold for the compressor to engage [help: vehicle#ac/Groupactivation]): RPM 500 to 5000, pressure 300 to 2000 kPa (not
gauge) with 500 kPa hysteresis, throttle max 70 %, coolant max 115 degC, recovery delay 2.0 s (raw 20, divider 10).
`requestedFanSpeed` channel (u8, divider 2) is the fan demand for a PWM fan: 0 % at `pressureMin`, rising linearly to
100 % at `pressureMax`. Activation switch and evaporator cycling switch are in section 7. [def: vehicle/ac], [enum: eAcMode],
[enum: eAcState], [help: vehicle#ac/requestedFanSpeed]

**Tacho and speedometer.** `output` (PWM list), `ratio` (u16, raw 1 to 65000, divider 100, default 100; tacho unit Hz/rpm,
speedometer unit empty: the help says the unit is missing). [def: outputs/tacho], [def: outputs/speedometer],
[help: outputs#speedometer/ratio]

**Alternator.** `output` (PWM CAN LIN). PWM: `freq` 10 to 2000 Hz (default 100), `invertOutput`, table `voltageTarget` (4x4,
u8 divider 10, default 135 = 13.5 V; axes efficiency load and rpm), duty `dcBase` (divider 2), `dcMin` 0 and `dcMax` 200
(raw), PID P 40 and I 400 (divider 100, % per V and % per (V x s)), D 10 (divider 1000), out min -100 (negative allowed
since 261.0.1), out max 100, integral limit 100. LIN: `alternatorLinModel` (Denso 104211-2300 = 0, Generic version B1 = 1),
`alternatorLinChipTemperature` (u8, offset -40), `alternatorLinDiagnostics` bits: 0 High temperature, 1 Mechanical
failure, 2 Electrical failure, 3 LIN timeout, 4 LIN error, 5 Slave not responding. The help lists Denso 104211-2300 (Suzuki
Jimny IV), Denso 104211-1052 (BMW B48/58) and FoMoCo H1BT-10300-EC (Ford Fiesta Gen 7); the model list has only two entries
and the mapping is not documented. [def: outputs/alternator], [enum: eAlternatorLinModel], [enum: eAlternatorLinDiagnostics],
[help: outputs#alternator], [pdf: changelog p5]

**Shift light.** `state`, `output`, `invertOutput`, `rpmDefault` (neutral, reverse, unknown gear) and `rpmFirstGear` to
`rpmTenthGear` (u16 rpm, 500 to 20000, default 6500 each), `blinkingRPM` (default 8500). The help has no text for 9th and
10th. [def: outputs/shiftLight], [help: outputs#shiftLight/blinkingRPM]

**Check light.** `engine/checkLight` (bool channel) and `checkLightSource` (eCheckLightSource: 0 None, 1 Engine coolant
temperature, 2 Intake air temperature, 3 Manifold absolute pressure, 4 Lambda sensors, 5 Knocking, 6 Flex fuel, 7 Throttle,
254 Custom). Activation flags all default 1: CLT, IAT, MAP, Lambda, Knock, Flex fuel, Throttle; plus `checkLightCustom`
channel. It has no output of its own: the Corvette LT1 map drives CAN I/O Output 2 (58) from Custom output A named "Check eng"
with activation channel `engine/checkLight`. [def: engine/checkLight], [enum: eCheckLightSource], [maps: Corvette C7 LT1 LT4]

## 5. LIN devices, thermostat, oil pressure regulator

- Water pump: LIN only. `linWaterPumpModel` Pierburg CWA400, `speedTarget` table (u8 %, 0 to 100), `currentSpeed` channel.
  Wipers: LIN only; `linWipersModel` Ford Fiesta MK7 = 0, Toyota Supra MK5 = 1, Bosch WDA = 2; channels for fast, slow and
  intermittent activation and the intermittent interval in seconds (default 0 s if none). `linBusVersion` is per device when
  `communication/linBusVersionScope` is Per device. Bus speed is set in [can.md](can.md) section 1.
  [def: outputs/waterPump], [def: outputs/wipers], [help: outputs#wipers/intermittentIntervalChannel]
- Thermostat (`thermostat`, `enable` bool): `state` (eThermostatState: -3 Error above CLT limit, -2 position sensor failure,
  -1 CLT sensor failure, 0 Inactive, 1 Warmup, 2 Normal operation, 3 Engine off cooling), `posTarget` channel. Actuator: output
  type `ePwmOutType` Full H-bridge = 0 or Single output = 1 (experimental), `output`, `syncedOutput`, `deadband` (raw
  5, divider 10 = 0.5 %), `dc` with `dcMin` -100, `dcMax` 100, `dcRateMax` 2000 %/s, `freq` 10 to 8000 Hz default
  2000, PID P 1000 and
  I 500 (divider 100), D 0, integral limit raw 750. Warmup: `warmupPosition` table, `warmupMaxTemp` 70 degC, hysteresis 5.0 degC.
  Normal: `tempTarget` table, `minCoolingPos` 0, `maxCoolingPos` 100, PID P 100, I 100 (divider 100), deadband. Engine off:
  `engineOffPosition`, `engineOffMinTemp` 70. Fail safe: `failSafeMaxTemp` 120 degC, `failSafePosition` (0 or 100), timeout
  5 s. Help: BMW B48/B58 0 % = minimum cooling, 100 % = maximum; VW EA888 0 % = maximum cooling, 63 % = minimum, 63 to 100 %
  engine off cooling. A position sensor must be configured in Sensors. [def: outputs/thermostat], [enum: eThermostatState],
  [help: outputs#thermostat], [help: outputs#thermostat/minCoolingPos]
- Oil pressure regulator: `mode` (eOilPressRegMode: Disabled 0, On/Off 1, PWM open loop 2, PWM closed loop 3), `state`
  (eOilPressRegState: -3 Blocked afterstart delay, -2 Blocked engine not running, -1 PWM open loop sensor error, 0 Disabled, 1
  On/off inactive, 2 On/off active, 3 PWM open loop, 4 PWM closed loop), `afterstartDelay` (raw 10, divider 10 = 1 s),
  `outputBinary` (std list) or `outputPWM`, `activation` table (0 or 1), `pressureTarget` table (kPa g, u8 with
  multiplier 10, default raw 50; display value not documented),
  `frequency` (0 to 2000 Hz, default 150), duty `dutyCycleBase`, `dutyCycleMin` 10 and `dutyCycleMax` 90 (%), PID P 100 and I 200 (divider
  1000), `invertCtrl`, out min and max, integral limit 50. The Corvette LT1 map uses mode On/Off on output 33
  (Auxiliary 7). [def: outputs/oilPressRegulator], [enum: eOilPressRegMode], [enum: eOilPressRegState], [maps:
  Corvette C7 LT1 LT4]

## 6. Custom outputs A to J, custom DC motor, custom stepper

- Ten user outputs (struct `eCustomOutput`; A to E at first, F to J added in a later release). Fields: `name`
  (string10), `output` (std CSB
  list), `mode` (On/Off 0, PWM 1, Frequency 2), `activationChannel` (any channel, including Project Tree elements), `state`
  channel. For PWM: `pwmFreq` u16 16 to 2000 Hz default 100, `pwmDcBase` table (u12, divider 10, default 1000 = 100 %), `pwmDcMin`
  0 and `pwmDcMax` 100 (%), `pwmDcInactive` (divider 10, default 0), `pwmDC` channel. For Frequency: table `outFreq` (u16 Hz,
  10 to 8000, default 100). [def: struct eCustomOutput], [enum: eCustomOutputType], [pdf: changelog p32]
- Mode is selectable only for output values below H-bridge 1A (injectors and auxiliaries) and for H-bridge B outputs; H-bridge A
  and CAN I/O outputs are On/Off only. The activation channel shows once an output is set. [def: struct eCustomOutput],
  [pdf: changelog p11]
- Changelog: custom output max frequency raised to 8 kHz (the definition allows 8000 Hz only for Frequency mode, PWM `pwmFreq` max 2000); minimum PWM frequency for H-bridge outputs lowered to 10 Hz from 16
  (the definition still has `pwmFreq` minimum 16: which one the firmware enforces is not documented); the "Duty cycle Base"
  channels of custom outputs were removed; an activation channel for the frequency mode was fixed in 261.5. [pdf: changelog p12],
  [pdf: changelog p4], [pdf: changelog p11], [pdf: changelog p1]
- Custom DC motor (`customDcMotor`): `enable`, `type` (Without return spring 0, With return spring 1), H-bridge
  `output`, `syncedOutput`
  (only when output is H-bridge 1), `invertOutput`, `positionTarget` table (u12 %, default 0), `deadband` (raw 5,
  divider 10 = 0.5 %), `baseDC` table
  (type 1 only), `dc` with min -100, max 100, `dcRateMax` 2000 %/s, `freq` 10 to 8000 Hz default 2000, PID P 1000 I 500 D 0 and
  integral limit. [def: outputs/customDcMotor], [enum: eDCActuatorType]
- Custom stepper (`customStepperMotor`): `enable`, `configuration` (struct `eStepperMotor`: mode Open loop 0, Closed loop 1;
  winding 1 and 2 H-bridge outputs, invert per winding), `positionTarget` table, `positionPercent`, `positionSteps`, `deadband`
  (closed loop). Struct also holds `stepsCount` (default 300, 1 to 10000, open loop), `stepFreq` (`eStepperFreq`: 500, 250, 170,
  125, 100, 70, 50, 35, 25, 20, 15, 10 Hz), `pwmHoldFreq` (default 2000 Hz) and `pwmHoldDC` (raw 20, divider 2 = 10
  %). [def: outputs/customStepperMotor], [enum: eStepperMode], [enum: eStepperFreq], [def: struct eStepperMotor],
  [pdf: changelog p18]

## 7. Switches

`switches` scope; every switch exposes an `Active` channel (5 Hz) and `Diagnostics` (eSwitchDiagnostics: 0 In use, 1 Unused).
The help: position can come from analog inputs, digital inputs, CAN data or any custom channel. [help: switches#switches],
[enum: eSwitchDiagnostics]

- Source (`eSwitchSourceBase`): None 0, Input 1, Custom channel 2, CAN I/O 5. Switches that can take the OEM stream add
  "Vehicle specific CAN Stream" = 3; switches with a sensor option add 4 with a type-specific name: Accelerator position
  (kickdown), Brake pressure sensors average, Clutch position sensor, Gear position sensor, Oil level sensor, Oil pressure sensor,
  Start engine switch (stop engine), Evaporator temperature sensor, Sensor input. [enum: eSwitchSourceBase],
  [enum: eNoAnalogSensorSwitchSource], [enum: eBrakeSwitchSource], [enum: eWithSensorSwitchSource]
- Input switches: inputs 1 to 10 are digital (Activation: Active low 0, Active high 1; latching adds Toggle on rising 2 and
  Toggle on falling 3), higher indices are analog with threshold (raw 0 to 4095, divider 819 = 5.0 V; default 2048 = 2.5 V)
  and hysteresis (default 410 = 0.5 V). For CAN I/O inputs the definition splits at 60, although CAN I/O Switch 1 to 8
  are 55 to 62, so Switch 7 and 8 take the analog
  branch of the rules. Voltage-range type switches add Activation
  "Voltage range" = 2 with range min 3276 (4.0 V) and max 3685 (4.5 V) by default. Debounce: u8 raw 0 to 250, divider 0.5
  (default 5 = 10 ms). Custom channel: Active low = 1 when the channel is 0; Active high = 1 when it is above 0. [def:
  struct eSwitchNoSensorVoltageRange], [enum: eActiveHighLowLatching], [help: switches#brakeActive/activeHighLow]
- Vehicle group (switches, with pressure or position fallbacks): Accelerator kickdown (threshold 90 %, hysteresis 20 after
  divider 10 = 2 %), Air conditioning evaporator temperature cycling, Brake active (pressure average threshold 1000 kPa g,
  hysteresis 100), Clutch disengaged, Handbrake active, Neutral gear engaged, Oil level low (extra `vssMax` default 5
  km/h; debounce raw
  0 to 1500, divider 0.5, i.e. up to 3000 ms), Oil pressure low (500 kPa g, hysteresis 50), Power steering active,
  Reverse gear engaged, Switched VVT oil pressure
  low. Driver group, latching type (Activation adds Toggle modes, a Pressed channel and an Indicator output): Air conditioning,
  Anti-lag system, Launch control, Nitrous, Pit limiter, Sport 1 and Sport 2 mode activation, Traction control off, ESP off.
  Voltage-range type: cruise control Set, Resume, Cancel, Disable, Speed plus, Speed minus, Neutral request, Reverse request,
  Paddles up and down, Rolling launch control Activation, Target plus, Target minus. Start engine is a plain switch, Stop
  engine has the sensor option "Start engine switch". [def: switches]
- Custom switches (`customSwitch` 1 to 8): name (string10), source base, `activeHighLow` with toggle modes and a `pressed`
  channel. Custom rotary switches (`customRotarySwitch` 1 to 4): source None, Input, Custom voltage channel, CAN I/O; value min 0
  to 1, max 1 to 255, valid voltage 0 to 5 V. Custom latching switches (`customLatchingSwitch` 1 to 4): multi-state `State` (u8);
  Value up, Value down and Reset to default each have their own source, edge (Rising 1, Falling 0, or Voltage range 2), voltage
  and debounce (default 25 = 50 ms); `firstState` 0 or 1, `lastState` 1 to 255 (default 1), `defaultState`, `allowCircular`
  (default 1: past the last state wraps to the first). Range defaults: up 4.0 to 4.5 V, down 1.5 to 2.0 V, reset 0.5 to 1.0 V.
  The Reset source's custom channel field is gated on the Value down source in the definition. [def: struct
  eCustomLatchingSwitch], [def: struct eCustomRotarySwitch], [help: switches#customLatchingSwitch0/allowCircular]
- User names for custom switches and outputs: 261 changelog (support for user-defined names). [pdf: changelog p18]

## 8. Project Tree: tables, Numbers, Logical Functions, Timers, groups, limits and quotas

- Elements: Table, Number, Logical Function, CANbus Rx and Tx frames, CANbus Keyboard, Timer, Group, import .CANX / .DBC. All are
  evaluated at 500 Hz (every 2 ms) in the order of the tree; reorder to control evaluation order. [pdf: guide p41],
  [pdf: guide p56]
- User tables: Scalar, 2D (x axis), 3D (x and y), 4D (x, y, z). Size 2x1 to 32x1 (2D) or 2x2 to 32x32 (3D). The X axis wizard
  sets scalar or 2D. Axes accept any channel. [pdf: guide p23], [pdf: guide p24], [pdf: guide p56]
- Numbers: `Value` = sum of products of channels and constants. Operations (guide): Int constant (-2^31 to 2^31-1), Float constant
  (+-2147483.000), Channel or constant (+-16383), Choose (if condition channel is not 0 then value A else B), Divide (integer
  DIV of the running result of a product term), Modulo (MOD, same), Addition, Subtraction, Min, Max, Clamp (input, min, max). Each channel term can be multiplied by 1, 10, 100
  or 1000 or taken raw (for Integer, the fraction is dropped after the multiply). Calculation method: Floating (IEEE 754 per
  operation, result stored as an integer = value x 10^decimal places) or Integer (raw; 32-bit intermediate, about +-2x10^9;
  the point is moved by the decimal places). Result is clamped to the format (8, 16 or 32 bit, signed or not). Guide example:
  average of two wheel speeds in 0.01 km/h, result in 0.1 km/h. Break long expressions into several Numbers and keep the
  accuracy at each step. [pdf: guide p59], [pdf: guide p60], [pdf: guide p61], [pdf: guide p62], [pdf: guide p63], [pdf: guide p64],
  [enum: eNumberMethod]
- Logical Functions (result 1 or 0; always an 8-bit channel; false = 0, true = any non-zero). Operations: Is True, Is False;
  Equal, Not Equal, Less, Less or Equal, Greater, Greater or Equal (channel against constant); And, Or, Xor (two channels). All of
  these take Delay true and Delay false. Special: Flash (while the channel is true, cycles 1 for Time on and 0 for Time off),
  Pulse (N pulses on an edge: Count, Time on, Time off, Retrigger), Set-Reset Latch (Set and Reset channels; both true gives 0;
  Default State at power-up), Toggle (flips on the chosen edge; Set and Reset channels; Default State), Changed (1 for Time on
  when the channel moves by a Threshold, extended if it moves again), Hysteresis (Polarity Above: 1 over Upper, 0 under Lower;
  Below: 1 under Lower, 0 over Upper; previous value in between). Time on of 0 s on Pulse, Flash and Changed gives a 2 ms pulse. The operation list is
  in the guide only; the numeric operation codes are not in the definition XML. [pdf: guide p65], [pdf: guide p66], [pdf: guide p67],
  [pdf: guide p68], [def: struct eLogicalOperation]
- Timers (`eTimer`, added 115.0): channels `Value` (u32, divider 100, seconds, 0 to 400000 gauge), `Running`, `Elapsed`; start,
  stop and reset channel with edge each (Rising 1, Falling 0); mode Count up = 1 or Count down = 0; start behaviour Start from
  the beginning 0 or Resume if not yet elapsed 1; limit hours (0 to 200), minutes (0 to 60), seconds (0 to 60). The guide has no
  Timer chapter. [def: struct eTimer], [enum: eTimerMode], [enum: eTimerStartBehaviour], [pdf: changelog p26]
- Groups only organise the tree (name, expanded flag). Names of elements count against the shared memory. [pdf: guide p69]
- Limits (status bar): shared memory (tables, user tables, logical functions, Numbers, CAN channels, names); 8-bit channels,
  16-bit channels, 32-bit channels; 20 CAN rx IDs. Logical functions are 8-bit; Numbers and rx channels use the slot their type
  needs. The guide says 100 of 8-bit, the definition has `unified8Channels$` count 200, `unified16Channels$` 100,
  `unified32Channels$` 20, and the 111.0 changelog says 200 (increased from 100); trust 200. [pdf: guide p69],
  [def: custom/unified8Channels$], [pdf: changelog p28]
- Quotas in the definition: `variableQuota` 5K768, `uberBufferQuota` 23K768, `uberBufferUserLimit` 11K240 (earlier families:
  5K / 20K in 110, 4K512 / 22K768 in 216). Units and what each covers are not documented; reading K as 1024 and the rest as bytes
  is an assumption. The client shows usage in the status bar "Used resources" and Tools, Memory report. [def: quotas],
  [pdf: guide p11], [pdf: guide p15], [pdf: changelog p24]
- Logging of user elements: each has a base and custom rate (Hz); "?" in the Variables Inspector means logging is off for it. Log
  channels are in the Custom scope as `unified8Channels`, `unified16Channels`, `unified32Channels`; ids of user elements in logs are
  not documented. [def: custom], [pdf: guide p72], [pdf: guide p73]
- Merge: Import part/Merge project (Ctrl+M) and Export part (Ctrl+Shift+E) move Tables, Numbers, Functions, Timers, Frames,
  Keyboards and Groups between projects as .emupropart; a name clash adds a trailing 2. [pdf: guide p154], [pdf: guide p156]

## 9. Scripting

EMU PRO has no scripting language. The 261.5 definition XML, the help, the Software Guide, the hardware manual, the changelog, the
2026 catalogue and the comparison sheet contain no scripting, Lua, macro or code feature (searched). User logic is limited to the
elements in section 8, custom outputs, custom switches and the CAN elements. [def: custom], [pdf: manual p3], [pdf: changelog p1]

## 10. How user items are stored

All user elements are in `<scope id="custom">` (see [can.md](can.md) section 3). `program` holds Tables, Numbers and Logical
Functions as `item`s: `uvariable type` = Logical, Number or Table (eBlockType), `name`, `factor`, `offset`, `isSigned`,
`decimalPlaces`, `unitx`, then `uchannel id="^" base= custom=` (log Hz), `groupId`, and the body: `uarrayVariable operations`
(eLogicalOperation: `type`, `flags`, `channel1..3`, `const1` s32a2, `time1`, `time2` u16 divider 100 = seconds; or eNumberOperation:
`type`, `flags`, `channel1..3`, `const1`, `multiplier1..3` u8) or `utable` (`x`, `y`, `v` with `size`, `signed`, `channel`,
`data`). Number items also store `decimalPlaces`, `format` and `method`. Channel references are id paths such as
`engine/state` or `resources/analogInputs15/voltage`, or the name of another user element; a number written where a channel
goes (`1`, `819`) is a constant. [maps: BMW S65B40], [maps: Camaro Gen6 LT1 LT4], [def: struct eBlock]

- Operation `type` codes are not named in the definition. Observed: Logical 1, 3, 4, 5, 6, 8; Number 65 (used on every channel
  term, `flags` 1) and 67 (once after a term, `flags` 0, constant 819 or 1 in `channel1`). Their mapping to the guide's operation names is not documented
  and is not inferred here; to get the table, create one operation of each kind in the client and save the XML. [maps: BMW S65B40]
- A user table example: `t_BaroMAF`, x axis `resources/analogInputs15/voltage` raw 0 to 4095, values 0 to 1280, factor 0.1,
  1 decimal, Pressure|kPa: 0 to 128.0 kPa. [maps: Camaro Gen6 LT1 LT4]
- A Logical example: `f_IntercoolerPump` with operation type 3 on `engine/state`, constant 2, time1 = time2 = 10 (0.1 s each).
  [maps: Camaro Gen6 LT1 LT4]
- Built-in output functions and switches are ordinary `variable` items in `outputs` and `switches` scopes: output values are the
  numbers of section 1 (fuel pump on CAN = 71), two coolant fans are `arrayVariable id="coolantFan"` with two items, custom
  outputs are `variable id="customOutputA"` with nested `variable`, `table` and `channel`, and custom switches are
  `arrayVariable id="customSwitch"`, `customRotarySwitch`, `customLatchingSwitch`. Resource groups are `arrayVariable` items
  such as `auxes` under scope `resources`. [maps: Corvette C7 LT1 LT4], [maps: BMW S54B32]

## Flaws to look for

- An output used by two functions, or an ignition or A-side H-bridge output given to a PWM function. [enum: ePwmOutputIdx]
- Fuel pump or fan duty written as a raw value: `dcMax` 190 (S54 map) means 95 %, not 190 %; raw 200 is 100 %. [maps: BMW S54B32]
- Fuel pump priming time raw 10 = 1.0 s; `primingPressMax` raw 60 = 300 kPa g. [def: outputs/fuelPump/primingTime]
- Fan `engageDelay` raw 125 is 250 ms; `vssMax` below real road speed stops the fan; `inactiveWhenCranking` left on with a hot
  restart expectation. [def: struct eCoolantFan]
- Fan control source Radiator coolant temperature or Oil temperature without the matching sensor. [enum: eCoolantFanControlSource]
- A PWM fan with `controlSource` Custom (open loop): the definition shows no activation channel for that mode. [def: struct eCoolantFan]
- Custom output frequency mode on an H-bridge A output (On/Off only). [def: struct eCustomOutput]
- Start lock without brake and clutch switches configured while both requirements are on. [def: outputs/startLock/requireBrake]
- Custom latching switch with `lastState` lower than `defaultState`, or `allowCircular` on a gear-like selector. [def: struct
  eCustomLatchingSwitch]
- Switch voltage thresholds typed as volts: they are raw counts with divider 819. [def: struct eSwitchNoSensorVoltageRange]
- A Number in Integer method using decimals without the x10 multipliers (fraction lost), or a Floating result near the format
  range (clamped). [pdf: guide p61], [pdf: guide p62]
- Logical Function relying on a CAN channel that holds the previous value on timeout (`holdPrevious` 1): the function never sees
  the loss. [pdf: guide p47]
- A project using more 8-bit user channels than the guide states: 200 are allowed in 261.5. [def: custom/unified8Channels$]
- Elements referring to channels defined later in the tree: evaluation follows tree order, so the value is one cycle old.
  [pdf: guide p56]
