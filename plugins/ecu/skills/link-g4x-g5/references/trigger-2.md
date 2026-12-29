# Link G4X and G5: trigger scope, trigger errors and diagnosis

Citations: see [sources.md](sources.md). No marker means [assumed].

Contents

- 1. Trigger 1 Error Counter
- 2. Trigger 1 State
- 3. Trigger Scope
- 4. Faults of the trigger wheel gap
- 5. Fault table
- 6. No speed or no start: order of checks
- 7. Timing errors: what the size tells
- 8. Runtime values to log
- 9. Flaws to look for
- 10. Not documented

Settings, sync modes, arming and base timing: [trigger.md](trigger.md).

## 1. Trigger 1 Error Counter

The counter rises by one each time the ECU counts a wrong number of trigger 1 teeth. Teeth are counted over
**720 deg** [help: understanding_the_trigger_erro].

- **A trigger 2 fault can raise it too.** With `Multi-tooth` and `Cam Pulse 1x`, an extra or a missing trigger 2
  pulse makes the trigger 1 count wrong [help: understanding_the_trigger_erro]. There is no trigger 2 error
  counter in the runtime list [help: trigger_runtimes], so the counter does not tell which sensor is at fault:
  use the scope.
- Example `Multi-Tooth / Missing`, 36-2, sync `None`: expected is a gap of 2 then 34 teeth, twice. Example
  `Multi-Tooth`, `Multi-Tooth Posn` Crank, `Tooth Count` 12, `Cam Pulse 1x`: one trigger 2 pulse then 24 trigger 1
  teeth [help: understanding_the_trigger_erro]. One tooth more or less counts as an error.
- `Tooth Count` is the teeth of the **wheel** [help: trigger_setup], not the teeth per cycle: a 12 tooth crank wheel
  is 12, although 24 teeth pass in 720 deg. With `Cam` the wheel turns once per 720 deg, so count and teeth per
  cycle are equal [assumed: arithmetic].
- One or two counts on the first crank revolution are normal [help: first_time_startup]; counts "may increase at the
  start of cranking" [help: trigger_runtimes]. Any increase while the engine runs is a fault.
- PCLink displays 0 to 255 with warning at 1 and error at 2 [pclink: DefaultParameterConfig.rtcr]. Judge the
  **step and the rpm where it happens**, not the total.
- The fault code page lists no code for trigger loss [help: ecu_fault_codes]. A clean fault code list does not clear
  the trigger.

Causes named by the help [help: understanding_the_trigger_erro]: wrong tooth number; wrong sync mode; wheel or
sensor that moves (vibration, belt stretch); wrong wiring; interference; wheel design; wrong arming voltages;
sensor saturation from speed and tooth count.

## 2. Trigger 1 State

`Trigger 1 State` shows the decoder step [help: trigger_runtimes]. The help lists the states without numbers. The
index column is the position in that list from 0. Logs hold numbers. Seen in a
CSV sample: 0, 1, 2, 3, 4, 7, 8 and 12, with 0 to 4 always at `Engine Speed` 0 and 7, 8 and 12 always with speed
[web: sample-pc-log-csv]. Seen in three ECU logs of a G5 Voodoo Pro: 0 and 2 at speed 0, and 5, 6, 7, 8, 9 and 11 with
speed; 5 and 6 come at the start of cranking [web: sample-ecu-log-llg5]. Both fit this numbering. 10 and 13 to 23 are
never seen [assumed: ask for the state text in PCLink before you build on a number].

| Index | State | Meaning |
| --- | --- | --- |
| 0 | `Idle` | no triggers, engine stalled |
| 1 | `Blank Time` | tooth seen, waits before more teeth (engine rocking at standstill) |
| 2 | `Blank Teeth` | starts to count teeth |
| 3 | `First Tooth` | starts to calculate speed |
| 4 | `Second Tooth` | speed calculated |
| 5 | `Test Gap` | looks for a gap (missing tooth mode) |
| 6 | `Verify Gap` | suspected gap, checks it |
| 7 | `Counting` | counts from the last sync point |
| 8 | `Counting Timeout` | no more trigger 1 teeth while counting; also seen right after the tooth after the gap |
| 9 | `Tooth Before Gap` | counted round to the gap |
| 10 | `Extra Tooth` | as 11 for wheels with an extra tooth |
| 11 | `Tooth After Gap` | gap confirmed, count restarts (missing tooth mode) |
| 12 | `Tooth After Sync` | the same for wheels without gap |
| 13, 14, 15 | `Verify Double Gap`, `Tooth in Double Gap`, `Tooth After Double Gap` | wheels with two gaps in a row |
| 16 | `Start Counting` | sync on complex patterns |
| 17, 18, 19 | `Count Small`, `Count Large`, `Count Medium` | complex patterns |
| 20, 21 | `Test Wide Tooth`, `Test Narrow Tooth` | patterns with a wide or narrow tooth |
| 22, 23 | `Count Narrow Teeth`, `Start Counting Large` | complex patterns |

Reading it while cranking (inferred from the meanings above, except where a source is given):

- Stays `Idle`: no usable trigger 1 edges (wiring, pull-up, arming too high, sensor gap).
- Loops `Second Tooth` > `Test Gap` > `Verify Gap`: teeth arrive but no gap is accepted: wrong `Missing Teeth` or
  `Tooth Count`, uneven cranking speed, or a false tooth in the gap.
- Multi-tooth mode that stays before `Tooth After Sync`: no valid trigger 2 pulse. `Engine Speed` can still read 0
  in `Second Tooth` although the help calls that state "calculated speed": the sample shows 0 rpm in every sample of
  state 4 [web: sample-pc-log-csv]. So 0 rpm does not prove that trigger 1 is dead.
- **Sync loss in a log** (from the CSV sample, an engine that fires and dies): `Trig1 Err Counter` steps by one or
  more, `Engine Speed` drops to 0 within a sample, and `Trigger 1 State` falls back to 0 to 4 and climbs
  to 7 again, with `Engine Speed` at 0 for 0.03 to 0.2 s [web: sample-pc-log-csv]. Short zeros in `Engine Speed` with
  counter steps are resyncs, not a stopped engine [assumed: one log].
- Healthy engine: `Counting` with short `Tooth After Gap` or `Tooth After Sync`.

## 3. Trigger Scope

A window of PCLink (tuning operating procedures, ECU controls) that samples the trigger pins in the ECU
[help: trigger_scope].

| Fact | Detail |
| --- | --- |
| Availability | "selected" ECUs. G4X Atom and Monsoon before V3.0 have a **digital** scope only: levels, no voltages [help: trigger_scope] |
| Capture | starts at the click on `Capture`; tries to get at least 720 deg; length depends on the rpm it reads |
| Precondition | trigger type, position and pull-ups must be set; with a wrong rpm the scope does not work correctly |
| Coupling | AC for `Reluctor`, DC for `Optical/Hall` |
| Tabs | `Triggers`, `DI` (VVT signals), `Trigger 1 State` |
| `Save` | writes a log file |
| Side effect | **ECU logging is paused** while the form is open |
| Voltage | values above 58 V are limited since G4X 6.25.5 and G5 7.2.5 [help: ecu_firmware_version_information] |

Source of the table [help: trigger_scope] where nothing else is given.

- AC coupling hides a DC offset on a reluctor signal [help: trigger_scope]. Known case: JZX90 plug-in with bottom
  board V1.5 or earlier, hot start trouble with 0 or erratic rpm although the scope looked fine; the cause was an
  offset from the traction ECU on the shared crank sensor, the cure to disconnect ECU pin 60
  [help: jzx90_issues]. Measure with a DC coupled oscilloscope if scope and rpm disagree.
- Since G4X 6.28.1 and G5 7.5.1 the scope shows the status of `Ignition 1` and `Injection 1`
  [help: ecu_firmware_version_information]. They show the driver, not the pin: with `Spark Edge` `Rising`,
  "Inactive" means the coil charges; with inverted DI injector mode, "Inactive" means injecting. After drive
  reallocation they still show pins 1 [help: trigger_scope].
- `An Volt 1` is also captured, which is why MAP belongs there with `MAP Level` sync [help: trigger_setup]. Its
  display was capped at about 2.6 V before PCLink 7.4.3 [help: pclink_version_information].
- Scope files hold ECU data since PCLink 7.1.21 [help: pclink_version_information]. Ask for the saved file, not
  only a picture.
- The vendor calls it a basic oscilloscope and wants a real one for exact work [help: trigger_scope].

What to ask for: one capture at cranking, one at idle, one at the rpm of the fault, each with trigger 1 and
trigger 2, and for VVT engines the `DI` tab.

What to check in a capture:

1. Count the teeth. From gap to gap (one gap): `Tooth Count` minus `Missing Teeth`. Without a gap, from one
   `Cam Pulse 1x` pulse to the next: 2 x `Tooth Count` with `Crank`, `Tooth Count` with `Cam` (section 1).
2. Reluctor: the steep flank falls. Peaks even; a repeating high and low pattern once per turn is runout.
3. Lowest peak against twice the arming voltage: [trigger.md](trigger.md).
4. Trigger 2 edge: position between the teeth, not near a tooth edge (multi-tooth) or not in the gap and not near
   the sync tooth (missing tooth).
5. Hall: clean levels, low near 0 V. A signal that never reaches the supply level needs the pull-up.
6. Compare cranking and running: the trigger 2 edge must keep its place.

## 4. Faults of the trigger wheel gap

A badly shaped gap on a reluctor wheel gives errors only at high rpm [help: incorrect_trigger_wheel_design]:

- Affects wheels with missing teeth, mostly high counts such as 60-2, mostly with reluctors. Hall sensors usually
  do not have it. It gets worse with rpm.
- Seen in the signal: very high amplitude as the sensor enters and leaves the gap, and the negative half wave
  of the **first tooth after the gap** gets smaller as rpm rises. When it no longer crosses 0 V, the tooth is
  missed.
- Result in the help's example: the next tooth is taken as the first one, and all cylinders get **6 deg more
  advance** (one tooth of a 60 tooth wheel), above about 7500 rpm [help: incorrect_trigger_wheel_design].
- **Check the direction with a light.** By tooth counting, a missed tooth makes the ECU believe the crank is one
  tooth *behind* its real position, so the spark would come 6 deg late, not early [assumed]. The help says
  advance. Report the size as firm and the sign as open.
- The photos show the good wheel with a **shallow** gap: its floor lies only a little below the tooth tips and far
  above the normal tooth roots. The bad wheel has the gap cut as deep as the roots
  [img: goodreluctorgap.jpg] [img: badreluctorgap.jpg]. The page gives no dimensions.

Size of the timing error for one missed tooth = 360 / `Tooth Count`: 60 teeth 6 deg, 36 teeth 10 deg, 24 teeth 15
deg, 12 teeth 30 deg. Settings cannot repair such a wheel; the wheel or the sensor type must change.

## 5. Fault table

The help has no such table: rows without a source are inference from the mechanisms above [assumed].

| Log or symptom | Likely | Check |
| --- | --- | --- |
| Counter steps at the same high rpm each time | gap shape, arming table too high there, saturated sensor, 360 opto disc | scope at that rpm; arming cell |
| Counter steps at random, also with electrical loads or at high ignition energy | interference, shield at both ends, missing suppression | shield, sensor ground, HT leads |
| Counter steps on throttle lift or gear change | wheel, belt or distributor drive moves; trigger 2 close to a tooth | trigger 2 position |
| `Engine Speed` spikes, counter still | false edges that cancel, or sync tooth taken wrong | `Trigger 1 State`, scope |
| `Trig1 Signal` yes, `Trig2 Signal` no, engine does not start with direct spark | trigger 2 wiring, pull-up, arming, edge | scope |
| Starts sometimes, pops back otherwise | sync 360 deg wrong at some starts: trigger 2 near sync tooth or gap | [trigger.md](trigger.md) section 4 |
| Feels like a rev limiter below the set limit, no `% Ignition Cut` | trigger loss; known for the Nissan 360 opto sensor [help: specific_trigger_modes] | counter and rpm trace |
| No spark or fuel, triggers fine | `Engine Kill Status` (log: `Engine Kill`) = `Active` [help: solving_triggering_issues, limit_runtimes] | stop switch, starter control, ignition switch, hold power, anti-theft, over voltage, `Throttle Safety` [help: analog_runtimes] |

`Engine Kill` cuts 100% fuel and ignition [help: limit_runtimes]. Exclude it and `% Fuel Cut` / `% Ignition Cut`
before you blame the trigger.

## 6. No speed or no start: order of checks

1. `Ignition Power` = `ON`: on USB power alone the outputs are off (ECUs that can run from USB)
   [help: ecu_status_runtimes].
2. Crank: `Trigger 1 Signal Status` and `Trigger 2 Signal Status` go to `Yes` [help: trigger_runtimes].
3. `Engine Speed` steady at cranking speed (150 to 300 rpm on most engines).
4. `Trig1 Err Counter` still after the first turn.
5. Scope capture, compare with the mode's pattern in [engines.md](engines.md).
6. `Engine Kill Status` not `Active`, no cut.
7. Then base timing with injection off, then spark at the right cylinder: [ignition-2.md](ignition-2.md).

A GT86 / BRZ from 2017 on has a Hall crank sensor instead of the reluctor of older cars: `Trigger 1 Type` must be
`Optical/Hall` and the pull-up `ON` [help: gt86_known_issues]. This applies to bottom boards older than
`241-0001-05`; with 05 or newer, load the matching sample map [help: gt86_known_issues].

## 7. Timing errors: what the size tells

Inference, except where a source is given [assumed].

| Error on the timing light | Likely cause |
| --- | --- |
| constant at all rpm | offset not calibrated |
| retard that grows evenly with rpm, a few degrees | ignition delay too low [help: ignitionsetup] |
| advance that grows with rpm | ignition delay too high |
| jump by 360 / tooth count | tooth missed or added, or sync on the wrong tooth |
| 360 deg | sync taken in the wrong half cycle; offset after a firmware update ([trigger.md](trigger.md) section 10) |
| scatter of several degrees at steady speed | wheel driven by belt or distributor; loose wheel; wrong reluctor polarity |
| uneven between cylinders, repeats | tooth count that does not divide 360 evenly [help: trigger_setup], wheel runout, wrong custom TDC |

## 8. Runtime values to log

| Help name | Name in [pclink: DefaultParameterConfig.rtcr]. Logs use the `Trig1` and `Trig2` names too | Notes |
| --- | --- | --- |
| `Engine Speed` | `Engine Speed` | erratic = trigger trouble [help: trigger_runtimes] |
| `Engine Speed ROC` | `Engine Speed ROC` | RPM per second; spikes show single bad teeth earlier than the speed does |
| `Trigger 1 Error Counter` | `Trig1 Err Counter` | |
| `Trigger 1 Signal Status`, `Trigger 2 Signal Status` | `Trig1 Signal`, `Trig2 Signal` | `No` / `Yes` |
| `Trigger 1 State` | `Trigger 1 State RTS` | section 2 |
| `Trigger 1&2 Arming` | not found in that file | volts; `Trig1 Arming`, `Trig2 Arming` in the CSV sample [web: sample-pc-log-csv] |
| `Engine Rotation Direction` | `Rotation Direction` | only some Powersport plug-ins [help: trigger_runtimes] |
| `Engine Cycle Count` | `Cycle Counter` | stops at 60000 [help: trigger_runtimes] |
| `Engine Running Time` | not found in that file | seconds, stops at 60000 [help: trigger_runtimes] |

`Engine Sync status` exists in the parameter file [pclink: DefaultParameterConfig.rtcr] but not in the help. A
jump of `Engine Running Time` back to 0 during a run proves that the ECU saw the engine as stalled [assumed].

## 9. Flaws to look for

- `Trigger Mode` changed and offset not calibrated again.
- `Tooth Count` entered as the real teeth (58) instead of the full count (60); `Missing Teeth` as a total with
  `Number Of Gaps` above 1.
- 32 tooth wheel; more than 200 teeth.
- Sync mode that does not fit the trigger 1 mode or the ignition and injection mode.
- `Window Length` shorter than the VVT travel, or so long that it holds a second cam tooth.
- Arming table flat, falling with rpm, or above half of the peak at cranking.
- Arming entered from peak-to-peak voltage: twice too high.
- Pull-up `ON` in a piggy-back installation, or `OFF` with an open collector sensor.
- `Trigger Filtering` above level 1 without a noise reason: it can swallow teeth at high rpm.
- Offset that was never checked after the updates in [trigger.md](trigger.md) section 10.
- Base timing checked only while cranking.
- Counter ignored because "the engine runs": a value that rises at each pull is a loss of tooth count.
- `RPM Filtering` above 1 on an engine with three or more cylinders.

## 10. Not documented

- Names and time constants of all filter levels.
- The rule for dropping sync (number of wrong teeth), and if fuel and spark stop at once.
- When the error counter resets. In the sample of section 2 it kept its value through many stalls in one
  power cycle [web: sample-pc-log-csv].
- Numbers of the state values in CSV files. Compare a CSV with the PCLink display to settle it.
- Meaning of `Engine Sync status` and of the "Half Sync" added for the Ford Barra in G4X 6.20.15
  [help: ecu_firmware_version_information].
- Width of the MAP dip window and the speed limit for `MAP Level`.
