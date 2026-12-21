# EMU Black: V2 to V3 name mapping

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How to read this file
- 2. Renamed settings (evidence given)
- 3. Nearest V3 setting, not a rename
- 4. Same name, new storage, divider, unit or offset
- 5. Same name, option numbers that changed meaning
- 6. Tables with a new size, axis, offset or scale
- V2 and Classic differences
- Flaws to look for

## 1. How to read this file

Comparison of `black2/.../version2_175.xml` (V2) with `black3/.../version3_061.xml` (V3) by `<symbol name>`,
with the menu path from each `<configuration>` [def2; def; menu2; menu]. Procedure, effects and checklist:
[migration-v2-v3.md](migration-v2-v3.md). For one project, `emublack_project.py migrate FILE.emub` prints the
per-setting report against the project's own V2 definition; it matches by name only, so a section 2 rename
shows there as a removed plus a new setting. Display value = raw / divider; "offset -100" means the V3 file
stores the 0-based value (0 = no correction) [def; maps: AUDIA3_R32_BUB_FW_3_057_V1]. Paths are V3 paths
unless marked V2. A name in both lines is the same setting only if sections 3 to 6 show no change for it.

## 2. Renamed settings (evidence given)

A rename is stated only where the guide says so, or where menu path, display name, storage and option list
match. Everything else is in section 3.

| V2 name | V3 name | V3 menu path | Evidence | What changed |
| --- | --- | --- | --- | --- |
| `etcFreqency` | `dbwFreqency` | DBW/Parameters/Output freqency | same path, name, storage, unit, limits | nothing |
| `etcBMWITBOutput` | `dbwBMWITBOutput` | DBW/Parameters/BMW ITB output | same path, name, paramlist `auxOutputs` | nothing |
| `etcMovementTest` | `dbwMovementTest` | DBW/Overrides/Movement test | same path, name, storage | nothing |
| `etcOverrideDC` | `dbwOverrideDC` | DBW/Overrides/Override DC | same path, name, storage | nothing |
| `etcOverrideTarget` | `dbwOverrideTarget` | DBW/Overrides/Override target | same path, name, storage | nothing |
| `etcOverridedDC` | `dbwOverridedDC` | DBW/Overrides/DC value | same path and name | divider 4 to 2 |
| `etcOverridedTarget` | `dbwOverridedTarget` | DBW/Overrides/Target | same path and name; TPS resolution 0.25% to 0.1% [pdf: migration p7] | divider 4 to 10, max 400 to 1000 |
| `knockWindowDuration` | `knockWindowDurationEx` | Knock sensors/Sampling/Knock window duration | same path, name, storage, divider, unit, limits | default 100 to 120 |
| `VSSFilter` | `VSSInputFilter` | Sensors and inputs/Digital inputs/VSS/Input filter | same name, list `ignInputFilter`; digital inputs moved to sensors [pdf: migration p11] | path only |
| `alsMaxDuration` | `alsMaxDurationTime` | Sport/ALS/Parameters/Max duration | same path and name | divider 4 to 10, "sec" to "s", default 20 to 30 raw |
| `lgFuelCorrection` | `lgFuelCorrection0Based` | Fueling/Lambda guard/Fuel correction | same path and name; 0% = no correction [pdf: migration p8] | V2 100..150 (100 = none), V3 0..100 (0 = none) |
| `flexFuelTempCorr` (table) | `fuelTempCorr` | Fueling/Corrections/Fuel temp. corr. | same path, name, storage, 9x1 | offset -100 (0-based); axis `flexFuelTempBin` to `fuelTempBin` |

All rows [def2; def; menu2; menu] unless a guide page is given.

## 3. Nearest V3 setting, not a rename

Same display name or same role, but the path, storage or list differs, or the guide describes a new strategy.
Do not copy values; set the V3 setting from its own meaning.

| V2 name (V2 path) | Nearest V3 name (V3 path) | Difference |
| --- | --- | --- |
| `lcInput` (Sport/Launch ctrl./Parameters/Activation input) | `lcActivationInput` (same path and name) | list `analogInputsLaunchCtrl` to `switches`, renumbered: re-pick [pdf: migration p12, p13] |
| `ignitionTrim1`..`12` ("Ignition trim for event N") | `ignitionTrim1`..`8` (Ignition/Corrections/Cylinders trim, "Ignition angle trim cyl. N") | same name and scale; event order to cylinder number; V2 9..12 gone |
| `etcEnable` (DBW/Parameters/Enable, bool) | `dbwMode` (DBW/Parameters/DBW Mode) | bool to list `dbwMode` |
| `dbwSpeedLimit` (DBW/Parameters/Throttle speed limit) | `dbwThrottleSpeedLimit` (DBW/Parameters/Throttle plate speed limit) | list `dbwSpeedLimit` to `throttleSpeedLimit` |
| `momentarySwitchInput`, `momentarySwitchMinPressTime` (Sensors setup/Momentary switch) | `latchingSwitchInput`, `latchingSwitchMinPressTime` (Sensors and inputs/Switches/Latching switch) | list `analogInputsAll` to `switches`; time identical (ms, 100..1000, default 500) |
| `vssFreqDivider` (VSS/Freq. divider) | `drivenAxleDivider` (VSS and Gearbox/Driven axle/Freq. divider) | same list `vssDivider`; VSS rebuilt [pdf: migration p11] |
| `cltFreqOutput` (Outputs/CLT Freq. output) | `freqOutput` (Outputs/Frequency output) | same list `auxOutputs`; V2 table `cltFrequencyOutputTbl` gone |
| `psUpInput`, `psDownInput` (Sport/Paddle shift) | `paddleShiftUpInput`, `paddleShiftDownInput` (Sensors and inputs/VSS and Gearbox/Paddle shifters) | list `analogInputsAll` to `switchesPaddle` |
| `alsEnableInput` (Sport/ALS/Parameters/ALS enable input) | `alsActivationInput` (Sport/ALS/Parameters/Activation input) | list to `switches` |
| `nitrousActInput` (Nitrous/Parameters/Activation input) | `nitrousActivationFn` ("Nistrous system activation") | list to `switches`; nitrous now in two stages |
| `secTrigerType` (Ignition/Triggers/Secondary trigger/Trigger type) | `secTrigerPattern` (same block, "Pattern") | renumbered: V2 2 "Nissan trigger", V3 2 "N-1"; full table at the end of section 5 [enum: secTrigerPattern] |
| `cam2Type` (Triggers/CAM #2/Trigger type) | `cam2Pattern` (Triggers/CAM 2/Pattern) | V2 2 "VW R32 4 teeth", V3 2 "Mazda MX5 3 teeth" [enum2: cam2Types; enum: cam2Types2] |
| `enableSoftRevLimiter`, `revLimit`, `controlRange`, `softLimiterIgnRetard`, `softRevLimiterCutType` (Ignition/Soft Rev Limiter) | `revLimit1ControlRange`, `revLimit1IgnRetard`, `revLimit1CutType` and the limit tables (Ignition/Rev limiters) | target RPM from tables; cut list `cutType` to `revLimiterCutType` [pdf: migration p13] |
| `highCLTS*`, `lowCLTS*`, `highOilTemp*`, `lowOilTemp*` (Engine protection) | `revLimiterCLTTarget`, `revLimiterOILTarget` tables | RPM vs temperature tables [help: Ignition#Revlimiters] |
| `fprMinDelta`, `fprMaxDelta` (FPRD Failsafe, word, default 250, 350 kPa) | `fprMinError`, `fprMaxError` (Fuel pressure prot., ubyte, default 50 kPa each) | delta vs error; other storage |
| `stagedInjectionMinRPM` (Staged injection) | `secInjMinRPM` (Fueling/Secondary injectors) | default 2000 to 1000 |
| `crankingTbl`, `crankingTbl2` (ms) | `crankingCorrTbl`, `crankingCorrTbl2` (% VE scale, offset -100) | other quantity |
| `ksSparkCutDelay` (Knock/Action/Spark cut delay, default 0) | `kscutDelay` (Knock/Action/Fuel/spark cut delay, default 300) | scope and default |
| `gearCutBlipLevel` (9x1 vs gear sensor) | `downshiftBlipLevel` (Sport/Gear shifts, 8x3 gear x RPM) | other table shape |
| `tblSwitchVE` etc. (Other/Tables switch, bool) | `tblsVE` etc. (Tables switching, list `switchesTblFF`) | bool to switch selection |
| `boostKp`, `boostKi`, `boostKd` (Boost/PID parameters) | `boostKP`, `boostKI`, `boostKD` (Boost/Boost PID) | PID rebuilt [pdf: migration p10] |
| `vvtCam1PTerm`, `ITerm`, `DTerm` (dividers 2, 4, 4) | `vvtCam1KP`, `KI`, `KD` (divider 1024, with units) | PID rebuilt |
| `idleP`, `idleI`, `idleD` (Idle/PID control) | `idleAirFlowKP`/`KI`/`KD`, `idleIgnitionKP`/`KI`/`KD` | two controllers [pdf: migration p9, p10] |
| `po1*`..`po8*` parametric and virtual outputs | Functions Fn 1..12 | [pdf: migration p12] |
| `injector1Phase`..`8Phase`, `ignitionEvent1`..`12` | `ignCyl1`..`8`, `firingOrder1`..`8` and the injector assignment | [pdf: migration p8, p9] |
| `knockSensorIgnEvent1`..`12`, `knockSensorGain` | `ksInputCylinder1`..`8`, `knockSensorGainCyl1`..`8` | per cylinder [pdf: migration p10] |
| `inj1EGTProbe`..`8` | `cyl1EGTProbe`..`8` (Fueling/Corrections/EGT correction) | injector to cylinder |

All rows [def2; def; menu2; menu] unless another source is given.

## 4. Same name, new storage, divider, unit or offset

50 variables [def2; def]. Values are raw unless a unit is shown.

| Name | V3 menu path | Change (V2 to V3) |
| --- | --- | --- |
| `acEvapMinTemp` | Outputs/AC clutch/Min EVP temperature | unit °C to (none) |
| `afterstartIgnitionLockTime` | Engine start/Afterstart/Ignition lock/Lock duriation | divider 20 to 25; max 200 to 250 |
| `alsCutType`, `dsgEnable`, `dsgEnableSelectorEmulation`, `dsgUseCombinedLoad`, `machZType`, `mavericProductionYear`, `revMatchType` | various | bit width of the field only (for example ubyte:4 to ubyte:5); options in section 5 |
| `autoStartTime` | Other/Start/Stop switch/Autostart time | storage word to ubyte; divider 2 to 50; unit ms to s; max 5000 to 255 |
| `boostControlType` | Boost/Parameters/Control type | storage ubyte to ubyte:2; unit % to (none); max 100 to 1 |
| `boostMinRPM` | Boost/Margins/Minimum RPM | unit rpm to RPM; default 400 to 500; max 20000 to 15000 |
| `boostValveMaxDC` | Boost/Parameters/Max duty cycle | divider 1 to 2; default 85 to 180; min 10 to 20; max 100 to 200 |
| `boostValveMinDC` | Boost/Parameters/Min duty cycle | divider 1 to 2; default 15 to 20; max 90 to 190 |
| `failSafeCLTValue` | Sensors and inputs/IAT, CLT/Failsafe/CLT failsafe value | storage sbyte to sword; max 120 to 220 |
| `fuelCutAbovePressureDelay` | Fueling/Fuel cut/Fuel cut above pressure delay | divider 2 to 1; max 2000 to 5000 |
| `fuelTrim1`..`8` | Fueling/Cylinders trim/Trim/Cylinder 1 trim | storage ubyte to sbyte; default 100 to 0; min 0 to -50; max 200 to 50 |
| `gearDelay` | Sensors and inputs/VSS and Gearbox/Gearbox/Gear delay | divider 100 to 125; default 10 to 13; max 100 to 125 |
| `gearRatio1`..`6` | Sensors and inputs/VSS and Gearbox/Gearbox/Gear 1 speed to RPM ratio | divider 128 to 4096; default 128 to 4096 |
| `idleOffIfTPSOver` | Idle/Activation/Idle Off if PPS over | divider 1 to 10; default 4 to 30; max 100 to 200 |
| `idleOnIfTPSBelow` | Idle/Activation/Idle On if PPS below | divider 1 to 10; default 3 to 20; max 100 to 200 |
| `ignSyncCrankWithCam` | Ignition/Triggers/Primary trigger/Enable CAM sync tooth window | storage ubyte:3 to ubyte:1 |
| `knockRestoreRate` | Knock sensors/Action/Restore rate | unit revolutions to cycle/° |
| `lambdaTrimKI` | Fueling/Short term trim/PID/Integral gain | divider 256 to 32; default 2560 to 512; max 65535 to 32000 |
| `lambdaTrimKP` | Fueling/Short term trim/PID/Proportional gain | divider 256 to 32; default 1024 to 128; max 65535 to 32000 |
| `lcCutType` | Sport/Launch ctrl./Parameters/Cut type | unit (none) to %; max 11 to 100 |
| `lgFuelCutDelay` | Fueling/Lambda guard/Fuel cut delay | storage ubyte to word; default 200 to 400; min 50 to 100; max 255 to 1000 |
| `lgGearCutDelay`, `lgTransientDelay` | Fueling/Lambda guard | as `lgFuelCutDelay` |
| `lgMaxLambdaLean` | Fueling/Lambda guard/Lean limit | unit Lambda to λ |
| `pitLimitIgnition` | Sport/Pit limiter/Parameters/Ignition angle | unit ° to °BTDC; min 10 to -50; max 500 to 50 |
| `psEnable` | Sport/Paddle shift/Parameters/Enabled | divider (none) to 1; default 200 to 0; max 4000 to 10 |
| `pwm1Function` | Outputs/PWM outputs/PWM 1 function | storage ubyte:2 to ubyte; max 1 to 255 |
| `pwm2Function` | Outputs/PWM outputs/PWM 2 function | as `pwm1Function` |
| `ralMinVSS` | Sport/Rolling start/Parameters/Min VSS | storage word to ubyte; max 350 to 250 |
| `revMatchFuelCorrection` | Sport/Rev matching/Fuel correction | storage ubyte to sbyte; default 100 to 0; min 50 to -50; max 200 to 120 |
| `stopSwitchTimeout` | Other/Start/Stop switch/Stop switch timeout | storage word to ubyte; divider 1 to 50; unit ms to s; default 100 to 5; min 50 to 0; max 1000 to 200 |
| `tcMinRPM` | Traction control/General/Minimum RPM to activate | divider 2 to 1; default 2000 to 1000; min 600 to 300; max 20000 to 10000 |

Only default, min or max changed (31) [def2; def]: `alsMaxCLT` (default 105 to 110; min 70 to 50; max 250 to 300);
`alsMaxEGT` (default 900 to 855); `cam2ToothRangeMax`, `Min` (default 0 to 2, 1; max 300 to 120); `canBusSpeed`
(default 0 to 1); `cltSensorCal`, `iatSensorCal` (max 0 to 1); `coolantFanTimeToEngage` (max 1000 to 2000);
`dbwCANControlID` (min 1639 to 50; max 1639 to 2047); `dtoMinTime` (max 255 to 60); `emuClassicSerialCompatibility`
(min 1 to 0; max 100 to 1); `flatShiftTPSLimit` (default 0 to 90); `fuelLevelFilterUpdateRate` (default 2 to 64);
`gearRatioTolerance` (default 5 to 10); `knockIgnRetardRate` (max 100 to 40); `numCylinders` (max 12 to 8);
`revMatchMaxIgnRetard` (min 50 to 20; max 200 to 100); `rpmMultiplier` (max 5000 to 9000); `shortTermMaxLambda` (max
255 to 250); `shortTrimTransientDelay` (default 500 to 100); `tcDisableAdjPotPos` (min 1 to 0); `tpsMax` (default 240
to 250); `tpsMin` (default 10 to 5); `vvtCam1Deadband`, `vvtCam2Deadband` (default 0 to 1; max 20 to 5);
`vvtCam1MinCoolantTemp`, `vvtCam2MinCoolantTemp` (min -30 to -40); `wbo2AFRAt0V` (min 10 to 0); `wbo2AFRAt5V` (min 10
to "s0", a typo in the V3 definition); `wboAFRAt0V`, `wboAFRAt5V` (min 0 to 10)

## 5. Same name, option numbers that changed meaning

83 variables keep their name but a number in their list now carries another text; 9 lost options; 26 only
gained options; 22 only had texts tidied [enum2; enum]. Families:

| Family | Names | Change |
| --- | --- | --- |
| Input selectors | `acActivation`, `brakePedalInput`, `clutchPedalInput`, `cruiseControlSetInput`, `cruiseControlResumeInput`, `diffCtrlEnableInput`, `diffCtrlHandbrakeInput`, `dsgPsUpInput`, `dsgPsDownInput`, `flatShiftInput`, `oilPressureInput`, `pitLimitInput`, `ralInput`, `revMatchEnableInput`, `startInput`, `stopInput`, `tcActivationSwitch` | V2 `analogInputsAll`/`analogInputsLaunchCtrl` to V3 `switches`, `switchesPlusCANBUS`, `switchesPaddle`, `switchesWithoutFunctions` or `analogInputsWihtSwitches`; number map below |
| Pressure inputs | `coolantPressureInput`, `crankCasePressureInput` | V2 60..65 (built-in switches) dropped; V3 adds CAN 9..12 |
| Function conditions | `fuelCustomCorrTrigger`, `ignCustomCorrTrigger`, `pwmTrigger`, `pwm2Trigger`, `timer1Trigger`, `timer2Trigger`, `dtoTurnOffCondition`, `csbOutput1Control`..`4` | V2 virtual/parametric outputs 1..8 to "Fn 1".."Fn 8"; custom corr. 0 "Always active" to "Disable" (V3 99 = "Always active"); `csbOutput*` 1 "Always active" to "Fn 1" |
| CAN key IDs | `pmuKey1`..`12`, `scbSW1Id`..`8`, `spKey1Id`..`12` | 100..103 "Momentary SW#1..4" to "Latching switch 1..4" |
| Axis selectors | `fuelCustomCorrXAxisType`/`Y`, `ignCustomCorrXAxisType`/`Y`, `pwm2TableXAxisType`/`Y` | 14..21 "CAN Analog #1..8" to "Analog input CAN 1..8" (same input); many axes added |
| Rotary input | `diffCtrlCtrlInput` | V2 4, 5, 11, 13 analog pins to V3 rotary switches 4, 5, CAN 2, CAN 4 |
| EWG feedback | `ewgFeedbackInput` | V2 208..211 "CAN#1..4 inverted" to "Analog input CAN 9..12"; V3 setting has no menu entry |
| Trigger | `primTrigerType` | table below |
| Others | `boostControlType`, `gearDetectionType`, `vssSource`, `nonDrivenAxleSource`, `pwm1Function`, `pwm2Function`, `fuelTempInput`, `canBusDashType`, `pitLimitTorqueReductionMode`, `pidDebug`, `spKeypadType`, `spEnable` | see [migration-v2-v3.md](migration-v2-v3.md) section 6; `nonDrivenAxleSource` 1 "Sensor at FlexFuel input" to "Front wheels"; `pitLimitTorqueReductionMode` 2 "Fuel and Ignition" gone |
| Options lost | `boostOutput` (101 "Electronic wastegate control"), `diffControlType` (1 "STEPPER MOTOR (Haldex 1st gen)"), `idleValveType` (7 to 11), `ignSyncCrankWithCam` (now bool), `mapAnalogIn` (0 "None"; V3 14 "Internal MAP analog input"), `machZType` (12), `mavericProductionYear` (2, 3, 4), `extPortDeviceID` (5) | V2 value has no V3 text |

Input number map, V2 `analogInputsAll` text / V3 `switches` text at the same number [enum2: analogInputsAll;
enum: switches]:

- 0 None / None. 60..65 "Switch #1..#3 (B10, B23, B36)" and inverted / "CAN switch 11..16". V3 built-in
  switches are 1, 2, 3.
- 7, 6, 5, 4, 11 "Analog input #1..#5" / "User switch 4, 3, 2, 1, 8"; 13 "Analog input #6 (B37)" / none.
- 132..141 analog inverted, 200..215 "Analog input CAN#1..8" and inverted, 33..39 "CAN SW1..7",
  43..48 and 106..115, 152..167 "MSW1_A".."MSW4_B_C" / none.
- 20..22 "MUX switch 1..3" / "Fn 1..3"; 49 / none; 50, 51 "MUX switch 2, 3 inverted" / "CAN switch 1, 2".
- 23, 24 "CAM #2 input" and inverted / "Fn 4", "Fn 5".
- 40 "CAN SW8" / "MUX switch 1"; 41, 42 "CAN SW1, SW2 inverted" / "MUX switch 2, 3".
- 100..105 "CAN SW9..14" / "Latching switch 3 C".."Latching switch 4 D".
- 56..58 "Virtual output #1..3" / "CAN switch 7..9"; 66..69 "Param. output #1..4" / "CAN switch 17..20";
  70 "Param. output #5" / "CAN switch 1 inverted".
- V3 only: 255 "Always active", 1..3 built-in switches, 8..10 User switch 5..7, 25..31 Fn 6..12, 52..55 and 59
  CAN switch 3..6, 10, 71..89 CAN switch 2..20 inverted, 90..99 Latching switch 1 A..3 B, 120..127 BT switch 1..8,
  251 "Brake pedal", 252 "Clutch pedal", 253 "Rx switch". V2 `analogInputsLaunchCtrl` has 99 "Always active".

In `analogInputsWihtSwitches` (V3 `oilPressureInput`) Analog input 1..6 are 227, 226, 225, 224, 231, 233,
not 7, 6, 5, 4, 11, 13 [enum: analogInputsWihtSwitches].

Primary trigger type, numbers whose text changed (all others identical) [enum2: primTrigerType;
enum: primTrigerType]:

| Value | V2 | V3 |
| --- | --- | --- |
| 11 | Dodge, Nissan QR25DE 18-2-18-2 | (none) |
| 12 | Audi trigger 135 teeth | Audi trigger 5 cyl 135 teeth |
| 15 | Renault Clio Williams 44-2-2 | Renault Clio Williams 44-2-2, RENIX 4 cyl |
| 17 | Mitsubishi Colt 1.5CZ | Mitsubishi Colt 1.5CZ 36-2-1 |
| 20 | Renault Alpine 66-2-2-2 | Renault Alpine 66-2-2-2,RENIX 6 cyl |
| 24 | Wrangler 36-2-2 | 18-2-18-2 Wrangler / Hemi / Dodge / Nissan QR25DE |
| 25 | Viper V10 | (none) |
| 26 | Seadoo 36-2 | (none) |
| 27 | Mazda BP | Mazda NB |
| 28 | Nissan trigger (alternative) | (none) |
| 29 | Yamaha FX 24-1 | (none) |
| 31 | (none) | Audi trigger V8 136 teeth |
| 32 | (none) | CAM toothed wheel with 2 missing teeth |

Cam decoder by number: V2 `secTrigerType` (Trigger type) against V3 `secTrigerPattern` (Pattern); a number
carried over unchanged selects the decoder in the V3 column [enum2: secTrigerType; enum: secTrigerPattern].

| No. | V2 text | V3 text | No. | V2 text | V3 text |
| --- | --- | --- | --- | --- | --- |
| 0 | "Do not use cam sync" | "Do not use" | 13 | "Audi / Porsche  trigger" | "Subaru 7 teeth" |
| 1 | "1 tooth" | "1 tooth" | 14 | "3UZ-fe vvt-i" | "N+1 60%" |
| 2 | "Nissan trigger" | "N-1" | 15 | "2 symetrical teeth" | "VW 1.8T" |
| 3 | "N+1" | "N+1" | 16 | "2 Missing teeth" | "1UZ-FE VVTi" |
| 4 | "2JZ VVT 3 teeth" | "Longer than factor" | 17 | "Mitsubishi Colt 1.5CZ" | "1 tooth on crankshaft" |
| 5 | "VW R32  4 teeth" | "Shorter than factor" | 18 | "Subaru EJ20 vvt 3 cam sensors" | "Subaru 3 CAM sensors" |
| 6 | "Honda J35A8" | "Primary teeth window" | 19 | "Subaru EJ25 mixed 3 cam sensors" | "Wrangler 1-2-3-2-1-3" |
| 7 | "Missing tooth" | "Nissan trigger" | 20 | "Suzuki Swift M16A" | "Hemi gen 3" |
| 8 | "Subaru 7 teets" | "2JZ VVTi" | 21 | "BMW S65B40 cam sensors" | "Audi trigger home" |
| 9 | "EVO / MX-5 2 teeth" | "3UZ-FE VVTi" | 22 | "1UZ-fe vvt-i" | "Factors sequence" |
| 10 | "Dodge SRT, Nissan QR25DE" | "Mitsubishi Colt 1.5CZ" | 23 | "Wrangler" | none |
| 11 | "VW 1.8T" | "Suzuki Swift M16A" | 24 | "Subaru EZ30" | none |
| 12 | "N+1 60%" | "Lancer EVO / Mazda MX - 5 2 teeth" | 99 | "Scope" | none |

## 6. Tables with a new size, axis, offset or scale

All V2 tables of the same name whose shape or scale changed [def2; def]. "0-based" = gained `offset="-100"`.

| Name | V3 menu path | Change (V2 to V3) |
| --- | --- | --- |
| `TPSScaleTbl` | Engine start/Cranking/Fuel TPS correction | width 16 to 6; xBins tpsBins to tpsCrankingBins; 0-based |
| `acEvapCal`, `fuelLevelCal`, `fuelTemperatureCal` | Sensors and inputs | width 16 to 10; own X axis instead of `voltage5VBins` |
| `accCLTFactor` | Fueling/Acceleration/Acc. CLT correction | 0-based; storage ubyte to u12 |
| `alsDBWTarget2` | Sport/ALS/DBW target 2 | width 8 to 6; height 10 to 4; xBins alsMAPBin to alsRPMBins; yBins alsRPMBin to alsBoostBins; divider 1 to 2 |
| `alsFuelCorr` | Sport/ALS/Fuel correction 1 | width 8 to 6; height 10 to (none); xBins alsTPSBin to alsRPMBins; yBins alsRPMBin to (none) |
| `alsFuelCorr2` | Sport/ALS/Fuel correction 2 | as `alsFuelCorr` |
| `aseTbl` | Engine start/Afterstart/ASE table 1 | width 16 to 6; height 1 to 6; xBins cltBins to aseRuntimeBin; yBins (none) to aseCltBins |
| `aseTbl2` | Engine start/Afterstart/ASE table 2 | as `aseTbl` |
| `baroCorrection` | Fueling/Corrections/Barometric corr. | 0-based |
| `baroSensorCal` | Sensors and inputs/MAP, BARO/BARO calibration | width 4 to 2 |
| `boostTarget1` | Boost/Boost target 1 | width 10 to 8; height 10 to 8; xBins tpsBoostBins to ppsBoostBins; offset 50 to (none); storage ubyte to u12; divider -2 to 1; unit kPa to kPa g |
| `boostTarget2` | Boost/Boost target 2 | as `boostTarget1` |
| `cam1AdvTbl` | VVT/CAM 1/CAM1 angle 1 | width 12 to 10; height 12 to 10; xBins mapBins8 to vvtiMapBins10; yBins rpmBins8 to vvtiRpmBins10 |
| `cam1AdvTblB`, `cam2AdvTbl`, `cam2AdvTblB` | VVT/CAM 1, CAM 2 | as `cam1AdvTbl` (CAM 2 Y axis `vvtiRpmBins10_2`) |
| `cltTbl` | Sensors and inputs/IAT, CLT/CLT calibration | width 20 to 14; xBins voltage5VTempBins to voltage5VCLTBin |
| `crankCasePressureCal` | Sensors and inputs/Pressure/Crankcase pressure cal. | divider 8 to 1; unit bar to kPa |
| `customFuelCorrection` | Fueling/Corrections/Custom corr. 1 | 0-based |
| `dcBoostRef1` | Boost/Duty cycle feedback | width 10 to 8; height 10 to 8; xBins tpsBoostBins to targetMapBoostBins |
| `dsgCombinedLoad` | DSG Gearbox/Combined load | height 4 to 5; yBins dsgCombinedLoadMAPBin4 to dsgCombinedLoadMAPBin5 |
| `dwellMAPCorr` | Ignition/Coils/Dwell MAP corr. | 0-based |
| `dwellRPMCorr` | Ignition/Coils/Dwell RPM corr. | 0-based |
| `egtFuelCorrection` | Fueling/Corrections/EGT corr | 0-based |
| `engineStartDelay` | Engine start/Cranking/Start delay | width 16 to 8; xBins cltBins to cltBinsCranking |
| `engineTorqueNm` | DSG Gearbox/Engine torque | width 12 to 16; height 10 to 12; storage sbyte to ubyte; divider -10 to -5 |
| `fprDeltaCorrection` | Fueling/Corrections/DFPR corr. | width 8 to 12 |
| `fuelIATCorr` | Fueling/Corrections/IAT user correction | 0-based |
| `iatTbl` | Sensors and inputs/IAT, CLT/IAT calibration | as `cltTbl` (axis `voltage5VIATBin`) |
| `idleDSGTorqueCorr` | Idle/Airflow/DSG airflow correction | 0-based |
| `ignTable2` | Ignition/Ign. tables/Ign. table 2 | yBins rpmBins to rpmBins2 |
| `injOpeningTimeTbl` | Fueling/Injectors/Injectors cal. | height 1 to 4; yBins (none) to effectiveFuelPressureBins |
| `knockNoiseTable` | Knock sensors/Engine noise | width 20 to 8; height 4 to 6; xBins rpmBins to rpmBinsKnock |
| `lambdaTable` | Fueling/Fuel tables/Lambda trgt. 1 | unit (none) to λ |
| `lambdaTable2` | Fueling/Fuel tables/Lambda trgt. 2 | unit (none) to λ |
| `mapSensorCal` | Sensors and inputs/MAP, BARO/MAP calibration | width 4 to 2 |
| `oilTempCal` | Sensors and inputs/Temperature/Engine oil temp. cal. | width 16 to 10; xBins voltage5VBins to oilTempCalBins; offset (none) to -40 |
| `primePulseTable` | Engine start/Cranking/Prime pulse | width 16 to 8; xBins cltBins to cltBinsCranking |
| `pwmTable` | Outputs/PWM/PWM 1 table | width 16 to 8; height 20 to 8; xBins mapBins to pwmXAxis; yBins rpmBins to pwmYAxis |
| `shortTrimKIScale` | Fueling/Short term trim/PID kI scale | storage ubyte to sword |
| `shortTrimKPScale` | Fueling/Short term trim/PID kP scale | storage ubyte to sword |
| `timerBoostCorrection` | Timers/Boost correction | 0-based |
| `timerFuelCorrection` | Timers/Fuel correction | 0-based |
| `veTable2` | Fueling/Fuel tables/VE table 2 | yBins rpmBins to rpmBins2 |
| `warmupTbl` | Engine start/Warmup/Warmup 1 | width 16 to 10; xBins cltBins to cltBinsWarmup; 0-based |
| `warmupTbl2` | Engine start/Warmup/Warmup 2 | width 16 to 10; xBins cltBins to cltBinsWarmup; 0-based |
| 18 traction control tables (tcAdjPosPercent, tcDiffSlipGearMulitplier, tcGearPercent, tcPercSlipGearMulitplier, tcTorqReductionTbl, tcUserSlipDiff, tcUserSlipPerc, tcUserTorqRedScle, tckDDiff, tckDPerc, tckIDiff, tckIPerc, tckPDiff, tckPDiffGearScale, tckPDiffTpsScale, tckPPerc, tckPPercGearScale, tckPPercTpsScale) | Traction control/... | 11 gain offset -100 (0-based; not kP/kI/kD or `tcTorqReductionTbl`); gear tables 7 to 8 gears; `tcTorqReductionTbl` 16x16 to 8x8; kP/kI/kD dividers and units changed (`tckIDiff` 100 to 10, `tckDDiff` 25 to 100) |

Axes changed (no menu entry): `airflowBins4`, `baro5VBins`, `diffCtrlTPSBin`, `dsgCombinedLoadBin`, `eTqMapBins8`,
`eTqRpmBins8`, `fprDelta`, `gearBins`, `gearSensorBins`, `map5VBins`, `mapKnockBin`, `rpmBoostBins`, `tcdRPM`,
`timer1Bins`, `timer2Bins`, `timer3Bins`, `tpsBins`. Most follow the table changes above (for example `tpsBins`
ubyte/2 to word/10, `gearBins` 7 to 8 gears, `timer1Bins`..`3` divider 4 to 10, `tcdRPM` "drpm" to "revs/s").

Moved to [migration-names-2.md](migration-names-2.md): V2 names with no V3 counterpart, by V2 menu area; V3 names with no V2 counterpart, by V3 menu area.

## V2 and Classic differences

This file maps V2 to V3 only. Classic names against V2: [classic-differences.md](classic-differences.md). The V3
client imports `.emub` only [pdf: guide3 p8].

## Flaws to look for

- A section 4 setting whose raw value equals the V2 default (`fuelTrim1` 100, `lambdaTrimKP` 1024,
  `tcMinRPM` 2000 with divider 1): raw copy.
- A section 5 selector whose V3 text names a feature the car does not have: V2 number kept.
- `primTrigerType` 11, 25, 26, 28, 29: no V3 option; 24 or 27 kept from a V2 Wrangler or Mazda BP project.
- `tcActivationSwitch` 99: V2 "Always active" (the V2 default), V3 "Latching switch 3 B".
- A V2 project with `secTrigerType`, `cam2Type`, `ignitionEvent*` or `injector*Phase` set and V3 firing order
  or cam pattern at defaults: trigger and outputs not redone.
