# EMU Black: V2 (2.x, `.emub`) against the V3-centred references

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Recognising a V2 project, log and definition
- 2. The V2 menu tree and where a V3 subject lives
- 3. What V2 has that V3 lacks, and the reverse
- 4. Value conventions that differ
- 5. What the V2 help documents that the V3 help does not
- 6. V2 help files: naming and finding a page
- 7. V2 definition steps: sizes, scales and the newest versions
- 8. Which reference files apply to a V2 project
- Flaws to look for

V2 is the software generation before V3 on the same EMU Black hardware. Name-by-name V2 to V3 tables:
[migration-names.md](migration-names.md); procedure and importer: [migration-v2-v3.md](migration-v2-v3.md); change log
history: [firmware-versions-v2-classic.md](firmware-versions-v2-classic.md). EMU Classic (`.emu`, 1.x) is a third line:
[classic-differences.md](classic-differences.md). Every subject file has its own `## V2 and Classic differences`.

## 1. Recognising a V2 project, log and definition

- Names: `.emub` project, `.emublog` log, `.emubscp` scope [pdf: howto-files p2-4]. The V2 client menu help still prints
  `*.emu` for projects and the Graph Log help `*.emulog`, so the extension in help text is not proof
  [help2: menu.html, graphLog.html].
- Root element `<project version="2.NNN">`; the six V2 base maps carry 2.035, 2.056 (two maps), 2.075, 2.081, 2.100 [maps:
  Subaru_Impreza_STI_EJ20_(4_triggers), Ford_Focus_ST_RS_Mk2_B5254T, GM_LS3_idle_only, Toyota_Supra_Mk4_2JZ-GTE,
  Honda_Civic_K20A2]. `version="1.0"` is a partial file (throttle presets in `XML/DBW`, either extension), never a full
  V2 project [client2: XML/DBW/BMW M3 E46.emu; client2: XML/DBW/BOSCH 0 280 750 006.emub].
- Body: `<variables>`, `<tables>` and `<userNames>` with 17 `<outputName>` and 85 `<inputName>`; no `<userFunctions>`
  (all six maps); every table in the file carries its own `width` and `height` [maps: Honda_Civic_K20A2,
  Ford_Focus_ST_RS_Mk2_B5254T]. Definitions 2_000 to 2_152 start with a `word` symbol `dummy`; 2_153 on do
  not [client2: XML/Project/version2_152.xml].
- Name test when the version is missing: `po1Output`, `etcEnable`, `boostEnabled`, `scndFREnable`, `lcActivationRPM1` exist
  in V2 and not in V3; `switchInput1` and `invertSw1` exist in V3 and not in V2 [def2: po1Output, etcEnable,
  boostEnabled, scndFREnable, lcActivationRPM1; def: switchInput1, invertSw1].
- Definitions: `XML/Project/version2_000.xml` to `version2_175.xml`, 176 files without gaps, and `XML/Log/` the same
  range; firmware files 2_169 to 2_175 [client2: XML/Project/version2_175.xml, Firmware]. The V3 client keeps one V2
  definition, 2_174, in a folder `V2`; that its importer reads it is not documented [client:
  XML/Project/V2/version2_174.xml]. Pick the file whose number equals the project
  `version`; sizes and scales changed between versions (section 7).
- Log: gzip stream, 12 byte header (`82 60 44 22`, `5`, frame count), then 308-byte frames in both samples [sample:
  Drag.emublog, Dyno.emublog]. The layout is fitted, not documented: channels in Log definition order, little endian,
  consecutive bit fields packed low bits first; every V2 Log definition from 2.108 to 2.175 fits both samples (2_175
  fills 291 bytes) and the frame tail is in no definition, so `emublack_log.py` decodes them as partial and cannot
  tell the firmware [logdef2: frameStamp]. Details: [logging.md](logging.md) section 11. V2 logs every channel at
  25 Hz [pdf: migration p5]. 2_175 has 384 channels.
- Password: no V2 base map contains `passwdEnabled` or `password`, though the definition has both (section 4); whether
  the client saves them in a protected project is not known [assumed] [maps: Honda_Civic_K20A2].

## 2. The V2 menu tree and where a V3 subject lives

V2 top-level items of `<configuration>` with their groups (G) and paramblocks (P) [menu2: Sensors setup]:

| V2 item | Contents |
| --- | --- |
| Sensors setup | P Analog inputs (pullup switches), Momentary switch, MUX Switch, Oxygen Sensor, TPS; G IAT, CLT / MAP, BARO / Pressure / Temperature / Other sensors / VSS and Gearbox |
| Engine start | P Parameters, tables Cranking fuel #1/#2 [menu2: Engine start] |
| Enrichments | G Afterstart, Acceleration, Warmup [menu2: Enrichments] |
| Fueling | P General, Fuel cut, Per inj. fuel cut, Lambda guard, Second fuel line; G Corrections, Short term trim, Fuel tables, Injectors, Staged injection [menu2: Fueling] |
| Ignition | P General, Soft Rev Limiter; G Coils, Corrections, Ign. tables, Triggers [menu2: Ignition] |
| Knock sensors | P Sensor parameters, Sampling, Action |
| Idle | P Parameters, PID control, Ignition control [menu2: Idle] |
| Outputs | P AC clutch, CLT Freq. output, Coolant fan, Fuel pump, Honda CLT Dash, Main relay, Speedometer output, Tacho output; G Alternator, Oil metering pump, Parametric, PWM [menu2: Outputs] |
| Boost | P Parameters, PID parameters, Gears scale #1 and #2; G EWG [menu2: Boost] |
| DBW | wizard DBW wizard; P Parameters, Overrides [menu2: DBW] |
| Traction control | P General; G Speed based (Diff, Perc.), RPM based [menu2: Traction control] |
| VVT | P VTEC Control; G CAM #1, CAM #2 [menu2: VVT] |
| Sport | P Flat shift, Paddle shift, Rev matching, Rolling start, Shift light; G ALS, Diff control, Gear Cut, Launch ctrl., Pit limiter [menu2: Sport] |
| Nitrous, Flex Fuel, Timers | one P Parameters each [menu2: Nitrous; menu2: Flex Fuel; menu2: Timers] |
| Engine protection | P Check engine light, CLT protection, EGT Alarm, Failsafe, FPRD Failsafe, Oil temp. protection, Overboost protection, Stuck throttle; G Oil press. cut [menu2: Engine protection] |
| Automatic gearbox | P Parameters (27 settings) [menu2: Automatic gearbox/Parameters] |
| Other | G Debug functions; P Cruise control, Delayed turn off, Dyno, Internal buzzer, Start/Stop switch, Password protection, Tables switch [menu2: Other] |
| CAN, Serial | P Serial, CAN, ECM switch board, ECM keyboard, PMU keyboard [menu2: CAN, Serial] |

V2 has 20 top-level items, V3 has 21. V3 adds Overrun, Functions and Tables switching, calls Automatic gearbox "DSG
Gearbox", and has no Enrichments or Flex Fuel item (their settings moved into Engine start and Fueling) [menu: Overrun;
menu: Functions; menu: Tables switching; menu: DSG Gearbox]. V3 says "Sensors and inputs" where V2 says "Sensors setup"
[menu: Sensors and inputs; menu2: Sensors setup].

Where the home of a V3 subject is in V2 (by variable names that exist in both and by the menu text):

| V3 subject (menu) | V2 home | Note |
| --- | --- | --- |
| Sensors and inputs/Analog inputs [menu: Sensors and inputs/Analog inputs] | Sensors setup/Analog inputs | V2 block is only the pullup switches `an1Pullup`..`an6Pullup`, `cltPullup`, `iatPullup` [menu2: Sensors setup/Analog inputs] |
| Sensors and inputs/Digital inputs | Ignition/Triggers, VSS and Gearbox | trigger pullup in `primTrigPullup`, `secTrigPullup`, `cam2Pullup` (list `pupdList`) [menu2: Ignition/Triggers/Primary trigger] |
| Sensors and inputs/Switches, TPS, PPS | Sensors setup/Momentary switch, MUX Switch, TPS | V2 has no user switches 1 to 8; the pedal sits on the TPS input [menu2: Sensors setup/MUX Switch] |
| Engine start/Cranking, Afterstart, Warmup | Engine start; Enrichments/Afterstart; Enrichments/Warmup | `Cranking fuel #1` is an injector time in V2 [menu2: Engine start] |
| Fueling/Acceleration | Enrichments/Acceleration | also holds the `Dec.` tables [menu2: Enrichments/Acceleration; def2: decDTPSRate] |
| Fueling/Cylinders trim, Secondary injectors | Fueling/Injectors (trim, phase), Staged injection, Second fuel line | [menu2: Fueling/Injectors; menu2: Fueling/Second fuel line] |
| Fueling/Flex fuel | Flex Fuel (own item) | [menu2: Flex Fuel/Parameters] |
| Fueling/Fuel cut, Overrun (own item) | Fueling/Fuel cut, Per inj. fuel cut | [menu2: Fueling/Fuel cut] |
| Ignition/Firing order, Rev limiters | Ignition/Coils/Ignition outputs; Ignition/Soft Rev Limiter | `revLimit` is under Soft Rev Limiter [menu2: Ignition/Soft Rev Limiter] |
| Idle (Activation, Target, Airflow, ...) | Idle/Parameters, PID control, Ignition control | different design, see [idle.md](idle.md) [menu2: Idle/Parameters] |
| Functions (Fn 1 to 12) | none: Outputs/Parametric | section 4 |
| Outputs/PWM outputs, Electric water pump, Power steering | Outputs/PWM (PWM 1 and 2); no pump or power steering block | [menu2: Outputs/PWM/PWM 1 Parameters] |
| Boost/Boost PID, Margins, CO2, Target blending | Boost/PID parameters; Boost/EWG; no margins or CO2 | [menu2: Boost/PID parameters] |
| Boost/Overboost protection | Engine protection/Overboost protection | [menu2: Engine protection/Overboost protection] |
| DBW/PID above and below limp position | DBW/Parameters (tables P, I, D) | [menu2: DBW/Parameters] |
| Sport/Launch ctrl., Paddle shift, Gear shifts | Sport/Launch ctrl. (two sets), Paddle shift, Gear Cut | [menu2: Sport/Launch ctrl./Launch ctrl#1] |
| Nitrous/Stage 1, Stage 2 | Nitrous/Parameters (one stage) | [menu2: Nitrous/Parameters] |
| Tables switching | Other/Tables switch | [menu2: Other/Tables switch] |
| Engine protection/Fuel pressure prot. | Engine protection/FPRD Failsafe | CLT and oil-temperature protection are V2 blocks [menu2: Engine protection/CLT protection] |
| Sensors and inputs/IAT, CLT, MAP failsafe values | Engine protection/Failsafe | [menu2: Engine protection/Failsafe] |
| DSG Gearbox | Automatic gearbox | [menu2: Automatic gearbox/Parameters] |
| Other/Cruise control, Debug variables, PID monitor | Other/Cruise control, Debug functions | [menu2: Other/Debug functions] |
| Other/Project comment (wizard) | none | [menu: Other/Project comment] |
| CAN, Serial/CAN setup, CAN switch board, CAN keypad | CAN, Serial/CAN, ECM switch board, ECM keyboard | [menu2: CAN, Serial/ECM keyboard] |

Display texts differ even for shared settings: V2 `Boost control type` is V3 `Control type`, V2 `Idle valve type` is V3
`Actuator type`; take names from the project's own definition [def2: boostControlType, idleValveType; def:
boostControlType, idleValveType; menu: Idle/Airflow/Actuator].

## 3. What V2 has that V3 lacks, and the reverse

Counts by symbol name: 607 of V2's 1236 variables and 181 of its 301 tables exist in V3 (about half) [def2; def]. Detail
by name: [migration-names-2.md](migration-names-2.md) sections 1 and 2. By subject (file = where the V2 side is written):

| Subject | In V2, not in V3 | In V3, not in V2 | File |
| --- | --- | --- | --- |
| Fueling | Second fuel line, Per inj. fuel cut, per-injector EGT probe and phase, TPS vs RPM and MAP vs RPM corrections [menu2: Fueling/Second fuel line; def2: tpsRPMFuelCorr, mapRPMFuelCorr] | Overrun strategy, cylinder trims, secondary injectors, async acceleration, custom corrections 2 and 3 [menu: Overrun; menu: Fueling/Cylinders trim; def: customFuelCorrection2] | [fuel.md](fuel.md) |
| Lambda | Lambda guard and Short term trim exist in both; V2 has 18 trim settings, V3 22 [menu2: Fueling/Short term trim; menu: Fueling/Short term trim] | the extra V3 trim settings | [lambda.md](lambda.md) |
| Idle | virtual target, second throttle use [def2: idleEnableVirtualTarget, idleUseAsSecondaryThrottle] | Activation, Cycling idle, Airflow, Spark / Fuel cut [menu: Idle/Cycling idle] | [idle.md](idle.md) |
| Boost | EWG gains `ewgkP`, `ewgkI`, `ewgkD`, DC error correction, IAT, EGT, VSS and CLT scale tables [def2: ewgkP, boostErrDCCorrection] | Boost PID block, margins, CO2, target limits and corrections [menu: Boost/CO2] | [boost.md](boost.md), [boost-ewg.md](boost-ewg.md) |
| DBW | P, I, D, friction, stiction and characteristic tables [def2: etckPTbl, etcFriction, etcStiction] | PID above and below limp position, autotune wizard [menu: DBW/PID above limp position] | [dbw.md](dbw.md) |
| Sport | Launch control sets 1 and 2 [menu2: Sport/Launch ctrl./Launch ctrl#2] | Trans-brake, Gear shifts, Prestage launch [menu: Sport/Trans-brake] | [motorsport.md](motorsport.md), [motorsport-als-launch.md](motorsport-als-launch.md) |
| Nitrous | one stage | Stage 1 and Stage 2 [menu: Nitrous/Stage 2] | [nitrous.md](nitrous.md) |
| Outputs | Oil metering pump, 8 parametric outputs [menu2: Outputs/Oil metering pump] | Electric water pump, Power steering, Fuel pump control [menu: Outputs/Electric water pump] | [outputs.md](outputs.md) |
| Protection | CLT protection, Oil temp. protection [menu2: Engine protection/Oil temp. protection] | Rev limiters 1 and 2 under Ignition [menu: Ignition/Rev limiters] | [protection.md](protection.md) |
| Inputs | Momentary switch block, inverted list entries (section 4) [menu2: Sensors setup/Momentary switch] | User switches 1 to 8, latching and rotary switches [menu: Sensors and inputs/Switches/User switches] | [inputs-switches.md](inputs-switches.md) |
| Gearbox | Automatic gearbox (DSG list without MQB) | Emulation, Gear selector, Paddle shifters [menu: DSG Gearbox/Emulation] | [gearbox-dsg.md](gearbox-dsg.md) |
| Tables | Other/Tables switch (one block) | Tables switching per table [menu: Tables switching/Parameters] | [outputs-other.md](outputs-other.md) |
| Trigger | no Trigger wizard | Trigger wizard and presets [menu: Ignition/Trigger wizard] | [trigger.md](trigger.md) |

## 4. Value conventions that differ

- **Correction tables are 100-based.** V3 stores 40 tables with `offset="-100"` (0 = no correction); V2 stores the same
  percentage as is, 100 = no correction, and has no `offset` on any of them; 24 of the 40 exist in V2
  [def: warmupTbl, fuelIATCorr, baroCorrection; def2: warmupTbl, fuelIATCorr, baroCorrection]. The V2 map cell `64`
  (hex) in `fuelIATCorr` and `baroCorrection` is 100 % [maps: Honda_Civic_K20A2]. Ranges also differ: `baroCorrection`
  50 to 150 in V2, 50 to 200 in V3; `accCLTFactor` max 250 against 350 [def2: baroCorrection, accCLTFactor; def:
  baroCorrection, accCLTFactor]. The migration guide calls this change a very common mistake [pdf: migration p8]; whether
  the importer converts these tables is not documented: test by import and compare
  ([migration-v2-v3.md](migration-v2-v3.md) section 3).
- **Dividers and units.** `tpsBins` is `ubyte` with divider 2 in V2 (raw `C8` = 100 %), word divider 10 in V3 [def2:
  tpsBins; def: tpsBins; maps: Honda_Civic_K20A2]. Other V2 against V3 dividers: `gearRatio1`..`6` 128 against 4096,
  `lambdaTrimKP` 256 against 32, `lambdaTrimKI` 256 against 32, `idleOnIfTPSBelow` 1 against 10, `boostValveMaxDC` 1
  against 2, `diffCtrlTPSBin` 2 against 10, `timer1Bins` 4 against 10, `tcdRPM` 1 against 10 [def2; def]. V2
  `crankCasePressureCal` is `bar` with divider 8, V3 `kPa` with divider 1. Units are spelled `rpm`, `°C`, `bar` in V2
  and `RPM`, `C`, `Bar` in Classic; match names, not unit text [def2: acMaxRPM, acMaxCLT; def1: acMaxRPM, acMaxCLT].
- **Boost target.** `boostTarget1` and `2` are 10 x 10 `ubyte` with `divider="-2"` and `offset="50"`, unit `kPa` (V3
  8 x 8 `u12`, `kPa g`). The negative divider multiplies: displayed kPa = file value x 2; the offset only shifts the
  bounds. Map cells `32` (50) read 100 kPa, `64` (100) read 200 kPa [def2: boostTarget1; def: boostTarget1; maps:
  Subaru_Impreza_STI_EJ20_(4_triggers), Honda_Civic_K20A2]. Absolute or gauge is not stated in the V2 help
  [help2: boost_boosttarget_1.html]; 100 kPa in the low-throttle cells of every map points to absolute (assumed).
- **Inputs: separate "inverted" entries.** V2 selector lists (`analogInputsAll`) carry the inverted state as its own
  option: `Analog input #1 (B31)` 7 and `Analog input #1 inverted (B30)` 135, #2 6 and 134, #3 5 and 133, #4 4 and 132,
  #5 11 and 139, #6 13 and 141 (+128); `Switch #1 (B10)` 60 and inverted 63; `MUX switch 1` 20 and 49; `CAM #2 input`
  23 and 24; `CAN SW1`..`8` 33..40 and 41..48; `CAN SW9`..`16` 100..107 and 108..115; `Analog input CAN#1`..`8`
  200..207 and 208..215 [enum2: analogInputsAll]. The text of `Analog input #1 inverted` reads B30 where analog 1 is B31 (slip)
  [enum2: analogInputsAll]. The V3 list `switches` has no inverted entry for switches 1 to 3 or MUX (it has `Invert switch 1` and
  `Invert MUX Switch input 1` settings) and numbers differently: `Switch 1 (B10)` 1, `CAN switch 1` 50, its inverted 70
  [menu: Sensors and inputs/Switches/Built-in switches; menu: Sensors and inputs/Switches/MUX Switch; enum: switches].
  An option number from one line never carries to another.
- **Parametric outputs, not user functions.** V2 has no `<userFunctions>` and no Fn list; conditions are set in the
  eight parametric outputs `po1`..`po8`: up to three variables (`po1VariableType1`..`3` from list `paramOutputVar`,
  96 entries, such as `RPM` 1, `Lambda x 100 (100-1.0, 85 - 0.85, )` 156), operators (`GREATER THAN`, `LOWER THAN`, `EQUAL OR GREATER THAN`,
  `EQUAL OR LOWER THAN`, first one also `PULSE (FALLING EDGE)` 4 and `PULSE (RISING EDGE)` 5), values, hysteresis,
  logical operators Or 0 / And 1, `Delay to activate` (`po1DelayToOn`, divider 10, s), optional cycling on and off times,
  an output or "Act as virtual output" [def2: po1VariableType1, po1Operator1, po1LogicalOperator, po1DelayToOn,
  po1OnTime, po1Output; enum2: paramOutputVar, paramOutputOperatorPulse, paramOutputLogicalOperator,
  auxOutputsCheckEngineIgn]. Menu blocks do not match the symbol number: `Param. output 5` holds `po8`, `Virt. param
  out 1` to `3` hold `po5`, `po6`, `po7` [menu2: Outputs/Parametric/Param. output 5; def2: po8Output, po5VariableType1,
  po7VariableType1]. `Delay to activate` exists for all eight in V2 and in no Classic output [def2: po5DelayToOn, po8DelayToOn].
- **Password.** `passwdEnabled` (`ubyte:1`) and `password` (`string16`) are V2 and Classic only; V3 has no such symbol
  (it uses encrypted project files, [project-file.md](project-file.md) section 6). V2 block `Password protection`: Enable
  password protection, Copyrights, Contact info, Password, Enable log when protected, Logging level when protected
  [menu2: Other/Password protection; def2: passwdEnabled, password, loggingLevel]. The help says the password guards all
  data and logs, and that a lost one leaves only a restore to factory defaults, with all data lost [help2:
  other_passwordprotection.html]. The unit of `loggingLevel` reads `°/rev` in 2_175 (vendor slip) [def2: loggingLevel].
- **Declared `max` is not the list size.** `fuelingType` has `max="1"` and five list entries (0 to 4) in V2, V3 and
  Classic; trust the `<paramlist>` [def2: fuelingType; enum2: fuelingType].
- **Boolean packing.** Definitions from 2_097 store switches as `ubyte:1`; before that they were `ubyte`
  [client2: XML/Project/version2_097.xml]. A project XML is name-based, so only logs and firmware care.
- **Odd bounds.** `dbwCANControlID` has min, max and default all 1639 (0x667, `radix` 16) in 2_175: fixed, where Classic
  takes 0 to 65500 decimal [def2: dbwCANControlID; def1: dbwCANControlID]; `emuClassicSerialCompatibility` is a bool with
  min 1, max 100 [def2: emuClassicSerialCompatibility].

## 5. What the V2 help documents that the V3 help does not

V3 help has no fuel equation or ignition formula (searched `INJ_CONST`, `AirDensity`, `CYLCorr`, `Corrections =` in the 23
V3 help files: no hit). V2 does, and the same text sits in the Classic help [help2: Fuelling_General.html; help1:
Fuelling_General.html].

- **Fuel equation** [help2: Fuelling_General.html]. For `Speed density` (fuelingType 0): `PW = INJ_CONST * VE(map,rpm) *
  MAP * AirDensity * Corrections / LambdaTrgt + AccEnrich + InjOpeningTime`. Alpha-N (1) uses `VE(tps,rpm)` and no MAP
  factor; Alpha-N with MAP multiplication (2) uses `VE(tps,rpm) * MAP`; 3 and 4 are 1 and 2 with the ignition table on a
  MAP axis [enum2: fuelingType]. Terms: PW is the final opening time; INJ_CONST is the opening time for a stoichiometric mixture for
  the injector flow and displacement at 100 kPa, 21 degrees C intake air and VE 100 %; MAP is absolute, in kPa; AirDensity
  is the ratio to density at 21 degrees C; `InjOpeningTime` comes from the Injectors cal. table; `LambdaTrgt` from the Lambda
  target table. `Corrections = Baro * Warmup * ASE * EGO * KS * NITROUS * IAT`, with `IAT` the user table, independent of the
  density term. The text prints `/ LambdaTrgt+ AccEnrich`: read as divide the product, then add `AccEnrich` and dead time
  (not stated). The factors are the V2 help list; V2 2_175 also has custom, EGT, fuel-temperature, timer and TPS or MAP
  vs RPM corrections the formula omits, and the `EGO` factor was replaced by Short term trim in 2_162 (`egoEnableControl`
  last in 2_161) [def2: customFuelCorrection, egtFuelCorrection, flexFuelTempCorr, timerFuelCorrection, tpsRPMFuelCorr,
  shortTermEnable; client2: XML/Project/version2_161.xml]. The Classic help prints the same three equations without
  the `/ LambdaTrgt` term [help1: Fuelling_General.html]. Use [fuel.md](fuel.md) for the V3 model.
- **Fuelling model page** [help2: fuelling_advancedFuelling_.html; help2: fuelling_chargetemp_.html]. Lists the factors in
  the dose (injector size and dead time, displacement, cylinders, VE, lambda table, IAT, CLT, transient, other
  enrichments) and says the tuner builds the lambda target first, then VE; the charge temperature table blends IAT (0 %)
  and CLT (100 %); the IAT correction table is for special cases only.
- **Ethanol and flex fuel against Classic** ([classic-differences.md](classic-differences.md) section 11). V2 has no
  `fuelStrategy`: the lambda target table is always in the fuel dose [help2: Fuelling_Lambdatrgt__1.html], and the
  fuelling model page lists "Ethanol content (with Flex Fuel sensor)" as a factor [help2: fuelling_advancedFuelling_.html].
  Same as Classic: `ethanolScaleFactor` (100 to 200 %, default 100), `wboFuelType` (oxygen sensor block, list
  `fuelType`), 9-cell blend tables on `flexFuelEthanolContentBins` [def2: ethanolScaleFactor, wboFuelType,
  flexFuelVEBlend, flexFuelAFRBlend]. Differs: menu text `Blend Lambda tables` for `ffBlendAFR`, no `ffFuelInput`
  selector, an extra `RPM limit override` (`ffEthanolRevLimierEnable`) [menu2: Flex Fuel/Parameters;
  def2: ffBlendAFR, ffEthanolRevLimierEnable].
- **Ignition angle sum** [help2: IgnitionStrategies.html; help1: IgnitionStrategies.html]. `Angle = IGN(load,rpm) +
  CYLCorr(cyl) + IATCorr + CLTCorr + KSCorr + IDLECorr + LCCorr + Nitro(load,rpm) + TPSvsMAP(tps,MAP)`: ignition table,
  per-cylinder trim (Ignition event trims), IAT table, CLT table (its line says "intake air temperature": slip),
  knock, idle, launch control, nitrous table, TPS vs MAP table. V2 2_175 has no TPS vs MAP table (`tpsMapIgnCorrection`
  last in 2_123) and has terms the sum omits: `ignitionAINCorrection`, `accDTPSIgnCorr`, `timerIgnCorrection`,
  `customIgnitionCorrection` [client2: XML/Project/version2_123.xml; def2: ignitionAINCorrection,
  accDTPSIgnCorr, timerIgnCorrection, customIgnitionCorrection]. See [ignition.md](ignition.md).
- **Blend formulas** (Flex Fuel and boost blend) [help2: flexFuel_VEBlend.html, boost_BoostTbl_blend.html]: `X = X#1 *
  Blending% + X#2 * (100% - Blending%)` for VE, AFR, ASE, warmup, cranking fuel, ignition (flexFuel_*Blend.html) and for DC
  Ref and boost target (with the rotary switch position through Boost blend cal.).
- **Traction control slip target and RPM delta** [help2: tractioncontrol_SpeedbasedTCparameters.html,
  tractioncontrol_RPMbasedTCparameters.html]. `Slip target = Slip target[TPS, Nondriven speed] * User slip scale[Rotary switch] * Gear
  scale[Gear]`; for RPM based TC `TC DELTA RPM = TC dRPM RAW * Gear Scale[Current gear] * Adj. Scale[Switch pos]`. The V3
  help has no slip-target product formula (searched `slip target[`). See [traction.md](traction.md).
- **Knock frequency** `1800 / (Pi * D)` kHz, D cylinder diameter in mm [help2: Knocksensors_Sensorparameters.html]; V3
  prints `900 / (PI x R)` with R the radius, the same number [help: Knocksensors].
- **User CAN stream value** `value = (channel value * multiplier) / divider + offset`; 8 messages, 3 of them RX, 15
  channels per message, 32 in total [help2: CANuserDefinedStream.html]. See [can.md](can.md).

## 6. V2 help files: naming and finding a page

- `Help/EN` has 307 entries, plain HTML (V3 help is XML); `EN_` holds only a `.chm` (not read); `PL` is Polish
  [client2: Help/EN]. No index maps a definition item to a page; the link is the file name only. Page footers read 2014 and several
  pages describe settings that no longer exist [help2: Fuelling_EGOFeedbackparameters.html].
- Scheme `<Item>_<Block>.html`: `<Item>` is the V2 top-level item without spaces and `<Block>` the paramblock or table:
  `Fuelling_General.html` is Fueling/General, `Outputs_param_output1.html` Outputs/Parametric/Param. output 1,
  `sensorssetup_OxygenSensor.html` Sensors setup/Oxygen Sensor, `ignition_primaryTrigger.html` Ignition/Triggers/Primary
  trigger. Table pages end in `_` or `_1`, `_2`, as in `Fuelling_Lambdatrgt__1.html` (double underscore) [help2:
  Fuelling_General.html, Outputs_param_output1.html, sensorssetup_OxygenSensor.html, ignition_primaryTrigger.html,
  Fuelling_Lambdatrgt__1.html].
- Case and spelling drift: `Fuelling_` and `fuelling_`, `Ignition_` and `ignition_`, `Sport_` and `sport_`, `sensorssetup_`,
  `sensorsSetup_` and `Sensorssetup_`, `Engineprotection_` and `engineprotection_`, `DBW_` and `dbw_`, `Boost_`/`boost_`;
  extensions `.html`, `.htm` (`idle_wiring.htm`) and `.HTML` (`ignition_dwellMAPcorr_.HTML`) [help2:
  ignition_dwellMAPcorr_.HTML]. Find by `ls Help/EN | grep -i <item>`; the check is case-sensitive.
- Pages without an item prefix are general: `help.html`, `menu.html`, `mainToolbar.html`, `statusBar.html`, `switches.html`,
  `2dTables.html`, `3dTables.html`, `graphLog.html`, `scope.html`, `dyno.html`, `autotune.html`, `emuCANStream.html`,
  `CANuserDefinedStream.html`, `logChannels.html`, `IgnitionStrategies.html`, `hallVR.html`, `connectors.html` [help2:
  help.html].
- No page exists for Paddle shift, Rev matching, Cruise control, Start/Stop, Delayed turn off, Oil metering pump, Short
  term trim, EWG or the Automatic gearbox (searched `Help/EN`: no hit); the EGO feedback pages (`Fuelling_EGOFeedbackparameters.html`,
  `Fuelling_egokitable.html`, `Fuelling_egokptable.html`) describe the strategy replaced in 2_162 [def2: shortTermEnable;
  help2: Fuelling_egokitable.html]. For those, the V3 help or the guide is the only text: [software.md](software.md).

## 7. V2 definition steps: sizes, scales and the newest versions

A project is read with the definition of its own number. What changed across 2_000 to 2_175, by consecutive definition
files (a table is checked for width, height, storage and divider) [client2: XML/Project/version2_175.xml]:

| Definition | Change | Symbol |
| --- | --- | --- |
| 2_003 | divider 1 to 4 | `idleIntWindup`, `idleIntWindupMinus` |
| 2_004 | divider 32 to 16 | `fuelPressureCal` |
| 2_010 | 16 x 1 to 16 x 5 | `crankingTbl`, `crankingTbl2` |
| 2_012 | divider 1 to 2 | `tpsBins` |
| 2_026 | 16 cells to 2 | `oilPressureCal`, `fuelPressureCal`, `backPressureCal`, `acPressureCal` |
| 2_033 | 8 x 8 to 8 x 10 | `alsIgnition2`, `alsFuelCorr2`, `alsSparkCut2` |
| 2_046 | diff control tables resized | `diffCtrlDCTbl1Acc`..`3Brk`, `diffCtrlVSSBin`, `diffCtrlTPSBin` |
| 2_053 | divider 2 to 1 | `steeringWheelSensorOffset` |
| 2_057 | 20 x 1 to 20 x 4 | `knockNoiseTable` |
| 2_067 | `lambdaTable`, `lambdaTable2` 16 x 20 to 8 x 10; `warmupTbl`, `warmupTbl2` 16 x 1 to 16 x 4 | the base maps 2.035 and 2.056 hold 320 lambda cells |
| 2_097 | `veTable` `sword` to `u12`; switches to `ubyte:1`; divider 2 to 8 | `afterstartIgnRestoreRate` |
| 2_116 | 16 x 1 to 8 x 5 | `idleDCREF` |
| 2_124 | TPS vs MAP corrections removed (last in 2_123) | `tpsMapFuelCorr`, `tpsMapIgnCorrection` |
| 2_131 | torque tables 8 x 8 to 12 x 10 | `engineTorqueNm`, `eTqMapBins8`, `eTqRpmBins8` |
| 2_148, 2_152 | blip tables; `tpsLCBins` to `u12` | `dsgBlipRPMError`, `dsgPostBlipLevel` |
| 2_162 | EGO feedback settings and tables removed, Short term trim added | `egoEnableControl`, `shortTermEnable` |

Checked on `lambdaTable` 2_066 against 2_067 and on the maps with `fuelingType` 0: Ford Focus and Opel Astra
(2.056) and Subaru (2.035) have 320 cells, GM LS3, Honda, Toyota (2.075 and later) have 80 [def2: lambdaTable; maps:
Ford_Focus_ST_RS_Mk2_B5254T, GM_LS3_idle_only, Honda_Civic_K20A2]. In both shapes the V2 lambda table is `ubyte`
divider 100 (raw 90 is 0.90); it first appears in 2_001 [client2: XML/Project/version2_001.xml].

**Newest steps, 2_169 to 2_175** (diff of consecutive files; the V2 change log ends at 2.169) [client2:
XML/Project/version2_175.xml]: 2_170 `wboAFRAt0V` and `wboAFRAt5V` min 10 to 0, `machZType` gains 6 (`900R, year 2025,
premium dash, smart shocks`); 2_171 `machZType` 7 (`900R, year 2024, premium dash, no smart shocks`); 2_172
`dsgUseCombinedLoad` and four `dsgCombinedLoad*` tables added; 2_173 `machZType` widens to 4 bits, adds 12 (`900 premium
dash, air ride`); 2_174 no definition change; 2_175 `mavericProductionYear` widens to 3 bits and gains 4 (`2021 Max`),
`canBUSDash` 53 renamed `Subaru GH` from `Subaru STI ` [def2: wboAFRAt0V, machZType, dsgUseCombinedLoad,
mavericProductionYear; enum2: canBUSDash]. A project saved with Maverick year 4 or more does not fit the 2_174 layout
(assumed). Earlier steps and the change log: [firmware-versions-v2-classic.md](firmware-versions-v2-classic.md).

## 8. Which reference files apply to a V2 project

As written = the V3 body holds for V2. Care = same subject and mostly the same idea, but names, scales, options or sizes
differ: read the file's V2 section first. Not = the V3 body describes a design V2 lacks; use the V2 section only.

| File | V2 | Why |
| --- | --- | --- |
| hardware.md, pinouts.md, plug-in-ecus.md, plug-in-interconnectors.md | as written | same box; start maps are V2 projects [pdf: manual-black p1; maps: Honda_Civic_K20A2] |
| project-file.md, software.md, software-tools.md, base-map.md | care | `.emub`, no functions, password symbols, 2014 help |
| firmware-versions.md | not | V3 history; use [firmware-versions-v2-classic.md](firmware-versions-v2-classic.md) |
| migration-v2-v3.md, migration-names.md | as written | V2 is the source side |
| sensors.md, inputs-switches.md | care | pullup switches, 2-point pressure cal, inverted list entries (section 4) |
| trigger.md, trigger-presets.md | care, not | lists renumbered; no Trigger wizard, no presets |
| fuel.md, fuel-start.md, lambda.md | care | 100-based tables, 8 x 10 lambda table, other trim design |
| ignition.md, knock.md, protection.md | care | different menu homes (section 2) |
| idle.md, dbw.md | not | V2 idle and DBW (table PID) are the older design; V2 sections replace the body |
| boost.md, vvt.md, traction.md | care | boost target encoding, EWG PID, `tcType` RPM, Speed, ESP |
| motorsport.md, gearbox.md | care | |
| motorsport-als-launch.md, nitrous.md, functions.md | not | V2 ALS and Launch are separate sets, one nitrous stage, no functions |
| gearbox-dsg.md | care | "Automatic gearbox", no MQB |
| outputs.md, outputs-other.md | care | parametric outputs instead of functions |
| can.md, can-stream.md | as written, care | same eight stream frames; V2 dash and keyboard lists differ [can-stream.md](can-stream.md) |
| logging.md, log-channels.md, log-channels-2.md | care | 384 channels, 25 Hz, no groups |
| dbw-presets.md | as written | the V2 client ships the same `XML/DBW` files [client2: XML/DBW/autotune.definition] |
| control-logic.md, tuning-workflow.md | care | V3 order of work; section 11 of control-logic.md holds the V2 formulas |
| log-diagnosis.md, log-diagnosis-start.md | care | fewer status channels, per-reason flags; read their V2 sections |
| shared-*.md | as written | module side only; the ECU-side settings are in can.md |

## Flaws to look for

- A `.emub` read with the V3 definition: option texts and scales are wrong for about half of the names (section 3).
- A V2 correction value read as V3: `100` taken as +100 % in `warmupTbl`, `fuelIATCorr`, `baroCorrection` (section 4).
- `tpsBins` read with the 2_175 divider 2 from a project older than 2_012 (divider 1), or `lambdaTable` forced into
  8 x 10 from a project older than 2_067 (16 x 20; the file's own `width` and `height` show it) (section 7).
- An option number copied across versions: `analogInputsAll` 7 is Analog input #1 in V2 and Classic, but its inverted
  form is 135 in V2 and 15 in Classic (section 4).
- `Param. output 5` read as `po5` (it is `po8`) [menu2: Outputs/Parametric/Param. output 5].
- The fuel equation applied to a lambda-based V3 project, or the V2 ignition sum used as complete (section 5).
- `passwdEnabled` searched in a V3 file or expected in a V2 project (sections 1 and 4).
- A V2 `.emu` file name taken as Classic: extension and `version="1.0"` do not decide the line (section 1).
- Help pages for EGO feedback used for a 2.162 or newer project: the strategy is Short term trim (section 6).
