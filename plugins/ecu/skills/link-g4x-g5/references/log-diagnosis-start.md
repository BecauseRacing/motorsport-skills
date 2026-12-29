# Link G4X and G5: log diagnosis, start, stall after start and resets

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents (read only the section you need):

- 1. Record a start that can be read
- 2. What real starts look like
- 3. No start: order of checks
- 4. The starter does not turn, or stops too early
- 5. Trigger and sync while cranking
- 6. Fuel, spark and air blocked by the ECU
- 7. Cranking fuel, prime and dead time
- 8. Ignition while cranking
- 9. Throttle and idle position at start
- 10. Fuel pump control
- 11. Starts, then stalls
- 12. After-start and warm-up mixture
- 13. Cold start on ethanol
- 14. Voltage dips, resets and hold power
- 15. Flaws to look for
- 16. Not documented

Running faults: [log-diagnosis.md](log-diagnosis.md) and [log-diagnosis-2.md](log-diagnosis-2.md). Read the method in
[log-diagnosis.md](log-diagnosis.md) sections 1 to 3 first. The tables are diagnostic reasoning on top of the subject
files named; the subject file wins. "Sample CSV" is one PC log of an engine that fires and dies, "sample start" one
warm start in ECU Log 2024-03-22 11;20;32 am.llg5.

## 1. Record a start that can be read

- **PC log**: start it before the key goes to start (`F8`); it holds every state channel. Its 25 ms rows miss single
  teeth.
- **ECU log**: `IO On` on a virtual aux that is always on, RPM, TPS and MAP thresholds 0, to log from key-on
  [assumed: RPM must be "above" the value, so check that the prime is in the log]. With an RPM threshold the log
  starts after the interesting part. See [logging.md](logging.md) section 3.
- Trigger question: capture the trigger scope while cranking as a **separate** attempt. ECU logging pauses while
  that window is open.
- A lambda value needs `Run When Stalled` = `Yes` before the start
  ([fuel-start-transient.md](fuel-start-transient.md) section 6).

| Channels, highest rate that fits | Channels, 20 to 50 Hz |
| --- | --- |
| `Engine Speed`, `Trigger 1 State`, `Trig1 Signal`, `Trig2 Signal`, `Trig1 Err Counter`, `Batt Voltage`, `MAP`, `% Fuel Cut`, `% Ignition Cut`, `Engine Kill` | `Start Position`, `Starter Control`, `Anti Theft`, `Ignition Switch`, `Neutral/Park`, `Clutch`, `Fault Codes` |
| `Injection Effective PW`, `Injection Actual PW`, `Injection Deadtime`, `Crank Enrich`, `Post Start Enrich`, `Dwell Time`, `Ignition Angle` | `Prime Fuel`, `First Crank Prime`, `Warm Up Enrichment`, `ECT`, `IAT`, `% Ethanol`, `Ethanol Sensor Status` |
| `TPS (Main)`, `E-Throttle 1 Target`, `Idle Position`, `Idle Status`, `Fuel Pressure` | `Trig1 Arming`, `Trig2 Arming`, fuel pump output status, `Engine Running Time`, `ECU Hold Power`, `12V Internal`, `5V Out` |

## 2. What real starts look like

Three starts, as a scale. They are single engines, not targets [web: sample-pc-log-csv, sample-ecu-log-llg5].

| | Sample start (warm, good) | ECU Log 2024-02-8 3;56;20 pm.llg5 (cold, needs several tries) | Sample CSV (fires, loses sync) |
| --- | --- | --- | --- |
| ECT | 98 deg C | 16 to 23 deg C | 14 deg C |
| Cranking speed | 96 to 131 RPM, uneven | 100 to 170 RPM | 0 shown until sync, then 225 |
| Battery | 10.2 to 10.8 V | 10.0 to 10.7 V | 7.86 V at the first starter current, then 9.7 to 10.3 V |
| Trigger state | 5 and 6 at first, then 7 with 9 and 11 | the same | 1, 2, 3, 4 for 0.4 s, then 7 |
| Error counter | 0 throughout | +1 to +3 around each restart | 0 while cranking, 119 at the end |
| Effective / actual pulse | 3.4 / 5.2 to 5.4 ms, dead time about 1.9 ms | 12.8 / 14.8 ms | about 15.4 / 16.7 ms with `Crank Enrich` 137% |
| `Dwell Time` | 0.001 for the first 1.4 s, also while it already accelerates | 0.001 for 1.5 s | 0.001 until 75 ms after sync |
| Runs up | 400 RPM after 1.37 s of log time, 1700 RPM peak | 1760 RPM, then back to 700 | 918 RPM, then 0 |
| MAP | 93 to 42 kPa in 1 s | 88 to 49 kPa | no stable vacuum |

- **`Injection Actual PW` and `Ignition Angle` are calculations** and show numbers although nothing may be sprayed
  or fired. `Dwell Time` is measured, but it can still read 0.001 when the engine has begun to fire. A value proves
  sparks were commanded; 0.001 does not prove that there were none. The help says only that it is the measured dwell,
  not what it shows without sync [help: ignition_runtimes]. Before the trigger holds state 7 it is no evidence about
  coils, `Ignition Mode` or wiring [assumed: 0.001 is the resting value in all samples].
- Speed while cranking swings with each compression. Judge the band, not single rows.
- `First Crank Prime` goes to 0 with the first speed reading (3.35 ms before). That is normal.
- `Crank Enrich` stays through readings up to 1766 RPM in the sample CSV, probably because each resync restarts the
  start sequence.

## 3. No start: order of checks

| Step | Look at | Good | If not |
| --- | --- | --- | --- |
| 1 | `Batt Voltage` with key on and cranking; `Ignition Power` where it exists | not 0; stays well above 7 V | USB only, or section 14 |
| 2 | Does the starter turn | - | section 4 |
| 3 | `Trig1 Signal`, `Trig2 Signal` | both 1 | section 5 |
| 4 | `Trigger 1 State`, `Engine Speed`, counter | reaches 7 and stays; steady band; counter still after the first turns | section 5 |
| 5 | `Engine Kill`, both cuts, `Limits Flags Word` | 0 | section 6 |
| 6 | Pulse above 0, `Fuel Pressure`, pump output | pulse; pressure up before the first fire (388 kPa while cranking in the sample start) | sections 7 and 10 |
| 7 | Spark with a timing light at the plug lead or coil of cylinder 1 | at the logged angle | section 8 |
| 8 | Air: `TPS (Main)`, `Idle Position`, MAP falls when it fires | - | section 9 |

Repair the first item that fails. Later channels are consequences: without sync there is no useful pulse, angle or
dwell, so a missing spark is then explained by step 4. Report step 5 even when it is clean, because it rules out a
block. Proof against "the ECU blocks it": sync, no kill, a pulse, pressure and a light at the right angle, and
still no firing. Then test the mixture (dry or wet plugs), 360 deg phase (section 8) and compression.

## 4. The starter does not turn, or stops too early

Only if the ECU drives the starter. Settings: [chassis-2.md](chassis-2.md) section 3.

| Pattern | Meaning | Setting |
| --- | --- | --- |
| `Start Position` stays 0 when the key turns | Input not wired or wrong `Active State` | `Start Position` source |
| `Start Position` 1, `Starter Control` = `Startup Lockout` | A lockout blocks | `Use Anti-theft Lockout`, `Use Neutral/Park Lockout`, `Use Clutch Lockout`, `Use Speed Lockout` |
| The same with `Neutral/Park` inactive in neutral | Gear only from RPM and speed: at rest the gear is 0, not N | neutral input |
| Speed above 0 with the engine at rest | Noise on trigger 1; the starter needs 0 RPM | arming, wiring |
| Starter drops out while cranking, speed peaks before | `Starter Deactivation RPM` below the cranking peaks | that setting |
| `Failed to Start` | Time over in touch start | `Max Crank Time` |
| Pressing start again stops the engine | `Start/Stop` or `Touch Start`: the press is an engine kill | `Start Switch Mode` |

`Starter Control` 6 with a working starter probably means that the function is off and the starter is wired outside
the ECU: in the sample CSV it reads 6 while the engine cranks [web: sample-pc-log-csv]. Wrong if: the output pin of
the starter is `Active` and the motor stands still. Then it is relay, wiring or battery.

## 5. Trigger and sync while cranking

State numbers follow the list in [trigger-2.md](trigger-2.md) section 2. The three ECU logs show 0 and 2 at speed 0
and 5 to 9 and 11 with speed (missing tooth states), the CSV 0 to 4, 7, 8 and 12 (no gap states)
[web: sample-ecu-log-llg5, sample-pc-log-csv]; the wheel types are [assumed] from the states.

| Pattern | Meaning | Setting or part |
| --- | --- | --- |
| Starter turns, state 0, `Trig1 Signal` 0 | No usable edge from trigger 1 | sensor gap, pull-up, type, arming table first cells |
| Loops in 1 to 4, `Engine Speed` 0 | Teeth arrive, no sync. Without a gap in the wheel it waits for trigger 2 | trigger 2, `Sync Mode` |
| Loops 4, 5, 6 | No gap accepted | `Tooth Count`, `Missing Teeth`, uneven cranking |
| Speed shown, state 5 or 6 | Speed comes **before** sync: a speed reading alone does not prove sync | wait for 7 |
| Reaches 7, counter steps each turn, often at a regular interval | Pattern does not match the count; a doubled `Tooth Count` fits if the speed shown is also about half the real one: see below | `Trigger Mode`, `Tooth Count`, trigger 2 edge |
| `Trig1 Signal` 1, `Trig2 Signal` 0 | Trigger 2 missing: no sequential or direct spark operation | trigger 2 wiring, edge, pull-up |
| Syncs fast on some attempts, slow or never on others | Trigger 2 near the sync tooth, or low signal | [trigger.md](trigger.md) sections 4 and 6 |
| Speed jumps to 0 for one or a few rows with counter steps, engine turns | Sync lost and found again | below |
| Fails only hot, or only cold with a slow starter | Signal near the arming value | arming cell, sensor gap |

**Sync loss while it fires.** In the sample CSV the engine fires at once, then `Engine Speed` drops to 0, the state
falls back into 0 to 4 and returns to 7 within 0.2 s, and the counter climbs from 0 to 119 in 18 s of attempts. Pulse,
dwell and dead time restart each time [web: sample-pc-log-csv]. The mixture cannot be judged in such a log: lambda
swings between 7.5 and 19 AFR because events are missing. Fix the trigger first.

- One or two counts at the first turn are normal; a step with speed above cranking is a fault
  ([trigger-2.md](trigger-2.md) section 1).
- **`Tooth Count` twice the real one: what the ECU sees.** With `Multi-tooth`, `Crank` and `Cam Pulse 1x` it expects
  one trigger 2 pulse, then 2 x `Tooth Count` trigger 1 teeth [help: understanding_the_trigger_erro]. Set to 24 on a
  12 tooth wheel it expects 48 and gets 24: the next trigger 2 pulse comes while half of the teeth are still due. The
  same miscount returns every cycle, so the errors come at a regular interval, where noise is irregular. Each tooth
  is taken for 15 deg instead of 30, so the speed shown is half [assumed: arithmetic]. This mode looks for no gap,
  so do not explain the fault with one [help: trigger_runtimes].
- **Confirm the wheel before you change a setting**: trigger scope while cranking, count the trigger 1 pulses from one
  trigger 2 pulse to the next. On a crank wheel with `Cam Pulse 1x` half of that number is `Tooth Count`; or count the
  teeth on the wheel. With a wrong speed the scope may not capture properly [help: trigger_scope]. After the change:
  counter still, state 7 held, real cranking speed, then base timing with a light. If it still steps, scope again.
- To read the interval of the steps: 720 deg take 120 / RPM seconds. Use the real cranking speed, not the shown
  one: with a doubled `Tooth Count` the ECU shows half. Example: 110 RPM shown is 220 real, so one cycle takes 0.55
  s. A step every 1.09 s is then two cycles, not one; it can be one cycle miscounted and one spent on finding sync
  again [assumed]. Never derive speed or tooth count from the interval alone.
- The counter also rises for trigger 2 faults and keeps its value over a stall. Use the step, not the total.
- `Trig1 Arming` in the sample CSV sits mostly near 0.5 V at rest and at cranking; above 400 RPM its median is
  1.3 V and its peak 2.8 V. If it stays flat while speed rises, compare it with the arming table.

**What the scope adds.** The log has only present or not present and a count. The scope shows pulse height against
the arming value, polarity, the place of the trigger 2 edge between the teeth, missing or extra teeth, and noise
from coils. Ask for a cranking capture with both triggers, and for `Trigger 1 State` in the same file:
[trigger-2.md](trigger-2.md) section 3. Limits: with a wrong speed it does not capture properly, G4X Atom and
Monsoon before V3.0 show levels only, and AC coupling hides an offset on reluctors.

Wrong if: state 7 is held through several turns, the counter is still, and speed is in a steady band. Then the
trigger is good enough to run, and only phase (360 deg) and offset remain open.

## 6. Fuel, spark and air blocked by the ECU

| Pattern | Meaning | Look at |
| --- | --- | --- |
| Speed present, `% Fuel Cut` and `% Ignition Cut` both 100, `Engine Kill` 1 | A kill source is active | table below |
| `Throttle Safety` 1 | Stuck throttle logic | [protection.md](protection.md) section 9 |
| Cut with a limit flag, no kill | `RPM Limit` table 0 at this axis value, or a GP RPM limit on a sensor that reads 0 at rest | table axis, `Startup Lockout` |
| Fuel and spark late after key-on, then normal | Stepper homing first | `Stepper Reset` = `Key-On Fuel Lockout`, [idle.md](idle.md) section 10 |
| Pulse 0, no cut | `Injection Mode` `OFF`, or no sync | [plugins-setup.md](plugins-setup.md) section 20 |

| Kill source | Channel | Typical reason at start |
| --- | --- | --- |
| Ignition switch | `Ignition Switch` 0 | Function set to an input that is not wired. Must be `OFF`, `Always On` or, on G5, `Internal` |
| Stop switch | `Stop` 1 | Wrong active state |
| Anti theft | `Anti Theft` 1 | Digital input, or CAN request with `Default State` = `Immobilised` and a silent bus: [chassis-2.md](chassis-2.md) section 4 |
| Over voltage | `Voltage Limit` 1 | Jump pack, bad battery connection |
| Starter control | `Starter Control` | Second press in `Start/Stop` or `Touch Start` |
| Hold power | `ECU Hold Power` `Active` | Key back on before the engine stood still, `Kill Until Stalled` = `Yes` |

- `CAN Anti-Theft Request` 1 alone is not a block: in the sample CSV it is 1 while `Anti Theft` is 2 (off) and the
  engine fires [web: sample-pc-log-csv]. `Anti Theft` decides.
- An oil pressure limit without `Startup Lockout` or `Activation Delay` can cut at every start, because pressure
  is 0 while cranking: the sample start needs about 0.7 s from firing to pass 100 kPa [web: sample-ecu-log-llg5].
  See [protection.md](protection.md) section 5.
- Wrong if: `Engine Kill` is 0 and both cuts are 0 during cranking. Then nothing in this section applies.

## 7. Cranking fuel, prime and dead time

Order of functions: prime at key-on, `First Crank Prime` in the first turn, `Crank Enrich` until 400 RPM plus
`Crank Hold Time`, then post-start, then warm-up: [fuel-start-transient.md](fuel-start-transient.md) section 1.

| Pattern | Meaning | Setting | Wrong if |
| --- | --- | --- | --- |
| Fires on the first turns, then dies | Prime carried it, crank pulse too small | `Crank Enrichment Table` | Dies with a counter step: section 5 |
| Long cranking, dry plugs, `Fuel Pressure` good | Too little fuel, or no spray | crank table, injector test | Wet plugs |
| Long cranking, wet plugs, starts with open throttle | Too much | crank table, prime on repeated key cycles | Lambda lean on the first fire |
| `Prime Fuel` 0 after a cold key-on | Prime off, or tied to `Ign Start Position` | `Prime Mode` | The last start shows a value |
| Better at the second try | First try only filled the rail or purged air | pump prime, check valve | Pressure present before the first turn |
| Better with a fresh battery | Speed, spark energy, dead time | `Injection Deadtime` at 8 to 11 V | Same with a jump supply |
| `ECT` wrong at a cold key-on (compare `IAT`) | Every start table reads the wrong cell | sensor, `Error Value` | Both agree after a night |
| Good cold, poor hot | Crank table too high at hot ECT, heat soaked `IAT` or `Charge Temperature` | hot cells | Lean when hot |

**Dead time.** While cranking the pulse contains 1.2 to 2 ms of dead time in the samples, up to 2.0 ms at 10.1 to
10.3 V [web: sample-ecu-log-llg5, sample-pc-log-csv]. If the entered dead time at 9 to 10 V is short by 0.5 ms, a
3.4 ms effective pulse loses 15%, a 12.8 ms pulse 4%. So large injectors with short crank pulses react to battery
voltage, small ones hardly. Test: two starts at the same ECT, one with a supply connected. If only the weak battery
is lean, correct the dead time cells at low voltage, not the crank table ([fuel-2.md](fuel-2.md) section 4).

- The base pulse belongs to fuel table cells at 100 to 300 RPM and near 100 kPa. A percentage on an untuned cell
  says little: compare the pulse in ms between two starts.
- The pulse falls as the engine pulls down the manifold. In the cold sample the effective pulse goes from 12.8 to
  6.2 ms (factor 0.48) in the first second of running while MAP goes from 88 to 49 kPa (0.55)
  [web: sample-ecu-log-llg5]. Load explains most of it; only the rest is table or enrichment. Divide the pulse by
  MAP before you say that enrichment was lost.
- Settings: `Prime Mode`, `Pre-Crank Prime Time`, `First Crank Prime`, `Crank Enrichment Table`, `Crank Hold Time`.

## 8. Ignition while cranking

| Pattern | Meaning | Setting |
| --- | --- | --- |
| State 7 held, pulse and pressure good, `Dwell Time` 0.001 in the whole attempt | No dwell was measured; not proof of no spark (section 2). Without lasting sync ignore it: section 5 | Timing light first, then cut, `Ignition Mode`, `Spark Edge` |
| Backfire or a kick against the starter | Too much advance at 200 RPM, or phase wrong | cells below 500 RPM, offset |
| Pops in intake or exhaust, never runs, light right | 360 deg out | sync, offset +/- 360: [trigger.md](trigger.md) section 7 |
| Light not at the logged angle | `Trigger Offset` | base timing: [trigger.md](trigger.md) section 8 |
| Angle constant whatever the tables say | `Lock Timing Switch`, or a flat table | switch input |
| Runs in wasted spark, not in direct spark | Trigger 2 or phase | `Sync Mode` |
| Spark weak only at low battery | Dwell table at low voltage | dwell cells at 8 to 10 V |

- `Dwell Time` differs from row to row while cranking; 2.7 to 17.5 ms occur in the sample CSV around sync losses
  [web: sample-pc-log-csv]. Read it only in steady stretches.
- Angles in the samples: 10 and 15 deg flat, and 20 to 28 deg from a table that is not low at cranking speed
  [web: sample-ecu-log-llg5, sample-pc-log-csv]. High advance at cranking speed belongs on the list of suspects
  when an engine kicks back.
- Wrong if: a light shows spark at the logged angle on the right stroke. Then ignition is not the cause, apart from
  energy under compression.

## 9. Throttle and idle position at start

| Pattern | Meaning | Setting |
| --- | --- | --- |
| Fires, dies at once, runs with the pedal pressed | Too little air | `Idle Base Position Table`, `Startup Offset Table`, `Startup Hold Time` |
| Dies as the plate or valve closes while nobody touches the pedal | Startup offset decays below the air the engine needs | `Idle Base Position Table`, `Startup Hold Time`, `Startup decay time` |
| Flares far over the target, then settles | Too much air or too long | `Startup Offset Table`, `Startup decay time` |
| `Idle Position` right, speed does not react | Valve, direction, lost stepper steps | [idle.md](idle.md) sections 8 to 10 |
| `Idle Position` at `Max Clamp` | Offset cut off by the clamp | `Max Clamp` |
| `E-Throttle 1 Target` above 0, plate at rest | Throttle not running, or `Quiet Throttle` with 0 RPM | mode, fault codes, `When Stalled` |
| E-throttle works with the engine off, faults when cranking | Supply dips | `Aux 9/10 Supply`, codes 71, 72 |
| Speed capped at 1800 RPM right after the start | E-throttle fault since power-up, for example while cranking; it stays until the next power cycle | [log-diagnosis-2.md](log-diagnosis-2.md) section 1 |
| Pedal above 80% for 10 s after ignition on, engine stopped | Clears fault codes | [fault-codes.md](fault-codes.md) section 4 |

**Plate position and `E-Throttle 1 Target`.** The help says this target keeps showing the pedal table while idle
control moves the plate ([ethrottle.md](ethrottle.md) section 4). In the cold sample (Voodoo Pro, firmware 7.2.5)
it does move with idle: at 0.1% pedal it stays at 21.0% for almost 2 s after the engine passes 400 RPM, then falls
in a straight line by 2.5% per second, and jumps back to 21.0% at the next cranking [web: sample-ecu-log-llg5].
That is the shape of `Startup Offset Table`, hold and decay [assumed]. So look at the target trace even if
`Idle Position` was not logged.

In the sample start the driver holds the pedal at 28 to 31% while cranking; the plate stands at 20.7% for a target
of 20.7 to 21.4%, and with the pedal released target and plate go to 18% [web: sample-ecu-log-llg5]. So the plate
follows during cranking at 10 V, and a pedal that is not at 0 changes the start: log `APS (Main)` and discard such
attempts when you compare tables. Wrong if: more air (pedal) makes no difference: look at fuel and spark.

## 10. Fuel pump control

| Pattern | Meaning | Setting |
| --- | --- | --- |
| Pump output 1 for some seconds at key-on, then 0 | Prime, normal | `Prime Time` |
| Pump output 0 until speed is seen, then 1 | No prime in this key cycle, or it ended | `Prime Time`; Neo after USB first: fixed in 7.8.2 |
| Output 1, `Fuel Pressure` 0 | Relay, fuse, pump, or the sensor | codes 58 and `An Volt`, measure |
| Output follows `Engine Speed` to 0 | Sync loss also stops the pump | section 5 |
| Pressure falls quickly after the prime | Check valve or injector leak | - |
| Closed loop pump, no pressure below 400 RPM | Target in this phase is another setting | `Startup Override Pressure` |
| `FP Speed` right, pump slow | Module scaling | `Multiplier`, `Offset`, `Prime Duty Cycle` |

- In the sample CSV the pump output (`Aux 7 - Fuel Pump`) goes to 1 only 0.6 s after the start input and 75 ms
  after the first speed [web: sample-pc-log-csv]. Pressure built that late lengthens the start: look for the prime
  earlier in the key cycle.
- In the sample start `Fuel Pressure` is 34 kPa in the first row and 388 kPa 0.1 s later
  [web: sample-ecu-log-llg5]. A `Record Resume` marker lies between them, so the real time is unknown.
- `Differential Fuel Pressure` can be constant by setting; use `Fuel Pressure`. Modes:
  [outputs-functions-2.md](outputs-functions-2.md) sections 1 to 4.
- Wrong if: pressure is right before the first turn and stays right. Then the pump is not the cause.

## 11. Starts, then stalls

Note the time from the first firing to the stall, and which function ends at that moment.

| Stall | Likely | Channel that shows it | Setting |
| --- | --- | --- | --- |
| As speed passes 400 RPM or shortly after | Step from crank to post-start | `Crank Enrich`, `Post Start Enrich` | `Crank Hold Time`, `Post Start Enrichment Table` |
| After a fixed number of seconds | Post-start or idle startup offset ends | `Post Start Enrich`, `Idle Position` | `Hold Time`, `Decay Time`; `Startup decay time` |
| With a counter step | Sync | `Trig1 Err Counter`, `Trigger 1 State` | section 5 |
| With both cuts 100 | Kill or limit armed after a startup lockout | `Engine Kill`, flags | GP RPM limit `Startup Lockout` |
| When the key returns from start to run | Supply or ignition input lost in that position | `Batt Voltage`, `Ignition Switch` | wiring |
| Pressure falls after the prime is used up | Pump runs only in prime | pump output, `Fuel Pressure` | relay, trigger |
| When lambda becomes valid | Closed loop on a wrong base or a sensor not ready | `CL Lambda Status 1`, trim | `Startup Timer Lockout` |
| RPM falls through the idle target, all steady | Air or timing | `Idle Status`, `Idle Position` | section 9 |
| Voltage steps down as fans or pump start | Supply | `Batt Voltage`, `5V Out` | section 14 |

**Worked example, cold sample** [web: sample-ecu-log-llg5]. The first try runs up to 1760 RPM, swings between 700
and 1260, then falls to 246 RPM in 0.7 s. The counter stays 0 and both cuts stay 0: neither trigger nor cut. In
those 0.7 s `E-Throttle 1 Target` and the plate go from 21 to 19% with the pedal at 0.1%. The second try repeats
it: 21% held, ramp from 7.3 s, dead at 9.0 s with the target at 16.6%. Two stalls, each during the ramp: the first
suspect is the end of the startup air (section 9) [assumed]. `Lambda Avg` is 0 throughout and no enrichment channel
was logged, so the end of post-start fuel at the same time cannot be excluded. Decisive test: a longer
`Startup Hold Time`, fuel unchanged. If the engine dies at the same time after the start with the plate still at
21%, air was not the cause.

## 12. After-start and warm-up mixture

- With `Run When Stalled` = `No` lambda is missing in the first half minute: in the sample start `Lambda 1 Status`
  reaches 6 only 23.6 s after it leaves state 1, and `Lambda 1` is 0 until then [web: sample-ecu-log-llg5]. Zero is
  not rich.
- One phase at a time: warm-up from stable cold light load, then post-start, then crank and prime.

| Pattern | Meaning | Setting |
| --- | --- | --- |
| Lean, falling away over the first 10 to 30 s | Post-start too small or decay too short | `Post Start Enrichment Table`, `Decay Time` |
| Rich in the same period, right later | Post-start too large | the same |
| Error disappears with ECT | Warm-up table | `Warm Up Enrichment` in the log |
| Lean only on throttle when cold | Cold acceleration factor | `Accel Cold Correction Table` |
| Error stays when hot | Fuel table | not a warm-up matter |
| Trim active in post-start | Closed loop too early, hides the error | `Startup Timer Lockout`, `ECT Low Lockout` |
| Lean at first after a hot restart, IAT high | Heat soaked sensor takes fuel away | `Charge Temp Approximation Table`, `IAT Fuel Correction` |

Correction rule with additive trims: [fuel-start-transient.md](fuel-start-transient.md) section 6. Wrong if: the
same lambda error exists with the enrichment at 0 in the same cell.

## 13. Cold start on ethanol

| Pattern | Meaning | Setting |
| --- | --- | --- |
| Starts on petrol, not on E85 below some ECT | Not enough vaporised fuel | crank table with `% Ethanol` or `Multi Fuel Blend` on the Y axis (`3D Crank Enrich`), first crank prime |
| `% Ethanol` constant while cranking, `Startup Lockout` | The stored value is used in this time | `Ethanol Sensor Lockout Time` |
| Poor start only after a refill with another blend | Line still holds the old fuel, value is the old one | expect it, or drive before the stop |
| `Ethanol Sensor Status` `Fault`, content at a fixed number | `Ethanol Sensor Fault Value` in use. A low number leans an E85 engine | that setting |
| Content plausible, `Ethanol Temperature` absurd | Edge setting; without an analog fuel temperature input it also enters the modelled fuel mass | `Active Edge` |
| Starts, then stumbles in warm-up | Second warm-up table empty in `Multi Fuel` mode | [fuel-extra.md](fuel-extra.md) section 8 |
| Pulse no longer grows, voltage low | Pump and battery at their limit for the larger volume | `Fuel Pressure`, `Batt Voltage` |

Ethanol blends need about 1.5 to 1.6 times the petrol mass at the same lambda (stoich 14.7 against 9.7 or 9.0,
[fuel.md](fuel.md) section 4), and more on a cold start. Check first that the base pulse for that blend is right
when hot. If hot E85 lambda is on target, only the cold tables are left. Wrong if: the hot engine is also lean on
E85: then stoich, density, flow or the blend is wrong. Sensor rules: [fuel-extra.md](fuel-extra.md) section 2.

## 14. Voltage dips, resets and hold power

**A reset and a stall look alike in RPM. Counters tell them apart:**

| | Stall or resync | ECU reset |
| --- | --- | --- |
| `Trig1 Err Counter` | keeps its value (seen in both kinds of sample log) | starts again from 0 |
| `Engine Running Time`, `Engine Cycle Count` | back to 0 | back to 0 |
| `Prime Fuel`, pump output | no new prime | prime again at power-up |
| PC log | continues | gap, `ECU Reconnected` marker |
| ECU log | `Record Resume` in the same file | file ends, next file has a small `Start Time` |
| E-throttle shut down by a fault | stays shut down | runs again until the fault returns |
| `Lambda 1 Status` | goes on | starts again from the initial states |

Right column from the meaning of the channels [assumed: no sample with a reset was available].

| Pattern | Meaning | Look at |
| --- | --- | --- |
| Battery near 7 V in the last row before the gap | G4X supply dip: below 7 V it resets | battery, cable, ground: [hardware.md](hardware.md) section 7 |
| 7.86 V in two rows at the first starter current (sample CSV) | The true minimum lies between 25 ms rows and may be lower | faster log or oscilloscope |
| `Batt Voltage` good, all analog values jump | Ground or 5 V, not a reset | `5V Out` |
| `Aux 9/10 Supply` differs from `Batt Voltage` | Relay or fuse of the bridge supply. 0 is normal if nothing feeds it | code 71 |
| Dies in the start-to-run change | Contact of the key switch | ignition input |
| ECU stays on after key-off | Back-feed or hold power | `ECU Hold Power`, [outputs-functions.md](outputs-functions.md) section 3 |
| Stepper at a wrong position at each start | Reset at key-off without hold power | `Stepper Reset`, `ECU Hold Power` |
| All voltages 0, outputs `Off` | USB supply only | `Ignition Power` |

- The voltage trace cannot prove the cause of a reset by itself: the ECU does not log while it is down. Second
  evidence: a scope on the supply pin.
- `ECU Hold Power` `Active` means the shutdown sequence, not "output on"; it is one of the engine kill sources.
- Wrong if: `Trig1 Err Counter` and the prime carry on across the event. Then the ECU never lost power.

## 15. Flaws to look for

- Mixture tuned on a log in which the counter climbs (section 5).
- `Engine Speed` above 0 taken as proof of sync, or 0 as proof of no signal (sections 2 and 5).
- `Lambda Avg` 0 in the first half minute taken as a rich start (section 12).
- `First Crank Prime` 0 reported as "prime missing" (section 2).
- Attempts compared at different ECT, pedal position or battery voltage.
- Delay from key to pressure taken across `Record Resume` (section 10).
- Cranking dead time judged from the pulse only, without `Batt Voltage`.
- Prime repeated by key cycles during a test session: each later start is richer than the first.
- `Startup Lockout` missing on an oil pressure limit.
- Codes read only after a key cycle: ask for them before the key goes off, [fault-codes.md](fault-codes.md) section
  4.

## 16. Not documented

- How many turns the ECU needs to sync in each mode, and which event fires first after sync.
- When `Trig1 Err Counter` is cleared. A log over a planned power cycle settles it, and with it the reset test of
  section 14.
- Whether crank enrichment returns after a stall without key-off; the sample CSV shows it active through all
  resyncs.
- Whether injection and ignition start in the same turn, and the update rate of `Dwell Time`.
- The minimum supply of G5 ECUs while cranking; the 7 V figure is given for G4X.
