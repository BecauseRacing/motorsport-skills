# Engine tuning: naturally aspirated engines

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Where the power is
- 2. When an NA engine is knock-limited
- 3. Wide-open-throttle lambda
- 4. Wide-open-throttle spark sweep
- 5. Cams, overlap and residual gas
- 6. Load sensing with low or pulsing vacuum
- 7. Individual throttle bodies
- 8. Runners, headers and the shape of the VE table
- 9. Variable cam timing: mapping method
- 10. Switched systems: VVL and variable intakes
- 11. Restrictor engines
- 12. Altitude and weather
- 13. What to check in a tune

An NA engine cannot go above barometric pressure, so power comes from how well the
engine breathes at each rpm and how well each charge is burned. The tuner can change
the burn (lambda, spark) and, on some engines, the breathing (cams, runner switching).
Lambda targets in general are in [fuelling.md](fuelling.md); MBT and knock in
[ignition.md](ignition.md); dyno and log handling in [log-analysis.md](log-analysis.md).

## 1. Where the power is

- Torque follows trapped air mass per cycle, that is volumetric efficiency (VE). On an NA
  engine VE is set by cams, ports, runner and header lengths, and restrictions. Fuel and
  spark only decide how much of that air turns into torque.
- So most NA gains in a tune are small: right lambda, spark at MBT or at the knock limit,
  and on engines with cam control, the right cam angles. A tune that claims a large NA
  gain with no hardware change usually fixed a fault (lean, retarded, wrong cam target).
- VE changes with rpm because pressure waves in runners and headers help or hurt filling
  at certain speeds [src: mit-261-lec8]. The VE table should show that shape: a hump near
  peak torque, not a flat plane. See section 8.
- At high rpm the air filter, intake and throttle can become restrictive on an NA engine
  [src: hpa-afr-full-load-na]. Falling VE at the top with MAP clearly below baro at WOT points
  at a restriction, not at the tune.

## 2. When an NA engine is knock-limited

The common belief: NA tuning is torque-finding (sweep spark to MBT), while boosted tuning
is knock-avoiding. It is often true at high rpm, but do not assume it.

Why NA engines knock less: knock-limited octane demand rises about 3 to 4 octane numbers
(ON) per 10 kPa of intake pressure [src: sae-960497-russ-knock]. An NA engine stays at or
below about 100 kPa, so it is far from the conditions of a boosted engine.

When it is false. Octane demand rises with each of these [src: sae-960497-russ-knock]:

| Factor | Octane demand change | What it means for an NA tune |
| --- | --- | --- |
| Compression ratio | about 5 ON per ratio point | 11.5:1 or more on pump fuel is often knock-limited near peak torque [assumed] |
| Intake air temperature | about 1 ON per 7 K | Heat soak at low speed, hot day, intake drawing under-bonnet air |
| Coolant temperature | about 1 ON per 10 K, larger effect at low speed | Hot track session, failing cooling |
| Spark advance | about 1 ON per degree | Each degree of over-advance costs one ON of margin |
| Lambda | worst near 5 % rich of stoichiometric | Part-load with high load and lambda about 0.95 is a knock zone |

- These figures come from one single-cylinder study summarising the literature. Use them
  for direction and rough size, not as a correction table.
- Rough use: 30 K hotter intake air is about 4 ON more demand; at about 1 ON per degree,
  that is in the order of 4 degrees less spark at the knock limit [assumed: combines two
  averages from the table].
- One experienced practitioner reports that about 95 % of the engines he tunes,
  especially on pump fuel and turbocharged, are knock-limited [src: hpa-road-full-power].
  Both views are compatible: a modern high-compression NA engine on pump fuel is often
  knock-limited around peak torque (highest VE, most time for end-gas reactions) and
  reaches MBT higher in the rpm range [assumed].
- Rule: on any NA engine above about 10.5:1, on pump fuel, or used in heat, use knock
  detection during the spark sweep exactly as on a boosted engine [assumed]. Without
  knock detection, do not advance beyond a known-safe table at high load.

## 3. Wide-open-throttle lambda

- A practitioner's start for NA WOT on gasoline: lambda 0.90 [src: hpa-afr-full-load-na].
- In a steady-state lambda sweep on one NA pump-fuel engine, peak torque was at 0.92, and
  torque barely changed from about 0.87 to 1.0. WOT runs at 0.86, 0.90 and 0.95 gave
  near-identical power [src: hpa-afr-power].
- So lambda is not where NA power is found. Choose the target for safety and margin:
  slightly rich of best torque, because richer cools the charge and lowers EGT
  [assumed: mechanism; EGT effect shown in src: hpa-egt-afr].
- Go richer than 0.90 when: long full-load time (endurance, marine), weak cooling,
  knock-limited at peak torque, air-cooled heads. Do not go richer than about 0.82 on
  gasoline without a reason; power falls and plugs foul [assumed].
- Other fuels: think in lambda; see [fuels.md](fuels.md). Alcohols are often run richer for
  cooling.
- Check the wideband is reliable at WOT before trusting the numbers; reversion at high
  overlap can disturb it near the end of a short exhaust (section 5).

## 4. Wide-open-throttle spark sweep

The full method is in [ignition.md](ignition.md). NA-specific points:

1. Fuel first. Lambda on target at the rpm being swept, or the spark result is
   contaminated.
2. Steady-state if the dyno allows: hold the centre of one rpm cell at WOT, add spark in
   1-degree steps, log torque. Stop at the first of: knock, torque gain smaller than
   run-to-run repeatability, or a set ceiling [assumed: step].
3. Pick the timing at the low-advance end of the torque plateau, not at its peak; the
   extra degrees add heat and knock risk for almost no torque [assumed].
4. Ramp runs: compare whole runs with the WOT spark table offset by +2 and -2 degrees.
   Look for where the curves separate.
5. Spark demand follows VE: more advance where VE is low (residuals, slow burn) and less
   at the VE peak. A flat WOT spark line across the rpm range on an NA engine is a flag.
6. Extend a found change to part load only with care. WOT findings often apply to lower
   load at the same rpm, but those cells must be checked in steady state for knock
   [src: hpa-road-full-power].

## 5. Cams, overlap and residual gas

- Overlap lets burned gas flow back into the intake. It raises the residual gas fraction,
  mostly at low speed and low load [src: mit-261-lec8]. Effects: weak idle vacuum, slow
  and unstable burn at idle, more spark needed at idle and light load [assumed: spark
  effect follows from slower burn].
- A carburetted-era rule for big cams: more initial timing. About 10-12 degrees BTDC with
  under 220 degrees duration at 0.050 in lift, 14-16 under 240, 18-20 under 260
  [src: hrp-recurving-ignition]. Use as a start for idle spark on old-style pushrod cams.
- False lean at idle: with large overlap, fresh charge goes straight through into the
  exhaust. The sensor sees oxygen and reads lean while the cylinders may be rich
  [src: hpa-forum-overlap-afr]. One race 1UZ engine with heavy cams idled best at a
  lambda target of 1.20 at 1800 rpm [src: hpa-forum-overlap-afr].
  The opposite is reported too: reversion can make the reading richer than the cylinder
  [src: hpa-afr-idle-cruise]. So do not correct for an assumed direction.
- What to do instead of chasing the wideband at idle:
  - Tune idle fuel for best MAP (highest vacuum) and smoothest rpm at fixed air and spark,
    then record the wideband value as the target for that engine [assumed].
  - Turn off closed-loop lambda in idle and low-rpm light-load cells, or set targets to
    the measured "good" value [assumed].
  - Confirm with plug colour or a gas analyser (high CO means truly rich, high HC with
    high O2 means pass-through or misfire) [src: hpa-forum-overlap-afr].
  - A forum suggestion, not a tested result: move injection timing at low rpm so fuel is
    not in the port during overlap, then watch HC to see if less fuel passes through
    [src: hpa-forum-overlap-afr].
- The reading becomes trustworthy again as rpm and load rise. Find the rpm and MAP where
  the wideband agrees with the plug and the engine; trust it above that.
- Big cams also shift the VE peak up the rpm range and widen the gap between idle and WOT
  airflow. Idle air control needs more authority [assumed].

## 6. Load sensing with low or pulsing vacuum

Problem: with a big cam, a small plenum, few cylinders or ITBs, MAP at idle is high and
pulses strongly. Few kPa separate idle from WOT, so speed density loses resolution.

| Symptom in a log | Cause | Option |
| --- | --- | --- |
| Idle MAP above about 60 kPa and swinging several kPa per cycle | Overlap, short runners, small plenum | Average or sample MAP per cycle; small damping volume in the MAP line |
| MAP reaches baro at part throttle | ITB or very short runners | Throttle position as load (section 7) |
| Fuel jumps between cells at steady state | MAP noise larger than breakpoint spacing | Fewer MAP breakpoints near the top; filter MAP |
| Lean or rich on tip-in only | Damping or averaging slows MAP | Less damping; accel enrichment on TPS rate |

- MAP sampling choices are ECU specific (check in the ECU skill). One open ECU offers
  average over 720 degrees, minimum over 720 degrees, and average per firing event, and
  recommends the minimum for fewer than four cylinders or ITBs
  [src: speeduino-wiki-engine-constants].
- Damping the MAP hose (restrictor plus volume) steadies the value but adds lag. Accept the
  lag only if transient fuel on throttle rate covers it [assumed].
- A blended load (MAP at low throttle, throttle position higher up) is common on these
  engines; section 7.

## 7. Individual throttle bodies

- With ITBs there is no plenum after the throttles. Manifold pressure can reach
  atmospheric from as little as about 30 % throttle, so MAP stays in the top row while
  airflow keeps rising to WOT. Tuned at 30 % it goes very lean at WOT; tuned at WOT it is
  very rich at part throttle [src: hpa-itb-turbo-article].
- Strategy, in order of use:

| Strategy | Load axis | When | Note |
| --- | --- | --- | --- |
| Alpha-N with MAP multiplier | Throttle position for VE and spark; fuel also scaled by MAP | Default for NA ITBs | MAP from a balance bar corrects hills, weather and altitude [src: hpa-itb-webinar-317] |
| Pure alpha-N | Throttle position only | No usable MAP | Needs barometric correction; drifts with conditions |
| Blended | Throttle position as load; fuel multiplier blends from MAP at low throttle to baro at high throttle | Few cylinders, big cams, motorcycle ITBs | One rider did this because MAP neared baro above about 10 % throttle and was unstable at high rpm [src: ecumaster-community-itb-map]; place the blend where MAP stops changing with throttle [assumed] |
| MAP from all runners | MAP from a small plenum joined to every runner | Needed by the first and third rows | Average pressure, not the pressure at an open valve [src: hpa-itb-webinar-317] |

- MAP from a balance bar does not work as the main load on ITBs: it is an average, not
  the pressure a cylinder sees while its valve is open [src: hpa-itb-webinar-317].
- Throttle breakpoints: airflow rises fast in the first part of opening and flattens
  later. Use close breakpoints near closed throttle and coarse ones (10 to 20 %) above
  about 60 % [src: hpa-itb-turbo-article, hpa-itb-webinar-317].
- Put throttle position on the lambda target table too, or targets and fuel use
  different axes [src: hpa-itb-webinar-317].
- Balance the throttles with a carb balancer before any fuel tuning. Missing or popping
  at idle and part throttle is a typical sign of unequal throttles
  [src: hpa-itb-webinar-317]. One wideband in a collector averages the cylinders and hides
  the lean one.
- Idle with an idle air valve: throttle position does not change but airflow does, so
  idle fuel needs MAP information [src: hpa-itb-webinar-317].
- Turbo with ITBs: see [forced-induction.md](forced-induction.md).

## 8. Runners, headers and the shape of the VE table

Use this to predict where the VE hump should be, to check a VE table for plausibility,
and to explain a dip after a hardware change. Do not use it to design parts.

Intake runners:

- Helmholtz resonance gives a first estimate of the tuned engine speed:
  N = (a / 2 pi) x sqrt(A / (l x V)) / K, with a the speed of sound (m/s), A the runner
  area (m2), l the runner length (m), V taken as half the total cylinder volume (m3), and
  a correction factor K = 2 (the resonance is about twice the engine speed). N comes out
  in rev/s; multiply by 60 for rpm [src: mit-261-lec8].
- Worked example [assumed inputs]: a = 340 m/s, 39 mm runner (A = 0.0012 m2),
  l = 0.30 m, 0.56 L cylinder so V = 0.00028 m3: sqrt(0.0012 / (0.30 x 0.00028)) = 3.78;
  340 / 6.283 x 3.78 / 2 = 102 rev/s, about 6100 rpm (calculated). Leaving out K gives
  twice that, an obviously wrong 12,000 rpm.
- Direction: a longer or narrower runner moves the tuned speed down; a shorter or wider
  one moves it up [src: mit-261-lec8]. The ram effect from charge inertia grows with
  mean piston speed squared [src: mit-261-lec8].
- Helmholtz is a rough estimate. Wave models or tests are needed for real numbers
  [assumed: consistent with how papers on runner design use it].

Exhaust primaries, a header maker's rule of thumb [src: stainless-headers-primary-length]:

- Primary length (in) = 850 x ED / rpm - 3, where ED = 180 + exhaust opening in degrees
  before BDC (from the cam card), and rpm is the speed to tune for.
- Worked example: exhaust opens 70 degrees BBDC, tune for 6000 rpm. ED = 250.
  850 x 250 / 6000 - 3 = 32.4 in (about 820 mm).
- Shorter primaries favour higher rpm, longer favour low and mid range. The rule ignores
  harmonics, collector design, stepped tubes and gas temperature; treat it as a target
  [src: stainless-headers-primary-length].

What it means for the tune:

- A VE table should be smooth along rpm except near tuned speeds, where real humps and
  dips appear. Do not smooth out a dip that repeats in logs; fuel it.
- After a header or intake change, re-check the VE in the whole WOT row first: the hump
  moves [assumed].
- Spark demand moves with the VE shape: often a little less spark at the hump, more in the
  dips [assumed].

## 9. Variable cam timing: mapping method

Order: fuel and spark good enough to be safe, then cam targets, then redo fuel and spark,
then repeat once.

1. Safety first: cam changes change VE. In speed density, moving a cam to an angle with
   lower VE than where the VE table was built goes rich; to higher VE goes lean
   [assumed: follows from the fuel model]. Example: zeroing inlet cam targets that were
   about 40 degrees advanced made the mid range go very rich [src: hpa-vvt-inlet-wot].
   Allow closed-loop lambda a wide range (about +-15 to 20 %) during sweeps so lambda
   stays on target [src: hpa-vvt-inlet-wot].
2. Steady state, one cell at a time. Hold the engine in the centre of one rpm and load
   cell. Move the inlet cam slowly, about one degree per second, while the dyno plots
   torque against cam angle [src: hpa-vvt-dual].
3. Read the plateau. In one example, peak torque was at 19 degrees, with almost the same
   torque from about 18 to 29 degrees [src: hpa-vvt-dual]. Choose inside the plateau;
   prefer the side with less overlap at light load for idle quality and residuals
   [assumed].
4. Then the exhaust cam in the same cell. Re-check the inlet; the two interact
   [src: hpa-vvt-dual].
5. Fill the table cell by cell across rpm, then load. Set neighbouring cells equal while
   testing to avoid interpolation [src: hpa-vvt-dual].
6. WOT ramp runs: one run per fixed cam angle (for example 0, 10, 20, 30 degrees), then
   take the best angle at each rpm [src: hpa-vvt-inlet-wot]. A typical inlet result is
   retarded at low rpm and near the limiter and most advanced near peak torque; one
   example was about 40 degrees there [src: hpa-vvt-inlet-wot].
7. Redo fuel and spark. Each cam change will likely need fuel and spark changes; skipping
   this hides the true effect of the cam change [src: hpa-vvt-wot-5step]. MBT moves with
   residual fraction [assumed].
8. Smooth the cam table. Big steps between neighbouring cells cause surges.

Other rules:

- At very low rpm oil pressure may be too low for cam control; that example asked for no
  advance below about 1300 to 1500 rpm [src: hpa-vvt-inlet-wot]. Check the engine's
  own limit.
- Log cam target and actual. A cam that does not follow its target makes the map
  meaningless. Check this before reading any torque result [src: hpa-vvt-inlet-wot].
- Vernier or fixed cams: only step 6, then lock the pulleys. If the cam drives the
  distributor or the cam sensor, reset base timing after each move
  [src: hpa-vvt-wot-5step].
- Without a dyno, keep factory cam targets. Without torque data, cam angles cannot be
  optimised; lambda alone does not show the best angle [assumed].

## 10. Switched systems: VVL and variable intakes

For two-state systems (cam lobe switching, intake runner or valve switching):

1. Tune fuel and spark for both states.
2. Run once with the switch point very low and once very high. Overlay the torque curves.
   Switch where they cross [src: hpa-vvt-wot-5step, hpa-vtec-changeover].
3. Signs of a wrong point: torque dips just before or after the switch, or a sudden big
   jump after it [src: hpa-vtec-changeover].
4. Fine tune near the crossing, then add rpm hysteresis so the system does not toggle on
   a steady road [assumed].

Numbers from one engine family (Honda K20) [src: hpa-vtec-changeover]:

- Factory WOT switch about 5600 rpm; in NA tuned engines the best point was often about
  4000 to 4500 rpm; with boost it moves lower.
- That practitioner keeps the switch between 2500 and 6500 rpm: too low risks oil
  pressure problems for the mechanism, too high risks mechanism and flow problems.
  Check the limits for each engine.

Switch points may depend on load; at part load, choose them for economy and smoothness,
not torque [assumed]. Multi-stage intakes need one crossing per stage.

## 11. Restrictor engines

Racing classes often force all intake air through one small orifice.

- When the flow is choked (sonic at the throat), a lower pressure after the throat gives
  no more flow. Only higher inlet pressure or lower inlet temperature raises it
  [src: asee-2015-fsae-restrictor]. For air, choking starts when the pressure ratio across
  the throat falls to about 0.528 [src: mit-261-lec8].
- Size: a 20 mm restrictor has an ideal maximum of 0.165 lbm/s (about 0.075 kg/s) at
  14.7 psi (101 kPa) and 70 deg F (21 deg C) inlet [src: asee-2015-fsae-restrictor]. Real
  restrictors flow less.
- Rough choke rpm: rpm = 120 x mass flow / (VE x air density x displacement). For 600 cc
  at VE 1.0 and 1.2 kg/m3, about 12,500 rpm [assumed: inputs]. Above that, air per cycle
  falls with rpm.
- Above choke, MAP falls with rpm at WOT and torque falls. Power stays roughly flat
  because air mass flow is fixed [assumed: follows from the choke].
- Tuning consequences [assumed]:
  - The VE table falls steeply at high rpm; speed density follows it, alpha-N does not.
    Use MAP in the load model.
  - Lower charge density at high rpm allows more spark. Sweep it; do not copy the
    unrestricted map.
  - With air fixed, power depends on burning that air well, not on more rpm. Short-shift
    tests often show the best shift point.
  - A downstream supercharger does not raise flow once choked
    [src: asee-2015-fsae-restrictor].
- Check the class rules for what may be changed, and how the restrictor is checked.

## 12. Altitude and weather

- At WOT an NA engine's MAP equals the local barometric pressure: about 50 kPa on a
  very high mountain [src: wikipedia-map-sensor]. Full-throttle manifold pressure falls
  about 1 inHg (3.4 kPa) per 1000 ft (305 m) [src: polyu-power-altitude].
- Power falls faster than density because friction stays: P/P0 = (sigma - 0.117) / 0.883
  for an NA engine at rated rpm [src: polyu-power-altitude]. At 10,000 ft (3050 m),
  sigma is about 0.74 [src: polyu-power-altitude], so power is about 71 % (calculated).
- Speed density with MAP corrects for altitude by itself. Alpha-N needs a barometric or MAP
  multiplier, or it runs rich at altitude [assumed: follows from the MAP multiplier
  described in src: hpa-itb-webinar-317].
- The spark table on MAP shifts by itself; on throttle position it does not. Lower
  pressure lowers octane demand [src: sae-960497-russ-knock], so a sea-level alpha-N spark
  table is safe but slow at altitude, while an altitude-tuned table may knock at sea level
  [assumed].
- A map built at altitude never visited the cells above local baro. If the car goes lower,
  those cells must be filled with care [assumed].
- Compare dyno runs only with a correction factor; see [log-analysis.md](log-analysis.md).

## 13. What to check in a tune

| What you see | Why it is wrong | What to do |
| --- | --- | --- |
| Flat WOT spark across rpm | Spark demand follows VE; flat means not swept | Propose a sweep plan at 3 or 4 rpm points |
| WOT lambda target below about 0.82 on gasoline NA with no reason given | Costs power, fouls plugs, adds fuel | Ask why; propose 0.86 to 0.90 with a test |
| Idle lambda target 1.0 in closed loop on a big-overlap cam | Wideband reads false lean; loop adds fuel | Open loop at idle; target from vacuum and smoothness |
| ITB engine with MAP as the only load | MAP saturates at part throttle | Alpha-N with MAP multiplier |
| Alpha-N with no baro or MAP correction | Rich at altitude and in weather | Add the correction (check in the ECU skill) |
| Lambda target table on MAP while VE is on throttle | Axes disagree, odd mixtures | Match the axes |
| VVT targets changed but VE and spark not touched since | VE and MBT moved with the cams | Retune fuel, then spark in the changed cells |
| Cam target and actual not logged | Cannot tell a failing phaser from a bad map | Add both channels to the log |
| Switch point with a torque dip next to it | Wrong switch point | Two-run crossing test |
| High-compression NA engine with spark above a known-safe table and no knock detection used | Knock-limited near peak torque | Back to a safe table, sweep with knock detection |
| VE table smoothed flat in rpm on an engine with tuned runners | Real resonance removed; lean or rich at the hump | Fuel from logs, keep the shape |
| Restrictor engine with alpha-N only | VE collapse above choke not followed | Use MAP in the load model |
