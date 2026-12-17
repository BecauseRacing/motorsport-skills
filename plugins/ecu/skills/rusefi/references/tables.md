# rusEFI: tables and settings index

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- How to read the rows
- Engine and display
- Trigger and cam
- Injectors and fuel supply
- Fuel tables and corrections
- Ignition
- Cranking and start
- Idle
- Sensors
- Limits and protection
- Knock
- Air path (boost, VVT, ETB, launch)
- Logging and CAN

The settings a tuner touches most, by area. Names are the `.msq` / `.ini` constant names.
Labels, menus, shapes, units and ranges come from `rusefi_uaefi.ini` at commit 57e686f;
other boards share the names but may differ in shape. For anything not listed, run
`python scripts/rusefi_tune.py explain <name> --ini <board.ini>`. It reads the help text, units
and menu path from the definition that matches the user's firmware.

## How to read the rows

- **Shape.** For a table, "16x16, x=`veRpmBins`, y=`veLoadBins`" means 16 rows (y, load)
  by 16 columns (x, RPM). The `.ini` writes a shape such as `[16x16]` as `[columns x rows]`, so
  `crankingCycleBaseFuel [8x4]` is 4 rows (CLT) by 8 columns (cycle). In a `.msq`, row 0 is the
  **lowest** load; TunerStudio draws it at the bottom. A curve "16, x=`cltFuelCorrBins`" has 16 points over that axis.
- **Units.** A `.msq` stores every value in display units, already scaled. `kPa*` means kPa
  when `useMetricOnInterface` is "Metric" and psi when it is "Imperial". `C*` likewise means C or F.
  Check the tune's own setting before you write a number.
- **`lambdaTable`** shows lambda when `useLambdaOnInterface` is "Lambda" and AFR when it is
  "AFR", which is the firmware default. The stored value is lambda x 147 in one byte, so the AFR
  view is always **gasoline-scale** (lambda x 14.7), even on E85. Resolution is 0.0068 lambda.
  [ini: lambdaTable]
- **Load bins** (`veLoadBins`, `ignitionLoadBins`, `lambdaLoadBins`) are whole numbers
  (U16, 0 decimals). Their unit follows the fuel strategy and the axis override settings:
  kPa for speed density, % for Alpha-N/TPS.
- **Defaults** are the generic firmware values. A board file runs after them and may override
  them. On uaEFI the board sets: TPS 0.5 V to 3.25 V, knock on, crank operation mode, CAN
  wideband on [fw: config/boards/hellen/uaefi/board_configuration.cpp:74-123]. A `-` means no
  generic default (zero or the first option). The defaults are set by
  [fw: controllers/algo/engine_configuration.cpp:390-640] and `controllers/algo/defaults/*.cpp`.
- **Firmware-default axes have traps.** The default RPM axis is 650, 800, 1100 ... 4700, then
  7000. That leaves one 2300 rpm gap at the top. The step is computed, rounded to 50, then
  reduced by 150 [fw: util/containers/table_helper.h:209-217]. The default ignition load axis
  stops at 120 kPa [fw: controllers/algo/defaults/default_ignition.cpp:125], and lookups clamp at the
  axis edge [lib: util/include/rusefi/interpolation.h:43]. So a boosted engine uses the 120 kPa
  row for every boost cell. The default spark generator also treats MAP above
  100 kPa as 100 [fw: controllers/algo/defaults/default_ignition.cpp:72-79]. Re-axis both before
  any boost.

## Engine and display

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `cylindersCount` | Number of cylinders, Setup > Vehicle Information | | | 1..12 | 4 | [base-map.md](base-map.md) |
| `displacement` | Displacement, Setup > Vehicle Information | | L | 0..65 | 2.0 | [fuel.md](fuel.md) |
| `firingOrder` | Firing order, Ignition > Ignition hardware | enum | | | 1-3-4-2 | [ignition.md](ignition.md) |
| `twoStroke` | Strokes, Setup > Trigger | Four Stroke / Two Stroke | | | Four Stroke | [trigger.md](trigger.md) |
| `fuelAlgorithm` | Fuel strategy, Fuel > VE | Speed Density, MAF Air Charge, Alpha-N, Lua | | | Speed Density | [fuel.md](fuel.md) |
| `useLambdaOnInterface` | Lambda display, Setup > Vehicle Information | AFR / Lambda | | | AFR | [fuel.md](fuel.md) |
| `useMetricOnInterface` | Temperature/Pressure display, same dialog | Imperial / Metric | | | Metric | |
| `uiMode` | Tuning View, same dialog | Full / Tuning | | | - | |
| `engineMake`, `engineCode` | Engine Metadata, same dialog | text | | | | |
| `compressionRatio` | not in any dialog | | CR | 0..300 | 9 | no logic reads it |
| `isForcedInduction` | not in any dialog | no / yes | | | no | no logic reads it |
| `engineType` | Controller > Base Tunes buttons | enum | | | board | [base-map.md](base-map.md) |

`compressionRatio` and `isForcedInduction` only describe the engine; nothing in `controllers/`
reads them (grep at 57e686f). The wiki page Injectors asks the user to set `isForcedInduction`
"honestly", but this changes nothing in the fuel math.

## Trigger and cam

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `trigger_type` | Trigger type, Setup > Trigger | enum (60-2, 36-1, custom ...) | | | 60-2 | [trigger.md](trigger.md) |
| `trigger_customTotalToothCount` | Total tooth count | | teeth | 1..300 | - | [trigger.md](trigger.md) |
| `trigger_customSkippedToothCount` | Missing/skipped tooth count | | teeth | 0..300 | - | [trigger.md](trigger.md) |
| `skippedWheelOnCam` | Skipped wheel location | On crankshaft / On camshaft | | | cam (uaEFI: crank) | [trigger.md](trigger.md) |
| `globalTriggerAngleOffset` | Trigger Angle Advance, Setup > Trigger | | deg btdc | -720..720 | 0 | [trigger.md](trigger.md) |
| `triggerInputPins1` | Primary channel input, Setup > Trigger | pin | | | board | [hardware.md](hardware.md) |
| `camInputs1` | Cam sensor bank 1 intake | pin | | | board | [trigger.md](trigger.md) |
| `vvtMode1`, `vvtMode2` | Cam mode (intake / exhaust) | enum | | | Inactive | [trigger.md](trigger.md) |
| `vvtOffsets1` | VVT offset bank 1 intake | | deg | -720..1000 | 0 | [trigger.md](trigger.md) |
| `isPhaseSyncRequiredForIgnition` | Require cam/VVT sync for ignition, Setup > Advanced Trigger | no / yes | | | no | [trigger.md](trigger.md) |
| `engineSnifferRpmThreshold` | Engine Sniffer Threshold, Controller > rusEFI console | | RPM | 0..30000 | 2500 | [logging.md](logging.md) |

## Injectors and fuel supply

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `isInjectionEnabled` | Injection, Fuel > Injector Setup > Injection configuration | | | | enabled | [fuel.md](fuel.md) |
| `injectionMode` | Mode, same dialog | Simultaneous, Sequential, Batch, Single Point | | | Sequential | [fuel.md](fuel.md) |
| `injector_flow` | Injector flow, same dialog | | cc/min or g/s | 0..99999 | 200 | [fuel.md](fuel.md) |
| `injectorFlowAsMassFlow` | Injector flow units | cc/min / grams per second | | | cc/min | [fuel.md](fuel.md) |
| `fuelReferencePressure` | Injector reference pressure | | kPa* gauge | 50..700000 | 300 | [fuel.md](fuel.md) |
| `injectorCompensationMode` | Injector flow compensation mode | None, Fixed rail pressure, Sensed Rail Pressure, HPFP | | | None | [fuel.md](fuel.md) |
| `injector_battLagCorrTable` | Fuel > Injector Setup > Injector deadtime (BatV vs fuel pressure) | 2x8, x=`injector_battLagCorrBattBins`, y=`injector_battLagCorrPressBins` | ms | 0..50 | Bosch 0280155868 | [fuel.md](fuel.md) |
| `injector_battLagCorrBattBins` | same | 8 | V | 0..22 | 6, 8, 10, 11 ... 15 | [fuel.md](fuel.md) |
| `injector_battLagCorrPressBins` | same | 2 | kPa* | | 206.8, 413.7 | [fuel.md](fuel.md) |
| `injectorNonlinearMode` | Small pulse correction mode, Fuel > Injector Setup > Injector small-pulse correction | None, Polynomial, Ford (dual slope) | | | None | [fuel.md](fuel.md) |
| `fordInjectorSmallPulseSlope` | Small pulse slope (ALOSL) | | g/s | 0..65 | - | [fuel.md](fuel.md) |
| `fordInjectorSmallPulseBreakPoint` | Small pulse breakpoint (FUEL_BKPT) | | mg | 0..65 | - | [fuel.md](fuel.md) |
| `injectionPhase` | Fuel > Injector Setup > Injection Timing | 16x16, x=`injPhaseRpmBins`, y=`injPhaseLoadBins` | deg | -720..720 | -400 | [fuel.md](fuel.md) |
| `injectionTimingMode` | Injection timing control mode | End / Start / Center of injection | | | End | [fuel.md](fuel.md) |
| `injectionPins1` | Injection Output 1, Fuel > Injector Setup > Injection hardware | pin (1..12) | | | board | [hardware.md](hardware.md) |
| `stoichRatioPrimary` | Stoichiometric ratio, Injection configuration | | :1 | 5..25 | 14.7 | [fuel.md](fuel.md) |
| `stoichRatioSecondary` | E100 stoichiometric ratio | | :1 | 5..25 | 9.0 | [fuel.md](fuel.md) |
| `flexSensorPin` | Flex fuel sensor, Sensors > Fuel sensors > Flex | pin | | | none | [fuel.md](fuel.md) |
| `enableStagedInjection` | Enable, Fuel > Staged injection | | | | off | [fuel.md](fuel.md) |
| `injectorSecondary_flow` | Secondary injector flow | | cc/min | 0..99999 | 200 | [fuel.md](fuel.md) |
| `fuelPumpMode` | Control mode, Setup > Fuel Pump Control | Single relay, Dual relay, PWM | | | Single relay | [hardware.md](hardware.md) |
| `fuelPumpPin` | Fuel Pump output | pin | | | board | [hardware.md](hardware.md) |
| `startUpFuelPumpDuration` | Prime duration, Setup > Fuel Pump Control | | s | 0..6000 | 4 | [hardware.md](hardware.md) |

Defaults: [fw: controllers/algo/defaults/default_fuel.cpp:370-460]. In Fixed rail pressure mode
the firmware takes `fuelReferencePressure` as the rail pressure too. So `injector_flow` must be the
flow **at that same pressure** [fw: controllers/algo/fuel/injector_model.cpp:118-123,186-190].

## Fuel tables and corrections

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `veTable` | VE Table, Fuel > VE | 16x16, x=`veRpmBins`, y=`veLoadBins` | % | 0..999 | built-in 49..121 | [fuel.md](fuel.md) |
| `veRpmBins` | same | 16 | RPM | 0..18000 | 650 ... 4700, 7000 | [fuel.md](fuel.md) |
| `veLoadBins` | same | 16 | kPa* or % | 0..650 | 10..160 by 10 | [fuel.md](fuel.md) |
| `veOverrideMode` | Override VE table load axis, Injection configuration | None, MAP, TPS | | | None | [fuel.md](fuel.md) |
| `lambdaTable` | Target AFR / Target lambda, Fuel menu | 16x16, x=`lambdaRpmBins`, y=`lambdaLoadBins` | lambda or AFR | 0.6..1.5 lambda, 0..25 AFR | 1.0 to 0.73 by load | [fuel.md](fuel.md) |
| `lambdaRpmBins` | same | 16 | RPM | 0..18000 | as VE | [fuel.md](fuel.md) |
| `lambdaLoadBins` | same | 16 | kPa* or % | 0..650 | 30, 40 ... 130, 150 ... 250 | [fuel.md](fuel.md) |
| `afrOverrideMode` | Override AFR table load axis | None, MAP, TPS, Acc Pedal, Cyl Filling % | | | None | [fuel.md](fuel.md) |
| `cltFuelCorr` | Warmup fuel manual Multiplier, Fuel > Warmup enrichment | 16, x=`cltFuelCorrBins` | ratio | 0..5 | 1.50 at -40 C to 1.00 at 80 C | [fuel.md](fuel.md) |
| `cltFuelCorrBins` | same | 16 | C* | -100..250 | -40..110 by 10 | [fuel.md](fuel.md) |
| `iatFuelCorr` | Intake air temperature fuel Multiplier, Fuel > IAT multiplier | 16, x=`iatFuelCorrBins` | ratio | 0..5 | 1.0 | [fuel.md](fuel.md) |
| `baroCorrTable` | Baro Correction, Fuel > Fuel Corrections > Barometric pressure correction | 4x4, x=`baroCorrRpmBins`, y=`baroCorrPressureBins` | ratio | 0..2 | 1.0 | [fuel.md](fuel.md) |
| `tChargeMode` | Mode, Fuel > Fuel Corrections > Charge temperature estimation | RPM+TPS (Default), Air Mass Interpolation, Table | | | RPM+TPS | [fuel.md](fuel.md) |
| `tChargeMinRpmMinTps` | Low RPM/Low TPS, same | | fraction of IAT | 0..1 | 0.25 | [fuel.md](fuel.md) |
| `tChargeMaxRpmMaxTps` | High RPM/High TPS, same | | fraction of IAT | 0..1 | 0.9 | [fuel.md](fuel.md) |
| `useSeparateVeForIdle` | Separate idle VE table, Idle > Idle settings | | | | off | [idle.md](idle.md) |
| `idleVeTable` | Idle VE, Idle > Idle VE | 4x4, x=`idleVeRpmBins`, y=`idleVeLoadBins` | % | 0..999 | - | [idle.md](idle.md) |
| `coastingFuelCutEnabled` | Enable Fuel Cutoff, Fuel > Deceleration fuel cutoff (DFCO) | | | | off | [fuel.md](fuel.md) |
| `coastingFuelCutRpmHigh` / `coastingFuelCutRpmLow` | Overrun RPM cut above / restore below | | rpm | 0..5000 | 1500 / 1300 | [fuel.md](fuel.md) |
| `coastingFuelCutTps` | Overrun TPS closed threshold | | % | 0..20 | 2 | [fuel.md](fuel.md) |
| `coastingFuelCutMap` | Cut fuel below MAP | | kPa* | 0..650 | 30 | [fuel.md](fuel.md) |
| `coastingFuelCutClt` | No cut below CLT | | C* | -100..250 | 60 | [fuel.md](fuel.md) |
| `fuelClosedLoopCorrectionEnabled` | Short term fuel trim, Fuel > Short term fuel trim/Closed loop | | | | off | [fuel.md](fuel.md) |
| `stft_minClt` | Minimum CLT, same | | C* | -20..100 | 60 | [fuel.md](fuel.md) |
| `stft_startupDelay` | Startup delay, same | | s | 0..250 | 60 | [fuel.md](fuel.md) |
| `stft_maxIdleRegionRpm` | Idle region RPM, same | | RPM | 0..12000 | 1000 | [fuel.md](fuel.md) |
| `ltft_enabled` | Gathering Data, Fuel > Long term fuel trims | | | | on | [fuel.md](fuel.md) |
| `ltft_correctionEnabled` | Apply Correction, same | | | | off | [fuel.md](fuel.md) |
| `accelEnrichmentMode` | Accel Enrichment Mode, Fuel > AE / Transient fueling > Acceleration enrichment settings | MS Adder, Percent Adder, MAP Prediction, Lua | | | MS Adder | [fuel.md](fuel.md) |
| `tpsAccelEnrichmentThreshold` | TPS opening threshold, same | | %/sample | 0..200 | 40 | [fuel.md](fuel.md) |
| `tpsTpsAccelTable` | TPS transition enrichment, Fuel > AE / Transient fueling > TPS / Lua AE calibration | 8x8, x=`tpsTpsAccelFromRpmBins`, y=`tpsTpsAccelToRpmBins` | ms or fraction | 0..30000 | Miata NB | [fuel.md](fuel.md) |
| `complexWallModel` | Wall fueling model type, Fuel > AE / Transient fueling > Wall wetting compensation | Basic / Advanced | | | Basic | [fuel.md](fuel.md) |
| `wwaeTau` | Evaporation time constant - tau, same | | s | 0..3 | 0.3 | [fuel.md](fuel.md) |
| `wwaeBeta` | Fuel deposition fraction - beta, same | | fraction | 0..1 | 0.3 | [fuel.md](fuel.md) |

Defaults: VE, lambda, warm-up, DFCO, STFT and LTFT [fw: controllers/algo/defaults/default_fuel.cpp:31-232].
The base-engine defaults turn `ltft_correctionEnabled` on [fw: controllers/algo/defaults/default_base_engine.cpp:357],
but the fuel defaults run after them and turn it off again [fw: controllers/algo/defaults/default_fuel.cpp:229;
controllers/algo/engine_configuration.cpp:409-410]. A fresh tune therefore learns LTFT but does not apply it.

## Ignition

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `isIgnitionEnabled` | Spark, Ignition > Ignition hardware | | | | enabled | [ignition.md](ignition.md) |
| `ignitionMode` | Mode, same | Single Coil, Individual Coils, Wasted Spark, Two Distributors | | | Single Coil | [ignition.md](ignition.md) |
| `ignitionPins1` | Ignition Cylinder 1, same | pin (1..12) | | | board | [hardware.md](hardware.md) |
| `ignitionPinMode` | Ignition Output Mode, Controller > Advanced hardware | | | | default | [hardware.md](hardware.md) |
| `timingMode` | Timing Mode, same | dynamic / fixed | | | dynamic | [ignition.md](ignition.md) |
| `fixedTiming` | Fixed Timing, same | | deg | -720..720 | 0 | [ignition.md](ignition.md) |
| `ignitionTable` | Ignition Table, Ignition > Ignition advance | 16x16, x=`ignitionRpmBins`, y=`ignitionLoadBins` | deg BTDC | -20..90 | generator, 35 deg max | [ignition.md](ignition.md) |
| `ignitionRpmBins` | same | 16 | RPM | 0..18000 | 650 ... 4700, 7000 | [ignition.md](ignition.md) |
| `ignitionLoadBins` | same | 16 | kPa* or % | 0..650 | 21..120 | [ignition.md](ignition.md) |
| `ignOverrideMode` | Override ignition table load axis, Ignition hardware | None, MAP, TPS, Acc Pedal, Cyl Filling % | | | None | [ignition.md](ignition.md) |
| `ignitionCltCorrTable` | Warmup timing correction, Ignition > CLT timing correction | 5x5, x=`ignitionCltCorrTempBins`, y=`ignitionCltCorrLoadBins` | deg | -50..50 | 0 | [ignition.md](ignition.md) |
| `ignitionIatCorrTable` | Ignition Intake Air Temp correction, Ignition > IAT timing correction | 8x8, x=`ignitionIatCorrTempBins`, y=`ignitionIatCorrLoadBins` | deg | -50..50 | -1 at 40 C to -3 at 60 C | [ignition.md](ignition.md) |
| `sparkDwellValues` | Dwell time base, Ignition > Dwell | 8, x=`sparkDwellRpmBins` | ms | 0..30 | 4 | [ignition.md](ignition.md) |
| `dwellVoltageCorrValues` | Dwell voltage correction, Ignition > Dwell | 8, x=`dwellVoltageCorrVoltBins` | multiplier | 0..5 | 1.0 | [ignition.md](ignition.md) |
| `minimumIgnitionTiming` / `maximumIgnitionTiming` | not shown in this .ini | | deg BTDC | -90..90 | -10 / 60 | [ignition.md](ignition.md) |
| `useSeparateAdvanceForIdle` | Separate idle ignition table, Idle > Idle settings | | | | off | [idle.md](idle.md) |
| `idleAdvance` | Idle Advance Angle, Idle > Idle Ignition advance | 8, x=`idleAdvanceBins` | deg | -20..90 | - | [idle.md](idle.md) |
| `multisparkEnable` | Enable multiple sparks, Ignition > Multispark | | | | off | [ignition.md](ignition.md) |
| `enableTrailingSparks` | Enable Trailing Sparks, Controller > Rotary | | | | off | [ignition.md](ignition.md) |
| `trailingSparkTable` | Trailing spark, Controller > Rotary | 4x4, x=`trailingSparkRpmBins`, y=`trailingSparkLoadBins` | deg | 0..12 | 7, 9, 10, 12 | [ignition.md](ignition.md) |

Defaults: [fw: controllers/algo/defaults/default_ignition.cpp:101-155]. `ignitionMode` has no generic
default, so it stays Single Coil unless the board sets it. uaEFI does not set it. Fixed timing mode
uses `fixedTiming` and skips every correction [fw: controllers/algo/ignition/ignition_state.cpp:254-256].
`fixedModeTiming` (default 50) is a leftover field that nothing reads.

## Cranking and start

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `cranking_rpm` | Cranking RPM limit, Cranking > Cranking settings | | RPM | 0..12000 | 550 | [base-map.md](base-map.md) |
| `crankingInjectionMode` | Injection mode, same | as `injectionMode` | | | Simultaneous | [fuel.md](fuel.md) |
| `useRunningMathForCranking` | Fuel Source For Cranking, same | Fixed / Fuel Map | | | Fixed | [fuel.md](fuel.md) |
| `crankingCycleBaseFuel` | Cranking Base Fuel (Engine Cycle vs CLT) | 4x8, x=`crankingCycleBins`, y=`crankingCycleFuelCltBins` | mg | 0..500 | 27 | [base-map.md](base-map.md) |
| `crankingFuelCoef` | Cranking Coolant Temperature Multiplier, Cranking > Cranking Fuel multiplier | 8, x=`crankingFuelBins` | ratio | 0..50 | 2.8 at -20 C to 1.0 at 65 C | [fuel.md](fuel.md) |
| `crankingTpsCoef` | Cranking TPS Multiplier | 8, x=`crankingTpsBins` | ratio | 0..700 | 1.0 | [fuel.md](fuel.md) |
| `flexCranking` | Flex Fuel compensation (cranking + priming) | | | | off | [fuel.md](fuel.md) |
| `crankingTimingAngle` | Fixed cranking advance | | deg | -30..30 | 6 | [ignition.md](ignition.md) |
| `useSeparateAdvanceForCranking` | Timing Advance mode | Fixed (auto taper) / Table | | | Fixed | [ignition.md](ignition.md) |
| `crankingAdvance` | Cranking Advance Angle, Cranking > Cranking ignition advance | 4, x=`crankingAdvanceBins` | deg | -20..90 | 0 | [ignition.md](ignition.md) |
| `ignitionDwellForCrankingMs` | Fixed Cranking Dwell | | ms | 0..200 | 6 | [ignition.md](ignition.md) |
| `primeValues` | Priming pulse fuel mass, Cranking > Priming pulse | 8, x=`primeBins` | mg (5 mg steps) | 0..1250 | 755 ... 40 | [base-map.md](base-map.md) |
| `primeBins` | same | 8 | C* | -40..250 | -40..100 by 20 | |
| `primingDelay` | Priming delay | | s | 0..1 | 0.5 | |
| `postCrankingFactor` | After start enrichment, Cranking > After-start enrichment | 6x6, x=`postCrankingDurationBins`, y=`postCrankingCLTBins` | multiplier | 1..3 | 1.2 | [fuel.md](fuel.md) |
| `cltCrankingCorr` | Cranking Idle Valve Curve, Cranking > Cranking Air Amount vs CLT | 8, x=`cltCrankingCorrBins` | % | 0..100 | 50 | [idle.md](idle.md) |
| `afterCrankingIACtaperDuration` | Idle valve Crank-to-Run Taper, Idle menu | 6, x=`afterCrankingIACtaperDurationBins` | cycles | 0..500 | 200 | [idle.md](idle.md) |
| `isCylinderCleanupEnabled` | Flood clear | | | | on (TPS above 90 % cuts cranking fuel) | [base-map.md](base-map.md) |

Defaults: [fw: controllers/algo/defaults/default_cranking.cpp:6-92],
[fw: controllers/algo/defaults/default_fuel.cpp:350-356]. The wiki page Cranking gives 350-450 rpm
and HOWTO-Start-An-Engine says "below 500". The code default is 550.

## Idle

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `idleMode` | Idle control mode, Idle > Idle settings | Open Loop + Closed Loop / Open Loop | | | Open Loop | [idle.md](idle.md) |
| `useStepperIdle` | Use Stepper, Idle > Idle hardware | | | | no | [idle.md](idle.md) |
| `idle_solenoidPin` | Idle Solenoid Primary output | pin | | | none | [hardware.md](hardware.md) |
| `cltIdleRpm` | Idle Target RPM, Idle > Idle Target RPM from CLT | 16, x=`cltIdleRpmBins` | RPM | 0..5000 | 1350 at -30 C to 900 at 90 C | [idle.md](idle.md) |
| `cltIdleCorrTable` | Open Loop Idle position CLT vs Target Rpm | 2x8, x=`cltIdleCorrBins`, y=`rpmIdleCorrBins` | % | 0..100 | 75 to 50 | [idle.md](idle.md) |
| `idlePidDeactivationTpsThreshold` | TPS threshold, Idle > Idle settings | | % | 0..50 | 5 | [idle.md](idle.md) |
| `idleRpmPid_pFactor` / `idleRpmPid_iFactor` | P-factor / I-factor | | | | 0.05 / 0.002 | [idle.md](idle.md) |
| `idlePidRpmUpperLimit` | RPM upper limit | | RPM | 0..1000 | - | [idle.md](idle.md) |
| `useIdleTimingPidControl` | Enable closed loop idle ignition timing | | | | no | [idle.md](idle.md) |
| `useIacTableForCoasting` | Separate coasting idle table | | | | off | [idle.md](idle.md) |
| `iacCoasting` | Coasting IAC Position, Idle > Coasting Idle position | 16, x=`iacCoastingRpmBins` | % | 0..100 | - | [idle.md](idle.md) |
| `acIdleExtraOffset` | A/C adder | | % | 0..100 | 15 | [idle.md](idle.md) |

Defaults: [fw: controllers/algo/engine_configuration.cpp:267-273,365-371,515-538].

## Sensors

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `map_sensor_type` | Sensor model, Sensors > MAP sensor | enum of presets or Custom | | | MPX4250 | [hardware.md](hardware.md) |
| `map_sensor_hwChannel` | MAP ADC input | ADC | | | board | [hardware.md](hardware.md) |
| `mapLowValueVoltage` / `mapHighValueVoltage` | Low / High point voltage (Custom) | | V | 0..10 | 0 / 5 | [hardware.md](hardware.md) |
| `map_sensor_lowValue` / `map_sensor_highValue` | Low / High point pressure (Custom) | | kPa* | -400..800 | - | [hardware.md](hardware.md) |
| `mapErrorDetectionTooLow` / `mapErrorDetectionTooHigh` | Fault if reading below / above | | kPa* | | 5 / 410 | [protection.md](protection.md) |
| `useFixedBaroCorrFromMap` | Grab baro value from MAP, Sensors > Analog input settings | | | | off | [hardware.md](hardware.md) |
| `baroSensor_type` | Type, Sensors > Baro sensor | | | | Custom | [hardware.md](hardware.md) |
| `tps1_1AdcChannel` | Primary sensor input, Sensors > TPS | ADC | | | board | [hardware.md](hardware.md) |
| `tpsMin` / `tpsMax` | Primary closed / open | | V (stored as 10-bit counts) | 0..5 | 0 / 5 V (uaEFI 0.5 / 3.25) | [hardware.md](hardware.md) |
| `clt_tempC_1` | Lowest temperature, Sensors > CLT sensor (also `_2`, `_3`) | | C* | -55..200 | 0, 23.9, 48.9 (uaEFI: -20, 23.9, 120) | [hardware.md](hardware.md) |
| `clt_resistance_1` | Resistance @ LT (also `_2`, `_3`) | | Ohm | 0..1000000 | 9500, 2100, 1000 (uaEFI: 18000, 2100, 100) | [hardware.md](hardware.md) |
| `clt_bias_resistor` / `iat_bias_resistor` | not in the dialog | | Ohm | 0..200000 | 1500 / board | [hardware.md](hardware.md) |
| `enableAemXSeries` | Enable CAN Wideband, Sensors > CAN O2 sensors | | | | off (uaEFI on) | [can.md](can.md) |
| `canWbo1_type` | UEGO type, same | | | | rusEFI | [can.md](can.md) |
| `afr_type` | Type, Sensors > Analog O2 sensor | BPSX, Innovate, 14Point7, PLX, Custom, AEM | | | 14Point7 | [hardware.md](hardware.md) |
| `egoValueShift` | Correction, same | | AFR | -10..10 | 0 | [hardware.md](hardware.md) |
| `vbattDividerCoeff` | Battery Input Divider Coefficient | | coef | 0.01..99 | 5.33 | [hardware.md](hardware.md) |
| `oilPressure_hwChannel` | Oil Pressure input, Sensors > Oil sensors > Oil pressure | ADC | | | none | [protection.md](protection.md) |

MAP presets with their voltage and pressure points: [fw: init/sensor/init_map.cpp:45-80].
`scripts/rusefi_basemap.py --map-sensor` checks the preset range against the peak MAP.

## Limits and protection

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `rpmHardLimit` | RPM hard limit, Setup > Limits and protection > Limits and fallbacks | | rpm | 0..20000 | 7000 | [protection.md](protection.md) |
| `rpmHardLimitHyst` | RPM limit hysteresis | | RPM | 0..2500 | 50 | [protection.md](protection.md) |
| `cutFuelOnHardLimit` / `cutSparkOnHardLimit` | Cut fuel / spark on RPM limit | | | | on / on | [protection.md](protection.md) |
| `useCltBasedRpmLimit` | Use Engine Temperature RPM limit curve | | | | off | [protection.md](protection.md) |
| `cltRevLimitRpm` | same dialog | 4, x=`cltRevLimitRpmBins` | RPM | 0..20000 | bins -20, 0, 40, 80 | [protection.md](protection.md) |
| `rpmSoftLimitTimingRetard` | Timing retard | | deg | 0..50 | 4 | [protection.md](protection.md) |
| `rpmSoftLimitFuelAdded` | Fuel added | | % | 0..50 | 0 | [protection.md](protection.md) |
| `boostCutPressure` | Boost cut pressure | | kPa* absolute | 0..650 | 300 (0 = off) | [protection.md](protection.md) |
| `boostCutPressureHyst` | Boost cut pressure hysteresis | | kPa* | 0..125 | 20 | [protection.md](protection.md) |
| `maxInjectorDutyInstant` | Instantaneous injector duty cycle limit | | % | 50..200 | 110 | [protection.md](protection.md) |
| `maxInjectorDutySustained` | Sustained injector duty cycle limit | | % | 50..120 | 96 | [protection.md](protection.md) |
| `maxInjectorDutySustainedTimeout` | Sustained injector duty cycle delay | | s | 0..5 | 0.5 | [protection.md](protection.md) |
| `etbRevLimitRange` | Soft limiter range | | rpm | 0..2000 | 250 | [protection.md](protection.md) |
| `minOilPressureAfterStart` | After start Minimum oil pressure, Low oil pressure protection | | kPa* | 0..1000 | 0 (off) | [protection.md](protection.md) |
| `enableOilPressureProtect` | Running engine Low oil pressure | | | | off | [protection.md](protection.md) |
| `minimumOilPressureValues` | Minimum oil pressure | 8, x=`minimumOilPressureBins` | kPa* | 0..1000 | - | [protection.md](protection.md) |
| `lambdaProtectionEnable` | Lambda protection, Setup > Limits and protection > Lambda protection | | | | off | [protection.md](protection.md) |
| `lambdaProtectionMinLoad` | Check above load | | % | 0..650 | 60 | [protection.md](protection.md) |
| `lambdaProtectionMinRpm` | and above RPM | | RPM | 0..25000 | 2500 | [protection.md](protection.md) |
| `lambdaProtectionTimeout` | and after delay | | s | 0..10 | 0.5 | [protection.md](protection.md) |

Defaults: [fw: controllers/algo/defaults/default_base_engine.cpp:434-445],
[fw: controllers/algo/defaults/default_fuel.cpp:337-348,455-460], `boostCutPressure`
[fw: controllers/actuators/boost_control.cpp:388-389].

## Knock

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `enableSoftwareKnock` | Knock sensing, Ignition > Knock Control | | | | off (uaEFI on) | [ignition.md](ignition.md) |
| `cylinderBore` | Cylinder Bore, same | | mm | 0..2000 | 87.5 | [ignition.md](ignition.md) |
| `knockFrequency` | Estimated Knock Frequency (0 = from bore) | | Hz | 0..20000 | 0 | [ignition.md](ignition.md) |
| `knockDetectionUseDoubleFrequency` | Detection mode | | | | second harmonic | [ignition.md](ignition.md) |
| `knockBankCyl1` | Cylinder 1 (sensor channel) | Channel 1 / 2 | | | Channel 1 | [ignition.md](ignition.md) |
| `knockRetardAggression` | Retard Aggression | | % | 0..20 | 20 | [ignition.md](ignition.md) |
| `knockRetardReapplyRate` | Retard Reapply Rate | | deg/s | 0..10 | 3 | [ignition.md](ignition.md) |
| `maxKnockRetardTable` | Max knock retard, Ignition > Max knock retard | 6x6, x=`maxKnockRetardRpmBins`, y=`maxKnockRetardLoadBins` | deg | 0..30 | 2 | [ignition.md](ignition.md) |

Defaults: [fw: controllers/algo/defaults/default_base_engine.cpp:458-467],
[fw: controllers/algo/engine_configuration.cpp:574].

## Air path (boost, VVT, ETB, launch)

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `isBoostControlEnabled` | Boost Control, Advanced > Boost Control > Boost control options | | | | off | [airpath.md](airpath.md) |
| `boostType` | Control Mode | Open Loop / Open + Closed Loop | | | Open Loop | [airpath.md](airpath.md) |
| `boostControlPin` | Boost Solenoid | pin | | | none | [airpath.md](airpath.md) |
| `boostTableOpenLoop` | Boost control duty cycle (open loop) | 8x8, x=`boostRpmBins`, y=`boostOpenLoopLoadBins` | % | 0..100 | - | [airpath.md](airpath.md) |
| `boostTableClosedLoop` | Boost control target / Closed Loop (kPa) | 8x8, x=`boostRpmBins`, y=`boostClosedLoopLoadBins` | kPa | 0..510 | - | [airpath.md](airpath.md) |
| `boostPid_pFactor` | P Gain, Boost control PID | | | | - | [airpath.md](airpath.md) |
| `vvtTable1` | Intake VVT closed loop Target, Advanced > VVT intake target | 8x8, x=`vvtTable1RpmBins`, y=`vvtTable1LoadBins` | deg | -125..125 | - | [airpath.md](airpath.md) |
| `etb_pFactor` | pFactor, Advanced > Electronic Throttle Body actuator | | | | board | [airpath.md](airpath.md) |
| `pedalToTpsTable` | ETB pedal target, Advanced > ETB pedal target | 8x8, x=`pedalToTpsRpmBins`, y=`pedalToTpsPedalBins` | % | 0..100 | - | [airpath.md](airpath.md) |
| `launchRpm` | Launch RPM, Advanced > Launch Control | | rpm | 0..20000 | 3000 | [airpath.md](airpath.md) |
| `enableLaunchRetard` | Use Absolute Timing at Launch | | | | off | [airpath.md](airpath.md) |

## Logging and CAN

| Name | TunerStudio label, menu | Shape / axes | Units | Range | Default | See |
| --- | --- | --- | --- | --- | --- | --- |
| `sdCardLogFrequency` | MLG logger rate, Controller > SD Card Logger | | Hz | 1..250 | 50 | [logging.md](logging.md) |
| `sdLogStartRpm` | Start RPM, same | | rpm | 0..30000 | 800 | [logging.md](logging.md) |
| `canBaudRate` | Bitrate, CAN-bus > CAN Bus Settings | | | | 500 kbps | [can.md](can.md) |
| `canReadEnabled` / `canWriteEnabled` | CAN read / write enabled | | | | on / on | [can.md](can.md) |
| `canNbcType` | CAN dash type | None, FIAT, VAG, MAZDA RX8, BMW E46, Haltech, AiM ... | | | None | [can.md](can.md) |
| `enableExtendedCanBroadcast` | Board state broadcast | | | | on | [can.md](can.md) |

Defaults: [fw: controllers/algo/engine_configuration.cpp:331-345,402],
[fw: controllers/algo/defaults/default_base_engine.cpp:314-316,378].
