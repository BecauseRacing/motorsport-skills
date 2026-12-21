# EMU Black: fuel, log channels and base maps

Citations: see [sources.md](sources.md). No marker means [assumed].

Continues [fuel.md](fuel.md); the sections below were moved here unchanged.

## 1. Log channels

Shown = raw / divider + offset is [assumed] for log channels (gauge ranges and, for V2, the samples support it: [logging.md](logging.md) section 11); with divider 1 (all
offset -100 channels below) the order does not matter [logdef: Warmup] [logdef: BaroCorr].

| Channel | Symbol | Scaling |
| --- | --- | --- |
| VE | `VE` | word /10 % |
| Injectors PW, Secondary inj. PW (`scondarypulseWidth`, sic) | `pulseWidth` | word /62 ms |
| Injectors cal. time | `InjOpeningTime` | /32 ms |
| Injectors DC, Secondary inj. DC | `injDC`, `secondaryInjDC` | /2 %; keep under 90 % [help: Fueling#Fueling] |
| Lambda target, Lambda target from table | `lambdaTarget`, `lambdaTargetFromTable` | /1600 λ; /100 λ |
| Lambda error mult. | `lambdaErrorMult` | sbyte, divider 2, offset 1, %, gauge -50..50: see below |
| Charge temp | `chargeTemp` | °C |
| Effective fuel pressure, Fuel pressure error (`fuellPressureError`, sic) | `effectiveFuelPressure` | kPa g; kPa, negative = low |
| Fuel pressure correction | `fprCorrection` | offset -100, 0 = none |
| BARO Correction, IAT user correction, Fuel Temp Correction | `BaroCorr`, `iatFuelCorr`, `fuelTempCorr` | offset -100 |
| Ethanol correction, Ethanol content | `ethanolCorrection`, `flexFuelEthanolContent` | %; /2 % |
| Injector 1-8 trim | `inj1Trim`.. | % (gauge 50-150; 100 = none [assumed]) |
| Acc. enrichment %, Acc. enrichment correction, Acc. enrich. async PW | `accEnrich`, `accEnrichCorr`, `asyncAccPW` | %; %; /62 ms |
| TPS Rate, MAP rate | `TPSRate`, `mapSensorRate` | %/s; kPa/s |
| FF Blend VE, VE table index | `ffBlendVE`, `veTableIdx` | /2 %, 100 = table 1; Table 1/Table 2 |
| Fuel Cut, Fuel cut percent | `fuelCut`, `fcProbability` | yes/no; % |
| Fuel cut source 1, 2 | `injCutSrc`, `injCutSrc2` | lists below |
| Estimated airflow, Fuel usage, Fuel used | `airFlow`, `fuelUsage`, `fuelUsed` | /10 g/s; /100 l/h; /100 l |
| Fuel pump state, Fuel pump DC | `fpumpOutput`, `fuelPumpDC` | state; % |

[logdef: VE, pulseWidth, InjOpeningTime, injDC, lambdaTarget, lambdaErrorMult, effectiveFuelPressure]
[logdef: fprCorrection, inj1Trim, accEnrich, asyncAccPW, mapSensorRate, ffBlendVE, fcProbability, airFlow, fuelUsage]
- Lambda error mult. scaling is [assumed]. V2 (sbyte, divider 200, offset 1, gauge 0.5..1.5) reads 0.93 to 1.03 as raw / 200 + 1
  in steady rows of the two samples under the fitted layout, which supports the rule for V2 and is not proof
  [logdef2: lambdaErrorMult; sample: Dyno.emublog] ([logging.md](logging.md) section 11). V3 (sbyte, divider 2, offset 1, %,
  gauge -50..50) has two readings, raw / 2 + 1 or (raw + 1) / 2, unsettled without a V3 log [logdef: lambdaErrorMult].
  [help: Fueling#Shorttermtrim/logGroup_Shortterm]
- The help lists value channels "Fuel custom correction 1, 2, 3" [help: Fueling#Corrections]; the 3.061 log
  definition has only the flags F.Custom correction 1-3 [logdef: fuelCustomCorr1, fuelCustomCorr2, fuelCustomCorr3].
- Fuel cut source 1 and 2 are **bit fields**: several causes can be set at once; list option N = bit 2^(N-1). Source 1: TC 1,
  Idle 2, LC 4, Rev limiter 8, Flat shift 16, Pit limiter 32, ALS 64, Rolling start 128, Gear shift 256, Overboost 512,
  Oil press. cut 1024, Stuck throttle 2048, Start / stop 4096, Overrun 8192, Overpressure 16384; source 2: Per inj. cut
  1, Cycling idle 2, Cut over RPM 8 [enum: injCutSrc, injCutSrc2] [help: Functions]. Overpressure = Fuel cut above
  pressure, Cut over RPM = RPM Limit ([fuel.md](fuel.md) section 12), Per inj. cut = Per cylinder fuel cut
  [help: MiscElements#log_Fuelcutsource]. Flags F.ASE, F.Warmup, F.IAT user corr., F.EGT, F.BARO, F.FPR, F.Fuel temp.,
  F.Accelerate, F.Decelerate, F.Fuel cut, F.Custom correction 1-3 and others show which corrections act
  [logdef: fuelCorrASE, fuelCorrAcc, fuelCorrDecc, fuelCorrFPR].

## 2. Base maps as observations

R32 BUB 3.2 VR6, firmware 3.057 [maps: AUDIA3_R32_BUB_FW_3_057_V1]: 3200 cc, 350 cc/min, MAP referenced, base
300 kPa, ethanol 0 %, Speed density; End of injection (table) at 310° everywhere; VE 41.8-114.4 %, MAP axis
20-105 kPa; lambda 0.98 at light load to 0.87 at 110 kPa; dead time 3.25 ms at 6 V to 0.59 ms at 17 V, identical
in all four pressure rows; Fuel cut above pressure 120 kPa, RPM Limit 6600; TPS-based acc. enrichment, threshold
50 %/s, decay 80 %/cycle, +30 % at 700 %/s, -40 % at -400 %/s; async on with -80 % (one fifth of a PW) at high
rates; charge temp, baro, IAT user, Acc. CLT and async CLT tables all 0. The other V3 maps (web 3.066, 3.069;
client 3.047 R32) are encrypted and unreadable.
