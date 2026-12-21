# EMU Black: fuel

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Fuel model and fueling type
- 2. Scaling: divider, offset, what 0 % and 100 % mean
- 3. Engine, injectors and dead time
- 4. Regulator, effective pressure, DFPR, fuel composition
- 5. VE and lambda target tables
- 6. Injector outputs, phase, angle, sequential or batch
- 7. Secondary injectors (staged)
- 8. Corrections
- 9. Per-cylinder trims
- 10. Flex fuel
- 11. Acceleration and deceleration enrichment
- 12. Fuel cut
- 13. Fuel pump
- 14. How the pieces combine
- V2 and Classic differences
- Flaws to look for

Scope: V3 client 3.061. Cranking, prime pulse, afterstart and warm-up: [fuel-start.md](fuel-start.md). Short term
trim, lambda guard, wideband: [lambda.md](lambda.md). Overrun strategy: [protection-overrun.md](protection-overrun.md). Table
switching: [functions.md](functions.md). Rev limiters: [ignition.md](ignition.md). Fuel pressure and flex fuel
sensor inputs: [sensors.md](sensors.md). Output pins: [outputs.md](outputs.md), [pinouts.md](pinouts.md).
`emublack_project.py explain <name>` prints a definition entry, `show` a project value.

## 1. Fuel model and fueling type

The help names the inputs, not a formula: air amount from VE, IAT and MAP, plus lambda target, ethanol content
(fixed or flex sensor), injector size, displacement, regulator type and pressure, and corrections; the result is
injector open time in ms [help: Fueling#Fueling]. **The V3 help gives no fuel equation.** The V2
help gives one (section V2 and Classic differences); many V3 strategies were rewritten and re-parameterized [pdf: migration p3],
so do not assume V2 terms hold.

`fuelingType`, Fueling type [menu: Fueling/General] [enum: fuelingType]:

| Value | Text | Help meaning |
| --- | --- | --- |
| 0 | Speed density | air from RPM and MAP; preferred |
| 1 | Alpha-N | load from throttle position and RPM |
| 2 | Alpha-N with MAP multiplication | Alpha-N with MAP as a multiplier on the fuel calculation |
| 3 | Alpha-N with MAP based ignition | Alpha-N fuel, MAP as ignition load |
| 4 | Alpha-N with MAP mult. and MAP based ignition | both of the above |

[help: Fueling#General] Default 0 [def: fuelingType]. Drop-down values are bounded by the list, not the `max`.
`alphaNUseMAPForAFR`, Use MAP for Lambda target (bool, default 0): lambda target load becomes MAP instead of TPS in
Alpha-N modes; grayed when Fueling type is 0 [def: alphaNUseMAPForAFR] [help: Fueling#General].
Charge temperature: `chargeTempTbl`, Charge temp. (section 8) blends IAT and CLT into the temperature used for
air density; IAT is already part of the model [help: Fueling#Corrections/Chargetemp_]
[help: Fueling#Corrections/IATusercorrection].

## 2. Scaling: divider, offset, what 0 % and 100 % mean

- Shown value = project value / `divider` [def: veTable]. Table `data` in a project: X index runs fastest, one row per
  Y bin: R32 VE rows rise left to right with MAP [maps: AUDIA3_R32_BUB_FW_3_057_V1].
- `offset="-100"` tables (most % corrections): project data and definition defaults are already in shown units;
  the base map stores Fuel TPS correction as `-32 -64` hex = -50, -100 % [maps: AUDIA3_R32_BUB_FW_3_057_V1]
  [def: TPSScaleTbl]. The offset is not applied again for display; `min`/`max` bound file value minus offset, so
  the shown range is min-100 to max-100 (TPSScaleTbl 0..100 gives -100..0 %; Warmup enrichment log gauge -100..155
  matches warmup 0..255) [logdef: Warmup] [def: warmupTbl].
- V3 convention: 0 % = no correction, 100 % = double, -100 % = no fuel, for corrections [pdf: migration p8]
  [help: Enginestart#Warmup/Warmup1]. Exceptions in this file: DFPR corr. (100 = none, section 4), Ethanol correction
  and Acc. enrichment (no offset, 0 = none), **Acc. async. enrich. (0 % = one full extra pulse, -100 % = none,
  section 11)**, Charge temp. (0 = IAT, 100 % = CLT), VE (absolute %), Staged inj. split (share, not correction).

## 3. Engine, injectors and dead time

| Display name (Fueling/General) | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Engine displacement | `engineDisplacement` | cc, 50-12000 | 2000 |
| Injectors size | `injectorsSize` | cc/min, 50-12000 | 240 |

[def: engineDisplacement, injectorsSize] [menu: Fueling/General]
Injectors size is the flow of one injector in cm³/min of gasoline at Base pressure [help: Fueling#General].

Injectors cal. (`injOpeningTimeTbl`, [menu: Fueling/Injectors]): dead time added to the pulse. 12 x 4, ubyte,
divider 32, ms, 0-5.0 ms; X `vbattVBins` battery voltage (divider 37, V; default 6 to 17 V in 1 V steps), Y
`effectiveFuelPressureBins` effective fuel pressure (kPa g, default 200, 300, 400, 500)
[def: injOpeningTimeTbl, vbattVBins, effectiveFuelPressureBins]. Dead time grows at lower voltage and higher
effective pressure [help: Fueling#Injectors/Injectorscal_]. The pressure axis is new in V3 [pdf: migration p9].
Default row 3.25 ms at 6 V to 0.47 ms at 17 V, same in all four pressure rows [def: injOpeningTimeTbl].

Injectors wizard ([menu: Fueling/Injectors/Injectors wizard]): pick a preset and it writes Injectors cal.
[help: Fueling#Injectors/Injectorswizard]. Presets: 127 `<injector>` entries, 12 values each; most names carry the
flow, many also the test pressure [client: XML/Sensors.xml]. The unit of the preset values is not documented. Number of cylinders
(`numCylinders`) is in [menu: Ignition/Firing order] ([ignition.md](ignition.md)).

## 4. Regulator, effective pressure, DFPR, fuel composition

| Display name (Fueling/General) | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Fuel pressure regualtor (sic) | `fuelRailType` | list below | 0 |
| Base pressure | `fuelRailBasepressure` | kPa g, 150-1000 | 350 |
| Fuel composition | `fuelComposition` | 0 Gasoline + ethanol, fixed content; 1 Gasoline + ethanol, flex fuel sensor | 0 |
| Ethanol content | `ethanolContentPercent` | %, divider 2, 0-100 % | raw 10 = 5 % |
| Enable baro correction | `enableBaro` | bool | 0 |

[def: fuelRailType, fuelRailBasepressure, fuelComposition, ethanolContentPercent, enableBaro]
[enum: fuelRailType, fuelComposition]. Ethanol content is grayed unless Fuel composition is 0 [menu: Fueling/General].

`fuelRailType` [enum: fuelRailType] [help: Fueling#General] [pdf: migration p9]:
- 0 MAP referenced: rail follows MAP 1:1, effective pressure = Base pressure.
- 1 MAP referenced + fuel pressure sensor: as 0; if measured pressure less MAP differs from Base pressure, the dose is
  corrected; the difference shows in Fuel pressure error.
- 2 Baro referenced: rail held at Base pressure; effective pressure changes with MAP and changes the dose.
- 3 Baro referenced + fuel pressure sensor: effective pressure from measured rail pressure and MAP.
- No sensor, or sensor status not OK: no sensor-based correction; effective pressure is then computed from Base
  pressure and MAP [help: Fueling#General].
- Base pressure is the rail pressure at an atmospheric pressure of 100 kPa (the help writes "100 kPa g"); unit
  kPa g [help: Fueling#General] [def: fuelRailBasepressure].

DFPR corr. (`fprDeltaCorrection`, [menu: Fueling/Corrections]): read-only, generated from rail type and base pressure
[help: Fueling#Corrections/DFPRcorr_]. 12 x 1, ubyte %, 25-250, **100 = no correction**, X `fprDelta` (kPa,
logdep effective fuel pressure) [def: fprDeltaCorrection, fprDelta]. The R32 map (base 300 kPa) holds 100 at 300 kPa,
150 at 133, 245 at 50, 74 at 550: all 12 cells = 100 x sqrt(base / effective pressure), rounded
[maps: AUDIA3_R32_BUB_FW_3_057_V1]; the default (base 350) fits too [def: fprDeltaCorrection]. Formula inferred, not
documented. Sensor setup (`fuelPressureInput`, Fuel pressure cal.): [sensors.md](sensors.md).

Ethanol correction (`ethanolFuelScale`): 11 x 1, ubyte, divider 4, %, 0-60 %, X `ethanol10Bins` 0-100 % ethanol in
10 % steps; default 0, 3.25, 6.5, 10.25, 14.5, 19, 23.75, 29.5, 35.5, 42.5, 50.25 %
[def: ethanolFuelScale, ethanol10Bins]. Ethanol comes from the flex sensor or from Ethanol content. The table is right for gasoline
0.723 g/cm³ and ethanol 0.789 g/cm³; other gasoline densities need edits (image ethanolContent.png)
[help: Fueling#Corrections/Ethanolcorrection]. [menu: Fueling/Corrections/Ethanol correction]. No offset: 0 = no
correction, as in the log channel [help: Fueling#Corrections].

## 5. VE and lambda target tables

| Table [menu: Fueling/Fuel tables] | Symbol | Size, storage | Shown | X | Y |
| --- | --- | --- | --- | --- | --- |
| VE table 1 | `veTable` | 16 x 20, u12, /10 | 0-400.0 %, default 40.0 | `mapBins` 16 | `rpmBins` 20 |
| VE table 2 | `veTable2` | 16 x 20, u12, /10 | same | `mapBins` (shared) | `rpmBins2` (own) |
| Lambda trgt. 1 | `lambdaTable` | 8 x 10, ubyte, /100 | 0.50-2.00 λ, default 1.00 | `mapBinsL8` 8 | `rpmBins10` 10 |
| Lambda trgt. 2 | `lambdaTable2` | 8 x 10, ubyte, /100 | same | `mapBinsL8` | `rpmBins10` |

[def: veTable, veTable2, lambdaTable, lambdaTable2, mapBins, rpmBins, rpmBins2, mapBinsL8, rpmBins10]
- VE is absolute: the share of theoretical cylinder fill [help: Fueling#Fueltables]. What 100 % refers to (pressure
  and temperature) is not documented in V3; V2 states 100 kPa and 21 °C (section V2 and Classic differences).
- X axes: help lists TPS, MAP sensor load or MAP sensor as possible X axes [help: Fueling#Fueltables/VEtable1]
  [help: Fueling#Fueltables/Lambdatrgt_1]. `mapBins` defaults 20-290 kPa, 0-600 allowed [def: mapBins]. Which
  Fueling type puts TPS on the axis is not stated in V3; the V2 help says VE(tps,rpm) for Alpha-N
  [help2: Fuelling_General.html].
- Lambda target is part of the fuel model: changing it changes the dose directly, with or without short term trim
  [help: Fueling#Fueltables/Lambdatrgt_1]. Tune order: lambda target first, then VE until lambda = target
  [help: Fueling#Fueltables]. While cranking the target comes from a parameter ([fuel-start.md](fuel-start.md)).
- Autotune ([menu: Fueling/Autotune]): proposes VE from a log; filters RPM/TPS/MAP, transient delay, VE table choice;
  Apply 100 % (S) copies, Apply 50 % (Alt+S) averages [help: Fueling#Autotune] [pdf: guide3 p31, p32].
- Table 1/2 selection or flex blend: Switch VE tables, Switch Lambda tables (`tblsVE`, `tblsLambda`: None, VTEC,
  Flex Fuel, switches, functions) [enum: switchesTblFF]; details in [functions.md](functions.md). FF VE blend:
  Final VE = VE1 x Blending% + VE2 x (100 % - Blending%) [help: Tablesswitching#FFVEblend].

## 6. Injector outputs, phase, angle, sequential or batch

[menu: Fueling/Injectors/Injectors phase] [help: Fueling#Injectors/Injectorsphase]
- Cylinder 1..8 (`injCyl1`..`injCyl8`): output per cylinder: 0 None, 1-6 Injector 1-6, 7 Injector 7 (Aux 1),
  8 Injector 8 (Aux 2) [enum: injectorIdx]. Firing order lives in ignition ([ignition.md](ignition.md))
  [pdf: migration p8, p9]. Aux 1/Aux 2 have no flyback circuit [help: Fueling#Injectors/Injectorsphase].
- Injection angle control (`injAngleCtrl`, default 0) [enum: injAngleCtrl]: 0 Start at ignition event (starts N°
  BTDC, N = primary Trigger angle); 1 End of injection (table): closes at the table angle; 2 Start of injection
  (table): opens at it. 1 and 2 work only fully sequential, with cam sync [help: Fueling#Injectors/Injectorsphase].
- Squirt twice per cycle (`fireInjectorTwicePerCycle`, default 0): two injections per cylinder per cycle, for running
  without cam sync [help: Fueling#Injectors/Injectorsphase]. No other batch/sequential selector [menu: Fueling/Injectors].
  The Scope shows injection start, duration and end angle per cylinder [pdf: guide3 p56].
- Injection angle (`injectionAngle`): 8 x 8, word, °, 0-1440, default 400; X `mapBins8B` MAP (TPS also offered),
  Y `rpmBins8B` [def: injectionAngle] [help: Fueling#Injectors/Injectionangle]. Degrees BTDC on compression;
  800 = 80, 0 = 720 (range doubled for a smooth wrap) [help: Fueling#Injectors/Injectionangle].

## 7. Secondary injectors (staged)

[menu: Fueling/Secondary injectors/Parameters] [help: Fueling#Secondaryinjectors/Parameters]

| Display name | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Type | `secInjType` | 0 Disable, 1 Staged injection | (none given) |
| Injectors size per output | `secInjInjectorsSize` | cc/min at Base pressure, 60-10000 | 240 |
| Num secondary injectors | `secInjNumInjectors` | 1-8 | 4 |
| Minimum MAP / TPS / RPM | `secInjMinMAP`, `secInjMinTPS`, `secInjMinRPM` | kPa 0-800 / % 0-90 / RPM 200-15000 | 10 / 30 / 1000 |
| Minimum inj. time | `secInjMinInjTime` | ms, divider 32, 0.5-4.0 | raw 32 = 1.0 ms |
| Bank 1, Bank 2 | `secInjBank1`, `secInjBank2` | output, `injectorIdx` list | |

[def: secInjType, secInjInjectorsSize, secInjNumInjectors, secInjMinMAP, secInjMinTPS, secInjMinRPM]
[def: secInjMinInjTime] [enum: secondInjectionType]
- Secondaries fire on two outputs, together, twice per cycle (PW half of a once-per-cycle dose); same rail pressure
  as primaries; up to four injectors > 12 Ohm per output [help: Fueling#Secondaryinjectors].
- Staged inj. split (`stagedInjSplit`): 12 x 12, divider 2, 0-100 %; X `mapBins8` (TPS also offered), Y `rpmBins8`.
  0 % = all fuel from primaries, 100 % = all from secondaries; split is 0 % until MAP, TPS and RPM minimums are met
  [def: stagedInjSplit] [help: Fueling#Secondaryinjectors/Stagedinj_split].
- Second injectors cal. (`stagedInjectorsCal`): 12 x 1 over battery voltage only, /32 ms [def: stagedInjectorsCal].

## 8. Corrections

Each correction can act on the dose or on the lambda target. With short term trim on, change the lambda target:
a dose correction is trimmed back out [help: Fueling#Corrections]. "Modify" lists: 0 Lambda target, 1 Injectors PW
[enum: fuelCorrectionModify]; **default 0 (Lambda target)** for Custom corr. 1-3 and IAT user corr. modify
[def: customFuelCorrectionModify, customIATCorrectionModify]. How a % acts on the lambda target is not documented.

| Table [menu: Fueling/Corrections] | Symbol | Size | Shown range | X axis (default bins) |
| --- | --- | --- | --- | --- |
| Barometric corr. | `baroCorrection` | 8 x 1, offset -100 | -50..+100 % | `baroBins` 50-120 kPa |
| IAT user correction | `fuelIATCorr` | 16 x 1, offset -100 | -50..+100 % | `iatBins` -40..110 °C |
| EGT corr | `egtFuelCorrection` | 8 x 1, offset -100 | -50..+100 % | `egtBins` 400-1100 °C |
| Fuel temp. corr. | `fuelTempCorr` | 9 x 1, offset -100 | -100..+100 % | `fuelTempBin` -40..120 °C |
| DFPR corr. | `fprDeltaCorrection` | 12 x 1, read-only | 25-250 %, 100 = none | `fprDelta` kPa |
| Charge temp. | `chargeTempTbl` | 8 x 12, /2 | 0 = IAT, 100 % = CLT | `mapBinsAirCharge` kPa or TPS; Y `rpmBins8` |
| Custom corr. 1-3 | `customFuelCorrection`..`3` | 8 x 8, offset -100 | -75..+155 % | selectable X and Y |

[def: baroCorrection, fuelIATCorr, egtFuelCorrection, fuelTempCorr, chargeTempTbl, customFuelCorrection] [help: Fueling]
- Barometric: only with Enable baro correction and a configured baro sensor [help: Fueling#General]
  [help: Fueling#Corrections/Barometriccorr_]. IAT user correction is extra: IAT is already in the air density model
  [help: Fueling#Corrections/IATusercorrection].
- EGT correction ([menu: Fueling/Corrections/EGT correction]): Enable correction (`enableEGTCorrection`), Cylinder 1-8
  probe (`cyl1EGTProbe`..): EGT 1, EGT 2, CAN EGT 1..8 [enum: cylEGTProbe]. Per-cylinder dose correction
  [help: Fueling#Corrections/EGTcorrection].
- Fuel temp. corr.: X is flex sensor fuel temperature [help: Fueling#Corrections/Fueltemp_corr_]. Custom corr. ([menu: Fueling/Corrections/General]): X and Y axis per table from `pwm2AxisType` (MAP, TPS, CLT, IAT,
  analog and CAN analog inputs, RPM, VSS, Baro, Boost, Ethanol content, EGT, TPS rate, rotary switches, Secondary inj.
  split, temperatures, pressures, Injectors DC, Idle target, timers...) [enum: pwm2AxisType]; default X 1 (TPS),
  Y 0 (MAP). Condition: 0 Disable, 99 Always active, 1-12 Fn 1-12 [enum: fuelCorrTrigger]; default 0 Disable
  [def: fuelCustomCorrXAxisType, fuelCustomCorrYAxisType, fuelCustomCorrTrigger].
- Nitrous corr. modify (`customNitrousCorrectionModify`): in the help [help: Fueling#Corrections/General], but no
  such symbol in the 3.061 definition (stale help); see [nitrous.md](nitrous.md).

## 9. Per-cylinder trims

[menu: Fueling/Cylinders trim] [help: Fueling#Cylinderstrim]
- Trim: Cylinder 1-8 trim (`fuelTrim1`..`8`): sbyte %, -50..+50, default 0; positive adds fuel
  [def: fuelTrim1] [help: Fueling#Cylinderstrim/Trim].
- Fuel trim 1-4 (`fuelTrim1Table`..`4`): 5 x 5, sbyte %, -50..+50; X `fuelTrimLoad` (unit "MAP"), Y `fuelTrimRPM`
  1000-8000 [def: fuelTrim1Table, fuelTrimLoad, fuelTrimRPM].
- Trim tables assignemet (sic): Cylinder 1-8 (`fuelCyl1TrimTableIdx`..): 0 Do not use corr. table, 1-4 Uset fuel
  trim N table (sic) [enum: fuelCylTrimTableIdx]. The table value is summed with the fixed trim
  [help: Fueling#Cylinderstrim/Trimtablesassignemet]. Added in 3.045 [def: fuelCyl1TrimTableIdx].

## 10. Flex fuel

[menu: Fueling/Flex fuel/Parameters] [help: Fueling#Flexfuel] [help: Fueling#Flexfuel/Parameters]

| Display name | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Enable FlexFuel | `ffEnableFFSensor` | bool | 0 |
| Max TPS to read sensor | `ffMaxTPS` | %, divider 2, 10-100 | raw 180 = 90 % |
| Fail safe ethanol content | `ffEthanolContentIfError` | %, divider 2, 0-100 | 0 |
| Enable custom cal. | `ffEnableCustomCal` | bool | 0 |

[def: ffEnableFFSensor, ffMaxTPS, ffEthanolContentIfError, ffEnableCustomCal]
- Valid sensor frequency 50-150 Hz; outside it the fail-safe content is used. Ethanol is read only below Max TPS.
  Fuel temperature comes from the sensor's 1-5 ms pulse when the temperature input is set to the flex sensor
  [help: Fueling#Flexfuel]. Fuel composition must be 1 for the sensor value to feed the fuel model
  [help: Fueling#General].
- Custom cal. (`flexFuelSensorCal`): 6 x 1, /2, ethanol % over `flexFuelSensorBins` 50-150 Hz; default 0-100 % in
  20 % steps [def: flexFuelSensorCal, flexFuelSensorBins]. FF status: 0 Disabled, 1 OK, 2 Sensor error,
  3 Connection error [enum: FFStatus] [help: Fueling#Flexfuel].
- Blending of VE, lambda, ignition, cranking, ASE and warm-up tables by ethanol: [functions.md](functions.md); blend
  tables default 100 % (table 1) at 0 % ethanol to 0 % (table 2) at 90 % [def: tblsVEBlend, flexFuelEthanolContentBins].

## 11. Acceleration and deceleration enrichment

[menu: Fueling/Acceleration/Parameters] [help: Fueling#Acceleration] [help: Fueling#Acceleration/Parameters]

| Display name | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| Acc. enrichment type | `accEnrichType` | 0 Disable, 1 TPS based (recommended), 2 MAP based | 0 |
| Acc. TPS threshold | `accThrottleThreshold` | %/s, 1-1500 | 20 |
| Acc. MAP threshold | `accMAPThreshold` | kPa/s, 1-1500 | 20 |
| Hold cycles | `accHoldCycles` | cycles, 0-5 | 1 |
| Decay rate | `accDecayRate` | %/cycle, 5-95 | 20 |
| Corr. X axis / Corr. Y axis | `accEnrichCorXAxisT` / `accEnrichCorYAxisT` | 0 TPS, 1 MAP / 0 RPM, 1 TPS rate | 0 / 0 |
| Enable async. enrichment | `accEnableAsync` | bool | 0 |
| Async. max RPM | `accAsyncMaxRPM` | RPM, 500-10000 | 3000 |
| Async. min TPS rate | `accAsyncMinTPSRate` | %/s, 0-2000 | 100 |
| Async. hold off cycles | `accAsyncHoldOffCycles` | cycles, 2-10 | 5 |

[def: accEnrichType, accThrottleThreshold, accMAPThreshold, accHoldCycles, accDecayRate]
[def: accAsyncMaxRPM, accAsyncMinTPSRate, accAsyncHoldOffCycles]
[enum: accEnrichType, accEnrichCorXAxisType, accEnrichCorYAxisType]
- **Off by default** (type 0) [def: accEnrichType]. Synchronous: % added to injection time, held for Hold cycles,
  then reduced by Decay rate each cycle (60 % = 60 % less per cycle) [help: Fueling#Acceleration/Parameters].
- Asynchronous: above Async. min TPS rate all injectors fire an extra pulse = current PW scaled by Acc. async.
  enrich.; not above Async. max RPM; not again within hold-off cycles; per the help also not while synchronous
  enrichment is above 0 % [help: Fueling#Acceleration/Parameters].
- Deceleration is the negative half of the same table (negative TPS rate rows) [help: Fueling#Acceleration].
  Keep the TPS rate update interval short ([sensors.md](sensors.md)) [help: Fueling#Acceleration].

| Table | Symbol | Size, shown range | X | Y |
| --- | --- | --- | --- | --- |
| Acc. enrichment | `accEnrichment` | 6 x 9, sword, -100..500 %, + rich | `accEnrichRPMBins` RPM | TPS rate -750..1250 %/s |
| Acc. async. enrich. | `accEnrichmentAsync` | 4 x 5, -100..500 %, default -100 | RPM 750-3000 | TPS rate 250-1250 %/s |
| Enrichment correction | `accEnrichCustomCorr` | 5 x 5, offset -100, -100..+100 % | TPS or MAP | RPM or TPS rate |
| Acc. CLT correction | `accCLTFactor` | 16 x 1, u12, offset -100, -100..+250 % | `cltBins` °C | |
| Async acc. CLT correction | `accAsyncCLTFactor` | 16 x 1, offset -100, -100..+150 % | `cltBins` °C | |

[def: accEnrichment, accEnrichmentAsync, accEnrichCustomCorr, accCLTFactor, accAsyncCLTFactor, tpsRateBins]
[help: Fueling#Acceleration/Acc_enrichment] [help: Fueling#Acceleration/Enrichmentcorrection]
- Async table: 0 % = one current PW, -100 % = no extra pulse, 100 % = twice the PW
  [help: Fueling#Acceleration/Acc_async_enrich_]. Default -100 everywhere: async does nothing until edited.
- Acc. enrichment correction channel = total of Enrichment correction and Acc. CLT correction
  [help: Fueling#Acceleration]; how it scales the table value is not documented.

## 12. Fuel cut

[menu: Fueling/Fuel cut] [help: Fueling#Fuelcut]

| Display name | Symbol | Unit, range | Default |
| --- | --- | --- | --- |
| RPM Limit | `rpmLimit` | rpm, 1500-20000 | 6000 |
| Fuel cut above pressure | `fuelCutAbovePressure` | kPa (MAP, absolute), 1-700 | 400 |
| Fuel cut above pressure delay | `fuelCutAbovePressureDelay` | ms, 0-5000 | 0 |

[def: rpmLimit, fuelCutAbovePressure, fuelCutAbovePressureDelay]. MAP is absolute; boost is relative
[pdf: migration p10].
- Injectors off above RPM Limit, or when MAP stays above the pressure for the delay [help: Fueling#Fuelcut].
- **The help files contradict each other on the order.** Fuel cut help: control RPM with the rev limiter
  ([ignition.md](ignition.md)) and set RPM Limit lower than it [help: Fueling#Fuelcut]. Rev limiters help: RPM Limit
  is the primary over-rev guard (full fuel cut), rev limiters go below it [help: Ignition#Revlimiters]. Only the
  second order lets the limiter act first; check the log (Fuel cut source 2, Cut over RPM = RPM Limit [help: MiscElements#log_Fuelcutsource],
  [fuel-log-channels.md](fuel-log-channels.md) section 1).
- Overrun fuel cut: [protection-overrun.md](protection-overrun.md). Start/stop, limiters, TC and others also cut fuel; the cause is in
  Fuel cut source 1/2 ([fuel-log-channels.md](fuel-log-channels.md) section 1).

## 13. Fuel pump

[menu: Outputs/Fuel pump/Parameters] [help: Outputs#Fuelpump] [help: Outputs#Fuelpump/Parameters]
- Control type (`fuelPumpControlType`): 0 On / Off, 1 BMW E9x EKP CAN [def: fuelPumpControlType]. EKP: duty from
  EKP pump DC (`fuelPumpDC`, 5 x 1, 10-100, default 100) over estimated airflow g/s; module on the EMU CAN bus; Output
  None [def: fuelPumpDC, fuelPumpAirflowBins] [help: Outputs#Fuelpump/EKPpumpDC]. Added in 3.056
  [def: fuelPumpControlType].
- After start activity (`fuelPumpASActivity`): s, divider 10, 0-10.0, default raw 2 = 0.2 s: run time at key-on;
  the pump restarts on RPM and stops when the engine stops [def: fuelPumpASActivity] [help: Outputs#Fuelpump].
- Output, Invert output, Test pump (runs regardless of RPM) [help: Outputs#Fuelpump/Parameters]; [outputs.md](outputs.md).

## 14. How the pieces combine

- Whether V3 multiplies or adds active % corrections is **not documented** (V2 multiplies; see V2 and Classic differences). Test:
  log Injectors PW at a steady point with one correction active, then two, and compare.
- Lambda-target corrections (warm-up lambda corr., custom corrections set to Lambda target) shift the target, which
  short term trim then holds [help: Fueling#Corrections] [help: Enginestart#Warmup/Lambdatargetcorr_1].
- Lambda error mult.: the % by which the VE cell would have to change to reach the target; valid only in steady state
  without cuts or transients [help: Fueling#Fueling] [help: Fueling#Shorttermtrim/logGroup_Shortterm].
- Injectors cal. time is "added to the Injectors PW value" [help: Fueling#Fueling]: whether logged Injectors PW
  includes dead time is ambiguous; compare the two at idle.

Moved to [fuel-log-channels.md](fuel-log-channels.md): Log channels; Base maps as observations.

## V2 and Classic differences

- **Correction convention**: V2 and Classic tables use 100 % = no correction (baro, IAT, EGT, fuel temp., custom,
  trims 0-200 %, warm-up, ASE); V3 uses 0 % [pdf: migration p8] [def2: baroCorrection, fuelIATCorr, fuelTrim1].
  V2 Fuel temp. corr. is `flexFuelTempCorr` (50-150 %, default 100) [def2: flexFuelTempCorr].
- V2 fuel equation [help2: Fuelling_General.html]: PW = INJ_CONST x VE x MAP x AirDensity x Corrections /
  LambdaTrgt + AccEnrich + InjOpeningTime (Alpha-N: VE(tps,rpm), no MAP term; MAP multiplication: VE(tps,rpm) x MAP).
  INJ_CONST = open time for stoichiometric mixture at MAP 100 kPa, IAT 21 °C, VE 100 %. Corrections = Baro x Warmup x
  ASE x EGO x KS x NITROUS x IAT. Classic's basic-strategy formulas have no "/ LambdaTrgt" term
  [help1: Fuelling_General.html].
- Classic Fueling strategy (`fuelStrategy`): 0 Basic (AFR), 1 Basic (Lambda), 2 Advanced (Lambda) [enum1: fuelStrategy];
  target table AFR/Lambda #1/#2 (`afrTable`, 16 x 20, /10) instead of 8 x 10 Lambda trgt. [def1: afrTable]. With a
  Lambda strategy the base maps store lambda x 100 in it (S2000, Advanced (Lambda): 90 shown by divider 10 as 9.0,
  meaning 0.90 λ) [maps: Honda S2000 F20C].
- V2/Classic have no Fuel pressure regualtor, Base pressure, Fuel composition or Ethanol content; DFPR corr. is a user
  table, 8 x 1, 100 = none [def2: fprDeltaCorrection]; ethanol enters as Ethanol fuel scale factor
  (`ethanolScaleFactor`, /100, 100-200 %) in the Flex Fuel menu [def2: ethanolScaleFactor] [def1: ethanolScaleFactor].
- Injectors cal.: 12 x 1 over battery voltage only [def2: injOpeningTimeTbl].
- Injector assignment: V2/Classic Injector N Phase = Ignition event 1..N (`injector1Phase`, `injectorPhase` list)
  [def2: injector1Phase]; Classic adds Injection offset (`injectionAngleDegOffset`) [def1: injectionAngleDegOffset];
  V2 Batch all injectors is in Engine start [def2: batchInjectors].
- V2 adds TPS vs RPM corr. and MAP vs RPM corr. (8 x 8, 100 = none) and one Custom corr. whose Condition list is
  Always active, Virtual output #1-3, Param. output #1-5 [def2: tpsRPMFuelCorr, mapRPMFuelCorr, fuelCustomCorrTrigger].
  Classic adds TPS vs MAP corr. and the TPSvsRPM table option [def1: tpsMapFuelCorr, tpsRPMTableUse].
- Acceleration: V2/Classic use dTPS tables (Acc. dTPS Rate x RPM, TPS, CLT factors; Dec. tables; sustain rates,
  limits, full group injection) [help2: enrichments_Acc_enrichment.html] [def2: accDTPSRate].
- Fuel cut (V2/Classic): adds overrun cut (Fuel cut under pressure, TPS limit, Fuel resume below RPM, Fuel cut above
  RPM, decay, resume enrichment) and Per inj. fuel cut [def2: fuelCutUnderPressure, enablePerInjectorFuelCut];
  `fuelCutAbovePressureDelay` divider 2, 0-1000 ms [def2: fuelCutAbovePressureDelay].
- Staged: V2 Staged injection (outputs #1/#2, size per cyl., Minimum RPM, Minimum PW, Force MAP as a load) plus a
  Second fuel line block; Classic has one output and no Second fuel line [def2: stagedInjectionEnabled, scndFREnable].
- Flex: V2 blending is per table checkbox in Flex Fuel (Blend VE tables...), V3 moved it to Tables switching
  [def2: ffBlendVE]. V2 has the pump Output and After start activity but no Control type (EKP) [def2: fuelPumpOutput].
- Logs: V2 Lambda target ubyte /100 (V3 word /1600); Classic logs AFR Target /10 [logdef2: lambdaTarget]
  [logdef1: afrTarget]; V2 BARO and IAT corrections 100-based (gauge 50-150) [logdef2: BaroCorr].

## Flaws to look for

- V2 import with 100 % left in V3 correction tables (section 2, V2 and Classic differences): every correction doubles the dose.
- Custom corr. Modify left at 0 (Lambda target) while the user meant a PW change, or the reverse (section 8).
- Corrections tuned as PW changes with short term trim active: trim removes them (section 8).
- Fuel composition 0 with Ethanol content at the default raw 10 (5 %) on ethanol-free fuel, or flex sensor fitted but
  Fuel composition still 0 (sections 4, 10).
- Fuel pressure regualtor set to a "+ fuel pressure sensor" type with no sensor or status not OK: no correction,
  Fuel pressure error meaningless (section 4).
- Base pressure not equal to the pressure at which Injectors size was rated (section 3).
- Injectors cal. pressure rows identical while effective pressure varies (Baro referenced): dead time ignores the pressure change.
- Injection angle control 1 or 2 without cam sync; Aux 1/2 used as injectors (no flyback) (section 6).
- Acc. enrichment type 0, or async on with the table still -100 % (section 11).
- `fuelCutAbovePressure` left at the default 400 kPa (absolute) where boost never gets near it: no overpressure cut;
  the NA R32 map uses 120 kPa (section 12, [fuel-log-channels.md](fuel-log-channels.md) section 2).
- RPM Limit set below the rev limiters: the full fuel cut (Cut over RPM) acts before the limiter (section 12).
- Acc. async. enrich. cells left at 0 % believing 0 = off: each event adds a full extra pulse (sections 2, 11).
- Injectors DC or Secondary inj. DC above 90 % ([fuel-log-channels.md](fuel-log-channels.md) section 1).
- Staged split above 0 % expected but Minimum MAP/TPS/RPM not met: split logs 0 % (section 7).
- Per-cylinder trims at the ±50 % limit (section 9): injector or wiring fault rather than tuning.
