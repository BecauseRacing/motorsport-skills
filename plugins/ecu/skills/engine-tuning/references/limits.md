# Engine tuning: limits and protection

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Three levels of reaction
- Thresholds by channel
- Fuel cut or spark cut
- Delays, hysteresis and recovery
- Protections to have before the first load
- Mechanical sanity checks
- What to check in a tune

How to choose engine protection: which channels to watch, where to set the
threshold, and what the ECU should do. Spark and knock control are in
[ignition.md](ignition.md), boost hardware in
[forced-induction.md](forced-induction.md), lambda targets in
[fuelling.md](fuelling.md). How a given ECU implements limiters, cut patterns
and fail-safes: check in the ECU skill. Do not assume one ECU's options exist
in another.

A protection is only as good as its sensor. A failed sensor that reads "normal"
disables the protection without telling anyone. Every protection needs a sensor
fault check as well as a threshold.

## Three levels of reaction

| Level | Use when | Typical actions |
| --- | --- | --- |
| Warn | Value is outside normal but not yet harmful; driver or tuner can act | Dash light, shift light, log flag |
| Derate | Harm is likely if load continues; the engine can still be driven | Lower boost target, enrich, pull timing, lower rev limit, torque limit |
| Cut | Damage is imminent or the reading means a failure (no oil pressure, no fuel pressure) | Hard or soft cut to a low rev limit, or shut down |

Modern ECUs can map any of these to most channels: enrich, pull timing, reduce
boost or torque, limp mode, soft or hard cut, or shut down
[src: link-engine-protection]. Rules:

- Escalate in order. Warn first, derate second, cut last, each at a higher
  threshold or after a longer time [assumed].
- Cut at speed can be dangerous for the driver (sudden loss of drive in a
  corner, on track, in traffic). For road cars prefer derate, and keep cuts for
  true failures [assumed].
- A derate to a "get home" rev limit lets the car reach the pits or a safe stop
  [src: adaptronic-engine-protection].
- Race cars: some builders want warnings only and leave the decision to the
  driver [src: adaptronic-engine-protection]. Record that choice in writing; it
  is the owner's decision, not the agent's.

## Thresholds by channel

Thresholds come from the engine builder, the component data sheets and the
logs of that engine. Numbers below are starting points to question, not
values to copy.

| Channel | How to choose the threshold | Typical reaction | Why it matters |
| --- | --- | --- | --- |
| Engine speed | Below valve float and the builder's rod or piston limit; check mean piston speed (below) | Rev limiter, fuel cut normally | Over-rev breaks valvetrain and rods |
| Boost (MAP) | Above the boost target by a margin; also an absolute ceiling | Derate or cut boost; Adaptronic shows both a "boost above target" and an absolute mode, each with instant and 1 s thresholds [src: adaptronic-engine-protection] | Wastegate or boost control failure, stuck actuator, boost leak fixed |
| Lambda (lean) | Allowed error from the target, as a table vs rpm and load, plus a time. One maker's example of the setting is 0.1 (target 0.82 trips leaner than 0.92) [src: adaptronic-engine-protection]; an example, not a recommended margin | Derate, then cut | Fuel pump, injector or pressure failure under load |
| Exhaust temperature | Below the turbine and manifold rating minus probe error; some current turbine wheels and housings are rated to 1050 C [src: garrett-g35-sheet]. Older or cast parts can be lower: read the data sheet | Enrich or reduce boost, then cut | Turbine, exhaust valve and manifold damage |
| Oil pressure | Table vs rpm, not one number [src: link-engine-protection, adaptronic-engine-protection]. One crate-engine maker uses about 10 psi (69 kPa gauge) per 1000 rpm as a minimum for its pushrod V8s [src: blueprint-oil-pressure] | Cut or shut down (with delay) | Bearing failure in seconds |
| Oil temperature | Oil maker and builder limit | Warn, then derate | Viscosity loss, bearing wear |
| Coolant temperature | Below boiling at the cap pressure, with margin | Warn, then derate (pull timing, lower boost) | Head gasket, head warping, knock (see [ignition.md](ignition.md)) |
| Fuel pressure | Allowed drop below nominal plus a time. With a manifold-referenced regulator compare the differential pressure, not the gauge pressure [src: adaptronic-engine-protection] | Derate, then cut | Lean at high load |
| Knock | Knock retard at its maximum, or knock count rate above a limit | Reduce boost, enrich, then cut | See [ignition.md](ignition.md) |
| Intake air temperature | Where the spark correction runs out ([corrections.md](corrections.md)) | Derate boost | Knock margin |
| Injector duty | Below the planning limit in [fuelling.md](fuelling.md) (about 85 to 90 %) | Warn, then derate | At 100 % fuelling no longer follows demand ([fuelling.md](fuelling.md)) |
| Battery or supply voltage | Low and high limits | Warn; high voltage shut down to protect electronics [src: link-engine-protection] | Dwell, injector dead time and ECU safety |
| Sensor fault (MAP, TPS, crank, cam, wideband) | Out-of-range voltage or implausible value | Fail-safe or limp mode [src: link-engine-protection] | A wrong reading feeds wrong fuel and spark |

Notes:

- Oil pressure: a stable value that rises with rpm matters more than one exact
  value. Check sensor readings against a known-good mechanical gauge
  [src: blueprint-oil-pressure]. Hot idle below about 10 psi (69 kPa gauge) is a
  concern for those engines [src: blueprint-oil-pressure]. Modern small-bearing
  OEM engines differ: use the OEM data [assumed].
- Oil pressure under cornering, braking or launch can dip from oil surge. Short
  dips with a short delay are normal in a log; a dip that grows with g-load is a
  sump problem, not a threshold problem [assumed].
- Coolant: on a pressurised system the boiling point rises with cap pressure and
  glycol. Typical warn levels on road engines sit around 105 to 110 C and derate
  levels above that [assumed: confirm against the OEM gauge and fan strategy].
  Coolant temperature also moves the knock limit, about 1 deg per 10 K
  [src: sae-960497-russ-knock].
- EGT probe readings lag and depend on position. A probe in the collector reads
  lower than the hottest runner. Use the threshold for where the probe is, and
  compare cylinders, not only the absolute value [assumed].
- One wideband in a collector reads the average of several cylinders. One lean
  cylinder (blocked injector, bad connector) can sit inside a normal average;
  per-cylinder EGT spread or per-cylinder lambda is the only way to see it
  [assumed].
- Lean protection depends on a valid wideband reading. Block it during warm-up of
  the sensor, overrun fuel cut and briefly after a transient (no longer than
  the 0.2 to 1 s lean delay below), but keep it active at high load [assumed]. Adaptronic reports an engine lost after a
  lean protection was disabled for "false" triggers that were real
  [src: adaptronic-engine-protection].

## Fuel cut or spark cut

The cut method matters as much as the threshold.

| | Fuel cut | Spark cut |
| --- | --- | --- |
| What reaches the exhaust | Air only | Unburned air-fuel mixture |
| Catalyst | Safe | Unburned fuel burns in the catalyst and can overheat it [src: adaptronic-engine-protection] |
| Turbo and exhaust | Cool | Mixture can burn in the manifold or turbine: heat and backfire |
| Wall-wetted fuel | Cylinder can run lean on the fuel film left in the port before it goes dry: a lean, hot event [src: adaptronic-engine-protection] | No lean event |
| Response | Delayed by fuel film on port injection | Immediate |

- Default for road engines with a catalyst: fuel cut for rev limit and
  protection. Adaptronic notes this is probably why most OEMs use fuel cut
  [src: adaptronic-engine-protection], and OBD II rules describe fuel shut-off
  as the way to stop over-fuelling the catalyst during misfire
  [src: carb-obd2-1968-2].
- OBD II makes each maker find the misfire percentage, per 200 revolutions,
  that overheats its catalyst, and lets them use 5 % where the real figure is
  lower [src: carb-obd2-1968-2]. So a few percent misfire can already be
  damaging. Spark cut is a deliberate misfire.
- Spark cut has a place: engines with heavy wall wetting, and rotaries, where a
  fuel cut can make a lean firing event instead of a clean misfire
  [src: adaptronic-engine-protection]. Also some race limiters and launch or
  anti-lag systems, which are hard on turbo, exhaust and catalyst
  ([forced-induction.md](forced-induction.md)).
- Cutting both fuel and spark does not combine the advantages
  [src: adaptronic-engine-protection].
- Lean cylinders: a partial fuel cut that skips some injectors can leave
  cylinders with a wet port and no fresh fuel. On a DI engine this fuel-film
  effect is small [assumed].
- Soft (progressive) cut raises the cut percentage over an rpm band above the
  limit [src: adaptronic-engine-protection]. It is smoother on the driveline
  than an instant full cut; use a soft band before a hard cut for rev limits on
  road cars [assumed].
- Emissions: a spark-cut limiter or launch system on a road car with a catalyst
  can damage the catalyst and may affect road legality.

## Delays, hysteresis and recovery

- Delay (time above threshold before reacting) stops false triggers from noise
  and short spikes. Example: overboost has an instant threshold and a
  separate one-second threshold to allow short spikes
  [src: adaptronic-engine-protection].
- Delay must be shorter than the time to damage [assumed]:
  - Oil pressure, fuel pressure, lean at high load: short, about 0.2 to 1 s.
  - Coolant, oil temperature, IAT: long, several seconds, because they move slowly.
  - Overboost: instant for a high ceiling, short delay for a small overshoot.
- Hysteresis: the value must go back below the threshold by a set amount before
  the protection releases. Without it the engine cycles in and out of the cut
  every few cycles. Rev limit hysteresis is usually tens to a few hundred rpm
  [assumed: check in the ECU skill].
- Latching: failures that mean hardware damage (oil pressure, fuel pressure)
  should latch until the ignition is cycled or the driver resets, not release
  as soon as the reading recovers [assumed].
- Enable conditions: oil pressure protection must include zero rpm if you want
  it to stop the engine at idle with no pressure [src: adaptronic-engine-protection],
  but must not trip during cranking [assumed]. Most protections also need a
  minimum rpm or load so they do not trip at idle or during warm-up.

## Protections to have before the first load

Order matters: each step relies on sensors checked in the one before.
Run under load (dyno or road) only when all of the following are done.

1. Sensors calibrated and checked: crank and cam sync, timing offset with a
   timing light, MAP against barometer at key-on, temperatures plausible,
   pressure sensor scaling checked against a mechanical gauge
   (gauge check: [src: blueprint-oil-pressure]).
2. Sensor fault handling: out-of-range limits and fail-safe values for MAP, TPS,
   coolant, IAT, wideband [src: link-engine-protection].
3. Rev limit set below the builder's limit, fuel cut, soft band.
4. Oil pressure protection vs rpm, with cut or shutdown.
5. Coolant temperature warn and derate.
6. Boosted: overboost ceiling and boost-above-target, and a boost control
   fail-safe (wastegate spring pressure only on fault).
7. Lean protection, once the wideband is verified.
8. Fuel pressure (differential) protection, if a sensor is fitted.
9. Knock monitoring working: at least logging and audio; validated thresholds
   before knock control is trusted ([ignition.md](ignition.md)).
10. EGT protection for turbo engines or sustained high load.
11. Intake temperature derate for boosted engines.
12. Logging of every protection channel and every protection state, so a cut in
    a log can be explained ([log-analysis.md](log-analysis.md)).

Items 1 to 5 (and 6 when boosted), plus a way to detect knock (item 9: at
least logging or audio), are the minimum: if any is missing, advise against
running under load. The rest must be in place before high load or long pulls.

Fail-safe values when a sensor fails [assumed: common practice; check what the
ECU offers in the ECU skill]: coolant and intake temperature default to a hot
value (more fuel, less spark), MAP failure drops boost to wastegate spring and
limits load, a failed knock sensor or knock channel applies a fixed retard and
a boost limit rather than running without knock control. Never let a failed
sensor default to a value that removes a protection.

## Mechanical sanity checks

Use these to judge whether a rev limit or power target is plausible for the
hardware. They do not replace the engine builder's limits.

### Mean piston speed

- Mean piston speed (m/s) = 2 × stroke (m) × rpm / 60 [src: wikipedia-mean-piston-speed].
- Typical classes: about 20 to 25 m/s for sport car and motorcycle engines;
  about 25 m/s for NASCAR and Formula 1; about 30 m/s for Top Fuel and MotoGP
  [src: wikipedia-mean-piston-speed]. The highest production car figure listed
  there is 26.9 m/s (Audi 5.2 V10, 92.8 mm stroke, 8700 rpm)
  [src: wikipedia-mean-piston-speed]. This page is a weak source: it is flagged
  as unsourced. Use the bands as rough classes only.
- Use it as a flag: a proposed rev limit that puts a road engine with stock
  rods, bolts and valvetrain above its OEM redline piston speed needs builder
  evidence (parts, valve spring spec, balance) [assumed].
- Mean piston speed is not the only limit. Piston acceleration (rod ratio),
  valve spring control and crank torsional behaviour often limit first
  [assumed].
- Valve float: signs in a log are a sudden power drop or misfire at a fixed
  rpm, often with lambda going erratic. Set the rev limit below float onset;
  do not tune through it [assumed].

### BMEP and power per cylinder

- Brake mean effective pressure normalises torque by displacement:
  BMEP = P / (Vd × N / nR), nR = 2 for a four-stroke [src: mit-261-lec2].
  For a four-stroke this equals BMEP (kPa) = 12.57 × torque (N·m) / displacement (L)
  (our arithmetic). Example: 200 N·m from 2.0 L gives about 1257 kPa (12.6 bar).
- Production boosted DI engines reach about 15 to 24 bar BMEP at low rpm; LSPI
  concentrates there [src: ronn-lspi-review-2023].
- Sanity bands by BMEP at peak torque [assumed: confirm against the stock figure
  for that engine]:
  - NA on pump fuel: about 10 to 14 bar. More suggests a wrong torque reading,
    wrong displacement, or dyno correction errors.
  - Boosted, stock internals: compare with the engine's own stock BMEP. More than
    about 30 % above stock BMEP or stock power per cylinder is a flag for rods,
    pistons, head gasket and fuel system.
  - Above about 25 bar on pump fuel: needs strong evidence (fuel, internals,
    knock data).
- Power per cylinder = total power / cylinders. Compare it with what that
  engine family is documented to survive with the parts fitted, not with a
  different engine [assumed]. A per-cylinder figure is useful for spotting
  imbalance: an injector or turbo sized for the total power does not protect a
  lean cylinder.
- Peak cylinder pressure rises with BMEP and with spark advance. Without
  pressure sensing it cannot be read; treat BMEP increases as cylinder pressure
  increases [assumed].

## What to check in a tune

| What you see | Why it is a problem | What to do |
| --- | --- | --- |
| Rev limit above the builder's figure, or piston speed above the class range | Valvetrain or rod failure | Ask for builder limits and parts; lower it |
| Spark-cut rev limiter on a road car with a catalyst | Unburned fuel in the catalyst [src: adaptronic-engine-protection] | Use fuel cut unless there is an engine-specific reason; note road legality |
| Oil pressure protection disabled, or one value for all rpm | Low pressure at high rpm goes unnoticed | Table vs rpm, short delay, latch |
| No overboost protection on a boosted engine | One stuck wastegate destroys the engine | Add absolute ceiling and above-target limit |
| Overboost ceiling far above the highest boost in the spark and fuel tables | Engine runs into untested cells before protection acts | Set ceiling just above the tuned range |
| Lean protection off or with very long delay | Fuel failure at WOT is not caught [src: adaptronic-engine-protection] | Re-enable; fix false triggers by enable conditions, not by disabling |
| Fuel pressure protection on gauge pressure with a boost-referenced regulator | Wrong reference, false trips or no trip [src: adaptronic-engine-protection] | Compare differential pressure |
| EGT limit above the turbine data sheet rating | No margin for probe lag [src: garrett-g35-sheet] | Lower; compare cylinders |
| Protections with no hysteresis or no delay | Chatter, driveline shock | Add hysteresis and time |
| Protection cuts that release instantly after an oil or fuel pressure fault | Engine restarts load on a failed system | Latch until reset |
| Sensor fault limits missing for MAP, TPS, coolant, wideband | A broken sensor feeds wrong fuel and spark | Add range checks and fail-safe values |
| Protections exist but their states are not logged | A cut cannot be diagnosed | Log every protection state |
| BMEP or power per cylinder far above stock on stock internals | Rod, piston, gasket risk | Ask for parts list; reduce target |
