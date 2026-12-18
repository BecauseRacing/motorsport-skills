# EMU PRO: lambda, trims and VE correction

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Lambda inputs: sources and common settings
- 2. Internal LSU 4.9 controllers and heaters
- 3. External and CAN sensors, calibration
- 4. Sensor to cylinder assignment
- 5. Lambda target table and corrections
- 6. Short term trim
- 7. Long term trim
- 8. Lambda sweep
- 9. Lambda guard and check light (sensor side)
- 10. VE Tuner
- 11. Correcting VE from a log
- 12. Base maps as observations
- Flaws to look for

Fuel model, VE tables and injectors: [fuel.md](fuel.md). Cranking lambda and fuel film: [fuel-start.md](fuel-start.md).
Lambda guard action and reset: [protection.md](protection.md). CAN receive setup: [can.md](can.md); the Lambda to CAN
module: [shared-can-modules.md](shared-can-modules.md). Wiring: [pinouts.md](pinouts.md). Log files: [logging.md](logging.md).
Shown value = raw / `divider`. `emupro_project.py explain <id>` prints a definition entry.

## 1. Lambda inputs: sources and common settings

Up to four lambda inputs `sensors/lambda1`..`lambda4` (struct `eLambdaConfig`); two internal LSU 4.9
controllers [def: sensors/lambda] [pdf: manual p5]. `source` (`eLambdaSource`) [enum: eLambdaSource]:

| Value | Option text | Uses |
| --- | --- | --- |
| 0 | None | - |
| 39 | Internal controller 1 | LSU 4.9 on WBO 1 pins |
| 40 | Internal controller 2 | LSU 4.9 on WBO 2 pins |
| 41 | External controller analog input | `analogInput`, `calibration`, `errorChannel`, `warmupChannel` |
| 42 | External controller custom voltage channel | `customChannel` (volts), `calibration`, error and warm-up channels |
| 43 | External controller custom value channel | `customChannel` (λ), error and warm-up channels |

[def: sensors/lambda1/source] Option 102 "Analog narrowband" is commented out of `eLambdaSource` in every definition
from 100 on (present in 090-099); `nbHeaterOutput` and a `source==102` rule remain in the struct but cannot be
selected in 261.5 [def: sensors/lambda1/nbHeaterOutput].

| Id | Meaning | Unit, range | Default |
| --- | --- | --- | --- |
| `filter` | averaging time of the readings | ms, /0.5, 0-30 | 30 |
| `failSafe` | value shown on sensor failure and during warm-up | λ, /1000, 0-2.000 | 0.980 |
| `calibration` | λ over input voltage (sources 41, 42) | λ, /100, 0-2.50 | 1.00 flat |

[def: sensors/lambda1/filter] [help: sensors#lambda0/filter] [help: sensors#lambda0/failSafe]
- `filter` stores raw 15 for 30 ms (divider 0.5) [def: sensors/lambda1/filter] [maps: Camaro Gen6 LT1 LT4].
- The failSafe value 0.980 appears in the log while the sensor warms up or fails. It is not a reading: drop those
  samples by `diagnostics`.
- Channels: `sensors/lambdaN` (λ, /1000, 25 Hz default), `unfiltered` (5 Hz), `voltage` (V, /819),
  `diagnostics` [def: sensors/lambda1/unfiltered].
- `diagnostics` (`eLambdaDiagnostics`): -6 "Error: custom value too low", -5 "Error: custom value too high", -4
  "Error: error channel true", -3 "Error: voltage too low", -2 "Error: voltage too high", -1 "Error: general",
  0 "Unused", 1 "Not ready", 2 "OK" [enum: eLambdaDiagnostics]. Diagnostic channel since 100.0 [pdf: changelog p37].

## 2. Internal LSU 4.9 controllers and heaters

Hardware: two separate controllers, LSU 4.9 only, on both PRO-8 and PRO-16; heaters on Auxiliary outputs 1-4
[pdf: pinout16 p3] [pdf: pinout8 p3]. No LSU 4.2 or ADV option exists in the definition. Pins: [pinouts.md](pinouts.md).

`resources/lambdaControllers` items 1-2 (struct `eLambdaController`) [def: resources/lambdaControllers]:

| Id | Meaning | Default |
| --- | --- | --- |
| `wbHeaterOutput` | 0 "None", 27-30 "Auxiliary 1"-"Auxiliary 4" | 0 |
| `enableHeaterWithoutRPM` | heat the sensor with the engine stopped | 0 |
| `diagDelay` | diagnostic delay, ms, 0-2000 | 100 |
| `heaterKP` / `heaterKI` / `heaterKD` / `heaterILimit` | heater PID (no unit given) | 5 / 20 / 0 / 500 |

[enum: eLambdaControllerHeaterOutputIdx] [def: resources/lambdaControllers/wbHeaterOutput]
- With `enableHeaterWithoutRPM` off the heater waits for RPM; the help gives no text for it, so the behaviour is
  inferred from the name.
- Channels: `uaVoltage`, `urVoltage` (V), `nernstRi` (Ohm), `nernstTemp` (°C), `heaterState`, `heaterDC` (%, /10),
  `lambda`, `diagnosticFlags`, PID terms [def: resources/lambdaControllers/nernstRi].
- `heaterState` (`eLambdaHeaterState`): 0 "Off", 1 "Start cond water", 2 "Cond water", 3 "Start ramp up", 4 "Ramp up",
  5 "Full power", 6 "Regulation" [enum: eLambdaHeaterState]. A reading is usable in state 6 only
  [assumed; the VE Tuner reads heater state for validation [pdf: howto-ve p8]].
- `diagnosticFlags` (bits, `eLambdaControllerDiagFlags`): 0 VUB_lowVoltage, 1-3 VM short VCC/open/short GND,
  4-6 UN, 7-9 IAIP, 10 Heater_shortVCC, 11 Heater_openLoad, 12 Heater_shortGND [enum: eLambdaControllerDiagFlags].
  Chip state `ecu/lambdaChip1State`: 0 "OK", -1 "SPI error", -2 "Check ID error" [enum: eLambdaChipState].
- Neither the definition nor the help has a free-air calibration, a pump-current trim or an LSU 4.9 RCAL setting.
- The heater PID gains have no help text; leave the defaults unless the heater state hunts.

## 3. External and CAN sensors, calibration

- External analog (41): pick the analog input and fill `calibration` (λ over voltage, X `voltage` 0-5 V). The default
  is a flat 1.00, so an uncalibrated input reads 1.00 at any voltage [def: sensors/lambda1/calibration].
- CAN lambda: there is no native Lambda to CAN source. Receive the frame as a CANbus Receive channel in the
  Project Tree and select source 43 with that channel; set the error and warm-up channels from the same frame
  [enum: eLambdaSource] [def: sensors/lambda1/customChannel]. ECUMaster's example scales the Lambda to CAN
  value with factor 0.001, offset 0 [pdf: guide p46]. Custom voltage (42) and value (43) sources arrived in 100.0
  [pdf: changelog p37]; the VE Tuner accepts external controllers since 216.0.2 [pdf: changelog p19].
- A CAN or analog controller has its own delay and filtering; add it to the trim lambda delay (section 6) [assumed].

## 4. Sensor to cylinder assignment

`sensors/cylinderLambda` gives each cylinder a sensor: 0 "None", 1-4 "Lambda 1"-"Lambda 4" [def: sensors/cylinderLambda]
[enum: eLambdaSensor]. Short term trim has two correction channels; per the VE Tuner how-to, Lambda 1 pairs with
"Short term trim Correction 1" and Lambda 2 with "Correction 2" [pdf: howto-ve p6]. Short term trim (STT) state -17 "Blocked: No lambda
assignment" exists [enum: eShortTermFuelTrimState]; that it means no cylinder is assigned to that trim's sensor is
[assumed] from the name. How sensors 3 and 4 enter the trim is not documented. VE banks (`engine/volumetricEff/cylinderBank`) are assigned separately: keep both maps
consistent.

## 5. Lambda target table and corrections

| Id | Unit, divider | Range | Default |
| --- | --- | --- | --- |
| `fuel/lambdaTarget/base` | λ, /1000 | 0.500-6.000 | 1.000, 9x9; default axes X efficiency load, Y RPM |
| `fuel/lambdaTarget/minimum` | λ, /1000 | 0.500-6.000 | 0.500, scalar |
| `fuel/lambdaTarget/engCoolantTempCorr` | λ, /1000 | -1.000-0 | 0, 2 points over CLT |
| `fuel/lambdaTarget/intakeChargeTempCorr` | λ, /1000 | -1.000-0 | 0, over charge temp |
| `fuel/lambdaTarget/exhaustGasTempCorr` | λ, /1000 | -1.000-0 | 0, over `sensors/egtMax` |
| `fuel/lambdaTarget/customCorr` | λ, /1000 | -1.000-1.000 | 0, scalar |
| `vvt/switched/lambdaTargetCorr` | λ, /1000 | -2.000-2.000 | 0, over load |
| `sport/nitrous/maxLambdaTarget` | λ, /1000 | 0.500-6.000 | 0.850, with `useLambdaTargetLimit` |

[def: fuel/lambdaTarget/base] [def: fuel/lambdaTarget/engCoolantTempCorr] [def: vvt/switched/lambdaTargetCorr]
[def: sport/nitrous/maxLambdaTarget]
- `fuel/lambdaTarget` (λ, /1000) is the final target the fuel model uses [help: fuel#lambdaTarget]. Lower = richer.
- Corrections are in λ, so they add to the base [assumed from the unit]. CLT, charge and EGT corrections can only
  enrich (max 0). Range to 6.0 since 103.0, for hydrogen [pdf: changelog p32].
- `fuel/lambdaTarget/correctionsSource` bits (`eLambdaTargetCorrectionSource`): 0 VVT switched, 1 Nitrous limit,
  2 Coolant temperature, 3 Intake charge temperature, 4 Exhaust gas temperature, 5 Custom, 6 Minimum
  [enum: eLambdaTargetCorrectionSource]. That "Minimum" floors the final target is [assumed] from the source name;
  the help gives the table no text. Nitrous "Max lambda target" caps the target while nitrous is active: see
  [motorsport.md](motorsport.md).
- During cranking `cranking/lambdaTarget` replaces this target [help: cranking#lambdaTarget].
- The target is a fuel model input in every mode: with trims off, a target change moves fuel open loop.

## 6. Short term trim

`fuel/shortTermTrim`, off by default [def: fuel/shortTermTrim/enable]. The help has no text for the settings below;
names, units and ranges are from the definition.

| Id | Meaning | Unit, range | Default |
| --- | --- | --- | --- |
| `engRuntimeMin` | blocked before this runtime | s, 0-255 | 50 |
| `engRpmMin` / `engRpmMax` | suspended outside | rpm | 500 / 7000 |
| `effLoadMin` / `effLoadMax` | suspended outside | %, 0-1200 | 0 / 100 |
| `engRpmRateMax` / `engLoadRateMax` | transient limits | rpm/s, %/s | 2000 / 200 |
| `engCoolantTempMin` | blocked below | °C, -100-100 | 65 |
| `customChannel` | custom activation condition (232.0); state -16 when it blocks | channel | - |
| `recoveryDelay` | wait after a transient | s, /10, 0.1-5.0 | 1.0 |
| `correctionMax` / `correctionMin` | trim clamp | %, 0-30 / -30-0 | 10 / -10 |
| `lambdaDelay` | delay of the target, over `engine/exhaustMassFlow` | ms, 0-1000 | 500, 4 points |
| `pidProportionalGain` | over exhaust mass flow | %/λ, /10 | 20.0 |
| `pidIntegralGain` | over exhaust mass flow | %/(λ·s), /10 | 50.0 |
| `pidIntegralLimitMin` / `Max` | integral clamp | %, /10 | -20.0 / 20.0 |

[def: fuel/shortTermTrim/lambdaDelay] [def: fuel/shortTermTrim/pidProportionalGain] [pdf: changelog p7]
- Channels: `state1`/`state2`, `correction1`/`correction2`, `correctionAverage` (%, /10, 10 Hz default),
  `lambdaTarget` (λ), PID terms [def: fuel/shortTermTrim/correction$].
- `fuel/shortTermTrim/lambdaTarget` is the fuel lambda target delayed by `lambdaDelay` (fixed in 98.2, and for delays
  above 980 ms in 99.0); the trim compares the sensor with this delayed target [pdf: changelog p41] [pdf: changelog p40].
- PID gains became tables over exhaust mass flow (air + fuel g/s) in 111.0 [pdf: changelog p28]
  [help: engine#exhaustMassFlow]. Exhaust flow, not RPM, sets the transport delay.
- State (`eShortTermFuelTrimState`): 0 "Disabled", 1 "No trim", 2 "Positive trim", 3 "Negative trim", 4 "Maximum
  trim", 5 "Minimum trim"; suspended: -5/-6 RPM low/high, -7 load transient, -8 RPM transient, -9 fuel film active,
  -10 fuel cut, -11 cylinders cut, -14/-15 load low/high, -16 custom channel; blocked: -1 no lambda source, -2 lambda
  not ready, -3 CLT error, -4 CLT low, -13 runtime low, -17 no lambda assignment [enum: eShortTermFuelTrimState].
  -12 "Blocked: Recovery delay" was removed in 232.0 (commented out in the Log XML) although `recoveryDelay` remains,
  so which state shows the recovery wait is not documented [pdf: changelog p8].
- The trim returns to 0 % when blocked (98.1) [pdf: changelog p41]. Since 232.0 switching short or long term trim on
  or off no longer resets the fuel model [pdf: changelog p8].
- Sign: a positive trim adds fuel, so state 2 "Positive trim" should show while the sensor reads leaner than the
  target [assumed]. Test: log
  `correction1` against `sensors/lambda1 - shortTermTrim/lambdaTarget`.

## 7. Long term trim

- Storage: a correction table the same size as the main VE table. The ECU builds it while running by accumulating a
  small part of the short term trim over time, and writes it into permanent memory. It opens only as a panel through F9,
  search "Long term trim" [help: fuel#fuel]. The table has no entry in the definition XML
  [def: fuel/longTermTrim/enable], and none of the nine projects in the seven base maps contains it [maps: BMW S54B32]
  [maps: Camaro Gen6 LT1 LT4]. Whether a project read from an ECU carries the learned table is not documented:
  assume it lives in the ECU only. Applying it to VE is a manual step (section 11).

| Id | Group | Meaning | Unit, range | Default |
| --- | --- | --- | --- | --- |
| `enable` | - | on/off | bool | 0 |
| `engRuntimeMin` | activation | | s | 50 |
| `engCoolantTempMin` | activation | | °C | 65 |
| `acqShortTermCorrMin` | acquisition | "Short term correction min"; below it state -4 "Short term too low" | %, /10, 0-10.0 | 1.0 |
| `acqCustomCondition` | acquisition | channel | - | - |
| `corrEngRpmMax` | correction | apply only below | rpm | 7000 |
| `corrEffLoadMax` | correction | apply only below | %, 10-800 | 150 |
| `corrCustomCondition` | correction | channel | - | - |
| `gain` | - | learn rate | %/s, /10, 0.1-50.0 | 0.1 |

[def: fuel/longTermTrim/acqShortTermCorrMin] [def: fuel/longTermTrim/gain] [pdf: changelog p7] [pdf: changelog p8]
- The three groups (activation, acquisition, correction) and both state channels came in 232.0 [pdf: changelog p7].
- `acquisitionState` (`eLongTermAcquisitionState`): 1 "Active", 0 "Disabled", -1 "Blocked: Custom condition",
  -2 "Blocked: Engine runtime", -3 "Blocked: Engine coolant temp", -4 "Blocked: Short term too low".
  `correctionState` (`eLongTermCorrectionState`): 1 "Active", -1 custom condition, -2 runtime, -3 coolant, -4
  "Blocked: Engine RPM", -5 "Blocked: Efficiency Load" [enum: eLongTermAcquisitionState] [enum: eLongTermCorrectionState].
- `fuel/longTermTrim/correction` (%, /100) is the value applied now; it has no default log rate in the definition
  (base maps log it at 10 Hz) [def: fuel/longTermTrim/correction] [maps: BMW B58TU Gen 2].
- The learning law beyond "a small part of STT" with a `gain` in %/s is not documented, nor whether
  `acqShortTermCorrMin` compares the STT magnitude so that negative trims also learn [assumed: magnitude]. Test:
  hold STT near -2 % and watch `acquisitionState`. 230.5 fixed writes to a wrong cell [pdf: changelog p10].

## 8. Lambda sweep

`fuel/lambdaSweep`: `enable` (0), "Stoichiometric difference max" `stoichDiffMax` (%, 0-10, default 3), "Lean target"
1.030 and "Rich target" 0.970 (/1000, 0.900-1.100), "Lean duration" and "Rich duration" tables (ms, 10-2000, default
500, over RPM) [def: fuel/lambdaSweep/lambdaLeanTarget]. The help has no text beyond on/off: it alternates the target
between the two values for the set times near stoichiometric targets [assumed from the names]; its purpose
(catalyst operation) and exact activation are not documented. Leave it off when trimming or tuning VE.

## 9. Lambda guard and check light (sensor side)

Lambda guard (off by default) cuts fuel when lambda - target exceeds `engine/protection/lambdaGuardErrorMax`
(λ, /100, default 0.10) for `lambdaGuardDiagDelay` (default 1.0 s), above RPM, MAP and TPS minimums (defaults
3000 rpm, 100 kPa, 50 %); states and reset in [protection.md](protection.md) [help: engine#protection/Lambdaguard]
[help: engine#protection/lambdaGuardErrorMax] [def: engine/protection/lambdaGuardEngRpmMin].
Sensor dependence: it uses the measured lambda, so a sensor on fail-safe 0.980 against a rich target reads lean
(0.980 - 0.850 = 0.13 > 0.10). Whether the guard checks
`diagnostics` first is not documented. `engine/checkLightLambda` (default on) lights the check engine lamp on
lambda sensor errors [def: engine/checkLightLambda].

## 10. VE Tuner

Tool for building or improving the VE table from a log; panel on the FUEL desktop or Tools / VE Tuner
[pdf: howto-ve p2] [pdf: howto-ve p3]. Steps of the method:
1. Data: steady state at many load/RPM points, coolant at temperature, various gears and throttle; the lambda target
   table must be built first. Transients and a recovery time after them are rejected [pdf: howto-ve p2].
2. Settings window [pdf: howto-ve p4] [pdf: howto-ve p5]: lambda source (sensor 1, 2 or average 1&2), target table
   (Bank 1 or Bank 2), RPM, efficiency load and TPS ranges, minimum CLT, minimum samples per cell, log range (entire or
   selected). Transient filter: "Short term trim parameters" (uses the trim's rate limits and lambda delay) or "Manual
   parameters" (RPM rate max, load rate max, constant lambda delay, recovery delay) when the trim is not configured.
3. Trims [pdf: howto-ve p6]: with short term trim on, log its correction at 25 Hz or more (default is 10 Hz
   [def: fuel/shortTermTrim/correction$]); Lambda 1 uses Correction 1, Lambda 2 Correction 2, average uses Correction
   average. Apply or clear the long term trim before collecting data.
4. Views: Proposed VE, Lambda, Number of samples, Lambda difference, VE difference; cells without valid data are
   cross-hatched [pdf: howto-ve p2] [pdf: howto-ve p3].
5. Apply: select cells, "Apply selection 100%" copies the proposal, "Apply selection 50%" sets the mean of current and
   proposed. Fill unvisited cells by hand (E = Equalize), repeat per bank, clear the log, drive again
   [pdf: howto-ve p3] [pdf: howto-ve p7] [pdf: howto-ve p8].
6. Channels it reads [pdf: howto-ve p8]: Engine Cylinders Cut, Efficiency load and its Rate, RPM and RPM Rate,
   Volumetric efficiency (and Bank 1/2), Fuel Film State, Fuel Lambda target, Rail 1-3 Pulse width Average,
   Short term trim Correction average/1/2, Lambda controller 1-2 Heater state, Coolant temperature, Lambda 1-2,
   Throttle 1 position. Each must be in the log.
- History: tool added 100.0, rebuilt as a panel 102.0, two VE tables 103.0, external controllers 216.0.2, VE table
  edits handled 261.0.1, negative-value bug fixed 261.2.1 [pdf: changelog p38] [pdf: changelog p34] [pdf: changelog p32]
  [pdf: changelog p19] [pdf: changelog p6] [pdf: changelog p3]. The proposal formula is not published.

## 11. Correcting VE from a log

For a CSV export without the client, or to check the VE Tuner. The vendor files document the inputs, not the fuel
equation, so most steps are [assumed]; each says what confirms it.
1. Fuel per cylinder = air mass / (stoich x lambda target), times the percent corrections. Documented: the final
   target with VE, fuel and injector settings sets the pulse width; lower target = more fuel [help: fuel#lambdaTarget]
   [help: cranking#lambdaTarget]. The inverse proportionality is [assumed]. Test: with trims off, raise the target
   cell by 5 % at a steady point; `fuel/volume` should scale by 1/1.05.
2. Air mass is proportional to VE for load types 0-2; type 3 (MAF) does not use VE [help: engine#efficiencyLoadType].
   VE is a percentage of the standard air mass (100 kPa, 0 °C) [help: engine#efficiencyLoadType]; linearity is
   [assumed]. Test: `engine/intakeAirMass` / `engine/volumetricEff` constant at fixed MAP, charge temp and RPM.
3. STT and long term trim (LTT) are fuel correction sources 5 and 6 [enum: eFuelCorrectionSource]; their units are % (`correctionN`
   /10, `longTermTrim/correction` /100) [def: fuel/shortTermTrim/correction$] [def: fuel/longTermTrim/correction].
   Applying them as factors (1 + STT/100)(1 + LTT/100) is [assumed]; so is the sign (positive adds fuel, section 6).
   If the section 6 test shows a positive trim removes fuel, use (1 - STT/100).
4. That `engine/volumetricEff` does not already include the trims is [assumed]. Support: the VE Tuner reads VE and
   the STT correction channels separately [pdf: howto-ve p8]; it does not read the LTT channel and asks for LTT to be
   applied or cleared before logging [pdf: howto-ve p6]. Do the same: LTT disabled or `correctionState` not 1, so
   the LTT factor is 1.
5. With measured λ = true air / (stoich x delivered fuel), steps 1-4 give:

       VE_new = VE_used x (λ_measured / λ_target) x (1 + STT/100) x (1 + LTT/100)

   Lean (λ_measured > λ_target) or positive STT raises VE. VE_used: `engine/volumetricEff/bank1` or `bank2` (these
   exist only when bank 2 mode is not "Disabled", else `engine/volumetricEff`) [def: engine/volumetricEff/bank1].
   λ_measured: `sensors/lambdaN`; STT: the matching `shortTermTrim/correctionN`.
   Example: VE 80.0, target 0.850, measured 0.890, STT +2.0 %, LTT 0: 80.0 x 1.047 x 1.02 = 85.4.
6. Time alignment: the sensor sees a cycle about `lambdaDelay` (over `engine/exhaustMassFlow`) after it was fuelled.
   `fuel/shortTermTrim/lambdaTarget` is the fuel target delayed by that table [pdf: changelog p41]; the VE Tuner
   instead reads `fuel/lambdaTarget` and applies its own lambda delay (constant or the STT table) [pdf: howto-ve p5]
   [pdf: howto-ve p8]. Either use the delayed target with VE and STT shifted back by the same delay, or use only
   steady-state samples where the shift does not matter.
7. Keep a sample only when: `sensors/lambdaN/diagnostics` = 2 "OK" and, for internal controllers, heater state 6
   [assumed, section 2]; STT state 1-5 (0 when STT is off); `fuel/film/state` is 0, or film corrections
   `fuel/film/correctionCylN` are near 0 [assumed: they decay to 0 in steady state]; `engine/cylinderCut` = 0 and
   `fuel/cutSource` = 0; `fuel/corrections/source` has no bits other than 5-6 (bit 7 "Ethanol content" is acceptable
   only if ethanol content is steady through the log [assumed]); RPM and load rates within the trim limits plus the
   recovery delay [enum: eShortTermFuelTrimState] [enum: eFuelFilmState] [enum: eFuelCorrectionSource] [pdf: howto-ve p8].
8. Bin by the project's VE axes (read them from the project, they can differ from the 17 x 17 default); take a mean
   per cell and require a minimum sample count. The VE Tuner has a "Min number of samples" setting [pdf: howto-ve p5];
   its averaging and cell interpolation are not published.
9. Convert to the table being edited: bank 2 correction cells are relative to the base (bank 2 = base x (1 + corr))
   [help: engine#volumetricEff/bank2Mode]. When per-cylinder trims differ inside one sensor's group, the sensor sees
   their mix; a switched-VVT "Volumetric efficiency adder" (`engine/volumetricEff/correctionsSource` bit 0) is
   in the logged VE [assumed], so exclude those samples or remove the adder before writing the base table.
- A VE change moves fuel by the same percent (the assumption of steps 1-2); pulse width moves less because it includes dead
  time [help: fuel#rail1/Pulsewidth].
- If the injector data is wrong (dead time, flow, differential pressure), VE absorbs it [help: engine#volumetricEff/base];
  such errors should track pulse width or rail pressure rather than load [assumed].
- Log contents and CSV export: [logging.md](logging.md). No `.emuprolog` or CSV sample was available, so this
  procedure is untested on real files.

## 12. Base maps as observations

| Item | S54B32 | B58TU Gen 2 | Camaro LT1 |
| --- | --- | --- | --- |
| STT enable, clamp | on, ±7 % | on, ±15 % | on, ±25 % |
| STT RPM, load, CLT window | 1200-5000 rpm, 0-100 %, 65 °C | 500-8000, 0-500 %, -100 °C | 450-7000, 20-200 %, -100 °C |
| Lambda delay | 500 ms flat | 230 → 80 ms over 0-200 g/s | 430 → 60 ms over 5-300 g/s |
| P gain / I gain | 20.0 / 50.0 (scalar) | 60.0 / 100.0 → 1000.0 | 60.0 / 100.0 → 1000.0 |
| LTT | off | off | off |
| Lambda target range | 0.870-0.980 | - | 0.850-0.980 |
| Minimum table | 0.800 | 0.500 | 0.500 |
| Lambda guard | on, 0.08 | on, 0.10 | off |
| CLT lambda correction | 0 | 0 | -0.100 at -20 °C, only at 25-35 kPa MAP |

[maps: BMW S54B32] [maps: BMW B58TU Gen 2] [maps: Camaro Gen6 LT1 LT4]
- LT1 uses both internal controllers (sources 39, 40), heaters on Auxiliary 1 and 2, and assigns cylinders
  alternately to Lambda 1 and 2 (1, 2, 1, 2 by cylinder number) [maps: Camaro Gen6 LT1 LT4].
- No base map enables long term trim or lambda sweep.

## Flaws to look for

- Samples logged while `diagnostics` is 1 "Not ready" read 0.980 (fail-safe): VE built from them is wrong.
- External analog lambda with the default flat 1.00 calibration (section 3).
- CAN lambda (source 43) without `errorChannel`/`warmupChannel`: a stale frame or warm-up value counts as valid.
- `cylinderLambda` left "None" for some cylinders (STT state -17, or those cylinders untrimmed); assignment not
  matching the exhaust banks; VE banks assigned differently from lambda banks.
- Heater output "None" on an internal controller, or two controllers on one Auxiliary output.
- `lambdaDelay` flat 500 ms default on an engine whose exhaust flow spans 10-300 g/s: trim oscillates at low flow or
  lags at high flow. Compare with the base map shapes above.
- STT clamp left at ±10 % while the trim state sits at 4 "Maximum trim" or 5 "Minimum trim": VE or injector data is off.
- STT running during warm-up (`engCoolantTempMin` -100) on a car being VE-tuned: trims absorb warm-up errors.
- LTT enabled while tuning VE: learned values hide VE errors and are not in the project file; VE Tuner results
  are then biased unless LTT is cleared first.
- Lambda sweep on during VE tuning or on a race engine without a catalyst.
- STT correction channels logged at the 10 Hz default when the VE Tuner is used (needs 25 Hz).
- Lambda target "Minimum" above the richest cell of the base table: the rich cells never take effect.
- Lambda target corrections stacked (CLT, charge, EGT, VVT, custom) with no check of `correctionsSource` in the log.
- Lambda guard error max 0.10 with targets near 0.80 and a sensor that fails to fail-safe 0.980 (section 9).
