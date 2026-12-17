# Engine tuning: corrections

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What a correction is
- Base tables first, corrections neutral
- Model or trim: avoid counting twice
- Fuel corrections
- Spark corrections
- Boost corrections
- Limits that move with temperature
- How corrections stack
- Sensor faults turn corrections against you
- Testing and logging corrections
- What to check in a tune

Corrections are the tables that change fuel, spark, boost, idle and limits when
conditions move away from those the base tables were tuned at: intake air
temperature (IAT), coolant temperature (CLT), barometric pressure, fuel
temperature, battery voltage and gear. This file pulls them together for a
review. Details stay where they are:

- How much spark the knock limit moves per kelvin: [ignition.md](ignition.md),
  "What moves spark demand and the knock limit".
- Charge temperature on boost and intercoolers: [forced-induction.md](forced-induction.md).
- Cranking, after-start, warm-up, heat soak and altitude: [driveability.md](driveability.md).
- Dead time against battery voltage: [fuelling.md](fuelling.md), "Injector data errors".
- Thresholds where a correction stops and a protection starts: [limits.md](limits.md).

Names, units, whether a table multiplies or adds, and the order an ECU applies
them in are ECU specific. Check them in the ECU skill before proposing a value.

## What a correction is

| Kind | Purpose | Example | Wrong if |
| --- | --- | --- | --- |
| Physics | Keep the fuel model true when a condition changes | Air density from charge temperature, dead time from voltage | It is tuned by feel instead of computed or measured |
| Knock margin | Give up spark or boost where the knock limit falls | IAT and CLT spark retard, IAT boost reduction | It also pulls spark in cells that are not knock limited |
| Driveability | Make a cold or hot engine run well | Warm-up enrichment, cold advance, idle target by CLT | It is used to hide a base table error |
| Protection | Reduce stress before a threshold is reached | Cold rev limit, hot-coolant boost cut | It acts so late that it is really a cut |

A correction works inside the normal range of a condition. Past the edge of that
range, a protection takes over ([limits.md](limits.md)). Know where the
hand-over is for each channel: an IAT spark trim that ends at 60 C with no
derate above it leaves 60 to 90 C uncovered.

## Base tables first, corrections neutral

- Tune the base fuel and spark tables at the reference condition: engine at
  normal operating temperature, IAT near what the car normally sees, every
  correction at its neutral value (0 % or 100 %, or 0 deg) in that range.
- Fuel tuned during warm-up has the warm-up enrichment built in. Remove those
  samples ([log-analysis.md](log-analysis.md), steady-state filters).
- MegaSquirt warns that enabling its MAT/CLT blend curve means low-rpm VE must
  be tuned again, because VE had been absorbing the density error
  [src: ms2-tsms-reference]. The same holds for any correction switched on or
  reshaped after the base tune: plan a re-check of the cells it moves.
- Tune corrections last, one at a time, by changing only that condition: a
  hot-IAT pull, a cold start, a hot-coolant pull. A correction tuned from a log
  where two conditions moved at once is a guess.

## Model or trim: avoid counting twice

Many ECUs build the ideal-gas density change into the speed-density
equation, then also offer a trim table on top. Both together count the same
effect twice.

- Haltech: with its automatic air-temperature compensation on, the air
  temperature correction table is an extra correction and should be all 0 %
  before tuning starts [src: haltech-air-temp-correction].
- Adaptronic: in its preferred mode one charge temperature is estimated from IAT
  and CLT and used for density; the separate trim is normally left at zero
  [src: adaptronic-temp-comp].
- MegaSquirt 2: the MAT air density curve is the whole correction shown as a
  table, from the ideal gas law, typically 125 % cold to 75 % hot
  [src: ms2-tsms-reference]. Speeduino's default IAT density curve also follows
  the ideal gas law [src: speeduino-iat-density].

Before changing any fuel temperature table, find out from the ECU skill whether
it is the model or a trim, and what value is neutral.

## Fuel corrections

### Air and charge temperature

- Ideal gas: density is proportional to 1 / absolute temperature. From 20 to
  30 C that is 3.3 % less air (293 / 303) (our arithmetic). HP Academy teaches
  about 2.5 % per 10 deg [src: hpa-air-temp-compensation]. The two differ; use
  the physics, and let the engine's own log show how close the sensor is to the
  real charge.
- The sensor does not read the charge temperature. At low airflow the manifold
  and port heat the air toward coolant temperature; at high airflow the air
  passes too fast to pick up much heat [src: ms2-tsms-reference]. ECUs therefore
  blend CLT into the temperature used for density, more at low flow:
  - Adaptronic: starting heat-soak weight about 70 % coolant at idle, about 20 %
    on boost at higher rpm [src: adaptronic-temp-comp].
  - rusEFI: charge temperature = CLT x (1 - k) + IAT x k, with k from 0.25 at low
    rpm or closed throttle to 0.9 at high rpm and wide open throttle
    [src: rusefi-speed-density].
- Symptom of a wrong blend, with coolant steady: the mixture goes richer as IAT
  rises means IAT is weighted too little; leaner means too much
  [src: adaptronic-temp-comp]. See [forced-induction.md](forced-induction.md)
  for the boosted case.
- A hot IAT reading after a hot restart is often heat soak of the sensor, not
  hot charge ([driveability.md](driveability.md)). Do not tune the density curve
  from heat-soaked idle data.
- Speeduino notes the hot end of the default curve may need changing for very
  hot inlet air from heat soak or boost [src: speeduino-iat-density].

### Coolant

Cranking, after-start and warm-up enrichment all run on coolant temperature.
They are in [driveability.md](driveability.md). Check that every CLT fuel
correction reaches its neutral value at normal operating temperature, or the
base tune hides it.

### Barometric pressure

- Alpha-N (throttle load) needs a baro correction. Speed density measures
  manifold pressure, so the inlet side corrects itself, but the exhaust side
  does not: air through the engine depends on exhaust pressure too
  [src: hpa-forum-baro-ve].
- It matters mainly where baro changes a lot, for example a car driven in the
  mountains. The complete fix is an exhaust pressure sensor with an ECU that
  uses it; otherwise a baro compensation table [src: hpa-forum-baro-ve].
- MegaSquirt takes baro from a MAP reading at power-on or from a second sensor;
  the modern correction curve is 100 % everywhere and then trimmed up or down
  from logs [src: ms2-tsms-reference]. A speed-density baro trim far from 100 %
  near sea level is a flag. Altitude itself is in
  [driveability.md](driveability.md).

### Fuel temperature

- Injectors meter volume; the engine needs mass. Hot fuel is less dense, so the
  same pulse delivers less fuel.
- Gasoline expands about 0.00069 per deg F [src: nist-meter-corrections-2006],
  that is about 0.12 % per K. Measurement Canada tables for 730 kg/m3 gasoline
  give the same, about 1.25 % per 10 K between 5 and 35 C
  [src: mc-vcf-gasoline]. Anhydrous ethanol: about 1.07 % per 10 K, 802 to
  776 kg/m3 from 5 to 35 C [src: mc-vcf-ethanol].
- So fuel that warms 30 K (a returning rail on a hot day) delivers about 3.5 to
  4 % less mass per pulse (our arithmetic). On a lean-limited full-load cell
  that is worth a correction.
- Adaptronic computes fuel density from fuel temperature and ethanol content and
  strongly recommends it on E85; it states ethanol's density changes faster
  with temperature than petrol's [src: adaptronic-flex-fuel]. The density
  tables above show the opposite (ethanol slightly slower than gasoline). The
  correction is worth having either way; do not use that claim to size it.
- MegaSquirt 3 has a percentage fuel adjustment by fuel temperature, 0 % meaning
  none [src: ms3-tsms-reference]. A flex-fuel sensor often reports fuel
  temperature too ([fuels.md](fuels.md)).
- Fuel that boils in the rail is a hot-restart problem, not a density
  correction ([driveability.md](driveability.md)).

### Battery voltage

Injector dead time rises as voltage falls ([fuelling.md](fuelling.md)). Inductive
coils need more dwell at lower voltage [src: ms2-tsms-reference]. Both are
component data, not tuning: take them from the supplier, not from a log.

## Spark corrections

### Intake air temperature

- Spark retard with IAT protects the knock limit. MegaSquirt describes its
  MAT-based retard as mainly for forced induction, where the charge heats up
  [src: ms2-tsms-reference]. Speeduino gives pulling timing above about 100 C
  as a common example [src: speeduino-iat-retard].
- Size: the published octane slope gives about 1.4 deg per 10 K near the knock
  limit; practitioners often use less, starting at 50 to 60 C. Both are in
  [ignition.md](ignition.md). Use the steeper figure as the safe default for
  knock-limited cells.
- Shape it by load if the ECU allows. Cells limited by best torque (light load)
  need little or no IAT retard; knock-limited cells (high load, boost) need it.
  A one-dimensional trim that pulls at idle and cruise costs economy and EGT
  for no knock margin.
- On boost, intake temperature also drives pre-ignition and super-knock
  ([forced-induction.md](forced-induction.md)). Size the trim from knock data
  at the hottest charge the car will see.

### Coolant temperature

- Hot: the knock limit falls about 1 deg per 10 K of coolant, more at low rpm
  ([ignition.md](ignition.md)). A boosted or high-compression engine needs
  retard above normal operating temperature, before the coolant protection
  derate in [limits.md](limits.md).
- Cold: MegaSquirt's cold-advance curve can add timing during warm-up; some
  engines want retard instead, to heat the catalyst [src: ms2-tsms-reference].
  A cold engine burns slower and knocks less, so a little advance helps
  driveability [assumed]. On a road car with a catalyst, the OEM warm-up
  retard is part of the emissions strategy; keep it.
- Cold advance must fade to zero before normal temperature, and must not reach
  high-load cells on boost: a cold engine with cold advance at full boost
  meets hot charge air.

### Other spark trims

Fuel blend (flex), per cylinder, gear and knock-learned trims are covered in
[fuels.md](fuels.md) and [ignition.md](ignition.md).

## Boost corrections

- Haltech's closed-loop target corrections lower boost for very hot intake air,
  for very hot coolant or a cold engine, and in low gears for traction
  [src: haltech-boost-corrections].
- MegaSquirt 3 holds boost control off until coolant is above a set value, and
  can set closed-loop targets per gear [src: ms3-tsms-reference].
- Order of preference when charge gets hot on a knock-limited engine: less boost
  before more retard. Large retard under boost raises exhaust temperature
  ([ignition.md](ignition.md)).
- Baro and turbo speed: at altitude the same manifold pressure needs a higher
  pressure ratio ([driveability.md](driveability.md)). No maker document was
  found for a baro-based boost target trim; check what the ECU offers, and check
  the compressor map at the lowest baro the car will see [assumed].

## Limits that move with temperature

- Cold rev limit: MegaSquirt 2 can lower the rev limit on a cold engine, with an
  optional throttle override for emergencies [src: ms2-tsms-reference].
  Adaptronic's rev limit is a 2D table against coolant
  [src: adaptronic-engine-protection].
- Cold boost: see the section above.
- Oil temperature: cold oil is thick and pressure is high; hot oil is thin and
  pressure low. Set oil pressure protection from hot-oil data
  ([limits.md](limits.md)). No maker document was found for a rev limit keyed to
  cold oil temperature; where oil temperature is logged, it is a better warm-up
  signal than coolant [assumed].

## How corrections stack

- Fuel corrections usually multiply; spark corrections usually add degrees
  [assumed: check in the ECU skill]. Example: 110 % warm-up x 103 % IAT x
  98 % baro = 111 % total (our arithmetic).
- Several modest corrections can add up to a large change. For each test
  condition, write the total of every fuel and spark correction that applies,
  and check it against the clamps the ECU has.
- Spark: an IAT retard, a CLT retard and knock retard all at once can reach
  levels where exhaust temperature rises ([ignition.md](ignition.md)). Check the
  sum at the hottest expected condition.
- Corrections can also cancel. A cold-advance curve that adds what an IAT
  retard pulls on a cold morning with a heat-soaked sensor leaves the engine at
  base timing with no one having decided that.

## Sensor faults turn corrections against you

- An open-circuit thermistor reads very cold: Toyota documents -40 C for an
  open coolant circuit and 140 C or more for a short
  [src: toyota-prius-ect-dtc]. Haltech's diagnosis page gives about -20 C for
  an unplugged sensor and about 120 C for a short to ground, at the ends of the
  calibration [src: haltech-temp-sensor-diagnosis].
- Through the corrections, a cold reading on a warm engine asks for full
  warm-up enrichment, cold advance on IAT or CLT, and possibly the cold rev
  and boost limits (our inference). The air density curve sees very dense
  air and adds fuel. On a hot engine that is rich running and possibly
  advanced timing at load.
- So set range checks and a fail-safe value for IAT and CLT, as in
  [limits.md](limits.md). Examples: Toyota's ECM assumes 80 C coolant in
  fail-safe [src: toyota-prius-ect-dtc]; MegaSquirt 3 limp mode substitutes a
  fixed IAT and blends coolant from a cold to a warm value over a set time, and
  can cap rpm, boost and timing [src: ms3-tsms-reference]; Haltech turns the
  fans on when a coolant sensor fault is flagged
  [src: haltech-temp-sensor-diagnosis].
- A plausible but wrong reading is worse than a fault. An IAT sensor in the hot
  engine bay or before the intercooler reads too high; one in a dead corner
  reads too low on boost. Check the sensor position before tuning the curve.

## Testing and logging corrections

- Log every correction as a channel if the ECU allows: IAT fuel, CLT fuel, baro,
  fuel temperature, IAT spark, CLT spark, boost target trims, and the final
  fuel and spark. Without them a log cannot say which correction acted
  ([log-analysis.md](log-analysis.md)).
- Test one condition at a time, everything else at reference:
  - IAT: back-to-back pulls with a heat-soaked and a cooled intercooler, same
    coolant. Lambda error against IAT shows the density blend; knock against IAT
    shows the spark trim.
  - CLT: a cold start logged to full temperature, with light, steady driving.
    Lambda error should stay near zero as each warm-up correction fades.
  - Fuel temperature: lambda error at a fixed full-load cell, cool fuel against
    hot fuel.
  - Baro: only a drive at a different altitude shows it.
- Seasons: a tune finished in winter has never seen its hot corrections. Ask
  when the tune was done, and treat the hot end of every correction as
  untested until a hot log shows it.

## What to check in a tune

| What you see | Why it is a problem | What to do |
| --- | --- | --- |
| Air temperature trim non-zero while the ECU's density model is on | Counts the same effect twice [src: haltech-air-temp-correction] | Zero the trim, re-check the cells it moved |
| No IAT spark retard on a boosted or high-compression engine | No knock margin on a hot day ([ignition.md](ignition.md)) | Add retard in knock-limited cells, sized from hot knock data |
| IAT retard that is equal at every load | Pulls spark where there is no knock | Make it load dependent, or limit it to high load |
| IAT spark or boost trim ends below the hottest logged IAT with no derate past it | Uncovered range | Extend it, and add the IAT derate in [limits.md](limits.md) |
| Warm-up enrichment or cold advance not neutral at normal temperature | Base tune hides it; changes when the thermostat changes | Make it neutral, re-check base |
| Cold advance reaching boosted cells | Hot charge with extra spark | Limit it to low load |
| No hot-coolant spark retard or boost cut on a knock-limited engine | Knock margin falls about 1 deg per 10 K ([ignition.md](ignition.md)) | Add retard, then the derate in [limits.md](limits.md) |
| Speed-density baro trim far from 100 % at sea level | A VE error moved into baro | Bring it to 100 %, re-tune VE |
| Alpha-N tune with no baro correction | Wrong fuel at any other altitude or weather | Add it |
| No fuel temperature correction on E85 or a returnless system in a hot car | Lean when fuel is hot | Log fuel temperature; add a density correction |
| IAT or CLT fail-safe value very cold, or no range check | A broken wire gives full cold enrichment and advance | Set range checks and a warm fail-safe value |
| Large stacked total at the hottest or coldest condition | Corrections add up | Write out the total, check the ECU clamps |
| Corrections tuned at the same time as the base tables | Cannot tell which one is wrong | Base first, then one correction at a time |
