# EMU Black: moving a project from V2 (2.x, .emub) to V3 (3.x, .emub3)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Prerequisites
- 2. Procedure
- 3. What the importer converts and what it does not
- 4. Going back to V2
- 5. The two definitions in numbers
- 6. Same name, other meaning (the dangerous cases)
- 7. Tables with a new size, axis or scale
- 8. Strategies redesigned, removed or added
- 9. New V3 settings that act right after import
- 10. Log channel changes
- 11. Review checklist for a migrated project
- V2 and Classic differences
- Flaws to look for

Exact name-by-name tables are in [migration-names.md](migration-names.md). `emublack_project.py migrate FILE.emub`
prints a per-setting report for one V2 project (name match, value, option text in V2 and V3, scale change); it
does not write a V3 file. Firmware history: [firmware-versions.md](firmware-versions.md). Project file layout:
[project-file.md](project-file.md).

## 1. Prerequisites

- Hardware: V3 firmware installs on any EMU Black, whatever the hardware revision [pdf: migration p3]. For EMU
  Classic the migration guide calls a V3 firmware planned [pdf: migration p3], while the Classic change log for
  1.227 lists "Detection of Classic V3 firmware for downgrade" [pdf: changelog1 p1]. No Classic V3 firmware or
  client is among the sources.
- Client: the V3 client (here 3.061) detects a device running V2 firmware on connection and offers the upgrade
  [pdf: migration p3]. It carries firmware files `emuBlack_3_019.bin` and `emuBlack_3_051.bin` to
  `emuBlack_3_061.bin` and no 2.x firmware [client: Firmware]. The V2 client 2.175 carries 2.169 to 2.175
  [client2: Firmware].
- Client and firmware are released together; a newer client talks to older firmware, an older client does not
  work with newer firmware [pdf: guide3 p5].
- Keep the original `.emub`. The V3 client opens and saves `.emub3` (plus "Save project as XML.."); it reads a
  V2 project only through File, "Import EMU BLACK V2 project.." [pdf: guide3 p8; help: GeneralHelp#menu_bar].
- The V3 client ships one V2 definition, `XML/Project/V2/version2_174.xml` [client: XML/Project/V2/version2_174.xml].
  It is byte-identical to `version2_174.xml` in the V2 client. That the importer reads it is inferred from the
  folder name, not documented. It differs from 2_175 in three places only: `mavericProductionYear` is 2 bits
  wide with no "2021 Max" option (2_175: 3 bits, "2021 Max" = 4), and `canBUSDash` option 53 reads
  "Subaru STI " (2_175: "Subaru GH") [def2: mavericProductionYear; enum2: canBUSDash]. V3 lists only "2021"
  and "2022" for `mavericProductionYear` [enum: mavericProductionYear].
- The V3 client also ships the V2 log definition `XML/Log/version2_156.xml`, identical to the V2 client's file
  [client: XML/Log/version2_156.xml]. What it is used for is not documented.
- EDL-1 logger: V3 lists "ECUMASTER logger EDL-1 (firmware 1.19 or higer)" as option 4 of Serial "Device"; the V2
  option 5 "ECUMASTER logger V2 EDL-1 (EDL-1 firmware 1.08 or higher)" is gone (setting `extPortDeviceID`)
  [enum: extensionPortDevice; enum2: extensionPortDevice]. Two-way EDL-1 communication needs both Rx and Tx wired [pdf: migration p5].
- Wideband: Tools, "Calibrate WBO Circuit" is recommended for units with PCB revision older than "O"; the value
  lives in the Logbook, independent of project and firmware [pdf: guide3 p45].

## 2. Procedure

The guide gives this order; steps without a marker are the obvious glue between documented steps.

1. In the V2 client, save the project as `.emub` and a log of a known-good run.
2. Disconnect injectors and ignition coils, use a stable PC supply, and do not interrupt the flash. If it fails,
   restart the device and repeat [pdf: guide3 p6].
3. Start the V3 client and connect; accept the offered upgrade to V3 [pdf: migration p3]. Manual route: File,
   "Upgrade firmware..." and pick the firmware file [pdf: guide3 p6, p8].
4. File, "Import EMU BLACK V2 project..", open the `.emub` [pdf: migration p4; pdf: guide3 p8].
5. Read every importer message and check all data afterwards; the importer is limited by the architecture
   change [pdf: migration p4].
6. Run the checklist in section 11. Redo by hand what section 3 lists as not converted.
7. DBW engines: run the throttle calibration with the "check" sensors unassigned (analog inputs "None"); a Check
   sensor error stops the DBW tuner [pdf: migration p7].
8. Wideband on an old PCB: Tools, Calibrate WBO with the LSU connector unplugged and Sensor type set to LSU 4.2 or
   4.9 [pdf: migration p12; pdf: guide3 p45].
9. Write to the ECU and make permanent (F2) [pdf: guide3 p8].
10. After first start, check ignition timing with a timing light [pdf: migration p4].

## 3. What the importer converts and what it does not

Documented:

- It transfers "as many settings as possible"; all main fuel and ignition maps are migrated automatically
  [pdf: migration p3].
- It has limited capabilities, and its messages must be reviewed [pdf: migration p4].

Not documented: which other settings it converts, whether it rescales values whose divider or zero point
changed (section 6, for example `dwellRPMCorr` 100 in V2 against 0 in V3), whether it re-samples tables whose
size or axis changed (section 7), and what it writes into V3-only settings (assumed: the definition default).
Test: import a V2 project in the V3 client, save the `.emub3`, and compare it value by value with the
`migrate` report (`emublack_project.py show` on both files).

Must be set by hand, from the guide:

| Area | Why | Source |
| --- | --- | --- |
| Firing order and coil/injector to cylinder | V3 has an Ignition/Firing order table and per-cylinder output assignment; in V2 wiring followed firing order | [pdf: migration p8, p9; pdf: guide3 p87] |
| Switches | V2 tied an input directly to a strategy; V3 needs a configured switch first, then the strategy links to it | [pdf: migration p12, p13] |
| Parametric and virtual outputs | Replaced by 12 Functions | [pdf: migration p12] |
| Boost targets | V3 boost works on BOOST (relative), V2 on MAP (absolute); the guide calls this a very common mistake | [pdf: migration p10] |
| Corrections | For most correction tables V2 used 100% for no correction, V3 uses 0% (as EMU PRO); the guide flags this as a very common mistake | [pdf: migration p8] |
| Idle, DBW, acceleration enrichment, overrun, knock, rev limiters, launch, ALS, VSS | Strategy rewritten or re-parameterised | [pdf: migration p7, p9 to p14] |
| Trigger | Check timing with a timing light | [pdf: migration p4] |

Not convertible by name, from the definitions:

- V2 cranking fuel (`crankingTbl`, ms of injector time) versus V3 `crankingCorrTbl` (% VE scale, 0-based)
  [def2: crankingTbl; def: crankingCorrTbl]. The V3 help agrees with the % reading (0% = calculated dose unchanged, 100% = double)
  [help: Enginestart#Cranking/Crankingfuel1]; the guide's engine state list says the cranking dose comes directly
  from the Cranking fuel table [pdf: guide3 p17]: the sources contradict each other.
- V2 soft rev limiter (`enableSoftRevLimiter`, `revLimit`) versus the V3 limiter tables (section 9).
- V2 decel fuel cut (Fueling/Fuel cut: `fuelCutUnderPressure`, `fuelCutTPSLimit`, `fuelCutAboveRPM`,
  `fuelResumeBelow`, no enable switch) versus the V3 Overrun strategy (section 9) [menu2: Fueling/Fuel cut;
  help2: Fuelling_Fuelcut.html; menu: Overrun/Parameters].
- V2 ignition trims vs CLT, IAT, analog input and dTPS (`ignCLTTrim`, `ignIATTrim`, `ignitionAINCorrection`,
  `accDTPSIgnCorr`): no same-name V3 table; V3 Ignition/Corrections has three custom corrections with selectable
  axes [def2: ignCLTTrim; menu: Ignition/Corrections].
- V2 cam decoder "Trigger type" (`secTrigerType`) versus V3 "Pattern" (`secTrigerPattern`): other name, other
  numbering (V2 2 "Nissan trigger", V3 2 "N-1") [menu2: Ignition/Triggers/Secondary trigger; enum:
  secTrigerPattern]; a number carried over selects another decoder (V2 5 "VW R32  4 teeth" is V3 5 "Shorter than
  factor"; V2 7 "Missing tooth" is V3 7 "Nissan trigger"); full table: [migration-names.md](migration-names.md)
  section 5. V2 "Enable sync. without camsync" (`secTrigerEnableSyncWithoutCamsync`) has no V3 setting;
  the V3 definition still holds its list, minus option 2 "Sync at first fuel cut", but no symbol uses it
  [def2: secTrigerEnableSyncWithoutCamsync; enum: enableSyncWithoutCamsyncTypes].
- V2 DBW gear limits (`dbwGearMaxOpen`, `dbwGearOpenScl`) and lambda guard scales (`lgWGDCScale`,
  `lgDBWPosScale`): no V3 name [def2: dbwGearMaxOpen, lgWGDCScale].
- V2 password protection (`passwdEnabled`, `password`), replaced by Tools, Device password [menu2: Other/Password
  protection; pdf: migration p6].

## 4. Going back to V2

- Start the V2 client, connect to the V3 device, accept the downgrade offer [pdf: migration p3]. The guide asks
  for V2 client 2.163 or later [pdf: migration p3]; the V2 change log lists "Detection of V3 firmware and
  possibility to downgrade to V2 firmware" under 2.162B [pdf: changelog2 p2].
- There is no V3 to V2 export in the File menu [pdf: guide3 p8]. Going back means loading the kept `.emub`. V3
  changes made after migration are lost.
- A password-protected V3 device whose password is lost can only be restored to factory settings, which deletes
  all data [pdf: migration p6; pdf: guide3 p42].

## 5. The two definitions in numbers

`version2_175.xml` against `version3_061.xml`, counted by `<symbol name>` [def2; def]:

| | V2 2_175 | V3 3_061 | Same name | Same name, an attribute or option changed |
| --- | --- | --- | --- | --- |
| Variables | 1236 | 1343 | 607 | 212 |
| Tables and axes | 301 | 428 | 181 | 92 |
| Paramlists | 123 | 190 | | |

V2-only: 629 variables, 120 tables. V3-only: 736 variables, 247 tables. Of the 212 changed variables: 50 have
a new storage, divider, unit or offset; 83 keep option numbers whose text now means something else; 9 lost
options; 26 only gained options; 22 only had option texts tidied ("#1" to "1", "Igntion" to "Ignition"); 31
changed only default, min or max (groups overlap). Of the 92 changed tables: 50 changed size or axis, 27 changed
an `offset`, 24 changed storage, divider or unit.

Unchanged in name, storage, size, divider, unit, limits and axes: `veTable`, `ignTable`, `lambdaTable`
(unit text only: "" to "λ"), `rpmBins`, `mapBins`, `rpmLimit`, `injectorsSize`, `engineDisplacement`,
`fuelingType` and its options, `numTeeth`, `triggerAngle` [def; def2]. `veTable2` and `ignTable2` now have
their own RPM axis `rpmBins2` (V2: shared `rpmBins`) [def: veTable2, ignTable2].

Menu tree: V2 has 20 top items, V3 21 [menu2; menu]. Gone: "Enrichments" (contents to "Engine start" and
"Fueling/Acceleration"), "Flex Fuel" (to "Fueling/Flex fuel"), "Automatic gearbox" (to "DSG Gearbox"). New:
"Overrun", "Functions" (Fn 1 to Fn 12), "Tables switching", "DSG Gearbox". "Sensors setup" is now "Sensors and
inputs" and holds the digital inputs (Primary trigger, CAM 1, CAM 2, VSS) [menu: Sensors and inputs/Digital
inputs; pdf: migration p11].

## 6. Same name, other meaning (the dangerous cases)

A V2 value copied by name into a V3 setting of the same name can be valid yet wrong. Display value = raw /
divider [def]. Full lists: [migration-names.md](migration-names.md) sections 4 and 5.

| Setting (V3 menu) | V2 | V3 | Effect of a raw copy |
| --- | --- | --- | --- |
| `fuelTrim1`..`8` (Fueling/Cylinders trim) | ubyte, default 100, 0..200 | sbyte, default 0, -50..50 | 100 is out of range [def2; def: fuelTrim1] |
| `ignitionTrim1`..`8` | "Ignition trim for event N" | "Ignition angle trim cyl. N" | event order becomes cylinder number [menu2: Ignition/Corrections/Ignition event trims; menu: Ignition/Corrections] |
| `primTrigerType` | 24 "Wrangler 36-2-2", 27 "Mazda BP", 11, 25, 26, 28, 29 in use | 24 "18-2-18-2 Wrangler / Hemi / Dodge / Nissan QR25DE", 27 "Mazda NB"; 11, 25, 26, 28, 29 not in the list | other trigger decoder, or a number with no option [enum2: primTrigerType; enum: primTrigerType] |
| `revMatchFuelCorrection` | ubyte, default 100 | sbyte, default 0, -50..120 | +100% fuel [def2; def: revMatchFuelCorrection] |
| `boostControlType` | 0 "Open loop", 1 "Closed loop" | 0 "Disable", 1 "PWM solenoid", 2 EWG, 3 CO2 | V2 open loop becomes disabled [enum2: boostControlType; enum: boostControlType] |
| `idleValveType` | 7 "Ignition cut", 8 "3 Wire PWM no spring", 9 "Fuel cut" | not in the list | idle by cut moved to Idle/Spark / Fuel cut [enum2; enum: idleValveType] |
| `idleOnIfTPSBelow`, `idleOffIfTPSOver` | divider 1, % TPS | divider 10, % PPS | 3% becomes 0.3% [def2; def: idleOnIfTPSBelow] |
| `tcMinRPM` | divider 2 | divider 1 | value doubles [def2; def: tcMinRPM] |
| `tcActivationSwitch` | default 99 = "Always active" | 99 = "Latching switch 3 B"; default 0 "None"; "Always active" is 255 | always-on TC becomes tied to a latching switch [def2; enum2: analogInputsLaunchCtrl; enum: switches; maps: Toyota_Supra_Mk4_2JZ-GTE] |
| `lambdaTrimKP`, `lambdaTrimKI` | divider 256 | divider 32 | gain x8 [def2; def: lambdaTrimKP] |
| `gearRatio1`..`6` | divider 128 | divider 4096, 16 x speed / RPM | ratio /32; section 11 item 16 [def2; def: gearRatio1] |
| `boostValveMinDC`, `boostValveMaxDC` | divider 1 | divider 2 | DC halves [def2; def: boostValveMaxDC] |
| `fuelCutAbovePressureDelay` | divider 2, max 2000 raw | divider 1, max 5000 raw | delay doubles [def2; def: fuelCutAbovePressureDelay] |
| `afterstartIgnitionLockTime`, `gearDelay` | divider 20, 100 | divider 25, 125 | time shrinks 20% [def2; def: gearDelay] |
| `stopSwitchTimeout`, `autoStartTime` | ms, divider 1 and 2 | s, divider 50 | [def2; def: stopSwitchTimeout] |
| `pitLimitIgnition` | "°", 10..500 raw | "°BTDC", -50..50 raw | [def2; def: pitLimitIgnition] |
| `ignSyncCrankWithCam` | 4 options, 3 bits | bool | V2 2 "Sync always" and 3 have no V3 value [enum2: ignCkpCamSync; def: ignSyncCrankWithCam] |
| `gearDetectionType` | 0 Calculated, 1 Gearbox sensor | 0 Gearbox sensor, 1 Calculated from driven axle | swapped [enum2; enum: gearDetectionType] |
| `vssSource` | 0 "Sensor at VSS input" | 0 "None" | all 7 texts differ [enum2; enum: vssSource] |
| `pwm1Function`, `pwm2Function` | 1 "Use DC for spark cut %" | 1 "Alternator control" | [enum2; enum: pwmFunction] |
| `canBusDashType` 58 | "Opel Adam" | "Fiat Grande Punto 2008" | another car's stream; V2 21, 27, 31, 33, 99 ("User defined") are gone [enum2: canBUSDash; def: canBusDashType] |
| Condition selectors (custom corr., timers, PWM activation) | 1..8 virtual/parametric outputs | "Fn 1".."Fn 12" | V2 0 "Always active" becomes "Disable" for custom corr. [enum2; enum: fuelCorrTrigger] |

Input selectors: 22 settings keep their name but change paramlist, among them `acActivation`, `brakePedalInput`,
`clutchPedalInput`, `pitLimitInput`, `ralInput`, `tcActivationSwitch`, `flatShiftInput`, `startInput`, `stopInput`,
`revMatchEnableInput`, `diffCtrlEnableInput`, `dsgPsUpInput`, `oilPressureInput`. The V2 lists mix pins, CAN
switches, MUX switches and outputs in one number space; the V3 `switches` list renumbers everything: V2 60 "Switch
#1 (B10)" is V3 60 "CAN switch 11" (V3 1 is "Switch 1 (B10)"); V2 7 "Analog input #1 (B31)" is V3 7 "User switch 4";
V2 20 "MUX switch 1" is V3 20 "Fn 1"; V2 34 "CAN SW2" is no V3 option [enum2: analogInputsAll; enum: switches]. For
`oilPressureInput` the V3 list puts Analog input 1 at 227 [enum: analogInputsWihtSwitches]. Sensor inputs on
`analogInputsCAN` keep 7, 6, 5, 4, 11, 13 for Analog input 1 to 6 [enum: analogInputsCAN]. `fuelTempInput`: V2 0
"Flex Fuel sensor" (the V2 default) is V3 0 "None"; V3 has "Flex Fuel sensor" at 1 [enum2; enum: fuelTempInput]. V2
lists carry separate "inverted" entries (for example 135 "Analog input #1 inverted (B30)", 41 "CAN SW1 inverted");
V3 inverts on the switch itself, "Invert switch N" (`invertSw1`..`8`) next to "User switch N input", so an inverted
V2 input becomes a User switch with Invert set [enum2: analogInputsAll; menu: Sensors and inputs/Switches/User
switches]. Never carry a selector number; re-pick it by text.

Tables now stored 0-based: `warmupTbl`, `warmupTbl2`, `fuelIATCorr`, `baroCorrection`, `egtFuelCorrection`,
`customFuelCorrection`, `accCLTFactor`, `TPSScaleTbl`, `dwellRPMCorr`, `dwellMAPCorr`, `idleDSGTorqueCorr`,
`timerFuelCorrection`, `timerBoostCorrection` and 11 traction control tables carry `offset="-100"` in V3 and none in
V2 [def: warmupTbl; def2: warmupTbl]. In V3 files and V3 defaults the numbers are already 0-based: `fuelIATCorr` and
`dwellRPMCorr` all 0, `TPSScaleTbl` default 0 0 -11 -35 -65 -100 [def: TPSScaleTbl; maps:
AUDIA3_R32_BUB_FW_3_057_V1]. V2 files hold 100 for no correction (`fuelIATCorr` 0x64, `fuelTrim1` 100) [maps:
bub_pnp_2153_pattern_fuel_cut]. A V2 warmup of 160% is a V3 warmup of 60%.

## 7. Tables with a new size, axis or scale

| Table (V3 menu) | V2 | V3 | Source |
| --- | --- | --- | --- |
| Boost target 1, 2 (`boostTarget1`, `2`) | 10x10, TPS x RPM, ubyte, divider -2, offset 50, "kPa" (MAP) | 8x8, PPS x RPM, u12, divider 1, "kPa g" | [def2; def: boostTarget1; pdf: migration p10] |
| Duty cycle feedback (`dcBoostRef1`) | 10x10, X TPS | 8x8, X `targetMapBoostBins` | [def2; def: dcBoostRef1] |
| Warmup 1, 2 | 16x4, CLT x MAP | 10x4, X `cltBinsWarmup`, Y `mapBinsWarmup` unchanged, 0-based | [def2; def: warmupTbl] |
| ASE table 1, 2 (`aseTbl`) | 16x1 vs CLT, 100..255 "Pulse width scale" | 6x6, runtime x CLT, "Fuel trim" from 0 | [def2; def: aseTbl] |
| Fuel TPS correction (`TPSScaleTbl`) | 16 TPS bins | 6 bins `tpsCrankingBins`, 0-based | [def2; def: TPSScaleTbl] |
| Prime pulse, Start delay | 16 CLT bins | 8 bins `cltBinsCranking` | [def2; def: primePulseTable] |
| Injectors cal. (`injOpeningTimeTbl`) | 12x1 vs battery V | 12x4, Y `effectiveFuelPressureBins` | [def2; def: injOpeningTimeTbl; pdf: migration p9] |
| CAM angle tables (`cam1AdvTbl` etc.) | 12x12 | 10x10 | [def2; def: cam1AdvTbl] |
| Engine noise (`knockNoiseTable`) | 20x4 | 8x6 | [def2; def: knockNoiseTable] |
| PWM 1 table (`pwmTable`) | 16x20, MAP x RPM | 8x8, selectable axes | [def2; def: pwmTable] |
| CLT, IAT calibration | 20 points | 14 points | [def2; def: cltTbl, iatTbl] |
| MAP, BARO calibration | 4 points | 2 points | [def2; def: mapSensorCal] |
| `tpsBins` (axis) | ubyte, divider 2 | word, divider 10 | [def2; def: tpsBins] |

Fifty tables changed in size or axis; the list is in [migration-names.md](migration-names.md) section 6. V2
boost target: a negative divider multiplies, so displayed kPa (absolute) = file value x 2; the offset 50 only
shifts the bounds. The base maps hold 0x32 (100 kPa, atmosphere) where there is no boost, and up to 0x64
(200 kPa) on the turbo Subaru [def2: boostTarget1; maps: Toyota_Supra_Mk4_2JZ-GTE,
Subaru_Impreza_STI_EJ20_(4_triggers)]. V3 stores kPa g directly.

## 8. Strategies redesigned, removed or added

From the guide (all [pdf: migration p7 to p14] unless noted):

- DBW: rebuilt, resolution 0.25% to 0.1%, two PID sets (above and below limp position), sensor fault check by a
  voltage-to-position table, CLT throttle limit, opening and closing speed vs RPM, calibration under 40 s
  [pdf: migration p7]. TPS now always means the throttle plate, PPS the pedal [pdf: migration p7]. V2 `etc*`
  names become `dbw*` (names file).
- Ignition: firing order table plus per-cylinder coil assignment; Trigger Wizard; cam decoding by factors; log
  channel Trigger error count [pdf: migration p8]. V3 allows 8 cylinders (`numCylinders` max 8; V2 max 12)
  [def: numCylinders; def2: numCylinders]. V2 "Ignition cut type" (`ignitionCutType`: "Random", "Pattern")
  has no V3 setting [enum2: ignCutType].
- Fuel model: ethanol content correction, regulator type with four modes, Injector Dead Time as 3D table, three
  custom 3D corrections that act on Lambda target or pulse width [pdf: migration p8, p9].
- Idle: ignition PID is the primary controller, airflow PID follows the ignition error; Cycling Idle; idle by
  rev limiter cut [pdf: migration p9, p10].
- Knock: per-cylinder retard and gain; the retard is not in Ignition Angle but in per-cylinder channels
  [pdf: migration p10]. V2 one gain (`knockSensorGain`) and an input per ignition event 1..12; V3
  `knockSensorGainCyl1`..`8` and `ksInputCylinder1`..`8` [def2: knockSensorGain; def: knockSensorGainCyl1].
  V2 knock fuel enrichment and boost reduction (`knockFuelEnrichRate`, `knockMaxFuelEnrich`,
  `knockBoostCorrLimit`, `knockBoostLowerRate`) have no V3 setting; V3 Knock sensors/Action holds ignition
  retard settings and a "Fuel/spark cut delay" [def2: knockFuelEnrichRate; menu: Knock sensors/Action].
- VVT: PID renamed and rescaled: V2 `vvtCam1PTerm` (divider 2), `ITerm`/`DTerm` (divider 4), no unit; V3
  `vvtCam1KP`/`KI`/`KD` word, divider 1024, units "%/°", "%/(°*s)", "%/(°/s)" [def2: vvtCam1PTerm;
  def: vvtCam1KP]. No factor converts one into the other; retune.
- Boost: PWM, EWG and CO2 control; works on BOOST [pdf: migration p10]. The guide calls Overboost Protection new
  [pdf: migration p11], but V2 already had Engine protection/Overboost protection with the same variables
  (`boostCutEnable` etc., default off in both, limit = MAP above target in V2 help); V3 moved it to
  Boost/Overboost protection [menu2: Engine protection/Overboost protection; menu: Boost/Overboost protection;
  help2: Engineprotection_Overboostprotection.html].
- Acceleration enrichment: synchronous plus asynchronous, TPS- or MAP-based [pdf: migration p11].
- Overrun: new strategy, two parameter sets [pdf: migration p11].
- Sensors: status channel per sensor, input filters 1 to 500 Hz, VSS strategy rebuilt [pdf: migration p11].
- Functions replace parametric outputs: 12 functions, 32 operators, any log channel as operand
  [pdf: migration p12].
- Outputs: EKP pumps (CAN), electric water pump, Volvo EHPS [pdf: migration p12].
- Rev limiters: rebuilt at trigger level, in the Ignition category [pdf: migration p13].
- DSG: MQB support, more module emulation [pdf: migration p13, p14]. Gear shifts (closed loop cut + blip),
  paddle shift for 1-N-2 boxes, Trans-brake, new ALS, Launch control, Prestage [pdf: migration p14].

From the definitions only (V2 menu areas with no V3 equivalent): Oil metering pump, Second fuel line, Per inj.
fuel cut, CLT protection and Oil temp. protection (V3: rev limiter CLT limit and Oil temp. limit tables),
Gears scale #1/#2 for boost, Momentary switch (V3: Latching switch), Password protection [menu2; menu].
Per-area lists: [migration-names-2.md](migration-names-2.md) sections 1 and 2.

## 9. New V3 settings that act right after import

What the importer writes into V3-only settings is not documented; the definition default is the likely value
[assumed], settled by the import-and-compare test of section 3. Defaults that matter:

| Setting | Default | Effect | Source |
| --- | --- | --- | --- |
| Ignition/Rev limiters: CLT, Ethanol, IAT, Oil temp., Custom limit tables | 15000 RPM | No limit from these; the V2 soft limiter `revLimit` has no target here | [def: revLimiterCLTTarget, revLimiterCustomTarget; def2: revLimit] |
| Rev Limiter 1, 2: Cut type | 0 "Spark" | Spark cut when a limiter acts | [def: revLimit1CutType; enum: revLimiterCutType] |
| Fueling/Fuel cut/RPM Limit (`rpmLimit`) | same name and scale as V2 (default 6000) | Full fuel cut, the hard stop | [def: rpmLimit; help: Ignition#Revlimiters] |
| Overrun: Enable | 0 | Decel fuel cut off; V2 cut fuel on decel with no enable switch (`fuelCutUnderPressure` default 15 kPa) | [def: overrunEnable; def2: fuelCutUnderPressure] |
| Overrun thresholds | active above 2200, inactive below 2000 RPM; active below 2.0 %, inactive above 3.0 % PPS (raw 20/30, divider 10) | Used once enabled | [def: overrunRPMActive, overrunRPMInactive, overrunPPSOn, overrunPPSOff] |
| CAN, Serial/CAN setup: CAN-Bus speed (`canBusSpeed`) | 1 "500 Kbps" (V2 default 0 "1 Mbps", same option list) | Bus speed if the V2 value is not carried | [def: canBusSpeed; def2: canBusSpeed; enum: canBUSSPeed] |
| CAN setup: PMU analogs import (`pmuAnalogImport`) | 1 "Analog 9-16 (0x66b)" | Reads PMU frame 0x66B into CAN analog 9-16; no V2 setting | [def: pmuAnalogImport; enum: pmuAnalogImport] |
| Switches/Clutch, brake: Brake and Clutch pedal switch input | 254 "CAN-BUS" (V2 default 0 "None") | Pedal states expected from CAN | [def: brakePedalInput, clutchPedalInput; enum: switchesPlusCANBUS] |
| Fuel pressure prot.: Min/Max pressure error | 50 kPa each | Only with Enable (`fprFailSafeEnable`, default 0) | [def: fprMinError, fprFailSafeEnable] |
| Engine start/Cranking: Minimum oil pressure to start | 0 bar | Off | [def: minOilPressureToDeliverFuel] |
| Engine start/Cranking: Lambda target | 1.00 λ | Feeds the new cranking model | [def: crankingLambdaTarget] |
| Idle/Activation: Afterstart delay, Open loop over VSS | 0.5 s (raw 5, divider 10), 10 km/h | Active with idle control | [def: idleControlAfterstartDelay, idleOpenLoopOverVss] |
| Short term trim: Lock during acc. enrichment | 1 | On | [def: shortTermLockDuringAccEnrch] |
| Knock: Cylinder 1..8 gain | option 29 ("0.50") | Gain per cylinder | [def: knockSensorGainCyl1] |
| Sport/Flat shift: PPS limit (`flatShiftTPSLimit`) | 90 raw = 45 % (divider 2; V2 "TPS limit", default 0) | | [def: flatShiftTPSLimit; def2: flatShiftTPSLimit] |
| Launch ctrl., Rolling start: Max EGT | 950 °C | | [def: lcMaxEGT, ralMaxEGT] |
| DSG emulation: ESP/ABS, Air bag, Steering angle, Gateway | 1 | On when DSG is used | [def: dsgEmulationABSESP] |
| Paddle shift: reject first/neutral/reverse if clutch switch inactive | 1 | On | [def: psFirstRejectClutchIfInactive] |

Effective rev limit after import: the rev limiter target is the lowest of the five limit tables, a function
and CAN [help: Ignition#Revlimiters]; with all tables at 15000 the only limit left is the `rpmLimit` fuel cut.
The help says the Rev limiters target must be below Fueling/Fuel cut "RPM Limit" [help: Ignition#Revlimiters],
while the Fuel cut help says the Fuel cut RPM should be below the rev limiter [help: Fueling#Fuelcut]: the two
help items contradict each other. The Rev limiters help also calls RPM Limit the primary safeguard, a complete
fuel cut, and lists "RPM Fuel cut" as its own Active rev limiter state [help: Ignition#Revlimiters]; reading it
as the hard stop above the limiters is an inference [assumed]. Confirm in a log: `activeRevLimiter` and RPM at
the limit.

## 10. Log channel changes

`XML/Log/version2_175.xml` (V2) against `version3_061.xml` (V3): 384 and 564 channels, 282 common, 102 V2-only,
282 V3-only; 157 common channels changed storage, type, divider, offset, unit or display name (123 the display
name, 60 the scaling or type) [logdef2; logdef].

- Scale changes on common names: `TPS` ubyte/1 to word/10; `wboLambda` divider 128 to 1024 ("Lambda" to
  "Lambda 1"); `lambdaTarget` 100 to 1600; `lambdaErrorMult` 200 to 2 (offset 1 in both); `vssSpeed` 4 to 16;
  `wheelSpeedFL`..`RR` -2 to 16; `airFlow` 1 to 10; `boostDC` 1 to 2; `timer1`, `timer2` 4 to 10; `gearRatio`
  8 to 4096; `tcSlip` 5 to 10 [logdef2; logdef].
- Zero point: `Warmup`, `BaroCorr`, `iatFuelCorr`, `fprCorrection`, `lcFuelEnrich`, `timerFuelEnrich`,
  `timerBoostCorr` gain `offset="-100"` [logdef: Warmup].
- Unit: `boostTarget`, `boostTargetFromTable` "kPa" to "kPa g"; new `Boost` (kPa g) and `PPS` [logdef: Boost, PPS].
- Trigger errors: V2 `ignError` is a plain list of codes: 1 tooth out of range, 2 unexpected missing tooth, 4 cam
  sync error, 5 cam sync error plus tooth out of range, 8 false sec trigger, 16 false prim trigger. The V3 list is a
  bit field (option N = bit 2^(N-1)): masks 1 and 2 as V2, 16 false sec trigger (option 5), 32 false prim trigger
  (6), 64 false CAM2 trigger (7) [enum2: ignError; enum: ignError]. Raw 16 is a false prim trigger in V2 and a
  false sec trigger in V3. The help's extra CAM SYNC masks: [trigger.md](trigger.md), "Sync and error channels".
- Knock: V2 `knockIgnRetard` is gone; V3 logs `knockIgnCorrCyl1`..`8` ("Knock ign retard cyl N") and
  `knockCount` [logdef: knockIgnCorrCyl1; pdf: migration p10].
- Gone: V2 fuel-cut reason flags `fcr*`, `parametricOutput1`..`5`, `virtualOutput1`..`3`, `etc*` DBW channels,
  `egoCorrection`, `wbo2Lambda` (V3 has `wboLambda2`) [logdef2; logdef].
- New: per-sensor status channels, `triggerErrorCnt`, `dbwTargetSource`, `revLimiterTarget`,
  `revLimiterTargetSource`, `fn1`..`fn12`, `effectiveFuelPressure` [logdef; pdf: migration p5, p7, p8].
- Rate: V2 logs at 25 Hz; V3 at 50 Hz for selected channels, 100 Hz for Analog 1, 2, 3, 5, 6, 250 Hz for
  Analog 4 [pdf: migration p5]. The V3 log definition marks these with `logFreqMult` 2, 4 and 10
  [logdef: analogIn4, analogIn1, PPS].

Comparing a V2 log with a V3 log: use scaled values, never raw; compare knock retard per cylinder, not
Ignition Angle; decode `ignError` with the line's own list. Channel lists: [log-channels.md](log-channels.md).

## 11. Review checklist for a migrated project

Put the V2 project and the imported V3 project side by side (`migrate` report, then `show` on each) and check:

1. Main maps: `veTable`, `ignTable`, `lambdaTable`, `rpmBins`, `mapBins` value for value. Same definition, so
   any difference is an importer change [def: veTable; def2: veTable].
2. Table 2 axes: V3 `rpmBins2` exists; check it matches `rpmBins` if V2 used the shared axis [def: rpmBins2].
3. Every 0-based table (V3 `offset="-100"`, V2 100-based): V3 value = V2 value - 100. By name: `warmupTbl`,
   `warmupTbl2`, `fuelIATCorr`, `baroCorrection`, `egtFuelCorrection`, `customFuelCorrection`, `accCLTFactor`,
   `TPSScaleTbl`, `dwellRPMCorr`, `dwellMAPCorr`, `idleDSGTorqueCorr`, `timerFuelCorrection`, `timerBoostCorrection`,
   `tcGearPercent`, `tcAdjPosPercent`, `tcDiffSlipGearMulitplier`, `tcPercSlipGearMulitplier`, `tckPDiffGearScale`,
   `tckPDiffTpsScale`, `tckPPercGearScale`, `tckPPercTpsScale`, `tcUserSlipDiff`, `tcUserSlipPerc`,
   `tcUserTorqRedScle` [def: fuelIATCorr; def2: fuelIATCorr]. Cells near +100 mean a raw copy.
4. Cylinder fuel trims `fuelTrim1`..`8`: V3 = V2 - 100. Ignition trims `ignitionTrim1`..`8`: V2 event order,
   V3 cylinder number.
5. Re-sampled tables (section 7): warmup, ASE, cranking, prime pulse, start delay, CAM angle, PWM, knock noise,
   CLT/IAT calibration. Check the new axis points and the values at the V2 break points.
6. Boost: V3 target = V2 absolute target (file x 2) - baro; X axis now PPS; DC limits: V3 raw = 2 x V2 raw for
   the same % [pdf: migration p10; def: boostTarget1, boostValveMaxDC]. Control type not "Disable" if V2 controlled boost.
7. Every input selector and condition: read the option text in V3, not the number (section 6).
8. Trigger: primary type by text (numbers 11, 24, 25 to 29 differ), cam "Pattern" picked anew, CAM sync window
   (bool now). Then firing order table and per-cylinder coil and injector assignment against the wiring
   [menu: Ignition/Firing order; pdf: migration p9], then the timing light.
9. Rev limiters: V2 soft limiter and CLT/oil temperature limits entered in the V3 Rev limiters tables;
   `rpmLimit` above them.
10. Decel fuel cut: if V2 cut fuel on overrun, enable and set V3 Overrun.
11. Idle: actuator type still valid (V2 7, 8, 9 gone); activation thresholds in PPS with divider 10; new PID
    gains have units [enum: idleValveType; pdf: migration p10].
12. Functions: rebuild each V2 parametric output and virtual output as a Function and re-link its users.
13. Short term trim gains: V2 raw / 256, V3 raw / 32 [def2; def: lambdaTrimKP]. VVT PID: new names and units.
14. Knock: inputs per cylinder (`ksInputCylinder1`..`8`), gains, noise table redone.
15. CAN: bus speed matches the other devices (V3 default 500 Kbps); the dashboard stream number still names
    the same car (58 changed); PMU analogs import; EDL-1 option; user CAN frames.
16. Gear ratios: V3 stores 16 x speed / RPM [help: Sensorsandinputs#VSSandGearbox/Gearbox]; the V2 help names the
    speed / RPM ratio with no factor [help2: sensorssetup_vssandgearbox.html]. In each gear compare the V3 log
    channel `Gear speed to RPM ratio` (`gearRatio`) with `gearRatioN` and re-enter on a difference [logdef: gearRatio]
    [assumed: the channel uses the setting's scale; both divider 4096].
17. Log a run and compare against the V2 log channel by channel with section 10 in mind.

## V2 and Classic differences

- V2: this file is the V2 side. The V2 change log adds V3 detection and downgrade in 2.162B
  [pdf: changelog2 p2].
- Classic (`.emu`, 1.x): the V3 client imports only `.emub` [pdf: guide3 p8]. The migration guide calls a Classic
  V3 firmware planned [pdf: migration p3]; the Classic 1.227 change log already detects one for downgrade
  [pdf: changelog1 p1]. For Classic against V2 names see [classic-differences.md](classic-differences.md).

## Flaws to look for

- V3 correction table, dwell correction or `fuelTrim` near +100 everywhere: raw V2 value copied (section 6).
- `boostControlType` 0 "Disable" in a car that had V2 boost control: V2 "Open loop" was 0.
- Boost target values of 150 kPa g and more on a low-boost car: absolute V2 values kept (section 7).
- `primTrigerType` 11, 25, 26, 28 or 29 (no V3 option), or 24/27 on an engine that is not a Wrangler/Mazda NB:
  V2 number kept.
- Input selector naming a CAN switch, User switch, Fn or Latching switch the car does not use: V2 number kept
  (`tcActivationSwitch` 99: V2 "Always active", V3 "Latching switch 3 B").
- `idleOnIfTPSBelow` below 10 raw: V2 percent kept without x10.
- `lambdaTrimKP`/`KI` at the V2 defaults 1024/2560 raw: 8x gain in V3.
- `gearRatio1`..`6` in the low hundreds raw: V2 scale (divider 128) kept, ratio 32x too small.
- Rev limiter tables all 15000 and no limiter cut in the log: V2 soft limiter not carried over.
- `overrunEnable` 0 and injectors firing on closed-throttle decel in the log: V2 decel cut not carried over.
- CAN devices silent after migration: `canBusSpeed` at the V3 default 500 Kbps while the bus runs at 1 Mbps.
- `numCylinders` above 8 in a V2 project: not possible in V3 [def: numCylinders].
- Knock retard looked for in Ignition Angle: V3 logs it per cylinder.
- Engine fires on the wrong stroke after migration (backfires, no start): firing order or phase; see Invert
  phase in Ignition/Firing order [menu: Ignition/Firing order; pdf: guide3 p87].
