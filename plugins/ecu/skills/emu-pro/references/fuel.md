# EMU PRO: fuel

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. How the fuel dose is built
- 2. Efficiency load, air mass, charge temperature
- 3. Volumetric efficiency tables
- 4. Fuel properties, ethanol, flex fuel
- 5. Injector setup
- 6. Fuel pressure: regulator model, sensor, pump
- 7. Rails and staged injection
- 8. Injection angle
- 9. Fuel corrections and per-cylinder trims
- 10. Duty cycle, protection, fuel cut sources
- 11. Base maps as observations
- 12. Contradictions and gaps in the vendor files
- Flaws to look for

Scope: port injection fuel model of client and firmware 261.5. Lambda target, sensors, trims and VE correction
from a log: [lambda.md](lambda.md). Cranking, prime pulse, after-start, warm-up, fuel film, overrun and cuts:
[fuel-start.md](fuel-start.md). Direct injection: [gdi.md](gdi.md). RPM limiter and protections:
[protection.md](protection.md). Outputs and current limits: [hardware.md](hardware.md), [pinouts.md](pinouts.md).
Value display: shown = raw / `divider` (a divider below 1 multiplies). Ids are paths in
`Xml/PRO/Project/project0_261_05.xml`; `emupro_project.py explain <id>` prints one, `show` prints a project value.

## 1. How the fuel dose is built

The help documents the pieces, not one formula. Documented links:

| Step | What the files say | Source |
| --- | --- | --- |
| Air mass per cylinder per cycle | `engine/intakeAirMass` (mg): speed density for load types 0-2, MAF for type 3 | [help: engine#intakeAirMass] |
| VE | `engine/volumetricEff`: current VE of the engine, average of the two banks when bank 2 is used; replaced by cranking VE while cranking | [help: engine#volumetricEff] [help: cranking#volumetricEff] |
| 100 % VE reference | Air filling the whole cylinder at 100 kPa and 0 °C ("standard air mass") | [help: engine#efficiencyLoadType] |
| Lambda target | Combined with VE, fuel settings and injector settings it sets the pulse width | [help: fuel#lambdaTarget] |
| Fuel volume | `fuel/volume` (uL, /100): volume for one cylinder in one cycle, before per-cylinder corrections; since 215.0 the average over all cylinders | [help: fuel#volume] [pdf: changelog p21] |
| Stoich and density | `fuel/rail1/fuelStoichAFR` (/1000) and `fuel/rail1/fuelDensity` (g/m³), per rail | [def: fuel/rail1/fuelStoichAFR] |
| Flow at rail pressure | `fuel/rail1/injRefFlowCorrected` (mL/min): one injector's flow at the current rail pressure | [help: fuel#rail1/injRefFlowCorrected] |
| Pulse | Pulse width = effective time + dead time | [help: fuel#rail1/Pulsewidth] |
| Short pulse adder | Table over `injPulseWidthEffective`, corrects flow non-linearity at opening | [help: fuel#rail1/injSetup/shortPulseAdder] [pdf: changelog p23] |
| Minimum volume | A dose below `fuelVolMin` is delivered as `fuelVolMin` | [help: fuel#rail1/injSetup/fuelVolMin] |

Chain implied by those units [assumed]: fuel mass = air mass / (stoich AFR x lambda target); volume = mass /
density; x percent corrections; split per rail; effective time = volume / corrected flow; + short pulse adder;
+ dead time. Consequences if that chain holds, whatever the exact order [assumed]:
- A VE change of x % changes air mass, fuel volume and effective time by x %. Logged `injPulseWidthAvg` includes
  dead time, so it moves less. Judge VE edits by lambda or `fuel/volume`, not by pulse width.
- How percent corrections combine (sum or product) is not documented. Test: log `fuel/volume` with one
  correction active, then two, and compare.
- A cam (secondary) trigger is required for fully sequential operation; with a crank trigger alone the help
  describes wasted spark only [help: trigger#syncState]. There is no user setting for sequential, batch or
  semi-sequential fuel in the definition. How fuel is scheduled without cam sync is not documented.

Channels to log: `fuel/volume`, `fuel/volume/cylinder1`..12, `fuel/volume/bank1`/`bank2` (since 215.0), `fuel/volumetricFlow`
(mL/s), `fuel/massFlow` (g/s), `fuel/rail1/injPulseWidthEffective`, `injPulseWidthAvg`, `injPulseWidthCyl1`..,
`injDutyCycleAvg`/`Max`, `injDiffPressure`, `injRefFlowCorrected` [def: fuel/volume] [pdf: changelog p21].
`engine/exhaustMassFlow` (g/s, /10) = air mass flow + fuel mass flow; it is the axis of the trim delay and gains
[help: engine#exhaustMassFlow].

## 2. Efficiency load, air mass, charge temperature

`engine/efficiencyLoadType` (enum `eEngineLoadType`, default 0) sets `engine/efficiencyLoad` (%, /10), by default the X
axis of VE, lambda target, film and other fuel tables [def: engine/efficiencyLoadType] [enum: eEngineLoadType]:

| Value | Option text | Load | Air mass from |
| --- | --- | --- | --- |
| 0 | MAP / Standard pressure | MAP / 100 kPa x 100 (% equals kPa) | speed density |
| 1 | MAP / BARO | MAP / baro x 100 | speed density |
| 2 | TPS | throttle position | speed density |
| 3 | Air mass / Standard mass | measured air mass / standard air mass | MAF sensor; VE not used |

[help: engine#efficiencyLoadType]. Ignition has its own `engine/ignitionLoadType` (same enum, default 3): see
[ignition.md](ignition.md) [def: engine/ignitionLoadType].
- With TPS load, air mass still comes from speed density, so MAP is still read. `sensors/map/source` can be "Sensor"
  or "Estimate"; the estimate is baro x `sensors/map/estimateRatio` (% over TPS x RPM, 11x11 default)
  [enum: eManifoldPressureSource] [help: sensors#map/estimate] [help: sensors#map/estimateRatio].
- Load type 3 needs `sensors/maf` (analog voltage or frequency input, calibration table, FIR filter)
  [help: sensors#maf] [help: sensors#maf/freqFilter]. `engine/intakeAirMass/estimated` and `estimatedFlow` are always
  the speed-density estimate, so MAF and SD can be compared in one log [help: engine#intakeAirMass/estimated].
- `engine/intakeAirMass` mg per cylinder per cycle (/10); `/flow` g/s whole engine (/100) [def: engine/intakeAirMass].
- The speed-density equation itself (how MAP and charge temperature scale air mass) is not written out. From the
  100 kPa / 0 °C reference it should scale with MAP x 273.15 / (charge temp + 273.15) [assumed]. Test: compute it
  against logged `engine/intakeAirMass`.

Charge temperature `engine/intakeChargeTemp` (°C, /10) [help: engine#intakeChargeTemp/correction]:

    charge temp = (100 % - corr) x IAT + corr x CLT

`engine/intakeChargeTemp/correction`: %, 0-100, default 0 (charge temp = IAT), 2x2 default over efficiency load x RPM
[def: engine/intakeChargeTemp/correction]. It is the axis of the lambda target and film charge temperature
corrections [def: fuel/lambdaTarget/intakeChargeTempCorr]. Its use as the temperature for air mass is [assumed]
(same test as above).

## 3. Volumetric efficiency tables

| Id | Type, unit | Range | Default | Axes (default) |
| --- | --- | --- | --- | --- |
| `engine/volumetricEff/base` | u12, %, /10 | 1.0-200.0 | 60.0 | 17x17, load x RPM |
| `engine/volumetricEff/bank2Base` | u12, %, /10 | 1.0-200.0 | 60.0 | 2x2, load x RPM |
| `engine/volumetricEff/bank2Corr` | s16, %, /10 | -100.0-200.0 | 0 | 2x2, load x RPM |
| `cranking/volumetricEff` | u12, %, /10 | 1.0-200.0 | 40.0 | TPS; width 3 but 5 axis points (0-100 %) |

[def: engine/volumetricEff/base] [def: cranking/volumetricEff]
- Any table can be rebuilt as scalar, 2D, 3D or 4D with any channel on any axis; outside the axis range the edge
  value is held [pdf: guide p23] [pdf: guide p24] [pdf: guide p25]. Read the axes from the project, not from the defaults.
- The help expects 20-110 % on most engines, 30-60 % at idle. Displacement, cylinder count, fuel corrections and
  rail settings, plus leaks, VVT, intake length, injector flow, dead time and differential pressure, all move it
  [help: engine#volumetricEff/base].
- `engine/volumetricEff/bank2Mode` (`eVEBank2Mode`): 0 "Disabled", 1 "Bank 2 base", 2 "Bank 2 correction"
  [enum: eVEBank2Mode]. Correction is relative: bank 2 = base x (1 + corr), so 60 % with 10 % gives 66 %
  [help: engine#volumetricEff/bank2Mode]. Cylinders go to banks via `engine/volumetricEff/cylinderBank` ("Bank 1"/
  "Bank 2", [enum: eBankIdx]). Channels `bank1`, `bank2` exist only when the mode is not "Disabled"
  [def: engine/volumetricEff/bank1]; `engine/volumetricEff` is their average [help: engine#volumetricEff].
- `engine/volumetricEff/correctionsSource` has one source, 0 "VVT switched" [enum: eVolumetricEffCorrectionSource];
  the switched-VVT "Volumetric efficiency adder" `vvt/switched/volumetricEffCorr` (%, /10, -100.0-100.0) is in
  [vvt.md](vvt.md) [def: vvt/switched/volumetricEffCorr].
- Cranking VE replaces the engine VE while cranking is active: [fuel-start.md](fuel-start.md).
- There is no per-cylinder VE; per-cylinder fuel is the trims of section 9.

## 4. Fuel properties, ethanol, flex fuel

Per rail (`fuel/rail1`, `rail2`, `rail3`) [def: fuel/rail1/fuelType]:

| Id | Meaning | Unit, range | Default |
| --- | --- | --- | --- |
| `fuelType` | `eFuelType`: 0 "Gasoline", 2 "Methanol", 3 "CNG", 4 "Custom" | - | 0 |
| `useFlexFuel` | take ethanol from the flex sensor (Gasoline only) | bool | off |
| `ethanolContent` | fixed ethanol share when not using the sensor | %, 0-100 | 5 |
| `customStoichAFR` | Custom only | /10, 1.0-25.5 | 14.7 |
| `customDensity` | Custom only, over `sensors/fuelTemp` | kg/m³, /10, 0-1500.0 | 716.9 |

[enum: eFuelType] [help: fuel#rail1/useFlexFuel]
- There is no "Ethanol" or "E85" fuel type: value 1 is absent from the list. Ethanol blends are Gasoline plus an
  ethanol content, fixed or from the sensor. The Gasoline default is 5 % ethanol, not 0 % [def: fuel/rail1/ethanolContent].
- The stoich and density the firmware uses for Gasoline, Methanol, CNG and for a blend are not in the files. Read
  `fuelStoichAFR` and `fuelDensity` from a log or live; a blend law is not documented.
- In the 261.5 definition the Rail 2 and Rail 3 fuel groups carry a `fuelType≻5` control commented "always false",
  so the fuel group shows for Rail 1 only [def: fuel/rail2/fuelType]. Whether rails 2-3 then use Rail 1's fuel is
  not documented; each rail still has its own `fuelStoichAFR` and `fuelDensity` channels to check in a log.
- `fuel/corrections/ethanolContent`: %, -100 to 100, 2-point default over ethanol content: an extra fuel
  correction on top of the stoich change [def: fuel/corrections/ethanolContent].

Flex sensor `sensors/flexFuel` [def: sensors/flexFuel/source] [help: sensors#flexFuel]:
- `source` (`eFlexFuelSource`): 0 "None", 1 "Digital input" (Continental protocol), 2 "Custom value channels"
  (for example a CAN receive channel) [enum: eFlexFuelSource] [help: sensors#flexFuel/input].
- Channels `ethanolContent` (%, /10) and `fuelTemperature` (°C, /10). The sensor's fuel temperature is not copied to
  `sensors/fuelTemp`; select "Flex fuel sensor" as that sensor's source [help: sensors#flexFuel/fuelTemperature]
  [enum: eTemperatureSource].
- "Max TPS sensor read" `maxDBWTargetSensorRead` (%, /2, 10-100, default 100): above it the last reading is
  held, against bad readings at high flow [help: sensors#flexFuel/maxDBWTargetSensorRead].
- Fail-safe on sensor error: ethanol 85.0 %, fuel temperature 20.0 °C (defaults)
  [def: sensors/flexFuel/failSafeEthContent]. A car on pump gasoline with a failed sensor is fuelled as E85.
- `diagnostics` (`eFlexFuelDiagnostics`) includes -2 "Error: free water in fuel", -3 "Error: ionic water in
  fuel", -4 "Error: temperature fail" [enum: eFlexFuelDiagnostics]. Check light bit `engine/checkLightFlexFuel`.

## 5. Injector setup

Struct `fuel/rail1/injSetup` (same for rails 2 and 3; rail 2/3 `type` max is 1) [def: fuel/rail1/injSetup/type]:

| Id | Name | Unit, divider | Range | Default |
| --- | --- | --- | --- | --- |
| `type` | Type: 0 "Saturated", 1 "Peak and hold", 2 "Boost, peak, hold - GDI Driver" | - | 0-2 | 0 |
| `pwmFreq` | PWM frequency (P&H only) | Hz | 16-20000 | 10000 |
| `peakCurr` | Peak current (P&H) | A, /10 | 0-5000.0 | 6.0 |
| `peakTime` | Peak time (P&H) | ms, /1000 | 0-50.000 | 2.000 |
| `holdCurr` | Hold current (P&H) | A, /10 | 0-5000.0 | 3.0 |
| `refFlowUnit` | 0 "mL/min", 1 "L/min" | - | - | 0 |
| `refFlow` / `refFlowL` | Reference flow, fully open | mL/min or L/min, /10 | 10.0-6553.5 | 350.0 / 125.0 |
| `refPressure` | Pressure the flow was measured at | kPa | 100-50000 | 300 |
| `fuelVolMin` | Fuel volume min | uL, /100 | 0-10.00 | 2.00 |
| `deadTime` | Dead time table | ms, /1000 | 0-65.000 | 1.000 |
| `shortPulseAdder` | Short pulse adder table | ms, /1000 | -1.000-10.000 | 0 |

[enum: eInjectorType] [enum: eInjRefFlowUnit] [def: fuel/rail1/injSetup/deadTime]
- Dead time: 6 x 2 default, X `ecu/batteryVoltage` (6-16 V), Y `fuel/railN/injDiffPressure` (ΔkPa). The output is on
  but the injector is still closed [help: fuel#rail1/injSetup/deadTime].
- Short pulse adder: X `fuel/railN/injPulseWidthEffective`, default points 0 and 1.000 ms; negative values allowed
  since 96.0 [pdf: changelog p43]. Whether it is added inside or after the effective time is not documented.
- The ECU computes flow at other pressures from one reference point [pdf: howto-gdi p12]; the law (for example
  square root of the pressure ratio) is not documented. Watch `injRefFlowCorrected` against `injDiffPressure`.
- Whether `refPressure` is compared with differential pressure (`injDiffPressure`) or rail gauge pressure is not
  stated; `injDiffPressure` is "the effective fuel pressure of the injector" [help: fuel#rail1/injDiffPressure]
  [assumed: differential].
- Injector presets (`injSetup/preset`): ECUMaster-measured data for direct injectors only; choosing one fills the
  setup and hides the fields. The data is encrypted; GDI Driver settings in the description must be entered by hand
  in Light Client [help: fuel#rail1/injSetup/preset]. The 15 presets are listed in [base-map.md](base-map.md) section 6. Rails 2-3 have
  no preset selector (`assetSelector="0"`) [def: fuel/rail2/injSetup].
- `Xml/PRO/sensors.xml` also holds an `<injectors>` list of 127 port injectors, each with 12 hex values (for example
  "Bosch 0 280 150 431 {352ccm} [@3bar@348ccm]") [client: Xml/PRO/sensors.xml]. No help item, guide page or definition
  entry refers to it, and the meaning of the 12 values (breakpoints, units) is not documented. Do not convert them
  into the dead time table without a test.

Changing injectors: the settings in `fuel/railN/injSetup` (menu Fuel / Rail N / Injectors / Setup [pdf: howto-gdi p12])
that belong to the injector and so change with it:
- `refFlow` (or `refFlowL` per `refFlowUnit`): flow of one injector fully open; `refPressure`: the pressure that flow
  was stated at. Enter them as one pair from the same data point [help: fuel#rail1/injSetup/refFlow]
  [help: fuel#rail1/injSetup/refPressure]. One point is enough; the ECU computes flow at other pressures [pdf: howto-gdi p12].
- `deadTime`, the whole table: output on, injector still closed [help: fuel#rail1/injSetup/deadTime]. For DI it depends
  on differential pressure, not on supply voltage; the how-to has the default X axis (battery voltage) changed to
  fuel high pressure [pdf: howto-gdi p13] [def: fuel/rail1/injSetup/deadTime]. No decoded port injector data exists
  (the `sensors.xml` list above is undecoded).
- `shortPulseAdder`: opening non-linearity [help: fuel#rail1/injSetup/shortPulseAdder]. The GDI how-to has it depend on
  effective pulse width and fuel pressure, set on a running engine after dead time and flow are known: change lambda
  target, fuel pressure or injection count in open loop and correct where lambda leaves target [pdf: howto-gdi p14].
  A port injector procedure is not documented.
- `fuelVolMin`: smallest volume the injector delivers reliably; a smaller command is raised to it
  [help: fuel#rail1/injSetup/fuelVolMin]. `peakCurr`, `peakTime`, `holdCurr`, `pwmFreq` are shown
  only for `type` 1 "Peak and hold" [help: fuel#rail1/injSetup/peakCurr] [def: struct eFuelInjectorSetup]; with
  type 2 "Boost, peak, hold - GDI Driver" the currents are set in the driver ([gdi.md](gdi.md) section 3).
- Preset (DI, rail 1 only): the preset fills the setup with encrypted data and hides the fields; "(Custom)" makes
  them editable again for another injector [help: fuel#rail1/injSetup/preset]. Whether the hidden values carry over
  to Custom is not documented. GDI Driver currents and times from the preset description go into Light Client by
  hand ([gdi.md](gdi.md) section 6). Flow, dead time and short pulse adder also feed the DI pump feed forward
  [pdf: howto-gdi p19].
- VE and lambda target are not injector data in the section 1 chain, so they need no rescaling [assumed]; confirm
  with lambda against target after the change.

- `fuel/railN/injOutputs` assigns an output to each cylinder: 0 "None", 11-26 "Injector 1"-"Injector 16"
  [enum: eInjectorOutputIdx]. Diagnostic override `diagInjPwOverride` with "Fixed injector pulse width" (ms, /100)
  forces a pulse for tests [def: fuel/rail1/diagInjPwOverride/diagInjPw].

## 6. Fuel pressure: regulator model, sensor, pump

Each rail has its own "Pressure regulator" group; on Rail 1 it shows only when Rail 1 type is "Port", on Rails 2-3
(always port) it has no visibility rule [def: fuel/rail1/pressRegulatorWithRefPort]
[def: fuel/rail2/pressRegulatorWithRefPort], as follows:

| Id | Name | Unit, range | Default |
| --- | --- | --- | --- |
| `pressRegulatorWithRefPort` | With reference port | bool | 1 |
| `pressRegulatorRefSource` | Reference port pressure: 0 "MAP", 1 "BARO"; shown only with the port on | enum | 0 |
| `pressRegulatorUsePressSens` | Use fuel pressure sensor (`sensors/fuelPress`) | bool | 0 |
| `pressRegulatorBasePressure` | Base pressure | kPa g, 100-2000 | 300 |

[enum: ePressRegulatorRefSource] The help items say only "This is a variable": how these four settings become
`injDiffPressure` (ΔkPa, "the effective fuel pressure of the injector") is not documented
[help: fuel#rail1/pressRegulatorBasePressure] [help: fuel#rail1/injDiffPressure]. Expected model [assumed]:
port to MAP: diff = base; port to BARO or no port: diff = base + baro - MAP; sensor used: diff = sensor (kPa g,
relative to ambient [help: sensors#fuelPress]) + baro - MAP. Test: log `injDiffPressure`, `sensors/map`,
`sensors/baroPress` and `sensors/fuelPress` at idle vacuum and in boost for each setting combination.
If the model holds, a returnless system left on the default (port on, MAP) has a pressure error of baro - MAP:
it over-fuels in vacuum and under-fuels in boost.

Fuel pressure sensor `sensors/fuelPress` (`eGaugePressureSensor`): rail pressure on port engines, low-pressure
side on DI engines; value in kPa g; `sensorType` 0 "Absolute", 1 "Gauge" (default), 2 "Gauge sealed"; absolute
readings are converted with baro; fail-safe 300 kPa g [help: sensors#fuelPress] [help: sensors#fuelPress/sensorType]
[def: sensors/fuelPress/failSafe]. Rail high pressure (`fuelHighPress1/2`, bar): [gdi.md](gdi.md).

Low-pressure pump `outputs/fuelPump` [def: outputs/fuelPump/mode] [help: outputs#fuelPump]:
- `mode` 0 "On/Off", 1 "PWM open loop", 2 "PWM closed loop" (closed loop since 103.0) [enum: eFuelPumpMode]
  [pdf: changelog p31]. `canType` 0 "None", 1 "BMW EKP E90", 2 "GM pressure based", 3 "GM duty cycle based"
  [enum: eFuelPumpCanType].
- Priming: `primingTime` 1.0 s default (/10, 0-25.5 s) after ECU start; optional `usePrimimgPressMax` with
  `primingPressMax` (kPa g, /0.2, default 300) primes only below that pressure (230.5) [def: outputs/fuelPump/primingTime]
  [pdf: changelog p10].
- PWM: `freq` 100 Hz default (10-2000); duty `dcBase` table (%, /10, default 100.0), `dcMin` 10 %, `dcMax`
  90 %, `dcPriming` 10 %, `dcEngineOff` 10 % (all /2) [def: outputs/fuelPump/dcBase].
- Closed loop: `pressureTargetBase` (kPa g, 0-1200, default 500), `pressureTargetCranking` (500), PID gains
  `pidPGain` (%/kPa g, /100, 0.40), `pidIGain` (/100, 4.00), `pidDGain` (/1000, 0), output -100 to 100 %, integral
  limit 50 % [def: outputs/fuelPump/pidPGain]. BMW EKP uses `flowTarget` (%) [help: outputs#fuelPump/flowTarget].

## 7. Rails and staged injection

- `fuel/railsCount` 1-3, default 1 [def: fuel/railsCount]. Rail 1 `type` (`eFuelRail1Type`): 0 "Port", 1 "Direct - 1
  fuel line, 1 pump", 2 "Direct - 1 fuel line, 2 pumps", 3 "Direct - 2 fuel lines, 2 pumps"; direct injection only on
  Rail 1 [enum: eFuelRail1Type] [help: fuel#rail1].
- `fuel/stagedInj` shows only with `railsCount` 2 or more. `mode` (`eStagedInjMode`): 0 "Automatic" (default, since
  212.0), 1 "Split weight tables" [def: fuel/stagedInj/mode] [enum: eStagedInjMode] [pdf: changelog p23].
- Split weight tables: rail share = its weight / sum of weights; weights 10 and 2 give 83 % / 17 %
  [help: fuel#stagedInj/mode]. `fuel/stagedInj/railN/splitWeight`: /10, 0-25.5, default 0, X RPM (1000, 8000)
  [def: fuel/stagedInj/rail1/splitWeight]. "Rail activate threshold" (/10, default 1.0) and "Rail deactivate
  threshold" (0.9) show in this mode; unit and meaning are not documented [def: fuel/stagedInj/railActiveThreshold].
- Automatic: `fuel/stagedInj/rail1/dcMax` "Duty cycle max", %, /2, 0-100, default 80 %; Rail 2 has its own only with
  3 rails, Rail 3 none [def: fuel/stagedInj/rail1/dcMax] [def: fuel/stagedInj/rail2/dcMax]. The help has no text for
  Automatic mode: that the next rail takes the fuel above this duty is [assumed] from the name. Test: log
  `injDutyCycleMax` and `fuelPercent` of each rail through a full-load pull.
- `fuel/stagedInj/railN/fuelPercent` ("Fuel percent average", %) shows each rail's share; the definition gives it log rate
  `freq="0"` (check that it is logged) [help: fuel#stagedInj/rail1/fuelPercent] [def: fuel/stagedInj/rail1/fuelPercent].
- Each rail has its own injector setup, injection angle (since 212.0) and outputs [pdf: changelog p23].
- Since 219.0 fuel film stays on when staging switches Rail 1 off [pdf: changelog p18]. GDI with port injection
  for cranking: `cranking/injectionRailMode`, see [fuel-start.md](fuel-start.md) and [gdi.md](gdi.md).

## 8. Injection angle

Rail 1 struct `eInjectionAngleSetup`, rails 2-3 `eInjectionAnglePortSetup` [def: fuel/rail1/injectionAngle/base]:
- `controlMethod` (`eInjAngleCtrlMethod`): 0 "Start of injection", 1 "End of injection" (default 1)
  [enum: eInjAngleCtrlMethod].
- `base`: °BTDC, 0-720, default 300, 3x3, default axes load x RPM. Channels `injectionAngle` (value), `start`, `end` (°BTDC).
- Rail 1 only: `startMax` (default 400, shown with direct injection and the end method) and `endMin` (default 130,
  direct injection and the start method); `longInjectionBehavior` has no visibility rule in the struct
  [def: fuel/rail1/injectionAngle/startMax]. For DI the duty cycle is 100 % when injection starts at `startMax`
  (end method) or ends at `endMin` (start method) [help: fuel#rail1/injectionAngle/startMax] [help: fuel#rail1/injectionAngle/endMin]. Details: [gdi.md](gdi.md).
- Cranking has `cranking/injectionAngle` (°BTDC over CLT, default 200) [def: cranking/injectionAngle], but the
  `injectionRailMode` help says the cranking rail uses its own rail's table: see [fuel-start.md](fuel-start.md).

## 9. Fuel corrections and per-cylinder trims

`fuel/corrections` [def: fuel/corrections/afterStart], as follows:

| Id | Unit, range | Default shape |
| --- | --- | --- |
| `afterStart` | %, 0-1000 | 3x3, runtime (0, 2, 4 s) x CLT (0, 40, 70 °C), all 0 |
| `warmup` | %, 0-250 | 3 points over CLT (0, 40, 70 °C), all 0 |
| `ethanolContent` | %, -100-100 | 2 points over ethanol content |
| `custom` | %, -100-100 | scalar |
| `cylinder1`..`cylinder12` | %, /10, -100.0-200.0 | scalar, 0 |

After-start and warm-up are covered in [fuel-start.md](fuel-start.md).
- `fuel/corrections/source` is a bit field (`eFuelCorrectionSource`): 0 Prime pulse, 1 Cranking, 2 Afterstart,
  3 Warmup, 4 Overrun, 5 Short term trim, 6 Long term trim, 7 Ethanol content, 8 Knock detection, 9 Launch control,
  10 Anti-lag, 11 Nitrous, 12 Nitrous adder, 13 Custom, 14 Rolling launch control, 15 Direct injection too long
  [enum: eFuelCorrectionSource]. Log it to see which terms were active on a sample.
- Per-cylinder trims are "constant correction of the fuel dose" per cylinder; since 111.0 each can be scalar or a
  2D/3D/4D map [help: fuel#corrections/cylinder1] [pdf: changelog p28]. `fuel/volume` is before them per the help
  (see section 12); per-cylinder results are `fuel/volume/cylinderN` and `injPulseWidthCylN` [help: fuel#volume].
- Knock, launch, anti-lag and nitrous fuel: [knock.md](knock.md), [motorsport.md](motorsport.md). Short and long term trims: [lambda.md](lambda.md).
- `fuel/consumption`: `volumetricFlow` (mL/s), `totalVolume` (L, /100), `volumetricFlowCorr` (%, /100, ±100.00)
  to match real consumption [def: fuel/consumption/volumetricFlowCorr].

## 10. Duty cycle, protection, fuel cut sources

- `injDutyCycleAvg` / `injDutyCycleMax` (%, /10, gauge to 110 %) per rail [def: fuel/rail1/injDutyCycleMax]. For DI the
  100 % point is the injection window (section 8). For port the reference (cycle time or a window) is not documented.
- Injector duty cycle protection `engine/protection/injDcEnable` (default off), `injDcMax` (%, default 100),
  `injDcDiagDelay` (s, /10, default 1.0): above the limit for the delay it overrides the RPM limiter
  [help: engine#protection/Injectorsdutycycle] [def: engine/protection/injDcMax]. Reset method and state: [protection.md](protection.md).
- `fuel/cutSource` bit field (`eFuelCutSource`): 0 Cranking, 1 Overrun, 2 Hard RPM limit, 3 Boost limit, 4 DBW safety
  check, 5 Stop engine switch, 6 Oil pressure protection, 7 Lambda guard, 8 High pressure fuel pump cranking, 9 High
  pressure fuel pump diagnostics, 10 Delayed turn off [enum: eFuelCutSource]. Since 110.0 `fuel/volume` reads
  correctly during a cut [pdf: changelog p30]. Cut strategies: [fuel-start.md](fuel-start.md), [protection.md](protection.md).

## 11. Base maps as observations

ECUMaster's settings for one car each; not recommendations. Port maps were saved by client 216.0, LT1 by 261.5.

| Item | S54B32 | S65B40 | Camaro LT1 |
| --- | --- | --- | --- |
| Load type | 2 TPS | 2 TPS | 0 MAP / Standard |
| MAP source | Sensor | Sensor | Sensor |
| VE base peak | 113.9 % | 80.7 % | 98.5 % |
| Rail 1 | Port, ref flow 360.0 mL/min @ 500 kPa | Port, 192.0 mL/min @ 300 kPa | Direct (setup encrypted) |
| Regulator | ref port on (MAP), base 500 kPa g | no ref port, base 500 kPa g | - |
| Dead time | 15 x 2, 3.250 ms at 7 V to 0.580 ms at 13.9 V | 6 x 8, 1.400 to 0.700 ms | encrypted |
| Charge temp correction | all 0 % | all 0 % | all 0 % |
| Bank 2 VE | Disabled | Disabled | Bank 2 base |

[maps: BMW S54B32] [maps: BMW S65B40] [maps: Camaro Gen6 LT1 LT4]
- S65: 300 kPa reference with 500 kPa base and no reference port; check which pressure `refPressure` is meant to
  match before copying the pattern.
- S54 and S65 rebuilt warm-up as 2D (CLT x RPM) and S54 cranking VE as CLT x engine cycles: proof that axes differ
  from the defaults.
- Injector duty protection: on at 90 % in B58TU and LT1, off in S54 [maps: BMW B58TU Gen 2] [maps: Camaro Gen6 LT1 LT4].

## 12. Contradictions and gaps in the vendor files

- `fuel/rail1/fuelDensity` help text repeats the stoich AFR text; the definition gives unit g/m³
  [help: fuel#rail1/fuelDensity] [def: fuel/rail1/fuelDensity].
- Split weight example: the help writes 84 % then 86 % for 10/12; the arithmetic is 83.3 % [help: fuel#stagedInj/mode].
- `fuelVolMin` help carries an internal note in Polish (multiple-rail case), so the multi-rail behaviour is open
  [help: fuel#rail1/injSetup/fuelVolMin].
- The GDI how-to says the dead time X axis is battery voltage and should be changed to fuel high pressure; in 261.5
  the default is already 2D, battery voltage x differential pressure [pdf: howto-gdi p13] [def: fuel/rail1/injSetup/deadTime].
- `fuel/volume`: the help says one cylinder before per-cylinder corrections; the 215.0 changelog says it is the
  average of all cylinders [help: fuel#volume] [pdf: changelog p21]. Whether that average includes the trims is open.
- `cranking/volumetricEff` is declared `width="3"` with 5 X axis values [def: cranking/volumetricEff].
- Not documented anywhere: blend stoich law, flow-versus-pressure law, correction combination, port duty reference,
  regulator model, Automatic staging law, `sensors.xml` injector data format.

## Flaws to look for

- Fuel type left Gasoline with `ethanolContent` 5 % on a car that runs pure gasoline or E85, with no sensor:
  stoich and density wrong by the blend difference (section 4).
- Flex sensor fitted but `useFlexFuel` off, or `useFlexFuel` on with `sensors/flexFuel/source` "None".
- Flex fail-safe left at 85 % on a gasoline car (section 4); `flexFuel/diagnostics` not 1 in the log.
- Returnless system with `pressRegulatorWithRefPort` on and source MAP; or a MAP-referenced regulator set to BARO
  (section 6, assumed model). Check `injDiffPressure` against MAP in the log.
- `pressRegulatorBasePressure` different from the measured rail pressure; `refPressure` different from the pressure
  the flow figure was measured at.
- Dead time Y axis not covering the logged `injDiffPressure`, or a flat dead time table copied from defaults (1.000 ms).
- "Peak and hold" with high-impedance injectors, or "Saturated" with low-impedance ones; peak/hold currents left at
  6.0/3.0 A defaults without injector data (limits in [hardware.md](hardware.md)).
- Injector output assigned twice or left "None" for a cylinder; injector order not matching the firing order map.
- TPS load (type 2) with VE peaks far above physical values, or MAP load on an ITB engine with a noisy MAP: check
  `efficiencyLoadType` against the intake layout.
- Load type 3 without `sensors/maf` configured, or MAF diagnostics not OK.
- Charge temperature correction all 0 % on an engine with long heat soak, while IAT is mounted in the intake runner.
- Bank 2 "Bank 2 correction" with values meant as absolute VE (they are relative %).
- Staged "Split weight tables" with all weights 0 (default), or "Automatic" with `dcMax` at 100 %.
- `injDutyCycleMax` near or above 100 % at peak power; injector duty protection off or `injDcMax` 100 %.
- Per-cylinder trims above ±5 % without per-cylinder lambda or EGT evidence; 2D/3D trims whose axes do not reach
  the operating range.
- Closed loop pump with `pressureTargetBase` above what the regulator or pump can hold, or the PID integral at its
  limit in the log.
