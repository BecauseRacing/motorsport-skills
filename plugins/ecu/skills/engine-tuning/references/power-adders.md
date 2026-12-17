# Engine tuning: power adders

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Nitrous oxide: what it does
- Nitrous fuel needs
- Nitrous system types
- Jetting and pressures
- Bottle pressure and temperature
- Nitrous spark and lambda
- Nitrous rpm window and interlocks
- Nitrous on boosted engines
- Water/methanol: what it does
- Water/methanol mix and sizing
- Water/methanol tuning
- Water/methanol failure handling
- Lambda readings with power adders
- What to check in a tune

Nitrous oxide (wet, dry, direct port) and water/methanol injection. Boost itself is in
[forced-induction.md](forced-induction.md), knock and MBT in [ignition.md](ignition.md), fuel properties in
[fuels.md](fuels.md), protection thresholds in [limits.md](limits.md). Both adders may be illegal on public
roads; say so when the car is road-registered.

## Nitrous oxide: what it does

- When N2O decomposes it gives nitrogen and oxygen. It is 36.4 % oxygen by mass [src: wiki-nitrous-engine]
  against about 23 % for air (calculated from molar masses). 1 kg of N2O carries the oxygen of about
  1.57 kg of air (calculated).
- The decomposition releases heat [src: wiki-nitrous-engine]. Nitrous raises cylinder pressure, temperature
  and burn rate, so the engine becomes more knock-sensitive [src: edelbrock-victor-jr].
- It adds no parasitic load, unlike a supercharger or turbo [src: edelbrock-victor-jr], but the extra
  exhaust flow must still leave the engine (see boosted engines below).
- Nitrous flow is roughly constant once the solenoid opens; it is set by jets and bottle pressure, not by
  engine speed [src: hpa-nitrous-webinar]. That fixes the rpm window rules below.

## Nitrous fuel needs

Stoichiometric N2O-to-fuel mass ratio = stoichiometric AFR x 0.2315 / 0.3635 (calculated from the oxygen
fractions above):

| Fuel (stoich AFR, check in [fuels.md](fuels.md)) | N2O:fuel at lambda 1 |
| --- | --- |
| Gasoline, 14.7 | about 9.4 |
| E85, 9.8 (from fuels.md) | about 6.2 |
| Methanol, 6.45 (from fuels.md) | about 4.1 |

- Real systems run richer than these ratios; the kit's jet table already includes that margin. Treat the
  table only as a sanity check on a proposed dry-shot fuel addition.
- A "rich" nitrous condition (too much nitrous for the fuel) is the dangerous one [src: edelbrock-victor-jr].
- Fuel supply must carry engine plus nitrous fuel at full flow. Edelbrock requires a separate pump and
  regulator and at least -6 feed line for its larger plate kit [src: edelbrock-victor-jr]. NX allows the
  stock pump up to its 100 hp setting on one EFI plate kit and asks for a 250 L/h pump above that
  [src: nx-ls-plate].
- First dry-shot estimate used by one practitioner: shot power as a share of engine power, plus 10 %. A
  50 hp shot on a 200 hp engine is 25 %, so start with 35 % more fuel in the nitrous cells
  [src: hpa-nitrous-webinar]. Use the power the engine makes at that rpm, not its peak power: the
  shot is nearly constant, so its share is larger at low rpm [assumed]. Then correct from the wideband.

## Nitrous system types

| Type | Fuel added by | Tuning consequence |
| --- | --- | --- |
| Dry, single nozzle | ECU, through the injectors [src: hpa-nitrous-webinar] | The ECU must add fuel exactly when nitrous flows; injector and pump headroom decide the shot |
| Wet, single nozzle or plate | Nozzle or plate, outside ECU control [src: hpa-nitrous-webinar] | ECU mainly changes spark; fuel-jet and fuel pressure set the mixture |
| Direct port (wet or dry) | One nozzle per runner [src: wiki-nitrous-engine] | Even distribution for big shots; each cylinder can be jetted |

- Single nozzles suit small shots; direct port suits large ones [src: hpa-nitrous-webinar].
- Wet systems on engines whose intakes were built for air only can pool fuel and distribute it unevenly:
  lean cylinders, detonation, intake backfire [src: wiki-nitrous-engine].
- Dry systems: extend the fuel change into the cells just before activation, so interpolation never leaves
  a nitrous cell short of fuel [src: hpa-nitrous-webinar]. Check in the ECU skill how the nitrous fuel
  and spark tables are switched.
- Uneven airflow between cylinders also means uneven nitrous; as specific power rises, one lean cylinder is
  enough to fail [src: hpa-nitrous-webinar]. Per-cylinder EGT or plug reading helps.

How each type fails (all lean-on-fuel failures are the dangerous direction [src: edelbrock-victor-jr]):

| Failure | Dry | Wet |
| --- | --- | --- |
| Fuel short | ECU does not switch to the nitrous fuel table, injector duty or pump at its limit: lean in every cylinder [src: hpa-nitrous-webinar] [assumed for duty and pump] | Fuel pressure low at the fuel solenoid, blocked fuel jet or filter: nitrous-rich [src: edelbrock-victor-jr] |
| Too much fuel | Nitrous solenoid fails to open while the ECU adds fuel: rich bog [assumed] | Fuel pooling in the intake: uneven cylinders, intake backfire [src: wiki-nitrous-engine] |
| Bottle off its pressure | High pressure: nitrous-rich; low: nitrous-lean [src: edelbrock-victor-jr] | Same |
| Solenoid stuck or leaking with the engine stopped | Nitrous in the manifold: clear it before starting [src: nos-07164, nx-ls-plate] | Same, plus fuel |

A fuel pressure switch on the nitrous relay [src: nx-ls-plate] and a lean-lambda cut [assumed] catch most
fuel-short cases; nothing in the ECU catches a lean cylinder on a single-sensor engine.

## Jetting and pressures

- Start with the smallest jet pair in the kit, tune, then step up [src: hpa-nitrous-webinar].
- A jet table is valid only at the pressures it was developed at. Examples:

| Maker and kit | Nitrous bottle pressure | Fuel pressure at the solenoid |
| --- | --- | --- |
| Edelbrock plate kits | 900 to 950 psi [src: edelbrock-victor-jr] | 6 to 6.5 psi, flowing [src: edelbrock-victor-jr] |
| NOS LS1 kit | 900 to 950 psi in the accessories note, 900 to 1000 psi in the use notes [src: nos-07164] | Per kit |
| NX plate kits (one manual) | 1050 psi [src: nx-ls-plate] | Per kit |

- Above the stated bottle pressure the engine runs nitrous-rich (lean on fuel); below it, nitrous-lean
  [src: edelbrock-victor-jr]. NX states it the other way for its 1050 psi calibration: below 1050 psi the
  system runs rich, above it lean [src: nx-ls-plate]. Same physics.
- Low fuel pressure at the fuel solenoid on a wet kit makes the mixture nitrous-rich [src: edelbrock-victor-jr].
  Log fuel pressure during every nitrous pass; a fuel pressure safety switch can cut the nitrous relay
  [src: nx-ls-plate].
- Purge: jets are sized for liquid nitrous, so gas in the line delivers less nitrous than planned until
  liquid arrives; purge valves clear the line before a run [src: wiki-nitrous-engine]. On a wet kit that
  first moment is fuel-rich [assumed]; without a purge the first hit may be soft [src: hpa-forum-nitrous-afr].
- Lambda can read erratic for a moment as nitrous comes in; judge the mixture once it is stable
  [src: hpa-nitrous-webinar].

## Bottle pressure and temperature

Bottle pressure is the vapour pressure of N2O, so it follows bottle temperature. NIST saturation data
[src: nist-n2o-saturation], converted to gauge:

| Bottle temperature | Pressure (bar abs) | Approx. gauge psi (calculated) |
| --- | --- | --- |
| 0 deg C | 31.2 | 438 |
| 10 deg C | 40.0 (interpolated) | 566 |
| 20 deg C | 50.5 | 718 |
| 30 deg C | 63.1 | 900 |
| 33 deg C | 67.3 | 962 |
| 36.4 deg C (critical point) | 72.4 [src: nist-n2o-critical] | 1035 |

- 900 to 950 psi gauge means a bottle near 30 to 32 deg C. NOS heaters hold about 85 deg F (29 deg C)
  [src: nos-07164].
- A 1050 psi calibration sits above the critical pressure, so the bottle holds no separate liquid there
  (calculated from NIST data). Follow that maker's procedure exactly.
- Liquid density falls from 785 to 688 kg/m3 between 20 and 30 deg C [src: nist-n2o-saturation]. Jet flow
  depends on both pressure and density, so a hot or cold bottle changes the mixture. Do not tune with the
  bottle far from its calibration pressure.
- During a pass liquid boils off and cools the bottle, so pressure falls along the pass and from pass to
  pass as the bottle empties [assumed]. Log it rather than trust the start value.
- Insulating the bottle steadies pressure [src: nos-07164]. Never raise the bottle's relief valve setting
  [src: nos-07164]. Log bottle pressure where possible; it is the one input that changes every pass.

## Nitrous spark and lambda

**Spark retard rules of thumb** (applied to a tune that is already correct without nitrous):

| Source | Rule | Conditions |
| --- | --- | --- |
| HP Academy webinar | 2 deg per 50 hp, plus 2 deg extra for the first run [src: hpa-nitrous-webinar] | General practitioner rule |
| Edelbrock Victor Jr | 7 to 9 deg at 200 hp, 11 to 13 deg at 300 hp, 15 to 17 deg at 400 hp [src: edelbrock-victor-jr] | Big-block V8, 110 octane race fuel, 950 psi, 6.5 psi fuel |
| Nitrous Express | 1 deg per 50 hp as a starting point; no retard needed up to 100 hp on one LS plate kit [src: nx-ls-plate] | Depends on compression and fuel; more if the base tune is already aggressive |

- The rules disagree by a factor of about two. The larger retard is safer; start there and add spark back
  only with dyno power and knock data. Edelbrock also starts at least 2 to 4 deg more retarded than the
  expected best setting [src: edelbrock-victor-jr]. Retard is counted from the engine's best timing
  without nitrous, and grows with shot size.
- More compression needs more retard and better fuel [assumed]. Use the same fuel grade every pass, because
  octane and consistency change the burn rate on nitrous [src: edelbrock-victor-jr].
- Plugs: Edelbrock suggests one to two heat ranges colder per 100 hp, and its jet maps use plugs two
  ranges colder than NA; no precious-metal tips [src: edelbrock-victor-jr]. NOS lists colder non-platinum plugs gapped at 0.035 in for its LS1 kit
  [src: nos-07164]. A closer gap than NA is normal [assumed]; see [ignition.md](ignition.md).

**Lambda.** Use targets like a boosted engine, richer for larger shots [src: hpa-nitrous-webinar, hpa-forum-nitrous-afr]. One practitioner starts around 0.80 at full load [src: hpa-forum-nitrous-afr] and
does not go much richer than about 0.75 on a reasonable shot [src: hpa-nitrous-webinar].

## Nitrous rpm window and interlocks

- Low rpm gives a larger relative oxygen increase because the intake stroke takes longer while nitrous flow
  is constant. Large shots at low rpm can break rods and pistons [src: hpa-nitrous-webinar].

| Rule | Source |
| --- | --- |
| Wide open throttle only, above 3000 rpm; never in neutral or park | [src: nos-07164] |
| Bring nitrous in near 3500 to 4000 rpm on big shots or weak engines | [src: hpa-nitrous-webinar] |
| Do not lug the engine into nitrous; not below 3000 rpm (backfire risk) | [src: nx-ls-plate] |
| Cut nitrous 200 rpm before the rev limiter | [src: nx-ls-plate] |
| Coolant at operating temperature (160 to 200 deg F, 71 to 93 deg C) before use | [src: nx-ls-plate] |
| Traction control off; severe damage if nitrous runs with it active | [src: nos-07164] |
| Edelbrock larger plate kits require forged pistons; cast pistons are not suited above 125 hp | [src: edelbrock-victor-jr] |

Interlock list for an ECU-controlled system (all must be true): arming switch, throttle above about 90 %
[src: hpa-nitrous-webinar], rpm inside the window, coolant warm, fuel pressure good, lambda not lean, and
optionally gear, bottle pressure, MAP or speed [src: hpa-nitrous-webinar] [assumed for the lambda and
fuel pressure items]. Any failure cuts the nitrous and fuel solenoids at once and restores the
non-nitrous spark and fuel only after the nitrous in the line and manifold has cleared, a short delay
[assumed]. NX warns that the rev limiter engaging with nitrous on can cause serious engine damage, and
warns of backfire when nitrous is used below 3000 rpm [src: nx-ls-plate].

Progressive control (solenoid pulse width or a ramp over time) eases driveline shock [src: wiki-nitrous-engine];
check in the ECU skill how its nitrous fuel and spark track the delivered percentage.

If nitrous was released with the engine stopped, crank with the ignition disabled and throttle open before
starting, or the engine can be destroyed [src: nos-07164, nx-ls-plate].

## Nitrous on boosted engines

- Nitrous adds exhaust flow. A small turbine housing can choke the engine at high rpm; plan a larger turbine
  for engines that use nitrous all the time [src: hpa-nitrous-webinar].
- Nitrous to spool a large turbo on a small engine can drive the compressor into surge
  [src: hpa-nitrous-webinar]. Log boost and turbo speed when nitrous is used for spool.
- Spark retard and lambda for boost and nitrous stack. Tune boost alone first, then add the smallest shot.

## Water/methanol: what it does

- Water's latent heat cools the charge and end gas, delaying knock. In a PFI twin-cylinder turbo engine at
  about 15.5 bar IMEP, 3500 to 4500 rpm, water injection allowed much more spark advance without knock and
  lowered turbine inlet temperature [src: sae-2017-01-0660].
- In a similar engine, water at 20 % of gasoline mass allowed the fuel enrichment to be removed (back to
  lambda 1) and spark advanced to the new knock limit [src: sae-2017-24-0062].
- Methanol in the mix is also a fuel and has high knock resistance; see [fuels.md](fuels.md).
- What it lets you change: more spark, more boost, or less enrichment; one at a time and proven by data.
  AEM's procedure raises boost and spark only after the injection flow is set [src: aem-30-3350].
- AEM claims a 50/50 mix can give an effective octane over 110 on a 91 to 93 octane (US pump) base fuel
  [src: aem-30-3350]. This is a maker's claim, not a test you can rely on for your engine.

## Water/methanol mix and sizing

- AEM recommends 50/50 water/methanol and never more than 50 % methanol, for fire and toxicity reasons
  [src: aem-30-3350]. Methanol also lowers the freezing point (AEM lists 24 % methanol by volume for
  0 deg F, 46 % for -40 deg F) [src: aem-30-3350].
- Research optimum: 20 % water to gasoline by mass gave the best IMEP of 10 to 30 % tested
  [src: sae-2017-01-0660]. That is pure water in a research engine.
- AEM's nozzle chart, for scale [src: aem-30-3350]:

| Power | Fuel flow (cc/min, BSFC 0.5 to 0.7) | W/M flow at 5 to 10 psi boost | 10 to 25 psi | 25+ psi |
| --- | --- | --- | --- | --- |
| 200 hp | 1050 to 1469 | 294 | 367 | 441 |
| 400 hp | 2100 to 2937 | 587 | 734 | 881 |
| 600 hp | 3150 to 4406 | 881 | 1101 | 1322 |

  The flow is 20, 25 and 30 % of the fuel VOLUME at the BSFC 0.7 figure (28 to 42 % of the BSFC 0.5
  figure), rising with boost (calculated from the chart). It is fluid volume, not mass, and the fluid is
  half methanol. A 50/50 mix is denser than gasoline, so 20 % by volume is roughly 25 % by mass [assumed
  densities about 0.92 and 0.74 kg/L]. The research 20 % above is pure water by mass of gasoline; the two
  figures are not the same quantity.
- Nozzle after any intercooler and after the MAF, before the throttle; AEM suggests 6 to 8 in (15 to
  20 cm) ahead of the throttle body [src: aem-30-3313]. Mount the tank below the nozzle so fluid cannot
  siphon into the intake [src: aem-30-3350].
- Start injecting at about a quarter of the maximum load signal on AEM's controller [src: aem-30-3350].
  Injection at low airflow can puddle and misfire [assumed].
- Filter the fluid. Flow loss from contamination, a clogged nozzle or a leak is a more common failure than
  an empty tank [src: motoiq-aem-failsafe].

## Water/methanol tuning

AEM's order [src: aem-30-3350]:

1. With conservative boost and spark, set the base fuel slightly leaner than the final target (their
   example: base 12.0:1 gasoline AFR, final 11.0:1, about lambda 0.82 to 0.75).
2. Turn injection on and adjust injection flow, not the base fuel table, until the target is reached.
3. Only then raise boost and spark.

- Because methanol is fuel, the base map is leaner than safe without injection. That is the main risk:
  see failure handling.
- An alternative that keeps the engine safe if injection stops: keep a full, safe fuel and spark map for
  no injection, and switch to an injection map (more spark, less fuel, more boost) only while flow is
  confirmed [assumed]. Check in the ECU skill whether it has a second table set or a flow input.
- Gain spark first, then boost, in normal step sizes from [method.md](method.md). Log knock with and
  without injection at the same cell to measure the real margin.

## Water/methanol failure handling

If flow stops mid-pull, the cooling, the knock margin and the methanol fuel share all disappear in the
same instant, while boost and spark remain at the injection values [assumed]. The engine goes lean and
over-advanced together. This is why water/methanol must not be treated as optional once the tune relies
on it.

- AEM's controller has an output that triggers when the armed system runs out of fluid or shows an error;
  AEM suggests using it to vent wastegate pressure (drop to spring boost) or to trigger spark retard in the
  ECU, and strongly recommends using it [src: aem-30-3350].
- A level switch alone does not see a blocked nozzle or a failed pump; a flow sensor does [assumed]. AEM
  sells a failsafe that monitors the whole flow curve, aimed at empty tanks, pump failure, contamination,
  clogged nozzles and leaks [src: motoiq-aem-failsafe].
- Reaction should be immediate (well under a second), drop boost to spring pressure, restore no-injection
  spark and fuel, and latch until the driver lifts [assumed]. Delay and latching rules:
  [limits.md](limits.md); it has no water/methanol threshold.
- Test the failsafe on the dyno by disabling the pump during a controlled run at moderate load, not at
  peak power [assumed].
- A damaged nozzle check valve or a siphon from a tank mounted above the nozzle can leak fluid into the
  intake and damage the engine [src: aem-30-3350]; hydrolock is the worst case [assumed]. AEM offers a
  solenoid that stops flow when the system is not engaged [src: aem-30-3350].

## Lambda readings with power adders

- A wideband reports lambda, the oxygen balance of the burnt mixture. A gasoline-scaled AFR readout
  (lambda x 14.7) then has no meaning as air-to-fuel once N2O or methanol is present; work in lambda
  [assumed].
- Methanol injection moves the reading rich because it is fuel; this is how AEM's procedure uses it
  [src: aem-30-3350]. A sudden lean shift during a pull while injection is commanded is the signature of
  lost flow [assumed].
- Water adds vapour and lowers exhaust temperature; check with the wideband maker whether high water
  content affects accuracy [assumed].
- Nitrous: a fixed nitrous flow over a rising engine airflow makes the mixture leaner or richer across the
  rpm range depending on the fuel delivery method [assumed]. Dry systems with ECU fuel can follow it; wet
  jets cannot. Look at lambda against rpm, not one average.
- Transport delay and sensor position: see [log-analysis.md](log-analysis.md).

## What to check in a tune

| What you see | Why it is wrong | What to do |
| --- | --- | --- |
| Nitrous enabled with no rpm floor or a floor below 3000 rpm | Very high cylinder load at low rpm | Raise the floor; 3500 to 4000 rpm for big shots [src: nos-07164, hpa-nitrous-webinar] |
| Nitrous active up to the rev limit | Limiter cut with nitrous flowing can backfire | End the window about 200 rpm below the limit [src: nx-ls-plate] |
| No throttle condition on nitrous activation | Nitrous at part throttle | Require about 90 % throttle [src: hpa-nitrous-webinar] |
| Nitrous spark table equal to the base table | No retard for the shot | Start with 2 deg per 50 hp plus 2 deg [src: hpa-nitrous-webinar] |
| Dry kit with nitrous fuel added only inside the nitrous cells | Interpolation can starve fuel | Extend the fuel change into neighbouring cells [src: hpa-nitrous-webinar] |
| Nitrous with no fuel pressure or bottle pressure log | Mixture can change pass to pass | Add logging or a fuel pressure switch [src: nx-ls-plate] |
| Water/methanol tune with leaned base map and no failsafe | Loss of flow leaves the engine lean and over-advanced | Wire the failsafe to boost and spark [src: aem-30-3350] |
| Methanol above 50 % in the tank | Fire and toxicity risk | Use 50/50 or less [src: aem-30-3350] |
| Boost or spark raised before injection flow was set | Wrong order | Set flow to target lambda first [src: aem-30-3350] |
| Gasoline AFR targets used with nitrous or methanol | Unclear meaning | Convert to lambda |
