# EMU Black: migration names, V2 and V3 names without counterpart

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [migration-names.md](migration-names.md); the sections below were moved here unchanged.

Contents (read only the section you need):
- 1. V2 names with no V3 counterpart, by V2 menu area
- 2. V3 names with no V2 counterpart, by V3 menu area

## 1. V2 names with no V3 counterpart, by V2 menu area

629 variables and 120 tables [def2; def]. `N` stands for a digit run; the count follows. [migration-names.md](migration-names.md) section 3 gives the
nearest V3 setting where one exists. Four V2 variables are V3 tables of the same name: `idleCrankingDC`
(Engine start/Cranking/Cranking airflow, divider 2), `ralBoostTarget`, `shortTermLeanLimit`, `shortTermRichLimit`.

- Not in the menu: ralI; 28 axis tables
- Automatic gearbox (3 variables, 3 tables): dsgAllowStartWhenP, dsgSelectorAnalogInput, dsgUseGearShiftTables;
  tables dsgDownShiftTargetRpm, dsgSelectorRotarySwitchCal, dsgUpShiftTargetRpm
- Boost (31 variables, 9 tables): boostDisableOutputUnder, boostDisableSolenoid, boostEnabled,
  boostFeedbackMinus, boostFeedbackPlus, boostIntegralLimit, boostKd, boostKi, boostKp,
  boostSwitchInput, boostSwitchType, enableMAPControlBoost, ewgIntergralLimit, ewgInvertDirection, ewgkD,
  ewgkI, ewgkP, ewgPositionMax, ewgPositionMin, gearNScale (6), gearNScaleN (6); tables boostAdjBlend,
  boostAdjPosCal, boostErrDCCorrection, cltBoostScale, dcBoostRef2, egtBoostScale, ewgBaseDC,
  iatBoostScale, vssBoostScale
- DBW (28 variables, 11 tables): dbwBlendCharacteristics, dbwCharSwitchInput, dbwDCRefTableType,
  dbwFrictionAccrue, dbwPlausibleTPSCheck, dbwSpeedLimit, dbwThrottlePosCheckType, dbwUseTPasTPS, the 7
  `etc*` renamed in [migration-names.md](migration-names.md) section 2, etcBMWITB, etcEMUComaptibility, etcEnable, etcIdleRange, etcMaxPotError,
  etcNegativeIntegralLimit, etcPositionMax, etcPositionMin, etcPositiveIntegralLimit, etcPosSeneorAin,
  etcPosSeneorInvAin, etcSecondPPS, etcUseMAPForCharacteristic; tables dbwCharBlendCal, dbwGearMaxOpen,
  dbwGearOpenScl, etcFriction, etcFrictionChar, etckDTbl, etckITbl, etckPTbl, etcOpening, etcOpening2,
  etcStiction
- Engine protection (20 variables, 0 tables): enableHighCLTProtection, enableHighOilTempProtection,
  enableLowCLTProtection, enableLowOilTempProtection, fprMaxDelta, fprMinDelta, highCLTSRevLimiter,
  highCLTSSoftRevLimiter, highCLTSValue, highOilTempRevLimiter, highOilTempSoftRevLimiter, highOilTempValue,
  lowCLTSRevLimiter, lowCLTSSoftRevLimiter, lowCLTSValue, lowOilTempRevLimiter, lowOilTempSoftRevLimiter,
  lowOilTempValue, stBrakeSwitch, stThrottleSrc
- Engine start (3 variables, 2 tables): batchInjectors, crankingUseInjCal, enablePrimePulse; tables
  crankingTbl, crankingTbl2
- Enrichments (10 variables, 7 tables): accEnrichDTPSThreshold, accEnrichFullgroup, accEnrichFullgroupThreshold,
  accEnrichLimit, accEnrichSustainRate, aseDuration, decEnrichLimit, decEnrichSustainRate,
  disableMapFilterdTPSthreshold, disableMapFilterIfdTPS; tables accDTPSIgnCorr, accDTPSRate, accRPMFactor,
  accTPSFactor, decDTPSRate, decRPMFactor, decTPSFactor
- Flex Fuel (12 variables, 8 tables): ethanolScaleFactor, ffBlendAFR, ffBlendASE, ffBlendBoost,
  ffBlendCrankingFuel, ffBlendIGN, ffBlendVE, ffBlendWarmup, ffEthanolRevLimierEnable,
  ffEthanolTempIfError, ffSensorMaxTPS, ffTempCorrection; tables flexFuelAFRBlend, flexFuelASEBlend,
  flexFuelBoostBlend, flexFuelCrankingBlend, flexFuelIgnBlend, flexFuelRPMLimit, flexFuelVEBlend,
  flexFuelWarmupBlend
- Fueling (60 variables, 3 tables): disableSparkDuringDecceleration, enablePerInjectorFuelCut, fuelCutAboveRPM,
  fuelCutTPSLimit, fuelCutUnderPressure, fuelResumeBelow, increseOverrunRPMWhenAfterstart, injCutHysteresis,
  injectorNPhase (8), injNEGTProbe (8), injNRPMFuelcut (8), lgDBWPosScale, lgFuelCorrection, lgWGDCScale,
  overrunCutRate, overrunResumeEnrich, overrunResumeEnrichDecayRate, scndFRAssignInjN (8), scndFREnable,
  scndFRInjectorsSize, scndFRMinMAP, scndFRMinRPM, shortTermLeanLimit, shortTermRichLimit,
  stagedInjectionEnabled, stagedInjectionForceMAP, stagedInjectionInjSize, stagedInjectionMinPW,
  stagedInjectionMinRPM, stagedInjectionOutput, stagedInjectionOutput2, usePPS; tables flexFuelTempCorr,
  mapRPMFuelCorr, tpsRPMFuelCorr
- Idle (37 variables, 10 tables): dbwClampToIdleOut, idleActivateDCIncrease, idleActivateDuration,
  idleActivateTargetIncrease, idleAfterstartAdd, idleAfterstartAddDC, idleAfterstartDuration,
  idleAfterstartSustainRate, idleAngleChangeRate, idleControlMaxRPM, idleCorrAnalogIn, idleCrankingDC,
  idleD, idleDeadband, idleEnableVirtualTarget, idleFeedbackMinus, idleFeedbackPlus, idleI,
  idleIgnDelay, idleIgnMaxAdvance, idleIgnMaxRetard, idleIgntionCtrl, idleIgnUseTable,
  idleIncreaseAboveVSS, idleIntWindup, idleIntWindupMinus, idleMinMAP, idleP, idlePIDDelay,
  idlePIDEnable, idleSecThrottleAnalogRefInput, idleSecThrottleAnalogRefInputMax,
  idleSecThrottleAnalogRefInputMin, idleUseAsSecondaryThrottle, idleVirtualTargetMax, idleVirtualTargetRamp,
  idleVSSIncrease; tables idleACCorrection, idleAfterstartDCScale, idleAINCorrection, idleDCIATCorrection,
  idleDCREF, idleErrDCCorrection, idleFuelCutPercent, idleIgnitionCutPercent, idleRPMREF, ignIdleCLTTrim
- Ignition (52 variables, 4 tables): camCrankTooth, camEnableAdvancedFilter, camMaxDeviation, cam2Type,
  controlRange, enableOutputCrankTable, enableRotarySupport, enableSoftRevLimiter, highPrecisionTrigger,
  ignAnalogCorrCondition, ignAnalogCorrEnable, ignAnalogCorrInput, ignitionCutType, ignitionEventCrankingN
  (12), ignitionEventN (12), ignitionOutputOffset, ignitionTrimN (4), nextEdgeAngleThreshold,
  primTriggerEnableScope, revLimit, secTrigerEnableSyncWithoutCamsync, secTrigerType,
  softLimiterCurSparkPercent, softLimiterIgnRetard, softRevLimiterCutType, trailingCoil1, trailingCoil2;
  tables ignCLTTrim, ignIATTrim, ignitionAINCorrection, trailingSparkDelay
- Knock sensors (20 variables, 0 tables): knockBoostCorrLimit, knockBoostLowerRate, knockFuelEnrichRate,
  knockMaxFuelEnrich, knockSensorGain, knockSensorIgnEventN (12), knockWindowDuration, ksGearcutDelay,
  ksSparkCutDelay
- Nitrous (17 variables, 4 tables): nitrousActInput, nitrousActivateTPS, nitrousActivateVSS, nitrousActOutput,
  nitrousControlActive, nitrousDeactivateTPS, nitrousDeactivationInput, nitrousDisableWhenFS,
  nitrousDisableWhenLC, nitrousMaxLoad, nitrousMaxRPM, nitrousMinCLT, nitrousMinGear, nitrousMinLoad,
  nitrousMinRPM, nitrousReactLoad, nitrousReactRPM; tables nitrousFuel, nitrousFuelRPMCorrection,
  nitrousIgn, nitrousTorqueCorr
- Other (26 variables, 0 tables): contactStr, copyrightsStr, cruiseControlkD, cruiseControlkI,
  cruiseControlkP, cruiseControlMaxAcc, cruiseControlMaxIRate, cruiseControlMaxTPSChangeRate,
  cruiseControlMinSpeedToResume, dynoEnableAeroCorr, dynoFilerPower, dynoRPMRatio, dynoShowAFR,
  dynoShowMAP, passwdEnabled, password, tblSwitchAFR, tblSwitchCrankFuel, tblSwitchIGN, tblSwitchInput,
  tblSwitchMode, tblSwitchVE, tblSwitchVtecVeOverride, tblSwitchVVT1, tblSwitchVVT2, tblSwitchWarmup
- Outputs (151 variables, 2 tables): acEvapHysteresis, altCtrlIntegralLimit, altCtrlkD, altCtrlkI,
  altCtrlkP, altUsedPWM, cltFreqOutput, ompDeadZone, ompEnable, ompMotorType, ompPositionInput,
  ompPositionMaxV, ompPositionMinV, poN* (138); tables cltFrequencyOutputTbl, ompTargetTble
- Sensors setup (25 variables, 6 tables): diffOilTempInput, dtpsInterval, enableMAPFilter, enableVirtualTPS,
  fuelPressureFilter, gearBoxTempInput, momentarySwitchDefaultState, momentarySwitchInput,
  momentarySwitchMinPressTime, momentarySwitchNumStates, momentarySwitchOutput, oilPressureFilter,
  oilPressureSwitch, preICTempInput, psFluidTempInput, tpsValueOverMax, tpsValueUnderMin,
  useMapCalibrationForInternalMAPSensorAin, virtualTPSIdleVoltage, VSSFilter, vssFLSensorCANInput,
  vssFreqDivider, vssFRSensorCANInput, vssRLSensorCANInput, vssRRSensorCANInput; tables diffOilTempCal,
  gearBoxOilTempCal, gearSensorCal, mapSensorFilterStrength, powerSteeringFluidTempCal,
  preIntercoolerAirTempCal
- Sport (112 variables, 22 tables): als* (25), gearCut* (15), lc* (26), diffCtrlBrakeInput, diffCtrlCtrlType,
  flatShiftCutFuel, flatShiftCutSpark, flatShiftCutSparkPercent, flatShiftGearCutTime, flatShiftVssToActivate,
  fsFuelEnrichment, fsIgnitionRetard, gcMinRPMToBlip, gearForceDown, gearForceDownHyst, gearForceUp, gearForceUpHyst,
  pitLimitDecay, pitLimitETCMaxOpen, pitLimitSpeedActive, pitLimitSwitchInput, pitSpeedLimit, pitSpeedLimit2,
  psDownInput, psNumGears, psRAnd1EnableSwitchInput, psShiftDownRPMLimitN (9), psSolenoidDownDelay,
  psSolenoidDownHoldOff, psSolenoidDownOutput, psSolenoidUpDelay, psSolenoidUpHoldOff, psSolenoidUpOutput, psUpInput,
  ralBoostTarget, ralEnable, ralMaxRetard, ralMaxSC, ralP, ralsckP, rlcRestoreIgnRate; tables alsDBWTarget1,
  alsIgnition, alsIgnition2, alsSparkCut, alsSparkCut2, diffCtrlRotarySwitchCal, etcOpeningLC, etcOpeningLC2,
  gearCutBlipDuration, gearCutBlipLevel, gearCutFuleMultipler, gearCutGearCutLevel, gearCutGerCutDuration,
  gearCutMAPMultiplier, lcFuelEnrichTbl1, lcFuelEnrichTbl2, lcIgnRetardTbl1, lcIgnRetardTbl2, lcSparkCutTbl1,
  lcSparkCutTbl2, lcWGOverrideTbl1, lcWGOverrideTbl2
- Traction control (9 variables, 1 tables): tcAdjustPotInput, tcDisableIfSecondTablesSet, tcDrivenWheels,
  tcDrivenWheelsBias, tcDrivenWheelSpdCorr, tcPidIntegralLimitMinus, tcUnDrivenWheels, tcUnDrivenWheelsBias,
  tcUnDrivenWheelSpdCorr; tables tcAdjPosCal
- VVT (12 variables, 0 tables): vvtCam1DTerm, vvtCam2DTerm, vvtCam1IntegralLimit, vvtCam2IntegralLimit,
  vvtCam1ITerm, vvtCam2ITerm, vvtCam1MaxDC, vvtCam2MaxDC, vvtCam1MinDC, vvtCam2MinDC, vvtCam1PTerm,
  vvtCam2PTerm

## 2. V3 names with no V2 counterpart, by V3 menu area

736 variables and 247 tables [def; def2]. Counts as variables/tables; defaults of the ones that act after
import are in [migration-v2-v3.md](migration-v2-v3.md) section 9; full lists: `emublack_project.py migrate`.

| V3 area | New | Main families |
| --- | --- | --- |
| Sensors and inputs | 133/19 | Switches (`switchInput1`..`8`, `invertSw1`..`8`, latching, rotary, BT), `an1DigitalFilter`..`6`, per-sensor failsafe values, custom temperatures 1..4, cylinder head temperatures, driven/non-driven axle, EWG and pedal sensors |
| Sport | 120/29 | Gear shifts (`gearBox*`, `downshift*`), Trans-brake, new ALS (`als*`), Launch control and Prestage (`lc*`), flat shift (`flatShift*`) |
| Fueling | 66/15 | Async acceleration (`acc*`), custom corrections 2 and 3, cylinder trims and trim tables, fuel composition, ethanol, flex fuel |
| Idle | 53/9 | Activation, Cycling idle, Ignition PID, Airflow PID, Spark / Fuel cut |
| Boost | 52/18 | Boost PID, margins, EWG, CO2, target limits and corrections |
| Ignition | 50/7 | Firing order, `ignCyl1`..`8`, cam factors, Rev limiters 1 and 2 |
| Nitrous | 45/6 | Stage 1 and Stage 2 (`nitrousS1*`, `nitrousS2*`) |
| DBW | 30/9 | PID above and below limp position, mode, limits |
| VVT | 29/0 | PID with units, overrides, min oil temperature |
| Outputs | 28/4 | Electric water pump, frequency output, fuel pump control, power steering, alternator PID |
| CAN, Serial | 25/0 | Keypad keys 13..15, CAN switch board rotary and paddle inputs, vehicle streams |
| Other | 25/1 | Cruise control PID, debug variables, dyno |
| Knock sensors | 20/1 | Per-cylinder gain and input |
| DSG Gearbox | 14/2 | Emulation, gear selector, MQB |
| Overrun | 11/8 | The whole strategy |
| Tables switching | 9/6 | Per-table switch selection |
| Not in the menu | 15/108 | mostly axes |
| Others | 11/5 | Engine start 2/5, Engine protection 2/0, Timers 3/0, Traction control 4/0 |
