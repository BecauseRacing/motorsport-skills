# Engine tuning: forced induction

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Airflow and pressure ratio maths
- Reading a compressor map from a log
- How the approach differs by boost device
- Order of work
- Lambda and spark as boost rises
- Back pressure, residuals and knock
- Exhaust gas temperature
- Surge and overspeed in logs
- Boost creep, spike and taper
- Charge temperature
- Sensors, injectors and fuel pressure
- Anti-lag and launch
- Low-speed high-load traps
- What to check in a tune

Turbochargers, positive-displacement and centrifugal superchargers, and compound turbos. Lambda targets
by region are in [fuelling.md](fuelling.md), MBT and knock in [ignition.md](ignition.md), protection
thresholds in [limits.md](limits.md), nitrous and water/methanol in [power-adders.md](power-adders.md),
fuel properties in [fuels.md](fuels.md). Pressures are kPa absolute unless marked gauge.

## Airflow and pressure ratio maths

Pressure ratio (PR) is compressor outlet over compressor inlet, both absolute [src: garrett-tt103-expert].

```
P1 = barometric - inlet depression            (air filter and inlet pipe loss)
P2 = MAP + charge-side loss                   (intercooler, pipes, throttle)
PR = P2 / P1
```

- Inlet depression: about 1 psi (7 kPa) is a typical figure, more on restrictive inlets
  [src: garrett-tt103-expert].
- Charge-side loss: 1 psi (7 kPa) or less on a good system, 4 psi (28 kPa) or more on restrictive OEM parts
  pushed past stock flow [src: garrett-tt103-expert]. Measure it if you can: one pressure sensor before
  the intercooler and MAP after the throttle.
- Altitude: use the real barometric pressure. Garrett's example: the same 12 psi gauge boost is PR 1.82 at
  sea level with no losses and PR 2.14 at 5000 ft (12.4 psia) with a 1 psi inlet loss
  [src: garrett-tt103-expert].

Worked example (numbers [assumed] except the method): target MAP 200 kPa, 14 kPa charge-side loss, 7 kPa
inlet loss.

| Place | Baro (kPa) | P1 | P2 | PR |
| --- | --- | --- | --- | --- |
| Sea level | 101.3 | 94.3 | 214 | 2.27 |
| Denver, about 1500 m (Garrett's 12.4 psia) | 85.5 | 78.5 | 214 | 2.73 |

The same MAP needs 20 % more pressure ratio at altitude, so the turbo spins faster and the charge is hotter.
A boost target in gauge pressure (MAP minus baro) gives less MAP, and less power, at altitude; an absolute
target holds MAP but drives the higher PR. Know which one the ECU controls (check in the ECU skill).

**Compressor outlet temperature.** Ideal rise is T1 x (PR^0.286 - 1), with T in kelvin; divide the rise by
compressor efficiency to get the real rise [src: nasa-compressor-thermo]. Example: 25 deg C inlet, 70 %
efficiency: PR 2.27 gives about 137 deg C, PR 2.73 gives about 166 deg C (calculated). The intercooler must
remove that. Garrett gives typical manifold temperatures of 100 to 130 deg F (38 to 54 deg C) intercooled
and 175 to 300 deg F (79 to 149 deg C) without an intercooler [src: garrett-tt103-expert].

**Mass airflow.** For a four-stroke, from speed-density terms (ideal gas law):

```
air (kg/s) = MAP(Pa) x displacement(m3) x VE x rpm / 120 / (287 x charge temp(K))
lb/min = kg/s x 132.3
```

Example [assumed numbers]: 2.0 L, 7000 rpm, 220 kPa, 45 deg C charge, VE 0.95 gives 0.267 kg/s, 35 lb/min.
Garrett's rough rule: a turbocharged gasoline engine makes 9.5 to 10.5 flywheel hp per lb/min
[src: garrett-tt103-expert]. Peak VE is typically 95 to 99 % for modern four-valve heads and 88 to 95 % for
two-valve [src: garrett-tt103-expert].

Cross-check VE with fuel: air mass = fuel mass flow x measured lambda x stoichiometric AFR of the fuel. If
the two disagree by more than a few percent, the injector data, fuel pressure or VE table is wrong, not the
turbo.

## Reading a compressor map from a log

Maps plot **corrected** flow: actual flow x sqrt(T1/Tref) / (P1/Pref) [src: wiki-compressor-map]. The
reference values differ between makers; read them from the map label. With ISA sea-level reference
(288 K, 101.3 kPa) and 25 deg C at the compressor inlet, the 35 lb/min example above is about 39 lb/min
corrected at sea level (P1 94.3 kPa) and about 46 lb/min at 85.5 kPa baro (P1 78.5 kPa) (calculated). A map
with a warmer or lower-pressure reference gives a smaller corrected number for the same air, by several
percent, so never mix references. Use T1 and P1 at the compressor inlet, not charge temperature or baro.
Altitude moves the point right and up at once.

Steps:

1. Pick steady full-load points from a pull: rpm, MAP, charge temperature, baro, and inlet temperature
   before the compressor if logged. One point per 500 to 1000 rpm is enough.
2. Compute mass flow (MAF before the turbo is best; otherwise speed density or the fuel cross-check), then
   corrected flow and PR.
3. Plot the line. Read efficiency islands, distance from the surge line on the left and from the choke
   region on the right.

| Where the line sits | Meaning | Action to propose |
| --- | --- | --- |
| Left of or touching the surge line at low rpm | Surge under load, which can mean a compressor too large [src: garrett-tt103-expert], or boost asked for too early [assumed] | Lower boost target at low rpm; do not chase it with spark |
| Right edge, speed lines bunched | Choke region. Garrett defines it near 58 % efficiency; turbo speed rises fast and overspeed is likely [src: garrett-tt103-expert] | Lower boost at high rpm or at altitude, or a larger compressor |
| Low-efficiency island at peak power | Hot charge, more knock, VE drops | Expect a rich-target need and spark retard; the turbo is the limit |
| Through the centre islands | Good match | Boost is limited by fuel, knock or parts, not the compressor |

Turbine maps exist but are rarely needed for tuning. Ported-shroud compressors move the surge line left at a
small efficiency cost [src: garrett-tt103-expert].

## How the approach differs by boost device

| Device | Boost shape | What changes in tuning |
| --- | --- | --- |
| Turbo, wastegated | Rises with exhaust energy, then held by wastegate; boost varies with rpm, gear, load, temperature | Many boost set points; boost control is a tuning job of its own; spool and transient boost matter |
| Roots or twin-screw (positive displacement) | Boost from near idle, fairly flat with rpm; multiplies the NA torque curve [src: hpa-supercharger-select] | Usually one boost curve set by pulley ratio [src: hpa-turbo-webinar]; full boost at low rpm (see traps); often water-to-air intercooler under the blower [src: hpa-supercharger-select] |
| Centrifugal supercharger | Little boost at low rpm, rises with rpm [src: hpa-supercharger-select] | One curve; peak boost and charge heat at the limiter, so check the top rpm cells hardest; over-rev raises boost [assumed] |
| Compound (two turbos in series) | Small high-pressure turbo gives response, large low-pressure turbo feeds it at high rpm [src: garrett-compound] | Total PR = PR(low stage) x PR(high stage); one or two wastegates [src: garrett-compound]; plot each stage on its own map |
| Turbo on an engine built with high NA compression | Same as turbo, less knock margin | Lower boost, more octane, cooler charge |

Notes:

- Centrifugal superchargers are generally more efficient than Roots at higher boost; twin-screw sits
  between [src: hpa-supercharger-select]. So the same boost gives a hotter charge on a Roots blower.
- Supercharger boost is fixed by drive speed, which simplifies tuning to one set point
  [src: hpa-turbo-webinar]. A blower bypass valve and belt slip both change boost; log MAP against rpm on
  every pull.
- Compound: Garrett's per-stage PR uses the low-pressure stage outlet as the high-pressure stage inlet
  [src: garrett-compound]. Both stages need charge-temperature logging after each cooler.
- High compression plus boost: compression and boost trade against each other, and the balance depends on
  the fuel. If the engine knocks before it reaches peak torque, it has too much compression or boost, too
  little octane, or too hot a charge [src: hpa-forum-cr-boost]. Start at low boost, find the knock limit
  at each step, and stop where torque per kPa falls away (next section).

## Order of work

The method, step sizes and stop rules are in [method.md](method.md). The boost-specific order:

1. **Protection first.** Set an overboost cut before the first boosted run. One practitioner sets it about
   2 psi (14 kPa) above the highest boost planned and removes any cut delay, because boost changes a lot in
   0.5 s [src: hpa-boost-control-webinar]. The same practitioner finds a spark cut alone the hardest on
   valve trains. Choose the kind of cut with [limits.md](limits.md).
2. **Minimum boost.** Start on the lowest boost the system can make: solenoid unplugged or duty zero
   [src: hpa-turbo-webinar]. That gives spring pressure only when the plumbing makes zero duty mean
   "gate opens at spring pressure". A wrongly plumbed system gives maximum boost instead, and the boost
   cut must catch it [src: hpa-turbo-webinar]. Prove the direction on the first low-load run before
   trusting the control system.
3. **Wastegate spring only.** Do a pull with no electronic control. Look at the shape: flat is good; falling
   at high rpm is common on factory turbos; boost rising with rpm means the wastegate is too small or badly
   placed, and no ECU setting can fix that [src: hpa-turbo-webinar, hpa-boost-control-webinar].
4. **Fuel and spark at spring pressure.** Tune vacuum and low boost cells steady state, then full-load
   ramps at spring boost. Start rich and retarded, then creep up [src: hpa-turbo-webinar].
5. **Open-loop boost (base duty).** Build the duty table on ramp runs until boost is within about 0.5 psi
   (3.5 kPa) of target, with closed-loop gains at zero [src: hpa-boost-control-webinar]. Little or no change
   is seen between 0 and about 10 % duty on that system [src: hpa-boost-control-webinar].
6. **Closed loop.** Add proportional, then integral gain; overshoot and oscillation mean proportional gain
   is too high; derivative acts as a brake [src: hpa-boost-control-webinar]. The less the controller has
   to correct, the better: closed loop trims a good base table, it does not replace it.
7. **Raise boost in steps.** About 20 kPa per step, matching the table rows. At each step: log, correct
   fuel, find the spark limit, extrapolate one row ahead conservatively, then step again
   [src: hpa-turbo-webinar].
8. **Road check.** A ruler-flat dyno curve can still overboost on the road during gear changes and part
   throttle; test under real conditions [src: hpa-boost-control-webinar].

Wastegate mechanics that explain odd results [src: adaptronic-open-loop-boost]:

- Exhaust pressure pushes the wastegate valve open. On internally gated turbos this limits maximum boost and
  makes boost fall at high rpm at a fixed duty.
- A single 3-port solenoid on a single-port actuator controls up to about twice spring pressure. Dome or
  4-port control holds more, until exhaust pressure exceeds spring plus boost.
- Take the actuator reference from the compressor outlet, not the manifold. A manifold reference keeps the
  gate shut at part throttle, the turbo overspeeds, and boost spikes when the throttle opens.
- Duty direction depends on plumbing. With a 3-port bleed on the lower (opening) port, more duty vents
  more of the actuator signal, so more duty means more boost: on a 10 psi spring, 25 % duty gives about
  13 psi in Adaptronic's example. On an external gate the lower port opens the gate and the dome closes
  it, so pressure fed to the dome raises boost. A 4-port valve behaves like two 3-port valves
  [src: adaptronic-open-loop-boost]. On dome plumbing or a reversed valve, zero duty can mean full
  boost [assumed]. Electronic wastegate actuators use position, not duty; check in the ECU skill.
- Solenoids typically run near 30 Hz on that system. Check frequency and plumbing in the ECU skill and the
  solenoid maker's data.

## Lambda and spark as boost rises

**Lambda.** Richer as boost rises, to control combustion and exhaust temperature
[src: hpa-turbo-webinar].

| Condition | Starting lambda | Source and limits |
| --- | --- | --- |
| NA engine, full load, pump fuel, for comparison | 0.88 to 0.92; another practitioner starts at 0.90, see [naturally-aspirated.md](naturally-aspirated.md) | [src: hpa-turbo-webinar] |
| Turbo, about 1 bar (15 psi) boost, pump fuel | 0.78 to 0.82 | [src: hpa-turbo-webinar] |
| Most boosted engines at high boost | 0.78 to 0.80 | [src: hpa-pst-afr]; richer again at higher boost |
| Rich limit | Power falls and rich misfire can appear if pushed further | [src: hpa-turbo-webinar] |

- These are pump-gasoline starting points, not answers. Ethanol and race fuels differ; see
  [fuels.md](fuels.md). The dyno and knock data decide.
- Downsized turbo engines need fuel enrichment at high speed and load to limit turbine inlet temperature
  [src: sae-2017-24-0062]. So high-rpm full-load cells often need to be richer than mid-rpm cells at the
  same boost.
- Blend the target smoothly from lambda 1 at the vacuum-to-boost transition into boost. Part-throttle cells
  just above 100 kPa are driven often on the road and deserve accurate tuning [src: hpa-turbo-webinar].

**Spark.** The trend continues from NA: more charge, faster burn, less advance. Boosted pump-fuel engines
are usually knock-limited before MBT, so the limit is knock minus a safety margin [src: hpa-turbo-webinar].

- On one pump-fuel engine the MBT found on the dyno fell about 2 deg per 20 kPa between 40 and 80 kPa.
  The presenter expects the step to grow on boost (3 deg per 20 kPa from about 140 kPa, more above) as
  charge heat rises, and took a 4 deg step instead of 2 when extrapolating from 80 to 100 kPa
  [src: hpa-turbo-ignition-webinar]. Use that as a shape to extrapolate one row ahead, not as numbers for
  another engine.
- Pull extra spark in the rows above the highest boost you expect, so a mechanical overboost lands in
  retarded cells [src: hpa-turbo-webinar].
- Diminishing returns: when each extra step of boost needs so much retard that power barely rises, stop.
  More boost there adds heat and load for no gain [src: hpa-turbo-webinar].
- Retarded spark raises exhaust energy; very retarded base maps can cause boost creep that goes away as
  timing is optimised [src: hpa-turbo-webinar]. Do not tune spark by watching boost react
  [src: hpa-turbo-ignition-webinar].

## Back pressure, residuals and knock

- Exhaust manifold pressure (EMAP) on factory turbos is often about double boost, sometimes more
  [src: hpa-emap, hpa-turbo-webinar]. Drag engines can run EMAP below boost, at the cost of a later boost
  threshold [src: hpa-emap].
- The turbine restriction raises pressure at the exhaust ports, worsens scavenging and raises residual gas,
  which raises knock tendency [src: sae-2015-01-1278]. In one study, cutting residual fraction by 15 %
  allowed up to 5 crank degrees more spark at the same knock intensity [src: sae-2000-01-2840].
- Pre-ignition and super-knock counts rose with exhaust back pressure in a turbocharged engine
  [src: sae-2019-01-0255].
- VE: on boost the fuel (VE) table climbs, plateaus, then noses over once the turbo is pushed past its
  efficient range [src: hpa-turbo-webinar]. A falling VE row at high boost is a turbo or exhaust limit,
  not a fault in the table.
- With throttle-position load (ITB turbo), lambda drifts richer than target as EMAP gets excessive; a
  compensation table is needed [src: hpa-turbo-webinar].
- Cam overlap: EMAP relative to boost decides how much overlap the engine tolerates [src: hpa-emap]; with
  EMAP above boost, overlap pushes exhaust back into the intake [assumed]. Cam tuning detail: [naturally-aspirated.md](naturally-aspirated.md).
- Measuring EMAP: the sensor cannot sit on the manifold; use a length of copper tube, looped if short of
  space, to cool the gas [src: hpa-emap].

## Exhaust gas temperature

EGT is a trend and protection signal, not a mixture gauge. Retarded spark raises it
[src: hpa-turbo-webinar]; richer mixture and water injection lower turbine inlet temperature
[src: sae-2017-24-0062, sae-2017-01-0660].

| Probe position | Reads | Use |
| --- | --- | --- |
| Each runner near the port | Highest, per cylinder | Cylinder-to-cylinder balance; compare only probes fitted at equal distance |
| Collector or turbine inlet | Mixed gas, the turbine's exposure | Compare with the turbo maker's temperature rating |
| After the turbine | Lower; drops as the turbine extracts work | Trend only; do not compare to turbine limits |

- Probe size and type change the reading. In one study, different thermocouple sizes in the same exhaust
  differed by up to about 80 K in time-averaged value [src: sae-2018-01-1765]. Absolute numbers from
  different setups are not comparable.
- Thick probes lag by seconds [assumed]. A short pull may end before the reading settles; judge steady
  state or the trend across repeated runs.
- Material ratings are not operating limits. Garrett rates some stainless turbine housings and its Mar-M
  turbine wheel up to 1050 deg C [src: garrett-g35-sheet, garrett-turbine-housings]. That is the gas
  temperature at the turbine inlet the parts tolerate, not a target. Other housings and manifolds may be
  rated lower [assumed]; use the data for the parts fitted.
- An operating limit with margin: in a SwRI and US EPA study of a 1.6 L turbo GDI engine, the calibration
  enriched at peak power to hold pre-turbine temperature below 950 deg C; lambda 0.73 was judged near
  the limit of acceptable production enrichment [src: swri-epa-2018-01-0161]. That figure is from a
  simulation of one engine and turbine, measured before the turbine. Exhaust valves, manifolds and
  catalysts have their own limits: [limits.md](limits.md).
- A rising EGT with unchanged lambda and spark points to more boost, hotter charge or more back pressure.
  A single cylinder hotter than the rest points to its fuel (injector, distribution) or spark.

## Surge and overspeed in logs

**Surge** [src: garrett-tt103-expert]: boost from mild flutter to wild oscillation, and a barking
compressor. Under load it can mean the compressor is too large; boost asked for too early is another
cause [assumed]. On lift-off it happens because flow drops while the turbo still spins; a blow-off or
recirculating bypass valve fixes it.

| Log sign | Likely cause |
| --- | --- |
| MAP oscillates by several kPa at a few Hz at low rpm, full load [assumed] | Load surge; lower low-rpm boost target |
| Pressure before the throttle oscillates just after a lift, while MAP falls [assumed] | Lift-off surge or bypass valve not opening; MAP after a closed throttle cannot show it |
| Oscillation that changes with PID gains | Controller hunting, not surge. Fix gains first |

**Overspeed.** Past the choke line, turbo speed rises fast for little extra flow [src: garrett-tt103-expert].
Risk grows with altitude, high PR and a small compressor at high rpm. A speed sensor in the compressor
housing is the direct check; compare to the maker's rated speed for that model [src: garrett-g-smart].
Without one, compute PR and corrected flow at the worst altitude the car will see.

## Boost creep, spike and taper

| Shape | First check | Fix belongs to |
| --- | --- | --- |
| Creep: boost keeps rising with rpm on spring only | Wastegate size and placement [src: hpa-turbo-webinar]; very retarded spark [src: hpa-turbo-webinar] | Mechanical; spark if it is the cause |
| Spike: overshoot at spool or gear change | Base duty too high in the spool region [assumed]; P gain too high [src: hpa-boost-control-webinar]; manifold-referenced actuator [src: adaptronic-open-loop-boost] | Base duty first, then gains |
| Taper: boost falls at high rpm at fixed duty | Exhaust pressure forcing the gate open on a small turbine [src: hpa-turbo-webinar, adaptronic-open-loop-boost] | More duty at high rpm, stronger actuator; may not be fixable |
| Boost differs day to day | Air temperature [src: adaptronic-open-loop-boost]; baro [assumed] | Closed loop or temperature trim |
| Boost low on one bank of a twin system | Leak, actuator, or solenoid line on that side [assumed] | Mechanical |

Taper is often normal on factory turbos and may be partly fixed electronically [src: hpa-boost-control-webinar].
Creep from a small wastegate is not fixable in the ECU [src: hpa-turbo-webinar]. Say so rather than
propose duty changes.

## Charge temperature

- Speed-density fuelling needs the charge temperature in the cylinder, which lies between the air sensor
  and coolant temperature. One ECU maker's starting weights for coolant (heat soak) are about 70 % at idle
  and 20 % on boost at higher rpm [src: adaptronic-temp-comp].
- Diagnose the weighting with coolant temperature steady: mixture richer as air temperature rises means
  the air sensor is weighted too little; leaner means too much [src: adaptronic-temp-comp]. Which way to
  move the table depends on whether it weights coolant or air; the source's own wording is ambiguous, so
  reason from the direction of the error.
- On the dyno, intercoolers heat-soak because the fan cannot match road airflow. Tune under realistic
  temperatures; one practitioner cools the intercooler with water spray between ramp runs to keep runs
  repeatable [src: hpa-turbo-webinar].
- Spark: pre-ignition counts rose with intake temperature, and super-knock tracked intake temperature in
  one study [src: sae-2019-01-0255]. Retard spark with charge temperature on boost; size the table from
  knock data taken at the hottest charge the car will see.
- Sensor position: after the intercooler, close to the throttle or in the plenum; a sensor before the
  intercooler reads compressor outlet, not charge [assumed].

## Sensors, injectors and fuel pressure

- **MAP sensor range.** The sensor must read above the boost cut plus any spike. A saturated sensor reports
  a flat load while real load rises: fuel and spark stay at the last row and the overboost cut never sees
  the event [assumed]. Check the sensor part and the ECU calibration in the ECU skill.
- **Baro.** Needed for gauge-pressure boost targets and for altitude. Know whether the ECU reads a separate
  sensor or samples MAP at key-on [assumed].
- **Injector headroom.** Injector time grows with the boost the engine makes. Check duty at peak power with
  the richest target, hottest fuel and lowest voltage, and leave margin for overboost [assumed]. Sizing and
  dead time: [fuelling.md](fuelling.md).
- **Fuel pressure.** Injectors flow according to the pressure difference across them. A 1:1
  boost-referenced regulator keeps that difference constant, so rail pressure rises with boost
  [src: prw-fuel-pressure-1]. The pump must deliver base plus boost: 43.5 psi base at 15 psi boost is
  58.5 psi; 72 psi base at 30 psi boost is 102 psi, a very different load for the pump
  [src: prw-fuel-pressure-2].
- **Log fuel pressure** (or differential pressure) on every boosted pull. A differential that falls at peak
  power means the pump or wiring has run out, and every cell above that point is leaner than the table says
  [assumed]. Without a referenced regulator the ECU must correct for the falling differential; check in
  the ECU skill.
- Other useful channels: pre-intercooler pressure and temperature, EMAP, turbo speed, wastegate duty,
  boost target, knock per cylinder.

## Anti-lag and launch

Anti-lag keeps the turbo spinning off throttle by retarding spark far after TDC (typically 35 to 45 deg
ATDC on the throttle-bypass type), adding fuel and opening an air bypass, so combustion continues into the exhaust manifold
[src: wiki-anti-lag]. It puts the engine and turbo under extreme heat and pressure pulses
[src: wiki-anti-lag].

- Risks: turbine wheel and manifold damage and afterfires [src: wiki-anti-lag]; burnt exhaust valves and
  cracked catalysts [assumed]. Not legal on road cars in most places; do not propose it
  for road use.
- Limit the time anti-lag can stay active, the EGT it may reach and the coolant temperature it runs at;
  arm it only with a deliberate switch [assumed]. Check the strategy in the ECU skill.
- Launch control on a turbo engine uses the same retard to build boost. The same heat risks apply, at
  lower intensity [assumed].
- Large nitrous shots used to spool a big turbo on a small engine can push the compressor into surge
  [src: hpa-nitrous-webinar]. See [power-adders.md](power-adders.md).

## Low-speed high-load traps

- **Low-speed pre-ignition.** Boosted direct-injection engines can pre-ignite at low speed and high load,
  typically below 2500 rpm in the zone where scavenging was used to raise torque, giving super-knock far
  stronger than spark knock [src: sae-2015-01-0758].
  Spark retard does not stop it, because it starts before the spark [assumed]. Limit boost or torque at low rpm; details in
  [ignition.md](ignition.md) and [direct-injection.md](direct-injection.md).
- **Positive-displacement blowers** make boost from near idle [src: hpa-supercharger-select]. The engine
  sees full cylinder pressure at speeds where knock and pre-ignition are most likely [assumed]. Tune and log the
  lowest rpm full-load cells as carefully as peak power.
- **Lugging in a high gear.** Long time at low rpm and high boost heats the charge and end gas. Lower boost
  targets below the torque-peak rpm, or by gear, are the usual protection [assumed].
- **Cells never visited on the dyno.** A big turbo that spools late on the dyno may spool early on a hill
  or in a high gear. Fill low-rpm boost cells with safe fuel and spark, not with extrapolated optimism
  [assumed].
- **Back pressure at low rpm** with a small turbine raises residuals and knock (see above).

## What to check in a tune

| What you see | Why it is wrong | What to do |
| --- | --- | --- |
| No overboost cut, or cut far above max target | One hose off can destroy the engine | Propose a cut about 14 kPa above the highest target [src: hpa-boost-control-webinar] |
| Spark rows above max boost as advanced as the max-boost row | Overboost lands in unsafe spark | Pull extra spark in those rows [src: hpa-turbo-webinar] |
| Lambda target on boost leaner than about 0.82 on pump gasoline | Outside common starting ranges | Ask for fuel, knock and EGT evidence; otherwise richen [src: hpa-turbo-webinar, hpa-pst-afr] |
| VE or fuel row on boost copied flat from 100 kPa | Real VE changes on boost | Check logs for lambda error on boost |
| Closed-loop boost with an empty or flat base duty table | Controller does all the work, overshoot likely | Build base duty first [src: hpa-boost-control-webinar] |
| MAP sensor range at or below boost cut | Overboost invisible | Fit a higher-range sensor |
| No fuel pressure channel on a boosted car | Cannot prove the fuel system keeps up | Add fuel pressure logging |
| Charge temperature trim flat on boost | No protection on hot days | Add spark retard with charge temperature, based on knock data |
| Boost target table in gauge pressure with no baro source | Wrong at altitude | Check what the ECU uses for baro |
| Full boost allowed at the lowest rpm on a DI engine | LSPI risk | Limit low-rpm torque [src: sae-2015-01-0758] |
| Anti-lag or launch enabled with no time or EGT limit | Turbo and valve damage | Add limits, or disable for road use |
