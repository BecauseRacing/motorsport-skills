# EMU PRO: limiters, protections, cut reasons and fault handling

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Reading why power was cut
- 2. Cut and override source lists
- 3. RPM limiter (soft and hard)
- 4. Engine protection: oil pressure, lambda guard, injector duty cycle
- 5. Overboost protection
- 6. Other cuts and limits
- 7. What the base maps switch on
- 8. Check engine light
- 9. Sensor failure: diagnostics and fail-safe values
- 10. Battery, ECU errors and resets
- 11. Contradictions in the vendor files
- Flaws to look for

Sources: help files `engine.xml`, `ecu.xml`, `boost.xml`, `sensors.xml`, `switches.xml` (family 261), scopes `engine`,
`boost`, `sensors`, `ecu` of `project0_261_05.xml`, state lists in `log0_261_05.xml`. Shown values = raw / `divider`.
Launch, ALS, pit and rolling launch: [motorsport.md](motorsport.md). Traction control: [traction.md](traction.md).
Gear shift cuts: [gearshift.md](gearshift.md). Knock action: [knock.md](knock.md). DBW faults: [dbw.md](dbw.md).

## 1. Reading why power was cut

Four separate paths, each with its own channel:

| Path | Channels | What it holds |
| --- | --- | --- |
| Cylinder cut (percentage) | `engine/cylinderCut` (%), `engine/cylinderCutSource`, `engine/cylinderCutCandidates`, `engine/cylinderCutTimeFromLastCut` (ms) | The winning cut request and every strategy asking |
| Full fuel cut | `fuel/cutSource` (bitfield) | Reasons for a complete fuel cut |
| Ignition | `ignition/angle/source`, `ignition/corrections/source` (bitfield) | Who sets or corrects the angle |
| DBW | `dbw/target/source`, `dbw/target/corrections` (bitfield) | Who sets the DBW target, who limits it |

- Every strategy that wants a cut is a candidate; the one with the highest cut value becomes the source
  [help: engine#cylinderCutCandidates]. Strategies do not add up: two requests of 40 % give 40 %, not 80 %.
- `trigger/executedSparkCut` and `trigger/executedFuelCut` flag, per cylinder, which events were really cut
  [help: trigger#executedSparkCut] [help: trigger#executedFuelCut].
- Each strategy also logs its own state (sections 3-6 and [motorsport.md](motorsport.md)).
- `default.emuprologpreset` logs all of the above at 10 Hz, the `engine/protection` states at 5 Hz, and reset and
  chip channels mostly at 1 Hz [client: Resources/LogPresets/default.emuprologpreset].
- On the EMU stream (CAN) only coarse flags exist: Error Flag and FLAGS1 [pdf: guide p78] [pdf: guide p79]; see
  [can.md](can.md).

## 2. Cut and override source lists

`engine/cylinderCutSource`, `eCylindersCutSource` (one value): 0=None; 1=Down-shift RPM matching; 2=Gear shift;
3=Traction control; 4=Pit limiter; 5=Launch control; 6=Anti-lag; 7=Max speed limiter; 8=Cranking; 9=RPM limiter;
10=Overboost protection; 11=Rolling launch control; 12=Injector duty cycle high; 13=Overrun
[enum: eCylindersCutSource].

`engine/cylinderCutCandidates`, `eCylindersCutCandidates` (bitfield, bit number): 0=Down-shift RPM matching;
1=Gear shift; 2=Traction control; 3=Pit limiter; 4=Launch control; 5=Anti-lag; 6=Max speed limiter; 7=Cranking;
8=RPM limiter; 9=Overboost protection; 10=Rolling launch control; 11=Injector duty cycle high; 12=Overrun
[enum: eCylindersCutCandidates]. Bit n = source n+1.

`fuel/cutSource`, `eFuelCutSource` (bitfield): 0=Cranking; 1=Overrun; 2=Hard RPM limit; 3=Boost limit; 4=DBW
safety check; 5=Stop engine switch; 6=Oil pressure protection; 7=Lambda guard; 8=High pressure fuel pump cranking;
9=High pressure fuel pump diagnostics; 10=Delayed turn off [enum: eFuelCutSource].

`ignition/angle/source`, `eIgnitionAngleSource`: 0=Ignition table; 1=Overrun; 2=Idle; 3=Cranking; 4=Anti-lag;
5=Launch control; 6=Ignition lock [enum: eIgnitionAngleSource].

`ignition/corrections/source`, `eIgnitionCorrectionSource` (bitfield): 0=Ramping; 1=Coolant temperature; 2=Intake
charge temperature; 3=Knock detection; 4=Nitrous; 5=Traction control; 6=Pit limiter; 7=Max Speed limiter; 8=Gear
shift; 9=Down-shift RPM matching; 10=RPM limit; 11=VVT switched; 12=Custom; 13=Rolling launch Control
[enum: eIgnitionCorrectionSource].

`dbw/target/source`, `eDbwTargetSource`: 0=Accelerator translation; 1=Accelerator blend after idle; 2=Idle control;
3=Cranking idle air flow; 4=Anti-lag; 5=Cruise Control; 6=Overrun [enum: eDbwTargetSource].
DBW limits and corrections show in `dbw/target/corrections`, `eDbwTargetCorrections` (bitfield): 0=Launch control;
1=Max speed limiter; 2=Pit limiter; 3=Gear shift; 4=External torque modify; 5=Traction control; 6=RPM limiter;
7=Rolling launch control [enum: eDbwTargetCorrections]. `dbw/target/unlimited` is, by its name, the target before
limits; the help does not say [def: dbw/target/unlimited].

Cut type everywhere: `eCylindersCutType` 0=Ignition and fuel, 1=Only fuel, 2=Only ignition; cut mode
`eFuelSparkCutMode` 0=Percent, 1=Automatic [enum: eCylindersCutType] [enum: eFuelSparkCutMode].

## 3. RPM limiter (soft and hard)

Scope `engine/rpmLimiter` [def: engine/rpmLimiter]. A soft limiter driven by `error`, plus a hard fuel cut.

| Item (id) | Unit, default | Note |
| --- | --- | --- |
| `target` (channel) | rpm | `targetBase` + `targetCorrection` [help: engine#rpmLimiter/targetCorrection] |
| `targetBase` | rpm, 1000-20000; default 3500 / 5000 / 5000 / 3500 at CLT 70.0 / 71.0 / 104.0 / 105.0 °C | Lower limit cold and hot [help: engine#rpmLimiter/targetBase] |
| `targetCorrection` | rpm, -2000 to +2000, no axis | Offset; user picks the axis |
| `error` (channel) | rpm | sign: see below |
| `minError` "Min RPM error" | -500 rpm (-2000 to 0) | Error at which the strategy may start [help: engine#rpmLimiter/minError] |
| `dbwTargetLimit` | %, default 100.0, X error -500 -200 0 200 | DBW target capped while active [help: engine#rpmLimiter/dbwTargetLimit] |
| `ignAngleCorrectionBase` | °ADV, -120 to 0, default 0, X error | Rate limited by `ignAngleCorrRetardRateMax` / `...AdvanceRateMax`, 3.00 °/rev each |
| `cylinderCutBase` | %, default 0, X error -500 0 200 | Rate `cylinderCutRateMax` 3.00 %/rev |
| `cylinderCutMode` | 0=Percent (default), 1=Automatic | Automatic hides the base table and rate [def: engine/rpmLimiter] |
| `cylinderCutType` | default 0 = Ignition and fuel | |
| `hardFuelCutTarget` | rpm, default 4000 (1000-20000) | Above this: complete fuel cut [help: engine#rpmLimiter/hardFuelCutTarget] |

Error sign: the vendor files contradict each other. The help gives error = target - RPM
[help: engine#rpmLimiter/error]. The definition and the base maps read the other way: `minError` may only be 0 or
negative (default -500) [def: engine/rpmLimiter/minError], and in all 9 base map projects the cell at the most
negative error is neutral (cut 0 %, retard 0) while cut is non-zero at error 0, for example B48 cut 0 % at -500 and
-250, 75 % at 0, 100 % at +200 [maps: BMW B48B20A Gen 1]. B48, B58, Mini and the four LT1/LT4 projects rise
steadily towards positive error; S54 (cut peaks 85 % at -100, 41 % at +50) and S65 (retard back to 0 at +50) do not
[maps: BMW S54B32] [maps: BMW S65B40]. These tables only make sense if error = RPM - target (positive = over the
limit), the sign the pit limiter and rolling launch help use [help: sport#pitLimiter/speedLimitError]. The sign is
unsettled until a log shows it: `engine/rpmLimiter/error` turns positive (RPM - target) or negative (target - RPM)
when `engine/rpm` passes `engine/rpmLimiter/target` (all three in `default.emuprologpreset`). Judge no limiter
table before that.

Defaults of a new project: soft limiter does nothing (cut 0, retard 0, DBW 100 %), so the only rev protection is
the hard fuel cut at 4000 rpm, which sits below the warm soft target of 5000 rpm [def: engine/rpmLimiter].

State `engine/rpmLimiter/state`, `eRpmLimiterState`: 0=Inactive; 1=Active - base table target source; 2=Active -
injector DC protection target source; 3=Active hard limit; 4=Restore [enum: eRpmLimiterState]. Restore is not
explained. Hard limit also sets `fuel/cutSource` bit 2. Firmware 99.0 fixed the DBW target during hard fuel cut
[pdf: changelog p40]; Automatic mode came in 230.5 [pdf: changelog p10]. Ignition correction bit 10 "RPM limit"
and cut source 9 identify it in a log.

## 4. Engine protection: oil pressure, lambda guard, injector duty cycle

Scope `engine/protection`; all three off by default [def: engine/protection].

Oil pressure. Can stop the engine with a fuel cut when oil pressure is out of range
[help: engine#protection/Oilpressure].

| Item (id) | Default | Note |
| --- | --- | --- |
| `oilPressEnable` | 0 | |
| `oilPressMin` table | 200 / 200 / 300 kPa at 500 / 2000 / 4000 rpm | below for longer than the delay = active [help: engine#protection/oilPressMin] |
| `oilPressMax` | 700.0 kPa | above for longer than the delay = active |
| `oilPressDiagDelay` | 1.0 s | |
| `oilPressEngRuntimeMin` | 5.0 s | blocked before this runtime |
| `oilPressResetMethod` | 0 | `eEngProtOilPressResetMethod`: 0=After pressure is back; 1=After engine stop; 2=After ECU power cycle |

The definition unit is kPa while `sensors/oilPress` reads kPa g [def: sensors/oilPress]; gauge comparison is the
likely reading but is not stated. The low pressure switch (`switches/oilPressureLow`, source
`eOilPressureSwitchSource`: 0=None, 1=Input, 2=Custom channel, 3=Vehicle specific CAN Stream, 4=Oil pressure
sensor, 5=CAN I/O; sensor threshold default 500 kPa g, hysteresis 50) also triggers the protection (state 4), since
110.5 [enum: eOilPressureSwitchSource] [def: switches/oilPressureLow] [pdf: changelog p29].
State `eEngProtOilPressState`: -2=Blocked: sensor error; -1=Blocked: engine runtime low; 0=Disabled; 1=Inactive;
2=Active: pressure low; 3=Active: pressure high; 4=Active: low pressure switch [enum: eEngProtOilPressState].
Fuel cut bit 6.

Lambda guard. Fuel cut when measured lambda is too lean against target [help: engine#protection/Lambdaguard].
Lambda error = lambda - lambda target (positive = lean) [help: engine#protection/lambdaGuardErrorMax].

| Item (id) | Default |
| --- | --- |
| `lambdaGuardEnable` | 0 |
| `lambdaGuardErrorMax` table (no default axis) | 0.10 λ (0-2.50) |
| `lambdaGuardEngRpmMin` / `...MapMin` / `...TpsMin` | 3000 rpm / 100 kPa / 50 % (blocked below) |
| `lambdaGuardEngRuntimeMin` | 5.0 s |
| `lambdaGuardDiagDelay` | 1.0 s lean before acting |
| `lambdaGuardRecoverDelay` | 1.0 s after blocking conditions end before unlocking |
| `lambdaGuardResetMethod` | 0; `eEngProtResetMethod` 0=After accelerator release, 1=After ECU power cycle |
| `lambdaGuardApsThreshold` | 10 % (release below this resets) |

State `eEngProtLambdaGuardState`: -6=Blocked: cylinders cut; -5=Blocked: fuel cut; -4=Blocked: throttle position
low; -3=Blocked: manifold pressure low; -2=Blocked: engine RPM low; -1=Blocked: engine runtime low; 0=Disabled;
1=Inactive; 2=Active [enum: eEngProtLambdaGuardState]. By the state names any cylinder cut or fuel cut blocks it,
so it does not watch while launch, ALS, gear shift, traction control or overrun is cutting.
Fuel cut bit 7. Added in 96.0 [pdf: changelog p43].

Injector duty cycle. Overrides the RPM limiter target when any injector exceeds the maximum duty cycle
[help: engine#protection/Injectorsdutycycle]. `injDcEnable` 0, `injDcMax` 100 %, `injDcDiagDelay` 1.0 s (min 0.1),
`injDcResetMethod` (`eEngProtResetMethod`, default 0), `injDcApsThreshold` 10 % [def: engine/protection]. The RPM
value it imposes is not documented. Signs in a log: `rpmLimiter/state` 2, cylinder cut source 12 "Injector duty
cycle high". State `eEngProtInjDcState`: 0=Disabled; 1=Inactive; 2=Active: engine RPM limiter override
[enum: eEngProtInjDcState]. Added in 96.0 [pdf: changelog p43]; since 261.0 it keeps monitoring after activation
and has the selectable reset method [pdf: changelog p5].

## 5. Overboost protection

Group `boost/groupOverboostProtection`, ids directly under `boost` in project files [def: boost]. Fuel cut when boost
is too high for a set time [help: boost#Groupoverboostprotection].

| Item (id) | Default |
| --- | --- |
| `protectEnable` | 1: on by default, also in a project with `boost/mode` 0 (Disabled) |
| `protectMAPLimit` "Manifold pressure limit" | 250.0 kPa absolute MAP [help: boost#protectMAPLimit] |
| `protectLimitRelative` "Above pressure target limit" | 50.0 kPa g above the boost target (0-500.0) [help: boost#protectLimitRelative] |
| `protectFuelCutDelay` | 200 ms (raw 100, divider 0.5) that the limit may be exceeded [help: boost#protectFuelCutDelay] |
| `protectFuelCutDuration` | 200 ms cut held after tripping [help: boost#protectFuelCutDuration] |
| `protectUseSoftFuelCut` | no `default=` (0, off); on hides delay and duration and shows `protectSoftFuelCutPressureRange` 20.0 kPa (since 100.0 [pdf: changelog p37]) |

Channels `protectLimitState` and `protectFuelCut` (%). State `eOverboostProtectionState`: 0=Inactive; 1=Armed -
manifold pressure limit; 2=Armed - above target limit; 3=Active fuel cut - manifold pressure limit; 4=Active fuel
cut - above target limit; 5=Active soft fuel cut - manifold pressure limit; 6=Active soft fuel cut - above target
limit [enum: eOverboostProtectionState]. Shows as fuel cut bit 3 "Boost limit" and cylinder cut source 10. The
whole group is hidden when `boost/mode` = 0 (Disabled) [def: boost]; whether it still acts then is not documented.
Soft cut behaviour inside the pressure range is not described.

## 6. Other cuts and limits

- Max speed limiter, `vehicle/speedLimiter` (off by default): error-based DBW limit, ignition correction and cut
  like the pit limiter; target 250 km/h [def: vehicle/speedLimiter]. Cut source 7 and ignition correction bit 7
  "Max speed limiter" belong to this strategy by name only [assumed]. See [drivetrain.md](drivetrain.md) section 10.
- Overrun, `overrun` (off by default, on in all 9 base map projects): own ignition override, fuel correction
  (default -100 %), cylinder cut (type default 2) and DBW override; cut source 13, fuel cut bit 1
  [def: overrun] [maps: BMW S54B32]. See [fuel.md](fuel.md).
- Cranking: cut source 8 and fuel cut bit 0 [enum: eCylindersCutSource] [enum: eFuelCutSource].
- DBW safety check: fuel cut bit 4; details in [dbw.md](dbw.md).
- Stop engine switch (`switches/stopEngine`): fuel cut bit 5 [def: switches/stopEngine] [enum: eFuelCutSource].
- Delayed turn off: fuel cut bit 10 while the ECU stays on after ignition off [enum: eFuelCutSource]
  [help: ecu#delayedTurnOff].
- GDI high pressure pump: fuel cut bits 8 and 9; over-max and over-margin pressure protection since 215.0
  [pdf: changelog p21]. See [fuel.md](fuel.md).
- EGT: no EGT cut exists. EGT acts through a lambda target correction (bit 4 "Exhaust gas temperature"), boost target
  limits (`boost/target/pressure/limitEgt`) and the EGT maximum of ALS, launch and rolling launch
  [enum: eLambdaTargetCorrectionSource] [def: boost/target]. See [lambda.md](lambda.md), [boost.md](boost.md).
- Coolant: no coolant cut. Coolant acts through the RPM limiter target table (X = CLT), ignition correction bit 1,
  boost target limit `limitClt` and the sport CLT windows [def: engine/rpmLimiter/targetBase].
- Fuel pressure: no fuel pressure cut in `engine/protection`; the EMU stream has ERR_FPR "Fuel pressure relative
  error" [pdf: guide p79]. See [fuel.md](fuel.md).

## 7. What the base maps switch on

9 project files in 7 base maps (Camaro and Corvette each hold LT1 and LT4). Saved by clients 0.216 (S54, S65),
0.225 (Mini, variant 8), 0.232 (B48, B58) and 0.261.5 (LT1/LT4); read with 261.5 scaling [maps: BMW S54B32].

| Setting | On in | Which |
| --- | --- | --- |
| Oil pressure protection | 4 of 9 | B58, S54, Camaro LT4, Corvette LT4 |
| Lambda guard | 3 of 9 | B58, S54, Mini R56 |
| Injector DC protection (90 %) | 7 of 9 | all but S54, S65 |
| Overboost protection | 9 of 9 | also the 4 with boost mode 0 (Disabled): S54, S65, Camaro LT1, Corvette LT1 |
| Oil pressure low switch source 4 (sensor) | 5 of 9 | S65, all LT1/LT4; Mini uses 1 (Input) |
| Traction control | 1 of 9 | S65 |
| Max speed limiter | 0 of 9 | |

RPM limiter in the base maps:

| Map | Soft target (warm) | Hard fuel cut | Cut mode / type | `minError` |
| --- | --- | --- | --- | --- |
| BMW B48B20A | 6700 | 7200 | Percent / Only ignition | -200 |
| BMW B58TU | 6900 | 7200 | Percent / Ignition and fuel | -75 |
| BMW S54B32 | 8100 (5500 at 66.7 °C and below; 7500 / 6508 / 5500 at 106.7 / 113.3 / 120 °C) | 8350 | (not saved) / Only fuel | -100 |
| BMW S65B40 | 8300 (7000 at 120 °C) | 8350 | (not saved) / Only fuel | -100 |
| LT1 / LT4 (all 4) | 6700 | 6700 | Automatic / Only ignition | -200 |
| Mini R56 N14 | 6700 (3200 at 125 °C) | 6900 | (not saved) / Ignition and fuel | -500 |

Oil pressure minimum where enabled: S54 50/100/150 kPa, B58 120/200/300 kPa, LT4 100/150/200 kPa at
500/2000/4000 rpm. Lambda error max: S54 0.08, B58 0.10, Mini 0.06. Overboost `protectMAPLimit` /
`protectLimitRelative`: B48 210.0 / 30.0, B58 210.0 / 25.0 (soft cut on), Mini 220.0 / 25.0, LT4 200.0 / 10.0,
S65 400.0 / 50.0, S54 and LT1 left at 250.0 / 50.0 kPa [maps: BMW S54B32] [maps: BMW B58TU Gen 2]
[maps: Mini R56 N14] [maps: Camaro Gen6 LT1 LT4]. Settings missing from an older file get the client default on
load (not documented; check with `emupro_project.py show`).

## 8. Check engine light

Channel `engine/checkLight` (bool) and `engine/checkLightSource` (`eCheckLightSource`): 0=None; 1=Engine coolant
temperature; 2=Intake air temperature; 3=Manifold absolute pressure; 4=Lambda sensors; 5=Knocking; 6=Flex fuel;
7=Throttle; 254=Custom [enum: eCheckLightSource]. Only one source shows at a time: the first active in list order
[help: engine#checkLightSource].

Per-source enables (since 261.0 [pdf: changelog p5]), all default 1: `checkLightCLT`, `checkLightIAT`,
`checkLightMAP`, `checkLightLambda`, `checkLightKnock` (lights when knock control takes action),
`checkLightFlexFuel`, `checkLightThrottle` (any pedal error and DBW throttle 1 or 2 errors); `checkLightCustom` is a
channel [def: engine/checkLight] [help: engine#checkLightKnock] [help: engine#checkLightThrottle]. No oil pressure,
lambda guard or overboost source exists; use the custom channel. The LT1/LT4 maps switch knock off
[maps: Camaro Gen6 LT1 LT4].

## 9. Sensor failure: diagnostics and fail-safe values

Analog sensors have `validVoltageMin` / `validVoltageMax` (default 0.10 V / 4.90 V) and a `failSafe` value. Out of
the window, or with the error channel of a custom source non-zero, the sensor reads the fail-safe value
[help: sensors#clt/validVoltageMin] [help: sensors#clt/errorChannel]. The fail-safe is also used when the
diagnostics read Unused [help: sensors#clt/failSafe]: an unconfigured sensor reports its fail-safe, not zero.

Diagnostics `eSensorDiagnostics`: -8=Error: CAN IO error; -7=Error: SENT error; -6=Error: custom value too low;
-5=Error: custom value too high; -4=Error: error channel true; -3=Error: voltage too low; -2=Error: voltage too
high; -1=Error: general; 0=Unused; 1=OK [enum: eSensorDiagnostics]. Oil level and oil temperature use
`ePULSSensorDiagnostics` (adds -9 PWM signal wrong, -8 signal timeout) [enum: ePULSSensorDiagnostics]. TPS and APS
have their own lists with main/check signal errors (`eTpsDiagnostics`, `eApsDiagnostics`); see [dbw.md](dbw.md).

| Sensor (`sensors/...`) | Fail-safe default |
| --- | --- |
| `clt`, `iat`, `oilTemp`, `fuelTemp`, other temperatures | 20.0 °C |
| `cylHeadTemp` | 100.0 °C |
| `map/sensor`, `baroPress`, `preThrottlePress` | 100.0 kPa |
| `oilPress`, `fuelPress` (override 300 kPa), `coolantPress` | 0 kPa except fuel 300 |
| `fuelHighPress1/2` | 50.0 bar g |
| `maf` | 0.0 g/s |
| `flexFuel` | 85.0 % ethanol, 20.0 °C |
| `lambda1..4` | 0.980 λ, also during sensor warm-up [help: sensors#lambda0/failSafe] |
| `oilLevel` | 20 % |
| `aps`, `tps` | no fail-safe value; handled by DBW diagnostics |

[def: sensors] [client: Xml/PRO/Project/project0_261_05.xml]. With oil pressure in error the oil protection is
blocked (state -2), not tripped [enum: eEngProtOilPressState]. MAP fail-safe 100.0 kPa means that with a MAP-based
load a boosted engine with a failed MAP sensor fuels as if at about atmospheric pressure. Error Flag bits on the
EMU stream: 0 ERR_CLT, 1 ERR_IAT, 2 ERR_MAP, 3 ERR_WBO, 4 ERR_EGT1, 5 ERR_EGT2, 6 ERR_ALARM (EGT max too high),
7 KNOCKING, 8 FFSENSOR, 9 ERR_DBW, 10 ERR_FPR [pdf: guide p79].

## 10. Battery, ECU errors and resets

- `ecu/batteryVoltage` (V, divider 100) is filtered by `batteryVoltageFilter` (default 30 ms, raw 15, divider 0.5,
  range 0-30 ms); `batteryVoltageUnfiltered` is raw [def: ecu] [help: ecu#batteryVoltage].
- Operating voltage 6-22 V, transient immunity to ISO 7637 [pdf: manual p4]. No over- or under-voltage cut or
  limit exists in the definition or help. Injector and coil voltage compensation: [fuel.md](fuel.md),
  [ignition.md](ignition.md).
- Reset group: `ecu/resetDetector`, `resetCount`, `resetCause` (`eResetCause` bitfield: 0=POR; 1=BOD; 2=EXT; 3=WDT;
  4=JTAG; 5=BOD33; 6=CLIENT; 7=CPUERR), `resetWatchdogTag` [def: ecu] [enum: eResetCause]. The help has no text for
  these. By common microcontroller naming BOD/BOD33 are brown-out (supply dip) bits and WDT the watchdog; a step in
  `resetCount` mid-log means the ECU restarted. Firmware 115.2 and 116.2 fixed watchdog resets from H-bridge initialisation [pdf: changelog p24]
  [pdf: changelog p25].
- Chip states: `ecu/knockChipState` (`eKnockChipState` -2=Chip error, -1=SPI error, 0=OK), injector and auxiliary
  driver chips `eMC33816ChipState` (-4=Driver error, -3=Checksum error, -2=Self-test error, -1=SPI error, 0=OK),
  `ecu/boardGpioState` (bits 0-3 = Chip 1-4 error) [enum: eKnockChipState] [enum: eMC33816ChipState]
  [enum: eBoardGpioState].
- H-bridge state `eHbridgeErrors` bits: 0 Write error; 1 Wrong chip ID; 2 Current limit; 3 Current reduction;
  4 Overtemperature; 5 Outputs disabled; 6 Short to battery OUTA; 7 Short to ground OUTA; 8 Short to battery OUTB;
  9 Short to ground OUTB; 10 Short across load; 11 Undervoltage; 12 Open load (hbridge); 13 Open load OUTA; 14 Open
  load OUTB [enum: eHbridgeErrors]. See [hardware.md](hardware.md).
- `ecu/boardTemperature` (°C) has no limit action in the definition.

## 11. Contradictions in the vendor files

- RPM limiter error sign: help formula target - RPM versus the definition limits and all base maps (section 3);
  unsettled until a log shows it.
- Names below: the client and a project show the definition text, not the help's.
- Help enum names that do not exist in the definition: `eCylinderCutType` (is `eCylindersCutType`),
  `eCylinderCutSource` (`eCylindersCutSource`), `eCylinderCutCandidates` (`eCylindersCutCandidates`),
  `eEngProtLambdaGuardResetMethod` (`eEngProtResetMethod`) [help: engine#cylinderCutSource]
  [help: engine#protection/lambdaGuardResetMethod]. These are names from older definitions (the first three last in
  `project0_100.xml` / `log0_100.xml`, the last in `project0_232.xml`); the 100.0 cut source list stops at
  10=Overboost protection and spells "PIT Limiter", "Anti lag". Read numbers and texts from the 261.5 lists above.
- Help item `rpmLimiter/minError` is named "Min rpm error"; the definition says "Min RPM error".
- Help names `protectLimitRelative` "Above target limit"; the definition says "Above pressure target limit"
  [help: boost#protectLimitRelative].
- Software guide p79: Error Flag bit 2 ERR_MAP is described as "Intake air temperature sensor failed" (copy error)
  [pdf: guide p79].
- `injDcResetMethod` and `injDcApsThreshold` help bodies are placeholders ("This is a variable")
  [help: engine#protection/injDcResetMethod].

## Flaws to look for

- `hardFuelCutTarget` below or equal to the warm `targetBase` value: the hard cut acts before or with the soft
  limiter (default project: 4000 against 5000). LT1/LT4 maps set both to 6700 (sections 3, 7).
- Soft limiter tables all at default (cut 0, retard 0, DBW 100 %): only the hard fuel cut limits RPM.
- Soft limiter tables shaped for the sign the log does not show (more cut on the side where RPM is below target):
  the limiter cuts below the target and releases above it. Check the log sign first (section 3).
- `targetBase` axis on CLT with a cold value higher than the warm value, or a CLT fail-safe of 20.0 °C landing in a
  low-limit cell after a CLT sensor fault.
- Oil pressure protection on with `oilPressMin` table left at 200/200/300 kPa on an engine that idles below 200 kPa:
  cut after `oilPressEngRuntimeMin` + delay. Reset method 2 then needs a power cycle.
- Oil pressure sensor not configured (diagnostics Unused): protection blocked, state -2; fail-safe 0 kPa never
  trips it.
- Lambda guard on with `lambdaGuardErrorMax` 0.10 and no axis: one value for all loads. Blocked whenever any cut is
  active (state -6/-5), so it never covers launch, ALS or gear shifts.
- Injector DC protection off on a car whose injectors reach high duty cycle; or `injDcMax` 100 %, which never trips.
- Overboost `protectMAPLimit` below the boost target plus margin, or at or above the MAP sensor's full scale: the cut
  needs pressure above the limit, so the default 250.0 kPa never trips on a 250 kPa sensor [help: boost#protectMAPLimit];
  `protectLimitRelative` 50.0 kPa g on a low-boost car.
- Overboost on with boost mode Disabled (group hidden in the client): behaviour not documented, values unchecked.
- Check light `checkLightKnock` = 0 and no custom channel: knock action and protections give no driver warning.
- `resetCount` increasing in a log, or `resetCause` with BOD/BOD33 bits: supply dips or wiring; with WDT: firmware or
  driver fault. Compare `ecu/batteryVoltageUnfiltered` at that moment.
- `cylinderCutCandidates` shows a bit set while `cylinderCutSource` names another strategy: a higher request won.
  Two strategies cutting at once do not add.
- `engine/cylinderCutSource` 13 (Overrun) or `fuel/cutSource` bit 1 at ALS exit by the ALS button although
  `overrun/enable` = 0, on firmware 230.5-261.0: known bug fixed in 261.1 [pdf: changelog p4]; see
  [motorsport.md](motorsport.md).
