# Engine tuning: fuelling

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):
- Load models
- What each input of the fuel equation does
- Lambda targets by region and aspiration
- Correcting VE from measured lambda
- Samples to reject
- Is the VE shape plausible
- Injector data errors
- Fuel pressure: referenced or returnless
- Injector sizing and duty limits
- Injection timing
- Closed loop and trims
- Wideband accuracy
- What to check in a tune

Fuel properties and stoich values are in [fuels.md](fuels.md). Cranking,
warm-up and transient fuel are in [driveability.md](driveability.md). Direct
injection is in [direct-injection.md](direct-injection.md). How to pick log
samples and transport delay is in [log-analysis.md](log-analysis.md).

## Load models

| Model | Air estimate from | Good for | Weak where |
| --- | --- | --- | --- |
| Speed density | MAP, air temperature, rpm and a VE table | Most engines with a usable MAP signal | Big overlap or ITBs at low rpm (weak, pulsing MAP); charge temperature not equal to sensor temperature |
| Mass air flow (MAF) | A meter upstream of the throttle | Stock engines; changes in cams or altitude are measured, not tuned | Reversion through the meter, meter at its range limit, any air leak after the meter (unmetered, so lean) |
| Alpha-N | Throttle angle and rpm | ITBs, big cams, race engines with poor MAP signal | Needs barometric and air-temperature correction; wear and blow-by drift |
| Blends | Alpha-N at low load, speed density above | ITB road engines | Transition region needs both tables right |

- Speed density air mass flow = VE x displacement x (rpm / 2) x MAP / (R x T)
  for a four-stroke, per minute (divide by 60 for per second; MAP absolute,
  T in kelvin) [src: mit-261-lec7]. Every error in MAP, temperature or VE
  goes straight into fuel.
- Some ECUs hold injection time in the fuel table (optionally multiplied by
  MAP); others hold VE and compute fuel from stoich, injector data and a
  separate lambda target table [src: hpa-efi-fuel-models]. Check in the ECU
  skill which one the tune uses. All rules below are written for a VE model;
  they work the same for a time-based table [src: hpa-efi-correcting-afr].
- In a correct VE model, changing the lambda target needs no VE change, and
  changing injectors needs only the new injector data [src: hpa-efi-fuel-models].
  If either needs large VE edits, the inputs are wrong.

## What each input of the fuel equation does

Fuel mass per cycle = air mass / (lambda target x stoich). Injector pulse =
fuel mass / injector flow + dead time (+ short-pulse adder).

| Input | Error looks like | Size of effect |
| --- | --- | --- |
| VE / air model | Error follows load and rpm cell by cell | Local |
| Lambda target | Applied as asked; the engine runs at the wrong mixture | Proportional |
| Stoich constant | Same percent everywhere | Proportional |
| Injector flow (slope) | Same percent everywhere, at any pulse width | Proportional |
| Dead time (offset) | Fixed time error; largest percent at short pulses | Idle and low load [src: hpa-efi-deadtime] |
| Short-pulse adder | Error only below about 2 ms effective pulse [src: hpa-efi-short-pulse] | Idle, decel, light cruise |
| Fuel pressure / delta pressure | Flow changes with the square root of delta pressure [src: nasa-stanford-injector-cda] | Load-dependent on returnless systems |
| Air temperature model | Error grows with heat soak or boost temperature | Load and time dependent |

Fix the global inputs (injector data, pressure, stoich, sensors) before VE.
A VE table tuned around wrong injector data has to be tuned again.

## Lambda targets by region and aspiration

Starting points from one experienced practitioner unless marked. Confirm on the
engine with torque, EGT and knock data.

| Region | Naturally aspirated | Boosted | Why |
| --- | --- | --- | --- |
| Idle, stock cams | 1.00; about 0.95 open loop on an aftermarket ECU [src: hpa-afr-idle-cruise] | same | Stoich for catalyst; slightly rich tolerates hot-restart lean drift |
| Idle, big overlap | 0.90 to 0.95, often with higher idle speed [src: hpa-afr-idle-cruise] | same | Stability; wideband reading is unreliable here (see Wideband accuracy) |
| Cruise | 1.00; 1.03 to 1.05 for economy on engines that tolerate it [src: hpa-afr-idle-cruise] | same | Leaner than 1.0 leaves the catalyst window and can affect road legality [src: mit-261-lec7]; small engines may run rough |
| High rpm, low load (overrun, shifts) | about 0.95 [src: hpa-afr-idle-cruise] | same | Engine is usually being driven hard |
| About 100 kPa | 0.90 at full throttle; go rich from 85 to 100 kPa if the intake restricts at high rpm [src: hpa-afr-full-load-na] | about 0.95 (part throttle transition) [src: hpa-afr-full-load-na] | Full load on NA; only a transition on boosted |
| Medium to high boost (pump gasoline) | n/a | richer with boost: 0.80 to 0.82 at about 1 bar (15 psi) boost, 0.78 to 0.80 at about 2 bar boost [src: hpa-afr-boost] | Combustion and component temperature, knock |
| Low boost on a high-compression engine not built for boost | n/a | about 0.80 even at 0.5 bar boost [src: hpa-afr-special] | Margin for weak parts |
| No intercooler | n/a | as rich as 0.75 [src: hpa-afr-special] | Hot charge pushes knock |
| With a catalyst at high rpm | 0.02 to 0.03 richer, tapering in from about two thirds of the rev limit [src: hpa-afr-special] | same | Catalyst temperature |

Why richer than stoich at full load:

- Torque is flat over a wide lambda range. On one NA pump-fuel engine (WOT,
  2000 rpm, steady state) torque peaked at 0.92 and barely changed from about
  0.87 to 1.0, falling off sharply only
  outside that [src: hpa-afr-power]. Rich targets cost little power on NA.
- Richer mixtures lower combustion and exhaust temperature. On a turbo rotary
  (13B) at 2500 rpm steady state, going from 0.95 to 0.81 dropped EGT by about
  30 to 35 deg C; 1.0 and 1.1 raised it [src: hpa-egt-afr]. On the same engine
  in a full-load run at about 0.80, 4 % more fuel cut the peak EGT from 1001
  to 947 deg C with almost no power change [src: hpa-egt-afr]. Rotary EGT runs
  hotter than a piston engine's; use the direction, not the numbers. EGT peaks and then
  falls again when very lean, so a lower EGT does not prove a rich mixture
  [src: hpa-egt-afr].
- Leaner mixtures raise combustion temperature and push the engine toward
  knock [src: hpa-afr-knock]. Engine-out design guidance also enriches at high
  load to prevent knock, enriches for idle stability and runs lean for economy
  only where emissions allow [src: mit-261-lec7].
- On a knock-limited engine, extra richness can allow more spark, but there is
  little gain richer than about 0.75 on turbo or 0.85 on NA engines
  [src: hpa-afr-knock].
- Pistons that look melted from "lean" are often knock damage made worse by
  a lean mixture [src: hpa-afr-lean-tuning]. Lean full-load operation needs an
  engine designed for it; do not lean a target to find power.
- All targets in this table are for gasoline. E85 and most race gasolines
  use about the same lambda; methanol is much richer [src: hpa-afr-fuel-type].
- Fuel and engine exceptions: methanol, rotaries, two-strokes and others need
  different targets. See [fuels.md](fuels.md) and [engine-types.md](engine-types.md).
- Targets on boosted engines also depend on boost strategy. See
  [forced-induction.md](forced-induction.md).

## Correcting VE from measured lambda

```
VE_new = VE_old x (lambda_measured / lambda_target)
```

- Derivation: fuel is computed from VE and the target. If the engine runs at
  lambda_measured, the real air was lambda_measured / lambda_target times the
  modelled air. The same ratio corrects a time-based table or a MAF scaling
  [src: hpa-efi-correcting-afr].
- Example: measured 1.10, target 1.00, cell 81.5 gives 89.7
  [src: hpa-efi-correcting-afr].
- Work in lambda. In AFR the ratio is only right if both numbers use the same
  stoich (see [fuels.md](fuels.md)).
- If closed loop was active, the measured lambda already includes the trim.
  Use the correction the ECU had applied: VE_new = VE_old x (1 + trim) x
  (lambda_measured / lambda_target), with trim as a fraction added to fuel
  (+0.05 = loop added 5 % fuel, so the air model was 5 % low). Check in the
  ECU skill how its trim is defined and signed, and whether it is applied as
  a multiplier or as lambda-target offset. If the logged trim is a
  percentage removed, the sign flips. Same formula as in
  [log-analysis.md](log-analysis.md).
- Weight samples to cells by how close they sit to the cell centre; the ECU
  interpolates between cells, so samples between sites change several cells
  [src: hpa-efi-correcting-afr].
- Align lambda with the load and rpm that produced it (transport delay); see
  [log-analysis.md](log-analysis.md).
- Step limits per pass and the change format are in [method.md](method.md).
  Never write a correction to a cell with too few clean samples; mark it as
  untested instead.
- If a cell needs more fuel every pass while torque falls, the fuel system is at
  its limit; adding VE will not help [src: hpa-efi-tuning-fuel-delivery, hpa-webinar-140-common-problems].

## Samples to reject

Reject or mark a sample before it feeds a VE correction when:

- Throttle or MAP is changing fast, or transient enrichment is active.
- Cranking, after-start or warm-up enrichment is active, or coolant is below
  normal temperature. During cranking the wideband always reads lean
  [src: hpa-flex-cold-start].
- Fuel cut, overrun or the first seconds after fuel returns (sensor still
  sees air).
- A misfire is present: the unburnt charge reads as lean
  [src: hpa-webinar-140-common-problems]. Look at lambda just before the
  misfire.
- The wideband reports a fault, heater not ready, or reads outside its
  accurate range.
- Closed-loop trim is at its limit, or trims are active but not logged.
- Fuel pressure (or delta pressure) is off its normal value, or injector duty
  is near the limit.
- Knock retard, a limiter or a protection strategy is active (they change
  exhaust conditions).
- Idle on a big-overlap engine; low-load reversion zones.
- Air temperature far from normal (heat soak after a stop).
- The sample sits far from any cell centre and the cell has few samples.
- Lambda is unstable around the mean (wide spread suggests misfire, sensor
  issue or a transient).

## Is the VE shape plausible

Physics that shapes real VE [src: mit-261-lec8]:

- Low rpm: heat transfer from the walls warms the charge; overlap lets exhaust
  flow back, most at low speed and load.
- High rpm: flow losses rise with roughly the square of piston speed; the
  intake can choke.
- Ram and tuning effects of runners and valve timing make local peaks.
- Residual gas depends on the exhaust-to-intake pressure ratio. High exhaust
  back pressure (turbines) lowers it.

Plausibility checks:

| Observation | Plausible? |
| --- | --- |
| Peak VE 95 to 100 % on a modern 4-valve NA engine; 85 to 95 % on 2-valve [src: hpa-efi-ve] | Normal |
| 105 to 110 % on a well-developed race intake and exhaust [src: hpa-efi-ve] | Possible; check before accepting |
| Much higher than that on an NA road engine | Suspect injector flow, stoich, MAP or displacement inputs |
| WOT VE curve shaped like the torque curve [src: hpa-efi-tuning-fuel-delivery] | Normal |
| Fuel/VE rising while torque falls at high rpm [src: hpa-efi-tuning-fuel-delivery] | Fuel system running out, not more air |
| One or two cells far from their neighbours [src: hpa-efi-tuning-fuel-delivery] | Re-measure; often a bad sample or a missed decimal |
| Peaky VE at low rpm with a big cam [src: hpa-efi-tuning-fuel-delivery] | Normal; add rpm sites if the ECU allows |
| VE that falls as MAP rises at fixed rpm in the vacuum range | Suspect; check dead time and MAP calibration |
| A band of rich or lean cells along short pulse widths (idle, low load) | Points at dead time or short-pulse data, not air |
| Every cell uniformly high or low by the same percent | Global input error (injector flow, stoich, displacement) |

These are review flags, not rules. Check the engine (leaks, cams, sensor
placement) before calling a shape wrong.

## Injector data errors

- Dead time is the time between the ECU opening command and real fuel flow,
  net of the closing delay. It rises as battery voltage falls (on one
  injector about 1 ms at 16 V and over 3 ms at 8 V) and changes with delta fuel
  pressure [src: hpa-efi-deadtime].
- A dead time error is an offset: a fixed time error. It shows most at idle
  and low load and least at WOT and high rpm. It also makes lambda move when
  electrical load changes (fans, lights) [src: hpa-efi-deadtime].
- Below about 2 ms the injector is not linear; a short-pulse adder corrects
  this. On the injector shown in the source, the engine runs leaner than
  calculated at short pulses without it [src: hpa-efi-short-pulse]; other
  injectors can deviate either way, so use the supplier's data, not a sign. Dead time and short-pulse data cannot be
  borrowed from a different injector; get them from the supplier or a flow test
  [src: hpa-efi-deadtime].
- A flow rate error is a slope: the same percent error at every pulse width.
- Direction: dead time entered too short gives too little fuel, so lean at
  short pulses; too long gives rich at short pulses. Flow entered too high
  gives lean everywhere; too low gives rich everywhere (calc from the pulse
  equation above).

How to tell them apart in a log:

```
For each clean steady sample: error = lambda_measured / lambda_target - 1
                              effective pulse = pulse width - dead time
Offset (dead time) error: error x effective pulse is roughly constant
                          -> percent error shrinks as pulse width grows
Slope (flow) error:       error is roughly constant at all pulse widths
Short-pulse error:        error appears only below about 2 ms
Voltage dependence:       error moves with battery voltage at the same cell
```

Also check that the VE was not already bent to hide an offset: a VE table that
is much lower or higher only at low load often contains the dead-time error.
Fix the data, then re-tune those cells.

## Fuel pressure: referenced or returnless

- Injector flow scales with the square root of the pressure drop across it
  [src: nasa-stanford-injector-cda]:
  `flow_new = flow_rated x sqrt(delta_P_new / delta_P_rated)`.
  Doubling pressure does not double flow [src: hpa-efi-injector-flow].
- Injectors are often rated at 3 bar (300 kPa, 43.5 psi), but check
  [src: hpa-efi-injector-flow]. A rating at a different pressure, or in lb/h
  versus cc/min, is a common data-entry error. For gasoline, cc/min / 10.2
  gives about lb/h [src: hpa-efi-injector-flow].
- Manifold-referenced regulator: delta pressure stays nearly constant, so a
  dead-time table versus battery voltage is enough [src: hpa-efi-deadtime-2d-3d].
  Common starting pressures: 3 bar (43.5 psi) differential with a referenced
  regulator, about 4 bar (58 psi) base on a returnless system
  [src: hpa-efi-injector-flow].
- The reference hose must see manifold pressure after the throttle. A split,
  disconnected or wrongly placed hose turns a referenced system into a fixed
  one: delta pressure then falls with boost, lean on boost. Check by logging
  rail pressure minus MAP, which should stay flat [assumed].
- Returnless (fixed rail pressure against atmosphere): delta pressure falls as
  MAP rises. Flow and dead time both need correcting for delta pressure. If
  the ECU has no 3D dead-time table, use the data for the idle delta pressure,
  where dead time matters most [src: hpa-efi-deadtime-2d-3d].
- Size of the effect (calc): rail 300 kPa gauge. At idle, MAP 30 kPa absolute
  (70 kPa vacuum), delta P = 370 kPa: flow x 1.11. At 100 kPa boost (200 kPa
  absolute), delta P = 200 kPa: flow x 0.82. An uncorrected returnless system
  then delivers 18 % less fuel than calculated under that boost: target 0.80
  becomes about 0.98 (calc, 0.80 / 0.816), if the injector data were taken at
  300 kPa delta.
- Log fuel pressure (and MAP) on any engine you tune at load. A falling
  delta pressure at high load means the pump or lines are at their limit.
- Raising pressure gives maybe 10 to 15 % more flow; too much pressure can stop
  the injector opening, lengthens dead time and cuts pump flow
  [src: hpa-efi-injector-flow]. Stay inside the injector maker's maximum.

## Injector sizing and duty limits

- Duty = pulse width / time per engine cycle. Four-stroke cycle time in ms =
  120000 / rpm (calc).
- Do not plan above about 85 to 90 % duty; some injectors become erratic at
  very high duty and there is no headroom left [src: hpa-efi-injector-sizing].
  At 100 % the fuel cannot increase and lambda goes lean as rpm rises
  [src: hpa-webinar-140-common-problems].
- Sizing: injector flow (lb/h) = power x BSFC / (number of injectors x max
  duty) [src: hpa-efi-injector-sizing]. BSFC depends on engine and fuel; use
  measured data where possible, and say which BSFC you assumed.
- For E85 multiply a gasoline size by about 1.4 [src: hpa-flex-fuel-system-requirements];
  for other fuels use the multipliers in [fuels.md](fuels.md).
- Check the fuel pump at the delta pressure it will see on boost, not its free
  flow.
- Too large an injector makes idle pulses short and puts idle in the
  non-linear region. Check minimum pulse width at hot idle and on overrun.

## Injection timing

- Port injection timing changes how much fuel wets the port and valve, and
  changes HC emissions [src: mit-261-lec7]. Injecting onto a closed valve is the
  usual choice at low load; at high duty the injection overlaps the open valve
  anyway.
- Changing injection timing can move lambda, especially at idle and
  transients. Retest those regions after any timing change.
- Fuel lags behind air in a transient because part of it lands in a wall film
  [src: mit-261-lec7]; see [driveability.md](driveability.md).
- Direct injection timing is a different subject; see
  [direct-injection.md](direct-injection.md).

## Closed loop and trims

- A narrowband sensor works only near stoich and is meant for keeping lambda 1
  for the catalyst; the catalyst needs the mixture to swing slightly either side
  of stoich [src: hpa-efi-oxygen-sensor].
- Closed loop hides VE errors. Before correcting VE, log the trims and
  include them (see the formula above), or turn closed loop off for the test.
- Learned (long-term) trims can learn a sensor error. On a big-cam engine at
  idle, false lean readings made a self-learning system add fuel on every run
  until the engine ran very rich [src: enginelabs-wideband-realities]. Look at
  learned values, not only short-term trims.
- Trims that are large and the same everywhere point at a global input error
  (injector data, fuel pressure, stoich). Trims that differ by load point at VE.
- Keep closed-loop authority small at high load unless the sensor and
  response time are proven. A sensor fault there should not be able to lean
  the engine. Check in the ECU skill what limits exist.
- Factory widebands can differ from a reference wideband; compare before
  trusting them [src: hpa-efi-oxygen-sensor].
- Per-cylinder trims: one collector sensor shows the average. Cylinder
  differences come from runner flow, injector flow spread and fuel rail
  feed. Use per-cylinder EGT or per-runner lambda to find them, and trim only
  what you can measure. Uneven cylinders also make the knock limit uneven.

## Wideband accuracy

Sensor limits (Bosch LSU 4.9) [src: bosch-motorsport-lsu49]:

- Range lambda 0.65 to air. Accuracy 0.80 plus or minus 0.01, 1.016 plus or
  minus 0.007, 1.70 plus or minus 0.05.
- Exhaust pressure up to 2.5 bar continuous, 4 bar briefly (max 250 h over
  the sensor's life); above 2.5 bar, accuracy falls [src: bosch-aftermarket-lsu-catalog, bosch-motorsport-lsu49]. Whether this is absolute or gauge is not stated in
  the copy read [assumed absolute]. Exhaust gas below 930 deg C (1030 deg C
  short time) [src: bosch-motorsport-lsu49].
- Fit it where the gas is representative and hot but within limits, away from
  the tailpipe, with no leak near it, and protected from condensation water.

Error sources:

| Source | Effect | Check |
| --- | --- | --- |
| Misfire | Reads lean; the unburnt charge contains oxygen [src: hpa-webinar-140-common-problems] | Lambda just before the event; plugs, coils, gap |
| Exhaust leak upstream of the sensor | Reads lean; pulses pull outside air in [src: enginelabs-wideband-realities, bosch-motorsport-lsu49] | Leak test; compare a second sensor |
| Big overlap at idle | Sources disagree: one says scavenged oxygen reads lean [src: enginelabs-wideband-realities], another says reversion reads richer than real [src: hpa-afr-idle-cruise] | Do not tune idle VE from the wideband alone; use idle quality, vacuum, plugs or a gas analyser |
| Exhaust pressure (pre-turbo, high back pressure) | Higher pressure moves the reading away from 1: a lean diesel test read up to 37 % too lean at 1.64 pressure ratio [src: kasprzyk-sensors-2020]. Rich side assumed to read richer than real. Correct the pump current, not lambda; published gasoline corrections hold only for lambda 1 to 1.2 [src: kasprzyk-sensors-2020] | Mount post-turbine where possible; check in the wideband or ECU skill if it compensates |
| Fuel scaling | AFR display = lambda x the stoich typed in [src: hpa-flex-afr-vs-lambda] | Read lambda |
| Analog signal path | Ground offset and voltage drop shift the reading; wrong calibration in the ECU [src: hpa-afr-wideband-cal] | Command a fixed output (for example 2.5 V) and compare; prefer a digital link |
| Free-air calibration | Done in exhaust fumes, it is off [src: hpa-afr-wideband-cal] | Calibrate in clean air if the controller needs it |
| Sensor poisoning | Lead, phosphorus, silicon, halogens shorten life [src: bosch-aftermarket-lsu-catalog] | Leaded fuel, oil burning, silicone sealants |
| After the catalyst | The catalyst stores and releases oxygen and burns HC, so a post-catalyst reading does not track engine-out lambda | Tune from a pre-catalyst sensor |
| Cranking and fuel cut | Reads lean [src: hpa-flex-cold-start] | Reject those samples |
| Methanol, very rich targets | LSU 4.9 lists gasoline, diesel and E85 only; 0.68 targets sit near the 0.65 range limit [src: bosch-motorsport-lsu49]; many controllers stop at 0.65 without an extended calibration [src: hpa-webinar-240-methanol] | A reading pinned at 0.65 is not a measurement; ask the sensor maker; cross-check with EGT and plugs |
| Response and delay | Lambda lags the cell that made it | See [log-analysis.md](log-analysis.md) |

## What to check in a tune

| What you see | Why it is wrong | What to do |
| --- | --- | --- |
| Lambda target table flat at 1.0 into boost | No temperature or knock margin under load | Propose a target table by region from this file; confirm on the dyno |
| Boosted targets leaner than about 0.82 at 1 bar boost or more on gasoline or E85 | Leaner than common starting ranges; knock and EGT risk | Ask for evidence (EGT, knock data, builder spec) [src: hpa-afr-boost] |
| VE that "tunes" a lean trend at high rpm with ever-higher numbers, duty near 90 to 100 % | Fuel system limit | Check duty and delta fuel pressure; size fuel system |
| Dead-time table flat across battery voltage, or copied from another injector | Lambda moves with electrical load; idle error | Get the injector's data at the running delta pressure |
| Returnless system with no delta-pressure flow correction and boost | Lean by the square-root law on boost | Check in the ECU skill for the correction; log rail pressure |
| Injector flow rated pressure not equal to running delta pressure and no correction | Global percent error | Recalculate flow with the square-root law |
| Uniform large trims everywhere | Global input wrong | Fix injector data, pressure or stoich, not VE |
| Large learned trims on a big-cam engine at idle | Learned a sensor error | Disable learning there; tune idle by stability |
| VE cells changed from samples taken during transients or warm-up | Corrections fit enrichments, not air | Redo with filtered steady-state data |
| VE above about 110 % on an NA road engine | Probably an input error | Check displacement, injector flow, stoich, MAP |
| Wideband wired analog with no offset check | Silent lambda error | Run a fixed-voltage check |
| Pre-turbo wideband used for full-load targets | Pressure error at full load | Prefer post-turbine sensor or confirmed compensation |
