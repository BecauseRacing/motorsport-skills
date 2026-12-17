# Engine tuning: gasoline direct injection

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- What changes against port injection
- Injection window: time per degree and pulse width
- Fuel system: pumps, rail pressure and running out
- Start of injection and split injection
- Knock and compression advantage
- LSPI and super-knock
- Ethanol on a DI fuel system
- Adding port injection
- Torque-model OEM ECUs
- Injector drivers
- Deposits
- What to check in a tune

Scope: spark-ignition engines with injectors in the cylinder. Diesel is in
[diesel.md](diesel.md). VE, lambda targets and injector data in general are in
[fuelling.md](fuelling.md); spark and knock in [ignition.md](ignition.md).
Rail and pump pressures here are gauge, in bar (10 bar = 1 MPa = 145 psi). Injection
angles are deg BTDC of the firing TDC. Some ECUs and papers count from the
gas-exchange TDC (360 deg apart), after TDC, or as end of injection. Check the
reference in the ECU skill before comparing numbers.

## What changes against port injection

| Port injection | Direct injection | Consequence for the tuner |
| --- | --- | --- |
| Fixed rail pressure, about 3 to 4 bar [assumed] | Rail pressure varies by a factor of about 25 from cranking to WOT [src: link-di-information-needed]; high-pressure circuit about 40 to 350 bar [src: bosch-gdi-repair] | Injector flow, dead time and minimum pulse change with pressure. A small error at low pressure becomes a large one at high pressure [src: link-di-information-needed] |
| Injection timing matters little | Short window inside the intake and compression strokes [src: link-di-information-needed] | Pulse width can run out of crank angle before it runs out of duty cycle |
| Fuel cools the port | Fuel evaporates in the cylinder and cools the charge [src: kasseris-mit-charge-cooling-2011] | Higher knock limit; spark and boost limits differ from a port engine |
| Fuel washes the intake valve | Fuel never touches the intake valve | Intake valve deposits build up (see Deposits) |
| Battery voltage driver | High-voltage peak-and-hold driver, about 65 V boost [src: link-di-driver4-spec] | Needs a DI-capable ECU or driver and injector current profile |
| Fuel pump is electric | Cam-driven high-pressure pump fed by an electric low-pressure pump [src: bosch-gdi-system] | Pump flow per cycle is fixed by its cam. More fuel needs a different pump or port injectors |

Link estimates DI fuel tuning can take three times as long as port fuel tuning,
and that an unsupported DI engine can need several hundred hours of extra work
before tuning starts [src: link-di-information-needed, link-di-thinking]. Before
any change, ask what the ECU knows about the injectors and the pump. A standalone
ECU needs, per component: injector current profile, injector flow and dead
time at several pressures, pump type (normally open, normally closed or PWM),
pump cam lobe profile and pump dead time [src: link-di-information-needed]. Most
aftermarket ECUs cannot drive piezo injectors [src: link-di-thinking].

## Injection window: time per degree and pulse width

Time for one crank degree: `t_deg (ms) = 1000 / (6 × rpm) = 166.7 / rpm`.
Window in ms: `window_deg × 166.7 / rpm`.

The usable window for a homogeneous charge sits in the intake stroke and the
early compression stroke. Injection earlier than about 310 to 330 deg BTDC
(firing) wets the piston top, and injection starting later than about 260 deg BTDC
leaves less time to mix [src: chalmers-pn-piston-cooling-2027]. These figures come from
one research engine. The usable window on a given engine depends on its injector
position, spray and piston shape. Find it from the OEM table, not from these numbers.

| rpm | 1 deg (ms) | 150 deg window (ms) | 120 deg window (ms) | Port injection, 720 deg (ms) |
| --- | --- | --- | --- | --- |
| 1000 | 0.167 | 25.0 | 20.0 | 120 |
| 2000 | 0.083 | 12.5 | 10.0 | 60 |
| 4000 | 0.042 | 6.25 | 5.0 | 30 |
| 6000 | 0.028 | 4.17 | 3.33 | 20 |
| 7000 | 0.024 | 3.57 | 2.86 | 17.1 |

The window widths are [assumed] examples; the arithmetic is exact.

Rules:

- **Compare the needed pulse width with the window, not with 100 % duty.** Needed
  pulse = dead time at this pressure and voltage + fuel mass / flow at this pressure.
  If it is longer than the window, the end of injection moves late. That brings
  more soot and wall wetting, and on most ECUs a lean or unstable cylinder.
- **Flow rises with the square root of the pressure drop across the nozzle.** The
  pressure drop is rail pressure minus cylinder pressure. The orifice relation is
  physics, but real injectors deviate from it. Use measured flow data at each
  pressure. Example: 200 to 350 bar rail gives sqrt(350/200) = 1.32 times the flow,
  so the open time for the same mass falls by about 24 %.
- **Late injection in the compression stroke sees cylinder pressure.** Cylinder
  pressure rises as the piston climbs, more so with boost, so the effective pressure
  drop falls. Flow data measured into atmosphere then over-predicts the delivered
  mass. This matters most for late split pulses.
- **At high rpm and load, raise the pressure first, then extend the window.** If
  neither is possible, the fuel system is the limit. Add port injection or reduce
  the target.

## Fuel system: pumps, rail pressure and running out

Layout: an electric low-pressure pump feeds the cam-driven high-pressure pump.
Bosch gives up to 6 bar supply [src: bosch-gdi-system], about 4 bar in a typical
circuit [src: bosch-gdi-repair], and 2 to 9 bar for one motorsport pump
[src: bosch-motorsport-hdp5-evo4]. Current Bosch pumps reach 250 or 350 bar.
Delivery is up to 1.2 or 1.3 cm³ per pump camshaft revolution [src: bosch-hdp-high-pressure-pump].
Flow also depends on the cam lobe profile [src: bosch-motorsport-hdp5-evo4].

**Pump capacity is a fuel-per-cycle limit.** The pump camshaft turns once per
engine cycle. Its geometric delivery per cycle is therefore fixed, whatever the rpm,
and the fuel needed per cycle grows with cylinder air mass (torque). Worked example
(all inputs [assumed]): a 2.0 L four-cylinder at 250 kPa absolute manifold pressure, 40 deg C and VE 0.95
traps about 1.32 g of air per cylinder. At lambda 0.80 on E0 gasoline (AFR 11.8) that
is 112 mg, or 0.15 cm³ per cylinder. Four cylinders need 0.60 cm³ per cycle, against
a geometric 1.2 cm³. The margin looks like 2 to 1. Real delivery is lower than the
geometric figure at high pressure, high fuel temperature and high rpm. Use the
log, not this sum.

Rail pressure targets:

- **Low at idle and light load.** The pulse must stay above the injector's minimum
  stable opening, and the pump needs less drive torque.
- **High at high load and rpm.** Atomisation is better and the pulse is shorter. Raising
  fuel pressure with load reduces particulates in research engines
  [src: chalmers-pn-piston-cooling-2027].
- **Keep the OEM pressure map unless a log shows a reason.** Pressure changes alter flow,
  dead time, spray penetration and wall wetting at the same time.
- **Stay below the pump's rated pressure and the relief valve.** Leave a margin. If a
  relief valve opens, the rail can drop sharply.

**How running out of pump looks in a log:**

| Signal | Healthy | Pump at its limit |
| --- | --- | --- |
| Rail pressure actual vs target | Follows within a few percent | Falls below target as rpm or load rises, and does not recover while load is held |
| Pump control output (duty, delivery angle or valve closing angle) | Below its maximum | Pinned at maximum |
| Low-pressure supply | Steady at its target | Drops: the low-pressure pump or filter is the limit, not the HP pump |
| Lambda | On target | Drifts lean, mostly in the last part of the pull |
| Injector pulse width | Smooth | Rises to compensate for falling pressure, then hits the window limit |

Check the low-pressure side first: a sagging feed starves the high-pressure pump.
Then check pump capacity. Then check whether the injectors are window-limited at
this rpm. Lowering the target pressure to "fix" a falling rail only helps if the
pulse width still fits the window.

## Start of injection and split injection

SOI is the main extra table in DI. It trades four effects against each other:

| SOI (deg BTDC firing) | Homogeneity | Wall and piston wetting | Soot and particulates | Charge cooling and knock |
| --- | --- | --- | --- | --- |
| Very early, piston near TDC in the intake stroke (about 330 and earlier) | Most mixing time | Piston top wetted; worse with a cold piston [src: chalmers-pn-piston-cooling-2027] | Pool fires on the piston; PN up [src: chalmers-pn-piston-cooling-2027] | Fuel partly cools the piston rather than the air |
| Mid intake stroke (about 310 to 270) | Good | Lowest on many engines | Usually the minimum [src: chalmers-pn-piston-cooling-2027] | Good cooling of trapped air |
| Late intake and early compression (later than about 260) | Less time to mix [src: chalmers-pn-piston-cooling-2027] | Liner wetting with side injectors; oil dilution | PN up: 230 deg gave 80 % more PN than 310 deg at 15 bar BMEP in one study [src: chalmers-pn-piston-cooling-2027] | Mixing gets worse; liner fuel can dilute the oil |

Which effect matters most depends on spray targeting, injector position and piston
temperature. Studies disagree on the best SOI for LSPI (see LSPI). Start from the
OEM SOI map. Move it in steps of 10 to 20 deg [assumed], one region at a time. Judge
each step by knock margin, lambda spread between cylinders and smoothness.

**Split injection** divides the fuel into two or three pulses. Effects:

- Shorter pulses penetrate less, so less fuel reaches the liner and piston.
  Split injection reduced LSPI in several studies: by 78 %, by half, and by about 90 % on E50.
  A triple injection almost removed LSPI in one study [src: ronn-lspi-review-2023].
- A late small pulse can richen the mixture near the plug for cold-start catalyst
  heating or stable lean running. That is OEM emissions work, so do not remove it on
  a road car.
- **Each extra pulse costs a dead time and a minimum pulse.** At high rpm the window
  may only fit one pulse. Many OEM maps fall back to a single pulse at high load
  and rpm for this reason. Check the minimum pulse width at the actual rail pressure.
- Splits need a driver that can recharge its boost supply between pulses (see Injector drivers).

## Knock and compression advantage

- In-cylinder evaporation cools the charge. In MIT tests, a DI engine needed its
  intake air about 14 deg C hotter on gasoline, and about 49 deg C hotter on E85,
  to knock like the same engine on port injection
  [src: kasseris-mit-charge-cooling-2011].
- Expressed as octane, the evaporative benefit was about 5 octane numbers for gasoline
  and about 18 for E85 [src: kasseris-mit-charge-cooling-2011].
- The chemical anti-knock benefit of ethanol flattens above about 30 to 40 % ethanol
  unless the fuel is direct injected [src: kasseris-mit-charge-cooling-2011].
- OEMs spend this margin on higher compression and more boost. No firm figure was
  found for how much extra compression DI allows; treat "about one ratio point" as
  [assumed] until a source confirms it.
- **Consequence:** a stock DI engine is already calibrated close to its knock limit.
  Do not assume port-engine headroom. Move fuel from DI to port injection and the
  cooling benefit drops, so spark must come back (see Adding port injection).

## LSPI and super-knock

LSPI is ignition before the spark, usually started by an oil-fuel droplet or a
loose deposit. It can grow into super-knock, a detonation with extreme pressure,
and a single cycle can break ring lands, plug electrodes or valves [src: ronn-lspi-review-2023]. It is separate
from normal knock: retarding spark 5 deg did not change LSPI in one study
[src: ronn-lspi-review-2023], because the burn starts before the spark.

**Conditions.** LSPI is mostly found at 15 to 24 bar BMEP and 1500 to 2000 rpm in
boosted DI engines [src: ronn-lspi-review-2023]. It is random: about one event per
tens of thousands of cycles [src: mit-261-lec10]. A clean short dyno pull proves little.

**How a tune provokes it:**

- More boost or torque at low rpm. Raising the low-rpm torque limit or boost target
  on a downsized engine puts it straight into the LSPI region.
- Leaner mixtures. LSPI fell when exhaust lambda was 0.80 to 0.95, and rose at
  1.05 to 1.10. Going from stoichiometric to lambda 1.13 tripled super-knock cycles
  in one study [src: ronn-lspi-review-2023]. Do not lean out low-rpm full load for economy.
- SOI changes that put spray on the liner. Retarding SOI from about 310 towards
  200 deg BTDC raised LSPI with side-mounted injectors in several studies. Other
  studies found the opposite: retarding past 270 helped with a central injector,
  and 275 beat 305 with a side injector aimed at the liner
  [src: ronn-lspi-review-2023]. The geometry decides, so keep the OEM map in the
  LSPI region.
- Rail pressure: one study cut LSPI nearly tenfold by dropping from 150 to 70 bar,
  with a liner-targeting spray. The review concludes that higher injection pressure
  has not shown a benefit [src: ronn-lspi-review-2023].
- Low coolant temperature. Higher coolant temperature reduced LSPI in most studies;
  about 95 deg C was enough [src: ronn-lspi-review-2023]. Do not lower the thermostat
  or fan targets on a boosted DI engine without reason.

**Oil effects.** Calcium detergents promote LSPI, with a steep rise between about
1000 and 2500 ppm calcium. Partly replacing calcium with magnesium reduces it, and
ZnDTP and MoDTC suppress it [src: ronn-lspi-review-2023]. Ask which oil is used.
Recommend an oil approved to the engine maker's current LSPI-tested specification
(check the owner's manual or OEM). Oil diluted by fuel also raises risk [assumed].

**Fuel effects.** High aromatic content and a heavy back end of the distillation
curve promote LSPI [src: ronn-lspi-review-2023]. Ethanol results are mixed: its
long injection raises wall impingement, while its cooling helps. One study found less
LSPI from 0 to 30 % ethanol, then a sharp rise from 30 to 50 %
[src: ronn-lspi-review-2023].

**Mitigation in a tune:**

1. Keep OEM torque and boost at low rpm (below about 2500 rpm) unless the owner accepts the risk and the oil is LSPI-rated.
2. Keep full-load lambda at 1.0 or richer (never leaner) in the LSPI region; slight enrichment helps [src: ronn-lspi-review-2023].
3. Keep the OEM split-injection and SOI strategy there.
4. If the ECU has LSPI detection, keep its response active (usually enrichment or a torque cut). Immediate enrichment after an event almost stopped follow-up events in one study [src: ronn-lspi-review-2023].
5. Pre-ignition does not respond to spark retard. Knock-control adaptations that pull a lot of spark at low rpm and high load may be reacting to LSPI. Treat them as a stop signal, not a calibration target.

## Ethanol on a DI fuel system

- **Volume needed.** At the same lambda, the volume multiplier against E0 gasoline is
  (stoich ratio) x (density ratio): about 1.42 for true E85, 1.53 for E100 and 1.22
  for a 51 % winter "E85" (calculated in [fuels.md](fuels.md)). Injector open time
  grows a little more, about 1.46 for E85. Do not use the ratio
  of energy per litre instead: that answers "same energy", not "same lambda", and
  the E85 target lambda may differ from gasoline's too. Pump delivery per cycle and
  the injection window do not grow. A DI system that is fine on gasoline often runs
  out on E85.
- **Material and pump rating.** One current Bosch motorsport pump is rated only for
  E0 to E15 [src: bosch-motorsport-hdp5-evo4]. Check the rating of every
  high-pressure part before running high ethanol blends.
- **Longer pulses.** These bring more wall and piston impingement and oil
  dilution, and can raise LSPI [src: ronn-lspi-review-2023]. Window use goes up by
  the same factor.
- **Knock benefit is larger in DI** (about 18 octane numbers evaporative for E85 in
  one test) [src: kasseris-mit-charge-cooling-2011]. That makes ethanol DI attractive,
  but only if the fuel system can deliver it.
- **Cold start on high ethanol is harder in DI.** Fuel hits cold walls with little
  time to evaporate, and cold and hot start are already more work on DI
  [src: link-di-information-needed]. A flex-fuel calibration needs separate cranking
  and warm-up work.
- See [fuels.md](fuels.md) for ethanol properties and content sensing.

## Adding port injection

Some OEM engines have both systems; Link names the Toyota 86 and later Golf GTI
[src: link-di-thinking]. Aftermarket port injection is the usual way past a DI pump
or window limit.

- **Split strategy.** Typical split: DI only at idle, light load and in the LSPI
  region, then port injection added as load and rpm rise. The ECU (or a piggyback)
  needs a split table, a separate injector model for each system, and a rule for
  transitions [assumed].
- **Keep DI flowing.** Most OEM DI injectors need some flow to stay cool and clean
  [assumed]. Never set DI to zero unless the OEM strategy does.
- **Knock changes with the split.** Fuel moved to the port loses in-cylinder cooling.
  That is worth about 14 deg C of intake temperature on gasoline in one study
  [src: kasseris-mit-charge-cooling-2011]. Re-check the knock limit when the split
  changes, and do not change split and spark in one step.
- **Tune each system on its own first.** Get the DI injector data right, then add
  port fuel and check that lambda stays put when the split moves. A step in lambda at
  a split breakpoint means one injector model is wrong.
- **Low-pressure supply now feeds both** the port rail and the high-pressure pump.
  Size it for the total fuel flow, then check the feed pressure in a log at full flow.
- Port injection also washes the intake valves, which slows deposit build-up
  [assumed: mechanism only; no study found that measures it on a dual system].

## Torque-model OEM ECUs

Most modern DI engines run a torque-based OEM ECU. The pedal and rpm request a
torque (driver demand). The ECU converts that torque request to a relative cylinder
fill, then to a throttle and boost target. Limiters then act on top of that
[src: hpa-torque-based-ecu].

Why changing one table is not enough:

- **There may be no boost target table.** Boost is calculated from the requested fill
  [src: hpa-torque-based-ecu]. Raising a "boost" map that is really a limit does nothing.
- **Torque limiters undo changes.** These include limits per gear, temperature,
  speed, component protection and transmission requests. The ECU cuts torque by
  closing the throttle, retarding spark or cutting ignition [src: hpa-torque-based-ecu]. Log throttle angle vs
  pedal, and spark against its base value, at full load. A closing throttle with full pedal is a limiter, not a fuel problem.
- **The ECU estimates torque from its own model.** The model uses air mass, lambda
  and spark vs optimum spark [assumed]. If the real torque does not match the model
  (new turbo, fuel, injectors), the estimate is wrong. The transmission and traction
  control then act on wrong data.
- **Unrealistic targets cause trouble.** Setting all torque targets very high can
  bring fault codes and limp mode [src: hpa-torque-based-ecu].
- **Part-throttle driver demand shapes drivability.** Large increases make the car hard
  to drive smoothly [src: hpa-torque-based-ecu]. See [driveability.md](driveability.md).
- Before changing anything, log the stock calibration at full load
  [src: hpa-torque-based-ecu]. Log requested and actual torque, requested and actual
  fill, boost target and actual, throttle, rail pressure target and actual, SOI,
  knock corrections.
- Table names and the chain differ by ECU and software. Check in the ECU skill.

## Injector drivers

- A DI injector opens with a short high-voltage boost phase (about 65 V on one driver),
  then peak and hold currents set per injector [src: link-di-driver4-spec, link-di-driver4-config]. Wrong current settings cause late opening, unstable small
  pulses or driver faults.
- **Minimum pulse width.** The boost current must be reached within the pulse, or the
  driver faults. Set the ECU minimum pulse to match [src: link-di-driver4-config].
  This also limits small split pulses.
- **Boost supply recovery limits rpm.** The boost converter recharges between
  pulses. On one driver its load reads as "DCDC % active", and at 100 % the driver
  fails to work correctly [src: link-di-driver4-config]. The same driver lists an
  indicative rpm ceiling per injector profile, from 11,000 to 15,400 rpm
  [src: link-di-driver4-spec]. More pulses per cycle (splits) or more cylinders per
  driver lower that ceiling [assumed].
- **Banks and pairs.** Some drivers group outputs in pairs that share a high-side
  switch and report faults together [src: link-di-driver4-config]. Which cylinders
  share a pair matters when pulses from two cylinders would overlap, at high rpm
  or with splits [assumed]. Check pairing against the firing order in the ECU skill.
- **Heat.** The driver shuts down the boost converter and injectors above its heat sink
  limit [src: link-di-driver4-config]. Log the driver temperature on long dyno sessions.
- **The pump solenoid is driven too.** Pump timing relative to the pump cam lobes sets
  delivery. Wrong cam profile data shows as poor rail pressure control
  [src: link-di-information-needed].

## Deposits

- **Intake valve deposits.** DI engines formed more intake valve, chamber and injector
  deposits than port engines in a fleet test. A fuel additive did not affect the intake
  valve deposits, which depended on crankcase oil [src: sae-1999-01-1498-gdi-deposits].
  DI intake valve deposits hold 10 % or more inorganic elements (calcium, molybdenum,
  zinc, phosphorus, sulphur). That is at least ten times more than port-engine valve
  deposits, so oil vapour from the PCV and blow-by is a main source
  [src: sae-2011-01-2110-disi-ivd].
  - Effect on tuning: less airflow and more swirl variation on an older engine [assumed].
    A VE or MAF correction that grows over time can be deposits, not the tune. Ask for
    mileage and service history before chasing lean or misfire faults.
- **Injector tip deposits.** These restrict flow and change spray angle and penetration,
  which leads to wall impingement and soot [src: sandia-gdi-injector-deposits]. Fuel
  without detergent additive lengthened injection duration through tip deposits at
  high load in one study [src: ronn-lspi-review-2023].
  - Effect on tuning: one cylinder leaner than the others, or growing long-term trims.
    Check cylinder balance before blaming the map.
- Retarded SOI can cause pool fires at the injector tip [src: chalmers-pn-piston-cooling-2027],
  which builds tip deposits.

## What to check in a tune

| What you see | Why it matters | What to do |
| --- | --- | --- |
| Pulse width at high rpm longer than the window between SOI limit and latest EOI | Fuel is injected late; soot, wetting, lean cylinders | Compute the window in ms; raise rail pressure within the pump rating, or add port injection |
| Rail pressure target above the pump rating or near the relief setting | No margin; relief opening drops pressure sharply | Keep a margin below the rated pressure; confirm the actual rating of the fitted pump |
| Log: rail pressure below target with pump control at maximum | Pump or supply has run out | Check low-pressure feed first; then reduce fuel demand or upgrade pump or add port injection |
| More boost or torque below about 2500 rpm on a downsized DI engine | LSPI region [src: ronn-lspi-review-2023] | Keep OEM low-rpm torque; check oil spec; keep enrichment and the split strategy there |
| Low-rpm full-load lambda raised to 1.0 or leaner | Lean raises LSPI [src: ronn-lspi-review-2023] | Restore slight enrichment in the LSPI region |
| Split injection disabled at low rpm and high load | Removes an LSPI and wall-wetting defence [src: ronn-lspi-review-2023] | Restore the OEM split unless the window does not allow it |
| SOI map moved by tens of degrees without a reason | Wall wetting, PN and LSPI change with geometry [src: chalmers-pn-piston-cooling-2027, ronn-lspi-review-2023] | Revert; change SOI in small steps with logged evidence |
| Ethanol blend on a pump or injectors rated for low ethanol only | Material and capacity risk [src: bosch-motorsport-hdp5-evo4] | Confirm the parts' ethanol rating; size for about 1.4 times the volume on true E85, 1.5 on E100 (calc, see [fuels.md](fuels.md)) |
| Boost or "load" target raised but torque limiters left alone, or the reverse | The torque chain clamps the change, or limits are gone [src: hpa-torque-based-ecu] | Change requested fill, limiters and axis scaling as a set; log requested vs actual |
| Throttle closes at full pedal in a log | A torque limiter is active [src: hpa-torque-based-ecu] | Find which limiter; do not add fuel or boost to fight it |
| Large spark pulled at low rpm and full load, not repeatable | May be pre-ignition, not normal knock | Stop raising load there; check for LSPI events and oil; see [ignition.md](ignition.md) |
| DI split changed to port-heavy without spark changes | Less charge cooling, lower knock limit [src: kasseris-mit-charge-cooling-2011] | Re-check the knock limit after each split change |
| Injector data missing for one or more pressures | Flow error grows with pressure [src: link-di-information-needed] | Get characterised data; do not extrapolate |
| Coolant target lowered on a boosted DI engine | Cold surfaces raise LSPI [src: ronn-lspi-review-2023] | Keep about 95 deg C or the OEM target |
| Road car: cold-start split, catalyst heating or particulate filter strategy removed | Emissions equipment; affects road legality | Restore it; do not disable emissions functions |

Protection design (knock, lean lambda, delays, latching) is in
[limits.md](limits.md). It has no rail-pressure deviation entry; take that limit
from the OEM calibration or the ECU skill. Logging and sample rates are in [log-analysis.md](log-analysis.md).
