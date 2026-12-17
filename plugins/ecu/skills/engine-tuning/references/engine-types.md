# Engine tuning: engine types

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. How to use this file
- 2. Rotary (Wankel)
- 3. Two-stroke
- 4. Air-cooled engines
- 5. Old pushrod engines, wedge chambers and distributors
- 6. Motorcycle and high-rpm engines
- 7. Singles, twins and odd-fire engines
- 8. Worn and high-mileage engines
- 9. What to check in a tune

## 1. How to use this file

The baseline in the other files is a modern water-cooled four-valve four-stroke with
crank and cam triggers. Each section here lists only what differs: what is physically
different, what that changes in fuel, spark, idle, limits and logging, common mistakes,
and sanity numbers. Several sections can apply at once (an air-cooled odd-fire twin).
Aircraft numbers are quoted as references only; aircraft engines need approved data and
a licensed person, so do not propose an aircraft calibration.

## 2. Rotary (Wankel)

Physically different:

- Each rotor has three faces. The eccentric shaft turns three times per rotor turn, and
  each rotor fires once per shaft turn [src: fueltech-rotary-setup, hpa-rotary-vs-piston].
  A two-rotor fires every 180 shaft degrees, a three-rotor every 120
  [src: fueltech-rotary-setup].
- Two plugs per rotor: leading (main) and trailing (fires later, finishes the burn)
  [src: hpa-rotary-vs-piston]. Usually two injectors per rotor with staged injection
  [src: hpa-rotary-vs-piston].
- Each rotor fires every shaft turn, twice as often as a four-stroke cylinder, so the
  injector has half the time per event at the same rpm [src: hpa-rotary-vs-piston].
  Check duty against that, not against a piston engine of the same quoted size.
- Oil is injected into the housings by a metering oil pump and burned
  [src: adaptronic-mop]. Wankels tend to be over-lubricated and use oil
  [src: wikipedia-wankel].
- Housing temperatures are very uneven; apex seals can lift from the housing at low rpm
  and load [src: wikipedia-wankel].

How displacement is counted:

- A 13B has 654 cc per rotor, quoted as 1308 cc [src: wikipedia-mazda-wankel]. That is one
  chamber volume per rotor.
- Since every rotor fires once per shaft turn, a 13B swallows about 1308 cc per shaft turn.
  A four-stroke of 2616 cc does the same (it fills half its cylinders per turn)
  [assumed: arithmetic from the two facts above]. Use the 2616 cc equivalent for airflow,
  injector sizing and VE plausibility.
- Rule makers use factors from 1.5 to 2.0 [src: wikipedia-wankel]. What to enter as
  displacement in the ECU and how it counts cycles is ECU specific: check in the ECU skill.

Fuel:

- Rotaries need more fuel than a piston engine at the same power
  [src: hpa-rotary-vs-piston]. Sanity numbers from one practitioner's road turbo 13B
  [src: hpa-rotary-webinar-258], in this table.

| Region (MAP, kPa absolute) | Rotary target (lambda) | Same practitioner's piston equivalent |
| --- | --- | --- |
| Idle, stock ports | about 0.92 | about 1.0 |
| Cruise | 1.0 possible, with higher EGT | 1.0 |
| Near 100 kPa | 0.90 | 0.95 to 0.98 |
| 200 kPa full load | 0.76 | 0.78 to 0.82 |

- Ported engines need richer idle; at lambda 1.0 idle hunts and stalls
  [src: hpa-rotary-webinar-258].
- Do not go richer by habit; richer than needed loses power. That tuner runs a flat 0.76
  at 200 kPa and goes richer only as boost rises (gasoline AFR 10.9, 10.6, 10.3 above
  240 kPa, about lambda 0.74 to 0.70), instead of "10.5:1 or richer" everywhere on boost
  [src: hpa-rotary-webinar-258].
- Do not go leaner than his numbers either. On a turbo 13B at 15 psi, 0.79 to 0.80
  lambda was "quite lean" and EGT reached 1001 C (next paragraph) [src: hpa-egt-afr].
- Staged injection: check injector data (flow, dead time) for both stages, or the
  hand-over shows as a lambda step [src: hpa-rotary-webinar-258].
- Semi-peripheral and other ported engines with staged throttles: port timing depends on
  throttle position, so VE changes with throttle at the same MAP. One case needed about
  20 % more fuel at 100 % throttle than at 30 % at the same boost; the fix was a fuel
  map on MAP times throttle [src: adaptronic-semipp].

Spark:

- The main spark table is usually for the leading plug. The trailing plug fires a split
  later: split = eccentric shaft degrees from leading to trailing spark, positive means
  trailing fires after leading [src: hpa-rotary-vs-piston, hpa-rotary-webinar-258, fueltech-rotary-setup]. Some ECUs use a fixed split, others a split table
  [src: fueltech-rotary-setup, hpa-rotary-webinar-258]; check in the ECU skill.
- Split numbers from one practitioner on one road turbo 13B: 15 degrees at idle (same as
  factory), 10 in cruise, about 8 on boost as the least he would use
  [src: hpa-rotary-webinar-258]. Reducing split acts like
  adding timing; do not chase power with it [src: hpa-rotary-webinar-258].
- Torque plateaus over a wide spark range (his illustration: a couple of percent from
  about 21 to 28 degrees; not a target for other engines). Stop when torque gains per
  degree become small and stay just short of MBT; more timing mostly adds EGT
  [src: hpa-rotary-webinar-258].
- Knock: almost any knock can destroy a rotary [src: hpa-rotary-vs-piston]. That
  practitioner does not use closed-loop knock control on rotaries because setting it up
  needs the engine to knock; he listens with audio knock equipment while tuning
  [src: hpa-rotary-webinar-258]. Margin comes from conservative timing, not from a knock
  system.

EGT:

- Rotaries run hot exhausts. One turbo 13B at 15 psi and about 0.79 lambda reached
  1001 C; 4 % more fuel (about 0.76 lambda, calculated) brought the peak to 947 C
  [src: hpa-egt-afr]. EGT depends on probe distance from the port; compare like with like.
- EGT responds slowly; read it at the end of a steady hold [src: hpa-egt-afr].

Oil metering, seals, idle:

- The metering pump is driven to a target from a table over rpm and MAP, more oil at
  higher rpm and load [src: adaptronic-mop]. Pumps differ between RX-7 and RX-8
  generations [src: adaptronic-mop]. If the ECU now controls the pump, check pump
  position feedback in the first log.
- If the pump is removed or disabled, the engine needs premix oil in the fuel at the
  builder's ratio [assumed]. Never disable metering without a stated replacement.
- Compression on a rotary needs a rotary-specific tester (per-face readings). A low face
  means seals; no tune fixes that [assumed].

Common mistakes: rich "for safety" until power falls and plugs foul; small trailing split
on boost; trusting a knock system; staged-injection data guessed; EFI swap with no oil
metering plan.

## 3. Two-stroke

Physically different:

- Crankcase scavenging: the underside of the piston pumps the charge through the
  crankcase and transfer ports. Lubrication comes from oil in the charge, either premix
  (around 32:1 is common) or an oil pump [src: wikipedia-two-stroke].
- Exhaust and transfer ports are open together, so some fresh charge goes straight out of
  the exhaust (short-circuiting) [src: wikipedia-two-stroke].
- Gas exchange terms [src: mit-261-lec8]:
  - Delivery ratio = fresh air delivered per cycle / (inlet density x swept volume).
  - Trapping efficiency = air retained / air delivered.
  - Scavenging efficiency = share of the trapped charge that is fresh; typically about
    0.7 to 0.85.
  More delivery scavenges better but loses more fresh charge out of the exhaust.
- Tuned pipe (expansion chamber): the diverging cone sends a suction wave back during
  transfer, which pulls charge in. The converging cone sends a pressure wave back that
  pushes escaped charge back into the cylinder before the port closes
  [src: wikipedia-expansion-chamber]. The pipe works only near its tuned rpm.
- Wave speed rises with gas temperature, so a hotter pipe is "shorter" and tunes to a
  higher rpm [src: uspto-4669438, wikipedia-expansion-chamber].

Spark:

- Spark falls with rpm at the top. Retarding at high rpm gives more power on engines with
  an expansion chamber: exhaust temperature rises, sound speed rises, and the pipe acts
  shorter [src: uspto-4669438]. Typical shape: advance in the mid range, then a steep
  retard through the power band [assumed: matches the patent curves].
- No general numbers here: total advance depends on the engine, the pipe and how the maker states
  timing (degrees or mm before top dead centre). Start from the curve of the engine or
  ignition maker. Without one, do not invent a curve. A rising four-stroke curve on an expansion-chamber engine
  is a red flag: go back to the last known curve before the next run.
- Retard raises EGT and pipe temperature. This is a tuning tool here, not only a knock
  fix, but it also raises piston and exhaust heat [assumed].
- Knock or pre-ignition on a two-stroke often holes or seizes the piston within seconds;
  margins must be larger than on a four-stroke [assumed].

Fuel and lambda:

- An exhaust oxygen sensor overestimates the trapped air-fuel ratio (reads lean) because
  short-circuited fresh charge reaches it [src: sae-2015-32-0762-trapped-afr]. Do not tune
  a two-stroke to four-stroke lambda targets.
- Gas leaving the pipe outlet is mixed from earlier cycles. Research engines sample in the
  exhaust port with a valve [src: wikipedia-expansion-chamber]. A wideband in the
  tailpipe is slow and averaged; use it for repeatability and trends only.
- On a homogeneously scavenged engine (air and fuel enter mixed), measuring intake air and
  fuel mass directly is a possible way to get the trapped mixture; it does not work on
  direct injection [src: sae-2015-32-0762-trapped-afr]. Use measured fuel flow where
  possible.
- Oil premix: at 50:1 [src: rotax-582-om] oil is about 2 % of the liquid, at 32:1 about 3 %
  (calculated). Less oil means more fuel through the same jet or injector: about 1 % more from 32:1 to 50:1, 2 %
  from 25:1 to 50:1 (calculated). It adds less oil
  combustion products to what the sensor sees [assumed]. Keep the ratio fixed during a
  tune and write it in the job file.
- Part throttle at high rpm is a danger zone. One manufacturer warns that with high rpm
  and low throttle, less fresh charge leaves more hot residual gas, so EGT and head
  temperature rise, and a lean mixture there is critical [src: rotax-582-om]. Do not lean high-rpm low-throttle cells for economy.

Limits and logging, from one liquid-cooled aircraft two-stroke as an example of scale
(Rotax 582) [src: rotax-582-om]:

| Signal | Normal | Max | Cylinder spread max |
| --- | --- | --- | --- |
| Head temperature at spark plug seat | 110-130 C | 150 C | 10 C |
| EGT | 500-620 C | 650 C | 25 C |

- Limits differ a lot between engines and probe positions. Get the engine's own numbers.
- Tune with EGT per cylinder (fast probe at a fixed distance from the port), head
  temperature, plugs, and torque. Use lambda as a relative signal.
- Log the power valve position if fitted; it changes VE as much as the tune does.

Common mistakes: four-stroke lambda targets; leaning high-rpm part load; advancing at the
top "because it is safe at mid range"; changing oil ratio between runs.

## 4. Air-cooled engines

Physically different: head temperature depends on airflow over fins, ambient, speed and
load, not on a thermostat. Cylinders cool unequally. On a V-twin the rear cylinder gets
less air and runs hotter [src: wikipedia-v-twin].

Where the sensor sits: a common head temperature sender is a K-type thermocouple in a
ring under the spark plug; gauges without cold-junction compensation read wrong when the
gauge end is not at room temperature [src: wikipedia-cht-gauge]. Readings from a plug
ring, a bayonet well in the head and an OEM head or oil sensor are not comparable
[assumed].

Limits (aircraft examples, references only). Aircraft limits do not transfer to car or
motorcycle engines (other alloys, cooling and probe places), and a liquid-cooled engine
has much lower values at the plug seat (section 3: 150 C max). No general car or
motorcycle limit was found: use the maker's number, or log a healthy baseline on the same
probe and treat a clear rise above it as the warning [assumed].

- Head temperature redline: 500 F (260 C) Lycoming, 460 F (238 C) Continental. Treat
  redlines as emergency values; one cylinder head separated from its barrel at 466 F
  (241 C) [src: aopa-savvy-hot-heads].
- Comfortable targets: about 400 F (204 C) Lycoming, 380 F (193 C) Continental
  [src: aopa-savvy-hot-heads]. Lycoming recommends 400 F or less in continuous cruise at
  65 % power or less [src: lycoming-leaning].
- Head temperature is a proxy for cylinder pressure [src: aopa-savvy-hot-heads].

Fuel and spark:

- Enrich for cooling at high power: Lycoming specifies full rich for take-off and climb
  (with exceptions at high density altitude);
  best power is about 100 F rich of peak EGT [src: lycoming-leaning]. On cars and bikes
  this means a richer WOT target than on a water-cooled engine of the same design
  [assumed].
- Spark has a strong effect on head temperature. One aircraft engine family went from 25
  to 20 degrees BTDC by service bulletin: almost no power change, a large drop in head
  temperature [src: aopa-savvy-hot-heads].
- Hot spots: use per-cylinder fuel trims and spark offsets for the hot cylinder; on an
  air-cooled V-twin the rear cylinder usually needs more fuel or less spark [assumed:
  follows from the cooling difference].
- Heat soak: temperatures move slowly. Repeat dyno pulls only after the head is back to
  the same start temperature, and road-test long climbs or slow traffic [assumed].
- Compare only readings from the same probe type and place (see above).

Common mistakes: tuning on a dyno fan that cools better than the road; one probe on the
coolest cylinder; lean cruise for economy on a hot head; spark copied from a
water-cooled engine.

## 5. Old pushrod engines, wedge chambers and distributors

Physically different: large open or wedge chambers burn slower than modern compact
four-valve chambers, so they need more spark; distributor ignition adds rotor timing
and mechanical scatter.

Spark sanity numbers for a vintage domestic V8, from one trade article
(Hot Rod Professional) [src: hrp-recurving-ignition]:

| Item | Value |
| --- | --- |
| WOT total, older heads | 36 degrees BTDC |
| WOT total, fast-burn heads | 32 to 34 degrees BTDC |
| Light-load cruise, mechanical plus vacuum | 46 to 48 degrees BTDC |
| Mechanical advance | starts not before about 1000 rpm, all in by 3000 to 3500 |
| Target peak pressure | about 12 to 15 degrees ATDC |

- These are for vintage engines on today's unleaded fuel; the article notes that modern
  fuel burns faster than the old leaded fuel [src: hrp-recurving-ignition].
- On EFI, the curve becomes a table. Expect the high-load cells near the totals above and
  the light-load cells much higher; a modern-looking table (low 20s at cruise) usually
  under-advances an old chamber [assumed].
- Big cams want more idle timing (section 5 of
  [naturally-aspirated.md](naturally-aspirated.md)).

Distributors with ECU-controlled spark:

- Rotor phasing is the angle between the rotor tip and the cap terminal when the spark
  fires. If it is off, the spark jumps to the wrong terminal: misfire, and with high
  cylinder pressure (boost, nitrous) possible severe engine damage
  [src: msd-rotor-phasing].
- When the ECU moves timing, the rotor position at spark moves too. Check phasing with a
  timing light through a drilled scrap cap, at the lowest and highest timing the map will
  use [src: msd-rotor-phasing]. With a crank trigger, set it by turning the distributor
  housing [src: msd-rotor-phasing].
- The mechanical and vacuum advance must be locked out when the ECU controls timing;
  otherwise the two add up [assumed: standard practice; check in the ECU skill].
- Wide timing tables (0 at cranking to over 40 at light load) are where crossfire shows.
  If misfire appears only at one end of the timing range, suspect phasing
  [assumed].
- Distributor drive gears and worn shafts give spark scatter between cylinders and at high
  rpm. Check with a timing light; a jumping mark limits how close to knock you may go
  [assumed].

Fuel: carburettor-style single-plane or dual-plane manifolds distribute fuel unequally
when the injection is at the throttle body. One wideband in one bank cannot see the
lean cylinder [assumed]. Per-bank sensors at least.

## 6. Motorcycle and high-rpm engines

Physically different: small cylinders, high rpm, short runners, often ITBs, often
air-cooled, short time per cycle.

- Time per cycle: at 14,000 rpm a four-stroke cycle (720 degrees) lasts 8.6 ms
  (calculated). Injector duty and the injection window fill fast; check duty at the
  limiter, not at peak torque. See [fuelling.md](fuelling.md).
- Load sensing: on one ITB motorcycle, MAP approached baro above about 10 % throttle and
  became unstable at full load and 10,000 to 14,000 rpm. With throttle position as the
  load axis, that rider blended the fuel multiplier from MAP at low throttle to baro at
  high throttle [src: ecumaster-community-itb-map]. See
  section 7 and [naturally-aspirated.md](naturally-aspirated.md) for ITB strategies.
- MAP sampling may be a single crank-angle point instead of an average; check in the ECU
  skill [src: ecumaster-community-itb-map].
- Ram-air airboxes raise intake pressure with road speed. A dyno without matching airflow
  does not reproduce it; use an airbox pressure sensor as baro or load input if the ECU
  allows [assumed].
- Spark at very high rpm: little time per degree; trigger resolution and coil dwell limit
  accuracy (see [ignition.md](ignition.md)). Rev limits and piston speed are in
  [limits.md](limits.md).
- Gear-dependent behaviour (torque limits in low gears, quickshifter cuts) belongs to the
  ECU and strategy files; do not tune fuel in first gear and use it in sixth without
  checking [assumed].

Common mistakes: tuning on a cold, unloaded dyno with no airbox fan; MAP load on ITBs;
injectors at 100 % duty near the limiter.

## 7. Singles, twins and odd-fire engines

Physically different: few intake events per cycle, so manifold pressure and crank speed
pulse strongly; odd-fire engines have unequal gaps between events. A 90-degree V-twin
fires 270 then 450 degrees apart [src: wikipedia-v-twin].

MAP sampling:

- Averaged MAP on one or two cylinders mixes valve-open and valve-closed pressure. One
  open ECU offers cycle average (over 720 degrees), cycle minimum, and event average, and
  recommends the minimum for fewer than four cylinders or ITBs
  [src: speeduino-wiki-engine-constants].
- Sampling at a fixed crank angle during the intake stroke of a reference cylinder is the
  other option where the ECU offers it [src: ecumaster-community-itb-map].
- On odd-fire engines a per-event average weights the short and long gaps unequally, and a
  shared plenum sees overlapping pulses from the two cylinders. Prefer cycle-based
  sampling or one MAP per cylinder if the ECU supports it [assumed].
- Odd-fire engines need the firing angle of each output entered
  [src: speeduino-wiki-engine-constants]; a wrong angle looks like a fuelling fault on one
  cylinder.

Fuel and spark:

- Cylinders of a twin differ: runner length, cooling (rear hotter on air-cooled
  V-twins [src: wikipedia-v-twin]), exhaust tuning. Use per-cylinder trims; one wideband
  on a shared pipe reads the average and, at low rpm, mostly the nearer cylinder
  [assumed].
- Idle on a single: rpm moves within one cycle. Average rpm over a full cycle for idle
  control, and expect slow idle control [assumed].
- Crank speed pulses make tooth timing uneven; check trigger setup in the ECU skill before
  blaming the tune [assumed].

## 8. Worn and high-mileage engines

Test before tuning. Leak-down and compression both, because each shows faults the other
misses [src: wikipedia-leak-down].

- Leak-down: up to about 20 % is usually acceptable, over 20 % usually needs repair, race
  engines are often 1 to 10 %. Readings compare only with the same tester design
  [src: wikipedia-leak-down].
- Leak-down does not show valve timing problems [src: wikipedia-leak-down]; check cam
  timing separately (worn chain or belt).

What wear changes in the tune [assumed unless marked]:

| Wear | What it does | Tuning response |
| --- | --- | --- |
| Rings, bores | Blow-by, oil mist into the intake, lower effective compression | Less knock margin from oil in the charge; keep spark conservative; fix before load |
| Unequal compression | Cylinders differ in torque and lambda | Do not trim fuel to hide a weak cylinder |
| Timing chain or belt stretch | Cam phase drifts; VVT works near its limit; sync errors | Log cam angle error; repair first |
| Valve guides and stem seals | Oil burning, plug fouling, sensor poisoning | Expect wideband drift; check plugs |
| Vacuum leaks | Lean at idle and light load, false MAP | Smoke test before any idle tuning |
| Worn distributor or trigger | Spark scatter | Check with a timing light |
| Mechanical noise (piston slap, valvetrain) | Raises the knock sensor background | Re-check knock thresholds; do not just raise them |

- Rule: a worn engine gets less spark and less load than the same engine new, and no
  increase in rev limit. Tell the owner what was found; see the stop rules in
  [method.md](method.md).

## 9. What to check in a tune

| What you see | Why it is wrong | What to do |
| --- | --- | --- |
| Rotary trailing split below about 8 degrees on boost | Acts as extra timing on a knock-intolerant engine | Raise split, then retest |
| Rotary at about 200 kPa targeting 0.71 lambda (10.5:1 gasoline) or richer "for safety" | Power falls, plugs foul, no extra margin | Test toward about 0.76 there with EGT logging; 0.79 to 0.80 was called quite lean [src: hpa-rotary-webinar-258, hpa-egt-afr] |
| Rotary EFI with no oil metering control or premix noted | Housing and seal lubrication lost | Stop; confirm oil supply |
| Rotary closed-loop knock control as the main protection | Needs knock to calibrate; knock destroys seals | Conservative spark, audio knock while tuning |
| Two-stroke lambda targets copied from a four-stroke | Sensor reads lean from short-circuiting | Tune on EGT, temperature, torque and plugs |
| Two-stroke high-rpm low-throttle cells leaner than full load | Residual heat raises EGT and head temperature | Richen those cells |
| Two-stroke spark that keeps advancing to the limiter | Pipe and heat need retard at the top | Sweep with EGT; expect retard |
| Air-cooled engine with WOT target lean like a water-cooled one | Head temperature runs away | Richer target; log head temperature per cylinder |
| One head temperature probe on a multi-cylinder air-cooled engine | Hot cylinder unseen | Probe the hottest cylinder or all |
| EFI distributor engine, phasing never checked | Crossfire at one end of the timing range | Check at lowest and highest timing used |
| Old wedge-chamber engine with modern-looking light-load spark | Under-advanced cruise | Sweep light load |
| Single or twin with averaged MAP and steady-state lambda wandering | MAP noise drives the fuel | Minimum or crank-angle sampling, or alpha-N |
| Odd-fire firing angles default even-fire | One cylinder wrong in fuel and spark | Enter the real angles |
| Large per-cylinder trims on an old engine | Hides a weak cylinder | Compression and leak-down first |
