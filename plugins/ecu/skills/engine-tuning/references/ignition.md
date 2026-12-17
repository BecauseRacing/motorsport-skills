# Engine tuning: ignition

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- MBT, CA50 and the shape of the torque curve
- MBT-limited or knock-limited
- What moves spark demand and the knock limit
- Sanity ranges for total advance
- Finding MBT on a dyno
- Building a conservative spark table
- Knock detection
- Knock response and recovery
- Pre-ignition, LSPI and runaway
- Excess retard, EGT and stability
- Dwell, coils, plugs and gap
- What to check in a tune

Spark timing for spark-ignition engines. Fuel properties are in [fuels.md](fuels.md),
boost hardware in [forced-induction.md](forced-induction.md), DI-specific LSPI in
[direct-injection.md](direct-injection.md), rotary and two-stroke differences in
[engine-types.md](engine-types.md), thresholds and cuts in [limits.md](limits.md).
Table names, knock-control logic and units of a real ECU: check in the ECU skill.

## MBT, CA50 and the shape of the torque curve

- MBT (minimum advance for best torque) is the spark timing that gives the most
  torque at one operating point. It moves with speed, load, EGR, temperature and
  charge motion [src: mit-261-lec9]. There is no single "right" number per engine.
- Too early: compression work against a burning charge, more heat loss to the
  walls, and more knock risk. Too late: heat is released far into expansion and
  the work is lost to the exhaust [src: mit-261-lec9].
- The underlying target is combustion phasing, not degrees of spark. The 50 %
  mass-burned point (CA50) at about 8 deg ATDC gives best efficiency in most
  conditions [src: mahle-ca50-2012]. A Sandia DISI study states MBT phasing as
  CA50 of 8 to 10 deg ATDC [src: sandia-klca50-disi-2017]. Exception: very
  unstable combustion (heavy dilution, near misfire) [src: mahle-ca50-2012].
- Spark advance is how far before CA50 you must light the charge. So anything
  that slows the burn (lean, EGR, cold, low turbulence, big chamber, side plug)
  needs more advance for the same CA50. Anything that speeds it needs less.
- Burn duration in crank degrees rises only slowly with rpm, roughly with
  rpm^0.2, because turbulence rises with speed [src: mit-261-lec9]. That is why
  MBT advance rises with rpm but flattens at high rpm. A practitioner figure is
  1 to 1.5 deg more per 1000 rpm [src: ebm-ignition-timing-2017].
- The torque curve near MBT is flat: 5 to 7 deg retard from MBT costs about 1 %
  torque [src: mit-261-lec9]. What this means for the tuner:
  - The last 2 to 3 deg before MBT are worth a fraction of 1 %, often less than
    dyno repeatability [assumed: confirm with back-to-back runs on that dyno].
  - Knock risk does not flatten the same way. On a knock-limited engine, those
    degrees buy almost nothing and spend all the safety margin.
  - "More timing made no more power" means you are on the flat top. Take the
    lower value. Never keep adding until power falls.
  - A small power gain from a large advance step means you are close to MBT.
- With cylinder pressure sensing, tune to CA50 directly. Without it, MBT and the
  knock limit are found by torque and knock observation only.

## MBT-limited or knock-limited

Every operating cell is limited by one of these. Decide which before proposing
a change, because the approach differs.

| | MBT-limited | Knock-limited |
| --- | --- | --- |
| What happens with more advance | Torque peaks, then falls; no knock | Knock appears while torque is still rising |
| Typical regions | Light and part load; NA high rpm | WOT at low rpm [src: mit-261-lec10]; most of the boosted high-load map |
| Best timing | MBT, or 1 to 2 deg less | Knock limit minus a safety margin |
| Higher octane fuel | No gain | Gain (more advance possible) |
| Main risk of a wrong value | Lost efficiency, heat | Engine damage |

- Evidence that octane matters only in knock-limited cells: on a 13:1 CR NA DI
  engine, 93 AKI fuel instead of 88 AKI allowed up to 5 deg more advance along
  the low-speed torque curve, but spark was not substantially different over
  most of the map, so MBT was reachable on 88 AKI there [src: epa-mazda-skyactiv-2016].
- How deep the knock limit can sit: in a 12:1 CR DISI research engine at
  1400 rpm and only 110 kPa intake pressure, knock-limited CA50 approached
  30 deg ATDC, against 8 to 10 deg ATDC for MBT [src: sandia-klca50-disi-2017].
  Boosted engines on pump fuel can be far behind MBT at peak torque.
- Decision rules:
  - Torque measurement available (dyno): run the sweep in "Finding MBT on a
    dyno". The first of "torque stops rising" or "knock" decides the class.
  - No torque measurement (road only): you cannot find MBT. Treat high-load
    cells as knock-limited and stay at a known-safe value. Do not add advance
    "until it knocks".
  - Knock limit within about 2 deg of MBT: treat the cell as knock-limited
    [assumed]. Temperature and fuel changes move the knock limit by more than
    that (next section).
- Approach for MBT-limited cells: find MBT, set at MBT or 1 to 2 deg retarded.
  The loss is well under 1 % [src: mit-261-lec9].
- Approach for knock-limited cells: find the first reliable trace knock under
  the worst expected conditions (hot intake, hot coolant, lowest fuel quality
  the car will see), then retard by a margin. A common margin is 2 to 3 deg
  [assumed: no published standard found; size it to how much the conditions
  can vary, see the correction table].

## What moves spark demand and the knock limit

Two separate questions: does MBT move (burn speed), and does the knock limit
move (end-gas temperature and pressure). Corrections in a tune usually exist for
the knock limit.

Sizes in octane numbers (ON) are from a single-cylinder study with production
heads at borderline knock [src: sae-960497-russ-knock]. The same study gives
1 ON per 1 deg of spark advance [src: sae-960497-russ-knock], so the degree
column is a conversion by us, only valid as a first estimate near the knock limit.

| Change | MBT moves | Knock limit moves | Rough size at knock limit |
| --- | --- | --- | --- |
| Intake air temperature up | little | retard | 1 ON per 7 K, about 1.4 deg per 10 K [src: sae-960497-russ-knock] |
| Coolant temperature up | little | retard | 1 ON per 10 K, about 1 deg per 10 K, larger at low rpm [src: sae-960497-russ-knock] |
| Intake pressure up (boost) | less advance (denser, faster burn) [assumed] | retard | 3 to 4 ON per 10 kPa near atmospheric [src: sae-960497-russ-knock]; do not convert to degrees for boost, see the boost note below |
| Exhaust back pressure up | | retard | 1 ON per 30 kPa [src: sae-960497-russ-knock] |
| Compression ratio up 1 | less advance [assumed] | retard | 5 ON per CR [src: sae-960497-russ-knock] |
| Fuel octane up 1 ON | none | advance, only if knock-limited | about 1 deg [src: sae-960497-russ-knock, epa-mazda-skyactiv-2016] |
| Lambda away from about 0.95 | lean: more advance; rich: little change down to the fastest-burning mixture (about lambda 0.85 to 0.9), more advance when richer than that [assumed] | octane requirement peaks about 5 % rich of stoichiometric and falls about 2 ON per AFR unit either side [src: sae-960497-russ-knock] | |
| EGR or internal residual up | more advance (slower burn) [src: csu-egr-ng-2020] | usually advance (diluted end gas) [assumed] | laminar flame speed falls about 5-fold from 0 to 30 % EGR [src: csu-egr-ng-2020] |
| Faster-burn chamber, central plug, more tumble | less advance [src: mit-261-lec10] | allows more margin | |

Notes and traps:

- Flame speed depends on mixture strength, burned-gas fraction (residual plus
  EGR), temperature and pressure; burn rate also on chamber shape, plug position
  and turbulence [src: mit-261-lec10]. Cam overlap changes residual, so VVT
  changes need their own spark check ([naturally-aspirated.md](naturally-aspirated.md)).
- Lambda: on gasoline, 1 AFR unit is about 0.07 lambda. Near the peak (about
  lambda 0.95) richer and leaner both lower the octane requirement
  [src: sae-960497-russ-knock]. That slope was measured near the peak only;
  how much knock margin rich WOT mixtures (lambda 0.75 to 0.85) buy is engine
  and fuel specific [assumed]. Lean raises exhaust and component temperature
  in a boosted engine. Do not lean out to gain knock margin under
  boost [assumed]. WOT lambda targets are in [fuelling.md](fuelling.md).
- Intake temperature: practitioners differ widely. In one forum thread a tutor
  says there is no general rule: an engine that is not knock-limited may need
  no retard as intake temperature rises, or only a little above about
  60 deg C, so test it. Members report 1 deg per 10 deg C from 60 deg C, or
  1 to 2 deg above 50 deg C then 1 deg per 5 to 10 deg C
  [src: hpa-forum-iat-timing]. The published octane
  slope (about 1.4 deg per 10 K) is steeper; use it as the safer default for
  knock-limited cells and let MBT-limited cells have little or no trim.
- Intake temperature is not always monotonic in the lab: at fixed intake
  pressure, hotter intake let one fuel run more advance at 80 to 100 kPa
  [src: sandia-klca50-disi-2017]. Do not use this to justify advancing with
  heat in a tune; it is a fuel-chemistry effect at fixed pressure.
- Octane is not one number under boost. RON and MON blends extrapolate badly to
  boosted conditions, and boosted engines tend to negative K (around -0.5), which
  favours high-sensitivity fuels at the same RON [src: ornl-son-2023]. A pump
  "AKI" label does not tell you the boosted knock limit. See [fuels.md](fuels.md).
- Boost slope. Converting the octane slope gives 3 to 4 deg per 10 kPa, but
  the study does not state a boosted range (we assume it covered throttled to
  atmospheric intake), and the slope does not carry into boost [assumed]. At
  that rate a 100 kPa boost rise would need 30 to 40 deg of retard, while real
  boosted tables run much flatter (a blown engine at about 2 atm still ran
  28 deg [src: ebm-ignition-timing-2017]). Practitioner figures are smaller:
  - About 2 deg per 20 kPa (1 deg per 10 kPa), called "an assumed safe
    starting point"; the optimised table is often flatter than that
    [src: hpa-forum-high-boost-timing].
  - 1 deg per psi (about 1.5 deg per 10 kPa) as a rule of thumb, to be checked
    on a dyno [src: hpa-forum-boost-retard].
  - On one pump-fuel engine the measured MBT fell 2 deg per 20 kPa below
    atmospheric; the presenter expected about 3 deg per 20 kPa on boost and
    took 4 deg for the first untested boost row [src: hpa-turbo-ignition-webinar].
- Use about 1 to 2 deg per 10 kPa as the sanity range for the boost slope of
  a table, and for extrapolating one row into untested boost [assumed: from the
  practitioner figures above]. Measure the real slope on the engine.
  - Well under 1 on pump fuel: a question to ask; fine with knock data or a
    better fuel.
  - Well over 2: the engine is near its knock limit at that boost. Check fuel,
    charge temperature and whether more boost still pays (see diminishing
    returns in [forced-induction.md](forced-induction.md)).

## Sanity ranges for total advance

These are sanity ranges for review only. They are NOT targets. Never write a
value into a table because it is in this list. A value outside the range is a
question to ask, not an error to fix. All are deg BTDC. They are for four-stroke
piston engines. For two-strokes and rotaries see [engine-types.md](engine-types.md).

| Engine and condition | Range seen | Source and conditions |
| --- | --- | --- |
| Single-cylinder research engine, 1500 rpm, lambda 1, 70 kPa MAP | MBT 25 | [src: mit-261-lec10] |
| Textbook pressure-trace example | MBT 30 (over-advanced example 50, retarded 10) | [src: mit-261-lec9], speed and load not stated |
| Older distributor engine, carburettor, pump fuel | initial 10 to 15, plus centrifugal up to 20, plus vacuum up to 10 at part load | [src: ebm-ignition-timing-2017] |
| Blown (supercharged) race engine, "around 2 atmospheres" | gasoline 28, same engine on rich alcohol 32 | [src: ebm-ignition-timing-2017]; absolute or gauge, fuel grade and rpm not stated |
| Production NA 4-valve DI, 13:1 CR, Atkinson, cooled EGR (Toyota 2.5 A25A), certification fuel, full load | about 0 to 10 below 2500 rpm, about 10 to 15 from 3000 rpm up | [src: epa-camry-a25a-2019], read from a contour map |
| Same engine, light and mid load | about 20 to 30 | [src: epa-camry-a25a-2019] |
| Production turbo DI 4-valve (Honda 1.5 L15B7, about 18 bar BMEP), certification fuel, full load | about 0 to 5 at 1500 to 3000 rpm, about 5 to 10 at 4000 to 5000 rpm | [src: epa-civic-l15b7-2018], read from a contour map |
| Same engine, light load | about 25 to 35 | [src: epa-civic-l15b7-2018] |
| Modern 4-valve NA, about 10 to 11.5:1 CR, pump fuel, WOT mid to high rpm | about 25 to 35 | [assumed: no public map found; high-CR engines sit far lower, see above; confirm against the OEM table] |
| Light-load cruise, older or low-CR engines | up to about 40 to 45; vintage wedge-chamber V8 46 to 48 | [assumed]; V8 figure [src: hrp-recurving-ignition], see [engine-types.md](engine-types.md) |
| Idle | about 5 to 20; often used for idle speed control | [assumed], see [driveability.md](driveability.md) |

- Both production maps were taken on Tier 2 certification fuel, which is
  93 AKI [src: epa-mazda-skyactiv-2016], better than the 87 AKI both engines
  are rated for [src: epa-civic-l15b7-2018, epa-camry-a25a-2019]. Even so they
  are knock-limited at full load and run within a few degrees of TDC at low
  rpm. A low value there is not by itself an error.
- Higher knock resistance (E85, methanol, race fuel) moves the knock limit, not
  MBT. On a cell that was MBT-limited on gasoline, E85 needs the same or
  slightly less advance [src: hpa-flex-ignition]. A very rich alcohol mixture
  can want a little more; one example is +4 deg on the same blown engine
  [src: ebm-ignition-timing-2017]. Large gains appear only in cells that were
  knock-limited.
- Large bores burn longer and are more knock-prone; hemispherical and open
  chambers with side plugs need more advance than compact central-plug
  chambers [assumed: confirm from the engine's OEM or builder data].
- Flag any boosted table whose high-boost cells carry as much advance as the
  NA cells at the same rpm.

## Finding MBT on a dyno

Steady-state (held rpm and load) is better than sweeps for this. Sweep data is
noisy and heat soak changes the knock limit during the run.

1. Precondition: fuelling at the target lambda, stable coolant, oil and intake
   temperatures, knock monitoring working (sensor plus audio), plugs checked.
   Protections from [limits.md](limits.md) active.
2. Start from a known-safe value, below the expected MBT.
3. Hold the cell. Record torque after it settles.
4. Advance by 2 deg away from the knock limit, 1 deg near it or under boost
   [assumed]. Record torque, knock, EGT, lambda.
5. Stop at the first of: any knock indication; torque gain smaller than the
   run-to-run repeatability; torque falls; EGT or other limit.
6. Take MBT as the start of the flat top, not the middle. Back off 1 to 2 deg in
   MBT-limited cells; apply the knock margin in knock-limited cells.
7. Repeat across rpm at each load row. Check that the result is smooth
   (next section), then confirm with a sweep.
8. Hot re-check: repeat the worst knock-limited cells with hot intake and coolant
   at the top of their expected range.

Without a dyno, acceleration time or logged vehicle acceleration can show a
coarse trend only. Do not tune knock-limited cells by road feel.

## Building a conservative spark table

- Start from the best known-safe base: the OEM table for that engine, a
  published base map for the same engine and fuel, or a similar engine's table
  retarded by a margin. Record where it came from.
- Shape rules [assumed: general practice; confirm per engine]:
  - Advance falls as load rises at every rpm. A cell that gains advance with
    more load is a review flag.
  - Advance rises with rpm, steeply at low rpm and flattening at high rpm.
    Around peak torque the knock limit often makes a dip.
  - No step of more than about 3 to 4 deg between neighbouring cells in the
    high-load area. ECUs interpolate, and a step becomes a hidden bump.
  - Cells you have not tested get the value of the safer tested neighbour, not
    an extrapolation that adds advance.
  - Boosted rows above the highest tested pressure: retard at least at the
    measured slope; if not measured, about 1.5 to 2 deg per 10 kPa (the upper
    half of the practitioner range in the boost note above) [assumed], plus
    extra retard in rows above the planned maximum boost
    ([forced-induction.md](forced-induction.md)).
- Corrections that must exist for a knock-limited engine: intake temperature,
  coolant temperature. Optional: per-cylinder trims (hottest cylinders,
  often the ones furthest from coolant flow or with lean fuelling), gear or
  vehicle speed, fuel blend (flex fuel), octane switch.
- Knock control is a safety net, not a tuning tool. A good base table runs with
  close to zero knock retard in normal use [assumed].

## Knock detection

What knock is: end-gas auto-ignition ahead of the flame. Local pressure can
reach 100 to 150 bar and local temperature above 2800 K in heavy knock; the
pressure waves ring the chamber's acoustic modes [src: mit-261-lec10].

### Frequency estimate from bore

Draper's equation: f = alpha × c / (pi × B), where B is bore, c the speed of
sound in the hot gas, and alpha a mode constant [src: sandia-hcci-noise-2014].

| Mode | alpha | Ratio to first mode |
| --- | --- | --- |
| (1,0) first circumferential | 1.841 | 1.00 |
| (2,0) second circumferential | 3.054 | 1.66 |
| (0,1) first radial | 3.832 | 2.08 |
| (3,0) | 4.201 | 2.28 |
| (1,1) | 5.332 | 2.90 |

Alpha values from [src: sandia-hcci-noise-2014]; ratios are our arithmetic.

- Practitioner shortcut for the first mode: f (kHz) = 1800 / (3.14 × bore in mm)
  [src: hpa-forum-knock-083]. Example: 86 mm bore gives about 6.7 kHz. This
  is Draper's (1,0) mode with a gas sound speed near 980 m/s (our arithmetic).
  The helper script's knock calculation uses the same equation.
- The first mode carries most of the energy and sat at about 3 to 6 kHz in a
  102 mm bore research engine, moving with gas temperature and bore
  [src: sandia-hcci-noise-2014]. Late (retarded) combustion has cooler gas, so
  the frequency falls [src: sandia-hcci-noise-2014].
- "Second order = 2 × first" is wrong as physics. The next modes are about
  1.66 × and 2.08 × the first. Many factory sensors and ECUs use a higher mode
  because it stands out better from mechanical noise [assumed].
- Confirm on the engine: record a mild, deliberate knock event at low load and
  rpm under supervision (or use a known-knocking log), FFT the sensor signal and
  compare with a clean run. Test several frequencies around the estimate and pick
  the clearest [src: hpa-forum-knock-083].

### Sensor, noise and window

- Sensor: a typical piezo knock sensor covers about 3 to 25 kHz, 26 mV/g at
  5 kHz; mount flush on a clean machined face at the rated torque (20 Nm for
  that part), and route the cable so it does not vibrate [src: bosch-ks4p].
  Wrong torque, washers or paint change the sensitivity [assumed].
- Placement: on the block or head close to the chambers, usually one sensor per
  two to four cylinders, between cylinders [assumed: use OEM bosses where they
  exist]. A mode is seen best in line with its pressure pattern
  [src: sandia-hcci-noise-2014], so cylinders differ in sensitivity: use
  per-cylinder thresholds when the ECU allows it.
- Background noise rises with rpm: valve closing, piston slap, timing drive,
  DI injectors and high-pressure pumps, loose ancillaries [assumed]. Signal to
  noise therefore falls with rpm; above roughly 6000 to 7000 rpm a block sensor
  may not see knock reliably [assumed: confirm with the noise trace of that
  engine]. Set thresholds per rpm from a clean (known knock-free) log.
- Window: knock happens after TDC, during the main burn. A lab knock metric used
  0 to 80 deg ATDC and 5 to 28 kHz [src: sandia-klca50-disi-2017]. The ECU
  window should start near TDC and cover the main burn, and should avoid valve
  closing and injector events of that or other cylinders [assumed].
- What not to conclude: zero knock counts mean nothing if the threshold or
  window has not been checked against real knock. Audio (det cans) and plug
  inspection are independent checks; see [log-analysis.md](log-analysis.md).

## Knock response and recovery

- Principle: retard fast, recover slowly, per cylinder [assumed: standard
  practice; no public standard found].
- Typical sizes seen in aftermarket systems: 1 to 3 deg per knock event,
  a maximum of 6 to 10 deg total, recovery about 0.25 to 1 deg per second or per
  a set number of knock-free cycles [assumed: check the ECU skill for real
  defaults and units].
- Recovery that is too fast makes the engine cycle in and out of knock.
  Recovery that is too slow costs power long after the cause has gone.
- If the retard sits at its maximum, spark alone is not enough. The next step
  is a power reduction: lower boost target, enrich, then cut (see
  [limits.md](limits.md)) [assumed].
- Large retard under boost raises exhaust temperature (see Excess retard, EGT
  and stability). Retard is not a fix for sustained knock under high boost;
  boost reduction is.
- Learned or adaptive knock tables: what they store and when they reset is ECU
  specific. Check in the ECU skill. Read them in a tune review: big learned
  retard in some cells shows where the base table is wrong.

## Pre-ignition, LSPI and runaway

- Knock: the charge auto-ignites after the spark, in the end gas. It responds
  to spark retard.
- Pre-ignition: the charge ignites before the spark, from a hot surface or
  particle [src: mit-261-lec10]. Sources: overheated plug electrodes (heat
  range too hot), glowing deposits, hot exhaust valve edges [src: ronn-lspi-review-2023].
  Each pre-ignited cycle heats the hot spot more and can run away into
  continuous pre-ignition [src: ronn-lspi-review-2023].
- LSPI (low-speed pre-ignition) in boosted, mostly DI engines: concentrated
  around 15 to 24 bar BMEP and 1500 to 2000 rpm [src: ronn-lspi-review-2023];
  sporadic, about one event per tens of thousands of cycles [src: mit-261-lec10].
  Main suspects are oil-fuel droplets and detached deposits; calcium-based oil
  detergents raise the rate [src: ronn-lspi-review-2023].
- Super-knock after LSPI can produce pressure waves beyond 160 bar, and a
  single super-knock cycle can cause abrupt engine failure
  [src: ronn-lspi-review-2023].
- Why retarding does not fix it: ignition starts before the spark, so spark
  timing does not control it. Super-knock is not a sign of over-advance; normal
  knock is what the ECU removes with retard [src: ronn-lspi-review-2023].
  Retard also raises exhaust and component temperature, which can feed hot-spot
  pre-ignition [assumed].
- Mitigation belongs to load, fuel, oil and hardware: limit boost or torque at
  low rpm (move the load up the rpm range), richer mixture in the LSPI region,
  oil with an LSPI-tested specification, colder plug for surface ignition,
  deposit control [src: ronn-lspi-review-2023]; the specific limits are [assumed].
  DI injection strategy: [direct-injection.md](direct-injection.md).
- Telling them apart in logs:

| Sign | Knock | Pre-ignition |
| --- | --- | --- |
| Response to spark retard | Falls | None, or worse |
| Pattern | Repeats in the same cells, grows with load and heat | Single violent events (LSPI) or a rising runaway at high load |
| Where | Peak torque, high IAT, low octane | Low rpm, high boost (LSPI); sustained high rpm, high load (hot plug) |
| Sensor frequency | Near the calculated modes | Knock after pre-ignition can exceed 20 kHz, near or past the top of a block sensor's range [src: ronn-lspi-review-2023, bosch-ks4p] |

## Excess retard, EGT and stability

- Retarded spark moves heat release later. More energy leaves as exhaust heat
  [src: mit-hallgren-retard-2005].
- Combustion stability falls as CA50 moves later in expansion
  [src: mit-hallgren-retard-2005]. Heavy retard brings misfire and partial burns.
- Turbocharged: extra exhaust energy raises turbine inlet temperature and can
  raise boost on a wastegate system that is close to its limit [assumed]. A
  table that "fixes" knock with very late timing while keeping boost moves the
  damage to the turbine, exhaust valves and manifold. Turbine temperature
  limits are in [limits.md](limits.md).
- Torque loss is small near MBT (1 % at 5 to 7 deg) [src: mit-261-lec9] but
  grows quickly further out [assumed]. Very retarded high-load cells are a review
  flag even when there is no knock.

## Dwell, coils, plugs and gap

- Dwell (coil charge time) depends on the coil and mostly on supply voltage;
  current rises then plateaus at saturation, and dwell past that only heats
  the coil [src: hpa-webinar-208-dwell]. Low voltage, as in cranking, needs
  longer dwell [src: hpa-webinar-208-dwell].
- Example data for one motorsport coil: about 0.9 to 1.8 ms at 14 V and 1.35 to
  3.05 ms at 10 V, depending on the chosen primary current; the maker says to
  verify dwell by measuring current and that loom resistance must stay below the
  coil's primary resistance [src: bosch-c90i-wg]. Use the coil's own data sheet.
- Time budget at high rpm (our arithmetic): one coil per cylinder on a
  four-stroke fires every 720 deg, 15 ms at 8000 rpm. One coil for a V8
  (distributor) fires every 90 deg, 2.5 ms at 6000 rpm, which must hold dwell
  plus spark duration. Check that the dwell table can still fit at redline.
- Misfire under boost: denser charge needs more voltage to jump the gap. Check
  in this order: coil supply voltage under load, dwell, plug gap, plug
  condition and boots, coil capability [assumed]. A misfire that follows boost
  and not rpm is ignition, not fuelling. Retard does not cure it.
- Heat range numbers run in opposite directions by maker. For NGK a higher
  number is colder, and one step changes tip temperature by about 70 to
  100 deg C [src: ngk-us-plug-basics]. Some other makers number the other way
  (higher is hotter) [assumed: read that maker's chart]. Always say "colder" or
  "hotter", never "higher" or "lower".
- Heat range: plugs work at about 450 to 870 deg C; below that they foul, above it
  the insulator blisters and the electrode can melt [src: ngk-au-modified-engines].
  For modified engines start colder and test; the maker's rule of thumb is one
  heat range colder per 75 to 100 hp added, or after a significant compression
  increase [src: ngk-au-modified-engines]. Too cold gives idle misfire and
  fouling [src: pri-plugs-boost-2023, ngk-au-modified-engines].
- Gap under boost: reduce it. One supercharger maker suggests about 0.7 to
  0.8 mm (0.028 to 0.032 in) for street cars at 600 to 800 hp, and 0.45 to
  0.55 mm (0.018 to 0.022 in) for higher outputs [src: pri-plugs-boost-2023].
  Gap stated by the coil or ECU maker overrides this.
- Plug reading for knock and heat: [log-analysis.md](log-analysis.md).

## What to check in a tune

| What you see | Why it is a problem | What to do |
| --- | --- | --- |
| Spark rises with load in high-load cells | Opposite of physics; usually a copy error | Find the source; set to the safer neighbour |
| Boosted cells carry the same advance as atmospheric cells | Knock limit falls strongly with pressure [src: sae-960497-russ-knock] | Retard; verify with knock data |
| Cells above the tested boost or rpm extrapolate more advance | Untested and unsafe | Copy safer tested values |
| No intake or coolant temperature spark correction on a knock-limited engine | Hot conditions move the knock limit by several deg [src: sae-960497-russ-knock] | Add a correction sized from the table above |
| Steps over about 3 to 4 deg between neighbours in high load | Interpolation bumps; usually a hand-edit error [assumed] | Smooth after checking which value is real |
| Advance well above the sanity range for its class | Possible knock or wrong reference (crank vs cam deg, offset) | Ask for evidence: dyno data, knock logs, trigger offset check |
| Knock control disabled, or thresholds never validated | No safety net | Validate frequency, window and threshold before load |
| Knock retard regularly at maximum in a log | Base table too advanced or fuel worse than assumed | Retard base table, reduce boost; check fuel |
| Very late timing at high load and boost | EGT, turbine and valve damage [src: mit-hallgren-retard-2005] | Lower boost instead of more retard |
| Same timing for E85 and gasoline on a flex tune | Either gasoline knocks or E85 is left behind | Blend tables or corrections; see [fuels.md](fuels.md) |
| Dwell flat across battery voltage, or above the coil's rating | Weak cranking spark or coil overheating [src: hpa-webinar-208-dwell] | Use the coil data sheet table |
| Spark timing at the crank never verified with a timing light | Every number is offset | Verify trigger offset first (ECU skill) |
