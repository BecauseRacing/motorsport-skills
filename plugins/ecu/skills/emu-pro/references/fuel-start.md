# EMU PRO: fuel at start, transients and overrun

Citations: see [sources.md](sources.md). No marker means [assumed].
Contents (read only the section you need):
- 1. Cranking: activation and states
- 2. Cranking fuel
- 3. Prime pulse
- 4. After-start and warm-up
- 5. Fuel film (transient fuel)
- 6. Overrun fuel cut
- 7. Fuel cut by limiters and other strategies
- 8. Base maps as observations
- Flaws to look for

Split from [fuel.md](fuel.md) (fuel model, injectors, pressure, rails, corrections). Lambda and trims:
[lambda.md](lambda.md). Cranking idle air: [idle.md](idle.md); cranking ignition and overrun ignition: [ignition.md](ignition.md);
GDI pump cranking behaviour: [gdi.md](gdi.md). Shown value = raw / `divider`. Table axes are defaults from
`project0_261_05.xml`; a project can change every axis [pdf: guide p24]. In `<v data>` the X index runs fastest
[maps: BMW S54B32].

## 1. Cranking: activation and states

`cranking/state` (`eCrankingState`): -4 "Blocked: gearbox safety condition", -3 "Blocked: clutch switch active
required", -2 "Blocked: brake switch active required", -1 "Blocked: accelerator position fuel cut", 0 "Inactive",
1 "Start delay", 2 "Active" [enum: eCrankingState]. `engine/state`: 0 "Inactive", 1 "Cranking", 2 "Running" [enum: eEngineState].

| Id | Meaning | Unit, range | Default |
| --- | --- | --- | --- |
| `cranking/startDelay` | delay from first rotation to first fuel, for oil pressure build-up | s, /10, 0-10.0 | 0 (scalar) |
| `cranking/engineRpmMax` | above this the engine counts as running | rpm, /0.1, 0-2000 | 500 |
| `cranking/requiresBrake` / `requiresClutch` | switch must be active to inject; enables autostart | bool | 0 |
| `cranking/gearboxSafetyCondition` | 0 "Neutral or parking gear engaged", 1 "Parking gear engaged" | enum | 0 |
| `cranking/fuelCutAcceleratorMin` | no fuel while cranking above this pedal position (flood clear) | %, 0-100 | 90 |

[def: cranking/engineRpmMax] [help: cranking#startDelay] [help: cranking#engineRpmMax] [help: cranking#requiresBrake]
[enum: eGearboxCrankingSafety] [help: cranking#fuelCutAcceleratorMin]
- `engineRpmMax` stores raw 50 for 500 rpm (divider 0.1). The gearbox condition replaces the clutch requirement
  for DSG, automatic planetary and GM 8L gearboxes [def: cranking/gearboxSafetyCondition].
- `startDelay` became a table in 220.1; the revolution counter `engine/revolutionsAfterDelay` counts from the end of
  the delay (since 225.0) [pdf: changelog p17] [pdf: changelog p15] [def: engine/revolutionsAfterDelay].

## 2. Cranking fuel

While cranking is active [help: cranking#volumetricEff] [help: cranking#lambdaTarget] [help: cranking#fuelVolumeCorr]:
- `cranking/volumetricEff` replaces `engine/volumetricEff`: %, /10, 1.0-200.0, default 40.0, X `sensors/tps1`
  (default axis since 102.0); declared width 3 but with 5 axis values 0/25/50/75/100 %
  [def: cranking/volumetricEff] [pdf: changelog p33].
- `cranking/lambdaTarget` overrides the fuel lambda target: λ, /100, 0.50-2.50, default 0.80 at 0 °C and 0.90 at 70 °C.
  Lower is more fuel; 1.00 is stoichiometric for the selected fuel.
- `cranking/fuelVolumeCorr`: %, 0-2000 (range raised from 250 in 102.0), 0 % = no change, 100 % = double fuel.
  Default 4 x 3, X `engine/revolutionsAfterDelay` (0, 10, 50, 100), Y CLT (0, 40, 80 °C):
  0 °C 200/100/50/0 %, 40 °C 150/50/10/0 %, 80 °C 0 % [def: cranking/fuelVolumeCorr] [pdf: changelog p33].
- `cranking/injectionAngle`: °BTDC, 0-720, default 200 over CLT [def: cranking/injectionAngle]. The help for
  `injectionRailMode` says the cranking rail uses its own rail's injection angle table and control method
  [help: cranking#injectionRailMode]; which one wins is not documented. Test: change one and watch
  `fuel/rail1/injectionAngle` while cranking.
- `cranking/injectionRailMode` (`eCrankingInjectionRailMode`, shown with 2+ rails): 0 "Rail 1", 1 "Rail 2", the only
  rail used during cranking and for the prime pulse. With Rail 1 direct and pump cranking behaviour "Build pressure
  min", Rail 2 injects while cranking and after it until the rail reaches the start-up minimum pressure or the
  fuel cut timeout ends [enum: eCrankingInjectionRailMode] [help: cranking#injectionRailMode]. Added in 222.0
  [pdf: changelog p15].
- `fuel/corrections/source` bit 1 "Cranking" and `fuel/cutSource` bit 0 "Cranking" show the phase in a log
  [enum: eFuelCorrectionSource] [enum: eFuelCutSource].
- As the help reads, cranking fuel is the normal model run with cranking VE, cranking lambda and the volume
  correction. Whether after-start and warm-up also apply during cranking is not documented.

## 3. Prime pulse

- `cranking/primePulseActivation` (`ePrimePulseActivation`): 0 "None" (default), 1 "On power cycle", 2 "On first crank
  signal" [enum: ePrimePulseActivation]. The 110.3 changelog calls option 2 "On first trigger signal" [pdf: changelog p29].
- `cranking/primePulseCorr`: %, -100 to 500, 2 points over CLT, default 0: "amount of fuel" for the prime pulse
  [def: cranking/primePulseCorr] [help: cranking#primePulseCorr]. The base the percent applies to is not documented;
  the help item carries an internal note that the VE-based meaning is unclear when the crank is not turning.
- Rail: the prime pulse help says Rail 1 only, the `injectionRailMode` help says the selected cranking rail
  [help: cranking#primePulseActivation] [help: cranking#injectionRailMode].
- Log bit 0 "Prime pulse" in `fuel/corrections/source` [enum: eFuelCorrectionSource].

## 4. After-start and warm-up

| Id | Unit, range | Default axes | Default |
| --- | --- | --- | --- |
| `fuel/corrections/afterStart` | %, 0-1000 | X `engine/runTime` (0, 2, 4 s), Y CLT (0, 40, 70 °C) | 0 |
| `fuel/corrections/warmup` | %, 0-250 | X CLT (0, 40, 70 °C) | 0 |

[def: fuel/corrections/afterStart] [def: fuel/corrections/warmup]
- After-start: dose correction right after start; warm-up: coolant temperature correction
  [help: fuel#corrections/afterStart] [help: fuel#corrections/warmup]. Both are % added fuel (0 % = none)
  [assumed from the 0 default and the cranking volume wording]. `engine/runTime` is seconds since start (/100).
- Bits 2 "Afterstart" and 3 "Warmup" in `fuel/corrections/source` show them active [enum: eFuelCorrectionSource].
- After-start has no decay rate: it ends where the table reaches 0 % along the runtime axis. An after-start row that does not reach
  0 at its last runtime column holds that value for as long as the engine runs (edge clamp [pdf: guide p25]).
  The same holds for warm-up above the last CLT point.
- Lambda target CLT correction is separate (λ offset): [lambda.md](lambda.md).

## 5. Fuel film (transient fuel)

Model: fuel sticks to the intake walls and evaporates. Film grows with manifold pressure, lower RPM, lower engine
and charge temperature, and richer mixture. The target film volume is set in uL per cylinder, and each cylinder's
corrections are tracked separately. After a sudden change of the target a correction is applied and decays over a
set duration, with separate durations for building and shrinking the film [help: fuel#film] [pdf: howto-fuelfilm p2].
This replaces a classic TPS/MAP-rate acceleration enrichment (AE); there is no other AE strategy in the definition.

| Id | Meaning | Unit, range | Default |
| --- | --- | --- | --- |
| `fuel/film/enable` | on/off | bool | 0 |
| `fuel/film/activInstantCorrMax` | target change that triggers a correction | uL, /10, 0.1-25.5 | 1.0 |
| `fuel/film/integAccChangeToRst` | "Accelerator change to reset" (integrator) | %, /10, 0.1-25.5 | 5.0 |
| `fuel/film/target/offset` | added to the target | uL, /10, 0-5000.0 | 0 |
| `fuel/film/target/base` | target over efficiency load (20-100 %) | uL, /10 | 0 to 8.0 |
| `fuel/film/target/corrRpm` | % over RPM 1000/2000/8000 | %, -500-500 | +5/0/-20 |
| `fuel/film/target/corrLambda` | % over `sensors/lambda1` 0.70/0.90/1.10 | %, -100-120 | +5/0/-10 |
| `fuel/film/target/corrEngCoolantTemp` | % over CLT 0/90/120 °C | %, -100-500 | +20/0/-5 |
| `fuel/film/target/corrIntakeChargeTemp` | % over charge temp 0/30/80 °C | %, -100-500 | +5/0/-20 |
| `fuel/film/incrDuration/base` | decay time while the film grows | ms, 0-4000 | 200 |
| `fuel/film/decrDuration/base` | decay time while the film shrinks | ms, 0-4000 | 200 |
| `fuel/film/durationCorrRpm`, `...EngCoolantTemp`, `...IntakeChargeTemp` | duration corrections | %, -500-500 | as target |

[def: fuel/film/target/base] [def: fuel/film/activInstantCorrMax] [help: fuel#film/activInstantCorrMax]
[help: fuel#film/target/base] [help: fuel#film/incrDuration/base]
- The help gives no text for the integrator, `integAccChangeToRst` and `target/offset`; their effect is not documented.
- `corrLambda` has the measured `sensors/lambda1` as its default X axis, while the help and how-to say the mixture
  term is represented by the lambda target [def: fuel/film/target/corrLambda] [help: fuel#film] [pdf: howto-fuelfilm p2].
  With the default axis a cold or failed sensor (fail-safe 0.980) moves the film target; check which channel the
  project's axis uses and `sensors/lambda1/diagnostics`.
- Channels: `fuel/film/state` (`eFuelFilmState`: 0 "Disabled", 1 "Instant correction", 2 "Increasing film",
  3 "Decreasing film", 4 "No fuel - film decay"), `fuel/film/target` (uL), `fuel/film/volumeCyl1`.. and
  `fuel/film/correctionCyl1`.. (uL, /10, signed), `fuel/film/integVolume`, `target/corrSource` and
  `durationCorrSource` bit fields [enum: eFuelFilmState] [enum: eFuelFilmTargetCorrSrc] [def: fuel/film/correctionCyl$].
- Short term trim is suspended while film is active (state -9 "Suspended: Fuel film active")
  [enum: eShortTermFuelTrimState].
- 226.0 fixed film when the firing order listed more cylinders than the cylinder count [pdf: changelog p13].

Tuning per the how-to [pdf: howto-fuelfilm p3] [pdf: howto-fuelfilm p4]: good base map, engine warm, short term
trim off. Constant RPM (about 2000, above idle control), pedal to 100 % for 1-2 s, then release; not a quick
stab-and-lift. A lean spike means too little film: double the whole target base table and repeat until it helps,
then refine. Peak target can be tenths to thousands of uL: small for ITB with injectors near the port, large for
long runners and ethanol. Duration too short: lambda right at first, then a lean spot; too long: a rich spot after.
Then tune the correction tables for RPM, pedal amount and temperatures.

## 6. Overrun fuel cut

Overrun = pedal released and RPM above a threshold [help: overrun#overrun]. `overrun/state` (`eOverrunState`):
-5 "Blocked: Activation delay", -4 "Blocked: cruise control override", -3 "Blocked: ALS override", -2 "Blocked: gear
shift blip override", -1 "Blocked: idle override", 0 "Disabled", 1 "Inactive", 2 "Enter ignition ramp", 3 "Active",
4 "Exit ignition ramp" [enum: eOverrunState].

| Id | Meaning | Unit, range | Default |
| --- | --- | --- | --- |
| `overrun/enable` | on/off | bool | 0 |
| `overrun/acceleratorThreshold` | active only below this pedal position | %, /10, 0-25.0 | 2.0 |
| `overrun/acceleratorHysteresis` | | %, /10, 0-10.0 | 0.5 |
| `overrun/engRpmTholdType` | 0 "Absolute", 1 "Idle target offset" | enum | 1 |
| `overrun/engRpmThreshold` | turn-on RPM (Absolute) | rpm, 500-20000 | 1600 |
| `overrun/engRpmIdleOffset` | turn-off offset above idle target (Idle target offset) | rpm, 0-20000 | 200 |
| `overrun/engRpmHysteresis` | | rpm, 50-2000 | 100 |
| `overrun/activationDelay` | conditions must hold this long | s, /100, 0-2.50 | 0 |
| `overrun/fuelCorr` | fuel change while active, over RPM | %, -100-100 | -100 (full cut) |

[def: overrun/fuelCorr] [def: overrun/engRpmTholdType] [enum: eOverrunRpmTholdType] [help: overrun#fuelCorr]
[help: overrun#engRpmIdleOffset]
- The idle-offset mode was added in 232.0 and is the definition default [pdf: changelog p7].
- `overrun/fuelCorr` 0 % means no change; -100 % removes all fuel. It is a fuel correction (bit 4 "Overrun" in
  `fuel/corrections/source`) and also a cut source (bit 1 "Overrun" in `fuel/cutSource`) [enum: eFuelCorrectionSource]
  [enum: eFuelCutSource]. Which one is reported for a partial value such as -70 % is not documented.
- The same strategy holds an ignition override with enter/exit ramps, a cylinder cut table (`cylCutType` default
  2 "Only ignition") and an optional DBW target: [ignition.md](ignition.md), [dbw.md](dbw.md) [def: overrun/cylCutType]
  [enum: eCylindersCutType]. Cylinder cut is not executed during the ramps [help: overrun#cylCut].
- Fixed in 261.1: overrun no longer turns on during ALS deactivation when overrun is disabled [pdf: changelog p4].
- Fuel film (state 4 "No fuel - film decay") tracks the wall film while no fuel is injected; on return from a cut
  the film model supplies the refill [enum: eFuelFilmState] [assumed from the state name].

## 7. Fuel cut by limiters and other strategies

- `engine/rpmLimiter/hardFuelCutTarget`: full fuel cut above this RPM, default 4000 rpm (1000-20000)
  [def: engine/rpmLimiter/hardFuelCutTarget] [help: engine#rpmLimiter/hardFuelCutTarget]. Shown in `fuel/cutSource`
  bit 2 "Hard RPM limit". It has no enable switch. The default soft limiter target `engine/rpmLimiter/targetBase` is
  5000 rpm between 71 and 104 °C CLT (3500 outside) [def: engine/rpmLimiter/targetBase], so on definition defaults
  the hard cut at 4000 acts below the warm soft limit. All nine base map projects set 6700-8350 rpm (LT 6700, Mini 6900,
  B48 and B58 7200, S54 and S65 8350) [maps].
- Soft limiting is a cylinder cut with `engine/rpmLimiter/cylinderCutType` 0 "Ignition and fuel", 1 "Only fuel", 2 "Only ignition"
  [enum: eCylindersCutType]. Sources in `engine/cylinderCutSource` include 12 "Injector duty cycle high" and
  13 "Overrun" [enum: eCylindersCutSource]. Details: [protection.md](protection.md).
- Other fuel cut bits (`eFuelCutSource`): 3 Boost limit, 4 DBW safety check, 5 Stop engine switch, 6 Oil pressure
  protection, 7 Lambda guard, 8-9 high-pressure pump, 10 Delayed turn off [enum: eFuelCutSource].
- Per-cylinder evidence: `trigger/executedFuelCut` and `trigger/executedSparkCut` show the cylinders actually cut
  [def: trigger/executedFuelCut].
- Short term trim is suspended during fuel cut and cylinder cut (states -10, -11) [enum: eShortTermFuelTrimState].

## 8. Base maps as observations

ECUMaster's choices for one car each, not recommendations.

| Item | S54B32 | S65B40 | Camaro LT1 |
| --- | --- | --- | --- |
| Cranking RPM max | 500 | 500 | 250 |
| Cranking VE | 70.0 → 40.0 %, CLT x engine cycles | 50.0 % flat | equal to main VE (axis = `engine/volumetricEff/base`) |
| Cranking lambda | 0.80 → 0.90 | 0.80 → 0.90 | 0.85 → 0.90 |
| Volume correction | 46 % at 0 °C → 0 % at 70 °C | 70 → 0 % | 300 % at -20 °C → 20 % at 80 °C |
| Prime pulse | On first crank signal, 20/10 % | None | None |
| After-start | 20 % → 0 at 6 s | all 0 | 30 % → 0 at 20 s |
| Warm-up | 60 % cold → 0 at 65 °C, CLT x RPM | 10 % → 0 at 75 °C, CLT x RPM | 125 % at -20 °C, CLT x MAP |
| Film enable, target peak | on, 20.0 uL | on, 8.0 uL | on, 20.0 uL |
| Overrun fuel | -70 % from 1000 rpm | -100 % | -100 % from 2000 rpm |
| Accelerator fuel cut | 80 % | 90 % | 90 % |

[maps: BMW S54B32] [maps: BMW S65B40] [maps: Camaro Gen6 LT1 LT4]
- LT1 feeds the main VE value into the cranking VE table as its X axis, a 1:1 line: cranking uses the running VE.
- S54's -70 % overrun leaves 30 % fuel on overrun, not a cut.
- Warm-up reaches 0 at 65 °C (S54), 75 °C (S65) and 80 °C (LT1); the LT1 warm-up is 0 in its high-MAP rows.

## Flaws to look for

- `engine/rpmLimiter/hardFuelCutTarget` left at 4000 rpm on an engine that revs higher (section 7).
- `cranking/engineRpmMax` above the engine's lowest stable idle: running is detected late, cranking fuel continues.
- `fuelCutAcceleratorMin` at or below the pedal position used to start (some DBW cars): state -1, no fuel.
- Start delay > 0 with no oil-pressure reason: slow starts.
- Cranking volume correction high on the hot row (Y 80 °C or above): hot-start flooding.
- After-start or warm-up whose last column is not 0 (section 4).
- Warm-up and after-start both large at the same temperature, plus a rich cranking-period lambda target: count all
  three in `fuel/corrections/source` before blaming VE.
- `primePulseActivation` "On power cycle" with a non-zero correction and a car whose ignition is cycled often (wet
  plugs); or prime pulse expected on Rail 2 while the help says Rail 1 only.
- Film enabled with the default 0-8.0 uL target on a large engine: lean tip-in remains. Film tuned with short term
  trim on (the how-to says off).
- Short term trim state -9 for long stretches: film corrections never settle (target too sensitive, `activInstantCorrMax` low).
- Overrun with `engRpmTholdType` "Absolute" and `engRpmThreshold` below the hot idle plus hysteresis: cuts at idle.
- Overrun `fuelCorr` -100 % with no lower RPM column at 0 %: cut stays active down to the turn-off point;
  check the idle dip on re-entry in the log.
- `overrun/activationDelay` 0 on a car with surge on pedal lift: abrupt cut.
- Logged `fuel/cutSource` bit 2 set below the intended rev limit.
