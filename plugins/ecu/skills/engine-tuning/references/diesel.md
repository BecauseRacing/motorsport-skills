# Engine tuning: diesel (compression ignition)

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Why spark-ignition habits mislead
- Fuel quantity, smoke limit and the lambda floor
- Quantity, duration and rail pressure
- Start of injection
- Pilot and post injection
- Torque limiters and cylinder pressure
- Exhaust gas temperature
- Turbo, VGT, overboost and altitude
- Injector balance
- Cold start and glow plugs
- Runaway
- Dual fuel
- Logging
- Order of work
- Emissions equipment is a legal limit
- What to check in a tune

Scope: common-rail and other electronically injected diesels, mostly turbocharged.
Gasoline direct injection is in [direct-injection.md](direct-injection.md).
Turbo hardware and boost control in general are in [forced-induction.md](forced-induction.md).
Rail pressure is gauge, in MPa (1 MPa = 10 bar = 145 psi). Boost is kPa absolute.
SOI is deg BTDC of the firing TDC; check the sign and reference in the ECU skill.

## Why spark-ignition habits mislead

| Spark-ignition habit | Diesel reality | Consequence |
| --- | --- | --- |
| Air sets torque; fuel follows to a lambda target | Torque is set by the fuel delivered [src: hpa-diesel-afr]. There is no throttle on the air in normal running | The "fuel table" is a torque table. More fuel is more torque until smoke, EGT or a limiter stops it |
| Aim near stoichiometric, richer at WOT | Diesel stoichiometric AFR is about 14.5:1, but the engine always runs lean of it, even at full power [src: hpa-diesel-afr]. Lambda ranges from about 1.0 to 10 or leaner [src: hpa-diesel-comparison] | There is no lambda target, only a lambda floor (smoke limit) |
| Richer is cooler and safer | Richer is hotter: more fuel per air raises EGT [src: hpa-diesel-afr, hpa-diesel-timing-egt] | Never add fuel to cool a diesel |
| Spark timing sets combustion phasing | Start of injection plus ignition delay sets it [src: hpa-diesel-injection-timing] | The SOI table plays the role of the spark table, but rail pressure and pulse length move phasing too |
| Knock means damage, retard spark | Diesel knock is the fast premixed burn after ignition delay; loudest at idle and light load [src: hpa-diesel-knock] | Noise is a pilot-injection and SOI question, not a sign of detonation damage |
| Exhaust temperature follows lambda closely | At the same rpm and boost, diesel EGT can range from about 300 to over 900 deg C with fuelling [src: hpa-diesel-boost-control] | Watch EGT directly; lambda alone does not protect the engine |
| Fixed boost target holds | More fuel raises exhaust energy, so boost rises with fuel when the turbo control is fixed [src: hpa-diesel-boost-control, hpa-diesel-boost-practical] | Fuel and boost must be iterated together |

## Fuel quantity, smoke limit and the lambda floor

OEM ECUs usually find the fuel quantity like this. Pedal and rpm give a demand,
often as torque. A chain of limits then caps it, and the lowest one wins. The caps
include a maximum torque map, a maximum quantity map and a smoke limit
[src: ecutek-mitsubishi-diesel]. Names and the order of the chain differ by ECU.
Check in the ECU skill.

**Smoke limiter.** It caps fuel by measured or calculated air mass and rpm, or by a
minimum calculated lambda. That lambda is calculated from air mass and fuel, not
read from a sensor [src: hpa-diesel-smoke-limit]. It mainly acts in transients
while the turbo spools. One OEM limiter stops limiting once full boost is reached
[src: ecutek-mitsubishi-diesel].

- A stock smoke limit can undo increases in the main fuel tables. Before adding fuel,
  log "requested" against "delivered" quantity. When the limiter acts, they
  differ [src: hpa-diesel-smoke-limit, hpa-diesel-smoke-practical].
- With EGR, the intake oxygen falls; on one marine engine from 21 % to 16 to 18 %.
  An air-mass smoke limit then lets the engine smoke even though the air-to-fuel
  ratio looks fine [src: dtu-marine-fuel-limiter-2018]. A limiter based on air mass is
  only right with the EGR state it was calibrated for.
- Wrong air mass data (MAF drift, boost leak, wrong sensor scaling) moves the smoke
  limit. Fix the sensor before the limit.

**Lambda floor by application** (exhaust lambda at full load):

| Application | Floor | Source and condition |
| --- | --- | --- |
| Diesel engines in general (university course) | Full-load AFR about 19, so lambda about 1.3 (calc with stoich 14.5) | [src: mit-2-61-diesel-combustion] |
| OEM passenger-car common rail (one Mitsubishi family) | About 1.3 at full load; visible black smoke below about 1.1; 1.6 to 1.9 at part throttle | [src: ecutek-mitsubishi-diesel] |
| Aftermarket road and towing tune | Keep leaner than about 1.1 to 1.2 at full power | [src: hpa-diesel-afr] |
| Dyno demonstration, 3.0 L turbo diesel | 1.3 to 1.1 gained power; about 1.1 "as rich as we would like" | [src: hpa-diesel-afr-power] |
| Large marine two-stroke with EGR (research limiter) | Limits held the oxygen-based equivalent of lambda at 1.1 | [src: dtu-marine-fuel-limiter-2018] |
| Heavy truck, industrial, generator | No source found. Expect more margin than a car because loads are sustained | [assumed]; confirm with OEM data |
| Competition (pulling, drag) | Runs richer with visible smoke for short periods | [assumed]; EGT and pistons are the real limit |

OEM full-load calibrations sit near 1.3 [src: ecutek-mitsubishi-diesel, mit-2-61-diesel-combustion]. Use about 1.2 as the floor for a road tune and 1.1 as the
edge of visible smoke [src: hpa-diesel-afr, ecutek-mitsubishi-diesel]. For sustained
load (towing, trucks, generators) stay near the OEM 1.3 unless EGT data on that engine
supports less [assumed]. Smoke, EGT and piston heat all grow as lambda falls.

## Quantity, duration and rail pressure

- Quantity is usually in mm³ per stroke or mg per stroke. Diesel is about 0.81 kg/L
  [src: mit-2-61-diesel-combustion] (0.82 to 0.85 is common [assumed]), so 1 mm³ is
  about 0.81 to 0.85 mg. Check which unit the ECU uses.
- The ECU converts quantity and rail pressure into an injector energising time
  through an injector map [src: ecutek-mitsubishi-diesel].
- Flow through the nozzle rises roughly with the square root of rail pressure minus
  cylinder pressure (orifice physics). Real injectors deviate. In a dyno test, halving
  rail pressure from 160 to 80 MPa lengthened the pulse from 0.75 to 1.17 ms for the
  same fuel mass. That is 1.56 times, not the 1.41 times the square root predicts
  [src: hpa-diesel-fuel-pressure-demo].
- **Longer pulses burn later.** At fixed SOI, a longer pulse delays the 50 % burn
  point, raising EGT and smoke [src: hpa-diesel-fuel-pressure]. Cutting the rail
  target by 50 MPa (from about 195 MPa) on a WOT pull cost about 8 % wheel power, from
  181.7 to 167.2 hp [src: hpa-diesel-fuel-pressure-demo].
- **Add quantity in the limit maps, not the duration map.** Scaling the energising
  time map hides the real quantity from the ECU. Fuel use reads wrong, and soot or
  regeneration models based on quantity can go wrong [src: ecutek-mitsubishi-diesel].

Rail pressure targets:

- Raise pressure mainly at high quantity and high rpm, up to what the system can
  sustain. Leave low-quantity areas near stock. There, short pulses at high pressure
  make the injector open unreliably [src: hpa-diesel-fuel-pressure].
- Keep a margin below the relief valve. Once it opens, flow must fall a lot before it
  closes [src: hpa-diesel-fuel-pressure], and rail pressure can stay low, around 40 MPa
  or less [src: hpa-diesel-fuel-system]. One OEM family ran 180 MPa maximum with
  relief near 200 MPa. Its tuning guide advises against targets above stock
  [src: ecutek-mitsubishi-diesel].
- Higher pressure can make the spray hit the piston bowl, causing soot and
  possibly piston cracking [src: hpa-diesel-fuel-pressure]. It also costs pump drive
  power, so the gain can be smaller than expected [src: hpa-diesel-fuel-pressure].
- In a log, rail pressure below target, with the pump or metering valve at its limit,
  means the pump has run out. Stop adding quantity there.

## Start of injection

- The main SOI is typically about 10 to 15 deg BTDC [src: hpa-diesel-injection-timing].
  It advances with rpm and with quantity; one engine used about 25 deg BTDC at 4000
  rpm [src: hpa-diesel-injection-timing, hpa-diesel-timing-torque].
- Aim the 50 % burn a little after TDC [src: hpa-diesel-injection-timing]. Find best
  torque at fixed quantity by sweeping SOI on a steady-state dyno. Too far advanced
  and torque falls [src: hpa-diesel-timing-torque].
- Time per degree is `166.7 / rpm` ms; at 4000 rpm the crank turns 24 deg per ms
  [src: hpa-diesel-injection-timing]. Ignition delay is roughly constant in time, so
  SOI must advance with rpm.
- More quantity or less rail pressure means a longer pulse. Re-check SOI after any
  quantity or pressure change [src: hpa-diesel-injection-timing].

| Move SOI | Cylinder pressure and noise | EGT | NOx | Soot |
| --- | --- | --- | --- | --- |
| Advance | Peak pressure higher and earlier; louder [assumed: direction] | Falls [src: hpa-diesel-timing-egt] | Rises [src: hpa-diesel-emissions] | Usually falls [src: hpa-diesel-emissions, ecutek-mitsubishi-diesel] |
| Retard | Lower peak pressure | Rises: 15 to 0 deg BTDC took EGT from about 560 to over 590 deg C in one test [src: hpa-diesel-timing-egt] | Falls [src: hpa-diesel-emissions] | Rises [src: hpa-diesel-emissions] |

- EGT and piston load move in opposite directions with SOI. Large pulses with very
  advanced timing can overheat the piston while EGT looks normal; retarded timing
  raises EGT but may be less hard on the piston [src: hpa-diesel-egt]. Low EGT after
  advancing does not mean safe; judge advance by torque gain, noise and, if possible,
  cylinder pressure.
- OEM SOI maps are part of the emissions calibration
  [src: epa-tampering-policy-2020]. On a road vehicle, advancing timing raises NOx
  and affects legality.

## Pilot and post injection

- Modern systems may inject four or more times per cycle: pilot(s), main, and post
  [src: hpa-diesel-pilot].
- **Pilot** injections warm the charge, shorten the main ignition delay and smooth
  the pressure rise. They are the main tool against diesel knock noise
  [src: hpa-diesel-pilot, hpa-diesel-knock]. They can add smoke
  [src: hpa-diesel-pilot]. In one idle demonstration, two pilots of about 1 mg at 18
  and 10 deg BTDC, with the main at TDC, made the engine audibly quieter
  [src: hpa-diesel-pilot-knock].
- OEMs develop pilot maps with cylinder pressure measurement. In the aftermarket,
  keep the factory pilot maps and change them only for a clear noise or smoke
  reason [src: hpa-diesel-pilot-knock].
- **Pilot quantity counts towards the total.** If you add main quantity, check that
  total quantity, smoke limit and torque limit include the pilots.
- **Post** injections serve emissions, mainly heating for DPF regeneration
  [src: hpa-diesel-emissions]. They are not a power tool. Do not repurpose them.

## Torque limiters and cylinder pressure

- OEM ECUs carry several maximum-torque maps. They switch between them by vehicle
  speed and conditions, and coolant, air temperature and atmospheric pressure reduce
  them further. Raise all of them together, or the active one will clamp the result
  [src: ecutek-mitsubishi-diesel].
- If the torque request grows past the axis of the quantity map, the extra request
  gets no extra fuel. Rescale the axis to cover the new request
  [src: ecutek-mitsubishi-diesel].
- Torque limiters also protect the clutch, gearbox, driveline and turbo. A launch
  limiter may cap rpm and fuel at low vehicle speed in first and reverse
  [src: ecutek-mitsubishi-diesel]. Ask what the driveline is rated for before raising them.
- **Peak cylinder pressure** is the structural limit; tuners rarely measure it.
  Classic heavy-duty diesel architecture was limited to about 200 bar (2900 psi)
  peak cylinder pressure [src: sae-2011-01-2232-250bar-head]. More quantity, more
  boost, advanced SOI and higher rail pressure all raise it. No sourced figure was
  found for light-duty engines. Without a pressure sensor, treat large increases in
  torque below peak-torque rpm as the riskiest change. Do not raise quantity,
  boost and advance together.

## Exhaust gas temperature

- **Where to measure.** Ideally 30 to 50 mm from the head flange per cylinder. With one
  sensor, put it in the collector before the turbine. After the turbine the reading can
  be 150 deg C or more lower, which is misleading [src: hpa-diesel-egt]. Measure
  before the turbo [src: ecutek-mitsubishi-diesel].
- **Ballpark limits**, measured before the turbine: about 650 to 750 deg C for
  sustained high load such as towing; 950 to 1050 deg C is seen briefly in drag racing,
  at a cost in life [src: hpa-diesel-egt]. Sustained readings of 800 to 900 deg C
  do occur [src: hpa-diesel-egt]; they are above the towing ballpark, so they need
  engine-specific evidence [assumed]. Turbine and manifold ratings
  come from the turbo maker; see [forced-induction.md](forced-induction.md) and
  [limits.md](limits.md).
- **What raises EGT:** more fuel. In one test, 47 to 87 mg took lambda from 1.7 to 1.07
  and EGT from about 425 to almost 650 deg C. Lower rail pressure and retarded SOI also
  raise it [src: hpa-diesel-timing-egt].
- EGT lags and needs time to settle [src: hpa-diesel-timing-egt]. A short pull
  under-reads what a long tow will reach. Judge sustained use from steady holds.
- EGT does not show piston temperature directly [src: hpa-diesel-egt]. Use it as a
  guide, together with lambda and SOI.
- **Over the limit:** lift, then reduce quantity until steady holds stay under it. Then
  look for the cause: low boost, a leak, late SOI, low rail pressure, hot intake air. Never
  add fuel or retard SOI to cool a diesel: both raise EGT [src: hpa-diesel-timing-egt].

## Turbo, VGT, overboost and altitude

- Many modern diesels use a variable-geometry turbine (VGT, also called VNT). Closed
  vanes act like a small turbine for response, and open vanes reduce back pressure at
  high rpm [src: hpa-diesel-boost-control].
- With fixed turbo control, more fuel raises boost. In one test, 47, 79 and 93 mg gave
  151, 200 and 220 kPa absolute [src: hpa-diesel-boost-practical]. After a fuel
  increase, expect overshoot and re-tune boost control.
- **Overboost** on a VGT: closed vanes plus a fuel increase build drive pressure and
  boost quickly. Sticky vanes (soot) make the response unpredictable [assumed]. Keep
  an overboost cut. Log boost target vs actual and vane position.
- **Vane position convention.** ECUs and actuators differ: 100 % can mean fully closed
  or fully open, and the command can be inverted against the measured position
  [assumed]. Confirm the direction in the ECU skill, or with a small command change
  at a safe operating point, before editing any vane table.
- **Altitude.** Pressure ratio is absolute outlet over absolute inlet pressure. The same
  12 psi gauge boost needs a higher ratio at altitude, here with 1 psi of inlet loss: 1.95 at sea level vs 2.14 at
  Denver (about 1500 m), in Garrett's example [src: garrett-turbo-tech-103]. An
  absolute target is worse: holding the sea-level 26.7 psia at Denver needs about
  2.34 (calc, same 1 psi inlet loss). A higher ratio at the same airflow means a higher
  turbo speed [assumed]. Neither an absolute nor a gauge target protects the turbo on
  its own; the target or the fuel must come down as atmospheric pressure falls. OEM
  ECUs reduce the desired torque with atmospheric pressure, among other inputs
  [src: ecutek-mitsubishi-diesel]. Keep those corrections, and any pressure-ratio or
  altitude boost limits, when raising boost. See [forced-induction.md](forced-induction.md).
- Fuel and boost interact both ways: richer gives more boost, and more boost gives
  leaner. Iterate fuel and boost in small steps [src: hpa-diesel-boost-control].

## Injector balance

- Many OEM ECUs learn a per-cylinder quantity correction from crank speed changes;
  in one OEM family this learns the small pilot quantities [src: ecutek-mitsubishi-diesel]. Log those corrections, or the balance rates, if
  the ECU exposes them.
- A cylinder that needs a large correction has a worn, leaking or coked injector, or a
  compression fault. Fix it before raising fuel. Its error grows with quantity, and
  it will smoke and run hot first.
- Individual-cylinder EGT probes show imbalance at load [src: hpa-diesel-timing-egt].
  So does a smoke puff at full load with a calculated lambda that looks safe.
- Replacing injectors needs the new injectors' trim or coding entered in the ECU
  [assumed]. Check in the ECU skill.

## Cold start and glow plugs

- Glow plugs heat the chamber for cold start. Fuel spray hits the hot tip to start
  combustion [src: hpa-diesel-glow-plugs]. Worn plugs show as hard cold starts and
  long cranking [src: hpa-diesel-glow-plugs].
- High-voltage plugs run straight from battery voltage and reach working temperature in
  about 5 to 7 s. Low-voltage plugs are fed through an electronic switch
  that regulates them, and heat in under 3 s [src: hidria-glow-plugs]. Do not feed
  low-voltage plugs full battery voltage continuously [assumed]: their controller
  regulates them with PWM [src: hidria-glow-plugs].
- Modern plugs reach about 1000 deg C in roughly 1.5 to 4 s [src: denso-glow-plugs].
  After-glow (post-heating) keeps them hot after start, around 90 s on some systems,
  to cut smoke and noise [src: denso-glow-plugs]. After-glow is emissions-relevant.
- Cold-start quantity, SOI and pilots are separate OEM maps. Diesel knock is worst cold
  and at idle [src: hpa-diesel-knock]. Leave cold maps alone unless cold start is the
  complaint. [driveability.md](driveability.md) is written for spark ignition; use only its
  method (one change per cold soak), not its numbers.

## Runaway

- A diesel can run on oil or vapour from outside the fuel system, so key-off and fuel
  cut may not stop it. Causes: failed turbo seals, crankcase blow-by and PCV routing,
  overfilled oil, leaking injectors or high-pressure fuel faults, flammable vapour in
  the intake air [src: bd-diesel-runaway].
- **People first.** Keep everyone out of line with the intake opening and the rotating
  parts [src: bd-diesel-runaway]. An over-revving engine can fail violently; if it cannot
  be stopped safely, clear the area and let it stop [assumed].
- **Stopping it means stopping its air** [src: bd-diesel-runaway], in this order:
  1. A positive air shutoff valve, if fitted.
  2. Only if safe and reachable: cover the intake with a rigid, non-flammable plate.
     Never hands, rags or loose plastic; they are sucked in and injure or damage.
     Do not feed rags or sand into the intake.
  3. A short CO2 burst into the intake, as a last resort, by trained hands. Not
     dry-powder.
  4. A manual vehicle can be stalled in a high gear with brakes on, only if that is safe
     for the occupant and nobody is near the vehicle.
- For dyno work on diesels, fit or plan a positive air shutoff and agree who
  operates it before the first pull [assumed].
- For tuning: high blow-by after a power increase, or oil in the intake tract, is a
  stop sign. Industrial and mining diesels in hazardous areas may legally need an air
  shutoff [assumed: depends on jurisdiction].

## Dual fuel

Diesel with natural gas (or propane) fumigated into the intake, the diesel acting as
the ignition source.

- Gas share at high load is limited by knock and pre-ignition, because of the high
  compression ratio. More gas often lowers the maximum load
  [src: asme-dual-fuel].
- At part load, gas burns incompletely, which raises methane and other emissions
  [src: asme-dual-fuel].
- Gas composition varies, from nearly 100 % to under 90 % methane, and knock
  resistance varies with it [src: asme-dual-fuel].
- Diesel-side smoke and quantity limits do not see the gas energy. EGT and peak
  pressure are the guards [assumed]. Treat dual-fuel kits as a separate engineering
  job with their own certification.

## Logging

Minimum channels for diesel work [assumed: use what the ECU exposes]:

- rpm, pedal, requested torque, and requested vs delivered quantity (to show which
  limiter is active)
- rail pressure target and actual; pump or metering valve command
- main SOI and pilot quantities and timing
- MAF or calculated air mass; boost target and actual (absolute); VGT position or command; EGR command
- wideband lambda in the exhaust, as the ECU's lambda is often calculated [src: hpa-diesel-smoke-limit]
- EGT before the turbine, per cylinder if possible [src: hpa-diesel-egt]
- intake air temperature, coolant, atmospheric pressure
- per-cylinder quantity corrections
- DPF soot load and differential pressure, if fitted

Sample at 10 Hz or faster for pressure and quantity; EGT is slow and lags. See
[log-analysis.md](log-analysis.md).

## Order of work

1. **Health first.** Check boost leaks, injector corrections, fuel filter and
   low-pressure supply, and the air mass reading against the expected value. Log the stock
   calibration at full load before any change.
2. **Map the limiter chain.** Find which limit is active at each point, from requested vs
   delivered quantity and the torque limits.
3. **Rail pressure at high quantity**, within the pump and relief margins
   [src: hpa-diesel-fuel-pressure].
4. **Quantity in small steps** (5 % [assumed]). Raise the active limits together:
   torque, quantity, smoke [src: ecutek-mitsubishi-diesel]. Watch lambda floor and EGT.
5. **SOI for best torque** at the new quantity, on a steady-state dyno, watching EGT
   and noise [src: hpa-diesel-timing-torque].
6. **Boost and VGT** to bring lambda back above the floor. Then iterate fuel and boost
   [src: hpa-diesel-boost-control].
7. **Protection:** overboost cut, EGT limits, altitude and temperature corrections
   kept or re-scaled. See [limits.md](limits.md).
8. **Transients and drivability:** smoke limit during spool, pedal map, part load.
9. **Sustained test:** a long hold or tow-like run to see the settled EGT.

One subject per change set; see [method.md](method.md).

## Emissions equipment is a legal limit

- EGR, DPF, SCR, oxidation catalysts and the OBD monitoring are emissions controls.
  So is the OEM fuelling and injection timing strategy. Changing any of them can be
  illegal tampering. A tune that alters fuel or timing can itself be a defeat device
  [src: epa-tampering-policy-2020]. Rules elsewhere are similar in effect [assumed];
  check the local rules.
- Treat these systems as fixed boundaries. Do not propose deleting, disabling,
  blanking or hiding them from OBD, and do not help to.
- What a tune must respect: SCR dosing and EGR rates as calibrated, DPF regeneration
  (late post injection) [src: hpa-diesel-emissions], and soot models fed with true
  quantity [src: ecutek-mitsubishi-diesel]. More fuel means more soot. Expect more
  frequent regenerations, and tell the owner.
- Smoke is part of emissions too. A tune that smokes visibly on a road vehicle fails
  the job.

## What to check in a tune

| What you see | Why it matters | What to do |
| --- | --- | --- |
| Main quantity raised but smoke or torque limits unchanged | Limits clamp it; no gain, or a gain only in some gears and conditions [src: ecutek-mitsubishi-diesel, hpa-diesel-smoke-limit] | Log requested vs delivered; raise the active limits together |
| Smoke limit raised so the calculated floor is below about 1.1 | Visible smoke, EGT and piston heat [src: ecutek-mitsubishi-diesel, hpa-diesel-afr] | Floor at about 1.2 for road use; more margin for sustained load |
| Injector energising-time map scaled up | Hidden fuel; wrong fuel use and soot models [src: ecutek-mitsubishi-diesel] | Revert; add quantity in the limit maps |
| Rail pressure target at or above the relief setting | Relief opens and pressure collapses [src: hpa-diesel-fuel-pressure, hpa-diesel-fuel-system] | Keep a margin below the relief; confirm hardware |
| Rail pressure raised in low-quantity cells | Unstable short pulses [src: hpa-diesel-fuel-pressure] | Revert low-quantity areas to stock |
| SOI advanced across the map with no dyno evidence | Higher cylinder pressure and NOx; possible piston damage with normal-looking EGT [src: hpa-diesel-egt, hpa-diesel-emissions] | Sweep SOI at fixed quantity; keep the OEM map off the high-load area |
| Quantity raised a lot at low rpm, near peak torque | Highest cylinder pressure and driveline load | Check driveline rating; step in small increments |
| EGT sensor after the turbine used for limits | Reads 150 deg C or more low [src: hpa-diesel-egt] | Move before the turbine, or offset the limit with evidence |
| Atmospheric-pressure corrections or altitude boost limits removed or raised | Higher pressure ratio and turbo overspeed at altitude, worst with absolute targets [src: garrett-turbo-tech-103] | Keep the corrections; check the pressure ratio at the highest altitude the vehicle will see |
| No overboost cut on a VGT engine | Vane sticking or fuel increase overshoots boost [assumed] | Add or keep an overboost cut and a vane fault response |
| One cylinder with a large balance correction | Injector or compression fault; it will smoke and run hot first | Fix the hardware before adding fuel |
| Pilot quantities removed for power | Louder, rougher, and higher pressure rise rate [src: hpa-diesel-pilot, hpa-diesel-knock] | Restore the factory pilot maps |
| EGR, DPF, SCR or OBD monitors disabled on a road vehicle | Illegal tampering [src: epa-tampering-policy-2020] | Do not proceed; restore them |
| Post-injection or regeneration maps edited | Breaks DPF regeneration [src: hpa-diesel-emissions] | Leave the emissions maps stock |
