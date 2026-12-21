# EMU Black: V2 and Classic firmware history
Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Scope and reading notes
- V2 history 2.014 to 2.169, by era
- V2 definition steps 2_161 to 2_175 (from `version2_NNN.xml`)
- Classic history 1.000 to 1.227, by era
- Classic definition steps 1_216 to 1_227 (from `version1_NNN.xml`)
- Flaws to look for

Version numbers, files per client, upgrade rules and the V3 change log are in
[firmware-versions.md](firmware-versions.md). V2 to V3 conversion: [migration-v2-v3.md](migration-v2-v3.md).

## Scope and reading notes

- V2 change log: 27 pages, 2.169 (newest) down to 2.014 (oldest); nothing for 2.000 to 2.013 and nothing after 2.169
  [pdf: changelog2 p1, p27]. Client 2.175 ships definitions 2_000 to 2_175 and firmware 2_169 to 2_175.
- Classic change log: 25 pages (the last blank), 1.227 down to 0.999 EXP5 [pdf: changelog1 p1, p24]. Many entries carry EXP, RC or BETA
  labels.
- Compressed here: only entries that change behaviour, a default, a scale or a range, or add or remove a function. Skipped:
  pure client or display fixes, and (except where they change what a project can hold) vehicle CAN dash streams.
  "Retune" below means the vendor says the old setting must be redone.
- Dates are printed as in the log. Several are wrong by a year (V2: 2.169 "07-02-2023", 2.168 "18-01-2023" precede 2.167
  "22-12-2023"; 2.113 "19-03-2019" precedes 2.112 "11-03-2020") [pdf: changelog2 p1, p10]. Order by version number only.
- Setting names inside a change log text are the vendor's wording; for exact names open the definition of that line
  (V2 `version2_175.xml`, Classic `version1_227.xml`).

## V2 history 2.014 to 2.169, by era

### 2.014 to 2.049 [pdf: changelog2 p21 to p27]
- 2.014 alternator control added; LSU 4.2/4.9 response faster. 2.015 CAN: 8 CAN analog inputs from PMU, 16 CAN switches
  in all, CAN switch board (8 switches + 2 analogs, ID 0x666), 3 momentary switches, EGT CAN IDs moved to 0x660 and
  0x661; CLT engine protection bug fixed. 2.016 CAN keyboard on PMU; temperature sensors added (gearbox oil, differential
  oil, power steering fluid, pre-intercooler); overrun fuel cut bug fixed (cut had always run above the resume RPM).
- 2.018 DBW PWM signal generation changed (less heat and noise); boost solenoid can be disabled by switch or analog.
  2.019 internal MAP usable as BARO while an external MAP is used; delayed device off by virtual output. 2.020 real
  time autotune replaces the "K" key autotune; sensor wizards. 2.021 idle DC correction by IAT. 2.022 DBW DC Ref table
  as function of target or throttle position. 2.023 Haldex gen 4 control; ignition outputs 4+5 pairable; VSS max
  500 km/h. 2.024 VVTi output invertible.
- 2.026 (05-01-2017) every pressure sensor became a 2-point 2D table with its own voltage axis; pressure sensor
  calibration must be corrected after upgrading from older firmware (retune). Differential control added (EVO 9/10,
  Haldex), differential oil pressure sensor.
- 2.027 all inputs and outputs nameable; switches 1 to 3 debounced. 2.030/2.031 user-defined CAN stream; CAN output for
  nitrous; switch usable as oil pressure input; 2.030 package was incomplete, 2.031 is the real one. 2.035 DBW CAN
  control fixed to ID 0x667; ALS uses pedal position instead of TPS; 1JZ/2JZ CAM#2 for faster sync. 2.036 BMW ITB
  control. 2.037 CLT boost scale; LSU 4.2/4.9 PID fixed inside firmware (no longer editable).
- 2.039 blending for launch tables; staged injection load forced to MAP in Alpha-N. 2.040 second fuel rail; staged
  injection on 2 outputs. 2.043 CAN analogs and switches usable in virtual/parametric outputs. 2.046 idle valve type
  "None" disables idle control; soft rev limiter hysteresis min 1; differential tables 6x6 to 8x5. 2.047 imperial units;
  brake switch added; DBW characteristic as TPS/MAP function (experimental); gear cut switch behaviour changed
  (inverted state, once per switch press). 2.048 FlexFuel input usable as VSS (Hall only); GPS speed channel. 2.049 fuel
  cut option and ignition retard rate for ALS.

### 2.050 to 2.099 [pdf: changelog2 p13 to p21]
- 2.052 overboost protection added; ethanol-based RPM limit; modified table cells marked. 2.053 EGT alarm for ALS and
  LC; knock sensing can be disabled during gear cut. 2.055 ignition trim by analog input (2D table); external fuel
  temperature sensor besides flex fuel; GPS speed to VSS. 2.056 overrun fuel resume enrichment. 2.057 knock noise table
  3D. 2.059 paddle shift strategy; debounced switch inputs. 2.064 OBD2; EMU serial protocol faster; ethanol content for
  parametric outputs; launch "time to activate".
- 2.068 (10-03-2018) lambda tables now 8x10 with separate bins (check lambda tables after upgrade); log file format
  changed, `.emublog` from 2.068 cannot be loaded in earlier clients; traction control on wheel speeds; warmup tables 3D;
  lambda PID changed (less filtering); EGO transient delay range 255 to 2000 ms; idle afterstart DC scale table.
- 2.071 gear calculation rewritten (tolerance is now a percentage of the ratio to the next gear), gear detection delay;
  boost can be cut on knock. 2.074 PPS plausibility (both pots sum 5 V); max RPM limit for all strategies 16000.
  2.075 boost min RPM now a parameter (was fixed at 400); start delay for start/stop strategy.
- 2.080 engine state transitions changed: once Running, the state never returns to Afterstart or Cranking, even if RPM
  drops under the cranking threshold; "Clamp DBW pos. when exit idle" option. 2.081 gear cut with load cell: logic of
  cut and blip levels changed; idle stepper can stay powered above target MAP; PWM table X axis choices extended;
  VTEC activation RPM independent parameter. 2.085 PWM #2 table with own axes; PWM-controlled radiator fan; delay on all
  parametric outputs. 2.086 RPM limit raised to 20000; spark can be disabled during start delay. 2.088 EWG control
  strategy. 2.089 virtual TPS (switch in place of a TPS). 2.096 afterstart ignition lock; gear cut blip minimum RPM;
  per-injector, ethanol, overboost and overrun fuel cuts now also set the Fuel Cut log channel.
- 2.099 new WBO Ri algorithm and PID; parameter "Enable WBO when no RPM" removed (2.101 replaces it with heater
  strategies Conservative heat up, Fast heat up, Always active); parametric outputs can act as virtual outputs.

### 2.101 to 2.129 [pdf: changelog2 p7 to p12]
- 2.101 channel "Lambda error mult." (lambda / lambda target) for VE correction; CAM sync tooth window parameters
  (min/max tooth, high compression engines). 2.104 fuel cut probability shown as 0 to 100 % (was 0 to 255); torque
  and power channels. 2.107 engine start blocked when DSG not in P/N or brake not pressed; boost target after scaling
  cannot be below 100 kPa MAP; boost PID resets when inactive. 2.109 calibration comparator, new 3D tables.
- 2.110 EWG base DC table Y axis from kPa to bar; engine protection flags channel. 2.111 plug-in ECU (PNP) support with
  internal MAP calibratable by MAP Cal. table; DWB characteristic blending. 2.113 DBW auto calibration. 2.115 support
  for synchronising 2 engines removed. 2.116 Idle DC Ref table became 3D (CLT and RPM target); cruise control; oil
  metering pump. 2.119 EMU Classic serial stream compatibility option. 2.121 Idle DC Ref CLT scale and AC max CLT up to
  250 C; spare ignition outputs usable as fuel pump, coolant fan and check engine outputs (low side with coils without
  amplifier, 9 V high side up to 80 mA with amplified coils). 2.122 CAM-based missing tooth (tooth count = half of
  wheel, 24-1 gives 12).
- 2.123 alternator control may use PWM#2; RaceChrono support removed; gear cut delay also delays ignition retard.
  2.124 Custom fuel correction and custom ignition correction tables replace the TPS/MAP fuel and ignition correction
  tables (old tables must be rewritten by hand); a CAM missing tooth decoder bug fix changes engine phase, so the
  ignition output offset must be changed by 2 (4 cyl), 3 (6 cyl) or 4 (8 cyl). 2.128 oil metering pump can drive DC
  motors; second speed limit; fixed a bug that clamped negative custom fuel and ignition correction values to 0 on project
  load. 2.129 equal min and max in the CAM sync
  tooth window forces that primary tooth during cranking (starting high compression engines).

### 2.131 to 2.160 [pdf: changelog2 p2 to p6]
- 2.131 DSG torque table 12x10, DSG VE torque model removed; DSG blip changes through 2.134, 2.135, 2.150 (new DSG
  strategy). 2.135 log appending; cranking gap detection scale up to 250 %. 2.137 spark precision at high RPM; DBW
  autocalibration kP limited to +/-35 %; nitrous load max 700 kPa; soft rev limiter spark cut can be 0 %. 2.138 PWM fan
  disables with no RPM. 2.139 EGO correction suspended during flat shift and any spark or fuel cut. 2.140 any spark cut
  disables knock sensing for the "spark cut delay" time. 2.143 DBW output DC limit (protect small throttles).
- 2.150 WBO precision improved; for LSU 4.9 a 150 kOhm resistor between +5 V and the WBO VS pin is "strongly
  recommended". 2.152 launch control X axis TPS or MAP. 2.153 setting "Increase precision for high RPM" (primary
  trigger): recommended for new tunes, advances spark about 1 degree per 6000 RPM, so check knock on old tunes; pattern
  fuel cut replaces random fuel cut; pattern spark cut added (Ignition / General options); soft rev limiter can use
  pattern fuel cut; pattern fuel cut for launch; nitrous deactivation input; tacho multiplier up to 50; two WBO2CAN modules
  as Lambda1 and Lambda2.
- 2.154 WBO Ri/Vs measurement changed; EWG analog input invert; knock gear-cut delay works above 255 ms. 2.155 ignition
  outputs in parametric outputs; with the engine not running the DBW target comes from the characteristic table. 2.156 ignition
  outputs in PWM #1/#2 tables; fuel usage filtering. 2.157 nitrous activation TPS can be 0. 2.159 DBW throttle speed
  limit parameter (vendor suggests 800 to 900 %/s); auto tune PID less aggressive. 2.160 alternative function (spark
  and fuel cut %) on both PWM outputs.

### 2.162 to 2.169 [pdf: changelog2 p1, p2]
- 2.162 (03-03-2023) EGO correction replaced by the Short term trim strategy: closed loop must be set up again, old
  projects incompatible; narrow band lambda sensors no longer supported; LSU 4.2/4.9 precision improved; DSG torque
  reduction ignition now a 3D table; AFR in log can go below 10; airflow (g/s) channels for the lambda delay table.
  2.162B detects V3 firmware and offers the downgrade.
- 2.163 short term trim: P and I scaling by airflow, a max lambda above which it switches off, PID debug, disabled
  during DSG shifting; airflow estimation for Alpha-N; EMU CAN stream TPS field: with DBW it sends the PPS position
  (mechanical throttle unchanged); "Enable CAM sync tooth window" gets three modes (Sync only during cranking, Sync
  always, Sync always skip 2nd gap); parametric outputs on all function activation inputs; trigger angle validated
  (not above 720 / cylinders); multitooth trigger may sync after start.
- 2.164 parametric output cycling time up to 2000 s; short term trim active as parametric variable; prime pulse runs when
  ignition returns during delayed off. 2.165 DSG: no brake pedal needed for start in P; VW cruise buttons to CAN_SW9 to
  CAN_SW11 (2.164 had CAN_SW1 to CAN_SW3). 2.166 custom fuel correction table minimum 0 % (was 25 %); fuel level in
  parametric outputs. 2.167 clutch or brake switch allows engine start while cruise control is active.
  2.168 and 2.169 add Skiido Mach Z CAN streams only.

## V2 definition steps 2_161 to 2_175 (from `version2_NNN.xml`)

Variable, table and paramlist differences between consecutive files; they confirm the change log up to 2.169 and fill
the gap to the 2.175 client [client2: XML/Project/version2_175.xml].
- 2_162: 18 `ego*` variables (`egoEnableControl`, `egoIntegralLimitPlus`, `egoNBORefTarget`...) and tables `egoKiTable`,
  `egoKpTable`, `egoUpdateIntervalTable` removed; 14 added (`shortTermEnable`, `shortTermMinRPM`, `shortTermLeanLimit`,
  `lambdaTrimKP`, `lambdaTrimKI`...) with tables `airflowBins4`, `lambdaDelay`, `dsgTorqueReductionIgn`; `pidDebug`
  option 4 "egoFeedback" became "shortTrim" [def2: shortTermEnable, lambdaTrimKP, lambdaDelay; enum2: pidDebug].
- 2_163: `shortTermMaxLambda` and tables `shortTrimKPScale`, `shortTrimKIScale` added; `ignSyncCrankWithCam` from a
  bool to a 3-bit list `ignCkpCamSync` (Disable 0, Sync only during cranking 1, Sync always 2, Sync always, skip 2nd
  gap 3), so a raw 1 keeps its meaning; `po1VariableValue1` .. `po8VariableValue2` min -40 to -20000; `alsTPSArming`
  min 5 to 0; `alsRPMArming` min 1000 to 500; `tpsLCBins` max 100 to 800; `dsgSportCutMinRPM` unit % to RPM [def2:
  shortTermMaxLambda, ignSyncCrankWithCam, po1VariableValue1, alsRPMArming, dsgSportCutMinRPM; enum2: ignCkpCamSync].
- 2_164: `po1OnTime` .. `po4OffTime` max 3200 to 32000 [def2: po1OnTime]. 2_165: `dsgAllowStartWhenP` added [def2:
  dsgAllowStartWhenP]. 2_166: `customFuelCorrection` min 25 to 0 [def2: customFuelCorrection].
- Mach Z (`machZType`): 2_167 field 2 to 3 bits, option 3 "900R, Year 2024 "; 2_168 option 3 renamed "900R, year 2024,
  standard dash", option 4 added; 2_169 option 4 text corrected, option 5 "900R, year 2024, premium dash, air ride";
  2_170 option 6 "900R, year 2025, premium dash, smart shocks"; 2_171 option 7 "900R, year 2024, premium dash, no smart
  shocks"; 2_173 field 3 to 4 bits, option 12 "900 premium dash, air ride" [def2: machZType; enum2: machZType].
- 2_170: `wboAFRAt0V` and `wboAFRAt5V` min 10 to 0 [def2: wboAFRAt0V]. 2_172: `dsgUseCombinedLoad` and four
  `dsgCombinedLoad*` tables added (also in V3 from 3_040) [def2: dsgUseCombinedLoad].
- 2_175: `mavericProductionYear` 2 to 3 bits with option 4 "2021 Max"; `canBUSDash` option 53 renamed from "Subaru STI "
  to "Subaru GH" [def2: mavericProductionYear; enum2: mavericProductionYear, canBUSDash].
- 2_174 is the only V2 definition in the V3 client, in a folder `V2` [client: XML/Project/V2/version2_174.xml]; that
  the importer reads it is inferred from the folder, not documented. 2_175 differs from it only in the 2_175 step above.
  A 2.175 project with Maverick option 4 does not fit 2_174's 2-bit field; how the importer handles it is not
  documented (test: import such a project and compare, [migration-v2-v3.md](migration-v2-v3.md) section 3).

## Classic history 1.000 to 1.227, by era

Dates exist only for 1.222 (03.11.2022), 1.223 (14.06.2023), 1.224 (13.10.2023), 1.225 (01.03.2024), 1.226 (02.03.2025),
1.227 (14.03.2026) [pdf: changelog1 p1]. 1.223 and 1.224 both list the ALS pedal change.

### 0.999 to 1.061 [pdf: changelog1 p16 to p24]
- 1.000: CLT range to 250 C; boost target may be below 100 kPa. 1.001 3D TPS vs MAP VE and ignition correction tables;
  Alpha-N with MAP-based ignition; acceleration enrichment limit 250, sustain rate 95 %. 1.003 boost closed loop fixed;
  boost PID scaling removed, so old boost PID parameters are not compatible (retune). 1.005 idle 3-wire PWM improved,
  DC Ref table may need retuning; reverse option on all idle valve types. 1.007 VVT tables 8x8 to 12x12, second VVT
  table, TPS-vs-MAP correction 8x8 to 12x12, MAP digital filter. 1.008 DBW first release. 1.010 VTEC and dual table sets.
  1.012 DBW characteristic table. 1.014 ALS. 1.015 ignition cut idle control; injector fired twice per cycle for wasted
  spark. 1.019 VE, IGN, AFR and BOOST tables 16x20; oil pressure cut.
- 1.020 new TPS parameters for values under min and over max voltage; with inverted min/max TPS the defaults must be
  changed. 1.021 idle afterstart increase max 800; ASE and warmup table max 255 %; DBW opening characteristic became a 3D
  table (TPS, RPM) and the DBW position limit vs RPM was removed; double warmup and ASE tables for FlexFuel. 1.023 CAN
  module support; per-cylinder injection trim; idle PWM max frequency 500 Hz. 1.024 cranking gap detection scale.
  1.025 flat shift fixed-time cut. 1.032 gear detection from gearbox voltage; gear cut. 1.034 traction control; 1.036
  traction control X axis TPS (not load). 1.043 boost solenoid DC 0 (not min DC) under the inactive pressure. 1.050 TPS/MAP
  fuel correction values up to 255 % (was 200 %); DBW wizard; 1.053 ignition lock options. 1.055 CAN module analog
  inputs. 1.061 data logging 20 Hz (was 10 Hz).

### 1.062 to 1.170 [pdf: changelog1 p5 to p16]
- 1.063 electronic throttle position usable as TPS; Nissan trigger decoder changed (check ignition timing). 1.066 MAP
  filter power table by RPM; spike filter for CAM#1 removed. 1.068 knock sensor input dynamic range changed: noise table
  prepared on earlier versions should be lowered about 0.22 V; ignition event trim to +/-15 degrees. 1.070 rolling
  antilag; VSS frequency divider. 1.104 ignition outputs inactive after power-up. 1.110 advanced fueling mode, charge
  air temperature table, AC clutch strategy. 1.111 staged injection.
  1.113 virtual outputs 1 and 2. 1.114 acceleration enrichment strategy improved (retune may be needed). 1.115 charge
  temperature bug (negative charge temperature gave wrong fuel dose): versions 1.110 to 1.113 must be upgraded to
  1.115 [pdf: changelog1 p12].
- 1.118 two ALS table sets, deceleration enrichment. 1.126 timers; MAP/RPM correction; Alpha-N AFR target can be MAP
  based. 1.134 external MAP range to 800 kPa; boost DC Ref table can use MAP/RPM. 1.137 lambda range extended from
  0.7 to 1.7 to 0.6 to 2.0; ignition output pair 3+6; cranking ignition output table. 1.138 idle VE DC correction table
  became 3D (DC/RPM). 1.141 analog input switch thresholds changed: On above 3.66 V (was 3.9 V), Off below 1.22 V (was
  0.96 V). 1.143 launch control strategy modified. 1.145 stepper outputs initialise high (+12 V) at start-up instead of
  ground; launch control "needs reconfiguration". 1.151 MAP sensor characteristic may use a MAP cal table; WBO PID
  defaults changed. 1.157 primary trigger input delay. 1.161 logging level for password-protected devices (some
  channels, among them ignition angle, injector PW and VE, are then neither logged nor sent). 1.162 injection angle
  control with a 3D table; ignition output offset applied to the injection phase; 1.165 DBW characteristic tables
  enlarged by 2 RPM rows; 1.166 ethanol content in the CAN stream.

### 1.171 to 1.227 [pdf: changelog1 p1 to p5]
- 1.176 LSU 4.2 measurement precision "increased by 0.015 lambda" (vendor wording). 1.182 boost DC as DBW target. 1.185 CAN output for
  fuel pump, AC clutch, coolant fan, parametric outputs. 1.189 imperial units. 1.200 modified cell marks; MAP sensor
  trigger for idle. 1.207 idle afterstart DC scale table; activation delay for idle PID and ignition control. 1.208
  knock boost correction. 1.209 scatter plots, VTEC activation over RPM. 1.212 CAN switch board 0x666. 1.216 CAM-based
  missing tooth. 1.218 custom fuel correction table; "Sync without cam sync" new modes (as soon as CAM decoded, or at first
  fuel cut).
- 1.219 any spark cut disables EGO correction for the transient delay time and knock sensing for the spark cut delay.
  1.221 pattern spark cut and pattern fuel cut, soft rev limiter pattern option. 1.222 per-cylinder fuel cut in launch
  control; Subaru EZ30 trigger; fuel cut percent in the log corrected. 1.223 negative channel values over the BT module fixed.
  1.223/1.224 ALS uses pedal position instead of TPS; AC max CLT range increased (the log line leaves the number out).
  1.225 max RPM limits set to 18000 in all functions and tables; idle PWM control bug fixed. 1.226 CAM toothed wheel
  with 2 missing teeth trigger; table set added to EMU CAN stream. 1.227 detection of Classic V3 firmware (for
  downgrade), bootloader detection, Bluetooth switches (EDL firmware 1.24 or newer plus eDash app), EDL firmware version
  channel.

## Classic definition steps 1_216 to 1_227 (from `version1_NNN.xml`)

[client1: XML/Project/version1_227.xml]
- 1_218 `fuelCustomCorrTrigger`, `fuelCustomCorrXAxisType`, `fuelCustomCorrYAxisType`, tables `customFXBins8`,
  `customFYBins8`, `customFuelCorrection` added [def1: customFuelCorrection]. 1_219 `ksSparkCutDelay` added [def1:
  ksSparkCutDelay]. 1_221 `ignitionCutType`, `lcCutType`, `softRevLimiterCutType` added (pattern cuts). 1_222 `lcCutPercent`
  replaced `lcSparkCutPercent` [def1: lcCutType, lcCutPercent].
- 1_223 `nitrousMinRPM`, `nitrousMaxRPM`, `nitrousReactRPM` max 12000 to 15000. 1_224 `acMaxCLT` storage ubyte to sword,
  max 125 to 300 (the change log text omits the new value). 1_225 RPM maxima 15000 to 18000 for `revLimit` (12000 to
  18000), the three nitrous RPMs, VTEC and per-injector cut RPMs and RPM axes (`rpmBins`, `rpmBins8`, `idleDCVERPM`, `lcRPMBoostBin`,
  `etcOpeningRPMBins`) [def1: acMaxCLT, revLimit, rpmBins].
- 1_217: `secTrigerEnableSyncWithoutCamsync` from a bool to the list `enableSyncWithoutCamsyncTypes` (Disable 0, Sync
  as soon as CAM is decoded 1, Sync at first fuel cut 2) [def1: secTrigerEnableSyncWithoutCamsync; enum1:
  enableSyncWithoutCamsyncTypes]. 1_216, 1_226, 1_227 change only paramlist options: primary trigger 30 and 32
  (CAM toothed wheel with missing tooth, with 2 missing teeth), extension port device 5 ("Ecumaster serial logger"
  became "Ecumaster logger EDL (EDL-1 firmware 1.25 or higher)"), BT SWITCH inputs 80 to 95 in the analog input lists
  [enum1: primTrigerType, extensionPortDevice, analogInputsAll]. 1_221 also adds primary trigger 31 (Suzuki 36-2-2),
  1_222 secondary trigger 24 (Subaru EZ30) [enum1: secTrigerType].

## Flaws to look for

- V2 project older than 2.162 with EGO feedback settings: those settings do not exist from 2.162 and the vendor says the
  closed loop must be set up again, so a converted project can have short term trim unset [pdf: changelog2 p2; def2:
  shortTermEnable]. The 2.175 help still has EGO feedback pages [help2: Fuelling_EGOFeedbackparameters.html]; they
  describe a strategy the 2_175 definition no longer has.
- V2 project older than 2.124 with TPS/MAP fuel or ignition correction tables in use: they were not converted
  to the custom correction tables [pdf: changelog2 p8]. V2 project older than 2.026 with pressure sensors: calibration
  scale changed [pdf: changelog2 p25]. V2 project older than 2.068: lambda table size/axes changed [pdf: changelog2 p19].
  The definitions put that step one number earlier: `lambdaTable` 16 x 20 to 8 x 10 and `warmupTbl` 1 to 4 rows at
  2_067 [client2: XML/Project/version2_066.xml, XML/Project/version2_067.xml]; decode with the file's own version.
- V2 engine that stopped firing or ran out of phase after an upgrade across 2.124: ignition output offset must be moved
  by 2 (4 cyl), 3 (6 cyl) or 4 (8 cyl) [pdf: changelog2 p8].
- V2 `customFuelCorrection` cells under 25 % in a project from 2.166 or later are legal; an older file cannot hold them [def2:
  customFuelCorrection].
- V2 `.emublog` from 2.068 or later opened in a client older than 2.068 fails [pdf: changelog2 p19]; not a data fault.
- V2 fuel cut probability channel: scale 0 to 255 before 2.104, 0 to 100 % from 2.104 [pdf: changelog2 p12]; compare
  it across firmware only with the right scale.
- Classic analog switch thresholds are 3.66 V on and 1.22 V off from 1.141; before that 3.9 V and 0.96 V [pdf: changelog1 p9].
- Classic project older than 1.003 with boost PID values, older than 1.145 with launch control settings, older than 1.068
  with a knock noise table: the vendor says retune (boost PID, launch control) or lower the noise table about 0.22 V [pdf: changelog1 p8, p15, p23].
- Classic firmware 1.110 to 1.113 with negative charge air temperature: wrong fuel dose, fixed in 1.115 [pdf: changelog1 p12].
- Dates in either change log are not a safe ordering of builds (see Scope).
