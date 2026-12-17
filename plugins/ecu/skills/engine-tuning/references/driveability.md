# Engine tuning: driveability

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Order of work and the three time windows
- Cranking
- After-start and warm-up enrichment
- Fuel film (wall wetting) and why cold needs more
- Ethanol and flex fuel cold start
- Idle stability
- Big-cam idle
- Tip-in and tip-out
- Decel fuel cut
- Hot restart and heat soak
- Altitude and ambient change
- Pedal and throttle mapping
- What to check in a tune

Everything that happens between key-on and a smooth, repeatable drive-off. Steady-state fuel and spark
targets are in [fuelling.md](fuelling.md) and [ignition.md](ignition.md). Evidence for each symptom is in
[log-analysis.md](log-analysis.md). Limits and protection are in [limits.md](limits.md). Fuel properties
are in [fuels.md](fuels.md).

## Order of work and the three time windows

Fix steady state first (VE or load model, injector data, timing), then the transient layers. A transient
fix on top of a wrong base table only moves the error to another place. Tune warm first, then cold.
In the MegaSquirt manual the order is: idle before driving, VE before accel enrichment, and revisit accel
after each VE change [src: megamanual-v22-tune].

| Window | Starts | Ends | Controlled by | Typical failure |
| --- | --- | --- | --- | --- |
| Cranking | Starter on | Speed passes a threshold (400 rpm in the MegaSquirt manual) [src: megamanual-v22-tune] | Cranking fuel by coolant temperature, cranking spark, cranking air | No start, flooded, slow to catch |
| After-start | Threshold passed | Set by time or ignition events. Example: about 25 percent extra ramping to zero over about 200 ignition events [src: megamanual-v22-tune] | Extra fuel that decays, coolant temperature dependent [src: hptuners-core-ase-decay] | Catches then dies within seconds, or flares |
| Warm-up | Same time, lasts longer | Coolant reaches the warm target. In the manual the warm-up table ends at 160 deg F (71 deg C); its fast-idle cut-out (145 deg F, 63 deg C) is a separate setting [src: megamanual-v22-tune] | Coolant temperature correction, idle speed target, spark | Dies after 20 s or more, rich or lean cold drive |

- The layers add. After-start is "an enrichment above the normal warm-up enrichment" [src: megamanual-v22-tune].
  Check in the ECU skill how a given ECU combines them.
- Diagnosis by time to failure [src: megamanual-v22-tune]: dies within seconds of starting, suspect
  after-start. Runs for more than about 20 s, then dies, suspect the warm-up bins. They interact: after a
  warm-up change, retune after-start [src: megamanual-v22-tune]. Since the layers add, more warm-up usually
  needs less after-start [assumed].
- Warm-up needs a true cold soak (several hours) for each test run [src: megamanual-v22-tune].
- A decay table indexed by coolant temperature sets the time to go from the start lambda to the running
  lambda [src: hptuners-core-ase-decay]. Colder needs longer [assumed].
- A log field that shows which layers are active (the manual's "engine bit") lets you read lambda only when
  no enrichment is on [src: megamanual-v22-tune]. Ask for it, or its equivalent, in every driveability log.

## Cranking

Cranking is the only time the engine has no useful vacuum, a cold wall film and a low, uneven speed.

Fuel:
- Cranking fuel is a pulse width interpolated between a cold point and a hot point [src: megamanual-v22-tune].
  The manual's cold (-40 deg F) value is about 3 to 5 times the hot (170 deg F) value. Its starting guess is
  about 88 percent of the full-load base pulse at the cold end and 23 percent at the hot end. Its example
  for a V8 with 30 lb/h injectors is 2 ms hot and 10 ms cold [src: megamanual-v22-tune]. Treat these as a
  starting shape, not as targets for another engine.
- Why more when cold: less fuel evaporates [assumed inference from src: sae-941931, honda-e85-cold-start].
- Adjust in small steps, moving the cold and hot ends together, and judge over several days of starts
  [src: megamanual-v22-tune]. Too lean: cranks long, no fire. Too rich: wet plugs, fuel smell.
- The manual injects one pulse per ignition event while cranking, so the fuel per cycle is the pulse times
  the number of events [src: megamanual-v22-tune]. Check how the ECU in use does it.
- Zero is not always "no fuel": in one ECU a zero cranking pulse gave erratic pulses up to 13 ms, so the
  manual sets 0.1 ms instead on piggy-back installs [src: megamanual-v22-tune]. Check in the ECU skill how
  zero is handled.
- Injector dead time at cranking voltage matters; battery sag shortens the open time. Check dead time data
  at low voltage ([fuelling.md](fuelling.md)).
- Flood clear: very little fuel is injected while cranking with the throttle open above a threshold (about
  3 V on the TPS in the manual, roughly 60 percent of a 5 V range) [src: megamanual-v22-tune]. Check that it
  is off once the engine runs. Clearing a flood by hand: injector fuse out, crank several seconds, wait a
  few minutes [src: megamanual-v22-tune].
- Stop and look for another cause after 10 to 15 minutes of trying to start [src: megamanual-v22-tune].

Air:
- Throttle or idle valve position during cranking should match what the engine will use at that
  temperature [assumed]. With a big cam, cranking vacuum is low and a little more air helps [assumed].

Spark:
- Cranking spark is fixed and conservative. Set base timing with a timing light before the first start
  [src: megamanual-v22-tune]. A value of 5 to 15 deg BTDC is common [assumed]; too much advance kicks the
  starter. Confirm the value against the engine's own data.
- Spark at the cranking-to-running changeover is a common cause of a stall just after the first fire. Check
  the idle spark table at the first running cycle.

Changeover: if the threshold is too high or the ECU stays in cranking mode while running, the engine is
fuelled as if cranking and runs rich.

## After-start and warm-up enrichment

- After-start covers the first seconds. It starts at a set percentage and decays over a set number of
  ignition events. Manual start values: 20 to 30 percent over 200 events; elsewhere it gives 25 to 45 percent
  over 100 to 250 events [src: megamanual-v22-tune]. Convert events to time with the running speed: events per
  second = rpm x cylinders / 120 for a four-stroke with one event per cylinder per cycle. 200 events last 6 s
  on a four-cylinder at 1000 rpm and 3 s on a V8 at 1000 rpm (calculated). The same setting therefore ends
  twice as fast on a V8; compare engines in seconds, not events.
- Warm-up follows coolant temperature, not time. The manual's advice is to try up to 15 percent over the
  default bins if the engine dies after several seconds or minutes [src: megamanual-v22-tune]. The manual
  notes the warm-up and after-start settings interact and that a good after-start value "needs to be just
  right" or the engine stalls or runs rough [src: megamanual-v22-tune].
- A fast-idle or cold idle target ends at a coolant threshold; the manual's example is 145 deg F
  [src: megamanual-v22-tune].
- Procedure [src: megamanual-v22-tune]: cold soak, start, adjust after-start percentage and events until
  the engine no longer stalls, then adjust warm-up bins while watching which bin is active. After the idle
  VE changes, retune after-start and warm-up.
- Judge lambda only when no enrichment layer is active [src: megamanual-v22-tune]. For the enrichment
  layers themselves, the target is a smooth lambda trace from rich start toward the cruise target with no
  lean dip and no step [assumed].
- Warm-up targets by purpose: a lean cold stumble, or a rich warm-up that fouls plugs and dilutes oil on
  repeated short trips. Plug fouling by rich mixture is listed by Bosch [src: bosch-plug-condition].
- Cold-start spark: more advance than warm idle may help stability; retard is used when fast catalyst
  heat is wanted [assumed; see [ignition.md](ignition.md)]. On a road car that retard is part of the emissions
  strategy: keep it. On an engine with no catalyst, stability comes first.

## Fuel film (wall wetting) and why cold needs more

Port-injected engines deposit part of the injected fuel on the intake port and valve. That film then
evaporates slowly. Model: a fraction X of each pulse goes to the film, and the film evaporates with time
constant tau [src: sae-941931].

- X and tau depend on engine speed, load, temperature and fuel properties [src: sae-941931].
- When hot, only the heavier end of the distillation curve (about T70 to T100) matters for X. When cold,
  much more of the distillation curve matters [src: sae-941931]. Cold engines therefore need more fuel: less
  of the fuel evaporates, so more stays as liquid [assumed inference from the source].
- Tau changes most with temperature in about the 60 to 90 deg C band [src: sae-941931], which is the warm-up
  region. This is why a warm-up that "feels done" at 60 deg C can still need transient correction.
- Open-valve injection (spray while the intake valve is open) can cut the wall-wetting mass by up to
  half compared with closed-valve injection [src: sae-941931]. Injection timing is a driveability tool
  as well as an emissions tool. See [fuelling.md](fuelling.md).
- A cylinder film also exists, and models need it for cold start [src: sae-961186]. Carbon on the
  inlet valve changes film behaviour [src: sae-961186]. A high-mileage engine can have different X and tau
  than a fresh one.
- Direct injection engines wet the piston and liner instead of the port. See [direct-injection.md](direct-injection.md).
- Throttle-body and carburettor-like systems (single-point, throttle bodies, long manifold runners) have
  larger film effects and slower transport. Expect more tip-in correction.

Effects on tuning:
- Wall wetting is the main reason a tip-in is lean for a moment and a tip-out is rich for a moment (see
  below).
- In the cited work the compensator time constant was smaller than the film evaporation time constant
  [src: sae-941931]. If the tune has one setting for X and tau,
  expect a good result at only one temperature.
- Transient fuel should be tuned warm first and then at two or three colder temperatures.

## Ethanol and flex fuel cold start

- Ethanol vaporises worse in the cold. At -30 deg C, with gasoline and E85 of the same RVP (71 kPa), the
  injection quantity that started gasoline failed to start E85 [src: honda-e85-cold-start].
- About 2 vol% fuel in air was needed during cranking to start at low temperature
  [src: honda-e85-cold-start, sae-2009-01-0620-e85]. To match gasoline, about three times the fuel, or an
  E85 RVP near 108 kPa, for an ASTM class 3 E85 [src: sae-2009-01-0620-e85]. Honda's simulation gave an RVP increase of about 30 to
  35 kPa over the gasoline [src: honda-e85-cold-start]. Higher compression ratio or cranking speed gave no
  major effect [src: sae-2009-01-0620-e85].
- Real fuel: ASTM D5798 covers 51 to 83 percent ethanol in four vapor-pressure classes, from 5.5 to 9.0 psi
  (class 1) to 9.5 to 15.0 psi (class 4) [src: afdc-e85-spec]. E85 sold in colder months often has less
  ethanol so it can start [src: afdc-e85-spec]. A winter "E85" can be well below 85 percent ethanol (the class limit is 51), so the
  blend must be measured, not assumed [src: afdc-e85-spec]. Other markets: Brazil uses
  E100 with a gasoline start aid; US and EU change RVP by season [src: honda-e85-cold-start].
- Practical rules:
  - Cranking fuel and after-start need a blend-dependent scale, not one table [assumed]. Cranking and
    after-start fuel at the same temperature must rise as ethanol rises. Check the ECU's flex scaling.
  - A blend sensor must read right before any cold tune [assumed].
  - Do not add so much that plugs wet; limit crank cycles before the flood-clear logic [assumed].
  - Pump, lines and injectors must support the higher volume ([fuelling.md](fuelling.md)).
  - Cold-start heating or a gasoline start aid is a hardware answer where the engine will not start at the
    lowest temperature [assumed].

## Idle stability

Order of work: fuel and spark tables, then idle air, then idle spark control. Do not stabilise with spark
what is a lean fuel problem.

1. Fuel and spark tables first. Tuners often try to fix idle with idle parameters when the real fault is
   a lean mixture or large steps in the ignition table [src: hpa-ls-idle-tuning]. Idle fuel lambda should
   be on target and steady. A MegaSquirt-style first idle pass is to adjust VE at idle until the engine runs,
   then retune after-start and warm-up [src: megamanual-v22-tune].
2. Air (the base): the idle air must deliver the target speed warm with accessories off. Hit the idle target
   with the base air and use the controller only for the difference. Check that the air output sits mid-range
   at steady idle, not at a stop [assumed].
3. Spark as the fast actuator. An idle-ignition function advances timing when speed is below the target and
   retards it above [src: hpa-idle-ignition-forum, hpa-ls-idle-tuning]. It responds faster than an idle valve
   and is normally used together with one [src: hpa-idle-ignition-forum].

Spark reserve (what to set):
- The reserve is retard from the best-torque setting that lets spark add torque when a load arrives. One
  practitioner method with only a throttle stop: set the stop so idle sits about 200 rpm above target with
  normal timing, then let idle ignition retard to reach the target [src: hpa-idle-ignition-forum]. The same
  source warns that too high a stop speed needs excessive retard and a slightly low cold idle, and that it
  keeps hot idle timing positive.
- Example idle spark map shape from that source: about 12 deg at zero speed error, 0 to 5 deg above target,
  22 to 24 deg below target [src: hpa-idle-ignition-forum]. Use as an example of shape, not a default.
- Idle timing is often 5 to 20 deg, and some engines need less than zero [assumed from tuning guides].
- A larger reserve gives more authority but costs economy and raises exhaust temperature [assumed]. Do not
  base idle timing on the spark that gives the highest vacuum, because that removes the reserve [assumed].
- The TPS must read 0 percent at the closed stop, since idle ignition control depends on it
  [src: hpa-idle-ignition-forum].
- With an aggressive cam, adaptive idle spark tables can be too strong; halving them is a common start
  [src: hpa-ls-idle-tuning].

Load compensation:
- A/C, fan, power steering, alternator and gear add load. Feed-forward (air or spark added when the load
  switch arrives) gives a flatter idle than feedback alone [assumed].
- Dip on load: add feed-forward air or reduce the retard so the controller has reserve.
- Hunting: gain too high, actuator too slow, or lambda oscillation. Check lambda first.
- Hanging idle after a blip: the air actuator closes too slowly; add a decay to the closed-throttle air.
- Idle target by temperature is higher cold. Example for a stock LS: 850 rpm cold, falling to 550 rpm hot
  [src: hpa-ls-idle-tuning].

## Big-cam idle

A long-duration, high-overlap cam lowers volumetric efficiency at low rpm.

- Be realistic with the target. A stock LS idles at about 550 to 600 rpm; with a cam of about 240 deg at
  0.050 in lift duration, expect about 800 to 850 rpm [src: hpa-ls-idle-tuning]. Cold targets rise too.
- The idle air table needs far more air. In that source the base idle airflow around 600 to 1000 rpm may
  need up to about 50 percent more; fill it from a coolant-temperature histogram of mass airflow taken from
  a cold start, then add 1 to 2 g/s so idle does not dip when it settles [src: hpa-ls-idle-tuning]. On that
  platform the maximum throttle opening for idle control also had to be raised; a plate that "flat-lines"
  near 25 percent is a sign the limit is too low [src: hpa-ls-idle-tuning]. Do not drill the plate.
- Manifold pressure at idle is high and unstable; filter MAP at idle or blend in a throttle-based model
  ([fuelling.md](fuelling.md), [naturally-aspirated.md](naturally-aspirated.md)).
- Idle lambda may need to be richer for stability [assumed].
- A torque converter built for the stock cam may push the car forward in gear at the higher idle
  [src: hpa-ls-idle-tuning].
- Fuel and spark will not rescue a cam too big for the use [assumed].

## Tip-in and tip-out

Wall wetting means that when the throttle opens, fuel supplied now does not become charge now: part of it
is held in the film [src: sae-941931]. Air changes fast; fuel arrives late.

Tip-in:
- Expected: air rises at once, lambda goes lean for a moment, then recovers as the film builds.
- Too little accel enrichment gives backfire in the intake; too much gives a sluggish throttle
  [src: megamanual-v22-tune].
- A rich tail after the spike is over-compensation. A short, small lean spike is normal; one that gives a
  stumble is too lean for too long.
- Sensor delay: the wideband shows the event late by transport time plus sensor response (see
  [log-analysis.md](log-analysis.md)). Compare against throttle and MAP time.
- MAP delay: in speed-density, MAP rises just after the throttle with manifold filling lag. A filtered MAP
  under-reports load at the start. A throttle-rate term responds to the pedal [assumed].
- Cold needs its own correction because X and tau change with temperature [src: sae-941931].

Accel enrichment procedure (from one open manual, a rate-bin system) [src: megamanual-v22-tune]:
1. Get VE close first. Set the rate threshold high so accel never fires while tuning VE. Revisit accel
   after VE changes.
2. Set the rate threshold low enough to see rate events but above the noise on the throttle signal. The
   manual uses 1.0 to 2.0 V/s; too small a value triggers on sensor noise and shows as large pulse-width
   jumps at idle.
3. Start the rate bins high to stop backfire. The manual's start values are 1.0, 4.0, 8.0 and 15.0 ms
   for 2, 4, 8 and 15 V/s throttle rates (its defaults are about half). If it still backfires, increase further.
4. Reduce the lowest bin by 0.1 ms at a time until the engine stumbles or coughs on gentle opening, then
   back up. Repeat for the next bin with a faster throttle movement.
5. Check with a no-load blip at different rates. Crisp, repeatable revving is the sign of a good tune.
6. Cold accel: the manual starts with 3.0 ms added and a 130 percent multiplier, scaled linearly with
   coolant temperature to zero effect at 160 deg F. Adjust for the best warm-up driveability.
Pulse sizes depend on injector size and units. Take the method, not the numbers.

Tip-out:
- The film is there but air is lower; fuel arrives that the air does not need. Expect a rich moment
  [assumed inference from the film model in src: sae-941931]. Fix with a negative transient term or the film model.
- If lean after tip-out, the cut came too early or the film emptied; check cut thresholds.

Method:
1. One change at a time. Log throttle, MAP, rpm, lambda, coolant.
2. Test slow, medium and snap throttle rates. A tune good only for a slow roll is wrong.
3. Test warm and cold at several rpm [assumed].
4. Judge by feel with logs to find where. A lambda spike alone is not proof.

Turbo engines: turbo lag is a second delay. A lean spike at boost onset may be a transient or a supply
issue; see [forced-induction.md](forced-induction.md).

## Decel fuel cut

- Entry conditions: throttle below a small threshold, speed above an entry rpm, a delay, usually a minimum
  coolant temperature. Example: throttle 1 percent, 1800 rpm, delay 0.5 s; injectors return when the
  throttle opens past 1 percent or rpm falls below 1800 [src: hpa-decel-cut-forum]. That is one
  practitioner's example, not a default.
- Entry and exit speeds must differ, so the engine does not cycle on and off. Some ECUs give a hysteresis
  or a "restore above target idle" value [assumed; check the ECU skill]. Keep the exit above idle target by a
  margin so fuel is back before the engine falls to idle [assumed].
- Fuel return: the film is empty, so the first pulses are lean for a moment [assumed from src: sae-941931].
  A fuel return ramp or short enrichment removes the jerk. Smooth spark at the same time.
- In the MegaSquirt manual a "decel fuel amount" of 100 percent means no cut, and 1 percent cuts 99
  percent of the pulse. Its test: if the car does not buck hard, settings are close; if it bucks and
  stumbles, the low-MAP part of the table is too lean [src: megamanual-v22-tune].
- Cold: many tunes disable the cut until warm [assumed]. Check the coolant condition.
- Heavy flywheel, big cam or a car with strong engine braking may need higher entry speeds or a delayed
  return on gear changes [assumed].
- Rev-limiter cut and decel cut should not disable each other. Check in the ECU skill.

## Hot restart and heat soak

- Heat soak: after shutdown, heat from the engine bay raises the fuel rail and intake temperatures. Fuel
  in the rail can boil (vapour lock), and the film evaporates differently.
- Symptoms: long crank on a hot engine, starts then dies, rough for a few seconds after a hot restart.
- Causes and checks:
  - Rail vapour: low rail pressure for a few seconds. Log fuel pressure at cranking if you can. A return
    system helps; a returnless or a DI engine needs the system's own hot-start logic.
  - Over-rich cranking fuel for a hot engine: the cranking table must fall with coolant temperature, and
    the engine must not be flooded. Some engines need a hot-start fuel reduction.
  - Too lean: fuel in the rail boiled, so the pulse delivers less mass. Add a small hot-start enrichment
    only if the log proves lean.
- Heat-soaked IAT: right after a restart, the intake air sensor can read very high (heat from the manifold)
  while the real charge is cooler once flow starts. Many ECUs correct fuel and spark for IAT, so a hot
  reading pulls timing and trims fuel. Check the IAT correction table and its limits. A hot reading at
  idle that falls when driving is heat soak, not a fault.
- Do not hide heat soak with fuel only. The true charge density at a given IAT is not the same as the
  sensor value when soaked.
- Idle after a hot stop: the idle air bypass may need a higher speed target for a short time.
- Boost cars: a hot IAT in traffic then a boost event means an IAT-based spark pull; see
  [forced-induction.md](forced-induction.md) and [ignition.md](ignition.md).

## Altitude and ambient change

- Air is thinner at altitude, so the same throttle angle gives less air. Speed-density and MAF systems
  measure the change and self-correct [assumed]. Alpha-N systems do not, and need a baro correction. See [fuelling.md](fuelling.md).
- Expected pressure, standard atmosphere: 101.3 x (1 - 0.0000226 x metres)^5.256 kPa [assumed: textbook
  formula]. About 90 kPa at 1000 m, 81 at 1800 m, 70 at 3000 m. Weather moves it by a few kPa.
- Baro sensor: needed for altitude-aware correction. Check that it reads about 101 kPa at sea level
  [assumed typical] and drops with altitude. A MAP sensor read at key-on before the engine spins is often
  used as baro; check the ECU does this correctly.
- Boosted engines: at altitude the compressor needs a higher pressure ratio for the same manifold pressure,
  so it spins faster and runs hotter. A gauge boost target gives less manifold pressure at altitude; an
  absolute target holds manifold pressure but needs the higher pressure ratio, so it overspeeds the turbo
  most readily; a gauge target raises the ratio too ([diesel.md](diesel.md), altitude). Know which one the ECU controls. See [forced-induction.md](forced-induction.md) and
  [limits.md](limits.md).
- Spark: lower air density means lower cylinder pressure and usually less knock tendency [assumed], but
  do not add timing as a first move.
- Temperature: cold, dense air raises power and knock margin; hot air lowers both. Correct for IAT in
  fuel and in spark. Test in different weather before trusting it.
- Emissions and road use: altitude and ambient corrections can be part of the emissions system on a road
  car. Check local rules before removing any of them.

## Pedal and throttle mapping

- With electronic throttle, pedal position and throttle plate position are not the same. A map between
  them sets the feel. A linear map feels too sensitive at low pedal; most cars use a progressive curve.
- Do not use throttle mapping to hide a fuel or air fault. Fix the cause first.
- Rules:
  - Small pedal movement near idle should give small, smooth change. Check in the logs that throttle
    target follows the pedal with no steps.
  - Rate limit the throttle opening for the first part of travel if there is a cam or a turbo with
    abrupt torque. Rate limit closing less, or the engine runs on.
  - The throttle plate itself is a poor air meter at part opening. Many engines make most of the air
    with the first 15 to 25 percent of travel [assumed]. A table that maps pedal to load, not to
    angle, gives a consistent feel across gears and rpm.
  - On boost: pedal to boost target can be a map by rpm, so partial pedal gives partial boost. Use it
    to make the car drivable on low grip.
  - Traction and gear-based torque limits belong in torque-based strategies; see the ECU skill.
- Throttle follower or idle-up on the pedal: check that the closed-pedal position is learned and the
  idle controller is not fighting the plate stop.
- Safety: the throttle must close when the pedal signal or a sensor fails. Check the failsafe in
  [limits.md](limits.md) before testing a new map.

## What to check in a tune

| You see | Why it is wrong | Do |
| --- | --- | --- |
| One cranking value for all temperatures | Cold fuel evaporates less [assumed inference from src: sae-941931] | Add a cranking table by coolant temperature |
| After-start decay the same cold and warm | Film behaviour changes with temperature [src: sae-941931] | Make decay longer at low coolant temperature [src: hptuners-core-ase-decay] |
| Warm-up lambda still rich at warm target | A layer of enrichment is not ending | Log each layer; find which is active |
| Idle air output at a stop | No authority; the base is wrong | Correct base air before gains |
| Idle fuel noisy | Idle speed follows lambda | Fix VE, dead time and small pulses first |
| Large idle spark swings | The spark is doing the air's job | Fix air, then reduce spark range |
| Tip-in rich tail after a lean spike | Over-compensation | Reduce transient fuel or its time |
| Cold tip-in same as warm | X and tau change with temperature [src: sae-941931] | Add a temperature factor |
| Flex tune with one cold table | E85 needs more fuel than gasoline cold [src: honda-e85-cold-start] | Blend the cold tables by ethanol content |
| Decel cut exit equals entry rpm, with no other hysteresis | The engine can cycle on and off | Separate them, for example by a few hundred rpm [assumed] |
| No fuel ramp after the cut | Empty film gives lean return | Add a ramp or short enrichment |
| Alpha-N with no baro correction | Wrong at altitude | Add baro correction |
| Hot-IAT spark pull never recovers | IAT sensor heat soaked | Check sensor position and IAT filter |
| Pedal map linear on a high-torque engine | Too abrupt | Add a progressive map or rate limit |
