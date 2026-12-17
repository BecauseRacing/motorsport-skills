# rusEFI: base map from a described engine

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Intake questionnaire
- 2. What you start from
- 3. Ordered settings checklist
- 4. Sizing and shaping tables per engine type
- 5. First-start readiness checklist
- 6. Worked example
- 7. Command sheet for the user

How to turn "here is my engine" into a starting configuration that fires, idles and can be
tuned at light load. Run `scripts/rusefi_basemap.py` for the numbers, then work through the
checklist below. Exact setting names and menus are in [tables.md](tables.md). A base map is
**only for the first start and light-load tuning**. Spark errs retarded and lambda errs rich.
Do not tune load or boost until knock can be detected (a knock sensor set up as in
[ignition.md](ignition.md), audio knock gear, or an experienced ear on det cans).

## 1. Intake questionnaire

Ask in this order. An unknown in the "Never assume" column stops the job until the user answers.

| Ask | Why | May assume if unknown | Never assume |
| --- | --- | --- | --- |
| ECU board, its revision and firmware build date | pins, default board overrides, `.ini` | | yes: shapes and pins differ by board |
| Current `.msq` (even an empty fresh one) | display units (`useLambdaOnInterface`, `useMetricOnInterface`), table shapes | | yes |
| Cylinders, displacement, firing order, strokes (rotary: rotors) | `cylindersCount`, `displacement`, `firingOrder`, `twoStroke` | | firing order |
| Compression ratio, fuel and octane | spark start values | 91-95 RON pump fuel | the fuel if alcohol is possible |
| Aspiration, peak boost, wastegate type, intercooler | load axis top, MAP sensor, boost cut | | peak boost |
| Cam: stock, mild, wild; plenum or ITBs; VVT | VE shape, idle MAP, load strategy | stock if the user says "stock" | ITB or not |
| Crank wheel (teeth, missing teeth), cam sensor pattern, VR or Hall | `trigger_type`, `vvtMode1`, sequential possible or not | | the wheel |
| Injectors: part number, flow, rating pressure, dead-time data, impedance | `injector_flow`, `fuelReferencePressure`, `injector_battLagCorrTable` | rating at 3 bar if the sheet says nothing | flow |
| Fuel pressure, regulator referenced to manifold or not (returnless) | `injectorCompensationMode` | | |
| Coils: type, driver (ECU or igniter), dwell spec; distributor or COP or wasted | `ignitionMode`, `sparkDwellValues`, `ignitionPinMode` | 3 ms dwell for unknown smart COP | "dumb" coil on a logic output |
| Sensors: MAP part, CLT/IAT part, TPS, wideband (CAN or analog), oil and fuel pressure | calibrations, protection | GM-type NTC only if the user confirms | MAP range on a boosted engine |
| Idle actuator: none, 2-wire PWM, 3-wire, stepper, ETB | `idleMode`, `useStepperIdle` | | |
| Rev limit, target power, use (street, track, drag) | limits, injector duty | | rev limit |
| Altitude or usual baro | `--baro`, baro sensor | sea level | |

## 2. What you start from

**Fresh flash.** A fresh flash, or "Reset firmware settings" (`cmd_set_engine_type_default`,
in the Controller > Bench test dialog), loads the generic defaults, then the board overrides
[fw: controllers/algo/engine_configuration.cpp:705-735]. The order inside is base engine, fuel,
ignition, cranking [fw: controllers/algo/engine_configuration.cpp:409-412].

**Getting a tune file when the user has only an `.ini`, or nothing.** The script and
`rusefi_tune.py` need a `.msq` from the user's own firmware. Its display units and table shapes
decide what gets written. To get one:

1. Flash the firmware, or keep the one on the ECU.
2. Connect TunerStudio over USB and create a project. Detect finds the `.ini`, or the ECU shows
   up as a USB drive that holds it [wiki: HOWTO-create-tunerstudio-project].
3. Save the tune it reads with File > Save As. That fresh `.msq` holds the defaults with this
   board's overrides.

Without the hardware, an offline TunerStudio project on the matching `.ini` can save a tune.
But it holds the `.ini` defaults, not the board's, so redo it once connected. With nothing at
all, run the script with `--mixture-units` to see the numbers. Do not apply them until a real
tune exists.

**Base Tunes.** Controller > Base Tunes has buttons that load a whole engine preset. Reconnect
afterwards to read the new values [ini: engineTypeDialog]. Presets are written for particular
boards. Some only exist in some firmware builds. A build without the preset raises "Unexpected
engine type" [fw: controllers/algo/engine_type_impl.cpp:448-452].

| Button | Built into | Notes |
| --- | --- | --- |
| Honda OBD1 | all builds | pins (coil on a low-side output) set only on uaEFI; single coil, Denso MAP [fw: config/engines/honda_obd1.cpp:9-60] |
| Miata NA6 | Hellen boards only [fw: controllers/algo/engine_type_impl.cpp:180-186] | |
| Toyota 2JZ | all builds [fw: controllers/algo/engine_type_impl.cpp:427-428] | |
| VAG i5 | Hellen 121 VAG, uaEFI, uaEFI121 [fw: controllers/algo/engine_type_impl.cpp:312-316] | |
| Small Block Chevy, GM LS gen4 | uaEFI, uaEFI121, super-uaEFI, 8chan, Proteus [fw: controllers/algo/engine_type_impl.cpp:232-239] | |
| Fuel Bench | all builds | injector flow bench, not an engine |

Check every pin of a preset against the board pinout in [hardware.md](hardware.md) anyway.
To go from an engine or car to its trigger, cam mode and preset, see [engines.md](engines.md).

**rusEFI Online** holds hundreds of user tunes with engine code, cylinders, litres,
compression and aspiration, and logs next to them [wiki: Basemap]. A tune from the same engine
code is the best shape reference. Re-enter injectors, sensors, trigger and limits yourself.

**Generic defaults that are placeholders or dangerous on a real engine:**

| Setting | Default | Problem |
| --- | --- | --- |
| `cylindersCount`, `displacement`, `firingOrder` | 4, 2.0 L, 1-3-4-2 | silently wrong fuel and spark order [fw: controllers/algo/defaults/default_base_engine.cpp:339-342] |
| `injector_flow`, `injector_battLagCorrTable` | 200 cc/min, Bosch 0280155868 lag | scales every pulse [fw: controllers/algo/defaults/default_fuel.cpp:378-387] |
| `ignitionMode` | Single Coil (no generic default) | COP or wasted-spark engines fire only one output |
| `trigger_type` | 60-2 | wrong wheel = no sync or wrong timing [fw: controllers/algo/defaults/default_base_engine.cpp:470] |
| `globalTriggerAngleOffset` | 0 | must be set with a timing light |
| `veRpmBins`, `ignitionRpmBins` | 650 ... 4700, 7000 | one 2300 rpm gap at the top [fw: util/containers/table_helper.h:209-217] |
| `ignitionLoadBins` | 21..120 kPa | lookups clamp at the axis edge [lib: util/include/rusefi/interpolation.h:43], so boost uses the 120 kPa row [fw: controllers/algo/defaults/default_ignition.cpp:125] |
| `ignitionTable` | generator with 35 deg max, +8 deg in vacuum | MAP clamped at 100 kPa, so no boost retard [fw: controllers/algo/defaults/default_ignition.cpp:58-79,127] |
| `veTable` | built-in 16x16 shape, 49-121 % over 10-160 kPa | a shape, not this engine [fw: controllers/algo/defaults/default_fuel.cpp:113-133] |
| `rpmHardLimit` | 7000 | too high for many old engines [fw: controllers/algo/defaults/default_base_engine.cpp:434] |
| `boostCutPressure` | 300 kPa **absolute** | far above most first-boost targets [fw: controllers/actuators/boost_control.cpp:388] |
| `map_sensor_type` | MPX4250 | wrong for a 1-bar or 3-bar sensor [fw: controllers/algo/engine_configuration.cpp:583] |
| CLT/IAT calibration | NTC curve (board may change it) | warm-up and charge temperature wrong if the sensor differs [fw: controllers/algo/engine_configuration.cpp:500-502] |
| `isPhaseSyncRequiredForIgnition` | no | sequential and COP run before cam sync (see trigger) |
| `fixedTiming` | 0 | fixed mode ignores every table and correction [fw: controllers/algo/ignition/ignition_state.cpp:254-256] |
| `ltft_correctionEnabled` | off, `ltft_enabled` on | learns but does not apply [fw: controllers/algo/defaults/default_fuel.cpp:228-229] |

`fixedModeTiming` (50) is a leftover field. Nothing reads it, and the `.ini` still gives it the
unit "RPM". The real fixed-mode value is `fixedTiming`. The wiki page How-Do-I-Set-My-Trigger-Offset
is right about the field but calls the menu "Ignition Settings". Its title in the `.ini` is
Ignition > Ignition hardware.

## 3. Ordered settings checklist

Work top to bottom. Do not touch fuel tables before steps 1 to 4 are right.

1. **Engine:** `cylindersCount`, `displacement` (L, total; rotary: total of all rotors),
   `firingOrder`, `twoStroke` (rotary: Two Stroke, as the rotary preset does
   [fw: config/engines/custom_engine.cpp:426-431]), `engineMake`, `engineCode`. Decide
   `useLambdaOnInterface` now. Lambda is better for alcohol and flex because the target stays
   valid when stoich moves [wiki: Flex-Fuel]. Changing it later asks for a new TunerStudio project.
2. **Trigger:** `trigger_type` (custom: `trigger_customTotalToothCount`,
   `trigger_customSkippedToothCount`), `skippedWheelOnCam`, `triggerInputPins1`, then cam:
   `camInputs1`, `vvtMode1`. Engine or car to `trigger_type`, cam mode and preset:
   [engines.md](engines.md). Details and offsets: [trigger.md](trigger.md). uaEFI input and output
   pins: [hardware.md](hardware.md).
3. **Outputs:** `injectionPins1`..`injectionPins12` and `ignitionPins1`..`ignitionPins12` in
   cylinder order (output N fires cylinder N; the firing order decides when), `fuelPumpPin`,
   idle and fan pins. Wasted spark uses only the outputs of the first half of the firing order
   (see [ignition.md](ignition.md) section 5). Check each against the board pinout in [hardware.md](hardware.md).
4. **Ignition hardware:** `ignitionMode`. Individual Coils needs a cam signal for phase. Without
   it, the firmware fires wasted spark until phase is known
   [fw: controllers/math/engine_math.cpp:76-91]. Set `ignitionPinMode`, dwell
   `sparkDwellValues` (4 ms default; most COP coils want 2-3 ms), `ignitionDwellForCrankingMs`.
5. **Injectors:** `injector_flow` at your running pressure, `fuelReferencePressure` = that
   pressure, `injectorCompensationMode` (None with a referenced regulator, Fixed rail pressure
   for returnless), `injector_battLagCorrTable` from the data sheet, `injectionMode`
   (Sequential needs cam sync; without a cam input it stays sequential in a guessed phase
   [fw: controllers/algo/engine.cpp:610-628]), `stoichRatioPrimary`, flex:
   `flexSensorPin`, `stoichRatioSecondary`. Math: [fuel.md](fuel.md).
6. **Sensors:** `map_sensor_type` (range check: `rusefi_basemap.py --map-sensor`),
   `mapErrorDetectionTooHigh` above peak MAP, CLT/IAT curves (`clt_tempC_1`, `clt_resistance_1`
   and `_2`, `_3`), TPS closed/open (`tpsMin`, `tpsMax`), wideband (`enableAemXSeries` and
   `canWbo1_type` for CAN, or `afr_type` for analog), `vbattDividerCoeff`. See
   [hardware.md](hardware.md).
7. **Fuel tables:** from the script: `veRpmBins`, `veLoadBins`, `veTable`, `lambdaRpmBins`,
   `lambdaLoadBins`, `lambdaTable`. Leave `cltFuelCorr`, `iatFuelCorr`, `postCrankingFactor`
   at their defaults for the first start.
8. **Spark:** from the script: `ignitionRpmBins`, `ignitionLoadBins`, `ignitionTable`. Keep
   `ignitionIatCorrTable` (pulls timing above 40 C). `minimumIgnitionTiming` and
   `maximumIgnitionTiming` protect nothing, see [ignition.md](ignition.md).
9. **Cranking:** `crankingCycleBaseFuel` (60 mg per litre of cylinder is the suggested start
   [fw: integration/rusefi_config.txt:2175]; it is a table by CLT and cycle count, so fill every cell), `crankingFuelCoef`, `primeValues`,
   `cranking_rpm` (550), `crankingTimingAngle` (6 deg), `crankingInjectionMode` (Simultaneous),
   `isCylinderCleanupEnabled` (flood clear: full throttle cuts cranking fuel) [fw: controllers/algo/defaults/default_cranking.cpp:6-30].
10. **Idle:** `idleMode` Open Loop first, valve type and pin, `cltIdleCorrTable` and
    `cltCrankingCorr` so the engine gets air while cranking, `cltIdleRpm`. See [idle.md](idle.md).
11. **Protection:** `rpmHardLimit`, `boostCutPressure`. This is **absolute** pressure,
    compared directly with MAP [fw: controllers/limp_manager.cpp:181-186], so 1 bar of boost at
    sea level is about 201 kPa. The script writes peak MAP + 20 kPa [assumed], capped 10 kPa
    under the MAP sensor top. 0 disables it. `maxInjectorDutySustained`, oil pressure (`minOilPressureAfterStart`,
    `enableOilPressureProtect`), `lambdaProtectionEnable` once the wideband is trusted. See
    [protection.md](protection.md).
12. **Logging:** SD card and TunerStudio log from the first crank. See [logging.md](logging.md).

## 4. Sizing and shaping tables per engine type

**Common rules.** The firmware calculates airmass from VE, MAP, charge temperature and
displacement [fw: controllers/algo/airmass/speed_density_base.cpp:22-28]. With correct injector
data, VE is close to the real volumetric efficiency, so physical numbers are a sane start.
The firmware assumes 0.72 g/cc for **every** fuel when it converts cc/min to g/s
[fw: controllers/algo/fuel/fuel_computer.h:39; controllers/algo/fuel/injector_model.cpp:29-40].
Denser fuels (E85, methanol, about 0.78-0.79) therefore deliver more mass than the model
thinks. The VE table absorbs this, settling a few percent lower. Load axes are whole kPa, and
every axis must be strictly increasing. Put bins where the engine lives: idle MAP, cruise MAP,
just below and at baro, and the boost range.

| Engine | Load axis | RPM axis | VE start | Lambda start | Spark start |
| --- | --- | --- | --- | --- | --- |
| NA, plenum | 20 to about 105 kPa, even | 250 below idle, idle, even to rev limit | 45-65 % at idle, 85-95 % at WOT torque peak | 1.0 to 70 kPa, 0.86 at WOT | firmware shape, WOT 22-28 deg by CR |
| Turbo / supercharger | half the bins 20-100 kPa, rest up to peak MAP + 10 kPa | same | flat above 100 kPa | 0.86 at 100 kPa, about 0.10 richer per 100 kPa boost, floor 0.76 | -0.15 deg per kPa above 100 (about 1 deg per psi), floor 5 deg |
| Big cam | start at 25-30 kPa (idle MAP is high) | idle bin at the real idle, 1000-1100 | low VE below 40 % of the rev limit | 0.93-0.95 at idle | idle 12-18 deg; may need `useSeparateAdvanceForIdle` |
| ITBs | TPS % (Alpha-N, `fuelAlgorithm`) with bins dense below 20 % (0, 2, 4 ... 20, 25, 30, 40 ... 100) | same | VE = filling relative to 101.3 kPa, so it falls steeply at small TPS [fw: controllers/algo/airmass/alphan_airmass.cpp:13-30] | as NA | as NA |
| Rotary | as NA or turbo | to 8500-9000 | as stock cam | as NA or turbo, richer in boost | leading plug 15-20 deg WOT NA, trailing split in `trailingSparkTable` |
| E85 / flex | as the aspiration | | same VE (expect it to settle lower) | same lambda; lambda display strongly preferred | up to +3 deg over gasoline after knock checks |
| Methanol | as the aspiration | | | 0.80 WOT, 0.72 in boost | as E85 |

Engine-type notes:

- **Alpha-N:** IAT is not used unless `alphaNUseIat` is on, so set `iatFuelCorr` or turn that on
  [fw: controllers/algo/airmass/alphan_airmass.cpp:19-22]. `baroCorrTable` applies in every
  fuel strategy when a baro sensor exists [fw: controllers/algo/fuel_math.cpp:455-470]. But its
  menu entry is shown only for Speed Density [ini: baroCorrDialog], so an Alpha-N user cannot
  see it. Many ITB builds keep Speed Density with a MAP sensor fed from all runners. Blend in TPS
  later with VE blends.
- **Rotary:** cylinders = rotors, Two Stroke, `enableTrailingSparks` with trailing pins
  (Controller > Rotary) [wiki: Rotary]. Each rotor fires once per crank turn, so duty doubles
  against a piston engine of the same "cylinder" size.
- **Flex:** `stoichRatioPrimary` 14.7 and `stoichRatioSecondary` 9.0. Stoich is interpolated
  linearly with ethanol %, and a failed flex sensor falls back to primary
  [fw: controllers/algo/fuel/fuel_computer.cpp:43-71]. That is lean on E85, so set protection.
  Size injectors and cranking for E85. Turn on `flexCranking` once the sensor reads.
- **Methanol:** about 2.1x the gasoline fuel flow [wiki: Injectors], hard cold start, and it
  corrodes some injectors and pumps. The script output for methanol is only a rough start.
- **Injector size:** 85 % duty at peak power is the planning limit [wiki: Injectors]. The
  firmware cuts fuel above 110 % at once, or above 96 % after 0.5 s
  [fw: controllers/algo/defaults/default_fuel.cpp:455-460]. Very large injectors on small
  cylinders give idle pulses under about 1 ms beyond dead time. Fill the small-pulse data
  (`injectorNonlinearMode`).

## 5. First-start readiness checklist

Fuel stays disabled (`isInjectionEnabled` off, or injector fuses out) until step 6.

1. **Power and comms:** ECU powers, connects, `VBatt` ("VBatt" in logs) matches a meter.
2. **Sensors at key-on:** "CLT" and "Intake Air IAT" near ambient on a cold engine. "MAP" and
   "baroPressure" near local baro (about 101 kPa at sea level). "TPS" 0 % closed and 100 % at
   WOT. Lambda reads air (lean, off-scale) with the sensor warm.
3. **Bench test** (Controller > Bench test / Injector test; engine stopped): each coil fires
   on its cylinder, with a spark plug grounded or a test light. Each injector clicks on its
   cylinder. Fuel pump, fan and idle valve work. Defaults: 4 ms on, 500 ms off, 3 times
   [fw: controllers/algo/defaults/default_base_engine.cpp:576-578]. The injector test does not
   start the pump, but a pressurised rail sprays fuel [wiki: Bench-Testing]. With injectors in the
   engine this puts liquid fuel in the cylinders; pull the plugs or crank to clear it before cranking,
   and keep ignition sources away from sprayed fuel [assumed: standard shop practice].
4. **Fuel pressure:** gauge at key-on prime (`startUpFuelPumpDuration`, 4 s) and holding.
   For a referenced regulator, check the pressure drop with vacuum at idle later.
5. **Trigger sync, cranking with fuel off:** steady "RPM" of about 150-300 rpm [wiki:
   HOWTO-Start-An-Engine], "Trigger Error Counter" not rising, and cam sync if fitted. Capture
   a trigger log if in doubt ([trigger.md](trigger.md)).
6. **Timing light:** `timingMode` fixed, `fixedTiming` on a mark you can read (for example 10),
   crank or idle, and adjust `globalTriggerAngleOffset` until the light matches. Then back to
   dynamic [wiki: How-Do-I-Set-My-Trigger-Offset]. Zero per-cylinder trims, latency correction
   and Lua timing first: they still apply in fixed mode. On wasted spark, check that the light reads
   the same on the other cylinder of the pair.
7. **Enable fuel**, start with the throttle closed, and log. Keep the first runs short.

**Abort at once (key off) when:**

- "Trigger Error Counter" climbs, or RPM jumps while cranking: sync problem.
- The timing light does not match the commanded value, or drifts with RPM.
- Lambda leaner than 1.05 or richer than 0.70 for more than a few seconds after start.
  Wet plugs or fuel in the oil mean flooding.
- Oil pressure does not rise within a few seconds.
- CLT climbs fast with no fan, or a fuel leak, smoke, or misfire bangs appear.
- "Fuel: injector duty cycle" over 85 % at any point.
- "MAP" at idle far from the expected value (vacuum leak or wrong sensor setting).

## 6. Worked example

Described engine: 1.8 L inline 4, CR 10.0, turbo at 0.8 bar peak, pump gasoline, stock cam,
550 cc/min injectors rated at 3 bar on a referenced regulator at 3 bar, dead time 0.9 ms,
idle 900, rev limit 7600, target 220 hp, MPX4250 MAP, uaEFI, tune in lambda.

```
cat > engine.json <<'EOF'
{"cylinders": 4, "displacement": 1.8, "rev_limit": 7600, "compression": 10.0,
 "aspiration": "turbo", "max_boost": "0.8bar", "fuel": "gasoline",
 "injector_flow": "550cc", "injector_pressure": "3bar", "fuel_pressure": "3bar",
 "regulator": "referenced", "cam": "stock", "idle_rpm": 900, "deadtime": 0.9,
 "target_power": "220hp", "map_sensor": "MPX4250"}
EOF
python scripts/rusefi_basemap.py --engine-file engine.json --msq current.msq --out basemap.json
```

Every pressure needs a unit (`"0.8bar"`, `"12psi"`, `"80kpa"`). A bare number is refused,
because 0.8 could mean bar or kPa. Values outside plausible ranges are refused too, and the
message says how the input was read. `current.msq` is the user's tune with Lambda display, so
the targets are written as lambda. Without `--msq`, give `--mixture-units`. If the tune uses
another load source (Alpha-N, MAF, or an axis override), the output starts with a
`LOAD MISMATCH` warning. Confirm with the user before applying.

Key output (re-run after the review fixes; numbers unchanged):

- Required-fuel sanity: 542 mg air per cylinder at 100 % VE, 5.58 ms open time plus dead time.
- Idle 900 rpm at 35 kPa: 1.70 ms. That is only 0.8 ms beyond dead time, so check the
  small-pulse data.
- WOT at 181 kPa: 11.2 ms, 44 % duty at 4700 rpm and 68 % at 7600 rpm.
- The 220 hp target needs 397 cc/min at 85 % duty, so the 550s run about 61 %.
- MPX4250 usable to about 245 kPa: OK for 181 kPa. Boost cut 201 kPa **absolute**
  (181 + 20 kPa margin).
- Axes: RPM 650, 900, 1400 ... 7100, 7600. Load 20, 31 ... 89, 100, 112 ... 188, 200 kPa.
- Spark: WOT basis 23 deg at 100 kPa, falling to 5-8 deg at 200 kPa. Lambda 1.0 to 70 kPa,
  0.86 at 100 kPa, 0.78 at peak boost.

`basemap.json` then holds `cylindersCount`, `displacement`, `rpmHardLimit`, `map_sensor_type`
(MPX4250), `boostCutPressure` (201), `injector_flow`, `fuelReferencePressure`,
`injectorCompensationMode`, `stoichRatioPrimary`, `fuelAlgorithm` (Speed Density),
`veOverrideMode`, `afrOverrideMode` and `ignOverrideMode` (None, so all three tables follow MAP),
the three axes pairs, `veTable`, `lambdaTable`, `ignitionTable`, `crankingCycleBaseFuel` (27 mg)
and `primeValues`, each with a reason. Review it with `rusefi_tune.py` and let the human apply it.
The report ends with "You must still set by hand": firing order, trigger, pins, `ignitionMode`,
dwell, dead-time table, sensor calibrations, wideband, idle, oil protection and knock. Leave boost
control off and the wastegate on its spring until fuelling and knock detection are proven.

Common mistakes seen when coming from other ECUs:

- Entering the injector flow at the **rated** pressure while running another pressure.
  `injector_flow` must match `fuelReferencePressure`.
- Looking for "required fuel". rusEFI has none; injector data and displacement replace it.
- Reading AFR targets as fuel-specific. The AFR view of `lambdaTable` is gasoline scale.
- Writing psi into a metric tune or AFR into a lambda tune. Check the two display settings first.
- Leaving the default axes. They stop at 4700 rpm before the last bin, and the spark load stops
  at 120 kPa.
- Tuning spark with fixed mode left on, or trusting `fixedModeTiming`.

## 7. Command sheet for the user

Run these from the skill folder, with Python 3.9 or later. Nothing here talks to the ECU; you
apply the result in TunerStudio.

```
# 1. Get your tune: connect TunerStudio, File > Save As -> current.msq.
#    Get the matching .ini (the command below prints where to find it).
python scripts/rusefi_tune.py info current.msq

# 2. Write the engine facts with units on every pressure, then preview the numbers.
python scripts/rusefi_basemap.py --engine-file engine.json --msq current.msq --ini board.ini

# 3. Write the changes file and read the report, especially warnings and "set by hand".
python scripts/rusefi_basemap.py --engine-file engine.json --msq current.msq --ini board.ini \
    --out basemap.json

# 4. Show every change before anything is written.
python scripts/rusefi_tune.py apply current.msq basemap.json -o basemap.msq --ini board.ini --dry-run

# 5. Write a NEW tune; current.msq is never changed.
python scripts/rusefi_tune.py apply current.msq basemap.json -o basemap.msq --ini board.ini

# 6. Lint the result and fix errors before loading it.
python scripts/rusefi_tune.py check basemap.msq --ini board.ini
python scripts/rusefi_tune.py diff current.msq basemap.msq --ini board.ini

# 7. Set the "set by hand" items in TunerStudio, then work through section 5 before cranking.
```

In TunerStudio, open `basemap.msq` with File > Open (it asks to load it into the ECU), then burn.
Keep `current.msq` as the way back. Checked end to end on a uaEFI Pro tune from 2026-09: apply
and check ran with 0 errors.
