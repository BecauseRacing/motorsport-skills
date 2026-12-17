# Engine tuning: log analysis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- Signals needed per question
- Sample rate
- Judge the data first
- Wideband transport delay
- Steady-state filters and VE correction rules
- Reading a full-load pull
- Knock evidence
- Boost control evidence
- Fuel supply running out
- Symptom to cause table
- Dyno data traps
- Plug reading
- What a log can never show
- What to check in a tune

Generic, ECU-independent. Channel names and tools for each ECU are in the ECU skill. Method is in
[method.md](method.md). Fuel and spark theory is in [fuelling.md](fuelling.md) and [ignition.md](ignition.md).
Transient and start symptoms are also in [driveability.md](driveability.md).

## Signals needed per question

Without the signals in column 2 the question cannot be answered; say so and ask for a new log.

| Question | Needed | Also useful |
| --- | --- | --- |
| Is VE or the load table right? | rpm, load (MAP or MAF or throttle), lambda, target lambda, coolant temperature, IAT, closed-loop trim, injector pulse width | Battery voltage, fuel pressure |
| Is the fuel supply enough? | Injector duty, fuel pressure (rail), lambda, rpm, battery voltage | Pump duty or current, fuel temperature |
| Is spark right? | Commanded timing, rpm, load, knock signal or count, IAT, coolant temperature, lambda | Per-cylinder knock, EGT |
| Is it knocking? | Knock sensor level (raw if possible), knock count or retard, rpm, load, timing, IAT, lambda | Audio from a headset, plug condition |
| Is boost control right? | Boost target, boost actual (absolute), wastegate duty or position, rpm, throttle, gear | Turbo speed, drive pressure, compressor inlet pressure |
| Is the turbo or charge hot? | Boost, IAT before and after intercooler, coolant, ambient | Compressor outlet temperature |
| Why did it stumble or hesitate? | Throttle, MAP, lambda, rpm, cut flags, sync status, voltage | Fast log of crank or trigger signal |
| Is the idle stable? | rpm, idle target, idle air output, timing, lambda, coolant, load flags | MAP, throttle, voltage |
| Why is cold start bad? | Coolant, IAT, rpm during crank, battery voltage, cranking fuel, lambda from first fire | Fuel pressure, ECU state (crank, after-start, run) |
| Is lambda wrong or the sensor? | Lambda, sensor heater or ready flag, supply voltage, exhaust pressure (boost) | Second wideband, tailpipe reading |
| Is the engine running at its power limit? | rpm, load, lambda, timing, boost, IAT, injector duty, any limiter flag | Dyno torque, gear and speed |
| Are the temperature or baro corrections right? | Each correction channel (IAT, CLT, baro, fuel temperature; fuel and spark), final fuel and spark, IAT, CLT, lambda, target lambda | Fuel temperature, a second log at a different temperature ([corrections.md](corrections.md)) |
| Did the protection act? | All cut and limiter flags, reason codes, and the signal that caused them | Voltage |

Always log: time, rpm, throttle, load signal, lambda, target lambda, trims, timing, coolant, IAT, battery
voltage, cut flags and sync or error counters. Add boost signals on forced induction.

## Sample rate

Rate sets what you can see. No standard for logging rates was found; the values below are working rules
[assumed] and each is tied to the event length. Use the slowest log that answers the question.

| Question | Minimum rate [assumed] | Why |
| --- | --- | --- |
| VE or lambda at steady state | 10 to 20 Hz | Averages are enough |
| Closed loop, idle, boost control | 25 to 50 Hz | Loops respond in tenths of a second |
| Tip-in, throttle step | 50 to 100 Hz | Event is 100 to 300 ms |
| Knock | Knock channel at 100 Hz or more; raw audio when possible | Knock is cycle by cycle |
| Misfire, per-cylinder | Trigger log or fast log | One cycle at 6000 rpm is 20 ms |
| Sync loss, trigger faults | Tooth or trigger capture | Not visible in a 50 Hz log |

- The log rate is not the sensor's time resolution. Transport delay (below) shifts lambda in time; sensor and
  controller response smooth it. Neither gets better with a faster log.
- Communication and calculation delay in the ECU adds about 2 to 50 ms depending on sample rate
  [src: hpa-wideband-delay-forum].
- If the event lasts fewer than 5 samples you cannot judge its shape. Gaps at the event make the log useless
  for that event; say so.

## Judge the data first

Check these before believing any channel. Stop and ask for a better log if one fails.

| Check | How | Failing means |
| --- | --- | --- |
| Right file pair | Log matches the tune: table values, targets, limits in the log equal the tune | You analyse the wrong tune |
| Engine sync | Sync or error counters constant; rpm smooth | Fuel and spark invalid in that period |
| One session | No time reset, no reboot, no gaps | Split the log and analyse the parts separately |
| Sensors in range | No channel stuck at its minimum or maximum, no step to zero | Sensor limit reached; true value unknown (MAP at its range top, lambda pinned, a dropout) |
| Voltage | Battery or sensor supply steady, above about 11 V running [assumed] | Low voltage skews injector flow, ignition and sensors |
| Clocks | Time axis monotonic; for two devices (ECU and dyno), align by an event | Mixed clocks put events in the wrong place |
| Wideband working | Heater and ready flag good; lambda moves with load; no 0 or fixed value | All fuel conclusions invalid |
| Warm and settled | Coolant at warm target, IAT stable | Warm-up enrichment and heat soak hide errors |
| Closed loop state | Which loops were on? | Trim at zero may mean the loop was off |
| Units | Absolute vs gauge, lambda vs AFR, deg C vs F | Wrong direction of every correction |

**Finding a clipped channel when nobody told you its range** [assumed, but easy to prove]. A real
pressure, pulse width or lambda always has some noise. A value that repeats to the last digit for many samples,
while rpm and the other channels move, is a limit and not a steady engine. It is easy to miss when it looks
like success:
- MAP flat at a round number (100, 200, 250, 300, 400 kPa), above all when it equals the boost target: real
  boost may be far higher. Do not write "holds target". Ask for the sensor part number and range, and say no to
  more boost until a sensor with headroom shows the true value.
- Injector pulse width flat while rpm rises: the ECU has reached its maximum. Compare it with the cycle time
  (`engine_calc.py injector duty`).
- Lambda flat at the rich or lean end of the meter: the true value is beyond it.

Rules:
- Cut or limiter flags first. Any active cut explains a stumble before the tune does.
- One change per test. A log with three changes proves nothing.
- Prefer a log with a clean start and end: ambient, fuel and engine temperature known.

## Wideband transport delay

The wideband sees a change after the engine made it. Total lag = fuel and air reach the cylinder, exhaust
travels from the valve to the sensor (transport delay), the sensor responds, and the controller and logger
add their own delay.

- Transport delay depends mainly on exhaust mass flow, so it is short at high rpm and load and long at low
  rpm and low load [src: hpa-lambda-reaction-forum, hpa-transport-delay-forum].
- Collector-mounted sensor, wide-open throttle: about a couple of engine cycles, for example 60 ms at
  3000 rpm and 25 to 30 ms at 6000 rpm; ECU or logger delay adds about 2 to 50 ms [src: hpa-wideband-delay-forum].
  That is one experienced tuner's estimate, not a measurement standard. A longer pipe or a tailpipe sensor
  adds more [assumed].
- Sensor response itself: a retailer-quoted table lists under 50 ms for the LSU 4.9 [assumed; not in the Bosch
  data sheet checked]. Controllers differ much more than sensors: in the same thread one controller took
  0.125 s to show free air and 0.175 s to return, another took 9 s and 4.5 s [src: hpa-lambda-reaction-forum]
  (the second was disputed; low-flow overrun conditions also add delay). Always measure the delay of the
  system in use.
- Measure with a step test, not with decel. At steady medium load and rpm, step the fuel (one VE cell or a
  target) by 5 to 10 percent and time how long lambda takes to show it
  [src: hpa-lambda-reaction-forum, hpa-wideband-delay-forum]. For a WOT pull: make one cell 5 to 10 percent
  rich, run the pull, and read the rpm where the rich spike appears; the rpm difference gives the delay. At a
  500 rpm/s ramp, the logged lambda was 25 to 40 rpm behind at 6000 rpm with a collector sensor
  [src: hpa-wideband-delay-forum].
- Repeat at 3 or more rpm and load points; one number does not hold across the map
  [src: hpa-transport-delay-forum].
- Limit: the data sheet rates the sensor to an exhaust pressure of 2.5 bar, with less accuracy above it; it
  does not say absolute or gauge [src: bosch-motorsport-lsu49]. Treat it as absolute to be safe. On a boosted
  engine with the sensor before the turbine, check this.
- Leak air: the exhaust before the sensor must be free of leaks, and the sensor must not sit near the pipe
  outlet [src: bosch-motorsport-lsu49]. Air drawn in reads lean.

Use:
- Shift lambda back by the delay before comparing with rpm, load or fuel. Never read lambda at the same
  timestamp as the throttle in a transient.
- If the ECU applies a fixed delay, check it matches the measured value at the rpm where you work.

## Steady-state filters and VE correction rules

Only steady data tunes the base table. Filter first. Threshold numbers here are working rules [assumed];
the principle (steady, warm, no enrichment active) is from the MegaSquirt manual, which says the only valid
data for O2 values is when the engine is running with no enrichment active [src: megamanual-v22-tune].

| Filter | Typical rule [assumed] | Reason |
| --- | --- | --- |
| No enrichment layer active | After-start, warm-up, accel, decel flags all off [src: megamanual-v22-tune] | Enrichments hide VE error |
| Warm | Coolant at the warm target (about 70 deg C or above); IAT stable | Warm-up layers off |
| Reference | Loop on, or open loop with known target lambda | Needs a target |
| Throttle rate | Change below a few percent per second over the last second | Excludes tip-in |
| Rpm rate | Change below about 100 to 200 rpm/s | Excludes ramps and shifts |
| MAP rate | Small change over 0.5 s | Excludes manifold filling |
| Delay applied | Lambda shifted back by measured delay | Aligns cause and effect |
| No cut or limiter | Flags off | Not valid data |
| Sync and voltage good | See above | |
| Not in a power-adder or power-enrichment window | Flags off | Different table active |

Rules for a correction to a cell:
- Many samples per cell from separate visits, using the median or a trimmed mean. At least 10 to 30
  [assumed].
- Weight by distance to the cell; a point between two cells changes both.
- Correction = measured lambda / target lambda. Lean (measured above target) means more fuel. If a
  closed-loop trim was active, divide it out first: correction = (measured / target) x (1 + trim), where trim
  is the fraction of fuel the loop added (+0.05 = 5 percent added) [assumed; check the trim sign convention
  in the ECU skill]. Apply part of it per pass and repeat. In one open auto-tune system a single step
  is limited and the loop turns off while any enrichment is active [src: megamanual-v22-tune]. See
  [method.md](method.md) for step limits.
- Leave cells with too few samples and say so.
- Do not correct from a closed-loop trim at its limit.
- Error patterns that point away from VE ([fuelling.md](fuelling.md)) [assumed]: the same percentage
  everywhere means injector flow or fuel pressure; error growing as pulse width falls means dead time or
  small-pulse data; error that moves with battery voltage means the dead-time table.
- If two wideband sensors disagree, fix the sensor first.
- Not valid where the sensor is unreliable: very rich or very lean, exhaust pressure above its limit
  [src: bosch-motorsport-lsu49], or a misfiring cylinder.
- The sensor range is lambda 0.65 to air, and E85 is a listed fuel [src: bosch-motorsport-lsu49]. Rich
  race-fuel or methanol conditions may be outside it ([fuels.md](fuels.md)).

## Reading a full-load pull

A full-load pull is a wide-open throttle sweep through rpm. Use a log rate of 20 Hz or more [assumed].
Read the safety channels over the whole pull first (lambda, knock, fuel pressure, duty, boost), then power.
If any safety channel failed, the power curve does not matter yet.

Common checks, any engine:
1. Valid: actual throttle at 100 percent (or the intended maximum; on electronic throttle read the plate,
   not the pedal), no cut flags, voltage steady, warm engine, gear and ramp rate recorded. A slow ramp
   aligns lambda better but puts more heat into each pull [assumed].
2. Lambda at each rpm versus the target. Shift by the transport delay first. Rich or lean by how much?
3. Knock and timing: is timing what you commanded, and is any knock retard active?
4. Fuel supply: injector duty peak and fuel pressure difference across the injector (see fuel supply
   section).
5. End of pull: limiter behaviour, and whether lambda stays safe in the last 500 rpm.
6. Torque (if a dyno) or acceleration: does it rise smoothly? A dip with no change in lambda or timing
   suggests a mechanical or air path issue (cam, intake resonance, exhaust).
7. IAT and coolant: do they rise during the pull? A lambda trend that follows IAT points to the IAT
   correction or fuel temperature, not VE.

Naturally aspirated:
- MAP (or load) should rise with rpm to near ambient and fall at high rpm if the intake is restrictive.
  Compare with a known good reference or the previous pull.
- Lambda richer than cruise; targets are in [naturally-aspirated.md](naturally-aspirated.md). A lean drift
  at high rpm means VE or fuel supply; the fuel supply section separates them.
- Torque peak and its rpm give a cam and intake check. A drop at one rpm band that repeats means intake or
  exhaust resonance, not tuning.
- Timing: found by test, not assumed. Stop advancing when torque no longer rises by a measurable amount per
  degree, and stay a little before the plateau ([naturally-aspirated.md](naturally-aspirated.md),
  [ignition.md](ignition.md)).

Turbocharged:
- Add boost (absolute), boost target, wastegate duty or position, and boost versus rpm.
- Order of reading: spool (when does boost reach the target?), overshoot (peak above target), hold
  (does boost stay at the target to redline, or fall away?), lambda and timing during each.
- Boost falling at high rpm while duty is at the value that should keep the gate shut: the turbo is out of
  flow, a leak, or exhaust pressure is forcing the gate open. Falling while duty is still below that value:
  the duty table or controller, not the hardware. See [forced-induction.md](forced-induction.md).
- Lambda: boosted full-load targets are richer than NA ones ([forced-induction.md](forced-induction.md)).
  Check that it stays on target while boost rises quickly. A lean overshoot at boost onset is a transient
  (fuel lag), a fuel supply issue, or only the delayed wideband against a target that stepped richer.
- IAT after the intercooler at the end of a long pull is a limit on timing. Repeat pulls back to back to
  see the drift.
- Exhaust back pressure: drive pressure above boost is normal on many turbos. Judge the ratio and its
  trend against the typical values in [forced-induction.md](forced-induction.md), not "above boost".

Supercharged:
- Positive-displacement and centrifugal types give boost that follows rpm. Boost should rise smoothly
  with rpm and not need a spool phase [assumed]. A step or a plateau means a bypass or belt problem.
- Belt slip: boost lags rpm at fast throttle snaps; lambda goes lean at the same time. Check by
  comparing supercharger speed (if known) with engine speed.
- Charge temperature rises with boost and with a heat-soaked intercooler. Check IAT through repeated pulls.
- Boost control, if used, is by bypass or pulley; treat it as a limit and verify with the log.

## Knock evidence

A log shows what the knock system measured. It does not show knock itself.

- Evidence for real knock: knock channel rises at the same rpm and load on repeated pulls; it falls with
  retarded timing, richer lambda, lower IAT or better fuel; you can hear it; plugs or pistons show damage.
- Evidence for noise: knock level present at low load, or with no relation to timing, or at a fixed
  rpm where there is a mechanical cause (valve train, injector clicking, belt, a loose accessory).
  See [ignition.md](ignition.md) for detection and thresholds.
- A knock count with no sensor baseline is not proof. Establish the noise floor at a known safe point
  (low load, same rpm) and compare.
- Use a threshold that is relative to the noise floor. Never lower the detection threshold to make an
  unsafe tune look clean.
- Knock retard (timing pulled) in the log is a safety action. If it repeats at the same rpm and load and
  the evidence above says real knock, the base timing is too high for that fuel, charge temperature or
  lambda.
- Pre-ignition or LSPI is not detected by a normal knock sensor in the same way. A sudden power loss
  with no knock signal, or damage with a clean log, can be this ([ignition.md](ignition.md)).
- Do not clear a knock problem by adding fuel or by retarding without recording the loss: the change
  has a cost in power and temperature.

## Boost control evidence

- Boost target versus actual, same time axis. Compute error, overshoot, settling time, and how the
  error changes with rpm.
- First find out which way duty works. The points below assume more duty means more boost. Some plumbing is the
  reverse, and then zero duty can mean full boost ([forced-induction.md](forced-induction.md)).
- Wastegate duty or position versus rpm at a steady target. Duty that is flat and near its limit at
  the target means the wastegate has no authority; a duty near zero that holds the target means
  the spring or base pressure is already near the target.
- Boost creep: boost above the target with the wastegate as open as the control can make it; the cause is
  exhaust flow past the gate (a small gate, a blocked port, bad placement) or very retarded spark. Check
  with a full-load pull on the spring only (minimum duty): boost that keeps rising with rpm is creep
  ([forced-induction.md](forced-induction.md)).
- Oscillation (a regular cycle in boost and duty): gain too high or a delay in the loop. Frequency of
  the cycle tells which: slow cycle (seconds) is integral; fast cycle is proportional or a pressure-line lag.
- Spool: time from throttle to the target at a fixed rpm and gear. Compare runs in the same gear.
- Use absolute pressure; gauge pressure moves with weather and altitude ([driveability.md](driveability.md)).
- Boost by gear or by rpm tables should be verified in the log, not assumed from the table.
- Overboost protection, if it acted, shows as a flag. Fix what made it act, not the flag.

## Fuel supply running out

Signs, in order of reliability:
- Injector duty near or above the limit (the warning limit in [limits.md](limits.md) is about 85 to 90
  percent [assumed]; 100 percent means no more fuel is possible). See [fuelling.md](fuelling.md).
- Fuel pressure difference across the injector falls during the pull. With a manifold-referenced regulator
  the rail must rise with boost, so judge rail minus manifold pressure, not rail alone. Falling difference
  at high flow means the pump or lines cannot keep up. Voltage drops under load make it worse.
- Lambda drifts leaner with rpm at constant target, while duty is high. A lean drift that follows rpm,
  not load, is the pattern of supply that cannot keep up.
- Lean that grows over back-to-back pulls and goes away after a cool-down: fuel temperature or heat.
- Battery voltage drops during the pull (pump slows).
- Boost engines: lean at the highest boost and rpm, richer earlier in the pull.

What separates it from VE error: a VE error is present at lower duty and shows in the same cells every
pull. Fuel supply failure shows only at the highest flow and gets worse during a long pull.

Fix order: confirm duty and pressure; fix voltage and wiring; then pump, lines, regulator; then bigger
injectors; do not simply add fuel in the table: that raises duty further.

## Symptom to cause table

| Symptom | Likely causes (most to least likely) | Signal that separates them |
| --- | --- | --- |
| Lean at high rpm, wide open | Fuel supply; VE error; injector flow data; misfire or exhaust leak read as lean | Pressure difference and duty (supply falls with flow and over pulls); same percent lean at part load too (injector data, not VE); same cells every pull with steady pressure (VE); misfire flag or rough torque (misfire) |
| Lean only at boost onset | Fuel lag in transient; supply; target stepped rich before the delayed sensor followed | Shift lambda by the delay first (artefact goes away); pressure difference at onset (supply); lean that remains after the shift and repeats with throttle rate (transient) |
| Rich at idle and low load | Injector small-pulse error; VE; canister purge; leaking injector | Purge off test; lambda at several pulse widths (small-pulse error grows as pulse falls); rich after hot shutdown (leaking injector) |
| Lambda wanders at idle | Vacuum leak; low injector precision; idle air; ignition | Lambda versus idle air output; misfire flag; MAP stable? |
| Stumble on tip-in, lean spike | Transient fuel low; load signal lag (filtered MAP); cold film | Shift lambda by the delay first; pulse width rising later than MAP means a filtered load signal; worse cold than warm means film [src: sae-941931] |
| Stumble on tip-in, rich tail | Over-compensation | Lambda tail after the spike |
| Hesitation in gear change | Cut or limiter; throttle close logic; torque cut | Cut flags, throttle, rpm |
| Misfire under boost | Spark blow-out (gap or coil), rich or lean | Repeat with a smaller gap or more dwell (ignition if it moves); lambda before onset; boost level at onset. A misfire reads lean, so do not add fuel to it [src: megamanual-v22-tune] |
| Misfire at high rpm | Coil or dwell; trigger; fuel supply | Sync counters; duty; voltage |
| Power drops, lambda normal | Timing retard (knock or IAT); boost low; mechanical | Timing actual vs table; boost; IAT |
| Knock retard active | Timing too high; charge hot; fuel quality; lean; noise read as knock | Knock level versus noise floor at the same rpm (noise); IAT, lambda; repeat with better fuel or lower IAT |
| Boost below target | Control (target, duty, gain); leak; turbo too small; gate forced open | Duty below its shut value means control; duty at its shut value means hardware: then a pressure (leak-down) test, and drive pressure if logged |
| Boost above target | Creep; control error; solenoid or line fault | Spring-only pull (creep if still high); duty versus target |
| Boost oscillates | Gain; delay; sensor line | Frequency of the cycle |
| Hot restart long crank | Fuel vapour; flood; low rail pressure | Fuel pressure; cranking pulse; coolant [driveability.md](driveability.md) |
| Cold start fails or dies | Too little crank or after-start fuel; spark; flood | Lambda from first fire; plug state; cranking rpm [driveability.md](driveability.md) |
| Idle surge | Fuel loop; air control; vacuum leak; idle gain | Freeze one loop at a time (fuel loop off, then fixed idle air); the surge stops with the loop that causes it |
| Idle dips when loaded | No feed-forward; low spark reserve | Idle target vs actual at load switch |
| Lambda differs between banks | Exhaust leak before one sensor; injector difference; sensor | Swap sensors (difference follows the sensor); bank trims |
| Lambda varies cycle to cycle | Misfire; EGR or overlap; sensor | Fast data; misfire flag |
| Random resets or drop-outs | Voltage; ground; software reset | Voltage trace; reset counters; uptime |
| Rpm spike or sync loss | Trigger noise; sensor gap; wiring | Sync errors; trigger capture |
| Lean after decel | Film empty; cut exit too fast | Lambda right after the cut ends ([driveability.md](driveability.md)) |

Always check that a lambda change is real: compare two sensors, or the sensor on a different run. A misfire
reads lean because unburned oxygen reaches the sensor; adding fuel, or letting auto-tune add it, makes it
worse [src: megamanual-v22-tune].

## Dyno data traps

Correction factors:
- SAE J1349 reference: 25 deg C and 990 mbar dry air pressure [src: wahiduddin-calc-hp,
  bikeboy-dyno-correction]. Dry pressure is total pressure minus water vapour pressure, so the humidity
  enters through the pressure [src: bikeboy-dyno-correction]. Intended range per J1349 AUG2004 section 5.1:
  air 15 to 35 deg C, dry pressure 900 to 1050 mbar; outside it the equation is not intended to be accurate
  [src: wahiduddin-calc-hp].
- DIN 70020 reference: 1013 mbar and 20 deg C, with absolute (not dry) pressure and a different equation. The
  SAE, ISO 1585, JIS D1001 and EWG 80/1269 corrections use 990 mbar and 25 deg C dry
  [src: bikeboy-dyno-correction] (it cites the Bosch Automotive Handbook, 4th edition). That is a secondhand
  citation; confirm against the standards before quoting.
- STD (Dynojet option): about 60 deg F, 29.92 in Hg, 0 percent humidity, reading 2 to 4 percent above SAE
  [src: fuelmoto-dyno-corrections]. One example log showed at 7500 rpm: uncorrected 92.7, SAE 94.5, STD 96.5,
  DIN 95.7 (STD about 2 percent above SAE, DIN about 1 percent) [src: bikeboy-dyno-correction]. Sources
  state it differently: Fuel Moto gives SAE as 77 deg F, 29.60 in Hg and 36 percent humidity
  [src: fuelmoto-dyno-corrections]. That is the same basis: vapour pressure at 25 deg C and 36 percent is
  about 11 mbar, and 29.60 in Hg (1002 mbar) minus 11 is about 991 mbar dry (our arithmetic). Fuel Moto gives
  DIN as 68 deg F and 29.92 in Hg, the same 20 deg C and 1013 mbar.
- Rule: always state the standard on the dyno sheet. Compare only runs with the same standard. The size of
  the difference depends on weather and engine, so do not convert between standards with a fixed factor.
- The emissions regulation formula for a naturally aspirated or mechanically supercharged engine is
  f = (99/ps) x (T/298)^0.7, with ps the dry pressure in kPa and T the inlet air temperature in K; a
  turbocharged engine without charge cooling uses f = (99/ps)^0.7 x (T/298)^1.5; a test is valid only if f
  is 0.98 to 1.02 [src: cfr-part89-appendix-a]. That rule is for nonroad diesel emission tests. The
  formula uses the same 99 kPa and 298 K basis as J1349, and shows that real tests stay close to reference
  conditions. It is a test-validity rule, not a
  dyno-sheet correction.
- Corrected power lets you compare the effect of a new cam or headers across days; uncorrected power shows
  the actual day [src: wahiduddin-cf]. Correction does not remove charge-temperature differences from a
  boosted engine's intercooler heat soak [assumed]. Acceleration time and lambda are recorded uncorrected
  [src: bikeboy-dyno-correction], so they can show the weather even when the power curve is corrected.

Run method:
- Inertia (sweep) versus steady state (hold): a fast ramp lags lambda and torque and the engine does not
  reach thermal balance [assumed]. One tuner uses a 500 rpm/s ramp for WOT sweeps with the sensor in the
  collector [src: hpa-wideband-delay-forum]. Use one ramp rate and one gear for comparisons. Held steady-state
  points are better for timing and lambda decisions [assumed].
- Smoothing changes the peak and shape; use the same setting and compare raw curves.
- Heat soak: back-to-back pulls raise IAT, coolant, oil and intercooler temperature and cut power. Record
  temperatures and use a fixed cool-down. A "gain" after a warm-up pull may be consistent heat.
- Drivetrain loss is not constant; do not convert wheel to crank power unless needed.
- Repeat each condition 2 to 3 times and judge differences against the spread, not one run.
- Dyno airflow differs from road airflow and changes IAT and cooling.

## Plug reading

Plug reading is evidence of conditions over a period, not a measurement.

- Normal: greyish-white or greyish-yellow to brown insulator nose, with correct heat range and mixture
  [src: bosch-plug-condition].
- Soot (dull black velvet) can come from a rich mixture, a dirty filter, a faulty choke, short trips
  or a plug that is too cold [src: bosch-plug-condition]. The colour alone does not say which.
- Oil fouling (shiny soot) points to oil in the chamber [src: bosch-plug-condition].
- A melted centre electrode or blistered insulator points to overheating and auto-ignition: timing too
  far advanced, deposits, or poor fuel [src: bosch-plug-condition]. This is a stop sign.
- Limits:
  - The plug shows the last operating period, usually idle and low load. A pull must be followed by a
    plug cut-off (a quick stop at the end of a WOT run) to say anything about WOT.
  - Modern fuels, additives, ethanol and race fuels change deposit colour. Colour rules from leaded
    or old gasoline do not carry over [assumed].
  - Heat range and electrode design change colour.
  - Plug reading cannot give a lambda number.
- Use the plug to confirm a log conclusion, never to set a number.

## What a log can never show

- The cause of a mechanical fault (a leak, a weak pump, a worn ring, a slipped belt, a bad ground). The
  log narrows a list.
- That timing is the true angle. The log shows commanded timing; check against a timing light once.
- True fuel mass. Injector data is an input, not a measurement.
- Real knock. Only a sensor's reading of it.
- Per-cylinder values with a collector sensor. One wideband averages cylinders.
- Cylinder pressure, peak temperature, piston or valve condition.
- What happened after power was lost; the last records may be missing.
- Whether a sensor is accurate, only that it is plausible. Test with a second sensor or a known point.

## What to check in a tune

| You see | Why it is wrong | Do |
| --- | --- | --- |
| VE corrected from a log with warm-up on | Enrichment hides VE error | Redo with warm, settled data |
| VE corrected without lambda delay | Transients shifted into the wrong cell [src: hpa-wideband-delay-forum] | Apply the delay or filter transients |
| Many cells corrected from 1 to 2 samples | Noise | Require sample counts |
| Closed-loop trim used as truth at its limit | Limit hides the true error | Open the loop or widen the trim and retest |
| Knock threshold lowered after a clean run | Hides knock | Use a baseline noise measurement |
| Duty over 85 percent at peak on the log | Little margin | Check supply; plan for more flow |
| Pull log with rising IAT and no timing change | Charge heat | Add IAT compensation, review cooling |
| Dyno gain with a different correction or smoothing | Not a real gain | Compare same standard and settings |
| Plug colour used to set lambda | Not valid | Use the wideband |
