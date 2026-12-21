# EMU Black: firmware and definition versions
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Version numbers and how they relate
- Files each client ships
- Upgrade, downgrade and compatibility
- V3 change log (3.059 to 3.061)
- What the V3 definition files show
- Web base maps newer than this client (3.066, 3.069), encrypted
- Project and log version handling
- Flaws to look for

V2 and Classic history (change logs 2.014 to 2.169, 1.000 to 1.227, plus definition steps) is in
[firmware-versions-v2-classic.md](firmware-versions-v2-classic.md). Project file structure:
[project-file.md](project-file.md). V2 to V3 conversion: [migration-v2-v3.md](migration-v2-v3.md).

## Version numbers and how they relate

| Item | V3 | V2 | Classic |
| --- | --- | --- | --- |
| Client in this folder | 3.061 | 2.175 | 1.227 |
| Project attribute (`<project version="...">`) | `3.057` form [maps: AUDIA3_R32_BUB_FW_3_057_V1] | `2.035` ... `2.100` form [maps: Honda_Civic_K20A2] | `1.062`, `1.183` form [maps: GM LS2] |
| Definition file | `version3_NNN.xml` | `version2_NNN.xml` | `version0_NNN.xml`, `version1_NNN.xml` |
| Firmware file | `emuBlack_3_NNN.bin` | `emuBlack_2_NNN.bin` | `emu_1_NNN.bin` |

- Client and firmware are shipped together; the latest client must be used with the latest firmware. A client talks
  to older firmware, but an older client does not work with newer firmware [help: GeneralHelp#software_and_firmware;
  pdf: guide3 p5]. The Classic manual says the same for Classic [pdf: manual-classic p12].
- The number NNN is one counter per line: client build, firmware build and definition file carry the same NNN
  where all three exist (3.061 client, `emuBlack_3_061.bin`, `version3_061.xml`) [client: XML/Project/version3_061.xml].
- The definition file is the layout and scale of the project and the log of one firmware. A project's `version`
  attribute names the file (see [project-file.md](project-file.md)); a version with no file in the client folder cannot
  be decoded with that client (see "Web base maps" below).
- Device firmware version is shown in the status bar as `FV:` [pdf: guide3 p19]. The V3 log has a
  channel `fwVersion` ("Firmware version", ubyte, divider 1, group Other) [logdef: fwVersion]; it exists in log
  definitions from 3_049 on (absent in 3_047 and 3_048, present in 3_049 [client: XML/Log/version3_049.xml]) and in
  neither the V2 nor the Classic log definition [logdef2: frameStamp; logdef1: frameStamp]. What number it stores
  (it is one byte) is not documented; a log from a known firmware would settle it.
- The Classic manual describes an older scheme (first digit main version, two digits sub version, a third digit for
  client-only changes: "1.013 = first firmware update, fourth client modification") [pdf: manual-classic p12]. Real
  Classic numbers are three digits after the dot (1.100 to 1.227) and bin names carry the whole number, so the scheme
  does not describe them.
- The hardware manual for EMU Black (v1.4, July 2026) is written for firmware "2.169 or later" [pdf: manual-black p1], i.e.
  for V2 software. The V3 guide is for "3.059 or later" [pdf: guide3 p5].
- 3.059 is the first official V3 release; the change log has no entry before it [pdf: changelog3 p1]. That earlier 3.0NN
  builds were test builds is [assumed] from this. Test and development builds are published on a separate "test
  versions" page [pdf: guide3 p5].
- The sources disagree on a Classic V3 firmware: the migration guide (November 2025) calls it planned [pdf: migration
  p3]; Classic 1.227 (14.03.2026) lists "Detection of Classic V3 firmware for downgrade" [pdf: changelog1 p1]. Whether
  it was released is not documented. No Classic V3 client, definition or project is in the sources; `.emu` always means
  Classic 1.x here.

## Files each client ships

### V3 client 3.061 (`black3/app`)
- `Firmware/`: `emuBlack_3_019.bin`, `emuBlack_3_051.bin` to `emuBlack_3_061.bin` (every number 051..061). Names only.
  No bin for 3_000..3_018, 3_020..3_050.
- `XML/Project/version3_000.xml` to `version3_061.xml`: 62 files, no gaps [client: XML/Project/version3_061.xml].
  `XML/Project/V2/version2_174.xml`: the V2 definition used for the V2 import; byte-identical to
  `version2_174.xml` of the V2 client (same md5). Not 2_175, the V2 client's last.
- `XML/Log/version3_000.xml` to `version3_061.xml` (62) and `version2_156.xml` (a V2 log layout; its use is not documented).
- `Base maps/`: `AUDIA3_R32_BUB_FW_3_047_V1.emub3` (encrypted zip, see below) and `AUDIA3_R32_BUB_FW_3_057_V1.emub3`
  (plain XML, `version="3.057"`) with a `.txt` note each [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- Definition files 3_059, 3_060 and 3_061 are identical (same md5, project and log). So 3.060 and 3.061 changed no
  setting, scale or log channel; their fixes are inside the firmware (next section).

### V2 client 2.175 (`black2/app`)
- `Firmware/`: `emuBlack_2_169.bin` to `emuBlack_2_175.bin` (every number 169..175).
- `XML/Project/version2_000.xml` to `version2_175.xml`: 176 files, no gaps. `XML/Log/` the same 176 numbers.
- Change log in the PDF stops at 2.169 [pdf: changelog2 p1]; 2.170 to 2.175 have no text, only the definition steps
  listed in [firmware-versions-v2-classic.md](firmware-versions-v2-classic.md).

### Classic client 1.227 (`classic/app`)
- `Firmware/`: `emu_1_100.bin`, `emu_1_200.bin`, `emu_1_211.bin`, `emu_1_218.bin`, `emu_1_227.bin`.
- `XML/Project/`: `version0_256.xml`, `version0_972.xml` to `version0_999.xml` (28 files), `version1_000.xml` to
  `version1_227.xml`; 218 files in all. Gaps inside the 1.x run: 1_013, 1_073 to 1_099, 1_191 to 1_199, 1_201, 1_214.
  `XML/Log/` has the same 218 numbers.
- Project versions in shipped Classic presets and base maps: `0.000`, `1.0`, `1.062` to `1.183` [maps: GM LS2,
  Nissan S13 CA18DET, Honda S2000 F20C]. `0.000` and `1.0` do not match any firmware (V2 presets in `black2/app` also carry
  `1.0`); how they are handled is in [project-file.md](project-file.md).

Base maps on the web: V2 maps carry 2.035, 2.056, 2.075, 2.081, 2.100 [maps: Honda_Civic_K20A2]; plug-in ECU
start maps carry 2.075 to 2.153 [maps: bub_pnp_2153_pattern_fuel_cut]; Classic maps 1.062 to 1.183.

## Upgrade, downgrade and compatibility

- V3: File > Upgrade firmware... then open the matching firmware file. Before flashing, save the project, disconnect injectors
  and coils, and do not start with an unstable PC power supply; do not interrupt the flash. If it fails, restart the
  device and repeat [help: GeneralHelp#software_and_firmware; pdf: guide3 p6, p8]. Whether the stored calibration
  survives the flash is not documented for V3. The Classic manual says all parameters and tables are imported
  automatically after the upgrade, and warns to save the project first [pdf: manual-classic p13].
- Client upgrade V2 to V3: start the V3 client and connect to a V2 device; it detects V2 firmware and offers to
  upgrade the ECU. Back: start the V2 client, connect to a V3 device, accept the downgrade offer. The migration guide
  says V2 client 2.163 or later is required [pdf: migration p3]. The V2 change log puts it in 2.162B ("Detection of V3
  firmware and possibility to downgrade") [pdf: changelog2 p2]: the guide and the log differ by one build; treat 2.162B as the
  first client that offers it, 2.163 as the documented minimum.
- Projects do not carry across: V3 is not backward compatible with V2 calibration files; File > Import EMU BLACK V2
  project (`*.emub`) converts what it can and "all major fuel and ignition maps" [pdf: migration p3, p4; guide3 p8].
  Details: [migration-v2-v3.md](migration-v2-v3.md).
- Password-protected V3 device on connect: Quit, Enter password, Load package (encrypted calibration package; accepted
  only when package and ECU passwords match; "not yet available" in the guide), Restore to default [pdf: guide3 p42].
- Classic 1.227 adds detection of "Classic V3 firmware" and of a device sitting in the bootloader [pdf: changelog1 p1].
- Opening a project newer than the client (for example 3.066 in this 3.061 client) is not documented. Scripts cannot
  decode it: there is no `version3_066.xml`.
- Older project (for example 3.057) in a newer client, or loaded into newer firmware: not documented. The sources say
  only that a client talks to older firmware and an older client does not talk to newer firmware [pdf: guide3 p5;
  help: GeneralHelp#software_and_firmware], and the 3.061 client folder holds one definition per V3 version from
  3_000 [client: XML/Project/version3_000.xml]. Whether the client converts the values on open or on writing to the
  ECU, and what happens to settings removed in between (for example the 3_057 launch control PID), is not stated;
  test: open the file, save it, and compare old and new with `emublack_project.py diff`.

## V3 change log (3.059 to 3.061)

Whole change log, 1 page [pdf: changelog3 p1]:

| Version | Date | Area | Change |
| --- | --- | --- | --- |
| 3.061 | 31-12-2025 | CAN BUS | receiving extended-ID messages fixed |
| 3.061 | | Trigger system | 2JZ VVTi CAM decoder tooth range restored |
| 3.061 | | Other | 2JZ VVTi added to the trigger wizard; BMW E46 M54B30 wizard coil assignment fixed |
| 3.060 | 02-12-2025 | Overrun | spark cut issue fixed, case: overrun blocked by blip |
| 3.060 | | Trigger system | 2JZ VVTi CAM decoder tooth range modified |
| 3.060 | | Windows client | password window appearance improved |
| 3.059 | 12-11-2025 | | first official release |

- 3.060 changed the 2JZ VVTi cam tooth range and 3.061 restored it: a 2JZ VVTi project tuned on 3.060 can behave
  differently on 3.059 and 3.061 (what "restored" returns to is not documented).
- Neither fix shows in definition or log files (identical 3_059/3_060/3_061), so a diff of two projects cannot tell
  the firmware version; only the `FV:` status field, the `fwVersion` log channel or the project's version attribute can.
- Guide 3.059-or-later was published 17 November 2025 [pdf: guide3 p5], five days after 3.059 (12-11-2025).

## What the V3 definition files show

Method: a comparison of `<variables>`, `<tables>` and `<paramlist>` of consecutive `version3_NNN.xml` files: symbols
added or removed, changed attributes (storage, type, divider, unit, default, min, max, width, height, desc) and
paramlist options added or removed [client: XML/Project/version3_047.xml, XML/Project/version3_061.xml]. Display names
are from `<configuration>` of 3_061 (menu paths below). This sees the settings layout, not firmware code; a bug fix
that keeps the layout is invisible. A removed name means the project value for it is dropped (or ignored) in the new
layout; a changed divider or storage means the same stored number reads differently.

### Overview by version (symbol counts, all `version3_*.xml`)

| File | Variables | Tables | Paramlists | tablesSize / variableSize |
| --- | --- | --- | --- | --- |
| 3_000 | 1275 | 302 | 130 | 9616 / 1584 |
| 3_019 (bin shipped) | 1080 | 316 | 141 | 9616 / 1408 |
| 3_047 (base map version) | 1332 | 411 | 180 | 9744 / 1440 |
| 3_051 (first of the shipped bins 051..061) | 1339 | 415 | 180 | 9744 / 1440 |
| 3_057 (base map version) | 1336 | 428 | 189 | 9904 / 1456 |
| 3_061 | 1343 | 428 | 190 | 9904 / 1456 |

The two size fields are the byte sizes of the variable block and the table block of the device memory map
[client: XML/Project/version3_061.xml]. They changed at 3_017 (variables 1584 to 1408), 3_045 (tables 9616 to 9744,
variables to 1440), 3_053 (tables 9776), 3_055 (tables 9904) and 3_056 (variables 1456). A project's block sizes must
match its definition; the encrypted maps expose these sizes (see the web base maps section).

### 3_047 to 3_057 (cumulative, detail)

Base map 3_047 is the oldest version with a shipped map; 3_057 is the newest plain map. Steps in between:
3_048 ignition lock after start, 3_049 rev-match and delay changes, 3_050 BT inputs, 3_052 boost DC correction,
3_053 idle ignition PID, 3_054 DSG emulation and EWG, 3_055 dyno and EWG type, 3_056 fuel pump and ALS tables,
3_057 launch control PID removal.

Variables added (33): `afterstartEnableIgnLock`, `afterstartIgnitionLockAngle`, `afterstartIgnitionLockTime`,
`afterstartIgnRestoreRate` (Engine start/Afterstart/Ignition lock, 3_048) [menu: Engine start/Afterstart/Ignition lock;
def: afterstartEnableIgnLock]; `gearCutUseTPS` (Sport/Gear shifts/Parameters "Use TPS for torque red. tbl.", 3_048)
[def: gearCutUseTPS]; `knockNoiseUseTPS` (Knock sensors/Sensor parameters "Use TPS for noise table", 3_048)
[def: knockNoiseUseTPS]; `canLotusEliseSportMode` (3_051); `boostDCCCXAxis`, `dbwDisableOutputFn` (DBW/Parameters),
`keypadBrightnessSwitch`, `overrunDisableSwitch` (Overrun/Parameters "Disable switch"), `spBacklight2` (3_052)
[def: overrunDisableSwitch, dbwDisableOutputFn]; `idleIgnitionControlType` (Idle/Ignition/Ignition PID "Control type"),
`shortTermDelay` (Fueling/Short term trim/Parameters "Activation delay"), `shortTermDisableSwitch` ("Disable switch")
(3_053) [def: idleIgnitionControlType, shortTermDelay, shortTermDisableSwitch]; `diffControlYAxis`
(Sport/Diff control/Parameters "Y axis for DC table"), `dsgEmulationABSESP`, `dsgEmulationAirbag`, `dsgEmulationEPS`,
`dsgEmulationGateway` (DSG Gearbox/Emulation), `ewgCANControlID`, `ewgOutput` (Boost/Parameters "EWG output") (3_054)
[def: diffControlYAxis, ewgOutput]; `dynoDriveTrainEff`, `dynoShowMixture`, `dynoShowPressure`, `dynoVSSAt3000`,
`dynoVSSType` (Other/Dyno "Vehicle speed"), `ewgType` (Boost/EWG "EWG type": Without return spring 0, With return
spring 1) (3_055) [def: dynoVSSType, ewgType; enum: ewgType]; `alsMinRPM` (Sport/ALS/Parameters "Min RPM"),
`alsTblSwitch` ("Tables switch"), `fuelPumpControlType` (Outputs/Fuel pump/Parameters "Control type": On / Off 0,
BMW E9x EKP CAN 1), `primTrigLevelSync` (Ignition/Triggers/Primary trigger "Sync with CAM level": Disable 0, Sync with CAM
low level 1, Sync with CAM high level 2) (3_056) [def: alsMinRPM, alsTblSwitch, fuelPumpControlType, primTrigLevelSync;
enum: fuelPumpControlType, primTrigLevelSync]; `pmuAnalogImport` (CAN, Serial/CAN setup "PMU analogs import": Disable 0,
Analog 1-8 (0x66a) 2, Analog 9-16 (0x66b) 1) (3_057) [def: pmuAnalogImport; enum: pmuAnalogImport].

Variables removed (29): the launch-control PID and exit variables `lcControlType`, `lcCutKP`, `lcCutKI`, `lcCutKD`,
`lcCutIntegralLimitMax`, `lcCutIntegralLimitMin`, `lcCutIntegralLimitMaxRate`, `lcCutOutputMax`, `lcIgnKP`, `lcIgnKI`,
`lcIgnKD`, `lcIgnIntegralLimitMax`, `lcIgnIntegralLimitMin`, `lcIgnIntegralLimitMaxRate`, `lcIgnOutputMax`,
`lcIgnOutputMin`, `lcExitCutPercent`, `lcExitCutRestoreRate`, `lcExitIgnAngle`, the rolling-start set `ralKP`, `ralKI`,
`ralIntegralLimit`, `ralMaxCut`, `ralRestoreCutRate`, and the old dyno names `dynoEnableAeroCorr`, `dynoFilerPower`,
`dynoRPMRatio`, `dynoShowAFR`, `dynoShowMAP`. The five dyno names went in 3_055; the 19 `lc*` and 5 `ral*` names
were still in 3_056 and went in 3_057 [client: XML/Project/version3_056.xml]. None is in 3_061. Also removed: table `lcCylinderCutTable`; paramlists `ignCutType`,
`lcControlType`; PID debug options "LC Cut", "LC Ign", "Rolling start" from `pidDebug` [enum: pidDebug]. A 3_047
project with launch-control PID values has nowhere to store them in 3_057 or later.

Scale, range and default changes (3_061 values; old value in text):
- `lgFuelCutDelay`, `lgGearCutDelay`, `lgTransientDelay` (Fueling/Lambda guard: Fuel cut delay, Gear shift delay,
  Transient delay): 3_049 changed storage ubyte to word, default 200 to 400, min 50 to 100, max 255 to 1000; unit ms
  [def: lgTransientDelay, lgFuelCutDelay, lgGearCutDelay; menu: Fueling/Lambda guard]. Raw width changed with it.
- `diffCtrlTPSBin` (table axis, diff control TPS bins): 3_054 storage ubyte to word, divider 2 to 10, max 200 to 1000,
  default `0 28 50 3C 78 C8` form replaced by `0 c8 190 258 320`. The same raw hex number is 5 times smaller in a
  3_054+ definition than in a 3_053-or-older one if a project is read with the wrong file [def: diffCtrlTPSBin].
- `revLimit1OverrideThrottle`, `revLimit2OverrideThrottle`: 3_049 storage `ubyte:1` to `ubyte`; 3_054 divider 2 to 1,
  unit ° removed, rev limit 2 max 100 to 1; `revLimit1MinThrottlePos`, `revLimit2MinThrottlePos` max 100 to 200
  [def: revLimit1OverrideThrottle, revLimit2OverrideThrottle, revLimit1MinThrottlePos].
- `revMatchType` storage `ubyte:1` to `ubyte:2` (3_049); option "Calculated RPM target forced" (2) added [enum:
  revMatchType]. `revMatchMaxIgnRetard` min 50 to 20, max 200 to 100 (3_056) [def: revMatchMaxIgnRetard].
- `lcCutType` (Sport/Launch ctrl./Parameters "Cut type": Spark 0, Fuel 1) default 15 to 0 (3_057); the field is 1 bit
  wide, so 15 was an out-of-range default [def: lcCutType; enum: cutType].
- `gearShiftMinTPSToCut` default 30 to 0 (3_048), then 5 (3_052); `idleMinMapToActivate` default 25 to 0 (3_049)
  [def: gearShiftMinTPSToCut, idleMinMapToActivate]. `alsArmingPPS` min 30 to 5 (3_054) [def: alsArmingPPS].
- `secInjMinInjTime` default 480 to 32, max 255 to 128 (3_052) [def: secInjMinInjTime].
- `failSafeCLTValue` storage sbyte to sword, max 120 to 220 (3_055) [def: failSafeCLTValue].
- Switch-like flags with max 0 raised to 1 (3_052): `cltSensorCal`, `iatSensorCal`, `idleClutchEnablesClosedLoop`,
  `idleNeutralEnablesClosedLoop`, `lambdaTrimKD`, `lcUseClutchSwitchToDeactivate`, `mqbEnableRPMSignal`,
  `fuelPumpTestOutput`, `flatShiftOverrideThrottle` (min 1 to 0), `emuClassicSerialCompatibility` (min 1 to 0, max 100
  to 1) [def: emuClassicSerialCompatibility]. A checker using min/max of an older file sees those as constants.
- Table limits: `nitrousS1Ignition`, `nitrousS2Ignition` max 0 to 40 (3_049); `revLimiterCLTTarget`,
  `revLimiterCustomTarget`, `revLimiterEthTarget`, `revLimiterIATTarget`, `revLimiterOILTarget` max 15000 to 16000
  (3_054); `pitLimiterDBWLimit` unit km/h to %, min 20 to 1, max 200 to 100 (3_055) [def: pitLimiterDBWLimit];
  `tpsBinsL8` default bins changed to `0 A 19 28 37 46 55 64` (3_048); `idleIgnitionTargetTbl` height 1 to 4 (3_048).
- Types: `cam2Edge`, `secTrigerEdge` list `signalEdge` to `signalEdgeWithBoth` (Falling 0, Rising 1, Both 2) (3_057)
  [enum: signalEdgeWithBoth].

Tables added (18): `alsCut2`, `alsDBWTarget2`, `alsFuelCorr2`, `alsIgnAngle2` (second ALS set, 3_056),
`boostDCCCBins`, `boostDCCorrection`, `boostDCGearCorrection` (Boost/Duty cycle corrections "Custom correction", 3_052)
[def: boostDCCorrection], `airflowBins5`, `ewgFeedForwardDC`, `ewgTargetBins5` (3_055), `fuelPumpAirflowBins`, `fuelPumpDC` (Outputs/Fuel
pump "EKP pump DC", 3_056) [def: fuelPumpDC], `idleDBWBlendPointTbl`, `idleDBWBlendXAxix` (Idle/Airflow "DBW blend
point", 3_050) [def: idleDBWBlendPointTbl], `idleErrBins`, `idleIgnAngleCorrection` (3_053), `idleIgnitionTargetCLTBins`
(3_048), `idleInactiveAirFlow` (3_051).

Paramlist option changes:
- `primTrigerType` (primary trigger list): in 3_047 thirteen entries end in a vendor tag `$BENCH TESTED`, one in
  `$NOT IMPLEMENTED` (Rover 13-1-2-1-14-1-3-1 (Elise)). 3_048 removes the `$BENCH TESTED` tags; 3_057 removes
  `$NOT IMPLEMENTED`. Option numbers are unchanged, so projects stay valid [client: XML/Project/version3_047.xml;
  enum: primTrigerType]. Do not match trigger names across versions with the tag included.
- BT inputs (3_050): "BT switch 1" to "BT switch 8" (120..127) and "Rotary switch BT 1" to "Rotary switch BT 4" (20..23)
  added to the input lists (`switches`, `switchesTbl`, `switchesPaddle`, `rotarySwitches`, `boostBlendTargetSource`,
  `dbwBlendCharactSrc`, `tcUserScaleSource` and others); "Rx switch" (253 in `switches`, 27 in `switchesInputs`) follows in 3_052
  [enum: switches, switchesInputs]. `boostBlendTargetSource`: "Ethanol content"
  moved from 20 to 30 because 20..23 became the BT rotaries; a raw 20 in a 3_047 project means Ethanol content there,
  Rotary switch BT 1 in 3_050+ [enum: boostBlendTargetSource].
- `boschABSType`: "ABS MK60 E1/E5" (3), first named "ABS MK60" in 3_049 [enum: boschABSType]. `extensionPortDevice`:
  EDL-1 text "firmware 1.14 or higer" became "firmware 1.19 or higer" (3_049) [enum: extensionPortDevice].

### 3_057 to 3_061 (detail; changes in 3_058 and 3_059, none after)

3_058: variables added (7): `coolantFanForceOnInput` (Outputs/Coolant fan "Forceed on input"), `dsgEmulationDisableABS2`
(DSG Gearbox/Emulation "Disable ABS 0x5A0"), `evoXICSprayIdnicator` (CAN, Serial/CAN setup "EVO X spray indicator"),
`vvtCam1OverrideTarget` (VVT/CAM 1/Parameters
"Override target"), `vvtCam1DCOverridedTarget`, `vvtCam2OverrideTarget`, `vvtCam2DCOverridedTarget` [def:
coolantFanForceOnInput, dsgEmulationDisableABS2, evoXICSprayIdnicator, vvtCam1OverrideTarget, vvtCam2OverrideTarget].
Changed in 3_058: `accAsyncMaxRPM` (Fueling/Acceleration/Parameters "Async. max RPM") min 2000 to 500 [def:
accAsyncMaxRPM]; `flatShiftInput` (Sport/Flat shift "Activation input") list `switches` to `switchesWithoutFunctions`, a
new list without function inputs [def: flatShiftInput; enum: switchesWithoutFunctions]; `pwm2AxisType` options
"Timer 1" 116, "Timer 2" 117, "Pre throttle boost" 118, "Secondary inj. split" 119 added [enum: pwm2AxisType].
3_059: `mainRelayControlOutput` (Outputs/Main relay "Main relay output") list `auxOutputs` to `auxOutputsCanDash` [def:
mainRelayControlOutput]; table `dsgTorqueLosses` (DSG Gearbox "Engine torque losses") default 30 to 0 [def:
dsgTorqueLosses]. Tables and paramlist removals: none. Sizes unchanged (9904 / 1456).
Log definition: 3_058 adds `mainRelayStatus` ("Main relay state"); 3_059 adds `triggerErrorCnt` ("Trigger error
count", %), drops `unused111` and replaces `knockIgnCorrAll` ("Knock ign corection", divider 8, degrees) by `unused22`
in the same group [logdef: mainRelayStatus, triggerErrorCnt, unused22]. 3_059, 3_060 and 3_061 are identical in both files.

### Earlier steps (3_000 to 3_047, summary)

Counts are variables / tables added-removed between consecutive files. Names are the 3_0NN-added symbols.

| Step | Var +/- | Tab +/- | What |
| --- | --- | --- | --- |
| 3_001 | 19/33 | 8/0 | rev limiter block rebuilt (`revLimit1*`, `revLimit2*`, CLT/IAT/oil/custom limit tables); old CLT/oil-temp protection and per-injector cut variables dropped |
| 3_002 | 90/229 | 10/12 | big restructure: per-cylinder EGT probes, `firingOrder1..`, ethanol/fuel-temp tables, flex blend tables; analog/switch paramlists re-split |
| 3_003 | 10/9 | 2/0 | per-cylinder knock gains `knockSensorGainCyl1..8` replace one `knockSensorGain` |
| 3_004 | 13/10 | 14/1 | overrun strategy (`overrun*`) replaces fuel-cut-above-RPM variables; custom sensor cal bins |
| 3_005, 3_006 | 18/45 | 15/22 | overrun table sets; ALS block replaced (`als*` removed, `alsActivationInput`... added at 3_022); custom temperature sensors 1..4 |
| 3_008 | 0/39 | 0/6 | gear cut `gearCut*` block removed (gear shift strategy rebuilt in 3_024) |
| 3_009, 3_010 | 6/5 | 2/0 | `secTrigerType` to `secTrigerPattern`, `cam2Type` to `cam2Pattern`, cam tooth range `cam1ToothMin/Max` |
| 3_012, 3_014 | 15/13 | 0/0 | flat shift variables renamed (`flatShift*`); switch variables renamed to latching switches |
| 3_017 | 4/2 | 7/0 | variable block 1584 to 1408 bytes; idle ignition tables, overrun spark cut tables |
| 3_018 | 17/5 | 0/2 | DSG selector emulation, more keypad keys |
| 3_019 | 3/3 | 2/2 | cranking fuel `crankingTbl`, `crankingTbl2` (ms) replaced by `crankingCorrTbl`, `crankingCorrTbl2` (%, offset -100); `lgFuelCorrection` renamed `lgFuelCorrection0Based` (Lambda guard "Fuel correction"; stored value change not shown); switch lists extended; bin shipped |
| 3_021 | 5/0 | 3/0 | VVT min/max DC, DSG torque losses |
| 3_022 | 27/6 | 10/0 | new ALS, new pit limiter tables |
| 3_023 | 14/9 | 10/0 | rolling antilag `ral*` rebuilt, ethanol fuel scale; CAM angle tables `cam1AdvTbl`..`cam2AdvTblB` 12 x 12 to 10 x 10 |
| 3_024 | 30/19 | 11/5 | gear box shift strategy `gearBox*`, `downshiftPostshift*`; nitrous activation names removed |
| 3_027 | 6/7 | 4/1 | async acceleration enrichment; the `omp*` variables removed |
| 3_030 | 20/9 | 0/3 | EWG PID `ewg*`, `boostControlType`, cycling idle modes; `boostEnabled` removed |
| 3_031 | 9/0 | 4/1 | idle closed loop clutch/neutral enable, custom idle correction |
| 3_032 | 37/1 | 9/1 | paddle shift `ps*`, frequency output `freqOutput` (replaces `cltFreqOutput`) |
| 3_037 | 8/8 | 2/0 | secondary injection by banks (`secInjBank1/2`, replaces `secInjCyl1..6`); DBW current/DC limits |
| 3_040 | 1/0 | 6/0 | DSG combined load tables |
| 3_041 | 26/0 | 2/0 | `co2*` control block (menu Boost/CO2) and wastegate dome pressure calibration tables |
| 3_044 | 15/0 | 10/0 | `ewp*` (menu Outputs/Electric water pump), buzzer, gear-sensor lever |
| 3_045 | 64/2 | 17/0 | nitrous rebuilt (`nitrousS1DC`...), `dbwMode` added and `dbwEnable`, `dbwBMWITB` removed, drag race trigger, `fuelTrim1..4Table`; tables 9616 to 9744 |
| 3_046 | 6/2 | 0/0 | nitrous delays, `nitrousShortTermTrimCorrModer` |
| 3_047 | 2/0 | 0/1 | DSG idle creep target |

Other steps (3_007, 3_011, 3_013, 3_015, 3_016, 3_020, 3_025 to 3_026, 3_028 to 3_029, 3_033 to 3_036, 3_038 to 3_039,
3_042 to 3_043) are small additions or list changes: counts and names are reproducible by the same comparison.
Notable inside them: 3_026 `boostDCBelowMargin`, `idleAboveVSSTargetIncrease`; 3_033 `accEnrichCorXAxisT`/`YAxisT`;
3_034 `alsUsePPSAsXAxis`, `idleMinMapToActivate`; 3_035 `boostSwitchMode`, `idleEnterMode`; 3_038 `gearsLayout`;
3_042 `dsgUpshiftTqRedStrategy`, `vtecMinOilTemp`; 3_043 `rpmMultiplier2`, `nitrousPressureInput`.
Rename risk: a symbol removed in one step and a similar name added in the same step (`secTrigerType`/`secTrigerPattern`,
`ompEnable` family, `flatShiftCutFuel` family) is a conversion, not a loss; the client converts on load, a script
reading an old project against a newer definition does not.

## Web base maps newer than this client (3.066, 3.069), encrypted

- The web site's V3 maps `Ford_Focus_ST225_MK2_FL_FW_3_066_V1.emub3` and `Lexus_is200_1GFE_3_069_V1.emub3` are zip
  files of four entries, `projectemublackv3.crypted`, `variables.crypted`, `tables.crypted`, `data.crypted` (800 bytes
  in all three); the client's `AUDIA3_R32_BUB_FW_3_047_V1.emub3` has the same four entries [maps: Ford_Focus_ST225_MK2_FL_FW_3_066_V1,
  Lexus_is200_1GFE_3_069_V1, AUDIA3_R32_BUB_FW_3_047_V1]. The contents are encrypted and are not read or decrypted
  here. Names, sizes and dates of the zip entries are visible without opening them.
- Entry sizes: 3_047 map: `variables.crypted` 1440, `tables.crypted` 9744, the same as `variableSize` 1440 and
  `tablesSize` 9744 of `version3_047.xml`. 3_066 and 3_069 maps: `variables.crypted` 1456 (equals 3_061
  `variableSize`) and `tables.crypted` 10016 against `tablesSize` 9904 in 3_061. So between 3.061 and 3.066 the table
  block grew by 112 bytes while the variable block did not; the 3_061 definition cannot describe those projects
  (assumed from the sizes; the guide does not say).
- Encrypted projects match the guide's password concept: a device can be password-protected, and an "encrypted package
  with settings" can be loaded only if the package password equals the ECU password; loading packages is "not yet
  available" [pdf: guide3 p42]. Whether `.crypted` zips are those packages or what password they need is not
  documented. The 3_047 map (client folder) is also encrypted; its `.txt` note names a BUB Audi A3 quattro setup.
- Consequence: the only readable V3 base map is `AUDIA3_R32_BUB_FW_3_057_V1.emub3`. Facts for 3_066 and 3_069
  firmware (changes, new settings) are not available from these sources.

## Project and log version handling

- Project: `<project version="3.057">` selects `version3_057.xml`; the V2 line uses `2.NNN` and Classic `1.NNN`
  (see the table at the top). When the file is missing, the nearest match is not safe: a changed divider (for example
  `diffCtrlTPSBin` 3_053 to 3_054) misreads data silently. Prefer the exact file or stop.
- Log: V3 log layout files carry the same numbers [client: XML/Log/version3_061.xml]. From 3_047 to 3_057 the log
  gained `alsTablesSet`, `btSwitch1..8`, `rotarySwitchBT1..4`, `rxSwitch`, `fuelPumpDC`, `fwVersion`, `ecuResetCause`,
  `edlBTState`, `edlIsConnected`, `edlSDCardState`, `edlReadBlockErrors`, `edlWriteBlockErrors`, `ignAngle`,
  `ignAfterstartLock`, `inj7Trim`, `inj8Trim`, `lambdaGuardStatus`, `m32Reset`, `difCtrlPumpError`,
  `commInputBufferOverflow`; and lost `idleAngleCorr`, `idleDC`, `knockIntegrator`, `lgActive` [logdef: fwVersion,
  btSwitch1, ecuResetCause, edlSDCardState]. Frame layout follows the definition of the log's firmware: a 3_047 log
  decoded with 3_061 channel order is wrong. Log definition files: 3_046 equals 3_047; every step 3_048 to 3_058
  differs from the one before; 3_059, 3_060 and 3_061 are equal.
- V2 and Classic logs: V2 layout 2_175 and Classic 1_227 are the newest; the V3 client also holds `version2_156.xml`,
  use not documented [client: XML/Log/version2_156.xml].
- Samples: only two V2 logs exist (`Drag.emublog`, `Dyno.emublog`); the header holds no firmware version, and under the
  fitted layout every V2 Log definition from 2.108 to 2.175 fits them [sample: Dyno.emublog] ([logging.md](logging.md)
  section 11). No V3 or Classic log sample exists.

## Flaws to look for

- Project `version` newer than the newest definition (V3 above 3.061, V2 above 2.175, Classic above 1.227): the tool
  cannot decode it; likely a map from the web (3.066, 3.069), probably encrypted.
- Project `version` of `1.0` or `0.000`: a preset or old base map, not a firmware version.
- A 3.047 or older V3 project read with 3_057+ definitions: `diffCtrlTPSBin` divider 2 to 10 (3_054) and
  `boostBlendTargetSource` "Ethanol content" 20 to 30 (3_050) change what a stored number means; look for
  `diffCtrlTPSBin` shaped like `0 28 50 3C` or `boostBlendTargetSource` 20. `lg*Delay` (3_049) keeps divider and unit
  (ms) but its min rose from 50 to 100, so an old 50..99 is now out of range.
- A 3.057+ project with launch-control PID names (`lcCutKP`, `lcIgnKP`, `ralKP`) or `lcCylinderCutTable`: they do not
  exist in the definition; the project was edited by hand or converted wrongly.
- `lcCutType` raw value above 1: from the 3_047 default 15 on a 1-bit field. Values should be Spark 0 or Fuel 1.
- Trigger names compared with a `$BENCH TESTED` or `$NOT IMPLEMENTED` suffix: the tags differ between 3_047, 3_048 and 3_057 (see Paramlist option changes).
- `revMatchType` raw 2 and `primTrigLevelSync` raw 2 exceed the `max` printed in 3_061 (max 1) although the paramlist has
  the option; for `paramList` types trust the list, not min/max [def: revMatchType, primTrigLevelSync; enum:
  revMatchType, primTrigLevelSync].
- 2JZ VVTi cam tooth range: firmware 3.060 used a different range than 3.059 and 3.061 [pdf: changelog3 p1]; a
  start or sync fault on 3.060 only is a version issue, not a tune issue. The project file cannot show which firmware ran.
- Overrun spark cut that fails while a blip is active: fixed in 3.060 [pdf: changelog3 p1]; a log on 3.059 can show
  it.
- Extended-ID CAN receive messages missing on a 3.059 or 3.060 log: fixed in 3.061 [pdf: changelog3 p1].
- A log without the `fwVersion` channel (or a V2 or Classic log) cannot prove the firmware version; a log decoded with a
  mismatching definition shows implausible values in channels whose layout changed (see the list above).
- V2 firmware 2.162 to 2.175 and Classic details are in [firmware-versions-v2-classic.md](firmware-versions-v2-classic.md).
